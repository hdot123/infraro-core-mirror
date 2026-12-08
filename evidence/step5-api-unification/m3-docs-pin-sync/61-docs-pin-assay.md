# 61 · docs-pin-sync 裁定记录（m3-docs-pin-sync · VAL-M3-003 · 2026-11-25）

## 论断

活跃文档/模板/示例存在三处旧 pin 口径，构成 AI 照抄诱导源；历史取证档的旧表述
按「保留＋标注退役」处置。真源口径：最新已发 release tag = v0.34.0
（engine＋mirror 两侧 `git ls-remote --tags` 实测一致，见 60 号件附录）。

## 证据（file:line 级，修复前帧）

| 面 | 位置 | 旧口径 | 判定 |
|---|---|---|---|
| 入口文档版本 pin | `README.md:48,50` | `@v0.19.0`（称「当前已发布 tag」） | 漂移诱导：真源 v0.34.0 |
| onboarding workflow 示例 | `consumer-onboarding.md:129` | `evolution-scan.yml@v0.18.4` | 旧 pin 示例（照抄诱导源） |
| onboarding pyproject 示例 | `consumer-onboarding.md:138` | `infra-core @ git+…@v0.18.4` | 旧 pin＋旧分发名（2026-09-30 起正名 infraro-core，provenance 断言按新名 fast-fail 旧名） |
| thin-caller 模板 ×2 | `evolution-{scan,heartbeat}.thin-caller.yml:25/23` | pin `7fe49b0`，注释称「main tip #705…最严口径」 | pin 本体合法（内容等价双帧守卫），注释诱导「取 main tip」口径＋无勿照抄声明 |
| 历史档漂移登记 | `source-of-truth.md` §4.1／§6、`consumer-reconnect-plan.md` §7/§9 | 称 branch-cleanup 模板 pin 漂移「只登记不修／独立立项」 | 已过时事实（2026-10-27 #484 重锚 c1839f2f＋模板面入双帧守卫）——历史档只标注不篡改 |
| 历史取证档 | `evidence/**`、`fullstack-test-plan.md` §8 系列 | 大量 v0.18.4/v0.19.0 表述 | 保留不动：fullstack-test-plan 为 v0.20.0 时代执行计划（T1-14 探针承重锚在板契约 `scripts/livetruth_probes.py::_DOC_NEEDLES`），evidence 为 append-only 取证面（SYS-EVIDENCE） |

模板 pin 现值核验：`git diff --stat 7fe49b0..origin/main -- <两 reusable workflow>` 为空
（零漂移）；双帧等价由 `tests/test_uses_sha_pinning_contract.py`（G-1/G-3）持续执法。
main tip 实测 `5e5ae87`（#855 尚 OPEN，pin 仍与 tip 等价——注释改口径后不再锚 commit
号，消除随 tip 前移的再次漂移源）。

## 裁定

1. **活跃面同步**：README pin → `v0.34.0`（附自动 bump 口径）；onboarding 两示例改
   `<release-tag>` 占位符（强制读者核对实际 release，杜绝照抄）＋分发名正名；
   模板注释改「内容等价快照基线锚＋勿照抄＋消费仓主权」。
2. **诱导清除判据**：`docs/onboarding/` 活跃接入面（指南＋模板）`rg v0.18.4|v0.19.0`
   零命中；`fullstack-test-plan.md` 的 v0.20.0 时代表述不属「示范旧入口」——其为
   探针承重历史档，不诱导照抄（非复制模板面），保留。
3. **历史档标注**：`source-of-truth.md`（§4.1 退役注＋§6 复核命令退役注）与
   `consumer-reconnect-plan.md`（§7 表行＋§9 边界行内注）追加 dated 退役注，
   正文零删改（diff 只加标注）。
4. **登记同步**：两 TOML 声明行追加本批变更集；M-EVO.external 三行改终态口径；
   M-EVO/M-REL probe_notes 台账项销账（台账闭环：pin 漂移三项已处置）。

## 落地

- 编辑：`README.md`（pin 一处）、`docs/onboarding/consumer-onboarding.md`（两示例＋占位符注）、
  `docs/onboarding/templates/evolution-{scan,heartbeat}.thin-caller.yml`（注释口径）、
  `docs/governance/source-of-truth.md`、`docs/governance/consumer-reconnect-plan.md`（标注）、
  `docs/specs/module-capabilities.toml`、`docs/specs/modules.toml`（登记）、
  `tests/test_documentation_contract.py`（新增 `TestActiveDocPinSync` 3 例回归锁）。
- 验证：`TestActiveDocPinSync` 绿（正负双向，负探针见 62 号件）；
  `rg v0.18.4|v0.19.0 docs/onboarding/` 零命中（60 号件）。
- 本批零计数移动（缝/登记/模块/对计数均不变）；两 TOML 走声明通道（63 号件双向探针）。
- M-GOV/M-EVO/M-SPEC 封存面内容变更 → 按 hardening-verify 纪律在批终提交上重算活锚
  （services.yaml hardening-verify 命令口径，显式 step3 输出目录）。
