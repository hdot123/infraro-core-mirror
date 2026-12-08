# droid-review 调用面统一登记裁定记录（VAL-M2-005 · 2026-11-25）

批：step5-m2-droid-review-call-surface @ 堆叠链 10ded82
输入：architecture §3（施工要求#10：droid-review 只收调用面不顺手重构内部）、
M1 六列对照表（11 号件）、feature 描述。

## 论断（待核验的三项缺口）

1. M1 登记的 droid-review 调用面只锚了引擎链最外层（lead workflow 四锚＋
   转发壳两锚＋validator repair 边），lead 链引擎内部调用边（run_lead/
   run_validator→同目录 helper 四族 recover/redact/capture/classify、
   prepare_lead→pack/redact）未入 callers 键。
2. 聚合侧两个脚本调用点（droid-review.yml:154 kick / :312 provenance 门）
   未入 M-PUB callers.workflow。
3. M-SPEC 的 publish_findings 双载体锚 ：31 在前置批 #846（已批准 mpub 切
   共享解析器）重构后行号漂移——原行内容已变为 from pathlib import Path，
   不再承载登记正本消费语义（实际消费点移至 :110 常量/:41 import）。

## 证据

- 50 号件：三链调用面全量清单（file:line 级，rg 全域核验零遗漏）。
  【dated correction 2026-11-25 UT-R1 修复批：「零遗漏」表述不成立——复核
  发现三条真实调用边漏登记（run_lead.sh:458 repair 孪生边、
  capture_host_log.sh:57 / pack_lead_diff.py:615 对 redact_secrets.sh），
  本裁定「登记补齐」面按补登记后终态（M-DAR.internal 14 锚）为准；其余
  裁定结论（零行为变更、锚语义在树核验、缩水负例）不受影响。】
- 51 号件：验证 transcript（门禁/守卫双向/对照表/家族测试/diff 范围证明）。
- 锚语义核验：所有新锚行文本含真实调用 token（bash "$REDACT_HELPER" /
  classify_shard_failure.sh / uses: ./.github/workflows/droid-review-lead.yml 等），
  由 tests/test_droid_review_call_surface_contract.py 在树核验（非仅行号界内）。

## 裁定

- **登记补齐**（非行为变更）：三链调用边全部补入 v5 callers 键——
  M-DAR internal 2→11（lead 链引擎内部 9 边）、M-PUB workflow 2→5（kick/
  provenance/lead uses）、M-PREP internal 2→3（prepare_lead→pack）、
  M-SPEC internal 5→7（双载体 ：31 漂移锚换 ：110/:41 真锚，并注明漂移原因）。
- **零行为变更确认**：本批 diff 面＝登记 TOML＋对照表生成段＋tests/ 新契约锁件；
  engine/droid_review/ 内部业务文件零 diff；触发条件/结果处理/审查行为
  载体文件零触碰 → 不触发「行为变更单独报批」条款。
- **登记与调用链一致性**：由新契约锁双向机械化——真实调用边存在⇒锚在场
  （集合对平），登记锚行在树语义核验（防行号漂移假锚）；缩水负例全红。

## 落地

- docs/specs/module-capabilities.toml：M-DAR/M-PUB/M-PREP/M-SPEC callers 键
  补齐＋两处批注＋M-DAR probe_notes 锁载体点名。
- evidence/step4-api-wall/closeout/11-crosswalk-table.md：生成段随 TOML 重渲染
  （verify byte-diff 闭环；selftest 六族 CAUGHT）。
- tests/test_droid_review_call_surface_contract.py：32 例（business_policy）。
- 守卫声明通道：变更集带 `# wall-registry-change: true` 声明（mixed-registry-change
  绿腿 NOTE 留痕；去声明红腿 violations=1 rc=1，51 号件 §1.3）。
