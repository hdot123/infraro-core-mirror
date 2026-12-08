# 例外表（P0 基线冻结）

> 与 01 章 §6 五步法步骤 2 的例外表口径一致；P4 §4 六卷逐件对平时的例外条目数须与本表一致。

| # | 例外部件 | 例外性质 | 证据锚 | 对平处置 |
|---|---|---|---|---|
| E-P0-01 | TD-20 `SYS-GITHUB-OPS`／`SYS-SCRIPTS` 两系统区 | **已删除**（2026-11-22 批2 两区删除，8→6 区，9 件改判入模块） | `docs/governance/gate-ledger.md:85`；`docs/specs/modules.toml:11-17` | 历史寄生区，非在跑；登记为历史件，不参与「件还在」三条件 |
| E-P0-02 | TD-14 hooks.json `linear-to-droid` 条目 | **休眠**（10-07 后零执行，B2-5 待删） | `~/.factory/webhook/hooks.json:3-4`（只读 id/execute-command）；`docs/governance/external-parts-registry.md:23,72` | 登记休眠，不下线（行为冻结）；主权与删除另案 |
| E-P0-03 | E4 账号1 CF 对账受阻 | **受阻待核**（裁定 #2 默认②：以登记册为据标待核） | `census-model-routing.md:118-153,155-158`；`census-completeness.md:193-205`；账号1 API 令牌 403 code 9109、Global API Key 字段为错误文本 | 册面 7 workers／exa.edu.kg zones／9 workers 总对平无法实证；不得写成已对平 |
| E-P0-04 | ET-11 exa.edu.kg 链 | **已退役**（2026-11-11 定谳：上游 CF Worker／转发域 2026-11-10 删除、投递 404；job 本体＋补偿过滤＋凭证引用全拆） | `docs/architecture.md:181,226,232-254`；`evidence/notify-leg-retirement-2026-11-11/scan-report.md` | 历史件；ET-02 Mac 注入腿仍在跑，退役的是上游链 |
| E-P0-05 | SYS-CF | **系统区，非模型路由件**：GitHub API 反代，为墙内 runner 提供代理 | `census-model-routing.md:35`、`census-model-routing.md:11-13`；`docs/architecture.md:11` | 按反代收录（MR-09）；不得充作模型路由证据 |
| E-P0-06 | E7 Mac trigger-droid 活副本 | **已漂移／仓为真源**（裁定 #6）：活副本 1448 行 vs 仓副本 1566 行；册面「零 diff」失实 | `docs/governance/external-parts-registry.md:24`；`webhook-scripts/sync-webhook-scripts.sh:2`；`census-completeness.md:132` | 登记更正，生产活副本重同步列另案；本阶段不写生产面 |

## JD-01 注记（裁定 #5）

JD-01 `.github/workflows/droid-task.yml:11-20` 的 Pre-flight (Inflight cap) defer 步在当前 `if` 约束下**不可达**（`:333-337` 钉 `linear-gateway`，Validate 步 `:142-145` 只放行 `github-frontdoor`）。裁定 #5＝保留＋更正指南口径（删除另案，裁前维持「在仓不可达」现态）。

**不可达 ≠ 无帽**：放行腿 `cmd_release` 仍统计在飞演化 PR 数＋预留，并按 `slots_available(count + reservation, max_n)` 决定放行张数（`src/infra_core/engine/inflight_cap.py:1535`、`:1580`）；满额时 `select_release_candidates` 在 `slots <= 0` 直接返回空表（`:703-704`）。即执行前 defer 门不可达、放行端准入门仍在跑。基线快照按此注记，不读成「当前无帽」。

## 扩展分母的口径例外

launchd 两个计数口径并存：全集 10 件（L1-L10，9 条 `com.factory.*`＋`com.busiji.factory-hooks-healthcheck`）与 failure-surface §九 7 件补件面（L3/L5-L8/L9/L10）。卷宗 `:19/:609` 的「九条／其余八件」属计数错误；本基线按纠偏口径取 7 并同时注明 10 件全集，详见 baseline-inventory.md §二。
