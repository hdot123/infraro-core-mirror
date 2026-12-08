# SYS-DOCS 26 件逐件归属记录（VAL-SYS-001 · D7 兑现）

基线：origin/main = `25d9956`（b2＋ci-repair 合入后）。改判面：docs/specs/modules.toml paths（27 件含共享解析器新增 1 件另计）；SYS-DOCS 区收缩为纯语义通配（capabilities.toml SYS-DOCS charter 终态改写）。

## 归属总表（26 件，逐件依据＝machine anchor 优先，owner-declared 兜底）

| # | 文件 | 归属 | 依据类型 | 消费锚（可判定依据） |
|---|---|---|---|---|
| 1 | docs/architecture.md | M-SPEC | machine | 归属/分层权威表＋命名契约表（守卫登记语义消费）；check_doc_classification TOP_LEVEL_EXCEPTIONS 锚；tests/test_documentation_contract 锚 |
| 2 | docs/architecture/hotfix-equivalence-verdict.md | M-GOV | owner-declared | 治理裁定留痕文档（裁决档案语义；与 docs/governance/ 裁定族同族，M-GOV 管辖 charter 既定语义面） |
| 3 | docs/4a-channel-design.md | M-GOV | machine | check_doc_classification TOP_LEVEL_EXCEPTIONS 注册表逐字点名（scripts/check_doc_classification.py:48） |
| 4 | docs/emergency-channel.md | M-GOV | machine | 同上（:50）；rollback-plan 互引 |
| 5 | docs/rollback-plan.md | M-GOV | machine | 同上（:49） |
| 6 | docs/readiness-exercise.md | M-GOV | machine | 同上（:51）＋tests 契约面（fullstack-test-plan §11 引用） |
| 7 | docs/security/prt-surface-audit.md | M-HEAL | machine | 审计对象＝droid-review/watchdog 族 PRT 面（M-HEAL entry 双 workflow＋审查安全基线记录；审计结论与 watchdog 契约测试互证） |
| 8 | docs/guides/cancel-on-pr-closed.md | M-HEAL | machine | watchdog.yml 职责 5 规格书（:42/:124/:148 注释锚）＋tests/test_cancel_on_pr_closed.py:1 契约锁 |
| 9 | docs/guides/droid-review-norms-gap.md | M-DAR | machine | §9 靶子路径全指 M-DAR 面（.github/review/＋engine/droid_review/）；对齐包载体记录 |
| 10 | docs/guides/exception-point-inventory.md | M-MERGE | machine | 承接件（exception-catcher/board-sync→M-MERGE paths）的失败点位普查正本；§2 表全部 M-MERGE 面 workflow |
| 11 | docs/infrastructure/labels.md | M-MERGE | machine | 承接件标签契约（exception_catcher.py/setup-labels 面真源；tests/test_exception_catcher 锚） |
| 12 | docs/guides/escape-hatch-do-not-merge.md | M-MERGE | machine | auto-merge 跳过语义操作手册（M-MERGE entry auto-merge.yml 行为面文档） |
| 13 | docs/infrastructure/ci-runner-queue-criteria.md | M-TIERS | machine | CI/QA 执行层运维判据（ci.yml/qa.yml 路由与三门语义文档面，M-TIERS entry 承载） |
| 14 | docs/guides/fullstack-test-plan.md | M-TIERS | machine | scripts/livetruth_probes.py:83 DOC_PATH 直读（T1-14 承重锚）＋T1-11 锚 tests/test_droid_cli_host_first 钉面 |
| 15 | docs/onboarding/consumer-onboarding.md | M-EVO | machine | engine onboarding 权威面（reusable workflows＝M-EVO entry 演进扫描管线；tests/test_capability_export_contract＋test_onboarding_guide_contract 锚） |
| 16 | docs/onboarding/templates/actionlint.yaml | M-TIERS | machine | runner label 单源（runner-tools.toml [runner].labels 同源对齐，M-TIERS paths；模板注释自述 SSOT 面） |
| 17 | docs/onboarding/templates/branch-cleanup.thin-caller.yml | M-MERGE | machine | branch-cleanup 消费模板（uses 同仓 actions/branch-cleanup＝M-MERGE paths；Authorization gate 内联脚本三载体字节锁面） |
| 18 | docs/onboarding/templates/evolution-governance.thin-caller.yml | M-GOV | machine | uses governance-check action（M-GOV paths/actions/governance-check/）＋protected-patterns 治理面模板 |
| 19 | docs/onboarding/templates/evolution-scan.thin-caller.yml | M-EVO | machine | uses .github/workflows/evolution-scan.yml（M-EVO paths；模板 pin 契约） |
| 20 | docs/onboarding/templates/evolution-heartbeat.thin-caller.yml | M-EVO | machine | uses evolution-heartbeat.yml（M-EVO paths） |
| 21 | docs/guides/cutover-autopsy-protocol.md | M-GOV | machine | 退役/切换收口工序（补②引用面＝退役连引用扫描纪律；PR template/FINAL-PLAN 验收段挂接点＝治理流程面） |
| 22 | docs/guides/pr-pipeline-cutover-FINAL-PLAN.md | M-QG | machine | AGENTS.md 挂入口的唯一方案真源（QG/concurrency/NOT_READY 三出口＝quality-gate 判官语义设计文档；check_cheap_gates/quality_gate_judge 行为面） |
| 23 | docs/guides/cli-reference.md | M-RPACK | machine | memory 规则包 CLI 契约（pack.py 注册＋tests/test_memory_pack_entrypoints.py 锁定面自述） |
| 24 | docs/roadmap/bundled-copy-dedup-backlog.md | M-EVO | machine | scanner suppress/mirrors 机制收敛 backlog（tests/test_evolution_scanner.py:700 注释锚） |
| 25 | docs/roadmap/central-scheduling.md | M-EVO | machine | scan/heartbeat tick 调度路线图（reusable 双 schedule＝M-EVO paths 面；SCANNER_WORKFLOW 探活契约自述） |
| 26 | docs/roadmap/phase4-legacy-decisions.md | M-GOV | machine | 治理加固遗留决策记录（退役引用治理＋ruleset 记录面；F7/F8 守护测试指向治理面） |

注：docs/guides/evolution-inflight-pr-cap.md **不在本表**——该件第三步批1 已登记 M-CAP paths（非 SYS-DOCS 区存量），B3 零重复登记。

## 计数对账

- 批3（第三步）终态：module=189 / syszone=729 / unresolved=0（seal 锚 50a1d97）。
- B3 改判后：module=216（=189＋26 改判＋1 新增 scripts/module_resolution.py→M-SPEC）/ syszone=738 / unresolved=0；SYS-DOCS 区在册 tracked 件＝0。
- 对平锚：守卫 `--full-repo` exit 0（evidence/step4-api-wall/b3/02-fullrepo-green.txt）＋pytest test_sysdocs_count_reconciliation＋seal 17 件重算对平（evidence/step4-api-wall/b3/06-seal-regen-record.md）。

## 区语义终态

SYS-DOCS 保留为语义通配区（capabilities.toml charter 终态）：新增 docs/ 散文仍落区兜底（守卫负向判词零软化——03-probe-transcript.txt），在册件全部走模块 paths，新落区件随施工逐件升格。
