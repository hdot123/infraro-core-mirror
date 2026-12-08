# VAL-CI-001 真 PR 合入链证据（B1-B3 逐 PR checks 快照＋合并记录）

取证时点：2026-11-23（F5 收档窗口）｜工具：gh pr view / gh pr checks 只读快照（hdot123）。
本 mission 施工 PR 共 8 个，全部 MERGED；本节深走查 B1-B3 三批主链，其余 5 个附快照。
终态锚（本件取证时点）：origin/main = `8147cea`（PR #833 squash 合并 commit）；收档包终态锚已前移至 f59b048（01 号件锚句，#837 合并）——本件锚＝F5 取证窗口时点帧，非当前终态。

## 1. 逐 PR 状态与合并 commit（gh pr view 快照）

| PR | 批 | 标题要点 | state | mergedAt | merge commit (squash) | autoMerge |
|---|---|---|---|---|---|---|
| #826 | B1 | 符号级 import 面墙（schema v3＋api 双形态＋--impact） | MERGED | 2026-11-22T16:36:41Z | `61b75ada35c0a7a889999f65b15247347c80189b` | false* |
| #827 | B2 | 事件/制品/状态/uses 契约面墙（协作五键＋四判词） | MERGED | 2026-11-22T17:52:17Z | `6d24912ee3bc811641b699ba7d71c1d0cdc24567` | true |
| #830 | B3 | 兜底收窄与单源化（SYS-DOCS 逐件＋共享解析器＋混合守卫） | MERGED | 2026-11-22T22:26:21Z | `d2705482abbde7fc2e13907b5911d5671eeb67e9` | true |
| #828 | ci-repair | QG 死锁根治（wr 腿独立并发组＋判别器 json 解析） | MERGED | 2026-11-22T17:39:40Z | `441433bda19d6b956aa75418d4f7792f629d3334` | true |
| #829 | ci-repair | QG 死锁证据包七件（ci-repair 收档） | MERGED | 2026-11-22T18:13:07Z | `25d9956b127d7230a8b18c94144e5dbe8b29fe58` | true |
| #831 | scrutiny-fix | scrutiny r1 四项收拢（多行 flow＋impact 四面＋符号捕获收口） | MERGED | 2026-11-23T00:16:59Z | `0eb367d42327cf46512eb8a681354be35e6cb600` | true |
| #832 | race-fix | 真树变更互斥锁单源化（tree_probe_lock） | MERGED | 2026-11-23T01:46:47Z | `041181f48396f9d20e775c6b9e64b6c47697840b` | true |
| #833 | adv r1+r2 | F4 对抗复核收口（五族修正＋24 判例常驻） | MERGED | 2026-11-23T08:23:38Z | `8147cea7d0759f85a5c94833831315a1e99f2843` | false* |

\* #826/#833 autoMergeRequest 快照 false：两 PR 的合并＝token 直接 squash（原始时间线口径：mergedBy=hdot123 于 checks 全绿后直接执行 squash 合并，非 auto-merge 腿排队承载——required checks 全绿前置未绕过、零 --admin；#833 时点在 F4 worker 会话内按 --auto --squash 流程登记，实际落地形态为直接 squash）。

## 2. B1-B3 全链走查（guards → ci-ok → quality-gate → auto-merge）

### PR #826（B1）终态 checks 快照（gh pr checks）

关键 check 全 pass：guards pass（1m39s, run 45030323611）→ ci-ok pass（35s, job 137235854917）→ quality-gate pass（46s, run 45030323652＋PR 腿原生帧）→ substrate-gate-suite pass（3m35s）→ pytest pass（4m56s）→ test-groups pass（3m54s）→ Board sync & PR pipeline pass（15s）。skipping 面（机器可判定事件语境）：quota-sweep/P7 fallback tick/Execute droid task（dispatch 语境限定）、Coverage Audit/Full Regression（schedule nightly 限定，qa.yml:91/151 if 锁）、R2 infra rerun（fail 语境限定）。完整快照 30 行见本文件附录 A。

### PR #827（B2）终态 checks 快照

同构全绿：guards pass（1m36s, run 45051109399）→ ci-ok pass（21s）→ quality-gate pass（2m49s, run 45051109394）→ substrate-gate-suite pass（2m11s）→ Board sync & PR pipeline pass（13s）。附录 B。

### PR #830（B3）终态 checks 快照

同构全绿：guards pass（1m23s, run 45077035006）→ ci-ok pass（22s）→ quality-gate pass（6m59s, run 45077035063）→ substrate-gate-suite pass（2m12s）→ Board sync & PR pipeline pass（19s）。附录 C。

### 链语义核验（非配置文本宣称的证据链）

1. **guards 恒跑**：三 PR 的 guards job 均 pass 落帧（run id 在案）——guards job 两腿门
   （push 恒跑 ∨ same-source PR，ci.yml job if）在 PR 腿放行；Module wall guard 步零 step-if
   零 continue-on-error（tests/test_module_wall_ci_wiring.py 7 判例常驻）。
2. **ci-ok success-only**：ci-ok 需 guards 全绿才落 pass 帧（ci.yml ci-ok needs＋逐 job
   success-only 判定，test_ci_ok_collects_guards_success_only 锁）；三 PR ci-ok 均 pass。
3. **quality-gate**：wr 腿 API 真值帧（quality-gate-wr-<run_id> 独立并发组，#828 后语义）
   ＋PR 腿原生 check-run；三 PR 终态均 pass（#826 46s / #827 2m49s / #830 6m59s）。
4. **squash 合入双形态**：ruleset required（ci-ok·quality-gate·substrate-gate-suite）全绿后落 squash 合并——#827/#830（及 #828/#829/#831/#832）由 auto-merge 腿排队完成（autoMergeRequest 快照 true）；#826/#833 为 token 直接 squash（原始时间线：mergedBy=hdot123 于全绿后直接合并，autoMergeRequest=false＝非排队腿承载）。两形态 mergeCommit 均单 commit 且 main 历史线性（git log 8147cea←041181f←0eb367d←d270548←25d9956←6d24912←61b75ad），零 --admin、required checks 前置零绕过。
5. **真红可拦实证**（链有效性反证）：B1 批 CI 曾红 5 个修复 commit（tree 锁竞态，PR #826
   修复链 run 45016352500/45024502902 留痕）——guards/ci-ok 对真变更集的红帧实际拦截过
   合并推进，证明链非恒绿橡皮章；#828/#829 系 QG 死锁形态的诊断与根治件（diagnosis 留证
   evidence/step4-api-wall/ci-repair/）。

## 附录 A：PR #826 checks 终态快照（gh pr checks，30 行全量）

```
Board sync & PR pipeline	pass	15s	run 45044811698
Boundary & Security Guard Tests	pass	2m3s	run 45030323621
CLI End-to-End Smoke Tests	pass	1m44s	run 45030323621
Inflight slot release	pass	35s	run 45044811614
Schema & Migration Tests	pass	2m16s	run 45030323621
Security & Policy Tests	pass	2m8s	run 45030323621
advisory-bundle	pass	2m8s	run 45030323611
authorization-gate	pass	22s	run 45044811794
ci-ok	pass	35s	job 137235854917
cleanup	pass	1m54s	run 45044811794
doc-checks	pass	1m20s	run 45030323611
e2e-tests	pass	1m58s	run 45030323611
guards	pass	1m39s	run 45030323611
health-check	pass	1m15s	run 45030323611
integration-tests	pass	2m5s	run 45030323611
lint-bundle	pass	1m23s	run 45030323611
pytest	pass	4m56s	run 45030323611
qa-ok	pass	10s	run 45030323621
quality-gate	pass	46s	run 45030323652
quality-gate（PR 腿原生帧）	pass	0	runs/137236588889
quota-sweep	skipping	0	（dispatch 语境限定）
R2 · infra failure rerun	skipping	0	（fail 语境限定）
Coverage Audit (threshold 45%)	skipping	0	（qa.yml:91 schedule/dispatch 限定）
type-bundle	pass	1m27s	run 45030323611
P7 · fallback tick	skipping	0	（tick 语境限定）
Execute droid task	skipping	0	（droid-task dispatch 限定）
test-groups	pass	3m54s	run 45030323611
absence-sentinel	skipping	0	（dispatch 语境限定）
substrate-gate-suite	pass	3m35s	run 45030323611
Full Regression (Nightly only)	skipping	0	（qa.yml nightly schedule 限定）
```

## 附录 B：PR #827 checks 终态快照（关键行）

```
Board sync & PR pipeline	pass	13s	run 45051854008
guards	pass	1m36s	run 45051109399
ci-ok	pass	21s	job 137298215756
quality-gate	pass	2m49s	run 45051109394
quality-gate（PR 腿原生帧）	pass	0	runs/137298741746
qa-ok	pass	15s	run 45051109378
substrate-gate-suite	pass	2m11s	run 45051109399
pytest	pass	5m20s	run 45051109399
test-groups	pass	3m53s	run 45051109399
advisory-bundle / type-bundle / lint-bundle / doc-checks / e2e-tests / integration-tests / health-check	pass	（全绿）
Coverage Audit / Full Regression	skipping	（qa.yml schedule 限定）
```

## 附录 C：PR #830 checks 终态快照（关键行）

```
Board sync & PR pipeline	pass	19s	run 45077726723
guards	pass	1m23s	run 45077035006
ci-ok	pass	22s	job 137378209811
quality-gate	pass	6m59s	run 45077035063
quality-gate（PR 腿原生帧）	pass	0	runs/137378541010
qa-ok	pass	12s	run 45077035139
substrate-gate-suite	pass	2m12s	run 45077035006
pytest	pass	5m43s	run 45077035006
test-groups	pass	4m7s	run 45077035006
advisory-bundle / type-bundle / lint-bundle / doc-checks / e2e-tests / integration-tests / health-check	pass	（全绿）
Coverage Audit / Full Regression	skipping	（qa.yml schedule 限定）
cancel-on-ci-fail	skipping	（ci-fail 语境限定）
```
