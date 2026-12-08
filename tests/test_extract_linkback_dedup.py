"""extract_linkback dedup equivalence lock (step5 M2 · VAL-M2-003).

scripts/check_pr_ref_consistency.py's extract_linkback_from_comments was a
self-written copy of the engine single source
evolution_utils.extract_linkback_anchor (same three tiers, same
marker-block window semantics) with no equivalence lock. The dedup batch
replaced the local copy with a delegation; this file locks the cutover:

* Equivalence: the pre-cutover implementation is pinned byte-for-byte
  (extracted from the parent of the cutover commit) and executed against the
  delegated path on the same inputs — same input, same output.
* Structural: the guard script must not carry its own tier regexes any more
  (self-written copy revival is red), and the public name must resolve to
  the engine implementation.
* Guard-path probe: the M-GOV → M-EVO import must be accepted through the
  api-face authorization path (no seam needed; no M-GOV→M-EVO seam may be
  registered to carry this import).
"""

import ast
import importlib.util
import sys
from pathlib import Path

import pytest

from tests.script_module_helpers import load_script_module

pytestmark = [pytest.mark.security, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "check_pr_ref_consistency.py"
# 字节真源：tests/fixtures/pre_cutover_extract_linkback.py——从 cutover 提交
# 的父提交（fb29868725a03a7f281fbd1b92992ed80956b478，step5-m2-governance-verdict
# 批尾）的 scripts/check_pr_ref_consistency.py 逐字节提取的自写三层实现块
# （import re + extract_linkback_from_comments 函数体，81-140 行）。物化入树
# 而非运行时 git show 取锚：CI security 腿 checkout@v5 默认 fetch-depth=1
# 浅克隆拿不到链上深提交（fb29868 在并入 main 前仅 M2 链分支可达，实证
# PR #850 qa 腿 git show exit 128）；字节固定后等价性语义不变（同一历史
# 字节的快照，防两义漂移）。
PRE_CUTOVER_FIXTURE = REPO_ROOT / "tests" / "fixtures" / "pre_cutover_extract_linkback.py"

_SAMPLE_INPUTS: list[str] = [
    # Empty / marker-absent
    "",
    "Just a regular comment",
    "Fixed INFRA-999 by cleaning up old branches\nNo actual linkback",
    # Tier 1: inline HTML comment format
    "Some text\n<!-- linear-linkback INFRA-123 -->\nMore text",
    "lead text\n\n<!-- linear-linkback INFRA-456 -->\n\ntrailer",
    # Tier 2a: href format (ci-gateway multi-line production shape, INFRA-357)
    "_此 comment 由 ci-gateway skill 自动生成。_\n<!-- linear-linkback -->\n"
    '<p><a href="https://linear.app/jtoom/issue/INFRA-357">INFRA-357</a></p>',
    "x\n<!-- linear-linkback -->\nCheck linear.app/org/issue/INFRA-456 for details",
    'href with quotes: linear.app/o/issue/INFRA-11 "quoted tail"',
    # Tier 2b: anchor text
    'Some text\n<!-- linear-linkback -->\nSee <a href="...">INFRA-789</a> for more',
    # Marker present but no id extractable → None (fail-closed)
    "<!-- linear-linkback -->\nno id in this block",
    # #724 safety: id only in a LATER block must not be harvested
    "<!-- linear-linkback -->\nfirst block without id\n\nsecond block INFRA-777",
    # Marker only in a later block: first marker-bearing block wins
    "first block INFRA-100 no marker\n\n<!-- linear-linkback INFRA-200 -->",
    # Substring traps: INFRA-1234 inside INFRA-12345, non-INFRA prefix
    "<!-- linear-linkback INFRA-123 -->\nlinear.app/o/issue/INFRA-999 <a>INFRA-5</a>",
    "linear.app/o/issue/ABC-1 without marker",
    # Whitespace variants on the inline marker
    "<!--   linear-linkback    INFRA-800   -->",
    # CRLF line endings (gh body payloads are not always LF-normalized)
    "x\r\n<!-- linear-linkback INFRA-900 -->\r\ny",
]


def _load_old_implementation():
    """Materialize the pre-cutover self-written implementation from the fixture.

    The fixture file pins the historical bytes (see PRE_CUTOVER_FIXTURE
    provenance note); it is imported normally with no git-object access, so
    shallow CI clones (fetch-depth=1) verify the same oracle as full clones.
    """
    spec = importlib.util.spec_from_file_location(
        "cprc_legacy_extract_linkback", PRE_CUTOVER_FIXTURE
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _load_guard_script():
    return load_script_module(SCRIPT_PATH, "check_pr_ref_linkback_dedup")


class TestEquivalence:
    def test_same_input_same_output_against_pinned_pre_cutover_copy(self):
        """新旧行为对照（VAL-M2-003 主锁）：同输入同输出逐例一致。"""
        old = _load_old_implementation()
        new = _load_guard_script()
        for text in _SAMPLE_INPUTS:
            old_result = old.extract_linkback_from_comments(text)
            new_result = new.extract_linkback_from_comments(text)
            assert old_result == new_result, (
                f"equivalence drift on input {text!r}: old={old_result!r} new={new_result!r}"
            )

    def test_delegation_resolves_to_engine_single_source(self):
        """公开名解析到引擎单源（委托关系可证，非第二份实现）。"""
        mod = _load_guard_script()
        result = mod.extract_linkback_from_comments("x\n<!-- linear-linkback INFRA-123 -->\ny")
        assert result == "INFRA-123"
        impl = mod._extract_linkback_anchor
        assert impl is not None
        # Both resolution layouts (installed package / engine-dir bare import)
        # execute the same single source file; identity = file provenance.
        assert impl.__module__.endswith("evolution_utils"), impl.__module__
        impl_file = Path(impl.__globals__["__file__"]).resolve()
        engine_source = REPO_ROOT / "src" / "infra_core" / "engine" / "evolution_utils.py"
        assert impl_file == engine_source.resolve(), impl_file
        # The cached callable is the anchor function defined in that module.
        assert impl.__code__ is impl.__globals__["extract_linkback_anchor"].__code__

    def test_production_tiers_covered_by_equivalence_matrix(self):
        """三层主判例（原 test_extract_linkback_three_tiers 判例集）逐层在对照集内。"""
        tiers = [
            ("Some text\n<!-- linear-linkback INFRA-123 -->\nMore text", "INFRA-123"),
            (
                "Some text\n<!-- linear-linkback -->\nCheck linear.app/org/issue/INFRA-456 for details",
                "INFRA-456",
            ),
            (
                'Some text\n<!-- linear-linkback -->\nSee <a href="...">INFRA-789</a> for more',
                "INFRA-789",
            ),
            ("Just a regular comment", None),
        ]
        old = _load_old_implementation()
        new = _load_guard_script()
        for text, expected in tiers:
            assert old.extract_linkback_from_comments(text) == expected
            assert new.extract_linkback_from_comments(text) == expected


class TestStructuralLocks:
    def test_no_tier_regex_left_in_guard_script(self):
        """自写副本退役锁：三层判定 regex 不得在守卫脚本复活。"""
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        assert 'linear\\.app/[^/\\s"]+/issue/' not in source
        assert "<!--\\s*linear-linkback\\s+(INFRA-\\d+)\\s*-->" not in source
        assert "<a[^>]*>\\s*([A-Z]+-\\d+)\\s*</a>" not in source

    def test_guard_script_is_delegation_shell(self):
        """函数体只做缓存＋委托（零本地提取逻辑）：AST 级退役锁。"""
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        func = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "extract_linkback_from_comments"
        )
        calls = [
            node.func.id
            for node in ast.walk(func)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        ]
        assert "_extract_linkback_anchor" in calls, "body must delegate to the cached single source"
        assert not any(
            isinstance(node, ast.Attribute) and node.attr == "search" for node in ast.walk(func)
        ), "local re.search extraction logic must not revive"

    def test_import_face_is_registered_api_module_not_new_seam(self):
        """守卫判定面探针：委托 import 走 api 面授权（不得新增 M-GOV→M-EVO 缝承载）。"""
        import tomllib

        caps = tomllib.loads(
            (REPO_ROOT / "docs" / "specs" / "module-capabilities.toml").read_text("utf-8")
        )
        api_items = caps["module"]["M-EVO"]["api"]
        assert "infra_core.engine.evolution_utils" in api_items
        assert not any(
            c["from_module"] == "M-GOV" and c["to_module"] == "M-EVO"
            for c in caps["direct_connection"]
        ), "M-GOV→M-EVO seam must not exist: the api face alone authorizes this import"


class TestFlatLayoutFallback:
    def test_engine_dir_fallback_yields_same_result(self, monkeypatch):
        """平铺部署布局回退（包 import 不可用时）：同输入同结果。"""
        import builtins

        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name.startswith("infra_core"):
                raise ImportError("simulated: flat deployed layout has no installed package")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", fake_import)
        try:
            mod = _load_guard_script()
            result = mod.extract_linkback_from_comments(
                "x\n<!-- linear-linkback -->\nCheck linear.app/o/issue/INFRA-42 for details"
            )
        finally:
            builtins.__import__ = real_import
        assert result == "INFRA-42"
        assert mod._extract_linkback_anchor.__module__ == "evolution_utils"
