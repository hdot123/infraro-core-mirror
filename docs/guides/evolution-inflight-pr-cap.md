# evolution `max_inflight_prs`：目标 vs 现状（必读）

> 2026-10-26 裁定；**2026-10-27 闸已搬家**（A+B+C：scanner 拆错闸 + droid-task 冻/解冻）。

## 目标（要的稳态）= 已落地

| # | 行为 |
|---|------|
| 1 | **Issue 继续新铸**——发现问题不断粮（可积压，不设 Issue 上限） |
| 2 | **在飞 evolution 相关 open PR ≥ N 时，禁止 Issue→PR**——Issue 留着，转换冻结；PR 清空后再接单 |

N 读同一配置键 `max_inflight_prs`（用户裁定常用 **N=1**）。

稳态一句话：**发现不断 → Issue 堆积；转换层冻结 → PR≤N；空位放行再接单。**

## 现状（搬家后）

配置：`.evolution/config.yml` → `max_inflight_prs`（覆盖 env `EVOLUTION_MAX_INFLIGHT_PRS`，`0`=关）。  
计数：`evolution_pr_count` / `inflight_cap.count_evolution_related_prs`（INFRA / Fixes / Closes 启发式的 **open PR**，不数 Issue）；scanner 与 droid-task **同源**（`inflight_cap.py`）。

| | 目标 | 现状 |
|--|------|------|
| Issue 新铸 | 继续 | ✅ 满帽只打 `inflight_cap_reached_cast_continues`，**不停铸** |
| Issue→PR | PR≥N 禁止 | ✅ `droid-task.yml` Pre-flight (Inflight cap)；演化卡 defer |
| 空位放行 | count&lt;N 再接单 | ✅ 同文件 `slot-release` job（PR closed / `workflow_dispatch`） |
| FIFO 入队 | 另算 | 本键**不**管 `merge-queue` |

键语义（搬家后）= **转 PR 冻结阈值**（不再是铸 Issue 帽）。

## 不是 FIFO

| | `max_inflight_prs` | FIFO 合入队列 |
|--|--------------------|---------------|
| 介质 | `.evolution/config.yml` | `merge-queue` / cooldown |
| 写者 | droid-task 帽闸 + 空位放行；scanner 只观测 | `pr_queue_controller`（已 2026-11-25 退役销账，step5 M2 VAL-M2-004） |
| 满了怎样 | 禁 **Issue→PR**；Issue 照铸 | 无「全队最多 N 张」读此键 |

## 入口盘点（漏一条仍会爆）

| 入口 | 是否接帽 | 说明 |
|------|---------|------|
| `.github/workflows/droid-task.yml` execute | **是**（主闸） | linear-gateway + 标题 `[evolution]` |
| Mac `trigger-droid` / `evolution-channel.sh` | 不接（已拒演化卡） | 通道分离；防御性注释保留 |
| `reconcile-evolution.sh` | 不接 | 只对账，不开 PR |
| 其它直接 `repository_dispatch(droid-task)` | 被主闸罩住 | Factory / R1 Worker 等 |

## 关联

- 共享库：`src/infra_core/engine/inflight_cap.py`
- scanner：`src/infra_core/engine/evolution_scanner.py`（满帽仍铸）
- 流水线：`.github/workflows/droid-task.yml`（帽闸 + slot-release）
- 笔记：`evidence/pipeline-adversarial-2026-10-25/DEDUP-NOTES.md`
- FIFO：`scripts/pr_queue_controller.sh`（2026-11-25 退役销账，本体已拆——历史口径见 evidence 取证档）
- 总案：`docs/guides/pr-pipeline-cutover-FINAL-PLAN.md`

## 并发闸基线登记

> 刀6-M3（M-CAP）登记节（2026-11-18 落地）：并发闸基线一次成文。约定：**改基线值须同 PR 更新本登记节**（判据 T1②：登记值与 config 值互证一致）。

### 基线值与回退

- `max_inflight_prs` 基线值：**2**（`.evolution/config.yml:26`；2026-11-18 裁定 1→2，同 PR 落地。方案 G3① 原文 'max_inflight_prs: 1' 字面按「计划卡在先+补正在后」口径加适配层，以裁定值为现网字面，见工单 G3-M3①）。
- env 回退：`EVOLUTION_MAX_INFLIGHT_PRS`（覆盖 config 值；`=0` 关闸——转 PR 冻结解除，Issue 铸造照常不停）。

### droid-task 并发组键形状

- concurrency group format 字面（与 `.github/workflows/droid-task.yml` 同款）：`droid-team-{0}`（槽位=team_key；前门单/team_key 缺省时回退 task_id → kind → default）。
- team_key 字符集卫生约束（纯文档）：组键槽位值限定仓储登记的 team key 字符集（字母/数字/连字符），不得含引号、花括号、换行等可扰动 `format()` 求值或并发组匹配的字符。
- 撤销注记（对抗 F1）：组键在步骤求值前估值——payload 层对 team_key 的校验发生在组键估值之后，**不构成组语义防线**。

### 接缝在册（步骤名锚，行号仅定位辅助）

| 步骤名 | droid-task.yml 现位 | 说明 |
|--------|--------------------|------|
| `Validate payload` | :105 | payload 必需字段 + kind 白名单 + cast-stamp 验签三面守卫 |
| `Pre-flight (Linear Gate A)` | :294 | linear-gateway 终态预检（对侧=M-HOOK） |
| `Pre-flight (Inflight cap)` | :333 | 帽闸：evolution 相关 open PR ≥ `max_inflight_prs` → defer（Issue 留着不删） |
| `Budget record (observe-only)` | :498 | 预算观测（observe-only，对侧=M-HOOK） |

相邻闸门接缝（Gate A ↔ Budget record）的语义本体归 M-HOOK，本登记节只锚步骤名在册，不改任何步骤行为。

## 退出码语义登记（四族）

> 刀8-A M-EVO 登记节（2026-11-19 落地）：四族退出码语义一次成文。锚=施工基线 main@3d2479e（内容锚为准，行号仅定位辅助）。约定：**代码退出值零改动**（scanner 9 处 sys.exit、heartbeat 4 处 return、version_sync 全部 return 均保现值）——本节只登记语义，改动任何退出值须走裁定并同步本登记节。

### scanner（evolution_scanner.py，9 处 sys.exit：0×2＋1×7）

| 退出值 | 锚（现位） | 语义 |
|--------|-----------|------|
| 0 | :1925 | kill-switch 命中（`.evolution/DISABLED` 存在）→ 本 tick 跳过，非失败 |
| 0 | :1964 | report-only 模式：输出 JSON 报告后退出（只读，不建 Issue/不写史） |
| 1 | :1725 | **全部审计工具失败**（failed==total）→ 无可靠 findings，硬失败 |
| 1 | :1790 | config `rule_packs` 非 list → 配置形态错误，硬失败 |
| 1 | :1796 | rule_packs 条目缺 `pack` 键（非 mapping）→ 配置形态错误 |
| 1 | :1802 | 未登记的 pack 名（不在 KNOWN_RULE_PACKS）→ 配置引用错误 |
| 1 | :1812 | config `audit_tools` 非 list → 配置形态错误 |
| 1 | :2139 | **P1-2**：存在 actionable findings 但本 tick 零 Issue 铸成（铸造断流）|
| 1 | :2145 | **P2-A**：GitHub API 不可用且存在 findings → 中止 tick 防 dedup 失效静默循环死亡 |

### heartbeat（evolution_heartbeat.py main()，4 处 return）

| 返回值 | 锚（现位） | 语义 |
|--------|-----------|------|
| 0 | :1199 | 已有告警 Issue 覆盖全部当前异常（且探针数据可靠）→ 已知已上报异常非新失败，观测+上报任务已成功 |
| 1 | :1200 | **探针盲区必须红**：覆盖分支内 `stale_alertable` 且 `liveness_data_ok=False` → 监控失明不是全通过（特征化锁=tests/test_evolution_heartbeat_probe_blindness.py） |
| 1 | :1220 | 新异常面：创建（或需创建）新告警 Issue 的路径 → 非零退出向 CI 信号新异常 |
| 0 | :1224 | 全部检查通过（无红异常）→ 观测成功 |

### version_sync（version_sync.py main()，0/2 两值）

| 返回值 | 锚（现位） | 语义 |
|--------|-----------|------|
| 0 | :771（`return 0`，:699 `def main` 主流程恒 0 面） | 同步流程跑完（patched/skipped/errors 均入 result 报告）→ 恒 0 面 |
| 2 | :745 | `--target` 解析后非目录 → 参数/环境错误，用法级失败 |

### cli.py（infra-cli scan 宿主面，SystemExit 捕获转译）

| 转译 | 锚（现位） | 语义 |
|------|-----------|------|
| engine `sys.exit(None)` → 0 | :41-42 | 引擎正常退出 |
| engine `sys.exit(int)` → 原值透传 | :43 | P1-2/P2-A 硬退出码 1、kill-switch 0 原样穿透 CLI |
| engine `sys.exit(非 int)` → 1 | :43 | 字符串等异常 code 归一为 1（CLI 退出码契约=整数）|

**代码退出值零改动声明**：本登记节是纯文档并档（刀8 M-EVO S3）；上述 9+4+全部 return 值与 cli.py 转译面保现值，本 PR 不改任何退出行为。
