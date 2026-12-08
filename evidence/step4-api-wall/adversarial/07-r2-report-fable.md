# F4 对抗复核 r2 报告存档（模型 B：fable-auditor）

- 复核时点：2026-11-23；auditor=fable-auditor（Fable 5.2，异构模型 B；ds4-auditor 通道两次认证故障后改派——登记为环境备注）。
- 审计基线：分支 `fix/adv-r1-wall-gaps` HEAD `25aab74`（r1 修正批）。
- 探针面：`/tmp/r2probe/`（995 文件副本＋修复前守卫对照）；真树零写入。
- 本存档＝auditor 报告全文（编排器逐字收录，处置见 08 号件）。
- **裁定：不收敛**（auditor 独立判定；r2 修复批后 r3 复核）。

---

## 独立复核报告（F4 r2 对抗复核 · 分支 `fix/adv-r1-wall-gaps` · HEAD `25aab74`）

**结论先行：判定「不收敛」。** r1 的五族修复在其声明的范围内全部复验成立，真树全绿、契约套件 325 通过。但本轮发现两项按任务书口径属于 major 的新问题：一是修复本身引入的「合法调用被误拦」，二是未披露的「未登记通道仍绿」。两项在真树上都是零活体，属于潜在缺陷。

### 〇、基线与工具实测摘要

| 项 | 命令 / 口径 | 实测 |
|---|---|---|
| 真树全仓 | `python3 scripts/check_module_wall.py --full-repo` | exit 0；files=995 refs_scanned=447 module=216 syszone=779 unresolved=0 violations=0 |
| 契约套件 | `services.yaml` 的 `test_mission` 十件＋`tests/test_api_adv_r1_contract.py` | 325 passed，112.93s，exit 0 |
| 新旧差分 | 对 158 个受执法文件比较 `07882a0` 与 `25aab74` 的 `py_import_names` | 丢失 0，新增 3（`evolution_scanner.py` 两处、`layout_audit.py` 一处） |
| 解析路径分布 | 同上 158 文件能否整文件 AST 解析 | 97 个（61%）不能，走行扫描退行路径 |
| YAML 真值对平 | 35 个 workflow/action 文件对 PyYAML 6.0.3 | artifact 操作 10/10、本地 uses 45/45，零不一致文件 |
| 只读纪律 | 收尾 `git status --short` | 仅 3 项既知未跟踪，HEAD 未变；探针树已复原干净 |

- **计数对账**：卷宗写的是 989/773，实测 995/779。差值 6 来自修复提交自身新增的 6 个跟踪文件（5 份对抗证据文档和 1 个契约测试），由 `git diff --name-status 07882a0 25aab74` 的 12 文件清单对平。卷宗基线是修复前口径，不是守卫行为差异。
- **探针方法**：全部探针在 `/tmp/r2probe/tree`（995 文件副本）上经 `--probe-root` 运行，同时跑修复前守卫（从 `07882a0` 抽出）做对照。下文「旧=0/1」指旧守卫的退出码。

### 一、论断逐项验证（任务一）

| r1 发现 | 原论断 | 复核 | 我的证据 |
|---|---|---|---|
| F1a | `from X import (  # 注释` 括号块幽灵符号被捕获 | 已验证 | S1 红（旧=0），判词含符号名与 M-GOV/M-HOOK 双端归属；已登记符号同形态 G1 绿；.sh heredoc 同形态 F2 红（旧=0） |
| F1b / F6 | 复合语句形态符号捕获 | 部分验证：仅在可整文件解析的 .py 上成立 | S3 `x=1; from`、S4 `if True:`、S6 tab、S7 `from . import`、S8 `from scripts import`、S11 续行次名均红（旧=0）；S5、S9、S10 红；绿腿 G2–G4 全绿。退行路径不成立，见第二节第 2 条 |
| F7 | artifact 的 `with` 锚定，step `name:` 不再遮蔽 `with.name` | 已验证（核心） | A1 红（旧=0）；A2 引号 uses 红；A3 `/merge` 红；A0g 登记名对照绿；单元级 A10、A11、A13、A14 通过。例外见第二节第 4 条 |
| F8 | 本地 uses 引号、`..` 穿越、缩界 | 已验证（核心） | L1 红（旧=0）；L2、L8、L15 穿越类红；L3 红而 L3b 绿；L5 合法穿越到 entry 绿（旧=1，修掉了一个旧误报）；L12、L16、L18 绿。例外见第二节第 5 条 |
| F3 | 词表补齐，混合变更须声明 | 已验证 | C1 无声明红（旧=0）；C2 加声明绿并打印 NOTE；C3 红（旧=0）；C3b 纯登记变更绿（旧=1，已纠正）；C3c 绿；C12 红 |
| F9 | 过时注释退役 | 已验证 | 源码文本确认，对应测试在 325 通过之内 |
| ci.yml 注释更正 | `--changes` 判词未接线 CI | 已验证 | `.github/workflows/ci.yml:423-427` 与实测一致（guards 只跑 `--full-repo`） |
| 回归底线 | 真树绿、套件绿 | 已验证 | 见第〇节 |
| 活体形态红转绿 | `04-living-probe-red-green.txt` | 部分验证 | 受只读纪律约束未在真树重放；同形态在探针树由 S1/F2 复现 |

### 二、论证链挑战（任务二：修复引入或暴露的新问题）

**1. [major，修复引入] `from 包 import 子模块` 形态误拦合法 import**
- 证据：以下四条在 M-QG 文件中由绿变红（旧=0，新=1）：`from infra_core import guard`（FP1）、`from infra_core import governance`（FP2）、`from scripts import check_boundary`（FP3）、`from infra_core import cli`（FP5）。
- 对照：同一运行时语义的 `import infra_core.guard`（FP0）和 `import scripts.check_boundary`（FP3c）新旧都绿。
- 根因：新的前缀包腿把 `包.符号` 解析到子模块文件，但 `_import_allowed` 的模块级放行仍用原始 from 名查 `api_kinds`，登记为 `"infra_core.guard"` 的模块级条目永远匹配不上，于是落到符号面判红。
- 宣称与实际矛盾：`evidence/step4-api-wall/b1/07-probe-matrix-record.md` 和 b2 同名文件的更正段写明 `from pkg import sub` 属整面形态、走 entry/模块级判定。实测该形态被按符号面判红。
- 影响面：真树零活体（全仓绿、差分丢失 0），但任何人今后写这种常见写法都会被误拦。
- 修法建议：选中合成子模块路径时，用合成名（`module + '.' + symbol`）再查一次 `api_kinds` 与 entry，命中即按整面放行；补 FP1/2/3/5 绿腿与幽灵红腿的永久判例。

**2. [major，既有未披露] 退行扫描路径不保持收口面**
- 这回答任务书指定的问题「整文件 parse 成败边界，退行扫描是否保持收口面」：不保持。
- 证据：在 .sh heredoc 和 yml run 块中注入同一个幽灵符号 import，以下形态全绿（新旧均为 0）：`x = 1; from X import ghost`（F3、F10）、`if True: from …`（F4）、tab 分隔（F5）、`python3 -c '…'` 单行（F6）、多行 `-c`（F7）。同文件的朴素形态对照 F1、F11 为红。
- 现实性：`python3 -c "import …"` 是本仓现行写法，真树 .sh/.yml 中有 41 处（如 `.github/workflows/quality-gate.yml:248`、`scripts/repo_health_check.sh:99`）。目前全部只 import 标准库，所以零活体；但换成私有包符号即零捕获。
- 披露缺口：`docs/specs/module-capabilities.toml:592-594` 只披露「多名续行次名」一种退行残留（F12 绿，与披露一致）。b1 更正段写「复合语句形态经 F4 批收口」，没有限定只对可解析的 .py 成立。
- 修法建议：退行路径改为行内非锚定搜索（按 `;` 切分、剥离 `if …:` 前缀、容忍 tab、扫描 `-c` 引号体）；若暂不改代码，至少把这几种形态登入 uncovered，并把 b1 措辞改为「仅整文件可解析路径」。

**3. [minor，修复后不对称] 包根有整面登记时私有子模块可绕行**
- 证据：`from infra_core.engine import droid_review`（H1）和一次带出 `droid_review, anchor_gate, extract_anchor`（H3）为绿；同语义的 `import infra_core.engine.droid_review`（H0、H2c）为红。
- 原因：前缀腿只在整名解析不到时才触发；包根先解析成功且 M-EVO 登记了 `"infra_core.engine"` 整面，子模块归属就不再检查。
- 修法建议：from 名解析到包 `__init__` 且符号同时是别的模块拥有的子模块时，对子模块目标再判一次。

**4. [minor，修复引入] 连续两个 artifact step 时无名 dash 形态被吞**
- 证据：`- uses: actions/upload-artifact@<sha>`（无 name）后面紧跟一个已登记 step，旧守卫产出 `<unnamed-artifact-step>` 判红，新守卫绿（A7，旧=1，新=0）。非 dash 形态 A7b 行为正确。
- 原因：`wr_artifact_ops` 的 with 扫描循环以 `i = j` 跳过了下一个 step 的起始行。
- 影响面：真树 dash 形态 artifact uses 为 0。
- 修法建议：with 扫描遇到同缩进的下一个 `- ` 即停，不推进主游标越过它；补判例。

**5. [minor，修复引入] flow 映射写法的本地 uses 丢捕获**
- 证据：`{ uses: ./ghost, with: {...} }` 新守卫零捕获为绿，旧守卫红（L7，旧=1，新=0）。新的行尾锚定 `_LOCAL_USES_RE` 不接受 `,` 或 `}` 结尾。
- 影响面：真树零活体；uncovered 清单未列此形态。
- 修法建议：正则允许 `[,}]` 终止，或登入 uncovered。

**6. [minor，修复引入] 注释里不配平的括号吞掉后文**
- 证据：括号块 import 行的注释含 `# 1) reason`，片段无法解析，零捕获（F8 绿）；注释含 `# (wip` 时拼接器永不配平，整个文件尾部被吞（F9b 绿，去掉诱饵的对照 F9c 红）。
- 修法建议：配平计数前先剥注释；拼接设行数上限，失败时回退逐行扫描而不是丢弃。

**7. [info] 登记更正与实际执法的一致性**
- b2 更正段的「登记键分层」、b3 的「`--changes` 未接线 CI」、ci.yml 注释三处与实测一致。
- 唯一不一致是第 1 条所述的 `from pkg import sub` 表述。

### 三、审计盲区（任务三：三维复扫）

**漏报维度（应红而绿）**
- 状态读面：读动词与路径相隔两行以上不捕获（STb 系，窗口常量=2）；`shutil.copyfile` 不在动词表（STg）；`.evolution/suppress.json`、`heartbeat.json` 不在 `_STATE_READ_PATHS`（STh、STi——r1 对 suppress.json 的驳回理由「当前读方都在 M-EVO 内」仍成立）。
- artifact 面：分叉仓 `someone/upload-artifact`（A16）、`upload-pages-artifact`（A17）、引号键 `"uses":`（A5）不捕获；首个 `pattern:` 或块标量 `name:` 诱饵可遮蔽（A6b、A8，旧守卫同样）；`@v4`/`@main` 不捕获（A4 系）但 `tests/test_uses_sha_pinning_contract.py:36` 另有 40 位 SHA 强制，降 info。
- `--changes` 面：`C` 复制（N3、N7）、`T` 类型变更（N9）、porcelain `MM`（N8）、`??`（N1）、未解析路径上的 `M`（N4、N6）均零判词。**R7**：把 `REGISTRY_FACE_FILES` 里的文件改名到同模块另一目录并夹带功能变更，混合变更守卫不触发（只比对新路径）——建议同时比对旧路径。

**误报维度（应绿而红）**
- 第二节第 1 条是本轮最重的误报。
- 同模块连续字面量状态读被判红（STa、STa2，旧=1）——真树靠拆分字面量 `root / ".evolution" / "config.yml"` 躲开。
- 注释里提到状态路径且附近有无关 `open()` 即红（STc）。
- porcelain 的 `R  old -> new` 箭头被误解析（同归属改名也红，详情路径是 `->`；R5、R6）。
- `from infra_core.packs import <记忆包>` 新旧皆红（FP4）而 `import` 写法绿（FP4c）——既有误报，非本次引入。

**过强结论维度（宣称大于实际）**
- b1「复合语句形态已收口」范围过宽（第二节第 2 条）。
- b1/b2「`from pkg import sub` 走整面判定」与实测相反（第二节第 1 条）。
- 状态读登记近乎空转：删掉 M-CAP 或 M-RPACK 的 `state_reads` 登记真树仍全绿（STe1、STe2）——真实读点用拆分字面量，`wr_state_reads` 对其返回空，登记只约束假想的连续字面量写法。
- `--impact`：16 模块输出与登记相符、未知目标 exit 2（契约成立）；但 `_consumers_of_module` 文档串称覆盖 import/path-anchor 推导，实际只实现 import；缝消费方与本地 uses 消费方不在输出。
- M-MERGE 的 `.github/workflows/` 宽前缀登记使不存在的新 workflow 引用也绿（L17；r1 已处置的裁定残留，仍敞开）。

**本轮未验证项**
- 27 个 workflow 的 `wr_name`/`wr_dispatch` 对 PyYAML 对平未重跑（r1 的 mismatch=0 未独立确认）。
- r1-F4 披露的四种 wr 盲形态和 r1-I2 的 `branches:`/`types:` 误捕未重探（按披露原样采信）。
- 真树活体探针未在真树重放（只读纪律）。

### 四、总体裁定（收敛判定）

**不收敛。**

- **对 r1 修复结论的采信度：高，但有两处要收窄。** F1a、F7、F8、F3、F9 与回归底线全部独立复现。F1b/F6 应改述为「仅整文件可解析的 .py 路径收口」。
- **不收敛的依据**（按任务书的 major 定义）：
  1. 第二节第 1 条属于「合法调用被误拦」且为修复引入，同时构成「宣称大于实际」。
  2. 第二节第 2 条属于「未登记通道仍绿」，覆盖 61% 的受执法文件，其中 `-c` 单行是真树有 41 处的现行写法，且未进 uncovered 清单。
- **需要如实说明的减轻因素**：两项在真树均为零活体，当前全仓扫描与 325 件契约测试全绿，不存在已经漏过去的越界。r1 当时把同类潜在假绿定为 major，本轮沿用同一标尺。
- **建议的 r2 修复批最小范围**：
  - 代码修复（都很小）：第二节第 1、4、5、6 条，各配永久判例。
  - 需要 orchestrator 裁定：第 2 条是改退行捕获器还是登入 uncovered 并更正 b1 措辞。
  - 可登记后收档的残留：第 3 条、R7、状态读登记空转、`--impact` 文档串。

探针脚本与输出保留在 `/tmp/r2probe/`（`harness.py`、`b1.py`–`b7.py`、`b1.out`–`b7.out`），可按探针编号对照复跑。
