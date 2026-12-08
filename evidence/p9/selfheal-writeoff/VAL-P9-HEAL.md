# VAL-P9-HEAL · 久不合自愈链实装（首跑检测实证）

**断言**（validation-contract.md P9 面一）：系统自动检测「绿 PR 久不合」（三要素=全 checks 绿+mergeStateStatus CLEAN+滞留时距，阈值在案）；命中→自动立单（PR 号/绿龄/直合腿 run 日志与 403 原文）→自动根因定位（补权规格四件）→呈大哥一键批准（不代批、不让大哥自己查）。全程零人工修障。链路形态+首跑检测实证入 VAL。

**施工 PR**：#581（`task/p9-selfheal-chain`，commit dea44b2，2026-11-08T06:14Z 开，20/20 checks 全绿，mss=CLEAN——队列第 7 位等自愈链按序合并）。

## 1. 链路形态（四段）

| 段 | 落点 | 说明 |
|---|---|---|
| ①检测器 | `scripts/board_sync_parse.py::detect_stale_green_prs` | 三要素=直合候选∧双门全绿∧CLEAN；绿龄证据面 `green_age_seconds`；阈值 `SELFHEAL_STALE_THRESHOLD_SECONDS=3600`（env `SELFHEAL_STALE_SECONDS` 可覆盖） |
| ②风暴聚合 | `dedupe_stale_pr_signals` | 同 PR 反复 403 红 run → 单信号；bloom 语义（裸命中进信号不计红轮）；绿龄取样本最大 |
| ③自动立单 | `build_selfheal_issue_body/title` + tick 腿立单面 | 403 原文逐字+逐 PR run 引用+补权规格四件+活体保全条款；幂等=哨兵标签 `self-heal`+body 标记集比对 |
| ④形态 | `.github/workflows/board-sync.yml` tick 扩展腿 `P9 self-heal — stale-green detection & 403 blocker ticket` | 照 P8-M7 tick 形态（schedule */30+workflow_dispatch 兜底）；`issues: write` 立单；**零合并零 PR 状态变更** |

## 2. 三要素契约（tests/test_p9_selfheal_chain.py，35 锚）

- `TestDetectStaleGreenPrs`（8 锚）：三要素齐命中／body 判否时 `task/` 分支 fallback 命中（活体 #578/#579 body 缺 `task_id=` 键而分支在直合队列——误排除即漏报）／非 task 分支不命中／门红不命中／非 CLEAN 不命中／缺门不命中／非 CLEAN（DIRTY）兜底／垃圾帧跳过／绿龄计算。
- `TestStormAggregation`（6 锚）：同 PR 12 红归并单信号（runs 全量留证）／跨 PR 不归并／last_run_id 取最新／绿龄取最大不重置／零红零信号／run_count=红轮次（bloom 不虚计）。
- `TestSelfhealIssueBody`（8 锚）：403 原文逐字／逐 PR run 引用／合并端点+BOARD_TOKEN 锚／补权规格四件（哪把 token/缺哪项/补在哪/呈批准）／活体保全条款／单信号全件／标题点名 PR／多信号归并单张。
- `TestSelfhealIdempotencyMarker`（3 锚）：标记 roundtrip／缺标记→[]／垃圾→[]。
- `TestSelfhealIssueConfig`（2 锚）：哨兵标签=`self-heal`／阈值>0 在案。
- `TestSelfhealTickLegWiring`（7 锚）：自愈腿在 tick job（schedule+dispatch 兜底触发面）／排在 P7-M7 tick 步后／**零合并动作**（步内无 `gh pr merge`——活体保全红线代码化）／脚本含「保持 OPEN」保全声明／R2② 直合腿本体不动（合并唯一入口）／阈值 env 注入／BOARD_TOKEN 身份面。

## 3. 首跑检测实证（live 重放，2026-11-08 05:40-05:57Z）

**方法**（行为级——防 M15 假绿教训）：从 board-sync.yml 提取自愈腿 heredoc 程序**原样执行**，输入=live 取数面（`gh pr list` 六 PR 全量帧 + `gh api actions/runs?status=failure` 分事件面 30+2 红样本），决策脚本=分支工作树同文（md5 双核对）。

**结果**（/tmp/p9-replay-out.json，exit=0）：

```
hits:   [#574 green_age≈8.6h] [#575 ≈4.0h] [#577 ≈3.9h] [#578 ≈5.4h] [#579 ≈4.1h] [#580 ≈1.7h]
signals: 574(runs=0 出窗) 575(runs=4, last=42436986953) 577(runs=4, last=42437476337)
         578(runs=4, last=42430596497) 579(runs=4, last=42436706924) 580(runs=4, last=42446536349)
marker:  <!-- selfheal-prs:574,575,577,578,579,580 -->
title:  [自愈链] board-sync 直合 403：绿 PR 久不合 ×6（……——补权规格呈大哥一键批准）
```

- **五 PR（#574-#579 首班活体）全命中**三要素 + 现任队首 #580 一并命中（超集=链路对后续卡点同样生效）。
- **风暴实证输入**：2026-11-08 03:47-04:22Z 十二连红（run 42444184433→42446536349）——全数 `R2 · auto-merge enqueue (three gates green)` 步红或其下游 rerun 噪声红；检测器把它聚合为单信号族（单张立单）。

## 4. 红样本归因（零日志解析，三路；live 实证）

| 路 | 判据 | live 验证 |
|---|---|---|
| ① PR 腿 | run.pull_requests[] 结构化关联 | GitHub 原生面（实证 #580 PR 腿红关联 [580]） |
| ② wr 腿 SHA | run.head_sha ∈ 命中 PR 头 SHA 集 | 本窗 0 条（wr 触发挂 main tip） |
| ③ wr 腿时窗 | 命中 PR 头 check 完成/启动后 0..6.5min 内的 main-tip 红 run | **16/30 归属成功**；首班活体直合尝试滞后中位数 6s（42446117525 完成 04:21:33→红 42446536349 04:22:11）/最大 402s/护栏 90s 内 11/12 |

窗宽 6.5min 的取法：直合尝试紧随完成 event（亚分钟为主），窗只用来降噪限漂移；未归属红样本不进单（证据引用面零不确定写入）。#574（昨日首红）出本窗如实计 runs=0（bloom 语义——命中即立单，不虚标红轮次）。

## 5. 立单面三态重放（stub gh+真 jq；/tmp/p9-filing-section.sh）

| 态 | 输入 | 结果 |
|---|---|---|
| create | self-heal 标签零开单 | `gh label create`（幂等容忍）→`gh issue create --label "self-heal,needs-human"` →「✓ 自愈链立单」 |
| skip（幂等） | 开单标记集=574,575,577,578,579,580（=现信号） | 「✓ 自愈链单已在场且信号集一致——幂等零动作」（零 edit 零 create） |
| edit（防风暴） | 开单标记集=574（⊂现信号） | `gh issue edit <n>` 原单刷新 →「✓ 单已刷新（574 → 574,575,577,578,579,580）——零新建」 |

重放过程抓出的真 bug（TDD 行为级价值实证）：`capture()` 嵌套投影再取键在 jq 1.7.1-apple/1.8.1 **直取 `.marker_ids.ids` 返回 null**（仅中间对象形态可见）——改单 pass 形态 `{number, body} | .ids = ((.body | capture(...) // {}).ids // "")` 后两版 jq 双验证通过。

## 6. 根因定位产出（补权规格，已固化在立单体）

| 件 | 内容 |
|---|---|
| 哪把 token | `secrets.BOARD_TOKEN`（细粒度 PAT；P7-L4 单名，MERGE_TOKEN 别名已退场） |
| 缺哪项权限 | Repository permissions **Contents: Read and write**（现授权覆盖 issues/project/PR 元数据读写，缺 Contents write → 403） |
| 端点对照 | `POST /repos/{owner}/{repo}/pulls/<n>/merge`（`gh pr merge` 实际调用）按 fine-grained token 权限表要求 Contents write；403 原文=`Resource not accessible by integration`（integration 授权不足语义，非 runner 出口——P7-H4 归因更正口径） |
| 补在哪 | GitHub 用户 Settings → Developer settings → PAT (fine-grained) → 该 token 编辑页勾选保存（原地生效，零换值零改 workflow） |
| 批准动作 | **呈大哥一键批准**；批准后只动 token 权限面，零人工 squash/merge/PR 状态变更；补权后下一轮 QG/wr 事件自动触发直合腿重试 |
| 销账判据 | 补权后直合腿一次 live 合并成功（run 日志 `✓ squash 合并 PR #<n>` + `state=MERGED` + mergeCommit 落章）→ tick 检出信号消失自动注记销账并关单 |

**凭证面佐证**（判定凭证无罪）：`gh api -i repos/.../pulls/574/merge`（GET 探针）回读 `X-Oauth-Scopes: repo`（keyring PAT 全量）——本机同域 token 合并可用（#566 先例）；缺陷只在 BOARD_TOKEN 的细粒度授权位。1Password 侧取值通道本轮金库锁定（无人值守 worker authorization 面）未取 BOARD_TOKEN 原文逐位核对——呈裁规格已含精确补权位，不影响一键批准。

## 7. 直合失败冷却窗·评估结论（裁定「可评估」项，入 VAL）

**评估=不实施（降频不加链）**，依据三则：

1. **重试即销账通道**：直合尝试由 QG/CI 完成 event 驱动——补权批准后，**下一次完成 event 立即产生成功直合**（销账判据的 live 实证面）。冷却窗会推迟销账实证，与「刀2 开并行前置关口」的解锁诉求相逆。
2. **风暴的代价面已被聚合吸收**：风暴的真实成本=单据风暴（已由幂等立单根除——每 tick 至多一张单+哨兵标签+标记集比对）与 run 噪音（wr 腿 rerun Extra data 红已由 #578 取数守卫修复；403 红本身是补权前的**忠实故障现场**，属活体证据面而非需消音的噪音）。
3. **冷却实现成本不对称**：冷却需持久化状态（vars/工件面）跨 run 记「上次 403 时刻」，而 board-sync 零 checkout 形态无持久面；为降噪引入新状态面违背最小链路原则。

残余权衡：补权前每事件一轮 403 红 run 持续存在（频度=QG/CI 完成频度）。若大哥裁定需降噪，**补权批准本身即根治**（无 403 则无红 run）；无需冷却窗。

## 8. 首跑落点（合并后自动发生，无需人工造流）

PR #581 合并进 main 后：下一轮 tick（schedule */30 兜底）自愈腿自动检出 #574-#581 队列 → 开出 `self-heal` 403 卡点单（呈裁面齐备）→ 大哥一键批准补权 → 直合腿自然重试逐张合并 → live 销账实证。

## 9. 验证命令快查

```bash
python3 -m pytest tests/test_board_sync_workflow.py tests/test_frontdoor_parse.py tests/test_p9_selfheal_chain.py -q --no-cov   # 209 passed
actionlint .github/workflows/board-sync.yml   # clean
python3 -m ruff check scripts/board_sync_parse.py tests/test_p9_selfheal_chain.py && python3 -m ruff format --check scripts/board_sync_parse.py tests/test_p9_selfheal_chain.py
python3 -m mypy --strict scripts/board_sync_parse.py   # Success
python3 scripts/check_boundary.py   # clean (0 findings)
```
