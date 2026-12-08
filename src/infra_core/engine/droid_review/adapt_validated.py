#!/usr/bin/env python3
"""adapt_validated.py — Pass 2 validator 产物（review_validated.json）→ findings 适配器。

班长制两段式管线（lead-engine-scripts）的聚合输入桥：validator 的裁决结果
（approved/rejected+reason）转换成 publish_findings.py 消费的 findings 形状。
门禁字段契约不变（publish_findings.REQUIRED_FINDING_FIELDS / VALID_SEVERITIES /
BLOCKING_SEVERITIES 原样沿用——severity 从候选 body 的 [Px] 前缀解析，不是
validator 新增字段）。

映射矩阵（VAL-PIPE-006）：
  - 只取 status == "approved" 的 results 条目；rejected 与任何未知 status
    一律不进 findings（validator 的复核裁决是发布的唯一闸门）。
  - severity ← comment.body 的 [P0]|[P1]|[P2]|[P3] 前缀（大小写敏感，行首
    可选空白）；[security] 标签保留在 message 内（安全发现聚合侧可审计）。
  - 非法/缺失前缀 → 降级 P3 + message 前置 [suspect-prefix] 标记（保守发布，
    不静默丢弃、也不把不可评级内容抬高成 blocking）；前缀吞掉整个 body 时
    message 回退为 suspect 标记 + 原 body（防空 bullet）。
  - file ← comment.path；line ← comment.line（缺省 0 = 文件级锚点，发布器
    inline 校验侧自行落 summary）；message ← body 去掉 [Px] 前缀与首尾空白。
  - 保序：findings 顺序 = results 中 approved 条目顺序。
  - fail-closed：输入不可读/非 JSON/顶层结构非法（非 dict / results 缺键或
    非数组）→ 非零退出；approved 条目 comment 结构非法（非 dict / 空 body）
    → 非零退出（validator 批准过的发现绝不允许静默蒸发——聚合 job 红，
    绝不产出半份 findings 假绿）。

用法：
    adapt_validated.py <review_validated.json> <out_findings.json>
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

# severity 前缀解析（发布器同款枚举；前缀必须紧跟空格或行尾，防 [P1x] 误命中）
_SEVERITY_PREFIX_RE = re.compile(r"^\s*\[(P[0-3])\](?:\s+|$)")
_SUSPECT_MARK = "[suspect-prefix]"
_DEFAULT_LINE = 0


def _parse_finding(comment: Any) -> dict[str, Any] | None:
    """单条 approved comment → findings 元素；comment 结构非法返回 None。

    返回 None 仅用于结构性残缺（非 dict / 无 body）——adapt_validated 对
    approved 条目把 None 升格为 fail-closed（批准过的发现不得静默蒸发，
    round-5 P1）；纯 rejected/未知 status 条目的 comment 不经本函数。
    """
    if not isinstance(comment, dict):
        return None
    body = comment.get("body")
    if not isinstance(body, str) or not body.strip():
        return None
    match = _SEVERITY_PREFIX_RE.match(body)
    if match:
        severity = match.group(1)
        # 前缀吞掉整个 body（如 "[P1]"）→ message 空 bullet 且挤占去重键；
        # 回退 suspect 标记 + 原 body（round-5 P3）
        message = body[match.end() :].strip() or f"{_SUSPECT_MARK} {body.strip()}"
    else:
        severity = "P3"
        message = f"{_SUSPECT_MARK} {body.strip()}"
    line = comment.get("line")
    if not isinstance(line, int) or isinstance(line, bool) or line < 0:
        line = _DEFAULT_LINE
    path = comment.get("path")
    if not isinstance(path, str) or not path:
        path = "unknown"
    return {"severity": severity, "file": path, "line": line, "message": message}


def adapt_validated(validated: dict[str, Any]) -> dict[str, Any]:
    """review_validated dict → findings dict（保序、只收 approved）。

    顶层结构非法（非 dict / results 缺键 / results 非数组）抛 ValueError——
    调用方转 fail-closed。approved 条目 comment 结构非法同样抛 ValueError
    （round-5 P1：批准过的发现静默丢弃 = 门禁侧假绿向量）。
    """
    if not isinstance(validated, dict):
        raise ValueError("review_validated must be a JSON object")
    if "results" not in validated:
        raise ValueError("review_validated.results is required (missing key)")
    results = validated["results"]
    if not isinstance(results, list):
        raise ValueError("review_validated.results must be an array")

    meta = validated.get("meta")
    if not isinstance(meta, dict):
        meta = {}

    findings: list[dict[str, Any]] = []
    for idx, entry in enumerate(results):
        if not isinstance(entry, dict):
            continue
        # 未知 status 一律按 rejected 语义（validator 契约：只有 approved 发布）
        if entry.get("status") != "approved":
            continue
        finding = _parse_finding(entry.get("comment"))
        if finding is None:
            raise ValueError(
                f"approved result #{idx} has structurally invalid comment "
                "(non-dict or empty body) — fail-closed, refusing to drop a "
                "validator-approved finding"
            )
        findings.append(finding)

    return {
        "version": 1,
        # publish_findings.validate_findings 的顶层 schema 键（int；聚合侧按
        # pass 分组用）。findings 字段契约不变，此处仅为门禁校验兼容。
        "shard_id": 0,
        "meta": {
            "repository": meta.get("repository", "unknown"),
            "prNumber": meta.get("prNumber", 0),
            "headSha": meta.get("headSha", ""),
            "validatedAt": meta.get("validatedAt", ""),
        },
        "findings": findings,
    }


def main() -> int:
    if len(sys.argv) != 3:
        print(
            "usage: adapt_validated.py <review_validated.json> <out_findings.json>",
            file=sys.stderr,
        )
        return 2
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        validated = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"::error::adapt_validated: cannot read/parse {src}: {exc}", file=sys.stderr)
        return 1
    try:
        adapted = adapt_validated(validated)
    except ValueError as exc:
        print(f"::error::adapt_validated: invalid structure: {exc}", file=sys.stderr)
        return 1
    out.write_text(json.dumps(adapted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"adapt_validated: {len(adapted['findings'])} findings written to {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
