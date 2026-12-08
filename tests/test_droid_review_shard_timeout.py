"""droid-review 超时预算回归测试（2026-08-25 PR #1027 三连超时）。

回归保护：review 两段 job 的 timeout-minutes 必须由变量驱动。
班长换装（2026-10-29）后实现单源于 droid-review-lead.yml（自仓壳
droid-review.yml 为触发壳 + 本地聚合，零两段 job）；分片载体测试随
retire-shards-and-archive 退役（分片数字链 + 分片 reusable
输入面，2026-10-30）——lead 载体的软超时推导链由
tests/test_droid_review_lead_workflow.py 锁定，本套保留壳侧变量转发
纪律与三大契约（workflow 名 / 聚合 job 名 / artifact 前缀）。
背景：PR #1027 实证 BYOM 链路（Qwen 3.7 Plus）单轮延迟 1-8 分钟、
完整审查需 13-15 轮模型交互，硬编码 timeout-minutes: 30 导致三次确定性
超时（session transcript 证实模型被杀时仍在活跃产出，非卡死），且超时
取消不匹配 watchdog 的 503/429 自愈特征，rerun 无法恢复。

变量驱动与其他预算层一致（Layer 2 DROID_REVIEW_TIMEOUT_MINUTES、
Layer 1 LEAD_TIMEOUT_MINUTES/VALIDATOR_TIMEOUT_MINUTES、Layer 1.5
LEAD_MAX_TURNS/VALIDATOR_MAX_TURNS），可在线调参无需改 workflow。
"""

from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

REPO_ROOT = Path(__file__).parent.parent
# 班长换装：timeout 变量转发实现单源于 lead reusable（分片 reusable 已退役）
LEAD_WORKFLOW_PATH = REPO_ROOT / ".github/workflows/droid-review-lead.yml"
WORKFLOW_PATH = REPO_ROOT / ".github/workflows/droid-review.yml"
SHELL_CALL_PATH = REPO_ROOT / ".github/workflows/droid-review.yml"
LEAD_PROMPT_PATH = REPO_ROOT / ".github/review/lead-review-prompt.md"
VALIDATOR_PROMPT_PATH = REPO_ROOT / ".github/review/validator-prompt.md"


def _load_lead() -> dict:
    return yaml.safe_load(LEAD_WORKFLOW_PATH.read_text())


def _load_shell() -> dict:
    return yaml.safe_load(WORKFLOW_PATH.read_text())


class TestShardTimeoutVariableDriven:
    """两段超时必须由变量驱动（caller 读 vars，reusable 消费 inputs）。"""

    def test_shard_timeout_uses_variable(self):
        """班长换装：分片 timeout 入口退役，lead 两段 timeout 由 vars 驱动；
        （本测试保留 timeout 变量驱动纪律的换装后形态——变量入口不迁移原则：
        caller 读 vars，reusable 消费 inputs。）"""
        lead_raw = SHELL_CALL_PATH.read_text()
        assert "vars.LEAD_TIMEOUT_MINUTES" in lead_raw
        assert "vars.VALIDATOR_TIMEOUT_MINUTES" in lead_raw
        assert "vars.SHARD_TIMEOUT_MINUTES" not in lead_raw

    def test_shard_timeout_default_fallback(self):
        """变量缺失时回退默认值：pass-1 60 / pass-2 40（lead reusable inputs 兜底）。"""
        inputs = _load_lead()[True]["workflow_call"]["inputs"]
        assert inputs["lead_timeout_minutes"]["default"] == "60"
        assert inputs["validator_timeout_minutes"]["default"] == "40"
        shell_with = _load_shell()["jobs"]["lead"]["with"]
        assert shell_with["lead_timeout_minutes"] == "${{ vars.LEAD_TIMEOUT_MINUTES || '60' }}"
        assert (
            shell_with["validator_timeout_minutes"]
            == "${{ vars.VALIDATOR_TIMEOUT_MINUTES || '40' }}"
        )

    def test_shard_timeout_default_below_aggregation_layer(self):
        """Layer 1 默认值必须低于 Layer 2 聚合路径预算（pass-1 60 / pass-2 40
        < 90，单会话链 pass-1+pass-2 ≤ 100 不越过聚合等待面的解释边界——
        聚合只等 lead 调用 job 结论，两段在 reusable 内串行）。"""
        agg_timeout = _load_shell()["jobs"]["droid-review"]["timeout-minutes"]
        agg_default = int(agg_timeout.split("'")[1])
        inputs = _load_lead()[True]["workflow_call"]["inputs"]
        lead_default = int(inputs["lead_timeout_minutes"]["default"])
        validator_default = int(inputs["validator_timeout_minutes"]["default"])
        assert lead_default < agg_default
        assert validator_default < agg_default

    def test_workflow_contracts_preserved(self):
        """三大契约不被破坏：workflow 名 / 聚合 job 名 / artifact 前缀。"""
        data = _load_shell()
        assert data["name"] == "Droid Auto Review"
        assert "droid-review" in data["jobs"]
        # artifact 前缀上传在 lead reusable（班长换装后唯一上传点）
        lead_steps_text = yaml.safe_dump(_load_lead()["jobs"])
        assert "droid-review-debug-" in lead_steps_text

    def test_prompt_no_hardcoded_minutes(self):
        """prompt 模板不硬编码分钟数字（超时值由 workflow 层统一管理；
        班长换装后锚 lead/validator 两份提示词）。"""
        for prompt_path in (LEAD_PROMPT_PATH, VALIDATOR_PROMPT_PATH):
            content = prompt_path.read_text()
            assert "30-minute" not in content
            assert "maximum of 30" not in content
