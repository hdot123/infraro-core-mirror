# 08 — 9 缝复审记录与例外登记簿摘录（VAL-SEAM-001 / VAL-SRC-002 留痕副本）

复审时点：2026-11-23（B3 施工窗口）；基线 origin/main=25d9956。逐缝五要素真源＝docs/specs/module-capabilities.toml [seam_review]（契约锁 tests/test_api_b3_contract.py::test_nine_seams_each_have_review_record／test_seam_review_verdicts_all_maintain）。

## 复审方法（「以前允许不永久继承」的落实）

每缝逐条过四步：① 证据锚重验（file:line 在树且行号在界——契约测试 test_evidence_anchors_resolve_on_tree）② 消费语义重述（是否仍为裁决时形态）③ 风险现状评估 ④ 复审条件成文（可触发、非泛泛）。verdict 词表 maintain/rejudge；本批 9/9 maintain（无改判：逐缝既有锁充分、语义形态未变、改道即负收益）。

## 逐缝结论摘录（五要素全文见 [seam_review]）

| 缝 | verdict | 维持理由一句话 | 复审条件 |
|---|---|---|---|
| evo-to-cap-bare-import | maintain | engine 包内同层接缝，签名双锁 | inflight_cap 移出 engine/ 或归类改判时 |
| hook-to-evo-flat-deploy | maintain | 平铺部署面双锁（sha256＋manifest） | engine 四件清单或部署形态变化时 |
| obs-to-evo-rpack-import | maintain | 网关冒烟只读 import | 冒烟模块清单或脚本结构重写时 |
| merge-triage-byte-twins | maintain | 字节锁闭环哨充分 | 分类逻辑改动（三载体任一）时 |
| pub-src-to-scripts-anchor | maintain | 自模块内锚＋fail-closed 契约 | scripts/droid_review 树迁移时 |
| dar-lead-calls-engine-scripts | maintain | engine pin 安全裁决（round-10 P1） | pin 策略或调用面增删时 |
| tests-import-private-submodules | maintain | 特征化测试锁载体常态 | 私有子模块重构或 re-export 清单变更时 |
| board-sync-frontdoor-inline-parse | maintain | 归属后自闭环消费无穿越 | 解析脚本归属或拉取形态变化时 |
| governance-check-equivalence-pair | maintain | 等价锁复制对 11 决策表锁 | 判定表改动（任一载体）时 |

## 死条目清理与反向校验（VAL-SEAM-001 后半）

- SYS-LIBRARY 死条目清理：REFERENCE_SCAN_EXEMPT_ZONES 移除（scripts/check_module_wall.py）——该区第三步批1 已删，豁免条目留置至本批清理。
- 反向校验落地：load_rules 新增 `_validate_exempt_zones`（豁免词表 ⊆ syszone 在册集，死条目 → EnvironmentError_ exit 2 fail-loud）。
- 红判例：tests/test_api_b3_contract.py::test_exempt_zone_reverse_validation_red_on_dead_entry（GHOST-ZONE 注入 → 环境错误）；绿判例＝真树 load_rules 全绿（在册三区 SYS-TESTS/SYS-EVIDENCE/SYS-DOCS 全过校验）。

## 暂留例外登记簿（VAL-SRC-002）

`[pending_exceptions]` 首批唯一条目 `mpub-resolver-single-source`（五要素全文见 capabilities 真源；报批包＝04-approval-pack-mpub-resolver.md）。未批切换暂留承载，批准后迁出（迁出须同批改契约测试）；历史例外不自动继承（review_condition 成文）。
