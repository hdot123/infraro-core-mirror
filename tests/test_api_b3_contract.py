"""B3 兜底收窄与单源化契约锁（第四步 B3 · VAL-SYS-001..002 / VAL-SEAM-001 / VAL-GUARD-001）。

B3 四面执法语义锁（判词/exit code 语义零变更——本批零新判词，只做登记收窄、
例外登记簿、豁免区反向校验、混合变更守卫与共享解析器）：

* SYS-DOCS 逐件归属（VAL-SYS-001）：26 件逐件改判入模块 paths，SYS-DOCS 区
  从兜底区收缩为语义通配区（新 .md 落区兜底、在册件全走模块 paths）；计数对
  账＝模块件数逐件对平＋unresolved=0 维持。
* SYS-CF/SYS-ROOT 对外面收缩（VAL-SYS-002）：两区 charter 的对外接口从散文
  表述收缩为可判定条目（capabilities 顶层 [external_faces]：zone/face/kind/
  subject/basis 五键），SYS-ROOT `.md` 语义通配范围明确列出（root_files＋
  categories 词表）。
* 9 缝复审＋例外登记簿（VAL-SEAM-001）：9 条 direct_connection 逐条复审留痕
  （[seam_review] 每缝五要素条目）＋暂留例外登记簿（[pending_exceptions]
  publish_findings 报批暂留条，五要素齐全）；SYS-LIBRARY 死条目清理＋豁免区
  反向校验（守卫 REFERENCE_SCAN_EXEMPT_ZONES 每区必须在 syszone 在册，死
  条目即环境错误 exit 2）。
* 归属解析单源化（VAL-SRC-001）：scripts/module_resolution.py 共享解析器
  （stdlib-only）落地，check_module_wall / hardening_baseline / 共享器三方
  对真树全量对平（publish_findings 侧按 VAL-SRC-002 报批暂留，属例外登记）。
* 混合变更守卫（VAL-GUARD-001）：--changes 模式新增判词
  ``mixed-registry-change``——变更集同时触及「登记/守卫面」（两 TOML＋
  check_module_wall.py＋ci.yml guards 段＋check_fix_has_test.py）与「功能面」
  而变更集清单文件未带 ``wall-registry-change: true`` 显式声明标记 → 红；
  带声明 → 绿；纯登记或纯功能 → 不触发（不受影响）。声明落点＝变更集文件
  内注释行（# wall-registry-change: true），守卫逐行扫描，与既有 fail-closed
  语义同构。

规则自持：单元层构造 Rules/变更集内存态（零硬编码真源路径）；真源漂移由
tests/test_module_capabilities_contract.py 与 tests/test_modules_toml_contract.py
同批锁（B3 登记面断言亦落在那两件，本件锁守卫行为与新键消费）。
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.tree_probe_lock import tree_probe_lock

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_PATH = REPO_ROOT / "scripts" / "check_module_wall.py"
MODULES_TOML_PATH = REPO_ROOT / "docs" / "specs" / "modules.toml"
CAPABILITIES_PATH = REPO_ROOT / "docs" / "specs" / "module-capabilities.toml"
SHARED_RESOLVER = REPO_ROOT / "scripts" / "module_resolution.py"
HARDENING_TOOL = REPO_ROOT / "scripts" / "hardening_baseline.py"
ACTION_DIR = REPO_ROOT / "actions" / "droid-review-aggregate"
# mpub 发布侧委托面（切换批后=共享解析器单源的消费证据面；包内 import 走
# tests/test_droid_review_aggregate_action.py 同款 engine/ 路径注入）。
_engine_dir = REPO_ROOT / "src" / "infra_core" / "engine"
if str(_engine_dir) not in sys.path:
    sys.path.insert(0, str(_engine_dir))

from droid_review.publish_findings import resolve_owning_module  # noqa: E402

# 真树探针互斥锁单源＝tests/tree_probe_lock.py（hardening 快照口径同锁族，
# run 45087850044 竞态修复）。

pytestmark = [pytest.mark.business_policy, pytest.mark.security]

RULE_MIXED = "mixed-registry-change"

# 登记面 B3 变更集（与守卫 REGISTRY_FACES 词表同源语义；本表只锁「守卫认识
# 这些路径」与「混合变更判词按此语义分面」，真源词表在守卫本体）。


def _load_guard():
    spec = importlib.util.spec_from_file_location("check_module_wall_b3_under_test", GUARD_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_module_wall_b3_under_test"] = module
    spec.loader.exec_module(module)
    return module


_GUARD = _load_guard()


@pytest.fixture(scope="module")
def guard():
    return _GUARD


@pytest.fixture(scope="module")
def b3_guard():
    """守卫模块（独立于 tests/test_module_wall.py 的同名 module-scope fixture——
    pytest fixture 按 fixture 名分发，两套件各自持有实例；此处命名区分防误读）。"""
    return _load_guard()


@pytest.fixture(scope="module")
def rules(guard):
    return guard.load_rules(REPO_ROOT)


def _run_guard(root: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# VAL-SYS-001 · SYS-DOCS 26 件逐件归属（B3_SYS_DOCS_ASSIGNMENTS 真源）
# ---------------------------------------------------------------------------

# 每件：文件 → 归属模块；归属依据 = machine anchor（脚本/workflow/契约测试对
# 该文件路径/内容的有形消费锚）或 owner-declared（owner 判定表述在文件内显式
# 成文）。逐条理由见 evidence/step4-api-wall/b3/01-assignment-record.md。
B3_SYS_DOCS_ASSIGNMENTS: dict[str, str] = {
    "docs/architecture.md": "M-SPEC",
    "docs/architecture/hotfix-equivalence-verdict.md": "M-GOV",
    "docs/4a-channel-design.md": "M-GOV",
    "docs/emergency-channel.md": "M-GOV",
    "docs/rollback-plan.md": "M-GOV",
    "docs/readiness-exercise.md": "M-GOV",
    "docs/security/prt-surface-audit.md": "M-HEAL",
    "docs/guides/cancel-on-pr-closed.md": "M-HEAL",
    "docs/guides/droid-review-norms-gap.md": "M-DAR",
    "docs/guides/exception-point-inventory.md": "M-MERGE",
    "docs/infrastructure/labels.md": "M-MERGE",
    "docs/guides/escape-hatch-do-not-merge.md": "M-MERGE",
    "docs/infrastructure/ci-runner-queue-criteria.md": "M-TIERS",
    "docs/guides/fullstack-test-plan.md": "M-TIERS",
    # evolution-inflight-pr-cap.md 已在第三步批1 归属 M-CAP（不在 SYS-DOCS 26 件内，
    # 本表不重复登记——双登记即契约红）。
    "docs/onboarding/consumer-onboarding.md": "M-EVO",
    "docs/onboarding/templates/actionlint.yaml": "M-TIERS",
    "docs/onboarding/templates/branch-cleanup.thin-caller.yml": "M-MERGE",
    "docs/onboarding/templates/evolution-governance.thin-caller.yml": "M-GOV",
    "docs/onboarding/templates/evolution-heartbeat.thin-caller.yml": "M-EVO",
    "docs/onboarding/templates/evolution-scan.thin-caller.yml": "M-EVO",
    "docs/guides/cutover-autopsy-protocol.md": "M-GOV",
    "docs/guides/pr-pipeline-cutover-FINAL-PLAN.md": "M-QG",
    "docs/guides/cli-reference.md": "M-RPACK",
    "docs/roadmap/bundled-copy-dedup-backlog.md": "M-EVO",
    "docs/roadmap/central-scheduling.md": "M-EVO",
    "docs/roadmap/phase4-legacy-decisions.md": "M-GOV",
}


def test_sysdocs_twenty_six_files_all_reassigned():
    """SYS-DOCS 26 件逐件归属登记在案且与模块 paths 真源逐件对平（VAL-SYS-001）。"""
    modules = tomllib.loads(MODULES_TOML_PATH.read_text(encoding="utf-8"))
    by_id = {m["id"]: m for m in modules["module"]}
    assert len(B3_SYS_DOCS_ASSIGNMENTS) == 26
    mismatches = {
        path: (want, got)
        for path, want in B3_SYS_DOCS_ASSIGNMENTS.items()
        if (got := next((mid for mid, m in by_id.items() if path in m["paths"]), None)) != want
    }
    assert mismatches == {}, f"SYS-DOCS 归属对平失败: {mismatches}"


def test_sysdocs_zone_retains_no_tracked_files(guard, rules):
    """SYS-DOCS 在册 tracked 件清零：26 件改判后区内零存量（unresolved=0 维持前提）。"""
    remaining = [
        rel
        for rel in guard.find_tracked(REPO_ROOT)
        if (owner := rules.resolve(rel)).surface == "syszone" and owner.id == "SYS-DOCS"
    ]
    assert remaining == [], f"SYS-DOCS 区仍有在册文件: {remaining}"


def test_sysdocs_zone_survives_as_semantic_catchall(guard, rules):
    """SYS-DOCS 区保留为语义通配区：新增 docs/ 散文仍可解析（兜底不悬空）。"""
    owner = rules.resolve("docs/probe-b3-new-note.md")
    assert owner.surface == "syszone" and owner.id == "SYS-DOCS"


def test_sysdocs_count_reconciliation(guard, rules):
    """计数对账（VAL-SYS-001）：全仓 module 件数＝批3 基线 189＋26 件改判＋1 件
    共享解析器新增（module_resolution.py→M-SPEC）＋1 件聚合分发包副本
    （actions/droid-review-aggregate/module_resolution.py→M-PUB，第五步 M2 获批
    切换批）−2 件退役销账（pr-queue-controller.yml＋pr_queue_controller.sh，
    第五步 M2 VAL-M2-004 退役批，tests/test_pr_queue_controller.py 属 tests/
    syszone 不进 module 面）＋1 件计数锁纪律档（library/count-locks-discipline.md
    →M-GOV，2026-11-25 M2 红链事故根治批）；unresolved=0 维持。
    2026-12-03 追加：＋1 件被单源化抽出的共享会话取档件
    （src/infra_core/engine/droid_review/lib/lead_session.sh→M-DAR，
    第七阶段 M2 BEV-07 字节等两族单源化批）。
    2026-12-08 追加：＋4 件第十阶段施工工具登记（scripts/baton-recovery/
    四件→M-MERGE，大哥 2026-12-08 AskUser 亲批停点2 根因1 裁定①，
    PR #969 随批登记）。
    2026-12-08 追加（栈帧1 · PR #971）：＋1 件第十阶段 D-04 承接面
    （.github/workflows/wiki-refresh.yml→M-REL，大哥 2026-12-08
    按职责分归裁定）。
    2026-12-08 追加（栈帧2 · PR #972）：＋1 件第十阶段 D-07 承接面
    （.github/workflows/ci-complete-notify.yml→M-OBS，大哥 2026-12-08
    按职责分归裁定）。
    2026-12-08 追加（栈帧3 · PR #973）：＋3 件第十阶段 D-03 承接面
    （.github/workflows/gateway-patrol.yml＋scripts/gateway-patrol/
    probe/evaluate 两件→M-OBS，大哥 2026-12-08 按职责分归裁定）。"""
    with tree_probe_lock():
        report = guard.evaluate_full_repo(rules, REPO_ROOT)
    assert report.unresolved == 0
    assert report.violations == []
    expected_module = (
        189 + len(B3_SYS_DOCS_ASSIGNMENTS) + 2 - 2 + 1 + 1 + 4 + 1 + 1 + 3
    )  # +解析器＋bundle 副本 −prq 双件退役 ＋计数锁纪律档 ＋2026-12-03 BEV-07 共享件 ＋2026-12-08 baton-recovery 四件 ＋D-04 一件 ＋D-07 一件 ＋D-03 三件
    assert report.resolved_module == expected_module, (
        f"模块件数对账失败: resolved_module={report.resolved_module} (期望 {expected_module})"
    )
    assert report.resolved_syszone > 0


# ---------------------------------------------------------------------------
# VAL-SYS-002 · SYS-CF/SYS-ROOT 对外面收缩为可判定条目
# ---------------------------------------------------------------------------


def test_external_faces_table_exists():
    """capabilities 顶层 [external_faces] 登记表存在且含 SYS-CF/SYS-ROOT 条目。"""
    data = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    table = data.get("external_faces")
    assert isinstance(table, dict), "[external_faces] 表缺失（B3 对外面收缩登记）"
    entries = table.get("entries")
    assert isinstance(entries, list) and entries, "[external_faces.entries] 缺失或空"
    ids = {row["zone"] for row in entries if isinstance(row, dict) and "zone" in row}
    assert {"SYS-CF", "SYS-ROOT"} <= ids, f"对外面条目缺系统区: {sorted(ids)}"


def test_external_faces_entries_shape():
    """对外面每条五键（zone/face/kind/subject/basis）＋basis 非空（散文收缩为条目）。"""
    data = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    for row in data["external_faces"]["entries"]:
        assert set(row.keys()) == {"zone", "face", "kind", "subject", "basis"}, (
            f"external_faces 条目键集漂移: {row}"
        )
        assert row["kind"] in ("endpoint", "reference", "source-of-truth"), (
            f"{row['face']} kind 词表外: {row['kind']}"
        )
        assert isinstance(row["basis"], str) and row["basis"], f"{row['face']} basis 空"


def test_sysroot_semantic_wildcard_scope_explicit():
    """SYS-ROOT `.md` 语义通配范围明确列出（root_files＋categories 成文）。"""
    data = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    zone = next(z for z in data["syszone"]["zones"] if z["id"] == "SYS-ROOT")
    root_files = {p for p in zone["prefixes"]}
    assert {
        "pyproject.toml",
        "uv.lock",
        "AGENTS.md",
        "README.md",
        "LICENSE",
        ".gitignore",
    } <= root_files, f"SYS-ROOT 精确件清单收缩: {sorted(root_files)}"
    assert zone.get("categories") == ["docs"], f"SYS-ROOT categories 漂移: {zone.get('categories')}"
    # 通配边界在 charter 中成文（.md 语义通配仅限散文档，执行件 fail-closed）
    assert "categories" in zone["description"] or ".md" in zone["description"], (
        "SYS-ROOT charter 未成文语义通配边界"
    )


# ---------------------------------------------------------------------------
# VAL-SEAM-001 · 缝逐条复审＋例外登记簿＋死条目清理＋豁免区反向校验
# ---------------------------------------------------------------------------


def test_seams_each_have_review_record():
    """direct_connection 逐条复审留痕：[seam_review] 每缝一条五要素（VAL-SEAM-001）。

    11 条＝第四步 B3 原 9 缝＋第五步 M2 mpub-delegates-shared-resolver（获批
    切换批新增）＋governance-twin-shared-verdict（双写裁定批新增）。"""
    data = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    seam_ids = {c["id"] for c in data["direct_connection"]}
    assert len(seam_ids) == 11
    assert "mpub-delegates-shared-resolver" in seam_ids
    assert "governance-twin-shared-verdict" in seam_ids
    reviews = {r["seam"]: r for r in data.get("seam_review", {}).get("entries", [])}
    missing = seam_ids - set(reviews)
    assert missing == set(), f"缝复审记录缺: {sorted(missing)}"
    for seam_id, row in reviews.items():
        for key in ("verdict", "reason", "risk", "owner_module", "review_condition"):
            assert isinstance(row.get(key), str) and row[key], f"{seam_id} 复审缺 {key}"
        assert row["verdict"] in ("maintain", "rejudge"), f"{seam_id} verdict 词表外"


def test_seam_review_verdicts_all_maintain():
    """逐条复审结论登记（改判零：B3 批 9 缝＋M2 两批新缝全 maintain）。"""
    data = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    verdicts = {r["seam"]: r["verdict"] for r in data["seam_review"]["entries"]}
    assert len(verdicts) == 11
    # 「以前允许不永久继承」：每条 maintain 都必须带可触发的复审条件（非空成文）
    for seam_id, row in (
        (r["seam"], r) for r in data["seam_review"]["entries"] if r["verdict"] == "maintain"
    ):
        assert len(row["review_condition"]) >= 8, f"{seam_id} 复审条件表述过短（视为未复审）"


def test_pending_exceptions_has_no_mpub_entry():
    """暂留例外登记簿销账锁（VAL-SRC-002 终态）：mpub 条目获批切换后不得回填。

    2026-11-24 用户批准切换；切换落地＝双载体改委托共享解析器＋聚合 action
    分发包携带 module_resolution.py＋direct_connection mpub-delegates-shared-
    resolver 缝入册。登记簿回填该条＝撤销已批裁定，必须红。"""
    data = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    registry = data.get("pending_exceptions", {}).get("entries", [])
    assert isinstance(registry, list), "[pending_exceptions] 登记簿结构漂移"
    ids = [e.get("id") for e in registry]
    assert "mpub-resolver-single-source" not in ids, (
        "mpub-resolver-single-source 已销账（2026-11-24 获批切换），禁止回填"
    )
    assert "mpub-delegates-shared-resolver" in {c["id"] for c in data["direct_connection"]}
    src = SHARED_RESOLVER.read_text(encoding="utf-8")
    assert "resolve_delegating" in src, "共享解析器缺发布侧委托壳 resolve_delegating"
    engine_src = (REPO_ROOT / "src/infra_core/engine/droid_review/publish_findings.py").read_text(
        encoding="utf-8"
    )
    assert "_resolve_delegating" in engine_src, "发布器未委托共享解析器（切换回退）"


def test_exempt_zones_no_dead_entries(guard, rules):
    """豁免区死条目清理（SYS-LIBRARY）＋反向校验：豁免词表每区都在 syszone 在册。"""
    zone_ids = {
        z["id"]
        for z in tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))["syszone"]["zones"]
    }
    assert "SYS-LIBRARY" not in zone_ids, "SYS-LIBRARY 应已删除（批1）"
    for zone_id in guard.REFERENCE_SCAN_EXEMPT_ZONES:
        assert zone_id in zone_ids, (
            f"REFERENCE_SCAN_EXEMPT_ZONES 死条目 {zone_id}（不在 syszone 在册）——反向校验应拦"
        )


def test_exempt_zone_reverse_validation_red_on_dead_entry():
    """反向校验红判例：豁免词表塞死区 id → 校验拒绝（环境错误 fail-loud）。"""
    zone_ids = {
        z["id"]
        for z in tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))["syszone"]["zones"]
    }
    assert "GHOST-ZONE" not in zone_ids
    # 在册区词表 → 空（校验通过面）
    assert _GUARD._validate_exempt_zones(set(_GUARD.REFERENCE_SCAN_EXEMPT_ZONES), zone_ids) == set()
    # 死条目 → 环境错误（fail-loud，不静默缩覆盖）
    with pytest.raises(_GUARD.EnvironmentError_, match="dead entries"):
        _GUARD._validate_exempt_zones(
            set(_GUARD.REFERENCE_SCAN_EXEMPT_ZONES) | {"GHOST-ZONE"}, zone_ids
        )


# ---------------------------------------------------------------------------
# VAL-SRC-001 · 归属解析单源化（共享解析器三方对平）
# ---------------------------------------------------------------------------


def test_shared_resolver_module_exists_and_stdlib_only():
    """scripts/module_resolution.py 在树且 stdlib-only（守卫同纪律）。"""
    assert SHARED_RESOLVER.is_file(), "共享解析器缺席"
    import ast

    tree = ast.parse(SHARED_RESOLVER.read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    assert mods <= set(sys.stdlib_module_names), (
        f"非 stdlib 依赖: {sorted(mods - set(sys.stdlib_module_names))}"
    )


def _load_shared_resolver():
    spec = importlib.util.spec_from_file_location("module_resolution_under_test", SHARED_RESOLVER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["module_resolution_under_test"] = module
    spec.loader.exec_module(module)
    return module


def test_shared_resolver_semantics():
    """共享解析器语义：最长前缀＋tie=先登记者胜＋目录前缀/精确文件双形态。"""
    mr = _load_shared_resolver()
    data = tomllib.loads(MODULES_TOML_PATH.read_text(encoding="utf-8"))
    table = mr.build_table(data["module"])
    assert mr.resolve("src/infra_core/engine/droid_review/publish_findings.py", table) == "M-PUB"
    assert mr.resolve("src/infra_core/engine/inflight_cap.py", table) == "M-CAP"
    assert mr.resolve("no/such/path.py", table) is None
    # tie=先登记者胜（共享口径；构造平手样本）
    tie_table = mr.build_table(
        [
            {"id": "M-ZZ", "paths": ["shared/x"]},
            {"id": "M-AA", "paths": ["shared/x"]},
        ]
    )
    assert mr.resolve("shared/x", tie_table) == "M-ZZ", "平手应择先登记者胜"


def test_shared_resolver_parity_full_tree():
    """全量对平（VAL-SRC-001，第五步 M2 四方化）：共享解析器 ↔ 守卫 Rules.resolve
    模块面 ↔ hardening_baseline.resolve_owner ↔ mpub resolve_owning_module
    （发布侧委托面）对真树 tracked 全量逐件一致。"""
    import importlib.util as ilu

    mr = _load_shared_resolver()
    data = tomllib.loads(MODULES_TOML_PATH.read_text(encoding="utf-8"))
    table = mr.build_table(data["module"])

    spec_hb = ilu.spec_from_file_location("hardening_baseline_under_test", HARDENING_TOOL)
    assert spec_hb is not None and spec_hb.loader is not None
    hb = ilu.module_from_spec(spec_hb)
    spec_hb.loader.exec_module(hb)
    hb_table = hb.load_module_paths(MODULES_TOML_PATH)

    rules = _GUARD.load_rules(REPO_ROOT)
    files = _GUARD.find_tracked(REPO_ROOT)
    mismatches = []
    for rel in files:
        shared = mr.resolve(rel, table)
        got_guard = rules.resolve(rel)
        guard_module = got_guard.id if got_guard.surface == "module" else None
        got_hb = hb.resolve_owner(rel, hb_table)
        got_mpub = resolve_owning_module(rel, MODULES_TOML_PATH)
        if not (shared == guard_module == got_hb == got_mpub):
            mismatches.append(
                f"{rel}: shared={shared} guard={guard_module} hb={got_hb} mpub={got_mpub}"
            )
    assert mismatches == [], f"四方对平不一致 {len(mismatches)} 件: {mismatches[:10]}"


def test_mpub_resolver_delegation_semantics(tmp_path: Path):
    """发布侧委托壳语义等价回归（切换批锁定，防降级面回退）：

    * 正常命中/未命中与共享解析器逐件一致（委托零逻辑）；
    * 文件缺失/损坏 TOML/登记行缺 id/paths 非法 → None（None 降级语义逐字保持，
      「归属面缺失不得制造扣押」——切换批准范围恰恰是保留该语义）；
    * 平手口径随共享解析器（先登记者胜）。"""
    mr = _load_shared_resolver()

    good = tmp_path / "good.toml"
    good.write_text(
        """
[[module]]
id = "M-ZZ"
paths = ["shared/x"]

[[module]]
id = "M-AA"
paths = ["shared/y/"]
""",
        encoding="utf-8",
    )
    assert mr.resolve_delegating("shared/x", good) == "M-ZZ"
    assert mr.resolve_delegating("shared/y/p.py", good) == "M-AA"
    assert mr.resolve_delegating("elsewhere/z.py", good) is None
    assert mr.resolve_delegating("shared/x", good) == mr.resolve(
        "shared/x", mr.build_table(tomllib.loads(good.read_text(encoding="utf-8"))["module"])
    )

    missing = tmp_path / "absent.toml"
    assert mr.resolve_delegating("shared/x", missing) is None

    broken = tmp_path / "broken.toml"
    broken.write_text("not valid toml [", encoding="utf-8")
    assert mr.resolve_delegating("shared/x", broken) is None

    dirty_row = tmp_path / "dirty.toml"
    dirty_row.write_text(
        """
[[module]]
paths = ["shared/x"]
""",
        encoding="utf-8",
    )
    assert mr.resolve_delegating("shared/x", dirty_row) is None

    engine_src = (REPO_ROOT / "src/infra_core/engine/droid_review/publish_findings.py").read_text(
        encoding="utf-8"
    )
    assert "def resolve_owning_module" in engine_src
    assert "_resolve_delegating(file_path, modules_toml)" in engine_src, (
        "resolve_owning_module 函数体必须纯委托（本地最长前缀循环已退役）"
    )


def test_bundle_carries_module_resolution_copy():
    """聚合 action 分发包携带共享解析器平铺副本（M2 获批切换批）。

    分发完整性（文件在册）与 bundle 内一致性（与 scripts/ 正本字节一致）双断言；
    字节漂移即红（mirrors.toml 第二对登记的 drift 防护测试面）。"""
    bundled = ACTION_DIR / "module_resolution.py"
    assert bundled.is_file(), "聚合 action 分发包缺 module_resolution.py"
    assert bundled.read_bytes() == SHARED_RESOLVER.read_bytes(), (
        "actions/droid-review-aggregate/module_resolution.py 与 scripts/module_resolution.py "
        "漂移——分发包副本必须与正本字节一致（改动双侧同步）"
    )


def test_governance_twin_single_verdict_source():
    """governance 双写裁定面（第五步 M2 裁定批，缝 governance-twin-shared-verdict）：

    * 收敛形态：src 正本与 action 分发副本逐字节一致（98% AST 等价双写退役）；
    * mirrors.toml 登记轨道在册（第四对，guard_test 指 TestGovernanceActionByteTwin）；
    * suppress.json 真重复条目迁出（真源→豁免轨道，防双轨登记）；
    * 双载体同判定表（决策表逐例一致，等价锁语义保留）。"""
    src_twin = REPO_ROOT / "src" / "infra_core" / "governance.py"
    action_twin = REPO_ROOT / "actions" / "governance-check" / "governance_check.py"
    assert src_twin.is_file() and action_twin.is_file()
    assert src_twin.read_bytes() == action_twin.read_bytes(), (
        "governance 字节孪生漂移：正本重写收敛后两载体必须逐字节一致"
    )

    mirrors = tomllib.loads((REPO_ROOT / ".evolution" / "mirrors.toml").read_text(encoding="utf-8"))
    gov_pair = {
        frozenset((m["path_a"], m["path_b"]))
        for m in mirrors.get("mirrors", [])
        if frozenset(
            (
                m["path_a"],
                m["path_b"],
            )
        )
        == frozenset(
            (
                "actions/governance-check/governance_check.py",
                "src/infra_core/governance.py",
            )
        )
    }
    assert gov_pair, "mirrors.toml 缺 governance 字节孪生对登记（裁定落地形态）"
    suppress = json.loads((REPO_ROOT / ".evolution" / "suppress.json").read_text(encoding="utf-8"))
    for entry in suppress.get("suppressed", []):
        location = str(entry.get("location", ""))
        assert "src/infra_core/governance.py" not in location, (
            f"governance 对条目回流 suppress.json（{location}）：豁免归 mirrors.toml，双轨禁止"
        )

    data = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    seam_ids = {c["id"] for c in data["direct_connection"]}
    assert "governance-twin-shared-verdict" in seam_ids, "裁定缝未入册"


def test_governance_twin_no_forked_verdict_implementation():
    """正本不得回退为分叉判定实现（98% AST 等价双写退役锁）。

    收敛后正本函数体与 action 侧一致（AST dump 相等）；恢复独立实现
    （如 GovernanceVerdict dataclass 形态）即本测试红——裁定收敛不可静默撤销。"""
    import ast

    src_tree = ast.parse(
        (REPO_ROOT / "src" / "infra_core" / "governance.py").read_text(encoding="utf-8")
    )
    names = {"check_governance", "_match_any", "_parse_patterns", "main"}
    src_bodies = {
        node.name: ast.dump(node)
        for node in ast.walk(src_tree)
        if isinstance(node, ast.FunctionDef) and node.name in names
    }
    action_tree = ast.parse(
        (REPO_ROOT / "actions" / "governance-check" / "governance_check.py").read_text(
            encoding="utf-8"
        )
    )
    action_bodies = {
        node.name: ast.dump(node)
        for node in ast.walk(action_tree)
        if isinstance(node, ast.FunctionDef) and node.name in names
    }
    assert set(src_bodies) == names, f"正本缺收敛判定函数: {names - set(src_bodies)}"
    assert src_bodies == action_bodies, "判定函数 AST 不一致（收敛回退或单侧漂移）"


def test_guard_uses_shared_resolver():
    """守卫归属解析单源化：check_module_wall 模块面解析调用共享解析器（零复制实现）。"""
    source = GUARD_PATH.read_text(encoding="utf-8")
    assert "module_resolution" in source, "守卫未接共享解析器"
    assert "import module_resolution" in source or "from module_resolution" in source


def test_guard_module_resolution_still_fail_loud(tmp_path: Path):
    """双故障策略保形（守卫侧 fail-loud）：规则源缺失路径 → 环境错误 exit 2。"""
    # 空目录 cwd（守卫在无规则源目录运行 = 环境错误，既有语义零变更——锁单
    # 源化不软化故障面）。
    code, out = _run_guard(tmp_path, "--full-repo")
    assert code == 2, out
    assert "ENV-ERROR" in out


# ---------------------------------------------------------------------------
# deptry DEP001 · scripts/ 内裸名 sibling import 的首方登记（scoped 单条目）
# ---------------------------------------------------------------------------


def test_deptry_known_first_party_scoped_registration():
    """deptry DEP001 零报靠首方登记承载：module_resolution 进 known_first_party。

    check_module_wall.py／hardening_baseline.py 以 sys.path.insert＋裸名形态
    import 同目录共享解析器（仓内首方模块，非外部依赖）；deptry 0.25.1 无
    此登记时报 DEP001。登记必须 scoped 到该单模块：DEP001 规则本体不跳过、
    不允许通配放宽。
    """
    import tomllib

    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    deptry = data.get("tool", {}).get("deptry", {})
    first_party = deptry.get("known_first_party")
    assert isinstance(first_party, list), "known_first_party 未登记或非列表"
    assert first_party == ["module_resolution"], (
        f"known_first_party 必须 scoped 到共享解析器单模块，禁止通配: {first_party}"
    )
    per_rule = deptry.get("per_rule_ignores", {}).get("DEP001", [])
    assert "module_resolution" not in per_rule, "首方模块禁走 DEP001 例外面"


# ---------------------------------------------------------------------------
# VAL-GUARD-001 · 混合变更守卫（--changes 模式三态判例）
# ---------------------------------------------------------------------------

_REGISTRY_FACE = "docs/specs/modules.toml"
_FUNCTION_FACE = "src/infra_core/autofix_demo.py"


def _changes_file(root: Path, lines: list[str], declaration: bool) -> Path:
    body = list(lines)
    if declaration:
        body.insert(0, "# wall-registry-change: true")
    p = root / "_probe_b3_changes.txt"
    p.write_text("\n".join(body) + "\n", encoding="utf-8")
    return p


def test_mixed_change_without_declaration_red(probe_tree_b3: Path):
    """无声明混合变更 → 红（mixed-registry-change，点名双面）；撤探针 → 绿。"""
    (probe_tree_b3 / _REGISTRY_FACE).parent.mkdir(parents=True, exist_ok=True)
    changes = _changes_file(
        probe_tree_b3, [f"M\t{_REGISTRY_FACE}", f"M\t{_FUNCTION_FACE}"], declaration=False
    )
    code, out = _run_guard(probe_tree_b3, "--changes", changes.name)
    assert code == 1, f"无声明混合变更应红:\n{out}"
    assert RULE_MIXED in out, out
    assert _REGISTRY_FACE in out and _FUNCTION_FACE in out, out

    changes.unlink()
    code, out = _run_guard(probe_tree_b3, "--full-repo")
    assert code == 0, out


def test_mixed_change_with_declaration_green_and_recorded(probe_tree_b3: Path):
    """带声明混合变更 → 绿且声明行留痕（输出含声明承接面）；撤探针 → 绿。"""
    (probe_tree_b3 / _REGISTRY_FACE).parent.mkdir(parents=True, exist_ok=True)
    changes = _changes_file(
        probe_tree_b3, [f"M\t{_REGISTRY_FACE}", f"M\t{_FUNCTION_FACE}"], declaration=True
    )
    code, out = _run_guard(probe_tree_b3, "--changes", changes.name)
    assert code == 0, f"带声明混合变更应绿:\n{out}"
    assert "wall-registry-change" in out, f"声明未留痕:\n{out}"

    changes.unlink()
    code, out = _run_guard(probe_tree_b3, "--full-repo")
    assert code == 0, out


def test_pure_function_change_unaffected(probe_tree_b3: Path):
    """纯功能变更（零登记面）→ 不触发混合判词（守卫行为不受影响）。"""
    (probe_tree_b3 / _FUNCTION_FACE).parent.mkdir(parents=True, exist_ok=True)
    changes = _changes_file(probe_tree_b3, [f"M\t{_FUNCTION_FACE}"], declaration=False)
    code, out = _run_guard(probe_tree_b3, "--changes", changes.name)
    assert code == 0, out
    assert RULE_MIXED not in out

    changes.unlink()


def test_pure_registry_change_unaffected(probe_tree_b3: Path):
    """纯登记变更（零功能面）→ 不触发混合判词（登记 PR 正常路径）。"""
    (probe_tree_b3 / _REGISTRY_FACE).parent.mkdir(parents=True, exist_ok=True)
    changes = _changes_file(probe_tree_b3, [f"M\t{_REGISTRY_FACE}"], declaration=False)
    code, out = _run_guard(probe_tree_b3, "--changes", changes.name)
    assert code == 0, out
    assert RULE_MIXED not in out

    changes.unlink()


def test_check_fix_has_test_in_registry_faces(probe_tree_b3: Path):
    """check_fix_has_test 同模式：守卫本体＋check_fix_has_test 均计登记面。"""
    faces = {"scripts/check_module_wall.py", "scripts/check_fix_has_test.py"}
    for f in faces:
        (probe_tree_b3 / f).parent.mkdir(parents=True, exist_ok=True)
    lines = [f"M\t{f}" for f in sorted(faces)] + [f"M\t{_FUNCTION_FACE}"]
    changes = _changes_file(probe_tree_b3, lines, declaration=False)
    code, out = _run_guard(probe_tree_b3, "--changes", changes.name)
    assert code == 1 and RULE_MIXED in out, out
    changes.unlink()
    code, out = _run_guard(probe_tree_b3, "--full-repo")
    assert code == 0, out


# ---------------------------------------------------------------------------
# 探针树基座（B3 专用：真树 tracked 复制＋自建 git；与 B1/B2 套同构）
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def probe_tree_b3(tmp_path_factory: pytest.TempPathFactory) -> Path:
    import shutil

    with tree_probe_lock():
        root = tmp_path_factory.mktemp("b3-probe")
        target = root / "tree"
        target.mkdir()
        manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
        assert manifest, "真树 tracked 清单为空，探针基座无法构建"
        for raw in manifest.split(b"\0"):
            if not raw:
                continue
            rel = raw.decode("utf-8", "surrogateescape")
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO_ROOT / rel, dst)
        # 施工窗口补拷：真源登记引用的未跟踪新件（module_resolution.py 在本批
        # PR 合入前处于 untracked 态——登记契约核验要求它在探针树可见；合入后
        # 该文件入 tracked 清单，此段成为无害冗余）。
        for rel in ("scripts/module_resolution.py",):
            src = REPO_ROOT / rel
            if src.is_file() and not (target / rel).is_file():
                (target / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target / rel)
        subprocess.run(["git", "init", "-q"], check=True, cwd=target)
        subprocess.run(["git", "add", "-A"], check=True, cwd=target)
        subprocess.run(
            [
                "git",
                "-c",
                "user.email=probe@example.invalid",
                "-c",
                "user.name=probe",
                "commit",
                "-q",
                "-m",
                "probe base",
            ],
            check=True,
            cwd=target,
        )
    return target
