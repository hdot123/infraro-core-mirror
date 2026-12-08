# VAL-P9-LIVE · 活体证据保全（五 PR OPEN 状态快照）

**断言**：#574-#579 五 PR 在自愈链闭合前保持 OPEN：state/mergeable/403 run 证据保全（board-sync 直合腿 run 日志可回溯）；任何「顺手合并/清理」均违裁——合并仅发生于大哥批准补权后直合腿自动重试+live 成功实证。保全清单+状态快照入 VAL。

## 1. 本 worker 施工全程的保全纪律执行记录

- **零 squash 零补权零 PR 状态变更**：本 feature 施工（分支/测试/workflow 改动/PR #581 开单）全程未触碰五 PR 状态；无任何 `gh pr merge`/`gh pr edit --state` 调用（契约测试 `test_selfheal_never_merges`/`test_r2_merge_leg_untouched_in_this_chain` 把该红线代码化——自愈腿步内无 `gh pr merge`，R2② 事件腿本体不动）。
- 本 worker 自己的 PR #581 同样 **保持 OPEN 走自愈链**（20/20 checks 全绿 mss=CLEAN，队列第 7 位）——与五 PR 同一队列同一纪律，不插队不人工合并。

## 2. 状态快照（2026-11-08T07:00Z 复核帧，gh pr checks/view 逐张实读）

| PR | 分支 | state | mergeable | mergeStateStatus | 全 checks | updatedAt | 备注 |
|---|---|---|---|---|---|---|---|
| #574 | task/p8-m7-adjudication-landing | OPEN | MERGEABLE | CLEAN | 绿 | 2026-11-07T21:23:34Z | P8-M7 落地件 |
| #575 | task/p8-system-locks-batch | OPEN | MERGEABLE | CLEAN | 绿 | 2026-11-08T01:58:29Z | P8 批3 |
| #577 | task/p8-adjudication-batch | OPEN | MERGEABLE | CLEAN | 绿 | 2026-11-08T02:05:01Z | P8 批4 |
| #578 | task/p8-wr-leg-noise-fix | OPEN | MERGEABLE | CLEAN | 绿 | 2026-11-08T00:32:01Z | wr 腿取数守卫 |
| #579 | task/p8-m2-dispatch-env-fix | OPEN | MERGEABLE | CLEAN | 绿 | 2026-11-08T01:53:46Z | M2 env 死线修复 |
| #580 | task/p7-board-doc-batch | OPEN | MERGEABLE | CLEAN | 绿 | 2026-11-08T04:16:06Z | P7 板面批 |
| #581 | task/p9-selfheal-chain | OPEN | MERGEABLE | CLEAN | 20/20 绿（ci-ok pass） | 2026-11-08T06:14Z | 本链施工件（队列第 7） |

**live 队列实读**（07:00Z 首记 / 07:12Z 终帧复核）：`gh pr list --state open` → `581:CLEAN 580:CLEAN 579:CLEAN 578:CLEAN 577:CLEAN 575:CLEAN 574:CLEAN`——自愈链首班销账面=七张全绿直合候选（#574 首合，序=PR 号升序）。

**#581 CI 波动帧（如实记）**：4 次 push 中三帧曾瞬红，全部非施工缺陷且均已转绿：
1. 06:14/06:25 帧：QG PR 腿 NOT_READY 时序红（judge 判定时 substrate queued/ci-ok missing——wr 权威腿 ~4 分钟终判转绿）。
2. 06:45 帧：advisory-bundle `pip-audit` pypi.org TLS handshake 超时（runner 出口网络抖动，非代码面）——`gh run rerun --failed` 后转绿。
3. 06:52 帧：同 1（QG NOT_READY）+ advisory 网络帧残留——权威腿转绿后全绿。

终帧（07:12Z）：`mss=CLEAN state=OPEN`、18 pass+ci-ok pass（20/20 有效门全绿）。教训入库：**瞬红帧勿当施工红回滚——先查 QG NOT_READY 时序与网络抖动面，权威判据=wr 腿终判+check-runs 最新实例**。

## 3. 403 现场证据（run 日志可回溯）

- **403 原文**（run 42446536349 enqueue 步日志，2026-11-08T04:22:23Z）：
  `gh: Resource not accessible by integration (HTTP 403)`
  调用形态（同日志）：
  `GH_TOKEN="$BOARD_TOKEN" gh pr merge "$PR_NUMBER" --repo "$REPO_FULL" --squash`
- **逐 PR 直指 403 红 run**（PR_NUMBER env 从 run 日志实读）：
  - #579 → run **42436706924**（Board sync & PR pipeline / R2 enqueue 步红，403 原文在案）
  - #575 → run **42436986953**（同上）
  - #580 → run **42446536349**（wr 腿，04:22 风暴末班红）
- **风暴全量**（2026-11-08 03:47-04:22Z 十二连红，workflow_run 触发 board-sync）：42444184433 / 42444445371 / 42444509525 / 42444538737 / 42445516172 / 42445726942 / 42445802792 / 42446141989 / 42446400923 / 42446497308 / 42446536349 + 04:11 窗（42445763226 下游）——其中 42444538737 为 R2 enqueue 直指红（#580 判直合→403），其余为 enqueue 403 红触发的 R2 rerun 腿 Extra data 噪声红（#578 修复件已修，队列内自愈）。
- 风暴前直指红：#577 → run 42426476998 判 enqueue 绿（PR 腿探针 success）+ wr 腿 42426918390 rerun 红；批3 记录直指红 42436986953（#575）。

## 4. 与裁定的口径一致性

- 「五 PR 保持 OPEN 作活体证据」：✅ 快照在案（§2），链闭合前无任何状态变更动作面（代码红线+本记录）。
- 「人修掉故障现场就没了」：✅ 全程零人工修障（无补权、无 squash、无 branch protection 改动）。
- 「合并仅发生于大哥批准补权后直合腿自动重试」：✅ 销账判据固化在立单体（VAL-P9-HEAL §6）+ tick 自动销账注记路径（信号消失→自动注记关单）。
- validators 复核面：`gh pr view 574/575/577/578/579 --json state,mergeable,mergeStateStatus` 即可复验本快照；链闭合后五 PR 逐张 MERGED + mergeCommit 落章时本 VAL 由销账轮更新（追加速销账帧）。

## 5. 刹车块收敛规则遵守记录（features.json ④）

p8-scrutiny-r1-fixes 特征④：后合并者在 board-sync.yml 刹车块保留 **#578 的 `parse_brake_labels` 单源形态**（弃 #575 内联 GAP python）。本 PR 对 board-sync.yml 的改动**零触碰刹车块**（改动面=文件头无/permissions tick job/新自愈腿步追加在 tick 步后；R2② 与 rerun 步一字未动）——合并序无冲突，收敛规则自动满足。

## 6. 连续性帧（续班复核 · 2026-11-08T07:38Z，班次 0db9972b）

快照连续性：06:40Z（首班）→ 07:00Z（§2 帧）→ 07:12Z（§2 终帧）→ **07:38Z（本帧）**——四帧口径全一致，零漂移。

- **七 PR 状态实读**（gh pr view 逐张，`number|state|mss|mergeable|updatedAt`）：
  `574|OPEN|CLEAN|MERGEABLE|2026-11-07T21:23:34Z`、`575|OPEN|CLEAN|MERGEABLE|01:58:29Z`、`577|OPEN|CLEAN|02:05:01Z`、`578|OPEN|CLEAN|00:32:01Z`、`579|OPEN|CLEAN|01:53:46Z`、`580|OPEN|CLEAN|04:16:06Z`、`581|OPEN|CLEAN|06:58:12Z`——**全部 OPEN+MERGEABLE+CLEAN，零状态变更**。
- **#581 门面**：`gh pr checks 581` → **19 pass / 0 fail / 3 skipping**（unlock-rerun、Coverage Audit、Full Regression——按设计跳过面；quality-gate 双腿均 pass）。终态全绿维持。
- **卡点持续面（如实记）**：board-sync wr 红样本持续发生（06:41-07:05Z 窗 ≥12 轮：42455799869→42457334335）。抽验最新红 run **42457334335**（07:05:17Z）`--log-failed`：`R2 · auto-merge enqueue (three gates green)` 步红，原文逐字=`gh: Resource not accessible by integration (HTTP 403)`——**同已知 403 卡点，故障现场忠实持续，零新病类**（证据面+检测器输入面持续供血）。
- **链态**：自愈链代码载体=PR #581（未合）→ main 上尚无 self-heal 单——**设计内时序**（首跑落点=合并后下一 tick，见 VAL-P9-HEAL §8），非链失效。
- **本班纪律面**：零 squash/零补权/零 PR 状态变更/零 branch protection 触碰；五 PR+本 PR 同队列同纪律。

## 7. 销账轮施工帧（2026-11-08T10:35Z，班次 e260d7dd）

**本班任务=VAL-P9-LIVE ⑥⑦（补权批准后直合腿自动合并+live 销账）的施工与门面**。#570 定谳（08:02:37Z 大哥批准建 fine-grained PAT）落地为 PR **#583**（`task/p9-merge-token-writeoff`，commits 167e4cd+7f903ad）：

1. **MERGE_TOKEN 直合分面**：R2② 合并凭证 `${MERGE_TOKEN:-$BOARD_TOKEN}`（回退显式降级不静默）；BOARD_TOKEN 照旧板 GraphQL 面（gho_ project scope；fine-grained Projects v2 不稳不换）。
2. **BEHIND 补链**：ruleset `strict_required_status_checks_policy=true`（live 实测）——前置 squash 后后继 mss=BEHIND 三门绿判不达 CLEAN；R2② 补 `PUT update-branch`（expected_head_sha 防盲更新）→ exit 0 下轮重评；403/422 fail-closed。
3. **引导销账腿**：独立 `selfheal-bootstrap.yml`（workflow_dispatch 单飞，文件锁 `SELFHEAL_BOOTSTRAP_ENABLED` 未设=停；EXEC-0 探针 CONTENT-WRITE-OK/MERGE-BLOCK 分叉；post-merge state≠MERGED fail-closed）——本 PR 自身合并的鸡生蛋破局面。
4. **queue-guard+销账收尾**：tick 自愈腿全清帧 MERGE_TOKEN 直调队首（每轮一张接力）+ 队列空帧自愈单自动注记销账关单（信号消失路径补齐——立单体销账判据的执行面）。
5. **L4 契约升版**：双 token 分面断言（同值别名禁回潮）；立单体根因段升定谳版（gho_ 真身+建票路线+权限四面）。

**行为级重放**（stub gh，六帧全过）：R2② CLEAN 帧 merge 凭证=MERGE_TOKEN 逐字实证／BEHIND 帧零 merge 仅 update-branch／queue-guard 三态（全清合并·凭证=MERGE_TOKEN／非全清·缺票零动作）／bootstrap 四态（happy path post=MERGED 守卫过／probe OK·凭证=MERGE_TOKEN／probe 403 MERGE-BLOCK fail-closed／缺票 fail-closed）。

**本班零变更实证**（gh pr list 10:35Z）：`574|CLEAN 575|CLEAN 577|CLEAN 578|CLEAN 579|CLEAN 580|CLEAN 581|CLEAN 582|CLEAN 583|BLOCKED(施工PR本排在队尾)`——**八张活体原样 OPEN 零状态变更**（活体保全条款继续成立；本班全部合并动作只在 stub 重放面，零 live merge 调用）。

**#583 门面**：22 checks 全 SUCCESS/SKIPPED（poll 序列 10:17-10:33Z，两帧 wr rerun-infra 噪声红如实记——权威 PR 腿 42470364003 success；第二轮 push 后终帧 0 fail）。`write-pending-ci.sh 583` 已注册（session 面）。

**销账执行行动卡（本 PR 合并后，归 orchestrator/下一班）**：
1. MERGE_TOKEN 值就位（大哥 1P 新条目或 orchestrator 交接）→ `gh secret set MERGE_TOKEN`（**不替换 BOARD_TOKEN**）。
2. `gh workflow run selfheal-bootstrap.yml`（需先 `gh variable set SELFHEAL_BOOTSTRAP_ENABLED=enabled`——文件锁运维翻值）或等 tick queue-guard 自动面。
3. 逐张销账实证（每次 dispatch/合并一张）：run 日志 `✓ squash 合并 PR #<n>（…MERGE_TOKEN）` + `state=MERGED` + mergeCommit——序 #574→#575→#577→#578→#579→#580→#581→#582→#583；BEHIND 帧自动 update-branch 补链后重评再合。
4. 全清后：self-heal 单自动注记销账关单（queue-guard 信号消失路径）；速销账帧+逐张 mergeCommit 追加进本 VAL §8（待执行）；P8 独立验收复验（VAL-P8-T1/T3/T5/M15/M17/M7 面）+ 七条 task/ 分支删除（确认 MERGED 后，#1014 教训）。
