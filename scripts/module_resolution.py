#!/usr/bin/env python3
"""Module ownership resolver — single shared implementation (B3 single-sourcing).

One resolver for the modules.toml longest-prefix ownership contract, consumed by
the wall guard (scripts/check_module_wall.py) and the fingerprint tool
(scripts/hardening_baseline.py). The contract:

* paths entries ending with "/" are directory prefixes (startswith match);
  everything else is an exact file match;
* the longest matching prefix wins;
* equal-length ties go to the earlier-declared module (declaration order in
  modules.toml wins — chosen tie-break, locked by contract tests; the real
  registry has no collisions so both historical orderings agreed, and this
  face now states the rule explicitly);
* no match → None (unregistered).

Dual failure policy (per-face wrapper responsibility): the guard keeps its
fail-loud behavior (missing/malformed registry = exit 2); M-PUB's
publish_findings.resolve_owning_module keeps its None-degradation behavior
("missing ownership face must not create holds") via ``resolve_delegating`` —
switched to this module after user approval (2026-11-24), retiring the
pending_exceptions entry ``mpub-resolver-single-source``.

stdlib-only (same discipline as the guard): tomllib is NOT imported here —
callers parse modules.toml themselves and hand over the [[module]] rows, so
this module stays parseable in any context (workflow heredocs, aggregated
copies, tests) without re-reading the file.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

MODULES_TOML_REL = "docs/specs/modules.toml"

# (prefix, module_id) 声明顺序表：解析只依赖序列语义（先登记者胜的平手裁决
# 按列表序），list[tuple] 是最小可序列化载体。
OwnershipTable = list[tuple[str, str]]


def build_table(module_rows: list[dict[str, Any]]) -> OwnershipTable:
    """modules.toml [[module]] rows → 声明顺序 (prefix, module_id) 表。

    行缺 id/paths 时 ValueError（调用方决定 fail-loud 语义）；prefix 非字符串
    同样拒绝——脏登记不在解析器里静默降级。
    """
    table: OwnershipTable = []
    for row in module_rows:
        module_id = row.get("id")
        paths = row.get("paths")
        if not isinstance(module_id, str) or not module_id:
            raise ValueError(f"module row without id: {row!r}")
        if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
            raise ValueError(f"module {module_id} paths must be a list of strings")
        for prefix in paths:
            table.append((prefix, module_id))
    return table


def resolve(path: str, table: OwnershipTable) -> str | None:
    """文件路径 → 归属模块 id（最长前缀；同长平手取先登记者）；未命中 None。

    目录前缀（以 ``/`` 结尾）按 startswith、其余按精确相等——与 modules.toml
    头注口径逐字一致。
    """
    best_len = -1
    best_id: str | None = None
    for prefix, module_id in table:
        hit = path.startswith(prefix) if prefix.endswith("/") else path == prefix
        if hit and len(prefix) > best_len:
            best_len = len(prefix)
            best_id = module_id
    return best_id


def load_and_resolve(path: str, modules_toml_rows: list[dict[str, Any]]) -> str | None:
    """便捷面：build_table + resolve 一步（调用方已持有解析后 rows 时免走）。"""
    return resolve(path, build_table(modules_toml_rows))


def resolve_delegating(path: str, modules_toml: Path | str) -> str | None:
    """modules.toml 文件路径 → 归属模块 id；任何故障 → None（发布侧降级语义）。

    M-PUB publish_findings.resolve_owning_module 的委托壳（单源化切换面）：
    读取/解析/建表故障（文件缺失、OSError、tomllib ValueError、build_table
    ValueError）一律收口 None——「归属面缺失不得制造扣押」。判定本身零逻辑
    （全委托 resolve/build_table）；故障边界归属 wrapper 责任（模块 docstring
    双故障策略节）。
    """
    try:
        import tomllib

        data = tomllib.loads(Path(modules_toml).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        return resolve(path, build_table(data.get("module", [])))
    except ValueError:
        return None
