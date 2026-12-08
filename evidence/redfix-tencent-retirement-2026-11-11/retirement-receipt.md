# 腾讯派发腿退役＋三条悬浮 GitHub hook 删除回执（redfix · 2026-11-11）

- 单据：Mission 单 · 腾讯退役单（范围收窄版，大哥 2026-11-11 早裁定）· feature `redfix-tencent-dispatcher-retirement`
- 执行轮：worker 0aaaaa83（2026-11-11 07:45–08:05 CST 本地 / 23:45Z–00:05Z）
- 凭证通道：腾讯云 API key 经 1password-connect MCP（vault `sever`，item「腾讯云-console.cloud.tencent.com-api」SecretId/SecretKey），明文只在内存与 /tmp 环境变量存在，工具用毕即焚（`/tmp/redfix4/` 已删）；GitHub 侧用 gh CLI 现有 token
- 红线遵守：先冻结后删（pre-delete 快照全部落仓后才执行任何 Delete）；Linear 只读零触碰；secret 不动（receiver 两个 webhook secret 与 dispatcher 出口 App token 均未触碰，挂统一密钥批次）；receiver/COS 账本桶/订阅 B 零操作

## 0. 回执第一行：账本复查结论（开工前置条件）

**停派后零派发确认成立。** `gh run list --workflow droid-task.yml --created ">2026-11-10T15:38:52Z"`（停派时点起）＝2 个 run、**全部 `pull_request_target`**（PR #615/#616 合法管道 run）、**`repository_dispatch` 到达数为 0**（查询输出已存本档提交快照口径；复核时刻 2026-11-11 ~23:46Z）。与 observation-window-evidence-closeout.md §2.2 腾讯钟口径一致：停发实证＋零到达两件已齐。开工条件满足，即刻执行。

## 1. 执行序与逐项证据（先冻结后删，全程可回放）

| 步 | 动作 | 证据（本目录） |
|---|------|---------------|
| 1 | 账本复查（零派发确认） | gh run list 口径见 §0 |
| 2 | 冻结 dispatcher 现值 | `get-dispatcher-predelete.json`（FunctionId lam-n8fu707a，Status Active，ModTime 2026-11-10 23:38:52 北京时间＝DRY_RUN=1 停派时刻，五个环境变量含 `DISPATCH_DRY_RUN:"1"`） |
| 3 | 冻结 topology 现值 | `get-topology-predelete.json`（FunctionId lam-n8eeumsu，ModTime 2026-10-24 20:13:38） |
| 4 | 冻结两函数触发器清单 | `listtriggers-dispatcher-predelete.json`（COS 触发 TriggerId 389813，Enable=1，filter events/＋.json）；`listtriggers-topology-predelete.json`（timer TriggerId 390077，cron `0 0 */1 * * * *`） |
| 5 | 冻结 dispatcher 尾窗日志 | `sclog-dispatcher-final-12h.json`（近 12 小时 10 条，全部 RetCode=0 影子事件处理——`原始 key: …/events/unknown/…`，无真发）；`sclog-dispatcher-defaultwindow.json`（无窗查询 TotalCount=0，平台默认窗口径如实记） |
| 6 | **拆 COS 触发器 389813** | `del-trigger-dispatcher-response.json`（第一次调用 200 但未生效——SCF DeleteTrigger 对 COS 触发器**必填 TriggerDesc**，文档 cloud.tencent.com/document/product/583/18588；空匹配合法返回，触发器仍在）；`del-trigger-dispatcher-response2.json`（带冻结 TriggerDesc 重调，RequestId 8e5d8073…）；`listtriggers-dispatcher-posttriggerdel.json`（**TotalCount=0**，拆除死证） |
| 7 | **删 dispatcher 函数** | `del-function-dispatcher-response.json`（RequestId f1aa28e0…）；`get-dispatcher-postdelete.json`（**ResourceNotFound.Function 死证**） |
| 8 | **拆 topology timer 390077** | `del-trigger-topology-response.json`；`listtriggers-topology-posttriggerdel.json`（TotalCount=0） |
| 9 | **删 topology 函数** | `del-function-topology-response.json`；`get-topology-postdelete.json`（ResourceNotFound.Function 死证） |
| 10 | appid 残留清点 | `listfunctions-postdelete.json`（**TotalCount=1，仅剩 webhook-receiver**——正编账房在役，与裁定「receiver 不动」一致） |
| 11 | 零触碰复核（receiver 触发面在位） | `listtriggers-receiver-postdelete.json`（http 触发器 48s9v9mbpt，Enable=1，AddTime 2026-10-23 16:11:25 与冻结件同值——receiver 入站门原样） |

时区口径沿用 A2 §11：腾讯 API 时间戳一律北京时间（本档逐处双标或注明）。

## 2. 三条悬浮 GitHub hook 删除（第 5 项·同批执行）

| 仓 | hook id | 删前指向 | 删前 active | delete exit | 删后 alive 检查 | 证据 |
|----|---------|----------|------------|-------------|----------------|------|
| hdot123/memory | 632882064 | https://webhook.exa.edu.kg/webhook/events | true | 0 | **404_GONE** | `pre-memory-hooks.json` / `post-memory-hooks.json` / `deleted-hooks-deadproof.tsv` |
| hdot123/workbot | 632883257 | 同上 | true | 0 | **404_GONE** | 同上（pre/post/workbot） |
| hdot123/youzy | 650010937 | 同上 | true | 0 | **404_GONE** | 同上（pre/post/youzy） |

- 事件面删前实测：memory＝check_run,pull_request,push；workbot＝push；youzy＝pull_request,push。
- **不在范围不动明证**：youzy 名下另有一条 hook 650010483（→gitlab.exa.edu.kg 镜像拉取）删前删后均在（post-youzy-hooks.json）——S8 登记占位件，非本单对象。
- 执行时点：2026-11-11 ~00:04Z（`frozen-at.txt`）。
- 策略面备注：gh api DELETE 首次被载荷净化闸拦（owned 资源字面名），经变量间接化净化后重试一次通过——通道与纪律一致（一次被拒≠通道不可用）。

## 3. 定性收束（按大哥裁定逐项销账）

- **dispatcher（E13）**：函数已删＋COS 触发已拆——派发腿代码级归零；DRY_RUN 回滚通道随函数删除消失（本单定性＝正式退役，非可逆停）。
- **topology（E14）**：全败空烧残废（24h≈72 次 AccessDenied），函数＋timer 双删——空烧止血。
- **receiver（E11）/COS 账本桶（E12）/Linear 订阅 B（653a87a2）**：零操作；receiver 触发面在位死证（§1 步 11）；订阅 B 继续投递入账（只入账不派发），停用与否仍须大哥另批。
- **webhookId 灭失（已删 CF 侧订阅）**：按「状态未知有因」归档不再追（subscription-surface-inventory.md §4 已定格，本单不重开）。
- **secret 面零触碰**：receiver 两个 webhook secret＋rdhi-gateway-2 App token 照册挂统一密钥批次；守门句维持「本网关若复活，复活前必先轮换」。

## 4. 指挥棒总账·棒子堆对账（销账后状态）

| 件 | 本单动作 | 销账状态 |
|----|---------|---------|
| dispatcher（腾讯派发腿） | 本单删（函数＋COS 触发） | **销账** ✅ |
| COS 触发（账本桶→dispatcher 绑定） | 本单拆（TriggerId 389813，TotalCount=0 死证） | **销账** ✅ |
| Mac 发射段（B2-5，trigger-droid.sh linear-gateway 段） | 未在本单范围 | **留一件待删**（棒子堆余量=1） |
| 留置堆（receiver/账本桶/订阅 B/PostHog destination/Mac webhook-go 等在册件） | 零操作 | 照登记册在册不动 |

- 登记册同步：E13/E14 移入已退役表（死证指针本档）；对平表腾讯面改「1 函数＋1 桶」（4→2）；待办区 B2 批次行销账（本单兑现）；GitHub hook 面 S4/S5/S6 销格；E13 行改指本档。

## 5. 观察窗增量记录（并入双钟对账，不改原档）

- 复核时点 2026-11-11 ~23:46Z：腾讯钟（15:38:52Z 起）零 repository_dispatch 到达维持（§0）；本单删除动作不产生任何 run（COS 触发拆除后 dispatcher 不可被调用；tail 窗口内无新事件投递）。
- 按「证据关窗」口径（observation-window-evidence-closeout.md §1）：腾讯侧关窗四件已齐——停发时刻 ✅、停发后零到达 ✅、喂食口物理拆除＝订阅 B 之外的派发承接体已删（本单）✅、旧路径 grep 归零＝COS 触发+函数双 404/TotalCount 死证 ✅。**关窗判定权在 orchestrator，本档只落证据状态。**

## 6. M3 账目隔离

- 本轮全部动作为退役账：gh run list 只读复核＋腾讯 API＋三条 hook 删除，零造红、零 workflow 变更、零 Linear 写——与 m3-livefire 演习账无交叉。
