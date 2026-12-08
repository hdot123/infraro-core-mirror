# 第十阶段 M1 · user-testing r3 收敛修复卷宗（fix-m1-ut-round3）

## 卷首口径
- 日期：2026-12-06；基线 HEAD `7d074aa2947170acd9aae82967e5d7235ad0b28c`（恒定，开工与收工各验一次）
- 触发：`validation/m1-census/user-testing/synthesis.json` round 3（3 failed：VAL-BASE-003／VAL-CENSUS-002／VAL-CENSUS-003；r3 核心教训＝「机械复放纪律」：**每个写定数字必须附重放帧，收工前只读校验脚本全帧重放，全帧判一致才交**——r3 实证 r2 修复卷宗自己的 stated-vs-actual 表 5/15 帧不成立）
- 写入面：仅 `evidence/baton-recovery-phase10-2026-12/` 四卷宗＋本卷宗；零 commit/branch/PR；已跟踪文件零修改
- 方法：Read/Grep/Execute 只读取证；编辑直落仓内 `evidence/` 路径（r3 gotchas「工具层路径掩码」在本会话未复现——Read/Edit 对 `evidence/baton-recovery-phase10-2026-12/` 全程可读写，未走 staging 通道；每处编辑后 `sed -n`/`grep -n` 逐行回读落盘态）
- 落位后行数（2026-12-06 r4 实测，`wc -l` 帧，收工终态三次测量一致）：baseline-inventory-p10.md **358**（前 329）、census-initiator-fresh.md **423**（前 417）、census-dependency-verify.md **329**（前 305）、census-blocked-faces.md **136**（前 134）、本卷宗新建（77 行；基线卷宗 §七 R6/R6b 帧补入后由 357→358）

## 一、VAL-BASE-003 修复（baseline-inventory-p10.md）
- **BS-15b：NEW 行 trigger-droid.sh:1314 入表（五要素齐）**：`webhook-scripts/trigger-droid.sh:1314` 崩溃重试分支第三 exec 行（`p_droid_output=$(with_timeout 3600 "${DROID_BIN:-…}" exec \` 起行；守卫注释 `:1301-1305`「Retry on crash」＋log `:1306`「First exec crashed — retrying with integrity re-sign」＋`p_droid_exit=0` `:1313`；`--tag` 元数据 linear-gateway 形 `:1317`）。修复前全 phase-10 卷宗零提及（`grep -rn '1314' evidence/baton-recovery-phase10-2026-12/*.md` 修复前零命中）。入 §3.4 NEW-13 行＋§3.2 TD-09 exec 锚集扩为 `:1247/:1261/:1314`＋§六锚索引两行。
- **§3.4 枚举模式更正＋台账从实际命中行集重导**：r3 落盘模式 `DROID_BIN.{0,8}exec` 召回不足——真实发射形 `DROID_BIN:-$(command -v droid || echo /usr/local/bin/droid)}" exec` 在 `DROID_BIN` 与 `exec` 之间**实测 53 字符**（python3 逐行 `find` 间距；r3 铅引「56 字符」与本仓字节实态差 3，按 53 记，差异如实登记），`{0,8}` 上限 8 全漏 5 行发射行。改 `DROID_BIN.{0,70}exec`，**先对已知 exec 行集 7 行测召回 7/7 再记数**。台账从实际命中重导：r4 形逐根 webhook-scripts/ **49**／src/ **39**／actions/ **1**／cf/ **0** 合计 **89**（r3 形 44/75 对比帧保留）；逐类归类＝真实发射形 9 行（webhook-scripts 8 行：`trigger-release.sh:378` 裸形＋`trigger-error-droid.sh:323`/`gateway-patrol.sh:239,:247`/`trigger-droid.sh:1247,:1261,:1314`/`wiki-refresh.sh:174` 共 7 行 DROID_BIN 形；src 1 行 `run_lead.sh:304`）＋仓内裸 exec 2 行（run_lead `:304`/run_validator `:316`）＋argv 形 2 行（heartbeat `:559/:597`），其余 76 行全部 STUB/ECHO/注释/日志/守卫字面（逐文件逐行清单在 §3.4 台账段）。
- **:172「9 新调用点」对齐**：该行「9 条」指 BS-10 九条，保留但加注「BS-15 r4 增补四条后 §3.4 合计十三条」；§3.4 节标题/I-08/I-09/§四/§五 分母口径同步升级「全量＝47＋十三条」。
- **§3.2 ET-04 宿主列补 `:323`**：`:319,:326` → `:319,:323,:326` 三锚全列，与 §2.1 ET-04 行口径闭合（BS-12b 终态）。
- **叙事计数批（VAL-CROSS-002 面预防）**：①:146「8 件引到 3 个漂移宿主」→「**5 个 ID**（TD-18/MR-07/MR-09/TD-20/ET-15）」（§2.1 表行宿主列 grep 实测 5）；②:7/:150/:160「三笔提交（#965/#966/#967）落宿主」→「**四笔（#962/#964/#966/#967）；#965 零触碰**」（逐笔 numstat 帧：#962 gate-ledger+1/capabilities+1、#964 gate-ledger+1、#966 registry+17−1/gate-ledger+2、#967 registry+3−3/gate-ledger+4；#965 仅 tests/ 一文件）；③§五②「被 #962/#964/#966/#967 尾部追加」提交集合同步四笔。
- **§七 新增「写定数字重放帧」节**：15 帧表（R1..R15），见 §三。

## 二、VAL-CENSUS-002 修复（census-initiator-fresh.md）
- **表 B 删 trigger-release.sh 行（CIF-19 终局）**：r3 的「解释性改写」未消除三态冲突（per-item 处置计划迭代表 B 仍读成休眠独立件）。r4 直接删行：表 B 节头加历史注记（「release-announce 死推送腿」是死腿已拆的 ET-03 历史面，非在册独立件；脚本本体三态唯一登记在表 A L5/ET-05 行＝在跑）＋HTML 注释存档原行原文。表 B 现只余 B2-5 一件。
- **:295「仓外」措辞更正（CIF-25）**：`evolution_adapters.py` 非仓外孤儿件——仓内存在字节级相同受跟踪正本 `src/infra_core/engine/evolution_adapters.py`（`cmp` exit 0、双方 18,454 字节实测帧）；`evolution_utils.py` 为真漂移件（活 2,145 行 vs 仓正本 `src/infra_core/engine/evolution_utils.py` 2,368 行，`cmp` exit 1）。
- **:295/:394 rg 帧改多行真实形（CIF-22b 重导）**：`rg -n '"gh", "issue"'` 单行模式实扫 argv 起行**四处** `:1034/:1685/:2115/:2122`（r2/r3 写「五处含 ：1822」不可复现——`:1822` 行面只有裸 `"gh",`，该处为第五处 comment 写调用的**跨行展开段 `:1822-1831`** 起点；跨行展开两处 `:1428-1434`/`:1761-1767` 同理）。面六 `:295` 行、差异 #11④、锚索引 UT-r2 行、依赖卷宗 E8-4 行四处同步。
- **E9 行数 2092→1992**：`wc -l evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js` 实测 1992（r3 误记 2092）；表 D E9 行按「实测 1992＋r4 更正注」改写，`:878-886`/`:1814-1826` 判词锚不变（sed 回读逐字在位）。
- 差异节 #12 新增（本轮五组修复实录）。

## 三、VAL-CENSUS-003 修复（census-dependency-verify.md）
- **路 3 步 2 补 evolution_self_audit.py 读者（CDV-15）**：r2 只入路 2、未入路 3——同一失败点连续两轮残留。r4 把它入路 3 步 2 跨段调用点清单（三族→**四族**，读取族）：`:43` TRIGGER_DROID 路径＋`:222` check_trigger_droid()＋`:243` required_functions＋`:267` EVOLUTION_TRIGGER_REGRESSION；测试锁 `tests/test_evolution_scanner.py:4511-4578` 4 条逐名回读；保留函数双载体锚（活 `:203/:233`／仓 `:334/:364`，禁止跨载体套用）。CDV-9 块与 §九完整性自评同步。
- **路 3 步 1 解析器按 hooks.json 真实结构改写（CDV-14）**：r3 落盘形读 `trigger-rule.match.rules`/`match.environment` 两键——本仓六条目零该键（`match` 键集＝{parameter,type,value}），逐字执行六路由全打印 `args: [] | env: []` 空表＝永久绿。r4 改读真实结构：`trigger-rule.and[]`/`.or[]`（每元素 `match.parameter.{source,name}`＋`type`＋`value`）＋`pass-arguments-to-command`/`pass-environment-to-command`；新命令落盘为可逐字执行的多行 heredoc 形（白名单字段，零 value 泄漏），**实测六路由守卫头/argv/env 键名非空输出**（H1 `header:X-Webhook-Token`、H2 `header:X-Gitlab-Token`+`header:X-Wiki-Token`、H3 `header:X-CI-Secret`、H4 `header:X-Error-Token`、H5 `header:X-Posthog-Token`、H6 `header:X-CI-Token`）。顺带 3a 表 H6 行 env 误记 `X-ECHO-DROID`→守卫头 `X-CI-Token` 更正（X-ECHO-DROID 只是 env 注入项）。
- **:102 命中数 7→8**：`rg -n 'linear-to-droid' . --glob '!evidence/**' --glob '!.mission-research/**'` 逐字重放 8 行（R-7 跨 :480/:481 两行）；「7 命中」是表行数误读，判据改双口径「输出行 8／表行 7」。
- **:126 计数 18 文件/~78 行 → 17 文件/92 行**：`rg -c`（92）/`rg -l`（17）实测；117 分桶复算＝tests 92＋webhook-scripts 17＋src 8。
- **忽略树盲区披露（CDV-16）**：`--no-ignore` 增量步 1 **+49**（57 vs 8；`.worktrees/` 21＋`memory/` 28）、步 3 **+624**（743 vs 119 落盘形；`.worktrees/` 568＋`memory/` 56）；逐目录 awk 分桶帧在案；增量全为 doc/comment/字面，零新增调用边，判据不翻红；「全仓扫描」口径收窄为「在册跟踪树扫描」。
- E8-4 行（`:201`）rg 帧真实形重导（与普查卷宗同步）；锚索引补 UT-r3 行；差异节 #13 新增。

## 四、judgment call 预防性更正（census-blocked-faces.md:59）
- 「由具备 `admin:org_hook` 权限的大哥侧账号登录」→「具备 `admin:org_hook` 权限的账号可直读…（**能力条件描述，非点名操作员**）」：只陈述「读该端点需要什么权限」的能力事实，谁登录由裁定者决定；与该卷 `:28` 非指令框架（什么操作/在哪个平台面/销什么）同口径，杜绝「把操作员活派给大哥」读法。语义零变化。
- 传导重锚：baseline 接口锚 `:284`→`:285`（baseline 卷宗 329→357 行）；initiator 十处引用按 423 行时点第四次逐行回读重锚（C 表节头 `:335`、表体 `:339-346`、404 帧 `:263-266`、D/E 表与尾部锚全套）；§三 R1 段内 C 表锚 `:334`→`:339`；差异节 #10 新增。

## 五、叙事计数批
- baseline:146 五 ID（见 §一）；baseline:7/:150 四笔提交（见 §一）；dependency CDV-16 盲区披露（见 §三）；blocked-faces :59 措辞（见 §四）。

## 六、stated vs actual 全量重放总表（r4 硬性纪律：写定即重放＋收工全帧复放）

| # | 卷宗:位置 | 写定的数 | 重放命令 | stated | actual | 判一致 |
|---|---|---|---|---|---|---|
| 1 | baseline §3.4 台账 | r4 形逐根 49/39/1/0 合计 89 | `rg -n --hidden 'droid exec\|/dispatches\|gh pr merge\|gh workflow run\|DROID_BIN.{0,70}exec\|"gh", "workflow", "run"' <root> \| wc -l` 逐根 | 49/39/1/0=89 | 49/39/1/0=89 | ✅ |
| 2 | baseline §3.4 台账 | r3 形对比 44/75 | 同上换 `{0,8}` | 44（webhook-scripts）/75（全根） | 44/75 | ✅ |
| 3 | baseline BS-15b | `DROID_BIN..exec` 间距 53 | python3 对 `:1247/:1261/:1314`/`wiki-refresh.sh:174` 取 find 间距 | 53 | 53×4 | ✅（r3 铅引「56」不入卷，差异登记） |
| 4 | baseline NEW-13 | `:1314` exec 行＋守卫 `:1301-1306` | `sed -n '1314p'`＋`sed -n '1301,1306p'` | exec 起行＋Retry on crash 注释/log | 逐字在位 | ✅ |
| 5 | baseline §3.2 TD-09 | 三行 `:1247/:1261/:1314` 均 DROID_BIN 形 | `rg -n 'DROID_BIN.{0,70}exec' webhook-scripts/trigger-droid.sh` | 3 行 | 3 行（1247/1261/1314） | ✅ |
| 6 | baseline §3.2 ET-04 | `:319/:323/:326` 三锚 | `sed -n '319p;323p;326p' trigger-error-droid.sh` | 三行各含目标字面 | 3/3 | ✅ |
| 7 | baseline :172 注 | §3.4 合计十三条 | 数 §3.4 NEW 行 | 13（BS-10 9＋BS-15 4） | 13 行 NEW-01..13 | ✅ |
| 8 | baseline :146 | 5 个 ID 落漂移宿主 | §2.1 表宿主列 `grep -cE 'external-parts-registry\|gate-ledger\|module-capabilities'` | 5 | 5（TD-18/TD-20/MR-07/MR-09/ET-15） | ✅ |
| 9 | baseline :7/:150 | 四笔提交落宿主；#965 零触碰 | 逐笔 `git show --numstat`＋`git show --stat 2332ab8 \| grep -cE …` | 4 笔；0 | 4 笔（1/1/2/2）；0 | ✅ |
| 10 | baseline §2.2 | registry 87→103／gate-ledger 89→97／capabilities 1388→1389 | `git show <ref>:<path> \| wc -l` | 103/97/1389 | 103/97/1389 | ✅ |
| 11 | initiator 表 B | 表 B 只余 B2-5 一件 | 表行枚举 | 1 件 | 1 行（B2-5）＋节头注＋HTML 注释 | ✅ |
| 12 | initiator :295（CIF-25） | adapters `cmp` exit 0、18,454 字节；utils 活 2,145 vs 仓 2,368 | `cmp`＋`wc -c`＋`wc -l` | exit 0/18454；2145/2368 | exit 0/18454/18454；2145/2368 | ✅ |
| 13 | initiator/:295＋dependency E8-4 | argv 起行四处 ：1034/:1685/:2115/:2122 | `rg -n '"gh", "issue"' ~/.factory/webhook/scripts/evolution_utils.py` | 4 | 4（:1822 不在单行命中集，裸 `"gh",` 起行） | ✅ |
| 14 | initiator E9 | 1992 行 | `wc -l evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js` | 1992 | 1992 | ✅ |
| 15 | initiator E9 判词锚 | `:878-886`/`:1814-1826` 在位 | `sed -n '878p;886p;1814p;1826p'` | x-posthog-token/route 与 CI_WEBHOOK_BASE+/hooks/posthog-error | 逐字在位 | ✅ |
| 16 | dependency 路 3 步 1（CDV-14） | 新解析器六路由非空输出；守卫头六枚 | 落盘命令逐字执行 | 6 条；H1 X-Webhook-Token…H6 X-CI-Token | 6 条全非空；六守卫头逐枚一致 | ✅ |
| 17 | dependency CDV-14 更正句 | r3 形两键不存在、六路由空表 | `python3` 逐条核 match 键集＋r3 形命令重放 | 0 条目有 rules/environment；6 行空表 | 0；6 行 `args: [] \| env: []` | ✅ |
| 18 | dependency 路 3 步 2（CDV-15） | self-audit `:43/:222/:243/:267`＋测试锁 4 条 | `sed -n`＋`awk NR∈[4511,4578] && /def test_/` | 锚在位＋4 条测试名 | 逐字在位＋恰 4 条 | ✅ |
| 19 | dependency CDV-15 | 保留函数双载体锚 活:203/:233／仓:334/:364 | 双载体 `grep -n 'resolve_issue_ref()\|resolve_pr_ref()'` | 活 203/233；仓 334/364 | 一致 | ✅ |
| 20 | dependency :102 | 8 行（非 7） | 逐字重放该命令 | 8 | 8 | ✅ |
| 21 | dependency :126 | tests/ 92 行/17 文件；117＝92+17+8 | `rg -c … tests/ \| awk -F: '{s+=$NF} END {print s}'`／`rg -l … tests/ \| wc -l`／逐根分桶 | 92/17；117 | 92/17；117（webhook-scripts 17＋src 8）；**复放实录：重放脚本首版误用 `awk -F: '{s+=$1}'`（rg -c 输出形 `path:count`，`$1` 是路径前缀非计数）判 FAIL 92→0——当场按 `$NF` 改正，dependency :126 落盘命令同步改 `$NF` 并注记两种写法对照；这正是「写定即重放」纪律要拦的手误类** | ✅（改正后） |
| 22 | dependency CDV-16 | `--no-ignore` 增量 49（21+28）/624（568+56） | `--hidden --no-ignore` vs `--hidden` 逐形＋awk 分桶 | 49/624 | 57−8=49；743−119=624；21+28/568+56 | ✅ |
| 23 | blocked-faces :59 | 能力条件措辞落盘 | `sed -n '59p'` | 含「能力条件描述，非点名操作员」 | 在位 | ✅ |
| 24 | blocked-faces §六 | baseline 锚 `:285` | `sed -n '285p' baseline…md` | 受阻面移交句 | 在位 | ✅ |
| 25 | blocked-faces §六 | initiator C 表节头 `:335`/表体 `:339-346` 等 16 锚 | 逐行 `sed -n` 回读 | 全套实锚 | 16/16 一致 | ✅ |
| 26 | 卷首 | 四卷宗行数 358/423/329/136 | `wc -l` 四件（终态，三次测量一致） | 358/423/329/136 | 一致 | ✅ |

**复放纪律声明**：上表 26 帧在收工前用只读校验脚本（Execute 逐条重跑）全部重放一遍，actual 列即末次重放读数；任何一帧判不一致即停点改正后再收工。r3 实证「fix 轮自己的 stated-vs-actual 表 5/15 帧不成立」——本轮以「写定前先测、写定后即放、收工全帧复放」三段执行。

## 七、完整性自评
- r3 三 failed 断言的全部残留点＋judgment call＋叙事计数批逐条落地（§一..§五）；无「sibling location 漂移」新残留（每处编辑后按目标行回读，不按偏移平移）。
- 已知与铅引冲突如实登记两处：①`DROID_BIN..exec` 间距 r3 铅引 56 vs 本仓实测 53（按 53 记，铅引数不入卷）；②r3 铅引「5/15 帧不成立」的行号/计数清单逐帧复核，其中 row 7（2092）与 row 9（五处 rg）以本仓实测为准更正。
- 未覆盖范围（如实）：CF live 对账／平台侧 App/org hook（受阻面，前轮口径不变）；`com.memory.daily-evolve` sediment.py 三锚本轮未重读（读取策略边界拦，沿 r2 evidence 复用口径）。
- 收工自验：read-only-gate.sh（帧入 handoff commandsRun）＋§六 26 帧全量复放。
