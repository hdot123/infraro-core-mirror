# fix-m1-closeout-anchors 卷宗（r7 收尾锚定批，2026-12-07）

## 卷首口径

- **清点/修复日期**：2026-12-07（r6 PASS 之后、M2 计划书消费之前；防 r6 三类 minor 传导进计划书）。
- **基线**：仓 `/Users/[USER]/infraro-core`，HEAD `7d074aa2947170acd9aae82967e5d7235ad0b28c`（全程不变，收工 gate 帧 rc=0）。
- **修复来源**：r6 synthesis（`validation/m1-census/user-testing/synthesis.round6.json`）newFindingsForOrchestrator 的 minor 清单＋VAL-PLAN-002 输入面路径缺陷；本卷即该清单的消费执行记录。
- **数据源**：本目录四卷宗＋`fix-m1-ut-round5.md`＋missionDir `validation/m1-census/user-testing/flows/dependency-blocked-r5.json`＋`synthesis.round5.json`＋`docs/governance/external-parts-registry.md`＋`webhook-scripts/trigger-ci-droid.sh`（仓/活双载体）＋`src/infra_core/engine/evolution_heartbeat.py`。
- **执行铁律**：r6 点名的「re-anchor last, replay after final edit」——六锚重锚放本批**最后一步**（全部插入完成后），终稿后再逐行回读一遍（§三帧）。

## 二、修复清单（三类，逐项对照 r6 suggestion）

### ① 六锚 off-by-one＋两卷宗矛盾

- **r6 铅引**：census-blocked-faces.md `:117/:128/:132` 引 initiator `:409/:411/:413/:415/:421/:422`，当前 425 行态实为 `:410/:412/:414/:416/:422/:423`（r5 修复轮读回帧取于 424 行态、被其自身尾插失效，连续两轮 −1 偏移）。
- **r7 实测**：本批在 initiator 卷宗落差异 #15（`:365` 旁注批，新增 1 行）后，initiator 终态 **426 行**，尾区再 +1——六锚终态实位＝`:411/:413/:415/:417/:423/:424`。
- **执行顺序**（铁律兑现）：initiator 两处行内更正（§三 A1/A2）→ initiator 差异 #15 插入 → initiator 收工自验行改写（全部插入完成）→ **最后**：blocked-faces `:93` 直改＋`#12` 行 r7 注记＋`#13` 新增行＋§六锚表 initiator 行六值重锚＋`:130` baseline 锚 r7 复验注记 → **终稿回读帧**（§三帧 3，六行内容逐行回读全对）。
- **两卷宗矛盾消除**：r6 时点 initiator `:425` 声明「六锚已按 425 行态重锚」而 sibling 实载旧值；r7 后 initiator `:426`（收工自验行）声明 426 行终态六锚位，blocked-faces `:118`（#13 行）与 §六锚表同值（`:411/:413/:415/:417/:423/:424`）——声明与实态一致，矛盾消除。

### ② 43 站点列表 JSON 路径修正（VAL-PLAN-002 重放矩阵输入面）

- **缺陷**：多面引「`flows/dependency-blocked-r5.json` 的 unregisteredLiveCallSites 段」时把断言名写进中括号当对象键取值（下称旧形，本卷以散文转述、不重复字面）——该文件 `assertions` 是**数组**（2 元素：`[0]`=VAL-BASE-003、`[1]`=VAL-CENSUS-003），按对象键取值解析不了；43 处清单真路径＝`assertions[0].unregisteredLiveCallSites`，44 条含 1 注释行（43 条 `isLive=true`；r6 synthesis 已点名）。
- **r7 更正落点（全部）**：
  | 面 | 位置 | 更正 |
  |---|---|---|
  | baseline-inventory-p10.md | `:249`（I-10 处置格）、`:262`（BS-16 分类节注记，含全路径形）、`:296`（与旧 47 分母关系段）、`:303`（§四）、`:311`（§五） | 五处引注全改 `assertions[0]` 形＋r7 注记（注记用散文描述旧形，不携带字面） |
  | fix-m1-ut-round5.md | `:32`、`:34` | 主引注改 `assertions[0]` 形＋r7 注记（散文转述旧形）；:34 同步落点句补「r7 更正为 `assertions[0]` 数组取值形」 |
  | synthesis.round5.json | `newFindingsForOrchestrator[2]`（SCOPE DECISION NEEDED 段） | 引注改 `assertions[0]` 形＋r7 correction 句（英文，散文描述旧形缺陷）；JSON 重写后 `json.load` 校验通过、顶层结构与 24 键不变 |
- **零残留断言（rg 帧见 §三帧 8）**：仓内 `evidence/baton-recovery-phase10-2026-12/*.md` 对旧取值形字面**零命中**（rg exit 1；本卷 §二②表内对旧形的描述一律用散文转述，不携带字面，故本卷自身也不含该字面）——修正记录：本卷初稿 §二②表曾以代码字面携带旧形两次，违反「rg 断言零残留旧形」验收判据，已改散文转述并以 `rg -c` 复扫零命中帧固化。missionDir 面残留命中 7 处，**逐一核为非引注**：`features.json`/`synthesis.json:98`/`synthesis.round6.json:98`/`flows/baseline-r6.json:206,286,287`＝r6 时点对本缺陷的**记录文本**（描述缺陷本体，按 AGENTS 既往 handoff 更正纪律 append-only、不回写历史），`library/user-testing.md:171,:207`＝指导语（:207 本身就是教「真实路径是 assertions[0]」的更正条目），两个 validator handoff＝validator 会话历史（更正纪律不回写）。二者均不再构成可误用的引注面：r6 记录文本同时载有正确形。

### ③ minor 锚批（r6 suggestion 清单逐项）

| # | 项 | 落点 | 执行 |
|---|---|---|---|
| 1 | initiator `:365` 内联注 `:360` 指向修正 | initiator D 表 E4 行（`:365`）证据格旁注「对齐本表 E8 行上方 :360」 | 改「:365 即本行」＋r7 注记；` :249` 自锚同点句补「r7 同点复核仍为 :365」（帧 A1/A2） |
| 2 | baseline §2.1 TD-17/ET-02 行补 `:784` | `:114` TD-17、`:131` ET-02 | 宿主列改 `:56,247-261,784`＋「r7 补 `:784`…与 §3.2 行口径一致」注记（§3.2 同 ID 行 `:203/:220` 已有 `:784`——r6 minor「两表不一致」消除；帧 4） |
| 3 | §六 trigger-ci-droid.sh:784 重复行去重 | 原 `:345` 与 `:355` 两行字节相同 | 删 `:355` 行（保 `:345`）；基线 389→388 行；帧 5（该锚全卷仅 1 行） |
| 4 | R5 命令 cell 自含化 | `:372` R5 行 | 替换指令形「同 R4 命令把 `{0,70}` 换 `{0,8}`」改自含完整命令（`rg -c --hidden -e … webhook-scripts/ | awk -F: '{s+=$NF} END{print s}'`＋全根版）；实放帧：44／75（44+30+1+0）＝原 stated，两形同值（帧 6） |
| 5 | R18 第二段命令补文件参数＋`:553` aside 修正 | `:386` R18 行 | `sed -n '545,554p'` 补 `src/infra_core/engine/evolution_heartbeat.py` 文件参数；actual 列 `:553` 改 `:551`（实测 `:551`＝INFRA-1314 注释起行、`:553` 是续行）；`:546` 守卫调用行不变（帧 7） |
| 6 | dependency `:261`「仓 786+ 行 vs 活 1448 行」实数 | `:261` H6 行 | `wc -l` 实测：仓副本 **926** 行、活副本 **981** 行（「1448 行」是 trigger-droid.sh 的载体行数误窜）；行内更正＋r7 注记（帧 9） |
| 7 | dependency 3a env cell ci-complete 守卫头键名注记 | `:140` H6 行 env 列 | 原列「守卫/env `X-CI-Token`」把守卫头当 env 键；改列 `pass-environment-to-command` 六条目 `envname` 实测值 `CI_PR_NUMBER/CI_BRANCH/CI_SHA/CI_STATUS/CI_REPO/ECHO_DROID`（hooks.json 白名单字段逐条回读帧，零 value 泄漏——五 payload＋一 header `ECHO_DROID`；帧 10） |
| 8 | blocked-faces `:93` E2 锚 `:42`→`:43` | `:93` 册面依据句 | 「册面 `:42`」改「E1 `:42`／E2 `:43`」——registry HEAD 逐行回读：`:42`＝CF `webhook` worker（原 E1）、`:43`＝CF `wangguan` worker（原 E2）（帧 11） |

## 三、写定数字重放帧（本批全部直改的逐行回读帧）

| 帧 | 命令 | stated | actual | 判定 |
|---|---|---|---|---|
| 1 | `wc -l` 四卷宗＋fix-r5 卷（本批开工前） | initiator 425／blocked-faces 140／dependency 341／baseline 389／round5 130 | 同左 | 一致（r6 时点实态） |
| 2 | A1/A2：`awk 'NR==365'`／`NR==249` initiator（编辑后） | `:365` 旁注现指 :365、`:249` 含「r7 同点复核仍为 :365」 | 同左（rg -o 命中两串） | 一致 |
| 3 | **终稿回读帧（六锚）**：`for n in 411 413 415 417 423 424; do sed -n "${n}p" census-initiator-fresh.md; done`（initiator 426 行终态，最后执行） | :411＝面五自评、:413＝已知件覆盖核对、:415＝`## 证据锚索引`、:417＝行表首行（面一）、:423＝UT-r1、:424＝UT-r2 | 六行逐行回读全数命中目标内容 | 一致 |
| 4 | `rg -n 'r7 补 ` :784`' baseline` | `:114`（TD-17）、`:131`（ET-02）两行 | 114/131 | 一致 |
| 5 | `rg -n 'trigger-ci-droid\.sh:784' baseline` | 恰 1 行（`:345`） | 恰 1 行 | 一致（重复行已去重） |
| 6 | R5 自含命令实放（仓根）：`rg -c --hidden -e 'droid exec' -e '/dispatches' -e 'gh pr merge' -e 'gh workflow run' -e 'DROID_BIN.{0,8}exec' -e '"gh", "workflow", "run"' webhook-scripts/ \| awk -F: '{s+=$NF} END{print s}'`；全根版（根列 `webhook-scripts/ src/ cf/ actions/`） | 44；75 | 44；75 | 一致（自含形与原替换指令形同值） |
| 7 | `sed -n '545,554p' src/infra_core/engine/evolution_heartbeat.py \| sed -n '7p;9p'`＋`grep -n '_dispatch_throttled(SCANNER_WORKFLOW)' …` | `:551`＝INFRA-1314 注释起行；`:546`＝守卫调用 | 同左 | 一致 |
| 8 | 零残留扫描：仓 `evidence/baton-recovery-phase10-2026-12/*.md` 旧取值形字面 rg（中括号内写断言名的引注形） | 零命中 | 零命中（exit 1）；正确形 `assertions[0].unregisteredLiveCallSites`：baseline 2、round5.md 1（`:32`） | 一致 |
| 9 | `wc -l webhook-scripts/trigger-ci-droid.sh`＋活副本同命令 | 仓 926／活 981 | 926；981 | 一致 |
| 10 | hooks.json H6 白名单字段回读（python3 逐键，零 value） | env 注入 6 条 `envname`＝CI_PR_NUMBER/CI_BRANCH/CI_SHA/CI_STATUS/CI_REPO/ECHO_DROID（五 payload＋一 header ECHO_DROID）；守卫 match＝header X-CI-Token | 同左 | 一致 |
| 11 | `sed -n '42,43p' docs/governance/external-parts-registry.md` | `:42`＝E1 webhook 行、`:43`＝E2 wangguan 行 | 同左 | 一致 |
| 12 | 收工后行数：`wc -l` 四卷宗＋round5.md | initiator **426**／blocked-faces **141**／dependency **342**／baseline **388**／round5.md **130** | 同左 | 一致 |
| 13 | `baseline-inventory-p10.md:305` 复验（blocked-faces `:130` 引锚） | 移交句仍在 `:305` | 同左（本批基线编辑全在 `:305` 后区段） | 一致 |
| 14 | dependency #15/#16 拆分自检：`awk NR==315/316`＋#15 行含 ⑤ | #15 五项齐、#16 三项齐、两行独立 | 同左（初稿曾把旧 #15 残体并进 #16 行，帧内拦下并当场拆回） | 一致 |
| 15 | `synthesis.round5.json` JSON 校验＋结构 | `json.load` 通过、`round=5 status=fail`、顶层 24 键、newFindings 9 条 | 同左 | 一致 |

## 四、差异与登记节

1. **r6 铁律的第三次兑现**：r6 时点六锚已是连续第二轮 −1 偏移（r5 修复轮读回帧先于其自身尾插执行）。本批把「重锚放最后＋终稿回读」作为硬顺序执行——blocked-faces 六值重锚在其全部插入（#13 行等）之后落笔，终稿回读帧（帧 3）在 blocked-faces 自身 +1 行（140→141）**之后**仍全对（六锚指向的是 initiator 而非 blocked-faces 自身，blocked-faces 自身行数变化不影响 initiator 锚）。
2. **initiator 终态 426 行（非 425）**：r6 铅引与特性描述按「425 行态」推六锚实位（:410/:412/:414/:416/:422/:423）；本批依既定 minor 清单在 initiator 落差异 #15（+1 行）后，六锚终态实位再 +1（:411/:413/:415/:417/:423/:424）。这不是对 r6 实测的反驳——r6 对 425 行态的测量（帧 12 前态）与本批对 426 行态的测量相容；:365/:249 两处行内加长不增行、#15 新增 1 行，逐行回读佐证。
3. **写操作审计（commandsRun 全量纪律）**：本批写入类工具调用共 **17 次**（Edit 15＋Create 1＋JSON 重写 Execute 1），全部逐条登记于 handoff commandsRun；计数 ≤ 条目数（自检通过）。写入面全部在允许清单内：仓内 `evidence/baton-recovery-phase10-2026-12/` 四卷宗＋fix-r5 卷（未跟踪取证目录）、missionDir `validation/`（synthesis.round5.json）、missionDir `library/census-gotchas.md`（补录条目，missionDir 内允许写）。零 tracked 文件修改（gate 帧），零生产面触碰。
4. **不回写历史面**：`features.json`、r6 synthesis、`flows/baseline-r6.json`、两个 validator handoff 中对旧路径形的记录文本**不改**——AGENTS 更正纪律（2026-12-06 scrutiny r2 裁定）：对既往 session 产物 append-only；对本人当期产物的更正留痕。这些文本同时载有正确形（assertions[0]），不构成可误用引注面。本卷对旧形的全部提及均为散文转述（验收判据「rg 断言零残留旧形」以仓内卷宗字面扫描为准，帧 8）。
5. **staging 通道零使用**：本批全部编辑经 Edit 工具直写落位（missionDir 文件与仓内 evidence 未跟踪文件均可直写，r3 gotchas 记的「仓内未跟踪文件路径掩码」本批未复现——Read/Edit 直达成功，未走 `$TMPDIR` staging）。

## 五、完整性自评

- **本批还有没有漏改的面？** r6 suggestion 清单 11 项逐项对照（§二③表）：11/11 落地。第①类（六锚+矛盾）3 处载体（initiator 收工行、blocked-faces §六、blocked-faces #12/#13）全改；第②类（43 清单路径）扫仓内+missionDir 全部引注面，5+2+1=8 处实引注全改、7 处记录文本按纪律保留并逐一定性；第③类 8 项逐一落地。逐项核法＝每个改点落位后 rg/awk 回读（§三帧 1-15）。
- **怎么核的？** 每处直改后用 rg/awk 逐行回读落盘态（不信编辑回显）；行数变化用 wc -l 终测；跨卷宗锚（baseline:305）逐一复验；JSON 重写后 json.load＋结构对照；收工跑 read-only-gate.sh（帧见 §三帧 16＝handoff commandsRun）。
- **stated limit**：本批零 CF/gh/平台面操作；E15/E16/账号1/R1 待核面不属本批范围（前轮卷宗口径不变）。

## 六、证据锚索引

- 六锚终态：`evidence/baton-recovery-phase10-2026-12/census-initiator-fresh.md:411,:413,:415,:417,:423,:424`（426 行态；逐行回读帧＝本卷 §三帧 3）。
- blocked-faces 重锚落点：`census-blocked-faces.md:118`（差异 #13）、`:129`（§六锚表 initiator 行）、`:93`（E2 锚）、`:9`（行数 426）、`:131`（round5 卷锚 r7 注记）、`:130`（baseline `:305` 复验）。
- baseline 直改落点：`baseline-inventory-p10.md:114,:131,:249,:262,:296,:303,:311,:345(去重后),:372(R5),:386(R18)`（388 行态）。
- dependency 直改落点：`census-dependency-verify.md:140,:261,:315-316`（342 行态）。
- 43 清单正本：`~/.factory/missions/f6e1c1c3-e086-4656-a0c7-ccbcc59852ed/validation/m1-census/user-testing/flows/dependency-blocked-r5.json`（`assertions[0].unregisteredLiveCallSites`，44 条/43 live）。
- r5 synthesis 更正：`…/user-testing/synthesis.round5.json` `newFindingsForOrchestrator[2]`（JSON 校验帧＝§三帧 15）。
- missionDir 补录：`library/census-gotchas.md`「r7 收尾锚定批后的现行行号图」条目（2026-12-07；记录四卷宗终态行数 426/141/342/388 与六锚终态 `:411/:413/:415/:417/:423/:424`，供 M2 plan-author 与 validator 消费）。
- 双载体实测：`webhook-scripts/trigger-ci-droid.sh:784`（仓 926 行）／`~/.factory/webhook/scripts/trigger-ci-droid.sh:805`（活 981 行）；`src/infra_core/engine/evolution_heartbeat.py:546,:551`。
- 登记册死证：`docs/governance/external-parts-registry.md:42,:43`。
- 收工 gate：`bash ~/.factory/missions/f6e1c1c3-e086-4656-a0c7-ccbcc59852ed/scripts/read-only-gate.sh` rc=0（HEAD 7d074aa 不变；tracked clean；untracked 仅允许清单内两类）。
