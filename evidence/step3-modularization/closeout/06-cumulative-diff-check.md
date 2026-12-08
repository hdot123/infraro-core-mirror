# 累计 diff 文件清单（VAL-CROSS-001 证据）

> 三批 PR 的累计 diff 面：三批各自 squash 合并 diff 的并集（批1 f2b64ae→2708cd0、批2 2708cd0→15239d2、批3 15239d2→批3 施工 HEAD）。
> 注：`git diff de698c1..main` 会夹带与本 mission 并发合入的两件 QG 修复 PR（#817/#820，quality-gate.yml＋判官测试两件）——非本 mission 产物，故本清单按「三批 squash diff 并集」口径取证，逐批叠加排序去重（39 件）。
> 合同集：{docs/specs/ 两 TOML、契约测试文件、evidence/step3-modularization/**、docs/governance/{gate-ledger.md,source-of-truth.md}、退役删除的两件 pr-420 文件}——零 workflow 本体、零脚本逻辑、零 engine 源码、零 architecture.md。

```
（实测输出：三批 squash diff 并集，git diff --name-status 逐段取并）
D  .github/pr-420-owner-unblock.md                      （批1 退役件，合同集内）
D  scripts/owner-merge-pr-420-bypass-droid.sh           （批1 退役件，合同集内）
M  docs/governance/gate-ledger.md                       （合同集内）
M  docs/specs/module-capabilities.toml                  （合同集内）
M  docs/specs/modules.toml                              （合同集内）
A/M evidence/step3-modularization/baseline-fingerprints/*.json ＋ summary.json（活锚 17 件，合同集内）
A  evidence/step3-modularization/batch1/ 00–07 号取证 8 件（合同集内）
A  evidence/step3-modularization/batch2/ 01–09 号取证 9 件（合同集内）
A  evidence/step3-modularization/batch3/（本批取证＋closeout/ 五件＋06 号本件，合同集内）
M  tests/test_hardening_baseline_contract.py            （契约测试，SNAPSHOT_DIR 重锚批1）
M  tests/test_module_capabilities_contract.py           （契约测试，批1/2/3 断言）
M  tests/test_modules_toml_contract.py                  （契约测试，批3 cli 判例）
```

（逐字清单随本批 PR files 附带：批3 段 8 件见 batch3/05-diff-filelist.txt；批1/批2 段见各自 05 号件。）

面内自证要点：

1. cli.py 等 python 源码文件零内容 diff——批3 对 src/infra_core/cli.py 仅登记改判（modules.toml paths＋capabilities.toml entry），文件本体不在 diff 列表。
2. workflow 文件（board-sync.yml/selfheal-bootstrap.yml/exception-catcher.yml/droid-frontdoor.yml 等）零内容 diff——批2 改判件同样仅登记。
3. check_module_wall.py 与 tests/test_module_wall*.py 零 diff（VAL-CROSS-002）——守卫数据驱动，规则变化全部在两 TOML。
4. docs/architecture.md 零 diff——modules.toml [[anchor]] 20 条锚零刷新。
5. docs/governance/source-of-truth.md 零 diff——本步三批无分发副本面变化（预期内：合同集为受影响段落触发制）。
6. evidence/step3-modularization/** 为取证新增/活锚重算；evidence/hardening-phase1-2026-11-20/ 历史两锚不在 diff 列表（零触碰）。
7. tests/test_quality_gate_contract.py 与 tests/test_quality_gate_judge.py 的改动属批2 CI 修复（SIGPIPE 排干＋并发锁，见 batch2/09 号诊断件），非登记面削弱——判词与断言全数保留，负对照齐动；此两件在「契约测试文件」合同项内。
