# 报批包：publish_findings.py resolve_owning_module 单源化替换（VAL-SRC-002）

> **状态：待批准（未批前不切换）**——暂留例外登记 `pending_exceptions.entries[id=mpub-resolver-single-source]`（docs/specs/module-capabilities.toml，五要素齐）承载。
> 依据：mission 硬约束「自动代码审查代码路径修改须单独报批：列明最小改动＋兼容验证方案，批准后方可切换」。本包为呈批材料，**本批 PR 零触碰 publish_findings.py**。

## 1. 改动对象

| 载体 | 位置 | 现实现 |
|---|---|---|
| 权威正本 | `src/infra_core/engine/droid_review/publish_findings.py:639` `resolve_owning_module(file_path, modules_toml)` | 本地最长前缀实现：文件缺失/损坏 → None（「归属面缺失不得制造扣押」降级语义）；无平手判定（严格 `>` 取最长） |
| 字节孪生 | `actions/droid-review-aggregate/publish_findings.py:639` | 与正本逐字节一致（字节锁 test_droid_review_aggregate_action.py::test_bundled_publish_findings_matches_engine 强制） |

M-PUB 自模块内 scripts/droid_review/publish_findings.py 为 re-export wrapper（`from infra_core.engine.droid_review.publish_findings import main, validate_findings`），不复制 resolve_owning_module，**无需改动**。

## 2. 最小 diff（批准后实施）

两载体同批、逐字节同步（改动后 md5 相等维持字节锁绿）：

```diff
--- a/src/infra_core/engine/droid_review/publish_findings.py
+++ b/src/infra_core/engine/droid_review/publish_findings.py
@@ def resolve_owning_module(file_path: str, modules_toml: Path | str) -> str | None:
-    """finding 文件 → 归属模块 id（刀0.5 modules.toml 最长前缀口径）。…（原 docstring）"""
-    path = Path(modules_toml)
-    if not path.exists():
-        return None
-    try:
-        import tomllib
-        data = tomllib.loads(path.read_text(encoding="utf-8"))
-    except (OSError, ValueError):
-        return None
-    best: tuple[int, str] | None = None
-    for module in data.get("module", []):
-        ...（原本地最长前缀循环）
-    return best[1] if best else None
+    """finding 文件 → 归属模块 id（共享解析器单源 · B3 VAL-SRC-001）。
+
+    双故障策略（publish 侧 None 降级，用户裁定保留）：映射文件缺失/损坏/
+    登记行形态非法 → None（未归属，按跨模块处理——归属面缺失不得制造扣押）。
+    判定委托 scripts/module_resolution.resolve（守卫/指纹工具同源；聚合 action
+    无法假设仓内脚本在位，故在此内联等价判定——见「内联降级」节）。
+    """
+    <见第 3 节聚合 action 约束的两形态>
```

`actions/droid-review-aggregate/publish_findings.py` 应用逐字节相同 diff（复制正本改后全文）。

## 3. 聚合 action 约束（关键兼容性事实）

`actions/droid-review-aggregate/action.yml` 在 runner 上以 `$GITHUB_ACTION_PATH/publish_findings.py` **自包含分发**执行，不 checkout 仓内 `scripts/`——**不能 import scripts/module_resolution.py**。批准后的落法二选一（呈批人建议 ①）：

- ① **判定逻辑内联共享口径**：正本 import 共享解析器；孪生副本把 `module_resolution.resolve` 的 12 行判定内联（带「与 scripts/module_resolution.py 语义锁」注释）。等价哨＝既有对平测试＋新增内联-对共享逐件对平断言（test_droid_review_aggregate_action 追加一轮共享器全量对平）。零新分发件、零 action 结构改动。
- ② action.yml 追加 `module_resolution.py` 分发件（uses 步带第二文件拷贝）——**改 action 结构面**，超出最小 diff 原则，不建议。

## 4. 行为等价论证（兼容验证方案）

1. **真树全量对平**（现成）：`tests/test_hardening_baseline_contract.py::test_full_tree_matches_mpub_resolver` 对真树 tracked 全量断言 `hb.resolve_owner == publish_findings.resolve_owning_module`；hb 侧 B3 已单源委托共享解析器（本批落地），故该测试在新结构下直接等价于「publish 实现 == 共享解析器」全量对平。
2. **三方对平**（本批新增常驻）：`tests/test_api_b3_contract.py::test_shared_resolver_parity_full_tree`（shared/guard/hb 三方）——批准切换后扩为四方（+mpub）。
3. **平手口径**：共享解析器平手＝先登记者胜；publish 旧实现无平手判定（严格 `>`）。真树登记零平手（modules.toml paths 唯一性契约 test_paths_exist_and_are_unique 锁「双归属红」）→ 两口径真树全量等价；合成平手样本差异属「脏登记输入域」，共享器 `build_table` 的 ValueError 面＋契约负例承载。
4. **降级语义零变更**：`path.exists()/tomllib 解析失败 → None` 分支在包装函数内保留（build_table 异常同样收口 None）——「归属面缺失不得制造扣押」语义逐字保持。
5. **发布链回归**：既有 publish_findings 测试族全绿（test_publish_findings_baseline／blocking_exit／crossrun_dedup／disclosure_ledger＋test_droid_review_aggregate_action 字节锁）。
6. **droid-review 内部零触碰**：engine/droid_review/ 其余文件、prompts、判官行为零 diff；改动面收口在单函数＋孪生同步（VAL-DIFF-001 合同集内「除 VAL-SRC-002 报批的机械替换」条款）。

## 5. 风险与回退

- 风险：低。真树行为等价由对平测试锁定；发布链有全测试族兜底；字节孪生锁防漂移。
- 回退：revert 单 commit PR（两载体同 revert）；暂留例外条目回填（未批切换视为违约，gate-ledger 追账）。

## 6. 批准路径

- 批准人：用户/orchestrator（呈批通道＝本包＋handoff 呈报）。
- 批准后动作：①实施第 2/3 节 diff（含字节同步）②跑第 4 节全验证面 ③迁出 pending_exceptions 条目（同批改契约测试）④gate-ledger 追账行。
- 未批准：本条维持暂留例外（review_condition＝「下一 mission 收档时未批则重报批，不自动继承」）。
