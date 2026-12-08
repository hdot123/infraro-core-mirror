# 刀5 收档包（M-PUB 轮询器退役批 · 前门链点火 · 六节正本）｜2026-11-18

> **收档声明**：本包为刀5 M-PUB 轮询器退役批·前门链点火 mission（计划行 **#548**，mission id 58b33692-a79f-49fa-ae9c-10d7f913f3d5，Mac 本机）的收档成件，按刀5 收档规矩（`library/closeout-rules.md` 六节，沿刀4 正本）出包：①PR 终态表②G1-G4 红绿双时点判据复核表③执行证据三件套④点火判据四条回执⑤尾巴登记册⑥工单卡去向表；第六节随附三跨区件（串行时序链表/销账全景四件闭环表/退役后主链健康表）。
> **施工唯一通道**：全部仓内变更经前门链（[工单] Issue → hdot123 人类点名 → 前门六闸 → 执行器 run（ARC pod `arc-pve-02-runner-qcvhc`，BYOM custom:DeepSeek-V4.1-Flash-Go 经 CF 网关）→ PR → ruleset 23079535 门绿 board-sync 直合）；零人工合并、零手动 dispatch、worker 零碰代码。
> **台账面（B 轨）**：挂账⑦ round_cap_bypass_publish＋挂账⑪ poller_stale_check_race 已于 f5 在 Mac 侧台账 plans.json M-PUB 条目 append 销账（仓外 mission 70369b3f ledger/，不走前门工单；备份 bak-knife5 在案，其余 15 模块零触碰；verify_ledger rc=0）；挂账⑧ kick_rerun_missing_target 仓内台账条目已随 M1 前门单置 cleared＋锚重钉 :228，plans.json ⑧ 段补锚闭环。
> **红帧读数分诊口径**：NOT_READY 过渡帧（failed=[] 恒空）≠ 质量红；刀5 全窗红帧均已定性——M1 施工期 CI 真红 1 例（刀2 红线 pin `TestRedlineUntouched` 冻结 `scripts/check_zero_red.sh` blob e65e680，与工单 R9 头注改写结构性冲突）经大哥 B 案裁定走补点名 fix1（R9 回滚 commit 707af07 恢复 blob e65e680）后 CI 复绿直合，:15 残留叙事按 action.yml:6 先例登记移交面；M1/M2 首帧 quality-gate NOT_READY 过渡帧自愈；M2 全程零补点名零 rerun——无未定性红帧。
> 自报数字均以平台 API 实况复核（快照窗 2026-11-17T23:57:10Z → 2026-11-18T00:00:50Z；写前复核口径）。

---

## 快照表头（时点入表头）

| 项 | 值 |
|----|----|
| 快照窗 | **2026-11-17T23:57:10Z → 2026-11-18T00:00:50Z**（UTC）；mission 全窗＝Linear TASK-26 备案（id 948e02f5-5326-4828-a5fc-137c7e1b6a44）起算至本包铸单点名 |
| main tip | `0a00afcb8036a6cda90513ea098afca005a68ec4`（#734 squash @2026-11-17T23:14:34Z；本地 HEAD/origin/main/追踪 ref 三方一致实测） |
| 开工红拍基线 | `e3b457cca038599718d5d9f99b39f555e4e8931b`（刀4-CO #730 合入后；开工证据包 `.mission-research/knife5-548/baseline-2026-11-18-knife5.md`，G 判据 diff 基准自 e3b457c 起） |
| 普查数 | open PR=0／open issue（不含 PR）=718／非默认远端分支=0（唯一远端分支=main@0a00afc，两执行分支已随 Branch Cleanup 清讫） |
| 数据面 | gh 只读（pr/issue/api/runs/graphql）+ 本地 `.venv` 判据复跑 + Mac 侧台账复跑（f5 例外）；gh 写操作仅限本包落仓 PR 本身（经前门链） |

---

## 第一节：PR 终态表（本刀全部工单+承载 PR+mergeCommit+直合/豁免注记）

| 工单 | 承载 PR | mergedAt（UTC） | mergeCommit | 合入腿 | 注记 |
|------|---------|-----------------|-------------|--------|------|
| #731（刀5-M1 主修单：M-PUB 轮询器退役+引用面清理+仓内台账销账） | #732 | 2026-11-17T21:46:14Z | `51b69d065adebfc3b848439194dc99f5ce4d4da1` | board-sync 直合 | diff `e3b457c..51b69d0` 恰 11 件 ⊆ M1 白名单 11 件（B 案口径：check_zero_red.sh 移出白名单入硬边界，blob e65e680 保持）；硬边界件（droid-review.yml/action.yml/publish_findings 双树/mirrors.toml/check_zero_red.sh/刀2 硬化六件）专项 diff=0；插曲＝首跑 CI 真红 1 例（刀2 红线 pin vs R9 结构冲突）→ B 案裁定补点名 fix1（评论 6961418647，run 44179492990，R9 回滚）后 CI 复绿直合；台账 kick_rerun_missing_target open→cleared＋锚 droid-review.yml:228 |
| #733（刀5-M2 特征化单：退役面现状锁+挂账⑦ 封顶披露实测验收） | #734 | 2026-11-17T23:14:34Z | `0a00afcb8036a6cda90513ea098afca005a68ec4` | board-sync 直合 | diff `51b69d0..0a00afc` 恰一件＝`tests/test_mpub_retirement_characterization.py`（M2 白名单恰一件；25 用例 [现状锁]+[变异验证] 双档，collect 25≥8）；零补点名零 rerun（INFRA-1697 预写实战验证）；Board Sync run 44197552067 `✓ squash 合并 PR #734` @23:14:35Z 夹逼 mergedAt 23:14:34Z，committer=GitHub；Branch Cleanup 随动清执行分支 |
| 刀5-CO 收档单（本包载体） | 见本包落仓 PR（工单卡去向表 CO 行回填） | —（本包合入时点） | —（本包合入 commit） | board-sync 直合（预期） | 纯 evidence/ 新建单 |

豁免注记：本刀无裁定豁免件、无会话直开件、无 CLOSED-unmerged 废案——前门链施工件 2/2 全直合（零人工合并实证＝Board Sync run 44183173254 日志 21:46:15Z `✓ squash 合并 PR #732（ruleset 放行门绿 + 前门链 + MERGE_TOKEN；P8-M7 旁路红检留痕：门表外零红实例）`、run 44197552067 同形态 `✓ squash 合并 PR #734` @23:14:35Z＋两 merge commit committer=GitHub）；收档单第 3 件在途即本包。串行纪律成立（详见第六节跨区件一）：#732 MERGED（21:46:14Z）＜ #733 点名（22:38:36Z）＜ #734 MERGED（23:14:34Z）＜ CO 点名（本包合入链）——任意时刻在途工单 ≤1。

---

## 第二节：G1-G4 红绿双时点判据复核表

红拍引用源＝开工证据包 `.mission-research/knife5-548/baseline-2026-11-18-knife5.md`（基线 main@e3b457c，2026-11-18 本地实测；f1 现场复跑全绿留痕同卷 §8）。绿拍＝main@0a00afc 现场复跑（2026-11-17T23:57:10Z → 2026-11-18T00:00:50Z 快照窗内，`.venv/bin` 绝对路径，全部命令+退出码）。**退役删除面行注明「缺席=设计内，M2 特征化缺席锁＋防复活三源承接」，不按回归计**（check_droid_review 32、h1 削减类 42）。

| 判据 | 命令口径 | 红拍（基线 e3b457c） | 绿拍（main@0a00afc） | 判 |
|------|---------|---------------------|---------------------|---|
| **G1① 特征化面（新增）** | `.venv/bin/python -m pytest tests/test_mpub_retirement_characterization.py -q --no-header` | 文件不存在（main@e3b457c 时代未创建） | **25 passed，rc=0**；collect **25** ≥8（[现状锁] C1-C6＋[变异验证] C7×4 双档；挂账⑦ 封顶披露四不变量＋台账 cleared 形状锁＋防复活三源引用） | ✓（0→25） |
| **G1 集A（11 文件，services.yaml `test`）** | `.venv/bin/python -m pytest <11 件> -q --no-header` | 逐文件 collect：37/8/5/111/100/13/27/17/35/**50**（check_droid_review 32 属退役删除面现值） | **386 passed in 10.60s，rc=0**；逐文件 collect **37/8/5/111/100/13/27/17/35/8/25（新增）**——与基线逐文件相等只增不减；h1 50→8＝**M1 白名单五削减类整类删除，缺席=设计内，M2 特征化缺席锁（TestMpubRetiredSurfaceAbsent 6 测）＋防复活三源承接，非回归** | ✓ |
| **G1② 既有四件（shell_contract/kick_after_qg/pr_rollup/auto_resolve）** | 同上口径四文件合跑 | 26/12/3/51＝92 passed（baseline §2/§8 实测） | **92 passed in 7.22s，rc=0**（26/12/3/51 与基线逐文件相等） | ✓ |
| **G1③ T-P4 安全网（h1 两保留类）** | `.venv/bin/python -m pytest tests/test_h1_alwayscheck_earlyexit.py -q --no-header` | TestAggregateAlwaysCheck＋TestCiOkDecoupledFromDroidPoller 在 50 测全集内（baseline §8 h1=50） | **8 passed，rc=0**＝两保留类全数在位（6+2），五削减类缺席=设计内（同上承接口径） | ✓ |
| **G1② 补充（kick_segment+wrapper）** | 两文件合跑 `-q` | 13 passed（baseline §8） | 13 passed（8+5，在集A 386 内同窗复跑绿） | ✓ |
| **G2 台账对账（Mac 侧 plans.json，f5）** | `.venv/bin/python …/70369b3f…/scripts/verify_ledger.py`（Mac 侧台账，f5） | **rc=0**：ledger OK: 16 modules, 196 unique death codes, gaps=21, plans=16 (done 16)（baseline §3 开工实测） | **rc=0 同口径**（f5 销账后复跑＋本包快照窗复跑同值：16 modules/196 codes/21 gaps/16 plans done）；M-PUB trace 13 条与 modules.json death_codes 11 码集合相等保持（剥 `M-PUB:` 前缀滤待补①②口径，verify_ledger.py:33/:186-203 裁定） | ✓ |
| **G2 仓内台账形状锁** | `pytest tests/test_publish_findings_disclosure_ledger.py -q` | 37 passed（baseline §2） | **37 passed**（集A 内同窗 rc=0；kick_rerun_missing_target cleared＋锚 :228 形状由 M2 TestLedgerClearedShapeLock 双向锁定） | ✓ |
| **G3① 边界不变量（diff 白名单）** | `git diff e3b457c..0a00afc --name-only`＋硬边界专项 diff | —（红拍口径=N/A） | 全 mission diff 恰 **12 件**＝M1 11 件∪M2 1 件（逐一 ⊆ 各单白名单）；**硬边界件专项 diff=0 字节**（`.github/workflows/droid-review.yml`／`actions/droid-review-aggregate/action.yml`／publish_findings.py 双树／`.evolution/mirrors.toml`／刀2 硬化六件——实测 diff 输出 0 字节）；`check_zero_red.sh` 文件 blob e65e680 保持（git rev-parse e3b457c 与 HEAD 逐位相等） | ✓ |
| **G3② 红线 pin（刀2 裁定链）** | `pytest tests/test_exception_catcher.py::TestRedlineUntouched -q --no-header` | 1 passed（pin 绿，e3b457c 基线） | **1 passed，rc=0**（ZERO_RED_BLOB=e65e680 保持；本地绿＋CI run 44181999635 pytest 投影绿双证） | ✓ |
| **G3③ NEVER-break＋防复活三源** | `pytest tests/test_droid_review_lead_workflow.py::TestShellContractsUnchanged tests/test_droid_review_lead_workflow.py::TestShellArtifactPatternLead -q`；`pytest tests/test_merge_dependency_dag_contract.py tests/test_ci_structure_contract.py tests/test_livetruth_probes_contract.py -q` | NEVER-break 9 测绿＋防复活三源绿（baseline 时代既有面） | **9 passed rc=0**＋**116 passed rc=0**（TestMergeDependencyDag::test_ci_ok_does_not_poll_droid_review 断言 :664／test_ci_structure_contract.py :622/:642／livetruth T1-04 :419-431——退役后恒真＝防复活锁原样保留） | ✓ |
| **G4① 台账载体** | 仓内 `scripts/droid_review/cross_module_findings.json`＋disclosure_ledger 37 测 | entries=2，open=2（contract_validation＋kick_rerun_missing_target，baseline §6） | **open=1**（仅 contract_validation＝M-DAR/刀4 owning 不动）；kick_rerun_missing_target **status=cleared**＋evidence_anchor 含 `droid-review.yml:228`＋销账注记含 PR #732；六键 schema 绿（37 测锁） | ✓（2→1 open） |
| **G4② T-P2 双锁** | `pytest tests/test_kick_shell_call_segment.py tests/test_droid_review_publish_wrapper.py -q` | 合跑 13 passed（baseline §8） | **13 passed rc=0**（kick :228 显式红语义双锁保持） | ✓ |
| **G4③ 退役窗口销账** | 缺席普查（ls/rg）＋缺席锁＋防复活三源 | 双胞胎两路径在场（304 行/14126B/sha256 fadd0849 字节一致，baseline §4）；`rg poller_harness` 全仓活面命中 | 双胞胎两路径＋tests/test_check_droid_review.py＋tests/poller_harness.py **main 全缺席（缺席=设计内）**；`rg POLL_CONTRACT_PATH` 活面零命中；modules.toml 双胞胎行零（仅 :62 provenance 行）；source-of-truth.md `check_droid_review`/`497fc88b` 零命中；architecture.md :37 词零；`rg -l poller_harness` 活面仅剩 pyproject.toml:92 注释行（工单 R3/G4② 豁免面，移交 CO 尾巴册）——缺席由 **M2 TestMpubRetiredSurfaceAbsent 缺席锁＋防复活三源**承接 | ✓ |
| **G4④ 三 NEVER-break＋排程表保持项** | TestShellContractsUnchanged 类＋check_zero_red 35 例＋merge_dependency_dag :659-666 | 三保持项绿（baseline 时代） | 9 测＋35 例＋:664 断言全绿（上两行同窗复跑）；随修10 承载 PR=#732 已 MERGED（刀1 死因码随修去向落地） | ✓ |

红拍字面（baseline §1-§8，2026-11-18 本地时）：main=e3b457c 三方一致、G 九文件 334 passed、双胞胎 sha256 fadd0849 在场、台账 open=2、verify_ledger rc=0。同命令绿拍全数转绿/保持/只增不减，红绿双时点成立；退役删除面以缺席锁+防复活三源承接，零回归计。

---

## 第三节：执行证据三件套（逐单：工单号+点名评论 id+executor run 号）

| 单 | 工单 | 点名评论（初） | executor run（初） | 补充点名/补单 run | frontdoor run（受理面） | 三件套判 |
|----|------|---------------|-------------------|------------------|------------------------|---------|
| 刀5-M1 主修单 | **#731**（created 2026-11-17T20:21:48Z，author=hdot123，CLOSED COMPLETED 自动） | **6959946154**（20:23:37Z，OWNER，首行 `@droid developer --`，👍 20:23:59Z） | **44168889819**（repository_dispatch 20:24:01Z → success 20:52:24Z，历时 ~28.5min；payload 校验行 `task_id=gh-731-6959946154`） | **fix1＝6961418647**（21:24:10Z，OWNER，B 案裁定 R9 回滚指令，👍 21:24:28Z）／补单 run **44179492990**（21:24:31Z → success 21:41:19Z，~17min，task_id=gh-731-6961418647） | 44168836285（20:23:43Z success，六闸+dispatch）／fix1 受理 run **44179443017**（21:24:13Z success） | 齐（初单+补单双套） |
| 刀5-M2 特征化单 | **#733**（created 2026-11-17T22:37:42Z，author=hdot123，CLOSED COMPLETED 自动） | **6963060604**（22:38:36Z，OWNER，首行 `@droid developer --`，👍 22:39:03Z） | **44192109983**（repository_dispatch 22:39:05Z → success 23:06:47Z，历时 ~27.7min；payload 校验行 `task_id=gh-733-6963060604`） | 无（零补点名——INFRA-1697 预写规避门红） | 44192047519（22:38:41Z success，六闸+dispatch） | 齐 |
| 刀5-CO 收档单 | 本包落仓工单（铸单后回填） | 本单点名评论（发出后回填） | 本单 executor run（接单后回填） | — | — | 回填制（本包正本在点名文本内，工单正文含验收判据） |

task_id 三面核验（接单判据）：三 task_id（gh-731-6959946154／gh-731-6961418647／gh-733-6963060604）均 ① run log `✓ Payload validated: kind=github-frontdoor task_id=…` 行 ② 执行分支名含 task_id 全串（gh-731-6959946154-knife5-m1／PR body fix1 节登记新 task_id／feat/gh-733-6963060604-mpub-retirement-characterization）③ PR body 首行/fix1 节 task_id 一致。注：repository_dispatch 型 run displayTitle 恒 `droid-task`（workflow 无 run-name 块），按三面口径核验。**零手动 dispatch：mission 窗（2026-11-17T19:23Z → 快照窗尾）Droid Task Executor 全部 run 逐单核验 event∈{repository_dispatch, pull_request_target}＝3 单全链（20:24:01Z／21:24:31Z＝fix1、22:39:05Z）＋合并后回执 2 次（21:46:17Z/23:14:38Z pull_request_target）；event=workflow_dispatch 型 executor run＝0（窗内全部 workflow_dispatch run 均为 Board Sync 自动合入管线，点名式 dispatch 零发生）。**

---

## 第四节：点火判据四条回执（每单硬判）

| # | 判据 | 刀5-M1（#731） | 刀5-M1 fix1（#731 补单） | 刀5-M2（#733） | 判 |
|---|------|---------------|--------------------------|---------------|---|
| 1 | 点名已发（人类身份+首行命令格式） | 评论 6959946154，user.login=hdot123（User），author_association=OWNER，首行 `@droid developer --` | 评论 6961418647，hdot123，OWNER，首行同格式 | 评论 6963060604，hdot123，OWNER，首行同格式 | ✓✓✓ |
| 2 | 执行器自行接单 | frontdoor run 44168836285 六闸过 → repository_dispatch → run 44168889819（24s 后接单，零手动 dispatch，task_id 三面在案） | frontdoor run 44179443017 → dispatch → run 44179492990（18s 后接单，task_id=gh-731-6961418647 三面在案） | frontdoor run 44192047519 → dispatch → run 44192109983（29s 后接单，task_id 三面在案） | ✓✓✓ |
| 3 | run 号可查 | 44168889819（conclusion=success，gh run list/view 可复核） | 44179492990（conclusion=success，同口径） | 44192109983（conclusion=success，同口径） | ✓✓✓ |
| 4 | 点名模型经 CF 网关真消耗（机器证据口径） | 「Assert factory_credits (BYOM-only)」步 GREEN：`usage.factory_credits=0 — inference routed via BYOM gateway; input_tokens=58473 output_tokens=83176`；BYOM_MODEL=custom:DeepSeek-V4.1-Flash-Go | 同步 GREEN：`usage.factory_credits=0 — inference routed via BYOM gateway; input_tokens=34709 output_tokens=37551`；BYOM_MODEL 同 | 同步 GREEN：`usage.factory_credits=0 — inference routed via BYOM gateway (not Factory-billed); input_tokens=62320 output_tokens=70530`；BYOM_MODEL 同 | ✓✓✓ |

网关侧日志＝大哥亲验面，非 mission 验证面（mission.md 双轨裁定）；机器证据三 run 全 GREEN，无缺失。CO 收档单四条回执随本包前门链收敛后按同口径补录（第三节 CO 行回填制）。

---

## 第五节：尾巴登记册（未了事项+去向+责任席）

| # | 尾巴 | 去向 | 责任席 |
|---|------|------|--------|
| 1 | **#548 计划卡处置**（关单/销项）呈大哥裁定——收档包第六节呈建议形态（含销账全景四件闭环依据） | f7 呈裁后执行；裁定留痕后关单。非裸挂——去向载体＝第六节 CO-548 行＋f7 | 大哥裁定（f7 呈裁） |
| 2 | **CO 收档单三件套＋PR/mergeCommit 回填**（工单号/点名评论 id/executor run 号/承载 PR/mergeCommit） | 本包第三节/第一节 CO 行回填制——铸单+点名+接单+直合后逐格回填 missionDir closeout/ 母版；落仓副本 CO 行=披露式占位（本包自带声明） | closeout-worker（f6 本席，回填时点=本单前门链收敛后） |
| 3 | CF 网关侧日志亲验（三 run factory_credits=0 机器证据已判过，网关侧为大哥亲验双轨面） | 大哥亲验后告知结果；非 mission 验证面，不阻塞收档 | 大哥 |
| 4 | `scripts/check_zero_red.sh:15` 头注残留叙事（B 案裁定移交面：blob e65e680 保持，R9 撤销；残留叙事按 action.yml:6 先例登记） | 呈大哥晨间裁定是否补授权单修 pin（刀2-MQ-A 先例：修 pin 须补授权单）；单件登记 evidence/m2-m1-fix1.md 尾巴节＋本册第 4 行 | 大哥裁定（刀2 裁定链面） |
| 5 | `pyproject.toml:92` poller_harness 过期注释（M1 工单正文 R3/G4② 明示豁免的非白名单文件；`rg -l poller_harness` 活面唯一残留） | 清理需新前门单（非刀5 白名单面）；登记移交，随 M-GOV 面走 | M-GOV（新前门单承接） |
| 6 | `docs/governance/source-of-truth.md` 陈旧 md5 类登记残留与 `fullstack-test-plan.md` 三处（:102/:347/:533）过期叙述 | M1 引用面清理已消解 `497fc88b`/六处双胞胎行（`rg` 零命中实测）；fullstack-test-plan 三处为冻结历史文档，M3 原判移交 M-GOV（登记即可） | M-GOV |
| 7 | `actions/droid-review-aggregate/action.yml:6` 轮询历史叙事头注（Scope Guard 零 diff 保不动） | 残留叙事登记移交面（刀5 Scope Guard ③节逐字守口径）；处置随 M-GOV 面 | M-GOV |

（#4/#5/#6/#7 四项＝M1 残留叙事完整清单（m2 scrutiny 2026-11-18 口径），去向逐条标注无裸挂；#6 中 fullstack-test-plan 三处与 #7 action.yml:6 均为「保持不动面」原样登记。）

---

## 第六节：工单卡去向表（本刀工单逐张：关单/转挂/保留+理由）＋#548 处置建议

| 卡 | 物 | 三选一 | 去向/依据 |
|----|----|--------|----------|
| CO-731 | #731 刀5-M1 主修单工单卡 | 已关（自动） | PR #732@51b69d0 MERGED 后 GitHub 自动关单（CLOSED COMPLETED 现场核验，INFRA-1696 linkback 腿）；板面行 PVTI_lAHODy384c4BqfEzzhJnh-M 类别=开发 写入+读回在案；关单已成立无需再动 |
| CO-733 | #733 刀5-M2 特征化单工单卡 | 已关（自动） | PR #734@0a00afc MERGED 后自动关单（CLOSED COMPLETED @23:14:38Z＝merge+4s 现场核验，INFRA-1697 linkback 腿）；板面行 PVTI_lAHODy384c4BqfEzzhJpl4I 类别=开发 写入+读回在案 |
| CO-CO | 刀5-CO 收档单工单卡（本包载体） | 施工完即关 | 本刀工单默认去向＝施工完即关；PR 直合 MERGED 后自动关单随前门链成立，不做额外人工关单动作；板面行随 board-sync 滚动 |
| CO-548 | #548 刀5 计划卡 | **待裁定（f6 呈裁动作，见下方建议）** | 刀5 交付面全合入（#732/#734＋本包）+销账四件闭环+台账 rc=0+收档包在案——处置建议见下；板面两字段滚动（Status→已验收、Formal Dispatch→已收口）与关单动作均属 f7 |

### 跨区件一：串行纪律时序链表（VAL-K5-CROSS-001）

| 时点（UTC，逐单时戳） | 事件 | 证据面 |
|---|---|---|
| 2026-11-17T20:23:37Z | #731 点名（评论 6959946154） | gh api comments 实测 |
| 2026-11-17T20:24:01Z | M1 executor run 44168889819 接单起跑 | repository_dispatch |
| 2026-11-17T21:24:10Z | #731 fix1 补点名（评论 6961418647，B 案裁定，同一在途单） | gh api comments 实测 |
| 2026-11-17T21:24:31Z | fix1 executor run 44179492990 接单起跑 | repository_dispatch |
| **2026-11-17T21:46:14Z** | **#732 MERGED**（Board Sync run 44183173254 @21:46:15Z `✓ squash 合并 PR #732` 夹逼） | mergeCommit 51b69d0，committer=GitHub |
| 2026-11-17T22:38:36Z | **#733 点名**（评论 6963060604）——晚于 #732 MERGED 52min | gh api comments 实测 |
| 2026-11-17T22:39:05Z | M2 executor run 44192109983 接单起跑 | repository_dispatch |
| **2026-11-17T23:14:34Z** | **#734 MERGED**（Board Sync run 44197552067 @23:14:35Z 夹逼） | mergeCommit 0a00afc，committer=GitHub |
| 2026-11-18（本包链） | **CO 点名**（本包落仓工单点名）——晚于 #734 MERGED | 铸单后逐格回填本表 CO 行 |

时序链判定：**M1 MERGED（21:46:14Z）＜ M2 点名（22:38:36Z）＜ M2 MERGED（23:14:34Z）＜ CO 点名（本包链）** ✓；mission 窗内 droid-task.yml event=workflow_dispatch run＝**0**（第三节零手动 dispatch 普查同源）；fix1 属同一在途单 #731 的补点名（串行在途 ≤1 不破——初单 run 20:52:24Z success 收束后 32min 才发补点名，全程仅 #731 一张卡在途）；任意时刻在途工单 ≤1 ✓（gh timeline 逐单核验：#731 卡 20:21→21:46、#733 卡 22:37→23:14，两卡在途窗零重叠）。

### 跨区件二：销账全景四件闭环表（VAL-K5-CROSS-002）

| 销账件 | 载体 | 判据锚点汇总 | 闭环状态 |
|---|---|---|---|
| ①退役窗口（双胞胎+测试面+引用面+引用文档） | M1 PR #732@51b69d0 | diff `e3b457c..51b69d0` 恰 11 件⊆白名单；硬边界专项 diff=0；双胞胎/删除测试件 main 缺席；`rg POLL_CONTRACT_PATH` 零；modules.toml 双胞胎行零；source-of-truth 六处零；M2 TestMpubRetiredSurfaceAbsent 缺席锁承接 | ✅（VAL-M1-001/002 passed） |
| ②刀1 挂账⑦ round_cap_bypass_publish | M2 PR #734@0a00afc＋f5 plans.json ⑦ 段 | TestCappedBranchDisclosureCompleteness 四不变量（零 inline/全量 terminal summary/round marker 单调/needs-human）＋对照组＋TestCapAnchorStructureLock（:117/:1026/:1031/:1233 def/:1241 docstring/:1600-1608）＋变异验证 2 例；plans.json ⑦ 销账段带「MERGED@0a00afc…」PR 锚＋重评估结论「防线在案，封顶场景零静默抑制，挂账销账」 | ✅（VAL-M2-002＋VAL-LED-001 passed） |
| ③仓内台账条目 kick_rerun_missing_target | M1 PR（仓内 cross_module_findings.json）＋f5 plans.json ⑧ 段 | status open→cleared＋evidence_anchor droid-review.yml:228（:218→:228 重钉）＋销账注记含 PR #732；T-P2 双锁 13 测绿；plans.json ⑧ 补锚段「droid-review.yml:218→:228」grep=1 | ✅（VAL-M1-004＋VAL-LED-001 passed） |
| ④刀1 挂账⑪ poller_stale_check_race | f5 plans.json ⑪ 段（防线随退役窗口收敛） | plans.json ⑪ 销账段带「MERGED@51b69d0…」M1 退役 PR 锚＋缺席锁 TestMpubRetiredSurfaceAbsent（6 测）＋三源反断言承接注记（TestMergeDependencyDag::test_ci_ok_does_not_poll_droid_review :664／test_ci_structure_contract.py :622/:642／livetruth T1-04 :419-431）＋重评估结论「防线随退役窗口收敛，三源反断言承接」；三源本包同窗复跑 116 passed | ✅（VAL-LED-001 passed） |

四件闭环汇总判定：全部闭环；台账收口复核＝verify_ledger.py **rc=0**（16 modules/196 unique death codes/gaps=21/plans=16 done，快照窗实测）；#548 关单建议依据＝本表＋第二节 G1-G4 逐项过线。

### 跨区件三：退役后主链健康（VAL-K5-CROSS-003）

| 面 | 判据 | 实测 | 判 |
|---|---|---|---|
| M1 PR #732 三门 | ruleset 23079535 投影（quality-gate／substrate-gate-suite／ci-ok）在该 PR 全绿 | statusCheckRollup：quality-gate SUCCESS／substrate-gate-suite SUCCESS／ci-ok SUCCESS（pytest/test-groups/guards/e2e-tests 等投影全绿；cancel-on-pr-closed 等 SKIPPED 属分支常态形态） | ✓ |
| M2 PR #734 三门 | 同上 | quality-gate SUCCESS／substrate-gate-suite SUCCESS／ci-ok SUCCESS（同形态） | ✓ |
| 直合腿 | board-sync 门绿直合成立本身即证明 | Board Sync run 44183173254/44197552067 `✓ squash 合并` 日志＋committer=GitHub（第一节豁免注记同源） | ✓ |
| M2 后 main 最近 CI | M2 合入后 main 分支最近一次 CI run success | **CI run 44197629453（push，2026-11-17T23:14:37Z）conclusion=success**（main@0a00afc）；Quality Gate 随后 44198331150（23:19:19Z）亦 success | ✓ |

退役未破坏主链判定成立：CI/QG 于 main@0a00afc（退役+特征化全量落地帧）双绿。

**#548 计划行处置建议（呈裁形态——关单/销项归大哥裁定，本包只呈建议）**：

- **事实面**：①交付全量在 main——M1（#732@51b69d0）＋M2（#734@0a00afc）＋本收档包；②验收面 G1-G4 红绿双时点全绿（第二节）＋销账全景四件闭环（跨区件二）＋verify_ledger rc=0（16 modules/196 codes 口径保持）；③前置 #547（刀4）已 CLOSED COMPLETED（2026-11-17T18:09Z）；④#548 本体现为 OPEN；⑤退役后主链健康（跨区件三：#732/#734 三门绿＋M2 后 main CI run 44197629453 success）。
- **建议**：**关单（close as completed）**。依据＝验收正本（#548 正文②节＋方案 §四 G1-G4 叠加 P1-P15 补正覆盖层）逐条过线且退役窗口逐项销账闭环，刀3/刀4 先例 #546/#547 同形态处置（均 CLOSED COMPLETED）。板面侧建议随关单同步滚动：Status=已验收（771420f5）、Formal Dispatch=已收口（0d620e37）。
- **替代项（如大哥另有裁量）**：保留挂账观测（不关单）——理由面不足：全部验收判据已绿且无遗留阻塞项（尾巴登记册七项均非 #548 范围内阻塞，移交面各归其席）；销项（转 Cancelled）不建议——与「验收全过」事实不符。

去向前置声明：#731/#733 两张工单卡已随合入自动关闭（平台机制），去向表记录终态；#548 关单属 f7 呈裁面动作，本包只呈建议不执行。

——本包六节齐＋三跨区件在案。收档成立判定：①②③节缺一不成立（三件套/双时点表/PR 终态逐件在案）；⑤节尾巴全标注去向无裸挂；第四节四判据三单全 ✓；三跨区件（时序链/销账四件闭环/主链健康）逐表在案。**CO 行回填完成后本包即为终版**（落仓副本 CO 行=披露式占位；终值以 missionDir closeout/ 母版回填为准）。
