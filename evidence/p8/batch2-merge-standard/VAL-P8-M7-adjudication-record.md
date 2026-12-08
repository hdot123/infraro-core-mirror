# VAL-P8-M7 — 放行标准分歧裁定记录（A+留痕 · 已裁已落）

真源=missionDir `validation/P8/M7/README.md`（问答全文+出处链四件+落法细节）。
本文件=仓内关键件镜像（裁定记录+落法摘要）。

## 裁定（大哥，2026-11-07T20:44:20Z · A 锁定现语义+留痕）

- **①** 放行标准单源在 ruleset，board-sync 照清单执行；扩门只走「加进 ruleset」
  一条正道，不在代码里养第二套标准。
- **②** 口径：现两门是审查暂停期的临时形态——droid-review 只是临时关闭，不是
  退役；审查重开（D8）时第三门加回 ruleset 清单，board-sync 自动跟随，零代码。
- **③** 旁路红不阻合，但直合时把当时的旁路红检写进合并日志留痕。
- **④** 裁定记录自带出处链（#565 定版原文＋「三门」两读说明），断言落 VAL 入仓。

## 出处链四件

- 时间戳：问 2026-11-07T20:35:14Z / 答 2026-11-07T20:44:20Z
- tool_use_id：`call_e28a3affec47428aa490cc1a`
- session jsonl：`~/.factory/sessions/-Users-busiji-infraro-core/70369b3f-bc4b-4869-a0b1-631e05aed698.jsonl` 行 2911（问全文）/ 行 2915（答全文）
- #565 定版原文＋两读说明：#565 行文「三门绿直合」中的「三门」指判定面读三门（老 triage 残留表述）；ruleset required 实际清单当时即两门。裁定明确：单源=ruleset 清单（两门），第三门（droid-review）不进判定面，D8 审查重开时由 ruleset 加回。

## 落法（本 PR）

- **单源面**：`REQUIRED_GATES` 代码快照（parse 常量+yml env 三处镜像+漂移红灯）
  退场；`parse.ruleset_gates_projection()` 运行时投影 ruleset API（保序去重，
  空/非法 fail-closed）；直合步+tick 步 `should_auto_merge(…, required_gates=投影)`
  ——ruleset 加门零代码跟随。
- **口径注记**：workflow 头注+parse 注释双面「临时形态/D8 零代码跟随」；契约
  锁字面在位。
- **旁路留痕**：`RED_CONCLUSIONS`+`bypass_red_checks`+`direct_merge_bypass_report`
  ——直合步合并命令前 echo 留痕行（`P8-M7 旁路红检留痕（不阻合，按裁定）：…`）；
  判定面零变化（旁路红永不进 should_auto_merge）。
- **契约**：tests/test_board_sync_workflow.py 122 passed（-2 旧门表枚举锁重写为
  投影锁，+6 裁定③/②契约）；`test_gate_projection_follows_ruleset_additions_zero_code`
  锁加门零代码跟随语义。

## 历史链

- 2026-11-07 批2（PR #573）：M7 呈裁材料包移交 orchestrator，零预写（诚实性
  声明见同目录 VAL-P8-M7-adjudication-package.md——保留为裁定前历史件）。
- 2026-11-07T20:35:14Z orchestrator 代呈 AskUser → 20:44:20Z 裁定回达。
- 本 PR（M7 收尾轮）：按裁定落法+本记录。
