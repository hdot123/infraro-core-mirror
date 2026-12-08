"""生产配置预算值特征化锁（刀8 M-EVO T2）。

现网 `.evolution/config.yml` 的三个 tick 预算值此前零测试锁定——行为测试
全部使用自造配置（见 test_evolution_scanner.py `_M2_HOTFIX_CONFIG_TEMPLATE`），
生产配置值一旦静默漂移（手改 / 合并冲突误取）无任何红灯。本文件以只读
方式锁死现值：

- max_issues_per_tick: 5
- max_self_audit_issues_per_tick: 3
- max_code_hygiene_issues_per_tick: 2

特征化锁（出生即绿）：锁现网已存在的行为防漂移，非先红转绿修复格。
本件只锁预算值，不兜 pack 吞异常路径（该面由
test_evolution_scanner_pack_load_degradation.py 承担）；`config.yml`
本身零触碰（账本树零新增红线）。
"""

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

_REPO_ROOT = Path(__file__).resolve().parent.parent
_CONFIG_PATH = _REPO_ROOT / ".evolution" / "config.yml"

# 现网生产预算基线（.evolution/config.yml，2026-11-19 实测锚）
EXPECTED_BUDGETS: dict[str, int] = {
    "max_issues_per_tick": 5,
    "max_self_audit_issues_per_tick": 3,
    "max_code_hygiene_issues_per_tick": 2,
}


def _read_config_text() -> str:
    assert _CONFIG_PATH.is_file(), f"生产配置缺失：{_CONFIG_PATH}"
    return _CONFIG_PATH.read_text(encoding="utf-8")


def _extract_budget(text: str, key: str) -> int:
    # 行首锚定的 `key: value` 整行匹配（允许行内尾注释），防止误拾注释行
    match = re.search(rf"(?m)^{re.escape(key)}\s*:\s*(\d+)\s*(?:#.*)?$", text)
    assert match is not None, f"config.yml 缺少预算键 {key}（或值非整数字面量）"
    return int(match.group(1))


class TestEvolutionConfigBudget:
    """生产配置三个 tick 预算值的精确相等锁。"""

    def test_config_budgets_match_production_baseline(self):
        """三个预算键逐一精确相等（5 / 3 / 2）——任何静默漂移即红。"""
        text = _read_config_text()
        for key, expected in EXPECTED_BUDGETS.items():
            actual = _extract_budget(text, key)
            assert actual == expected, (
                f"生产预算漂移：{key} 现值 {actual} ≠ 基线 {expected}——"
                "预算值变更须走裁定并同步本锁（tests/test_evolution_config_budget.py）"
            )

    def test_budget_keys_are_distinct_lines(self):
        """三键均以独立键行存在（防同名嵌套或单键覆盖多值）。"""
        text = _read_config_text()
        for key in EXPECTED_BUDGETS:
            assert _extract_budget(text, key) is not None

    def test_no_extra_unknown_tick_budget_keys(self):
        """无未登记的 `*_issues_per_tick` 键——新增预算键须同步登记本锁。"""
        text = _read_config_text()
        found = set(re.findall(r"(?m)^(\w*issues_per_tick)\s*:", text))
        assert found == set(EXPECTED_BUDGETS), (
            f"tick 预算键集漂移：现 {sorted(found)} ≠ 登记 {sorted(EXPECTED_BUDGETS)}"
        )
