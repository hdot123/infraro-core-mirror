# F4 对抗复核 r1 输入案卷（模型 A：sonnet-auditor）

- 复核时点：2026-11-23；审计基线＝origin/main `041181f`（#832 后，本地 HEAD 与 origin/main diff=0）。
- 复核立场：独立于施工——不信任施工 handoff/evidence 自述，一切以探针实测＋登记文件现态为准。

## 复核对象（三批覆盖矩阵产出）

| 批 | 合入 | 面 |
|---|---|---|
| B1 | PR #826 | 符号级 import 面墙（schema v3 api 双形态＋--impact） |
| B2 | PR #827 | 事件/制品/状态/uses 契约面（schema v4 协作五键＋四新判词） |
| B3 | PR #830＋#831/#832 收拢 | SYS-DOCS 收窄＋9 缝复审＋共享解析器＋混合变更守卫 |

- 施工自述留证：evidence/step4-api-wall/{b1,b2,b3,b3-fix}/（仅作索引；结论须独立实测）。
- 登记真源：docs/specs/modules.toml（475 行）＋docs/specs/module-capabilities.toml（775 行，schema v4）。
- 守卫本体：scripts/check_module_wall.py（2216 行，stdlib-only）。

## 三维攻防定义（VAL-ADV-001）

1. **误报**（合法调用被误拦）：抽查合法调用面——既有 12 条登记边＋9 条 direct_connection 缝的调用点抽样 ≥10 处，实测守卫 full-repo / references 全绿。
2. **漏报**（未登记通道仍绿）：自行构造未登记通道探针（新事件名／新状态读／新符号 import／新 artifact pattern／新本地 uses），实测守卫必红；另找「登记了但执法器消费不到」的死登记。
3. **过强结论**（宣称覆盖＞实际）：对照施工留证的覆盖宣称 vs 实际执法面，逐条标「已执法/仅登记/未覆盖」。

## 必读输入

- mission 验证契约：~/.factory/missions/8c1ea1ad-78e2-406d-ad91-ff8c93267ada/validation-contract.md（VAL-ADV-001 及 B1/B2/B3 各 Area）。
- mission 架构：~/.factory/missions/8c1ea1ad-78e2-406d-ad91-ff8c93267ada/architecture.md。
- 覆盖矩阵成文：evidence/step4-api-wall/b1/07-probe-matrix-record.md＋b2/07-probe-matrix-record.md＋b3/00-index.md＋b3/08-seam-review-record.md。

## orchestrator 预置发现（m1 user-testing r1 抓获——r1 必须独立复核并 fix PR 处置）

①**活体假绿已演示**：`from X import (  # 注释` 开括号行内注释形态使 py_import_names 返回空（未登记符号既不拦也不授权）。真树现存两处：
- src/infra_core/engine/evolution_scanner.py:31 `from evolution_heartbeat import (  # noqa: E402`
- src/infra_core/engine/evolution_scanner.py:51 `from inflight_cap import (  # noqa: E402`

施工方自述「当前良性」（两处符号均已登记）。复核要求：独立演示该形态的漏报（未登记符号注入该形态→守卫仍绿＝假绿），并评估修法（块拼接覆盖该形态或 fail-closed 拒绝宽化）＋常驻判例。处置走 fix PR。
②**顺手项**：scripts/check_module_wall.py:929-930 过时注释（「本地 uses 恒绿不执法」与实际 _local_uses_violations 判词执法矛盾）随同批更正。

## 实测工具（全部只读，不写树）

- 守卫 CLI：`python3 scripts/check_module_wall.py --full-repo` / `--references <file>` / `--changes <file>` / `--impact <模块>`（当前基线：exit 0 violations=0 files=989 module=216 syszone=773 unresolved=0）。
- 符号捕获单元：`import sys; sys.path.insert(0,'scripts'); from check_module_wall import py_import_names`。
- 契约套：services.yaml commands.test_mission（310 passed 基线）。
- 预置发现①已由 orchestrator 预复现：py_import_names 对 scanner.py:31/51 两形态返回 []（空产出，零捕获零授权）。
