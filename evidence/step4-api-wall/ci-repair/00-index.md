# QG 死锁修复证据包（ci-qg-deadlock-repair · 2026-11-22）

## 00 索引

| 件 | 内容 |
|----|------|
| `02-merge-record.md` | 三 PR 合并记录＋合并后三件事终态回填（#826 61b75ad / #828 441433b / #827 6d24912e） |
| `03-contract-first-red.txt` | 修复前 RED：`test_wr_leg_uses_independent_concurrency_group`（wr 腿无独立 concurrency 组）＋ `test_echo_pollution_does_not_mask_true_not_ready_marker`（判别器取最后一条候选＝回显假帧 → 拒绝 rerun）2 failed，rc=1 |
| `04-fix-green.txt` | 修复后绿：判别器行为套＋concurrency 契约 41 passed |
| `05-fixture-pollution-lines.txt` | 活体污染标记行（#826 死锁帧 attempt log /tmp/826a1.zip 回放）：全部 QG_RESULT 候选行＝bash -x 源码回显（ANSI 色码），其中一行「值」恰为合法 JSON 假帧 `{"outcome":"FAILURE","reason":"missing_qg_result_line"}` |
| `06-828-selfrerun-snapshot.json` | Part D 自助 rerun 留证：rerun 前 checks 快照（wr 真值帧＋三 peer 全绿＋死锁帧在场）＋ rerun 后 attempt=2 success（每 PR 至多一次规程内） |

## 死锁帧锚（活体，2026-11-22）

| PR | head | PR 腿 run（死锁帧） | wr 真值帧（SUCCESS） | 解锁 |
|----|------|--------------------|---------------------|------|
| #826 | 71996d1 | run 45030323652 attempt=1 conclusion=cancelled（judge job 137232292393 cancelled；unlock-rerun job 137234724317 cancelled） | check-run 137236588889 success | `gh run rerun 45030323652` → attempt=2 SUCCESS（原生绿帧落位，rerun 前后 checks 快照见下方时间线） |
| #827 | b9e0a4e | run 45030264917 attempt=1 conclusion=cancelled（judge job 137232105657 cancelled；unlock-rerun job 137233693893 cancelled） | check-run 137234984902 success | `gh run rerun 45030264917` → attempt=2 SUCCESS |

解锁合并：两 PR 均非前门链（body 无 task_id=、分支非 task/ 前缀），board-sync 直合腿不承接 →
走原生 auto-merge（`gh pr merge --auto --squash`，禁 --admin）：

- #826 auto-merge enabledAt 16:36Z → MERGED 2026-11-22T16:36:41Z，mergeCommit `61b75ad`
- #827 auto 排队后因 #826 落地产生 4 文件冲突（module-capabilities.toml / check_module_wall.py /
  test_api_symbol_contract.py / test_module_capabilities_contract.py）→ DIRTY → auto-merge 撤单；
  b2 分支本地合并 origin/main（a8822b5，4 冲突文件取 b2 超集侧——`git diff 71996d1 b9e0a4e` 证
  b2 对四文件全部为严格超集）→ 推送后重挂 auto → **MERGED 2026-11-22T17:52:17Z mergeCommit
  `6d24912e`**（02-merge-record 终态回填）

## 修复 PR（#828）自身链与 Part D 自助 rerun

- 修复 PR #828：cc2bda1 帧 PR 腿 judge 17:08:15 被旧 YAML wr 腿砍死；ba91c11（key-registry
  行锚对齐）后 PR 腿 judge 17:28:04 同病（wr 腿读的仍是 main 旧 YAML）——按 mission AGENTS
  「CI 死锁应急处置」执行每 PR 至多一次的同款 rerun（run 45049195112 → attempt=2 SUCCESS，
  快照 06 件）→ 原生绿帧落位 → **MERGED 2026-11-22T17:39:40Z mergeCommit `441433b`**。
- 修复入 main 后 wr 腿独立组生效：wr QG runs 45051824409/45051775926/45051407619/
  45051384843 连续 success 零 cancelled（新生态活体验证）。规程作废。

## 根因链（三帧咬合）

1. **共享 concurrency 组**：quality-gate.yml 组键 `quality-gate-pr-<N>`（PR 腿与 wr 腿同组）＋
   cancel-in-progress —— QA 完成早于判官 570s 预算时，wr 腿 run 入组砍死在判的 PR 腿 run →
   原生 quality-gate check-run 落 cancelled（死锁帧）。
2. **判别器失明（双缺陷）**：被砍 run 的 attempt log 无判官真值 QG_RESULT 行（judge 被 mid-run
   砍死）；唯一候选行全是 bash -x 源码回显（05 件），旧判别器「最后一条候选行」取法命中回显
   行 → jq 解析爆错/误读假 outcome → 永远拒绝 rerun（unlock-rerun job 自身也随同 run 被
   concurrency 砍成 cancelled，双重失明）。
3. **合并执行体缺口**：ruleset required check BLOCKED → 无自动合并腿可达（#824/#820 前科靠
   人工 rerun 掩盖，自愈链从未工作）。

## 修复（commit cc2bda1，纯编排——判词语义与 fail-closed 零变化）

1. wr 腿组键分叉：`quality-gate-wr-<run_id>`（wr 帧天然唯一，CI/QA 双上游同时完成零互砍）；
   PR 腿组面 `quality-gate-pr-<N>` 保留（cancel-in-progress re-push 语义不变），对齐 yml
   unlock-rerun「judge 腿跑完再 rerun」注释语义。
2. 判别器标记提取：逐候选行 `json.loads`＋outcome 键校验、取最后一条可解析（纯噪声行天然
   解析失败被跳过）；NOT_READY-only rerun、真 FAILURE 永不 rerun、fail-closed 全部零变化。

契约测试：tests/test_quality_gate_contract.py::TestQualityGateConcurrency 新增 2 例（wr 组
分叉＋cancel-in-progress 保持）；tests/test_qg_unlock_rerun.py 新增 3 例（活体污染回放不
rerun／真值+回显共存取真值／多条可解析取最后）。QG 判官语义面 128 件零回归。

## 06 解锁时间线（gh 只读快照留证）

```
#826（head 71996d1，PR 腿 run 45030323652）
  rerun 前：PR 腿 run 45030323652 completed/cancelled attempt=1
            jobs: quality-gate 137232292393=cancelled, unlock-rerun 137234724317=cancelled
  rerun 派发：gh run rerun 45030323652（2026-11-22 ~16:05Z，非 --admin）
  rerun 后：attempt=2 completed/SUCCESS（job 137269937607 pass 46s）
            原生 quality-gate check-run → success（head 上绿帧落位）
  合并：    gh pr merge 826 --auto --squash（board-sync 直合腿不承接非前门链 PR——
            body 无 task_id= 键、分支非 task/ 前缀，is_frontdoor_pr=false）
            → MERGED 2026-11-22T16:36:41Z mergeCommit 61b75ada35c0a7a889999f65b15247347c80189b
  checks 快照（合并帧）：quality-gate pass ×2（PR 腿 attempt=2 + wr 真值帧 137236588889）

#827（head b9e0a4e，PR 腿 run 45030264917）
  rerun 前：PR 腿 run 45030264917 completed/cancelled attempt=1
            jobs: quality-gate 137232105657=cancelled, unlock-rerun 137233693893=cancelled
            wr 真值帧 check-run 137234984902 success 在场
  rerun 派发：gh run rerun 45030264917（2026-11-22 ~16:09Z）
  rerun 后：attempt=2 completed/SUCCESS
  合并：    gh pr merge 827 --auto --squash → 排队；#826 落地后 b2 与 main 4 文件冲突
            （DIRTY，auto 撤单）→ b2 分支合并 origin/main（a8822b5，冲突四文件取 b2
            超集侧）→ 推送重挂 auto → MERGED（02-merge-record 补终态锚）
```

规程符合性：每 PR 至多一次 rerun（#826 一次、#827 一次，均留证如上）；全程零 --admin、
零 ruleset/branch protection 触碰。
