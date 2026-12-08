# 交付回执（第一阶段硬化 · 逐 feature 去向 · 收档 v1 三件套之①）

- 日期：2026-11-21；经办 feature：`closeout-pack`（收档包，本件）
- 窗口：origin/main `2b5de8f`（2026-11-20 硬化基线）→ `be0d737`（终态 main）
- 口径：mission 编排 30 个 feature（features.json 全量）逐个落去向：交付物、PR 号、
  落树 commit（全部已 squash 合入，无在飞）；fix/validator 类 feature 一并列出，
  保障「逐 feature 有去向、零悬空」。行号引用相对各自交付时点。
- 密度说明：10 个 PR 因 board-sync R2 squash 直合返回空 mergeCommit（`{}`），
  落树 commit 取窗口 `git log` 对应单 commit（这些 PR 各只含一个 commit，归属无歧义）。

## 1. 施工 feature（14 个，全部合入 main）

| feature | 里程碑 | 交付物 | PR | 落树 commit |
|---|---|---|---|---|
| capability-registry | M1-seal | 能力登记 `docs/specs/module-capabilities.toml`（16 模块＋9 直连裁决＋10 syszone.zones 规则）＋契约测试 34 例＋evidence/capability-registry.md | #788 | 48ec295 |
| baseline-fingerprints | M1-seal | 指纹工具 `scripts/hardening_baseline.py`＋硬化前快照 17 件 evidence/baseline-fingerprints/（锚 89dc573）＋契约测试 | #790 | 48ec295（与 #788 同树交付） |
| key-registry | M2-keys | 钥匙三轨台账 `docs/specs/key-registry.toml`＋契约测试 15 例＋evidence/key-ledger.md＋key-registry-reconcile-2026-11-21.txt | #792 | 7e41d95 |
| separation-matrix | M2-keys | 27 workflow × secrets 消费矩阵＋A3 轮换 runbook 草案＋对账档 evidence/key-separation-matrix*.md/txt | #793 | 6126b80 |
| zombie-revocations | M2-keys | GATEWAY_GW_TOKEN 删除＋X-Release-Token 退役（机外动作）＋台账落账＋回读证据 6 件 evidence/key-revocation-evidence-2026-11-21/ | #794 | 9fd853c |
| wall-guard | M3-wall | 面墙守卫 `scripts/check_module_wall.py` 三模式＋契约测试 43 例＋SYS-SCRIPTS 增登＋evidence/wall-guard.md＋探针实录 txt | #795 | b03d464 |
| weld-batch-1 | M3-wall | 批1 执法验证（M-GOV/M-TIERS/M-QG）evidence/welding/batch1.md | #797 | e2b22ad |
| weld-batch-2 | M3-wall | 批2 执法验证（M-MERGE/M-CAP/M-HEAL/M-FIX）evidence/welding/batch2.md | #799 | a392626 |
| weld-batch-3 | M3-wall | 批3 执法验证（M-EVO/M-RPACK/M-REL/M-OBS/M-HOOK）evidence/welding/batch3.md | #802 | 22c10de |
| weld-batch-4 | M3-wall | 批4 执法验证（M-DAR/M-PUB/M-PREP/M-SPEC）evidence/welding/batch4.md（16/16 收官） | #803 | ab6f694 |
| gate-ledger-revoker | M4-gate | 开门账 `docs/governance/gate-ledger.md`＋作废工具 `scripts/key_revoker.sh`＋契约测试 21 例＋REVOCATION_TEST_KEY 牺牲品全链＋evidence/gate-ledger-evidence-2026-11-21/ | #800 | a6fa14f |
| ci-integration | M4-gate | 守卫接 CI guards job 恒跑（ci.yml:426 起）＋接线契约测试 7 例＋evidence/ci-integration.md＋gate-ledger 接线条 | #804 | 046049c |
| skip-audit | M4-gate | 8 软出口逐项处置定案 evidence/skip-audit.md（含 A4/A5 呈裁材料 §4） | #801 | b1eec0d |
| attack-exam | M5-attack-close | 四犯规探针 PR 全拦实证（#806/#808/#809/#811）＋弃单收尾＋evidence/attack-exam/ 5 件 | #812 | 01d07cb |
| baseline-regression | M5-attack-close | VAL-SEAL-003 终态对平＋终态锚快照 evidence/baseline-fingerprints-terminal/ 17 件＋VAL-CLOSE-001 全绿验证（marker 两实录＋terminal-regression-2026-11-21.md） | #815 | be0d737 |

## 2. 修复 / 登记 feature（6 个，全部收口）

| feature | 修复对象 | 动作 | 落树 commit |
|---|---|---|---|
| m1-scrutiny-fixes（fix；#790→#788） | scrutiny r1 三阻断：mypy strict 绿＋锚测试浅克隆门控＋SYS-SCRIPTS 补登 hardening_baseline.py | 以 fast-forward merge commit 推上 #790/#788 两条在飞分支（同树交付） | 48ec295 |
| key-registry-registration-fix（fix；#792） | CI 红：REGISTRATION_FACES 追加钥匙台账＋gate0-exemptions Gate 3 表补行 | 常规 push 上 #792 分支 | 7e41d95 |
| wall-guard-shallow-fix（fix；#795） | CI 红：探针基座去 git archive/tar 改真树 tracked 清单复制（GNU tar 方言根因） | 常规 push 上 #795 分支 | b03d464 |
| weld-batch-4-evidence-fix（fix；#803） | scrutiny r1：batch4.md 六处「名碰撞→绿」假归因勘正为「越界 rename 一律红」 | fast-forward push 上批4 分支（随批4 PR 一体交付） | ab6f694 |
| ci-integration-anchor-refresh（fix；#804） | CI 真 red：key-registry.toml 四条 ci.yml GITHUB_TOKEN 行号锚刷（424/430/693/780→432/438/701/788，grep 实证）＋evidence §7 记录 | 常规 push 上 #804 分支 | 046049c |
| weld-pr-open-batch3-batch4（编排） | 批3/批4 PR 开出登记（#802/#803 对应关系＋pending-ci 显式 --session-id 陷阱） | 交付记录（无代码面），PR 开出经 #802/#803 | 22c10de＋ab6f694 |

## 3. 验证 feature（10 个，validator 哨兵，无代码面）

scrutiny-validator（4 轮：M1-seal／M2-keys／M3-wall／M4-gate）＋user-testing-validator
（同 4 轮）＋M5 两里程碑合轮（attack-exam 证据并入 M4-gate 判读；closeout-pack
本件即收档验收面）。产出＝`validation/M*/` 审查报告与 user-testing 判读verification（mission 侧，不入仓）。义务回收走向见本包之③：scrutiny r1 六项修复
全部闭环（§2 表）；r2 两项书账（ci-integration.md §5/§六＋gate-ledger 探针追账条）
由编排器裁定归本收档批承接，随本包 PR 同时回填落树（本包 census C8 对账）。

## 4. 非 mission 伴行窗口（非本 mission 施工，登记备查）

doc-lane 案 #785/#789/#796/#791（commit 89dc573/7bdf40e/5841f8c/d50c6b0）与
刀10-CO #784（53ef269）在窗口内合入，由其自身授权交付；gate-ledger §0.1 前两条
已按 doc-lane 归属入账。本 mission census 将其列为伴行件，不计入 mission 产出。

## 5. 回执判定

30/30 feature 全部有去向：14 施工＋6 修复/登记全落树（§1/§2），10 validator
哨兵使命完成（§3），伴行窗口 5 PR 非本 mission 产物（§4）。窗口内 mission
PR 无一悬空：#788/#790/#792/#793/#794/#795/#797/#799/#800/#801/#802/#803/#804/
#812/#815 全部 state=MERGED（2026-11-21 实测 open PR 列表=空）。
