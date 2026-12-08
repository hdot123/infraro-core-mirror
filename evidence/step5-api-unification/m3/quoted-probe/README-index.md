# 证据索引：m3-quoted-import-probe（step5-M3，2026-11-25）

施工基线 main@`5e5ae87`；验证契约 VAL-M3-002。
前置说明：同里程碑兄弟批 m3-droidtask-inline-import（PR #853，分支
step5-m3-droidtask-inline-import）本批开工时 CI 红态未合（type-bundle/
quality-gate/ci-ok 红，事故纪律禁止红态堆叠）——本批按绿基线独立施工于
main@5e5ae87，引号体提取器在本批内自足落地，不依赖 #853 面。

| 件号 | 内容 | 对应断言面 |
|---|---|---|
| 00 | 裁定记录（论断/证据/裁定/落地四段） | VAL-M3-002 裁定先行 |
| 01 | 守卫基线绿＋红/绿双向探针（违规样例红 exit 1／登记符号与裸 import 对照绿 exit 0／树还原） | VAL-M3-002 红腿＋零误伤 |
| 02 | mixed-registry-change 双向（带声明 exit 0＋NOTE／去声明 exit 1 RED） | 声明通道 |
| 03 | 守卫 full-repo 恒绿（files=1108 violations=0，127 载荷现状零误伤） | VAL-M3-002 绿腿 |

同批落地（PR diff 面）：
- scripts/check_module_wall.py：`unregistered-quoted-payload-import` 判词＋
  `quoted_payload_imports()` 提取器＋捕获合并（只增，既有九判词语义零变更）。
- docs/specs/module-capabilities.toml：uncovered #9 工程化收窄改判＋M-CAP/
  M-SPEC probes/probe_notes 同批更新（登记面变更走声明通道）。
- evidence/step4-api-wall/closeout/11-crosswalk-table.md：对照表重渲染
  （render+verify 铁律），verify/selftest 双绿。
- tests/test_module_wall.py（7 新判例）、tests/test_api_scrutiny_fix_contract.py
  （4 新判例）：提取器单元/真树注入红绿恢复/收紧语义/零误伤锁。
