# 02 号件：#851 附项处置记录＋U-8 变量回读（step6-u-closeout · 2026-11-27）

登记身份：pr-ops-worker（s6-m1-pr851-resolve）。前置：R-29(b) 两门口径
PR #870 已 MERGED（main@`09a82fb`，2026-11-27T03:51:49Z）。

---

## 1. 处置序列总览：BEHIND → 绿帧 → MERGED

工作窗口内（2026-11-27 14:2x 本地时间起）首帧回读即终态：
`gh pr view 851` → **state=MERGED**。前置承诺帧（OPEN＋MERGEABLE＋BEHIND 14）
与本 feature 的处置步均已被流水线在窗口前完成——逐帧回溯如下（全部 gh/git
只读取证）。

### 1.1 前置帧复核（计划口径 reconstruct）

- BEHIND 14 commits：`git rev-list --count d4a13ab..5d1ae25` = **14**；
  merge-base `d4a13ab4`（#851 开线时 base）→ 起点 main@`5d1ae25`（PR #869）。
  与 features.json 前置行「BEHIND 14 commits」逐字对平。
- R-29(b) 先于 #851 合入（VAL-S6-CROSS-001 依赖序帧）：

| PR | 内容 | mergedAt (UTC) | mergeCommit |
|---|---|---|---|
| #870 | R-29(b) 两门口径修订 | 2026-11-27T03:51:49Z | `09a82fb` |
| #871 | stale-actions 重锚修复 | 2026-11-27T05:12:06Z | `e988ba5` |
| #872 | 01 号件附注回填 | 2026-11-27T05:44:45Z | `150b916` |
| #851 | 本件（m2 链收口记录） | 2026-11-27T06:06:02Z | `cd9371d` |

### 1.2 update-branch 帧（流水线 BEHIND 自愈腿执行）

执行者＝auto-merge 管线自身 BEHIND 自愈腿（wr Auto Merge run
[45948456585](https://github.com/hdot123/infraro-core/actions/runs/45948456585)），
job 140338753964 步序帧：`Handle BEHIND PR (update-branch self-heal)`＝success、
`update-branch executed (budget marker)`＝success、`Run auto-merge`＝skipped。
产出 merge commit `bf17109`（"Merge branch 'main' into
step5-m2-dar-chain-closeout"，parents ade9f43＋150b916，committer=GitHub，
2026-11-27T05:54:45Z）——与 `gh pr update-branch 851` 等价操作（base 同步进
head）。本 worker 计划中的同名施工步因此零重复执行（幂等收口）。

### 1.3 新 CI 帧全绿（死 pin 消除实执法帧）

- CI run [45948591849](https://github.com/hdot123/infraro-core/actions/runs/45948591849)
  （event=pull_request，head=bf17109，05:54:49Z 创建，06:04:40Z completed
  success）。`gh pr checks 851` 终帧（exit=0）：pytest／quality-gate
  （9m57s）／ci-ok／substrate-gate-suite／guards／qa-ok／test-groups 等全部
  pass；skipping 项均为夜间/条件腿（Full Regression、Coverage Audit 等）。
- **死 pin 消除的执行面直证**：auto-merge job 140339558700 runner 日志——
  `Download action repository 'hdot123/infraro-core@09a82fb8…'`——合帧树携带
  R-29(b) 重锚 pin（`58081bb`→`09a82fb`）解析成功，2026-11-24 陈旧红帧
  （run 45936608433 同因 returncode 128）不复现。
- 两门口径执法帧：CI 完成后两 required 门（quality-gate＋substrate-gate-suite）
  均真 success（非 cancelled 空洞——#871 批登记的取消空洞现象本帧未发生）。

### 1.4 squash 合入帧

- `gh pr view 851`：**state=MERGED，mergeCommit=`cd9371d4589286b04f412ba7b87207e633aaa87c`，
  mergedAt=2026-11-27T06:06:02Z，mergedBy=hdot123，autoMergeRequest=null**。
- squash 合入（提交题录带 `(#851)` 尾注），零 `--admin`（ruleset
  enforcement=active 且 required 两门真绿时点合并——闸内放行）。
- 执行通道归因（可证面如实登记）：06:06:02 合入动作不在本 worker 会话，
  也**不属于**三条管线合并腿之任一——05:54:49 PR 腿 triage 判 wait（步 4-8
  全 skipped）、06:06:00 wr 腿合并 job skipped（PR 已并入）、05:05:03/05:05:28
  两 wr sweep 被 concurrency 取消（零 job 产出）；PR timeline 无
  auto_merge_enabled 事件（原生 GitHub auto-merge 排除）；webhook 侧
  pending-ci 无 #851 登记。合并身份=hdot123 族（用户/授权通道面），具体
  按键在本仓可用只读面上不可再分——如帧不虚：**两门全绿时点合入、零
  --admin、squash-only、mergeCommit 可追溯**，契约要件全数在案。

### 1.5 合并后三件事（MERGED 确认后帧）

1. **分支删除**：timeline `head_ref_deleted` @06:06:06Z（合并 4 秒后；
   Branch Cleanup run 45949706031 success）。平台侧
   delete_branch_on_merge 语义未触发（分支先闭合后被清），实际删除由
   分支清理工作流完成；`git ls-remote origin refs/heads/step5-m2-dar-chain-closeout`
   → **空回显**（远端零残留）。
2. **main CI 确认**：`gh run list --branch main --workflow ci.yml` 帧首行——
   run [45949706163](https://github.com/hdot123/infraro-core/actions/runs/45949706163)
   push@main@`cd9371d`，06:06:05Z 创建，completed **success**。
3. **同步状态确认**：`git fetch origin && git pull --ff-only && git status`
   → `## main...origin/main`（零 ahead/behind），本地 main=origin/main=
   `cd9371d`。

## 2. U-8：PR_QUEUE_KILL_SWITCH 回读登记

**闸1 前提「平台面已清、无删除对象」被本批全量回读证伪**——变量在册，
本 worker 按 feature 边界**不执行删除、不代设裁定**，只登记实测帧。

- 单页回读帧（默认分页，陷阱帧）：`gh api …/actions/variables --jq
  '.variables[].name'` → 10 名（ARC_RUNNER_PINNED_DIGEST…FRONTDOOR_TEAM_ACTORS，
  字序止 F 面）→ **该帧内 PR_QUEUE_KILL_SWITCH 缺席＝分页截断假象，不可作
  缺席证据**。
- 全量回读帧（`?per_page=100`，page2 零回补）：**total_count=27，listed=27**，
  名单含 **PR_QUEUE_KILL_SWITCH**（字典序 SELFHEAL_BOOTSTRAP_ENABLED 前）。
  双参数化帧交叉验证一致。
- 元数据帧：value=`enabled`，created_at=2026-11-03T04:10:59Z，
  updated_at=2026-11-07T14:14:12Z（P8 批 0 翻值止血态，与
  evidence/p8/lock/VAL-P8-LOCK.md 台账一致）。
- 仓内消费面现状（rg 帧）：运行面零引用——pr-queue-controller 已于
  2026-11-25 退役销账（step5 M2 VAL-M2-004）；退役哨
  tests/test_prq_retirement.py + test_key_registry_contract.py 断言
  key-registry repo_variable 表零该条目（平台变量侧在册不触发该断言，
  注册表语义与平台面分离）；P8 lock rollback 文档载明
  `→disabled` 复活路径。**删除为平台写动作（owner 面），按 mission 边界
  留待用户裁定**；基线值 `enabled`（＝停）下无运行面行为差异。

## 3. TASK-42 回填 lane 口径更正注记（不回写 TASK-42）

TASK-42 曾把 #851 记作「doc-lane」——**机器判定为 DOC_LANE=full**。本批
实调单源判定器帧：`venv python scripts/check_doc_lane.py --pr 851 --repo
hdot123/infraro-core` → `DOC_LANE=full reason=non_whitelisted pr=851`。
事实面：#851 唯一 diff 文件＝
`evidence/step5-api-unification/m2/53-call-surface-final-commit-probes.txt`
（+18/-0）——`evidence/**/*.txt` 不在白名单（白名单只收 `*.md`），故
full 流程正确、auto-merge 腿未跳过属预期。TASK-42 卡面不改写（历史备案
零回写纪律），本节即更正落档。旁证：同 lane 判定收口的历史帧——#871/#872
（.yml/.md 混合与纯 .md）均 full 合入 by=hdot123（自动跳过腿零触发）。

## 4. 环境观察项（登记不处置）

- `gh api …/actions/variables`（**不带** per_page）只回 10 条而
  total_count=27：单页截断陷阱帧。此后变量缺席/在册判定一律带
  `?per_page=100` 参数化回读（本件 §2 即双帧口径）。
- workflow_run 并发取消空洞（06:05:03/06:05:28 两 sweep cancelled 零 job）
  与 #871 批登记的 QG 取消空洞同族：本帧未阻塞收敛（schedule 兜底面
  存在），维持「流水线观察项」登记，零处置。

## 5. 本件验证命令帧索引

| 帧 | 命令（gh/git 只读） | 关键输出 |
|---|---|---|
| 前置 | `gh pr view 870 --json state,mergeCommit` | MERGED @03:51:49Z 09a82fb |
| BEHIND | `git rev-list --count d4a13ab..5d1ae25` | 14 |
| 自愈腿 | run 45948456585 job steps | update-branch executed=success |
| 绿帧 | `gh pr checks 851` | exit=0，pytest/QG/ci-ok/substrate 全 pass |
| pin 消除 | job 140339558700 日志 | Download …@09a82fb8… |
| 合入 | `gh pr view 851 --json state,mergeCommit,mergedAt,mergedBy` | MERGED cd9371d 06:06:02Z hdot123 |
| 删分支 | `git ls-remote origin refs/heads/step5-m2-dar-chain-closeout` | 空 |
| main CI | `gh run list --branch main --workflow ci.yml --limit 1` | 45949706163 success |
| 同步 | `git fetch origin && git pull --ff-only && git status` | 零 ahead/behind |
| U-8 单页 | `gh api …/actions/variables --jq '.variables[].name'` | 10 名，截断陷阱 |
| U-8 全量 | `gh api '…/actions/variables?per_page=100'` | 27/27 含 PR_QUEUE_KILL_SWITCH |
| U-8 元数据 | `gh api …/variables/PR_QUEUE_KILL_SWITCH` | enabled, upd 2026-11-07 |
| lane 判定 | `venv python scripts/check_doc_lane.py --pr 851` | DOC_LANE=full |
