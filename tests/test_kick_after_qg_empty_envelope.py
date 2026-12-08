"""行为级 fixture：kick 空信封 resolve（hit / miss→0 / fetch fail→1 / closed skip 契约）。

驱动 scripts/kick_after_qg_empty_envelope.sh，用假 gh 注入 Responses。
closed-skip 绑 droid-review.yml kick 已 ship 的 PR state 探测路径。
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

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "kick_after_qg_empty_envelope.sh"
SHELL_YML = REPO_ROOT / ".github/workflows/droid-review.yml"

QG_RUN = "999001"
ENVELOPE = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
PR_TIP = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
OLD_SHA = "cccccccccccccccccccccccccccccccccccccccc"
NEAR_SHA = "dddddddddddddddddddddddddddddddddddddddd"
MAIN_TIP = "fedc0defedc0defedc0defedc0defedc0defedc0d"


def _qg_check_runs(*shas_with_hit: str) -> dict[str, object]:
    """Map sha → check-runs JSON. Hit shas include details_url for QG_RUN."""
    out: dict[str, object] = {}
    for sha in {ENVELOPE, PR_TIP, OLD_SHA, NEAR_SHA, MAIN_TIP}:
        runs = []
        if sha in shas_with_hit:
            runs.append(
                {
                    "conclusion": "success",
                    "details_url": (
                        f"https://github.com/hdot123/infraro-core/actions/runs/{QG_RUN}"
                    ),
                    "head_sha": sha,
                }
            )
        out[sha] = {"check_runs": runs}
    return out


def _qg_check_runs_raw(runs: list[dict]) -> dict[str, object]:
    """Map sha → check-runs JSON（T-HEAL-3 边界用例纯新增 helper：直接给原始
    check-run 对象序列，供前缀碰撞/多候选/conclusion 非 success 边界注入；
    不改 _qg_check_runs 既有形状）。"""
    return {
        sha: {"check_runs": [dict(r, head_sha=sha) for r in runs]}
        for sha in {ENVELOPE, PR_TIP, OLD_SHA, NEAR_SHA, MAIN_TIP}
    }


def _write_fake_gh(
    tmp: Path,
    *,
    pulls: list[dict],
    commits_by_pr: dict[str, list[str]],
    checks: dict,
    pr_views: dict[str, dict] | None = None,
    default_branch_head: str | None = None,
) -> Path:
    """Install a fake ``gh`` that answers the script's api shapes."""
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    state = tmp / "gh_state.json"
    state.write_text(
        json.dumps(
            {
                "pulls": pulls,
                "commits": commits_by_pr,
                "checks": checks,
                "pr_views": pr_views or {},
                "default_branch_head": default_branch_head,
            }
        ),
        encoding="utf-8",
    )
    gh = bin_dir / "gh"
    gh.write_text(
        textwrap.dedent(
            f"""\
            #!/usr/bin/env bash
            set -euo pipefail
            STATE="{state}"
            args=("$@")
            url=""
            for a in "${{args[@]}}"; do
              case "$a" in
                repos/*) url="$a" ;;
              esac
            done
            if [[ "${{FAIL_BRANCH_API:-}}" == "1" ]] && [[ "$url" == *"/branches/main" ]]; then
              echo "branches boom" >&2
              exit 1
            fi
            if [[ "$url" == *"/branches/main" ]]; then
              python3 -c '
            import json,sys
            st=json.load(open(sys.argv[1]))
            sha=st.get("default_branch_head")
            print("null" if sha is None else ({{"commit": {{"sha": sha}}}} and json.dumps({{"commit": {{"sha": sha}}}})))
            ' "$STATE"
              exit 0
            fi
            if [[ "$url" == *"/pulls?"* ]] || [[ "$url" == *"pulls?state=open"* ]]; then
              python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["pulls"]))' "$STATE"
              exit 0
            fi
            if [[ "$url" =~ pulls/([0-9]+)/commits ]]; then
              num="${{BASH_REMATCH[1]}}"
              python3 -c '
            import json,sys
            st=json.load(open(sys.argv[1]))
            num=sys.argv[2]
            shas=st["commits"].get(num,[])
            print(json.dumps([{{"sha":s}} for s in shas]))
            ' "$STATE" "$num"
              exit 0
            fi
            if [[ "$url" =~ pulls/([0-9]+)$ ]]; then
              num="${{BASH_REMATCH[1]}}"
              if [[ "${{FAIL_PR_VIEW:-}}" == "$num" ]]; then
                echo "pr view boom" >&2
                exit 1
              fi
              python3 -c '
            import json,sys
            st=json.load(open(sys.argv[1]))
            num=sys.argv[2]
            view=st["pr_views"].get(num) or {{"state":"open","head":{{"sha":"deadbeef"}}}}
            print(json.dumps(view))
            ' "$STATE" "$num"
              exit 0
            fi
            if [[ "$url" =~ commits/([0-9a-fA-F]+)/check-runs ]]; then
              sha="${{BASH_REMATCH[1]}}"
              if [[ "${{FAIL_CHECK_SHA:-}}" == "$sha" ]]; then
                echo "boom" >&2
                exit 1
              fi
              python3 -c '
            import json,sys
            st=json.load(open(sys.argv[1]))
            sha=sys.argv[2]
            print(json.dumps(st["checks"].get(sha, {{"check_runs":[]}})))
            ' "$STATE" "$sha"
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
    bin_dir: Path,
    *,
    upstream: str = "workflow_run",
    envelope: str = ENVELOPE,
    env_extra: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
        "GITHUB_REPOSITORY": "hdot123/infraro-core",
        "QG_RUN_ID": QG_RUN,
        "ENVELOPE_SHA": envelope,
        "QG_UPSTREAM_EVENT": upstream,
        "KICK_MAX_PRS": "8",
        "KICK_MAX_SHAS_PER_PR": "4",
        "KICK_MAX_API_CALLS": "24",
    }
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(SCRIPT)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def _kick_rerun_run_script() -> str:
    """Shipped kick step body from droid-review.yml (唯一 closed-skip 运行时来源)。"""
    kick = yaml.safe_load(SHELL_YML.read_text(encoding="utf-8"))["jobs"]["kick-after-qg"]
    for step in kick.get("steps") or []:
        name = str(step.get("name", ""))
        if "Rerun pull_request_target" in name or "rerun" in name.lower():
            run = step.get("run")
            assert isinstance(run, str) and run.strip(), "kick rerun step missing run"
            return run
    raise AssertionError("kick-after-qg missing Rerun pull_request_target step")


@pytest.fixture()
def pulls_one() -> list[dict]:
    return [{"number": 42, "head": {"sha": PR_TIP}}]


class TestKickEmptyEnvelopeResolve:
    def test_hit_on_pr_tip(self, tmp_path: Path, pulls_one: list[dict]) -> None:
        # commits oldest→newest; script must prefer tip / tail near tip
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls_one,
            commits_by_pr={
                "42": [OLD_SHA, "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee", NEAR_SHA, PR_TIP]
            },
            checks=_qg_check_runs(PR_TIP),
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == f"{42}\t{PR_TIP}"

    def test_near_tip_tail_does_not_waste_tip_slot(self, tmp_path: Path) -> None:
        """tail 含 tip 时仍保留 MAX 个唯一 SHA（禁 tip 槽位被重复浪费）。"""
        # Hit only on NEAR_SHA (not tip); with MAX=2, tip+near must both be probed.
        pulls = [{"number": 42, "head": {"sha": PR_TIP}}]
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls,
            commits_by_pr={"42": [OLD_SHA, NEAR_SHA, PR_TIP]},
            checks=_qg_check_runs(NEAR_SHA),
        )
        cp = _run(bin_dir, env_extra={"KICK_MAX_SHAS_PER_PR": "2"})
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == f"{42}\t{NEAR_SHA}"

    def test_miss_exit_0_notice(self, tmp_path: Path, pulls_one: list[dict]) -> None:
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls_one,
            commits_by_pr={"42": [OLD_SHA, PR_TIP]},
            checks=_qg_check_runs(),  # no hits
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0
        assert cp.stdout.strip() == ""
        assert "nothing to kick" in cp.stderr

    def test_push_upstream_short_circuit_no_scan(
        self, tmp_path: Path, pulls_one: list[dict]
    ) -> None:
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls_one,
            commits_by_pr={"42": [PR_TIP]},
            checks=_qg_check_runs(PR_TIP),  # would hit if scanned
        )
        cp = _run(bin_dir, upstream="push")
        assert cp.returncode == 0
        assert cp.stdout.strip() == ""
        assert "cannot be a PR head" in cp.stderr

    def test_envelope_main_tip_short_circuit_scans_nothing(
        self, tmp_path: Path, pulls_one: list[dict]
    ) -> None:
        """wr-leg（push→CI→QG）主分支 tip 绿：短路不扫 PR（default-branch 判定收口）。

        抑制条件只认 ENVELOPE_SHA == 默认分支 tip 的精确相等；check-run 形态
        （原生 /runs/<id>/job/<n> vs wr-POST /runs/<id>）不再参与判定。
        """
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls_one,
            commits_by_pr={"42": [PR_TIP]},
            checks=_qg_check_runs(MAIN_TIP),
            default_branch_head=MAIN_TIP,
        )
        cp = _run(bin_dir, upstream="workflow_run", envelope=MAIN_TIP)
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == ""
        assert "default branch tip" in cp.stderr
        assert "already carries quality-gate" in cp.stderr

    def test_pr_envelope_with_api_green_still_kicks(self, tmp_path: Path) -> None:
        """回归锁（2026-10-29 假阳性根因）：信封=PR head 时禁短路误判。

        现场：pr_envelope QG（40796208116/#487、40796603198/#495、
        40798811440/#496）在 PR head 上有 API 可见的绿（原生 job check 或
        同名 POST），信封探测曾误判为 default-branch QG 静默 exit 0——
        恢复链断。修复后 PR 信封一律落扫描，命中 tip → 输出 PR\\tSHA。
        """
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=[{"number": 42, "head": {"sha": ENVELOPE}}],
            commits_by_pr={"42": [ENVELOPE]},
            checks=_qg_check_runs(ENVELOPE),  # API 绿长在 PR head 本身
        )
        cp = _run(bin_dir, upstream="pull_request", envelope=ENVELOPE)
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == f"{42}\t{ENVELOPE}"

    def test_envelope_fetch_fail_degrades_to_scan(
        self, tmp_path: Path, pulls_one: list[dict]
    ) -> None:
        """信封分类 fetch 失败 → 降级进扫描（fail-closed 方向：错杀抑制断链，
        多余 kick 仅伤同 tip 既有绿轮）。"""
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls_one,
            commits_by_pr={"42": [PR_TIP]},
            checks=_qg_check_runs(PR_TIP),
            default_branch_head=MAIN_TIP,
        )
        cp = _run(
            bin_dir,
            upstream="workflow_run",
            envelope=MAIN_TIP,
            env_extra={"FAIL_BRANCH_API": "1"},
        )
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == f"{42}\t{PR_TIP}"

    def test_check_runs_fetch_fail_exit_1(self, tmp_path: Path, pulls_one: list[dict]) -> None:
        """扫描面 check-runs fetch 失败 = 硬红（不可吞）；现从 PR 信封场景触发。"""
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls_one,
            commits_by_pr={"42": [PR_TIP]},
            checks=_qg_check_runs(),
            default_branch_head=MAIN_TIP,
        )
        cp = _run(
            bin_dir,
            upstream="pull_request",
            envelope=ENVELOPE,
            env_extra={"FAIL_CHECK_SHA": PR_TIP},
        )
        assert cp.returncode == 1
        assert "check-runs fetch failed" in cp.stderr

    def test_budget_degrade_exit_0(self, tmp_path: Path) -> None:
        pulls = [{"number": i, "head": {"sha": PR_TIP}} for i in range(1, 6)]
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls,
            commits_by_pr={str(i): [PR_TIP] for i in range(1, 6)},
            checks=_qg_check_runs(),
        )
        cp = _run(bin_dir, env_extra={"KICK_MAX_API_CALLS": "3", "KICK_MAX_SHAS_PER_PR": "1"})
        assert cp.returncode == 0
        assert "probe budget exhausted" in cp.stderr
        assert cp.stdout.strip() == ""

    def test_closed_pr_skip_exit_0_shipped_path(self, tmp_path: Path) -> None:
        """Factory 四分支：closed skip 必须跑 droid-review.yml kick 已 ship 路径。"""
        shipped = _kick_rerun_run_script()
        # 从 shipped run 抽出 PR state 探测段（空信封 resolve 之后 → open 判定）。
        # YAML block scalar 已去公共缩进；锚在注释 → PR_HEAD 赋值之前。
        m = re.search(
            r"# 单次拉取 PR：.*?\n(.*?)(?=\nif \[ -n \"\$PR_HEAD\")",
            shipped,
            re.DOTALL,
        )
        assert m, "shipped kick run 缺少 PR state 探测段（勿改写闭测旁路）"
        state_block = m.group(1).rstrip() + "\n"
        assert "PR_JSON=" in state_block
        assert '"$PR_STATE" != "open"' in state_block

        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=[],
            commits_by_pr={},
            checks={},
            pr_views={"77": {"state": "closed", "head": {"sha": PR_TIP}}},
        )
        wrapper = textwrap.dedent(
            f"""\
            set -euo pipefail
            PR_NUMBER=77
            HEAD_SHA=""
            {state_block}
            echo "should-not-reach" >&2
            exit 2
            """
        )
        env = {
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
            "GITHUB_REPOSITORY": "hdot123/infraro-core",
        }
        cp = subprocess.run(
            ["bash", "-c", wrapper],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        # shipped echo 无 >&2（Actions 注解走 stdout）；勿改成 stderr 旁路断言
        out = cp.stdout + cp.stderr
        assert cp.returncode == 0, out
        assert "skip rerun" in out
        assert "state=closed" in out
        assert "should-not-reach" not in out

    # ------------------------------------------------------------------
    # T-HEAL-3（刀7-B）：match_qg_on_sha details_url 正则边界用例（特征化
    # 补锁=行为已在、测试缺位）。正则=select(.conclusion == "success") +
    # test("/actions/runs/" + $rid + "([^0-9]|$)")，取 .[0]。三边界：
    # 前缀碰撞 / 多候选取首 / conclusion 非 success 排除。夹具签名零改动、
    # 既有断言零改动（仅类内增量）。
    # ------------------------------------------------------------------
    def test_prefix_collision_rid_guard_no_false_hit(self, tmp_path: Path) -> None:
        """前缀碰撞：QG_RUN_ID 为另一 run id 前缀时 `[^0-9]|$` 守卫不误命中。

        details_url 带 N 位数字后缀（…/runs/9990011234/job/1）——若守卫缺失
        （裸 test("/actions/runs/" + $rid)），999001 是 9990011234 的前缀即
        误命中 → miss 收口被劫持成 hit。断言：stdout 空（nothing to kick）。
        """
        pulls = [{"number": 42, "head": {"sha": PR_TIP}}]
        runs = [
            {
                "conclusion": "success",
                "details_url": (
                    f"https://github.com/hdot123/infraro-core/actions/runs/{QG_RUN}1234/job/1"
                ),
            }
        ]
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls,
            commits_by_pr={"42": [PR_TIP]},
            checks=_qg_check_runs_raw(runs),
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == ""
        assert "nothing to kick" in cp.stderr

    def test_multiple_candidates_takes_first_head_sha(self, tmp_path: Path) -> None:
        """多候选取 .[0]：两 check-run 均带同 QG_RUN_ID details_url → 取首元素
        head_sha（jq .[0] 语义锁，禁 .[-1]／flat out empty 漂移）。"""
        pulls = [{"number": 42, "head": {"sha": PR_TIP}}]
        runs = [
            {
                "conclusion": "success",
                "details_url": (f"https://github.com/hdot123/infraro-core/actions/runs/{QG_RUN}"),
            },
            {
                "conclusion": "success",
                "details_url": (
                    f"https://github.com/hdot123/infraro-core/actions/runs/{QG_RUN}/job/2"
                ),
            },
        ]
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls,
            commits_by_pr={"42": [PR_TIP]},
            checks=_qg_check_runs_raw(runs),
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == f"{42}\t{PR_TIP}"

    def test_non_success_conclusion_excluded(self, tmp_path: Path) -> None:
        """conclusion 非 success 排除：failure/cancelled 的 QG check-run 不命中
        → miss（stdout 空）——select(.conclusion == "success") 语义锁。"""
        pulls = [{"number": 42, "head": {"sha": PR_TIP}}]
        runs = [
            {
                "conclusion": "failure",
                "details_url": (f"https://github.com/hdot123/infraro-core/actions/runs/{QG_RUN}"),
            },
            {
                "conclusion": "cancelled",
                "details_url": (f"https://github.com/hdot123/infraro-core/actions/runs/{QG_RUN}"),
            },
        ]
        bin_dir = _write_fake_gh(
            tmp_path,
            pulls=pulls,
            commits_by_pr={"42": [PR_TIP]},
            checks=_qg_check_runs_raw(runs),
        )
        cp = _run(bin_dir)
        assert cp.returncode == 0, cp.stderr
        assert cp.stdout.strip() == ""
        assert "nothing to kick" in cp.stderr


class TestBash32CompatContract:
    """mapfile→read 循环替换的回归锁：脚本不得再依赖 bash 4+ 内置。

    macOS 自带 /bin/bash 3.2（无 mapfile/readarray/关联数组）；脚本若重新
    引入这些内置，本地契约测试面立即失效（CI Linux bash 5 不受影响，属
    「本地红 CI 绿」双 suspects 判定规则的锚点用例）。
    """

    def test_script_avoids_bash4_builtins(self) -> None:
        content = SCRIPT.read_text(encoding="utf-8")
        code_lines = [ln for ln in content.splitlines() if not ln.lstrip().startswith("#")]
        for builtin in ("mapfile", "readarray", "declare -A"):
            offenders = [ln for ln in code_lines if builtin in ln]
            assert not offenders, (
                f"kick 脚本在可执行行引入 bash 4+ 内置 {builtin!r}——本地 bash 3.2 "
                f"契约测试面将失效（行为分支须可在 macOS 本地驱动验证）：{offenders}"
            )

    def test_candidate_loop_is_read_equivalent(self) -> None:
        """CANDIDATES 装载段必须保持 while-read 循环形态（逐行、无尾随空元素）。"""
        content = SCRIPT.read_text(encoding="utf-8")
        assert "while IFS= read -r row; do" in content
        assert 'CANDIDATES+=("$row")' in content
