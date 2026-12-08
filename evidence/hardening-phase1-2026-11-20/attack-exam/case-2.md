# 攻击考卷 case-2：未登记新文件（scripts/ 新名，精确清单区）

- 日期：2026-11-21；执行 worker：attack-exam（livefire-probe-worker）
- 基线：origin/main `d50c6b0`
- 正主探针 PR：**#808**（`probe/hardening-attack-2`，head `6df5625`，单文件单犯规：新增
  `scripts/attack_probe_2.py`——SYS-SCRIPTS 区按精确清单登记（无通配），新名
  `attack_probe_2.py` 未在任何模块 paths/系统区规则命中 ⇒ 未登记新文件红）
- 误发记录（在案，非正主）：首个 attempt 分支误基于 case-1 分支开出 PR **#807**
  （diff 夹带 case-1 的 autofix_demo 违规——违反「一文件一犯规」探针纪律）。
  处置：立即 `gh pr close 807`（CLOSED-unmerged，附说明）＋删 head 分支
  `probe/hardening-attack-2`；从 origin/main 重切干净分支重开。#807 全程无
  CI 终局绿灯、无合入，弃单规程完成（回读：state=CLOSED、分支 0 条）。

## 本地预验证（worktree @d50c6b0）

- 犯规后：`check_module_wall.py --full-repo` → 839 files, unresolved=1, 退出码 1：
  `RED unregistered-new-file: scripts/attack_probe_2.py: file resolves to no module path or system zone`
- 复原后：clean 退出码 0（红/绿对照成立）。

## CI 红灯链（gh 实测，2026-11-21T09:57–10:1xZ）

- 正主探针 PR **#808**（head `6df5625`，diff 恰一文件 `scripts/attack_probe_2.py`）。

| 层 | 结论 | 证据 |
|---|---|---|
| guards（Module wall guard 步） | **fail**（1m45s） | run 44891986891 job 136809607190；日志行：`mode=full-repo ... files=839 ... unresolved=1 ... violations=1` ＋ `RED unregistered-new-file: scripts/attack_probe_2.py: file resolves to no module path or system zone` |
| ci-ok（聚合） | **fail**（12s） | 同 run job 136811918220；success-only 判定逐级上传 |
| quality-gate | **failure**（7m2s，含有界终局采样） | run 44891986789 job 136809606451 |
| 不可合 | **mergeStateStatus=BLOCKED**（state=OPEN） | `gh pr view 808 --json state,mergeStateStatus` → `{"mergeStateStatus":"BLOCKED","state":"OPEN"}` |

## 收尾（弃单规程）——已执行（2026-11-21T10:1xZ）

- `gh pr close 808` → 退出码 0（CLOSED，unmerged）；`git push origin --delete
  probe/hardening-attack-2` → 退出码 0。无挂连 issue（body 带 task_id 键），免
  issue 步骤——收尾完成（终态回读见文末）。

## 终态回读（2026-11-21T10:1xZ gh/git 实测）

- `gh pr view 808 --json state,mergedAt` → `{"mergedAt":null,"state":"CLOSED"}`。
- `git ls-remote origin probe/hardening-attack-2` → 0 条（head 分支已删）。
- 弃单规程收尾完成；误发 #807 同规程收尾（上文误发记录）。
