"""RPACK-F-07 特征化锁面：跨签名层 tomllib 解析收敛（Phase-8 RUL-P8-C 重开施工）.

锁三件（m1-batch3 §A1④ 锁面方案，随施工批先落地）：

① 解析计数桩：同一条 ``audit_project_layout → plan_residue_migration`` 调用链内
   ownership.toml 的 tomllib.load 次数收敛为至多 1 次（收敛前现树＝审计侧
   ``_load_ownership_toml_raw`` ＋规划侧 ``ownership_reader.load_ownership_toml``
   各 1 次＝2）。注入 ``--ownership`` 路径（S1a）不在收敛范围：审计侧解析注入文件、
   规划侧仍解析目标派生路径＝2 次独立读，行为冻结锁死。
② 双产物形态锁：审计侧 raw dict 经 ``_validate_ownership_schema`` 的弱化/删除
   finding 序列与规划侧 ``forbidden_overwrites`` 列表逐项锁死；收敛路径与注入
   classifier 路径在同一棵树上产物逐字相等（含顺序）。
③ LEGACY fallback 退化契约红线：ownership.toml 缺失/不可解析/合法空表时，
   审计侧 None（no weakening to report）＋规划侧 default-domain fallback 产物
   语义不变；无 owned 文件时 forbidden_overwrites 恒为 LEGACY 集拷贝（非别名）。

本文件禁 skip/xfail。
"""

from pathlib import Path

import pytest

pytestmark = pytest.mark.schema

from infra_core.packs.memory import layout_audit, ownership_reader
from infra_core.packs.memory.layout_audit import (
    LEGACY_FORBIDDEN_OVERWRITE_PATTERNS,
    AuditResult,
    audit_project_layout,
    plan_residue_migration,
)
from infra_core.packs.memory.ownership_reader import NotOwned, Owned

# 特征化 fixture：含降级域（memory_docs critical→recommended）、非默认域
# （notes_flat 非递归）、resources 面（readme_md 降级）——审计侧 schema 校验
# 产物同时覆盖 deleted/downgraded 两分支；reader 侧忽略 [[resources]]。
_OWNERSHIP_TOML = """\
[[domains]]
name = "memory_docs"
path = "memory/docs"
level = "recommended"
recursive = true

[[domains]]
name = "memory_log"
path = "memory/log"
level = "standard"
recursive = true

[[domains]]
name = "notes_flat"
path = "notes"
level = "recommended"
recursive = false

[[resources]]
name = "readme_md"
level = "recommended"
"""

# 物化清单：前两项在 fixture 配置与 default-domain fallback 下均 owned；
# notes/index.md 落非递归域深层（NotOwned）；review/checklist.md 仅在
# default-domain fallback 下 owned（fixture 未声明 review 域）——用于区分
# 退化产物与正常产物。
_MATERIALIZED = [
    "memory/docs/guide.md",
    "memory/log/2026-12-04.jsonl",
    "notes/index.md",
    "review/checklist.md",
    "src/main.py",
]


def _make_target(tmp_path: Path, toml_bytes: bytes | None) -> Path:
    """Materialize the target tree; toml_bytes=None means ownership.toml absent."""
    target = tmp_path / "conv-project"
    for rel in _MATERIALIZED:
        full = target / rel
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text("placeholder\n", encoding="utf-8")
    if toml_bytes is not None:
        system = target / "memory" / "system"
        system.mkdir(parents=True)
        (system / "ownership.toml").write_bytes(toml_bytes)
    return target


def _install_parse_counter(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Count tomllib.load calls at the shared module point (both parse sites)."""
    calls: list[str] = []
    real_load = ownership_reader.tomllib.load

    def counting_load(fp, *args, **kwargs):
        calls.append(str(getattr(fp, "name", "<stream>")))
        return real_load(fp, *args, **kwargs)

    monkeypatch.setattr(ownership_reader.tomllib, "load", counting_load)
    return calls


# default-domain fallback 的路径表（与 _resolve_classifier 退化分支的
# domain_paths 同源，测试内自持防漂移）。
_DEFAULT_DOMAIN_PATHS = {
    "memory_docs": "memory/docs",
    "memory_kb": "memory/kb",
    "memory_system": "memory/system",
    "project_map": "memory/project-map",
    "audit": "audit",
    "review": "review",
    "memory_log": "memory/log",
}


def _default_domain_owned(rel_paths: list[str]) -> set[str]:
    """Owned set under the default-domain fallback config (degraded contract)."""
    config = layout_audit._default_ownership.OwnershipConfig(
        domains=[
            layout_audit._default_ownership.OwnedDomain(
                name=name,
                path=_DEFAULT_DOMAIN_PATHS[name],
                level=level,
                recursive=True,
            )
            for name, level in layout_audit._DEFAULT_DOMAIN_LEVELS.items()
        ]
    )
    owned: set[str] = set()
    for rel in rel_paths:
        result = ownership_reader.classify_owned_path(rel, ownership=config)
        if isinstance(result, Owned):
            owned.add(rel)
    assert owned, "default-domain baseline must own at least one materialized file"
    return owned


def _default_domain_owned_on_disk(toml_bytes: bytes | None) -> set[str]:
    """Default-domain owned set over what is actually materialized on disk.

    With a (broken) ownership.toml present, the file itself sits under the
    memory_system domain and legitimately enters the forbidden set; with the
    file absent it cannot.
    """
    rels = list(_MATERIALIZED)
    if toml_bytes is not None:
        rels = rels + ["memory/system/ownership.toml"]
    return _default_domain_owned(rels)


class TestParseCountStub:
    """① 解析计数桩：同链单次解析（收敛前＝2 的现树态由本件红帧承载）。"""

    def test_chain_parses_exactly_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = _make_target(tmp_path, _OWNERSHIP_TOML.encode("utf-8"))
        calls = _install_parse_counter(monkeypatch)

        audit_result = audit_project_layout(target)
        plan = plan_residue_migration(audit_result, target)

        assert len(calls) == 1, (
            "same audit→plan chain must parse ownership.toml exactly once "
            f"(RPACK-F-07 convergence); observed {len(calls)}: {calls}"
        )
        assert plan.forbidden_overwrites, "chain must still produce ownership-derived output"

    def test_chain_missing_file_zero_parses(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = _make_target(tmp_path, None)
        calls = _install_parse_counter(monkeypatch)

        audit_result = audit_project_layout(target)
        assert any(f.kind == "ownership_missing" for f in audit_result.findings)
        plan = plan_residue_migration(audit_result, target)

        assert len(calls) == 0, f"missing ownership.toml must parse nothing; observed {calls}"
        assert set(plan.forbidden_overwrites) == _default_domain_owned(_MATERIALIZED)

    def test_chain_unparseable_file_exactly_one_parse(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = _make_target(tmp_path, b"\x00\x01 not toml \xff")
        calls = _install_parse_counter(monkeypatch)

        audit_result = audit_project_layout(target)
        plan = plan_residue_migration(audit_result, target)

        assert len(calls) == 1, (
            "unparseable ownership.toml must be parsed once (audit side) and "
            f"reused by the plan side; observed {len(calls)}: {calls}"
        )
        assert not [
            f for f in audit_result.findings if f.kind in ("domain_weakened", "domain_missing")
        ], "audit side must report no weakening for an unparseable file (None contract)"
        assert set(plan.forbidden_overwrites) == _default_domain_owned_on_disk(b"broken")

    def test_injected_path_keeps_two_independent_reads(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """S1a --ownership 冻结：审计侧读注入文件、规划侧读派生路径＝2 次."""
        target = _make_target(tmp_path, _OWNERSHIP_TOML.encode("utf-8"))
        injected = tmp_path / "injected-ownership.toml"
        injected.write_text(
            '[[domains]]\nname = "memory_docs"\npath = "memory/docs"\n'
            'level = "critical"\nrecursive = true\n',
            encoding="utf-8",
        )
        calls = _install_parse_counter(monkeypatch)

        audit_result = audit_project_layout(target, ownership_path=injected)
        plan_residue_migration(audit_result, target)

        assert len(calls) == 2, (
            "injected --ownership path is out of convergence scope: audit side "
            f"parses the injected file and plan side parses the derived path; "
            f"observed {len(calls)}: {calls}"
        )

    def test_standalone_audit_result_keeps_legacy_reparse(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """裸 AuditResult（无审计侧解析可复用）→ 规划侧按旧路径自行解析一次."""
        target = _make_target(tmp_path, _OWNERSHIP_TOML.encode("utf-8"))
        calls = _install_parse_counter(monkeypatch)

        audit_result = AuditResult(target=str(target))
        plan = plan_residue_migration(audit_result, target)

        assert len(calls) == 1, f"standalone plan must re-parse exactly once; observed {calls}"
        assert plan.forbidden_overwrites


class TestDualProductFormLock:
    """② 双产物形态锁：审计侧 schema 产物＋规划侧 forbidden 产物逐项锁死."""

    def test_audit_raw_product_and_schema_findings_locked(self, tmp_path: Path) -> None:
        target = _make_target(tmp_path, _OWNERSHIP_TOML.encode("utf-8"))

        raw = layout_audit._load_ownership_toml_raw(target)
        assert raw is not None
        assert layout_audit._validate_ownership_schema(raw) == [
            ("Deleted default domains: audit, memory_kb, memory_system, project_map, review"),
            (
                "Deleted default resources: adapter_toml, agents_md, audit_summary, "
                "changelog_md, contributing_md, error_log, manifest_json, memory_lock, "
                "migrations_log, ownership_toml"
            ),
            "Domain 'memory_docs' downgraded from CRITICAL to RECOMMENDED",
            "Resource 'readme_md' downgraded from CRITICAL to RECOMMENDED",
        ]

        audit_result = audit_project_layout(target)
        schema_findings = [
            (f.kind, f.message)
            for f in audit_result.findings
            if f.kind in ("domain_weakened", "domain_missing")
        ]
        assert schema_findings == [
            (
                "domain_missing",
                "Ownership domain/resource deleted: Deleted default domains: "
                "audit, memory_kb, memory_system, project_map, review",
            ),
            (
                "domain_missing",
                "Ownership domain/resource deleted: Deleted default resources: "
                "adapter_toml, agents_md, audit_summary, changelog_md, contributing_md, "
                "error_log, manifest_json, memory_lock, migrations_log, ownership_toml",
            ),
            (
                "domain_weakened",
                "Ownership protection weakened: Domain 'memory_docs' downgraded "
                "from CRITICAL to RECOMMENDED",
            ),
            (
                "domain_weakened",
                "Ownership protection weakened: Resource 'readme_md' downgraded "
                "from CRITICAL to RECOMMENDED",
            ),
        ]

    def test_plan_product_matches_direct_classifier_products(self, tmp_path: Path) -> None:
        target = _make_target(tmp_path, _OWNERSHIP_TOML.encode("utf-8"))
        config = ownership_reader.load_ownership_toml(target)

        def reader_classifier(rel_path: str):
            result = ownership_reader.classify_owned_path(rel_path, ownership=config)
            return result if isinstance(result, Owned) else None

        # 收敛路径（不注入，消费审计侧共享解析）
        plan = plan_residue_migration(audit_project_layout(target), target)
        # 注入路径（直调 classifier 产物基线）
        plan_injected = plan_residue_migration(
            audit_project_layout(target), target, classify_owned_path=reader_classifier
        )

        # 同一棵树上两条独立路径的产物逐字相等（含顺序）
        assert plan.forbidden_overwrites == plan_injected.forbidden_overwrites
        expected = {rel for rel in _MATERIALIZED if isinstance(reader_classifier(rel), Owned)}
        assert expected == {"memory/docs/guide.md", "memory/log/2026-12-04.jsonl"}
        assert set(plan.forbidden_overwrites) == expected
        # notes/index.md 落非递归域深层、review/checklist.md 域外——均不得入选
        assert "notes/index.md" not in plan.forbidden_overwrites
        assert "review/checklist.md" not in plan.forbidden_overwrites


class TestLegacyFallbackRedLine:
    """③ 退化契约红线：缺失/不可解析/合法空表的 fallback 语义不动."""

    def test_missing_ownership_toml_degraded_contract(self, tmp_path: Path) -> None:
        target = _make_target(tmp_path, None)

        audit_result = audit_project_layout(target)
        assert any(f.kind == "ownership_missing" for f in audit_result.findings)
        assert not [
            f for f in audit_result.findings if f.kind in ("domain_weakened", "domain_missing")
        ], "missing file must yield no weakening findings (None contract)"

        plan = plan_residue_migration(audit_result, target)
        assert set(plan.forbidden_overwrites) == _default_domain_owned(_MATERIALIZED)
        assert "review/checklist.md" in plan.forbidden_overwrites, (
            "degraded plan must fall back to the default-domain config (not the fixture)"
        )

    def test_unparseable_products_equal_missing_products(self, tmp_path: Path) -> None:
        missing = _make_target(tmp_path / "a", None)
        broken = _make_target(tmp_path / "b", b"\x00\x01 not toml \xff")

        plan_missing = plan_residue_migration(audit_project_layout(missing), missing)
        plan_broken = plan_residue_migration(audit_project_layout(broken), broken)

        # 配置语义等价（缺失与不可解析同落 default-domain fallback）——
        # broken 树额外物化了 ownership.toml 文件本体（memory/system 域下），
        # 该文件名按 default-domain 语义合法入选；集合差恰为该文件。
        assert set(plan_broken.forbidden_overwrites) - set(plan_missing.forbidden_overwrites) == {
            "memory/system/ownership.toml"
        }, (
            "unparseable vs missing ownership.toml must map to the same default-domain "
            "fallback config (differing only by the materialized file itself)"
        )
        assert not [
            f
            for f in audit_project_layout(broken).findings
            if f.kind in ("domain_weakened", "domain_missing")
        ]

    def test_valid_but_empty_ownership_toml_reports_full_deletion(self, tmp_path: Path) -> None:
        target = _make_target(tmp_path, b"resources = []\n")

        audit_result = audit_project_layout(target)
        deleted = [f for f in audit_result.findings if f.kind == "domain_missing"]
        assert deleted, "valid-but-empty file is 'fully deleted' per schema contract"

        plan = plan_residue_migration(audit_result, target)
        # 文件本体物化在 memory/system 域下，按 default-domain 语义合法入选
        assert set(plan.forbidden_overwrites) == _default_domain_owned_on_disk(b"empty")

    def test_no_owned_files_forbidden_overwrites_is_legacy_copy(self, tmp_path: Path) -> None:
        bare = tmp_path / "bare-project"
        bare.mkdir()
        (bare / "src").mkdir()
        (bare / "src" / "main.py").write_text("x = 1\n", encoding="utf-8")

        plan = plan_residue_migration(audit_project_layout(bare), bare)
        assert plan.forbidden_overwrites == LEGACY_FORBIDDEN_OVERWRITE_PATTERNS
        assert plan.forbidden_overwrites is not LEGACY_FORBIDDEN_OVERWRITE_PATTERNS, (
            "plan must carry a copy of the LEGACY set, not an alias"
        )

    def test_not_owned_reason_untouched(self) -> None:
        """reader 侧 NotOwned 语义零改动（收敛不触碰 ownership_reader 判定面）."""
        result = ownership_reader.classify_owned_path("src/main.py")
        assert isinstance(result, NotOwned)
