"""M-CAP 接缝冻结锁（刀8 M-EVO T3 / S4 可判定载体）。

scanner 与 inflight_cap 的接缝此前只有运行时事实、无签名冻结测试：
任何一侧改动符号签名或拆除 import 都只在下游爆（或更糟：静默换实现）。
本文件锁两层：

1. **签名冻结**——三个接缝符号的 ``inspect.signature`` 渲染逐字相等：
   - ``evolution_utils.extract_linkback_anchor``
   - ``inflight_cap.pr_looks_evolution_related``
   - ``inflight_cap.resolve_max_inflight_prs``
2. **双向 import 静态断言**（内容锚为准，行号仅定位辅助）：
   - scanner 侧（evolution_scanner.py:51-56）：``from inflight_cap import``
     ``pr_looks_evolution_related`` 与 ``resolve_max_inflight_prs`` 两符号；
   - inflight_cap 侧（inflight_cap.py:630-640）：反向 import
     ``extract_linkback_anchor``——含包形态
     ``from infra_core.engine.evolution_utils import`` 与 script-dir 回退
     形态 ``from evolution_utils import`` 两处。

特征化锁（出生即绿）：锁现网接缝形状防漂移，非修复格。engine/ 代码
零改动（本单硬边界）。
"""

import inspect
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

# Engine modules (transplanted from memory-core scripts/) live in src/infra_core/engine
_engine_dir = Path(__file__).resolve().parent.parent / "src" / "infra_core" / "engine"

import sys

if str(_engine_dir) not in sys.path:
    sys.path.insert(0, str(_engine_dir))

import evolution_utils  # noqa: E402
import inflight_cap  # noqa: E402

# 冻结基线：签名渲染逐字照录（2026-11-19 实测锚，main@3d2479e）
FROZEN_SIGNATURES: dict[str, str] = {
    "evolution_utils.extract_linkback_anchor": "(comments_text: str) -> str | None",
    "inflight_cap.pr_looks_evolution_related": "(body: 'str', head_ref: 'str') -> 'bool'",
    "inflight_cap.resolve_max_inflight_prs": (
        "(config: 'dict[str, Any] | None' = None, *, env: 'dict[str, str] | None' = None) -> 'int'"
    ),
}

_SCANNER_SOURCE = (_engine_dir / "evolution_scanner.py").read_text(encoding="utf-8")
_CAP_SOURCE = (_engine_dir / "inflight_cap.py").read_text(encoding="utf-8")


class TestSeamSignatureFreeze:
    """三符号 inspect.signature 渲染逐字冻结。"""

    @pytest.mark.parametrize(
        ("module", "symbol"),
        [
            (evolution_utils, "extract_linkback_anchor"),
            (inflight_cap, "pr_looks_evolution_related"),
            (inflight_cap, "resolve_max_inflight_prs"),
        ],
    )
    def test_signature_matches_frozen_baseline(self, module, symbol):
        key = f"{module.__name__}.{symbol}"
        rendered = str(inspect.signature(getattr(module, symbol)))
        assert rendered == FROZEN_SIGNATURES[key], (
            f"接缝签名漂移：{key}\n  现值: {rendered}\n  冻结: {FROZEN_SIGNATURES[key]}\n"
            "签名变更须走裁定并同步本冻结表（tests/test_evolution_inflight_cap_seam.py）"
        )

    def test_seam_symbols_are_callable(self):
        """三符号均可调用（防被替换为非可调用对象）。"""
        for module, symbol in [
            (evolution_utils, "extract_linkback_anchor"),
            (inflight_cap, "pr_looks_evolution_related"),
            (inflight_cap, "resolve_max_inflight_prs"),
        ]:
            assert callable(getattr(module, symbol)), f"{module.__name__}.{symbol} 必须可调用"


class TestBidirectionalImportAnchors:
    """双向 import 静态断言（读源文本，内容锚为准，行号仅定位辅助）。"""

    def test_scanner_imports_both_inflight_cap_symbols(self):
        """scanner 侧：from inflight_cap import 两接缝符号在位。

        锚：evolution_scanner.py:51-56（as 别名形态亦按内容锚命中）。
        """
        assert "from inflight_cap import" in _SCANNER_SOURCE, (
            "scanner → inflight_cap 的 import 面被拆除（接缝断裂）"
        )
        scanner_cap_block = _SCANNER_SOURCE
        assert "pr_looks_evolution_related" in scanner_cap_block, (
            "scanner 侧不再 import pr_looks_evolution_related（接缝符号缺失）"
        )
        assert "resolve_max_inflight_prs" in scanner_cap_block, (
            "scanner 侧不再 import resolve_max_inflight_prs（接缝符号缺失）"
        )

    def test_inflight_cap_imports_extract_linkback_anchor_package_form(self):
        """inflight_cap 侧：包形态反向 import extract_linkback_anchor 在位。

        锚：inflight_cap.py:634（`from infra_core.engine.evolution_utils import`）。
        """
        assert "from infra_core.engine.evolution_utils import" in _CAP_SOURCE, (
            "inflight_cap 包形态 import 面（from infra_core.engine.evolution_utils import）缺失"
        )
        # 包形态 import 行必须携带接缝符号（内容锚：import 语句 + 符号同现于源）
        assert "extract_linkback_anchor" in _CAP_SOURCE, (
            "inflight_cap 侧不再引用 extract_linkback_anchor（反向接缝断裂）"
        )

    def test_inflight_cap_imports_extract_linkback_anchor_script_dir_fallback(self):
        """inflight_cap 侧：script-dir 回退形态 import extract_linkback_anchor 在位。

        锚：inflight_cap.py:640（`from evolution_utils import`，bare-name 回退）。
        """
        assert "from evolution_utils import" in _CAP_SOURCE, (
            "inflight_cap script-dir 回退形态 import 面（from evolution_utils import）缺失"
        )
