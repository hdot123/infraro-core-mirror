# 02 号件——权威来源说明（终版 · 第五步收档）

本件为 m1-sixcol/00-authoritative-sources.md 的收档终版：保留其全部判定，
补 M4 增量勘误（双模型反证三处防线表述修正）与终态计数。原件继续在树可溯
（历史路径不篡改）。

## 1. 契约真源（唯一）

- **`docs/specs/module-capabilities.toml`（schema v5）**：16 模块逐能力登记正本。
  键集：entry/api（双形态）/events_consumed/events_produced/artifacts/state_reads/
  local_uses/probes＋v5 三键 callers/authorization/verification＋顶层
  direct_connection（11）/seam_review/pending_exceptions（**零在册条目**——mpub
  2026-11-24 获批切换销账，簿册 schema_note 保留）/external_faces/syszone。
- **`docs/specs/modules.toml`**：16 模块权威 paths 归属映射（最长前缀）；契约表只
  引模块 id 不复制 paths（防双源漂移，契约测试锁）。
- 升级通道：改契约表必须携带 `# wall-registry-change: true` 声明行＋契约测试同批改
  ＋PR→CI→required checks→squash 合并。**勘误（72 号件，A-03）**：声明行为
  「意图声明/审计留痕」——纯文本子串匹配、无 owner/评审绑定，**非授权机制**；
  授权执法面的在役缺口见本件 §3 勘误段。
- 对照表非第二真源：由生成器从两 TOML＋守卫 `--impact` 实跑推导，verify 字节 diff
  执法（本包 03 号件 §1 canonical）。

## 2. 实现真源（file:line，AST 机械推导）

- 六列表「权威实现」列与「权威实现锚表」＝登记 api 符号 × AST 实际定义位置
  （零手抄；登记/实现漂移即锚行变化 → verify 红）。抽查与契约锁：
  m1-sixcol/05 号件 8/8 一致＋`test_crosswalk_impl_anchor_matches_ast_definitions`。
- 合法适配轨道（复制实现≠第二实现真源）：字节孪生对登记于 `.evolution/mirrors.toml`
  （**6 对**——publish_findings 双载体＋branch_cleanup 三件＋governance 对＋
  module_resolution action 平铺副本；第 6 对＝governance 判定脚本字节孪生对，
  02 号件 §3 同引）＋等价锁测试；thin-caller 模板为消费仓 pin 载体。委托壳
  （`scripts/droid_review/publish_findings.py` 14 行转发壳、
  `scripts/check_pr_ref_consistency.py` linkback 委托壳）零业务逻辑。
- 零 api 登记模块显式渲染「—（零 api 登记）（锚定 0）」，缺席≠遗漏。

## 3. 授权模型（单一判定链，内外分层同源）——含 M4 勘误口径

- **判定真源**：`src/infra_core/governance.py`（owner 放行/非 owner 拒绝＋
  DEFAULT_PROTECTED_PATTERNS 受保护路径面，fail-closed）；action 侧
  `actions/governance-check/governance_check.py` 字节孪生（sha256 双面同值
  `a993352c…`，03 号件收档复核 T5 复算）＋11 决策表等价测试＋mirrors 第 6 对
  〔精度修正批 2026-11-26T09:1xZ 勘误：原「第 5 对」序数有误——按 `.evolution/
  mirrors.toml` 登记顺序（publish_findings＋module_resolution＋branch_cleanup
  三件＋governance）该对为第 6 对〕。
- **消费审计面**：engine-consumer-audit.yml 周审计＋ENGINE_CONSUMERS 变量门。
- **token 收权面**：workflow 级 permissions 最小基线＋job 级按需下放。
- **M4 勘误后的在役事实（71 号件终审；原「多层拦截」表述作废）**：
  - owner 门 workflow（evolution-governance.yml）**停用态**（变量门未设＋
    disabled_manually，2026-11-08 P8-T1 批准）——owner 模型在引擎仓 CI 零执法
    （NEW-1，剩余风险清单 05 号件 R-18）；
  - `--changes` 专属判词（mixed-registry-change/rename 改界）**未接 CI**
    （ci.yml:425-429 明示；NEW-2/R-19）；
  - 登记面（docs/specs/**＋守卫本体）不在保护面（NEW-3/R-20）。
  拦截判定逻辑本体有效且双面同源（N3/N4 红探针实调＋EQ-2 5/5），缺的是 CI 在役
  执法面——三态收口归 01 号件 E 面「显式未闭合」。
- 升级权分离：服务使用权≠升级修改权；后者只能走声明＋受控合并链（CI 执法缺口
  同上披露）＋owner governance 面（判定逻辑真源有效）。

## 4. 版本锚（终态）

- **登记面**：无独立版本字段——git 单一真源＋契约测试锁（schema_version 现值 5）。
- **对外轨道**：镜像仓 release tag 现值 **v0.34.0**（release-please-manifest 与
  pyproject 同步）；发布轨道 v0.30.0→v0.34.0 五枚顺序在册（61 号件 UP2/UP3）。
- M3 修正项已落地：消费 onboarding 示例 pin v0.34.0 口径；thin-caller 模板
  main-tip pin `7fe49b0` 带「勿照抄此 SHA——接入后 pin 归消费仓主权，升级跟随
  release tag」注；历史取证档旧表述保留＋退役标注（m3-docs-pin-sync/61 号件）。
- 消费仓实抽 14 条引用全部 `hdot123/infraro-core-mirror@<release-tag>` 形态
  （v0.28.0–v0.31.0，采样 2026-11-24 标注）；旧用法台账 5 项处置闭环见本包
  06 号件（VAL-CROSS-003）。

## 5. 终态计数（2026-11-26 收档树 tip 复算，勘误后口径）

| 项 | 值 | 复算 |
|---|---|---|
| schema_version | 5 | tomllib 解析（03 号件 §2） |
| module 数 | 16 | 同上 |
| direct_connection 缝 | **11** | 同上（A-0-1 勘误：13 为未锚定 grep 计入 ：108/:966 注释字面） |
| mirrors 对 | 6 | 同上 |
| pending_exceptions 在册条目 | 0 | 同上 |
| 守卫 files / violations | 1176 / 0（03 号件 §2 终帧）／当前帧 1188 / 0 | 〔精度修正批补注 2026-11-26T09:1xZ：full-repo 复跑 `files=1188 refs_scanned=450 resolved(module=216 syszone=972) violations=0`——1176→1188 的 +12＝收档包自身 12 件随 #865 入树。〔归因勘误 2026-11-26T12:3xZ：本注原稿「+12 全为 #866/#867 落树 evidence 文档件（含快照重拷）」系归因错误——#866 仅改写 00/01 两既有文件、#867 仅改写 m4/ 三既有文件，两 PR 零新增 tracked 文件，守卫 files 计数不受改写影响；+12 全部为 #865 收档包一次性入树（树计数 `git ls-tree -r f30857a`＝1188 实测）。〕登记/解析面零变更；violations=0 恒等于基线〕 |
| 宿主 engineConsumer: true | 0 | grep 零命中（03 号件 T7） |
