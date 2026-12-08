# 05 — adv r1 修正批 fix 记录（fix/adv-r1-wall-gaps）

修正范围＝evidence/step4-api-wall/adversarial/03 号件「fix PR」各行；登记更正项同批落 TOML/留证；裁定项回 orchestrator 不阻塞 r2。

## 代码面（scripts/check_module_wall.py）

| # | 修正 | 位置 | 判例（tests/test_api_adv_r1_contract.py） |
|---|---|---|---|
| F1a | `py_import_names` 括号续行块改 `"\n"` 拼接——开括号行/首符号行行内注释不再吞符号行，整块 ast 全解析零宽化；反斜杠续行维持空格拼 | py_import_names elif 分支 | inline_comment_paren_captured／first_symbol_inline_comment_captured／ghost_red_then_removal_green／registered_symbol_green |
| F1b/F6 | 整文件 AST 优先路径（复合语句/嵌套/tab 全捕）＋`from . import x` 相对整包产出＋`from pkg import sub` 子模块试探前缀包腿＋候选保序去重 | py_import_names 头部／import_candidate_paths／_import_violations | compound_statements_captured／compound_statement_ghost_red／from_pkg_prefix_private_module_red／prefix_leg_no_widening |
| F7 | `wr_artifact_ops` 改 with: 块锚定取名（step 显示名不遮蔽；同/深缩进 with 双形态锚定）＋uses 值容忍引号与 /merge | wr_artifact_ops | step_name_does_not_shadow_with_name／quoted_and_merge_uses_captured |
| F8 | 本地 uses 引号捕获＋`..` 归一化（posixpath.normpath）＋engine/ 豁免限定 M-DAR＋local_uses 前缀匹配路径边界 | wr_local_uses／_local_uses_violations | quoted_forms_captured／traversal_normalized_red／engine_exemption_dar_only |
| F3 词表 | REGISTRY_FACE_FILES 补 scripts/module_resolution.py＋scripts/hardening_baseline.py | 词表常量 | registry_face_files_include_guard_scripts |
| F9 | :929-930「恒绿，不进执法行选」更正为四腿执法现语义 | 注释块 | stale_local_uses_constant_green_comment_retired |

## 登记/留证面（零执法变更）

- module-capabilities.toml：[probe_classification].uncovered 补 5 条（F4 wr 四形态／F5 状态读 shell＋前缀／F6 import 多名续行／I2 wr 误报形态）＋表头注对抗复核纪律＋文件头声明标记行（wall-registry-change）。
- b1/b2 留证更正：符号级×entry 语义成文＋登记键分层（F2/I1 处置）。
- b3 05 号件：--changes CLI 能力口径更正（F3）。
- ci.yml guards 段注释：--changes 判词未接线 CI 成文。

## 验证

- 真树活体探针红→绿双口径：04-living-probe-red-green.txt（预置发现①形态注入未登记符号 exit 1 判词含符号名＋M-EVO→M-HOOK 双端归属；移除 exit 0 clean）。
- mission 套 325 passed（310 基线＋15 新判例）；守卫 --full-repo exit 0 violations=0（files=989 module=216 syszone=773 unresolved=0）；mypy --strict scripts/check_module_wall.py 绿；ruff check/format 双绿。
