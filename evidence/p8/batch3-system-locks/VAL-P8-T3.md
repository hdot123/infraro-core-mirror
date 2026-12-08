# VAL-P8-T3 · 切换残余清零（rg 扫 + 顺手修）

**病单**：T3 新老切换残余没清干净（两套放行标准 M7 / do-not-merge 未迁移 H3 / merge-queue 残留 M9）。
**前提确认**：批2 已完成（H3/M9 随 #573 合并 3de1d9d；M7 裁定落地随 #574）——本批在其上清零复扫。

## 一、三向 rg 扫描结果（2026-11-08，本仓工作树，`.worktrees` 排除）

### 1. merge-queue 标签：活跃面零消费零播种 ✅

活跃消费面 rg 扫描（`.github/workflows/` + `scripts/` + `src/` + `actions/`）命中分类：

| 文件 | 性质 | 判定 |
|---|---|---|
| setup-labels.yml:64 | 注释（P8-M9 退役说明） | ✅ 注释非播种（defaultLabels 零播种，M9 落地） |
| scripts/droid_absence_sentinel.sh:9,29 | 注释（P8-M9 豁免摘除说明） | ✅ 豁免逻辑已摘（M9 落地），字面仅存注释 |
| src/infra_core/shell/auto_merge_triage.sh:45-146,281 | **退役壳内嵌逻辑**（triage 业务体被 auto-merge-pipeline.yml heredoc 逐字节同步引用；整个 auto-merge 老链页停+文件锁（本批 T1 #11/#12 行）停位） | 残余=老管线本体，非活跃消费。归属：M13 退役评估刀位（批4），与 auto-merge-pipeline 同体处置，不在本批刀 |
| scripts/pr_queue_controller.sh（6 处）+ pr-queue-controller.yml | **退役壳**（页停+文件锁停位；queue-tick 门 `(vars.PR_QUEUE_KILL_SWITCH \|\| 'enabled') != 'enabled'` 未设=停） | 同上——本体保留供审查，重启须显式双因子 |
| scripts/merge_board.sh:21,134 | 注释明示「零 merge-queue 系标签读写」 | ✅ 资格面已收敛，字面仅注释 |

**结论**：活跃面（在役 workflow 可达路径）零 merge-queue 标签消费/播种；全部残余命中年于已停老链本体（页面+文件+vars 三重停位），逐项标注如上，批4 KNIFE-QUEUE 承接其退役处置。

### 2. do-not-merge：已迁移新腿 ✅（顺手修后）

- 新腿读取面：board-sync.yml 直合腿（gh pr view labels → parse.has_do_not_merge 一票否决）+ 重跑腿（GraphQL associatedPullRequests 反查 → 刹车 skip）——H3 已落地（#573）。
- setup-labels.yml:63 默认标签描述同步迁移：「auto-merge 跳过」→「board-sync 直合与重跑两腿均跳过」（旧文案指向已停老腿=误导残余；`test_auto_merge_escape_hatch.py` 24 passed 复核含颜色/语义断言）。
- infra-watch.yml 判定 C 谓词持 do-not-merge 排除（ defensive 语义，与老刹车同向，非残余）。
- 老管线（auto-merge.yml/pipeline/triage.sh/pr_queue_controller.sh）内字面=退役壳本体，同 bucket 1 处置。

### 3. 两套放行标准：已裁定收敛 ✅

- M7 裁定（2026-11-07T20:44:20Z · A+留痕）落地：放行标准单源=ruleset，`REQUIRED_GATES` 代码快照退场（rg 零命中，仅 parse 文件头两处「已退场」更正注释）——ruleset 加门零代码跟随，第二套标准不复存在。
- 旁路红=非阻合但直合留痕（direct_merge_bypass_report）——「board-sync 不看旁路红」的结构分歧按裁定收敛为「看而留痕不阻合」。

## 二、批2 移交顺手修：H3 刹车读取面拼接崩溃（#573 落地件）

**实证**：run 42415909198 / 42416103509（board-sync rerun-infra 腿红）——
`BRAKE_LABELS=$(gh api graphql … --jq '…' 2>/dev/null || echo '[]')` 单行形态在 gh 失败时把 **stdout 错误 JSON 与兜底 '[]' 拼接**（命令替换捕获的是 gh 的 stdout——失败路径 stdout 非空时 `||` 不触发），下游 `json.loads` 抛 `Extra data: line 1 column 332` 炸红整腿（2026-11-07T21:27:10Z log 实锚）。刹车面自己把重跑腿打崩=急停按钮卡死点火开关。

**修法**（board-sync.yml Classify 步）：两步「先捕获后兜底」——
```bash
BRAKE_LABELS=""
if ! BRAKE_LABELS=$(gh api graphql … --jq '…' 2>/dev/null); then
  BRAKE_LABELS="[]"
fi
BRAKE_LABELS="${BRAKE_LABELS:-[]}"
```
+ 解析层缺口化：残次载荷（非 JSON）→ 记 `GAP` → `::warning::` 留痕 → 按「无急停」继续原判定（与 parse 单源「形状异常不放大为急停」同口径——缺口显式，不静默不误停）。

**回归测试**：`tests/test_board_sync_workflow.py::TestWiringReplay::test_rerun_leg_replay_brake_fetch_failure_no_crash`（stub-gh 重放 graphql 失败/空载荷帧 → exit 0 + 无 Extra data + 判定收场）；board-sync 全套 123 passed。

## 三、验证记录（2026-11-08 本机）

- rg 三向扫描输出全录（上文表格）；活跃面判定口径=「在役 workflow 触发可达」。
- `pytest tests/test_board_sync_workflow.py tests/test_frontdoor_parse.py -q --no-cov` → **183 passed**
- `pytest tests/test_auto_merge_escape_hatch.py -q --no-cov` → 24 passed
- `pytest tests/test_pr_queue_controller.py tests/test_droid_absence_sentinel.py -q --no-cov` → 12+10 passed（退役壳契约仍锁）
- `actionlint` 全仓 clean

## 四、残余清单（标注归属，不清零不虚结）

| 残余 | 归属 |
|---|---|
| auto-merge 本体四面（yml/pipeline/triage.sh/pr_queue_controller.sh）内 merge-queue/do-not-merge/三门字面 | M13 退役评估（批4 KNIFE-QUEUE）——本体已三重停位（页停+文件锁+翻值），删除与否归刀位裁定 |
| 3 个残名 workflow（check-runner-ip/h0-diag-probe/m6-gate-probe）删除提交不可达 | 批4 未核桶（病单普查在案） |
| release-please 无 kill switch | 批4 刀位（M17 发布面定谳同区） |

## 五、镜像

仓内镜像：`evidence/p8/batch3-system-locks/VAL-P8-T3.md`。
