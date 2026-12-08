#!/usr/bin/env python3
"""doc-lane 判定器（闸1 裁定 2026-11-20）：PR changed files → lane / full。

纯函数判定面：
- 白名单 = 根目录 *.md ＋ docs/**/*.md ＋ evidence/**/*.md，其余一律出局
  （.github/substrate/cf/library 散落 md、docs/evidence 内一切非 md、
  任何代码/配置/workflow）。
- 判定只看 diff 文件清单，不看标签/标题/分支名（防绕闸）。
- fail-closed：diff 为空、清单取不到、重命名跨界（任一端出白名单）→ full。
- #523 教训入规：装填后为空 ≠ 真空变更集，须 raw pathspec 探测
  （git diff -z --name-status）核对重命名两端。

输出单行日志标记 ``DOC_LANE=lane|full``（供 QG/job 消费与留痕）。

Usage:
    python scripts/check_doc_lane.py --name-status <file>   # raw 探测流
    python scripts/check_doc_lane.py --files <file>         # 纯路径清单
    python scripts/check_doc_lane.py --pr <N> [--repo OWNER/REPO]

Exit codes:
    0 — 判定已产出（lane 或 full 均属正常判定面）
    2 — 用法错误
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import PurePosixPath
from typing import Any

LANE = "lane"
FULL = "full"

LOG_MARKER_PREFIX = "DOC_LANE"
REASON_PURE_DOC = "pure_doc"
REASON_NON_WHITELISTED = "non_whitelisted"
REASON_EMPTY_DIFF = "empty_diff"
REASON_FILES_UNAVAILABLE = "files_unavailable"
REASON_RENAME_CROSSES_BOUNDARY = "rename_crosses_boundary"

# gh pr view --json files 的 changeType 载体不携带重命名旧路径（keys 实证仅
# additions/changeType/deletions/path）——无法证明 rename 两端都在白名单时
# 一律 fail-closed。GitHub 端探测走 --name-status raw pathspec。
_RENAME_INSECURE = {"RENAMED", "CHANGE_TYPE_UNSPECIFIED"}


def is_whitelisted(path: str) -> bool:
    """单路径白名单判定：根 *.md ＋ docs/**/*.md ＋ evidence/**/*.md。"""
    p = PurePosixPath(path)
    parts = p.parts
    if not parts:
        return False
    if len(parts) == 1:
        return p.suffix == ".md"
    if parts[0] in ("docs", "evidence"):
        return p.suffix == ".md"
    return False


def adjudicate(files: "list[Any] | None") -> str:
    """三态判定主入口：gh pr view --json files 模式的清单 → lane/full。

    接受纯路径字符串或 {path, changeType} dict 载体。空清单/取不到/
    任一白名单外文件/无法证明两端在白名单的 rename → full。
    """
    if files is None:
        return FULL
    entries: list[tuple[str, str | None]] = []
    for item in files:
        if isinstance(item, dict):
            path = item.get("path")
            if not isinstance(path, str) or not path:
                return FULL
            entries.append((path, item.get("changeType")))
        elif isinstance(item, str):
            if not item:
                return FULL
            entries.append((item, None))
        else:
            return FULL
    if not entries:
        return FULL
    for path, change_type in entries:
        if change_type in _RENAME_INSECURE:
            # 载体缺旧路径：无法核对白名单出侧 → fail-closed
            return FULL
        if not is_whitelisted(path):
            return FULL
    return LANE


def adjudicate_pr_view(payload: "dict[str, Any] | None") -> str:
    """gh pr view --json files 的整体 payload → lane/full。"""
    if not isinstance(payload, dict):
        return FULL
    return adjudicate(payload.get("files"))


def _parse_name_status(raw: str) -> "list[tuple[str, list[str]]] | None":
    """解析 NUL 分隔的 name-status 流 → [(status, paths)]；畸形 → None。

    单路径状态（A/D/M/T/U…）带一个路径；R/C 带两个（旧, 新）。
    """
    fields = [f for f in raw.split("\0") if f]
    if not fields:
        return None
    rows: list[tuple[str, list[str]]] = []
    i = 0
    while i < len(fields):
        status = fields[i]
        i += 1
        if not status:
            return None
        code = status[0]
        if code in "RC":
            if i + 1 >= len(fields):
                return None
            rows.append((status, [fields[i], fields[i + 1]]))
            i += 2
        else:
            if i >= len(fields):
                return None
            rows.append((status, [fields[i]]))
            i += 1
    return rows


def adjudicate_name_status(raw: "str | bytes | None") -> str:
    """raw pathspec 探测流（git diff -z --name-status）→ lane/full。

    两端规则：R/C 状态的任一端出白名单 → full；其余单路径状态按单路径
    规则。空流（真空变更集）/畸形流 → fail-closed full（#523 语义）。
    """
    if raw is None:
        return FULL
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    rows = _parse_name_status(raw)
    if rows is None:
        return FULL
    for _status, paths in rows:
        if not all(is_whitelisted(p) for p in paths):
            return FULL
    return LANE


def _name_status_full_reason(raw: str) -> str:
    """full 判定的细粒度留痕：空 diff / 跨界重命名 / 白名单外混入。"""
    fields = [f for f in raw.split("\0") if f]
    if not fields:
        return REASON_EMPTY_DIFF
    rows = _parse_name_status(raw)
    if rows is not None:
        for status, paths in rows:
            if status[0] in "RC" and not all(is_whitelisted(p) for p in paths):
                return REASON_RENAME_CROSSES_BOUNDARY
    return REASON_NON_WHITELISTED


def log_verdict(verdict: str, reason: str, **details: Any) -> str:
    """组装单行日志标记：DOC_LANE=<verdict> reason=<r> [k=v ...]。"""
    parts = [f"{LOG_MARKER_PREFIX}={verdict}", f"reason={reason}"]
    for key, value in details.items():
        parts.append(f"{key}={value}")
    return " ".join(parts)


def emit(verdict: str, reason: str, **details: Any) -> None:
    print(log_verdict(verdict, reason, **details))


def _read_input(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def _fetch_pr_files(pr_number: int, repo: str | None) -> "dict[str, Any] | None":
    """gh pr view 取 PR 文件清单；失败返回 None（fail-closed 面）。"""
    cmd = ["gh", "pr", "view", str(pr_number)]
    github_repository = os.environ.get("GITHUB_REPOSITORY", "").strip()
    target = repo or (github_repository or None)
    if target:
        cmd += ["--repo", target]
    cmd += ["--json", "files"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    # json.loads 返回 Any：非 dict 载体（gh 异常输出）视同取不到 → fail-closed
    return payload if isinstance(payload, dict) else None


def main() -> int:
    parser = argparse.ArgumentParser(description="doc-lane adjudicator (lane/full)")
    parser.add_argument("--pr", type=int, help="PR number (gh pr view mode)")
    parser.add_argument("--repo", help="OWNER/REPO for gh (defaults to GITHUB_REPOSITORY)")
    parser.add_argument("--name-status", metavar="FILE", help="raw pathspec probe stream")
    parser.add_argument("--files", metavar="FILE", help="plain changed-file list")
    args = parser.parse_args()

    if args.pr is not None:
        payload = _fetch_pr_files(args.pr, args.repo)
        if payload is None:
            emit(FULL, REASON_FILES_UNAVAILABLE)
            return 0
        verdict = adjudicate_pr_view(payload)
        reason = REASON_PURE_DOC if verdict == LANE else REASON_NON_WHITELISTED
        emit(verdict, reason, pr=args.pr)
        return 0

    if args.name_status:
        raw = _read_input(args.name_status)
        verdict = adjudicate_name_status(raw)
        if verdict == LANE:
            emit(LANE, REASON_PURE_DOC)
        else:
            emit(FULL, _name_status_full_reason(raw))
        return 0

    if args.files:
        raw = _read_input(args.files)
        paths = [line for line in raw.splitlines() if line]
        verdict = adjudicate(paths)
        if verdict == LANE:
            emit(LANE, REASON_PURE_DOC, files=len(paths))
        else:
            emit(FULL, REASON_NON_WHITELISTED)
        return 0

    parser.error("no input mode: pass --pr N, --name-status FILE, or --files FILE")
    return 2  # pragma: no cover - argparse exits 2 on error


if __name__ == "__main__":
    sys.exit(main())
