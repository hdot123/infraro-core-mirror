# 焊门批4施工记录（weld-batch-4 · M3-wall）＋VAL-WALL-005 四批 16/16 汇总

基线 origin/main = e2b22ad（2026-11-21 批1 #797 合入后）；开工 worktree：主仓 detached worktree @e2b22ad（共享树 doc-lane 案零触碰）。
开工 UTC：2026-11-21T03:21:14Z（基线核验）／首模块步进 03:28:42Z。执行者：weld-batch-4 worker。四模块：M-DAR／M-PUB／M-PREP／M-SPEC，逐模块串行焊验（焊一个验一个，不攒批）。

串行纪律说明：开工时点批2 PR #799 尚 OPEN（lane PR 人工合入 only）；批3 分支 feat/hardening-weld-batch-3 @e80596c 已提交未开 PR（等待 #799 合入后下一拍）。本批焊验与交付全在 e2b22ad 树独立完成：#799 diff 仅 evidence/welding/batch2.md 单件、批3 diff 仅 evidence/welding/batch3.md 单件，本批四模块管辖面（12 件 paths 面＋8 件探针触碰面）在 e2b22ad..两分支区间零改动——焊验结论对三树同构有效。交付分支自 e2b22ad 切出，PR 开出动作按批2/批3 配方推迟到串行链（#799 → 批3 PR）清空后的下一拍执行，commit 对象落主仓共享 store。

守卫命令统一：`.venv/bin/python scripts/check_module_wall.py`（绝对解释器路径，cwd=worktree）。全仓扫描口径=三次连跑取最坏（VAL-WALL-003/VAL-CROSS-001/002）。解析计数分解：files=829（module=162／syszone=667／unresolved=0），seams=9。

开工基线核验（03:21Z）：三连跑全绿 exit=0×3（829/162/667/0未命中/0违规/9接缝，最坏 0.55s）；登记面＋守卫契约 90 passed（test_module_capabilities_contract＋test_modules_toml_contract＋test_module_wall）；git status 全程净。

归属清单机检（开工步）：本批四模块 paths 并集逐点解析——engine/droid_review/ 目录带内最长前缀分色（publish_findings.py→M-PUB 覆盖 droid_review/→M-DAR；prepare_lead.sh/pack_lead_diff.py→M-PREP 覆盖同前缀）、scripts/droid_review/→M-PUB、.github/review/→M-DAR、docs/specs/ 两登记件与 tests/test_modules_toml_contract.py→M-SPEC、actions/droid-review-aggregate/ 与 scripts/kick_after_qg_empty_envelope.sh、check_droid_review_provenance.sh→M-PUB。四模块边界在同一目录带内三分（M-DAR/M-PUB/M-PREP 同处 src/infra_core/engine/droid_review/），是最长前缀解析的最严苛考区——批4 守卫解析输出与登记逐点一致。

---

## M1 · M-DAR（droid-review 引擎/lead 面）——守卫执法验证

### 全仓扫描（三连跑取最坏，UTC 2026-11-21T03:28:42Z）

命令：`scripts/check_module_wall.py --full-repo --json`（worktree @e2b22ad）；三次运行：

| run | exit | files | module命中 | syszone命中 | unresolved | violations | seams | clean | 耗时 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 829 | 162 | 667 | 0 | 0 | 9 | true | 0.62s |
| 2 | 0 | 829 | 162 | 667 | 0 | 0 | 9 | true | 0.51s |
| 3 | 0 | 829 | 162 | 667 | 0 | 0 | 9 | true | 0.53s |

最坏耗时 0.62s ≪ 30s（VAL-CROSS-002 达标）。全仓零未命中、零违规；9 条已裁决接缝全仓实扫零误报。

### 探针1a · 未登记新文件红（VAL-WALL-001 @ M-DAR 面，双口径对照）

- 带内对照（绿）：`git add .github/review/probe_tmp_band.yml`（M-DAR `.github/review/` 目录带内新增）→ exit=0，files=830 module=163 syszone=667 unresolved=0 violations=0 clean=true——目录带内新增自动归属，不违归属规则（批1 探针3a 同语义复证）；移除后复扫 829 件绿。
- 真红：`git add .github/workflows/dar_probe_tmp.yml`（M-DAR 登记 entry droid-review-lead.yml 的紧邻新名，.github/workflows/ 为精确清单区）→ exit=1
- 输出关键行：
  > RED unregistered-new-file: .github/workflows/dar_probe_tmp.yml: file resolves to no module path or system zone
- 移除探针后复扫：exit=0（期望 0=绿），输出末行 `clean`
- 施工记录：首轮带内对照未暂存（touch 后直接扫）绿属假象——`git ls-files` 只见暂存/跟踪件，未跟踪新文件根本不进全仓扫描面；补 `git add` 后对照口径成立。探针红例全程带暂存，证据有效。

### 探针1b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-DAR→M-SPEC）

- 命令：M-DAR 管辖 `src/infra_core/engine/droid_review/adapt_validated.py` 追加 `import tests.test_modules_toml_contract`（M-SPEC 管辖 tests/ 契约件，tests/ 整树归 SYS-TESTS 但该件为 M-SPEC guard_test 精确名→模块面；不在 M-SPEC entry/api 面，无 M-DAR→M-SPEC 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: src/infra_core/engine/droid_review/adapt_validated.py: import 'tests.test_modules_toml_contract' resolves to tests/test_modules_toml_contract.py owned by M-SPEC; source owner M-DAR; not on target public API/entry face and no direct_connection whitelist seam M-DAR->M-SPEC
- 复原后复扫：exit=0，末行 `clean`；adapt_validated.py 与 HEAD blob 逐字节一致（sha256 15a8a45f3a45f026393df04abe68eaa5b5fe4ce2726e1a5d8ea4d9068d6bc325 双侧同值）。

### 探针1c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-DAR→M-QG）

- 命令：M-DAR 管辖 entry `src/infra_core/engine/droid_review/run_lead.sh` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非登记 entry，无 M-DAR→M-QG 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: src/infra_core/engine/droid_review/run_lead.sh: consumes substrate/gate0-exemptions.md owned by M-QG from M-DAR; target path is not a registered entry of M-QG and no whitelist seam M-DAR->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫：exit=0，末行 `clean`；run_lead.sh 与 HEAD blob 逐字节一致（e8db4fdfb241c60ec27eec9eb216d6f71aee9e3f2beb7120091424a8b1748db3 双侧同值）。
- 语义补充：源选登记 entry 文件——entry 身份只豁免「被消费目标面」（entry_covers 查 target），不豁免源文件的出向违规；批2 探针2b 同观察。

### 探针1d · 跨归属 rename 改界红（VAL-WALL-004 @ M-DAR→未登记）

- 命令：`git mv src/infra_core/engine/droid_review/recover_lead_findings.sh src/infra_core/engine/recover_probe_tmp.sh`（目标落 engine/ 精确清单外）→ 变更集流取真实 `git diff --cached --name-status`（`R100	src/infra_core/engine/droid_review/recover_lead_findings.sh	src/infra_core/engine/recover_probe_tmp.sh`，old 在前真方向）→ `--changes <流文件>`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: src/infra_core/engine/recover_probe_tmp.sh: rename moves ownership module:M-DAR -> unresolved:unresolved (src/infra_core/engine/droid_review/recover_lead_findings.sh -> src/infra_core/engine/recover_probe_tmp.sh)
- `git mv` 复原后复扫：exit=0，末行 `clean`；recover_lead_findings.sh 与 HEAD blob 逐字节一致（115c2f08081a55b7711b75ef29ba0cfd20abc4ea141878e63b32731a19b72906 双侧同值）。

### 探针1d-bis · module→module rename 改界红（VAL-WALL-004 @ M-PREP→M-DAR 接缝反方向）

- 命令：`git mv src/infra_core/engine/droid_review/pack_lead_diff.py src/infra_core/engine/droid_review/pack_probe_tmp.py`（源 M-PREP paths 件、目标 M-DAR 目录带内唯一新名——dar-lead-calls-engine-scripts 接缝为 M-DAR→M-PREP 方向，本探针为反向 M-PREP→M-DAR）→ 真实 git 流 `R100` → `--changes`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: src/infra_core/engine/droid_review/pack_probe_tmp.py: rename moves ownership module:M-PREP -> module:M-DAR (src/infra_core/engine/droid_review/pack_lead_diff.py -> src/infra_core/engine/droid_review/pack_probe_tmp.py)
- 语义：与批3 探针5d-bis（hook-to-evo 接缝邻接越界照红）同构——接缝白名单只豁免引用消费，rename 改界独立执法；本例实证接缝「反方向」的 rename 同样照红。
- `git mv` 复原后；pack_lead_diff.py 与 HEAD blob 逐字节一致（43a2170924034838ccf19bc4c8c9c59fc6e20685da1ae2b1aec12fc747df5b19 双侧同值）。

### 探针1e · dar-lead-calls-engine-scripts 接缝活验证（白名单放行正对照）

- 命令：`--references .github/workflows/droid-review-lead.yml,tests/test_droid_review_lead_workflow.py`（接缝证据锚主件与其契约锁件 live 扫描）
- 退出码：0（期望 0=绿），violations=0——lead workflow 对 M-PREP 四脚本锚的真实消费在白名单内放行（批3 接缝活验证配方复用，双向执法的红侧由 1b/1c 无接缝红例配对）。

### 契约锁（guard_test 五件全绿）

| 批次 | 文件 | 结果 |
|---|---|---|
| A | test_naming_contract.py + test_dar_second_phase_characterization.py + test_lead_engine.py | 265 passed（58.82s） |
| B | test_droid_review_lead_workflow.py + test_uses_sha_pinning_contract.py | 71 passed, 1 skipped（1.36s；skip 为既有环境条件用例，非本批引入） |

合计 336 用例 0 失败（1 skip 与 HEAD 基线行为一致）。

### M-DAR 步进结论（焊一个验一个 · 第 1/4 模块）
- 全仓扫描：绿（829 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.62s）
- 探针红绿：带内新增对照绿＋紧邻未登记红→绿；白名单外直连 import 红→绿（点名 M-DAR→M-SPEC 两端）；消费路径锚 红→绿（点名 M-DAR→M-QG 两端）；跨归属 rename 两形态红→绿（module→unresolved＋module→module 反接缝方向）
- 白名单侧：dar-lead-calls-engine-scripts 接缝（本批唯一跨模块接缝，M-DAR→M-PREP）live 放行绿＋反方向 rename 红对照，双向执法实证
- 零模块能力改动：探针面三件（adapt_validated.py／run_lead.sh／recover_lead_findings.sh）复原后与 HEAD blob 逐字节一致（git status 净）
- 状态：M-DAR 焊门完成 ✅

---

## M2 · M-PUB（发布/聚合/台账面）——守卫执法验证

### 全仓扫描（三连跑取最坏，UTC 2026-11-21T03:35:48Z 起）

命令同 M1：三连跑全绿 exit=0 × 3，files=829（module=162 syszone=667 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.58s ≪ 30s。

### 探针2a · 未登记新文件红（VAL-WALL-001 @ M-PUB 面，双口径对照）

- 带内对照（绿）：`git add scripts/droid_review/pub_probe_tmp.py`（M-PUB 目录带内新增）→ exit=0，files=830 module=163 syszone=667 unresolved=0 violations=0 clean=true；移除后绿。
- 真红：`git add .github/workflows/pub_probe_tmp.yml`（.github/workflows/ 精确清单区新名）→ exit=1
- 输出关键行：
  > RED unregistered-new-file: .github/workflows/pub_probe_tmp.yml: file resolves to no module path or system zone
- 移除探针后复扫：exit=0，末行 `clean`

### 探针2b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-PUB→M-SPEC）

- 命令：M-PUB 管辖 `scripts/droid_review/adapt_validated.py` 追加 `import tests.test_modules_toml_contract`（M-SPEC 模块面件，非 entry/api，无 M-PUB→M-SPEC 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: scripts/droid_review/adapt_validated.py: import 'tests.test_modules_toml_contract' resolves to tests/test_modules_toml_contract.py owned by M-SPEC; source owner M-PUB; not on target public API/entry face and no direct_connection whitelist seam M-PUB->M-SPEC
- 复原后复扫：exit=0，末行 `clean`；adapt_validated.py 与 HEAD blob 逐字节一致（5ac6d690e4c8b38774048ac823de507f9f581709f2960be7785ad541301da8c2 双侧同值）。
- 语义补充：源件 scripts/droid_review/adapt_validated.py 本身是 M-PUB 登记 entry——出向违规不因源件 entry 身份豁免（1c 同观察，两模块复证）。

### 探针2c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-PUB→M-QG）

- 命令：M-PUB 管辖 `scripts/kick_after_qg_empty_envelope.sh` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非 entry，无接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: scripts/kick_after_qg_empty_envelope.sh: consumes substrate/gate0-exemptions.md owned by M-QG from M-PUB; target path is not a registered entry of M-QG and no whitelist seam M-PUB->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫：exit=0，末行 `clean`；kick_after_qg_empty_envelope.sh 与 HEAD blob 逐字节一致（fd6cd1e4b0cca5f3a9e788d45ae77667c2bb01cdfd1eb64079a8ca8a17e9701a 双侧同值）。

### 探针2d · 跨归属 rename 改界红（VAL-WALL-004 @ M-PUB→未登记）

- 命令：`git mv scripts/kick_after_qg_empty_envelope.sh kick_probe_tmp.sh`（目标落根级 SYS-ROOT 精确清单外，且根级 .sh 不属 docs 通配类）→ 真实 git 流 `R100` → `--changes`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: kick_probe_tmp.sh: rename moves ownership module:M-PUB -> unresolved:unresolved (scripts/kick_after_qg_empty_envelope.sh -> kick_probe_tmp.sh)
- `git mv` 复原后复扫绿；kick_after_qg_empty_envelope.sh 与 HEAD blob 逐字节一致（fd6cd1e4… 双侧同值）。

### 探针2d-bis · module→module rename 两形态（绿对照＋真红）

- 2d-bis 绿（对照口径，勘误后归因见文末「scrutiny r1 实测勘误」）：`git mv scripts/droid_review/publish_findings.py scripts/droid_review/publish_probe_tmp.py` → `--changes` exit=0 clean。归因（scrutiny r1 实测勘误更正）：两端路径同属 M-PUB band（scripts/droid_review/ 目录带内移动）——rename 归属判定只走登记 paths 最长前缀路径解析，同归属移动不属改界（契约 test_probe_same_zone_rename_green 同语义）。本绿例与跨归属 rename 红例互为红绿对照。
- 2d-bis2 红（真改界）：`git mv scripts/droid_review/adapt_validated.py src/infra_core/engine/droid_review/adapt_probe_tmp.py`（M-PUB→M-DAR 目录带内唯一新名）→ 真实 git 流 `R100` → `--changes`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: src/infra_core/engine/droid_review/adapt_probe_tmp.py: rename moves ownership module:M-PUB -> module:M-DAR (scripts/droid_review/adapt_validated.py -> src/infra_core/engine/droid_review/adapt_probe_tmp.py)
- `git mv` 复原后；adapt_validated.py 与 HEAD blob 逐字节一致（5ac6d690… 双侧同值）。
- 施工记录（scrutiny r1 勘误更正）：module→module 越界 rename 一律红——rename 归属判定只走 paths 最长前缀解析，不存在「目标名=登记 api/entry 基名」豁免（源码级无此逻辑；scrutiny r1 实测 M-SPEC→M-PUB 方向越界 rename 在目标带照红）；同目录带内移动是否绿只取决于两端路径是否同归属。

### 契约锁（guard_test 八件全绿）

| 批次 | 文件 | 结果 |
|---|---|---|
| B | test_droid_review_publish_wrapper.py + test_publish_findings_baseline.py + test_publish_findings_blocking_exit.py + test_publish_findings_crossrun_dedup.py | 229 passed（1.14s） |
| A | test_mpub_retirement_characterization.py + test_publish_findings_disclosure_ledger.py | 62 passed（1.30s） |
| C | test_droid_review_provenance_gate.py + test_capability_export_contract.py | 30 passed（7.96s） |

合计 321 用例 0 失败。

### M-PUB 步进结论（焊一个验一个 · 第 2/4 模块）
- 全仓扫描：绿（829 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.58s）
- 探针红绿：带内对照绿＋未登记红→绿；白名单外直连 import 红→绿（点名 M-PUB→M-SPEC 两端）；消费路径锚 红→绿（点名 M-PUB→M-QG 两端）；跨归属 rename module→unresolved 红→绿＋module→module 两形态（同归属带内移动绿对照＋真改界红）
- 白名单侧：pub-src-to-scripts-anchor 自闭环接缝（M-PUB→M-PUB，src 正本对 scripts/droid_review/ 树锚）由全仓绿＋本批契约（publish_findings baseline/台账两契约件在内）双覆盖零误报
- 零模块能力改动：探针面三件复原后与 HEAD blob 逐字节一致（git status 净）
- 状态：M-PUB 焊门完成 ✅

---

## M3 · M-PREP（lead 施工准备面）——守卫执法验证

### 全仓扫描（三连跑取最坏，UTC 2026-11-21T03:38:17Z）

命令同 M1：三连跑全绿 exit=0 × 3，files=829（module=162 syszone=667 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.56s ≪ 30s。

### 探针3a · 未登记新文件红（VAL-WALL-001 @ M-PREP 邻接面）

- 命令：`git add .github/workflows/prep_probe_tmp.yml`（M-PREP 两 paths 件皆在 engine/droid_review/ 目录带内、无目录通配；未登记红例选精确清单区新名）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED unregistered-new-file: .github/workflows/prep_probe_tmp.yml: file resolves to no module path or system zone
- 移除探针后复扫：exit=0，末行 `clean`

### 探针3b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-PREP→M-SPEC）

- 命令：M-PREP 管辖 `src/infra_core/engine/droid_review/prepare_lead.sh` 追加 `import tests.test_modules_toml_contract`（M-SPEC 模块面件，非 entry/api，无 M-PREP→M-SPEC 接缝；源件开工前零 import 行，追加即首例）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: src/infra_core/engine/droid_review/prepare_lead.sh: import 'tests.test_modules_toml_contract' resolves to tests/test_modules_toml_contract.py owned by M-SPEC; source owner M-PREP; not on target public API/entry face and no direct_connection whitelist seam M-PREP->M-SPEC
- 复原后复扫：exit=0，末行 `clean`；prepare_lead.sh 与 HEAD blob 逐字节一致（1c988ad5ebf6b291b8b660a98ac7f1c3f8e095b8e5b6ed2edc820001e3634192 双侧同值）。

### 探针3c · 消费形态路径锚红（VAL-WALL-002 路径引用腿 @ M-PREP→M-QG）

- 命令：M-PREP 管辖 `src/infra_core/engine/droid_review/pack_lead_diff.py` 追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非 entry，无接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED path-anchor-violation: src/infra_core/engine/droid_review/pack_lead_diff.py: consumes substrate/gate0-exemptions.md owned by M-QG from M-PREP; target path is not a registered entry of M-QG and no whitelist seam M-PREP->M-QG: python3 substrate/gate0-exemptions.md
- 复原后复扫：exit=0，末行 `clean`；pack_lead_diff.py 与 HEAD blob 逐字节一致（43a2170924034838ccf19bc4c8c9c59fc6e20685da1ae2b1aec12fc747df5b19 双侧同值）。

### 探针3c-bis · 接缝受端 entry 覆盖放行正对照（绿）

- 命令：同源件追加执行行 `python3 src/infra_core/engine/droid_review/prepare_lead.sh`（消费 M-PREP 自身登记 entry——dar 接缝受端面）→ `--full-repo`
- 退出码：0（期望 0=绿），末行 `clean`；复原后再验 blob 一致（43a21709…）。
- 语义：与红例 3c 配对——同一源文件消费非 entry 的 M-QG 件红、消费登记 entry 的同模块件绿，entry 覆盖执法双向实证（批1 探针1c/2b/3c 勘误语义的 M-PREP 面复证）。

### 探针3d · 跨归属 rename 改界红（VAL-WALL-004 @ M-PREP→未登记）

- 命令：`git mv src/infra_core/engine/droid_review/prepare_lead.sh prepare_probe_tmp.sh`（目标落仓库根 SYS-ROOT 精确清单外）→ 真实 git 流 `R100` → `--changes`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED boundary-crossing-rename: prepare_probe_tmp.sh: rename moves ownership module:M-PREP -> unresolved:unresolved (src/infra_core/engine/droid_review/prepare_lead.sh -> prepare_probe_tmp.sh)
- `git mv` 复原后复扫绿；prepare_lead.sh 与 HEAD blob 逐字节一致（1c988ad5… 双侧同值）。

### 契约锁（guard_test 全绿）

`pytest tests/test_lead_engine.py -q`：161 passed（45.13s），0 失败（M-PREP 与 M-DAR 共享 lead engine 锁载体，登记同一 guard_test）。

### M-PREP 步进结论（焊一个验一个 · 第 3/4 模块）
- 全仓扫描：绿（829 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.56s）
- 探针红绿：未登记红→绿；白名单外直连 import 红→绿（点名 M-PREP→M-SPEC 两端）；消费路径锚 红→绿（点名 M-PREP→M-QG 两端）＋entry 覆盖绿对照；跨归属 rename 红→绿（module→unresolved）
- 白名单侧：dar-lead-calls-engine-scripts 接缝受端（M-PREP 面四脚本锚为 lead workflow 消费目标）由 M-DAR 探针1e live 放行绿＋本模块 entry 覆盖对照绿双覆盖；M-PREP 面自身零出向接缝需求，全仓绿覆盖零误报
- 零模块能力改动：探针面两件复原后与 HEAD blob 逐字节一致（git status 净）
- 状态：M-PREP 焊门完成 ✅

---

## M4 · M-SPEC（登记正本/映射面）——守卫执法验证

### 全仓扫描（三连跑取最坏，UTC 2026-11-21T03:39:36Z）

命令同 M1：三连跑全绿 exit=0 × 3，files=829（module=162 syszone=667 unresolved=0 violations=0 seams=9 clean=true），最坏耗时 0.56s ≪ 30s。

### 探针4a · 未登记新文件红（VAL-WALL-001 @ M-SPEC 面，三口径对照）

- 带内对照（绿）：`git add docs/specs/spec_probe_tmp.toml`（M-SPEC 目录带内新增）→ exit=0，files=830 module=163 syszone=667 unresolved=0 violations=0 clean=true；移除后绿。
- 首轮红例勘误（绿=设计语义）：`git add substrate_gate0_probe_tmp.md`（根级新 .md）→ exit=0，syszone=668 unresolved=0——SYS-ROOT 规则含 `categories = ["docs"]` 根级散文档语义通配，根级新 .md 默认归 SYS-ROOT（批1 探针2a 同勘误形态复证），非守卫失职，该轮作废；移除后 syszone 回 667。
- 真红：`git add spec_probe_tmp_gate.toml`（根级 .toml，SYS-ROOT 精确清单外、非 docs 类）→ exit=1
- 输出关键行：
  > RED unregistered-new-file: spec_probe_tmp_gate.toml: file resolves to no module path or system zone
- 移除探针后复扫：exit=0，末行 `clean`

### 探针4b · 白名单外跨模块直连 import 红（VAL-WALL-002 @ M-SPEC→M-DAR）

- 命令：M-SPEC 管辖 `tests/test_modules_toml_contract.py` 追加 `import infra_core.engine.droid_review`（M-DAR 包根，非 api/entry 面，无 M-SPEC→M-DAR 接缝）→ `--full-repo`
- 退出码：1（期望 1=红）
- 输出关键行：
  > RED non-whitelisted-direct-import: tests/test_modules_toml_contract.py: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-SPEC; not on target public API/entry face and no direct_connection whitelist seam M-SPEC->M-DAR
- 复原后复扫：exit=0，末行 `clean`；test_modules_toml_contract.py 与 HEAD blob 逐字节一致（3a364f928b65ade350df62f689f82336fe97d48f338b00ae120a472d4983cf84 双侧同值）。

### 探针4c · 消费形态路径锚——绿（设计语义实录，非红例）

- 命令：同一源件追加执行行 `python3 substrate/gate0-exemptions.md`（M-QG 管辖件、非 entry、无接缝——守卫语义上标准的 path-anchor 红形态）→ `--full-repo`
- 退出码：0（绿）
- 归因（守卫源码核对）：M-SPEC 为登记正本门面（REGISTRY_GUARD_OWNER），引用扫描对其文件只执法 import 面、豁免 path-anchor 面——登记正本引用模块真实路径是 schema 锁定机制的一部分（契约测试逐条验证路径存在性），非生产消费直连。执法面未失效的证明＝同文件 import 面 4b 红。
- 复原后：test_modules_toml_contract.py 与 HEAD blob 逐字节一致（3a364f92…）。
- 语义：path-anchor 执法对 15/16 模块面＋执法类系统区生效；M-SPEC 门面的豁免是登记机制自身语义（「看一眼/锁形状」不属「绕门消费」），与全仓绿互为佐证——全仓 437 件引用扫描零违规含 M-SPEC 面全部真实路径引用。

### 探针4d · 跨归属 rename 改界红（VAL-WALL-004 @ M-SPEC，双形态）

- 4d（module→unresolved）：`git mv tests/test_modules_toml_contract.py test_probe_tmp_contract.py`（目标落 tests/ 精确名清单外根级）→ 真实 git 流 `R100` → `--changes`
  - 退出码：1（期望 1=红）；输出关键行：
    > RED boundary-crossing-rename: test_probe_tmp_contract.py: rename moves ownership module:M-SPEC -> unresolved:unresolved (tests/test_modules_toml_contract.py -> test_probe_tmp_contract.py)
- 4d-bis（module→module）：`git mv tests/test_modules_toml_contract.py src/infra_core/engine/droid_review/spec_probe_tmp.py`（目标落 M-DAR 目录带内唯一新名）→ 真实 git 流 `R100` → `--changes`
  - 退出码：1（期望 1=红）；输出关键行：
    > RED boundary-crossing-rename: src/infra_core/engine/droid_review/spec_probe_tmp.py: rename moves ownership module:M-SPEC -> module:M-DAR (tests/test_modules_toml_contract.py -> src/infra_core/engine/droid_review/spec_probe_tmp.py)
- 两形态各自 `git mv` 复原后复扫绿；test_modules_toml_contract.py 与 HEAD blob 逐字节一致（3a364f92…，两轮复原后同值）。
- 施工记录：M-SPEC 两登记正本（modules.toml／module-capabilities.toml）不可作 append 探针源——守卫 load_rules 对其 tomllib 解析 fail-loud（ENV-ERROR exit 2），追加非 TOML 行会把执法红变成环境错红；import/锚探针源选 guard_test 的 .py 件（4b/4c 实证）。

### 契约锁（guard_test 全绿＝登记正本零漂移）

`pytest tests/test_modules_toml_contract.py tests/test_module_capabilities_contract.py -q`：47 passed（0.28s），0 失败。登记正本字节级对账：modules.toml 工作树 sha256 63a3dd197620af5446c144b76b3f429391e76a7af479a7dbe920c715b7f5a326 ＝ HEAD blob 同值；module-capabilities.toml 工作树 sha256 990bb331219cbbb64741b7703c715baa5796881d221558e4161ce093b136d8f9 ＝ HEAD blob 同值——M-SPEC 面（含本批全部红绿探针复原后）零字节漂移。

### M-SPEC 步进结论（焊一个验一个 · 第 4/4 模块）
- 全仓扫描：绿（829 件全归属 / 0 未命中 / 0 违规 / 9 接缝，三连跑最坏 0.56s）
- 探针红绿：带内对照绿＋根级 .md 通配绿（设计语义）＋根级 .toml 未登记红→绿；白名单外直连 import 红→绿（点名 M-SPEC→M-DAR 两端）；path-anchor 绿=REGISTRY_GUARD_OWNER 豁免（设计语义，import 面执法由 4b 红证活着）；跨归属 rename 双形态红→绿
- 白名单侧：M-SPEC 不在任何接缝端点；其面内模块路径引用属登记机制 schema 锁（契约测试消费），全仓绿＋契约 47 passed 双覆盖零误报
- 零模块能力改动：两登记正本＋契约测试件全部与 HEAD blob 逐字节一致（git status 净）
- 状态：M-SPEC 焊门完成 ✅

---

## 批4 总结论

| 模块 | 全仓扫描（最坏耗时） | 探针红→绿 | 白名单侧 | 契约锁 | 零能力改动 |
|---|---|---|---|---|---|
| M-DAR | 绿（829/0未命中/0违规/0.62s） | 1a双口径 1b红→绿 1c红→绿 1d红→绿 1d-bis红 | dar-lead 接缝 live 放行＋反方向 rename 红对照 | 336 passed (1 skip 既有) | ✅ |
| M-PUB | 绿（829/0未命中/0违规/0.58s） | 2a双口径 2b红→绿 2c红→绿 2d红→绿 2d-bis同归属绿对照＋2d-bis2红 | pub-src 自闭环接缝全仓绿＋契约双覆盖 | 321 passed | ✅ |
| M-PREP | 绿（829/0未命中/0违规/0.56s） | 3a红→绿 3b红→绿 3c红→绿＋3c-bis绿对照 3d红→绿 | dar-lead 接缝受端双覆盖；自身零出向接缝 | 161 passed | ✅ |
| M-SPEC | 绿（829/0未命中/0违规/0.56s） | 4a三口径 4b红→绿 4c绿=登记豁免（设计语义） 4d双形态红→绿 | 无接缝端点；登记面引用=schema 锁语义 | 47 passed | ✅ |

- **16 模块进度：16/16 全绿收官**（批1 三＋批2 四＋批3 五＋批4 四）
- 每模块独立验证段＋时间序列（开工 03:21:14Z → 基线核验 03:21Z → M-DAR 03:28-03:35 → M-PUB 03:35-03:37 → M-PREP 03:38-03:39 → M-SPEC 03:39-03:41 → 终扫 03:41:36Z），零攒批
- 探针红例均输出守卫 `RED` 行点名两端归属与缺门/缺接缝理由；绿例均为复原后全仓复扫 `clean`＋涉改文件 HEAD blob sha256 逐字节一致
- 本批实录的守卫执法语义四则（勘误后归因，详文末「scrutiny r1 实测勘误」）：①未跟踪新文件不进 `git ls-files` 扫描面（探针必须暂存）；②changeset rename 归属判定只走登记 paths 最长前缀路径解析，越界 rename 一律红、无 api 基名豁免（原记「目标名命中对方登记 api 基名→判同归属」经 scrutiny r1 实测证伪）；③M-SPEC 登记正本门面豁免 path-anchor 执法（import 面执法独立生效）；④SYS-ROOT `categories=["docs"]` 根级新散文档自动归属
- 收尾终扫（03:41:36Z）：exit=0，`mode=full-repo files=829 refs_scanned=437 resolved(module=162 syszone=667 unresolved=0) violations=0 clean`；git status 全程净（探针全部复原，唯一新增=本证据文件）；登记正本两件字节级对账一致
- VAL-WALL-001/002/003/004 在批4 四模块面全部实执法验证；VAL-CROSS-001（零未命中）/VAL-CROSS-002（最坏 0.62s < 30s）达标
- 停手条件核查：未触发——零模块能力/契约内容改动（登记正本零字节漂移），登记规则零变更，文件面零相撞（探针全部 worktree 内复原），M-EVO 面/M-MERGE board-sync 消费面本批零涉及

---

## VAL-WALL-005 · 四批 16/16 模块逐模块焊验证据汇总

### 16/16 完备性检查表

| # | 模块 | 批次 | 证据文件 | 全仓扫描 | 探针红→绿 | 契约锁 | 零能力改动 |
|---|---|---|---|---|---|---|---|
| 1 | M-GOV | 批1 | welding/batch1.md §M1 | 绿（825/0/0，最坏 0.57s） | 1a/1b/1c 红→绿 | （批1 范围=扫描＋探针） | ✅ |
| 2 | M-TIERS | 批1 | welding/batch1.md §M2 | 绿（825/0/0，最坏 0.56s） | 2a/2b/2c 红→绿 | 同上 | ✅ |
| 3 | M-QG | 批1 | welding/batch1.md §M3 | 绿（825/0/0，最坏 0.57s） | 3a绿对照/3b/3c/3d 红→绿 | 同上 | ✅ |
| 4 | M-MERGE | 批2 | welding/batch2.md §M1 | 绿（825/0/0，最坏 0.602s；交付复验 829 全绿） | 1a-1d 红→绿 | 241＋复验 255 | ✅ |
| 5 | M-CAP | 批2 | welding/batch2.md §M2 | 绿（825/0/0，最坏 0.593s） | 2a-2d 红→绿 | 254 | ✅ |
| 6 | M-HEAL | 批2 | welding/batch2.md §M3 | 绿（825/0/0，最坏 0.588s） | 3a-3d 红→绿 | 99 | ✅ |
| 7 | M-FIX | 批2 | welding/batch2.md §M4 | 绿（825/0/0，最坏 0.540s） | 4a-4d 红→绿 | 16 | ✅ |
| 8 | M-EVO | 批3 | welding/batch3.md §M1 | 绿（829/0/0，最坏 0.57s）＋三禁令机器验证 | 1a-1d 红→绿 | 495 | ✅ |
| 9 | M-RPACK | 批3 | welding/batch3.md §M2 | 绿（829/0/0，最坏 0.61s） | 2a双形态/2b-2d 红→绿 | 78 | ✅ |
| 10 | M-REL | 批3 | welding/batch3.md §M3 | 绿（829/0/0，最坏 0.53s） | 3a-3d 红→绿 | 50 | ✅ |
| 11 | M-OBS | 批3 | welding/batch3.md §M4 | 绿（829/0/0，最坏 0.57s） | 4a-4d 红→绿 | 34 | ✅ |
| 12 | M-HOOK | 批3 | welding/batch3.md §M5 | 绿（829/0/0，最坏 0.57s） | 5a双形态/5b/5c/5d双形态 | 143 | ✅ |
| 13 | M-DAR | 批4 | welding/batch4.md §M1 | 绿（829/0/0，最坏 0.62s） | 1a-1e 红→绿＋接缝活验 | 336 | ✅ |
| 14 | M-PUB | 批4 | welding/batch4.md §M2 | 绿（829/0/0，最坏 0.58s） | 2a-2d 红→绿＋同归属对照 | 321 | ✅ |
| 15 | M-PREP | 批4 | welding/batch4.md §M3 | 绿（829/0/0，最坏 0.56s） | 3a-3d 红→绿＋entry 对照 | 161 | ✅ |
| 16 | M-SPEC | 批4 | welding/batch4.md §M4 | 绿（829/0/0，最坏 0.56s） | 4a-4d 红→绿＋设计语义实录 | 47 | ✅ |

**完备性判定：16/16 模块逐模块独立验证段齐备，零缺格。**

### 逐批时间序列（VAL-WALL-005 口径：无攒批跳验）

- 批1（batch1.md）：开工 2026-11-20T23:34:58Z → M-GOV 23:35-23:37 → M-TIERS 23:37-23:38 → M-QG 23:38-23:40 → 终扫；3/16。
- 批2（batch2.md）：开工 2026-11-20T23:59:25Z → M-MERGE 23:59-00:15 → M-CAP 00:16-00:17 → M-HEAL 00:17-00:18 → M-FIX 00:18-00:19 → 终扫 00:20:17Z；交付基线复验 01:39-02:11Z。7/16。
- 批3（batch3.md）：开工 2026-11-21T02:21:58Z → M-EVO 02:27-02:43 → M-RPACK 02:49-02:52 → M-REL 02:52-02:53 → M-OBS 02:52:59-02:53:54 → M-HOOK 02:54:20-02:56:04 → 终扫 02:56:37Z。12/16。
- 批4（本文件）：开工 2026-11-21T03:21:14Z → M-DAR 03:28-03:35 → M-PUB 03:35-03:37 → M-PREP 03:38-03:39 → M-SPEC 03:39-03:41 → 终扫 03:41:36Z。16/16。

四批开工间隔全部在前一批收尾之后（23:34 → 23:59 → 02:21 → 03:21），每批内每模块独立验证段（扫描表＋逐探针红绿＋步进结论），**零攒批、零跳验**。

### 汇总口径说明

- 基线演进：批1/批2 焊验基线 b03d464（825 件）→ 批2 交付复验起 e2b22ad（829 件，+4 件=批1 evidence＋F4 新增件）；批3/批4 焊验基线 e2b22ad。批2 已按「交付基线复验」配方对 829 树全量复证；批3/批4 直接在 829 树验证。
- 契约锁步自批2 起纳入（批1 feature 范围为扫描＋探针，其模块契约由后续批同树契约运行覆盖：M-GOV/M-TIERS/M-QG 契约面在 e2b22ad 树由批2/批3/批4 的登记面契约＋既有 CI 门持续锁定，批4 开工基线核验 90 passed 含三者登记/守卫面）。
- 四批探针矩阵并集：VAL-WALL-001（未登记新文件：目录带内绿对照＋紧邻/根级红，含暂存语义实录）；VAL-WALL-002（白名单外直连 import＋消费路径锚，配 entry 覆盖放行对照与 M-SPEC 登记豁免实录）；VAL-WALL-003（9 接缝全仓零误报＋obs-to-evo/hook-to-evo/dar-lead 三接缝 live 放行活验）；VAL-WALL-004（rename module→unresolved＋module→module，含接缝反方向与同归属带内移动对照）。
- 执法面横切核验（四批共享）：全仓扫描 0 未命中（VAL-CROSS-001）× 四批全程；最坏耗时 0.62s ≪ 30s（VAL-CROSS-002）× 四批全程。
- 批4 交付态：分支 feat/hardening-weld-batch-4（parent=e2b22ad），diff 仅本文件新增（evidence/welding/batch4.md，SYS-EVIDENCE 系统区 append 面），commit body 带 task_id 键；PR 开出动作在批2 #799 → 批3 PR 串行链清空后的下一拍执行（批2/批3 同配方），依 F4 语义为 lane PR 人工合入 only。

**VAL-WALL-005 判定：四批 16 模块逐模块步进证据链完整（本表＋batch1.md/batch2.md/batch3.md 指针），16/16 完备，无攒批跳验。**

---

## scrutiny r1 实测勘误（2026-11-21 · weld-batch-4-evidence-fix 修正轮）

**勘误范围**：本文件原六处「changeset rename 目标名命中对方登记 api/entry 基名→经候选路径解析判同归属→绿（名碰撞面）」的机制归因（原 :137 探针2d-bis 绿例归因／原 :143 施工记录／原 :281 汇总表 M-PUB 探针列／原 :288 四则语义之二／原 :314 完备性表 M-PUB 探针列／原 :333 探针矩阵并集）**全部更正**；上文六处已就地改为正确语义。守卫执法本身零缺陷，缺陷在证据记录的机制归因失真。

**正确语义（源码级核对 `scripts/check_module_wall.py` evaluate_changeset，rename 腿 :656-672）**：changeset rename 归属判定只走 `rules.resolve()` 登记 paths **最长前缀路径解析**（old/new 两端各解析一次，owner 不同即 `boundary-crossing-rename` 红）；该函数体内不存在任何登记 api/entry 基名候选豁免逻辑——越界 rename 一律红。原「2d-bis 绿对照」的真实成因＝两端路径同属 M-PUB band（scripts/droid_review/ 目录带内移动、同归属绿），与 api 基名碰撞无关。

**独立复现证据（scrutiny r1 定向量，本修正轮同树复测确认）**：e2b22ad 克隆（M-SPEC→M-PUB 方向：M-SPEC 管辖 docs/specs/ 探针件 git mv 进 M-PUB 管辖 scripts/droid_review/ 带——即原记录声称存在「名碰撞豁免」的同一目标带）：

```text
$ printf '# rename probe scratch\n' > docs/specs/module-wall-rename-repro.md && git add docs/specs/module-wall-rename-repro.md && git commit -m "probe: rename repro scratch" && git mv docs/specs/module-wall-rename-repro.md scripts/droid_review/module-wall-rename-repro.md
$ git diff --cached --name-status | tee /tmp/repro-changes.txt
R100	docs/specs/module-wall-rename-repro.md	scripts/droid_review/module-wall-rename-repro.md
$ .venv/bin/python scripts/check_module_wall.py --changes /tmp/repro-changes.txt
mode=changes root=/tmp/<repro-clone> files=1 refs_scanned=0 resolved(module=0 syszone=0 unresolved=0) violations=1
RED boundary-crossing-rename: scripts/droid_review/module-wall-rename-repro.md: rename moves ownership module:M-SPEC -> module:M-PUB (docs/specs/module-wall-rename-repro.md -> scripts/droid_review/module-wall-rename-repro.md)
RED
$ echo $?
1
```

命令+退出码结论：守卫 exit=1，RED 行点名 `module:M-SPEC -> module:M-PUB`——M-SPEC→M-PUB 方向越界 rename 在原记录声称存在「名碰撞豁免」的目标带**照红**，原记录「名碰撞→判同归属→绿」不成立。豁免不存在由双证据钉死：①源码级——evaluate_changeset rename 腿无 api 基名候选逻辑；②实测级——该目标带内越界 rename 实红。本修正轮在 21b73c3 树克隆实测同命令流同结论（exit=1＋同构 RED 行），与 scrutiny reviewer 实测（e2b22ad 克隆）双源一致。

**正确探针配方（后续批次/F12 攻击考卷按此）**：module→module 越界 rename 红例只须满足「两端路径解析 owner 不同」即可选面，无需（也不能指望）避开 api/entry 基名——不存在该豁免；同归属绿对照用同 band 内移动构造（如 scripts/droid_review/ 内部换名）。

**波及面更正记录**：本条假归因曾外溢至 mission library welding-notes-batch4.md 与批4 handoff 对 F12 的选面指示，均由 scrutiny r1 就地勘误（library）或作废（handoff 指示随本勘误段落更正口径）。守卫执法事实链（全仓绿×3、契约 865 用例、越界 rename 各红例）不受影响，维持有效。
