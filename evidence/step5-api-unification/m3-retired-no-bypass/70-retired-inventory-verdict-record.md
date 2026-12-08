# 70 号件——旧入口退役无绕墙逐项探针总记录（VAL-M3-005 ＋ VAL-CROSS-001）

日期：2026-11-25｜feature：m3-retired-entry-no-bypass｜分支：step5-m3-retired-entry-no-bypass（基 origin/main 5e5ae87，证据件所在）
探针树：**union 终态**＝main@5e5ae87 ＋ #853（droidtask-inline-import@669438e）＋ #855（registry-hygiene@bbec5e0）＋ #856（docs-pin-sync@205eb34）＋ #857（host-config-cleanup@c8cbfb8）联合 merge（merge 序列 5ed7d97→8ea208f→e16b3ec→a938fce，TOML 声明行文本合流＋seal/crosswalk 重算），merge-base --is-ancestor 四分支逐一确认。

> **为什么用 union 树**：M2 退役项（prq 死腿、extract_linkback 副本、governance/mpub 双写收敛）已随 #850/#852 在 main 在树；M3 退役项分布在四个 OPEN PR。VAL-M3-005 验的是「退役终态无绕墙」，逐项探针必须在联合终态上跑才构成断言。union 树属临时探针脚手架（/tmp worktree），探针后撤净（工作树零残留探针注入，本件留证）；正式集成合并由编排器按 PR 串行链承接（#855/#856 CLEAN→可合；#857 checks 跑动中 BLOCKED，非红）。

## 1. 退役清单（M2 已落 main ＋ M3 联合终态）

| # | 退役项 | 退役批 | 终态形态 | 探针证据 |
|---|---|---|---|---|
| R1 | pr_queue_controller 死腿（yml＋sh＋test 三本体） | M2 #850（d4a13ab 已删） | 本体缺位＋哨 tests/test_prq_retirement.py 10 例 | 71/72/75/79 号件 |
| R2 | extract_linkback 自写副本（check_pr_ref_consistency.py 旧 :81-133） | M2 #846 链→#850（委托壳） | 唯一活路径=引擎单源委托 | 71/73/76/79 号件 |
| R3 | governance 双写（98% AST 等价第二份） | M2 #847 链→#850/#852 | 单源判定体＋action 分发副本 mirrors 登记轨道 | 71（哈希对）/78 号件 |
| R4 | mpub own-module 解析器双写 | M2 #843→#850 | 共享 module_resolution 单源＋分发平铺副本 mirrors 轨道 | 71（哈希对）/80 号件 |
| R5 | 宿主三退役仓 engineConsumer: true | M3 #857 | 键零残留＋广播面吸收空集 | 74 号件＋宿主现场 |
| R6 | 活跃文档旧 pin（v0.19.0/v0.18.4/模板注释口径） | M3 #856 | v0.34.0 口径＋占位符＋勿照抄注＋回归锁 | 79（TestActiveDocPinSync 3 绿）/80 号件 |
| R7 | droid-task 内联 import 未登记形态 | M3 #853（执法面）＋#854（引号体探针） | 符号级登记吸收＋unregistered-inline-payload-symbol 判词 | 77 号件 |

## 2. 逐项探针结果（红/绿帧全留 transcript）

### R1 pr_queue_controller——调用必败＋复活必红

- **直调失败**：`bash scripts/pr_queue_controller.sh tick` / `sh … tick` → exit 127（No such file or directory，72 号件 §PRQ3-B）。旧入口已无代码可连。
- **复活注入必红（双层）**：临时 stub workflow（schedule 腿＋非注释 run 行，git add 入 index）：
  - 守卫 full-repo → exit 1，`RED unregistered-new-file`（violations=1）；
  - 退役哨 tests/test_prq_retirement.py → exit 1，3 failed（本体缺位＋workflow 树双域四针活引用），7 例守常绿；撤桩后 10 passed exit 0（72 号件，含 SENTINEL-EXIT=1 直取帧）。
- **工作流面活体**：gh 只读——workflow 实体零在册；触发史末次 2026-11-07T09:44Z（18 天死锁态），近期 run 全部 success/skip 零写面（75 号件）。
- **信息位不等于写者**：auto-merge-pipeline 队头注入只读 isQueueHead 保留（:435-451），triage 谓词保留信息位注释——合并授权链零依赖控制器写队（75 号件引证）。

### R2 extract_linkback——唯一活路径＋体复活必红

- **委托唯一性（LB-1，负控式）**：sys.modules 植入标记版 evolution_utils.extract_linkback_anchor 后从 union 树装载脚本，无锚输入输出=PROBE_MARKER → 唯一活路径=引擎单源（73 号件，LB1-EXIT=0；先证 union src/ 与 origin/main 字节一致空 diff 作为包面语义 provenance）。
- **旧副本体缺位**：脚本内三层 regex 自写体 rg 零命中（71 号件）。
- **体复活必红（LB-2③，Form-A 拦截）**：pre_cutover fixture 原字节旧函数体替换委托壳（注入自证：委托壳零残留＋re.search 在场）→ tests/test_extract_linkback_dedup.py exit 1 恰 6 failed（等价 3＋结构锁 2＋平铺 fallback 1）；还原 7 passed（76 号件）。
  - 同日勘误两处如实记录：首帧注入切片错位（7 passed 无效帧作废）；自检字符串误报（模块级缓存声明按设计保留，不属壳）。
- **Form-B（裸名旧条目）＝登记面吸收态，非绕墙（如实定性）**：注入裸名 fallback（包面 ImportError 回落 `from evolution_utils import …`）与顶层裸名 `import evolution_utils`，守卫均 violations=0（76 号件）。机制实证：守卫 import 捕获按候选路径→归属解析，scripts/ 下裸名 `evolution_utils` 零解析到归属（refs_scanned 450 不变）——与 #853 批登记台账一致（「裸名/平铺 fallback 旧条目形态未覆盖」，probe_classification.uncovered 承载）。**定性**：裸名即使解析成功也指向引擎单源本体，不存在第二份实现可绕；CI editable 语境裸名解析失败=ImportError 显式炸。检测面缺口＝N 级既有台账项，不新增绕墙形态，不虚称覆盖。

### R3 governance 双写——字节孪生吸收＋判定不退化

- union 树 `actions/governance-check/governance_check.py` ≡ `src/infra_core/governance.py`（sha256 a993352c… 一致，71 号件）——mirrors 登记轨道承载，第二真源已收敛。
- 双向 dry-run（78 号件）：非 owner 改受保护路径 → 包面 exit 1＋action 分发副本同参 exit 1（孪生同语义）；owner（hdot123 登录名口径）→ exit 0。M2 裁定行为不退化在联合终态成立。

### R4 mpub 解析器——共享单源吸收

- union 树 `scripts/module_resolution.py` ≡ `actions/droid-review-aggregate/module_resolution.py`（sha256 dfc70165… 一致，71 号件）；分发副本随聚合 action 自包含分发，publish_findings 委托链由 TestBundledPublishCopy 锁（M2 已批切换，pending_exception 已销账）。

### R5 宿主旧条目——广播面吸收为空集

- 宿主配置 `engineConsumer: true` 计数=0（grep 直取；备份 b0ed56cb… 在 mission artifacts）；#854 部署形态计数函数复核=0（66 号件帧注 divergence 消解，74 号件）。
- trigger-release.sh --dry-run → `Selected consumers: (none)`，DRYRUN-EXIT=0（74 号件；锁目录隔离 tmp 零宿主副作用）。退役仓不再出现在公告广播面——旧条目被「无消费者安静退出」吸收。

### R6 文档旧 pin——回归锁在联合终态绿

- union 树 TestActiveDocPinSync 3 passed（79 号件）；旧 pin 面由 #856 清除＋历史档标注退役（其批 62 号件负探针已证锁有牙）。

### R7 droid-task 内联旧写法——符号级登记吸收＋未登记必红

- 正向吸收：同 python3 -c 语法引用已登记符号 extract_infra_ids → 守卫 violations=0（77 号件）。
- 负向拦截：未登记 totally_unregistered_payload_sym 同语法注入 ci.yml → exit 1，`RED unregistered-inline-payload-symbol`（判词点名已登记符号集，模块级条目/entry/缝不放行载荷符号；77 号件）。撤桩 exit 0。
- 判词只在联合终态（含 #853）在树；main 单独树上 droid-task 载荷 import 仓内符号未经此判词执法——属集成串行链既定形态，不构成现势绕墙（M3 集成后即闭）。

## 3. 三方一致（VAL-CROSS-001 承载，union 终态实测，80 号件）

- **表**：11-crosswalk-table.md 从 union 两 TOML 重渲染 → verify exit 0（逐字节）；selftest 六族 CAUGHT exit 0。
- **登记**：TOML 声明行合流（modules.toml / module-capabilities.toml 文本合流，语义零冲突）；M-MERGE prq 登记已销账（main 在树）；M-TIERS T3-04 口径 0（#857）。
- **代码**：计数锁五文件集 211 passed exit 0；prq 退役哨 10 passed；test-count-locks 同口径绿；hardening seal verify --ref HEAD exit 0；九契约门禁集 300 passed exit 0（106.99s）；ruff check 干净；工作树探针零残留。
- 无「表里登记已退役但代码仍活」或反向形态：表↔登记由 verify 锁，登记↔代码由哨＋计数锁＋守卫锁。

## 4. 结论

- VAL-M3-005：**达成**。退役清单 7 项逐项探针：旧路径调用失败（R1 127／R2 唯一活路径）或被登记面吸收（R3/R4 mirrors 字节孪生、R5 空集广播、R6 占位符口径、R7 符号级登记）；「登记已销账但代码仍可直连」形态零存在——复活注入在守卫与哨双层必红。
- VAL-CROSS-001：**达成（以 union 终态为准）**。重渲染 verify 通过＋三方一致帧全绿；正式 main 终态随 #853/#855/#856/#857 串行合并自然成立。
- 如实记录：LB-2①/② 裸名检测面缺口＝N 级既有台账项（#853 批已登记，不虚称覆盖）；探针过程两处无效帧（哨退出码管道掩蔽、LB 注入切片错位）已当场发现、勘误、重跑留证。

---
Dated note 2026-11-26（scrutiny 轮2 blocking 处置）：本件为 pre-integration union record（探针树 a27362e@a938fce，非集成终态树）；集成终态 main@e19767d 重导证据见 81-86 号件。历史帧不作废，只标注属性。
