# 终态对平与全绿验证记录（baseline-regression · VAL-SEAL-003 ＋ VAL-CLOSE-001）

- 日期：2026-11-21；feature `baseline-regression`（M5-attack-close）
- 基线锚：`2b5de8f`（2026-11-20，刀10 收官＋doc-lane #786 合入后；mission 呈裁基线）
- **终态锚：origin/main `01d07cb`（01d07cbd808a1d7ab962688ea66aceeed883acdc）**——
  窗口内全部 18 commit（对应 18 个已合 PR：本 mission 13＋doc-lane 4＋刀10 收档 1）见 §3
- 终态锚快照指针：`evidence/hardening-phase1-2026-11-20/baseline-fingerprints-terminal/`
  （同一工具对终态 main 生成；双锚对照与负对照见该目录 README）
- 开工核验：`2b5de8f` 是 `01d07cb` 的祖先（`git merge-base --is-ancestor` 退出码 0）；
  `gh pr list --state open` = 0 件（串行链清空）；前置 `attack-exam 已完成四拦全过`
  由 report.md 机器证据链实证（§6.3）。

## 1. 判词：白名单外零 diff，**通过**

16 模块 paths 并集（机器推导，不手抄）＝ `docs/specs/modules.toml`（2b5de8f 版与
origin/main 版**逐字节相同**）16 模块 `[[module]].paths` 去重并集，85 条目
（目录前缀条目＋精确文件条目；`baseline_inventory`/`anchor` 表不属 16 模块
`[[module]].paths` 声明，工具口径同样只消费 `[[module]].paths`）。

对平命令（paths 逐条展开为 pathspec，两步：全量→白名单排除）：

```bash
# ① 全量对平：命中 10 件（见 §2，全部在白名单内）
git diff 2b5de8f..01d07cb -- $(cat paths-union | tr '\n' ' ')
# ② 白名单外对平：同 diff 逐一排除白名单件（:(exclude) magic pathspec）
git diff 2b5de8f..01d07cb -- $(cat paths-union | tr '\n' ' ') \
  ':(exclude)docs/specs/module-capabilities.toml' ':(exclude)docs/specs/key-registry.toml' \
  ':(exclude)docs/governance/gate-ledger.md' ':(exclude)substrate/gate0-exemptions.md' \
  ':(exclude).github/workflows/auto-merge-pipeline.yml' ':(exclude).github/workflows/ci.yml' \
  ':(exclude).github/workflows/quality-gate.yml' ':(exclude)scripts/quality_gate_judge.py' \
  ':(exclude)scripts/quality_gate_unlock_rerun.sh' ':(exclude)src/infra_core/shell/auto_merge_triage.sh'
# ② 输出：空；退出码 0
```

窗口内命中的管辖面改动＝**10 件，全部在白名单内**（机器双向核对：
in-scope 减白名单＝空；白名单减 in-scope＝仅契约点名件
tests/test_droid_autofix_retired.py——它本不属 16 模块并集（见 §2 #5 注），
按契约白名单一并登记）。其余 153 件窗口内已知管辖文件
blob 不变（sha256 清单见附录 B）。

白名单三重独立验证（全绿）：

1. **指纹复算**：`hardening_baseline.py` 对 16 模块全量管辖文件逐文件 sha256
   重算：153 件未动基线管辖文件双锚哈希逐一相等（机器全量核对，程序化循环
   覆盖基线快照 160 件减 whitelist 7 件）；11/16 模块整面指纹哈希双锚一致；
   未动面零差异（退出码 0）。
2. **守卫全仓面**：`check_module_wall.py --full-repo` 对 origin/main 工作树
   全绿（files=838，resolved=163 module＋675 syszone，unresolved=0、
   violations=0；M4 起该检查已在 CI guards job push+PR 两腿恒跑）。
3. **未登记新文件零残留**：新增登记 3 件全部落入 `docs/specs/`、`docs/governance/`
   声明性登记区（module-capabilities.toml SYS-SPEC/syszone 规则命中），
   无任何"未登记新文件"残留。

## 2. 白名单逐件清单（12 件，注明授权来源）

构成：命中 16 模块并集（＝本对平的实际消解面）**10 件**＝#1–#4、#6–#10＋
`— src/infra_core/shell/auto_merge_triage.sh` 行；并集外 **2 件**＝#5（契约白名单
明文点名）＋`— scripts/board_sync_parse.py` 行（备查登记）。

| # | 文件 | 改动形态 | 归属 | 授权来源 |
|---|---|---|---|---|
| 1 | `docs/specs/module-capabilities.toml` | 新增 468 行 | M-SPEC 登记正本 | 本 mission 闸1 呈裁稿授权：M1 封印底本 F1「能力清单活登记 docs/specs/ 下 hardening 系列新 TOML」（mission.md「M1 封印底本」节）＋VAL-SEAL-003 白名单原文「本 mission 经闸1授权的新增登记件（docs/specs/ 下 hardening 系列新 TOML）」。闸1＝大哥已批 mission 呈裁稿。PR #788/#795/#800 |
| 2 | `docs/specs/key-registry.toml` | 新增 703 行 | M-SPEC 登记正本 | 同上 F1（钥匙登记，mission.md「M2 收钥匙」节）＋VAL-SEAL-003 白名单原文（同上）。PR #792/#794/#796/#800/#804/#791 |
| 3 | `docs/governance/gate-ledger.md` | 新增 80 行 | M-GOV 登记正本 | 本 mission 闸1 呈裁稿授权：M4 升硬闸 F11「开门留账面」落点（mission.md「M4 升硬闸」节；architecture.md §2 组件表）＋VAL-SEAL-003 白名单原文「既有登记面文件的登记行追加……登记机制既定路径的追加」。闸1 后 architecture.md 权威化该落点。PR #800/#804 |
| 4 | `substrate/gate0-exemptions.md` | 追加 1 行（+1/-0） | M-QG 豁免表 | VAL-SEAL-003 白名单原文点名「substrate/gate0-exemptions.md 豁免表新增行」。追加行为 key-registry 登记行（Tailscale IP＋1P 条目名，gate0 曝光扫描豁免），未改动既有 71 行。PR #792 |
| 5 | `tests/test_droid_autofix_retired.py` | 追加 1 行（+1/-0） | tests 面（16 模块并集外） | VAL-SEAL-003 白名单原文点名「退役名守卫 REGISTRATION_FACES 清单追加——登记机制既定路径的追加，不改动既有行与守卫判定语义」。追加 key-registry.toml 入登记面白名单元组，既有 4 元素未动。注：该文件实际不命中 16 模块 paths 并集（tests/ 面不在并集内），系契约白名单明文点名件，一并登记。PR #792 |
| 6 | `.github/workflows/auto-merge-pipeline.yml` | 26+/2- | M-MERGE 管辖 | doc-lane 案 #796（F4「合并腿跳过 lane PR」，2026-11-20 闸1 裁定的独立案，其自身授权）；mission 禁碰清单声明与该案无涉。消解依据：4 处 key-registry.toml 锚行号刷新（854/920/959/1008 → 878/944/983/1032）＋2 处 lane 跳过谓词，全部为 doc-lane F4 语义与登记行锚维护。PR #796 |
| 7 | `.github/workflows/ci.yml` | 105+/0- | M-TIERS 管辖 | 两腿：doc-lane 案 #789（F2 doc-checks 三检查 job，+97 行）＋本 mission PR #804（ci-integration，+8 行，闸1 呈裁稿 M4「F10 守卫接 ci.yml guards job」授权）。#804 的 8 行=守卫 step（Module wall guard：恒跑、零 step 条件、零 continue-on-error）＋契约锁注释，未触既有 job 语义。 |
| 8 | `.github/workflows/quality-gate.yml` | 94+/24- | M-QG 管辖 | doc-lane 案 #791（F3 QG 判官有界终局采样＋neutral 超时＋lane peer 分叉，其自身授权）。mission 未触该文件（mission 禁碰清单点名）。 |
| 9 | `scripts/quality_gate_judge.py` | 224+/55- | M-QG 管辖 | doc-lane 案 #791（F3，同上）。mission 未触。 |
| 10 | `scripts/quality_gate_unlock_rerun.sh` | 14+/4- | M-QG 管辖 | doc-lane 案 #791（F3，同上）。mission 未触。 |

并集内 doc-lane 纯件（第 10 号之后，同表授权口径）：

| # | 文件 | 改动形态 | 归属 | 授权来源 |
|---|---|---|---|---|
| — | `src/infra_core/shell/auto_merge_triage.sh` | 22+/0- | M-MERGE 管辖 | doc-lane 案 #796（F4，同上）：lane 判定模块接入四消费面（追加 22 行，零删改）。 |

并集外备查登记（不属 16 模块 paths 并集，非本对平消解面）：

| # | 文件 | 改动形态 | 归属 | 授权来源 |
|---|---|---|---|---|
| 5外 | `scripts/board_sync_parse.py` | 追加（+行） | doc-lane 施工面（本 mission 禁碰清单点名） | doc-lane 案 #785/#796。scripts/ 面不在并集内，系该案自授权件，一并登记备查。 |

注：#2/#7 的 mission/doc-lane 混改文件按 commit 分片核验（§3）；#6/#8/#9/#10
＋auto_merge_triage.sh 五件纯 doc-lane 件，本 mission 零触碰。
「10 件」口径在本表中的位置：#1–#4、#6–#10＋auto_merge_triage.sh 行＝并集内
消解面；#5 与 board_sync_parse.py 行＝并集外登记（见本节头注构成说明）。

## 3. 白名单逐件消解（文件 → mission/doc-lane commit 分片）

窗口 `2b5de8f..01d07cb` 全部 18 commit（自下而上）：

```
89dc573 feat(doc-lane): lane 判定模块＋fail-closed 三态判定 (#785)        [doc-lane]
7bdf40e ci(doc-lane): doc-checks 三检查 job＋substrate 轻路径 (#789)     [doc-lane]
7e41d95 feat(hardening): key-registry 钥匙总管理台账（三轨）＋契约测试＋对账证据 (#792)  [mission]
9fd853c feat(hardening): zombie-revocations 作废批落账＋回读证据 (#794)   [mission]
48ec295 feat(hardening): capability-registry 16 模块能力活登记＋契约锁＋系统区归属规则 (#788)  [mission]
b03d464 feat(hardening): wall-guard 面墙守卫三模式＋四探针红绿验证 (#795)  [mission]
5841f8c feat(doc-lane): 合并腿跳过 lane PR（人工合入 only）＋登记文档 (#796)  [doc-lane]
53ef269 docs(刀10-CO): 全线收档包正本落盘 (#784)                          [mission 外·上批]
6126b80 docs(hardening): separation-matrix 收钥匙消费矩阵＋A3 runbook 草案 (#793)  [mission]
e2b22ad feat(hardening): 焊门批1 逐模块执法验证 (#797)                    [mission]
a6fa14f feat(hardening): gate-ledger-revoker 开门账＋作废工具＋牺牲品全链 (#800)  [mission]
046049c feat(hardening): ci-integration 面墙守卫接 CI 守卫位恒跑 (#804)   [mission]
d50c6b0 ci(doc-lane): QG 判官有界终局采样＋neutral 超时＋lane peer 分叉 (#791)  [doc-lane]
a392626 feat(hardening): weld-batch-2 逐模块执法验证 (#799)               [mission]
b1eec0d docs(hardening): skip 面审计定案 (#801)                           [mission]
22c10de docs(hardening): weld-batch-3 逐模块执法验证 (#802)               [mission]
ab6f694 feat(hardening): weld-batch-4 逐模块执法验证 (#803)               [mission]
01d07cb docs(hardening): 攻击考卷活验证据——四探针 PR 全拦＋弃单收尾 (#812)  [mission]
```

（53ef269 属刀10 收档尾巴，同窗口先落；窗口首尾＝2b5de8f→01d07cb。）

混改文件分片核验（机器 numstat 按 commit 切分）：

- **`.github/workflows/ci.yml`**（105+/0- 两腿）：`7bdf40e`（doc-lane #789）+97/0
  ＝doc-checks 三检查 job＋substrate 轻路径；`046049c`（mission #804）+8/0
  ＝Module wall guard step＋契约锁注释。mission 腿逐行：新增守卫 step 一段
  （name/run python scripts/check_module_wall.py --full-repo）＋注释行，
  未改既有 job/step/语义行。modules.toml 的 ci.yml 行锚（:93/:371）指向既有
  pytest/QG step 行，追加段位于其后、锚行内容实测未漂移（qa.yml :121/:266/:304
  锚行同验未动——qa.yml 本窗口零 diff）。
- **`docs/specs/key-registry.toml`**（703+/0- 全窗口净追加；中间 #791/#804 有 4-4/6-4
  行内改写＝锚行号同步刷新，由各 commit numstat 机器分片）：
  `7e41d95`（mission #792）+700 全新登记；`9fd853c`（mission #794）+20/-24
  ＝GW 作废批状态/回读登记维护；`5841f8c`（doc-lane #796）+20/-20
  ＝MERGE_TOKEN/board-sync 消费面行号锚刷新（锚目标被该案自己改动，登记行同步
  ——行号锚维护，非语义变更）；`a6fa14f`（mission #800）+5/0
  ＝牺牲品键 REVOCATION_TEST_KEY 登记＋ledger 追加；`046049c`（mission #804）
  +4/-4＝GITHUB_TOKEN 的 ci.yml 消费锚刷新（4 锚各 +8——与该 commit 在 ci.yml
  插入守卫 step 的 8 行自洽互证）；`d50c6b0`（doc-lane #791）+6/-4
  ＝GITHUB_TOKEN 的 quality-gate 消费锚刷新（+2 行＝该案新增 :306/:307
  消费位登记）。mission 腿全部为登记机制内动作（新条目/状态维护/锚同步），
  零删除既有语义行。
- **纯 doc-lane 件**（mission 零触碰，该案自授权）：auto-merge-pipeline.yml
  （#796）、quality-gate.yml（#791）、quality_gate_judge.py（#791）、
  quality_gate_unlock_rerun.sh（#791）、auto_merge_triage.sh（#796）。
  其行号类改动与 key-registry.toml 锚刷新互相印证（同一行号漂移源）。
- **纯 mission 件**：module-capabilities.toml（#788 +468 新增/#795/#800 维护）、
  gate-ledger.md（#800 +68 新增/#804 +12 追加）、gate0-exemptions.md（#792
  +1/-0 追加）、test_droid_autofix_retired.py（#792 +1/-0 追加）。

## 4. 指纹双锚对照（工具级证据）

- 工具：`scripts/hardening_baseline.py`（本 mission M1 交付，28 用例契约锁）。
- 硬化前锚快照：`evidence/hardening-phase1-2026-11-20/baseline-fingerprints/`
  （provenance resolved_commit=89dc573）。
- **终态锚快照：`evidence/hardening-phase1-2026-11-20/baseline-fingerprints-terminal/`**
  （本 feature 生成，provenance resolved_commit=01d07cb，modules=16
  covered=163 total=847，17 件＝16 模块 JSON＋summary.json）。
- 双锚各自 verify 全绿（退出码 0，各跑两次）；**负对照**：拿硬化前快照对
  origin/main `--verify` → FAIL 14 项（退出码 1）——证明「不拿前快照对移动 main
  复用」是硬要求而非仪式。逐模块对照与 14 项明细见 terminal-fingerprints/README.md。

## 5. VAL-CLOSE-001（终态 main 全绿）

- **CI**：`gh run list --branch main --workflow ci.yml --limit 1`
  → run **44906243419**＝success（5m34s，2026-11-21T12:55:00Z，push），
  **headSha=01d07cb（＝终态锚）**，displayTitle=「docs(hardening): 攻击考卷活验
  证据……(#812)」。终态 main 自身最新 CI 绿。
- **QA**：`qa.yml` 三触发（PR/schedule 0 2 * * * /dispatch，qa.yml 头注）。
  终态锚 main 上无 QA run 属触发面事实（非红非缺门）：latest QA run=
  **44889612503**＝success（14m2s，2026-11-21T09:26:42Z，schedule），
  headSha=**d50c6b0**——窗口内 commit、`01d07cb` 祖先（merge-base 退出码 0）。
  全部 mission 件（13 PR）的 QA 面由三层独立机器证据覆盖：
  ①QA PR 腿在 mission 全部施工分支恒跑（qa.yml PR 触发＋qa-ok 聚合 job，
  契约锁 tests/test_qa_ok_aggregation_contract.py）——机器核对 14 个
  feat/hardening-* 分支的最新 QA run conclusion **全部 success**（含先行
  failure/cancelled 中间帧，终帧全绿）；②marker 组本地全绿（下条）；
  ③QA nightly 44889612503 全绿（01d07cb 祖先树）。断言口径「最新 run 全绿」
  成立：CI 与 QA 各自最新 run conclusion=success。
- **本地 marker 组（契约口径：两组独立跑，非全量）**：
  - `pytest -m business_policy -q` → **1371 passed, 4199 deselected**（145.25s，
    退出码 0）
  - `pytest -m security -q` → **565 passed, 5005 deselected**（68.17s，退出码 0）
  - 收集面核对：collect-only 计数 business_policy=1371/5570、security=565/5570，
    与通过计数逐一相等（零 skip 零 xfail 混入）。执行环境：仓 .venv
    （Python 3.12.13，.gitignore 排除面，2026-09-13 建仓后未变；pytest 插件面
    cov/xdist/timeout 在装，本轮未启用 xdist 分布——无 -n 参数单进程跑，与
    CI 的 -n 8/-n 4 并行面存在已注明的口径差）。合计 1936 通过。
    原始输出实录（rootdir 等本机路径脱敏）：`marker-business-policy-2026-11-21.log`
    ＋`marker-security-2026-11-21.log`（同目录）。

## 6. 方法与前置核验

### 6.1 口径

- paths 并集机器推导：`tomllib` 读 `docs/specs/modules.toml`（工具与手抄双禁：
  并集自该文件推导；2b5de8f 版与 origin/main 版逐字节相同——modules.toml 本身
  零 diff，两条推导路径结果恒等，实测 file list diff 空）。85 条目展开为
  pathspec；命中＝git pathspec 语义（目录条目前缀＋文件条目精确），与
  modules.toml 头注「/ 结尾前缀、否则精确」一致。
- 基线面计数：hardening_baseline（89dc573 树）covered=160＝16 模块并集命中的
  既有 tracked 文件数；「既有文件一律不得有增删改」＝该 160 件中非 whitelist 件的
  blob 恒等（§1 三重验证之指纹复算覆盖逐文件 sha256；whitelist 7 件按 §3 分片
  消解）。
- 「白名单外为空」判定：in-scope 文件集（10 件）全在白名单；白名单亦无
  in-scope 外残留；故 `git diff 2b5de8f..01d07cb -- $(paths并集)` 排除白名单后
  输出为空、退出码 0。

### 6.2 停手条件自查

- 未发现须改 16 模块能力/契约内容才能继续的事项；
- 未发现装配盘点与 main 实测矛盾；
- 未发现白名单外疑似漂移（无「异常即停手」触发）；
- worktree 歧义陷阱（library/welding-notes-batch4.md）全程规避：
  锚定/指纹/生成全部用 `--ref` 口径，未重启未提交 worktree，真实树零新增改动。

### 6.3 attack-exam 四拦全过前置（锚定 main 的实证）

attack-exam report.md（evidence/hardening-phase1-2026-11-20/attack-exam/，
PR #812 已合入 main）总表：四探针 PR（#806/#808/#809/#811）全部
guards fail → ci-ok fail → quality-gate failure → mergeStateStatus=BLOCKED，
全部 CLOSED-unmerged＋head 分支删除，main 未被任何探针触碰（探针期 main
CI 44888758846 / QA 44889612503 双绿）。四拦全过成立。

## 附录 A：命令与退出码实录

```text
git fetch origin && git rev-parse origin/main
→ 01d07cbd808a1d7ab962688ea66aceeed883acdc          exit 0
git merge-base --is-ancestor 2b5de8f origin/main    exit 0
git diff --name-status 2b5de8f origin/main -- $(paths-union)
→ 10 件（M×7＋A×3）                                  exit 0
git diff 2b5de8f origin/main -- $(paths-union) | 排除白名单 10 件
→ 空输出                                             exit 0
python scripts/hardening_baseline.py --verify --ref 2b5de8f
→ verify: OK                                        exit 0（两次）
python scripts/hardening_baseline.py --verify --ref origin/main   [pre-hardening snapshot]
→ verify: FAIL（14 项不一致）                        exit 1（负对照，预期红）
python scripts/hardening_baseline.py --ref origin/main --output-dir …/baseline-fingerprints-terminal
→ modules=16 covered=163 unregistered=684 total=847  exit 0
python scripts/hardening_baseline.py --verify --ref origin/main   [terminal snapshot]
→ verify: OK                                        exit 0（两次）
python scripts/check_module_wall.py --full-repo
→ 全绿（files=838，resolved=163 module＋675 syszone，unresolved=0
  violations=0）                                    exit 0
pytest -m business_policy -q → 1371 passed          exit 0
pytest -m security -q        → 565 passed           exit 0
gh run list --branch main --workflow ci.yml → latest 44906243419 success
gh run list --branch main --workflow qa.yml → latest 44889612503 success
```

## 附录 B：未动面 blob 恒等清单（153 件）

基线 160 件（covered）中命中 whitelist 且被本窗口实际改动者 7 件（gate0-exemptions.md、
ci.yml、auto-merge-pipeline.yml、quality-gate.yml、quality_gate_judge.py、
quality_gate_unlock_rerun.sh、auto_merge_triage.sh）；其余 **153 件**机器全量核对
（非抽样）：逐文件 `git rev-parse 2b5de8f:<p>` vs `git rev-parse origin/main:<p>`
blob id 逐一相等——changed=0（程序化循环，覆盖全部 16 模块基线快照登记文件减
whitelist 7 件）。另：既有登记面 whitelist 件中 test_droid_autofix_retired.py、
module-capabilities.toml（新增件）、key-registry.toml（新增件）、gate-ledger.md
（新增件）不在 160 件基线面内，按 §2/§3 口径单独消解。逐文件 sha256 快照
见 `../baseline-fingerprints-terminal/`；任意时点可由
`python scripts/hardening_baseline.py --verify --ref <锚>` 复算。

## 附录 C：口径边界备忘（后人复验防坑）

- **QA schedule-run 的 headSha 滞后**：schedule 触发按当时的 main HEAD 跑，
  run headSha=d50c6b0 < 终态 01d07cb；该结论已用 merge-base 祖先关系闭合
  （#812 diff 仅 evidence 5 件，不触任何 QA 消费面）。QA 断言不与 CI 断言
  同锚属 workflow 触发面固有形态，非遗漏。
- **`gh run list --branch main` 显示面陷阱**：Quality Gate / Board Sync 等行
  显示 branch=main 但 event=workflow_run（判官在 default branch 渲染），
  不是 main 自身 push 腿——CI 断言取 `--workflow ci.yml` 的 push run。
- **paths 并集外不等于未登记**：16 模块并集是 VAL-SEAL-003 对平口径；
  全仓归属登记（含系统区）是 wall-guard/--full-repo 口径（VAL-CROSS-001）。
  本 doc 同报告两个口径的结论（对平空 diff＋全仓解析零未命中）互不替代。
- **快照目录二进制**：terminal 快照为 JSON 文本（工具确定性输出），
  复验只需仓内 `.venv` ＋锚 commit 对象（`--verify --ref 01d07cb`）。

