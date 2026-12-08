# 第十阶段 M1 · user-testing r5 收敛修复卷宗（fix-m1-ut-round5，第六轮）

## 卷首口径
- 日期：2026-12-07；基线 HEAD `7d074aa2947170acd9aae82967e5d7235ad0b28c`（恒定，开工与收工各验一次）
- 触发：`validation/m1-census/user-testing/synthesis.json` round 5（1 failed：VAL-BASE-003 两缺陷＋裁定注记落地＋顺带锚批；r5 铁律＝**重放纪律终版**：从卷宗文本自身贴入 shell 重放（非意图命令）、记 as-printed 退出码与输出——r4 卷宗自己在同表描述了反斜杠管道缺陷却留三行同形，是五轮同断言五次宣告完成五次不成立的根因）
- 写入面：仅 `evidence/baton-recovery-phase10-2026-12/` 四卷宗＋本卷宗；零 commit/branch/PR；已跟踪文件零修改
- 方法：Read/Grep/Execute 只读取证；编辑直落仓内 `evidence/` 路径；每处编辑后 `sed -n`/`grep -n` 逐行回读落盘态
- 落位后行数（六轮终态，`wc -l` 实测）：baseline-inventory-p10.md **389**（前 381）、census-initiator-fresh.md **425**（前 424）、census-dependency-verify.md **341**（前 338）、census-blocked-faces.md **140**（前 138）、本卷宗新建
- `dispatch-snapshot-p10.json` 未触碰（20700 字节，SHA `dccb119a…` 保持）

## 一、VAL-BASE-003 缺陷1修复（分母口径同卷两说 → 单一口径 24 新/71 总）

分母单一口径（§3.4 新增廿四条、全量 47＋24＝71）已在全部陈述处统一；改前十三处（:166/:172/:246/:247/:249/:251/:278/:296/:303/:311）与改后行号见 §二 重定位表。逐处落地：

- **:166 §三 起点**：「§3.4 合计十三条」→「§3.4 合计二十四条（BS-10 九＋BS-15 四＋BS-16 十一）；全量分母＝47＋24＝71（终态口径，全卷统一）」＋BS-16 增补来路一句。
- **:172 §3.1 workflow 行**：「HEAD 独立枚举另发现 9 条」→「另发现 24 条…（BS-10 九条＋BS-15 四条＋BS-16 十一条＝§3.4 NEW 廿四条，全量分母 47＋24＝71；r5 同口径更正：本行「9 条」原指 BS-10 九条…）」。
- **:246 I-08**：「全量＝47＋§3.4 新增十三条…＋BS-16 十一条…＝71」→「全量＝47＋§3.4 新增廿四条（BS-10 九＋BS-15 四＋BS-16 十一）＝71」。
- **:247 I-09 处置格**：「入 §3.4 全量清单（合计十三条）」→「（BS-10 九条＋BS-15 四条，与 BS-16 十一条合计廿四条）…合并为 HEAD 派发面全量分母（47＋24＝71）」。
- **:249 I-10 处置格**：枚举帧注「15＝8 调用＋6 tests 断言＋1 runbook 文档示例，r6 分解更正」；分母「47＋13＋11＝71」→「47＋24＝71（终态口径，全卷统一）」；分类节注记换两连裁全文（见下）。
- **:251 §3.4 节头**：「（BS-10 九条＋BS-15 四条〔…〕；VAL-BASE-003 修复）」→「（BS-10 九条＋BS-15 四条〔…〕＋BS-16 十一条〔r4/五轮增补 NEW-14..24〕；VAL-BASE-003 修复）」——BS-16 名入节头。
- **:278 BS-16b 段尾分母口径**：「§3.2 四十七条＋§3.4 NEW 十三条…＋NEW-14..24 十一条＝71」→「§3.2 四十七条＋§3.4 NEW 廿四条…＝71」。
- **:280 BS-15 台账尾**：「十三条登记的分母＝BS-10 九条＋BS-15 四条」→ 补「（§3.4 全表现含 BS-16 十一条合计廿四条，全量分母 47＋24＝71）」。
- **:296 与旧 47 分母的关系**：分母句已带「廿四条…＝71」；分类口径引注改指 BS-16 分类节注记＋43 处清单位置。
- **:303 §四**：「§3.4 合计十三条，I-08/I-09 口径同步升级为『全量＝47＋§3.4 十三条』」→「BS-15 时点 §3.4 合计十三条；r6 终态：§3.4 含 BS-16 十一条合计廿四条，I-08/I-09/I-10 口径同步升级为『全量＝47＋§3.4 廿四条＝71』」＋BS-16 句补 43 处清单落点。
- **:311 §五 #1**：「全量＝47＋§3.4 十三条」→「全量＝47＋§3.4 廿四条＝71」；分类节注记换两连裁全文；「分母口径终态＝47＋13＋11＝71」→「47＋24＝71（I-08/I-09/I-10 同步；r6 同步：43 处仓内写动作不计入已裁、非分母）」。
- **I-09/I-10 矛盾消除**：I-09 处置格原指「§3.4 十三条＝全量分母」（与 I-10 的 71 矛盾），改后两行同指 47＋24＝71；I-09 格内明写「与 BS-16 十一条合计廿四条」。

### 分母口径裁定注记（大哥 2026-12-06 两连裁）落地

写入 §3.4 BS-16 分类节（改前「分类节注记」扩为两连裁全文）：

> **重跑（rerun）与取消（cancel）＝对已有 workflow run 的发起动作，计入分母（大哥 2026-12-06 两连裁之一：rerun/cancel 计入；另一连裁：约 43 处仓内 GitHub issue/PR/label/check-run 写、git push、Linear/PostHog/Sessions-API POST 等仓内写动作**不计入**本分母——该 43 处清单位于 r5 synthesis `validation/m1-census/user-testing/flows/dependency-blocked-r5.json` 的 `assertions[0].unregisteredLiveCallSites` 段（r7 注记：本行原引写法把断言名当对象键取值（中括号内写断言名形），解析不了——`assertions` 是数组，`assertions[0]` 即 VAL-BASE-003 元素；r6 synthesis 点名，r7 收尾锚定批更正本卷引注），属**非分母、已裁**面，本卷不逐条登记，施工期处置面另行呈裁）**

同步落点：I-10 处置格、§四 :303、§五 :311、「与旧 47 分母的关系」段——四处引注一致，均注明「非分母、已裁、清单引 r5 synthesis unregisteredLiveCallSites 段」（r7 更正为 `assertions[0]` 数组取值形——r7 收尾锚定批，基线卷宗五处与 fix 卷宗 :32 一并更正）。43 处清单本体不复制入卷（零选择性摘录，以 synthesis 段为正本）。

### 编辑后 §七／§六 按 ID 单元格重定位

行号移动（+8 净增：§七 R4/R5/R14/R16 行内加长＋§六补 8 行＋节头扩注）：全部被引 ID 行按 ID 单元格重新定位并逐行回读，禁偏移平移：

| 锚 | 改前 | 改后（389 行落盘态） | 回读判据 |
|---|---|---|---|
| TD-17 §3.2 行 | :203 | :203 未漂（编辑点全在其后） | `grep -n 'TD-17 \|' 宿主列含 :56,247-261,784` |
| ET-02 §3.2 行 | :220 | :220 未漂 | 同上 |
| §六 锚索引节头 | :320 | :320 未漂 | `grep -n '^## 六、证据锚索引'` |
| §六 BS-16 六宿主行（新增） | — | :349-355 区间（+trigger-ci-droid 双载体行 :345） | `grep -n 'NEW-14 rerun 调用行'` 等 |
| §七 节头 | :355 | :363 | `grep -n '^## 七、写定数字重放帧'` |
| §七 R4 行 | :364 | :372 | `grep -n '^| R4 '` |
| §七 R5 行 | :365 | :373 | `grep -n '^| R5 '` |
| §七 R13 行 | :374 | :382 | `grep -n '^| R13 '` |
| §七 R14 行 | :375 | :383 | `grep -n '^| R14 '` |
| §七 R16 行 | :377 | :385 | `grep -n '^| R16 '` |
| §七 R18 行 | :379 | :387 | `grep -n '^| R18 '` |
| §六 baseline 接口锚（blocked-faces 引用） | :305 | :305 未漂（+8 全部发生在 :305 之后） | `sed -n '305p'`＝受阻面移交句 |

## 二、VAL-BASE-003 缺陷2修复（反斜杠管道形 5 帧不可重放 → as-printed 可重放）

**根因机制（r5 铁律验证）**：卷宗 Markdown 表格 code span 内的 `\|`（反斜杠＋管道）在渲染态与源码字节**都**是反斜杠＋管道两个字符；从卷宗文本贴入 shell 后，`\|` 不是管道——rg/git grep -E/grep -E 把它当**字面竖线**，整条管道断掉，命令返回 0 行 exit 1。r4 卷宗 R13 判定列自己写了「反斜杠管道形逐字重放返回 0/0/0/0」却在其前四行留 R4/R5/R14/R16 同形——五轮同断言五次宣告完成五次不成立的根因。

**修复**：全部命令改 R13 的 `-e` 多模式形或纯管道形；§七表内 code span 的管道符一律改**裸 `|`**（GFM 表格 cell 内 code span 中的裸管道不切列——本卷 R14 行七格完整性已验；改后源码字节与渲染态一致，逐字贴入 shell 即意图命令）。逐帧：

| 帧 | 改前形（as-printed 返回） | 改后形（as-printed 实测） | r6 重放帧 |
|---|---|---|---|
| R4（:372） | `rg -n --hidden 'a\|b\|…' roots \| wc -l` → **0**，exit 1 | `-e 'a' -e 'b' …` 六模式形 | 逐字贴入＝**89**，exit 0；逐根 -c：49/39/1/0 |
| R5（:373） | 无自持命令（「同上命令把 {0,70} 换 {0,8}」继承 R4 破形） | R5 行重写为自持说明（同 R4 命令换 `{0,8}`） | 逐字贴入＝**75**（44＋30＋1＋0），exit 0；webhook-scripts 单根＝44 |
| R14（:383） | `grep -cE 'a\|b\|c'` → **0**，exit 1；且不圈行集会把 §3.2 同名 5 行混入 | §2.1 小节范围形：`sed -n '/^### 2.1 …/,/^### 2.2/p' … \| awk -F'\|' '($2 ~ /^ TD-/ …) && $0 !~ /子行/' \| grep -c -e …`（awk 正则 `/^\| (TD\|MR\|ET)-/` 形另证不可用：`\|` 贴入 shell 后打碎 awk 模式/动作边界，实放 30 假阳性；改 `$2 ~ /^ TD-/` 字段锚形，全命令零反斜杠管道） | 逐字贴入＝**5**，exit 0；全文件行集形＝10（5＋5，两表各 5） |
| R16（:385） | `git grep -n -E 'a\|b\|…'` 两条 → **0/0**，exit 1 | `-e` 五模式形＋`-e '/rerun-failed-jobs["]' -e '/rerun["]' -e '/cancel["]'` 三模式形 | 逐字贴入＝**17**；URL 形＝**15**（8 调用＋6 tests＋1 runbook 示例），exit 0 |
| :278 URL 扫描（正文） | `'(/rerun-failed-jobs\|/rerun\|/cancel)["]'` 同破形 | 同 R16 三 `-e` 形 | 同上 15 |
| R1（:369） | `grep 'a\|b'`（BRE 下可工作，但形不一致） | 统一 `-e` 形（注明 BRE `\|` 恰可工作、两形同值、为跨引擎一致改形） | 3，exit 0 |

**URL 扫描分解更正**：15＝**8 调用**（handlers :133/:198、watchdog :268/:536/:569/:651/:851、quality-gate :346）＋**6 tests 断言**（watchdog_contract :420、handlers_workflow :187、heal_probe :365、merge_dag :707/:710、qg_contract :235）＋**1 runbook 文档示例**（`docs/guides/cancel-on-pr-closed.md:89` 围栏内示例命令，非执行体）——原「8＋6」漏计第 15 行；:278 正文、I-10 枚举帧注、R16 行三处同步。

**§七 code span 管道规范化**：R1/R4/R6/R6b/R7/R8/R10/R11/R12/R13/R14/R16 十二行 code span 内 `\|` 全部改裸 `|`（机械替换仅限 backtick 对内；叙述文字保留）；R13/R14 判定列的更正史引述 `\|` 保留（非可执行命令，是缺陷记录）。§三 NEW-10 行内 shell 引文 `$(command -v droid \|\| echo …)` 同步改裸 `||`（该处是脚本源码引文，非重放命令，规范化为一致性）。全文残余 `\|` 恰 3 处，均为「更正史」叙述引述（:278 缺陷说明、:363 节头声明、:389 自证声明），零可执行命令携带。

## 三、顺带锚批

1. **blocked-faces :127 六锚 +1 重锚＋时点标签**（initiator 424→425 行时点；r5 点名 :408/:410/:412/:414/:420/:421 各偏 −1，r4 修复轮误判「:420/:421 之前未漂移」）：面五自评 :408→**:409**、已知件覆盖 :410→**:411**、锚索引节头 :412→**:413**、行表 :414→**:415**、UT-r1 :420→**:421**、UT-r2 :421→**:422**；本行时点标签由「r4 修复后 423 行时点」改「**r5（UT-r5）修复后 425 行时点**」（UT-r5 initiator 再 +1）；卷首 :9 行数链改 424→**425**。逐行回读帧见 §五 F 组。
2. **initiator 四自锚**（r4 表 B 删行致 −5，r5 synthesis 点名）：:99「D 表 CLI hooks 行 :362」→**:367**、:249「对齐 D 表 :360」→**:365**、:317「差异节 :387」→**:392**、:399「D 表 E8 行 :361」→**:366**——四处目标行逐行回读确认（:367 CLI hooks 行、:365 E4 行、:392 H2 差异条目、:366 E8 行），各带更正注记；差异节新增 #14 集中登记。
3. **TD-17/ET-02 行补 :784 宿主锚**（repo 载体；活副本 :805 注记）：baseline §3.2 TD-17 行 `:56,247-261`→**:56,247-261,784**（动作原语行本身锚，按大哥裁定口径——原锚 :56 是变量赋值、:247-261 是注释块，发射实体是 :784 的 `curl -X POST`）；ET-02 行同补；§六锚索引新增 `webhook-scripts/trigger-ci-droid.sh:784`（活副本 `:805`）行；dependency H6 行 `:805` 加载体标注（活副本锚；仓 :784）。
4. **§六补 BS-16 六宿主文件索引行**（fix-m1-ut-round4.md:16 宣称已加实未加——r5 newFindings 点名「变更日志与磁盘不符」）：本轮真补 7 行（board-sync :1095,962／droid-review :232,115／unlock_rerun.sh :250／watchdog :268,536,569,651,851／handlers :133,198／quality-gate :346＋trigger-ci-droid.sh:784 双载体行）。
5. **NEW-15 :116→:115**：`actions: write` job 级声明实测 :115（:114 `permissions:`、:115 `actions: write`、:116 `contents: read`——原写 :116 是相邻行错位）；NEW-15 行「`if` 门 :103-111」→**:103-110**（:111 是 hosted 注释行、:112 runs-on）；`if` 门收尾行逐一按实测收紧：NEW-14 :946-958→:946-956、NEW-16 :87-91→:87-90、NEW-17 observe :265-267→:264-267、NEW-18 :287-294→:287-292、NEW-20 :589-594→:589-593、NEW-21 observe :846-849→:845-849（`awk NR` 逐行回读帧见 §五 E 组）。
6. **dependency 五锚修正**：①H3 命中面 `:51,:80`→**:51,:64,:80** 三行（:64 去重键空间注释行；正文 :192、锚索引 :331 两处）；②`process_one_issue` 定义 **:972**（原「:968+」是注释区起点 :966-971）、chain 调用 **:1434**（原 :1436 是完成日志行；活副本 `grep -n` 实测）；③GAP-D 块 **:736-744**（原 :736-742 漏 `:743` exit 0＋`:744` fi；本卷四处全改＋仓载体 :898-905→:898-906 同步；逐行回读 :736 注释起/:741 if/:742 log/:743 exit 0/:744 fi）；④`factory-errors.sh` 无仓副本注记（`git cat-file -e HEAD:webhook-scripts/factory-errors.sh` exit 128——Mac-only 23 行，全部锚均活副本；H4 表行＋锚索引行两处）；⑤H6 `:805` 双载体注记（活副本锚；仓 :784）。
7. **「已由 §3.2 承载」失实句修正**（r5 minors）：baseline :296「NEW-17..21/NEW-24 七条的宿主 workflow 文件已由 §3.2 部分入口…或 NEW-02..05 承载」——droid-review-watchdog.yml 不是 ET-13（quality-gate.yml）或 NEW-02..05（board-sync.yml）的宿主，改写为「NEW-17..21 宿主未被 §3.2 任何入口承载（r5 修正）；quality-gate.yml 已有 ET-13 判词面行、board-sync 载体仅覆盖 NEW-14」。

## 四、兄弟卷宗传导（编辑被引卷宗后重锚——r2 裁定交叉引用纪律）

本轮改动卷宗行数：baseline 381→**389**、initiator 424→**425**、dependency 338→**341**、blocked-faces 138→**140**。传导逐行回读（禁偏移平移）：

- **blocked-faces → baseline**：接口锚 :305——389 行落盘态实测 `sed -n '305p'` 仍为受阻面移交句（本轮 baseline +8 行全部发生在 :305 之后的 §六/§七 区段），锚不漂，行内加注「r5/六轮复验仍在 :305」。
- **blocked-faces → initiator**：§六锚表全套回读（见 §三.1 六锚重锚）；其余锚（:234-242/:248-252/:258-266/:268/:272-273/:275/:287/:335/:339-346/:348/:365/:367/:368/:373/:377-378/:400）逐行回读未漂移（initiator 本轮 +1 行在 :402，全部被引锚在 :400 之前）。
- **blocked-faces 自身**：:127 锚表行改写＋:116 后新增 #12 行＋卷首 :9 行数改写——本卷 +2 行（#12 新增＋锚表 fix-r5 行新增）；本卷被引用面（initiator :398 提及「该卷十处引用」文件级指针）无行号引用，零连带。
- **dependency**：+3 行（差异 #15 新增＋锚索引 UT-r5 行新增）；initiator/baseline 引 dependency 均为文件级指针（`census-dependency-verify.md` §三/E8-4 行），零行号引用，零连带。
- **baseline**：+8 行；blocked-faces 引其 :305 一处（复验未漂）；initiator/dependency 对 baseline 均文件级指针。

## 五、stated vs actual 全量重放总表（r5 铁律：从卷宗文本自身贴入 shell 重放，记 as-printed 退出码与输出）

| # | 帧 | verbatim 命令（从卷宗文本提取） | as-printed 输出（退出码） | 判一致 |
|---|---|---|---|---|
| A | R4 修复形 | `rg -n --hidden -e 'droid exec' -e '/dispatches' -e 'gh pr merge' -e 'gh workflow run' -e 'DROID_BIN.{0,70}exec' -e '"gh", "workflow", "run"' webhook-scripts/ src/ cf/ actions/ \| wc -l` | **89**（0） | ✅ |
| A2 | R4 逐根 | 同命令逐根 | 49／39／1／0（0） | ✅ |
| A3 | R4 改前形对照 | 单引号 `\|` 形（rg 模式内） | 0/0/0/0（1）——缺陷复现 | ✅（对照形） |
| B | R5 r3 形 | 同 A 命令换 `{0,8}` | **75**（0）；webhook-scripts 单根 **44**（0） | ✅ |
| C | R14 §2.1 范围形 | `sed -n '/^### 2.1 ID 集合与状态对平/,/^### 2.2/p' evidence/baton-recovery-phase10-2026-12/baseline-inventory-p10.md \| awk -F'\|' '($2 ~ /^ TD-/ \|\| $2 ~ /^ MR-/ \|\| $2 ~ /^ ET-/) && $0 !~ /子行/ {print}' \| grep -c -e external-parts-registry -e gate-ledger -e module-capabilities` | **5**（0） | ✅ |
| C2 | R14 全文件行集形 | 同 awk 锚去小节范围 | 10（0）＝5＋5 | ✅ |
| C3 | R14 改前 `-cE` 形对照 | `grep -cE 'external-parts-registry\|gate-ledger\|module-capabilities'` | 0（1）——缺陷复现 | ✅（对照形） |
| C4 | R14 awk `^\|` 形对照 | `awk -F'\|' '/^\| (TD\|MR\|ET)-/ …'`（`\|` 贴入后） | 30（0）——正则被管道打碎的假阳性 | ✅（对照形） |
| D | R16 主形 | `git grep -n -E -e 'gh run rerun' -e 'gh api -X POST .*/rerun' -e 'gh api -X POST .*/cancel' -e 'gh api --method POST .*/rerun' -e 'gh api --method POST .*/cancel' -- .github scripts` | **17** 行（0）＝11 调用＋6 注释/echo；per-file uniq：3/2/5/2/1/4 | ✅ |
| D2 | R16 URL 形 | `git grep -n -E -e '/rerun-failed-jobs["]' -e '/rerun["]' -e '/cancel["]' -- ':!evidence' ':!.mission-research'` | **15** 行（0）＝8 调用＋6 tests＋1 runbook 示例（docs/guides/cancel-on-pr-closed.md:89） | ✅ |
| D3 | R16 改前对照 | 两单引号 `\|` 形 | 0／0（1）——缺陷复现 | ✅（对照形） |
| E | NEW 行锚批回读 | `awk 'NR>=103 && NR<=112{printf "%d:%s", NR, $0}' .github/workflows/droid-review.yml` 等 | :103-110 if 门、:114 permissions、:115 actions: write、:116 contents: read；NEW-14 :946-956；NEW-16 :87-90；NEW-17 :155-157＋:264-267；NEW-18 :287-292；NEW-20 :589-593；NEW-21 :670-672＋:845-849；NEW-22/23 :76/:127/:192-193 | ✅ |
| E2 | TD-17/ET-02 :784 | `sed -n '784p' webhook-scripts/trigger-ci-droid.sh`＋`sed -n '805p' ~/.factory/webhook/scripts/trigger-ci-droid.sh` | 两行均 `HTTP_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$API_URL" \`（0） | ✅ |
| F | blocked-faces 六锚回读 | `for n in 409 411 413 415 421 422; do sed -n "${n}p" census-initiator-fresh.md; done` | :409 面五自评／:411 已知件覆盖／:413 `## 证据锚索引`／:415 面一行表／:421 UT-r1／:422 UT-r2（0） | ✅ |
| F2 | initiator 四自锚回读 | `grep -c ':367'` 于 :99 行等四查 | 各 1（0） | ✅ |
| G | dependency 五锚回读 | `sed -n '51p;64p;80p' webhook-scripts/ci-failed.sh`；`grep -n process_one_issue ~/.factory/webhook/scripts/trigger-droid.sh`；`awk 'NR>=736 && NR<=744…'`；`git cat-file -e HEAD:webhook-scripts/factory-errors.sh`；`sed -n '784p'/:805p` | :51/:64/:80 三注释行；def :972、chain :1434；:736-744 块五形；exit 128；双载体两行 | ✅ |
| H | §六 BS-16 索引行回读 | `grep -n 'NEW-14 rerun 调用行' 等 8 行` | 7 行新增索引行逐行在位（0） | ✅ |
| I | §七 其余帧复放 | R1=3／R2=3 行(1247/1261/1314)／R6=7+1+2+2=12／R6b=20/41/35／R7=2／R8=2／R9=16+13+3+3+1+1+1+1=39／R10=103／R11=1389／R12=97／R13=2/1/2/2＋0／R15=:911／R17=11/11／R18=:546 | 全部与表内 actual 一致，退出码 0 | ✅ |
| J | 码 span 管道规范化自检 | `rg -c -F '\|' baseline-inventory-p10.md` | 3（残余均在更正史叙述引述，零可执行命令携带）；表格 cell 完整性：R14 行裸管道后 naive 分列 7 格＝列数不变 | ✅ |

**更正声明（C4 帧，收工复放拦下）**：R14 初稿 awk 正则形 `/^\| (TD\|MR\|ET)-/`（含转义竖线）在本轮初稿自放中经提取-求值管线实放 **30**（模式被管道打碎、`print` 全表行的假阳性）——发现后当场改 `$2 ~ /^ TD-/` 字段锚形并重放＝5，再复放一致方收工。此为「从卷宗文本自身贴入」纪律在收工环节拦下的第二处命令形缺陷（继 r4 R13 形/计数两错后），中间态只在本声明留痕、不入正文。

## 六、复放纪律声明

- 上表 A..J 共 18 组帧全部在写入卷宗后逐字重放一遍；R14 初稿形经 C4 帧拦下回滚更正，再复放至一致方收工。
- 本轮全部写入类工具调用（Edit×35＋Create×1）逐条计入 handoff commandsRun；机械自检：写入类调用计数 36 ≤ commandsRun 条目数。
- 收工自验：`bash ~/.factory/missions/f6e1c1c3-e086-4656-a0c7-ccbcc59852ed/scripts/read-only-gate.sh` 退出码 0（帧入 handoff commandsRun）＋HEAD 复验 `7d074aa`。

## 七、完整性自评

- r5 两缺陷的全部点位：①分母单一口径（24 新/71 总）在十处陈述全对齐＋两连裁注记入分类节（43 处清单引 synthesis 段、标非分母）＋I-09/I-10 矛盾消除＋:251 节头补 BS-16 名＋:172「9 条」对齐；②R4/R5/R14/R16/:278 URL 扫描全部 as-printed 可重放（-e 形或纯管道形）＋15=8+6+1 分解＋§七码 span 管道规范化；③顺带锚批七组全部落地（六锚+1/四自锚/TD-17 :784/§六索引行/NEW-15/五锚/失实句修正）；④§七/§六 行重定位按 ID 单元格逐行回读（禁偏移平移）。
- **r5 铁律执行声明**：本轮 stated-vs-actual 表的命令全部「从卷宗文本自身提取贴入 shell」取得输出（含退出码），非意图命令；R4/R5/R14/R16 改前破形同帧复现（0/0/0/0、0/0）留对照，证明缺陷机制与修复判据同源。
- 未覆盖范围（如实）：43 处仓内写动作只登记清单位置与裁定状态，不逐条入卷（已裁非分母）；CF live／平台侧受阻面口径不变；`com.memory.daily-evolve` sediment.py 三锚未重读（读取策略边界拦，沿前轮 evidence 复用口径）；面五未 live-replay（沿 r1-r5 口径）。
