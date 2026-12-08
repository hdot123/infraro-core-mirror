# 刀3 收档包（M-PREP 前门链点火 · 六节正本）｜2026-11-17

> **收档声明**：本包为刀3 M-PREP 审查准备面·前门链点火 mission（计划行 **#546**，mission id 606112f5-b57c-4ad6-8175-3606a07f3026，Mac 本机）的收档成件，按刀3 收档规矩（`library/closeout-rules.md` 六节）出包：①PR 终态表②G1-G7 红绿双时点判据复核表③执行证据三件套④点火判据四条回执⑤尾巴登记册⑥工单卡去向表。
> **施工唯一通道**：全部仓内变更经前门链（[工单] Issue → hdot123 人类点名 → 前门六闸 → 执行器 run（ARC pod，BYOM custom:DeepSeek-V4.1-Flash-Go 经 CF 网关）→ PR → ruleset 23079535 门绿 board-sync 直合）；零人工合并、零手动 dispatch、worker 零碰代码。
> **红帧读数分诊口径**：区分 NOT_READY 过渡帧（failed=[] 恒空，等自愈）与真红（必过项红）；刀3 全窗红帧 2 宗均已定性（M1 ci-ok 结构性门红＝linkback 时序，补点名 11min 收敛；M2 quality-gate NOT_READY＝首判时序，零干预自愈）——无未定性红帧。
> 自报数字均以平台 API 实况复核（快照窗 2026-11-17T10:03:10Z → 10:03:15Z；写前复核口径）。

---

## 快照表头（时点入表头）

| 项 | 值 |
|----|----|
| 快照窗 | **2026-11-17T10:03:10Z → 10:03:15Z**（UTC） |
| main tip | `31060d3cd2f2d165d072165909858dba959b8d75`（#722 squash @2026-11-17T09:11:21Z；本地 HEAD 逐位相等） |
| 普查数 | open PR=0／open issue=36（不含 PR，limit 100 显式）／非默认远端分支=0 |
| 数据面 | gh 只读（pr/issue/api/runs）+ 本地 `.venv` 判据复跑；gh 写操作仅限本包落仓 PR 本身（经前门链） |

---

## 第一节：PR 终态表（本刀全部工单+承载 PR+mergeCommit+直合/豁免注记）

| 工单 | 承载 PR | mergedAt（UTC） | mergeCommit | 合入腿 | 注记 |
|------|---------|-----------------|-------------|--------|------|
| #719（刀3-M1 主修单 S1+S2+T2） | #720 | 2026-11-17T07:40:50Z | `9bf80f7f55ee4f84a653191f3927ef524601d69f` | board-sync 直合 | 门红一宗：首轮 ci-ok check_pr_ref_consistency 结构性红（linkback INFRA-1690 在 executor 冻结后落帖，Fixes 缺声明），补点名 6941677979 → 补单 run 44039028033 仅改 PR body 一行 → 三门绿直合；零人工合并、白名单两件不动 |
| #721（刀3-M2 特征化单 T3+T4） | #722 | 2026-11-17T09:11:21Z | `31060d3cd2f2d165d072165909858dba959b8d75` | board-sync 直合 | 零门红插曲（f4 前置规避实战验证：INFRA-1691 预写进点名文本）；首轮 quality-gate NOT_READY 结构性时序红一帧，board-sync 自愈直合，零人工干预、零补点名、零 rerun 指令（不动门逻辑——刀硬化六件禁区全程零触碰） |
| 刀3-CO 收档单（本包载体） | 见本包落仓 PR（工单卡去向表 CO 行回填） | —（本包合入时点） | —（本包合入 commit） | board-sync 直合（预期） | 纯 evidence/ 新建单 |

豁免注记：本刀无裁定豁免件、无会话直开件、无 CLOSED-unmerged 废案——前门链施工件 2/2 全直合，收档单第 3 件在途即本包。

---

## 第二节：G1-G7 红绿双时点判据复核表

红拍引用源＝开工证据包 `.mission-research/knife3-546/baseline-2026-11-17.md`（基线 main@46c5d1f，2026-11-17 本地实测）；绿拍＝main@31060d3 现场复跑（2026-11-17T10:0x-10:1xZ 快照窗内，`.venv/bin` 绝对路径）。

| 判据 | 命令口径 | 红拍（基线 46c5d1f） | 绿拍（main@31060d3） | 判 |
|------|---------|---------------------|---------------------|---|
| G1 五件 pytest | `.venv/bin/python -m pytest tests/test_lead_engine.py tests/test_l0_noise_contract.py tests/test_redact_secrets_behavior.py tests/test_retire_shards_contract.py tests/test_droid_review_lead_workflow.py -q` | 四件（l0 文件缺位）**295 passed rc=0**，collect-only 295=151/18/57/69（baseline 组1/组3） | **357 passed in 43.84s rc=0**；collect-only **357**（151/43/18/57/69）——295→338（M1 +43）→357（M2 +19），只增不减 | ✓ |
| G2 一行式断言矩阵 | `.venv/bin/python -c "…_is_noise_path 七断言…"` | **rc=1** AssertionError（子串实现误剔面断言必败，baseline 组2，红拍在案） | **rc=0**（目录段成员匹配落地） | ✓（红→绿） |
| G3 T2② 披露锁 | `.venv/bin/python -m pytest tests/test_l0_noise_contract.py -q`＋`rg -c 'noise_filtered' pack_lead_diff.py` | 文件缺位（N/A，红拍口径＝文件不存在） | **43 passed in 0.82s rc=0**；rg 命中 **7**（≥1）；混合集 sandbox stderr noise_filtered=1 且 evil.py +++ 行零命中（用例内锁定） | ✓ |
| G4 fold 表驱动 | `.venv/bin/python -m pytest tests/test_lead_engine.py -k TestFoldWindowTableDriven -q` | 开工态 @9bf80f7＝**151 deselected / 0 selected rc=0**（类不存在，工单判据原文「开工前基线=0 selected」） | **8 passed, 151 deselected in 0.51s rc=0**（0→8 只增） | ✓（0→8） |
| G5 redact 全账 | `.venv/bin/python -m pytest tests/test_redact_secrets_behavior.py -q`＋collect-only | 基线 @9bf80f7＝collect-only **18**（186 行文件） | **29 passed in 0.70s rc=0**；collect-only **29**（18→29，+11 只增不减） | ✓ |
| G6 边界白名单 | `git diff 46c5d1f..origin/main --name-only` | —（红拍口径=N/A） | 恰四件＝{pack_lead_diff.py, test_l0_noise_contract.py, test_lead_engine.py, test_redact_secrets_behavior.py}（两 PR diff 并集，⊆ 白名单四件）；零 diff 硬边界五件（prepare_lead.sh/redact_secrets.sh/droid-review-lead.yml/droid-review.yml/run_lead.sh）专项 diff=**0 行**；刀2 硬化六件零触碰 | ✓ |
| G7 trace 台账 | `.venv/bin/python …/verify_ledger.py`（mission 70369b3f 侧） | 基线 rc=0（开工前实测在案） | **rc=0：ledger OK: 16 modules, 196 unique death codes, gaps=21, plans=16 (done 16)**；M-PREP trace **20 条全合法回指**（17 死因码格式锚+待补①②③，随修⑰ l0_noise_silent_drop 已闭环） | ✓ |

G2 红拍字面（baseline-2026-11-17.md 组2，2026-11-17 12:41 本地时）：`AssertionError`，rc=1——同命令绿拍 rc=0，红转绿双时点成立。

---

## 第三节：执行证据三件套（逐单：工单号+点名评论 id+executor run 号）

| 单 | 工单 | 点名评论（初） | executor run（初） | 补充点名/补单 run | frontdoor run（受理面） | 三件套判 |
|----|------|---------------|-------------------|------------------|------------------------|---------|
| 刀3-M1 主修单 | #719（created 06:41:30Z，author=hdot123，closed completed 07:40:51Z 自动） | 6941034672（06:52:29Z，OWNER，首行 `@droid developer --`，👍 06:52:47Z） | 44034472923（repository_dispatch 06:52:48Z → success 07:15:52Z；payload 校验行 `task_id=gh-719-6941034672`） | 补点名 6941677979（07:28:35Z，👍）→ 补单 run 44039028033（task_id=gh-719-6941677979，success 07:39:2xZ） | 44034440638（06:52:32Z success，gate & dispatch） | 齐 |
| 刀3-M2 特征化单 | #721（created 08:28:2xZ，author=hdot123，closed COMPLETED 09:11:23Z 自动） | 6942880214（08:30:04Z，OWNER，首行 `@droid developer --`，👍 受理） | 44047457118（repository_dispatch 08:31:25Z → success 09:02:3xZ，历时 31min；payload 校验行 `task_id=gh-721-6942880214`） | 无（零补点名——INFRA-1691 预写规避门红） | 44047383506（08:30:55Z success） | 齐 |
| 刀3-CO 收档单 | 本包落仓工单（铸单后回填） | 本单点名评论（发出后回填） | 本单 executor run（接单后回填） | — | — | 回填制（本包正本在点名文本内，工单正文含验收判据） |

task_id 三面核验（接单判据，f4 增补口径）：两单均 ① run log payload 校验行含 task_id ② 执行分支名含 task_id 全串（gh-719-6941034672-l0-noise-fix / gh-721-6942880214-t3-fold-t4-redact）③ PR body 首行 task_id 一致。注：repository_dispatch 型 run displayTitle 恒为 `droid-task`（workflow 无 run-name 块），「标题含 task_id」字面按三面口径核验。

---

## 第四节：点火判据四条回执（大哥 2026-11-17 07:50 裁定口径）

| # | 判据 | 刀3-M1（#719） | 刀3-M2（#721） | 判 |
|---|------|---------------|---------------|---|
| 1 | 点名已发（人类身份+首行命令格式） | 评论 6941034672，user=hdot123，author_association=OWNER，首行 `@droid developer --` | 评论 6942880214，user=hdot123，OWNER，首行同格式 | ✓✓ |
| 2 | 执行器自行接单 | run 44034472923 由评论 👍 自然触发 dispatch，零手动 dispatch；task_id=gh-719-6941034672 三面在案 | run 44047457118 同口径；task_id=gh-721-6942880214 三面在案 | ✓✓ |
| 3 | run 号可查 | 44034472923（初）＋44039028033（门红补单） | 44047457118 | ✓✓ |
| 4 | 点名模型经 CF 网关真消耗（机器证据口径） | 两 run「Assert factory_credits (BYOM-only)」步 GREEN：44034472923 `factory_credits=0, input_tokens=38462, output_tokens=47381`；44039028033 `factory_credits=0, input_tokens=25045, output_tokens=10850`；BYOM_MODEL=custom:DeepSeek-V4.1-Flash-Go | run 44047457118 GREEN：`factory_credits=0, input_tokens=59275, output_tokens=72665, cache_read_input_tokens=1685184, ttft_ms=5598.05, num_turns=40` | ✓✓ |

网关侧日志＝大哥亲验面，非 mission 验证面（mission.md 双轨裁定）；机器证据四 run 全 GREEN，无缺失。

---

## 第五节：尾巴登记册（未了事项+去向+责任席）

| # | 尾巴 | 去向 | 责任席 |
|---|------|------|--------|
| 1 | **T2② 规格张力呈裁**：工单 #719 T2② 原文「evil.py 的 +++ b/ 行零入装」与 S1/G2「evil.py 必判 False=必须入装」矛盾。executor 按 S1/G2 语义执行（`tests/test_l0_noise_contract.py:176` 断言 evil.py 行在 text 中＝已入装；noise_filtered=1 计真噪音 web/dist/bundle.js），G2/G3 双绿佐证判据吻合（本包第二节绿拍）。指针：PR #720「未做事项」首条、f3 handoff discoveredIssues[0]。若大哥裁按 T2② 字面改判，需重开工单修用例断言面 | 收档包尾巴册+呈大哥裁定（本行即载体）；裁前维持 S1/G2 语义交付态 | 大哥裁定 |
| 2 | PR #722 首轮 quality-gate NOT_READY 结构性时序红归因 | 本包第一节 M2 行注记+第一节首部注记已归档（NOT_READY≠质量红，failed=[] 恒空，board-sync 自愈直合，不动门逻辑） | 已销账（归档完成） |
| 3 | #721 板行缺「类别=开发」字段（与 #658 裁定/#719 阳性对照/evidence 自记三处矛盾）；#721 assignee=hdot123 系前门链自动行为 | f6-closeout-ledger 收口时补设字段并同步更正 evidence/m3-m2line.md 板面记载；assignee 仅注记不处置 | closeout-worker（f6） |
| 4 | #546 板面两字段滚动（Status→已验收、Formal Dispatch→已收口）与关单裁定；#545（刀2）补关 | f6 板面收口动作（本包第六节去向表 T-545/T-546 行已定性） | closeout-worker（f6） |
| 5 | Linear 登记卡（TASK-24）回填终态（Done+结束时间+自洽总结五节） | f6 收口动作，立即执行不等次日 | closeout-worker（f6） |
| 6 | CF 网关侧日志亲验（四 run factory_credits=0 机器证据已判过，网关侧为大哥亲验双轨面） | 大哥亲验后告知结果；非 mission 验证面，不阻塞收档 | 大哥 |
| 7 | CO 收档单三件套回填（工单号/点名评论 id/executor run 号） | 本包第三节 CO 行回填制——铸单+点名+接单后逐格回填；承载 PR/mergeCommit 第一节 CO 行回填 | closeout-worker（f5 本席，回填时点=本单前门链收敛后） |

---

## 第六节：工单卡去向表（本刀工单逐张：关单/转挂/保留+理由）

| 卡 | 物 | 三选一 | 去向/依据 |
|----|----|--------|----------|
| CO-719 | #719 刀3-M1 主修单工单卡 | 已关（自动） | PR #720@9bf80f7 MERGED 后 GitHub 自动关单（07:40:51Z state=closed completed）；板面行 PVTI_lAHODy384c4BqfEzzhJZnqI 类别=开发 在册；关单已成立无需再动 |
| CO-721 | #721 刀3-M2 特征化单工单卡 | 已关（自动） | PR #722@31060d3 MERGED 后自动关单（09:11:23Z COMPLETED）；板面行 PVTI_lAHODy384c4BqfEzzhJbMJc 类别=开发 缺失（尾巴#3，f6 补设）；assignee=hdot123 自动行为仅注记 |
| CO-CO | 刀3-CO 收档单工单卡（本包载体） | 施工完即关 | 本刀工单默认去向＝施工完即关；PR 直合 MERGED 后自动关单随前门链成立，不做额外人工关单动作；板面行随 board-sync 滚动 |
| CO-546 | #546 刀3 计划卡 | **待关（f6 裁定动作）** | 刀3 交付面全合入（#720/#722＋本包）+本收档包在案；板面 Status=已验收、Formal Dispatch=已收口后按裁定关单（f6 执行）；非裸挂——去向载体＝本行+f6 |
| CO-545 | #545 刀2 计划卡 | **待关（f6 裁定动作）** | 刀2 已收官 37/37（#717@46c5d1f 在 main）；大哥 2026-11-17 裁定「不挡点火、closeout 处置」；板面字段现值 Status=待验收/Formal Dispatch=已收口（f6 补关时一并滚动核验） |
| CO-718 | #718 自愈链自动卡（board-sync PR #717 卡点） | 保留（机制面） | board-sync 自动立卡；#717 已合入 main（刀2-CO 包），卡点已消；机制卡随机制或人工关，非本刀无主物 |

去向前置声明：#719/#721 两张工单卡已随合入自动关闭（平台机制），去向表记录终态；#546/#545 关单属 f6 裁定面动作，本包只定性不执行；#718 机制卡保留观测。

——本包六节齐。收档成立判定：①②③节缺一不成立（三件套/双时点表/PR 终态逐件在案）；⑤⑥节尾巴全标注去向无裸挂；第四节四判据两单全 ✓。CO 行回填完成后本包即为终版。
