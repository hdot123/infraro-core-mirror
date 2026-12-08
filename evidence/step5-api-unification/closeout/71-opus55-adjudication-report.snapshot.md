> 落位于 2026-11-26T02:53:43Z by m4-dual-model-adversarial（worker session 93ada51e-02ec-472f-8473-e205c9a03acf）；输入材料＝adversarial-input/ 包；树锚 f74447d（实跑 cd6bb77 分支树，报告内自述）。
> 落位偏差如实记录：opus55-adjudicator 与 glm54-auditor 由编排器并行派发（两 Task 均 2026-11-26T02:21Z 返回），本件未输入 70 号件报告全文——其 §3 为对 GLM 视角的独立预判，与 70 号件 §4「71 必须引用 70」的串行预期不同；两报告交叉一致性对照由 72 号件 §2 承载。处置记录＝同级 72 号件。

MODEL GUARD: OK (claude-opus-5-5)

# Opus 5.5 终审裁决报告（VAL-M4-005 · m4-dual-model-adversarial）

- date: 2026-11-26T02:21:16Z（`date -u` 直取）。实跑树为 HEAD=`cd6bb7718037c3df02e7fa7dac581e7c7dd61858`，即 f74447d 加 8 件材料包；工作区只有预期的未跟踪项 `.mission-research/` 和 `evidence/m-b3/`。
- 只读纪律：全程只用了 Read、Grep、git、gh 只读命令和本地守卫、生成器、聚焦 pytest。临时输出只写在 `/tmp/r*.txt`。没有写仓、没有 dispatch、没有合并。按要求本报告不落文件。
- 70 号件 GLM-5.4 报告在 `evidence/step5-api-unification/m4/` 下不存在（`ls | rg '^7'` 零命中）。所以第③节是我独立得出结论后，对 GLM 可能视角的预判，没有采信任何转述。

## 总体结论（先给结论）

| 声明 | 终审判定 | 一句话理由 |
|---|---|---|
| 1. 两份登记冒充统一 | **不成立**（另记一项材料包计数错误，属审计诚实性问题） | 真源确为两 TOML，对照表由生成器推导，verify 和 selftest 都实跑通过；但材料包写的「13 缝」是错的，实为 11 |
| 2. 复制实现冒充适配 | **主体不成立，部分成立** | 6 对字节孪生和转发壳全部复算一致；但引擎内存在一个未盘点、语义不同的 linkback 私有提取器 |
| 3. 内部调用绕过授权 | **部分成立（实质性）** | 判定逻辑确实同源；但 CI 里两道「授权」执法面都不在线，61 号件把停用的 workflow 写成「生产第二道拦截」 |
| 4. 旧入口仍可用 | **不成立** | prq、linkback、宿主条目三类退役，登记销账与代码缺位一致；只剩一个平台变量残留（低） |

mission 现在不能宣布完成。声明 3 的两项缺口必须在收档包里登记为「显式未闭合」，或者由用户裁定后闭合。材料包有 3 处事实错误，收档前必须更正。

---

## ① 四类声明逐项终审裁定

### §1 复算矩阵（60 号件 R1-R13 实跑）

| R# | 实测 | 与材料包期望 |
|---|---|---|
| R1 verify | `EXIT=0`，「11 号件生成段与渲染输出逐字节一致」 | 一致 |
| R2 selftest | `EXIT=0`，六族全部 CAUGHT（含 caller-authz-cell-tamper、verification-cell-tamper），clean 对照通过 | 一致 |
| R3 哈希 | governance 两份 `a993352c…`；module_resolution 两份 `dfc70165…`；publish_findings 正本与 action 副本 `e1450db5…`；转发壳 `c1f468b5…` | 一致 |
| R3+ | branch_cleanup 三对：`2b96b6e3…`、`166a576c…`、`26001c66…`，两侧相同 | 一致（补算） |
| R4 守卫 | `files=1172 refs_scanned=450 resolved(module=216 syszone=956 unresolved=0) violations=0`，`EXIT=0` | 一致（分支树口径） |
| **R5 缝计数** | `rg -c '^\[\[direct_connection\]\]'` 结果为 **11**；tomllib 解析也是 **11**；契约锁 `tests/test_api_symbol_contract.py:917` 写的是 `== 11` | **不一致：材料包写 13** |
| R6 mirrors | tomllib 解析 6 对，guard_test 均为真实测试 ID | 一致 |
| R7 | `src/infra_core/engine/evolution_utils.py:501` 是唯一叫这个名字的定义（另一处在 evidence 归档区） | 一致 |
| **R8** | `scripts/check_pr_ref_consistency.py:96` **仍有** `def extract_linkback_from_comments` | **期望「零命中」有误**：它是 29 行的委托壳（:96-128），不是手写副本 |
| R9 | `bash: scripts/pr_queue_controller.sh: No such file or directory`，`EXIT=127` | 一致 |
| R10 | 豁免区外命中项都是注释、文档、测试哨或登记散文（见攻击四） | 一致 |
| R11 | `17 passed in 0.30s` | 一致 |
| R12 | 判词常量在 `scripts/check_module_wall.py:102,131`，实现在 :2092-2124 | 实现在树；**但 CI 没有接线**（见攻击三） |
| R13 | #862 OPEN，head=f74447d，required 的 quality-gate 和 substrate-gate-suite 均为 pass，其余 check 为 pass 或 skipping | 中间态如实；cd6bb77 这一批还没有 PR 帧 |

### 攻击一：两份登记冒充统一，判定**不成立**

- **假设（强形式）**：每个能力契约只登记在两 TOML 中；对照表是推导产物；verify 在最终树上 exit 0。
- **构造与证据**：
  - 结构化真源确实只有两份。`docs/specs/modules.toml` 解析出 module=16、anchor=20；`docs/specs/module-capabilities.toml` 是 schema=5、direct_connection=11、pending_exceptions 只剩 `schema_note`（:1074-1075，条目已销账）。
  - 篡改路径由 R2 实跑承载：授权格篡改、验证格篡改都在真 verify 路径上 exit 1。「改 TOML 但不重渲染」由 TOML 真源 fixture 覆盖；「改表但不改 TOML」由 R1 字节比较覆盖。
  - 标记外散文只有版本锚一行，和生成段没有语义矛盾，已按已知边界 R-TBL-2 登记。
- **另记审计诚实性问题 A-0-1（成立，中）**：`adversarial-input/20` 第 38 行写「`direct_connection` 缝：**13**（registry-verdicts 速查卡的『11 缝』为 M2 时点快照，勿引用）」，`30` §5 也写 R5 期望 13。实测正好相反：11 才是现值。`tests/test_api_symbol_contract.py:913-917` 的 docstring 写明「11＝原 9 缝＋M2 两缝」。13 的来源是未锚定的 grep 多数了 :108 和 :966 两处注释里的 `[[direct_connection]]` 字面（`git show f74447d:… | rg -c '\[\[direct_connection\]\]'` 就是 13）。系统本身没有错，错在材料包，而且它还会误导反证方把正确值当成过期值。

### 攻击二：复制实现冒充适配，主体**不成立**，**部分成立**

- **假设**：每个副本要么在 mirrors 孪生轨道上，要么是只做委托的壳；不存在承载业务决策的未登记第二实现。
- **构造 a（全量枚举 actions/ 下的 py/sh 与 src、scripts 同名文件）**：5 个文件全部为 SAME，并且都在 mirrors 登记中（`.evolution/mirrors.toml:15-60`）。唯一的 DIFF 是 action 副本和 `scripts/droid_review/publish_findings.py` 之间，这本来就该不同，因为后者是转发壳。
- **构造 b（三层结构）**：
  - 转发壳全文只有 `from infra_core.engine.droid_review.publish_findings import main, validate_findings`，加上 `__main__` 调用，没有任何逻辑。
  - 权威正本 `src/infra_core/engine/droid_review/publish_findings.py:648-662` 的 `resolve_owning_module` 只有一行 `return _resolve_delegating(...)`。
  - action 副本和正本字节相同。三条路径最终都解析到 `scripts/module_resolution.py`（以及它在 action 包里的平铺孪生）。
- **构造 a 扩展（同名函数枚举）**：`check_governance` 只有孪生两处；`resolve` 和 `resolve_delegating` 只有孪生两处；守卫的 `Rules.resolve` 和 `hardening_baseline.resolve_owner` 已被四方全树对平锁住（`tests/test_api_b3_contract.py:387-411`）。
  - 另有一个低风险项 **N-7**：`tests/test_modules_toml_contract.py:100` 有一个独立的最长前缀解析器作为测试神谕，不在四方对平里。它在 SYS-TESTS 区，不算执法面。
- **部分成立点 A-02（成立，中）**：`src/infra_core/engine/evolution_utils.py:433` 有私有函数 `_extract_linear_linkback(issue_body, issue_comments)`，和 :501 的 `extract_linkback_anchor` 同属「从 linear-linkback 提取 INFRA-id」这一能力，用同样的三层正则，但窗口语义不同：
  - 它把 body 和 comments 拼成全文去匹配（:451），**没有** first-block 裁剪；
  - :501 的 docstring 明确说 first-block 裁剪是为了防 #724 那类全文误匹配误关单；
  - 它的消费者是关单判定路径：:741、:768（`_extract_linear_id_from_issue`）和 :1647（孤儿分类）。
  - M2 去重裁定记录（`evidence/step5-api-unification/m2/30-extract-linkback-verdict-record.md` §2）只盘点了 scripts 侧副本。全部 evidence、library、docs 中搜 `_extract_linear_linkback` 都是零命中。
  - 判读：它在同一模块内、属私有，不跨墙，所以不构成「复制实现冒充适配」的强形式。但「linkback 提取已单源」这个弱形式被证伪：同一能力有两套行为不同的引擎实现，没有登记，也没有等价锁或分歧锁。
- **c（锁强度如实性）**：字面针锁可以被单行化绕开，这一点已按 R-GAP-2 如实登记；R11 的 17 例全绿。成立。

### 攻击三：内部调用绕过授权，**部分成立（实质性）**

- **假设**：普通调用者不能改能力边界；升级只能走「声明通道加 owner 受控链」；内外权限同源。
- **同源部分不成立（通过）**：
  - G1 哈希一致，`check_governance` 在两份文件的 :51 字节相同；
  - 40 号件 N3 两种载体同判同码；
  - 包面判定表 `src/infra_core/governance.py:51-90` 是 fail-closed 的。
  - 判定体是同一个，不是两个独立判定体。
- **执法部分成立**，有三个可以独立复核的缺口：
  1. **owner 模型在引擎仓 CI 中零执法（A-03，高）**：
     - `.github/workflows/evolution-governance.yml:44` 的 job 级条件是 `if: ${{ (vars.EVOLUTION_GOVERNANCE_ENABLED || '') == 'enabled' }}`；
     - `gh variable list` 里没有 EVOLUTION_GOVERNANCE_ENABLED；
     - `gh api …/workflows` 显示 `356707926 Evolution Governance disabled_manually`，最近一次运行是 2026-11-03。
     - 停用本身是 2026-11-08 P8-T1 的已批准决定（文件 :37-42 注明），本 mission 没有削弱它。
     - 但 `evidence/step5-api-unification/m4/61-permission-separation-gh-readonly.md` 把这个 workflow 列为「生产 CI 面第二道拦截」，44 号件也称「与 governance 面构成多层拦截」。这两处都没有披露它已停用，属于**审计诚实性问题 A-0-2**。
  2. **mixed-registry-change 没有接入 CI（A-04，高）**：
     - `.github/workflows/ci.yml:425-429` 原文写明「--changes 专属判词（rename 改界、mixed-registry-change 混合变更）为守卫 CLI 能力，本流水线未接线」，CI 只跑 `--full-repo`。
     - 因此 N4（44 号件）的红帧只证明 CLI 能力存在，不证明 PR 会被拦。
     - mission.md 前置核验写明「`--changes` 接线 CI 属本阶段自然范围」。M1 user-testing 的 UT-N2 已经指出这个问题，编排器 dismissal（progress_log.jsonl:42）的理由是「已归入 M3 范围，将在 M3 对应 feature 描述中补列」。
     - 但实测 features.json 的 28 个 feature 中没有任何一个包含 --changes 接线，ci.yml 现状也没变。**这是一个承诺过却静默掉落的范围项**。
  3. **登记面不在任何保护面内**：
     - `DEFAULT_PROTECTED_PATTERNS`（`src/infra_core/governance.py:26-31`）和 workflow 覆盖值（evolution-governance.yml:54）都不包含 `docs/specs/**` 或 `scripts/check_module_wall.py`。
     - 对照表 M-SPEC 授权格写的是「登记正本改动即改墙本体，须 owner 身份＋wall-registry-change 声明通道」（R2 输出中渲染出的原文），这项保证在 CI 里两半都不存在。
     - 实际合并门是 ruleset 23079535：required 只有 `quality-gate` 和 `substrate-gate-suite`，`required_approving_review_count=0`，`require_code_owner_review=false`。
- **可达路径（静态推理链）**：任何具备写权限的身份（owner 本人，或以 owner 凭据运行的 agent/worker）都可以在一个 PR 里同时改两 TOML 和功能代码，不写声明行。`--full-repo` 只校验登记和代码一致，不校验授权；两个 required check 变绿就可以合并。仓库是 private，外部攻击面很小。但 mission 自己的威胁模型是「AI 越权自授权」，这条路径正好落在里面。
- **判定**：「普通调用者不能改能力边界」只在 CLI 探针层成立。在 PR 到 main 的真实链路上，它只剩「登记和代码必须一致」这个弱形式。VAL-M4-004 应改记为「显式未闭合」，不能记作「达成」。

### 攻击四：旧入口仍可用，判定**不成立**

- **prq**：
  - 本体已缺位（R9 exit 127）；`ls .github/workflows | rg -i queue` 零命中；
  - 平台实体 `{"name":"PR Queue Controller","state":"deleted"}`，total_count=4228，最近一次运行 2026-11-07T09:44:08Z，和退役三锚吻合。
  - R10 豁免区外的命中项：`scripts/merge_board.sh:2`（注释）、`docs/guides/evolution-inflight-pr-cap.md:35,53`（已标退役）、两 TOML 的注释和散文、tests 下的哨兵和历史注释。**没有活调用面**。
- **linkback**：脚本侧是纯委托壳（:113-128），ImportError 分支同样委托到 `evolution_utils`；17 例哨兵全绿。
- **旧 pin（v0.18.4、v0.19.0）**：豁免区外只出现在 `docs/guides/fullstack-test-plan.md`，该文件已在 #860 加退役横幅，属于历史测试计划散文。
- **droid-review-shards**：只出现在 docs/governance 档、`docs/specs/module-capabilities.toml` 散文、`tests/test_retire_shards_contract.py`（退役哨）、CHANGELOG 和 substrate 档。引擎执行面零命中。
- **宿主条目**：`rg -c 'engineConsumer: *true' ~/.factory/config/repositories.yml` 结果 rg=1，零命中。
- **残留 N-6（低）**：仓库变量 `PR_QUEUE_KILL_SWITCH=enabled` 仍留在平台上。key-registry 已经销账（`tests/test_prq_retirement.py:242-246` 锁的是登记表，不是平台变量）。目前没有消费者，不构成活入口，只是登记和平台不一致。

---

## ② 剩余风险清单采信裁决

先更正：40 号件实际是 **22 项**（§1 3 项、§2 4 项、§3 4 项、§4 3 项、§5 5 项、§6 3 项），不是任务说的「12 项」。下面逐项裁决，并补 7 项漏登记。

| ID | 裁决 | 理由与修订 |
|---|---|---|
| R-PLAT-1 | 入档 | gh 实测 state=deleted、4228 次运行、最近 11-07，三锚成立 |
| R-ENV-1、R-ENV-2 | 入档 | 环境现象，已预声明 |
| R-DES-1 | 入档，**改写** | 补一句「governance 判定在引擎仓 CI 现为停用态（见 NEW-1），路径感知设计只在 CLI 和消费仓 action 面生效」 |
| R-DES-2 | 入档 | fail-closed 设计 |
| R-DES-3 | 入档，与 R-ST-1 合并 | 同属 #861 |
| R-DES-4 | 入档 | 另注：check_pr_ref_consistency 和 inflight_cap 的 ImportError 回退也走裸名路径 |
| R-GAP-1 至 R-GAP-4 | 入档 | 都如实，R11 证明哨兵在位 |
| R-TBL-1 至 R-TBL-3 | 入档（低） | 表达力边界 |
| L-DAR-1 | 入档，记为显式未闭合 | 消费仓自治，引擎侧不能用分片方案处置（该方案已永久否决） |
| L-EVO-2 | 入档，记为显式未闭合 | 除非收档批补直读 |
| L-TIERS-1 | 入档（合法现状） | 是否显式 pin ref 由用户可选决定 |
| L-EVO-3 | **驳回出风险清单** | 「零动作、非不一致」，转入台账闭环栏 |
| L-GOV-1 | **驳回** | 已完成，不是剩余风险 |
| R-ST-1 | 入档，用户决策 | 关单权属用户 |
| R-ST-2 | **驳回出风险清单** | 状态件，转入 CI 追溯待闭合项（VAL-M4-007） |
| R-ST-3 | 入档，用户或收档批决策 | m-b3 处置 |
| **NEW-1** | 增行（高） | Evolution Governance `disabled_manually` 加变量门未设，owner 模型在引擎仓 CI 零执法；61 号件和 44 号件的表述需要更正 |
| **NEW-2** | 增行（高） | `--changes`（mixed-registry-change、rename 改界）没有接 CI（ci.yml:425-429）；属于 mission 声明范围，UT-N2 承诺补列但没有交付 |
| **NEW-3** | 增行（中） | `docs/specs/**` 和守卫本体不在 governance 保护面；对照表 M-SPEC 授权格的保证和执法面不符 |
| **NEW-4** | 增行（中） | `evolution_utils.py:433 _extract_linear_linkback` 是未盘点的同能力变体，全文窗口语义，在关单路径上，没有分歧锁 |
| **NEW-5** | 增行（中，审计诚实性） | 材料包缝计数 13 是错的（实为 11）；R8 期望错误；「12 项」计数错误。收档前必须更正 20 号件、30 号件、60 号件 |
| **NEW-6** | 增行（低） | 平台变量 `PR_QUEUE_KILL_SWITCH` 残留 |
| **NEW-7** | 增行（低） | 测试神谕解析器（test_modules_toml_contract.py:100）不在四方对平内 |
| 另行转入 | 对齐 | OR-1、OR-3（fullstack-test-plan.md:492 和 :161 自相矛盾）、NBI-R2-4（trigger-release.sh 遇到配置解析失败时 exit 0，表现为「无消费者」）。这三项在 M3 validator 里已提出，但 40 号件没有收录，必须并入 |

---

## ③ 对 GLM-5.4 交叉反证的预期分歧点

70 号件还没有落位，以下是预判。72 号件处置时需要逐条对照。

1. **缝计数**：如果 GLM 照抄材料包按 13 去复算，`^` 锚定的命令会得到 11。它可能判「审计夸大」，也可能误判「登记漂移」。我的裁定是：登记面正确，材料包错误（A-0-1），不是系统缺陷。
2. **R8 零命中**：GLM 可能把 :96 的函数名命中判成「旧入口存活」。我的裁定是委托壳合法，期望值写错了。
3. **攻击三**：GLM 很可能复算 N3 和 N4 后判「不成立」，因为材料包的攻击指令面只引导 CLI 帧。如果它没有查 `gh workflow list` 和变量门，就会漏掉 NEW-1 和 NEW-2。如果 GLM 判「不成立」，我维持升级为「部分成立」。
4. **A-02 linkback 变体**：攻击指令面让人去 rg 同名函数，`_extract_linear_linkback` 名字不同，容易漏掉。GLM 如果没提，以我的裁定为准。
5. **governance 停用是否算「弱化」**：GLM 可能把停用归到本 mission。我的裁定是：停用是 P8-T1 的既往批准事项，不是本 mission 弱化的；但本 mission 的证据把它当作在线屏障来引用，问题在证据诚实性。
6. **直合口径**：按任务说明，DAR 禁用加直合是用户批准的，不算弱化；可追溯性按合并帧全绿评估（#862 现在全 pass 但还是 OPEN）。如果 GLM 把它判为攻击，应驳回。

---

## ④ 用户决策清单

| # | 事项 | 选项与建议 | 第一步 |
|---|---|---|---|
| U-1 | **OR-1 广播面空集**：宿主 `engineConsumer: true` 现在为 0，下次发版不会通知任何仓，包括标为 ACTIVE 的默认仓 infraro；poll 每 300s 会重复发现新 tag | (a) 接受「发版公告停用」作为终态，同时修 fullstack-test-plan.md:492（OR-3）；(b) 给 infraro 重新登记为 `engineConsumer: true`（值必须解析成布尔真），T3-04 计数锁同批改。**建议 (b)**：infraro 是在役的声明仓，目前它的 pin 升级通知被静默切断 | 用户选定后派 worker 改宿主配置（先备份），加计数锁、改 :492 |
| U-2 | **NEW-1 governance 停用** | (a) 维持停用，把对照表授权格和 61、44 号件改为「CLI/消费仓面判定，引擎仓 CI 不执法」；(b) 重新启用（按文件注释需要「页面 Enable 加变量 enabled」双因子，并经大哥批准）。**建议 (b)**，至少保护面要真跑 | 用户裁定；如选 (a)，派 worker 更正证据和授权格措辞 |
| U-3 | **NEW-2 `--changes` 接 CI** | (a) 本 mission 内补一个 feature 接线（PR diff 生成变更集，声明从 PR body 或 commit 取）；(b) 显式移出范围，在收档包记为「显式未闭合」，并更正 UT-N2 的 dismissal。**建议 (a)**，这是 mission.md 写明的范围项 | 编排器新增 feature，或在收档 A-G 表记为未闭合 |
| U-4 | **NEW-3 登记面是否纳入保护面** | 和 U-2 联动：要不要把 `docs/specs/**`、`scripts/check_module_wall.py` 加进 protected-patterns | 随 U-2 一起裁定 |
| U-5 | **NEW-4 `_extract_linear_linkback`** | (a) 登记为有意的不同语义（关单判定读 body），补分歧锁测试；(b) 改为委托单源。属于关单行为变更，**需要单独报批**。建议先 (a) | 登记剩余风险，另起工程批 |
| U-6 | R-ST-1 告警单 #861 关单 | 由用户裁定 | — |
| U-7 | R-ST-3 `evidence/m-b3/` 归档或删除 | 零代码引用，建议归档 | 收档批执行 |
| U-8 | NEW-6 平台变量 `PR_QUEUE_KILL_SWITCH` | 建议删除（远端写操作，需要授权） | 用户授权后执行 |
| U-9 | L-TIERS-1、L-DAR-1、L-EVO-2 消费仓三项 | 确认按「合法现状」或「显式未闭合」入档 | 收档台账 |

---

## ⑤ 总体终审结论与 A-G 对账预判

**说明一个缺口**：mission 文件（mission.md、validation-contract.md、features.json、AGENTS.md）里都没有 A-G 的逐条定义，只有「与验收标准 A-G 逐条对账」这句要求。下面按 mission 的 7 个目标面重建 A-G，仅作为预判，收档批必须以用户原始的 A-G 原文为准。

| 标 | 目标面（重建） | 预判三态 | 依据 |
|---|---|---|---|
| A | 登记真源单一（两 TOML 加 schema v5） | 已验证 | R1、R5（实为 11）、R6，tomllib 解析 |
| B | 六列对照表机械生成加 verify/selftest | 已验证（另有 R-TBL 表达力边界） | R1、R2 |
| C | 重复实现收口（mpub、governance、linkback、prq、droid-review） | 已验证，NEW-4 记剩余风险 | R3 哈希、委托壳；A-02 |
| D | 调用迁移与旧入口退役 | 已验证，NEW-6 低残留 | R9、R10、R11，gh state=deleted，宿主 0 |
| E | 正反探针、语义等价、**权限分离** | **显式未闭合** | NEW-1、NEW-2、NEW-3；VAL-M4-004 不能记为达成 |
| F | 双模型独立反证 | 进行中，71 号件为本报告，70 号件还没落位，72 号件没建 | 文件缺位 |
| G | 收档包加 CI 可追溯加固定锚 | 未开始；#862 OPEN 但 required 全绿，cd6bb77 还没有 PR 帧 | R13 |

**终审结论**：
- 主体工作真实而且可以复算：真源单一、孪生字节锁、委托壳、退役三锚都经得起独立攻击。
- 「内部调用不能绕过授权」这一类在真实合并链路上没有闭合：owner 模型对应的 workflow 已停用，自授权判词没有接 CI。M4 证据还把这两项写成了在线屏障。
- 材料包有 3 处事实错误：缝计数 13、R8 期望、风险项数 12。
- **裁定**：mission 不得以「全部达成」收档。收档前至少要做到两条，满足后才可以按 A-F 已验证或显式未闭合、G 待合并帧的口径收档：
  1. 更正 20、30、60、61、44 号件的错误表述，并把 NEW-1 到 NEW-7 并入风险清单；
  2. 由用户裁定 U-1 到 U-3，E 项要么闭合，要么明确记为「显式未闭合」。

**可以直接执行的第一步（交给编排器派 worker，不需要用户拍板）**：在 72 号件处置记录中，把 A-0-1、A-0-2 和 NEW-1 到 NEW-7 记为 `registered-risk`；派一个证据更正批，修正 20、30、60 号件的计数和期望，以及 61、44 号件中「生产第二道拦截」的表述。
