# VAL-P8-M1 · slot-release kind 断链修复（linear-gateway → github-frontdoor）

**病单**：M1 slot-release 与执行器 kind 白名单实证断链——`inflight_cap.py:876` 写死
dispatch payload `kind=linear-gateway`；执行器 Validate 只收 `github-frontdoor`。
任一 PR 关闭触发的 slot-release 派发必被自家执行器红灯拒收；有 pending 进化卡时
卡永不启动，且每次关 PR 制造红 run。

**修法**：`src/infra_core/engine/inflight_cap.py::build_droid_task_payload` 重铸 payload
为 §3.3 前门形：

| 字段 | 旧值（断链） | 新值 |
|---|---|---|
| kind | `linear-gateway` | `github-frontdoor`（逐字命中白名单） |
| role | （无） | `developer`（执行器纵深校验必带） |
| source | 字符串 `"inflight-slot-release"` | §3.3 source 块（type=inflight-slot-release，issue 字段为 null——铸单无 Source Issue） |
| context | identifier/team_key/title + 老链 action/type 字段 | identifier/team_key/title（并发组区分键供给） |
| linear | （无） | `{issue_id: null}`（§3.3 对齐） |
| prompt_hint | （无） | 卡标题 + identifier + 「无 Source Issue，跳过交活 1/7 两项」指令 |

**链恢复推演**：scanner 铸 backlog Issue（evolution-found）→ PR 关闭触发 slot-release
→ `inflight_cap release --dispatch` 经 `dispatch_droid_task` 铸 `github-frontdoor` 单
→ 执行器白名单放行 → droid 按 developer 帽子开工（task_id=`slot-release-INFRA-N`
落分支名与 PR 描述）→ 卡启动。旧形态同一时序在 Validate 步 ::error 红拒（卡永不
启动 + 红 run 噪音）。

**测试锚**（TDD 先红后绿）：
- `tests/test_inflight_cap_gate.py::TestSelectReleaseCandidates::test_payload_shape_and_deterministic_task_id`
  （kind=github-frontdoor + role=developer + source.type）
- `tests/test_inflight_cap_gate.py::TestFrontdoorPayloadContract::test_slot_release_payload_kind_is_frontdoor_whitelist_paired`
  （契约测试锁 kind 值与执行器白名单一致——双读铸单侧真值 + Validate 白名单字面）
- `tests/test_inflight_cap_gate.py::TestFrontdoorPayloadContract::test_slot_release_payload_rejected_by_no_whitelist_regression`
  （老 kind 不再被铸造方产出——发射面真值锁）
- 旧断言 `test_slot_release_payload_kind_unchanged`（钉 linear-gateway 的病单形态）
  被上述断言取代删除。

**既有消费面复核**：
- `dispatch_droid_task` 两处调用（主 release 腿 :1560 附近 + N=0 rollback 共享腿
  :1670 附近）签名不变，payload 真值变化自动生效。
- 契约顺序锁（r16 label-first / dispatch-after-label，12 tests）全绿——铸单顺序面
  零触碰。
- 执行器 Gate A / inflight 帽闸 step 条件钉 linear-gateway（字节冻结死条件，本批
  零触碰）：前门形单天然不进闸（if 不命中），与本仓刀0.6 后前门单行为一致。

**验证记录**（2026-11-07，本机）：
- `pytest tests/test_inflight_cap_gate.py -q --no-cov` → 148 passed
- `ruff check src/infra_core/engine/inflight_cap.py` → clean；`ruff format --check` → clean
