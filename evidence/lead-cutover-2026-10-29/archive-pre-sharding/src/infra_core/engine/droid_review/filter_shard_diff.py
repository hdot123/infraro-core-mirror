#!/usr/bin/env python3
"""按 v2 行区间条目过滤整文件 diff → 行段 diff（run_shard.sh 消费端）。

输入：整文件 `git diff <merge_base>...HEAD -- <files>` 输出 + 原始 SHARD_FILES
JSON（双格式：字符串条目 = 全文件；对象条目 {path, ranges:[[s,e],...]}）。

区间语义（契约冻结）：1-based、双端包含、行号一律是 PR head 文件绝对行号。
过滤规则：hunk 内仅保留「新区侧行落在任一区间内」的 +/上下文行；- 行跟随
所在 hunk 的保留判定（hunk 含任一区间内新侧行则整段保留，含全部 - 行——
发布端 dedup/baseline 锚依赖上下文与删除行完整可见）。

hunk 头 @@ -a,b +c,d 原样保留：+c,d 是 head 绝对行号的事实来源，findings
行锚（publish_findings.py dedup 键 (file, line, message)、adjudicated
baseline ±radius 窗口匹配）依赖它逐字节稳定。同文件相邻区间在 hunk 内拼接
输出，不产生重复的新侧行。

回退（fail toward more review，宁多审不漏审）：条目/区间非法（s<1 或 e<s）
→ 该路径按全文件处理（不过滤）；已删除文件 diff 块无 +++ b/ 头 → 天然按
全文件保留。区间内无变更 → 输出可为空 diff（属正常，由调用方按空 diff
出口处理）。
"""

from __future__ import annotations

import json
import re
import sys

_HUNK_HEADER_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def _merge_ranges(raw: list[object]) -> list[tuple[int, int]] | None:
    """合并重叠/相邻区间；含任何非法区间 → None（调用方回退全文件）。"""
    parsed: list[list[int]] = []
    for r in raw:
        try:
            if not isinstance(r, (list, tuple)) or len(r) != 2:
                return None
            s, e = int(r[0]), int(r[1])
        except (TypeError, ValueError):
            return None
        if s < 1 or e < s:
            return None
        parsed.append([s, e])
    parsed.sort()
    out: list[list[int]] = []
    for s, e in parsed:
        if out and s <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(s, e) for s, e in out]


def _validated_ranges(raw_by_path: dict[str, list[object]]) -> dict[str, list[tuple[int, int]]]:
    """原始区间按路径校验合并；任一区间非法 → 整路径回退全文件（告警）。"""
    ranges: dict[str, list[tuple[int, int]]] = {}
    for path, raw in raw_by_path.items():
        merged = _merge_ranges(raw)
        if merged is None:
            print(
                f"Warning: invalid ranges for {path!r} — whole-file diff for "
                "this path (fail toward more review)",
                file=sys.stderr,
            )
            continue
        ranges[path] = merged
    return ranges


def parse_ranges(shard_files_json: str) -> dict[str, list[tuple[int, int]]]:
    """SHARD_FILES（双格式数组）→ {path: 合并后区间}。

    只收集带合法 ranges 的对象条目；字符串条目与无 ranges 的对象条目（=
    全文件）不产生过滤。同路径多条目的区间合并后再校验——任一区间非法则
    整路径回退全文件。
    """
    entries = json.loads(shard_files_json)
    if not isinstance(entries, list):
        return {}
    raw_by_path: dict[str, list[object]] = {}
    for item in entries:
        if not isinstance(item, dict):
            continue
        raw = item.get("ranges")
        if not raw:
            continue
        path = item.get("path")
        if not isinstance(raw, list):
            # truthy 非可迭代（如 "ranges": 5）会让 extend 抛 TypeError 绕过
            # 校验回退；按非法载荷处理 → 该路径回退全文件。
            print(
                f"Warning: ranges for {path!r} is not a list — whole-file diff "
                "for this path (fail toward more review)",
                file=sys.stderr,
            )
            continue
        if not isinstance(path, str) or not path:
            print(
                f"Warning: ranges entry with invalid path {path!r} — whole-file "
                "diff for this path (fail toward more review)",
                file=sys.stderr,
            )
            continue
        raw_by_path.setdefault(path, []).extend(raw)
    return _validated_ranges(raw_by_path)


def _in_ranges(ranges: list[tuple[int, int]], line: int) -> bool:
    for s, e in ranges:
        if s <= line <= e:
            return True
        if s > line:
            break
    return False


def _filter_hunk(
    hunk_header: str, hunk_body: list[str], ranges: list[tuple[int, int]]
) -> list[str]:
    """hunk 保留判定：至少一条新区侧行（+/上下文）落在区间内才保留。

    保留时 - 行与 \\ No newline 随行保留（上下文与删除侧完整可见——发布端
    baseline 窗口哈希与 review 语义依赖）；无任何区间内新侧行 → 整个 hunk
    丢弃（- 行不单独构成保留理由，否则区间外变更会以孤行 - 漏进来）。
    hunk 头原样返回（+c,d 是 head 绝对行号事实源）。
    """
    match = _HUNK_HEADER_RE.match(hunk_header)
    if match is None:
        return []
    new_start = int(match.group(1))
    new_line = new_start
    kept: list[str] = []
    has_in_range_new_side = False
    has_reviewable_new_side = False
    last_kept_index = -1  # kept 中最近一条 +/上下文 源行的位置（\ 标记归属判定）
    for body_line in hunk_body:
        marker = body_line[0] if body_line else " "
        if marker == "\\":
            # \ No newline 标记只跟随其前一条被保留的 +/上下文 源行；源行被
            # 过滤掉时重挂会谎称保留行缺换行，破坏发布端锚依赖的字节稳定。
            if last_kept_index >= 0:
                kept.append(body_line)
        elif marker == "-":
            kept.append(body_line)
        else:
            has_reviewable_new_side = True
            if _in_ranges(ranges, new_line):
                kept.append(body_line)
                last_kept_index = len(kept) - 1
                has_in_range_new_side = True
            new_line += 1
    if not has_in_range_new_side:
        if not has_reviewable_new_side:
            # 纯删除 hunk（无 +/上下文行）：删除点在 head 的落位是 new_start，
            # 落在区间内即区间内变更（宁多审不漏审）
            if _in_ranges(ranges, new_start):
                return [hunk_header, *kept]
        return []
    return [hunk_header, *kept]


def _filtered_file(header: list[str], body: list[str], ranges: list[tuple[int, int]]) -> list[str]:
    kept: list[str] = []
    k, m = 0, len(body)
    while k < m:
        if not _HUNK_HEADER_RE.match(body[k]):
            k += 1
            continue
        hunk_header = body[k]
        hunk_body: list[str] = []
        k2 = k + 1
        while k2 < m and not _HUNK_HEADER_RE.match(body[k2]):
            hunk_body.append(body[k2])
            k2 += 1
        kept.extend(_filter_hunk(hunk_header, hunk_body, ranges))
        k = k2
    if not kept:
        return []
    return [*header, *kept]


def filter_diff(full_diff: str, ranges: dict[str, list[tuple[int, int]]]) -> str:
    """整文件 diff → 行段 diff；ranges 为空时逐字节原样返回。"""
    if not ranges:
        return full_diff
    # 只按 \n 切行：str.splitlines 会把 \f\v\x85\u2028\u2029 与孤立 \r 也当
    # 行界，含这些字符的变更行会被切成碎片——碎片各自按新侧行计数，行号
    # 记账漂移且区间内真实行可能被静默丢弃（review 覆盖率倒挂）。
    lines = full_diff.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
        had_final_newline = True
    else:
        had_final_newline = False
    out: list[str] = []
    i, n = 0, len(lines)
    while i < n:
        if not lines[i].startswith("diff --git "):
            out.append(lines[i])
            i += 1
            continue
        # 文件头 = 到 +++ 行（含）；mode-only/rename 元数据块可能无 +++，
        # 块止于下一个 diff --git。path 取 +++ b/<path>（/dev/null = 删除，
        # 不在 ranges → 整块保留 = 删除文件天然全文件回退）。
        j = i + 1
        while j < n and not lines[j].startswith(("+++ ", "diff --git ")):
            j += 1
        header_end = j + 1 if j < n and lines[j].startswith("+++ ") else j
        block_end = header_end
        while block_end < n and not lines[block_end].startswith("diff --git "):
            block_end += 1
        header = lines[i:header_end]
        body = lines[header_end:block_end]
        path = next((h[6:] for h in header if h.startswith("+++ b/")), "")
        file_ranges = ranges.get(path)
        if file_ranges is None:
            out.extend(header)
            out.extend(body)
        else:
            out.extend(_filtered_file(header, body, file_ranges))
        i = block_end
    # 重组时恢复原输入的末尾换行事实（split("\n") 语义下逐字节回放）。
    # 空结果（全部内容被过滤）= ""：尾部换行事实属于最后一行，行没了换行
    # 也不单独保留。
    if not out:
        return ""
    return "\n".join(out) + ("\n" if had_final_newline else "")


def _tsv_unescape(field: str) -> str:
    r"""还原 jq @tsv 对字段的转义（\\ → \，\\t\\n\\r → 控制字符）。

    run_shard.sh 的 TSV 由 jq @tsv 产出：路径中的反斜杠/制表符/换行会被
    转义成字面 \\ 序列；不还原则 path 键永不匹配 diff 头（区间过滤静默
    失效 → 悄然回退全文件）。@tsv 转义表无其他序列，逐个替换即完备。
    """
    out: list[str] = []
    i, n = 0, len(field)
    while i < n:
        ch = field[i]
        if ch == "\\" and i + 1 < n:
            nxt = field[i + 1]
            if nxt == "t":
                out.append("\t")
                i += 2
                continue
            if nxt == "n":
                out.append("\n")
                i += 2
                continue
            if nxt == "r":
                out.append("\r")
                i += 2
                continue
            if nxt == "\\":
                out.append("\\")
                i += 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def parse_entries_tsv(text: str) -> dict[str, list[tuple[int, int]]]:
    """run_shard.sh 的 RANGE_ENTRIES_FILE 格式（jq @tsv：path<TAB>ranges JSON
    字面量，每行一条）→ {path: 合并后区间}。非法 ranges 行 → 整路径回退
    全文件（fail toward more review）——与 parse_ranges 的「任一非法即毒化
    整路径」同口径：跳过单行会让同路径多行场景残留部分区间，坏行覆盖的
    hunk 被静默丢弃（部分覆盖比零覆盖更隐蔽）。"""
    raw_by_path: dict[str, list[object]] = {}
    poisoned: set[str] = set()
    for row in text.split("\n"):
        path, _, raw = row.partition("\t")
        if not path or not raw.strip():
            continue
        path = _tsv_unescape(path)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            print(
                f"Warning: unparseable ranges for {path!r} — whole-file diff for "
                "this path (fail toward more review)",
                file=sys.stderr,
            )
            poisoned.add(path)
            continue
        if not isinstance(parsed, list) or not parsed:
            # 非列表 / 空列表 = 非法区间载荷：注册零区间会让 filter_diff 静默
            # 丢弃该路径全部 hunk（零审查覆盖）；毒化整路径 → 回退全文件。
            print(
                f"Warning: ranges for {path!r} is not a non-empty list — "
                "whole-file diff for this path (fail toward more review)",
                file=sys.stderr,
            )
            poisoned.add(path)
            continue
        raw_by_path.setdefault(path, []).extend(parsed)
    for path in poisoned:
        raw_by_path.pop(path, None)
    return _validated_ranges(raw_by_path)


def main() -> None:
    if len(sys.argv) != 4:
        print(
            "Usage: filter_shard_diff.py <full_diff> <out_diff> <range_entries_tsv>",
            file=sys.stderr,
        )
        sys.exit(2)
    try:
        # newline=""：禁用 universal newlines——CRLF/孤立 \r 必须原样进
        # split("\n") 记账（newline=None 会把 \r\n/\r 翻译成 \n，内容行的
        # 裸 \r 变成假行界，新侧行号漂移 → 区间内真实变更被静默丢弃）。
        with open(sys.argv[3], encoding="utf-8", errors="replace", newline="") as fh:
            ranges = parse_entries_tsv(fh.read())
        with open(sys.argv[1], encoding="utf-8", errors="replace", newline="") as fh:
            full_diff = fh.read()
    except OSError as e:
        print(f"ERROR: filter_shard_diff.py: {e}", file=sys.stderr)
        sys.exit(2)
    filtered = filter_diff(full_diff, ranges)
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as fh:
        fh.write(filtered)
    sys.exit(0)


if __name__ == "__main__":
    main()
