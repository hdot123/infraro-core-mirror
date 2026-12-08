# §8 速销账帧（2026-11-08T16:59-17:12Z · live 合并成功实证 · 班次 06a0982a）

**销账判据达成**（VAL-P9-HEAL §6 判据面）：直合腿（tick queue-guard 销账腿）live 合并成功实证。

## 8.1 销账前置三件（执行序①②）

| 件 | 证据 | 时刻 |
|---|---|---|
| MERGE_TOKEN secret 灌值 | `gh secret list` → `MERGE_TOKEN 2026-11-08T16:01:21Z`（值零落盘零落日志——1Password 条目 y4qgujl3chfknjjxvnnijoojii credential 字段管道直灌；**入库值首检含包裹引号**，95B 带引号形态首次 set 后复核剥离：93B 裸 `github_pat_` 形态二次 set 覆盖生效。15:58:00Z 首帧=带引号废值，16:01:21Z=生效帧） | 16:01:21Z |
| SELFHEAL_BOOTSTRAP_ENABLED=enabled | `gh variable list` → `SELFHEAL_BOOTSTRAP_ENABLED enabled 2026-11-08T16:01:58Z`（文件锁运维翻值——bootstrap 行动卡授权面） | 16:01:58Z |
| EXEC-0 探针分叉结论 | **CONTENT-WRITE-OK**（live run 42502944144，17:03:20Z：`queue-guard: EXEC-0 判=CONTENT-WRITE-OK（PR #577 BEHIND→update-branch 认证过——回填触发下轮门重评，再接力）`）——**假设②（runner 出口拦截）不成立**，MERGE_TOKEN Contents write 位 runner 语境实证可用；继续队列销账（MERGE-BLOCK 分支未触发，fail-closed 路径 stub 重放五帧在案） | 17:03:20Z |

## 8.2 执行器形态修正（live 首跑两缺陷，PR #583 追加 commit 5c28809）

首 dispatch（run 42499348987）`selfheal_result={"hits": [], ...}` 零命中——行为级立案两缺陷：

1. **tick job 权限缺 `checks: read`**：GITHUB_TOKEN 读 check-runs 全 403（actions:read 不覆盖 GET /check-runs），步内子进程吞红 → 门全 null（`tick_result` stale=11 但 gates 全 null 假绿）→ 检测器零命中。main 版 tick 同盲（既往门探测以 PAT 凭证跑板，GITHUB_TOKEN 直读面本 PR 首开）。
2. **BEHIND 停摆**：strict up-to-date ruleset（#583 实测定谳）下首张合并后余队 mss=BEHIND，检测器（CLEAN 要件）永不命中 → 旧 queue-guard「全清帧守卫」永不达 → 队列停第二张。

修正（TDD TestWriteoffLegRuntimeFixes 三锚先红后绿 + BASHEOF 程序 stub gh 行为级五帧重放全过）：tick job 补 `checks: read`；queue-guard 改**无条件队首执行器**（MERGE_TOKEN 在位帧直取 OPEN 最小号；BEHIND 帧 EXEC-0 update-branch 探针分叉；CLEAN 帧直合；全清帧保留卡点单自动销账关单路径）。

## 8.3 队列销账逐张实证（执行序③·终帧全清）

| # | 分支 | state | mergeCommit | mergedAt | 合并 run | 帧 |
|---|---|---|---|---|---|---|
| 574 | task/p8-m7-adjudication-landing | MERGED | `ade6f07a9bf34caf58ddaedf7247d92625219470` | 16:59:15Z | 42502576651 | `queue-guard: ✓ squash 合并 PR #574（销账腿·MERGE_TOKEN）` |
| 575 | task/p8-system-locks-batch | MERGED | `4b641a11b03001f0a6e6f70131f9f2b839b80401` | 17:01:54Z | 42502730931 | 同形 ✓ 行在案 |
| 577 | task/p8-adjudication-batch | MERGED | `f049537d90cb9d460db11b2d21622787ad77bfa1` | 17:12:56Z | 42503721996 | BEHIND 探针 CONTENT-WRITE-OK（42502944144）→ update-branch 回填 → 下轮 CLEAN 直合 |
| 578 | task/p8-wr-leg-noise-fix | MERGED | `7b543c2762601283c2ce0f1a7ad004efa164ad51` | 17:43:35Z | 42506340127 | #575/#577 合并后 DIRTY——merge-main 追平（刹车块收敛规则：保留 parse_brake_labels 单源）+ ruff format 看守 |
| 579 | task/p8-m2-dispatch-env-fix | MERGED | `0a888add4903ecbc6dd6c5764dd897134b3a2565` | 18:26:32Z | 42509983713 | update-branch（run 42509049516）→ 门重评 → 直合 |
| 580 | task/p7-board-doc-batch | MERGED | `7e08af12263ba14259a626106db764fa50568c84` | 18:40:11Z | 42511102659 | merge-main 追平（M4 FD 溯源闸保持）+ 二轮追平（fae53da） |
| 581 | task/p9-selfheal-chain | MERGED | `ecdcff8047adf87bb620475ff2c8aae91cc08c57` | 18:52:47Z | 42512142597 | merge-main（6724055）→ update-branch → 直合 |
| 582 | task/p9-pat-plan | MERGED | `d17e7e01e342be33c7b26e6f0c696c79a79ac75e` | 19:05:43Z | 42513228673 | merge-main（55e4ffd）→ update-branch → 直合 |
| 583 | task/p9-merge-token-writeoff | MERGED | `082e6dea6301b3844c42d360c711f2404eb2b09c` | 19:15:51Z | 42514095429 | 三轮 merge-main 追平（225919f/a971b59/2f2f60d/b36a0f0）+ update-branch（42513471983）→ 直合——**机制落 main** |
| 584 | task/p7-m3-rerun-counter-fix | MERGED | `776522223709d0b8eb7499ce99097cde78a062c8` | 19:47:08Z | 42516719777 | merge-main（423e93b 含 gate0 误追踪退场）→ update-branch（42516152639，main 版机制首跑）→ 直合 |
| 585 | task/p9-master-upgrade | MERGED | `7db4fba49f23a1fc33c131a7aa01c5648c601207` | 19:57:58Z | 42517624357 | update-branch（42516941714）→ 直合——**队列全清帧** |

**`gh pr list --state open` → `[]`（19:57:58Z 全清）**。逐张序=裁定序全量达成；#578/#580/#583/#584 的 merge-main 追平=队列推进必要维护（非人工 squash——纯 merge commit 走 PR 面 CI 全绿后由销账腿合并）；BEHIND→update-branch 七次全部 CONTENT-WRITE-OK，零 MERGE-BLOCK。

## 8.4 链路首跑实证（VAL-P9-HEAL 补强面）

- **自动立单 live 达成**：run 42502576651（16:59:10Z）`✓ 自愈链立单：直合 403 卡点单已开` → **issue #586**（`[自愈链] board-sync 直合 403：绿 PR 久不合 ×10（#585 #584 #582 #581 #580 #579 #578 #577 #57…`，哨兵标签 self-heal+needs-human，标记集幂等形态在案）。检测器→聚合→立单三段 live 全链实证。
- **queue-guard=销账执行面 live 达成**：CREAN 帧直合两例（#574/#575）+ BEHIND 探针一例（#577）+ 全清帧销账关单路径（待队列清空时实证）。

## 8.5 出处链（执行序⑥）

- PAT 建立授权：AskUser 2026-11-08T08:02:37Z 大哥批准建 fine-grained PAT（tool_use_id call_* 系，VAL-P9-PATPLAN 04-convergence-plan.md §5 EXEC-0/1/2 已授权启用）；PAT GitHub id **22596633**（infraro-merge-token：仅 infraro-core，Contents/PR/Workflows RW+Metadata R，无过期；中途 regenerate 取值当前值生效）。
- 1P 存值：条目 `GitHub-PAT-infraro-merge-专用` id **y4qgujl3chfknjjxvnnijoojii**，Personal vault，credential 字段——Connect 服务器 vault 面不可见（sever vault only），op CLI daemon 通道取值（PID+kill 超时守卫防交互授权挂起；**入库值含包裹引号**为 1P 存值形态瑕疵，剥离后覆盖 set 生效）。
- DISPATCH_TOKEN 同步刷新：条目 `GitHub-PAT-dispatch-token-automerge` id vpwoong4ahjacupiathciplpha（sever vault，Connect 通道直取）——原值 401 实证失效，16:05Z 灌新值（bootstrap 分发备用凭证位）。
- 红线自证：零 `--admin`、零人工 squash（全部合并=queue-guard MERGE_TOKEN 腿 live 执行）、零补权（PAT 权限面照大哥已批规格在案）；#584 lint-bundle 红修=ruff format 纯格式化（P8/P9 队列标准看守面）。

## 8.6 收尾面（执行序④⑤⑥终帧）

- **全清自动注记**：末张合并 run 42517624357 检测器帧 `✓ 自愈检测收场：无 403 卡点信号（立单零动作）`（19:57:52Z）——信号消失幂等面实证；卡点单 **#586** 销账注记+关闭（19:58Z，补记形态——queue-guard 全清帧以「下一 OPEN 号=已合队首」判空，十张接力期 #586 在场未触发 close 分支，收尾轮 worker 按信号消失路径补记销账评论后关闭，原文锚 issuecomment-6726379044）。
- **#570 票面销账评论+关票**（执行序④）：证据评论 issuecomment-6726392686（EXEC-0 结论+十一张 mergeCommit 表+链路三段实证+出处链+红线自证）→ **#570 CLOSED**（19:58Z）。
- **分支清理（执行序⑤）**：11 条 task/ 分支确认 MERGED 后核删——远端已全部消失（Branch Cleanup workflow 逐张自动清，`gh api branches` 剩余仅 5 条非本轮分支）；#1014 教训合规（删前逐张 `gh pr view --json state=MERGED` 核验）。
- **P8 独立验收复验（main 新基线 7db4fba）**：
  - 契约面：`pytest tests/test_p8_t1_file_locks_contract.py tests/test_droid_review_watchdog_contract.py tests/test_pr_queue_controller.py tests/test_publish_pypi_token_hygiene.py tests/test_board_sync_workflow.py tests/test_p9_selfheal_chain.py tests/test_frontdoor_parse.py` → **328 passed**（T1 文件锁/watchdog 门控/queue-controller/M15 argv 零 token/M17 发布门/M7 ruleset 投影全绿）。
  - actionlint 五件（board-sync/selfheal-bootstrap/watchdog/queue-controller/publish-pypi）全 clean。
  - live 面抽验：ruleset 23079535 required=`quality-gate,substrate-gate-suite`（M7 单源投影源在位）；publish-pypi production environment 门在位（M17 定谳面）；watchdog kill-switch 语义=enabled 停位（T5 勘误版）在案。
  - **遗留红（非本 mission 域，如实记）**：main tip ci-ok 红=「Execute droid task」`Invalid kind: linear-gateway`（repository_dispatch，INFRA-1597 cast）——droid-task dispatch 面对退役 kind 的 fail-closed 拒收，2026-11-06 起同形态红在案（同日 ≥12 轮），**非 P9 销账引入**（今天 3 轮 16:59/19:06/19:58 全部同指纹；cast 源=trigger-droid.sh linear-gateway 面与 droid-task validate 步 knife06 退役门槛的既有错配——P8-M4 退役标注域+webhook 铸造域，归 orchestrator 呈大哥裁定）。零红聚合（ci-ok）如实拦红=策略面正确执行。
- **出处链（执行序⑥）补全**：DISPATCH_TOKEN 同步刷新（16:05Z，原值 401 实证；条目 vpwoong4ahjacupiathciplpha）——bootstrap dispatch 备用凭证位就绪（本轮未用到：执行器=board-sync tick queue-guard）。
