"""P8-T1 文件内第二道锁契约（VAL-P8-T1，批3 系统面锁）。

「已停」终态 = 页面 Disable + 文件锁双因子（T1 病单：停全靠页面一层是
全仓最一致脆弱点）。本文件锁定六件已停 workflow 的文件锁形制与默认停
方向（未设 vars=停，board-sync BOARD_SYNC_ENABLED 同形制）：

- droid-review.yml（H4 承接）：DROID_REVIEW_ENABLED，五 job 全门
  （kick/preflight/lead 承载 reusable 调用/聚合/auto-resolve）
- evolution-scan.yml（H5 承接）：EVOLUTION_SCAN_ENABLED（宿主仓直触腿；
  workflow_call reusable 腿放行——消费仓契约面）
- evolution-heartbeat.yml（H6 承接）：EVOLUTION_HEARTBEAT_ENABLED（同上）
- evolution-governance.yml：EVOLUTION_GOVERNANCE_ENABLED（老三件页面停）
- auto-merge.yml（H7 承接，本体无内部开关记名）：AUTO_MERGE_ENABLED（锁在
  caller job 求值，VAL-GATE-106 同位；业务体 pipeline reusable 归 M13）
- merge-board.yml：既有形制锁（== 'enabled'）
- pr-queue-controller.yml：曾以 PR_QUEUE_KILL_SWITCH fail-closed 定向（P8-T5）
  双因子停位；2026-11-25 退役销账（step5 M2 VAL-M2-004，本体 yml/sh 拆除，
  零活体六面核验 40 号件）——该件的停机契约由文件缺位＋退役哨
  tests/test_prq_retirement.py 承接（锁语义不弱化：文件复活即红）

锁形制铁律：`(vars.X || '') == 'enabled'`（未设=停）；禁 `!= 'enabled'`
裸形态（未设=跑的 fail-open，P8-T5 改向面）。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
WF = REPO_ROOT / ".github" / "workflows"


def _load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load((WF / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict) and "jobs" in data, f"{name} 必须是含 jobs 的 workflow mapping"
    return data


def _job_if(name: str, job: str) -> str:
    return str(_load(name)["jobs"][job].get("if", ""))


class TestDroidReviewFileLock:
    """droid-review.yml（H4）：DROID_REVIEW_ENABLED 五 job 全门。"""

    LOCKED_JOBS = ("kick-after-qg", "preflight", "droid-review", "auto-resolve-threads")

    def test_all_gated_jobs_carry_lock(self):
        for job in self.LOCKED_JOBS:
            jif = _job_if("droid-review.yml", job)
            assert "(vars.DROID_REVIEW_ENABLED || '') == 'enabled'" in jif, f"{job} 缺文件锁"

    def test_aggregate_gate_order_lock_before_event(self):
        """锁门必须先于事件门（未设时零 API 面，与页面 Disable 叠加双因子）。"""
        jif = " ".join(_job_if("droid-review.yml", "droid-review").split())
        lock_pos = jif.index("(vars.DROID_REVIEW_ENABLED || '') == 'enabled'")
        always_pos = jif.index("always()")
        assert always_pos < lock_pos, "always() 必须最前（显红语义不变）"
        event_pos = jif.index("github.event_name == 'pull_request_target'")
        assert lock_pos < event_pos, "文件锁必须先于事件门求值"

    def test_header_lock_document_present(self):
        text = (WF / "droid-review.yml").read_text(encoding="utf-8")
        assert "DROID_REVIEW_ENABLED" in text
        assert "P8-T1" in text
        assert "双因子" in text


class TestEvolutionFileLocks:
    """evolution 三件（H5/H6/governance）：宿主仓直触腿默认停、reusable 腿放行。"""

    def test_scan_direct_trigger_leg_default_stopped(self):
        jif = _job_if("evolution-scan.yml", "scan")
        assert "(vars.EVOLUTION_SCAN_ENABLED || '') == 'enabled'" in jif
        assert "workflow_call" in jif, "reusable 腿须放行（消费仓契约面）"

    def test_heartbeat_direct_trigger_leg_default_stopped(self):
        jif = _job_if("evolution-heartbeat.yml", "heartbeat")
        assert "(vars.EVOLUTION_HEARTBEAT_ENABLED || '') == 'enabled'" in jif
        assert "workflow_call" in jif, "reusable 腿须放行（消费仓契约面）"

    def test_governance_job_default_stopped(self):
        jif = _job_if("evolution-governance.yml", "governance")
        assert jif == "${{ (vars.EVOLUTION_GOVERNANCE_ENABLED || '') == 'enabled' }}"

    def test_lock_vars_not_in_colliding_family(self):
        """锁变量名唯一（不与既有 20 vars 族碰撞）。"""
        for var in (
            "EVOLUTION_SCAN_ENABLED",
            "EVOLUTION_HEARTBEAT_ENABLED",
            "EVOLUTION_GOVERNANCE_ENABLED",
        ):
            for yml in WF.glob("*.yml"):
                assert f"vars.{var}" not in yml.read_text(encoding="utf-8") or yml.name in (
                    "evolution-scan.yml",
                    "evolution-heartbeat.yml",
                    "evolution-governance.yml",
                ), f"{var} 泄漏到 {yml.name}"


class TestAutoMergeCallerFileLock:
    """auto-merge.yml（H7，本体无内部开关记名面）：锁在 caller 求值。"""

    def test_caller_job_lock_present(self):
        jif = _job_if("auto-merge.yml", "auto-merge")
        assert jif.startswith("${{ (vars.AUTO_MERGE_ENABLED || '') == 'enabled' && (")
        for event in ("pull_request_target", "schedule", "workflow_dispatch", "workflow_run"):
            assert f"github.event_name == '{event}'" in jif

    def test_pipeline_reusable_untouched(self):
        """业务体 reusable 不加门（M13 退役评估归刀位；触发面归 caller）。"""
        text = (WF / "auto-merge-pipeline.yml").read_text(encoding="utf-8")
        assert "AUTO_MERGE_ENABLED" not in text


class TestLockFormConvention:
    """锁形制铁律：未设=停；fail-open 裸形态禁回潮。"""

    STOP_DEFAULT_FILES = {
        "droid-review.yml": "DROID_REVIEW_ENABLED",
        "evolution-scan.yml": "EVOLUTION_SCAN_ENABLED",
        "evolution-heartbeat.yml": "EVOLUTION_HEARTBEAT_ENABLED",
        "evolution-governance.yml": "EVOLUTION_GOVERNANCE_ENABLED",
        "auto-merge.yml": "AUTO_MERGE_ENABLED",
    }

    def test_no_fail_open_bare_form_for_lock_vars(self):
        for name, var in self.STOP_DEFAULT_FILES.items():
            text = (WF / name).read_text(encoding="utf-8")
            assert f"vars.{var} != 'enabled'" not in text, f"{name}: {var} 出现未设=跑裸形态"

    def test_merge_board_stop_default_shape_unchanged(self):
        """老三件第三件 merge-board（普查在案：形制正确、现值翻值管）——
        == 'enabled' 形制锁死（H7 文件内锁普查基线）。"""
        jif = _job_if("merge-board.yml", "board-tick")
        assert jif == "${{ (vars.MERGE_BOARD_ENABLED || '') == 'enabled' }}"
