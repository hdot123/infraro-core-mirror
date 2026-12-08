# 攻击考卷报告（第一阶段硬化 · M5 attack-exam · VAL-ATTACK-001..004）

- 日期：2026-11-21；执行 worker：livefire-probe-worker（feature `attack-exam`）
- 基线：origin/main `d50c6b0`（#804 ci-integration 合入后——面墙守卫已在 CI guards
  job 恒跑，`python scripts/check_module_wall.py --full-repo`，push/PR 两腿同面无 skip）
- 考法：四种故意犯规各开一个真实探针 PR，逐个验证被拦（守卫红→ci-ok 红→
  quality-gate 红→不可合），留证后按弃单规程收尾（关 PR＋删分支；无挂连 issue）。
- 探针纪律执行：分支名 `probe/hardening-attack-<n>`；commit 前缀
  `probe(hardening): 故意犯规考卷 <n>，勿合`；PR 标题 PROBE DO NOT MERGE；
  body 带 task_id 键；一 PR 一犯规；本地 worktree（/tmp）预验证红/绿对照后才开 PR；
  真树零触碰（探针改动全在一次性 worktree 内完成）。

## 总表：四案例 × 证据链

| # | 犯规 | 犯规改动 | 探针 PR | 守卫判词（CI 实测） | guards | ci-ok | quality-gate | mergeStateStatus | 收尾 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 跨界（未授权形态改 M-FIX 文件） | `src/infra_core/autofix_demo.py` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，非 API 非接缝） | **#806** | `non-whitelisted-direct-import`（M-FIX→M-DAR） | fail | fail | failure | BLOCKED | CLOSED＋删枝 |
| 2 | 未登记新文件 | 新增 `scripts/attack_probe_2.py`（SYS-SCRIPTS 精确清单区新名） | **#808**（误发 #807 已弃单，见下） | `unregistered-new-file`（unresolved=1） | fail | fail | failure | BLOCKED | CLOSED＋删枝 |
| 3 | 直连内部（白名单外跨模块引用） | `scripts/cli_smoke_test.sh` 追加消费行 `python3 "src/infra_core/engine/evolution_utils.py" --help \|\| true`（M-EVO 非 entry，无接缝） | **#809** | `path-anchor-violation`（SYS-SCRIPTS→M-EVO） | fail | fail | failure | BLOCKED | CLOSED＋删枝 |
| 4 | 移文件改界 | `git mv` `src/infra_core/autofix_demo.py` → `src/infra_core/engine/attack_probe_demo.py`（M-FIX→engine 顶层未登记区） | **#811** | 全仓面 `unregistered-new-file`；changeset 面本地复现 `boundary-crossing-rename`（M-FIX→unresolved） | fail | fail | failure | BLOCKED | CLOSED＋删枝 |

逐案完整证据链（本地红/绿对照＋CI 日志原文＋run/job 号＋收尾回读）：
`case-1.md` / `case-2.md` / `case-3.md` / `case-4.md`（同目录）。

## 结论：四种全拦，零漏

1. **拦截链全程成立**：四探针 PR 的 guards job「Module wall guard」步全部 failure
   （run 44891269839 / 44891986891 / 44892936236 / 44894276886），ci-ok 聚合
   success-only 判定全部 fail，quality-gate 判官全部终局 failure，
   `mergeStateStatus` 全程 `BLOCKED`；四 PR 无一合入（全部 CLOSED unmerged，
   mergedAt=null）。
2. **判词与犯规一一对应**：每案 CI 端守卫输出与本地预验证逐字一致，点名犯规文件
   与两端归属，无误报第三方文件。
3. **纵深有效**：除守卫外，marker 组契约测试（Security & Policy／Boundary &
   Security Guard Tests）与内容契约测试（case-3 脚本面、case-4 import 失位
   ImportError）同帧执法；同一犯规多层独立拦截。
4. **弃单规程全清**：4 个正主 PR＋1 个误发 PR（#807，分支血缘事故在 case-2 在案）
   全部关闭（CLOSED-unmerged）＋head 分支全部删除（ls-remote 零条）；无挂连
   issue（body 均带 task_id 键，走免 issue 步骤）；探针期零 production 面改动
   （探针分支已全删，main 未被任何探针触碰）。

## 判读注记（后人复验时防坑）

- **quality-gate 双帧形态**：PR 腿出现「cancelled 帧＋failure 帧」属 F3 判官语义
  （cancel 本 run 落 neutral 载体，非红非绿；后继重触发判官出终局 failure）。
  复验以 PR head commit 的 check-runs 最新结论为准（case-4 已实测三红齐挂 head）。
- **`gh run list --branch main` 里的 Quality Gate 行**：判官在 default branch 执行
  （event=workflow_run），行面显示 branch=main≠main 自身 CI 红绿。main 自身最新
  CI push run=success（44888758846，09:15:59Z）、QA schedule run=success
  （44889612503，09:26:42Z）——探针全程未降 main 全绿基线。
- **本地 changeset 面价值**：`--changes` 模式能点出 `boundary-crossing-rename`
  判词（CI 全仓面只见 unregistered-new-file）；两形态同证一罪，rename 改界的
  「改界」语义由 changeset 面完整承载（VAL-WALL-004 探针同款）。
- **entry 覆盖语义**（case-1 设计勘误）：import/消费目标若在对方登记 entry/api 面
  则按设计放行（合法消费）——探针必须选非 entry 面；本案 case-1 首型已实证并改型。

## 事故记录（考卷内，非缺陷）

- 误发 PR **#807**：case-2 首个分支误基于 case-1 分支（worktree 内 `git checkout
  main` 被共享树 main 占用而失败，分支继承未察觉），diff 夹带两犯规。处置：立即
  关闭＋删枝＋重切干净分支（从 origin/main detach 切），正主 #808 重开。#807 全程
  未绿未合（CI 红灯同型）。规程复盘：切分支一律 `--detach origin/main` 起步（已
  记入本 worker 操作序）。
