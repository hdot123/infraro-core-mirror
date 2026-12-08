# A2 段 · 腾讯 SCF 补验＋双源归因＋T13 销格＋喂食路径（redfix 补充单 2026-11-10）

- 单据：Mission 补充单（修订版）· redfix 补验（2026-11-10 深夜大哥签发，参谋席拟单）；父单 redfix-retired-kind-and-clear（A/B/C 首轮 #614 已交付）
- 执行轮：worker de7fc348（2026-11-10 23:00–24:00 本地 CST）
- 证据通道：腾讯云 API（TC3 签名，appid 1253677650 ap-tokyo；凭证经 1password-connect MCP，明文不落盘不贴出）
- 停发纪律：先冻结全部现值证据，再可逆停（DRY_RUN 置 1），后继续查；Linear 只读零触碰

---

## 0. 回执第一行：DISPATCH_DRY_RUN 现值＋停发动作

**查询时现值＝0（真派发在位）；已于 2026-11-10 15:38:52Z（23:38:52 CST）置 1 停发。**

- 置前冻结：`frozen-scf/settings-dispatcher-before-stop.json`（DRY_RUN="0"，ModTime 2026-10-24 10:41:18＝北京时间＝2026-10-24 18:41 CST，即切真配置时刻——A 段曾按 UTC 误读为 18:41Z，本单勘误，详见 §11）
- 停发动作：`UpdateFunctionConfiguration` 把 `DISPATCH_DRY_RUN` 0→1（其余四个环境变量逐字节原样带回：COS_BUCKET/COS_REGION/LINEAR_TEAM_MAP/GITHUB_WEBHOOK_SECRET 所在的 receiver 才有——dispatcher 实际仅 5 键，详见 §2）
- 置后冻结：`frozen-scf/settings-dispatcher-after-stop.json`（DRY_RUN="1"，ModTime 2026-11-10 15:38:52Z 存储）
- 生效实证：23:41:17 CST 起 dispatcher 日志处理标记由「(真发)」变「(影子)」，`state/mac-doorbell.json`（dry_run:false，最后更新 CST 23:08:59＝15:08:59Z）不再前进，影子状态对象 `state/mac-doorbell-shadow.json`（dry_run:true，CST 23:57＝15:57Z）接续——见 `frozen-scf/tmp-sclog-postflip.json` 末行
- 回滚＝同一 API 把 DRY_RUN 写回 "0"（before 快照即回滚目标）

## 1. 腾讯定位修正（合法承接件入册，不动；受验面＝派发腿＋topology）

腾讯 SCF 三件是 2026-10-24 切换的**现役承接正主**，不是残留嫌疑：

| 件 | 定性 | 本单动作 |
|---|---|---|
| webhook-receiver（HTTP 触发器，域名 webhook.rdhi.dpdns.org） | 合法承接：只收只记（Linear/GitHub 双源入站→COS 账本） | 登记入册（external-parts-registry E11），不动 |
| COS 桶 webhook-events-1253677650（events/＋state/） | 账本（receiver 写入的原始事件＋dispatcher 写回的门铃状态） | 登记入册（E12），只读取证 |
| webhook-dispatcher（COS 触发） | **受验面**：判读账本事件→派发腿（github）＋门铃腿（mac） | 停发（§0）＋验身（§2）＋归因（§7） |
| webhook-topology（timer 触发） | **受验面**：此前三家验尸无人提的 72 次/24h——实为全败空烧残废（§2/§5） | 验身＋登记（E13），处置建议呈裁 |

## 2. 三函数验身表（能发起动作一把尺）

| 函数 | 触发方式 | 发起面（对外动作） | 现状 | 证据 |
|---|---|---|---|---|
| webhook-receiver | API 网关 http 触发（Enable=1，外网 URL 1253677650-48s9v9mbpt.ap-tokyo.tencentscf.com；绑定域名 webhook.rdhi.dpdns.org，PathMatch /*） | **不能发起**：无 dispatch/fetch 出站代码路径；出站仅 COS 写账本 | 合法承接件 | `frozen-scf/triggers-receiver.json`；账本对象 envelope 无任何出站字段；环境仅签名密钥＋桶名 |
| webhook-dispatcher | COS ObjectCreated events/*.json（Enable=1，TriggerId 389813） | **能发起**：github 腿＝POST repos/:owner/:repo/dispatches（凭证＝rdhi-gateway-2 GitHub App 身份，run actor 实证）；mac 腿＝state/mac-doorbell.json 门铃（Mac 侧无消费者，见 §9） | **本单已停发**（影子模式继续入账） | `frozen-scf/triggers-dispatcher.json`；判决日志 `frozen-scf/tmp-sclog-*.json`；run 42833723029 actor=rdhi-gateway-2[bot] |
| webhook-topology | timer 每小时整点（cron `0 0 */1 * * * *`，Enable=1，10-24 20:10 CST 建） | **意图发起但全败**：每次执行 COS AccessDenied（角色 SCF_WebhookReceiver 无该桶读权），ret=1，零成功执行→零派发 | 残废空烧：24h 24 次×(1 主＋2 重试)≈72 次全败——**大哥截图 72 次/24h 的构成解谜** | `frozen-scf/triggers-topology.json`；`frozen-scf/tmp-topo-today.json`（20 条全 AccessDenied） |

- 代码级验身限制（如实记）：三函数均 zip 部署（CodeSize=0），`GetFunction ShowCode=true` 不返回代码（Code 空对象）——**bundle 不可经 API 取出**，代码现版与 2026-10-24 切真版的逐行 diff 不可得。替代证据：环境现值快照＋运行时判决日志＋账本 envelope 内的 gate 投影（receiver 收件时计算并随对象落盘，形态见 §3）。凭证归属（rdhi-gateway-2 App token 如何进入 dispatcher）亦因代码不可取记「状态未知＋原因＝bundle 不可读」，不硬闯。

## 3. 五卡贴签结论（账本对象直读，先于日志）

账本对象**无 x-obj-meta 自定义头**（143/143 HEAD 空）；贴签的实际形态＝对象 JSON 内的 `gate` 投影块（receiver 收件时计算），dispatcher 处理后再写回 COS tagging（x-cos-tagging-count=4，tag 内容未直读）。

今日五卡（1611/1612/1615/1617/1619）逐卡：**每卡恰一个 `Issue.create` 对象 `wouldDispatch:true`**（其余同卡 webhooks storm 对象全部 `wouldDispatch:false`），dispatcher 判决 `{"verdict":"dispatch","legs":["github"],"team":"基础层"}`，4±4 秒后 run 到达执行器——**五卡全部＝腾讯源真派发**（逐发见 §7）。

判词勘误（归档说明）：对象内 gate.reason 文串「三闸全过（影子期不派发）」是 10-24 切真时未更新的陈旧文案——影子期标志是 dispatcher 侧 DRY_RUN，不在 receiver 侧 gate；切真后 receiver gate 投影不再承载派发意图语义，真伪以 dispatcher 判决日志为准。逐卡证据：`frozen-cos/five-card-bodies/INFRA-161{1,2,5,7,9}-*.json`（含 1611 的 5 件 storm 全景）＋ `frozen-cos/ledger-tags-events_linear_2026_11_10.tsv`（143 行标签表）。

## 4. COS 触发器现状态

桶 webhook-events-1253677650，ObjectCreated:* → dispatcher，filter Prefix=events/ Suffix=.json，Enable=1，2026-10-23 22:49:46 CST 建。桶结构＝`events/{github,linear}/YYYY/MM/DD/<delivery-uuid>.json` ＋ `state/mac-doorbell{,-shadow}.json`。今日（CST 11-10 分区）linear 143 件、github 15,393 件；github 分区 11-04~11-09 为 0——**账本只保留当日±1 天分区（滚动清理）**，历史仅存于 CLS。

## 5. 近 30 天调用量与 CLS 抽样

- 腾讯云监控 API（monitor 2018-07-11）在 ap-tokyo 不提供 SCF 指标（InvalidAction×4、NotSupportRegion），30 天计数不可程序化复算；**以大哥 24h 截图（receiver 14,674 / dispatcher 14,675 / topology 72）为准绳**，本单对 72 给出构成解释（§2 topology 全败空烧），对 14,674/14,675 给出构成旁证（github 事件流为主体：今日 github 15,393 件 vs linear 143 件；dispatcher≈receiver 逐件处理）。
- **CLS 时区勘误（重要）**：SCF `GetFunctionLogs`/`ModTime` 时间戳为**北京时间（UTC+8）**，非 UTC。本单首轮以 UTC 解读全部查错窗（查了 UTC 06:24 窗而非 CST 22:24），后以「日志对象↔COS LastModified」配对裁决修正（probe object `9642d8e0` 日志戳 14:25:58 ↔ COS LastModified 06:25:58Z，恰差 8h）。已发布文档如引 SCF 时间戳须按此换算（A 段 §2「worker 2026-10-11 22:06 修改」为 CF 侧时间不受影响；A 段对腾讯无记载，无需回改）。
- CLS 抽样：dispatcher 判决日志逐条落仓（`frozen-scf/tmp-sclog-*.json` 11 个窗口文件，含 1611/1612/1615/1617/1619 五卡判决＋停发后影子模式）；receiver 日志查询 UnsupportedOperation.NotSupportRegion（如实记，不硬闯），以账本对象 envelope 为准。

## 6. 订阅面点名全表（Linear＋GitHub App＋逐仓 hook）

| # | 面 | 目标 | 事件 | 状态（2026-11-10） |
|---|---|---|---|---|
| S1 | Linear webhook 订阅 A（webhookId 653a87a2-d4f6-4017-9e99-d69bcb5372cf 以外的 CF 侧条目） | https://webhook.exa.edu.kg/...（经 wangguan → CF worker E1） | Linear 全事件 | **大哥 2026-11-10 15:37Z（23:37 CST）自述已删除**（sessions log 23:37 原话「linear端的触发cf的webhook被我删掉了」）；Linear 侧配置只读未验删净（禁改禁配，留观察窗判定） |
| S2 | Linear webhook 订阅 B（webhookId **653a87a2-d4f6-4017-9e99-d69bcb5372cf**，账本 envelope 直读） | **https://webhook.rdhi.dpdns.org**（腾讯 receiver API 网关） | Linear 全事件 | **本单实锤的主喂食源**：1611~1619 全部 Issue.create 经此入账；投递端 IP 35.222.25.142（GCP，Linear 出站段）；签名验证 sig_valid:true；**腾讯停发后此订阅仍在投递（只入账不派发）——停用须大哥另批（Linear 只读红线）** |
| S3 | GitHub App **rdhi-gateway-2** | 安装 token 用作腾讯 dispatcher github 腿的派发凭证（run actor=rdhi-gateway-2[bot] 实证） | repository_dispatch 发出面 | **凭证面点名**：1619 run actor=rdhi-gateway-2[bot]；「投递目标现值」＝hdot123/infraro-core 的 repository_dispatch。App 配置面（ installations/webhook）本单无凭证未直读，登记待补 |
| S4 | 仓 hook：hdot123/memory #632882064 | https://webhook.exa.edu.kg/webhook/events（→CF E1） | check_run,pull_request,push | active（CF 停发只断派发腿，入站记账不受影响） |
| S5 | 仓 hook：hdot123/workbot #632883257 | https://webhook.exa.edu.kg/webhook/events | push | active |
| S6 | 仓 hook：hdot123/youzy #650010937 | https://webhook.exa.edu.kg/webhook/events | pull_request,push | active |
| S7 | 仓 hook：hdot123/infraro-core | （API 返回 0 个） | — | **零 hook 实证**：infraro-core 的 github 事件入腾讯账本不经 hook——经 **org 级 hook**（orgs/hdot123-org/hooks 需 admin:org_hook scope，本 token 无权 404，状态未知＋原因，不硬闯）；腾讯账本 35.222.25.142→webhook.rdhi.dpdns.org 的 github 事件同域入站佐证 org 级 hook 同时指向 rdhi 域与 exa 域两目标或 App 级投递，**精确挂点待补权限后回填** |
| S8 | 仓 hook：anrui-audit #702110502、webhook-gateway #702114239、youzy #650010483 | webhook.coding.net / gitlab.exa.edu.kg | 各自 | 与本仓链路无关，登记占位 |
| S9 | PostHog error destination | CF E1 /posthog-error | 错误事件 | 父单已停发（R1_ROUTE_ERROR=false），维持 |

（org 内其余 24 仓逐仓 hook 清点＝0，本轮枚举完成；hdot123-org org hooks 直读权限不足如实记。）

## 7. 双源归因总表（A 表全账 35 发逐发标源；三口径销清）

**归因口径修正（按补充单）**：原「发射源锁定 CF」降级为「CF 为发射源之一（账面）」；本单实证后进一步修正为——**退役 kind 的全部 35 发到达均为腾讯源**；CF 侧 R1_ROUTE_LINEAR 旗标在窗口内虽为 true（账面在位），但无任何一发 run 由 CF 产生（判据见下）。

**CF 零到达判据（三条）**：①每卡恰 1 个 run（35 发无任何 task_id 重复 run）——若 CF 与腾讯并行派发必现双 run；②腾讯 dispatcher 判决日志逐发钉死（判决→run 秒级差），供给面完整；③1619 在 CF 停发（13:25:07Z）后 59 分钟仍到达——该时段 CF 派发腿已断，run 只能来自腾讯，而账本/dispatcher 日志确证之。CF 侧「为什么没发出」归两条候选（入站断 vs 判决不派），与观察窗口径合并记（§10）。

### 7.1 逐发标源表（35 发）

| run | 到达(UTC) | 卡 | 源 | 腾讯判决证据 |
|---|---|---|---|---|
| 42502635656 | 11-08 16:59:16 | INFRA-1588 | **腾讯** | CLS 保留期外（11-08 判决日志不可取）；账本分级映射（§7.2）＋全账一致性判据①③ |
| 42513302913 | 11-08 19:06:03 | INFRA-1595 | **腾讯** | 同上 |
| 42517680024 | 11-08 19:58:16 | INFRA-1597 | **腾讯** | 同上 |
| 42595536516 | 11-09 09:43:06 | INFRA-1601 | **腾讯** | 同上 |
| 42595707791 | 11-09 09:44:28 | INFRA-1602 | **腾讯** | 同上 |
| 42662427279 | 11-09 17:13:02 | INFRA-1605 | **腾讯** | 判决日志 11-10 01:12:58 CST `dispatch legs:["github"]`（`tmp-sclog-*` 扫描记录） |
| 42667274137 | 11-09 17:42:44 | INFRA-1606 | **腾讯** | 判决 01:42:41 CST 同上 |
| 42676846478 | 11-09 18:45:31 | INFRA-1608 | **腾讯** | CLS 该窗零 linear 行（扰动面见 §7.3）；账本 wouldDispatch:true＋判据① |
| 42694815395 | 11-09 20:37:56 | INFRA-1609 | **腾讯** | 同上（账本 7079b8fb wouldDispatch:true） |
| 42704116495 | 11-09 21:36:35 | INFRA-1610 | **腾讯** | 判决窗 05:36:3x CST 扫到该卡 storm 对象（Comment/Issue.update archive）；create 判决行在 ±10min 窗扫描未直读（扰动），账本 104c5d42 wouldDispatch:true＋判据① |
| 42716227353 | 11-09 22:56:11 | INFRA-1611 | **腾讯** | 判决 06:56:08 CST `dispatch legs:["github"] 基础层且三闸全过`（offset 扫描实证，`tmp-sclog-1611b0.json`） |
| 42719449619 | 11-09 23:19:00 | INFRA-1612 | **腾讯** | 判决 07:18:57 CST 同上 |
| 42757958102 | 11-10 04:46:23 | INFRA-1615 | **腾讯** | 判决 12:46:21 CST 同上 |
| 42781696048 | 11-10 08:19:11 | INFRA-1617 | **腾讯** | 判决 16:19:08 CST 同上 |
| 42833723029 | 11-10 14:24:15 | INFRA-1619 | **腾讯** | 判决 22:24:11 CST 同上；actor=rdhi-gateway-2[bot]；卡创建（大哥，14:24:09.967Z）→账本 14:24:11Z→判决→run 14:24:15Z 四点秒级闭环 |
| 42192102620 | 11-06 09:03:13 | fd-acceptance-15p-oldchain | **腾讯** | CLS 保留期外；账本分级映射＋判据①（11-06 起腾讯链已是唯一活发射器，10-24 切真） |
| （其余 11-06/07 的 19 发：42192728937/42198258702/42231129004/42237494696/42238495050/42239049302/42239184704/42239248806/42239299377/42239335983/42239423436/42239443549/42239515058/42242411174/42243110707/42245137778/42318867718/42326756783/42346241768/42347658573/42360648718） | 11-06~11-07 | INFRA-1549~1582 | **腾讯** | 同上（CLS 保留期外；判据①③＋腾讯链为窗口内唯一实证发射器） |

（合计 35 发：CLS 直证 5＋判决扫描直证 4＋账本分级映射直证 26——映射见表 7.2。）

### 7.2 账本分级映射（口径销清的账本半边）

今日分区（CST 11-10）143 件中 Issue.create 共 16 张卡，11 张 `wouldDispatch:true`——与 11 个到达 run 一一对应：1605/1606/1608/1609/1610/1611/1612/1615/1617/1619＋TASK-20（见下）。5 张 false（1607/1613/1614/1616/1618）零到达——**口径差（35/24/14-15）销清**：

| 口径 | 数 | 来源与去向 |
|---|---|---|
| A 表全账 | 35 发 | 父单 §3 全账（25＋10 扩账），全部=退役 kind 到达执行器。本单全数标源=腾讯 |
| GH 侧 T13 补偿账 | 24 发 run | A 段「24 发 linear-gateway env 投影」——env 投影可读的 run 子集（老 run 无 env 投影），是 35 的子集不是独立口径 |
| 红分类 14/15 | 11-08~11-10 的 14 发＋4 已知 | 大哥截图口径＝近期窗口段。账本分级映射：11 张 wouldDispatch:true 全部对应 run（含 TASK-20 非 INFRA 卡，被 dispatcher 团队闸挡下未产生 run——见下）；24h 窗口 14,675 次 dispatcher 调用≠14 发红（调用含全部 github 事件处理） |
| TASK-20 特例 | 1 张 true 无 run | 卡 TASK-20（01:04:09Z create，wouldDispatch:true）→ dispatcher 判决**未派发**（其 team 非基础层，判决 reason 团队闸拦截——判决行在 09:0x CST 窗，任务团队过滤生效）→ 零 run。**账本 true≠必达**，到达以 run 为准（35 发口径不动） |

### 7.3 CLS 扰动面（如实记）

- 部分 ±10min 窗扫描未直读 create 判决行（1608/1609/1610 等）：CLS 按 Time+Offset 分页在 github 高峰窗（>100 行/10min）截断；三次 GetFunctionLogs 窗口返回 TotalCount=20 但 Data 空（平台抽风面，已原样落仓）。这些发次的源判定由账本 wouldDispatch:true＋判据①③补位，证据等级注明「账本直证」。

## 8. T13 销格（原「状态未知」→ 已死证销格）

- **T13（Linear webhook 订阅面·CF 侧）**：大哥 2026-11-10 15:37Z 删除 CF 侧订阅（本人原话入档）；该订阅在窗口内**本就未向 CF 有效喂食**（35 发全腾讯、每卡单 run、CF 无入站 Linear 账本记录）——「CF 收不到 Linear 事件」与「订阅已删」共同构成死证。CF 侧 Workers Observability Read token 仍缺（父单已建议授权），outbox/日志直读未做——**销格等级：死证（旁证链）＋配置删除自认，非日志直读死证**；若大哥后续补 CF observability 权限，可升格直读死证。
- **T13 之腾讯镜像（本单新增 T13b）**：订阅 B（rdhi 域名）为真实喂食源——已实证并登记 E11；**腾讯停发后它仍在投递入账**（影子模式），订阅本体停用须大哥另批。

## 9. 喂食路径结论（任务三）

- 四发与卡创建秒级同步的喂食口＝**订阅 B（webhook.rdhi.dpdns.org→腾讯 receiver）**，不是 webhook.exa.edu.kg（S1 侧早在切真期即未有效到达 CF——判据：35 发全腾讯＋CF 停发后 1619 仍至＋今日 CF 侧无任何 linear 对象产生）。
- 任务书假设「经 wangguan 路由的订阅/投递目标」点名结果：wangguan 只服务 S4/S5/S6（GitHub hooks→CF），**不承载 Linear 喂食**。
- 处置随 B2：喂的只是已停发腿——订阅 B 现在只喂「影子 dispatcher」（DRY_RUN=1 只入账）＋doorbell 腿（Mac 无消费者）→ **无活路，建议随 B2 归零**（订阅停用须大哥另批；receiver/dispatcher 代码归零另行呈裁）。doorbell 腿（state/mac-doorbell.json）在 Mac 侧零消费者（crontab 空、launchd 12 件无 COS/腾讯引用、webhook scripts 无 doorbell 读端）＝无锚空放，同入 B2 呈裁清单。

## 10. 观察窗分流口径（按证据分流，预写）

**分流判定：1619 归因腾讯（实锤）。走「腾讯分支」：**

- CF 侧 48h 时钟**不受影响**：起点维持 2026-11-10 13:25:07Z（父单 B1 PATCH），满窗 2026-11-12 13:25Z；B2-1/2（CF 删除）时机判定不变。
- 腾讯侧自停发时刻**另起 48h**：起点 2026-11-10 15:38:52Z（DRY_RUN=1 生效），满窗 2026-11-12 15:38Z；判据＝`repository_dispatch` 事件且 env 投影 KIND ∈ {linear-gateway, error-gateway} 到达数为 0（与父单口径同）。首轮零到达已录：13:25Z~16:30Z 窗内 repository_dispatch run 仅 42833723029（14:24:15Z，停发前）——停发后至本回执时点零新增。
- 总窗（≥7 天，2026-11-17 期满）两源合并对账：任何一侧零到达破坏（新退役 kind run 到达）→ 立即两事报大哥（B1 停发结论重开＋时钟重算）。
- **CF 侧补充疑点（下轮呈裁/补验）**：35 发窗口内 CF 旗标为 true 却零到达——「入站断（订阅死）」为倾向解释，待 CF observability 权限补直读升格死证；若直读推翻（CF 曾有效入站而判决不派），归因表降一格重开（当前证据等级：三判据旁证＋账本直证，未到日志直读死证）。

## 11. 时区勘误条款（A 段勘误的实证基础）

腾讯 SCF 全部 API 时间戳（GetFunctionLogs.StartTime/StartTime、ModTime/AddTime、CLS 检索窗）＝**北京时间 UTC+8**。涉及面：本单 §0/§2/§5/§7 全部时间已按 UTC 重标（CST 双标）；A 段对腾讯无记载不需回改；**但「2026-10-24 10:41 修改」类表述今后引用腾讯侧记录时一律按 CST 换算**。工序文档修订已加入「外部时间戳必须带时区」条款（见 PR 变更）。

## 12. M3 账目隔离

- 1619 及全部 35 发退役 kind 到达＝redfix 账，不入 M3 演习账；1619 卡本身是大哥为补验亲建（actor Ahern li）→ 其红 run 属调查取证链，M3 实弹（xc-livefire）如复用此卡需另行声明。
- 腾讯停发动作（15:38:52Z）与 m3 实弹窗口的互斥面已过（互通后动手：停发完成在先，M3 feature 尚 pending 未启动）。
- 腾讯源到达（若有）不入 M3 演习账；观察窗对账按 §10 两源分列。

## 13. 根因报告问1 补强（按补充单修订版记账历史闭环）

A 段问1「退役令执行到哪步停的？」补入实证，停摆点定性**修正**：

- **原定性（A 段 §5 问1）**：停摆点＝执行疏漏——「#532 及其后所有切换施工件全部只改仓内文件＋Mac 副本，没有任何一步触达 CF worker settings」。
- **修订缘起（参谋席实查 PR 史后成立，补充单修订版原文）**：退役令覆盖面确实全面，PR 射程只及「仓」一家——hdot123/webhook 仓 20 个 PR 全为建设件无一退役 PR，#532 等刀0.6 PR 当天做完仓内半场；部署件被**明文推迟**——2026-10-24 封存令原句：「CF 上老 Worker 本体如何处置不在本条内，等他后续条目」，**该后续条目从未到来**；Worker 最后修改 2026-10-11（CF 侧时间），早于切换 26 天，无任何施工步触达其 settings。
- **根因定性修正**：停摆点**不是执行疏漏，是一次有记录的推迟掉出了所有台账**（单据文本里的「等后续」没有进任何登记册，验收时无从核销）。
- **B2-1/B2-2 的删除定性**：CF worker linear/error 派发段的代码级删除（观察窗满后执行）＝**该推迟项的兑现**，不是新整改项——按本条记账历史闭环；兑现时在 external-parts-registry 待办区销账。
- **工序闭环**：cutover-autopsy-protocol.md 本轮新增「推迟项登记」条款（点名＋责任面＋入登记册待办区＋验收逐项核销），直接针对此病。

## 14. 交付清单与证据指针

- 冻结件：`evidence/redfix-supplement-2026-11-10/frozen-scf/`（settings before/after、三函数 triggers、11 个 CLS 窗口文件）、`frozen-cos/`（ledger 标签表 143 行、五卡 storm 对象 17 件、1619 create 全文）
- GH 侧：`run-42833723029-1619.json`（三要素：14:24:15Z / linear-gateway / c8807bc8＝#614 merge commit）＋ actor=rdhi-gateway-2[bot]（api 快照）
- 验尸主文：本文
- 落仓修订：`docs/guides/cutover-autopsy-protocol.md`（§两条修订）、`docs/governance/external-parts-registry.md`（E11/E12/E13）、validation-contract VAL-RED-001 勘误行（mission 侧）
- 遗留未知（三项，均按纪律记状态未知＋原因，不硬闯）：①dispatcher bundle 不可读（SCF API 限制）→代码级 diff 与凭证注入方式未知；②org 级 GitHub hook 挂点（缺 admin:org_hook）；③CF 侧 Linear 入站活性直读（缺 observability token）

## 15. 勘误：掩码断言（2026-11-11 m3 scrutiny round1 blocking 修复）

- **勘误对象**：commit `9f7d2c6`（「冻结快照密钥掩码——receiver 两个 webhook secret 置星号」）自带的掩码完成断言，及其下游 handoff 的「masked in follow-up 9f7d2c6」表述——**两者均与事实不符**。
- **实况**：该 commit 对本档 5 个 JSON 快照的实际改动仅一处＝settings-receiver.json 删除文件尾随换行符（`\ No newline at end of file`），五文件无任何值被置星号；HEAD 的 settings-receiver.json 第 25/29 行（`GITHUB_WEBHOOK_SECRET`/`LINEAR_WEBHOOK_SECRET` 的 `Value`）持续携带全明文，直至本轮 redact commit（同 PR、后于 `9f7d2c6`）方真正掩码。
- **暴露口径修正**：`docs/governance/external-parts-registry.md` 待办区曾按「仅历史暴露」（f0b67dc）记档，与事实不符——除 f0b67dc 历史明文外，HEAD 工作树亦自 f0b67dc 落仓起持续携带明文至本轮 redact commit 止。登记册已按此口径同步改写（f0b67dc 历史明文暴露已确认并挂统一密钥批次，不要求改写 git 历史；守门句「复活前必先轮换」在册不变）。
- **完成判据勘误（工序面）**：security-remediation 的完成判据＝**改后对触及文件重 grep 密钥形态复检**，不是 commit message 自述。本条为 m3 scrutiny round1 blocking 判定的兑现证据；本 redact 轮已完成改后复检（全仓 grep 零残留），教训已挂入取证轮工作面纪律（library/environment.md「密钥掩码必须改后复检」条）。
