67 号件——wall-registry-change 声明通道双向探针（M3 宿主清理批 2026-11-25）

变更集清单：git diff --name-status origin/main 真实输出（6 条目，6 个真 TAB）：
M	docs/guides/fullstack-test-plan.md
M	docs/specs/module-capabilities.toml
M	docs/specs/modules.toml
M	evidence/step4-api-wall/closeout/11-crosswalk-table.md
M	scripts/livetruth_probes.py
M	tests/test_livetruth_probes_contract.py

═══ 绿腿（清单首行带声明注释 → 期望 exit 0）═══

$ python scripts/check_module_wall.py --changes <清单+声明行>
NOTE wall-registry-change declaration present (wall-registry-change: true)
clean
GREEN_EXIT=0

═══ 红腿（同一清单去声明行 → 期望 exit≠0，mixed-registry-change 判词）═══

$ python scripts/check_module_wall.py --changes <清单无声明>
RED mixed-registry-change: docs/specs/module-capabilities.toml, docs/specs/modules.toml: changeset mixes registry/guard faces (docs/specs/module-capabilities.toml, docs/specs/modules.toml) with functional faces (docs/guides/fullstack-test-plan.md, evidence/step4-api-wall/closeout/11-crosswalk-table.md, scripts/livetruth_probes.py…); changing the wall itself requires an explicit declaration marker '# wall-registry-change: true' on a line of the changeset file — ordinary functional changes must not silently self-authorize registry edits
RED
RED_EXIT=1

═══ 结论 ═══

双向探针符合预期：声明在场绿（留痕 NOTE 行），声明缺席红（mixed-registry-change
判词触发）。登记面（M-TIERS probe_notes 增量）走声明通道合规。
transcript 全文落 67-declaration-green-probe.txt / 67-declaration-red-probe.txt。
