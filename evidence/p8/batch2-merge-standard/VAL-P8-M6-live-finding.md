# VAL-P8-M6 — QG 自判窗口闭合（PR 腿 judge main 同源）

**断言**（validation-contract.md VAL-P8-M6）：quality-gate PR 腿不再用被审
PR 自带 judge 自判：PR 腿 judge 脚本改从 main 同源拉取，或其原生 check 标记
provisional 被 board-sync 判定忽略；人类 PR 改 judge 的 CODEOWNERS 面核验
记录入 VAL。落法选择：**main 同源拉取**（方案①，provisional 标记方案②
不采用——board-sync 侧还需配套忽略逻辑且wr权威腿同名 check 仍会被自判
实例顶掉最新位，方案①根治供给面零窗口）。

## 病单锚（sicklist-fulltext.md:39）

> quality-gate.yml:119-121 checkout merge ref（含本 PR 的 judge 脚本）直接跑
> 工作树 judge 产原生 check；workflow_run 权威腿随后以 main 脚本同名覆盖，
> 但窗口实存，且 board-sync 由任一腿的完成事件唤醒、直合读 head 最新
> quality-gate check，自判 check 可成为合并依据之一。限定：合仍需
> substrate-gate-suite（CI 产出、非自判）绿＋ruleset 门表；利用前提是 PR
> 能改 judge 本身（人类 PR 的 CODEOWNERS 面未核）。

施工前复证：quality-gate.yml judge 步 `python3 scripts/quality_gate_judge.py`
直接执行工作树脚本（pull_request 语境 checkout=merge ref 含本 PR 的 judge）。

## 修法

**judge 供给面重构（quality-gate.yml）**：
- pull_request 语境：judge 脚本经 contents API 从默认分支单文件拉取
  （`repos/$REPO/contents/scripts/quality_gate_judge.py?ref=$GITHUB_REF_NAME`
  ——schedule/dispatch 等无 ref_name 语境回落 main；与 board-sync「默认分支
  单文件拉脚本」同款防篡改形态），落 `/tmp` 执行。被审 PR 对 judge 的任何
  改动不再进入自己的判定。
- workflow_run 语境：checkout 本身就是 default-branch tip（YAML 由 main 跑
  ——Actions 平台语义），工作树脚本天然 main 同源，`cp` 到同一执行路径零
  行为差。
- 两语境统一执行路径 `$JUDGE_PY`——语境分叉执行面结构消除。
- 供给完整性闸：拉取失败或 `ast.parse` 失败 → ::error 红腿（fail-closed，
  不静默回落工作树——回落即重建自判面）。
- checkout 保留（judge 之外步内工具面不受影响；最小 diff，触发/聚合/
  三出口/concurrency 全部零改动——前门过关项邻接面不碰）。

**窗口语义**：修后 PR 腿产出的 check 恒为 main 版 judge 判定——「自判
check 成为合并依据」的利用前提（PR 能改 judge）被拔除，窗口宽度 0。改名/
标记 provisional 方案不采用（见上）。

## CODEOWNERS 面核验记录

- `.github/CODEOWNERS` 存在，敏感路径条目：`.github/ @hdot123`（workflow
  全目录）、`substrate/`、`src/infra_core/engine/`、默认 `* @hdot123`——
  quality_gate_judge.py 不在显式条目（落默认 `*` 条，单 owner 等效覆盖）。
- **强制力核验（一手）**：live ruleset 实测 `require_code_owner_review=false`
  （CODEOWNERS 文件头自述，2026-10-25 治理 mission M1/VAL-CORE-005 落档；
  governance-check 侧 actions/governance-check/governance_check.py 对
  `.github/CODEOWNERS` 本体做非 owner 拒绝——tests/test_naming_contract.py
  :380-405 契约锁定）。即：CODEOWNERS=审查路由提示（单 owner 仓=作者本人，
  路由无外部审查者可加），**非强制门**。
- **本批结论**：judge 面的防护不依赖 CODEOWNERS 强制力（它没有），而由
  main 同源供给结构性达成——人类 PR 改 judge 只影响合入后的 main 版本
  （经本 CODEOWNERS 路由+治理面审查流程，单人仓内=作者自审），不再影响
  自己 PR 的判定。修后窗口=0，CODEOWNERS 缺强制门不再构成 M6 残余面。

## 契约测试（TDD 先红后绿）

tests/test_quality_gate_contract.py::TestP8M6PrLegJudgeFromMain（3 断言）：
- PR 腿 judge 必须 main 同源供给（contents API 拉取在位）+ 禁工作树相对
  路径直跑 judge；
- 供给完整性闸（ast.parse + fail-closed）；
- 执行面单点（脚本名恰两处供给行——PR 拉取/wr cp；执行统一 `$JUDGE_PY`）。

## 验证输出

```
$ actionlint .github/workflows/quality-gate.yml   # clean
$ python3 -m pytest tests/test_quality_gate_contract.py tests/test_quality_gate_judge.py -q --no-cov
39 passed → 41 passed（红 2 → 绿 3；judge 契约面 14 零漂移）
```

邻域回归（unlock-rerun/provenance/h1/oldchain 等）见 M7 VAL 汇总段
（877 passed 全量零红）。

## 活体实证（run 42408522303 → 修复）

首次 PR push 暴露供给路径真缺陷（恰证本条价值）：gh api 无 --repo 旗标时
缺省回落探测本地 git 上下文——runner checkout 的是 merge ref（573/merge），
拉取命中 404「No commit found for the ref 573/merge」→ fail-closed 红腿
（护栏语义按设计生效：供给失败不静默回落工作树）。修法：端点保持全限定
（repos/$REPOSITORY/...）+ ast.parse 引号修正；本地裸目录重放（无 .git 上下文）
供给路径 355 行拉取+语法校验通过。红腿→修复闭环即活体验证（fail-closed 面
+ main 同源面双实证）。
