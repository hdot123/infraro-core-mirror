# B1 红绿探针矩阵记录（tests/test_api_symbol_contract.py 常驻判例映射）

生成口径：VAL-SYM-001..005 / VAL-CROSS-003 全判例矩阵；红＝守卫 exit 1＋
non-whitelisted-direct-import 判词含符号名与双端模块归属；绿＝exit 0 clean。
工具：守卫 CLI（tmp 探针树 fixture ＋ 真树注入/移除双口径）。

> **F4 对抗复核更正（2026-11-23）**：①符号级执法形态边界——符号级 api 仅对
> `from X import name` 实名符号子句执法；整面形态（`import X`/`import *`/
> `from pkg import sub`）走 entry/模块级整面判定（architecture §3 既定语义；
> `from pkg import sub` 按合成名子模块目标做 entry/api 模块级整面放行查询，
> 见 adversarial/08 §1），本表「手术摘 entry 后」类表述＝判例构造前提，非
> 真树执法宣称。②复合语句形态收口面＝整文件可解析的 .py 路径＋退行分段
> （`;` 分段／块前缀，adversarial/08 §2）；`python3 -c` 引号体未收口（uncovered
> 登记）。③行内注释括号块经 adversarial r1 批收口（判例
> tests/test_api_adv_r1_contract.py）；`import *` 对真树符号级文件绿＝entry
> 复合登记语义，判例 test_form_import_star_on_symbol_module_red 的摘-entry
> 前提照旧成立（探针树构造面）。

## VAL-SYM-001 符号级未登记 import 拦截
| 判例 | 面 | 期望 |
|---|---|---|
| test_symbol_probe_unregistered_import_red_then_removal_green | 探针树 | 红（未登记符号 _probe_wall_symbol，判词含 M-HOOK/M-GOV 双端归属）→移除→绿 |
| test_symbol_probe_registered_import_green | 探针树 | 绿（登记符号 extract_linkback_anchor） |
| test_e2e_probe_inject_and_revert_cycle | 真树 | VAL-CROSS-003 闭环：注入→红（双端归属＋符号名）→移除→绿 |

## VAL-SYM-002 登记/合法全绿
| 判例 | 面 | 期望 |
|---|---|---|
| test_real_tree_all_registered_imports_pass | 真树 | full-repo violations=0 unresolved=0 |
| test_registry_api_dual_shape_loaded | 登记正本 | str/list 双形态加载（API_KIND_MODULE/SYMBOLS） |
| test_registry_module_level_api_green_for_any_symbol_from_import | 登记正本 | 模块级条目任意符号绿（v2 语义零削弱） |

## VAL-SYM-003 四 import 边界形态红绿判例（常驻）
| 形态 | 判例 | 选点 | 红/绿 |
|---|---|---|---|
| from X import a | test_form_from_import_single_unregistered_red | extract_anchor 未登记符号 | 红 |
| from X import a as c | test_form_from_import_alias_unregistered_red | extract_anchor 未登记符号 as 别名 | 红（判词报源符号名） |
| import X as y | test_form_import_as_alias_module_level_semantics | inflight_cap（entry 载体） | 绿（模块级整面） |
| from X import * | test_form_import_star_on_symbol_module_red / test_form_import_star_on_module_level_module_green | extract_anchor（手术摘 entry 后）/ evolution_utils | 红（整面须模块级条目）/ 绿 |
| from X import a, b（多符号） | test_form_from_import_multi_registered_green / test_form_from_import_multi_one_unregistered_red | inflight_cap 登记符号 / extract_anchor 混入未登记 | 绿 / 红 |
| from X import (多行) | test_form_multiline_paren_import_unregistered_red | extract_anchor 括号多行 | 红＋绿 双口径 |
| 符号捕获单元 | test_py_import_names_*（8 例） | — | 单元级锁定五形态＋try/except 双布局 |

## VAL-SYM-004 schema v3 负例族（与登记契约测试同批）
tests/test_module_capabilities_contract.py 新增 9 例：
test_negative_stale_schema_version_rejected / test_negative_owner_table_missing_rejected /
test_negative_owner_paths_bad_shape_rejected / test_negative_owner_dangling_path_rejected /
test_negative_api_item_bad_shape_rejected / test_negative_api_symbols_face_bad_shape_rejected /
test_negative_dangling_symbol_face_path_rejected / test_negative_dangling_symbol_name_rejected /
test_negative_module_level_api_path_form_rejected
守卫侧同批：test_registry_negative_dangling_symbol_rejected / dangling_symbol_name /
bad_shape / dangling_seam / dangling_seam_owner_path / bad_schema_version（_validate_capabilities 共用实现）。

## VAL-SYM-005 --impact 与登记一致（≥3 模块抽查）
| 模块 | 输出消费方 | 证据 |
|---|---|---|
| M-CAP | M-EVO ← src/infra_core/engine/inflight_cap.py（module-level api） | 04-impact-M-CAP.json |
| M-EVO | M-CAP、M-HOOK ← src/infra_core/engine/evolution_utils.py（module-level api） | 04-impact-M-EVO.json |
| M-HOOK | M-CAP ← src/infra_core/engine/extract_anchor.py（symbols-level api） | 04-impact-M-HOOK.json |
独立第二口径对平（登记 TOML 直接推导 provider 归属）：05-impact-crosscheck.md verdict=ALL-MATCH。
未知目标 exit 2 fail-loud；路径目标解析到模块 id（05 记录含 CLI transcript）。
【r5 补注（fix-ut-m2-r4-generator-closure 批）】本件 VAL-SYM-005 已验证面＝consumers 清单四面推导（不含 event capability 的 path 字段）；path 字段曾受守卫 `_impact_event_carrier` 启发式缺陷影响（M-HOOK 04 号件帧含 `path=.github/workflows/droid-task.yml` 生产侧锚——r4 user-testing 判定失真），r5 修后语义（消费方在册 workflow 触发段字面含登记名＝真实监听文件；dormant 空串）以 closeout/ut-r4mech/02 号件全 16 模块实跑帧为准，判例常驻 tests/test_api_scrutiny_fix_contract.py::test_impact_event_carrier_is_real_consumer_side_listener。

## 登记升格激活清单（4 条休眠符号级消费点→可执法）
1. evolution_scanner→inflight_cap：pr_looks_evolution_related / resolve_max_inflight_prs（scanner.py:51-58，M-EVO→M-CAP，flat-deploy 裸名接缝语境）
2. scripts/droid_review/adapt_validated→M-DAR adapt_validated.main（wrapper.py:16，M-PUB→M-DAR）
3. inflight_cap→extract_anchor.fetch_comments（inflight_cap.py:635/641，M-CAP→M-HOOK）
4. droid-task.yml 四处 from infra_core.engine.inflight_cap import 符号（:358/:400/:779/:812，SYS-ZONE yml 扫描面→M-CAP 符号门）
