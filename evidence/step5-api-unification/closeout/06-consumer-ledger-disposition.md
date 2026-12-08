# 06 号件——消费仓抽样台账逐项处置闭环（VAL-CROSS-003）

台账真源：`evidence/step5-api-unification/m1-consumer-sampling/30-divergence-ledger.md`
（5 项，采样 2026-11-24，消费仓零施工）。本件按 71 号件 §② 逐项裁决收口
（含 L-EVO-2 的 M4 复核帧），**5/5 项裁定闭环，零未裁定项**。裁定通道遵守：
消费仓自迁移由消费仓仓主节奏决定（release-gateway 公告链路）；引擎侧只做
记录性收口。

## T-1 · L-DAR-1（droid-review-shards 旧用法，两仓）

- **裁定：显式未闭合——待消费仓自行迁移（合法滞后轨道现状）**（采 71 §②：
  「入档，记为显式未闭合；消费仓自治，引擎侧不能用分片方案处置——该方案已永久
  否决」）。
- 口径：两仓 droid-review caller 引 `infraro-core-mirror/.../droid-review-shards.yml`
  （memory v0.28.0／infraro v0.31.0）；该载体在引用的 release tag 内在树（非漂移
  引用），在引擎 main 已退役（lead cutover）；含 lead 制的 release tag 尚未发布
  （v0.34.0 无 droid-review-lead.yml）——消费仓按发布轨道推进 pin 时自然收口。
  〔精度修正批补注 2026-11-26T09:1xZ：当前消费仓广播通道为**空集**——引擎宿主
  `engineConsumer: true` 计数＝0（M3 清理终态，01 号件 §5），发版公告通道在役
  缺口＝风险清单 R-26（U-1 用户裁定）；本项收口的外部依赖实际挂在该裁定面上。〕
- 去向：lead 制 release 发布 → release-gateway 公告 → 消费仓主权 bump。引擎侧
  零动作。**不再是「待裁定」态：三态归位为显式未闭合（外部依赖链路），登记面
  external 行的「shards 已退役=旧用法台账项 L-DAR-1」引注维持（TOML :212/:213）。**

## T-2 · L-EVO-2（memory pyproject 引擎 pin 直读取证缺口）

- **裁定：风险接受——本地克隆直读已核实（2026-11-26 scrutiny r1 增批）**
  （scrutiny r1 B3 勘误：原「显式未闭合（证据边界）」系工具通道受限下的取证
  口径，非发现不一致；本地克隆只读通道补齐直读后，pin 一致性已实证，残余
  仅剩「gh api 通道被策略拦」的通道面记录）。
- **M4S scrutiny r1 直读复核帧（2026-11-26T05:1xZ，本地克隆只读＋fetch）**：
  - memory 本地克隆 `git fetch origin main` → origin/main `50ef3ce`
    （2026-10-17T00:02:19+08:00〔日期勘误 2026-11-26T09:1xZ：原文「2026-10-16
    T00:02:19+08:00」系日期换算误差，author/commit 时点均为 10-17，勘误改正〕）；
    `git show origin/main:pyproject.toml` :20
    `"infraro-core @ git+https://github.com/hdot123/infraro-core-mirror.git@v0.28.0"`
    ——**引擎包 pin 本体直读成功，@v0.28.0**；
  - 同帧 `git show origin/main:.github/workflows/evolution-scan.yml` :40
    `uses: …infraro-core-mirror/.github/workflows/evolution-scan.yml@v0.28.0`
    ——workflow pin 与 pyproject 引擎 pin **同锚 v0.28.0，双写契约兑现实证**；
  - 结论：表内该行「推断，待直读复核」的推断依据（workflow 头注双写契约＋uses
    v0.28.0 一致性）**升级为直读实证**；标注口径由「推断＋标注」改「直读已核实」。
- **通道面记录（保留）**：M4 收档复核帧（2026-11-26T11:4xZ，gh 只读）：
  `gh api repos/hdot123/memory/contents/pyproject.toml` → 本机策略系统拦截
  （「write intent targeting owned resources」误判，逐字错误帧同 M1 批）；
  备用通道 `gh workflow view evolution-scan.yml -R hdot123-org/memory --yaml`
  → exit 0。gh api 通道拦截系本机策略面，非证据缺口——本地 git 只读通道
  即为等价直读载体。
- 口径：登记面（六列表 M-EVO external 行）「pyproject 载荷被本地策略拦未直读，
  pin 口据推断」散文按「本地克隆直读已核实 @v0.28.0」勘误（工程批改文案走
  受控链，R-TBL-4 口径）；台账三态归位「风险接受（通道面记录在册）」。

## T-3 · L-TIERS-1（infraro CI 引擎 checkout 无 ref pin）

- **裁定：合法现状（非阻塞观测面门禁；可选显式 ref 加固归消费仓自办）**（采
  71 §②「入档（合法现状）；是否显式 pin ref 由用户可选决定」）。
- 口径：infraro CI 引擎 checkout 用镜像仓无 ref 输入＝floating 镜像默认分支
  （`ci.yml:64-68`，`persist-credentials: false`）。**基础事实（精度修正批
  2026-11-26T09:1xZ 本地克隆只读实测勘误）：镜像默认分支＝`7d00f52`（2026-09-29，
  同步器脚本维护提交），其树仅 `.github/.gitignore/README/scripts` 四面——是
  sync-release 脚手架树，非最新 release 机械快照**；release 快照（完整引擎树）
  只在 tag 轨道（v0.30.0..v0.34.0 五枚）。原「floating 默认分支＝最新 release
  机械快照，等效 release pin」表述不成立（历史档加注不改写）。
- **消费面合法理由（实测重写）**：infraro CI 消费＝substrate gate 观测/测试面
  （gate0/1/3 读 `ENGINE_REPO_DIR`，全部 `continue-on-error: true`＝非阻塞门禁）；
  gate1 模板面核验只读 gate 的「face 存在性」（workflow_call/action inputs/secrets
  键对平＋ref 死活检测，`gate1_interface.py`）与 engine commit 存在性（`_sha_exists_on_remote`
  走 `gh api`），**不需引擎源与消费 pin 同帧**——默认分支树足够承载 face 文件与
  ref 解析；uses pin（v0.28.0–v0.31.0）与 pyproject 引擎包 pin 的版本一致性
  属台账 T-2 面已单独实证。故「无 ref pin」在此消费面＝合法现状，非授权面缺口
  （gate 零 reusable 授权；M-TIERS.external「零 uses 命中」显式答案维持）。
- 去向：U-9 确认项就地闭环；显式 ref 加固（如 `@v0.34.0`）为消费仓可选自办项。

## T-4 · L-EVO-3（memory evolution-scan/heartbeat 双 disabled_manually）

- **裁定：合法现状，零动作；驳回出风险清单**（采 71 §②「驳回出风险清单，
  转入台账闭环栏」——引用形态正确，运行态为消费仓运营自治，不属引用形态漂移）。
- 登记面 external 行「待用形态」标注维持，防后续误读停用态为引用面漂移。

## T-5 · L-GOV-1（memory setup-labels 引用形态）

- **裁定：已登记为合法，零动作；驳回出风险清单**（采 71 §②「已完成，不是剩余
  风险」——抽样行为本身就是登记补全：M-GOV.external 第二/三条已入表）。契约测试
  `test_v5_consumer_sampling_ledger_transcript_on_tree` 锁台账在树。

## 闭环对账总表

| 台账项 | 裁定 | 三态 | 风险清单挂载 | 未裁定残留 |
|---|---|---|---|---|
| L-DAR-1 | 待消费仓自行迁移（合法滞后轨道） | 显式未闭合 | R-15 | 无 |
| L-EVO-2 | 风险接受（本地克隆直读已核实 @v0.28.0，与 workflow pin 同锚一致；scrutiny r1 B3） | 风险接受（通道面记录在册） | R-16（降级：证据边界缺口闭合，残余＝通道面记录） | 无 |
| L-TIERS-1 | 合法现状（非阻塞观测面门禁；镜像默认分支＝sync-release 脚手架树非 release 快照——精度修正批 2026-11-26T09:1xZ 基础事实勘误，合法理由按实测重写见 T-3） | 已验证（合法） | R-17（低，可选加固） | 无 |
| L-EVO-3 | 合法现状零动作（驳回出风险面） | 已验证（合法） | —（闭环栏） | 无 |
| L-GOV-1 | 已登记合法（驳回出风险面） | 已验证（合法） | —（闭环栏） | 无 |

**VAL-CROSS-003 判定：5/5 项均有处置结论（1 显式未闭合＋1 风险接受＋3 已验证
合法），无未裁定项。**〔scrutiny r1 B3 勘误（2026-11-26）：L-EVO-2 原三态
「显式未闭合（证据边界）」经本地克隆直读实证（pyproject 引擎 pin @v0.28.0，
与 workflow uses pin 同锚）后改判「风险接受」——原判系取证通道受限的如实登记，
非发现不一致；直读帧见 T-2。〕台账与登记面同批维护状态（M1 批已入表，采样日期
标注）经 03 号件 T2 复核一致；登记面散文勘误走受控链（R-TBL-4 口径）。
