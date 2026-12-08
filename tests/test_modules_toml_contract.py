"""docs/specs/modules.toml 契约锁（M-SPEC T2 / G2）。

modules.toml 是仓内唯一机器可读的模块归属映射：1b（M-PUB 披露台账）的
``owning_module`` / ``cleanup_knife`` 两键直接从这里取值，schema 一旦被下游消费就不能二改，
所以本文件把 schema 键集「一次定死」，并锁四件事：

* schema：顶层键、``[[module]]`` 五键、``[consumer_keys]`` 1b 消费映射键全部精确相等；
* owner：每模块 ``id`` / ``owner`` ∈ 本文件硬编码的 16 模块 id 常量（不读 missionDir 侧
  ledger/modules.json——CI runner 上没有该路径，skip 变绿即 silent-green）；
* baseline_inventory：Core 8 文件基线（红线测试 CORE_MODULE_FILES 7 文件 + inflight_cap.py）
  与寄居件 3 件登记，且 engine/ 顶层每个 *.py / 子包必须恰登记一次（未登记即红）；
* 锚存在性 lint：方案所引 file:line 锚逐条校验路径存在、行号在界、该行含指定子串。

各项都配负对照（合成数据喂同一 checker 断言必红），锁有牙齿。
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULES_TOML = REPO_ROOT / "docs" / "specs" / "modules.toml"
RED_LINE_TEST = REPO_ROOT / "tests" / "test_core_delivery_import_contract.py"

# 16 模块 id（硬编码真值；与 missionDir ledger/modules.json 的人工对账归 mission 侧）。
MODULE_IDS: frozenset[str] = frozenset(
    {
        "M-SPEC",
        "M-DAR",
        "M-PUB",
        "M-PREP",
        "M-GOV",
        "M-TIERS",
        "M-QG",
        "M-MERGE",
        "M-CAP",
        "M-HEAL",
        "M-FIX",
        "M-EVO",
        "M-RPACK",
        "M-REL",
        "M-OBS",
        "M-HOOK",
    }
)

KNIVES: frozenset[str] = frozenset({"刀0", "刀0.5", *(f"刀{n}" for n in range(1, 11))})

TOP_LEVEL_KEYS = frozenset(
    {"schema_version", "meta", "consumer_keys", "module", "baseline_inventory", "anchor"}
)
META_KEYS = frozenset({"owner", "publisher", "path_match"})
MODULE_KEYS = frozenset({"id", "owner", "knives", "cleanup_knife", "paths"})
# 1b 台账条目键 → modules.toml 取值来源；一次定死，改动即须同批改 1b 消费侧。
CONSUMER_KEYS: dict[str, str] = {
    "owning_module": "module.id",
    "cleanup_knife": "module.cleanup_knife",
}
INVENTORY_KEYS = frozenset({"engine_dir", "core", "hosted"})
CORE_ENTRY_KEYS = frozenset({"name", "owning_module"})
HOSTED_ENTRY_KEYS = frozenset({"name", "layer", "owning_module"})
ANCHOR_KEYS = frozenset({"path", "line", "contains"})

ENGINE_DIR_REL = "src/infra_core/engine/"
EXTRA_CORE_FILES = frozenset({"inflight_cap.py"})
HOSTED_NAMES = frozenset({"droid_review/", "anchor_gate.py", "extract_anchor.py"})


def _load() -> dict[str, Any]:
    with MODULES_TOML.open("rb") as fh:
        return tomllib.load(fh)


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    return _load()


def _red_line_core_files() -> frozenset[str]:
    """从红线测试源码 AST 读出 CORE_MODULE_FILES（不 import，避免双源手抄漂移）。"""
    tree = ast.parse(RED_LINE_TEST.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "CORE_MODULE_FILES"
            and node.value is not None
        ):
            return frozenset(ast.literal_eval(node.value))
    raise AssertionError("红线测试中找不到 CORE_MODULE_FILES")


def resolve_owning_module(modules: list[dict[str, Any]], rel_path: str) -> str | None:
    """最长前缀匹配：目录条目（以 / 结尾）按前缀命中，文件条目精确命中。"""
    best: tuple[int, str] | None = None
    for module in modules:
        for entry in module["paths"]:
            hit = rel_path.startswith(entry) if entry.endswith("/") else rel_path == entry
            if hit and (best is None or len(entry) > best[0]):
                best = (len(entry), module["id"])
    return best[1] if best else None


def unregistered_engine_entries(engine_dir: Path, registered: set[str]) -> list[str]:
    """engine/ 顶层 *.py 与子包中未登记项（不递归；子包以 ``name/`` 表示）。"""
    entries = {p.name for p in engine_dir.glob("*.py")}
    entries |= {
        f"{p.name}/" for p in engine_dir.iterdir() if p.is_dir() and (p / "__init__.py").is_file()
    }
    return sorted(entries - registered)


def anchor_errors(anchors: list[dict[str, Any]], root: Path) -> list[str]:
    errors: list[str] = []
    for anchor in anchors:
        label = f"{anchor['path']}:{anchor['line']}"
        path = root / anchor["path"]
        if not path.is_file():
            errors.append(f"{label}: 路径不存在")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        if not 1 <= anchor["line"] <= len(lines):
            errors.append(f"{label}: 行号越界（文件共 {len(lines)} 行）")
            continue
        if anchor["contains"] not in lines[anchor["line"] - 1]:
            errors.append(f"{label}: 该行不含 {anchor['contains']!r}（锚漂移）")
    return errors


class TestSchema:
    def test_top_level_keys_are_fixed(self, spec: dict[str, Any]) -> None:
        assert set(spec) == TOP_LEVEL_KEYS
        assert spec["schema_version"] == 1

    def test_meta_owner_and_publisher(self, spec: dict[str, Any]) -> None:
        meta = spec["meta"]
        assert set(meta) == META_KEYS
        assert meta["owner"] == "M-SPEC"
        assert meta["publisher"] == "M-GOV"
        assert meta["path_match"] == "longest-prefix"

    def test_consumer_keys_fixed_for_1b(self, spec: dict[str, Any]) -> None:
        assert spec["consumer_keys"] == CONSUMER_KEYS
        for source in CONSUMER_KEYS.values():
            table, key = source.split(".", 1)
            assert table == "module" and key in MODULE_KEYS, source

    def test_module_entries_have_exact_keys(self, spec: dict[str, Any]) -> None:
        bad = {m.get("id"): sorted(set(m) ^ MODULE_KEYS) for m in spec["module"]}
        assert {k: v for k, v in bad.items() if v} == {}


class TestOwners:
    def test_module_ids_equal_sixteen_constant(self, spec: dict[str, Any]) -> None:
        ids = [m["id"] for m in spec["module"]]
        assert len(MODULE_IDS) == 16
        assert len(ids) == len(set(ids)), f"模块 id 重复：{ids}"
        assert set(ids) == MODULE_IDS

    def test_owner_in_module_ids(self, spec: dict[str, Any]) -> None:
        bad = {m["id"]: m["owner"] for m in spec["module"] if m["owner"] not in MODULE_IDS}
        assert bad == {}

    def test_owner_checker_rejects_unknown_id(self) -> None:
        assert "M-UNKNOWN" not in MODULE_IDS
        assert "m-spec" not in MODULE_IDS

    def test_knives_and_cleanup_knife(self, spec: dict[str, Any]) -> None:
        for m in spec["module"]:
            assert m["knives"], m["id"]
            assert set(m["knives"]) <= KNIVES, m["id"]
            assert m["cleanup_knife"] in m["knives"], m["id"]


class TestPaths:
    def test_paths_exist_and_are_unique(self, spec: dict[str, Any]) -> None:
        seen: dict[str, str] = {}
        problems: list[str] = []
        for m in spec["module"]:
            assert m["paths"], f"{m['id']} paths 为空"
            for entry in m["paths"]:
                if entry.startswith("/") or ".." in entry.split("/"):
                    problems.append(f"{m['id']}: 非仓内相对路径 {entry}")
                    continue
                target = REPO_ROOT / entry
                ok = target.is_dir() if entry.endswith("/") else target.is_file()
                if not ok:
                    problems.append(f"{m['id']}: 路径不存在或类型不符 {entry}")
                if entry in seen:
                    problems.append(f"{entry} 双归属：{seen[entry]} / {m['id']}")
                seen[entry] = m["id"]
        assert problems == []

    @pytest.mark.parametrize(
        ("rel_path", "expected"),
        [
            ("src/infra_core/engine/droid_review/publish_findings.py", "M-PUB"),
            ("src/infra_core/engine/droid_review/run_lead.sh", "M-DAR"),
            ("src/infra_core/engine/droid_review/prepare_lead.sh", "M-PREP"),
            ("src/infra_core/engine/inflight_cap.py", "M-CAP"),
            ("docs/specs/modules.toml", "M-SPEC"),
            ("webhook-scripts/trigger-release.sh", "M-HOOK"),
            ("src/infra_core/cli.py", "M-EVO"),
            ("no/such/path.py", None),
        ],
    )
    def test_longest_prefix_resolution(
        self, spec: dict[str, Any], rel_path: str, expected: str | None
    ) -> None:
        assert resolve_owning_module(spec["module"], rel_path) == expected

    def test_cleanup_knife_lookup_via_consumer_keys(self, spec: dict[str, Any]) -> None:
        by_id = {m["id"]: m for m in spec["module"]}
        owner = resolve_owning_module(
            spec["module"], "src/infra_core/engine/droid_review/publish_findings.py"
        )
        assert owner is not None
        assert by_id[owner]["cleanup_knife"] == "刀5"


class TestBaselineInventory:
    def test_inventory_shape(self, spec: dict[str, Any]) -> None:
        inv = spec["baseline_inventory"]
        assert set(inv) == INVENTORY_KEYS
        assert inv["engine_dir"] == ENGINE_DIR_REL
        for entry in inv["core"]:
            assert set(entry) == CORE_ENTRY_KEYS, entry
            assert entry["owning_module"] in MODULE_IDS, entry
        for entry in inv["hosted"]:
            assert set(entry) == HOSTED_ENTRY_KEYS, entry
            assert entry["owning_module"] in MODULE_IDS, entry
            assert entry["layer"] == "Delivery", entry

    def test_core_baseline_is_red_line_list_plus_inflight_cap(self, spec: dict[str, Any]) -> None:
        core = [e["name"] for e in spec["baseline_inventory"]["core"]]
        assert len(core) == len(set(core)) == 8
        assert set(core) == _red_line_core_files() | EXTRA_CORE_FILES

    def test_hosted_parts_registered(self, spec: dict[str, Any]) -> None:
        hosted = [e["name"] for e in spec["baseline_inventory"]["hosted"]]
        assert len(hosted) == len(set(hosted))
        assert set(hosted) == HOSTED_NAMES

    def test_inventory_owning_module_matches_path_mapping(self, spec: dict[str, Any]) -> None:
        inv = spec["baseline_inventory"]
        mismatched = {
            e["name"]: (e["owning_module"], got)
            for e in [*inv["core"], *inv["hosted"]]
            if (got := resolve_owning_module(spec["module"], ENGINE_DIR_REL + e["name"]))
            != e["owning_module"]
        }
        assert mismatched == {}

    def test_engine_top_level_fully_registered(self, spec: dict[str, Any]) -> None:
        inv = spec["baseline_inventory"]
        registered = {e["name"] for e in [*inv["core"], *inv["hosted"]]}
        engine_dir = REPO_ROOT / ENGINE_DIR_REL
        assert unregistered_engine_entries(engine_dir, registered) == []
        missing = sorted(n for n in registered if not (engine_dir / n.rstrip("/")).exists())
        assert missing == [], f"登记项在 engine/ 下不存在：{missing}"

    def test_unregistered_engine_file_is_red(self, spec: dict[str, Any], tmp_path: Path) -> None:
        """负对照：未登记 inflight_cap.py（FD-21 盲区原状）与新增文件/子包必被检出。"""
        for name in ("evolution_utils.py", "inflight_cap.py", "brand_new.py"):
            (tmp_path / name).write_text("", encoding="utf-8")
        (tmp_path / "new_pkg").mkdir()
        (tmp_path / "new_pkg" / "__init__.py").write_text("", encoding="utf-8")

        found = unregistered_engine_entries(tmp_path, {"evolution_utils.py"})

        assert found == ["brand_new.py", "inflight_cap.py", "new_pkg/"]


class TestAnchorLint:
    def test_anchor_entries_shape(self, spec: dict[str, Any]) -> None:
        assert spec["anchor"], "锚清单为空"
        for anchor in spec["anchor"]:
            assert set(anchor) == ANCHOR_KEYS, anchor
            assert isinstance(anchor["line"], int) and anchor["line"] >= 1, anchor
            assert anchor["contains"].strip(), anchor
        keys = [(a["path"], a["line"]) for a in spec["anchor"]]
        assert len(keys) == len(set(keys)), "锚重复登记"

    def test_all_anchors_exist(self, spec: dict[str, Any]) -> None:
        assert anchor_errors(spec["anchor"], REPO_ROOT) == []

    def test_anchor_lint_detects_drift(self) -> None:
        bad = [
            {"path": "no/such/file.md", "line": 1, "contains": "x"},
            {"path": "docs/architecture.md", "line": 10**6, "contains": "x"},
            {"path": "docs/architecture.md", "line": 1, "contains": "不可能出现的锚文本"},
        ]

        errors = anchor_errors(bad, REPO_ROOT)

        assert len(errors) == 3
        assert "路径不存在" in errors[0]
        assert "行号越界" in errors[1]
        assert "锚漂移" in errors[2]
