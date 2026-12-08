# 交付物⑤：例外 / 未覆盖 / 风险清单（VAL-CI-002 后半＋VAL-CLOSE-001 三态素材）

真源锚定：本清单是登记真源（docs/specs/module-capabilities.toml [probe_classification].uncovered＋[pending_exceptions]＋回 orchestrator 裁定项）的收档散文汇编；机器可判定条目以 TOML 为准，两处若漂移以 TOML 为准并改本件。

## A. 暂留例外（五要素，[pending_exceptions] 真源）

| id | 范围 | 理由 | 风险 | 责任模块 | 复审条件 |
|---|---|---|---|---|---|
| mpub-resolver-single-source | publish_findings.py resolve_owning_module（＋actions/droid-review-aggregate 字节孪生）保持本地归属解析，未切共享解析器 module_resolution.py | 自动代码审查结果处理路径修改——用户硬约束要求单独报批（VAL-SRC-002）；报批包已备 evidence/step4-api-wall/b3/04-approval-pack-mpub-resolver.md | 低：两实现现树全量等价（零平手碰撞），漂移由对平测试（test_full_tree_matches_mpub_resolver / test_shared_resolver_parity_full_tree）拦截 | M-SPEC | 用户/orchestrator 批准报批包即切换并迁出；下一 mission 收档未批则重报批（不自动继承） |

## B. 静态不可判定 / 未覆盖形态（12 条，[probe_classification].uncovered 真源）

| # | 形态 | 处置 | 现树存活面 |
|---|---|---|---|
| U1 | 运行时字符串拼接构造 import 名（import_module(f"x.{var}")） | 未覆盖显式登记（静态扫描无法穷举运行时取值） | 零（判例锁 scripts/ 零 __import__/import_module 面） |
| U2 | exec/eval 内嵌 import 文本 | 未覆盖显式登记（代码即数据超文本扫描边界；未来引入须先报批补契约） | 零 |
| U3 | sys.path.insert 后裸名 import 的消费方向 | 存活面已登记（hook-to-evo-flat-deploy＋ci_health 缝）；跨模块新增 sys.path 操纵无自动判词，依赖人工审查 | 2 缝登记面 |
| U4 | 非登记状态树路径的动态构造读（root/var 拼接） | 未覆盖显式登记（状态读执法＝字面文本扫描） | 登记面 2 件为全部已知跨模块读 |
| U5 | wr 键行尾注释／同行 flow 映射／引号键／前置装饰块遮蔽（workflow_run: # 注释 等 4 子形） | F4 r1-F4 登记；捕获器 YAML 化待裁定（stdlib-only 依赖面取舍） | PyYAML 对平 mismatch=0（27 workflow 零活体） |
| U6 | 状态读路径 ./ 与 $VAR 前缀形态、shell 读动词（cat/yq/jq/source/grep） | F4 r1-F5 登记（_STATE_READ_TOKEN_RE lookbehind＋Python 读动词词表边界） | 零活体 |
| U7 | import 多名续行（import a, \ b）次名捕获缺失 | F4 r1-F6 附带登记（整文件 AST 路径已收口复合语句） | 零 |
| U8 | workflow_run branches: dash 项与 types 非 completed 值误捕为 producer | F4 r1-I2 登记（fail-closed 误报方向） | 零 |
| U9 | python3 -c '…' 引号体内 import（单/多行 -c） | F4 r2-§2 登记；收口路径＝引号体提取后走 py_import_names（捕获器改造批） | 41 处 -c 现行写法全部仅标准库（零活体） |
| U10 | 状态读窗口超 2 行＋shell 读动词 cat/yq/jq/source/cp | F4 r2 登记（_STATE_READ_LINE_SPAN=2 边界） | 现实读点（inflight_cap/hygiene）拆分字面量写法本就零捕获＝登记只约束连续字面量形态 |
| U11 | 本地 uses flow 映射裸值残余（{ uses: ./x } 无引号）＋artifact 分叉仓变体 | F4 r2-§5 附带登记 | 零 |
| U12 | from 包 import 子模块 的包根掩护残余（包根 __init__ 携带整面登记且子模块零 entry/api） | F4 r2-§3 登记（主型已收口，登记歧义子形待裁定） | 零 |

## C. 回 orchestrator 裁定项（F4 adversarial 03/08 号件归集，维持待裁态）

1. 符号级 × entry 复合登记语义收紧（现语义：符号级文件在 entry 登记则整面形态绿——F4 确认为 architecture §3 既定语义，收紧属语义变更须裁定）
2. wr 捕获器 YAML 化（stdlib-only 约束下的取舍：引 PyYAML vs 手写续行拼接维持）
3. `--changes` 判词族接线 CI 自动执法（现口径：CLI 能力收档，声明载体属 feature 级设计项）
4. 状态读执法原语升级（窗口/动词词表/copyfile 面扩展）
5. `--impact` 推导面扩展（path-anchor/本地 uses/缝消费方不在现推导面——docstring 已诚实化）
6. 同模块状态读豁免语义（load_rules 禁自登记 → 同模块连续字面量读 fail-closed 误拦）
7. M-MERGE 宽前缀登记（scripts/ 全树前缀的 r1 F8 裁定残留）
8. 引号体 import 捕获收口（U9 的工程化落地批次）

## D. 待裁项零触碰核验（mission 边界）

A3（DISPATCH_TOKEN 权限面）/ A4（check_zero_red neutral 计绿）/ A5（evolution-governance 复活）/ A7（僵尸 PAT）/ 钥1/3/5 / 呈裁③ / release-announce 死腿——本 mission 全程零触碰、零依赖（核验：终态 diff 零涉及件，见 08 号件否定面）。

## E. F4 对抗复核结论链（VAL-ADV-001 摘引）

两轮异构（r1 sonnet-auditor＋r2 fable-auditor）——r1：2 major＋4 minor＋3 info，1 驳回＋13 修正；r2：2 major＋8 minor＋4 info，0 驳回，14 实修/登记更正＋3 回裁定。收敛判定：残余发现全部处于「披露＋登记＋裁定通道」闭环内（08 号件），符合契约「无新发现或全部处置」收敛语义。判例 24 例常驻 tests/test_api_adv_r1_contract.py。
