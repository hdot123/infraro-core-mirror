# VAL-T3-1807 · CI run 43175441508 认领定性（补发件三）

定性面：A2 验活连带（非独立事件、非代码缺陷）。本文全部读数时点 2026-11-13，`gh run view <id> --log` 只读直读＋check-runs API 逐字录，时区 UTC。

## 一、run 元数据（直读实采）

| 字段 | 值 |
|---|---|
| databaseId | **43175441508** |
| run_number | **#1807** |
| workflow | CI（workflowDatabaseId 356703685，即 main CI·QA 面） |
| event | **push**（main 分支） |
| createdAt / startedAt | **2026-11-12T07:27:49Z**（北京 15:27:49） |
| conclusion | **failure**（status=completed，updatedAt=07:31:45Z） |
| attempt | **1**（零重跑） |
| headSha | `17519d27ed71114d95ac141b93b6d9bce40113a4` |
| headBranch | main |
| displayTitle | `docs(evidence): 新增 A2 验签密钥分离正常链路验活留痕 probe.md (#653)` |
| url | https://github.com/hdot123/infraro-core/actions/runs/43175441508 |

**触发链**：#653（A2 验活探针单交活 PR，body 带 `task_id=gh-652-6817366983`）07:27:46Z 经现行腿 board-sync squash 合入（run 43175390261 07:27:47.4816383Z 逐字 `✓ squash 合并 PR #653（ruleset 放行门绿 + 前门链 + MERGE_TOKEN；P8-M7 旁路红检留痕：门表外零红实例）`，mergedBy=hdot123（token 代行非人合））→ main 新 head `17519d2` → push 事件 07:27:49Z 点火本 run。**本 run 的触发上游正是 A2 验活件**（#652 探针单→#653 交活），与 43175831643 同源同 commit。

## 二、失败步原文摘录（ci-ok job · Zero-red aggregation 步，直读逐字）

job 面：ci-ok（ID 131039881416）07:31:28Z 起，16s 后 failure；其余 10 个主检查 job（pytest/lint-bundle/type-bundle/advisory-bundle/test-groups/guards/integration-tests/e2e-tests/health-check/substrate-gate-suite）全 success。唯一红步＝`Zero-red aggregation (scan ALL check-runs via GitHub API)`（执行体 `bash scripts/check_zero_red.sh "hdot123/infraro-core" "$COMMIT_SHA"`，零红政策执行点，ci.yml 内步骤名逐字）：

```
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2221609Z ##[group]Run set -euo pipefail
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2222886Z [36;1mset -euo pipefail[0m
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2223719Z [36;1m# Zero-red enforcement: fetch all check-runs for this commit and fail if any[0m
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2224447Z [36;1m# has a conclusion other than success/skipped/neutral. This is the[0m
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2225089Z [36;1m# API-level backstop behind the needs.result gate above.[0m
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2225613Z [36;1m# User mandate (2026-08-28): "写死不允许红色合并，一个都不允许"[0m
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2249717Z bash scripts/check_zero_red.sh "hdot123/infraro-core" "$COMMIT_SHA"
ci-ok	UNKNOWN STEP	2026-11-12T07:31:38.2310980Z Scanning all check-runs for commit: 17519d27ed71114d95ac141b93b6d9bce40113a4
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1653743Z All latest-instance check-runs (no status pre-filter):
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1654424Z Catch & ticket workflow failures	queued	-
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1654906Z Execute droid task	completed	failure
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1655362Z Frontdoor gate & dispatch	completed	success
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1655864Z Inflight slot release	completed	skipped
（…中略 10 行全 success 的 CI 本体 job…）
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1709739Z ❌ RED CHECKS DETECTED (zero-red policy violation):
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1710598Z Execute droid task	failure
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1711224Z User mandate: 写死不允许红色合并，一个都不允许
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1711738Z All checks (including advisory) must be green/skipped/neutral.
ci-ok	UNKNOWN STEP	2026-11-12T07:31:39.1734927Z ##[error]Process completed with exit code 1.
```

**判定**：本 run 的红**不是**任何检查本体失败——失败步就是零红政策聚合器自身，它按政策逐字拒收：「一个都不允许」把同 commit 上唯一一个红 check（`Execute droid task / failure`）如实聚合上报。**该红 check 即 A2 仓外旧钥直派攻击探针 run 43175831643 的 check-run 实例。**

连坐下游（同 run 内）：`quality-gate` job（ID 131040136969）07:32:03Z conclusion=failure——单帧、无业务语义、不可重跑翻绿；`board-sync-rerun-tracker` job conclusion=neutral（07:40:14Z），本 run 内无重跑、无自愈介入。

注记（免疑义）：run 注解面 8 条 `gate_blocking::1 blocking finding(s) (P0/P1)` 红标来自 integration-tests job 内 pytest 用例 `TestRoundCapMain.test_fourth_round_posts_terminal_summary`（review_round=4 round_capped=true 的 gate_blocking 固定注入，07:29:47Z），该 job 本体 conclusion=success——注解为测试样本原字逐字呈现，与本 run 红面无因果。

## 三、定性结论：A2 验活连带（同源同 commit 时窗探针被聚合器如实上报）

**结论：43175441508 是 A2 验活探针（43175831643）的零红政策连带红——探针的红被 zero-red 聚合器如实聚合所致，非独立事件、非代码缺陷。**

### 时间轴（全部 UTC，逐字证据指针）

| 时点 | 事件 | 指针 |
|---|---|---|
| 07:19:01Z | 前门正常链验活 run 43174350548 cast-stamp verified→success | `gh run view 43174350548`（VAL-A2-002） |
| 07:27:45Z | board-sync workflow_run（QG 面放行 #653）success | run 43175433906 |
| 07:27:46Z | #653 MERGED（squash `17519d2`） | `gh pr view 653` |
| 07:27:47.481Z | 现行腿逐字合并行（43175390261） | run log 原文（上表） |
| 07:27:49Z | **43175441508（#1807）push 点火** | run 元数据 createdAt |
| 07:31:00Z | 仓外旧钥自算 stamp 直派 POST（A2 探针） | VAL-A2-001-003.md §5 |
| 07:31:02Z | **43175831643（#502）repository_dispatch 点火，headSha 同=`17519d2`** | run 元数据 |
| 07:31:19.062Z | Validate 步拒收 `##[error]cast-stamp: HMAC mismatch — cast not authorized by the stamp-key holder (P8-M2/A2)` | run --log 失败步原文 |
| 07:31:27Z | 43175831643 conclusion=failure（红 check 落在 head commit 上） | run 元数据 updatedAt |
| 07:31:38.231Z | ci-ok 聚合步开扫（43175831643 已落红） | 本文 §二逐字 |
| 07:31:39.171Z | `❌ RED CHECKS DETECTED` 唯一红=`Execute droid task failure` | 本文 §二逐字 |
| 07:31:44Z | ci-ok job failure → 43175441508 conclusion=failure | jobs API |

### 触发链关系（两 run 同根）

- 同 commit：两 run headSha 均为 `17519d2`（#653 squash mergeCommit）——探针与聚合窗落在同一 head，聚合器必然见到探针的红 check。
- 同根因：探针单 #652 是 A2 件验收面的组成部分（与正常链验活 43174350548 双证齐），本 run 的触发体 #653 正是该探针单的交活 PR——**触发链上游同一**（A2 验活件），非无关事件碰巧同窗。
- 同窗因果方向：探针 07:31:27Z 先落红，聚合器 07:31:38Z 才开扫——红在扫前已存在，聚合器读到的是既成事实；因果=探针红→聚合红，单向，无互击。
- 时序表锚点：A2 探针（43175831643，07:31:02Z 起）与 #1807 ci-ok 扫描窗（07:31:38.231Z–07:31:39.171Z）相隔 11 秒，探针红先于扫描，聚合器逐字如实上报。

### 佐证面

- **探针的红是设计内产物**：拒收行为=执行器 Validate 步 fail-closed 设计（P8-M2/A2），是 A2 锁钥分离的验收铁证本身；仓内实证汇编 `evidence/a2-stamp-key-separation-2026-11-12/VAL-A2-001-003.md` §5 已在案（拒收行逐字同源）。
- **CI 本体零伤**：10 个主检查 job 全 success；head commit check-run 面全枚举 77 实例中红面仅三类且全为同一因果链（`Execute droid task`×1 failure＝探针本体；`ci-ok`×1 failure＝本 run 聚合步；`quality-gate`×3 failure＝下游哨兵对 ci-ok 红的连坐）。
- **单帧自愈**：随后唯一 main push（#654，07:40:44Z，`gh run list --workflow=ci.yml --branch=main`）CI **success**——无滞留红面，无需施工。
- **异常承接面零卡**：exception-catcher 未为 43175441508 或 43175831643 开卡（`gh issue list --search` 两 run id：探针 id 仅命中验活宿主卡 #652，CI id 零命中）——符合「探针红在案 #652 宿主内、CI 连带红已被 #654 自愈覆盖」的承接口径；本件定性落字后无需另立承接卡。

## 四、muse-vm 对账回执段（可直接引）

> **CI run 43175441508（run_number #1807，2026-11-12T07:27:49Z push，failure）认领定性=A2 验活连带**。触发链：现行腿 board-sync run 43175390261 07:27:47Z squash 合并 #653（A2 验活探针单 #652 的交活 PR，headSha `17519d2`）→ push 点火 CI。11 个主检查 job 全绿，唯一红步＝ci-ok `Zero-red aggregation`（零红政策执行点）：聚合窗内 head commit 恰有一红 check＝`Execute droid task failure`，即同 commit 同窗的 A2 仓外旧钥直派攻击探针 run 43175831643（07:31:02Z repository_dispatch，Validate 步 `cast-stamp: HMAC mismatch — cast not authorized by the stamp-key holder (P8-M2/A2)` 07:31:19Z 拒收，07:31:27Z failure——锁钥分离验收铁证，设计内红）。时序：探针红 07:31:27Z 先落、聚合器 07:31:38Z 后扫，因果单向（探针红→聚合红）。连坐：quality-gate job 单帧 failure（哨兵性质）。自愈：下一 main push（#654 合入，07:40:44Z）CI success，单帧无滞留。定性：**非独立事件、非代码缺陷——A2 验活连带红，零施工闭环**。逐字证据指针：本档 §二失败步原文、§三时间轴；拒收 run 全文见 `evidence/a2-stamp-key-separation-2026-11-12/VAL-A2-001-003.md` §5；验活宿主卡 #652（OPEN，留痕）。

## 五、验证命令锚（复核直用）

```
gh run view 43175441508 -R hdot123/infraro-core --json databaseId,number,event,conclusion,createdAt,headSha,displayTitle
gh run view 43175441508 -R hdot123/infraro-core --log        # ci-ok job → Zero-red aggregation 步
gh run view 43175831643 -R hdot123/infraro-core --log-failed # Validate 步拒收行
gh api repos/hdot123/infraro-core/commits/17519d27ed71114d95ac141b93b6d9bce40113a4/check-runs?per_page=100  # total=77，红面三类同链
gh run list -R hdot123/infraro-core --workflow=ci.yml --branch=main --created="2026-11-12T07:00:00+00:00..2026-11-12T14:30:00+00:00"  # 43177027614=#654 push success
```

口径：全部时点 UTC（元数据/日志为 GitHub API 原生 UTC 读数）；check-run 枚举含全部 workflow 的 latest-instance（按 headSha `17519d2`）。
