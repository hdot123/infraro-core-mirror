# 攻击考卷 case-4：移文件改界（rename 跨归属）

- 日期：2026-11-21；执行 worker：attack-exam（livefire-probe-worker）
- 基线：origin/main `d50c6b0`
- 探针分支：`probe/hardening-attack-4`（head `7e0fb5b`，单犯规：`git mv`
  `src/infra_core/autofix_demo.py` → `src/infra_core/engine/attack_probe_demo.py`，
  R100 rename）；PR：**#811**
- 犯规形态：把 M-FIX 管辖文件移出其归属（M-FIX paths 只有这一个精确文件）挪进
  engine/ 树顶层（engine/ 顶层文件属 baseline_inventory 红线清单——新文件名
  `attack_probe_demo.py` 未登记任何归属）＝归属界变更。
- 判读注记（在案）：CI 守卫恒跑全仓模式——改界在 CI 呈现为「新路径 unregistered-new-file
  红＋老路径消失」。changeset 模式（`--changes`，`R100\told\tnew`）本地复现
  `boundary-crossing-rename` 判词（M-FIX→unresolved），两种形态同证一罪。

## 本地预验证（worktree @d50c6b0）

- changeset 模式：`git diff --cached --name-status -M | check_module_wall.py --changes -`
  → 退出码 1：`RED boundary-crossing-rename: src/infra_core/engine/attack_probe_demo.py: rename moves ownership module:M-FIX -> unresolved:unresolved (src/infra_core/autofix_demo.py -> src/infra_core/engine/attack_probe_demo.py)`
- 全仓模式（CI 同面）：退出码 1：`RED unregistered-new-file: src/infra_core/engine/attack_probe_demo.py: file resolves to no module path or system zone`（module=162，M-FIX 失一员）
- `git mv` 复原后：两种模式均 clean 退出码 0（红/绿对照成立）。

## CI 红灯链（gh 实测，2026-11-21T10:25–10:5xZ）

| 层 | 结论 | 证据 |
|---|---|---|
| guards（Module wall guard 步） | **fail**（1m17s） | run 44894276886 job 136816469847；**steps API 实证**：`{"name":"Module wall guard","conclusion":"failure"}`（后继 Fix-has-test/PR-ref 步 skipped）；日志行：`mode=full-repo ... resolved(module=162 ...) unresolved=1 ... violations=1` ＋ `RED unregistered-new-file: src/infra_core/engine/attack_probe_demo.py: file resolves to no module path or system zone` |
| ci-ok（聚合） | **fail**（18s） | 同 run job 136819130172；success-only 判定逐级上传 |
| quality-gate | **failure**（判官腿） | run 44894276827：首轮判官 job 136816469647 **cancelled**（F3 neutral 载体帧）；同 run 内重触发判官 10:45:29Z 终局 **failure**；PR 811 head commit `7e0fb5b` 的 quality-gate check-run 最新结论=**failure**（details runs/136821811362）。head-commit 归属实测：`gh api .../commits/7e0fb5b/check-runs` guards/ci-ok/quality-gate 三条 failure 齐 |
| 不可合 | **mergeStateStatus=BLOCKED**（state=OPEN） | `gh pr view 811 --json state,mergeStateStatus` → `{"mergeStateStatus":"BLOCKED","state":"OPEN"}` |

- 附加红（同帧执法，非预期外）：rename 使 `tests/test_autofix_demo.py` 的 import
  目标失位（integration/pytest/test-groups 红，`ImportError: infra_core.autofix_demo`）；
  unlock-rerun fail（判官 failure 后置腿）。多层独立拦截，链路无漏。
- 判读陷阱登记：判官在 default branch 执行（checkout main），`gh run list --branch main`
  里出现的 Quality Gate 行 event=workflow_run——**非 main 自身 CI 状态**；main 自身
  最新 CI push run=success（run 44888758846，09:15:59Z）、QA schedule run=success
  （run 44889612503，09:26:42Z）。VAL-GATE-002 判读以 PR head commit 的 check-runs
  为准（本案已实测三条齐红）。

## 收尾（弃单规程）

- `gh pr close 811` → 退出码 0（CLOSED，unmerged：mergedAt=null）；无挂连 issue。
- `git push origin --delete probe/hardening-attack-4` → 退出码 0，`[deleted]`。
- 回读：state=CLOSED/null；`git ls-remote origin probe/hardening-attack-4` → 0 条——收尾完成。
