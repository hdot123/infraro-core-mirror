# B/C 段 · 整改销账表＋验尸工序＋外部件登记册＋观察窗（redfix 2026-11-10）

- 单据：Mission 单 B 部分（B1 续/B2/B3 呈裁）＋C 部分（C1/C2）（VAL-RED-002 首轮交付）
- 纪律：停发先行可逆（旗标 PATCH，非删除）；删除类动作本轮零执行（B2/B3 代码级归零与仓内清理留待下轮，先呈裁）；M3 账目隔离标注见 §5

## 1. B1 · 影子派发停发（前置单既定序：冻结→停发→定等→清点→清除→观察）

前置单已完成步（不重做）：定等=活残留、Mac 入站路径证伪。本轮续作：

| 步 | 状态 | 证据 |
|---|---|---|
| 冻结 | ✅ 先于 PATCH | `frozen-cloud/` 5 件（worker 源码/settings 现值/服务元数据） |
| 停发 | ✅ 2026-11-10 21:25 本地 | CF PATCH HTTP 200：`R1_ROUTE_LINEAR=false`、`R1_ROUTE_ERROR=false`（`settings-after-patch.json`）；独立复读确认（settings API 二次读回一致） |
| 定等 | ✅ | A 段 §0（活残留） |
| 清点 | ✅ | A 段 §4 diff 清单＋§1 全表 |
| 清除 | ⏸ 呈裁后下轮 | 见 §2 B2/B3（本轮零删除，旗标停发已断链） |
| 观察 | ✅ 已开启 | §4（48h 窗口起点 2026-11-10 13:25Z） |

**停发逻辑闭环（代码级核对，非猜测）**：五个 `dispatchToGitHub` 调用点全部在旗标闸内——
1. 主 webhook 腿（worker.js:1570 `if (r1FlagOn(env.R1_ROUTE_LINEAR))`）：false 时普通卡不再 dispatch（直接走 1717 转发腿→死 DNS→outbox）；
2. evolution 四闸腿（1506 admitDispatch 前置 1363 `flagOn` 检查）：false 时 evolution 事件进 waiting 队列（不丢弃、不派发）；
3. waiting-replay 腿（1877 `if (r1FlagOn(env.R1_ROUTE_LINEAR))`）：false 时 cron 不再 replay；
4. outbox drain 腿（DO /drain 内 207 同旗标随请求体传入）：false 时存量 github-dispatch 行全部 skipped；
5. error-gateway 腿（1746 `R1_ROUTE_ERROR`）：false 时 PostHog 错误事件不再 dispatch（走转发腿→outbox）。
第六个派发点 heartbeat（1932，无旗标）：仓内零监听 workflow、零 run 产生——无红后果，但属「无锚空放」，列 B2-3 待下轮处理。

## 2. B2/B3/B4 · 待呈裁清单（本轮不动手，逐项）

| 项 | 内容 | 建议处置 | 需大哥裁 |
|---|---|---|---|
| B2-1 | CF worker linear-gateway 派发代码段（worker.js 5 处 dispatchToGitHub 调用＋admitDispatch/R1 闸/waiting replay/dispatchToGitHub 函数本体） | 代码级删除（redeploy 减法版 worker）——旗标已停发，代码删除是第二步；回滚=git 里的旧 bundle 重部署 | 删除时机（建议观察窗 48h 零到达后） |
| B2-2 | CF worker error-gateway 派发段（posthog-error 腿 1746-1842） | 同上一并删除（error-gateway kind 执行器同样拒收） | 同上 |
| B2-3 | heartbeat 派发（scheduled cron 内 1925-1945） | 删除（仓内零消费者、零到达，纯空放）；或保留 cron 但删 dispatch 段 | 建议：删 dispatch 段、保留 drain 调用 |
| B2-4 | cron `*/10` 本身 | drain/清除 outbox 存量仍需 cron（转移发件=ci-token 类行仍有合法职能）；建议保留 cron、只删派发语义段 | 知会即可 |
| B2-5 | Mac trigger-droid.sh linear-gateway 本地发射段（1085-1180 一带＋1426 ledger 行） | B2 代码级归零：该段是「带触发条件的完整枪」——hooks.json 入站虽已休眠（10-07 后零执行），但 hooks.json 仍在监听 Linear 事件路由（com.factory.webhook 活着），一旦 CF 转发腿复活或有人手动触发即再武装 | 删除（与 T3 残留同罪同办）；hooks.json linear-to-droid 条目是否一并下线请裁 |
| B3-1 | 仓内 webhook-scripts/ 13 处 linear-gateway 字面 | **呈裁保留意见**：属 B2-5 同一段代码的仓托管面；若 B2-5 裁删，仓内随删（双副本根除后仓=唯一事实源，Mac 部署自仓出）；若裁留则需在登记册写明「休眠待退役」 | 逐条裁（本表即逐条清单） |
| B3-2 | droid-task.yml 拒收注释＋Pre-flight Linear Gate A 死代码（P8-M4 缓行面） | 维持缓行裁定现状（已有「只加锁+标注」裁定在案，删除清单已呈报过） | 不动，维持 |
| B3-3 | tests/test_record_dispatch.py 等三文件按字面锚定 fallback 步名 | #610 已按「只同步键名」处理；本轮零改动 | 不动 |
| B4-1 | 双副本根除：trigger-ci-droid.sh / ci-timeout-watchdog.sh / 3 个 lib 仓新 Mac 旧 | 部署自仓出：Mac 侧 5 文件从仓 webhook-scripts/ 拷贝对齐（消除分叉）；同步方向单源化（仓→Mac 只读部署） | 建议下轮执行（运维面小步） |
| B4-2 | Mac-only 8 文件（anchor_gate.py 等） | anchor_gate/extract_anchor 仓内有正本（src/infra_core/engine/）→Mac 份登记为运行件；其余 6 件（evolution_*.py/factory-errors.sh/gateway-patrol-probe.sh/test-m5-rebinding.sh/README.md）逐件登记入册或退役 | 登记册建好后逐件裁 |

## 3. C1 · 验尸工序成文（切换/退役关账三件）

落仓：`docs/guides/cutover-autopsy-protocol.md`（本分支新增，与切换类 PR 验收挂钩的条款写在文内；正式挂接进 FINAL-PLAN 验收段建议随下轮 PR）。

三件套（任何切换/退役 PR 合并前强制）：
1. **旧路径 grep 归零**：退役对象的字面锚（kind 名/步名/端点）全仓 grep＝零活跃引用（注释与拒收面语义除外，逐条注明）；
2. **观察窗零到达**：切换后 ≥48h（重大退役 ≥7 天）到达面记录为零（执行器 run 事件分布＋网关侧账本两侧为凭）；
3. **VAL 落仓**：evidence/ 下验收文档含「旧路径死证＋观察窗起止＋grep 输出」三段，缺一不关账。

C2 · 外部件登记册：`docs/governance/external-parts-registry.md`（初版随本分支；册内件数与 A 段三家清点对平见册尾对平表）。

## 4. 观察窗（B1 停发后）

- **窗口起点**：2026-11-10 13:25:07Z（CF PATCH 200 生效时刻）
- **承诺窗**：≥48h（前置单窗）＋并入父单总窗 ≥7 天（2026-11-17 13:25Z 期满，orchestrator 复核关账）
- **interim 零到达记录（窗口内逐查，如实）**：
  - 至 2026-11-10 14:30Z：`gh run list --workflow droid-task.yml --created ">2026-11-10T13:20:00Z"` ＝零新 repository_dispatch run（首轮查询已执行，输出存本文件提交快照）；
  - 后续查点由 orchestrator 按窗口日程回填（worker 生命周期内不覆盖 48h 满窗）。
- **判定口径**：到达=执行器侧出现 `repository_dispatch` 事件且 env 投影 KIND ∈ {linear-gateway, error-gateway}；零到达=窗口内两 kind 到达数为 0。合法 kind（github-frontdoor）到达不计入。

## 5. M3 账目隔离（互通标注）

- 本单处置窗口：2026-11-10 21:00–22:30 本地（11:00–14:30Z）。
- M3 实弹演习证据重叠排查：今日红 run 中 `42704212386/42704226934/42704246659`（21:36-21:37Z UTC=11-09）属 **H1 验活（github-frontdoor 合法 kind）**，红因=点位⑥ fallback 模板崩溃（#610 已修）——该三发是 M3/前门验收账，**不入**本单退役 kind 账（A 段 §3 已单列）。`42513279974` Execute skipped 非到达，不入任何红账。
- 11-08/09/10 的 14 发退役 kind 红与 M3 造红演习无重叠（M3 演习走 frontdoor kind；本单 14 发全为 linear-gateway）——两账无交叉，无需单列隔离段，特此声明。
- 本单在 CF worker 上的 PATCH 只翻两个 R1 旗标，**不触碰** M3 承接件（exception-catcher workflow）任何表面；worker 域名与 Mac webhook 收件面均未动。

## 6. 回执

- B 段逐项销账：§1 表（T1/T2/T7 停发✅；T3 休眠待裁；T8/T14 清单在 §2）；B2/B3/B4 待裁清单：§2（9 项，每项附建议）
- C 段落仓指针：`docs/guides/cutover-autopsy-protocol.md`＋`docs/governance/external-parts-registry.md`
- 观察窗：起点 2026-11-10 13:25Z；interim 零到达（首轮已录）；48h/7d 满窗由 orchestrator 回填
- 停发可逆性：PATCH payload 全文冻结（`frozen-cloud/stop-dispatch-patch-payload.json`）——回滚=同 API 把两旗标写回 true（A 段 before-patch 现值即回滚目标）

## 4.1 interim 零到达补充记录

- 2026-11-10 14:05Z（停发后 40 分钟）：`gh run list --workflow droid-task.yml --created ">2026-11-10T13:25:00Z"` ＝ 0 个 repository_dispatch run（count=0，含全部事件类型在内亦无新 run）——首轮窗口内零到达成立。
