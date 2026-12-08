r"""kick 壳调用段契约直测（刀1 1b M-PUB T-P2，死因码 ⑧ kick_rerun_missing_target 承接）.

真缺口四项（P7 收窄口径：:163/:169 已由 test_droid_review_shell_contract.py
:236-241 与 test_kick_after_qg_empty_envelope.py:186/:349 覆盖，本文件不重复）：
1. rc 转发——kick 短路脚本非零退出码必须透传为 step 退出码（禁吞）
2. 空 stdout 短退——resolve miss（空 stdout + rc 0）→ exit 0 短退，零 PR notice
3. 空 stdout 短退的 notice 语义——解析产出缺 PR 号段（无 tab 分隔）→
   ::notice::kick-after-qg 零 PR 短退
4. ⑧ ::error:: 无靶显式红——无 PRT run 且无在飞腿路径必须 ::error:: + 非零
   退出，防静默 exit 0 漂移（watchdog NOTES 教训）

静态断言：droid-review.yml 含 kick_after_qg_empty_envelope.sh 调用锚与
::error::kick-after-qg 无靶锚（跑 shipped run 段行为账前先锁锚在位）。
"""

import os
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SHELL_YML = REPO_ROOT / ".github" / "workflows" / "droid-review.yml"
KICK_SCRIPT = REPO_ROOT / "scripts" / "kick_after_qg_empty_envelope.sh"

pytestmark = pytest.mark.business_policy


def _kick_rerun_run_script() -> str:
    """Shipped kick step body from droid-review.yml（唯一 closed-skip 运行时来源，
    抽取方式沿 test_kick_after_qg_empty_envelope.py:186）。"""
    kick = yaml.safe_load(SHELL_YML.read_text(encoding="utf-8"))["jobs"]["kick-after-qg"]
    for step in kick.get("steps") or []:
        name = str(step.get("name", ""))
        if "Rerun pull_request_target" in name or "rerun" in name.lower():
            run = step.get("run")
            assert isinstance(run, str) and run.strip(), "kick rerun step missing run"
            return run
    raise AssertionError("kick-after-qg missing Rerun pull_request_target step")


def _empty_envelope_segment(shipped: str) -> str:
    """抽取 S5 空信封调用段（脚本调用起 → PR 号段解析完）。

    起点锚：`RESOLVE_OUT="$(bash scripts/kick_after_qg_empty_envelope.sh)"`；
    终点锚：单次拉取 PR 注释（state 探测段之前，与 closed-skip 抽取同族）。
    """
    m = re.search(r"(\n\s*set \+e\s*\n.*?)(?=\n\s*# 单次拉取 PR：)", shipped, re.DOTALL)
    assert m, "shipped kick run 缺少 S5 空信封调用段（RESOLVE_OUT 调用）"
    segment = m.group(1)
    # 窗口止于下一条注释；外层非空信封 if 的收口 fi 若被含入则去尾（去后 if/fi 配平）
    return re.sub(r"\n[ \t]*fi[ \t]*\Z", "", segment)


def _run_segment(segment: str, fake_kick: str) -> subprocess.CompletedProcess:
    """在临时目录内跑 shipped 调用段；kick 脚本用 fake 顶替。

    shipped 段以仓内相对路径 `bash scripts/kick_after_qg_empty_envelope.sh`
    解析（cwd 相对），故 fake 落在 `<cwd>/scripts/` 同位。
    """
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        scripts_dir = td_path / "scripts"
        scripts_dir.mkdir()
        fake = scripts_dir / "kick_after_qg_empty_envelope.sh"
        fake.write_text(fake_kick, encoding="utf-8")
        fake.chmod(0o755)
        env = {
            **os.environ,
            "GITHUB_REPOSITORY": "hdot123/infraro-core",
            "QG_RUN_ID": "12345",
            "ENVELOPE_SHA": "a" * 40,
            "QG_UPSTREAM_EVENT": "workflow_run",
        }
        wrapper = textwrap.dedent(
            f"""\
            set -euo pipefail
            PR_NUMBER=""
            HEAD_SHA=""
            {segment}
            echo "REACHED-AFTER-SEGMENT PR=$PR_NUMBER SHA=$HEAD_SHA"
            """
        )
        return subprocess.run(
            ["bash", "-c", wrapper],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(td_path),
            check=False,
        )


class TestKickShellCallSegmentStaticAnchors:
    def test_shell_yaml_contains_kick_script_call(self):
        shipped = _kick_rerun_run_script()
        assert "kick_after_qg_empty_envelope.sh" in shipped

    def test_shell_yaml_contains_no_target_explicit_red(self):
        """⑧ 无靶显式红锚在位（::error::kick-after-qg + no pull_request_target run）。"""
        shipped = _kick_rerun_run_script()
        assert "::error::kick-after-qg: no pull_request_target run" in shipped

    def test_kick_script_exists(self):
        assert KICK_SCRIPT.exists()


class TestKickShellCallSegmentBehavior:
    def test_rc_forwarded_from_kick_script(self):
        """缺口①：kick 脚本非零退出码必须透传（set -e 语境下 step 红同码）。"""
        shipped = _kick_rerun_run_script()
        segment = _empty_envelope_segment(shipped)
        # 机制静态锁：转发必须经 set +e / rc 捕获 / 显式 exit 通道（禁裸 errexit 侥幸）
        assert "set +e" in segment
        assert "resolve_rc=$?" in segment
        assert 'exit "$resolve_rc"' in segment
        cp = _run_segment(segment, fake_kick='echo "probe noise" >&2; exit 7\n')
        assert cp.returncode == 7, f"rc not forwarded: rc={cp.returncode} out={cp.stdout!r}"
        assert "REACHED-AFTER-SEGMENT" not in cp.stdout

    def test_empty_stdout_short_circuit_exit_zero(self):
        """缺口②：resolve miss（rc 0 + 空 stdout）→ exit 0 短退，零 PR notice。"""
        segment = _empty_envelope_segment(_kick_rerun_run_script())
        cp = _run_segment(segment, fake_kick='echo "nothing to kick" >&2\nexit 0\n')
        assert cp.returncode == 0
        assert cp.stdout.strip() == "", f"expected silent short-circuit, got {cp.stdout!r}"
        assert "REACHED-AFTER-SEGMENT" not in cp.stdout
        assert "::notice::" not in cp.stdout and "::notice::" not in cp.stderr

    def test_no_pr_segment_notice_short_circuit(self):
        """缺口③：产出缺 PR 号段（无 tab）→ ::notice::kick-after-qg 零 PR 短退。"""
        segment = _empty_envelope_segment(_kick_rerun_run_script())
        cp = _run_segment(segment, fake_kick='printf "no-pr-shape\\n"; exit 0\n')
        assert cp.returncode == 0
        assert "REACHED-AFTER-SEGMENT" not in cp.stdout
        out = cp.stdout + cp.stderr
        assert "::notice::kick-after-qg" in out
        assert "no PR" in out or "no-pr" in out or "empty-envelope resolve" in out

    def test_pr_sha_shape_parsed_and_forwarded(self):
        """对照面（非缺口）：`PR\\tSHA` 形状产出被解析续走（PR/SHA 变量注入）。"""
        segment = _empty_envelope_segment(_kick_rerun_run_script())
        sha = "b" * 40
        cp = _run_segment(segment, fake_kick=f'printf "42\\t{sha}\\n"; exit 0\n')
        assert cp.returncode == 0
        assert "REACHED-AFTER-SEGMENT PR=42" in cp.stdout
        assert f"SHA={'b' * 40}" in cp.stdout

    def test_no_target_path_explicit_red_not_silent_exit_zero(self):
        """缺口④（⑧）：无 PRT run 且无在飞腿路径 → ::error:: 显式红 + exit 1，
        静默 exit 0 漂移即红。锁 shipped 无靶窗三要素：RUN_ID 空 → LIVE_ID 空 →
        ::error:: + exit 1。"""
        shipped = _kick_rerun_run_script()
        m = re.search(
            r'if \[ -z "\$RUN_ID" \]; then(.*?)\n\s*fi\n\s*echo "Rerunning',
            shipped,
            re.DOTALL,
        )
        assert m, "shipped kick run 缺少无靶窗（RUN_ID 空判定）"
        window = m.group(1)
        assert "LIVE_ID" in window, "无靶窗缺在飞腿兜底探测（LIVE_ID）"
        assert "::error::kick-after-qg: no pull_request_target run" in window
        assert "exit 1" in window
        # ::error:: 尾线后禁 exit 0 旁路（静默绿漂移面）；窗内合法 exit 0 仅
        # 「在飞腿让行」分支（live run 保留，设计内），不得出现在显式红之后。
        red_idx = window.index("::error::kick-after-qg: no pull_request_target run")
        tail = window[red_idx:]
        assert not re.search(r"exit\s+0", tail), "无靶显式红之后含 exit 0 旁路——静默绿漂移回归面"
