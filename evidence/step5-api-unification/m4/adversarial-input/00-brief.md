# 00 号件——M4 双模型独立反证 · 反证输入材料包（VAL-M4-005）

- date: 2026-11-26T02:11:09Z（`date -u` 直取）
- 探针树：**main@f74447d**（分支 step5-m4-probes-positive-negative，PR #862 OPEN——M4 探针批 tip；M3 四 PR #853-#860 已全合并，故本树＝集成终态＋15 件 M4 探针证据）
- feature：m4-dual-model-adversarial｜worker session 3d345dbd-572e-4636-b7c5-1f2999606ae9
- 角色：本目录＝反证**输入**材料包（auditor/adjudicator 的事实底稿＋攻击指令面）。两份反证**输出**报告落 `evidence/step5-api-unification/m4/` 本级（70 号件规定文件名与结构），处置记录互引。

## 1. 材料包清单与用途

| 件 | 内容 | 供谁用 |
|---|---|---|
| 10 | 六列对照表快照（generate 后快照＋verify exit 0 证据＋已知边界） | 双方——「统一」主张的机械真源 |
| 20 | M1-M3 全部裁定/迁移/退役记录索引（含 mirrors/缝终态计数） | 双方——「收敛/适配/退役」主张的裁定链 |
| 30 | M4 探针证据索引（正四负四 EQ 四组权限分离，15 件）＋六组可直接复算锚 | 双方——全部主张的实证层 |
| 40 | 已知剩余风险候选清单（22 项；勘误 2026-11-26 NEW-5：原误记 12 项，各节合计实为 22） | 双方——反证攻击面候选＋处置基线 |
| 50 | 攻击指令面：四类形态×三步攻击法＋成立/不成立判据＋裁定规则 | 双方——必须执行的最低攻击集 |
| 60 | 独立验证协议：只读纪律、复算命令表、留痕要求 | 双方——独立性保证 |
| 70 | 报告交付规范：文件名/结构/互引键 | 双方——落位格式 |

## 2. 反证攻击主攻四类形态（mission 指定，50 号件展开）

1. **两份登记冒充统一**——同一能力契约登记两处（或表⇄TOML 漂移），制造双真源假象。
2. **复制实现冒充适配**——复制实现不被识别为第二实现真源，绕开 mirrors.toml＋等价锁的合法适配双件套。
3. **内部绕授权**——「内部可信」路径绕 governance owner/受保护路径判定或 wall-registry-change 声明通道。
4. **旧入口仍可用**——已退役入口（prq 死腿、旧 pin 示例、linkback 手写体）存在存活调用面。

## 3. 底稿事实速览（防幻觉卡；逐条出处见对应件）

- 登记真源两 TOML：`docs/specs/modules.toml`（16 模块＋6 共享区）＋ `docs/specs/module-capabilities.toml`（schema v5；direct_connection **11** 缝；pending_exceptions mpub 已销账）。
- mirrors.toml **6 对**字节孪生（publish_findings／module_resolution／branch_cleanup 三件／governance），guard_test 指向真实测试 ID。
- 哈希锚（2026-11-26T02:11Z 实算，f74447d 树）：governance 对 `a993352c…`＝；module_resolution 对 `dfc70165…`＝；publish_findings 权威正本 `src/infra_core/engine/droid_review/publish_findings.py` `e1450db5…`＝action 副本。**注意**：`scripts/droid_review/publish_findings.py`（`c1f468b5…`）是 14 行转发壳，不在孪生对内——三层结构（权威正本/action 孪生副本/转发壳）勿混。
- 对照表：`evidence/step4-api-wall/closeout/11-crosswalk-table.md`，六列由生成器机械渲染；verify（本树）exit 0 逐字节一致；selftest 六族坏 fixture 全 CAUGHT（`60-independent-verification-log.md` 复算记录）。
- 守卫终态（f74447d 纯树）：`files=1164 refs_scanned=450 resolved(module=216 syszone=948 unresolved=0) violations=0` exit 0（较 dca6d4f 的 1149/933 ＋15＝本分支新增 15 件 m4 证据文件，trap-11.3 差集形态）；**加本材料包 8 件后分支树为 files=1172/syszone=956 同零违规**——auditor 复算 R4 按 60 号件双口径。
- 契约测试基线：305 passed（dca6d4f 实跑，m4-probe-notes）。
- 探针证据包：`evidence/step5-api-unification/m4/` 15 件（00/10/20/30/40/41/42/43/44/50/51/52/53/61/90），红探针失败输出完整留痕。

## 4. 与处置记录的互引键（70 号件详规）

- 报告→材料：引用本包件号（如 `adversarial-input/30 §2`）＋复算命令。
- 处置→报告：`evidence/step5-api-unification/m4/` 本级处置记录逐条引报告 attack ID（A-xx／OP-xx）。
- 成立攻击 → 修复（走受控链）或登记剩余风险（40 号件清单增行或新条目），禁止「发现未处置」。
