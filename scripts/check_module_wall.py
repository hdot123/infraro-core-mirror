#!/usr/bin/env python3
"""Module wall guard (phase-1 hardening · VAL-WALL-001..004 / VAL-CROSS-001..002).

One wall, 16 doors: every changed file must resolve to an owner — one of the 16
modules via docs/specs/modules.toml longest-prefix paths, or a system zone via
the [syszone] rules in docs/specs/module-capabilities.toml. Unresolved new files
are red. Cross-module references (python imports, shell/workflow path anchors)
must stay on the target module's registered public entry/API face or an
adjudicated [[direct_connection]] whitelist seam. Renames that move a file
across an ownership boundary are red.

The registry files are the single rule source; this script hardcodes no paths,
module ids or seam ids. Malformed rules or ambiguous input fail loud with
exit 2 (usage/environment error), never silently green.

Modes (mutually exclusive):
    --full-repo               scan every tracked file: ownership resolution for
                              all files + reference scan on source-like files.
    --changes FILE            changeset mode; FILE holds git name-status lines
                              (git diff --name-status / git status --porcelain
                              shapes; "-" reads stdin). New files must resolve
                              to a registered owner; renames may not cross an
                              ownership boundary; reference scan runs on added
                              and modified source-like files.
    --references LIST         reference scan restricted to a comma-separated
                              path list (or "@FILE" with one path per line).
    --impact TARGET           registered-consumer impact list (JSON) for a
                              module id or registered path, derived from the
                              registration faces (api/entry/events/artifacts/
                              state_reads; VAL-SYM-005 four faces).

    --probe-root DIR          operate on this tree instead of the real repo
                              (probe trees live in tmp; never pollute the real
                              tree). Defaults to the enclosing repo root.
    --json                    machine-readable summary on stdout.

Exit codes: 0 clean · 1 violations found · 2 usage/environment error.

Performance contract: full-repo scan of the 785-file baseline completes well
under 30s on the 8C/16G reference machine (measured: ~0.5s).
"""

from __future__ import annotations

import argparse
import ast
import json
import posixpath
import re
import subprocess
import sys
import tomllib
import warnings
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

# B3 单源化：模块面归属解析共用实现（stdlib-only；规则漂移单点修）。
# sys.path 补丁式导入规避包化（守卫与解析器同为裸脚本形态；scripts/ 内平铺
# import 与 hardening_baseline 的 importlib 直载测试形态兼容）。
sys.path.insert(0, str(Path(__file__).resolve().parent))
from module_resolution import build_table as _shared_build_table  # noqa: E402
from module_resolution import resolve as _shared_resolve  # noqa: E402

MODULES_TOML = Path("docs/specs/modules.toml")
CAPABILITIES_TOML = Path("docs/specs/module-capabilities.toml")

# 登记正本的门面 owner（modules.toml [meta] owner）；不硬编码进逻辑，仅用于
# 启动自检一致性断言（meta owner ∉ 16 模块 id 时仍可用，仅声明面告警省略）。
REGISTRY_GUARD_OWNER = "M-SPEC"

SCAN_EXTENSIONS = frozenset({".py", ".sh", ".yml", ".yaml"})

# 引用扫描按登记面的消费语义定执法范围：系统区里登记语义为「执行/入口/门面」
# 的 zone 也执法引用扫描（消费直连可落在任何执行面，不止 16 模块管辖文件）；
# 登记语义为「锁载体/档案/散文/收档规矩」的 zone 豁免引用扫描，只执法归属
# 解析。游标不在词表内 → 环境错误，防登记缩面后守卫静默缩覆盖。
REFERENCE_SCAN_EXEMPT_ZONES: frozenset[str] = frozenset(
    {
        "SYS-TESTS",  # 登记语义：锁载体不逐件归属 16 模块
        "SYS-EVIDENCE",  # 登记语义：append-only 取证档案面
        "SYS-DOCS",  # 登记语义：散文面；含 onboarding 薄 caller 模板（指路非直连）
    }
)

SURFACE_MODULE = "module"
SURFACE_SYSZONE = "syszone"
SURFACE_UNRESOLVED = "unresolved"

RULE_UNREGISTERED = "unregistered-new-file"
RULE_BOUNDARY = "boundary-crossing-rename"
RULE_DIRECT_IMPORT = "non-whitelisted-direct-import"
RULE_PATH_ANCHOR = "path-anchor-violation"
# 协作契约面新判词（schema v4 · B2，只增不改：既有四判词语义零变更）
RULE_EVENT = "unregistered-event-consumption"
RULE_ARTIFACT = "unregistered-artifact-pattern"
RULE_STATE = "unregistered-state-read"
RULE_LOCAL_USES = "unregistered-local-uses"
# 混合变更守卫（B3 · VAL-GUARD-001，只增不改）：变更集同时触及登记/守卫面与
# 功能面而未带显式声明标记 → 红；与 check_fix_has_test 同模式（声明留痕＝
# 变更集文件内注释行，机器判定不看标题/标签）。
RULE_MIXED = "mixed-registry-change"
# workflow 内联 -c 载荷符号级登记判词（step5-M3 · VAL-M3-001，只增不改）：
# workflow run 块内 python -c 引号体的 import 符号子句必须落在目标模块
# 符号级登记面（api 键 [path] 形态）；模块级条目/entry 面/接缝不放行。
RULE_INLINE_PAYLOAD_SYMBOL = "unregistered-inline-payload-symbol"
# python -c 引号体 import 判词（step5-M3 · VAL-M3-002，只增不改）：任意面文件
# （.py/.sh/.yml/.yaml）内 python -c 引号体载荷的 import 走收紧放行链——载荷
# 符号子句逐符号对目标模块符号级登记面执法（模块级 api 条目/entry/缝不放行
# 载荷符号）；裸 import 整面形态维持既有整面判定（现语义零削弱）。
# 与 inline 判词并存（rebase 对平批）：两腿共享同一引号体捕获面，同一未登记
# 符号子句会被两判词各自执法（双红点名）；判词单源化属后续对平批。
RULE_QUOTED_PAYLOAD = "unregistered-quoted-payload-import"

# 登记/守卫面词表（B3 混合变更守卫分面用）：改这些面＝改墙本身，须显式声明。
REGISTRY_FACE_FILES: frozenset[str] = frozenset(
    {
        "docs/specs/modules.toml",
        "docs/specs/module-capabilities.toml",
        "scripts/check_module_wall.py",
        "scripts/check_fix_has_test.py",
        ".github/workflows/ci.yml",
        "scripts/module_resolution.py",
        "scripts/hardening_baseline.py",
    }
)
# ci.yml 的 guards 段行锚：ci.yml 文件级命中登记面词表，段落级细化由混合判定
# 对 ci.yml 单独豁免（纯 ci.yml 编辑若只动 guards 段仍属登记面语义，不细拆——
# 文件级判定的过收敛方向是「要求声明」，fail-closed，无假绿面）。
# 声明标记行（变更集文件内注释；逐行扫描，行首空白容忍）。
REGISTRY_CHANGE_DECLARATION = "wall-registry-change: true"

# 根级语义通配类别（与能力登记 SYS-ROOT categories 同词表；守卫未知类别即
# 环境错误，防登记扩类后守卫静默缩覆盖）。
ROOT_CATEGORY_SUFFIXES: dict[str, tuple[str, ...]] = {"docs": (".md",)}

_STATUS_RE = re.compile(r"^([AMDRCTU])([0-9]*)$")
_UNMERGED_STATUSES = frozenset({"AA", "AD", "AU", "DA", "DD", "DU", "UA", "UD", "UU"})


class EnvironmentError_(Exception):
    """Rule-source or input problems that must fail loud (exit 2)."""


# ---------------------------------------------------------------------------
# Rules (loaded from the two registry files; no hardcoded faces)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Owner:
    surface: str
    id: str


# api 条目双形态（schema v3）：str＝模块级整面（import 即合法，v2 语义零削弱）；
# list[str]＝符号级（仅登记符号可 from-import；import X／import X as y／
# from X import * 不被符号级条目放行——整面授权必须走模块级条目）。
API_KIND_MODULE = "module"
API_KIND_SYMBOLS = "symbols"


@dataclass(frozen=True)
class Seam:
    id: str
    from_module: str
    to_module: str


@dataclass(frozen=True)
class Rules:
    module_paths: tuple[tuple[str, str], ...]
    dir_zone_prefixes: tuple[tuple[str, str], ...]
    root_exact: frozenset[str]
    root_categories: frozenset[str]
    root_zone_id: str
    entries: dict[str, frozenset[str]]
    # api 双形态条目：str＝模块级路径；dict[path]=tuple(symbols)＝符号级登记
    # （dict 不可哈希，按序存 tuple；api_kinds/api_symbols_for 消费）
    apis: dict[str, tuple[Any, ...]]
    seams: tuple[Seam, ...]
    module_ids: frozenset[str]
    # 协作契约面（schema v4 · B2）：事件消费名单（producers=workflow_run 上游
    # workflow name；dispatch=repository_dispatch 事件名）＋通配例外（五要素
    # 登记后词表全收）＋制品 pattern（glob，upload/download 双 op 共表）＋
    # 跨模块状态树读＋本地 uses 消费面。缺登记=空集=执法（fail-closed 语义，
    # 与 100% 归属登记同构：登记面是白名单，登记缺席即红）。
    events: dict[str, frozenset[str]]
    event_wildcards: frozenset[str]
    artifacts: dict[str, tuple[str, ...]]
    state_reads: dict[str, frozenset[str]]
    local_uses: dict[str, frozenset[str]]

    # 派生常量（frozen 主体的进程内恒定投影；resolve 热路径免逐调用重建——
    # 构造后不可变，测试替身经同款 kwarg 构造时自动获得）：
    # _resolved_paths＝module_paths 平铺直传共享解析器的恒定载体（调用面逐次
    # list() 拷贝消除）；_root_suffixes＝root_categories→ROOT_CATEGORY_SUFFIXES
    # 的展开词表；_anchor_owners＝固定精确前缀的归属缓存（逐实例）。
    _resolved_paths: tuple[tuple[str, str], ...] = ()
    _root_suffixes: tuple[str, ...] = ()
    _anchor_owners: dict[str, Owner] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_resolved_paths", tuple(self.module_paths))
        object.__setattr__(
            self,
            "_root_suffixes",
            tuple(s for cat in self.root_categories for s in ROOT_CATEGORY_SUFFIXES[cat]),
        )
        # 前缀→归属映射缓存（path-anchor 执法腿）：resolve 结果对固定登记前缀
        # 恒定，逐消费行重复解析收敛为每实例每前缀一次。
        object.__setattr__(self, "_anchor_owners", {})

    def resolve(self, rel: str) -> Owner:
        # 模块面单源委托（B3）：共享解析器判定（先登记者胜）；与旧内联最长
        # 前缀循环逐件等价（真树无平手，契约测试锁平手口径）。
        # module_paths 本身即 (prefix, mid) 声明序平铺——与共享表同构，直传。
        shared = _shared_resolve(rel, list(self._resolved_paths))
        if shared is not None:
            return Owner(SURFACE_MODULE, shared)
        for prefix, zid in self.dir_zone_prefixes:
            if _path_matches(rel, prefix):
                return Owner(SURFACE_SYSZONE, zid)
        if rel in self.root_exact:
            return Owner(SURFACE_SYSZONE, self.root_zone_id)
        if "/" not in rel and self._root_suffixes and rel.endswith(self._root_suffixes):
            return Owner(SURFACE_SYSZONE, self.root_zone_id)
        return Owner(SURFACE_UNRESOLVED, "")

    def seam_allows(self, from_owner: str, to_owner: str) -> bool:
        return any(s.from_module == from_owner and s.to_module == to_owner for s in self.seams)

    def entry_covers(self, owner_id: str, target: str) -> bool:
        for entry in self.entries.get(owner_id, frozenset()):
            if entry.endswith("/"):
                if target.startswith(entry):
                    return True
            elif target == entry:
                return True
        return False

    def api_kinds(self, target_owner: str, module_name: str, target_path: str) -> frozenset[str]:
        """目标 import 的 api 授权形态集（module=整面 / symbols=仅登记符号）。

        模块级条目双匹配口径（v2 语义零削弱）：点分条目按 import 名（name ==
        item 或 name.startswith(item + ".")）；路径形条目按仓库路径。
        """
        kinds: set[str] = set()
        for item in self.apis.get(target_owner, ()):
            if isinstance(item, str):
                if "/" in item:
                    if target_path == item or target_path.startswith(item):
                        kinds.add(API_KIND_MODULE)
                elif module_name == item or module_name.startswith(f"{item}."):
                    kinds.add(API_KIND_MODULE)
            else:
                if target_path in item:
                    kinds.add(API_KIND_SYMBOLS)
        return frozenset(kinds)

    def api_symbols_for(self, target_owner: str, target_path: str) -> frozenset[str]:
        """符号级条目在目标路径上的登记符号集（无登记即空集）。"""
        for item in self.apis.get(target_owner, frozenset()):
            if not isinstance(item, str) and target_path in item:
                return frozenset(item[target_path])
        return frozenset()


def _path_matches(rel: str, prefix: str) -> bool:
    if prefix.endswith("/"):
        return rel.startswith(prefix)
    return rel == prefix


def _validate_exempt_zones(exempt_zones: frozenset[str] | set[str], zone_ids: set[str]) -> set[str]:
    """引用扫描豁免词表 ↔ syszone 在册集反向校验（B3 · VAL-SEAM-001）。

    返回死条目集（调用方断言面共用）；非空即环境错误（真源加载路径 fail-loud，
    死区词表＝守卫对已退役区静默缩覆盖的通道，与 100% 归属登记同构的红线）。
    """
    dead = {z for z in exempt_zones if z not in zone_ids}
    if dead:
        raise EnvironmentError_(
            f"rule source out of guard vocabulary: REFERENCE_SCAN_EXEMPT_ZONES dead "
            f"entries {sorted(dead)} not in syszone registry — remove the stale entries "
            "(deleted zones never inherit their exemptions)"
        )
    return dead


def _load_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError as exc:
        raise EnvironmentError_(f"rule source missing: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise EnvironmentError_(f"rule source malformed: {path}: {exc}") from exc


# 登记正本进程内 memo（重复解析收敛）：键含 stat 指纹（mtime_ns＋size）——
# 单进程内同一文件版本只真正解析一次；文件被改写（负例变异测试逐次重写
# 场景）后键变化即重新解析，读盘语义与逐次解析逐字一致。共享载体只读访问。
_TOML_MEMO: dict[tuple[Path, int | None, int | None], dict[str, Any]] = {}


def _load_toml_cached(path: Path) -> dict[str, Any]:
    key: tuple[Path, int | None, int | None]
    try:
        st = path.stat()
        key = (path, st.st_mtime_ns, st.st_size)
    except OSError:
        key = (path, None, None)
    cached = _TOML_MEMO.get(key)
    if cached is not None:
        return cached
    data = _load_toml(path)
    _TOML_MEMO[key] = data
    return data


# --impact 屋内单次运行 memo：全仓 tracked 清单与文本读盘同口径 stat 指纹键。
# 消费签名/入口分流零变动，单次进程内同一版本只读一次，与 _TOML_MEMO 同纪律。
_IMPACT_TRACKED_MEMO: dict[Path, tuple[str, ...]] = {}
_IMPACT_TEXT_MEMO: dict[tuple[Path, int | None, int | None], str] = {}


def _find_tracked_once(root: Path) -> tuple[str, ...]:
    cached = _IMPACT_TRACKED_MEMO.get(root)
    if cached is None:
        cached = tuple(find_tracked(root))
        _IMPACT_TRACKED_MEMO[root] = cached
    return cached


def _read_text_cached(path: Path) -> str:
    key: tuple[Path, int | None, int | None]
    try:
        st = path.stat()
        key = (path, st.st_mtime_ns, st.st_size)
    except OSError:
        key = (path, None, None)
    cached = _IMPACT_TEXT_MEMO.get(key)
    if cached is not None:
        return cached
    text = _read_text(path)
    _IMPACT_TEXT_MEMO[key] = text
    return text


def _require_str_list(value: Any, ctx: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise EnvironmentError_(f"rule source malformed: {ctx} must be a list of strings")
    return tuple(value)


_THREE_KEY_CALLER_FACES = ("internal", "external", "workflow")
_THREE_KEY_AUTH_FACES = ("governance_face", "audit_face", "token_scope")


def _validate_three_keys(mid: str, cap: dict[str, Any]) -> None:
    """schema v5 三键读校验（M1 · VAL-M1-001；fail-loud 环境错误）。

    callers/authorization/verification 三键逐模块强制在场且形状合法；守卫只做
    读校验（存在性/形状），不做三键值语义判定（值真伪由契约测试与探针承载）
    ——执法面只增不改，既有九判词语义零变更。
    """
    for key in ("callers", "authorization", "verification"):
        if key not in cap:
            raise EnvironmentError_(
                f"rule source out of guard vocabulary: {CAPABILITIES_TOML} {mid} missing "
                f"schema v5 key {key!r}"
            )
    callers = cap["callers"]
    if not isinstance(callers, dict) or set(callers.keys()) != set(_THREE_KEY_CALLER_FACES):
        raise EnvironmentError_(
            f"rule source malformed: {CAPABILITIES_TOML} {mid} callers must be a table with "
            f"exactly {_THREE_KEY_CALLER_FACES}"
        )
    for face in _THREE_KEY_CALLER_FACES:
        _require_str_list(callers[face], f"{CAPABILITIES_TOML} {mid} callers.{face}")
    auth = cap["authorization"]
    if not isinstance(auth, dict) or set(auth.keys()) != set(_THREE_KEY_AUTH_FACES):
        raise EnvironmentError_(
            f"rule source malformed: {CAPABILITIES_TOML} {mid} authorization must be a table "
            f"with exactly {_THREE_KEY_AUTH_FACES}"
        )
    for face in _THREE_KEY_AUTH_FACES:
        value = auth[face]
        if not isinstance(value, str) or not value.strip():
            raise EnvironmentError_(
                f"rule source malformed: {CAPABILITIES_TOML} {mid} authorization.{face} "
                "must be a non-empty string"
            )
    ver = cap["verification"]
    if (
        not isinstance(ver, dict)
        or not isinstance(ver.get("contract_tests"), list)
        or not all(isinstance(x, str) and x.strip() for x in ver["contract_tests"])
        or not ver["contract_tests"]
    ):
        raise EnvironmentError_(
            f"rule source malformed: {CAPABILITIES_TOML} {mid} verification.contract_tests "
            "must be a non-empty list of non-empty strings"
        )
    for key in ("probes", "probe_notes"):
        value = ver.get(key)
        if not isinstance(value, str) or not value.strip():
            raise EnvironmentError_(
                f"rule source malformed: {CAPABILITIES_TOML} {mid} verification.{key} "
                "must be a non-empty string"
            )


def load_rules(root: Path) -> Rules:
    modules = _load_toml_cached(root / MODULES_TOML)
    caps = _load_toml_cached(root / CAPABILITIES_TOML)

    version = caps.get("schema_version")
    if version != 5:
        raise EnvironmentError_(
            f"rule source out of guard vocabulary: {CAPABILITIES_TOML} "
            f"schema_version={version!r}, guard requires 5"
        )

    module_rows = modules.get("module")
    if not isinstance(module_rows, list) or not module_rows:
        raise EnvironmentError_(f"rule source malformed: {MODULES_TOML} has no [[module]] rows")
    module_paths: list[tuple[str, str]] = []
    module_ids: set[str] = set()
    for row in module_rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise EnvironmentError_(f"rule source malformed: {MODULES_TOML} module row without id")
        mid = row["id"]
        module_ids.add(mid)
        for prefix in _require_str_list(row.get("paths"), f"{MODULES_TOML} {mid} paths"):
            module_paths.append((prefix, mid))

    syszone = caps.get("syszone")
    if not isinstance(syszone, dict):
        raise EnvironmentError_(f"rule source malformed: {CAPABILITIES_TOML} has no [syszone]")
    zone_rows = syszone.get("zones")
    if not isinstance(zone_rows, list):
        raise EnvironmentError_(f"rule source malformed: {CAPABILITIES_TOML} syszone.zones missing")
    dir_zone_prefixes: list[tuple[str, str]] = []
    root_exact: set[str] = set()
    root_categories: set[str] = set()
    root_zone_id = ""
    for zone in zone_rows:
        if not isinstance(zone, dict) or not isinstance(zone.get("id"), str):
            raise EnvironmentError_(
                f"rule source malformed: {CAPABILITIES_TOML} zone row without id"
            )
        zid = zone["id"]
        rule = zone.get("rule")
        prefixes = _require_str_list(zone.get("prefixes"), f"{CAPABILITIES_TOML} {zid} prefixes")
        if rule == "dir":
            for prefix in prefixes:
                dir_zone_prefixes.append((prefix, zid))
        elif rule == "root":
            root_zone_id = zid
            root_exact.update(prefixes)
            root_categories.update(_require_str_list(zone.get("categories"), f"{zid} categories"))
        else:
            raise EnvironmentError_(
                f"rule source malformed: {CAPABILITIES_TOML} {zid} bad rule={rule!r}"
            )
    if not root_zone_id:
        raise EnvironmentError_(f"rule source malformed: {CAPABILITIES_TOML} no root zone")
    unknown = root_categories - set(ROOT_CATEGORY_SUFFIXES)
    if unknown:
        raise EnvironmentError_(
            f"rule source out of guard vocabulary: root categories {sorted(unknown)}"
        )
    # 豁免区反向校验（B3 · VAL-SEAM-001）：引用扫描豁免词表每区必须在 syszone
    # 在册——区退役后忘清词表即环境错误（fail-loud），防守卫静默缩覆盖。
    zone_ids = {zone["id"] for zone in zone_rows}
    _validate_exempt_zones(REFERENCE_SCAN_EXEMPT_ZONES, zone_ids)

    module_caps = caps.get("module")
    if not isinstance(module_caps, dict):
        raise EnvironmentError_(f"rule source malformed: {CAPABILITIES_TOML} has no [module] table")
    entries: dict[str, frozenset[str]] = {}
    apis: dict[str, tuple[Any, ...]] = {}
    for mid, cap in module_caps.items():
        if not isinstance(cap, dict):
            raise EnvironmentError_(f"rule source malformed: {CAPABILITIES_TOML} {mid} caps")
        _validate_three_keys(mid, cap)
        entries[mid] = frozenset(
            _require_str_list(cap.get("entry"), f"{CAPABILITIES_TOML} {mid} entry")
        )
        raw_api = cap.get("api")
        if not isinstance(raw_api, list):
            raise EnvironmentError_(
                f"rule source malformed: {CAPABILITIES_TOML} {mid} api must be a list"
            )
        parsed_api: list[str | dict[str, tuple[str, ...]]] = []
        for item in raw_api:
            if isinstance(item, str):
                parsed_api.append(item)
            elif isinstance(item, dict):
                symbol_faces: dict[str, tuple[str, ...]] = {}
                for path, symbols in item.items():
                    symbol_faces[path] = _require_str_list(
                        symbols, f"{CAPABILITIES_TOML} {mid} api[{path}]"
                    )
                parsed_api.append(symbol_faces)
            else:
                raise EnvironmentError_(
                    f"rule source malformed: {CAPABILITIES_TOML} {mid} api item bad shape "
                    f"(str=module-level / [path]=symbols-level): {item!r}"
                )
        apis[mid] = tuple(parsed_api)

    conn_rows = caps.get("direct_connection")
    if not isinstance(conn_rows, list):
        raise EnvironmentError_(
            f"rule source malformed: {CAPABILITIES_TOML} direct_connection missing"
        )
    seams = tuple(
        Seam(row["id"], row["from_module"], row["to_module"])
        for row in conn_rows
        if isinstance(row, dict)
        and isinstance(row.get("id"), str)
        and isinstance(row.get("from_module"), str)
        and isinstance(row.get("to_module"), str)
    )
    if len(seams) != len(conn_rows):
        raise EnvironmentError_(
            f"rule source malformed: {CAPABILITIES_TOML} direct_connection row shape"
        )

    owner = caps.get("owner")
    if (
        not isinstance(owner, dict)
        or not isinstance(owner.get("paths"), list)
        or not all(isinstance(p, str) for p in owner["paths"])
    ):
        raise EnvironmentError_(
            f"rule source malformed: {CAPABILITIES_TOML} [owner] paths must be a list of strings"
        )
    owner_paths = tuple(owner["paths"])
    for rel in owner_paths:
        if "#" in rel:
            rel = rel.split("#", 1)[0]
        if not (root / rel).exists():
            raise EnvironmentError_(f"rule source dangling path: {CAPABILITIES_TOML} [owner] {rel}")
    known_modules = module_ids
    for row in conn_rows:
        for endpoint in (row["from_module"], row["to_module"]):
            if endpoint not in known_modules:
                raise EnvironmentError_(
                    f"rule source dangling seam endpoint: {endpoint} not in modules.toml"
                )

    # 协作契约面加载（schema v4 · B2）：五键全部登记制（缺键=空集=执法），
    # 词表/形状漂移 fail-loud；悬空名单/载体/归属错段登记一律环境错误。
    all_workflow_names = _repo_workflow_names(root)
    events: dict[str, frozenset[str]] = {}
    event_wildcards: set[str] = set()
    artifacts: dict[str, tuple[str, ...]] = {}
    state_reads: dict[str, frozenset[str]] = {}
    local_uses: dict[str, frozenset[str]] = {}
    for mid, cap in module_caps.items():
        ev = cap.get("events_consumed")
        if ev is not None:
            if not isinstance(ev, dict):
                raise EnvironmentError_(
                    f"rule source malformed: {CAPABILITIES_TOML} {mid} events_consumed "
                    "must be a table (producers/dispatch/wildcard)"
                )
            producers = _require_str_list(
                ev.get("producers", []), f"{CAPABILITIES_TOML} {mid} events_consumed.producers"
            )
            dispatch = _require_str_list(
                ev.get("dispatch", []), f"{CAPABILITIES_TOML} {mid} events_consumed.dispatch"
            )
            wildcard = ev.get("wildcard")
            if wildcard is not None:
                if not isinstance(wildcard, dict):
                    raise EnvironmentError_(
                        f"rule source malformed: {CAPABILITIES_TOML} {mid} events_consumed."
                        "wildcard must be a table (five elements)"
                    )
                for element in ("scope", "reason", "risk", "owner_module", "review_condition"):
                    if not isinstance(wildcard.get(element), str) or not wildcard[element]:
                        raise EnvironmentError_(
                            f"rule source malformed: {CAPABILITIES_TOML} {mid} events_consumed."
                            f"wildcard.{element} must be a non-empty string (five elements)"
                        )
                if wildcard["owner_module"] != mid:
                    raise EnvironmentError_(
                        f"rule source malformed: {CAPABILITIES_TOML} {mid} events_consumed."
                        "wildcard.owner_module must name the owning module itself"
                    )
                event_wildcards.add(mid)
            for name in (*producers, *dispatch):
                if name not in all_workflow_names:
                    raise EnvironmentError_(
                        f"rule source dangling event name: {CAPABILITIES_TOML} {mid} "
                        f"events_consumed {name!r} not a workflow name / dispatch type on tree"
                    )
            events[mid] = frozenset((*producers, *dispatch))
        rows = cap.get("artifacts")
        if rows is not None:
            if not isinstance(rows, list):
                raise EnvironmentError_(
                    f"rule source malformed: {CAPABILITIES_TOML} {mid} artifacts must be a list"
                )
            patterns: list[str] = []
            for row in rows:
                if (
                    not isinstance(row, dict)
                    or not isinstance(row.get("name"), str)
                    or not row["name"]
                ):
                    raise EnvironmentError_(
                        f"rule source malformed: {CAPABILITIES_TOML} {mid} artifacts row "
                        "shape: {name = str, op = upload/download, path = str, consumers = []}"
                    )
                op = row.get("op")
                if op not in ("upload", "download"):
                    raise EnvironmentError_(
                        f"rule source malformed: {CAPABILITIES_TOML} {mid} artifacts "
                        f"{row['name']!r} op must be upload/download: {op!r}"
                    )
                carrier = row.get("path")
                if not isinstance(carrier, str) or not carrier:
                    raise EnvironmentError_(
                        f"rule source malformed: {CAPABILITIES_TOML} {mid} artifacts "
                        f"{row['name']!r} missing carrier path"
                    )
                if not (root / carrier).is_file():
                    raise EnvironmentError_(
                        f"rule source dangling artifact carrier: {CAPABILITIES_TOML} {mid} "
                        f"artifacts {row['name']!r} path {carrier!r} not on tree"
                    )
                consumers = row.get("consumers", [])
                if consumers and not isinstance(consumers, list):
                    raise EnvironmentError_(
                        f"rule source malformed: {CAPABILITIES_TOML} {mid} artifacts "
                        f"{row['name']!r} consumers must be a list"
                    )
                patterns.append(row["name"])
            artifacts[mid] = tuple(patterns)
        reads = cap.get("state_reads")
        if reads is not None:
            read_list = _require_str_list(reads, f"{CAPABILITIES_TOML} {mid} state_reads")
            for read_path in read_list:
                resolved_target = _owner_of_path(root, read_path)
                # state_reads＝跨模块读登记：对象必须是他模块管辖树（自模块
                # 管辖树读零登记——同模块豁免与 import 面同语义）；未命中
                # 归属的红（状态面登记只对登记树有意义）。
                if not resolved_target or resolved_target == mid:
                    raise EnvironmentError_(
                        f"rule source state_read face invalid: {CAPABILITIES_TOML} {mid} "
                        f"reads {read_path!r} owned by {resolved_target or 'unresolved'} "
                        "(state_reads registers cross-module reads only)"
                    )
            state_reads[mid] = frozenset(read_list)
        uses = cap.get("local_uses")
        if uses is not None:
            uses_list = _require_str_list(uses, f"{CAPABILITIES_TOML} {mid} local_uses")
            for use_target in uses_list:
                # engine pin 载体（lead workflow 的 engine checkout 外树）在本仓
                # 检出上不可见——平台预置豁免，与 dar-lead-calls-engine-scripts
                # 缝同源语义；其余本地 uses 目标必须真实在树（防悬空登记）。
                if use_target.startswith("engine/"):
                    continue
                if not (root / use_target).exists():
                    raise EnvironmentError_(
                        f"rule source dangling local_uses path: {CAPABILITIES_TOML} {mid} "
                        f"local_uses {use_target!r} not on tree"
                    )
            local_uses[mid] = frozenset(uses_list)

    return Rules(
        module_paths=tuple(module_paths),
        dir_zone_prefixes=tuple(dir_zone_prefixes),
        root_exact=frozenset(root_exact),
        root_categories=frozenset(root_categories),
        root_zone_id=root_zone_id,
        entries=entries,
        apis=apis,
        seams=seams,
        module_ids=frozenset(module_ids),
        events=events,
        event_wildcards=frozenset(event_wildcards),
        artifacts=artifacts,
        state_reads=state_reads,
        local_uses=local_uses,
    )


def _repo_workflow_names(root: Path) -> frozenset[str]:
    """真仓 workflow display name ＋ repository_dispatch types 词表（悬空名单核验用）。"""
    names: set[str] = set()
    workflows = root / ".github" / "workflows"
    if workflows.is_dir():
        for path in sorted(workflows.glob("*.y*ml")):
            m = re.search(
                r"^name:\s*(.+?)\s*$",
                path.read_text(encoding="utf-8", errors="replace"),
                re.M,
            )
            if m:
                names.add(m.group(1).strip().strip("'\""))
    dispatch = _collect_dispatch_types(root)
    names.update(dispatch)
    return frozenset(names)


def _collect_dispatch_types(root: Path) -> set[str]:
    """全仓 workflow 的 repository_dispatch types（登记名单的悬空核验词表）。"""
    found: set[str] = set()
    workflows = root / ".github" / "workflows"
    if not workflows.is_dir():
        return found
    for path in sorted(workflows.glob("*.y*ml")):
        found.update(wr_dispatch(path.read_text(encoding="utf-8", errors="replace")))
    return found


def _owner_of_path(root: Path, rel: str) -> str:
    """路径归属（登记面正解，load_rules 上下文专用；未命中返回空串）。

    与 Rules.resolve 的模块面同口径（最长前缀），但不做 syszone fallback——
    state_reads 登记只对模块管辖树有意义，系统区路径不进该登记面。解析单源
    委托共享解析器（B3）。
    """
    modules_toml = root / MODULES_TOML
    if not modules_toml.is_file():
        return ""
    try:
        data = _load_toml_cached(modules_toml)
    except EnvironmentError_:
        return ""
    try:
        return _shared_resolve(rel, _shared_build_table(data.get("module", []))) or ""
    except ValueError:
        return ""


def _validate_capabilities(data: dict[str, Any], root: Path | None = None) -> None:
    """schema v4 登记正本静态校验（fail-loud ValueError；负例族共用实现）。

    真源加载路径（load_rules）走的是同一词表（api 双形态/协作五键/接缝端点/
    悬空路径/schema 版本），本函数把同一判定收口成可对 dict 直接调用的校验面
    ——契约测试的负例变异与生产加载共用一套牙齿（tests/test_api_symbol_contract.py
    ＋tests/test_api_collab_contract.py）。
    root 提供时追加在树存在性核验（符号路径、符号名定义、owner paths、事件
    名词表、制品载体、状态读归属、本地 uses 路径）。
    """
    if data.get("schema_version") != 5:
        raise ValueError(
            f"schema_version must be 5 (dual-form api + collab contract v4 + three-key "
            f"unification v5), got {data.get('schema_version')!r}"
        )
    modules = data.get("module")
    if not isinstance(modules, dict) or not modules:
        raise ValueError("[module] table missing or empty")
    symbol_faces: list[tuple[str, str, tuple[str, ...]]] = []
    for mid, cap in modules.items():
        if not isinstance(cap, dict):
            raise ValueError(f"[module.{mid}] caps must be a table")
        try:
            _validate_three_keys(mid, cap)
        except EnvironmentError_ as exc:
            raise ValueError(str(exc)) from exc
        entry = cap.get("entry")
        if not isinstance(entry, list) or not all(isinstance(p, str) for p in entry):
            raise ValueError(f"[module.{mid}] entry must be a list of strings")
        api = cap.get("api")
        if not isinstance(api, list):
            raise ValueError(f"[module.{mid}] api must be a list (str=module / [path]=symbols)")
        for item in api:
            if isinstance(item, str):
                continue
            if isinstance(item, dict):
                for path, symbols in item.items():
                    if not isinstance(path, str) or not isinstance(symbols, list):
                        raise ValueError(
                            f"[module.{mid}] api symbols-face must be "
                            f"{{path = [symbols]}}: {item!r}"
                        )
                    if not all(isinstance(s, str) for s in symbols):
                        raise ValueError(f"[module.{mid}] api[{path}] symbols must be strings")
                    symbol_faces.append((mid, path, tuple(symbols)))
                continue
            raise ValueError(f"[module.{mid}] api item bad shape: {item!r}")
        ev = cap.get("events_consumed")
        if ev is not None:
            if not isinstance(ev, dict):
                raise ValueError(
                    f"[module.{mid}] events_consumed must be a table (producers/dispatch/wildcard)"
                )
            for list_key in ("producers", "dispatch"):
                value = ev.get(list_key, [])
                if not isinstance(value, list) or not all(isinstance(n, str) for n in value):
                    raise ValueError(
                        f"[module.{mid}] events_consumed.{list_key} must be a list of strings"
                    )
            wildcard = ev.get("wildcard")
            if wildcard is not None:
                if not isinstance(wildcard, dict):
                    raise ValueError(f"[module.{mid}] events_consumed.wildcard must be a table")
                for element in ("scope", "reason", "risk", "owner_module", "review_condition"):
                    if not isinstance(wildcard.get(element), str) or not wildcard[element]:
                        raise ValueError(
                            f"[module.{mid}] events_consumed.wildcard.{element} must be a "
                            "non-empty string (five elements)"
                        )
                if wildcard["owner_module"] != mid:
                    raise ValueError(
                        f"[module.{mid}] events_consumed.wildcard.owner_module must name "
                        "the owning module itself"
                    )
        rows = cap.get("artifacts")
        if rows is not None:
            if not isinstance(rows, list):
                raise ValueError(f"[module.{mid}] artifacts must be a list")
            for row in rows:
                if (
                    not isinstance(row, dict)
                    or not isinstance(row.get("name"), str)
                    or not row["name"]
                ):
                    raise ValueError(
                        f"[module.{mid}] artifacts row shape: "
                        "{name = str, op = upload/download, path = str, consumers = []}"
                    )
                if row.get("op") not in ("upload", "download"):
                    raise ValueError(
                        f"[module.{mid}] artifacts {row['name']!r} op must be "
                        f"upload/download: {row.get('op')!r}"
                    )
                if not isinstance(row.get("path"), str) or not row["path"]:
                    raise ValueError(
                        f"[module.{mid}] artifacts {row['name']!r} missing carrier path"
                    )
                consumers = row.get("consumers", [])
                if not isinstance(consumers, list) or not all(
                    isinstance(c, str) for c in consumers
                ):
                    raise ValueError(
                        f"[module.{mid}] artifacts {row['name']!r} consumers must be "
                        "a list of strings"
                    )
        reads = cap.get("state_reads")
        if reads is not None and (
            not isinstance(reads, list) or not all(isinstance(p, str) for p in reads)
        ):
            raise ValueError(f"[module.{mid}] state_reads must be a list of strings")
        uses = cap.get("local_uses")
        if uses is not None and (
            not isinstance(uses, list) or not all(isinstance(p, str) for p in uses)
        ):
            raise ValueError(f"[module.{mid}] local_uses must be a list of strings")
    owner = data.get("owner")
    if (
        not isinstance(owner, dict)
        or not isinstance(owner.get("paths"), list)
        or not all(isinstance(p, str) for p in owner["paths"])
    ):
        raise ValueError("[owner] paths must be a list of strings")
    conn = data.get("direct_connection")
    if not isinstance(conn, list) or not conn:
        raise ValueError("[[direct_connection]] rows missing or empty")
    for row in conn:
        if not isinstance(row, dict):
            raise ValueError("direct_connection row must be a table")
        for key in ("id", "from_module", "to_module", "verdict", "reason"):
            if not isinstance(row.get(key), str):
                raise ValueError(f"direct_connection row missing/bad {key}: {row.get('id')!r}")
        if not isinstance(row.get("evidence"), list):
            raise ValueError(f"direct_connection {row.get('id')} evidence must be a list")
        # 端点宇宙＝登记自身 [module] 键集（契约测试锁该键集==modules.toml 16 模块）。
        for endpoint in (row["from_module"], row["to_module"]):
            if endpoint not in modules:
                raise ValueError(f"dangling seam endpoint: {endpoint} not in [module] ids")
    if root is None:
        return
    for mid, path, symbols in symbol_faces:
        face_path = root / path
        if not face_path.is_file():
            raise ValueError(f"[module.{mid}] api symbol face path not on tree: {path}")
        defined = _defined_symbols(face_path)
        missing = [s for s in symbols if s not in defined]
        if missing:
            raise ValueError(
                f"[module.{mid}] api symbol face {path}: symbol(s) not defined in source: {missing}"
            )
    for rel in owner["paths"]:
        anchor = rel.split("#", 1)[0]
        if not (root / anchor).exists():
            raise ValueError(f"[owner] dangling path: {rel}")
    _validate_collab_faces(data, modules, root, symbol_faces)


def _validate_collab_faces(
    data: dict[str, Any],
    modules: dict[str, Any],
    root: Path,
    symbol_faces: list[tuple[str, str, tuple[str, ...]]],
) -> None:
    """协作五键在树核验（schema v4；与 load_rules 加载语义同词表 fail-loud）。

    事件名词表（workflow display names＋dispatch types）、制品载体、状态读
    归属、本地 uses 路径、probe_classification 键集与未覆盖清单逐项核验。
    """
    del symbol_faces  # 符号面核验已在调用方完成（_validate_capabilities 主链）
    workflow_names = _repo_workflow_names(root)
    for mid, cap in modules.items():
        ev = cap.get("events_consumed")
        if isinstance(ev, dict):
            for name in (*ev.get("producers", []), *ev.get("dispatch", [])):
                if name not in workflow_names:
                    raise ValueError(
                        f"[module.{mid}] events_consumed dangling name: {name!r} not a "
                        "workflow name / dispatch type on tree"
                    )
        for row in cap.get("artifacts", []) or []:
            carrier = row.get("path")
            if carrier and not (root / carrier).is_file():
                raise ValueError(
                    f"[module.{mid}] artifacts {row['name']!r} carrier not on tree: {carrier}"
                )
        for read_path in cap.get("state_reads", []) or []:
            resolved = _owner_of_path(root, read_path)
            if not resolved or resolved == mid:
                raise ValueError(
                    f"[module.{mid}] state_reads face invalid: {read_path!r} owned by "
                    f"{resolved or 'unresolved'} (state_reads registers cross-module reads only)"
                )
        for use_target in cap.get("local_uses", []) or []:
            if use_target.startswith("engine/"):
                continue  # engine pin 载体（外树检出，与加载侧平台预置豁免同口径）
            if not (root / use_target).exists():
                raise ValueError(f"[module.{mid}] local_uses dangling path: {use_target!r}")
    table = data.get("probe_classification")
    if table is None:
        raise ValueError("[probe_classification] missing (B2 collab-face classification table)")
    if not isinstance(table, dict):
        raise ValueError("[probe_classification] must be a table")
    if not isinstance(table.get("schema_note"), str) or not table["schema_note"]:
        raise ValueError("[probe_classification] schema_note must be a non-empty string")
    kinds = {"probe", "dynamic-import", "seam", "text-read"}
    entries = table.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("[probe_classification] entries missing or empty")
    for row in entries:
        if not isinstance(row, dict) or set(row.keys()) != {
            "id",
            "owner",
            "shape",
            "subject",
            "basis",
        }:
            bad = row.get("id") if isinstance(row, dict) else row
            raise ValueError(f"[probe_classification] entry shape drift: {bad!r}")
        if row["shape"] not in kinds:
            raise ValueError(
                f"[probe_classification] {row['id']} shape out of vocabulary: {row['shape']!r}"
            )
        if row["owner"] not in modules:
            raise ValueError(f"[probe_classification] {row['id']} dangling owner: {row['owner']!r}")
        if not (root / row["subject"]).exists():
            raise ValueError(
                f"[probe_classification] {row['id']} subject not on tree: {row['subject']!r}"
            )
        if not isinstance(row.get("basis"), str) or not row["basis"]:
            raise ValueError(f"[probe_classification] {row['id']} basis must be a non-empty string")
    uncovered = table.get("uncovered")
    if not isinstance(uncovered, list) or not uncovered:
        raise ValueError(
            "[probe_classification] uncovered list missing or empty "
            "(dynamic un-decidable forms must be disclosed, never silently claimed)"
        )
    for item in uncovered:
        if not isinstance(item, dict) or set(item.keys()) != {"form", "reason"}:
            raise ValueError(
                f"[probe_classification] uncovered entry shape drift: "
                f"{item if not isinstance(item, dict) else item.get('form')!r}"
            )
        if not item.get("form") or not item.get("reason"):
            raise ValueError("[probe_classification] uncovered entries need form+reason")


def _defined_symbols(path: Path) -> set[str]:
    """模块源文件的顶层可 import 符号（def/class/赋值；stub 判定用，stdlib-only）。

    顶层 from-import（`from X import name`）是合法的 re-export 面（包门面
    载体惯例），与 def/class 同为可 import 符号——悬空判定按可 import 语义
    而非定义形态（提取锚面注册即此形态）。
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, OSError):
        return set()
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            names.update(alias.name for alias in node.names if alias.name != "*")
    return names


# ---------------------------------------------------------------------------
# Changeset parsing (git name-status / porcelain shapes; fail loud on unmerged)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Change:
    status: str
    path: str
    old_path: str


def parse_changes(text: str) -> list[Change]:
    changes: list[Change] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # porcelain rename 箭头容错（adv r2 收口）：`R  old -> new` 形态的
        # ` -> ` 分隔归一成 tab 后再按两路径取（name-status 无箭头；手写/
        # 工具生成的箭头形态不再被当成路径字面吞掉，同归属 rename 不再
        # 误红、详情路径不再带箭头）。空格分隔形态的 status 与首路径粘连
        # 段（`R100  old`）在此拆开。
        line = re.sub(r"[ \t]+->[ \t]+", "\t", line)
        if "\t" in line:
            segs = line.split("\t")
            head_m = re.match(r"^([AMDRCTU][0-9]*)[ \t]+(.+)$", segs[0])
            if head_m is not None:
                parts = [head_m.group(1), head_m.group(2)] + segs[1:]
            else:
                parts = segs
        else:
            parts = line.split()
        head = parts[0]
        m = _STATUS_RE.match(head)
        if m is not None:
            status = m.group(1)
            score = m.group(2)
            rest = parts[1:]
            if status in {"R", "C"}:
                if len(rest) < 2:
                    raise EnvironmentError_(
                        f"changeset line malformed (rename/copy needs two paths): {line!r}"
                    )
                changes.append(Change(status, rest[1], rest[0]))
            elif len(rest) >= 1:
                changes.append(Change(status, rest[0], rest[0]))
            else:
                raise EnvironmentError_(f"changeset line malformed (missing path): {line!r}")
            if score and status not in {"R", "C"}:
                raise EnvironmentError_(f"changeset status with score on non-rename: {line!r}")
            continue
        if head in _UNMERGED_STATUSES or (len(head) == 2 and set(head) <= set("ADRU")):
            raise EnvironmentError_(
                f"unmerged/ambiguous changeset entry needs human resolution: {line!r}"
            )
        changes.append(Change("M", line, line))
    return changes


# ---------------------------------------------------------------------------
# Reference scanning (static, repo-local resolution only)
# ---------------------------------------------------------------------------

_IMPORT_FROM_RE = re.compile(
    r"^[ \t]*from[ \t]+([.0-9A-Za-z_]+)[ \t]+import[ \t](.*)$", re.MULTILINE
)
_IMPORT_PLAIN_RE = re.compile(r"^[ \t]*import[ \t]+([0-9A-Za-z_., \t]+)", re.MULTILINE)
# 符号子句标记（fallback 拒宽化锚，scrutiny r1）：ast 失败的 from 行若带这些
# 形态，符号面不可静态判定——拒绝产裸名模块级授权（宽化到 entry 授权＝假绿
# 通道），宁缺毋滥。
_FROM_SYMBOL_CLAUSE_MARK_RE = re.compile(r"[,()\\]| as [A-Za-z_]")
# 消费形态路径锚（执法面）：执行动词行内的模块管辖文件路径、python -m 模块
# 执行。观测形态（配置清单、-f 存在性检查、census 枚举、版本对齐读）不执法
# ——墙的宪章是拦「绕门消费」，不是拦「看一眼」。本地 uses: 经
# _local_uses_violations 四腿执法（自模块复用／对方 entry 门面／消费方 entry
# ／local_uses 显式登记；engine/ pin 载体豁免）——其余红
# （unregistered-local-uses）；远端 owner/repo@ref 不执法＝仓墙外明确豁免。
# api 条目双形态 schema（v3）：str=模块级整面（import 即合法）；[path]=符号级
# （仅登记符号可 from-import）。符号子句判定见 _import_allowed；import X /
# import X as y / from X import * 属模块级整面消费（架构裁定）。
_CONSUMPTION_VERB_RE = re.compile(
    r"(?:^|[;&|(]\s*|\s)(?:sudo\s+|timeout\s+\S+\s+)?(?:bash|zsh|sh|source|python3?|uv\s+run)\s"
)
_PY_EXEC_MODULE_RE = re.compile(r"(?:^|\s)-m\s+([.0-9A-Za-z_]+)")
_PATH_ANCHOR_BOUNDARY_BEFORE = re.compile(r"(?<![\w.-])")
_PATH_ANCHOR_BOUNDARY_AFTER = re.compile(r"(?![\w-])")
# 锚定模式进程内缓存（path-anchor 执法腿；键＝精确前缀，值＝三恒定成分拼接
# 的同一编译产物）——同一前缀的 re.compile 逐组合重复调用收敛为每前缀一次。
_ANCHOR_BOUNDARY_PATTERNS: dict[str, re.Pattern[str]] = {}


def py_import_names(text: str) -> list[tuple[str, tuple[str, ...], bool]]:
    """Import 边界捕获 → (module, symbols, is_star)。

    整文件 AST 优先（adv r1 F6 收口）：text 能整体 ast.parse（纯 Python
    文件/纯 import 片段）时，ast.walk 取全部 Import/ImportFrom——复合语句
    （``x=1; import X``／``if c: import X``／``try: import X``）、tab 起头、
    行内注释括号块等任意布局零漏捕；``from pkg import submodule`` 以
    ``(pkg, (submodule,), False)`` 产出，解析腿对 submodule 补试文件归属
    （adv r1 B8/B9 收口：``from . import x`` 相对整包整面产出，import 名
    ``pkg`` 的候选路径即包根 __init__，pkg 子模块跨模块导入不再整条静默）。

    ast 失败（守卫扫描的 text 可能含非 Python 行——sh/yaml 全文、docstring
    散文）退回逐行扫描：候选行（strip 后以 import/from 起头）剥缩进单行
    parse；``from X import (`` 括号续行整块拼接后 parse（括号块 "\n" 拼、
    反斜杠续行空格拼）；拼接后仍 parse 失败的符号子句行走 fallback——
    拒宽化锚拦下裸名授权（宁缺毋滥，不产假绿）。

    形态判定（符号面四边界形态，两路径同语义）：
    - ``import X``／``import X as y`` → 模块级整面（symbols=()、is_star=False）
    - ``from X import a``／``from X import a, b as c``（含括号多行）
      → 符号子句（symbols=源符号名元组，别名取 as 前源名）
    - ``from X import *`` → is_star=True（模块级整面消费，须模块级条目承载）
    """
    with warnings.catch_warnings():
        # 整文件 parse 会把裸 %/正则样式字符串误判成 escape 序列（SyntaxWarning），
        # 判定只关心 parse 成败，告警对执法零意义，静默收口。
        warnings.simplefilter("ignore", SyntaxWarning)
        try:
            whole_tree = ast.parse(text)
        except (SyntaxError, ValueError):
            whole_tree = None
    if whole_tree is not None:
        result: list[tuple[str, tuple[str, ...], bool]] = []
        for node in ast.walk(whole_tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    result.append((alias.name, (), False))
            elif isinstance(node, ast.ImportFrom):
                # `from . import x`（node.module None）：相对点数即模块名，
                # 候选路径腿按导入方包根回溯解析（adv r1 B8 收口）。
                module = f"{'.' * node.level}{node.module or ''}"
                if any(alias.name == "*" for alias in node.names):
                    result.append((module, (), True))
                else:
                    result.append((module, tuple(alias.name for alias in node.names), False))
        return result
    result = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        # 复合语句段提取（adv r2 §2 收口）：退行扫描路径上，`;` 分段与
        # `if …:` 等块前缀后的 import 段同样成为候选——与整文件 AST 路径
        # 同语义（复合语句 import 是模块级消费，不是观测散文）；tab 缩进
        # 天然被 strip 覆盖。`python3 -c '…'` 引号体的整面增量捕获由
        # quoted_payload_imports（_import_violations 追加腿）承载；载荷内
        # 物理行起头的 import 在本行扫描路径同样捕获（两路共现去重）。
        segments = [seg.strip() for seg in stripped.split(";")]
        # 仅当末段是 import 起头时才允许括号/续行跨行拼接（跨行归属末段）。
        last_seg_import = bool(segments) and segments[-1].startswith(("import ", "from "))
        first_seg_processed = False
        for seg in segments:
            seg = _strip_block_prefix(seg)
            if not seg.startswith(("import ", "from ")):
                continue
            is_tail = seg is segments[-1]
            if is_tail and last_seg_import:
                stripped = seg  # 末段走下方拼接逻辑（advance 主游标）
            else:
                result.extend(_snippet_import_names(seg))
                first_seg_processed = True
                continue
        if (
            stripped.startswith("from ")
            and " import" in stripped
            and (stripped.endswith("\\") or stripped.count("(") > stripped.count(")"))
        ):
            # 括号/反斜杠续行拼接（scrutiny r1 两假绿形态收口＋adv r1 注释
            # 形态收口）：物理行拼成可 parse 片段——否则 ast 失败经 fallback
            # 拒宽化后整条 import 零捕获（未登记符号既不拦也不授权＝假绿）。
            # 括号形态用 "\n" 拼接：开括号行/首符号行携带的行内注释（lint
            # 豁免标注、中文说明等）在空格拼接下会把后续符号行吞进注释，
            # ast 解析失败退回 fallback 即整条漏捕（evolution_scanner.py:31,51
            # 真树实证）；换行保留注释边界，整块 ast 全解析零宽化。反斜杠
            # 续行物理行本身就是单逻辑行，仍用空格拼接。
            paren_form = stripped.count("(") > stripped.count(")")
            joiner = "\n" if paren_form else " "

            def _strip_inline_comment(line: str) -> str:
                # 括号/符号子句语境下注释不计配平（adv r2 §6 收口）：剥掉
                # 行内注释再参与括号计数——`# 1) reason` 的伪配平括号、
                # `# (wip` 的永不配平（吞整个文件尾部）都从注释面来。
                # 简化口径：不解析字符串字面量里的 #（import 语句的符号
                # 名/模块名里不含 #，误剥面＝符号名带 # 的病态形态）。
                depth = 0
                out: list[str] = []
                in_str: str | None = None
                idx = 0
                while idx < len(line):
                    ch = line[idx]
                    if in_str:
                        if ch == "\\":
                            idx += 2
                            continue
                        if ch == in_str:
                            in_str = None
                        out.append(ch)
                    elif ch in ("'", '"'):
                        in_str = ch
                        out.append(ch)
                    elif ch == "#":
                        break  # 真注释起点，行文到此为止
                    else:
                        if ch == "(":
                            depth += 1
                        elif ch == ")":
                            depth -= 1
                        out.append(ch)
                    idx += 1
                return "".join(out).rstrip()

            pieces = [stripped[:-1].rstrip() if stripped.endswith("\\") else stripped]
            joined = joiner.join(p for p in pieces if p)
            while (
                (
                    joined.count("(") > joined.count(")")
                    or (stripped.endswith("\\") and not joined.count("("))
                )
                and i + 1 < len(lines)
                and len(pieces) < 64
            ):
                i += 1
                raw_line = lines[i]
                piece = _strip_inline_comment(raw_line.strip())
                if piece.endswith("\\"):
                    piece = piece[:-1].rstrip()
                pieces.append(piece)
                joined = joiner.join(p for p in pieces if p)
                if joined.count("(") <= joined.count(")") and not raw_line.rstrip().endswith("\\"):
                    break
            snippet = joined
        else:
            snippet = stripped
        if not last_seg_import and first_seg_processed:
            # 末段非 import：分段全部处理完，直接下一行（末段不落拼接/判定）。
            i += 1
            continue
        i += 1
        with warnings.catch_warnings():
            # 逐行 parse 会把裸 %/正则样式字符串误判成 escape 序列（SyntaxWarning），
            # 判定只关心 parse 成败，告警对执法零意义，静默收口。
            warnings.simplefilter("ignore", SyntaxWarning)
            try:
                tree = ast.parse(snippet)
            except (SyntaxError, ValueError):
                tree = None
        if tree is None:
            # 非 Python 形态行（yaml/sh/散文）：正则退回，裸名整面语义。
            for name in _fallback_import_names(snippet):
                result.append((name, (), False))
            continue
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    result.append((alias.name, (), False))
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.level:
                    # 相对 import 的点数在 name 前缀上还原（正则口径同形）。
                    module = f"{'.' * node.level}{node.module}"
                else:
                    module = node.module
                if any(alias.name == "*" for alias in node.names):
                    result.append((module, (), True))
                else:
                    symbols = tuple(alias.name for alias in node.names)
                    result.append((module, symbols, False))
    return result


_BLOCK_PREFIX_RE = re.compile(
    r"^(?:if|elif|else|try|except|finally|for|while|with|def|class)\b[^:]*:"
)


def _strip_block_prefix(seg: str) -> str:
    """剥复合语句块前缀（``if c:``／``try:`` 等）后取余段（adv r2 §2 收口）。"""
    return _BLOCK_PREFIX_RE.sub("", seg).strip()


def _snippet_import_names(snippet: str) -> list[tuple[str, tuple[str, ...], bool]]:
    """单段 import 片段 → 捕获序对（ast 优先，失败走 fallback 拒宽化）。

    py_import_names 退行扫描路径的非末段（`;` 分段）共用本帮手——与末段
    同一 parse/fallback 判定，不另立语义。
    """
    out: list[tuple[str, tuple[str, ...], bool]] = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        try:
            tree = ast.parse(snippet)
        except (SyntaxError, ValueError):
            tree = None
    if tree is None:
        for name in _fallback_import_names(snippet):
            out.append((name, (), False))
        return out
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.append((alias.name, (), False))
        elif isinstance(node, ast.ImportFrom) and node.module:
            module = f"{'.' * node.level}{node.module}" if node.level else node.module
            if any(alias.name == "*" for alias in node.names):
                out.append((module, (), True))
            else:
                out.append((module, tuple(alias.name for alias in node.names), False))
    return out


def _fallback_import_names(text: str) -> list[str]:
    names: list[str] = []
    for m in _IMPORT_FROM_RE.finditer(text):
        clause = m.group(2)
        if _FROM_SYMBOL_CLAUSE_MARK_RE.search(clause):
            # 不可解析的符号子句形态（多符号尾逗号/反斜杠续行/内联括号）：
            # 模块级授权不可证——不放行（消费方仍可因 api 模块级条目/接缝获
            # 救，但 entry 腿不再被 regex 宽化打开）。
            continue
        names.append(m.group(1))
    for m in _IMPORT_PLAIN_RE.finditer(text):
        for part in m.group(1).split(","):
            stripped = part.strip()
            if stripped:
                names.append(stripped.split()[0])
    return names


def import_candidate_paths(name: str, file_rel: str) -> list[str]:
    """Import name → repo-relative module paths to try (file, then package).

    包根挂载在 src/（pyproject src layout），顶层名按 src/ 前缀解析；相对
    import 直接按文件所在包路径回溯（仓库相对路径本身就是包路径）。
    """
    if name.startswith("."):
        dots = len(name) - len(name.lstrip("."))
        rest = name[dots:]
        base = PurePosixPath(file_rel).parent
        for _ in range(dots - 1):
            base = base.parent
        parts = [p for p in base.parts if p] + [p for p in rest.split(".") if p]
        if not parts:
            return []
        joined = "/".join(parts)
        return [f"{joined}.py", f"{joined}/__init__.py"]
    parts = [p for p in name.split(".") if p]
    if not parts:
        return []
    joined = "/".join(parts)
    # 顶层名后补：导入方同目录平铺解析（engine/ 单源裸 import、部署副本平铺
    # 布局——runtime sys.path 即含导入方自身目录）。
    parent = PurePosixPath(file_rel).parent
    candidates = [
        f"src/{joined}.py",
        f"src/{joined}/__init__.py",
        f"{joined}.py",
        f"{joined}/__init__.py",
    ]
    # 前缀包试探（adv r1 F6/B9 收口）：``from pkg import submodule`` 把
    # submodule 当符号时，submodule 自身可能是可解析子模块——补试
    # pkg/submodule.py 与 pkg/submodule/__init__.py，命中他模块即按归属判定，
    # 不再整条落回包根归属静默。首顺序不变：整名文件/包根命中优先；
    # 多段名的整名试探与子模块试探形态重叠，保序去重。
    src_pkg = f"src/{joined}"
    extra = [
        f"{src_pkg}.py",
        f"{src_pkg}/__init__.py",
        f"{joined}.py",
        f"{joined}/__init__.py",
        f"{parent}/{parts[-1]}.py",
        f"{parent}/{parts[-1]}/__init__.py",
    ]
    seen = set(candidates)
    for cand in extra:
        if cand not in seen:
            seen.add(cand)
            candidates.append(cand)
    return candidates


def _import_allowed(
    rules: Rules,
    owner_id: str,
    target_path: str,
    target_owner: str,
    name: tuple[str, tuple[str, ...], bool],
) -> bool:
    """三段化解链（entry → api → seam），api 腿按双形态收紧。

    符号子句（from-import 实名符号）只被 api 腿的符号级登记救（或模块级
    条目整面救）；entry/seam 腿维持模块级语义——目标是守门面收口而非
    符号白名单扩权。``import *``／裸 import（import X / import X as y）
    是模块级整面消费，任何形态照旧走整面判定（现语义零削弱）。
    """
    module, symbols, is_star = name
    if is_star or not symbols:
        if rules.entry_covers(target_owner, target_path):
            return True
        if rules.api_kinds(target_owner, module, target_path) & {API_KIND_MODULE}:
            return True
        return rules.seam_allows(owner_id, target_owner)
    if rules.api_kinds(target_owner, module, target_path) & {API_KIND_MODULE}:
        return True
    registered = rules.api_symbols_for(target_owner, target_path)
    if registered and set(symbols) <= set(registered):
        return True
    if rules.seam_allows(owner_id, target_owner):
        return True
    return False


@dataclass(frozen=True)
class Violation:
    rule: str
    file: str
    detail: str


def reference_violations(
    rules: Rules, root: Path, file_rel: str, owner: Owner, text: str
) -> list[Violation]:
    if owner.surface == SURFACE_SYSZONE and owner.id in REFERENCE_SCAN_EXEMPT_ZONES:
        return []
    if owner.surface != SURFACE_MODULE:
        # 执行/入口/门面类系统区（SYS-SCRIPTS/SYS-SRC/SYS-GITHUB-OPS/SYS-CF/SYS-ROOT
        # 等）同样执法引用扫描。
        violations = _path_anchor_violations(rules, root, file_rel, owner, text)
        if owner.id == "SYS-SRC":
            # 包根文件（cli.py/__init__.py）与 16 模块同在 src 包内：import 面
            # 执法与模块文件同口径（包内相对 import 不受白名单豁免）。
            violations.extend(_import_violations(rules, root, file_rel, owner, text))
        return violations

    violations = _import_violations(rules, root, file_rel, owner, text)
    if owner.id == REGISTRY_GUARD_OWNER:
        # 登记正本（M-SPEC 门面）引用模块真实路径是 schema 锁定的一部分
        # （契约测试逐条验证路径存在），非生产消费直连。
        return violations
    violations.extend(_path_anchor_violations(rules, root, file_rel, owner, text))
    # 协作契约面（schema v4 · B2）：事件/制品/状态读/本地 uses 四判词。
    # 登记正本自身（M-SPEC 管辖）同样执法——登记名单与工作流定义的任何一侧
    # 漂移都必须红（双向契约锁定，单豁免即假绿通道）。
    violations.extend(_event_violations(rules, file_rel, owner, text))
    violations.extend(_artifact_violations(rules, file_rel, owner, text))
    violations.extend(_state_read_violations(rules, root, file_rel, owner, text))
    violations.extend(_local_uses_violations(rules, root, file_rel, owner, text))
    return violations


def _event_violations(rules: Rules, file_rel: str, owner: Owner, text: str) -> list[Violation]:
    """workflow_run / repository_dispatch 消费名单执法（unregistered-event-consumption）。

    登记载体＝消费方模块段 events_consumed（producers=wr 名单、dispatch=
    事件名）；board-sync `['*']` 通配以显式例外承载（wildcard 五要素登记后
    该模块 wr 面词表全收）。GitHub 平台边界：wr 名单只放行 default-branch
    同名 workflow，登记缺席即红＝新增 producer 必须先登记再接线（fail-closed）。
    """
    if owner.surface != SURFACE_MODULE:
        return []
    violations: list[Violation] = []
    producers = wr_name(text)
    if "*" in producers and owner.id not in rules.event_wildcards:
        # 通配唤醒未登记显式例外（五要素）：先红再登记——例外不可静默成立。
        violations.append(
            Violation(
                RULE_EVENT,
                file_rel,
                f"workflow_run wildcard ['*'] consumed without a registered wildcard "
                f"exception in events_consumed of {owner.id}; wildcard listening makes "
                "every workflow an implicit producer — file the five-element exception "
                "(scope/reason/risk/owner_module/review_condition) first",
            )
        )
    wildcard_allows = "*" in producers and owner.id in rules.event_wildcards
    if producers and not wildcard_allows:
        registered = rules.events.get(owner.id, frozenset())
        for name in producers:
            if name == "*":
                continue
            if name not in registered:
                violations.append(
                    Violation(
                        RULE_EVENT,
                        file_rel,
                        f"workflow_run listens to producer {name!r} not registered in "
                        f"events_consumed of {owner.id}; workflow_run events are granted "
                        "by the default-branch workflow list — register the producer in "
                        f"events_consumed.producers first (or file a wildcard exception "
                        "with five elements); unregistered consumption is red",
                    )
                )
    dispatch = wr_dispatch(text)
    if dispatch:
        registered = rules.events.get(owner.id, frozenset())
        for event in dispatch:
            if event not in registered:
                violations.append(
                    Violation(
                        RULE_EVENT,
                        file_rel,
                        f"repository_dispatch consumes event {event!r} not registered in "
                        f"events_consumed.dispatch of {owner.id}; register the event name "
                        "on the consuming module face first",
                    )
                )
    return violations


def _artifact_violations(rules: Rules, file_rel: str, owner: Owner, text: str) -> list[Violation]:
    """upload/download-artifact name/pattern 执法（unregistered-artifact-pattern）。

    登记载体＝生产/消费方模块段 artifacts（name/pattern glob 双 op 共表）；
    find 文件名未登记红＝制品命名契约先登记后接线（findings 链双端登记）。
    """
    if owner.surface != SURFACE_MODULE:
        return []
    import fnmatch

    patterns = rules.artifacts.get(owner.id, ())
    violations: list[Violation] = []
    for _op, name in wr_artifact_ops(text):
        if not any(fnmatch.fnmatch(name, pat) for pat in patterns):
            violations.append(
                Violation(
                    RULE_ARTIFACT,
                    file_rel,
                    f"artifact name/pattern {name!r} not registered in artifacts of "
                    f"{owner.id}; artifact naming is a cross-module contract (producer "
                    "upload name ↔ consumer download pattern) — register the pattern "
                    "with op/path/consumers first",
                )
            )
    return violations


def _state_read_violations(
    rules: Rules, root: Path, file_rel: str, owner: Owner, text: str
) -> list[Violation]:
    """跨模块状态树读执法（unregistered-state-read；文本扫描读形态）。

    判定原语＝登记状态树路径字面＋读动词邻接（窗口 2 行）；观测/散文形态与
    动态构造路径不捕获（归 probe_classification 登记/未覆盖清单，不虚称覆盖）。
    """
    if owner.surface != SURFACE_MODULE:
        return []
    registered = rules.state_reads.get(owner.id, frozenset())
    violations: list[Violation] = []
    for path, line in wr_state_reads(text):
        if path in registered:
            continue
        provider = _owner_of_path(root, path)
        provider_note = f" owned by {provider}" if provider else " (unregistered state tree)"
        violations.append(
            Violation(
                RULE_STATE,
                file_rel,
                f"reads another module's state tree {path!r}{provider_note} not registered "
                f"in state_reads of {owner.id}; register the read (path + semantics) on "
                f"the consuming module face first: {line}",
            )
        )
    return violations


def _local_uses_violations(
    rules: Rules, root: Path, file_rel: str, owner: Owner, text: str
) -> list[Violation]:
    """本地 uses: 行执法（unregistered-local-uses）；远端 uses 明确豁免零判词。

    化解链（entry 化解链复用）：目标归属他模块时按对方 entry 门面判定（
    复用工作流/composite 是对方的公开门面，语义与 path-anchor 一致）；目标
    归属本模块（自模块门面复用）或消费方 local_uses 显式登记 → 绿；engine
    pin 载体（./engine/…，M-DAR 银行 checkout 外树，seam
    dar-lead-calls-engine-scripts 同源语义）→ 豁免。其余红。
    """
    if owner.surface != SURFACE_MODULE:
        return []
    violations: list[Violation] = []

    def _entry_hit(owner_id: str, path: str) -> bool:
        # uses 目标无尾斜杠而登记目录条目带尾斜杠：双形态等价判定。
        return rules.entry_covers(owner_id, path) or rules.entry_covers(owner_id, path + "/")

    for target in wr_local_uses(text):
        stripped = target[2:] if target.startswith("./") else target
        # `..` 穿越先归一化再判定（adv r1 LU3 绕行收口）：未归一化的
        # `a/../../b` 会被前缀匹配误判成对 a 的 entry 目录消费。
        if ".." in stripped.split("/"):
            stripped = posixpath.normpath(stripped)
        if stripped.startswith("engine/"):
            # engine pin 载体豁免＝M-DAR lead workflow 专属（engine checkout
            # 外树消费，seam dar-lead-calls-engine-scripts 同源语义）；其他
            # 模块的 ./engine/… 不豁免（adv r1 LU4 收口）。
            if owner.id == "M-DAR":
                continue
        target_owner = rules.resolve(stripped)
        if target_owner.surface != SURFACE_MODULE:
            # 去斜杠路径未命中目录前缀归属时按目录形态补试（登记目录条目
            # 全部带尾斜杠，uses 消费形态恒裸目录名）。
            target_owner = rules.resolve(stripped + "/")
        if target_owner.surface == SURFACE_MODULE:
            if target_owner.id == owner.id:
                continue  # 自模块门面复用（同模块豁免语义）
            if _entry_hit(target_owner.id, stripped):
                continue  # 对方登记 entry（公开门面消费，path-anchor 同口径）
        if _entry_hit(owner.id, stripped):
            continue  # 消费方本地 entry 登记（旧判例形态，保留）
        if any(
            stripped == reg or stripped.startswith(reg if reg.endswith("/") else reg + "/")
            for reg in rules.local_uses.get(owner.id, frozenset())
            if reg
        ):
            # 前缀匹配带路径边界（adv r1 收口）：reg 以 "/" 结尾＝目录前缀
            # （天然有界）；裸前缀（无斜杠）只放行精确命中或子路径
            # （reg + "/"），`xxxyyy` 形态不再误配。
            continue
        violations.append(
            Violation(
                RULE_LOCAL_USES,
                file_rel,
                f"local uses {target!r} resolves to unregistered directory {stripped!r}"
                + (f" owned by {target_owner.id}" if target_owner.surface == SURFACE_MODULE else "")
                + f"; local composite/workflow consumes must be on the target owner's "
                f"entry face or listed in local_uses of {owner.id} (remote uses "
                "owner/repo@ref are out of repo wall scope by design)",
            )
        )
    return violations


def _import_violations(
    rules: Rules, root: Path, file_rel: str, owner: Owner, text: str
) -> list[Violation]:
    violations: list[Violation] = []
    # 引号体载荷增量捕获（VAL-M3-002）：与全文捕获按序合并去重——载荷体缩进/
    # 复合语句形态由载荷腿补捕，物理行起头的同一 import 两路共现只执法一次
    # （既有主循环判定语义零变更：合并只影响捕获清单，不影响判定链）。
    seen_captures: set[tuple[str, tuple[str, ...], bool]] = set()
    captures: list[tuple[str, tuple[str, ...], bool]] = []
    for name in (*py_import_names(text), *quoted_payload_imports(text)):
        if name in seen_captures:
            continue
        seen_captures.add(name)
        captures.append(name)
    for module, symbols, is_star in captures:
        target_path = ""
        target_owner = Owner(SURFACE_UNRESOLVED, "")
        for cand in import_candidate_paths(module, file_rel):
            if (root / cand).is_file():
                target_path = cand
                target_owner = rules.resolve(cand)
                break
        package_hit = bool(target_path) and target_path.endswith("/__init__.py")
        if (
            symbols
            and not is_star
            and (not target_path or target_owner.surface != SURFACE_MODULE or package_hit)
        ):
            # `from pkg import sub` 前缀/合成腿（adv r1 F6 收口＋adv r2 §1/§3
            # 收口）：整名未命中，或整名命中包根 __init__（from 名是包、
            # 符号是子模块）时，把符号名补全成 pkg.sub 路径试探子模块文件。
            # 命中他模块子模块文件后按合成名做整面放行查询（entry 门面＋
            # api 模块级条目——`from infra_core import guard` 与
            # `import infra_core.guard` 同语义同判定）；放行失败即按子模块
            # 目标判词（包根整面登记不再掩护私有子模块穿越）。无可解析
            # 子模块 → 维持原目标（观测豁免语义，零宽化）。
            base = module.rstrip(".")
            for sym in symbols:
                composed = f"{base}.{sym}" if base else f"{module}{sym}"
                sym_path = ""
                sym_owner = Owner(SURFACE_UNRESOLVED, "")
                for cand in import_candidate_paths(composed, file_rel):
                    if (root / cand).is_file():
                        sym_path = cand
                        sym_owner = rules.resolve(cand)
                        break
                if not sym_path or sym_owner.surface != SURFACE_MODULE or sym_owner.id == owner.id:
                    continue
                if rules.entry_covers(sym_owner.id, sym_path) or _import_allowed(
                    rules,
                    owner.id,
                    sym_path,
                    sym_owner.id,
                    (composed, symbols, is_star),
                ):
                    target_path = ""
                    target_owner = Owner(SURFACE_UNRESOLVED, "")
                else:
                    target_path = sym_path
                    target_owner = sym_owner
                break
        if not target_path or target_owner.surface != SURFACE_MODULE:
            continue
        if target_owner.id == owner.id:
            continue
        name = (module, symbols, is_star)
        if _import_allowed(rules, owner.id, target_path, target_owner.id, name):
            continue
        if _is_conditional_import_fallback(text, module):
            # try/except 双布局回退：包路径分支已走公开 API/接缝校验，裸名
            # 分支仅是部署平铺布局的 runtime fallback。
            continue
        if symbols and not is_star:
            registered = sorted(rules.api_symbols_for(target_owner.id, target_path))
            face = f"registered symbols on this face: {registered or 'none'}"
            detail = (
                f"from {module} import {', '.join(symbols)} resolves to {target_path} "
                f"owned by {target_owner.id}; consumer {owner.id}; symbol(s) "
                f"{', '.join(symbols)} not on {target_owner.id} public API face — {face}; "
                f"no whitelist seam {owner.id}->{target_owner.id}"
            )
        else:
            detail = (
                f"import {module!r} resolves to {target_path} owned by {target_owner.id}; "
                f"source owner {owner.id}; not on target public API/entry face and no "
                f"direct_connection whitelist seam {owner.id}->{target_owner.id}"
            )
        violations.append(Violation(RULE_DIRECT_IMPORT, file_rel, detail))
    # 载荷判词双轨（step5-M3 两批并存，rebase 对平批；各自只增不改）：
    # unregistered-inline-payload-symbol（VAL-M3-001）与
    # unregistered-quoted-payload-import（VAL-M3-002）——inline 腿对符号子句
    # 全量执法（无 same-owner 豁免），quoted 腿另含裸 import 整面腿与
    # same-owner 豁免腿；同一未登记符号子句两判词双红，登记符号子句双绿。
    payload_captures = set(quoted_payload_imports(text))
    for module, symbols, is_star in inline_payload_imports(text):
        if is_star or not symbols:
            continue
        target_path = ""
        target_owner = Owner(SURFACE_UNRESOLVED, "")
        for cand in import_candidate_paths(module, file_rel):
            if (root / cand).is_file():
                target_path = cand
                target_owner = rules.resolve(cand)
                break
        if not target_path or target_owner.surface != SURFACE_MODULE:
            continue
        registered_sorted = sorted(rules.api_symbols_for(target_owner.id, target_path))
        if set(symbols) <= set(registered_sorted):
            continue
        violations.append(
            Violation(
                RULE_INLINE_PAYLOAD_SYMBOL,
                file_rel,
                f"inline python -c payload imports {', '.join(symbols)} from {module} "
                f"resolving to {target_path} owned by {target_owner.id}; workflow payload "
                f"symbol clauses must be symbol-level registered — "
                f"registered symbols on this face: {registered_sorted or 'none'} "
                "(module-level api entries, entry faces and seams do not cover payload "
                "imports)",
            )
        )
    for module, symbols, is_star in captures:
        if (module, symbols, is_star) not in payload_captures:
            continue
        target_path = ""
        target_owner = Owner(SURFACE_UNRESOLVED, "")
        for cand in import_candidate_paths(module, file_rel):
            if (root / cand).is_file():
                target_path = cand
                target_owner = rules.resolve(cand)
                break
        if not target_path or target_owner.surface != SURFACE_MODULE:
            continue
        if target_owner.id == owner.id:
            continue
        if is_star or not symbols:
            # 载荷整面形态（裸 import／import as／import *）：维持既有整面
            # 判定语义（entry 门面＋api 模块级条目照旧放行，零收紧零放宽）。
            if _import_allowed(
                rules, owner.id, target_path, target_owner.id, (module, symbols, is_star)
            ):
                continue
            detail = (
                f"python -c quoted payload import {module!r} resolves to {target_path} "
                f"owned by {target_owner.id}; source owner {owner.id}; not on target "
                f"public API/entry face and no direct_connection whitelist seam "
                f"{owner.id}->{target_owner.id}"
            )
            violations.append(Violation(RULE_QUOTED_PAYLOAD, file_rel, detail))
            continue
        # 载荷符号子句：唯一放行腿=目标文件符号级登记面（api 键 [path] 条目
        # 逐符号对平）；模块级条目/entry/seam 不放行（§3.3 收紧口径）。
        registered_sorted = sorted(rules.api_symbols_for(target_owner.id, target_path))
        if registered_sorted and set(symbols) <= set(registered_sorted):
            continue
        detail = (
            f"python -c quoted payload from {module} import {', '.join(symbols)} "
            f"resolves to {target_path} owned by {target_owner.id}; consumer "
            f"{owner.id}; payload symbol clause requires symbol-level registration "
            f"on {target_owner.id} face — registered symbols on this face: "
            f"{registered_sorted or 'none'} (module-level api entries, entry faces "
            "and seams do not cover payload symbols)"
        )
        violations.append(Violation(RULE_QUOTED_PAYLOAD, file_rel, detail))
    return violations


# 回退判定模式族（模块级一次成型；:1750 起逐调用编译收敛）：
# try 前缀固定；bare/except 按 import 顶名参数化（同名字典缓存）。
_CONDITIONAL_TRY_RE = re.compile(r"^([ \t]*)try:")
_CONDITIONAL_BARE_RES: dict[str, re.Pattern[str]] = {}
_CONDITIONAL_EXC_RES: dict[str, re.Pattern[str]] = {}


def _conditional_bare_re(bare: str) -> re.Pattern[str]:
    pat = _CONDITIONAL_BARE_RES.get(bare)
    if pat is None:
        pat = re.compile(
            rf"^[ \t]*from[ \t]+{re.escape(bare)}[ \t]+import\b"
            rf"|^[ \t]*import[ \t]+{re.escape(bare)}\b"
        )
        _CONDITIONAL_BARE_RES[bare] = pat
    return pat


def _conditional_exc_re(bare: str) -> re.Pattern[str]:
    pat = _CONDITIONAL_EXC_RES.get(bare)
    if pat is None:
        pat = re.compile(
            rf"^[ \t]*except[^:]*:[ \t]*$"
            rf"|^[ \t]*from[ \t]+infra_core\.[.0-9A-Za-z_]*{re.escape(bare)}[ \t]+import\b"
        )
        _CONDITIONAL_EXC_RES[bare] = pat
    return pat


def _is_conditional_import_fallback(text: str, name: str) -> bool:
    """裸名 import 在 try/except 双布局回退对内（例外豁免判定）。

    直接文本法（不建 AST——守卫跑在全文扫描，text 可能含非 Python 行）：
    找到该裸名 import 行，向上回溯最近的缩进 try: 前缀；途中跳过 except/
    else/elif（同一 try 链）；try: 确立后向后扫 except 子句——except 子句
    本身即达标（bare→包路径的双布局回退形态），或 except 分支内出现同一
    模块的 infra_core.* 包路径 import。包路径分支已走 API 面校验，裸名分支
    只是部署平铺布局的 runtime fallback。独立顶层裸 import 不匹配任何 try:
    前缀，照常红。
    """
    bare = name.split(".")[0]
    lines = text.splitlines()
    try_pat = _CONDITIONAL_TRY_RE
    bare_re = _conditional_bare_re(bare)
    for idx, line in enumerate(lines):
        if not bare_re.match(line):
            continue
        indent = len(line) - len(line.lstrip("\t "))
        for back in range(idx - 1, -1, -1):
            tm = try_pat.match(lines[back])
            if tm is not None:
                if len(tm.group(1)) >= indent:
                    break
                exc_re = _conditional_exc_re(bare)
                for fwd in range(back + 1, min(back + 12, len(lines))):
                    if exc_re.search(lines[fwd]):
                        return True
                    fwd_stripped = lines[fwd].strip()
                    if fwd_stripped and (len(lines[fwd]) - len(lines[fwd].lstrip("\t "))) <= len(
                        tm.group(1)
                    ):
                        break
                break
            stripped = lines[back].strip()
            if not stripped:
                continue
            lead = len(lines[back]) - len(lines[back].lstrip("\t "))
            if lead < indent:
                keyword = stripped.split()[0]
                # except/else/elif 属同一 try/except 链，跳过继续找 try:
                if keyword in {"except", "else", "elif"}:
                    continue
                break
    return False


def _consumption_lines(text: str) -> list[str]:
    """Consumption-shaped lines: execution verbs and python -m invocations."""
    lines: list[str] = []
    for line in text.splitlines():
        if _CONSUMPTION_VERB_RE.search(line) or _PY_EXEC_MODULE_RE.search(line):
            lines.append(line)
    return lines


# python -c 引号体提取双载体（step5-M3 两批并存；rebase 对平批不改语义）：
# inline（VAL-M3-001，workflow 内联面判词用）与 quoted（VAL-M3-002，全文件面
# 判词用）——同一捕获原语的两具名载体，单源化属后续对平批。
_INLINE_PAYLOAD_RE = re.compile(
    r"python3?\s+-c\s+(?P<q>['\"])(?P<body>.*?)(?P=q)",
    re.DOTALL,
)
_QUOTED_PAYLOAD_RE = re.compile(r"python3?\s+-c\s+(?P<q>['\"])(?P<body>.*?)(?P=q)", re.DOTALL)


def inline_payload_imports(text: str) -> list[tuple[str, tuple[str, ...], bool]]:
    """workflow 内联 python -c 引号体 → Import 捕获（复用 py_import_names）。

    只喂载荷体（引号内整体，import 是模块级消费）；非 Python 形态的引号体
    在 py_import_names 内部零捕获，天然无产出。
    """
    out: list[tuple[str, tuple[str, ...], bool]] = []
    for m in _INLINE_PAYLOAD_RE.finditer(text):
        out.extend(py_import_names(m.group("body")))
    return out


def quoted_payload_imports(text: str) -> list[tuple[str, tuple[str, ...], bool]]:
    """python -c 引号体载荷 → Import 捕获（复用 py_import_names 单语义）。

    载荷体（引号内整体）喂 py_import_names：纯 import 片段走整文件 AST 路径
    （复合语句/缩进/惰性 import 零漏捕）；非 Python 形态的引号体在
    py_import_names 内部零捕获，天然无产出。
    """
    out: list[tuple[str, tuple[str, ...], bool]] = []
    for m in _QUOTED_PAYLOAD_RE.finditer(text):
        out.extend(py_import_names(m.group("body")))
    return out


# ---------------------------------------------------------------------------
# 协作契约面捕获原语（schema v4 · B2）：事件/制品/状态读/本地 uses
# ---------------------------------------------------------------------------

# workflow_run 块捕获：从 `workflow_run:` 键起，到同缩进层下一个键（或缩进
# 小于块首的行）为止。YAML 块面而非全文正则——workflows: 列表只在该块内
# 捕获（workflow_call inputs 下的同名键零误捕）。
_WR_BLOCK_RE = re.compile(r"^(?P<indent>[ \t]*)workflow_run:[ \t]*$", re.M)
_YAML_KEY_RE = re.compile(r"^[ \t]*([A-Za-z_][0-9A-Za-z_-]*):")
_DISPATCH_BLOCK_RE = re.compile(r"^(?P<indent>[ \t]*)repository_dispatch:[ \t]*$", re.M)


def _yaml_block(text: str, key_re: re.Pattern[str]) -> str:
    """捕获 key_re 命中键的 YAML 块体（同缩进层下一键前终止）。"""
    m = key_re.search(text)
    if m is None:
        return ""
    indent = len(m.group("indent"))
    lines = text[m.end() :].splitlines()
    body: list[str] = []
    for line in lines:
        if not line.strip():
            body.append(line)
            continue
        stripped = line.lstrip(" \t")
        lead = len(line) - len(stripped)
        if lead <= indent and _YAML_KEY_RE.match(line):
            break
        if lead < indent:
            break
        body.append(line)
    return "\n".join(body)


_QUOTED_ITEM_RE = re.compile(r"[\"']([^\"']+)[\"']")
# dash 行捕获模式（固定不变；:1998 起逐调用编译收敛为模块级一次成型）。
_YAML_DASH_ITEM_RE = re.compile(r"^[ \t]*-[ \t]*(.+)$", re.M)


def _join_flow_block_lines(block: str) -> str:
    """把键行悬空（flow 序列 ``[`` 在后续行闭合）的块拼接成单行可解析形态。

    exception-catcher.yml:59-66 实证形态：``workflows:``（键行零值）后 flow
    序列跨行展开（``[`` 下一行起、逐项引号＋逗号、``]`` 闭合）——原解析只认
    同行 inline 与 dash 行两形态，此形态零捕获＝名单零执法。拼接只作用于
    flow 边界（首个未闭合 ``[`` 到其闭合 ``]``），块内其余行原样保留。
    """
    out: list[str] = []
    lines = block.splitlines()
    i = 0
    n = len(lines)
    while i < n:
        stripped = lines[i].strip()
        candidate = ""
        consume_from = i + 1
        if stripped.endswith("[") and stripped.count("[") > stripped.count("]"):
            # inline 首项形态（`workflows: [`）：开括号在本行尾，本行整体即起拼点。
            candidate = stripped
        elif stripped.endswith(":"):
            # 键悬空形态（`workflows:` 零值）：前视首个非空行为 flow 起头
            # （注释行跳过——键与序列之间夹行注是 workflow YAML 常态）。
            j = i + 1
            while j < n and (not lines[j].strip() or lines[j].strip().startswith("#")):
                j += 1
            if j < n:
                nxt = lines[j].strip()
                if nxt.startswith("[") and nxt.count("[") > nxt.count("]"):
                    # 开括号行可能同携首项（`[ "CI",`）：其 `[` 后余文并入首拼行。
                    first_item = nxt[1:].strip()
                    candidate = stripped + " [" + (f" {first_item}" if first_item else "")
                    consume_from = j + 1
        if not candidate:
            out.append(lines[i])
            i += 1
            continue
        joined = candidate
        j = consume_from
        while j < n:
            joined += " " + lines[j].strip()
            if joined.count("[") <= joined.count("]"):
                break
            j += 1
        out.append(joined)
        i = j + 1
    return "\n".join(out)


def _yaml_str_list_items(block: str) -> tuple[str, ...]:
    """块内 workflows:/types: 后的名字清单（inline/多行 flow/`-` 行三形态）。

    多行 flow 形态（键行悬空或 inline 首项、序列在后续行闭合）先经
    _join_flow_block_lines 拼接再解析——解析盲区即执法盲区（VAL-EVT-001
    修复：零捕获=名单零执法的假绿面收口）。
    """
    block = _join_flow_block_lines(block)
    names: list[str] = []
    m = re.search(r"^[ \t]*(?:workflows|types):[ \t]*(.+)$", block, re.M)
    if m is not None:
        inline = m.group(1).strip()
        if inline.startswith("[") and inline.endswith("]"):
            for part in inline[1:-1].split(","):
                part = part.strip()
                if not part:
                    continue
                q = _QUOTED_ITEM_RE.fullmatch(part)
                names.append(q.group(1) if q else part.strip("'\""))
                continue
        # inline 非清单形态（如 `types: completed`）：单值
        if names:
            pass
        else:
            q = _QUOTED_ITEM_RE.fullmatch(inline)
            names.append(q.group(1) if q else inline.strip("'\""))
    for lm in _YAML_DASH_ITEM_RE.finditer(block):
        item = lm.group(1).strip()
        if item in ("completed", "completed,", "requested"):
            continue
        q = _QUOTED_ITEM_RE.fullmatch(item)
        names.append(q.group(1) if q else item.strip("'\"").rstrip(","))
    return tuple(n for n in names if n and n not in ("completed",))


def wr_name(text: str) -> tuple[str, ...]:
    """workflow_run 监听名单（producer workflow display names；'*'=通配例外面）。"""
    block = _yaml_block(text, _WR_BLOCK_RE)
    if not block:
        return ()
    items = _yaml_str_list_items(block)
    return tuple(n for n in items if n)


def wr_dispatch(text: str) -> tuple[str, ...]:
    """repository_dispatch 事件名名单（types:）。"""
    block = _yaml_block(text, _DISPATCH_BLOCK_RE)
    if not block:
        return ()
    return tuple(n for n in _yaml_str_list_items(block) if n)


_ARTIFACT_USES_RE = re.compile(
    r"uses:\s*['\"]?actions/(upload|download)-artifact(?:/merge)?@['\"]?[0-9a-f]{6,}"
)
_ARTIFACT_NAME_RE = re.compile(r"^(\s*)(name|pattern):\s*(.+?)\s*$")
# `with:` 块键（行尾锚；inline `with: {...}` 真树零存活，维持 fail-loud 缺名口径）
_WITH_KEY_RE = re.compile(r"^\s*with:\s*(?:#.*)?$")


def wr_artifact_ops(text: str) -> list[tuple[str, str]]:
    """upload/download-artifact 的 name/pattern 操作对（(op, name) 序对）。

    连续结构 `uses: actions/<upload|download>-artifact@…` 后，该 step 的
    ``with:`` 块内（缩进深于 with: 键行）首个 name:/pattern: 即操作名
    （name=upload 侧、pattern=download 侧惯例，两键都收——pattern 下载与
    具名上传是同一命名契约的两端）。step 层 `name:`（显示名，adv r1 AR4b
    实测遮蔽面：uses 之后、with.name 之前的 `name: coverage-xml` 会把登记
    名误配给本操作、真 artifact 名漏判）不进判定；with: 块外 key 行即块
    终止。uses 值容忍引号包裹与 /merge 子 action 形态（adv r1 AR2/AR3）。
    """
    ops: list[tuple[str, str]] = []
    lines = text.splitlines()
    n = len(lines)
    i = 0
    while i < n:
        um = _ARTIFACT_USES_RE.search(lines[i])
        if um is None:
            i += 1
            continue
        op = um.group(1)
        uses_indent = len(lines[i]) - len(lines[i].lstrip(" \t"))
        name_val = ""
        with_indent: int | None = None
        j = i + 1
        while j < n:
            line = lines[j]
            if not line.strip():
                j += 1
                continue
            indent = len(line) - len(line.lstrip(" \t"))
            if with_indent is None:
                if indent < uses_indent:
                    break  # 上级 key（step/job 边界）→ 本操作无名
                if indent == uses_indent and line.lstrip().startswith("- "):
                    # 同级下一 dash 项＝下一 step（adv r2 §4 收口）：本操作
                    # 到此为止，主游标从该行继续（不吞下一 step 的 uses）。
                    break
                if _WITH_KEY_RE.match(line) is not None:
                    # `with:` 键与 `uses:` 同 step（缩进相等为常态，
                    # qa.yml:136-137；判例锁更深缩进变体同锚定）。
                    with_indent = indent
                j += 1
                continue
            if indent <= with_indent:
                break  # with: 块闭合（同级 key 或更浅）
            nm = _ARTIFACT_NAME_RE.match(line)
            if nm is not None:
                name_val = nm.group(3).strip().strip("'\"")
                break
            j += 1
        ops.append((op, name_val if name_val else "<unnameed-artifact-step>"))
        # 主游标推进：with 块闭合并未消费下一 step 起始行时从 j 继续；下一
        # dash step 已被 break 消费（j 指向它）时同样从 j 继续——两个 artifact
        # step 连续写法的第二个不再被跳过（adv r2 §4 收口）。
        i = j
    return ops


_LOCAL_USES_RE = re.compile(r"uses:\s*['\"]?(\./[^\s'\"]+?)['\"]?\s*(?=[,}\]#]|$)", re.M)


def wr_local_uses(text: str) -> list[str]:
    """本地 uses: 目标（./ 前缀；远端 owner/repo@ref 与 docker:// 不捕获）。

    值容忍引号包裹（adv r1 LU1/LU2 绕行收口）；终止前瞻接受行尾、注释、
    flow 分隔符（``,``/``}``/``]``）——flow 映射写法
    ``{ uses: ./x, with: {...} }`` 同样捕获（adv r2 §5 收口）。
    """
    return [m.group(1) for m in _LOCAL_USES_RE.finditer(text)]


# 状态读形态（文本扫描口径，VAL-STAT-001）：特定模块管辖状态树路径字面 ＋
# 读动词（Path().read_*／open(／fh.read／tomllib.load／yaml.safe_load／
# json.load）同线或紧邻线。观测形态（散文/注释提及、配置清单、-f 存在性）
# 不捕获——动态不可判定形态归 probes/probe_classification 登记，不虚称覆盖。
_STATE_READ_PATHS: tuple[str, ...] = (
    ".evolution/config.yml",
    ".evolution/mirrors.toml",
)
_STATE_READ_TOKEN_RE = re.compile(
    r"(?<![\w./-])(" + "|".join(re.escape(p) for p in _STATE_READ_PATHS) + r")(?![\w-])"
)
_STATE_READ_VERB_RE = re.compile(
    r"\.read_text\(|\.read_bytes\(|\.open\(|open\(|\bgetattr\b|\bf\.read\b|"
    r"tomllib\.load|yaml\.safe_load|json\.load|read\(\)"
)
_STATE_READ_LINE_SPAN = 2


def wr_state_reads(text: str) -> list[tuple[str, str]]:
    """状态树路径字面＋读动词邻接对（(path, read_line) 序对；跨行窗口=2）。"""
    lines = text.splitlines()
    found: list[tuple[str, str]] = []
    seen: set[tuple[str, int]] = set()
    for i, line in enumerate(lines):
        pm = _STATE_READ_TOKEN_RE.search(line)
        if pm is None:
            continue
        window = "\n".join(lines[max(0, i - 1) : i + _STATE_READ_LINE_SPAN])
        if _STATE_READ_VERB_RE.search(window):
            key = (pm.group(1), i)
            if key not in seen:
                seen.add(key)
                found.append((pm.group(1), line.strip()))
    return found


def _mixed_change_violation(changes: list[Change], report: Report) -> None:
    """混合变更守卫（B3 · mixed-registry-change；判词只增）。

    变更集分面：登记/守卫面＝REGISTRY_FACE_FILES 词表（两 TOML＋守卫本体＋
    fix-has-test 守卫＋ci.yml guards 载体）；功能面＝其余任何变更。双面同现
    且变更集未携带显式声明标记（REGISTRY_CHANGE_DECLARATION 注释行）→ 红；
    声明在场 → 绿且输出留痕（声明行回显进判词备注由 --changes 输出面承接——
    留痕落 violation-free 通道：report.human() 的 clean 行不做装饰，声明留痕
    走 _changes_declaration_notes 附着的 stdout 注释行）。纯单面变更零产出。
    """
    registry_faces = sorted(
        {
            ch.path
            for ch in changes
            if ch.path in REGISTRY_FACE_FILES or ch.old_path in REGISTRY_FACE_FILES
        }
    )
    function_faces = sorted({ch.path for ch in changes if ch.path not in REGISTRY_FACE_FILES})
    if not registry_faces or not function_faces:
        return
    if _changes_declaration_notes():
        return
    report.violations.append(
        Violation(
            RULE_MIXED,
            ", ".join(registry_faces[:3]) + ("…" if len(registry_faces) > 3 else ""),
            f"changeset mixes registry/guard faces ({', '.join(registry_faces)}) with "
            f"functional faces ({', '.join(function_faces[:3])}"
            + ("…" if len(function_faces) > 3 else "")
            + "); changing the wall itself requires an explicit declaration marker "
            f"'# {REGISTRY_CHANGE_DECLARATION}' on a line of the changeset file — "
            "ordinary functional changes must not silently self-authorize registry edits",
        )
    )


# --changes 装载通道向本模块传递「变更集文件是否带声明标记」的会话态（CLI 入口
# 装载时置位；库调用方默认 None＝未声明）。模块级单值：守卫单次进程单变更集，
# 与 --changes 单文件输入形态一一对应。
_changes_declaration_flag: bool | None = None


def _changes_declaration_notes() -> bool:
    return bool(_changes_declaration_flag)


def _scan_changes_text_for_declaration(text: str) -> bool:
    """变更集原始文本 → 是否携带登记变更声明标记行（行首空白容忍）。"""
    return any(
        line.strip().startswith("#") and REGISTRY_CHANGE_DECLARATION in line
        for line in text.splitlines()
    )


def _path_anchor_violations(
    rules: Rules, root: Path, file_rel: str, owner: Owner, text: str
) -> list[Violation]:
    violations: list[Violation] = []
    anchor_owners = rules._anchor_owners
    for line in _consumption_lines(text):
        for prefix, mid in rules.module_paths:
            if prefix.endswith("/") or prefix == file_rel:
                continue
            pattern = _ANCHOR_BOUNDARY_PATTERNS.get(prefix)
            if pattern is None:
                # 固定登记前缀集合的锚定模式进程内一次成型（判词形态零变化：
                # 同一模式串构造，逐组合 re.compile 收敛为逐前缀预编译——
                # 判词契约变更属 BEV-02 门口项，本缓存面不触及）。
                pattern = re.compile(
                    _PATH_ANCHOR_BOUNDARY_BEFORE.pattern
                    + re.escape(prefix)
                    + _PATH_ANCHOR_BOUNDARY_AFTER.pattern
                )
                _ANCHOR_BOUNDARY_PATTERNS[prefix] = pattern
            # 精确快路径：锚定模式的字面段即 re.escape(prefix)——行内不含该
            # 字面子串时模式必不匹配（re.escape 为逐字面转义，无跨字符组合），
            # 免一次正则 search；判定语义与直接 search 逐字等价。
            if prefix not in line:
                continue
            if not pattern.search(line):
                continue
            target_owner = anchor_owners.get(prefix)
            if target_owner is None:
                target_owner = rules.resolve(prefix)
                anchor_owners[prefix] = target_owner
            if target_owner.surface == SURFACE_MODULE:
                if target_owner.id == owner.id:
                    continue
                if rules.entry_covers(target_owner.id, prefix):
                    continue
                if rules.seam_allows(owner.id, target_owner.id):
                    continue
                violations.append(
                    Violation(
                        RULE_PATH_ANCHOR,
                        file_rel,
                        f"consumes {prefix} owned by {target_owner.id} from {owner.id}; "
                        f"target path is not a registered entry of {target_owner.id} and no "
                        f"whitelist seam {owner.id}->{target_owner.id}: {line.strip()}",
                    )
                )
    return violations


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------


@dataclass
class Report:
    mode: str
    root: str
    files_scanned: int = 0
    references_scanned: int = 0
    resolved_module: int = 0
    resolved_syszone: int = 0
    unresolved: int = 0
    seam_ids: list[str] = field(default_factory=list)
    violations: list[Violation] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.violations and self.unresolved == 0

    def human(self) -> str:
        lines = [
            f"mode={self.mode} root={self.root} files={self.files_scanned} "
            f"refs_scanned={self.references_scanned} "
            f"resolved(module={self.resolved_module} syszone={self.resolved_syszone} "
            f"unresolved={self.unresolved}) violations={len(self.violations)}"
        ]
        for v in self.violations:
            lines.append(f"RED {v.rule}: {v.file}: {v.detail}")
        if _changes_declaration_notes():
            # 声明留痕（VAL-GUARD-001 绿腿）：显式声明过的登记面变更在输出面
            # 记录一行，审计可查——「过且留痕」三态判例的留痕腿。
            lines.append(
                f"NOTE wall-registry-change declaration present ({REGISTRY_CHANGE_DECLARATION})"
            )
        lines.append("clean" if self.clean else "RED")
        return "\n".join(lines)

    def as_json(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "root": self.root,
            "files_scanned": self.files_scanned,
            "references_scanned": self.references_scanned,
            "resolved": {
                "module": self.resolved_module,
                "syszone": self.resolved_syszone,
                "unresolved": self.unresolved,
            },
            "seams": self.seam_ids,
            "violations": [
                {"rule": v.rule, "file": v.file, "detail": v.detail} for v in self.violations
            ],
            "clean": self.clean,
        }


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise EnvironmentError_(f"unreadable file {path}: {exc}") from exc


def find_tracked(root: Path) -> list[str]:
    try:
        out = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise EnvironmentError_(f"git ls-files failed under {root}: {exc}") from exc
    files = [p.decode("utf-8", "surrogateescape") for p in out.split(b"\0") if p]
    if not files:
        raise EnvironmentError_(f"git ls-files returned no files under {root} (empty index?)")
    return files


def evaluate_full_repo(rules: Rules, root: Path) -> Report:
    files = find_tracked(root)
    report = Report(mode="full-repo", root=str(root), seam_ids=[s.id for s in rules.seams])
    report.files_scanned = len(files)
    for rel in files:
        owner = rules.resolve(rel)
        if owner.surface == SURFACE_MODULE:
            report.resolved_module += 1
        elif owner.surface == SURFACE_SYSZONE:
            report.resolved_syszone += 1
        else:
            report.unresolved += 1
            report.violations.append(
                Violation(RULE_UNREGISTERED, rel, "file resolves to no module path or system zone")
            )
        if rel.endswith(tuple(SCAN_EXTENSIONS)) and (root / rel).is_file():
            report.references_scanned += 1
            report.violations.extend(
                reference_violations(rules, root, rel, owner, _read_text(root / rel))
            )
    return report


def evaluate_changeset(rules: Rules, root: Path, changes: list[Change]) -> Report:
    report = Report(mode="changes", root=str(root), seam_ids=[s.id for s in rules.seams])

    for ch in changes:
        if ch.status == "R":
            old_owner = rules.resolve(ch.old_path)
            new_owner = rules.resolve(ch.path)
            report.files_scanned += 1
            if old_owner != new_owner:
                report.violations.append(
                    Violation(
                        RULE_BOUNDARY,
                        ch.path,
                        f"rename moves ownership "
                        f"{old_owner.surface}:{old_owner.id or 'unresolved'} -> "
                        f"{new_owner.surface}:{new_owner.id or 'unresolved'} "
                        f"({ch.old_path} -> {ch.path})",
                    )
                )
                continue
            # 同归属 rename 与新增文件同口径：新路径必须可解析。
            if new_owner.surface == SURFACE_UNRESOLVED:
                report.violations.append(
                    Violation(
                        RULE_UNREGISTERED, ch.path, "renamed file resolves to no registered owner"
                    )
                )

    for ch in changes:
        if ch.status == "A" and rules.resolve(ch.path).surface == SURFACE_UNRESOLVED:
            report.files_scanned += 1
            report.violations.append(
                Violation(
                    RULE_UNREGISTERED, ch.path, "new file resolves to no module path or system zone"
                )
            )

    # 混合变更守卫（B3 · VAL-GUARD-001）：变更集同时触及登记/守卫面与功能面
    # 而变更集文件未带显式声明标记 → 红。与 check_fix_has_test 同模式（声明
    # =文件内注释行，机器判定）；纯单面变更不受影响。
    _mixed_change_violation(changes, report)

    ref_files = [ch.path for ch in changes if ch.status in {"A", "M", "R"}]
    seen: set[str] = set()
    for rel in ref_files:
        if rel in seen or not rel.endswith(tuple(SCAN_EXTENSIONS)):
            continue
        seen.add(rel)
        path = root / rel
        if not path.is_file():
            continue
        report.files_scanned += 1
        report.references_scanned += 1
        report.violations.extend(
            reference_violations(rules, root, rel, rules.resolve(rel), _read_text(path))
        )
    return report


def evaluate_references(rules: Rules, root: Path, refs: list[str]) -> Report:
    report = Report(mode="references", root=str(root), seam_ids=[s.id for s in rules.seams])
    missing = [rel for rel in refs if not (root / rel).is_file()]
    if missing:
        raise EnvironmentError_(f"--references paths not found in tree: {missing}")
    report.files_scanned = len(refs)
    for rel in refs:
        if not rel.endswith(tuple(SCAN_EXTENSIONS)):
            continue
        report.references_scanned += 1
        report.violations.extend(
            reference_violations(rules, root, rel, rules.resolve(rel), _read_text(root / rel))
        )
    return report


# ---------------------------------------------------------------------------
# --impact 模式（B1 · VAL-SYM-005；scrutiny r1 扩展四面推导）：登记推导的受影响消费方清单
# ---------------------------------------------------------------------------


def _impact_target_module(rules: Rules, target: str) -> str:
    """模块 id 或登记路径 → 模块 id（未知目标 fail-loud，不静默空绿）。"""
    if target in rules.module_ids:
        return target
    resolved = rules.resolve(target)
    if resolved.surface == SURFACE_MODULE:
        return resolved.id
    raise EnvironmentError_(
        f"--impact target resolves to no module: {target!r} (use a module id or a registered path)"
    )


def _consumers_of_module(rules: Rules, target_mod: str) -> list[dict[str, Any]]:
    """从登记面推导 target_mod 的全部消费方（逐条带依据，零硬编码）。

    四面推导（VAL-SYM-005 四面来源；B1 时仅 api/entry 两面，scrutiny r1 扩展
    events/artifacts/state_reads 面）：

    - api 面：模块级条目按点分名→候选文件路径展开（与执法同源
      import_candidate_paths）；符号级条目按 [path] 表取登记路径。消费方
      从全仓 tracked 文件的 import 捕获推导（py_import_names 解析命中
      provider 登记路径的文件）。
    - entry 面：门路径进 provider 面（import 消费推导；path-anchor/本地
      uses/缝消费方不在本推导面——adv r2 诚实化备注，未实现面不虚称）。
    - events 面：消费方模块 events_consumed 的名单项（或目标模块管辖
      workflow 的 display name/repository_dispatch 事件名）命中 → 该消费方
      记一条 event capability（载体=目标模块登记的工作流路径）。
    - artifacts 面：消费方登记 download pattern 与目标模块登记 upload 名
      fnmatch 命中 → artifact capability（回溯生产登记条目）。
    - state_reads 面：消费方登记读路径归属目标模块 → state-read capability。
    """
    provider_faces: dict[str, str] = {}
    for api_item in rules.apis.get(target_mod, ()):
        if isinstance(api_item, str):
            if "/" in api_item:
                provider_faces.setdefault(api_item, "module-level api")
            else:
                for cand in import_candidate_paths(api_item, "x.py"):
                    if (_impact_tree_root / cand).is_file():
                        provider_faces.setdefault(cand, "module-level api")
        else:
            for path in api_item:
                provider_faces.setdefault(path, "symbols-level api")

    for entry in rules.entries.get(target_mod, frozenset()):
        if entry.endswith("/"):
            continue
        provider_faces.setdefault(entry, "entry (execution/import face)")

    # 目标模块事件生产词表（events 面推导核）：管辖工作流 display name ＋
    # events_produced 登记（dispatch 链提供方侧——M-HOOK→M-CAP 同源）。消费方
    # 名单（events_consumed）命中这里＝消费目标模块的事件生产面；消费方自己
    # 的消费名单不进词表（CI/QA 双消费不构成模块间事件依赖）。
    target_workflow_names: set[str] = set()
    workflows_dir = _impact_tree_root / ".github" / "workflows"
    if workflows_dir.is_dir():
        mrows_owner_paths: list[str] = []
        modules_doc = _load_toml_cached(_impact_tree_root / MODULES_TOML)
        for row in modules_doc.get("module", []):
            if isinstance(row, dict) and row.get("id") == target_mod:
                mrows_owner_paths = [p for p in row.get("paths", []) if isinstance(p, str)]
                break
        if mrows_owner_paths:
            for path in sorted(workflows_dir.glob("*.y*ml")):
                rel = path.relative_to(_impact_tree_root).as_posix()
                if not any(
                    (p.endswith("/") and rel.startswith(p)) or p == rel for p in mrows_owner_paths
                ):
                    continue
                m = re.search(
                    r"^name:\s*(.+?)\s*$",
                    _read_text_cached(path),
                    re.M,
                )
                if m:
                    target_workflow_names.add(m.group(1).strip().strip("'\""))
    try:
        caps_doc = _load_toml_cached(_impact_tree_root / CAPABILITIES_TOML)
    except EnvironmentError_:
        caps_doc = {}
    target_produced = caps_doc.get("module", {}).get(target_mod, {}).get("events_produced", [])
    if isinstance(target_produced, list):
        target_workflow_names.update(n for n in target_produced if isinstance(n, str))

    consumers: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}

    def _add(consumer_id: str, cap: dict[str, Any]) -> None:
        key = (cap["kind"], cap.get("path") or cap.get("name") or cap.get("pattern") or "")
        consumers.setdefault(consumer_id, {})[key] = cap

    for rel in _find_tracked_once(_impact_tree_root):
        owner = rules.resolve(rel)
        if owner.surface != SURFACE_MODULE or owner.id == target_mod:
            continue
        if not rel.endswith(tuple(SCAN_EXTENSIONS)):
            continue
        text = _read_text_cached(_impact_tree_root / rel)
        for module, symbols, _is_star in py_import_names(text):
            for cand in import_candidate_paths(module, rel):
                if cand in provider_faces and (_impact_tree_root / cand).is_file():
                    _add(
                        owner.id,
                        {"kind": "api", "path": cand, "face": provider_faces[cand]},
                    )
                    break

    # events 面（登记推导，零扫描）：消费方 events_consumed 命中目标词表。
    # capability 去重键带 name（登记名是事件边身份——同载体的两个登记名是
    # 两条协作边；_add 的 dict 键在此用 name，path 只作展示字段）。
    for consumer_id, registered in rules.events.items():
        if consumer_id == target_mod:
            continue
        hit = sorted(n for n in registered if n in target_workflow_names)
        if not hit:
            continue
        for name in hit:
            cap = {
                "kind": "event",
                "name": name,
                "path": _impact_event_carrier(_impact_tree_root, consumer_id, name),
                "face": "events_consumed (workflow_run/repository_dispatch producer)",
            }
            consumers.setdefault(consumer_id, {})[("event", name)] = cap

    # artifacts 面：消费方 download pattern × 目标模块 upload 名（fnmatch 对平）。
    import fnmatch

    producer_rows = _impact_artifact_rows(_impact_tree_root, target_mod)
    if producer_rows:
        for consumer_id, patterns in rules.artifacts.items():
            if consumer_id == target_mod:
                continue
            for row in producer_rows:
                if any(fnmatch.fnmatch(row["name"], pat) for pat in patterns):
                    _add(
                        consumer_id,
                        {
                            "kind": "artifact",
                            "pattern": row["name"],
                            "path": row["path"],
                            "face": "artifacts (download pattern ↔ producer upload name)",
                        },
                    )

    # state_reads 面：登记读路径归属目标模块（owner 解析走登记正本）。
    for consumer_id, reads in rules.state_reads.items():
        if consumer_id == target_mod:
            continue
        for read_path in sorted(reads):
            provider = _owner_of_path(_impact_tree_root, read_path)
            if provider == target_mod:
                _add(
                    consumer_id,
                    {
                        "kind": "state-read",
                        "path": read_path,
                        "face": "state_reads (cross-module state tree read)",
                    },
                )

    rows: list[dict[str, Any]] = []
    for consumer_id in sorted(consumers):
        rows.append(
            {
                "module": consumer_id,
                "capabilities": sorted(
                    consumers[consumer_id].values(),
                    key=lambda c: (c["kind"], str(c.get("path", ""))),
                ),
            }
        )
    return rows


def _impact_event_carrier(root: Path, consumer_mod: str, event_name: str) -> str:
    """event capability 载体＝消费方模块真实监听该事件的 workflow 文件。

    解析口径（r4 user-testing 裁定，旧启发式回溯失真废除）：在消费方模块
    modules.toml 在册的 workflow 文件中，找触发段（workflow_run 名单或
    repository_dispatch types）**字面含该登记名**的文件；多个命中取排序首
    （确定性）。消费方在册文件零字面命中（登记 dormant——消费经编排链
    中介，如 M-DAR 的 CI 名单无在仓监听段）→ ""：锚不悬空也不指到无关
    文件（旧口径会把 M-CAP 的 "Droid Task Executor" 边锚到 droid-task.yml
    ——被触发的 dispatcher 非监听者，消费方 M-MERGE 实监听在
    exception-catcher.yml；把 M-TIERS 全部 producer 恒锚 ci.yml）。
    """
    try:
        modules_doc = _load_toml_cached(root / MODULES_TOML)
    except EnvironmentError_:
        modules_doc = {}
    owned: list[str] = []
    for row in modules_doc.get("module", []):
        if isinstance(row, dict) and row.get("id") == consumer_mod:
            owned = [
                p
                for p in row.get("paths", [])
                if isinstance(p, str) and p.startswith(".github/workflows/")
            ]
            break
    hits: list[str] = []
    for rel in owned:
        path = root / rel
        if not path.is_file():
            continue
        text = _read_text_cached(path)
        if event_name in wr_name(text) or event_name in wr_dispatch(text):
            hits.append(rel)
    return sorted(hits)[0] if hits else ""


def _impact_artifact_rows(root: Path, target_mod: str) -> list[dict[str, str]]:
    """目标模块 artifacts 登记条目（name/path 投影；upload 侧命名契约源）。"""
    try:
        caps_doc = _load_toml_cached(root / CAPABILITIES_TOML)
    except EnvironmentError_:
        return []
    cap = caps_doc.get("module", {}).get(target_mod, {})
    rows: list[dict[str, str]] = []
    for row in cap.get("artifacts", []) or []:
        if isinstance(row, dict) and isinstance(row.get("name"), str):
            rows.append({"name": row["name"], "path": str(row.get("path", ""))})
    return rows


_impact_tree_root = Path(".")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _repo_root(probe_root: str | None) -> Path:
    if probe_root:
        return Path(probe_root).resolve()
    try:
        out = subprocess.check_output(["git", "rev-parse", "--show-toplevel"])
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise EnvironmentError_("not inside a git repository and no --probe-root given") from exc
    return Path(out.decode().strip())


def _parse_reference_list(spec: str) -> list[str]:
    if spec.startswith("@"):
        path = Path(spec[1:])
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise EnvironmentError_(f"--references file unreadable: {path}: {exc}") from exc
        refs = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    else:
        refs = [item.strip() for item in spec.split(",") if item.strip()]
    if not refs:
        raise EnvironmentError_("--references resolved to an empty path list")
    return refs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Module wall guard (ownership + cross-module references)"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--full-repo", action="store_true", help="scan every tracked file")
    mode.add_argument(
        "--changes", metavar="FILE", help="changeset mode: git name-status lines ('-' = stdin)"
    )
    mode.add_argument(
        "--references", metavar="LIST", help="reference scan on comma-separated paths or @FILE"
    )
    mode.add_argument(
        "--impact",
        metavar="TARGET",
        help="registered-consumer impact list for a module id or registered path (JSON)",
    )
    parser.add_argument(
        "--probe-root", metavar="DIR", help="operate on this tree (default: enclosing repo)"
    )
    parser.add_argument("--json", action="store_true", help="machine-readable JSON summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = _repo_root(args.probe_root)
        rules = load_rules(root)
        if args.impact:
            target_mod = _impact_target_module(rules, args.impact)
            global _impact_tree_root
            _impact_tree_root = root
            payload = {
                "mode": "impact",
                "root": str(root),
                "target": target_mod,
                "consumers": _consumers_of_module(rules, target_mod),
            }
            print(json.dumps(payload, ensure_ascii=False))
            return 0
        if args.full_repo:
            report = evaluate_full_repo(rules, root)
        elif args.changes:
            text = sys.stdin.read() if args.changes == "-" else _read_text(Path(args.changes))
            global _changes_declaration_flag
            # 声明标记只从「真文件」输入读取（stdin 形态同样支持——文本即变更
            # 集本身）；库调用方未置位时默认按未声明执法（fail-closed）。
            if _changes_declaration_flag is None:
                _changes_declaration_flag = _scan_changes_text_for_declaration(text)
            report = evaluate_changeset(rules, root, parse_changes(text))
        else:
            report = evaluate_references(rules, root, _parse_reference_list(args.references or ""))
    except EnvironmentError_ as exc:
        print(f"ENV-ERROR: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(report.as_json(), ensure_ascii=False) if args.json else report.human())
    return 0 if report.clean else 1


if __name__ == "__main__":
    sys.exit(main())
