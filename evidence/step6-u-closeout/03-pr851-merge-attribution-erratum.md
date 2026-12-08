# 03 号件（dated 勘误件）：#851 squash 合入归因更正＋02 号件四处精修＋U-8 终态行（step6-u-closeout · 2026-11-27）

登记身份：reverify-worker（s6-m1-evidence-erratum-02，M1 scrutiny r1 blocking
修复）。勘误对象：`02-pr851-disposal-u8-readback.md`（已随 PR #873 合入
main@`9f9493b`，历史备案零回写——勘误走新件，本件即正式更正记录）。
scrutiny 原件：validation/m1-two-gates/scrutiny/reviews/s6-m1-pr851-resolve.json
（verdict=fail，blocking=F1 归因错误；本件全部帧经本 worker 独立 gh 只读
复现，非转抄）。

---

## 1. 归因更正（§1.4 核心勘误，F1）

02 号件 §1.4（:60-67）称 06:06:02Z 合入动作「不属于三条管线合并腿之任一」
且「具体按键在本仓可用只读面上不可再分」——**证伪**。归因可再分，且结论
恰为契约要求的自动路径：

**合并通道＝Auto Merge workflow（id 356707916）workflow_run 腿。**

- run [45949566759](https://github.com/hdot123/infraro-core/actions/runs/45949566759)：
  event=workflow_run，head=main@`150b916`（当时 main tip），created
  06:04:46Z，conclusion=**success**（06:06:11Z 完成）。
- job [140342245483](https://github.com/hdot123/infraro-core/actions/jobs/140342245483)
  「Auto-merge PR / Auto-merge PR (851)」：06:05:35–06:06:10Z success；步序
  帧＝4-7 全 skipped（BEHIND/CONFLICTING/stalled 腿零触发）、步 3
  「Triage PR mergeable state」success、**步 8「Run auto-merge」＝success**。
- job 日志帧（ANSI 剥离，本 worker 独立回读）：
  - 06:05:39Z `Download action repository 'hdot123/infraro-core@09a82fb8…'`
    （重锚 pin 解析成功——合帧树携带 R-29(b) 两门版 action）；
  - 06:05:52Z `=== Auto-merge check for PR #851 on hdot123/infraro-core ===`；
  - 06:05:53Z `Checking required two gates (REST) for commit bf171099…` →
    `Three gates all success (REST).`（遗留文案字样；脚本内实判列表
    `REQUIRED_GATES: ["substrate-gate-suite", "quality-gate"]` 两门——文案
    陈旧与实判分离，后续批次口径清理项）；
  - 06:05:54Z `Incomplete checks: 0`／`Failed checks: 0` →
    `=== All CI checks passed. Merging PR #851 ===`；
  - 06:06:05Z `PR #851 merged successfully.`（时间括住 mergedAt=06:06:02Z）。
- 合并命令（job 日志源码行 775）：`gh pr merge "$PR_NUMBER" --repo "$REPO"
  --squash --delete-branch`——**squash、零 --admin**，且命令自身携带
  `--delete-branch`。
- 前置门帧（head `bf17109` check-runs API 独立回读）：quality-gate
  success @06:04:58Z（run 45948591850）与终态帧 success @06:05:16Z
  （check-run 140342189309，wr 消费面）；substrate-gate-suite success
  @05:59:47Z——**两 required 门真绿先于 06:05:54Z 合并判定**。
- `mergedBy=hdot123` 归因辨析：流水线以 owner 身份持有 token 执行合并时
  显示形态即 owner 登录名，不能据此读作人工合并（归因陷阱已另入 mission
  library traps——「squash 合入执行通道归因」条）。

02 号件 §1.4 枚举排除法的缺陷登记：worker 只枚举了部分 wr run
（45949697378 等）加两 cancelled sweep 与 PR 腿 wait 帧，从**不完整子集**
外推「非管线合并腿」。正确的归因纪律＝按 workflow id 列全 run → 找生命周期
跨过 mergedAt 且 `Run auto-merge`=success 的 job → 读 job 日志。本件即按
该纪律独立复现（transcript 对照：前 worker 会话零引用 run 45949566759 /
job 140342245483）。

02 号件 §1.4 中仍成立的部分（不再改动）：原生 GitHub auto-merge 排除
（timeline 无 auto_merge_enabled、autoMergeRequest=null）、webhook 侧
pending-ci 无 #851 登记、两门全绿时点合入、零 --admin、squash-only、
mergeCommit 可追溯。

## 2. 同文件三处精修（F4，逐条更正）

1. **取消 run 时间**：02 号件 §1.4（:62）「05:05:03/05:05:28」为本地
   时区误读，§4（:123）「06:05:03/06:05:28」正确。实际帧（runs API）：
   run 45949594410 created **06:05:03Z**、run 45949641812 created
   **06:05:28Z**（两 wr sweep 被 concurrency 取旧让新，cancelled 零 job
   产出）。以 §4 的 06:05 为准。
2. **分支删除机制**：02 号件 §1.5（:72-74）「平台侧 delete_branch_on_merge
   语义未触发……实际删除由分支清理工作流完成」表述超出具证面。可证帧：
   合并命令携带 `--delete-branch`（job 140342245483 日志行 775），
   timeline `merged` 06:06:02Z → `head_ref_deleted` 06:06:06Z，Branch
   Cleanup run 45949706031（event=pull_request，06:06:05Z 创建）success。
   从只读数据**机制不可再分**（merge 命令删与 cleanup 工作流删在远端帧上
   同形），修正后口径：**删除与合并同命令携带（--delete-branch），或由
   PR close 事件触发的 Branch Cleanup 完成，二者不可区分**。
3. **死 pin 红帧日期**：02 号件 §1.3（:49）「2026-11-24 陈旧红帧（run
   45936608433 同因 returncode 128）」日期误标。runs API 帧：run
   45936608433＝**2026-11-27T03:51:52Z** push@main@`09a82fb`（#870 squash
   合入的 main push run），conclusion=failure——正是 01 号件附注登记的
   stale-actions 红帧本体。2026-11-24 的帧是 PR checks 面上重跑前的旧
   显示帧，非该 run 的创建日期。

## 3. U-8 终态行登记（超越 02 号件 §2/§4「在册待重裁」）

02 号件 §2「变量在册……留待用户裁定」为 07:24Z 时点帧（writing-time 属实），
已被后续重裁超越：

- **终态＝已删除**。2026-11-27T07:26Z 用户重裁选 (a)，编排器执行授权删除
  （`gh api -X DELETE repos/hdot123/infraro-core/actions/variables/PR_QUEUE_KILL_SWITCH`）。
- 终态回读帧（编排器登记＋本 worker 独立复现 08:0xZ）：
  `?per_page=100` 全量分页 → **total_count=26，listed=26**，PR_QUEUE_KILL_SWITCH
  缺席（字典序邻位 PIN_SENTINEL_ENABLED → SELFHEAL_BOOTSTRAP_ENABLED 相邻）；
  单变量直取 GET → **HTTP 404**（多次稳定）。
- 仓内面不变项：运行面零引用（rg 帧：仅 docs 退役注记＋退役哨测试，
  .github/ actions/ scripts/ src/ 零命中）；退役哨
  tests/test_prq_retirement.py＋tests/test_key_registry_contract.py 继续守
  防重注册。01 号件 U-1..U-9 终态行按「已删除（用户重裁授权）＋26/26
  回读帧」落字，mission 收尾定稿时并入。

## 4. 00-index 登记说明

00-index.md 件表新增 03 行（勘误件）；02 行状态注记增补「§1.4 归因勘误＋
U-8 终态超越见 03 号件」指针，不回写 02 行既有文字语义。

## 5. 本件验证命令帧索引（全部 gh/git 只读，本 worker 独立执行）

| 帧 | 命令 | 关键输出 |
|---|---|---|
| 合并通道 run | `gh api …/actions/runs/45949566759` | workflow_id=356707916, success, created 06:04:46Z, head 150b916 |
| 合并 job 步序 | `gh api …/actions/jobs/140342245483` | 步 8 Run auto-merge=success；4-7 skipped |
| job 日志 | `gh api …/jobs/140342245483/logs` | 06:05:53Z Two-gates REST 判绿；06:05:54Z Merging PR #851；06:06:05Z merged successfully；命令 --squash --delete-branch |
| 门帧 | `gh api …/commits/bf171099…/check-runs?per_page=100` | quality-gate success 06:04:58Z/06:05:16Z；substrate-gate-suite success 05:59:47Z |
| 取消帧 | `gh api …/actions/runs/{45949594410,45949641812}` | cancelled, created 06:05:03Z / 06:05:28Z |
| 死 pin 帧 | `gh api …/actions/runs/45936608433` | failure, push, created 2026-11-27T03:51:52Z, head 09a82fb |
| U-8 全量 | `gh api '…/actions/variables?per_page=100'` | total_count=26 listed=26，无 PR_QUEUE_KILL_SWITCH |
| U-8 直取 | `gh api …/actions/variables/PR_QUEUE_KILL_SWITCH` | HTTP 404 |
| timeline | `gh api …/issues/851/timeline --paginate` | merged 06:06:02Z；head_ref_deleted 06:06:06Z |

## 6. 02 号件原文零回写声明

本勘误批次 diff 面＝新增本件（03 号件）＋00-index.md 增行，共两个 .md 文件；
`02-pr851-disposal-u8-readback.md` 与其他全部既有文件零字节改动（PR diff
与 `git diff 9f9493b..HEAD` 双面验证帧见 handoff）。
