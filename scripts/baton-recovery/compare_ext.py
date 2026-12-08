#!/usr/bin/env python3
"""第十阶段 · 仓外宿主面（external_faces）对平比较器（施工期用法，规划期零执行）。

口径：3 件 host-file（repositories.yml / hooks.json / poll-releases plist），2 件 non-file-face；
施工后现场只做只读 SHA／存在性重测，不构造派发帧。元数据字段不参与比较。

approved-deleted 分支（r3 新增，r4 M4 收紧，镜像 compare_files.py 删除面口径）：
面列于 exceptions.external_faces_deleted、expected_after 字面等于 "absent"、且实测 absent
（after 行不存在或其 sha256=null）＝GREEN；expected_after 省略/空串/null/乱填四形一律
RED UNFILLED_EXPECTED（禁止 fail-open）；未列例外而 absent＝RED UNKNOWN_REMOVAL；
列例外但实测仍在＝RED STILL_PRESENT。这样 D-01 删 hooks.json 宿主文件、D-02 删
poll-releases plist 后本比较器仍可判绿，且不完整批准包无法通过。

用法:
    python3 compare_ext.py <baseline.json> <after.json> [--allowed-changes <exceptions.json>]

例外清单结构（批准包填写，期望状态不预决）:
    {"external_faces_deleted": [{"path": "...", "unit": "D-XX", "expected_after": "absent"}],
     "external_faces_changed": [{"path": "...", "unit": "D-XX", "expected_after": "<sha256>"}]}

退出码:
    0  未列例外的 host-file sha256 逐字相等；批准删除面实测 absent；
       批准变更面 expected_after 与实测一致；non-file-face 的 sha256 仍为 null。
    1  不符 / 删除或变更未列例外 / 例外未获批 / expected_after 未填。
    2  参数或结构错误。
"""

import argparse
import json
import sys
from typing import Any, TypeGuard


def _faces(path: str) -> dict[str, dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    if not isinstance(doc, dict) or not isinstance(doc.get("external_faces"), list):
        raise ValueError(f"{path}: 缺 external_faces 数组")
    out: dict[str, dict[str, Any]] = {}
    for row in doc["external_faces"]:
        if not isinstance(row, dict) or "path" not in row:
            raise ValueError(f"{path}: external_faces 行缺 path")
        out[row["path"]] = row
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
        base = _faces(args.baseline)
        after = _faces(args.after)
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
        r.get("path"): r for r in (exc.get("external_faces_deleted") or []) if isinstance(r, dict)
    }
    changed: dict[Any, dict[str, Any]] = {
        r.get("path"): r for r in (exc.get("external_faces_changed") or []) if isinstance(r, dict)
    }
    problems: list[str] = []
    for path, row in base.items():
        a_row = after.get(path)
        a_sha = a_row.get("sha256") if a_row else None
        if row.get("kind") == "non-file-face":
            if a_sha is not None:
                problems.append(f"NON_FILE_BECAME_FILE {path}: sha256 应恒为 null")
            continue
        b_sha = row.get("sha256")
        if path in deleted:
            r = deleted[path]
            if not _filled(r.get("unit")):
                problems.append(f"UNAPPROVED {path}: unit 未填")
            # expected_after 必须显式等于字面 absent，镜像 compare_files.py 删除面口径
            # （r4 M4：省略/空串/null/乱填四形一律 UNFILLED_EXPECTED，禁止 fail-open）。
            if r.get("expected_after") != "absent":
                problems.append(
                    f"UNFILLED_EXPECTED {path}: 批准删除面 expected_after 必须等于字面 absent"
                )
            if a_sha is not None:
                problems.append(f"STILL_PRESENT {path}: 批准删除面实测仍在（sha={a_sha}）")
            continue
        if a_row is None or a_sha is None:
            problems.append(f"UNKNOWN_REMOVAL {path}: 未列 external_faces_deleted 例外")
            continue
        if path in changed:
            r = changed[path]
            if not _filled(r.get("unit")):
                problems.append(f"UNAPPROVED {path}: unit 未填")
            if not _filled(r.get("expected_after")) or a_sha != r.get("expected_after"):
                problems.append(f"SHA_MISMATCH {path}: 批准包 expected_after 未填或与实测不符")
        elif a_sha != b_sha:
            problems.append(f"UNKNOWN_CHANGE {path}: 未列 external_faces_changed 例外")
    for path in after:
        if path not in base:
            problems.append(f"UNKNOWN_ADDITION {path}: 基线无此宿主面")
    if problems:
        print("RED external_faces 对平失败:")
        for item in problems:
            print("  - " + item)
        return 1
    host = sum(1 for r in base.values() if r.get("kind") == "host-file")
    nonfile = sum(1 for r in base.values() if r.get("kind") != "host-file")
    print(
        f"GREEN external_faces 对平: host-file 相等面 {host - len(deleted) - len(changed)} 件；"
        f"批准删除 {len(deleted)} 件（absent）；批准变更 {len(changed)} 件；"
        f"non-file-face {nonfile} 件 sha256=null 不变"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
