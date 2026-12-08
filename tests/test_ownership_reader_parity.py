"""T5：ownership_reader classify_owned_path 判定矩阵＋golden 快照＋注入链路对照.

① 直测判定矩阵：tmp ownership.toml → Owned/None 双向断言（域内 Owned 且
   level 正确、域外 NotOwned、无配置/空配置 NotOwned）。
② golden corpus 快照锁：固定 corpus（rel_path→判定结果矩阵）逐项写死断言；
   禁快照 layout_audit 默认域表（_DEFAULT_DOMAIN_LEVELS/domain_paths 可演进
   配置，锁死=对抗 F8 红线）——本件锁的是 ownership_reader 语义，不是默认表。
③ 注入链路对照：同 corpus 走 plan 面注入点
   ``plan_residue_migration(audit_result, target, classify_owned_path=...)``
   的 forbidden_overwrites 输出与直调 classifier 逐项一致。

ownership_reader docstring 的 memory-core 双实现对照在仓不可达（1.8④ 降级
备案），以 golden 矩阵＋注入链路对照承载。

本文件禁 skip/xfail。
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.schema

from infra_core.packs.memory import ownership_reader
from infra_core.packs.memory.layout_audit import (
    audit_project_layout,
    plan_residue_migration,
)
from infra_core.packs.memory.ownership_reader import (
    NotOwned,
    Owned,
    load_ownership_toml,
)

_OWNERSHIP_TOML = """\
[[domains]]
name = "memory_docs"
path = "memory/docs"
level = "critical"
recursive = true

[[domains]]
name = "memory_kb"
path = "memory/kb"
level = "critical"
recursive = true

[[domains]]
name = "memory_system"
path = "memory/system"
level = "critical"
recursive = true

[[domains]]
name = "memory_log"
path = "memory/log"
level = "standard"
recursive = true

[[domains]]
name = "flat_dir"
path = "notes"
level = "recommended"
recursive = false
"""


def _make_target(tmp_path: Path) -> Path:
    target = tmp_path / "parity-project"
    system = target / "memory" / "system"
    system.mkdir(parents=True)
    (system / "ownership.toml").write_text(_OWNERSHIP_TOML, encoding="utf-8")
    return target


class TestClassifyOwnedPathMatrix:
    """T5①：classify_owned_path 判定矩阵直测."""

    def test_path_inside_declared_domain_owned_with_level(self, tmp_path: Path) -> None:
        target = _make_target(tmp_path)
        result = ownership_reader.classify_owned_path("memory/docs/guide.md", project_root=target)
        assert isinstance(result, Owned)
        assert result.domain is not None
        assert result.domain.name == "memory_docs"
        assert result.level == "critical"

    def test_path_inside_standard_domain_owned_standard_level(self, tmp_path: Path) -> None:
        target = _make_target(tmp_path)
        result = ownership_reader.classify_owned_path(
            "memory/log/2026-11-01-errors.jsonl", project_root=target
        )
        assert isinstance(result, Owned)
        assert result.level == "standard"

    def test_path_outside_all_domains_not_owned(self, tmp_path: Path) -> None:
        target = _make_target(tmp_path)
        result = ownership_reader.classify_owned_path("src/main.py", project_root=target)
        assert isinstance(result, NotOwned)

    def test_non_recursive_domain_exact_path_owned(self, tmp_path: Path) -> None:
        """非递归域：域路径本尊 Owned，深层子路径 NotOwned."""
        target = _make_target(tmp_path)
        exact = ownership_reader.classify_owned_path("notes", project_root=target)
        assert isinstance(exact, Owned)
        assert exact.level == "recommended"

        deep = ownership_reader.classify_owned_path("notes/deep/file.md", project_root=target)
        assert isinstance(deep, NotOwned)

    def test_no_config_not_owned(self, tmp_path: Path) -> None:
        """无 ownership.toml 的项目根 → NotOwned."""
        bare = tmp_path / "bare-project"
        bare.mkdir()
        result = ownership_reader.classify_owned_path("memory/docs/x.md", project_root=bare)
        assert isinstance(result, NotOwned)

    def test_empty_config_not_owned(self, tmp_path: Path) -> None:
        """空配置（domains 节缺失）→ NotOwned."""
        empty = tmp_path / "empty-project"
        system = empty / "memory" / "system"
        system.mkdir(parents=True)
        (system / "ownership.toml").write_text("resources = []\n", encoding="utf-8")
        result = ownership_reader.classify_owned_path("memory/docs/x.md", project_root=empty)
        assert isinstance(result, NotOwned)


# T5② golden corpus：固定 rel_path→判定结果矩阵（含递归/非递归/域外/边界形态）。
# 断言基线逐项写死在测试内；不引用 layout_audit 默认域表（F8 红线：可演进配置禁锁）。
# 注：矩阵直测 classifier 语义；③ 注入链路对照时目录项（"notes"）以
# notes/index.md 文件形态物化（forbidden_overwrites 只含文件）。
_GOLDEN_CORPUS: list[tuple[str, dict[str, object]]] = [
    # (rel_path, expected) — expected: {"owned": bool, "domain": str|None, "level": str|None}
    ("memory/docs/README.md", {"owned": True, "domain": "memory_docs", "level": "critical"}),
    ("memory/docs/sub/deep/file.md", {"owned": True, "domain": "memory_docs", "level": "critical"}),
    ("memory/kb/entry.md", {"owned": True, "domain": "memory_kb", "level": "critical"}),
    (
        "memory/system/ownership.toml",
        {"owned": True, "domain": "memory_system", "level": "critical"},
    ),
    (
        "memory/log/2026-11-01-errors.jsonl",
        {"owned": True, "domain": "memory_log", "level": "standard"},
    ),
    ("notes", {"owned": True, "domain": "flat_dir", "level": "recommended"}),
    ("notes/nested.md", {"owned": False, "domain": None, "level": None}),  # 非递归域深层
    ("src/infra_core/main.py", {"owned": False, "domain": None, "level": None}),
    (
        "memory/undeclared/file.md",
        {"owned": False, "domain": None, "level": None},
    ),  # memory/ 直下未声明子树
    ("docs/memory/docs/file.md", {"owned": False, "domain": None, "level": None}),  # 前缀相似但域外
    (
        "./memory/docs/prefixed.md",
        {"owned": True, "domain": "memory_docs", "level": "critical"},
    ),  # ./ 前缀归一
]

# ③ 注入链路对照的物化清单：目录域项以域内文件形态展开（"notes" → "notes/index.md"
# 判 Owned——非递归域的域本尊是目录，物化后由 index.md 承载 Owned 断言面）。
_CHAIN_MATERIALIZE: dict[str, str] = {"notes": "notes/index.md"}


class TestGoldenCorpusSnapshot:
    """T5②：golden corpus 快照锁——ownership_reader 语义基线不可漂移."""

    @pytest.mark.parametrize(("rel_path", "expected"), _GOLDEN_CORPUS)
    def test_corpus_entry(self, tmp_path: Path, rel_path: str, expected: dict) -> None:
        target = _make_target(tmp_path)
        result = ownership_reader.classify_owned_path(rel_path, project_root=target)
        if expected["owned"]:
            assert isinstance(result, Owned), f"{rel_path}: expected Owned, got {result!r}"
            assert result.domain is not None
            assert result.domain.name == expected["domain"]
            assert result.level == expected["level"]
        else:
            assert isinstance(result, NotOwned), f"{rel_path}: expected NotOwned, got {result!r}"


class TestPlanInjectionParity:
    """T5③：注入链路对照——plan 面 forbidden_overwrites 与直调 classifier 逐项一致."""

    def _materialize_files(self, target: Path, rel_paths: list[str]) -> None:
        for rel in rel_paths:
            normalized = rel.removeprefix("./")
            full = target / normalized
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text("placeholder\n", encoding="utf-8")

    def test_plan_forbidden_overwrites_matches_direct_classifier(self, tmp_path: Path) -> None:
        # 物化清单：目录域项按 _CHAIN_MATERIALIZE 展开（notes → notes/index.md）
        chain_paths = [
            _CHAIN_MATERIALIZE.get(rel, rel).removeprefix("./") for rel, _ in _GOLDEN_CORPUS
        ]
        target = _make_target(tmp_path)
        self._materialize_files(target, chain_paths)
        # 物化会覆盖 corpus 内的 memory/system/ownership.toml（placeholder），
        # 必须在其后重写真实 ownership 表，classifier 才有配置可读
        (target / "memory" / "system" / "ownership.toml").write_text(
            _OWNERSHIP_TOML, encoding="utf-8"
        )

        # 注入式 classifier：绑定目标项目 ownership.toml 的 reader 语义
        config = load_ownership_toml(target)

        def reader_classifier(rel_path: str):
            result = ownership_reader.classify_owned_path(rel_path, ownership=config)
            return result if isinstance(result, Owned) else None

        # 直调基线：物化清单内每个实际存在的文件逐项判 Owned
        direct_owned = {rel for rel in chain_paths if isinstance(reader_classifier(rel), Owned)}
        assert direct_owned, "corpus must contain at least one owned path"

        audit_result = audit_project_layout(target)
        plan = plan_residue_migration(audit_result, target, classify_owned_path=reader_classifier)
        plan_owned = set(plan.forbidden_overwrites)

        # 注入链路输出与直调 classifier 判定逐项一致
        assert plan_owned == direct_owned, (
            "plan_residue_migration forbidden_overwrites (injected classifier) "
            "must match direct classifier verdicts item by item"
        )
