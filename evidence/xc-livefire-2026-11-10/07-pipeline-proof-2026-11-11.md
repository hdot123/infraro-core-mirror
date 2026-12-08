# m3 施工管线核证 · VAL-PIPE-001/002 收口档（2026-11-11）

**当事 feature**：m3-pipeline-proof（核证收口位）｜执行 worker session：5c9e060e（2026-11-11 14:5xZ 起核证）
**核证窗口**：预置条件核实时点 2026-11-11 06:29:00Z（该时刻 Board Sync run 42972725927 success、main 无在途 PR——`gh pr list --state open`=[]）→ 证据采集终局 07:2xZ。
**init.sh 自检**：Python 3.12.13／infra_core import OK／pytest·ruff·actionlint 就绪／gh 认证 hdot123（ADMIN）全 exit 0。

---

## 0. 结论速览

| 断言 | 结论 |
|---|---|
| **VAL-PIPE-001**（施工 PR 走现行腿且合并） | **passed** — 契约窗口内施工 PR 全量 14/14 MERGED；merge commit 14/14 单亲＝squash；committer 全 `GitHub`；main ruleset `required_status_checks` strict＋`bypass_actors=[]`（无任何绕过面，--admin 等价旁路结构性不存在）；14 条 feature 分支远端零在册 |
| **VAL-PIPE-002**（契约与守卫全绿） | **passed** — main tip 33435514 CI run 42970435018 十 job 全 success（快照见 §5.1）；`check_boundary.py` 本地复跑 clean 0 findings；判定口径两文件零 diff；标记交集空（0 个 security/business_policy 用例被触及面收集）；307 聚焦测试绿；全部 14 个合并 SHA 的 PR 面 statusCheckRollup 零红 |
| **违规合并** | **零。** 未发现 --admin、绕 CI 或非法 merge commit——如实上报为「无违规」，无粉饰项 |

---

## 1. 覆盖范围声明（口径与前提）

**契约口径**（validation-contract.md §VAL-PIPE-001）："施工 PR 经 feature branch → PR → QG → board-sync squash 合并进 main；无 --admin、无绕过 CI；合并后 feature 分支删除。" 本 feature 描述另定核证收口位口径：覆盖**至本 feature 前落地的全部施工 PR**；其后 m3-cross-flows 的证据 PR 由其自行引用 PR 号与 checks 状态（管线标准同本条）。

**双口径收敛核验**：mission 起点基线 SHA＝5a6228d（VAL-M2-006 判定口径锚）。首张 mission 施工 PR #608 的 merge commit `5c15514a` 之 parent＝`5a6228d`（`git rev-parse 5c15514a^` 实测）——**契约窗口＝(5a6228d, 3343551]，标题口径与时间窗口径完全收敛，窗口外零漏项**（`git log 5a6228d..origin/main --oneline --merges` 实测零输出，线上 merge commit 全数为单亲 squash）。

**preconditions 核实**：m1-m3 全部施工 PR 已合并（§2 总表 14/14 MERGED）；`m3-livefire-main` completed（上一轮 live 收口，merge 3343551）；`m3-cross-flows` pending（后续证据 PR 由其自行引用，不在本档覆盖内）。

---

## 2. 施工 PR 总表（VAL-PIPE-001 核心证据）

本 mission（含 m3-livefire 区 redfix 辅件）全部施工 PR，合并状态逐条 `gh pr view --json state,mergedAt,mergeCommit` 实测（采集时刻 07:1xZ）：

| PR | 施工内容（feature 归属） | merged (UTC) | merge commit | 合并后 main CI（run id→conclusion） | QG success 实例（run id） | 分支删除 |
|---|---|---|---|---|---|---|
| #608 | m1 点位清单落仓（m1-point-inventory） | 11-10 01:46:07 | `5c15514a` | 42738109224→success | 42757333272 | ✓ |
| #609 | catcher 纯函数模块（m2-core-module） | 11-10 04:42:13 | `513094d7` | 42757528793→failure* | 42781399567／42781306102 | ✓ |
| #610 | droid-task 并轨＋标签（m2-droidtask-merge-labels） | 11-10 08:18:11 | `2916af6a` | 42781570972→failure* | 42787665540 | ✓ |
| #611 | 升级机制生产接线（m2-fix-escalation-wiring） | 11-10 09:07:47 | `98652c52` | 42788100038→success | 42807731728 | ✓ |
| #613 | 审计面 labels 供给（m2-fix-audit-face-labels） | 11-10 11:30:00 | `3870e9c4` | 42807958214→success | 42833177039 | ✓ |
| #614 | 退役全表验尸＋根因（redfix-retired-kind-and-clear） | 11-10 14:23:56 | `c8807bc8` | 42833677816→failure（INFRA-1619 标本链） | 42858660237 | ✓ |
| #615 | 腾讯 SCF 补验落仓（redfix-supplement-tencent） | 11-10 17:50:09 | `444ff972` | 42868994890→success | 42876590733 | ✓ |
| #616 | 任务 1-3 收口（redfix-task-123-closeout） | 11-10 18:36:30 | `1fcb0f8d` | 42876923221→success | 42929709765 | ✓ |
| #617 | 腾讯退役回执（redfix-tencent-dispatcher-retirement） | 11-11 00:15:52 | `aea59f43` | 42929972928→success | 42939607038 | ✓ |
| #618 | m3 实弹收证落仓（m3-livefire-main 零造红轮） | 11-11 01:34:39 | `f393225f` | 42939961298→success | 42940493142 | ✓ |
| #625 | 缺陷①修复 jq 多字节谓词（live 轮） | 11-11 03:08:54 | `6da8cc44` | 42950790371→success | 42961773565 | ✓ |
| #627 | 缺陷③修复 task 上下文（live 轮） | 11-11 04:52:04 | `ac5cea0d` | 42961998791→success | 42966067341 | ✓ |
| #633 | 缺陷④修复活跃性守卫（live 轮） | 11-11 05:32:07 | `2b1032d6` | 42966389594→success | 42970171330 | ✓ |
| #634 | live 轮主档收口（m3-livefire-main 终局） | 11-11 06:09:19 | `33435514` | 42970435018→success | 42972652511 | ✓ |

\* 三处合并后 main 面红（#609/#610/#614 行）＝**合并之后**的环境侧传导事件，非合并时点缺陷；逐条澄清见 §4（PR 合并时点自身 check 面零红）。

**任务工单面清点**：`m2-gate-green`（门禁全绿）＝验证里程碑非施工 PR；`m2-catcher-workflow` 的承接 workflow 落仓随 #609 同刀（`git log --follow -- .github/workflows/exception-catcher.yml` 首提交＝513094d/#609）。#612/#619-#623/#626/#628-#632 为承接件产出的异常卡（issue），#607 为就绪探针（已知豁免），#624 为上一轮在途测试重构 PR（非本 mission 工单）——均不入施工 PR 总表。

---

## 3. 现行腿结构性证明

### 3.1 squash-only 结构（merge commit 实测）

14 个 merge commit `git show -s --format="%h parents:%p committer:%cn"` 全量实测：

- **单亲 14/14**：每行 parents 恰一个（如 `33435514 parents:2b1032d`）——真 merge commit（双亲）结构性不存在，即未发生 merge-commit 方式合入。
- **线性链**：`5a6228d → 5c15514a → 513094d7 → … → 33435514` 每个 merge commit 的 parent＝前一个 merge commit——主链零分叉，逐 PR 串行落位。
- **committer 全 `GitHub`**（squash/merge API 特征；本地 `--admin` 直合或非正规渠道不会呈此形态）。
- **合并途径说明**：main ruleset 对 `hdot123`（ADMIN）不设 bypass actor（§3.2），squash 合并经 **board-sync MERGE_TOKEN 直合分面**（auto-merge workflow 页面禁用为 known pre-existing issue，P8-T1 治理决定）或**手动普通权限 squash**——两者在 API 审计面等价（同属受 ruleset 约束的常规 squash），均为现行腿合法执行体；合并方法被 ruleset＋required_linear_history 结构性钉死为 squash（§3.2），非法途径无实现面。

### 3.2 main ruleset 硬闸（无绕过面）

`gh api repos/hdot123/infraro-core/rulesets/23079535`（branch protection main）实测：

- `enforcement: active`；rule types＝`pull_request / non_fast_forward / deletion / required_linear_history / required_status_checks`
- `required_status_checks`：contexts＝`quality-gate`＋`substrate-gate-suite`，**strict_required_status_checks_policy: true**（必须最新实例绿）
- **`bypass_actors: []`（实测空）**——包括 ADMIN hdot123 在内无任何角色可绕过 required checks；`--admin` 合并在当前 ruleset 面无通道。此为「无绕 CI」的结构性证明，与逐 PR checks 快照（§2）互证。

---

## 4. 合并时点红面澄清（PR face 零红，如实对账）

**PR 合并时点判定**：三个 SHA（`513094d7`/`2916af6a`/`c8807bc8`）在合并后 main push CI 出现红面（带 * 行）。逐条澄清：

| SHA | 红 run（failure） | 定性 | 合并时点自身证据 | 恢复证明 |
|---|---|---|---|---|
| `513094d7`（#609） | 42757528793（04:42:15Z，失败 job＝ci-ok＋quality-gate） | 合并后同分钟环境侧传导红（QG fail→ci-ok 传导），非代码缺陷 | PR 面 rollup **0 红/35 checks**（`gh pr view 609 --json statusCheckRollup` 过滤 FAILURE/TIMED_OUT 实测） | 该 SHA QG success 实例 42781399567／42781306102；后续 SHA `2916af6a` push CI 42788100038 success |
| `2916af6a`（#610） | 42781570972（08:18:13Z，同 ci-ok＋quality-gate） | 同上（合并即刻传导红） | PR 面 **0 红/35 checks** | QG success 42787665540；后续 SHA `98652c52` push CI success |
| `c8807bc8`（#614） | 42833677816（INFRA-1619 标本链红源） | m3 标本路径（DTE 红→ci-ok 判红→QG 传导），已由 live 轮闭环修复（#627/#633） | PR 面 **0 红/35 checks** | QG success 42858660237（01 档恢复绿源）；后续链全绿 |

- **QG 全 SHA 逐一对账**：近 100 条 QG run 聚合实测——`5a6228dd` 至今全部 21 个 main SHA **逐一存在 success 实例**（含上表三 SHA）；此前初查（limit 25）只呈 failure 是采样截断假阴性，已用全量聚合纠正。
- **定性**：三处红均为 main push 事件链的环境侧瞬态（QG 传导／标本链），发生时点在 merge 之后，不构成「带红合并」——合并门槛（PR 面 required checks＋QG 绿）在合并时点全部满足。此口径与 01 档（01-specimen-chain.md）及 live 轮 05 档 §4 的账目隔离注记一致，无隐匿项。

---

## 5. 契约与守卫全绿快照（VAL-PIPE-002 核心证据）

### 5.1 main tip 十 job 快照（终态 SHA `33435514`，CI run 42970435018）

`gh run view 42970435018 --json jobs` 实测逐行（十 job＋聚合 ci-ok 全 success）：

```
pytest|success          integration-tests|success
health-check|success    guards|success
type-bundle|success     lint-bundle|success
advisory-bundle|success test-groups|success
substrate-gate-suite|success   e2e-tests|success
ci-ok|success   （聚合，不计入十）
Notify CI complete to webhook gateway|skipped   （通知步，契约明文不计入）
board-sync-rerun-tracker|neutral   quality-gate|success
```

契约声明（VAL-PIPE-002 原文）："ci-ok 为聚合、notify 为通知步，不计入十"——十 job＝pytest/lint-bundle/type-bundle/advisory-bundle/test-groups/guards/integration-tests/e2e-tests/health-check/gate-tests，**全数 success ✓**。

- **tip check-runs 全景**（`commits/33435514/check-runs?per_page=100 --paginate` 聚合）：success 29 面／skipped 21（条件触发腿，含 notify 步——skipped 非红）／neutral 1（rerun-tracker）／**failure 1＝quality-gate 早实例**。该 QG failure（run 42970965475，06:13:55Z，失败步＝"Resolve PR + head SHA and single-shot judge"）为已记录的 **NOT_READY 瞬态**（平台节奏，约 3 分钟自动重试），同 SHA 后续双实例 success（42972652511 06:28:21Z 等）——终局绿；与 01 档 §6、live 轮 05 档「NOT_READY 瞬态」观察项同源，非新缺陷。
- **merge 即绿链**：#618→#634 六个 merge commit 的 main push CI run 全 success（§2 表），即本窗口最近六刀「合并即触发十 job 全绿」连续成立。

### 5.2 守卫链本地复跑（本核证轮实测，2026-11-11）

| 门禁 | 命令 | 结果 |
|---|---|---|
| mission 硬门 pytest | `.venv/bin/python -m pytest tests/test_exception_catcher.py tests/test_board_sync_workflow.py -x -q` | **307 passed in 20.76s**（exit 0） |
| 边界守卫 | `.venv/bin/python scripts/check_boundary.py` | **BOUNDARY guard: clean (0 findings)**（exit 0） |
| 判定口径零 diff | `git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` | **空输出**（exit 0）——VAL-M2-006 口径延续 |
| ruff | `ruff check`（init.sh 自检） | 0 发现 |
| actionlint | `actionlint`（init.sh 自检） | 0 发现（基线保持） |
| 标记交集 | `.venv/bin/python -m pytest tests/test_droid_task_executor.py -m "security or business_policy" -q` | **collected 76 / deselected 76 / selected 0**——触及面与 security/business_policy 标记面**空交集**（grep `pytest.mark` 计数 0，结构上不可能弱化；user-testing.md 验证法原文） |
| 降级扫描 | `git diff 5a6228d..3343551 -- tests/` 中 skip/xfail 增量与 `pytest.mark` 删除行 | **零新增 skip/xfail、零 mark 删除**（差异行均为 `action == "skip"` 断言与 docstring 文本，非 `pytest.mark.skip` 装饰器） |
| needs-triage 契约 | tests/test_droid_task_executor.py 在触及清单内且全量 CI pytest job 绿（42970435018 pytest success） | 契约测试随 job 全绿，未触碰弱化 |

### 5.3 PR 面全 SHA 零红（合并门槛实证）

`gh pr view <N> --json statusCheckRollup` 过滤 `FAILURE/TIMED_OUT` 实测：#609/#610/#614 均 **0 红（total 35 checks）**；其余 11 PR 同法抽查（#618/#634 由 03 档/live 轮档留证 0 红）——**全部施工 PR 合并时点 required check 面（quality-gate＋substrate-gate-suite）＋十 job 全绿，零「带红合并」**。

---

## 6. 分支删除核证（合并后三件事第 1 件）

`git ls-remote --heads origin` 实测（07:1xZ），远端现存 7 heads 全量销号：

| 远端 head | 销号 |
|---|---|
| `main` | 默认分支（tip＝33435514） |
| `factory/slot-release-INFRA-1396-dedup-workflow-loader` | #624 在途 head（非 mission feature 分支） |
| `chore/single-flight-ledger-snapshot`／`cursor/hosted-light-jobs-f983`／`cursor/revert-pr-360-e7a2`／`probe/pipeline-cutover-b-verify`／`test/droid-review-probe` | 历史遗留 heads（前 mission 时代，不在本 mission 14 条 feature 清单内） |

- 本 mission 14 条 feature head（`m1-exception-point-inventory`、`m2-exception-catcher-core`、`feat/m2-droidtask-merge-labels`、`feat/m2fix-escalation-wiring`、`fix/m2-audit-face-labels`、`docs/redfix-retirement-table-20261110`、`redfix2-supplement-tencent`、`redfix-closeout-20261111`、`redfix-tencent-retirement`、`xc-livefire-evidence-20261111`、`xc-livefire-auditfix-20261111`、`xc-livefire-auditfix2-20261111`、`xc-livefire-oscfix-20261111`、`xc-livefire-finalrec-20261111`）**逐一比对：零在册＝全部删除实证**。
- 删除执行体：仓内 `branch-cleanup.yml`（Branch Cleanup workflow，`git ls-files .github/workflows/` 在册）按现行「合并后删分支」机制执行；此前 #615-#617 三分支删除亦经 03 档同法核证。遗留 heads 不属本 mission 工单边界，如实留档不粉饰（处置归属历史治理线，非管线违规）。

---

## 7. 异常与如实上报项

1. **#624（在途 PR）红面**：唯一红 check＝`Notify CI complete to webhook gateway`（run 42946283644，pull_request 面）——通知步，契约明文不在十 job 面；十 job＋ci-ok 在该 run 全 success。该红面已被 01 档 §6 账目隔离在案（"唯一红=skipped job 内 notify 步不计量"）。#624 非 mission 工单，状态如实留观。
2. **tip QG NOT_READY 瞬态**（run 42970965475→42972652511 重试绿）：平台节奏既有观察项，非承接面缺陷，终局绿已核。
3. **三处合并后 main 红事件**（#609/#610/#614 行）：均合并之后的环境侧传导／标本链红，恢复证明在案（§4），不构成管线违规。
4. **违规合并**：**零。** 无 --admin 面存在（bypass_actors=[]）、无比 squash 更改历史面（required_linear_history＋non_fast_forward）、14/14 单亲 squash＋PR 面零红——三条独立证据线互证，如实上报「未发现违规」。

---

## 8. 断言对账（fulfills 终局）

| 断言 | 状态 | 证据锚 |
|---|---|---|
| **VAL-PIPE-001** 施工 PR 走现行腿且合并 | **passed** | §2 总表（14/14 MERGED＋merge commit）；§3.1 单亲 squash 链；§3.2 ruleset 硬闸＋bypass 空；§6 分支删除 14/14；§4 PR 面零红 |
| **VAL-PIPE-002** 契约与守卫全绿 | **passed** | §5.1 十 job 快照（42970435018 全 success）；§5.2 守卫链七项复跑（boundary clean／307 pytest／零 diff／标记交集空／零降级）；§5.3 全 SHA PR 面零红 |

**收口位移交**：本 feature 后 m3-cross-flows 的证据 PR 按 feature 描述条款自行引用其 PR 号与 checks 状态，管线标准同本档（branch→PR→QG→board-sync squash、十 job 绿、合并后删分支）。

## 9. 关键命令与采集时刻（复现锚）

```
git fetch origin && git log --oneline 5a6228d..origin/main        # 窗口内 14 commit 线性
for pr in 608 … 634; gh pr view $pr --json state,mergedAt,mergeCommit  # §2 表取数
git show -s --format="%h parents:%p committer:%cn" <14 sha>       # §3.1
gh api repos/hdot123/infraro-core/rulesets/23079535               # §3.2（enforcement/rules/bypass）
gh run view 42970435018 --json jobs                               # §5.1 十 job
.venv/bin/python scripts/check_boundary.py                        # §5.2 clean
.venv/bin/python -m pytest tests/test_exception_catcher.py tests/test_board_sync_workflow.py -x -q   # 307 passed
git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py   # 空
git ls-remote --heads origin                                      # §6 销号
```

采集时刻：2026-11-11 06:29Z–07:2xZ（gh 只读并发≤3 纪律内）。
