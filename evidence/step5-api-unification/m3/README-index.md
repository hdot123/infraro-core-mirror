# 证据索引：m3-droidtask-inline-import（step5-M3，2026-11-25）

施工基线 main@`5e5ae87`；验证契约 VAL-M3-001。

| 件号 | 内容 | 对应断言面 |
|---|---|---|
| 00 | 裁定记录（论断/证据/裁定/落地四段；CLI 化否决论证） | VAL-M3-001 裁定先行 |
| 01 | 守卫 full-repo 基线绿（files=1108 violations=0，exit 0） | expectedBehavior 守卫绿 |
| 02 | 负向探针红：真树 ci.yml 注入未登记符号内联载荷 → exit 1，RED unregistered-inline-payload-symbol 点名模块与登记面（树已还原） | VAL-M3-001 红腿 |
| 03 | 正向对照探针绿：同载荷改走登记符号 extract_infra_ids → exit 0 clean（树已还原） | VAL-M3-001 绿腿 |
| 04 | mixed-registry-change 双向：带声明 exit 0＋NOTE 留痕 / 去声明 exit 1 RED | VAL-M1-002 通道复跑 |

同批落地（PR diff 面）：
- scripts/check_module_wall.py：`unregistered-inline-payload-symbol` 判词＋
  `inline_payload_imports()` 提取器（只增，既有九判词语义零变更）。
- docs/specs/module-capabilities.toml：M-CAP probes/probe_notes 同批更新
  （登记面变更走声明通道）。
- evidence/step4-api-wall/closeout/11-crosswalk-table.md：对照表重渲染
  （登记改批 render+verify 铁律），verify/selftest 双绿。
- tests/test_module_wall.py（47）、tests/test_api_scrutiny_fix_contract.py
  （21）、tests/test_inflight_cap_gate.py（156）：红/绿/收紧语义/真树对平
  四族判例。
- 契约门禁 297 passed；计数锁差集 211 passed；ruff check/format 干净；
  hardening seal verify OK（M-CAP 封存面未触碰，快照不需重算）。
