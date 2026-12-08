# VAL-P8-M3 · 前门空输出放行加固（显式 outputs 默认值 + 下游 skip 显式判定）

**病单**：M3 前门路径放行靠两个永不运行步骤的空输出偶然成立——Linear Gate A /
Inflight cap 两步 if 恒 skipped、outputs 恒空串，下游放行条件 `skip != 'true'`
对空串恒真。后人给这两步补默认输出或改 if 语义，前门单将步步 skipped 且 run
报绿——全线静默停摆。

**修法（聚合步单点判定）**：

1. **新增聚合步** `Gate verdict (explicit aggregator)`（droid-task.yml:450-473，
   id=gates，`if: always()`——skipped 闸不阻断判定）：
   - env 注入两闸 skip 输出（`LINEAR_SKIP`/`INFLIGHT_SKIP`）。
   - 显式判定契约：仅两闸的**显式** `skip=true` 拦停（Gate A completed 短路 /
     帽闸 defer 满帽）；空串或 false = 闸未适用或闸放行。
   - 收敛输出：`go=true|false`（缺省路径显式落 false——不再有隐式空串真值）。
   - 零副作用：不 checkout、不访问网络、不拉起 droid。
2. **下游五步改判 `steps.gates.outputs.go == 'true'`**：Budget record / Checkout
   target repo / Configure git identity / Build prompt (github-frontdoor) / Execute
   droid（+ Install developer hat）。原 `linear_gate.outputs.skip != 'true' &&
   inflight_gate.outputs.skip != 'true'` 空串偶然链全数收敛到聚合步单点。

**空串偶然性消除证明**：
- 旧链：`'${{ outputs.skip }}' != 'true'`——skip 未产出（步骤 skipped）时表达式
  字面为 `'' != 'true'` = true。放行成立于「输出不存在」，非「判定通过」。
- 新链：`steps.gates.outputs.go == 'true'`——go 由聚合步在 always() 下**无条件
  产出**（显式 echo 到 GITHUB_OUTPUT，两分支各一）；下游要求显式 true 字面。
  聚合步自身失败（不可能：纯 echo）或漏产出时下游条件为假=fail-closed 方向。
- 后人回归场景推演：若未来有人给 Gate A 补默认输出 `skip=false`，旧链行为不变
  （false != true = 放行，巧合继续）；新链同样放行（go=true）——差异在于未来
  若有人改 Gate A 语义为「缺省即拦停」（补 skip=true 默认值），新链下聚合步如实
  拦停（线性 single point），不会出现「改了闸却全线照跑」的静默漂移：判定点唯一，
  闸语义变化必然经过聚合步。

**前门 smoke 两路验证**：
- **正常放行路**：github-frontdoor 单（无 team_key、两闸 if 不命中）→ 聚合步
  LINEAR_SKIP='' INFLIGHT_SKIP='' → go=true → 下游全链（budget/checkout/identity/
  prompt/hat/execute）可达。载体：`TestLinearGateAHardGate::test_execute_and_prompt_steps_gated_by_skip`
  + `TestFrontdoorKindSurface::test_build_prompt_frontdoor_condition` +
  `TestDroidTaskBudgetStepContract::test_gate_a_condition_chain_includes_inflight`
  （逐字节条件链锁，test_record_dispatch.py）+ `TestDroidTaskInflightWorkflowContract::test_execute_gated_by_inflight_skip`。
- **skipped fail-closed 路**：linear-gateway 假设单（历史形态；现被白名单前置拒绝，
  两闸条件为字节冻结死条件）→ Gate A completed → skip=true → 聚合步 go=false →
  下游全 skip。载体：聚合步 run 逻辑的显式 `skip=true → go=false` 分支 +
  `test_inflight_cap_gate_condition_scoped_to_old_kinds`（闸条件钉死不变）。
  注：白名单拦停在 Validate 步（聚合步之前），live 世界里老 kind 单根本到不了
  两闸；fail-closed 路的闸拦停语义由字节冻结面+聚合步判定逻辑双锁。

**测试锚**（TDD 先红后绿）：上述四处 + 旧 pin 更新三处（test_droid_task_executor
两处、test_record_dispatch 条件链表、test_inflight_cap_gate 一处）——旧 pin 锁的
就是本件要收敛的空串偶然链，随收敛一并改锁新链。

**验证记录**（2026-11-07，本机）：
- 全量受影响面 `pytest ... 312 passed`（H1/M1/M2 VAL 同列清单）+
  test_board_sync_workflow.py 101 passed（邻域回归）
- `actionlint .github/workflows/droid-task.yml` → clean
