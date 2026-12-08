# 批2 CI SIGPIPE/141 诊断与最小修复（step3-b2-sigpipe-diagnosis）

> PR #823 重推后 test-groups（`-m schema -n 4`）连续两轮红于
> `tests/test_quality_gate_contract.py::TestWrLegLaneSupply`（两轮不同 case，
> 均 judge step subprocess exit 141/SIGPIPE、stderr 空）；本地同 HEAD 串行全过。
> 本报告＝①本地同口径复现 ②CI 日志比对 ③141 根因定位 ④最小修复 ⑤验证。

## 0. 结论（TL;DR）

两轮 CI 红的根因＝**测试 gh shim 的 check-runs 分支不读 stdin 就退出**：judge
步骤文本经 `echo "$PAYLOAD" | gh api ... --input -`（quality-gate.yml:293-294）
喂 shim stdin，shim（tests/test_quality_gate_contract.py:435-438）先 printf
应答再 exit 0，不排干管道——`set -euo pipefail` 下写端子进程若未抢在 shim
退出前完成写入即收 SIGPIPE（管道态退出码 141），整个 judge 步死红。CI 高负载
（`-n 4` xdist＋self-hosted runner 同机并发腿）放大调度间隙 → 两轮踩中两个
不同 case；本地串行 / 轻负载从不复现。**修复＝shim check-runs 分支应答前
`cat >/dev/null` 排干 stdin（+1 行，tests/test_quality_gate_contract.py:440），
零断言语义/零 workflow/零判官脚本变更。**

诊断中另发现并修复**独立的并发缺陷 2**（非 141 面，本地 `-n 4` 活体）：
judge 步把供给判官写死在全局路径 `/tmp/quality_gate_judge_main.py`
（quality-gate.yml:160、:172 步骤文本锚），重放测试并发跑时一个 worker 的
`cp` 截断写与另一 worker 的 `python3` 读竞争＝判官文件半写 SyntaxError →
无 `QG_RESULT` 行 → `missing_qg_result_line` FAILURE 兜底 → 步 exit 1
（stderr 空，与 CI 形态相似但退出码/日志内容不同）。修复＝重放 bash 步全程
持文件锁串行化（tests/test_quality_gate_contract.py:41、:44-53、:494）。

## 1. CI 失败样本（两轮日志比对）

| 轮次 | run / job | 失败 case | 失败点 | stdout 终帧 |
|---|---|---|---|---|
| 1（ruff 修复前重推轮） | 44982635135 / 137086440836（Schema & Migration 腿） | `test_wr_leg_replay_supplies_lane_and_judges_lane_peer` | :491（本修复前行号）`assert proc.returncode == 0` | `{"id": 999}`（shim 应答体）——后续 `Created quality-gate ...` echo 缺席 |
| 2（ruff 修复重推轮） | 44985945433 / 137096575154（test-groups 腿） | `test_wr_push_context_replay_stays_full_no_supply` | :542 `assert 141 == 0` | 同上终帧形态 |

共同形态（两轮逐字节同构）：

- `CompletedProcess(args=['bash', '-c', <judge 步全文>], returncode=141, stderr='')`
- stdout 末尾停在 shim check-runs 应答 `{"id": 999}`——`set -e` 框架下管道
  141 即终止，`Created quality-gate (${CONCLUSION}, ...)`（quality-gate.yml:295）
  未达。
- 失败 case 都是 **wr 腿重放**（`TestWrLegLaneSupply` 三个 bash 重放用例中
  仅 wr 腿走到步骤文本的 `echo | gh api POST` 承载面；PR 腿原生出口跳过该段）。

## 2. 本地同口径复现（穷尽尝试结论：141 不可复现）

口径逐项对齐 CI：

| 尝试 | 命令 | 结果 |
|---|---|---|
| 单文件 -n 4 | `.venv-step3/bin/python -m pytest tests/test_quality_gate_contract.py -m schema -n 4 --no-cov` | 40 passed |
| 全选 -n 4（CI 同面） | `.venv-step3/bin/python -m pytest -m schema -n 4 --no-cov -q` | 1285 passed, 3 skipped（首轮 37.9s） |
| 全选 -n 4 ×6 循环 | 同上 | 6/6 全绿（28-31s/轮） |
| 重放七用例串行 ×6 | `pytest "tests/...::TestWrLegLaneSupply" -q --no-cov` | 7 passed ×6 |

**141 本地穷尽不可复现**（7 轮 CI 同口径全绿）——符合 flake 判据（rare-event
调度竞争）；但 §3 的机制 harness 在同机以确定性时延复现了同管道形态 141
（199/200 次），根因不是猜的。

**CI/本地环境差异清单**（141 CI-only 的解释）：

1. CI＝Linux pve self-hosted runner，同机并行多腿（test-groups/security/
   integration/e2e 四段顺序跑＋同 run 其余 job），负载高、调度间隙大；
   本机 8C/16G 空闲跑 4 worker，负载低。
2. CI `pytest -n 4` worker 是**进程**级并行且与同 run 其他 job 竞 CPU——
   `echo`（写端子进程 fork+exec）与 shim `printf; exit 0` 的执行顺序在
   慢调度下更易出现「shim 先退、写端后写」。
3. 本地 xdist worker 复用同文件重放用例时序快（2-3s 完成全部重放），
   竞争窗极窄。

## 3. 141 根因定位（file:line 级）

### 3.1 嫌疑面排除

- **command substitution 管道写端**（quality-gate.yml:220
  `JUDGE_OUT=$(python3 "$JUDGE_PY" ... 2>&1)`）：命令替换管读的是 python
  进程自身 stdout，python 正常退出，无写端先死面；且两轮 stdout 在 shim
  应答之后才断——判官早已完整跑完（`Created` 前一帧在，`QG_RESULT` 解析在
  github-output 中正常）。
- **gh shim cat/contents 面**：wr 腿 `cp` 供给（quality-gate.yml:172）不经
  管道；PR 腿 contents 拉取失败会走 fail-closed exit 1 非 141。
- **判官 probe_lane_verdict 子进程链**（scripts/quality_gate_judge.py:377-403
  `subprocess.run(..., capture_output=True)`）：无 shell 管道、固定 argv、
  timeout 包裹——SIGPIPE 无来源面；且 `test_wr_push_context...`（上游 push
  语境）判官根本不跑 lane probe。

### 3.2 坐实：shim check-runs 分支 × 步骤 POST 管道

写入侧（workflow 步骤文本，`set -euo pipefail` 帧）：

```
.github/workflows/quality-gate.yml:293-294
  echo "$PAYLOAD" | gh api --method POST \
    "repos/${REPOSITORY}/check-runs" --input -
```

读取侧（测试 gh shim，wr 腿重放注入 PATH 的替身）：

```
tests/test_quality_gate_contract.py:435-438（修复前）
  *\"check-runs\"*)\n
    printf "%s\n" "$*" >> ".../check-runs-post.log"\n
    printf '{"id": 999}\n'\n
    exit 0 ;;\n
```

机理：`--input -` 语义＝真 gh 读 stdin 取请求体。shim 不读 stdin、写完应答
即 exit 0 → 读端关闭。`echo "$PAYLOAD"` 由 bash fork 出的**写端子进程**承担，
与 shim 进程并发调度：若 shim 先于写端 write() 退出，写端 write 到已关闭的
读端 → 内核递 SIGPIPE（默认处置终止）→ 管道终态 `$?` = 128+13 = **141** →
`set -euo pipefail` 判步失败 → `subprocess.run` 收 returncode=141 → 断言红。
写端子进程的 stderr 不回流 shim/判官（步骤 stderr 为空活体一致）。

确定性机制 harness（/var/tmp/sigpipe-harness/run.sh，同字节形态
`echo | gh_nodrain --input -` ×200 次，写端延迟 200ms）：

```
shim=gh_nodrain iters=200 exit141=199 exit0=1   # 不排干（＝CI flake 形态）
shim=gh_drain  iters=200 exit141=0  exit0=200   # +cat >/dev/null（＝修复形态）
```

### 3.3 修复（最小，测试侧 SIGPIPE 鲁棒性）

`tests/test_quality_gate_contract.py:436-441`：shim check-runs 分支在应答前
`cat >/dev/null` 排干 stdin——对齐真 gh 消费面（读尽请求体才应答），写端
永不遇已关闭读端。**零断言语义变化、零 workflow 文本、零判官脚本变更**；
shim 其余分支（contents/pr view）本就读尽 stdin 或无 stdin 喂入面，不动。

## 4. 独立缺陷 2：供给判官全局路径并发半写（本地 -n 4 活体，非 141 面）

修复 SIGPIPE 后本地 `-n 4`（单文件）出现 **1 failed, 6 passed**（修复前同
口径 6/6 复现，stash 对照实证非本次改动引入）——第二形态：

```
File "/tmp/quality_gate_judge_main.py", line 186
    latest[name] = {
                   ^
SyntaxError: '{' was never closed
```

根因：judge 步 `JUDGE_PY="/tmp/quality_gate_judge_main.py"`（步骤文本锚，
quality-gate.yml:160/:172）是**全局共享路径**；`TestWrLegLaneSupply` 三个
重放用例跨 xdist worker 并发执行时，worker A 的 `cp`（O_TRUNC 写）与
worker B 的 `python3 "$JUDGE_PY"` 读竞争 → 判官文件半写 → SyntaxError →
无 `QG_RESULT` 行 → `missing_qg_result_line` FAILURE 兜底（步骤 :222-225）
→ exit 1。隔离进程 harness（12 并发重放）复现 1/12。

修复：`_judge_supply_exclusive()` 文件锁
（tests/test_quality_gate_contract.py:41、:44-53，锁文件
`/tmp/quality_gate_judge_main.py.replay-lock`）包裹重放 bash 步全程
（:494）——跨 worker/进程串行化，语义零变化（每用例独立 tmp 沙盒，锁只
消除共享 /tmp 路径写读交错）。

## 5. 验证（修复后，全绿）

| 验证 | 结果 |
|---|---|
| 重放七用例 -n 4 ×5 循环（修复前 6/6 红缺陷2 面） | 7 passed ×5 |
| 全选 `-m schema -n 4`（CI 同面）×3 | 1285 passed, 3 skipped ×3 |
| 串行重放七用例 | 7 passed |
| 隔离进程 harness 12 并发重放 | 12/12 ok（修复前 1/12） |
| `ruff check .`（CI 同口径） | All checks passed! |
| `ruff format --check .`（CI 同口径） | 326 files already formatted |
| 批2 里程碑门 14 件契约测试 | 860 passed, 1 skipped（darwin 条件跳，同 04 基线） |
| `check_module_wall.py --full-repo` | files=903 unresolved=0 violations=0 clean |

## 6. 为何 CI-only（141）／处置说明

- **141**＝写端子进程与 shim 的调度竞争：CI 高负载放大间隙（同机多 job
  竞 CPU），本地低负载竞争窗从不开启；机制层面非 CI 特有（harness 证明
  199/200），只是本地复现概率趋零。修复消除竞争本体（读端永不提前关闭），
  两环境同语义。
- **缺陷2**＝xdist 多 worker 并发跑同一重放类的固有竞争，本地 `-n 4`
  即活体（6/6），非 CI-only；CI 两轮恰未踩中（SIGPIPE 先死）。
- 修复面全部在测试侧替身/同步原语，生产面（workflow 步骤文本、判官脚本、
  断言语义）零触碰——生产 `gh` 真 CLI 读 stdin，本就不受此 shim 缺陷影响。

## 7. 触碰面清单（diff 自查）

`tests/test_quality_gate_contract.py` 单文件 37+/8−：

1. imports：contextlib/fcntl/tempfile/Iterator（锁原语面）
2. `_REPLAY_LOCK_DIR`＋`_judge_supply_exclusive()`（:40-53）
3. shim check-runs 分支 `cat >/dev/null`（:436-441）
4. 重放 subprocess.run 持锁包裹（:489-501）

零 workflow、零判官/check_doc_lane 脚本、零断言、零登记面。
