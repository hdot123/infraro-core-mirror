# mpub 切共享解析器单源裁定记录（step5 M2 · VAL-SRC-002 销账）

日期：2026-11-24｜分支：step5-m2-mpub-resolver｜基线：main@9b8a5f0（#845 squash 后）

## 1. 论断

publish_findings.py 双载体（src/infra_core/engine/droid_review/ 权威正本＋
actions/droid-review-aggregate/ 字节孪生）的 own-module 归属解析
（resolve_owning_module）此前各自维护一份本地最长前缀实现，与共享解析器
scripts/module_resolution.py 语义等价但代码分叉，由
`module-capabilities.toml` 的 pending_exception `mpub-resolver-single-source`
挂账承载（报批件 evidence/step4-api-wall/b3/04-approval-pack-mpub-resolver.md）。

## 2. 证据

- 双载体切换前逐字节一致（diff 空，TestBundledPublishCopy 基线绿）。
- 共享解析器既有消费方：守卫 `scripts/check_module_wall.py:62-63`、指纹工具
  `scripts/hardening_baseline.py:44`（B3 三方对平
  `test_shared_resolver_parity_full_tree` 常驻）。
- 真树零平手：modules.toml paths 唯一性契约（test_paths_exist_and_are_unique）
  锁「双归属红」→ 旧实现（严格 `>`）与共享口径（先登记者胜）全量等价。
- 报批包方案 ②（action 结构面改动）被否：本批改用分发包平铺副本
  （方案①的落法变体，见 §3 裁定），不触碰 action.yml 结构。

## 3. 裁定

**收敛单源（判定委托）＋分发副本登记轨道**，用户已批准（2026-11-24）：

1. 权威正本 `resolve_owning_module` 函数体替换为纯委托
   `module_resolution.resolve_delegating(file_path, modules_toml)`；
   发布侧 None 降级语义（缺失/损坏/脏登记 → None，「归属面缺失不得制造
   扣押」）由共享器 wrapper `resolve_delegating` 承载，逐字保持。
2. 聚合 action 分发包新增 `actions/droid-review-aggregate/module_resolution.py`
   平铺副本（caller 仓 runner 无法 import 引擎仓 scripts/——自包含分发是
   合法适配轨道）：mirrors.toml 第二对登记＋TestBundledPublishCopy 新增
   `test_bundled_module_resolution_matches_shared` 字节锁（豁免带保险）。
3. 跨模块消费走 `[[direct_connection]]` 新缝
   `mpub-delegates-shared-resolver`（M-DAR→M-SPEC，admit；[seam_review]
   入册 maintain，五要素齐）——缝 9→10，契约测试同批。
4. pending_exception `mpub-resolver-single-source` 迁出销账；测试反转为
   `test_pending_exceptions_has_no_mpub_entry`（条目回填即红＝已批裁定不可
   静默撤销），并锁定切换面（委托壳在共享器、发布器纯委托）。

## 4. 落地与验证

- 代码：双载体 publish_findings.py 逐字节同步（MD5 一致）；共享器新增
  `resolve_delegating`；分发包副本；guard full-repo files=1086
  module=217（+1 bundle 副本）unresolved=0 violations=0。
- 行为等价对照：`01-equivalence-transcript.txt`——同输入同输出 1092/1092
  一致（真树 tracked 全量 1086 件＋合成边界 6 例：空 TOML/损坏 TOML/文件
  缺失/登记行缺 id/平手命中/平手未命中；0 mismatch）。
- 等价锁全绿：契约集 293 passed（含四方对平 test_shared_resolver_parity_
  full_tree 增第四腿 mpub）；M-PUB 家族＋baseline 契约＋governance
  363 passed；TestBundledPublishCopy 全绿。
- 指纹纪律：登记面六件（module-capabilities.toml/mirrors.toml）同批重算
  `--ref HEAD`（summary 活锚=本 commit；216 条 HEAD 直算 0 滞后；
  `--verify --ref <anchor>` exit 0）。
- 顺带销账（M1 验证发现）：R2-N3 两测试补登记 contract_tests
  （M-MERGE += test_wildcard_exception_five_elements_locked；M-QG +=
  test_wr_leg_uses_independent_concurrency_group，scoped node-id 形态）；
  M-SPEC callers 漂移锚 `gen-crosswalk-table.py:271`（文件已长出行号失真，
  生成器零 module_resolution 消费）移除，换真锚 `publish_findings.py:31`
  双载体；M-GOV 生成器锚 :271→:274 顺带修正；对照表重渲染＋verify/selftest
  回绿（selftest 六族 CAUGHT＋clean 对照 PASS）。
- 红绿探针（守卫 --import 面，transcript 见 PR 描述）：
  - 红：未授权模块（M-QG 载体）from-import 共享解析器符号 →
    `non-whitelisted-direct-import`（缝不含该方向）。
  - 绿：M-DAR engine 载体／M-PUB bundle 载体 from-import
    `resolve_delegating`（真生产写法）→ 缝放行 clean。
