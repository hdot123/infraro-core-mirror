# C2-CHAR — board-sync 事件腿直合失败定性报告（刀前修复·件4）

**日期**：2026-11-12 ｜ **定性人**：c2-worker（m2-governance）｜ **状态**：定谳完成
**产出纪律**：全部结论带 run 号/commit/逐字日志/逐字 JSON；本报告不施工（board-sync 零代码改动，见 §7 红线自证）；记录缺失处如实明说（§8）。

---

## 0. 定谳结论（先答后证）

1. **#612（PR #611）失败帧**：BEHIND/冲突帧——merge commit cannot be cleanly created；gh_retry 按设计不重试 422 类立即红腿。**实际合入路径＝R2② 事件腿（MERGE_TOKEN 直合）**，冲突消解 commit `f5877612`（08:37:11Z push）后门重评转绿，09:07:47Z 由 run 42788053766 直合成功（逐字 `✓ squash 合并 PR #611（ruleset 放行门绿 + 前门链 + MERGE_TOKEN；…）`）。「另一路在跑合掉」不成立（同窗 14 轮 BS run 逐轮查：仅 1 张 workflow_dispatch tick（42783383824，08:32Z）且同样吃到冲突帧拒合，无任何并发合并帧）。
2. **#639（PR #638）失败帧**：**人机竞态帧**——gh 合并调用在 10:51:15→10:51:30 在途，期间 PR 于 **10:51:24Z 被人工 merge 钮合并**（mergedBy=hdot123）；10:51:30 gh 对已合并 PR 报传输截断 stderr=`EOF`（逐字在案），gh_retry 判不可重试立即红腿。**实际合入路径＝人工 UI merge**（本仓唯一一例）。卡内原定性「瞬态拒绝帧」方向正确但机理落字修正：不是门快照拒绝，是**合并完成后 6 秒窗口内 automation 在途调用撞上状态翻转**；「三并发 run 均未执行 R2 merge」复核成立（4 轮在飞 run 逐轮查：3 张只有 rerun-infra job，1 张主腿 pr_number 解析为空零动作）。
3. **两帧同判：非设计病**（T2 判定见 §6）。现行腿（BS403 根治后）残余失败形态只有两类：①内容冲突帧（automation 依设计不可解、不可越权硬闯）②亚分钟人机竞态帧（判定时刻按设计不可分辨）。两者都不是腿逻辑缺陷。
4. **定性素材三面复核**（§5）：①QG 两帧红＝NOT_READY fail-closed 形态非真红（`failed=[]`、`not_ready=["ci-ok"]` 逐字 JSON 在案）；②workflow_dispatch tick 运维直达口实证有效（PR #648 经 tick queue-guard MERGE_TOKEN 直合，与 R2② 同判定源、零人工合入）；③「base branch policy prohibits」句＝gh 对 ruleset 未放行 PR 的合并尝试输出，A2 窗两轮 tick（43171824193/43173312161）逐字捕获得案——task_id= 缺失时 R2② 静默零动作＋tick 只读重评仍走销账腿撞 ruleset，形成「零诊断值」日志面，属**可观测性缺口（非决策缺陷）**。
5. **新发现（本定性顺带）**：失败帧的「tick 兜底重投」通道**静默断线**——R2④ 立卡步的 dispatch 带 `-F "inputs[pr_number]=$AUTOCARD_PR_NUMBER"`（数值在位），但两帧 + tick 714 均吃 `gh: Invalid value for input 'pr_number' (HTTP 422)`（逐字三例在案）→ 兜底重投从未到达。属同一条腿内「事件丢失检测+重投」补口的实证病灶，挂 §7 补口方向，本单不施工（T2）。

---

## 1. 定性范围与方法

- 对象：#612/#639 两张自愈链自动卡指向的事件腿直合失败帧；实际合入路径逐帧定谳；三条定性素材复核；T2 判定。
- 方法：gh 只读核验（PR/issue/run 日志/check-runs/ruleset GraphQL）＋rg 仓内扫描＋git log 修复史盘点。**零施工**：本件不改 board-sync 任何代码（expectedBehavior「本单 board-sync 代码零第六轮补丁」）。
- 时区口径：全文时间戳均为 UTC（GitHub API 原生），报告落字时点 2026-11-12（Asia/Shanghai 傍晚）。

---

## 2. 帧 1：#612 / PR #611（2026-11-10）

### 2.1 事实基线（BS run 全窗）

| 时点 (UTC) | run | event | 结论 | 说明 |
|---|---|---|---|---|
| 08:18:25 | 42781594336 | workflow_run | **failure** | 失败帧本体（PR 611，head 2916af6） |
| 08:19:01 | — | （autocard） | — | 卡 #612 立起（帧 ts=08:19:01Z，run_id 字段写 unknown） |
| 08:19:00/08:19:01 | 同 run | — | — | tick 兜底 dispatch 吃 HTTP 422（逐字 §2.3） |
| 08:32:02 | 42783383824 | workflow_dispatch | success | tick 重评：queue-guard 撞同款冲突帧拒合（§2.4） |
| 08:37:11 | — | （人工侧） | — | 冲突消解 merge commit `f5877612`（"merge: resolve #610-#611 conflict"） |
| 09:07:47 | 42788053766 | workflow_run | success | **R2② 事件腿直合成功**（合入执行者） |

PR #611 终态：MERGED，mergedAt=2026-11-10T09:07:47Z，mergedBy=hdot123（API 合并者显示=token 属主，实际执行者=board-sync，逐字日志为凭），mergeCommit `98652c5`，head `6be926e`。**卡面「均 MERGED」勘察先行事实复核成立。**

### 2.2 失败原因定谳（逐字）

run 42781594336 步日志尾部（`gh run view --job … --log` 实采）：

```
08:18:58.8292685Z P8-M7 旁路红检留痕：门表外零红实例
08:19:00.5694163Z X Pull request hdot123/infraro-core#611 is not mergeable: the merge commit cannot be cleanly created.
08:19:00.5765556Z gh_retry: 不可重试失败（rc=1）——立即红腿
08:19:00.5792274Z ##[error]Process completed with exit code 1.
```

- 错因＝head（2916af6）与 main 存在不可干净创建的合并冲突（#610/#611 双 PR 并行叠改同批文件）。
- gh_retry 重试面白名单＝403/429/5xx/网络族；「cannot be cleanly created」属参数/状态定值面→按设计立即失败（fail-closed 正确，不是缺陷）。
- 失败后 R2④ 立卡腿正常工作：卡 #612 立起（self-heal 哨兵标签，08:19:03Z `✓ 自动卡已立起`）。

### 2.3 失败帧的兜底重投静默丢失（新发现，逐字）

```
08:19:01.5323682Z gh: Invalid value for input 'pr_number' (HTTP 422)
08:19:01.5364018Z tick 兜底 dispatch 未达（留痕不阻断）
```

立卡步 dispatch 带 `-F "inputs[pr_number]=$AUTOCARD_PR_NUMBER"`，env dump 显示 `AUTOCARD_PR_NUMBER: 611`（数值在位）仍 422。同型 422 在 tick 714（08:33:09Z）与帧 2（§3）重复出现，三例同签名。`|| echo …（留痕不阻断）`把丢投降级为非阻断留痕→无任何卡面/计数反映。**重投通道断线是本帧定性中唯一腿内机制性缺口**（不影响本帧消解：真愈=人工 push）。

### 2.4 合入路径定谳与排他

- 09:07:48.4118448Z run 42788053766 逐字：`✓ squash 合并 PR #611（ruleset 放行门绿 + 前门链 + MERGE_TOKEN；P8-M7 旁路红检留痕：门表外零红实例）`——**合入=R2② 事件腿**。
- 排他：08:18→09:12 全窗 14 轮 BS run 逐轮查（§附录表）；唯一 dispatch tick 714 在 08:32:23.4684038Z 同款 `not mergeable: the merge commit cannot be cleanly created`——冲突帧下任何自动腿都不可达合并，与「合入只能发生在冲突消解之后」互证。
- 卡内原定性复核：**成立**（合入路径、根因、无并发合并帧三点均被独立复核证实；commit `f5877612` 在案：`Merge: 88f3553 2916af6`，即含失败帧 head 2916af6 的消解 merge）。

### 2.5 卡的语义缺陷（登记面，非腿面）

1. 卡 body 台账帧 `run_id: "unknown"`——`build_autocard_frames_block` 对非 int run_id 一律写 unknown（`scripts/board_sync_parse.py:877-890` 类型分支），故障 run 只能靠时刻反查。
2. 卡 title/body PR 号写实（#611 正常）——卡面「PR **#unknown**」旧帧只出现在 builder 的 pr_number 非 int 分支路径（本期两卡未触发，留档防再发）。
3. autocard（merge-autocard 族）**无信号消失自动关单路径**：queue-guard 全清收尾只认 selfheal-prs 族（EXISTING_NUM）；两卡均人工注记销账关闭（#612 关于 11-11T12:47:37Z，#639 关于 11-11T12:48:08Z）。

---

## 3. 帧 2：#639 / PR #638（2026-11-11）

### 3.1 事实基线（BS run 全窗）

| 时点 (UTC) | run | event | 结论 | 说明 |
|---|---|---|---|---|
| 10:46:29 | 43006413403 | workflow_run | success | 仅 rerun-infra job（QG failure 样本归因） |
| 10:49:09 | 43006778444 | workflow_run | success | 仅 rerun-infra job |
| 10:49:45 | 43006859520 | workflow_run | success | 仅 rerun-infra job |
| 10:50:13 | 43006925972 | workflow_run | success | **主腿在飞但 pr_number 解析为空→零动作**（§3.4） |
| 10:50:54 | 43007021897 | workflow_run | **failure** | 失败帧本体（PR 638，head 4d548f0） |
| 10:51:24 | — | （人工） | — | **PR #638 被人工 merge 钮合并**（mergedAt=10:51:24Z） |
| 10:51:30 | 43007104023 | pull_request | success | PR-事件腿板滚动（PR_MERGED=true） |
| 10:51:52 | 43007153841 | workflow_dispatch | success | 兜底 tick（队列已空零动作收场） |

PR #638 终态：MERGED，mergedAt=2026-11-11T10:51:24Z，mergedBy=hdot123，mergeCommit `04876d6`，head `160a174`。**卡面「均 MERGED」复核成立。**

### 3.2 失败原因定谳（逐字）

run 43007021897 R2 步日志：

```
10:51:15.9148698Z P8-M7 旁路红检留痕（不阻合，按裁定）：Notify CI complete to webhook gateway(failure)
10:51:30.1789915Z EOF
10:51:30.1864785Z gh_retry: 不可重试失败（rc=1）——立即红腿
```

- 10:51:15.9 步到达合并调用前旁路留痕已打印→**合并 POST 已发出、在途**。
- 期间 10:51:24Z 人工合并落地（PR 状态 OPEN→MERGED 翻转）。
- 10:51:30 gh stderr 仅 `EOF`（传输截断）→gh_retry 网络白名单不含裸 EOF→判不可重试立即红腿→R2④ 立卡 #639（10:51:33.3679826Z `✓ 自动卡已立起`）。
- **卡内原定性修正**：卡面判「门快照 UNSTABLE/BLOCKED 拒帧」——实测该帧并非门快照拒绝：合并 POST 已在途、拒绝发生在 6 秒竞态窗内（对端状态翻转）。旁路红检行同时证明三门判定已过（ENQUEUE=true 路径）、失败点在合并调用本体。属**亚分钟人机竞态帧**。

### 3.3 合入路径定谳与排他

- **合入=人工 merge 钮**（mergedAt 10:51:24Z 落在 automation 在途窗内；BS 任何 run 无「squash 合并 PR #638」行）。
- 排他（对卡面「三并发 run 全查」复核+补强到 4 轮）：10:46:29/10:49:09/10:49:45 三张只有 rerun-infra job；10:50:13 主腿在飞但其上游 QG run 头挂 PR #638 head（4d548f0）、`workflow_run.pull_requests[]` 恒空且 SHA 反查窗口未产出 pr_number（env dump `PR_NUMBER: ` 空）→ R2② 步 if 恒假零动作。**4/4 无并发合并帧，卡面结论复核成立。**
- 竞态窗成因（旁证）：10:50:13 腿零动作后无自动腿跟进重评，人工在门绿确认后亲自合入；同一秒级窗恰有在途 automation 调用（10:50:54 触发的主腿）→ 双通道重叠是「人补位」与「automation 慢半拍」叠加的自然产物，非腿缺陷。

### 3.4 兜底重投同型断线（逐字）

```
10:51:31.0774800Z gh: Invalid value for input 'pr_number' (HTTP 422)
10:51:31.0808893Z tick 兜底 dispatch 未达（留痕不阻断）
```

与帧 1 同签名（AUTOCARD_PR_NUMBER: 638 数值在位仍 422）。三例（含 tick 714）归并同一病灶（§0.5）。

---

## 4. 定性素材复核（M1 件1b 补给三面）

### 4.1 素材①：QG 红帧语义（NOT_READY vs 真红）——**定谳：fail-closed 形态，非真红**

PR #648 施工期 QG 相关帧实测（check-runs API 逐字）：

| 时点 | 对象 | 结论 | 实质 |
|---|---|---|---|
| 04:24:12Z | check-run 130971366946（PR 648 head 1c0e0345） | failure，title=`quality-gate NOT_READY` | `outcome=NOT_READY, failed=[], not_ready=["ci-ok"], ci-ok.status=missing` |
| 04:30:15Z | QG run 43155217850（pull_request 事件，attempt=3） | 最终 success（04:36:50Z） | attempt 1/2 为 NOT_READY 失败帧（≈素材所见 04:30/04:31 两帧），门齐后 attempt 3 转绿 |
| 04:34:03Z | check-run 130974810500（PR 648 head 8c99b19c） | failure，title=`quality-gate NOT_READY` | 同上 JSON 形态（failed=[]，唯 ci-ok missing） |

- 判定：三帧全部 `failed=[]`——**零质量红**；`not_ready=["ci-ok"]`（对端门未齐）→ QG 按「未齐=exit 1+结构化 NOT_READY（禁 skipped/假 success）」设计产出 failure 形态。这是 fail-closed 的**正确红**（语义=还不许合），不是质量回归红。
- 后续自愈闭环：run 43155217850 attempt 3（04:36:50Z success）即「QG tick 重评转绿」实证；PR #648 头（8c99b19c）终局 check 面 `quality-gate=success ×2`（04:35:38Z/04:36:49Z，见附录）。
- 定性参考面结论：**QG 红帧必须读 title/JSON 结构区分 NOT_READY vs 真红**；单看 conclusion=failure 会把「门未齐的等待帧」误读成质量事故。此语义随本报告落仓，供承接件/人工看板面引用。

### 4.2 素材②：workflow_dispatch tick 运维直达口——**实证有效，直合合法性已验**

- PR #648 合入执行帧：dispatch tick run **43158269319**（04:58:45Z，event=workflow_dispatch，triggering_actor=hdot123）→ queue-guard 腿对队首 #648 过三门门检（`quality-gate+substrate-gate-suite` 全绿，ruleset 23079535 运行时投影）后 MERGE_TOKEN 直合；PR API mergedAt=04:59:09Z 与合并 POST 服务端落章对齐（步内 04:59:56Z 的 `✓` 行=命令回声捕获面，其后 04:59:11→04:59:55 的 4×403=合并后接力 dispatch 被 fine-grained PAT 无 workflows 写位拒绝——见 §8 记录缺失面第 3 条）。
- R2② 事件腿路径同窗对照：04:37:04Z run 43155952668 逐字 `非前门链 / 非 open / 三门未全绿 → 不直合（enqueue=false）`（该帧属 #648 body 缺 task_id= 期，见 §4.3）——即直达口的**运行时投影与 R2② 同判定源**（ruleset_gates_projection 同函数、queue_guard_gates_verdict 门检），只是投递方式不同（手动 dispatch vs 事件触发）。
- 定性结论：直达口＝现行腿的合法投递面（补 schedule 静默丢弃与停滞追平），**不是影子通道**——判定单源同一、凭证面同一（MERGE_TOKEN）、零 --admin。运维纪律（PR 全绿后可 `gh workflow run board-sync.yml -f pr_number=<N>` 加速重评）随本报告落字背书。
- 边界：dispatch 腿的 tick 步对「OPEN+门绿+队首+非前门链」帧会走销账腿尝试直合（#648 即此形态）——直达口投递的 PR 若 body 缺 task_id=，直合照样被 queue-guard 门检+销账腿完成；这与 R2② 的 is_frontdoor_pr 闸不矛盾（销账腿按队列纪律行事，风险被「三门全绿+队首最小号+每轮一张」三重收敛）。

### 4.3 素材③：「base branch policy prohibits」句追踪——**可观测性缺口定谳（非决策缺陷）**

- 字符串仓内检索：`rg "base branch policy prohibits"` 全仓 **0 命中**（含 evidence/）——该句不是仓内代码产物，是 `gh pr merge` 对 ruleset 未放行 PR 的输出文案，只存在于 run 日志面。
- 捕获得案（A2 窗两轮手动 dispatch tick，目标 PR #651）：run 43171824193 @06:58:36.5333254Z / run 43173312161 @07:10:51.4733670Z，逐字均为：
  `X Pull request hdot123/infraro-core#651 is not mergeable: the base branch policy prohibits the merge.`
  （当时 #651 三门中 droid-review 相关门未齐→queue-guard 销账腿撞 ruleset；07:15 补 task_id 标记+门全绿后 run 43173927119 事件腿正常直合 `✓ squash 合并 PR #651`。）
- 缺口定性：PR #651 首版 body 缺 `task_id=` 前门标记期间，R2② 事件腿对它静默零动作（enqueue=false 只有一行泛化日志「非前门链 / 非 open / 三门未全绿」），tick 只读重评报 stale=[]（该 PR 门全绿不算停滞）→ 唯一线索是销账腿的 policy prohibits 拒绝句，而该句把「ruleset 暂不放行」与「body 缺前门标记」两种状态压成同一文案。A2 worker 定位约 40 分钟（任务档案面在案）。
- **设计病判定：非设计病**。is_frontdoor_pr 双条件（OWNER+task_id= 键）是防未登记分支混入直合候选的**正确 fail-closed**；缺的是诊断输出（跳过时应点名缺什么），不是判定逻辑错误。补法＝同腿同源日志行（输出「body 缺 task_id= 前门标记——不进直合候选」），无新通道、无判定变更。挂 §7 补口方向③，本单不施工。

---

## 5. 修复轮清单（T2 依据：直合腿实质修复 ≥5 轮复核）

`git log --follow -- .github/workflows/board-sync.yml` 全列（#557 起建，19 commits）：

| # | PR/commit | 轮类 | 与直合腿关系 |
|---|---|---|---|
| 1 | #557 cd2112d | 初建 | R1+R2 三件施工（轮 0） |
| 2 | #559 88bc217 | 修复 | R1 token（非直合面） |
| 3 | #561 15286e6 | 修复 | R2 gh 调用 --repo（直合调用面） |
| 4 | #562/#563/#564/#569 | 文档 | 注释口径（不计轮） |
| 5 | #565 ebb719f | 修复 | R2② 收敛 squash 直合（直合面） |
| 6 | #571 335d277 | 修复 | P7 单源收敛+兜底 tick（直合判定面） |
| 7 | #573 3de1d9d | 修复 | 批2 合并标准四件（部分直合面） |
| 8 | #574 ade6f07 | 修复 | P8-M7 放行门=ruleset 单源（直合门面） |
| 9 | #575 4b641a1 | 修复 | 批3 系统锁（关联面） |
| 10 | #578 7b543c2 | 修复 | R2① 取数守卫（重跑腿） |
| 11 | #580 7e08af1 | 修复 | M4 FD 溯源闸（R1 面） |
| 12 | #581 ecdcff8 | 修复 | P9 自愈链（403 卡点检测） |
| 13 | #583 082e6de | 修复 | P9 销账轮 MERGE_TOKEN 直合分面+BEHIND 补链（直合面） |
| 14 | #584 7765222 | 修复 | R2① 计数面（重跑腿） |
| 15 | #594 a6ee9c0 | 修复 | **403 根治**（权限位+重试+fail-closed+立卡计数，直合面） |
| 16 | #597 a9f3a49 | 修复 | R2 读面凭证勘误（直合取数面） |

**直合面实质修复轮 ≥8**（#561/#565/#571/#574/#581/#583/#594/#597），全史施工轮 14——「≥5 轮」复核成立，T2 停线规适用无疑义。BS403 根治（#594/#597）后现行腿已收敛：11-10→11-12 观察窗仅 2 张 failure run（42781594336/43007021897，即本报告两帧），无同签名复发、无升级（两卡 occurrences=1<3）。

---

## 6. T2 判定段（本单核心裁定）

**判定：非设计病。不停线，也不施工（第六轮补丁为 T2 禁区，本单只落字）。**

推理链（三问全答）：

1. **失败形态是否结构性复发？** 否。两帧签名不同（422 cleanly-created vs EOF 竞态）、各自单发、间隔 26 小时、均未被任何重试/补丁重复触发。BS403 家族（16 例单发即死）已被 #594 根治且此后零复发——复发面已清零，现存失败是低概率独立瞬态。
2. **失败是否源于腿的判定/执行逻辑错误？** 否。帧 1：冲突帧下拒合是 strict ruleset 的正确行为，重试不重试 422 是 fail-closed 正确语义——automation 无权也无能消解内容冲突（消解=人工 push，职责面正确）。帧 2：合并 POST 在途撞人工翻转，判定时刻按设计不可分辨；腿在旁路红检已过（门判定成功）后失败于传输层。**两帧的「失败」都是护栏正确工作，不是护栏失灵。**
3. **残余缺口是否需要重做该环？** 否。剩余缺口三件（重投 422 断线、autocard 族无自动关单、task_id= 缺标记零诊断）全部是**观测/投递面**缺口，判定与执行面健康；同一条腿内小改可及（§7），不构成「同组件反复修、修复生修复」的设计病画像。

对照停线条件（执行单总则 T2）：「同一组件第三次进修复队列→自动停修先定性——设计病则重做该环」。本定性已出（本报告即定性产物）；结论未落入设计病→**不停线出重做段落**；同时 T2 禁区条款（「不许第六轮补丁」）继续生效→§7 补口方案只落字挂账，留待大哥裁决后续单/并入件 6 施工。

---

## 7. 补口方向（非设计病路径；与件 6 合并定性；同一条腿内，零影子通道）

以下三条均为同腿内增量，**本单零施工**（T2），按约束呈大哥与件 6 合并裁决：

1. **事件丢失检测+重投堵漏（同腿内修断线，非新增通道）**：病灶=R2④ 立卡步与 tick 兜底的 `inputs[pr_number]` dispatch 422（三例逐字在案）——**重投通道已设计、已存在、但在静默断线**，修 422 根因（workflow_dispatch input 类型契约核对）即恢复原设计流，非新设兜底腿。附检测面：丢投当前只有「留痕不阻断」一行 echo，应升级为计数/卡面帧（与 autocard 台账同源）。
2. **autocard 族信号消失自动关单**：queue-guard 全清收尾把 merge-autocard 族并入「涉事 PR MERGED 即逐卡检查关闭」（卡内原修复建议①复核成立）；连带 `run_id unknown` 类型分支（builder 接受字符串 run_id）。
3. **诊断输出（非判定变更）**：R2② enqueue=false 帧按原因分叉输出（缺 task_id= 标记 / 门未齐点名 / 非 open）；tick 销账腿撞 policy prohibits 时同步点名「该 PR 是否前门链」。消除 §4.3 的 40 分钟定位税。
4. **入板校验堵漏（件 6 面归属落字）**：仓内实证 board-sync 全 workflow 面 **零 `addProjectV2Item` 调用**（rg 0 命中）——板项准入（工单/PR 提升为顶层行）不在 board-sync 腿内，准入校验堵漏的施工落点在准入 owner 组件（板面归位件 6 范围）。本定性提供边界事实：**把入板校验改在 board-sync 腿内是错误落点**；件 6 的「非计划行不进顶层、小任务出生即挂父行」校验应落在实际执行 addProjectV2Item 的组件面。
5. **NOT_READY 红帧语义显性化**：承接件/看板面消费 QG failure 时按 title/JSON 结构分型（NOT_READY≠质量红），§4.1 的 JSON 形态即判定样板；避免把等待帧当事故立卡。

---

## 8. 记录缺失面（明说，不许含糊）

1. **卡片台账帧 run_id=unknown**：两卡 body 的 merge-failure-frames 均丢 run_id（builder 类型分支缺陷）；故障 run 号由本定性以时刻+同窗 run 表反查锚定（42781594336/43007021897）。原始台账不可修复（卡已按语义关闭），本报告即补正面。
2. **#611 冲突帧的门快照未留痕**：失败帧日志只留合并错误行，无当时 mss（BEHIND/DIRTY）快照输出——「BEHIND/冲突帧」中 BEHIND 成分是从 strict up-to-date 行为（update-branch 分支设计）+冲突消解 merge commit 存在反推的**高置信推断**，无逐字快照铁证。落字如实：冲突成分=逐字铁证；BEHIND 成分=推断（标注为推断）。
3. **tick 合并后接力 dispatch 4×403**（run 43158269319，04:59:11→04:59:55）：`Resource not accessible by integration`——fine-grained MERGE_TOKEN 对 board-sync.yml 的 dispatches POST 权限位未达（与 workflow_dispatch 触发同一 run 的自接力）。非阻断（接力由下轮 schedule/事件自然到达）但属**凭证面缺口留痕**，与「化妆性债」同族，本单不裁不修（任务纪律文件既定口径），登记待裁。
4. **#639 人工合并的触发者视角面**：mergedBy=hdot123（API 面）；「为何在 10:51:24 亲手合入」（是否看到 enqueue 延迟/门绿自证）无会话记录可查——定性只锚定行为与时刻，不推测动机。
5. **素材①的时间戳勘误**：M1 补给面记「04:30:15Z/04:31:00Z 两帧 failure」——实测 04:30:15Z 是转绿 run（43155217850）的创建时点，NOT_READY failure check-run 落章时点为 04:24:12Z/04:34:03Z，attempt 级失败帧在 04:30/04:31 窗内（run 43155217850 attempt 1/2）。素材方向（NOT_READY 非真红）成立，时点归位以本报告为准。

---

## 9. 红线自证（本单零 board-sync 代码改动）

- 本定性产出的施工面＝本报告文件（evidence/）＋走 PR；`git status`/PR diff 范围审查：**零 .github/ 改动、零 scripts/ 改动、零 tests/ 改动**。
- 定性期间对 GitHub 面的全部动作＝只读核验（gh api GET / gh run view / gh pr view / gh issue view）；无 issue 写、无 PR 写（本定性报告 PR 除外）、无 dispatch 探针、无 rerun 触发。
- §4.2 对直达口的背书是**已发生事实的定性**（#648 合入已发生），非本单新触发的运维动作。

---

## 附录：证据指针清单

**Runs（board-sync）**
- 帧 1 失败：`gh run view 42781594336 --repo hdot123/infraro-core --log`（尾部逐字在 §2.2/§2.3）
- 帧 1 合入：run 42788053766（`✓ squash 合并 PR #611…` @09:07:48.4118448Z）
- 帧 1 排他：tick 42783383824（`…cannot be cleanly created` @08:32:23.4684038Z）；同窗 14 轮 run 表（08:11:25–09:12:41，本报告 §2.1 覆盖关键 8 轮）
- 帧 2 失败：run 43007021897（旁路红检 @10:51:15.9148698Z / `EOF` @10:51:30.1789915Z / 立卡 @10:51:33.3679826Z）
- 帧 2 排他：4 轮在飞 run（43006413403/43006778444/43006859520 仅 rerun-infra job；43006925972 主腿 PR_NUMBER 空 env dump）
- 帧 2 兜底 tick：43007153841（10:51:52Z，队列已空收场）
- #648 合入：dispatch tick 43158269319（`✓ squash 合并 PR #648（销账腿·MERGE_TOKEN）` @04:59:56.7275798Z 回声；mergedAt=04:59:09Z；4×403 接力留痕）
- #648 非前门链帧：run 43155952668（`…不直合（enqueue=false）` @04:37:04.9995144Z）
- #651 policy prohibits 帧：tick 43171824193 @06:58:36.5333254Z / tick 43173312161 @07:10:51.4733670Z；#651 合入执行=run 43173927119（`✓ squash 合并 PR #651…` @07:15:55.9029442Z）

**PR/Issue/Commit**
- PR #611：MERGED 09:07:47Z，mergeCommit 98652c5，head 6be926e；消解 commit f5877612（"merge: resolve #610-#611 conflict"，Merge: 88f3553 2916af6）
- PR #638：MERGED 10:51:24Z，mergeCommit 04876d6，head 160a174
- PR #648：MERGED 04:59:09Z，mergeCommit d3c36e6，head 8c99b19c
- PR #651：MERGED 07:15:54Z，mergeCommit 10b71b4
- Issue #612：CLOSED 11-11T12:47:37Z；#639：CLOSED 11-11T12:48:08Z（均人工注记销账；定性收口评论为卡面原定性，本报告为复核+修正面）

**QG NOT_READY 面**
- check-run 130971366946（head 1c0e0345，04:24:12Z）／130974810500（head 8c99b19c，04:34:03Z）：`outcome=NOT_READY, failed=[], not_ready=["ci-ok"]`
- run 43155217850（attempt=3，success 04:36:50Z）；终局 PR 648 头 quality-gate=success ×2（04:35:38Z/04:36:49Z）

**Ruleset（放行门单源）**
- ruleset 23079535「branch protection main」：required_status_checks=[quality-gate, substrate-gate-suite]，strict_required_status_checks_policy=true

**仓内代码锚**
- 重试语义：`.github/workflows/board-sync.yml` gh_retry 白名单（403/429/5xx/网络族；422/404 立即红腿）
- autocard builder：`scripts/board_sync_parse.py:877-890`（run_id 非 int → "unknown" 类型分支）
- 直合候选判定：`scripts/board_sync_parse.py:545-560` is_frontdoor_pr（OWNER+task_id= 双条件）
- 入板面缺失：`.github/workflows/` 全目录 rg `addProjectV2Item` = 0 命中

**修复史**
- `git log --follow -- .github/workflows/board-sync.yml`（19 commits，§5 表）
