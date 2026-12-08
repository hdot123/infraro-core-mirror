# key-separation-matrix · 27 workflow × secrets 消费矩阵（使用／改能力分离核查）

- **验收断言**：VAL-KEY-005（使用／改能力分离矩阵）。
- **基线**：origin/main `7bdf40e`（2026-11-21 实测；本 feature 开工基线，晚于 mission 基线 `2b5de8f`，差异均为 doc-lane 面与测试锚，不涉 secrets 消费面）。repo `hdot123/infraro-core`（private）。
- **姊妹件**：钥匙静态属性真源 = `docs/specs/key-registry.toml`（key-registry feature，PR #792 在飞）；动作流水账 = 同目录 `key-ledger.md`（append-only）。本文件是消费矩阵与分离结论，不复制台账字段。
- **纪律**：本文零密钥值；只记名/形态/行号/岗位定性。1P 面走 1password-connect MCP 只读查询条目名（未取值）。本文件为纯 evidence 新增件——不改任何 secret、值、workflow、ruleset。

---

## 0. 结论先行

1. **「运行时只发使用钥匙」现状：不成立。** 4 把改能力钥匙（DISPATCH_TOKEN／MERGE_TOKEN／DISPATCH_STAMP_KEY／FACTORY_API_KEY）全部现役于运行时 workflow 执行位，例外清单见 §6（E1–E5 真改能力岗，E8 使用岗超配持改能力值）。
2. **使用钥匙单岗化已基本达成**：CCR_READER_TOKEN（registry 只读）是最小权限正面样本；LINEAR_API_KEY／GO_GITHUB_RUN_TOKEN／WORKER_CI_KEY／DROID_REVIEW_RESOLVE_PAT（休眠）均为纯供给/使用岗；GITHUB_TOKEN 读面单岗化（INFRA-688）已全面落地。
3. **根因不是岗设错，而是值面超配**：多数运行时腿只做读/立卡/dispatch 岗，但手里那把 DISPATCH_TOKEN 是 Contents RW＋PR RW＋Actions RW＋Issues RW 的最大权限 PAT——「岗位=使用、钥匙=改能力」的超配面（§6 E8）。
4. **A3（DISPATCH_TOKEN 权限面与多仓 pin 收敛）runbook 草案已成文于 §7，标注「待大哥裁」，只成文不执行。**

---

## 1. 口径与对账方法

**workflow 全量清单**（27 个，`git ls-tree origin/main .github/workflows/` 实测）与装配盘点数 27 一致。

**grep 口径**：全词、行级、只扫 workflow 面：

```bash
git grep -n -o -E 'secrets\.[A-Za-z_][A-Za-z0-9_]*' origin/main -- '.github/workflows'
```

- 结果 110 行，其中 **109 行为真实 secrets 引用**，**1 行为正则贪名误报**（`droid-review-lead.yml:408` 命中 `secrets.sh`，实为 `redact_secrets.sh` 路径字面——非 secrets 上下文，单独列账，不计入矩阵）。
- **snake 同值形态**：`secrets.dispatch_token` 等 snake_case 键是 reusable workflow（`workflow_call`）接口键，caller 侧以同值传入（如 `dispatch_token: ${{ secrets.DISPATCH_TOKEN }}`，auto-merge.yml:148）。矩阵行按「大写=Pascal/SCREAMING 形态（直引）／snake=接口形态（同值映射）」双列登记，行数合并对账。
- **非 workflow 面**（tests/docs/scripts/src/substrate 中的 `secrets.*` 字面）不在本矩阵行内：它们是测试断言/文档/探针字面，非运行时消费。逐名单见对账输出（§8 附文件），与本矩阵零冲突（孤儿=0）。
- 与台账（key-registry.toml，PR #792 面）的对账：本矩阵 11 名 secret 全部在册（gh secret list 实测 11 名，2026-11-21；GATEWAY_GW_TOKEN 尚在位=0 消费，删除属 zombie-revocations 授权面）。

## 2. 定性标尺

| 标尺 | 定义 |
|---|---|
| **使用** | 该线腿运行时动作只消费/观测/发起（读 API、立卡/评论/reaction、dispatch 发单、registry 只读、模型供给），不改仓内容物、不合并、不签发 |
| **改能力** | 该线腿运行时动作能改仓内容物或推进合并线：checkout+push、PR merge、分支删除、release/tag 签发、铸单（可伪造施工指令） |
| **平台内建=使用** | `secrets.GITHUB_TOKEN` 为 per-run 临时令牌（40 处引用），权限由 workflow `permissions:` 显式声明，不进收口范围，一律视为使用 |
| **现役/停机** | 以 repo variables 实值（2026-11-21 `gh variable list`）与触发器形态判定；停机线腿的消费行仍登记（形制在位=复电即活） |

## 3. 主矩阵（27 行 × secrets 消费）

引用列格式：`SECRET@行号`（同值 snake 形态标 `/S`；同一行双引用合并标注）。现役门列引 2026-11-21 `gh variable list` 实值。

| # | workflow | 现役门 | 消费引用（形态@行） | 定性 | 例外标注 |
|---|---|---|---|---|---|
| 1 | actions-budget-guard | 恒跑 | DISPATCH_TOKEN@73（`‖ github.token` 回退） | 使用（阈值对账+卡写面） | E8 超配；回退位=值在位即 PAT 面活 |
| 2 | auto-merge | AUTO_MERGE_ENABLED unset=停 | DISPATCH_TOKEN@148（caller→接口 `dispatch_token`/S） | 改能力（合并线 caller 壳） | E6 停机线腿；本体在 pipeline |
| 3 | auto-merge-pipeline | 停（仅 caller+workflow_call） | dispatch_token/S@854,920,959,1008＋DISPATCH_TOKEN@46（workflow_run 直触腿） | 改能力（update-branch 推送/评论/合并/tag 面） | E6 停机线腿；:1008 合并步=合并本体（actions/auto-merge 内 ENV GITHUB_TOKEN=dispatch_token，防 GITHUB_TOKEN 递归抑制断 release 链） |
| 4 | board-sync | BOARD_SYNC_ENABLED=enabled **现役** | BOARD_TOKEN@170,381,628,863,864,1559＋MERGE_TOKEN@611,1418,1562,1564＋GITHUB_TOKEN@167,612,882,955,1121,1411,1558 | **改能力**（R2② 直合腿=`gh pr merge --squash`；BOARD_TOKEN=板 GraphQL 面；GITHUB_TOKEN=判定/取数读面） | **E1 现役唯一合并器** |
| 5 | branch-cleanup | 恒跑（PR+schedule+dispatch） | DISPATCH_TOKEN@146（→composite action `dispatch-token` 入参）＋LINEAR_API_KEY@150 | 使用（分支清障+Linear 销卡面） | E8 超配（删已合并分支=清障非改能力，但持最大权限值） |
| 6 | ci | 恒跑 | GITHUB_TOKEN@424,430,693,780 | 使用（守卫读面） | — |
| 7 | droid-frontdoor | FRONTDOOR_TEAM_ACTORS=hdot123 **现役** | DISPATCH_TOKEN@72,174,289,472,504＋DISPATCH_STAMP_KEY@351 | **改能力**（六闸鉴权链+repository_dispatch 铸单+👍/👎 账面） | **E2 现役施工线前门**；STAMP_KEY=铸单验签（A2 分离后传输/铸单异值） |
| 8 | droid-review | DROID_REVIEW_ENABLED unset=停 | DROID_REVIEW_RESOLVE_PAT@673＋FACTORY_API_KEY@370＋GO_GITHUB_RUN_TOKEN@371＋WORKER_CI_KEY@372（三者→lead 接口）＋GITHUB_TOKEN@141,277,538 | 使用（model 供给+resolve 线程面） | E7 停机线腿；resolve PAT 本身=休眠态（2026-09-29 后停机） |
| 9 | droid-review-lead | 停（随 droid-review） | factory_api_key/S@365,513,810＋go_github_run_token/S@358,718＋worker_ci_key/S@361,719＋GITHUB_TOKEN@215,399 | 使用（纯模型路由供给；lead 会话显式 `GITHUB_TOKEN:""` 零 GitHub 面） | E7 停机线腿 |
| 10 | droid-review-watchdog | WATCHDOG_KILL_SWITCH=enabled(=停) | GITHUB_TOKEN@203,300,404,619,670,928＋LINEAR_API_KEY@682 | 使用（rerun/cancel+配额扫描+Linear 可观测） | E7 停机线腿 |
| 11 | droid-review-watchdog-handlers | workflow_call-only（仓内零 caller） | GITHUB_TOKEN@80,156 | 使用（rerun/cancel 两 handler） | E7：本仓无 caller，消费仓薄 caller 面时传同值（仓外接口） |
| 12 | droid-task | **现役**（repository_dispatch 驱动） | DISPATCH_STAMP_KEY@128,757＋DISPATCH_TOKEN@198,342,522,628,739,758＋FACTORY_API_KEY@634＋GO_GITHUB_RUN_TOKEN@283＋WORKER_CI_KEY@284＋LINEAR_API_KEY@298 | **改能力**（cast-stamp 验签→checkout target-repo→droid exec 改仓→回推） | **E2 现役施工线执行体**；STAMP_KEY=验单位 |
| 13 | engine-consumer-audit | 恒跑 | DISPATCH_TOKEN@53（`‖ github.token` 回退） | 使用（引擎消费审计+卡写面） | E8 超配；回退位同 #1 |
| 14 | evolution-governance | vars 未启用+paths 过滤=保护面零 | GITHUB_TOKEN@55 | 使用（owner 鉴权 governance-check） | A5 呈裁项（复活与否大哥裁） |
| 15 | evolution-heartbeat | vars 停+页 Disabled | dispatch_token/S@212,220 | 使用（label/告警面） | E7 停机；snake=消费仓 caller 同值接口 |
| 16 | evolution-scan | vars 停+页 Disabled | dispatch_token/S@218,230＋linear_api_key/S@234 | 使用（label/扫描/Linear 终态核验） | E7 停机 |
| 17 | exception-catcher | XC_KILL_SWITCH=enabled(=停) | DISPATCH_TOKEN@108,130,616＋GITHUB_TOKEN@107,177,199 | 使用（失败承接立卡/流转，读面恒 GITHUB_TOKEN） | E7 停机线腿；E8 超配 |
| 18 | gate2-cross-repo-inspection | 恒跑（advisory 自认红不阻断） | GITHUB_TOKEN@49 | 使用（读面） | 软出口④在案（非钥匙面） |
| 19 | merge-board | MERGE_BOARD_ENABLED=disabled=停 | DISPATCH_TOKEN@68,106（双引用行：`DISPATCH_TOKEN ‖ GITHUB_TOKEN` 回退）＋GITHUB_TOKEN@68,106（同行回退形态） | 使用（板 reconcile tick；队列层零 check 消费） | E6 停机线腿；双引用行计 2 引用/行 |
| 20 | pr-queue-controller | PR_QUEUE_KILL_SWITCH=enabled(=停) | DISPATCH_TOKEN@54＋GITHUB_TOKEN@54（同行回退形态） | 使用（FIFO tick） | E6 停机线腿；双引用行计 2 引用/行 |
| 21 | publish-pypi | release published 触发 | （零 secrets 引用——OIDC id-token 范式） | 使用（零密钥发布正面样本） | — |
| 22 | qa | PR+schedule+dispatch | （零 secrets 引用） | 使用 | — |
| 23 | quality-gate | ruleset 必过门本体 | GITHUB_TOKEN@87,88,127,128 | 使用（判官读面+NOT_READY 重跑面） | — |
| 24 | release-please | schedule+push(manifest)+dispatch **现役** | DISPATCH_TOKEN@51（action token 入参）,72（relock push） | **改能力**（Release PR 维护+uv.lock relock 回推） | **E3 现役版线** |
| 25 | runner-image-pin-sentinel | PIN_SENTINEL_ENABLED=enabled **现役** | GITHUB_TOKEN@58（读面）＋DISPATCH_TOKEN@59（卡写面）＋CCR_READER_TOKEN@64,95 | 使用（钉版比对+漂移卡面） | E8 超配（卡写岗持最大权限值）；CCR_READER_TOKEN=最小权限正面样本 |
| 26 | selfheal-bootstrap | 文件锁 SELFHEAL_BOOTSTRAP_ENABLED=enabled；仅手动 dispatch 才动作 | MERGE_TOKEN@5,46,79＋GITHUB_TOKEN@47 | **改能力**（队列排空直合执行面，P9 销账腿） | **E5 准现役**（锁 on，一次 dispatch=至多一合） |
| 27 | setup-labels | workflow_call-only | （零 secrets 引用） | 使用 | — |

行数核对：27 行 = `git ls-tree` 实测 27 个 workflow 文件，一一对应，零缺漏（对账输出见 §8）。

## 4. snake 同值映射（workflow_call 接口面）

| reusable workflow（接口键） | 接口声明锚 | 本仓 caller（传值锚） | 同值判定 |
|---|---|---|---|
| auto-merge-pipeline `secrets.dispatch_token` | auto-merge-pipeline.yml:53-60（required） | auto-merge.yml:146-148 `dispatch_token: ${{ secrets.DISPATCH_TOKEN }}` | 同值（同一 repo secret，形态异名） |
| droid-review-lead `secrets.factory_api_key` / `go_github_run_token` / `worker_ci_key` | droid-review-lead.yml:95-106（factory/go=required，worker=required:false 有意） | droid-review.yml:369-372 三键同值传入 | 同值 |
| evolution-scan `secrets.dispatch_token` / `linear_api_key` | evolution-scan.yml:70-77（dispatch required） | 本仓零 caller；消费仓薄 caller 传仓内 `secrets.DISPATCH_TOKEN`（hdot123/memory 实测在册） | 同值（仓外映射，按 caller 仓 secret 面判定） |
| evolution-heartbeat（workflow_call 无 secrets 接口；直触腿用本仓 `secrets.dispatch_token`） | evolution-heartbeat.yml:43-60（仅 inputs） | 本仓零 caller | — |
| droid-review-watchdog-handlers（workflow_call 无 secrets 接口声明；handler 用 `secrets.GITHUB_TOKEN`） | droid-review-watchdog-handlers.yml:31-48 | 本仓零 caller（memory 仓薄 caller 面） | — |
| setup-labels（无 secrets 接口） | setup-labels.yml:11-24 | 本仓零 caller | — |

**composite action 供给面**（非 workflow_call 但属同值透传）：`.github/actions/setup-byom-go-github`（inputs `go-github-run-token`/`worker-ci-key`；composite 拒引 secrets.*，只经 input 中转——droid-task.yml:640 注记在案）；`actions/branch-cleanup`（inputs `dispatch-token`/`linear-api-key`，branch-cleanup.yml:146,150 传入）。

**SNAKE-CONVERGENCE 现状**：本仓 caller 侧已全量 snake 单形态（hyphen 变体零残留）；仓库历史（F3 台账口径「18 行蛇形」）与本矩阵实测 snake 行 17 行（8 dispatch_token＋3 factory_api_key＋2 go_github_run_token＋2 worker_ci_key＋1 linear_api_key＋1 evolution-scan 已计入）口径差 = 台账扫描面含 scripts/ 探针字面 2 行（livetruth_probes.py:601,606），非 workflow 消费。

## 5. 「运行时只发使用钥匙」现状结论

**结论：目标形态未达成（不成立），但差距可完全定位、且收敛路径清晰（§7）。**

成立面：
- 使用钥匙已单岗化：CCR_READER_TOKEN（registry 只读 basic auth，单消费者）与 LINEAR/GO_GITHUB_RUN/WORKER_CI（纯模型路由供给）、DROID_REVIEW_RESOLVE_PAT（休眠）全部无改能力岗。
- GITHUB_TOKEN 读面单岗化（INFRA-688）全面落地：40 处引用全部为读面/守卫面，写面均显式声明 job 级 permissions 并走 PAT 单源（board-sync/exception-catcher/sentinel 注记在案）。
- 零密钥范式已有样板：publish-pypi（OIDC）、qa（零 secrets）、setup-labels（零 secrets）。

不成立面（改能力钥匙现役于运行时位）：见 §6。

## 6. 例外清单——改能力钥匙现役线腿（本节即「运行时只发使用钥匙」的例外全账）

**真改能力岗（运行时动作本身能改仓/推进合并线）：**

| # | 线腿 | 钥匙 | 岗位动作 | 现役门 | 状态 |
|---|---|---|---|---|---|
| E1 | board-sync R2 直合腿（+补链 dispatch/update-branch/tick 直合） | MERGE_TOKEN（合并本体）；DISPATCH_TOKEN（autocard/tick dispatch 发单） | `gh pr merge --squash`＋update-branch 推送＋ruleset 投影判定 | BOARD_SYNC_ENABLED=enabled | **现役唯一合并器** |
| E2 | droid-frontdoor 铸单＋droid-task 执行体 | DISPATCH_TOKEN（传输/checkout/GH_TOKEN 面）＋DISPATCH_STAMP_KEY（铸/验）＋FACTORY_API_KEY（droid exec 认证） | repository_dispatch 铸单→HMAC 验单→checkout target repo→droid exec 改仓→回推 | 现役（frontdoor team actors=hdot123） | **现役施工线** |
| E3 | release-please 版线 | DISPATCH_TOKEN | Release PR 维护（action token）＋uv.lock relock 回推 | schedule+push(manifest)+dispatch | **现役** |
| E4 | auto-merge 家族合并线（caller+pipeline） | DISPATCH_TOKEN（经接口 dispatch_token 同值） | 三门绿判→merge/update-branch/评论/tag 面 | AUTO_MERGE_ENABLED unset | **停机**（形制在位，复电即活） |
| E5 | selfheal-bootstrap 销账直合腿 | MERGE_TOKEN | 队首 live 直合（一次 dispatch=至多一合） | 文件锁 on，仅手动 dispatch | **准现役** |

**E6 停机线腿的回退/双 token 位**（停机中，值在位即活）：merge-board、pr-queue-controller 的 `DISPATCH_TOKEN ‖ GITHUB_TOKEN` 回退形态——回退位把「PAT 面最大权限」留在停机形制里，复电评估时应一并裁（见 §7 决策项）。

**E7 停机线腿（形制在位）**：droid-review 全家（review/lead/watchdog/handlers）、evolution 三件（heartbeat/scan/governance）、exception-catcher——全部 vars/kill-switch 停机；消费行已全量登记于 §3，复电时按 §3 行级定性重验。

**E8 使用岗超配面（岗位=使用、钥匙=改能力值——「值面 > 岗面」清单）**：
以下线腿运行时只做读/立卡/清障/dispatch 岗，但持有的是 Contents RW＋PR RW＋Actions RW＋Issues RW 的 DISPATCH_TOKEN 全能值，违反最小权限配给：
- droid-frontdoor 读面五岗（triage@72/rate_seed@174/dup@289/账面@472,504——读评论/查在飞/落 reaction）
- exception-catcher 卡写面@108,130,616（issue 立卡/流转）
- runner-image-pin-sentinel 卡写面@59（漂移卡立/更/评）
- engine-consumer-audit 卡写面@53、actions-budget-guard 卡写面@73（两处带 `‖ github.token` 回退）
- branch-cleanup 清障面@146（删已合并分支+dispatch+Linear 销卡）
- droid-task 内部读面岗（linear_gate@298 读 Linear、inflight 满帽判读@342——同 job 内与 checkout/push 岗共用同值）
- board-sync dispatch 发单岗@1562,1564（tick 兜底 dispatch——发单本身可拉起施工线，边缘改能力，随 E1 一并收敛）

## 7. A3 呈裁材料——DISPATCH_TOKEN 权限面与多仓 pin 收敛 runbook 草案

> **状态：草案，待大哥裁。只成文不执行**（A3 既有裁定：本 mission 只盘不动；轮换/拆分/新发钥匙一律大哥现批）。本节零执行、零 secret 变更。

### 7.1 对象与权限面现状

- **本体**：fine-grained PAT（hdot123 账号）。权限面（装配盘点定谳，值面未实测——按纪律不取值验证）：**Contents RW＋Pull requests RW＋Actions RW＋Issues RW（＋Metadata R）**。能开的门覆盖：读全部代码、推分支、合并 PR、签发 release/tag 面、发 repository_dispatch、issue/卡全写面——即「一把钥匙=施工线全套改能力」。
- **多仓 pin 实测（2026-11-21，gh secret list 逐仓扫描）**：
  | 仓 | pin 在位 | 运行时消费 workflow |
  |---|---|---|
  | hdot123/infraro-core | ✓（本仓 11 名之一） | 9 个（§3 #1,2,3,5,7,12,13,19,20,24,25,26 中含 DISPATCH_TOKEN 行者：9 workflow 25 行直引+8 行蛇形接口） |
  | hdot123/memory | ✓（2026-10-13T06:45Z 更新） | 6 个（auto-merge / release-please / evolution-scan / evolution-heartbeat / branch-cleanup / release-and-dispatch，code search 实测） |
  | hdot123/infraro | ✓（2026-09-18T22:22Z，最老） | 2 个（auto-merge / branch-callback 清障 caller；其余为 templates 模板面非运行时） |
  | 其余 17 仓（逐仓扫描） | 零 pin | — |
- **1P 条目两代**（MCP 只读条目名）：`GitHub-PAT-dispatch-token-automerge`（vpwoong4ah，2026-10-13T06:39Z）与 `GitHub-PAT-dispatch-infraro-core`（zqedhjcjwm，2026-09-13T04:18Z）。**同值性未验证**（automerge 条目更新时刻与 memory 仓 pin 更新时刻同分钟级，高度疑似同代换值；验证须取值比对，属大哥授权面，见 7.4-R3）。
- **A2 分离后现状**：DISPATCH_TOKEN 不再承担验签（DISPATCH_STAMP_KEY 独立，2026-11-12）；但传输/checkout/合并/dispatch 全部仍在这一把上。

### 7.2 消费岗位分解（本仓 33 行引用 → 岗类）

| 岗类 | 行（§3 锚） | 该岗最低权限需求 | 现值权限 | 配比 |
|---|---|---|---|---|
| 读面（评论取数/在飞探测/预检/审计） | frontdoor 72,174,289；droid-task 342；merge-board 68,106；pr-queue 54；budget-guard 73；consumer-audit 53 | contents:read（或 GITHUB_TOKEN） | 全能 | 超配 |
| 卡写面（立卡/评论/👍👎/label） | frontdoor 472,504；exception-catcher 108,130,616；sentinel 59；budget-guard/consumer-audit 回退位；branch-cleanup Linear 面 | issues:write＋（reaction） | 全能 | 超配 |
| dispatch 发单面 | frontdoor 472（POST dispatches）；board-sync 1562,1564；branch-cleanup action 内 dispatch | actions:write（PAT） | 全能 | 超配（需 PAT 但无需 contents/merge） |
| checkout/push 面 | droid-task 198,522（checkout target/self）；release-please 72（relock push）；auto-merge-pipeline 854（update-branch） | contents:rw＋pull_requests:rw | 全能 | 岗/值相称（但与读面共用同值） |
| 合并面 | auto-merge-pipeline 1008（Run auto-merge）；board-sync 由 MERGE_TOKEN 承担不占 DISPATCH | pull_requests:write＋contents:write | 全能 | 相称（唯一应保留的改能力岗族） |
| 删分支/清障面 | branch-cleanup 146（composite action 内删已合并分支+dispatch） | contents:write（branches） | 全能 | 半超配 |

### 7.3 收敛目标形态（「运行时只发使用钥匙」的落地定义）

1. **DISPATCH_TOKEN 收缩为纯改能力钥匙**：只保留 checkout/push/merge 岗（E1/E2/E3/E4 合并线与施工执行体）；运行时「使用岗」（读/卡写/dispatch 发单）改走 per-run GITHUB_TOKEN 或新的最小使用钥匙。
2. **使用岗钥匙化**：dispatch 发单岗若 GITHUB_TOKEN 无法覆盖（repository_dispatch 必须 PAT），按需新发一把最小 PAT（仅 Actions RW，零 Contents）——**新发钥匙=大哥现批事项**。
3. **多仓 pin 收敛**：三仓三角色（本仓=合并/施工线；memory=引擎消费仓模板链；infraro=公开样板仓）权限需求不同，单值全能面应拆或至少按仓收窄授权范围。
4. **停机回退位清理**：merge-board/pr-queue 的 `‖ GITHUB_TOKEN` 回退与 budget-guard/consumer-audit 回退位，在复电评估时改为显式单源或显式降级，不留「静默 PAT 面」。

### 7.4 runbook 草案（R1–R6，裁准后按序执行）

- **R0 前置裁定（本节即决策单，待大哥裁）**：
  - ① 收敛路线裁 a/b/c（见下）；② 新发最小 dispatch 钥匙是否授权；③ 两代 1P 条目同值验证由谁执行（大哥亲手 / 授权 op CLI 会话取值指纹比对）；④ 旧代条目 revoke 时机。
- **R1 路线选项**（推荐 b）：
  - **a. 每仓独立 fine-grained PAT**：最小权限最彻底，但钥匙数×3、轮换面×3、台账面×3——运维面爆炸，不推荐。
  - **b. 单 PAT 收窄授权域＋岗位拆分**：DISPATCH_TOKEN 保留 Contents RW＋PR RW＋Actions RW＋Issues RW 但 **repository 授权域收敛到且仅到 3 仓**（org 内其他仓一律移除）；同时运行时使用岗逐步迁 GITHUB_TOKEN/新最小钥匙。改动最小、可分步验证。**推荐。**
  - **c. GitHub App 短令牌**（actions/create-github-app-token 按岗发短时 token）：权限面最干净、免轮换，但 12+ workflow 调用面改造+Fleet 级验证，属二阶段工程。可作为 target 形态登记，不本批执行。
- **R2 同值代际验证前置**（R3 执行前必须完成）：确认两代 1P 条目是否同值；异值则 memory/infraro 两仓 pin 的实际代际要先盘清（哪仓哪代），避免轮换打错靶。
- **R3 同值验证操作**（零值落盘口径）：任一会话经 1P 取两代值→各算 `sha256` 前 12 hex＋首 8 尾 4 指纹→比对后即焚；结果只记「同值/异值」进 key-ledger，不记指纹值。
- **R4 轮换序（裁 b 后）**：
  1. 新建最小面 PAT（或按 ①裁定的收窄面 PAT），1P 新条目登记；
  2. 逐仓 secret update（序：infraro-core → memory → infraro；每仓 update 后立即冒烟：`gh api /user` 认证面＋该仓一个只读 dispatch 链验证）；
  3. 本仓契约测试零改动须全绿（名字未变）：`tests/test_release_please_credential_guard.py`、`tests/test_droid_task_executor.py`、`tests/test_auto_merge_read_write_token_contract.py`、`tests/test_board_sync_workflow.py`、`tests/test_frontdoor_parse.py`、`tests/test_ci_structure_contract.py`（零引用守卫）；
  4. 观察窗 24h：board-sync 一轮直合＋release-please 一轮 schedule＋frontdoor 假单探针（探针仓）各过一遍；
  5. 旧 PAT revoke → 两代旧 1P 条目 archive → key-ledger append 回读证明。
- **R5 互斥窗**：轮换窗口避开 board-sync 合并在飞（dispatch 静默窗执行）；droid-task slot 排空（无 in-flight 施工单）后动手；release-please schedule 轮间隙动手。
- **R6 回滚**：旧 PAT 在 R4-4 观察窗全绿前不 revoke（保留即回滚路径）；任一仓冒烟失败即停批，回滚=旧值灌回该仓 secret（旧值在 revoke 前仍在 1P 在役条目）。

### 7.5 影响面与测试锚（轮换/收敛工单的回归面）

| 面 | 测试锚 |
|---|---|
| auto-merge 凭证链 | tests/test_auto_merge_workflow_contract.py（:447,455,755）、tests/test_auto_merge_read_write_token_contract.py（:193-203） |
| board-sync 双 token 分面 | tests/test_board_sync_workflow.py（:2295-2340,2580-2588,3179-3189,4132-4140） |
| droid-task cast-stamp/checkout | tests/test_droid_task_executor.py（:199-200,572-576,703-712,1111-1132）、tests/test_inflight_cap_gate.py（:3895-4057） |
| frontdoor 铸单 | tests/test_frontdoor_parse.py（:734,749-750） |
| release-please 凭证门 | tests/test_release_please_credential_guard.py（:56-73） |
| 零引用守卫（GATEWAY_GW_TOKEN 删除后） | tests/test_ci_structure_contract.py（:433——改名面同步点） |
| 演化链薄 caller | tests/test_evolution_scan_heartbeat_workflow.py（:89-94,131,389-396） |

### 7.6 明确不在本 runbook 的事

- 不执行任何 secret update/delete/revoke（zombie-revocations 授权面仅 GATEWAY_GW_TOKEN＋X-Release-Token 两笔，与本节无关）；
- 不动 BOARD_TOKEN/MERGE_TOKEN/DISPATCH_STAMP_KEY/FACTORY_API_KEY（A3 范围外；MERGE_TOKEN 1P 登记缺位补录属 key-registry 后续维护面）；
- 不新发任何钥匙（R0-② 裁前不动）。

## 8. 对账输出（本文件 ↔ grep 全量）

对账命令与机器输出落档：同目录 `key-separation-matrix-reconcile-2026-11-21.txt`。要点：

- workflow 全量：27 文件 ↔ 矩阵 27 行，一一对应零缺漏；
- grep 命中：110 行 = 109 真实引用（全量入 §3 矩阵）＋ 1 已列账误报（`secrets.sh` 贪名，redact_secrets.sh 字面）；
- per-key 族计数：DISPATCH 族 33（直引 25＋蛇形 8）／GITHUB_TOKEN 40／BOARD_TOKEN 6／MERGE_TOKEN 7／FACTORY 族 5（2+3）／GO_GITHUB 族 4（2+2）／WORKER 族 4（2+2）／LINEAR 族 4（3+1）／CCR_READER_TOKEN 2／DISPATCH_STAMP_KEY 3／DROID_REVIEW_RESOLVE_PAT 1／GATEWAY_GW_TOKEN 0（零消费僵尸，删除面=zombie-revocations）；合计 109；
- 孤儿名（grep 有而矩阵无）＝0；幽灵名（矩阵有而 grep 无）＝0。

## 9. 边界与遗留

- 值面零取：DISPATCH_TOKEN 实际授权域/细粒度权限未实测（取值验证属 R0-③ 大哥授权面）；「权限 Contents RW＋PR RW＋Actions RW＋Issues RW」采装配盘点定谳值。
- memory/infraro 两仓消费 workflow 名单采 code search 实测；逐行行级矩阵只覆盖本仓（多仓行级展开属 R4 轮换工单随批动作）。
- F4（zombie-revocations）执行 GATEWAY_GW_TOKEN 删除后，本矩阵 §8 的 per-key 计数不变（该名 0 消费）；key-ledger 留痕即可。
- 本文件不改任何运行面；§7 全部条目为呈裁草案。
