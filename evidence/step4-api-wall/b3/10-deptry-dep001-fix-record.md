# deptry DEP001 修复记录 — module_resolution 首方登记（scoped 单条目）

诊断锚：CI run 45061715024 / job 137331419444 / step "Run deptry"（advisory-bundle fail → ci-ok / quality-gate 连带红）。
B3 新增 `scripts/module_resolution.py`（共享归属解析器）被 `scripts/check_module_wall.py:60,61` 与
`scripts/hardening_baseline.py:44` 以 sys.path 补丁式裸名 import；deptry 0.25.1 判
DEP001 ×3（本地复跑与 CI 输出逐行一致）。

## 修复面（仅 pyproject.toml [tool.deptry] 配置面）

```toml
known_first_party = ["module_resolution"]
```

- scoped 单条目：仅覆盖该 sibling 首方模块；DEP001 规则本体未跳过（`per_rule_ignores.DEP001`
  不含 module_resolution，契约测试 `test_deptry_known_first_party_scoped_registration` 锁定）。
- 零全局放宽：无 known_first_party 通配、无 ignore 追加、无 exclude 变化。
- pip-audit / bandit / 遥测覆盖率审计（advisory-bundle 其余三腿）零触碰。

## 红绿证据

| 件 | 内容 |
|---|---|
| 11-deptry-dep001-red-green.txt | 红相（修复撤出：deptry exit 1 DEP001×3＋契约测试红）＋绿相（deptry exit 0 零报＋契约测试绿）同文件双口径 |
| tests/test_api_b3_contract.py::test_deptry_known_first_party_scoped_registration | 契约测试锁定 scoped 登记面（防漂移/防通配/防走例外面） |

## 契约面备注

- mypy --strict scripts/ 已绿（B3 验证在案，evidence/step4-api-wall/b3/09-mission-suite-green.txt
  所在批次含 type-bundle 绿帧）；本修仅动 deptry 配置面，不触及 scripts/ 源码。
- pyproject.toml 不在混合变更守卫 REGISTRY_FACE_FILES 词表内（守卫分面词表只含两 TOML＋
  守卫本体＋check_fix_has_test＋ci.yml），本批 PR 变更集已带 `wall-registry-change: true`
  声明，追加 commit 不改变守卫判词。
