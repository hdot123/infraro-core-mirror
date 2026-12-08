# B2 事件/制品/状态/uses 契约面 — 探针矩阵与登记变更记录（VAL-EVT/ART/STAT/USES-001..002, VAL-STAT-002）

基线：B1 修复版 `13720c5`（type-bundle mypy 修复已推 PR #826）。本批分支 `step4-b2-event-artifact-state-wall`。

> **F4 对抗复核更正（2026-11-23，evidence/step4-api-wall/adversarial/）**：
> ①符号级白名单执法形态边界——符号级 api 条目仅对 `from X import name` 实名符号子句执法；整面消费形态（`import X`/`import X as y`/`from X import *`/`from pkg import sub`）按模块级整面判定，经 entry 门面（三个符号级文件均在 entry 登记）放行＝architecture §3 既定语义（「entry/seam 腿维持模块级语义」），本文 §VAL-SYM 相关「手术摘 entry」类表述仅指判例构造前提，非真树执法宣称。符号级×entry 收紧语义待 orchestrator 裁定。
> ②登记键分层——执法消费键＝events_consumed（producers/dispatch）/artifacts（name·op）/state_reads/local_uses；对照登记键＝events_produced/artifacts（consumers·path）/probes/guard_test/seam_review/pending_exceptions/external_faces（供 --impact、契约测试与人工复核消费，不进判词）。
> ③静态不可判定新增形态已并入 module-capabilities.toml [probe_classification].uncovered（wr 键行注释/同行 flow/引号键/装饰块遮蔽、状态读 shell 与前缀形态、import 多名续行、wr branches/types 误捕形态）。

## 1. 契约先行（红先于拦）

- `tests/test_api_collab_contract.py` 新建（59 件）；契约先行 RED 跑：**50 failed / 9 passed**（01-contract-first-red.txt）。
- 实现后同套 59/59 绿（06-mission-suite-green.txt 记 253 passed 全套）。

## 2. 守卫升级（判词只增不改）

新四判词（既有四判词语义/exit code 0/1/2/fail-closed 零变更，判例锁定）：

| 判词 | 捕获原语 | 化解链 |
|---|---|---|
| `unregistered-event-consumption` | `wr_name`（workflow_run 块级 YAML 捕获，同行 inline 与 dash 块两形态；**多行 flow 形态当时零捕获＝执法盲区**，scrutiny r1 报告后 fix-scrutiny-r1-wall-gaps 批收口——见 evidence/step4-api-wall/b3-fix/00-index.md §b2 表述更正）＋`wr_dispatch`（repository_dispatch types，同盲区同批收口） | 消费方模块 events_consumed（producers/dispatch）；通配 `['*']` 须显式五要素例外登记，未登记通配即红（例外不可静默成立） |
| `unregistered-artifact-pattern` | `wr_artifact_ops`（upload/download-artifact use 行＋邻接 name:/pattern:） | 生产/消费方模块 artifacts glob 表（fnmatch） |
| `unregistered-state-read` | `wr_state_reads`（登记状态树路径字面＋读动词邻接窗口 2 行） | 消费方模块 state_reads（跨模块读登记；判词含 provider 归属） |
| `unregistered-local-uses` | `wr_local_uses`（`uses: ./...`；远端 owner/repo@ref 零捕获＝明确豁免语义） | 目标归属他模块→对方 entry 门面；自模块门面复用→绿；消费方 local_uses 显式登记→绿；`engine/` pin 载体→豁免（seam 同源语义） |

fail-loud 登记核验（加载面＋_validate_capabilities 双通道）：事件名单悬空（不在 workflow name/dispatch 词表）、制品载体悬空、状态读登记自模块管辖树（只许跨模块读）、local_uses 悬空（engine/ 外）、通配五要素缺项、probe_classification 键集/词表/未覆盖清单空。

## 3. 探针红绿矩阵（双口径：tmp 探针树＋pytest 常驻判例）

| 探针 | 红 transcript | 绿 transcript | 判词 |
|---|---|---|---|
| VAL-EVT-001 wr 未登记 producer | 03-probe-evt001-red.txt（exit 1，ci.yml 注入 `['Ghost Producer']`） | 03-probe-evt001-green.txt（移除 exit 0） | unregistered-event-consumption |
| VAL-EVT-003 dispatch 未登记→登记 | 03-probe-evt003-red.txt（droid-task.yml 注入 `wall-probe-event`） | 03-probe-evt003-green.txt（登记 dispatch 行后 exit 0） | 同上 |
| VAL-EVT-002 通配例外 | pytest 常驻：未登记通配红（test_event_wildcard…scoped＋guard 判词分支） | 五要素锁（test_wildcard_exception_five_elements_locked）＋真树绿 | 同上 |
| VAL-ART-001 artifact 未登记 | 03-probe-art001-red.txt（qa.yml 注入 upload 名） | 03-probe-art001-green…（移除 exit 0，pytest 判例） | unregistered-artifact-pattern |
| VAL-STAT-001 状态读未登记 | 03-probe-stat001-red.txt（check_boundary.py 读 config.yml，判词含 M-GOV/M-EVO 双归属） | 03-probe-stat001-green.txt | unregistered-state-read |
| VAL-USES-001 本地 uses 未登记 | 03-probe-uses001-red.txt（ci.yml 注入未登记目录） | 03-probe-uses001-green.txt | unregistered-local-uses |

真树合法通过：`--full-repo` exit 0 violations=0（02-fullrepo-green.txt，files=929 refs_scanned=440 resolved(module=189 syszone=740 unresolved=0)，~0.65s）。

## 4. 登记变更清单（docs/specs/module-capabilities.toml，schema 3→4）

- 头注：schema v4 协作五键语义成文；`schema_version = 4`。
- **events_consumed**（消费名单，7 模块）：M-MERGE（7 名单并集＋board-sync `['*']` 五要素通配例外：scope=27 workflow 全量／reason=A1'-a 断环后唯一唤醒面／risk=新增 workflow 隐式 producer／owner_module=M-MERGE／review_condition=D8 重开或 workflow 增删）、M-QG（CI/QA）、M-HEAL（CI/Droid Auto Review）、M-PUB（CI/DAR/Quality Gate）、M-DAR（CI）、M-CAP（dispatch=droid-task）、M-GOV/M-EVO/M-RPACK/M-REL/M-OBS/M-FIX/M-PREP/M-SPEC（零消费面，不设键）。
- **events_produced**（生产侧对照）：M-HOOK=[droid-task]（契约测试锁双端一致）。
- **artifacts**（6 条）：M-DAR 上传 2（lead/validator 带 run_attempt 段，consumers=[M-PUB]）＋lead 内聚下载 1；M-PUB 下载 2（droid-review.yml＋aggregate action，pattern `droid-review-debug-${{ github.run_id }}-lead*`）；M-TIERS 3（coverage-xml/qa-coverage-results/qa-full-regression-results）；M-REL 1（publish-pypi-dist-diagnostics）。
- **state_reads**（2 条跨模块读）：M-CAP 读 `.evolution/config.yml`（M-EVO 树；load_evolution_config fail-closed 语义）；M-RPACK 读 `.evolution/mirrors.toml`（M-EVO 树；load_mirrors fail-open→全量查重回退）。
- **local_uses**：M-DAR=[engine/]（lead workflow engine pin 载体，平台预置豁免）；M-MERGE=[auto-merge-pipeline.yml, .github/workflows/]；M-PUB=[droid-review-lead.yml]（复用工作流消费显性化）。其余本地 uses 走 entry 门面判定（setup-venv/report-workdir-size/ensure-jq/setup-byom-go-github＝M-TIERS entry；branch-cleanup＝M-MERGE entry）。
- **probes**（4 条）：M-TIERS 2（T1-11 lead 字面＋T1-11 钉锚）、M-OBS 2（ci_health_check 结构健康＋repo_health 版本四源）。
- **[probe_classification]**（VAL-STAT-002）：entries 5 条——evo-scanner-pkgutil-lazy-init（dynamic-import→evo-to-cap 缝）、obs-gateway-module-import-smoke（dynamic-import→ci_health api 面＋probes）、tiers-doc-baseline-literals（text-read→probes）、obs-version-alignment-read（text-read→probes）、merge-inline-parse-fetch（dynamic-import→board-sync-frontdoor 缝）；uncovered 4 条显式未覆盖清单（运行时拼接 import 名／exec-eval 内嵌 import／sys.path.insert 消费方向／动态构造状态读）——不虚称覆盖。

## 5. --impact（B1 面回归确认）

- `--impact M-CAP` consumers=[M-EVO]（api 面登记推导，04 文件＋B1 套）；M-MERGE/M-EVO 快照同批落盘。--impact 本批未扩展（协作面消费推导属 F5 收档可选增强，非本批断言）。

## 6. 契约测试适配说明（零断言削弱）

- test_module_capabilities_contract.py：TOP_LEVEL_KEYS＋probe_classification；MODULE_KEYS 3→9 键（required 三键 entry/api/guard_test 保留独立断言）；SCHEMA_VERSION 4；新增 `_assert_collab_faces` 结构锁（五键形状＋通配五要素＋归类表键集/词表/未覆盖清单非空）。键集从「恰等」放宽为「≤MODULE_KEYS＋required 三键」：可选协作键缺省＝空集＝执法，恰等断言会把 13 个零消费面模块逼出空键登记噪音；required 三键缺失仍红，负例族（bad key/extra key）语义零削弱。
- test_api_symbol_contract.py：_SymRules 构造补协作五键空集（类型面适配）；schema 锁 3→4（v4 主锁在 collab 套，本件保留邻近锁）。
- 判词/exit code/守卫行为锁断言零改动。
