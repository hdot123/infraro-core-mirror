# VAL-DIFF-001 基线→终态累计 diff 逐文件归类（合同集）

基线锚：`4185816`（第三步收尾，918 tracked files）｜终态锚：`8147cea`（PR #833 合并，998 tracked files）。
`git diff --name-status 4185816 8147cea`：**106 件（80 A ＋ 26 M），零 D、零 R**——零文件删除、零 rename（零"移文件掩盖越界"面）；8,569 insertions / 274 deletions。
**推导口径（scrutiny r1 修正，机器复数铁则）**：本件全部类计数由 `git diff --name-status 4185816 8147cea` 程序化推导，name-status 每行恰好映射一个合同集行（106/106 全归类）；零 diff 文件（核验记录行）不计入类计数。计数复核命令：`git diff --name-status 4185816 8147cea | awk -F'\t' '{print $1}' | sort | uniq -c`。

## 归类合同集（六大类，每类列全件）

### 类1 登记正本（docs/specs 两 TOML＋key-registry）——3 M
| 文件 | 批 | 语义 |
|---|---|---|
| docs/specs/module-capabilities.toml | B1/B2/B3/#831/#833 | schema 2→3→4＋api 七要素升格＋协作五键＋seam_review/pending_exceptions/probe_classification/external_faces＋adv 修正 |
| docs/specs/modules.toml | B3 | SYS-DOCS 26 件逐件改判入模块 paths（兜底收窄） |
| docs/specs/key-registry.toml | #828/#833 | 消费锚行号同步（workflow 行漂移，零语义改动） |

### 类2 守卫/脚本面（scripts/ ＋ pyproject.toml 配置子面）——scripts 3 M ＋ 1 A；pyproject 1 M
| 文件 | 批 | 语义 |
|---|---|---|
| scripts/check_module_wall.py | 全批 | 符号捕获＋四新判词＋uses 执法＋混合守卫＋豁免区反向校验＋adv 五族修正（判词只增不改，exit 0/1/2 不变） |
| scripts/module_resolution.py | B3 新增 | 共享归属解析器（stdlib-only 单源） |
| scripts/hardening_baseline.py | B3 | resolve_owner 瘦包装切共享解析器（对平测试锁等价） |
| scripts/quality_gate_unlock_rerun.sh | #828 | 死锁判别器逐行 json 解析修复（诊断件随 #829） |
| pyproject.toml（配置子面） | B3 #830 | 仅 `[tool.deptry] known_first_party = ["module_resolution"]` scoped 单条目（scripts/ 裸名 sibling import 的 deptry DEP001 修复；红绿证据 `evidence/step4-api-wall/b3/10-deptry-dep001-fix-record.md`＋`11-deptry-dep001-red-green.txt`；依赖声明面零变更） |
| scripts/check_doc_lane.py | — | **零 diff**（doc-lane 语义本 mission 未触碰，核验记录） |

### 类3 workflow 面（.github/workflows/）——2 M（语义＝报批内）
| 文件 | 批 | 语义 |
|---|---|---|
| .github/workflows/ci.yml | #833 | **注释文本更正**（--changes 判词未接线 CI 的口径成文）；guards job 拓扑/步骤/命令零改动 |
| .github/workflows/quality-gate.yml | #828 | QG 死锁根治：wr 腿独立并发组（quality-gate-wr-<run_id>）——CI 修复类 feature（ci-qg-deadlock-repair 独立编队，验收挂 VAL-REG-001 复绿），属「QG 门自体修复」非执法面语义改动；契约测试 test_quality_gate_contract 同批锁定 |
| 其余 25 workflow | — | **零 diff**（board-sync/droid-review/auto-merge/evolution 等全部未触碰，核验记录） |

### 类4 契约/测试面（tests/）——区间内 6 M ＋ 7 A（test_module_wall_ci_wiring.py 为 F5 自批 8147cea..ab8ea5a 改件，不计入本区间）
| 文件 | 批 | 语义 |
|---|---|---|
| tests/test_api_symbol_contract.py | B1 新增＋后续适配 | VAL-SYM 判例 48 件 |
| tests/test_api_collab_contract.py | B2 新增＋后续适配 | VAL-EVT/ART/STAT/USES 判例 59 件 |
| tests/test_api_b3_contract.py | B3 新增＋#832 适配 | B3 面 27 件 |
| tests/test_api_scrutiny_fix_contract.py | #831 新增 | scrutiny r1 收口判例 18 件 |
| tests/test_api_adv_r1_contract.py | #833 新增 | adv r1+r2 判例 24 件 |
| tests/test_tree_probe_lock_contract.py | #832 新增 | 锁契约执法 16 件 |
| tests/tree_probe_lock.py | #832 新增 | 真树变更互斥锁单源 helper |
| tests/test_module_wall.py | B1/B2/#832 适配 | 探针树 fixture＋新判例 |
| tests/test_module_wall_ci_wiring.py | **F5（8147cea..ab8ea5a，终态锚后自批）** | VAL-PROBE-002 收口：守卫调用形态 `in`→恰等（‖| true 软化面锁定，零断言削弱）；不在基线 4185816→8147cea 区间（09 全表基线为终态锚，故不列行） |
| tests/test_module_capabilities_contract.py | B1/B2/B3 | schema v3/v4 键集＋负例族 |
| tests/test_modules_toml_contract.py | — | **零 diff**（区间内未触碰；F5 收口仅涉 wiring 件，核验记录） |
| tests/test_hardening_baseline_contract.py | B3/#832 | 平手口径适配＋锁收编 |
| tests/test_quality_gate_contract.py / test_qg_unlock_rerun.py | #828 | QG 修复契约 |
| tests/script_module_helpers.py | B1 | 帮助函数适配 |

### 类5 证据面（evidence/）——72 A（step4-api-wall 六目录）＋ 10 M（step3 基线指纹 seal 重算）
step4-api-wall 六目录 A 件（机械计数）：b1=10／b2=16／b3=15／b3-fix=17（含 08-race-fix/5）／ci-repair=6／adversarial=8，合计 72 A；step3-modularization/baseline-fingerprints/ seal 重算 10 M（M-DAR/M-EVO/M-GOV/M-HEAL/M-MERGE/M-QG/M-RPACK/M-SPEC/M-TIERS/summary 九模块 JSON＋summary）。纯取证材料，零执行语义。

### 类6 治理文档——1 M
| 文件 | 批 | 语义 |
|---|---|---|
| docs/governance/gate-ledger.md | B3 | gate-ledger 台账同步（登记变更记录） |

## 否定面核验（VAL-DIFF-001 硬要求）

- **零 workflow 本体语义改动（除报批内）**：27 个 workflow 仅 ci.yml（注释文本）＋quality-gate.yml（#828 死锁修复，独立 CI-repair feature 契约锁定）有 diff；本 mission 面墙执法面的 CI 接线（guards job）零结构改动。
- **零业务逻辑改动**：src/infra_core/ 下零 diff（engine/packs/governance 等 189 模块件全部未触碰）；runner-tools.toml 零 diff；pyproject.toml 仅 `[tool.deptry] known_first_party` 单条目（B3 deptry DEP001 修复，见类2 配置子面）。
- **零 engine 源码改动**：src/infra_core/engine/ 零 diff（VAL-SRC-002 报批的 publish_findings 机械替换未执行——批准前暂留例外，见 10 号件）。
- **零依赖变更**：pyproject 依赖声明面／uv.lock／requirements 零 diff（stdlib-only 硬约束维持；pyproject 唯一 diff 是 deptry lint 配置的 known_first_party 单条目，非依赖面）。
- **零 rename/删除**：name-status 全表零 R 零 D（106 件全 A/M）。

### 区间外自批披露（8147cea..ab8ea5a，F5 收档批）

终态锚 8147cea 之后、本收档包落盘的同批自改面（09 全表窗口外，单列披露）：closeout/ 15 件全 A＋tests/test_module_wall_ci_wiring.py M（VAL-PROBE-002 恰等收口，零断言削弱）。本修复轮（scrutiny r1）另以新 PR 追加本目录 6 件修订，同样属收档自批面。

## 区间外修复批窗口（closeout 面，2026-11-24 r4 批补录、r5 批增补 #839 窗；git diff --name-status 机械重数）

基线区间 4185816..8147cea 之后的全部修复批窗口逐窗归类；每窗计数可由所附 uniq -c 命令机械复核。全部窗口零代码/零登记面文件（每窗 `git diff <a> <b> -- docs/specs scripts tests .github src pyproject.toml`＝空，唯 8147cea..f59b048 窗含 wiring 测试 1 M——见类4 F5-own 行）。【r5 补录】本批（#839 后继批 fix-ut-m2-r4-generator-closure，分支 step4-ut-crosswalk-mech）窗口见新表第四行（12 件全 closeout 面＋生成器＋ut-r4mech 取证件，含本件修订——窗口行数按修前树 09c3950 计）。

| 窗口 | 件数 | 构成 | 合同集归类 | 复核命令 |
|---|---|---|---|---|
| 8147cea..f59b048（#835/#837，F5 收档＋scrutiny r1 修复） | 20（19 A＋1 M） | closeout/00-18 号件＋12-crosswalk-crosscheck.md（F5 收档批 14 A＋scrutiny r1 修复批 5 件修订＋修复批新增 15-18 四件）＋tests/test_module_wall_ci_wiring.py | 19 A→类5（closeout 子目录，F5/scrutiny-r1 小计）；1 M→类4（F5-own 恰等收口行，非基线区间） | `git diff --name-status 8147cea f59b048 \| awk -F'\t' '{print $1}' \| sort \| uniq -c`（→18 A＋1 M＋1 A＝19 A＋1 M） |
| f59b048..0be7965（#838 squash，ut r1/r2 修复） | 14（5 M＋9 A） | 00/01/07/11/12 号件修订＋12-crosswalk-r2-crosscheck.py.txt／19-26 号件新增（ut r1/r2 修复批） | 全部→类5（closeout 子目录，ut-r1/r2 小计）；零代码/测试/登记面 | `git diff --name-status f59b048 0be7965 \| awk -F'\t' '{print $1}' \| sort \| uniq -c`（→5 M＋9 A） |
| 3a77033..b91e14a（r2-findings 追加 commit 窗，PR #838 head） | 12（8 M＋4 A） | 00/01/07/11/12-crosswalk-r2-crosscheck.py.txt/19/21 号件修订＋23/24/25/26 号件新增 | 全部→类5（closeout 子目录，ut-r2-findings 小计）；零代码面 | `git diff --name-status 3a77033 b91e14a \| awk -F'\t' '{print $1}' \| sort \| uniq -c`（→8 M＋4 A） |
| 0be7965..09c3950（#839 squash，ut r3 修复/r4 批——r5 补录） | 12（9 M＋3 A） | 00/01/08/09/11/12-crosswalk-r2-crosscheck.py.txt/19/23/24 号件修订＋27/28/29 号件新增（ut r3 修复批） | 全部→类5（closeout 子目录，ut-r3 小计）；零代码/测试/登记面（`git diff --name-only 0be7965 09c3950 -- docs/specs scripts tests .github src pyproject.toml`＝空，机械核验） | `git diff --name-status 0be7965 09c3950 \| awk -F'\t' '{print $1}' \| sort \| uniq -c`（→9 M＋3 A） |

累计可解释口径（r5 批机械重数修正）：基线合同集 106（4185816..8147cea）＋closeout 修复批**去重 29 件**（`git diff --name-only 8147cea 0be7965`＝29——20＋14 两窗并集去重，重叠 5 件 00/01/07/11/12 号件在两窗均出现；修前「34 件累计＝20＋14」把窗口行数相加当去重文件数，重复计数 5 件）＝**135 件累计**（`git diff --name-only 4185816 0be7965`＝135，机械核验；修前「140 件累计」为窗口加法重复计数误差）；全部归入六大合同集（106 件原归类不变；closeout 面全数落类5/类4-F5-own）；3a77033..b91e14a 的 12 件为 f59b048..0be7965 窗内件的后续修订（同一批 PR 的两段历史，不另增累计件数——0be7965 与 b91e14a tree 哈希一致 67658f55 机械核验）。

全件清单（106 行）：`09-diff-filelist.txt`（本目录）；两修复批窗口全表（20＋14 行）：09 号件「区间外修复批窗口全表」节。
