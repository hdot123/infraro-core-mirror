# VAL-P8-T1 · 文件内第二道锁全覆盖（34 件逐一核 + 无锁件加锁默认停）

**病单**：T1「已停」普遍只靠页面一层（H4/H5/H6/H7 承接面）；反例样板=board-sync（vars 门控、默认不设不跑）。
**裁定依据**：大哥精准批（2026-11-07 夜）；批3 红线「批内已停件只加锁不启用」。

## 一、34 件锁清单表（页面态 / 文件锁态 / vars 现值，2026-11-08 实测）

页面态取自 `gh api repos/hdot123/infraro-core/actions/workflows`（2026-11-08）；vars 现值取自 `gh api actions/variables`（20 个，同日）；文件锁态=本批施工后 main HEAD 工作树 rg 实锚。

| # | workflow（文件） | 页面态 | 文件锁态 | vars 现值 | 判定 |
|---|---|---|---|---|---|
| 1 | ci.yml | active | 无锁（常驻主干，未停不适用） | — | 过关（豁免类） |
| 2 | qa.yml | active | 无锁（常驻主干，未停不适用） | — | 过关（豁免类） |
| 3 | quality-gate.yml | active | 无锁（合并门本体，未停不适用；病单低项记名观察） | MAX_QG_RERUN_ATTEMPTS 缺省 | 过关（豁免类） |
| 4 | board-sync.yml | active | ✅ 双 job `BOARD_SYNC_ENABLED` 门（既有样板） | **enabled**（在役） | 过关 |
| 5 | droid-frontdoor.yml | active | 无锁（前门本体，在役过关项；六道闸即门面） | FRONTDOOR_TEAM_ACTORS=hdot123 | 过关（豁免类） |
| 6 | droid-task.yml | active | 无锁（执行器本体，在役；H1/M2/M3/M5 批1 已加固） | — | 过关（豁免类） |
| 7 | **droid-review.yml** | **disabled_manually** | ✅ **本批新增** `DROID_REVIEW_ENABLED`（五 job 全门：kick/preflight/聚合/auto-resolve；聚合 always() 显红语义保持） | 未设（=停） | **已停=双因子** |
| 8 | droid-review-lead.yml | active（reusable，无独立触发面） | 守卫单源 reusable（经 droid-review 文件锁间接受控） | LEAD 族参数 vars | 过关（reusable 豁免） |
| 9 | **droid-review-watchdog.yml** | active | ✅ WATCHDOG_KILL_SWITCH 五 job（本批 P8-T5 改 fail-closed 定向） | **enabled**（=停〔止血停位〕；未设=停；唯一开位=非 enabled 值如 disabled。批0 翻值+本批双因子。〔scrutiny r1 勘误：原稿「=未设即停」漏 enabled 停位、暗指 enabled=开，倒置——见形制铁律勘误〕） | 已停=双因子（文件锁+翻值） |
| 10 | droid-review-watchdog-handlers.yml | active（reusable） | ✅ **本批新增** 双 handler job 接 `WATCHDOG_KILL_SWITCH` 全局门 | （承上） | 已停=双因子（随 caller 门） |
| 11 | **auto-merge.yml** | **disabled_manually** | ✅ **本批新增** caller job `AUTO_MERGE_ENABLED` 门（VAL-GATE-106 同位；pipeline reusable 本体不加门，M13 归刀位） | 未设（=停） | **已停=双因子** |
| 12 | auto-merge-pipeline.yml | active（reusable） | 无独立锁（触发面归 caller；fail-open 两处=病单 M13 记名刀位） | ENGINE_CONSUMERS | 过关（reusable 豁免） |
| 13 | **merge-board.yml** | **disabled_manually** | ✅ `MERGE_BOARD_ENABLED == 'enabled'`（形制既有正确——普查在案「问题在现值不在形制」） | **disabled**（批0 翻值） | 已停=双因子 |
| 14 | **pr-queue-controller.yml** | **disabled_manually** | ✅ `PR_QUEUE_KILL_SWITCH`（本批 P8-T5 改 fail-closed 定向） | **enabled**（=停〔止血停位〕；唯一开位=非 enabled 值如 disabled。〔scrutiny r1 勘误：原稿「=未设即停」倒置〕） | 已停=双因子（文件锁+翻值） |
| 15 | **evolution-scan.yml** | **disabled_manually** | ✅ **本批新增** `EVOLUTION_SCAN_ENABLED`（宿主仓直触腿；workflow_call reusable 腿放行——消费仓契约面） | 未设（=停） | **已停=双因子** |
| 16 | **evolution-heartbeat.yml** | **disabled_manually** | ✅ **本批新增** `EVOLUTION_HEARTBEAT_ENABLED`（同上形制） | 未设（=停） | **已停=双因子** |
| 17 | **evolution-governance.yml** | **disabled_manually** | ✅ **本批新增** `EVOLUTION_GOVERNANCE_ENABLED`（governance job 全门） | 未设（=停） | **已停=双因子** |
| 18 | branch-cleanup.yml | active | 无内部开关（在役合法；M5 同型权限面批1 已收 read；删除实权在钉版 action=M14 刀位） | BRANCH_AGE 三件 | 过关（豁免类） |
| 19 | infra-watch.yml | active | 无总闸（判定 A/B 巡查本体在役合法；判定 C 供血腿批2 M8 已断——`MERGE_BOARD_ENABLED` 门 skipped） | MERGE_BOARD_ENABLED=disabled | 过关（M8 承接） |
| 20 | actions-budget-guard.yml | active | 无锁（在役合法；T5 缺口化本批落地） | — | 过关（豁免类） |
| 21 | setup-labels.yml | active | 无锁（在役合法；M9 零播种已落地） | — | 过关（豁免类） |
| 22 | publish-pypi.yml | active | 无锁（在役；OIDC 门面=M15/M17 归批4） | — | 过关（豁免类） |
| 23 | release-announce.yml | active | 无锁（fire-and-forget 设计自述；M17 定谳面） | — | 过关（豁免类） |
| 24 | **release-please.yml** | **disabled_manually** | 无文件锁（病单低项自记「无 kill switch」——本批**不加锁**：发布面编排件，M17 定谳与刀位清单承载其终态，批3 只锁「审查/进化/老三件」裁定面） | — | 页面单因子（残余→批4 刀位记名） |
| 25 | droid-autofix.yml | active | ✅ `AUTOFIX_AUTO_ENABLED`（auto 路径四重门，既有） | **false**（=停，2026-09-12 翻值） | 已停=双因子（auto 腿） |
| 26 | engine-consumer-audit.yml | active | 无锁（周审计在役合法；M18/M19 刀位） | — | 过关（豁免类） |
| 27 | gate2-cross-repo-inspection.yml | active | 无锁（advisory 不阻断；刀位记名） | — | 过关（豁免类） |
| 28 | check-runner-ip.yml | active | 无锁（只读工具面） | — | 过关（豁免类） |
| 29 | h0-diag-probe.yml | active | 无锁（一次性探针残名——病单普查已定性「已删文件残名」，删除提交归批4 未核桶） | — | 残名（批4 记名） |
| 30 | m6-gate-probe.yml | active | 无锁（同上残名） | — | 残名（批4 记名） |
| 31 | CodeQL | active（平台功能） | 不适用（平台面，非仓内 yml） | — | 平台面豁免 |
| 32 | Dependabot Updates / Dependency Graph | active（平台功能） | 不适用 | — | 平台面豁免 |
| 33 | Copilot cloud agent | active（平台功能） | 不适用 | — | 平台面豁免 |
| 34 | （名单比仓内文件多 7 个的余额）= 上述平台功能 4 + 残名 3，无独立资产 | — | — | — | 普查口径闭合 |

**34=30 仓内 yml 对应 Actions 名单条目 + 4 平台功能**（普查口径：名单 34 条、仓内 yml 27 文件、7 差额=4 平台+3 残名，与病单普查附表一致）。

## 二、无锁件加锁落点（本批施工面，六文件）

| 文件 | 锁变量 | 形制 | 未设行为 |
|---|---|---|---|
| droid-review.yml | DROID_REVIEW_ENABLED | `(vars.X \|\| '') == 'enabled'` 前置于 4 个直接 job 的 if（聚合 job 保持 always() 头位=显红语义不变） | 停 |
| evolution-scan.yml | EVOLUTION_SCAN_ENABLED | 同形制 `\|\| workflow_call` 放行 reusable 腿 | 停（直触腿） |
| evolution-heartbeat.yml | EVOLUTION_HEARTBEAT_ENABLED | 同上 | 停（直触腿） |
| evolution-governance.yml | EVOLUTION_GOVERNANCE_ENABLED | 全门单表达式 | 停 |
| auto-merge.yml | AUTO_MERGE_ENABLED | caller job if 求值（VAL-GATE-106：github 事件上下文只在 caller） | 停 |
| droid-review-watchdog-handlers.yml | WATCHDOG_KILL_SWITCH（复用全局） | `inputs.mode == '<mode>' && (vars.WATCHDOG_KILL_SWITCH \|\| 'enabled') != 'enabled'` | 停（reusable 无独立页面开关，全局门是第二因子唯一落点） |

**形制铁律**：停默认件一律 `(vars.X || '') == 'enabled'`（未设=停）；禁 `!= 'enabled'` 裸形态（未设=跑，T5 改向面）。kill-switch 族（watchdog/queue-controller）反向表达为 `(vars.X || 'enabled') != 'enabled'`（**未设=停、显式 enabled=停〔止血停位〕、唯一开位=任何非 enabled 值如 disabled**）——三态全表：只有显式设非 enabled 值才开。〔勘误 2026-11-08，scrutiny r1〕本铁律原稿括注「显式 enabled=开」为倒置：`(vars.X || 'enabled') != 'enabled'` 对 enabled 求值为假→skip（停）；非 enabled 值求值为真→门过。先例对齐 `pr-queue-controller.yml:33-36`。

## 三、「已停」双因子终态核对（本批后）

- 页面+文件+vars 三态一致的件：droid-review（页停/锁停/未设）、auto-merge（页停/锁停/未设）、merge-board（页停/锁形制/disabled）、evolution 三件（页停/锁停/未设）。
- 翻值+文件锁双承载的件（页面本就 active）：watchdog（vars=enabled 即停位〔enabled=止血停位，scrutiny r1 勘误后语义〕）、queue-controller（同）——双因子=文件锁方向改向 + 批0 翻值。
- droid-autofix auto 腿：vars=false + 四重门（既有）。
- 页面单因子残余：release-please（本批不加锁依据见上表 #24；批4 刀位承载）。

## 四、宪法 1.2(c) 合规记录

watchdog/handlers/evolution 三件属宪法两层资产：本批未删除任何断言，`test_governance_constitution_integrity.py` 与 `test_droid_review_watchdog_contract.py` 按「新形态是预期的」同步改写（handlers 锁门四段相等形态、evolution 锁在位+reusable 放行断言）。依据=大哥精准批（2026-11-07 夜 mission AGENTS.md 批3 范围裁定）；变更是「加锁默认停」非「禁用/削弱」——触发器与接口全开保持，真跑能力经 vars 显式翻值恢复（同 D-1「护栏在位」语义）。

## 五、测试与验证记录（2026-11-08 本机）

- 新增 `tests/test_p8_t1_file_locks_contract.py`：11 passed（五 job 锁门/门序/锁形制铁律/evolution 锁+reusable 放行/merge-board 形制基线）
- `test_governance_constitution_integrity.py` 13 passed、`test_droid_review_watchdog_contract.py` 36 passed、`test_evolution_scan_heartbeat_workflow.py` 26 passed、`test_auto_merge_workflow_contract.py` 48 passed、`test_h1_alwayscheck_earlyexit.py` 50 passed（聚合 if 五段相等含锁门）
- `actionlint` 全仓 clean（exit 0）
- vars 现值 live 复核：DROID_REVIEW_ENABLED/EVOLUTION_SCAN_ENABLED/EVOLUTION_HEARTBEAT_ENABLED/EVOLUTION_GOVERNANCE_ENABLED/AUTO_MERGE_ENABLED 均**未建档**（=未设=停，锁默认停语义生效）；不建档是有意态——建档 enabled 即启用，与「只加锁不启用」红线互斥。

## 六、镜像

仓内镜像：`evidence/p8/batch3-system-locks/VAL-P8-T1.md`（本文件同文）。
