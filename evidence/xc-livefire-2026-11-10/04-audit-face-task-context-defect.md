# m3 实弹 · live 轮缺陷③：恢复审计指纹重建丢 task 上下文（持卡永不自愈）

**发现**：2026-11-11 live 实弹轮（run 42951167762 前后，worker 28d8493a）。
**前置缺陷①（audit 面 jq 多字节）已修**：PR #625（merge 6da8cc4，03:08:54Z），live 已核（03:19 workflow_run observe 报「上游结论 success → 事件面零动作」，过滤面活体）。

## 缺陷③定性（本轮实弹新发现，阻塞 VAL-M3-003 收口）

采集步恢复审计段（盲区③，exception-catcher.yml ~:500-528）对持卡重建观测事件时
**未携带 task/kind 上下文**——指纹段序 `xc|workflow|failed_job|branch_context|task|kind`
的末两段被硬置缺省：

```python
audit_ev = {
    "workflow": wf_audit,
    ...
    "failed_job": job_audit,   # 序2 有
    # 缺 task → decide() 里 build_failure_fingerprint(task_id=None, task_kind=None)
    #           产出 task=- / kind=- 指纹
    "existing_issue": {...},
}
```

`decide()` 归属核验按**观测源指纹**（task=-）与卡面指纹标记全等比对 → 带 task
上下文的卡（如 droid-task 源卡）**永不认源**：

### 实弹后果（三件，同一根因）

1. **实弹卡 #622**（指纹 `…|main|task=xc-livefire-red-01|kind=github-frontdoor`）
   无法被自己的恢复审计命中 → **永不自动关闭**（恢复流转缺口语，阻塞 VAL-M3-003）。
2. **幽灵卡 #626**：[统一异常承接] Droid Task Executor 失败：Execute droid task（主线），
   指纹 `…|main|task=-|kind=-`，唯一帧 run 42950790539——该 run 实为 **success**
   （Execute job skipped，PR #625 前门链 slot 释放面）。归属误配 + 结论错配双幽灵。
3. **幽灵卡永续**：DTE 对账面 main 红清单清零后，最近 24h DTE 红模板中
   `task=-` 槽位永远空缺 → 关闭 #626 后下一 tick 再立同指纹新卡，**30 分钟
   一张无限循环**（活跃失败防重放面只按 signal-set 去重，指纹同即认为同一源）。

### 缺陷面细节（两处叠加）

- **归属面**：审计事件缺 task 上下文 → `fingerprint_source_match(task=- 指纹, 卡面指纹)` False。
- **绿判面**：审计绿判只在卡末帧后找「同 workflow 最新 completed run」，**不按
  分支上下文/事件面过滤**——#626 案例中选中 PR head 分支上的 success run
  （42950790539，headBranch=xc-livefire-auditfix-20261111）做绿源。

## 修复方向（对齐既有三先例）

- **审计事件带 task**：从卡面指纹标记直接反解末两段（parts[4]/parts[5] 去前缀），
  填入 `audit_ev["task"]`——卡即真相（归属标记单源），观测面无 payload 不假设。
- **审计绿判收紧**：绿源候选按 `branch_context`（序3）过滤（main 面 run 的
  headBranch == default_ref；PR 面卡不入审计——现守卫已拒，语义收紧为防御深度）。
- **回归锁**：`TestRecoveryAuditTaskContext`（指纹反解契约 + 审计事件携带 task 锚）
  + decide() 归属核验全等锁（audit_ev 指纹 == 卡指纹 逐字符）。

## 先例

- 缺陷①：m3 实弹发现 → PR #625 现行腿（task_id=frontdoor-m3-livefire2）。
- m2 升级接线四子缺陷：PR #611（task_id=frontdoor-m2-fix-escalation）。
- audit labels 供给：PR #613（task_id=frontdoor-m2-fix-audit）。
