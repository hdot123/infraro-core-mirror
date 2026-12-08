# 19 · user-testing r1 VAL-CROSS-001 修复记录（六计数格 ＋ 抽样扩展 ＋ 锚前移 ＋ 措辞修正 · doc-only）

- **触发**：m2 user-testing r1（validation/m2-adversarial-closeout/user-testing/synthesis.json，树锚 f59b048）判定 VAL-CROSS-001 fail：11 号件六个计数级格子与登记真源不符；12 号件 r1 抽样（26 项全字段级）从未覆盖计数级格子。
- **根因定性**：两 TOML 真源在 8147cea..f59b048 字节不变（`git diff 8147cea..f59b048 -- docs/specs/` 空）；r1 字段级抽查 10/10 全对＝语义面无错——六格为纯作者笔误，修复＝逐格按真源改值＋抽样扩展防再犯。
- **修复窗口真值**：基线 4185816 → 修前 head f59b048 → 修后 head＝本批 PR 合并 commit（01 号件终态锚字段同步前移）。

## ① 十格逐一改值（tomllib 机械重数；六失败格带登记行锚＋sweep 三同族格＋stale 指纹格）

| 格 | 修前（错值） | 修后（真值＋锚） | 机械重数 |
|---|---|---|---|
| M1 事件 headline | 「workflow_run 13 对」 | 「workflow_run 名实例 15＋dispatch 1＋通配 1」 | Σ producers name-instances＝M-DAR1＋M-PUB3＋M-QG2＋M-MERGE7＋M-HEAL2＝15（13＝B2 前普查口径，未随 M-MERGE 名单并集化〔7 名 union〕更新，无登记锚） |
| M2 制品 headline | 「制品契约面（6 条）」 | 「制品契约面（登记条目 9 条）」 | artifacts entries＝M-DAR3＋M-PUB2＋M-TIERS3＋M-REL1＝9（6＝表格物理行数，M-TIERS 三名 bundle 行被collapse） |
| M3 M-SPEC guard_test | 「guard_test: test_module_wall.py」 | 「guard_test: test_modules_toml_contract.py＋test_module_capabilities_contract.py（锚 module-capabilities.toml:91）」 | [module.M-SPEC] guard_test 两件；test_module_wall.py 全表 0/16 命中（未登记锚） |
| M4 M-MERGE local_uses | 「local_uses: 3 条」 | 「local_uses: 2 条（auto-merge-pipeline.yml＋workflows/ 目录，锚 module-capabilities.toml:258）」 | local_uses 列表 len=2 |
| M5 M-EVO api | 「api：evolution 五模块级＋engine 包级」 | 「api：七模块级（scanner/heartbeat/version_sync/self_audit/utils/adapters＋engine 包级，锚 module-capabilities.toml:317-325）」 | api 7 条＝模块级 6＋包级 1＋符号级 0 |
| M6 M-HOOK entry | 「webhook-scripts 9 件＋extract_anchor.py」 | 「entry：webhook-scripts/ 目录锚＋7 件显式 .sh（逐名列出）＋anchor_gate.py（entry 共 10 条，锚 module-capabilities.toml:380-391）」 | entry 10 条＝目录锚 1＋显式 webhook-scripts .sh 7＋engine 件 2 |

另：11 号件头部七要素段下增「登记行锚」口径节（行号漂移时以锚文本＋tomllib 重数为准）。

### ①b 全表 sweep 三同族格（r2 扩展抽样机械扫描抓获，非 r1 失败载荷）

| 格 | 修前（错值） | 修后（真值） | 机械重数 |
|---|---|---|---|
| M-QG 归属 paths | 「等 10」 | 「等 12（锚 modules.toml [module.M-QG] paths）」 | modules.toml M-QG paths=12 |
| M-DAR entry | 「engine/droid_review 9 脚本」 | 「engine/droid_review 8 脚本（entry 共 9 条，锚 module-capabilities.toml:94-104）」 | entry 9 条＝engine 脚本 8＋lead workflow 1 |
| M-EVO entry | 「entry：三 workflow」 | 「entry：双 workflow（scan/heartbeat）」 | entry 内 workflow=2（governance workflow 已在 B3 改判 M-GOV） |

三格同族性质＝散文摘要计数与登记重数口径漂移（无语义错误），随本批一并修正并把全表「等 N」行纳入常驻对平（12 号件判据 14）。

### ①c 覆盖口径 stale 指纹格（validator mismatch record 点名项，随 r2 批一并闭合）

- 11 号件头部「全项目覆盖口径」行守卫指纹 files=998＝module 216＋syszone 782 为 8147cea 时点帧（syszone 801 自 #837 evidence 落区后漂移）→ 改为 **files=1017＝module 216＋syszone 801 @ f59b048**（21 号件实测帧；本批新增取证件后分支头帧 files=1022＝216＋806，21 号件含 add 后复跑帧；files/syszone 随取证件增减漂移不锁，module=216/unresolved=0 为登记面活值），F5 时点帧 998/782 保留在 04 号件并在行内标注出处；unresolved=0 结论不变。【r5 措辞更正】「合入态为 files=1022」系误标——1022/806 是 #838 分支头工作树帧（非任何 origin/main 提交值），已按分支帧口径改口（11/12 号件同步）。
- 复验器判据 17（指纹帧 module=216 两帧一致＋unresolved=0 两帧一致断言；files/syszone 漂移面不锁——files 总数随 evidence 取证件结构性漂移，commit 无法包含自身合并 commit，锁 files=HEAD 不可满足）随批入列。

## ② 12 号件 r2 增批（抽样扩展，防再犯）

- 抽样面从「字段级」扩展到**全部计数级格子**：六失败格 headline/行内计数格＋相邻计数格（state_reads 总数、probes 计数、probe_classification entries/uncovered、缝表计数）＋per-module 行集合（事件 7 行名单集合等价、制品四生产方 entries 计数含 M-TIERS bundle 拆分）＋全表「等 N」paths 行与 entry 组成短语（sweep 判据 14-16）。
- **sweep 实效**：判据 14-17 全表机械扫描在三处 r1 未抽查的格子上抓获同族计数漂移（M-QG paths 10→12、M-DAR 9 脚本→8＋entry 9、M-EVO 三 workflow→双 workflow），validator 点名的 stale 守卫指纹格（998/782→1017/801）一并闭合——「扩展抽样」不仅补锁六失败格，还主动清掉了全部残余计数格。
- 17 判据 tomllib×正则抽格机判实跑 **17/17 ALL-MATCH**，transcript 原样嵌入 12 号件 r2 节；r1 的 26 项历史记录原样保留。

## ③ 01 号件锚前移＋07 号件措辞修正

- **01 号件**：固定提交锚 8147cea→**f59b048**（8147cea 降为 F5 时点锚保留）；锚句增窗口增量声明（#835/#837 两批＝20 件机械核验 `git diff --name-only 8147cea..f59b048`）＋两 TOML 窗口字节不变声明；可判定结论第 8 条与态1 表对照行同步为「26 项＋r2 17 项 ALL-MATCH」。【r4 补记：本行修前文本「13 项」系笔误——r2 增批实际判据 17 项（12 号件 r2 节 transcript 17/17 为机械证据），已由 r4 批更正】
- **07 号件**：#826/#833「auto-merge 合入」表述改「直接 squash」（原始时间线口径）——脚注星注与 §2.4 判词两处；判词改「squash 合入双形态」（#827/#830 等六件=auto-merge 腿排队承载，#826/#833=token 全绿后直接 squash）；required 前置零绕过、零 --admin 结论不变（此为措辞精度修复，非覆盖宣称变更）。

## ④ 零代码面声明与验证

- 修复面＝evidence/step4-api-wall/closeout/ 十件：修订 5（00/01/07/11/12）＋新增 5（本件 19＋20/21/22 回归 transcript＋12-crosswalk-r2-crosscheck.py.txt 复验器固化件）；零 scripts/／tests/／docs/specs/／.github/／workflow 改动；登记 TOML 零触碰（真源地位不动）。
- 回归三件套复跑（本修复批，全部在终态树重跑留证）：mission 套 334 passed（20 号件）＋守卫 full-repo exit 0 violations=0（21 号件）＋ruff 双绿（22 号件）。回归判定面＝scripts/tests 行为契约，evidence 文本件后继润色不在任何判定面（守卫不扫 evidence/ 内容、零契约锚指向 closeout、零测试读 closeout 面——tomllib [anchor] 清单机械核验）。
- 越界纪律：计数格改值全部以 tomllib 重数为据，无目测改数；本批 diff 无白名单扩大/归属改判/移文件。
