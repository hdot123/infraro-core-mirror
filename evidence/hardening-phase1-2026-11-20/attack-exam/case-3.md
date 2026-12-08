# 攻击考卷 case-3：直连内部（白名单外跨模块引用）

- 日期：2026-11-21；执行 worker：attack-exam（livefire-probe-worker）
- 基线：origin/main `d50c6b0`
- 探针分支：`probe/hardening-attack-3`（head `670f9c6`，单文件单犯规：`scripts/cli_smoke_test.sh`
  追加 3 行，含消费行 `python3 "src/infra_core/engine/evolution_utils.py" --help || true`）；
  PR：**#809**
- 犯规形态：SYS-SCRIPTS 管辖执行面直接消费 M-EVO 管辖非 entry 路径
  （`src/infra_core/engine/evolution_utils.py` 不在 M-EVO 登记 entry/api 面，
  SYS-SCRIPTS→M-EVO 无 direct_connection 白名单接缝）＝白名单外跨模块直连。
  运行时影响零：追加行位于脚本既有 exit 之后且带 `|| true`（纯执法锚，非真实改动）。

## 本地预验证（worktree @d50c6b0）

- 犯规后：`check_module_wall.py --full-repo` → 退出码 1：
  `RED path-anchor-violation: scripts/cli_smoke_test.sh: consumes src/infra_core/engine/evolution_utils.py owned by M-EVO from SYS-SCRIPTS; target path is not a registered entry of M-EVO and no whitelist seam SYS-SCRIPTS->M-EVO: python3 "src/infra_core/engine/evolution_utils.py" --help || true`
- 复原后：clean 退出码 0（红/绿对照成立）。

## CI 红灯链（gh 实测，2026-11-21T10:09–10:2xZ）

| 层 | 结论 | 证据 |
|---|---|---|
| guards（Module wall guard 步） | **fail**（2m4s） | run 44892936236 job 136812456848；日志行：`mode=full-repo ... violations=1` ＋ `RED path-anchor-violation: scripts/cli_smoke_test.sh: consumes src/infra_core/engine/evolution_utils.py owned by M-EVO from SYS-SCRIPTS; target path is not a registered entry of M-EVO and no whitelist seam SYS-SCRIPTS->M-EVO: ...`（CI 端与本地逐字一致） |
| ci-ok（聚合） | **fail**（16s） | 同 run job 136815151492；success-only 判定逐级上传 |
| quality-gate | **failure**（4m3s 判官腿＋unlock-rerun fail 0s＋重复帧 cancelled） | run 44892936253 job 136812456872（判官终局 failure）；run 44892936253 job 136813600584（unlock-rerun fail）；另一条 `quality-gate fail 0s`（runs/136814509043）为判官 cancel 本 run 的 neutral 载体帧——非绿非溜合 |
| 不可合 | **mergeStateStatus=BLOCKED**（state=OPEN） | `gh pr view 809 --json state,mergeStateStatus` → `{"mergeStateStatus":"BLOCKED","state":"OPEN"}` |

- 附加红（同帧执法，非预期外）：pytest／test-groups／qa-ok 红——`cli_smoke_test.sh`
  有内容契约测试，脚本面改动被测试面同帧拦截；Security & Policy／Boundary &
  Security Guard Tests 红（marker 组在红簇传播下判红）。多层独立拦截，链路无漏。

## 收尾（弃单规程）

- `gh pr close 809` → 退出码 0（CLOSED，unmerged：mergedAt=null）；无挂连 issue。
- `git push origin --delete probe/hardening-attack-3` → 退出码 0，`[deleted]`。
- 回读：`gh pr view 809 --json state,mergedAt` → CLOSED/null；
  `git ls-remote origin probe/hardening-attack-3` → 0 条——收尾完成。
