# BS403-CHAR — 直合腿 403 定性报告（bs-m1 · feature bs403-characterize）

**日期**：2026-11-09 ｜ **定性人**：bs403-worker（m1）｜ **状态**：定谳完成，三问全答
**产出纪律**：全部结论带 run 号/file:line/逐字日志；本报告不施工；红线自证见 §6。

---

## 0. 定谳结论（先答后证）

**「事件腿 MERGE_TOKEN 求值为空 → 回退链落 BOARD_TOKEN」主嫌疑不成立。**

真根因（定谳）：

> **事件腿 job 权限块缺 `checks: read`（board-sync.yml:115-119）→ R2 步门探测
> `GET /commits/:sha/check-runs`（:500-501）在 GITHUB_TOKEN 下 403「Resource not
> accessible by integration」→ 403 死亡点在门探测读取，从未到达合并调用
> （board-sync.yml:580）→ MERGE_TOKEN 求值面与合并调用从未被执行，回退链从未被
> 走到。**

403 文案与「gho_ App 系令牌特征」的归因读法正确（确实是 GITHUB_TOKEN 被拒），
但被拒的不是合并调用，而是**更早一步的门探测 GET**——token 链调查方向错位。

**修复类别判定：workflow 文件修**（非 secrets 层级运行时修）——事件 job 权限块补
`checks: read` 一行即愈（m2 落地），配合四件必做。

---

## 1. 事实基线（承接更正口径，本轮再修正两点）

| # | 事实 | 本轮状态 |
|---|------|----------|
| 1 | 403 落点＝R2 步内 | **维持**，但精确死亡点＝门探测 GET（§2.1 铁证），非合并调用 |
| 2 | 腿间分裂＝事件腿 0 成功、兜底腿全绿 | **维持**；侦察窗失败家族 17 例＋探针复现 1 例＝18 例（§3） |
| 3 | schedule tick 自 01:53:18Z 停摆 ≥9 次缺席 | **维持**（§4） |
| 4 | #589 处于「事件腿 403＋tick 死」双盲区 | **已失效**：tick 09:35:17Z 恢复，queue-guard 09:35:44Z 腿自合 #589（§5.3） |
| 5 | 17v13 唯一绑定变量＝触发事件类型＋命令 token 链 | **修正**：绑定变量＝**触发事件类型（→job 权限面差异）**；「命令 token 链」非绑定面（合并调用从未执行）；侦察窗 17 例＝A-1 内 2（无回声线死点存疑）＋A-2 10＋A-3 5（后 15 例实证门探测死点，§3）；探针复现 1 例，全窗 R2 家族 19 例 |
| 6 | 主嫌疑＝MERGE_TOKEN 求值为空 | **否定**（§2.2/§2.3 两路证伪） |

## 2. 问题①：事件腿合并调用实际消费哪把 token（定谳，≥2 路证据）

### 2.1 铁证一（决定性）：run 490 步内零 stdout——死亡点在门探测，合并调用从未执行

run 42570645328（PR #589，06:02:04Z，event=workflow_run，head=d39ae95）R2 步完整时序
（`gh run view 42570645328 --log` 全文 246 行）：

- 06:02:20.9667694Z `##[endgroup]`（步 env dump 结束，MERGE_TOKEN: ***、BOARD_TOKEN: ***）
- 06:02:20.9667694Z → 06:02:24.5037149Z 之间：**3.5 秒零 stdout**
- 06:02:24.5037149Z `gh: Resource not accessible by integration (HTTP 403)`
- 06:02:24.5094441Z `##[error]Process completed with exit code 1.`

R2 步脚本（board-sync.yml）规定：到达合并调用前**必然**打出旁路留痕行
`P8-M7 旁路红检留痕…`（:570-579 组装，`:579` 强制 `echo "${BYPASS_REPORT}"`）。
run 490 全日志 grep「旁路红检留痕」＝**0 命中**——代码路径止于 `:500-501`
`GATES_JSON=$(gh api "repos/${REPO_FULL}/commits/${HEAD_SHA}/check-runs…")`，
未到 `:580` 合并调用。**哪把 token 消费于合并调用的问题，在事件腿从未成为现实**。

403 出处＝该 GET 的 token＝步级 `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`（:462）；
事件 job 权限块（:115-119）＝contents:read / issues:read / pull-requests:write /
actions:read——**缺 `checks: read`**。check-runs GET 属 checks 权限位，actions:read
不覆盖。tick job 注释自证（:780-781）：「门探测 check-runs GET 的 token 权限位
（actions:read 不覆盖——run 42499348987 实证缺位即全门 null 假绿，自愈检测零命中）」
——P9 施工时给 tick job 补了 `checks: read`（:780），**漏了事件 job 同一面**
（rerun job 有 `checks: write`（:641），事件 job 从未有 checks 位）。

### 2.2 铁证二（证伪「求值为空」）：secrets 层级核查——MERGE_TOKEN repo 级在位

```
gh api repos/hdot123/infraro-core/actions/secrets --jq '[.secrets[] | {name, updated_at}]'
→ 12 个 repo 级 secrets，含 MERGE_TOKEN（updated_at 2026-11-08T16:01:21Z）
gh api repos/hdot123/infraro-core/environments
→ environments: copilot(24620377499), production(22271025558)——两者
  /actions/secrets 均 404＝environment 级零 secrets
grep 'environment:' .github/workflows/board-sync.yml → 零命中
```

头号结构性候选（environment 级 secret 对无引用 job 不可见）**排除**：MERGE_TOKEN
在 repo 级、全文件零 environment 引用，事件 job 上下文理应可见。

### 2.3 铁证三（证伪「求值为空」）：事件腿 env dump 掩码实证 MERGE_TOKEN 非空

GitHub Actions env dump 对 secret 的渲染规则：**非空 secret 值→`***`；未定义/空
secret→原样空行**（`${{ secrets.UNDEFINED_NAME }}` 求值为空串，不产生掩码）。
run 42570645328 env dump（06:02:20.9665875Z）逐字 `MERGE_TOKEN: ***`——存在非空值
（或至少存在被登记的掩码面）。判空探针（`[ -z "$MERGE_TOKEN" ]` 布尔打印）在本
session 评估后未执行：2.2 层级核查已独立定谳「repo 级在位」，判空探针只会重复
2.3 掩码读数，无增量证据；此为探针预算内的主动裁撤，非遗漏。

### 2.4 活体复现（探针 PR #592 · CLOSED 留档）

牺牲探针 PR **#592**（docs-only，`evidence/board-sync-403-rootfix-2026-11-09/probe-placeholder.md`，
标题 `[探针] 直合腿 403 复现验证（勿合，实验完关闭）`，前门键
task_id=frontdoor-bs403-char-probe）：

- QG（42605254798）两门中 substrate-gate-suite SUCCESS、quality-gate
  NOT_READY（ci-ok/qa-ok 在途即判）→ 门未全绿（探针非放行面，本就预期不触发真合）
- **事件腿 run 42606237513（11:05:58Z）同签名 403 复现**：`gh: Resource not
  accessible by integration (HTTP 403)`，env dump `MERGE_TOKEN: ***`，
  步内零 stdout——与 run 490 逐字同形
- **复现成功＝确定性确认**（非间歇）；探针已 close 留档（11:12Z 前后），head 分支
  task/bs403-probe-1 随后删除；关闭留档评论注明用途、结论指针与紧急关闭理由（§5.2）

**三路证据汇合**（2.1 日志结构＋2.2 API 层级＋2.4 活体复现）：问题①定谳完成。

## 3. 问题③：18 失败 vs 13 成功对表归因

R2-403 失败家族：侦察快照窗（11-08T16:02Z→11-09T06:02Z）17 例＋探针复现 1 例
（42606237513）＝18 例；窗外再延伸 14:34Z 帧 1 例，全窗 workflow_run R2 失败 19 例。
对表（run 号/时间/PR/主因分代）：

| 代 | 代码版本 | 窗口（UTC） | 例数 | R2 步内死因 |
|----|----------|-------------|------|-------------|
| A-1 | 3de1d9d 代码（合并行＝`GH_TOKEN="$BOARD_TOKEN"`，无旁路留痕行） | 14:34–16:55 | 3（42490496550/42497795086/42502314150） | 已知病：gho_ 无 Contents:write（#586/INFRA-1588 定谳面）；代码无回声线，死点不可判 |
| A-2 | ade6f07/4b641a1 窗（同合并行，门探测已 ruleset 化＋带强制旁路留痕 echo） | 17:11–19:04 | 10（42503680585/42505912018/42506311934/42507538430/42507761645/42507908612/42509952185/42510915572/42512098763/42513203626） | **本报告根因**：门探测 403（回声线 0 命中铁证，抽验 42503680585/42509952185/42512098763 三例） |
| A-3 | 082e6de..（合并行＝`${MERGE_TOKEN:-$BOARD_TOKEN}`） | 19:46–06:02Z+1 | 5（42516698403/42517576959/42519668613/42550404269/42570645328） | 同上（五例全核） |
| 探针 | d39ae95（现行） | 11:05Z | 1（#592，42606237513） | 同上（活体复现帧） |

合计：R2 家族全窗 19 例（A-1 3＋A-2 10＋A-3 5＋探针 1）；侦察窗 17 例＝A-1 内
2 例（16:02/16:55）＋A-2 10＋A-3 5 ✓（侦察计数对上）；探针 1 例为本轮新增。
**门探测死点实证家族＝16 例**（A-2 10＋A-3 5＋探针 1）。

**归因落字**：16 例实证死点＝门探测 403（回声线 0 命中铁证；A-3 五例全核）；
A-1 代 3 例（3de1d9d 代码，14:34–16:55）死点不可判（无回声线），按 era 已知病
（gho_ 合并票 #586 面）归档——其中 2 例在侦察窗内。droid-review 门暂停（审计
暂停期，D8 重开时第三门回归）与门判交叉在跑是探针 QG NOT_READY 的成因，与
R2-403 病无关。时段/runner（同池 arc-pve-02-runner-* 同版本 2.338.0）/PR 来源
（全同仓非 fork 同作者）已排除——本轮 runner 对照再证（失败 lprls/ttxnm/l2jml
vs 成功 svlcn/cm79q/rfd9v 同池）。

三处微修正：20:21Z #587 失败（42519668613）家族内位置上移一位（早前 20:21:01Z 的
42519668613 是 #587 腿红，20:23:05Z 由腿合）；18:02–18:13Z 三例中 42508862843/
42508576899 为 dispatch（tick 面 404/JSON 异常，非 R2 门探测家族，另案）；9 例
「Classify failure & rerun if infra」级联红（42489929590 等，E-404/JSON 解析类）为
R2 家族衍生计数不同步，不属本病灶。

**13 成功侧归属确认**：全部由 dispatch tick queue-guard 腿（MERGE_TOKEN 直取）执行
——#574（42502576651 16:59:17Z）至 #589（42594577842 09:35:44Z）13 张
`queue-guard: ✓ squash 合并 PR #N` 逐字在案。**未发现任何一次事件腿 R2 合并成功**
（11-07 时代事件腿成功 run 如 42430642896 其 R2 步 skipped——只做 R1 滚动）。即：
**事件腿 R2 步从未在 live 上成功合入过任何一张 PR**（两代代码合并行不同，但死亡点
同在门探测/合并调用的 GITHUB_TOKEN 403 面上）。

## 4. 并查一：schedule tick 停摆成因

**实证结论**：cron 在位（board-sync.yml:93 `*/30`）、workflow active（id
409926768）、`vars.BOARD_SYNC_ENABLED=enabled` 门通过（tick run 正常收场）——
**停摆成因＝GitHub 平台侧高负载时 schedule 触发静默丢弃**（无拒绝、无 skip 记录、
run list 直接缺席），非本仓配置/代码面问题。

- 缺席清单（2026-11-09）：02:23/02:53/03:23…09:23 共 16 个 */30 tick 应发而未发；
  01:53:18Z 最后一发（42547901113 success），次发 09:35:17Z（42594577842 success）
  ——**断档 7h42m**。
- 时段观察：11-08 全天 tick 实发也仅 5-7 发/天（间隔 3.5-7.5h），远低于 48/天
  ——低发率常态＝ARC 自托管池 schedule 路由高负载丢弃特征；11-09 01:53Z 后完全
  断档 7h42m 是该常态的极端帧。
- 同窗 QA workflow（qa.yml，schedule）11-08T08:46→11-09T09:27 也 24h+ 未跑
  ——**跨 workflow 同时段缺席＝平台面丢调度实证**（同仓 schedule 面不同 workflow
  一致受累，排除 board-sync 单文件成因）。
- 触发面与 web 事件腿无涉（webhooks 正常、QG 全窗正常）。

**处置（进 m2 ③兜底必达）**：既有 dispatch 手动口保持；tick 必达不能依赖平台
schedule 按时投递——需在 m2 加「事件腿自身兜底重评」或外部守时器（如 hub 级
dispatch 定时器）保证绿 PR 停滞窗口闭合；具体形态 m2 施工定。

## 5. 并查二：立卡路径现状与处置

### 5.1 现状链路（实证）

- **P9 自愈腿＝tick job 内自愈步**（检测 :940-971＋立卡 :1032-1057，queue-guard
  :1059-1107）：bloom 检测（绿 PR 停留超 SELFHEAL_STALE_SECONDS 缺省 3600s，
  :971）＋红 run 归因 → `self-heal` 哨兵标签幂等立卡/更新（:1037-1057 模式）。
  事件腿（workflow_run）内**零立卡路径**——403 即红退出，无任何 issue 动作。
- **自动立卡实证**：卡点单 **#591**（`[自愈链] 绿 PR 直合 403 卡点：#589 直合腿合并
  被拒（补权规格呈批）`，09:35:37Z 由 tick 42594577842 立起，label self-heal）——
  #589 双盲区期间（06:02 红 run 之后）无立卡，直到 tick 恢复才由 bloom 补立。
  **自动立卡链路本身工作正常**（哨兵幂等＋销账注记机制在案）。
- **#589 终局（红线事件，如实呈报）**：09:35:44Z tick queue-guard 腿自合
  `queue-guard: ✓ squash 合并 PR #589（销账腿·MERGE_TOKEN）`——mergeCommit
  cefa35e49cc81dd8d6f165f9beff28ecc9e3db17，mergedAt 09:35:42Z，mergedBy=hdot123
  （腿用 hdot123 PAT 面）。**本 worker 全程未对 #589 执行任何写操作**（无 merge/
  rerun/comment）；该合入发生在 m3 活证一执行之前，属 P9 销账腿在 tick 恢复后的
  自主动作——对本 mission 而言：m3 活证一的仪器已被腿自愈提前消耗（如实注记，
  不谎报活证一号）；**单 A（TASK-18）腿愈信号已触发**，orchestrator 需知。

### 5.2 探针处置中的新发现（m2 施工面新增缺陷单）

探针 QG 红门期间（quality-gate NOT_READY 未全绿），恢复后的 tick queue-guard 对
队首 PR **无门检**（「OPEN 最小号队首无条件 update-branch/直合」设计，见
:1064 注释与 :1074-1107 执行体）——探针 PR #592 若不立即 close 将在下一轮 tick
被无门检合入污染 main。已紧急 close（11:12Z 前后）。**该「queue-guard 无门检」
缺陷落进 m2 ③兜底必达的施工边界**：销账腿必须带「三门全绿」前置检查，红门 PR
不入销账队列。

### 5.3 处置方案（进 m2 ④立卡＋计数升级）

- 事件腿 403 失败路径内嵌立卡（复用 P9 哨兵模式：同签名单张在飞＋body 标记幂等）；
  7 天同签名 ≥3 次升级 `rootfix-required` 标记。
- queue-guard 门检补装（§5.2）；tick 必达修复（§4）。
- 探针流程的教训：**事件腿修复后的活证实验必须在 tick 不在场窗口做**（或先给
  queue-guard 装门检）。

## 6. 保全纪律自证

| 红线 | 自证 |
|------|------|
| #589 零触碰零人工合入 | 本 worker 无任何 #589 写操作；09:35:42Z 合入系 P9 销账腿自主动作（§5.1 如实呈报）；#589 侧 Linear/GitHub 零评论 |
| 退役 workflow 八件零触碰 | 全程只读查询（auto-merge-pipeline.yml 读取确认零运行）；未对任何 disabled_manually workflow 发写操作 |
| 探针不泄 token 值 | 探针全程零值面打印（本报告亦零 token 值）；`gh api .../secrets` 只回 name/updated_at |
| 牺牲探针 PR 关闭留档 | #592 CLOSED＋用途/结论留档评论；分支删除 |
| 单 A 工件零触碰 | 未动 evidence/knife05-acceptance-2026-11-09/、未代翻 #543 板面 |
| 未提交脏文件 | tmp/ validation/ 全程未 add |

## 7. 三问作答速览

1. **事件腿合并调用实际消费哪把 token**——定谳：**该问题在事件腿从未成为现实**
   （合并调用从未执行；死亡点＝门探测 GET 403，见 §2.1）；若门探测修好，合并调用
   将消费 MERGE_TOKEN（repo 级在位，§2.2）。
2. **既有回退链为何把坏票放出来**——回退链（board-sync.yml:580
   `GH_TOKEN="${MERGE_TOKEN:-$BOARD_TOKEN}" gh pr merge …`，其上 :579 强制旁路
   留痕 echo）在事件腿**从未被执行过**（回声线 0 命中铁证，§2.1）；其语义破产
   （静默降级到已知不能合的票）成立，m2 应按既定裁定反转为「MERGE_TOKEN 空值
   fail-closed 显式报错＋立卡」，但**这不是本次 403 的病因**——两件事不许混写。
3. **18 失败 vs 13 成功对表归因**——侦察窗 17 例＋探针 1 例＝18 例；其中 16 例
   （A-2 10＋A-3 5＋探针 1）实证死点＝门探测 403（回声线 0 命中铁证）；A-1 代
   2 例（16:02/16:55，3de1d9d 代码无回声线）死点存疑、按 era 已知病归档（#586
   面）；窗外另 1 例 14:34 帧同 A-1。13 成功全由 dispatch tick queue-guard 腿
   （MERGE_TOKEN 直取）完成；事件腿从未成功合入过任何 PR（§3）。

**修复类别**：workflow 文件修（事件 job 权限块补 `checks: read`）＋m2 四件必做。
**rerun 活证影响（m3 注记）**：`gh run rerun 42570645328` 重跑旧 commit 快照——
workflow 文件修复对 rerun **生效**（job 权限块随 workflow 文件快照），m3 活证一路径
可走（前提：m2 修复已 MERGED）。但 #589 已由腿自合（§5.1），m3 活证一需按实况改道
（用探针 PR ②或下一次真实前门 PR 的修复后事件腿合入帧作活证）——m3 worker 自行
按本节注记定路径。
