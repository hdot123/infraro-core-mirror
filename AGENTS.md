# infraro-core — agent briefing

Python **3.12** (`requires-python == 3.12.*`). Dev setup: `pip install -e ".[dev]"`. Import package: `infra_core`. Layering and delivery boundaries: [`docs/architecture.md`](docs/architecture.md).

## PR→main 流水线根治（整体替换）

**方案唯一入口：** [`docs/guides/pr-pipeline-cutover-FINAL-PLAN.md`](docs/guides/pr-pipeline-cutover-FINAL-PLAN.md)  
证据与对抗材料：`evidence/pipeline-adversarial-2026-10-25/`（含同文副本 `FINAL-PLAN.md`）。

**`max_inflight_prs`（目标已落地）：** [`docs/guides/evolution-inflight-pr-cap.md`](docs/guides/evolution-inflight-pr-cap.md)（满帽禁 Issue→PR、Issue 照铸；空位放行在 droid-task；≠ FIFO）。

## doc-lane 分流（2026-11-20 闸1 裁定；合并腿语义 F4 落地）

- **白名单口径**：根目录 `*.md`＋`docs/**/*.md`＋`evidence/**/*.md`，其余一律出局。lane 判定只看 PR diff 文件清单（机器判定，不看标签/标题/分支名）；单源= `scripts/check_doc_lane.py`，board-sync 侧自包含复刻 `scripts/board_sync_parse.py::is_whitelisted`（两处 AST 同步锁在 `tests/test_board_sync_workflow.py::TestDocLaneMergeSkip`）。
- **fail-closed**：diff 为空、文件清单取不到、重命名跨界（任一端出白名单）→ 一律回全流程；清单缺席/空 ≠ docs-only（#523 教训）。
- **人工合入 only**：lane PR 由全部自动合并腿显式跳过（`should_auto_merge` files 谓词＋`queue_guard_merge_verdict` 的 `LANE` 判词，覆盖 R2② 直合／tick 定向直合／queue-guard 销账／selfheal-bootstrap writeoff 四消费面；老管线 `classify_pr` 的 `is_lane_pr` 判 `pending` 同语义，双载体字节同步）。lane PR 自动挂 `documentation` label——仅可见性，判定禁止消费 label。
- **QG 判官 neutral/cancelled 承载面**：F3 后非终态帧等待耗尽＝neutral（wr 腿 Checks API 真值／PR 腿 cancel 本 run 落 cancelled），非红非绿；board-sync/老管线合并判定只认 `success`，neutral/cancelled 天然不溜合（三态矩阵测试锁定）。

## Conventions

- Prefer minimal, task-scoped diffs; do not commit gitignored memory-hook runtime artifacts (`memory/`, `INDEX.md`, `NOW.md`, `project-map/`, etc.).
- Run `ruff check` / `ruff format` on touched Python (see `pyproject.toml`).
- Do not weaken boundary or governance guards (`scripts/check_boundary.py`, tests marked `security` / `business_policy`).

## PR abandonment triad (CLOSED, not merged)

- Closing a PR in the same turn requires: (1) close or suppress the linked Linear/GitHub issue, and (2) delete the head branch **or** register it in `src/infra_core/shell/branch_cleanup_retired.txt` (keep `actions/branch-cleanup/branch_cleanup_retired.txt` in sync) and ensure Branch Cleanup can remove it. Do not close with comments like "issue unaffected" / "branch retained".
- Batch abandon checklist: close PR → close/suppress issues → retire entry (or delete head) → confirm remote head is gone. Missing a step means unfinished.
- Distinct from post-merge hygiene: MERGED paths must verify `state==MERGED` before delete; this section is only for owner-abandoned CLOSED-unmerged work.

<!-- MEMORY_HOOK_BEGIN -->
## Memory Hook (optional)

If your **personal** Factory CLI setup includes memory-hook, it may inject extra guidance here. That is optional—not a repo hard dependency; teammates and CI do not need a specific path under `~/.factory/` to build or test this project.
<!-- MEMORY_HOOK_END -->

## Testing

- Focused changes: run only the tests you touched, e.g.
  `pytest tests/<module>_test.py -x -q` (replace with the real file under `tests/`).
- Full gate: do **not** run the full suite locally. The full/nightly gate runs in
  CI·QA (GitHub Actions on the project's self-hosted runners). This is an
  intentional narrow departure from the docs' default "run full gate locally
  before broad refactors"—narrow reason: the full suite already runs in CI·QA.
- Before completing work, run the focused tests for the changed module and
  report the output. If no focused test exists, state that explicitly.
- Add a regression test for every bug fix when practical.
- Do not start long-running full-suite runs on this machine.
