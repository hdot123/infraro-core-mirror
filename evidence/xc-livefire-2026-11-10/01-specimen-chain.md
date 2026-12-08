# 01 · INFRA-1619 标本链四环活体收证（VAL-X-001 主证档）

**链路**：droid-task 退役 kind 拒收红（环1）→ 同 SHA check-run 被 `check_zero_red.sh` 计入零红聚合 → ci-ok 判红（环2）→ QG 传导 FAILURE（环3）→ 承接件立卡（环4）→ 恢复面（环5）。标本 SHA＝c8807bc8b7b8002b1142e5e0858269f8921c6d9c（2026-11-10 main tip 当时，PR #614 merge commit）。归因已由 redfix 账本对象独立复验（create 事件本体＋dispatch/legs=github 标签），本档不重复验尸，只收承接面证据。

## 环1 · 红源（活体，DTE run）

- **Run**: [42833723029](https://github.com/hdot123/infraro-core/actions/runs/42833723029) — Droid Task Executor，conclusion=failure，created 2026-11-10T14:24:15Z，headBranch=main，headSha=c8807bc。
- **失败 job**（`gh run view 42833723029 --json jobs --jq`）：
  ```json
  [{"conclusion":"failure","name":"Execute droid task","steps":["Validate payload"]},
   {"conclusion":"skipped","name":"Inflight slot release","steps":[]}]
  ```
- **失败步**：`Validate payload`（此 run 的 step 字段真实返回——与 UNKNOWN STEP 已知面并存，解析按 job+行内容的设计兼容两种形态）。
- **首行错误**（`--log-failed` 原文）：
  ```
  Execute droid task	Validate payload	2026-11-10T14:25:53.2678383Z ##[error]Invalid kind: linear-gateway (only github-frontdoor is accepted; linear-gateway/error-gateway retired at the knife06 cutover)
  ```
- **Task 上下文**（Validate 步 env 转储裸键族）：TASK_ID=INFRA-1619，KIND=linear-gateway。
- **成因初判**（run 日志直读）：retired kind 拒收——云侧残留发射被执行器第一道闸 fail-closed 拒收（归因证据指针在 redfix 账本，非 M3 账）。

## 环2 · ci-ok 零红旁路判红（活体）

- **CI run**: 42833677816（created 14:23:58Z，同 SHA c8807bc，push 事件）——十 job（pytest/lint-bundle/type-bundle/advisory-bundle/test-groups/guards/integration-tests/e2e-tests/health-check/gate-tests）全 success，**纯传导红**。
- **ci-ok job FAILURE**：check-run job id 129892282699（details_url `…/runs/42833677816/job/129892282699`，completed 14:28:01Z）。
- **判红原文**（`--log-failed`）：
  ```
  bash scripts/check_zero_red.sh "hdot123/infraro-core" "$COMMIT_SHA"
  Catch & ticket workflow failures	completed	success
  Execute droid task	completed	failure
  ❌ RED CHECKS DETECTED (zero-red policy violation):
  Execute droid task	failure
  ##[error]Process completed with exit code 1.
  ```
- 注意 ci-ok 零红聚合**未误计**承接件自身 check（`Catch & ticket workflow failures success` 被正确读为绿）——排除面工作正常，红只来自 DTE 面。
- 同 SHA 全部 check-run 快照：36 面 total，唯二红＝`Execute droid task`（环1）与 `quality-gate`（环3）。

## 环3 · QG 传导 FAILURE（活体）

- **QG run**: 42834369333（created 14:28:06Z，push 面）conclusion=failure，失败 job `quality-gate`。
- **Judge 原文**（`--log-failed`）：
  ```
  QG_RESULT={"outcome":"FAILURE","expected":["ci-ok","substrate-gate-suite"],
   "gates":{"ci-ok":{"status":"completed","conclusion":"failure","id":129892282699},
            "substrate-gate-suite":{"status":"completed","conclusion":"success","id":129890075240}},
   "failed":["ci-ok"],"not_ready":[],"missing":[],"pr_number":"614",
   "head_sha":"c8807bc8b7b8002b1142e5e0858269f8921c6d9c","upstream_event":"push"}
  quality-gate judge: outcome=FAILURE pr=614 sha=c8807bc…
  ```
- 传导成因初判：ci-ok 红（环2）直接进 QG failed 集——`scripts/quality_gate_judge.py` 判定口径未改（零 diff 见 §5）。

## 环4 · 承接件立卡决策（observe 决策活体＋卡体本地复现一致）

### 4a. 事件面（workflow_run）——run 42834042547 @14:26:51Z（红后 2.5 分钟）

```
Collect events … 事件面采集：1 个失败 job 事件（workflow=Droid Task Executor，head=main，conclusion=failure）
Decide & execute … [dry-run] create：gh issue create --repo hdot123/infraro-core
  --title 'droid-task 执行失败: INFRA-1619 (linear-gateway)'
  --body-file /tmp/xc/card-body.md --label automation --label infra-failed
Decide & execute … 收场：live 动作 0 个事件；dry-run 观测 1 个事件（模式=observe）。
```

### 4b. 对账面（schedule 聚合）——run 42935137351 @2026-11-11 00:47 tick（14.5 小时后）

```
对账面采集：5 个事件（红 run 立卡/追帧＋丢弃 run 0＋恢复审计）
[dry-run] create：… --title 'droid-task 执行失败: INFRA-1619 (linear-gateway)' …
```

两代采集面（事件面/对账面）独立决策**同标题同标签**——决策链稳定性活体证据。

### 4c. 卡体本地复现（真实 run 数据喂纯函数，与 observe 打印逐字段一致）

复现脚本：`scripts/local_replay.py`（本目录）。输出（2026-11-11 本地，exit 0）：

```
action: create
title: droid-task 执行失败: INFRA-1619 (linear-gateway)
search_query: "droid-task 执行失败: INFRA-1619 (linear-gateway)" in:title
labels: ['automation', 'infra-failed']
fingerprint: xc|Droid Task Executor|Execute droid task|main|task=INFRA-1619|kind=linear-gateway
```

卡体正文（build_issue_card 全文，含首行错误/成因初判/run 链/指纹标记/1 帧台账）：

```markdown
## 失败现象（统一异常承接件自动立卡）

- **源 workflow**：Droid Task Executor
- **失败 job**：Execute droid task
- **失败步**：（不可信/缺——按 job 名与行内容定位）
- **首行错误**：`Execute droid task	Validate payload	2026-11-10T14:25:53.2678383Z ##[error]Invalid kind: linear-gateway (only github-frontdoor is accepted; linear-gateway/error-gateway retired at the knife06 cutover)`
- **成因初判**：待查（无已知签名命中）

## Run 链

- https://github.com/hdot123/infraro-core/actions/runs/42833723029

## Task 上下文

- **Task ID**: `INFRA-1619`
- **Kind**: linear-gateway
- **Repo**: 
- **Source**: 

## 处置面

- 同源（workflow＋失败 job＋分支上下文＋task）只此一张未消卡：后续失败按
  台账追加计数（signal-set 变化才动，防重放噪音）。
- 源头转绿后承接件自动评论＋关闭本卡；超阈值自动升级 @ 本人。

<!-- xc-fingerprint: xc|Droid Task Executor|Execute droid task|main|task=INFRA-1619|kind=linear-gateway -->
<!-- xc-frames:
{"ts": "2026-11-10T14:24:15Z", "run_id": 42833723029}
-->
```

一致性核：标题/标签/指纹三面与 4a 打印一致；run 链/首行错误与环1 原始日志一致；帧 ts＝run created_at（设计锚）。成因初判字段值为「待查（无已知签名命中）」——`cause_verdict` 的 INFRA_SIGNATURES 未含 knife06 拒收文案，这是模块默认行为（拒收文案为退役令专属非基础设施签名），如实记录不修饰。

### 4d. 真卡落库面（未发生，如实记录）

observe 模式零写 API：`gh issue list --state all --search "INFRA-1619"` = []（2026-11-11 本轮实测）。「无双卡」在当前态恒真，但属**空集真**——真卡唯一性需 live 模式实弹（返回路径见主报告 §5）。

## 环5 · 恢复面（源头绿活体＋恢复判定本地实测）

- **主线绿源**：Quality Gate run [42858660237](https://github.com/hdot123/infraro-core/actions/runs/42858660237) SUCCESS @16:50:27Z；同窗 CI 面 17:27:27Z 起 Board Sync/CI 全绿（`gh run list --branch main` 前列全绿）。红面在 16:50 后无新实例（QG 红清单末位=16:47:17Z）——恢复审计「源头消失/转绿」两路触发条件均满足。
- **恢复判定本地实测**（真实卡态＋真实绿源结论喂纯函数）：

  ```
  recovery action: close
  recovery comment: ✓ 源头已恢复（最新同源结论：success，run 42858660237）——恢复程序达成，承接件自动关闭本卡。
  ```

- 实际关卡动作未发生（无卡可关——observe 未落卡），fail-safe 面：`recovery_decision` 对 `state != open` 返回 None（不重复关）。

## §5 · 判定口径零改动（实测）

```
$ git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py
$ echo $?
0
```
空输出（exit 0）——VAL-M2-006 口径在标本活体复现的当下仍严格成立。

## §6 · 账目隔离（防混账单列）

QG 在 2026-11-10 16:47–16:50 与 2026-11-11 00:12–00:20 的红绿翻转属**合并门 NOT_READY 瞬态**（PR #615/#617 的 judge 原文 `outcome=NOT_READY … ci-ok missing`，head_sha=9f7d2c6/a5600fc＝PR head 面），与标本链（push 面 c8807bc `outcome=FAILURE`）不同 head 不同成因，后续自愈转绿——不入标本账、不入 M3 立卡账。腾讯源到达（本链红源本体）按裁字③不入 M3 演习账，本档仅作归因引用。
