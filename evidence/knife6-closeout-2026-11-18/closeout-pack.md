# 刀6 收档包（M-MERGE＋M-CAP 串行施工 · 前门链点火 · 六节正本）｜2026-11-18

> **收档声明**：本包为刀6 M-MERGE＋M-CAP 串行施工 mission（计划行 **#549**，mission id 24569c6c-db96-44d7-a193-c5b6324f9ea8，Mac 本机）的收档成件，按收档规矩 v1＋补强条款（`library/closeout-rules.md`）与刀5 正本形态出包，六节：①PR 终态表②G 红绿双时点判据复核表③执行证据三件套④点火判据四条回执⑤尾巴登记册⑥工单卡去向表；第六节随附四跨区件（串行时序链表/全刀终态零交集与逐字保持汇总表/退役后主链健康与普查表/停手与事故记录对账）＋对账三档（#673–#687 全串对账表/#549 处置建议/附A–D 声明面）。
> **施工唯一通道**：全部仓内变更经前门链（[工单] Issue → hdot123 人类点名 → 前门六闸 → 执行器 run（自托管 runner arc-pve-02 pod，模型经 BYOM 网关走 CF，路由名 dynamic/droid-review）→ PR → 门绿 board-sync 直合）；零人工合并、零手动 dispatch、worker 零碰代码。
> **串行裁定**：并行两 PR 改串行＝点火裁定1，本包排程与全部时戳按串行如实记载，不把串行交付说成并行成功。
> **台账面**：M-CAP 方案台账（plans.json 12 码＋待补①，随修 1＋挂账 12）与 M-MERGE 十码处置去向在方案正本页登记，不在本刀施工面（本刀零触碰 plans.json/modules.toml；挂账去向刀位汇总见第五节第 8 行）；刀内新增挂账仅尾巴登记册所列各条。
> **红帧读数分诊口径**：本刀全部红帧均已定性——M1b 直合腿 board-sync 失败帧 2 次（05:28:45Z/05:29:15Z run 44244527723/44244580916）经自愈链自动立卡 **#742**（05:29:18Z）并走 gh_retry 兜底腿于 05:30:52Z 直合成功，PR 终态 MERGED，卡为观测跟踪态（open），处置归大哥不并入本刀；执行器/判据面零红帧；无未定性红帧。
> 自报数字均以平台 API 实况复核（快照窗 **2026-11-18T07:21:45Z → 07:34:41Z**；写前复核口径）。证据面源档＝`.mission-research/knife6/`（assembly-pack/gate1-verdict/m1a-evidence/m1b-evidence/m3-evidence/incidents，不入仓），本包为仓内正本。

---

## 快照表头（时点入表头）

| 项 | 值 |
|----|----|
| 快照窗 | **2026-11-18T07:21:45Z → 07:34:41Z**（UTC，本包活体验证窗）；各单初验时点以各自证据档标注为准（M1a@5a5e48e / M1b@3411af6 / M3@cc69c44） |
| main tip | `cc69c4414c71d94698b855f63ab9df668fa33b8c`（#744 squash @2026-11-18T06:58:16Z；本地 HEAD/origin/main/追踪 ref 三方一致实测 `git rev-parse HEAD origin/main` 同值） |
| 开工基线 | `c3b961248f33c856d0ac67f7efe8a32bdc2d611f`（刀5-CO #736 合入帧；闸1 基线复核留档 assembly-pack §10，VAL-GATE1-003 ✅） |
| 普查数（快照窗实测，口径＝open 且非 PR） | open PR=**0**／open issue（不含 PR）=**34**／远端分支=**1**（唯一=main；三单执行分支 404 实证清讫） |
| 闸1 放行 | 大哥 2026-11-18 明示（A 案「关闭啦」）后 M1a 开工；#548 由大哥本人亲关（CLOSED COMPLETED@2026-11-18T03:25:05Z，裁定留痕在卡；M1a worker 幂等未重关，留痕 gate1-verdict 补遗节＋incidents.md INC-2） |
| runner | arc-pve-02-runner-klmk7/q7tcb/ztqms（各时点实测 status=online） |
| 数据面 | gh 只读（pr/issue/api/runs/comments/reactions）+ 本地 `.venv` 判据复跑 + PyYAML 步骤级比对 + git 只读；gh 写操作仅限本包落仓工单与点名（经前门链） |

---

## 第一节：PR 终态表（本刀全部工单＋承载 PR＋mergeCommit＋直合注记）

| 工单 | 承载 PR | mergedAt（UTC） | mergeCommit | 合入腿 | 注记 |
|------|---------|-----------------|-------------|--------|------|
| #738（刀6-M1a 主修单：M-MERGE 看板点名通道——T1 mutation 形状锁＋T2 不可合卡负对照＋enrich 过滤/第五态行/token 预检诊断段） | #739 | 2026-11-18T04:30:31Z | `5a5e48ea2dee2285f936117cd575e87786c1775b` | board-sync 直合 | diff `c3b9612..5a5e48e` 恰 3 件 ⊆ M1a 白名单 3 件（merge-board.yml/merge_board.sh/test_merge_board.py）；合入 run 44237804510（04:30:33Z success，committer=GitHub）；首帧直合一次过（窗内零失败帧）；插曲＝Fixes linkback 误指计划行镜像 INFRA-1564 → #549/INFRA-1564 过早翻完成（INC-1，已双向纠正见 incidents.md），代码面零影响；工单 #738 CLOSED COMPLETED@04:42:52Z |
| #740（刀6-M1b 主修单：M-MERGE FIFO 读闸降级改判——T3 原子置换＋双面谓词摘除 parity＋T4 六组回归网＋1.1④ 注释锚） | #741 | 2026-11-18T05:30:52Z | `3411af679fda3cb5c9294d7e800ae5fdc664f4b0` | board-sync 直合（事件腿 2 失败帧→#742 自愈卡→gh_retry 兜底腿成功） | diff `5a5e48e..3411af6` 恰 6 件 ⊆ M1b 白名单 6 件；合入 run 44244778305（05:30:55Z success，committer=GitHub）；红帧分诊见包头口径；工单 #740 CLOSED COMPLETED@05:30:56Z（Fixes INFRA-1701 正确指向自身镜像，INC-1 规程无复发）；陈旧锚 TestStuckGreenBackstop 已在单内换 TestInfraWatchRetired 替代面＋退役注记（锚勘误登记） |
| #743（刀6-M3 单 PR：M-CAP 并发闸语义对齐——S1 docstring＋S2 登记节＋T1/T2/T3 测试＋R9 max_inflight_prs 1→2） | #744 | 2026-11-18T06:58:16Z | `cc69c4414c71d94698b855f63ab9df668fa33b8c` | board-sync 直合 | diff `3411af6..cc69c44` 恰 6 件 ⊆ M3 白名单 6 件（含 R9 裁定新增件 .evolution/config.yml 仅 :26 值行）；合入 run 44255268046（06:58:19Z success，committer=GitHub）；合入后 main Board Sync run 44255703936/44255570934 success；工单 #743 CLOSED COMPLETED@06:58:19Z（Fixes INFRA-1703 自身镜像）；判字冲突一处裁定留痕（label-first 小写口径，PR 描述在案） |
| 刀6-CO 收档单（本包载体） | 见本包落仓 PR（工单卡去向表 CO 行回填） | —（本包合入时点） | —（本包合入 commit） | board-sync 直合（预期） | 纯 evidence/ 新建单（刀5 #735 极简形态） |

豁免注记：本刀无裁定豁免件、无会话直开件、无 CLOSED-unmerged 废案——施工件 3/3 全直合（零人工合并实证＝三 PR merge committer 均=GitHub＋board-sync 直合 run 日志）；收档单第 4 件在途即本包。**串行纪律成立**（详见第六节跨区件一）：#739 MERGED（04:30:31Z）＜ #740 Issue created（04:55:57Z）＜ #741 MERGED（05:30:52Z）＜ #743 Issue created（06:11:40Z）＜ #744 MERGED（06:58:16Z）＜ CO Issue created（本包链）——任意时刻在途工单 ≤1。

---

## 第二节：G 红绿双时点判据复核表

红拍引用源＝各单证据档（`.mission-research/knife6/m1a-evidence.md` §四/§五、`m1b-evidence.md` §四/§五、`m3-evidence.md` §四；各自时点标注在案）。绿拍＝本包快照窗（07:21:45Z → 07:34:41Z）在 **main@cc69c44** 现场复跑，全部命令＋退出码实录（附D 为可复跑清单）。判据口径＝两方案 G 线正文＋补正适配层（装配包 §2 合并消费）；M-MERGE G 线（M1a/M1b 两单分担）与 M-CAP G 线（M3 单）红绿双时点逐条如下。

| 判据 | 命令口径 | 红拍（各单基线） | 绿拍（main@cc69c44 快照窗复跑） | 判 |
|------|---------|-----------------|-------------------------------|---|
| **G-M1A① T1 mutation 形状锁** | `pytest tests/test_merge_board.py -k "mutation_input" -q` | 零用例（基线 c3b9612 时代 T1 未建；m1a 证据 §四 collect 计数面 3 用例为 M1a 新增） | **3 collected，7 passed**（与 IronRule 合跑 rc=0）——三用例名钉死：test_add_item_mutation_input_shape / test_update_item_mutation_input_shape / test_delete_item_mutation_input_shape | ✓（0→3） |
| **G-M1A② T2 不可合卡负对照** | 同上 `-k "mutation_input or IronRuleDispatch"` | 基线 4 passed（铁律既有面，m1a 补遗节开工基线） | **7 passed，rc=0**（TestIronRuleDispatch 4 用例含头卡不可合→点名尾卡负对照＋enrich 过滤谓词直测） | ✓（4→7） |
| **G-M1A③ enrich 过滤＋第五态行** | `rg -n 'CONFLICTING' scripts/merge_board.sh`；`rg -n '⛔ 不可合' scripts/merge_board.sh` | rg CONFLICTING 零命中 rc=1（m1a 补遗节=施工前提实证） | CONFLICTING **4 命中 rc=0**（:14-15 头注/:233-241 enrich 谓词/:258-266 三分支/:277-281 filter_unmergeable）；⛔ 第五态行 **:348/:353 命中** | ✓ |
| **G-M1A④ token 预检步＋T5** | `rg -n "DISPATCH_TOKEN 预检" .github/workflows/merge-board.yml`；`pytest tests/test_merge_board.py::TestWorkflowContract tests/test_merge_board.py::TestIdleWithoutVars -q` | 预检步缺位（基线）；T5 8 passed（既有） | 预检步 **:61 命中**（checkout 与 reconcile 之间，X-OAuth-Scopes 三态＋::error:: 提示段 :117）；T5 **8 passed rc=0** | ✓ |
| **G-M1B① T3 新语义** | `pytest tests/test_pr_queue_controller.py tests/test_auto_merge_triage.py -q` | 基线=旧语义红面（T3 旧断言在旧实现上红——m1b §四反向探针 6 failed 实证） | **110 passed，rc=0**；三断言在位：test_green_without_labels_is_mergeable「三绿无标=mergeable」/test_labeled_non_head_is_mergeable_as_info_bit「持标非队头=mergeable（信息位）」/test_do_not_merge_stays_do_not_merge「do-not-merge 恒 do_not_merge」 | ✓ |
| **G-M1B② 谓词摘除＋parity** | `rg -n 'has_merge_queue\(pr\) and is_fifo_head\(pr\)'` 于 auto-merge-pipeline.yml＋auto_merge_triage.sh；`rg -n "has_merge_queue"` 同两文件；`pytest tests/test_auto_merge_workflow_contract.py -k TriageParity -q` | 谓词在位（基线旧实现=资格要求） | 摘除面 rg **零命中 rc=1**（期望 1）；谓词本体保留 **各 2 命中 rc=0**（信息位）；parity 锁 **1 passed rc=0**（heredoc 与 src 字节一致） | ✓ |
| **G-M1B③ T4 六组回归网** | `pytest tests/test_auto_merge_workflow_contract.py tests/test_auto_merge_pipeline_hardening.py tests/test_auto_merge_gate_contract.py tests/test_auto_merge_read_write_token_contract.py tests/test_auto_merge_escape_hatch.py -q` ＋ `pytest tests/test_fifo_trust_gates.py -q` | 基线全绿（回归网前提） | 六组 **174 passed rc=0**；fifo_trust_gates **20 passed rc=0**（共 194） | ✓ |
| **G-M3① G1 六件契约** | `pytest tests/test_inflight_cap_gate.py tests/test_evolution_scanner_dedup_inflight.py tests/test_record_dispatch.py tests/test_droid_task_executor.py tests/test_cap_guide_contract.py tests/test_droid_task_validate_guard.py -q --no-cov` | 施工前四件基线 284 passed（m3 §四） | **293 passed，0 skip，rc=0**（`-rs` 无 SKIPPED 行；executor 侧历史 1 skip=环境性 gh secret list 条件跳，Mac 侧实测 0） | ✓ |
| **G-M3② S1 docstring＋T3 锁** | `rg -n "label-first" src/infra_core/engine/inflight_cap.py`；`pytest tests/test_inflight_cap_gate.py -k docstring -q --no-cov` | 命中 0（旧 docstring 无 label-first，含旧口径 after dispatch——T3 先红实证） | rg **:984 命中**（mark_issue_release_pending docstring 域）；T3 锁 **1 passed rc=0**（label-first/fail-closed 在册＋after dispatch 负锁） | ✓ |
| **G-M3③ S2 登记节＋T1 契约＋R9** | `rg -n "并发闸基线登记" docs/guides/evolution-inflight-pr-cap.md`；`rg -n "max_inflight_prs: 2" .evolution/config.yml`；`pytest tests/test_cap_guide_contract.py -q --no-cov` | 登记节缺位；config :26 值=1 | 登记节 **:56 命中**（基线值 2/env 回退/droid-team- 组键/四接缝步骤名锚/改基线同 PR 更新约定四要素在册）；config **:26 值行=2 命中 rc=0**（diff 恰 ±1 行值面）；T1 契约 **3 passed rc=0** | ✓ |
| **G-M3④ T2 Validate 守卫行为锁** | `pytest tests/test_droid_task_validate_guard.py -q --no-cov` | 文件不存在（新建件） | **5 passed rc=0**（矩阵四行：合法卡 rc=0／缺 role rc=1+::error／无 stamp rc=1／错 stamp rc=1+HMAC ::error＋防漂移字面） | ✓（0→5） |
| **G-M3⑤ G5 相邻闸门零回归** | PyYAML 步骤级比对两版 droid-task.yml「Pre-flight (Linear Gate A)」/「Budget record (observe-only)」run/env/if；`git diff <base>..HEAD -- webhook-scripts/record-dispatch.sh`；`pytest tests/test_record_dispatch.py -q` | —（基线=3411af6 自身） | 快照窗复跑：两步六键 **IDENTICAL**（c3b9612 与 cc69c44 双时点一致）；record-dispatch.sh **零 diff**；**17 passed**（含于 293） | ✓ |

红拍字面（各单基线时点，证据档在案）：M1a 基线@c3b9612（rg CONFLICTING rc=1、T1 缺位）；M1b 基线@5a5e48e（旧语义+反向探针 6 failed）；M3 基线@3411af6（四件 284 passed 0 skip 健康）。同命令绿拍全数转绿/保持/只增不减，红绿双时点成立；退役删除面（infra-watch.yml）以缺席为设计内（#649 退役，TestInfraWatchRetired 替代锁定面 5 passed），不按回归计。

---

## 第三节：执行证据三件套（逐单：工单号＋点名评论 id＋executor run 号）

| 单 | 工单 | 点名评论（初） | executor run（初） | 补充点名/补单 run | frontdoor run（受理面） | 三件套判 |
|----|------|---------------|-------------------|------------------|------------------------|---------|
| 刀6-M1a 主修单 | **#738**（created 2026-11-18T03:45:15Z，author=hdot123，CLOSED COMPLETED@04:42:52Z） | **6968391052**（03:45:25Z，OWNER，首行 `@droid developer --`，👍 03:45:53Z） | **44232682553**（repository_dispatch 03:45:54Z → success 04:23:27Z，历时 ~37.5min ＜60min 帽；payload 校验行 `task_id=gh-738-6968391052`） | 无（零补点名） | 44232622361（03:45:24Z success）＋44232630160（03:45:28Z success） | 齐 |
| 刀6-M1b 主修单 | **#740**（created 04:55:57Z，author=hdot123，CLOSED COMPLETED@05:30:56Z） | **6969519360**（04:58:07Z，OWNER，首行 `@droid developer --`，👍 04:58:29Z） | **44240966214**（repository_dispatch 04:58:30Z → success 05:24:04Z，历时 ~25.5min；payload 校验行 `task_id=gh-740-6969519360`） | 无（零补点名） | 44240710601（04:56:05Z success）＋44240934470（04:58:11Z success） | 齐 |
| 刀6-M3 单 PR | **#743**（created 06:11:40Z，author=hdot123，CLOSED COMPLETED@06:58:19Z） | **6970876232**（06:21:32Z，OWNER，首行 `@droid developer --`，👍 06:21:52Z） | **44250779067**（repository_dispatch 06:21:53Z → success 06:49:54Z，历时 ~28min（droid 会话 ~26.6min）；payload 校验行 `task_id=gh-743-6970876232` @06:22:11Z） | 无（零补点名） | 44250745292（06:21:36Z success，六闸全过） | 齐 |
| 刀6-CO 收档单 | 本包落仓工单（铸单后回填） | 本单点名评论（发出后回填） | 本单 executor run（接单后回填） | — | — | 回填制（本包正本在点名文本内，工单正文含验收判据） |

task_id 三面核验（接单判据）：三 task_id（gh-738-6968391052／gh-740-6969519360／gh-743-6970876232）均 ① run log `✓ Payload validated: kind=github-frontdoor task_id=…` 行（Validate 步） ② 执行分支名含 task_id 全串（gh-738-6968391052/knife6-m1a-board-callout／droid/gh-740-6969519360-m1b-fifo-read-gate-reclassification／gh-743-6970876232-knife6-m3-mcap-gate-alignment） ③ PR body 首行 task_id 一致（三 PR body 实测）。**零手动 dispatch：本刀窗（2026-11-18T03:43Z → 快照窗尾 07:34:41Z）Droid Task Executor 全部 run 逐单核验**：event=repository_dispatch 型恰 3 次＝三单接单（03:45:54Z／04:58:30Z／06:21:53Z）＋event=pull_request_target 型 3 次＝合入后回执（04:30:35Z／05:30:55Z／06:58:19Z）；点名式 workflow_dispatch 型 dispatch run＝**0**（board-sync 类直合管线另计，非 executor 面）。

---

## 第四节：点火判据四条回执（每单硬判）

| # | 判据 | 刀6-M1a（#738） | 刀6-M1b（#740） | 刀6-M3（#743） | 判 |
|---|------|----------------|----------------|---------------|---|
| 1 | 点名已发（人类身份＋首行命令格式） | 评论 6968391052，user.login=hdot123（User），author_association=OWNER，首行 `@droid developer --` | 评论 6969519360，hdot123，OWNER，首行同格式 | 评论 6970876232，hdot123，OWNER，首行同格式 | ✓✓✓ |
| 2 | 执行器自行接单 | frontdoor 六闸过（44232622361/44232630160 success＋👍 03:45:53Z）→ repository_dispatch 03:45:54Z → run 44232682553 秒级接单（零手动 dispatch，task_id 三面在案） | 同链（44240710601/44240934470 success＋👍 04:58:29Z）→ dispatch 04:58:30Z → run 44240966214 接单 | 同链（44250745292 success 六闸全过＋👍 06:21:52Z）→ dispatch 06:21:53Z → run 44250779067 接单（Validate ✓ 06:22:11Z） | ✓✓✓ |
| 3 | run 号可查 | 44232682553（conclusion=success，gh run view 可复核） | 44240966214（conclusion=success） | 44250779067（conclusion=success） | ✓✓✓ |
| 4 | 点名模型经 CF 网关真消耗（机器证据口径） | 「Assert factory_credits (BYOM-only)」步 GREEN：`usage.factory_credits=0 — inference routed via BYOM gateway (not Factory-billed); input_tokens=102406 output_tokens=86030` | 同步 GREEN：`usage.factory_credits=0 — inference routed via BYOM gateway (not Factory-billed); input_tokens=123082 output_tokens=47960` | 同步 GREEN：`usage.factory_credits=0 — inference routed via BYOM gateway (not Factory-billed); input_tokens=69659 output_tokens=52297` | ✓✓✓ |

网关侧日志＝大哥亲验面，非 mission 验证面（mission.md 双轨裁定）；机器证据三 run 全 GREEN，无缺失。CO 收档单四条回执随本包前门链收敛后按同口径补录（第三节 CO 行回填制）。

---

## 第五节：尾巴登记册（未了事项＋去向＋责任席）

| # | 尾巴 | 去向 | 责任席 |
|---|------|------|--------|
| 1 | **#549 计划卡处置**（关单/销项）呈大哥裁定——本包对账三档呈建议形态（刀6 四单全绿收官＋#548 已 CLOSED COMPLETED@03:25:05Z＋#673–#687 零承接全保留 open） | 大哥裁定后执行；裁定留痕后关单。非裸挂——去向载体＝本包 #549 处置建议节＋f6 呈裁 | 大哥裁定 |
| 2 | **#673–#687 十五号挂账全串**（m-merge-judge 判定器修复系列，出处=计划行 #545；7 OPEN＋8 MERGED，零 #549 正文承接） | 全保留 open（对账表逐号在案，处置=不关不并）；7 张 OPEN 工单的修复施工归属其自身批次线（m-merge-judge），非刀6 权限面 | 大哥（m-merge-judge 批次线） |
| 3 | **CO 收档单三件套＋PR/mergeCommit 回填**（工单号/点名评论 id/executor run 号/承载 PR/mergeCommit） | 本包第三节/第一节 CO 行回填制——铸单＋点名＋接单＋直合后逐格回填；落仓副本 CO 行=披露式占位（本包自带声明） | closeout worker（f6 本席） |
| 4 | **自愈卡 #742（PR #741 帧）与 #737（PR #736 帧，刀5 帧）**：board-sync 事件腿直合失败自动立卡（#737@00:23:53Z 为刀5 帧先例，#742@05:29:18Z 为本刀 M1b 帧，失败帧 run 44244527723/44244580916 各 05:28:45Z/05:29:15Z）——两卡均 open 观测跟踪态，gh_retry 兜底后 PR 终态 MERGED | 硬化六件之「board-sync 事件腿直合失败」呈报在案（knife6-ops.md），处置归大哥不并入本刀；卡关闭/转挂由大哥裁 | 大哥（硬化面裁定） |
| 5 | **M-CAP 方案台账挂账 12 条**（12 码＋待补①：随修 1＋挂账 12；其中码4 concurrency_drop_no_redispatch/码8 fork_close_burst_displaces_release/码11 slot_release_run_red_permanent_loss/待补① job 级 e2e 四项→刀10 容量仲裁——刀10 现行定义=文档收口批，容量仲裁裁定悬空=M3.2 终审已登记 F6 事项）＋对抗衍生观测挂账 1 条（stale 回收结构化观测→M-OBS 刀9） | 方案正本页全登记（notion-schemes §三对账）；去向刀位在案不裸挂；容量仲裁二选一（刀10 扩容或拆专项刀）由大哥/orchestrator 裁 | 大哥＋M3.1（终审登记在案） |
| 6 | **M-MERGE 十码处置承接**（随修 3＝①②③已随 M1a/M1b 落地实证：①谓词摘除 rg 判据✅②token 预检步 rg✅③CONFLICTING 过滤 rg✅；挂账 7＝④-⑩→刀10 收口批，⑦ 带 M-REL 刀9 接缝注记） | 方案页 CALLOUT 5️⃣ trace 口径在案；十码挂账去向刀位已登记；M-PUB tier 裁定（归属权 M3.1，2026-11-06 大哥裁=schema 预留位无消费者闭环）已闭环 | 刀10 收口批（大哥排程） |
| 7 | **INC-1 规程固化件**（Fixes linkback 只指工单自身镜像号）与**判据锚存在性纪律**（工单锚铸单前施工基线重钉，TestStuckGreenBackstop→TestInfraWatchRetired 替代面已落 M1b 单内） | 已固化进 mission AGENTS.md 工艺纪律，后续刀沿用；incidents.md INC-1 全录在案 | 既往已闭环（登记备查） |
| 8 | **M-GOV incoming 两项（刀6 批内接收项）只读复核**：本包快照窗已补执——authorization-gate 契约测试 `pytest tests/test_engine_authorization_gate_contract.py`＝**96 passed rc=0**＋M-GOV 路径面（guard.py/governance.py/入口说明文档/check_boundary.py）全刀窗口 diff＝**零字节**；无漂移、无上报项 | 复核记录=本行（方案 CALLOUT 5️⃣(b) 承接面闭环）；M-GOV 台账指向保持（M-GOV:待补⑥ 治理面归属不变） | 已按方案口径闭环（登记在案） |
| 9 | CF 网关侧日志亲验（三 run factory_credits=0 机器证据已判过，网关侧为大哥亲验双轨面） | 大哥亲验后告知结果；非 mission 验证面，不阻塞收档 | 大哥 |

（尾巴逐条标注去向无裸挂；#5/#6 为方案页台账既登记面的刀位指针，本包不重复展开，只给可查落点；#8 为本包补执项实测留痕。）

---

## 第六节：工单卡去向表（本刀工单逐张：关单/转挂/保留＋理由）＋#549 处置建议载体

| 卡 | 物 | 三选一 | 去向/依据 |
|----|----|--------|----------|
| CO-738 | #738 刀6-M1a 主修单工单卡 | 已关（自动） | PR #739@5a5e48e MERGED 后自动关单（CLOSED COMPLETED@04:42:52Z 现场核验；经 INFRA-1700 镜像翻面腿——INC-1 纠正动作 04:42:51Z 翻已完成→04:42:52Z 镜像同步自动关，与刀5 自动关单形态一致）；板面行随 board-sync 滚动 |
| CO-740 | #740 刀6-M1b 主修单工单卡 | 已关（自动） | PR #741@3411af6 MERGED 后自动关单（CLOSED COMPLETED@05:30:56Z＝merge+4s，Fixes INFRA-1701 正确指向自身镜像，linkback 腿）；板面行随 board-sync 滚动 |
| CO-743 | #743 刀6-M3 单 PR 工单卡 | 已关（自动） | PR #744@cc69c44 MERGED 后自动关单（CLOSED COMPLETED@06:58:19Z，Fixes INFRA-1703 自身镜像，linkback 腿）；板面行随 board-sync 滚动 |
| CO-CO | 刀6-CO 收档单工单卡（本包载体） | 施工完即关 | 本刀工单默认去向＝施工完即关；PR 直合 MERGED 后自动关单随前门链成立，不做额外人工关单动作；板面行随 board-sync 滚动 |
| CO-673..687 | #673–#687 挂账全串 15 号 | 保留 open | 零 #549 正文承接（双路核查，装配包 §4），全保留 open；逐号对账表见下节；不关、不评论关闭建议、不并入 |
| CO-549 | #549 刀6 计划卡 | **待裁定（f6 呈裁动作，见下方建议节）** | 刀6 交付面全合入（#739/#741/#744＋本包）＋两模块 G 线红绿双时点全绿＋零交集/逐字保持全过——处置建议见对账三档之 #549 节；板面字段滚动与关单动作均属大哥 |

### 跨区件一：串行纪律时序链表（VAL-CROSS-001）

| 时点（UTC，逐单时戳，API 实况） | 事件 | 证据面 |
|---|---|---|
| 2026-11-18T03:25:05Z | 大哥亲关 #548（CLOSED COMPLETED，裁定留痕在卡）＝闸1 前置对账闭环 | gh issue view 548 实测 |
| 2026-11-18T03:45:15Z | **#738 铸单**（闸1 放行后首单；闸1 结论呈报与大哥明示链见附A） | gh api issues 实测 |
| 2026-11-18T03:45:25Z | #738 点名（评论 6968391052；👍 03:45:53Z） | comments/reactions API 实测 |
| 2026-11-18T03:45:54Z | M1a executor run 44232682553 接单起跑 | repository_dispatch |
| **2026-11-18T04:30:31Z** | **PR #739 MERGED**（run 44237804510 @04:30:33Z success 夹逼；committer=GitHub） | mergeCommit 5a5e48e |
| 2026-11-18T04:55:57Z | **#740 铸单**——晚于 #739 MERGED 25min26s | gh api issues 实测 |
| 2026-11-18T04:58:07Z | #740 点名（评论 6969519360；👍 04:58:29Z） | comments/reactions API 实测 |
| 2026-11-18T04:58:30Z | M1b executor run 44240966214 接单起跑 | repository_dispatch |
| 2026-11-18T05:28:45Z / 05:29:15Z | PR #741 直合腿 board-sync 失败帧 ×2（run 44244527723/44244580916）→ 自动立卡 #742（05:29:18Z） | runs API＋卡时戳实测 |
| **2026-11-18T05:30:52Z** | **PR #741 MERGED**（gh_retry 兜底腿；run 44244778305 @05:30:55Z success 夹逼；committer=GitHub） | mergeCommit 3411af6 |
| 2026-11-18T06:11:40Z | **#743 铸单**——晚于 #741 MERGED 40min48s | gh api issues 实测 |
| 2026-11-18T06:21:32Z | #743 点名（评论 6970876232；👍 06:21:52Z） | comments/reactions API 实测 |
| 2026-11-18T06:21:53Z | M3 executor run 44250779067 接单起跑 | repository_dispatch |
| **2026-11-18T06:58:16Z** | **PR #744 MERGED**（run 44255268046 @06:58:19Z success 夹逼；committer=GitHub） | mergeCommit cc69c44 |
| 2026-11-18（本包链，07:3xZ） | **CO 铸单＋点名**（本包落仓工单）——晚于 #744 MERGED | 铸单后逐格回填本表 CO 行 |

时序链判定：**#739 MERGED（04:30:31Z）＜ #740 created（04:55:57Z）＜ #741 MERGED（05:30:52Z）＜ #743 created（06:11:40Z）＜ #744 MERGED（06:58:16Z）＜ CO 铸单（本包链）** ✓；每单 Issue created 与点名均严格晚于上一单 MERGED；执行分支随 Branch Cleanup 清讫（三 head branch 404 实测）；窗内点名式 workflow_dispatch 型 dispatch run=0（第三节零手动 dispatch 普查同源）；任意时刻在途工单 ≤1 ✓（gh timeline 逐单核验：#738 卡 03:45→04:30、#740 卡 04:55→05:30、#743 卡 06:11→06:58，三卡在途窗零重叠）。**串行改判依据＝点火裁定1**（mission 裁定①：M-MERGE→M-CAP 串行拆单，一单一合再下一单；不得把串行交付说成并行成功）——本表即串行排程正本记载。

### 跨区件二：全刀终态零交集与逐字保持汇总表（VAL-CROSS-002）

基线＝开工基线 c3b9612 → 终态＝CO 前终帧 cc69c44（快照窗 git 只读实测；单窗口取 merge-base 动态基线）：

| 面 | 判据 | 实测 | 判 |
|---|---|---|---|
| M-MERGE 面 ∩ M-CAP 面 | 成对面无公共文件 | M1a∪M1b 面（9 件）∩ M3 面（6 件）=**∅**（comm -12 三对逐一 0 行；M-MERGE 双单间亦零重叠） | ✓ |
| 全刀并集恰等 | 并集=三单白名单并集，无第四单面 | `git diff --name-only c3b9612..cc69c44` 恰 **15 件**＝M1a 3∪M1b 6∪M3 6（逐件名单附D；零迁移 diff-filter=DR=0 行） | ✓ |
| droid-task.yml | 全文件零 diff | diffstat 空（M3 第一红线保持；闸1 基线即零改动） | ✓ |
| webhook-scripts/record-dispatch.sh | 零 diff | 输出空 | ✓ |
| branch-cleanup 面 5 件 | 零 diff | branch-cleanup.yml/actions/branch-cleanup/branch_cleanup.sh/branch_cleanup_issue.sh/branch_cleanup_retired.txt diffstat 全空 | ✓ |
| droid-review.yml | 零 diff | 输出空 | ✓ |
| infra-watch.yml | 缺席＝设计内 | c3b9612 与 cc69c44 两时点均不存在（#649 退役先于本刀；缺席由 TestInfraWatchRetired 5 测锁定） | ✓ |
| .evolution/config.yml | 唯一允许变更=max_inflight_prs 值行 | diff 恰 1 处：`max_inflight_prs: 1`→`max_inflight_prs: 2`（:26 值行；注释与其余行零改动——大哥 2026-11-18 裁定落地实证） | ✓ |
| Gate A「Pre-flight (Linear Gate A)」 | 逐字保持 | PyYAML 步骤级 run/env/if 三键：c3b9612 vs cc69c44 **IDENTICAL**（逐字 0 diff） | ✓ |
| Budget record「Budget record (observe-only)」 | 逐字保持 | 同上 **IDENTICAL** | ✓ |
| 硬化六件其余五件 | 零现身 | 执行中途死亡焊门/落地帧拒合明文/闸 B/QG 焊门/生产侧路由执法：全刀零撞（停手与事故对账见跨区件四） | ✓ |

零交集判定：**两面文件路径零交集成立（全刀终态复核）**；Gate A/Budget record 逐字基准（repo-standards-templates §1 落档基准）与终态比对 **0 diff**；config 值行变更为大哥裁定的唯一豁免变更且恰 ±1 行。

### 跨区件三：退役后主链健康与普查（快照窗实测）

| 面 | 判据 | 实测 | 判 |
|---|---|---|---|
| M3 合入后 main CI | main 最近 run success | Board Sync run 44255703936/44255570934（07:0xZ）success；Exception Catcher 44256032317 success | ✓ |
| 三单 PR 三门 | 门绿直合成立本身即证明 | 三 PR merge committer 均=GitHub＋board-sync 直合 run 三单齐（44237804510/44244778305/44255268046） | ✓ |
| 分支卫生 | 执行分支清讫 | 三 head branch branches API 404；远端 heads=1（main） | ✓ |
| 普查对账（清单 vs 普查） | 无无主漂浮 | open PR=0；open issue（非 PR）=34＝7（#673-687 挂账 OPEN）＋2（#737/#742 自愈卡）＋25（既往计划卡/工单/验活卡/登记卡，#716/#714/#711/#709/#708/#707/#697/#695/#693/#691/#689/#668/#661/#652/#602 与刀7-10 计划卡 #549-#553/#541/#542/#543 等）——逐张定性见第六节与对账表，无无主物 | ✓ |
| 刀窗内 executor 红帧 | 无未定性红帧 | repository_dispatch 3 run 全 success；唯一 failure=2026-11-16T15:41Z（刀前旧窗，非本刀） | ✓ |

### 跨区件四：刀6 期间停手与事故记录对账（VAL-CROSS-003）

| 件 | 时点 | 定性 | 处置与留痕 | 未强合声明 |
|---|---|---|---|---|
| INC-1 Fixes linkback 误指计划行镜像 | 04:30:33Z（#549/INFRA-1564 过早翻完成） | 状态面事故（代码/施工面零影响） | 04:42–04:43Z 双向纠正（INFRA-1564 重开→进行中，#549 回 OPEN；工单镜像 INFRA-1700 翻已完成→#738 自动关）；规程固化（后续单 Fixes 只指工单自身镜像）；incidents.md INC-1 全录 | 无任何代码合入干预、无 PR 状态变更、无 dispatch 手动触发 ✓ |
| INC-2 #548 补关幂等承接 | 03:25:05Z（大哥亲关在先） | 非事故（裁定承接记录） | M1a worker 幂等未重关；gate1-verdict 补遗节＋incidents.md 留痕 | — |
| M1b 直合失败帧 ×2 | 05:28:45Z/05:29:15Z | 硬化六件之一现身（board-sync 事件腿直合失败） | 自愈链自动立卡 #742＋gh_retry 兜底腿直合成功；PR 终态 MERGED；呈报在案（knife6-ops.md），处置归大哥不并入本刀；incidents.md 未单独立账（非停手级——兜底链自愈，工人零干预，如实登记于本行与本包包头口径） | worker 零干预、零手动 merge ✓ |
| 停手事件 | — | **零停手**：闸1 拒收 0 次、基线对不上 0 次、判据红未解 0 次、60min 帽超时 0 次、三件套缺一 0 次 | incidents.md 全刀仅 INC-1/INC-2 两录（1 事故已纠正＋1 承接记录），无停手级事件 | 本刀零强合、零越白名单修复 ✓ |

判定：**VAL-CROSS-003 以「零停手事件＋incidents.md 无停手级记录＋INC-1 已纠正留痕」通过**；M1b 失败帧属自愈链设计内兜底（有 gh_retry、终态 MERGED），如实登记不隐瞒。

---

## #673–#687 全串对账表（VAL-CO-002｜15 号逐号：标题/状态/是否正文承接/处置/理由）

核查依据：两路独立零命中（①审计正则检索 #549 正文——正文出现号码仅 #545×2 与 #548×2；②Notion 四页全文检索——明文承接表述为零，裸数字命中全为 file: 行号锚）；状态列＝快照窗 API 实况逐号拉取（与 linear-github-audit 基线一致）。**结论：十五号零 #549 正文承接 → 全部保留 open（MERGED 状态的 8 号为已交付工单卡，其「保留 open」指挂账语义面即不作为 #549 关单理由、不顺手并入刀6；OPEN 的 7 号为待施工工单，修复施工归 m-merge-judge 批次线）。刀6 不关任何单。**

| 号 | 标题（摘） | 状态（API 实况） | 是否 #549 正文承接 | 处置 | 理由 |
|----|-----------|-----------------|-------------------|------|------|
| #673 | 判定器修复前置·回放素材入仓 evidence/merge-judge-2026-11-13/ | open | 否 | 保留 open | 零承接；m-merge-judge 批次线工单，刀6 无权处置 |
| #674 | docs(evidence): 判定器修复前置·回放素材逐字入仓（#673 承载） | closed（closedAt 2026-11-13T17:55:20Z） | 否 | 保留 open（挂账语义不销） | 已交付工单卡；不作为 #549 关单理由；零承接 |
| #675 | 判定器修复·0 号单基础四件 0a/0b/0c/0d | open | 否 | 保留 open | 零承接；批次线待施工单 |
| #676 | fix(board-sync): 判定器 0 号单 0c 自动卡数字串渲染真值 | closed（2026-11-13T19:19:30Z） | 否 | 保留 open（同 #674 口径） | 已交付；零承接 |
| #677 | 帽子例外落地·判定器修复计划施工例外条款入 developer.md | open | 否 | 保留 open | 零承接；批次线待施工单 |
| #678 | docs(hat): 帽子例外条款落地（甲案裁定 bootstrap landing） | closed（2026-11-14T01:54:32Z） | 否 | 保留 open（同 #674 口径） | 已交付；零承接 |
| #679 | fix(board-sync): 判定器修复 0 号单补齐 0a/0b/0d | closed（2026-11-14T03:52:40Z） | 否 | 保留 open（同 #674 口径） | 已交付；零承接 |
| **#680** | 判定器修复·A3 单接力链五件（批次 A3） | open | 否 | 保留 open | 零承接；批次线待施工单 |
| #681 | fix(board-sync): 判定器修复 A3 单接力链五件（task_id=gh-680-6872173789） | closed（2026-11-14T05:51:05Z） | 否 | 保留 open（同 #674 口径） | 已交付；零承接 |
| #682 | 判定器修复·A1 单门清单单源化四件（批次 A1） | open | 否 | 保留 open | 零承接；批次线待施工单 |
| #683 | fix(board-sync): 判定器修复 A1 单门清单单源化四件 | closed（2026-11-14T06:35:09Z） | 否 | 保留 open（同 #674 口径） | 已交付；零承接 |
| #684 | 判定器修复·A2 单判官活性观测链三件（批次 A2） | open | 否 | 保留 open | 零承接；批次线待施工单 |
| #685 | fix(ci): executor Setup BYOM 补 worker-ci-key（401 根因三席取证） | closed（2026-11-14T11:37:26Z） | 否 | 保留 open（同 #674 口径） | 已交付；零承接 |
| #686 | fix(judge): 判定器修复 A2 单——判官活性观测链三件 | closed（2026-11-14T12:36:20Z） | 否 | 保留 open（同 #674 口径） | 已交付；零承接 |
| **#687** | 判定器修复·A2F 补充单——detect 关闭腿红回归修三缺陷点（批次 A2F） | open | 否 | 保留 open | 零承接；批次线待施工单 |

抽查锚（VAL-CO-002 证据面）：#673（首行 OPEN 保留）/ #680（中段 OPEN 保留）/ #687（末行 OPEN 保留）——三行与 API 实况一致。

---

## #549 计划行处置建议（呈裁形态——关单/销项归大哥裁定，本包只呈建议不执行）

- **事实面**：①交付全量在 main——M1a（#739@5a5e48e）＋M1b（#741@3411af6）＋M3（#744@cc69c44）＋本收档包（在途直合链）；②验收面两模块 G 线红绿双时点全绿（第二节）＋全刀终态零交集/Gate A 与 Budget record 逐字 0 diff（跨区件二）＋串行时戳链严格成立（跨区件一）；③前置 #548 已由大哥亲关（CLOSED COMPLETED@2026-11-18T03:25:05Z）；④#549 本体现为 **OPEN**（stateReason=REOPENED——INC-1 过早翻完成后 04:42:15Z 重开的如实现态，非遗留异议）；⑤#673–#687 十五号零承接（对账表在案，不构成关单阻塞项）；⑥主链健康（跨区件三：合入后 main Board Sync/Exception Catcher 双绿）。
- **建议**：**关单（close as completed）**。依据＝#549 正文①节交付面（M-MERGE 看板点名通道改造＋FIFO 读闸降级改判）与 M-CAP 面（并发闸语义对齐＋R9 基线 2 落地）全部落地且验收判据全绿，刀3/刀4/刀5 先例 #546/#547/#548 同形态处置（均 CLOSED COMPLETED）；板面侧建议随关单同步滚动（Status→已验收、Formal Dispatch→已收口，字段值以板面惯例为准）。
- **替代项（如大哥另有裁量）**：保留 open 观测——理由面不足：两模块验收判据全绿且无遗留阻塞项（尾巴登记册九项均非 #549 范围内阻塞，移交面各归其席；#673–#687 挂账经双路核查零承接，不挂 #549 名下）；销项（转 Cancelled）不建议——与「验收全过」事实不符。
- **关单动作归大哥**：本 mission 不代关任何单（含 #549/#673–#687/#737/#742）。

---

## 附A：闸1 检查点门链（VAL-CROSS-004）

| 时点（UTC） | 事件 | 留痕载体 |
|---|---|---|
| 2026-11-18 10:16-10:26Z 前（本地时 10:16-10:26，UTC+8） | 闸1 worker 产出装配包 assembly-pack.md（十要素）＋gate1-verdict.md（#545/#548/#673-687 前置对账四项＋「#548 处置明示前不铸首单」门文）落档 `.mission-research/knife6/` | gate1-verdict.md（文件时戳 11:43Z 前＝本地 19:43 前；初版 10:19Z 档目录实测）＋handoff（2026-11-18T03-17-32Z__knife6-gate1-assembly）returnToOrchestrator=true 呈报 |
| 2026-11-18 晨（本地时） | **大哥明示继续（A 案「关闭啦」）**——会话留痕＝M1a feature 任务书裁定引用；随后大哥本人亲关 #548（03:25:05Z） | gate1-verdict.md 补遗节（M1a worker 开工核验留痕）＋incidents.md INC-2 |
| 2026-11-18T03:45:15Z | 首单 #738 铸单——**晚于闸1 结论呈报与大哥明示**（门链成立） | gh api issues created 时戳（本包快照窗实测） |

判定：**Feature 2（M1a）Issue 创建时戳（03:45:15Z）晚于闸1 结论呈大哥（handoff 03:17:32Z 前）且晚于大哥明示与 #548 亲关（03:25:05Z）**——门链时序可查，VAL-CROSS-004 ✓。

## 附B：文档面零改动声明（VAL-CROSS-005）

- **声明**：仓内既有 README/docs 面无需改动——本刀唯一文档面变更＝M-CAP 白名单内的 `docs/guides/evolution-inflight-pr-cap.md` 新增「并发闸基线登记」节（S2 规定动作，+26 行既有 54 行零改动）；仓根入口说明文档全刀窗口 **零 diff**（实测 diffstat 空；`git diff --name-only -- '*.md'` 恰 1 件＝上述白名单文件，入口文档零改动含于此证）。无未声明的文档漂移。
- **评估**：收档包即本刀交付文档（mission.md 里程碑节口径「入口说明文档无需新装：仓内文档面不变，收档包即交付文档」），evidence/knife6-closeout-2026-11-18/ 为纯新增，不触发入口文档增量义务。**文档面零改动声明成立**（本包自身落仓属 evidence 新建面，非既有文档改动）。

## 附C：Gate A／Budget record 逐字保持汇总（VAL-CROSS-002③）

- 逐字基准落档：`.mission-research/knife6/repo-standards-templates.md` §1.1（Gate A 段）/§1.2（Budget record 段）——2026-11-18 main@c3b9612 基准原文（0-diff 落档）。
- 快照窗比对：PyYAML 载入 c3b9612 与 cc69c44 两版 droid-task.yml，「Pre-flight (Linear Gate A)」（execute job）与「Budget record (observe-only)」（execute job）两步骤的 run/env/if 三键**逐字相等（IDENTICAL）**；M3 单窗口 3411af6 vs cc69c44 同法比对亦相等（m3 证据 §四）。G5 相邻闸门零回归成立，VAL-MCAP-005 ✅。

## 附D：全刀判据复核命令清单（终验可复跑面，快照窗全绿实录）

```text
# M1a 面（rc=0 全绿）
pytest tests/test_merge_board.py -k "mutation_input or IronRuleDispatch" -q        # 7 passed, 36 deselected
pytest "tests/test_merge_board.py::TestWorkflowContract" "tests/test_merge_board.py::TestIdleWithoutVars" -q  # 8 passed
rg -n 'CONFLICTING' scripts/merge_board.sh                                          # 4 命中
rg -n '⛔ 不可合' scripts/merge_board.sh                                            # :348/:353 命中
rg -n "DISPATCH_TOKEN 预检" .github/workflows/merge-board.yml                       # :61 命中

# M1b 面（rc=0 全绿；摘除面 rg rc=1=期望）
pytest tests/test_pr_queue_controller.py tests/test_auto_merge_triage.py -q         # 110 passed
pytest tests/test_auto_merge_workflow_contract.py tests/test_auto_merge_pipeline_hardening.py \
  tests/test_auto_merge_gate_contract.py tests/test_auto_merge_read_write_token_contract.py \
  tests/test_auto_merge_escape_hatch.py -q                                          # 174 passed
pytest tests/test_fifo_trust_gates.py -q                                            # 20 passed
pytest tests/test_auto_merge_workflow_contract.py -k "TriageParity" -q              # 1 passed
rg -n 'has_merge_queue\(pr\) and is_fifo_head\(pr\)' .github/workflows/auto-merge-pipeline.yml \
  src/infra_core/shell/auto_merge_triage.sh                                         # 零命中 rc=1
rg -c 'has_merge_queue' .github/workflows/auto-merge-pipeline.yml src/infra_core/shell/auto_merge_triage.sh  # 各 2 命中

# M3 面（rc=0 全绿）
pytest tests/test_inflight_cap_gate.py tests/test_evolution_scanner_dedup_inflight.py \
  tests/test_record_dispatch.py tests/test_droid_task_executor.py \
  tests/test_cap_guide_contract.py tests/test_droid_task_validate_guard.py -q --no-cov  # 293 passed, 0 skip
pytest tests/test_inflight_cap_gate.py -k "docstring" -q --no-cov                   # 1 passed
pytest tests/test_cap_guide_contract.py -q --no-cov                                 # 3 passed
rg -n "label-first" src/infra_core/engine/inflight_cap.py                           # :984 命中
rg -n "max_inflight_prs: 2" .evolution/config.yml                                   # :26 命中
rg -n "并发闸基线登记" docs/guides/evolution-inflight-pr-cap.md                      # :56 命中

# 终态零交集与逐字保持（git 只读）
git diff --name-only c3b9612..cc69c44            # 恰 15 件（三单白名单并集，见下）
git diff --name-status --diff-filter=DR c3b9612..cc69c44 | wc -l   # 0
git diff c3b9612..cc69c44 -- .evolution/config.yml                  # 恰 ±1 行值面（1→2）
git diff --stat c3b9612..cc69c44 -- .github/workflows/droid-task.yml webhook-scripts/record-dispatch.sh \
  .github/workflows/droid-review.yml                                # 全空
git diff --name-only c3b9612..cc69c44 -- '*.md'                     # 恰 1 件＝docs/guides/evolution-inflight-pr-cap.md（入口说明文档零改动含于此证）
git diff --stat c3b9612..cc69c44 -- .github/workflows/branch-cleanup.yml actions/branch-cleanup \
  src/infra_core/shell/branch_cleanup.sh src/infra_core/shell/branch_cleanup_issue.sh \
  src/infra_core/shell/branch_cleanup_retired.txt                   # 全空
# 15 件全录：.evolution/config.yml；.github/workflows/auto-merge-pipeline.yml；
# .github/workflows/merge-board.yml；docs/guides/evolution-inflight-pr-cap.md；
# scripts/merge_board.sh；src/infra_core/engine/inflight_cap.py；
# src/infra_core/shell/auto_merge_triage.sh；tests/test_auto_merge_escape_hatch.py；
# tests/test_auto_merge_triage.py；tests/test_cap_guide_contract.py；
# tests/test_droid_task_validate_guard.py；tests/test_fifo_trust_gates.py；
# tests/test_inflight_cap_gate.py；tests/test_merge_board.py；tests/test_pr_queue_controller.py

# incoming M-GOV 只读复核（尾巴 #8）
pytest tests/test_engine_authorization_gate_contract.py -q --no-cov                 # 96 passed
git diff --name-only c3b9612..cc69c44 -- src/infra_core/guard.py src/infra_core/governance.py \
  scripts/check_boundary.py                                          # 零输出
```

——本包六节齐＋四跨区件＋对账三档在案。收档成立判定：①②③节缺一不成立（三件套/双时点表/PR 终态逐件在案）；⑤节尾巴九项全标注去向无裸挂；第四节四判据三单全 ✓；对账表 15 行全＋#549 建议呈裁形态在案＋附A/B/C/D 声明面在案。**CO 行回填完成后本包即为终版**（落仓副本 CO 行=披露式占位；终值以本单前门链收敛后回填为准）。
