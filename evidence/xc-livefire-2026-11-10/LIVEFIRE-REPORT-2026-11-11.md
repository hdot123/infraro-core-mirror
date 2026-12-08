# m3 实弹验收报告（零造红收证版）· xc-livefire · 2026-11-11

**Feature**: `m3-livefire-main`（串行，红窗口互斥）。fulfills: VAL-M3-001/002/003/004/005 ＋ 附带收证 VAL-X-001/002/003。
**收证模式**：**零造红**（本轮未在 main 造任何红、零写 API 动作面）。依据＝orchestrator note（2026-11-11 大哥回执裁字）：①M3 四环不与腾讯观察窗绑定，造红窗口明日（2026-11-11）另行下达，本轮 worker 不得自行造红；②INFRA-1619 钉为标本，标本链 VAL-X-001 优先用此活体收证；③腾讯源到达不入 M3 演习账（重叠处单独标注）。
**造红窗口授权事实（handoff 声明）**：本轮**未获得**造红窗口授权（按裁字①不申请、不执行）；`gh pr list --state open` = []（无在途 PR，2026-11-11 08:0x 本地核），但窗口授权仍以大哥另行下达为准。

## 0. 一页结论（断言对账）

| 断言 | 状态 | 本轮实据 | 缺口与补法 |
|---|---|---|---|
| VAL-M3-001 执行器点位真红被立卡承接 | **blocked（降级）→ 半实证** | 红源真实存在（活体红：run 42833723029）；承接件 observe 面真实产出「create 决策」（标题/标签/指纹/卡体全形态，run 42834042547 + 42935137351 两代采集面一致）；卡体 ①② 面本地纯函数复现逐字节一致（[01](01-specimen-chain.md)§4） | ③面（真卡落库）未发生——observe 模式只打印。补法＝造红窗口下达后 `-f dry_run=false` 单次锁 live，即刻收证 |
| VAL-M3-002 去重实弹（frame+1 无双卡） | **blocked（降级）→ 半实证** | 检索面唯一性实测：`INFRA-1619` 全库检索 = []（无双卡面成立——无人立卡也未双卡）；`frames_next_action` 同源追帧 1→2 本地实测（[02](02-sweep-and-filters.md)§3）；schedule 5 事件聚合内无同源双 create（去重对账面实测，[02](02-sweep-and-filters.md)§2） | 同上，live 面窗口内补 |
| VAL-M3-003 恢复流转实弹 | **blocked（降级）→ 半实证** | 源头转绿真实发生（主线绿源 run 42858660237 SUCCESS 16:50:27Z）；`recovery_decision` 本地实测输出 close＋中文恢复评论（[02](02-sweep-and-filters.md)§3）；对账面绿判取最新实例逻辑在 workflow 源码锚定（含 success 清单） | live 关卡面未发生。补法同上 |
| VAL-M3-004 升级实弹（标+@） | **blocked（降级）→ 半实证** | 阈值默认档确认：`XC_ESCALATION_WINDOW_SECONDS=7200`、`XC_ESCALATION_THRESHOLD=2`（呈裁②未裁，模块默认档——`scripts/exception_catcher.py:120-121`）；本地实测 2 帧落窗 → `should_escalate=True`；升级块（rootfix-required 标＋@hdot123 评论）在 workflow Decide 步源码锚定 | live 面未发生。补法＝窗口内同源第二帧即触发（阈值 2） |
| VAL-M3-005 VAL 证据落仓 | **passed** | 本档 + 01/02/03 三专题档 + 快照 JSON + 本地重演脚本，全部落 `evidence/xc-livefire-2026-11-10/`（[03](03-greenflow-pipeline.md)§4 文件清单），自洽可读，关键结论直落档内 | 无 |
| VAL-X-001 标本路径端到端 | **passed（活体收证，四环如实分账）** | 环1（红源）活体、环2（ci-ok 零红旁路判红）活体、环3（QG 传导 FAILURE）活体、环4（立卡）＝observe create 决策活体＋卡体本地复现一致；恢复链环5（源头绿）活体＋恢复判定本地实测；判定口径零改动实测（[01](01-specimen-chain.md)） | 环4 真卡/环5 真关卡留待窗口（见上） |
| VAL-X-002 真实失败自然承接 | **blocked（如实降级，不冒充）** | 窗口期（11-10 14:24–11-11 01:00）自然失败全部发生于 observe 模式：承接件对 CI face/QG face/DTE face 各产出 create 决策打印（无人工干预），对 PR face/cancelled/success face 产出 skip 决策打印——**决策面被真实驱动、打印面即证据，但未落卡**。按契约口径： observe 输出属观测记录，本轮如实记 blocked，等 live 模式下自然失败补真承接 | 契约允许；由 orchestrator 决定是否在 live 后补验 |
| VAL-X-003 绿流无扰 | **passed** | 抽样 3 个 PR（#615/#616/#617）QG 全绿、board-sync squash 正常合并无回归（[03](03-greenflow-pipeline.md)§1）＋m2 五 PR 管线全 MERGED（§3） | 无 |

**说明**：M3 四断言的「半实证」口径＝①面（红源/绿源真实）与②面（决策链真实驱动＋打印＋本地复现一致）均为真集成活体证据；③面（写 API 落卡）因 observe 模式＋无窗口授权未发生。四环同构（立卡/去重/恢复/升级），一条返回路径即可全补：`gh workflow run exception-catcher.yml -f dry_run=false`（单次锁 live，不翻全局 var——先观察后动手滚出设计内建该口）。**模式翻转后首个 run 必须记录实际模式**（ARC pod 计数器实证 auto 模式跨 pod 回收仍判 observe——2026-11-11 00:47 schedule tick 实测，见 §3），不能假设一次锁 live 后永久 live。

## 1. 承接件就绪态（2026-11-11 本轮核证，修正准备档 §1 两处）

| 项 | 现值 | 证据 |
|---|---|---|
| XC_KILL_SWITCH | `enabled`（updated 2026-11-10T12:01:59Z，**仍启用**） | `gh api repos/…/actions/variables/XC_KILL_SWITCH`（**直接 GET 单变量**——本轮发现 list 面 `gh api …/actions/variables` 不带 `per_page` 只返回前 10 条按名排序截断，XC_* 落在截断侧，**这是准备档 §1 误判「缺失」的根因**；environment.md 分页陷阱的 variables 面同型） |
| XC_DRY_RUN | `auto`（updated 2026-11-10T12:02:03Z） | 同上单变量 GET |
| 实际模式 | **observe**（00:09/00:32/00:55 三 run 的 Guardrails 步实际输出行 `Catcher mode: observe`） | run 42929101323/42932166693/42935137351 日志（过滤法：grep 后需 `grep -v "36;1m"` 排除 set-x trace 行——`echo` 源码行与执行输出行同为「未启用」字样，只看无 ANSI 包装的裸行） |
| runner | pve 自托管（`runs-on: [pve-linux]`） | workflow 源 |
| schedule | `17,47 * * * *`（观测周期=30 分钟） | workflow 源 cron |
| 升级阈值 | 7200s 滑窗 ≥2 帧 → `rootfix-required`＋卡内 @hdot123（**默认档**） | `scripts/exception_catcher.py:120-121` |
| 立卡标签 | `automation`＋`infra-failed`（主线卡）；缺失时 ensure_label 运行时自建 | workflow Decide 步 LABEL_META |
| 模块/workflow 一致性 | 本地 `git diff 1fcb0f8..origin/main -- scripts/exception_catcher.py tests/test_exception_catcher.py .github/workflows/exception-catcher.yml` = 空 | 本轮实测（exit 0 无输出） |
| 本地门禁 | `.venv/bin/python -m pytest tests/test_exception_catcher.py -q` → **127 passed**（2026-11-11 本地） | 本轮实测 |

**两处修正（相对 2026-11-10 准备档 README §1）**：
1. 「ARC pod 回收即清零计数器→每次 run 都判 observe」的 pod 假设**被 00:47 tick 证伪**：pod 必然跨 11-10 16:5x→11-11 00:47 回收重建，新 pod 首 schedule run 仍判 observe——auto 计数器实际呈「observe 稳定态」（效应＝live 立卡必须显式 `-f dry_run=false`，与准备档结论一致，但机理表述已修正）。真实机理（pod 内计数器初值/持久化）不在本轮验收射程内，如实记「机理未知、现象稳定」。
2. 就绪态核查命令必须用**单变量直读**（`gh api …/variables/<NAME>`），禁用不带 per_page 的变量列表（截断假阴性）。

## 2. INFRA-1619 标本链（VAL-X-001 活体收证）——速览

详证：**[01-specimen-chain.md](01-specimen-chain.md)**（四环逐环＋原始日志摘录＋卡体复现＋零 diff 实测）。

- **环1 红源（活体）**：DTE run [42833723029](https://github.com/hdot123/infraro-core/actions/runs/42833723029) failure @c8807bc（main tip 当时），失败 job `Execute droid task`，失败步 `Validate payload`，首行错误 `##[error]Invalid kind: linear-gateway (only github-frontdoor is accepted; …retired at the knife06 cutover)`，task 上下文 TASK_ID=INFRA-1619 / KIND=linear-gateway。
- **环2 ci-ok 旁路判红（活体）**：CI run 42833677816 的 ci-ok job FAILURE（job id 129892282699），日志原文 `❌ RED CHECKS DETECTED (zero-red policy violation): Execute droid task failure` → exit 1。CI 十 job 本身全绿——纯传导红。
- **环3 QG 传导（活体）**：QG run 42834369333 FAILURE，judge 原文 `outcome=FAILURE … "failed":["ci-ok"] … head_sha=c8807bc… upstream_event=push`——直接引用 ci-ok 红结论。
- **环4 立卡（observe 决策活体＋卡体本地复现）**：承接件 run 42834042547 @14:26:51Z 采集 1 失败 job 事件 → 打印 `[dry-run] create：gh issue create --title 'droid-task 执行失败: INFRA-1619 (linear-gateway)' --label automation --label infra-failed`；同标题/标签/指纹/卡体在本地纯函数面（以真实 run 数据喂 `xc.decide`）复现**逐字段一致**（[01](01-specimen-chain.md)§4 全文）。00:47 schedule tick 第二代采集面（对账聚合）同标题再现——两代采集面决策一致。
- **恢复链环5（活体）＋恢复判定（本地实测）**：主线绿源 run [42858660237](https://github.com/hdot123/infraro-core/actions/runs/42858660237) SUCCESS @16:50:27Z；`recovery_decision(卡 open, "success", 42858660237)` 输出 `close`＋评论 `✓ 源头已恢复（最新同源结论：success，run 42858660237）——恢复程序达成，承接件自动关闭本卡。`
- **判定口径零改动（实测）**：`git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` = 空输出（exit 0）。
- **账目边界（防混账）**：本链全环钉在 c8807bc（退役账本面）。QG 在 9f7d2c6（PR #615 head）/a5600fc（PR #617 head）上的 16:47/00:12 两次 FAILURE 属**合并面 NOT_READY 瞬态**（judge 原文 `outcome=NOT_READY … ci-ok missing`），与标本链无关，后续自愈转绿——单列 [01](01-specimen-chain.md)§6，不入标本账。

## 3. 自然失败账与噪声过滤面（VAL-X-002 素材）

详证：**[02-sweep-and-filters.md](02-sweep-and-filters.md)**。

- 00:47 schedule tick（run 42935137351）对账采集 **5 个立卡候选**（Board Sync@08:18Z / CI ci-ok@14:23Z / CI quality-gate@14:23Z / DTE INFRA-1619@14:24Z / QG@16:47Z）＋丢弃 run 0＋恢复审计 0 卡——5 面与 main 24h 红清单逐一对应（每 workflow×job×main 取最新一红，[02](02-sweep-and-filters.md)§2 对账表）。
- observe 过滤面活体打印：PR face 双 job → `零动作（skip）：PR 阶段红自愈未消`（run 42858660274）；QG cancelled → 事件面零动作（run 42858127148）；success face → 零动作（run 42858225250 等）。
- 腾讯源到达（retired-kind 红源本体）按裁字③不入 M3 演习账，但标本链归因面（账本对象＋dispatch/legs=github 标签）已由 redfix 侧独立复验，本档仅引用（不重复验尸）。

## 4. 绿流与管线（VAL-X-003＋VAL-PIPE 面素材）

详证：**[03-greenflow-pipeline.md](03-greenflow-pipeline.md)**。

- 抽样 3 PR 全 MERGED、QG 无红、squash 合并（#615→444ff97、#616→1fcb0f8、#617→aea59f4）、feature 分支远端全删（`git ls-remote` 零命中）。
- m2 五施工 PR（#607 探针除外：#608/609/610/611）全 MERGED 走现行腿。
- main tip aea59f4：36 个 check-run 全 success（2026-11-11 本轮核证）。
- 零 diff 双实测：`git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` 空（标本口径）；catcher 三件自 1fcb0f8 起零改动。

## 5. 窗口下达后的返回路径（速查）

```bash
# 1) 单次锁 live（不翻全局 var；XC_DRY_RUN=auto 不动）
gh workflow run exception-catcher.yml --repo hdot123/infraro-core -f dry_run=false
# 2) 等该 run 完成（~1 分钟），核 Guardrails 步实际输出行（非 set-x trace 行）：
#    "XC_DRY_RUN=false → 锁定 live" ＋ "Catcher mode: live"
# 3) 立卡核验：gh issue list --state open --search '"droid-task 执行失败: INFRA-1619 (linear-gateway)" in:title is:open' --json number,title,labels
#    （状态过滤用 --state/is:open 标志，裸词 open 是文本关键词——INFRA-913 教训）
# 4) 恢复审计即时触发：再 dispatch 一轮 live（对账面会按最新实例 success 关卡）
# 5) 全程每 run 记录实际模式；窗口关闭后如需回 observe，全局 var 翻回 true 单独裁定（本轮不动）
```

## 6. 本轮命令与产物清单

- 本地门禁：`pytest tests/test_exception_catcher.py -q`（127 passed）＋ `git diff` 三组（01 档内贴输出）。
- gh 只读核证：变量单读×2、catcher run 日志×12、check-runs×3 SHA、红清单×24h、PR×8、绿 QG judge 日志×2、DTE 失败日志×1、ci-ok 失败日志×1、远端分支×1。零写 API（无 dispatch/无 issue 写/无 var 改动/无 push）。
- 新增档：本档＋01/02/03＋`scripts/local_replay.py`＋`snapshots/`×3（见 [03](03-greenflow-pipeline.md)§4）。
