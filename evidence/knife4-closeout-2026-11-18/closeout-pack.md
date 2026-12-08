# 刀4 收档包（M-DAR 挂账二期面 · 前门链点火 · 六节正本）｜2026-11-18

> **收档声明**：本包为刀4 M-DAR 挂账二期面·前门链点火 mission（计划行 **#547**，mission id bcf9549f-1821-45a2-ac2d-8756bf86018f，Mac 本机）的收档成件，按刀4 收档规矩（`library/closeout-rules.md` 六节，沿刀3 正本）出包：①PR 终态表②G1-G4 红绿双时点判据复核表③执行证据三件套④点火判据四条回执⑤尾巴登记册⑥工单卡去向表。
> **施工唯一通道**：全部仓内变更经前门链（[工单] Issue → hdot123 人类点名 → 前门六闸 → 执行器 run（ARC pod，BYOM custom:DeepSeek-V4.1-Flash-Go 经 CF 网关）→ PR → ruleset 23079535 门绿 board-sync 直合）；零人工合并、零手动 dispatch、worker 零碰代码。
> **台账面（B 轨）**：挂账七码（②③④⑤⑥⑦⑧）＋待补④⑤＋⑨ 上移半边已于 f5 在 Mac 侧台账 plans.json 逐码销账（仓外 mission 70369b3f ledger/，不走前门工单；verify_ledger rc=0，其余 15 模块零触碰）。
> **红帧读数分诊口径**：NOT_READY 过渡帧（failed=[] 恒空）≠ 质量红；刀4 全窗红帧均已定性——M1 首帧 quality-gate NOT_READY 自愈；M1 施工期 G1-c 11 例红＝runner ambient GH_TOKEN 泄入沙箱被前移真护栏拦截（恰为待补④可达化行为实证，executor 以 token 卫生 pop 修正后 241 passed 全绿，修正件落白名单内）；M2 首帧 quality-gate NOT_READY 自愈——无未定性红帧。
> 自报数字均以平台 API 实况复核（快照窗 2026-11-17T16:54:46Z → 17:00:07Z；写前复核口径）。

---

## 快照表头（时点入表头）

| 项 | 值 |
|----|----|
| 快照窗 | **2026-11-17T16:54:46Z → 17:00:07Z**（UTC）；mission 全窗＝TASK-25 备案 12:39:49Z 起算 |
| main tip | `3806c3a348746db6443b04288d11a1203c44f74d`（#728 squash @2026-11-17T16:06:17Z；本地 HEAD 逐位相等） |
| 开工红拍基线 | `fcc04d908917d707322bc820463cd766a46b0a5e`（刀3-CO #724 合入后；开工证据包 `.mission-research/knife4-547/baseline-2026-11-17-knife4.md`，G 判据 diff 基准自 fcc04d9 起） |
| 普查数 | open PR=0／open issue=34（不含 PR，limit 100 显式）／非默认远端分支=0 |
| 数据面 | gh 只读（pr/issue/api/runs/graphql）+ 本地 `.venv` 判据复跑 + Mac 侧台账复跑（f5 例外）；gh 写操作仅限本包落仓 PR 本身（经前门链） |

---

## 第一节：PR 终态表（本刀全部工单+承载 PR+mergeCommit+直合/豁免注记）

| 工单 | 承载 PR | mergedAt（UTC） | mergeCommit | 合入腿 | 注记 |
|------|---------|-----------------|-------------|--------|------|
| #725（刀4-M1 主修单：待补④ B1 护栏前移＋待补⑤ SHARD_* 接线） | #726 | 2026-11-17T14:21:16Z | `7b655ac0bff28350a2191a27313d29a84e734c94` | board-sync 直合 | diff `fcc04d9..7b655ac` 恰四件 ⊆ M1 白名单五件（classify_shard_failure.sh 零 diff，如装配预期）；硬边界九件专项 diff=0；M1 一门插曲＝首帧 quality-gate NOT_READY 过渡帧自愈，零补点名；executor 施工期 11 例 e2e 红＝ambient token 撞前移护栏（待补④行为实证），token 卫生修正落白名单文件内复跑全绿 |
| #727（刀4-M2 特征化单：挂账七码防线现状锁） | #728 | 2026-11-17T16:06:17Z | `3806c3a348746db6443b04288d11a1203c44f74d` | board-sync 直合 | diff `7b655ac..3806c3a` 恰一件＝`tests/test_dar_second_phase_characterization.py`（M2 白名单恰一件；25 用例 [现状锁]+[变异验证] 双档）；零补点名、零 rerun（INFRA-1694 预写实战验证）；首帧 quality-gate NOT_READY 自愈；Branch Cleanup 随动清执行分支 |
| 刀4-CO 收档单（本包载体） | 见本包落仓 PR（工单卡去向表 CO 行回填） | —（本包合入时点） | —（本包合入 commit） | board-sync 直合（预期） | 纯 evidence/ 新建单 |

豁免注记：本刀无裁定豁免件、无会话直开件、无 CLOSED-unmerged 废案——前门链施工件 2/2 全直合（零人工合并实证＝Board Sync run 日志「✓ squash 合并 PR #726/#728（ruleset 放行门绿+前门链+MERGE_TOKEN）」＋merge commit committer=GitHub）；收档单第 3 件在途即本包。串行纪律成立：#726 MERGED（14:21:16Z）＜ #727 点名（14:55:18Z）＜ #728 MERGED（16:06:17Z）＜ CO 点名（本包合入链）——任意时刻在途工单 ≤1。

---

## 第二节：G1-G4 红绿双时点判据复核表

红拍引用源＝开工证据包 `.mission-research/knife4-547/baseline-2026-11-17-knife4.md`（基线 main@fcc04d9，2026-11-17 本地实测）；M2 红拍补拍＝`evidence/m3-build/redshot-m2-characterization.md`（main@7b655ac 时特征化文件尚不存在，collect=0）。绿拍＝main@3806c3a 现场复跑（2026-11-17T16:5xZ 快照窗内，`.venv/bin` 绝对路径）。G3 tier 行按裁定补正①注明 GDR-03 废止口径（反向判据 rc=1 为过）。

| 判据 | 命令口径 | 红拍（基线 fcc04d9 / M2 红拍 7b655ac） | 绿拍（main@3806c3a） | 判 |
|------|---------|--------------------------------------|---------------------|---|
| **G1 七件 pytest**（review_failure_classification/capture_host_log/review_summary_contract/lead_prompt_contract/lead_engine/droid_review_repair_findings/retire_shards） | `.venv/bin/python -m pytest <七件> -q` | collect **299**（9/7/13/31/159/23/57）；G1 四件实跑 60 passed、锁定面三件 239 passed（baseline §1/§3） | **306 passed in 60.91s rc=0**；collect-only **14/7/13/31/161/23/57＝306**（299→306 只增不减：M1 +7） | ✓ |
| **G1-B1 护栏行为＋T5 改向** | `.venv/bin/python -m pytest tests/test_lead_engine.py -k 'guard' -q` | guard_lines 1 passed（test_18 旧向 unset<guard＝死代码锁，baseline §2）；行为测试 test_19 不存在（git show fcc04d9 count=0） | **11 passed, 150 deselected rc=0**（T5 改向 guard<unset＋test_19 行为真可达：带 token 语境 exit 1 显式红＋无 token 语境零回归） | ✓（红→绿） |
| **G1-待补⑤ SHARD_* 接线** | `.venv/bin/python -m pytest tests/test_review_failure_classification.py -q`＋调用位 rg | 基线 9 tests；run_lead.sh/run_validator.sh SHARD_ 命中 **0**（git show count=0——记 60 实际界 100 失真现状＝红侧） | **14 passed rc=0**（+TestShardCalibrationWiring 5）；接线调用位 lead 4 处（:360/:395/:424/:500）/validator 5 处（:355/:385/:413/:501/:517）env 前缀透传真实界（lead 2400/100、validator 2000/40） | ✓（红→绿） |
| **G1-M2 特征化面** | `.venv/bin/python -m pytest tests/test_dar_second_phase_characterization.py -q` | 文件不存在（M2 红拍：`file or directory not found`，collect=0） | **25 passed in 11.81s rc=0**；collect **25**（≥8：七码逐码现状锁＋变异验证＋附加锁 A/B） | ✓（0→25） |
| **G2 台账九码对账** | `.venv/bin/python …/70369b3f…/scripts/verify_ledger.py`（Mac 侧台账，f5） | 基线 rc=0（16 modules/196 codes/21 gaps/16 plans done，开工实测在案） | **rc=0：ledger OK: 16 modules, 196 unique death codes, gaps=21, plans=16 (done 16)**（f5 销账后复跑＋本包快照窗复跑同值）；G2 集合相等：trace 死因码 9 ＝ modules.json M-DAR death_codes 9（missing=[] extra=[]） | ✓ |
| **G3 三锁类**（NEVER-break） | `pytest …/test_droid_review_lead_workflow.py::TestShellContractsUnchanged …::TestShellArtifactPatternLead tests/test_naming_contract.py::TestReusableNoTopLevelConcurrency -q` | 9+2 passed（baseline §4） | **11 passed in 0.83s rc=0**（9+2 保持） | ✓ |
| **G3 tier 反向判据（GDR-03 废止口径）** | `rg -n 'tier' .github/review/lead-review-prompt.md .github/review/validator-prompt.md` | **rc=1** 零命中（baseline §6——现状即与 GDR-03 一致的「过」态；裁定补正①：tier=schema 预留位无消费者，两 prompt 零改动，分级指令以存量 P0-P3 severity 体系＋31 测锁定为据） | **rc=1** 零命中保持；P0-P3 分级 31 测（test_lead_prompt_contract collect=31）保持绿 | ✓（保持项） |
| **G3 contract_validation 指纹档** | `rg -n 'contract_validation' src/infra_core/engine/droid_review/classify_shard_failure.sh` | 命中 :19/:28/:124/:128（baseline §6） | 命中 **:19/:28/:124/:128** 保持；附加锁 A 置位锚实测重钉＝run_lead.sh **:499** / run_validator.sh **:500**（单点置位） | ✓（保持项） |
| **G3-B1/接线未破 NEVER-break** | `git diff fcc04d9..3806c3a --name-only` ＋硬边界专项 | —（红拍口径=N/A） | 全 mission diff 恰五件＝{run_lead.sh, run_validator.sh, test_lead_engine.py, test_review_failure_classification.py, test_dar_second_phase_characterization.py}；**lead.yml／test_capability_export_contract.py／test_droid_review_shard_timeout.py／刀2 硬化六件专项 diff＝0 行**（五件并集不含任何硬边界件）；`rg 'export SHARD_'` 两 run 壳 rc=1 | ✓ |
| **G4 验收四件**（指纹归码①/#665 已 MERGED②/prompt 契约锁③/finding 匹配键位④） | ①T1+T3 联合既有 ②`gh pr view 665 --json state` ③31 测 ④amendment ②规格在案 | 四件基线全绿（baseline，开工实测） | ①classify v7 档位结构锁绿（附加锁 B）②**#665 MERGED** 保持 ③**31 tests** collect 保持 rc=0 ④规格在案保持；**本刀新增面**：B1 行为可达（test_19）＋SHARD_* 记真值（接线锁）双绿 | ✓ |

红拍字面（baseline §1-§6，2026-11-17 本地时）：G1 collect 9/7/13/31/159/23/57＝299、guard_lines 1 passed（旧向）、SHARD_ count=0、特征化文件缺位；M2 红拍（2026-11-17 补拍）：`no tests collected`。同命令绿拍全数转绿/保持，红绿双时点成立。

---

## 第三节：执行证据三件套（逐单：工单号+点名评论 id+executor run 号）

| 单 | 工单 | 点名评论（初） | executor run（初） | 补充点名/补单 run | frontdoor run（受理面） | 三件套判 |
|----|------|---------------|-------------------|------------------|------------------------|---------|
| 刀4-M1 主修单 | #725（created 2026-11-17T13:38:48Z，author=hdot123，CLOSED COMPLETED 自动） | **6949711113**（13:40:31Z，OWNER，首行 `@droid developer --`，👍 13:41:03Z） | **44095188159**（repository_dispatch 13:41:06Z → success ~14:08Z，历时 ~27.5min；payload 校验行 `task_id=gh-725-6949711113`） | 无（零补点名——INFRA-1693 预写规避门红） | 44095102111（13:40:34Z success，六闸+dispatch） | 齐 |
| 刀4-M2 特征化单 | #727（created 14:53:05Z，author=hdot123，CLOSED COMPLETED 自动） | **6951629767**（14:55:18Z，OWNER，首行 `@droid developer --`，👍 14:55:38Z） | **44108485004**（repository_dispatch 14:55:40Z → success 15:53:49Z，历时 ~58min＜60min 帽；payload 校验行 `task_id=gh-727-6951629767`） | 无 | 44108430232（14:55:22Z success） | 齐 |
| 刀4-CO 收档单 | 本包落仓工单（铸单后回填） | 本单点名评论（发出后回填） | 本单 executor run（接单后回填） | — | — | 回填制（本包正本在点名文本内，工单正文含验收判据） |

task_id 三面核验（接单判据）：两单均 ① run log `✓ Payload validated: … task_id=…` 行 ② 执行分支名含 task_id 全串（knife4-m1-gh-725-6949711113 / gh-727-6951629767-knife4-m2-dar-characterization）③ PR body 首行 task_id 一致。注：repository_dispatch 型 run displayTitle 恒为 `droid-task`（workflow 无 run-name 块），「标题含 task_id」字面按三面口径核验。零手动 dispatch：mission 窗内 droid-task.yml event=workflow_dispatch run＝0（唯一 workflow_dispatch run 42945833321 为 2026-11-11，早于工单 #725 创建 6 天）。

---

## 第四节：点火判据四条回执（每单硬判）

| # | 判据 | 刀4-M1（#725） | 刀4-M2（#727） | 判 |
|---|------|---------------|---------------|---|
| 1 | 点名已发（人类身份+首行命令格式） | 评论 6949711113，user.login=hdot123（User），author_association=OWNER，首行 `@droid developer --` | 评论 6951629767，user.login=hdot123（User），OWNER，首行同格式 | ✓✓ |
| 2 | 执行器自行接单 | frontdoor run 44095102111 六闸过 → repository_dispatch → run 44095188159（3.2s 后接单，零手动 dispatch，task_id 三面在案） | frontdoor run 44108430232 → dispatch → run 44108485004（2.5s 后接单，零手动 dispatch，task_id 三面在案） | ✓✓ |
| 3 | run 号可查 | 44095188159（conclusion=success，gh run list/view 可复核） | 44108485004（conclusion=success，同口径） | ✓✓ |
| 4 | 点名模型经 CF 网关真消耗（机器证据口径） | 「Assert factory_credits (BYOM-only)」步 GREEN：`usage.factory_credits=0 — inference routed via BYOM gateway; input_tokens=72553 output_tokens=51536`；BYOM_MODEL=custom:DeepSeek-V4.1-Flash-Go；result usage JSON cache_read=3460544 佐证 | 同步 GREEN：`usage.factory_credits=0; input_tokens=99158 output_tokens=133555`；BYOM_MODEL 同 | ✓✓ |

网关侧日志＝大哥亲验面，非 mission 验证面（mission.md 双轨裁定）；机器证据两 run 全 GREEN，无缺失。CO 收档单四条回执随本包前门链收敛后按同口径补录（第三节 CO 行回填制）。

---

## 第五节：尾巴登记册（未了事项+去向+责任席）

| # | 尾巴 | 去向 | 责任席 |
|---|------|------|--------|
| 1 | **#547 计划卡处置**（关单/销项）呈大哥裁定——收档包第六节呈建议形态 | f7 呈裁后执行；裁定留痕后关单。非裸挂——去向载体＝第六节 CO-547 行＋f7 | 大哥裁定（f7 呈裁） |
| 2 | **CO 收档单三件套＋PR/mergeCommit 回填**（工单号/点名评论 id/executor run 号/承载 PR/mergeCommit） | 本包第三节/第一节 CO 行回填制——铸单+点名+接单+直合后逐格回填 missionDir closeout/ 母版；落仓副本 CO 行=披露式占位（本包自带声明） | closeout-worker（f6 本席，回填时点=本单前门链收敛后） |
| 3 | CF 网关侧日志亲验（两 run factory_credits=0 机器证据已判过，网关侧为大哥亲验双轨面） | 大哥亲验后告知结果；非 mission 验证面，不阻塞收档 | 大哥 |
| 4 | 调研文档 B.6 锚勘正（f2 发现挂账：lead.yml 四处锚行号差一/相邻行漂移——:674 uses/:676 pattern/:688 sort -V/:831-834 fail-closed 段/:838 第二道 unset） | **本包落办**（append 注记形态已落 `.mission-research/knife4-547/research-2026-11-17.md` B.6 节首注记；工单正文与销账文本按实测值落锚在先，零返工面） | closeout-worker（f6，本席已销项） |
| 5 | 刀3 遗留 T2② 规格张力呈裁（工单 #719 T2②「evil.py 的 +++ 行零入装」与 S1/G2「必判 False=必入装」矛盾；executor 按 S1/G2 语义执行在案） | 刀3 收档包尾巴册原样延续；大哥未裁前维持 S1/G2 语义交付态；若改判字面属刀3 重开工单面，非本刀 | 大哥裁定（刀3 面） |
| 6 | runner ambient GH_TOKEN 会泄入 pytest 子进程沙箱的环境事实（M1 施工期实证，token 卫生 pop 修正已落 tests/test_lead_engine.py `_lead_env`） | 信息性注记销项：后续执行器跑触及 pre-unset 护栏路径的测试需知此环境事实（M2 已适用零复发）；环境事实已在 library/environment.md 在案 | 已销账（在案完成） |

---

## 第六节：工单卡去向表（本刀工单逐张：关单/转挂/保留+理由）＋#547 处置建议

| 卡 | 物 | 三选一 | 去向/依据 |
|----|----|--------|----------|
| CO-725 | #725 刀4-M1 主修单工单卡 | 已关（自动） | PR #726@7b655ac MERGED 后 GitHub 自动关单（CLOSED COMPLETED 现场核验）；板面行 PVTI_lAHODy384c4BqfEzzhJgd6o 类别=开发 写入+读回在案；关单已成立无需再动 |
| CO-727 | #727 刀4-M2 特征化单工单卡 | 已关（自动） | PR #728@3806c3a MERGED 后自动关单（CLOSED COMPLETED 现场核验）；板面行 PVTI_lAHODy384c4BqfEzzhJh4zA 类别=开发 写入+读回在案 |
| CO-CO | 刀4-CO 收档单工单卡（本包载体） | 施工完即关 | 本刀工单默认去向＝施工完即关；PR 直合 MERGED 后自动关单随前门链成立，不做额外人工关单动作；板面行随 board-sync 滚动 |
| CO-547 | #547 刀4 计划卡 | **待裁定（f6 呈裁动作，见下方建议）** | 刀4 交付面全合入（#726/#728＋本包）+台账七码销账 rc=0+收档包在案——处置建议见下；板面两字段滚动（Status→已验收、Formal Dispatch→已收口）与关单动作均属 f7 |

**#547 计划行处置建议（呈裁形态——关单/销项归大哥裁定，本包只呈建议）**：

- **事实面**：①交付全量在 main——M1（#726@7b655ac）＋M2（#728@3806c3a）＋本收档包；②验收面 G1-G4 红绿双时点全绿（第二节）＋挂账七码＋待补④⑤＋⑨ 上移半边台账逐码销账（verify_ledger rc=0，九码集合相等保持）；③前置 #544/#545 均 CLOSED COMPLETED；④#547 本体现为 OPEN（无 stateReason）。
- **建议**：**关单（close as completed）**。依据＝验收正本（#547 正文②节＋方案 §1.4 G1-G4）逐条过线且台账销账闭环，刀3 先例 #546 同形态处置（CLOSED COMPLETED，2026-11-17 已成立）。板面侧建议随关单同步滚动：Status=已验收、Formal Dispatch=已收口。
- **替代项（如大哥另有裁量）**：保留挂账观测（不关单）——理由面不足：全部验收判据已绿且无遗留阻塞项（尾巴登记册五项均非 #547 范围内阻塞）；销项（转 Cancelled）不建议——与「验收全过」事实不符。

去向前置声明：#725/#727 两张工单卡已随合入自动关闭（平台机制），去向表记录终态；#547 关单属 f7 呈裁面动作，本包只呈建议不执行。

——本包六节齐。收档成立判定：①②③节缺一不成立（三件套/双时点表/PR 终态逐件在案）；⑤节尾巴全标注去向无裸挂；第四节四判据两单全 ✓。**CO 行回填完成后本包即为终版**（落仓副本 CO 行=披露式占位；终值以 missionDir closeout/ 母版回填为准）。
