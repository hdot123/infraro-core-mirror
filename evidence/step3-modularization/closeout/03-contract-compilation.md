# 收档包③ — 各模块职责/接口/数据/依赖契约汇编

> 正式登记载体：`docs/specs/module-capabilities.toml`（entry=公开入口门、api=可 import 面、guard_test=锁指针、syszone 六区五要素 charter、direct_connection 9 条裁决缝）＋`docs/specs/modules.toml`（paths 归属真源＋baseline_inventory core/hosted 登记＋20 条锚 lint）。本汇编为散文摘要，逐字以两 TOML 为准（schema 一次定死，契约测试锁键集）。

## 契约结构（四层）

1. **归属契约（paths）**：目录前缀（`/` 结尾）与精确文件两形态，最长前缀胜出；三套解析实现（check_module_wall／hardening_baseline／publish_findings.resolve_owning_module）靠契约测试逐批对平。
2. **门与 API 契约（entry/api）**：每模块恰一段，键集 {entry, api, guard_test} 一次定死；全部引用路径逐条在树校验（契约测试 os.path.isfile/isdir）。
3. **系统区 charter（syszone）**：终态 6 区，每区 description 含职责/非职责/对外接口/数据与状态/允许依赖五要素；解析次序＝模块 paths 最长前缀优先 → 区规则 → 未命中即红。
4. **直连缝契约（direct_connection）**：恒 9 条（EXPECTED_DIRECT_IDS 顺序硬编码；D9 裁定不新增镜像缝），每条 verdict∈{admit,rejudge}＋reason＋file:line 证据锚（行号越界即红）。

## 模块契约速览（entry 门数 / api 数 / 数据与状态要点 / 允许依赖要点）

| 模块 | 门（entry 数） | api 面 | 数据与状态 | 允许依赖要点 |
|---|---|---|---|---|
| M-SPEC | 3（两 specs＋守卫本体） | 0 | 登记文件即状态 | 消费全仓 paths；被 CI guards 恒跑 |
| M-DAR | 9（lead workflow＋engine 七脚本） | 2（adapt_validated/repair_shard_findings） | findings 产物/run artifact | 引擎 pin 版本（head→engine 覆盖废除） |
| M-PUB | 6 | 1（publish_findings） | scripts/droid_review 台账/基线双树键（fail-closed） | src→scripts 自模块锚（缝 pub-src-to-scripts-anchor） |
| M-PREP | 2 | 0 | lead diff 包 | 被 M-DAR 直调（缝 dar-lead-calls-engine-scripts） |
| M-GOV | 17 | 3（governance/governance.check_governance/guard） | gate-ledger 追账面＋hooks.json 仓外写面 | 等价锁复制对（actions/governance-check ↔ infra_core.governance，缝 governance-check-equivalence-pair） |
| M-TIERS | 7 | 0 | runner-tools.toml 钉版 | CI/QA 消费 scripts 件走 entry（check_doc_lane→M-QG、check_module_wall→M-SPEC 已 entry 化解） |
| M-QG | 10 | 0 | substrate/gates 门定义＋豁免清单 | 判官 neutral/cancelled 三态承载（wr 腿 Checks API/PR 腿 cancel） |
| M-MERGE | 17 | 0 | 队状态/merge board/退役清单 | 字节锁复制对（auto_merge_triage 三载体，缝 merge-triage-byte-twins）＋同族自闭环拉取（缝 board-sync-frontdoor-inline-parse） |
| M-CAP | 7 | 5（inflight_cap 及四函数） | 在飞帽计数/cast_stamp HMAC | frontdoor→droid-task 唯一下游 |
| M-HEAL | 3 | 0 | absence 状态 | watchdog 监听面命名契约（test_naming_contract） |
| M-FIX | 1 | 0 | 无（退役遗存） | 零依赖 |
| M-EVO | 8（含 cli.py 门面＋pyproject#infra-self-audit 锚） | 7（引擎六模块＋infra_core.engine） | .evolution/ 状态树 | bare import inflight_cap（缝 evo-to-cap-bare-import，Core 归类裁定）；cli 门面子命令全部模块内转发 |
| M-RPACK | 5（packs/＋pyproject 四锚） | 5（memory pack 五入口） | 规则包内容 | 门面 re-export 冻结清单（_daily_* 在册） |
| M-REL | 5 | 0 | CHANGELOG/manifest | 凭据卫生锁（publish-pypi token） |
| M-OBS | 5 | 0 | 预算/健康遥测 | 只读 import 探测（缝 obs-to-evo-rpack-import） |
| M-HOOK | 10（webhook-scripts/＋anchor 两寄居件） | 1（extract_anchor.extract_linkback_anchor） | dispatch ledger/pending-ci | 平铺部署对账（缝 hook-to-evo-flat-deploy；MANIFEST 四件套不缩水） |

## 寄居件与包身份（不搬家裁定）

- `src/infra_core/engine/` 寄居件三件（droid_review/、anchor_gate.py、extract_anchor.py）物理在 engine/、逻辑归 Delivery（docs/architecture.md:26 锚零触碰）；baseline_inventory core 8＋hosted 3 逐件登记，engine/ 顶层未登记项即红（FD-21 盲区封堵）。
- SYS-SRC 批3 收缩后仅存包身份两件（`__init__.py` 版本链＋`py.typed` PEP 561 标记），对外接口＝`infra_core.__version__`（release-please 管理链驱动），零模块 import。
