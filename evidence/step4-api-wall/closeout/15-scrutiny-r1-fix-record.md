# 15 · scrutiny r1 修复记录（VAL-DIFF-001 blocking ＋ 5 伴随项 · doc-only）

- **触发**：m2 scrutiny r1（validation/m2-adversarial-closeout/scrutiny/synthesis.json，2026-11-23T21:50）判定 f5-closeout-evidence 一项 blocking＋五项非阻断伴随；本件为修复续编（修复本体落 08/02/03/12/14/00 六件，零代码/零测试改动）。
- **修复窗口真值**：基线 4185816 → 终态锚 8147cea（本修复 PR 本身在此窗口之外，见「区间外自批披露」）。

## ① blocking（VAL-DIFF-001）：pyproject.toml 零 diff 虚假声明

- **原缺陷**：08 号件 :60/:62 两处声称「pyproject.toml 零 diff」；机械真值 `git diff 4185816 8147cea -- pyproject.toml` 为 M——唯一 hunk 是 `[tool.deptry] known_first_party = ["module_resolution"]`（B3 #830，deptry DEP001 修复；红绿证据 b3/10 号件＋b3/11 号件）。09 号件 :89 列 M，但 pyproject 不属六个合同集任一（归类 105/106）；08 与 09 自相矛盾。
- **修法**：08 类2 增「配置子面」行（pyproject.toml，B3 #830，scoped 单条目＋双红绿锚）；:60 改述为「pyproject 仅 [tool.deptry] known_first_party 单条目」；:62 改述为「pyproject 依赖声明面／uv.lock／requirements 零 diff（known_first_party 是 lint 配置非依赖面）」。依赖面零变更经 `git diff --name-only 4185816 8147cea | grep -i require` 空输出＋uv.lock 零 diff 复核。

## ② 五伴随项（全部机器复核实后修）

| # | 件 | 原缺陷（机械真值） | 修法 |
|---|---|---|---|
| 1 | 08 类2 | 计 4M+1A（把零 diff 的 check_doc_lane.py 点数进类）；真值 scripts 3M＋1A | 改 3M＋1A；check_doc_lane 保留为零 diff 核验行（不计点数） |
| 2 | 08 类4 | 计 9M+8A；区间真值 6M+7A（test_module_wall_ci_wiring.py 是 F5 自批 8147cea..ab8ea5a 改件、test_modules_toml_contract.py 区间零 diff） | 标题改「区间内 6M+7A」；wiring 行标注 F5-own post-anchor；toml 行改零 diff 核验行 |
| 3 | 08 类5 | 计 77A+3M；真值 step4-api-wall 72A＋step3 指纹 10M；目录 A 件 b1=10/b2=16/b3=15/b3-fix=17/ci-repair=6/adversarial=8（原记 11/17/20/15/6/8） | 改 72A+10M＋逐目录机械计数成文 |
| 3b | 08 类3 | 计 3M；机械重数 2M（区间内 workflow M 仅 ci.yml＋quality-gate.yml；r1 synthesis 未列，本修复按机械重数纪律同批对平） | 标题 3M→2M（27 workflow＝2M＋25 零 diff 结构不变） |
| 4 | 02/03 | 02 两条首试校准失误腿未标注（A1-red @v4 形恒绿误标 red；P6-green 越前缀真红误标 green）；03 缺收口前逃逸帧而 00-index 声称含之 | 02：头部 SUPERSEDED 标注块＋两腿行内标注（正确腿指向后段）；03：补录 8147cea worktree 注入 ‖| true 实跑 transcript（7 passed exit 0，2026-11-23 复现）；00-index 03 行改写注明补录口径 |
| 5 | 14 | stale 锚 qa.yml:151；8147cea 树上 Full Regression if 实际 :268（Coverage Audit :91 本就正确） | :151→268 |

另：12 号件首试 norm_list TypeError traceback 标注 superseded（方法帧缺陷，终跑 26/26 为准）。

## ③ 机器推导纪律（本修复后的计数口径）

- 全部类计数以 `git diff --name-status 4185816 8147cea` 程序化推导，name-status 每行恰好映射一个合同集行（106/106＝80A＋26M）；零 diff 文件只作核验行、不计点数。复核命令见 08 号件「推导口径」段（library/f5-closeout-notes.md scrutiny-r1 节已登记该铁则）。
- workflow 行号锚引用改用 job id＋if 表达式双锚优先（14 号件两行均带 if 表达式全文）。

## ④ 零代码面声明与验证

- 修复面＝evidence/step4-api-wall/closeout/ 十件：修订 6 件（00/02/03/08/12/14）＋新增 4 件（15=本件、16/17/18=验证 transcript）；`git diff --name-only` 全集即此十路径，零 scripts/／tests/／docs/specs/／.github/ 改动。
- 接线恰等锁 tests/test_module_wall_ci_wiring.py::test_wall_guard_step_wired_exactly_once 原样保持（F5 收口不动摇）。
- 验证：mission 套 334 passed＋full-repo exit 0＋ruff 双绿（transcript 见 16/17/18 号件——本修复批重跑留证）。
- PR 流备注：修复 commit＝4d7892c；因 #835 squash（ab8ea5a）先入 main，本分支在 ab8ea5a 之上 ff 重放后走 PR #837（同内容首提 #836 已 close＋head 已删）。closeout 六件取修复版经本地试合并逐字节验证（合并树＝修复树）。
