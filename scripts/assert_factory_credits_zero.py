#!/usr/bin/env python3
"""factory_credits 断言（修复单步骤③）—— droid-task 执行腿 BYOM-only 机器校验。

消费对象：Execute droid 步 `droid exec --output-format json | tee
/tmp/droid-output.json` 的 JSONL 事件流。最终事件行（type=result）带 usage 段；
usage.factory_credits 是 Factory 收费通道的实付计数——BYOM-only（CF AI Gateway
go-github 链路）要求它为 0，非 0 即代表模型推理走了 Factory 计费（模型接线失效
的机器可见信号；接线前实帧 run 43357755307 实证 factory_credits=12663）。

断言口径（三重，任一触发即红 exit 1）：
1. usage.factory_credits != 0 → 直接红（Factory 通道实付）；
2. 流里无 type=result 事件行（agent 半途死、输出被截）→ 红：无 usage 可断言，
   BYOM-only 未被证明；
3. result 事件无 usage 段或 factory_credits 键非数值 → 红：计费通道不可核。

绿拍（exit 0）：factory_credits == 0，摘要行打 credits/token 计数留痕 run 日志。
可选 argv[1] 覆盖输入路径（历史 run 日志回放断言用）；缺省消费执行腿 tee 面本尊。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Iterator, cast

# tee 面/回放面均消费运行期产出路径；/tmp 为 runner 侧既有 tee 约定，非敏感数据
# （同 error_patterns 先例：字面即检测面本体，行注豁免）。
OUTPUT_PATH = Path("/tmp/droid-output.json")  # nosec B108


DECODER = json.JSONDecoder()


def _decode_line(line: str) -> dict[str, object] | None:
    """Decode one JSON object from a line, tolerating log-format prefixes.

    Live tee face lines are pure JSONL. Raw Actions log lines carry an
    ISO-8601 timestamp prefix before the payload — strip to the first '{'
    and decode from there; anything still undecodable is skipped.
    """
    try:
        return cast("dict[str, object] | None", json.loads(line))
    except json.JSONDecodeError:
        pass
    brace = line.find("{")
    if brace < 0:
        return None
    try:
        obj, _ = DECODER.raw_decode(line[brace:])
        return cast("dict[str, object]", obj)
    except json.JSONDecodeError:
        return None


def _iter_json_events(text: str) -> Iterator[dict[str, object]]:
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        obj = _decode_line(line)
        if isinstance(obj, dict):
            yield obj


def main() -> int:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else OUTPUT_PATH

    if not output.is_file():
        print(
            f"::error::factory_credits assertion RED: {output} missing — droid exec "
            "output stream absent, usage unverifiable"
        )
        return 1

    events = list(_iter_json_events(output.read_text(encoding="utf-8", errors="replace")))
    results = [e for e in events if e.get("type") == "result"]

    if not results:
        print(
            "::error::factory_credits assertion RED: no result event in droid exec "
            "output — usage segment absent (agent died mid-run or stream truncated); "
            "BYOM-only unproven"
        )
        return 1

    usage = results[-1].get("usage")
    if not isinstance(usage, dict):
        print(
            "::error::factory_credits assertion RED: result event carries no usage "
            "segment — billing channel unverifiable"
        )
        return 1

    credits = usage.get("factory_credits")
    if isinstance(credits, bool) or not isinstance(credits, (int, float)):
        print(
            "::error::factory_credits assertion RED: usage.factory_credits missing or "
            f"non-numeric (got {credits!r}) — billing channel unverifiable"
        )
        return 1

    if credits != 0:
        print(
            "::error::factory_credits assertion RED: usage.factory_credits="
            f"{credits} (expected 0) — model inference billed through Factory "
            "credits channel; BYOM model wiring not in effect"
        )
        return 1

    print(
        "✓ factory_credits assertion GREEN: usage.factory_credits=0 — inference "
        "routed via BYOM gateway (not Factory-billed); "
        f"input_tokens={usage.get('input_tokens')} "
        f"output_tokens={usage.get('output_tokens')}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
