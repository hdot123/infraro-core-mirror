# F5 收档包目录（evidence/step4-api-wall/closeout/）

取证时点 2026-11-23（F5 收档窗口｜终态锚 8147cea）＋2026-11-24 r2 修复批（ut r1 VAL-CROSS-001）＋r3 修复批（ut r2 三发现：缝方向两格＋复验器盲区＋锚残留/指纹帧，见 24 号件；锚＝PR #838 合并 head 0be7965）＋r4 修复批（ut r3 收口：五格＋方向段统一＋复验器补盲三面＋虚假宣称改口＋增量窗口归类，见 29 号件；锚＝PR #839 合并 head 09c3950）＋r5 修复批（ut r4 收口：守卫 _impact_event_carrier 消费方真监听载体修复＋对照表机械生成闭环 gen-crosswalk-table.py＋r4 四格＋虚假宣称改口，见 29 号件续编 30 号件；锚＝本批 PR 合并 head）｜基线锚 4185816。

| 件 | 内容 | 断言 |
|---|---|---|
| 01-closeout-pack.md | 交付物⑥收档包本体：可判定结论＋三态区分＋交付物索引＋终态指纹 | VAL-CLOSE-001 |
| 02-probe-matrix-transcript.txt | 七类探针全矩阵复跑红绿 transcript（九探针＋P5 三态＋P6 双腿，worktree 隔离口径） | VAL-PROBE-001 |
| 03-probe002-tamper-transcript.txt | 守卫软化三篡改形态（‖| true / step if / continue-on-error）红绿 transcript＋收口前逃逸实证（逃逸帧为 scrutiny r1 在 8147cea worktree 注入实跑补录；F5 取证时点恰等收口未落地，逃逸形态由本件上半部收口后红证与补录绿证上下对照闭环） | VAL-PROBE-002 |
| 04-fullrepo-green.txt | 守卫 full-repo exit 0 violations=0（files=998 unresolved=0） | VAL-REG-001(a) |
| 05-mission-suite-green.txt | mission 测试套 334 passed（147.68s） | VAL-REG-001(b)(c) |
| 06-lint-green.txt | ruff check＋format --check 双绿 | VAL-REG-001(d) |
| 07-ci-merge-chain-evidence.md | 8 PR 全 MERGED＋B1-B3 全链走查（guards→ci-ok→quality-gate→substrate→auto-merge）＋checks 快照附录 | VAL-CI-001 |
| 08-diff-classification.md | 基线→终态累计 diff 106 件六大合同集归类（git name-status 机械推导，106/106 全归类）＋否定面核验＋区间外修复批窗口表（r4 补录/r5 增补 #839 窗＋135 去重口径） | VAL-DIFF-001 |
| 09-diff-filelist.txt | 106 件 name-status 全表（git diff 4185816 8147cea）＋区间外修复批窗口全表 | VAL-DIFF-001 |
| 10-exceptions-risks-uncovered.md | 暂留例外五要素＋uncovered 12 条＋8 裁定项＋待裁零触碰＋F4 结论链 | VAL-CI-002/VAL-CLOSE-001 |
| 11-crosswalk-table.md | 交付物①散文面：16 模块＋9 缝＋6 区＋事件/制品/状态/探针面全表（r5 起数据段由 gen-crosswalk-table.py 渲染） | VAL-CROSS-001 |
| 12-crosswalk-crosscheck.md | 对照表与 TOML 真源对平抽查历史帧（26 项字段级＋r2 计数级 17 项＋r3 判据 18-27＋r4 升级 28-31，终跑帧在案）＋r5 生成器闭环口径（对照表数据段主复验通道移至 gen-crosswalk-table.py verify＋selftest 负对照）＋14/14 宣称改口 | VAL-CROSS-001 |
| 12-crosswalk-r2-crosscheck.py.txt | 复验器固化件（r4 升级版：判据 1-27 全保留＋28-31＋18/19 升格；distinct 判据 31）——r5 起保留作历史帧与旁证通道，对照表数据段主复验＝gen-crosswalk-table.py verify | VAL-CROSS-001（历史帧/旁证） |
| 13-cross002-diff-audit.md | 全施工 PR 越界审计五面核查（零白名单扩张/零改归属掩盖/零移文件） | VAL-CROSS-002 |
| 14-ci002-na-reasons.md | CI skipping 项合法不适用机器判定清单＋执法面零跳过核验（r1 修：qa.yml:268 锚） | VAL-CI-002 |
| 15-scrutiny-r1-fix-record.md | scrutiny r1 修复记录：VAL-DIFF-001 blocking＋5 伴随项逐项机械真值与修法 | VAL-DIFF-001 修复续编 |
| 16-mission-suite-green.txt | 修复批 mission 套复跑 334 passed | VAL-REG-001(b)(c) 修复后复跑 |
| 17-fullrepo-green.txt | 修复批守卫 full-repo exit 0 violations=0 | VAL-REG-001(a) 修复后复跑 |
| 18-lint-green.txt | scrutiny r1 修复批 ruff check＋format --check 双绿 | VAL-REG-001(d) 修复后复跑 |
| 19-ut-r2-fix-record.md | user-testing r1 VAL-CROSS-001 修复记录：11 号件十计数格改值（六失败格带登记行锚＋sweep 三同族格＋stale 指纹格）＋12 号件 r2 增批 17 项 ALL-MATCH＋01 锚前移＋07 措辞修正＋回归复跑 transcript | VAL-CROSS-001 修复续编 |
| 20-mission-suite-green.txt | r1 修复批 mission 套复跑 334 passed | VAL-REG-001(b)(c) r1 修复批复跑 |
| 21-fullrepo-green.txt | r2 修复批守卫 full-repo 复跑双帧（add 前 1017/801 @ f59b048 时点帧＋add 后 1022/806 #838 分支头工作树帧；r5 措辞更正：1022/806 非合入态帧） | VAL-REG-001(a) 修复后复跑 |
| 22-lint-green.txt | r1 修复批 ruff check＋format --check 双绿 | VAL-REG-001(d) 修复后复跑 |
| 23-r3-mutation-retest.txt | r3 修复批复验器自变异重测：自建变异集 24/24 ALL-CAPTURED（自建集口径，r4 已标注）＋判据→捕获映射表 | VAL-CROSS-001 复验器闭合证据 |
| 24-ut-r2-findings-fix-record.md | user-testing r2 修复记录：缝方向两格改值（:38 M-DAR→M-PREP／:39 M-RPACK→M-RPACK）＋复验器升级（判据 18-27＋sys.exit(1)）＋锚残留清零（07:5/01:14）＋指纹帧如实标注 | VAL-CROSS-001/VAL-CLOSE-001 r2 修复续编 |
| 25-mission-suite-green.txt | r3 修复批 mission 套复跑 334 passed | VAL-REG-001(b)(c) r3 修复批复跑 |
| 26-lint-green.txt | r3 修复批 ruff check＋format --check 双绿 | VAL-REG-001(d) r3 修复批复跑 |
| 27-r4-mutation-retest.txt | r4 修复批复验器自变异重测：28 项变异集（r2 主 validator 14＋r3 五格直击 G1-G5＋两表全列/结构 7＋复验器本体 2）28/28 ALL-CAPTURED＋判据→捕获映射表 | VAL-CROSS-001 复验器闭合证据（r4） |
| 28-r4-verifier-live-run.txt | r4 升级版复验器实跑 transcript：33 判据（distinct 31）全 MATCH exit 0（判据 28-31 新执法＋18/19 升格帧） | VAL-CROSS-001 复验器闭合证据（r4） |
| 29-ut-r3-fix-record.md | user-testing r3 修复记录：五格改值＋方向段统一（列头 from→to 零例外＋自环显式五处）＋消费边表全量登记＋复验器补盲（28-31＋18/19 升格）＋24/19 号件虚假宣称改口＋01 号件态2→修后即真＋08/09 增量窗口归类补全＋step4-ut-crosswalk-fix 分支清理（r5 增补 ⑧ 节改口：12 件真值＋§1/§2 虚指更正＋本批树 transcript 缺席处置） | VAL-CROSS-001/VAL-CLOSE-001 r3 修复续编 |
| gen-crosswalk-table.py | 对照表数据段生成器（r5）：两 TOML＋守卫 --impact 全 16 模块实跑＋缝登记三源推导渲染 11 号件生成段；render/verify/selftest 三模式——verify＝「生成器输出 vs 11 号件在树文本 diff」闭环（任一格篡改 exit 1）；selftest＝内置三族已知坏 fixture 负对照（必须被结构性捕获） | VAL-CROSS-001 主复验通道（r5 起） |
| ut-r4mech/01-carrier-probe-red-green.txt | r5 守卫缺陷失败探针红→修→绿 transcript（_impact_event_carrier 消费方真监听载体；M-CAP 边 droid-task.yml→exception-catcher.yml、M-TIERS 恒 ci.yml→逐边真载体）＋判例常驻 tests/test_api_scrutiny_fix_contract.py | VAL-CROSS-001 守卫侧收口 |
| ut-r4mech/02-impact-full-matrix.json.txt | --impact 全 16 模块实跑帧（carrier 修后基线） | VAL-SYM-005 复验帧 |
| ut-r4mech/03-generator-closure.txt | 生成器闭环 transcript：render/verify/selftest 三模式实跑＋自变异 3 族（计数格/事件载体/缝方向）全部被 diff 捕获（exit 1）后还原绿 | VAL-CROSS-001 机械闭环证据（r5） |
| ut-r4mech/04-mixed-change-declaration.txt | r5 混合变更守卫声明留痕（--changes RED 无声明→GREEN＋NOTE 带声明） | VAL-GUARD-001 r5 复跑 |
| ut-r4mech/30-ut-r4-fix-record.md | user-testing r4 修复记录：守卫缺陷修法＋生成器设计＋r4 四格＋虚假宣称改口＋分支清理 | VAL-CROSS-001/VAL-CLOSE-001 r4 修复续编 |
| ut-r4mech/31-mission-suite-green.txt | r5 修复批 mission 套复跑（本批自身树帧） | VAL-REG-001(b)(c) r5 复跑 |
| ut-r4mech/32-fullrepo-green.txt | r5 修复批守卫 full-repo exit 0（本批自身树帧） | VAL-REG-001(a) r5 复跑 |
| ut-r4mech/33-lint-green.txt | r5 修复批 ruff check＋format --check 双绿（触及面） | VAL-REG-001(d) r5 复跑 |

## scrutiny r1 修复记录（2026-11-23，本目录第二落盘批）

- **08 号件 VAL-DIFF-001 blocking 修复**：pyproject.toml 归类行补入类2 配置子面（deptry `known_first_party` scoped 单条目，B3 #830，红绿锚 b3/10＋b3/11），两处「pyproject 零 diff」虚假声明消除；类2/类3/类4/类5 计数对平 `git diff --name-status` 机械真值（scripts 3M+1A＋pyproject 1M、workflows 2M、tests 区间 6M+7A＋wiring F5 自批标注、evidence 72A+10M 按目录 b1=10/b2=16/b3=15/b3-fix=17/ci-repair=6/adversarial=8）；新增「推导口径」段与「区间外自批披露」节。
- **02 号件**：两条首试校准失误腿（A1-red @v4 恒绿、P6-green 越前缀真红）标注 [SUPERSEDED]（头部标注块＋腿内行标注），正确腿指向后段 SHA-pinned／same-prefix 腿。
- **03 号件**：补录收口前逃逸实证——8147cea worktree 注入 ‖| true 实跑 7 passed（exit 0）transcript，收口后红证上下对照闭环。
- **12 号件**：首试 norm_list TypeError traceback 标注 superseded（方法帧缺陷，终跑 26/26 为准）。
- **14 号件**：stale 锚修正 qa.yml:151→268（Full Regression if 行；Coverage Audit :91 本就正确）。
- 修复本身零代码/零测试改动；接线恰等锁（tests/test_module_wall_ci_wiring.py）原样保持。
- 修复全记录与逐项机械真值：15 号件（scrutiny-r1-fix-record）；验证 transcript：16/17/18 号件。

## 七类探针 → 02 号件 transcript 行映射（VAL-PROBE-001 全矩阵）

| # | 探针类 | 红腿 | 绿腿 | 常驻判例承载 |
|---|---|---|---|---|
| 1 | 私有实现直连 | P1-red（M-HOOK/M-GOV 双归属＋符号名） | P1-green（登记符号 extract_linkback_anchor） | test_api_symbol_contract 48 例 |
| 2 | 未登记接口 | E1-red（workflow_run 未登记 producer）＋A1-red（未登记制品名）＋U1-red（未登记本地 uses） | P2-green（模块级整面合法形态）＋A1-green/U1-green 还原 | test_api_collab_contract 59 例 |
| 3 | 共享状态绕行 | P3-red（unregistered-state-read 含 M-EVO 归属） | P3-green 还原 | test_api_collab_contract |
| 4 | 动态调用绕行 | 归类面（pkgutil/__import__ 零静态判词＝预期，probes/uncovered 承载） | P4-green 还原 | probe_classification 契约判例 |
| 5 | 改登记自授权 | P5-state1 无声明红 | P5-state2 声明绿＋NOTE 留痕／state3 纯功能绿／state4 纯登记绿 | test_api_b3_contract 27 例 |
| 6 | 移文件改归属 | P6-red 跨 owner rename（boundary-crossing-rename） | P6-green 同前缀 rename | test_module_wall rename 判例族 |
| 7 | 跳过/软化守卫 | P7 三篡改形态全红（03 号件） | 真树 7 判例绿（收口后） | test_module_wall_ci_wiring 7 例（含 F5 恰等收口） |

## 施工摘要（F5 本批变更面）

- tests/test_module_wall_ci_wiring.py：守卫调用形态断言 `in`→恰等（‖| true 软化面收口，VAL-PROBE-002；两处 docstring 更正，断言零削弱——恰等是严格强化）。
- evidence/step4-api-wall/closeout/：14 件收档材料（本目录）。
- 零守卫脚本/登记 TOML/workflow 改动。
