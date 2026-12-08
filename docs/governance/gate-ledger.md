# gate-ledger · 开门留账（闸/钥匙/归属界变更流水账，第一阶段硬化 M4 · F11）

**形制铁律：append-only。** 只追加，不改写、不删除既有条目。每次闸面/钥匙面/
归属界变更一条，五元组固定（管道分隔）：

```
时戳(UTC)｜动作｜who（经办 feature/PR/通道）｜which（变更对象：闸名/钥匙名/归属规则）｜what（动作＋回读验证）｜evidence（机器证据路径或 commit 锚）
```

- **who**＝发起变更的 feature/PR（机器可归因）；**when**＝变更生效时点（merge 落
  main 用 commit committer time，机外动作用动作时戳）；**which**＝被开/被关的门；
  **what** 必须带回读验证（闸在/闸红能红/钥匙回读缺席），无回读不得记完成。
- **分工**：钥匙静态属性（名/面/定性/状态）真源＝`docs/specs/key-registry.toml`；
  钥匙作废动作流水＝`evidence/hardening-phase1-2026-11-20/key-ledger.md`。本账记
  「门的开与关」：ruleset 必过集、CI 检查接线、系统区归属规则、hooks 验签面、
  合并闸语义等一切让门打得开/关得上的配置变更（含钥匙作废这类「关门」动作的
  闸面视角一条——动作细节以 key-ledger 为准，本账不重复记值面）。
- 追加工具：`scripts/key_revoker.sh` 作废成功后自动向本账与 key-ledger 各追一条
  `revoke-executed`；其余变更由经办 feature 收档时追加。
- census 口径：§0.2 对账表是回填区快照（止于本件 snapshot）；此后变更进 §2 追加区，
  每条入库即对账（条目数 ≥ 实际变更动作数，零漏账）。

---

## §0.1 回填区（mission 已发生变更，2026-11-21 回填）

基线 `2b5de8f`（2026-11-20，刀10 收官）之后落在 origin/main 的闸/钥匙/归属界变更，
按生效时点回填。doc-lane 案两条闸面变更一并入账（who 标注归属，非本 mission 施工）。

- 2026-11-20T13:46:20Z｜gate-face-add｜doc-lane 案 F1·#785｜lane 判定门（scripts/check_doc_lane.py）｜fail-closed 三态判定落树：diff 空/清单取不到/rename 跨界一律回全流程，闸2 白名单口径从此机器判定｜evidence：commit 89dc573；scripts/check_doc_lane.py
- 2026-11-20T15:17:55Z｜gate-face-add｜doc-lane 案 F2·#789｜CI 检查闸（ci.yml）｜doc-checks 三检查 job 接入（docs 逐字契约/docs 分类守卫/docs 零红聚合，:546 起，:657 进聚合必过链）＋substrate 轻路径；quality-gate 必过面自此覆盖文档三守卫位｜evidence：commit 7bdf40e；.github/workflows/ci.yml:546
- 2026-11-20T19:11:55Z｜key-revoke｜zombie-revocations·M2（执行先于 #794 落树）｜钥匙面：GATEWAY_GW_TOKEN repo secret｜点火令第2步授权内删除；作废前消费面零引用复核；回读 `gh secret list` 11→10 缺席（交付批终局回读保持）｜evidence：evidence/hardening-phase1-2026-11-20/key-revocation-evidence-2026-11-21/02、06 号
- 2026-11-20T19:12:43Z｜key-retire｜zombie-revocations·M2｜Mac 验签面：X-Release-Token hooks.json release-broadcast 条目｜死腿验签值摘除＋webhook file-watcher 重载 6 hooks；回读该路由 404＋其余 6 路由存活 200｜evidence：同目录 03、04、06 号
- 2026-11-20T20:18:44Z｜ledger-land｜key-registry·M2·#792｜钥匙总管理台账（docs/specs/key-registry.toml）｜三轨台账落树＋契约锁（tests/test_key_registry_contract.py）；对账：gh secret list 实测 11 名 ↔ 台账一一对应、消费面 grep 零缺漏（孤儿=0 幽灵=0）｜evidence：commit 7e41d95；evidence/hardening-phase1-2026-11-20/key-registry-reconcile-2026-11-21.txt
- 2026-11-20T20:30:07Z｜boundary-add｜capability-registry·M1·#788｜归属界（docs/specs/module-capabilities.toml）｜16 模块能力登记＋6 组系统区归属规则落树：全仓 785 件 100% 可解析归属，「未登记新文件红」守卫的规则源首次可用；契约锁 test_syszone_covers_full_tree｜evidence：commit 48ec295；evidence/hardening-phase1-2026-11-20/capability-registry.md
- 2026-11-20T21:13:42Z｜ledger-land｜zombie-revocations·M2·#794｜钥匙面台账落树｜作废批落账：registry GW 出列转 dangling_name 防复活＋X-Release-Token member state=retired＋key-ledger 追账四条＋契约锁同步（GW 专断言/退役态断言）｜evidence：commit 9fd853c；key-ledger.md
- 2026-11-20T23:21:30Z｜boundary-add＋guard-land｜wall-guard·M3·#795｜归属界＋执法面｜面墙守卫 scripts/check_module_wall.py 三模式落树（changeset/full-repo/references）＋SYS-SCRIPTS 增登守卫本体（8＋3）；四探针红绿留证（越界/未登记/rename 改界红，带内绿对照）｜evidence：commit b03d464；evidence/hardening-phase1-2026-11-20/wall-guard.md
- 2026-11-20T23:49:07Z｜boundary-reanchor＋gate-semantic｜doc-lane 案 F4·#796｜台账行号＋合并闸语义｜key-registry.toml 消费面行号重锚（F4 行偏移，契约锁同步）；lane PR 人工合入 only：四自动合并腿显式跳过（should_auto_merge files 谓词＋queue_guard LANE 判词＋老管线 pending），lane 判定只看 diff 文件清单｜evidence：commit 5841f8c；tests/test_board_sync_workflow.py::TestDocLaneMergeSkip
- 2026-11-21T01:19:06Z｜register-only｜separation-matrix·M2·#793｜登记面｜收钥匙消费矩阵＋A3 轮换 runbook 草案落树（纯登记，零闸面行为变更）｜evidence：commit 6126b80；evidence/hardening-phase1-2026-11-20/key-separation-matrix.md
- 2026-11-21T01:37:34Z｜weld-evidence｜weld-batch-1·M3·#797｜执法留证｜M-GOV/M-TIERS/M-QG 逐模块执法验证落档（扫描绿×探针红绿时间序列）｜evidence：commit e2b22ad；evidence/hardening-phase1-2026-11-20/welding/batch1.md

## §0.2 census 对账表（回填区快照，2026-11-21 本件落树时点）

| 序 | when(UTC) | who | which | class | commit/证据 |
|----|-----------|-----|-------|-------|-------------|
| 1 | 2026-11-20T13:46:20Z | doc-lane 案 F1·#785 | lane 判定门落树 | 闸 | 89dc573 |
| 2 | 2026-11-20T15:17:55Z | doc-lane 案 F2·#789 | CI doc-checks 三守卫位＋substrate 轻路径 | 闸 | 7bdf40e |
| 3 | 2026-11-20T19:11:55Z | zombie-revocations·M2 | GATEWAY_GW_TOKEN secret 删除 | 钥匙 | key-ledger 02/06 号 |
| 4 | 2026-11-20T19:12:43Z | zombie-revocations·M2 | X-Release-Token hooks 条目退役 | 钥匙 | key-ledger 03/04/06 号 |
| 5 | 2026-11-20T20:18:44Z | key-registry·M2·#792 | 钥匙总管理台账落树＋契约锁 | 钥匙 | 7e41d95 |
| 6 | 2026-11-20T20:30:07Z | capability-registry·M1·#788 | 归属界：能力登记＋系统区规则 | 归属界 | 48ec295 |
| 7 | 2026-11-20T21:13:42Z | zombie-revocations·M2·#794 | 作废批台账落树（GW dangling＋XRT retired） | 钥匙 | 9fd853c |
| 8 | 2026-11-20T23:21:30Z | wall-guard·M3·#795 | 面墙守卫落树＋SYS-SCRIPTS 增登 | 归属界 | b03d464 |
| 9 | 2026-11-20T23:49:07Z | doc-lane 案 F4·#796 | 台账行号重锚＋lane 合并闸语义 | 归属界＋闸 | 5841f8c |
| 10 | 2026-11-21T01:19:06Z | separation-matrix·M2·#793 | 消费矩阵＋A3 runbook 登记 | 登记 | 6126b80 |
| 11 | 2026-11-21T01:37:34Z | weld-batch-1·M3·#797 | 批1 执法验证留证 | 留证 | e2b22ad |

**census 判定：变更动作 11 笔＝回填条目 11 条，零漏账。**
口径：基线 `2b5de8f..` 本件 snapshot 之间落在 main 的闸/钥匙/归属界 commit 全量
（89dc573/7bdf40e/7e41d95/48ec295/9fd853c/b03d464/5841f8c/6126b80/e2b22ad 九笔）
＋GW/XRT 两笔机外动作（执行先于交付批落树，按动作时戳入账）。
排除项：#790（baseline-fingerprints 首版）CLOSED-unmerged 零落树不计；
在飞 #791（doc-lane F3，QG 判官＋key-registry 行号重锚）/ #799（批2 evidence 单件）/
批3/批4 分支——合入落 main 时按本格式追加，不在回填区预记。
本件落地（ledger 本体＋作废工具＋SYS-SCRIPTS 增登）即本 feature 的三笔变更动作，
随交付批 evidence 追加（见 §2 首三条）。

---

## §2 追加区（本件起，逐条入库即对账）

<!-- 本节由 scripts/key_revoker.sh 作废动作自动追加；人工收档按 §0 头格式追加 -->

- 2026-11-21T05:56:00Z｜gate-ledger-init｜gate-ledger-revoker·M4·#800｜本账（docs/governance/gate-ledger.md）｜开门账本体落树：append-only 五元组格式＋回填区 11 条＋census 对账表（11 笔=11 条零漏账）＋§2 追加区启用（作废工具自动追加落点）｜evidence：evidence/hardening-phase1-2026-11-20/gate-ledger-evidence-2026-11-21/
- 2026-11-21T05:56:00Z｜tool-land｜gate-ledger-revoker·M4·#800｜执法工具面（scripts/key_revoker.sh）｜钥匙一键作废工具落树：repo secret 删除＋hooks 条目退役两动作、作废后回读验证（缺席重试 3×2s）、自动追加双账、生产钥匙 guard list 拒绝（退出码 3）、不存在钥匙 fail-loud（退出码 4）、dry-run 零改动｜evidence：同上目录 01 号
- 2026-11-21T05:56:00Z｜boundary-add｜gate-ledger-revoker·M4·#800｜归属界（docs/specs/module-capabilities.toml SYS-SCRIPTS）｜syszone 增登 scripts/key_revoker.sh（8＋4）：全仓 100% 可解析保持，契约锁 test_syszone_covers_full_tree 同 PR 登记铁律｜evidence：同上目录


- 2026-11-21T06:04:51Z｜key-revoke｜gate-ledger-revoker（scripts/key_revoker.sh）｜钥匙面：REVOCATION_TEST_KEY repo secret｜一键作废执行；回读 gh secret list 缺席（在册 10 把）；动作细节见 key-ledger 同秒条目｜evidence：key-ledger.md 2026-11-21T06:04:51Z 行
- 2026-11-21T08:37:20Z｜gate-face-add｜ci-integration·M4·#804｜CI 检查闸（ci.yml guards job）｜面墙守卫接 CI 恒跑：guards job 新步骤 Module wall guard（:426，`python scripts/check_module_wall.py --full-repo`），push 腿与 PR 腿同一执行面恒执行，零 step 级条件门、零 continue-on-error，红经 ci-ok success-only 判定逐级上传不可合；回读=施工树全仓自检绿（836 件 unresolved=0）＋守卫执法探针红/绿复证（未登记新文件 exit 1／越界 import exit 1／复原 exit 0）＋契约锁定 tests/test_module_wall_ci_wiring.py 7 例；接线合入后的红线实证（违规探针 PR 红＋mergeStateStatus 非 CLEAN）随探针执行后另条追账；基线 a6fa14f，前置①doc-lane #791 ci.yml 文件面零交集实测放行｜evidence：evidence/hardening-phase1-2026-11-20/ci-integration.md
- 2026-11-21T12:10:00Z｜gate-probe-evidence｜attack-exam·M5（探针 PR #806/#808/#809/#811 正主四件）｜CI 红线实证（VAL-GATE-002 判据收口）：四种故意犯规探针 PR 各自 guards 红（Module wall guard 步 failure：run 44891269839/44891986891/44892936236/44894276886）→ ci-ok 红 → quality-gate 终局 failure → `mergeStateStatus=BLOCKED` 不可合；守卫判词 non-whitelisted-direct-import／unregistered-new-file／path-anchor-violation／rename 改界（全仓 unregistered＋changeset boundary-crossing-rename 双面）与犯规一一对应；弃单规程完成（四 PR 全 CLOSED-unmerged＋head 分支删除，`git ls-remote probe/*` 0 条）；#808 承载 ci-integration §2 条「接线合入后红线实证」义务（scrutiny r2 裁定由 M5 attack-exam 联动、closeout 承接回填）｜evidence：evidence/hardening-phase1-2026-11-20/attack-exam/（report＋case-1..4，#812 落树 01d07cb）；回填载体 evidence/ci-integration.md §5
- 2026-11-21T12:10:00Z｜probe-misfire-closed｜attack-exam·M5（误发 PR #807）｜探针误发弃单在案：#807 分支血缘事故（worktree 切分支继承前一犯规分支，diff 夹带两犯规，违反一 PR 一犯规纪律），全程未绿未合（CI 同型红灯）；处置=立即 CLOSED＋删枝＋从 origin/main 重切干净分支（正主 #808）；复盘规程「切分支一律 --detach origin/main 起步＋开 PR 前验 files 恰一犯规件」已入操作序｜evidence：attack-exam/case-2.md 误发记录段
- 2026-11-22T01:43:31Z｜boundary-add｜step3-b1-registry-cutover（第三步批1，squash 经 PR）｜归属界（docs/specs/modules.toml paths＋docs/specs/module-capabilities.toml entry/syszone）｜批1 登记改判：15 件入模块归属（M-SPEC×2/M-GOV×6/M-QG×3/M-CAP×1/M-OBS×1/M-TIERS×2，执法面从 syszone 单面升格 import＋path-anchor 双面）＋执法 entry 两处（M-QG＋scripts/check_doc_lane.py、M-SPEC＋scripts/check_module_wall.py）＋termination-record 改档 SYS-EVIDENCE 精确条目＋SYS-SUBSTRATE/SYS-LIBRARY 区删除（10→8 区）＋SYS-GITHUB-OPS/SYS-SCRIPTS 前缀收缩＋六存续区五要素 charter＋pr-420 两件退役（见下条 retirement）；回读：契约测试五件全绿（130 passed）＋守卫 --full-repo 869 件 unresolved=0 violations=0＋守卫 --references ci.yml 零违规＋负向探针红（exit 1，unresolved=1）→绿（exit 0）留证＋快照活锚 17 件落 evidence/step3-modularization/baseline-fingerprints/（SNAPSHOT_DIR 同批重锚；历史两锚 sha256 逐件与批前一致零触碰）；施工期事故与修复：无参数调用 hardening_baseline.py 曾按 DEFAULT_OUTPUT_DIR 覆盖历史锚 8 件，即刻自锚前 sha256 清单 git checkout HEAD 逐字节复原（35/35 对平），活锚重算改显式 --output-dir 执行｜evidence：evidence/step3-modularization/batch1/
- 2026-11-22T01:43:31Z｜retirement｜step3-b1-registry-cutover（第三步批1，同 PR）｜退役件（owner-merge-pr-420-bypass-droid.sh＋.github/pr-420-owner-unblock.md）｜pr-420 --admin 回退残留两件 git rm 出树；回读：git ls-files 两路径零命中＋登记契约 test_b1_retired_pr420_files_absent 锁缺席；分仓退役登记（actions/branch-cleanup/branch_cleanup_retired.txt 为合并腿退役清单，两件非合并腿分支故不登记）；登记侧 SYS-GITHUB-OPS/SYS-SCRIPTS 对应前缀同批移除（退役件不出现在剩余未归属面）｜evidence：evidence/step3-modularization/batch1/05-diff-filelist.txt
- 2026-11-22T03:49:00Z｜boundary-add＋zone-delete｜step3-b2-merge-cluster-cutover（第三步批2，squash 经 PR）｜归属界（docs/specs/modules.toml paths＋docs/specs/module-capabilities.toml entry/syszone/direct_connection）｜批2 登记改判：同族耦合团 9 件入模块（board-sync.yml＋board_sync_parse.py＋selfheal-bootstrap.yml＋exception-catcher.yml＋exception_catcher.py→M-MERGE；droid-frontdoor.yml＋frontdoor_parse.py＋.github/task/droids/developer.md→M-CAP；check_zero_red.sh→M-QG 并入 entry 面 ci.yml:713 消费化解）＋SYS-GITHUB-OPS/SYS-SCRIPTS 两区删除（8→6 区）＋既有缝 board-sync-frontdoor-inline-parse reason 归属后改写（去「同在系统区」表述，M-MERGE/M-CAP 同族语义）＋evidence 补 selfheal-bootstrap.yml:73 拉取锚；EXPECTED_DIRECT_IDS 恒 9 条（D9 不新增缝）；PR diff 文件集仅两 TOML＋契约测试＋evidence＋gate-ledger，零 workflow 文件本体（VAL-CROSS-001 面内）；回读：契约测试五件＋功能面六件全绿（842 passed, 1 skipped 平台性）＋守卫 --full-repo 895 件 unresolved=0 violations=0（resolved module=188 syszone=707，改判 9 件迁移计数吻合）＋守卫 --references 五 workflow（ci/board-sync/selfheal/frontdoor/exception-catcher）全零违规＋负向探针红（exit 1，unresolved=1）→绿（exit 0）留证＋快照活锚 --ref HEAD 重算 17 件（锚 3302779）＋历史两锚 35 件 sha256 与批前逐件一致零触碰｜evidence：evidence/step3-modularization/batch2/
- 2026-11-22T07:55:00Z｜boundary-add＋zone-shrink｜step3-b3-cli-facade-closeout（第三步批3 收口，squash 经 PR）｜归属界（docs/specs/modules.toml paths＋docs/specs/module-capabilities.toml entry/syszone）｜批3 登记改判：src/infra_core/cli.py→M-EVO 门面（modules.toml M-EVO paths 增精确条目＋capabilities.toml M-EVO entry 同批登记；test_cli/test_venv_create/test_gh_proxy_contract 三件特征化测试入 M-EVO guard_test）＋SYS-SRC 收缩为包身份区（prefixes 仅剩 src/infra_core/__init__.py＋src/infra_core/py.typed 两件，charter 五要素终态改写，6 区为终态）＋modules.toml 头注「未登记面」表述清零（登记实态与文档一致：16 模块 paths＋6 系统区覆盖全仓 100%，第三步系统区 10→6 终态达成、21 件改判全部完成）＋收档包五件落 evidence/step3-modularization/closeout/（功能清单及映射正式版／16 模块保留扩展决策／职责接口数据依赖契约汇编／分批记录测试 CI 证据例外风险／第四步输入清单三态区分，明文第三步完成≠第四步完成）；回读：里程碑门 14 文件契约＋功能面＋cli/venv/gh_proxy 全绿（863 passed, 1 skipped 平台性）＋守卫 --full-repo 918 件 unresolved=0 violations=0（resolved module=189 syszone=729，cli.py 迁移计数吻合）＋守卫 --references ci.yml/pyproject.toml 零违规＋负向探针红（exit 1，unresolved=1，scripts/ 新文件判词 unregistered-new-file）→绿（exit 0）留证＋快照活锚 --ref HEAD（50a1d97）终态重算 17 件＋历史两锚 35 件 sha256 与批前逐件一致零触碰＋累计三批 diff 面核查（VAL-CROSS-001）：三批 squash 合并 diff 并集 39 件 ⊆ 两 TOML＋契约测试＋evidence＋gate-ledger＋退役两件，零 workflow 本体零脚本逻辑（de698c1..main 直 diff 会夹带并发 QG 修复 PR #817/#820，故按三批并集口径取证）＋守卫与 module_wall 测试零 diff（VAL-CROSS-002）｜evidence：evidence/step3-modularization/batch3/
- 2026-11-22T19:35:00Z｜boundary-add＋zone-shrink＋seal-refresh｜step4-b3-syszone-narrowing-single-source（第四步 B3 兜底收窄与单源化，squash 经 PR）｜归属界（docs/specs/modules.toml paths＋docs/specs/module-capabilities.toml syszone/external_faces/seam_review/pending_exceptions＋守卫 scripts/check_module_wall.py＋共享解析器 scripts/module_resolution.py）｜B3 批登记改判：SYS-DOCS 26 件逐件改判入模块 paths（D7 兑现：architecture→M-SPEC、hotfix-verdict/4a/emergency/rollback/readiness/cutover-autopsy/phase4-legacy/governance 模板→M-GOV、prt-audit/cancel-on-pr-closed→M-HEAL、norms-gap→M-DAR、exception-inventory/labels/escape-hatch/branch-cleanup 模板→M-MERGE、runner-criteria/fullstack-plan/actionlint 模板→M-TIERS、FINAL-PLAN→M-QG、consumer-onboarding/scan/heartbeat 模板/roadmap 两件→M-EVO、cli-reference→M-RPACK；逐件消费锚画像 evidence/step4-api-wall/b3/01-assignment-record.md；docs/guides/evolution-inflight-pr-cap.md 第三步已在 M-CAP paths 零重复）＋SYS-DOCS 收缩为纯语义通配区（charter 终态改写，零在册件）＋SYS-CF/SYS-ROOT 对外面收缩为 [external_faces] 可判定条目（五键 3 条，SYS-ROOT .md 通配边界成文）＋9 缝逐条复审 [seam_review] 五要素（全 maintain，复审条件逐条成文——以前允许不永久继承）＋SYS-LIBRARY 豁免死条目清理＋豁免区反向校验（死区 id→环境错误 exit 2 fail-loud）＋[pending_exceptions] 暂留例外登记簿（mpub-resolver-single-source 五要素：publish_findings 报批暂留，报批包 evidence/step4-api-wall/b3/04-approval-pack-mpub-resolver.md，本批零触碰 droid-review 代码）＋归属解析单源化（scripts/module_resolution.py 共享解析器 stdlib-only；守卫 resolve/_owner_of_path＋hardening_baseline.resolve_owner 三处委托；三方全树对平测试常驻；平手裁决择先登记者胜＝架构 §4 择定，test_tie_break_is_first_declared_module_id 断言由字典序适配为声明序——真树无平手两口径全量等价）＋混合变更守卫（--changes 新判词 mixed-registry-change：登记/守卫面×功能面双现无显式声明即红；声明=变更集文件注释行 wall-registry-change: true；三态 CLI transcript 落证）＋seal 活锚重算（--ref HEAD 规程，covered 189→216，锚 9694ffa 口径；历史两锚 35 件 sha256 与批3 清单逐件一致零触碰）；回读：里程碑门 275 passed（契约五件＋B1 symbol 48＋B2 collab 59＋B3 新件 22）＋守卫 --full-repo exit 0（files=954 resolved module=216 syszone=738 unresolved=0 violations=0）＋真树负向探针红（unregistered-new-file exit 1）→绿 transcript＋混合守卫三态红/过留痕/零判词 CLI 判例＋ruff check/format 全绿＋mypy --strict scripts 三件绿；契约测试适配零削弱断言（TOP_LEVEL_KEYS＋B3 三键同批／stdlib 判定放行仓内裸脚本／probe-tree 基座补拷段合入后冗余／平手判例适配理由入 docstring）｜PR：#830 https://github.com/hdot123/infraro-core/pull/830 ｜evidence：evidence/step4-api-wall/b3/
- 2026-12-03T06:36:03Z｜key-revoke｜gate-ledger-revoker（scripts/key_revoker.sh）｜钥匙面：G06_PROBE repo secret｜一键作废执行；回读 gh secret list 缺席（在册 1 把）；动作细节见 key-ledger 同秒条目｜evidence：key-ledger.md 2026-12-03T06:36:03Z 行
- 2026-12-03T14:22:00Z｜key-revoke-erratum｜fix-g06-probe-ledger-erratum（勘误只追加，原行保留不删）｜上一行（2026-12-03T06:36:03Z key-revoke｜G06_PROBE）为沙盒桩运行产物勘误：该行由 M2 live 面沙盒验证产生——PATH 桩假 gh（零真调用，calls.log 实证 mock 链 secret list→secret delete G06_PROBE→secret list→secret list），脚本默认双账路径（GATE_LEDGER_FILE/KEY_LEDGER_FILE 未覆写）致桩运行的台账输出写入真仓两账，随 PR #946（squash 3f31cac）误入 main。勘误声明三件事：①该行非真实作废执行，无任何真 GitHub secret 动作发生（gh 全程为 PATH 桩）；②G06_PROBE 从未作为 repo secret 存在——从未在 docs/specs/key-registry.toml 在册、从未入 scripts/key_revoker.sh GUARD_LIST 生产钥匙名单、从未在真 gh secret list 出现；行内「在册 1 把」回读数是桩假 gh 返回值，非真仓库状态；③上一行与 key-ledger 同秒行按 append-only 铁律原样保留作勘误对象引述，真实钥匙台账状态以 docs/specs/key-registry.toml 为真源。防复发教训在案：沙盒运行带台账自写面的脚本须 HOME/PATH 隔离且台账输出环境变量（GATE_LEDGER_FILE/KEY_LEDGER_FILE）重定向至沙盒路径——桩只拦截 gh，不拦脚本自身的文件写入。本勘误经 scrutiny r1 阻断项裁定（fix-g06-probe-ledger-erratum）落账｜evidence：/tmp/m2-g06-stub/calls.log（scrutiny r1 synthesis 转录）＋PR #946 diff 行 88 勘误对象＋key-ledger.md 2026-12-03T14:22:00Z 同刻勘误行
- 2026-12-06T00:00:00Z｜registry-census-record｜route-module-phase9-p1（登记映射收编，PR 待开）｜登记映射面（docs/specs/module-capabilities.toml 头部声明行；16 模块 paths/封印零改动）｜第九阶段 P1 44 ID 逐行映射留账：36 行公开的 entry/符号 api/direct_connection seam/事件五要素已命中（不重复登记）、5 行按 P0 例外表原样排除（TD-14 休眠/TD-20 已删除/MR-07 受阻/MR-09 系统区/ET-11 已退役）、3 行在跑仓外件（TD-10 路由配置/ET-06 launchd plists/ET-07 hooks 路由）不在例外表按待裁 #1 呈裁不发明登记，0 新登记键；回读=守卫 --full-repo exit 0 unresolved=0 violations=0（files=1245）＋四契约测试 154 passed＋len==16 两锁仍绿；变更仅头部声明行，键/缝集合/锚值零变更；纯登记面不触发 owner-only 工作流（边界按待裁 #21 披露）｜evidence：共享文件夹 p1/mapping-table.md（44 行 ID→宿主→归属→登记态→目标键→锚）＋p1/01-check-module-wall-before.out＋p1/02-focused-pytest-before.out
- 2026-12-06T02:47:04Z｜seal-reanchor｜route-module-phase9-p1-seal-reanchor（裁定 2026-12-06 ①立即重锚）｜封印面（M-GOV 与 M-SPEC 双模块指纹＋汇总锚点）｜封印重锚：M-GOV+M-SPEC 双模块指纹随 #962 合入再锚（#962 两个改动文件分别入两模块封印：本留账文件旧 sha f2a3de46…→0f14a4e4…、规格登记文件旧 sha 1c64e50d…→新 sha）；裁定 2026-12-06 ①立即重锚；resolved_commit 前进；先例 27d5449（随链封印再生：以施工实现 commit 树取指纹、summary ref/resolved_commit 随链前进）同款；回读=重锚后 --verify --ref <锚点 commit> rc=0（提交树内跑，堵住未提交 HEAD 盲区）＋守卫 --full-repo unresolved=0＋四契约测试全绿；append-only 既有条目零改写，本条先于指纹再生落账以保证新 sha 入锚｜evidence：裁定 2026-12-06 ①立即重锚（workstream 共享台账 promise/消息）＋27d5449 先例＋共享交付物 p1/handoff.md 重锚节

- 2026-12-06T04:08:54Z｜registry-reanchor｜route-module-phase9-p3（P3 失败面处置落地件；裁定 #6 登记册更正＋裁定 #1 三件仓外件存在性登记）｜封印面（M-GOV 指纹＋汇总锚点随链前进）｜外部件登记册 E7「零 diff」失实更正为「已漂移／仓为真源」（1448 vs 1566 行）＋TD-10/ET-06/ET-07 三件仓外件存在性登记补齐；登记册属 M-GOV 封印管辖面，故随链重锚：先 commit 登记册更正 a1f0d3b 作取指纹锚→本留账恰一条→按 #964 先例以 --ref <锚> 重生成 M-GOV 指纹＋summary.json，resolved_commit 前进；回读=提交树内 --verify --ref HEAD rc=0＋P2 双端探针 3 passed（工作树登记面与指纹一致）＋守卫 --full-repo unresolved=0 violations=0＋四契约测试绿＋宪法完整性 13 passed；append-only 既有条目零改写，本条先于指纹再生落账以保证新 sha 入锚｜evidence：共享交付物 p3/failure-surface-disposition.md（83 条去向 77/4/2）＋p3/probe-frames/（重锚帧＋零命中帧）＋裁定 2026-12-06 #6/#1＋#964 先例

- 2026-12-06T05:13:53Z｜registry-reanchor｜registry-e4-workers-complete（大哥遗留裁定 #3＝①账号3 workers 补全入册）｜封印面（M-GOV 指纹＋汇总锚点随链前进）｜外部件登记册 E4 行补  ×1（账号3 live 实测 3 件 vs 册面 2 件；），账号面与云面对平计数同步 2→3／9→10；登记册属 M-GOV 封印管辖面，故随链重锚：先 commit 登记面 3546d4c 作取指纹锚→本留账恰一条→按 #964/#966 先例以 --ref <锚> 重生成 M-GOV 指纹＋summary.json，resolved_commit 前进；回读=提交树内 --verify --ref HEAD rc=0＋P2 双端探针 3 passed＋守卫 --full-repo unresolved=0 violations=0＋四契约测试绿＋宪法 13 passed；append-only 既有条目零改写，本条先于指纹再生落账以保证新 sha 入锚；其余四件遗留裁定（#2=②/#4=①/#8=②/#17=①）零施工动作只落台账｜evidence：裁定 2026-12-06 遗留四件落字（promise.md）＋#964/#966 先例＋共享 p3/followup-e4/ 帧

- 2026-12-06T05:14:13Z｜registry-reanchor-erratum｜registry-e4-workers-complete（append-only 勘误，原行保留不改写）｜封印面（留账文字订正，不改指纹锚语义）｜上一条 2026-12-06T05:13:53Z registry-reanchor 留账中，worker 名与证据锚因 shell 反引号展开被吞：正确载体为 `droid-test-gateway`（账号3 第三件 worker），证据锚 `library/census-gotchas.md:10`；本条仅补足该两处字面，动作、锚 commit 3546d4c、回读判词与 evidence 指针均不变；append-only 铁律原行照留，指纹再生以本条提交树为新锚｜evidence：裁定 2026-12-06 遗留裁定 #3＝①＋共享 p3/followup-e4/erratum-line.txt
- 2026-12-08T17:10:50Z｜seal-reanchor｜fix-layout-audit-suppress-consume（裁定 2026-12-08 CI 红修复、按 #964 先例重锚）｜封印面（M-SPEC 与 M-RPACK 双模块指纹＋汇总锚点）｜本 PR 的登记面文件 state_reads 增补与引擎单文件改动分别落入 M-SPEC（docs/specs/）与 M-RPACK（src/infra_core/packs/）封印管辖，live tree 双端探针红；裁定区分：hardening_baseline verify 的 pre-existing 红（快照钉旧 ref 89dc573e）不在本 PR 处理，本条只处理本 diff 引起的 live tree drift；重锚范围严格限定两模块，其余 14 模块指纹零触碰；回读=重锚后 --verify --ref <锚点 commit> rc=0（提交树内跑）＋双端探针全绿＋守卫 --full-repo unresolved=0 violations=0；append-only 既有条目零改写，本条先于指纹再生落账以保证新 sha 入锚｜evidence：CI 红帧（test_api_collab_contract state_reads + test_seal_registry_drift_contract live tree）＋#964 先例（57365cd 留账 → 2dcecb2 重锚）

- 2026-12-08T18:08:07Z｜seal-reanchor｜release-please-0.35.0（裁定 M-REL 封印重锚、按 #964/#979 先例）｜封印面（M-REL 与 M-GOV 双模块指纹＋汇总锚点）｜触发源仅为发版 PR #980 的入口文档两行镜像 pin 同步（v0.34.0→v0.35.0）；该 pin 不在 release-please bump 面，属发版 PR 必要内容修正，源头缺口另立治理单。留账先于指纹再生落账以保证新 sha 入锚；重锚范围严格限定 M-REL（README pin 所属模块）与 M-GOV（本留账文件管辖模块），其余模块零触碰；回读=提交树内 --verify --ref HEAD rc=0＋pin 契约 2 passed＋封印双端探针全绿；append-only 既有条目零改写｜evidence：裁定 2026-12-09 orchestrator M-REL 重锚授权＋#979 轮 c51976af/66bb48e2 先例＋CI 红帧 test_seal_registry_drift_contract（M-REL files/sha256 漂移）
