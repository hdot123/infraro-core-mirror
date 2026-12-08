# skip 面审计定案（VAL-GATE-005）

**审计时点**：2026-11-21。**审计基线**：origin/main `a6fa14f`（gate-ledger-revoker #800 合入后）。
**方法**：逐软出口对 origin/main blob 实测（workflow 原文 file:line＋live API 状态），不沿用装配盘点的旧行号；live 面以 `gh api` / `gh workflow list` / `gh variable list` 当刻值为证。
**判词口径**：每项落定三选一——
- **已改 fail**：本 mission 授权内已把 skip 语义改为红（附证据）；
- **维持设计内**：现状即设计本意，不改（附设计证据：先例号/契约测试/裁定时点）；
- **呈大哥裁**：行为变更涉检查面语义或扩权，材料备齐待裁（附方案＋代价＋指针）。

**验收锚**：本文件逐项有处置列、零「未处置」项；A4/A5 呈裁材料成文（§4）；除经授权项外检查语义零改动（本 PR 仅新增本文件，`git diff` 无其他路径）。

---

## 1. 软出口总盘（8 项，处置列零空格）

| # | 软出口 | 现状锚（origin/main blob file:line） | 红了能合？ | 处置 |
|---|---|---|---|---|
| S1 | qa 夜间双 job PR skip（coverage-audit/full-regression） | qa.yml:16-17, 89-91, 266-268；qa-ok 接受 skipped:357-361；full-regression 故意不进 needs:343-345 | 否（qa-ok 不在 ruleset required 集） | **维持设计内** |
| S2 | QG unlock-rerun PR 事件必 SKIPPED | quality-gate.yml:63-64 job；:66-73 `workflow_run` 触发限定 | 否（本就是自愈腿，非门） | **维持设计内** |
| S3 | check_zero_red 排除名单 4 名＋neutral/cancelled 计绿 | check_zero_red.sh:83（排除 4 名）、:97（绿集含 neutral/cancelled）、:9-21 INFRA-1321；judge 语义 quality_gate_judge.py:35-44 | 部分是（neutral 非门件计绿→ci-ok 可绿） | **呈大哥裁（A4）** |
| S4 | gate2-cross-repo-inspection advisory 红不阻断 | gate2.yml:7-8 自declare advisory；存量登记 substrate/gate0-exemptions.md（owner＋归属 feature 三列） | 是（但存量逐条登记＋巡检面为跨仓快照） | **维持设计内**（升 required 另列 A5 同族呈裁面） |
| S5 | evolution-governance paths 过滤＋未启用＝治理保护面零 | evolution-governance.yml:4（prt）/:13-19（5 paths）/:44（ENABLED var 门）；live：页 disabled_manually＋var unset | 是（敏感路径 PR 零守卫） | **呈大哥裁（A5）** |
| S6 | disabled_manually evolution workflow 族（governance/heartbeat/scan） | live：`gh workflow list` 三件均 disabled_manually（id 356707926/927/928）；heartbeat/scan 另有 ENABLED vars 双因子门（各 :92-93/:99-100） | —（停机面，非合并通道） | **维持设计内**（mission 禁动令：不重开、零 diff；复活议题并入 A5 呈裁） |
| S7 | do-not-merge label 逃生口（四处消费面） | board-sync.yml:764-787（R2 直合刹车）/:1037（重跑腿）；board_sync_parse.py:198-201 单源正则 / :473 def has_do_not_merge / :599 判序在先；auto-merge-pipeline.yml:716-722/849-859；merge_board.sh:150；pr_queue_controller.sh:196 | 否（反向闸：**阻止**合并，非放行） | **维持设计内** |
| S8 | droid-review.yml:637 唯一存活 continue-on-error | droid-review.yml:637（artifact 下载步；吸收服务瞬时失败＋零匹配） | 否（门禁判定走完整性校验步，非本步退出码） | **维持设计内** |

处置统计：维持设计内 6 项（S1/S2/S4/S6/S7/S8），呈大哥裁 2 项（S3→A4、S5→A5），已改 fail 0 项（本 feature 无授权改语义项，见 §5）。**零「未处置」项。**

---

## 2. 逐项定案详情

### S1 qa 夜间双 job PR skip —— 维持设计内

**现状**：coverage-audit（qa.yml:89-91）与 full-regression（:266-268）`if: schedule || workflow_dispatch`，PR 事件落 skipped；qa-ok 聚合接受 coverage-audit=skipped（:357-361）。

**设计本意证据**：
1. 文件头注 qa.yml:16-17：「Schedule-only jobs (coverage-audit, full-regression) are skipped on PR events,」＋「following the same pattern as memory-core qa.yml」——移植自 memory-core 的既定模式，非本仓偶发。
2. full-regression 不进 qa-ok needs 是显式裁定（qa.yml:343-345）：「full-regression intentionally NOT in needs — nightly job can be red without blocking qa-ok (same as memory-core pattern)」——夜间全量跑在专用时段、红不倒灌 PR 链，避免夜间已知噪音阻塞全部在飞 PR。
3. 面墙语义：qa-ok 本就不在 ruleset required 集（live 实测 required=[quality-gate, substrate-gate-suite]，2026-11-21），PR skip 不改变合并门的强校验面；夜间腿的价值在时段性全量回归信号，不在 PR 即时门禁。

**代价评估（若改 PR 也跑）**：coverage-audit 是全量 pytest＋覆盖率审计（qa.yml:85-87 注释「heaviest job」），PR 并发下 self-hosted 池容量不可承受——改 fail 需先解 runner 容量问题，超出本 mission 边界。

### S2 QG unlock-rerun PR 必 SKIPPED —— 维持设计内

**现状**：unlock-rerun job（quality-gate.yml:63-64）限定 `github.event_name == 'workflow_run'`＋上游 CI/QA 且 wr 语境为同仓 PR（:66-73）；PR 直触本 workflow 时该 job 必 SKIPPED。

**设计本意证据**：
1. unlock-rerun 的职能是 S10 自动解锁（wr-QG success → 复查同 PR NOT_READY 语义失败并 rerun，quality-gate.yml:57），是**自愈触发器**，不是合并门；PR 事件下自愈动作无对象（NOT_READY 尚未产生），skip 是正确行为。
2. QG 判官本体（job `judge`）在 PR 与 wr 双语境恒跑（:99-108），三态输出 SUCCESS/NOT_READY/FAILURE 均 conclusion=failure 非 success（:198-205 注释「禁 skipped / 假 success」）——判官面无 skip 软出口，skip 只发生在自愈腿。
3. 与装配盘点结论一致：「QG NOT_READY 区分（设计良好非通道）」。

### S3 check_zero_red 语义差 —— 呈大哥裁（A4）

**现状**：`scripts/check_zero_red.sh` 绿集 `success|skipped|neutral|cancelled`（:97 awk），排除名单 4 名（:83：ci-ok 自引 / quality-gate 防毒化 #248 / droid-review 缓审 / Notify CI complete）；而 QG 判官 RED_CONCLUSIONS 含 neutral（quality_gate_judge.py:35-44）、cancelled 按「无稳定终态」处理（:120 丢弃 / :169-170 记 not_ready）。

**差异实质**：两个面语义不一致——见 §4 A4 呈裁材料（含唯一在仓 neutral 生产者实测、镜像面 cancelled 红绿不对称、对齐代价全清单）。

### S4 gate2 advisory —— 维持设计内

**现状**：gate2-cross-repo-inspection.yml 头注自declare advisory（:7-8「红不阻断任何 PR 合并；存量登记于 substrate/gate0-exemptions.md」）。

**设计本意证据**：
1. 豁免登记制是仓既定开门账模式（substrate/gate0-exemptions.md：豁免/存量＝登记＋owner＋归属 feature 三列；Gate 2 章节现存量 14 条全带 owner，注记「后续新漂移直接转红」）。
2. INFRA-595 先例（ci.yml:660-664）：advisory 面 continue-on-error 已移除、advisory-bundle 红即 ci-ok 红（ci.yml:644）——ci.yml 内的 advisory 面已硬化完毕；gate2 是**独立 cron workflow**（不在 ci.yml job 树），其阻断力语义与 ci.yml advisory 面不同源，存量登记制对其继续适用。
3. gate2 巡检面（冻结仓 open PR / 残留分支 / substrate workflow 在场性）为跨仓快照信号，红多数对应跨仓处置事项（登记 owner=legacy-repo-disposition 等），置入 PR 阻断链会把跨仓债转嫁到无关 PR 上。

**边界**：gate2 若未来升 required 属 ruleset 面变更＋check 恒在问题（同 A5 方案二的技术点），不属「维持」能自行演化的事项——已并入 §4 A5 同族呈裁面提示。

### S5 evolution-governance 保护面零 —— 呈大哥裁（A5）

**现状**：触发 pull_request_target＋5 组 paths（.evolution/**、.github/workflows/**、engine/**、webhook-scripts/**、actions/**，evolution-governance.yml:4-19）；job 恒等门 `vars.EVOLUTION_GOVERNANCE_ENABLED == 'enabled'`（:44）；live 状态：页 disabled_manually＋var 不存在（`gh variable list` 当刻仅 BOARD_SYNC_ENABLED/WATCHDOG_KILL_SWITCH/XC_KILL_SWITCH）。

**实质**：治理敏感路径（闸门面/evolution 面/引擎本体）的 PR 守卫为零——ruleset required 仅两门、required approvals=0、CODEOWNERS advisory 非硬闸。材料与方案见 §4 A5。

### S6 disabled_manually evolution 三件 —— 维持设计内

**现状**：三 workflow（governance 356707926 / heartbeat 356707927 / scan 356707928）live 均 disabled_manually；heartbeat/scan 另有 vars 双因子门（未设=停）。

**维持理由**：mission 铁律（AGENTS.md 禁动清单）：「三个 disabled_manually evolution workflow 不重开；M-EVO 面零 diff（注释改动亦不做）」。停机面本身不是「红了能合」通道（不产生 check、不参与合并判定）；governance 件的复活议题不是「skip 处置」而是「保护面重建」，整体并入 A5 呈裁（见 §4）。本项处置＝**维持停机现状不动**，等大哥裁 A5 后由后续授权施工。

### S7 do-not-merge 逃生口 —— 维持设计内

**现状**：label 消费面四处：board-sync R2 直合刹车（board-sync.yml:764-787，含 do-not-merge/* 通配族）、R2 重跑腿（:1037）、判词序（board_sync_parse.py:198-201 单源正则 / :473 has_do_not_merge / :599 判序在先）；老管线 auto-merge-pipeline.yml:716-722（压倒一切）/:849-859（全腿静默）；merge_board.sh:150 与 pr_queue_controller.sh:196（均停机面）。

**维持理由**：
1. 方向是**反向闸**（阻止合并），不是「红了能合」的放行口——装配盘点原文定性「反向=阻断不合并」。人命刹车语义：持标签 PR 只开不合并，移除标签恢复候选（setup-labels.yml:63 label 描述同口径）。
2. 单源收敛已做：判定正则单源 board_sync_parse.py:198-201，老管线同口径（大小写不敏感＋通配族），双载体由测试锁定。
3. 停机消费面（merge_board/pr_queue_controller）不构成活通道。

### S8 droid-review 唯一 continue-on-error —— 维持设计内

**现状**：origin/main 全 workflow 树 grep `continue-on-error` 仅 droid-review.yml:637 一处（artifact 下载步），另有 exception-catcher.yml:39 注释声明不使用、ci.yml:660-664 INFRA-595 硬化记录。

**维持理由**：
1. 该步 absorb 面是 artifact 服务瞬时失败＋pattern 零匹配（docs-only/空备料合法跳过，droid-review.yml:630-636 注释）——下载步失败不等于 findings 缺失；门禁判定走后续「Validate findings download completeness」完整性校验步，非本步退出码。
2. INFRA-595 先例同源：advisory 面的假绿根源（continue-on-error 掩蔽 .result）已在该轮全量移除，此处是剩余唯一被论证吸收面，属设计内。

---

## 3. 盘点穷尽性自证（为何无第 9 项）

方法与覆盖：
1. **27 workflow 全量 if 条件面**：`git grep -nE "if:.*(schedule|workflow_dispatch|workflow_call|ENABLED|KILL)" origin/main -- .github/workflows/` 逐条判读——事件型 skip 归 S1/S2；vars/kill-switch 停机面归 S6（BOARD_SYNC/WATCHDOG/XC 为既有在役门，非 skip 软出口）。
2. **continue-on-error 全量**：origin/main 仅 1 处（S8）＋2 处注释（ci.yml INFRA-595 记录、exception-catcher 声明）。
3. **check conclusion 语义面**：check_zero_red.sh（S3）＋quality_gate_judge.py（S3 对照面）＋board-sync rerun-tracker neutral 注记（board-sync.yml:1086-1094——**留痕注记面，非门禁**：POST neutral check-run 供 run 注解查询，不进任何 needs/判词，归 S3 的 neutral 生产者清单而非独立软出口）。
4. **advisory 面**：gate2（S4）＋gate0-exemptions.md 全表核对（Gate 0-3 登记制即 S4 的维持机制）。
5. **label 逃生口**：do-not-merge 四消费面（S7）。
6. **合并通道绿判面**（红了能合的另一半）：board-sync R2 门表外红不阻断（bypass_report 留痕）属**合并器语义**，非 skip 面——其收敛依赖门表（ruleset 投影）扩张，即 F10 ci-integration 的接线面＋A2/A5 裁决，不在本审计处置范围（登记指针：assembly/checks.md §III ①）。

结论：装配盘点 8 条软出口清单（checks.md §III ①-⑧）逐条有归属（⑦ advisory-bucket→S8、⑧ continue-on-error→S8），另补 neutral 生产者注记（并入 S3）。**本表即全量，无第 9 项。**

---

## 4. 呈大哥裁材料

### A4 check_zero_red neutral/cancelled 计绿 vs judge 语义对齐

**差异定位**（双面实测）：
- zero-red 绿集＝`success|skipped|neutral|cancelled`（check_zero_red.sh:97）；judge RED_CONCLUSIONS＝`failure|timed_out|action_required|neutral|stale|startup_failure`（quality_gate_judge.py:35-44），cancelled 判 not_ready（quality_gate_judge.py:169-170）。
- **唯一分歧结论是 neutral**（stale/startup_failure/timed_out/action_required 两面均红）。cancelled 两面均不判红（zero-red 灰 / judge not_ready 等待），非「计绿放行」。
- **neutral 分歧的活通道**：非门件 check-run 落 neutral → zero-red 绿 → ci-ok 可绿 → （三门绿则）quality-gate SUCCESS → 可合；同一 SHA 上 judge 语义应判 RED。**在仓唯一 neutral 生产者实测**：`board-sync-rerun-tracker`（board-sync.yml:1090 `-f conclusion=neutral`，POST 到 PR head SHA 作 infra 重跑注记留痕，:1086-1088 注明「注解失败不阻断主流程」「注解只留痕不承载计数」）。即：对齐 neutral→红会让 R2① infra 重跑注记在对应 SHA 上直接打红 ci-ok——**对齐不是单词替换，必须连动处置该注记面**（改名/改 conclusion/进排除名单三选一）。
- **镜像面不对称**：actions 镜像聚合件 cancelled 判红（tests/test_zero_red_mirror_consistency.py:149 `test_auto_merge_counts_cancelled_as_red`），zero-red cancelled 判灰（:135 `test_zero_red_tolerates_cancelled_as_grey`）——同一 cancelled 结论在两载体红绿相反，系 INFRA-1321 专门裁定（check_zero_red.sh:9-21：watchdog cancel-on-ci-fail 的循环死锁实证），镜像面未随动。

**对齐方案与代价**：
| 方案 | 动作 | 代价/风险 |
|---|---|---|
| 甲：零红全对齐 judge（neutral→红） | check_zero_red.sh:97 绿集去 neutral；rerun-tracker 注记改载体（如 conclusion=success＋title 标注，或入排除名单＋名登记制） | rerun-tracker 注记语义重设计；任何新增 neutral 生产者（GitHub 平台偶发）将打红 ci-ok——需接受平台噪音入闸 |
| 乙：cancelled 镜像对齐（zero-red cancelled→红，镜像不动） | check_zero_red.sh:97 绿集去 cancelled | **直接复活 INFRA-1321 循环死锁**（ci-ok 红→watchdog cancel review→cancelled tombstone→ci-ok 永红的不可重入死锁，:9-21 原始案例）——不建议 |
| 丙：维持现状，语义差登记在案 | 双面差异作为已知语义分层登记（zero-red=PR 头面全量扫；judge=三门供给面） | 零改动；neutral 非门件计绿通道留存（当前唯一已知生产者是自留痕注记，无外部攻击者可控生产面实证） |

**施工面提示**：check_zero_red.sh 属 doc-lane 避让清单禁碰面（VAL-M2-006 红线零改动）；锁面测试 tests/test_check_zero_red.py（绿集 neutral/cancelled 多用例＋排除名单闭集 :178）与 tests/test_zero_red_mirror_consistency.py（双载体锚）须连动改。**大哥裁甲/丙（乙建议弃）后另铸单施工。**

### A5 evolution-governance 复活评估

**现状事实**：触发 prt＋5 paths（evolution-governance.yml:4-19）；`uses: hdot123/infraro-core/actions/governance-check@87ab0ae…`（pinned，:48）；protected-patterns 显式含 actions/**（:54，堵默认 4 模式漏 actions/ 的假绿；触发面⊆保护面契约由 tests/test_governance_paths_contract.py 锁定）；停机双因子＝页 disabled_manually（live 356707926）＋var EVOLUTION_GOVERNANCE_ENABLED 未设（live）；停机机制为 P8-T1 大哥精准批双因子制（文件头注 :37-40，与 board-sync BOARD_SYNC_ENABLED 同形制）。**守卫本体完好，缺的只是「电」。**

**保护面现状值**：治理敏感路径（闸门面 workflow 树＋evolution 面＋引擎本体＋actions 分发）改动守卫=0——ruleset required 两门不含 governance、required approvals=0、CODEOWNERS advisory 非硬闸。非 owner（含 token actor 面：board-sync/dispatch 等）改闸门面 PR 无任何即时红。

**复活方案谱**（大哥裁）：
| 方案 | 动作 | 效果 | 代价 |
|---|---|---|---|
| Ⅰ：复活为 advisory 守卫 | 页 Enable＋var enabled（双因子齐动，大哥批） | 敏感路径 PR 出现 governance 红（advisory），zero-red 扫到即 ci-ok 红 → 实际获得阻断力（借 S3 的 zero-red 全量扫面） | governance 红多为误触/owner 自身施工——owner 自改闸门面 PR 也会红，须走 rerun 或豁免通道；zero-red 不扫 governance 名（现不在排除名单，恰好成立） |
| Ⅱ：复活＋升 ruleset required | 方案Ⅰ＋ruleset required +1 | 硬闸，不依赖 zero-red | ①ruleset 变更（开门账留痕＋bypass 位议题联动）；②**check 恒在问题**：paths 过滤下非命中 PR 无 check 实例 → ruleset 判 BLOCKED——必须连动改 workflow 为恒跑＋job 内自过滤（语义面改动，且页/workflow 现属禁动面，须大哥解禁后施工） |
| Ⅲ：留二阶段 | 不动 | 维持现状 | 治理保护面持续为零 |

**边界提示**：evolution-governance.yml 现属 mission 禁动面（disabled_manually 三件之一，M-EVO 零 diff）；无论大哥裁哪档，施工均须新一轮授权（解禁＋连动测试面 tests/test_governance_paths_contract.py）。方案Ⅱ的 check 恒在改造与 F10 ci-integration 的守卫接线同族（同属「required check 必须恒在」命题），可合并铸单。

---

## 5. 未授权语义面零改动声明

本 feature 产出＝本文件（evidence 面新增件）。`git diff origin/main` 本 PR 仅含本文件，零 workflow/ruleset/脚本改动：check_zero_red.sh、quality-gate.yml、quality_gate_judge.py、qa.yml、gate2-cross-repo-inspection.yml、evolution-governance.yml、board-sync.yml、ci.yml 全部零触碰（S6 禁动令＋S3/S5 呈裁未决，无授权不动）。A4/A5 裁决后的语义改动属后续铸单，不在本 feature。

审计证据链：live API 三查（ruleset 23079535 required=[quality-gate, substrate-gate-suite] / bypass=[] / enforcement=active；workflow list 三件 disabled_manually；variable list 无 EVOLUTION_*）＋origin/main blob 行号锚逐项核对手工完成，锚行号均为 `git show origin/main:<path>` 实测行号。
