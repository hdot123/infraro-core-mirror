# VAL-P7-BOARD · 板面验收单（2026-11-08 晨裁三·四约束落板）

**约束真源**（mission AGENTS.md「板面四约束」+ features description 晨裁三并入）：
① #32 现版配置冻结（只许配置内数据面动作，禁母版/模板源覆盖）② 数据面欠账一次清（Status 回填**已合 PR 的行也算**+退役标签摘除+探针行清理）③ 行序依赖重排（14-34 行管道/基建前置任务置于 13 张刀单之前，新行入位同规则不许追加尾部）④ 母版升级不在本 feature（独立 p9-master-upgrade）。

## 约束① #32 现版配置冻结核验（只读对照，零配置 mutation）

- 开工快照：本目录 `config-32.json`（2026-11-08 实测 GraphQL 全量回读）——fields 24 = 12 内置 + Status/Priority/Execution Line/Gate/Formal Dispatch/类别 六单选 + Blocked By/Source/Scope Guard 三文本 + 开始日期/目标日期两 DATE + Track 一多选（18 选项）；views 4（Table/Board/Roadmap/Bug 视图）；workflows 7（Auto-add to project + Auto-add sub-issues 两 enabled，其余 disabled）。
- 与规范 §4「十自定义+两内置+四视图」逐字段一致（board-facts.md 认板裁定口径）；Track=MULTI_SELECT 即大哥亲手改定的现版（R7 补正后形态）——**配置面冻结=本批零 createProjectV2Field/updateProjectV2Field/updateProjectV2View/deleteProjectV2*/copyProjectV2/updateProjectV2**。
- 本批全部动作在数据面：`updateProjectV2ItemFieldValue` ×16（FD 12 + #570/#576 四写）+ `updateProjectV2ItemPosition` ×26（行序重排）+ repo labels REST DELETE ×10——均属「配置内数据面动作」白名单。
- 母版 `PVT_kwHODy384c4BqfAx` 零触碰（本批零 mutation 指向母版 ID）；未从任何模板/母版源发起覆盖动作。

## 约束② 数据面欠账一次清

### ②a Status 回填——FD 12 张（已合 PR 的行也算）

- before（`items-32.json`）：12 张 MERGED PR 卡 FD 空（#557/#559/#561-#566/#569/#571-#573）；#555 已有 FD=已收口（人工先例，未动）。
- 动作：`updateProjectV2ItemFieldValue(FD_FIELD_ID=PVTSSF_lAHODy384c4BqfEzzho2AVg, 0d620e37 已收口)` ×12（两批 6+6，连接器回显逐条核过）。
- after（`items-32-final.json`）：12 张 FD=已收口 全部落账；OPEN PR 卡（#574/#575/#577-#583）FD 保持空——未合不翻（FD=已收口 只跟合并/收口事实，与 M4 闸同逻辑）。
- 口径注记：PR 卡与计划行共用 FD 字段定义（板级字段，非行级）；FD=已收口 表达「此行收口事实」——PR 卡合并即收口事实成立，与 #555 人工先例同形。回填稳定性：board-sync parse 写面仅 ISSUE 型工单行（R1 腿 `ISSUE_SHELL_QUERY` 直查面），PR 卡回填零自动覆盖风险。
- PR 卡 Status 空值维持不翻（STATUS_NULL 立场）：PR 卡无 Status 语义（不进工单状态机），翻内置状态值反而制造伪账。

### ②b Status 回填——工单行 2 张（题面含糊的推断处置，依据明示）

| 行 | 回填 | 依据（非臆造） |
|---|---|---|
| #570 [凭证授权] | FD=已派 + Status=施工中 | 开票即在役（FD=已派面）；自愈链运行中=施工事实（#581 落仓+10:20-10:35Z 八次 run 实跑） |
| #576 Branch cleanup tracking | FD=已派 + Status=施工中 | branch-cleanup workflow 在役（labels automation/branch-cleanup），自动清理持续执行=施工事实 |

### ②c 退役标签摘除——10 件

- before（`labels-before.jsonl`）：#555/#557/#559/#561-#566/#569 十 PR 各挂 `merge-queue`（唯一标签）——P8-M9 退役标签的存量悬挂。
- 动作：REST `DELETE /issues/<n>/labels/merge-queue` ×10，全 OK。
- after（`labels-after.jsonl`）：十 PR 标签数全 0。#570（github_actions）/#576（automation,branch-cleanup）在役标签保留；OPEN PR 七张零标签——**merge-queue 挂板面清零**。
- 口径注记：仓库 label 定义本身不删（setup-labels 只 create 不 delete 是设计；定义删除归大哥「标签一次清」裁定面）——退役=零悬挂+零播种（P8-M9 已清）+零消费，本批补齐第三因子「存量摘除」。

### ②d 探针行清理复核

- #558 已删（VAL-P7-L1 回执在案：34→33）；#560 不在板；#540 归档——终形快照（37 项=13 ISSUE 计划+2 ISSUE 工单+22 PR）零探针残留行。

## 约束③ 行序依赖重排（前后对照）

- before（`items-32.json` POSITION 1-13）：#541-#553 十三刀单占板头；14-37=管道/基建尾块（#555→#583 按 createdAt 追加）。
- after（`items-32-final.json`）：**1-24=管道/基建前置任务**（#555,#557,#559,#561-#566,#569,#570,#571-#575,#576,#577-#583，块内保持创建序），**25-37=13 张刀单按依赖序**（#541 刀0→#542 刀0.6→#543 刀0.5→#544 刀1→#545 刀2→#546 刀3→#547 刀4→#548 刀5→#549 刀6→#550 刀7→#551 刀8→#552 刀9→#553 刀10）。
- 动作面：`updateProjectV2ItemPosition(afterId)` ×26——第一轮 13 刀置前置块之后暴露顺序反转缺陷（同锚插入=逆序），自纠：顺序锚逐位修正 13 刀 + 集体翻面（13 刀移至尾块之后），终形=前置在前+刀单升序。施工帧全留（`items-32-after.json` 中间帧）。
- 语义注记：管道/基建=已落地的前置资产，刀单=待开工队列——「前置在前」按晨裁三字面「14-34 行置于 13 张刀单之前」执行：读板自上而下先见已落地基建、再见待开工刀序。Table 视图（只显 [计划] 行）内刀单 13 行相对升序不变，视图呈现不受整体位移影响。
- 新行入位规则在案：本批零新行；规则=新行按依赖/时序入位（前置块内按 createdAt 尾插属块内时序，刀单禁尾部追加）——回执即规矩载体。

## M4 关联核验（本批动作与 M4 闸无冲突）

- #543 终态（`items-32-final.json`）：Status=待验收 | FD=已派——回滚态存活，本批零触碰该行。
- 活体：11-08 10:20-10:35Z 连续 8 次 board-sync run（workflow_run 触发）R2 enqueue 全 403（#570 在案形态=凭证授权不足），R1 在队列 run 中 skipped（触发面=PR 上下文事件）；#543 探针三重证据（契约 test_fd_dispatched_probe_stays_unflipped_p7_m4 + 接线重放 + live 回滚态）= VAL-P7-M4 断言闭环。
- 前提核锚（feature description「开工先 rg 核 parse 现行状态」）：main 3de1d9d 的 parse 仍是旧 FD 连翻对——**#580 合并前 main 侧自动翻 FD 的旧代码仍在**；窗口期内活体防线=board-sync run 全 403（直合腿不通）+R1 零对 #543 写指令（live 8 run 期间零 FD 写）。#580（PR task/p7-board-doc-batch）即旧规则的拆除件，保持 OPEN 走自愈链（#570 红线）。

## L2 关联核验（前提修正记档）

VAL-P7-L2 前记「PR 卡无可翻对象（PULL_REQUEST 型无自定义状态面）」——本批开工实测修正：PR 卡自定义字段**可写**（#555 人工先例在板+本批 12 张回填成功实证）；「已合并 PR 卡对齐已收口」以 FD 字段落（Status 仍不翻），与 §8.5 事实格纪律一致。L2 README 已补 postscript 指向本节。

## 约束④ 母版升级

不在本 feature（晨裁三明文：独立 p9-master-upgrade）——本批零触碰，占位待独立项。

## 断言对照（VAL-P7-BOARD）

- [x] #32 现版配置冻结（零配置 mutation + config-32.json 快照对照 + 母版零触碰）
- [x] 数据面欠账一次清（FD×12 含已合 PR 行 + Status×2 工单行 + 退役标签×10 + 探针复核零残留）
- [x] 行序重排（24 管道/基建前置在前 + 13 刀单按依赖序在后；重排前后对照+施工帧留档）
- [x] 新行入位规矩在案（本批零新行；前置块内时序尾插/刀单禁尾部追加）
- [x] 母版升级独立项不动

## 证据文件清单（本目录）

| 文件 | 内容 |
|---|---|
| config-32.json | #32 配置全量快照（fields/views/workflows，开工态） |
| items-32.json | 数据面 before 全量快照（POSITION 序+字段值，37 项） |
| items-32-after.json | 行序翻面中间帧（缺陷自纠过程留痕） |
| items-32-final.json | 终形快照（FD/Status/行序三面 after） |
| labels-before.jsonl | 十 PR merge-queue 摘除前 |
| labels-after.jsonl | 十 PR 标签摘除后（全 0） |

关键件镜像：`evidence/p7/board/`（随 PR task/p7-board-doc-batch 入仓，M9 纪律）。
