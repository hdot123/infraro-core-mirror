# F1 capability-registry · 能力活登记施工证据（2026-11-20）

Feature：capability-registry（M1-seal）。基线 origin/main `2b5de8f`，施工分支自 `89dc573`（doc-lane #785 已合入后的 main，含 +2 件：`scripts/check_doc_lane.py`＋`tests/test_doc_lane.py`）切出。全部命令本机 `.venv`（Python 3.12.13）执行。

## 交付物

1. `docs/specs/module-capabilities.toml`（新文件，新 schema）：schema_version=2；顶层键=meta＋module＋direct_connection＋syszone；16 模块条目（公开入口／可 import API／guard_test 指针）；9 条直连裁决（全部 admit＋file:line 证据锚）；系统区 10 区（SYS-GITHUB-OPS 12 前缀／SYS-SCRIPTS 9／SYS-SRC 3／SYS-CF／SYS-DOCS 归 M-GOV／SYS-TESTS／SYS-EVIDENCE／SYS-SUBSTRATE／SYS-LIBRARY／SYS-ROOT 根级件＋docs 语义通配）。
2. `tests/test_module_capabilities_contract.py`（新文件，business_policy marker）：21 用例（11 正向＋10 负对照）；schema 键集硬编码一次定死；负对照走内存变异＋同一校验函数（生产路径与负路径共用实现）。

## 9 类直连逐条裁决（全部 admit＝追认冻结接缝，锚已对 main 实测）

| id | 方向 | 关键锚（实测行） |
|---|---|---|
| evo-to-cap-bare-import | M-EVO→M-CAP | evolution_scanner.py:51,54＋modules.toml:251＋test_evolution_inflight_cap_seam |
| hook-to-evo-flat-deploy | M-HOOK→M-EVO | MANIFEST.sh:84,85＋extract_anchor.py:27,29＋sync/manifest 两契约 |
| obs-to-evo-rpack-import | M-OBS→M-EVO | ci_health_check.sh:24,29,43＋test_ci_health_check |
| merge-triage-byte-twins | M-MERGE 内 | auto-merge.yml:66＋auto-merge-pipeline.yml:38,453＋workflow_contract 字节锁 |
| pub-src-to-scripts-anchor | M-PUB 内 | publish_findings.py:77,100＋baseline/disclosure_ledger 契约 |
| dar-lead-calls-engine-scripts | M-DAR→M-PREP | droid-review-lead.yml:437,567,839,846＋lead_workflow 锚断言 |
| tests-import-private-submodules | tests→M-RPACK | test_daily_kb_audit_coverage.py:1008＋facade_contract:84-86 |
| board-sync-frontdoor-inline-parse | 系统区内闭环 | board-sync.yml:227,292＋droid-frontdoor.yml:81＋两解析契约 |
| governance-check-equivalence-pair | M-GOV 内 | governance_check.py:48↔governance.py:61＋test_governance.py:199（11 决策表） |

裁决理由与既有锁引用全文见登记文件 `[[direct_connection]]` 九段。

## 机器证据（命令＋退出码＋输出关键行）

1. `pytest tests/test_module_capabilities_contract.py -q` → exit 0，`21 passed in 0.21s`（11 正向＋10 负对照全绿）。
2. `ruff check tests/test_module_capabilities_contract.py` → exit 0，`All checks passed!`；`ruff format` → 已格式化。
3. 全仓归属解析计数（git ls-files × modules.toml 最长前缀 × 系统区规则，脚本口径与契约测试 test_syszone_covers_full_tree 一致）：
   `total=787 module16=160 syszone=627 unresolved=0`
   分区：M-DAR 13／M-EVO 12／M-FIX 1／M-GOV 27／M-HEAL 3／M-HOOK 27／M-MERGE 16／M-CAP 3／M-OBS 4／M-PREP 2／M-PUB 10／M-QG 12／M-REL 5／M-RPACK 13／M-SPEC 3／M-TIERS 9（合计 160，与装配盘点一致）；SYS-EVIDENCE 354／SYS-TESTS 206／SYS-DOCS 26／SYS-GITHUB-OPS 13／SYS-SCRIPTS 9／SYS-CF 7／SYS-ROOT 7／SYS-SRC 3／SYS-SUBSTRATE 1／SYS-LIBRARY 1（合计 627）。
   相对装配基线 785/625 的 +2 件为 doc-lane 案已合入落地件（scripts＋tests 各 1），已分别落 SYS-SCRIPTS／SYS-TESTS。
4. 负对照牙齿实证：schema 一次定死校验曾真实拦下施工中的漂移（系统区键集出现词表外键 `categories` 未在测试键集登记时即红），修正方式=同批改测试键集定义（ZONE_OPTIONAL_KEYS），印证「改 schema 必须同批改契约测试」的约束有效。

## 边界与不动面

- 未动 modules.toml（登记文件不含 paths 复制，契约测试 test_modules_toml_untouched_by_this_registry 锁定）。
- 未动 16 模块管辖文件（VAL-SEAL-003 面）：本 feature 全部新增件落 docs/specs/＋tests/＋evidence/ 系统区/登记区。
- 9 类直连全部 admit（无 rejudge）：与 architecture.md §4「默认追认已冻结接缝」一致；每条附既有契约锁引用，无新增改道施工。

## M-GOV 会签位

登记文件落 docs/ 整树（M-GOV 管辖），本 PR 描述已注明请 M-GOV 面知照（治理文档位会签）。
