"""T0b · #958 C 组时间线常量重放（RUL-P8-QG1 F0 施工面）。

M2 QG 门禁「接头病」修复设计包 v4 §三：零网络零墙钟——把红队 C 组当轮
gh 只读重建帧（validators/adversarial-audit.md §C.2/§C.4：两腿各死于自身
job+10′ 平台窗）编码为常量表并重放窗口算术。断言口径止于「判词必落地」
（逐腿 判官有效窗 ≥ WAIT_BUDGET ⇒ 预算耗尽 NOT_READY 判词先于平台击杀
落地），不测 rerun 链（v4 批复 F1-F5 出局，unlock-rerun 非断言面）。

判词窗真值＝quality-gate.yml quality-gate job ``timeout-minutes``（与
T0a ``== 15`` 锚同源，tests/test_quality_gate_contract.py）：改前 10 →
本断言 545/561 ＜ 570 双违例（红帧＝#958 缺陷形式化：判官死于超时零判
词）；改后 15 → 845/861 ≥ 570（绿帧）。时间线常量测试内编码。判官半边
（预算耗尽 → NOT_READY＋PENDING_TIMEOUT）由 tests/test_quality_gate_judge.py
既有预算注入用例族锁死，本文件零新增判官代码。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import NamedTuple

import pytest
import yaml

from tests.script_module_helpers import load_script_module

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
JUDGE_PATH = REPO_ROOT / "scripts" / "quality_gate_judge.py"
QG_YML = REPO_ROOT / ".github" / "workflows" / "quality-gate.yml"

# 改前窗＝#958 死因帧（两腿顶窗被杀）；表内自洽锚（被杀时刻 ≈
# job起+600s+传播上界）按旧窗重放，与现值无关。
JOB_TIMEOUT_MINUTES_OLD = 10
# 平台 cancel 传播上界（实测 3–7s；设计包 §2.4）。
PROPAGATION_BOUND_SECONDS = 7
# 表锚容差：实测被杀时刻 vs ``job起+旧窗+传播上界`` 偏差上限（§三）。
KILL_DELTA_TOLERANCE_SECONDS = 10


class Leg(NamedTuple):
    """单腿 C 组帧（时间全 UTC）。"""

    job_started: str
    judge_started: str
    killed: str
    setup_seconds: int


LEGS: dict[str, Leg] = {
    # PR 腿 attempt 1（run 47257808656）：judge 步起＝job 起＋48s 前置；
    # 03:26:19 步级 cancelled（job 起+10′ 顶窗，传播 5.2s）。
    "pr_attempt_1": Leg(
        job_started="2026-12-04T03:16:06.838Z",
        judge_started="2026-12-04T03:16:54Z",
        killed="2026-12-04T03:26:19Z",
        setup_seconds=48,
    ),
    # wr 腿①（run 47258435311，QA success 触发）：judge 步起＝job 起＋32s
    # 前置；03:30:47 顶窗被杀（job 起+600s+7s 传播，帧零偏差）。
    "wr_leg_1": Leg(
        job_started="2026-12-04T03:20:40Z",
        judge_started="2026-12-04T03:21:12Z",
        killed="2026-12-04T03:30:47Z",
        setup_seconds=32,
    ),
}


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _job_timeout_minutes() -> int:
    doc = yaml.safe_load(QG_YML.read_text(encoding="utf-8"))
    return int(doc["jobs"]["quality-gate"]["timeout-minutes"])


@pytest.fixture(scope="module")
def judge():
    return load_script_module(JUDGE_PATH, "quality_gate_judge_timeout_window")


class TestTimelineTableSelfConsistency:
    """表内自洽锚：常量表与 C 组证据一致（防表漂移）。"""

    def test_killed_at_own_old_window_plus_propagation(self) -> None:
        """两腿被杀时刻 ≈ job起+600s+传播上界（差 ≤10s，§三表锚）。"""
        for leg_name, leg in LEGS.items():
            expected_kill = (
                _ts(leg.job_started)
                + timedelta(minutes=JOB_TIMEOUT_MINUTES_OLD)
                + timedelta(seconds=PROPAGATION_BOUND_SECONDS)
            )
            delta = abs((_ts(leg.killed) - expected_kill).total_seconds())
            assert delta <= KILL_DELTA_TOLERANCE_SECONDS, (
                f"{leg_name}: 被杀时刻偏离 job起+600s+传播7s 达 {delta}s"
                f"（＞表锚容差 {KILL_DELTA_TOLERANCE_SECONDS}s，表漂移）"
            )

    def test_setup_matches_c_group_frames(self) -> None:
        """前置耗时（judge 起 − job 起）与 C 组帧 48s/32s 一致（±1s）。

        步起时间戳按秒精度记录（03:16:54）而 job 起带 .838s 小数
        （03:16:06.838Z）→ 真实前置 47.16s，红队散文按整秒记 48s（C.2 帧）；
        判词窗算术沿用散文值 48/32（设计包 §2.1/§三），自洽检查容 ±1s 舍入。
        """
        for leg_name, leg in LEGS.items():
            setup = (_ts(leg.judge_started) - _ts(leg.job_started)).total_seconds()
            assert abs(setup - leg.setup_seconds) <= 1, (
                f"{leg_name}: 前置 {setup}s 偏离表值 {leg.setup_seconds}s 超 ±1s（表漂移）"
            )


class TestVerdictLandingWindow:
    """T0b 核心断言：判词落地窗口（止于「判词必落地」，不测 rerun 链）。"""

    def test_verdict_lands_before_platform_kill_after_f0(self, judge) -> None:
        """逐腿 判词窗=(timeout×60−前置实耗−传播上界) ≥ 判官预算。

        timeout 真值取 quality-gate.yml（与 T0a 同源）：15min ⇒ PR 腿
        900−48−7=845 ≥ 570、wr① 900−32−7=861 ≥ 570 ⇒ judge 预算耗尽先于
        平台击杀，NOT_READY 判词必落地（判官半边由 judge 既有预算注入
        用例族锁死）。
        """
        budget = judge.WAIT_BUDGET_SECONDS
        timeout_minutes = _job_timeout_minutes()
        for leg_name, leg in LEGS.items():
            window = timeout_minutes * 60 - leg.setup_seconds - PROPAGATION_BOUND_SECONDS
            assert window >= budget, (
                f"{leg_name}: 判词窗 {window}s ＜ 判官预算 {budget}s"
                f"（timeout={timeout_minutes}min，判词无落地时间）"
            )

    def test_pre_f0_window_double_violation_formalized(self, judge) -> None:
        """红帧形式化：改前 10min 窗下两腿判词窗均 ＜ 预算（#958 死因）。

        600−48−7=545 ＜ 570、600−32−7=561 ＜ 570——判官必在自身预算耗尽前
        被平台窗杀，NOT_READY 判词结构上无落地时间（设计包 §2.1）。
        """
        budget = judge.WAIT_BUDGET_SECONDS
        for leg_name, leg in LEGS.items():
            window = JOB_TIMEOUT_MINUTES_OLD * 60 - leg.setup_seconds - PROPAGATION_BOUND_SECONDS
            assert window < budget, f"{leg_name}: 旧窗判词窗 {window}s 意外 ≥ 预算（表漂移？）"
