# PR #505 强行合并豁免记录（ORCHESTRATOR OVERRIDE）

- PR: hdot123/infraro-core#505 `feat(review): 班长制两段式切换 — lead engine / prompts / wiring / 退役存档 / 能力出口（lead cutover）`
- head SHA: `dd5686eed40ae158ce70c5e8842b23464bb03c94`
- mergeCommit: `861f5be9015631ea5e2da90474d5eeda9a246b6e`（squash，merged_by=hdot123，merged_at=2026-10-31T08:35:50Z）
- 本文件为合并豁免的完整留痕，质量结论以第四节清单为准：**12 条 blocking findings 不构成质量背书**，全部转入合并后修复批（post-merge-fixes）。

## 豁免授权：用户明示授权（2026-10-31，会话留痕）

2026-10-31 08:35Z，用户（hdot123）在会话中明示授权对 PR #505 实施强行合并（override）。授权背景：

- PR #505 为 droid-review 班长制切换（lead cutover）M1 全量交付，是该管线自身的切换载体；
- 自动审查已触达 round cap（round-11 汇总：119 条 findings，其中 blocking P1 = 12），审查停止并交回人工（`needs-human`）；
- 常规合并通道被 ruleset 全锁死（见下节），用户裁定以临时摘除 required check 的方式完成合并，并要求全程留痕（本文件）。

## 执行时间线（ruleset 摘除 → 合并 → 恢复）

| 时刻（UTC） | 动作 | 结果 |
|---|---|---|
| 2026-10-30 03:34Z 前 | round 1–3 行内审查帖 | 86 条行内评论上墙（含 19 条 [P1]，其中 8 条 P1 挂在最终 head `dd5686ee` 上） |
| 2026-10-30 11:43Z 起 | round 4–11 汇总评论 | 行内发帖通道故障：round-11 汇总仍正常产出（comment id 6540984845），但其 findings 全部未能上墙（行内墙最后一条停在 2026-10-30T03:34:50Z） |
| 合并前清障 | resolve 全部未解决 bot 审查线程 | 71 条线程全部 resolve（含上述 8 条 head 上的 P1 旧轮帖子） |
| 2026-10-31 08:35Z | **用户明示授权强行合并** | 会话留痕 |
| 尝试 1 | `gh pr merge --admin` | 被 ruleset 23079535 拒绝（rule violations） |
| 尝试 2 | GraphQL 直接合并 | 被拒（reviewCanNotApprove / rule violations） |
| 窗口开始 | 临时从 ruleset 23079535 摘除 required check `droid-review` | 仅摘除该一条，`quality-gate` / `substrate-gate-suite` 保留在位 |
| 窗口内 | `gh pr merge --squash --delete-branch` | 成功：mergeCommit `861f5be`，merged_at=2026-10-31T08:35:50Z |
| 窗口结束 | 立即恢复 ruleset 23079535 | 三门 `quality-gate` / `substrate-gate-suite` / `droid-review` 全部恢复 |
| 窗口后验证 | `gh api repos/hdot123/infraro-core/rulesets/23079535` | ruleset 名 `main-branch-protection`，**enforcement=active**，required_status_checks 三门齐全（含 `droid-review`，integration_id 15368，strict policy 开启） |

- 摘除-恢复窗口约 **90 秒**，期间 `quality-gate` / `substrate-gate-suite` 两门始终在位强制。
- 恢复后独立验证输出确认三门齐全且 enforcement=active，无残留摘除状态。

## 12 条 blocking findings 完整清单

数据源：round-11 汇总评论（`<!-- droid-review-round-11 -->`，comment id 6540984845，2026-10-31T08:09:44Z），其头部声明 `**Blocking (P0/P1)**: 12`（P1: 12 / P2: 42 / P3: 65，共 119 条）。以下 12 条即全部 blocking findings，处置统一为**转合并后修复批（post-merge-fixes）**。

**条数核对（如实记录）：**
- 汇总评论中带定位的 `- **P1**` 条目 = **12 条**（另有一行 `- **P1**: 12` 为头部统计行，非条目，已排除）。12 条与汇总头声明的 blocking 数严格相等。
- 行内墙上挂在最终 head `dd5686ee` 的 [P1] = **8 条**，但经逐条比对，这 8 条是 round 1–2 的旧轮帖子（发帖于 2026-10-29T23:04Z ~ 2026-10-30T03:36Z），属于 71 条已 resolve 清障线程的一部分，**与 round-11 的 12 条 final blocking 位置零重合**（最接近的一对：墙上 `tests/test_droid_review_lead_workflow.py:496` vs 清单第 9 条 `:497`，为相邻行但不同 finding）。
- 发帖失败核对：round-11 的 12 条 blocking 中，**0 条**出现在行内墙上（行内发帖通道自 round 4 起故障，墙上最后一条停在 2026-10-30T03:34:50Z）。任务背景中预估「4 条发帖失败」，实测为**全部 12 条均未上墙**，以实测为准。
- 结论：**8 行内（旧轮、已 resolve）+ 12 汇总（final blocking、全部未上墙）= 12 条 final blocking 全部来自 round-11 汇总**，无遗漏、无重复计数。

| # | severity | 文件:行 | 摘要 | 处置 |
|---|---|---|---|---|
| 1 | P1 | `.github/workflows/droid-review-lead.yml:798` | pass-2 上传的 `lead-terminated.reason` / `error-classification.txt` / `droid-host-log-redacted.txt` 与下载步刚从 pass-1（-lead）artifact 恢复的同名文件撞名；run_validator.sh 提前退出/被硬杀时 pass-1 的 lead-session sentinel/分类文件被冒充为 validator 诊断产物上传（round-11 刚修过的 stale-file 类问题反向复发）。修复：下载时排除 pass-1 属主文件名或上传前删除 | **已修（post-merge-fixes）**：pass-2 增「Purge pass-1-owned diagnostics」步（droid-review-lead.yml:666），下载后上传前 rm 三个 pass-1 属主诊断文件；测试锚 test_purge_pass1_diagnostics_before_pass2_upload（tests/test_droid_review_lead_workflow.py） |
| 2 | P1 | `src/infra_core/engine/droid_review/prepare_lead.sh:114` | token 守卫用 OR（`-z GITHUB_TOKEN \|\| -z GH_TOKEN`）但 workflow 只注入 GH_TOKEN → 单 token 合法 CI 环境被判缺失，每次 pass-1 在 prepare 处 fail-close（'refusing blind review'）。本地已复现（GITHUB_ACTIONS=true + GH_TOKEN=set + GITHUB_TOKEN unset → exit 1）。应改 AND 或逐变量存在性检查 | **已修（post-merge-fixes）**：守卫改 AND（prepare_lead.sh:141，双缺才进 CI/桩分支）；实弹确认 + MERGE_BASE 同灭（本表 R#13 项）——PR #511 run 41187086756 即死于此组合。测试锚 test_08_token_guard_is_and_not_or + test_gh_token_only_ci_env_passes_token_guard（fake gh 全采集面 E2E） |
| 3 | P1 | `src/infra_core/engine/droid_review/recover_lead_findings.sh:45` | RUN_ID 从未被 droid-review-lead.yml 注入（grep 零命中），run_lead.sh 仅 `${RUN_ID:-unknown}` → 共享持久 runner 上所有运行的 MARKER 恒为 `droid-review-lead-marker:unknown-pass1\|pass2`，per-run 唯一性（crosstalk 防护规则 2）失效：并发他 PR 运行的 session 可通过 marker+mtime 检查，newest-first 排序可把他 run 的 findings 发到本 PR。测试用显式 `RUN_ID=888001` 掩盖了此缺陷 | **已修（post-merge-fixes）**：两执行步显式注入 `RUN_ID: ${{ github.run_id }}`（droid-review-lead.yml:524 pass-1 / :781 pass-2）；测试锚 test_06_workflow_injects_run_id_into_both_passes（从 workflow 注入面锁定，不再让测试显式 export 掩盖） |
| 4 | P1 | `src/infra_core/engine/droid_review/run_validator.sh:116` | review_candidates.json 以无 fence 方式 cat 进 validator prompt 指令层，其 comment bodies/paths 内嵌 PR 可控内容（lead 引用攻击者代码、路径直取 diff）；diff 本体已用 round-8/10/11 best+1 fence 正因该内容不可信，同一内容经 candidates 无 fence 再入 prompt —— adjudication 门的 prompt-injection 硬化缺口。修复：candidates JSON 包同款计算 FENCE | **已修（post-merge-fixes）**：candidates 与 diff 共用计算围栏（`CANDIDATES_INPUT` 提取、`best_diff`/`best_cand` 两段扫描并集取 max → best_overall+1 渲染 FENCE，`${FENCE}json` 开栏，run_validator.sh:109-135/157-160）。测试锚 test_16c_validator_candidates_json_fenced + test_16d_validator_candidates_fence_union_behavior（提取脚本内嵌 awk 本体执行） |
| 5 | P1 | `src/infra_core/engine/droid_review/run_validator.sh:317` | session 恢复路径绕过逐条 adjudication 契约：recover 的 pass2 检查仅要求 status 为字符串，而 stdout 路径（PYEOF）要求每条 status∈{approved,rejected} 且 rejected 带 reason，PYEOF 注释还宣称「恢复路径同款，两路对称」。`'Approved'`/`'pending'`/缺 reason 的恢复载荷被接受，adapt_validated.py 把未知 status 静默折叠为 not-published → validator 批准的 finding fail-open 无红旗。修复：对恢复出的 review_validated.json 重跑同款 PYEOF 契约校验 | **已修（post-merge-fixes）**：recover_lead_findings.sh pass2 CONTRACT_CHECK 收紧为与 PYEOF 对称（status==approved 或 rejected+string reason，recover_lead_findings.sh:68-75）；恢复落盘与 stdout 两路现真正对称（status→FILE 通道不存在，空/残缺载荷到不了 FILE）。测试锚 test_05_pass2_recovery_contract_matches_stdout_path + 行为三件（pending 拒 / 缺 reason 拒 / 合法载荷过） |
| 6 | P1 | `actions/droid-review-aggregate/action.yml:109` | 未校验的 caller 传入 base-sha 成为第一优先 baseline 抑制锚，覆盖 round-2 信任边界允许的服务端 event base SHA；任意非空字符串即被信任（无 `^[0-9a-f]{40}$` 校验、无与 EVENT_BASE_SHA 交叉核验），消费仓 workflow 的 `with:` 映射在同仓 PR 分支可改 → 错误/恶意值（如 head SHA）把全部当前 findings 标记为 baseline 抑制，静默击穿审查门。修复：先校验 SHA 格式与来源再信任 | **已修（post-merge-fixes）**：透传值先过 40-hex 格式校验、再与 EVENT_BASE_SHA 交叉核验（不一致=信任服务端事件面、透传值弃用+警告，action.yml:109-130）。测试锚 test_caller_base_sha_validated_before_trusted |
| 7 | P1 | `tests/test_redact_secrets_behavior.py:47` | Authorization 兜底规则零行为覆盖：中和 sed 兜底规则后 16 个测试仍全绿，而 `Authorization: Basic …` / `authorization=token` 行未脱敏通过（mutation 已验证）。test_c1_bearer_header 仅间接经过兜底——其输入被 Bearer 族规则先行脱敏。修复：补非 Bearer 形态（如 `Authorization: Basic dXNlcjpwYXNz` / `authorization=digest-token`）锁死兜底层 | **已修（post-merge-fixes）**：补 test_c1_authorization_fallback_non_bearer_forms（Basic/Digest/authorization= 键值/行内 Authorization:Bearer 五形态）+ test_c1_authorization_fallback_numeric_token；本批实测 mutation 探针：中和兜底规则后套件 1 failed（旧形态 16 全绿），恢复后 18 passed——兜底层行为账成立 |
| 8 | P1 | `src/infra_core/engine/droid_review/run_lead.sh:292` | 重试重启完整 LEAD_SOFT_TIMEOUT_SEC 预算且无总时长上限：attempt 1 晚期外部 SIGKILL（如 OOM，exit 137、空 stdout、无 sentinel）触发 attempt 2 全新时钟 → 最坏墙钟 ≈2× soft timeout + 宽限，超过 soft+400s 推导的 job timeout；job 在重试中被硬杀，无 sentinel、无 classify_shard_failure 产物、无有界优雅退出，击穿 F3 bounded-exit 设计。修复：以单一预算跟踪累计 elapsed | **已修（post-merge-fixes）**：LEAD_TOTAL_DEADLINE_EPOCH / VALIDATOR_TOTAL_DEADLINE_EPOCH 绝对墙钟上限（首轮起点起算、重试不重置，run_lead.sh:301 / run_validator.sh:306）；heartbeat_loop 预算参数化（第 3 参，重试传剩余预算）；重试门槛=剩余预算 ≥ soft/2，不足即不重试 fail-closed 落诊断面（run_lead.sh:319-329 / run_validator.sh:322-332）。测试锚 test_12b_retry_shares_total_soft_budget；既有 test_exit137_retries_once_then_succeeds 在新预算语义下仍绿 |
| 9 | P1 | `tests/test_droid_review_lead_workflow.py:497` | fail-open token 守卫：test_env_strips_github_token 用 `.get("GITHUB_TOKEN","")` / `.get("GH_TOKEN","")`（504-505 行同），key 缺失即通过；pass-1 等价测试（443 行）用 'MISSING' 默认值正因 runner 会注入 GITHUB_TOKEN 除非显式清空——从 droid-review-lead.yml 删掉显式空串 env 条目后本套件仍绿，而 validator droid session 重新拿到 token，正是该测试文档所载 round-5/round-8 prompt-injection exfil 向量 | **已修（post-merge-fixes）**：job 级断言改 MISSING 缺省（缺失即红，test_droid_review_lead_workflow.py:583-586）；step 级改「不得重新注入非空值」断言（token 唯一来源=job 级空串置空）。附带修复：本表 #2 修复暴露出 droid-review-lead.yml 备料步从未把 MERGE_BASE export 进同 step 进程（GITHUB_ENV 不作用于同 step）——已补 export + `MERGE_BASE missing` 引擎守卫 fail-closed，PR #511 实弹死亡点即此 |
| 10 | P1 | `evidence/lead-cutover-2026-10-29/archive-pre-sharding/src/infra_core/engine/droid_review/run_shard.sh:555` | `rm -f "$DROID_EXEC_START_FILE"` 在首次 wait 后、137-retry exec 前执行且无重建 → retry 的 heartbeat_loop 内 pick_session_jsonl 对已不存在的参照文件测 `[ ! "$candidate" -ot "$DROID_EXEC_START_FILE" ]`，对 sessions 目录内任意 jsonl 恒真（已验证 `-ot` 在第二操作数缺失时为假）。retry 心跳锁死在第一次尝试的死 session 上：字节停增 → heartbeat=stale → SHARD_MAX_TURNS 界对 retry 静默失效，turn 计数来自错误 session，与 retry 注释宣称的「同 soft-timeout + turn 预算全程监控」相悖。注：位于 archive-pre-sharding 冻结证据快照内，不影响在役运行——若在役副本同病须改在役副本，不得改档案（证据完整性） | **存档不修（2026-10-31 post-merge-fixes 裁定）**：位于 archive-pre-sharding/ 冻结证据快照（2026-10-25 cutover 先例的逐字快照纪律），GitHub Actions 不执行嵌套 evidence 路径；在役副本 run_lead.sh/run_validator.sh 的同机制本批已修（见 #8：重试块重建 .retry 参照，round-5 P1 既有修复，本批复核无复发）。档案字节不动（证据完整性） |
| 11 | P1 | `evidence/lead-cutover-2026-10-29/archive-pre-sharding/tests/test_droid_review_sharding.py:33` | SHARDS_PATH 指向 `.github/workflows/droid-review-shards.yml`，而本 PR 删除了该文件（MANIFEST: retired，testpaths 根 tests/）→ 每个 workflow_data/workflow_raw 消费者在 fixture 处失败，整套件红而非「逐字归档」。注：同上，archive 快照内的测试契约问题 | **存档不修（2026-10-31 post-merge-fixes 裁定）**：该 archive 测试目录不在 pytest 收集面（pyproject testpaths=["tests"]，嵌套 evidence 路径永不收集）——「整套件红」不成立（archive 内测试从未被 CI 或本地跑）；逐字快照纪律优先，档案字节不动 |
| 12 | P1 | `evidence/lead-cutover-2026-10-29/archive-pre-sharding/tests/test_droid_review_sharding.py:411` | Part A 契约测试对 cutover 后 workflow 硬失败而非 xfail：review-shard job、shard_env step、upload-artifact（error-classification.txt/droid-host-log-redacted.txt）、`git fetch origin "$BASE_SHA"` 均已不存在 → 6+ 测试在退役仍在的 droid-review.yml 壳上报错（test_06/07/10c/10d/10e 及 test_10b fetch 断言）；归档契约测试不得断言在役壳。注：同上，archive 快照内 | **存档不修（2026-10-31 post-merge-fixes 裁定）**：同 #11——archive 测试不在任何收集面，硬失败无从发生；档案反映的是快照时刻（cutover 前）的真实契约，事后改档案反而破坏「快照=切换前状态」的证据语义 |

## 影响评估与后续

**风险面判断（合并时点）：**

- 12 条 blocking 中 #10–#12 位于 `archive-pre-sharding/` 冻结证据快照，GitHub Actions 不执行嵌套 evidence 路径下的 workflow，不影响在役运行（#10 的 run_shard.sh 同病若存在于在役副本才需改在役副本）。
- 在役高危项为 #1（产物冒充）、#3（runner 串扰可发他 PR findings）、#4（adjudication 注入口）、#5（恢复路径 fail-open）、#6（baseline 抑制击穿）、#8（无界重试击穿 bounded-exit）；确定性红灯项为 #2（单 token 环境 pass-1 必 fail-close）；测试缺口项为 #7、#9。
- **本合并不构成对上述任何一条的质量背书**；相反，新管线（lead 链）自 PR #506 起接管后在役门为 `droid-review`（required check 已恢复 enforcement=active），修复批必须走新管线审查。

**后续动作：**

- 12 条全部转入合并后修复批 feature：**post-merge-fixes**（作为单一修复 feature 承接，逐条对应上表 #1–#12）。
- 新管线自 **PR #506** 起接管：droid-review lead 链对后续 PR 生效，ruleset 三门（quality-gate / substrate-gate-suite / droid-review）已恢复并验证 enforcement=active。
- 修复批优先级建议：#2（确定性全灭）→ #3/#6（跨 PR 数据完整性/审查门击穿）→ #4/#5/#1（adjudication 完整性）→ #8（有界退出）→ #7/#9（测试锁）→ #10–#12（archive 内，低危）。

**留痕声明：** 本 override 为用户明示授权的一次性操作，执行窗口约 90 秒，ruleset 摘除后已立即恢复并经 API 验证；--admin 与 GraphQL 通道被拒的失败尝试亦如实记录。

## 修复批处置结果（2026-10-31，post-merge-fixes）

- **9 条已修**：#1 #2 #3 #4 #5 #6 #7 #8 #9（每条「处置」列附修复位置 file:line 与测试锚）。
- **3 条存档不修**：#10 #11 #12（archive-pre-sharding/ 冻结证据快照内——GitHub Actions 不执行嵌套 evidence 路径、嵌套测试不在任何收集面；2026-10-25 cutover 先例的逐字快照纪律优先，档案字节不动。#10 提到的在役副本同机制已由 #8 修复覆盖并复核）。
- **实弹复核发现**：#2 的 OR 守卫与「备料步 MERGE_BASE 未 export 进同 step 进程」（#9 附带项）叠加，即新管线首个实弹 PR（#511，run 41187086756，2026-10-31T09:03Z）pass-1 全灭的直接死因——两项均已修。行内发帖通道（publish_findings 经聚合 job `pull-requests: write` POST /pulls/{pr}/comments）自 round-4 起未失去权限面（详见同目录 inline-posting-token-permissions.md），round 4-11 的行内静默根因是审查管线自身的问题，不是 token 权限。
- **验证**：聚焦契约测试（tests/ -k droid_review）370 passed；四个触及测试文件套件 195 passed；ruff check/format 全绿；shellcheck 四引擎脚本全绿；check_boundary clean；mutation 探针实证 #7 新用例在兜底规则死亡时转红（旧形态 16 用例全绿不报警）。
