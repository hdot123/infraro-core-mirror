# VAL-P8-M4 · droid-task linear-gateway 死代码：加锁 + 标注退役 + 删除清单呈报（删除缓行）

**病单锚（真源 §中 M4）**：linear-gateway 死代码成片且仍挂密钥与写逻辑：droid-task 两步（消费 LINEAR_API_KEY、含贴标签/发评论写逻辑）+ 失败兜底的 linear 分支，全被白名单挡死永不执行；将来任何放宽 kind 的改动会让这片死代码无评审复活。

**大哥缓行裁定（skill 红线）**：M4 死代码只加锁 + 文件头标注退役，删除清单呈报后再裁——本批零删除。

## 本批落面

1. **文件头退役标注**（droid-task.yml 头注新增 P8-M4 段，2026-11-08）：记载死代码三片位置、白名单挡死事实、「放宽 kind 即无评审复活」风险、删除清单指针与本标注的护栏地位（动这片面前须先过删除裁定）。
2. **删除清单**（呈大哥裁，见下节）。
3. **零行为改动**：diff 面 = 头注 11 行注释新增，死代码区字节不动。

## 删除清单（呈报面，待大哥裁定后执行）

行号为 2026-11-08 批4 分支（origin/main=3de1d9d + 本批头注）droid-task.yml 实测锚：

| # | 删除面 | 锚（file:line） | 依赖面 | 删除后需同步 |
|---|---|---|---|---|
| 1 | Pre-flight (Linear Gate A) 整步 | droid-task.yml:277-319（注释头 :277-284 起，步体至 `echo "skip=false"` :319） | env LINEAR_API_KEY/P_IDENTIFIER（:281-282）；consumes P_IDENTIFIER from Validate env | Validate 步 P_IDENTIFIER env 注释改写（供给面缩到 slot-release 腿） |
| 2 | Pre-flight (Inflight cap) 整步 | droid-task.yml:321-455（含 defer/admit 两支、inflight-deferred 标签面、defer 评论面） | env P_TITLE/P_IDENTIFIER/P_REPO/DISPATCH_TOKEN；`infra_core.engine.inflight_cap` check/unreserve import 面 | 若两 Pre-flight 同删：P8-M3 聚合步（Gate verdict）退化为常 true 透传步（或随删，下游改直判）——**须连带裁** |
| 3 | Failure fallback linear 复查分支 | droid-task.yml:685-702（`if [ "$P_KIND" = "linear-gateway" ] && …` 至分支闭合 `fi`） | env LINEAR_API_KEY（fallback 步 :655）；curl api.linear.app 面 | fallback env 的 LINEAR_API_KEY 行随删 |
| 4 | 相关 env 供给 | Validate 步 P_IDENTIFIER/P_TEAM_KEY/P_TITLE 三行（:104-106）若仅剩 Gate A/帽闸消费则同删（P_TEAM_KEY 现供 concurrency 表达式——**保留**，只删 P_IDENTIFIER/P_TITLE 需核 slot-release 腿） | — | 注释「P_IDENTIFIER/P_TEAM_KEY/P_TITLE 仍供给 Gate A 与 inflight 帽闸」同步改写 |

**连带面（清单外的裁点，一并呈）**：
- inflight_cap.py 的 `is_evolution_card_title`/`unreserve_release_pending`/`check` 命令面仍被 slot-release 腿消费——删 Pre-flight 不删引擎模块，两者边界清单内标明。
- `tests/test_droid_task_executor.py::TestLinearGateAHardGate`（:542 起）与 defer/admit 相关断言随删除面同删/改写（删除裁定的测试面清单）。
- P8-M3 聚合步存在意义 = 两恒 skipped 闸步的显式判定；两闸删除后聚合步无输入源，连带裁决点见 #2。

**裁定后路径**：大哥准删 → 新 feature 单独走（TDD 先改测试锚再删面，非本批顺带）；大哥再缓行 → 本标注维持，清单表归档 KNIFE-QUEUE。

## 契约

`tests/test_publish_pypi_token_hygiene.py::TestP8M4RetirementHeadnote`（2 断言）：头注 P8-M4 段在位（落款+删除缓行+linear-gateway 死代码字样）；三处行为锚原样在位（Gate A if、fallback 分支判定、P_IDENTIFIER env）——「标注不动刀」双向锁。

Evidence 镜像：仓内 `evidence/p8/batch4-adjudication/VAL-P8-M4.md`。
