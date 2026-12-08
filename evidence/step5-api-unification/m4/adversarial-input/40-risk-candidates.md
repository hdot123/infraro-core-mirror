# 40 号件——已知剩余风险候选清单（反证攻击面候选＋处置基线）

反证发现的任何新成立攻击，处置时并入本清单口径（修复后闭环，或增行登记剩余风险）。本清单同时是「诚实基线」：攻击下列已登记形态**不算新发现**（但验证其拦截/登记是否真实有效仍是有效反证）。

## 1. 平台/环境不可消除类

| ID | 形态 | 现状口径 | 出处 |
|---|---|---|---|
| R-PLAT-1 | prq workflow GitHub 侧实体不可删（Total runs 4228 在册，平台限制） | 退役判定三锚＝文件本尊缺位（d4a13ab 删）＋末次触发 2026-11-07＋直调 127；哨兵测试在 required CI | 42 号件、m2/41 号件 |
| R-ENV-1 | 全局 site-packages 旧包名 `infra-core` 0.19.0 shadow import | 强制 venv 口径（所有 Python 走 `.venv/bin/python`） | mission AGENTS |
| R-ENV-2 | `code_hygiene_audit` 内部 300s 超时（exit 仍 0） | mission 预声明现象，不作门禁依赖 | 10 号件 |

## 2. 设计语义（非缺陷，如实登记类）

| ID | 形态 | 现状口径 | 出处 |
|---|---|---|---|
| R-DES-1 | governance 非 owner 对非保护路径放行（路径感知设计：拦截针对越权写不针对身份本体） | 双面如实记录，owner 面＋保护路径面拦截有效 | 40 号件判读 |
| R-DES-2 | extract_anchor.py CLI 无 gh 凭据环境 fail-closed exit 1（gh 401） | fail-closed 设计；等价性由 live 帧（#779）＋42 号件负控承载 | 52 号件 |
| R-DES-3 | heartbeat 仓根帧 exit 1＝正常告警语义（scanner disabled_manually→告警单 #861，关单权属用户） | 能力按登记语义运转，非调用失败 | 20 号件 |
| R-DES-4 | scripts/ 顶层裸名兄弟 import（`import evolution_utils`）守卫不解析 | 非绕墙：名字指向引擎单源本体，editable 下可 import；#854 判词只覆盖引号体载荷 | library 陷阱 §4 |

## 3. 守卫覆盖面已知缺口（工程批次待排，非本 mission 范围）

| ID | 形态 | 现状口径 | 出处 |
|---|---|---|---|
| R-GAP-1 | 引号体探针未覆盖：heredoc 体（被模块级 api 条目放行）、变量体、base64 管道、`exec/__import__/importlib`、.py 里 subprocess 列表形 | probe_classification.uncovered 口径；构造样例可见 12 条 uncovered 登记 | library 陷阱 §5、登记面 |
| R-GAP-2 | 守卫对两类复活形态盲（wr 对写进测试字面量；linkback 复活体 ast.unparse 单行化过字面针锁），pytest 哨在拦 | 哨兵测试在 required CI 链（prq：`tests/test_prq_retirement.py` schema+business_policy 双 marker；linkback：`tests/test_extract_linkback_dedup.py` AST 委托锁） | library 陷阱 §3、§11.2 |
| R-GAP-3 | selftest 防回退契约锁不挡部分回归（fixture 循环换回重言判定锁不响） | 改生成器判定逻辑必须手跑桩攻击；B2 锁（验证列硬编码回退）确有牙 | library 陷阱 10 号件 §3、registry-verdicts |
| R-GAP-4 | 守卫引用扫描豁免区（SYS-DOCS/SYS-EVIDENCE/SYS-TESTS） | 文档/证据/测试区不算执法面，普查口径要除豁免区 | library 陷阱 §6 |

## 4. 对照表表达力边界（登记为已知，工程批次可改进）

| ID | 形态 | 现状口径 | 出处 |
|---|---|---|---|
| R-TBL-1 | 锚表 34 锚中 17 个 `:1` 文件头兜底（模块级 api 条目锚不到 def 行） | 表达力口径非锚失效；符号级条目锚 def 行 | 本包 10 号件 §3 |
| R-TBL-2 | 版本锚仅在 11 号件标记外散文，生成器不含版本引用 | 登记面无版本字段（git 单一真源）；对外轨道＝镜像 release tag | 本包 10 号件 §4 |
| R-TBL-3 | 「锚定 N」＝api 条目数非锚个数 | 读表口径，非计数错误 | registry-verdicts |

## 5. 消费仓侧（只读边界内，归收档批裁定闭环）

| ID | 形态 | 现状口径 | 出处 |
|---|---|---|---|
| L-DAR-1 | memory/infraro droid-review caller 仍引 shards 旧制（lead 制 release 未发布，v0.34.0 无 lead workflow） | 待消费仓自行迁移（lead release 后 bump）／合法现状（滞后轨道）——M4 收档裁定 | m1-consumer-sampling 30 号件 |
| L-EVO-2 | memory pyproject 引擎 pin 未能直读取证（策略拦截），推断口径入表并标注 | M4 补直读或裁定显式未闭合（三态之一） | 同上 |
| L-TIERS-1 | infraro CI 引擎 checkout 无 ref pin（floating mirror 默认分支＝最新 release 快照，等效 pin） | 合法现状／可选显式 ref 加固（消费仓自办）——M4 收档裁定 | 同上 |
| L-EVO-3 | memory scan/heartbeat 双 disabled_manually | 非不一致（运行态自治），零动作 | 同上 |
| L-GOV-1 | memory setup-labels 引用形态 | 登记补全已完成（本批入表），零动作 | 同上 |

## 6. 遗留状态件

| ID | 形态 | 现状口径 | 出处 |
|---|---|---|---|
| R-ST-1 | 告警单 #861 未关单（关单权属用户，不代办） | heartbeat 探针产物；后续 heartbeat 面用隔离 cwd 帧避免重复开单 | m4-probe-notes |
| R-ST-2 | PR #862（M4 探针批）OPEN 等 CI/auto-merge | 本反证输入基于其 tip f74447d；合并帧归 m4-gate-regression-ci 批 | progress_log |
| R-ST-3 | `evidence/m-b3/`（第四阶段过程草稿 104K）未处置 | 零代码引用、零探针依赖（00 号件附录预核）；归档/删除裁定权在 m4-closeout-pack 批 | 00 号件附录 |
