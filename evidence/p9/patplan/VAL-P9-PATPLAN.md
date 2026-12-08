# VAL-P9-PATPLAN · PAT/token 资产三层盘点与收敛方案呈裁材料（镜像）

> 真源（四件全文）：missionDir `validation/P9/PATPLAN/`（01-snapshot / 02-mapping / 03-risk / 04-plan + raw/ 命令输出）。本件=仓内镜像（M9），自洽可读。
> **本轮零删除零换值零密钥落盘**——纯只读盘点+方案呈裁；执行清单全部 IDLE，裁定归大哥（orchestrator 代呈），执行归后续轮。
> 取数基面：`task/p9-selfheal-chain@24a1d0e` 工作树（workflow 文件集与 main 逐一比对零差异；板同步 workflow 含 P9 自愈腿增行，行号锚如 :780 为该基面行号）。2026-11-08 16:2x-16:5xZ。

**断言**（validation-contract.md P9 面四）：三层盘点（1Password 元数据/keyring gho_/repo secrets×workflow 引用交叉）+ 职责映射五要素 + 重叠风险清单 + 收敛方案呈裁（含 MERGE_TOKEN 与 BOARD_TOKEN 终位）+ 裁定后执行清单。快照+映射+方案+裁定记录四件齐。

## 1. 三层盘点（摘要，全文见真源 §1）

**第一层 keyring**：`gh:github.com`（hdot123，2026-03-23 建/2026-09-18 改）scopes 7 项全宽＝repo/workflow/project/**admin:org/delete_repo/gist/read:packages**——后四项仓内零消费证据；P9 销账轮定谳＝BOARD_TOKEN 值同源（gho_ OAuth）。internet-password 面 github.com 零条目。

**第二层 1Password（vault sever，GitHub 相关 10+2）**：
PAT 族 7＝`GitHub / hdot123 / Personal Access Token`(74dnxrf4f2)、`autoresolve`(avsp6x77ax)、`ghproxy-mirror-readonly`(r47xd7edzn)、`dispatch-token-automerge`(vpwoong4ah)、`gitlab-ci-release-sync`(rv6wgrnngt)、`GitHub-PAT-A-Z`(qc4ug2e3yz)、`dispatch-infraro-core`(zqedhjcjwm)；OAuth/特殊族 3＝`GitHub OAuth App`(yu422nbnwa)、`github-drive-backup`(7kcu7rgmrl)、`h0-diag-throwaway`(lu7zau56t7)；邻接 Access Token 形态 4 条（Personal vault 3+sever 1，真身待桌面核）。
**金库锁定实证**：`op item list` 元数据可用；字段级 get 超时 exit 124（无人值守三态）——值面/scopes 面标 D，桌面解锁轮补核。

**第三层 repo secrets×workflow（27 文件/34 Actions 名单）**：
列名 11（BOARD_TOKEN/DISPATCH_TOKEN/DROID_REVIEW_RESOLVE_PAT/FACTORY_API_KEY/GO_GITHUB_RUN_TOKEN/GATEWAY_GW_TOKEN/INFRA_WATCH_GH_PAT/LINEAR_API_KEY/N8N_CI_TOKEN/POSTHOG_API_KEY/WORKER_CI_KEY）全有引用面（零列名僵尸）；引用未列名 7（BAILIAN_API_KEY+RELEASE_BROADCAST_URL/TOKEN+CF_ACCESS_CLIENT_ID/SECRET 等，ref→empty 降级面）；89 行引用锚全集+per-wf 最后 run 表落 raw/。
启停现值：active 26/disabled_manually 8（与 P8 普查 8 Disabled 逐一核对一致）；34 vs 27 差 7＝平台 4+一次性探针残名 3（h0-diag 最后 run 2026-09-29）。跨仓面：DISPATCH_TOKEN/GO_GITHUB_RUN_TOKEN/FACTORY_API_KEY 等 7 名多仓 pin（memory/runner-hub 实测）。次日复测差异仅批0 三 vars 翻值（预期内）。

## 2. 职责映射（五要素，摘要；全文见真源 §2）

- **现役 10**：每把身份/权限面/消费者/过期/最后使用证据全填。焦点三把：BOARD_TOKEN（R1 板腿+R2② 直合+selfheal 立单；最后 run 42460687516 403 活跃）、DISPATCH_TOKEN（细粒度，9 workflow 18 处+memory 仓；frontdoor 42445456423 活跃）、INFRA_WATCH_GH_PAT（infra-watch:59 唯一；42436855177 活跃）。
- **休眠 4**：DROID_REVIEW_RESOLVE_PAT（本体停机挂账）、WORKER_CI_KEY（同）、SOURCE_REPO_TOKEN/SCHEDULER_TOKEN（仓外低频）。
- **僵尸候选 7**：1P #10 throwaway（链亡 40 天）/ #8 OAuth App / #9 drive-backup / #4 automerge / #1 hdot123-PAT——五者仓内+secrets 名面零命中；#6 PAT-A-Z 仓内零命中但消费面疑在引擎层/仓外（不能定僵尸）；BAILIAN/RELEASE 五名为「引用悬空」反向僵尸。
- **新增面**：MERGE_TOKEN（销账轮将建，fine-grained 四权限单仓长效）——现三层均无此名，盘点确认零冲突。

## 3. 重叠与风险（要点；全文见真源 §3）

冗余 A1 本地双载体（keyring+1P#1）/A2 dispatch 三载体/ A3 七名多仓 pin；僵尸 B1-B7（上述）；过强 C1 keyring gho_ 四项死 scope（admin:org/delete_repo/gist/read:packages）+泄露半径最大单点、C2 PAT-A-Z（病单单点名 repo+workflow 过强）、C3 DISPATCH_TOKEN 过期策略未核；迁移候选 D1 MERGE_TOKEN（既定路线）/D2 INFRA_WATCH/D3 autoresolve/D4 keyring 本地面长期退役。
横切风险 **R0**：403 根因双假设未收敛——①token 权限缺位（MERGE_TOKEN 可解）vs ②runner 出口策略拦截（rm-r4 实证同类 token 本机可用/runner 403；403 文案恒 integration 形态与 gho_ 应含 repo scope 矛盾）——销账轮须先过权限探针门再切消费者，防二次卡死。R1 金库锁定 12 处 D 项留桌面轮；R3 BOARD_TOKEN（secret 2026-11-07 灌）与 keyring（mdat 09-18）轮换耦合面。

## 4. 收敛方案（呈裁材料包，七个裁定点）

| 点 | 议题 | 推荐 | 备选（不推荐处注明） |
|---|---|---|---|
| T1 | MERGE_TOKEN 终位：直合腿专用+R1 板腿维持 BOARD_TOKEN+步骤 0 runner 权限探针门+L4 契约升版（双名分面） | **T1-A** | T1-B 兼管板腿（fine-grained Projects v2 支持面不稳在案） |
| T2 | 僵尸 PAT 废除批：#10/#8/#9/#1（桌面核确认后 1P 删+票 revoke） | **T2-A** | T2-B 只删 throwaway 自证件 |
| T3 | #4/#7 同值性案：同值→#4 删；异值→#4 revoke+删（先核后删防误删现役值载体） | **分拆于 T2** | — |
| T4 | PAT-A-Z：桌面核 scopes+全机消费面扫描→按实收窄/换细粒度→revoke 旧票 | **T4-A** | T4-B 立即 revoke（未知消费面爆炸风险） |
| T5 | keyring gho_ 长期退役方向（MERGE_TOKEN 稳定一季后；板腿载体届时另呈裁） | **T5-A 立方向不定时点** | T5-B 立即退役=板腿/CLI/secret 三面同断，不可行 |
| T6 | DISPATCH_TOKEN 双仓拆分 vs 轮换 runbook 化 | **T6-A runbook 化** | T6-B 拆仓（后续轮施工） |
| T7 | 引用悬空五名：按需补配（广播四件/BAILIAN 属业务取舍）或删引用面 | **T7-A 按需补配** | T7-B 删引用面（workflow 改动归后续轮） |

**BOARD_TOKEN 终位**（本轮盘点落定，随 T1 呈裁）：短期＝R1 板写腿+keyring 同源维持（gho_ project scope 板面有效）；长期＝随 T5 收缩为「板腿专用载体」或全废（届时呈裁）。**MERGE_TOKEN 终位**：直合腿专用细粒度（最小权），永不入 keyring/1P 之外的宿主（1P 存值→灌 secret 链路在销账轮规格内）。

## 5. 裁定记录（ADJUDICATION PENDING）

> worker 无 AskUser 通道（provenance-discipline 规矩 2）：材料包移交 orchestrator 代呈，本节回填位留白——问答全文+双时间戳+tool_use_id+session jsonl 路径四件，回填落真源 §4.3+本镜像。裁定未下前零预写。

**增行（2026-11-15，百炼直连卫生清理甲-1，gh-689）**：T7 引用悬空五名中的 **BAILIAN 面——已裁删**（大哥 2026-11-15 甲-1 全退役随裁：org secret `BAILIAN_API_KEY` 随 droid-autofix 腿退役呈删，大哥侧账号面执行；施工面＝仓内侧 droid-autofix.yml 拆除＋引用清零，扫描表 `evidence/bailian-retirement-2026-11-15/scan-report.md`，本行随施工单登记）。余四名 RELEASE_BROADCAST_URL/TOKEN＋CF_ACCESS_CLIENT_ID/SECRET 不在本裁范围，另轮呈裁不变（T7-A 按需补配旧推荐对余四名维持原状，BAILIAN 面以本裁定为准）。

## 6. 执行清单（裁定后启用，IDLE 中；每步含回滚路径）

| 步 | 动作 | 回滚 |
|---|---|---|
| EXEC-0 | MERGE_TOKEN 灌值后 runner 语境权限探针（`.permissions` 或 canary 直合一发）——R0 门 | 零（未切消费者）；假设②证实→改呈策略层 |
| EXEC-1 | 板同步 workflow 直合腿换票 MERGE_TOKEN（env 一行+parse 补权段+契约 TDD 升版）；板腿/立单腿不动 | PR revert 单 commit；secret 保留；退回 403 基线态 |
| EXEC-2 | 七 PR 队列销账（#574→…→#581 活体自动合并）+P8 独立验收复验+删已合分支 | 每张 commit 独立 revert |
| EXEC-3 | 桌面核批：1P 四条僵尸+同值性案+A-Z 处置（1P 删条目+票 revoke） | 删前条目导出备份；先核后废逐条独立 |
| EXEC-4 | （远期）keyring gho_ 退役工程 | gh auth login 回 OAuth 一键；secret 回灌 |
| EXEC-5 | （按需）引用悬空五名补配或删引用面（PR 面） | 补配可逆；删面 PR revert |

## 7. 证据锚

- 原始输出（零密钥）：真源 `validation/P9/PATPLAN/raw/`（gh-identity/keyring-gh-metadata/op-github-items.json/repo-secrets/repo-variables/secrets-xref 85 行/workflow-states/workflow-latest-runs 34 wf 全覆盖）。
- run 锚：BOARD_TOKEN 403 现场 42460687516；活跃面 42445456423（frontdoor）/42410636368（droid-task）/42436855177（infra-watch）/42440963561（branch-cleanup）/42460278895（ci）；停机面 42177047401（droid-review 末跑）；残名面 36545446895（h0-diag 末跑 09-29）。
- 契约面引用：VAL-P7-L4 单名契约（tests/test_board_sync_workflow.py:1567-1594）为 EXEC-1 升版对象；rm-r4 出口边界实证见 library/environment.md。
