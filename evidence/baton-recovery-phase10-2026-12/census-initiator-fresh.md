# 第十阶段·发起件普查卷宗（从零独立普查）

**卷首口径**
- 清点日期：2026-12-06（实测帧 14:24–14:31 +08:00）
- 基线：`7d074aa2947170acd9aae82967e5d7235ad0b28c`（HEAD 实测；read-only-gate 验收见文末）
- 仓：`/Users/[USER]/infraro-core`（基线工作树只读）
- 数据源：仓内 `path:line`／git 只读枚举／`launchctl list`／`plutil -p`（过滤 EnvironmentVariables）／hooks.json（只取 id/execute-command/command）／CF API v4 HTTPS GET（1password-connect MCP `read_secret` 单进程注入；**取钥值零回显，但 recorder 层曾落盘，已清洗**——见下「敏感面更正」）／`gh api` 只读
- 判据唯一：该件**能不能发起动作**（派发／触发／补发／路由决策）。登记不构成豁免。
- 已知清单（`library/dispatch-map.md`）仅作起点，不豁免核验；本卷宗六面均为本轮从零实测。
- 证据纪律：每条判定引代码/配置/实测帧，不单引登记册文字。

---

## 面一 · 全仓 workflow 触发面

**枚举对账（实测帧）**

```
find .github/workflows -maxdepth 1 -type f -name '*.yml' | sort | wc -l  → 26
git ls-files '.github/workflows/*.yml' | sort | wc -l                   → 26
矩阵：find 26 = git ls-files 26 = 目录 ls 26（对平，零差）
```

`find` 集合与 `git ls-files` 集合逐名一致（26/26，零未跟踪、零已删残留）；#965 新增探针件 `tests/test_seal_registry_drift_contract.py` 位于 `tests/`，不属 `.github/workflows/*.yml` 分母，如实记「仓内件但不入 workflow 触发面」。

**26 件逐件 `on:` 触发器枚举归类**（锚为 `on:` 行号；键行号随附）

| # | 文件（`.github/workflows/`） | `on:` 锚 | 触发器（归类） |
|---|---|---|---|
| 1 | actions-budget-guard.yml | :35 | schedule :36、workflow_dispatch :38 |
| 2 | auto-merge-pipeline.yml | :52 | workflow_call :53 |
| 3 | auto-merge.yml | :74 | workflow_run :75、pull_request_target :82、schedule :84、workflow_dispatch :88 |
| 4 | board-sync.yml | :86 | issues :87、pull_request :89、workflow_run :91、workflow_dispatch :101、schedule :107 |
| 5 | branch-cleanup.yml | :12 | schedule :13、pull_request :15、workflow_dispatch :17 |
| 6 | ci.yml | :32 | push :33、pull_request :35 |
| 7 | droid-frontdoor.yml | :44 | issue_comment :45 |
| 8 | droid-review-lead.yml | :45 | workflow_call :46 |
| 9 | droid-review-watchdog-handlers.yml | :30 | workflow_call :31 |
| 10 | droid-review-watchdog.yml | :117 | workflow_run :118、schedule :122、workflow_dispatch :124、pull_request_target :129 |
| 11 | droid-review.yml | :55 | pull_request_target :56、workflow_run :59、workflow_dispatch :62 |
| 12 | droid-task.yml | :40 | repository_dispatch :41、pull_request_target :47、workflow_dispatch :49 |
| 13 | engine-consumer-audit.yml | :31 | schedule :32、workflow_dispatch :34 |
| 14 | evolution-governance.yml | :3 | pull_request_target :4 |
| 15 | evolution-heartbeat.yml | :42 | workflow_call :43、workflow_dispatch :73、schedule :77 |
| 16 | evolution-scan.yml | :53 | workflow_call :54、workflow_dispatch :79、schedule :83 |
| 17 | exception-catcher.yml | :51 | workflow_run :52、schedule :68、workflow_dispatch :74 |
| 18 | gate2-cross-repo-inspection.yml | :10 | schedule :11、workflow_dispatch :14 |
| 19 | merge-board.yml | :30 | schedule :31、workflow_dispatch :33 |
| 20 | publish-pypi.yml | :26 | push :27、workflow_dispatch :30 |
| 21 | qa.yml | :21 | pull_request :22、schedule :29、workflow_dispatch :32 |
| 22 | quality-gate.yml | :37 | pull_request :38、workflow_run :45 |
| 23 | release-please.yml | :8 | schedule :9、push :12、workflow_dispatch :17 |
| 24 | runner-image-pin-sentinel.yml | :32 | schedule :33、workflow_dispatch :38 |
| 25 | selfheal-bootstrap.yml | :23 | workflow_dispatch :24 |
| 26 | setup-labels.yml | :10 | workflow_call :11 |

**触发器聚合（实测帧，yaml.safe_load）**

```
issue_comment 1 / issues 1 / pull_request 5 / pull_request_target 5 / push 3
repository_dispatch 1 / schedule 14 / workflow_call 6 / workflow_dispatch 18 / workflow_run 6
总计 26 件（键计数可重叠，非文件数）
```

**归类判据**：`workflow_dispatch`／`workflow_call`／`workflow_run`／`schedule`／`repository_dispatch`／`issue_comment`／`issues`／`push`／`pull_request`／`pull_request_target` 十类均为 GitHub 侧触发面，**在 GitHub 内**，不属「图外能发起动作」清单；但其中被图外调用的下游：`droid-task.yml:41 repository_dispatch` 是 Mac 侧 `trigger-droid.sh` 的可能上游投递口（须区别 GitHub 触发面与图外发起端）。`evolution-scan.yml` 声明的仓外 runner 见 R1（面六）。

**新发现件（面一）**：零。26 件与 `git ls-files` 对平，无工作流触发面图外新发射件；#965 探针件为测试件、非触发面，已如实入账。

---

## 面二 · hooks.json 宿主路由 6 条 ＋ CLI hooks 14 条（9 事件键）

### 2a 宿主路由 `~/.factory/webhook/hooks.json`（6 条，实测帧）

只取 `id`／`execute-command`（`trigger-rule` 含令牌明文，禁读）：

| # | id | execute-command |
|---|---|---|
| H1 | linear-to-droid | `~/.factory/webhook/scripts/trigger-droid.sh` |
| H2 | wiki-refresh | `~/.factory/webhook/scripts/wiki-refresh.sh` |
| H3 | ci-failed | `~/.factory/webhook/scripts/ci-failed.sh` |
| H4 | factory-errors | `~/.factory/webhook/scripts/factory-errors.sh` |
| H5 | posthog-error | `~/.factory/webhook/scripts/trigger-error-droid.sh` |
| H6 | ci-complete | `~/.factory/webhook/scripts/trigger-ci-droid.sh` |

实测帧：JSON 数组首条目为 H1（`linear-to-droid`），6 条对平册面 6 条。

### 2b CLI 会话 hooks `~/.factory/hooks.json`（14 条／9 事件键，分列不混算）

实测帧（只取 `command` 字段首段，分列不混算）：

```
Notification 1 / PostToolUse 3 / PreCompact 1 / PreToolUse 3 / SessionEnd 2
SessionStart 1 / Stop 1 / SubagentStop 1 / UserPromptSubmit 1 = 14 条 / 9 键
```

命令落点分列（CIF-15／VAL-CENSUS-001 修复：原写「memory-hook 9 条＋其他 8 条＝17」与总数 14 自相矛盾，实测为 **7＋7＝14**）：`memory-hook --host factory --event *`（**7 条**；生命周期内建钩子）、`~/.factory/hooks/security-detect.sh`、`~/.factory/hooks/post-task-use.sh`、`~/.factory/hooks/security-gate.sh`、`~/.factory/hooks/log-task-start.sh`、`/opt/homebrew/bin/python3.12 -m memory_core.tools.session_end_logger`、`~/.factory/hooks/stop-guard.sh`、`~/.factory/hooks/log-subagent-stop.sh`（共 **7 条**本地会话钩子；7＋7＝14，与宿主路由 6 条不混算）。

**发起能力判定（CIF-7 更正）**：CLI hooks 为会话生命周期钩子（记录/守卫/内存日记/安全检测）；本轮已读 6 个 `~/.factory/hooks/*.sh`（curl/osascript/open http/nc/ssh/urllib/requests/http.client 零命中）＋memory-hook（269 行）＋hook_runtime_guard（40 行），**判定依据为读源＋stated limit**：memory-core `_gateway_*` 残面受读取策略边界未核，非「已证全链无发起能力」（对齐 D 表 CLI hooks 行 :367——r6/五轮自锚更正：原写 :362，r4 表 B 删行后该行实测 :367，逐行回读）。验证方法：施工期可读源码后核查 `_gateway_*` 段，并在会话内触发事件前后比对派发账本无新增记录。旧句「判定依据事件语义＋命令落点，归已证无发起能力节」作废，以本句为准。

**新发现件（面二）**：零。宿主 6 条＋CLI 14 条均与册面计数一致。

---

## 面三 · launchd 全量 L1–L10 ＋ 4 条新增 com.busiji*

**实测帧（`launchctl list` 只读枚举）**

```
launchctl list | grep -E 'com\.(factory|busiji)\.' | sort
-	0	com.busiji.zcode-snapshot-guard
-	0	com.factory.ci-timeout-watchdog
-	0	com.factory.docs-sync
-	0	com.factory.gateway-patrol
-	0	com.factory.local-branch-cleanup
-	0	com.factory.poll-releases
-	0	com.factory.webhook-hygiene
-	0	com.factory.webhook-reconcile
-	1	com.busiji.factory-hooks-healthcheck
-	1	com.busiji.op-secrets-launchenv
-	2	com.busiji.infra-drift-gate
-	3	com.busiji.memory-dr-backup
1230	0	com.factory.caffeinate
1233	0	com.factory.webhook
→ 14 条（com.factory.* 9 ＋ com.busiji.* 5）
```

**过滤口径（CIF-1 补）**：本节 label 过滤为 `com.(factory|busiji).*`（14 件：com.factory.* 9＋com.busiji.* 5），**不是用户域全量**。`~/Library/LaunchAgents/` 实测共 **27 个 plist**，过滤外 13 件逐一列名：①第三方 11 件——`com.google.GoogleUpdater.wake`、`com.google.keystone.agent`、`com.google.keystone.xpcservice`、`com.valvesoftware.steamclean`、`com.xrelay.client`、`homebrew.mxcl.logrotate`、`homebrew.mxcl.redis`、`netdisk_service`、`Nowledge Mem`、`org.samba.nmbd`、`org.samba.smbd`；②自建 2 件——`com.memory.daily-evolve`、`com.memory.daily-summary`（下段逐件登记待核）。`/Library/LaunchAgents/` 另有 4 个第三方 plist（Google keystone ×2／NetEase UURemote agent／OneKey bridge），均非发起件。plist 读取用 `plutil -p`／`plistlib` 只打印 Label/ProgramArguments/StartInterval/StartCalendarInterval/RunAtLoad/KeepAlive/WorkingDirectory（屏蔽 EnvironmentVariables，内含明文 key）。

**逐件判定（14 件，过滤内）**

| # | Label（plist） | 周期（实测） | 目标脚本（实测） | 职能（代码头注/配置证据） | 发起能力判定＋证据锚 | 三态 |
|---|---|---|---|---|---|---|
| L1 | com.factory.webhook | RunAtLoad true, KeepAlive true | `~/.factory/webhook/bin/webhook -hooks .../hooks.json -port 5555 -ip 0.0.0.0 -verbose -hotreload` | webhook-go :5555 入站宿主，挂载宿主 6 条路由 | **能**（配置锚：ProgramArguments 指向 hooks.json；路由 H1–H6 目标均为发射脚本，见面二） | 在跑（PID 1233） |
| L2 | com.factory.poll-releases | StartInterval 300 | `~/.factory/webhook/scripts/poll-releases.sh` | 5min 拉式发版轮询 | **能**（`poll-releases.sh:26` `TRIGGER_SCRIPT=.../trigger-release.sh`；`:201-217` 账本 `dispatch_attempted` 记账；`trigger-release.sh:3` 头注「发版公告 → droid exec 异步触发器」） | 在跑 |
| L3 | com.factory.ci-timeout-watchdog | StartInterval 300 | `~/.factory/webhook/scripts/ci-timeout-watchdog.sh` | CI 超时巡检 | **否**（`ci-timeout-watchdog.sh:8-10` 头注「Mac leg is notify-only — this watchdog records … no executor」；`:116` `notify_fallback` 仅记 `notify-suppressed`，无 exec/dispatch 调用） | 在跑，无发起能力 |
| L4 | com.factory.gateway-patrol | StartInterval 1800 | `~/.factory/webhook/scripts/gateway-patrol.sh` | 30min 网关巡查＋模型选择/回退＋自愈 | **能**（`gateway-patrol.sh:238` `log "dispatching fp=$FP model=$PATROL_MODEL"`；`:239` 主模型 `"$DROID_BIN" exec ... --tag gateway-patrol`；**`:246/:247` 失败回退 `"$DROID_BIN" exec --auto high -m "$FALLBACK_MODEL" ... --tag gateway-patrol`（CIF-12 补第二个 exec 派发点，原卷只引主模型点）**；`:269` `log "dispatched rc=$rc ..."` 原写 `:268` 为 log 行，一并重锚） | 在跑 |
| L5 | com.factory.webhook-reconcile | StartCalendarInterval :15/:45 | `~/.factory/webhook/scripts/reconcile-evolution.sh` | 每小时补发孤立演化卡（**补发腿，非卫生件**） | **能**（`reconcile-evolution.sh:3-4` 头注「push(webhook) + pull(本脚本) = 最终一致」；`:1696-1698`（仓副本锚；活副本实测 `:1702 bash "${SCRIPT_DIR}/trigger-droid.sh" …`）补触发） | 在跑 |
| L6 | com.factory.webhook-hygiene | 04:30 | `~/.factory/webhook/scripts/webhook-hygiene.sh` | TTL 清理 | **否**（`webhook-hygiene.sh:3` 头注「TTL 清理任务（locks/logs/status）」；全文零 exec/dispatch 调用） | 在跑，无发起能力 |
| L7 | com.factory.local-branch-cleanup | StartInterval 3600 | `~/.factory/webhook/scripts/local_branch_cleanup.sh` | 1h 分支清理 | **否**（`local_branch_cleanup.sh` 全文零 `droid exec`／`gh issue create`／`gh workflow run`；仅 `send_posthog_event_named` 遥测，`:131/:140/:148`） | 在跑，无发起能力 |
| L8 | com.factory.caffeinate | RunAtLoad true, KeepAlive true | `/usr/bin/caffeinate -disu` | 防休眠常驻 | **否**（系统守护进程，无脚本/网络/派发面） | 在跑（PID 1230），无发起能力 |
| L9 | com.factory.docs-sync | 03:00, RunAtLoad true | `~/.factory/knowledge/factory-docs/sync.py` | 文档同步 | **否**（`sync.py` 全文零 dispatch/trigger/workflow 调用；同步面） | 在跑（审查时点 exit 1，实测帧 `-	0` 为 PID 栏空、退出码 0；第九阶段曾观察 exit 1，读数随时点变化），无发起能力 |
| L10 | com.busiji.factory-hooks-healthcheck | 周一 09:30 | `~/.factory/hooks/hooks-health-check.sh` | hooks 注册面巡检 | **否**（`hooks-health-check.sh:50-57` `notify()` 仅 `osascript display notification`；`:122` 报 FAIL 后 `exit 1`，无派发调用） | 在跑（launchctl exit 1 为巡检报告 FAIL，属观测态），无发起能力 |
| N1 | com.busiji.infra-drift-gate | StartInterval 3600, RunAtLoad true | `~/.factory/webhook/scripts/drift-gate.sh --repo-root ~/infra-core` | 漂移门禁（prod vs repo webhook-scripts 一致性） | **否**（`drift-gate.sh:125-128` `git status --porcelain` 只读；`:150-178` `sync --check`＋逐文件 `diff -q`；末尾 `exit 0/1`，无 exec/dispatch） | 在跑（launchctl exit 2 为漂移告警），无发起能力 |
| N2 | com.busiji.memory-dr-backup | 02:30 | `~/.factory/backup/memory-dr-backup.sh` | memory/DR 备份到 R2 | **否**（`memory-dr-backup.sh:142` 备份 `~/.factory/webhook/scripts` 目录；`:149` `ENUM_CMD="python3 .../evolve_cli.py backup-paths"` 枚举路径；全文零派发调用） | 在跑（launchctl exit 3 为备份脚本退出码），无发起能力 |
| N3 | com.busiji.op-secrets-launchenv | RunAtLoad true | `~/.config/op/launch-secrets.sh` | 把 1Password vault 密钥注入 launchd 全局域 | **否**（`launch-secrets.sh:3-4` `fetch-secrets-mcp.sh interactive`＋`launchctl setenv`，仅环境注入，无动作发起；脚本 14 行全读） | 在跑（launchctl exit 1 为注入失败/告警），无发起能力 |
| N4 | com.busiji.zcode-snapshot-guard | StartInterval 300, RunAtLoad true | `~/.zcode-snapshot-guard/guard.sh` | 快照目录变更时清空并锁定 | **否**（`guard.sh` 18 行全读：`find ... -exec rm -rf`＋`chflags uchg`＋写日志，纯本地 FS 操作，零派发） | 在跑，无发起能力 |

**新发现件（面三·过滤内）**：4 条 com.busiji.*（N1–N4），与 `baseline-snapshot-p10` 新发现一致；已逐件实测 LaunchAgents plist＋脚本码判定，**四件均无发起能力**（N3 仅注入密钥环境、N1 只检查不修复、N2 只备份、N4 只清锁），如实入卷，不藏匿、不处置。

**新发现件（面三·过滤外，CIF-1）**：2 件自建定时件，均 `launchctl list` 实测在载、未入 `docs/governance/external-parts-registry.md`（`rg -i 'evolve_cli|daily-evolve|com\.memory\.|daily-summary|daily_summary_generator'` → 0 命中），**发起能力待核**（脚本源在 `~/memory/memory_core/tools/`，本轮读取被策略边界拦，未读源；不断言能或不能发起）：

| Label | 调度＋命令（plist 白名单字段实测） | launchctl 状态 | 发起能力判定＋逐件验证方法 | 三态 |
|---|---|---|---|---|
| com.memory.daily-evolve | `StartCalendarInterval` 00:10；`/opt/homebrew/bin/python3 ~/memory/memory_core/tools/evolve_cli.py run --all`；stdout/stderr → `~/.factory/logs/daily-evolve.log` | `launchctl list` → `- 1 com.memory.daily-evolve`（exit 1）；日志实测有 `gk-ensure 中止: dirty worktree, aborting (no stash...)` 与 `Git status`，证明对知识仓执行 git 操作 | **待核**：日志证其会跑 git 操作，但是否调 `droid exec`／`gh workflow`／`repository_dispatch` 未直证（源码在 `~/memory` 不可达）。验证方法（逐件）：可读源码后 `rg -n 'droid exec|gh issue create|gh workflow|repository_dispatch|trigger' evolve_cli.py` 看是否有派发原语；或施工期在 00:10 前后比对派发账本 `status/ledger/events.jsonl` 与该日志新增帧 | 待核（新增呈裁，不处置） |
| com.memory.daily-summary | `StartCalendarInterval` 23:55；`/opt/homebrew/bin/python3 ~/memory/memory_core/tools/daily_summary_generator.py --today --all-projects --fallback-days 3`；stdout/stderr → `~/.factory/logs/daily-summary.log` | `launchctl list` → `- 0 com.memory.daily-summary`（exit 0） | **待核**：调度在载、脚本源在 `~/memory` 不可达，零派发码直证。验证方法：可读源码后 `rg -n 'droid exec|gh issue create|gh workflow|repository_dispatch|trigger' daily_summary_generator.py`；或施工期在 23:55 前后比对派发账本与 `daily-summary.log` 新增帧 | 待核（新增呈裁，不处置） |

两件均按「新发现一律入卷＋handoff discoveredIssues 呈报」登记，**不改登记册（规划期零触碰）、不自行判在跑/无能力、不处置**。

---

## 面四 · crontab ＋ /Library/LaunchDaemons/ 旁路核查（空输出实测帧）

**实测帧（2026-12-06 14:26 +08:00）**

```
$ crontab -l 2>&1
(no output)
crontab exit=0
$ crontab -l 2>/dev/null | wc -c
       0
```

**实测帧（系统级 LaunchDaemons）**

```
$ ls -1 /Library/LaunchDaemons/ | wc -l
       5
$ for p in /Library/LaunchDaemons/*.plist; do plutil -extract Label raw -o - "$p"; done | sort
com.netease.uuremote.daemon
com.newtek.cmio.DPA.NDI
dev.orbstack.OrbStack.privhelper
io.github.clash-verge-rev.clash-verge-rev.service
ws.stash.app.mac.daemon.helper
$ ls -la /Library/LaunchDaemons/ | grep -Ei '(factory|busiji|hook|webhook|dispatch|droid|ci-|evolution|gateway|op-|memory|zcode)'
(no matches)
$ launchctl list | grep -Ei 'com\.(factory|busiji)\.'   # 用户域
→ 14 条见面三；sudo -n launchctl list 不可用（无免密 sudo，不索权）
```

判据：用户 crontab 空（0 字节），系统 LaunchDaemons 5 条均与 webhook/dispatch/droid 无关，旁路**零图外发起件**。

**新发现件（面四）**：零（空输出帧如上）。

---

## 面五 · CF 三账号 workers 只读 GET 对账

**取钥通道（FX-3 更正）**：1password-connect MCP `read_secret` 读 `sever` vault（`ozqqpvh5yvvxvyu64npq62a3ti`）的 `cloudflare-` 条目「凭据」字段；在单个 python3 进程内注入 `Authorization: Bearer` 头，本卷可见命令输出为零回显（输出只含 HTTP 状态/count/name/pattern/hostname，不含 token），本进程内无 cookie/文件写入；**但「零落盘」不成立**：mission transcript recorder 逐字记录工具结果，`read_secret` 返回值曾明文落 `worker-transcripts.jsonl` record 2（orchestrator 已于 2026-12-06 清洗为 `[REDACTED-CF-TOKEN]`；残余 32-hex account id 为标识符非凭据，见差异节 0）。账号 ID 本卷下述帧内确有完整 32-hex 值（`:204`/`:211`，为 API 请求路径而非凭据），不再声称「账号 ID 与 token 均不在卷宗落值（只留尾段）」；token 值不在卷宗落值。旧句作废，以本句及差异节 0／完整性自评面五为准。

### 账号3（`0a14f655…`，token 来源 `cloudflare-` 凭据）——实测完整

```
GET /accounts/0a14f65506fc5d39b9746f8f3050cc81/workers/scripts
  → HTTP 200 success=true count=3
    cf-pages-site            modified_on=2026-09-13T04:17:56Z
    droid-review-gateway     modified_on=2026-11-14T10:23:04Z
    droid-test-gateway       modified_on=2026-11-16T17:04:58Z
GET /zones → HTTP 200 success=true count=1
    zone 2a7c54610438… name=lumivane.dpdns.org
    GET /zones/2a7c54610438ed0cf4202be59bbde527/workers/routes
      → HTTP 200 success=true count=0 patterns=[]
GET /accounts/0a14f655…/workers/scripts/droid-review-gateway/domains
  → HTTP 200 success=true count=1 hostname=gh.lumivane.dpdns.org zone=2a7c54610438…
GET /accounts/0a14f655…/workers/scripts/cf-pages-site/domains
  → HTTP 200 success=true count=1 hostname=work1.lumivane.dpdns.org
GET /accounts/0a14f655…/workers/scripts/droid-test-gateway/domains
  → HTTP 200 success=true count=1 hostname=droid-test.lumivane.dpdns.org
NEG GET /accounts/0a14f655…/zones → HTTP 404 code=10404 (No route for that URI)
NEG GET /accounts/0a14f655…/zones/{zone}/workers/routes → HTTP 404 code=10404
```

对账结论：账号3 workers 3 件（`droid-review-gateway`／`cf-pages-site`／`droid-test-gateway`）与登记册 `docs/governance/external-parts-registry.md:12`（2026-12-06 更正入册）对平；routes 0 条、domains 每 worker 1 条。端点形式与 `library/census-gotchas.md:9` 一致（`/zones` 全局，非 `/accounts/{id}/zones`）。

### 账号2（Workers-12 条目，account id `b95f549e…`，与账号3 `0a14f655…` 非同一 account）——实测受阻

```
GET /accounts/{Workers-12 id}/workers/scripts → HTTP 401 success=false code=10000 Authentication error
GET /zones → HTTP 403 success=false code=9109 Invalid access token
```

判据：Workers-12 条目 token 不具 worker 列表读权限，不用于账号3 对账（账号3 改用 `cloudflare-` 凭据，实测 200）。账号2 无在册派发件，不列发起清单。

### 账号1（`97d8129421b7…`）——受阻，按 #2=② 以登记册为据标待核

```
GET /accounts/97d8129421b7…/workers/scripts （Workers-11 token；token 值本卷不落值——账号1/账号2 曾误用的那处伪 token 锚已删，本卷不代入任何真实 token 片段）
  → HTTP 429 code=10429 Rate limited
（第九阶段同通道实测：API 令牌 403 code 9109；Global API Key 字段为错误文本非真实 key）
```

判据：账号1 本轮无可用 token（限流／403／无效 key 三态），按 #2=② 以登记册 `docs/governance/external-parts-registry.md:10,:56` 为据标**待核**（7 workers：E3 github worker 反代、E4 droid-review-gateway 账号1实例、E5 5 件占位；E1/E2 已销账），不索权、不猜测、不落盘。

### CF 面发起能力判定（逐件，引代码/配置/实测）

| 件 | 位置 | 发起能力判据 | 三态 |
|---|---|---|---|
| E3 github worker 反代 | CF 账号1（待核） | 仓内同形件 `cf/gh-proxy/src/worker.js:89` 仅 `fetch()` 转发（`async fetch(request, env, ctx)` → `:134 await fetch(targetUrl)`），三层门禁（IP/key/host 白名单）只做转发决策，无 `droid exec`／`workflow dispatch`／`gh issue create`；代理转发属「收件验签＋路由转发」而非发起新动作 | 待核（账号1 受阻，按册面）；已证无发起能力（同形码证） |
| E4 droid-review-gateway ×2（账号1＋账号3）＋droid-test-gateway ×1（账号3） | CF workers | 账号3 live 三件实测存在（上帧）；仓内引用 `src/infra_core/engine/droid_review/redact_secrets.sh:18` 仅标 `x-ci-key` 门禁头、`tests/test_droid_review_byom_tailnet.py:33` 标「入口网关门禁职责」，零 `droid exec`／派发调用；中继（收验签→反代→门禁）——**发起能力判定为「否」属推断、非直证**：E4 部署源码不在仓内，同形码证只覆盖 E3 `cf/gh-proxy/src/worker.js`，对齐 D 表 :365（E4 行，CIF-24 r3 锚更正：原记 :359 是 E10 行；**r6/五轮自锚更正：原写 :360，r4 表 B 删行后该行实测 :365，逐行回读**；r7 同点复核仍为 :365——收尾锚定批，:360 旁注残留已同步更正）；施工期须只读 CF GET 取回 E4 源码复核（CDV-5） | 在跑（域名绑定实测）；无发起能力（推断，非直证） |
| E5 账号1 其余 5 workers 占位 | CF 账号1 | 无可用 token 本轮不可读；册面「占位登记」非发起能力证据，按待核不消费为事实 | 待核 |
| E10 cf-pages-site | CF 账号3 | live 实测 worker 存在＋`work1.lumivane.dpdns.org` 绑定；静态站，无派发代码（仓内零引用其发起面） | 在跑；无发起能力 |
| E1/E2 webhook/wangguan（CF） | CF 账号1 | 已销账死证：`docs/governance/external-parts-registry.md:42` 记 2026-11-11 live 枚举 7 件不含＋`GET /workers/scripts/{name}` 404；大哥删除 | 已销账（引死证） |

**新发现件（面五）**：账号3 live 3 件与 #967 更正后册面对平，零新发现；账号2/1 受阻如实登记，不将受阻读成新件。

---

## 面六 · 平台侧 GitHub App 订阅面（E15）＋ org 级 hook（E16）

**实测帧（GitHub 平台读端点探测）**

```
$ gh api /orgs/hdot123-org/hooks --jq 'length'
{"message":"Not Found", ... "status":"404"}
gh: This API operation needs the "admin:org_hook" scope.
```

判据：org hook 列表无读端点权限（404/需 `admin:org_hook`），与册面一致；**不得索权、不得把操作员活派给大哥**，维持待核口径。

| 件 | 位置 | 册面口径（无 API 读端点） | 发起能力证据锚 | 三态 |
|---|---|---|---|---|
| E15 GitHub App rdhi-gateway-2 订阅面 | App 设置面 | 23 项事件订阅（大哥 2026-11-11 00:56 验证，36→23；两项全留裁定 08:23）；`docs/governance/external-parts-registry.md:32,:61` | 出口凭据身份＝dispatcher github 腿 run actor `rdhi-gateway-2[bot]`（册面 :32）；App 设置面无 API 读端点，以大哥 00:56 验证为准；邮递行为属平台侧投递，能触发 GitHub 内 workflow | 在跑（册面口径），待核（API 读端点缺失） |
| E16 org 级 hook | `orgs/hdot123-org/hooks` | 精确挂点未直读；`docs/governance/external-parts-registry.md:33,:60` | 本轮 `gh api` 实测 404／缺 admin:org_hook scope（上帧）；挂点指向 `webhook.rdhi.dpdns.org` 属推断，不消费为事实 | 待核 |

**R1 Worker（`evolution-scan.yml` 声明的仓外执行体）**：`.github/workflows/evolution-scan.yml:101` `runs-on: ${{ fromJSON(inputs.runner || '["pve-linux"]') }}` —— 声明使用仓外 runner 标签 `pve-linux`；仓内零执行体实体（**引证面更正 CIF-6／CIF-16 可复现规则**：`94 命中／34 文件` 按以下口径实测可得——`rg -n 'pve-linux' . --glob '!.github/**' --glob '!evidence/**' --glob '!.mission-research/**' --glob '!.worktrees/**'` → **94 行／34 文件**（`rg` 默认不扫隐藏目录，故 `.github/` 不在其中）；另 `.github/workflows/` 显式单扫 `rg -n 'pve-linux' .github/workflows/` → **73 行／25 文件**，两集合因隐藏目录效应互斥、合计 94＋73＝167 行，与 `git grep -n 'pve-linux'` 全量口径（261 行／89 文件，含 worktree/证据等）不可混算。`94/34` 的 34 个文件是 `scripts/livetruth_probes.py:720/:751/:781` 活 truth 探针、`runner-tools.toml:41` 的 `labels = ["pve-linux"]` 契约、约 20 个测试契约与文档面，全部是契约/探针/文档面，不是 runner 注册/Listener 执行体。按「按声明登记待核，不消费为事实」口径：**待核**（R1 判定存活：发起能力若 runner 上驻留执行体则可发起，但仓内无执行体证据，不判在跑）。**注**：旧「全仓 `rg -n 'pve-linux'` 94/34」表述不可复现（裸 rg 恰得 94/34 仅因为隐含跳过 `.github/`），本条把口径写成显式 glob 命令，机械复现见上。

**H2–H6 目标脚本逐件判定**（面二目标的码证，本轮逐件读）：

| 目标 | 发起能力判定＋证据锚 | 三态 |
|---|---|---|
| H1 `trigger-droid.sh`（1448 行活副本） | **能**：`:3` 头注「Linear webhook → droid exec 异步触发器」；`:662 gh issue create`（fallback）、`:677` 起主流程；`:771` 账本 lib 接线；linear-gateway 段为 B2-5 休眠段（10-07 后零执行） | **休眠**（B2-5/B3）＋其余职能段在跑（需逐段区分，见下全量清单） |
| H2 `wiki-refresh.sh` | **能**：`:2` 头注「GitLab/GitHub push webhook → 本机 droid 执行 /wiki」；`:172` `log "Launching droid exec /wiki..."`、`:174` 真正 `"${DROID_BIN:-...}" exec --auto high "/wiki"`（后台子 shell 内 exec；`:176` `2>&1`。CIF-12 重锚：原写 `:171-174` 把 log 行算入、exec 字面实际在 `:174`） | 在跑（图外发射件，新发现判定，见「差异与登记」） |
| H3 `ci-failed.sh` | **能**：`:51` 头注「本脚本派发形态 = Linear comment → Linear webhook → trigger-droid（链式头）」；`:84 curl -X POST https://api.linear.app/graphql … commentCreate`（写 comment 触发下游 webhook） | 在跑（图外链式发射头） |
| H4 `factory-errors.sh` | **否**：全文 23 行，`:2` 头注「接收错误列表并记录日志（不自动修复）」；`:21` 显式「No auto-repair (droid exec removed)」 | 在跑，无发起能力 |
| H5 `trigger-error-droid.sh` | **能**：`:3` 头注「PostHog webhook → droid exec 异步触发器」；`:215` `gh issue create \`（`:216 --repo`、`:217 --title "PostHog 管道失败: droid exec crashed..."`、`:218 --body`；CIF-12 重锚：原写 `:215 gh issue create` 行号正确但缺后续实参行，补 `:215-218` 让判据可逐行回读） | 在跑（E9 终点已删，宿主侧仍接件；悬空投递） |
| H6 `trigger-ci-droid.sh` | **能**：`:3-6` 头注「CI complete webhook → Sessions API 注入当前 session / POST /api/v0/sessions/{id}/messages」；`:805 curl … -X POST "$API_URL"` | 在跑（注入腿） |
| L5/ET-05 `trigger-release.sh` | **能**：`:3` 头注「发版公告 → droid exec 异步触发器」；`:308-315` 预算/claim/记账；`:376` `droid exec --auto high --output-format json --tag ...` | 在跑（L2 下游） |
| E7 `trigger-droid.sh` 活副本 | 1448 行（活）vs 仓 1566 行；**已漂移**，仓为真源（`webhook-scripts/sync-webhook-scripts.sh:2`）；发起能力同 H1 | 在跑（整体），linear-gateway 段休眠 |

**E8 八件 Mac-only**（按 `docs/governance/external-parts-registry.md:25,:57` 定义，本轮逐件实测归类）：

实测 Mac-only 非 bak 件 8 件：`anchor_gate.py`、`evolution_adapters.py`、`evolution_utils.py`、`extract_anchor.py`、`factory-errors.sh`、`gateway-patrol-probe.sh`、`test-m5-rebinding.sh`、`README.md`（`comm -23` 实测帧：Mac 顶层非 bak `*.py`/`*.sh` **23 件** vs 仓顶层 **18 件** → 7 件 Mac-only＋`README.md`＝8；原「37−19」分母把 11 个 `.bak`、目录项与缓存计入，已更正 CIF-9）。逐件发起能力：

- `anchor_gate.py`／`extract_anchor.py`：仓内有正本（anchor 提取/门禁），无派发调用 → 无发起能力。
- `evolution_adapters.py`／`evolution_utils.py`：**adjacency 更正（CIF-25 r4，VAL-CENSUS-002）**：`evolution_adapters.py` **非仓外孤儿件**——仓内存在字节级相同的受跟踪正本 `src/infra_core/engine/evolution_adapters.py`（`cmp` exit 0、双方 18,454 字节，r4 实测帧），活副本与仓正本同源；`evolution_utils.py` 则是真漂移件（Mac 活副本 2,145 行 vs 仓正本 `src/infra_core/engine/evolution_utils.py` 2,368 行，`cmp` exit 1，两本各含 issue 写调用——仓正本 argv 起行 `:1189/:1906/:2338/:2345`）。两件同供 reconcile/heartbeat 调用的工具库，本身无 exec 入口 → 无**派发**发起能力（验证方法：rg `droid exec|gh workflow run|repository_dispatch|gh issue create` 于两文件零命中（rg exit 1，r4 复核活副本两件＋仓正本一件））。**CIF-17 判据警示**：漂移的 Mac 活副本 `evolution_utils.py` 实有 `gh issue close`/`gh issue comment` 写调用（**argv 起行四处：`:1034`（close）、`:1685`（view 只读）、`:2115`（comment）、`:2122`（close），`rg -n '"gh", "issue"'` 单行模式实扫恰此四处——`"gh",`在 `:1822` 单独起行、`"issue"`在 `:1823` 才出现（**r4/五轮 R-8 复核帧：`awk NR` 逐行回读实测 `:1821` `[`、`:1822` `"gh",`、`:1823` `"issue",`、`:1824` `"comment",`——r4 正文写 `:1824` 是错位锚，五轮按帧更正为 `:1823`**），单行模式匹配不到，为第五处 comment 写调用的**跨行展开**，全跨行段 `:1822-1831`；跨行展开共两处：`:1428-1434`（comment）、`:1761-1767`（close），r4 重导：r2/r3 写的「argv 起行五处含 :1822」不可复现（`:1822` 行面只有裸 `"gh",`），按 rg 单行实扫口径改记「四处 argv 起＋两处跨行展开」**），旧判据只查 `droid exec|gh issue create|workflow` 得零就断言「全文件无 subprocess 派发」是假阴性；结论（无**派发/触发**能力）不变，但判据须改为「issue 写回≠派发触发」并重导（详见 `census-dependency-verify.md` E8-4／CDV-6；调用点清单 r4 同步至该卷 E8-4 行）。
- `factory-errors.sh`：见 H4，无发起能力。
- `gateway-patrol-probe.sh`：`:3` 头注「只读健康探测」，ssh node1 只读 Python → 无发起能力（**新发现：ssh 远端可读但本轮未执行，不判在跑行为**）。
- `test-m5-rebinding.sh`：`:4-8` 头注「Stubbed behavior tests … 手动集成场景文档，自动化不调用」→ 无发起能力（本轮不执行）。
- `README.md`：文档 → 无发起能力。

**新发现件（面六）**：R1 按声明待核（非新发现，已知件）；E15/E16 册面口径与实测 404 一致，零新发现。

---

## 核心产出 · 「图外能发起动作」全量清单（三态分类＋发起能力证据锚）

> 三态：**在跑**＝launchctl 实测在跑/脚本头注与调用点在案；**休眠**＝历史裁定零执行待删；**待核**＝无读端点/无 token/仓内无实体，如实标待核不消费为事实。

### A. 在跑（图外发射件，逐件）

| 件 | 位置 | 职能 | 发起能力证据锚（代码/配置/实测，非登记册文字） |
|---|---|---|---|
| L1 webhook-go 宿主（＝E6） | `com.factory.webhook` plist；PID 1233 | :5555 入站宿主，路由 6 条 hooks | plist ProgramArguments 挂 hooks.json；H1/H3/H5/H6 目标均为发射脚本（面二） |
| L2 poll-releases | `com.factory.poll-releases`，300s | 拉式发版轮询 | `poll-releases.sh:26` TRIGGER_SCRIPT→`trigger-release.sh`；`:201-217` 记账；`trigger-release.sh:3` 头注 droid exec 触发器 |
| L4 gateway-patrol | `com.factory.gateway-patrol`，1800s | 巡查＋自愈派发 | `gateway-patrol.sh:239` 主模型 `"$DROID_BIN" exec --tag gateway-patrol`；`:247` 回退模型 `"$DROID_BIN" exec -m "$FALLBACK_MODEL" ... --tag gateway-patrol`（CIF-12 补第二派发点，与面三 `:137` 逐字一致）；`:269` log "dispatched" |
| L5 webhook-reconcile | `com.factory.webhook-reconcile`，:15/:45 | 孤立卡补发腿（非卫生件） | `reconcile-evolution.sh:3-4` 头注 pull+补触发；`:1696-1698`（仓副本锚；活副本 `:1702 bash "${SCRIPT_DIR}/trigger-droid.sh" …`） |
| H2 wiki-refresh | hooks.json[1] | push webhook→本机 droid /wiki | `wiki-refresh.sh:2` 头注；`:174` `droid exec --auto high "/wiki"`（CIF-18 r3 锚传导（VAL-CENSUS-002）：A 段原写 `:171-174` 把 log 行 `:172` 与空行算入 exec 跨度，逐行回读后统一为本行 `:174`，与面六 `:282` 差异节 `:392` 同源（r6/五轮自锚更正：原写 :387，r4 表 B 删行后该差异条目实测 :392，逐行回读）；`:175-176` 为 `--auto high`／`"/wiki"` 实参行） |
| H3 ci-failed | hooks.json[2] | Linear comment→下游 webhook→trigger-droid | `ci-failed.sh:51` 头注；`:84 curl -X POST … commentCreate` |
| H5 posthog-error | hooks.json[4] | PostHog→droid exec | `trigger-error-droid.sh:3` 头注；`:215 gh issue create`（`:216 --repo`、`:217 --title`、`:218 --body`，CIF-12 补实参行（与面六 `:285` 逐字一致，CIF-18 r3 锚传导核对通过）） |
| H6 ci-complete | hooks.json[5] | CI complete→Sessions API 注入 | `trigger-ci-droid.sh:3-6` 头注；`:805 curl -X POST "$API_URL"` |


### B. 休眠（待删，逐件）

> **r4（CIF-19 终局，VAL-CENSUS-002）**：原表 B 两行中的「release-announce 死推送腿」行**已删**——它不是独立在册件，是死腿已拆的 ET-03 历史面，脚本本体的三态已在**面六表（§六 H2-H6/L5 逐件表）「L5/ET-05 trigger-release.sh」行**（本卷 `:287`；**r4/五轮指针更正：原写「表 A L5/ET-05 行」，但表 A 无 trigger-release.sh 独立行（脚本只出现在 L2 行证据单元格内），该行实在面六表，指针指面六表**）以「在跑」登记（活副本 `:376` `with_timeout 3600 droid exec`＋L2 每 300s 调用），逐件处置按 A 段路径走；历史注记见下引号行。**表 B 现只余一件**：B2-5。
>
> 历史注记（原表 B 行原文存档）：「release-announce 死推送腿｜`trigger-release.sh`｜发版公告→droid exec｜……『死』指历史裁定下游接收面已停，非脚本本身消失」。

| 件 | 位置 | 职能 | 发起能力证据锚 | 前置依赖 |
|---|---|---|---|---|
| B2-5＝B3 Mac 发射段（H1 linear-to-droid＋trigger-droid.sh linear-gateway 段） | hooks.json[0]；`trigger-droid.sh` 活副本 1448 行 | Linear webhook→droid exec | `trigger-droid.sh:3` 头注「Linear webhook → droid exec 异步触发器」；`:677` 起主流程；hooks.json[0] id=linear-to-droid 指向该脚本 | 删除前须证零依赖（三路证明设计由 census-dependency-verify 特性承接） |

<!-- CIF-19 r4：release-announce 死推送腿行已从表 B 删除（非独立在册件＝ET-03 历史面，在跑状态以面六表 L5/ET-05 行为准（本卷 :287；r4/五轮指针更正：原写「表 A」不确——表 A 无该行，脚本只在 L2 行证据单元格出现），见本节头注） -->

### C. 待核（不消费为事实）

| 件 | 位置 | 待核原因 | 证据锚 |
|---|---|---|---|
| R1 Worker | `evolution-scan.yml:101` 声明 runner `pve-linux` | 仓内零执行体实体（`rg -n 'pve-linux' . --glob '!.github/**' --glob '!evidence/**' --glob '!.mission-research/**' --glob '!.worktrees/**'` → 94 行／34 文件＝契约/探针/文档面；`.github/workflows/` 另 73 行／25 文件；见 CIF-6/CIF-16 可复现规则） | `:101 runs-on: ${{ fromJSON(inputs.runner || '["pve-linux"]') }}` |
| E15 App 订阅 rdhi-gateway-2（含读端点缺口，合并原两行） | GitHub App 设置面 | 平台侧事件订阅投递（23 项）；App 设置面无 API 读端点，以 00:56 验证为准（原「E15 读端点」为同件拆行，已并入本行） | 册面 :32 载 run actor `rdhi-gateway-2[bot]`（API 无读端点，以 00:56 验证为准）；**证据强度：册面+平台验证，非本轮 live 读端点**；`gh api` 不提供 App webhook 订阅读取 |
| E16 org hook | `orgs/hdot123-org/hooks` | 平台侧 org 事件投递；404／需 admin:org_hook，挂点 `webhook.rdhi.dpdns.org` 属推断不消费为事实（合并原两行为一件） | 本轮 `gh api /orgs/hdot123-org/hooks` 404 帧；**发起能力未直证，按待核** |
| 账号1 CF 7 workers | CF 账号1 | token 受阻（429/403/无效 key） | 本轮 429 帧；按 #2=② 以册面 :10,:56 为据 |
| Workers-12 凭据条目（第四个未登记 account id） | 1Password item `lfvgqzc76tdlskgeqe6n4e4pxi`，`账户id`=`b95f549e…` | **该 id 既非登记册账号2（`3f160f86…`，0 workers）也非账号3（`0a14f655…`），是登记册未收的第四个 account id**；其 `API 令牌` 对 workers 端点 401/403，无法 live 对账，按待核不消费为事实（CIF-14／VAL-CENSUS-001 修复：原面五标题误标「账号2」，登记册 :11 的账号2 是 `3f160f86…`） | `library/census-gotchas.md` 凭据↔账号映射条（item id `lfvgqzc76tdlskgeqe6n4e4pxi` ↔ `b95f549e…`）＋本轮 401/403 帧；**登记册 `docs/governance/external-parts-registry.md:11` 账号2=`3f160f86…` 可逐行回读**；规划期零改登记册，只登记呈裁 |
| E5 5 占位 workers | CF 账号1 | 无 token，册面仅占位 | 册面 :10 |
| com.memory.daily-evolve（过滤外自建定时件）＋其**休眠 git-push 图外写支路** | `~/Library/LaunchAgents/com.memory.daily-evolve.plist`；命令 `/opt/homebrew/bin/python3 ~/memory/memory_core/tools/evolve_cli.py run --all`，00:10，stdout/stderr→`~/.factory/logs/daily-evolve.log`；**写支路：`~/memory/memory_core/evolution/sediment.py:845` `push_result = _git_run(["push"], global_kb_root, check=False)`，默认 `push=True`（`:776` `do_push = git_config.get("push", True)`），目标＝global-kb GitHub 仓（图外写路径）** | 日志 `:889-950` 有 `gk-ensure 中止: dirty worktree, aborting (no stash…)` ＋ `Git status`，证其对知识仓执行 git 操作；**`sediment.py:845` 的 `git push` 是向 GitHub 远端写（图外写路径），当前休眠（81 次 aborted runs、目标仓 0 workflows/0 hooks、末次提交 2026-09-16，user-testing r1 实测），但代码路径在位且默认 `push=True`——为「能发起动作」的候选，按 #17 冻结现状逐件呈裁，本卷不自行改判、不消费为「已发起」事实**；未直证 `droid exec`／`gh workflow`／`repository_dispatch` | 证据锚：plist 白名单字段（Label/ProgramArguments/StartCalendarInterval 00:10/StandardErrorPath，屏蔽 EnvironmentVariables）＋`launchctl list` → `- 1 com.memory.daily-evolve`（exit 1 观测值）＋日志 `:889-950` git 操作帧＋**`~/memory/memory_core/evolution/sediment.py:776`（`push=True` 默认）／`:845`（`_git_run(["push"], global_kb_root)`）**（user-testing r1 实测；`:841` `git remote` 无远端则不推）＋登记册 `rg -i 'com\.memory\.|daily-evolve|evolve_cli|sediment'` → 0 命中。逐件验证方法：①可读源码后 `rg -n 'droid exec|gh issue create|gh workflow|repository_dispatch|git push|_git_run' evolve_cli.py sediment.py`；②目标 global-kb 仓只读 `gh api` 查 workflows/hooks/最近提交（r1 已测 0/0/2026-09-16）；③施工期 00:10 前后比对目标仓远端 refs 是否新增提交与该日志新增帧；**呈裁指向：进计划书待裁清单，按 #17 逐件裁定「迁移 GitHub 内／退役删除／证无发起能力留置」三选一，本卷只登记不处置**（VAL-CENSUS-002 修复 CIF-13） |
| com.memory.daily-summary（过滤外自建定时件） | `~/Library/LaunchAgents/com.memory.daily-summary.plist`；命令 `/opt/homebrew/bin/python3 ~/memory/memory_core/tools/daily_summary_generator.py --today --all-projects --fallback-days 3`，23:55，stdout/stderr→`~/.factory/logs/daily-summary.log` | 脚本源在 `~/memory/memory_core/tools/`，按读取纪律不可达、未读源码；日志为多项目扫描/`[skip] A 层数据不存在`帧，零派发原语直证；**发起能力＝UNVERIFIED，不断言能或不能发起** | 证据锚：plist 白名单字段（Label/ProgramArguments/StartCalendarInterval 23:55/StandardErrorPath）＋`launchctl list` → `- 0 com.memory.daily-summary`（exit 0 观测值）＋日志 git/派发字面零命中＋登记册 0 命中。逐件验证方法：可读源码后 `rg -n 'droid exec|gh issue create|gh workflow|repository_dispatch|trigger' daily_summary_generator.py`；或施工期在 23:55 前后比对派发账本与该日志新增帧；验证前维持 UNVERIFIED |

### D. 已证无发起能力件单列（每件判据＋验证方法）

| 件 | 判据（本轮证据） | 验证方法（可机械复现） |
|---|---|---|
| L3 ci-timeout-watchdog | `ci-timeout-watchdog.sh:8-10` 头注 notify-only/no executor；`:116` 仅 notify 记录 | `rg 'droid exec|gh issue create|workflow run|curl.*POST' ci-timeout-watchdog.sh` → 零 executor 命中 |
| L6 webhook-hygiene | `:3` 头注 TTL 清理；全文零 exec/dispatch | 同上 rg 零命中；只 `send_posthog_event_kv :240` 遥测 |
| L7 local-branch-cleanup | 全文零 exec/dispatch；仅遥测 `:131/:140/:148` | 同上 rg 零命中 |
| L8 caffeinate | plist ProgramArguments `/usr/bin/caffeinate -disu`，系统守护 | `plutil -extract ProgramArguments` 帧（面三） |
| L9 docs-sync | `sync.py` 401 行零 dispatch/trigger/workflow 调用 | `rg 'dispatch|trigger|workflow|droid exec' sync.py` → 零命中 |
| L10 hooks-health-check | `hooks-health-check.sh:50-57` notify() 仅 osascript display notification | rg `droid exec|gh issue|curl.*POST|dispatch` → 零命中 |
| N1 infra-drift-gate | `drift-gate.sh:125-128,150-178` 只读 git status/diff/sync --check | 同上 rg 零命中（面三） |
| N2 memory-dr-backup | `memory-dr-backup.sh:142,149` 备份/枚举路径；零派发 | 同上 rg 零命中 |
| N3 op-secrets-launchenv | `launch-secrets.sh:3-4` 仅 fetch＋launchctl setenv | `cat` 14 行全读帧（面三） |
| N4 zcode-snapshot-guard | `guard.sh` 18 行全读：find rm + chflags uchg + log | 同上 `cat` 帧 |
| H4 factory-errors | `factory-errors.sh:2,:21` 头注不自动修复；23 行全读 | `cat` 帧（面二/面六） |
| E3 github worker 反代 | `cf/gh-proxy/src/worker.js:89,134` 仅 fetch 转发＋三层白名单门禁 | `rg 'droid exec|workflow|issue create' worker.js` → 零命中 |
| E10 cf-pages-site | live 存在＋静态站域名绑定；零派发码 | 同上 live GET 帧 |
| E4 CF 中继 ×3（账号3） | 同形件 `cf/gh-proxy/src/worker.js:89,134` 仅 fetch 转发；E4 部署源码不在仓内（推断，非直证）（对齐本表 E8 行上方 :365 即本行——r7 旁注更正：原写 :360，r4 表 B 删行后 E4 行实测 :365，逐行回读；r7 收尾锚定批更正） | `rg 'droid exec|workflow run|issue create' cf/` 零命中（只覆盖同形件 E3）；施工期须 CF 只读 GET 取回 E4 源码复核（CDV-5） |
| E8 八件（Mac-only） | 逐件判据见面六；无 exec/派发入口 | `comm -23` 枚举帧＋逐件 rg 零命中（**CIF-21 r3 断言更正（VAL-CENSUS-002）：「逐件 `rg 'droid exec|gh issue create|workflow'` 零命中」原句不可复现为真**——同模式在 `factory-errors.sh` 命中 1（`:21` `No auto-repair (droid exec removed)` 头注）、`test-m5-rebinding.sh` 命中 6、`README.md` 命中 13（文档/STUB/头注字面，均非真实调用），仅 4 件 Python 工具（anchor_gate/extract_anchor/evolution_adapters/evolution_utils）对该模式为零；判据改写为：发射能力以「真实调用 vs 字面（STUB/头注/文档）」逐处上下文判定为准，Python 四件的发射原语模式 `droid exec|gh workflow run|repository_dispatch|gh issue create` 零命中（rg exit 1 实测），shell/文档件的命中行逐条核为非调用字面） |
| CLI hooks 14 条 | 9 事件键均为会话生命周期钩子，命令落点为 memory-hook/guard/logger；本轮已读 6 个 `~/.factory/hooks/*.sh`（零 outbound-capable 调用）＋memory-hook（269 行）＋hook_runtime_guard（40 行）；memory-core `_gateway_*` 残面受读取策略边界未核，记为**stated limit**（非已证全链） | `rg` 六脚本 curl/osascript/open http/nc/ssh/urllib/requests/http.client → 零命中（CIF-7 补读帧）；施工期可在会话内触发事件后比对派发账本无新增 |
| E9 PostHog destination 终点 | **配置/实测锚（CIF-20 r3 路径＋判词更正，VAL-CENSUS-002）**：登记册 `:26` 记 E1 worker 本体已删、停发（`R1_ROUTE_ERROR=false @13:25Z`）；仓内冻结面 `evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js` 为已删 E1 worker 部署源码（r3 路径更正：`redfix-supplement-2026-11-10` 目录不存在，原 CIF-10 锚路径失效；该文件实测存在 **1992** 行——r4 行数更正：r3 卷宗写「2092 行」是误记，`wc -l evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js` 实测 1992，r4 重放帧见 fix 卷宗 §三）。**判词更正**：该 Worker 源码 `:878-886` 的 `route()` 实有 PostHog 入站识别（`x-posthog-token` 头 → `path: "/hooks/posthog-error"` 转发决策）、`:1814-1826` 实有对 `CI_WEBHOOK_BASE + "/hooks/posthog-error"` 的 `fetchWithRetry` POST 转发——**「无 PostHog 出站」旧判词不实，撤回**；事实是：该已删 Worker 是 H5（posthog-error → Mac trigger-error-droid.sh）的**上游转发器**，E1 删除后这条 Mac 侧 H5 链的上游供料断供（H5 终点已删悬空＋上游转发器已删，双层悬空）。destination 配置处置随 B2-2 呈裁 | `docs/governance/external-parts-registry.md:26`（登记佐证）＋`evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js:878-886,:1814-1826`（已删终点部署源码＋其实有 PostHog 转发码，仓内实体，r3 逐行回读）；**PostHog 平台侧 destination 配置本体不在仓内——平台写操作属大哥侧、本卷不索权，标 stated limit**（VAL-CENSUS-002 修复 CIF-10，路径与判词经 CIF-20 r3 更正） |
| E11 腾讯 SCF receiver | **配置锚（仓内冻结面）**：`evidence/redfix-supplement-2026-11-10/frozen-scf/settings-receiver.json` 的 `Handler=index.main`／`Triggers=[]`／`Environment.Variables` 仅 `COS_BUCKET`/`COS_REGION`/`GITHUB_WEBHOOK_SECRET`/`LINEAR_WEBHOOK_SECRET`（只做验签＋写账本，无出站派发配置）；`triggers-receiver.json` 的 `TotalCount=1`／`Type=http`／`BoundResources Domain=webhook.rdhi.dpdns.org` 证明唯一触发面是入站 HTTP；已裁留（在役订阅 B 喂食源） | `evidence/redfix-supplement-2026-11-10/frozen-scf/settings-receiver.json`（`Handler`/`Triggers`/`Environment.Variables` 字段，secret 值已星号屏蔽，只取键名）＋`triggers-receiver.json`（`TotalCount`/`Type`/`BoundResources`）＋登记册 `:28`（裁留佐证）；**SCF 函数源码 `index.main` 本体不在仓内——「零出站派发」的码级直证缺位，标 stated limit，施工期须只读取回源码复核**（VAL-CENSUS-002 修复 CIF-10） |
| E12 腾讯 COS 账本桶 | **配置锚（仓内冻结面）**：`evidence/redfix-supplement-2026-11-10/frozen-scf/settings-receiver.json` 的 `Environment.Variables COS_BUCKET=webhook-events-1253677650`／`COS_REGION=ap-tokyo` 证 receiver 写入目标；`frozen-cos/` 冻结清单证桶对象仅 `events/{linear,github}/`＋`state/`（存储面）；读腿随 E13 退役（死证见 E 表），纯存储面 | `evidence/redfix-supplement-2026-11-10/frozen-scf/settings-receiver.json`（bucket/region 键）＋`evidence/redfix-supplement-2026-11-10/frozen-cos/`（桶对象冻结清单）＋登记册 `:29`（佐证）；**桶内容 live 只读对账本轮未跑（CF/COS 取钥通道受阻）——「纯存储面」按冻结面＋死证推证，标 stated limit**（VAL-CENSUS-002 修复 CIF-10） |
| repositories.yml（配置件） | `~/.factory/config/repositories.yml:154-161` 为 repoPath/githubRepo 映射配置，无可执行入口；H2 的 `wiki-refresh.sh:58-106` 只读其映射作路由 | `sed -n '154,161p' ~/.factory/config/repositories.yml` 只读帧；`rg 'exec|dispatch|trigger|curl' repositories.yml` → 零命中（CIF-8 补齐判定） |

### E. 已销账件（引登记册死证）

| 件 | 死证锚 |
|---|---|
| B1 腾讯 dispatcher 派发腿 | `docs/governance/external-parts-registry.md:70` 引 `evidence/redfix-tencent-retirement-2026-11-11/`（原 `:40` 是待核清单，非死证——CIF-4 重锚） |
| B2 COS 触发（TriggerId 389813） | 同上 `:71`（TotalCount=0 死证；原 `:41` 同为待核清单） |
| E1 CF webhook worker | `docs/governance/external-parts-registry.md:42`：2026-11-11 live 清单不含＋`GET /workers/scripts/webhook` 404，大哥删除 |
| E2 CF wangguan worker | 同上 :43 |
| E13 腾讯 SCF `webhook-dispatcher`（＋COS 触发器 389813） | `evidence/redfix-tencent-retirement-2026-11-11/retirement-receipt.md` §1 步 6-7/10（DeleteFunction → ResourceNotFound.Function；`ListTriggers` 389813 → TotalCount=0）＋`evidence/redfix-tencent-retirement-2026-11-11/frozen-scf/`（删前冻件与逐步响应）＋登记册 `:30`/`:44`（VAL-CENSUS-002 修复 CIF-11 补锚） |
| E14 腾讯 SCF `webhook-topology`（＋timer 390077） | 同上 `retirement-receipt.md` §1 步 8-9/10（函数 404＋`ListTriggers` TotalCount=0）＋`frozen-scf/` 冻件＋登记册 `:31`/`:45`（VAL-CENSUS-002 修复 CIF-11 补锚） |

---

## 差异与登记节

0. **敏感面更正（CIF-3）**：卷首原写「CF 取钥零回显零落盘」不成立。事实：本卷可见的 CF 命令输出仅含 HTTP 状态/count/name，取钥值零回显；但 mission 的 transcript recorder 逐字记录工具结果，`1password-connect___read_secret` 返回值曾以明文落 `worker-transcripts.jsonl` record 2（session `afa2b54a…`，skeleton `:557`；account id 在 `:518`）。orchestrator 已于 2026-12-06 将该 token 清洗为 `[REDACTED-CF-TOKEN]`，本轮残余 token 形态扫描（该占位除外）零命中，伪 token 片段零命中。本卷改记「取钥值零回显，但 recorder 层曾落盘，已清洗」；系统性根因（recorder 不截断工具结果）登记于 `library/census-gotchas.md`。
1. **L9/L10 退出码随时点变化**：第九阶段审查时点 exit 1，本轮 `launchctl list` 帧 L9=`- 0`、L10=`- 1`（L10 巡检 FAIL 属其检查逻辑）。结论：退出码是观测值，不作为「发起能力」判据。
2. **账号3 token 归属**：`[EMAIL]-Workers-12` 条目的 token 对账号3 `workers/scripts` 返回 401；`cloudflare-` 条目「凭据」字段对账号3 返回 200（3 件），本轮以后者对账。账号2 无在册派发件，不列发起清单。
3. **账号1 受阻**：本轮 Workers-11 token 429（历史上 403/无效 key），按 #2=② 以册面标待核，不索权不猜测。
4. **H2 wiki-refresh 目标脚本**：头注 `:2` 与 `:174`（`droid exec` 真正执行行；`:172` 是 log、CIF-12 重锚）明确 `droid exec`，为**在跑图外发射件**；登记册 H2 行只标「目标脚本发起能力待细核」，本卷宗以码证补判，入全量清单 A 段并呈裁（不处置）。
5. **H3 ci-failed 目标脚本**：`:84 curl -X POST … commentCreate` 为链式派发头，同样以码证补判为在跑发射件，呈裁。
6. **E8 八件身份**：册面 A 段 §4 未逐件列名，本轮以 `comm -23` 实测（Mac 顶层非 bak `*.py`/`*.sh` 23 件 − 仓顶层 18 件 → 7 件＋`README.md`＝8；更正 CIF-9）确定八件身份：anchor_gate.py／evolution_adapters.py／evolution_utils.py／extract_anchor.py／factory-errors.sh／gateway-patrol-probe.sh／test-m5-rebinding.sh／README.md。若册面 A 段 §4 另有口径，以差异呈裁，不自改册面。
7. **L5 补发腿**：按 `census-gotchas` 末条口径，`reconcile-evolution.sh:1696-1698` 的补触发不取 ledger claim，失败后下个 tick 重评重发；本卷宗只判发起能力，不照抄「claim 后跳过」叙事。
8. **FX-1/FX-4 r2 全量清单收口**：两件 `com.memory.*`（面三 :155-156 已登记）现已入核心产出 C 表（**:340-341**，CIF-23 r3 锚更正：原记「:339-340」与落盘实态差一行——:339 是 E5 行、:340/:341 才是两件 com.memory.* 行），逐件带位置/待核理由/证据锚/逐件验证方法，**发起能力记 UNVERIFIED、不断言**；C 表原 E15 拆行合并为 :335 一行、E16 重复行合并为 :336 一行（原 :337/:340 两行并一），消除「7 行 5 件」重复分母，供 plan-per-item-disposition 逐件消费（**r3 复核：C 表体七行为 :334-340 ＋ com.memory 补录后实为八行 :334-341，R1/:334、E15/:335、E16/:336、账号1/:337、Workers-12/:338、E5/:339、daily-evolve/:340、daily-summary/:341**）。
9. **FX-2 r2 交叉引用回归修复**：本卷在 r1 修复轮由 395 行增至 410 行，兄弟卷宗 `census-blocked-faces.md` 九处引用曾全部失效；r2 修复时本卷再增至 411 行（差异节新增 #8/#9 两行），兄弟卷宗已逐行二次回读重锚（该卷 §六锚表＋差异节 #6），后续改本卷任何行须重新核对该卷引用。**r3（UT-r2）再增至 417 行（差异 #11 新增＋B/E9/A/D 各行加长＋锚索引 UT-r2 行新增），兄弟卷宗十处引用已按 r3 落盘态第三次逐行回读重锚（见该卷差异节 #8）**。
10. **UT-r1 收敛修复（fix-m1-ut-round1，VAL-CENSUS-002）**：表 D E9/E11/E12 补非登记册锚（E11 引 `evidence/redfix-supplement-2026-11-10/frozen-scf/settings-receiver.json` 的 `Handler`/`Triggers`/cos 键＋`triggers-receiver.json`，SCF 源码不在仓内标 stated limit；**CIF-20 r3 更正：E9 原引 `redfix-supplement-2026-11-10/frozen-cloud/…` 路径不存在（该目录下无 `frozen-cloud/`），真路径＝`evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js`，E9 行已改引（本表 D E9 行）**）；E13/E14 补 `retirement-receipt.md` §1 步 6-7/8-10 死证行锚；H2（`:174` exec）、H5（`:215-218`）、L4（`:239` 主＋`:247` 回退双派发点）锚按实测重锚；`com.memory.daily-evolve` 休眠 git-push 支路（`~/memory/memory_core/evolution/sediment.py:845`、默认 `push=True` `:776`）入 C 表逐件带验证方法＋呈裁指向（只登记不处置）；Workers-12 凭据 `b95f549e…` 标为登记册未收的第四个 id（非账号2 `3f160f86…`）；面二 CLI hooks 子计数 17→14（memory-hook 7＋其他 7）；R1「94/34」改写为可复现显式 glob 规则（非 workflow 34 文件＝契约/探针/文档面，`.github/workflows/` 另 73/25）。本卷再改任一行须重新核对兄弟卷宗 `census-blocked-faces.md` 十处引用（其现行锚见 `library/census-gotchas.md` m1-census r3 条目）。
11. **UT-r2 收敛修复（fix-m1-ut-round2，VAL-CENSUS-002 r3）**：①**trigger-release.sh 三态统一**——表 B「release-announce 死推送腿」行（`:328`）原标休眠语义与 A 段 L5/ET-05 行（`:287`）在跑判定表间冲突，r3 按 HEAD 实测统一：活副本 `:376` 实有 `with_timeout 3600 droid exec`、L2 经 `poll-releases.sh:26` 每 300s 调用＝在跑，B 行改为「历史裁定名保留、状态以 A 段在跑为准」（CIF-19）；②**E9 路径＋判词双更正**——表 D E9 行（`:363`）原引 `evidence/redfix-supplement-2026-11-10/frozen-cloud/…`（`redfix-supplement-2026-11-10` 下无 `frozen-cloud/`，路径不存在）且判词「其路由表无 PostHog 出站转发承接件」与源码实态相反，改引 `evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js` 并更正为「该已删 Worker 实转发 posthog-error→`/hooks/posthog-error`（`:878-886` 路由决策／`:1814-1826` fetch 转发），是 H5 的上游转发器，E1 删除后 H5 上游断供」（CIF-20）；③**表 A 锚传导**——H2 行 `:171-174`→`:174`（与面六/差异节同源，CIF-18）、H5 行补 `:216-218` 实参行、L4 行补「与面三 `:137` 逐字一致」核对注（三行逐行回读通过）；④**E8-4 第六处调用点＋假断言更正**——面六行（`:295`）调用点清单补 `:1822-1824`（第六处 comment 写调用，CIF-22；**r4 更正：argv 起行实为四处** :1034/:1685/:2115/:2122，`:1822` 为跨行展开起点（裸 `"gh",` 起行、`"issue"` 在 `:1823`（r4/五轮 R-8 复核帧：`:1821` `[`／`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`——r4 正文 `:1824` 错位，五轮按帧更正为 `:1823`），rg 单行模式匹配不到）——r2/r3 写的「五处含 ：1822」不可复现，跨行展开 ：1428-1434/:1761-1767 同理为跨行段；rg 单行模式漏检跨行 argv，与 dependency 卷宗 E8-4 行同步分列），D 表 E8 行（`:366`——r6/五轮自锚更正：原写 :361，r4 表 B 删行后该行实测 :366，逐行回读）「逐件 rg 零命中」假断言改写为逐文件实测口径（factory-errors.sh 1／test-m5-rebinding.sh 6／README.md 13 命中均为字面非调用，Python 四件零命中＝rg exit 1）（CIF-21）。本卷本轮再改行后须重新核对 `census-blocked-faces.md` 引用（r3 重锚见该卷差异节 #8）。
12. **UT-r3 收敛修复（fix-m1-ut-round3，VAL-CENSUS-002 r4）**：①**表 B 删 release-announce 行（CIF-19 终局）**——r3 的「解释性改写」未消除三态冲突（per-item 处置计划迭代表 B 仍会把该行读成休眠独立件），r4 直接删行：表 B 现只余 B2-5 一件，节头加历史注记＋HTML 注释存档该行原文；trigger-release.sh 的三态唯一登记在**面六表 L5/ET-05 行（`:287`；r4/五轮指针更正：原写「表 A L5/ET-05 行」不确——表 A 无该独立行，脚本只在表 A L2 行证据单元格出现，实在面六表）**（在跑）；②**:295 仓外措辞更正（CIF-25）**——`evolution_adapters.py`「仓外工具模块」改述：仓内有字节级相同受跟踪正本（`cmp ~/.factory/webhook/scripts/evolution_adapters.py src/infra_core/engine/evolution_adapters.py` exit 0、双方 18,454 字节），非仓外孤儿件；`evolution_utils.py` 为真漂移件（活 2,145 行 vs 仓正本 2,368 行）；③**rg 帧真实形更正（CIF-22 r4 重导）**——`rg -n '"gh", "issue"'` 单行模式实扫 argv 起行**四处** :1034/:1685/:2115/:2122（r2/r3 写「五处含 :1822」不可复现：`:1822` 行面只有裸 `"gh",`，该处为跨行展开段 `:1822-1831` 起点）；④**E9 行数 2092→1992**（`wc -l` 实测，r3 误记）；⑤面六 `:295` 行、表 B 节头/注释（:325/:333）、表 D E9 行、差异节 #11④、锚索引 UT-r2 行同步改写。本卷 r4 修复后 **423 行**（前 417），`census-blocked-faces.md` 十处引用已按 423 行时点第四次逐行回读重锚（见该卷差异节 #10）。
13. **UT-r4 收敛修复（fix-m1-ut-round4，VAL-CENSUS-002/VAL-CROSS-002 面预防）**：①**E8-4「issue」锚 `:1824`→`:1823` 逐行复核更正**（`:295` 面六行、`:399` 差异 #11④、`:422` 锚索引 UT-r2 行）——r4 卷宗正文写「`"issue"` 在 `:1824`」，R-8 复核帧（`awk NR` 逐行回读）实测 `:1821` `[`／`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`，`"issue"` 实在 `:1823`，三处已更正并留帧注记；r4 lead 复核句「it is at :1823 (:1824 is "comment")」经逐行回读成立；该点位本卷自判为 issue-comment 写（非派发），能力判定不受影响；②**「表 A L5/ET-05 行」指向修正三处**（`:325` 表 B 节头、`:333` HTML 注释、`:400` 差异 #12①）——表 A 无 trigger-release.sh 独立行（脚本只出现在表 A L2 行证据单元格内），该行实在**面六表 `:287`**，三处指针改指面六表并留更正注记；③本卷五轮修复后行数与 stated-vs-actual 全帧记录见 fix 卷宗 §三。
14. **UT-r5 收敛修复（fix-m1-ut-round5，r6 六轮，VAL-CENSUS-002 minor 自锚批）**：四处自引用锚逐行回读更正（r4 表 B 删行致 −5 漂移，r5 synthesis 点名）——`:99`（CLI hooks 判定）「D 表 CLI hooks 行 :362」→**:367**、`:249`（E4 行）「对齐 D 表 :360」→**:365**、`:317`（H2 行）「差异节 :387」→**:392**、`:399`（差异 #11④）「D 表 E8 行 :361」→**:366**；每处带回读帧注记留痕。
15. **收尾锚定批（fix-m1-closeout-anchors，r7，r6 suggestion 清单消费）**：①**`:365` 内联旁注指向更正**——D 表 E4 行（`:365`）证据格内「对齐本表 E8 行上方 :360」旁注实指 **:365**（即 E4 行本身，与 `:249` 自锚同一目标；原 :360 是 r4 删行前的旧位残留，r6 铅引点名）；`:249` 同点句补「r7 同点复核仍为 :365」注记；②**被兄弟卷宗引用的六处尾部锚**（本卷 `:411/:413/:415/:417/:423/:424`）经 sibling（census-blocked-faces §六锚表与差异 #12）按本卷 **426 行终态**重锚后与本卷实位一致，两卷宗矛盾消除（r6 铁律「re-anchor last, replay after final edit」执行帧见 sibling 卷宗差异 #13 与 r7 卷宗 §三）；③本批行内编辑＋差异 #15 新增行后本卷 **426 行**（前 425：:365/:249 两处为行内加长不增行，#15 新增 1 行，尾区自 :402 后 +1 漂移——六尾锚实测位＝面五自评 :411、已知件覆盖 :413、锚索引节头 :415、行表首行 :417、UT-r1 :423、UT-r2 :424，逐行回读帧见 r7 卷宗 §三）——若后续轮次再改本卷行数，sibling 六锚须按 r6 铁律最后重锚＋终稿回放。

## 完整性自评

- 面一：`find`＝`git ls-files`＝`ls`＝26，逐件 `on:` 键由 yaml.safe_load 解析＋`rg -n '^on:'` 行号锚双证，无漏。
- 面二：宿主 JSON 数组长度 6、CLI 9 事件键 14 条，双份列举对平。
- 面三：`launchctl list` 过滤内 14 条＝LaunchAgents 中 `com.(factory|busiji).*` 14 plist（用户域 27 plist，过滤外 13 件中 11 第三方＋2 自建 com.memory.* 待核件，已逐件列名），逐件 plist 过滤读＋目标脚本码证；4 条 busiji 新件＋2 条 com.memory.* 过滤外新件逐件登记。
- 面四：crontab 0 字节空帧＋LaunchDaemons 5 条 Label 全列，旁路无遗漏。
- 面五：账号3 三端点（scripts/zones/routes/domains）＋两负例端点，账号2/1 受阻帧如实；**取钥值零回显（本卷可见命令输出无 token），但 mission transcript recorder 逐字记录工具结果，曾把 `read_secret` 返回值落盘至 `worker-transcripts.jsonl` record 2（orchestrator 已于 2026-12-06 清洗为 `[REDACTED-CF-TOKEN]`，残余 token 形态扫描（该占位除外）零命中）——「零落盘」对 MCP 取钥路径不成立，如实登记，不宣称已达。
- 面六：App 无读端点（以 00:56 验证为据）＋org hook 404 实测帧＋R1 声明锚＋H2-H6/E8 逐件码证。
- 已知件覆盖核对：B2-5/B3 ✓、L1-L10 ✓、E15/E16 ✓、R1 ✓、H2-H6 ✓、E8 八件 ✓、E4 中继 ✓、新增 4 com.busiji* ✓、#965 探针件 ✓（作为非触发面仓内件入账）。

## 证据锚索引

- 面一：`.github/workflows/*.yml` 各 `on:` 行（26 件表内锚）；枚举对账帧见面一首段。
- 面二：`~/.factory/webhook/hooks.json`（6 条 id/execute-command 帧）、`~/.factory/hooks.json`（9 键 14 条帧）。
- 面三：`~/Library/LaunchAgents/com.{factory,busiji}.*.plist`（14 件，plistlib 白名单字段输出帧）；目标脚本行号见逐件表；`launchctl list` 帧见面三首段。
- 面四：`crontab -l`（0 字节）、`/Library/LaunchDaemons/*.plist` Label 全列帧。
- 面五：CF API v4 GET 帧（账号3 scripts/zones/routes/domains＋账号1 429＋账号2 401/403）；取钥走 1password-connect MCP `sever` vault `cloudflare-` 条目。
- 面六：`gh api /orgs/hdot123-org/hooks` 404 帧；`.github/workflows/evolution-scan.yml:101`；册面 `docs/governance/external-parts-registry.md:25,:32,:33,:40-43,:57,:60-61`。
- UT-r1 新增锚（CIF-10~17）：`evidence/redfix-supplement-2026-11-10/frozen-scf/settings-receiver.json`（`Handler`/`Triggers`/`Environment.Variables` 键名，secret 值星号屏蔽）＋`triggers-receiver.json`（`TotalCount`/`Type`/`BoundResources`）＋`frozen-cos/`（E11/E12 配置锚）；`evidence/redfix-tencent-retirement-2026-11-11/retirement-receipt.md` §1 步 6-7/8-10＋`frozen-scf/`（E13/E14 死证）；`~/memory/memory_core/evolution/sediment.py:776`（`push=True` 默认）／`:841`（`git remote` 无远端则不推）／`:845`（`_git_run(["push"], global_kb_root)`）（UT-r1 本轮只读 `sed -n` 实测可读、非 stated limit）。
- UT-r2 新增/更正锚（CIF-18~22）：`evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js:878-886,:1814-1826`（E9 判词更正——该已删 Worker 实转发 posthog-error→`/hooks/posthog-error`，H5 的上游转发器；原 `redfix-supplement-2026-11-10/frozen-cloud/` 路径不存在；**该文件 1992 行（r4 更正，r3 误记 2092）**）；`~/.factory/webhook/scripts/evolution_utils.py:1822-1824`（E8-4 第五处 `gh issue comment` 调用——跨行展开起点 `:1822` 裸 `"gh",`，rg 单行实扫 argv 起行四处 :1034/:1685/:2115/:2122，r4 口径更正；**五轮 R-8 复核帧：`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`——r4 正文「`"issue"` 在 `:1824`」为错位锚，正确锚＝`:1823`，与 :295/:399 同批更正**）；`~/.factory/webhook/scripts/trigger-release.sh:376`（三态统一判据——活副本 `with_timeout 3600 droid exec` 起行）＋`poll-releases.sh:26`（L2 每 300s 调用链锚）；表 A 三行锚传导核对帧（H2 `:174`／H5 `:215-218`／L4 `:239,:247`，2026-12-06 r3 逐行回读通过）。

**收工自验**：`bash ~/.factory/missions/f6e1c1c3-e086-4656-a0c7-ccbcc59852ed/scripts/read-only-gate.sh`（退出码帧见 handoff commandsRun）。**r7 收尾锚定批后本卷 426 行**（前 425：#15 新增一行；:365/:249 旁注为行内加长不增行）；被引用卷宗（`census-blocked-faces.md` §六锚表＋差异 #12）的六处尾部锚已按本行数终态重锚（面五自评 `:411`、已知件覆盖 `:413`、锚索引节头 `:415`、行表首行 `:417`、UT-r1 `:423`、UT-r2 `:424`——重锚在全部插入完成后最后执行，终稿逐行回读帧见 r7 卷宗 §三，r6 铁律「re-anchor last, replay after final edit」兑现）。
