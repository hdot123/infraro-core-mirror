# VAL-P8-WR-LEG-NOISE · board-sync wr 腿 R2① rerun 步取数面守卫（成功 run 不进重审判定）

**Feature**：p8-wr-leg-noise-fix（批4 移交小修）· **PR**：#578（`task/p8-wr-leg-noise-fix`，224651f）· 2026-11-08

**病单归属**：批4 移交发现项（非 P8 总病单编号项——批4 report 已向 orchestrator 提示「可归 T4/新刀位」；#573 时代既有缺陷，非新引入）。本 VAL 即该发现项的验收证据面。

**契约锚**：「成功 run 不进重审判定」——路由面+步内面双层钉死。不另设病单断言（验证=契约测试+run 级噪音消除）。

## 红面实证（带前置 era 扩展，rerun 步同缺陷共 8 run）

| run | 结论@时刻（UTC） | 失败步 | 症状 |
|---|---|---|---|
| 42422848213 | failure 22:55 | rerun-infra / Classify failure & rerun if infra | Extra data col 332 |
| 42423048748 | failure 22:58 | 同 | 同 |
| 42423189776 | failure 23:00 | 同 | 同 |
| 42423339395 | failure 23:01 | 同 | 同（log grep 原文：`File "<stdin>", line 4` + `JSONDecodeError: Extra data: line 1 column 332 (char 331)`） |
| 42423485211 | failure 23:03 | 同 | 同 |
| 42426600282 | failure 23:44 | 同 | 三连红引用 run |
| 42426690025 | failure 23:45 | 同 | 同 |
| 42426883480 | failure 23:48 | 同 | 同（一手 grep 原文：`<stdin> line 4` / `json/decoder.py … raise JSONDecodeError("Extra data", s, end)` col 332；`##[error]Process completed with exit code 1.`） |

注：42423519769（23:04）红在 `Board sync & PR pipeline` / R2·auto-merge enqueue（合并面，#570 403 同队列），非本修面；42426918390 同（批4 直合腿探针）。

## 根因链（一手原文钉锚）

1. **触发面**：QG failure/cancelled → rerun-infra 按 job if 正常进入（同窗 QG 42426647534 failure / 42426819833 cancelled；era-1 QG 连红同形态）。
2. **崩溃面**（修前 rerun 步）：
   - `BRAKE_LABELS=$(gh api graphql -f query='…' … --jq '…labels.nodes // []' 2>/dev/null || echo '[]')`——`$( )` 捕获 stdout 全量、`||` 只看退出码：gh 在 API 抖动窗半途失败（已吐部分/垃圾输出再非零退出）时，变量=「垃圾+'[]'」拼接（col 332 即拼接点）。
   - `has_do_not_merge(json.loads(os.environ.get("BRAKE_LABELS", "[]") or "[]"))`——内联 `or "[]"` 只兜空串形态，对拼接垃圾抛 `JSONDecodeError: Extra data` → `set -euo pipefail` 整步红。
3. **守卫缺失面**：取数面进料清洁度无保障——任何非 JSON 进料都进 json.loads 判定链（急停面崩溃即实证）；批4 库记「该缺陷与 PR 腿直合 403 同根因、guard 不会消除」与实证不符：403 是合并动作权限面，本缺陷是重跑腿取数面，独立可修（重放回归已证消除）。

## 修法（三层）

| 层 | 修前 | 修后 |
|---|---|---|
| 单源守卫 | 裸 `json.loads`（内联 `or "[]"` 只兜空串） | `parse_brake_labels`（`scripts/board_sync_parse.py`，`has_do_not_merge` 之后）：合法 JSON 数组原样解析；空/空白/null/非 JSON/拼接垃圾 → `[]`；list 直通、非字符串非 list → `[]`。判定仍 `has_do_not_merge` 单源——守卫只换取数面进料清洁度，急停语义不放大不旁路 |
| 步内前置闸 | 无（任何触发直接进供给/取数） | `case "${WR_CONCLUSION}" in failure\|cancelled) ;; *) echo "成功 run 不进重审判定（…）"; exit 0 ;; esac`——在脚本供给（mkdir/fetch）与一切取数之前；契约锚步内面 |
| 取数面 | labels 投影在 `--jq`（步侧拼接）+ `\|\| echo '[]'` 拼接兜底 | labels 投影进 gh 参数内完成（失败/无 OPEN PR → null→''）；失败兜底改空串（`\|\| true`）；拼接垃圾不再产生 |

路由面（job if 只认 failure/cancelled）**不动**——「成功 run 不进重审判定」双层=路由面（契约锚）+步内前置闸（防触发面漂移/手动误触的第二层）。

## 契约测试（8 项新增，TDD 先红后绿）

`tests/test_board_sync_workflow.py::TestRerunLegFetchGuard`（7）：

1. `test_parse_brake_labels_valid_json_passthrough`——合法三形态（[]/对象数组/裸字符串数组）原样解析。
2. `test_parse_brake_labels_garbage_falls_back_to_empty`——垃圾六形态（空/空白/null/HTML 错误页/`{"data":…}[]` 拼接/残缺拼接）→ [] 不炸红。
3. `test_parse_brake_labels_non_string_input`——None→[]；已解析 list 直通。
4. `test_brake_judgment_still_single_source`——守卫喂值后急停判定仍 `has_do_not_merge`（命中 True/垃圾 False/None False）。
5. `test_rerun_step_brake_fetch_uses_guard`——接线：`parse_brake_labels` 在位、裸 `json.loads(os.environ.get("BRAKE_LABELS"` 退场、`|| echo '[]'` 拼接兜底退场。
6. `test_rerun_step_conclusion_preflight_gate`——前置闸文本+序位（先于 mkdir 供给、先于 associatedPullRequests 取数）。
7. `test_job_if_routes_success_away_from_rerun`——路由锚：job if 只认 failure/cancelled、`conclusion == 'success'` 不在 rerun job if（现状守恒）。

`TestWiringReplay::test_rerun_leg_replay_brake_fetch_garbage_survives`（1）：三连红垃圾形态 `'{"data":1}[]'` 经**基础 graphql stub 通路**（brake 反查查询文本不含特征子串 → 兜底分支读 issue-shell.json 原文）真实进 `BRAKE_LABELS` 变量重放——步不炸红、不误重跑，且断言 `associatedPullRequests` 调用真实发生（非静默短路）。牙齿自检内嵌：`pytest.raises(json.JSONDecodeError)` 证明旧消费面（裸 json.loads）对该文本必炸 Extra data。规避 rm-r4 死代码教训（extra handlers 追加在 graphql 兜底 exit 0 之后永不达——初版因此改走基础通路并加固）。

红先实证：实现前 `TestRerunLegFetchGuard` → **6 failed / 1 passed**（passed=路由锚现状守恒）；重放测试实现前亦红（守卫函数缺席）。

## 验证输出（2026-11-08 本地）

- `python3 -m pytest tests/test_board_sync_workflow.py -q --no-cov` → **122 passed**（114 既有 + 8 新增，全绿）。
- `python3 -m pytest tests/test_frontdoor_parse.py tests/test_quality_gate_contract.py tests/test_droid_task_executor.py -q --no-cov` → **164 passed**（邻域回归）。
- `actionlint .github/workflows/board-sync.yml` → clean；`actionlint`（全仓）→ clean。
- `ruff check scripts/board_sync_parse.py tests/test_board_sync_workflow.py` → clean；`ruff format --check` 同 → clean。
- 注：`tests/test_publish_pypi_token_hygiene.py` 在本分支不存在（随 #577 OPEN），本 PR 零触碰——无回归面。

## run 级噪音消除（推演，三触发形态全覆盖）

1. **failure + 刹车取数垃圾（三连红现场）**：守卫→[]→刹车 false→分类面照走（`should_rerun` 判定路径零改动）→ 步绿收场（重放回归直接实证）。
2. **success 触发（理论不可能到达 rerun job）**：job if 第一层不进；若触发面漂移/手动误触进来了，前置闸零取数零解析 exit 0 绿收场。
3. **正常 failure（infra/判定型）**：守卫对合法 JSON 原样解析，行为保持（122 套件既有重放用例全绿背书）。

**活体验点位**：本 PR 合并后下一个 wr 腿 run（QG failure/cancelled 触发）——rerun-infra 无 Extra data 红、绿收场即 run 级消除实证。

## 收尾态

- PR #578 OPEN（补权规则同现行：#570 未愈保持 OPEN 等补权自愈，禁 --admin/人工 squash）。
- Evidence 镜像：仓内 `evidence/p8/wr-leg-noise-fix/VAL-P8-WR-LEG-NOISE.md`。
- pending-ci 注册：session_id=null（worker 无交互 session，webhook 注入面未挂靠）——合并依赖 board-sync 直合腿/补权自愈，注入通知面缺口已记 handoff。
