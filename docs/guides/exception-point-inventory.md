# 异常点位清单 — 全仓 workflow 失败承接普查（m1）

归属：异常承接机制补全 mission（m1-inventory）。本清单是对全仓 workflow 异常/失败点位的普查落仓，供 m2 统一承接件施工与后续裁定引用。
复核基准：main@5a6228d（2026-11-10，与 origin/main 同步时点），全部 file:line 锚点均按该 tip 复核，非仅底稿转录。
普查范围：GitHub Actions API 返回 36 个 workflow 名 = 仓内 `.github/workflows/` git 跟踪 28 件 + 一次性探针/已删文件残名 4 件 + 平台自带 4 件（§1）。

---

## 1. workflow 全景核对（底稿 vs main tip）

底稿称"30 workflow"。对 main tip 复核后的准确口径：

| 桶 | 数量 | 明细 |
|---|---|---|
| `.github/workflows/` git 跟踪文件 | 28 | 见 §2 全表 |
| 一次性探针/已删文件残名 | 4 | `check-runner-ip.yml`、`h0-diag-probe.yml`、`m6-gate-probe.yml`、`metric-failtest.yml`——文件已不在 main tip（`git cat-file -e` 证实），API 残留 state=active；前 3 件 P8 普查已定性「已删文件残名、删除提交不可达」（evidence/p8/batch3-system-locks/VAL-P8-T3.md），metric-failtest 同类残名 |
| 平台自带（不在仓 workflows/ 目录） | 4 | Copilot cloud agent、Dependabot Updates、Dependency Graph、CodeQL（dynamic/ 平台管理路径） |

核对命令与结果：`gh api repos/hdot123/infraro-core/actions/workflows` → total_count=36，其中 `disabled_manually` 8 件（§8 名单）。**勘误（m2 施工随附，2026-11-10）：初版此句「active 26 件 = 28 文件中活跃 22 + workflow_call reusable 4」系 API 分页假象——不带 `per_page` 只返回前 30 条，恰截为 22+8，静默丢平台件。实际口径 active 28 = git 跟踪活跃 20 + 残名 4 + 平台件 4（API total_count=36 = active 28 + disabled_manually 8）；m2 schedule 对账以 `git ls-files .github/workflows/`（28 件）为准，不用 API 列表（防收养残名）。**残名 4 件非本清单承接对象（无文件无运行面），m2 schedule 扫描按 git 跟踪文件清单对账，天然不误接。

---

## 2. 全部活跃 workflow 失败点位清单（18 点）

定级口径：**无**＝无任何承接；**部分**＝有 handler 但缺口明确（列缺口）；**有卡承接**＝立卡/留痕/恢复闭环达标。辅助标注：〔通知只留痕〕＝仅 PostHog/告警事件、不立卡不流转；〔已达标免接〕＝既有承接已满足本 mission 承接标准（§7）；〔不承接〕＝噪声/禁用面（§8）。

| # | 失败点位 | workflow | 触发面 | 现有 handler | 定级 | 缺口 / 备注 |
|---|---|---|---|---|---|---|
| 1 | PR 阶段 CI job 红 | ci.yml | pull_request[main] | ci-ok 聚合红拦合并（ci.yml:556）；watchdog cancel-on-ci-fail 砍在途 review（droid-review-watchdog.yml 职责 2） | 部分 | PR 阶段自愈面存在（watchdog/unlock-rerun/rerun-infra，见 §5；autofix 腿 2026-11-15 退役，见 §5 退役注），但自愈未消的红无人立卡 |
| 2 | main push 后 CI job 红 | ci.yml | push[main] | 无——无立卡、无通知、无重跑 | 无 | 必入点位① |
| 3 | ci-ok 零红聚合被同 SHA 红 check 污染（标本：2026-11-10 07:18 "Execute droid task" 经 repository_dispatch 落 main tip SHA） | ci.yml + scripts/check_zero_red.sh:83 | ci-ok `if: always()` + zero-red scan | 无——排除名单仅 4 名（ci-ok/quality-gate/droid-review/Notify CI complete〔历史名，对应 job 已 2026-11-11 退役〕），污染红直传 ci-ok→QG FAILURE | 无 | 必入点位⑤；恢复路径＝同 SHA 上 droid-task 重跑绿或新 commit 落地（per-name latest-instance 语义） |
| 4 | QG 真 FAILURE（非 infra 签名类） | quality-gate.yml | workflow_run[CI,QA completed] + pull_request | board-sync rerun-infra 只重跑 infra 签名失败（HTTP 5xx/timeout/judge reason，board-sync.yml rerun-infra job，上限 2 次）；unlock-rerun 只处理 NOT_READY（quality-gate.yml:60-98，「真 FAILURE 永不自动 rerun」） | 部分 | 真 FAILURE 除签名类重跑外无人管（16h 样本 QG×50 多为传导红落此空档）；必入点位② |
| 5 | QA nightly full-regression 红 | qa.yml | schedule `0 2 * * *`（qa.yml:31） | 无——full-regression 刻意不在 qa-ok needs（qa.yml:343-345「nightly red is known pre-existing pattern」） | 无 | 文件内零 failure() 分支；夜红既不拦合并也无人承接 |
| 6 | 执行器 execute 步失败 | droid-task.yml「Failure fallback (Unified failure catcher)」（2026-11-10 m2 并轨：旧「create Issue」腿退役为薄壳拦截告警） | repository_dispatch[droid-task] 主腿 | 统一承接件（exception-catcher.yml workflow_run＋schedule）：指纹含 task_id/kind（采集面读失败日志 env 转储两代键族）、xc-frame 计数、恢复/升级、标签 `automation`+`infra-failed`；存量 legacy 卡由写面双闸②（search_title_task_id 标题认源）并入 | 已接（m2 并轨单一事实源） | 旧腿语义全量移交承接件；Validate/cast-stamp/inflight-cap 步红由 workflow_run completed 事件面覆盖（不再仅 execute.outcome 腿） |
| 7 | 执行器并发丢弃 run（pending 溢出） | droid-task.yml:61-77（team 组并发 + cancel-in-progress: false） | 溢出 run 不启动任何 job | 承接件 schedule 对账面（盲区①）：非 completed 超龄 run 按「Execute droid task」指纹统一立卡（task=None；旧兜底腿已退役，无并行卡面） | 已接（m2 承接件 schedule 面） | 结构性盲区（§6）；必入点位③的对偶面；丢弃面与 legacy 卡计数合并由写面双闸②认源兜住（可考 task 时） |
| 8 | Board Sync r2merge 直合失败/403 | board-sync.yml:783 R2④ autocard 腿 | pull_request[closed] 直合腿 | **金标准**（#581）：幂等 `self-heal` 哨兵标 + `<!-- merge-failure-frames -->` 计数 + 7 天≥3 升 `rootfix-required` + P9 tick 403 卡点单 + 恢复自动关 | 有卡承接 | 本 mission 的机制母本，不动 |
| 9 | Board Sync 非 r2merge 腿红（board-sync 主 job/tick/rerun-infra 自身步失败） | board-sync.yml | issues[closed]/pull_request/workflow_run[QG]/schedule */30 | 无——仅 r2merge 腿有 autocard，其余腿红无立卡无流转 | 无 | 必入点位④；16h 样本 BoardSync×8 部分落此空档；按失败 job 名分指纹 |
| 10 | droid-review 红 | droid-review.yml | pull_request | watchdog self-heal-rerun（infra-transient 重跑，attempt 上限）+ cancel-on-ci-fail + cancel-on-pr-closed（droid-review-watchdog.yml） | 部分＋暂停 | workflow 本体页面 disabled_manually（§8），ruleset 暂 2 门（quality-gate + substrate-gate-suite）；vars `DROID_REVIEW_ENABLED` 未设＝停。重开后原 handler 归位，m2 不为暂停面建承接 |
| 11 | Publish PyPI 失败 | publish-pypi.yml:157 | push tag v* | `if: failure()` → 仅上传 dist 诊断工件，retention 14 天 | 无〔通知只留痕〕 | 无立卡无通知；发布面失败靠人工发现 |
| 12 | Release announce 投递失败 | release-announce.yml:101-107 | release published | PostHog 事件 `release_announce_failed`；步恒 exit 0 不红 | 无〔通知只留痕〕 | 纯观测，无承接 |
| ~~13~~ | CI webhook 通知投递失败 | ~~ci.yml:773-826 notify-ci-complete~~ | — | — | — | **点位退役（2026-11-11 frontdoor-notify-leg）**：通知腿 job 已整体拆除（死腿：上游网关 2026-11-10 删除后投递 404，strict 模式给全部 PR 汇总落红叉，无活消费者）；本点位不复存在，扫描清零表 `evidence/notify-leg-retirement-2026-11-11/scan-report.md` |
| ~~14~~ | 自建 runner 掉线 / 僵尸 run 卡死 | ~~infra-watch.yml~~ | ~~schedule */15（:27）~~ | ~~PostHog 事件 runner-offline / stuck-run（:113、:167）；永红腿设计（:188-189）；兜底腿挂 `MERGE_BOARD_ENABLED` 总闸（:201）~~ | 无〔通知只留痕〕 | **点位退役（2026-11-12，#647 件2/A3）**：巡查件本体已删除（告警自始通知只留痕无承接，兜底 dispatch 目标 merge-board 已双因子停位＝死腿）；跨仓凭证 INFRA_WATCH_GH_PAT 随件撤销；引用面扫描清零表 `evidence/a3-infra-watch-retirement-2026-11-12/scan-report.md`。runner 掉线观测空档随 D5 指纹比对件（runner-image-pin-sentinel，6h 对账钉版 vs :latest）部分承接，本次拆除不另设巡查承接。**普查补录（2026-11-12，#650／#648）**：D5 指纹比对件 `runner-image-pin-sentinel.yml`（schedule 每 6h＋workflow_dispatch 补跑口）归位本清单＝有卡承接〔已达标免接〕——自身失败（钉版 variable 缺失／registry API 不可达／卡面写失败）进统一异常承接件既有点位（workflow_run 第 6 源＋schedule 对账同表，2026-11-12 #648 同批上线），不另设看护；指纹漂移面走《镜像新版待验》卡（registry 指纹为去重键，同指纹一卡追加 run 台账）＋canary 仪式（拉→验一单→验过改钉；验不过钉版不动）。总闸 `vars.PIN_SENTINEL_ENABLED=enabled`；上线两轮 run 全绿（最近 schedule 43241769897，2026-11-12T14:52Z，指纹一致静默绿）。覆盖核对计数口径联动核对：本行收录后 §1/本节计数无需变更——git 跟踪 28 件构成改为 −巡查件＋比对件（#649/#648 同日互换），API total_count=36 构成不变，未入表 10 件名单不受影响 |
| 15 | Actions budget / 失败率越阈 | actions-budget-guard.yml | 周一 01:00 schedule | 幂等窗口单（标题指纹 + `automation` 标）、重跑追加评论、恢复自动关闭（「Recovery window…closing automatically」） | 有卡承接〔已达标免接〕 | §7；与承接件升级思想同源，不重复建 |
| 16 | 引擎消费未授权引用漂移 | engine-consumer-audit.yml | 周 schedule | 幂等同指纹单（追加评论不重复开单）、零违规恢复自动评论并关闭 | 有卡承接〔已达标免接〕 | §7 |
| 17 | 老合并管线冲突/停滞 PR 通知 | auto-merge-pipeline.yml:917-990 | workflow_call（仅被 auto-merge.yml 调用） | head-SHA 哨兵幂等评论、conflict 首次 exit 1 | 部分＋停 | 调用方 auto-merge.yml 页面 disabled_manually（§8），管线本体零运行——实际失败面为零；不承接 |
| 18 | 进化扫描/心跳件死亡 | evolution-scan.yml / evolution-heartbeat.yml | schedule + workflow_call | 互救派发（heartbeat↔scanner 互相 dispatch 复活） | 部分＋停 | 两件均页面 disabled_manually（§8）+ `EVOLUTION_*_ENABLED` 未设双因子停；不承接（噪声） |

覆盖核对：28 个 git 跟踪 workflow 中，未入上表的 10 件（branch-cleanup、droid-frontdoor、droid-review-lead、droid-review-watchdog-handlers、gate2-cross-repo-inspection、merge-board、selfheal-bootstrap、setup-labels、auto-merge.yml 本体、release-please）均无自身失败承接语义——其中 reusable（setup-labels/droid-review-lead/watchdog-handlers）失败由调用方 run 红呈现、已被对应点位覆盖；merge-board/selfheal-bootstrap/release-please 属禁用或手动面（§8 附注）；branch-cleanup/droid-frontdoor/gate2 失败＝无卡无通知（定级"无"但非必入点，非 main 关键路径，m2 不接线、留观察）。

---

## 3. 聚合/判定步异常分支核对（在不在）

聚合与判定步是零红口径的两个喉口，异常分支逐项核实：

| 步 | 位置 | 异常分支现状 |
|---|---|---|
| ci-ok 聚合 | ci.yml:556（job，`if: always()` needs 10 job）→ :635 zero-red scan → check_zero_red.sh | 在：needs 全量 `always()` 聚合；zero-red 对 SHA 上全部 check-run 逐名取最新实例判红（check_zero_red.sh 语义表：success/skipped/neutral→绿、cancelled→灰（INFRA-1321）、**failure/timed_out→红**）；排除名单仅 4 名（:83）。异常出口只有 exit 1 变红——聚合步本身红后无任何承接分支 |
| QG 判定 | quality-gate.yml → scripts/quality_gate_judge.py | 在：三出口齐备——NOT_READY（未齐，exit 1 可重试）/ FAILURE（真红，exit 1）/ SUCCESS。异常分支仅unlock-rerun 消化 NOT_READY（:60-98）与 board-sync rerun-infra 消化 infra 签名类 FAILURE；真 FAILURE 主类（传导红）无承接分支 |
| QA 聚合 qa-ok | qa.yml:333（`if: always()`，full-regression 刻意不在 needs :343-345） | 在（聚合形态齐），但聚合后无任何失败分支——qa-ok 红无人听 |
| Board Sync tick 对账 | board-sync.yml「P7 · fallback tick (cancelled hole & stagnation catch-up)」 | 在：cancelled 空洞补抓＋停滞追平（失败 job 集含 `failure/cancelled/timed_out` 三态）；BOARD_SYNC_ENABLED 门下运行。异常分支＝r2merge autocard 与 P9 403 卡点单，其余腿红无分支 |
| 零红排除名单 | scripts/check_zero_red.sh:83 | 本清单不改（mission 红线：判定口径零改动）；旁路红（污染类）由承接件立卡侧消化，口径归呈裁③ |

结论：聚合/判定步异常分支「在」但只覆盖自身重跑与 NOT_READY/签名类子集；全量失败承接分支缺失，正是 m2 承接件补的面。

---

## 4. 必入点位①-⑤逐一定级（mission 指定 5 点）

| 点位 | 描述 | 对应上表行 | 定级 | m2 接线（草案，服从呈裁） |
|---|---|---|---|---|
| ① | main 合后 CI 红 | #2 | **无** | workflow_run[CI completed] 主触发面 |
| ② | QG 真 FAILURE | #4 | **部分**（仅 infra 签名类有 rerun-infra 重跑，其余无人管） | workflow_run[Quality Gate completed]，按失败 job 分指纹；与 rerun-infra 互不吞（签名类已有重跑腿，承接件只立重跑仍未消的） |
| ③ | 执行器 run 失败 | #6 | **部分**（有卡承接但缺失败步/首行错误/成因初判/计数/恢复） | 并轨为单一事实源：droid-task 现有兜底卡指纹约定（「droid-task 执行失败」短语＋task_id）保留进承接件指纹，Linear 二道闸语义不丢；不双轨立卡 |
| ④ | Board Sync run 失败（含非 r2merge 腿） | #9 | **无**（仅 r2merge 金标准腿有卡） | workflow_run[Board Sync completed] + 失败 job 名分指纹；r2merge 腿金标准不动、不与 P9/autocard 卡混淆 |
| ⑤ | 零红聚合旁路红（ci-ok 因同 SHA 其他 check 红判死） | #3 | **无** | 即标本路径；承接件立卡＋留痕，旁路口径归呈裁③（未裁前不改 check_zero_red.sh） |

---

## 5. PR 阶段红自愈面核对（"已有覆盖"核实）

PR 阶段自愈机制存在但各自带缺口，承接件只接「自愈未消」的残留：

1. **Droid Review Watchdog**（droid-review-watchdog.yml）：self-heal-rerun infra-transient 重跑（attempt 上限、kill-switch `WATCHDOG_KILL_SWITCH` 默认开、`WATCHDOG_DRY_RUN` 先观察后动手前 2 次）＋ quota-sweep（BYOK 429 自愈）＋ absence-sentinel + cancel-on-ci-fail/cancel-on-pr-closed。覆盖对象 droid-review 本体现处暂停（§8 #10）。
2. **QG unlock-rerun**（quality-gate.yml:60-98）：仅 NOT_READY 语义失败重跑，上限 3 次；真 FAILURE 永不自动 rerun（写死语义）。
3. ~~**Droid Autofix**（droid-autofix.yml）：CI 失败自动修，`AUTOFIX_AUTO_ENABLED` 默认关（:66），开时每 PR 2 次 attempt 上限。~~
   **点位退役（2026-11-15 甲-1 全退役，gh-689）**：droid-autofix 腿整体拆除（百炼直连漏网腿——模型供给仍走 BAILIAN_API_KEY＋coding.dashscope.aliyuncs.com/v1，与 droid-task.yml 头注「BAILIAN 2026-10-04 已退役」矛盾；死链实证＝开关 69 天未翻＋全史 run 全 skipped＋dispatch 手动路径全史零条）。PR 自愈面三腿＝watchdog/unlock-rerun/rerun-infra；退役登记与引用清零扫描表 `evidence/bailian-retirement-2026-11-15/scan-report.md`，registry 已退役表同日增行。
4. **Board Sync rerun-infra**：QG failure/cancelled 的 infra 签名类重跑，上限 2 次；do-not-merge 人命刹车不重跑。

结论：PR 阶段「部分覆盖」成立——四条自愈腿各管一个子集且各有 attempt 上限与开关门；自愈未消（重跑耗尽/开关关闭/非签名类）的红当前无人立卡。承接件噪声过滤须实现「PR 阶段红只承接自愈未消的」判定。

---

## 6. 结构性盲区（显式列出）

1. **并发丢弃 run**（droid-task.yml:61-77）：溢出 pending run 被丢弃，不启动任何 job、不发 workflow_run completed 事件——workflow_run 监听结构性不可见。兜底＝m2 schedule 扫描按 run 清单对账（board-sync-tick cancelled-hole 同款补洞思路）；与 inflight cap（docs/guides/evolution-inflight-pr-cap.md）的满帽放行机制协同。
2. **timed_out 类失败**：check_zero_red.sh 语义表容 cancelled（灰）不容 timed_out（红）——main tip SHA 上 timed_out 的执行器 check 与 failure 同样毒化下一个 ci-ok。workflow_run 对 timed_out run 正常投递 completed（conclusion=timed_out），非监听盲区；但其「同源重跑不发生即持续红」的恢复路径与 failure 相同，m2 归入点位①/③指纹统一承接（本清单将其单列为盲区行以显式留痕）。
3. **board-sync 非 r2merge 腿红**（点位④ #9）：r2merge 之外的腿（board-sync 主 job、tick、rerun-infra 自身）失败无 autocard、无重跑、无卡——16h 样本 BoardSync×8 的落空面。
4. **（附注）check_run 事件盲区**：GitHub 不向第三方 workflow 投递 Actions 产生的 check_run 事件（auto-merge.yml:12-17 记载，INFRA-212——勘误：初版误写 31-39，该段为阶段 2 守卫腿职责矩阵非 INFRA-212 说明），承接件耳朵＝workflow_run + schedule，这是架构既定结论，列此防止后续误加 check_run 触发器。

---

## 7. 已达标免接点（VAL-M1-003）

以下点位既有承接已满足「立卡＋去重＋恢复闭环」标准，m2 **不重复建承接**：

| 点位 | workflow | 达标证据 |
|---|---|---|
| Actions budget / 失败率越阈告警 | actions-budget-guard.yml | 幂等窗口单（标题指纹 + `automation` 标）＋重跑追加评论＋恢复自动关闭（recovery self-heal 段：「Recovery window: no threshold exceeded…closing automatically」） |
| 引擎消费未授权引用告警 | engine-consumer-audit.yml | 同指纹 open issue 只追加评论不重复开单＋零违规恢复自动评论并关闭 |

另：Board Sync r2merge 直合腿（#8）金标准卡（#581 自愈链）为机制母本——不是「免接」而是「已是承接件的一部分，不动」。

---

## 8. 页面禁用 workflow（不承接，VAL-M1-003）

以下 8 件 GitHub API state=`disabled_manually`，其失败属噪声，m2 承接件明确不接（API 实测与 mission 名单逐一一致）：

| # | workflow | 禁用因子 |
|---|---|---|
| 1 | Auto Merge（auto-merge.yml） | 页面禁用（P8-T1）+ `AUTO_MERGE_ENABLED` 门未设，双因子 |
| 2 | Droid Auto Review（droid-review.yml） | 页面禁用 + `DROID_REVIEW_ENABLED` 未设，双因子（P8-M7 ruleset 暂 2 门） |
| 3 | Evolution Governance（evolution-governance.yml） | 页面禁用 + `EVOLUTION_GOVERNANCE_ENABLED` 未设 |
| 4 | Evolution Heartbeat Reusable（evolution-heartbeat.yml） | 页面禁用 + `EVOLUTION_HEARTBEAT_ENABLED` 未设 |
| 5 | Evolution Scan Reusable（evolution-scan.yml） | 页面禁用 + `EVOLUTION_SCAN_ENABLED` 未设（reusable 腿为消费仓契约面放行，本仓直触腿停） |
| 6 | PR Queue Controller（pr-queue-controller.yml） | ~~页面禁用 + `PR_QUEUE_KILL_SWITCH` fail-closed 定向（P8-T5）~~ **2026-11-25 退役销账**（step5 M2 VAL-M2-004：本体 yml/sh 拆除＋登记三方同步；退役哨 tests/test_prq_retirement.py 锁零复活） |
| 7 | Merge Board（merge-board.yml） | 页面禁用 + `MERGE_BOARD_ENABLED` 未设（原 infra-watch 兜底腿同门——该巡查件已 2026-11-12 退役，见点位 14 退役注） |
| 8 | Release Please（release-please.yml） | 页面禁用（页面单因子；M17 刀位清单承载其终态） |

m2 噪声过滤实现注意：禁用件的 workflow_run 触发器不可挂其名（禁用件不产 completed 事件），但若未来解禁，承接件须按名单拒绝立卡——过滤表按 workflow 名硬编码＋注释指向本节。

---

## 9. m2 施工落点映射（承接面汇总）

| 触发面 | 覆盖点位 |
|---|---|
| workflow_run [CI, QA, Quality Gate, Board Sync, Droid Task Executor] completed | 点位①②③④⑤ + QA 夜红（#5）+ 执行器非 execute 步红（#6 缺口面） |
| schedule 扫描对账 | 盲区：并发丢弃 run（§6.1）、timed_out 恢复路径（§6.2） |
| 噪声过滤 | §8 八禁用件、fork-PR qa-ok 红（adjudicated_findings 裁定正确，不立卡）、`needs-triage` 永不自动打（tests/test_droid_task_executor.py:445-461 契约）、PR 阶段红只承接自愈未消（§5） |
| 不动面 | check_zero_red.sh / quality_gate_judge.py 零改动；r2merge 金标准腿；budget-guard/engine-audit 免接点 |

---

## 10. 呈裁三项（呈大哥裁定，VAL-M1-002）

以下三项以问题形式呈报裁定。未裁前 m2 按各项目前默认档施工，不阻塞；裁定结果回注模块常量。

**① 承接主体**：异常卡的实际承接人是谁？
- A. mission 轮值（每期 mission 的 worker 兼任承接，卡随 mission 走）
- B. 点名制（固定名单逐卡点名指派）
- C. droid 值班（常驻 droid 会话值守巡卡）
- （现状：无主体——卡只立不派，靠人偶然发现；如 #607 探针验证过立卡链但无人接续流转）

**② 升级阈值**：同源失败在滑动窗口内超阈值即卡内 @ 本人（唯一通知路），阈值取哪档？
- A. 30 分钟（激进：窗口内 2 次即 @）
- B. 2 小时（中档：如 7 天滑窗 ≥3 的既有 board-sync 节奏的收紧版）
- C. 当日未消（保守：卡过当日 0 点仍未关即 @）
- （现状：droid-task 兜底卡有 1h≥2 限频评论但无 @ 语义；board-sync autocard 为 7 天≥3 升 `rootfix-required`）

**③ 零红旁路口径**：承接件自身 run 红是否计入零红聚合（ci-ok 会因同 SHA 上承接件红判死）？
- A. 分级只留痕（承接件 run 红改走告警留痕、不阻断 ci-ok——代价：check_zero_red.sh 排除名单须加一名，触碰「口径未裁前不改」红线，须随本项一并裁）
- B. 维持全计入（零红口径不碰，承接件红照旧毒化 ci-ok——代价：承接件自身故障会放大成全仓合并阻断）
- （现状：B，全仓一切 check-run 红一律计入，仅 4 名排除；m2 施工按 B 走且不动 check_zero_red.sh）

---

## 附：复核对账记录（底稿 → main tip）

| 项 | 底稿 | main tip 复核结果 |
|---|---|---|
| workflow 总数 | 30 | 28 git 跟踪 + 4 残名（check-runner-ip/h0-diag-probe/m6-gate-probe/metric-failtest，文件已删）+ 4 平台件 = API 36 |
| check_zero_red.sh:83 排除名单 | 4 名 | 一致（ci-ok/quality-gate/droid-review/Notify CI complete〔历史名：对应 job 已 2026-11-11 退役，排除行按红线零 diff 原样保留〕） |
| droid-task 兜底卡 | 有但缺字段 | 一致（:658 起，缺失败步/首行错误/成因初判/计数/恢复） |
| timed_out 语义 | 容 cancelled 不容 timed_out | 一致（check_zero_red.sh 语义表：failure/timed_out→红） |
| 8 禁用件名单 | 8 名 | 一致（API disabled_manually 逐一对应） |
| budget-guard/engine-audit 达标 | 免接 | 一致（recovery-close 机制在案） |
| PR 自愈面 | watchdog/unlock-rerun/rerun-infra 三腿 | 一致（attempt 上限与开关门核实）；**autofix 腿 2026-11-15 退役（甲-1，gh-689）**——原四腿行口径随退役更新，退役注见 §5 第 3 条 |
