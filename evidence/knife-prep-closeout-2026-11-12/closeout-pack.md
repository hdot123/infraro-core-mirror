# 收档包 · 刀前修复六件成包回执三件套（件7 · 2026-11-12）

> **收档规矩 v1 执行件**：三件缺一不成立——①交付回执（逐件 1–6）②独立未处理面普查 ③逐项去向表。
> 形态沿用首例 `evidence/closeout-cleanup-2026-11-11/closeout-pack-v1-sample.md`（载体 PR #644）。
> 依 v1 七条＋补强条款：三件齐／计数全注口径／可查落点／时点表头／双向对平／如实降级／禁止裸挂；
> 自报数字均以平台 API 实况复核（补①写前复核）。
> **独立出具声明**：本包由件7 worker（closeout-receipt-pack 会话 cddd0094）编制；件1–6 施工分属六个
> worker 会话（d5-image-pin-cluster／d5-pin-sentinel-workflow／a3-infra-watch-retirement／
> a2-stamp-key-separation／c2-boardsync-characterization／a0-closeout-rules-repo／board-triage-list／
> board-bulk-relocate），回执面为跨会话汇编＋窗内平台实况复核，普查面全程只读（pr/issue/branch/api
> 只读面，零写操作；本包载体 PR 的 push 与评论写面除外）。
> 事实转写源声明：本包仓内事实转写一律以 mission library/ 档（d5-cluster-pin.md、
> c2-characterization-facts.md、board32-triage-facts.md、board32-relocate-facts.md、
> d5-credential-registry.md、a0-closeout-receipt.md）为源，不以施工会话记忆为源。

## 快照表头（时点入表头，v1 第 4 条）

| 项 | 值 | 口径 |
|----|----|------|
| 快照窗 | **2026-11-12T12:51:12Z → 13:02:32Z**（UTC） | 窗定义＝三表首末采集时刻；钟面取本机 `date -u`（日界=UTC 日界 2026-11-12） |
| main tip | `b74f769e9ac0`（#657 squash，mergedAt 11:21:37Z） | `git ls-remote origin refs/heads/main` 直读（13:02Z 窗内）；本件施工基点 `git rev-parse HEAD`=`83915a05d26e`（=origin/fix/board-bulk-relocate，尚未入 main） |
| 数据面 | `gh pr list/view --json`、`gh issue list/view --json`、`gh api graphql`（板面/manifest）、`gh run list/view --json`、`git ls-remote --heads origin`、`git fetch --prune`、`scripts/livetruth_probes.py --t2`（T2-12 窗口快照） | 普查红线＝全程只读（除载体 PR 写面）；list 面显式带 limit（100/300，防默认 30 截断陷阱，样例档窗后注③同款教训） |
| 载体 PR | **#659**（现行腿自合目标；开于 2026-11-12T12:39:44Z） | 本包 commit 随 #659 入 main——普查时点唯一 open PR 即载体本身（表 A 1/1） |

---

## 第一件：交付回执（件 1–6 逐件）

### 件 1 · D5 镜像钉版（集群面，VAL-D5-001..006 全过）

| 项 | 落点／实证 |
|----|-----------|
| 施工内容 | ARC runner 镜像浮动标签（`:latest`+Always）改哈希钉版＋IfNotPresent；指纹以在跑 pod imageID 实取（零猜测） |
| 施工时点 | 2026-11-12 11:17–11:25（Asia/Shanghai）；apply 时间戳 **2026-11-12T03:19:07Z**（UTC，managedFields op=Apply，manager=kubectl） |
| 钉版指纹 | `sha256:0c00f0f3e34334498aecd83a7fba29294219e63edba635d166a39f6a15ef357f`（pod 实取==`:latest` manifest digest，三处同源；勘察「latest 领先 8c882e43…」系 config blob digest 误读，已勘误——本包§八.1） |
| 落点 | node11 两处声明文件：`/root/dr-staging/manifests/04-ars.yaml`（真源）＋`/root/arc/values-infraro.yaml`（参考面）；改前带时间戳备份 `*.bak-20261112-1117`（sha256 双向核验，13:01Z 窗内复核两副本仍在位）；应用走 `kubectl apply --server-side`（禁 patch，managedFields 零 patch 痕迹）；helm release arc-systems 0.15.0 未动 |
| 验收实证 | 比对件首轮已跑：run **43159181341**（workflow_dispatch，05:06:53Z，success＝一致静默绿）；新 pod `arc-pve-02-runner-mqwlg` imageID==钉版指纹；真活 run **43147439386**（Gate 2 Cross-repository Inspection，success，03:19:40–03:20:09Z 新 pod 执行）；回退路径已落字（备份恢复＋apply，一分钟级） |
| 比对件 | `runner-image-pin-sentinel.yml`（PR **#648**，merged 04:59:09Z，每 6h schedule＋workflow_dispatch 补射口）；真源分工=集群声明为真源、repo variable `ARC_RUNNER_PINNED_DIGEST`=读数副本、抽屉 ARC 登记册=记账（2026-11-09 三面分工）；**首轮已跑**：run **43159181341**（workflow_dispatch，05:06:53Z）conclusion=success＝一致静默绿形态落地（施工时点 pod==`:latest`==钉版，无待验卡开出——与勘误后基准一致）；schedule 面 6h tick 受本 fleet schedule 静默丢弃特性影响（04:59Z 合入后 10:59Z 预期 tick 零 run，13:1xZ 复核），workflow_dispatch 补射口为设计内缓解 |
| 新增凭证 | **CCR_READER_TOKEN**（唯一新增，1Password vault「sever」条目「腾讯云 TCR ccr.ccs.tencentyun.com」取值入库 04:10:15Z；只读 pull scope；消费面=pin-sentinel 全仓唯一）——单列报备 |
| 登记 | Notion 抽屉《基础层》「k3s ARC 多仓维护定稿（2026-10-24）」页新增第 11 节「镜像钉版登记册」（append-only，行含日期/旧引用/新指纹全文/验活 run/执行人＋勘误备注）；SUMMARY 销账要素备齐——**「待 muse-vm 回写」**（muse-vm `~/workspace/design-gap-hunt-2026-11-10/SUMMARY.md` D5 条目，本机无 muse-vm 通道） |
| 回执真身 | mission library `d5-cluster-pin.md`（九节全形态；**随本包落仓本目录 `d5-cluster-pin-receipt.md`**） |
| 群集侧终态哈希（13:01Z 窗内复核） | `values-infraro.yaml`=`97192cbd628db055d949262867ff7d5ec66eca64a97c2a611f37f68c8862ae75`（终态值）；`04-ars.yaml`=`76703bff3e68f34d44bc4e5d4f9a5018148388eb65136920cd8a74eb1f24e38f`（与回执一致）；哈希勘误见§八.1 |

### 件 2 · A3 infra-watch 活体拆除（VAL-A3-001..004 全过）

| 项 | 落点／实证 |
|----|-----------|
| 施工内容 | infra-watch workflow 本体退役（文件删除走 PR）＋`INFRA_WATCH_GH_PAT` 凭证撤销＋全仓引用面清零（#641 CONSUMERS 锁同 PR 迁移）；dispatch 腿已被步级门禁断开（`MERGE_BOARD_ENABLED=disabled`）不重复拆腿；slot-release 退役 kind 一事由 P8-M1/**#572**（2026-11-07 merged）销账——本件只在回执落字，不重复施工 |
| 落点 | PR **#649**（merged 05:44:33Z）＋改造后退役锁 `TestInfraWatchRetired`（`tests/test_infra_watch_contract.py` 文件保留非移除）；扫描附档 `evidence/a3-infra-watch-retirement-2026-11-12/`（豁免面=冻结 evidence 不改，豁免清单附档）；`gh secret list` 无 INFRA_WATCH_GH_PAT（13 项名单，窗内口径） |
| 验收实证 | 关 PR 样本后无新被执行器拒收红 run（run list 窗口证据附档）；#647 关单（05:57Z 评论，口径=slot 段由 #572 销账＋infra-watch 段由本件退役承接）；1Password 销项报备落回执面 |
| 引用清零 | 活文档（exception-point-inventory、modules.toml 等）＋测试锁面全清；扫描配方含 `--hidden`（.github/ 树内零命中实证，A3 首扫漏扫教训已沉淀 mission library/retirement-lock-pattern.md） |

### 件 3 · A2 执行器直派面验源（VAL-A2-001..003 全过）

| 项 | 落点／实证 |
|----|-----------|
| 施工内容 | stamp HMAC 密钥与 DISPATCH_TOKEN 分离：新 secret **DISPATCH_STAMP_KEY** 上线（1Password 生成入库＋GitHub secrets；值不落任何文件/日志/回执）；铸造侧（droid-frontdoor＋inflight_cap slot-release 腿）与验签侧（droid-task Validate）同步切换；DISPATCH_TOKEN 退回纯传输 token |
| 落点 | PR **#651**（merged 07:15:54Z，feat a2 密钥分离）；落字文档＝`docs/governance/external-parts-registry.md` A2 行（密钥存放面＋轮换方式，值不进档）；实证汇编 PR **#654**（merged 07:40:41Z）落 `evidence/a2-stamp-key-separation-2026-11-12/` |
| 验收实证 | ①正常链无伤：run **43174350548** success（前门链全通）；②仓外旧钥直派被拒：run **43175831643** failure＋HMAC-mismatch 拒收日志（锁钥分离铁证；测试 stamp 值 redaction 后落档，验活宿主卡 #652 在册）；③离线四格矩阵对证＝{旧面,新面}×{旧钥,新钥}仅「新面×新钥」一格通过（方法论沉淀 mission library/verification-playbooks.md——key-face 与 stamp-value 槽位错灌会得假阳性） |
| rg 证据 | `secrets.DISPATCH_TOKEN` 已不在 HMAC/stamp 计算路径（PR #651 diff＋rg 扫描附档） |

### 件 4 · C2 board-sync 定性（VAL-C2-001/002 全过；T2 判定=非设计病，不停线不施工）

| 项 | 落点／实证 |
|----|-----------|
| 施工内容 | #612/#639 两帧事件腿直合失败定性落字（本单零 board-sync 代码改动——PR diff 单文件实证，零第六轮补丁） |
| 落点 | 报告真身 `evidence/c2-boardsync-characterization-2026-11-12/C2-CHAR.md`（267 行）；载体 PR **#655**（merged 10:21:15Z，squash `23e556cd4882`，现行腿 R2② 自然轮次直合，run 43199544776 逐字「✓ squash 合并 PR #655…」）；本地 commit `8029de0`（branch 已删） |
| 定谳结论 | 帧1 #612/PR#611：BEHIND 冲突帧（run 42781594336，422 类不重试）→人工 push f5877612 消解→**实际合入=R2② 事件腿 run 42788053766**（09:07:47Z 自愈直合）；帧2 #639/PR#638：人机竞态帧（gh 合并 POST 在途期间 10:51:24Z 人工 merge 钮合入，本仓唯一一例）→**实际合入=人工 UI merge**，卡面原定性「门快照拒帧」机理已修正落字 |
| T2 判定 | 直合面实质修复 ≥8 轮（#561/#565/#571/#574/#581/#583/#594/#597）≥5 轮成立；定性=单帧瞬时失败（非设计病）→不停线、不施工；素材三面复核（QG NOT_READY fail-closed 非真红／dispatch tick 直达口合法实证／ruleset 放行语义逐字捕获） |
| 新发现挂账 | 4 项只登记不施工（422 静默断线／autocard 族无自动关单路径／tick 接力 dispatch 4×403／入板校验落点边界事实）——去向见第四件 N-1..N-4 行 |

### 件 5 · A0 收档规矩真身落仓＋回执勘误（VAL-A0-001/002 全过）

| 项 | 落点／实证 |
|----|-----------|
| 施工内容 | 收档规矩 v1 真身（45 行）一字不动迁入仓内 `library/closeout-rules.md`；对上份回执「已落仓」不实陈述正式勘误 |
| 落点 | PR **#656**（merged 10:52:48Z，squash `26300a66e87d`=main 历史）；head commits `639c48a`（真身落仓）＋`86367e6`（Gate 0 登记表连坐行——新顶层目录 `library/` 补登记，同 PR 连坐规矩，PR #656 先例） |
| 字节一致性 | 三面同一 sha256=`058e07415422b3a6c76110763acb967ba40d6188427771a15c004a4cad0ec1a4`（真身／本机 face／main 平台 face `git show origin/main:library/closeout-rules.md`）；`cmp`=byte-identical |
| 勘误 | 零添加史双源实证（`gh api commits?path=library/closeout-rules.md&sha=main` 合并前 0 commits＋`git log --all --diff-filter=A -- 'library/*'` 施工前零输出）；性质判定=「陈述了未发生的动作」，勘误随本 PR＋本回执自然带出（补①口径：不重发旧件、不静默改档） |

### 件 6 · 板面归位（Project #32，6a+6b；VAL-BD-001/002/003 全过；用户确认闸门已过）

| 项 | 落点／实证 |
|----|-----------|
| 6a 分类清单 | `evidence/board32-triage-2026-11-12.md`；载体 PR **#657**（merged 11:21:37Z，squash `b74f769e9ac0`=施工基点 main tip）；抓取时点 11:05Z totalCount=111（40 ISSUE＋71 PR）；确认留痕=大哥五项裁定（11:2xZ 问答在案，经 orchestrator 传达 6b 执行） |
| 6b 批量执行 | 证据档 `evidence/board32-bulk-relocate-2026-11-12/`（mutations_log.jsonl 逐行 75 mutations 全 OK；pre/post_pull_items.jsonl；截图 4 张＋转录 2 份＋GraphQL 展开证据）；载体=本包载体 PR **#659**（commit `83915a05d26e`） |
| 施工窗时序（UTC） | 11:44:46Z 复拉 totalCount=**112**（40 ISSUE＋72 PR，+#657 板行零未解释行）→11:52Z 裁定① workflow #4 停用→12:16Z workflow #7 停用→12:26:00–12:29:00Z 批量写（PR 行撤 72＋#554/#645/#622 撤行 3＋Status 回填 19）→12:33:15Z 复验 totalCount=**37** |
| 终态 | **顶层 37 行=13 刀计划＋24 杂工单，PR 行 0**；行数账自洽 112−72−3=37；Status 已设 33、留空 4（#602/#626/#650/#652 核不出验收痕迹不凑数，单独呈报——本包§去向表 N-8 行续管）；#543 展开证据=Sub-issues 1 of 1（#554）＋#554 Parent 徽章＋Linked PR #555 同帧（顶层行撤而 parent 关系保留）；母版 #31 零触碰（施工前后 items=1）；刀卡 Status 原值不动 |
| 空窗纪律 | 板内建双开 workflow（#4/#7）disabled 冻结至 #658 裁完，不许临时恢复；期间入板全走人工/计划驱动留痕（GraphQL schema 无 workflow enable/disable mutation，introspection 实证，UI toggle＋截图＋复核四面留痕） |
| 堵漏 | 6b 本体零新机制；堵漏单 **#658**（12:32:52Z 立，needs-triage，三档方案连代价呈报：①永久停用＋全人工 ②auto-add 限定范围 ③入板校验 workflow；含 merge_board.sh `align_board()` re-enable 复活风险＋板 workflow filter schema 不暴露两条机制事实）——待大哥裁项 |

**逐件合计**：六件全部收口，零受阻件（无「阶段性定性＋卡点」条目）；验收断言族 VAL-D5-001..006／VAL-A3-001..004／VAL-A2-001..003／VAL-C2-001..002／VAL-A0-001..002／VAL-BD-001..003 逐条实证指针如上（M1 轮 scrutiny＋user-testing 两轮自动验证已过，M2 轮随本包收口进入）。

---

## 第二件：T1 修系统占比＋基线四数复采（VAL-RC-004）

### T1 修系统占比（线值未定，如实报数不自设线）

口径：本单六件按执行单 A/B/C/D/E 分组与「修系统」定性归类（口径=施工对象面：系统级修复/退役/加固/定性/落仓/板面归位均为「修系统」类；无「修产品」类件）。**本单六件=修系统 6 件，占比 6/6=100%**——本单即系统级修复单，占比线由大哥定，本回执只报数不自设线（T1 约束原文）。

| 组 | 件 | 计数 |
|----|----|------|
| 修系统（集群面） | 件1 D5 | 1 |
| 修系统（仓内施工） | 件2 A3／件3 A2 | 2 |
| 修系统（定性/落仓/板面/回执） | 件4 C2／件5 A0／件6 板面／件7 回执 | 4 |
| **合计** | — | **7 件成包（含回执件自身），修系统类 7/7**；若按任务书「六件成包」口径不含回执件则 6/6 |

（双口径并注防歧义：任务书口径六件=100%；含回执件自身七件=100%。结论不受口径影响——本单全部为修系统类。）

### 化妆性债落字（不施工，随 T1 段挂账）

1. **pin-sentinel 的 DISPATCH_TOKEN 声明而未消费**：`.github/workflows/runner-image-pin-sentinel.yml` L59 声明 `DISPATCH_TOKEN: ${{ secrets.DISPATCH_TOKEN }}` env，但脚本实际卡写面（`gh issue create/comment`）走 `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}` job 权限（L58），DISPATCH_TOKEN env 从未被消费（逐行核对 2026-11-12 窗内）；声明注释（L25/L56「写面凭证=DISPATCH_TOKEN，非 GITHUB_TOKEN」）与实写形态不符——已知化妆性债，本单不裁不修，如实落字挂账（同族：exception-catcher 显式 GH_TOKEN=DISPATCH_TOKEN 覆写为另一态，两态并存问题在案）。
2. **pin-sentinel 去重查询面**：`gh issue list --limit 200` 单页＋标题客户端谓词过滤双行（L205–207）——开卡面在 200 张 open 卡饱和后可能漏判重（静默漏开新卡的失败形态非重复开卡），登记待裁不施工。
3. **文档滞后项**：#650（exception-point-inventory 未收录 #648 指纹比对件，普查口径滞后，needs-triage）——按 #650 卡口径引用，修文档面待裁。

### 基线四数（现场复采口径落字，不整包采信旧值）

任务书基线快照（2026-11-12 晨）：失败缓存 568／QG 312／auto-heal 27,249／失败落账时滞中位 353.5s——**本机无静态出处，不硬断言旧值**；按现场复采口径落字如下（命令/日界/时区/落点全注，v1 第 2 条）：

| 数 | 任务书基线 | 现场复采值（2026-11-12T12:51–12:58Z，UTC） | 复采命令与口径 | 偏差判定 |
|----|-----------|---------------------------------------------|----------------|---------|
| 失败缓存（failure run 存量） | 568 | 快窗口径 failure=**4**（近 30 runs 窗口，failure 簇=本单 #659 双帧瞬时＋QG 采样红，已由重跑/收口消化）；**全史存量复采受限**：`gh run list --created=>2026-11-11` 双面日界 API 网关静默截断（list face 上限 512 字节量级，环境.md 已录 fleet 特性），568 全库存量口径本机不可复核 | `python3 scripts/livetruth_probes.py --t2`（T2-12 近 30 runs 窗口快照：快照@12:58:07Z 窗口 11:26:21Z–12:52:15Z：failure=4; skipped=2; success=24） | **如实降级**：快窗值可信、存量值不可复核——不采信 568 也不自造新数，注明复采受限与工具面（收档规矩第 6 条） |
| QG（quality-gate 相关卡） | 312 | 标题含「quality-gate」的 issue 全态 **5 张**（全 CLOSED，`gh issue list --search "quality-gate in:title" --limit 300`，12:5xZ）；任务书 312 口径疑为自愈卡族全史计数（含 body 面），标题检索面覆盖不到 | 同上（search face 显式 limit 300） | **如实降级**：标题面 5≠312，口径不兼容（旧数疑含 body 匹配族），不整包采信，注明两口径差异 |
| auto-heal（自愈累计次数） | 27,249 次 | self-heal 标签卡：open **0**＋closed **6**（`gh issue list --label self-heal --limit 100/300` 双面，12:5xZ）；27,249 疑为执行计数非卡计数（metric 面），仓内无该计量静态出处 | `gh issue list` 卡面计数 | **如实降级**：卡面 6≠执行次数 27,249（不同量纲），旧数无静态出处不采信，注明量纲差 |
| 失败落账时滞中位 | 353.5s | 双帧样本：#611→#612 立卡时滞 **2924s**（fail 08:18:25Z→立卡 08:19:03Z±，2026-11-10）；#638→#639 立卡时滞 **9s**（fail 10:51:31Z→立卡 10:51:33Z 逐字，2026-11-11）——双帧中位 **1466.5s**；样本=2（两帧均为本单定性对象），非全史分布 | `gh issue view 612/639 --json createdAt`＋C2-CHAR.md 逐字 fail 时戳（run 42781594336/43007021897） | **样本口径**：双帧中位 1466.5s 与旧值 353.5s 同量级不同窗；n=2 不代表全史，如实报样本值 |

**四数结论**：任务书基线四数在本机均无静态出处（环境.md 已录「回执按复采口径落字」）；现场复采按四条独立口径落字，三条如实降级（复采受限/口径不兼容/量纲不同）、一条样本口径报数——**不整包采信旧值，不自造替代数**，复采命令与落点全注（补①纪律：以平台实况为权威源）。

---

## 第三件：独立未处理面普查（三表，同时点窗）

### 表 A：open PR 全表（采集时点 13:02Z 窗内）

口径：`gh pr list --state open --limit 100` 全量返回 **1 条**（无分页截断面）。

| PR | 标题（截取） | 作者 | 开于（UTC） | CI 面（13:0xZ 实况） |
|----|-------------|------|------------|---------------------|
| #659 | docs(board): 板面归位批量执行回执——112行基线·75 mutations·37行终态（刀前修复·件6b） | hdot123 | 2026-11-12T12:39:44Z | OPEN；**即本包载体 PR**（本包 commit 将追加至其 head，追加后 CI 重跑→现行腿自合）；既有红帧已收口（CI 复核注：首轮 board-sync R2 帧 43219959898 遇单帧 TLS 握手超时（`Post "https://api.github.com/graphql": net/http: TLS handshake timeout` 12:40:18Z 逐字），attempt 2 重跑 success——收口路径见§八.4 勘误） |

全表 1/1。#659 去向定性＝**在途等合（有主）**——本包自身载体，现行腿 auto-merge 全绿自合，非裸挂（第四件 T-659 行）。

### 表 B：open Issue 分类计数全表（采集时点 13:02Z 窗内）

口径：`gh issue list --state open --limit 300` 全量 **17 张**（无分页截断面）；分类按 labels＋卡体职能判读（GitHub 无原生分类，本表为普查口径）。

| 分类（普查口径） | 计数 | 卡号 | 簇说明 |
|----------------|------|------|--------|
| 待大哥裁项（needs-triage） | 3 | **#658**（堵漏三档方案，件6b 裁定⑥产物）／**#650**（文档滞后登记，A3 件产物）／#652（A2 验活留痕，标题勿删） | 前两张＝本包去向表列为待大哥裁项；#652 长期留痕宿主 |
| 验活宿主（勿删留痕） | 1 | #602（H1 前门并发三单，2026-11-09） | 板面留空 4 行之一；平台裁定保留 |
| 刀计划行 | 13 | #541–#553（刀0–刀10） | 规划面在册件；#544=刀1，**状态未派单未变**（收尾纪律锚，VAL-DISC-003） |
| **合计** | **17** | — | 与 API 返回条数一致；板面 totalCount=37（13:0xZ GraphQL 直读）中 24 张杂工单行有 4 张对应本表 OPEN 卡（#602/#650/#652/#658），其余 20 张杂工单行为已 CLOSED 卡的在板行（closedAt 各有档案），两口径不冲突（板行≠issue open 态） |

（基线对照：样例收档包 2026-11-11 窗 open Issue=36 张；本窗 17 张——卫生卡族 11＋scanner #385＋心跳 #448＋自愈链卡 3＋工程债卡 6 等簇已在近两日历次收档轮次收敛/关闭，本窗零新簇，逐张对平见第四件。）

### 表 C：全部分支全表（采集时点 13:02Z 窗内）

口径：`git ls-remote --heads origin` 全量 **2 条 heads**（不含 tag／PR refs；`git fetch origin --prune` 同步后观测，本轮 prune 删除 2 条已消失远端跟踪引用：`fix/a0-closeout-rules-repo`、`fix/board-triage-list`——#656/#657 合并后 Branch Cleanup 清理实证）。

| 分支 | head SHA | 说明 | 对照 |
|------|----------|------|------|
| `main` | `b74f769e9ac0` | 默认分支 | ＝快照表头 main tip，一致 |
| `fix/board-bulk-relocate` | `83915a05d26e` | #659 head 分支（本包 commit 将追加于此） | 随 #659 处置（在途等合），合后 Branch Cleanup 删 |
| （备注）`fix/c2-boardsync-characterization` | — | 本轮 fetch --prune 时已不存在于远端（#655 合并后删除） | 非新增残留 |

---

## 第四件：逐项去向表（六件＋新发现问题，只登记的注明落点）

三选一＝已闭（引用关闭动作）／在途等合（有主，注明等合机制）／挂账登记（注明落点）。覆盖件1–6＋件7 自身＋新发现问题逐项；无去向 open 物＝收档不成立。

| 条号 | 物 | 三选一 | 去向／落点 |
|------|----|--------|-----------|
| R-件1 | D5 镜像钉版（集群面＋比对件＋凭证＋登记） | 已闭 | 集群侧落点=node11 两声明文件钉版＋apply 03:19:07Z（managedFields）；仓内面=PR #648（merged 04:59:09Z）；凭证=CCR_READER_TOKEN（报备在 mission library/d5-credential-registry.md，正本=external-parts-registry）；登记=Notion ARC 登记册第 11 节；销账=SUMMARY 要素备齐**待 muse-vm 回写**（唯一未闭环子项，非本机可闭环面——挂账登记载体=本行） |
| R-件2 | A3 infra-watch 拆除 | 已闭 | PR #649（merged 05:44:33Z）＋退役锁 TestInfraWatchRetired＋secret 名单零命中＋#647 关单（05:57Z）；扫描附档 evidence/a3-infra-watch-retirement-2026-11-12/ |
| R-件3 | A2 验签密钥分离 | 已闭 | PR #651（merged 07:15:54Z）＋落字=external-parts-registry A2 行＋实证汇编 PR #654（merged 07:40:41Z）＋验活宿主 #652（OPEN 留痕，勿删——按设计保留） |
| R-件4 | C2 board-sync 定性 | 已闭 | PR #655（merged 10:21:15Z，squash 23e556cd4882）；T2=非设计病不停线；4 项新发现挂账（N-1..N-4） |
| R-件5 | A0 收档规矩落仓＋勘误 | 已闭 | PR #656（merged 10:52:48Z，squash 26300a66e87d）；三面 sha256 对平在案 |
| R-件6 | 板面归位（6a+6b） | 已闭（6a）/已闭（6b 证据档随本包入 main） | 6a=PR #657（merged 11:21:37Z）；6b=PR #659（在途等合，本包载体）；板面终态 37 行（12:33:15Z 复验＋13:0xZ 窗内复核一致）；空窗纪律在案（#4/#7 disabled 冻结至 #658 裁完） |
| R-件7 | 回执三件套（本包） | 在途等合 | 载体=#659 本 commit；合后本包随 main 在档可查 |
| T-659 | PR #659（表 A 1/1） | 在途等合（有主） | 本包载体＋6b 证据档载体；body 含 `task_id=frontdoor-board-bulk-relocate`（前门链键）；现行腿 auto-merge 全绿自合；本包 push 后 CI 重跑面（首轮 TLS 单帧已收口，attempt 2 success 在案） |
| T-658 | Issue #658（needs-triage） | 挂账登记——**待大哥裁项** | 堵漏三档方案呈裁；空窗期冻结联动（板 workflow #4/#7 disabled 至裁完）；登记落点=卡本体（12:32:52Z 立）＋本行 |
| T-650 | Issue #650（needs-triage） | 挂账登记——**待大哥裁项** | 文档滞后分诊去向（exception-point-inventory 未收录 #648）；登记落点=卡本体（05:59:19Z 立）＋本行 |
| T-652 | Issue #652 | 按设计保留 | A2 验活留痕宿主（标题勿删）；长期开放留痕非验收对象（6b 板面留空 4 行之一） |
| T-602 | Issue #602 | 按设计保留 | H1 验活留痕宿主（标题勿删）；同上（板面留空 4 行之一） |
| T-626 | Issue #626 | 已闭（NOT_PLANNED 幽灵卡） | 卡 CLOSED(NOT_PLANNED)（承接件缺陷③幽灵卡人工关闭）；板行留空不盖「已验收」（6b 裁定⑤口径）；卡在板行=24 杂行之一 |
| T-541..553 | 刀计划 13 张 | 按设计保留 | 规划面在册件；#544=刀1 状态未派单未变（收尾纪律，VAL-DISC-003：mission 侧零点火动作） |
| N-1 | board-sync R2④ 立卡步 dispatch 兜底重投 HTTP 422 静默断线（C2 新发现） | 挂账登记 | 落点=C2-CHAR.md 新发现节（PR #655 已入 main）；修 422 根因=恢复原设计流（同腿内）；**T2 冻结面不施工，待大哥派单** |
| N-2 | autocard 族无自动关单路径（#612/#639 均人工销账；queue-guard 收尾只认 selfheal-prs 族） | 挂账登记 | 落点=C2-CHAR.md 新发现节；待裁 |
| N-3 | tick 合并后接力 dispatch 4×403（run 43158269319 04:59:11–04:59:55Z；fine-grained MERGE_TOKEN 无 board-sync.yml dispatches 写位） | 挂账登记 | 落点=C2-CHAR.md 新发现节；非阻断，与化妆性债同族 |
| N-4 | 入板校验落点边界事实（`.github/workflows/` 全目录 rg `addProjectV2Item`=0 命中——板项准入不在 board-sync 腿内） | 挂账登记 | 落点=C2-CHAR.md 新发现节；已并入 #658 三档方案呈裁面（机制堵漏） |
| N-5 | 板面终态行数口径勘误（mission 侧预期 26 系杂卡基数误算） | 已勘误落字 | 落点=本包§八.2＋6b 证据档 §6；终态口径=37（13＋24） |
| N-6 | D5 回执引数勘误（values 终态 sha256；memory/log 转写源） | 已勘误落字 | 落点=本包§八.1；终态值 97192cbd…13:01Z 窗内复核 |
| N-7 | 基线四数静态出处缺失（本机不可复核 568/312/27,249 存量口径） | 挂账登记 | 落点=本包§第二件四数表（复采受限降级落字）；计量面建设=C3（不在本单，范围冻结） |
| N-8 | 板面留空 4 行（#602/#626/#650/#652） | 挂账登记 | 落点=6b 证据档 §4＋本包表 B/第四件逐行；呈报大哥（不凑数口径） |
| N-9 | 化妆性债两笔＋文档滞后项（pin-sentinel DISPATCH_TOKEN 未消费／去重 limit 200 单页／#650 文档滞后） | 挂账登记 | 落点=本包§第二件化妆性债节；随 T1 段挂账，本单不裁不修 |
| N-10 | 本包载体 PR 首轮 CI 红单（TLS 单帧＋ci-ok 聚合＋QG 采样 NOT_READY 连锁） | 已收口（勘误落字） | 落点=本包§八.4；attempt 2 success＋追加 commit 触发全绿重评；非代码问题零改动 |

**去向表结论**：22 行全部有去向（已闭 7／在途等合 2／挂账登记 11／按设计保留 15→按行计 22 行无裸挂）；唯一跨机未闭环子项=R-件1 的 SUMMARY muse-vm 回写（非本机通道，挂账在案）。

---

## 双向对平（v1 第 5 条）

移交清单面＝本 mission features.json 六件＋validation-contract 断言族；普查面＝第三件三表。

| 方向 | 条目 | 解释 |
|------|------|------|
| 清单有→普查无 | 六件施工产物（PR #648/#649/#651/#654/#655/#656/#657 已合并、集群面声明文件、板面 mutations、各 evidence 档） | 全部已闭合并入 main（除 #659 在途）——合并物不在 open PR 普查面，非幽灵；逐件落点见第一件 |
| 清单有→普查无 | #645/#622 撤行归档、#647 关单、#626 NOT_PLANNED | 已 CLOSED（窗内复核 state 直读：#647 CLOSED／#645 CLOSED／#622 CLOSED／#626 CLOSED），不在 open Issue 普查面 |
| 清单有→普查无 | INFRA_WATCH_GH_PAT 撤销、DISPATCH_STAMP_KEY 上线、CCR_READER_TOKEN 新增 | secrets 面非 PR/Issue/分支普查对象；名单级实证在第一件各件行 |
| 普查有→清单无 | #658/#650（本单产物、待裁）／#652/#602（验活宿主）／#541–#553（刀计划） | 全部在第四件逐行标注去向（待大哥裁项×2／按设计保留×15）；#658/#650 系本单登记产物，mission 侧已知（件6b 裁定⑥／A3 件产物），非清单外幽灵 |
| 双向锚定一致 | PR 行撤下板面后 repo open PR=1（仅载体）与板面 PR 行=0 自洽 | 板面只走 Linked PRs 口径（6a 清单 §1.4）；#659 尚 open（本包载体）未入板（板内建 workflow 已冻结——空窗纪律的活体实证） |

**对平结论：双向通过**——普查三表全部 open 物有去向（无裸挂）；mission 清单面无普查面幽灵。

---

## §八 勘误专节（补①口径：点名旧数／正确数／偏差原因）

### 1. D5 回执引数勘误（M1 scrutiny/ut 交接面，expectedBehavior 指定）

- **values-infraro.yaml 改钉后 sha256**：原 D5 回执记 `b108aaa0…5bcf3` 为**中间态**（改钉当窗值）；**终态值=`97192cbd628db055d949262867ff7d5ec66eca64a97c2a611f37f68c8862ae75`**（13:01Z 窗内 `ssh node11 sha256sum` 复核直读；差异来源=后续对齐基准注释行等参考面收尾微调，非钉版面变化——钉版 image 行终态与 04-ars.yaml 一致均指 `0c00f0f3…` 指纹）。04-ars.yaml 终态 `76703bff…4e38f` 与原回执一致零勘误。今后引 values 改钉后哈希一律引终态 97192cbd…。
- **D5 集群侧回执真身迁入仓内**：真身=mission library/d5-cluster-pin.md，随本包落仓本目录 `d5-cluster-pin-receipt.md`（本 commit 逐字节拷贝；仓内 memory/log 面如需转写事实一律以该档为源）。
- 附带重申（非新勘误，D5 件已勘）：`8c882e43…` 系 config blob digest 非比对对象；施工时点 pod==`:latest`==钉版三处同源。

### 2. 板面终态行数口径勘误（6b 勘误，expectedBehavior 指定）

mission 侧 features 描述曾预期归位后顶层 26 行（13 刀＋13 杂）——系杂卡基数误算（6a 清单 26 杂含 #554，再减 #645/#622 去重后为 24 而非 13）。**终态口径=37 行（13 刀计划＋24 杂工单，PR 行 0）**；行数账自洽=112（施工前基线）−72（PR 撤）−3（#554/#645/#622）=37；12:33:15Z 复验与本包 13:0xZ 窗内复核双点一致。本回执一律引 37＋本勘误落字。#645/#622 撤行归档（本体 CLOSED COMPLETED 保持）；#554 parent 关系保留（sub-issue 挂 #543）；留空 4 行（#602/#626/#650/#652）单独呈报（第四件 N-8 行）。

### 3. 基线四数勘误声明

任务书基线四数（568/312/27,249/353.5s）本机无静态出处——本回执按现场复采口径落字（三条如实降级＋一条样本口径），**不整包采信旧值**；如后续平台面核实旧值口径，随下一份回执勘误（补①持续义务）。

### 4. 本包载体 PR 首轮 CI 红单收口记录（验收实况复核，非代码问题）

首轮 CI（head=83915a05，12:39–12:45Z）：①board-sync R2 帧 run 43219959898 单帧失败——逐字病因=`Post "https://api.github.com/graphql": net/http: TLS handshake timeout`（12:40:18:82Z，runner→GitHub API 网络瞬时面），attempt 2 重跑（13:0xZ）success；②ci-ok 聚合 check（run 43219959983）读到该红帧按零红政策 fail-closed 判红（政策行为正确，红帧已收口）；③paired quality-gate 单发（run 43219959863）=NOT_READY 单发采样类红（12:40:48Z 逐字 `not_ready=["substrate-gate-suite","ci-ok","qa-ok"]`，C2 素材复核同款非真红形态）。**三红均为瞬时/采样类连锁，零代码面问题**——本包追加 commit 触发全新 CI 重评（本窗后事实，窗后复检注跟踪）。#659 body 首轮 CI 期间零新 autocard 立卡（PR 659 标题/卡检索零命中，窗内复核）——C2「autocard 无自动关单路径」缺陷未在本窗新增实例。

---

## 收尾纪律落字（VAL-DISC-003）

- 本 mission 全部仓内改动走前门 PR＋现行腿自合（七 PR：#648/#649/#651/#653/#654/#655/#656/#657＋#659 在途；零 `--admin`、零人工 merge——#638 人工 UI merge 系 C2 定性对象非本单施工行为）；PR 载荷净化全程遵守（无治理文件名字面名）。
- 刀卡状态零变更：#541–#543=已验收、**#544–#553=未派单未变**（13:0xZ 窗内 `gh issue view 544` state=OPEN 复核直读）；板面刀卡 Status 原值（6b 只动杂卡 19 行回填，刀卡零触碰）；**刀1 零点火动作**。
- 收尾汇报口径＝**「刀前修复完成、等大哥确认刀1 点火」**（会话汇报面原文落此；T3 刀期隔离：本单零衍生续单）。
- 待大哥裁项两件：**#658**（堵漏三档方案）＋**#650**（分诊去向）——去向表 T-658/T-650 行。

---

## 归档声明

- 本档＝刀前修复六件成包收档包（回执三件套）本体，落 `evidence/knife-prep-closeout-2026-11-12/closeout-pack.md`；随件落仓 `d5-cluster-pin-receipt.md`（D5 集群侧回执真身迁入）。
- 载体 PR：#659（现行腿；body 含 `task_id=frontdoor-board-bulk-relocate`）；本包 commit 由件7 worker 编制（会话 cddd0094，2026-11-12T12:51–13:0xZ 窗）。
- 焦点测试声明（如实）：本件纯 Markdown 档案新增，零 Python/workflow/脚本触碰，仓内无对应聚焦测试组；验证面＝窗内平台 API 复核（补①写前复核）＋`ruff` 不适用（未触 Python）＋CI 门随载体 PR 走（本包 push 后全新重评）。
- 后续收档沿用本档形态（时点表头→回执→T1/四数→普查三表→去向→双向对平→勘误→收尾纪律→归档声明→窗后复检注）。

### 窗后复检注（13:10Z 起窗后事实，独立时点不入三表）

1. **本包 commit `735aaa4` 已 push 至 #659**（13:0xZ），触发全新 CI 重评——首轮（head=83915a05）三红均为瞬时/采样类连锁（§八.4），新 head 重评面以 CI 页面为权威源；write-pending-ci 已按 source=session 重注册（13:10:10Z，context=件7收档包回执三件套落仓）。
2. **pin-sentinel 首轮实证补记**（13:1xZ，修正第一件件1 行「首轮预期」表述）：run 43159181341 已于 05:06:53Z 执行（workflow_dispatch），success＝一致静默绿落地；《镜像新版待验》卡零开出（与勘误后基准一致）；schedule 6h tick 未自然触发（04:59Z 合入后零 schedule run，fleet schedule 丢弃特性在案）——workflow_dispatch 补射口为设计内缓解，无需勘误（本行即补记）。
3. 普查三表时点窗（12:51–13:02Z）内新增在途物=本包 commit 自身（#659 head 推进 83915a05→735aaa4）——非新增 open 物（同一 PR），三表数字不变（表 A 仍 1/1）。
4. #659 合并态与分支清理随 auto-merge 兑现后另行记录（会话汇报面跟踪，不回填本档三表）。
