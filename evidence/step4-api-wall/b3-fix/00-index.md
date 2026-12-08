# scrutiny r1 修复批（fix-scrutiny-r1-wall-gaps）— 探针红绿与四面抽查留证索引

分支 `step4-fix-scrutiny-r1-wall-gaps`；基线 main=`d270548`（#830 已合并）。
本批修复 m1 scrutiny r1 报告的四项（2 blocking＋1 required-to-close＋1 加固），
全部围绕 `scripts/check_module_wall.py`＋证据面，判词/exit code 只增不改。

## 编号件清单

| 件 | 内容 |
|---|---|
| 01-contract-first-red.txt | 契约先行红：新判例 15 failed / 3 passed（修复前守卫无此执法面） |
| 02-triple-verdict-closed-loop.txt | 三合一连贯闭环（VAL-CROSS-003 证据面）：真树单次运行三类判词全红＋逐判词模块归属（M-TIERS/M-GOV/M-HOOK/M-EVO）→ 还原绿 → git 零残留 |
| 03-mission-suite-green.txt | mission 套 294 passed（276 基线＋18 新判例） |
| 04-fullrepo-green.txt | full-repo exit 0（files=969 module=216 syszone=753 unresolved=0 violations=0） |
| 05-multiline-flow-probe.txt | 多行 flow 探针（形态 A 键悬空跨行 `[..]`＋形态 B inline 首项）：wr＋dispatch 双判词红（点名 M-TIERS）→ 撤销绿 |
| 06-impact-M-QG.json | --impact 四面抽查：M-MERGE 事件消费 Quality Gate（carrier=quality-gate.yml） |
| 07-impact-M-EVO.json | 四面抽查：M-CAP api＋state-read（config.yml）、M-RPACK state-read（mirrors.toml） |
| 08-impact-M-DAR.json | 四面抽查：M-PUB api＋artifact（lead pattern fnmatch 命中） |
| 09-impact-M-HOOK.json | 四面抽查：M-CAP api＋event（droid-task dispatch 链，carrier=droid-task.yml） |
| 10-impact-M-CAP.json | api 面回归：M-EVO（B1 判例语义零削弱） |
| 11-deptry-note.md | scripts/ 首方裸名 import 面核查（零新增，deptry 登记面不受影响） |

## 四项修复对照

| scrutiny r1 项 | 修复 | 判例/证据 |
|---|---|---|
| ① VAL-EVT-001 blocking：多行 flow 名单零执法 | `_yaml_str_list_items` 前置 `_join_flow_block_lines`（键悬空/inline 首项两形态拼接到 `]`）；wr_name/wr_dispatch 单元判例＋真树 round-trip（PyYAML 对平）＋探针树红绿 | 01/05＋tests/test_api_scrutiny_fix_contract.py 8 例 |
| ② VAL-CROSS-003 证据缺：三合一闭环 transcript 从未产出 | 真树注入三面探针（未登记符号＋事件＋状态读）单次运行三判词全红、原因含模块归属→还原→绿→套绿 | 02/03/04（断言验证权在 user-testing，本批不 claim） |
| ③ VAL-SYM-005 required-to-close：--impact 仅 api/entry 面 | `_consumers_of_module` 扩 events/artifacts/state_reads 三面（登记推导：目标工作流 display name＋events_produced 词表 / download↔upload fnmatch / 跨模块归属）；≥5 模块抽查对平 | 06–10＋tests/ 5 例 |
| ④ 加固：backslash 续行/内联首括号 from-import fallback 假绿 | `py_import_names` 块拼接覆盖两形态（逐符号执法）；`_fallback_import_names` 对含尾逗号/反斜杠/括号的不可解析 from 行拒产模块级授权 | tests/ 5 例（含探针树红判例） |

## b2 evidence 07 号件表述更正

evidence/step4-api-wall/b2/07-probe-matrix-record.md §2 表内
「inline/block 清单双形态」表述不准确：当时解析实态为同行 inline 与 dash
块两形态＋**多行 flow 形态零捕获盲区**（exception-catcher.yml:59-66 即此
形态，wr_name 返回 ()，对注入未登记 producer 恒绿）。该历史缺口随本批
修复收口（round-trip 对平测试常驻防回潮）；07 号件 §2 表行已同批增注。

## 同批登记面

零登记 TOML 变更（schema v4 不动；判词/exit code 零变更）。守卫本体
（check_module_wall.py）＋新测试件（tests/test_api_scrutiny_fix_contract.py）
＋evidence 三面为全部 diff。

## 择路依据（CI 效率口径）

守卫触发面变更（events/impact/符号捕获三处）→ 验证面＝守卫本体全形态
单元＋mission 套九件（294 passed）＋full-repo 硬基线＋ruff 双命令；全量
回归保留 CI·QA（本地禁长跑）。
