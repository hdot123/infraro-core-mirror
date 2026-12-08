# 焊门批1施工记录（weld-batch-1 · M3-wall）

基线 origin/main = b03d464（2026-11-20 wall-guard #795 合入）；开工 worktree：主仓 detached worktree @b03d464（共享树有 doc-lane 案并发未提交件，零触碰）。
开工 UTC：2026-11-20T23:34:58Z。执行者：weld-batch-1 worker。

---

## M1 · M-GOV（治理面）——守卫执法验证

### 全仓扫描（三连跑取最坏，VAL-WALL-003/VAL-CROSS-001/002 口径）

命令：`.venv/bin/python scripts/check_module_wall.py --full-repo --json`（worktree @b03d464）；三次运行：

| run | exit | files | module命中 | syszone命中 | unresolved | violations | seams | clean | 耗时 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 825 | 162 | 663 | 0 | 0 | 9 | true | 0.57s |
| 2 | 0 | 825 | 162 | 663 | 0 | 0 | 9 | true | 0.51s |
| 3 | 0 | 825 | 162 | 663 | 0 | 0 | 9 | true | 0.51s |

最坏耗时 0.57s ≪ 30s（VAL-CROSS-002 达标）。全仓零未命中、零违规（VAL-CROSS-001 / VAL-WALL-003 达标）；基线 785 件＋wall-guard/keys 三 PR 新增件后实扫 825 件全部解析归属。

### 探针1a · 未登记新文件红（VAL-WALL-001 @ M-GOV 面）

- 命令：`git add scripts/evil_probe_mgov.py` → `check_module_wall.py --full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED unregistered-new-file: scripts/evil_probe_mgov.py: file resolves to no module path or system zone
- 移除探针后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针1b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-GOV 面）

- 命令：M-GOV 管辖 `scripts/check_boundary.py` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，不在登记 api/entry 面，无 M-GOV→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: scripts/check_boundary.py: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-GOV; not on target public API/entry face and no direct_connection whitelist seam M-GOV->M-DAR
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### 探针1c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-GOV→M-TIERS）

- 命令：M-GOV 管辖 `src/infra_core/guard.py` 追加执行行 `python3 .github/actionlint.yaml`（M-TIERS 管辖件、非登记 entry，无接缝）→ `--full-repo`（守卫全文扫描，不要求追加块语法可执行）
- 首轮勘误：首轮目标误选 `qa.yml`（M-TIERS **登记 entry**）→ 守卫绿。entry 覆盖语义实证（消费对方公开门放行），非犯规证据，该轮作废；改选非 entry 面 `actionlint.yaml` 重做。
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: src/infra_core/guard.py: consumes .github/actionlint.yaml owned by M-TIERS from M-GOV; target path is not a registered entry of M-TIERS and no whitelist seam M-GOV->M-TIERS: python3 .github/actionlint.yaml
- 复原后复扫：退出码 0（期望 0=绿），输出末行 `clean`

### M-GOV 步进结论（焊一个验一个 · 第 1/3 模块）
- 全仓扫描：绿（825 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.57s）
- 探针红绿：未登记新文件 红→绿；白名单外直连 import 红→绿（点名 M-GOV→M-DAR 两端）；消费路径锚 红→绿（点名 M-GOV→M-TIERS 两端）
- 白名单侧：9 条已裁决接缝全仓实扫零误报；M-GOV 唯一接缝为 governance-check 等价锁自接缝（M-GOV→M-GOV 闭环），由全仓绿腿覆盖
- 零模块能力改动：`src/infra_core/governance.py`、`src/infra_core/guard.py`、`scripts/check_boundary.py` 探针后逐字节复原（git status 净，仅 evidence 新增）
- 状态：M-GOV 焊门完成 ✅


---

## M2 · M-TIERS（执行面）——守卫执法验证

### 全仓扫描（三连跑取最坏）

命令同 M1（`--full-repo --json`）：三连跑全绿，exit=0 × 3，files=825（module=162 syszone=663 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.56s ≪ 30s。

### 探针2a · 未登记新文件红（VAL-WALL-001 @ M-TIERS 面）

- 命令：`git add runner-tools_probe_tmp.toml`（M-TIERS 目录带、非登记精确名）→ `--full-repo`
- 退出码: 1 (期望 1=红)
- 输出关键行：
  > RED unregistered-new-file: runner-tools_probe_tmp.toml: file resolves to no module path or system zone
- 移除探针后复扫: 退出码 0 (期望 0=绿), 末行 `clean`

### 探针2b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-TIERS→M-DAR）

- 首轮勘误：首轮目标 `import infra_core.packs` 守卫绿（exit 0）——M-RPACK 登记 entry `src/infra_core/packs/` 目录前缀覆盖包根 `__init__.py`，entry 覆盖语义放行，非犯规证据，该轮作废；改选无任何门覆盖的面重做。
- 命令：M-TIERS 管辖 `.github/workflows/ci.yml` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，不在登记 api/entry 面，无 M-TIERS→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: .github/workflows/ci.yml: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-TIERS; not on target public API/entry face and no direct_connection whitelist seam M-TIERS->M-DAR
- 复原后复扫：退出码 0（期望 0=绿），末行 `clean`

### 探针2c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-TIERS→M-QG）

- 命令：M-TIERS 管辖 `scripts/livetruth_probes.py` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非登记 entry，无接缝）→ `--full-repo`
- 退出码: 1 (期望 1=红)
- 输出关键行：
  > RED path-anchor-violation: scripts/livetruth_probes.py: consumes substrate/gate0-exemptions.md owned by M-QG from M-TIERS; target path is not a registered entry of M-QG and no whitelist seam M-TIERS->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫: 退出码 0 (期望 0=绿), 末行 `clean`

### M-TIERS 步进结论（焊一个验一个 · 第 2/3 模块）
- 全仓扫描：绿（825 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.56s）
- 探针红绿：未登记新文件 红→绿；白名单外直连 import 红→绿（点名 M-TIERS→M-DAR 两端，附 packs entry 放行勘误）；消费路径锚 红→绿（点名 M-TIERS→M-QG 两端）
- 白名单侧：M-TIERS 不在任何接缝端点（9 条已裁决接缝无一涉及 M-TIERS），其面内消费全走登记 entry（实证于 M-GOV 探针1c 勘误：qa.yml entry 覆盖放行绿）
- 零模块能力改动：`ci.yml`、`scripts/livetruth_probes.py` 探针后逐字节复原（git status 净）
- 状态：M-TIERS 焊门完成 ✅

---

## M3 · M-QG（质量门禁面）——守卫执法验证

### 全仓扫描（三连跑取最坏）

命令同 M1（`--full-repo --json`）：三连跑全绿，exit=0 × 3，files=825（module=162 syszone=663 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.57s ≪ 30s。

### 探针3a · 未登记新文件红（VAL-WALL-001 @ M-QG 面）

- 命令：`git add substrate/gates/evil_probe_mqg.py`（M-QG 目录带内新增——归属解析必成功，属对照口径：证明守卫不误伤门带内文件，真正的未登记红在探针1a/2a 已验）→ `--full-repo`
- 退出码: 0 (期望 0=绿, 门带内新增不违归属规则)
- 输出末行: `clean`
- 移除后复扫: 退出码 0, 末行 `clean`

### 探针3b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-QG→M-DAR）

- 命令：M-QG 管辖 `scripts/quality_gate_judge.py` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，不在登记 api/entry 面，无 M-QG→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: scripts/quality_gate_judge.py: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-QG; not on target public API/entry face and no direct_connection whitelist seam M-QG->M-DAR
- 复原后复扫：退出码 0（期望 0=绿），末行 `clean`

### 探针3c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-QG→M-TIERS）

- 首轮勘误：首轮目标 `python3 scripts/livetruth_probes.py` 守卫绿（exit 0）——该路径是 M-TIERS **登记 entry**，entry 覆盖语义放行（与 M-GOV 探针1c 勘误同一守卫语义，两模块独立复证）；改选非 entry 面 `.github/dependabot.yml` 重做。
- 命令：M-QG 管辖 `scripts/quality_gate_judge.py` 追加执行行 `python3 .github/dependabot.yml`（M-TIERS 管辖件、非登记 entry，无接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: scripts/quality_gate_judge.py: consumes .github/dependabot.yml owned by M-TIERS from M-QG; target path is not a registered entry of M-TIERS and no whitelist seam M-QG->M-TIERS: python3 .github/dependabot.yml
- 复原后复扫：退出码 0（期望 0=绿），末行 `clean`

### 探针3d · 跨归属 rename 改界红（VAL-WALL-004 @ M-QG→未登记）

- 命令：`git mv substrate/gates/gate4_timing_bootstrap.py scripts/gate4_timing_bootstrap.py` → `--changes _probe_rename.txt`（name-status 流 `R100` 行；目标落 scripts/ 精确名清单之外）
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: scripts/gate4_timing_bootstrap.py: rename moves ownership module:M-QG -> unresolved:unresolved (substrate/gates/gate4_timing_bootstrap.py -> scripts/gate4_timing_bootstrap.py)
- 说明：红例同时命中两条执法——改界（module:M-QG → unresolved）与目标未登记；wall-guard 契约测试已另验「同归属 rename 绿 / rename 到登记路径绿」正例（test_probe_same_zone_rename_green / test_probe_rename_to_unregistered_path_red），本批不重复。
- `git mv` 复原后复扫：退出码 0（期望 0=绿），末行 `clean`

### M-QG 步进结论（焊一个验一个 · 第 3/3 模块）
- 全仓扫描：绿（825 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.57s）
- 探针红绿：门带内新增对照 绿→绿；白名单外直连 import 红→绿（点名 M-QG→M-DAR 两端）；消费路径锚 红→绿（点名 M-QG→M-TIERS 两端，附 entry 放行勘误）；跨归属 rename 红→绿（点名界变更两端）
- 白名单侧：M-QG 不在任何接缝端点；其面内消费零直连需求（quality-gate 走 workflow 依赖编排，非 import/执行锚直连）
- 零模块能力改动：`scripts/quality_gate_judge.py`、`substrate/gates/gate4_timing_bootstrap.py` 探针后逐字节复原（git status 净）
- 状态：M-QG 焊门完成 ✅

---

## 批1 总结论

| 模块 | 全仓扫描 | 探针红→绿 | 白名单侧 | 零能力改动 |
|---|---|---|---|---|
| M-GOV | 绿（825/0未命中/0违规/0.57s） | 1a红→绿 1b红→绿 1c红→绿 | 1条自接缝（等价锁）全仓绿覆盖 | ✅ |
| M-TIERS | 绿（825/0未命中/0违规/0.56s） | 2a红→绿 2b红→绿 2c红→绿 | 无接缝端点；entry 放行双证 | ✅ |
| M-QG | 绿（825/0未命中/0违规/0.57s） | 3a绿对照 3b红→绿 3c红→绿 3d红→绿 | 无接缝端点；entry 放行复证 | ✅ |

- 16 模块进度：3/16（批1 三模块全绿；批2 M-MERGE/M-CAP/M-HEAL/M-FIX 待续）
- 探针红例均输出守卫 `RED` 行点名两端归属与缺门/缺接缝理由；绿例均为复原后全仓复扫 `clean`
- entry 覆盖语义三证（消费对方登记门放行）：探针1c 勘误（qa.yml）、探针2b 勘误（packs/）、探针3c 勘误（livetruth_probes.py）——守卫牙齿方向：拦绕门消费，放公开门消费
- VAL-WALL-001/002/003/004 在批1 三模块面全部实执法验证；VAL-CROSS-001（零未命中）/VAL-CROSS-002（最坏 0.57s < 30s）达标
- 停手条件核查：未触发——零模块能力/契约内容改动，文件面零相撞（探针全部 tmp/worktree 内复原），登记规则零变更
