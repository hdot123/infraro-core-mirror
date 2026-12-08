# pr_queue_controller 休眠裁定（step5 M2 · VAL-M2-004）

> ## Dated correction（UT-R1 修复批，2026-11-25 · DF-7）
>
> 正文保留不删，以下三点按复核更正：
>
> 1. **§2.1「标签介质零在役消费」段的引证事实有误**：「仓库 label 清单实测
>    无 merge-queue / merge-queue-cooldown」不成立——40 号件原命令未带
>    --limit，gh 默认页 30 条静默截断（全量 52 个 label）。实测两标签在仓
>    在册（2026-10-25 创建）。**裁定结论不变**：零在役消费的其余证据链
>    （零 open PR 持标、merge_board 零读写、缺席哨 P8-M9 队列标签豁免、
>    defaultLabels 零播种）全部独立成立，退役依据换桩后结论同向。
> 2. **§5 退役哨第 2 条描述的「merge-queue 标签活写」针未实际入针清单**：
>    落地的 FOUR_NEEDLES 四针不含标签针（含 `scripts/pr_queue_controller.sh
>    tick` 执行串针）。哨实际牙面以 `tests/test_prq_retirement.py` 在树
>    代码为准。
> 3. **§6 负向探针 A 的「1 failed（test_workflow_file_absent）其余 9 绿」
>    依赖 stub 内容未记档**：42 号件探针 A 用空 stub（只触发缺位检查）；
>    带非注释调用行的 stub 实测 3 failed（＋两域零活引用各一）。该探针
>    「全红」结论方向不变，帧值以 stub 内容为条件——后续复跑须记档 stub
>    形态。另 §5 第 3 条 wr 对平表零该对锁的原针形（前导双引号）对全路径
>    键空转，UT-R1 修复批已修针并留负探针（58 号件）。

日期：2026-11-25｜分支：step5-m2-prq-retirement｜基线：504974b
（step5-m2-extract-linkback-dedup 链 tip，堆叠分支；#843/#844/#845 已
MERGED，#846/#847/#848 OPEN 走 auto-merge 链）

## 1. 论断（裁定输入）

pr_queue_controller（FIFO 合并队控制器，FINAL-PLAN §2 时代产物）处于休眠态：
`.github/workflows/pr-queue-controller.yml` 页面停＋kill switch 止血停位；
`scripts/merge_board.sh:2` 头注称「pr_queue_controller 退役后的用户控制面」；
`docs/specs/modules.toml:182-183` 与 `module-capabilities.toml:471-472` 仍按
在役件登记（entry＋callers.workflow 锚＋events_consumed 2 名＋guard_test）。
不一致态：注释称退役 vs 登记在册。本裁定先做零活体全量核验，再按 PR
abandonment triad 与登记同步规则处置。

## 2. 证据（零活体核验，2026-11-25 实测，gh 只读＋rg＋git 只读）

原始 transcript：`40-prq-liveness-transcript.txt`（六面逐条）。

### 2.1 调用面（rg 全仓，非注释行活引用口径）

- **控制器脚本唯一调用点＝本体 workflow 自身**：全仓活引用 rg 命中中，
  `scripts/pr_queue_controller.sh tick` 仅出现于
  `.github/workflows/pr-queue-controller.yml:62`（自调用）；其余命中全部是
  注释行、登记面、或 `test_pr_queue_controller.py` 测试自体。
- **FIFO 队头消费已是纯信息位**（#740 刀6-M1b 1.1① 改判裁定，business_policy
  测试锁）：
  - `auto-merge-pipeline.yml:433` 只读算队头注入 `isQueueHead`；
  - `auto_merge_triage.sh:149-152` `has_merge_queue`/`is_fifo_head` 谓词保留
    仅作信息位；`:302` 注释明载「队列资格（merge-queue + isQueueHead）不再
    gate 合并」；
  - 即：**合并授权链零依赖控制器写队**。控制器停机不产生合并链盲区。
- **标签介质零在役消费**：仓库 label 清单实测**无 `merge-queue` /
  `merge-queue-cooldown`**（40 号件 §4）；当前 3 个 open PR（#846/#847/#848）
  零人持该标签；`scripts/merge_board.sh:23,136` 自证「零 merge-queue 系标签
  读写」；`droid_absence_sentinel.sh` P8-M9 已摘队列标签豁免
  （tests/test_droid_absence_sentinel.py:219 断言 jq 程序零 merge-queue 字面）；
  `test_auto_merge_escape_hatch.py:384-388` 锁 defaultLabels 零播种。
- **max_inflight_prs 现行管线与控制器无关**：`droid-task` 帽闸＋空位放行
  （docs/guides/evolution-inflight-pr-cap.md:35 写者=droid-task）。

### 2.2 workflow 触发状态（gh 只读实测）

- **页面状态**：`gh workflow list --all` → `state=disabled_manually`。
- **触发史**：`gh run list --workflow=pr-queue-controller.yml` 最近 6 条全部
  ≤2026-11-07T09:44Z（18 天零触发）；总史 4228 run，末次 success tick
  2026-11-07T09:17Z（schedule 腿）。run 形态符合门预期：kill switch=enabled
  → schedule/引燃腿 skip（1s）或门过但 label 介质空转（35s success 零写面）。
- **kill switch 默认关确认**：`vars.PR_QUEUE_KILL_SWITCH` GitHub 实测现值
  `enabled`（2026-11-07T14:14Z 建档，P8 批0 止血翻值）；门表达式
  `(vars.PR_QUEUE_KILL_SWITCH || 'enabled') != 'enabled'`（yml:34-36，P8-T5
  fail-closed 定向）对 enabled 求值为假 → **未设即停、显式 enabled=止血停位**，
  唯一开位=显式设非 enabled 值（disabled）。默认关成立（VAL-P8-T5 勘误口径，
  三态全表实测在案）。

### 2.3 分支/PR 处置史（PR abandonment triad 输入）

- 替换链两条均已走完完整 PR 生命周期（MERGED 非 abandoned）：
  - `mission/queue-retire-b1`（事件腿舰队化＋BEHIND 刹车＋stuck-green 兜底）
    → **PR #526 MERGED**（squash 8d210e9 内容在 main；本地分支名系 squash
    后未删残名）；
  - `mission/queue-projects-b1b`（Projects 看板排序层批 1b，即 merge_board
    替代面）→ **PR #527 MERGED**（43afa36 内容在 main）。
- **无 abandoned-closed PR 残留**：两分支 head 均无 OPEN/CLOSED-unmerged PR。
  triad 三步之「关单/分支处置」无需补做；本地残名分支仅是清理卫生，
  不属 triad 缺项。
- **功能演进方向已经用户裁定替换**：merge_board.sh（Projects v2 看板排序层）
  自 #527 起承接排序面，头注自述「pr_queue_controller 退役后的用户控制面」；
  现行管线（auto-merge+board-sync+merge-board+branch-cleanup）均零依赖
  队控制器写队。

### 2.4 P8 批4 KNIFE-QUEUE 移交面确认

`evidence/p8/batch4-adjudication/VAL-P8-KNIFE-QUEUE.md`（2026-11-08）明载：
pr-queue-controller「判定本体脚本内未读 → 随退役评估批」、双因子停位在案；
删除裁定挂「老三件退役评估批（与 M13 同批）」——该批从未开工（rg 全仓
`M13|退役评估批` 仅命中 p8_t1 契约测试注释）。本 feature 即该退役评估的
落地点；维持登记＝在役件的口径自此失去载体依据。

## 3. 裁定

**退役销账（删除，非复活）。** 依据链：

1. 零活体：页面停＋kill switch 止血位＋18 天零触发＋唯一调用点休眠＋
   标签介质全仓零在役消费＋队头消费降级为信息位——控制器写队已无任何
   运行时消费者（2.1-2.2 全链证据）。
2. 替代面在役：排序层已由 merge_board（用户点名裁决替代，#527 MERGED）
   承接；「注释称退役」陈述为真，登记「在役件」陈述为假——不一致态按
   假侧纠正（登记退役），非复活件迁就旧登记。
3. P8 批4 预定移交项落地：删除属该批既定刀位方向，非新增越权裁定。
4. 复活通道明文保留：回滚文档（evidence/p8/lock/rollback.md:15）三步
   （页面 enable＋kill switch 翻值＋git revert 本退役批）——复活=新裁定，
   走 wall-registry-change 通道重登记，不允许注释级半复活。

**PR 关单事项**：零（无 abandoned closed-unmerged 单据需要关单；替换链
PR 均 MERGED 终态）——本裁定不触碰任何用户保留裁决面，无需报编排器转用户。

## 4. 落地（退役销账清单，登记/代码/文档三方一致）

| 面 | 处置 |
|---|---|
| `.github/workflows/pr-queue-controller.yml` | 删除（本体） |
| `scripts/pr_queue_controller.sh` | 删除（本体） |
| `tests/test_pr_queue_controller.py` | 删除（退役哨替代，见 5） |
| `docs/specs/modules.toml` | M-MERGE paths 摘两行（:182-183） |
| `docs/specs/module-capabilities.toml` | M-MERGE entry 摘两行＋callers.workflow 摘锚 ：18＋M-QG callers.internal 摘锚 ：19＋events_consumed 注释 13→11 对修正＋probes/probe_notes 裁定批口径更新 |
| `evidence/step4-api-wall/closeout/gen-crosswalk-table.py` | 渲染面 dead-ref 清理（硬编码 11 号件锚不进 verify 面；新增 prq-retired 负向探针） |
| `evidence/step4-api-wall/closeout/11-crosswalk-table.md` | render 重跑（M-MERGE/M-QG 两行随 TOML 收缩；prose 备注段记退役批） |
| `docs/specs/key-registry.toml` | DISPATCH_TOKEN opens/consumes 摘 ：54 行＋notes 12→11 腿修正；GITHUB_TOKEN consumes 摘 :54 行＋回退注修正；PR_QUEUE_KILL_SWITCH repo_variable 摘条（referenced=false 契约锁拦孤儿） |
| `tests/test_api_collab_contract.py` | wr 对平表摘 pr-queue-controller 对（真树对平同源随删除自洽）＋retired 文件负向探针 |
| `tests/test_p8_t1_file_locks_contract.py` | pr-queue 文件锁段落语义置换：锁形制锚从「文件在树」转「文件缺位＋kill switch 变量在册退役」（锁不弱化） |
| `tests/test_key_registry_contract.py` | repo_variable 孤儿集摘 PR_QUEUE_KILL_SWITCH（销账） |
| `tests/test_naming_contract.py` | KNOWN_MISSING_BASELINE 注释更新（变量随退役批销账，收敛挪面说明） |
| `docs/guides/exception-point-inventory.md` | 点位 6 改退役注（历史档正文改口，带退役时点） |
| `docs/guides/evolution-inflight-pr-cap.md` | FIFO 对照列改退役注 |
| `docs/guides/cancel-on-pr-closed.md` | 选项 C 改退役注 |
| `scripts/merge_board.sh:2` | 头注改口：删除「退役后的」时态（文件已不在树，注非历史引用） |
| `src/infra_core/shell/auto_merge_triage.sh`＋pipeline heredoc | 注释口径更新（唯一写者改「已退役（2026-11-25），队头信息位保留」）——两载体字节同步由契约测试锁 |
| `.github/workflows/droid-review-watchdog.yml:81` | 注释改口（对齐已退役载体缺位） |
| `evidence/step5-api-unification/m2/41-prq-retirement-verdict-record.md` | 本件 |
| `evidence/step5-api-unification/m2/40-prq-liveness-transcript.txt` | 六面核验留痕 |
| `tests/test_prq_retirement.py` | **新增退役哨**（droid-autofix 先例形态）：本体缺位＋四针零活引用双域＋登记销账面＋复活通道在档断言 |

**不动面**（历史取证档只读纪律）：`evidence/` 全部既有档（P8 三态表、
KNIFE-QUEUE、pipeline-adversarial FIFO NOTES 等）零篡改；merge_board 其余
逻辑零触碰；auto-merge-pipeline 队头注入步保留（信息位语义，现注释指认
唯一写者退役）。

## 5. 退役哨（防复活 + 不一致态防回潮）

`tests/test_prq_retirement.py`（pytestmark business_policy），锁定四件事：

1. **本体缺位**：yml 与 sh 文件 `exists()==False`（复活=红，先例
   test_droid_autofix_retired.py 形态）。
2. **零活引用双域**：针清单（pr_queue_controller.sh / pr-queue-controller.yml /
   PR_QUEUE_KILL_SWITCH / merge-queue 标签活写）× 域一 workflow 树（非注释行）
   ＋域二 tracked 仓（排除 evidence/、tests/、CHANGELOG.md）；登记面命中合法。
3. **登记销账面**：modules.toml/capabilities entry 零 prq 路径、callers 锚零
   prq 锚、wr 对平表零该对——「注释称退役＋登记在册」不一致态结构性不可回潮。
4. **复活通道在档**：rollback 文档锚存在性断言（复活必须走文档化三步通道）。

## 6. 验证记录（见 42 号件 transcript）

- 契约集：pytest 九文件门禁集全绿（编号见 42 号件）。
- 守卫：`check_module_wall.py --full-repo` violations=0＋`--impact M-MERGE`/
  `--impact M-QG` 消费面推导正常。
- 对照表：`gen-crosswalk-table.py verify`（render 后 byte-diff 闭环）＋
  selftest 六族 CAUGHT。
- lint/format：ruff check . ＋ 触及 py 文件 format --check。
- 负向探针：retired 哨的复活注入（临时重建 yml 空 stub）即红——transcript 留痕。
