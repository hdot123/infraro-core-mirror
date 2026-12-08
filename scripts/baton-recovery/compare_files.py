#!/usr/bin/env python3
"""第十阶段 · files payload 对平比较器（施工期用法，规划期零执行）。

对平口径：只比较两快照的 `files` 数组（{path: sha256} 映射），不比较
`frozen_at` / `baseline_commit` / `baseline_commit_short` / `self_sha256` /
`generation_command` / `generation_note` / `sha256_of_files_payload` 等随提交
变化的元数据字段——施工后提交时戳与 commit hash 必变，整文件字节比较恒失败。

用法:
    python3 compare_files.py <baseline.json> <after.json> [--allowed-changes <exceptions.json>]

退出码:
    0  未变面 path+sha256 全等；删除面恰为批准清单 approved_deleted 所列；
       变更面恰为批准清单 approved_changed 所列，且每项 expected_after 与实测一致。
    1  任一未变面不符 / 差异未列例外 / 例外未获批 / expected_after 不符。
    2  参数或 JSON 结构错误（不视为对平失败）。

例外清单 approved-exceptions.json 结构（逐批准单元独立行，期望状态字段由批准包填写）:
    {"approved_deleted":[{"path":..., "unit":"D-XX", "expected_after":"absent"}],
     "approved_changed":[{"path":..., "unit":"D-XX",
                          "expected_after":"<sha256 or 变更（保留段）>"}],
     "external_faces":[...]}
`expected_after` 为 null / 空串 / 省略时视为「待批准包填写」，即未知态：该条目
一律判 FAIL（待裁不预决，不得由清单自行预填终态）。
"""

import argparse
import json
import sys
from typing import Any, TypeGuard


def _files(path: str) -> dict[str, str]:
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    if not isinstance(doc, dict) or not isinstance(doc.get("files"), list):
        raise ValueError(f"{path}: 缺 files 数组")
    out: dict[str, str] = {}
    for row in doc["files"]:
        if not isinstance(row, dict) or "path" not in row or "sha256" not in row:
            raise ValueError(f"{path}: files 行缺 path/sha256")
        out[row["path"]] = row["sha256"]
    return out


def _filled(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and value.strip() != ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("baseline")
    ap.add_argument("after")
    ap.add_argument("--allowed-changes")
    args = ap.parse_args(argv)
    try:
        base = _files(args.baseline)
        after = _files(args.after)
        exc: dict[str, Any] = {}
        if args.allowed_changes:
            with open(args.allowed_changes, encoding="utf-8") as fh:
                exc = json.load(fh)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"ERR: {e}", file=sys.stderr)
        return 2

    # 键型 Any：清单行缺 path 键时以 None 为键保留（后续 UNAPPROVED 判定需逐行报出，
    # 不得静默滤除——与原件语义逐字节一致）
    deleted: dict[Any, dict[str, Any]] = {
        r.get("path"): r for r in exc.get("approved_deleted", []) if isinstance(r, dict)
    }
    changed: dict[Any, dict[str, Any]] = {
        r.get("path"): r for r in exc.get("approved_changed", []) if isinstance(r, dict)
    }
    problems: list[str] = []

    # 1. 未变面：path+sha256 全等
    for path, sha in base.items():
        if path in deleted or path in changed:
            continue
        if path not in after:
            problems.append(f"UNKNOWN_REMOVAL {path}（未列 approved_deleted）")
        elif after[path] != sha:
            problems.append(f"UNKNOWN_CHANGE {path}（未列 approved_changed）")

    # 2. 批准删除面：清单每行须有批准单元与已填 expected_after=absent，且施工后零命中
    for path, row in deleted.items():
        if not _filled(row.get("unit")):
            problems.append(f"UNAPPROVED {path}: unit 未填")
        if row.get("expected_after") != "absent":
            problems.append(
                f"UNFILLED_EXPECTED {path}: expected_after 未填为 absent（待批准包填写）"
            )
        if path in after:
            problems.append(f"STILL_PRESENT {path}: 批准删除面仍在 files 数组")

    # 3. 批准变更面（保留段等）：须有批准单元、已填 expected_after，且实测与期望一致
    for path, row in changed.items():
        if not _filled(row.get("unit")):
            problems.append(f"UNAPPROVED {path}: unit 未填")
        if not _filled(row.get("expected_after")):
            problems.append(f"UNFILLED_EXPECTED {path}: expected_after 待批准包填写")
        elif path not in after:
            problems.append(f"MISSING_CHANGED {path}: 批准变更面施工后不存在")
        elif after[path] != row["expected_after"]:
            problems.append(
                f"SHA_MISMATCH {path}: 实测 {after[path]} != 批准包期望 {row['expected_after']}"
            )

    # 4. 施工后新增面（基线无）一律视为未批准差异
    for path in after:
        if path not in base:
            problems.append(f"UNKNOWN_ADDITION {path}（未列 approved_changed）")

    if problems:
        print("RED files payload 对平失败:")
        for item in problems:
            print("  - " + item)
        return 1
    unchanged = len(set(base) - set(deleted) - set(changed))
    print(
        f"GREEN files payload 对平: 未变面 {unchanged} 件全等；"
        f"批准删除 {len(deleted)} 件；批准变更 {len(changed)} 件"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
