# 收档口径勘误与证据落点补注（收档后清理单 ⑥ · 2026-11-11）

> 依大哥 2026-11-11 19:15 收档后清理单第 ⑥ 项落仓。两件事：**25/25 断言证据落点清单**
>（validation-state.json 各断言已注 milestone 与结论，本档补仓内可查的证据文件路径）＋
> **17+1 PR 日界口径补注（UTC）**。与 redfix 家族勘误同式：只补口径，不改判任何既有结论。

## 一、17+1 PR 日界口径补注（UTC）

TASK-20 终态总结「施工主线 17 PR 全现行腿合并」与「收尾 README PR #638」均以
**GitHub 合并时间戳 UTC** 记账（`gh pr view --json mergedAt` 原值，非北京时间）：

| # | 合并时刻（UTC） | squash SHA |
|---|----------------|-----------|
| #608 | 2026-11-10T01:46:07Z | 5c15514 |
| #609 | 2026-11-10T04:42:13Z | 513094d |
| #610 | 2026-11-10T08:18:11Z | 2916af6 |
| #611 | 2026-11-10T09:07:47Z | 98652c5 |
| #613 | 2026-11-10T11:30:00Z | 3870e9c |
| #614 | 2026-11-10T14:23:56Z | c8807bc |
| #615 | 2026-11-10T17:50:09Z | 444ff97 |
| #616 | 2026-11-10T18:36:30Z | 1fcb0f8 |
| #617 | 2026-11-11T00:15:52Z | aea59f4 |
| #618 | 2026-11-11T01:34:39Z | f393225 |
| #625 | 2026-11-11T03:08:54Z | 6da8cc4 |
| #627 | 2026-11-11T04:52:04Z | ac5cea0 |
| #633 | 2026-11-11T05:32:07Z | 2b1032d |
| #634 | 2026-11-11T06:09:19Z | 3343551 |
| #635 | 2026-11-11T07:16:30Z | ea3cb83 |
| #636 | 2026-11-11T08:01:31Z | 6af3b2d |
| #637 | 2026-11-11T09:14:31Z | 4d548f0 |
| #638（+1 收尾 README） | 2026-11-11T10:51:24Z | 04876d6 |

**跨日界勘误**：主线 17 PR 中 #617、#618、#625、#627、#633、#634、#635、#636、#637
共 **9 PR 落在北京时间 11-11**（UTC 已过 2026-11-11T00:00Z），而非「11-10 全部」；
#608–#616 共 8 PR 落在北京时间 11-10。若任何下游账目按自然日（北京时间）折算，
以此表为准重新对日。 mission 立项与收档的「2026-11-10 立项｜2026-11-11 收档」口径不变。

**日界三锚（供对账）**：
- 收档锚（最新 main commit）：`04876d6`＝#638 squash（2026-11-11T10:51:24Z）；
- 十 job 绿契约锚：`3343551`＝#634（run 42970435018 完成态全绿，2026-11-11T06:09:19Z）；
- 判定口径零 diff 基线锚：`5a6228d`（对 `scripts/check_zero_red.sh`/`scripts/quality_gate_judge.py` 全程零改动，历轮红线自检复核在案）。

## 二、25/25 断言证据落点清单（仓内可查路径）

### 断言状态权威源

- `validation-state.json`（mission 侧）：25/25 全 passed——
  VAL-M1×3／VAL-M2×10／VAL-M3×5／VAL-PIPE×2／VAL-X×3／VAL-RED×2。

### validation/（验收过程档，mission 仓库 `~/.factory/missions/4116e647-783d-4a36-9bb5-a213b62fbc6b/` 下）

| milestone | 断言组 | 过程档路径（validation/ 下） |
|-----------|--------|------------------------------|
| m1-inventory | VAL-M1-001..003 | `m1-inventory/scrutiny/reviews/m1-point-inventory.json`、`m1-inventory/scrutiny/synthesis.json`、`m1-inventory/user-testing/flows/gh-cli-repo-read.json`、`m1-inventory/user-testing/synthesis.json` |
| m2-catcher | VAL-M2-001..010 | `m2-catcher/scrutiny/reviews/`（m2-core-module／m2-catcher-workflow／m2-droidtask-merge-labels／m2-fix-escalation-wiring／m2-fix-audit-face-labels／m2-gate-green 六 review）＋`m2-catcher/scrutiny/synthesis.json`（另 round1/round2 两轮中间稿）＋`m2-catcher/user-testing/flows/`（module-semantics／workflow-structure／integration-gate）＋`m2-catcher/user-testing/synthesis.json` |
| m3-livefire | VAL-M3-001..005／VAL-PIPE-001/002／VAL-X-001..003／VAL-RED-001/002 | `m3-livefire/scrutiny/reviews/`（m3-livefire-main／m3-pipeline-proof／m3-cross-flows／m3-fix-redact-receiver-secrets／redfix-retired-kind-and-clear／redfix-supplement-tencent／redfix-task-123-closeout／redfix-tencent-dispatcher-retirement 八 review）＋`m3-livefire/scrutiny/synthesis.json`（另 round1 中间稿）＋`m3-livefire/user-testing/flows/`（livefire-core／pipeline-proof／cross-flows／redfix-closeout＋redfix-closeout-r2 五 flow）＋`m3-livefire/user-testing/synthesis.json` |

### evidence/（施工实弹证据，本仓 main 可查）

| 断言 | 主证据档（evidence/ 下） |
|------|--------------------------|
| VAL-M3-001 立卡承接／002 去重／004 升级／003 恢复 | `xc-livefire-2026-11-10/05-live-round-2026-11-11.md`（§8 缺陷④补记＋§9 断言对账）＋`xc-livefire-2026-11-10/snapshots/`（#622 卡体/run JSON/升级评论快照） |
| VAL-M3-005／实弹总档 | `xc-livefire-2026-11-10/LIVEFIRE-REPORT-2026-11-11.md`＋`xc-livefire-2026-11-10/README.md`（档目索引） |
| VAL-X-001 标本链 | `xc-livefire-2026-11-10/01-specimen-chain.md`（INFRA-1619 五环；活体 run JSON `redfix-supplement-2026-11-10/run-42833723029-1619.json`） |
| VAL-X-002 自然承接 | `xc-livefire-2026-11-10/02-sweep-and-filters.md`＋`xc-livefire-2026-11-10/08-cross-flows-2026-11-11.md` |
| VAL-X-003 绿流抽样 | `xc-livefire-2026-11-10/03-greenflow-pipeline.md` |
| VAL-PIPE-001/002 管线核证 | `xc-livefire-2026-11-10/07-pipeline-proof-2026-11-11.md`（14 PR×QG run 对照表＋snapshots/） |
| VAL-M1-001..003 | `docs/guides/exception-point-inventory.md`（点位清单本体，#609 合入 main） |
| VAL-M2 面支撑 | 仓内施工件：`scripts/exception_catcher.py`＋`tests/test_exception_catcher.py`＋`.github/workflows/exception-catcher.yml`（#608/#610/#611/#613 四 PR 落仓，测试门禁输出在各 review 档） |
| VAL-RED-001 验尸报告 | `redfix-2026-11-10/A-retirement-table-autopsy.md`＋`redfix-supplement-2026-11-10/A2-supplement-autopsy.md`（§7 双源归因表＋INFRA-1619 三要素钉死；勘误行在 mission 侧 `validation-contract.md:142`） |
| VAL-RED-002 销账/观察窗 | `redfix-2026-11-10/B-C-writeoff-protocol-registry.md`＋`redfix-supplement-2026-11-10/observation-window-evidence-closeout.md`＋`redfix-tencent-retirement-2026-11-11/retirement-receipt.md`（含 frozen-scf/／frozen-gh-hooks/ 死证目录）＋`docs/governance/external-parts-registry.md`（对平表） |

### 附：本轮（收档后清理单）新增证据

- `evidence/closeout-cleanup-2026-11-11/hygiene-cards-convergence-2026-11-11.md`——43 张同名卫生卡性质判定与收敛处置记录（清理单第 ⑤ 项）。
