"""VAL-GATE-001：preflight already_success 短退仅认带 provenance 的绿。

背景（M3 批次 A · P3 防御纵深）：旧形态 preflight 只数 head 上同名
`droid-review` 绿 check-run 即短退——任何持 checks:write 的面（哨兵误绿、
第三方 app、历史铸绿器残留）都能以同名假绿触发 already_success，PR 永久
漏审。收紧后绿必须可归因：details_url 须指向一个真实存在的 Actions run，
且该 run 的 path 是 Droid Review workflow、head_sha 等于被探测 head。

两层锁定：
- 行为面：驱动 scripts/check_droid_review_provenance.sh（假 gh 注入）——
  假绿各形态不短退、真绿短退、判定面故障 fail-closed 不短退；
- 接线面：droid-review.yml preflight 短退判定必须经该脚本，裸同名绿计数
  已移除。
"""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import textwrap
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check_droid_review_provenance.sh"
SHELL_YML = REPO_ROOT / ".github/workflows/droid-review.yml"

DR_WORKFLOW_PATH = ".github/workflows/droid-review.yml"
PROVEN_RUN_ID = "408299001"
FOREIGN_RUN_ID = "408299002"

PR_TIP = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
REPO = "hdot123/infraro-core"


def _green_check_run(run_id: str | None, *, job_id: str = "124911746864") -> dict:
    """同名绿 check-run；run_id=None 模拟无 details_url 的裸绿。

    details_url 默认带 /job/<n> 尾——GitHub Actions check-runs 的生产真实
    形态（2026-11-02 API 实证）；run-id 结尾锚死会把真绿全部排除在候选外
    （round-4 P1 的测试假象根源之一，本 fixture 按真实形态出题）。
    """
    entry: dict = {"name": "droid-review", "status": "completed", "conclusion": "success"}
    if run_id is not None:
        entry["details_url"] = f"https://github.com/{REPO}/actions/runs/{run_id}/job/{job_id}"
    return entry


def _write_fake_gh(tmp: Path, *, checks: dict, runs: dict) -> Path:
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    state = tmp / "gh_state.json"
    state.write_text(json.dumps({"checks": checks, "runs": runs}), encoding="utf-8")
    gh = bin_dir / "gh"
    gh.write_text(
        textwrap.dedent(
            f"""\
            #!/usr/bin/env bash
            set -euo pipefail
            STATE="{state}"
            url=""
            for a in "$@"; do
              case "$a" in repos/*) url="$a" ;; esac
            done
            if [[ "$url" =~ commits/([0-9a-fA-F]+)/check-runs ]]; then
              sha="${{BASH_REMATCH[1]}}"
              if [[ "${{FAIL_CHECK_SHA:-}}" == "$sha" ]]; then
                echo "check-runs boom" >&2
                exit 1
              fi
              python3 -c '
            import json,sys
            st=json.load(open(sys.argv[1])); sha=sys.argv[2]
            print(json.dumps(st["checks"].get(sha, {{"check_runs":[]}})))
            ' "$STATE" "$sha"
              exit 0
            fi
            if [[ "$url" =~ actions/runs/([0-9]+)$ ]]; then
              rid="${{BASH_REMATCH[1]}}"
              if [[ "${{FAIL_RUN_ID:-}}" == "$rid" ]]; then
                echo "run boom" >&2
                exit 1
              fi
              python3 -c '
            import json,sys
            st=json.load(open(sys.argv[1])); rid=sys.argv[2]
            print(json.dumps(st["runs"].get(rid, {{}})))
            ' "$STATE" "$rid"
              exit 0
            fi
            echo "unexpected gh api: $url" >&2
            exit 99
            """
        ),
        encoding="utf-8",
    )
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    return bin_dir


def _run(
    bin_dir: Path, *, env_extra: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
        "DR_WORKFLOW_PATH": DR_WORKFLOW_PATH,
    }
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(SCRIPT), REPO, PR_TIP],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class TestProvenanceBehavior:
    """行为面：假 gh 驱动脚本，rc=0 仅限 provenance 合格绿。"""

    def _state(self, tmp: Path, *, check_entry: dict, runs: dict) -> Path:
        return _write_fake_gh(tmp, checks={PR_TIP: {"check_runs": [check_entry]}}, runs=runs)

    def test_proven_green_short_circuits(self, tmp_path: Path) -> None:
        """正测试：details_url 反查命中 Droid Review run 且 head 一致 → rc 0。"""
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(PROVEN_RUN_ID),
            runs={
                PROVEN_RUN_ID: {
                    "path": DR_WORKFLOW_PATH,
                    "head_sha": PR_TIP,
                    "status": "completed",
                    "conclusion": "success",
                },
            },
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0, cp.stderr
        assert "provenance ok" in cp.stdout

    def test_bare_green_without_details_url_rejected(self, tmp_path: Path) -> None:
        """负测试：同名绿无 details_url（历史铸绿器形态）→ 不短退。"""
        bin_dir = self._state(tmp_path, check_entry=_green_check_run(None), runs={})
        cp = _run(bin_dir)
        assert cp.returncode == 1, cp.stderr
        assert "provenance ok" not in cp.stdout

    def test_details_url_to_foreign_workflow_run_rejected(self, tmp_path: Path) -> None:
        """负测试：details_url 指向他 workflow 的 run（如 QG）→ 不短退。"""
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(FOREIGN_RUN_ID),
            runs={
                FOREIGN_RUN_ID: {
                    "path": ".github/workflows/quality-gate.yml",
                    "head_sha": PR_TIP,
                }
            },
        )
        cp = _run(bin_dir)
        assert cp.returncode == 1, cp.stderr

    def test_proven_run_head_mismatch_rejected(self, tmp_path: Path) -> None:
        """负测试：run 是 Droid Review 但 head_sha ≠ 被探测 head（跨 head 复制）→ 不短退。"""
        other_head = "c" * 40
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(PROVEN_RUN_ID),
            runs={PROVEN_RUN_ID: {"path": DR_WORKFLOW_PATH, "head_sha": other_head}},
        )
        cp = _run(bin_dir)
        assert cp.returncode == 1, cp.stderr

    def test_forged_details_url_to_deleted_run_fail_closed(self, tmp_path: Path) -> None:
        """fail-closed：run 反查失败（已删/不可读）→ 候选弃权，绝不短退。"""
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(FOREIGN_RUN_ID),
            runs={},
        )
        cp = _run(bin_dir)
        assert cp.returncode != 0, cp.stderr
        assert "provenance ok" not in cp.stdout

    def test_check_runs_fetch_failure_fail_closed(self, tmp_path: Path) -> None:
        """fail-closed：check-runs 探测本身失败 → 不短退（绝不当零绿继续错）。"""
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(PROVEN_RUN_ID),
            runs={
                PROVEN_RUN_ID: {
                    "path": DR_WORKFLOW_PATH,
                    "head_sha": PR_TIP,
                    "status": "completed",
                    "conclusion": "success",
                },
            },
        )
        cp = _run(bin_dir, env_extra={"FAIL_CHECK_SHA": PR_TIP})
        assert cp.returncode == 2, cp.stderr

    def test_in_progress_same_name_green_not_counted(self, tmp_path: Path) -> None:
        """in_progress 同名绿不计入（沿用旧自指死锁不变量）。"""
        entry = {
            "name": "droid-review",
            "status": "in_progress",
            "conclusion": "success",
            "details_url": (
                f"https://github.com/{REPO}/actions/runs/{PROVEN_RUN_ID}/job/124911746865"
            ),
        }
        bin_dir = self._state(
            tmp_path,
            check_entry=entry,
            runs={
                PROVEN_RUN_ID: {
                    "path": DR_WORKFLOW_PATH,
                    "head_sha": PR_TIP,
                    "status": "completed",
                    "conclusion": "success",
                },
            },
        )
        cp = _run(bin_dir)
        assert cp.returncode == 1, cp.stderr

    def test_failed_same_name_check_not_counted(self, tmp_path: Path) -> None:
        """非 success 的同名 check 不是候选（NOT_READY 语义不归本门）。"""
        entry = {
            "name": "droid-review",
            "status": "completed",
            "conclusion": "failure",
            "details_url": (
                f"https://github.com/{REPO}/actions/runs/{PROVEN_RUN_ID}/job/124911746866"
            ),
        }
        bin_dir = self._state(
            tmp_path,
            check_entry=entry,
            runs={PROVEN_RUN_ID: {"path": DR_WORKFLOW_PATH, "head_sha": PR_TIP}},
        )
        cp = _run(bin_dir)
        assert cp.returncode == 1, cp.stderr

    def test_forged_green_then_proven_green_short_circuits(self, tmp_path: Path) -> None:
        """多候选：假绿（可归因到他 workflow）不阻断后续真绿命中。"""
        forged = _green_check_run(FOREIGN_RUN_ID)
        proven = _green_check_run(PROVEN_RUN_ID)
        bin_dir = _write_fake_gh(
            tmp_path,
            checks={PR_TIP: {"check_runs": [forged, proven]}},
            runs={
                FOREIGN_RUN_ID: {
                    "path": ".github/workflows/quality-gate.yml",
                    "head_sha": PR_TIP,
                    "status": "completed",
                    "conclusion": "success",
                },
                PROVEN_RUN_ID: {
                    "path": DR_WORKFLOW_PATH,
                    "head_sha": PR_TIP,
                    "status": "completed",
                    "conclusion": "success",
                },
            },
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0, cp.stderr
        assert "provenance ok" in cp.stdout

    def test_job_suffixed_details_url_short_circuits(self, tmp_path: Path) -> None:
        """生产真实形态：details_url 以 /job/<n> 结尾（非 run-id 结尾）→ 仍可归因短退。

        round-4 P1 回归锚：run-id 结尾锚死的正则会把所有真绿排除在候选外，
        already_success 短退在生产成为死路径。
        """
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(PROVEN_RUN_ID),
            runs={
                PROVEN_RUN_ID: {
                    "path": DR_WORKFLOW_PATH,
                    "head_sha": PR_TIP,
                    "status": "completed",
                    "conclusion": "success",
                },
            },
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0, cp.stderr
        assert "provenance ok" in cp.stdout
        assert PROVEN_RUN_ID in cp.stdout

    def test_run_lookup_permission_denied_fail_closed(self, tmp_path: Path) -> None:
        """run 反查 403（token 缺 actions:read）→ 候选弃权，绝不短退。

        round-4 P1 回归锚：preflight token 无 actions:read 时全部反查 403，
        门必须 fail-closed（rc!=0 继续走 QG 门），不得把不可归因当通过。
        """
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(PROVEN_RUN_ID),
            runs={PROVEN_RUN_ID: {"path": DR_WORKFLOW_PATH, "head_sha": PR_TIP}},
        )
        cp = _run(bin_dir, env_extra={"FAIL_RUN_ID": PROVEN_RUN_ID})
        assert cp.returncode != 0, cp.stderr
        assert "provenance ok" not in cp.stdout

    def test_resolved_run_in_progress_rejected(self, tmp_path: Path) -> None:
        """反查 run 自身在飞（status=in_progress）→ 不归因，不短退。

        checks:write 持有者可把假绿 details_url 指向当前在飞的 droid-review
        run（path/head_sha 天然匹配）；只看 path+head_sha 会放行。
        """
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(PROVEN_RUN_ID, job_id="124911746867"),
            runs={
                PROVEN_RUN_ID: {
                    "path": DR_WORKFLOW_PATH,
                    "head_sha": PR_TIP,
                    "status": "in_progress",
                    "conclusion": None,
                },
            },
        )
        cp = _run(bin_dir)
        assert cp.returncode != 0, cp.stderr
        assert "provenance ok" not in cp.stdout

    def test_resolved_run_failed_rejected(self, tmp_path: Path) -> None:
        """反查 run 自身失败（completed+failure）→ 不归因，不短退。

        details_url 指向同 head 上失败/重跑过的 droid-review run 同样不得
        通过；run 侧须同验 completed+success。
        """
        bin_dir = self._state(
            tmp_path,
            check_entry=_green_check_run(FOREIGN_RUN_ID, job_id="124911746868"),
            runs={
                FOREIGN_RUN_ID: {
                    "path": DR_WORKFLOW_PATH,
                    "head_sha": PR_TIP,
                    "status": "completed",
                    "conclusion": "failure",
                },
            },
        )
        cp = _run(bin_dir)
        assert cp.returncode != 0, cp.stderr
        assert "provenance ok" not in cp.stdout


class TestProvenanceScriptContract:
    """静态面：脚本 provenance 三要素钉死（snake_case details_url / path / head_sha）。"""

    def test_script_pins_provenance_essentials(self) -> None:
        text = SCRIPT.read_text(encoding="utf-8")
        assert "details_url" in text, "必须读 details_url（GitHub API snake_case 形态）"
        assert "detailsUrl" not in text, "detailsUrl 不存在于 API 响应"
        assert "/actions/runs/" in text, "details_url 须按 Actions run URL 形态解析"
        assert DR_WORKFLOW_PATH in text, "run.path 必须比对 Droid Review workflow 路径"
        assert "head_sha" in text, "run.head_sha 必须与被探测 head 精确相等"

    def test_workflow_short_circuit_gated_by_script(self) -> None:
        """接线面：preflight already_success 短退必须经 provenance 脚本。"""
        doc = yaml.safe_load(SHELL_YML.read_text(encoding="utf-8"))
        steps = doc["jobs"]["preflight"]["steps"]
        gates = next(s for s in steps if str(s.get("name", "")).startswith("Resolve PR"))
        run = str(gates.get("run") or "")
        assert "check_droid_review_provenance.sh" in run, (
            "already_success 短退必须经 provenance 脚本判定"
        )
        assert 'select(.name == "droid-review"' not in run, (
            "裸同名绿计数已移除——短退判定收口进脚本，workflow 侧不得再内联数绿"
        )
        # 短退仅发生在脚本命中分支内（if 包裹，非命中走 QG 门）
        assert re.search(r"if\s+bash\s+scripts/check_droid_review_provenance\.sh", run), (
            "脚本必须以条件调用形态接线（非命中不短退，fail-closed 继续后续门）"
        )

    def test_preflight_permissions_grant_actions_read(self) -> None:
        """round-4 P1 回归锚：preflight 缺 actions:read 时脚本 run 反查全 403，
        already_success 永不能命中（门在生产是死的）。droid-autofix.yml 同因
        事故先例（run 34201897176 教训：gh run view 需 actions:read）。
        """
        doc = yaml.safe_load(SHELL_YML.read_text(encoding="utf-8"))
        perms = doc["jobs"]["preflight"].get("permissions") or {}
        assert perms.get("actions") == "read", (
            "preflight 必须 grants actions:read——provenance 脚本反查 /actions/runs 依赖它"
        )
        assert perms.get("checks") == "read", "preflight 读 check-runs 需 checks:read"

    def test_script_accepts_job_suffixed_details_url(self) -> None:
        """脚本静态面：details_url 匹配与 run-id 提取须接受 /job/<n> 尾形态，
        且拒绝 URL 主机位换轨（如伪 actions.runs 站点）。
        """
        text = SCRIPT.read_text(encoding="utf-8")
        # 匹配面：job 后缀可选（生产真实形态 /job/<n>），但不得放行非 Actions 形态
        assert '"/actions/runs/[0-9]+(/job/[0-9]+)?$"' in text, (
            "details_url 过滤正则须锚定 /actions/runs/<id> 且接受可选 /job/<n> 尾"
        )
        # 提取面：sed 与过滤正则同语义（可选 job 尾），否则 candidates 过了、run_id 提取为空
        assert r"s|.*/actions/runs/\([0-9][0-9]*\)\(/job/[0-9]*\)\{0,1\}$|\1|p" in text, (
            "run-id sed 提取须与过滤正则同语义（job 尾可选）"
        )
