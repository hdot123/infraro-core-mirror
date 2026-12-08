# 80 号件——门禁零退化与 CI 追溯 transcript（m4-gate-regression-ci · 2026-11-26）

工作树 `step5-m4-gate-regression-ci`＝`33cfbdb`（PR #863 head＝M4 材料包＋反证落位批）零附加变更起点；本件落位后唯一增量＝本批证据文档自身。三件交付：①门禁三件 transcript（VAL-M4-006）②CI required checks 追溯（VAL-M4-007）③弱化审查记录（VAL-M4-006 diff 审查面）。

---

## 一、门禁三件 transcript（最终提交实跑，计数对比基线）

命令＝`services.yaml` commands.test / guard / lint 逐字执行；工作树 tracked 零脏（未跟踪 `.mission-research/`、`evidence/m-b3/`＝mission 预声明项，守卫按 `git ls-files` 索引面扫描不计未跟踪）。

### 1.1 聚焦契约测试

```
$ /Users/[USER]/infraro-core/.venv/bin/python -m pytest tests/test_api_symbol_contract.py \
  tests/test_api_collab_contract.py tests/test_api_b3_contract.py \
  tests/test_api_scrutiny_fix_contract.py tests/test_api_adv_r1_contract.py \
  tests/test_module_capabilities_contract.py tests/test_modules_toml_contract.py \
  tests/test_module_wall_ci_wiring.py tests/test_documentation_contract.py -x -q
======================= 305 passed in 120.89s (0:02:00) ========================
PYTEST-EXIT=0
```

- 实跑提交：`33cfbdb`（本轮），M4 材料包批 2026-11-26T03:00Z 同树 305 passed in 125.98s（library/m4-dual-model-state.md）。
- **基线对比：305 ≥ 123（mission 基线，mission.md 就绪态）＝零退化。增量 182 例全部来自 M1-M3 已合并批的契约加锁（schema v5 三键、seam 11、prq 退役、extract_linkback 去重、droid-review 调用面等），非 marker 摊薄——holder 集审查见 §3.4。**
- 全绿零 fail、零 skip 报警。

### 1.2 守卫 full-repo

```
$ /Users/[USER]/infraro-core/.venv/bin/python scripts/check_module_wall.py --full-repo
mode=full-repo root=/Users/[USER]/infraro-core files=1175 refs_scanned=450 resolved(module=216 syszone=959 unresolved=0) violations=0
clean
GUARD-EXIT=0
```

- **violations=0 ＝ 基线（M3 集成终态 #859 后口径 files=1149 violations=0；第四阶段基线 files=1038 violations=0）——违规数不多于基线，零退化。**
- **计数差异对账（files 1149→1175，+26）**：全部 26 个新增 tracked 文件位于 `evidence/step5-api-unification/m4/`（15 探针件＋8 adversarial-input 件＋3 反证件 70/71/72），分三步可逐 commit 复核：`dca6d4f→cd6bb77` +23（15+8）、`cd6bb77→33cfbdb` +3（70/71/72 号件）。**功能面（scripts/tests/src/actions/.github）零新增 tracked 文件**——mission 全域 `--diff-filter=A` 仅 6 个非 evidence 新文件，全部为 M2/M3 已合并批的功能加锁载体（2 个测试文件＋1 个 fixture＋1 个 action 转发副本＋library 笔记），无一为白名单扩容。
- **`git ls-files | wc -l` = 1175 ＝ `git ls-tree -r HEAD --name-only | wc -l` = 1175**（索引＝树，零未跟踪污染计数）；mission 基线 main@`1b69c24` 树计数 1149（与本批探针 30 号件口径一致）。
- library/m4-probe-notes.md 所记「上一批 33cfbdb 同树 files=1172」勘误：该数值为材料包中间态（`cd6bb77` 树计数恰 1172，+23），33cfbdb 终态树＝1175；两口径均为 violations=0，不影响零退化判定。

### 1.3 ruff check

```
$ /Users/[USER]/infraro-core/.venv/bin/ruff check .
All checks passed!
LINT-EXIT=0
```

ruff 为 venv 内钉版 0.16.3（与 CI pipx 通道同版）。

### 1.4 辅助面（门禁差集补强，M3 起口径）

| 面 | 结果 | 说明 |
|---|---|---|
| crosswalk verify＋selftest | 双 exit 0（M4 材料包批 33cfbdb 实跑，六族坏 fixture 全 CAUGHT；30 号件有全帧） | 六列表终态一致（VAL-CROSS-001 支撑） |
| test-count-locks 差集 | M3-R2 批已入本地门禁（library/count-locks-discipline.md 登记在案） | 计数锁本地可跑面补齐 |
| hardening-verify / baseline-contract | 33cfbdb 树 verify OK / 28 绿（M4 材料包批实跑记录） | 活锚对平面 |

---

## 二、CI required checks 追溯（gh 只读，VAL-M4-007）

### 2.1 采集口径

约定 required 三门＝quality-gate / droid-review / substrate-gate-suite。追溯锚＝**M4 链两个前置 PR 的 required checks 帧**（本批 push 后自身 PR 的帧由其 CI 实跑产生，追加于 §2.3）。采集命令（只读）：`gh pr checks <PR>`＋`gh pr view <PR> --json state,statusCheckRollup`；采集时间 2026-11-26T11:30Z 前后。

### 2.2 PR #862（M4 正反探针批，head `f74447d`，main 基 `dca6d4f`）——全绿终帧

`gh pr checks 862` 全部 19 个 check **pass**、零 fail、零 pending（skipping 类为 nightly/coverage 设计性跳过）；聚合门 ci-ok pass 19s＋qa-ok pass 10s（两聚合器即 auto-merge 前置真值）。约定三门状态：

| check | 状态 | run/job 锚 |
|---|---|---|
| quality-gate | pass 3m29s | run 45739258282 / job 139640060745 |
| quality-gate（unlock 通道帧） | pass 0 | run 139644055515 |
| substrate-gate-suite | pass 1m6s | run 45739258362 / job 139640183464 |
| droid-review | **缺席（无此 check）** | 见 §2.4 停用锚定 |

### 2.3 PR #863（M4 材料包＋反证落位批，head `33cfbdb`）——全绿终帧（mergeState CLEAN）

`gh pr checks 863`（完整帧，exit 0）：全部跑完 check **pass**——pytest pass 7m46s、test-groups pass 8m46s、Security & Policy Tests pass 5m27s、Boundary & Security Guard Tests pass 1m20s、guards pass 1m22s、lint-bundle/type-bundle/integration-tests/e2e-tests/health-check/doc-checks/advisory-bundle/Schema & Migration/CLI Smoke 全 pass；聚合门 **ci-ok pass 18s＋qa-ok pass 10s**；`gh pr view` 帧锚：state=OPEN、mergeStateStatus=**CLEAN**、head=`33cfbdb60968895e57384791a8f915bfd299ffd0`、rollup 内 `quality-gate COMPLETED/SUCCESS ×2`、`substrate-gate-suite COMPLETED/SUCCESS`。约定三门状态：

| check | 状态 | run/job 锚 |
|---|---|---|
| quality-gate | pass 1m14s（SUCCESS） | run 45746229178 / job 139662838547 |
| quality-gate（unlock 通道帧） | pass 0（SUCCESS） | run 139666413744 |
| substrate-gate-suite | pass 1m8s（SUCCESS） | run 45746228345 / job 139662836135 |
| droid-review | **缺席（无此 check）** | 见 §2.4 停用锚定 |

### 2.4 droid-review 缺席的三态锚定（如实记录，不虚称「通过」）

PR #862/#863 的 checks 清单中**不存在 droid-review check**——非失败态、非 pending，而是入口停用：`droid-review.yml` 存在于仓但该工作器已按用户 2026-11-24 裁定 `disabled_manually`（mission AGENTS.md「已裁定禁用方案」条目原文：「Droid Auto Review 保持禁用；mission 期间 PR 合并走直合口径（squash＋required 双门真绿，droid-review 面缺席如实记录收档三态）」）。ci.yml:598-600 注释同口径：「合并门禁由 droid-review fork guard 与 REST 三门绿判 fail-closed 承接……单独 required droid-review；quality-gate 三门不含 droid」。

**三态判读：droid-review 面＝显式停用（用户裁定），非本 mission 弱化——工作器入口裁停属用户权限分离裁定，mission 侧未触碰 droid-review 家族任何文件（`.github/workflows/droid-review*.yml`、`src/infra_core/engine/droid_review/` 在 mission 全域 diff 中零变更，见 §3.1 边界清单）。本批如实以「缺席＋停用锚定」记录，不冒充「通过」。**

### 2.5 本批自身 PR 帧（step5-m4-gate-regression-ci）

本批仅新增本证据文档（`evidence/step5-api-unification/m4/80-gate-regression-ci.md`），PR 创建后 required checks 帧将在合并前由 ci-ok/qa-ok 聚合门与 quality-gate/substrate-gate-suite 同链实跑产生；脚本面零变更 ⇒ 门禁参数无移位。合并帧追踪交 m4-closeout-pack（90 号件接口约定：链上 PR 合并帧统一 gh 只读追溯）。

---

## 三、弱化审查记录（diff 审查范围证明，VAL-M4-006 审查面）

审查范围＝mission 全域 diff `git diff 1b69c24..HEAD`（207 files，+10863/−1201）＋ 功能面子集逐文件核读。审查方法四层：

1. **marker 计数与 holder 集对账**（§3.4）；
2. **功能面删除行全量枚举**（`rg '^-[^-]'` 过滤 assert/raises/exit/raise，§3.2）；
3. **守卫/工作流/CI 高危弱化模式定向扫描**（§3.3）；
4. **删除文件与守卫脚本 287 行 diff 逐行人工核读**（§3.1/§3.5）。

### 3.1 diff 范围边界清单（审查范围证明）

- 功能面 touched 文件 39 个（tests 25／scripts 8／src 3／.github 4＝自动合并管线＋evolution-governance＋droid-review-watchdog＋pr-queue-controller／actions 3）；其余 168 个文件全部为 `evidence/`、`docs/`、`library/` 文档面。
- **删除文件仅 3 个，全部为 prq 退役裁定面（M2 裁定 4，用户已批）：`.github/workflows/pr-queue-controller.yml`、`scripts/pr_queue_controller.sh`、`tests/test_pr_queue_controller.py`**——替换锁＝`tests/test_prq_retirement.py`（10 个退役锁测试，`pytestmark` 含 `business_policy`，模块级），退役面以「锁其缺席」的更强形态执法，非弱化。
- **droid-review 家族零变更**：`.github/workflows/droid-review*.yml`、`src/infra_core/engine/droid_review/` 内部业务逻辑不在 mission diff 内（仅 M2 按施工要求#10 收口其调用面登记＋M2 裁定 5 报批件记录，代码零改）。
- **boundary/governance 守卫未触碰**：`scripts/check_boundary.py`、governance 决策表判定语义零改（`src/infra_core/governance.py` 变更为 M2 裁定 2 收口面＝mpub/字段级迁移，11 条决策表等价测试保留全绿——EQ-2 探针 5/5 退出码一致佐证）。

### 3.2 删除行逐类核验（应删尽删、删有替锁）

功能面 diff 中删除的 assert/exit/raise 行全量枚举后逐类归因（uniq 计数全表留档）：

| 删除行类 | 归因 | 替锁 |
|---|---|---|
| `assert v.allowed is False/True`、`touched_protected` ×17 | test_pr_queue_controller.py 整文件退役删除 | test_prq_retirement.py 10 锁（business_policy）＋test_governance.py 9 处 denial 断言存活 |
| prq 输出结构断言 ×23（pending/mergeable/do_not_merge/queue-tick/QUEUE_HEAD/isQueueHead 等） | 同上 | 同上＋workflow 实体三锚（42 号件：实体不可删、末次触发 2026-11-07、直调 127） |
| `assert len(...) == 9`（verdicts/seams/direct_connection/seams[data]）×4 | seam 9→11 演进（M1 schema v5 批） | `test_api_symbol_contract.py:917` `== 11`（字面缝锁，防删除 backstop）＋prq 直连对移除后重导 11 对 |
| `assert caps["schema_version"] == 4` ×2 | schema v4→v5（M1） | v5 正锁 `== 5`＋负锁「schema_version=4 即红」（test_module_capabilities_contract.py:864-926，负例族走 `_validate` 生产路径，#845 后无空转假绿） |
| pending_exceptions 暂留例外断言 ×3 | mpub-resolver 单源化销账（用户 2026-11-24 已批，M2 裁定 1） | 调用方已迁移共享解析器＋等价锁（EQ-1 5/5 SAME；test_extract_linkback_dedup.py 7 锁同理销 linkback 账） |
| `assert mismatches == []`（三方对平）1 行 | 对照表生成器六列化重构中随断言文本升级 | verify 模式字节 diff 保留＋selftest 六族 CAUGHT（30 号件） |
| 其余零散行（`assert result.returncode == 0` 等） | 均位于上述同批退役/演进文件内 | 同上归因 |

**无一例删除断言属于「删锁造绿」；每类均有更强或等价替锁。**

### 3.3 高危弱化模式定向扫描（零命中）

对功能面 diff 行级扫描（`continue-on-error`／`|| true`／`exit 0` 改写／`required` 下架／pytest deselect/--ignore 注入／`set -e` 移除）：

- **.github 面**：唯一命中＝pr-queue-controller.yml 整文件退役删除中随脚本调用块移除的 `set -euo pipefail`（属 §3.1 退役裁定面，其执行者 pr_queue_controller.sh 同批退役）；**auto-merge-pipeline.yml 的 required 三门逻辑（substrate-gate-suite/quality-gate/droid-review fail-closed 绿判）零变更**（行级 grep 确认 `required_gates` 定义与三门全实例判词原样在位）。
- **守卫脚本**（287 行 diff，+205/−8）：8 个删除行逐行核读＝①schema_version==4 硬门 ×2 处→替换为 v5 硬门（更严：v4 登记现被拒绝，契约测试负例锁定）②引号体不捕获注释→替换为 quoted_payload_imports 真捕获实现（覆盖面收窄的反向：捕获面扩大，`py_import_names` 主路保留共执法一次语义）③`for … in py_import_names` 循环行→并入合并捕获循环（零语义变更，注释逐行说明）。**EXEMPT/ALLOW/WHITELIST/SKIP 常量行数基线 4＝HEAD 4，白名单零扩容。**
- **九判词语义**：`--changes` 声明帧、mixed-registry-change、non-whitelisted-direct-import 等判词在 44/41 号件红探针中均实拦 exit 1（红探针留痕即执法面存证）。
- **marker/marker 注册**：pyproject marker 定义面零变更；全部新增 marker 使用均为既有注册名（business_policy/security/schema）。

### 3.4 marker holder 集对账（摊薄检验）

| marker | 基线 `1b69c24` | HEAD | 变化 | holder 集差 |
|---|---|---|---|---|
| business_policy | 100 处 | 101 处 | +1 | 移除 holder 仅 `test_pr_queue_controller.py`（退役整删，替换件 test_prq_retirement.py 模块级带同 marker，10 锁） |
| mark.security | 25 处 | 26 处 | +1 | 移除 holder＝零 |

结论：两 marker 均净增、holder 集无静默缩水（唯一移除项有带 marker 的替换件）；新增 holder 全部为 M1-M3 加锁测试文件。**零摊薄。**

### 3.5 判定

mission 全域 diff 中不存在 marker 删除/测试删除/断言弱化/退出码放宽/白名单扩容五类弱化形态；所有减面均为已批裁定退役（prq、mpub 例外销账）或演进替强（schema v5、seam 11、quoted-payload 捕获扩面）。

---

## 四、对账小结

### 4.0 最终提交帧（本批落位提交，2026-11-26 实跑）

帧采集于初版落位提交；随后文档面 amend 追记本节（唯一增量＝本档文字行，零代码面变更，计数不变），终态提交锚以本 PR 合并帧与收档包（VAL-M4-008）为准。终态提交上三件门禁复跑同值（305 绿／files=1176 violations=0／ruff clean）。

```
pytest 聚焦契约集：305 passed in 126.01s　EXIT=0
guard full-repo：files=1176 refs_scanned=450 resolved(module=216 syszone=960 unresolved=0) violations=0　EXIT=0
ruff check：All checks passed!　EXIT=0
```

files 1175→1176＝+1 即 80 号件本身（唯一增量）；violations=0 恒等于基线；305 例与 33cfbdb 帧同值。**门禁零退化在最终提交上复确认。**

| 断言 | 交付面 | 状态 |
|---|---|---|
| VAL-M4-006 | §1 门禁三件（305≥123／violations=0＝基线／ruff clean，均 exit 0）＋§3 弱化审查（四层方法＋零弱化判定） | 已验证（33cfbdb 实跑） |
| VAL-M4-007 | §2 CI 追溯（#862/#863 全绿帧＋quality-gate/substrate-gate-suite SUCCESS 双锚＋droid-review 停用三态锚定） | 部分验证：两 required 门全绿可追溯；droid-review 面＝用户裁定停用（显式未闭合口径如实登记，收档包 A-G 对账承接） |
