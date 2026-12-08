# 行内发帖与线程 resolve 的 token 权限核查（post-merge-fixes 前置复核）

核查时间：2026-10-31（post-merge-fixes worker，只读核查 + 实弹日志比对）
仓库：hdot123/infraro-core，基线 main @ 861f5be（#505 强合后）

## 结论（先答任务最高优先项）

**聚合发布 job 的 `pull-requests: write` 权限面自 round-4 起从未丢失**——逐提交回溯（26b0055 / ad53c5c / eb9f91e / 29fbb33 / 64d3b53 / 861f5be，覆盖 2026-10-25 至切换当日全部版本），`droid-review.yml` 聚合 job 的 permissions 块四键齐全且无变化：

```yaml
permissions:
  contents: read        # checkout (BASE) — Publish findings 跑 BASE 树内脚本
  pull-requests: write  # publish findings as PR comment via gh api
  issues: write         # gh api may post to issues
  actions: write        # download-artifact (read+write scope)
```

发帖载体（`src/infra_core/engine/droid_review/publish_findings.py` 的 `post_inline_comment`）走 `gh api repos/{repo}/pulls/{pr}/comments --method POST`，线程 resolve（`auto-resolve-threads` job）走 `DROID_REVIEW_RESOLVE_PAT` 专用 PAT——两条通道的权限供给在案且未被任何合并动过。

## 实弹日志核查（run 41187086756，PR #511，2026-10-31T09:03Z）

新管线接管后首个真实 PR（#511）的 droid-review 运行：

| job | 结论 |
|---|---|
| preflight | success |
| lead / authorization-gate | success |
| lead / setup | success |
| **lead / pass-1** | **failure（prepare 步 fail-closed）** |
| lead / pass-2 | skipped |
| droid-review（聚合） | failure（上游失败解释性红，H1 设计行为） |
| auto-resolve-threads | skipped |

失败日志（--log-failed）：

```
##[error]prepare_lead: BASE_SHA/HEAD_SHA/MERGE_BASE missing — fail-closed
##[error]Process completed with exit code 1.
```

**根因两个，与 token 权限均无关：**

1. **override-record #2**：prepare_lead.sh token 守卫是 OR 形态——CI 只注入 `GH_TOKEN`（`GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`），`GITHUB_TOKEN` 未设 → 合法单 token 环境被判缺失。但注意：该分支只影响「进不进采集段」，run 真正死在下一行——
2. **备料步 MERGE_BASE 从未 export**：workflow 的 Prepare lead inputs 步把 `MERGE_BASE` 写 `GITHUB_ENV`（只对后续 step 生效）后调用 `bash engine/.../prepare_lead.sh`——**同 step 进程读不到**，prepare 在 MERGE_BASE 硬校验处 fail-closed。PR 上下文（BASE_SHA/HEAD_SHA）经 step env 注入正常在位。

即：**新管线对每个 PR 都死在备料步，根本没走到发帖/收线程阶段**——「发不出行内评论/收不了线程」的直接原因是审查腿自身 fail-closed，不是发布腿权限。两项均已修（AND 守卫 + `export MERGE_BASE`，见 override-record.md 修复批处置）。

## round 4-11 行内静默的历史根因（修订）

任务背景所述「行内发帖 token 权限回归（GITHUB_TOKEN 需 pull-requests:write）」不成立：

- PR #505 审查期间（round 1-11）发帖由**旧分片管线**执行，其聚合 job 权限面同样完整（逐提交核验如上）；
- round 4 起行内静默的机制面：round-4 起聚合轮处于 round-cap/rerun lottery 语义（FULL rerun 重置 artifact 池、`--failed` rerun 池化陈旧 findings）+ 行内发帖通道在 round-capped 分支被显式跳过（publish_findings.py `round_capped` → 只发终局汇总）——round-11 的 12 条 final blocking 全部走的是终局汇总（comment id 6540984845），这是 round-cap 设计行为，不是权限故障；
- 线程 resolve 通道：auto-resolve-threads 用独立 PAT（DROID_REVIEW_RESOLVE_PAT），与 GITHUB_TOKEN 权限面无关；强合前 71 条线程已由会话侧 GraphQL 手术全部 resolve（见 override-record 执行时间线）。

## 留档意义

1. 把「行内发帖失败」归因到 token 权限会引导出错误的修复（给 GITHUB_TOKEN 加 pull-requests:write 之类），而真实缺口在审查腿备料段（本批已修）。修复方向必须对准实弹日志。
2. 新管线备料段修复后的首个验证 PR（本修复批 PR）将实测行内评论与线程收尾——若仍静默，届时按 publish 腿日志另查，不再归因权限。
