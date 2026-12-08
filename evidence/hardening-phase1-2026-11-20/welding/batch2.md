# 焊门批2施工记录（weld-batch-2 · M3-wall）

基线 origin/main = b03d464（2026-11-20 wall-guard #795 合入后）；开工 worktree：主仓 detached worktree @b03d464（共享树挂 doc-lane 案分支，worker 零触碰、开工时点树净）。
开工 UTC：2026-11-20T23:59:25Z。执行者：weld-batch-2 worker。四模块：M-MERGE／M-CAP／M-HEAL／M-FIX，逐模块串行焊验（焊一个验一个，不攒批）。

串行纪律说明：开工时点批1 PR #797 尚 OPEN（其 diff 仅 evidence 新增件，b03d464→#797 分支间四模块管辖面零 delta，焊验结论对两树同有效）；交付分支在 #797 确认 MERGED 后从最新 origin/main 切出，符合「同一时间 main 上只有一个本 mission PR 在飞」纪律。

守卫命令统一：`.venv/bin/python scripts/check_module_wall.py`（绝对解释器路径，cwd=worktree）。全仓扫描口径=三次连跑取最坏（VAL-WALL-003/VAL-CROSS-001/002）。

---

## M1 · M-MERGE（自动合并面）——守卫执法验证

### 全仓扫描（三连跑取最坏）

命令：`scripts/check_module_wall.py --full-repo --json`（worktree @b03d464）；三次运行（UTC 2026-11-20T23:59:25Z—23:59:26Z）：

| run | exit | files | module命中 | syszone命中 | unresolved | violations | seams | clean | 耗时 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 825 | 162 | 663 | 0 | 0 | 9 | true | 0.602s |
| 2 | 0 | 825 | 162 | 663 | 0 | 0 | 9 | true | 0.528s |
| 3 | 0 | 825 | 162 | 663 | 0 | 0 | 9 | true | 0.527s |

最坏耗时 0.602s ≪ 30s（VAL-CROSS-002 达标）。全仓零未命中、零违规；9 条已裁决接缝全仓实扫零误报。

### 探针1a · 未登记新文件红（VAL-WALL-001 @ M-MERGE 面）

- 命令：`git add .github/workflows/evil_probe_mmerge.yml`（新 workflow 文件，不在 M-MERGE 精确清单内）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED unregistered-new-file: .github/workflows/evil_probe_mmerge.yml: file resolves to no module path or system zone
- 移除探针后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针1b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-MERGE→M-DAR）

- 首轮勘误：首轮目标 `import infra_core.engine.inflight_cap` 守卫绿（exit 0）——该路径本身是 M-CAP **登记 entry**（module-capabilities.toml M-CAP entry 含 `src/infra_core/engine/inflight_cap.py`），entry 覆盖语义放行（「消费对方公开门」非犯规，与批1 勘误同语义），该轮作废；改选无任何门覆盖的 M-DAR 包根重做。
- 命令：M-MERGE 管辖 `.github/workflows/auto-merge.yml` 追加 `import infra_core.engine.droid_review`（M-DAR 包根 `src/infra_core/engine/droid_review/__init__.py`，不在登记 api/entry 面，无 M-MERGE→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: .github/workflows/auto-merge.yml: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-MERGE; not on target public API/entry face and no direct_connection whitelist seam M-MERGE->M-DAR
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针1c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-MERGE→M-QG）

- 命令：M-MERGE 管辖 `scripts/merge_board.sh` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖精确路径件、非 M-QG 登记 entry，无接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: scripts/merge_board.sh: consumes substrate/gate0-exemptions.md owned by M-QG from M-MERGE; target path is not a registered entry of M-QG and no whitelist seam M-MERGE->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针1d · 跨归属 rename 改界红（VAL-WALL-004 @ M-MERGE→未登记）

- 命令：`git mv scripts/merge_board.sh scripts/pr_queue_controller_probe_tmp.sh`（目标落 scripts/ 精确名清单之外）→ 变更集流取真实 `git diff --cached --name-status`（`R100	scripts/merge_board.sh	scripts/pr_queue_controller_probe_tmp.sh`，old 在前真方向）→ `--changes <流文件>`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: scripts/pr_queue_controller_probe_tmp.sh: rename moves ownership module:M-MERGE -> unresolved:unresolved (scripts/merge_board.sh -> scripts/pr_queue_controller_probe_tmp.sh)
- 施工记录：首轮以手写流（new 在前）喂 `--changes` 得反向措辞红（守卫按流文本判向，手写流方向失真即红行反写）；作废重录用真实 git 流，红行方向与实际 mv 一致，同时实证守卫对真实 `git diff --name-status` 形态的解析正确。
- `git mv` 复原后复扫：退出码 0（期望 0=绿），末行 `clean`；`merge_board.sh` 与 HEAD blob sha256 逐字节一致。

### M-MERGE 特有分支 · board-sync 消费面零改动（只读验证，不改其文件）

board-sync.yml／frontdoor 解析脚本是本模块已裁决接缝 `board-sync-frontdoor-inline-parse`（M-MERGE→M-MERGE 自闭环）与系统区 SYS-GITHUB-OPS/SYS-SCRIPTS 面；本焊门批对其零改动，三重只读证明：

1. **零 diff 证明**：`git diff --stat HEAD -- .github/workflows/ scripts/ src/infra_core/shell/ actions/auto-merge/ actions/branch-cleanup/` 全程空（0 行输出，探针全部复原后）——worktree 对 b03d464 在 M-MERGE 全脸含 board-sync 消费面零改动。
2. **SHA 对账**（工作树 vs HEAD blob，六件全 match）：
   - .github/workflows/board-sync.yml = ab534d3f56dbeb0c171d80afc1495ce9eb81a6b8a6b274a63a673d0363809990
   - scripts/board_sync_parse.py = bc515d770a8eddf50a014921c79c17238749c1a5eb8d645977a8a6f09db364f6
   - tests/test_board_sync_workflow.py = 3fd90a9c4a4abe319019efb92b737a06cda934caf4646eee993f3e33a9c4c456
   - .github/workflows/droid-frontdoor.yml = ac64d6c1588f1d925ad1db4de39b37977b5eff4d44d7f3acbe195659e46ac4dd
   - scripts/frontdoor_parse.py = 1e861a677ccde34e498f5b92a65ed2144e82f8fd22912a8ff99fd537bca41ede
   - tests/test_frontdoor_parse.py = 64c609c2e0fb7fb80df79d9e8441c5000585c6ef06088ee4519f21c3e8d061b4
3. **接缝活扫描**：`--references board-sync.yml,board_sync_parse.py,droid-frontdoor.yml,frontdoor_parse.py` 四件 live 扫描 exit=0，violations=0——已裁决接缝消费面零误报。

### 契约锁（guard_test 七件全绿）

`pytest tests/test_auto_merge_workflow_contract.py tests/test_auto_merge_gate_contract.py tests/test_branch_cleanup.py tests/test_branch_cleanup_action_copies.py tests/test_merge_board.py tests/test_pr_queue_controller.py tests/test_merge_dependency_dag_contract.py -q`：

| 批次 | 文件 | 结果 |
|---|---|---|
| 单跑 | test_merge_board.py | 43 passed（13.53s） |
| A | test_auto_merge_workflow_contract.py + test_auto_merge_gate_contract.py + test_branch_cleanup.py | 132 passed（386.32s，子进程密集型） |
| B | test_branch_cleanup_action_copies.py + test_pr_queue_controller.py + test_merge_dependency_dag_contract.py | 66 passed（1.56s） |

施工记录：七件并单跑首次在本地 300s 超限被杀（非测试失败，auto-merge workflow 契约为 subprocess 密集型），改三批全绿如上；byte-twins 锁（merge-triage-byte-twins 三载体字节一致）在 test_auto_merge_workflow_contract 内全绿。
合计 241 用例 0 失败。

### M-MERGE 步进结论（焊一个验一个 · 第 1/4 模块）
- 全仓扫描：绿（825 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.602s）
- 探针红绿：未登记新文件 红→绿；白名单外直连 import 红→绿（点名 M-MERGE→M-DAR 两端，附 inflight_cap entry 放行勘误）；消费路径锚 红→绿（点名 M-MERGE→M-QG 两端）；跨归属 rename 红→绿（真实 git 流方向，点名界变更两端）
- board-sync 消费面：零改动三重证明（零 diff＋六件 SHA 对账＋接缝活扫描绿），只读验证未触碰其文件
- 白名单侧：M-MERGE 持两条接缝（merge-triage-byte-twins 自闭环＋board-sync-frontdoor-inline-parse 自闭环），全仓绿＋四件活扫描双覆盖零误报
- 零模块能力改动：探针面 `auto-merge.yml`、`merge_board.sh` 复原后与 HEAD blob 逐字节一致（git status 净）
- 状态：M-MERGE 焊门完成 ✅

---

## M2 · M-CAP（ inflight 帽闸执行器面）——守卫执法验证

### 全仓扫描（三连跑取最坏，UTC 2026-11-21T00:16:21Z—00:16:22Z）

命令同 M1：三连跑全绿 exit=0 × 3，files=825（module=162 syszone=663 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.593s ≪ 30s。

### 探针2a · 未登记新文件红（VAL-WALL-001 @ M-CAP 面）

- 命令：`git add src/infra_core/engine/cap_probe_tmp.py`（engine/ 新文件——M-EVO paths 为精确清单，新名不命中任何归属）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED unregistered-new-file: src/infra_core/engine/cap_probe_tmp.py: file resolves to no module path or system zone
- 移除探针后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针2b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-CAP→M-DAR）

- 命令：M-CAP 管辖 `.github/workflows/droid-task.yml` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，非 api/entry 面，无 M-CAP→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: .github/workflows/droid-task.yml: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-CAP; not on target public API/entry face and no direct_connection whitelist seam M-CAP->M-DAR
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针2c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-CAP→M-QG）

- 命令：M-CAP 管辖 `src/infra_core/engine/inflight_cap.py` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非登记 entry，无接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: src/infra_core/engine/inflight_cap.py: consumes substrate/gate0-exemptions.md owned by M-QG from M-CAP; target path is not a registered entry of M-QG and no whitelist seam M-CAP->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针2d · 跨归属 rename 改界红（VAL-WALL-004 @ M-CAP→M-EVO）

- 命令：`git mv src/infra_core/engine/inflight_cap.py .evolution/cap_probe_tmp.py`（目标落 M-EVO `.evolution/` 目录前缀区）→ 真实 `git diff --cached --name-status` 流（`R100	src/infra_core/engine/inflight_cap.py	.evolution/cap_probe_tmp.py`）→ `--changes <流文件>`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: .evolution/cap_probe_tmp.py: rename moves ownership module:M-CAP -> module:M-EVO (src/infra_core/engine/inflight_cap.py -> .evolution/cap_probe_tmp.py)
- 说明：本探针为「module→module」越界形态（M-CAP→M-EVO，无接缝白名单）；与探针4d 的「module→unresolved」形态互补，两种改界方向均红。
- `git mv` 复原后复扫：退出码 0（期望 0=绿），末行 `clean`；`inflight_cap.py` 与 HEAD blob sha256 逐字节一致。

### 契约锁（guard_test 四件全绿）

| 批次 | 文件 | 结果 |
|---|---|---|
| A | test_inflight_cap_gate.py + test_evolution_inflight_cap_seam.py + test_cap_guide_contract.py | 165 passed（12.01s） |
| B | test_droid_task_executor.py | 89 passed（3.00s） |

接缝冻结锁 test_evolution_inflight_cap_seam（evo-to-cap-bare-import 白名单的双向签名锁）全绿。合计 254 用例 0 失败。

### M-CAP 步进结论（焊一个验一个 · 第 2/4 模块）
- 全仓扫描：绿（825 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.593s）
- 探针红绿：未登记新文件 红→绿；白名单外直连 import 红→绿（点名 M-CAP→M-DAR 两端）；消费路径锚 红→绿（点名 M-CAP→M-QG 两端）；跨归属 rename 红→绿（module→module 形态，点名 M-CAP→M-EVO 两端）
- 白名单侧：evo-to-cap-bare-import 接缝的 M-CAP 端由全仓绿＋接缝冻结测试双覆盖（scanner 裸 import 放行零误报）；inflight_cap.py 本身是 M-CAP 登记 entry（M-MERGE 探针1b 勘误实证 entry 覆盖放行语义）
- 零模块能力改动：`droid-task.yml`、`inflight_cap.py` 复原后与 HEAD blob 逐字节一致（git status 净）
- 状态：M-CAP 焊门完成 ✅

---

## M3 · M-HEAL（看门狗自愈面）——守卫执法验证

### 全仓扫描（三连跑取最坏，UTC 2026-11-21T00:17:36Z—00:17:38Z）

命令同 M1：三连跑全绿 exit=0 × 3，files=825（module=162 syszone=663 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.588s ≪ 30s。

### 探针3a · 未登记新文件红（VAL-WALL-001 @ M-HEAL 面）

- 命令：`git add .github/workflows/heal_probe_tmp.yml`（新 workflow 文件）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED unregistered-new-file: .github/workflows/heal_probe_tmp.yml: file resolves to no module path or system zone
- 移除探针后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针3b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-HEAL→M-DAR）

- 命令：M-HEAL 管辖 `.github/workflows/droid-review-watchdog.yml` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，非 api/entry 面，无 M-HEAL→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: .github/workflows/droid-review-watchdog.yml: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-HEAL; not on target public API/entry face and no direct_connection whitelist seam M-HEAL->M-DAR
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针3c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-HEAL→M-QG）

- 命令：M-HEAL 管辖 `scripts/droid_absence_sentinel.sh` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非登记 entry，无接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: scripts/droid_absence_sentinel.sh: consumes substrate/gate0-exemptions.md owned by M-QG from M-HEAL; target path is not a registered entry of M-QG and no whitelist seam M-HEAL->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针3d · 跨归属 rename 改界红（VAL-WALL-004 @ M-HEAL→未登记）

- 命令：`git mv scripts/droid_absence_sentinel.sh .github/workflows/heal_probe_tmp.sh`（目标落未登记 workflow 精确名）→ 真实 git 流（`R100	scripts/droid_absence_sentinel.sh	.github/workflows/heal_probe_tmp.sh`）→ `--changes <流文件>`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: .github/workflows/heal_probe_tmp.sh: rename moves ownership module:M-HEAL -> unresolved:unresolved (scripts/droid_absence_sentinel.sh -> .github/workflows/heal_probe_tmp.sh)
- `git mv` 复原后复扫：退出码 0（期望 0=绿），末行 `clean`；`droid_absence_sentinel.sh` 与 HEAD blob sha256 逐字节一致。

### 契约锁（guard_test 五件全绿）

`pytest tests/test_droid_review_watchdog_contract.py tests/test_droid_review_watchdog_handlers_workflow.py tests/test_droid_absence_sentinel.py tests/test_droid_absence_tick_contract.py tests/test_heal_probe_tls_hardening.py -q`：99 passed（11.76s），0 失败。heal_probe_tls_hardening 五副本字节一致锁全绿。

### M-HEAL 步进结论（焊一个验一个 · 第 3/4 模块）
- 全仓扫描：绿（825 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.588s）
- 探针红绿：未登记新文件 红→绿；白名单外直连 import 红→绿（点名 M-HEAL→M-DAR 两端）；消费路径锚 红→绿（点名 M-HEAL→M-QG 两端）；跨归属 rename 红→绿（module→unresolved 形态，点名界变更两端）
- 白名单侧：M-HEAL 不在任何接缝端点（9 条无一涉及 M-HEAL），其面内消费全走登记面，全仓绿覆盖零误报
- 零模块能力改动：`droid-review-watchdog.yml`、`droid_absence_sentinel.sh` 复原后与 HEAD blob 逐字节一致（git status 净）
- 状态：M-HEAL 焊门完成 ✅

---

## M4 · M-FIX（autofix 演练标本面）——守卫执法验证

### 全仓扫描（三连跑取最坏，UTC 2026-11-21T00:18:31Z—00:18:33Z）

命令同 M1：三连跑全绿 exit=0 × 3，files=825（module=162 syszone=663 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.540s ≪ 30s。

### 探针4a · 未登记新文件红（VAL-WALL-001 @ M-FIX 同包面）

- 命令：`git add src/infra_core/engine/fix_probe_tmp.py`（autofix_demo.py 同包 engine/ 下新增件）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED unregistered-new-file: src/infra_core/engine/fix_probe_tmp.py: file resolves to no module path or system zone
- 说明：同包新增≠自动归属——engine/ 为精确文件清单语义（M-EVO paths 不含目录通配），新名不命中。与批1 探针3a（M-QG 目录带内新增绿，对照口径）互补，两形态边界均已实证。
- 移除探针后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针4b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-FIX→M-DAR）

- 命令：M-FIX 唯一管辖件 `src/infra_core/autofix_demo.py` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，非 api/entry 面，无 M-FIX→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: src/infra_core/autofix_demo.py: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-FIX; not on target public API/entry face and no direct_connection whitelist seam M-FIX->M-DAR
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针4c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-FIX→M-QG）

- 命令：`src/infra_core/autofix_demo.py` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非登记 entry，无接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: src/infra_core/autofix_demo.py: consumes substrate/gate0-exemptions.md owned by M-QG from M-FIX; target path is not a registered entry of M-QG and no whitelist seam M-FIX->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针4d · 跨归属 rename 改界红（VAL-WALL-004 @ M-FIX→未登记）

- 命令：`git mv src/infra_core/autofix_demo.py src/infra_core/engine/fix_probe_tmp.py`（目标落 engine/ 精确清单外）→ 真实 git 流（`R100	src/infra_core/autofix_demo.py	src/infra_core/engine/fix_probe_tmp.py`）→ `--changes <流文件>`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: src/infra_core/engine/fix_probe_tmp.py: rename moves ownership module:M-FIX -> unresolved:unresolved (src/infra_core/autofix_demo.py -> src/infra_core/engine/fix_probe_tmp.py)
- `git mv` 复原后复扫：退出码 0（期望 0=绿），末行 `clean`；`autofix_demo.py` 与 HEAD blob sha256 逐字节一致。

### 契约锁（guard_test 三件全绿）

`pytest tests/test_autofix_demo.py tests/test_droid_autofix_retired.py tests/test_droid_autofix_notify_filter.py -q`：16 passed（0.30s），0 失败。退役不回潮锁（test_droid_autofix_retired 五针守卫）全绿。

### M-FIX 步进结论（焊一个验一个 · 第 4/4 模块）
- 全仓扫描：绿（825 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.540s）
- 探针红绿：未登记新文件 红→绿（同包新名不自动归属）；白名单外直连 import 红→绿（点名 M-FIX→M-DAR 两端）；消费路径锚 红→绿（点名 M-FIX→M-QG 两端）；跨归属 rename 红→绿（module→unresolved 形态，点名界变更两端）
- 白名单侧：M-FIX 不在任何接缝端点，面内零直连需求（对账态模块），全仓绿覆盖零误报
- 零模块能力改动：`autofix_demo.py` 复原后与 HEAD blob 逐字节一致（git status 净）
- 状态：M-FIX 焊门完成 ✅

---

## 批2 总结论

| 模块 | 全仓扫描（最坏耗时） | 探针红→绿 | 白名单侧 | board-sync 零改动 | 契约锁 | 零能力改动 |
|---|---|---|---|---|---|---|
| M-MERGE | 绿（825/0未命中/0违规/0.602s） | 1a红→绿 1b红→绿 1c红→绿 1d红→绿 | 2条自闭环接缝（byte-twins＋board-sync-inline）零误报 | ✅ 三重证明 | 241 passed | ✅ |
| M-CAP | 绿（825/0未命中/0违规/0.593s） | 2a红→绿 2b红→绿 2c红→绿 2d红→绿 | evo-to-cap 接缝受端零误报 | — | 254 passed | ✅ |
| M-HEAL | 绿（825/0未命中/0违规/0.588s） | 3a红→绿 3b红→绿 3c红→绿 3d红→绿 | 无接缝端点；全仓绿覆盖 | — | 99 passed | ✅ |
| M-FIX | 绿（825/0未命中/0违规/0.540s） | 4a红→绿 4b红→绿 4c红→绿 4d红→绿 | 无接缝端点；全仓绿覆盖 | — | 16 passed | ✅ |

- 16 模块进度：7/16（批1 三模块＋批2 四模块全绿；批3 M-EVO/M-RPACK/M-REL/M-OBS/M-HOOK 待续）
- 每模块独立验证段＋时间序列（开工 23:59:25Z → M-MERGE 23:59-00:15 → M-CAP 00:16-00:17 → M-HEAL 00:17-00:18 → M-FIX 00:18-00:19 → 终扫 00:20:17Z），零攒批
- 探针红例均输出守卫 `RED` 行点名两端归属与缺门/缺接缝理由；绿例均为复原后全仓复扫 `clean`＋涉改文件 HEAD blob sha256 逐字节一致
- 改名探针两形态覆盖：module→unresolved（1d/3d/4d）＋module→module（2d，M-CAP→M-EVO 无接缝）；entry 覆盖放行勘误两次复证（1b inflight_cap entry、批1 qa.yml 同语义）
- 收尾终扫：exit=0，`mode=full-repo files=825 resolved(module=162 syszone=663 unresolved=0) violations=0 clean`；git status 全程净（探针全部复原，唯一新增=本证据文件）
- VAL-WALL-001/002/003/004 在批2 四模块面全部实执法验证；VAL-CROSS-001（零未命中）/VAL-CROSS-002（最坏 0.602s < 30s）达标
- 停手条件核查：未触发——零模块能力/契约内容改动，board-sync 消费面零改动（只读验证），文件面零相撞（探针全部 worktree 内复原），登记规则零变更

---

## 交付基线复验（2026-11-21 交付轮 · 基线重定后全量复证）

### 基线漂移事实与归因

焊验原基线 b03d464 与交付基线 e2b22ad（批1 PR #797 合入后 origin/main）之间夹带 #796（doc-lane F4，commit 5841f8c）合入。F4 触及 M-MERGE 门面四件（auto-merge-pipeline.yml／board-sync.yml／selfheal-bootstrap.yml 及其契约测试两件）＋scripts/board_sync_parse.py＋docs/specs/key-registry.toml＋AGENTS.md／README／architecture 文档面；#797 自身 diff 仅 evidence/welding/batch1.md（`git show e2b22ad --name-only` 实证）。M-CAP／M-HEAL／M-FIX 三模块管辖文件在 b03d464..e2b22ad 零改动。

**守卫三件（check_module_wall.py／module-capabilities.toml／test_module_wall.py）两基线间零改动**（`git diff --name-only b03d464 e2b22ad` 于三件为空）→ 原四模块探针红绿执法结论对新基线同构有效；M-MERGE 门面变更部分按下表在新基线全量复验，全仓扫描、board-sync 消费面、三型探针、四模块契约锁均重跑。

### 复验记录（e2b22ad 树，detached worktree 零真树触碰，UTC 2026-11-21T01:39Z—02:11Z）

**全仓扫描（--json）**：exit=0，files=829（module=162／syszone=667／unresolved=0）violations=0 seams=9 clean=true——较原基线 +4 件（批1 evidence＋F4 新增件），unresolved 保持 0（VAL-CROSS-001 复达标）。计时三连跑 exit=0×3，最坏 real=0.50s ≪ 30s（VAL-CROSS-002 复达标）。

**board-sync 消费面零改动（只读复验，不改其文件）**：
1. 零 diff：`git diff --stat HEAD -- .github/workflows/ scripts/ src/infra_core/shell/ actions/auto-merge/ actions/branch-cleanup/` 空输出；
2. SHA 对账十件工作树 vs HEAD blob 全 MATCH：board-sync.yml／board_sync_parse.py／test_board_sync_workflow.py／droid-frontdoor.yml／frontdoor_parse.py／test_frontdoor_parse.py／auto-merge-pipeline.yml／selfheal-bootstrap.yml／auto_merge_triage.sh／test_auto_merge_workflow_contract.py（F4 变更件含内，交付树对 e2b22ad 逐字节一致）；
3. 接缝活扫描：`--references` 四件（board-sync.yml／board_sync_parse.py／droid-frontdoor.yml／frontdoor_parse.py，仓库根相对全路径）exit=0 violations=0。

**探针复验（三型红→绿，退出码 1 红／复扫 0 绿）**：
- 未登记新文件红：scripts/wall_delivery_probe_tmp.sh → `RED unregistered-new-file`；移除后绿；
- 白名单外直连红：M-FIX 面 autofix_demo.py 追加 M-DAR 包根 import → `RED non-whitelisted-direct-import` 点名 M-FIX→M-DAR 两端；复原后绿（blob sha256 57130f22… 与 HEAD 一致）；
- 跨归属 rename 红：M-MERGE 面 merge_board.sh → scripts/ 新名，真实 git 流 `R100`（old 在前）→ `RED boundary-crossing-rename` 方向措辞一致；复原后绿（blob c33fdace… 与 HEAD 一致）。

### 契约锁复验（e2b22ad 树）

| 模块 | 契约件 | 用例 | 结果 |
|---|---|---|---|
| M-MERGE | A：test_auto_merge_workflow_contract＋test_auto_merge_gate_contract＋test_branch_cleanup | 146 | passed（1078.94s） |
| M-MERGE | B：test_branch_cleanup_action_copies＋test_pr_queue_controller＋test_merge_dependency_dag_contract | 66 | passed（1.60s） |
| M-MERGE | C：test_merge_board | 43 | passed（20.19s） |
| M-CAP | A：test_inflight_cap_gate＋test_evolution_inflight_cap_seam＋test_cap_guide_contract | 165 | passed（27.85s） |
| M-CAP | B：test_droid_task_executor | 89 | passed（4.17s） |
| M-HEAL | 五件契约 | 99 | passed（19.26s） |
| M-FIX | 三件契约 | 16 | passed（0.28s） |

合计 624 用例 0 失败。M-MERGE A 批耗时较原基线（386.32s）升至 2.8 倍——F4 扩充了 auto-merge workflow 契约断言面（子进程密集型），属 #796 既有变更的实测结果，非本批回归。

### 交付结论

批2 焊验结论（四模块全绿；VAL-WALL-001/002/003/004 执法验证；VAL-CROSS-001/002 达标；board-sync 消费面零改动三重证明）在交付基线 e2b22ad 上全部成立。交付 PR diff 仅本文件新增（evidence/welding/batch2.md 交付版）——按 doc-lane 白名单口径为 evidence PR，依 F4 语义为 lane PR 人工合入 only，不进入任何自动合并腿。

**16 模块进度**：7/16（批1 三模块＋批2 四模块全绿）。
