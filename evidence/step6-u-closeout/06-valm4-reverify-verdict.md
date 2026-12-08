# 06 号件：VAL-M4-004／VAL-M4-007 复验判定记录（四命令重跑＋双面红帧引注＋CI 追溯帧）

第六阶段复验判定证据件（2026-11-28，worker 会话 21104952）。
上游：04 号件（U-2(b) 执法验证）／05 号件（U-3 判词验证）已落档。判定锚＝三线合入后 main tip
`9d468cb`（`9d468cb543d65b9a5eb16ee4587da30ba6138553`＝PR #886 squash merge commit，
2026-11-27T18:02:20Z MERGED）；线锚：R-29(b) `09a82fb`（#870，03:51:49Z）、U-4 `476f3ed`
（#875，10:57:11Z）＋pin 重锚 `5c5cf82`（#876，11:21:34Z）、U-3 `460922c`（#883，16:33:24Z）。
U-1 重登记（PR #887）判定时点在途（OPEN），不属本判定「三件」口径——其断言
VAL-S6-U1-001/002 独立走验证链，不影响 M4 两断言的三件前置。

## 总判读（三态按实）

| 断言 | 判态 | 判定语句 |
|---|---|---|
| VAL-S6-M4-004 | **已验证（翻绿）** | 三件齐备＋新 main 锚断言集四命令全绿＋双面在役红帧证据链引注齐（§1-§3）→ VAL-M4-004 权限分离 CI 执法面复验归位为已验证 |
| VAL-S6-M4-007 | **已验证（翻绿，按两门新口径）** | 两门口径合入＋断言集全绿＋本 mission 合并链 CI 追溯帧按新口径判定成立（§1/§2/§4）→ VAL-M4-007 复验归位为已验证 |

step5 旧账并列留痕：27 项旧账（25 passed＋2 显式未闭合：VAL-M4-004／VAL-M4-007）随收档主件
01 号件定稿并列呈现；本件落字后两项未闭合转入已验证（新证据链见 §3/§4），历史档零回写（§5）。

## §1 前置检查（判定时点只读回读，三件齐备＋两门口径）

- **红帧 ①（governance 在役拦截）**＝04 号件（§9 红帧闭环）：非 owner（JOHN1211222）本人创建
  #880/#881 → `Block non-owner governance modifications` conclusion=failure（completed
  2026-11-27T13:57:25Z／14:22:31Z），日志帧 `PR_AUTHOR: JOHN1211222` → deny 文案 → exit 1；
  两 PR 均 CLOSED 未合入。判定时点只读回读复确认：check-runs API 两帧 failure 在案，
  `PR #880/#881 state=CLOSED、author=JOHN1211222、mergedAt=-`。
- **红帧 ②（--changes 判词）**＝05 号件（§1）：测试 PR #884（draft，仅注释行混合变更集、无声明）
  → guards 步「Module wall changeset guard (PR only)」failure，run `46037806080`
  `RED mixed-registry-change`＋exit 1。判定时点回读：run conclusion=failure（head d1857d94）、
  PR #884 state=CLOSED（mergedAt=-）。预期红纪律：验证 PR 不合入即合规。
- **U-4 保护面合入帧**：#875 mergeCommit `476f3ed`＋pin 重锚 #876 `5c5cf82`；四处同步＋字节孪生
  由 VAL-S6-GOV-001 承载（passed，validation-state 在案）。
- **R-29(b) 两门口径合入帧**：#870 mergeCommit `09a82fb`；契约载体＋测试锚两门化由
  VAL-S6-GATES-001/002 承载（passed）。判定时点线上实读：ruleset（branch protection main）
  enforcement=active，required 恰 `[quality-gate, substrate-gate-suite]`（两门）。
- **U-2 双因子在役复确认**：workflow id 356707926 state=active；
  `EVOLUTION_GOVERNANCE_ENABLED=enabled`（updated 2026-11-26T19:50:00Z）。
- **编号勘误（如实登记）**：feature 文与 mission 文原引「03＝governance 红帧／04＝--changes
  红帧」系计划编号；实际落档＝**04 号件 governance／05 号件 --changes**（03 号件＝#851 归因
  勘误，04 编号已被 U-2 占用后顺延）。本件引注一律按实际编号，判定内容不受编号漂移影响。

## §2 M4 断言集重跑（锚 9d468cb，guard 串行纪律）

| 命令 | 终帧（exit 0） |
|---|---|
| 门禁集 9 契约文件 pytest | **306 passed** in 122.50s |
| 计数锁补差集 5 文件 pytest | **218 passed** in 80.73s |
| guard（pytest 全退出后串行起跑） | `mode=full-repo files=1194 refs_scanned=450 resolved(module=216 syszone=978 unresolved=0) violations=0`＋`clean` |
| lint（ruff check .） | **All checks passed!**（lint 本身 exit 0 门禁绿。如实勘误 2026-11-28：本行原括注「既有 noqa 格式 warning 一条在 scripts/livetruth_probes.py:111」在判定锚 9d468cb 与后续 HEAD（20e35c5/收尾批）复跑均不可复现（`.venv/bin/ruff check .` 输出 All checks passed!，exit 0，无 warning 行）——该括注系判定批次转写失真，lint 绿判不受影响；01 号件 §6.1 同款括注一并勘误） |

- 串行纪律执行：test → test-count-locks 两命令全部退出后才起 guard 进程（契约负探针写删窗口
  零并行暴露）。
- 守卫计数演进按实数：1188（基线）→ **1194**（＋6，恰为本 mission evidence 新档六件
  00-index＋01..05 号件；只增不判退化）。本件自身落档时点仍在判定重跑之后（判定重跑帧
  files=1194 不含 06 号件）；入册后该面自然 +1（files=1195 预期），同一纪律。
- 聚焦集补充帧（两门锚承载面）：`focus-r29-gates` 六文件 → **598 passed, 2 skipped**
  （与 #870 批同值，两 skip 语义同前＝非门锚）。

## §3 VAL-M4-004 判定（三态语句＋双面证据链）

**判定语句：VAL-M4-004（权限分离在真实合并链路的 CI 执法面）＝已验证（翻绿）。**

判据三支齐：
1. 前置三件齐备（§1）：U-2(b) 双因子在役＋非 owner 执法红帧（04 号件 §9）；U-3(a) 接线合入
   （#883）＋判词红帧（05 号件 §1）；U-4 保护面四处同步合入（#875/#876，GOV-001 passed）。
2. 新 main 锚断言集四命令全绿（§2）。
3. 双面红帧证据链引注：在役 governance 拦截红帧＝04 号件（#880/#881，非 owner 本人创建，
   `PR_AUTHOR: JOHN1211222` → deny exit 1）；--changes CI 判词红帧＝05 号件（#884，无声明
   混合变更集 → `RED mixed-registry-change`＋exit 1）。

新证据链登记（step5 旧账 NEW-1/2/3 逐项归位）：
- NEW-1（owner 门 workflow 停用）→ **闭合**：双因子在役（§1）＋非 owner 真红帧双落（04 号件 §9）。
- NEW-2（--changes 判词未接 CI）→ **闭合**：guards job PR-only 步落地（#883）＋判词红帧＋
  声明通道绿帧对照（05 号件 §1/§2，CI＋本地双态）。
- NEW-3（登记面不在保护面）→ **闭合**：U-4 三模式四处同步＋字节孪生（#875，GOV-001 passed）。

口径边界（如实携带，不冒充）：
- 本判定红帧证据＝「执法机制在役」实判帧（governance 对非 owner author deny；--changes 对
  无声明混合变更集 deny）。GOV-003 的 documentedException 口径原样携带：U-4 新增保护模式的
  「CI 独立触发」不成立（触发面有意不扩，保护面 ⊋ 触发面差异留 04 号件 §7 编排器裁度项）——
  翻绿不消除该设计差异，差异属守卫面设计裁定，非执法缺席。
- step5 面的 CLI 拦截面已验证结论原样保留（N3/N4 红帧）；CI 面闭合后 E 面整体＝探针面＋CI 面
  双面已验证。

## §4 VAL-M4-007 判定（两门新口径＋CI 追溯帧）

**判定语句：VAL-M4-007（CI 可追溯性与执行门面，两门新口径）＝已验证（翻绿）。**

**范围勘误（2026-11-28 记录精度更正批）**：本节追溯表原表述「本 mission 全部合并 PR（13 支）」
——**实链为 17 支**（收档时点 13 支后另有 #887 `8c46574`／#888 `6741b57`／#889 `f1d11b5`／
#890 `20e35c5` 四支后续合入，见 01 号件 §6.1 CI 终帧与 Linear TASK-46 17/17 表）。下表 13 行
逐帧复算属实（行内数据零误），但覆盖面表述失准；4 支后续 PR 的 mergeCommit push run
（46069769881／46064159322／46072108817／46073774784）均 success（attempt=1，actor=hdot123，
2026-11-27 窗口回读帧），判定结论在 17 支全链下不变。

判据：
1. 两门口径落地（§1）：#870 合入；线上 ruleset required 恰两门（判定时点实读）；契约载体与
   测试锚两门化＝GATES-001/002 passed；droid-review 重开另行立线（闸1 裁定，非本判定缺口）。
2. 断言集全绿（§2 四命令＋聚焦集 598）。
3. CI 追溯帧回读——本 mission 判定时点已合并 PR（收档时点 13 支；**全链实为 17 支，范围勘误
   见本节头部 2026-11-28 dated 注**）mergeCommit 的 push CI run 终态：

| PR | mergeCommit | mergedAt (Z) | push CI run | 终态 |
|---|---|---|---|---|
| #870 | 09a82fb | 03:51:49 | 45936608433 | failure（stale-actions 首帧，#871 重锚修复，见 01 号件附注） |
| #871 | e988ba5 | 05:12:06 | 45944376603 | success |
| #872 | 150b916 | 05:44:45 | 45947618741 | success |
| #851 | cd9371d | 06:06:02 | 45949706163 | success |
| #873 | 9f9493b | 07:13:13 | 45956956859 | success |
| #874 | 4680571 | 08:21:06 | 45964989784 | success（attempt=2 自愈腿；attempt=1＝已登记偶发用例） |
| #875 | 476f3ed | 10:57:11 | 45986396707 | failure（stale-actions 首帧，#876 重锚修复） |
| #876 | 5c5cf82 | 11:21:34 | 45989824585 | success |
| #879 | 9311bd4 | 13:12:08 | 46005066997 | success |
| #882 | 2ee663a | 14:53:41 | 46020002018 | success |
| #883 | 460922c | 16:33:24 | 46034614167 | success |
| #885 | 83c9cea | 17:46:06 | 46044401330 | success |
| #886 | 9d468cb | 18:02:20 | 46046407949 | success（＝判定锚在役绿帧） |

合并判定帧（required 两门真值）：13 支 PR 的合并均以 head 两门真 success 为前置——
auto-merge 管线合并腿（#851 在案实证：两门 REST 绿判日志＋合并成功行，03 号件）与
mergeable 分类本身以 required 真 success 为前提；lane 语义直合并件（#872/#873 等
纯 .md 收档批）按两门真绿后授权直合并先例在案。抽全帧直证：#879 head a3cf936 →
QG×2＋substrate-gate-suite 三帧 success（12:58:24Z-13:10:12Z）→ 13:12:08Z 合入；
#870 直合并帧（用户授权一次性直合并，ruleset 由真 success check-run 满足）见
validation-state GATES-003 note。

run 归因附录（诚实归因帧，按库归因规则 attempt＋actor 三者齐写）：
- push 面非 success 两帧同为「自仓 pin 首帧不可达」族：09a82fb（run 45936608433，attempt=1，
  actor=hdot123，#871 重锚 auto-merge pin 修复）＋476f3ed（run 45986396707，attempt=1，
  actor=hdot123，#876 重锚 governance-check pin 修复）。两红均为两段式 pin 红窗口（自仓
  action pin 在 PR 分支上锚、squash 落 main 后旧锚不可达约 13 分钟，防腐条款在 01 号件），
  非两门逻辑红，属 pin 可解析性事故——修复后各自后续 main push 全绿（#871 后 5 连、#876 起
  6 连 success 至判定锚 9d468cb）。**连绿计数勘误（2026-11-28，窗口限定口径）**：本行原记
  「e988ba5 起 11 连 success」不成立——该窗口内含 476f3ed 红帧（#875，run 45986396707）。
  按 run id 序逐帧复算：**判定窗口内（13 支，至判定锚 9d468cb 止）最长连绿段＝6 连**
  （#876 5c5cf82 起：45989824585→46005066997→46020002018→46034614167→46044401330→
  46046407949，与上表逐行吻合）；收档全链（17 支）该段延至 **10 连**（#886 后接 #888
  `6741b57`→#887 `8c46574`→#889 `f1d11b5`→#890 `20e35c5` 四支 push run 全 success，
  attempt=1 actor=hdot123 帧载）——「最长 6 连」按判定窗口口径、全链口径 10，两窗口并录。**口径裁定注（2026-11-28
  用户裁定，validation-contract.md M4-007 dated 注同源）**：两段式 pin 红窗口属预期且已修复
  的事故形态，合并链 run 帧判读以修复后终态为准——按此归因口径 VAL-M4-007 翻绿判定维持。
- #874（4680571）push run success 系 attempt=2、triggering_actor=github-actions[bot]
  （自愈腿重跑）；attempt=1 红＝test_error_pattern_detector 严格模式偶发（库内在案），
  非改动缺陷，归因不得记 worker rerun 功劳。
- quality-gate wr 判官面（如实勘误 2026-11-28：本行原表述「4 帧 failure×3 attempts…＝自愈腿
  重跑残帧」与逐帧复核不符，更正如下）：四帧 run 45987636484／45997527554／46017417076／
  46039826742（attempt=3、actor=github-actions[bot]、head 476f3ed／f9ee39c31／cd2e1293fa／
  d1857d947）**均为带判词的真实判定 run，非自愈残帧**——job 日志逐帧复核（qg-judge-target
  判读命令，2026-11-28）：#875 帧＝对 476f3ed push 红帧的判官回声（ci-ok failure/substrate
  missing，outcome=FAILURE）；f9ee39c31／cd2e1293fa 两帧＝`reason=unresolved_pr`（被评对象
  为已关探针 PR #877/#881 的 head，非本表 13 支合并 commit）；#884 帧＝对预期红探针 PR 的
  real 判词（ci-ok failure，lane=full）。四帧均不属合并链判读对象（f9ee39c31/cd2e1293fa
  head 不在 mergeCommit 集内；另两帧是对已归因红帧的判官投影），#884 判词与 --changes 红帧
  证据（05 号件 §1）同向。该 wr 判官与 PR 腿 QG 双载体形态为流水线在册观察面，不作本判定
  缺口；wr 腿 cancelled 帧（Auto Merge wr 并发取旧让新，多 sha 在案）＝库内已登记并发取消
  空洞观察项，零 job 产出，不判红；skipped 兜底腿同理。
- wr 腿 cancelled 帧（Auto Merge wr 并发取旧让新，多 sha 在案）＝库内已登记并发取消空洞
  观察项，零 job 产出，不判红；skipped 兜底腿同理。

口径边界（如实携带）：
- 「run 帧」判读对象＝每 mergeCommit 的 push CI run（13/13 终态 success 或已归因修复首帧）
  ＋合并前置两门真值；mergeCommit sha 上的 run 计数含 wr/schedule 兜底腿（头 sha 过滤特征，
  历史 run 挂新 tip），其中 cancelled/skipped 兜底帧与 wr 判官重跑残帧不属合并链 CI 帧判读
  对象——按此读法「合并链帧全 success」成立；按「sha 上逐 run 无一非 success」字面读法
  则不成立（如上残帧在案），两读法并录。
- step5 旧账的 (b) 面（droid-review 停用）不属本复验翻绿对象——R-29(b) 裁定＝契约口径正式
  修订为两门；旧账 25+2 并列留痕在 01 号件，历史档零回写。

## §5 收尾帧（历史档零改写＋守卫在役）

- 历史档零改写：`git diff --name-only 5d1ae25..HEAD -- evidence/step5-api-unification/closeout/`
  → 空（0 文件）；本 feature 只增 evidence 单 .md（lane 白名单面），step4 旧档本 feature 零触。
  如实注记：HEAD 相对基线在 `evidence/step4-api-wall/` 恰有 2 文件 delta
  （11-crosswalk-table.md＋gen-crosswalk-table.py），全部来自 U-4 PR #875 对生成表与生成器的
  机械再生成（governance.py 加 3 行后 :51→:54 行锚位移），该变更随 #875 合入并在 M2 复核
  （GOV-001 passed，validatedHead＝9d468cb）——属获批施工面，非历史档篡改。
- 自仓 pin 可达性（锚 9d468cb）：三枚全 reachable（auto-merge 09a82fb／governance-check
  476f3ed／branch-cleanup c1839f2）。
- 本件落档后收档主件 01 号件随 s6-m3-closeout-pack 定稿全件对账（断言计数按实数）。

## §6 复核入口

```
# 断言集四命令（门禁集 → 计数锁 → guard 串行 → lint）
.venv/bin/python -m pytest tests/test_api_symbol_contract.py tests/test_api_collab_contract.py \
  tests/test_api_b3_contract.py tests/test_api_scrutiny_fix_contract.py \
  tests/test_api_adv_r1_contract.py tests/test_module_capabilities_contract.py \
  tests/test_modules_toml_contract.py tests/test_module_wall_ci_wiring.py \
  tests/test_documentation_contract.py -x -q        → 306 passed
.venv/bin/python -m pytest tests/test_module_wall.py tests/test_api_b3_contract.py \
  tests/test_module_capabilities_contract.py tests/test_modules_toml_contract.py \
  tests/test_api_symbol_contract.py -x -q           → 218 passed
.venv/bin/python scripts/check_module_wall.py --full-repo   → files=1195 violations=0（判定重跑帧 files=1194；06 号件入册后 +1，同纪律）
.venv/bin/ruff check .                              → All checks passed!
# 红帧回读（gh 只读）
gh pr view 880 881 --json state,author ; # governance job check-run conclusion=failure
gh run view 46037806080 --json conclusion          → failure（#884 判词红帧 run）
gh api repos/hdot123/infraro-core/rulesets         → required 恰两门
# CI 追溯
PRS="870 851 871 872 873 874 875 876 879 882 883 885 886" pr-merge-state（services 命令帧）
gh api "repos/hdot123/infraro-core/actions/runs?head_sha=<mergeCommit 40 位>&event=push"
```
