# 订阅面点名全表（T13 销清 · 任务 2 · 2026-11-11 收口轮）

- 单据：Mission 任务整理 2026-11-11 · 任务 2（T13 销清）
- 执行轮：worker 6752c953（2026-11-11 01:21 起）
- 红线遵守：Linear 只读（webhook 面 GET 查询，零写操作）；secret 只读取不落盘不贴出；零配置变更
- 定案口径（两处不许并存）：**喂食源唯一＝Linear 订阅 B（webhookId 653a87a2）→ https://webhook.rdhi.dpdns.org → 腾讯 receiver（E11）→ COS 账本（E12）→ dispatcher（E13，2026-11-10 15:38:52Z 起 DRY_RUN=1 影子入账）**

## 0. 结论先行（三面一张表前的钉死判定）

1. **被删订阅身份勘误钉死**：大哥 2026-11-10 23:35（CST）删除的是**指向 CF（webhook.exa.edu.kg 链）的那条 Linear 订阅**，不是 653a87a2。本任务书草稿里「删除的订阅＝webhookId 653a87a2」是**误记**——本轮以 Linear 订阅面 live 反推＋冻结账本三要素直读双重实证：653a87a2 是**仍在役**的腾讯喂食源（订阅 B）。A2 补验（A2-supplement-autopsy.md §6 S1/S2）与本轮 live 点名一致，单据草稿以实证为准勘误。
2. **被删订阅三要素（可实证面）**：
   - webhookId：**本侧不可再得**——Linear GraphQL `webhooks{nodes}` 是「现役全表」，被删条目不在其列；Linear API 无「已删除 webhook」审计查询面。三要素中「删除时刻＋目标域名」双要素实证在案，webhookId 记「已随删除灭失、状态未知（原因＝平台无删除审计面）」，不硬闯。
   - 目标域名：**webhook.exa.edu.kg**（经 wangguan worker → CF webhook worker E1 的老链）——判据：①A2 §6 S1 定位（「653a87a2 以外的 CF 侧条目」）；②feed 反推：现存唯一订阅即 653a87a2→rdhi 域名，删掉的必然指向另一域＝exa 域（全网关链路里 Linear 源的 CF 目标域名只有 webhook.exa.edu.kg 一条路径，A2 §9 实证 wangguan 不承载 Linear 喂食）；③E1 worker 已于 11-10 晚被大哥从 CF 删除（见 §2.2），与「老链退场」状态自洽。
   - 删除时刻：**2026-11-10 23:37:01 CST（15:37:01Z）**——session log（memory/log/2026-11-10-sessions.md 23:37:01 帧原文：「linear端的触发cf的webhook被我删掉了」）；A2 §6 S1 记录的 15:37Z 自述即此帧。
3. **观察窗证据链锚点**：CF 钟起点 2026-11-10 13:25:07Z（E1 停发 PATCH），其后大哥 23:37 CST 删订阅（喂食口物理拆除），再后 E1 worker 本体删除——三层退场，按时间序闭环。

## 1. 三面点名总表

| # | 面 | 条目 | 指向 | 状态（2026-11-11 01:35Z live 点名） | 证据 |
|---|----|------|------|------|------|
| **甲 · Linear 订阅面** | | | | | |
| L1 | Linear webhook（org jtoom df7fcad8-a89a-427b-9c26-900263285fec）现役全表 | **唯一一条**：webhookId `653a87a2-d4f6-4017-9e99-d69bcb5372cf` | `https://webhook.rdhi.dpdns.org`（腾讯 receiver API 网关） | **enabled=true，在役**（createdAt 2026-10-23T08:18:37.626Z，updatedAt 2026-10-23T08:49:56.393Z） | 本轮 Linear GraphQL `webhooks{nodes}` live 直读（只读查询，2026-11-11 01:35Z）；与 A2 §6 S2 账本 envelope 直读同 id 同域互证 |
| L2 | 已删订阅（原 CF 喂食口） | 条目已灭失（现役表零残留，连 disabled 都没有） | webhook.exa.edu.kg（老链） | **已删净**（大哥 23:37:01 CST 亲手删；删除时刻 session log 原话入档） | 现役表反向证明（只剩 653a87a2 一条）＋session log 23:37 帧＋A2 §6 S1；webhookId 已不可得（平台无删除审计面），如实记 |
| **乙 · CF 门 Linear 喂食口剩余面** | | | | | |
| C1 | CF webhook worker（E1） | worker 本体 `webhook`（账号1 97d8129421b7…） | 承接 webhook.exa.edu.kg 入站 | **已删除**（本轮 Workers scripts API live 枚举：账号1 现 7 个 worker，名单内无 webhook/wangguan；按名直查 404×2） | 本轮 CF API live 清点（账号1 workers/scripts + 按名 GET 404）；A2 §6 S4/S5/S6 三条 GitHub hooks 仍指向 webhook.exa.edu.kg（见 §2 下游残留注记） |
| C2 | CF wangguan worker（E2） | worker 本体 `wangguan`（账号1） | api/webhook.exa.edu.kg 路由 | **已删除**（同上枚举＋按名 404） | 同上 |
| C3 | Linear→CF 喂食链 | 被删订阅 L2 的下游 | — | **链断**：喂食口（订阅）＋承接体（worker）双灭，CF 侧 Linear 入站面**归零** | L2＋C1 两条证据链叠加 |
| C4 | GitHub 仓 hooks → CF（S4/S5/S6） | memory #632882064 / workbot #632883257 / youzy #650010937 | `https://webhook.exa.edu.kg/webhook/events` | **active（live 实测 2026-11-11）**——但目标 worker 已删：这三条 hook 现在投递到「无承接体」的域名，属**新悬浮残留**（入库待裁清单，见 §2.2） | 本轮 repos/{memory,workbot,youzy}/hooks live 直读（active=true，URL 同前） |
| **丙 · App（GitHub App rdhi-gateway/-2）投递目标面** | | | | | |
| A1 | GitHub App **rdhi-gateway-2**（bot 用户 rdhi-gateway-2[bot]，app 页 https://github.com/apps/rdhi-gateway-2） | 对本仓的投递 | `hdot123/infraro-core` 的 `repository_dispatch`（腾讯 dispatcher github 腿的出口凭据身份；run actor 实证） | **在役**（本轮 run 42833723029 actor 直读仍是 rdhi-gateway-2[bot]） | gh api run actor + users/rdhi-gateway-2[bot] live 直读；A2 §6 S3 凭据面点名延续 |
| A2' | App rdhi-gateway（一代） | bot 用户不存在（users/rdhi-gateway[bot] 404） | — | 无此 App 实体（仅 rdhi-gateway-2 在役） | gh api users 探测 404 |
| A3 | App rdhi-gateway-2 自身 webhook 配置（36→23 订阅裁剪面） | App 设置页 webhook 订阅事件数：**23 项**（36→23，13 项退订：CI 四件套/security_advisory/社交类/治理告警类；大哥 2026-11-11 00:56 验证） | App webhook 目标（GitHub App 设置面投递，非 Linear 链路） | **23 项为大哥已验证值，本轮不再重复验证**（App 设置面需 App admin 界面，API 侧无对应读取端点；登记以大哥验证口径为准） | 任务书大哥口径（00:56Z 验证）；两处口径不并存：**App→webhook.exa.edu.kg 的投递目标在本轮 CF 清点后已无承接体**（见 §2.2），若 App webhook 仍指 exa 域则与 C4 同属悬浮面，同入待裁 |

## 2. 口径对账（两处口径不许并存 —— 落字即销）

### 2.1 喂食源唯一口径（定案）

- **唯一在役 Linear 喂食源**＝订阅 B（653a87a2）→ webhook.rdhi.dpdns.org → 腾讯 receiver（E11，合法承接，只收只记）→ COS 账本（E12）→ dispatcher（E13，DRY_RUN=1 影子）。
- CF 链（webhook.exa.edu.kg）的 Linear 喂食面：订阅（L2）＋worker（C1/C2）双灭 → **归零，此后任何「CF 链仍在喂食」的表述都是错误口径**。
- 订阅 B 停用与否：维持 A2 §9 口径——须大哥另批（Linear 只读红线，本轮零触碰）；当前它只喂影子 dispatcher（不派发）＋COS 账本，无派发后果。

### 2.2 本轮新发现的状态变更（登记册同步项，转任务 3 落册）

1. **E1（CF webhook worker）已删除**（大哥操作，11-10 晚后）：登记册须从「派发腿已停发」改「worker 本体已删」；其死证升级＝Workers API 按名 404＋账号1 worker 清单不含。
2. **E2（CF wangguan worker）已删除**（同上）：登记册同改。
3. **新悬浮残留面**：S4/S5/S6 三条 GitHub 仓 hook 仍 active 指向 webhook.exa.edu.kg，而承接 worker 已删——投递将 5xx/落空。这三条在登记册原表里挂的是「CF 停发只断派发腿，入站记账不受影响」，该理由已失效（worker 没了，入站也无处记账）。处置建议随 B2 批次呈大哥（改指 rdhi 域名 or 退订 or 删 hook）。
4. **账号1 worker 总数**：9→7（登记册账号面行需同步）。

## 3. 取证命令与证据自洽性

- Linear 面：`POST api.linear.app/graphql {webhooks{nodes{id,url,enabled,createdAt,updatedAt}}}`（org 直读，本轮 01:35Z 实测输出见上表 L1 行）——只读，无任何 mutation。
- CF 面：`GET /accounts/{acc}/workers/scripts`（账号1/3/2/4/5/6 全枚举）＋`GET /accounts/{acc}/workers/scripts/{name}`（webhook/wangguan 按名 404）——只读，无 PUT/DELETE。
- GitHub 面：`GET repos/{memory,workbot,youzy}/hooks`＋`GET users/rdhi-gateway-2[bot]`＋run 42833723029 actor——只读。
- 交叉自洽：L1 live 直读（653a87a2→rdhi 域名）↔ A2 §6 S2 账本 envelope 直读（同 id 同域，sig_valid:true）↔ dispatcher 判决日志（35 发全腾讯）——三点闭环，喂食源唯一口径零矛盾。

## 4. 三要素表格（任务书要求的「三面一张表」最终形态——被删订阅三要素）

| 要素 | 值 | 证据等级 |
|------|----|---------|
| webhookId | 已随删除灭失，**状态未知**（原因：Linear GraphQL 无已删除 webhook 查询面，平台无删除审计）——不硬闯，如实记 | 状态未知（有因） |
| 目标域名 | webhook.exa.edu.kg（老链；全网关拓扑中 Linear→CF 唯一目标域，A2 §9 喂食路径结论支撑） | 死证（旁证链：现役表唯一性反推＋拓扑唯一性） |
| 删除时刻 | 2026-11-10 23:37:01 CST（15:37:01Z），大哥亲手（session log 原话帧） | 死证（当事人自述入档＋A2 同时刻记录） |

——T13 原判「死证（旁证链）＋配置删除自认」维持；若大哥后续补 Linear admin 审计或 CF observability 权限，可升格直读死证。
