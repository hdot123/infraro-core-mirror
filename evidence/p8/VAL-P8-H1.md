# VAL-P8-H1 · 吞单兜底实装（并发组区分键 + Outbox 说法更正）

**病单**：H1 执行器会静默吞掉前门工单，且无任何兜底（病单全文见 `tmp/workflow-audit-20261107/sicklist-fulltext.md`，锚点 droid-task.yml:48-52 文件头 Outbox 兜底自述 + droid-frontdoor.yml:354-378 payload 无 context 字段 team_key 恒空）。

**修法选型（三选一中取「并发组区分键」路线 + 文面更正）**：

1. **并发组带区分键（实装，drop 消除）**：workflow 级 concurrency.group 回退链由
   `team_key || kind || 'default'` 改为 `team_key || task_id || kind || 'default'`
   （droid-task.yml:96）。前门单（`gh-<issue>-<comment>`，无 team_key）从「全部挤进
   kind 同组」变为「按评论单飞」——短窗连下 3 单各占各组，第 2 单不再被第 3 单顶掉；
   同评论重投走同组串行（事件重投排队而非竞跑，语义保持）。
   - drop 消除推演：旧形态 team_key 恒空 → 全落 `droid-team-github-frontdoor` 组 →
     组语义 1 running + 1 pending → 连下 3 单时第 2 单 pending 被 drop、无 run 无留痕。
     新形态 3 单分别落 `droid-team-gh-7-c1` / `-c2` / `-c3` 三组，互不挤占；
     第 2 单的 pending 恒存活直至 runner 启动它。
   - slot-release 单（P8-M1 后同为 github-frontdoor 形）带 `slot-release-INFRA-N`
     task_id → 独立组，同理不受前门 burst 挤占。
   - 残余 drop（如实记录）：同组语义未变——同一评论的重投事件在上一 run 运行中
     到达时仍排队（1 pending 位），超过 2 个 pending 的同评论重投理论仍可 drop；
     但该形态语义上就是「同单重投去重」（G4 DUP 主锚兜底），非丢单。
2. **Outbox 说法更正（文面半件）**：droid-task.yml 文件头新增 P8-H1 注释更正段
   （:10-13），concurrency 注释块同段重写（:53-58）——「依赖 Worker Outbox 重发
   兜底」叙述删除，Outbox 字面仅在更正注释中以「已退役部件」身份出现；drop 语义
   如实描述（不排队、不自动重试、无重发面）。
3. **受理标记回滚/失败 Issue 兜底两路未取**：区分键路线下 drop 已消除（场景推演
   如上），回滚与 Issue 兜底成为死路径冗余，不实装（YAGNI；若未来 task 组语义
   变更可再取）。

**测试锚**（TDD 先红后绿，均在本 feature 落地）：
- `tests/test_droid_task_executor.py::TestConcurrencyGuard::test_workflow_concurrency_team_group_has_fallback_chain`
  （回退链 task_id 先于 kind）
- `tests/test_droid_task_executor.py::TestP8H1CastStampCastChannelGate::test_header_outbox_narrative_removed`
  （Outbox 字面仅允许存在于更正注释，且须带退役/旧文本字样）

**前门六道闸兼容性**：本件零触碰 droid-frontdoor.yml 六道闸逻辑（M24 单独面亦不改
闸判定本体）；前门套件全绿（test_frontdoor_parse.py 60 passed，含 G3 接线原文重放）。

**验证记录**（2026-11-07，本机）：
- `pytest tests/test_droid_task_executor.py -q --no-cov` → 77 passed
- `actionlint .github/workflows/droid-task.yml` → clean
- 「无 run 无失败 Issue 无留痕消失」形态：区分键落地后该形态的唯一成因（同组挤占
  drop）已消除——推演如上；实机复现验证归 fd-live-acceptance 面（本件契约测试 +
  推演为本地可证面）。
