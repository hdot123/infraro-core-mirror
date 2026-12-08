# BS403 m3 探针 PR ②（牺牲探针，docs-only）

本文件是直合腿 403 根治硬验收（mission bs403-hard-acceptance）的牺牲探针 PR②
载荷：docs-only，无代码影响。用途与预期结局见下。

- 探针目的：验证修复后事件腿（R2 · auto-merge enqueue 步）对三门全绿前门链 PR
  的合入不再 403（BS403-CHAR §2.1 定谳：根因＝事件 job 权限块缺 checks:read，
  已由 PR #594 修复）。
- 前门键：`task_id=frontdoor-bs403-val-probe`（前门链判定键，is_frontdoor_pr）。
- 预期结局：三门全绿后由修复后事件腿 R2 enqueue 步自行 squash 合入（零人工
  merge）；若发生瞬态 403/5xx，步内 gh_retry（上限 4 次·指数退避）应自消化，
  run conclusion=success 不染红；若真故障红腿，事件腿自动立卡腿（self-heal
  标签）应自动立卡。

## 实验记（2026-11-09）

- 首轮帧（run 42662230926，17:11:50Z）：m1 门探测修复生效（步内到达实调用面）；
  m2① gh_retry live 实弹（attempt 1→4，2/8/32s 退避）；m2④ 自动立卡 live
  （#596 同帧立起）。暴露 m2②「读链 MERGE_TOKEN 优先」缺陷——fine-grained
  PAT 无 Checks/Issues 读位，403「Resource not accessible by personal access
  token」×4 真故障退出。勘误修复＝PR #597（读面 GITHUB_TOKEN＋写面 MERGE_TOKEN
  显式单源），已合入 main（a9f3a49）。
- 本提交（synchronize）＝勘误后事件腿合入帧的重评触发面：CI/QA/wr-QG 重跑后，
  带_PR 关联的 QG success 事件驱动勘误后 R2 enqueue 步对本 PR 判定与合入。

实验完成或按流程收尾后本 PR 由腿合入或 close（不删除），记录用途与结论指针。
