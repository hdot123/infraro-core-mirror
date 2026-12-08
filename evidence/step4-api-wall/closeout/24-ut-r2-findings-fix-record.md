# 24 · user-testing r2 修复记录（缝方向两格＋复验器盲区闭合＋锚残留清零＋指纹帧如实标注 · doc-only）

> 【r3/r4 补记（2026-11-24，fix-ut-m2-r3-crosswalk-final 批）】本件三发现修复在 3a77033..0be7965（PR #838 squash，两窗累计 14 件）落地；r3 复核（0be7965≡b91e14a tree）证实：①12 号件升级版复验器仍存两表整盲（16 模块表消费方列 cells[5] 零引用／消费边一览表整表零执法）＋判据 18 对非自环缝双序接受＋判据 27 出口契约仅 "sys.exit" 文本自检三缺陷；②本件 §④ 修复面计数「九件」与自变异重测「24/24」两处宣称与机械真值不符（真实口径见 §④ r4 改口与 §② 补注）；③11 号件仍存五格（:93/:98/:100/:14/:31,:43）与方向段自矛盾。以上全部由 r4 修复批收口（29 号件＋27/28 号件），本件原文作为历史帧保留。

- **触发**：m2 user-testing r2（validation synthesis.json round=2，树锚 3a77033）三发现：①VAL-CROSS-001 残余——11 号件两个预存量缝方向格与登记矛盾；②VAL-CROSS-001 复验器盲区——12 号件 r2 复验器无 sys.exit(1)（MISMATCH 仍 exit 0）且对命名格大面积盲（主 validator 14 变异 12 存活＋flow validator 32 变异 20 存活）；③VAL-CLOSE-001 回归——07:5/01:14 两处「终态 8147cea」残留＋21 号件指纹标「活值」实为 add 前帧。
- **根因定性**：①两格为 #835 原始 authoring 与登记端点错位（registry 自 #788 未变，ND-1/ND-2 预存量非修复引入）；②复验器判据面窄（判据 8/13/4 只对计数不成员性、无方向列判据、判据 17 只断 module==216）＋无 fail-closed 出口；③01:3 锚句前移后未同步 01:6/07:5 的「终态」用词；21 号件实测于 git add 之前（守卫只数 tracked），「活值」标注为采集时点误标。

## ① 缝方向两格改值（tomllib 机械真源；登记 `[[direct_connection]]` from/to 零触碰）

| 格 | 修前（错值） | 修后（登记真值） | 机械依据 |
|---|---|---|---|
| :38 dar-lead-calls-engine-scripts | 「M-DAR 内」 | 「M-DAR→M-PREP」 | module-capabilities.toml:680-681 from=M-DAR to=M-PREP（跨模块）；与 16 模块表行 16「dar→prep 缝」同件自洽恢复 |
| :39 tests-import-private-submodules | 「SYS-TESTS→模块」 | 「M-RPACK→M-RPACK」＋语义栏注「tests 树＝锁载体，非登记端点」 | module-capabilities.toml:694-695 from=to=M-RPACK；契约测试锁端点∈module_ids，SYS-* 恒不可能为端点（SYS-TESTS 系统区行「对外面 —」自洽恢复） |

- 随批增「缝方向口径」节（缝表下方）：本表方向列以登记同向书写（from→to＝消费方→提供方），唯一例外 evo-to-cap-bare-import 行按列头「提供方→消费方」语义（r2 ND-3 cosmetic 裁定）；自环两形态并存（三行「M-X 内」＋tests 行显式「M-X→M-X」）；复验器判据 18 按此约定逐行编码。
- 顺手修正 11 号件消费边一览 ND-4 stale 锚：「wrapper.py:16」（文件不存在）→「scripts/droid_review/adapt_validated.py:14」（实际 import 行，机械核验）。

## ② 复验器升级（12-crosswalk-r2-crosscheck.py.txt 原件升级，判据 1-17 全保留＋18-27 十项新判据＋sys.exit(1)）

- **fail-closed 出口**：任意 MISMATCH → `sys.exit(1)`（0 全对／1 有 MISMATCH）；判据 27 自检 sys.exit 存在性＋出口契约随批锁定。修因：r2 版无任何 sys.exit/raise（变异测试实证 MISMATCH 帧恒 exit 0），不可作 CI 门。
- **十项新判据**（12 号件 r3 节全表）：18 缝方向逐行（登记同向＋evo-to-cap 反转例外＋自环两形态，端点∈module_ids）｜19 缝 id 集合＋verdict 逐行 ↔ seam_review.entries｜20 producer 逐名精确序列（判据 2 计数版升格）｜21 M-HOOK .sh 逐名成员性（判据 8 升格）｜22 三 headline 数字复锁（15/9/9）｜23 制品 name 骨架＋op 成员性（占位符归一后逐字；判据 4 升格）｜24 16 模块表行内计数七格（M-CAP symbols/M-RPACK 5 条/M-TIERS actions/上传 3/M-DAR 上传2+下载1/M-PUB 载体/M-MERGE 名单 7）｜25 headline 对（16 模块＋6 系统区）＋SYS-DOCS 26 件双锚（zone 描述＋表字面＋modules.toml docs/ paths=29）｜26 M-MERGE 8 workflow＋通配 27（.yml 实数三源等值）＋M-RPACK anchor×4｜27 指纹帧双帧一致＋出口契约自检。
- **判据 17 改判据口径**（stale 格修复）：「守卫指纹活值」描述改「时点帧口径」——module=216 两帧一致＋unresolved=0 两帧一致为断言面；files/syszone 随 evidence 取证件结构性漂移不锁（commit 不含自身合并 commit，锁 files=HEAD 不可满足）；12 号件 r2 节判据 17 行与 19 号件 §①c 同步改写。
- **自变异重测**：r2 全套变异集重跑——主 validator 14 applied 变异＋flow 存活族 10 项＝24/24 **ALL-CAPTURED**（r2 基线帧 14 applied 12 survived → r3 24 applied 0 survived）；transcript＋判据→捕获映射表落 23 号件。【r4 改口标注】「24/24」系**自建变异集口径**（23 号件内自建集，非主 validator 独立复跑）；23 号件 :5「14/14」与 r2 主 validator 实测（14 applied **2 caught 12 survived**，r2-main-checks/02 号件）矛盾——独立帧为准，该盲区由 r4 修复批以 28/28 ALL-CAPTURED（27 号件，含 r2 全 12 存活项转 CAUGHT）闭合。

## ③ VAL-CLOSE-001 回归三处

- **07 号件 :5**：「终态锚：origin/main = 8147cea」→「终态锚（本件取证时点）……收档包终态锚已前移至 f59b048（01 号件锚句，#837 合并）——本件锚＝F5 取证窗口时点帧，非当前终态」。
- **01 号件 :14**：「基线 4185816→终态 8147cea」→「基线 4185816→F5 时点锚 8147cea……终态锚已前移至 f59b048」（与 ：3 锚句自洽）；:67 交付物③行保留 8147cea（b1-b3/ci-repair 区间锚语义，非终态宣称）。
- **21 号件**：原帧如实标注为「采集时点帧」——文件头部注明 git add 之前实跑（守卫只数 tracked files，不含本批新增 5 件）；追 add 后同树复跑帧 files=1022＝216＋806（双帧留证）；11 号件指纹格改时点帧写法「files=1017＝module 216＋syszone 801 @ f59b048（21 号件实测帧；本批新增取证件后分支头帧 files=1022＝216＋806）」。19 号件 §①c/12 号件判据 17 行「活值」措辞同步清除。【r5 措辞更正】本行与 19 号件 §①c 的「合入态」措辞按分支帧口径更正——1022/806 是 #838 分支头 3a77033 工作树帧，非任何 origin/main 提交值（#838 实际合入 0be7965＝1026/810）。

## ④ 零代码面声明与验证

- 修复面＝evidence/step4-api-wall/closeout/ 九件：修订 6（00/01/07/11/12/19/21 内七处）＋新增 3（本件 24＋23 变异重测 transcript＋25/26 回归 transcript，计 24/25/26 三件）；其中 12-crosswalk-r2-crosscheck.py.txt 为原件升级（判据 1-17 全保留）。零 scripts/／tests/／docs/specs/／.github/／src 改动；登记 TOML 零触碰（缝方向改表侧，正本 from/to 不动）。【r4 改口标注】「九件」与本批实际 diff 不符——`git diff --name-status 3a77033 b91e14a` 机械真值＝**12 件（8 M＋4 A）**（九件漏计 21 号件 M 改与 00/07/11/12 内修订重入）；r2 修复批 PR #838 全窗 f59b048..0be7965＝**14 件（5 M＋9 A）**。
- 回归判定面复跑（本修复批终态树）：mission 套 334 passed（25 号件）＋守卫 full-repo exit 0 violations=0（21 号件 POST-ADD 帧）＋ruff 双绿（26 号件）；复验器本体 27/27 ALL-MATCH exit 0（采集时点 b91e14a 树帧；r4 升级版为 33 个 check() 调用点/distinct 31 判据全 MATCH，28 号件——r5 机械重数口径）；自变异重测 24/24 ALL-CAPTURED（23 号件，自建集口径——r4 改口见 §②）。
- 越界纪律：缝方向改值以 tomllib 读正本为据；无白名单扩大/归属改判/移文件；复验器增判据全部指向登记正本机械重数，零硬编码表格值（唯一字面锚＝指纹帧 21 号件 transcript 数字，双帧留证可复核）。
