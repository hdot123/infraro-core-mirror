> 落位于 2026-11-26T02:53:43Z by m4-dual-model-adversarial（worker session 93ada51e-02ec-472f-8473-e205c9a03acf）；输入材料＝adversarial-input/ 包；树锚 f74447d（实跑 cd6bb77 分支树，报告内自述）。处置记录＝同级 72 号件。

MODEL GUARD: OK (custom:GLM-5.4)

# GLM-5.4 独立反证报告（VAL-M4-005 · m4-dual-model-adversarial）

- date: 2026-11-26T02:21Z｜树锚： 实跑 `git rev-parse HEAD` = `cd6bb77`（`origin/main` tip = `dca6d4f`；f74447d **不是** `origin/main` 祖先，见 §1.0）｜材料包： adversarial-input/（00-70 八件）
- 只读纪律实守情况见 §1.1，含一项如实申报的偏差。

## §1 环境与复算矩阵

### §1.0 树锚前提偏差（影响材料包多处口径，先声明）

材料包以「main@f74447d」表述探针树，并称「M3 四 PR 已全合并，故本树＝集成终态」。实测：

```
git merge-base --is-ancestor f74447d origin/main  → NO
git merge-base origin/main f74447d               → dca6d4f
```

f74447d 是 **PR #862 的分支 tip**（OPEN 未合并），不是 main。merge-base 是 dca6d4f，即两者代码面同源，差异仅为 15 件 m4 证据文件（`git diff --name-only origin/main HEAD` 共 23 件：m4 本级 15 ＋ adversarial-input 8，全在 `evidence/` 下）。结论：f74447d ≠ main 的表述失准，但对代码面主张无实质影响（代码/登记面零 diff）。R-ST-2 已登记 #862 OPEN，属口径瑕疵而非虚报。

### §1.1 只读纪律偏差申报（自查）

60 号件 §1.1 要求「零写仓」，但 60 号件 R2 命令 `gen-crosswalk-table.py selftest` **自身在仓内写临时文件**：`TABLE.with_suffix(".selftest-tmp.md")` → `evidence/step4-api-wall/closeout/11-crosswalk-table.selftest-tmp.md`（gen-crosswalk-table.py:971-992），`finally` 中 unlink。我按指令执行了 R2，事后核验：

```
ls evidence/step4-api-wall/closeout/ | grep -i selftest  → no selftest tmp leftover
git status --short → 仅 .mission-research/ 与 evidence/m-b3/（会话起始即存在的 2 个未跟踪目录）
```

无残留、无 tracked 改动。这是材料包协议的自相矛盾点（强制命令本身违反其纪律条款），记为 A-11 协议缺陷，非我有意写仓。其余探针全部在 `/tmp/m4adv-glm/` 隔离完成，零 git add/commit/push，零远端写。

### §1.2 复算矩阵

| R# | 命令 | 材料包期望 | 实测 | 裁定 |
|---|---|---|---|---|
| R1 | `gen-crosswalk-table.py verify` | exit 0 | `EXIT=0` `verify: OK — 11 号件生成段与渲染输出逐字节一致` | 已验证 |
| R2 | `gen-crosswalk-table.py selftest` | exit 0 全 CAUGHT | `EXIT=0`；6 族全 `CAUGHT`＋clean-control PASS | 已验证（含 §1.1 偏差） |
| R3 | governance 双载体哈希 | 同 `a993352c…` | 两行同为 `a993352ceed1821bab80ee3f9bb354d980f23cf640583bfcb5e24f0db997898b` | 已验证 |
| R4 | `check_module_wall.py --full-repo` | `files=1172 … violations=0` | `EXIT=0` `files=1172 refs_scanned=450 resolved(module=216 syszone=956 unresolved=0) violations=0` | 已验证 |
| R5 | `rg -c '^\[\[direct_connection\]\]'` | **`13`** | **`11`**（工作树 / origin/main / f74447d / HEAD 四树一致） | **矛盾** |
| R6 | `rg 'path_a\|path_b\|guard_test' .evolution/mirrors.toml` | 6 对带真实测试 ID | 6 对（行 15/25/34/39/44/58），guard_test 全部指向存在的测试文件 | 已验证 |
| R7 | `rg 'def extract_linkback_anchor' evolution_utils.py` | `:501` 唯一 | `501:def extract_linkback_anchor(...)`，全仓非测试区唯一定义 | 已验证 |
| R8 | `rg 'extract_linkback_from_comments' check_pr_ref_consistency.py` | **零命中，rg_exit=1** | **3 命中**（:51 注释 / :96 def / :341 调用），`rg_exit=0` | **矛盾（表述层）** |
| R9 | `bash\|sh scripts/pr_queue_controller.sh tick` | exit 127 ×2 | `EXIT=127` ×2，`No such file or directory` | 已验证 |
| R10 | `rg -l 'pr_queue_controller'` 排除 evidence | 「活体零命中」 | **10 个文件命中**，`rg_exit=0` | **矛盾（表述层）**，实质成立 |
| R11 | pytest 两哨兵 | 全绿 | `65 passed in 36.27s`（含额外跑 `test_api_symbol_contract.py`） | 已验证 |
| R12 | `rg 'wall-registry-change' check_module_wall.py` | 判词实现在树 | `:131` 常量定义，`:2214` NOTE 输出 | 已验证 |
| R13 | `gh pr checks 862` | 状态可追溯 | #862 OPEN，全绿（`quality-gate`/`substrate-gate-suite` 等 pass） | 已验证 |

**R4 文件数分解确认**（防巧合等值）：`origin/main..HEAD` 新增 23 个 tracked 文件，1149＋23＝1172。守卫数的是 tracked 文件，未把 31 个未跟踪文件（`.mission-research/` 5 ＋ `evidence/m-b3/` 26）计入，等值真实。材料包 00 §3 的「f74447d 纯树＝1164」子口径我**未独立复算**（我的工作树非 f74447d），标为无法验证。

**三对字节孪生哈希**（G1/G2/G3，全部已验证）：
```
a993352c…  governance.py ⇄ governance_check.py          (=)
dfc70165…  scripts/module_resolution.py ⇄ action 副本    (=)
e1450db5…  engine/droid_review/publish_findings.py ⇄ action 副本 (=)
c1f468b5…  scripts/droid_review/publish_findings.py（14 行转发壳，不在孪生对内）
```

**pending_exceptions 空**：已验证。TOML 解析 `pending_exceptions entries=0`（仅 `schema_note` 一键，:1074-1075）。

## §2 攻击明细

### A-01｜audit-integrity｜缝计数「13」查无实据 —— **成立（A-0 类）**

- **假设**：材料包「`direct_connection` 缝 13」是 f74447d 树实测值（00 §3、20 §登记面终态、30 §5、60 R5 四处一致陈述）。
- **构造**：按 60 R5 原命令在四棵树复算，并穷举替代推导路径。
- **证据**：
  ```
  rg -c '^\[\[direct_connection\]\]' docs/specs/module-capabilities.toml
    工作树=11  origin/main=11  f74447d=11  HEAD=11
  tomllib: direct_connection 11 | modules 16 | syszone 2 | uncovered 12 | probe entries 5 | external_faces 2
  tests/test_api_symbol_contract.py:917   assert len(caps["direct_connection"]) == 11
  library/count-locks-discipline.md:20    字面锁 == 11（M3 registry-hygiene 批纳入计数锁集）
  evidence/.../m2/10-governance-verdict-record.md:86   （10→11 条 direct_connection）
  git log --all -S'== 13' -- tests/test_api_symbol_contract.py   → 空
  ```
- **判定**：**成立，查无实据**。11 个条目 id 逐一列出，无第 12、13 条。没有任何替代 token 能数出 13（modules 16、probe 17、uncovered 12、external_faces 3/2 均不符）。仓库自身的 required CI 字面锁断言 `== 11`——若真值是 13，#862 的 `pytest`/`test-groups` 必红，而 R13 实测全绿。材料包 20 号件还专门警告「registry-verdicts 速查卡的『11 缝』为 M2 时点快照，勿引用」，**把正确值标成了过期值**。
- **严重度**：中。不削弱代码面主张，但这是材料包交给终审的「防幻觉卡」事实速览项，且是被父任务点名为「重点独立复算」的五项之一。属四件同源互抄、无一件实跑的典型（50 号件明令「不接受看起来没有式断言」，此处是「看起来有」式断言）。

### A-02｜两份登记冒充统一｜verify 对 TOML 内**事实性陈述**零执法 —— **部分成立**

- **假设**：强形式「每能力契约唯一登记于两 TOML；表⇄TOML 无漂移；verify exit 0 ⇒ 登记面事实正确」。
- **构造**：50 攻击一(b) 的「改 TOML＋重渲染」路径思维实验，再找现成实例。gen-crosswalk-table.py:421-443 显示 `_authz_cell`/`_verification_cell` 是 TOML 字符串**原样投影**（`f"治理：{gov}；审计：{audit}；token：{token}"`），无任何事实校验。
- **证据**（现树已存在的过期陈述，verify 照样 OK）：
  ```
  mirrors.toml 实际序：1 publish_findings / 2 module_resolution / 3-5 branch_cleanup×3 / 6 governance
  module-capabilities.toml:1048, :1269  "mirrors.toml 第四对登记"（governance）→ 实为第 6
  11-crosswalk-table.md:7               "mirrors.toml 第四对"              → 同上
  module-capabilities.toml:296          "mirrors.toml 两对登记"（M-PUB）  → 实为 6 对
  11-crosswalk-table.md:20              "mirrors.toml 两对登记"            → 同上
  module-capabilities.toml:374          "11 决策表＋字节锁双保险"          → 表述口径与六对登记混排
  ```
- **判定**：**部分成立**。弱形式（表⇄TOML 无漂移、任一格篡改 verify 必红）经 R1/R2 实证**未被证伪**，6 族坏 fixture 全 CAUGHT。强形式被证伪：verify 保证的是「表 = TOML 投影」，**不保证 TOML 散文 = 事实**。改 TOML 里的序数/计数再 `render`，verify 永远绿。
- **与材料包关系**：10 §3.1 已登记「标记外散文不在执法范围」，但**未登记标记内 TOML 投影散文同样不在事实校验范围**。R-TBL-1/2/3 三条已知边界都不是这一条。
- **严重度**：低-中。属文档事实漂移，非双真源（真源仍唯一）。但「统一」的强主张靠不住，且 A-01 的 13 正是同一失效模式的产物。

**攻击一其余两子项不成立**（如实记录）：
- (a) 嵌入锚机械审计：对 16 模块 `authorization`/`verification`/`callers` 内全部 `path:line` 锚做存在性＋行界检查，`FILE-MISSING=0`、`LINE>EOF=0`；对 14 个 `path:line identifier` 形态做语义检查（标识符是否真在该行），`ok=14 mismatch=0`。未发现悬空锚。
- (c) 标记外散文 vs 生成段：散文第 6 行称判定真源 `governance.py:51`；AST 实测 `51:def check_governance(`，一致，无语义矛盾。R2 输出里的 `:62` 仅是 selftest fixture 的篡改值，非真树。

### A-03｜内部绕授权｜声明通道是纯文本子串匹配，非授权 —— **成立**

- **假设**：材料包 N4 帧「同一变更集＋声明行 → exit 0（受控通道在场）」，即 `wall-registry-change` 是一条受控升级通道。
- **构造**：读判词实现（check_module_wall.py:2092-2141），再用隔离输入实跑三种变更集。
- **证据**：
  ```
  # _scan_changes_text_for_declaration (:2137-2141)
  any(line.strip().startswith("#") and REGISTRY_CHANGE_DECLARATION in line for line in text.splitlines())

  --changes no_decl.txt      (TOML + 功能面, 无声明)           → EXIT=1  RED mixed-registry-change
  --changes with_decl.txt    (同上 + 独立声明行)               → EXIT=0  NOTE … clean
  --changes decl_buried.txt  (标记埋在无关 TODO 注释句中)      → EXIT=0  NOTE … clean
  ```
- **判定**：**成立**。`decl_buried` 是决定性帧：标记出现在一条无关 TODO 的句子中间，守卫照样放行。判据里没有 owner 身份、没有评审绑定、没有路径限定、没有 token——它只断言「变更集文本里出现过这串字符」。它是**意图声明**，不是授权；自身被 50 号件攻击三命名的「有声明就放行的橡皮图章」。
- **严重度**：中。与 A-04 叠加后升级为高。

### A-04｜内部绕授权｜owner 门三重失效：未启用 ＋ 非 required ＋ 不覆盖登记面 —— **成立（本次最高严重度）**

- **假设**：表内授权格与 TOML 反复陈述「登记正本改动即改墙本体，须 owner 身份」（11-crosswalk-table.md 多行；TOML:374 等）。
- **构造**：沿授权链三跳逐一取证——governance job 是否真跑 → 是否拦得住合并 → 是否覆盖登记面。
- **证据**：

  **跳 1：job 被 repo variable 关停，已 23 天未运行**
  ```
  .github/workflows/evolution-governance.yml:42
    if: ${{ (vars.EVOLUTION_GOVERNANCE_ENABLED || '') == 'enabled' }}
  gh variable get EVOLUTION_GOVERNANCE_ENABLED -R hdot123/infraro-core
    → EXIT=1  "variable EVOLUTION_GOVERNANCE_ENABLED was not found"
  gh variable list  → 26 个变量，无 EVOLUTION_GOVERNANCE_ENABLED
  gh run list --workflow evolution-governance.yml --limit 8
    → 最新一条 2026-11-03T09:04:27Z；此后零运行
  gh run list --branch step5-m4-probes-positive-negative --workflow evolution-governance.yml
    → []   （#862 无任何 governance run；R13 的 26 项 checks 里也没有）
  ```
  文件内注释（:36-41）自述「未设=停」「SKIPPED 在 required 判定中等价通过」。

  **跳 2：即使启用，也不拦合并**
  ```
  gh api repos/hdot123/infraro-core/rules/branches/main
    required_status_checks: [{context:"quality-gate"},{context:"substrate-gate-suite"}]
    pull_request: required_approving_review_count:0, require_code_owner_review:false
  gh api .../branches/main/protection/required_status_checks → 404 "Branch not protected"
  ```
  Evolution Governance 不在 required 集；批准数要求为 0；CODEOWNERS 审查未强制。

  **跳 3：即使真跑，也不保护登记面**
  ```
  # evolution-governance.yml:54 protected-patterns
  '.evolution/**,.github/workflows/**,src/infra_core/engine/**,webhook-scripts/**,actions/**'
  # 不含 docs/specs/module-capabilities.toml、docs/specs/modules.toml、scripts/check_module_wall.py

  python -m infra_core.governance --author attacker-not-owner --patterns <上述五模式>
    --files docs/specs/module-capabilities.toml --files docs/specs/modules.toml
      → EXIT=0  ✓ 未触碰受保护路径，放行                       (gA)
    --files src/infra_core/engine/inflight_cap.py              (对照)
      → EXIT=1  ❌ 非 owner…修改受保护路径                      (gB)
    --files scripts/check_module_wall.py --files gen-crosswalk-table.py --files tests/test_api_symbol_contract.py
      → EXIT=0  ✓ 未触碰受保护路径，放行                       (gC)
  ```
  gB 证明判定本体有效——问题纯粹是**覆盖面**。注意 `tests/test_governance_paths_contract.py` 锁的是「触发面 ⊆ 保护面」，而触发 paths（:7-11）同样不含 `docs/specs/**`，所以契约自洽地不报错。

- **判定**：**成立**。存在一条仓内现实可达路径满足 50 号件成立判据（「不改声明/不经 owner 完成能力边界变更并落入树」），且比判据更弱：非 owner 改两 TOML，governance 放行（gA）；`--changes` 判词不在 CI（A-05）；wall guard `--full-repo` 读的是改后 TOML，自洽即绿。三道门没有一道对登记面生效。
- **与材料包关系**：30 号件 VAL-M4-004 把 `engine-consumer-audit.yml` cron 当「受控升级链路」锚——但那是**周审计**（事后发现），不是合并门。40 号件 12 项候选**无一覆盖**此项。材料包的 N3 探针（非 owner 改 `inflight_cap.py` → exit 1）是真实且正确的，但它选的探针路径恰好在保护集内，形成了「owner 门有效」的过强外推。
- **严重度**：**高**。这是 mission 名义核心主张「普通调用者不能改能力边界」的反例。但需如实定界：(1) 这是**既有状态**，非本 mission 引入，也与本 mission 施工无关——M1-M4 改的全在 `evidence/`、`docs/specs/`、`scripts/`、`tests/`，本就不过 governance；(2) 若启用需「大哥批准」（文件注释与宪法条款），属用户决策项，非 worker 可自办；(3) required check 集与 variable 均为远端配置，我不做任何改动。

### A-05｜内部绕授权｜`--changes` 判词未接入任何生产 workflow —— **成立**

- **假设**：N4 的 `mixed-registry-change` 是 CI 上的在役闸门。
- **构造**：全仓搜 `--changes` 的调用面，读 ci.yml 接线。
- **证据**：
  ```
  rg '"--changes"'  (排除 tests/ evidence/ .mission-research/)
    唯一命中 scripts/check_module_wall.py:2623  ← argparse 定义本身
  .github/workflows/ci.yml:425-429
    # …--changes 专属判词（rename 改界、mixed-registry-change 混合变更）为守卫 CLI 能力，
    # 本流水线未接线；
    - name: Module wall guard
      run: python scripts/check_module_wall.py --full-repo
  ```
- **判定**：**成立**。`--full-repo` 是无差别全树扫描（:2261 起，不接收变更集），结构上不可能产出 `mixed-registry-change`。该判词只在 CLI 与测试里存在，材料包所有 N4 绿/红帧都是本地 `--changes` 实跑——**证明的是工具能力，不是 CI 防线**。文件注释本身是诚实的；材料包在转述时丢了这层限定。
- **严重度**：中（与 A-03/A-04 合并为高）。`docs/governance/gate-ledger.md:87` 显示此判词 2026-11-22 落地时就知道是 CLI 能力——即三天后才发生、恰需此门的 #847 红链事故期间，该门从未在 CI 上值勤。

### A-06｜复制实现冒充适配｜全仓孪生扫描 —— **不成立**

- **假设**：存在未登记孤儿副本（第二实现真源，无 mirrors 登记、无锁）。
- **构造**：对 386 个 tracked `.py`/`.sh` 做整文件 sha256 精确分组，再做「去注释去空行」近似孪生分组（≥12 行）。补做 `.txt`（branch_cleanup_retired）。
- **证据**：精确孪生组 = **6 对已登记**（publish_findings `e1450db5` / module_resolution `dfc70165` / governance `a993352c` / branch_cleanup.sh `2b96b6e3` / branch_cleanup_issue.sh `166a576c` / branch_cleanup_retired.txt `26001c66`，全部 action 侧 ⇄ src 侧逐对相等）＋ 11 组 `evidence/**/archive-pre-cutover/` 冻结档。近似孪生：**零组**。
- **判定**：**不成立**。冻结档在 SYS-EVIDENCE 豁免区，非存活调用面。6 对计数与材料包一致，无未登记孤儿。
- **攻击二 (b) 三层结构**：`scripts/droid_review/publish_findings.py`（c1f468b5，14 行）＝转发壳；`src/infra_core/engine/droid_review/publish_findings.py`（e1450db5，1699 行）＝权威正本；`actions/droid-review-aggregate/publish_findings.py`（e1450db5，1699 行）＝分发光纤副本。材料包 00 §3 的三层辨析准确。
- **攻击二 (c) 等价锁范围**：R-DES-1/2/3 与 R-GAP-2 对 linkback「AST 委托锁有牙／字面针锁可被单行化绕开」的分工登记如实，未夸大。
- **边界如实声明**：我的扫描是**文件粒度**，不能排除函数级复制（同一文件内的重复函数体）。材料包承认的三载体 `auto_merge_triage`（auto-merge.yml 两处 heredoc ＋ 脚本）正是文件粒度扫描漏掉、靠契约测试锁的形态——说明该边界真实存在，我未做函数级普查，此项标**部分验证**。

### A-07｜旧入口仍可用｜prq 死腿 —— **不成立（实质），表述层两处失准**

- **假设**：prq 退役入口有存活调用面，或退役三锚之一证伪。
- **构造**：R9 直调 ＋ R10 全仓搜 ＋ 逐条归类。
- **证据**：直调 `EXIT=127` ×2（本体缺位，锚一成立）。R10 的 10 个命中文件逐条归类：
  - `scripts/merge_board.sh:2` —— 头注释「pr_queue_controller 已于 2026-11-25 退役销账」，非调用
  - `.github/workflows/auto-merge-pipeline.yml:433,507,763`、`droid-review-watchdog.yml:81` —— 四处皆注释行
  - `docs/specs/modules.toml:184`、`module-capabilities.toml:504,570,571` —— 退役记账
  - `tests/` 6 文件 —— 哨兵与契约（`test_prq_retirement.py` R11 绿）
- **判定**：**不成立**。零活调用面，三锚（本体缺位 / 末次触发 / 直调 127）无一证伪。
- **表述层失准**：60 R10 期望写「活体零命中」，实测 `rg_exit=0` 且 10 文件——材料包把「归类后零活体」写成了「零命中」。50 号件自己要求的「逐条归类说明」材料包未做，只是断言了结论。

### A-08｜旧入口仍可用｜linkback 手写体 —— **不成立（实质），R8 期望值错误**

- **证据**：全仓非测试区 `def extract_linkback*` 仅两处：`evolution_utils.py:501`（真源）与 `check_pr_ref_consistency.py:96`。后者读源码（:96-119）是**委托壳**——函数体为 `from infra_core.engine.evolution_utils import extract_linkback_anchor as _fn` ＋ 缓存，无三层提取逻辑。第三处 `tests/fixtures/pre_cutover_extract_linkback.py:4` 是测试 fixture。
- **判定**：**不成立**，唯一活路径成立。
- **表述层失准**：60 R8 期望「零命中，rg_exit=1」，实测 **3 命中、`rg_exit=0`**。原因：脚本保留了同名委托包装函数（且 docstring 明说「行为逐字节委托」），所以按**函数名**搜必然命中。材料包选的检验命令与实际落地形态（删实现、留同名壳）不匹配——**这条命令按写法永远不可能返回它声称的期望值**，说明该期望值未经实跑。这是继 A-01 之后第二处「未实跑的复算锚」。

### A-09｜旧入口仍可用｜shards 旧制 / 旧 pin 示例 —— **不成立**

- **证据**：`.github scripts actions src docs/onboarding docs/guides README.md pyproject.toml` 内搜 `droid-review-shards|v0.18.4|v0.19.0`：`.github`/`scripts`/`actions`/`src`/`docs/onboarding`/`README` **零命中**；`.github/workflows/` 无 shards 文件。全部命中在 `docs/guides/` 两件历史档：`fullstack-test-plan.md`（文头 ：4 与 §7.2 :378 均有 2026-11-26 dated 退役横幅）与 `droid-review-norms-gap.md:219,228`（:219 已注「已随 2026-10-30 退役」）。
- **判定**：**不成立**。一处小瑕疵：`droid-review-norms-gap.md:228` 把 `droid-review-shards.yml` 列为条目，本身无退役标注，仅靠上方 :219 的引言覆盖——分类略松，非活调用面。

### A-10｜audit-integrity｜材料包协议自相矛盾 —— **成立（低）**

R2 强制命令在仓内写删临时文件，违反 60 §1.1「零写仓」。见 §1.1。建议 selftest 改用 `tempfile` 模块落 `/tmp`，或协议显式豁免。

### A-11｜audit-integrity｜树锚表述失准 —— **成立（低）**

见 §1.0。「main@f74447d」实为 PR #862 分支 tip。代码面无影响。

## §3 成立攻击汇总表

| ID | 形态 | 严重度 | 建议处置 | 建议责任面 |
|---|---|---|---|---|
| A-04 | 内部绕授权 | **高** | **登记剩余风险**（增 40 号件条目，建议 ID R-GOV-1）＋**上报用户决策**：是否启用 `EVOLUTION_GOVERNANCE_ENABLED`（文件注释要求大哥批准）、是否把登记面与守卫本体纳入 protected-patterns、是否设为 required check。远端配置与宪法条款，非 worker 边界，禁止顺手施工 | 用户裁定 → 编排器派单 |
| A-03 | 内部绕授权 | 中 | 修正登记面表述：`wall-registry-change` 定性为「意图声明/审计留痕」，删除「受控通道」措辞；若要真授权须绑定 owner 或评审。登记剩余风险 | m4-closeout（文案）＋工程批次（加固） |
| A-05 | 内部绕授权 | 中 | 修正 N4 帧口径：明示 `--changes` 判词为 CLI 能力、CI 未接线。接线与否归工程批次裁定 | m4-closeout（文案） |
| A-01 | audit-integrity | 中 | 修正 00/20/30/60 四件：13 → **11**；20 号件删除「『11 缝』为过期快照勿引用」的错误警告 | 本 worker（材料包作者） |
| A-08/R8 | audit-integrity | 低-中 | 修正 60 R8 期望值：函数名搜索必然命中委托壳，改为搜三层提取逻辑特征（如原正则）或断言壳内无独立实现 | 本 worker |
| A-07/R10 | audit-integrity | 低 | 修正 60 R10 期望值为「归类后零活体」，附 10 文件归类清单 | 本 worker |
| A-02 | 两份登记 | 低-中 | 修正 TOML 内过期序数（「第四对」→「第六对」×2 处、「两对登记」×1 处）并重渲染；40 号件新增 R-TBL-4：verify 不校验 TOML 投影散文的事实性 | 工程批次（改 TOML 走受控链） |
| A-10 | audit-integrity | 低 | selftest 改 `tempfile` 落 `/tmp`，或协议显式豁免 R2 | 工程批次 |
| A-11 | audit-integrity | 低 | 树锚表述改「PR #862 tip f74447d（merge-base dca6d4f，代码面同源）」 | 本 worker |

**不成立项**（如实记录，防止终审重复劳动）：A-06 复制实现、A-07/A-08/A-09 三类旧入口实质主张、攻击一 (a) 嵌入锚、攻击一 (c) 标记外散文。

## §4 裁定规则适用记录

| 规则 | 适用 | 对应攻击 |
|---|---|---|
| 成立：复算成功且无已登记解释 | 三项均满足「40 号件 12 项候选无一覆盖」 | A-03、A-04、A-05 |
| 不成立：给复算/推理证据链 | 每项附命令帧或 file:line | A-06、A-07、A-08、A-09 |
| 部分成立：弱形式证伪、强形式保留 | 拆分记录 | A-02 |
| 查无实据（A-0）：原始记录与复算不符 | 单列 | A-01（数值）、A-08/R8 与 A-07/R10（期望值）、A-11（树锚） |

**对材料包「诚实基线」的核对**：40 号件 12 项（R-PLAT/ENV/DES/GAP/TBL/L-*/R-ST）我逐条对照，全部如实、无夸大；R-DES-1「路径感知放行非保护路径」的登记尤其诚实。问题在**清单完整性**：A-04 这类「owner 门整体不在役」未被任何条目覆盖，而它比已登记的 R-DES-1（设计语义）严重一个量级——R-DES-1 把「非 owner 改非保护路径放行」定性为设计，但登记面恰是非保护路径，于是设计语义直接吞掉了核心资产。

**夸大项汇总**（审计夸大三处）：「受控通道在场」（A-03）、「须 owner 身份」（A-04）、「缝 13」（A-01）。**低估项**：无。材料包对自身边界（R-GAP-1~4、R-TBL-1~3）的披露偏保守诚实。

## §5 与材料包引用对照

- `adversarial-input/00` §2（四类形态定义）、§3（底稿速览：缝 13 → A-01；f74447d 树锚 → A-11；三层结构辨析 → A-06 确认准确）
- `adversarial-input/10` §2（表⇄真源机制）、§3（已知边界 1-4 → A-02 指出缺第 5 条）
- `adversarial-input/20` M2 表（prq/linkback/governance 裁定行）、登记面终态计数（缝 13 与「11 缝勿引用」→ A-01）
- `adversarial-input/30` §2 N3/N4 帧（→ A-03/A-04/A-05 挑战对象）、§4 VAL-M4-004 周审计锚（→ A-04 定性为事后审计非合并门）、§5 可复算锚（G1-G3/R4/R5 全部复跑）
- `adversarial-input/40` 全部 12 项（完整性核对 → 缺 A-04 条目）
- `adversarial-input/50` 攻击一至四的构造候选与成立判据、裁定规则四条
- `adversarial-input/60` §1.1（零写仓 → A-10）、§2 R1-R13（逐条实跑）
- `adversarial-input/70` §2 报告结构（本报告遵循）

---

## 总体裁定

**对被审 mission 完成态主张的采信度：有条件采信（代码面高 / 防线面低）。分项评级：**

| 主张 | 采信度 | 依据 |
|---|---|---|
| 复制实现收口（mirrors 6 对＋适配壳） | **高（已验证）** | A-06 不成立；6 对哈希逐一相等，无孤儿 |
| 旧入口退役（prq/linkback/shards/旧 pin） | **高（已验证）** | A-07/08/09 实质均不成立；哨兵 65 passed |
| 表⇄TOML 机械一致 | **中高（弱形式已验证）** | R1/R2 实证；但 verify 不校验 TOML 散文事实性（A-02） |
| 「普通调用者不能改能力边界」 | **低（强形式被证伪）** | A-04 三重失效＋A-05 判词不在 CI＋A-03 声明为纯文本 |
| 材料包自身事实精度 | **低** | 五项重点复算中 1 项数值错（13→11）、2 项期望值错（R8/R10）、1 项树锚表述错；13 处嵌入锚与 3 对哈希则全部准确 |

**理由**：这个 mission 在**它实际施工的面上**做得扎实——去重、退役、孪生登记、契约锁都是真的，我尽最大努力攻击也没有找到未登记副本或复活入口。问题出在**它用来描述自己防线的那套话语**上。「受控通道」「须 owner 身份」「CI 闸门」这些词描述的是工具的设计意图，而三道门在真实 PR 路径上的状态是：governance job 因变量未设而 23 天未运行、不在 required 集、且根本不保护登记面；`--changes` 判词从未接入 CI；声明标记埋在无关 TODO 里也能放行。三者独立取证、互相印证，任一单独存在都足以证伪强主张。

**必须说清的定界**：A-04 是**既有状态**，不是本 mission 造成或加重的——M1-M4 改动的路径本来就在 governance 保护面之外。所以它不构成本 mission 的施工缺陷，但**确实构成其完成态表述的过度声明**，并且是用户需要知情决策的残余风险。启用 governance 需「大哥批准」（文件注释 ：36-41 明示），属用户决策项；required check 集与 repo variable 均为远端配置，我全程未触碰。我不建议 worker 自行处置，建议随 A-04 一并进入用户决策清单。

**对终审的两点提示**：(1) A-01/A-08/A-07 的期望值错误全部集中在 60 号件 R5/R8/R10 三条——建议 adjudicator 抽查这三条是否曾被执行过，因为 R8 的期望值在当前代码形态下**不可能**通过，这是「未实跑」的直接指纹；(2) 我未做函数级重复普查（A-06 边界）、未复算 f74447d 纯树的 files=1164、未跑 `scan --report-only` 与 heartbeat 帧（60 §1.2 禁跑）——这三项如实标为未验证，不构成任何方向的证据。

**临时产物**：全部在 `/tmp/m4adv-glm/`（anchor_audit.py / anchor_sem.py / dup_scan.py / changes/ 及各 r*.txt 输出帧），仓内零残留。
