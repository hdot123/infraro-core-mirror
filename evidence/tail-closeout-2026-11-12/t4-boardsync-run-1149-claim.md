# 补发件四 · Board Sync run 43219959898 说明（VAL-T4-1149）

**日期**：2026-11-13 ｜ **定性人**：t4-boardsync-1149 worker（m3-tail）｜ **性质**：只读直读定性，零施工
**时区口径**：全文时点均为 UTC（GitHub API 原生读数）；北京时间换算见题注。本档与收档包 §八.4（`evidence/knife-prep-closeout-2026-11-12/closeout-pack.md`）互为对账面。
**时区勘误采认**：run 43219959898 创建/失败时点＝**12:40Z（北京 20:40）**——检索面曾写的「20:40Z」系时区误读（muse-vm 席已勘正，mission 补发令采认，本档以 API 原生 12:40Z 落字）。

---

## 一、Run 元数据（API 直读，逐字段）

| 字段 | 值 |
|---|---|
| run id | 43219959898 |
| run_number | #1149 |
| workflow | Board Sync（`board-sync.yml`） |
| event | `pull_request`（PR #659 opened；head=83915a05，branch fix/board-bulk-relocate） |
| status / conclusion | completed / **success** |
| run_attempt | **2** |
| created_at | 2026-11-12T12:39:49Z（北京 20:39） |
| updated_at | 2026-11-12T12:52:12Z |
| html_url | https://github.com/hdot123/infraro-core/actions/runs/43219959898 |

### 1.1 双 attempt 时点（单 run 两次 attempt，即时人工 rerun——见 §2.3）

| attempt | 起点（首 job started_at） | 终点（主 job completed_at） | 主 job 结论 | 失败步 |
|---|---|---|---|---|
| 1 | 12:40:02.322Z | 12:40:28.686Z | failure | `R2 · reviewer request from ticket co-sign`（step #6） |
| 2 | 12:51:49.871Z | 12:52:01.968Z | success（job 131194949041） | — |

附属 job（两 attempt 均正确收场）：`R2 · infra failure rerun`（rerun-infra）skipped；`P7 · fallback tick`（board-sync-tick）skipped——本 run 的失败步不属于 infra 签名族，不进重跑判定；tick 腿对 workflow_dispatch/pull_request 事件不触发。

### 1.2 失败步原文（attempt 1，主日志逐字）

```
2026-11-12T12:40:18.8163321Z Post "https://api.github.com/graphql": net/http: TLS handshake timeout
2026-11-12T12:40:18.8214726Z ##[error]Process completed with exit code 1.
```

- 病因：R2③ reviewer 步首条 GraphQL 调用（`gh api graphql`）在 runner→GitHub API 传输面撞单帧 TLS 握手超时（瞬时网络面，非代码逻辑）；bash `-e` 下 gh 非零退出即步红、腿红。
- 该失败帧未产生任何自动立卡/升级（`R2 · autocard` 步本 run skipped，未到失败路径分支）；全 issue 面检索 run id 与 `merge-autocard:659` 标记均零命中（平台 API，本件复核）——与收档包 §八.4「零新 autocard」口径一致。
- 附带连锁（同窗、同 head 83915a05，均 §八.4 在案，本件复核认账）：`ci-ok` 聚合（run 43219959983）按零红政策 fail-closed 判红；quality-gate（run 43219959863）NOT_READY 单发采样红（12:40:48Z `not_ready=["substrate-gate-suite","ci-ok","qa-ok"]`）。

### 1.3 Attempt 2 success 证据（主 job 131194949041，steps API 逐条）

| # | 步 | 结论 |
|---|---|---|
| 1 | Set up job | success |
| 2 | Fetch decision script & context | success |
| 3 | R1 · Status roll-up (compound condition) | success |
| 4 | R2 · auto-merge enqueue (three gates green) | skipped |
| 5 | R2 · autocard merge failure (BS403 ④ idempotent ticket + escalation) | skipped |
| 6 | R2 · reviewer request from ticket co-sign | **success**（同一条 GraphQL 调用面，运行时逐字 `工单正文无会签标记 → 不派 reviewer`，12:52:01.9527110Z） |
| 7 | Complete job | success |

Run 终态 success（updated_at 12:52:12Z）。**同一调用面在 attempt 2 平稳执行**——单帧瞬时超时的教科书式自愈，无需任何代码/流程改动。

---

## 二、与 6b 施工窗的时序关系（12:40:28Z ≠ 施工竞态）

### 2.1 双源时点（唯一权威口径）

- **mutations_log.jsonl**（`evidence/board32-bulk-relocate-2026-11-12/`，75 条 board 写逐行日志，`error:""` 零失败）：首条 `deleteProjectV2Item`（PR#555 行）**ts=12:22:46Z**，末条 `updateProjectV2ItemFieldValue`（#647 Status 回填）**ts=12:30:25Z**；行数账 94 行（含窗头窗尾元数据行），写窗=12:22:46–12:30:25Z。
- **Run API**：失败帧 ts=12:40:18.8Z（frame 时刻）；attempt 1 全 job 起止 12:40:02.3→12:40:28.7Z。

### 2.2 三点落字论证

1. **失败帧在施工窗收口 9 分 53 秒之后**（12:40:18.8Z − 12:30:25Z）——attempt 1 的任何一步都不与 75 条板写中的任何一条并发重叠。
2. **failure 定性不发生在板上**——失败步是 `R2 · reviewer request from ticket co-sign`（对 PR 对象的 REST/GraphQL 调用面），非 R1 Status 回写步；R1 只经 issues/pull_request 事件腿触达板 GraphQL，本 run 不满足（PR #659 自 6a 时点起不在板面，板上 PR 行=0）。
3. **合并闭环在窗后另一 run**：#659 合入（mergedAt 13:22:37Z）由 run 43226621267（13:22:10Z 起，R2② 事件链）执行，逐字 `✓ squash 合并 PR #659（ruleset 放行门绿 + 前门链 + MERGE_TOKEN；P8-M7 旁路红检留痕：门表外零红实例）`（13:22:39.02Z）——与本 run 43219959898 无重合。

**结论：12:40:28Z 失败帧与 6b 批量板写窗零因果、零并发——不是施工竞态。**

### 2.3 attempt 2 由谁触发（双向时点实证）

- 向后：attempt 1 failure（12:40:28Z）→ 15 秒后 QG `workflow_run` 43220730699（12:44:50Z 起，非 main-branch 触发上下文）failure → 再 32 秒后 board-sync `rerun-infra` job 触发，落回本 run 对失败 run 发 rerun——**rerun in-flight 的第二次 attempt 起点被 API 记为 12:51:49.871Z**（`gh run view --json attempt` 即 attempt-1 单源换算的同一口径，rerun-infra 与本件同源）。伴生 board-sync workflow_run 穿插帧 43220139907（12:40:59Z，对 QG 43219959863）与 43220814489（12:45:22Z，对 QG 43220730699），各 attempt=1，各为 QG failure 事件腿的正常响应帧（本窗 board-sync 无 schedule/dispatch 帧——schedule 撞 12:30/13:00 半点边界，本窗零命中，fleet schedule 丢弃特性在案）。
- 向前：attempt 2 的 R1 步为 skipped 等价（PR #659 无板面行可动），R2②③ 走完即收；无任何 run 在 attempt 2 之后的 5 分 16 秒内触发针对 #659 的直合/回写动作。

**attempt 2 触发链 = rerun-infra 探得失败步签名（非内容类）→ 对同 run 发 rerun**，与 6b 施工窗零关联。

---

## 三、37 行终态一致性（三重验证）

1. **run 事件不触板面写（机制落字）**：本 run 的 run_attempt/pull_request 触发链终局三步——R1 skipped（PR 不在板）、R2②③ skipped（门未齐时零动作）、reviewer 步零动作——三者共同封死「板面写」路径；R1 是唯一板写步，其 if 条件（`event_name == 'issues' || event_name == 'pull_request'`）在本 run 实际走 `pull_request`，但目标 PR 不在板上（#659 未入板；6a 分类清单裁定 PR 行不进板面——PR 归 Linked PRs 面），GraphQL `updateProjectV2ItemFieldValue` 的目标 item 不存在，写操作零发生。双 attempt 的 R1 步结论（attempt 1 success / attempt 2 success）证实写路径从未被走到「实际落写」的分支。
2. **复验读数不受影响（双点实证）**：
   - 12:33:15Z 复验（6b 证据档 §复验三证据）：totalCount=37（13 刀计划＋24 杂工单，PR 行 0）。
   - **2026-11-13T00:36Z 本件窗后直读**（GraphQL，Project #32 `PVT_kwHODy384c4BqfEz`）：totalCount=**37**、PR 行 0、issue OPEN 35＋CLOSED 2（组合枚举面，见 §四）。
   - 两点读数逐字段一致——施工窗后 16+ 小时、中途穿插 1 张失败红帧＋1 张成功重跑，板面计数**零漂移**。
3. **失败帧不产生板面副作用**：失败步发生在 reviewer 步（PR 对象 API 面），autocard 立卡步本 run skipped——红帧的唯一外显=check-run 红＋零新 issue/零新板项/零 Status 变更。#659 的后续合入（13:22:37Z）只经 PR 合并链路，不触板写（板上 PR 行恒 0）。

**结论：37 行终态在红帧两侧（12:33:15Z 复验 → 2026-11-13 复核）保持一致，37 行终态一致性成立。**

---

## 四、复核命令锚（本席可复核）

```bash
# run 元数据＋attempt 时点
gh api repos/hdot123/infraro-core/actions/runs/43219959898 --jq '{run_number, run_attempt, conclusion, created_at, updated_at}'
# attempt 1 失败步原文（主日志，grep TLS）
gh api repos/hdot123/infraro-core/actions/runs/43219959898/attempts/1/jobs --jq '.jobs[0].steps[] | select(.name|test("reviewer"))'
gh run view 43219959898 --repo hdot123/infraro-core --log | grep 'TLS handshake timeout'
# attempt 2 步级终态
gh api repos/hdot123/infraro-core/actions/jobs/131194949041 --jq '.steps[] | {number, name, conclusion}'
# #659 合入 run 与逐字合并行
gh api repos/hdot123/infraro-core/actions/runs/43226621267 --log | grep 'squash 合并 PR #659'
# 板面今日读数（37 行终态）
gh api graphql -f query='query{node(id:"PVT_kwHODy384c4BqfEz"){... on ProjectV2{items(first:1){totalCount}}}}'
# mutations 窗边界
head -2 / tail -2 evidence/board32-bulk-relocate-2026-11-12/mutations_log.jsonl
```

## 五、范围冻结声明（本件零触碰面）

- **零板面写**：本件全程 GraphQL 只读（items totalCount＋组合枚举）＋gh 只读（run view / jobs API / issue search）；37 行板面与 workflow 双开停用状态零触碰。
- **零集群写**：未 SSH node11，D5 钉版零触碰。
- **零代码/workflow 改动**：本件纯文档定性档落仓（随件五回执 PR 进 main）；板同步腿零第六轮补丁（T2 纪律遵从）。
- **刀件/D 组/B 组零触碰**；#541–#553 状态零变更；QG 定性件与 C1=独立候选不在本单。

## 六、muse-vm 对账段（件五回执汇编转录源）

- **一句话口径**：run 43219959898（Board Sync #1149，PR #659 事件帧）attempt 1 于 12:40:18.8Z 吃单帧 TLS 握手超时（`Post "https://api.github.com/graphql": net/http: TLS handshake timeout`，失败步=R2③ reviewer 请求）；attempt 2（12:51:49Z 起）同调用面平稳收场，run 终态 success——瞬时网络面自愈，零代码问题。
- **时序口径**：失败帧在 6b 批量板写窗（12:22:46–12:30:25Z，mutations_log.jsonl）收口 9 分 53 秒之后，不构成施工竞态；#659 实际合入由另一 run 43226621267 于 13:22:39Z 完成（逐字行在 §二.2.3）。
- **37 行口径**：板面 totalCount 在 12:33:15Z 复验与本件 2026-11-13T00:36Z 窗后直读双点均为 37（PR 行 0）——红帧与重跑对板面读数零影响，终态一致性成立。
- **时区勘误**：此前「20:40Z」表述系时区误读，正确口径=12:40Z（北京 20:40）；本档全文以 UTC API 原生读数落字。
