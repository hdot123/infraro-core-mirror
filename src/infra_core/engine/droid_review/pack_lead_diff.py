#!/usr/bin/env python3
"""pack_lead_diff.py — prepare_lead.sh 的预算感知装填 helper（T2 切口 1a）。

编排分工（architecture.md §3.1）：prepare_lead.sh 保持编排者身份（SHA/
merge-base 守卫、env log、PR 上下文/评论采集、docs-only 判定），merge-base
全量 diff 的生成、噪音剔除、符号速查表、自适应函数上下文、水位线熔断与
全量脱敏全部下沉本 helper（macOS bash 3.2 无关联数组，复杂逻辑走 Python
是仓既定模式，参照 adapt_validated.py）。

四级装填：
  L0  前置噪音剔除（零预算）：显式常量清单过滤锁文件/构建产物/快照；纯删除
      文件仅记路径摘要行（hunk 正文不入装）。
  L1  符号速查表（≤5%×B_max，置顶）：仅新增/修改行的函数/类/接口/类型签名，
      无实现体。
  L2  自适应函数上下文（目录亲和聚类遍历）：-W 全函数内联条件 = 最小封闭
      函数 ≤80 行且单文件展开 ≤0.08×B_max；超限回退 -U5 + 函数首部签名行 +
      折叠区间行号提示；水位线熔断按「脱敏后」累计字节计，超限文件跳装并
      记入 marker 截断元数据（无静默丢弃）。
  L3  全量脱敏：一切落盘文本（含符号表/折叠提示/摘要行）过 redact_secrets.sh。

产物契约：
  - lead-full.diff 恒 ≤ LEAD_DIFF_MAX_BYTES；同输入字节级可复现（marker 的
    epoch 除外——时间戳本就非装填逻辑的一部分）。
  - lead-diff-truncated.marker 仅在超限截断或大函数折叠发生时写入；字段面
    （schema_version: 2 / omitted_range）与既有 4 字段向后兼容，v2 消费面
    契约由 t2a-marker-v2-and-consumers 定契。
  - helper 失败 fail-closed：非零退出且不产出半成品 diff（宁红勿盲，不回退
    裸 diff）。

用法（prepare_lead.sh 调用形态）：
    LEAD_MERGE_BASE=<sha> python3 pack_lead_diff.py \
        --repo-dir head-src --out lead-full.diff \
        --marker-out lead-diff-truncated.marker \
        [--head-ref HEAD] [--redact-helper redact_secrets.sh]

环境：LEAD_DIFF_MAX_BYTES（缺省 2097152，与 prepare_lead.sh 字面同值）。
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from bisect import bisect_right
from collections.abc import Callable
from pathlib import Path

DEFAULT_CAP_BYTES = 2097152
SYMBOL_TABLE_BUDGET_RATIO = 0.05
SUMMARY_BUDGET_RATIO = 0.05
FULL_INLINE_FILE_RATIO = 0.08
FULL_INLINE_MAX_FUNC_LINES = 80
FALLBACK_CONTEXT_LINES = 5
MAX_MARKER_RANGES = 500
MAX_SIGNATURE_CHARS = 200

# L0 噪音清单（显式常量，非运行时可扩张的通配面；契约测试锁定代表性条目）。
NOISE_BASENAMES = frozenset(
    {
        "package-lock.json",
        "pkg-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "uv.lock",
        "poetry.lock",
        "Pipfile.lock",
        "Cargo.lock",
        "composer.lock",
        "Gemfile.lock",
        "go.sum",
        "flake.lock",
    }
)
NOISE_SUFFIXES = (".snap", ".min.js", ".min.css", ".map")
NOISE_DIR_SEGMENTS = ("dist/", "build/", "__snapshots__/", "node_modules/", ".venv/")

# L1 签名模式（仅签名；实现体永不入表）。
SYMBOL_PATTERNS = (
    re.compile(r"^\+\s*(?:async\s+)?def\s+[A-Za-z_][A-Za-z0-9_]*\s*\("),
    re.compile(r"^\+\s*class\s+[A-Za-z_][A-Za-z0-9_]*"),
    re.compile(r"^\+\s*(?:export\s+)?function\s*[A-Za-z_$][A-Za-z0-9_$]*\s*\("),
    re.compile(
        r"^\+\s*(?:export\s+)?(?:const|let|var)\s+"
        r"[A-Za-z_$][A-Za-z0-9_$]*\s*=\s*(?:async\s*)?\([^)]*\)\s*=>"
    ),
    re.compile(r"^\+\s*(?:export\s+)?interface\s+[A-Za-z_$][A-Za-z0-9_$]*"),
    re.compile(r"^\+\s*(?:export\s+)?type\s+[A-Za-z_$][A-Za-z0-9_$]*\s*="),
    re.compile(r"^\+\s*func\s+(?:\([^)]*\)\s*)?[A-Za-z_][A-Za-z0-9_]*\s*\("),
    re.compile(r"^\+\s*(?:pub\s+)?(?:async\s+)?fn\s+[A-Za-z_][A-Za-z0-9_]*"),
)

_FUNC_START_RE = re.compile(
    r"^\s*(?:async\s+)?def\s+[A-Za-z_][A-Za-z0-9_]*\s*\("
    r"|^\s*(?:export\s+)?function\s*[A-Za-z_$][A-Za-z0-9_$]*\s*\("
    r"|^\s*(?:export\s+)?(?:const|let|var)\s+"
    r"[A-Za-z_$][A-Za-z0-9_$]*\s*=\s*(?:async\s*)?\([^)]*\)\s*=>"
    r"|^\s*func\s+(?:\([^)]*\)\s*)?[A-Za-z_][A-Za-z0-9_]*\s*\("
    r"|^\s*(?:pub\s+)?(?:async\s+)?fn\s+[A-Za-z_][A-Za-z0-9_]*"
)
_DEF_NAME_RE = re.compile(r"^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


class PackError(Exception):
    """fail-closed 载体：任何致命条件都转 exit 1（不产出半成品 diff）。"""


class Hunk:
    __slots__ = ("raw_header", "new_start", "lines")

    def __init__(self, raw_header: str, new_start: int) -> None:
        self.raw_header = raw_header
        self.new_start = new_start
        # lines: (kind in {' ', '+', '-', '\\', '?'}, new_file_line_no|None, text)
        self.lines: list[tuple[str, int | None, str]] = []


class FileBlock:
    __slots__ = (
        "old_path",
        "new_path",
        "is_new",
        "is_deleted",
        "is_binary",
        "hunks",
        "header_lines",
    )

    def __init__(self) -> None:
        self.old_path = ""
        self.new_path = ""
        self.is_new = False
        self.is_deleted = False
        self.is_binary = False
        self.hunks: list[Hunk] = []
        self.header_lines: list[str] = []


def _is_noise_path(path: str) -> bool:
    """L0 判定：显式常量清单（basename / 后缀 / 目录段），零预算剔除。

    目录段按「段成员」比较（刀3-M1 S1）：只对路径的目录部分逐段精确匹配，
    防子串形态误剔攻击载荷（`src/rebuild/evil.py` 的 `rebuild` 命中 `build/`、
    `x/notnode_modules/y.js` 命中 `node_modules/`）；目录部分限定语义——文件名
    恰为清单段（`scripts/build`、`dist`、`a/node_modules`）不判噪音。
    """
    if not path:
        return False
    base = path.rsplit("/", 1)[-1]
    if base in NOISE_BASENAMES:
        return True
    if base.endswith(NOISE_SUFFIXES):
        return True
    dir_parts = path.split("/")[:-1]
    for seg in NOISE_DIR_SEGMENTS:
        if seg.rstrip("/") in dir_parts:
            return True
    return False


def _parse_diff(text: str) -> list[FileBlock]:
    """统一 diff → 文件块列表（hunk 行带新文件行号坐标）。"""
    blocks: list[FileBlock] = []
    current: FileBlock | None = None
    hunk: Hunk | None = None
    new_line = 0
    # 仅按 \n 切分（禁 splitlines 通用换行符——\x0b/\x0c/\x85/U+2028/U+2029
    # 是合法 diff 体内容：碎片化会把同一行错分类、new_line 多计、render 重接
    # 腐蚀产物并挪移后续 hunk 坐标）。body = 去掉行尾 \n 的原样行文本。
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for body in lines:
        if body.startswith("diff --git "):
            current = FileBlock()
            hunk = None
            current.header_lines.append(body)
            blocks.append(current)
            m = re.match(r"^diff --git a/(?P<a>.+?) b/(?P<b>.+)$", body)
            if m:
                current.old_path = m.group("a")
                current.new_path = m.group("b")
            continue
        if current is None:
            continue
        if body.startswith("@@ "):
            # @@ 行无条件走 hunk-start 分支：文件块内第二个 @@ 起必须重置
            # hunk 状态并按新 hunk 的 new_start 重定基（旧实现 hunk=None 才
            # 进本分支，后续 @@ 落到 hunk 体分支被存成 '?' 行、坐标整体错乱
            # ——多 hunk 文件是常态形态）。
            m = _HUNK_HEADER_RE.match(body)
            if m:
                new_start = int(m.group(3))
                hunk = Hunk(body, new_start)
                current.hunks.append(hunk)
                new_line = new_start
                continue
            # 不合 @@ 头语法的残行（罕见畸形 diff）：按 hunk 体 '?' 兜底，
            # 绝不当文件头静默吞掉。
        if hunk is None:
            # ---/+++ 路径行回流 header_lines（render 回退轨需要完整文件头；
            # index/mode 行有意不留——回退轨由 diff --git + ---/+++ 行定位
            # 文件，省下的字节留给有效负载）。
            if body.startswith("new file mode"):
                current.is_new = True
            elif body.startswith("deleted file mode"):
                current.is_deleted = True
            elif body.startswith("rename from "):
                current.old_path = body[len("rename from ") :].strip()
            elif body.startswith("rename to "):
                current.new_path = body[len("rename to ") :].strip()
            elif body.startswith("--- "):
                p = body[4:].strip()
                if p != "/dev/null":
                    current.old_path = p[2:] if p.startswith("a/") else p
                current.header_lines.append(body)
            elif body.startswith("+++ "):
                p = body[4:].strip()
                if p == "/dev/null":
                    current.is_deleted = True
                else:
                    current.new_path = p[2:] if p.startswith("b/") else p
                current.header_lines.append(body)
            elif body.startswith(("Binary files", "GIT binary patch")):
                current.is_binary = True
            continue
        # hunk 体：上下文/新增推进新文件行号；删除行不带新坐标
        if body.startswith("\\"):
            hunk.lines.append(("\\", None, body))
            continue
        if body == "":
            kind, content = " ", ""
        else:
            kind = body[0]
            content = body[1:] if kind in " +-" else body
        if kind in (" ", "+"):
            hunk.lines.append((kind, new_line, content))
            new_line += 1
        elif kind == "-":
            hunk.lines.append(("-", None, content))
        else:
            hunk.lines.append(("?", None, body))
    return blocks


def _render_block(block: FileBlock) -> str:
    """文件块还原为标准 diff 文本（header + 原样 hunk，含 +/-/空格前缀）。"""
    parts = list(block.header_lines)
    for hunk in block.hunks:
        parts.append(hunk.raw_header)
        for kind, _no, text in hunk.lines:
            if kind in (" ", "+", "-"):
                parts.append(kind + text)
            else:
                parts.append(text)
    return "\n".join(parts) + "\n"


def _added_line_numbers(block: FileBlock) -> list[int]:
    nums = {
        no
        for hunk in block.hunks
        for (kind, no, _t) in hunk.lines
        if kind == "+" and no is not None
    }
    return sorted(nums)


def _consecutive_groups(nums: list[int]) -> list[tuple[int, int]]:
    groups: list[tuple[int, int]] = []
    for n in nums:
        if groups and n == groups[-1][1] + 1:
            groups[-1] = (groups[-1][0], n)
        else:
            groups.append((n, n))
    return groups


def _function_spans(lines: list[str]) -> list[tuple[int, int, str]]:
    """1-based 顶级函数跨度（起始行到下一个顶级函数定义前/EOF 的保守估计）。

    只有零缩进的 def/function/fn 语句开启新跨度；缩进 def（嵌套函数/闭包）
    归并到外层函数跨度——否则嵌套函数之后的行会被记成内层函数的签名与
    跨度，折叠窗坐标与 -W 内联门槛（最小封闭函数行数）双双失真。
    """
    starts: list[tuple[int, str]] = []
    for i, ln in enumerate(lines):
        if not _FUNC_START_RE.match(ln):
            continue
        indent = len(ln) - len(ln.lstrip(" \t"))
        if indent != 0:
            continue
        m = _DEF_NAME_RE.match(ln)
        starts.append((i, m.group(1) if m else "fn"))
    spans: list[tuple[int, int, str]] = []
    for idx, (i, name) in enumerate(starts):
        end = starts[idx + 1][0] - 1 if idx + 1 < len(starts) else len(lines) - 1
        if end >= i:
            spans.append((i + 1, end + 1, name))
    return spans


def _max_containing_function_lines(spans: list[tuple[int, int, str]], added: list[int]) -> int:
    """-W 内联条件①：新增行所在最小封闭函数的最大行数。

    F-18（有序提前收敛）：spans 按文件序生成（_function_spans 依行序 append），
    对排序后的 added 行做二分定位——每行比较数从 O(len(spans)) 降为
    O(log len(spans))；命中语义与原线性首个包含区间一致（spans 互不重叠且有序）。
    """
    if not added or not spans:
        return 0
    starts = [s for s, _e, _n in spans]
    best = 0
    for ln in added:
        i = bisect_right(starts, ln) - 1
        if i >= 0:
            s, e, _n = spans[i]
            if s <= ln <= e:
                best = max(best, e - s + 1)
    return best


def _fold_windows(
    block: FileBlock, new_lines: list[str], added_nos: list[int] | None = None
) -> list[dict[str, object]]:
    """回退轨折叠区间：连续新增段 → 最小封闭函数窗（新文件坐标）。

    F-18（有序提前收敛）：段起始行经 spans 有序表二分定位最小封闭函数，
    比较数 O(log len(spans))／段；命中语义与原线性首个包含区间一致。
    F-19：added_nos 传入时消费调用方单次推导结果（缺省仍自推导，独立调用
    面行为不变）。
    """
    spans = _function_spans(new_lines)
    starts = [s for s, _e, _n in spans]
    windows: list[dict[str, object]] = []
    for s0, e0 in _consecutive_groups(
        added_nos if added_nos is not None else _added_line_numbers(block)
    ):
        ws, we, sig = s0, e0, None
        i = bisect_right(starts, s0) - 1
        if i >= 0:
            s, e, _n = spans[i]
            if s <= s0 <= e:
                ws, we = s, e
                sig = new_lines[s - 1].strip()
        windows.append({"start": ws, "end": we, "signature": sig})
    return windows


def _collect_signatures(path: str, hunk_lines: list[tuple[str, int | None, str]]) -> list[str]:
    """L1：新增/修改行中的签名（仅签名，无实现体）。"""
    out: list[str] = []
    seen: set[tuple[str, str]] = set()
    for kind, _no, text in hunk_lines:
        if kind != "+":
            continue
        for pat in SYMBOL_PATTERNS:
            if pat.match("+" + text if not text.startswith("+") else text):
                sig = text.strip()
                if len(sig) > MAX_SIGNATURE_CHARS:
                    sig = sig[: MAX_SIGNATURE_CHARS - 3] + "..."
                key = (path, sig)
                if key not in seen:
                    seen.add(key)
                    out.append(sig)
                break
    return out


def _affinity_key(path: str) -> tuple[tuple[str, ...], str]:
    """目录亲和聚类键：同目录文件相邻（目录元组序 + 文件名序，确定性）。"""
    parts = path.split("/")
    if len(parts) == 1:
        return ((), parts[0])
    return (tuple(parts[:-1]), parts[-1])


def _git_diff(
    repo: Path, merge_base: str, head_ref: str, flags: list[str], pathspec: str | None = None
) -> str:
    # rev-range 必须先于 -- pathspec（-- 之后的 token 全被 git 当 pathspec，
    # 顺序颠倒会让 -W 查询静默退化为空 diff——内联条件永不满足）。
    cmd = ["git", "-C", str(repo), "diff", *flags, f"{merge_base}...{head_ref}"]
    if pathspec:
        cmd += ["--", pathspec]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        raise PackError(
            f"git diff {' '.join(flags)} failed: "
            f"{proc.stderr.decode('utf-8', errors='replace').strip()[:300]}"
        )
    return proc.stdout.decode("utf-8", errors="replace")


def _read_head_file(repo: Path, head_ref: str, path: str) -> list[str] | None:
    proc = subprocess.run(
        ["git", "-C", str(repo), "show", f"{head_ref}:{path}"], capture_output=True
    )
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", errors="replace").splitlines()


def _make_redactor(helper: Path) -> Callable[[str], str]:
    def redact(text: str) -> str:
        proc = subprocess.run(["bash", str(helper)], input=text, capture_output=True, text=True)
        if proc.returncode != 0:
            raise PackError(f"redact_secrets failed: {proc.stderr.strip()[:200]}")
        return proc.stdout

    return redact


def _render_symbol_table(entries: list[tuple[str, str]], budget: int) -> str:
    lines = ["## symbol table (signatures only — bodies elided)"]
    used = len(lines[0].encode()) + 1
    kept = 0
    for path, sig in entries:
        line = f"- {path}: {sig}"
        cost = len(line.encode()) + 1
        if used + cost > budget:
            break
        lines.append(line)
        used += cost
        kept += 1
    if kept < len(entries):
        # 预算截断显式披露（与 removal-summary 的 elide 语义同款，无静默丢弃）
        lines.append(f"({len(entries) - kept} more signatures elided by budget)")
        lines.append(f"({kept} signatures shown)")
    else:
        lines.append(f"({kept} signatures)")
    return "\n".join(lines) + "\n"


def pack(
    repo: Path,
    merge_base: str,
    head_ref: str,
    cap: int,
    redact: Callable[[str], str],
) -> tuple[bytes, list[dict[str, object]], list[dict[str, object]], int]:
    """装填主流程 → (diff_bytes, fold_ranges, omitted_ranges, original_bytes)。

    fold_ranges = 全部 large_func_fallback 区间（含已装回退文件）；omitted =
    byte_cap_exceeded 区间（跳装文件的加行跨度）。marker 面由调用方序列化。
    diff_bytes 经 _truncate_to_cap 硬夹，恒 ≤ cap（字节面保证，多字节残段不
    经 replace 重编码膨胀）。
    """
    raw = _git_diff(repo, merge_base, head_ref, [f"-U{FALLBACK_CONTEXT_LINES}"])
    original_bytes = len(raw.encode("utf-8", errors="replace"))
    blocks = _parse_diff(raw)

    payload: list[tuple[str, FileBlock]] = []
    summaries: list[str] = []
    noise_filtered = 0
    for block in blocks:
        path = block.new_path or block.old_path
        if _is_noise_path(path):
            # L0 剔除累计（刀3-M1 S2）：静默丢弃面收敛为 stderr 聚合披露
            # （不进 diff 正文——正文披露会破坏既有锁「文件名全产物面不出现」
            # 与「全噪音变更集产物为空文件」契约，及 prepare 层零 diff 边界）。
            noise_filtered += 1
            continue
        if block.is_deleted:
            summaries.append(f"removed: {path}")
            continue
        payload.append((path, block))
    payload.sort(key=lambda item: _affinity_key(item[0]))

    sig_entries: list[tuple[str, str]] = []
    for path, block in payload:
        for sig in _collect_signatures(path, [ln for h in block.hunks for ln in h.lines]):
            sig_entries.append((path, sig))

    header = "## Lead Diff (packed by pack_lead_diff — budget-aware)\n"
    table = _render_symbol_table(sig_entries, int(cap * SYMBOL_TABLE_BUDGET_RATIO))
    summary_budget = int(cap * SUMMARY_BUDGET_RATIO)
    kept_summaries: list[str] = []
    used_summary = 0
    for s_line in summaries:
        cost = len(s_line.encode()) + 1
        if used_summary + cost > summary_budget:
            remaining = len(summaries) - len(kept_summaries)
            kept_summaries.append(f"(+{remaining} more removals elided)")
            break
        kept_summaries.append(s_line)
        used_summary += cost
    # 全噪音/全删除的空负载 = 空 diff 产物（prepare 层据空 diff 照走 docs-only
    # 判定；头部框架行只随真实负载产出，防「空 diff 带标题」破坏下游 -s 判定）。
    # 空产物早退也须履行 stderr 剔除披露（T2②：全噪音变更集 stderr 含
    # noise_filtered=N），否则 L0 剔除在空产物路径上回归静默丢弃。
    if not payload and not kept_summaries:
        if noise_filtered > 0:
            print(f"pack_lead_diff: noise_filtered={noise_filtered}", file=sys.stderr)
        return b"", [], [], original_bytes

    preamble = header + "\n" + table
    if kept_summaries:
        preamble += "\n" + "\n".join(kept_summaries) + "\n"
    if payload:
        preamble += "\n## Level 2 — changed files (directory-affinity order)\n"

    # 预算计量与终装共用同一次脱敏输出（redact 每调用起一个 bash+sed 子进程，
    # 双调 = 白付一倍扇出）。
    redacted_preamble = redact(preamble)
    reserved = len(redacted_preamble.encode())
    budget = cap - reserved
    used = 0
    redacted_blocks: list[str] = []
    fold_ranges: list[dict[str, object]] = []
    omitted_ranges: list[dict[str, object]] = []
    # 子进程扇出（subprocess fan-out）无上限是 known tradeoff：每文件一次
    # -W diff + 一次 git show 加若干 redact 调用，随变更文件数线性增长
    # （prepare 墙钟成本，CI 时延面）；产物字节恒被 cap 硬夹，不构成数据面
    # 风险——不为扇出设文件数上限。
    for path, block in payload:
        folds: list[dict[str, object]] = []
        if block.is_binary or not block.new_path:
            block_text = _render_block(block)
        else:
            full_raw = _git_diff(repo, merge_base, head_ref, ["-W"], pathspec=block.new_path)
            new_lines = _read_head_file(repo, head_ref, block.new_path)
            # F-19（加行号集单次推导）：added_nos 本文件块一次推导全程传递——
            # max_fn 判定、折叠窗（_fold_windows_with）、byte_cap 兜底 span 三面
            # 共用，不再各自重复推导（原 :504/:539/:319 三处）。
            added_nos = _added_line_numbers(block)
            spans = _function_spans(new_lines) if new_lines is not None else []
            max_fn = _max_containing_function_lines(spans, added_nos)
            full_ok = (
                new_lines is not None
                and full_raw.strip() != ""
                and max_fn <= FULL_INLINE_MAX_FUNC_LINES
                and len(full_raw.encode("utf-8", errors="replace"))
                <= int(cap * FULL_INLINE_FILE_RATIO)
            )
            if full_ok:
                block_text = full_raw if full_raw.endswith("\n") else full_raw + "\n"
            else:
                block_text = _render_block(block)
                folds = _fold_windows(block, new_lines or [], added_nos)
                hints = []
                for f in folds:
                    line = (
                        f"# Folded window (large function body elided; see marker "
                        f"omitted_ranges) {path} start_line={f['start']} "
                        f"end_line={f['end']} reason=large_func_fallback"
                    )
                    if f.get("signature"):
                        line += f" signature={f['signature']}"
                    hints.append(line)
                if hints:
                    block_text = block_text.rstrip("\n") + "\n" + "\n".join(hints) + "\n"
        # 计量与终装共用同一次脱敏输出（redact 每调用起一个 bash+sed 子进程，
        # shipped block 双调 = 扇出成本翻倍）；水位线按脱敏后字节计。
        redacted = redact(block_text)
        red_len = len(redacted.encode())
        if used + red_len <= budget:
            redacted_blocks.append(redacted)
            used += red_len
            for f in folds:
                fold_ranges.append({"path": path, **f})
        else:
            # F-19：byte_cap 兜底消费本块单次推导的 added_nos（非内联路径已
            # 推导；内联路径在此补推导——该路径此前无推导，不构成重复）。
            added = added_nos if added_nos is not None else _added_line_numbers(block)
            if added:
                span = {"start": added[0], "end": added[-1]}
            else:
                span = {"start": 1, "end": 1}
            omitted_ranges.append({"path": path, **span, "reason": "byte_cap_exceeded"})

    out_bytes = _truncate_to_cap(
        (redacted_preamble + "".join(redacted_blocks)).encode("utf-8", errors="replace"), cap
    )
    # L0 剔除 stderr 聚合披露（刀3-M1 S2）：N>0 才输出一行，与 main() 尾部
    # 既有 stderr 诊断同型；N==0 静默（零剔除是常态，不产 stderr 噪音）。
    if noise_filtered > 0:
        print(f"pack_lead_diff: noise_filtered={noise_filtered}", file=sys.stderr)
    return out_bytes, fold_ranges, omitted_ranges, original_bytes


def _truncate_to_cap(out_bytes: bytes, cap: int) -> bytes:
    """硬帽兜底：产物恒 ≤ cap（run_lead 所有权守卫的物理前提）。

    必须按字节切、按字节写——切后再 errors='replace' 解码会把多字节序列中
    点的残段重编码成 3 字节 U+FFFD，产物反超 cap（恰在为保 ≤cap 而存在的
    降级路径上触发守卫自杀）。落盘直接 write_bytes 本字节产物。
    """
    if len(out_bytes) <= cap:
        return out_bytes
    return out_bytes[:cap]


def _serialize_marker(
    truncated: str,
    original_bytes: int,
    cap: int,
    epoch: int,
    ranges: list[dict[str, object]],
) -> list[str]:
    """marker v2 行序列化（唯一真源：单一标记文件，字段面 6 项）。

    区间条数封顶 MAX_MARKER_RANGES；超封顶部分显式披露（与符号表/removal
    摘要同款 elide 语义，无静默丢弃）。
    """
    lines = [
        f"truncated: {truncated}",
        f"original_bytes: {original_bytes}",
        f"cap_bytes: {cap}",
        f"epoch: {epoch}",
        "schema_version: 2",
    ]
    shown = ranges[:MAX_MARKER_RANGES]
    for r in shown:
        lines.append(
            f"omitted_range: path={r['path']} start_line={r['start_line']} "
            f"end_line={r['end_line']} reason={r['reason']}"
        )
    if len(ranges) > len(shown):
        lines.append(f"({len(ranges) - len(shown)} more omitted ranges elided)")
    return lines


def _cap_from_env() -> int:
    raw = os.environ.get("LEAD_DIFF_MAX_BYTES", str(DEFAULT_CAP_BYTES))
    # fail-closed 精确化：bare int() 接受 '1_000'（=1000）与两侧空白——下划线
    # 笔误静默把 2MB 意愿缩成 1KB（装填面非预期收缩）。只接受 ASCII 十进制
    # 字面量（可选负号保留既有「负值 = must be positive」分类）；'2MB'/
    # '1_000'/' 500 ' 一律 invalid literal，绝不静默截断解析。
    body = raw[1:] if raw.startswith("-") else raw
    if not (body.isascii() and body.isdigit()):
        raise PackError(f"LEAD_DIFF_MAX_BYTES invalid integer literal: {raw!r}")
    cap = int(raw)
    if cap <= 0:
        raise PackError(f"LEAD_DIFF_MAX_BYTES must be positive: {cap}")
    return cap


def main(argv: list[str]) -> int:
    args = argv[1:]
    redact_helper = Path(__file__).with_name("redact_secrets.sh")
    if "--redact-helper" in args:
        i = args.index("--redact-helper")
        redact_helper = Path(args[i + 1])
        del args[i : i + 2]
    repo_dir = Path(os.environ.get("LEAD_REPO_DIR", "head-src"))
    merge_base = os.environ.get("LEAD_MERGE_BASE", "")
    head_ref = os.environ.get("LEAD_HEAD_REF", "HEAD")
    out_path = os.environ.get("LEAD_DIFF_OUT", "")
    marker_path = os.environ.get("LEAD_DIFF_MARKER_OUT", "")
    if not merge_base:
        print(
            "::error::pack_lead_diff: LEAD_MERGE_BASE missing — fail-closed "
            "(no placeholder fallback is allowed)",
            file=sys.stderr,
        )
        return 1
    if not out_path or not marker_path:
        print(
            "::error::pack_lead_diff: LEAD_DIFF_OUT/LEAD_DIFF_MARKER_OUT missing — fail-closed",
            file=sys.stderr,
        )
        return 1
    if not (repo_dir / ".git").exists():
        print(
            f"::error::pack_lead_diff: repo dir {repo_dir} has no .git — fail-closed",
            file=sys.stderr,
        )
        return 1
    if not redact_helper.exists():
        print(
            f"::error::pack_lead_diff: redact helper missing: {redact_helper} — fail-closed",
            file=sys.stderr,
        )
        return 1
    try:
        cap = _cap_from_env()
        redact = _make_redactor(redact_helper)
        out_bytes, folds, omitted, original_bytes = pack(
            repo_dir, merge_base, head_ref, cap, redact
        )
    except PackError as exc:
        print(f"::error::pack_lead_diff: {exc}", file=sys.stderr)
        return 1

    # 字节面落盘（_truncate_to_cap 硬夹后的产物直写，绝不经 replace 重编码
    # 膨胀反超 cap——run_lead 所有权守卫的物理前提）。
    Path(out_path).write_bytes(out_bytes)
    all_ranges: list[dict[str, object]] = []
    for r in folds:
        all_ranges.append(
            {
                "path": r["path"],
                "start_line": r["start"],
                "end_line": r["end"],
                "reason": "large_func_fallback",
            }
        )
    for r in omitted:
        all_ranges.append(
            {
                "path": r["path"],
                "start_line": r["start"],
                "end_line": r["end"],
                "reason": "byte_cap_exceeded",
            }
        )
    if all_ranges:
        lines = _serialize_marker("true", original_bytes, cap, int(time.time()), all_ranges)
        Path(marker_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        f"pack_lead_diff: original_bytes={original_bytes} out_bytes="
        f"{len(out_bytes)} cap={cap} folds={len(folds)} "
        f"omitted={len(omitted)}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
