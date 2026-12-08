# P8 批2 关键件镜像（M9 纪律：validation/P8/ 关键件镜像仓内）

证据真源=missionDir `validation/P8/{H3,M6,M7,M8,M9}/README.md`。本目录存
断言级摘要（终版随 PR 合并归档）。

## 断言×落点×验证一览（批2）

- **H3**（VAL-P8-H3）：board-sync do-not-merge 人命刹车（含 do-not-merge/*
  通配族）→ 直合/重跑两腿均 skip，判定单源 parse.has_do_not_merge（escape
  hatch 从 auto-merge-pipeline.yml:536 单源迁移）。契约
  TestDoNotMergeBrake（12）+ 接线级重放活体等价（brake 帧 → gh pr merge
  零调用）。前置 #571 MERGED 已核（2026-11-07T15:03:14Z）。
- **M6**（VAL-P8-M6）：QG PR 腿 judge 改 main 同源拉取（方案①；provisional
  标记方案不采用）——被审 PR 改 judge 不再自判，窗口=0；供给损坏 fail-closed
  红腿。CODEOWNERS 面核验：`.github/` 敏感路径在册，require_code_owner_
  review=false（路由提示非强制门）——防护由 main 同源结构性达成，不依赖
  CODEOWNERS 强制力。契约 TestP8M6PrLegJudgeFromMain（3）。
- **M7**（VAL-P8-M7）：**已裁已落（2026-11-08 收尾轮）**——裁定 A+留痕
  （2026-11-07T20:44:20Z · tool_use_id call_e28a3affec47428aa490cc1a，
  出处链四件+问答全文见 missionDir validation/P8/M7/README.md 与本目录
  VAL-P8-M7-adjudication-record.md）：① 放行标准单源=ruleset——REQUIRED_
  GATES 代码快照（parse 常量+yml env 三处镜像+漂移红灯）退场，
  ruleset_gates_projection 运行时投影，加门零代码跟随（契约锁两门/三门
  两输入+红绿两帧）；② 口径注记双面（临时形态/D8 零代码跟随）；③ 旁路红
  不阻合+直合日志留痕（RED_CONCLUSIONS/bypass_red_checks/direct_merge_
  bypass_report，合并命令前点名）。呈裁期材料包（adjudication-package.md）
  保留为历史件。
- **M8**（VAL-P8-M8）：infra-watch Stuck-green 步 `always() && MERGE_BOARD_
  ENABLED == 'enabled'` 门控短路——停位（live disabled 实证）→ 零取数零
  warning 零 dispatch；供血恢复唯一入口=总闸回 enabled。判定 A/B 巡查主
  职责零触碰（always() 语义保持）。契约 3 新 + 1 迁移。
- **M9**（VAL-P8-M9）：sentinel `legit_queued` 豁免整体摘除（merge-queue +
  droid-review-queue 双字面；force_absence 死面随退）→ TTL 过即显式红；
  setup-labels defaultLabels 零 merge-queue/-cooldown 播种（do-not-merge
  在役保持）。rg 验证：活跃消费/播种面零字面；余命中=老管线本体五件
  （页面+vars 双停，批3 T1 范围）。契约 3+1。

## 验证输出（批2 全量）

- mission 门：176 passed（board-sync 114 + frontdoor 62）+ actionlint clean
- 邻域 18 文件全量：877 passed（95.93s）
- actionlint 全仓 clean / ruff check . clean / ruff format --check clean
- 基线漂移处置：KNOWN_MISSING_BASELINE 移出 PR_QUEUE_KILL_SWITCH（批0
  建档 enabled 实证；开工前预存红，非本批引入）

## gate0 归属面注记（live 修正 2026-11-08）

首推红腿（run 42408834095 substrate-gate-suite gate0）：误提交的 validation/
目录被 Gate 0 判「无归属条目」——VAL 真源在 missionDir validation/P8/（M9
纪律），仓内镜像仅 evidence/（归属面见 substrate/gates/gate0-exemptions.md
口径）。本批已把 validation/ 从 git 移除（untrack，本地保留），关键件镜像
=本目录四件：VAL-P8-M6-live-finding.md / VAL-P8-M7-adjudication-package.md
（裁定前历史件）/ VAL-P8-M7-adjudication-record.md（裁定记录镜像）/ 本 README。

## M7 收尾轮验证输出（2026-11-08）

- board-sync 套件：122 passed（-2 旧门表枚举锁重写为投影锁 +2，+6 裁定③/②契约）
- 合跑 frontdoor+QG contract/judge：220 passed；naming/infra-watch 契约 118 passed
- actionlint 全仓 clean / ruff check + format --check clean
- live 探针：ruleset 23079535 required=两门；直合步同 jq 表达式 live 返回
  两 context 节点 → 投影 ('quality-gate','substrate-gate-suite') ✓
