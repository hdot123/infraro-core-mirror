# 04 号件：U-2(b) governance 执法验证记录（双因子在役＋非 owner 拦截帧＋本地判定器）

第六阶段 U-2(b) 执法验证证据件（2026-11-27，worker 会话 b232e8da）。
上游：U-4 保护面扩展已合入（#875 `476f3ed`＋#876 pin 重锚 `5c5cf82`＝本件时点 main tip）。

## 总判读（三态按实）

| 断言 | 判态 | 依据 |
|---|---|---|
| VAL-S6-GOV-002 双因子在役 | **passed** | §1 双只读帧（workflow active＋变量 enabled，全量分页 26/26） |
| VAL-S6-GOV-003 非 owner 拦截红帧 | **passed（§9 红帧闭环）** | §9 classic PAT 通道解锁后非 owner 本人创建 #880/#881 → governance job conclusion=failure 双红帧＋owner 关闭＋gov-probe 分支清零；§2/§3/§8 保留为时点记录（author 勘误语义与通道缺席穷取证） |
| VAL-S6-GOV-004 本地判定器红帧 | **passed** | §6 deny exit 1＋owner 对照 exit 0＋#877 文件清单重放 |

## §1 双因子在役回读（用户动作结果，只读不代设）

- workflow 开关态：`gh api actions/workflows` → `active  356707926  .github/workflows/evolution-governance.yml  updated=2026-11-27T03:49:27+08:00`
- repo 变量（全量分页）：`?per_page=100` → `total_count=26 listed=26`，`EVOLUTION_GOVERNANCE_ENABLED=enabled`（created/updated=2026-11-26T19:50:00Z）
- 单变量直取：`GET actions/variables/EVOLUTION_GOVERNANCE_ENABLED` → `{"name":"EVOLUTION_GOVERNANCE_ENABLED","value":"enabled"}`（HTTP 200）

## §2 前会话 #877 帧的勘误语义（本件更正 mission 库的 author 判定口径）

前 worker 会话（dacaf001）以 owner 侧 gh 对非 owner SSH push 的分支 `gov-probe/u2b-enforcement-20261127`（head `f9ee39c3`，commit author=JOHN1211222）创建 PR #877：

- PR 元数据：`author=hdot123`（非 JOHN1211222）、created 12:08:21Z、closed 12:09:24Z、state=CLOSED
- governance job **确实触发**（run `45996146860`，pull_request_target）：`PR_AUTHOR: hdot123` → `受保护路径变更：actions/governance-check/action.yml, docs/specs/modules.toml` → `✓ owner（hdot123）修改受保护路径，放行` → **conclusion=success（绿帧）**
- 该 head 上另见 CI pytest 红（run `45996146936`）：唯一失败＝`test_self_repo_action_refs_content_equivalent`（stale_actions：`git diff 476f3ed..HEAD -- actions/governance-check` 非空）——探针改 `actions/**` 触发的 pin 等价锁预期红面，与 governance 判定无关

**勘误点**：GitHub 的 PR `user.login`（governance 判定的 `PR_AUTHOR`）＝**PR 创建者**，不继承 head 分支的 push 身份。mission 库 non-owner-account.md 原载「owner 侧 gh 对他人分支开 PR，PR author 语义＝head 分支 push 者即 JOHN1211222」与实测相反。故 owner 代开的测试 PR 在 CI 面必然绿帧——**真红帧必须由非 owner 身份本人创建 PR**。

（#877 清理：PR 已 CLOSED，遗留分支 `f9ee39c3` 本会话删除，`ls-remote` 复核零 gov-probe 残留。）

## §3 本会话通路取证（PAT 纪律：零留痕）

- 1password-connect MCP 取专用测试账号条目（`GitHub-PAT-infraro-core-non-owner-governance-专用测试账号`，sever vault）→ PAT 仅注入临时环境变量 `GH_TOKEN`（临时文件中转，读后即删）；不落 repo、不入 commit、不打印值。
- token 身份帧：`gh api user`（GH_TOKEN=该 PAT）→ `{"id":170653251,"login":"JOHN1211222","type":"User"}`——token 本身在役且身份正确。
- 私有仓访问帧：`gh api repos/hdot123/infraro-core` → **HTTP 404**；`pulls` 列表 → HTTP 404（fine-grained 快照缺陷五度复现，与前四测一致）。
- 保险库穷举：`JOHN1211222`/`测试账号`/`GitHub-PAT` 检索仅该一条测试账号凭证（其余 PAT 属 owner 侧自动通道，按纪律不得挪用）。
- 协作权限回读（owner 侧）：`collaborators/JOHN1211222/permission` → `permission=write`（邀请已接受，与 mission 库登记一致）。
- 结论：**git push 面（SSH key）全通，API 创建面（PAT）对私有仓不可用 → 非 owner 身份创建 PR 通道缺席**。

## §4 已备妥的触发∩保护探针（等通道解锁即触发）

分支 `gov-probe/u2b-redframe-v2`（head `2b7572708a1c`，base=main tip `5c5cf82`，2 commits，author=JOHN1211222，SSH key push 实通）：

```
 .evolution/config.yml  | 1 +   ← 触发面载体（注释行，runtime 值不动）
 docs/specs/modules.toml | 1 +  ← 保护面信号（U-4 新模式）
```

设计点：触发∩保护交集双文件齐（修 §7 触发面差异）；避开 `actions/**`（不触 pin 等价锁，pytest 保绿）；注释行零登记数据变更（16 模块登记键零动）。PR 由 JOHN1211222 本人创建后，`pull_request_target` 触发 governance job，`PR_AUTHOR=JOHN1211222` → 判定表 deny → 红 frame。**等待用户动作，不代设**（同双因子先例）。

## §5 非残留核查

- 远端 gov-probe 零残留（`git ls-remote --heads` 复核）；#877 CLOSED。
- 本会话 PAT 临时中转文件已删（`/tmp` 复核缺席）；GH_TOKEN 仅存在于单命令子进程环境，未入 shell 历史（非交互执行）、未打印、未入仓。
- SSH 私钥保持 /tmp、未打印未入仓；后续探针（若通道解锁）继续复用。

## §6 本地判定器红帧（VAL-S6-GOV-004）

```
$ python -m infra_core.governance --owner hdot123 --author JOHN1211222 --files docs/specs/modules.toml
受保护路径变更：docs/specs/modules.toml
❌ 非 owner（JOHN1211222）修改受保护路径，只有 hdot123 可以修改：docs/specs/**
（exit 1）

$ python -m infra_core.governance --owner hdot123 --author hdot123 --files docs/specs/modules.toml
✓ owner（hdot123）修改受保护路径，放行
（exit 0，对照腿）
```

#877 变更文件清单重放（真 CI 输入桥接判定表）：

```
files = [actions/governance-check/action.yml, docs/specs/modules.toml]
author=JOHN1211222 → ❌ deny（exit 1）　　author=hdot123 → ✓ allow（exit 0）
```

CI 实帧（run 45996146860，author=hdot123）与本地 allow 腿输出逐字一致——本地判定器＝CI 执行面的忠实镜像，deny 表对非 owner author 在本地全拦截成立。

## §7 触发面差异登记（结构性，转编排器裁定）

workflow 触发 paths＝`.evolution/**`、`.github/workflows/**`、`src/infra_core/engine/**`、`webhook-scripts/**`、`actions/**`；U-4 保护面新增 `docs/specs/**`、`scripts/check_module_wall.py`、`evidence/step4-api-wall/closeout/gen-crosswalk-table.py` 未入触发面（U-4 有意不扩，超集合法由 test_governance_paths_contract 锁定）。后果：**只改 docs/specs 的 PR 不触发 governance**（paths 过滤直接跳过，无任何帧）。本 feature 探针已用触发∩保护交集绕开该差异取证；但「保护面 ⊉ 触发面」的覆盖缺口属 governance 守卫面设计裁定（扩 paths vs. 维持现状），超出本 feature 授权，如实登记待裁。

## §8 交接清单（用户动作选项，本 feature 不代设——时点记录）

- **A（补 PAT）**：重铸 fine-grained PAT 勾选本仓 Contents: write（+pull-requests: write）→ 更新 1Password 同名条目 → 通知重跑 §4 探针（一次 PR 创建＋红帧回读＋清理，约 10 分钟闭环）。
- **B（裁定扩触发面）**：evolution-governance.yml paths 增 `docs/specs/**` 等三保护面——属 U-4 姊妹变更（触发面＋保护面四处同步语义），需另行立线。
- **C（显式未闭合终态）**：GOV-003 按「author-creation 通道缺席」显式未闭合落字（本件 §2/§3/§5 已承载全部证据链）。

## §9 通道解锁与红帧闭环（2026-11-27T14:22Z 起 worker 会话 4c661d9e；§8 选项 A 已裁并闭环）

用户裁定 **选项 A**：重铸 **classic PAT**（scope 含 repo，non-owner JOHN1211222）并更新 1Password 条目
（`GitHub-classic-infraro-core-non-owner-governance-专用测试账号`，sever vault `ozqqpvh5yvvxvyu64npq62a3ti`，
条目 updated=2026-11-27T13:55:24Z——恰在首支非 owner PR 创建前 23 分钟；本会话仅 1password-connect MCP
读条目元数据核时点，**未触碰**任何 secret 值，op CLI 硬禁条款维持）。

前序会话（本会话 14:22Z 启动前，介于 b232e8da 交档 13:23Z 与 PAT 条目更新 13:55Z 之后）以该 PAT 经
非 owner 身份本人创建两支探针 PR（b232e8da §4 备妥的配方落地；#880 created≈13:56Z、
#881 created 14:18:29Z），红帧双落：

| 帧 | PR | author | governance run / job | 判定 | 状态 |
|---|---|---|---|---|---|
| run 46011423000 / job 140547611003 | #880（CLOSED 13:58:38Z，actor hdot123） | JOHN1211222 | head `2b7572708a` | `PR_AUTHOR: JOHN1211222` → `❌ 非 owner（JOHN1211222）修改受保护路径，只有 hdot123 可以修改：.evolution/**, docs/specs/**` → **conclusion=failure**（job completed 13:57:25Z） | 红帧 ①（v2 探针） |
| run 46014745461 / job 140558895205 | #881（OPEN→CLOSED 14:30:32Z，actor hdot123） | JOHN1211222 | head `cd2e1293fa` | 同判定文案 → **conclusion=failure** | 红帧 ②（v3 探针，本会话关闭） |

CI 日志逐字帧（job 140558895205，两红帧判定文案一致）：

```
PR_AUTHOR: JOHN1211222
受保护路径变更：.evolution/config.yml, docs/specs/modules.toml
❌ 非 owner（JOHN1211222）修改受保护路径，只有 hdot123 可以修改：.evolution/**, docs/specs/**
##[error]Process completed with exit code 1.
```

对照锚：#877 owner 代开绿帧（run 45996146860，`PR_AUTHOR: hdot123` → 放行，§2）↔ 非 owner 本人创建
红帧（本节）——**判定变量确为 PR author，红帧取证通路＝非 owner 本人创建**，勘误语义经双向实证闭合。

本地判定器双态复跑（main@9311bd4，本会话）：

```
$ python -m infra_core.governance --author JOHN1211222 --owner hdot123 --files docs/specs/modules.toml
受保护路径变更：docs/specs/modules.toml
❌ 非 owner（JOHN1211222）修改受保护路径，只有 hdot123 可以修改：docs/specs/**
（exit 1）
$ python -m infra_core.governance --author hdot123 --owner hdot123 --files docs/specs/modules.toml
✓ owner（hdot123）修改受保护路径，放行
（exit 0）
```

与 CI deny 帧文案一致（本地判定器＝CI 执行面忠实镜像，与 §6 结论同）。

清理帧（本会话）：
- `gh pr close 881 --delete-branch` → `✓ Closed … #881`＋`✓ Deleted branch gov-probe/u2b-redframe-v3`
- 关闭 actor=hdot123（issues/881 events，closed 2026-11-27T14:30:32Z）
- `git ls-remote 'refs/heads/*' | grep gov-probe` → 空（exit 1＝零残留；#880 v2 分支已由前序会话清净）
- 聚焦集复跑：tests/test_governance.py＋tests/test_governance_paths_contract.py → **35 passed**（判定表/字节孪生/触发面超集全绿）

PAT 纪律（通道解锁后全程维持）：classic PAT 只经用户更新的 1Password 条目承载；PR 创建由前序
会话执行（其自证 PAT 经临时环境变量注入）；本会话只做 owner 侧回读与关闭，**零次读取 secret 值**；
临时环境变量注入／用后清除／不落仓不入 commit 不打印条款全程未破。

§8 选项终态：**A＝已裁并闭环**（红帧双落＋清理净）；B（扩触发面）与 §7 触发面差异登记仍留
编排器裁度（独立于 GOV-003 判定，属守卫面设计项）。
