# VAL-CI-002 合法不适用（skipping）机器可判定原因清单

取证口径：#826/#827/#830 三 PR 终态 checks 快照（07 号件附录 A/B/C）中全部 skipping 项，逐项给出事件语境 if 锚（机器判定条件，非散文宣称）。

| skipping check | 机器可判定原因（workflow if 锚） | 本 mission 语境判定 |
|---|---|---|
| Coverage Audit (threshold 45%) | qa.yml:91 `if: github.event_name == 'schedule' \|\| github.event_name == 'workflow_dispatch'`（nightly-only，PR 腿最重 job 显式跳过） | 合法：PR 事件，条件为假 |
| Full Regression (Nightly only) | qa.yml:268 同款 schedule/dispatch 门 | 合法：同上 |
| quota-sweep | droid 语境 job（repository_dispatch/droid-task 触发链限定） | 合法：PR 事件无 dispatch 语境 |
| Execute droid task | droid-task.yml:41 repository_dispatch 限定 | 合法：无 dispatch |
| P7 · fallback tick / absence-sentinel / R2 · infra failure rerun / cancel-on-ci-fail / A2 · wr-frame | 各自触发语境限定（fail 帧/tick/dispatch 语境），PR 全绿帧下条件为假 | 合法：语境不存在 |
| Board sync & PR pipeline | pass（非 skip，列此澄清）— 直合腿 ruleset 投影门检由合并链自动承载 | — |

**关键执法面零跳过核验**：guards/ci-ok/quality-gate/substrate-gate-suite 四合入必经 check 在三 PR 终态**全 pass、零 skipping、零 if 门软化**（guards job 两腿门＝push∨same-source，PR 腿放行；wall guard 步零 step-if 零 continue-on-error——tests/test_module_wall_ci_wiring.py 7 判例常驻锁定，F5 收口后含 ‖| true exit-code 软化面）。

**本 mission 未闭合缺口不进 CI 消费面**：全部 12 条 uncovered 形态（10 号件 B 节）为守卫静态扫描原语边界，与 CI 必经 check 的跳过语义正交；CI 链上零「借事件语境跳过执法」案例。
