# 外部件登记册（External Parts Registry）

> C2 机制补缺（redfix mission 2026-11-10 首版）。凡在仓外承担「收件/转发/派发/观测」职能的
> 自动化件逐件登记：职能 / 入口 / 订阅 / 负责人 / 状态。未登记的外部自动化一律按残留论处。
> 维护纪律：任何外部件新增/退役/状态变更随施工 PR 更新本册；册内件数与最近一次三家清点对平
> （对平表见册尾）。

## 账号面

- CF 账号 1 `1-主号`（97d8129421b7…）：**7 workers**（2026-11-11 live 清点；原 9 个——`webhook`/`wangguan` 已由大哥删除，转入已退役表）；zone exa.edu.kg 等
- CF 账号 2 `2-app`（3f160f86…）：0 workers
- CF 账号 3 `3-服务器管理`（0a14f655…）：3 workers（2026-12-06 更正：live 实测 `droid-review-gateway`／`cf-pages-site`／`droid-test-gateway` 三件；裁定 #3＝①补全入册）

## 登记条目（2026-11-10 清点版 · 2026-11-11 增补）

| # | 件 | 位置 | 职能 | 入口/订阅 | 负责人 | 状态（2026-11-11 增补） |
|---|----|------|------|----------|--------|-------------------|
| E1 | ~~`webhook` worker~~ | CF 账号1 | Linear webhook 接收→验签→派发腿＋转发腿（死）＋outbox/DO＋cron */10 | Linear webhook 订阅（CF 侧，已被大哥删除）；PostHog error destination | 大哥 | **worker 本体已删除**（2026-11-10 晚大哥操作；11-11 live 死证：账号1 workers 清单不含＋按名 404）→ 移入已退役表 |
| E2 | ~~`wangguan` worker~~ | CF 账号1 | 纯路由＋白名单转发（service bindings） | zone routes | 同上 | **worker 本体已删除**（同 E1 时点；11-11 live 死证同上）→ 移入已退役表 |
| E3 | `github` worker | CF 账号1 | gh proxy（PAT 注入私有仓拉取） | IP 白名单 47.111.21.195＋x-proxy-key | 同上 | 合法职能，保留 |
| E4 | `droid-review-gateway` ×2＋`droid-test-gateway` ×1（账号3） | CF 账号1＋账号3 | droid-review 检查链（两实例）＋测试网关（账号3） | 内部（账号3 实例绑自定义域 gh.lumivane.dpdns.org，2026-11-11 live 复核） | 同上 | 无派发代码（本轮 grep 死证），保留；**2026-11-11 改名核查：CF 两个实例 worker 名均仍为 `droid-review-gateway`（live 枚举），仓内 13 处引用（redact_secrets.sh/setup-byom action/droid-review-lead.yml/tests/CHANGELOG）与 worker 名一致——无改名残留，零同步改动**；**2026-12-06 补全入册（裁定 #3＝①）**：账号3 `workers/scripts` live 实测 3 件（`droid-review-gateway`／`cf-pages-site`／`droid-test-gateway`），原册面只记 2 件，缺 `droid-test-gateway` 本行补齐；依据 `library/census-gotchas.md:10`，零配置值/凭证入册 |
| E5 | 其余账号1 workers（theory-check/gaokao-viewer/diag-sectest-f4/xrelay-x/go-to-cj） | CF 账号1 | 非 infra 链路业务件 | 各自域名 | 同上 | 本册登记占位（与本仓链路无关，逐件细目待补） |
| E6 | Mac webhook 服务器（webhook-go，:5555） | `~/.factory/webhook/`，launchd com.factory.webhook | 收件验签＋生命日记（日志）＋脚本路由（hooks.json） | POST /hooks/*（原经 wangguan 转发链——**该链已随 E2 删除断裂**） | 同上 | **合法职能保留**；linear-to-droid 路由条目指向 trigger-droid.sh（休眠：10-07 后零执行；下线与否待裁 B2-5）；上游转发链断供状态记入待办区 |
| E7 | Mac trigger-droid.sh（活副本） | `~/.factory/webhook/scripts/trigger-droid.sh` | CI 完成注入/派发 droid exec（含 linear-gateway 本地发射段） | 由 E6 调用 | 同上 | **已漂移／仓为真源（2026-12-06 更正；原「与仓副本零 diff」失实）**：活副本 1448 行 vs 仓副本 `webhook-scripts/trigger-droid.sh` 1566 行；活副本缺 HOOK-F-07 route_repo memo（`_ROUTE_REPO_MEMO_FILE`）与 HOOK-F-09 `_json_tool`；同步真源见 `webhook-scripts/sync-webhook-scripts.sh:2`，纠偏口径见 `library/census-gotchas.md:20`。**linear-gateway 段待代码级归零（B2-5）**；其余职能（ci 注入等）合法保留；活副本重同步列另案（裁定 #6＝①更正登记，仅改册面不改生产面） |
| E8 | Mac-only 运行件 8 个 | `~/.factory/webhook/scripts/`（anchor_gate.py 等） | 各自职能（见 A 段 §4） | 各自触发面 | 同上 | anchor_gate/extract_anchor 仓内有正本=运行件；其余 6 件逐件登记/退役待裁（B4-2） |
| E9 | PostHog error destination | PostHog→CF E1 `/posthog-error` | 错误事件转发 | PostHog alert threshold | 同上 | **终点（E1 worker）已删除**：停发（R1_ROUTE_ERROR=false @13:25Z）之后大哥又删 worker 本体——错误事件转发面现已无承接终点；PostHog 侧 destination 配置处置随 B2-2 一并呈裁 |
| E10 | `cf-pages-site` | CF 账号3 | 静态站 | — | 同上 | 与本仓链路无关，占位登记 |
| E11 | 腾讯 SCF `webhook-receiver`（appid 1253677650，ap-tokyo） | API 网关触发（绑定域名 webhook.rdhi.dpdns.org） | 只收只记：Linear/GitHub 双源入站→COS 账本（验签、gate 投影、零出站派发） | Linear webhook 订阅 B（webhookId 653a87a2-d4f6-4017-9e99-d69bcb5372cf→rdhi 域名；**2026-11-11 live 复核：在役 enabled=true，org jtoom 现役唯一订阅，喂食源唯一口径的实体**）＋ GitHub org 级 hook（挂点待补 admin:org_hook 权限回填） | 大哥 | **合法承接件保留**（2026-11-10 补验登记）；~~订阅停用与否待大哥另批~~→**已裁留**（2026-11-11 07:41：留腾讯、订阅 B 在役喂账本，待办区行同步作废） |
| E12 | 腾讯 COS 桶 `webhook-events-1253677650`（ap-tokyo） | receiver 写入（~~dispatcher 读判~~——读腿已随 E13 退役） | 账本（events/{linear,github}/YYYY/MM/DD/ 滚动当日±1 天＋state/ 门铃——门铃腿无消费者，state/ 对象随 E13 退役后停更） | SCF 内部 | 大哥 | 账本保留；历史依赖 CLS（保留期有限，重要判决须及时落仓） |
| E13 | ~~腾讯 SCF `webhook-dispatcher`（同 appid）~~ | ~~COS 触发~~ | ~~派发腿：github 腿＋mac 门铃腿~~ | ~~E12 ObjectCreated~~ | 大哥 | **已删除＋COS 触发已拆（2026-11-11 正式退役，feature redfix-tencent-dispatcher-retirement）**：DeleteFunction 死证 ResourceNotFound.Function＋触发器 389813 TotalCount=0（`evidence/redfix-tencent-retirement-2026-11-11/retirement-receipt.md` §1 步 6-7/10）→ 移入已退役表；停发史：2026-11-10 15:38:52Z DRY_RUN=1（删除后该回滚通道消失） |
| E14 | ~~腾讯 SCF `webhook-topology`（同 appid）~~ | ~~timer 每小时~~ | ~~全败空烧（AccessDenied×72/24h）~~ | ~~timer `0 0 */1 * * * *`~~ | 大哥 | **函数＋timer 双删（2026-11-11 同批退役）**：函数 404 死证＋触发器 TotalCount=0（同上档 §1 步 8-9/10）→ 移入已退役表；空烧止血 |
| E15 | GitHub App **rdhi-gateway-2** 订阅面 | App 自身 webhook 事件订阅（App 设置面） | App→其 webhook 目标的投递（出口凭据身份=dispatcher github 腿 run actor 实证 rdhi-gateway-2[bot]） | **23 项事件订阅**（大哥 2026-11-11 00:56 完成裁剪 36→23，13 项退订：CI 四件套/security_advisory/社交类/治理告警类；Branch protection configuration 与 Security and analysis 两项**已裁全留（2026-11-11 08:23 大哥裁定；清理单①销项——「两项砍留」旧口径作废）**） | 大哥 | **2026-11-11 入册**（任务书口径＝大哥验证值；App 设置面无 API 读取端点，以大哥 00:56 验证为准）；裁剪后剩余面与 rdhi 链承接职能相容；对平注：App webhook 目标若指向 exa 域则与 E1 删除后的悬浮面同批处置（见对平表 GitHub hook 面行） |
| E16 | GitHub org 级 hook（rdhi 链 github 事件入腾讯账本的挂点） | orgs/hdot123-org hooks | github 事件→webhook.rdhi.dpdns.org（推断；精确挂点未直读） | org hooks API（需 admin:org_hook scope） | 大哥 | **待权限**（S7 归登记册补全批次：本侧 token 404/403 双实证，状态未知＋原因如实记；补权限后回填精确挂点） |

## 已退役/已死件（死证留存，不再登记为活件）

| 件 | 死证 |
|----|------|
| ci-webhook.exa.edu.kg（转发域名） | DNS 无记录＋CF 无路由＋无自定义域（2026-11-10 实测，A 段 §2 云面） |
| `wrangler` 本地旧部署记录外的历史 worker（如有） | 三账号清单枚举死证（A 段 §1 T15） |
| Mac cron/launchd 派发旁路 | crontab 空＋launchd 三件全收件侧（前置单＋本轮复核） |
| **CF `webhook` worker（原 E1）** | **2026-11-11 live 枚举死证**：账号1 workers/scripts 清单（7 个）不含＋`GET /workers/scripts/webhook` 404；停发前置件齐（frozen-cloud/settings-after-patch.json，R1 双旗标 false @13:25:07Z）；删除操作人=大哥（2026-11-10 晚） |
| **CF `wangguan` worker（原 E2）** | **2026-11-11 live 枚举死证**：同上清单不含＋`GET /workers/scripts/wangguan` 404；删除操作人=大哥（同批） |
| **腾讯 SCF `webhook-dispatcher`（原 E13）＋其 COS 触发器 389813** | **2026-11-11 退役死证**：`GetFunction webhook-dispatcher` → ResourceNotFound.Function；`ListTriggers` TotalCount=0（删前冻结件与逐步响应原文 `evidence/redfix-tencent-retirement-2026-11-11/frozen-scf/`）；同 appid 仅剩 webhook-receiver（ListFunctions TotalCount=1）。执行人=worker 0aaaaa83（大哥 2026-11-11 早裁定授权，先冻结后删） |
| **腾讯 SCF `webhook-topology`（原 E14）＋其 timer 触发器 390077** | **2026-11-11 同批退役死证**：GetFunction → ResourceNotFound.Function；ListTriggers TotalCount=0（同上目录） |
| **A2 铸单验签密钥同钥残面（DISPATCH_TOKEN 兼任 cast-stamp HMAC 密钥，2026-11-12 分离销账）** | **2026-11-12 分离死证**（a2-stamp-key-separation，走 PR）：残余面＝验签密钥与传输凭证同值（持 token 者可自算 stamp 直派，P8-M2 遗留残面）。分离后三处密钥源切换 rg 清零：droid-task.yml Validate 步 `P_CAST_KEY: ${{ secrets.DISPATCH_STAMP_KEY }}`＋slot-release Release 步 `DISPATCH_STAMP_KEY: ${{ secrets.DISPATCH_STAMP_KEY }}`（铸造 env，跨面键名契约随测试迁移）；droid-frontdoor.yml Prepare 步 `FRONTDOOR_CAST_KEY: ${{ secrets.DISPATCH_STAMP_KEY }}`；inflight_cap.py `dispatch_droid_task` 读 `os.environ["DISPATCH_STAMP_KEY"]`（模块内传输 token 字面清零，rg 0 hits）。**密钥存放面**：新 secret `DISPATCH_STAMP_KEY`（2026-11-12T06:32:21Z 上线）值面存 1Password vault `sever` 条目 `GitHub-Actions-DISPATCH-STAMP_KEY-infraro-core`（id serhfd7m6jnbh2ncna4hsslhom，Connect 通道可读回验证）；值不进代码/回执/日志。**轮换方式**：1Password 条目更新 credential 值 → `gh secret set DISPATCH_STAMP_KEY -R hdot123/infraro-core --body <新值>` → 重跑一张前门单验活；代码面三处键名不变，轮换只动值。DISPATCH_TOKEN 退回纯传输（checkout/GH_TOKEN/派发 POST 面），不再参与任何 HMAC 路径 |
| **GitHub 仓 hook：memory #632882064 / workbot #632883257 / youzy #650010937（原 S4/S5/S6→webhook.exa.edu.kg 三条悬浮）** | **2026-11-11 删除死证**：三条 DELETE exit 0＋alive 检查全部 404_GONE（`evidence/redfix-tencent-retirement-2026-11-11/frozen-gh-hooks/deleted-hooks-deadproof.tsv`）；删前 active=true 冻结件同目录 pre-*.json；大哥裁定「删」不改指不保留。youzy 的 gitlab 镜像 hook 650010483 不在范围（仍在，S8 占位） |
| **Linear 订阅 A（原 CF 喂食口，原 T13）** | **删净死证**：2026-11-11 01:35Z Linear GraphQL `webhooks{nodes}` live 全表＝唯一条目 653a87a2（订阅 B）——被删订阅无残留（连 disabled 都不在）；删除时刻=session log 23:37:01 CST 大哥原话帧；三要素与反推链全录 `evidence/redfix-supplement-2026-11-10/subscription-surface-inventory.md` |
| **ci.yml `notify-ci-complete` 死通知腿（"Notify CI complete to webhook gateway" job）** | **2026-11-11 仓内侧退役死证**（frontdoor-notify-leg）：上游已死——exa.edu.kg webhook 域 CF Worker 2026-11-10 23:41 删除（本表 E1 行），投递持续 404，strict（vars.WEBHOOK_NOTIFY_STRICT=true）致 2026-11-11 全部已验 PR 最终汇总各带 1 红叉；无活消费者（CI 完成通知经 GitHub App 投递至腾讯 receiver 喂账本，不经本腿）。拆除面：ci.yml job 本体＋droid-autofix notify_filter 过滤步＋vars/secrets 引用面（CI_NOTIFY_WEBHOOK_URL/WEBHOOK_NOTIFY_STRICT/GATEWAY_GW_TOKEN/N8N_CI_TOKEN）——退役连引用面全仓扫描清零表 `evidence/notify-leg-retirement-2026-11-11/scan-report.md`；注：check_zero_red.sh 排除行按判定口径红线（零 diff 裁定）原样保留，属历史面纯防御，非残留引用 |
| **`.github/workflows/infra-watch.yml`（"Infra watch"，清零令活体件 #647 件2/A3）＋跨仓凭证 `INFRA_WATCH_GH_PAT`（GitHub secret，已 `gh secret delete` 撤销）** | **2026-11-12 仓内侧退役死证**（a3-infra-watch-retirement，走 PR）：本体 git rm（*/15 cron 巡查＋PostHog 告警 runner-offline/stuck-run＋stuck-green 兜底腿）；死因——巡查告警自始通知只留痕无立卡无承接（exception-point-inventory 点位 14 定级「无」），兜底 dispatch 目标 merge-board 已页面禁用＋MERGE_BOARD_ENABLED=disabled 双因子停位（P8-T1），stuck-run 卡死静默吞（#647 原文「失败被静默吞掉」）。拆除面：workflow 本体＋INFRA_WATCH_GH_PAT secret＋CONSUMERS 锁迁移（test_workflow_contract_helpers，消费者随退役转换空缺后以 sentinel 契约为 tripwire）＋组件契约测试改写退役锁定（test_infra_watch_contract.py）＋modules.toml M-OBS deregister＋exception-point-inventory 点位 14 退役注——退役连引用面全仓扫描清零表 `evidence/a3-infra-watch-retirement-2026-11-12/scan-report.md`。PostHog 接收面（runner-offline/stuck-run distinct_id）随本件停止投递，PostHog 侧配置处置随 B2 批次呈裁（不属本单仓内侧）；1Password 侧无 `INFRA_WATCH_GH_PAT` 条目（值面仅在 GitHub secret，无镜像登记面） |
| **`.github/workflows/droid-autofix.yml`（"Droid Autofix"，CI 失败自动修复腿，百炼直连卫生清理甲-1 全退役 gh-689）＋org secret `BAILIAN_API_KEY`（删除呈请登记，大哥侧账号面已裁随删）＋repo variable `AUTOFIX_AUTO_ENABLED`（删除呈请登记，Mac webhook 守卫缺省即 false 语义无损）** | **2026-11-15 仓内侧退役（走 PR，施工面）**：本体 git rm。死因四件——①模型供给仍走 BAILIAN_API_KEY＋coding.dashscope.aliyuncs.com/v1（qwen3.7-plus），与 droid-task.yml 头注「2026-10-04 迁移：BAILIAN 已退役（fz-r5-drift-addendum §1）」矛盾（退役裁定执行不全，本腿＝漏网腿）；②自动开火开关 AUTOFIX_AUTO_ENABLED=false 自 2026-09-12 起 69 天未翻值；③全史 2025 条 run 全 skipped（真跑史仅 2026-09-12 两帧 failure 试跑）；④workflow_dispatch 手动路径全史零条。拆除面：workflow 本体＋modules.toml M-FIX paths deregister＋契约退役锁定三件改写（test_fifo_trust_gates.py 信任门转锚／test_droid_autofix_notify_filter.py／test_droid_cli_install_shadowing.py）＋新建退役契约件 test_droid_autofix_retired.py＋叙述面四同步（inventory 三处/org-governance-spec :124/PATPLAN §5/本表）——退役连引用面全仓扫描清零表 `evidence/bailian-retirement-2026-11-15/scan-report.md`。平台面（org secret＋repo variable 实删）属大哥侧账号面：本单零平台写，仅登记删除呈请；合入后铸造席按义务只读 API 复查回贴。src/infra_core/autofix_demo.py 与 tests/test_autofix_demo.py 在役零触碰（drill 正样本非死链路）；AUTOFIX_AUTO_ENABLED 残余引用＝Mac webhook 守卫缺省等价面（p0a-guard.sh:107 `${AUTOFIX_AUTO_ENABLED:-false}`），属后续同型清理范围零触碰 |

## 对平表（册内 ↔ 三家清点）

- 仓内退役面（frontdoor-notify-leg 增补行，2026-11-11）：ci.yml 通知腿 job＋droid-autofix 过滤步＋配置/凭证引用面已全拆（扫描清零表 `evidence/notify-leg-retirement-2026-11-11/scan-report.md`）；同面 release-announce 推送腿经活消费者核查＝死推送腿休眠在位（RELEASE_BROADCAST_URL secret 已摘＝零 POST，登记条目见上），活触发面为宿主 poll-releases launchd 轮询（在役）——拆除与否待大哥裁（工单面另行呈报）
- 云面：账号1 **7**＋账号3 **3** = **10** workers（账号3 2026-12-06 live 补验：E4 行补 `droid-test-gateway`，裁定 #3＝①；账号1 7 件仍按 2026-11-11 清点，待核 #2＝②以登记册为据）↔ 册内在役 E3/E4×3/E5（5 细目占位）/E10 = 10 ✅（E1/E2 转已退役表）
- Mac 面：`~/.factory/webhook/scripts/` 活跃（非 bak/sync-backups/pycache）28 件 ↔ 册内 E6/E7/E8（含 8 Mac-only＋20 与仓同名的运行件——与仓 webhook-scripts 19 件同名文件＋8 Mac-only＝27，加 .ci-timeout-watchdog.sh.bak 排除）✅（差 1 件为 `test-m5-rebinding.sh` 权限位特例，已含 E8）
- Linear 订阅面：**1 条**（2026-11-11 live 全表实测）＝订阅 B 653a87a2→E11（rdhi 域名，喂食源唯一口径实体，enabled=true）；原 CF 侧订阅 A 已删净（转已退役表，T13 销清）✅
- 腾讯面：appid 1253677650 **剩 1 函数＋1 桶**（webhook-receiver＋COS 账本桶）↔ 册内在役 E11/E12 = 2 ✅（2026-11-11 退役后清点：ListFunctions TotalCount=1＋ListTriggers receiver http 触发器在位，死证 `evidence/redfix-tencent-retirement-2026-11-11/frozen-scf/listfunctions-postdelete.json`；原 E13/E14 移已退役表）
- GitHub hook 面：hdot123 名下仓级 hook **3 个**（anrui-audit/webhook-gateway/youzy→第三方：coding.net、gitlab.exa.edu.kg×2）＋ org 级挂点待补权限；原指 exa.edu.kg 的 memory/workbot/youzy 三条已删（2026-11-11 死证入已退役表）；infraro-core 仓级 0 hook 实证不变。~~悬浮残留注记（2026-11-11）~~ → **已销（同日退役单兑现）**：三条 hook 已删，悬浮面归零；App rdhi-gateway-2（E15）自身 webhook 目标若指 exa 域则仍待大哥 App 设置面核销（API 无读取端点，维持大哥 00:56 验证口径）
- GitHub App 订阅面：rdhi-gateway-2 订阅 23 项（大哥 2026-11-11 00:56 验证值，E15 入册；App 设置面无 API 直读端点，册载=大哥口径）
- 清点日期：2026-11-10（redfix 补充单增补腾讯面）＋**2026-11-11 增补（CF 面 live 复核：worker 删除死证＋Linear 面 live 复核：唯一订阅）＋2026-11-11 退役单（腾讯 dispatcher/topology＋COS 触发＋三条悬浮 hook，死证入已退役表）**；下次对平触发：任何外部件变更 PR 或参谋席复核时

## 指挥棒棒子堆（发射/触达能力面总账 · redfix 定账口径）

> 定义：凡「能把事件变成动作」的部件（派发、触发、发射段）逐件入堆；清零条件＝堆内件全部退役或拆除。留置堆＝在册合法承接/观测件（不发射），照登记册在册不动。

| # | 件 | 位置 | 入堆依据 | 状态（2026-11-11 退役单后） |
|---|----|------|---------|---------------------------|
| 1 | dispatcher（腾讯派发腿） | 腾讯 SCF appid 1253677650 | A2 补验归因：退役 kind 35 发全＝腾讯源发射 | **销账 ✅**（函数＋COS 触发同日删拆，死证 `evidence/redfix-tencent-retirement-2026-11-11/`） |
| 2 | COS 触发（账本桶→dispatcher 绑定） | 桶 webhook-events-1253677650 ObjectCreated | 派发腿点火器 | **销账 ✅**（TriggerId 389813，TotalCount=0 死证，同上） |
| 3 | Mac 发射段（B2-5） | `~/.factory/webhook/scripts/trigger-droid.sh` linear-gateway 段＋hooks.json linear-to-droid 路由 | B-C §2 B2-5（带触发条件的完整枪，休眠在位） | **待删（堆内仅余此一件）**——hooks.json 入站 10-07 后零执行，无触发源；处置随 B2 批次呈大哥 |

堆清点：**3 件中 2 件本日销账，余 Mac 发射段一件待删**；留置堆（receiver/账本桶/订阅 B/PostHog destination/Mac webhook-go/E3 github worker 等在册件）零触碰。堆内件清零后本节保留作历史对账面，新发射件一律先入册后点火。

## 待办区（推迟项登记——C1 推迟项登记条款兑现处）

| 推迟项 | 来源 | 责任面 | 状态 |
|---|---|---|---|
| CF 老 worker 本体处置（R1 旗标停发后的代码级归零 B2-1/B2-2） | 2026-10-24 封存令原句推迟＋redfix 父单 B2 呈裁 | B 段后续轮（观察窗 48h 零到达后） | **已由大哥 2026-11-10 晚提前兑现**（E1/E2 worker 本体删除，11-11 死证入已退役表）——本行销账 |
| PostHog error destination 配置处置（终点 E1 已删，E9 悬空） | 2026-11-11 增补（E1 删除的下游） | B2-2 批次呈大哥 | 待裁 |
| ~~memory/workbot/youzy 三条 GitHub hook 悬浮面处置~~ | 2026-11-11 增补（E1/E2 删除的下游，subscription-surface-inventory.md §2.2） | ~~B2 批次呈大哥~~ | **已兑现销账**（2026-11-11 退役单裁定「删」不改指不保留；死证 `evidence/redfix-tencent-retirement-2026-11-11/frozen-gh-hooks/`） |
| 腾讯 dispatcher/topology 正式退役（E13/E14 处置入单） | 大哥 2026-11-11 裁字⑦（DRY_RUN=1 只是停不是退役） | feature redfix-tencent-dispatcher-retirement | **已兑现销账**（2026-11-11 同单执行：双函数删＋双触发拆＋三条悬浮 hook 删；零触碰面复核 receiver 触发器在位、账本桶零操作、订阅 B 零触碰） |
| release-announce 推送腿死腿处置（job/契约测试/文档保留，secret 已摘=零 POST；宿主侧 release-broadcast hook 条目与 CF_ACCESS 凭证对保留） | frontdoor-notify-leg 同面核查（2026-11-11）：URL secret 不在仓 GH secret 面＝C9 休眠装置生效，推送腿零 POST 零失败；活触发面=poll-releases 轮询在役不受影响 | 大哥裁（退役令未下，先登记） | 待裁 |
| Linear 订阅 B（653a87a2）停用/退役裁定 | A2 §6 S2/§9（停发后仍在投递入账，只喂影子＋账本，无派发后果） | 大哥（Linear 只读红线，零触碰待批） | **已裁留（2026-11-11 07:41 大哥裁定：留腾讯，订阅 B 在役喂账本）——本项作废划掉（清理单①，2026-11-11 19:15 单明确「防照旧单误执行」），不再呈裁** |
| E6 上游转发链断供复核（wangguan 删除后 Mac webhook-go 的入站路径变化） | 2026-11-11 增补（E2 删除的下游） | B4/Mac 面后续轮 | 待复核 |
| rdhi 链 secret 轮换（腾讯 receiver GitHub/Linear webhook secret＋E13 出口 App token）——**不立即办**（大哥 2026-11-11 裁：挂入后续统一密钥批次；暴露口径如实陈述：commit f0b67dc 落仓时即含 receiver secret 明文，且 HEAD 工作树持续携带该明文**至 redact commit 止**——2026-11-11 m3 scrutiny round1 blocking 修复轮置星号＋全仓 grep 零残留复检，勘误见 `evidence/redfix-supplement-2026-11-10/A2-supplement-autopsy.md` §15；历史暴露不要求改写 git 历史，轮换并入该批次）＋**守门句：本网关（rdhi 链腾讯 receiver/dispatcher）若复活，复活前必先轮换** | 大哥 2026-11-11 裁字④＋#615 遗留登记＋m3 scrutiny round1 blocking（2026-11-11 勘误改写） | 统一密钥批次 | 挂批待办 |

## 存在性登记补充（2026-12-06 · 第九阶段 P3 · 裁定 #1＝②活副本为真源）

> 仅登记存在性与职能口径，不新增模块 paths、不作为墙内可达面、零行为变更；不采录任何配置值或凭证。
> 权威口径：裁定 #1＝②（TD-10／ET-06／ET-07 三件仓外路由件维持现状，承载面＝本册存在性登记）；P1 findings 记 TD-10 未覆盖、ET-06/ET-07 部分覆盖，本轮补齐。
> 只读实测帧：`~/.factory/config/repositories.yml` 文件在位（teams/teamKey/repos 结构）；`~/Library/LaunchAgents/` 下 com.factory.* 九件＋com.busiji.factory-hooks-healthcheck 一件 plist 在位（plutil -p 过滤 Label/周期键）；`~/.factory/webhook/hooks.json` 六条 id 在位（只取 id/execute-command 字段，不读 value）。

| 件 | 仓外位置 | 存在性（2026-12-06 只读实测） | 职能口径 | 主权与处置 |
|---|---|---|---|---|
| TD-10 `repositories.yml` 路由配置 | `~/.factory/config/repositories.yml` | 在位：`version: 1`／`teams:` 下 `teamKey` 与 `repos:` 结构（INFRA/GW/WB 等）；仓内全文此前零命中 → 本轮首次补齐 | `teamKey → repos` 三级路由配置真源（`trigger-droid.sh::route_repo` 消费；TD-09 仓内宿主已命中 M-HOOK） | 仓外主权，活副本为真源；不进 16 模块 paths、不作为墙内可达面；存在性登记仅此一条，零配置值入册 |
| ET-06 launchd 定时器 | `~/Library/LaunchAgents/com.factory.*.plist`（九件）＋ `com.busiji.factory-hooks-healthcheck.plist`（一件） | 十件 plist 本体在位：`com.factory.{caffeinate,ci-timeout-watchdog,docs-sync,gateway-patrol,local-branch-cleanup,poll-releases,webhook-hygiene,webhook-reconcile,webhook}` ＋ `com.busiji.factory-hooks-healthcheck`；此前册面只点名 `com.factory.webhook` 与 poll-releases 活触发面 → 本轮逐件补齐 | 其中 `com.factory.webhook`（收件/路由宿主）、`com.factory.poll-releases`（在役轮询触发）、`com.factory.webhook-reconcile`（在跑补发腿，每小时 :15/:45）；其余为观测/维护型定时器，非路由发射件（`census-completeness.md §1.3`） | 仓外主权，活副本为真源；只登记存在性，周期值不逐项抄录；非路由件按组覆盖，不冒充路由件 |
| ET-07 `hooks.json` 路由条目 | `~/.factory/webhook/hooks.json` | 六条 id 在位：`linear-to-droid`（休眠，B2-5 待删）／`ci-complete`／`posthog-error`／`ci-failed`／`factory-errors`／`wiki-refresh`；此前册面只点名 linear-to-droid 与 B2-5 → 本轮逐条补齐 | E6 webhook-go 的脚本路由表；五条 CI/错误/Wiki 事件投递由 E6 收件后按 id 调对应脚本；linear-to-droid 休眠仍占路由位 | 仓外主权，活副本为真源；只登记 id 与「休眠/在册」状态，不抄录任何配置值；发射段收编去向属待裁 #17，先冻结现状 |

**对平注记**：三条均为「存在性登记」，不等于授权、不等于墙内可达面；与 E6/E7/E8 的职能登记并行不冲突。P4 对平按「仓外件只做存在性登记」执行；L9/L10 非零退出为审查时点观察值（另案，不进本册）。

**证据锚**：`docs/governance/external-parts-registry.md:23-24,41,55,72,84`（原覆盖）；共享文件夹 `p1/findings.md` 裁定 #1 覆盖核查节；`p3/commands-run.md` 只读实测帧。
