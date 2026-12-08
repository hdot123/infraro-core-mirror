# F4 对抗复核 r2 输入案卷（模型 B：ds4-auditor · 异构第二模型）

- 复核时点：2026-11-23；审计基线＝本分支 `fix/adv-r1-wall-gaps` HEAD `25aab74`（r1 修正批已落地）。
- 复核立场：独立于施工与 r1——不信任 r1 报告/处置自述，一切以探针实测＋登记文件现态为准；r1 结论仅作线索。

## r1→r2 状态（待你独立验证，不得照抄）

r1（sonnet-auditor）发现 F1-F9＋I1-I5；处置＝fix 批 `25aab74`（符号捕获三族收口/artifact with 锚定/本地 uses 缩界/词表补齐/注释更正＋登记更正）＋登记更正项＋5 项回 orchestrator＋1 项驳回（suppress.json）。报告存档：evidence/step4-api-wall/adversarial/02-r1-report-sonnet.md；处置：03-r1-dispositions.md；fix 记录：05-r1-fix-record.md。

## r2 任务（VAL-ADV-001 收敛判定轮）

### 任务一：r1 修正实证复验（逐项独立实测，r1 数据不作数）

1. 符号捕获（F1a/F1b/F6）：单元＋探针树——开括号行内注释/首符号行内注释/复合语句（`x=1; from`、`if c:`、`try:`）/tab/`from . import x`/`from pkg import sub`（子模块命中他模块私有文件）逐形态注入未登记符号验证必红；登记符号/合法 entry/seam 面验证零误伤。
2. 活体形态：`from X import (  # noqa` 形态在 tmp 探针树注入未登记符号 → 守卫必须红（exit 1 判词 non-whitelisted-direct-import 含符号名与双端归属）；移除 → 绿。
3. artifact（F7）：step `name:` 排 uses 后不遮蔽 with.name；引号 uses 与 /merge 形态捕获；已登记 pattern 真树零误伤（qa.yml/upload-artifact 三处、droid-review-lead.yml 三处、droid-review.yml 两处、publish-pypi、ci.yml、aggregate action）。
4. 本地 uses（F8）：引号包裹捕获、`..` 穿越归一化必红、engine/ 豁免仅 M-DAR（他模块 ./engine/… 必红）、M-DAR lead workflow 真树零误伤。
5. 词表（F3）：`M scripts/module_resolution.py + M src/infra_core/autofix_demo.py` 混合变更 --changes 无声明必红；带声明过且留痕。
6. 回归底线：真树 `--full-repo` exit 0 violations=0（预期 files=989 module=216 syszone=773 unresolved=0）；mission 套 11 件 325 passed（命令见 services.yaml commands.test_mission＋tests/test_api_adv_r1_contract.py）。

### 任务二：r1 处置新问题狩猎（修正是否引入新缺陷）

- 新代码路径攻防：`py_import_names` AST 优先路径（整文件 parse 成败边界——.py 混合 sh/yaml 行时退行扫描是否保持收口面？）、括号块 `\n` 拼接（反斜杠＋注释混合续行、括号不闭合 EOF 截断等角形态）、`wr_artifact_ops` with 锚定（缩进变体：with 与 uses 同缩进/更深缩进/无 with 块、连续两个 artifact step）、`_local_uses_violations` 归一化（`..` 折叠后命中自模块 entry 的合法形态是否被误红？normpath 对 `./a/../b` 语义）。
- 误报面复扫：真树全量 pytest 契约件＋9 缝 28 文件 references＋27 workflow 事件面——修正后是否有新误拦。
- 登记更正核对：module-capabilities.toml uncovered 新增 5 条与实际执法边界一致（抽查实测）；b1/b2/b3 留证更正与 ci.yml 注释与实际行为一致。

### 任务三：三维复扫（修正后状态的新鲜对抗，非 r1 复读）

误报/漏报/过强结论三维度各自至少 3 项新探针（不重复 r1 形态清单；优先攻 r1 未覆盖面：如 wr_state_reads 窗口、probe_classification 表、--impact 四面推导、rename 判词 --changes 面）。

## 实测工具（全部只读＋/tmp 探针，零写真树）

- 守卫 CLI：`python3 scripts/check_module_wall.py --full-repo/--references/--changes/--impact`。
- 单元：`sys.path.insert(0,'scripts'); from check_module_wall import py_import_names, wr_artifact_ops, wr_local_uses, _local_uses_violations`。
- 探针树：git ls-files 复制＋git init＋git add -A（参考 tests/test_module_wall.py probe_tree fixture；持锁窗口 tests/tree_probe_lock.py——真树注入窗口若使用须先取锁）。pytest 探针树判例会建 tmp 树，直接跑 pytest 亦可。

## 产出（最终回复＝r2 报告全文，中文）

# F4 对抗复核 r2 报告（ds4-auditor）
- 基线与工具实测摘要（命令＋exit code）
- 任务一逐项复验表（r1 发现号→实测→verdict）
- 任务二新问题清单（每项 severity＋证据＋修法建议）
- 任务三三维复扫记录
- **收敛判定**：按 mission 契约——无新发现或全部处置即收敛；若发现新 major 缺陷，列明并给出「不收敛」结论与建议处置
