# PR 流水线红事故报告（54 号件 · VAL-M2-INCIDENT · 2026-11-25）

> ## Dated correction（UT-R1 修复批，2026-11-25 · scrutiny DF-2/DF-3 实证修正）
>
> 正文保留不删（canonical 事故档逐字留存），以下四点事实经 scrutiny r1 对照
> gh 一手源复核后更正；更正后结论面（打回终局/#850 合规边界/残留根治）全部
> 不变，其中第 1 点是「事故纪律禁止行为」的最强单例，**不得按正文弱化**：
>
> 1. **「PR 层各自独立 base=main」对 #848 不成立**：`gh pr view 848` 实测
>    `baseRefName=step5-m2-governance-verdict`（#847 头分支），时间线无
>    base_ref_changed 事件——#848 是 GitHub PR 层真堆叠（基为红分支），
>    恰是流水线事故纪律所禁止形态的最强实例。base=main 仅对
>    #846/#847/#849 成立。#848 近空 CI 帧（仅 12 check）成因＝非 main 基
>    未触发 `pull_request→main` 触发面，**不是** rollup 调度假象。
> 2. **§2.3 残留面「runner 浅克隆取不到对象」成因表述有误**：ci.yml pytest
>    job 用 `fetch-depth: 0`（全历史检出）。真因＝squash-merge 的 ref-graph
>    特性：full-depth checkout 只取 PR merge ref 与基历史，4256120 只存在于
>    已删分支的 first-parent 链，squash 合并不把它带进 main——「不可达」
>    特指「新鲜 CI 检出的 ref 图里没有该对象」（GitHub API 仍能解析该 sha，
>    对象未销毁）。
> 3. **#850 自身亦有红帧（正文时间线未记）**：合并前三个中间头 ff89dc0 /
>    6e54893 / 1ca7e89（20:19Z–20:35Z 间 CI cancelled/failed，其中 6e54893
>    红＝test_extract_linkback_dedup 2 failed），20:45Z 转 9c6a409 才绿。
>    #850 的红转绿路径应入时间线（正文 §一 #850 行只记创建与合并两端）。
> 4. **「21/21 pass」合并帧计数口径更正**：按 head 9c6a409 的 check-run
>    completed_at 重算＝**19 个互异合并前 check 全 success**（末个
>    quality-gate 21:10:31Z，早于 21:13:51Z 合并），其中漏记 lint-bundle；
>    另有 4 个（Inflight slot release / authorization-gate / Board sync /
>    cleanup）在合并**之后**完成（21:15–21:16Z），属合并后触发，不能作
>    合并帧证据。实质结论不变且略增强：合并头零 failure/cancelled，例外
>    条款成立（55 号件同句按本口径对平）。

裁定输入：用户 2026-11-25「M2 链 CI 红按严重流水线事故处理，禁止红合并；
红 PR 全部打回，根治问题」。本报告为事故五节全量记档：时间线／根因／影响／
处置／防再犯。取证全部 gh 只读（PR 元数据＋checks＋job 失败日志）＋本地
git 对象考古（dead-chain SHA 可达性以 GitHub 新鲜克隆复核）。

## 一、时间线（全部 UTC，来源 gh PR 元数据与 job 日志时间戳）

| 时刻 (UTC) | 事件 | 取证 |
|---|---|---|
| 11-24 15:54:50 | #846（mpub 批，step5-m2-mpub-resolver）创建 | gh pr view 846 |
| 11-24 15:59:19 | **首红**：#846 Security & Policy Tests 红——`tests/test_module_wall.py::test_json_report_shape` FAILED `AssertionError: assert 10 == 9`（1 failed, 729 passed, 2 skipped）；同帧 pytest/test-groups/type-bundle/quality-gate/ci-ok/qa-ok 六 check 相继红 | run 45430985029 job 138575888168 失败日志 |
| 11-24 16:44:28 | #847（governance 批）红态下创建（**git 分支堆叠**：#846..#849 逐层 parent 链；PR 层各自独立 base=main——53 号件 §5 实证 ci.yml 仅在 pull_request→main 触发，堆叠帧跑的是各自分支头的 CI） | gh pr view 847＋链 parent 考古 |
| 11-24 16:51:30 | #847 红：同一锁 `assert 11 == 9`（registry 两缝已入，锁仍 9，失败枚举里 11 缝点名）；**且新增第二红**：pin 等价契约红——#847 改写 `actions/governance-check` 判定体后未前移自仓 pin（仍 87ab0ae），HEAD 帧 diff 非空 | run 45440636216 job 138610454528（pin 失败 reason 原文留痕 53 号件 §5 同源） |
| 11-24 18:00:56 | #848（extract_linkback 批，head=504974b）红态创建；**链上缝锁修复（9→11）随该提交落地** | gh pr view 848＋git log 504974b |
| 11-24 19:14:12 | #849（prq 退役批，head=10ded82）红态创建 | gh pr view 849 |
| 11-24 19:21:48 | #849 pytest 红帧：唯一失败＝pin 等价契约红（#849 树仍持旧 pin 87ab0ae——pin 前移修复在链尾 #850 载体提交上）；type-bundle 红面：mypy strict 对 mpub 批裸名委托 `publish_findings.py:41 import module_resolution` 报 import-not-found ×2（16:03 起该红已存在于 #846/#847 type-bundle 帧，#849 帧同因红） | run 45468069960 job 138708226849＋job 138708226284 |
| 11-24 20:09:10 | #850（droid-review 调用面批，head=9c6a409）创建；随后 base 改 main＋close/reopen 触发 CI（53 号件 §5） | gh pr view 850 createdAt＋53 号件 §5 |
| 11-24 21:13:51 | **#850 squash 合并入 main**（d4a13ab，squash 提交携带链上 11 枚提交的全部树内容），合并时点全部 required checks 绿（21/21 pass，合并帧复核见 55 号件） | gh pr view 850 / gh pr checks 850 |
| 11-24 21:20:52-21:21:06 | #846/#847/#848/#849 依次关闭（CLOSED，未合并） | gh pr view（closedAt） |
| 11-24 21:22:45 | #851（m2 链收尾档批，docs-only）创建即红：pytest 唯一失败＝pin 等价契约 `Found 2 self-repo action references not content-equivalent ... returncode=128`——**残留事故面**：链尾 pin 前移提交把两处 pin 锚到链头 4256120，该提交只存于已关闭链分支，squash 合并不携带链历史，runner 克隆对象不可达 | run 45490501867 job 138796991537 |
| 11-25 | 本批（根治 PR #852）：pin 重锚 main tip d4a13ab＋缝锁动态化＋本报告落档；批内首跑红（guards/pytest/test-groups/ci-ok：新落 library/count-locks-discipline.md 未入登记 → RED unregistered-new-file，本地 stash 前守卫跑时文件未 git add 故绿——本地/runner 差集第三实证），同批修复＋双向探针留痕（56 号件），重推后 CI 绿 | run 45502107104 job 138827777017＋56 号件 |

关键结构事实（两枚，均考古实证）：
① #846-#849 是 **git 分支堆叠链**（a1f3893→7be7cfd→4256120→fb29868→
504974b→10ded82→9c6a409 逐层 parent），但 PR 层各自独立 base=main——
ci.yml 仅在 pull_request→main 触发，四个 PR 的 CI 评估的是各自分支头，
红帧逐帧不同（首帧缝锁红→pin 等价红入列→链内修复后 pin 等价红独存）。
② #850 的 squash 提交（d4a13ab）**内容上收编了链上 11 枚提交的全部树
内容**（四批生产面＋三枚链上红转绿修复：缝锁 9→11、pin 前移、
extract_linkback 真源物化），但 **不携带链的历史提交对象**——一切引用
链头 SHA（4256120）的面在合并后从根上悬空。

## 二、根因（三面叠加，非单一缺陷）

### 2.1 触发根因：缝计数锁字面值漏随登记推进

`tests/test_module_wall.py::test_json_report_shape` 硬编码缝计数字面锁
`assert len(data["seams"]) == 9`（9＝第四步 B3 原批缝数）。本链 mpub 批
（`mpub-delegates-shared-resolver`）与 governance 批
（`governance-twin-shared-verdict`）向 `module-capabilities.toml`
`direct_connection` 追加两缝（9→10→11），锁值未随登记推进——runner 全仓
JSON 报告实读 10/11 缝，断言红。

#846 首红帧 `assert 10 == 9`（mpub 一缝已入）；#847 红帧 `assert 11 == 9`
（两缝全入）。锁修复（9→11）由链上提交 504974b（**#848 载体头提交**）落，
随收编 squash 进入 main——现 main 树该锁已对平（本批再进一步动态化，见防
再犯）。附带红面（非本根因、同链记档）：type-bundle 在 #846/#847/#849 帧红
＝mypy strict 对 mpub 批 `publish_findings.py:41` 裸名委托报
import-not-found ×2，链尾修复提交随 #850 落 main 后已绿。

### 2.2 本地/runner 差集根因：本地门禁集不含计数锁载体文件

本地门禁集（mission services.yaml `test` 九契约文件）不含
`tests/test_module_wall.py`。各批 worker 本地跑聚焦契约集全绿，计数锁红
只在 runner 全量面（Security & Policy / pytest job）暴露——**本地绿≠可
合并**的结构性盲区。对照：`tests/test_api_b3_contract.py` 的同源缝计数锁
（`assert len(seam_ids) == 9→11`）**在**门禁集内、同批同步推进，从未红——
锁在门禁集内的载体没有出事，出事的恰是门禁集外的载体，差集根因实证。

### 2.3 持续红根因（红链期间逐帧红面）与残留根因（合并后仍红）

红链四帧的红面构成（gh 失败日志逐一取证）：
- **#846 帧**：缝锁红（`10 == 9`）＋ mypy strict 裸名委托红 ×2
  （type-bundle；checkout 残缺告警同帧出现）。
- **#847 帧**：缝锁红（`11 == 9`）＋ **pin 等价红新入列**——#847 改写
  `actions/governance-check` 判定体（50 行 diff）后未前移自仓 pin（仍
  87ab0ae），HEAD 帧 `git diff 87ab0ae..HEAD -- actions/governance-check`
  非空 → pin 等价契约红（reason 原文留痕于 job 日志与 53 号件 §5）。
- **#848 帧**：链头 504974b 已携带缝锁修复（9→11），但 CI 评估帧仅四
  check 落地（rollup 4 SUCCESS＋12 SKIPPED，重型 family 未落帧），红面
  以 #849 帧为准绳——四 PR 的持续红以共同根因链叠加呈现。
- **#849 帧**：pytest 唯一失败＝pin 等价契约红（#849 树尚持 87ab0ae，
  pin 前移修复在链尾 #850 载体提交上）；type-bundle 红＝mypy 裸名委托
  ×2（同 #846/#847 因）。

- **残留面（合并后，#851 起每个新 PR 都红）**：链尾 pin 前移修复
  （87ab0ae→4256120，随 #850 squash 落 main）把
  `.github/workflows/evolution-governance.yml:48` 与
  `docs/onboarding/templates/evolution-governance.thin-caller.yml:25` 的
  自仓 pin 锚到 4256120。squash 合并后该提交只存在于已删除的链分支，
  不可达 main 历史；runner 浅克隆取不到对象，`git diff` 返回码 128，
  pin 等价契约红——且 `_is_ancestor` 返回 None（对象缺失）不满足 G-1
  前向豁免，双帧全红。**本地克隆因保留全量旧对象而绿**——本地/runner
  差集的第二实证（证据：GitHub 新鲜克隆 `git cat-file -t 4256120` →
  `could not get object info`，`merge-base --is-ancestor` → 128；
  d4a13ab → commit，is-ancestor rc=0）。自仓 pin 的正确目标＝可从 main
  历史可达的提交（本批重锚 main tip d4a13ab）。

## 三、影响面

- **直接面**：#846-#849 四 PR 全链红（每帧 7-8 check 红，红面构成见根因
  §2.3；共同基面＝pytest/type-bundle/quality-gate/Security & Policy/
  test-groups/qa-ok/ci-ok）；四 PR 最终 CLOSED 未合并，内容以收编方式经
  #850 落 main。
- **流水线面**：红态窗口 15:59Z→21:13Z 约 5.2 小时；期间 main 持续无进批
  合并（#850 是窗口内唯一合并）。
- **残留面（最重）**：合并后死 pin 使**一切后续 PR**（含 docs-only）
  pytest job 必红——#851 实证——管线实质冻结，直至本批重锚。
- **非影响面（如实划界）**：main 合并内容本身零丢失——#850 squash 与
  链头树全仓 diff 零生产面差异；merged PR 的 uses_sha 等价契约、mypy
  type-bundle、extract_linkback 真源物化三枚链上修复均已随 squash 在 main。

## 四、处置

- **打回终局（#846-#849）**：四 PR 已是 CLOSED 未合并态（21:20:52Z/
  21:20:55Z/21:21:03Z/21:21:06Z 依次关闭）。按用户「红 PR 全部打回」裁定
  登记为打回终局：mergedAt=null、mergeCommit=null（gh 实证四件全空）。
  分支处置：四条链分支（step5-m2-mpub-resolver／-governance-verdict/
  -extract-linkback-dedup/-prq-retirement）已删除（git ls-remote --heads
  实证零残留，仅剩的 step5-m2-dar-chain-closeout 属收尾档批 #851 载体，
  非红链分支）；收编内容归属 #850（squash d4a13ab 携带链上 11 枚提交的
  全部树内容，全仓树 diff 零生产面差异；headRefOid 归档：
  #846=7be7cfd／#847=fb29868／#848=504974b／#849=10ded82——对象随分支
  删除不可达，以本行文字为准存档）。零残留可打回物：四 PR 无 linked
  issue（#851 收尾档批已核验登记），红链头 SHA 唯一活引用＝两处死 pin
  （本批重锚后归零）。
- **#850 处置边界（如实，不缩小不扩大）**：#850 合并时点（21:13:51Z）
  全部 check 绿（21/21 pass，合并帧复核 transcript 见 55 号件）——按用户
  纪律「例外认定只有一种：合并时点 checks 实际全绿」，#850 的合并行为
  本身未违规；其携带的缝锁修复（9→11）与另两枚链上红转绿修复（pin 前移、
  extract_linkback 真源物化）是根治件，不回滚。#850 打包了四批红链改动，
  这一收编形态本身属「红链收编成新 PR 绕过红线」的禁止形态，唯一使其
  合规的是其合并时点全绿——流程上以合并帧为准绳，内容归属如实记档
  （红链四批＋droid-review 调用面批＋三枚链上修复）。
- **残留根治（本批）**：两处死 pin 重锚 d4a13ab（main tip，可达＋前向
  豁免成立）；缝计数锁动态化（防再犯 A）；门禁集补差集（防再犯 B）。
- **#851（收尾档批）**：OPEN（2026-11-24 21:22:45Z 创建），唯一红＝死
  pin 残留；本批重锚（#852）合入 main 后，#851 的 merge tree 将携带重锚
  后的 pin，CI 重跑即绿（无需内容改动）。

## 五、防再犯（三项，结构性与流程性双落档）

- **A. 计数锁同步机制化（PR #852 落地）**：
  `test_module_wall.py::test_json_report_shape` 缝计数断言改为从
  `module-capabilities.toml` 实读 `direct_connection` 条目数动态对平
  （`_registry_seam_count()`），不再持字面值——登记增删缝时断言自动跟随，
  「锁值漏随登记推进」一类事故从根上消灭。同源形态的
  `test_api_b3_contract.py` 缝计数锁本就与登记契约测试同文件门禁面，维持
  现状（其锁值 11 与 registry 对平由既有契约测试互锁）。
- **B. 本地门禁集补差集（mission services.yaml 落地）**：新增
  `test-count-locks` 命令＝计数锁载体测试集
  （test_module_wall.py＋同持登记计数的 b3/capabilities/modules 三契约），
  与既有 `test` 并列——凡移动登记计数的批次必须跑。门禁集不含
  test_module_wall.py 的差集盲区就此闭合。
- **C. 纪律双落档**：mission AGENTS.md「流水线事故纪律」节已固化
  （2026-11-25 用户裁定三条：禁止红合并／禁止红态堆叠／worker 提交前
  计数移动必 rg 全仓搜锁点并跑锁载体测试）；本文件＋仓内
  `library/count-locks-discipline.md`（计数锁全清单＋同步纪律）落库，
  后续批次必读。
- **批内自证（如实，不豁免自身）**：本根治批自身首跑即红一次
  （library/count-locks-discipline.md 未入登记 → 守卫 unregistered-new-file，
  runner 实证；本地绿因守卫跑在 git add 之前——与 2.2 同构的本地/runner
  差集第三形态）。按本报告同款纪律处置：同批注册入 M-GOV paths（两 TOML
  ＋声明通道）＋双向探针留痕（56 号件）后重推转绿——事故纪律对本批同样
  适用，无例外。

## 六、纪律结论（红态堆叠 vs 禁止红合并，如实）

- #850 合并时点 checks 全绿（55 号件复核）——**合并行为本身未违规**，
  不属红合并，不回滚。
- 但 15:59Z→21:13Z 红态窗口内，#847/#848/#849 依次在红链头上堆叠创建
  （git 分支堆叠、CI 逐帧红），#850 亦以收编形态承载红链内容——这一推进
  方式本身属流程纪律事故面：若 #850 的任一 check 在合并时点为红，即构成
  用户裁定所禁止的红合并。本次以合并帧全绿收口，属「例外认定」条款的
  唯一合法形态，而非流程无罪证明。红态堆叠的纪律成本已被残留事故面
  （死 pin 冻结管线）实证——后续同类场景必须先修绿或关红再从绿基线重来。
