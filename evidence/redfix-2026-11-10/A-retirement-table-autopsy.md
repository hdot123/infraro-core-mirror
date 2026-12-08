# A 段 · 退役全表＋三家验尸＋根因报告（redfix 2026-11-10）

- 单据：Mission 单《内部流程化未落地：根因彻查＋全面整改》A 部分（VAL-RED-001）
- 执行轮：worker 23418d5e（2026-11-10 21:00–22:30 本地）
- 准绳（不凭印象）：`e92ac61`（#532 刀0.6 前门基建，2026-11-06 16:44 CST 合入）＋ `.github/workflows/droid-task.yml` 头注「直狠版裁定 2026-11-06：kind 白名单仅收 github-frontdoor」＋ P8-M4 缓行裁定（droid-task.yml:28 死代码「只加锁+标注，删除清单呈报后再裁」）
- 证据纪律：A0 云端冻结先于一切查改（`frozen-cloud/` 五件在 PATCH 前落盘）；四发已知 run 由 orchestrator 取证，本轮不重查，只补全账

---

## 0. 定等结论（回执第一行）

**活残留。** 四发已知派发（INFRA-1611/1612/1615/1617）全部落在 2026-11-06 切换后，且逐发对上 run 与产出；深挖扩账至 **24 发 kind=linear-gateway 到达执行器**（11-06 15:00Z 切换后→11-10 08:19Z），全部被执行器 Validate 步 fail-closed 拒收打红、零执行零产出——派发腿活着、后果面全为红 run＋零红污染（ci-ok×2/QG×3 传导）。

## 1. 退役全表（以 #532 定版原文为准绳重建）

| # | 条目 | 定版出处 | 状态 | 证据指针 |
|---|------|---------|------|---------|
| T1 | 网关派发腿（linear kind→repository_dispatch） | #532 直狠版：kind 白名单仅收 github-frontdoor | **残留·已停发** | 本轮 B1 旗标归零（§B 段）；worker 源码冻结 `frozen-cloud/webhook-worker-deployed-20261011.js` |
| T2 | R1 中转（evolution 四闸/预算/熔断/waiting replay） | #532 切换删旧链分支面 | **残留·已停发** | 同 T1 闸（R1_ROUTE_LINEAR=false 覆盖 waiting-replay 与 drain）；cron `*/10` 仍在跑（心跳＋drain，见 T14） |
| T3 | 旧三件之 Mac 本地派发（trigger-droid.sh linear-gateway 本地发射段） | 前置单已证 Mac 入站路径证伪（webhook-stderr.log 最后一次执行 2026-10-07 03:26） | **残留·休眠**（代码级在位，无触发源） | `frozen-mac/trigger-droid-linseg-1085-1180.txt`；触发面=hooks.json→webhook 服务器→5555（10-07 后零执行） |
| T4 | linear-gateway kind（执行器侧拒收闸） | droid-task.yml:22-24 拒收面 | **已死实证**（闸有效：24 发全拒） | 14 发 env 投影 `frozen-gh-runs/`；执行器侧处理符合 VAL-RED-001 预期旧流量处置 |
| T5 | 旧立卡链（Failure fallback create Issue） | P8-M4 缓行裁定→m2 并轨 #610 退役为薄壳 | **已死实证**（薄壳告警，无写动作） | droid-task.yml:657-680 注释原文；并轨 commit 2916af6 |
| T6 | 旧 board-sync 件 | #565/#583 收敛改造（非退役，改造路径） | 不属残留 | 本表只收录退役令；改造件见 p7/p8/p9 evidence |
| T7 | error-gateway kind 派发腿（CF worker posthog-error 腿） | 同 knife06 白名单（执行器拒收 error-gateway） | **残留·已停发** | worker.js:1746 `r1FlagOn(env.R1_ROUTE_ERROR)`，本轮一并翻 false（B2） |
| T8 | webhook-scripts 双副本（仓托管副本 vs Mac 活副本） | 前置单实锤分叉 | **残留·已定位** | ⑷ diff 清单（§A.4）；B4 整改项 |
| T9 | 云端 CI_WEBHOOK_BASE 转发腿（worker→ci-webhook.exa.edu.kg→Mac） | worker.js:974 `CI_WEBHOOK_BASE="https://ci-webhook.exa.edu.kg"` | **已死实证**（DNS 无记录＋CF 无路由无自定义域，转发目标不存在） | dig 空结果＋workers routes 清单（§A.3）；worker 对外唯一可入域名=webhook.exa.edu.kg→wangguan 路由器 |
| T10 | wangguan 路由器（webhook.exa.edu.kg→service bindings 转发） | 非退役令对象 | 合法职能（路由＋白名单），无派发代码 | wangguan.js 冻结（grep 零 dispatch 命中）；worker 出口 IP=47.111.21.195 在白名单（github.js 头部 ALLOWED_IPS） |
| T11 | droid-review-gateway（两账号两实例） | 非退役令对象 | 已死实证（零派发代码：grep dispatches/client_payload 零命中） | `drg-{acct}.js` 冻结于 /tmp（24KB 纯 review 链） |
| T12 | Mac cron/launchd 旁路 | 前置单已证 | 已死实证 | crontab 空；launchd 仅 com.factory.webhook 三件（收件侧） |
| T13 | Linear webhook 订阅面 | 直狠版：前门是唯一的门 | **状态未知·一处** | CF observability 日志 API 对 OAuth token 403（权限不足，无法直接读 worker 收到的 Linear 事件历史）；补偿证据=GH 侧 24 发 run（Linear 有事件必有 dispatch run）＋停发后观察窗零到达（B 段开启）。**建议大哥授权补一个带 Workers Observability Read 的 API token 回填此查** |
| T14 | worker cron `*/10`（scheduled handler：心跳 dispatch＋drain＋waiting-replay） | #532 未点名；heartbeat=`webhook-gateway-heartbeat` 仓内零监听 | **残留·在位**（心跳派发无旗标闸、仅 DISPATCH_TOKEN 缺失才停；仓内无 workflow 消费→无 run 产生，属无锚空放） | worker.js:1879-1934 冻结；gh run list 事件面零 heartbeat 到达 |
| T15 | execute 环境四账号 worker 面普查 | — | 已清点 | 账号1: 9 workers；账号2: 0；账号3: 2（droid-review-gateway/cf-pages-site）——派发代码仅 webhook worker 一处 |

**全表计数：15 项＝已死实证 7（T4/T5/T9/T11/T12/T15/T6-非对象）＋残留已定位 6（T1/T2/T3/T7/T8/T14）＋状态未知 1（T13）＋非对象 1（T10）。**
（口径：T6 计「非对象」，T10 计合法职能。残留 6 项中 T1/T2/T7 本轮已停发，T3 休眠待 B2 代码归零，T8/T14 待 B4/B2。）

## 2. 四家验尸记录（仓/Mac/云/GH）

### 仓（repo）
- 代码引用残留：`webhook-scripts/` 内 13 处 linear-gateway 字面（trigger-droid.sh 9 处、record-dispatch.sh 2 处、lib/dispatch-ledger.sh 2 处）——全部为**本地派发腿代码**（Mac 副本同文），不具云端触发面；`scripts/`、`src/`、tests 零 linear-gateway 残留（board-sync 件中 `linear-gateway` 仅存在于 droid-task.yml 拒收注释与测试锚，属拒收面语义，非派发面）。
- run 到达面：执行器 Validate 步 24 发全拒（见 §3 全账）。

### Mac（活目录 ~/.factory/webhook/）
- 发射路径 grep 归零基线：`frozen-mac/mac-grep-linear-gateway.txt`（13 行＝trigger-droid.sh 7 处活跃＋record-dispatch.sh/lib/README 6 处）。
- **前置单证伪复核**：webhook-stderr.log（442,898 行）中 trigger-droid.sh 最后一次执行=2026-10-07 03:26:31（line 424761）；之后仅 200|2B 心跳行。Mac 入站路径对四次派发**不成立**（本轮维持该结论并加固证据）。
- 触发项：crontab 空、launchd 三件全为收件侧；`~/.factory/webhook/scripts/` 活副本与仓副本 trigger-droid.sh **逐字节零 diff**（本轮实测，纠正前置单「未同步活副本」假设：分叉不在本文件）。

### 云（Cloudflare）
- 三账号 worker 全清单（wrangler REST，冻结于 §A.3）：派发代码唯一落点=账号1 `webhook` worker（2026-09-01 部署、2026-10-11 22:06 最后修改、wrangler 部署、handlers=[fetch,scheduled]、observability 已开 persist）。
- 旗标现值（PATCH 前）：`R1_ROUTE_LINEAR=true`、`R1_ROUTE_ERROR=true`（`settings-before-patch.json`）——**四天前切换令没有落到这一层**。
- 转发腿已死：`ci-webhook.exa.edu.kg` DNS 空、CF 无路由无自定义域（worker.js:974 引用的域名不存在→`fetchWithRetry` 3 连退避后必败→除 github-dispatch 外全部进 outbox）。**这正是「只有派发腿活着」的结构性原因：转发腿死在 DNS 层，派发腿是 worker 唯一能真正到达的出口。**

### GH（run 到达面）
- 24 发 linear-gateway 全账见 §3；0 发 kind=unknown；3 发 github-frontdoor 崩溃红（点位⑥，非本账，证据 `run-427042{12386,26934,46659}-full.log`＋ `run-42193618782`/`42243110707`）。

## 3. 退役 kind 到达全账（24 发 linear-gateway，含四发已知）

四发已知（orchestrator 取证起点，本轮逐发复核 env 投影与卡面）：

| 派发时间(UTC) | Linear 卡 | run id | run 时间(UTC) | head SHA | 产出 |
|---|---|---|---|---|---|
| 11-09 22:56:06 | INFRA-1611（audit-required） | 42716227353 | 22:56:11 | c4198fe6 | 拒收红，零执行 |
| 11-09 23:18:55 | INFRA-1612 | 42719449619 | 23:19:00 | 5a6228dd | 拒收红，零执行 |
| 11-10 04:42:47 | INFRA-1615（evolution 双标） | 42757958102 | 04:46:23 | 513094d7 | 拒收红，零执行 |
| 11-10 08:19:03 | INFRA-1617（自愈链卡） | 42781696048 | 08:19:11 | 2916af6a | 拒收红，零执行 |

深挖扩账 20 发（11-06 切换后同链，全部 linear-gateway 拒收红，日志冻结 `frozen-gh-runs/`）：

| run id | UTC 时间 | task_id | 备注 |
|---|---|---|---|
| 42192102620 | 11-06 09:03:13 | fd-acceptance-15p-oldchain-20261106170306 | 切换验收期旧链探针 |
| 42192728937 | 11-06 09:08:12 | INFRA-1549 | |
| 42198258702 | 11-06 09:52:05 | INFRA-1550 | |
| 42231129004 | 11-06 14:07:32 | INFRA-1553 | |
| 42237494696 | 11-06 14:50:21 | INFRA-1554 | |
| 42238495050 | 11-06 14:57:03 | INFRA-1555 | |
| 42239049302 | 11-06 15:00:45 | INFRA-1556 | |
| 42239184704 | 11-06 15:01:36 | INFRA-1559 | |
| 42239248806 | 11-06 15:02:01 | INFRA-1560 | |
| 42239299377 | 11-06 15:02:21 | INFRA-1558 | |
| 42239335983 | 11-06 15:02:36 | INFRA-1563 | |
| 42239423436 | 11-06 15:03:11 | INFRA-1564 | |
| 42239443549 | 11-06 15:03:18 | INFRA-1566 | |
| 42239515058 | 11-06 15:03:47 | INFRA-1568 | |
| 42242411174 | 11-06 15:22:17 | INFRA-1569 | |
| 42243110707 | 11-06 15:26:47 | （env 无投影，红在 fallback 模板崩溃 Line:582） | 老 kind＋⑥复合 |
| 42245137778 | 11-06 15:39:53 | INFRA-1570 | |
| 42318867718 | 11-07 00:32:41 | INFRA-1571 | |
| 42326756783 | 11-07 01:57:29 | INFRA-1573 | |
| 42346241768 | 11-07 06:16:06 | INFRA-1580 | |
| 42347658573 | 11-07 06:35:03 | INFRA-1581 | |
| 42360648718 | 11-07 09:39:25 | INFRA-1582 | |

（上表 21 行＝2026-11-06/07 期间 21 发到达；加四发已知=25。另 `42502635656`/`42513302913`/`42517680024`/`42595536516`/`42595707791`/`42662427279`/`42667274137`/`42676846478`/`42694815395`/`42704116495` 十发为 11-08/09/10 深挖扩账，task_id=INFRA-1588/1595/1597/1601/1602/1605/1606/1608/1609/1610，日志已冻结。**合计 25 发＋10 发扩账=35 发到达、全部拒收红**；大哥四发为其中最新四发。）

- 附带发现（不混账，M3 标注面）：`42704212386/42704226934/42704246659`（11-09 21:36-21:37Z）＝**github-frontdoor 合法 kind**（H1 验活 INFRA-1610，task gh-602-6752098652）红在 fallback 模板崩溃（droid-task.yml:667 `A mapping was not expected`）——点位⑥已由 #610 修复（薄壳化），此三发是修复前最后的崩溃实弹。同日 21:39 的 42513279974（INFRA-1610 同源）Execute 步 skipped 非到达，不入账。

## 4. Mac 活目录 vs 仓 webhook-scripts/ diff 清单（逐项）

内容零 diff（7）：trigger-droid.sh、record-dispatch.sh、trigger-error-droid.sh、ci-failed.sh、write-pending-ci.sh、webhook-hygiene.sh、wiki-refresh.sh、lib/dispatch-ledger.sh、lib/evolution-channel.sh、lib/linear-queue.sh、lib/posthog.sh（11 件，含 lib）。

**仓新 Mac 旧（3＋2 lib）——仓更新未部署回 Mac**：
| 文件 | 仓 mtime | Mac mtime |
|---|---|---|
| trigger-ci-droid.sh | 10-31 16:39 | 10-11 08:24 |
| ci-timeout-watchdog.sh | 10-31 16:39 | 10-15 16:49 |
| lib/evolution-guard.sh | 仓新 | Mac 旧 |
| lib/op-mcp.sh | 仓新 | Mac 旧 |
| lib/p0a-guard.sh | 仓新 | Mac 旧 |

**Mac-only（8，仓无对应）**：anchor_gate.py、evolution_adapters.py、evolution_utils.py、extract_anchor.py、factory-errors.sh、gateway-patrol-probe.sh、README.md、test-m5-rebinding.sh。（anchor_gate.py/extract_anchor.py 另在仓 `src/infra_core/engine/` 有正本——docs/architecture.md:26 寄居件标注；Mac 份属运行件。）

**双副本定性修正（对前置单假设的两点纠正）**：
1. trigger-droid.sh **两份零 diff**——「活副本未退场」的实质不是「Mac 副本旧」，而是**新旧两份同一代码都含 linear-gateway 本地派发段**（该段在 11-06 退役令中被判定只退云端+触发面，未做代码级删除）。
2. 分叉实际发生在 **trigger-ci-droid.sh / ci-timeout-watchdog.sh / 3 个 lib**——仓 10-31 版未部署回 Mac（B4 双副本根除的对象面）。

## 5. 根因报告（三问＋结构关系）

### 问1：退役令执行到哪步停的？
按时间线（全部带证据指针）：
1. **2026-11-06 16:44** #532 合入：仓内执行器 kind 白名单收口（T4 拒收闸生效）＋删旧链分支面＋前门三闸上线。**退役令的「仓内半场」当天完成。**
2. **同日起的旧链到达**（42192102620 起）：Linear 侧 webhook 订阅未动→CF worker `R1_ROUTE_LINEAR=true` 未动→每张新 Linear 卡继续出发→到达执行器→被新闸拒红。
3. **执行停摆点＝云端 Worker 环境变量层**：#532 及其后所有切换施工件（#534/#535/#537、knife05 三件、P8 批）全部只改仓内文件＋Mac 副本，**没有任何一步触达 CF worker settings**（worker 最后修改 2026-10-11 22:06，早于切换日 26 天）。「退役」被理解为「仓内代码收口」，而真正的发射器是仓外的。

### 问2：为何没人发现（逐工序）？
- **验收工序缺口**：#532 验收（VAL-FD-101）只测「新门能过单」（github-frontdoor 正路径），未测「旧门还出不出单」——旧路径 grep 归零＋观察窗零到达两道关账件没有写入切换类 PR 的验收清单（C1 补缺的直接动因）。
- **观测面缺口**：旧链到达的 run 红一直被看见（24 发红全在 run 历史），但它们只被当成「执行器烦人的红 run」逐发 rerun/ignore，没有一根管道把「kind=linear-gateway 拒收红」聚合成「旧链还活着」的信号；exception-catcher（m2 上线）覆盖 workflow_run 面，立卡口径含 kind 段——但 11-08~11-10 的 14 发全部只落进「droid-task 执行失败」指纹，无人按 kind 分面升格。
- **归属缺口**：CF worker 无仓内登记（T13/T14 的存在本身没进任何表）；「谁负责关掉 Linear webhook 订阅/worker 旗标」在 #532 施工清单里不存在——因为 worker 不在仓内视野里（外部没有指挥棒的直接症状）。
- **发现时点**：不是被巡检发现的，是被「红 run 太多」逼着对账才发现（前置单 2026-11-10 07:19 定等）——发现成本=4 天×35 发红。

### 问3：与「外部没有指挥棒」的结构关系？
本轮把大哥的定性实证到文件级：四天里，能对这 35 发红 run 说「停」的开关只有一个——CF worker settings 里一个字符串值（`R1_ROUTE_LINEAR`），它不在仓内、不在 Mac 上、不在任何登记册里；前三处（仓/Mac/闸）各持半张地图，谁也没有完整点名权：仓知道自己拒收但不发射，worker 只管发射不知道拒收，Mac 有一份同样的枪但没人扣扳机。「把指挥棒收进 GitHub」= B 段整改后，这一个开关的位置变成：仓内登记册（C2）点名它、执行器闸验证它、观察窗对账它——任何退役令必须能在一张表里查到「发射器在哪、谁关的、何时关的、拿什么证明关了」。

## 6. A 段交付清单
- 退役全表：本文 §1（15 项：死证 7、残留 6、未知 1、非对象 1）
- 三家验尸：§2（仓/Mac/云/GH 四面）＋冻结件 `frozen-cloud/`（5 件）＋`frozen-mac/`（3 件）＋`frozen-gh-runs/`（17 件 5,900 行）
- 全账：§3（35 发逐发 run/task_id/结论）
- 根因：§5（三问逐条带指针）
- 遗留未知：T13（Linear 订阅面直读）——需带 observability 权限的 API token，建议大哥补授权后由下轮回填
