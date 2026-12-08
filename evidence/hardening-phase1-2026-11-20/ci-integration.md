# ci-integration · 面墙守卫接 CI 恒跑（M4 升硬闸 · VAL-GATE-001）

**交付时点**：2026-11-21；**施工基线**：origin/main `a6fa14f`（gate-ledger-revoker #800 合入后）。
**施工分支**：`feat/hardening-ci-integration`（worktree 配方，共享树零触碰）。

## 一、前置裁定执行记录（大哥 2026-11-21 改写案）

| 前置 | 实测 | 判定 |
|---|---|---|
| ① #791 冻结 OPEN 非阻塞，ci.yml 文件面零交集 | `gh pr view 791 --json files` = 9 件（quality-gate.yml／quality_gate_judge.py／quality_gate_unlock_rerun.sh／key-registry.toml／6 tests 件），**ci.yml 不在其中**；本件改动面（ci.yml＋2 tests＋docs/architecture.md 一行＋evidence＋gate-ledger）与该 9 件零交集 | 零交集 → 施工放行 |
| ② #799/#802/#803/#801 纯 evidence 件不阻塞 | open PR 4 件 diff 面均仅 evidence 单件（批2/批3/批4/skip-audit） | 解耦，不阻塞 |
| ③ wall-guard 已在 main | #795 mergeCommit `b03d464` 落 origin/main（`git log origin/main` 实证） | 满足 |
| 前置 4（原案）：weld-batch-4 已合入 | 焊门批2/3/4 尚未合入（在飞 OPEN） | **按大哥 2026-11-21 改写裁定不阻塞本件**（evidence 件纯收档，与接线技术解耦）；wall-guard 守卫本体+全部 16 模块归属规则已全部在 main（#795/#788/#797），守卫执法面自足 |

## 二、接线内容（VAL-GATE-001）

**改动面（4 文件＋2 新件）**：

| 文件 | 改动 | 归属 |
|---|---|---|
| `.github/workflows/ci.yml` | guards job 新步骤「Module wall guard」（:426 起）：`python scripts/check_module_wall.py --full-repo` | M-TIERS（modules.toml :107） |
| `tests/test_module_wall_ci_wiring.py` | **新增** 契约测试 7 例（下表） | SYS-TESTS |
| `tests/test_ci_structure_contract.py` | GUARD_SCRIPTS 4→5（+check_module_wall.py）、测试名 four→all（:99 附近） | SYS-TESTS |
| `docs/architecture.md` | guards 门禁行 4→5 守卫脚本事实同步（:95） | SYS-DOCS（M-GOV 散文） |
| `evidence/hardening-phase1-2026-11-20/ci-integration.md` | 本件 | SYS-EVIDENCE |
| `docs/governance/gate-ledger.md` | §2 追加区接线留账一条（VAL-GATE-003）；红线实证后再追探针一条 | SYS-DOCS（M-GOV 管辖） |

**接线语义（逐条对应 expectedBehavior）**：

1. **两腿恒跑**：步骤自身零 step 级条件门（无 `if`）；guards job 级门＝仓定版
   `github.event_name == 'push' || github.event.pull_request.head.repo.full_name == github.repository`
   ——push 腿恒真，PR 腿 same-source 恒真；全仓模式不依赖事件语境（push 腿扫 main 全仓，
   PR 腿扫 PR head 合成树全仓）。fork PR 面执行 job skip→ci-ok needs 判定显红
   （TestForkSameSourceGate 既有论证，本件不改其语义）。
2. **无 skip、无 continue-on-error**：该步不带任何条件与容错键；契约
   `test_wall_guard_step_unconditional`＋`test_guards_job_free_of_error_masking` 锁死。
3. **全链收口**：ci-ok `needs` 已含 guards＋`[[ ... needs.guards.result == "success" ]]`
   success-only 判定（test_ci_ok_collects_guards_success_only 锁死）→ 守卫红 ⇒ ci-ok 红
   ⇒ quality-gate 红 ⇒ 不可合（VAL-GATE-002 真红实证由探针 PR 承担，见第五节）。
4. **接线不悬空**：守卫本体＋两份登记规则源在树断言（test_wiring_targets_exist）。

**新增契约测试（tests/test_module_wall_ci_wiring.py，7 例，business_policy+security）**：

| 用例 | 锁定 |
|---|---|
| test_wall_guard_step_wired_exactly_once | 守卫位内恰一步全仓模式调用 |
| test_wall_guard_step_unconditional | 该步零 if、零 continue-on-error |
| test_guards_job_carries_two_leg_gate | job 级两腿门逐字相等 |
| test_workflow_triggers_cover_both_legs | push(main)＋PR types 触发面在册 |
| test_guards_job_free_of_error_masking | job 级＋全 steps 零 continue-on-error |
| test_ci_ok_collects_guards_success_only | ci-ok needs 含 guards＋success-only 判定行 |
| test_wiring_targets_exist | 守卫本体＋modules.toml＋module-capabilities.toml 在树 |

## 三、本地验证（机器证据，2026-11-21 worktree @施工分支头）

| 命令 | 退出码 | 关键输出 |
|---|---|---|
| `pytest tests/test_module_wall_ci_wiring.py -q`（接线前，TDD 红） | 1 | 2 failed（wired_exactly_once/unconditional，接线面缺位＝预期红）·5 passed |
| `pytest tests/test_module_wall_ci_wiring.py -q`（接线后） | 0 | 7 passed |
| `pytest tests/test_module_wall_ci_wiring.py tests/test_ci_structure_contract.py tests/test_module_wall.py tests/test_naming_contract.py tests/test_documentation_contract.py -q` | 0 | **205 passed**（含 test_module_wall 43 例＝守卫本体契约无回归） |
| `python scripts/check_module_wall.py --full-repo`（施工树自检） | 0 | files=836 unresolved=0 violations=0（接线自绿：ci.yml 新步骤引用 SYS-SCRIPTS 系统区件，非模块路径锚） |
| `bash scripts/ci_health_check.sh` | 0 | OK（该脚本存在性检查不受影响，未改动——M-OBS 管辖面） |
| `python substrate/gates/gate3_exposure.py` | 0 | PASS，NEW: 0（无新曝光面；evidence 树免登记） |
| `python scripts/check_boundary.py` / `check_doc_classification.py` | 0 / 0 | clean |
| `ruff check`＋`ruff format --check`（两 tests 新旧件） | 0 | clean |
| 全仓守卫耗时 ×3（VAL-CROSS-002 口径） | — | 0.51s/0.51s/0.51s（worst 0.51s ≪ 30s 限） |

**守卫执法红/绿复证（本机，CI 步骤同款 `--full-repo` 口径）**：

| 探针 | 手法 | 退出码 | 红点名 |
|---|---|---|---|
| 未登记新文件（VAL-WALL-001 同型） | `git add scripts/evil_probe_ci.py` 后全仓扫 | 1 | `unregistered-new-file: scripts/evil_probe_ci.py — file resolves to no module path or system zone`（unresolved 0→1） |
| 未登记移除复原 | `git rm --cached`＋删文件 | 0 | violations=[] clean（files 837→836） |
| 跨模块直连 import（VAL-WALL-002 同型） | `substrate/gates/gate0_coverage.py`（M-QG）追加 `import infra_core.engine.droid_review`（M-DAR 包根，非登记 api/entry、无接缝） | 1 | `non-whitelisted-direct-import: ... source owner M-QG ... no direct_connection whitelist seam M-QG->M-DAR` |
| import 复原 | `git checkout --` 该件 | 0 | clean |

**首试勘误（批1 entry 覆盖语义第三课复证）**：第一轮 import 探针误选 `.sh` 件
（ci_health_check.sh 追加 python import 行）→ 恒绿——守卫 import 执法只扫 `.py`
面（SCAN_EXTENSIONS 的 import 面按 `.py` 执行），非守卫失职；改选模块管辖 `.py`
件后真红。批1 笔记同款教训，本件复证记录在案。

## 四、钥匙面结论（零新钥匙）

新步骤零 secret 消费：守卫只读＋stdlib，不需要 GH_TOKEN（同 job 内既有四守卫中
仅 PR-only 两步持 GH_TOKEN）。本件接线本身无钥匙面变更（零新钥匙）；gate-ledger
§2 按 VAL-GATE-003 追账一条（CI 检查接线＝闸面变更）。key-registry.toml 在接线
时未随批刷 ci.yml 锚（见第七节红因记录），由锚刷新批补齐。

## 五、红线实证（VAL-GATE-002，探针 PR 用后即弃）——已回填（2026-11-21 收档批承接）

> r1 时点状态（待执行）已结：编排器裁定「并入 M5 attack-exam 联动」——复用攻击考卷
> 探针 PR 证据，不另开探针（mission AGENTS.md validators 指引）。载体＝探针 PR
> **#808**（未登记新文件 `scripts/attack_probe_2.py`，基线 d50c6b0——本件接线
> #804 合入后的 origin/main）。以下四小节由 closeout-pack 按 attack-exam 证据包
> 逐条回填（正本：evidence/attack-exam/case-2.md＋report.md，#812 落树 01d07cb）。

### 5.1 探针 PR 记录（回填）

- 探针 PR 号：**#808**；分支：`probe/hardening-attack-2`；head SHA：`6df5625`；
  基线：合入后 origin/main **`d50c6b0`**（本件 #804 合入后）。
- 探针内容：新增 `scripts/attack_probe_2.py`（SYS-SCRIPTS 精确清单区新名必红型，
  本地预验同型红：`unregistered-new-file` exit 1，红/绿对照成立）。
- 开出时点：2026-11-21（CI 红灯链实测窗口 09:57–10:1xZ）。diff 恰一文件
  （开前 gh files 验证，一 PR 一犯规纪律）。

### 5.2 红 check 实测（gh 只读，回填）

```
guards（Module wall guard 步）：fail（1m45s）
  run 44891986891 job 136809607190
  日志行：mode=full-repo ... files=839 ... unresolved=1 ... violations=1
  RED unregistered-new-file: scripts/attack_probe_2.py: file resolves to no module path or system zone
ci-ok（聚合）：fail（12s）  同 run job 136811918220（success-only 判定逐级上传）
quality-gate：failure（7m2s，含有界终局采样）  run 44891986789 job 136809606451
```

### 5.3 mergeStateStatus 实测（不可合证据，回填）

```
gh pr view 808 --json state,mergeStateStatus
→ {"mergeStateStatus":"BLOCKED","state":"OPEN"}   （非 CLEAN＝不可合判读）
```

### 5.4 探针收尾（弃单规程，回填）

```
gh pr close 808 → exit 0（CLOSED，unmerged：mergedAt=null）
git push origin --delete probe/hardening-attack-2 → exit 0
终态回读：gh pr view 808 --json state,mergedAt → {"mergedAt":null,"state":"CLOSED"}
git ls-remote origin probe/hardening-attack-2 → 0 条（head 分支已删）
无挂连 issue（body 带 task_id 键），免 issue 步骤——弃单规程收尾完成。
```

误发 #807 同规程弃单（分支血缘事故，在案 case-2 误发记录段＋gate-ledger
probe-misfire-closed 条）。VAL-GATE-002 判据（quality-gate 红 check-run＋
mergeStateStatus 非 CLEAN）由 #808 满足；同链另三探针 #806/#809/#811 独立复证
（attack-exam report 总表）。

## 六、串行链交接（收档批更新）

- 接线 PR #804 已由 board-sync R2 合入 main（046049c，2026-11-21）；焊门批2/3/4
  与 skip-audit evidence PR（#799/#802/#803/#801）均已按各自交付链合入（a392626/
  22c10de/ab6f694/b1eec0d）——窗口内 mission PR 无一悬空（open PR 清单=空）。
- 第五节回填与开门账探针追账：scrutiny r2 裁定归 M5 closeout 收档批承接——
  本件 §5 四小节回填＋gate-ledger §2 探针追账 2 条（正主一条＋误发一条）
  随收档 PR（feat/hardening-closeout-pack）落树。本件不再有「待执行探针」；
  交付批义务全部收口。

## 七、CI 真红与锚刷新记录（2026-11-21，doc-lane #786 同款先例）

**红因**：接线批在 ci.yml guards job 插入「Module wall guard」步骤 8 行（:426 起），
GITHUB_TOKEN 消费面 4 条 ci.yml 行号锚漂移但 key-registry.toml 未随批刷新。
CI run 44883425711（head `6b98c87`）pytest＋test-groups 两 job 同因红：
`test_consumption_surface_reconciles` 与 `test_schema_keys_frozen` 报
GITHUB_TOKEN 对账缺漏——孤儿（grep 有账无）ci.yml:432/438/701/788，
幽灵（账有 grep 无）ci.yml:424/430/693/780。其余 9 job 全绿；两红均非
接线逻辑缺陷，纯台账锚漂移。

**修复（同批刷锚，勿盲 +8、先实测再写入）**：

| 锚 | 旧 | 新（grep 实测 ci.yml @ `6b98c87`） |
|---|---|---|
| key-registry.toml:279 | ci.yml:424 | ci.yml:432 |
| key-registry.toml:280 | ci.yml:430 | ci.yml:438 |
| key-registry.toml:281 | ci.yml:693 | ci.yml:701 |
| key-registry.toml:282 | ci.yml:780 | ci.yml:788 |

刷新前 grep 实测：ci.yml @ `6b98c87` 的 `secrets.GITHUB_TOKEN` 行＝432/438/701/788
（恰好各 +8，与插入行数一致，非盲写）。

**刷新后复跑（本机，key-registry @ 新锚 + worktree @ `6b98c87`）**：

| 命令 | 退出码 | 关键输出 |
|---|---|---|
| `pytest tests/test_key_registry_contract.py -q` | 0 | **15 passed**（含 gh secret list 在线对账，未 skip） |
| `pytest tests/test_modules_toml_contract.py -q` | 0 | **26 passed**（锚面无连带，modules.toml ci.yml 锚不受影响） |
