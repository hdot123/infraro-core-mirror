# VAL-P8-KNIFE-QUEUE · 刀位清单落档（精准批范围外项逐项标注归属）

**裁定框架（大哥三裁 2026-11-07 夜）**：①精准批=H 全修+T1/T3/T5 根治+M 级影响面实件（M1/M2/M3/M5/M6/M7/M8/M9/M15/M17/M24），其余归刀位；②删除缓行：M4 只加锁+标注退役，删除清单呈报后再裁；M10 handlers 零触碰（消费仓 tag pin 调用）；③不清零不虚结，每项有下文指针。

**本档口径**：每项给（病单锚→归属→下文指针）。锚行号 = 2026-11-08 批4 分支（origin/main 3de1d9d + 批4 diff）实测；#572/#573 已合入 main，#574/#575 OPEN 待直合腿自愈（#570 未愈），其内容锚以 PR 分支为准并注明。

---

## 0. 本批（批4）已落三件

| 件 | 状态 | 指针 |
|---|---|---|
| M15 argv 零 token | ✅ 修毕（rg 断言全文件达成） | validation/P8/M15/README.md + 仓内 evidence/p8/batch4-adjudication/ |
| M17 发布门定谳 | ✅ 定谳（F-04 勘误侧为真）+ append-only 勘误落 release-announce + 补门呈裁材料包就绪 | validation/P8/M17/README.md（§呈大哥裁三选项，零预写结论） |
| M4 死代码 | ✅ 加锁+标注退役；删除清单呈报 | validation/P8/M4/README.md（四片删除面+连带裁点，待大哥裁） |

---

## 1. M 级未批项（逐项归属）

### M10 · droid-review-watchdog-handlers 双轨分叉 —— **标注不动（大哥裁定）**

- 锚：`.github/workflows/droid-review-watchdog-handlers.yml`（reusable，无独立触发面）；分叉三点=cancelled-tip 全量 rerun 等 handlers 版缺的三项。
- 现状：本仓零活 caller（rg 实证 workflows/ 内零引用；唯一 caller 形态=消费仓 tag pin 调用旧版）。
- **归属：标注不动。** 本仓零动作——改 handlers=消费仓 tag pin 面静默漂移的反面；消费仓升级走各自仓的 release-gateway/tag-pin 收敛流程。
- 下文指针：消费仓清单以本仓 engine-consumer-audit 的 audit-baseline 分层为准；handlers 与 watchdog 的再收敛（若消费仓全体升级到新版）归 T2 收敛批（见 §4 形态②条目）。

### M11 · droid-review workflow_dispatch 绕过全部 preflight —— 刀位（审查线重开批）

- 锚：droid-review.yml:53（dispatch 触发）、:228（dispatch 分支仅校验 pr_number 后放行）。
- 归属：审查线重开窗（D8）同批处置——重开本就要动 vars/锁面（反直觉变量名改名建议同窗，批3 呈报面），M11 的 preflight 补门与重开验收清单一并做。
- 下文指针：批3 VAL-P8-T1 锁清单（droid-review 已加 DROID_REVIEW_ENABLED 文件锁，#575）；重开批=刀位，不在本 mission 施工。

### M12 · should_publish 平凡判定 —— 刀位（review 聚合面批）

- 锚：actions/droid-review-aggregate/action.yml:40-55（只判 lead 结果非 success/skipped 即红，其余无条件 true）。
- 归属：review 聚合面刀位（与 M25 同文件域）。修法方向=「validator 真验过」与「整段合法跳过」两态显式分流。
- 下文指针：VAL 面已有 docs-only=false 分流契约（tests/test_droid_review_aggregate_action.py:233）；刀位开工时以该测试文件为锚扩两态。

### M13 · auto-merge-pipeline 判定全内嵌+双载体字节同步+fail-open 两处 —— 刀位（老三件退役评估批）

- 锚：auto-merge-pipeline.yml:37（heredoc 内联）、:196（取数失败视最旧 fail-open）、:451（与 src/infra_core/shell/auto_merge_triage.sh 逐字节同步注释）。
- 现状：随壳 Disabled 中（页面+批3 AUTO_MERGE_ENABLED 文件锁 #575 双因子）。
- 归属：退役评估记名项——老三件退役裁定时整壳处置（triage heredoc 与 shell 脚本字节同步面随壳消失），不单独投资收敛。
- 下文指针：老三件退役裁定=大哥刀位（与「反直觉变量名改名」同属系统面收尾批）；fail-open 两处若壳存活超退役窗口则升级为 T5 第二批记名。

### M14 · branch-cleanup 实权在钉版 composite action 内部 —— 调查项 → 刀位

- 锚：branch-cleanup.yml:142（actions/branch-cleanup@c1839f2f…）。
- 归属：先调查后施工——钉版 action 内部实现未核（病单未核清单原项）：删除范围/保护名单/age 参数行为逐项核后，产出「pin bump 流程+漂移审查面」方案。
- 下文指针：调查项清单见 §6.5；调查产出归 branch-cleanup 刀位（含批1 M5 同型轻例已修的核验回读——job permissions 已全 read，#572）。

### M16 · publish-pypi 无 tag↔包版本一致性校验 —— 刀位（发布面批，与 M17 裁定联动）

- 锚：publish-pypi.yml 全文件（构建按 pyproject 版本出包，触发按 v* tag，零对账点）。
- 归属：发布面刀位。修法方向=发布步前对账（git tag v$VERSION == pyproject version，不等即红）。
- 下文指针：与 M17 补门裁定联动——若大哥裁「补门」，M16 对账与门同批上；裁「不补门」则 M16 单独小刀（对账是对 M17 风险面的部分补偿）。

### M18 · engine-consumer-audit 逐文件拉取失败被吞 —— 刀位（audit 面批）

- 锚：engine-consumer-audit.yml:174（`"repos/${full}/contents/${path}" 2>/dev/null || true`——失败即空 body 记 0 refs，与真干净仓不可区分）。
- 归属：audit 面刀位（与 M19 同批——同文件同判定域）。修法方向=拉取失败记覆盖缺口（同文件变量面/树面先例）。
- 下文指针：M19 条目（同文件）；契约面=「拉取全失败的仓 ≠ 真干净的仓」报告可区分断言。

### M19 · consumer-audit 授权判定 grep 错误文本判 404 —— 刀位（audit 面批）

- 锚：engine-consumer-audit.yml:138-150（`grep -q "404"` 错误文本；非 404 读错误=unknown 分支）。
- 归属：audit 面刀位（与 M18 同批）。修法方向=看 HTTP 状态码而非字符串匹配。
- 下文指针：同 M18。

### M20 · evolution-governance 受保护路径清单双写 —— 刀位（T2 收敛批实例）

- 锚：evolution-governance.yml:13（trigger paths）与 :45（protected-patterns 参数）——同一清单两份逐字拷贝。
- 现状：防漂移只靠一份契约测试（存在已证、断言未核——病单 T2 原述）。
- 归属：T2 判定治理收敛批（形态③→形态① 迁移实例）。修法方向=清单单源化（yml 内单点定义+第二处引用或契约锁双写逐字一致断言升级）。
- 下文指针：§4 T2 路线；契约测试断言核（「存在已证、断言未核」的后半）入该刀位开工前置。

### M21 · evolution-scan provenance 强校验只对 SHA ref 生效 —— 刀位（进化链批）

- 锚：evolution-scan.yml:124（`::warning::non-SHA engine ref`——tag/branch 比对整段跳过仅 warning）。
- 归属：进化链刀位（与 M22 同批）。修法方向=非 SHA ref 一律红或强制解析到 SHA 再校验。
- 下文指针：M22；进化链两件当前=直触腿文件锁停位（EVOLUTION_SCAN/HEARTBEAT_ENABLED #575）、消费仓 caller 腿放行——修 M21/M22 时勿破 reusable 腿语义（M10 红线同源）。

### M22 · heartbeat 冷却标记带 ref 条件，消费仓非 main 调用时节流失效 —— 刀位（进化链批）

- 锚：evolution-heartbeat.yml:217（`if: github.ref == 'refs/heads/main'`——reusable 语境下 ref 是 caller 的）。
- 归属：进化链刀位（与 M21 同批）。修法方向=去 ref 条件或改 GitHub_OUTPUT 条件化（冷却标记跨 caller 语义明确化）。
- 下文指针：同 M21。

### M23 · actions-budget-guard 告警力边界 + 计费缺口 —— **计费面已修（#575）**；拦截力=刀位（大哥业务裁）

- 锚：actions-budget-guard.yml:11-12（头注 fail-open 自述）、:191（报告面）。
- 已修面：计费拉取失败改记缺口（-1 哨兵/gap 列/UNDER-ESTIMATED 注记/27→25 分母）——批3 T5 落地，PR #575（OPEN 等直合腿）。
- 未修面：「名为 guard 只有告警力（超限唯一动作=开/追加 Issue，无拦截调用）」——升级为拦截属业务取舍（会拦自建 runner 上一切 run），呈大哥裁。
- 下文指针：批3 VAL-P8-T5（已修面）；拦截力裁定材料随本档移交（大哥裁后若准，另起小批加拦截面）。

### M25 · droid-review auto-resolve PAT 权限面与用途不成比例且失效静默 —— 刀位（审查线重开批）

- 锚：droid-review.yml:531/559-581（fine-grained PAT Contents: write 仅用于 resolveReviewThread mutation；失败 warning+exit 0）。
- 归属：审查线重开批（与 M11 同窗）：PAT 权限收窄可行性（mutation 是否可降权）+ 失效可见化（warning→显红面）与重开验收清单一并做。
- 下文指针：M11；审查线重开（D8）。

---

## 2. 低项摘编（按文件分组，逐项归属）

**已修毕（防重复记刀）**：
- branch-cleanup「GITHUB_TOKEN write 无消费面」→ **已修**：批1 M5 同批全 read（#572，指针 VAL-P8-M5）。
- setup-labels「默认标签集播种 merge-queue/cooldown」→ **已修**：批2 M9 零播种（#573，指针 VAL-P8-M9）。
- budget-guard「仓数 27/25/27 三处不一致」→ **修复在 #575**（批3 T5 分母 25 化；OPEN 等直合腿）。

**droid-task**（执行器面刀位，域主=M4 删除裁定）：
- payload.repo 不与本仓相等校验（靠 PAT 单仓绑定兜底）→ 刀位（与 M4 删除裁定同批顺带，加相等校验一行）。
- slot-release checkout token 回退面（`|| github.token` 仅 Dependabot 生效面——:783 注释已明）→ 刀位（收窄评估）。
- droid 二进制 host-first 与 autofix 拒收预装策略相反、版本地板只告警 → 刀位（策略统一批，与 autofix 项同表）。
- 执行器自身无 vars 总闸 → 刀位（T1 锁面第二批——34 件表外的补锁评估）。

**droid-frontdoor**（前门面刀位，红线：六道闸本体过关项不破）：
- G1/G2 内嵌 bash 测试覆盖未核正文 → 调查项 → 刀位（前门面批）。
- RATE 种子把任何人留的 👍 计入作者计数 → 刀位（前门面批）。
- Triage 预筛只查正文首 8KB、超长正文漏放命令 → 刀位（前门面批）。
- 下文指针：三件共用「前门面批」刀位；开工前必读 VAL-P8-M3/M24（批1）与本红线。

**droid-autofix**（autofix 面刀位）：
- 模型与端点写死 yml（qwen3.7-plus+dashscope URL，:323/:325/:334）→ 刀位（与「只写路由名」口径对齐批）。
- 安装走未钉版远程脚本（mtime 断言缓解）→ 刀位（钉版化）。
- 手动 dispatch 回退可能取到成功 run → 刀位。
- notify 过滤靠写死 job 名 → 刀位。
- 下文指针：droid 二进制策略统一（droid-task 项）与模型口径两件可并批。

**ci**（CI 面刀位）：
- notify 头注与同文件裁定打架 → 调查项（打架点未核正文——头注「status 判定只取 ci-ok/gate-tests advisory 恒 success」vs 同文件拆门/零标签门段的候选冲突待核）→ 刀位（T4 注释批，见 §5.1）。
- advisory 工具未钉版现装 → 刀位（钉版批）。
- shellcheck 下载无校验和且与 runner-tools.toml 双写 → 刀位（钉版批+T2 双写面）。
- 多 job 为 upload-artifact 过授 actions:write（qa 同型两处）→ 刀位（permissions 收权批，与 qa 同表）。

**quality-gate**：
- 本 workflow 无 vars 开关（定位观察）→ 刀位（T1 锁面第二批评估——QG 是 CI 必跑活件，加锁需「默认不设不跑」形态与 CI 依赖面推演，非顺手件）。

**qa**（CI 面刀位）：
- full-regression 不进 qa-ok needs、夜间全量红无消费面 → 刀位（聚合面批）。
- 覆盖率阈值 45 三处写死 → 刀位（与 ramp-up 契约面一并单源化）。

**droid-review**（审查面刀位，与 M11/M25 同窗）：
- 聚合下载 attempt 无关 pattern 靠脚本去重兜底 → 刀位（审查线重开批）。
- 单 PR 累计审查次数无总量闸 → 刀位（审查线重开批）。

**droid-review-lead**（审查面刀位）：
- 授权判定脚本五载体内联拷贝（T2 例）→ §4 形态②收敆实例。
- step 文案写死模型名与实物脱节 → 刀位（T4 注释批）。
- review_model 取值在本文件不可见（未核）→ 调查项 → 审查面刀位。

**watchdog**（watchdog 面刀位）：
- 文件头计数过时（职责清单缺 cancel-on-pr-closed 一节）→ 刀位（T4 注释批，见 §5.3）。
- dry-run 计数器落 runner 本地 /tmp 跨 run 漂移（:322）→ 刀位（watchdog 面批）。

**handlers**：
- 无 concurrency 声明、失败形态不可分 → **随 M10 标注不动**（消费仓 tag pin 面；两低项与 M10 分叉同域，改即破 pin 契约——归消费仓升级流程）。

**setup-labels**：
- 顶层 permissions 直接 issues:write 破基线惯例 → 刀位（permissions 收权批，与 ci/qa 同表）。
- labels_json 直插模板串注入面（caller 可信、低）→ 刀位（同批顺带加固）。

**gate2**：
- 名为「门2」实为 advisory 不阻断（名实之差）；判定全在脚本内未核 → 调查项（脚本正文）→ 刀位（gate2 面批：改名或升级二选一裁）。

**evolution-scan / heartbeat / governance / consumer-audit**（进化与审计面刀位）：
- scan：跨仓匿名克隆遇本仓转 PRIVATE 必失败（红、可见）；标签创建 `|| true` 吞错 → 刀位（进化链批，与 M21/M22 同批）。
- heartbeat：restore-keys 优先级注释级契约无测试锁 → 刀位（进化链批）。
- governance：cancel-in-progress 取舍观察；owner-login 硬编码 → 刀位（governance 面批）。
- consumer-audit：判定全内嵌 bash 无 py 载体（T2 形态③）；无 vars 开关、扫描规模线性涨；告警幂等靠标题子串；OWNER/仓名/标签硬编码一批 → 刀位（audit 面批，M18/M19 同批主体——判定本体 py 化即 T2 形态③迁移实例）。

**publish-pypi**（发布面刀位，与 M16 同批）：
- 发布 job 持 actions:write 与最高价值身份不成比例 → 刀位（发布面批：收权评估，upload-artifact 诊断面依赖在案需推演）。
- attestations 关闭（已知推迟项）→ 独立任务记名（文件内注释已自述「恢复需先验证 OIDC claims 链路」）。
- dispatch 无 inputs/ref 校验声明（靠 environment 策略兜底）→ 刀位（与 M16 对账面同批）。

**release-announce**（发布面刀位）：
- 失败全静默绿（fire-and-forget 设计自述）→ 刀位（发布面批：告警面评估，PostHog 事件面已在）。
- prerelease 不过滤 → 刀位（同批）。
- PostHog 上报 JSON 字符串直插与主 payload jq 纪律不一致 → 刀位（同批，jq 化收口）。

**release-please**（发布面刀位）：
- 顶层 contents/pull-requests write 破本组基线（单 job、影响有限）→ 刀位（permissions 收权批）。
- relock 取首个 pending PR 无二次断言 → 刀位（发布面批）。
- 人机竞态无防护 → 刀位（同批）。
- 无 kill switch → 刀位（T1 锁面第二批——发布面编排件锁评估；批3 呈报面已记名该件锁缺位归批4 KNIFE-QUEUE 承载，即本条）。
- 分支名/bot 身份硬编码 → 刀位（同批顺带）。
- 现状：UI Disabled（普查）——启用须先过上述锁评估刀位。

**merge-board / pr-queue-controller**（老三件退役评估批，与 M13 同批）：
- merge-board：GH_TOKEN 回退式选择与文件头正解（BOARD_TOKEN）的选源在脚本内未核 → 随退役评估批（壳删则项消）。
- pr-queue-controller：PR_QUEUE_DRY_RUN 默认真跑；判定本体脚本内未读 → 随退役评估批。
- 现状：两件页面 Disable+文件锁（MERGE_BOARD_ENABLED 关位/PR_QUEUE_KILL_SWITCH enabled——批0 翻值）双因子停位。

**infra-watch**（infra-watch 面刀位）：
- 巡查 job 共用 classic PAT（repo+workflow scope）——收权单明确对象 → 刀位（凭证收权批）。
- 两仓名三处逐字重复、冷却 30min 写死 → 刀位（T2 双写面+参数化批）。

---

## 3. T 级未批项

### T2 · 判定治理三形态收敛路线（路线呈大哥裁，本档为路线档）

- 三形态现状（病单原述+批2/3 复核）：①py 单源+契约测试（board-sync R1、QG judge——目标形态）；②多载体字节同步（auto-merge triage↔shell 脚本、watchdog↔handlers、branch-cleanup 授权门四载体、review 授权门五载体——靠契约测试防漂移）；③纯内嵌无测（governance 路径清单=evolution-governance.yml:13/:45、consumer-audit ~200 行 bash 判定本体）。
- **收敛路线（三步，呈大哥裁）**：
  1. 活件优先、退役件不投资：watchdog↔handlers 与 review 授权门五载体先收敛（活件）；auto-merge triage/branch-cleanup 随老三件退役批整壳处置，不单独投资（M13 同指针）。
  2. 形态③先补测后迁移：consumer-audit 判定本体 py 化（M18/M19 audit 面批主体）；governance 路径清单单源化（M20）。
  3. 每次收敛走「新单源上线→契约锁→老载体删」三步，禁一次性替换；迁移期间双载体契约测试保持必跑（CI 必跑集合核=§6.3 调查项前置）。
- 下文指针：各实例刀位=M10（§1）、M13（§1）、M19/M18+consumer-audit（§1/§2）、M20（§1）、review 授权门五载体（droid-review-lead §2）、branch-cleanup 四载体（M14 §1）；M10 收敛前提=消费仓全体升级（不动前提见 §1 M10）。

### T4 · 注释清理清单（T4 批收口）

| # | 注释面 | 锚 | 状态/归属 |
|---|---|---|---|
| 1 | ci.yml notify 头注与同文件裁定打架 | ci.yml:666-690（打架点待核） | 调查项 → T4 批（先核打架点再修注） |
| 2 | release-announce vs release-please 审批门互斥 | release-announce.yml:20-24 / release-please.yml:30-35 | ✅ 本批修（M17 定谳勘误，指针 VAL-P8-M17） |
| 3 | watchdog 文件头计数过时 | droid-review-watchdog.yml 头注职责 1-4 清单（缺 cancel-on-pr-closed 一节；#575 合入后锁面表述亦须跟） | 刀位 → T4 批 |
| 4 | budget-guard 仓数三处不一致（27/25/27） | actions-budget-guard.yml:1/:80-81/:135/:191 | 修复在 #575（批3 T5），OPEN 等直合腿 |
| 5 | droid-task 文件头 Outbox 现行兜底说法（H1 一半） | droid-task.yml 文件头 P8-H1 更正段 | ✅ 已修（批1 #572，指针 VAL-P8-H1） |
| 6 | droid-review-lead step 文案写死模型名与实物脱节 | droid-review-lead.yml（step 文案） | 刀位 → T4 批 |
| 7 | M17 勘误后的 release-announce/publish-pypi/release-please 三文件注释同步复核 | 三文件 environment 注释段 | T4 批收口时全读一遍（本批已修 announce 侧） |

---

## 4. 病单「未核清单」残留桶（逐项：调查项 / 刀位 / 明确排除+依据）

1. **production environment 真实 protection rules** → ✅ 本批定谳（VAL-P8-M17：仅 branch_policy，无 reviewer/timer）。
2. **人类 PR 改 judge 文件的 CODEOWNERS/评审面** → ✅ 批2 M6 已核（require_code_owner_review=false=路由提示非强制门，防护由 main 同源结构性达成，指针 VAL-P8-M6）；残余「judge 文件是否入 CODEOWNERS 强制面」→ 刀位（M6 后续，review 面批）。
3. **多载体字节一致性逐字比对 + 相关契约测试是否在 CI 必跑集合** → 调查项 → T2 收敛批前置（比对对象=review 授权门五载体/watchdog↔handlers/branch-cleanup 四载体；CI 必跑集合核=qa.yml 聚合面读数）。
4. **各 tests/ 测试正文** → 持续调查面（M9 验收口径=存在性+文件头对应；正文级核随各刀位开工前置走，不设独立刀位）。
5. **钉版 action 内部实现（branch-cleanup @c1839f2f、actions/auto-merge）与 scripts/（merge_board.sh、pr_queue_controller.sh、droid_absence_sentinel.sh 除豁免段、substrate gate2 脚本、engine 引擎模块内部判定）** → 调查项桶：branch-cleanup→M14；auto-merge→M13/退役评估批；merge_board/pr_queue 脚本→老三件退役评估批；gate2→§2 gate2 条；engine 模块→进化链批（M21/M22 同域）。
6. **三个残名 workflow 的删除提交（Check Runner IP / H0 Diag Probe / M6 Gate Probe）** → 明确排除+依据：全仓（含归档区）零文件残留（对抗复核实证），只读工具面无删除史可直证；名单面残名属 GitHub Actions 平台展示残留，仓侧无删除动作可做——**呈大哥裁**是否向平台面（Settings→Actions 名单清理）处理或接受现状。
7. **watchdog absence-sentinel 运行记录面（是否已给 open PR 写过红 check）** → 调查项 → 刀位（审查线重开前的运行记录审计；新产出面已为零——批0 翻值+批3 T5 门控停位，存量 run 记录核归该刀位）。

---

## 5. 本档移交面（呈大哥裁三项）

1. **M4 删除清单**（validation/P8/M4/README.md §删除清单+连带裁点：P8-M3 聚合步连带、测试面连带）。
2. **M17 发布门缺位**（validation/P8/M17/README.md §呈大哥裁：A 不补门 / B 加 required reviewer / C 仅手动发布保留）。
3. **M23 budget-guard 拦截力 + T2 收敛路线 + 残名 workflow 平台面清理**（本档 §1 M23 / §4 T2 / §6.6——三项均为「是否做」级业务裁）。

零预写裁定结论（出处链纪律：worker 无 AskUser 通道，材料包移交 orchestrator 代呈，library/provenance-discipline.md 规矩 2）。
