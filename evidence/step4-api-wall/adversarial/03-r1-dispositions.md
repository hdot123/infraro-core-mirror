# F4 对抗复核 r1 发现项处置记录

处置原则：确证缺陷→本批 fix PR（小修）或登记更正（口径/语义裁定项）；误判→驳回留理由；全部发现零静默丢弃。fix PR 分支 `fix/adv-r1-wall-gaps`，常驻判例 `tests/test_api_adv_r1_contract.py`（15 例）。

| # | 维度 | severity | verdict | 处置 | 依据 |
|---|---|---|---|---|---|
| F1a | 漏报 | major | 属实（预置发现①独立复现＋扩展） | **fix PR**：`py_import_names` 括号形态改 `"\n"` 拼接（行内注释不再吞符号行，整块 ast 全解析零宽化）；判例 3 例（单元捕获×2＋探针树红→移除绿＋登记符号绿腿） | 修后单元七形态全捕获；活体 transcript＝03 号件（注入 `_adv_r1_living_probe` exit 1→移除 exit 0） |
| F1b | 漏报 | major（F1 同源扩展） | 属实 | **fix PR**：整文件 AST 优先路径（复合语句/tab/嵌套 import 零漏捕）＋`from . import x` 相对整包产出＋`from pkg import sub` 子模块试探（前缀包腿）＋候选去重；判例 4 例（复合语句单元×2＋探针树红＋零宽化负例） | `_is_conditional_import_fallback` 纯文本法不受 AST 化影响；fallback 拒宽化语义原样保留 |
| F2 | 过强结论＋漏报 | major | 属实（登记语义裁定项） | **登记更正**：b2 探针矩阵记录补「符号级白名单仅对 `from X import name` 形态执法；整面消费（`import X`/`import *`/`from pkg import sub`）经 entry 门面放行＝entry×api 复合登记的既定语义（architecture §3：`import *`/裸 import 属模块级整面消费照旧整面判定）」；符号级×entry 收紧语义回 orchestrator 裁定（若裁定收紧＝登记变更批，非本批复核 scope） | architecture 权威文档明文：「符号子句只被 api 腿的符号级登记救；entry/seam 腿维持模块级语义——目标是守门面收口而非符号白名单扩权」＝现行为即设计语义，b1 留证「手术摘 entry」措辞过强属留证措辞问题非执法缺陷 |
| F3 | 过强结论 | major | 部分属实（词表缺项属实；「未接 CI」属设计范围） | **fix PR（词表）**：REGISTRY_FACE_FILES 补 `scripts/module_resolution.py`＋`scripts/hardening_baseline.py`（[owner].paths 守卫正本两件）＋判例锁。**登记更正（接线宣称）**：b3 留证补「--changes/mixed-registry-change/rename 判词为守卫 CLI 能力，本 mission 未接线 CI 自动执法（guards 恒跑 --full-repo）；『rename 改界即红』指 --changes 模式行为」；ci.yml:421-425 注释顺手更正。CI 接线＋声明载体设计回 orchestrator | ci.yml:427 实证 guards 仅 --full-repo；VAL-GUARD-001 契约原文=「工具：pytest＋探针树」未宣称 CI 接线；声明标记changeset 文件注释形态与 CI 场景的适配是 feature 级设计项 |
| F4 | 漏报 | major | 属实（潜在假绿，真树 27 件对平 mismatch=0 零活体） | **登记更正（本批不修捕获器）**：probe_classification.uncovered 补 4 形态条目（键行尾注释／同行 flow 映射／引号键／前置装饰块遮蔽——wr 捕获原语=行锚正则的已知边界）；捕获器 YAML 化改造回 orchestrator 排批（依赖面：守卫 stdlib-only vs PyYAML 依赖裁定） | 改捕获原语=执法器主体改造（architecture 判词纪律「只增不改」约束下属大改），非复核批 scope；显式入 uncovered 清单＝「不虚称覆盖」的正确承载 |
| F5 | 过强结论 | major | 部分属实（shell/`./` 形态漏属实；suppress.json 子claim驳回） | **驳回（suppress.json）**：该文件全部读方在 M-EVO 自身管辖树内（evolution_scanner.py:362/self_audit 同模块）＝非跨模块状态读，不在 VAL-STAT-001「跨模块读」执法范围；登记 state_reads 仅登记跨模块读（守卫加载校验「只许跨模块读」）＝零执法面缺失。**登记更正（shell/`./` 形态）**：probe_classification.uncovered 补 2 条（`./`/`$VAR` 前缀路径形态、shell 读动词形态）；路径集登记推导化＋动词扩展回 orchestrator 排批 | 实测证据链见 r1 报告 ST2/ST5/ST7-11；「跨模块」是 VAL-STAT-001 契约原文限定词 |
| F6 | 漏报 | major | 属实 | **fix PR（随 F1b 同源收口）**：复合语句/tab/嵌套 import（AST 路径）＋`from . import`＋`from pkg import sub` 前缀包腿全落；`import X, \` 多名续行保持行扫描原语义（同段候选行续行罕见形态，uncovered 清单补条目）；判例同 F1b | runpy/subprocess 执行形态（I4）＝路径锚判词边界，第三步范围，uncovered 已有对应面 |
| F7 | 漏报 | minor | 属实 | **fix PR**：`wr_artifact_ops` 改 with: 块锚定取名（step 显示名不再遮蔽）＋uses 值容忍引号与 /merge；判例 2 例 | gh run download（AR7）＝CLI 下载面非 workflow artifact 契约面，uncovered 补条目 |
| F8 | 漏报 | minor | 属实 | **fix PR**：本地 uses 引号捕获＋`..` 归一化＋engine/ 豁免限定 M-DAR＋前缀匹配路径边界；判例 4 例。M-MERGE `.github/workflows/` 前缀收窄属登记变更（合并链消费面宽登记是显式语义），回 orchestrator | posixpath.normpath（PurePosixPath 不折叠 `..`） |
| F9 | 过强结论 | minor | 属实（预置发现②独立确认） | **fix PR**：`:929-930` 注释更正为现语义（四腿执法其余红；远端豁免）＋源码文本锁判例 | — |
| FP-1/FP-2 (I2) | 误报 | info | 属实（fail-closed 方向，真树零存活） | **登记更正**：probe_classification.uncovered 补条目（wr 块 `branches:` dash 项、`types` 非 completed 值误捕形态）；升级 F4 捕获器改造时一并修 | 零活体误拦 |
| I1 | 过强结论 | info | 属实（仅登记键的事实陈述） | **登记更正**：b2 留证补「登记键分层：执法消费键（events_consumed.producers·dispatch/artifacts name·op/state_reads/local_uses）vs 对照登记键（events_produced/artifacts.consumers·path/probes/guard_test/seam_review/pending_exceptions/external_faces——供 --impact/契约测试/人工复核消费，不进判词）」 | 登记表头注已有「消费面执法只读 events_consumed」「观测形态不执法」成文，本项补足对照表措辞 |
| I3 | 漏报 | info | 与自认一致 | 无处置（probe_classification.uncovered 四条已含；fix PR 后新增边界形态并入 uncovered 更新批） | — |
| I4 | 漏报 | info | 第三步范围 | 无处置（路径锚判词边界；uncovered 清单对应面已有） | — |
| I5 | 漏报 | info | 通过 | 无处置（新文件逃逸不成立实证） | — |

## 处置汇总

- fix PR（本批 `fix/adv-r1-wall-gaps`）：F1a/F1b/F6（符号捕获三族收口）＋F7（artifact 取名）＋F8（本地 uses 缩界）＋F3 词表＋F9 注释更正＋ci.yml 注释顺手更正＋ci.yml:421 措辞；常驻判例 15 例。
- 登记更正（本批随 PR 附带，非执法变更）：F2 符号级×entry 语义成文、F3 CLI 能力口径、F4 uncovered 补 5 形态、F5 uncovered 补 2 形态＋suppress.json 驳回留痕、I1 登记键分层、I2 误报形态入 uncovered。
- 回 orchestrator（裁定/排批，不阻塞 r2）：F2 收紧语义、F3 CI 接线＋声明载体、F4 捕获器 YAML 化、F5 状态读口径升级、F8 M-MERGE 前缀收窄。
- 驳回：F5 suppress.json 子claim（非跨模块读）。

## 收敛前置状态

r1 发现 6 major＋2 minor＋5 info；处置后：fix PR 覆盖 5 项实修、登记更正 6 项、回 orchestrator 5 项（均非本批复核缺陷=设计演进项）、驳回 1 项。r2 对修正后状态三维复扫＋复核 r1 处置是否引入新问题。
