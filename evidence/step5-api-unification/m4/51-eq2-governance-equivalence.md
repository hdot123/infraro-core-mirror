# 51 号件——EQ-2 governance 判定内外语义等价 transcript（VAL-M4-003）

date: 2026-11-26T01:49Z
探针树 main@dca6d4f。仓内侧＝包面 `python -m infra_core.governance`（M-GOV api 注册面）；外侧＝action 面 `actions/governance-check/governance_check.py`（字节孪生分发副本，生产 workflow 消费形）。同版本（字节一致 sha256 a993352c…，本批重算）、同配置（同 DEFAULT_PROTECTED_PATTERNS）、同授权（同 --author 注入）、受控输入（5 行判定表）。

| 行 | 输入 | 包面 exit | action 面 exit | 判定 |
|---|---|---|---|---|
| a | attacker + src/infra_core/engine/inflight_cap.py（保护路径） | 1 | 1 | SAME |
| b | hdot123 + src/infra_core/engine/inflight_cap.py | 0 | 0 | SAME |
| c | hdot123 + docs/x.md（非保护） | 0 | 0 | SAME |
| d | （空作者）+ 保护路径 | 1 | 1 | SAME（fail-closed） |
| e | attacker + .evolution/config.yml（保护路径） | 1 | 1 | SAME |

== 5/5 SAME ==（判定输出文本逐字一致，见 40 号件双载体帧）

判读：governance 判定能力内外（包⇄action 分发副本）同语义同码——M2 双写裁定「行为不退化」在 M4 受控复测成立（VAL-M2-002 的行为面）。空作者行 d 覆盖 fail-closed 边界（author 未知拒绝）。
