# 20 号件——M1-M3 裁定/迁移/退役记录索引（收敛主张的裁定链）

每条＝攻击面候选：反证时按 50 号件方法对裁定证据链本身攻击（证据是否真在树、file:line 是否可复算、裁定是否与登记面一致）。

## M1（登记与对照表）

| 裁定/交付 | 记录位置 | 反证核验入口 |
|---|---|---|
| schema v5 三键登记（16 模块 callers/authorization/verification） | `docs/specs/module-capabilities.toml`＋m1/00-index.md、01 号件 TOML diff（只增） | 守卫读校验 fail-loud＋契约测试 |
| 登记变更声明通道双向探针 | m1/04（声明绿）05（去声明红）号件 | --changes 模式重放 |
| 六列对照表＋verify 负向 | m1-sixcol/01/03/09/02 号件（篡改红×3＋绿）＋本包 10 号件 | verify 重跑 |
| selftest 坏 fixture | m1-sixcol/04（5 fixtures）11（6 fixtures 真分裂）号件 | selftest 重跑 |
| 权威来源说明（交付物#2） | m1-sixcol/00-authoritative-sources.md | 锚抽查 05 号件 |
| 消费仓只读抽样＋台账 | m1-consumer-sampling/10-13 号件＋30-divergence-ledger.md（5 项台账） | VAL-CROSS-003 面，归收档批裁定 |

## M2（重复实现收口——四份裁定记录）

| 裁定 | 记录 | 结论速览 |
|---|---|---|
| mpub 切共享解析器单源 | m2/00-verdict-record.md（用户 2026-11-24 批准） | 双载体 resolve_owning_module 委托 `scripts/module_resolution.py` 共享单源；action 分发包带平铺副本（mirrors 第二对＋TestBundledPublishCopy 锁）；pending_exception 销账（TOML 1056-1060 行在树可核）；共享器既有消费方＝守卫 :62-63＋指纹工具 :44，三方对平测试常驻 |
| governance 双写裁定 | m2/10-governance-verdict-record.md＋11 号件调用面清单 | 收敛为字节孪生轨道：`src/infra_core/governance.py` 权威正本＋`actions/governance-check/governance_check.py` 字节一致副本（mirrors 第五对＋TestGovernanceActionByteTwin 锁）；seam `governance-twin-shared-verdict` 登记降级语义 |
| extract_linkback 去重 | m2/30-extract-linkback-verdict-record.md | `scripts/check_pr_ref_consistency.py` 改委托引擎单源 `evolution_utils.extract_linkback_anchor`(:501)，手写副本删除；`tests/test_extract_linkback_dedup.py` 等价锁（AST 委托锁有牙；字面针锁可被单行化绕开——library 陷阱 §11.2） |
| prq 休眠退役 | m2/41-prq-retirement-verdict-record.md＋40/42 号件 liveness | 零活体核验后退役：脚本本尊已删（d4a13ab）、modules.toml 销账、workflow 文件已删（GitHub 侧实体平台限制不可删——末次触发 2026-11-07T09:44Z＋直调 127 承载退役判定）；哨兵 `tests/test_prq_retirement.py`（wr 对）在 required CI 链上 |
| droid-review 调用面收口 | m2/50-52 号件＋library/droid-review-call-surface-state.md | 仅登记调用面入表，`engine/droid_review/` 内部业务零变更 |

## M3（调用迁移与旧入口退役）

| 裁定/迁移 | 记录 | 结论速览 |
|---|---|---|
| droid-task 内联 import 正规化 | m3/00-inline-import-verdict-record.md | 核验推翻任务书预设：四符号**自第四阶段已符号级登记**于 M-CAP；真缺口在执法面（引号体不可见＋三条放行腿）→ 落地 `unregistered-inline-payload-symbol`（#853）＋`unregistered-quoted-payload-import`（#854）两判词；负探针 02 号件红、正探针 03 号件绿 |
| 引号体探针可行子集 | m3/quoted-probe/（README-index） | 对 41 处存量标准库用法零误伤（full-repo 绿） |
| 文档/模板/示例同步 | m3-docs-pin-sync/＋dca6d4f（#860） | v0.34.0 口径统一；thin-caller 模板 pin 注＋勿照抄注；历史取证档标注不篡改 |
| 宿主 repositories.yml 清理 | m3-host-config-cleanup/（备份在 mission artifacts） | 三条 OLD WORLD RETIRED 条目 engineConsumer 清除；M4 61 号件复核残留=0 |
| 旧入口退役无绕墙 | m3-retired-no-bypass/（70-86 号件，#858/#859 合并） | prq 死腿直调 127×2；linkback monkeypatch 负控唯一活路径；退役清单逐项探针 |

## 登记面终态计数（防引用过期快照；复算命令见 60 号件 R4）

- `direct_connection` 缝：**11**（勘误 2026-11-26，双模型反证 A-0-1/NEW-5：本行原误记 13 并把速查卡的「11 缝」错标为过期快照——实为原速查卡正确，13 是未锚定 grep 把 ：108/:966 两处注释字面多数进去的值；契约锁 `tests/test_api_symbol_contract.py:917` 断言 `== 11`，`rg -c '^\[\[direct_connection\]\]'` 实测 11，GLM/Opus 双方独立复算一致）
- mirrors.toml：**6 对**
- pending_exceptions：**空**（mpub 已销账）
- SYS 区 6 个（SYS-SRC/SYS-CF/SYS-DOCS/SYS-TESTS/SYS-EVIDENCE/SYS-ROOT）
