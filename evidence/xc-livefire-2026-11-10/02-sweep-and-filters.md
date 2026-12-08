# 02 · Schedule 对账面与噪声过滤面活体收证（去重/恢复/过滤素材档）

**面**：exception-catcher schedule tick（`17,47 * * * *`，观测周期=30 分钟）——对账兜底三类盲区（丢弃 run/timed_out/恢复审计）＋红 run 立卡追帧聚合。本轮主证 run：42935137351（2026-11-11 00:55:39Z 创建，01:00:36Z 收场，event=schedule，模式=observe，success）。

## 1. 承接件模式核实（修正版过滤法）

Guardrails 步日志同时含 `echo` 源码行（set-x trace，ANSI `[36;1m` 包装）与执行输出行——**判定实际模式只认无 ANSI 包装的裸行**：

```
$ gh run view --job $(…jobs[0].databaseId) --log | grep "Catcher mode: " | grep -v "36;1m"
Catch & ticket workflow failures	UNKNOWN STEP	2026-11-11T00:55:45.7534091Z Catcher mode: observe
```

2026-11-11 三个采样 run（42929101323 @00:09 / 42932166693 @00:32 / 42935137351 @00:55）全部 observe——**auto 计数器跨 pod 生命周期呈 observe 稳定态**（证伪准备档「pod 回收即清零→每次首跑」的机理解释；现象与结论不变：live 立卡必须 `-f dry_run=false` 显式锁）。变量直读（防列表截断假阴性，见主报告 §1）：

```
$ gh api repos/hdot123/infraro-core/actions/variables/XC_KILL_SWITCH
{"name":"XC_KILL_SWITCH","updated_at":"2026-11-10T12:01:59Z","value":"enabled"}
$ gh api repos/hdot123/infraro-core/actions/variables/XC_DRY_RUN
{"name":"XC_DRY_RUN","updated_at":"2026-11-10T12:02:03Z","value":"auto"}
```

## 2. 对账聚合（5 事件）× main 24h 红清单对平

tick 采集日志：

```
对账面采集：5 个事件（红 run 立卡/追帧＋丢弃 run 0＋恢复审计）
```

分组逻辑（workflow 源码锚定）：按 `(workflow, failed_job, branch_context=main)` 分组取**最新一红**。5 事件与红清单（`gh api …/runs?branch=main&created=>=2026-11-10T01:00Z` 过滤 failure/timed_out，24h 窗）逐面对平：

| # | tick 立卡候选标题 | 对应红源 run | 红 created | 备注 |
|---|---|---|---|---|
| 1 | `[统一异常承接] Board Sync 失败：Board sync & PR pipeline（主线）` | 42781594336 | 08:18:25Z | 24h 窗内唯一 BS 红（PR #610 合并窗口瞬态，job `Board sync & PR pipeline`） |
| 2 | `[统一异常承接] CI 失败：ci-ok（主线）` | 42833677816 | 14:23:58Z | 标本 CI run 的 ci-ok face（环2） |
| 3 | `[统一异常承接] CI 失败：quality-gate（主线）` | 42833677816 | 14:23:58Z | 同 run 的 quality-gate job face（传导红双 face 各一指纹） |
| 4 | `droid-task 执行失败: INFRA-1619 (linear-gateway)` | 42833723029 | 14:24:15Z | 标本环1（task 指纹，与事件面同源同指纹） |
| 5 | `[统一异常承接] Quality Gate 失败：quality-gate（主线）` | 42858108590 | 16:47:17Z | 24h 窗内最后一个 QG workflow 红（NOT_READY 瞬态，账目隔离见 01 档 §6） |

丢弃 run = 0（droid-task pending 溢出面窗口内无发生）。恢复审计 = 0 开放卡（无双卡风险面）。红清单其余条目（大量 QG workflow 红 01:17–14:07Z、BS 面外的 CI 红等）被「同组取最新」正确折叠——不重复立卡的聚合去重逻辑活体证据。

## 3. 去重/恢复/升级语义本地实测（真实数据喂纯函数）

脚本：`scripts/local_replay.py` 环2/环3 段（2026-11-11 本地 exit 0）。

### 3a. signal-set 幂等（防重放双计数）

```
replay same run -> action: None | body unchanged: True
```
同 run 重放 → `frames_next_action` 返回 None＋body 原样（signal-set `{42833723029}` 无变化静默）——**event 重放不双计数**活体级证据（VAL-M3-002 决策面）。

### 3b. 同源追帧＋升级触发（阈值实测）

```
new same-source frame -> action: append_frame | frames: 2 | escalation: {'occurrences': 2, 'should_escalate': True}
```
同源第二帧（异 run_id）落窗 → 追帧＋升级触发。阈值默认档＝7200s 滑窗 ≥2 帧（`exception_catcher.py:120-121`；呈裁②未裁）。

### 3c. 异源隔离（防混账）

```
escalation @2 frames(14:24+16:47 cross-source) -> occurrences: 1, should_escalate: False
```
跨源帧混入台账**不虚增计数**（per-card ledger 按指纹隔离——16:47 QG 红属 QG 指纹面，不入 DTE 卡台账）。

### 3d. 恢复判定（真实绿源）

```
recovery action: close
recovery comment: ✓ 源头已恢复（最新同源结论：success，run 42858660237）——恢复程序达成，承接件自动关闭本卡。
```
红结论/垃圾结论 fail-closed（`recovery_decision` docstring＋GREEN_CONCLUSIONS 白名单：红≠转绿、损坏证据宁可挂红卡人工看）。

## 4. 噪声过滤面活体打印（observe 输出＝决策面证据）

| 时点 | catcher run | 上游事件 | observe 决策 |
|---|---|---|---|
| 16:47:41Z | 42858108866 | QG wr success 腿 | `上游结论 success（非 failure/timed_out）→ 事件面零动作` |
| 16:48:04Z | 42858127148 | QG wr cancelled 腿（R2 rerun-infra 备份腿触发面，P8 裁定不承接） | `上游结论 cancelled（非 failure/timed_out）→ 事件面零动作` |
| 16:51:01Z | 42858660274 | CI wr failure（PR face：redfix2-supplement-tencent 分支） | `事件面采集：2 个失败 job 事件（workflow=CI，head=redfix2-supplement-tencent，conclusion=failure）` ×2 → `零动作（skip）：PR 阶段红自愈未消（watchdog/unlock-rerun/autofix 仍在兜）→ 不立卡` |
| 16:48:43Z | 42858272013 | QG wr failure（main face） | `[dry-run] create：… '[统一异常承接] Quality Gate 失败：quality-gate（主线）'` |

过滤语义与 architecture §2.1 噪声表逐条对上：success/cancelled 不承接；PR face 红让位自愈链；main face 红承接。**决策面被真实驱动**（VAL-X-002 的过滤面观察记录），但 observe 未落卡——自然承接（live 真卡）仍记 blocked（主报告 §0）。

## 5. VAL-X-002 口径判定（如实降级）

窗口期自然失败（24h 内 main 面 36 个红 run、5 个对账立卡候选、4 类过滤面事件）全部由 observe 模式处理。契约原句：「至少一次真实失败事件被承接件正确处理（**立卡**或按噪声规则正确跳过并留观测记录），无人工干预」——本轮无人工干预成立、跳过类留有观测记录成立、但「立卡」未发生（observe 只打印）。**整体记 blocked（降级证据），不冒充实弹通过**；补法＝live 模式下窗口期自然失败（或人工造红一并覆盖）。
