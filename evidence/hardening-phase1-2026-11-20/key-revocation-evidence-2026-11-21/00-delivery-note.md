# zombie-revocations · 交付就绪注记（2026-11-21，M2）

## 已执行（运行时面，本 feature 授权面全数完成＋回读闭环）

| 动作 | 时点(UTC) | 回读验证 |
|---|---|---|
| 删 repo secret GATEWAY_GW_TOKEN（VAL-KEY-002） | 2026-11-20T19:11:55Z | `gh secret list` 缺席（02 号证据，终局复验 PASS） |
| hooks.json release-broadcast 死腿条目退役（VAL-KEY-003①） | 2026-11-20T19:12:43Z reload | X-Release-Token 配置缺席＋路由 404（03/04 号证据） |
| webhook 重载＋其余 6 路由存活验证（VAL-KEY-003②） | 2026-11-20T19:13:57Z | reload 日志 6 hooks loaded＋探针矩阵：3 路由未认证被拒＋release-broadcast 404 |

- 备份：`~/.factory/webhook/hooks.json.pre-release-retention-20261121.bak`（mode 600，16477 bytes，退役前原样）。
- RELEASE_BROADCAST_TOKEN repo 侧按既有裁定保留不动，状态已登记（A7 呈裁面同批呈报）。
- 1P 五条僵尸 PAT：只读盘点在案（05 号证据），零执行，呈大哥裁（A7）。
- 在役钥匙（DISPATCH_TOKEN/MERGE_TOKEN/DISPATCH_STAMP_KEY/FACTORY_API_KEY 等）：零触碰（gh secret list 对账 10 名与台账一一对应）。

## 交付路径（受 #792 在飞红阻塞，未执行——向编排器呈报的阻塞项）

**事实**：前置 PR #792（key-registry，台账先行）仍在飞且 CI 红。红的根因全部在 #792 自身新增文件：

1. `tests/test_droid_autofix_retired.py::TestFiveNeedleZeroLiveReference`：
   `docs/specs/key-registry.toml:347/:381` 出现 `BAILIAN_API_KEY`／`AUTOFIX_AUTO_ENABLED`
   活命中，守卫登记面（REGISTRATION_FACES）未含该文件。
2. substrate gate3 exposure 扫描：`docs/specs/key-registry.toml` 7 条 NEW
   （:520 内网 IP＋6 条 1Password 条目名引用），gate0-exemptions.md 无该前缀登记。
3. main 基线同守卫全绿（54 passed 实测）——缺陷纯属 #792 文件与既有守卫的组合，非本 mission 面。

**影响**：本 feature 的交付物（key-ledger 追加、registry status 改 revoked、契约测试同步、作废证据）
全部指向 #792 引入的文件。吸收 #792 开本 feature 分支=第二个红 PR（red-face 继承）；
等 #792 合入再开工=其红缺陷必须先修（修面属 F3/key-registry 的登记面语义）。
按 mission 串行纪律，此判定呈编排器。

## 交付就绪件（ #792 红修复/合入后即按此执行，零再调查）

分支：`feat/hardening-zombie-revocations`（基线=吸收 origin/feat/hardening-key-registry 后的树；
push 前 `git merge-tree` 双序预检）。

A. 本 feature 文件（已就绪）：本目录 01–05 五件证据。
B. registry/ledger 状态同步（对 #792 树）：
   1. `docs/specs/key-registry.toml`：GW 条目 status `zombie`→`revoked`（notes 加作废时点
      2026-11-20T19:11:55Z＋回读指针）；X-Release-Token member state
      `dead-leg-retire-pending`→`retired`（保留 2026-11-21 退役注记）；RELEASE_BROADCAST_TOKEN
      dangling 行 reason 补「hooks 侧验签值 2026-11-21 已退役（备份在案），repo 侧保留不动维持裁定」；
      轨 1 对账注记 gh secret list 11→10 实测更新＋作废批执行注记。
   2. `evidence/hardening-phase1-2026-11-20/key-ledger.md`：两条待办行改执行态并追加执行条目
      （时点/动作面/回读缺席证明/本 feature 名）。
   3. `tests/test_key_registry_contract.py` 同步五处：期望名单 12→11（GW 出列）、计数断言、
      GW 专断言（zombie/revoked）、X-Release-Token 成员断言（retired 已退役面）、
      hooks-verify-values 成员集（X-Release-Token 出列或改 retired 态登记）。
   4. `substrate/gate0-exemptions.md` Gate 3 表＋一行：`docs/specs/key-registry.toml`
      （ip/1password｜hdot123｜key-registry｜台账文件含内网 IP 与 1P 条目名登记事实，
      同 external-parts-registry.md redfix 先例）。
   5. `tests/test_droid_autofix_retired.py`：REGISTRATION_FACES 追加
      `docs/specs/key-registry.toml`（钥匙台账＝退役登记面语义）。
C. 交付验证序列：`pytest tests/test_key_registry_contract.py tests/test_ci_structure_contract.py
   tests/test_droid_autofix_retired.py -q` 全绿；`python substrate/gates/gate3_exposure.py` exit 0；
   ruff 触及文件；ledger grep 无 stale 待办残句。
D. PR：`feat(hardening): zombie-revocations 授权内作废批（GW secret＋X-Release-Token 死腿）＋回读证据`；
   `write-pending-ci.sh --source session --context hardening-zombie-revocations <PR>`。

## 呈裁/呈报汇总（随本 feature handoff）

- 【呈报·阻塞】#792 红根因（如上）——建议编排器派 F3 修复 PR 或并入下一 feature；修法=登记面两处（B.4/B.5 同型）。
- 【呈裁 A7】1P 五条僵尸 PAT revoke（清单＋在位盘点＝05 号证据＋registry 轨 3 状态）。
- 【已裁已执】GW secret 删除＋X-Release-Token 死腿退役＝点火令第2步授权内，回读证据齐。
- 【登记】RELEASE_BROADCAST_TOKEN repo 侧保留不动（既有裁定）＋hooks 侧已退役状态。

---

## 交付执行记录（2026-11-21，交付轮 worker 补记：B 清单已全部落地）

上文「交付路径」阻塞已解除：#792 已合入 main（`7e41d95`，登记面两处补登随 `8bb484e` 在案）。
本轮按 B 清单零再调查交付，逐项执行情况：

- **B.1 registry 同步**：GW `repo_secret` 条目移出（转 `dangling_name` 表首行，带作废时点
  2026-11-20T19:11:55Z＋回读指针，防幽灵复活）；X-Release-Token member
  `dead-leg-retire-pending`→`retired`；RELEASE_BROADCAST_TOKEN 悬空行补 hooks 侧退役注记
  （备份文件名＋回读在案）；meta `repo_secret_source` 11→10 口径＋轨 1 标题计数＋对账注记段
  同步为「作废批已执行」。
- **B.2 ledger 追账**：append-only 追加四条（1P 呈裁盘点 inventory-revoke-candidates／GW
  revoke-executed／X-Release-Token retire-executed／终局回读 final-readback）。原两条
  planned 待办行按形制铁律原样保留，执行条目内逐条回指。
- **B.3 契约测试同步**（原列五处，落地形态）：期望名单 `GITHUB_REPO_EXPECTED_SECRETS`
  GW 出列（11→10）；repo_secret 计数断言 12→11；GW 专断言由「zombie 零消费」改为「已作废
  不得在 repo_secret＋悬空表在册＋作废时点在案」；X-Release-Token 成员断言改 state=retired；
  RELEASE_BROADCAST_TOKEN 悬空行退役登记断言；docstring 对齐。
- **A 件**：01–05 五件原样入树；新增 06 号终局回读（2026-11-20T20:37Z：secrets 10 名零 GW／
  release-broadcast 404／其余路由 200 未认证被拒／hooks.json 零 X-Release-Token／消费面
  零引用 grep）。
- **B.4/B.5**：已随 #792 修复合入 main，本批零重复改动（m2-keys-notes 在案）。
- **验证（全部绿）**：契约五文件 101 passed（gh 在线双向对账 10==10）；
  `pytest -m business_policy` 1248 passed；`pytest -m security` 487 passed；
  `gate3_exposure.py` exit 0（NEW=0）；ruff check/format 绿；交付面 grep 零密钥值零宿主绝对路径。
- **PR**：`feat(hardening): zombie-revocations 授权内作废批（GW secret＋X-Release-Token 死腿）＋回读证据`
  （body 末行 `task_id=frontdoor-hardening-zombie-revocations`；write-pending-ci --source session）。
- 呈裁面不变：A7（1P 五条僵尸 PAT）材料备齐待大哥裁；RELEASE_BROADCAST_TOKEN repo 侧
  保留不动只登记。
