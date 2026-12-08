# 计数锁全清单与同步纪律（2026-11-25 · M2 红链事故根治件 C）

> 事故出处：#846-#849 红链（54 号件 `evidence/step5-api-unification/m2/54-red-incident-report.md`）——
> 缝计数锁字面值 9 漏随登记推进 10/11，本地门禁集九契约文件不含锁载体
> `tests/test_module_wall.py`，本地绿、runner 红才暴露。本档为防再犯第三落点：
> 锁点全清单＋同步纪律，后续批次开工必读。
> 用户纪律（mission AGENTS.md「流水线事故纪律」节已固化，本档同口径）：
> ①禁止红合并／红态堆叠／红链收编；②凡本批变更移动任何计数（加缝/加登记/
> 加模块/加对），提交前必须 rg 全仓搜全部计数锁点同批更新，并跑锁载体测试。

## 锁点全清单（2026-11-25 rg 全仓扫出，登记计数类）

| 锁点 | 锁的计数 | 对平源 | 所在门禁集 |
|---|---|---|---|
| `tests/test_module_wall.py` `test_json_report_shape`（:211 域） | `len(data["seams"])` 缝数 | **已动态化**：`_registry_seam_count()` 实读 `module-capabilities.toml` `direct_connection` | mission services.yaml `test-count-locks`（原差集盲区，根治件 B 已补） |
| `tests/test_module_wall.py` `test_full_repo_counts_match_registration_tables`（:163 域） | `len(modules["module"]) == 16` 模块数 | `modules.toml` 字面锁（16 稳定，登记契约测试 `test_modules_toml_contract.py` 同源互锁） | 同上（已补） |
| `tests/test_api_b3_contract.py`（:262 域 `len(seam_ids) == 11`＋verdicts 计数；`test_sysdocs_count_reconciliation` 模块件数对账表达式） | 缝复审条数＋全仓模块件数 | `module-capabilities.toml` `seam_review.entries`＋模块 paths 增件（下游锁点族见同步纪律 §0） | mission services.yaml `test`（原生在集内——#846-849 期间从未红，差集根因对照实证） |
| `tests/test_module_capabilities_contract.py`（:407 `len(data["module"]) == 16`） | 模块登记数 | `module-capabilities.toml` [module] 表 | mission services.yaml `test` |
| `tests/test_modules_toml_contract.py`（:163 `len(MODULE_IDS) == 16`） | 模块归属数 | `modules.toml` [module] 表 | mission services.yaml `test` |
| `tests/test_api_symbol_contract.py`（:917 `assert len(caps["direct_connection"]) == 11`） | 缝登记数（**字面锁**） | `module-capabilities.toml` `direct_connection` 条目数；同文件 `EXPECTED_DIRECT_IDS` 逐 id 清单（:98） | mission services.yaml `test`＋`test-count-locks`（M3 registry-hygiene 批 2026-11-25 纳入：原四文件差集漏本文件，字面缝锁载体应常驻计数锁集） |

**字面缝锁 ≠ 动态锁的分工（UT-R1 修复批补记，DF-4）**：`test_module_wall.py`
的缝数断言已动态化（`_registry_seam_count()` 实读对平），但动态化只防
「登记与锁值漂移」——**登记自身缩水（11→10 删缝）时动态锁照样绿**。缝删除
的探测面＝其余字面锁：本行 symbol 契约 :917 字面 `== 11`＋`EXPECTED_DIRECT_IDS`
逐 id 清单＋b3 :262 `== 11`＋capabilities `EXPECTED_DIRECT_IDS` 集合对平。
**故 :917 保持字面是有意设计**（防删除 backstop），不得「顺手动态化」——动态化
它等于拆掉缝删除探测的最后一根牙。增删缝时：先 rg 搜本清单全部锁点，字面锁
同批推进（如 11→12），EXPECTED_DIRECT_IDS 两处清单同批增删 id。

排除口径（如实，不虚列）：`evidence/step3-modularization/baseline-fingerprints/`
hardening seal（`--ref HEAD` 活锚，paths/指纹快照——改 modules.toml paths 必重算，
见同步纪律 §0）、`tests/test_review_summary_contract.py:244/359`
（==11 注入候选数）、`tests/test_dar_second_phase_characterization.py:680`
（==11 错误分类数）、`tests/test_droid_review_repair_findings.py:142`、
`tests/test_publish_findings_disclosure_ledger.py:156`（BASELINE_MAX_ENTRIES）、
`tests/test_heal_probe_tls_hardening.py:492`、`tests/test_key_registry_contract.py:185`
（==11 密钥台账条目）等同为字面计数断言，但锁的是**测试夹具/自身台账**计数，
不随登记真源（两 TOML）推进，非本清单执法面；若后续这些夹具计数变为登记
派生，须按同纪律收编入清单。

## 同步纪律（凡移动登记计数的批次，提交前必做）

0. **paths 增件下游锁点族**（新增登记件→模块 paths 时必扫，run 45503995096
   红批实证的两漏点＋一 seal）：
   - `test_api_b3_contract.py::test_sysdocs_count_reconciliation`
     （`expected_module = 189 + len(B3_SYS_DOCS_ASSIGNMENTS) + 2 - 2 (+…)`，
     加件 → 表达式 ＋1＋批注）；
   - `evidence/step3-modularization/baseline-fingerprints/` hardening seal
     （`scripts/hardening_baseline.py --ref HEAD --output-dir … --summary-path …`
     重算，`test_mapping_paths_frozen_against_modules_toml`＋`--verify` 对平）；
   - `test_module_wall.py` 缝/模块计数（缝数动态化后免同步，模块数仍字面）。

1. **rg 全仓搜锁点**：`rg -n "== (9|10|11|16|22)\b" tests/`（或按本批计数
   值域）＋ `rg -ln "seam_ids|len\(data\[\"module\"\]\)|len\(MODULE_IDS\)|len\(data\[\"seams\"\]\)" tests/`，
   逐命中判断是否登记派生锁。
2. **同批更新**：登记 TOML（加缝/加模块/加对）与全部锁点同一提交推进，
   禁止拆批让任一锁点落后。
3. **跑锁载体测试**：`services.yaml` 的 `test-count-locks`
   （test_module_wall.py＋b3/capabilities/modules 三契约＋symbol 契约
   ——M3 registry-hygiene 批 2026-11-25 补齐，五文件集 207 例）本地全绿
   才提交；该集与门禁 `test` 并列必跑，不是可选。
4. **动态化优先**：新锁一律写成从登记实读对平（参照
   `_registry_seam_count()`），不新增字面锁；存量字面锁在触及时顺手动态化
   （维持「最小 diff」与「只增不改」纪律的例外口径：动态化不改变断言语义，
   只消灭字面漂移面）。
5. **新文件落仓先注册**：任何 git 新增文件必须在同批落进两 TOML 归属
   （模块 paths 或系统区）——守卫面＝git tracked 面，未登记新文件即红；
   本清单自身落库时即以身试法一次（run 45502107104 guards 红批，54 号件
   防再犯 §五「批内自证」如实记档）。
6. **本地绿≠可合并**：门禁集与 runner 全量面存在结构性差集（shallow clone
   对象可达性、全量分组、覆盖率门、git add 时点），任何「本地全绿」都不
   构成合并依据，合并依据唯一＝合并时点 runner checks 全绿
   （用户 2026-11-25 纪律）。

——档终。落库依据：54 号件防再犯 §五-C；后续批次开工先读本档。

## 数字口径更正（2026-11-25 M3 registry-hygiene 批，scrutiny scope 裁定落实）

- 集合历史：「159」＝原四文件集（module_wall＋b3/capabilities/modules 三契约）
  实跑数；「187」曾是四文件集＋`tests/test_hardening_baseline_contract.py`
  （28 例，属 `baseline-contract` 命令）的混计数——两名一数曾致口头口径漂移，
  scrutiny r1 勘误第 5 条已对平。现集扩为五文件（纳 symbol 契约 48 例），
  实跑数 **207**；`baseline-contract`（28 例）仍单列，不并入。
- 扩集依据：symbol 契约 :917 持全仓唯一残留字面缝锁（防删除 backstop），
  其载体应常驻计数锁集（scrutiny DF-4 同源裁定）。

