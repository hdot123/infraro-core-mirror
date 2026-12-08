# 收档包① — 全项目功能清单及映射（正式版）

> 第三步·全项目功能模块化 收档正式版（批3 定稿）。基线 de698c1，终态=批3 收口（16 模块 paths＋6 系统区覆盖全仓 100%，unresolved=0）。
> 口径：**D10**——18 组新归属件以 function-profiles.md 全字段画像为证，16 模块以登记为载体（docs/specs/modules.toml paths＋docs/specs/module-capabilities.toml entry 面），本表补 16 模块职责一句话。全量 163→189 件逐件画像不做（性价比裁定 D10）。
> 机器可读真源：`docs/specs/modules.toml`（paths＋最长前缀）＋`docs/specs/module-capabilities.toml`（entry/api/guard_test＋6 系统区 charter＋9 直连缝）。本表为散文正式化，冲突以两 TOML 为准。

## 16 模块职责一句话表（D10 口径，终态文件数为快照锚 50a1d97 实测）

| 模块 | 职责一句话（刀位） | 终态文件数 |
|---|---|---|
| M-SPEC | 模块化登记正本与归属守卫：modules.toml/capabilities.toml 两 specs＋check_module_wall/hardening_baseline（刀0/刀0.5） | 7 |
| M-DAR | droid-review 班长制引擎：lead/validator/shard 修复链（刀1/刀4） | 13 |
| M-PUB | 审查发布与披露台账：publish_findings＋1b 台账消费（刀1/刀5） | 10 |
| M-PREP | lead 差异打包：prepare_lead/pack_lead_diff（刀3） | 2 |
| M-GOV | 治理判定与守卫族：governance/guard/check_boundary/CODEOWNERS/模板/key_revoker/closeout-rules（刀0.5/刀2） | 35 |
| M-TIERS | CI/QA 执行层与 runner 工具链：ci.yml/qa.yml/setup-venv/镜像钉版哨（刀2） | 11 |
| M-QG | 质量门聚合：substrate 五门/判官/check_doc_lane/check_zero_red（刀2） | 16 |
| M-MERGE | 合并执行面：auto-merge/queue/branch-cleanup/board-sync/selfheal/exception-catcher（刀6） | 21 |
| M-CAP | 在飞帽与工单入口：inflight_cap/droid-task/frontdoor 对（刀6） | 7 |
| M-HEAL | 审查看门狗：watchdog 双 workflow＋absence sentinel（刀7） | 3 |
| M-FIX | autofix 退役遗存单件（刀7） | 1 |
| M-EVO | 演进引擎核心与 CLI 门面：scanner/heartbeat/version_sync/self_audit＋src/infra_core/cli.py（刀8） | 13 |
| M-RPACK | memory 规则包：packs/memory 五入口（刀8） | 13 |
| M-REL | 发版与 PyPI：release-please/publish-pypi/CHANGELOG（刀9） | 5 |
| M-OBS | 观测与预算：budget-guard/健康巡检/遥测审计/report-workdir-size（刀9） | 5 |
| M-HOOK | webhook 脚本面＋寄居 anchor 件（刀9） | 27 |

## 全仓归属终态映射（三面）

1. **模块 paths 面（189 件）**：上表 16 模块。第三步三批累计改判 21 件从系统区升格入模块（批1×15：check_module_wall/hardening_baseline→M-SPEC、key_revoker/closeout-rules/CODEOWNERS/setup-labels/模板三件→M-GOV、check_doc_lane/bootstrap-substrate/test_shell_guards→M-QG、assert_factory_credits_zero→M-CAP、report-workdir-size→M-OBS、cli_smoke_test/runner-pin-sentinel→M-TIERS；批2×9：board-sync 对/selfheal/exception-catcher 对→M-MERGE、frontdoor 对/developer.md→M-CAP、check_zero_red→M-QG；批3×1：cli.py→M-EVO 门面【D8】）；批1 同批退役 pr-420 两件（D6）。
2. **系统区面（715 件）**：终态 6 区（批3 收口，10→6）——SYS-SRC（包身份 2 件：__init__.py＋py.typed）、SYS-CF（gh-proxy Worker 整树，D5 charter 留区）、SYS-DOCS（docs/ 散文余量，M-GOV 管辖；D7 本步 charter 化，逐件归属留第四步）、SYS-TESTS（tests/ 锁载体）、SYS-EVIDENCE（append-only 档案＋substrate 终止记录精确条目）、SYS-ROOT（根级真源 6 件＋.md 语义通配）。五要素 charter 全部落 module-capabilities.toml。
3. **退役（2 件）**：owner-merge-pr-420-bypass-droid.sh、.github/pr-420-owner-unblock.md（--admin 回退残留清理，gate-ledger retirement 追账）。

## 改判件画像指针

18 组改判件的 10 字段全字段画像（职责/入口/消费方/数据/依赖/执法面/风险/例外/证据/批次）见 `.mission-research/step3/function-profiles.md`（规划暂存区）与本包③契约汇编的模块段。
