# 第十阶段 M1 · user-testing r2 收敛修复卷宗（fix-m1-ut-round2）

## 卷首口径
- 日期：2026-12-06；基线 HEAD `7d074aa2947170acd9aae82967e5d7235ad0b28c`（恒定）
- 触发：`validation/m1-census/user-testing/synthesis.json` round 2（3 failed：VAL-BASE-003／VAL-CENSUS-002／VAL-CENSUS-003；吸取「修复不传导」教训——**本特性硬性要求：每处编辑后全量复算**）
- 写入面：仅 `evidence/baton-recovery-phase10-2026-12/` 四卷宗（baseline-inventory-p10.md、census-initiator-fresh.md、census-dependency-verify.md、census-blocked-faces.md）＋本卷宗；零 commit/branch/PR；已跟踪文件零修改
- 方法：Read/Grep/Execute 只读取证；编辑走 `$TMPDIR/m10-staging/fix-m1-ut-round2` 正规通道，改后 `mv` 落位并逐行回读（mv 后行数复核：落位与 staging 逐文件相等）
- 落位后行数（2026-12-06 20:2x 实测）：baseline-inventory-p10.md **329** 行（前 313）、census-initiator-fresh.md **417** 行（前 415）、census-dependency-verify.md **305** 行（前 303）、census-blocked-faces.md **134** 行（前 132）

## 一、VAL-BASE-003 修复（baseline-inventory-p10.md）
- **§3.4 枚举模式集扩容（BS-15）**：新增扫描命令 `rg -n --hidden 'DROID_BIN.{0,8}exec|"gh", "workflow", "run"' webhook-scripts/ src/ cf/ actions/`（扫描根扩至 webhook-scripts//actions//cf//src/ 全树；`webhook-scripts/` 下 42 条原始命中逐条人工归类——真实发射形 5 处、STUB/ECHO/注释/日志行 30 条、`src/` argv 形 4 处，逐类清单见 §3.4 BS-15 段）。
- **三条新入口五要素齐入表（NEW-10..12）**：`webhook-scripts/wiki-refresh.sh:174`（H2 目标脚本，`${DROID_BIN:-…} exec --auto high "/wiki"` 变量宿主形，活/仓 `cmp` exit 0；r1 已移交、r2 铅引点名，此前零登记）、`src/infra_core/engine/evolution_heartbeat.py:559`（`subprocess.run(["gh","workflow","run",…,SCANNER_WORKFLOW])`，argv 列表形，`SCANNER_WORKFLOW` 定义 `:45`）、`:597`（同形，`HEARTBEAT_WORKFLOW` 定义 `:54`）——evolution_heartbeat.py 此前全部 phase-10 卷宗零提及（rg 零命中实证）。
- **§3.2 五行补 exec 行本身锚（BS-14）**：TD-09 补 `trigger-droid.sh:1247/:1261`、MR-03 补 `gateway-patrol.sh:239/:247`（活/仓 cmp 一致）、MR-05 补 `run_lead.sh:304`、ET-03 补 `trigger-release.sh:378`（仓；活副本同段发射行 `:376`，载体差双记）——VAL-PLAN-002 重放矩阵输入面齐备。
- **§3.2 ET-04 行宿主列死锚 `:25` → `:319,:323,:326`（BS-12b）**：`:319` ECHO echo 行、`:323` exec 实体行、`:326` `--tag error-gateway` 实参行，rg 逐行重放命中。
- **顺带锚修正（BS-13）**：§3.1 BS-9 更正句内 `:108`/`:119` 与 §2.1 落盘实态不符（TD-13/MR-04 实在 `:110`/`:121`），已按实锚修正。
- 分母口径升级：I-08/I-09/§四/§五 同步「全量＝47＋§3.4 十二条（BS-10 九条＋BS-15 三条）」；§六锚索引补 8 行新锚。

**stated vs actual 复算帧（写定即重放）**：`sed -n '1247p;1261p' trigger-droid.sh` 各含 `DROID_BIN`×1（rg -c＝1）；`sed -n '319p;323p;326p' trigger-error-droid.sh` 各含目标字面（1）；`:239p/:247p` gateway-patrol（1）；`:304p` run_lead（1）；`:174p` wiki-refresh（1）；`:559p/:597p` heartbeat（1）；**ET-03 首稿写 `:376`，rg 重放 0 命中（仓 `:376` 是 `DROID_EXIT=0`）→ 立即按实测改 `:378` 并双载体注记**——本次「写定即重放」纪律的直接兑现例。

## 二、VAL-CENSUS-002 修复（census-initiator-fresh.md）
- **trigger-release.sh 三态统一（CIF-19）**：表 B「release-announce 死推送腿」行原标休眠语义，与 A 段 L5/ET-05 行（`:287`，在跑）表间冲突。按代码实态统一：活副本 `:376` 实有 `with_timeout 3600 droid exec`（sed 回读帧），L2 每 300s 经 `poll-releases.sh:26` `TRIGGER_SCRIPT=…/trigger-release.sh` 调用＝**在跑**；表 B 行改写为「历史裁定名保留、行内状态以 A 段在跑为准」，处置拆「发射腿在跑 vs 历史下游死腿」两层呈裁。
- **表 D E9 路径＋判词双更正（CIF-20）**：路径 `evidence/redfix-supplement-2026-11-10/frozen-cloud/…` 不存在（该目录实测无 `frozen-cloud/`；真路径 `evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js`，2092 行，`test -e` 帧）；判词改述——该 Worker 源 `:878-886`（`x-posthog-token` 头 → `path: "/hooks/posthog-error"` 路由决策）与 `:1814-1826`（`fetchWithRetry` POST 到 `CI_WEBHOOK_BASE + "/hooks/posthog-error"`）实转发 posthog-error，是 H5 的上游转发器；旧「无 PostHog 出站」判词撤回，E1 删除＝H5 上游断供（双层悬空）。
- **表 A 锚传导（CIF-18）**：H2 行 `:171-174`→`:174`（与面六 `:282`、差异节 `:387` 同源）；H5 行补 `:216-218` 实参行；L4 行补「与面三 `:137` 逐字一致」核对注。三行逐行回读通过。
- **E8-4 第六处调用点＋假断言更正（CIF-21/22）**：面六行调用点清单补 `:1822-1824`（第六处 comment 写调用；`rg '"gh", "issue"'` 实扫 argv 起行 :1034/:1685/:1822/:2115/:2122，其中 :1685 是 view 只读；跨行展开 :1428-1434/:1761-1767——rg 单行模式漏检跨行 argv，已在两卷如实分列）；表 D E8 行「逐件 rg 零命中」假断言更正为逐文件实测口径（`rg 'droid exec|gh issue create|workflow'`：factory-errors.sh 1 命中＝`:21` 头注字面、test-m5-rebinding.sh 6 命中＝STUB 字面、README.md 13 命中＝文档字面，Python 四件 0 命中＝rg exit 1；判据改「真实调用 vs 字面逐处上下文判定」）。
- **自引用锚更正（CIF-23/24）**：差异节 #8 内 C 表锚 `:339-340`→`:340-341`（:339 实为 E5 行；八行 R1/:334..daily-summary/:341 逐行核对）、面三锚 `:151-156`→`:155-156`；行 99 CLI hooks 锚 `:361`→`:362`、行 249 E4 锚 `:359`→`:360`（:359 实为 E10 行）。
- 差异节 #11 新增（本轮四组修复实录）；§六锚索引补 UT-r2 行。

## 三、VAL-CENSUS-003 修复（census-dependency-verify.md）
- **路 2 步 1（CDV-11/12）**：命令加 `--glob '!.git/**'`（r2 落盘形逐字重放＝**11 行**：`--hidden` 进 `.git/lost-found/other/` 命中 3 条含 `linear-to-droid` 字面的悬挂 blob（两条 `d31f1131…`/一条 `e72ca27b…`，rg 输出逐条留帧），卷宗原未披露；加排除后重放＝**8 行**＝stated）；步 4 白名单改逐项枚举 8 行（R-1..R-6 文档面＋R-7 两行 test-consumed 归位说明：TOML 被 `tests/test_key_registry_contract.py:452-462` 消费，删 H1 须标 retired 非删成员，不构成删除阻塞但须同批处理），判红条件可执行。
- **路 2 步 3（CDV-11）**：计数口径改按文件路径——`.github/` 下 **19 处（17＋2）**；原「20」是 substring 混计（awk 分桶重放帧 17＋2＋1：第 20 行是 `docs/guides/evolution-inflight-pr-cap.md:42` 表格单元格内含 `.github/workflows/droid-task.yml` 字样被 `grep '\.github/'` 二次匹配的 docs 指南行）；两口径并记。
- **路 2 步 4（CDV-12）**：判据重写为「命中集合＝白名单枚举，出集判红」＋stated vs actual 全量复算记录（步 1 三态 11/8/3；步 2 两形 117/25 且 `--hidden`＋`.git` 排除变体亦 117；步 3 两口径 20 与 19+1／2 文件）。
- **占位命令可运行化（CDV-10）**：判据二改单行可执行形（活账本重放→`0`；备份账本重放→`0`）；路由解耦改单行可执行形（hooks.json 重放→6 条 id/execute-command 行，无值面泄漏）。
- **备份账本登记（CDV-13）**：`~/.factory/webhook/status/.ledger-cleanup-backup-20261015-164751/events.jsonl` 入判据二作补账面——315 行（`wc -l` 帧）、窗口 2026-10-10T17:57:29Z..2026-10-15T08:43:04Z（head/tail 帧）、零 `trigger-droid` 源（rg exit 1）；活账本（首条 2026-10-11）＋备份合用则零依赖窗口前移至 ≥2026-10-10。
- E8-4 行同步六处调用点（与普查卷宗一致）；完整性自评/证据锚索引/差异节 #12 同步。

## 四、交叉引用全量复算（census-blocked-faces.md；每处编辑后重读）
- 卷首行数 415→**417**；差异节 #7 后新增 #8（initiator 传导：改动行实录＋受传导锚变化＋未漂移锚清单）、#9（baseline 传导：接口锚 `:251,:259`→`:284`，313→329 行）。
- §六锚表两行重锚：initiator 行全套按 417 行时点逐行回读（`:369` 初稿误判已收回，实际 E 表节头仍在 `:368`——初稿按旧偏移推测，回读后改正）；baseline 行改单锚 `:284`（当前实线＝§四受阻面移交句，sed 回读帧在案）。
- 本卷对 initiator 的十处行内引用（`:9/:23/:51/:53/:77/:92/:93/:107`＋锚表）逐处回读通过（见 §六锚表「未漂移锚」清单）。

## 五、stated vs actual 全量复算总表（r2 教训兑现记录）

| # | 卷宗位置 | 写定的数 | 重放命令 | 实际 | 结论 |
|---|---|---|---|---|---|
| 1 | baseline BS-15 扫描帧 | webhook-scripts/ 42 条原始命中 | `rg -n --hidden 'droid exec\|/dispatches\|gh pr merge\|gh workflow run' webhook-scripts/ \| wc -l` | 42 | 对平 |
| 2 | baseline NEW-10..12 锚 | `:174`/`:559`/`:597` | `sed -n` 各行＋rg 字面 | 各 1 命中 | 对平 |
| 3 | baseline ET-03 exec 锚 | 首稿 `:376` | `sed -n '376p'` | `DROID_EXIT=0`（0 命中） | **判红→改 `:378` 重放 1 命中**；活副本 `:376` 双载体注记 |
| 4 | baseline §3.2 TD-09/MR-03/MR-05/ET-04 exec 锚 | `:1247/:1261`/`:239/:247`/`:304`/`:319,:323,:326` | sed＋rg 逐行 | 各 1 命中 | 对平 |
| 5 | baseline BS-9 内锚 | 首稿 `:108/:119`（沿旧句） | `grep -n '^| TD-13\|^| MR-04'` §2.1 | `:110/:121` | **判红→改实锚** |
| 6 | initiator 表 B/A 行 | 活副本 `:376` exec／`:174`/`:215-218`/`:239,:247` | sed 活副本逐行 | 全对平 | 对平 |
| 7 | initiator E9 路径/判词 | supplement 目录无 frozen-cloud；真文件 `:878-886`/`:1814-1826` | `find redfix-supplement-2026-11-10 -type f`＋`test -e`＋sed 回读 | 无 frozen-cloud／真文件 2092 行、两段逐字在位 | 对平（判词改述） |
| 8 | initiator E8 rg 断言 | factory-errors 1／test-m5 6／README 13／Python 四件 0 | 逐文件 `rg -c`／exit code | 1／6／13／0（exit 1） | 对平 |
| 9 | initiator evolution_utils 调用点 | argv 起行 :1034/:1685/:1822/:2115/:2122（写调用 6 处含跨行展开） | `rg -n '"gh", "issue"'`＋sed 跨行段 | 五处 argv 起行（:1685 view 只读）＋:1428-1434/:1761-1767 跨行展开 | 对平 |
| 10 | dependency 路 2 步 1 | 8 行（r2 形 11） | r2 形逐字＋加 `.git` glob 重放 | 11／8（差额 3＝`.git/lost-found/`） | stated 8 在补排除后成立，差额如实披露 |
| 11 | dependency 路 2 步 2 | 117 行／25 文件 | verbatim 重放＋`--hidden`+`.git` 变体 | 117／25；117 | 对平（无 `.git` 泄漏面） |
| 12 | dependency 路 2 步 3 | 19 处（17＋2）／2 文件；grep 管道 20＝19＋1 docs | rg -l／rg -n＋grep＋awk 分桶 | 19／2；17＋2＋1（docs `:42`） | 对平（混计口径拆分） |
| 13 | dependency 判据二 | 活账本 0／备份账本 0 | 单行 python3 重放 | 0／0 | 对平（命令可运行） |
| 14 | dependency 备份账本 | 315 行／零 trigger-droid／窗口 10-10..10-15 | `wc -l`／`rg -c`（exit 1）／head+tail | 315／0 命中／2026-10-10T17:57:29Z..2026-10-15T08:43:04Z | 对平 |
| 15 | dependency 路由解耦命令 | 输出 6 条 | 单行 python3 重放 | 6 条 id/execute-command（args/env 键名空表如实） | 对平（命令可运行） |

## 六、完整性自评
- 3 failed 断言对应缺陷逐条修复；**每个写定的数字在写定后立即重放**（§五总表 15 帧），两处首稿判红（ET-03 `:376`、BS-9 内锚）当场按实测改正——本轮「写定即重放」纪律的直接证据。
- 每处编辑后重读全部跨卷宗引用：blocked-faces→initiator 十处、blocked-faces→baseline 一处、initiator 自引用四处、baseline↔兄弟卷宗指针，全部逐行回读（含 mv 落位后复跑）。
- 未覆盖范围（如实）：CF live 对账（取钥通道受阻，按 #2 册面待核，r2 同口径）；平台侧 App/org hook（#8 册面口径）；`cf/`、`actions/` 扫描为 rg 静态零命中（无 CF 源码取回，与 CDV-5 口径一致）；r2 synthesis 指出的 route-1 反事实已在前轮修复（本轮回归复验判据原文未动，heredoc/正则/反事实三件保持）。
- 收工自验：read-only-gate.sh（帧入 handoff commandsRun）。
