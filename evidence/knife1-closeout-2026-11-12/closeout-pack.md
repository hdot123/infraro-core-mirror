# 收档包 · 刀1（M-DAR+M-PUB 契约与发布）三件套（2026-11-12）

> **收档规矩 v1 执行件**：三件缺一不成立——①交付回执 ②独立未处理面普查 ③逐项去向表。
> 形态沿用首例 `evidence/closeout-cleanup-2026-11-11/closeout-pack-v1-sample.md`（载体 PR #644）
> 与刀前修复件 `evidence/knife-prep-closeout-2026-11-12/closeout-pack.md`（载体 PR #659）。
> 依 v1 七条＋补强条款：三件齐／计数全注口径／可查落点／时点表头／双向对平／如实降级／禁止裸挂；
> 自报数字均以平台 API 实况复核（补①写前复核）。
> **独立出具声明**：本包由刀1 收档件 worker（knife1-closeout 会话 1ea3b62b）编制；1a 施工分属
> worker 会话（fix/knife1-1a-mdar，PR #665）、1b 施工分属 worker 会话（fix/knife1-1b-mpub，PR #666），
> 回执面为跨会话汇编＋窗内平台实况复核，普查面全程只读（pr/issue/branch/run 四个 list+view 面，
> 零写操作；本包载体 PR 的 push 写面除外）。
> 事实转写源声明：施工事实转写一律以两刀 PR body（#665/#666）＋台账正本＋方案快照
> `.mission-research/knife1-544/`（只读）为源，不以施工会话记忆为源。

## 快照表头（时点入表头，v1 第 4 条）

| 项 | 值 | 口径 |
|----|----|------|
| 快照窗 | **2026-11-12T21:44:59Z → 21:52:00Z**（UTC） | 窗定义＝main 检出锚（worktree checkout）→ 普查窗末采集时刻；钟面取本机 `date -u`（日界=UTC 日界 2026-11-12） |
| main tip | `24f3fd9440ba029921386987ee8ef34747433e30`（#666 squash，mergedAt 2026-11-12T20:59:49Z） | `git ls-remote origin refs/heads/main` 直读（21:51Z 窗内）；1a PR mergeCommit `c69b2f6`＝main 前一 tip |
| main 检出复核锚 | 临时 worktree @ origin/main 24f3fd9，检出时刻 21:44:59Z | 三锚复核（§一.2）与 G2 复核（§一.4）全部在该检出面执行；收包后即拆除，不留驻 |
| 数据面 | `gh pr list/view --json`、`gh run list/view --json`、`gh issue list --json`、`git ls-remote --heads origin`、`git fetch --prune`、venv pytest（worktree）、jq（台账只读） | 普查红线＝全程只读；list 面显式带 limit（100/300，防默认 30 截断陷阱）；gh run list 用 `--limit 300`＋createdAt 过滤做窗内全量红帧扫描 |
| 载体 PR | `fix/knife1-closeout` → main（现行腿自合目标；task_id=gh-544-closeout） | 本包 commit 随载体 PR 入 main；普查时点窗口内无 open PR（表 A 0 条），载体 PR 在普查窗后开出（见窗口后注） |

---

## 第一件：交付回执（刀1 三把 feature 终态汇总）

### §一.1 双 PR 终态（VAL-X-003 前半 · VAL-DAR-010 前半）

| PR | state | mergeCommit（squash） | mergedAt（UTC） | head 分支 | 合并后清理 |
|----|-------|----------------------|-----------------|-----------|-----------|
| #665（1a M-DAR） | **MERGED** | `c69b2f6234a67dfd82a2663a08f8720939086f0b` | 2026-11-12T19:36:31Z | fix/knife1-1a-mdar | 已删（heads 全表仅 main，表 C） |
| #666（1b M-PUB） | **MERGED** | `24f3fd9440ba029921386987ee8ef34747433e30` | 2026-11-12T20:59:49Z | fix/knife1-1b-mpub | 已删（同上） |

口径：`gh pr view --json state,mergeCommit,mergedAt` 直读（21:49:19Z 窗内复核）；两 PR 合并时序满足 1b 硬前置（#665 19:36:31Z 先于 #666 20:59:49Z）。main push CI：run **43305789435**（20:59:52Z，CI，success，4m22s）＝#666 squash 落 main 的全绿实证。

### §一.2 main 检出复核三锚（VAL-X-003 后半）

复核面＝临时 worktree @ origin/main `24f3fd9`（21:44:59Z 检出）；三锚全过：

| 锚 | 判据 | 实测 | 结论 |
|----|------|------|------|
| 锚① T3 族 pytest | reviewSummary str 包裹契约在 main 行为绿 | `pytest tests/test_review_summary_contract.py tests/test_review_failure_classification.py -q` → **22 passed**（T3 13＋T1 9），exit 0 | ✅ 判死点放宽实证（旧形态全无命中：`grep -rn "isinstance(summary,dict)"` rc=1；新形态 `isinstance(summary, str)` 包裹位 run_lead.sh:474／run_validator.sh:472，包裹后按对象继续） |
| 锚② owning_module grep | 台账六键接线在 main 在位 | `grep -c owning_module src/infra_core/engine/droid_review/publish_findings.py` → **11 命中**；关键位 `DEFAULT_LEDGER_PATH` :100、`classify_finding_key` :600、`resolve_owning_module` :639、命中段接线 :702-707 | ✅ |
| 锚③ NEVER-break 原样 | 两壳契约头注零改写 | `droid-review-lead.yml` :8-13「三个契约（NEVER break）」三条原文在案；`droid-review.yml` :2-5 Three contracts 三条原文在案（勘误：原写 :3-6，实测头注行 :2＋三条目 :3-5）；锁测试 `TestShellContractsUnchanged`＋`TestShellArtifactPatternLead`＋`TestReusableNoTopLevelConcurrency`＋`TestBundledPublishCopy` → **13 passed**，exit 0 | ✅ |

锚①伴生面（1a 信号链完整性，同检出面）：`CONTRACT_VIOLATION=1` 置位 run_lead.sh:496／run_validator.sh:495（仅契约拒收出口）、classify 指纹档 classify_shard_failure.sh:123（显式信号 elif 首位）；recover_lead_findings.sh 双 jq 契约位（:62/:78 附近）str 包裹形态在案。刀0.5 交付物 `docs/specs/modules.toml` 在位（10,599 bytes）＝1b 消费依赖成立。

### §一.3 1a→1b 四件握手对账表（VAL-X-002 · 逐件落字）

| 交付件 | 1a 交付载体（可查落点） | 1b 承接面（可查落点） | 承接定性 |
|--------|------------------------|----------------------|---------|
| ① contract_validation 码 | classify_shard_failure.sh v7 指纹档（main :123，仅信 `CONTRACT_VIOLATION=1` 显式信号、elif 首位）＋台账 M-DAR trace 回指 | 台账主条目 `fingerprint=contract_validation`（open，owning=M-DAR）＋发布器谓词显式信号档首位 | **消费 ✅** |
| ② tier 契约 | T3 enum 锁 fast_track/deep_review（缺省宽容不拒、带外拒） | `grep tier publish_findings.py` rc=1（零引用，21:50Z main 检出实测） | **预留位**（GDR-03：无消费者，1b 零消费，专门批随刀10 后；形态=review_candidates.json 可直读） |
| ③ 词表 enum | 两方案新定英文词表（T4 锁定原文；GDR-03 后两 prompt 零分级字样） | status 词表 open/cleared/waived 同构 fail-closed 口径（词表外拒） | **形态承接 ✅**（同构 enum fail-closed，语义域不同：词表管分级判据、status 管台账条目态） |
| ④ finding 匹配键位 | 三载体定版：PR #665 body §findings 匹配键位规格（九档键位表）／台账 amendment `finding-match-key-registration`（date 2026-11-13，九键+COMBINED 定义+双裁定回指）／tests/test_review_failure_classification.py 模块 docstring | `classify_finding_key` 九键位谓词＋`resolve_owning_module` 最长前缀归属（读 docs/specs/modules.toml） | **消费 ✅**（谓词＋归属＋T-P1 命中断言均已交付；产线激活态见 §一.3.2 激活缺口） |

VAL-PUB-013 判据复核：1a 键位规格定版可消费（三载体在案）→ 分支 (a) 命中段已开工且交付（PR #666 body 施工内容 3）；休眠性属证据质量注记非违约（library/hit-segment-activation-gap.md 口径）。

#### §一.3.1 1b 前置三查正式落字表（收档补齐件）

> 背景：PR #666 body 的三项开工前置实质记录散置各节（「#665 mergedAt 先于本 PR」在 G4⑤、
> 「刀0.5 映射文件」在命中段与归属段、「键位规格可消费」在命中段开工判据），无专门节头。
> 本表为收档档内正式逐件落字（对账口径=VAL-X-002 同款），事实以各载体原档为准。

| # | 前置查 | 判据 | 开工时点实况 | 载体落点 | 结论 |
|---|--------|------|-------------|---------|------|
| 查1 | 1a PR state=MERGED | `gh pr view 665 --json state` | MERGED @ 2026-11-12T19:36:31Z，先于 1b CI 窗（20:52:41Z）与合并（20:59:49Z） | PR #666 body §G4⑤（时序行）；本档 §一.1 窗内复读同值 | **满足** |
| 查2 | docs/specs/modules.toml 在位 | ls 判在 | main 在位（刀0.5 PR #555 交付）；1b 归属段直接消费 | PR #666 body §施工内容 3（resolve_owning_module 读映射文件）；本档 §一.2 检出面复核 | **满足** |
| 查3 | 1a 键位规格定版可消费 | 三载体可查性 | PR #665 body §findings 匹配键位规格（九档全表）／台账 M-DAR amendments[-1]（form=finding-match-key-registration）／测试 docstring | PR #666 body §施工内容 3（VAL-PUB-013 分支 (a) 判据行）；台账正本 jq 直读 | **满足** |

三查全满足，1b 开工前置无缺；时序对（1a→1b 数据依赖成立、文件触碰面零交集）。

#### §一.3.2 命中段激活缺口（收档登记件 · 去向交刀4/刀5，本刀零施工）

**现状**（2026-11-13 scrutiny m2-1b 审查发现，收档时点复核成立）：
`publish_findings.py::classify_finding_key`（main :600-636）九键位谓词已交付，但谓词读取的分类
信号字段（`contract_violation`/`lead_terminated_reason`/`droid_exit`/`both_streams_empty`/
`duration_sec`/`stderr`/`stdout`）**不存在于产线 findings 载荷**：

- `adapt_validated.py::_parse_finding`（main :44-:71）只产 `{severity, file, line, message}` 四键（与 REQUIRED_FINDING_FIELDS 同口径）；
- `classify_shard_failure.sh` 的分类信号只落 `::error`／step-summary／error-classification.txt，不回流 findings-lead-*.json；
- 测试命中夹具靠手工注入 `contract_violation` 字段（tests/test_publish_findings_disclosure_ledger.py `_finding_contract_violation`）。

**后果**：现网每条 finding 恒归 `unclassified`（例外=message 正文词指纹档）；台账两条 open 条目的
自报加压面（同模块命中 P2→P1）在产线休眠——`contract_validation`（owning=刀4 M-DAR）需显式信号
`CONTRACT_VIOLATION=1` 产线不存在；`kick_rerun_missing_target`（owning=刀5 M-PUB）无对应档。

**口径落字**：生产行为=**披露段-only、命中段休眠**。披露段（主交付：无条件披露零抑制）不受影响；
不构成 VAL-PUB-013 违约（断言要求谓词＋归属＋T-P1 命中断言绿，均已交付；测试用合成载荷逐一锁定）。
休眠性是 1a 键位规格的固有形状（键位定义在引擎失败诊断环境变量面，findings 载荷天然不含），
非实现错误。

**两案选项**（刀4/刀5 收口刀位若要验证「自报命中非披露豁免」在真管线生效，先做其一）：
- **案一**：把 `error_class` 传播进 findings 载荷（改 `adapt_validated.py` 四键出参，或 `classify_shard_failure.sh` 回流 findings 文件）；
- **案二**：显式接受「披露段-only」语义并在台账 amendment 登记激活路径（披露不扣押语义闭环，命中段维持合成载荷断言面）。

**去向登记**：交**刀4（M-DAR 挂账二期面，#547）／刀5（M-PUB 退役批，#548）**——案一属刀4 施工面
（adapt/classify 均为 M-DAR 触碰面），案二属台账 amendment 面（刀4/刀5 任一收口刀可落）。
本刀不施工（触碰面白名单约束）。证据锚：`library/hit-segment-activation-gap.md`（mission 档）＋
main `adapt_validated.py:71` 四键出参＋PR #666 body 命中段节。

### §一.4 台账 G2 复核（VAL-PUB-004 收档复录＋十三条口径勘误随件落字）

复核时点 2026-11-12T21:49Z，台账正本绝对路径只读 jq：

| 断言 | 实测 | 结论 |
|------|------|------|
| trace 总条数 | **13 条**（11 码＋待补①②，逐条唯一） | ✅ 与勘误后口径一致 |
| trace（剔待补回指）vs modules.json M-PUB death_codes 集合相等 | `sets_equal=true`，11==11 | ✅ |
| verify_ledger.py | **退出码 0**（16 modules, 196 unique death codes, plans 16 done） | ✅ |
| 处置二分完整性 | 随修 10＋挂账 1（⑦ round_cap_bypass_publish→刀5），载体=`.plans[] | select(.id=="M-PUB") | .four_piece.defect_fixes` 散文逐条带动作引用/去向刀位 | ✅ 每码恰一处置 |

**十三条口径勘误（补① 随件正式落字）**：

- **旧数字**：M-PUB 方案 §四 G2 原文「trace 十二条（十一码+待补①+待补②）」；1b 验证契约 VAL-PUB-004 原文同写「十一条∪待补①②，共 12 条」口径位写「十二条」。
- **正确数字**：**13 条**（11∪2 算术=13；台账正本 jq 直读 13 条，本档 §一.4 首行为证）。
- **偏差原因**：11∪2 的算术笔误（12 误写），对账语义（11 码∪待补②、逐码恰一处置）自始全数成立，仅计数表述错。
- **勘误链**：PR #666 body §G2 已先行留痕（「契约文本写『十二条』，11∪2 算术=13——以台账正本 13 条为准」，2026-11-12 合并入 main）；本节为收档回执随件正式落字（补①口径：不重发旧件、不静默改档，勘误随下一份回执/收档产出自然带出——本包即该份产出）。
- **权威源声明**：自报数字以台账正本（append-only，先于本刀在案）与平台 API 实况为权威。

### §一.5 红帧读数记录（T3 隔离 / QG 分诊口径 · 有则记、无则显式记零）

窗口定义＝**2026-11-12T17:00:00Z → 21:12:12Z**（刀1 窗口前缘→双 PR 合入后 main 末 run；口径=
gh run list `--limit 300`＋createdAt 过滤全量扫描，采集 21:49–21:53Z；覆盖 main＋两刀 PR 分支＋
途经支线分支全部 workflow 面）。窗内红帧逐帧分诊如下，**共 9 帧 failure，全部已定性闭环、零遗留**：

| # | 红帧 | run | 时点（UTC） | 分诊口径 | 定性与去向 |
|---|------|-----|------------|---------|-----------|
| 1 | 1a CI lint-bundle 红（`ruff format --check .`：4 文件 would be reformatted——test_lead_engine.py:607／test_lead_prompt_contract.py:162,167,175／test_review_failure_classification.py:86,164,229／test_review_summary_contract.py:68,251,304，全为 1a diff 触及文件） | **43288892273** | 19:19:00Z | 施工回归（非隔离面：红 job=Run ruff format 步，属本刀 diff 格式债） | 窗内已修：格式修正后 19:29:54Z 重跑 CI **43290752703**／QA 43290752701 全绿（headSha `a2253665`）→ auto-merge；零遗留 |
| 2 | 1a Quality Gate 红（judge FAILURE＝上游 ci-ok 未齐，连带 #1） | **43288892339** | 19:19:00Z | QG judge 连带帧 | 随 #1 修复自愈（19:35:29Z QG 43290752872 success）；零遗留 |
| 3 | main QG NOT_READY（outcome=NOT_READY，not_ready=["ci-ok"]，failed=[]，PR=665 sha=a13ff3f 闸口过渡窗） | **43289606091** | 19:23:06Z | **QG 分诊口径**（NOT_READY vs 真红未裁）：如实记录读数，不定性不修 | 过渡帧自愈；零遗留 |
| 4 | main QG FAILURE（PR=665 sha=a13ff3f，判据=#1 CI 红传导） | **43289785598** | 19:24:09Z | QG judge 连带帧 | 随 #1 自愈；零遗留 |
| 5 | main QG NOT_READY（PR=665 sha=a2253665 闸口过渡窗） | **43291242986** | 19:32:43Z | QG 分诊口径 | 19:34:38Z 复评 43291576154 success；零遗留 |
| 6 | 1b 分支面红帧 | —（20:52:41Z CI/QA/QG 43304628434/28645/28391 全绿首跑） | — | — | **显式记零**：1b 分支全程零红帧 |
| 7 | main QG NOT_READY（PR=666 sha=a2db671，ci-ok missing、failed=[]） | **43305073840** | 20:55:23Z | **QG 分诊口径**：如实记录（NOT_READY 读数：`outcome=NOT_READY, not_ready:["ci-ok"], failed:[]`），不定性、不修、不阻断 | 20:58:03Z 复评 **43305503644** success（单帧自愈）；零遗留 |
| 8 | T3 隔离口径探针红（同 commit `Execute droid task failure`／`cast-stamp: HMAC mismatch`＝A2 仓外旧钥直派探针拒收，设计内红） | —（全窗扫描） | — | **T3 隔离口径**（#662 定性档）：隔离记录，不算施工回归、不修不阻断 | **显式记零**：窗内 Droid Task Executor 全部 4 run（43291913759／43305791606＋2 支线）conclusion 均 success，零此类帧 |
| 9 | 窗内其余 main 面 | Board Sync／Exception Catcher／Branch Cleanup／CI 等 | — | — | 全绿（唯一 failure 即 #3/#4/#5 三帧 QG，已列）；途经支线分支（t4-boardsync / t5-tail-closeout）17:0x–17:1xZ 各 1 帧 QG NOT_READY（17:14:54Z，43267379591，PR=664 过渡帧）＝同 #3 形态、早于本刀窗口主段，一并如实记录 |

**红帧汇总口径注记**：failure 帧合计 9（CI 1＋QG 8）；按分诊归属＝施工回归 1（#1，窗内已修）＋
QG judge 连带 2（#2/#4）＋QG NOT_READY 过渡帧 5（#3/#5/#7/#9 两帧，failed=[] 恒空、均单帧自愈）＋
T3 隔离面 0（显式记零）＋1b 面 0（显式记零）。收档结论：**本刀窗口无未处置红帧、无隔离面红帧、
无归因不清帧**；QG NOT_READY 读数按分诊口径只记不定性。

#### §一.5.1 勘误（scrutiny r1，随件带出 · 补① 口径）——红帧计数 9→7＋row #9 归因勘正

> 上表与汇总注记为编制时点原读数，按补① 保留原样不改写；本小节为 scrutiny r1 复核勘误随件带出
> （2026-11-13，scrutiny 独立复核 `gh run list --limit 300` 全量窗，随本包载体 PR 同件）。

- **旧数字**：failure 帧合计 **9**（CI 1＋QG 8）——§一.5 原读数（逐帧表 9 行全列＋汇总口径注记）。
- **正确数字**：failure 帧合计 **7**（CI 1＋QG 6）。权威实况七帧：CI 1＝run **43288892273**；
  QG 6＝run **43267379591／43288892339／43289606091／43289785598／43291242986／43305073840**。
- **偏差原因**：①**两帧重复计数**——scrutiny r1 复核结论：原读数 9 帧中两帧系重复计数，去重后
  与七帧权威实况清单重合（重复面均在 QG：QG 8→6，CI 1 不变）；②**row #9 归因错标**（见下条）。
- **row #9 归因勘正**：run **43267379591**（17:14:54Z QG NOT_READY，PR=664）实跑 **main 分支**，
  非原表所记途经支线分支面；勘正归因为 **main 分支 QG 过渡帧**（闸口过渡窗，failed=[] 恒空，
  单帧自愈，与本刀分支施工面无涉）。
- **对收档结论的影响**：仅计数与归因表述勘正；七帧全部定性闭环（施工回归 1 窗内已修、QG 面 6
  均自愈），「零遗留、无未处置红帧」结论不变。
- **同步面**：§一.7(a) 关单文案与 §一.7(b) 回填清单已按 7 帧口径同步并注勘误指针；本包载体
  PR（#667）body 红帧行同步勘误（补①：不静默改数，随件点名旧数/正确数/原因）。

### §一.6 补②零退役确认（本刀无退役/删除/改名动作）

- **退役动作登记：零**。1a／1b／收档三面均为纯新增＋面内扩展（3 新测试＋4 引擎件扩展／台账载体＋
  发布器接线＋3 新测试／纯文档档），无 workflow 步/job、脚本、函数、域名、订阅、secret、文档章的
  退役/删除/改名——补②「本体干净≠退役干净」的引用面扫描义务形式性兑付如下：
- 分支引用面扫描：两刀分支名（`knife1-1a-mdar`／`knife1-1b-mpub`）在 main 跟踪树 grep **零命中**
  （hits=0/0，worktree@24f3fd9，21:52Z 实测）；两分支本体已随合并后清理删除（表 C heads=1）。
- 台账挂账⑪ poller_stale_check_race＝登记型零触碰（双胞胎字节一致锁 TestScriptCopiesSync 在位，
  13 passed 含 TestBundledPublishCopy 同批）；轮询器/双胞胎退役窗口在刀5，本刀零动作（P8 口径）。

### §一.7 交 orchestrator 执行清单（VAL-X-005 交付物 · worker 不直接关卡/关单/回填）

**(a) #544 关单评论（文案全文，粘贴即用）**：

> 刀1（M-DAR+M-PUB 契约与发布）三把 feature 全部收口，卡随收档关单。
>
> **终态**：1a M-DAR PR **#665** MERGED（2026-11-12T19:36:31Z，squash `c69b2f6`）；1b M-PUB PR
> **#666** MERGED（20:59:49Z，squash `24f3fd9`＝main tip）；收档件 PR（`task_id=gh-544-closeout`）
> 收档包三件落 `evidence/knife1-closeout-2026-11-12/closeout-pack.md`（收档规矩 v1 口径）。
>
> **验证结论**：main 检出复核三锚全过——① T3 族 main 复跑 22 passed（str 包裹放宽实证，旧判死
> 形态零命中）；② owning_module 11 命中（台账接线在位）；③ 两壳三 NEVER-break 契约原文原样＋
> 锁测试 13 passed。台账 G2 复核：trace 13 条（11 码∪待补①②——随件勘误：契约文本原写「十二条」
> 系 11∪2 算术笔误，以台账正本 13 条为准）、verify_ledger rc=0、逐码恰一处置（随修 10＋挂账 1→刀5）。
> 四件握手对账：contract_validation 码/词表 enum/finding 匹配键位三件 1b 已消费，tier 契约预留位
> （GDR-03）。红帧读数：窗口 7 帧 failure（CI 1＋QG 6）全部定性闭环（施工回归 1 帧窗内已修、
> QG 6 均自愈含 main 过渡帧、T3 隔离面显式记零、1b 面记零），零遗留（勘误指针：编制时点原读
> 9 帧，scrutiny r1 复核勘正 9→7——两帧重复计数＋row#9 归因勘正，详见收档包 §一.5.1 勘误小节）。
>
> **移交刀4/刀5**：命中段激活缺口两案选项（案一 error_class 入 findings 载荷／案二台账 amendment
> 落披露-only 语义）；tier 预留位专门批（刀10 后）；台账两条 open 条目（contract_validation→刀4、
> kick_rerun_missing_target→刀5）；挂账⑦+⑪ 退役窗口（刀5）。详见收档包 §一.3/§一.3.2 与
> `evidence/knife1-closeout-2026-11-12/closeout-pack.md`。

**(b) Linear 登记卡回填内容清单**（目标卡＝「Mission 备案｜刀1 M-DAR+M-PUB 契约与发布」，任务中心
TASK／项目「任务中心」）：

1. **状态流转**：登记卡 → Done（评论附结束时间，mission 结束判定后立即执行）。
2. **目标达成度**：刀1 三 feature（1a/1b/收档）全部完成——1a reviewSummary str 包裹＋tier enum 锁＋
   classify +contract_validation 档＋findings 匹配键位规格交付；1b 披露台账（披露不扣押）＋命中段谓词
   ＋壳/wrapper 锁交付；收档三件套落仓。
3. **验证状态**：mission 断言面全过（m1-1a 14/14、m2-1b 14/14 终态全绿，m3-closeout scrutiny＋
   user-testing 按契约执行）；main 复核三锚全过（T3 族 22 passed／owning_module 11 命中／NEVER-break
   原样 13 passed）；台账 verify_ledger rc=0。
4. **PR 合并号与 mergeCommit**：#665（c69b2f6，19:36:31Z）／#666（24f3fd9，20:59:49Z）；收档件 PR
   号随本包载体（开出后回填）。
5. **顺带处置记录**：窗内 7 帧红全定性闭环（CI 1＋QG 6；唯一施工回归=ruff format 4 文件，窗内
   已修重跑全绿；勘误指针：编制时点原读 9 帧，scrutiny r1 勘正 9→7，详见 §一.5.1）；
   1b 前置三查正式落字表收档补齐；VAL-PUB-004 十二条→13 条勘误随收档回执落字（#666 body 先行留痕）。
6. **遗留问题与指针**：命中段激活缺口两案选项→刀4/刀5（`evidence/knife1-closeout-2026-11-12/closeout-pack.md` §一.3.2）；tier 预留位专门批→刀10 后；台账 2 open 条目→刀4/刀5 收口；挂账⑦→刀5；
   QG NOT_READY 语义候选仍为未裁独立候选（范围冻结声明 §三，不定性）。
7. **经验教训**：diff 基线铁律（origin/main...HEAD）与 venv pytest 口径在 1a 实证有效；gh run list
   默认 60 行截断陷阱（本包改 --limit 300 全量扫描）；收档规矩 v1 首次跨刀复制执行顺畅（形态沿用
   两先例）。

---

## 第二件：未处理面普查（独立出具 · 只读 · 窗内采集）

> 采集窗＝2026-11-12T21:51:38Z → 21:52:00Z（UTC）；独立出具声明见档头。全程只读。

### 表 A：open PR 全表（采集时点 21:51Z）

口径：`gh pr list --state open --limit 100` 全量返回 **0 条**（无分页截断面）。

| PR | 标题 | 作者 | 开于 | CI 面 |
|----|------|------|------|-------|
| （无） | — | — | — | — |

全表 0/0。**窗内无在途物**（两刀 PR 均已 MERGED 且分支已删）。

### 表 B：open Issue 分类计数全表（采集时点 21:51Z）

口径：`gh issue list --state open --limit 300` 全量 **16 张**（无分页截断面）；分类＝按卡体职能判读
（普查口径）；逐张去向在第三件全表。

| 分类（普查口径） | 计数 | 卡号 | 簇说明 |
|------------------|------|------|--------|
| 刀计划卡 | 13 | #541–#553（刀0/0.5/0.6/1–10） | 模块化拆分规划面（2026-11-06 立）；#544（刀1）本包随件关单，#543/#542/#541 等按各自刀位滚转 |
| 验活宿主 | 2 | #602（H1 前门并发三单）、#652（A2 验签密钥分离） | 卡体明文「勿删，留痕」，平台验活留痕件 |
| 登记卡 | 1 | #661（exception-point-inventory 点位 12 引用已删文件登记，2026-11-12 立） | 文档债登记，非本刀触碰面 |

**合计 16**，与 API 返回条数一致。

### 表 C：全部分支全表（采集时点 21:51Z）

口径：`git ls-remote --heads origin` 全量（`git fetch --prune` 同步后观测）。

| 分支 | head SHA | 说明 | 对照 |
|------|----------|------|------|
| `main` | `24f3fd9440ba029921386987ee8ef34747433e30` | 默认分支 | ＝快照表头 main tip，一致；heads 全表仅此 1 条 |

两刀分支（fix/knife1-1a-mdar／fix/knife1-1b-mpub）已不在远端＝合并后删除兑付。

---

## 第三件：逐项去向表（每件 open 物三选一 · 禁裸挂）

> 三选一＝已闭／移交清单条号／按设计保留。覆盖第二件三表全部 open 物（0 PR＋16 Issue＋0 非默认
> 分支＝16 件）。无去向 open 物＝收档不成立。

| 条号 | 物 | 三选一 | 去向／依据 |
|------|----|--------|-----------|
| T-544 | Issue #544（刀1 计划卡） | 移交 orchestrator | 关单评论文案已备（本档 §一.7(a)），收档件合入后由 orchestrator 执行关单＋评论；本行＝移交载体 |
| T-541 | Issue #541（刀0 计划卡） | 按设计保留 | 规划面在册件；刀0（M-SPEC v2.1）已完成的收口销项归计划卡族自身节奏，非本刀触碰面 |
| T-543 | Issue #543（刀0.5 计划卡） | 按设计保留 | 刀0.5 交付物已全在 main（modules.toml＋契约测试，PR #555）；销项随计划卡族收口轮 |
| T-542 | Issue #542（刀0.6 前门基建） | 按设计保留 | 前门线独立卡，非本刀范围 |
| T-545 | Issue #545（刀2 计划卡） | 按设计保留 | 前置=刀1（本卡已收口）；开工随 mission 排程 |
| T-546 | Issue #546（刀3 计划卡） | 按设计保留 | 规划面在册件 |
| T-547 | Issue #547（刀4 M-DAR 挂账二期面） | 按设计保留（**本刀移交接收方**） | 接收：M-DAR 挂账七码（②-⑧）＋**命中段激活缺口案一**（error_class 入 findings 载荷，adapt/classify 均为其触碰面）＋tier 预留位专门批候选＋台账 contract_validation open 条目收口 |
| T-548 | Issue #548（刀5 M-PUB 退役批） | 按设计保留（**本刀移交接收方**） | 接收：M-PUB 挂账⑦（round_cap_bypass_publish 披露完备性实测验收）＋⑪ 退役窗口（双胞胎/轮询器）＋台账 kick_rerun_missing_target open 条目收口＋**激活缺口案二**（披露-only 语义 amendment，刀4/刀5 任一可落） |
| T-549 | Issue #549（刀6 计划卡） | 按设计保留 | 规划面在册件 |
| T-550 | Issue #550（刀7 计划卡） | 按设计保留 | 规划面在册件 |
| T-551 | Issue #551（刀8 计划卡） | 按设计保留 | 规划面在册件 |
| T-552 | Issue #552（刀9 计划卡） | 按设计保留 | 规划面在册件 |
| T-553 | Issue #553（刀10 文档收口） | 按设计保留 | 收口批在册；tier 预留位「刀10 后专门批」锚定此卡族 |
| T-602 | Issue #602（H1 前门并发三单验活） | 按设计保留 | 卡体明文「勿删，留痕」——平台验活宿主 |
| T-652 | Issue #652（A2 验签密钥分离验活） | 按设计保留 | 同上（2026-11-12 立，勿删留痕） |
| T-661 | Issue #661（exception-point-inventory 点位 12 引用登记） | 按设计保留 | 文档债登记卡（release-announce 残留行普查口径滞后），修复轮作业面既有，非本刀触碰面 |

（表 A 无 open PR 行；表 C 无非默认分支行。共 16 件全标注，无裸挂。）

**非 open 物去向补登（禁裸挂延伸面）**：
- **命中段激活缺口**（§一.3.2）＝非平台物但在途事项：挂账去向＝刀4/刀5（两案选项），登记载体＝本行
  ＋台账（后续 amendment 落字交收口刀），不在途无主。
- **台账 2 条 open 条目**（contract_validation／kick_rerun_missing_target）：在途披露中（披露不扣押
  设计态），cleanup_knife=刀4/刀5 各有收口刀位，非裸挂。
- **两刀分支**：已删（非 open 物）；合并后三件事兑付记录见 §一.1。
- **QG NOT_READY 语义候选**：未裁独立候选（范围冻结声明 §三），如实登记「待裁」，不计清零。

---

## 双向对平表（v1 第 5 条）

> 移交清单面＝本包 §一.7 交 orchestrator 清单＋两刀 PR body 的挂账/移交自报面；普查面＝第二件
> 三表 16 件 open 物＋非 open 物补登。

| 方向 | 条目 | 解释 |
|------|------|------|
| 清单有→普查无 | #544 关单动作＋Linear 登记卡回填 | orchestrator 执行面动作（收档件合入后），非 GitHub open 物——普查面定义差异，非幽灵；载体＝本档 §一.7 |
| 清单有→普查无 | 命中段激活缺口／tier 专门批／挂账码族（②-⑧、⑦、⑪） | 全为**未来刀位承接项**（刀4/刀5/刀10 后），不落当前 open Issue 面——去向已在第三件 T-547/T-548/T-553 行逐条锚定 |
| 清单有→普查无 | 台账 2 条 open 条目 | 台账面物（非 GitHub 面），第三件补登行在案 |
| 普查有→清单无 | 刀计划卡 12 张（#541-#543、#545-#553 除 #544/#547/#548 特注外） | 规划面在册件，§一.7 未逐条收编属清单收编面差异非孤儿——第三件已逐张标注「按设计保留」 |
| 普查有→清单无 | 验活宿主 2＋登记卡 #661 | 既有留痕件/文档债卡，非本刀清单义务面；第三件逐张有去向 |
| 双向锚定一致 | 两刀 PR＋分支 | 清单侧「MERGED＋分支已删」↔ 普查侧表 A 0 条＋表 C heads=1，一致 |
| 双向锚定一致 | main CI 绿 | 清单侧 §一.1 run 43305789435 success ↔ 21:51Z 窗内 `gh run list --branch main` 复读同值 |

**对平结论：双向通过**——普查 16 件 open 物全部有去向标注（无孤儿）；移交清单活项全部为非普查面物
且各有载体行锚定（无普查面幽灵）。**无无去向 open 物，收档成立。**

---

## 窗口后注（本包载体与自体披露）

1. **本包载体 PR**（fix/knife1-closeout，task_id=gh-544-closeout）在普查窗（21:52:00Z）**之后**开出
   ——窗口三表数字（0 PR/16 Issue/1 head）不含载体本体，属设计内时序（与首例样例窗后注②同款）；
   载体去向＝在途等合（现行腿 auto-merge，全绿自合），非裸挂。
2. **采集工具口径勘误预防**：本包 gh run list 窗口扫描显式带 `--limit 300`（首扫误用默认 60 行截断
   ——仅影响观察不落入本包数字；红帧读数以 300 行全量窗为准）；pr/issue list 均带显式 limit。
3. **验证如实降级声明**：本包无降级项——三锚复核为 main 检出实跑（非回放）；红帧定性全部基于
   gh API 实况（run view＋log-failed 直读）；无回放代实弹、无 blocked 代 passed。
4. main 检出复核面（临时 worktree）收包后即拆除，零残留；台账全程只读零写（G2 复核非写操作）。
