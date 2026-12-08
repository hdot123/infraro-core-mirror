# VAL-P8-LOCK · 批0 止血锁面：三 vars 翻值断写面

- **日期**：2026-11-07 夜（翻转时刻 2026-11-07T14:14:09Z / 14:14:12Z / 14:14:16Z，CST 22:14）
- **执行者**：mission worker（feature `p8-lock-bleed`，workflow-hardening-worker skill）
- **病单依据**：`tmp/workflow-audit-20261107/sicklist-fulltext.md` H2/H7 + T1（34 件普查表现值列）+ T5（门控语义反直觉注记，本 VAL 铺垫）
- **授权链**：大哥三裁 2026-11-07 夜 ③「翻值授权（三 vars）+删除缓行」——mission.md P8 插入节 + mission AGENTS.md Mission Boundaries 第 1 条（翻值仅批0 三 vars，其余 vars/secrets 不动）
- **断言**：VAL-P8-LOCK（validation-contract.md 批0 节）
- **零代码承诺**：本 feature 零仓改动；收尾 `git status` 干净（终态回执见 §7）

---

## 1. 前置核验（preconditions）

普查表现值 vs live（翻转前 gh api 回读，原始输出 `vars-before-flip.json`）：

| var | 普查表现值 | live 翻转前 | 一致 |
|---|---|---|---|
| MERGE_BOARD_ENABLED | enabled | `enabled`（updated 2026-11-03T04:28:40Z） | ✓ |
| PR_QUEUE_KILL_SWITCH | disabled | `disabled`（updated 2026-11-06T08:13:27Z） | ✓ |
| WATCHDOG_KILL_SWITCH | disabled | `disabled`（updated 2026-10-06T03:36:29Z） | ✓ |

三值与普查一致 → 前置满足，无他方动过，直接施工（未触发 skill「先呈报」分支）。

老三件页面态（翻转前即已 Disabled，2026-11-07 17:58 三连停既成）：

| workflow | 翻转前 state |
|---|---|
| Merge Board | `disabled_manually` |
| PR Queue Controller | `disabled_manually` |
| Auto Merge | `disabled_manually` |

## 2. 翻值操作（大哥授权三翻）

| var | before | after | updated_at |
|---|---|---|---|
| MERGE_BOARD_ENABLED | enabled | **disabled** | 2026-11-07T14:14:09Z |
| PR_QUEUE_KILL_SWITCH | disabled | **enabled** | 2026-11-07T14:14:12Z |
| WATCHDOG_KILL_SWITCH | disabled | **enabled** | 2026-11-07T14:14:16Z |

操作：`gh api -X PATCH repos/hdot123/infraro-core/actions/variables/<NAME> -f value=<新值>`，逐个 PATCH 后逐个回读（`gh api .../variables/<NAME> --jq .value`），回读与目标值一致（原始回读输出 `vars-after-flip.json`）。

## 3. 门控表达式翻值后求值推演

### 3.1 merge-board.yml:48（H7 锚）

```yaml
if: ${{ (vars.MERGE_BOARD_ENABLED || '') == 'enabled' }}
```
翻值后 `vars.MERGE_BOARD_ENABLED = 'disabled'` → `'disabled' == 'enabled'` → **false** → job 不执行。

### 3.2 pr-queue-controller.yml:33-34（H7 锚）

```yaml
if: |
  vars.PR_QUEUE_KILL_SWITCH != 'enabled' &&
  (github.event_name != 'workflow_run' || github.event.workflow_run.conclusion == 'success')
```
翻值后 `vars.PR_QUEUE_KILL_SWITCH = 'enabled'` → `'enabled' != 'enabled'` → **false**（短路，第二子句不求值即假）→ 三种触发面（schedule 17,47 / dispatch / workflow_run[Quality Gate, Droid Auto Review success]）任一来都 gate 在 job 级，job 不执行。

### 3.3 watchdog 五门（H2 锚，droid-review-watchdog.yml）

cron 面（`on.schedule: '11,41 * * * *'` :109-110）恒触发，五个 job 的 if 首子句同为 `vars.WATCHDOG_KILL_SWITCH != 'enabled'`：

| job | if 行号 | 翻值后首子句求值 | 结论 |
|---|---|---|---|
| cancel-on-pr-closed | :143 | `'enabled' != 'enabled'` → false | skip |
| self-heal-rerun | :270 | false | skip |
| cancel-on-ci-fail | :515 | false | skip |
| quota-sweep | :596 | false | skip |
| absence-sentinel | :796 | false | skip |

五 job 均无子句能救回首子句的 false（其余子句为 `&&` 关系）→ 五个门控是 **job 级且与触发事件无关**：cron / dispatch / workflow_run / pull_request_target 任一触发面进来都会 gate 在同一组 if 上。另有第二层兜底：各 job guard 步读 `KILL_SWITCH: ${{ vars.WATCHDOG_KILL_SWITCH || '' }}`（:160/:291/:527/:615/:818），值翻间隙跑进去的 run 也会在步内 `exit 0` 自拦——本批翻值后这层不承担实证（job 级 if 已拦），仅作纵深记录。

### 3.4 T5 铺垫（反直觉变量名注记，批3 根治对象）

三个变量中两个的「字面=关停」语义与实际门控方向相反，逐个核对如下（回滚/再操作时勿凭变量名直觉）：
- `MERGE_BOARD_ENABLED = 'enabled'` 才跑（字面与门控一致，唯一例外）；
- `PR_QUEUE_KILL_SWITCH = 'enabled'` 才**停**（kill-switch 语义，但值域 disabled/enabled 而非 on/off，disabled 读作「继续跑」）；
- `WATCHDOG_KILL_SWITCH = 'enabled'` 才**停**（同上；文件头 :77 注释明文「=enabled → 三个 job 全」）。

病单 T5 定性为「变量名与值的双重反直觉」：KILL_SWITCH=disabled 在代码里读作「继续跑」。批0 只翻值不改名（零代码边界）；改名/统一语义归批3 T5 根治。**回滚操作者须知**：本文档 §5 的回滚值就是按此反直觉语义写的。

## 4. 实证面

### 4.1 watchdog 翻值后 run 五门控 job 全 skip

- 翻转前基线一（cron 面，对照）：schedule run **42358693716**（2026-11-07T09:11:51Z，翻转前 5 小时）五 job：`absence-sentinel=success`、`quota-sweep=success`、`cancel-on-ci-fail=skipped`、`cancel-on-pr-closed=skipped`、`self-heal-rerun=skipped`——**两个带写面的 schedule 腿（absence-sentinel 持 checks:write、quota-sweep 每 tick 向 Linear 观测 issue 追加状态行）在 KILL_SWITCH=disabled 时真实在跑**，此即 H2「审查关停期间 watchdog 实际在跑且有真实写动作」的 run 级实证。
- 翻转前基线二（workflow_run 面）：run **42370986237**（12:06Z）`cancel-on-ci-fail=success`（持 actions:write，翻值前同样实跑）——H2 写动作面第二例。
- 翻值后实证：run **42383503082**（2026-11-07T14:51:01Z 完结，触发 workflow_dispatch@main，本文件 :111 文件内声明触发面）→ **run 级 conclusion=skipped**，五 job（absence-sentinel/self-heal-rerun/cancel-on-ci-fail/quota-sweep/cancel-on-pr-closed）无一实例化——五门控 job 全 skip 的直接实证。run URL：`https://github.com/hdot123/infraro-core/actions/runs/42383503082`（原始输出 `watchdog-run-post.md`）。
- 触发面说明（如实记）：原计划观测「下一 cron run」，但 cron `11,41` 的 schedule 交付自 09:11Z 起即停摆（翻转前已停，最后一条 schedule run 就是基线一；同窗 Branch Cleanup cron 14:29Z 正常触发，说明仓的调度面存活，属 GitHub 对该 cron 项的个别漏排，非翻值引起）。因五门控是 job 级、与触发事件无关（§3.3），dispatch 触发实证与 cron 实证等价，且 dispatch 是确定性观测（无下一窗等待）；conclusion=skipped 由 job 级 if 全 false 直接得出。
- 后续 cron 面：若 GitHub 恢复该 cron 排程，下一 schedule run 应与 42383503082 同形态（conclusion=skipped）；回滚后同法观测（见 §5）。

### 4.2 老三件页面态不变（仍 Disabled，零触碰）

翻值后 `gh api repos/{owner}/{repo}/actions/workflows` 回读：Merge Board / PR Queue Controller / Auto Merge 三件 state 仍 `disabled_manually`（原始输出 `workflow-states-post.md`）。本 feature 未调用任何 enable/disable API，页面零触碰——vars 锁面是**第二层锁**，与页面 Disable 叠加（P8 后「已停=页面+文件锁双因子」终态的第一层）。

### 4.3 merge-board 旁证（schedule 面）

merge-board 上一 cron run 42358941978（09:15Z）为 failure（页面停后 cron 不再触发；该 failure 属页面停前的既有尾巴）。页面 disabled 状态下 GitHub 不排 cron；本 feature 以 vars 门控推演（§3.1）+页面态回读（§4.2）为证，不制造 dispatch 探针。

## 5. 回滚路径（三翻回原值）

**前提**：回滚前必须经大哥重新授权（本翻值是止血裁定，恢复=重启写面，属大哥决策面）。

按原值逐一翻回（顺序无依赖，逐条执行+回读）：

```bash
gh api -X PATCH repos/hdot123/infraro-core/actions/variables/MERGE_BOARD_ENABLED -f value=enabled
gh api -X PATCH repos/hdot123/infraro-core/actions/variables/PR_QUEUE_KILL_SWITCH -f value=disabled
gh api -X PATCH repos/hdot123/infraro-core/actions/variables/WATCHDOG_KILL_SWITCH -f value=disabled
```

回读校验（每条）：

```bash
gh api repos/hdot123/infraro-core/actions/variables/<NAME> --jq .value
```

**逐条回滚效果与风险注记**（按反直觉语义核对，勿凭变量名直觉操作）：

| var 回滚 | 立即效果 | 风险 |
|---|---|---|
| MERGE_BOARD_ENABLED→enabled | merge-board:48 门开；页面仍 disabled_manually 时不排 cron，页面一旦被启用即按旧序读老项目板（MERGE_BOARD_PROJECT_ID=PVT_kwHODy384c4Bp8Iu）干活（H7 场景） | 与页面 Enable 叠加才活；单翻此条自身无 run 面 |
| PR_QUEUE_KILL_SWITCH→disabled | pr-queue-controller:33-34 门开；页面仍 disabled 时不触发；页面启用+此条回滚=恢复贴签 | 同上 |
| WATCHDOG_KILL_SWITCH→disabled | **立即生效**（watchdog 本体 active，cron 11,41 恒触发）：下一 tick 起两个 schedule 面 job（quota-sweep 写 Linear、absence-sentinel checks:write）恢复在跑——翻值前基线 run 42358693716 即此形态 | 高：此条回滚单独即恢复 watchdog 全部动作面，必须大哥明示 |

**回滚验证**：三条翻回后，watchdog 以文件内声明触发面 dispatch 一次（同 §4.1 方法）——预期回到基线形态（run 正常执行，quota-sweep/absence-sentinel 按其触发语义跑或 skip，但**不是** run 级 skipped）；cron 面若恢复排程则下一 schedule run 同证。老三件页面态不受 vars 影响（除非另行页面操作）。

## 6. 翻值之外的边界遵守

- 其余 17 个 repo variables 与全部 secrets **零触碰**（前置核验快照即终态）。
- 老三件页面 / droid-review 本体 / evolution 三件 **零触碰**。
- 仓内零代码改动：无 commit、无 PR；`evidence/p8/` 镜像延后到「仓可写窗口」（见 §7 与 `evidence-mirror-plan.md`）。

## 7. 零仓改动终态回执

- `git status --short`（收尾）：见 `git-clean-receipt.txt`（预期仅既存未跟踪 `tmp/`、`validation/`，与本 feature 无关，不动）。
- 本 VAL 目录清单（§9）。

## 8. 承接关系

- H2（watchdog 关停期间在跑+写动作）：本翻值直接止血（WATCHDOG_KILL_SWITCH=enabled 断五 job，run 级实证 42383503082）；写面细分与根治记录归批3 T1/T5（VAL-P8-T1）。
- H7（老三件单点刹车）：MERGE_BOARD_ENABLED/PR_QUEUE_KILL_SWITCH 翻值补上文件内锁的第二层；auto-merge 本体无内部开关的部分归批3 T1 补锁。
- H4/H5/H6（droid-review 本体/evolution 三件无锁）：不在本 feature（批3 T1 文件锁承接，VAL-P8-T1）。

## 9. 本目录文件清单

| 文件 | 内容 |
|---|---|
| `VAL-P8-LOCK.md` | 本文档（断言主证） |
| `vars-before-flip.json` | 翻转前三 vars 原始回读（+updated_at） |
| `vars-after-flip.json` | 翻转后三 vars 原始回读（+updated_at） |
| `workflow-states-post.md` | 老三件+watchdog 页面态回读原文（翻值后） |
| `watchdog-run-pre-flip.md` | 基线 run 42358693716 五 job 状态原文 |
| `watchdog-run-post.md` | 翻值后实证 run 42383503082（dispatch@main）五 job 全 skip 原文 + run URL + cron 停摆注记 |
| `rollback.md` | 回滚路径独立成文（§5 同源） |
| `evidence-mirror-plan.md` | 仓内 `evidence/p8/` 镜像延后计划 |
| `git-clean-receipt.txt` | 收尾 git status 原文 |
