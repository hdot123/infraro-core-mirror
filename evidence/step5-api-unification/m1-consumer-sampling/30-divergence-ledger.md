# 消费仓抽样不一致项台账（m1-consumer-repo-sampling · 采样 2026-11-24）

定位：本台账登记消费仓只读抽样发现的旧 pin/旧用法，供 M4 收档闭环
（VAL-CROSS-003：每项逐项裁定，无未裁定项收尾）。**消费仓零施工**——本
mission 边界（只读抽样，不开消费仓 PR）；「建议处置」列仅登记裁定输入。
裁定通道：消费仓自迁移动作由消费仓仓主节奏决定（release-gateway 发版公告
链路推进）；引擎侧记录性收口（如登记同步）走本仓受控链。

---

## L-DAR-1 · droid-review-shards 旧用法（两仓）

- **现象**：memory（droid-review.yml:57）与 infraro（droid-review.yml:68）的
  droid-review caller 仍引用 `hdot123/infraro-core-mirror/.github/workflows/
  droid-review-shards.yml`——该载体在 mirror tag 提交内（v0.28.0/v0.31.0）
  在树、在当前引擎树（main）已退役（lead cutover，#505 班长制两段式切换；
  commit `05d6f63` retire shard pipeline）。消费仓 runner 跑的是镜像 tag 内
  的 shards 旧制；引擎侧 droid-review 演进（M-DAR lead 面登记形态）不会到达
  消费仓，直至消费仓把 pin 推进到含 lead 制的 release。
- **证据**：`11-consumer-uses-manifest.txt`（uses 行原文）；引擎树
  `git ls-tree v0.31.0 --name-only .github/workflows/` 含 shards、当前
  `git ls-tree`（main 面）不含（`.github/workflows/` 清单）；引擎登记面
  M-DAR entry 锚 `droid-review-lead.yml`（module-capabilities.toml M-DAR 段）；
  v0.34.0（当前最新 release）仍不含 lead workflow（`git ls-tree v0.34.0` 无
  droid-review-lead.yml）——即含 lead 制的 release tag 尚未发布。
- **初步分类**：旧用法（消费仓滞后于引擎退役进度；非引擎侧缺陷）。根因
  是引擎退役未随 release 交付（lead cutover 在 main、无 release tag），
  消费仓按发布轨道推进 pin 时自然收口。
- **建议处置（M4 裁定输入）**：登记为「待消费仓自行迁移」——lead 制 release
  发布后（release-gateway 链路）消费仓齐步走 bump；在 lead release 发布前，
  消费仓维持 shards 旧制是引擎发布轨道的既定形态（非漂移）。M4 收档按
  「合法现状（滞后轨道）」或「待迁移」裁定留痕。

## L-EVO-2 · memory 引擎包 pyproject pin 未直读（证据缺口）

- **现象**：memory 仓的引擎包消费面（pyproject.toml `git+` pin）未能直读
  取证：`gh api repos/hdot123/memory/contents/pyproject.toml` 载荷被本机
  策略系统拦截（写意图误判）；workflow YAML 头注契约（evolution-scan.yml:36
  「reusable 模板引用钉 tag，与 pyproject 引擎 pin 同版本——同 PR 双写」）
  与 uses `@v0.28.0` 一致性推断 pin=v0.28.0 口径。
- **证据**：`10-gh-transcript` 抽样窗口的策略拦截记录；memory-evolution-scan
  头注双写契约行（transcript 已存）；M-EVO 授权/版本锚登记
  （evolution-heartbeat.yml:45 engine_ref 透传面）。
- **初步分类**：证据缺口（非消费仓不一致项）——登记入表行已按推断口径
  显式标注「推断，待直读复核」，不虚称已直读。
- **建议处置（M4 裁定输入）**：M4 收档复核时若策略通道可用则补直读留痕；
  不可用则维持「推断＋标注」口径裁定为已登记的证据边界（三态之一：
  显式未闭合）。

## L-TIERS-1 · infraro CI 引擎 checkout 无 ref pin

- **现象**：infraro ci.yml:65 的 engine checkout 用
  `repository: hdot123/infraro-core-mirror` 且无 `ref:` 输入——走镜像默认
  分支（仅 sync-release 机械快照，主干面=最新 release 提交）。非 workflow
  `uses:` 面（不进 reusable 授权面），消费的是镜像仓文件树做 substrate
  gate 测试（gate0/1/3 读 ENGINE_REPO_DIR）。
- **证据**：infraro-CI.yml:62-86（`10` 号件抽样窗口可见；`11` 号件
  checkout 载体节）；mirror 默认分支树=最新 release 快照（`13` 号件
  SHA 对平＋mirror contents 清单仅 .github/.gitignore/README/scripts）。
- **初步分类**：弱 pin 形态（floating 到默认分支；但因 mirror 默认分支
  即最新 release 快照，实际等效于「最新 release pin」——机械镜像保证无
  人为变更面）。观测/测试面消费（非执行面），风险低。
- **建议处置（M4 裁定输入）**：登记为「合法现状（等效 release pin）」或
  「低风险弱 pin（可选显式 ref 加固，归消费仓自办事项）」裁定。

## L-EVO-3 · memory evolution-scan/heartbeat 双 disabled_manually

- **现象**：memory 的 Evolution Scan 与 Evolution Heartbeat 两 workflow 处于
  `disabled_manually` 态（引用面在树、pin v0.28.0 正确，但定时消费停用）。
- **证据**：`10` 号件 workflow 全量清单 state 列；`11` 号件 uses 行在树。
- **初步分类**：非不一致项（引用形态正确；运行态为消费仓运营裁定，不在
  引擎引用形态核验范围）。登记目的：external callers 行已标注「待用形态」，
  防后续把停用态误读为引用面漂移。
- **建议处置（M4 裁定输入）**：裁定「合法现状（消费仓运行态自治）」，零
  动作。

## L-GOV-1 · memory setup-labels 引用 setup-labels.yml（面外延展确认）

- **现象**：memory setup-labels.yml:16 引用
  `hdot123/infraro-core-mirror/.github/workflows/setup-labels.yml@v0.28.0`。
  该载体在引擎树归 M-GOV entry（modules.toml M-GOV paths 含
  setup-labels.yml），但 M-GOV callers.external 原登记只列了
  evolution-governance thin-caller 模板锚——setup-labels 的消费仓实抽行为
  本批新增（module-capabilities.toml M-GOV.external 第二/三条）。
- **证据**：`11` 号件 uses 行；modules.toml M-GOV paths 数组（setup-labels
  归属锚）。
- **初步分类**：登记补全（非不一致项）——抽样把「消费仓 uses 形态」补进
  登记面，登记↔实抽对平即本 feature 目标本身。
- **建议处置（M4 裁定输入）**：裁定「已登记为合法（本批入表）」，零动作。

---

## 台账对账总表

| 项 | 模块 | 分类 | M4 裁定通道 |
|---|---|---|---|
| L-DAR-1 | M-DAR | 旧用法（滞后轨道） | 待消费仓自行迁移（lead release 后 bump）／合法现状 |
| L-EVO-2 | M-EVO | 证据缺口（推断口径） | M4 补直读或裁定显式未闭合 |
| L-TIERS-1 | M-TIERS | 弱 pin（等效 release pin） | 合法现状／可选显式 ref 加固 |
| L-EVO-3 | M-EVO | 非不一致（运行态自治） | 合法现状，零动作 |
| L-GOV-1 | M-GOV | 登记补全（非不一致） | 已登记为合法，零动作 |

登记同步状态：L-DAR-1/L-EVO-2/L-EVO-3/L-GOV-1 相关实抽行已入
module-capabilities.toml（M-DAR/M-EVO/M-GOV/M-HEAL/M-PUB/M-MERGE/M-TIERS
callers.external，采样 2026-11-24 标注）；L-TIERS-1 对应「零 uses 命中」的
显式无引用答案入 M-TIERS.external。台账与登记面同批维护（契约测试
`test_v5_consumer_sampling_ledger_transcript_on_tree` 锁台账在树）。
