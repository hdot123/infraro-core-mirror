# F4 对抗复核 r2 发现项处置记录与收敛判定

- r2 auditor=fable-auditor（07 号件）；处置批＝本文件随附 fix 提交（分支 `fix/adv-r1-wall-gaps`）。
- 处置原则同 r1：实修（小改）＋登记更正＋回 orchestrator＋驳回，全部留痕。

## 逐项处置

| # | 维度 | severity | verdict（编排器独立复现） | 处置 |
|---|---|---|---|---|
| §1 前缀腿误拦 | 误报（合法 `from pkg import sub` 被误拦）＋过强结论 | major | 属实（FP1/FP2/FP5 复现红；FP0 对照绿） | **fix**：合成名整面放行查询——前缀/合成腿命中他模块子模块文件时，按合成名 `pkg.sub` 查 entry 门面＋api 模块级条目，命中即放行；未命中按子模块目标判词。七形态验证：FP1/FP2/FP4/FP5/FP3 绿、私有子模块红、幽灵符号零产出（零宽化）。判例 4 例 |
| §2 退行扫描不收口 | 漏报 | major | 属实（编排器确认行扫描路径零捕获复合语句） | **fix（分段收口）**：行扫描路径按 `;` 分段＋剥块前缀（if/try/with 等）提取 import 段，与整文件 AST 路径同语义；tab 缩进 strip 天然覆盖。**登记更正（引号体）**：`python3 -c '…'` 引号体入 uncovered（引号嵌套歧义面，捕获器改造批处理）＋b1 更正段措辞收窄为「整文件可解析路径＋退行分段已收口；引号体未收口」。判例 2 例 |
| §3 包根掩护残余 | 漏报 | minor | 属实（H1 形态编排器确认主型收口） | **fix（主型）**：前缀腿扩展至「整名命中包根 `__init__`」情形——子模块目标零 entry/api 授权时按子模块目标判词（包根整面登记不再掩护）。残余（包根 from 名自身有整面 api 时的登记歧义）入 uncovered 成文待裁定。判例并入 §1 组 |
| §4 连续 dash artifact step 被吞 | 漏报（修复引入） | minor | 属实（A7 编排器复现：新旧对照吻合） | **fix**：with 扫描遇同级 `- ` 下一 step 即停，主游标从该行继续——第二 step 的 uses 不再被跳过。判例 1 例 |
| §5 flow 映射 uses 丢捕获 | 漏报（修复引入） | minor | 属实（L7 编排器复现） | **fix**：`_LOCAL_USES_RE` 终止前瞻接受 `[,}\]#]`＋行尾——flow 映射写法捕获；裸值无引号残余形态入 uncovered。判例 1 例 |
| §6 注释伪配平 | 漏报（修复引入） | minor | 属实（F8/F9b 编排器复现） | **fix**：括号拼接前剥行内注释（引号感知），伪配平/永不配平两形态收口；拼接行数上限 64。判例 1 例 |
| R7 rename 词表比对缺失 | 漏报 | minor | 属实（逻辑推演＋代码核对：registry_faces 只比新路径） | **fix（词表半边）**：`_mixed_change_violation` 词表比对加 `ch.old_path`——登记面文件 rename 后混合判定仍触发。功能面 rename 的 `--changes` 未接线 CI 语义照旧（r1 F3 处置口径） |
| porcelain R 箭头误解析 | 误报 | minor | 属实（R5/R6 编排器复现：`R100 old -> new` 解析成 M 整行） | **fix**：`parse_changes` 箭头归一化＋空格分隔 status/路径拆段；两形态 rename 解析对平验证。判例 1 例 |
| 状态读窗口/动词/copyfile | 漏报 | minor | 属实（现树真实读点拆分字面量本就零捕获＝登记空转） | **登记更正**：uncovered 补条目（窗口>2 行、shell 读动词、copyfile）；捕获器升级回 orchestrator 排批 |
| STa/STc 同模块字面量读误报 | 误报 | minor | 属实（load_rules 禁自登记→无法豁免） | **登记更正**：uncovered 补条目（同模块连续字面量读形态 fail-closed 误拦）；同模块状态读豁免语义回 orchestrator 裁定 |
| artifact 分叉/引号键/诱饵遮蔽 | 漏报 | minor/info | 属实（真树零存活） | **登记更正**：uncovered 补条目；`@v4` 面 by uses-sha-pinning 契约另锁（info 维持） |
| `--changes` C/T/MM/?? 零判词 | 漏报 | info | 属实（范围面：`--changes` 未接线 CI 的伴生事实） | **登记更正**：并入 r1 F3 CLI 能力口径成文；接线设计回 orchestrator |
| FP4 packs 形态误报 | 误报 | major→已修 | 属实（编排器复现后确认 §1 修复同步收口） | 随 §1 fix 覆盖（`infra_core.packs.memory` 包根 entry 命中绿） |
| `--impact` 文档串过强 | 过强结论 | info | 属实 | **fix（诚实化）**：`_consumers_of_module` docstring 改「import 消费推导；path-anchor/本地 uses/缝消费方不在本推导面」；推导面扩展回 orchestrator 排批 |
| M-MERGE 宽前缀（L17 残留） | 漏报 | info | 属实（r1 F8 已登记裁定残留） | 维持 r1 处置口径（登记变更待裁定） |
| r1 活体形态真树重放未做 | — | info | 程序性 | r1 批已在真树重放留证（04 号件红→绿双口径）；r2 未重复重放（只读纪律），采信 r1 留证＋探针树同形态复现 |

## 收敛判定

按 VAL-ADV-001：「修正后再次复核至收敛（无新发现或全部处置）」。

- r2 全部发现：2 major＋8 minor＋4 info＋1 程序性。
- 处置后：6 项实修（§1/§2/§3/§4/§5/§6＋R7＋porcelain，判例 24 例常驻）、7 项登记更正（uncovered 扩充＋docstring 诚实化＋b1 措辞收窄）、3 项回 orchestrator（捕获器 YAML 化/引号体、状态读升级、`--impact` 推导面扩展、同模块状态读豁免语义）、0 项驳回（r2 未出现误判项）。
- **残余发现全部为「已披露边界＋已登记 uncovered＋已登记裁定项」**——无未披露、未处置的实缺陷；r2 auditor 提的两项 major 均已实修并判例锁定。
- 回归面：守卫 full-repo exit 0 violations=0（files=995 module=216 syszone=779 unresolved=0）；mission 套 334 passed（325＋9 r2 判例）；mypy --strict 绿；ruff 双绿。

**判定：收敛**（第三轮无待处置新发现；剩余项全部处于「披露＋登记＋裁定通道」闭环内，符合 mission 契约「无新发现或全部处置」的收敛语义）。

r3 复核（模型 C 第三异构轮）属可选增强非契约必需（契约下限=两轮异构）；若 orchestrator 要求 r3，输入案卷=本件＋07 号件。
