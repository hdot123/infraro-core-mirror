# 05 号件——剩余风险清单（收档终版）

来源：40 号件候选清单（22 项）＋72 号件 §4 增行（8 项）＋71 号件 §②「另行转入」
（3 项）合并；采纳 71 号件逐项裁决（R-DES-3 并 R-ST-1／R-ST-2 移出归 CI 追溯／
R-ST-3 归收档批执行／L-EVO-3 与 L-GOV-1 驳回出风险清单转台账闭环）。
编号收档重排 R-1..R-28（原 ID 并注）。**零未裁定项**：每行均有在册理由＋处置去向。

## A. 平台/环境不可消除类

| ID | 原ID | 形态与现状口径 | 三态/去向 |
|---|---|---|---|
| R-1 | R-PLAT-1 | prq workflow GitHub 侧实体不可删（Total runs 4228 在册，平台限制）；退役判定三锚＝文件本尊缺位（d4a13ab 删）＋末次触发 2026-11-07＋直调 127；哨兵测试在 required CI | 剩余风险（平台约束，接受在册） |
| R-2 | R-ENV-1 | 全局 site-packages 旧包名 `infra-core` 0.19.0 shadow import；强制 venv 口径 | 剩余风险（环境，接受在册） |
| R-3 | R-ENV-2 | `code_hygiene_audit` 内部 300s 超时（exit 仍 0）；mission 预声明 | 剩余风险（环境，接受在册） |

## B. 设计语义（非缺陷，如实登记）

| ID | 原ID | 形态与现状口径 | 三态/去向 |
|---|---|---|---|
| R-4 | R-DES-1（71 改写版） | governance 非 owner 对非保护路径放行（路径感知设计：拦截针对越权写不针对身份本体）；**改写注（71 §②）**：governance 判定在引擎仓 CI 现为停用态（见 R-18/NEW-1），路径感知设计只在 CLI 与消费仓 action 面生效 | 剩余风险（设计语义，在册） |
| R-5 | R-DES-2 | extract_anchor.py CLI 无 gh 凭据环境 fail-closed exit 1（gh 401）；等价性由 live 帧（#779）＋42 号件负控承载 | 剩余风险（fail-closed 设计，在册） |
| R-6 | R-DES-3＋R-ST-1（71 合并行） | heartbeat 仓根帧 exit 1＝正常告警语义（scanner disabled_manually→告警单 #861）；**单 #861 未关单**——关单权属用户 | 显式未闭合（U-6 用户裁定） |
| R-7 | R-DES-4（71 补注版） | scripts/ 顶层裸名兄弟 import 守卫不解析（名字指向引擎单源本体，editable 下可 import；#854 判词只覆盖引号体载荷）；补注：check_pr_ref_consistency 与 inflight_cap 的 ImportError 回退也走裸名路径 | 剩余风险（设计边界，在册） |

## C. 守卫覆盖面缺口（工程批次待排）

| ID | 原ID | 形态与现状口径 | 三态/去向 |
|---|---|---|---|
| R-8 | R-GAP-1 | 引号体探针未覆盖：heredoc 体／变量体／base64 管道／exec·__import__·importlib／.py 里 subprocess 列表形；probe_classification.uncovered 12 条显式清单 | 剩余风险（工程批） |
| R-9 | R-GAP-2 | 守卫对两类复活形态盲（wr 对写进测试字面量；linkback 复活体 ast.unparse 单行化过字面针锁）；pytest 哨在拦（test_prq_retirement 10 锁＋test_extract_linkback_dedup AST 锁） | 剩余风险（哨兵承载，工程批） |
| R-10 | R-GAP-3 | selftest 防回退契约锁不挡部分回归（fixture 循环换回重言判定锁不响）；改生成器判定逻辑必须手跑桩攻击；B2 锁确有牙 | 剩余风险（工程批） |
| R-11 | R-GAP-4 | 守卫引用扫描豁免区（SYS-DOCS/SYS-EVIDENCE/SYS-TESTS）不算执法面；普查口径须除豁免区 | 剩余风险（口径在册） |

## D. 对照表表达力边界

| ID | 原ID | 形态与现状口径 | 三态/去向 |
|---|---|---|---|
| R-12 | R-TBL-1 | 锚表 34 锚中 17 个 `:1` 文件头兜底（模块级 api 条目锚不到 def 行）＝表达力口径非锚失效 | 剩余风险（工程批可改进） |
| R-13 | R-TBL-2 | 版本锚仅在标记外散文；登记面无版本字段（git 单一真源）；对外轨道＝镜像 release tag | 剩余风险（口径在册） |
| R-14 | R-TBL-3 | 「锚定 N」＝api 条目数非锚个数（读表口径） | 剩余风险（口径在册） |
| R-24 | R-TBL-4（72 增） | verify 只保证「表=TOML 投影」，不校验 TOML 投影散文的事实性（TOML 内过期序数文案即现成实例，GLM A-02 实证） | 剩余风险（工程批改文案走受控链） |

## E. 执法面在役缺口（71 终审新增，最高关注组）

| ID | 原ID | 形态与现状口径 | 三态/去向 |
|---|---|---|---|
| R-18 | NEW-1（高） | evolution-governance workflow 停用态（变量门未设＋disabled_manually＋非 required）——owner 模型在引擎仓 CI 零执法；停用为 2026-11-08 P8-T1 既往批准，非本 mission 削弱；61/44 号件原「生产第二道拦截」表述已 dated 勘误，m4/00 号件 ：71 侧同表述亦加 dated erratum（原文保留，scrutiny r1 B5） | **显式未闭合（U-2 用户裁定）** |
| R-19 | NEW-2（高） | `--changes` 专属判词（mixed-registry-change/rename 改界）未接 CI（ci.yml:425-429 明示）；UT-N2 曾承诺 M3 补列但静默掉落；44 号件「CI 防线」表述已勘误 | **显式未闭合（U-3：补接线 feature 或维持未闭合终态）** |
| R-20 | NEW-3（中） | 登记面（docs/specs/**＋守卫本体 check_module_wall.py/gen-crosswalk-table.py）不在 governance 保护面（DEFAULT_PROTECTED_PATTERNS 与 workflow 覆盖值均不含）；M-SPEC 授权格保证与执法面不符 | **显式未闭合（U-4，随 U-2 联动）** |
| R-21 | NEW-4（中） | `_extract_linear_linkback`（evolution_utils.py:433）同能力变体未盘点：全文窗口无 first-block 裁剪（:501 正本有，防 #724 类误关单），消费于 ：741/:768/:1647 关单判定路径；无等价锁/分歧锁；M2 去重裁定只盘 scripts 侧 | 剩余风险（U-5 报批：登记有意语义＋补分歧锁，或改委托） |

## F. 消费仓侧（只读边界内；台账裁定见 06 号件）

| ID | 原ID | 形态与现状口径 | 三态/去向 |
|---|---|---|---|
| R-15 | L-DAR-1 | 两消费仓 droid-review caller 仍引 shards 旧制（lead 制 release 未发布，v0.34.0 无 lead workflow）；消费仓按发布轨道滞后收口（分片方案永久否决，非引擎侧可处置）〔精度修正批补注 2026-11-26T09:1xZ：发版公告通道现况空集（engineConsumer: true 计数＝0，R-26/U-1 面）——收口的外部依赖通告链路实际挂在 U-1 裁定上〕 | 显式未闭合（待 lead release→消费仓自行 bump；06 号件 T-1 承载） |
| R-16 | L-EVO-2 | memory pyproject 引擎 pin 直读取证曾被本机策略拦截（gh api 通道误判帧 2026-11-26 在案；通道面记录保留于 06 号件 T-2）；**scrutiny r1 B3 增批（2026-11-26T05:1xZ）：本地克隆只读直读实证——origin/main `50ef3ce` pyproject :20 引擎 pin `@v0.28.0`，与 workflow uses pin 同锚一致（双写契约兑现实证）**；登记面散文「推断＋标注」按「直读已核实」勘误走受控链（R-TBL-4 口径） | 风险接受（证据边界缺口闭合，残余＝通道面记录；06 号件 T-2 承载） |
| R-17 | L-TIERS-1 | infraro CI 引擎 checkout 无 ref pin（floating 镜像默认分支）；**精度修正批基础事实勘误（2026-11-26T09:1xZ 本地克隆实测）：镜像默认分支＝`7d00f52`（2026-09-29）sync-release 脚手架树（仅 `.github/.gitignore/README/scripts`），非 release 机械快照——原「等效 release pin」表述不成立**；合法理由按消费面实测重写：substrate gate0/1/3 全 `continue-on-error` 非阻塞观测面门禁，gate1 只需 engine face 文件存在性与 ref 死活解析（sha 经 `gh api` 独立存在性判定），不需引擎源与消费 pin 同帧 | 合法现状（非阻塞观测面门禁；可选显式 ref 加固归消费仓自办；06 号件 T-3 承载） |

## G. 审计诚实性与低残留（72/71 增行）

| ID | 原ID | 形态与现状口径 | 三态/去向 |
|---|---|---|---|
| R-22 | NEW-6（低） | 仓库变量 `PR_QUEUE_KILL_SWITCH=enabled` 平台残留（key-registry 已销账，无消费者） | 剩余风险（U-8 用户授权后删除） |
| R-23 | NEW-7（低） | 测试神谕独立最长前缀解析器（test_modules_toml_contract.py:100）不在四方对平锁内（SYS-TESTS 区非执法面） | 剩余风险（工程批可并入对平） |
| R-25 | R-PROT-1（低） | selftest 在仓内写删临时文件（gen-crosswalk-table.py:971-992）与反证协议零写仓条款矛盾（执行后无残留复核通过） | 剩余风险（工程批改 tempfile 或协议显式豁免） |
| R-26 | OR-1（71 转入） | 宿主广播面空集：engineConsumer: true 计数=0（M3 清理终态）→ 下次发版公告零消费者（含 ACTIVE 默认仓 infraro）；poll 每 300s 重复发现新 tag | **显式未闭合（U-1 用户裁定：接受停用终态＋修 ：492，或 infraro 重登记）** |
| R-27 | OR-3（71 转入） | fullstack-test-plan.md 自相矛盾：:161「本用例预期 0 消费者」vs :492 仍指示确认「下游三仓」收到发版 session（与 R-26 联动；该文件已带退役横幅） | 显式未闭合（随 U-1 一并裁定；#860 批已加横幅降诱导） |
| R-28 | NBI-R2-4（71 转入） | release 消费者选择脚本遇配置解析失败时 exit 0 打印 (none)（静默失败面，validator 实证记录于 mission validation/host-config-cleanup-r2） | 剩余风险（工程批 fail-loud 化） |
| R-29 | VAL-M4-007(b)（终修批 2026-11-26T12:3xZ 增行） | 契约 required 三门（quality-gate/droid-review/substrate-gate-suite）实执法两门——droid-review 入口用户 2026-11-24 `disabled_manually` 停用（mission AGENTS「已裁定禁用方案」在案，非本 mission 削弱，家族文件零变更 80 号件 §3.1）；契约文本不动，缺口属用户裁定面 | **显式未闭合（用户裁定：恢复 droid-review 在役，或契约三门口径正式修订为两门＋停用面记录——01 号件 §5 U 清单通道；断言 VAL-M4-007 终态随之归位）** |

## 处置态统计

- **显式未闭合（用户决策面）**：R-6（U-6）、R-15、R-18（U-2）、R-19（U-3）、
  R-20（U-4）、R-26（U-1）、R-27（随 U-1）、R-29（VAL-M4-007(b) 用户裁定——
  终修批 2026-11-26T12:3xZ 增行）——8 项，全部有决策通道在册（U-1..U-9，
  01 号件 §5）。〔scrutiny r1 B3 勘误：R-16 原列本组（证据边界显式未闭合），
  经本地克隆直读实证 pin 一致后改判风险接受移出。〕
- **风险接受**：R-16（L-EVO-2——本地克隆直读已核实 @v0.28.0 与 workflow pin
  同锚一致，残余＝gh api 通道面记录）——1 项。
- **剩余风险（工程批/接受在册）**：R-1..R-5、R-7..R-14、R-17、R-21..R-25、R-28
  ——17 项。
- **驳回出风险清单（71 裁决）**：L-EVO-3（运行态自治，转台账闭环 06/T-4）、
  L-GOV-1（登记补全已完成，转 06/T-5）、R-ST-2（状态件，已由 04 号件 §C CI 帧
  承载闭环）。
- **收档批已执行闭环**：R-ST-3（m-b3 处置，07 号件）、U-7、U-9。

**清单零未裁定项。高关注组＝E 节四项（R-18/R-19/R-20/R-21）：前三项决定
VAL-M4-004 三态（01 号件 E 面「显式未闭合」），第四项为 NEW-4 关单路径变体。
R-29（终修批增行）决定 VAL-M4-007 三态（01 号件 VAL-M4-007 行「显式未闭合」
终态落位 2026-11-26T12:3xZ）。**
