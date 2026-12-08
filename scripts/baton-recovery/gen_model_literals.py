#!/usr/bin/env python3
"""第十阶段 · 具体模型字面集 L 生成器（施工期用法，规划期零执行）。

真源（r2 更正，capabilities 文件无别名表）：
  1. .github/actions/setup-byom-go-github/action.yml 的 customModels 块：
     `model` 字段＝路由名，`id` 字段＝custom: 别名（按 #7 算路由名），
     `displayName` / `provider` 等非路由名字段可含具体型号字面。
  2. 本地 settings（~/.claude/settings.json 或施工期等效本地配置）的 model 字段。
  3. webhook-scripts/gateway-patrol.sh 的路由变量赋值行只取「主路由/回退路由」，不抄字面。

用法: python3 gen_model_literals.py <output_path>
输出: 一行一字面（相对路由名白名单 R 的补集），可为空集（空集时扫描器需 canary 负对照证明有效）。
"""

import json
import pathlib
import re
import sys
from typing import Any

ROUTE_PREFIXES = ("dynamic/", "claude-", "deepseek-", "custom:", "anthropic/", "openai/", "google/")
MODEL_FAMILIES = (
    "claude",
    "deepseek",
    "gemini",
    "gpt",
    "opus",
    "sonnet",
    "fable",
    "glm",
    "qwen",
    "mistral",
    "llama",
)


def literals_from(text: str) -> set[str]:
    """只收具体型号字面（family 后随数字或点版本号），裸 family stem 不收。

    裸 stem（deepseek/glm/claude/...）是族群名，不是具体型号，且必然出现在计划书
    自身的路由名白名单文本中（04 章 §二.5 的 R 定义），会造成字面扫描自触发假红
    （scrutiny r3 R3-05）。具体字面必须含版本号数字或点，故族名本身排除。

    白名单窄化（scrutiny r4 B5）：路由前缀白名单 R 只排除**纯路由名**（前缀后无
    版本号数字的值，如 `custom:` 别名、`dynamic/droid-review`、裸 `claude-*` 族
    前缀写法）。**含数字的具体字面永不吞**——即使它以白名单前缀开头（如
    gateway-patrol.sh:23 的 `${...:-<族前缀>-<型号>-5}` 默认值），仍须进 L，
    否则来源 (iii) 的具体字面被整体吞掉、自检假通过。数字判定先于前缀判定；
    前缀只对无数字的值生效。版本点须伴随至少一位数字，裸族名后跟句读标点
    （如 `claude.`）不算具体字面（r4 M6）。
    """
    hits: set[str] = set()
    for m in re.finditer(
        r"(?<![\w/.-])(?:%s)[-a-z0-9.]*" % "|".join(MODEL_FAMILIES), text, re.IGNORECASE
    ):
        s = m.group(0).lower()
        if s in MODEL_FAMILIES:
            continue
        fam = next((f for f in MODEL_FAMILIES if s.startswith(f)), "")
        tail = s[len(fam) :]
        # 具体字面＝族名后随至少一位数字；仅点号（句读标点）不算（r4 M6）
        if not re.search(r"[0-9]", tail):
            continue
        # 含数字的具体字面永不吞：前缀白名单只排除无数字的纯路由名/族前缀（r4 B5）
        if not re.search(r"[0-9]", s) and any(s.startswith(p) for p in ROUTE_PREFIXES):
            continue
        hits.add(s)
    return hits


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: gen_model_literals.py <output_path>", file=sys.stderr)
        return 2
    out: set[str] = set()
    act = pathlib.Path(".github/actions/setup-byom-go-github/action.yml")
    if act.exists():
        text = act.read_text()
        # 只取非路由名字段的值（排除 model/id/baseUrl/apiKey/provider 等路由或配置字段）
        for m in re.finditer(
            r'"(displayName|name|description)"\s*:\s*"([^"]+)"', text, re.IGNORECASE
        ):
            out |= literals_from(m.group(2))
    # 来源 (iii)：gateway-patrol.sh 的路由变量默认值。:22 是 custom: 别名（无数字，
    # 前缀白名单排除，算路由名）；:23 是形如 <族前缀>-<型号>-5 的具体字面，含数字，
    # 必须进入 L（r4 B5 canary：该字面必须被扫描集捕获）。只取 :-默认值 段，不抄整行。
    patrol = pathlib.Path("webhook-scripts/gateway-patrol.sh")
    if patrol.exists():
        for line in patrol.read_text().splitlines():
            pm = re.search(r"\$\{[^:]+:-([^{}\s]+)\}", line)
            if pm:
                out |= literals_from(pm.group(1))
    for rel in (".claude/settings.json", ".factory/settings.json"):
        s = pathlib.Path.home() / rel
        if s.exists():
            try:
                doc = json.loads(s.read_text())
            except json.JSONDecodeError:
                continue

            def walk(node: Any, acc: set[str]) -> None:
                if isinstance(node, dict):
                    for k, v in node.items():
                        if k in ("model", "modelName") and isinstance(v, str):
                            acc |= literals_from(v)
                        else:
                            walk(v, acc)
                elif isinstance(node, list):
                    for v in node:
                        walk(v, acc)

            walk(doc, out)
    dst = pathlib.Path(argv[1])
    dst.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(out)
    dst.write_text("\n".join(ordered) + ("\n" if ordered else ""))
    print(f"GREEN L 生成: {len(ordered)} 字面 -> {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
