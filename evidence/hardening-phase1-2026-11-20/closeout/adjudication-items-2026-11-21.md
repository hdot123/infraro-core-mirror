# 逐项去向表（第一阶段硬化 · 呈裁项 A1–A8＋收档验收 · 收档 v1 三件套之③）

- 日期：2026-11-21；经办 feature：`closeout-pack`
- 口径：闸1 呈裁项 A1–A7＋VAL-SEAL-003 白名单裁决（A8）逐项落定去向，三选一：
  **已执行**（授权内，附机器证据）／**材料备齐待大哥裁**（附指针）——零悬空项。
  「已执行」的授权链：点火令第 2 步＋闸1 裁定＋2026-11-21 改写案（详见各条）。

## 1. A1–A8 去向总表

| 项 | 议题 | 去向 | 状态 |
|---|---|---|---|
| **A1** | 未归属面处置（625 件） | **已执行**：能力登记系统区 10 组规则收口全仓——机器证据：`check_module_wall.py --full-repo` 全仓解析未命中=0（批1~批4 welding 证据逐绿；CI guards job 恒跑同面），SYS-ROOT 通配覆盖根级件（批4 笔记）、16/16 模块焊门收官 | 已执行〔证据：welding/batch1..4.md＋CI guards 绿〕 |
| **A2** | 硬闸门集（ruleset required 扩面＋bypass 位） | **已执行（聚合面路线，不动 ruleset）**：守卫红经 ci-ok success-only 聚合上传 quality-gate——strict/bypass 空/required 集三层全部维持现状（assembly/checks.md 语义），红线实证见 VAL-GATE-002；bypass 位未新增（扩权属呈裁面，未呈裁故未动） | 已执行〔证据：ci-integration.md＋attack-exam 四 BLOCKED〕 |
| **A3** | DISPATCH_TOKEN 权限面收敛 | **材料备齐待大哥裁**：runbook 草案在 key-separation-matrix.md §7（轮换步骤＋pin 面 14 文件口径），呈裁材料已知三处散文瑕疵在案（m2-keys-notes scrutiny r1：§7.1 计数三方不一致/E1·E8 board-sync 归属错记/snake 17→16），裁前宜修 | 待裁〔指针：evidence/key-separation-matrix.md §7＋mission library/m2-keys-notes.md〕 |
| **A4** | check_zero_red neutral/cancelled 计绿 vs judge 语义 | **材料备齐待大哥裁**：skip-audit §4 A4 三方案（甲对齐 neutral→红＋rerun-tracker 载体连动／乙镜像 cancelled→红〔建议弃：INFRA-1321 死锁〕／丙登记维持）；零红全量扫的软出口面经 #812 探针进一步实证 BLOCKED 收口（非门件红不溜合面已有实测），方案甲的 neutral 生产者连动清单实测在案 | 待裁〔指针：evidence/skip-audit.md §4〕 |
| **A5** | evolution-governance 治理保护面复活 | **材料备齐待大哥裁**：skip-audit §4 A5 三方案（Ⅰ复活 advisory 借 zero-red 扫面／Ⅱ复活＋升 required〔check 恒在改造同 F10 族〕／Ⅲ留二阶段）；workflow 本体现属禁动面（disabled_manually），任何档施工须大哥解禁＋连动 tests/test_governance_paths_contract.py | 待裁〔指针：evidence/skip-audit.md §4〕 |
| **A6** | 9 类直连追认裁决 | **已执行（登记，授权内）**：9 条裁决全部落 `module-capabilities.toml` `[[direct_connection]]`（admit 理由＋file:line 锚），契约测试断言裁决字段完备（VAL-SEAL-004）；高风险直连改道判词逐条在案 | 已执行〔证据：module-capabilities.toml :230-339＋契约测试〕 |
| **A7** | 1P 五条僵尸 PAT 作废 | **材料备齐待大哥裁**：五条目名＋只读盘点在位证据 key-revocation-evidence 05 号；registry 轨3 state=zombie-candidate-p9；key-ledger 行「呈裁，不在本 mission 授权面」；本 mission 零执行 revoke | 待裁〔指针：evidence/key-ledger.md 呈裁行＋key-registry.toml 轨3〕 |
| **A8** | 硬化前后对平（VAL-SEAL-003 白名单口径裁决） | **已执行**：两锚快照对照＋白名单逐件清单落档（白名单=闸1 授权登记件＋doc-lane 案自身授权件，逐件注明授权来源）；负对照 14 项证明前快照不可复用；对平 diff 白名单外为空 | 已执行〔证据：closeout/terminal-regression-2026-11-21.md＋baseline-fingerprints-terminal/〕 |

**判定：A1–A8 逐项有去向，零悬空**——已执行 4 项（A1/A2/A6/A8），材料备齐待大哥裁
4 项（A3/A4/A5/A7），零「未处置」。

## 2. 完成线八条 · 逐条机器证据

| # | 完成线 | 机器证据 |
|---|---|---|
| 1 | 一面 API 面墙（守卫三模式＋CI 恒跑） | `check_module_wall.py`（#795）＋ci.yml guards 步（#804）；全仓 0.51s worst-of-3 ≪30s（VAL-CROSS-002） |
| 2 | 未登记新文件红 | VAL-WALL-001 探针红绿留证（wall-guard.md）＋CI 实证 probe #808 `unregistered-new-file` 红 |
| 3 | 跨模块直连白名单外红 | VAL-WALL-002 留证＋probe #806 `non-whitelisted-direct-import`／#809 `path-anchor-violation` CI 红 |
| 4 | 移文件改界红 | VAL-WALL-004 双面留证＋probe #811（CI 全仓面＋本地 changeset 面 boundary-crossing-rename） |
| 5 | 钥匙三轨台账唯一真源＋零密钥值 | key-registry.toml＋契约测试 15 例（含在线对账＋value-leak 扫描）；作废回读逐笔 key-ledger |
| 6 | 僵尸作废回读打不开 | GATEWAY_GW_TOKEN `gh secret list` 缺席（02/06 号）＋X-Release-Token 路由 404/6 路由存活（03/04 号）＋牺牲品 REVOCATION_TEST_KEY 全链（gate-ledger-evidence） |
| 7 | skip 软出口逐项处置定案 | skip-audit.md 8 项零未处置＋A4/A5 呈裁材料成文 |
| 8 | 原基线不降全绿＋能力面零改动 | terminal-regression：CI/QA run 全绿＋marker 1936 passed＋16 模块 paths 对平空 diff＋两锚快照对照 |

## 3. 钥匙卫生递延项（呈裁材料已备，非本 mission 授权面）

| # | 事项 | 现状锚 | 建议动作（后续铸单） |
|---|---|---|---|
| 1 | 孤儿 repo variables 6 名（AUTOFIX_AUTO_ENABLED/SHARD_MAX_* 4 名/WEBHOOK_NOTIFY_STRICT＋同族登记） | key-registry.toml 轨1 vars 对账注（:693-698） | 逐名「复活引用/删变量」大哥批后执行 |
| 2 | webhook 备份副本面 | key-registry 轨2 `webhook-backup-copies`（dormant）：~/.factory/webhook/ 下 .sync-backups/ 归档与 scripts 散件 .bak（含 hooks.json.bak.20260823 等历史副本，总树实测 1175 件 backup 命名面） | 保留期裁定期＋批量清档单（作废前先审计；历史副本含已退役验签值旧值=作废不彻底半径） |
| 3 | trigger-ci-droid.sh:709 FACTORY_TOKEN 前 10 字符回显 | key-registry 轨2 hooks-verify-values notes 在案 | 日志脱敏修复单（webhook 面改动，须授权） |
| 4 | repositories.yml 7 teamKey/14 repoKey 活性未定谳 | key-registry 轨2 登记 dormant/unverified | 消费活性核查＋僵尸退役呈裁 |
| 5 | revoker `--hook` 面无生产 hook 守卫名单（--secret 面 11 名 GUARD_LIST 有，--hook 面 0） | scrutiny r1 在案＋user-testing M4 r1 登记 | 任何 live `--hook` 使用前先补生产 hook 守卫名单或显式授权 flag |

## 4. 收档包自洽性声明

本表与 ① 交付回执（逐 feature 去向）、② 独立 census（105 件窗口变更逐件归属＋
gate-ledger 零漏账对账）互为索引；关键结论全部落文内（呈裁项状态、完成线判据、
递延项指针），不依赖仓外材料。scrutiny r2 两项承接义务的收口落点：ci-integration.md
§5/§六 回填＋gate-ledger 探针追账 2 条（#806/#808/#809/#811 正主一条＋#807 误发一条）
——均随本包 PR 落树（census C8 清单）。

## 5. 本包 PR 交付计划（收档批，evidence 单件族人工合入通道）

- 分支 `feat/hardening-closeout-pack`，自 origin/main `be0d737` 切（plumbing 交付，
  零 HEAD/工作树触碰）。
- diff 恰 5 件：closeout/ 三件套（新）＋ci-integration.md §5/§六 回填＋
  gate-ledger.md §2 追账 2 条（census C8）。
- 伴行义务（编排器委托，PR 合入后执行）：共享树 reconcile——untracked 副本 diff
  验证 ⊆ 树内版本 → 备份移开 → `git pull --ff-only` → 验证。
- PR body 带 `task_id=frontdoor-hardening-closeout-pack` 键；evidence/md 面属 lane
  白名单→lane PR 人工合入 only；write-pending-ci 显式 `--session-id`。
