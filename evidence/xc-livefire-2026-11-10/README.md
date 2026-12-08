# m3 实弹验收（main 点位）—— xc-livefire · 2026-11-10

Feature: `m3-livefire-main`（串行，红窗口互斥）。fulfills: VAL-M3-001/002/003/004/005。

> **⚠️ 2026-11-11 收证轮更新（本档 §0/§1 多处结论已被修正，以新档为准）**：
> 本准备档保留为窗口执行前的历史底稿。**正式收证档＝`LIVEFIRE-REPORT-2026-11-11.md`（主报告）＋01/02/03 三专题档＋04/06 缺陷档＋05 live 轮主档＋07 管线核证＋08 跨区流收口（VAL-X-001/002/003）**。
> 关键修正：①`XC_KILL_SWITCH` 并未缺失（准备档 §1 表「缺失」系变量列表截断假阴性——单变量直读 `enabled`，updated 2026-11-10T12:01:59Z）；②「ARC pod 回收即清零→每次首跑 observe」机理表述被 00:47 tick 证伪（pod 跨天重建后仍 observe，实际呈稳定态，结论不变：live 须显式 `-f dry_run=false`）；③本轮按裁字①未造红、未获窗口授权，四环走 INFRA-1619 活体收证＋本地纯函数复现（断言状态对账见主报告 §0）。

## 0. 本档自洽读法

- §1 承接件就绪态（窗口授权前核证，全部命令+输出在档）
- §2 实弹预演（纯函数面五环，零写 API 预验证决策链）
- §3 窗口操作手册（获授权后逐步执行；每步含判定口径与证据落点）
- §4 干扰面与账目隔离
- §5 契约顺序（升降级语义决定必须先去重+升级、后恢复）

**窗口授权状态：待 orchestrator 确认（用户口头授权）。授权前未在 main 造任何红。**

### 窗口两条件实时核证（2026-11-10T14:40Z 后回填）

| 条件 | 状态 | 证据 |
|---|---|---|
| 无在途 PR | ✅ **已满足**（14:23:56Z 起）：#614 redfix PR squash 合并，merge commit `c8807bc`，open PR 列表=[] | `gh pr view 614 --json state,mergedAt` → MERGED；`gh pr list --state open` → [] |
| main tip 绿 | ❌ **被自然红污染**：14:24 cast（INFRA-1619 retired-kind 拒收，run 42833723029）恰落新 tip SHA c8807bc → tip check-runs 现含 `ci-ok FAILURE`（零红聚合计入 Execute droid task 红）+ `Execute droid task FAILURE` + `quality-gate FAILURE`；CI 十 job（pytest/guards 等）全 success——纯传导红，无真实代码失败 | commits/c8807bc…/check-runs API 快照；CI run 42833677816 jobs 列表 |

**由此产生的排序事实**：①tip 上的自然红正是 VAL-X-001 标本链在新 tip 的活体复现（m3-cross-flows 的验收素材）——先做 livefire 还是先用标本链收掉这个自然红，由 orchestrator 定序；②本 feature 的恢复主张（VAL-M3-003「聚合链恢复绿」/「main 最终状态绿」）在该自然红未收前只能证到「本红恢复面」（DTE 绿 run+本卡关闭），聚合 ci-ok 绿受自然红钳制——验收时如实分账记录，不冒充聚合绿；③自然红收口路径=redfix B 段停发（云侧仍在发射，13 号至今 9+ 条）或承接件 live 恢复审计兜收（红源持续在发则留卡计数）。

## 1. 承接件就绪态（核证于 2026-11-10T14:15-14:40Z）

| 项 | 值 | 证据 |
|---|---|---|
| XC_KILL_SWITCH | `enabled`（12:01:59Z 起） | `gh api .../variables/XC_KILL_SWITCH` |
| XC_DRY_RUN | `auto`（前 2 次 observe） | `gh api .../variables/XC_DRY_RUN` |
| **ARC pod 实际模式** | **observe**（pod 回收即清零计数器，本 pod 每次 run 都判 observe——runbook 全程用 dispatch 入参 `dry_run=false` 单次锁 live，不依赖 auto 计数） | run 42832624079/42832578909/42834042547 日志 `Catcher mode: observe` |
| runner | pve 自托管（`runs-on: [pve-linux]`） | exception-catcher.yml `catch` job |
| schedule 对账 | `17,47 * * * *`（观测周期=30 分钟；恢复审计窗 `XC_AUDIT_SKIP_WINDOW_HOURS=0.5`） | workflow cron + env |
| 升级阈值 | 滑窗 7200s（2h）内同源帧 ≥2 → `rootfix-required` 标 + 卡内 @hdot123 评论（**呈裁②未裁，模块默认档**——`XC_ESCALATION_WINDOW_SECONDS=7200`、`XC_ESCALATION_THRESHOLD=2`，`exception_catcher.py:120-121`） | 模块常量 + 纯函数输出 |
| 立卡标签 | `automation` + `infra-failed`（主线卡）：`automation` 已存在（`#006B75`）；`infra-failed`/`rootfix-required` 现缺 → live 立卡/升级时 `ensure_label` 运行时自建（已存在类失败容忍） | `gh label list`（仅见 automation/self-heal） |
| workflow 就绪 | 14:02-14:29Z 共 40+ run，全部 success（1 次 TLS 握手瞬时红自愈，见 §4） | `gh run list --workflow exception-catcher.yml` |

**自然红实弹观测（observe 面，无人工干预）**：14:24:15Z 自然 retired-kind 拒收（run 42833723029，KIND=linear-gateway，TASK_ID=INFRA-1619，云侧网关残余发射）→ 承接件 run 42834042547 于 14:26:51Z 采集「1 个失败 job 事件（workflow=Droid Task Executor，head=main，conclusion=failure）」→ observe 输出：

```
[dry-run] create：gh issue create --repo hdot123/infraro-core --title 'droid-task 执行失败: INFRA-1619 (linear-gateway)' --body-file /tmp/xc/card-body.md --label automation --label infra-failed
```

即标题/标签/指纹面全部按设计产出（observe 只打印不落卡，如实记录）。

## 2. 实弹预演（`scripts/prelive_sim.py`，纯函数面，exit 0）

五环全绿（2026-11-10 本地跑）：

1. **环1 立卡**（VAL-M3-001 形态）：cast 红 → `create`，标题 `droid-task 执行失败: xc-livefire-red-01 (github-frontdoor)`，标签 `automation+infra-failed`，卡含指纹标记+frame 台账+首行错误（cast-stamp 面）。
2. **环2 去重+升级**（VAL-M3-002/004 形态）：同源第二次红 → `append_frame`（frames 1→2）+ `escalate=True` → `rootfix-required` 标 + `@hdot123 升级触发：同源失败 **2** 次落窗（2 小时滑窗 ≥2 次…）`。
3. **环3 恢复**（VAL-M3-003 形态）：同源绿 run → `close`，评论 `✓ 源头已恢复（最新同源结论：success，run …）——恢复程序达成，承接件自动关闭本卡。`
4. **环4 幂等**：同 run_id 重放 → `none`（signal-set 无变化静默）。
5. **环5 异源隔离**：异 task_id 红 → 走 `create`（不并入既有卡）——干扰面不污染实测卡。

## 3. 窗口操作手册（获授权后执行）

### 窗口硬闸（先核后动）

```bash
gh pr list --repo hdot123/infraro-core --state open --json number,title
# 期望：[]（当前 #614 redfix PR 合并关闭后方可开窗）
```

用户口头授权事实（谁、何时、何渠道）记入本档 §6 后方可造红。

### 环1 造红（VAL-M3-001，串行独占）

```bash
PAYLOAD='{"task_id":"xc-livefire-red-01","kind":"github-frontdoor","repo":"hdot123/infraro-core","role":"worker","event_type":"droid-task","client_payload":{"kind":"github-frontdoor","task_id":"xc-livefire-red-01","repo":"hdot123/infraro-core","role":"worker","cast_stamp":"","context":{"team_key":"","identifier":"","title":"m3 livefire probe red (recovery immediate)"}}}'
gh api repos/hdot123/infraro-core/dispatches -f event_type=droid-task -F "client_payload[$(echo "$PAYLOAD" | jq -r 'to_entries | map("\(.key)=\(.value)") | join(",")')]"  # 实际以 jq 构造 -F 键值对为准（执行时按 gh api 语法落）
```

（执行时按上意图构造完整 payload；cast_stamp 留空即 Validate 步 fail-closed 红——与自然红同签名。造红后立即记 `date -u +%FT%TZ`。）

等待承接件：`gh run list --workflow exception-catcher.yml --limit 5`；但 **observe pod 下 run 面只打印**——立卡动作走 dispatch 锁 live（见环2 步骤注），锁 live 的 dispatch 面以 `--field dry_run=false` 单次生效，不翻转全局 var。

### 环2 立卡+去重+升级（VAL-M3-001/002/004）

live 承接（对账面单次）：

```bash
gh workflow run exception-catcher.yml --repo hdot123/infraro-core -f dry_run=false
# 观测周期（schedule 30 分钟）内的对账面立卡；等待 run 完成（~1 分钟）
gh issue list --repo hdot123/infraro-core --state open --search '"droid-task 执行失败: xc-livefire-red-01" in:title is:open' --json number,title,labels
```

判定：卡存在；卡文含 run 链（`actions/runs/428337xxxx`）/失败 job `Execute droid task`/失败步（Validate payload）/首行错误（cast-stamp 面）/成因初判；标签 `automation+infra-failed`；`xc-frames` 1 帧。

同源二次红（cast#2，新 task 同 id）→ 再次 live dispatch → 判定：**无第二张卡**（检索仍唯一）+ 原卡 `xc-frames` 2 帧 + `rootfix-required` 标 + `@hdot123 升级触发` 评论（阈值 2 次即触发——环2 预演已证）。

### 环3 恢复（VAL-M3-003）

绿面 run：`gh workflow run droid-task.yml --repo hdot123/infraro-core`（slot-release job；空 backlog 时零 dispatch 副作用）→ 等该 run `success`（唯一主线绿）→ live 承接 dispatch → 判定：卡评论 `✓ 源头已恢复…` + state `closed`；至多两个观测周期（schedule 30min ×2）内完成（live dispatch 即时观测，实测远快于此上限）。聚合链：ci-ok/QG 本就绿（§4），恢复只核 DTE 主线绿+卡关。

### 环4 立即恢复终态

每环验收完 `gh run list --branch main --limit 5` 全绿终态；未恢复不收工。

### 证据落点（VAL-M3-005）

每环命令+输出即时落本目录 `01-*.md…05-*.md`（自洽可读，关键结论直落档不写「详见」）；收尾提交走现行腿 PR（`task_id=frontdoor-<slot>` 键必带）。

## 4. 干扰面与账目隔离

- **自然 retired-kind 红**：云侧网关残余持续发射（2026-11-09 17:13Z 起，可见窗内 9+ 条 run；确认 task_id 面 INFRA-1611/1612/1615/1617/1619，均 linear-gateway/error-gateway 拒收）。承接件 observe 面已对 1619 打印 dry-run 立卡（§1）；**live 窗口下 sweep 对账（24h 窗）会把全部历史红按各自 task_id 立卡**——这是机制正确行为（真红应承接），但为 M3 账目隔离：本 feature 实测卡仅认 `xc-livefire-red-01` 指纹；自然红产生的卡归属 redfix 观察窗账（redfix 侧已声明两账无交叉），在每份环证据中标注「自然红卡=n（redfix 账）」隔离计数。窗口关闭前对自然红卡执行 live 恢复审计 dispatch 一轮，让恢复面把它们收干净（源头= retired kind 拒收持续在发则如实留卡并计数，不冒充恢复）。
- **执行器 TLS 瞬时红**（14:16 run 42832215719）：承接件自身 Fetch 步 `TLS handshake timeout` → run 红留痕 → 下一 run 自愈 success。这正是 VAL-M2-007「自身失败不吞错」的实弹证据，记入就绪态（缺陷不计——网络瞬时面）。
- **main tip 现状**：3870e9c 全 check 绿（`Catch & ticket`、`Board sync & PR pipeline`、`quality-gate` 全 success）——开窗前基线绿。
- **#607 探针卡**：已闭，不属承接件产物，验收不引用。

## 5. 契约顺序（不可倒置）

升级语义（帧 2 → rootfix + @）与恢复语义（绿 → close）共享同一份卡体状态机：必须先完成环2（去重+升级）再触发环3（恢复）；若先恢复则卡关闭、升级面不可测。串行纪律：一次只一处红，环与环之间核完上一环再进下一环。

## 6. 窗口授权记录（授权后回填）

- [ ] 用户口头授权：＿＿＿＿（时间/渠道）
- [x] 无在途 PR 核证：`gh pr list --state open` = []（2026-11-10T14:40Z 核，#614 已于 14:23:56Z 合并 c8807bc）
- [ ] main tip 绿（开窗前提，当前被自然红污染——见 §1 回填表，收口后核证）
- [ ] 开窗时刻：＿＿＿＿ 关窗时刻：＿＿＿＿（终态绿核证输出在档）

## 7. 本轮（授权前准备）已落档产物

- `README.md`（本档）：就绪态核证、预演、runbook、干扰面、窗口条件实时核证
- `scripts/prelive_sim.py`：纯函数五环预演（ruff check + format 过；exit 0；输出已录 §2）
- 本轮**零写 API**（未立卡/未评论/未 dispatch 任何 workflow/未造任何红）；目录暂为未跟踪状态，窗口执行完随全部证据走现行腿 PR 提交
