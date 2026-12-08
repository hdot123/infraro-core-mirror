# VAL-P8-T5 · fail-open 收敛首批（kill-switch 门控语义复核 + budget-guard 缺口化）+ watchdog cron 停摆观察

**病单**：T5 fail-open 偏好散布（watchdog 杀开关未设即跑 / queue-controller 未设即跑 / budget-guard 拉不到按 0 算）；批0 移交观察项：watchdog cron '11,41' 交付自 09:11Z 起停摆（VAL-P8-LOCK §4.1 在案）。

## 一、翻值后语义复核（方向一致性）

批0 翻值后（WATCHDOG_KILL_SWITCH=enabled / PR_QUEUE_KILL_SWITCH=enabled）与批3 改向后的语义矩阵：

| vars 现值 | watchdog（5 job + 步内双保险） | queue-controller（queue-tick） | 语义 |
|---|---|---|---|
| 未设/空 | `(vars.X \|\| 'enabled') != 'enabled'` → 真 → **skip（停）** | 同 | 默认停（fail-closed 改向后） |
| **=enabled** | → 假 → **skip（停）**——enabled=**止血停位** | 同 | 显式停 |
| **=disabled（或任何非 enabled 值）** | → 真 → 门过、事件门继续 | 同 | **唯一开位** |

〔勘误 2026-11-08，scrutiny r1〕本节原稿矩阵第二行写作「=enabled（=「该件在役」）→ 显式开」，与门表达式真值表**相反**：`(vars.X || 'enabled') != 'enabled'` 对 enabled 求值为假→skip。正确语义（上表已更正）：**开位=任何非 enabled 值（如 disabled）；enabled=止血停位；未设=fail-closed 停**。同轮本 VAL §三 实测（20:10Z/15:53Z 两 tick vars=enabled 全 skipped）本已自证 enabled=停，原稿判定段与之自相矛盾——scrutiny 据表达式+§三 实测定谳改正。对齐先例：`pr-queue-controller.yml:33-36` 注释。

**翻值后方向一致性判定（勘误后重述）**：批0 翻值把两 vars 置 enabled，改向后 enabled 正是停位——批0 止血目标（停）在「未设（默认停）/翻值（enabled=停）/改向（表达式对未设态闭合）」三种世界均成立。开位动作=把 vars 设为 disabled（或任意非 enabled 值）。

**反直觉变量名修正建议（勘误后重新表述）**（记名呈大哥，未动代码）：
1. `WATCHDOG_KILL_SWITCH` / `PR_QUEUE_KILL_SWITCH`：现语义下 enabled=停、非 enabled=跑——「kill switch」直觉（设了=停）只在值=enabled 时成立，设 disabled（开位）反而是「解除 kill」。建议改名 `WATCHDOG_ENABLED` / `PR_QUEUE_ENABLED`（值语义反转：enabled=跑、未设/其他=停，与 BOARD_SYNC_ENABLED 样板同向）或保留旧名+文件头释义——本批已落文件头释义（方向勘误后释义已改正确版）。改名属 vars 迁移（消费面 watch 两件+handlers 两 job+queue-tick），建议归刀位与「审查线重开」窗口同批做（重开本就要动 vars，一次改对）。
2. `MERGE_BOARD_ENABLED=disabled` 在批0 翻值后即停位（该件形制本就 == 'enabled' 才跑，方向正确无倒置）——重开老三件评审时按「审查线重开」窗口一并处理（属批0 回滚路径，VAL-P8-LOCK 在案，本批不动）。

## 二、budget-guard 缺口化（不再按 0 显健康）

**病单面**：M23「逐 run timing 拉取失败按 0 分钟计（注释自认 fail-open）——token 权限收窄后周报显示 0 分钟『健康』，超限永不触发」。

**修法**（actions-budget-guard.yml）：
1. 失败 run 计费分钟记**缺失哨兵 -1**（不再置 0）；
2. awk 聚合：`if ($5>=0) b[$1]+=$5; else g[$1]++`——gap run 排除出阈值求值（缺失 ≠ 0），逐仓 gap 计数；
3. 汇总表新增 **unbilled runs (gap)** 列 + TIMING_NOTE 措辞从「counted as 0 billed minutes」改为「billed minutes **missing (gap)** for <repos> — per-repo/total billed thresholds are **UNDER-ESTIMATED** for those repos, **not healthy**」；
4. 新增 `TIMING_GAP_REPOS` 逐仓名点名（与 FAILED_FETCH 同型）；
5. 顺手修（T4 病单点名「仓数 27/25/27 三处不一致」）：`Repos scanned: ${FETCHED_OK}/27` → `/25`（25 仓清单为准）——全文件三处口径一致。

**测试**（test_budget_guard_recovery_close.py，TDD 先改红后绿）：`test_timing_failure_records_gap_not_zero`（-1 哨兵/awk 排除/REPOS 点名）+ `test_summary_labels_gap_as_underestimate`（UNDER-ESTIMATED 锚/gap 列/25 分母）——12 passed。

**刀位记名项**（本批不做，依裁定边界）：M23「超限唯一动作是开 Issue 无拦截力」——guard 告警力→拦截力改造归刀位；缺口化已消除「0 显健康」误导面，拦截面另刀。

## 三、watchdog cron 停摆观察（批0 移交观察项收口）

**移交口径**：cron '11,41' 交付自 2026-11-07 09:11Z 起停摆（翻值前已停、GitHub 侧漏排，Branch Cleanup 同窗正常——VAL-P8-LOCK §4.1）。

**本批复核实测**（gh run list --workflow droid-review-watchdog.yml --event schedule，2026-11-07T21:52Z）：

```
2026-11-07T20:10:04Z skipped   ← 恢复交付（门控 skip=预期：翻值后语义）
2026-11-07T15:53:53Z skipped   ← 恢复交付
2026-11-07T09:11:51Z success   ← 停摆前最后 tick
2026-11-07T02:19:25Z success
```

对照 Branch Cleanup（同窗 schedule 面）：

```
2026-11-07T19:08:54Z success
2026-11-07T14:29:45Z success
2026-11-07T07:55:36Z success   ← 间隔 6.5h
2026-11-07T01:23:47Z success   ← 间隔 6.5h
```

**判定：无需记刀位**——
1. 交付已恢复（15:53Z/20:10Z 两 tick 到达且按门控 skip=翻值后预期形态）；
2. 停摆窗与 Branch Cleanup 的稀疏投递（名义高频 cron 实测 6.5h 级间隔，auto-merge 文件头 :84 既有同类观测「名义 */30 实测约每天 4.8 次」）同构——属 GitHub schedule 平台投递节流，非 watchdog 专属故障；
3. 09:11Z→15:53Z 间 11 个名义 tick 丢失与 branch-cleanup 同窗丢失量级一致（同仓 schedule 面整体受节流）。
**残余观察建议**（记名非刀位）：若后续再次出现 >6h 零交付且其他 schedule 面正常交付的孤立停摆，再升级改 cron 分钟位或报 support（本窗证据不支持）。

## 四、验证记录（2026-11-08 本机）

- `pytest tests/test_budget_guard_recovery_close.py -q --no-cov` → 12 passed
- `pytest tests/test_droid_review_watchdog_contract.py tests/test_droid_review_watchdog_quota_sweep.py tests/test_cancel_on_pr_closed.py tests/test_governance_constitution_integrity.py tests/test_droid_absence_sentinel.py -q --no-cov` → 36+19+28+13+10 passed（G1 门方向改向的全契约面复核）
- `pytest tests/test_pr_queue_controller.py -q --no-cov` → 12 passed（含新 `test_kill_switch_fail_closed_direction`）
- `actionlint` 全仓 clean
- gh run 元数据复核（上表引文）

## 五、镜像

仓内镜像：`evidence/p8/batch3-system-locks/VAL-P8-T5.md`。
