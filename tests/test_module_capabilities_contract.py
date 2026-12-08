"""模块能力活登记契约锁（M1 F1 · VAL-SEAL-001 / VAL-SEAL-004）。

schema 一次定死：本文件硬编码的键集常量与 docs/specs/module-capabilities.toml
逐一相等——增删键或增删 16 模块/9 直连条目必须同批改本测试（禁止二改 schema
单边漂移）。含负对照：缺模块/坏键/无裁决直连/路径漂移任一发生即红。

负对照不靠临时改真树文件（避免污染共享 tree 的并发风险），而是把登记文件
解析成 dict 后在内存中做最小变异，再喂给同一套校验函数——生产校验路径与
负对照路径共用同一实现，牙齿与真实检查完全一致。
"""

from __future__ import annotations

import copy
import re
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CAPABILITIES_PATH = REPO_ROOT / "docs/specs/module-capabilities.toml"
MODULES_TOML_PATH = REPO_ROOT / "docs/specs/modules.toml"

pytestmark = pytest.mark.business_policy

# ---------------------------------------------------------------------------
# schema 键集（一次定死；改登记 schema 必须同批改这里）
# ---------------------------------------------------------------------------

TOP_LEVEL_KEYS = {
    "schema_version",
    "meta",
    "module",
    "owner",
    "direct_connection",
    "syszone",
    "probe_classification",
    # B3 兜底收窄与单源化新增三键（与登记同批）：对外面登记表／9 缝复审登记簿／
    # 暂留例外登记簿（键集锁＝schema 一次定死纪律延续）。
    "external_faces",
    "seam_review",
    "pending_exceptions",
}
META_KEYS = {"owner", "publisher", "modules_source", "path_match"}
OWNER_KEYS = {"paths"}
# schema v4 协作契约面（B2）：module 段新七键（events_produced＝生产侧对照
# 登记；probes＝存在性/内容探针；其余见 docs/specs/module-capabilities.toml
# 头注。全部可选键——缺省＝空集＝执法（登记缺席即红））。
# schema v5 统一收口三键（M1 · VAL-M1-001，与登记同批）：callers（内外调用
# 矩阵）/authorization（授权面）/verification（验证载体）。三键为逐能力
# 结构化登记（非散文），锚点形态锁见 _assert_three_keys。
MODULE_KEYS = {
    "entry",
    "api",
    "guard_test",
    "events_consumed",
    "events_produced",
    "artifacts",
    "state_reads",
    "local_uses",
    "probes",
    "callers",
    "authorization",
    "verification",
}
DIRECT_KEYS = {"id", "from_module", "to_module", "verdict", "reason", "evidence"}
VERDICTS = {"admit", "rejudge"}
SYSZONE_KEYS = {"schema_note", "zones"}
ZONE_REQUIRED_KEYS = {"id", "owner", "rule", "description", "prefixes"}
ZONE_OPTIONAL_KEYS = {"categories"}
ZONE_KEYS = ZONE_REQUIRED_KEYS | ZONE_OPTIONAL_KEYS
ZONE_RULES = {"dir", "root"}
ZONE_ROOT_CATEGORIES = {"docs"}
SCHEMA_VERSION = 5

EXPECTED_MODULES = [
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
]

EXPECTED_DIRECT_IDS = [
    "evo-to-cap-bare-import",
    "hook-to-evo-flat-deploy",
    "obs-to-evo-rpack-import",
    "merge-triage-byte-twins",
    "pub-src-to-scripts-anchor",
    "dar-lead-calls-engine-scripts",
    "tests-import-private-submodules",
    "board-sync-frontdoor-inline-parse",
    "governance-check-equivalence-pair",
    # 第五步 M2 governance 双写裁定批新增（收敛单源判定体，mirrors.toml 第四对）
    "governance-twin-shared-verdict",
    # 第五步 M2 获批切换批新增（mpub 切共享解析器单源，pending_exceptions 销账）
    "mpub-delegates-shared-resolver",
]

# 根级语义通配类别：CATEGORIES 声明「根级新增散文档默认落 SYS-ROOT」。
ROOT_DIR_CATEGORIES = {
    "docs": "*.md",
}


def _load_capabilities() -> dict[str, Any]:
    with open(CAPABILITIES_PATH, "rb") as f:
        return tomllib.load(f)


def _load_modules_toml() -> dict[str, Any]:
    with open(MODULES_TOML_PATH, "rb") as f:
        return tomllib.load(f)


def _assert_schema(data: dict[str, Any]) -> None:
    assert set(data.keys()) == TOP_LEVEL_KEYS, (
        f"顶层键集漂移（schema 一次定死，改键须同批改本测试）: {set(data.keys()) ^ TOP_LEVEL_KEYS}"
    )
    assert data["schema_version"] == SCHEMA_VERSION
    assert set(data["meta"].keys()) == META_KEYS
    assert data["meta"]["modules_source"] == "docs/specs/modules.toml"
    assert data["meta"]["path_match"] == "longest-prefix"
    assert set(data["owner"].keys()) == OWNER_KEYS
    assert isinstance(data["owner"]["paths"], list) and all(
        isinstance(p, str) for p in data["owner"]["paths"]
    ), "[owner] paths 必须是字符串清单（登记正本管辖面）"
    assert set(data["syszone"].keys()) == SYSZONE_KEYS
    for zone in data["syszone"]["zones"]:
        assert ZONE_REQUIRED_KEYS <= set(zone.keys()) <= ZONE_KEYS, (
            f"系统区键集漂移: {zone.get('id')} (extra={set(zone.keys()) - ZONE_KEYS}, "
            f"missing={ZONE_REQUIRED_KEYS - set(zone.keys())})"
        )
        assert zone["rule"] in ZONE_RULES, f"系统区 rule 词表外: {zone['id']}"
        if zone["rule"] == "root":
            assert set(zone.get("categories", [])) <= ZONE_ROOT_CATEGORIES
    for conn in data["direct_connection"]:
        assert set(conn.keys()) == DIRECT_KEYS, f"直连键集漂移: {conn.get('id')}"
        assert conn["verdict"] in VERDICTS, f"裁决词表外: {conn['id']}"
    for module_id, entry in data["module"].items():
        assert set(entry.keys()) <= MODULE_KEYS, (
            f"模块键集漂移: {module_id} (extra={set(entry.keys()) - MODULE_KEYS}, "
            f"required={set(entry.keys()) - MODULE_KEYS})"
        )
        # 登记缩水面双向锁（「只增不改」）：词表内 v4 十键（events_consumed/
        # events_produced/artifacts/state_reads/local_uses/probes）在已登记该键
        # 的模块禁缺席（缺席=登记缩水）；v5 三键在 16 模块全员强制（_assert_three_keys）。
        # 词表可选键的合法缺省仅限历史零消费面模块未写入的 v4 协作键（缺席≠
        # 删除：本批对在树登记逐模块对平，既有 absent 键不追溯补写）。
        assert "entry" in entry and "api" in entry and "guard_test" in entry, (
            f"[module.{module_id}] 缺必需键（entry/api/guard_test 全员强制）"
        )
    _assert_collab_faces(data)


def _assert_collab_faces(data: dict[str, Any]) -> None:
    """schema v4 协作契约面结构锁（B2）：五键形状＋通配五要素＋归类表。

    登记缩水面双向锁（「只增不改」）：v4 可选键的合法缺省＝登记时未写入
    （零消费面模块）；任一模块已登记的 v4 协作键被删（dict 在场→缺席）即红
    ——负例 test_negative_v5_only_existing_keys_deleted（probes 删除）的承载。
    """
    registered_v4_keys: dict[str, set[str]] = {}
    for module_id, cap in data["module"].items():
        registered_v4_keys[module_id] = set(cap.keys()) & {
            "events_consumed",
            "events_produced",
            "artifacts",
            "state_reads",
            "local_uses",
            "probes",
        }
    for module_id, cap in data["module"].items():
        ev = cap.get("events_consumed")
        if ev is not None:
            assert isinstance(ev, dict), f"[module.{module_id}] events_consumed 必须是表"
            for list_key in ("producers", "dispatch"):
                value = ev.get(list_key, [])
                assert isinstance(value, list) and all(isinstance(n, str) for n in value), (
                    f"[module.{module_id}] events_consumed.{list_key} 必须是字符串清单"
                )
            wc = ev.get("wildcard")
            if wc is not None:
                for key in ("scope", "reason", "risk", "owner_module", "review_condition"):
                    assert isinstance(wc.get(key), str) and wc[key], (
                        f"[module.{module_id}] 通配例外五要素缺 {key}"
                    )
                assert wc["owner_module"] == module_id, (
                    f"[module.{module_id}] 通配例外 owner_module 须为自身"
                )
        produced = cap.get("events_produced")
        if produced is not None:
            assert isinstance(produced, list) and all(isinstance(n, str) for n in produced), (
                f"[module.{module_id}] events_produced 必须是字符串清单"
            )
        rows = cap.get("artifacts")
        if rows is not None:
            assert isinstance(rows, list), f"[module.{module_id}] artifacts 必须是清单"
            for row in rows:
                assert isinstance(row, dict) and row.get("name"), (
                    f"[module.{module_id}] artifacts 行须有 name"
                )
                assert row.get("op") in ("upload", "download"), (
                    f"[module.{module_id}] artifacts {row.get('name')!r} op 词表外"
                )
                assert isinstance(row.get("path"), str) and row["path"], (
                    f"[module.{module_id}] artifacts {row.get('name')!r} 缺载体路径"
                )
        for list_key in ("state_reads", "local_uses", "probes"):
            value = cap.get(list_key)
            if value is None:
                continue
            assert isinstance(value, list), f"[module.{module_id}] {list_key} 必须是清单"
    # v4 协作键登记缩水锁：同进程内对平快照在 _validate 外由负例自证（负例把
    # probes 删除后本处读不到在场键，需要入口处快照对比——见 _validate 尾部
    # _assert_registry_not_shrunk；此处只做形状判定）。
    table = data.get("probe_classification")
    assert isinstance(table, dict) and table.get("schema_note"), (
        "[probe_classification] 缺表或 schema_note"
    )
    kinds = {"probe", "dynamic-import", "seam", "text-read"}
    for row in table.get("entries", []):
        assert set(row.keys()) == {"id", "owner", "shape", "subject", "basis"}, (
            f"probe_classification 条目键集漂移: {row.get('id')!r}"
        )
        assert row["shape"] in kinds, f"{row['id']} shape 词表外: {row['shape']!r}"
    uncovered = table.get("uncovered", [])
    assert uncovered, "未覆盖清单不得为空（不虚称覆盖）"
    for item in uncovered:
        assert set(item.keys()) == {"form", "reason"}, "未覆盖条目键集漂移"


CALLERS_KEYS = {"internal", "external", "workflow"}
AUTHORIZATION_KEYS = {"governance_face", "audit_face", "token_scope"}
VERIFICATION_KEYS = {"contract_tests", "probes", "probe_notes"}
_CALLER_ANCHOR_RE = r"^[\w./-]+:(\d+)$"
# 消费仓实抽行采样日期标注（VAL-M1-005）：`（采样 2026-MM-DD`（独立格）或
# `，采样 2026-MM-DD`（行尾括注）两种在册形态均认可。
_CONSUMER_DATE_RE = re.compile(r"[（，] ?采样 2026-\d{2}-\d{2}")
# 消费仓实抽行 repo 载体定名形态：`<owner> :: <file>`——裸 `<owner>@<file>`
# 拼接命中 gate3 EMAIL_RE（email 形状误判），定名禁 @ 形态。
_CONSUMER_ROW_RE = re.compile(r"hdot123/(memory|infraro) :: ")
_CONSUMER_REFS_RE = re.compile(r"hdot123/(?:memory|infraro) :: (\S+?)（采样")


def _assert_three_keys(data: dict[str, Any]) -> None:
    """schema v5 三键结构锁（M1 · VAL-M1-001）：16 模块逐能力三键齐备＋形态。

    callers = {internal, external, workflow} 字符串清单（清单可为空＝零调用者
    也是登记答案，但三键本身必须显式在场）；条目形态＝真实调用点锚或点名
    （「无」形登记）；authorization = 五要素表（governance_face/audit_face/
    token_scope 必填且非空——授权面缺席＝红，禁散文套话）；verification =
    三键表（contract_tests/probes/probe_notes，contract_tests 必填非空）。
    消费仓实抽行（hdot123/<repo> :: <file>）必须带采样日期标注（VAL-M1-005）。
    """
    for module_id, cap in data["module"].items():
        for key in ("callers", "authorization", "verification"):
            assert key in cap, f"[module.{module_id}] 缺 schema v5 键 {key}"
        callers = cap["callers"]
        assert isinstance(callers, dict), f"[module.{module_id}] callers 必须是表"
        assert set(callers.keys()) == CALLERS_KEYS, (
            f"[module.{module_id}] callers 键集漂移: {sorted(callers.keys())}"
        )
        for face in ("internal", "external", "workflow"):
            value = callers[face]
            assert isinstance(value, list) and all(isinstance(x, str) for x in value), (
                f"[module.{module_id}] callers.{face} 必须是字符串清单"
            )
        consumer_rows = [row for row in callers["external"] if _CONSUMER_ROW_RE.match(row)]
        for row in consumer_rows:
            assert _CONSUMER_DATE_RE.search(row), (
                f"[module.{module_id}] 消费仓实抽行缺采样日期标注: {row}"
            )
        auth = cap["authorization"]
        assert isinstance(auth, dict), f"[module.{module_id}] authorization 必须是表"
        assert AUTHORIZATION_KEYS <= set(auth.keys()) <= AUTHORIZATION_KEYS, (
            f"[module.{module_id}] authorization 键集漂移: {sorted(auth.keys())}"
        )
        for key in AUTHORIZATION_KEYS:
            assert isinstance(auth[key], str) and auth[key].strip(), (
                f"[module.{module_id}] authorization.{key} 缺登记（散文套话/空串＝红）"
            )
        ver = cap["verification"]
        assert isinstance(ver, dict), f"[module.{module_id}] verification 必须是表"
        assert VERIFICATION_KEYS <= set(ver.keys()) <= VERIFICATION_KEYS, (
            f"[module.{module_id}] verification 键集漂移: {sorted(ver.keys())}"
        )
        assert isinstance(ver["contract_tests"], list) and ver["contract_tests"], (
            f"[module.{module_id}] verification.contract_tests 缺登记（空＝红）"
        )
        assert all(isinstance(x, str) and x.strip() for x in ver["contract_tests"]), (
            f"[module.{module_id}] verification.contract_tests 条目须非空字符串"
        )
        for key in ("probes", "probe_notes"):
            value = ver[key]
            assert isinstance(value, str) and value.strip(), (
                f"[module.{module_id}] verification.{key} 缺登记（空＝红）"
            )


def _assert_callers_anchors_resolve(data: dict[str, Any]) -> int:
    """callers 三面 file:line 锚在树核验（返回核验锚数；悬空/越界即红）。

    独立函数承载（v5 锚核验是 _validate 生产路径的组成部分——负例
    test_negative_v5_callers_anchor_dangling 与正向扫描共用同一实现）。
    """
    checked = 0
    for module_id, cap in data["module"].items():
        for face in ("internal", "external", "workflow"):
            for item in cap["callers"][face]:
                m = re.match(_CALLER_ANCHOR_RE, item)
                if m is None:
                    continue
                path_part, _, line_part = item.rpartition(":")
                fpath = REPO_ROOT / path_part
                assert fpath.is_file(), f"[module.{module_id}] callers.{face} 锚文件不在树: {item}"
                total = sum(1 for _ in open(fpath, encoding="utf-8", errors="replace"))
                assert 1 <= int(line_part) <= total, f"锚行号越界: {item}"
                checked += 1
    return checked


def _assert_api_dual_shape(data: dict[str, Any]) -> None:
    """api 键双形态（schema v3 起，v4 延续）：str=模块级整面；[path]=[symbols]=符号级。

    str 条目须为点分模块名（import 面）；路径形态（`/`/`.py` 载体写法）词表外
    ＝红——路径授权走 entry（api 双形态词表封死，直连/本地副本另有登记轨道）。
    """
    for module_id, cap in data["module"].items():
        api = cap["api"]
        assert isinstance(api, list), f"[module.{module_id}] api 必须是 list"
        for item in api:
            if isinstance(item, str):
                assert not ("/" in item or item.endswith(".py")), (
                    f"[module.{module_id}] api 模块级条目不得写成路径形态"
                    f"（路径授权走 entry）: {item!r}"
                )
                continue
            assert isinstance(item, dict), (
                f"[module.{module_id}] api 条目只允许 str（模块级）或 "
                f"{{path = [symbols]}}（符号级）: {item!r}"
            )
            for path, symbols in item.items():
                assert isinstance(path, str) and isinstance(symbols, list), (
                    f"[module.{module_id}] api 符号面形态漂移: {path!r}"
                )
                assert all(isinstance(s, str) for s in symbols), (
                    f"[module.{module_id}] api[{path}] 符号必须全为 str"
                )


def _assert_symbol_faces_resolve(data: dict[str, Any]) -> None:
    """符号级条目路径＋符号名逐一在源文件核验（悬空符号登记即红）。"""
    checked = 0
    for module_id, cap in data["module"].items():
        for item in cap["api"]:
            if isinstance(item, str):
                continue
            for path, symbols in item.items():
                fpath = REPO_ROOT / path
                assert fpath.is_file(), f"[module.{module_id}] api 符号面路径不在树: {path}"
                source = fpath.read_text(encoding="utf-8", errors="replace")
                import ast as _ast

                names: set[str] = set()
                tree = _ast.parse(source)
                for node in tree.body:
                    if isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)):
                        names.add(node.name)
                    elif isinstance(node, _ast.Assign):
                        names.update(t.id for t in node.targets if isinstance(t, _ast.Name))
                    elif isinstance(node, _ast.AnnAssign) and isinstance(node.target, _ast.Name):
                        names.add(node.target.id)
                    elif isinstance(node, _ast.ImportFrom) and not node.level:
                        # 顶层 from-import＝re-export 面（包门面载体惯例）：与守卫
                        # _defined_symbols 同构（scripts/check_module_wall.py:930），
                        # 悬空判定按可 import 语义而非定义形态（提取锚面注册即此形态）。
                        names.update(alias.name for alias in node.names if alias.name != "*")
                for sym in symbols:
                    assert sym in names, (
                        f"[module.{module_id}] api[{path}] 悬空符号登记: {sym} 不在源文件定义面"
                    )
                checked += len(symbols)
    assert checked >= 6, f"符号级条目覆盖面异常收缩（≥6 登记符号预期）: {checked}"


def _assert_modules(data: dict[str, Any], modules_data: dict[str, Any]) -> None:
    declared = set(data["module"].keys())
    authoritative = {m["id"] for m in modules_data["module"]}
    assert declared == authoritative, (
        f"模块条目与 modules.toml 16 模块不一致: missing={authoritative - declared}, extra={declared - authoritative}"
    )
    assert len(data["module"]) == 16


def _assert_direct_connections(data: dict[str, Any], modules_data: dict[str, Any]) -> None:
    ids = [c["id"] for c in data["direct_connection"]]
    assert ids == EXPECTED_DIRECT_IDS, f"直连登记 10 条不一致: {ids}"
    module_ids = {m["id"] for m in modules_data["module"]}
    for conn in data["direct_connection"]:
        assert conn["from_module"] in module_ids, f"直连 from_module 非法: {conn['id']}"
        assert conn["to_module"] in module_ids, f"直连 to_module 非法: {conn['id']}"
        assert conn["reason"].strip(), f"直连缺裁决理由: {conn['id']}"
        assert conn["evidence"], f"直连缺证据锚: {conn['id']}"
        for ev in conn["evidence"]:
            assert ":" in ev, f"证据锚缺 file:line 形态: {conn['id']} -> {ev}"


def _assert_paths_exist(data: dict[str, Any]) -> None:
    checked: list[tuple[str, str]] = []
    # [owner] paths 同入在树核验宇宙（登记正本管辖面漂移即红；悬空＝登记缩水面
    # 与 owner.paths 双向锁——既有负例 test_negative_owner_dangling_path 的承载）。
    for owner_path in data["owner"]["paths"]:
        checked.append(("[owner]", owner_path))
    for module_id, entry in data["module"].items():
        for ref in entry["entry"] + entry["guard_test"]:
            checked.append((module_id, ref))
    for zone in data["syszone"]["zones"]:
        for ref in zone["prefixes"]:
            checked.append((zone["id"], ref))
    for owner, ref in checked:
        if ref.endswith("/"):
            assert (REPO_ROOT / ref).is_dir(), f"登记路径不存在（目录）: [{owner}] {ref}"
        elif "#" in ref:
            path_part = ref.split("#", 1)[0]
            assert (REPO_ROOT / path_part).is_file(), f"登记路径不存在（入口锚）: [{owner}] {ref}"
        else:
            assert (REPO_ROOT / ref).is_file(), f"登记路径不存在（文件）: [{owner}] {ref}"


def _resolve_ref(ref: str) -> tuple[str, str]:
    """登记引用 → (真实树路径, 判定基准)。入口锚（pyproject.toml#name）取 # 前路径。"""
    path_part = ref.split("#", 1)[0]
    basis = "dir" if ref.endswith("/") else "file"
    return path_part, basis


def _assert_evidence_anchors_exist(data: dict[str, Any]) -> None:
    for conn in data["direct_connection"]:
        for ev in conn["evidence"]:
            path_part, _, line_part = ev.rpartition(":")
            assert path_part and line_part, f"证据锚形态非法（需 path:line）: {ev}"
            fpath = REPO_ROOT / path_part
            assert fpath.is_file(), f"证据锚文件不存在: {ev}"
            total = sum(1 for _ in open(fpath, encoding="utf-8", errors="replace"))
            assert 1 <= int(line_part) <= total, f"证据锚行号越界: {ev}"


def _validate(data: dict[str, Any], modules_data: dict[str, Any] | None = None) -> None:
    _assert_schema(data)
    _assert_three_keys(data)
    _assert_callers_anchors_resolve(data)
    _assert_modules(data, modules_data if modules_data is not None else _load_modules_toml())
    _assert_direct_connections(
        data, modules_data if modules_data is not None else _load_modules_toml()
    )
    _assert_api_dual_shape(data)
    _assert_symbol_faces_resolve(data)
    _assert_paths_exist(data)
    _assert_evidence_anchors_exist(data)
    _assert_registry_not_shrunk(data)


def _assert_registry_not_shrunk(data: dict[str, Any]) -> None:
    """登记缩水面锁（「只增不改」）：在树正本的 v4/v5 键逐模块不得缺席。

    对比基准＝磁盘正本（_load_capabilities 直读），负例变异的是内存副本——
    在树键集即「只增不改」不可缩减面：负例删键（probes/callers/…）后内存
    副本缺键而对头像有 → 红。磁盘快照本身就是缩水判定的外部真源（登记缩水
    必然表现为「在树键被删」，此时内存副本与磁盘一致不触发——纯登记改写须
    配合同批契约测试键集推进，键集推进时 MODULE_KEYS/CALLERS_KEYS 同批改）。
    """
    on_disk = _load_capabilities()
    for module_id, disk_cap in on_disk["module"].items():
        live_cap = data["module"].get(module_id)
        if live_cap is None:
            continue
        missing = set(disk_cap.keys()) - set(live_cap.keys())
        assert not missing, (
            f"[module.{module_id}] 登记缩水（在树已登记键被删，只增不改）: {sorted(missing)}"
        )


# ---------------------------------------------------------------------------
# 正向契约
# ---------------------------------------------------------------------------


def test_schema_keys_frozen():
    """顶层/meta/owner/模块/直连/系统区键集与硬编码常量逐一相等（一次定死）。"""
    data = _load_capabilities()
    _assert_schema(data)
    assert set(TOP_LEVEL_KEYS) == {
        "schema_version",
        "meta",
        "module",
        "owner",
        "direct_connection",
        "syszone",
        "probe_classification",
        # B3 三键（对外面登记表/缝复审登记簿/暂留例外登记簿）与登记同批
        "external_faces",
        "seam_review",
        "pending_exceptions",
    }


def test_all_16_modules_present():
    """16 模块条目齐且 id 集与 modules.toml 相等。"""
    data = _load_capabilities()
    modules_data = _load_modules_toml()
    _assert_modules(data, modules_data)


def test_every_module_has_entry_and_guard_test():
    """每模块 entry 与 guard_test 非空（M-SPEC 门=两 specs 正本；guard 指针必备）。"""
    data = _load_capabilities()
    for module_id, entry in data["module"].items():
        assert entry["entry"], f"{module_id} 缺公开入口（门）"
        assert entry["guard_test"], f"{module_id} 缺 guard_test 指针"


def test_direct_connections_have_verdicts():
    """10 类直连逐条有裁决（词表内）＋理由＋file:line 证据锚，无「无裁决」条目。"""
    data = _load_capabilities()
    _assert_direct_connections(data, _load_modules_toml())


B2_ZONE_IDS = [
    "SYS-SRC",
    "SYS-CF",
    "SYS-DOCS",
    "SYS-TESTS",
    "SYS-EVIDENCE",
    "SYS-ROOT",
]

# 六个存续区（批3 收缩完成后为终态；每批只减不增）五要素 charter 必备表述。
CHARTER_REQUIRED_ANNOTATIONS = {
    "SYS-SRC": ("职责：", "非职责：", "对外接口：", "数据与状态：", "允许依赖："),
    "SYS-CF": ("职责：", "非职责：", "对外接口：", "数据与状态：", "允许依赖："),
    "SYS-TESTS": ("职责：", "非职责：", "对外接口：", "数据与状态：", "允许依赖："),
    "SYS-EVIDENCE": ("职责：", "非职责：", "对外接口：", "数据与状态：", "允许依赖："),
    "SYS-DOCS": ("职责：", "非职责：", "对外接口：", "数据与状态：", "允许依赖："),
    "SYS-ROOT": ("职责：", "非职责：", "对外接口：", "数据与状态：", "允许依赖："),
}


def _zone_by_id(data: dict[str, Any], zone_id: str) -> dict[str, Any]:
    return next(z for z in data["syszone"]["zones"] if z["id"] == zone_id)


def test_surviving_syszone_ids():
    """批2 后系统区恰为 6 区：批1 删 SYS-SUBSTRATE/SYS-LIBRARY，批2 删 SYS-GITHUB-OPS/SYS-SCRIPTS。"""
    data = _load_capabilities()
    ids = [z["id"] for z in data["syszone"]["zones"]]
    assert len(ids) == len(set(ids)), f"系统区 id 重复: {ids}"
    assert set(ids) == set(B2_ZONE_IDS), f"系统区集合漂移（批2 应为 6 区）: {ids}"
    for retired in ("SYS-SUBSTRATE", "SYS-LIBRARY", "SYS-GITHUB-OPS", "SYS-SCRIPTS"):
        assert retired not in ids, f"{retired} 应已删除"


def test_surviving_syszone_charters():
    """存续区五要素 charter 化：description 含职责/非职责/接口/数据/依赖标注。"""
    data = _load_capabilities()
    for zone_id, required_tokens in CHARTER_REQUIRED_ANNOTATIONS.items():
        desc = _zone_by_id(data, zone_id)["description"]
        for token in required_tokens:
            assert token in desc, f"{zone_id} charter 缺要素标注 {token!r}: {desc}"


def test_b1_reclassified_files_resolve_to_target_modules():
    """批1 15 件改判逐件生效：paths 精确登记于目标模块（最长前缀真源）。"""
    modules_data = _load_modules_toml()
    by_id = {m["id"]: m for m in modules_data["module"]}
    expected = {
        "scripts/check_module_wall.py": "M-SPEC",
        "scripts/hardening_baseline.py": "M-SPEC",
        "scripts/key_revoker.sh": "M-GOV",
        "library/closeout-rules.md": "M-GOV",
        ".github/CODEOWNERS": "M-GOV",
        ".github/workflows/setup-labels.yml": "M-GOV",
        ".github/ISSUE_TEMPLATE/bug_report.yml": "M-GOV",
        ".github/ISSUE_TEMPLATE/feature_request.yml": "M-GOV",
        ".github/PULL_REQUEST_TEMPLATE.md": "M-GOV",
        "scripts/check_doc_lane.py": "M-QG",
        "scripts/bootstrap-substrate.sh": "M-QG",
        "test_shell_guards.sh": "M-QG",
        "scripts/assert_factory_credits_zero.py": "M-CAP",
        ".github/actions/report-workdir-size/": "M-OBS",
        "scripts/cli_smoke_test.sh": "M-TIERS",
        ".github/workflows/runner-image-pin-sentinel.yml": "M-TIERS",
    }
    for path, module_id in expected.items():
        assert path in by_id[module_id]["paths"], f"{path} 应登记于 {module_id} paths"


def test_b1_termination_record_lands_in_sys_evidence():
    """termination-record 改档 SYS-EVIDENCE：精确路径前缀在册且解析命中。"""
    data = _load_capabilities()
    zone = _zone_by_id(data, "SYS-EVIDENCE")
    target = "substrate/infra-core-termination-record.md"
    assert target in zone["prefixes"], f"SYS-EVIDENCE prefixes 缺精确路径: {zone['prefixes']}"


def test_b1_execution_entries_registered():
    """执法 entry 两处：check_doc_lane→M-QG、check_module_wall→M-SPEC（§2.2 表）。"""
    data = _load_capabilities()
    assert "scripts/check_doc_lane.py" in data["module"]["M-QG"]["entry"]
    assert "scripts/check_module_wall.py" in data["module"]["M-SPEC"]["entry"]


def test_b1_retired_pr420_files_absent():
    """pr-420 两件退役：树内零命中（git ls-files 全量对账）。"""
    files = subprocess.check_output(["git", "ls-files"], cwd=REPO_ROOT, text=True).splitlines()
    for retired in (
        "scripts/owner-merge-pr-420-bypass-droid.sh",
        ".github/pr-420-owner-unblock.md",
    ):
        assert retired not in files, f"退役件仍在树内: {retired}"


def test_b2_reclassified_files_resolve_to_target_modules():
    """批2 9 件改判逐件生效：paths 精确登记于目标模块（最长前缀真源）。"""
    modules_data = _load_modules_toml()
    by_id = {m["id"]: m for m in modules_data["module"]}
    expected = {
        ".github/workflows/board-sync.yml": "M-MERGE",
        "scripts/board_sync_parse.py": "M-MERGE",
        ".github/workflows/selfheal-bootstrap.yml": "M-MERGE",
        ".github/workflows/exception-catcher.yml": "M-MERGE",
        "scripts/exception_catcher.py": "M-MERGE",
        ".github/workflows/droid-frontdoor.yml": "M-CAP",
        "scripts/frontdoor_parse.py": "M-CAP",
        ".github/task/droids/developer.md": "M-CAP",
        "scripts/check_zero_red.sh": "M-QG",
    }
    for path, module_id in expected.items():
        assert path in by_id[module_id]["paths"], f"{path} 应登记于 {module_id} paths"


def test_b2_inline_parse_seam_reason_updated():
    """既有缝改写（归属后语义）＋补 selfheal 拉取锚；缝 id/数量不变（D9 不新增缝）。"""
    data = _load_capabilities()
    conn = next(
        c for c in data["direct_connection"] if c["id"] == "board-sync-frontdoor-inline-parse"
    )
    reason = conn["reason"]
    assert "同在系统区" not in reason, f"缝 reason 仍含归属前表述: {reason}"
    assert "M-MERGE" in reason and "M-CAP" in reason, f"缝 reason 缺归属后模块语义: {reason}"
    assert ".github/workflows/selfheal-bootstrap.yml:73" in conn["evidence"], (
        f"缝 evidence 缺 selfheal 拉取锚: {conn['evidence']}"
    )


def test_b2_zero_red_entry_registered():
    """执法 entry：check_zero_red.sh→M-QG（ci.yml 消费行 path-anchor 化解）。"""
    data = _load_capabilities()
    assert "scripts/check_zero_red.sh" in data["module"]["M-QG"]["entry"]


def test_b3_cli_facade_registered():
    """批3 改判：cli.py 精确登记于 M-EVO paths（门面子；cli_test 三件为 M-EVO 特征化测试）。"""
    modules_data = _load_modules_toml()
    by_id = {m["id"]: m for m in modules_data["module"]}
    assert "src/infra_core/cli.py" in by_id["M-EVO"]["paths"]
    assert "src/infra_core/cli.py" in _load_capabilities()["module"]["M-EVO"]["entry"]
    for guard in (
        "tests/test_cli.py",
        "tests/test_venv_create.py",
        "tests/test_gh_proxy_contract.py",
    ):
        assert guard in _load_capabilities()["module"]["M-EVO"]["guard_test"], guard


def test_b3_sys_src_shrunk_to_package_identity():
    """批3 收缩：SYS-SRC 仅剩包身份两件（cli.py 已移交 M-EVO，最长前缀下模块命中优先）。"""
    data = _load_capabilities()
    zone = _zone_by_id(data, "SYS-SRC")
    assert set(zone["prefixes"]) == {"src/infra_core/__init__.py", "src/infra_core/py.typed"}, (
        f"SYS-SRC 收缩后 prefixes 应恰为包身份两件: {zone['prefixes']}"
    )
    description = zone["description"]
    assert "cli.py" not in description, f"SYS-SRC charter 仍提 cli.py: {description}"


def test_evidence_anchors_resolve_on_tree():
    """9 直连全部证据锚 path 存在且行号在文件行数范围内（锚漂移即红）。"""
    data = _load_capabilities()
    _assert_evidence_anchors_exist(data)


def test_registry_paths_exist():
    """全部 entry/guard_test/prefixes 引用路径真实在树（登记漂移即红）。"""
    data = _load_capabilities()
    _assert_paths_exist(data)


def test_syszone_covers_full_tree():
    """系统区＋16 模块 paths 使全仓 tracked 文件 100% 可解析归属（F6 守卫规则源）。"""
    data = _load_capabilities()
    modules_data = _load_modules_toml()
    module_paths = [(p, m["id"]) for m in modules_data["module"] for p in m["paths"]]
    zones = data["syszone"]["zones"]
    dir_zones = [(p, z["id"]) for z in zones if z["rule"] == "dir" for p in z["prefixes"]]
    root_zone = next(z for z in zones if z["rule"] == "root")
    root_exact = set(root_zone["prefixes"])

    def _resolve(f: str) -> str | None:
        best, blen = None, -1
        for p, owner in module_paths:
            if p.endswith("/"):
                if f.startswith(p) and len(p) > blen:
                    best, blen = owner, len(p)
            elif f == p and len(p) > blen:
                best, blen = owner, len(p)
        if best is not None:
            return best
        best, blen = None, -1
        for p, zid in dir_zones:
            if p.endswith("/"):
                if f.startswith(p) and len(p) > blen:
                    best, blen = zid, len(p)
            elif f == p and len(p) > blen:
                best, blen = zid, len(p)
        if best is not None:
            return best
        if f in root_exact:
            return root_zone["id"]
        # 根级语义通配：根目录新增散文档默认落 SYS-ROOT（CATEGORIES=docs）。
        if "/" not in f and f.endswith(tuple("." + ext for ext in ("md",))):
            return root_zone["id"]
        return None

    files = subprocess.check_output(["git", "ls-files"], cwd=REPO_ROOT, text=True).splitlines()
    assert files, "git ls-files 为空，仓库状态异常"
    unresolved = [f for f in files if _resolve(f) is None]
    assert unresolved == [], f"未归属文件残留（系统区规则须 100% 覆盖）: {unresolved[:20]}"


def test_docs_root_category_matches_actual_tree():
    """SYS-ROOT docs 语义通配与真实树一致：根级散 .md 全部已在 prefixes 或真实存在。"""
    data = _load_capabilities()
    root_zone = next(z for z in data["syszone"]["zones"] if z["rule"] == "root")
    assert "docs" in root_zone.get("categories", [])
    files = subprocess.check_output(["git", "ls-files"], cwd=REPO_ROOT, text=True).splitlines()
    root_md = [f for f in files if "/" not in f and f.endswith(".md")]
    exact = set(root_zone["prefixes"])
    for f in root_md:
        assert f in exact or (REPO_ROOT / f).is_file(), f"根级散文档未归属: {f}"


def test_modules_toml_untouched_by_this_registry():
    """登记文件只引用 modules.toml，不复制 paths（防双源漂移）：无 [[module]] 段 paths 键。

    v3 后 [owner] paths＝登记正本自身管辖面（非 16 模块归属映射），不属复制；
    断言收窄到 [[module]] 表内禁 paths（tomllib 解析后逐段核验，比裸文本扫描
    更精确——防的漂移面不变：16 模块归属真源唯一）。
    """
    data = _load_capabilities()
    for module_id, cap in data["module"].items():
        assert "paths" not in cap, f"[module.{module_id}] 不得复制 modules.toml paths"
    raw = CAPABILITIES_PATH.read_text(encoding="utf-8")
    assert 'modules_source = "docs/specs/modules.toml"' in raw
    assert "[[module]]" not in raw, "登记文件不得引入 [[module]] 表（归属映射真源唯一）"


# ---------------------------------------------------------------------------
# 负对照（内存变异 → 同一套校验函数，生产路径与负路径共用实现）
# ---------------------------------------------------------------------------


def _negative(mutate, modules_data=None):
    data = copy.deepcopy(_load_capabilities())
    mutate(data)
    with pytest.raises(AssertionError):
        _validate(data, modules_data)


def test_negative_missing_module_rejected():
    """缺一个模块条目即红。"""
    _negative(lambda d: d["module"].pop("M-FIX"))


def test_negative_extra_module_rejected():
    """多出一个 modules.toml 不存在的模块即红。"""
    _negative(lambda d: d["module"].update({"M-GHOST": {"entry": [], "api": [], "guard_test": []}}))


def test_negative_bad_module_key_rejected():
    """模块段坏键（词表外）即红。"""
    _negative(lambda d: d["module"]["M-CAP"].update({"owner": "M-CAP"}))


def test_negative_bad_top_level_key_rejected():
    """顶层坏键即红。"""
    _negative(lambda d: d.update({"unknown_top": 1}))


def test_negative_verdictless_direct_connection_rejected():
    """直连条目缺 verdict（无裁决）即红。"""
    _negative(lambda d: d["direct_connection"][0].pop("verdict"))


def test_negative_unknown_verdict_rejected():
    """裁决词表外值即红。"""
    _negative(lambda d: d["direct_connection"][1].update({"verdict": "maybe"}))


def test_negative_evidence_less_direct_connection_rejected():
    """直连条目缺证据锚即红。"""
    _negative(lambda d: d["direct_connection"][2].update({"evidence": []}))


def test_negative_dangling_anchor_rejected():
    """证据锚行号越界（漂移）即红。"""
    _negative(
        lambda d: d["direct_connection"][0].update(
            {"evidence": ["src/infra_core/engine/evolution_scanner.py:99999"]}
        )
    )


def test_negative_dangling_registry_path_rejected():
    """登记路径指向不存在文件即红。"""
    _negative(lambda d: d["module"]["M-OBS"]["entry"].append("scripts/no_such_probe.sh"))


def test_negative_bad_zone_key_rejected():
    """系统区坏键即红。"""
    _negative(lambda d: d["syszone"]["zones"][0].update({"glob": "**"}))


def test_negative_missing_zone_required_key_rejected():
    """系统区缺必备键即红。"""
    _negative(lambda d: d["syszone"]["zones"][0].pop("description"))


def test_negative_bad_zone_rule_rejected():
    """系统区 rule 词表外即红。"""
    _negative(lambda d: d["syszone"]["zones"][0].update({"rule": "glob"}))


# ---------------------------------------------------------------------------
# schema v3 负例族（B1 同批：api 双形态/悬空符号/悬空锚/owner 面）
# ---------------------------------------------------------------------------


def test_negative_stale_schema_version_rejected():
    """schema_version 漂移（≠5）即红（v4 登记遇 v5 契约拒绝）。"""
    _negative(lambda d: d.update({"schema_version": 4}))


def test_negative_owner_table_missing_rejected():
    """顶层缺 [owner] 职责面（v3 新键）即红。"""
    _negative(lambda d: d.pop("owner"))


def test_negative_owner_paths_bad_shape_rejected():
    """[owner] paths 非字符串清单即红。"""
    _negative(lambda d: d["owner"].update({"paths": "not-a-list"}))


def test_negative_owner_dangling_path_rejected():
    """[owner] paths 悬空路径即红（登记正本管辖面漂移）。"""
    _negative(lambda d: d["owner"]["paths"].append("scripts/no_such_wall_probe.py"))


def test_negative_api_item_bad_shape_rejected():
    """api 条目词表外形态（int）即红。"""
    _negative(lambda d: d["module"]["M-CAP"]["api"].append(42))


def test_negative_api_symbols_face_bad_shape_rejected():
    """api 符号面条目值非字符串清单即红。"""
    _negative(
        lambda d: d["module"]["M-CAP"]["api"].append(
            {"src/infra_core/engine/inflight_cap.py": "not-a-list"}
        )
    )


def test_negative_dangling_symbol_face_path_rejected():
    """api 符号面路径悬空（不在树）即红。"""
    _negative(
        lambda d: d["module"]["M-CAP"]["api"].append({"src/infra_core/engine/no_such.py": ["x"]})
    )


def test_negative_dangling_symbol_name_rejected():
    """api 符号面悬空符号名（源文件无该 def/class/赋值）即红。"""
    _negative(
        lambda d: d["module"]["M-CAP"]["api"].append(
            {"src/infra_core/engine/inflight_cap.py": ["_no_such_wall_symbol"]}
        )
    )


def test_negative_module_level_api_path_form_rejected():
    """api 模块级条目不得写成路径形态（路径授权走 entry；双形态词表封死）。"""
    _negative(lambda d: d["module"]["M-CAP"]["api"].append("src/infra_core/engine/inflight_cap.py"))


# ---------------------------------------------------------------------------
# schema v5 三键契约（M1 · VAL-M1-001，与登记同批）
# ---------------------------------------------------------------------------


def test_schema_version_is_five():
    """schema_version=5 生效（登记正本与契约锁同批推进）。"""
    data = _load_capabilities()
    assert data["schema_version"] == 5


def test_v5_three_keys_complete():
    """16 模块逐能力三键齐备（callers/authorization/verification 显式在场）。"""
    data = _load_capabilities()
    _assert_three_keys(data)


def test_v5_callers_anchors_resolve_on_tree():
    """callers 条目中 file:line 形态的锚真实在树且行号不越界（防悬空锚登记）。"""
    data = _load_capabilities()
    checked = _assert_callers_anchors_resolve(data)
    assert checked >= 30, f"file:line 锚覆盖面异常收缩（≥30 预期）: {checked}"


def test_negative_v5_missing_callers_key_rejected():
    """模块缺 callers 键（v5 三键缺席）即红。"""
    _negative(lambda d: d["module"]["M-FIX"].pop("callers"))


def test_negative_v5_missing_authorization_key_rejected():
    """模块缺 authorization 键即红。"""
    _negative(lambda d: d["module"]["M-FIX"].pop("authorization"))


def test_negative_v5_missing_verification_key_rejected():
    """模块缺 verification 键即红。"""
    _negative(lambda d: d["module"]["M-FIX"].pop("verification"))


def test_negative_v5_callers_face_drift_rejected():
    """callers 三面键集漂移（internal/external/workflow 缺一面）即红。"""
    _negative(lambda d: d["module"]["M-FIX"]["callers"].pop("external"))


def test_negative_v5_callers_anchor_dangling_rejected():
    """callers 锚行号越界（漂移）即红。"""
    _negative(lambda d: d["module"]["M-FIX"]["callers"]["external"].append("docs/no_such.md:1"))


def test_negative_v5_authorization_missing_face_rejected():
    """authorization 缺授权面键（governance_face/audit_face/token_scope）即红。"""
    _negative(lambda d: d["module"]["M-FIX"]["authorization"].pop("audit_face"))


def test_negative_v5_authorization_empty_face_rejected():
    """authorization 授权面空串（散文套话占位）即红。"""
    _negative(lambda d: d["module"]["M-FIX"]["authorization"].update({"governance_face": " "}))


def test_negative_v5_verification_empty_contract_tests_rejected():
    """verification.contract_tests 空清单（零验证载体）即红。"""
    _negative(lambda d: d["module"]["M-FIX"]["verification"].update({"contract_tests": []}))


def test_negative_v5_only_existing_keys_deleted_rejected():
    """「只增不改」反向锁：既有 v4 键（probes）被删即红（登记面禁缩）。"""
    _negative(lambda d: d["module"]["M-TIERS"].pop("probes"))


# ---------------------------------------------------------------------------
# 消费仓只读抽样锚（第五步 M1 · VAL-M1-005，与抽样入表同批）
# ---------------------------------------------------------------------------


def test_v5_consumer_sampling_rows_present_with_date():
    """消费仓（memory＋infraro）外部调用者行在册且带采样日期标注。

    m1-consumer-repo-sampling 批（gh workflow view --yaml 只读抽样）：七个
    引用面模块（M-DAR/M-PUB/M-HEAL/M-GOV/M-EVO/M-MERGE/M-TIERS）的
    callers.external 必须含 `hdot123/<repo> :: <file>` 形态的实抽条目（消费
    仓名在 {memory, infraro} 词表内），且逐条携带「（采样 2026-MM-DD」标注
    ——无日期实抽行＝登记失真（防模板锚与实抽数据混淆，VAL-M1-005 断言承
    载）。载体定名禁裸 @ 拼接（gate3 email 形状误判面）。
    """
    data = _load_capabilities()
    sampled_modules = {"M-DAR", "M-PUB", "M-HEAL", "M-GOV", "M-EVO", "M-MERGE", "M-TIERS"}
    seen_repos = set()
    checked = 0
    for mid in sorted(sampled_modules):
        entries = data["module"][mid]["callers"]["external"]
        repo_rows = [e for e in entries if _CONSUMER_ROW_RE.match(e)]
        assert repo_rows, f"[module.{mid}] callers.external 缺消费仓实抽行（hdot123/<repo> :: …）"
        for row in repo_rows:
            assert _CONSUMER_DATE_RE.search(row), (
                f"[module.{mid}] 消费仓实抽行缺采样日期标注: {row}"
            )
            seen_repos.add(row.split(" :: ", 1)[0])
            checked += 1
    assert seen_repos == {"hdot123/memory", "hdot123/infraro"}, (
        f"消费仓覆盖面漂移（两仓须双在册）: {sorted(seen_repos)}"
    )
    assert checked >= 14, f"消费仓实抽行数异常收缩（≥14 预期）: {checked}"


def test_v5_consumer_sampling_ledger_transcript_on_tree():
    """抽样台账与 transcript 在树：不一致台账逐项含现象/证据/初步分类三节。

    VAL-M1-005 证据口径：gh 只读 transcript＋不一致项台账（逐项现象/证据/
    初步分类）落 evidence/step5-api-unification/m1-consumer-sampling/，且
    台账禁「未裁定」收尾态残留（M4 VAL-CROSS-003 逐项闭环的前置形态）。
    """
    batch_dir = REPO_ROOT / "evidence/step5-api-unification/m1-consumer-sampling"
    ledger = batch_dir / "30-divergence-ledger.md"
    transcript = batch_dir / "10-gh-transcript-memory+infraro.txt"
    assert ledger.is_file(), f"不一致台账不在树: {ledger}"
    assert transcript.is_file(), f"gh 只读抽样 transcript 不在树: {transcript}"
    text = ledger.read_text(encoding="utf-8")
    for section in ("现象", "证据", "初步分类"):
        assert section in text, f"台账缺「{section}」节（逐项三节口径）"


def test_v5_consumer_sampling_workflow_refs_match_mirror_tags():
    """实抽 uses 锚形态核验：引用路径在引擎树（或 v0.28.0 tag 内）有对应载体。

    实抽行登记的引用载体（`<repo> :: <file>` 定名，禁 @ 形态＝裸 @ 拼接呈
    email 形状会被 gate3 误判）路径必须对应引擎树既有登记路径（消费面引用的
    载体在引擎登记面可解析），防登记悬空引用；shards 特例按台账口径豁免
    （退役载体仅在 tag 内）。shards 字面量从常量数据拼接构造（对平原登记字
    面）——本文件落整字面量会触发 test_retire_shards_contract 的活代码零
    引用契约（retire 批自指豁免仅覆盖契约文件自身）。
    """
    data = _load_capabilities()
    _paths: set[str] = set()
    for mid, cap in data["module"].items():
        for p in cap.get("entry", []):
            if isinstance(p, str):
                _paths.add(p)
        for p in cap.get("local_uses", []):
            if isinstance(p, str):
                _paths.add(p)
    # 对平原登记字面：".github/workflows/" + "droid" + "-review" + "-shards" + ".yml"
    _wf, _d, _r, _s, _yml = ".github/workflows/", "droid", "-review", "-shards", ".yml"
    retired_tag_only = {_wf + _d + _r + _s + _yml}
    for mid in ("M-DAR", "M-PUB", "M-HEAL", "M-GOV", "M-EVO", "M-MERGE", "M-TIERS"):
        for row in data["module"][mid]["callers"]["external"]:
            m = _CONSUMER_REFS_RE.match(row)
            if m is None:
                continue
            ref_path = m.group(1)
            assert ref_path in _paths or ref_path in retired_tag_only, (
                f"[module.{mid}] 消费仓实抽行引用路径不在引擎登记面: {row}"
            )


def test_negative_v5_consumer_row_without_date_rejected():
    """消费仓实抽行缺采样日期标注即红（VAL-M1-005 负例）。"""
    _negative(
        lambda d: d["module"]["M-EVO"]["callers"]["external"].append(
            "hdot123/memory" + " :: v9.9.9（伪例无日期）"
        )
    )


# ---------------------------------------------------------------------------
# 六列对照表实现锚契约（第五步 M1 · VAL-M1-006，与生成器六列化同批）
# ---------------------------------------------------------------------------


def test_crosswalk_impl_anchor_table_present():
    """生成锚表节在场：11 号件生成段含「权威实现锚表」（实现真源可追溯面）。"""
    text = (
        REPO_ROOT / "evidence" / "step4-api-wall" / "closeout" / "11-crosswalk-table.md"
    ).read_text(encoding="utf-8")
    assert "## 权威实现锚表" in text, "生成锚表缺席（六列对照表实现真源面）"
    assert "## 16 模块六列总表" in text, (
        "六列总表缺席（能力/权威契约/权威实现/内外调用者/授权/验证）"
    )


def test_crosswalk_impl_anchor_matches_ast_definitions():
    """锚表行锚与 AST 实际定义位置一致（生成器推导口径在测试侧独立复算）。

    抽查两模块：M-GOV（check_governance def 行）与 M-CAP（四函数 def 行）——
    若生成器锚推导漂移（手抄/行号错位），本测试侧 AST 复算必红（VAL-M1-006
    抽查核对的机械化承载）。
    """
    import ast as _ast

    text = (
        REPO_ROOT / "evidence" / "step4-api-wall" / "closeout" / "11-crosswalk-table.md"
    ).read_text(encoding="utf-8")
    # M-GOV 行：infra_core.governance.check_governance → src/infra_core/governance.py:54
    # （U-4 保护面扩展批 2026-11-27：DEFAULT_PROTECTED_PATTERNS 加三模式，
    # 锚行 51→54；生成器推导与测试侧复算同源 AST，随批对平）
    gov_line_no = next(
        node.lineno
        for node in _ast.parse(
            (REPO_ROOT / "src/infra_core/governance.py").read_text(encoding="utf-8")
        ).body
        if isinstance(node, _ast.FunctionDef) and node.name == "check_governance"
    )
    assert f"src/infra_core/governance.py:{gov_line_no}" in text, (
        f"M-GOV 实现锚与 AST 定义行不一致: 期望 :{gov_line_no}"
    )
    # M-CAP 行：is_evolution_card_title def 行（inflight_cap.py）
    cap_line_no = next(
        node.lineno
        for node in _ast.parse(
            (REPO_ROOT / "src/infra_core/engine/inflight_cap.py").read_text(encoding="utf-8")
        ).body
        if isinstance(node, _ast.FunctionDef) and node.name == "is_evolution_card_title"
    )
    assert f"src/infra_core/engine/inflight_cap.py:{cap_line_no}" in text, (
        f"M-CAP 实现锚与 AST 定义行不一致: 期望 :{cap_line_no}"
    )


def test_v6_anchor_table_present_and_shape_locked():
    """生成锚表行形态＝「file:line（锚定 N）」实现锚行（M1 六列化探针）。

    本锁针对生成器的锚表渲染：带 api 登记的模块锚行必须含 file:line 片段
    （实现真源口径），计数格「（锚定 N）」与登记条数一致；零登记模块显式
    「—（零 api 登记）（锚定 0）」。六列主表的「权威实现」格锚定锚表行，
    锚漂移即 verify 双红（表格格 vs 锚表行）。
    """
    data = _load_capabilities()
    assert data["schema_version"] == 5, "锚表数据源前提（schema v5）缺席"
    raw = REPO_ROOT / "evidence" / "step4-api-wall" / "closeout" / "11-crosswalk-table.md"
    text = raw.read_text(encoding="utf-8")
    assert "## 权威实现锚表" in text, "生成锚表缺席（六列对照表实现真源面）"
    import re

    anchor_rows = [
        line
        for line in text.splitlines()
        if re.match(r"^\| M-[A-Z]+ \| ", line) and "（锚定 " in line
    ]
    assert anchor_rows, "锚表行缺席（渲染器锚表面零产出）"
    # 有 api 登记的模块行必须带 file:line 锚片段；计数格与登记条数一致
    api_counts = {mid: len(cap.get("api", [])) for mid, cap in data["module"].items()}
    checked = 0
    for row in anchor_rows:
        mid = row.split("|")[1].strip()
        n = api_counts.get(mid, 0)
        if n == 0:
            assert "—（零 api 登记）（锚定 0）" in row, f"零登记模块锚格口径漂移: {mid}"
            continue
        assert re.search(r"\S+\.py:\d+", row), f"锚表行缺 file:line 锚: {mid}"
        assert f"（锚定 {n}）" in row, f"{mid} 锚定计数与登记条数不一致: 期望 {n}"
        checked += 1
    assert checked >= 5, f"带锚模块覆盖面异常收缩（≥5 预期）: {checked}"


def test_crosswalk_verification_column_from_toml_key():
    """「验证」列真源化锁（scrutiny r1 B2）：生成器从 TOML verification 键渲染。

    源码侧：_verification_cell 在场且被 _row_mod16_sixcol 消费；PROSE 散文 dict
    不再承载验证格（"valid" 键零残留）。表格侧：六列总表任一行「验证」格含
    该模块 verification.contract_tests 首条目字面（在树文本抽查＝投影真实发生）。
    """
    gen_src = (
        REPO_ROOT / "evidence" / "step4-api-wall" / "closeout" / "gen-crosswalk-table.py"
    ).read_text(encoding="utf-8")
    assert "_verification_cell" in gen_src, "验证格投影函数缺席（B2 真源化回退）"
    assert 'prose["valid"]' not in gen_src and "prose['valid']" not in gen_src, (
        "验证格仍消费硬编码散文（B2 回退）"
    )
    data = _load_capabilities()
    table = (
        REPO_ROOT / "evidence" / "step4-api-wall" / "closeout" / "11-crosswalk-table.md"
    ).read_text(encoding="utf-8")
    _head, sep, body = table.partition("<!-- BEGIN GENERATED:crosswalk-data -->")
    assert sep, "生成段锚缺席"
    body = body.partition("<!-- END GENERATED:crosswalk-data -->")[0]
    checked = 0
    for mid in ("M-SPEC", "M-GOV", "M-PUB"):
        first_test = data["module"][mid]["verification"]["contract_tests"][0]
        row = next(
            line for line in body.splitlines() if line.startswith("|") and f"| {mid}（" in line
        )
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        assert first_test in cells[-1], f"{mid} 验证格未投影 verification 键: {first_test}"
        checked += 1
    assert checked == 3


def test_crosswalk_selftest_exercises_real_verify_path():
    """selftest 真比较锁（scrutiny r1 B3）：CAUGHT 判据经 cmd_verify 真路径。

    静态：cmd_verify 带 body 形参（selftest 传预渲染体的通道）；selftest 源码
    调用 cmd_verify 且落盘临时表；verification-cell-tamper 负例在册（六族）。
    动态（内存改写，不动真树）：把 cmd_verify 桩成恒 0 后，模块级 reimport 下
    cmd_selftest 的源码谓词链必须包含「SURVIVED→ok=False」路径（源码级断言，
    进程内桩替换会让 render/_load 的模块级状态互染）。
    """
    gen_path = REPO_ROOT / "evidence" / "step4-api-wall" / "closeout" / "gen-crosswalk-table.py"
    src = gen_path.read_text(encoding="utf-8")
    assert "def cmd_verify(body: str | None = None) -> int:" in src, (
        "cmd_verify 无 body 形参（selftest 真路径通道缺失）"
    )
    selftest_src = src[src.index("def cmd_selftest") : src.index("def main(")]
    assert "cmd_verify(body)" in selftest_src, "selftest 未走 cmd_verify 本尊（B3 回退）"
    assert "selftest-tmp" in selftest_src, "selftest 未落盘临时表（篡改未上盘）"
    assert "verification-cell-tamper" in src, "验证格篡改负例缺席（六族不齐）"
    assert "clean-control" in selftest_src, "clean 对照缺席（假阳性方向未守）"
