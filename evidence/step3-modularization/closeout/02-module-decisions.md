# 收档包② — 16 模块保留/扩展决策说明

> 第三步总决策：**16 模块全部保留、零新增模块 id、不搬文件**（mission architecture 不变量）。扩覆盖＝加 paths 条目与 entry 登记，不动 16 模块 id 集合、schema_version=1、len==16、MODULE_COUNT=16、快照 17 件结构。逐模块决策与理由如下（D#=partition-plan 决策点，全部按推荐值执行）。

## 决策依据

1. **保留的统一理由**：16 模块在第二步已承担 API 面墙（entry/api 面）与归属解析（最长前缀）双职责；第三步的功能件改判是「归属升格」（syszone 单面 → 模块 import＋path-anchor 双面执法），不产生新功能域。21 件改判件全部有天然宿主模块（同族耦合、同生命周期、同消费链三者之一），无一需要新模块。
2. **扩展形态**：三批净增 paths 21 条＋entry 登记 5 处（check_doc_lane/check_module_wall 批1、check_zero_red 批2、cli.py 批3＋M-EVO guard_test 三件）＋执法面从 syszone path-anchor 单面升格 import＋path-anchor 双面（净增不净减）；零执法面删除。

## 逐模块决策

| 模块 | 决策 | 本步扩展 | 理由 |
|---|---|---|---|
| M-SPEC | 保留 | ＋check_module_wall【D2：与登记正本同生命周期，第四步面墙升级路径最短】＋hardening_baseline | 守卫消费登记文件，同宿主避免跨模块缝合 |
| M-DAR | 保留 | 无 | 引擎件已完整 |
| M-PUB | 保留 | 无 | 发布链已完整（1b 台账消费 modules.toml 既有键） |
| M-PREP | 保留 | 无 | lead 打包两件已完整 |
| M-GOV | 保留 | ＋key_revoker（gate-ledger 写面）＋closeout-rules＋CODEOWNERS＋setup-labels【D4】＋协作模板三件 | 治理面同族聚合 |
| M-TIERS | 保留 | ＋cli_smoke_test（ci/qa 接线件与消费方同模块）＋runner-image-pin-sentinel（runner 基建面） | 工具链面同族 |
| M-QG | 保留 | ＋check_doc_lane（判官 lane 单源）＋bootstrap-substrate＋test_shell_guards（验证对象即 substrate/gates）＋check_zero_red【D1：零红聚合是质量门语义】 | 门语义聚合 |
| M-MERGE | 保留 | ＋board-sync 对＋selfheal＋exception-catcher 对【D3：与 P9 自愈腿同族＋共享标签族】 | 合并执行/自愈同族三件套（共享单源/凭证/ruleset） |
| M-CAP | 保留 | ＋assert_factory_credits_zero（droid-task 腿内嵌断言）＋frontdoor 对（cast_stamp 与 inflight_cap 同钥同构）＋developer.md | 帽与工单入口同钥同链 |
| M-HEAL | 保留 | 无 | watchdog 独立域（exception-catcher 走 M-MERGE【D3 备选未取】） |
| M-FIX | 保留 | 无 | 单件退役遗存，删除会破坏 len==16 冻结与快照结构；零行为风险 |
| M-EVO | 保留 | ＋cli.py 门面【D8：已实现子命令全是 M-EVO 转发，归属后 import 变模块内】＋guard_test 三件（cli/venv_create/gh_proxy_contract） | 门面与引擎同生命周期 |
| M-RPACK | 保留 | 无 | memory 包已完整 |
| M-REL | 保留 | 无 | 发版链已完整 |
| M-OBS | 保留 | ＋report-workdir-size（度量发射面） | 观测面同族 |
| M-HOOK | 保留 | 无 | webhook 面＋寄居件已完整（寄居件物理位置不动） |

## 明确不做（第三步边界）

- 不新增 M-PROXY（D5：cf/gh-proxy 留 SYS-CF charter 区——域外独立基建，零仓内依赖，新增模块只增面墙负担不增执法力）。
- 不做 SYS-DOCS 逐件归属（D7：charter 化＋M-GOV 管辖已锁定责任区；逐件归属是第四步 API 面墙升级的输入之一，见收档包⑤）。
- 不动第二步遗留待裁项（A3/A4/A5/A7、钥1/3/5、check_zero_red neutral/cancelled 口径呈裁③）。
