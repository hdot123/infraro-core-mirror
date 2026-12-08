# 权威来源说明（第五步 M1 · m1-six-column-crosswalk 交付物#2）

本说明与六列对照表（`evidence/step4-api-wall/closeout/11-crosswalk-table.md`，生成器
`gen-crosswalk-table.py` 渲染）配套：逐能力标注契约真源/实现真源/授权模型/版本锚。
锚点机械可核面（2026-11-24 scrutiny r1 B2/B3 收口后口径）：六列生成段逐格（含
「验证」列＝verification 键投影）verify 字节 diff＋selftest 六族负对照（经真 verify
入口逐 fixture 核验）；「版本锚」等为配套说明散文面，非 verify 执法对象。

## 1. 契约真源（唯一）

- **`docs/specs/module-capabilities.toml`（schema v5）**：16 模块逐能力登记正本。
  键集：entry/api（双形态）/events_consumed/events_produced/artifacts/state_reads/
  local_uses/probes＋v5 三键 callers/authorization/verification＋顶层
  direct_connection/seam_review/pending_exceptions/external_faces/syszone。
- **`docs/specs/modules.toml`**：16 模块权威 paths 归属映射（最长前缀），契约表只引用
  模块 id 不复制 paths（防双源漂移，契约测试锁）。
- 升级通道：改契约表必须携带 `# wall-registry-change: true` 声明行（mixed-registry-change
  守卫执法：未声明的登记面＋功能面混合变更 exit 1）＋契约测试同批改＋PR→CI→auto-merge。
- 对照表非第二真源：表由生成器从上述两 TOML＋守卫 `--impact` 实跑推导，verify 模式
  对「生成器输出 vs 在树文本」逐字节 diff，任何一格篡改或真源漂移未重渲染即红
  （MISMATCH 诊断打印首个相异单元格，六列长行不再截断到看不见篡改格）。

## 2. 实现真源（file:line，AST 机械推导）

- 六列表「权威实现」列与「权威实现锚表」节的锚＝**登记 api 符号 × AST 解析实际定义
  位置**：生成器按 pythonpath=src 布局把点分模块名映射到源文件
  （`src/<点分路径>.py` 或 `__init__.py`），用 ast 提取顶层 def/class/赋值定义行；
  顶层 from-import（re-export 面）与守卫 `_defined_symbols` 同构，锚到 re-export 行。
- 零手抄：锚随登记面与实现面漂移自动变化（改登记符号清单或移动定义行 → 重渲染 →
  表锚变 → 旧文本 verify 红）。抽查核对：`05-impl-anchor-spotcheck.md`（8/8 一致，
  测试侧独立 AST 复算）；契约锁 `tests/test_module_capabilities_contract.py::
  test_crosswalk_impl_anchor_matches_ast_definitions`。
- 合法适配轨道（复制实现≠第二实现真源）：字节孪生对登记于 `.evolution/mirrors.toml`
  （publish_findings 双载体＋branch_cleanup 三件）＋等价锁测试；thin-caller 模板为
  消费仓 pin 载体（版本锚见下节）。
- 零 api 登记的模块（执法面/工作流面为主）显式渲染「—（零 api 登记）（锚定 0）」，
  缺席≠遗漏。

## 3. 授权模型（单一判定链，内外分层同源）

- **治理判定真源**：`src/infra_core/governance.py:61 check_governance`（owner 放行/
  非 owner 拒绝＋`DEFAULT_PROTECTED_PATTERNS:19` 受保护路径面）；action 侧
  `actions/governance-check/governance_check.py` 为等价锁复制对（11 决策表测试锁，
  seam `governance-check-equivalence-pair`）。
- **消费审计面**：`engine-consumer-audit.yml:36` 周审计（消费仓引擎引用形态清单）；
  专项门（ENGINE_CONSUMERS 变量门、frontdoor team 名册 fail-closed）逐模块登记于
  authorization.audit_face。
- **token 收权面**：workflow 级 permissions 最小基线（ci.yml:46 contents: read）＋
  job 级按需下放，逐模块登记于 authorization.token_scope（file:line 锚）。
- 升级权分离：服务使用权（调用登记面）≠升级修改权（改契约/守卫/授权）——后者只能走
  wall-registry-change 声明＋受控合并链；普通调用者不能改能力边界（M4 负探针面）。

## 4. 版本锚

- **登记面**：无独立版本字段——git 单一真源＋契约测试锁（schema_version 仅表键集
  世代，现值 5）。
- **对外轨道**：镜像仓 release tag（现值 v0.34.0，`.release-please-manifest.json`
  与 pyproject 同步）；消费仓 reusable workflow/composite action pin 漂移台账：
  - `docs/onboarding/templates/evolution-scan.thin-caller.yml:25`／
    `evolution-heartbeat.thin-caller.yml:23`：pin `7fe49b0`（main-tip 非 release tag，
    M3 修正项）
  - `docs/onboarding/consumer-onboarding.md:138`：git+ `v0.18.4` 示例（旧 pin，M3 修正项）
  - `branch-cleanup.thin-caller.yml:134`：pin `c1839f2`（retired 名单批，已前移）
  消费仓只读抽样数据已由 m1-consumer-repo-sampling 批补录（2026-11-24，PR：
  step5-m1-consumer-sampling 分支）：memory＋infraro 两仓 14 条引擎引用经
  `gh workflow view --yaml` 只读核验后入 `callers.external`（逐条采样日期标注），
  全部 `hdot123/infraro-core-mirror@<release-tag>` 形态（v0.28.0–v0.31.0），
  零 SHA/分支 pin；不一致项台账
  `evidence/step5-api-unification/m1-consumer-sampling/30-divergence-ledger.md`
  （5 项，M4 收档裁定）。六列表外部调用者格随 TOML 重渲染，verify 字节一致。

## 5. 本批验证面（详细 transcript 见本目录）

| 件 | 内容 | 结果 |
|---|---|---|
| `01-verify-tamper-impl-anchor-red.txt` | 生成段内 M-GOV 实现锚格 ：61→:62 篡改 → verify | exit 1（负向） |
| `02-verify-green.txt` | 六列版 verify | exit 0 逐字节一致 |
| `03-verify-tamper-authz-cell-red.txt` | M-FIX 授权格篡改（「非受保护路径」→「无需受保护路径」）→ verify | exit 1（负向） |
| `09-verify-tamper-toml-truthsource-red.txt` | 真源侧篡改（module-capabilities.toml M-SPEC authorization 格改一字）→ verify exit 1；恢复后 exit 0 | exit 1（负向，VAL-M1-003 真源口径补录） |
| `04-selftest-5fixtures.txt` | selftest 五族坏 fixture（含新增 impl-anchor-drift＋caller-authz-cell-tamper）——历史帧（CAUGHT 判据后经 scrutiny r1 B3 重构为真 verify 路径，见 `11-selftest-6fixtures-realsplit.txt`） | 5/5 CAUGHT，exit 0 |
| `05-impl-anchor-spotcheck.md` | 实现锚抽查（测试侧独立 AST 复算 ×8） | 8/8 一致 |
| `06-contract-suite.txt` | 契约集聚焦批 | 全绿（新增 3 例） |
| `00-fingerprint-regression-memo.md` | 上游 CI 指纹回归根因与修复方案（不属本批施工面） | 备忘 |
| `11-selftest-6fixtures-realsplit.txt`（消费抽样分支） | B3 后 selftest 六族（新增验证格篡改）＋clean 对照＋stub 攻击负检（cmd_verify 桩恒 0 → selftest exit 1） | 6/6 CAUGHT＋clean PASS；stub 下 exit 1 |

契约锁（同批落地，VAL-M1-004/006 承载）：`test_v6_anchor_table_present_and_shape_locked`
（锚表行形态＋锚定计数↔登记条数对平）＋`test_crosswalk_impl_anchor_table_present`
（锚表节＋六列表节在场）＋`test_crosswalk_impl_anchor_matches_ast_definitions`
（M-GOV/M-CAP 抽查 AST 复算一致）。

## 6. 交接复跑记录（2026-11-24 第二会话独立复验，分支 step5-m1-six-column@3a08dd5）

| 面 | 命令 | 结果 |
|---|---|---|
| verify | `gen-crosswalk-table.py verify` | exit 0 逐字节一致 |
| selftest | `gen-crosswalk-table.py selftest` | 5/5 CAUGHT，exit 0 |
| 真源篡改负向 | 改 module-capabilities.toml 一字 → verify | exit 1（`09` 号件） |
| 契约集 | services.yaml commands.test | 285 passed（106s） |
| 守卫 | `check_module_wall.py --full-repo` | files=1065 violations=0 |
| lint | `ruff check .`＋`ruff format --check`（生成器＋契约测试） | 全 clean |
| 实现锚独立复算 | grep def 行×6（check_governance:61／inflight_cap 四函数 :145/:195/:387/:1060／adapt_validated:74）＋extract_anchor re-export 行 :29/:32 | 8/8 与锚表一致 |

上游链：#843 指纹修复（5cceee7）已于 2026-11-24 scrutiny r1 B1 批 rebase 携入本分支
与消费抽样分支（`git merge-base --is-ancestor` 双绿）；#844 堆叠 base=step5-m1-schema-v5，
合并顺序 #843→#844→#845。
