"""S10 unlock-rerun 行为契约测试（VAL-S10-001 / VAL-S10-002）

质量门自动解锁：wr（QG success）触发后，自动 rerun 同 PR tip 上
「NOT_READY 语义」的原生失败 run。行为测试用 fake gh 驱动
scripts/quality_gate_unlock_rerun.sh，覆盖冻结判别的全部分支：

  rerun      — NOT_READY 标记 + 全护栏通过 → gh run rerun
  真 FAILURE — outcome=FAILURE → 永不 rerun（人工路径）
  不可读     — 标记缺失/损坏 → fail-closed 不 rerun（notice）
  上限       — run_attempt >= MAX_QG_RERUN_ATTEMPTS → 不 rerun
  在飞       — 同 SHA 有未完成 QG run → 不 rerun（与 cancel-in-progress 互斥）
  tip 漂移   — 失败 run head_sha != PR 当前 head → 不 rerun
  幂等       — 同 SHA 已有更高 attempt 的 success → skip

通道实证（run 40617312911，PR #487 head 43d1a74d）：pull_request 腿不写
Checks API，原生 check-run output.title 为空、annotations 仅通用
"Process completed with exit code 1"；结构化标记只存在于 attempt job log
的 `QG_RESULT={...}` 行（非行首，带时间戳前缀），故判别器走 log 通道。
"""

import json
import os
import re
import stat
import subprocess
import zipfile
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "quality_gate_unlock_rerun.sh"
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "quality-gate.yml"

REPO = "hdot123/infraro-core"
PR_NUMBER = 487
SHA = "43d1a74d3300f7811abd2023aeace89d97d7992e"
SHA_NEXT = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

NOT_READY_LINE = "2026-10-28T01:49:53.1226720Z QG_RESULT=" + json.dumps(
    {
        "outcome": "NOT_READY",
        "expected": ["ci-ok", "substrate-gate-suite", "qa-ok"],
        "gates": {},
        "failed": [],
        "not_ready": ["ci-ok"],
        "missing": ["ci-ok"],
        "pr_number": "487",
        "head_sha": SHA,
        "upstream_event": "pull_request",
    }
)
FAILURE_LINE = "2026-10-28T01:50:00.0000000Z QG_RESULT=" + json.dumps(
    {
        "outcome": "FAILURE",
        "expected": ["ci-ok"],
        "gates": {"ci-ok": {"status": "completed", "conclusion": "failure", "id": 1}},
        "failed": ["ci-ok"],
        "not_ready": [],
        "missing": [],
        "pr_number": "487",
        "head_sha": SHA,
        "upstream_event": "pull_request",
    }
)

FAKE_GH_TEMPLATE = """#!/usr/bin/env bash
# fake gh：记录调用、按 URL 供应 fixture、记录 rerun 调用。
# 未匹配的 api URL → exit 99（脚本 set -e 即死，充当契约漂移负反馈）。
set -u
echo "$*" >> "$FAKE_CALLS"
cmd="$1"; shift
case "$cmd" in
  api)
    url="$1"
    # T-QG6 故障注入器：FAKE_FAIL_PREFIX 前缀命中 → 按 FAKE_FAIL_RC 退出、
    # 可选 FAKE_FAIL_MSG 作为 gh stderr 文案（HTTP 状态码字样供分类判据）。
    if [ -n "${FAKE_FAIL_PREFIX:-}" ]; then
      case "$url" in
        "$FAKE_FAIL_PREFIX"*)
          [ -n "${FAKE_FAIL_MSG:-}" ] && echo "gh: $FAKE_FAIL_MSG" >&2
          exit "$FAKE_FAIL_RC"
          ;;
      esac
    fi
    case "$url" in
      */pulls/$FAKE_PR) cat "$FAKE_DIR/pull.json" ;;
      */commits/*/pulls) cat "$FAKE_DIR/pr_list.json" ;;
      */actions/workflows/*/runs\\?*) cat "$FAKE_DIR/runs.json" ;;
      */attempts/*/logs) cat "$FAKE_DIR/logs.zip" ;;
      *)
        echo "fake-gh: unexpected api url: $url" >&2
        exit 99
        ;;
    esac
    ;;
  run)
    if [ "${1:-}" = "rerun" ]; then
      echo "RERUN_CALLED ${2:-}" >> "$FAKE_CALLS"
      if [ -n "${FAKE_RERUN_EXIT:-}" ]; then
        exit "$FAKE_RERUN_EXIT"
      fi
      exit 0
    fi
    echo "fake-gh: unexpected gh run args: $*" >&2
    exit 99
    ;;
  *)
    echo "fake-gh: unexpected gh subcommand: $cmd" >&2
    exit 99
    ;;
esac
"""


def _qg_run(
    run_id: int,
    *,
    attempt: int = 1,
    status: str = "completed",
    conclusion: str | None = "failure",
    sha: str = SHA,
    name: str = "Quality Gate",
    event: str = "pull_request",
    pr: int = PR_NUMBER,
) -> dict:
    return {
        "id": run_id,
        "name": name,
        "event": event,
        "status": status,
        "conclusion": conclusion,
        "head_sha": sha,
        "run_attempt": attempt,
        "pull_requests": [{"number": pr}],
    }


def _write_runs_json(path: Path, runs: list[dict]) -> None:
    path.write_text(json.dumps({"total_count": len(runs), "workflow_runs": runs}))


def _write_logs_zip(path: Path, body: str) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("0_quality-gate.txt", "2026-10-28T01:49:00.0000000Z start\n" + body + "\n")


@pytest.fixture()
def fake_env(tmp_path: Path) -> Path:
    """搭 fake gh 环境：shim + fixtures 目录；返回 FAKE_DIR。"""
    shim_dir = tmp_path / "bin"
    shim_dir.mkdir()
    fake_dir = tmp_path / "fake"
    fake_dir.mkdir()
    shim = shim_dir / "gh"
    shim.write_text(FAKE_GH_TEMPLATE)
    shim.chmod(0o755)
    # 缺省 fixtures（happy path）；各测试按需覆盖。
    _write_runs_json(fake_dir / "runs.json", [_qg_run(101)])
    _write_logs_zip(fake_dir / "logs.zip", NOT_READY_LINE)
    (fake_dir / "pull.json").write_text(json.dumps({"number": PR_NUMBER, "head": {"sha": SHA}}))
    (fake_dir / "pr_list.json").write_text(json.dumps([{"number": PR_NUMBER}]))
    return fake_dir


def _run_script(
    tmp_path: Path,
    *,
    head_sha: str = SHA,
    pr_number: int | str = PR_NUMBER,
    max_attempts: str = "3",
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env.update(
        {
            "PATH": f"{tmp_path / 'bin'}:{env.get('PATH', '')}",
            "GH_TOKEN": "fake-token",
            "GITHUB_REPOSITORY": REPO,
            "UNLOCK_HEAD_SHA": head_sha,
            "UNLOCK_PR_NUMBER": str(pr_number),
            "MAX_QG_RERUN_ATTEMPTS": str(max_attempts),
            "FAKE_DIR": str(tmp_path / "fake"),
            "FAKE_CALLS": str(tmp_path / "fake" / "calls.log"),
            "FAKE_PR": str(PR_NUMBER),
        }
    )
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["bash", str(SCRIPT_PATH)],
        capture_output=True,
        text=True,
        env=env,
        cwd=tmp_path,
        timeout=120,
    )


def _rerun_calls(tmp_path: Path) -> list[str]:
    calls = (tmp_path / "fake" / "calls.log").read_text().splitlines()
    return [line for line in calls if line.startswith("RERUN_CALLED")]


class TestUnlockRerunBranches:
    """fake gh 行为测试五分支（VAL-S10-001/002 证据面）"""

    def test_not_ready_marker_is_rerun(self, tmp_path: Path, fake_env: Path) -> None:
        """NOT_READY 语义失败 + 全护栏通过 → rerun 该 run"""
        result = _run_script(tmp_path)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _rerun_calls(tmp_path) == ["RERUN_CALLED 101"]

    def test_cancelled_pending_timeout_run_is_rerun(self, tmp_path: Path, fake_env: Path) -> None:
        """F3 neutral 承载面：PR 腿 NOT_READY run 被 cancel（conclusion=
        cancelled）＋ attempt log 判别器认 NOT_READY → rerun（等待耗尽自愈链，
        VAL-QG-004 补终判通道）。"""
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, conclusion="cancelled")])
        result = _run_script(tmp_path)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _rerun_calls(tmp_path) == ["RERUN_CALLED 101"]

    def test_deadlock_cancelled_with_only_echo_pollution_is_rerun(
        self, tmp_path: Path, fake_env: Path
    ) -> None:
        """死锁活体判例（#826 run 45030323652 恒现复现，2026-11-22 诊断）。

        病症双缺陷之二：被 concurrency 砍死的 PR 腿 run 的 attempt log 从未
        打出判官真值 QG_RESULT 标记，唯一候选行全是 bash -x 对 yml 脚本文本
        的回显（带 ANSI 色码、行内容即源码本身），且其中一行回显的「值」恰是
        合法 JSON（missing_qg_result_line 合成帧）。旧判别器取「最后一条含
        标记的行」→ 命中回显假帧 outcome=FAILURE → 拒绝 rerun → 自愈链死。
        修复后判别器只认「裸 QG_RESULT 前缀」（回显行带 ANSI/RESULT_ 变量名
        噪声前缀不匹配）→ 无真值标记 → fail-closed 不 rerun（本判例）。
        wr 腿独立 concurrency 组（TestQualityGateConcurrency）根治砍杀源后，
        该形态不再新生；此判例锁定判别器对历史残局不误判。
        """
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, conclusion="cancelled")])
        # 按活体 zip 逐字节回放：/tmp/826a1.zip 内 1_quality-gate.txt 的全部
        # QG_RESULT 候选行（bash -x 回显三连，含 ANSI 色码与合成假帧）。
        polluted = "\n".join(
            [
                "2026-11-22T14:04:12.9288239Z \x1b[36;1m    # exit 2 \uff0d QG_RESULT\uff08missing_qg_result_line \u5373\u7ea2\uff09\u3002\u3010\u8f6c\u51fa\u3011",
                "2026-11-22T14:04:12.9352459Z \x1b[36;1mRESULT_LINE=$(echo \"$JUDGE_OUT\" | grep -E '^QG_RESULT=' | tail -n1 || true)\x1b[0m",
                '2026-11-22T14:04:12.9354678Z \x1b[36;1m  RESULT_LINE=\'QG_RESULT={"outcome":"FAILURE","reason":"missing_qg_result_line"}\'\x1b[0m',
                '2026-11-22T14:04:12.9356610Z \x1b[36;1mRESULT_JSON="${RESULT_LINE#QG_RESULT=}"\x1b[0m',
                "",
            ]
        )
        _write_logs_zip(fake_env / "logs.zip", polluted)
        result = _run_script(tmp_path)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _rerun_calls(tmp_path) == [], "回显污染帧不得驱动 rerun（假 FAILURE 帧非判官真值）"

    def test_echo_pollution_does_not_mask_true_not_ready_marker(
        self, tmp_path: Path, fake_env: Path
    ) -> None:
        """回显污染与真值标记共存（真值在前、回显在后＝活体日志时序）→
        判别器越过污染行取真值 NOT_READY → rerun。

        bash -x 回显时序：判官真值行由 `echo "$JUDGE_OUT"` 落日志后，yml
        脚本文本的 `RESULT_LINE=$(…)` 回显行才出现（源码回显恒在真值行之后
        ＋#826 死锁帧残局同款污染）。旧判别器取「最后一条候选」→ 命中回显
        行（假 FAILURE 值＋ANSI 尾巴）→ jq 解析爆错 → 拒绝 rerun——真值
        NOT_READY 在场仍死锁。修复判别器：逐候选行 json.loads＋outcome 键
        校验、取最后一条可解析——纯噪声行天然解析失败被跳过。
        """
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, conclusion="cancelled")])
        truth_then_pollution = "\n".join(
            [
                NOT_READY_LINE,
                "2026-11-22T14:04:12.9352459Z \x1b[36;1mRESULT_LINE=$(echo \"$JUDGE_OUT\" | grep -E '^QG_RESULT=' | tail -n1 || true)\x1b[0m",
                '2026-11-22T14:04:12.9354678Z \x1b[36;1m  RESULT_LINE=\'QG_RESULT={"outcome":"FAILURE","reason":"missing_qg_result_line"}\'\x1b[0m',
                '2026-11-22T14:04:12.9356610Z \x1b[36;1mRESULT_JSON="${RESULT_LINE#QG_RESULT=}"\x1b[0m',
                "",
            ]
        )
        _write_logs_zip(fake_env / "logs.zip", truth_then_pollution)
        result = _run_script(tmp_path)
        assert result.returncode == 0, result.stdout + result.stderr
        assert _rerun_calls(tmp_path) == ["RERUN_CALLED 101"], (
            "真值 NOT_READY 标记须越过其后回显污染行被采纳（取最后一条可解析）"
        )

    def test_last_parseable_marker_wins_over_stale_earlier_line(
        self, tmp_path: Path, fake_env: Path
    ) -> None:
        """多条真值标记 → 取最后一条可解析（judge 重试/补写时序语义）。"""
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, conclusion="cancelled")])
        earlier_not_ready = NOT_READY_LINE
        later_failure = FAILURE_LINE
        _write_logs_zip(fake_env / "logs.zip", earlier_not_ready + "\n" + later_failure + "\n")
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []
        assert "real FAILURE" in result.stdout

    def test_cancelled_without_not_ready_marker_fail_closed(
        self, tmp_path: Path, fake_env: Path
    ) -> None:
        """cancelled 候选但 attempt log 无 NOT_READY 标记（人工取消/残局）→
        fail-closed 不 rerun——判别器守门，非 NOT_READY 残局不得被踢。"""
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, conclusion="cancelled")])
        _write_logs_zip(fake_env / "logs.zip", "no structured marker here\n")
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_cancelled_real_failure_marker_never_rerun(
        self, tmp_path: Path, fake_env: Path
    ) -> None:
        """cancelled 候选但判别器读出 outcome=FAILURE → 永不自动 rerun
        （真红冻结语义跨承载面不变）。"""
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, conclusion="cancelled")])
        _write_logs_zip(fake_env / "logs.zip", FAILURE_LINE)
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []
        assert "real FAILURE" in result.stdout

    def test_real_failure_never_rerun(self, tmp_path: Path, fake_env: Path) -> None:
        """judge 真 FAILURE（peer 齐后判红）→ 永不自动 rerun"""
        _write_logs_zip(fake_env / "logs.zip", FAILURE_LINE)
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_unreadable_marker_fail_closed(self, tmp_path: Path, fake_env: Path) -> None:
        """标记不可读（log 无 QG_RESULT 行）→ fail-closed 不 rerun"""
        _write_logs_zip(fake_env / "logs.zip", "no structured marker here\n")
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []
        assert "unlock-rerun" in result.stdout

    def test_corrupt_log_fail_closed(self, tmp_path: Path, fake_env: Path) -> None:
        """log 拉取损坏（非 zip）→ fail-closed 不 rerun"""
        (fake_env / "logs.zip").write_bytes(b"not a zip file at all")
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_log_fetch_transient_failure_is_notice_not_red(
        self, tmp_path: Path, fake_env: Path
    ) -> None:
        """log 拉取 gh 瞬时故障（rc≠0）→ ::notice + exit 0，不翻红 wr-QG（架构 §3）。

        set -e 下未包裹的 gh api 会以 gh 退出码杀掉脚本 → job 红 → wr-QG
        conclusion=failure → 压制 kick-after-qg 链（droid-review.yml 只认
        conclusion == 'success'）。冻结语义：拉取失败 = 标记不可读的子情形，
        notice 后走 fail-closed 不 rerun，job 出口保持绿。
        """
        shim_dir = tmp_path / "bin"
        # wrapper 目录排在 fake bin 之前且可执行文件必须同名 gh（shadow 真正解析到的 gh）
        wrapper_dir = tmp_path / "bin-front"
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "gh"
        fake_gh = shim_dir / "gh"
        # 包装真 fake gh：logs URL 返回 1，其余透传。
        wrapper.write_text(
            "#!/usr/bin/env bash\n"
            'for a in "$@"; do case "$a" in */attempts/*/logs) exit 1 ;; esac; done\n'
            f'exec "{fake_gh}" "$@"\n'
        )
        wrapper.chmod(0o755)
        result = _run_script(
            tmp_path,
            extra_env={"PATH": f"{wrapper_dir}:{shim_dir}:{os.environ.get('PATH', '')}"},
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::notice::" in result.stdout, "瞬时故障必须发 notice（fail-closed 契约）"
        assert _rerun_calls(tmp_path) == []

    def test_attempt_cap_blocks_rerun(self, tmp_path: Path, fake_env: Path) -> None:
        """run_attempt == 上限（3）→ 不 rerun（VAL-S10-002 防风暴）"""
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, attempt=3)])
        _write_logs_zip(fake_env / "logs.zip", NOT_READY_LINE)
        result = _run_script(tmp_path, max_attempts="3")
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_attempt_below_cap_reruns(self, tmp_path: Path, fake_env: Path) -> None:
        """边界：run_attempt = 上限-1 → 允许 rerun"""
        _write_runs_json(fake_env / "runs.json", [_qg_run(101, attempt=2)])
        result = _run_script(tmp_path, max_attempts="3")
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == ["RERUN_CALLED 101"]

    def test_inflight_run_not_kicked(self, tmp_path: Path, fake_env: Path) -> None:
        """同 SHA 有未完成 QG run → 不碰（与 cancel-in-progress 互斥安全）"""
        _write_runs_json(
            fake_env / "runs.json",
            [_qg_run(101), _qg_run(202, attempt=2, status="in_progress", conclusion=None)],
        )
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_tip_drift_not_rerun(self, tmp_path: Path, fake_env: Path) -> None:
        """失败 run head_sha != PR 当前 head → 不踢旧 run"""
        (fake_env / "pull.json").write_text(
            json.dumps({"number": PR_NUMBER, "head": {"sha": SHA_NEXT}})
        )
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_newer_success_idempotent_skip(self, tmp_path: Path, fake_env: Path) -> None:
        """同 SHA 已有更高 attempt 的 success → 幂等 skip"""
        _write_runs_json(
            fake_env / "runs.json",
            [
                _qg_run(101),
                _qg_run(301, attempt=2, conclusion="success"),
            ],
        )
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_no_candidate_is_quiet_skip(self, tmp_path: Path, fake_env: Path) -> None:
        """无可 rerun 的 failure run（如已自愈）→ 安静 skip，不报错"""
        _write_runs_json(fake_env / "runs.json", [])
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == []

    def test_pr_envelope_drift_falls_back_to_commit_lookup(
        self, tmp_path: Path, fake_env: Path
    ) -> None:
        """wr 信封缺 PR 号 → 按 head_sha 反查 PR（kick-after-qg 同款），成功 rerun"""
        result = _run_script(tmp_path, pr_number="")
        assert result.returncode == 0, result.stdout + result.stderr
        assert _rerun_calls(tmp_path) == ["RERUN_CALLED 101"]

    def test_unresolvable_pr_is_structural_error(self, tmp_path: Path, fake_env: Path) -> None:
        """信封缺号且反查失败 → 结构性错误 ::error exit 1（不静默绿）"""
        (fake_env / "pr_list.json").write_text("[]")
        result = _run_script(tmp_path, pr_number="")
        assert result.returncode == 1
        assert "::error::" in result.stdout
        assert _rerun_calls(tmp_path) == []


class TestGhCallFailureClassification:
    """T-QG6：gh 调用失败三态分类（死因码⑤ 结构性 / 瞬时 / 既有护栏不动）。

    病灶：set -euo pipefail 下未包 set +e 的 gh/jq 调用（PR 解析反查、PR
    head 复查、runs 快照等）遇瞬时 gh 故障即以 gh 退出码杀红本 job →
    wr-QG conclusion 翻红 → 压制 kick-after-qg 链。修复（S2）按 log 拉取段
    显式 rc 捕获先例补防护，分类判据：

    * 结构性（gh rc=4 / HTTP 401·403 认证权限）→ ::error:: + exit 1，
      不静默绿退；
    * 瞬时（HTTP 5xx / 网络超时 / 其余 rc）→ ::notice:: log + 绿退 exit 0
      （等下次上游 completed 事件自驱重试，设计内自愈）；
    * 既有护栏不动：log 拉取段瞬时子情形（:229 用例）、PR 解析不可解
      结构性（:322 用例）、rerun 派发失败 ::error exit 1 语义保持。
    """

    # 结构性：认证/权限类故障（gh rc=4 或 HTTP 401/403 文案）。
    STRUCTURAL_CASES = {
        "gh_rc4": ("4", ""),
        "http_401": ("1", "Not Found (HTTP 401)"),
        "http_403": ("1", "Forbidden (HTTP 403)"),
    }

    @pytest.mark.parametrize(
        ("rc", "msg"),
        sorted(STRUCTURAL_CASES.values()),
        ids=sorted(STRUCTURAL_CASES),
    )
    def test_structural_failures_error_exit1(
        self,
        tmp_path: Path,
        fake_env: Path,
        rc: str,
        msg: str,
    ) -> None:
        """认证/权限故障（PR head 复查点注入）→ ::error:: + exit 1，不静默绿退。"""
        result = _run_script(
            tmp_path,
            extra_env={
                "FAKE_FAIL_PREFIX": f"repos/{REPO}/pulls/{PR_NUMBER}",
                "FAKE_FAIL_RC": rc,
                "FAKE_FAIL_MSG": msg,
            },
        )
        assert result.returncode == 1, f"结构性故障必须红退（rc={rc}, msg={msg!r})"
        assert "::error::" in result.stdout, f"结构性故障必须发 ::error::（rc={rc}）"
        assert _rerun_calls(tmp_path) == []

    # 瞬时：网络抖动/服务端故障（HTTP 5xx 文案、其余 rc）。
    TRANSIENT_CASES = {
        "http_502": ("1", "upstream hiccup (HTTP 502)"),
        "http_500": ("1", "server error (HTTP 500)"),
        "http_503": ("1", "service unavailable (HTTP 503)"),
        "network_timeout": ("28", "curl: (28) operation timed out"),
        "other_rc": ("18", "transfer closed with bytes remaining"),
    }

    @pytest.mark.parametrize(
        ("rc", "msg"),
        sorted(TRANSIENT_CASES.values()),
        ids=sorted(TRANSIENT_CASES),
    )
    def test_transient_failures_notice_exit0(
        self,
        tmp_path: Path,
        fake_env: Path,
        rc: str,
        msg: str,
    ) -> None:
        """瞬时故障 → ::notice:: log + 绿退 exit 0（等下次上游事件自愈）。"""
        result = _run_script(
            tmp_path,
            extra_env={
                "FAKE_FAIL_PREFIX": f"repos/{REPO}/pulls/{PR_NUMBER}",
                "FAKE_FAIL_RC": rc,
                "FAKE_FAIL_MSG": msg,
            },
        )
        assert result.returncode == 0, f"瞬时故障必须绿退（rc={rc}, msg={msg!r}）"
        assert "::notice::" in result.stdout, f"瞬时故障必须发 ::notice::（rc={rc}）"
        assert "::error::" not in result.stdout
        assert _rerun_calls(tmp_path) == []

    def test_success_path_behavior_unchanged(self, tmp_path: Path, fake_env: Path) -> None:
        """无故障注入 → 成功路径行为不变（NOT_READY → rerun 101）。"""
        result = _run_script(tmp_path)
        assert result.returncode == 0
        assert _rerun_calls(tmp_path) == ["RERUN_CALLED 101"]


class TestWorkflowSurface:
    """quality-gate.yml unlock-rerun job 结构契约（pull_request 腿零改动）"""

    @pytest.fixture(scope="class")
    def qg(self) -> dict:
        return yaml.safe_load(WORKFLOW_PATH.read_text())

    def test_triggers_untouched(self, qg: dict) -> None:
        triggers = qg.get(True, {}) or qg.get("on", {})
        assert triggers["pull_request"]["branches"] == ["main"]
        assert triggers["pull_request"]["types"] == [
            "opened",
            "synchronize",
            "reopened",
            "ready_for_review",
        ], "早拍腿触发面不得改动（fail-closed 原样）"
        assert triggers["workflow_run"]["workflows"] == ["CI", "QA"]
        assert triggers["workflow_run"]["types"] == ["completed"]

    def test_unlock_rerun_job_declared(self, qg: dict) -> None:
        job = qg["jobs"]["unlock-rerun"]
        assert job["name"] == "unlock-rerun"
        # rerun attempt 重新入同 PR concurrency 组（cancel-in-progress），
        # 必须编排在本 wr run 的 judge 腿之后，避免互砍自身所在 run。
        assert job["needs"] == ["quality-gate"]
        # 架构 §3 触发语义：judge 腿成功由 needs:[quality-gate] 编码；if 只保留
        # 对 CI/QA 上游有意义的语境子句。本 workflow wr 触发面只有 [CI,QA]，
        # github.event.workflow_run.name 永不等于 'Quality Gate'——引用它条件永假
        # （曾致 job 死路），conclusion 子句同理描述上游而非本腿。
        job_if = job["if"]
        for fragment in (
            "github.event_name == 'workflow_run'",
            "github.event.workflow_run.event == 'pull_request'",
            "github.event.workflow_run.head_repository.full_name == github.repository",
        ):
            assert fragment in job_if, f"unlock-rerun if 缺少判别子句: {fragment}"
        assert "github.event.workflow_run.name ==" not in job_if, (
            "unlock-rerun if 禁止引用上游名（本 workflow 只听 [CI,QA]，'Quality Gate' 永假）"
        )
        assert "github.event.workflow_run.conclusion" not in job_if, (
            "unlock-rerun if 禁止引用上游 conclusion（CI/QA 上游结论与 judge 腿无关，"
            "judge 成功已由 needs 编码）"
        )

    def test_unlock_rerun_budget_and_permissions(self, qg: dict) -> None:
        job = qg["jobs"]["unlock-rerun"]
        assert job["runs-on"] == ["pve-linux"], "薄腿不落 hosted（退役裁定）"
        assert job["timeout-minutes"] == 5
        assert job["permissions"]["actions"] == "write"
        assert job["permissions"]["pull-requests"] == "read"
        assert job["permissions"]["contents"] == "read"

    def test_unlock_rerun_invokes_script_with_frozen_inputs(self, qg: dict) -> None:
        job = qg["jobs"]["unlock-rerun"]
        steps = job["steps"]
        assert any(
            "scripts/quality_gate_unlock_rerun.sh" in (step.get("run") or "") for step in steps
        ), "unlock-rerun 必须单源调用 scripts/quality_gate_unlock_rerun.sh"
        env: dict = {}
        for step in steps:
            env.update(step.get("env") or {})
        assert env.get("UNLOCK_HEAD_SHA") == "${{ github.event.workflow_run.head_sha }}"
        assert (
            env.get("UNLOCK_PR_NUMBER")
            == "${{ github.event.workflow_run.pull_requests[0].number }}"
        )
        assert env.get("MAX_QG_RERUN_ATTEMPTS") == "${{ vars.MAX_QG_RERUN_ATTEMPTS || '3' }}"

    def test_native_max_attempts_literal_not_reintroduced(self, qg: dict) -> None:
        """旧轮询 MAX_ATTEMPTS 不得回潮（既有契约，脚本侧键名不同名）"""
        assert "MAX_ATTEMPTS" not in WORKFLOW_PATH.read_text()


class TestWorkflowRunListenerConsistency:
    """静态一致性契约：workflow_run if 片段监听域自洽。

    机制：github.event.workflow_run 永远描述「本 workflow 自身 on.workflow_run.
    workflows 列表里」的上游。因此任何 job if 中 `workflow_run.name == 'X'`
    片段的 X 必须在本 workflow 自身监听列表内，否则条件对所有事件永假——
    该缺陷曾让 S10 unlock-rerun 死透（从 droid-review.yml 拷贝 kick-after-qg
    的 if 却未换监听语境）。契约对两个 wr 工作流都生效，防止单侧改好另一侧
    再犯。
    """

    CONSISTENCY_SURFACES = [
        (WORKFLOW_PATH, ("unlock-rerun",)),
        (
            REPO_ROOT / ".github" / "workflows" / "droid-review.yml",
            ("kick-after-qg",),
        ),
    ]

    def _workflow_run_names(self, doc: dict) -> list[str]:
        triggers = doc.get(True, {}) or doc.get("on", {}) or {}
        wr = triggers.get("workflow_run") or {}
        workflows = wr.get("workflows") or []
        assert workflows, "被测 workflow 必须声明 on.workflow_run.workflows"
        return workflows

    def _job_if_fragments_with_names(self, job_if: str) -> list[str]:
        """抽取 if 表达式中 workflow_run.name == 'X' 片段的 X（跨 YAML 折叠行）。"""
        normalized = " ".join(job_if.split())
        return re.findall(r"workflow_run\.name\s*==\s*'([^']+)'", normalized)

    @pytest.mark.parametrize(
        "workflow_path,jobs", CONSISTENCY_SURFACES, ids=[p.name for p, _ in CONSISTENCY_SURFACES]
    )
    def test_wr_name_clause_within_own_trigger_list(
        self, workflow_path: Path, jobs: tuple[str, ...]
    ) -> None:
        doc = yaml.safe_load(workflow_path.read_text())
        listened = self._workflow_run_names(doc)
        for job_name in jobs:
            assert job_name in doc["jobs"], f"{workflow_path.name} 缺少 job {job_name}"
            job_if = doc["jobs"][job_name].get("if") or ""
            for referenced in self._job_if_fragments_with_names(job_if):
                assert referenced in listened, (
                    f"{workflow_path.name} job {job_name} if 引用 workflow_run.name == "
                    f"'{referenced}'，但本 workflow 只监听 {listened}——条件永假（死路）"
                )


class TestScriptContract:
    """脚本自身契约：gh api 禁内联 jq、判别器通道、可执行位"""

    def test_gh_api_lines_have_no_inline_jq_or_arg(self) -> None:
        for line in SCRIPT_PATH.read_text().splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if "gh api" in line:
                assert "--jq" not in line, f"gh api 禁内联 --jq: {line}"
                assert "--argjson" not in line, f"gh api 禁内联 --argjson: {line}"
                assert "--arg " not in line, f"gh api 禁内联 --arg: {line}"

    def test_marker_channel_is_structured_qg_result(self) -> None:
        text = SCRIPT_PATH.read_text()
        assert "QG_RESULT=" in text, "判别器必须走 QG_RESULT 结构化标记"
        assert "NOT_READY" in text

    def test_script_is_executable(self) -> None:
        mode = SCRIPT_PATH.stat().st_mode
        assert mode & stat.S_IXUSR, "scripts/ 下脚本应保留可执行位"

    def test_snap2_as_binding_parenthesized_for_jq17(self) -> None:
        """Q06 第二趟双投影的 $attempt as 绑定必须括号化。

        jq 1.7.1（CI 锁版）对 unparenthesized `... // 0 as $attempt` 的
        @tsv 只输出首字段，NEWER_SUCCESS 丢值为 0，导致同 SHA 已有更高
        attempt 的 success 时误触发 rerun（run 47052411174 红帧）。括号化
        `([...][0] // 0) as $attempt` 后两字段在 1.7.1/1.8.1 双版本均完整；
        本测试钉死括号形态，防未括号化写法回潮。
        """
        text = SCRIPT_PATH.read_text()
        assert "as $attempt" in text, "SNAP2 as 绑定缺席"
        # 括号形态：([...][0] // 0) as $attempt
        parenthesized = (
            "([.workflow_runs[] | select(.id == $id) | (.run_attempt // 0)][0] // 0) as $attempt"
        )
        assert parenthesized in text, (
            "SNAP2 as 绑定必须括号化（jq 1.7.1 @tsv 双字段一致性）——"
            "未括号化写法会让 NEWER_SUCCESS 丢值，误触发 rerun"
        )
        # 负对照：不可出现未括号化的裸绑定回潮
        unparenthesized = (
            "[.workflow_runs[] | select(.id == $id) | (.run_attempt // 0)][0] // 0 as $attempt"
        )
        assert unparenthesized not in text, "未括号化 SNAP2 as 绑定回潮（jq 1.7.1 红帧复发）"
