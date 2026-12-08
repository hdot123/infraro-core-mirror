#!/usr/bin/env python3
"""Anchor gate for compensation-layer GitHub Issue close (INFRA-357).

Reads gh issue list candidates JSON (``[{"number": N}, ...]``) from stdin,
extracts the linear-linkback anchor of each candidate issue (delegating to
extract_anchor.py, the same extraction path as reconcile §4b / GATE A),
and prints the number of the FIRST candidate whose anchor == target_ref.

All other outcomes print NOTHING and exit 0 (fail-closed: caller must
skip the close and leave it to reconcile-evolution.sh):
  - candidate has no anchor            -> drift "missing anchor"
  - candidate anchor != target_ref     -> drift "anchor mismatch (got X)"
  - extract_anchor.py failure (gh err) -> drift "anchor extract failed"

Failure/degradation trails (issue-flow.md §9.4.1):
  - anchor-extract.log : extractor stderr / nonzero rc, timestamped
  - anchor-drift.log   : every skipped close, §4b-compatible format

Usage:
    echo '<candidates_json>' | anchor_gate.py <target_ref> <repo> <log_dir>

Exit code: 0 for gate decisions (empty output = do not close);
           2 on invalid usage.

Architecture reference: docs/architecture/issue-flow.md §9.4/§9.4.1（INFRA-357）
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
# Same resolution as GATE A 4.5/4.6 in trigger-droid.sh:
# repo layout  <root>/src/infra_core/engine/extract_anchor.py（引擎单源）
# prod layout  ~/.factory/webhook/scripts/extract_anchor.py（CROSS_DIR 平铺部署）
EXTRACTOR = str(SCRIPT_DIR / "extract_anchor.py")

EXTRACT_TIMEOUT = 60  # extract_anchor.py has its own 30s gh timeout

# HOOK-F-23：进程内锚点提取（屋内改法，审计门口分流节已裁定不涉边界）。
# 候选环内嵌「python(extract_anchor) → gh」双层进程链（每候选 2 进程）；本常量
# 面引入后 gate.extract_anchor() 直接消费 extract_anchor.fetch_comments 的同一
# gh 面＋evolution_utils.extract_linkback_anchor() 函数面（extract_anchor.py:29
# 同款 import），每候选进程链 2→1（仅 gh 一层）。CLI 子进程路径保留为回退
# （import 失败的部署漂移窗口），语义与回退面逐字一致。
try:  # pragma: no cover - import success path exercised in repo layout
    sys.path.insert(0, str(SCRIPT_DIR))
    from extract_anchor import fetch_comments as _fetch_comments

    try:
        from evolution_utils import extract_linkback_anchor as _extract_linkback_anchor
    except ImportError:  # pragma: no cover - prod flat layout fallback
        _extract_linkback_anchor = None
except ImportError:  # pragma: no cover - deploy drift fallback
    _fetch_comments = None
    _extract_linkback_anchor = None


def _log_best_effort(
    log_path: str,
    line: str,
    warn: str,
    timestamp: str | None = None,
) -> None:
    """Append one line to log_path; never change the gate decision.

    INFRA-359: log write failures are warned on stderr, but stay best effort.
    The two trails (anchor-extract / anchor-drift) share this body; callers
    keep their own line formats and timestamps.
    """
    try:
        with Path(log_path).open("a") as f:
            f.write(f"{timestamp}{line}\n" if timestamp else f"{line}\n")
    except Exception as exc:
        print(f"anchor_gate: {warn}: {exc}", file=sys.stderr)


def _ts_extract() -> str:
    """Timestamp for anchor-extract.log (GATE A 4.5 format)."""
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _ts_drift() -> str:
    """Timestamp for anchor-drift.log (reconcile §4b format)."""
    return time.strftime("%Y-%d %H:%M:%S")


def log_extract_err(target: str, number: int, result: subprocess.CompletedProcess[str]) -> None:
    """Record extractor failure to anchor-extract.log (best effort)."""
    if result.returncode == 0 and not (result.stderr or "").strip():
        return
    err = (result.stderr or "").strip().replace("\n", " | ")[:500]
    _log_best_effort(
        _extract_log_path,
        f"anchor-extract {target}#{number} rc={result.returncode}: {err}",
        f"extract log write failed ({target}#{number} rc={result.returncode})",
        timestamp=f"[{_ts_extract()}] ",
    )


def log_drift(target_ref: str, number: int, reason: str) -> None:
    """Record a skipped close to anchor-drift.log, §4b format (best effort)."""
    _log_best_effort(
        _drift_log_path,
        f"DRIFT: {target_ref} GitHub Issue #{number} {reason}",
        f"drift log write failed ({target_ref} GitHub Issue #{number} {reason})",
        timestamp=f"[{_ts_drift()}] ",
    )


def extract_anchor(target: str, number: int, repo: str) -> tuple[int, str]:
    """Extract the linear-linkback anchor for one candidate. Returns (rc, anchor).

    HOOK-F-23：默认走进程内路径（fetch_comments 的 gh 子进程＋
    extract_linkback_anchor 函数面，单层 gh 进程链）；import 面不可用（部署
    漂移窗口）时回退原 extract_anchor.py CLI 子进程路径（双层链），判定语义
    两路一致：rc!=0 → fail-closed，空输出 → 无锚点。
    """
    if _fetch_comments is not None and _extract_linkback_anchor is not None:
        rc, comments_text = _fetch_comments(target, str(number), repo)
        if rc != 0:
            # 留痕面与 CLI 路径 log_extract_err 消费面一致（INFRA-359 失败留痕
            # 义务）：fetch_comments 失败时 gh stderr 已印出，组合成与 CLI
            # CompletedProcess 同形结果交 log_extract_err 落 anchor-extract.log。
            log_extract_err(
                target,
                number,
                subprocess.CompletedProcess(args=[], returncode=rc, stdout="", stderr="gh error"),
            )
            return rc, ""
        return 0, _extract_linkback_anchor(comments_text)
    try:
        result = subprocess.run(
            [sys.executable, EXTRACTOR, target, str(number), repo],
            capture_output=True,
            text=True,
            timeout=EXTRACT_TIMEOUT,
        )
    except Exception:
        return 1, ""
    log_extract_err(target, number, result)
    return result.returncode, result.stdout.strip()


def gate(candidates_json: str, target_ref: str, repo: str, log_dir: str) -> str:
    """Return the issue number to close, or '' (fail-closed)."""
    global _extract_log_path, _drift_log_path
    _extract_log_path = str(Path(log_dir) / "anchor-extract.log")
    _drift_log_path = str(Path(log_dir) / "anchor-drift.log")

    try:
        candidates = json.loads(candidates_json) if candidates_json.strip() else []
    except Exception:
        candidates = []
    if not isinstance(candidates, list):
        candidates = []

    for cand in candidates:
        if not isinstance(cand, dict):
            continue
        number = cand.get("number")
        if not number:
            continue

        rc, anchor = extract_anchor("issue", number, repo)
        if rc != 0:
            # gh failure -> fail-closed, no close, drift trail
            log_drift(target_ref, number, f"anchor extract failed (rc={rc})")
            continue
        if anchor == target_ref:
            return str(number)
        if not anchor:
            log_drift(target_ref, number, "missing anchor")
        else:
            log_drift(target_ref, number, f"anchor mismatch (got {anchor})")

    return ""


def main() -> None:
    if len(sys.argv) != 4:
        print(
            f"Usage: {sys.argv[0]} <target_ref> <repo> <log_dir>  (candidates JSON on stdin)",
            file=sys.stderr,
        )
        sys.exit(2)

    target_ref, repo, log_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    if not Path(log_dir).is_dir():
        print(f"Error: log_dir not found: {log_dir}", file=sys.stderr)
        sys.exit(2)

    candidates_json = sys.stdin.read()
    matched = gate(candidates_json, target_ref, repo, log_dir)
    if matched:
        print(matched)
    # else: print nothing (empty output = do not close, fail-closed)
    sys.exit(0)


# Module-level log paths (set by gate(); module state keeps the CLI thin
# and the small logging helpers testable).
_extract_log_path = os.devnull
_drift_log_path = os.devnull

if __name__ == "__main__":
    main()
