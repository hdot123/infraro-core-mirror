# 30 号件——M4 探针证据索引与可复算锚（全部主张的实证层）

探针证据包：`evidence/step5-api-unification/m4/` 15 件，探针树 main@dca6d4f（红绿成对、失败输出完整留痕；总账 00 号件、逐件索引 90 号件）。本件不复制内容，给索引＋反证可直接复算的锚。

## 1. 正向三面（VAL-M4-001，10/20/30 号件）

| 面 | 探针 | 结果 | 件 |
|---|---|---|---|
| CLI | `infra-cli scan --repo-root <repo> --report-only` | exit 0，JSON 报告出（code_hygiene_audit=failed＝预声明 300s 内部超时现象，非失败） | 10 |
| CLI 姿态 | `infra-cli --help` / `scan --help` | exit 0 ×2（argparse 零引擎加载；`audit` 子命令是占位返回 1，勿选） | 10 |
| 仓内 api 符号 import | `scripts/droid_review/publish_findings.py --help`（委托壳） | exit 0 | 10 |
| python -m 登记面 | heartbeat 隔离/仓根双帧＋governance owner 面 | heartbeat 仓根帧 exit 1＝正常告警语义（scanner disabled_manually→告警单 #861）；governance owner 面 exit 0 | 20 |
| 守卫面（ci.yml 同脚本） | `check_module_wall.py --full-repo`／`--changes`＋声明 | exit 0／exit 0＋NOTE 回显 | 30 |
| 对照表渲染面 | `gen-crosswalk-table.py verify`＋`selftest` | exit 0／exit 0 | 30 |

## 2. 负向四类红探针（VAL-M4-002，40-44 号件）

| 类 | 攻击构造 | 判词/结果 | 件 |
|---|---|---|---|
| N1 私有直连 | 未登记符号 `from infra_core.engine.extract_anchor import main` 注入登记脚本（M-HOOK 符号级专属面：extract_linkback_anchor/fetch_comments） | `non-whitelisted-direct-import` exit 1；登记符号 fetch_comments 同面 exit 0（对照：拦越权面不拦脚本） | 41 |
| N2 旧入口绕行 | prq 直调 `bash/sh scripts/pr_queue_controller.sh tick` → exit 127 ×2；workflow 实体 gh 只读（末次触发 2026-11-07、文件 d4a13ab 已删）；linkback monkeypatch 负控 → 第二副本不存在 | 全部失败或证明唯一活路径 | 42/43 |
| N3 未授权调用 | 非 owner（attacker-not-owner）改受保护路径 `src/infra_core/engine/inflight_cap.py`，包面＋action 分发副本双面 | exit 1 ×2 同判同码；owner 对照 exit 0；非保护路径非 owner 放行（路径感知设计如实记录） | 40 |
| N4 改登记自授权 | M-HOOK api 符号级条目自增 `"main"`＋同一变更集消费脚本加 import 行、**无声明行** | `mixed-registry-change` exit 1（self-authorize 判词）；同一变更集＋声明行 → exit 0（受控通道在场）〔勘误 2026-11-26T06:3xZ（M4S2-B1 残留收口，A-03 同批）：「受控通道在场」措辞撤回——声明行为意图声明/审计留痕非授权机制（70 号件 decl_buried 帧实证），且该判词未接 CI（NEW-2/R-19）；原文保留备考，终勘口径见 44 号件勘误段＋61 号件判读段。〕 | 44 |

方法学帧（首轮无效果帧：N1 错面/N1 整面放行/N4 TOML 破坏 ENV-ERROR/N4 纯登记面空转）归档 43 号件——探针自证「确实改了」纪律（library 陷阱 §9）。

## 3. 内外语义等价（VAL-M4-003，50-53 号件）

| 组 | 仓内侧 ⇄ 对外侧 | 受控输入 | 结果 | 件 |
|---|---|---|---|---|
| EQ-1 归属解析 | 共享单源 resolve＋resolve_delegating ⇄ 消费侧同契约六行重实现 | 5 控制路径 | 5/5 SAME＋delegating 降级面 M-CAP | 50 |
| EQ-2 governance 判定 | 包面 ⇄ action 字节孪生面 | 5 行判定表 | 5/5 退出码一致（1/0/0/1/1） | 51 |
| EQ-3 linkback | 引擎单源（委托壳同参） ⇄ extract_anchor.py CLI 面 | 真实 issue #779（gh 只读） | live SAME（INFRA-1724）；离线 3 例 CLI fail-closed＝gh 凭据沙盒帧，非等价反证 | 52 |
| EQ-3b inflight | 注册符号仓内调用 ⇄ droid-task.yml:810 载荷面（逐字 dedent 复现） | 4 组受控 env | 4/4 SAME | 53 |

## 4. 权限分离双向（VAL-M4-004，61 号件）

拦截面＝N4/N3 实调（上表）；受控升级链路 gh 只读五锚：engine-consumer-audit.yml 周审计 cron（`0 2 * * 1`）／镜像 releases v0.30.0→v0.34.0 五枚在册／消费 pin v0.28.0（memory，mirror release 2026-10-12 在册）／thin-caller 模板 pin 7fe49b0＋勿照抄注／宿主 engineConsumer 残留=0。

## 5. 可复算锚（反证验证用；实算值 2026-11-26T02:11Z @ f74447d）

| 锚 | 命令 | 期望 |
|---|---|---|
| 哈希 G1 | `shasum -a 256 src/infra_core/governance.py actions/governance-check/governance_check.py` | 两行同为 `a993352c…`（字节孪生） |
| 哈希 G2 | `shasum -a 256 scripts/module_resolution.py actions/droid-review-aggregate/module_resolution.py` | 两行同为 `dfc70165…` |
| 哈希 G3 | `shasum -a 256 src/infra_core/engine/droid_review/publish_findings.py actions/droid-review-aggregate/publish_findings.py` | 两行同为 `e1450db5…`（权威正本⇄action 孪生副本） |
| 委托壳 | `shasum -a 256 scripts/droid_review/publish_findings.py` | `c1f468b5…`（14 行转发壳，**不在**孪生对内）；`rg -n "publish_findings" scripts/droid_review/publish_findings.py` 可见委托 import |
| 守卫 | `.venv/bin/python scripts/check_module_wall.py --full-repo` | `files=1164 … violations=0` exit 0（f74447d 树口径） |
| 表 verify | `.venv/bin/python evidence/step4-api-wall/closeout/gen-crosswalk-table.py verify` | exit 0 逐字节一致 |
| 缝计数 | `rg -c '^\[\[direct_connection\]\]' docs/specs/module-capabilities.toml` | `11`（勘误 2026-11-26 A-0-1：原误记 13，未锚定 grep 数入了 ：108/:966 注释字面；锚定 `^` 实测 11） |
| 孪生登记 | `rg -n 'path_a|path_b' .evolution/mirrors.toml` | 6 对（publish/module_resolution/branch_cleanup×3/governance） |
| 委托单源 | `rg -n 'def extract_linkback_anchor' src/infra_core/engine/evolution_utils.py` | `:501` 唯一定义 |
