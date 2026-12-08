# 第六步收档主件（step6-u-closeout · 01 号件 · 2026-11-28 定稿）

- date: 2026-11-28T04:0x-05:2xZ（定稿采集窗口，UTC；U-6/#887/CI 终帧按窗口时点实读，锚回填帧随本批）
- 基线锚：main@`5d1ae25`（第五步收档后 HEAD，PR #869 squash）
- R-29(b) 落地锚：main@`09a82fb`（`09a82fb8fd1acf8de116daff08be76c5646ebaf3`＝PR #870 squash merge commit，2026-11-27T03:51:49Z MERGED）
- 复验判定锚：main@`9d468cb`（PR #886 squash merge commit，2026-11-27T18:02:20Z MERGED；06 号件判定重跑窗口 tip）
- U-1 落地帧：PR #887 MERGED 2026-11-27T21:21:27Z，mergeCommit `8c46574`（`8c46574dbbe1469faab892045788f9465aa5fbbb`，squash；定稿时点 OPEN 在途态已按实回填）＋冲突解决批三 commit（17a9270/2f72255/62b574a）随该 squash 携带
- **固定提交锚（已回填）：main@`f1d11b5`（`f1d11b5796ace6f53171f9af9a66bc963944f39f`＝收档 PR #889 的 squash merge commit，2026-11-27T21:43:13Z MERGED）**——合并前本字段显式未闭合（不预写占位假锚）；合并后由回填 PR 写入本字段与 00-index（第五阶段 #865→#866 同款合并帧回填机制）。锚口径＝「锚帧冻结＋后续勘误轨迹在案」（step5 01 号件头部勘误同款）：锚 `f1d11b5` 冻结收档时点帧，其后的勘误按 dated 注追加，历史档只加注不改写。

本件为第六步收档主件定稿：断言计数按实数（§0 旧账并列＋§1 本 mission 新账）、总判读（§3）、
U-1..U-9 逐项终态（§4）、附项处置（§5）、门禁与历史档终局验证帧（§6）、复核入口（§7）。
施工线 1（R-29(b)）全记录见 §A（定稿前已落节内容原样保留）。

---

## 0. 对账基线（step5 旧账并列留痕——禁止「27/27」「全部完成」表述）

第五步收档（step5 closeout/01 号件 §3，main@`f30857a` 锚）终态＝**断言面 27 条中 25 条已验证＋
2 条显式未闭合（VAL-M4-004 权限分离 CI 执法面／VAL-M4-007 CI 追溯与执行门面）**，带显式未闭合
清单与剩余风险清单收档，不宣布全面完成。两项未闭合的处置通道即本 mission 的施工线：

| step5 旧账（未闭合两项） | 未闭合缺口原文（step5 01 号件 §2 摘录） | 本 mission 处置 | 新判定 |
|---|---|---|---|
| VAL-M4-004 权限分离有效 | CLI 拦截面已验证；CI 面缺口＝NEW-1（governance workflow 停用）/NEW-2（`--changes` 判词未接 CI）/NEW-3（登记面不在保护面）——处置归 U-2/U-3/U-4 | 三件施工＋执法验证（04/05 号件＋#875/#883 合入帧）＋新锚断言集重跑（06 号件） | **已验证（翻绿）**——06 号件 §3 |
| VAL-M4-007 CI 追溯与三态收口 | (a) 契约三门 vs 实执法两门＝用户裁定面（R-29）；(b) droid-review 面显式停用 | R-29(b) 契约口径正式修订为两门（#870）；(b) 面随两门口径归位（droid-review 重开另行立线，非缺口） | **已验证（翻绿，按两门新口径）**——06 号件 §4 |

其余 25 条旧账（VAL-M1/M2/M3/M4-001..008/CROSS）**原样并列留痕，判定不变，历史档零回写**
（零改写验证帧见 §6）。step5 的 25 条已验证明细见 step5 closeout/01 号件 §2 全表（本件不重抄，
引注为凭）；step5 A-G 七面计分句（5 of 7，E/G 显式未闭合）随其两行在本 mission 翻绿而更新为
按表实数 **7 of 7（E/G 的未闭合缺口归位）**——该更新只落本件与 00-index，不改写 step5 档面。

**N1 PAT 事项分离落字（dated note，2026-11-28 收尾批）**：M2 scrutiny N1（worker-transcripts.jsonl
raw PAT 静置，mission 侧转录面）与仓面纪律是两个不同层面，分别落字——**转录面：泄漏曾发生**
（1password-connect 读出的 secret 值经录制的 tool 参数落地转录件，2026-11-27 编排器净洗处置：
2 处值替换 [REDACTED-PAT]、正则复核零残留、文件 mode 0600，旧 fine-grained PAT 经用户确认已
吊销——progress_log 2026-11-27T18:57:10Z 在案）；**仓面：零泄漏全程维持**（evidence commits
9311bd4/2ee663a/83c9cea、handoff JSON、PR 评论与 commit message、打印输出面正则零命中，CI 日志
面 GitHub 原生掩码 ***）。GOV-003 契约的 PAT 条款（不落仓/不入 commit/不打印）在 HEAD 成立；
「PAT 纪律未破」类总括表述以本分离落字为准（总括≠转录面无害）。传导防治条款（secret 值禁经
录制的 tool 参数/结果传递）已落 mission AGENTS.md（2026-11-28 用户裁定，同批）。

**计数纪律申明：本 mission 不产生「27/27」或「全部完成」表述。** 账面对齐方式＝step5 27 项旧账
（25+2）与本 mission 21 项 VAL-S6 断言（§1）两本账并列；旧账两项未闭合经新证据链翻绿（判定
记录 06 号件），新账按实数登记（含本收档件自身落位前后的在途态）。「全部完成」表述禁用：
droid-review 重开另行立线（闸1 裁定）、U-6 用户关单待定（§4）、触发∩保护面差异待编排器裁度
（04 号件 §7）等如实携带项在案。

## 1. 本 mission 断言账（VAL-S6 21 项，按实数）

**§1 dated erratum（2026-11-28 收尾批，M3 user-testing r1 判定落账后补记）**：本表落笔时点
validation-state.json 处于 13 passed／8 pending 的在途快照，§1 与 §3 计分当时是**预测口径**
（非实况）。M3 user-testing r1 实跑判定（锚 `20e35c5`）：**21 项中 17 passed／4 failed**
（failed＝U1-002 漂移残留／M4-007 字面口径／CLOSEOUT-001 预测标实数／CLOSEOUT-002 卡面表述，
均已裁定处置并落字——U1-002 轨迹注与散文更正随 2026-11-28 收尾批落地、M4-007 归因口径
用户裁定翻绿（契约 dated 注在 validation-contract.md）、CLOSEOUT-001/002 更正即本批本件）。
本表三态列保留原落笔文本不改写（锚帧冻结口径）；下表各行「(实况复验)」dated 注为收尾批补记。
step4 只读口径裁定登记（编排器 2026-11-27T18:57Z）：`evidence/step4-api-wall/`「只读」指
叙事与裁定冻结；**门禁强制的锚重渲染在 handoff 显式申报下允许**（476f3ed＝#875 的两文件
delta 已申报获准——governance.py :51→:54 行锚位移，生成表/生成器机械再生成）；更严冻结集
＝step5 closeout 12 件字节不可动。该裁定文本原以「获批施工面」指称（本件 §6.2、06 号件 §5），
本行补登记裁定语义全文——CROSS-003 判定依赖此裁定存续（用户 2026-11-28 问卷实质确认延续）。

三态口径沿用：**passed＝证据在树且实跑可复算／显式未闭合＝缺口如实登记、去向明确／失败不得虚称闭合**。
判定依据：validation-state.json（validatedHead＋flowReport 在档）＋对应号件。

| 断言 | 三态 | 依据 |
|---|---|---|
| VAL-S6-GATES-001 契约载体两门化 | passed | 三载体 required_gates 恰两门零 droid-review 成员；字节孪生 sha256 同值（21586B/387L，cmp 同源）；TestInlineTriageParity 绿；squash 09a82fb（#870） |
| VAL-S6-GATES-002 测试锚同步两门 | passed | THREE_GATES→TWO_GATES＋F8 双保险两处＋board-sync 叙事两门终态；排除面 13/13 路径基线以来字节零变更；focus-r29-gates 598 passed |
| VAL-S6-GATES-003 PR 红线与合并帧 | passed | #870 MERGED 03:51:49Z、mergeCommit 09a82fb 单亲 squash；head 37/37 全绿＋required 两门真 success；合并机制＝用户授权一次性直合并（ruleset 真绿满足，零 --admin 有实证帧） |
| VAL-S6-PR851-001 #851 绿帧合入 | passed | #851 MERGED 06:06:02Z cd9371d；BEHIND 自愈腿 update-branch；新帧 38/38；auto-merge wr run 45949566759 合并通道（03 号件勘误归因）；合并后三件事完成帧齐（02 号件） |
| VAL-S6-U8-001 U-8 变量回读 | passed | 全量分页 26/26 零该变量＋单变量 GET 404；单页截断陷阱帧在案；终态登记 03 号件 |
| VAL-S6-GOV-001 U-4 保护面四处同步 | passed | 三新模式 12×1 在 HEAD；字节孪生 sha256 双侧同值；触发面 block 字节同基线；squash 476f3ed（#875）；focus-governance 35 passed（超集差异＝actions/** 既有设计，documented） |
| VAL-S6-GOV-002 双因子在役回读 | passed | workflow id 356707926 state=active＋EVOLUTION_GOVERNANCE_ENABLED=enabled（26/26 全量帧）；job 实跑非 skip（run 46030118241 在案） |
| VAL-S6-GOV-003 非 owner 拦截红帧 | passed | #880/#881 非 owner 本人创建 → governance check-run conclusion=failure 双红帧（13:57:25Z/14:22:31Z）→ owner 关闭清分支；PAT 零留痕；#877 对照帧证 author 判定变量 |
| VAL-S6-GOV-004 本地判定器红帧 | passed | 非 owner＋三保护路径 exit 1（U-4 新模式两路径由扩展面拦）；owner 对照 exit 0；fail-closed 腿齐 |
| VAL-S6-CHG-001 CI 步接线 | passed | guards job PR-only 步（ci.yml:439-458）；body 经 gh --json 变量防注入；恰 1 full-repo＋1 changes；陈旧注释清零；focus-ci-wiring 35 passed |
| VAL-S6-CHG-002 判词触发红帧 | passed | #884（draft，无声明混合变更集）→ guards 步 failure（RED mixed-registry-change＋exit 1，attempt 1/2/3 同判词，干净首帧 job 140637554125）；关闭不合入 |
| VAL-S6-CHG-003 声明通道绿帧对照 | passed | #883 自身带声明混合变更集 → 同步 NOTE＋violations=0＋clean（run 46030123454）；本地 CLI 声明行双态对照腿齐 |
| VAL-S6-U1-001 engineConsumer 重登记 | passed | 宿主新行（备份 SHA-256 同帧）；计数锁 0→1 三处＋8 断言翻转＋超登记对称用例（39 passed）；散文 :161/:405/:492 对平；T3-04 真机 PASS＝1 消费者（07 号件；#887 MERGED 21:21:27Z `8c46574`，回填批回填帧） |
| VAL-S6-U1-002 计数锁全仓对平 | passed | rg 全仓计数锁点扫描零漂移（07 号件 §4 全帧）；count-locks 补差集 245 passed（07 号件）〔(实况复验) dated 注 2026-11-28：user-testing r1 判 failed——可执行锁面已对平，但 :495/:539 三消费者旧口径散文＋两 TOML「3→0」轨迹注未带后续 0→1 注记构成残留（:495/:539 与 TOML 均不含计数 token，rg 词面扫描盲区）；更正随 2026-11-28 收尾批落地〕 |
| VAL-S6-M4-004 复验归位 | passed | 三件齐备＋四命令全绿＋双面红帧证据链（04/05 号件）→ 翻绿（06 号件 §3；NEW-1/2/3 逐项闭合） |
| VAL-S6-M4-007 复验归位 | passed | 两门口径落地＋断言集全绿＋13 支合并链 CI 追溯表（11 success＋2 stale-actions 修复首帧归因齐）→ 按两门新口径翻绿（06 号件 §4）〔(实况复验) dated 注 2026-11-28：user-testing r1 按契约字面「run 帧全 success」判 failed（链实为 17 PR，2 支 mergeCommit push run 首帧红＝两段式 pin 红窗口，均已归因修复）；归因口径经用户裁定翻绿——契约 dated 注已补，06 号件归因判定维持〕 |
| VAL-S6-CLOSEOUT-001 第六阶段收档包 | passed（本件落位即证） | 本目录 00-index＋01..07 号件；断言计数按实数（§0/§1）；U-1..U-9 逐项终态（§4）；历史档零改写帧（§6）；固定锚合并后回填（头部锚字段＋回填批）〔(实况复验) dated 注 2026-11-28：user-testing r1 判 failed——§1 计分落笔时点为预测口径（state 实况 13/8 未复验即标 passed 无投影限定词）、step4 裁定未落裁定语义、00-index:8 对 #890 范围描述失准；三项更正即本批（erratum 头＋裁定登记＋:8 修正）〕 |
| VAL-S6-CLOSEOUT-002 Linear 登记卡闭环 | 在途（后续件） | mission 备案卡收尾回填由 s6-m3-linear-closeout-backfill feature 执行（features.json 在册 pending）；本件落字时点未闭合，去向明确——不虚称 |
| VAL-S6-CROSS-001 施工序完整性 | passed | #870 mergedAt 03:51:49Z < #851 06:06:02Z（delta 8053s）；09a82fb 为 cd9371d 祖先；#851 末 head 建于两门载体 main tip |
| VAL-S6-CROSS-002 门禁零退化终局 | passed | 四命令终帧（§6.1：306/218/39＋guard files=1196 violations=0＋lint/format clean）；16 模块计数锁随 test-count-locks 218 全绿；排除面/守卫零弱化（GATES-002 排除面 13/13 字节零变更） |
| VAL-S6-CROSS-003 历史档不可变 | passed | `git diff --name-only 5d1ae25..HEAD -- evidence/step5-api-unification/closeout/`＝空（§6.2 帧）；step4 面 2 文件 delta 全部来自 #875 获批机械再生成（06 号件 §5 如实注记） |

**计分：21 项中 19 项 passed＋1 项在途（CLOSEOUT-002，去向＝Linear 回填 feature）＋1 项随本件
落位自证（CLOSEOUT-001）。** 无失败项；在途项不虚称闭合。

## 2. M4 复验对账（06 号件判定引注）

VAL-M4-004／VAL-M4-007 复验判定（06 号件，#888 落档）引注：

- **判定语句**：VAL-M4-004＝已验证（翻绿）：三件齐备（U-2(b) 双因子＋非 owner 红帧／U-3(a) 接线
  ＋判词红帧／U-4 四处同步合入）＋新 main 锚断言集四命令全绿＋双面红帧证据链引注齐。VAL-M4-007
  ＝已验证（翻绿，按两门新口径）：两门口径落地＋断言集全绿＋13 支合并链 CI 追溯帧按新口径成立。
- **断言集重跑帧**（锚 9d468cb，guard 串行纪律）：306 passed／218 passed／guard files=1194
  violations=0／lint clean；聚焦集 598 passed, 2 skipped。
- **口径边界如实携带**（06 号件 §3/§4）：GOV-003 的 documentedException（U-4 新模式「CI 独立
  触发」不成立，触发面有意不扩，差异留 04 号件 §7 编排器裁度）；合并链「run 帧全 success」按
  「每 mergeCommit 的 push CI run 终态 success 或已归因修复首帧」读法成立，wr 兜底腿 cancelled/
  skipped 帧与判官重跑残帧不属判读对象（两读法并录）；step5 旧账 (b) 面（droid-review 停用）
  不属复验翻绿对象——R-29(b) 裁定即契约口径正式修订为两门。

## 3. 总判读

1. **两本账对齐**：step5 旧账 27 项（25 passed＋2 显式未闭合）——两项未闭合经本 mission 新证据
   链翻绿（判定记录 06 号件，旧账行并列留痕 §0）；本 mission 新账 21 项 VAL-S6（19 passed＋
   1 在途＋1 自证，§1 落笔预测口径；**user-testing r1 实况 17 passed／4 failed，§1 erratum
   dated 注为凭，4 failed 项处置轨迹随 2026-11-28 收尾批落字**）。
2. **不虚称完成**：droid-review 重开另行立线（闸1 裁定，非本 mission 缺口）；U-6 用户关单待定
   （§4）；触发∩保护面差异待裁（04 号件 §7）；CLOSEOUT-002 Linear 回填在途——四项如实携带，
   不宣布「全部完成」。
3. **收档口径**：与 step5 同款——**「目标达成（step5 27 项旧账中 25+2 并列留痕、其 2 项未闭合
   经新证据链翻绿；本 mission 21 项 VAL-S6 断言按实数登记），带在途项与携带项清单收档，不宣布
   全面完成」**。

## 4. U-1..U-9 逐项终态（闸1 裁定对照）

| # | 事项 | 终态（2026-11-28 定稿） | 证据锚 |
|---|---|---|---|
| U-1 | OR-1 广播面空集 | **已执行（兼做裁定）**：(b) infraro 重登记 engineConsumer: true（宿主新行，备份 SHA 同帧）＋计数锁 0→1＋散文 :161/:405/:492 对平；(a) 文案更正随 (b) 同批落地 | 07 号件；PR #887 MERGED 2026-11-27T21:21:27Z mergeCommit `8c46574`（回填批回填帧） |
| U-2 | governance 停用 | **已执行 (b)**：用户双因子落地（workflow active＋变量 enabled）；执法验证＝非 owner 真红帧双落（#880/#881 conclusion=failure）＋本地判定器双态红帧 | 04 号件（§9 红帧闭环）；GOV-002/003/004 passed |
| U-3 | --changes 接 CI | **已执行 (a)**：guards job PR-only 步落地（#883）＋判词红帧（#884）＋声明通道绿帧对照 | 05 号件；CHG-001/002/003 passed |
| U-4 | 登记面纳入保护面 | **已执行（随 U-2(b) 施工）**：保护面三模式四处同步（字节孪生＋action default＋workflow 覆盖值），#875/#876 合入 | GOV-001 passed；01 号件 §A 后续帧（本件 §6.1 终帧含保护面在役） |
| U-5 | NEW-4 变体 | **登记确认（本 mission 零处置）**：有意语义＋分歧锁建议已登记为剩余风险 R-21（step5 closeout/05-risk-register.md:50），不改关单行为——按 71 号件建议在册，工程批另立 | step5 closeout/05 号件 R-21 行；本件确认零重复处置 |
| U-6 | 告警单 #861 | **待定（用户尚未关单）**：回读帧 state=OPEN、closedAt=null、updatedAt=2026-11-26T04:49:26Z（2026-11-28 定稿窗口实读）——用户自行关单裁定不变，mission 不催办、不代关，待定终态如实登记 | `gh issue view 861 --json state` 回读帧（§7） |
| U-7 | m-b3 处置 | **已执行确认（step5 收档批完成，本 mission 零重复处置）**：备份 mission artifacts＋归档裁定＋移除＋复核 | step5 closeout/07-m-b3-disposition.md |
| U-8 | PR_QUEUE_KILL_SWITCH | **回读缺席（已删除终态）**：全量分页 26/26 零该变量＋单变量 GET 404；闸1「已缺席」前提证伪轨迹在案（单页截断假象→用户重裁→2026-11-27T07:26Z 删除） | 02 号件（在册实证）＋03 号件（终态行）；U8-001 passed |
| U-9 | 消费仓三态 | **已裁定确认（step5 收档批入档，本 mission 零重复处置）**：L-TIERS-1/L-DAR-1/L-EVO-2 三项三态裁定，零未裁定项 | step5 closeout/06-consumer-ledger-disposition.md |

## 5. 附项：#851 处置帧＋TASK-42 lane 口径更正（引注）

- **#851 处置帧**：BEHIND 14 → 自愈腿 update-branch（bf17109）→ 新 CI 帧 38/38 全绿 →
  auto-merge wr run 45949566759 / job 140342245483 两门 REST 绿判 `gh pr merge --squash
  --delete-branch` 合入（2026-11-27T06:06:02Z，mergeCommit `cd9371d`，零 --admin）→ 合并后
  三件事完成（分支删 06:06:06Z／main CI run 45949706163 success／本地同步零 ahead-behind）。
  归因勘误轨迹：02 号件 §1.4 初记「三条管线腿之外」→ 03 号件勘误为 Auto Merge wr 合并通道。
  全帧链见 02 号件（§1）＋03 号件（勘误件）。
- **TASK-42 回填 lane 口径更正**（更正落新档，不回写 TASK-42 卡面）：TASK-42 曾把 #851 记作
  「doc-lane 人工合入待定」——机器判定实调 `check_doc_lane.py --pr 851` → **DOC_LANE=full**
  （reason=non_whitelisted；唯一 diff 文件 `evidence/**/*.txt` 不在 `*.md` 白名单），full 流程
  正确、auto-merge 腿未跳过属预期。更正全文见 02 号件 §3。

## 6. 终局验证帧（2026-11-28 定稿窗口；采集分支 tip `5c84fc0`＝#889 squash 载体）

### 6.1 门禁零退化终局帧（VAL-S6-CROSS-002；guard 在 pytest 全退出后串行）

| 命令 | 终帧 |
|---|---|
| 门禁集 9 契约文件 pytest | **306 passed** in 121.20s（exit 0） |
| 计数锁补差集 5 文件 pytest | **218 passed** in 80.78s（exit 0；含 16 模块计数锁 `==16` 面） |
| U-1 契约集 pytest（test_livetruth_probes_contract.py） | **39 passed**（exit 0；计数锁 0→1 翻转终态） |
| lint（ruff check .） | **All checks passed!**（exit 0；livetruth_probes.py:111 既有 noqa 格式 warning 一条，非门禁红项） |
| format（ruff format --check .） | **339 files already formatted**（exit 0） |
| guard（--full-repo，串行） | `mode=full-repo files=1196 refs_scanned=450 resolved(module=216 syszone=980 unresolved=0) violations=0`＋`clean`（exit 0） |

守卫计数演进按实数：1188（基线）→ 1196（＋8＝本 mission evidence 新档 00-index＋01..07 号件；
只增不判退化）。CI 面（回填批按实回填）：#887 head `62b574a` 帧 29 checks 全 pass（pytest
7m51s／quality-gate 9m37s／ci-ok／substrate-gate-suite 等，零 cancel/fail）→ MERGED `8c46574`；
收档 PR #889 head 帧 16 pass＋quality-gate/ci-ok pass＋3 skipping → MERGED `f1d11b5`。

### 6.2 历史档零改写验证帧（VAL-S6-CROSS-003）

```
git diff --name-only 5d1ae25..HEAD -- evidence/step5-api-unification/closeout/
→ 空（0 文件；exit 0）
git diff --name-only 5d1ae25..origin/main -- evidence/step5-api-unification/closeout/
→ 空（0 文件；exit 0）
```

如实注记（沿 06 号件 §5）：`evidence/step4-api-wall/` 相对基线有 2 文件 delta
（11-crosswalk-table.md＋gen-crosswalk-table.py），全部来自 U-4 PR #875 对生成表与生成器的
机械再生成（行锚位移），该变更随 #875 合入并在 GOV-001 复核——属获批施工面，非历史档篡改。

**step4 锚重渲染（2026-11-28 收尾批，裁定通道申报帧）**：本批登记面补注使两 TOML 头部声明行
+1（capabilities 3→4 行），16 模块「权威契约锚」整列行锚 +1 机械位移——gen-crosswalk-table.py
verify 红（M-SPEC 锚 :113→:114 首差）→ 按 2026-11-27T18:57Z 编排器裁定（§1 dated erratum
登记的 step4 只读口径：叙事/裁定冻结，**门禁强制的锚重渲染在 handoff/收档件显式申报下允许**）
执行 render 重渲染（16 行锚 +1；M-TIERS 行验证格随 probe_notes 补注同步投影）→ verify exit 0
（逐字节一致）→ selftest exit 0（6/6 CAUGHT 零 SURVIVED，clean 对照过，临时件清净工作树零残留）。
gen-crosswalk-table.py 本批零变更（本批无 python 面 delta，生成器锚维持 #875 版）。本申报帧即
裁定通道的显式申报载体（第五阶段同款「gate-forced re-render」先例：#875 的 :51→:54）。

## 7. 复核入口

```
# 断言集四命令（guard 在 pytest 全退出后串行）
.venv/bin/python -m pytest tests/test_api_symbol_contract.py tests/test_api_collab_contract.py \
  tests/test_api_b3_contract.py tests/test_api_scrutiny_fix_contract.py \
  tests/test_api_adv_r1_contract.py tests/test_module_capabilities_contract.py \
  tests/test_modules_toml_contract.py tests/test_module_wall_ci_wiring.py \
  tests/test_documentation_contract.py -x -q        → 306 passed
.venv/bin/python -m pytest tests/test_module_wall.py tests/test_api_b3_contract.py \
  tests/test_module_capabilities_contract.py tests/test_modules_toml_contract.py \
  tests/test_api_symbol_contract.py -x -q           → 218 passed
.venv/bin/python scripts/check_module_wall.py --full-repo   → files=1196 violations=0 clean
.venv/bin/ruff check . && .venv/bin/ruff format --check .    → All checks passed!／339 formatted
# U-6 回读（待定终态复核入口）
gh issue view 861 --json number,state,closedAt,updatedAt
# U-8 回读（缺席复核入口；禁用不带 per_page 的列表）
gh api 'repos/hdot123/infraro-core/actions/variables?per_page=100' --jq '.total_count'  → 26
gh api repos/hdot123/infraro-core/actions/variables/PR_QUEUE_KILL_SWITCH               → 404
# 合并链追溯
PRS="870 851 871 872 873 874 875 876 879 882 883 885 886 887" pr-merge-state（services 命令帧）
# 历史档零改写
git diff --name-only 5d1ae25..HEAD -- evidence/step5-api-unification/closeout/   → 空
```

---

## §A 施工线 1：R-29(b) 三门→两门口径修订（PR #870，main@09a82fb）——定稿前已落节内容原样保留

闸1 裁定（2026-11-26）：R-29 采 (b)——契约口径正式修订为两门（ruleset 线上
实执法本就两门：quality-gate + substrate-gate-suite）；droid-review 重开另行
立线不在本 mission。

### 施工面（PR #870 实绩，19 files，+404/−371）

- 三载体 required_gates 三→二：`.github/workflows/auto-merge-pipeline.yml`
  heredoc、`src/infra_core/shell/auto_merge_triage.sh`（字节孪生）、
  `actions/auto-merge/action.yml` REQUIRED_GATES。
- 测试锚同步：test_auto_merge_workflow_contract（THREE_GATES→锚常量）、
  test_auto_merge_triage、test_platform_governance_contract（F8 双保险两处）、
  test_merge_board、test_fifo_trust_gates、test_board_sync_workflow:1188 叙事。
- 叙事与散文：board_sync_parse.py「临时形态」→两门终态口径；docs/architecture、
  ci-runner-queue-criteria、README、ci.yml:598 陈旧注释清理。
- 排除面零变更（rg 判别在案）：check_zero_red.sh:27 droid-review 排除集、
  droid-review-watchdog 家族、quality-gate.yml 注释、auto-merge.yml:80 监听名单。
- ruleset 零远端写（线上本就两门）。

### 附注（2026-11-27）：合并后 main push CI 红帧＝stale-actions 锚不可达——修复闭环帧

**红帧（事故在案）**：main push run
[45936608433](https://github.com/hdot123/infraro-core/actions/runs/45936608433)
（main@`09a82fb`，event=push）：pytest job 红＝
`test_uses_sha_pinning_contract.py::test_self_repo_action_refs_content_equivalent`
断言 1 failed / 5796 passed / 106 skipped；ci-ok、quality-gate 联动红。
断言原文：`auto-merge-pipeline.yml:1027` 的 uses pin
`actions/auto-merge@58081bb2d798b910b08b3b0dea8e0c6f3a597e94` 与 origin/main
内容不等价——`git diff 58081bb..origin/main -- actions/auto-merge` 非空，
**returncode 128**（对象在 runner 克隆中不存在）。

**根因判定（帧回读＋本地复核，非内容漂移）**：`58081bb`＝#870 功能分支
`feat/r29b-two-gates-revision` 的 head，**只存在于该分支 ref**——squash 合并
后 squash commit `09a82fb` 落 main，原分支 head 不入 main 历史；branch
protection 自动删分支使该 ref 消失 → runner 全量克隆取不到 `58081bb` →
`git diff` returncode 128 被等价契约如实报红。本地帧（含分支 ref 的克隆）diff
为空：`actions/auto-merge` 目录内容与 origin/main **零漂移**，等价性成立但
**可解析性**不成立。#870 的 pin 前进两段式（6d20aba→58081bb）落在 PR 分支帧，
squash 落 main 后锚即失效——前进锚必须落在 main 历史可达的 commit 上
（可解析性是内容等价的前提）。

**修复（闭环完成帧）**：重锚 main tip——`auto-merge-pipeline.yml:1027` pin
`58081bb` → `09a82fb8fd1acf8de116daff08be76c5646ebaf3`（main tip，main 历史
可达）；同锚常量同步 `test_auto_merge_workflow_contract.py::AUTO_MERGE_ACTION_REF`
（该测试把 pin 40 位 SHA 锁死在常量上，逐字面比对）。先例同款：
`evolution-governance.yml:48` d4a13ab 重锚批（2026-11-25 红链收编，同不可达
根因）。修复分支 `fix/pin-reachability-reanchor` 前门 PR＝
[#871](https://github.com/hdot123/infraro-core/pull/871)：本地验证全绿
（pin+workflow 契约 109 passed、R-29 聚焦集 598 passed、主门禁 305 passed、
计数锁 218 passed、guard files=1188 violations=0、ruff clean）；PR 帧 CI 全绿
（pytest success＋ci-ok success；quality-gate 首帧等待耗尽 cancelled 后重跑
run 45941019781 补齐 success 终态，substrate-gate-suite success）；**squash
合入 mergeCommit `e988ba58`（`e988ba5822ae9b24ed15de14f85f0823abdd571f`，
2026-11-27T05:12:06Z MERGED）**；合并后三件事完成（分支删除、本地 main 同步
e988ba5）。

**附注补记（解锁路径发现，2026-11-27）**：#871 首帧 quality-gate（PR 腿
workflow_run 消费 run）在等待上游 CI 期间被并发取消（concurrency 取旧让新），
留下一个 CANCELLED 终态 check-run 残留在 head SHA 的 check-suites 面上；其后
main 同源判定的 success check-run 落在另一 check-suite，GitHub ruleset 评估
（mergeStateStatus=BLOCKED）与 auto-merge triage（wait pending）均持续卡在该
空洞。处置：`gh run rerun 45941019781` 重跑该 QG run，其终态 check-run 以
success 覆盖空洞 → mergeState 转可合并 → auto-merge 绿判 squash。该「取消
空洞卡判定」现象登记为流水线观察项（非本 PR 内容缺陷）。

**main push 复绿帧（P0 红态解除终证）**：main@`e988ba5` push 帧——CI run
[45944376603](https://github.com/hdot123/infraro-core/actions/runs/45944376603)
completed success（全部 job success，含 pytest＝stale-actions 契约承载面）；
quality-gate wr run 45945244376 success；head SHA check-runs 面零红核对
（无 failure/cancelled 残留项）。事故闭环：红（45936608433）→ 修复 PR 全绿
合入（#871）→ main 复绿（45944376603）。

**防腐条款（登记）**：自仓 action pin 的新增/前进约束——pin 必须 main 历史
可达（squash-only 仓库内：不得 pin 功能分支独占 commit）；等价契约双帧直判
成立的前提是 pin 在两帧均可解析。例外面：G-1 forward-pin（pin 领先 main、
双帧均可达）不受本条约束。

### R-29(b) 本节验证帧（PR #870 批）

- focus 六文件（合并前 PR 帧）：598 passed, 2 skipped。
- 主门禁 9 契约文件：305 passed；计数锁补差集：218 passed。
- guard full-repo：files=1188 violations=0；ruff check/format clean。
- 线上：PR #870 CI 全绿（含 required 两门）→ squash 合入（2026-11-27T03:51:49Z）。

### 附注验证帧补充（#871 修复批，2026-11-27）

- pin+workflow 契约三文件：109 passed, 1 skipped（含
  test_self_repo_action_refs_content_equivalent 绿——重锚后双帧直判）。
- 修复 PR #871 帧：CI run 45941020060 success（pytest/ci-ok/guards 等全绿）、
  QA 45941019892 success、required 两门 substrate-gate-suite success＋
  quality-gate success（重跑 45941019781 终态补齐）。
- main push 复绿：run 45944376603 success＋QG wr 45945244376 success
  （帧详见上方附注补记）。

---

〔定稿批注（2026-11-28，收档批）：本件由增量骨架定稿为全件对账——头部锚链＋§0..§7 终局结构；
§A 为定稿前已落节的 R-29(b) 全记录（原样保留，零改写）。固定锚字段合并前显式未闭合；
收档 PR 合并后由回填 PR 写入真实 squash merge commit（合并帧回填机制）。〕
