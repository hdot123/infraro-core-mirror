# 纠偏口径覆盖表（6 条逐条，A-P0-03）

> 正本：`~/.factory/missions/2b63fb12-1fbb-443d-89e4-ddbdeb416027/library/census-gotchas.md`（scrutiny r1-r4 复核纠偏）。行为冻结基线按纠偏后口径对平，旧叙事零回流。

| # | 纠偏条目 | 对平口径（本快照取值） | 证据锚（仓内实测） | 旧叙事排除 |
|---|---|---|---|---|
| ① | 帽闸「满帽 defer」不可达，放行腿 slots_available 在跑 | `.github/workflows/droid-task.yml:333-337` 的 `if` 钉 `kind == 'linear-gateway'`，Validate 步 `:142-145` 只放行 `github-frontdoor`，Pre-flight 永不执行（`:11-20` 护栏注释已明标死代码）；但 `cmd_release` 仍统计在飞 PR＋预留，`slots_available(count+reservation, max_n)` 决定放行张数，满额 `select_release_candidates` 在 `slots <= 0` 直接返回空表 | `src/infra_core/engine/inflight_cap.py:1535`、`:1580`、`:703-704`；裁定 #5 保留死代码 | 「无帽」零回流：不可达≠无帽，放行端准入门在跑 |
| ② | 老管线现行合并执行体 | 现行＝`auto-merge-pipeline.yml:1017-1040` → composite `actions/auto-merge` → `action.yml:260`（`gh pr merge --squash --delete-branch`）；`auto-merge.yml:36-49` 的 `gh pr merge --auto --squash` 是未激活的阶段 2 规划 | `actions/auto-merge/action.yml:260`（实测该行即 squash 命令） | 「阶段 2 挂单为现行合并」零回流 |
| ③ | BYOM action 三调用点 | `.github/workflows/droid-task.yml:278`、`droid-review-lead.yml:353`（pass-1 lead）、`:746`（pass-2 validator）；后两处 `with:` 不带 `byom-model`，落 action 默认值 `custom:DeepSeek-V4.1-Flash-Go`（`action.yml:12-15`）。五模式 rg 查不到调用边，须 `rg -n 'uses:.*setup-byom-go-github'` | 三个 `uses:` 行实测均在；裁定 #7 下默认 id 属路由名 | 三调用点漏计零回流 |
| ④ | E7 Mac 活副本 1448 行 vs 仓副本 1566 行 | Mac 活副本 `~/.factory/webhook/scripts/trigger-droid.sh` 1448 行、缺 HOOK-F-07 route_repo memo 与 HOOK-F-09 `_json_tool`；仓副本 `webhook-scripts/trigger-droid.sh` 1566 行，仓为真源（`sync-webhook-scripts.sh:2`）；`docs/governance/external-parts-registry.md:24` 的「零 diff」已失实 | 裁定 #6：更正登记为「已漂移／仓为真源」；生产活副本重同步列另案 | 「与仓副本零 diff」零回流（仅历史引述处标注为失实） |
| ⑤ | doc-lane AST 同步锁测试锚 | `tests/test_board_sync_workflow.py:5158` 的 `test_is_whitelisted_body_matches_check_doc_lane`（`ast.dump` 函数体逐节点相等）；同类名 `TestDocLaneMergeSkip` 另在 `tests/test_auto_merge_workflow_contract.py:278` | `tests/test_board_sync_workflow.py:5158-5160` 实测原文 | 卷宗「待核」旧叙事由本表收口，不复述 |
| ⑥ | L5 补发不取 claim | `reconcile-evolution.sh:1696-1698` 的 `bash trigger-droid.sh create Issue … \|\| true` 前不取 claim（`ledger_claim` 全文唯一在 `:907` GAP-A 段）；trigger-droid 的演化卡守卫 `:884` 先于账本块 `:940-952`，账本块以 `! evolution_is_evolution_card` 为门；失败后下个 :15/:45 tick 重评重发（`:1701-1702`） | `lib/dispatch-ledger.sh:162,196`（去重只拦成功后的重投递，claim 不裁决派发去重） | 「claim 后跳过」零回流（卷宗 `census-failure-surface.md:186,733,735` 旧叙事不照抄） |

## 补充口径（随裁定 #7 落字，非第 7 条）

- **`custom:` 别名算路由名**：`custom:Hy3-Go-([REDACTED-HOST])`／`claude-sonnet-5` 按 ROUTE-ONLY 记，`gateway-patrol.sh:22-23` 不构成越线；`lead_session.sh:27` 的 `deepseek-v4.1-flash` 仍按 FALLBACK-LITERAL 失败面残面记（只登记不修）。 dispatch-snapshot.json 的逐条语义字段已按此口径落字。
- **不可达≠无帽**：见 ①，写入 exception-table.md 的 JD-01 注记。
