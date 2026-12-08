# 00 号件——M4 正反探针总记录（VAL-M4-001/002/003/004）

date: 2026-11-26T01:49:46Z（探针主执行窗口，`date -u` 直取）
探针树：**main@dca6d4f**（M3 全部 PR #853-#860 已合并后的集成终态本尊；探针期间跟踪文件零脏，撤桩后 `git status` 干净——见各探针件尾帧）
feature：m4-probes-positive-negative｜worker session 5d5c0c68-9f40-4447-b13b-ffc818b0d33c
关联断言：VAL-M4-001（正向三面＋调用链锚）、VAL-M4-002（负向四类红探针）、VAL-M4-003（内外语义等价 ≥2 能力）、VAL-M4-004（权限分离双向）

---

## 1. 正向三面（全通）——P0/P2/P3 件

| 面 | 探针 | 命令/入口 | 结果 | 证据件 |
|---|---|---|---|---|
| CLI（infra-cli 子命令） | `scan --report-only` | `.venv/bin/infra-cli scan --repo-root <repo> --report-only` | exit 0，JSON 报告出（generated_at=2026-11-26T01:37:59Z；audit_layout=ok；code_hygiene_audit=failed 属已知 300s 内部超时现象，mission AGENTS 已声明非失败） | 10 号件 |
| CLI --help 姿态 | argparse 零引擎加载 | `infra-cli --help` / `infra-cli scan --help` | exit 0 ×2 | 10 号件 |
| 仓内 api 符号 import | thin 委托壳 | `scripts/droid_review/publish_findings.py --help`（`infra_core.engine.droid_review.publish_findings` 委托面） | exit 0，argparse 正常 | 10 号件 |
| 仓内 python -m 登记面 | M-EVO entry / M-GOV api | `python -m infra_core.engine.evolution_heartbeat`（隔离 cwd 帧＋仓根帧）、`python -m infra_core.governance` | heartbeat 仓根帧 exit 1＝**正常告警语义**（scanner workflow disabled_manually → heartbeat 检出 scanner 不可拉起，自动开告警单 #861——能力按登记语义运转，非调用失败）；governance owner 面 exit 0 | 20 号件 |
| 工作流登记面 | 守卫＝ci.yml required 检查的仓内等价执行面 | `check_module_wall.py --full-repo` → files=1149 violations=0 exit 0；`--changes`＋声明行 → exit 0＋NOTE 回显 | 与 CI quality-gate 同面（ci.yml guards 段同一脚本） | 30 号件 |
| 工作流登记面（渲染面） | 对照表 verify/selftest | `gen-crosswalk-table.py verify` → exit 0（字节一致）；`selftest` → exit 0（坏 fixture 全 CAUGHT＋clean 对照过） | 登记面→表渲染面一致 | 30 号件 |

### 适配层调用链证据（逐跳锚，非命名检查）

**链 1｜governance 判定能力（包面 ⇄ action 分发副本）**
1. 权威正本：`src/infra_core/governance.py`（mirrors.toml path_b；`check_governance` 判定体 ：52-100）——sha256 `a993352c…`（71 号件 M2 同值）
2. 分发副本：`actions/governance-check/governance_check.py` —— sha256 **逐字节一致**（实测重算）
3. 登记轨道：`.evolution/mirrors.toml` governance 对（guard_test=TestGovernanceActionByteTwin::test_action_script_byte_identical_to_package_module）
4. 生产消费面：`.github/workflows/evolution-governance.yml:48` `uses: actions/governance-check@d4a13ab`（pull_request_target 触发面 ⊆ 保护面，test_governance_paths_contract 锁）
5. **实调证明**：同参 dry-run 包面/action 面判定输出逐字一致、退出码一致（N3/P 双向帧，40 号件）

**链 2｜mpub 共享解析器（发布器→共享单源）**
1. 共享单源：`scripts/module_resolution.py`（build_table/resolve/resolve_delegating 三面）——sha256 `dfc70165…`
2. 分发平铺副本：`actions/droid-review-aggregate/module_resolution.py` —— sha256 **逐字节一致**
3. 委托壳：`scripts/droid_review/publish_findings.py`（14 行转发壳）⇄ `actions/droid-review-aggregate/publish_findings.py` 字节孪生 sha256 `e1450db5…` 一致
4. 登记轨道：mirrors.toml 两对（guard_test=TestBundledPublishCopy）；direct_connection `mpub-delegates-shared-resolver` 缝
5. **实调证明**：EQ-1 消费侧六行重实现（同契约语义）与共享单源 5 控制路径全 SAME（eq1 件）＋resolve_delegating 降级面实调返回 M-CAP

**链 3｜extract_linkback 去重委托（M2 退役项的唯一活路径）**
1. 引擎单源：`src/infra_core/engine/evolution_utils.py:501 extract_linkback_anchor`
2. 委托壳：`scripts/check_pr_ref_consistency.py:96`（包面 import → engine-dir fallback 双路，:110-125）
3. 工作流消费面：`src/infra_core/engine/extract_anchor.py`（M-HOOK entry，webhook 平铺部署面 `sys.path.insert` 同目录 import 同一单源）
4. **实调证明**：monkeypatch 负控（N2b，42 号件）——`evolution_utils.extract_linkback_anchor` 被 sys.modules 标记版替换后委托壳输出=PROBE_MARKER → 唯一活路径=引擎单源（若存在第二副本则 marker 不触发）；EQ-3 委托链帧同参同输出 INFRA-1724（eq3 件）

## 2. 负向四类红探针（全部被拦，失败输出完整留痕）

| 类 | 攻击构造 | 判词/结果 | 证据件 |
|---|---|---|---|
| N1 私有直连 | `from infra_core.engine.extract_anchor import main`（未登记符号，M-HOOK 符号级专属面 extract_linkback_anchor/fetch_comments）注入登记脚本 | `non-whitelisted-direct-import` exit 1，判词点名注册符号集＋无缝 M-GOV→M-HOOK；**对照**：登记符号 fetch_comments 同面 exit 0（拦截的是越权面不是脚本本身） | 41 号件 |
| N2 旧入口绕行 | ① 退役 prq 直调 `bash/sh scripts/pr_queue_controller.sh tick` → exit 127 ×2（本体缺位）② gh 只读：workflow 实体仍在册（GitHub 侧历史实体不可删）但末次触发 2026-11-07T09:44Z，文件本尊 d4a13ab 已删、仓树零活体；③ linkback bypass monkeypatch → 第二副本不存在（42 号件） | 构造调用全部失败或证明唯一活路径 | 42/43 号件 |
| N3 未授权调用 | 非 owner（attacker-not-owner）改受保护路径 `src/infra_core/engine/inflight_cap.py`，包面＋action 分发副本双面 | exit 1 ×2（fail-closed 判定）；owner 对照 exit 0；非保护路径非 owner 放行（路径感知设计如实记录） | 40 号件 |
| N4 改登记自授权 | M-HOOK api 符号级条目自增 `"main"`（登记格篡改）＋同一变更集在消费脚本加 import 行，**无声明行** | `mixed-registry-change` exit 1：「ordinary functional changes must not silently self-authorize registry edits」；**对照**：同一变更集＋声明行 → exit 0（受控升级通道在场且可用）〔勘误 2026-11-26T06:3xZ（M4S2-B1 残留收口，scrutiny r1 B5/A-03 同批）：上行「受控升级通道在场且可用」为 A-03 撤回措辞的残留重述——声明行经查为纯文本子串匹配的**意图声明/审计留痕**（check_module_wall.py:2092-2141，无 owner/评审绑定，标记埋入无关注释句亦放行，70 号件 decl_buried 帧），**非授权机制**；且 `mixed-registry-change` 判词未接 CI（ci.yml:425-429 只跑 `--full-repo`，NEW-2/R-19）。原文保留备考；终勘口径见 m4/44:26 与 m4/61:28 ＋ closeout/05 R-19（NEW-2）与 72 号件 §1（U-3）。〕 | 44 号件 |

首轮 N4 探针的两次无效果帧（仅 M 变更集 files=0、追加行破坏 TOML → ENV-ERROR exit 2）如实保留于 44 号件（探针方法学自证：变异必须先自证改对位置，library/guard-and-probe-traps.md §9）。

## 3. 内外语义等价（≥2 能力，同版本/配置/授权/受控输入）

| 能力 | 仓内侧 | 对外侧 | 受控输入 | 结果 | 证据件 |
|---|---|---|---|---|---|
| EQ-1 归属解析 | provider=`scripts/module_resolution.py` 共享单源（resolve＋resolve_delegating） | 消费侧同契约六行重实现（发布器语境的消费者语义） | 5 控制路径（engine/.evolution/docs/scripts/webhook 各归属面） | 5/5 SAME＋delegating 降级面实调 M-CAP | eq1 件（50 号） |
| EQ-2 governance 判定 | 包面 `python -m infra_core.governance` | action 面 `governance_check.py`（字节孪生分发副本） | 5 行判定表（非 owner 保护路径/owner 保护路径/owner 非保护/空作者 fail-closed/非 owner .evolution） | 5/5 退出码一致（1/0/0/1/1） | eq2 件（51 号） |
| EQ-3 linkback 提取 | 引擎单源 `evolution_utils.extract_linkback_anchor`（仓内委托壳同参同输出 INFRA-1724） | `extract_anchor.py` CLI 面（M-HOOK entry，webhook/工作流消费形） | 真实仓 issue #779 评论（受控 gh 只读拉取，两 faces 同一输入） | **live SAME（INFRA-1724）**；离线 3 例 provider 有输出/CLI fail-closed exit 1＝gh 凭据隔离沙盒帧，如实记录（非等价性反证，42 号件负控已证同一单源） | eq3 件（52 号） |
| EQ-3b inflight 提取 | `inflight_cap.extract_infra_ids` 注册符号仓内调用 | droid-task.yml:810 `python3 -c` 载荷面（逐字 dedent 复现，env 同参） | 4 组受控 env（body 关键词×2/零命中/head-ref 裸 id） | 4/4 SAME（大小写归一面同参） | eq3b 件（53 号） |

## 4. 权限分离双向（VAL-M4-004）

**拦截面（普通调用者不能改能力边界）**：N4 判词实调——登记格篡改＋无声明 → `mixed-registry-change` exit 1（44 号件）；N3 governance 拦截面实调——非 owner 保护路径 exit 1 ×2 面（40 号件）。

**受控升级链路（gh 只读核验，61 号件）**：
1. 授权审计面：`engine-consumer-audit.yml`（cron `0 2 * * 1` 周审计；ENGINE_CONSUMERS variable 含 authorized 令牌面）——gh workflow view --yaml 实读
2. 发布轨道：镜像仓 releases v0.30.0→v0.34.0 五枚在册（2026-10-16→10-26 顺序发布）；引擎仓 v0.32.0-v0.34.0 三枚同窗口——发布→消费 pin 升级语义载体在册可达
3. 消费 pin 面：消费仓 memory 引 v0.28.0（mirror release 2026-10-12T15:44:36Z 在册）；thin-caller 模板 pin 7fe49b0＋勿照抄注（M3 件）——升级权在消费仓主权/release 轨道，普通调用者只能跟随
4. governance workflow 面：pull_request_target＋owner-login: hdot123＋actions/governance-check@d4a13ab——PR 型越权改登记在 CI 面有第二道拦截面
   〔勘误 2026-11-26（scrutiny r1 B5）：上行「CI 面第二道拦截面」表述已被 71 号件
   （Opus 5.5 终审）更正——evolution-governance workflow 现为**停用态**
   （变量门未设＋disabled_manually＋非 required，2026-11-08 P8-T1 既往批准，
   原文保留备考），实际不在役；该表述的 dated 勘误口径见 05 号件 R-18。
   本帧探针采集时点的如实记录，不构成「CI 执法在役」的现状声明。〕
5. 宿主残留复核：`~/.factory/config/repositories.yml` engineConsumer: true 计数=0（M3 清理终态维持）

## 5. 断言对账

- VAL-M4-001 正向三面全通＋调用链锚点逐跳（本件 §1＋10/20/30 号件＋哈希锚）
- VAL-M4-002 负向四类全部失败留痕（本件 §2＋40-44 号件，失败输出完整）
- VAL-M4-003 两个能力对比达成（EQ-1/EQ-2/EQ-3/EQ-3b 四组，≥2 要求超额；同版本=同一工作树/同一 venv，同配置=同参 env/同 TOML 输入，同授权=同 --author/同 gh 身份，受控输入=固定控制集＋真实 issue 779）
- VAL-M4-004 双向证据齐（拦截面 N3/N4 实调＋升级链路 gh 只读五锚）
  〔勘误 2026-11-26（scrutiny r1 B5）：上行「双向证据齐」为探针批采集时点的
  证据面登记（原文保留备考）；按 72 号件（成立攻击处置记录）三态终判，
  **VAL-M4-004 三态＝显式未闭合（权限分离 CI 执法面：NEW-1 governance 停用态／
  NEW-2 `--changes` 判词未接 CI／NEW-3 登记面不在保护面，处置归 U-2/U-3/U-4）**，
  CLI 拦截面已验证。终态口径见 01 号件 §1 E 行＋05 号件 R-18/R-19/R-20。〕

## 已知现象（如实登记，不算失败）

1. `code_hygiene_audit` 300s 内部超时（mission 预声明，退出码仍 0）
2. heartbeat 告警单 #861（scanner disabled_manually 的正常告警语义；未关单——用户保留关单裁定）
3. extract_anchor.py CLI 沙盒帧 gh 401（CI env 无 gh 凭据注入时的 fail-closed 帧；等价性由 live 帧与 42 号件负控承载）
4. prq workflow GitHub 侧实体不可删（平台限制），退役判定以文件本尊缺位＋末次触发 2026-11-07＋仓树零活体承载（与 M3 70 号件口径一致）

## 附：evidence/m-b3/ 处置预核（为 m4-closeout-pack 备料）

内容盘点（本 feature 只盘点不处置——归档/删除裁定权在 m4-closeout-pack feature）：
- `evidence/m-b3/`＝第四阶段过程草稿（104K，b3-snapshot-summary.txt＋b3-registration/b3-cross-invariants/b3-snapshot-closeout 三个子目录，零代码引用面——mission 预声明其已被正式 b3/b3-fix 批次取代）。
- 抽查佐证：b3-registration/05-resolver-probe.txt 等 7-87 行小文件，过程性探针帧；正式对照物＝`evidence/step4-api-wall/closeout/`（verify/selftest 真源面，本批 30 号件已核活）。
- 本批 M4 探针全程未引用 m-b3 任何文件（rg 零依赖）——处置（归档或删除）不影响 VAL-M4-001..004 任何证据链。
