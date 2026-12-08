# VAL-P8-M2 · dispatch 铸造口收窄（cast-stamp 前门校验）

**病单**：M2 执行器不校验 dispatch 是否真经前门——Validate 只验 kind/task_id/repo
非空 + kind 白名单。任何持 dispatch-capable token 者可绕过前门六道闸直接铸
`github-frontdoor` 单，执行器以 --auto high 干活。身份链强度＝最弱的一把可派发
token。

**修法（payload 签名路线——与前门六道闸兼容性推演留证，见 AGENTS.md 红线）**：

**协议**：cast-stamp = HMAC-SHA256(key = DISPATCH_TOKEN 值, msg = payload 规范形
JSON `json.dumps(sort_keys=True, separators=(',',':'))`)。payload 携带
`cast_stamp` 字段；验签时该键从规范形剔除后重算比对（`hmac.compare_digest`）。

**两侧实装**：
1. **铸单侧**：
   - 前门：droid-frontdoor.yml Prepare 步尾计算 stamp（`FRONTDOOR_CAST_KEY` env 注入
     `secrets.DISPATCH_TOKEN`，python heredoc 计算）后写回 payload。
   - 空位放行：`inflight_cap.dispatch_droid_task` 发送前注入
     `client_payload.cast_stamp`（key 取 `os.environ["DISPATCH_TOKEN"]`）。
     新增 `cast_stamp()` 纯函数。
     〔勘误 2026-11-08，scrutiny r1〕本条原文「与既有 GH_TOKEN 同源面，
     slot-release 步 env 已注入」不实——原 Release 步 env 只注入
     GH_TOKEN，无 DISPATCH_TOKEN 键，铸造侧拿空 key（详见文末修复记录）。
2. **验签侧**：droid-task.yml Validate 步（白名单之后、role 校验之前）新增 python
   heredoc 验签块（droid-task.yml:120-165）——从 `GITHUB_EVENT_PATH` 事件文件重读
   payload（VAL-PILOT-008 注入面纪律：run 体内联 `${{ }}` payload 表达式零新增，
   密钥经 `P_CAST_KEY` env 注入），缺 stamp / 键缺失 / HMAC 不匹配 三态全
   `::error::` + exit 1 fail-closed。

**为什么收窄成立**：HMAC 密钥 = DISPATCH_TOKEN 值。「最弱可派发 token」若无
DISPATCH_TOKEN 同值则算不出合法 stamp（直铸被拒）；若有同值，它本身就是
DISPATCH_TOKEN 持有者=前门铸单权的同位格——身份链强度从「任意 dispatch token」
收敛到「DISPATCH_TOKEN 一把」。GitHub repository_dispatch 事件模型下 payload 由
POST body 定义（不可伪造他人字段），stamp 是唯一不落 payload 操纵面的授权锚。

**绕前门直铸被拒——推演+实测双层**：
- 实测（共享夹具 `tests/cast_stamp_helpers.py` 把执行器验签块**原样执行**，与
  GitHub run 同一逻辑）：
  - 无 stamp → `::error::cast-stamp: missing cast_stamp` 拒（test_missing_stamp_rejected_by_verifier）
  - 错键 stamp → `HMAC mismatch` 拒（test_wrong_stamp_rejected_by_verifier）
  - 合法 stamp + 篡改 payload（role: developer→admin）→ `HMAC mismatch` 拒
    （test_tampered_payload_rejected_by_verifier——防改单，stamp 绑定 payload 全文）
  - slot-release 真值 payload + 正确 stamp → `✓ cast-stamp verified`（合法腿通，
    test_valid_stamp_passes_verifier）
- 老链负向 fixture 重放（test_oldchain_cutover.py，run 脚本原文 bash 执行）：夹具
  供给 stamp 面（与 GitHub 注入形态逐面对齐）后 github-frontdoor 对照组放行、
  老 kind 拒收留痕不变——刀0.6 拒绝面字节零回归。

**前门六道闸兼容性推演（过关项不破证据）**：
- 六道闸（G1-G6）本体零触碰：stamp 计算位于 Prepare 步（G4 之后、Dispatch 之前），
  不改任何闸判定；G4 判重/在飞观测读的是评论 reaction 与 search API，与 payload
  无关。
- 合法前门单流程：G1-G4 过 → Prepare 算 stamp → Dispatch 带 stamp 派发 → 执行器
  验签通过。全链 smoke 由 `pytest tests/test_frontdoor_parse.py`（60 passed，含
  TestFrontdoorWiring G3 程序原文重放两路）+ TestFrontdoorH1PayloadStampFace
  （Prepare 步 stamp 计算面+env 注入纪律）锁定。
- payload 形变化：§3.3 契约硬字段检查（Prepare 步 jq 自检）在 stamp 注入**之前**
  执行——契约单不自检 stamp 字段（stamp 是传输层授权面，非 §3.3 工单语义字段），
  契约测试的 payload 形断言（TestFrontdoorPayloadShape 等）不受影响。

**测试锚**（TDD 先红后绿）：TestP8H1CastStampCastChannelGate ×4（执行器侧，
test_droid_task_executor.py）+ TestP8M2CasterSideCastStamp ×5（铸单侧，
test_inflight_cap_gate.py）+ TestFrontdoorH1PayloadStampFace ×2（前门侧，
test_frontdoor_parse.py）。

**验证记录**（2026-11-07，本机）：
- `pytest tests/test_droid_task_executor.py tests/test_inflight_cap_gate.py
  tests/test_frontdoor_parse.py tests/test_oldchain_cutover.py -q --no-cov`
  → 312 passed（连同 record_dispatch/branch_cleanup pin 文件）
- `actionlint` droid-task/droid-frontdoor/branch-cleanup → clean
- `ruff check + format --check` → clean

**残余风险（如实记）**：DISPATCH_TOKEN 泄漏＝铸造权泄漏（stamp 不防持票人）——
这是密钥保管的既有面（前门写面同密钥），非本收窄新增；stamp 无时间窗（HMAC 非
JWT），重放一张历史合法单的窗口=task_id 幂等面（G4 DUP + 执行器 task 单飞组）
兜底，与病单 M24 收窄配套。

---

**修复记录（scrutiny r1 阻断①，2026-11-08）**：

**缺陷（validator 独立复证）**：env 边界断链——`dispatch_droid_task` 读 env
字面名 `DISPATCH_TOKEN`（inflight_cap.py:937），但 Release 步 env 只注入
`GH_TOKEN`，全仓零 `DISPATCH_TOKEN:` env 键；铸造侧 fail-open 静默跳过
stamping → 无 stamp 单照发 → 执行器 Validate 步红拒（missing cast_stamp）→
slot-release 全线红、evolution 卡永不启动、reservation 标签卡死（M1 症状
复活）。潜伏仅因合并后未发生 slot-release dispatch；单测全 monkeypatch
`dispatch_droid_task` 未覆盖该边界。

**修复两面**：①Release 步 env 加
`DISPATCH_TOKEN: ${{ secrets.DISPATCH_TOKEN }}`（GH_TOKEN 保持不动=gh CLI
消费面）；②铸造侧 fail-closed（key 缺失即 raise），两调用点已被 Release 步
try/except 包裹、走既有 `clear_issue_release_pending` 回滚面——症状显式红、
reservation 不卡死。

**契约锁**：`TestP8M2FixEnvNameAlignmentAndFailClosed`（test_inflight_cap_gate.py，
3 测：跨面 env 键名一致（读取名从源码提取）+ fail-closed + stamp 公式输出）+
`TestP8M2FixReleaseStepCastKeyEnv`（test_droid_task_executor.py，2 测：键在位
+绑定 secrets 面+GH_TOKEN 不动）。

**教训**：凡「代码读 env X、YAML 注入 env Y」边界，契约测试必须断言步骤 env
键名与代码读取名一致；边界函数 fail-closed，fail-open 会把错误推迟到下游红拒
点（详见文末 missionDir 对应节）。
