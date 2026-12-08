# F4 对抗复核 r1 报告存档（模型 A：sonnet-auditor）

- 复核时点：2026-11-23；auditor=sonnet-auditor（claude-sonnet-5-5，异构模型 A）。
- 审计基线：本地 HEAD `07882a0`／origin/main `041181f`（`git diff origin/main HEAD` = 0，内容同态；案卷 01 号件笔误写 041181f，两 commit diff 为空故复核有效性不受影响）。
- 探针面：`/tmp/r1probe/`（真树 tracked 989 件复制探针树）；真树零写入（最终 `git status` 与会话起始一致）。
- 本存档＝auditor 报告全文（编排器逐字收录，处置见 03 号件）。

---

## 一、复核基线与工具实测摘要

| 命令 | exit | 结果 |
|---|---|---|
| `check_module_wall.py --full-repo`（真树） | 0 | `files=989 module=216 syszone=773 unresolved=0 violations=0`，与基线一致 |
| `--references <f>`，对 9 条缝 evidence 去重后的 28 个文件逐件跑 | 全 0 | 28 件全 clean |
| `--impact M-DAR/M-EVO/M-PUB/M-QG` | 全 0 | 输出与登记 TOML 一致：M-DAR→M-PUB（api＋artifact），M-EVO→M-CAP/M-HOOK/M-RPACK，M-PUB→M-DAR/M-HEAL/M-MERGE，M-QG→M-MERGE/M-PUB |
| 探针树副本 pytest 8 个契约件 | 0 | `274 passed, 2 skipped` |
| 真树 27 个 workflow 的 `wr_name`/`wr_dispatch` 与 PyYAML 真值逐件对平 | — | mismatch=0 |
| 真树全部 `.py`（2804 个 import）逐个对比 `py_import_names` 与 ast.walk 真值 | — | 14 个 import 站点被漏捕（F1） |

## 二、三维攻防记录

### 维度一：误报（合法调用被误拦）

| # | 探针 | 结果 | verdict |
|---|---|---|---|
| 1-28 | 9 缝 evidence 28 个合法调用面 `--references` | 全 clean | 无误报 |
| 29 | 真树全量 `--full-repo` | exit 0 | 无误报 |
| 30-33 | `--impact` 4 模块对照登记 | 一致 | 通过 |
| FP-1/FP-2 | 合法 wr `branches:` 块 dash 项／`types: [completed, in_progress]` | 误报为 producer（现真树零存活） | info（I2，fail-closed 方向） |

### 维度二：漏报（未登记通道仍绿）

**A. import 符号捕获**（单元＋探针树 CLI；对照 A0/A1＝单行/无注释括号形态守卫红）：

| 形态 | py_import_names | CLI 实测 | verdict |
|---|---|---|---|
| `from X import (  # noqa` 开括号行内注释 | `[]` | A2 exit 0 | 假绿（F1，预置发现①） |
| `(a,  # c\n ghost)` 首符号行内注释 | `[]` | A4 exit 0 | 假绿（F1 扩展） |
| `from X import(  # c` 无空格括号 | `[]` | — | 假绿（F1 扩展） |
| `from .X import (  # c` | `[]` | — | 假绿（F1 扩展） |
| `x=1; from X import ghost` | `[]` | A5 exit 0 | 假绿（F6） |
| `if 1: from X import ghost` | `[]` | A6 exit 0 | 假绿（F6） |
| `from<TAB>X import ghost` | `[]` | A7 exit 0 | 假绿（F6） |
| `import X, \` 续行到 `Y` | 只捕 X | A8 exit 0 | 假绿（F6） |
| `from . import ghost` | `[]` | A9 exit 0 | 假绿（F6） |
| `from pkg import sub`（sub=可解析子模块） | 退包根 | B9 exit 0 | 假绿（F6） |
| `import infra_core.engine.extract_anchor`（符号级文件同时是 entry） | 模块级 | A11 exit 0 | F2 范围 |
| `from X import *`（同上） | is_star | A14 exit 0 | F2 范围 |
| 无注释括号/反斜杠续行/内部注释/尾注释/单行多符号/`as`/try-except 双布局 | 完整正确 | 红 | 通过 |

真树量化：14 个 import 站点漏捕——tests/ 约 10 件（SYS-TESTS 豁免区，零执法相关性）、`evolution_scanner.py:31,51`、archive 1 件、`layout_audit.py:41`（`from . import`，同模块良性）。生产面活体＝scanner 两处。

**B. 事件面**：EV1/EV4/EV5/EV6（多行 flow＝#831 收口实证在树）/EV7/EV8/EV12/EV15/EV16b/EV17 红；EV2（同行 flow 映射）/EV3（引号键）/EV9（键行尾注释）/EV10（前置装饰块遮蔽）/EV11（同行 flow）exit 0＝盲区（F4）；EV18-20 dispatch 同行映射→exit 2 dangling fail-loud。新 workflow 文件逃逸不成立（unregistered-new-file 红）。

**C. artifact / uses / state 面**：

- artifact：AR0/AR4/AR5-6/AR8-10 红；AR4b（step `name:` 排 uses 后遮蔽 with.name）exit 0＝F7；AR2（引号 uses）/AR3（/merge）exit 0＝F7；AR7（gh run download）exit 0（info）；op 字段不执法（info）。
- local uses：LU0/LU6/LU7/LU8 红；LU1/LU2（引号）exit 0＝F8；LU3（`..` 穿越）exit 0＝F8；LU4（engine/ 豁免全模块生效）＝F8；M-MERGE `.github/workflows/` 前缀过宽（登记面）＝F8 附带。
- state：ST0/ST10/ST12 红；ST1（Path 拼接）/ST2（suppress.json）/ST3（subprocess cat）/ST5（`./` 前缀）/ST6（f-string）/ST7/ST8/ST9/ST11（shell cat/yq/source）/ST13（glob）exit 0＝F5。

## 三、发现项清单（原文编号 F1-F9＋I1-I5）

- **F1｜major｜预置发现①属实且更宽**：`check_module_wall.py:975-991` 括号分支空格拼接吞行内注释→ast 失败→fallback `:1030` 拒宽化锚拦下→整条 import 零捕获。A2 实测 exit 0（对照 A0/A1 红）。修法：括号形态 `"\n"` 拼接＋fallback fail-closed＋判例落 test_api_symbol_contract.py。
- **F2｜major｜过强结论＋漏报**：符号级 api 三文件（adapt_validated/inflight_cap/extract_anchor）全部同时在 entry——`import X`/`import *`/`from pkg import sub` 被 entry 整面放行，符号级白名单对真树 3/3 文件只拦 `from X import name` 单形态。b1 判例 `test_form_import_star_on_symbol_module_red` 前提「手术摘 entry」真树不成立。
- **F3｜major｜过强结论**：混合变更守卫＋rename 判词未接 CI（guards 只跑 `--full-repo`，ci.yml:427；ci.yml:421-425 注释宣称「rename 改界即红」与接线不符）；REGISTRY_FACE_FILES 漏 `module_resolution.py`/`hardening_baseline.py`（实测两件混合变更 exit 0）；声明标记在 changeset 文件内、CI 场景作者无处写。
- **F4｜major｜漏报**：`_WR_BLOCK_RE` 要求键行行尾即止——EV9 键行尾注释/EV2 EV11 同行 flow 映射/EV3 引号键/EV10 首块遮蔽全漏；真树 27 workflow 对平 mismatch=0＝潜在假绿非活体。
- **F5｜major｜执法面窄于宣称**：`_STATE_READ_PATHS` 仅 2 路径（suppress.json 第三状态文件漏）；`./` 前缀被 lookbehind 排除（ST5）；shell 读动词（cat/yq/jq/source/grep）漏（ST7-11）。
- **F6｜major｜漏报**：复合语句（`x=1;`/`if`/`try`/tab）零捕获；`from . import x` 丢弃；`from pkg import sub` 子模块不试探。
- **F7｜minor｜漏报**：artifact step `name:` 遮蔽 with.name（AR4b）；引号 uses 与 /merge 不捕。
- **F8｜minor｜漏报**：本地 uses 引号不捕；`..` 穿越误判 entry 消费；engine/ 豁免全模块生效；M-MERGE 前缀过宽。
- **F9｜minor｜预置发现②属实**：`:929-930`「恒绿，不进执法行选」与 `_local_uses_violations` 实际执法矛盾（LU0 红、B2 留证亦列为判词）。
- Info：I1（probes/events_produced/guard_test/artifacts.op·consumers/path/seam_review/pending_exceptions/external_faces 仅登记或仅测试消费）；I2（FP-1/FP-2 fail-closed 方向误报）；I3（动态 import 形态与自认 uncovered 一致）；I4（路径锚不覆盖 runpy/subprocess 形态，第三步范围）；I5（新文件逃逸不成立）。

## 四、过强结论对照表（施工宣称 → 实测状态）

| 宣称（来源） | 状态 |
|---|---|
| 符号级 import 面墙未登记符号红（b1 VAL-SYM-001） | 已执法（单行/括号无注释/反斜杠）；行内注释/复合语句/包子模块漏（F1/F6） |
| 四 import 形态红绿判例（b1 VAL-SYM-003） | 仅登记＋单元：真树符号级文件被 entry 整面放行（F2） |
| 多行 from-import 判例（b1） | 部分执法：行内注释括号块零捕获（F1） |
| `--impact` 与登记一致（b1 VAL-SYM-005） | 已执法（4 模块实测对平） |
| 多行 flow 盲区收口（b2 §2，#831） | 已执法，收口真实在树（EV6/EV7/EV8 红＋27 件对平） |
| wr/dispatch 事件执法（b2） | 部分执法：键行注释/同行 flow/引号键/首块遮蔽漏（F4） |
| 通配五要素例外（b2 VAL-EVT-002） | 已执法（`:1161-1173`＋加载校验） |
| artifact 命名契约（b2 VAL-ART-001） | 部分执法：名遮蔽/引号/merge/CLI 下载漏（F7）；op/consumers/path 不执法 |
| 状态读执法（b2 VAL-STAT-001） | 部分执法：两路径/Python 动词；shell、`./` 前缀、suppress.json 漏（F5） |
| 本地 uses 执法（b2 VAL-USES-001） | 部分执法：引号/`..`/engine 全模块豁免（F8）；`:929-930` 注释矛盾（F9） |
| 动态形态归类（b2 VAL-STAT-002） | 仅登记＋文档；本报告新发现形态未入 uncovered 清单 |
| probes 键（b2） | 仅登记，不执法 |
| events_produced（b2） | 仅登记（--impact＋契约测试消费） |
| 混合变更守卫（b3 VAL-GUARD-001） | 仅 CLI 能力，未接 CI（F3） |
| rename 改界判词（b3） | 同上（--changes 路径专属） |
| 归属解析单源化（b3 VAL-SRC-001） | 已执法（契约套全绿） |
| SYS-DOCS 收窄/新文件归属（b3） | 已执法（unregistered-new-file 实测） |
| 9 缝复审/seam_review 五要素（b3） | 仅登记＋契约测试（守卫不读该表） |

## 五、收敛建议（原文）

本批可修：F1（2 行补丁已验证）、F9（注释）、F8（normpath/引号/engine 限定）、F7（with 段取名）、F3 词表补齐。需回 orchestrator：F2（符号级×entry 语义）、F3 主体（--changes 接线或降级宣称）、F4（捕获改 YAML 解析）、F5（状态读口径）、F6 大改（整文件 AST 化拆批）。

**r1 收敛判定：6 major 未处置，不收敛，需修复后 r2 复核。**
