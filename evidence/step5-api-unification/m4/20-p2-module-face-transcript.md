# 20 号件——正向 P2：仓内 python -m 登记面探针 transcript（VAL-M4-001）

date: 2026-11-26T01:44Z 附近（探针主窗口，`date -u` 口径）
探针树 main@dca6d4f。

== python -m infra_core.engine.evolution_heartbeat（隔离 cwd 帧）==
cwd=/tmp/m4-probes/x2（非 git 目录——探测隔离语义：所有 gh/git 依赖面 fail-closed）
[heartbeat] ALERT: Cannot query scanner runs: failed to determine base repo ...
HB-EXIT=1
判读：登记入口可执行（模块装载＋main() 全流程走通），退出码 1＝沙盒无 git 上下文的 fail-closed 告警路径——能力本身活着。

== python -m infra_core.engine.evolution_heartbeat（仓根帧，真实上下文）==
no kill switch file（.evolution/DISABLED 不在场）
[heartbeat] ALERT: Cannot query scanner runs: …（scanner workflow disabled_manually → liveness 检出停扫）
[heartbeat] Scanner dispatch failed: HTTP 422: Cannot trigger a 'workflow_dispatch' on a disabled workflow
[heartbeat] (advisory) heartbeat.json is stale: last heartbeat 130.9h ago (threshold: 2h)
[heartbeat] (advisory) History file has no snapshots
[heartbeat] PR coverage: OK
[heartbeat] Created alert issue: https://github.com/hdot123/infraro-core/issues/861
HB-REPO-EXIT=1

判读（如实，非调用失败）：
- 注册面能力按登记语义运转：heartbeat 的职责就是检出 scanner 停摆并自愈/告警。
- scanner workflow disabled_manually 是 M1 消费仓抽样已登记的待用形态（M-EVO callers.external：「仓内 disabled_manually 待用形态」）；dispatch 422＝平台确认禁用态，自愈腿 fail-closed。
- 告警单 #861 为 heartbeat 能力的正常产物；未关单（用户保留关单裁定）。
- 写面说明：告警单创建是 heartbeat 登记语义内的产物（issue 面写，engine-consumer-audit 审计范围内）；无仓树写入。

== python -m infra_core.governance（owner 面，M-GOV api 注册符号面）==
`python -m infra_core.governance --author hdot123 --files scripts/ci_health_check.sh`
✓ 未触碰受保护路径，放行
P2GOV-EXIT=0
判读：M-GOV api 注册的包面（infra_core.governance）合法调用 exit 0；详细判定表见 40/51 号件。
