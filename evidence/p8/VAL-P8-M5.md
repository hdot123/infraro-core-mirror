# VAL-P8-M5 · 执行器 GITHUB_TOKEN 收只读（兜底过权消除 + branch-cleanup 同型轻例）

**病单**：M5 执行器 GITHUB_TOKEN 写权是注释自认的「兜底过权」——execute job 声明
contents/issues write，注释自述实际不承担写操作、仅防漏带凭证时静默 403——即把
凭证卫生失效设计成不报警。与前门「GITHUB_TOKEN 恒只读」的同仓口径不一致。
branch-cleanup 有同型较轻一例（低项：cleanup job 的 GITHUB_TOKEN write 无消费面）。

**修法**：

1. **droid-task.yml execute job**（主例）：`permissions: {contents: write, issues:
   write}` → `{contents: read, issues: read}`（顶层本就 read 基线）。「兜底过权」
   注释同步重写为收权语义（凭证卫生失效将真实红灯，不静默兜底）。
2. **branch-cleanup.yml cleanup job**（同批轻例）：`{contents: write, issues: write,
   pull-requests: read}` → 全 read。实权写面（composite action 的
   `secrets.DISPATCH_TOKEN` input）原样保留——收的是 GITHUB_TOKEN 过权，不是
   PAT 写路径。

**直合腿不受影响证明**（「直合腿所需凭证走既有 token 分面不受影响」核验）：
- execute job 全部写面逐一清点（rg + 逐 step 复核，2026-11-07）：
  - `Checkout executor host repo (self)` / `Checkout target repo`：
    `token: secrets.DISPATCH_TOKEN`——非 GITHUB_TOKEN。
  - droid push：`gh auth git-credential` helper，`GH_TOKEN=secrets.DISPATCH_TOKEN`
    （Execute droid env）——非 GITHUB_TOKEN。
  - 失败兜底建 Issue：`GH_TOKEN: secrets.DISPATCH_TOKEN`（Failure fallback env）
    ——非 GITHUB_TOKEN。
  - Pre-flight 两闸 / Budget record：LINEAR_API_KEY / DISPATCH_TOKEN / 无密钥。
  - 结论：execute job 内 **GITHUB_TOKEN 零消费面**，收只读后无任何步骤行为变化；
    board-sync 直合腿的凭证是 BOARD_TOKEN（board-sync.yml 面，本批零触碰）——
    直合腿完全不在本收窄半径内。
- branch-cleanup cleanup job 写面：composite action 内部经 `dispatch-token` input
  执行（action.yml `secrets.DISPATCH_TOKEN` 传入）——GITHUB_TOKEN 同样零消费面。

**过权消除语义**：收权前，若某步漏带显式凭证（写了 `${{ github.token }}` 或依赖
默认注入），403 被 write 权静默兜住——缺陷不可见。收权后，同一缺陷变成真实红灯
（403），与「凭证卫生失效应报警」同相。这是把兜底过权换成可观测失配的治理面，
非行为面变更。

**测试锚**（TDD 先红后绿）：
- `tests/test_droid_task_executor.py::TestDryRunPrerequisites::test_execute_job_github_token_contents_read_only`
  （contents: read，附 P8-M5 理由 docstring）
- `tests/test_droid_task_executor.py::TestDryRunPrerequisites::test_execute_job_github_token_issues_read_only`
- `tests/test_inflight_cap_gate.py::TestP8M5BranchCleanupTokenReadOnly::test_cleanup_job_github_token_read_only`
  （全 read 面）
- `tests/test_inflight_cap_gate.py::TestP8M5BranchCleanupTokenReadOnly::test_cleanup_job_keeps_pat_write_face`
  （PAT 写面保留断言——防收权误伤实权路径）
- 旧 pin `tests/test_branch_cleanup.py::test_workflow_triggers_and_permissions_preserved`
  更新：cleanup job 三权限全 read + `dispatch-token` input 在位断言（with: 块）。

**rg 断言面**（病单要求 rg+actionlint）：
- `rg 'contents: write|issues: write' .github/workflows/droid-task.yml` → 仅注释
  中的收权语义叙述（无 write 声明行）——收权后 grep 实证零 write 声明（见下验证记录）。
- branch-cleanup.yml cleanup job 同理。

**验证记录**（2026-11-07，本机）：
- `rg -n "contents: write|issues: write" .github/workflows/droid-task.yml
  .github/workflows/branch-cleanup.yml` → 零命中（write 声明全数撤除）
- `pytest tests/test_droid_task_executor.py tests/test_inflight_cap_gate.py
  tests/test_branch_cleanup.py::test_workflow_triggers_and_permissions_preserved -q --no-cov`
  → 77 + 148 + 1 passed
- `actionlint` 两文件 → clean

**附注**：test_branch_cleanup.py 存在一个与本办法无关的既有挂起（hang）测试
`test_script_accepts_scheduled_mode`（main 基线同样挂起，与本批 YAML 元数据改动
无关——git stash 基线复证 exit=124），本批以 deselect 方式跑其余 64 测全绿；
挂起根因归 test 文件自身（shellcheck/子进程等待），非本批施工面。
