# 03 · 绿流抽样与管线核证（VAL-X-003＋VAL-PIPE 素材档）

**抽样口径**：VAL-X-003 要求 ≥2 个在途/新 PR 无回归——本窗口无在途 PR（`gh pr list --state open` = []），取**最近三个已合并 PR**（#615/#616/#617，11-10 17:50Z–11-11 00:15Z 窗口，恰为承接件 observe 运行期内合并）作为抽样面；另补 m2 施工 PR 管线全量核证（VAL-PIPE 素材）。

## 1. 抽样 3 PR（绿流无扰）

| PR | 分支 | 合并时刻（UTC） | squash commit | QG 面红 | board-sync 合并 |
|---|---|---|---|---|---|
| #615 | redfix2-supplement-tencent | 2026-11-10T17:50:09Z | 444ff97 | [] | ✓ MERGED |
| #616 | redfix-closeout-20261111 | 2026-11-10T18:36:30Z | 1fcb0f8 | [] | ✓ MERGED |
| #617 | redfix-tencent-retirement | 2026-11-11T00:15:52Z | aea59f4 | [] | ✓ MERGED |

- 取数命令：`gh pr view <N> --json state,mergedAt,mergeCommit,statusCheckRollup`（statusCheckRollup 过滤 failure/timed_out = []，三 PR 同法）。
- **无回归判定**：三 PR 的 QG/check 面、board-sync squash 合并全部正常；期间承接件 observe 运行 60+ 次全 success（零干扰面）。PR face 红被正确 skip（02 档 §4 16:51 实测）——承接件不干扰 PR 流。

## 2. 合并后分支清理（现行腿收口）

```
$ git ls-remote --heads origin | grep -E 'redfix2-supplement|redfix-closeout|redfix-tencent'
（零命中，exit 1）——三 feature 分支远端全删 ✓
```

## 3. m2 施工 PR 管线（VAL-PIPE 素材）

| PR | merge commit | merged (UTC) | 腿 |
|---|---|---|---|
| #608 | （m1 清单） | 2026-11-10（早于 #609） | branch→PR→QG→board-sync squash |
| #609 | 513094d | 2026-11-10T04:42:13Z | 同上 |
| #610 | 2916af6 | 2026-11-10T08:18:11Z | 同上 |
| #611 | 98652c5 | 2026-11-10T09:07:47Z | 同上 |

- 全部 MERGED（`gh pr view --json state,mergeCommit` 本轮实测）；无 --admin（squash-only＋个人裁定纪律）；契约守卫（needs-triage 契约/security/business_policy 标记测试）未触碰——catcher 三件（模块/测试/workflow）自 1fcb0f8（#616）起零改动（`git diff 1fcb0f8..origin/main -- scripts/exception_catcher.py tests/test_exception_catcher.py .github/workflows/exception-catcher.yml` = 空）。
- m3 本轮零施工 PR（纯收证轮）；后续证据提交 PR 的管线证据由该 PR 自身 checks 提供（详见 m3-pipeline-proof 收口位口径）。

## 4. main 终态与证据落仓清单（VAL-M3-005）

- **main tip**：aea59f4（PR #617 merge commit），check-runs 36 面全 success（`gh api …/commits/aea59f4/check-runs?per_page=100`，红面 []）；近期 main 面 run（CI/BS/QG/catcher）全绿——**造红零发生＋既有红全自愈，main 终态绿 ✓**。
- **零 diff 双实测**：`git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` = 空输出（标本口径，01 档 §5 贴证）。
- **本目录新增文件**（本轮，全部自洽可读、关键结论直落档内）：
  - `LIVEFIRE-REPORT-2026-11-11.md`（主报告：断言对账＋就绪态修正＋返回路径）
  - `01-specimen-chain.md`（VAL-X-001 四环活体）
  - `02-sweep-and-filters.md`（对账/过滤/去重恢复升级素材）
  - `03-greenflow-pipeline.md`（本档）
  - `scripts/local_replay.py`（纯函数复现脚本，环1-5 一键重演）
  - `snapshots/specimen-run-42833723029.json`（红源 run＋jobs 快照）
  - `snapshots/main-red-ledger-2026-11-10.json`（24h 红清单）
  - `snapshots/tip-checkruns-aea59f4.json`（终态 36 面清单）
- 提交走现行腿 PR（body 带 `task_id=frontdoor-<slot>` 键——`board_sync_parse.py:110` 正则 `task_id=(?:gh-\d+-\d+|frontdoor-[\w-]+)`，#617 body `task_id=frontdoor-redfix4` 实测合法形态）。
