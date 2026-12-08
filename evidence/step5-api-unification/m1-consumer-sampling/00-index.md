# M1 · 消费仓只读抽样核验证据索引（m1-consumer-repo-sampling）

基线锚：step5-m1-six-column@`bef4ff9`（M1 六列表与 schema v5 在树后堆叠）。
执行日期：2026-11-24（采样日期，全部实抽行标注同日）。
通道纪律：`gh workflow view --yaml` / `gh workflow list` / `gh variable list` / 本地
`git ls-tree <tag>`（只读）；两消费仓（hdot123/memory、hdot123/infraro）零写面，
不开消费仓 PR，不施工消费仓。

## 抽样范围与方法

- 两仓 workflow 全量清单：`gh workflow list -R <repo> --all`（含
  disabled_manually/dynamic 面），逐 workflow 以 `gh workflow view --yaml` 拉取
  默认分支 YAML 全文。
- 引用形态判定口径：workflow `uses:` ref（reusable workflow / composite action
  两种载体）＋引擎包消费（`git+` pin，经 pyproject；本机直读被本地策略拦，
  口径见台账 L-EVO-2）＋ checkout 载体（repository pin 形态）。
- 拉取统计：memory 14 个登记 workflow（12 个可拉默认分支 YAML；evolution-scan/
  heartbeat 经文件名通道拉到；selfhosted-smoke 注册态存在但默认分支无文件；
  dependabot 为 GitHub 托管动态 workflow）；infraro 6 个登记 workflow（4 个可
  拉；dependabot/codeql 为动态 workflow）。transcript 见 10/11 号件。

## 实抽结果（14 条引擎引用，7 个引擎模块面）

| 消费仓 | 载体 | 引擎登记模块 | 引用形态 | pin |
|---|---|---|---|---|
| memory | evolution-scan.yml:40 | M-EVO | reusable workflow | mirror v0.28.0 |
| memory | evolution-heartbeat.yml:32 | M-EVO | reusable workflow | mirror v0.28.0 |
| memory | evolution-governance.yml:25 | M-GOV | composite action | mirror v0.28.0 |
| memory | setup-labels.yml:16 | M-GOV | reusable workflow | mirror v0.28.0 |
| memory | droid-review.yml:57 | M-DAR | reusable workflow（shards） | mirror v0.28.0 |
| memory | droid-review.yml:108 | M-PUB | composite action（aggregate） | mirror v0.28.0 |
| memory | droid-review-watchdog.yml:74,107 | M-HEAL | reusable workflow | mirror v0.28.0 |
| memory | auto-merge.yml:70 | M-MERGE | reusable workflow（pipeline） | mirror v0.28.0 |
| memory | branch-cleanup.yml:42 | M-MERGE | composite action | mirror v0.28.0 |
| infraro | droid-review.yml:68 | M-DAR | reusable workflow（shards） | mirror v0.31.0 |
| infraro | droid-review.yml:104 | M-PUB | composite action（aggregate） | mirror v0.30.0 |
| infraro | auto-merge.yml:87 | M-MERGE | reusable workflow（pipeline） | mirror v0.30.0 |
| infraro | branch-cleanup.yml:42 | M-MERGE | composite action | mirror v0.30.0 |
| memory（推断） | pyproject.toml | M-EVO | 引擎包 git+ pin | v0.28.0 口径（L-EVO-2） |

- pin 形态：全部 `@<release-tag>`（零 SHA pin、零分支 pin、零 floating ref）。
- 引用目标全部为 `hdot123/infraro-core-mirror`（公开镜像仓）——真源引擎仓
  （hdot123/infraro-core，私有）零直接引用，镜像仓是唯一对外消费面的登记口径
  在两仓实抽一致成立。
- 授权面：`ENGINE_CONSUMERS=authorized` 双仓在册（`gh variable list` 实读，
  memory 更新 2026-10-12，infraro 更新 2026-09-19），12 号件 transcript。
- 交付链锚：mirror tag SHA 与引擎仓本地 tag SHA 逐一对平（v0.28.0=20bbb7f、
  v0.30.0=734f92c、v0.31.0=62bb944、v0.34.0=9fa8703），`git ls-remote` 实读，
  13 号件。
- 载体可解析性：memory 引用的 4 个 reusable workflow＋2 个 composite action
  与 infraro 引用的 2 reusable＋2 composite 在 mirror tag 提交内全部在树
  （本地 `git ls-tree <tag>` 对平）；引擎树（当前 main 面）同名载体在树状态
  见台账（shards 已退役为 lead 制）。

## 门禁结果（改后实跑，2026-11-24）

- 契约集：capabilities 文件 **60 passed**（基线 56＋本批 4 新增；其中负例族
  有效性随 `_assert_symbol_faces_resolve` ImportFrom 对齐恢复——见下「测试
  侧对齐修复」）；全契约集（services.yaml commands.test）**289 passed**。
- 守卫：--full-repo exit 0，files=1066 violations=0（基线 0 持平）。
- lint：ruff check .＋format --check . 全绿。
- crosswalk：render→verify 逐字节一致；selftest 5/5 CAUGHT。
- mirrors 邻接面：test_hygiene_mirrors＋test_suppress_drift_guard＋
  test_branch_cleanup_action_copies 26 passed。
- 双向探针：--changes 带声明行 exit 0（NOTE 留痕）／去声明行 exit 1（RED
  mixed-registry-change），实测退出码 subprocess 直取（21/45 号件）。
- 台账缺失负探针：ledger 未落树窗口 capabilities 2 failed（20 号件），落树
  后转绿——`test_v5_consumer_sampling_ledger_transcript_on_tree` 断言承载。

## 测试侧对齐修复（本批附带，非弱化）

TDD 落地中发现 `_assert_symbol_faces_resolve`（契约测试镜像的 AST 遍历）
缺 `ImportFrom` 分支——守卫 `_defined_symbols`
（scripts/check_module_wall.py:930-931）把顶层 from-import 视为 re-export
符号（docstring 明示），测试侧遍历自 b3 批（#830）起漏该分支。后果：干净
树上 `_validate` 恒在 M-HOOK extract_linkback_anchor 处 raise → 该文件全部
`pytest.raises(AssertionError)` 负例**空转变绿**（56 passed 基线含此假绿）。
修复＝测试遍历与守卫同构（补 ImportFrom 分支），并把四个判检目标未接入
`_validate` 的死负例接回生产路径：

1. `test_negative_owner_dangling_path_rejected`：owner.paths 入在树核验宇宙
   （`_assert_paths_exist`）。
2. `test_negative_module_level_api_path_form_rejected`：api str 条目路径形态
   锁（`_assert_api_dual_shape`，词表封死口径与守卫 str=点分模块名一致）。
3. `test_negative_v5_callers_anchor_dangling_rejected`：callers 锚在树核验
   接入 `_validate`（`_assert_callers_anchors_resolve` 独立函数，正向扫描
   共用同一实现）。
4. `test_negative_v5_only_existing_keys_deleted_rejected`：登记缩水面锁
   （`_assert_registry_not_shrunk`，内存副本 vs 磁盘正本键集对比——「只增
   不改」的负例承载）。

四个判检语义均与守卫 `_validate_capabilities` 既有词表对齐（owner 悬空
raise ValueError、api 形态 ValueError、符号面 `_defined_symbols`、缩水面=「只
增不改」纪律），全部为**收紧**方向；正向契约零变更，守卫本体零变更。消费
仓实抽行采样日期标注锁（`_assert_three_keys` 内
`hdot123/<repo>@…` 行必带采样日期）随本批入 `_validate` 生产路径，负例
`test_negative_v5_consumer_row_without_date_rejected` 真实生效。

## 与引擎登记面/模板锚的对照（不一致项归台账）

- 消费仓 tag pin（v0.28.0–v0.31.0）vs 引擎仓模板 SHA pin（7fe49b0/c1839f2/
  87ab0ae）：形态不同轨道（release 轨道 vs main-tip 等价轨道），模板侧旧 pin
  已在 M1 六列表登记为 M3 修正项，本批不重复立项。
- memory 全仓 v0.28.0、infraro v0.30.0/v0.31.0 混用：滞后非漂移（各仓 pin 自
  治、齐步走义务按仓内 PR 节奏），登记现状；发版公告链路（release-gateway）
  负责推进。
- shards 退役形态：两仓 droid-review 均引用 `droid-review-shards.yml`（镜像
  tag 内在树、当前引擎树已退役为 lead 制）——旧用法台账项 L-DAR-1，M4 收档
  闭环（VAL-CROSS-003）。
- infraro CI `repository: hdot123/infraro-core-mirror` checkout 载体（无 ref
  pin，走默认分支）：非 workflow uses 面，台账项 L-TIERS-1（登记为观测面，
  引擎树 CI gate 测试消费）。

## 件目录

| 件 | 内容 |
|---|---|
| `10-gh-transcript-memory+infraro.txt` | 两仓 workflow 全量清单＋逐 workflow 拉取命令与结果 transcript |
| `11-consumer-uses-manifest.txt` | 14 条引擎引用逐条 uses 行（文件:行＋ref）机械抽取 |
| `12-authorization-variables.txt` | ENGINE_CONSUMERS 双仓实读 transcript |
| `13-mirror-tag-sha-parity.txt` | mirror tag↔引擎 tag SHA 对平记录 |
| `20-divergence-ledger-red-probe.txt` | 台账缺失负向探针（台账未建时契约测试红输出） |
| `21-declaration-removed-red-probe.txt` | 混合变更集去声明行红探针（mixed-registry-change，实测退出码 1） |
| `22-impact-spotcheck.txt` | --impact 抽查（M-DAR/M-TIERS 登记消费面推导对平） |
| `23-mirrors-suite.txt` | mirrors/suppress/branch-cleanup 邻接面回归（26 passed） |
| `30-divergence-ledger.md` | 不一致项台账（逐项：现象/证据/初步分类；5 项含 M4 裁定通道） |
| `40-contract-suite.txt` | 契约集实跑（capabilities 60＋全契约集 289 passed） |
| `41-guard-fullrepo.txt` | 守卫 --full-repo（本批改后 files=1066 violations=0） |
| `42-lint.txt` | ruff check ＋ format --check（全绿） |
| `43-crosswalk-verify+selftest.txt` | 六列表 render/verify（字节一致）＋selftest（5/5 CAUGHT） |
| `44-crosswalk-external-rows.txt` | 六列表重渲染后外部调用者行摘录（入表留痕） |
| `45-declaration-changes-probe.txt` | --changes 探针（声明行在场，实测退出码 0） |
| `46-toml-diff-addonly.txt` | 本批 TOML diff（external 清单追加核验） |
