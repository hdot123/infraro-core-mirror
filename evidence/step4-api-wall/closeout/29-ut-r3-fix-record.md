# 29 · user-testing r3 修复记录（VAL-CROSS-001 第三轮收口：五格＋方向段统一＋复验器补盲三面＋虚假宣称改口＋锚/指纹/归类/清理 · doc-only）

- **触发**：m2 user-testing r3（validation synthesis round=3，树锚 0be7965≡b91e14a tree 67658f55）判定 VAL-CROSS-001 fail（28 passed/1 failed）。四族证据：①11 号件五格（:93 消费方残缺/:98 M-HOOK 边错证/:100 merge_board 幽灵消费/:14 M-PUB 幽灵消费方/:31,:43 缝方向列头与行写法互斥＋方向段自矛盾）；②复验器两表整盲（16 模块表 cells[5] 零引用、消费边一览表整表零执法）＋判据 18 双序接受＋判据 19 两登记面互对＋判据 27 出口契约仅文本自检；③修复记录自身 4 处虚假宣称（24 号件）；④23 号件「14/14 ALL-CAPTURED」与 r2 主 validator 原始证据（14 applied 12 survived）矛盾。
- **收口策略**：升级为全表机械闭环——判据面扩至 33 项（新增 28-31＋18/19 原位升格），消费边一览表从「抽查 8 行」扩为「--impact 全量并集＋缝全集 20 对期望行全量登记」，自变异集扩至 28 项（含两表全列变异＋整行删除＋复验器本体变异）100% 捕获。全部改值以 tomllib＋--impact 实跑＋grep 三源机械重数为準。

## ① 五格＋方向段（11 号件；tomllib/--impact/grep 机械真源）

| 格 | 修前（错值） | 修后（真值＋依据） | 机械依据 |
|---|---|---|---|
| :93 | `--impact M-CAP` consumers=[M-EVO] | consumers=[M-EVO, M-MERGE] | `--impact M-CAP` 实跑=[M-EVO(api), M-MERGE(event Droid Task Executor)] |
| :98 | `--impact M-CAP` event 面 ✓ | 改写：M-HOOK 是 producer 侧（events_produced），--impact 只推导消费面；本行经 M-CAP dispatch=[droid-task]×M-HOOK produced=[droid-task] 双端对照核验（--impact M-CAP 不含 M-HOOK＝结构性事实） | `--impact M-CAP` 实跑 consumers=[M-EVO, M-MERGE]，M-HOOK 不在其中 |
| :100 | merge_board 消费 board_sync_parse（自模块 entry 面） | board-sync.yml:227 `from board_sync_parse import` 动态加载自闭环（缝 board-sync-frontdoor-inline-parse 承载）；merge_board.sh 零引用 | `grep -c board_sync_parse scripts/merge_board.sh`=0；board-sync.yml:227 实锚；selfheal-bootstrap.yml:73-76、exception_catcher 同族拉取形态 |
| :14 | M-CAP（…）、M-PUB（linkback 校验） | M-CAP（--impact M-HOOK 唯一登记消费方 [M-CAP]）；M-PUB 幽灵消费方删除 | `--impact M-HOOK` 实跑=[M-CAP(api symbols＋event)]；M-PUB 六 paths 全文 grep extract_anchor/linkback/fetch_comments=0 hit（r3 04 号件 B 节） |
| :31,:43 | 列头「提供方→消费方」与 9 行登记同向书写互斥；方向段自矛盾（「唯一例外」段与「常例」段不能同真） | 列头改「from_module→to_module（消费方→提供方）」；evo-to-cap 行改 M-EVO→M-CAP（与登记 from→to 逐字同向）；自环五行统一「M-X→M-X」显式（「内」写法停用）；方向段整段重写（零例外、列头退役说明、判据 18 逐字口径） | tomllib direct_connection 九对 (from,to)：evo-to-cap M-EVO→M-CAP、hook-to-evo M-HOOK→M-EVO、obs-to-evo M-OBS→M-EVO、dar-lead M-DAR→M-PREP、自环×5（M-MERGE/M-PUB/M-RPACK/M-MERGE/M-GOV） |

- 顺手补三格（判据 28 two-way 检查抓获的缺失消费方声明）：16 模块表 M-EVO 行消费方补 M-RPACK（mirrors.toml 状态读）；M-PREP 行补登记方向（dar-lead 缝＝M-DAR→M-PREP from→to，--impact 不推导缝面）；M-HOOK 行删 M-PUB 后保留唯一消费方 M-CAP。
- 消费边一览表整表重做（r3 指认整盲面）：标题改「--impact 可推导面**全量登记**」；8 行→13 行【r5 改口标注（R4-C1）】「8 行→13 行」系修前措辞误计——本批实际表 24 数据行（r3 修复批时点；r5 生成器渲染后 27 行，events 行按登记边逐行展开），13 匹配任何真实计数；修前文本原样保留作历史帧，行数真值以生成器渲染为准（补 M-CAP→M-EVO api 面 inflight_cap.py:634/640、M-HOOK→M-EVO api 面 extract_anchor.py:29、M-OBS→M-EVO 缝 ci_health_check.sh:23-31、M-DAR→M-PREP 缝 droid-review-lead.yml:437、11 条 events 面 workflow_run 行、M-DAR→M-PUB artifacts 行 droid-review-lead.yml:578）；scanner.py→evolution_scanner.py 简写锚改正（注册文件实名）；:98 行保留为 dispatch 双端对照行。

## ② 复验器补盲（12-crosswalk-r2-crosscheck.py.txt 升级：判据 1-27 全保留＋28-31 新增＋18/19 原位升格＋出口契约升格）

- **判据 28（16 模块表消费方列执法）**：整表切分（r3 版零切分），逐行 MOD_TOKEN 抽取 cells[5] 模块 token；对每模块实跑 `check_module_wall.py --impact`（subprocess＋--probe-root 显式传根＋memo 缓存 16 次 0.7s/次）＋缝面并集（[[direct_connection]] to=mid 的 from 端，自环除外）；phantom token（named∉live∪seam）判 MISMATCH。r3 主 validator 抓获的 M-PUB 幽灵消费方类缺陷从此该列零死角。
- **判据 29（消费边一览表整表执法，四列分检）**：①边列方向 token（A→B）：consumer-side face（api/state_reads/artifacts）验 A∈--impact B 实跑；events face 验「A 的 events_consumed producers 名单中存在名字，其承载 workflow 归属模块 B」（modules.toml paths owner 三源对平）；events_produced→dispatch 双端键（与 r3 同）；seam face 验 [[direct_connection]] 注册同向；②消费形态列 file:line 锚逐条验证（文件存在〔剔除 .worktrees/archive-pre-cutover/.venv 等〕＋行号在界＋**引用行含 cell 点名全部符号**——any→all 语义，防改名符号搭车）；③--impact 推导列：`consumers=[…]` 精确集合等价实跑、`consumers 含 X` 成员性实跑、`含 X？否` 负断言实跑；events/seam face 行必须带 scoping claim（三种形态之一）；④29b：board-sync 自环行专检（merge_board 零引用＋:227 锚指向真 import 行）；⑤29c：期望边全量枚举（--impact 全 16 模块实跑并集 20 对＋非自环缝 4 对）↔ 表行对集合，缺行即红（整行删除死刑）。
- **判据 18 升格（严格逐字）**：r3 版 direction_forms 对非自环缝接受正反两序（任写 A→B 或 B→A 都 MATCH）＋evo-to-cap 反转钉死——方向写反仍绿。r4 版表行方向格必须与登记 `(from_module, to_module)` **逐字相等**，零例外；「M-X 内」变体停用。
- **判据 19 升格（读表文本）**：r3 版 id 集合比较的两个集合都来自登记（dc_by_id ↔ seam_review）——表行整行删除后仍 MATCH。r4 版 id 集合从**表行文本**提取，三集合（表行↔direct_connection↔seam_review）等价＋per-row verdict 表格↔登记对平；整行删除必红。
- **判据 31（出口契约真行为断言）**：r3 版判据 27 只自检 `"sys.exit" in src` 文本存在性。r4 版判据 31 在 tmp 目录构造变异表副本（16→15 模块）＋微型检查脚本实跑，断言 exit=1——MISMATCH→exit 1 成为被测行为而非文本声明。
- **fail-closed 出口维持**：任意 MISMATCH → sys.exit(1)；判据 1-16 原语义零变更，17 断言面保留（r2 时点帧口径）。

## ③ 自变异重测（27 号件；目标 100% 捕获达成）

- 变异集 28 项＝r2 主 validator 全 14 applied（A1/A2/B1/B2/B3/C1-C4/D1/D2/D3/D5/CTRL）＋r3 g1 五格直击（G1-G5）＋两表全列/结构变异 7（COL-16MOD-CONSUMERS／COL-EDGE-IMPACT-CLAIM／COL-EDGE-ANCHOR／COL-EDGE-ANCHOR-SYMBOL／SEAM-ROW-DEL／EDGE-ROW-DEL／EDGE-TABLE-WIPE）＋复验器本体变异 2（EXIT-SWAP／MISMATCH-DETECT-SWAP，软化后对坏表实跑验证出口契约真执法）。
- 结果：applied=28 caught=28 survived=0 **ALL-CAPTURED**（r2 基线帧 14 applied 2 caught 12 survived → r4 28/28 全捕获）；transcript＋判据→捕获映射表落 27 号件。
- 23 号件虚假宣称处置（如实改口，不删历史帧）：:5-6「14/14 ALL-CAPTURED」改口为「该 14/14 帧系**复验器文件自测口径**（以 23 号件内自建变异集为準）；r2 user-testing 主 validator 独立实跑 14 变异 2 捕获 12 存活（r2-main-checks/02 号件）——两帧数值并存如实标注，12 存活盲区由本批 27 号件 28/28 闭合」；:8「applied=24」补注「自建集 24＝主 validator 14＋flow 存活族 10，非主 validator 全套复跑」。

## ④ 修复记录诚实化（24 号件四处＋19 号件 :43 同步；全部改口为真实口径，不删历史文本）

| 处 | 修前（虚假宣称） | 修后（真实口径） |
|---|---|---|
| 24:31（§④ 修复面） | 「修复面＝…九件：修订 6…＋新增 3」 | 「12 件实际 diff（3a77033..b91e14a：8 M＋4 A，`git diff --name-status` 机械重数）——修前文本『九件』漏计 21 号件 M 改与 00/07/11/12 内修订重入；r2 修复批 PR #838 全窗 f59b048..0be7965＝14 件（5 M＋9 A）」 |
| 24:32（§④ 回归判定） | 「复验器本体 27/27 ALL-MATCH exit 0」 | 保留（本批树复验为 33 个 check() 调用点/distinct 31 判据全 MATCH【r5 机械重数口径】，历史帧如实标注采集时点 b91e14a；27/27 为当时判据总数，非虚假）＋「自变异重测 24/24 ALL-CAPTURED（23 号件）」补「自建变异集口径，主 validator 独立 12 存活盲区由 r4 批 28/28 闭合」 |
| 24:21（§② 自变异重测） | 「24/24 ALL-CAPTURED」直陈 | 补口径标注：「24＝主 validator 14 applied＋flow 存活族 10 项自建集；23 号件 :5『14/14』与 r2 主 validator 实测（12 survived）矛盾——r2 独立帧为准，本盲区 r4 修复批以 28/28 闭合（27 号件）」 |
| 19:43 | 「可判定结论第 8 条与态1 表对照行同步为『26 项＋r2 13 项 ALL-MATCH』」 | 「…同步为『26 项＋r2 17 项 ALL-MATCH』」（r2 实际判据 17 项；12 号件 r2 节 transcript 17/17 为机械证据，「13 项」系笔误） |

- 24 号件头部触发节 r3 项如实标注：「本件三发现修复于 3a77033..0be7965（#838）落地；r3 复核（0be7965 树）证实 12 号件升级版仍存两表整盲＋方向双序＋出口文本自检三缺陷＋本件 §④『九件』『14/14』两处虚假宣称——由 r4 修复批（fix-ut-m2-r3-crosswalk-final）收口」。

## ⑤ 01 号件 VAL-CROSS-001 行＋口径对齐（态2→态1 或修后即真两段式）

- **态1 表 VAL-CROSS-001 行（:34）**：修前「对照表散文面＋26 项＋r2 17 项对平（计数级全收口）｜closeout/11/12 号件（ALL-MATCH×2）」→ 修后「对照表散文面全表机械闭环（26 项字段级＋r2 17 项计数级＋r3/r4 复验器 33 个 check() 调用点/distinct 31 判据全 MATCH【r5 机械重数口径】；28 项自变异 100% 捕获，27 号件）｜VAL-CROSS-001 **态2（本修复批验证后转态1）**→ 修后即真态（r4 复验器全 MATCH＋28/28 ALL-CAPTURED 在案，27/28 号件）」——按修复验证后转态1 口径标注，引用证据锚 27/28 号件。
- **:16 可判定结论第 8 条**：补「r3 user-testing 复核抓获 12 号件升级版仍存两表整盲（16 模块表消费方列/消费边一览表）＋判据 18 双序接受＋判据 27 出口文本自检三缺陷；r4 修复批（fix-ut-m2-r3-crosswalk-final）以判据 28-31＋18/19 升格收口，33 个 check() 调用点/distinct 31 判据全 MATCH【r5 机械重数口径】＋28 变异 ALL-CAPTURED（27/28 号件）」。
- 终态锚声明：01:3 锚句仍为「终态 origin/main = f59b048（…前锚 8147cea…）」——本批 PR 合并后该锚句由收尾批统一前移至本批 merge commit（锚句字段是单一 head 引用，本批不预写未合入的 commit id；:34/:16 两处已按本批树 0be7965＋本批 PR 对齐口径）。

## ⑥ 增量 diff 归类补全（08/09 号件；两窗口 `git diff --name-status` 机械重数）

- **8147cea..f59b048（20 件，#835/#837 两批）**：19 A（closeout/00-18 号件＋12-crosswalk-crosscheck.md 等 evidence 面）＋1 M（tests/test_module_wall_ci_wiring.py——F5 恰等收口自批，08 号件类4 已有标注行）。全部落合同集：19 A→类5 证据面（closeout 子目录 F5/scrutiny-r1 修复批），1 M→类4 契约/测试面（F5 自批行，非基线区间）。**类5 closeout 小计**：F5 收档批 14 A＋scrutiny r1 修复批 6 件（15/16/17/18 新增 4＋00/02/03/12/14 修订 5＋12 号件内改）。09-diff-filelist 增补段＝下附 20 行 name-status 全表。
- **f59b048..0be7965（14 件，r1/r2 修复批 #838）**：5 M（00/01/07/11/12 号件修订）＋9 A（12-crosswalk-r2-crosscheck.py.txt／19/20/21/22/23/24/25/26 号件新增）。全部 closeout 面证据件→类5 证据面（ut r1/r2 修复批小计）；**零代码/测试/登记面文件**（`git diff f59b048 0be7965 -- docs/specs scripts tests .github src pyproject.toml`＝空，机械核验）。
- 08 号件头部增「区间外修复批窗口（closeout 面）」一节两窗口行级归类表＋推导口径（每窗口一个 uniq -c 命令，计数 106→106＋20＋14＝140 累计可解释：106 基线合同集＋34 closeout 修复批全类5/类4 自批）；09 号件尾部追加两窗口 `git diff --name-status` 全表（20＋14 行）。

### 附：f59b048..0be7965 全表（14 行）
```
M	evidence/step4-api-wall/closeout/00-index.md
M	evidence/step4-api-wall/closeout/01-closeout-pack.md
M	evidence/step4-api-wall/closeout/07-ci-merge-chain-evidence.md
M	evidence/step4-api-wall/closeout/11-crosswalk-table.md
M	evidence/step4-api-wall/closeout/12-crosswalk-crosscheck.md
A	evidence/step4-api-wall/closeout/12-crosswalk-r2-crosscheck.py.txt
A	evidence/step4-api-wall/closeout/19-ut-r2-fix-record.md
A	evidence/step4-api-wall/closeout/20-mission-suite-green.txt
A	evidence/step4-api-wall/closeout/21-fullrepo-green.txt
A	evidence/step4-api-wall/closeout/22-lint-green.txt
A	evidence/step4-api-wall/closeout/23-r3-mutation-retest.txt
A	evidence/step4-api-wall/closeout/24-ut-r2-findings-fix-record.md
A	evidence/step4-api-wall/closeout/25-mission-suite-green.txt
A	evidence/step4-api-wall/closeout/26-lint-green.txt
```

### 附：8147cea..f59b048 全表（20 行）
```
A	evidence/step4-api-wall/closeout/00-index.md … 18 号件（19 A：00-18＋12-crosswalk-crosscheck.md 全目录 F5 收档＋scrutiny r1 修复批）
M	tests/test_module_wall_ci_wiring.py（F5 VAL-PROBE-002 恰等收口自批，类4 F5-own 行）
```
（全 20 行逐行表落 09 号件增补段；19 A 逐行＝git diff --name-status 8147cea f59b048 原样输出，不再重复散文转写）

## ⑦ 顺手：step4-ut-crosswalk-fix 分支清理（r3 遗留）

- 本地 step4-ut-crosswalk-fix（b91e14a，已 squash 进 0be7965，tree 哈希一致 67658f55 机械核验）→ `git branch -d`；远端 origin/step4-ut-crosswalk-fix → `git push origin --delete`（squash 合入后清理，PRE-DELETE 核验 state==MERGED #838）。工作分支 step4-ut-crosswalk-final 承接本批。

## ⑧ 零代码面声明与验证

- 修复面＝evidence/step4-api-wall/closeout/ 六件：修订 4（11/12/24/19 号件；08/09 增补段落计入修订合计见下）＋新增 3（27 变异重测 transcript／28 复验器实跑 transcript／29 本件＋回归 transcript 合并件）。其中 12-crosswalk-r2-crosscheck.py.txt 为原件升级（判据 1-27 断言面全保留＋28-31 新增＋18/19 原位升格）。零 scripts/／tests/／docs/specs/／.github/／src 改动；登记 TOML 零触碰（五格改表侧＋消费边表侧重做，正本零动）。【r5 改口标注（fix-ut-m2-r4-generator-closure 批，机械重数 `git diff --name-status 0be7965 09c3950`＝12 件：9 M＋3 A）】本件实为 12 件 diff 窗（r4 修复批 PR #839：修订 9 件＝00/01/08/09/11/12/19/23/24 号件＋新增 3 件＝27/28/29 号件）——修前文本「六件」漏计 08/09/23 号件修订重入与 27/28 号件新增（12 号件亦升级，计入 9 M 内）；修前「新增 3（…29 本件＋回归 transcript 合并件）」中「回归 transcript 合并件」措辞不实：29 号件未内嵌任何回归 transcript，回归复跑见下条与 25/26 号件（r2 批件）。
- 回归四件套复跑（本批终态树）：守卫 full-repo exit 0 violations=0＋mission 套 334 passed＋ruff 双绿（scripts/ check＋format，本批零 Python 触及面）＋复验器本体 33 判据（distinct 31）ALL-MATCH exit 0（28 号件）。【r5 改口标注】修前本条宣称「29 号件 §1 帧 files=1026 module=216 syszone=810」与「29 号件 §2 mission 套 334 passed」——29 号件实无 §1/§2 节（全文仅 ①-⑧ 节），该两处为虚指；且 files=1026/syszone=810 是**父树 0be7965 的帧**（本批终态树含本件自身等 12 件 diff，帧值为 1029/813），修前「本批终态树」措辞对不上任何一帧真实值。r4 user-testing 判定「行为本身为真（validator 与 g3 在本树各自复跑全绿），缺的是本批自身树留证」；r5 批补录：本批树（fix-ut-m2-r4-generator-closure）回归 transcript 落 ut-r4mech/31/32/33 号件（mission 套／full-repo／lint 三件，本批自身树实跑帧；收尾批修正：修前误写 04/05/06——04 号件实为混合变更守卫声明留痕，r5 终验 minor finding 指认）。transcript 不存在引用已删除，补本批自身树 transcript 如上。
- 越界纪律：五格改值以 tomllib＋--impact 实跑＋grep 三源重数为据；消费边表行全部带 file:line 实锚；复验器增判据全部指向登记正本/守卫实跑机械重数；无白名单扩大/归属改判/移文件。
