# VAL-P8-M7 — 放行标准分歧裁定（呈裁未答，移交 orchestrator）

**状态：呈裁材料就绪，AskUser 通道在本 worker 会话不可达（未获裁定）。
按 skill 返回条款「M7 呈裁大哥未答（AskUser 通道）」移交 orchestrator 代呈。
本文件=裁定就绪材料包，裁定后按落法补契约+回填本档。**

**诚实性声明**：本批未落任何 M7 裁定断言、未在代码/测试/VAL 中预写任何
「已裁定」记录（曾误写一版含伪造 tool_use_id 的裁定引用测试类，已整类
删除并 rg 复证零残留——出处链纪律的价值恰在于此）。

## 分歧面（sicklist-fulltext.md:40）

- **老 triage**（auto-merge-pipeline.yml）：三门（ci-ok/qa-ok 面 + substrate
  + droid-review）+ 旁路全 check-runs 零红扫描，才许合。
- **board-sync**（现行管线）：只验 ruleset required 两门（quality-gate +
  substrate-gate-suite），门外红检（旁路 check，如已停 droid-review 的
  显式红 check-run）一概不看。
- 精度注（病单原文）：board-sync 的「两门」是现行 ruleset 内容非写死，
  ruleset 加门它会跟随；但「不看旁路红检」是无条件的结构分歧。
- 场景：两门绿、旁路红的 PR——新标准照合，老标准 stalled。

## 呈裁问题（原文，待大哥答复）

> board-sync 直合腿「只验 ruleset required 两门、门外红检一概不看」与老
> triage「三门+旁路全零红扫描」存在放行标准分歧（两门绿、旁路红的 PR 新
> 标准照合）。可否接受现语义？三选：
> A. 接受并锁定（契约测试锁现语义；旁路红检可见面归刀位清单）；
> B. 不接受，board-sync 补旁路零红扫描（判红灯 fail-closed 不直合）；
> C. 接受但要求旁路红检出可见告警（不阻合，但 tick 汇总里点名）。

## 两个候选落法（裁定后实施）

- **落法一（A 对应）**：契约测试锁定现语义——REQUIRED_GATES 精确两门 +
  gate_states_from_latest 门投影排除旁路名（断言体已起草：
  should_auto_merge 两门绿放行 + droid-review 红 check 不入门投影），
  出席刀位清单「旁路红检可见面」。
- **落法二（B/C 对应）**：board-sync 直合步 check-runs 取数面扩旁路红扫描
  （RED_CONCLUSIONS 全表外红腿 → enqueue=false + 点名日志）；C 变体只告警
  不阻合。改动面=board-sync.yml 直合步 + parse 判定函数 + 契约两红一绿。

## 出处链规范材料（裁定记录落档模板）

裁定记录须含（规范出处链四件）：问答全文、时间戳（ISO8601，问/答各自）、
tool_use_id、session jsonl 文件路径。orchestrator 代呈后请将上述四件回填
本档「裁定记录」节，随后按落法补契约（落法一/二）并在本档登记实施 commit。

## 当前事实面（供裁断参考）

- 直合依据面=REQUIRED_GATES 两门（parse.should_auto_merge，P7-M2 单源）；
  本批 H3 后急停标签（do-not-merge 族）一票否决已在其上。
- 旁路 check 现状：droid-review 已停（页面 Disable，无新 check 产出）；
  旧红 check-run 残留 head SHA 上会随新 push 失效（check-run 绑 head）。
- 既有行为：#571/#572 均两门绿直合（droid-review 红在飞未阻合——与现语义
  一致的实际合并先例）。
- 老管线三件套已停（页面+批0 vars 停位），「老标准 stalled」场景无实际
  执行体——分歧是标准文本面，非双管线并跑竞争面。
