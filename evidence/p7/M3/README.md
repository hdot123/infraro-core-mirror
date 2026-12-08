# VAL-P7-M3 · 重跑腿单源收敛 + 上限统一最多 2 次 + 死代码处置

病单 M3 三面：① workflow bash 另写 attempt 判定（双实现）；② bash 数值
语义实际=最多 1 次重跑 vs parse RERUN_MAX=2（次数差一位）；③ parse 进程级
去重集合是死代码。

## 修复前（HEAD fb4e505 rerun-infra 步）

```bash
ATTEMPT=$(gh run view ... --jq .attempt)          # bash 自取 attempt
...
if [ "${ATTEMPT:-1}" -ge "$RERUN_MAX" ]; then     # bash 独立上限判定
  echo "attempt=${ATTEMPT} 已达上限 ..."
  exit 0
fi
gh run rerun ...
```

- 双实现：上限判定在 bash（与 parse.should_rerun 平行）。
- 次数差一位：首跑 attempt=1，`1 >= 2` 假 → 重跑成 attempt=2；再失败
  attempt=2，`2 >= 2` 真 → 停。表面看=2，但 attempt 语义下首跑失败后
  实际只重跑 **1 次**（attempt=2 即终态），与 RERUN_MAX=2（最多 2 次重跑）
  差一位。
- 死代码：parse `_inflight_rerun_keys` 模块级集合——workflow 每次重跑都是
  新进程，进程内集合永不命中，去重面零实效。

## 修复后（本批）

- **判定单源**：rerun 步内联 Python 调 parse：
  `infra_signatures_hit`（签名面）+ `should_rerun(rerun_count, is_infra)`
  （infra+次数帽同函数）；bash 不再有任何 `-ge "$RERUN_MAX"` 比较
  （rg 零匹配）。
- **上限=2 语义**：`should_rerun(rerun_count=0/1)` 放行、`=2` 拒——
  rerun_count=当前已重跑次数（0=首跑失败），重跑动作最多发生 2 次。
- **计数持久化**：run 注解（board-sync-rerun-tracker check-run）summary
  承载 `attempt=<n>`（n=已发生重跑次数）；下轮重跑腿从日志读注解恢复
  计数——「删或改 run 注解持久化」走改注解路径（注解本就在写，语义从
  留痕升级为计数真源）。
- **死代码处置**：`_inflight_rerun_keys` 集合删除，should_rerun 纯函数化
  （同入参同输出）；调用形态兼容旧 4 参形态与 (count, is_infra) 新形态。

## rg 断言

```
$ rg -n '\-ge "\$RERUN_MAX"|attempt.*\-ge' .github/workflows/board-sync.yml
（零匹配）
```

## 契约测试（TestRerunLegSingleSource / TestInfraSignature）

| 用例 | 锁面 |
|---|---|
| test_rerun_job_calls_parse_rerun_decision | rerun 步调 parse.should_rerun |
| test_rerun_job_has_no_independent_cap_compare | 步内 bash 上限比较退场 |
| test_rerun_cap_is_exactly_two | 0/1 放行、2 拒（实际上限=2） |
| test_parse_has_no_process_local_dedup_state | 冷子进程首脉冲放行（死代码除名） |
| test_workflow_rerun_max_pin_matches_parse | env RERUN_MAX=2 ≡ parse.RERUN_MAX |
| test_rerun_dedup_is_per_call_not_process_cached | 纯函数化（同入参同输出） |

## 测试输出

见 `../p7-val-pytest.txt`（157 passed）。

---

## 勘误（2026-11-08，scrutiny r1 阻断修复——rerun 计数持久化读写面错配）

### 回归事实（validator 独立复证 + 本地复证）

修复后形态（上一节「修复后」第 4 条）自称「下轮重跑腿从日志读注解恢复计数」
——**读写面错配，计数从未生效**：

- **写面**：`board-sync.yml` rerun 步 POST check-run `board-sync-rerun-tracker`
  `output[summary]=attempt=<rerun_count+1>`（活体 id 128492521918，
  summary=`attempt=1 hits=[]`——写面工作正常）。
- **读面**：同步骤内 Python 对 `gh run view --log` 的**尾部 400 行 run 日志**
  `reversed(splitlines)` grep `attempt=`——**check-run summary 永不进 run
  日志**（日志只含步 stdout；注解经独立 API 落 check-runs 面）。
- **后果链**：日志里没有 `attempt=` → `rerun_count` 恒 0 →
  `should_rerun(0, is_infra=True)` 对 infra 失败恒放行 → **重跑上限从
  RERUN_MAX=2 退化为 ∞**（等价回归到病单 M3 修前「次数差一位」更差形态）。
- **活体**：commit 335d277 tracker check-run **恒 attempt=1**（写面每轮都以
  rerun_count=0 算出 attempt=1）；QG run 42344116242 attempt=1。
- **掩盖面**：批0 三翻值后（MERGE_BOARD_ENABLED=disabled +
  PR_QUEUE_KILL_SWITCH/WATCHDOG_KILL_SWITCH=enabled）重跑腿停摆，缺陷潜伏；
  **#578（wr 腿取数守卫）合入、刹车恢复后，上限失守即转现实**。

### 修法（expectedBehavior 两路择一：native attempt 路）

与既有 wr 守卫取数形态对齐（同族 `gh run view --json`）：

1. **读面改 native attempt**：`HEAD_SHA` 单调用面扩为
   `gh run view "$WR_RUN_ID" --json headSha,attempt --jq '[.headSha,(.attempt // "")] | @tsv'`
   → `ATTEMPT` 注入 decision Python；换算单源=新增
   `parse.rerun_count_from_attempt`（attempt-1；空/垃圾/0/负 fail-closed
   归 0，只少不多）。旧日志 grep 读面退场（rg 零匹配）。
2. **写面不动**：tracker 注解 summary 恒 `attempt=<rerun_count+1>`（降级
   留痕面，不再承载计数）；GitHub run attempt 本身即持久化重跑轮次——
   读写面同源。
3. **上限语义恢复**：attempt=1→rerun_count=0 放行；attempt=2→1 放行；
   attempt=3→2=RERUN_MAX 拒——**attempt≥2 不再重跑的语义恢复**（实际上限
   =2 次重跑）。

### replay 契约测试（读写面会合锁，tests/test_board_sync_workflow.py::TestRerunCounterRoundTrip，8 项）

红先行实证（stash workflow+parse 只留新测试）：**6 failed / 2 passed**
（passed=attempt 矩阵的 should_rerun 两锚在旧码下同值）。红面重放
`attempt=2` 帧直接复现活体症状：旧码写面算出 `attempt=1`（rerun_count 恒 0
的直接物证——335d277 「tracker 恒 attempt=1」同形态）。

| 用例 | 锁面 |
|---|---|
| test_rerun_count_from_attempt_matrix | attempt-1 换算+垃圾 fail-closed 归 0 |
| test_tracker_summary_format_round_trip_contract | 读写面算术恒等式 rerun_count_from_attempt(n+1)=n + 写面 jq 表达式文本锚 |
| test_cap_semantics_restored_attempt2_no_rerun | attempt 1/2 放行、3 拒（上限语义恢复终态断言） |
| test_rerun_leg_reads_native_attempt_not_log_grep | 接线：headSha,attempt 同调用面在位；日志 grep 读面退场（rg 锚） |
| test_attempt_env_key_cross_face_consistent | ATTEMPT env 键跨面一致（shell 注入≡python 读，M2 教训面） |
| test_replay_attempt2_still_reruns_then_attempt3_hits_cap | **行为级重放**（knife06 形态）：写面产物形态（run view tsv）喂读面路径——attempt=2 放行+tracker attempt=2 留痕；attempt=3 零 rerun 调用（回归杀手） |
| test_replay_attempt1_first_failure_reruns_tracker_attempt1 | 首跑帧 round-trip 起点（attempt=1→放行→tracker attempt=1） |
| test_replay_attempt_garbage_fails_closed_zero_count | 读面垃圾进料 fail-closed（空 attempt→rerun_count=0→首跑语义） |

既有两重放测试（TestWiringReplay rerun 腿）stub 同步真实调用形态
（headSha,attempt tsv handler）。

### 与 #578 同块协调

#578（task/p8-wr-leg-noise-fix）改同文件 rerun 步刹车取数面（BRAKE_LABELS
守卫）+文件头同块注释+parse 追加 parse_brake_labels。本修复**开新分支
task/p7-m3-rerun-counter-fix off main**（#578 保持 OPEN，未含其提交）：
- 布线收敛：本修复所有 hunk 落在 rerun 步 615 行之后的计数/判定区（4 hunk：
  :611-616 取数面、:649-652 DECISION 注入行、:658-668 计数块、:678-686 写面
  注释）；#578 的 hunk 落在 18-21 行头注释、626 行内嵌 case 前置闸、637-647
  刹车取数守卫——**工作区零重叠，git 层面可无冲突叠加**。
- 文本收敛：唯一同块文本=文件头 18-21 行 R2① 注释（本修复初版曾扩写勘误
  锚，为免与 #578 版本双写冲突**撤回**，勘误锚以 parse docstring+步内注释
  +VAL 勘误段为权威载体）；两 PR 皆不动对方的 case 闸/守卫块。

### 验证输出（2026-11-08 本地）

- `pytest tests/test_board_sync_workflow.py -q --no-cov` → **122 passed**
  （114 既有+8 新增）。
- `pytest tests/test_frontdoor_parse.py -q --no-cov` → 60 passed（前门过关项
  不破）。
- `actionlint .github/workflows/board-sync.yml` → clean。
- `ruff check scripts/board_sync_parse.py` / `ruff format --check` → clean。
- 活体复核：tracker 128492521918 summary=`attempt=1 hits=[]`（写面在案）；
  QG run 42344116242 `--json attempt` = 1（读面数据源在案，attempt 字段
  可用性实证）。
