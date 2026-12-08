# extract_linkback 去重裁定记录（step5 M2 · VAL-M2-003）

日期：2026-11-25｜基线：main@fb29868（step5-m2-governance-verdict 链 tip；
PR #843/#844/#845 已 MERGED，#846 OPEN 等 auto-merge——堆叠分支按链 tip
如实记录）

## 1. 论断（底稿重复嫌疑②）

`scripts/check_pr_ref_consistency.py::extract_linkback_from_comments`（旧
:81-133）自写三层提取副本（Tier1 内联 marker／Tier2a href／Tier2b anchor
text），docstring 声称复用 `evolution_utils.extract_linkback_anchor` 但未
import；权威实现在 `src/infra_core/engine/evolution_utils.py:501`，同
marker-block 窗口语义（INFRA-357）＋同 :724 first-block 安全裁剪，无等价
锁。

## 2. 证据（调用面全量核验，file:line 清单）

- 自写副本消费者仅两处：同文件 :354 主流程＋tests/test_pr_ref_consistency_guard.py
  :60-74（test_extract_linkback_three_tiers 四判例）。全仓 rg 零其他引用。
- 权威实现既有消费面（单一真源早已多端在役）：
  - `src/infra_core/engine/inflight_cap.py:634`（包面 import）＋:640（平铺
    fallback）——M-CAP→M-EVO api 边；
  - `src/infra_core/engine/extract_anchor.py:29`（部署副本裸名 import）——
    M-HOOK→M-EVO flat-deploy 缝；
  - tests/test_notification_linear_isolation.py、test_webhook_anchor.py
    （锁载体）。
- 底稿「无等价锁」成立：旧 test_extract_linkback_three_tiers 只测脚本侧
  副本本身，与引擎实现无对照。
- 实现体对照：旧副本 :81-133 与 evolution_utils.py:501-564 逐段同构
  （同 marker-block 窗口、同三层 regex 字面、同 first-block 命中即止、同
  fail-closed None）；差异仅注释与变量命名——真重复（同能力双实现），
  非合法适配（无格式转换/结果映射语义，无登记轨道）。

## 3. 裁定

**收敛单源（import 委托）**，无新缝、无登记例外：

- `extract_linkback_from_comments` 公开名保持（既有调用面/测试面零破坏），
  函数体改纯委托 `evolution_utils.extract_linkback_anchor`：两路解析
  （包面 `from infra_core.engine.evolution_utils import …` → ImportError
  时引擎目录 fallback `from evolution_utils import …`），镜像
  inflight_cap._extract_infra_from_issue 既有双布局惯例——CI guards job
  走 editable 安装包面；平铺部署布局走 sibling 裸名（evolution_utils 自身
  的 `from evolution_adapters import …` 裸名链只有引擎目录在 sys.path 才能
  解析，extract_anchor.py:27 同款前置）。
- 守卫判定面走登记 api 面授权：`infra_core.engine.evolution_utils` 是
  M-EVO module-level api 条目（module-capabilities.toml:676），包级
  `infra_core.engine` 条目同面——**不新增 direct_connection 缝**
  （M-GOV→M-EVO 缝在树零存在，红绿探针实证授权可从登记面摘除即红，
  无自授权面）。
- 等价回归锁（先写后切）：tests/test_extract_linkback_dedup.py——
  ①同输入同输出对照（15 样本×新旧实现逐例一致；旧实现按切换前 commit
  fb29868 的 blob 字节钉死，独立 exec 装载，行为神谕不受任一文件后续
  编辑污染）；②AST 级退役锁（函数体只做缓存＋委托，三层 regex 字面与
  re.search 提取逻辑复活即红）；③委托关系可证（缓存 callable 的定义
  file == 引擎单源文件）；④负向登记锁（M-GOV→M-EVO 缝不得被登记来承载
  本 import；api 面条目缺席即失效）。既有 test_extract_linkback_three_tiers
  四判例经委托路径继续全绿（公开名与语义零变）。

## 4. 落地与验证

- 代码：scripts/check_pr_ref_consistency.py 旧 :81-133 自写副本删除（83 行
  → 29 行委托壳＋模块级缓存声明）；evolution_utils.py 零触碰（:501 权威
  锚与 :893 probes 锚行号零漂移）。
- 等价对照：TestEquivalence 3 例（15 样本对照＋实现单源可证＋四判例层
  覆盖）全绿；TestStructuralLocks 3 例；TestFlatLayoutFallback 1 例
  （模拟包 import 不可用的平铺布局，fallback 同结果）。
- 守卫红绿探针：`evidence/step5-api-unification/m2/20-extract-linkback-
  guard-probe.txt`——合成树 GREEN（api 面在册 violations=0；授权路径＝
  api 面，零缝承载）；RED（两 module-level 条目摘除 → exit 1 两判
  non-whitelisted-direct-import：新委托点＋既有 inflight_cap 调用者同面
  承压＝单一授权真源）。
- 登记同步（wall-registry-change 声明通道，本文件顶部声明行＋契约测试
  同批）：M-EVO callers.internal 增 `scripts/check_pr_ref_consistency.py:115`
  （真实 import 行锚）；M-GOV/M-HOOK verification probes/probe_notes 的
  「归 M2 裁定」挂账文案销账（去重已落地＋锚行）；M-GOV
  verification.contract_tests += test_extract_linkback_dedup.py；
  gen-crosswalk-table.py EDGE_ANCHOR 增 M-GOV→M-EVO api 边描述锚；
  六列对照表重渲染 verify OK＋selftest 六族 CAUGHT。
- 既有基线红修复（顺带，非本裁定引入）：tests/test_module_wall.py
  :210 缝计数断言 9→11——fb29868 基线上该判例已红（前两批 mpub/governance
  缝入册时漏改此文件；同族 EXPECTED_DIRECT_IDS 与 b3/symbol 两契约文件
  当时已同批 9→11，单点遗漏），本批与登记同步同批修正。
- 终验（见 PR/commit 帧）：聚焦集 26 passed；契约集 295 passed；
  guard full-repo files=1093 violations=0（exit 0）；ruff check＋format
  --check 全绿；mypy --strict scripts 绿；--impact M-EVO consumers=
  [M-CAP, M-GOV, M-HOOK, M-RPACK]（api 面推导含新消费方）；--impact
  M-GOV 零变化。
