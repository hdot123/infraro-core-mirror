# 04 号件——探针与 CI 证据索引（M4＋全 mission 链）

## A. M4 探针证据（evidence/step5-api-unification/m4/，14 transcript 红绿成对）

| 件 | 面 | 断言 |
|---|---|---|
| 00 | 总记录（正向三面＋调用链逐跳锚＋负向四类＋EQ 四组＋权限分离＋断言对账＋已知现象） | M4-001..004 总账 |
| 10/20/30 | 正向：CLI 面／python -m 登记面／工作流登记面（守卫＋verify/selftest） | M4-001 |
| 40/41/42/44 | 负向红探针：N3 未授权调用／N1 私有直连／N2 旧入口绕行／N4 改登记自授权 | M4-002 |
| 43 | 探针方法学帧归档（四帧勘误防复踩） | M4-002 附 |
| 50-53 | 语义等价：EQ-1 归属解析（5/5 SAME）／EQ-2 governance（5/5 退出码一致）／EQ-3 linkback（live SAME INFRA-1724）／EQ-3b inflight 载荷（4/4 SAME） | M4-003 |
| 61 | 权限分离双向（拦截面引用＋受控升级链路 gh 只读五锚；含 NEW-1 停用态勘误段） | M4-004 |
| 70/71/72 | 双模型反证：GLM-5.4 交叉反证／Opus 5.5 终审／成立攻击处置记录 | M4-005 |
| 80 | 门禁零退化＋CI 追溯＋弱化审查四层 | M4-006/007 |
| adversarial-input/（8 件） | 反证输入材料包（缝计数勘误后口径 11） | M4-005 输入 |
| 90 | M4 批索引 | — |

上游批探针：m1（声明通道双向）、m1-sixcol（表篡改红×3＋selftest 六族）、
m1-consumer-sampling（台账红探针）、m2（governance/linkback/prq 裁定探针）、
m3（内联 import 红/绿＋引号体探针）、m3-retired-no-bypass（退役无绕墙 70-86 号件）。

## B. 全链路锚（VAL-CROSS-002 索引面）

### B.1 原索引段（2026-11-26T05:0xZ 修订注记）

- 外部引用形态：消费仓 workflow reusable 全路径 `uses: hdot123/infraro-core-mirror/.github/workflows/evolution-scan.yml@<tag>`
  （memory evolution-scan.yml:40 pin v0.28.0；仓内 thin-caller 模板
  `docs/onboarding/templates/evolution-scan.thin-caller.yml:25` 则为
  `hdot123/infraro-core/.github/workflows/evolution-scan.yml@7fe49b0` SHA 形态；
  m1-consumer-sampling/10-13 号件 gh 只读帧）。〔勘误 2026-11-26：原「模板/workflow
  `uses: hdot123/infraro-core-mirror@<tag>`」repo@tag 概括形态与两类载体实际
  reusable 全路径形态不符，按登记面（M-EVO.external 行）如实修正。〕
- 镜像 release 轨道：v0.30.0→v0.34.0 五枚顺序在册（61 号件 UP2；权威仓
  v0.32.0-v0.34.0 三枚同窗口 UP3）。
- 仓内权威实现：六列锚表 AST 机械推导（m1-sixcol/05 号件 8/8 抽查）；
  governance 孪生 sha256 `a993352c…` 双面同值（03 号件 T5 复算）；
  linkback 唯一活路径 monkeypatch 负控（m4/42 号件）。
- 升级链路语义：release 发布→消费仓主权 pin bump（thin-caller 模板注＋61 号件
  UP4/UP5）；宿主广播面见 05 号件 R-OR-1（空集，U-1 待裁定）。

### B.2 VAL-CROSS-002 全链路锚实测记录（evolution-scan 能力，2026-11-26T05:0xZ）

以下逐跳锚由本地对象实测（消费仓与镜像仓本地克隆只读＋`gh api releases/tags/v0.28.0`
只读帧；镜像克隆 tag 对象经 `git fetch origin tag v0.28.0` 补全后 rev-parse）：

| 跳 | 载体 | 锚 |
|---|---|---|
| 1. 消费点 | memory `.github/workflows/evolution-scan.yml` | :40 `uses: hdot123/infraro-core-mirror/.github/workflows/evolution-scan.yml@v0.28.0`（origin/main `50ef3ce` 帧实测〔日期勘误 2026-11-26T09:1xZ：该 commit 时点实为 2026-10-17T00:02:19+08:00，原文「2026-10-16」系日期换算误差，勘误改正〕；本地克隆工作树同锚） |
| 2. 镜像 release | 镜像仓 tag `v0.28.0` | commit `20bbb7f`（`20bbb7fe28a51f4b3c530d69e2cd0f43d4264fcc`）；release published **2026-10-12T15:44:36Z**（gh api）；release 主题「release: mirror v0.28.0 from upstream snapshot」 |
| 3. tag 内 workflow | `v0.28.0:.github/workflows/evolution-scan.yml` | :210 `run: python -m infra_core.engine.evolution_scanner` |
| 4. tag 内实现 | `v0.28.0:src/infra_core/engine/evolution_scanner.py` | :1564 `def main(argv: list[str] | None = None) -> None:`（tag 帧文件 1798 行） |
| 5. 仓内实现（现树） | `src/infra_core/engine/evolution_scanner.py` | :1912 `def main(...)`（现树帧文件 2202 行，收档树 tip） |
| 6. 登记面 | `docs/specs/module-capabilities.toml:693` ＋ 六列表 | `[module.M-EVO]`；M-EVO external 行「hdot123/memory :: evolution-scan.yml:40（…@v0.28.0…）」（closeout/11 快照 ：18 同源帧） |

**同实现口径（模块身份）**：跳 4 与跳 5 为同一实现载体（`infra_core.engine.evolution_scanner`
模块，M-EVO 登记 entry 载体）的 tag 时点帧与现树时点帧；自 v0.28.0（2026-10-12）
以来该文件演进 diff **＋445/−41 行**（`git diff --stat v0.28.0..收档树 tip` 实测），
`main()` 由 ：1564（tag 帧）漂移至 ：1912（现树帧）。**「内外调用走同一权威实现」
按模块身份口径声明成立**——单一权威模块、单一登记行（M-EVO）、消费 workflow pin
与引擎包 pin 同锚 v0.28.0（见 06 号件 T-2 直读帧）；**不按 tag 帧与现树帧内容
逐字节一致声明**。pin 语义下消费仓实际执行体即跳 3→4 帧本体；pin-vs-tip 漂移
属发布轨道常规演进面，由消费仓主权 bump 承接（B.1 升级链路语义）。

## C. CI 追溯终帧（VAL-M4-007；head 级帧 2026-11-26T11:4xZ 采集，合并帧回填 2026-11-26T09:1xZ——收档批精度修正）

- **head 级帧**（M4 链三批 PR，`gh pr checks <PR>` 只读采集，exit 0）：三批现态
  **CLOSED superseded**——合并机制为后批 squash 携带前批改动经收档链（#865/#866/#867）
  落 main，三批 PR 本身未走 merge commit；其全绿帧为 **head 级证据**（按批固定，
  不按 PR 生命态改写）：

| PR | head | 帧态 | 约定三门 |
|---|---|---|---|
| #862（探针批） | `f74447d` | **CLOSED superseded，head 级帧保留**：全 19 check pass＋ci-ok/qa-ok pass；mergeState CLEAN | quality-gate SUCCESS（run 45739258282）＋substrate-gate-suite SUCCESS（run 45739258362）；droid-review 缺席（停用锚定） |
| #863（双模型批） | `33cfbdb` | **CLOSED superseded，head 级帧保留**：全 pass＋mergeState CLEAN | quality-gate SUCCESS（run 45746229178）＋substrate-gate-suite SUCCESS（run 45746228345）；同上 |
| #864（门禁回归批） | `e30b734` | **CLOSED superseded，head 级帧保留**：全 19 可执行 check pass——quality-gate ×2 pass（2m55s/0s）＋substrate-gate-suite pass 1m38s＋ci-ok pass 19s＋qa-ok pass 10s＋pytest 7m23s／test-groups 7m35s／Security & Policy 5m14s／Boundary & Security 1m48s／guards/lint-bundle/type-bundle/integration/e2e/CLI smoke/Schema & Migration/doc-checks/health-check/advisory 全 pass；skipping 6 项均为 nightly/coverage/事件语境设计性跳过 | quality-gate＋substrate-gate-suite 双 SUCCESS；droid-review 缺席（停用锚定，同 80 号件 §2.4 口径） |

- **main 合并帧回填**（2026-11-26T09:1xZ gh 只读补集；三 run 实锚＝`gh api
  repos/hdot123/infraro-core/actions/runs/<id>`，head_sha=对应 mergeCommit、
  event=push、status=completed，全 **success**）：

| PR | mergeCommit | CI run（workflow「CI」，event=push） | 约定三门锚 |
|---|---|---|---|
| #865（收档包） | `f30857a` | run 45761767900 → success | quality-gate 同 sha SUCCESS（run 45763640890） |
| #866（锚回填） | `c8995ce` | run 45763754587 → success | quality-gate 同 sha SUCCESS（run 45770645478） |
| #867（M4S2-B1 残留收口） | `28b81c6` | run 45772033588 → success | quality-gate 同 sha SUCCESS（run 45773098552） |

  （口径注：merge 后 main 上仅 CI workflow（内含 quality-gate/substrate-gate-suite
  语义）与 board 自动化在跑；上表三 run 即各 mergeCommit 的 CI 终帧，droid-review
  缺席口径同 head 级帧。）

- **droid-review check 缺席三态锚定**（head 级三 PR 与合并帧一致）：入口按用户
  2026-11-24 裁定 `disabled_manually`（mission AGENTS「已裁定禁用方案」原文在案）；
  家族文件 mission 全域零变更（80 号件 §3.1）。如实记录，不冒充「通过」。
- **收档 PR 自身帧**：#865/#866/#867 合并帧已回填如上（#865 mergeCommit 即固定锚
  `f30857a`，01 号件锚句）；本精度修正批 PR 帧随 CI 实跑产生，门禁参数无移位预期；
  合并前按 PR 异步合并纪律不阻塞等待。

## D. 已知现象四条（探针批登记，不算失败）

1. `code_hygiene_audit` 300s 内部超时（退出码仍 0；mission 预声明）。
2. heartbeat 告警单 #861（scanner disabled_manually 正常告警语义；关单权属用户
   U-6）。
3. extract_anchor.py CLI 沙盒帧 gh 401 fail-closed（R-DES-2）。
4. prq workflow GitHub 平台实体不可删（R-PLAT-1，退役判定三锚承载）。

## E. 探针批执行陷阱沉淀（防复踩，library 同族）

契约负探针测试（如 `tests/test_api_symbol_contract.py:427`）会在测试进程内临时
写删仓内脚本注入违规 import 行——同窗口并行跑守卫会瞬时捕获该帧出现 violations=1。
守卫/pytest 并行在本机曾恒绿（写删窗口极窄），但**收档级复跑应串行**：先 pytest
退出再跑守卫终帧（03 号件 §2 已按此口径采集）。
