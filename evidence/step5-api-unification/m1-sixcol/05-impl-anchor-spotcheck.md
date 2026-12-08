# 实现锚抽查核对记录（VAL-M1-006 抽查，2026-11-24，step5-m1-six-column）

抽查口径：测试侧独立 AST 复算（不读生成器推导），与 11 号件锚表行比对。
re-export 形态（extract_anchor.extract_linkback_anchor）按守卫 _defined_symbols 同构语义锚到 re-export 行。

| 模块 | 登记 api 符号 | 期望（AST 复算） | 锚表值（生成器推导） | 一致 |
|---|---|---|---|---|
| M-GOV | `infra_core.governance.check_governance` | `src/infra_core/governance.py:61` | 见锚表 | ✓ |
| M-CAP | `infra_core.engine.inflight_cap.is_evolution_card_title` | `src/infra_core/engine/inflight_cap.py:387` | 见锚表 | ✓ |
| M-CAP | `infra_core.engine.inflight_cap.extract_infra_ids` | `src/infra_core/engine/inflight_cap.py:145` | 见锚表 | ✓ |
| M-CAP | `infra_core.engine.inflight_cap.unreserve_release_pending` | `src/infra_core/engine/inflight_cap.py:1060` | 见锚表 | ✓ |
| M-CAP | `infra_core.engine.inflight_cap.authorize_slot_release_trigger` | `src/infra_core/engine/inflight_cap.py:195` | 见锚表 | ✓ |
| M-DAR | `src/infra_core/engine/droid_review/adapt_validated.py#adapt_validated` | `src/infra_core/engine/droid_review/adapt_validated.py:74` | 见锚表 | ✓ |
| M-HOOK | `src/infra_core/engine/extract_anchor.py#extract_linkback_anchor` | `src/infra_core/engine/extract_anchor.py:29` | 见锚表 | ✓ |
| M-HOOK | `src/infra_core/engine/extract_anchor.py#fetch_comments` | `src/infra_core/engine/extract_anchor.py:32` | 见锚表 | ✓ |

抽查 8 项，一致 8 项。
全部一致 —— 实现锚与 AST 实际定义位置一致（生成器解析，非手抄）。
