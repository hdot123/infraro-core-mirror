# 板面归位·全板分类清单（件 6a）— Project #32

- 抓取时点：2026-11-12 11:14 UTC（GraphQL 分页取全，2 页）
- 板：`infraro-refactor-standard-board`（user 级，owner hdot123）
- project id：`PVT_kwHODy384c4BqfEz`（number 32）
- URL：https://github.com/users/hdot123/projects/32
- **行数口径：items.totalCount = 111，实拉 111 行，hasNextPage=false，已取全**
- 本清单为 6b 批量归位的唯一确认对象；**大哥确认前不执行任何批量写**

---

## 0. 结论速览（TL;DR）

| 维度 | 数值 |
|---|---|
| 总行数（totalCount 对平） | **111** |
| 工单行（ISSUE） | 40 |
| PR 行（PULL_REQUEST） | 71 |
| 刀计划行（#541–#553） | 13 |
| 属刀工单（含已挂样本） | 1（#554→#543） |
| 杂工单行（非属刀、非刀计划） | 26 |
| PR 行（撤行候补） | 71（MERGED 70＋CLOSED 1） |
| 管道基建前置行 | 0（全板无独立前置行） |
| Status 空值行 | 94（84.7%） |
| Status 已设行 | 17 |
| 工单行挂父行数 | 1（#554 已挂 #543 作 sub-issue） |

归位后顶层行数预期：**27** = 刀计划行 13＋杂工单行 14（#554 若大哥裁撤则 26）。PR 行 71 全部撤下（PR 关系走 Linked PRs 面保留，不占板行）。

---

## 1. 口径与关键事实

### 1.1 行数口径

- 本清单行数以 **API `items.totalCount` 实测为准：111**（勘察时点 102 已过时——板在持续生长：#646/#648/#649/#651/#653/#654/#655/#656 等 11-12 当日 PR 均已入板）。
- 差异说明：勘察时点（mission 启动前）102 → 抓取时点 111，增量全部为 PR 行（新 PR 入板），无工单行增量。

### 1.2 工单挂接（sub-issue）现状——勘察口径修正

- 勘察称「刀卡 sub-issues 零起点」；实测：**13 张刀卡 sub-issues 仍全为 0，但 #543 已有 1 个 sub-issue（#554，2026-11-06 立卡时即挂）**——准确口径为「零起点＋1 既有样本」。
- 既有样本证明挂接链路可用：#554（工单）→ parent=#543（刀0.5 计划卡），板面 `Parent issue` 字段同步显示。
- 6b 挂接是零起点批量操作：除 #554 外，属刀工单挂接需从零建立（本板当前无其他属刀工单在板）。

### 1.3 入板来源定位（6b 堵漏前置事实）

| 疑源 | 状态 | 判定 |
|---|---|---|
| `.github/workflows/merge-board.yml` → `scripts/merge_board.sh` `align_board()` | gate 变量 `MERGE_BOARD_ENABLED` **未配置**（repo variables 仅 `BOARD_SYNC_ENABLED`）→ tick 空转 | **停位，非活体**；但 re-enable 即复活，堵漏须一并考虑 |
| 板内建 workflow #7「Auto-add to project」 | GraphQL `enabled=true` | **活体嫌疑主源**：与板上证据吻合（新 PR 自动入板、MERGED 不自动出板） |
| 板内建 workflow #4「Auto-add sub-issues to project」 | GraphQL `enabled=true` | **活体嫌疑次源**：新 sub-issue 自动入板（挂接后会把工单也提为顶层行——与 6b 目标直接冲突） |
| 其余 5 条板内 workflow（#1/#2/#3/#5/#6） | `enabled=false` | 停位 |

- 证据：PR 行最新入板 #656（2026-11-12 合入当日入板）与 `align_board` 的「merged/closed 当 tick 移除」行为矛盾；当前 repo **零 open PR** 但板上 PR 行 71 张全在。`addProjectV2ItemById` 全仓 rg 唯一命中= `scripts/merge_board.sh`（C2 定性 PR #655 同结论）→ 活体 adder 在仓外面（GitHub 原生板 workflow），GraphQL schema 不暴露其 filter 配置（`ProjectV2Workflow.config` 字段不存在，只读限制），从板上行为反推：#7 = PR/issue 入板无出板腿；#4 = sub-issue 提顶层。
- **处置纪律（遵 C2/件 6 约束）**：堵漏施工不在本件执行；两条 enabled workflow **本件不关**——6b 归位施工期间它们若照常加行，会与归位竞态（见 §6.2），是否临时停用由大哥随清单一并裁。

### 1.4 Linked PRs 语义（撤行的安全网）

- 板面 `Linked pull requests` 字段与 `deleteProjectV2Item` 正交：撤板行不删 PR，也不破坏 issue↔PR 关联。PR 归位后仍可见于：对应 issue 的 timeline、`gh pr view`、repo PR 列表。
- 当前 PR 行 71 张中仅 2 张带 closingIssuesReferences（#555→#554、#641→#337）；其余 PR 与 issue 的挂接靠 PR body `task_id=` 口径（非 GitHub 关联），撤行不损失任何关联面。

---

## 2. 分类规则

| 类别 | 定义 | 处置建议 |
|---|---|---|
| 刀计划行 | `[计划]` 前缀刀卡 #541–#553 | **保留顶层**（归位后的板面主序；依赖位=刀序：#541→#542→#543→#544→…→#553，前置在前刀序在后） |
| 属刀工单 | 由某把刀拆出的施工工单 | 挂回对应刀计划行作 sub-issue（出生即挂父行）；如仍占顶层行则撤行 |
| PR 行 | content=PullRequest 的板行 | **撤行，只走 Linked PRs**（PR 关系保留，不占板行） |
| 管道基建前置 | 管道/基建类前置卡（非刀非工单非 PR） | 保留顶层、依赖位排前（前置在前刀序在后） |
| 杂工单（判不了属刀） | 无 `[计划]` 前缀、无父行、标题无刀归属的工单行 | 逐行给建议；判不了属刀的标「待大哥裁」 |

---

## 3. 全板逐行分类表

### 3.A 刀计划行（13 行，保留顶层）

| 行 id（前缀） | # | 标题 | state | Status | sub-issues | 处置 |
|---|---|---|---|---|---|---|
| `PVTI_lAHODy384c4BqfEzzhGmAhs…` | #541 | [计划] 刀0 - M-SPEC 规范底座 | OPEN | 已验收 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmAw0…` | #542 | [计划] 刀0.6 - 前门基建 | OPEN | 已验收 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmBDA…` | #543 | [计划] 刀0.5 - M-SPEC+M-GOV modules.toml 模块映射批 | OPEN | 已验收 | 1 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmBZE…` | #544 | [计划] 刀1 - M-DAR+M-PUB 契约与发布 | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmB2A…` | #545 | [计划] 刀2 - M-GOV+M-TIERS+M-QG 并行三 PR | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmB9M…` | #546 | [计划] 刀3 - M-PREP 审查准备面 | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmCdg…` | #547 | [计划] 刀4 - M-DAR 挂账二期面 | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmCls…` | #548 | [计划] 刀5 - M-PUB 轮询器退役批 | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmDJ0…` | #549 | [计划] 刀6 - M-MERGE+M-CAP 并行两 PR | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmDN4…` | #550 | [计划] 刀7 - M-HEAL+M-FIX 自愈与修复面 | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmDTs…` | #551 | [计划] 刀8 - M-EVO+M-RPACK 自进化与审计包面 | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmDv8…` | #552 | [计划] 刀9 - M-REL+M-OBS+M-HOOK 并行三 PR | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |
| `PVTI_lAHODy384c4BqfEzzhGmD1Q…` | #553 | [计划] 刀10 - 文档收口（16 模块图谱回写） | OPEN | 未派单 | 0 | 保留顶层；刀序依赖位见 §5 |

注：#541/#542/#543 Status=已验收（刀0/刀0.6/刀0.5 三把已落）；#544–#553 Status=未派单（刀1–刀10 待命）。

### 3.B 工单行（40 行中 27 行：属刀 1＋杂 26）

| 行 id（前缀） | # | 标题 | state | Status | 父行 | 类别细分 | 处置建议 |
|---|---|---|---|---|---|---|---|
| `PVTI_lAHODy384c4BqfEzzhGmXaY…` | #554 | [工单] 刀0.5-1 modules.toml 模块映射批施工（M-SPEC T2） | CLOSED | 已派单 | #543 | 属刀工单（样本） | 已挂 #543 作 sub-issue（挂接链路既有样本）；是否撤顶层行待大哥裁（撤行后工单仍可从 #543 的 sub-issues 视图访问） |
| `PVTI_lAHODy384c4BqfEzzhGw2q4…` | #570 | [凭证授权] MERGE_TOKEN 补合并权限或 board-sync 直合步换已实证凭证（R2② live 一跳销账） | CLOSED | 已派单 | （无） | 凭证授权台账 | 保留顶层（R2② 合并权限销账台账）；Status=已派单 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhG3v2c…` | #576 | Branch cleanup tracking | CLOSED | 已派单 | （无） | 分支清理追踪 | 保留顶层（branch-cleanup 常设追踪行） |
| `PVTI_lAHODy384c4BqfEzzhG_YGU…` | #586 | [自愈链] board-sync 直合 403：绿 PR 久不合 ×10（#585 #584 #582 #581 #580 #579 #578 #577 # | CLOSED | （空） | （无） | 自愈链卡 | 保留顶层（C2 定性证据面 #585 系列）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHHqP4…` | #590 | Actions budget alert: 2026-11-02 ~ 2026-11-09 | CLOSED | （空） | （无） | Actions 预算周报 | 保留顶层（自动化周报档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHJNqA…` | #591 | [自愈链] 绿 PR 直合 403 卡点：#589 直合腿合并被拒（补权规格呈批） | CLOSED | （空） | （无） | 自愈链卡 | 保留顶层（C2 定性证据面）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHQlrA…` | #596 | [自愈链] board-sync 事件腿直合失败卡点：PR #595（自动立卡） | CLOSED | （空） | （无） | 自愈链卡 | 保留顶层（C2 定性证据面：#612 同源卡 #595）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHRGBo…` | #598 | [自愈链] board-sync 事件腿直合失败卡点：PR #597（自动立卡） | CLOSED | （空） | （无） | 自愈链卡 | 保留顶层（C2 定性证据面：#639 同源卡 #597）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHUw60…` | #602 | [验活] H1 前门并发三单——2026-11-10（勿删，留痕） | OPEN | （空） | （无） | 验活留痕（勿删） | 保留顶层（H1 前门并发三单验收实证锚点，标题自带勿删） |
| `PVTI_lAHODy384c4BqfEzzhHXFiE…` | #607 | XC readiness probe 2026-11-10 (auto-cleanup) | CLOSED | （空） | （无） | XC 探针（自动清理） | 保留顶层（自动化档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHcIGQ…` | #612 | [自愈链] board-sync 事件腿直合失败卡点：PR #611（自动立卡） | CLOSED | （空） | （无） | 自愈链卡 | 保留顶层（C2 定性对象卡：PR #611 MERGED）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHsEfM…` | #619 | [统一异常承接] Board Sync 失败：Board sync & PR pipeline（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHsEjg…` | #620 | [统一异常承接] CI 失败：ci-ok（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHsEoM…` | #621 | [统一异常承接] CI 失败：quality-gate（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHsEtQ…` | #622 | droid-task 执行失败: xc-livefire-red-01 (github-frontdoor) | CLOSED | （空） | （无） | droid-task 红卡 | 保留顶层（A3 件拒收红 run 实证卡）；与 #632 同指纹重复——双卡保留现状，去重待大哥裁 |
| `PVTI_lAHODy384c4BqfEzzhHsEw0…` | #623 | [统一异常承接] Quality Gate 失败：quality-gate（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHs8Vg…` | #626 | [统一异常承接] Droid Task Executor 失败：Execute droid task（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHuBhU…` | #628 | [统一异常承接] Board Sync 失败：Board sync & PR pipeline（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHuBrs…` | #629 | [统一异常承接] Quality Gate 失败：quality-gate（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHuIzU…` | #630 | [统一异常承接] CI 失败：ci-ok（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHuI5U…` | #631 | [统一异常承接] CI 失败：quality-gate（主线） | CLOSED | （空） | （无） | 统一异常承接 | 保留顶层（运营档案）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhHuI84…` | #632 | droid-task 执行失败: xc-livefire-red-01 (github-frontdoor) | CLOSED | （空） | （无） | droid-task 红卡 | 保留顶层（A3 件拒收红 run 实证卡）；与 #622 同指纹重复——双卡保留现状，去重待大哥裁 |
| `PVTI_lAHODy384c4BqfEzzhHytmc…` | #639 | [自愈链] board-sync 事件腿直合失败卡点：PR #638（自动立卡） | CLOSED | （空） | （无） | 自愈链卡 | 保留顶层（C2 定性对象卡：PR #638 MERGED）；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhH_bd4…` | #645 | [最小拆除] infra-watch 僵尸 dispatch 与 slot-release 退役 kind（清零令活体件） | CLOSED | （空） | （无） | 最小拆除卡（重复双卡） | 与 #647 同文双卡：保留一行即可，撤哪张待大哥裁；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhIAS-M…` | #647 | [最小拆除] infra-watch 僵尸 dispatch 与 slot-release 退役 kind（清零令活体件） | CLOSED | （空） | （无） | 最小拆除卡（重复双卡） | 与 #645 同文双卡：保留一行即可，撤哪张待大哥裁；Status 建议回填「已验收」 |
| `PVTI_lAHODy384c4BqfEzzhIDBDk…` | #650 | 登记：exception-point-inventory 未收录 #648 指纹比对件（普查口径滞后） | OPEN | （空） | （无） | 普查口径滞后登记 | 保留顶层（needs-triage 登记卡，分诊去向待大哥裁） |
| `PVTI_lAHODy384c4BqfEzzhIEEIU…` | #652 | [验活] A2 验签密钥分离——2026-11-12（勿删，留痕） | OPEN | （空） | （无） | 验活留痕（勿删） | 保留顶层（A2 验签密钥分离验收实证锚点，标题自带勿删） |

### 3.C PR 行（71 行，处置一致＝撤行只走 Linked PRs）

全部 71 行处置相同：**撤下板面（6b `deleteProjectV2Item`），PR 本体与关联不动**。下表逐行列出供对账：

| 行 id（前缀） | PR # | state | 标题 | 处置 |
|---|---|---|---|---|
| `PVTI_lAHODy384c4BqfEzzhGmiPQ…` | #555 | MERGED | feat(spec): 新增 docs/specs/modules.toml 模块映射与契约测试（task_id=gh-554-6688455660） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGtGCM…` | #557 | MERGED | feat(board): R1+R2 board-sync workflow——状态滚动+PR 承接三件（TDD） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGtPqA…` | #559 | MERGED | fix(board): R1 腿板 token 换 BOARD_TOKEN——DISPATCH_TOKEN 无 project scope | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGt6MI…` | #561 | MERGED | fix(board): R2 gh pr 调用显式 --repo + R2③ 作者同名会签过滤 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGudE4…` | #562 | MERGED | docs(board): R1 腿 token 注释口径修正——BOARD_TOKEN（#559 换源注释未跟） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGun88…` | #563 | MERGED | docs(board): 头部定位注释补 R2② 凭证口径与 R2③ 作者过滤行为 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGuyPQ…` | #564 | MERGED | docs(board): 权限面注释补 MERGE_TOKEN 实证锚——BOARD_TOKEN 三轮 403 对照 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGu30g…` | #565 | MERGED | fix(board): R2② 收敛为三门绿直合——enable auto-merge 三 token 四轮 403 不可达实证 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGvRB8…` | #566 | MERGED | docs(merge-board): PAT scope 注释换 BOARD_TOKEN 口径（#559 换源未跟面） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGw1kA…` | #569 | MERGED | docs(board): R2② 权限注释 --auto 旧表述换 squash 直合定版口径（rm-r4-liveroll） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhGx1NE…` | #571 | MERGED | fix(board-sync): P7 代码面主批——直合/重跑判定单源收敛+兜底 tick+护栏 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG1O_s…` | #572 | MERGED | fix(workflow): P8 批1 执行链六件——H1/M1/M2/M3/M5/M24 执行链加固 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG2G90…` | #573 | MERGED | P8 批2 合并与放行标准四件——H3/M6/M8/M9（M7 呈裁另报） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG20Ag…` | #574 | MERGED | feat(board-sync): P8-M7 放行标准裁定落地——单源=ruleset+口径注记+旁路红留痕 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG3kCI…` | #575 | MERGED | feat(workflows): P8 批3 系统面锁三件——T1 文件锁全覆盖/T3 残余清零/T5 fail-open 收敛 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG39UY…` | #577 | MERGED | feat(workflows): P8 批4 定谳与刀位清单——M15/M17/M4 标注/KNIFE-QUEUE | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG4Rqk…` | #578 | MERGED | fix(board-sync): R2① rerun 步取数面守卫——刹车取数垃圾不进 json 解析+成功 run 双层闸 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG40Bo…` | #579 | MERGED | fix(executor): P8-M2 铸造腿 env 死线修复——Release 步 DISPATCH_TOKEN 在位+铸造 fail-closed（ | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG5fus…` | #580 | MERGED | fix(board-sync): P7 板面批 M4——FD 溯源闸永不自动翻已收口（parse 单源改） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG6VGA…` | #581 | MERGED | feat(board-sync): P9 自愈链——绿 PR 久不合检测+403 卡点单自动立/更（VAL-P9-HEAL/LIVE） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG7Z0c…` | #582 | MERGED | docs(evidence): P9 面四 PAT/token 资产三层盘点与收敛方案呈裁材料镜像（VAL-P9-PATPLAN） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG8Be0…` | #583 | MERGED | feat(board-sync): P9 销账轮——MERGE_TOKEN 直合分面+BEHIND 补链+引导销账腿（VAL-P9-LIVE ⑥⑦） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG9W0U…` | #584 | MERGED | fix(board-sync): P7-M3 rerun 计数读写面错配——读面改 native attempt 单源（上限语义恢复） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhG-Em0…` | #585 | MERGED | docs(evidence): P9 面二 母版#31 照 #32 现版升级对照镜像——字段/视图/排序全套对齐+无菌维持（VAL-P9-MASTER） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHBH4k…` | #587 | MERGED | docs(evidence): P9 销账轮终帧镜像（VAL-P9-LIVE §8） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHDyGA…` | #588 | MERGED | feat(ci): 17 目标 job 落地工作区/内存计量步（report-workdir-size） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHGNpM…` | #589 | MERGED | docs(evidence): 刀0.5 验收 VAL-K05-101——四断言逐条结论＋证据指针（#543 补验收） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHKcEQ…` | #592 | CLOSED | [探针] 直合腿 403 复现验证（勿合，实验完关闭） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHLIYw…` | #593 | MERGED | docs(evidence): 直合腿 403 定性报告——三问落字＋定谳（BS403-CHAR） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHN_SU…` | #594 | MERGED | fix(board-sync): 直合腿 403 根治——根因修＋四件必做（重试/回退全程化 fail-closed/兜底必达/立卡计数） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHQdWM…` | #595 | MERGED | [探针] BS403 m3 活证二：修复后事件腿合入验证（docs-only，实验完收尾） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHQ-Yc…` | #597 | MERGED | fix(board-sync): R2 读面凭证勘误——还原 GITHUB_TOKEN＋写面 MERGE_TOKEN 显式单源（BS403 m3 探针实证） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHSS0k…` | #599 | MERGED | docs(evidence): 直合腿 403 根治硬验收 VAL——四条验收＋三活证逐帧证据（VAL-BS403-101） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHTpIk…` | #600 | MERGED | docs(evidence): 刀0.5 板面翻转证据与回执——#543 终态镜像（VAL-K05-101 收尾） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHUAQE…` | #601 | MERGED | docs(evidence): 刀0.5 板面回执 §4 调用计数勘误——恰 5 次（3 query＋2 mutation） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHUy8g…` | #603 | MERGED | docs(evidence): H1 三单验活 1/3 留痕 probe-1（#602） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHUy-8…` | #604 | MERGED | docs(evidence): H1 三单验活 3/3 留痕 probe-3.md（#602） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHUy_8…` | #605 | MERGED | docs(evidence): H1 三单验活 2/3 留痕 probe-2.md (gh-602-6752100198) | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHVHSU…` | #606 | MERGED | docs(evidence): H1 验活回执——对象在＋三单全链零丢失（VAL-H1-101） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHXVsA…` | #608 | MERGED | docs(m1): 异常点位清单落仓——workflow 失败点位普查＋必入①-⑤定级＋呈裁三项 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHYlJ0…` | #609 | MERGED | feat(m2): exception_catcher 纯函数模块——指纹/卡内容/台账/恢复/升级/噪声过滤＋清单勘误 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHaeuc…` | #610 | MERGED | feat(m2): droid-task 失败承接并轨单一事实源＋标签合规（VAL-M2-009/010） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHb7l0…` | #611 | MERGED | fix(m2): 升级机制生产接线收口——四子缺陷＋三 ride-along（VAL-M3-004） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHeuRw…` | #613 | MERGED | fix(m2): 审计面 existing_issue 补 labels 供给——已升级卡审计轮不再重复 @ | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHhY2g…` | #614 | MERGED | docs(redfix): 退役全表三家验尸＋根因报告＋B/C 机制补缺落仓（VAL-RED-001） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHkQKU…` | #615 | MERGED | docs(redfix2): 腾讯 SCF 补验落仓——双源归因＋dispatcher 停发＋T13 销格＋工序两修订 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHl9yU…` | #616 | MERGED | docs(redfix): 任务 1-3 收口——订阅面点名全表＋登记册增补＋观察窗证据关窗口径 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHqtU4…` | #617 | MERGED | docs(redfix): 腾讯派发腿退役回执——双函数删＋COS 触发拆＋三条悬浮 hook 删＋棒子堆销账 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHrlZM…` | #618 | MERGED | docs(m3): 实弹收证落仓——INFRA-1619 标本链四环活体＋对账过滤面＋绿流管线（零造红轮） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHsVfI…` | #624 | MERGED | refactor(tests): 抽取工作流契约测试共享加载器，消除 _load_workflow 重复块（INFRA-1396） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHsuls…` | #625 | MERGED | fix(catcher): 开放卡清单 jq 多字节谓词缺陷修复——审计面 Python 面过滤（m3 实弹发现） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHtz_8…` | #627 | MERGED | fix(catcher): 恢复审计事件补 task 上下文＋绿判主线过滤——live 轮缺陷③（m3 实弹发现） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHuNFI…` | #633 | MERGED | fix(catcher): 对账红面活跃性守卫＋双闸静默收口——live 轮缺陷④（m3 实弹发现） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHunlM…` | #634 | MERGED | docs(m3): live 轮主档收口——四断言全 passed 对账＋缺陷④轮补记＋终态绿证 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHvYjE…` | #635 | MERGED | docs(m3): 施工管线核证收口——14 PR 全量现行腿＋十 job 绿＋守卫复跑（VAL-PIPE-001/002） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHv-Lg…` | #636 | MERGED | docs(m3): 跨区流收口——标本链五环复核＋自然承接双腿＋绿流抽样（VAL-X-001/002/003） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHw7oo…` | #637 | MERGED | fix(redfix-m3): receiver 快照密钥真掩码＋登记册暴露口径如实改写（m3 scrutiny round1 blocking 修复） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhHyk0I…` | #638 | MERGED | docs(xc): 首页补异常承接章节——统一承接件终态收口（mission 4116e647 README gate） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhH0YP8…` | #640 | MERGED | docs(closeout): 收档清理单仓侧落档——登记册裁定销项＋口径勘误＋卫生卡收敛档 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhH0q9c…` | #641 | MERGED | test: 锁定工作流契约加载器去重，防止 _get_triggers 重复块回归（INFRA-1397） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhH3Q00…` | #642 | MERGED | ci(retire): 拆除 CI 死通知腿＋release-announce 死推送腿（frontdoor-notify-leg） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhH3i7g…` | #643 | MERGED | docs(errata): 扫描报告 workflow 计数勘误（29→28 tracked） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhH4oyw…` | #644 | MERGED | docs(closeout): 收档包 v1 首次执行样例——清理单收口三件齐（回执＋普查＋逐项去向＋双向对平） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhH_daU…` | #646 | MERGED | test: 收敛 publish_findings 测试中复制粘贴的 capture_run（INFRA-1460） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhIB3Mk…` | #648 | MERGED | feat(d5): runner 镜像指纹比对件上线——钉版 vs registry :latest 每 6h 对账 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhICxUs…` | #649 | MERGED | ci(retire): 拆除 infra-watch 巡查件（#647 件2/A3，清零令活体件） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhIDhRQ…` | #651 | MERGED | feat(a2): 执行器验签密钥分离——DISPATCH_STAMP_KEY 上线，DISPATCH_TOKEN 退回纯传输 | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhIEFsk…` | #653 | MERGED | docs(evidence): A2 验签密钥分离正常链路验活留痕（gh-652-6817366983） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhIEQg8…` | #654 | MERGED | docs(a2): 验签密钥分离验收实证汇编落仓（件3 收口面） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhIGs0w…` | #655 | MERGED | docs(c2): board-sync 事件腿直合失败定性报告——#612/#639 双帧定谳＋T2 判定（件4） | 撤行，只走 Linked PRs |
| `PVTI_lAHODy384c4BqfEzzhIHEA4…` | #656 | MERGED | docs(a0): 收档规矩 v1 真身落仓 library/（刀前修复·件5） | 撤行，只走 Linked PRs |

### 3.D 管道基建前置行（0 行）

全板 111 行中**无独立管道/基建前置行**（既非刀计划、非工单、非 PR 的行不存在）。6b 依赖位排序因此只涉及刀计划行本身的刀序（前置=前刀，在后=后刀）。

---

## 4. 待大哥裁清单（5 项）

| # | 事项 | 影响 |
|---|---|---|
| 1 | 板内建 workflow #7「Auto-add to project」与 #4「Auto-add sub-issues to project」（均 enabled）是否随 6b 临时停用/改配置 | 不停则 6b 施工期间新 PR/sub-issue 会继续自动入板，与归位竞态；停了则在堵漏方案落地前失去自动入板面 |
| 2 | #554（已挂 #543 的属刀工单）顶层行是否撤 | 撤=归位后顶层 26 行；不撤=27 行（工单仍占一行） |
| 3 | #645/#647 同文双卡保留哪张 | 纯去重问题；两行内容一致 |
| 4 | #622/#632 同指纹红 run 双卡是否去重 | 同上；两卡 state 均 CLOSED |
| 5 | 杂工单 26 行的 Status 空值是否按本清单建议统一回填「已验收」 | 只影响板面进度观感；不影响归位结构 |

---

## 5. 归位后顶层目标序（依赖位：前置在前、刀序在后）

```
（杂工单区——顺序不敏感，可按现状）
  #570 #576 #586 #590 #591 #596 #598 #602 #607 #612 #619..#632(9张) #639 #645|647 #650 #652
（刀计划区——严格刀序）
  #541 刀0 → #542 刀0.6 → #543 刀0.5 → #544 刀1 → #545 刀2 → #546 刀3 → #547 刀4
  → #548 刀5 → #549 刀6 → #550 刀7 → #551 刀8 → #552 刀9 → #553 刀10
```

预期顶层行数：27（若裁撤 #554 与双卡去重则 25）。PR 行 0。

---

## 6. 6b 执行面备忘（确认后由 board-bulk-relocate 承接）

### 6.1 操作清单

1. PR 行 71 张：逐行 `deleteProjectV2Item`（mutation 记录留痕；PR 本体零动作）。
2. 属刀工单挂接：当前仅 #554 已挂（#543 sub-issues=1）；如大哥裁定还有属刀工单（本清单判 0 张待挂），按 parent set mutation 出生即挂。
3. Status 回填（若大哥批准 §4.5）：17 行已有值不动；77 行工单/杂卡回填；PR 行撤行不回填。
4. Sub-issues progress 字段随挂接自动演化（GitHub 原生 roll-up），无需手写；对平时以刀卡 sub-issues totalCount 与仓内 issue 实况为准。
5. 复验：重拉全板对平 totalCount；顶层只剩刀计划行＋杂工单行；任选一刀（建议 #543，唯一有 sub-issue 的刀）展开 sub-issues 与板面对平存档。

### 6.2 竞态风险

- 板内建 workflow #7/#4 若不停用，6b 施工期间新入 PR/新挂 sub-issue 会在板尾自动加行，复验时顶层行数会浮动；建议大哥裁定随 6b 一并临时停用（§4.1）。
- 归位施工期间若有 PR 合入，其板行已并入撤行清单的以重拉结果为准（幂等：撤行以「撤行时仍为 PR 行」为判据）。

---

## 7. 复验对账锚点（6b 完成后逐项核）

| 锚点 | 归位前（本清单实测） | 归位后预期 |
|---|---|---|
| items.totalCount | 111 | 26–27（看 §4 裁决）+ 施工窗新行 |
| ISSUE 行 | 40 | 14（13 刀卡＋#554 视裁决） |
| PR 行 | 71 | 0 |
| Status 空值行 | 94 | 0（若回填批准）或维持杂卡现状 |
| 刀卡 sub-issues | 全 0（#543=1 除外） | 属刀工单全部挂上 |
| 母版 #31 | 不动 | 不动（权威链=#32 现版→修订母版，本 mission 不修母版） |

---

## 8. 确认闸门声明

- 本清单落档后即请示大哥确认；**未经确认不执行任何批量写**（无 deleteProjectV2Item / updateProjectV2ItemFieldValue / parent set 调用）。
- 确认口径传送路径：大哥 → orchestrator → 6b worker（执行日志记录时间/来源/范围）。
- 勘察口径差异已在 §1.1 落字：102 → 111，以 111 为准。
