# deptry 面核查（fix-scrutiny-r1-wall-gaps 批）：scripts/ 首方裸名 import 零新增

- 本批守卫改造（check_module_wall.py）零新增 import：全部改动在既有函数体内
  （_yaml_str_list_items/_join_flow_block_lines/py_import_names/
  _fallback_import_names/_consumers_of_module），无新模块依赖。
- scripts/ 首方裸名 import 面维持 #830 登记态：check_module_wall.py:60-61＋
  hardening_baseline.py:44 三处 `from module_resolution import …`，由
  pyproject `[tool.deptry] known_first_party = ["module_resolution"]` scoped
  单条目承载（契约测试 test_deptry_known_first_party_scoped_registration 锁）。
- 本机 deptry 0.25.1（CI 同版）实测：`deptry scripts/` → Success! No
  dependency issues found（exit 0，2026-11-23）。
