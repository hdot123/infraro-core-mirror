# 刀0.5 板面翻转与回执（board-flip）——#543 行终态镜像与收尾回执

- **执行日期**：2026-11-10（UTC 时戳以 GraphQL 回读为准）
- **执行者**：acceptance-worker（k05-m2，feature `knife05-board-flip-receipt`）
- **依据**：`VAL-K05-101.md` §1 总评结论＝**通过**（四断言全部「通过」，无「有条件通过」、无「不通过」）→ 按结论分支规则执行**通过分支**
- **分支判据**：通过 ⇔ Status=已验收（选项 `771420f5`）＋ Formal Dispatch=已收口（选项 `0d620e37`），翻转顺序**先 Status 后 FD**，逐次 GraphQL 回读复核
- **板面真值表**（mutation 输入全用 ID，值面仅回读显示）：板 #32 `PVT_kwHODy384c4BqfEz`；#543 行 item `PVTI_lAHODy384c4BqfEzzhGmBDA`；Status 字段 `PVTSSF_lAHODy384c4BqfEzzho2ATQ`（待验收 `93ab7513`／已验收 `771420f5`）；Formal Dispatch 字段 `PVTSSF_lAHODy384c4BqfEzzho2AVg`（已派 `65230d9e`／已收口 `0d620e37`）

---

## §1 翻转前快照（before，只读回查）

**命令**：`gh api graphql` 只读 query（板 #32 items → #543 行 fieldValues），回读原文逐字：

```json
{"content":{"number":543},"fieldValues":{"nodes":[{},{},{"field":{"id":"PVTSSF_lAHODy384c4BqfEzzho2ATQ","name":"Status"},"name":"待验收"},{"field":{"id":"PVTSSF_lAHODy384c4BqfEzzho2AVQ","name":"Priority"},"name":"P0"},{"field":{"id":"PVTSSF_lAHODy384c4BqfEzzho2AVY","name":"Execution Line"},"name":"developer"},{"field":{"id":"PVTSSF_lAHODy384c4BqfEzzho2AVc","name":"Gate"},"name":"机器闸"},{"field":{"id":"PVTSSF_lAHODy384c4BqfEzzho2AVg","name":"Formal Dispatch"},"name":"已派"},{"field":{"id":"PVTSSF_lAHODy384c4BqfEzzho2AVo","name":"类别"},"name":"计划"},{},{}]},"id":"PVTI_lAHODy384c4BqfEzzhGmBDA","updatedAt":"2026-11-08T11:20:03Z"}
```

要点：Status=**待验收**、Formal Dispatch=**已派**，与真值表「开工时现值」一致；行级 `updatedAt=2026-11-08T11:20:03Z` 覆盖直合腿 403 根治单（单 B）全程窗口——板面在单 B 施工期间未被触碰（VAL-BS403-CROSS-01 旁证锚）。

## §2 before/after 对照表

| 字段 | fieldId | 翻转前 | 翻转后 | optionId（mutation 值） |
|------|---------|--------|--------|------------------------|
| Status | `PVTSSF_lAHODy384c4BqfEzzho2ATQ` | 待验收 | **已验收** | `771420f5` |
| Formal Dispatch | `PVTSSF_lAHODy384c4BqfEzzho2AVg` | 已派 | **已收口** | `0d620e37` |
| Priority | — | P0 | P0（不动） | — |
| Execution Line | — | developer | developer（不动） | — |
| Gate | — | 机器闸 | 机器闸（不动） | — |
| 类别 | — | 计划 | 计划（不动） | — |

#543 行其余字段（Priority/Execution Line/Gate/类别）零改动，符合「仅 Status/FD 两字段」红线。

## §3 mutation 调用与响应（逐字）

**mutation ①（Status→已验收，先行）**：

```
mutation {
  updateProjectV2ItemFieldValue(input: {
    projectId: "PVT_kwHODy384c4BqfEz",
    itemId: "PVTI_lAHODy384c4BqfEzzhGmBDA",
    fieldId: "PVTSSF_lAHODy384c4BqfEzzho2ATQ",
    value: { singleSelectOptionId: "771420f5" }
  }) { projectV2Item { id updatedAt } }
}
```

响应（逐字）：

```json
{"data":{"updateProjectV2ItemFieldValue":{"projectV2Item":{"id":"PVTI_lAHODy384c4BqfEzzhGmBDA","updatedAt":"2026-11-09T20:19:28Z"}}}}
```

**mutation ① 后回读**（复核）：Status=**已验收**；Formal Dispatch 仍=**已派**（顺序正确，FD 未被连带误动）。

**mutation ②（FD→已收口，后行）**：

```
mutation {
  updateProjectV2ItemFieldValue(input: {
    projectId: "PVT_kwHODy384c4BqfEz",
    itemId: "PVTI_lAHODy384c4BqfEzzhGmBDA",
    fieldId: "PVTSSF_lAHODy384c4BqfEzzho2AVg",
    value: { singleSelectOptionId: "0d620e37" }
  }) { projectV2Item { id updatedAt } }
}
```

响应（逐字）：

```json
{"data":{"updateProjectV2ItemFieldValue":{"projectV2Item":{"id":"PVTI_lAHODy384c4BqfEzzhGmBDA","updatedAt":"2026-11-09T20:19:43Z"}}}}
```

**mutation ② 后回读**（复核）：Formal Dispatch=**已收口**；Status 保持=**已验收**。终读 `updatedAt=2026-11-09T20:19:43Z`。

## §4 GraphQL 调用清单（可审计）

本次板面动作全部 GraphQL 调用（恰 5 次＝3 只读 query＋2 mutation，`gh api graphql`，凭 gh CLI 认证）：

| # | 类型 | 对象 | 用途 |
|---|------|------|------|
| 1 | query | 板 #32 → #543 行 | 翻转前快照（只读） |
| 2 | mutation | #543 行 Status 字段 | Status→已验收（`771420f5`） |
| 3 | query | 板 #32 → #543 行 | mutation ① 后回读复核 |
| 4 | mutation | #543 行 Formal Dispatch 字段 | FD→已收口（`0d620e37`） |
| 5 | query | 板 #32 → #543 行 | 翻转后终值回读快照 |

mutation **恰 2 次**，input 均仅 projectId/itemId/fieldId/singleSelectOptionId 四元——全部落在 #543 行的 Status/FD 两个单选字段，零配置面动作（无字段创建/删除/视图/workflow mutation），母版 #31（`PVT_kwHODy384c4BqfAx`）零调用。

## §5 红线保全记录

- **板面只动数据面**：仅 #543 行仅 Status/FD 两字段，恰 2 次 mutation（§4 清单逐字在案）；无任何字段/视图/workflow 配置 mutation。
- **母版零触碰**：板 #31（`PVT_kwHODy384c4BqfAx`）全程零 GraphQL 调用。
- **验收对象零改动**：`docs/specs/modules.toml`、`tests/test_modules_toml_contract.py`、`src/`、`scripts/`、`.github/` 全程只读；本 PR diff 仅本目录新文件 `board-flip.md`。
- **载荷净化**：mutation 输入全用 ID（projectId/itemId/fieldId/optionId），无 token 值、无 `/Users/` 绝对路径。

## §6 修正单登记

**不适用**——VAL-K05-101 取证全程未发现映射错误（VAL §9：「验收中未发现映射错误，无需开修正单」），本次翻转环节亦零异常，无 `[工单]` issue 开立。

---

## §7 回执（四要素）

**① 四断言结论＋总评**（引 `VAL-K05-101.md` §1）：断言①在册齐全——**通过**（16/16/16 三源逐名集合相等，零漏登零孤儿）；断言②锚可解析——**通过**（20 锚双路核，`TestAnchorLint` 3 passed＋独立一行式 `ALL 20 ANCHORS OK`）；断言③契约全绿——**通过**（本地 26 passed＋CI run `42552424937` headSha 与基线 `d39ae95` 精确对应＋PR #555 MERGED）；断言④下游可用——**通过**（consumer_keys 两键逐项相符且被契约锁，10 例聚焦全绿，零不一致）。**总评结论＝通过**。

**② VAL PR 号＋mergeCommit**：PR **#589**，state=**MERGED**，mergeCommit **`cefa35e49cc81dd8d6f165f9beff28ecc9e3db17`**，mergedAt 2026-11-09T09:35:42Z（P9 销账腿自合：schedule tick run 42594577842，零人工，VAL-BS403-005 改道注记见单 B VAL）。

**③ 板面终态**（回读值）：#543 行（板 #32）**Status=已验收 ＋ Formal Dispatch=已收口**——先 Status 后 FD 两次 mutation 全部成功，逐次回读复核在案（§3）；无待回填登记（mutation 通道全程可用，零失败帧）。

**④ 修正单链接**：**不适用**（四断言取证与翻转全程零映射错误，未开任何 `[工单]` issue，见 §6）。

**停待大哥确认**
