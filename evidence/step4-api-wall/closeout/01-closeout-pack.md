# 第四步收档包（交付物⑥ · VAL-CLOSE-001 · 三态区分＋固定提交锚＋可判定结论）

- **固定提交锚**：终态 `origin/main = 09c3950`（PR #839 squash merge commit，2026-11-24 MERGED——r4 修复批；前锚链 8147cea＝PR #833 F5 收档时点锚→f59b048＝PR #837 r1 修复批）；基线 `4185816`（第三步收尾）。本收档包全部证据按此锚链可复核；窗口增量＝8147cea..f59b048 20 件＋f59b048..0be7965 14 件（去重 29，见 08 号件 135 口径）＋0be7965..09c3950 12 件（08 号件 #839 窗行）；r5 修复批（fix-ut-m2-r4-generator-closure）锚句由收尾批统一前移至本批 merge commit（锚字段是单一 head 引用，本批不预写未合入 commit id——08 号件 #839 后继窗行与 ut-r4mech/ 六件为本批自身树留证）。两 TOML 登记真源自 8147cea 起至本批字节不变（r5 批零登记面触碰）。
- **收档时点**：2026-11-23（F5 收档窗口，f4 对抗复核收敛后）。
- **前置核验**：B1-B3 及全部 8 个施工 PR 均 MERGED 态核实（07 号件逐 PR 快照）；f4 收敛判定在案（adversarial/08 号件）。

## 一、可判定结论

1. **面墙执法面**：第四步目标（API 面契约执法四族——符号级 import/事件/制品/状态读＋uses＋混合变更守卫）**全部落地且红绿判例常驻**。守卫 stdlib-only 维持、判词只增不改（既有四判词零语义变更）、exit 0/1/2 语义不变、fail-closed 行为零变更。
2. **登记面**：两 TOML 真源 schema v4——16 模块 entry/api/events_consumed(+produced)/artifacts/state_reads/local_uses/probes 全键登记＋9 缝五要素复审（9/9 maintain）＋通配例外五要素＋暂留例外 1 条＋uncovered 12 条显式清单；modules.toml SYS-DOCS 26 件逐件改判、6 系统区 charter 终态；unresolved=0（files=998＝module 216＋syszone 782）。
3. **合入链**：8 PR 全 MERGED；guards→ci-ok→quality-gate→substrate-gate-suite→ruleset→auto-merge squash 全链留证（07 号件）；链非橡皮章（B1 真红拦截 5 commit 修复链在案）。
4. **对抗复核**：两轮异构（sonnet＋fable）收敛（VAL-ADV-001 判定：残余发现全部处于披露＋登记＋裁定通道闭环内）。
5. **回归**：四件套全绿——full-repo exit 0 violations=0／mission 套 334 passed／lint 双绿／契约套含于 mission 套（04/05/06 号件）。
6. **能力差异可解释**：基线 4185816→F5 时点锚 8147cea 累计 diff 106 件全部归入六大合同集（08 号件；终态锚链已前移 8147cea→f59b048→0be7965→09c3950，见头部锚句与修复批窗口增量表——closeout 面累计去重 135 distinct，08 号件 135 口径）；零业务/engine 源码/依赖/workflow 语义改动（报批内 #828 QG 修复除外，独立 CI-repair feature 契约锁定）。
7. **越界纪律**：全部施工 PR 零扩白名单/零改归属掩盖/零移动文件（13 号件五面核查）。
8. **对照表**：交付物①散文面定稿，26 项逐字段对平 ALL-MATCH（F5 时点）＋r2 计数级 17 项 ALL-MATCH（2026-11-24 修复批）＋r3/r4 复验器升级后 31 个 distinct 判据全 MATCH（check() 调用点 33 处、distinct idx 31——机械重数口径，见 28 号件实跑帧；判据 18/19 r4 原位升格＋28-31 四项新执法；缝方向列头统一 from→to、自环显式五处、消费边一览表全量登记、16 模块表消费方列 --impact∪seam 实跑执法——r3 user-testing 抓获的五格（:93 消费方残缺/:98 M-HOOK 边错证/:100 merge_board 幽灵消费/:14 M-PUB 幽灵消费方/:31,:43 缝方向列头互斥）与复验器两表整盲由 fix-ut-m2-r3-crosswalk-final 批收口）——r1 user-testing 抓获六格计数级漂移，全表 sweep 另扫获三同族格＋stale 守卫指纹格；r2 user-testing 另抓获缝方向两格（:38/:39）与复验器变异盲区；自变异重测 28 项 100% ALL-CAPTURED（27 号件）。**r5 批收口（fix-ut-m2-r4-generator-closure）**：r4 user-testing 第四轮抓获守卫 `_impact_event_carrier` 真缺陷（--impact event 边载体恒锚目标模块首个在册 workflow：M-CAP 边锚 droid-task.yml 生产侧 dispatcher、M-TIERS 全 producer 恒 ci.yml）＋四格＋复验器宣称夸大——守卫修后判例常驻（tests/test_api_scrutiny_fix_contract.py::test_impact_event_carrier_is_real_consumer_side_listener，红绿留证 ut-r4mech/01 号件）；11 号件表格主体改由生成器机械渲染（gen-crosswalk-table.py，两 TOML＋--impact 全 16 模块实跑＋缝登记三源推导；verify diff 闭环＋selftest 负对照内置已知坏 fixture 必须 exit 1——ut-r4mech/03 号件）；11 号件任一格篡改被 diff 结构性捕获（同 03 号件变异 1-3）。**r5 终验收口（2026-11-24，acc3dd2 树，synthesis-r5.json）**：verify/selftest 实跑 exit 0＋validator 独立双变异（计数格 9→8／载体格 M-HEAL→M-TIERS watchdog→ci.yml）均被 verify exit 1 捕获后还原绿＋--impact M-CAP/M-TIERS 载体实跑对平（M-CAP 边 exception-catcher.yml、M-TIERS 逐边真载体无恒 ci.yml）＋mission 套 335 passed——r4 第四轮指认面全部销案，VAL-CROSS-001 由态2 转态1 已验证（mission 计 29/29 断言全过）。

## 二、三态区分（已验证 / 未验证 / 不适用）

### 态1 已验证（VERIFIED，证据锚在案）

| 项 | 断言 | 证据 |
|---|---|---|
| 符号级 import 墙红绿 | VAL-SYM-001..005 | b1/ 全套＋契约 48 判例＋本次 02 号件 P1 行 |
| 事件/制品/状态/uses 墙红绿 | VAL-EVT/ART/STAT/USES-001..003 | b2/ 全套＋契约 59 判例＋本次 02 号件 E1/A1/P3/U1 行 |
| 兜底收窄＋单源化＋混合守卫 | VAL-SYS/SEAM/SRC/GUARD-001..002 | b3/ 全套＋本次 02 号件 P5/P6 行＋08 号件（b3） |
| 动态形态归类（缝/probes/显式未覆盖） | VAL-STAT-002 | probe_classification 5 entries＋12 uncovered＋判例 |
| 七类探针全矩阵复跑（终态锚） | VAL-PROBE-001 | 本次 closeout/02 号件九探针红绿 transcript |
| 守卫软化三篡改形态→契约红 | VAL-PROBE-002 | 本次 closeout/03 号件（含收口判例 tests/test_module_wall_ci_wiring.py::test_wall_guard_step_wired_exactly_once 恰等锁） |
| 真 PR 合入链逐 PR 快照＋合并记录 | VAL-CI-001 | closeout/07 号件（8 PR 全 MERGED＋checks＋squash commit） |
| skipping 合法不适用机器判定＋缺口清单成文 | VAL-CI-002 | closeout/14 号件＋closeout/10 号件 |
| 回归四件套（终态） | VAL-REG-001 | closeout/04（exit 0 violations=0）/05（334 passed）/06（lint 双绿）＋契约套含于 mission 套 |
| 累计 diff 106 件归类合同集＋否定面 | VAL-DIFF-001 | closeout/08/09 号件 |
| 对照表散文面＋26 项＋r2 17 项＋生成器机械闭环（r5：两 TOML＋--impact 全 16 模块实跑＋缝登记三源推导渲染；verify diff 闭环＋selftest 负对照 exit 1；任一格篡改被 diff 捕获） | VAL-CROSS-001 | closeout/11/12 号件＋生成器 gen-crosswalk-table.py（verify/selftest 实跑帧 ut-r4mech/03 号件）＋守卫载体判例（ut-r4mech/01 号件红绿）；**r5 终验通过（2026-11-24，synthesis-r5.json @acc3dd2：verify/selftest 实跑 exit 0＋validator 独立双变异（计数格/载体格）均 exit 1 捕获后还原绿＋--impact M-CAP/M-TIERS 载体实跑对平——态2 指认销账，已转态1 已验证）** |
| 全 PR diff 越界审计零案例 | VAL-CROSS-002 | closeout/13 号件 |
| 三合一连贯闭环（单次运行三判词同红） | VAL-CROSS-003 | b3-fix/02 号件（0eb367d 批留证）＋adversarial/04 号件活体 |
| 两轮异构对抗复核收敛 | VAL-ADV-001 | adversarial/01-08 号件（r1 修正→r2 复核→收敛判定） |
| 收档包本体＋固定锚＋三态 | VAL-CLOSE-001 | 本件＋closeout/ 全目录 |

### 态2 未验证 / 未闭合（NOT VERIFIED / OPEN——不宣布全面完成的依据）

| 项 | 状态 | 依据/去向 |
|---|---|---|
| mpub-resolver 共享解析器切换 | **报批未批＝不动**（VAL-SRC-002 达成口径＝报批包成文＋暂留例外登记，切换非本 mission 义务） | 报批包 evidence/step4-api-wall/b3/04 号件＋pending_exceptions 五要素（10 号件 A 节） |
| 12 条静态不可判定形态的收口 | 全部显式登记 uncovered，零收口（工程批次待排） | module-capabilities [probe_classification].uncovered＋closeout/10 号件 B 节 |
| 8 项裁定项（符号级×entry 收紧/wr YAML 化/--changes 接线 CI/状态读升级/--impact 推导面扩展/同模块状态读豁免/M-MERGE 宽前缀/引号体捕获） | 维持待裁态，零单边处置 | closeout/10 号件 C 节（F4 adversarial 03/08 号件归集） |
| P7 篡改探针的 CI 活体重放（在真实 PR 上注入三篡改形态验证 CI 落红） | 未执行（契约要求＝接线契约测试红，判例＋探针 transcript 已满足；活体 PR 级重放属可选增强，且会消耗 CI 配额） | closeout/03 号件（CLI 级红证）＋b1 批真红拦截链（链有效性旁证） |
| r3 第三异构复核轮 | 契约下限两轮已满足，r3 非必需（08 号件收敛判定） | adversarial/08 号件 |

**未闭合硬性缺口判定**：态2 五项中，**不存在阻断「第四步目标达成」的硬性缺口**——四项为登记/裁定/工程批次通道内的既定未闭合（契约明确按报批口径或显式清单承载），一项（活体重放）为超出契约最低要求的可选面。但按契约纪律（存在未闭合项即不宣布「全面完成」）：**本 mission 判定为「目标达成（契约断言面全绿），带显式未闭合清单收档」，不宣布全面完成。**

### 态3 不适用（NOT APPLICABLE，机器可判定）

| 项 | 不适用原因 |
|---|---|
| CI 链上各 skipping check（Coverage Audit/Full Regression/quota-sweep/Execute droid task 等） | 事件语境 if 门限定（schedule/dispatch/fail 帧），本 mission PR 语境条件为假——14 号件逐项锚 |
| 本地 uses 远端形态（owner/repo@ref） | 仓墙外设计豁免（B2 判例锁定豁免语义） |
| 三个 disabled_manually evolution workflow / ARC values / ruleset / branch protection / A3-A7 待裁项 | mission 禁动面零触碰（边界条款），不适用即不验证 |
| UI/浏览器面 | 本 mission 无 UI，验证表面＝守卫 CLI＋pytest＋gh 只读 |

## 三、交付物索引（六件全齐）

| # | 交付物 | 位置 |
|---|---|---|
| ① | 功能—模块—接口—消费方—验证方式对照表（真源两 TOML＋散文面＋26 项对平） | docs/specs/{modules,module-capabilities}.toml＋closeout/11/12 号件 |
| ② | 面墙规则/适配/契约测试/CI 接线 | scripts/check_module_wall.py＋tests/ 六契约件＋ci.yml guards 段（接线契约 tests/test_module_wall_ci_wiring.py） |
| ③ | 分批施工与能力差异记录 | b1/b2/b3/b3-fix/adversarial/ci-repair 各 00-index＋closeout/08/09 号件（基线 4185816→8147cea） |
| ④ | 正反探针＋CI 合入链＋回归证据 | 各批 01/03 号件＋closeout/02/03/07/04/05/06 号件 |
| ⑤ | 例外/未覆盖/风险/独立复核记录 | closeout/10 号件＋adversarial/03/08 号件＋[pending_exceptions]/[probe_classification] 真源 |
| ⑥ | 三态区分收档包（固定提交锚） | 本件 |

## 四、终态指纹（复核入口）

- 守卫：`python3 scripts/check_module_wall.py --full-repo` → exit 0, files=998, resolved(module=216 syszone=782), unresolved=0, violations=0（04 号件 transcript）
- mission 套：services.yaml commands.test_mission（11 件）→ 334 passed（05 号件 transcript）
- lint：`ruff check scripts/`＋`ruff format --check scripts/` → 双绿（06 号件 transcript）
- 历史锚：evidence/hardening-phase1-2026-11-20/{baseline-fingerprints,baseline-fingerprints-terminal}/ 未触碰（terminal summary.json sha256 89dc9dff…4ecd 与 B3 批 07-historical-anchors-post.sha256 一致）
