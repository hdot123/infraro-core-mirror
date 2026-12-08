"""scanner pack 加载降级路径特征化锁（刀8 M-EVO T7 / S2 交付）。

`_load_pack_tools` 的异常路径现网零覆盖（rg 实证）：entry point 发现抛异常
时 except 吞掉、仅打一行 Warning、返回空列表；`resolve_rule_packs` 随后把
`_PACKS_LOADED[pack]=True` 置位——**空结果被缓存**，pack 生效工具可能静默
缩水到 0 且本进程内不再重试。这是死因码 `scanner_pack_load_silent_empty`
的现网行为（特征化，非修复）：

- 返回 `[]`；
- Warning 文案命中 `[evolution] Warning: failed to load pack '<name>': <e>`；
- `_PACKS_LOADED` 置位（空结果缓存）。

**代码语义零改动**——fail-loud 化评估留刀10 收口批，非本单。本件同时锁
成功路径不回归（正常形态返回 specs，供对照）。
"""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.e2e

# Engine modules (transplanted from memory-core scripts/) live in src/infra_core/engine
_engine_dir = Path(__file__).resolve().parent.parent / "src" / "infra_core" / "engine"
sys.path.insert(0, str(_engine_dir))

import evolution_scanner  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_pack_state():
    """每用例前重置懒加载全局态（测试隔离，沿用既有 scanner 测试先例）。"""
    evolution_scanner._PACKS_LOADED.clear()
    evolution_scanner.KNOWN_RULE_PACKS["memory"] = []
    yield
    evolution_scanner._PACKS_LOADED.clear()
    evolution_scanner.KNOWN_RULE_PACKS["memory"] = []


class TestPackLoadDegradation:
    """monkeypatch entry_points 抛异常 → 三连断言（降级现状特征化）。"""

    def test_entry_points_exception_returns_empty_list_and_warns(self, capsys):
        """断言①＋②：返回 [] 且 Warning 文案命中现网格式。"""
        # _load_pack_tools 内部局部 import importlib.metadata.entry_points，
        # 直接以抛异常的桩替换 entry_points 发现面
        with patch(
            "importlib.metadata.entry_points",
            side_effect=RuntimeError("metadata database corrupted"),
        ):
            result = evolution_scanner._load_pack_tools("memory")

        assert result == [], "异常路径必须返回空列表（现网降级语义）"

        # Warning 文案锚：:1754 `[evolution] Warning: failed to load pack '<name>': <e>`
        captured = capsys.readouterr()
        combined = captured.out + captured.err
        assert "[evolution] Warning: failed to load pack 'memory': " in combined, (
            "Warning 文案必须命中现网格式（pack 名与异常详情内嵌）"
        )
        assert "metadata database corrupted" in combined, "Warning 必须携带异常详情 <e>"

    def test_resolve_rule_packs_caches_empty_result_after_failure(self, tmp_path, capsys):
        """断言③：异常降级后 _PACKS_LOADED 置位——空结果被缓存防重试。

        场景（scanner_pack_load_silent_empty 根因面）：resolve_rule_packs
        首次引用 pack 时 _load_pack_tools 吞异常返回 []，
        :1805-1806 随即置位 _PACKS_LOADED → 本进程内后续 resolve 不再重试，
        KNOWN_RULE_PACKS['memory'] 保持空（生效工具静默缩水至 0）。
        """
        evolution_dir = tmp_path / ".evolution"
        evolution_dir.mkdir()
        (evolution_dir / "config.yml").write_text(
            "rule_packs:\n  - pack: memory\naudit_tools: []\n",
            encoding="utf-8",
        )

        with patch(
            "importlib.metadata.entry_points",
            side_effect=RuntimeError("boom"),
        ):
            config = evolution_scanner.load_config(tmp_path)
            evolution_scanner.resolve_rule_packs(config)

        # 降级现状特征化：空结果被缓存（置位），pack 工具集为空
        assert evolution_scanner._PACKS_LOADED.get("memory") is True, (
            "_PACKS_LOADED['memory'] 必须置位（空结果缓存——现网降级语义，fail-loud 化评估留刀10）"
        )
        assert evolution_scanner.KNOWN_RULE_PACKS["memory"] == []

        # 缓存生效：异常源移除后，同进程再次 resolve 也不再触发加载
        config2 = evolution_scanner.load_config(tmp_path)
        evolution_scanner.resolve_rule_packs(config2)
        assert evolution_scanner.KNOWN_RULE_PACKS["memory"] == [], (
            "空结果缓存后同进程不得重试加载（:1804 if not _PACKS_LOADED 短路）"
        )

    def test_pack_module_missing_get_tool_specs_returns_empty(self, capsys):
        """变体：pack 模块无 get_tool_specs → 未命中任何分支，返回 []（静默空）。

        现网 `_load_pack_tools` 对「找到 entry point 但模块无 specs API」
        同样落到 `return []`——无 Warning（发现面成功），降级更静默。此变体
        锁住该邻接分支的现状。
        """

        class _BarePack:
            """注册在案但未暴露 get_tool_specs 的 pack 模块替身。"""

        class _FakeEP:
            name = "memory"

            @staticmethod
            def load():
                return _BarePack()

        with patch("importlib.metadata.entry_points", return_value=[_FakeEP()]):
            result = evolution_scanner._load_pack_tools("memory")

        assert result == [], "无 get_tool_specs 的 pack 必须返回 []（现网语义）"


class TestPackLoadSuccessPathNoRegression:
    """成功路径不回归（正常形态返回 specs，对照降级断言）。"""

    def test_successful_pack_load_returns_specs(self):
        """正常形态：entry point 发现成功且模块暴露 get_tool_specs → 返回 specs。

        走真实安装的 infra_core.packs.memory（本仓 dev 环境 editable 安装，
        entry point `infra_core.packs=memory` 在册）。
        """
        result = evolution_scanner._load_pack_tools("memory")

        assert isinstance(result, list) and len(result) > 0, (
            "真实 memory pack 必须加载出 specs（成功路径回归保护）"
        )
        names = {t.get("name") for t in result if isinstance(t, dict)}
        assert "code_hygiene_audit" in names, "pack specs 必须含 code_hygiene_audit"

    def test_resolve_rule_packs_success_populates_tools(self, tmp_path):
        """成功路径：resolve 后 KNOWN_RULE_PACKS 填充且 _PACKS_LOADED 置位。"""
        evolution_dir = tmp_path / ".evolution"
        evolution_dir.mkdir()
        (evolution_dir / "config.yml").write_text(
            "rule_packs:\n  - pack: memory\naudit_tools: []\n",
            encoding="utf-8",
        )

        config = evolution_scanner.load_config(tmp_path)
        evolution_scanner.resolve_rule_packs(config)

        assert evolution_scanner._PACKS_LOADED.get("memory") is True
        loaded = evolution_scanner.KNOWN_RULE_PACKS["memory"]
        assert isinstance(loaded, list) and len(loaded) > 0, "成功路径必须填充 pack 工具"
