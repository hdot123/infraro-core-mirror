# 第十阶段 M1 · user-testing r4 收敛修复卷宗（fix-m1-ut-round4，第五轮）

## 卷首口径
- 日期：2026-12-07；基线 HEAD `7d074aa2947170acd9aae82967e5d7235ad0b28c`（恒定，开工与收工各验一次）
- 触发：`validation/m1-census/user-testing/synthesis.json` round 4（2 failed：VAL-BASE-003／VAL-CENSUS-003；r4 铁律＝**重放纪律升级**：每帧命令逐字贴入 shell 重放、含全部管道、输出捕获入帧——r4 实证上轮 26 帧中 2 帧不成立且承重）
- 写入面：仅 `evidence/baton-recovery-phase10-2026-12/` 四卷宗＋本卷宗；零 commit/branch/PR；已跟踪文件零修改
- 方法：Read/Grep/Execute 只读取证；编辑直落仓内 `evidence/` 路径（工具层路径掩码在本会话未复现，沿 r3 通道）；每处编辑后 `sed -n`/`grep -n` 逐行回读落盘态
- 落位后行数（五轮终态，`wc -l` 实测）：baseline-inventory-p10.md **381**（前 358）、census-initiator-fresh.md **424**（前 423）、census-dependency-verify.md **338**（前 329）、census-blocked-faces.md **138**（前 136）、本卷宗新建

## 一、VAL-BASE-003 修复（baseline-inventory-p10.md）——BS-16 十一条工作流 run 重跑/取消调用点

- **裁定落字**：大哥 2026-12-06 裁定「凡能把事件变成动作即计入」——rerun/cancel＝对已有 run 的发起动作，计入分母。分类节注记已写入 §3.4 开头。
- **11 处调用点逐条五要素入 §3.4（NEW-14..24）**：board-sync.yml:1095（NEW-14）、droid-review.yml:232（NEW-15）、scripts/quality_gate_unlock_rerun.sh:250（NEW-16）、droid-review-watchdog.yml:268/:536/:569/:651/:851（NEW-17..21）、droid-review-watchdog-handlers.yml:133/:198（NEW-22/23）、quality-gate.yml:346（NEW-24）。每条带触发源（job `if` 门行锚）／宿主 file:line／现行语义（重跑/取消已有 run）／可达性。
- **分母口径 47+13→47+24（终态 47＋24＝71）**：I-08/I-09 增补注记＋I-10 新增＋「与旧 47 分母的关系」段＋§四＋§五 全处同步（含裁定注记）。
- **修复前七卷宗 `rerun` 字面零命中**（`grep -rn 'rerun' *.md` 0 命中帧，见 §三 帧 R-4）——漏整族动作形的根因是上轮枚举只按 droid-exec 形测召回即宣布分母完整。
- **§六锚索引**补 BS-16 两行（`.github/workflows/` 五文件＋unlock 脚本）；**§七**补 R16/R17/R18 三帧；R13 帧更正（见 §三帧 R-6）。
- **NEW-11 子锚更正**：`:553`→`:546`（§3.2 NEW-11 行＋§六锚索引行；`:553` 是守卫内 INFRA-1314 注释行，`_dispatch_throttled(SCANNER_WORKFLOW)` 调用行实测 `:546`）。

## 二、VAL-CENSUS-003 修复（census-dependency-verify.md）——路 3 步 1 解析器（CDV-17）

- **删尾部 sed**：r4 落盘形带 `| sed -E 's/(X-[A-Za-z-]+ Token|Secret)[^,]*/<token-field>/g'` 尾管；python 段从不读/打印 value，sed 无的放矢；实测其模式命中守卫头字段名本身（`X-CI-Secret`），把 H3 行蚀成 `guard: ['header:X-CI-<token-field>, 'pipeline_id'), …`（吞到下一逗号，args 列表被吞穿）＋env 行同样被蚀——五条非 H1 守卫中 H3 行对照 3a 表必失配。修复＝整条管道删 sed 尾管。
- **递归遍历 and/or 嵌套组**：r4 落盘形只读顶层 `and[]`/`or[]` 元素；wiki-refresh 的 trigger-rule 是 `or:[{match X-Gitlab-Token},{and:[{match X-GitHub-Event},{match X-Wiki-Token}]}]`，嵌套 and 组被跳过（守卫头只出 `X-Gitlab-Token` 一枚）。修复＝`walk()` 递归（命中 match 即收、遇 and/or 下钻），H2 守卫头三枚齐。
- **重放整条命令含全部管道**：修复后命令（无 sed 尾管）逐字重放，五条非 H1 守卫与 3a 表逐条比对（帧 R-1..R-2）；r4 落盘形（含 sed）同帧重放留蚀形对照（帧 R-3）。
- 3a 表 H2 行 env 列本就含三枚（X-Gitlab-Token/X-GitHub-Event/X-Wiki-Token），与修复后输出一致，3a 表零改动。

## 三、顺带锚批（VAL-CROSS-002 面预防）

- **census-initiator-fresh.md「issue」锚 `:1824`→`:1823` 三处**（`:295` 面六行／`:399` 差异 #11④／`:422` 锚索引 UT-r2 行）：R-8 复核帧（`awk NR` 逐行回读）实测 `:1821` `[`／`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`，`"issue"` 实在 `:1823`（r4 卷宗正文 `:1824` 为错位锚）。三处均带复核帧注记留痕。
- **census-dependency-verify.md E8-4 行与 UT-r3 条目③ 的 `:1824` 同步更正为 `:1823`**（两处，`:1822-1831` 跨行段范围锚不变）。
- **「表 A L5/ET-05 行」指向修正三处**（`:325` 表 B 节头／`:333` HTML 注释／`:400` 差异 #12①）：表 A 无 trigger-release.sh 独立行（脚本只在表 A L2 行证据单元格出现），该行实在面六表 `:287`；三处改指面六表并留更正注记。
- **baseline §七 R13 帧更正**：正则 `\|` 反斜杠管道形逐字重放返回 0/0/0/0（BSD grep -E 不把 `\|` 当 alternation）；改 `-e` 多模式形重放得 **2/1/2/2**（首稿 stated 1/1/2/2 错——#962 触 gate-ledger＋module-capabilities 两宿主，numstat 两行均命中；r4 lead 意图形判读 2/1/2/2 与本帧一致）。帧 R-6。
- **census-blocked-faces.md `:115`（差异 #10 行）D 表头锚 `:349`→`:348`**：`sed -n '348p;349p'` 回读 `:348`＝「### D. 已证无发起能力件单列」节头、`:349` 是表格列头行；#10 行内叙述更正，`:126` 锚表本就对（加注记）。差异 #11 新增（本轮变更实录）。
- **NEW-11 子锚 `:553`→`:546`**：`grep -n '_dispatch_throttled(SCANNER_WORKFLOW)'` 实测 `:546`；`sed -n '545,554p'` 证 `:553` 是 `# INFRA-1314…` 注释行。baseline §3.2 NEW-11 行＋§六锚索引行两处更正。帧 R-7。

## 四、兄弟卷宗传导（编辑被引卷宗后重锚——r2 裁定交叉引用纪律）

本轮改动卷宗行数：baseline 358→**381**、initiator 423→**424**、dependency 329→**338**、blocked-faces 136→**138**。传导重锚逐行回读（禁偏移平移）：

- **blocked-faces → initiator**：全套锚回读通过——`:9` 行数 423→改 424；`:23`（E15 行 `:272`）✓；`:51`（404 帧 `:263-266`＋判据 `:268`）✓；`:53`（E16 行 `:273`）✓；`:77`（R1 段 `:275`＋C 表 R1 行 `:339`）✓；`:92`（账号1 `:234-242`）✓；`:93`（CF 逐件表 `:248-252`）✓；`:107`（404 帧）✓；`:126` 锚表全套（节头 `:335`、表体 `:339-346`、D 表节头 `:348`、E4 `:365`、CLI `:367`、E9 `:368`、E 表节头 `:373`、死证 `:377-378`、自评 `:408`、覆盖 `:410`、索引节头 `:412`、行表 `:414`、UT-r1 `:420`、UT-r2 `:421`）✓（initiator 本轮 423→424 行的 +1 全部发生在差异节 #13 及其后——:420/:421 之前的锚全未漂移；`:420`/:421 行本身内容未变）。新增 `:287`/`:400` 两锚补录。
- **blocked-faces → baseline**：接口锚 `:285`→`:285` 漂移为 **`:305`**（baseline 本轮 +23 行全部在 §3.4 BS-16 块及其后；`:285` 移交句在 381 行落盘态实测 `:305`；§六锚表 baseline 行已重锚并留 r4/五轮更正注记）。
- **initiator / dependency / baseline 各自被引面**：initiator 被本卷引用的锚零失效（+1 行在全部被引锚之后）；dependency 本轮 +9 行全部在 :163 步 1 块与 :313 差异 #14（本卷无行号引 dependency）；baseline 被引锚仅 `:285`→`:305` 一处（已重锚）。

## 五、stated vs actual 全量重放总表（r4 铁律：逐字贴入 shell、含全部管道、输出捕获入帧）

| # | 卷宗:位置 | 写定的数 | verbatim 命令（逐字） | verbatim 输出（捕获） | 判一致 |
|---|---|---|---|---|---|
| R-1 | dependency 路 3 步 1（CDV-17 修复形） | 六条输出、守卫头 H1 1 枚/H2 3 枚/H3-H6 各 1 枚、argv/env 键名与 3a 逐条一致 | `HOOKS="$HOME/.factory/webhook/hooks.json" python3 -c '<递归解析器全文>'`（落盘命令逐字，无 sed 尾管） | `id: linear-to-droid … guard: ['header:X-Webhook-Token'] …`／`id: wiki-refresh … guard: ['header:X-Gitlab-Token', 'header:X-GitHub-Event', 'header:X-Wiki-Token'] …`／`id: ci-failed … guard: ['header:X-CI-Secret'] …`／`id: factory-errors … guard: ['header:X-Error-Token'] …`／`id: posthog-error … guard: ['header:X-Posthog-Token'] …`／`id: ci-complete … guard: ['header:X-CI-Token'] …`（args/env 全文见命令输出捕获，六行非空、零 value） | ✅ 五条非 H1 守卫与 3a 表逐条比对一致（H2 嵌套组两枚齐） |
| R-2 | 同上 | wiki-refresh 嵌套 and 组被递归收全（对比 r4 落盘形只出 1 枚） | 同 R-1 命令，`grep 'wiki-refresh'` | `guard: ['header:X-Gitlab-Token', 'header:X-GitHub-Event', 'header:X-Wiki-Token']` | ✅ |
| R-3 | dependency 差异 #14①(a)（蚀形对照） | r4 落盘形（顶层遍历＋sed）H3 行蚀形 | `HOOKS=… python3 -c '<r4 落盘形全文>' \| sed -E 's/(X-[A-Za-z-]+ Token\|Secret)[^,]*/<token-field>/g' \| grep 'ci-failed'` | `id: ci-failed … guard: ['header:X-CI-<token-field>, 'pipeline_id'), ('payload', 'project'), … env: […('header', 'X-CI-<token-field>` | ✅（蚀形复现＝sed 删除修复的依据） |
| R-4 | baseline §3.4 BS-16 前提 | 修复前七卷宗 `rerun` 字面零命中 | `grep -rn 'rerun' /Users/[USER]/infraro-core/evidence/baton-recovery-phase10-2026-12/*.md`（编辑前时点帧） | 0 命中（exit 1） | ✅ |
| R-5 | baseline §3.4 BS-16b 枚举帧 | `git grep -n -E 'gh run rerun\|gh api (-X POST \|--method POST ).*(/rerun(-failed-jobs)?\|/cancel)' -- .github scripts` | 17 行（见 R-5b 逐文件） | `board-sync.yml:75`／`:962`／`:1095`；`handlers:133`／`:198`；`watchdog:268`／`:536`／`:569`／`:651`／`:851`；`droid-review.yml:193`／`:232`；`quality-gate.yml:346`；`unlock_rerun.sh:30`／`:247`／`:250`／`:254` | ✅ 17＝11 调用＋6 注释/echo（逐条人工归类） |
| R-5b | 同上 per-file | board-sync 3／handlers 2／watchdog 5／droid-review 2／quality-gate 1／unlock 脚本 4 | `… \| cut -d: -f1 \| sort \| uniq -c` | `3 .github/workflows/board-sync.yml`／`2 …droid-review-watchdog-handlers.yml`／`5 …droid-review-watchdog.yml`／`2 …droid-review.yml`／`1 …quality-gate.yml`／`4 scripts/quality_gate_unlock_rerun.sh` | ✅ |
| R-5c | 同上 URL 全树形 | 调用 8 行＋tests 断言 6 行 | `git grep -n -E '(/rerun-failed-jobs\|/rerun\|/cancel)["]' -- ':!evidence' ':!.mission-research'` | 8 调用行（handlers:133/:198、watchdog:268/:536/:569/:651/:851、quality-gate:346）＋6 tests 行（watchdog_contract:420、handlers_workflow:187、heal_probe:365、merge_dag:707/:710、qg_contract:235） | ✅（tests 行人工归类为断言面） |
| R-5d | baseline §3.4 BS-16b 四根负例 | src/webhook-scripts/actions/cf 零命中 | `git grep -n -E 'run rerun\|runs/.*cancel' -- src webhook-scripts actions cf` | 空输出（0 行） | ✅ |
| R-6 | baseline §七 R13（更正后） | `-e` 形 2/1/2/2；#965 为 0；`\|` 形 0/0/0/0 | `for c in ab08e16 1878a6c 772a6db 7d074aa; do git show --numstat --format='%h' $c \| grep -c -e external-parts-registry -e gate-ledger -e module-capabilities; done`；`git show --stat 2332ab8 \| grep -c -e …`；（对照）`git show --numstat … ab08e16 \| grep -cE 'external-parts-registry\|gate-ledger\|module-capabilities'` | `2`／`1`／`2`／`2`；`0`；（对照形）`0` | ✅（首稿 `\|` 形与 stated 1/1/2/2 双错已更正入 R13 行） |
| R-7 | baseline NEW-11 锚 `:546` | 守卫调用行 `:546`、注释行 `:553` | `grep -n '_dispatch_throttled(SCANNER_WORKFLOW)' src/infra_core/engine/evolution_heartbeat.py`＋`sed -n '545,554p' src/infra_core/engine/evolution_heartbeat.py` | `546:        if _dispatch_throttled(SCANNER_WORKFLOW):`；`:547-552` print 三行＋`:553` `# INFRA-1314: throttling…` 注释行 | ✅（`:553` 是注释非调用，锚更正） |
| R-8 | initiator/dependency E8-4「issue」锚 | 活副本 `:1821` `[`／`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`（R-8 终判帧） | `awk 'NR>=1818 && NR<=1832 {printf "%d:%s\n", NR, $0}' ~/.factory/webhook/scripts/evolution_utils.py` | `1821:                    [`／`1822:                        "gh",`／`1823:                        "issue",`／`1824:                        "comment",` | ✅（**终判：`"issue"` 在 `:1823`、`"comment"` 在 `:1824`——r4 卷宗正文「`"issue"` 在 `:1824`」错位、r4 lead 复核句「it is at :1823 (:1824 is "comment")」成立；初稿复放曾误读一次，已按本帧逐字回滚/更正，见下方更正声明**） |
| R-9 | blocked-faces D 表头锚 | initiator 落盘态 D 节头在 `:348`、表列头在 `:350`（`:349` 是空行） | `awk 'NR>=347 && NR<=351 {printf "%d:%s\n", NR, substr($0,1,60)}' census-initiator-fresh.md` | `348:### D. 已证无发起能力件单列（每件判据＋验证方法）`／`349:`（空行）／`350:| 件 \| 判据（本轮证据） \| 验证方法…` | ✅（节头 `:348`，r3 的 `:349` 指节头是错锚——r4 lead 判读「:348」正确；注：r4 落盘态与五轮落盘态间 initiator 行数变化会移动列头行，节头判据以「### D.」字面为准） |
| R-10 | dependency E8-4 行锚 | `:201`→重排后 `:208`，内容含 `:1823` 更正 | `grep -c '"issue"` 在 `:1823`' census-dependency-verify.md` | `1`（恰 E8-4 行一处） | ✅ |
| R-11 | blocked-faces §六 baseline 接口锚 | 381 行落盘态移交句在 `:305` | `sed -n '305p' baseline-inventory-p10.md` | `- 受阻面：CF 账号1（#2=② 以登记册为据标待核）、E15/E16（…）、R1 Worker（按声明登记待核）——均不在本特性取证范围，交受阻面卷宗。` | ✅（`:285`→`:305` 重锚落盘；初稿曾按 `:303` 记载、awk NR 回读后改正 `:305`——留痕） |
| R-12 | 四卷宗行数 | 381/424/338/138 | `wc -l baseline-inventory-p10.md census-initiator-fresh.md census-dependency-verify.md census-blocked-faces.md` | 381／424／338／138 | ✅（卷首行数声明同步：fix 卷宗卷首、blocked-faces :9 与差异 #11、dependency 差异 #14、baseline 行数叙事已按 381/424/338/138 终态改写） |

**更正声明（R-8 帧，收工复放拦下）**：初稿复放时把 `sed -n '1818,1832p'` 的输出行序（块内第 4 行是 `[`、第 5 行是 `"gh",`）误读为绝对行号一次；改用 `awk 'NR>=…{printf "%d:%s"}'` 带绝对行号逐行回读后终判唯一：**`:1821` `[`／`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`——即 `"issue"` 实在 `:1823`，r4 卷宗正文写「`"issue"` 在 `:1824`」确为错位锚，r4 lead 复核句（it is at :1823）成立**。据此本轮对 initiator 三处与 dependency 两处落定的最终形态是「`:1824`→`:1823` 更正＋R-8 帧注记」；正文叙事里不再保留初稿误读的中间态，只在本声明留痕。**此为「写定即重放」纪律在收工全帧复放环节拦下的实锚误读（继 R13 形/计数两错后）**，全部以 `awk NR` 带行号捕获输出为唯一判据。

## 六、复放纪律声明

- 上表 R-1..R-12 共 12 帧（含分帧 R-5b/c/d）全部在写入卷宗后逐字重放一遍；R-8 帧复放发现更正声明所述实锚偏差，已当场回滚更正并把回滚帧记入 #14/差异节，再复放至与卷宗一致方收工。
- 本轮全部写入类工具调用（Edit×20＋Create×1）逐条计入 handoff commandsRun；机械自检：写入类调用计数 21 ≤ commandsRun 条目数。
- 收工自验：`bash ~/.factory/missions/f6e1c1c3-e086-4656-a0c7-ccbcc59852ed/scripts/read-only-gate.sh` 退出码 0（帧入 handoff commandsRun）＋HEAD 复验 `7d074aa`。

## 七、完整性自评

- r4 两 failed 断言的全部点位（VAL-BASE-003 十一处＋分母同步＋分类注记；VAL-CENSUS-003 解析器两缺陷＋整管道重放）＋顺带锚批（E8-4 锚 `:1824`→`:1823` 批×5 处〔initiator 3＋dependency 2〕、面六表指向×3 处、R13、D 表头 :348、NEW-11 :546）逐条落地。
- **R-8 帧收工复放留痕**：初稿复放曾把 `sed -n` 块内行序误读为绝对行号一次，改 `awk NR` 带行号回读后终判唯一（`"issue"` 在 `:1823`、`"comment"` 在 `:1824`），卷宗正文按终判统一为「`:1824`→`:1823` 更正」，误读中间态只在本卷更正声明留痕、不入正文。r4 lead 复核句经逐行回读成立；r4 卷宗正文原句「it is at :1824」为错位锚，差异如实登记，不自改判。
- 未覆盖范围（如实）：CF live 对账／平台侧 App/org hook（受阻面，前轮口径不变）；`com.memory.daily-evolve` sediment.py 三锚未重读（读取策略边界拦，沿前轮 evidence 复用口径）；面五未 live-replay（沿 r1-r4 口径）。
