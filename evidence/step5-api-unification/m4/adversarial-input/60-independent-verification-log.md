# 60 号件——独立验证协议（只读纪律＋复算命令表＋留痕要求）

## 1. 独立性与只读纪律（硬边界，双方同守）

1. **零写仓**：不修改任何 tracked 文件、不 git add/commit/push、不改登记面。变异/篡改探针一律在 `/tmp` 隔离副本或思维实验层完成（50 号件攻击一的 b 型即思维实验式）。**例外**：如需「守卫对篡改红」的实证，用 `--changes` 模式＋临时变更集并在探针后立即 `git checkout -- <file>` 还原（还原后 `git status` 干净帧留痕）——优先用已有 M1 篡改证据（m1-sixcol/01/03/09 号件），不重复动树。
2. **零本机长跑**：不跑全量测试套件；契约测试聚焦集可跑（约 40s）；`scan --report-only` 全 mission 至多 1 在飞（约 5 分钟）——反证默认**不跑**它（已有 10 号件帧），除非攻击必需。
3. **零远端写**：gh 只读面（view/list/pr view/pr checks）；不开消费仓 PR。
4. **Python 强制 venv**：`.venv/bin/python`（全局旧包名 shadow import 陷阱）。
5. **告警单纪律**：不跑 heartbeat 仓根帧（会再开告警单）；如攻击必需用隔离 cwd 帧。
6. **退出码取证**：管道吃退出码（`cmd | tail` 报 tail 的 0）；证据帧一律 `cmd > file 2>&1; echo "EXIT=$?"` 形态。
7. **scratch 隔离**：临时文件只放自建目录（如 `/tmp/m4adv-glm/`、`/tmp/m4adv-opus/`），清理按确切路径。

## 2. 复算命令表（本包事实的最小复算集；均在仓根执行，树锚见 00 号件）

| R# | 命令 | 期望 | 支撑主张 |
|---|---|---|---|
| R1 | `.venv/bin/python evidence/step4-api-wall/closeout/gen-crosswalk-table.py verify` | exit 0，逐字节一致 | 表⇄真源一致 |
| R2 | `.venv/bin/python evidence/step4-api-wall/closeout/gen-crosswalk-table.py selftest` | exit 0，坏 fixture 全 CAUGHT | verify 负向能力真实 |
| R3 | `shasum -a 256 src/infra_core/governance.py actions/governance-check/governance_check.py` | 同 `a993352c…` | governance 字节孪生 |
| R4 | `.venv/bin/python scripts/check_module_wall.py --full-repo` | `files=1172 … violations=0` exit 0（本批分支树口径＝f74447d 的 1164＋adversarial-input 8 件；纯 f74447d 树为 files=1164） | 守卫零违规 |
| R5 | `rg -c '^\[\[direct_connection\]\]' docs/specs/module-capabilities.toml` | `11`（勘误 2026-11-26 A-0-1：原误记 13） | 缝计数 |
| R6 | `rg -n 'path_a|path_b|guard_test' .evolution/mirrors.toml` | 6 对带真实测试 ID | 孪生登记 |
| R7 | `rg -n 'def extract_linkback_anchor' src/infra_core/engine/evolution_utils.py` | `:501` 唯一定义 | linkback 单源 |
| R8 | `rg -n 'extract_linkback_from_comments' scripts/check_pr_ref_consistency.py` | **3 命中（rg_exit=0）＝合规**（勘误 2026-11-26 A-0-1：原期望「零命中 rg_exit=1」写错——退役落地形态是删手写实现、留同名委托壳 ：51/:96/:341，按函数名搜必然命中；判定对象应是「无独立提取逻辑」，委托壳实况见 M2 30 号件裁定） | 旧入口退役 |
| R9 | `bash scripts/pr_queue_controller.sh tick` | exit 127（本体缺位） | prq 死腿 |
| R10 | `rg -n 'pr_queue_controller' --glob '!evidence/**' --glob '!.mission-research/**' -l` | **10 文件命中（rg_exit=0）→ 归类后零活体**（勘误 2026-11-26 A-0-1：原期望「活体零命中」表述失准——命中皆为注释/退役记账/哨兵测试，逐条归类见 GLM 70 号件 §2 A-07） | 旧入口零活体 |
| R11 | `.venv/bin/python -m pytest tests/test_extract_linkback_dedup.py tests/test_prq_retirement.py -q` | 全绿 | 哨兵在位 |
| R12 | `rg -n 'wall-registry-change' scripts/check_module_wall.py | head -5` | 判词实现在树 | 声明通道执法 |
| R13 | `gh pr checks 862 -R hdot123/infraro-core`（只读） | required checks 状态可追溯（OPEN 中间态如实记录） | CI 面 |

复算环境帧（date、git rev-parse HEAD、git status --short）写进报告 §1。
（勘误 2026-11-26：R2 selftest 会按生成器现实现 ：971-992 在仓内写删临时文件再 finally unlink——与 §1.1「零写仓」条款相矛盾，GLM 70 号件 A-10 实证执行后零残留；登记为 R-PROT-1（72 号件 §4），复算时照跑、事后以 `git status` 干净帧自证。）

## 3. 留痕要求

- 报告 §1 必须含：环境帧（树锚 f74447d＋实跑时 `git rev-parse HEAD` 输出）、复算矩阵（R1-R13 逐条 exit code＋关键输出行）。
- 实跑输出帧直接嵌报告（`EXIT=` 形态），超过 20 行的截取关键段并注明截断。
- 无法实跑的项：写明原因＋静态推理链（file:line），不得虚称已复算。
- 攻击产生的任何临时构造（脚本/样例）随报告附录留存命令原文（可复现），临时文件本身不留仓。

## 4. 分工口径

- **glm54-auditor**：交叉反证执行者——按 50 号件完成四类攻击最低集＋自由扩展，输出 70 号件格式报告。对既有结论保持怀疑立场：审计夸大、证据链断点、登记与实现脱节都属有效攻击面。
- **opus55-adjudicator**：终审裁决者——独立复核 glm54 报告的每个成立/不成立判定（对成立攻击复算证据、对不成立攻击抽查构造是否真有效力），裁定终态（维持/驳回/升级），核验 40 号件风险清单完整性（漏登记的已知形态也要点出），输出用户决策清单（如有关单/报批事项）。
