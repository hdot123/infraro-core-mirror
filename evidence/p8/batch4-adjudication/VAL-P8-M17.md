# VAL-P8-M17 · 发布门定谳（production environment protection rules）

**病单锚（真源 §中 M17）**：release-announce 称 production environment 有 required reviewer；release-please 的 2026-10-19 勘误称实测无 required reviewer。必有一假；若勘误版为真，则有 tag 推送权者推 tag 即自动上 PyPI、无人审。定谳需仓设置面一手核（原列「未核清单」首项）。

## 一手核（gh api，2026-11-08 本批实测）

```
gh api repos/hdot123/infraro-core/environments/production
```

```json
{
  "id": 22271025558,
  "name": "production",
  "created_at": "2026-09-19T02:20:00Z",
  "updated_at": "2026-09-19T02:20:00Z",
  "can_admins_bypass": true,
  "protection_rules": [{ "id": 66053561, "node_id": "GA_kwDOUYF4Zs4D7-W5", "type": "branch_policy" }],
  "deployment_branch_policy": { "protected_branches": false, "custom_branch_policies": true }
}
```

```
gh api repos/hdot123/infraro-core/environments/production/deployment-branch-policies
→ total_count: 2 = [branch "main", tag "v*"]
```

## 定谳结论

**release-please F-04 勘误侧为真；release-announce 注释侧为假。**

- `protection_rules` 仅一条且 `type: branch_policy`——无 required reviewer、无 wait timer；`reviewers` 字段不存在（API 响应无 reviewers 键）。
- `created_at == updated_at`（2026-09-19T02:20:00Z）：environment 创建以来保护面**零变更**，不存在「曾有审批门后被删」的可能——F-04 勘误（2026-10-19）与今天的一手核同真。
- `can_admins_bypass: true`（即便未来加 reviewer，admins 可绕）。
- deployment_branch_policy custom 两条 = branch main + tag v*——与三份 workflow 注释里的「部署分支策略」表述一致（这部分从来没假）。

**风险形态（病单原述成立）**：有 tag 推送权者推 `v*` tag → publish-pypi OIDC 直上 PyPI + release-announce 直发广播，全链零人工审批。当前唯一门 = main 分支 ruleset required 门（管 PR 合入面，不管 tag 推送面）。

## 修正落面（append-only 勘误）

`release-announce.yml` announce job environment 注释段追加勘误（原文四行逐字保留）：

> P8-M17 勘误（2026-11-08，append-only——上段原文保留，系失实记载）：仓设置面一手核（gh api repos/…/environments/production）实测该 environment 无 required reviewer、无 wait timer，protection_rules 仅 branch_policy（custom: branch main + tag v*），且 created_at == updated_at（2026-09-19 建后未变）——release-please F-04 勘误侧为真，本文件原「审批门（required reviewer hdot123）」表述失实。发布门缺位（tag 推送即自动发布/公告、无人审）已呈大哥裁定是否补门。

`release-please.yml`（真侧）零改动；`publish-pypi.yml` environment 注释（「发版链路走 production environment 审批门形态（现仅 branch_policy…）」）本就与实测一致，零改动。

## 契约

`tests/test_publish_pypi_token_hygiene.py::TestP8M17AnnounceErratum`（3 断言）：勘误段在位（P8-M17 落款 + required reviewer + branch_policy 一手核记载）、原文「required reviewer hdot123」保留（append-only 不抹史）、真侧（release-please F-04 勘误段）不被本批改动。

## 呈大哥裁（材料包：发布门缺位是否补门）

**事实面**：tag 推送 → 自动上 PyPI + 自动广播，无人审（上述一手核）。发布凭证为 OIDC 短票零长期密钥（病单过关项属实），publisher 绑定 repo+workflow+environment 三字段——伪造源只能是本仓本文件改版后的 tag run。

**选项**（供裁，本批零预写结论）：
- A. 不补门，维持现状——依据：发布内容 = release-please 自动聚合的 main 已合内容，推 tag 权与合 main 权同源（ruleset 已管合入面），补门收益有限；发布失败有人工 workflow_dispatch 重试口。
- B. production environment 加 required reviewer（gh api 或设置页一手操作，属于环境面非代码面）——依据：发布是外向动作（PyPI 公开、广播端点），与「外向写必过人」的仓内纪律对齐；代价：每次发版多一步人工批准，紧急补丁发版慢一拍。
- C. 折中：仅 workflow_dispatch 手动发布保留（tag 自动腿停）——改动最小但把发布时点权交回人工，与 release-please 自动发版编排（schedule 2 次/天）冲突。

**裁定后回填位**：本节留空等真裁定；裁定记录（问答原文+时间戳+tool_use_id）落本目录后补填，代码面（如选 B/C）另起小批。

Evidence 镜像：仓内 `evidence/p8/batch4-adjudication/VAL-P8-M17.md`（含 gh api 原文快照）。
