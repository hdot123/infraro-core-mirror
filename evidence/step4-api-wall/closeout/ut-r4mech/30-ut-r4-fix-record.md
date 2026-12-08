# 30 · user-testing r4 修复记录（VAL-CROSS-001 第四轮＋VAL-CLOSE-001 回归收口：守卫真缺陷＋机械生成闭环＋四格＋虚假宣称改口）

- **触发**：m2 user-testing r4（validation synthesis round=4，树锚 09c3950）判定 VAL-CROSS-001 fail（27 passed/2 failed）＋VAL-CLOSE-001 转 fail。四族证据：①守卫真缺陷——`scripts/check_module_wall.py` `_impact_event_carrier` 对每条事件边返回目标模块首个 workflow 路径（M-CAP 边锚 droid-task.yml 生产侧 dispatcher；M-TIERS 五 producer 恒 ci.yml 首条在册 workflow），11 号件 :114/:103 照抄守卫输出＝载体失真；②四格——:20 M-QG paths 锚「modules.toml [module.M-QG]」表头不存在（modules.toml 用 `[[module]]` 数组行）、:51 SYS-ROOT 范围格「manifest」词不对应登记件（`.release-please-manifest.json`／`release-please-config.json` 归 M-REL）；③虚假宣称——01:16「13 行→24、五项→四项、33 判据」（distinct 判据实为 31）、29:88-89「六件→12 件、§1/§2 虚指、本批树 transcript 缺席」、08:81「140 件」窗口加法重复计数（`git diff --name-only 4185816 0be7965`＝135）、12:106「14/14 ALL-CAPTURED」自建集口径误写、12:99/:11 号件头部「合入态 1022/806」误标（分支头工作树帧，非任何 origin/main 提交值）；④复验器可被无声缴械＋31 判据玩具性出口自检（r4 validator 变异集 flow 151 施加 74 捕获 77 存活／main 108 施加 68 捕获 40 存活）。
- **收口策略（方法变更非范围变更，交付物不变）**：升级为**机械生成闭环**——对照表数据段由生成器渲染（三源推导），复验改为「生成器输出 vs 在树文本 diff」，负对照内置。零裁量改值残留：任一格篡改被 diff 结构性捕获（本件 §③ 实证）。

## ① 守卫真缺陷·带失败探针先行（契约先行：探针红→修→绿，判例常驻）

- **失败探针**：`tests/test_api_scrutiny_fix_contract.py::test_impact_event_carrier_is_real_consumer_side_listener`——按「消费方模块的 events_consumed 登记文件中实际含该 producer 名（workflow_run/repository_dispatch 段）」三源独立重推（TOML 登记名单 × 全仓 workflow 触发段扫描 × modules.toml paths 归属），与守卫 `--impact` 输出按 (consumer, name, carrier) 逐条对平。修前在 09c3950 树实跑 RED（M-CAP 边 `path=.github/workflows/droid-task.yml` ≠ 期望 exception-catcher.yml；transcript ut-r4mech/01 号件 §①②）。
- **修法**：`_impact_event_carrier(root, consumer_mod, event_name)` 重写——在消费方模块 modules.toml 在册 workflow 文件中找触发段（workflow_run 名单/repository_dispatch types，复用守卫既有 `wr_name`/`wr_dispatch` 解析器同源语义）**字面含该登记名**的文件，多命中取排序首；零命中＝登记 dormant（消费经编排链中介）→ 空串如实返回，不猜、不指到生产侧 dispatcher 或他模块监听者（判词纪律：--impact 是推导面非执法面，本修零执法语义变更；exit code 0/1/2 不变）。调用点 `cap["path"]` 改按消费方＋事件名解析；capability 去重键加 name（同载体两登记名＝两条边）。
- **修后 GREEN**：探针全绿＋`--impact M-CAP` event 边 `path=.github/workflows/exception-catcher.yml`（消费方 M-MERGE 真监听文件）＋`--impact M-TIERS` 五 producer 各显真实监听文件（M-HEAL→droid-review-watchdog.yml、M-MERGE CI/QA→auto-merge.yml、sentinel→exception-catcher.yml、M-QG→quality-gate.yml；M-DAR/M-PUB dormant 空串）——transcript ut-r4mech/01 号件 §③＋02 号件全 16 模块实跑帧。判例常驻（同文件 19 例全绿，本批 335 passed 含此）。
- **VAL-SYM-005 不回溯声明**：m1 已验证面＝consumers 清单四面推导（不含 path 字段）；本修是 path 字段语义修正（consumer-side 载体解析），consumers 集合推导零变更——`test_impact_registry_cross_check_three_modules`/`test_impact_event_faces_match_registry_cross_module` 等既有判例原样全绿。b1/07 号件 VAL-SYM-005 证据补注：其 04-impact-*.json 帧的 event path 字段曾受本缺陷影响（M-HOOK 帧含 `path=.github/workflows/droid-task.yml` 生产侧锚），r5 修后语义以 ut-r4mech/02 号件为准。
- **顺手适配（零削弱）**：`test_impact_mqg_includes_event_consumer_mmerge` 的载体断言 `path == quality-gate.yml` 锁的正是本批裁定的失真启发式（消费方 M-MERGE 真监听在 auto-merge.yml）——按修后语义收口为 `path == auto-merge.yml`，断言强度升格（错锚→真锚），非弱化。

## ② 对照表机械生成（11 号件表格主体→生成器渲染；散文引言保留）

- **生成器**：`evidence/step4-api-wall/closeout/gen-crosswalk-table.py`（stdlib-only；证据目录内工具，非执法脚本）。三源推导：两 TOML（tomllib 读登记正本：paths 计数/entry 组成/artifacts/events/state_reads/probes/seam from·to·verdict/syszone/external_faces）＋守卫 `--impact` 全 16 模块实跑（subprocess＋`--probe-root`，消费方集合与 event 载体逐边取自 JSON）＋缝登记（`[[direct_connection]]` 方向格逐字渲染）。输出 11 号件 `<!-- BEGIN/END GENERATED:crosswalk-data -->` 标记对之间内容（散文引言与口径段在标记对外，render 零触碰）。
- **三模式**：`render`（重写生成段）／`verify`（重渲染 vs 在树文本逐字节 diff，任一格篡改或真源漂移未重渲染 exit 1 打印首个 hunk）／`selftest`（负对照：内置三族已知坏 fixture——计数格漂移「9 条→8 条」、事件载体伪锚「exception-catcher→droid-task」、缝方向反转「M-DAR→M-PREP 反写」——逐一走「渲染→篡改→diff」断言必须被判捕获，任一 SURVIVED 或 fixture 失效即 exit 1）。
- **11 号件重生成**：数据段全量渲染（16 模块总表＋缝表＋系统区表＋事件/制品/状态读面＋消费边一览）；r4 四格随渲染自然修正——:20「等 12」行锚改为 `modules.toml [[module]] id="M-QG" paths 数组行`（表头真实存在语义）、:51 SYS-ROOT 范围格改为登记件逐词渲染＋「release manifest 两件归 M-REL 非 SYS-ROOT」显式注（modules.toml [M-REL] paths 机械重数）、:114 sentinel 载体＝`exception-catcher.yml workflow_run "Runner Image Pin Sentinel"`（M-MERGE 真监听）、:103 "Droid Task Executor" 载体＝exception-catcher.yml（droid-task.yml 仅出现在 events_produced→dispatch 双端对照行的生产侧指称）。散文引言保留＋真源声明改指生成器＋事件载体口径段（标记对外）。
- **复验器换代**：对照表数据段主复验通道＝生成器 verify（12 号件「r5 生成器闭环」节成文）；`12-crosswalk-r2-crosscheck.py.txt` 保留作 r1-r4 历史帧与旁证通道（头部补注 r5 口径）。r4 validator 复核三件套（数 distinct idx／变异出口行／自建变异集四族）在生成器上的对应＝selftest 负对照（内置、常驻、随表演进维护）。

## ③ 生成器修后自变异（结构性保证实证，transcript ut-r4mech/03 号件）

- selftest 三族负对照全 CAUGHT（exit 0）。
- 对 11 号件在树文本三处独立篡改逐一验证：变异 1 计数格 9→8 → verify exit 1（首个 diff 行 61 精确指认）；变异 2 事件载体伪锚回植 → exit 1；变异 3 缝方向反写回植 → exit 1；还原后 verify exit 0。**任一格篡改必被 diff 捕获＝结构性保证**（篡改文本≠渲染输出在生成层恒真，非判据清单依赖）。

## ④ r4 四格（随生成器渲染修正；机械真源）

| 格 | r4 指认（修前错值） | 修后（生成器渲染真值＋机械依据） |
|---|---|---|
| 11:20 | M-QG paths 格锚「modules.toml [module.M-QG] paths」（表头不存在——modules.toml 用 `[[module]]` 数组行＋`id="M-QG"`；`[module.M-QG]` 仅在 module-capabilities.toml:204 且无 paths 键；计数 12 本身正确） | 「等 12（锚 modules.toml [[module]] id="M-QG" paths 数组行）」——生成器 `_row_mod16` 对全部「等 N」行按数组行语义统一渲染锚 |
| 11:51 | SYS-ROOT 范围格列「manifest」（SYS-ROOT prefixes 六件不含任何 manifest；`.release-please-manifest.json`／`release-please-config.json` 归 M-REL） | SYS-ROOT 范围格＝ZONE_RANGE 登记件逐词＋显式注「（release manifest 两件归 M-REL 非 SYS-ROOT：.release-please-manifest.json）」（modules.toml [M-REL] paths `git grep` 机械重数） |
| 11:114 | 「ci.yml workflow_run "Runner Image Pin Sentinel"」（真载体 runner-image-pin-sentinel 监听面在 exception-catcher.yml；ci.yml 零次提及 sentinel——守卫启发式回溯缺陷的照抄帧） | 「exception-catcher.yml workflow_run "Runner Image Pin Sentinel"」（--impact M-TIERS 修后输出；M-MERGE 在册 exception-catcher 触发段字面含该名） |
| 11:103 | 「droid-task.yml workflow_run "Droid Task Executor"」（droid-task.yml:40-42 是 repository_dispatch 无 workflow_run:；消费方监听在 exception-catcher.yml——同根因） | 「exception-catcher.yml workflow_run "Droid Task Executor"」＋M-HOOK→M-CAP 双端对照行改注「dispatcher 文件＝生产侧；消费方 M-CAP 登记 dormant，载体空串」 |

## ⑤ 虚假宣称改口（逐处，机械重数为据；历史文本保留＋改口标注，不删帧）

| 处 | 修前（虚假宣称） | 修后（真实口径） |
|---|---|---|
| 01:16（可判定结论 8） | 「33 判据 33/33」「判据 28-31 五项新执法」「消费边一览表全量登记 13 行」 | 「31 个 distinct 判据全 MATCH（check() 调用点 33 处、distinct idx 31——机械重数）」「28-31 **四项**新执法」「消费边表全量登记」（行数随生成器渲染，不再锁 13 字面）；补 r5 批收口段 |
| 01:34（态1 表 VAL-CROSS-001 行） | 「33 判据 33/33 ALL-MATCH（全表机械闭环）」＋VAL-CROSS-001 态2 待转 | 「生成器机械闭环（verify diff 闭环＋selftest 负对照）」；态2 标注 r4 收口后转态1（r5 批修后即真，user-testing r5 终验） |
| 29:88（⑧ 修复面） | 「六件：修订 4＋新增 3（…29 本件＋回归 transcript 合并件）」 | r5 改口标注：`git diff --name-status 0be7965 09c3950`＝**12 件（9 M＋3 A）**（六件漏计 08/09/23 修订重入与 27/28 新增）；「回归 transcript 合并件」措辞删除（29 号件无内嵌回归帧） |
| 29:89（⑧ 回归判定） | 「29 号件 §1 帧 files=1026 syszone=810」「29 号件 §2 334 passed」（§1/§2 不存在；1026/810 是父树 0be7965 帧，本树 1029/813） | r5 改口标注：虚指 §1/§2 删除；「行为本身为真、缺本批自身树留证」如实成文；r5 批补本批树 transcript（ut-r4mech/31/32/33 号件） |
| 29:89（transcript 引用） | 「不存在 transcript 引用」——修前文本引用了不存在的 §1/§2 帧 | 修前文本虚指已标注；本批自身树 transcript 补齐（31/32/33 号件） |
| 08:81（累计窗口） | 「140 件累计＝106＋20＋14」 | **135 distinct**（`git diff --name-only 4185816 0be7965`＝135；20＋14 两窗重叠 5 件 00/01/07/11/12，窗口加法重复计数）；08:73 表补 #839 窗行（12 件 9 M＋3 A）＋本批窗口归类补全 |
| 12:106（23 号件关联宣称） | 「修后以 r2 全套变异集自测 14/14 全捕获」 | 12 号件 r3 节背景段补改口标注：14/14 系 23 号件自建集口径误写，r2 主 validator 独立帧 14 applied 2 caught 12 survived（r2-main-checks/02）；盲区 r4 批 28/28 闭合（27 号件） |
| 12:99（判据 17 行）＋11 号件头部指纹格＋00-index 21 号件行 | 「合入态帧 1022/806」 | 「#838 分支头工作树帧 1022/806」（非任何 origin/main 提交值——#838 实际合入 0be7965＝1026/810）；三处同步改口 |
| 11 号件头部 | （r4 未抽样处） | 「本批…合入态」措辞清除；载体口径段（标记对外）成文 |

## ⑥ 守卫改动面与测试面适配清单（零削弱声明）

- `scripts/check_module_wall.py`：`_impact_event_carrier` 重写（判词零增删改——该函数是 --impact 推导面，非执法判词；exit code/fail-closed 行为零变更）＋调用点签名适配＋event capability 去重键加 name。
- `tests/test_api_scrutiny_fix_contract.py`：新增判例 1（`test_impact_event_carrier_is_real_consumer_side_listener`，三源对平＋16 模块全腿）＋适配 1（`test_impact_mqg_includes_event_consumer_mmerge` 载体断言按修后语义收口，强度升格）。其余 17 例零触碰。
- mission 套 335 passed（334 基线＋1 新增）——零删除、零断言弱化、零 marker/exit code 变更。
- ruff 双绿＋mypy strict 绿（触及面 transcript ut-r4mech/33 号件）。

## ⑦ 清理

- 本地 step4-ut-crosswalk-final（69c928f，与 origin/main 09c3950 树逐字节同——`git diff main 分支 --stat` 空机械核验后 `git branch -D`，squash 合入态「not fully merged」提示为祖先链形态非内容漂移）；checkout main fast-forward 至 09c3950。工作分支 step4-ut-crosswalk-mech 承接本批。

## ⑧ 零执法面声明与验证

- 修复面＝scripts/check_module_wall.py（--impact 推导面 1 函数）＋tests/test_api_scrutiny_fix_contract.py（判例 1＋1）＋evidence/step4-api-wall/closeout/（11 号件重生成＋12 号件改口＋00/01/08/12-crosswalk-r2-crosscheck 头注＋29 号件改口＋30 本件＋ut-r4mech/ 七件＋gen-crosswalk-table.py）。登记 TOML／ci.yml／ruleset／workflow 零触碰；执法判词零增删改（--impact 为推导输出面）。
- 混合变更守卫留痕：本批变更集触及登记/守卫面（check_module_wall.py）＋功能面（测试件），变更集文件带 `# wall-registry-change: true` 声明行（tests/test_api_scrutiny_fix_contract.py docstring）——--changes 模式 RED（无声明）→GREEN＋NOTE 留痕（带声明）transcript ut-r4mech/04 号件。
- 回归四件套（本批自身树帧）：full-repo exit 0 violations=0（ut-r4mech/32）＋mission 套 335 passed（ut-r4mech/31）＋ruff 双绿＋mypy 绿（ut-r4mech/33）＋生成器 verify/selftest 绿（ut-r4mech/03）。
- 越界纪律：四格改值全部由生成器从登记正本渲染（零手写改数）；守卫修法按「消费方登记文件实际含 producer 名」解析（feature 指定修法原文）；无白名单扩大/归属改判/移文件。
