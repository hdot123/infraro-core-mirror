"""Gate 4 行为特征化测试（T-QG2，M-QG 拆单二 · 刀2-MQ-B #714）

特征化锁现状（落地即绿，不引入生产改动）：锁
``substrate/gates/gate4_timing_bootstrap.py`` 的既有行为面——

* ``check_bootstrap``（gate4_timing_bootstrap.py:48-53）三分支：
  bootstrap 缺失红 / 非执行位红（chmod +x 文案）/ ``--dry-run`` 非零退出红；
  缺失分支提前返回，不再执行 dry-run；
* ``--dry-run`` 通过语义（scripts/bootstrap-substrate.sh:12/:30/:76）：
  exit 0 = bring-up path verified（dry-run plan complete），
  每件只打印不执行（"dry-run complete: no changes were made"）；
* ``measure_hot_start``（gate4_timing_bootstrap.py:67）行为特征化：
  步序列 = bootstrap ``--dry-run`` 打头 + 五道门逐脚本（自身除外）、
  步级 ``TimeoutExpired`` 降为 error 行不炸进程、预算内零 error；
  **缩窄注记**：不锁计时阈值本身（``HOT_START_BUDGET_SECONDS`` 的数值
  漂移属调参非行为），也不对真实耗时与预算的比较结果做断言。

与既有闸门测试同型（test_gate1_fail_closed.py / test_gate3_release_window.py）：
全部用例走 mock / tmp fixture，零网络依赖，不调用 ``gh``。
"""

from __future__ import annotations

import subprocess
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GATES_DIR = REPO_ROOT / "substrate" / "gates"

if str(GATES_DIR) not in sys.path:
    sys.path.insert(0, str(GATES_DIR))

import gate4_timing_bootstrap  # noqa: E402

pytestmark = pytest.mark.business_policy

# 仓内权威 bootstrap（存在性/路径面；执行位与 dry-run 行为按用例分别 patch）。
REAL_BOOTSTRAP = REPO_ROOT / "scripts" / "bootstrap-substrate.sh"
# 缺失分支 fixture：必须仍在 REPO_ROOT 之下——错误文案走
# ``BOOTSTRAP.relative_to(REPO_ROOT)``，仓外绝对路径会 ValueError（生产面
# BOOTSTRAP 恒在仓内，该分支实际可达域即仓内缺件）。
MISSING_BOOTSTRAP = REPO_ROOT / "scripts" / "bootstrap-substrate-missing-fixture.sh"

_DRY_RUN_OK = SimpleNamespace(returncode=0, stderr="")
_DRY_RUN_FAIL = SimpleNamespace(returncode=1, stderr="boom: item red\n")


def _capture_check_bootstrap(
    bootstrap: Path, *, os_access: bool, run_result: object
) -> tuple[list[str], str]:
    """在给定 patch 面下跑 ``check_bootstrap``，返回 (errors, stdout)。"""
    errors: list[str] = []
    buffer = StringIO()
    with (
        redirect_stdout(buffer),
        patch.object(gate4_timing_bootstrap, "BOOTSTRAP", bootstrap),
        patch.object(gate4_timing_bootstrap, "os_access", return_value=os_access),
        patch.object(gate4_timing_bootstrap, "run", return_value=run_result),
    ):
        gate4_timing_bootstrap.check_bootstrap(errors)
    return errors, buffer.getvalue()


class TestCheckBootstrapCharacterization:
    """check_bootstrap 三分支现状（gate4_timing_bootstrap.py:48-53）。"""

    def test_bootstrap_missing_is_red_and_stops_before_dry_run(self) -> None:
        """缺失 → 错误行（仓内相对路径文案），提前返回不再跑 dry-run。"""
        errors, out = _capture_check_bootstrap(
            MISSING_BOOTSTRAP, os_access=True, run_result=_DRY_RUN_FAIL
        )

        assert errors == [
            "bootstrap script missing: scripts/bootstrap-substrate-missing-fixture.sh"
        ], f"缺失分支文案漂移；实际 errors={errors!r}"
        # 提前返回证据：即便 dry-run 面非零退出也未执行（无 "exited" 文案、无 OK 行）
        assert not any("exited" in e for e in errors)
        assert "- bootstrap --dry-run: OK" not in out

    def test_bootstrap_not_executable_is_red_and_dry_run_still_runs(self) -> None:
        """非执行位 → chmod +x 文案一行；dry-run 仍照常执行（不因执行位短路）。"""
        errors, out = _capture_check_bootstrap(
            REAL_BOOTSTRAP, os_access=False, run_result=_DRY_RUN_OK
        )

        assert errors == ["bootstrap script is not executable (chmod +x required)"], (
            f"非执行位文案漂移；实际 errors={errors!r}"
        )
        assert "- bootstrap --dry-run: OK" in out, "执行位红不得短路 dry-run 执行"

    def test_bootstrap_dry_run_nonzero_exit_is_red_with_stderr(self) -> None:
        """``--dry-run`` 非零退出 → 红行携带退出码与 stderr 摘要（:300 截断内）。"""
        errors, out = _capture_check_bootstrap(
            REAL_BOOTSTRAP, os_access=True, run_result=_DRY_RUN_FAIL
        )

        assert len(errors) == 1, f"应恰好一条 dry-run 红；实际 errors={errors!r}"
        assert "bootstrap --dry-run exited 1" in errors[0]
        assert "boom: item red" in errors[0], "stderr 摘要必须随红行披露"
        assert "- bootstrap --dry-run: OK" not in out

    def test_bootstrap_dry_run_pass_prints_ok(self) -> None:
        """``--dry-run`` exit 0 = plan complete（bootstrap-substrate.sh:12/:76）。"""
        errors, out = _capture_check_bootstrap(
            REAL_BOOTSTRAP, os_access=True, run_result=_DRY_RUN_OK
        )

        assert errors == [], f"dry-run 通过不得记 error；实际 errors={errors!r}"
        assert "- bootstrap --dry-run: OK" in out


class TestOsAccessExecutableBit:
    """``os_access``（gate4_timing_bootstrap.py:63-64）执行位判定现状。"""

    def test_no_execute_bit_is_false(self, tmp_path: Path) -> None:
        script = tmp_path / "bootstrap-fixture.sh"
        script.write_text("#!/bin/sh\n", encoding="utf-8")
        script.chmod(0o644)
        assert gate4_timing_bootstrap.os_access(script) is False

    def test_any_execute_bit_is_true(self, tmp_path: Path) -> None:
        script = tmp_path / "bootstrap-fixture.sh"
        script.write_text("#!/bin/sh\n", encoding="utf-8")
        script.chmod(0o755)
        assert gate4_timing_bootstrap.os_access(script) is True


class TestMeasureHotStartCharacterization:
    """measure_hot_start 行为特征化（gate4_timing_bootstrap.py:67）。

    缩窄注记（工单正文逐字）：不锁计时阈值本身——阈值漂移属调参非行为；
    以下断言只覆盖步序列、步级超时降级与预算内零 error 三个行为面。
    """

    @staticmethod
    def _run_hot_start(run_stub) -> tuple[list[str], str]:
        errors: list[str] = []
        buffer = StringIO()
        with (
            redirect_stdout(buffer),
            patch.object(gate4_timing_bootstrap, "BOOTSTRAP", REAL_BOOTSTRAP),
            patch.object(gate4_timing_bootstrap, "run", side_effect=run_stub),
        ):
            gate4_timing_bootstrap.measure_hot_start(errors)
        return errors, buffer.getvalue()

    def test_steps_lead_with_bootstrap_dry_run_then_each_gate(self) -> None:
        """步序列：bootstrap ``--dry-run`` 打头，随后逐门脚本（gate4 自身除外）。"""
        cmds: list[list[str]] = []

        def _recorder(cmd, cwd=None, timeout=120):  # noqa: ARG001 生产面签名镜像
            cmds.append([str(part) for part in cmd])
            return SimpleNamespace(returncode=0)

        errors, out = self._run_hot_start(_recorder)

        assert errors == [], f"全步通过不得记 error；实际 errors={errors!r}"
        assert cmds, "至少应执行 bootstrap dry-run 一步"
        assert cmds[0] == ["bash", str(REAL_BOOTSTRAP), "--dry-run"], (
            f"首步必须是 bootstrap --dry-run；实际 cmds[0]={cmds[0]!r}"
        )
        gate_targets = [Path(c[1]).name for c in cmds[1:]]
        expected_targets = [script.name for script in gate4_timing_bootstrap.GATE_SCRIPTS]
        assert gate_targets == expected_targets, (
            f"后续步必须是逐门脚本（排序、排除 gate4 自身）；实际 {gate_targets!r}"
        )
        assert all(c[0] == sys.executable for c in cmds[1:]), "门步必须用 sys.executable 执行"
        assert "hot-start bring-up path" in out, "行为行（步数/耗时披露）必须在场"

    def test_step_timeout_degrades_to_error_line_not_crash(self) -> None:
        """步级 TimeoutExpired → 逐步 error 行（fail-closed），不向调用方抛异常。"""

        def _always_timeout(cmd, cwd=None, timeout=120):  # noqa: ARG001 生产面签名镜像
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=timeout)

        errors, _out = self._run_hot_start(_always_timeout)

        assert errors, "超时步必须落 error（静默吞掉=假绿面）"
        assert all("hot-start step timed out" in e for e in errors), (
            f"超时文案漂移；实际 errors={errors!r}"
        )
        assert len(errors) == 1 + len(gate4_timing_bootstrap.GATE_SCRIPTS), (
            "每步超时各记一条（bootstrap dry-run + 逐门脚本）"
        )

    def test_within_budget_runs_all_steps_without_error(self) -> None:
        """全部步即时完成 → 零 error（预算比较结果不作断言——缩窄注记）。"""

        def _instant(cmd, cwd=None, timeout=120):  # noqa: ARG001 生产面签名镜像
            return SimpleNamespace(returncode=0)

        errors, out = self._run_hot_start(_instant)

        assert errors == [], f"预算内全绿不得记 error；实际 errors={errors!r}"
        assert "hot-start bring-up path" in out, "行为行必须在场"
