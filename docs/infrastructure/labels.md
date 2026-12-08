# 标签清单 — 机器队列血统（统一异常承接件）

归属：统一异常承接件（Exception Catcher，mission「异常承接机制补全」m2）所用的
Issue 标签契约。真源＝mission AGENTS.md「标签体系」条款＋validation-contract.md
VAL-M2-010。

## 契约

1. 承接件自动立卡/升级只用**机器队列血统**标签（下表）；`needs-triage` 永不自动
   打（人工分诊队列保留面，契约红线，tests/test_exception_catcher.py 与
   tests/test_droid_task_executor.py 双仓锁定）。
2. 缺失标签双机制兜底：
   - **运行时自建**：承接件写面（decide & execute 步）在立卡/升级前对缺失标签
     执行 `gh label create`（already-exists 容忍＝幂等自建）；
   - **施工预建**：本清单即预建源——用既有 `setup-labels.yml`（reusable，幂等
     422 容忍）以 `labels_json` 入参一次性播种（见下方 JSON）。
3. 卡文与评论全中文（仓规）。

## 承接件标签表

| 标签 | 颜色 | 语义 | 现状 |
|---|---|---|---|
| `automation` | 006B75 | 承接件机器队列标（自动立卡通识别锚） | 已存在 |
| `infra-failed` | B60205 | 基础设施/执行器失败承接卡（主线面立卡标签；官方 Linear GitHub App 同名映射同步面） | 缺失 → 预建/运行时自建 |
| `self-heal` | D93F0B | PR 阶段自愈未消承接卡 | 已存在 |
| `rootfix-required` | B60205 | 升级标：滑窗同源失败超阈值 → 强制升级根治工单（卡内 @ 本人＝唯一通知路） | 缺失 → 预建/运行时自建 |

## 预建播种（setup-labels.yml reusable，幂等可重跑）

```json
[
  {"name": "infra-failed", "color": "B60205", "description": "基础设施/执行器失败承接卡（统一异常承接件）"},
  {"name": "rootfix-required", "color": "B60205", "description": "7 天同签名 ≥3 次——强制升级根治工单"},
  {"name": "automation", "color": "006B75", "description": "承接件机器队列标"},
  {"name": "self-heal", "color": "D93F0B", "description": "PR 阶段自愈未消承接卡（统一异常承接件）"}
]
```

调用：`gh workflow run` 触发薄 caller（Setup Labels）携带上述 `labels_json`，
或等价的 `gh api` createLabel 循环（422 already-exists 视为成功跳过）。已存在
标签幂等跳过；重复播种无副作用。

## 禁面

- `needs-triage`：人工分诊队列专用，任何自动路径绝不产出（INFRA-913 风暴期
  曾被误标的历史存量不回改；新卡路径恒机器队列血统）。
- 人工 triage 队列的其他标签（P0-P3、area/* 等）不进承接件自动路径。
