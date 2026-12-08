# VAL-P7-M8 · #554 板面在场性三路定谳（2026-11-08 落）

**病单 M8 原文（真源 missionDir tmp/p7-sicklist-fulltext.md）**：
「#554 板面在场性：回执与板面当场冲突——R6 回执称 #554『projectItems 直查在场』并给出 item ID；板面实查（17:30，无过滤 Table，23 项逐项点名）无 #554 行，#543 下仍显示『1 sub-issue not in this project』。两方必有一错，或在场形态与 Table 呈现不一致。」

## 三路取证（2026-11-08 实测原始输出）

### ① GraphQL issue.projectItems 直查

```json
{"data":{"repository":{"issue":{"number":554,"state":"CLOSED","projectItems":{"nodes":[
  {"id":"PVTI_lAHODy384c4BqfEzzhGmXaY","project":{"id":"PVT_kwHODy384c4BqfEz",
   "title":"infraro-refactor-standard-board"},"createdAt":"2026-11-06T15:22:11Z",
   "isArchived":false}]}}}}}
```

直查**在场**：item PVTI_lAHODy384c4BqfEzzhGmXaY，活跃（isArchived=false），重构板。

### ② project.items 枚举（first:100 全页，totalCount=33）

- 枚举页中 target id `PVTI_lAHODy384c4BqfEzzhGmXaY`：**不在**（`target-id-in-enum=False`）
- content=#554 的行：**不在**（`content-554-in-enum=False`）
- ISSUUE 型 15 行逐号：#541-#543（含 #543 item PVTI...GmBDA）、#544-#553、#570、#576——病单板面实查（17:30 逐项点名）与枚举页**同形**（Table 不显 #554 行）
- 原始输出：本目录 m8-enum.json / m8-issue-direct.json（evidence/p7/ 有镜像）

### ③ 事件线（REST issues/554/events）

```json
{"actor":"github-project-automation[bot]","created_at":"2026-11-06T15:22:12Z",
 "event":"added_to_project_v2","project_item_id":null}
```

auto-add 入板事件**在场**：工单开出 3 秒内由板内工作流自动入板（与 user-testing 复测裁定一致：AddedToProjectV2Event 15:22:12Z，板项 createdAt 15:22:11Z 同 creator）。

## 定谳

**#554 在场**（①③两路互证：直查节点活跃 + auto-add 事件落账）；`project.items` 枚举页（first:100）**漏列该行** = **API 呈现异常**（枚举分页 omission），非入板失败、非已删——病单「Table 不显」症状与枚举 omission 同根。**枚举面不可作唯一判据**（user-testing 阶段同结论，两度复现）。

## 处置：记档（API 呈现异常，不做板面修平）

- 修平（补入板）不适用：item 本就在板（直查活跃），任何「补入板」动作反而是重复入板。
- 记档内容：`project.items` first:100 分页对 #554 item 的 omission 是 GitHub Projects GraphQL 呈现面缺陷；消费方（board-sync R1 腿等）必须用 `issue.projectItems` 直查或 node(id) 直查定位 item，禁用枚举面作存在性判据——该纪律已由现行代码遵循（board-sync.yml R1 腿 `ISSUE_SHELL_QUERY` 走 `issue(number).projectItems` 直查，2026-11-08 核锚）。
- 复核路径：`gh api graphql` node(id=PVTI_lAHODy384c4BqfEzzhGmXaY) 直查 + `gh api repos/hdot123/infraro-core/issues/554/events`。

## 断言对照（VAL-P7-M8）

- [x] 三路取证齐：①直查 ②枚举 ③事件线（原始输出留档）
- [x] 定谳结论落 VAL（在场=API 呈现异常分支；病单两分支之一）
- [x] 据定谳处置在案（记档 + 枚举面纪律锚定现行代码遵循）
