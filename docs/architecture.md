# infra-core 架构

infraro-core 是组织级演进引擎的宿主仓库：**四层体系**（Evolution Core / Governance / Rule Packs / Delivery）的共享基础设施，不是“三引擎”——`droid_review` / `anchor_gate` / `extract_anchor` 是物理寄居 `engine/` 的 Delivery 交付件，权威归属表见 §1.1。消费仓（第一个是 memory-core）通过 reusable workflow 引用 + thin caller 工作流接入，引擎版本由 workflow 引用（SHA 级真源 `job.workflow_sha`）决定，经 `pip install git+https://…infraro-core.git@<ref>` 直接交付，PEP 610 `commit_id` 断言防漂移，依赖方向单一：`消费仓 → infraro-core`。

### droid-review 消费边界（班长制 lead 形态，2026-10-30 切换）

PR 审查管线（required check `droid-review`）的执行体与消费边界按**班长制两段式**承载：

- **引擎侧**：reusable workflow `.github/workflows/droid-review-lead.yml`（setup / pass-1 班长 / pass-2 validator）+ 引擎执行件（`src/infra_core/engine/droid_review/` 下 prepare/run/adapt 脚本）；聚合 job `droid-review` 留在 caller 壳本地（check 名精确契约，VAL-GATE-103）。
- **消费侧**：thin caller `uses:` 引用 `droid-review-lead.yml@<tag>` + 本地聚合 job 内运行 composite `actions/droid-review-aggregate`（lead 产物形状：inputs `lead-pipeline-result` / `base-sha` 等，发布 glob 锚 `findings-lead-*`）。
- **单一形态**：分片 reusable 及其工件面已退役；消费面唯一支持路径 = 新 lead 镜像 tag（自 v0.35.0 起），旧 shards tag 消费面弃用，迁移 = 升 pin 一行（`docs/onboarding/consumer-onboarding.md` §droid-review 消费面）。

## 1. 分层

### 1.1 四层体系（逻辑归属权威表）

infraro-core 是四层平台仓：**Evolution Core / Governance / Rule Packs / Delivery**。逻辑归属与物理位置解耦——下表为权威归属，以路径清单为准：

| 层 | 职责 | 路径清单 |
|----|------|----------|
| **Evolution Core** | 自进化核心能力（扫描 / 心跳 / 自审 / 版本同步 / 适配器） | `src/infra_core/engine/`（`evolution_scanner` / `evolution_heartbeat` / `evolution_self_audit` / `evolution_utils` / `evolution_adapters` / `version_sync`） |
| **Governance** | 治理判定（受保护路径 owner 门禁，fail-closed） | `src/infra_core/governance.py` + `substrate/gates/`（gate0-4 + gate_common） |
| **Rule Packs** | 规则包（memory 等，经 `infra_core.packs` entry points 发现） | `src/infra_core/packs/` |
| **Delivery** | 交付编排（GitHub 执行面 + 分发副本 + 交付适配器） | `.github/workflows/`、`actions/`、`src/infra_core/shell/`、`webhook-scripts/`、`scripts/`（含 `scripts/droid_review/`）、`.github/review/`；**寄居件**：`src/infra_core/engine/droid_review/`、`src/infra_core/engine/anchor_gate.py`、`src/infra_core/engine/extract_anchor.py` |

**寄居件标注（物理寄居 `engine/` 的 Delivery 组件）**：`droid_review/`（班长制两段式引擎脚本 / 发布 / 检查；分片规划面已随班长制切换退役，见 `evidence/lead-cutover-2026-10-29/archive-pre-sharding/`）、`anchor_gate.py`（INFRA-357 Issue close 补偿守卫）、`extract_anchor.py`（镜像定位锚点助手）**物理留在 `src/infra_core/engine/` 下，逻辑归 Delivery**。搬走它们是净负收益：会撕裂 suppress 指纹、gate0 豁免、reusable workflow 消费锚定与字节锁；机械登记（副本 / 平铺映射 / 锁机制）见 `docs/governance/source-of-truth.md` §5。

**单向依赖原则（红线）**：`Delivery → Evolution Core` 允许；**严禁 Core 反向依赖 Delivery**——Evolution Core 的 `evolution_*` 核心模块不得 import `droid_review` / `anchor_gate` / `extract_anchor`（代码级防线：`src/infra_core/engine/__init__.py` docstring）。

### 1.2 物理目录树（当前实际结构）

```
infra-core（public 引擎仓库）
├── src/infra_core/
│   ├── engine/               # 自进化引擎单源（scanner/utils/adapters/heartbeat）；寄居交付件见 §1.1
│   ├── packs/                # 规则包（memory/ 含 5 个 _daily_*.py 平铺子模块 + daily_audit.py 门面，经 infra_core.packs entry points 发现）
│   ├── shell/                # shell 交付件受管源（branch_cleanup/auto_merge_triage，副本锁见 actions/）
│   ├── governance.py         # 治理自检（受保护路径修改权限判定，fail-closed）
│   └── cli.py                # infra-cli 统一入口
├── actions/                  # composite actions（auto-merge/branch-cleanup/droid-review-aggregate/governance-check；含 5 对字节锁+1 对等价锁）
├── .github/workflows/        # CI + governance 门禁（后续：reusable workflows）
├── tests/                    # 测试套件（96 个 test_*.py，105 个入库文件）
├── scripts/                  # 守卫与运维脚本（check_*/ci_health_check/repo_health_check，含 droid_review/）
├── webhook-scripts/          # webhook 受管脚本真源（trigger-*/poll-releases/write-pending-ci，经 sync-webhook-scripts.sh 同步）
├── substrate/                # 治理基底（gates/：gate0-4 + gate_common，含 gate0 豁免登记）
├── .github/                  # 含 actions/（setup-venv/setup-byom-go-github 等 composite）、review/、CODEOWNERS（workflows/ 见上）
├── docs/                     # 架构/治理/入职/路线图/安全文档（architecture.md 即本文件真源）
├── cf/                       # Cloudflare Worker（gh-proxy）
├── tools/                    # 本地工具（health-check.sh）
└── memory/ + project-map/    # 本地 memory-hook 运行时产物（.gitignore 排除，不入库）
```

## 2. 命名契约（字节级，最高优先级）

以下字符串构成隐式契约网络，任何一处静默改动会杀死 auto-merge / watchdog：

| 契约 | 值 | 消费方 |
|------|-----|--------|
| workflow 名 | `CI` | auto-merge workflow_run |
| workflow 名 | `Evolution Governance` | auto-merge workflow_run |
| workflow 名 | `Droid Auto Review` / `QA` | auto-merge、watchdog、ci-ok 零红扫描 |
| check 名（job key） | `qa-ok` | QA workflow 聚合门禁（quality-gate 聚合面 + ci-ok 零红扫描 + auto-merge REST 两门绿判的 pending 辅助消费，见 §5.1） |
| check 名（job key） | `ci-ok` | CI workflow 聚合门禁（quality-gate 聚合面；零红扫描双保险） |
| check 名（job 显示名） | `substrate-gate-suite` | substrate 五道门聚合 check（ruleset required，#85 漂移修复后与 job 显示名对齐） |
| check 名（job 显示名） | `quality-gate` | ruleset required check：ci/qa/substrate 门聚合层（`Quality Gate` workflow，2026-09-19 治理重构） |
| check 显示名（job name） | `Block non-owner governance modifications` | branch protection required check |
| artifact 前缀（未来） | `droid-review-debug-` | watchdog quota-sweep |
| workflow 文件名（未来） | `evolution-scan.yml` | heartbeat `gh run list --workflow` |

契约测试：`tests/test_naming_contract.py` 对 shipped 模板断言字节级一致。改任何契约值必须同时改测试并在 PR 中说明。

## 3. 治理自检（governance self-bootstrap）

infra-core 用自己的 governance 门禁保护自身（self-bootstrap）：

- workflow `Evolution Governance` 在 PR 触碰受保护路径时要求 owner 身份（`pull_request_target`，workflow 与 action 均从 base 分支解析执行，PR 无法改写自己的门禁）
- 受保护路径（默认）：`.evolution/**`、`.github/workflows/**`、`src/infra_core/engine/**`、`webhook-scripts/**`、`docs/specs/**`、`scripts/check_module_wall.py`、`evidence/step4-api-wall/closeout/gen-crosswalk-table.py`
- 判定核心在 `src/infra_core/governance.py`（fail-closed：作者未知即拒绝；路径匹配用 fnmatch，目录模式覆盖目录条目本身）
- 本地 dry-run：`python -m infra_core.governance --author <login> --files <path>...`（退出码 0 放行 / 1 拒绝 / 2 输入错误）
- composite action `actions/governance-check` 参数化 owner-login / protected-patterns / github-token，供消费仓复用；action 内嵌自包含判定脚本 `governance_check.py`（与包内模块判定等价，等价性由测试锁定——消费仓使用 action 时不假设 infra-core 已安装）

## 4. CLI（infra-cli）

`infra-cli` 是统一命令行入口。M1 为骨架态：子命令 `scan` / `audit` / `version-sweep` 框架就位，`--help` 安全零副作用，未实现子命令优雅失败（非零退出 + 人类可读诊断，无 traceback）。

## 5. 门禁矩阵

`CI` workflow 共 10 个 job（2026-08-29 容量收敛：19 → 10 bundle 化，降低 pve 双机排队）：pytest 锚点 + lint-bundle（ruff/shellcheck/actionlint/repo-consistency 四合一）+ type-bundle（mypy×2）+ advisory-bundle（advisory×3）+ test-groups（schema/security/business_policy 三段顺序）+ guards + integration-tests + e2e-tests + health-check + ci-ok 聚合。结构契约由 `tests/test_ci_structure_contract.py` 锁定（job 集合快照只对齐当前 main，后续 ci.yml 变更由对应 feature 同步该测试）。

| 门禁 | workflow | 说明 |
|------|----------|------|
| pytest | `CI` | 单元测试 + 覆盖率地板（`--cov-fail-under`，ramp-up 计划见 pyproject.toml） |
| lint-bundle | `CI` | lint 四合一：ruff（check+format 两半）/ shellcheck / actionlint（宿主优先）/ repo 交付一致性检查（`scripts/repo_health_check.sh --ci`） |
| type-bundle | `CI` | mypy×2：分域 `mypy --strict` 各跑一次（src/infra_core 与 scripts/，Run mypy 重复步骤已去重） |
| guards | `CI` | 5 个守卫脚本：边界污染 / 文档分类 / 面墙守卫（全仓模式恒跑，push+PR 两腿） / fix-has-test / PR 引用一致性（后两个 PR-only，依赖 GH_TOKEN） |
| test-groups | `CI` | 专项测试组 bundle：schema/security/business_policy 三段顺序跑（`-m <marker> -n 4 --no-cov`） |
| advisory-bundle | `CI` | advisory 三合一（pip-audit / deptry / 遥测覆盖率审计 `scripts/audit_telemetry_coverage.sh`），INFRA-595 零红：无 `continue-on-error`，失败即红 check-run，ci-ok 按 `.result` 阻断（曾有 `continue-on-error` 时 `.result` 恒为 success，判定空转，run 33129232081 实证） |
| integration-tests / e2e-tests | `CI` | 独立专项组（`-m <marker> -n 4 --no-cov`）；e2e 附 CLI 冒烟 |
| health-check | `CI` | CI 健康自检（`scripts/ci_health_check.sh`） |
| ci-ok | `CI` | 聚合（quality-gate 聚合面 + 零红扫描双保险），逐项显式阻断全部 9 个前置 job（含 advisory-bundle，按 `.result`；INFRA-595），另有 GitHub API 全 check-runs 零红扫描双保险；零红扫描排除 ci-ok 与 quality-gate 自身（环形引用——quality-gate 唯一输入是 ci-ok 结论，慢尾下先红会反向毒化扫描且 rerun 不可恢复，PR #248；quality-gate 真实 failure 由 ruleset required check 阻断，零红不削弱） |
| qa-ok | `QA` | QA 聚合门禁：PR 子集（cli-e2e / security / schema / boundary）+ 夜间全量（coverage-audit / full-regression），job 家族映射见 §5.1；由 quality-gate 聚合（PR 事件面）、ci-ok 零红扫描（`scripts/check_zero_red.sh`，全 check-runs success/skipped/neutral）与 auto-merge REST 两门绿判（check-runs(head_sha)，v3.2.2 §3.2；R-29(b) 两门口径）纳入合并门禁 |
| substrate-gate-suite | `CI` | substrate 五道门（gate-tests job 显示名即 required context，#85 漂移修复）；ci-ok needs 阻断项 + quality-gate 聚合面 |
| quality-gate | `Quality Gate` | ruleset required 聚合 check：轮询聚合 ci-ok / substrate-gate-suite /（PR 面）qa-ok 三路结论为显式 `quality-gate` check（2026-09-19 治理 mission M1 修复 #85 漂移；R-29(b) 2026-11-27 两门口径修订：ruleset required checks = quality-gate + substrate-gate-suite，droid-review 已退出 required 名单） |
| governance | `Evolution Governance` | 受保护路径 owner 门禁（pull_request_target，执行 shipped governance-check action） |
| evolution 自扫 | `Evolution Scan Reusable` / `Evolution Heartbeat Reusable` | 非门禁：引擎仓自扫管道。reusable 被消费仓 `uses:` 引用，同时自带本仓 `schedule`（scan `17,47 * * * *`、heartbeat `53 */2 * * *`，INFRA-717）——本仓作为自扫消费仓无法建 thin caller（文件名被消费仓路径引用 + heartbeat 按文件名探活双契约钉死），schedule 仅宿主仓生效不影响消费仓 |
| release | `Release Please` | 非门禁：发版管道（schedule/push(paths)/dispatch，DISPATCH_TOKEN，详见第 6 节） |

## 5.1 QA 门禁（`QA` workflow）

`QA` workflow 与 memory-core qa.yml 同构（三触发：pull_request + schedule + workflow_dispatch），job 家族按 infra-core 语义适配：

| memory-core job | infra-core job | 说明 |
|-----------------|----------------|------|
| cli-e2e | cli-e2e | CLI 冒烟测试（`scripts/cli_smoke_test.sh` 接线） |
| coverage-audit | coverage-audit | 分支级覆盖率审计（schedule/dispatch only，PR 时 skip） |
| **hook-lifecycle** | **N/A** | **infra-core 无 hook/gateway/memory 协议栈**（消费仓 memory-core 专属），不适用 |
| business-policy | security-tests | 安全与策略测试（`-m security`，143 用例） |
| schema-migration | schema-tests | Schema 与迁移测试（`-m schema`，262 用例） |
| boundary-security | boundary-security | 边界守卫（`check_boundary.py` + `-m security -k boundary`） |
| full-regression | full-regression | 夜间全量 pytest（schedule/dispatch only，PR 时 skip） |
| qa-ok | qa-ok | 聚合（full-regression 不在 needs 中——夜间红不阻塞 PR 合并） |

### N/A 家族裁剪理由（不允许静默跳过）

**hook-lifecycle（N/A）**：infra-core 是引擎库，不含 hook gateway / session lifecycle / PreToolUse guard / telemetry / integrity-manifest 等消费仓协议栈。这些模块全部在 memory-core `memory_core/` 下（`_gateway_handlers.py` / `_init_finalize.py` / `memory_hook_integrity_*`），infra-core 永不 import memory_core（依赖方向单一：消费仓 → infra-core）。QA 侧无对应测试对象。

**boundary-security（复用而非 N/A）**：infra-core 自有 `scripts/check_boundary.py`（public 仓边界守卫：无 secrets 泄露、无本地绝对路径），已在 CI `guards` job 执行；QA 侧额外跑 `-m security -k boundary` 测试组，形成双重覆盖。

## 6. 发版管道（release-please）

workflow：`Release Please`（`.github/workflows/release-please.yml`），配置 `release-please-config.json`（python release-type），版本权威源 `.release-please-manifest.json`。

### 触发策略

| 触发 | 说明 |
|------|------|
| schedule（每日 2 次） | 北京时间 12:00 / 20:00，批量打包积攒的 conventional commits |
| push(paths) | main 上 `.release-please-manifest.json` 变更（即 Release PR 合并）→ 自动 tag + 发 Release |
| workflow_dispatch | 手动即时发版 |

代码 PR 实时合入 main 不变，发版与合入解耦（批处理模式）。

### Token 铁律：DISPATCH_TOKEN，禁止 GITHUB_TOKEN

release-please 的 `token` 输入必须用 `secrets.DISPATCH_TOKEN`（hdot123 PAT），不能用 `GITHUB_TOKEN`：

1. 仓库默认 workflow 权限为 read 且未开启「允许 GITHUB_TOKEN 创建 PR」——GITHUB_TOKEN 连 Release PR 都开不出来（2026-08-26 run 33007886603 事故）。
2. GitHub 递归防护会抑制 GITHUB_TOKEN 操作产生的 push 事件——Release PR 合并后的 `push(paths: .release-please-manifest.json)` 二次触发失效，tag/Release 永远出不来（memory-core 2026-08-15 v0.29.0/v0.30.0 两次事故，auto-merge 同源教训）。

### 发版链路（v0.1.0 已端到端验证）

```
schedule/dispatch → release-please 扫描 conventional commits
→ 开 Release PR（autorelease: pending，改 manifest + CHANGELOG.md）
→ CI 全绿 → 合并 Release PR
→ push(paths) 二次触发 → 打 tag（vX.Y.Z）+ 创建 GitHub Release
```

- manifest 初始 0.0.0，首个 Release PR 产出 v0.1.0（tag 格式无组件前缀）
- commit message 必须 conventional 格式（feat/fix/perf/chore/docs/refactor/ci/test）；`[INFRA-xxx] 描述` 前缀格式无法被解析、不进 CHANGELOG
- 架构铁律：禁止手动 tag、禁止手改 manifest 版本号，一切版本变更经 Release PR

### 排障

| 症状 | 根因与处置 |
|------|-----------|
| `Input required and not supplied: token` | 仓库 DISPATCH_TOKEN secret 缺失或值为空（2026-08-26 run 33008369603），按 1Password 权威值 `gh secret set` 重设 |
| heartbeat 告警 `self-heal dispatch failed` 且 run 日志 `HTTP 403: Resource not accessible by personal access token` | DISPATCH_TOKEN（fine-grained PAT）缺 **Actions: Read and write** 权限——workflow dispatch（INFRA-578/588 自愈）必需，2026-09-02 INFRA-722：03:02 换新 PAT 时规格遗漏该权限，自愈 dispatch 全部 403，03:45 补权限后恢复（PAT 编辑权限值不变，无需重设 secret）。处置：核对 1Password 条目权限规格（Contents+PullRequests+Issues+**Actions**），编辑 PAT 补权限即可；若值也变则按权威值 `gh secret set` 重设两仓并手动 `gh workflow run` 拉起扫描器；告警 issue 由下个 heartbeat tick 自愈关闭 |
| `GitHub Actions is not permitted to create or approve pull requests` | token 用了 GITHUB_TOKEN，或仓库 Actions 权限被回退为 read 且禁止建 PR，检查 token 与仓库 Actions 设置 |
| Release PR 合并后没出 tag | 合并凭证不是真实用户/PAT（GITHUB_TOKEN 合并被递归防护吞掉 push 事件），用 DISPATCH_TOKEN 或本人凭证重新合并/手动 dispatch 补救 |

## 7. 发版公告链路

infra-core 每次 release 发布（含 patch）时自动广播升级公告到 Mac 侧 webhook，
由 `trigger-release.sh` 按消费方清单逐仓派发 droid 会话自动接单开 pin-bump PR。

### 链路要素

| 要素 | 值 |
|------|-----|
| 公告 URL | `https://ci-webhook.exa.edu.kg/hooks/release-broadcast`（~~repo secret `RELEASE_BROADCAST_URL`~~——该 secret 2026-09-05 C9.3 起摘除＝休眠装置；2026-11-11 复核不在仓 GH secret 面，推送腿零 POST；见下 C9.3/C9.5 后注） |
| Hook ID | `release-broadcast`（`~/.factory/webhook/hooks.json` 条目） |
| 脚本 | `trigger-release.sh`（仓内源码 `webhook-scripts/trigger-release.sh`，经 `sync-webhook-scripts.sh` 同步部署到 `~/.factory/webhook/scripts/`） |
| 路由键 | `engineConsumer: true`（`~/.factory/config/repositories.yml` 仓条目） |
| 接单 skill | `release-gateway`（`~/.factory/skills/release-gateway/SKILL.md`） |
| 认证头 | `X-Release-Token: $RELEASE_BROADCAST_TOKEN`（repo secret，高熵随机值） |

### 核心语义

- **触发**：`on: release: types: [published]`，每次 release 全量含 patch
- **送达语义**：fire-and-forget——2xx 视为已送达路由层，非 2xx 终态（404 / 5xx / 网络失败）走告警路径（`::warning::` + best-effort PostHog 事件），**job 永不 fail**，发版流程永不因公告阻塞
- **per-tag 幂等**：锁文件 `~/.factory/webhook/locks/release-announce-{tag}.json`——per-tag 锁＋每消费者完成记录（`done_consumers`）＋有界重试（`attempts` 达 `MAX_DISPATCH_ATTEMPTS` 上限即保留锁并告警不派发）：锁不存在 → 写锁派发；锁存在且全部消费者完成 → 幂等跳过；锁存在但有未完成消费者 → 仅重试未完成者（DROID_EXIT 逐轮重置）
- **逐仓错误隔离**：单仓失败（工作树脏 / pull 失败 / droid exec 异常）不影响其他仓，跳过原因记入日志
- **零权限 job**：`permissions: {}`，不 checkout 仓库，纯网络送达

### 已知限制

- **HTTP 200 ≠ 接单成功**：adnanh/webhook 对 trigger-rule 不满足的请求也返回 200，
  200 只证明公告已送达路由层，不证明规则命中或脚本执行
- **Mac 离线期间公告丢失**：靠下次发版或手动 reconcile 补齐
- **release 事件平台行为**：GitHub Actions 的 `on: release` 按 tag commit 解析
  workflow 文件——对 tag commit 早于 `release-announce.yml` 落地 main 的旧 release
  做 draft→publish 重发**不会触发公告**（2026-09-04 实证）。补救 = 手动 reconcile。
  该限制属 GitHub 平台行为而非实现缺陷，生产语义不受影响（release-please 自当前
  main 切新 tag，未来自然发版正常触发）

### C9 轮询触发面（2026-09-05 裁定：轮询为默认，推送面休眠可唤醒）

**裁定背景**：公网推送路径被用户 2026-09-04 的 Cloudflare Access 全域门禁拦截（用户安全姿态"默认不对外公开"，且裁定网络侧 agent 永不触碰）；轮询模式零公网入站、`api.github.com` 本机可达性全天实证，成为默认触发面。推送组件保留休眠，配 Service Token 后可随时唤醒，双触发经幂等锁天然共存。

#### C9.1 poll-releases.sh（仓内 webhook-scripts/，生产位经 sync-webhook-scripts.sh 同步）

- **列表式轮询**（非 latest 单点）：`gh api 'repos/hdot123/infraro-core/releases?per_page=20'`（认证，凭据经环境/shell 变量注入，不硬编码、不回显值），遍历返回的全部非 draft release 的 tag，**latest 与非 latest 一视同仁**——保持推送面「每次 release 全量广播、含 patch」的语义等价，`--latest=false` 的探针 release 同样可被发现（探针可见性的设计依据）。
- **幂等语义**：per-tag 锁即"已见状态"，锁内 `done_consumers` 数组记录每消费者完成（`~/.factory/webhook/locks/release-announce-<tag>.json`，复用既有锁体系，零新增状态文件）。tag 无锁 → 调用本仓库内 `trigger-release.sh <tag> <release_url>`（锁创建与逐仓派发由其负责）；有锁 → 读锁判重：全部消费者完成 → 跳过记日志，有未完成消费者 → 重入 trigger-release.sh 仅重试未完成者（`attempts` 达上限即保留锁不派发；「已见状态」＝该 tag 已入轮询视线，占位锁 `consumers:[]` 语义＝全部完成，不触发重派）。
- **首装自举 `--init`**：为当前全部现存 tag 预建锁（一次性，登记装置）——避免首跑把历史 tag 全量当新公告派发。
- **工程约束**：bash 3.2.57 兼容；API 失败/超时 → 日志留痕 + exit 0（不进 crash loop，下个周期自然重试）；token 经环境变量/gh 凭据注入不落日志；契约测试覆盖（锁存在跳过/无锁调用/自举/API 容错四分支，另含列表式断言——非 latest release 可被发现）。

#### C9.2 宿主 launchd 定时器

- plist `com.factory.poll-releases`（~/Library/LaunchAgents/），`StartInterval=300`（5 分钟），日志落 `~/.factory/webhook/logs/poll-releases.log`；装载/存活验证 = `launchctl list` + 日志时间戳序列。

#### C9.3 推送面休眠（可逆装置）

- 摘除 repo secret `RELEASE_BROADCAST_URL`（登记装置，恢复 = 重设该 secret 即唤醒推送；`RELEASE_BROADCAST_TOKEN` 保留不动——仅 URL 缺席即足以休眠）。release-announce.yml 组件与契约测试**保留不删**——其"secret 缺失 → `::warning::` + 优雅跳过"分支即休眠态（发版事件到来时零 POST、零失败）。
- **双触发共存**：同 tag 双触发经幂等谓词判重（done_consumers 每消费者完成记录）——全部消费者完成 → 后到方跳过；有未完成消费者 → 后到方重入仅重试未完成者（attempts 有界，DROID_EXIT 逐轮重置），单消费者不重复派发；极端同秒双到最坏产生重复 bump PR，由下游 CI 门禁拦截。
- **2026-11-11 死腿复核（frontdoor-notify-leg 同面核查）**：休眠装置经复核仍生效——`RELEASE_BROADCAST_URL` 不在仓 GH secret 面（gh secret list 实证），且上游转发域名 ci-webhook.exa.edu.kg DNS 无记录（登记册已退役表）——即使误配 secret，推送目标亦不存在。推送腿现属**死推送腿休眠在位**：零 POST、零失败、无副作用；活触发面＝宿主 poll-releases launchd 轮询（在役），升级分发不受影响。推送组件（workflow/契约测试/hooks.json 条目）退役与否已登记待大哥裁（external-parts-registry 待办区），未裁前原样保留。

#### C9.4 语义变更

- "Mac 离线公告丢失 → 下次发版补齐" 升级为 "轮询自动补齐（≤1 个轮询间隔）"；手动 reconcile 降级为可选兜底；推送唤醒后为秒级加速道。onboarding §6 与仓内 architecture.md 同步改写。

#### C9.5 CI 完成通知链（已退役，2026-11-11）

> **退役定谳（frontdoor-notify-leg，2026-11-11）**：本节所载 GitHub Actions notify
> job 腿（ci.yml `notify-ci-complete`，"Notify CI complete to webhook gateway"）
> 已整体退役拆除。死因：上游 webhook 网关链（exa.edu.kg webhook 域，CF webhook
> Worker ＋转发域名）2026-11-10 23:41 由大哥删除，本腿向死地址投递持续 404；
> strict 模式（vars.WEBHOOK_NOTIFY_STRICT=true）使投递失败落红，致当日全部已验
> PR 最终汇总各带 1 红叉；且该通知已无活消费者——CI 完成通知的实际承接走
> GitHub App→腾讯 receiver 账本链，与本腿无关。拆除面＝job 本体＋补偿过滤步
> （droid-autofix notify_filter）＋配置/凭证引用面；退役连引用面全仓扫描清零表
> `evidence/notify-leg-retirement-2026-11-11/scan-report.md`。以下原文保留作
> 历史链路记载（退役考古用），**不再描述在役行为**：

- **全链路**：GitHub Actions notify job → webhook 网关两跳（`X-API-Key` 过白名单 → `X-CI-Token` Worker 校验）→ ci-webhook（Worker 附加 `X-Gateway-Secret`，WAF 层）→ Mac:5555 → `trigger-ci-droid.sh <PR> <branch> <sha> <status>` → 读 `locks/pending-ci-{PR}.json` → 按其 `session_id` 路由注入（pending 由 `write-pending-ci.sh` 在 PR 注册时落盘）
- **上游发起腿（notify job，2026-10-12 重设计，#314 事故后续）**：
  - **URL 走仓库变量 `CI_NOTIFY_WEBHOOK_URL`**——配置与凭证分离：URL 是可审查可审计的配置而非机密，变更走 `gh variable set`（API 留审计痕迹），CI 工作流零写死域名（FQDN 守卫测试兜底禁止明文回流）
  - **双 token 两跳，职责分工**：第一跳 `X-API-Key: secrets.GATEWAY_GW_TOKEN` 过网关白名单（Actions runner IP 不在 hooks 白名单段），第二跳 `X-CI-Token: secrets.N8N_CI_TOKEN` 由 webhook Worker 校验；连同 ci-webhook 侧 `X-Gateway-Secret` 共三凭证互相独立，任一泄露不足以打通全链
  - **fail loud**：前置校验 step 对变量/凭证缺失大声失败并指明名称（报错含 `gh variable set` 修复指引），不静默跳过、绝不回退写死值；送达码 `HTTP_CODE` 成功失败均回显留痕（审计面），strict 模式（仓库变量 `WEBHOOK_NOTIFY_STRICT=true`）非送达即红
  - **两跳送达语义（strict 实际作用域）**：链路是「Actions → webhook 网关/Worker（第一跳）→ Mac:5555（第二跳）」两跳。第二跳失败（Mac 休眠/Tunnel 断）时 Worker 入箱持久接受仍回 200（`queued:true`），notify 不红、合并不被冻结，出箱 cron 稍后补投；strict=true 实际只对**第一跳故障**（DNS/CF 不可达、白名单/鉴权 401/403）与**双重故障**（第二跳失败且出箱 Durable Object 也不可用 → 502）生效——那正是通知链真断、红是正确信号的场景。平台 Ruleset required checks 不含 notify-ci-complete，把 notify 红变成合并阻断的是守卫腿自身的零红判定，属仓库语义而非平台要求
- **历史备注**：早期形态为 n8n 直连（URL 存 secret `N8N_CI_WEBHOOK_URL` + `?gw=` 查询串认证）；n8n 已于 2026-09-08 退役，该 secret 自 2026-10-12 重设计起闲置（名字待退役收尾清理），现行形态以上述为准
- **发起者绑定（verify-not-rebind）**：pending 带 `session_id` 时仅探活该会话——活着注入；死亡走 notify-only fallback（**零执行体**：守卫判定后仅落 `notify-suppressed` 审计记录 + PostHog 事件即退出，不派发任何 agent 会话）；**绝不重绑到其他会话**；`session_id=null` 且 source=session 时宁丢勿错（跳过注入 + `ci_no_route_target` 遥测）；source=scanner 永不注入 Mac 会话
- **Mac 腿纯通知化（2026-10-19 合并管线整合 v3.2.2 裁定：Mac 腿退役为纯通知面）**：`trigger-ci-droid.sh`（仓库版）与 `ci-timeout-watchdog.sh` 的 fallback droid 派发执行体（前 spawn 分支）已删除，全链**零执行启动、零合并语义**——合并由仓库守卫腿（auto-merge 管线，REST 两门绿判）独立推进，不依赖也不等待通知注入。历史形态「fallback 新开 droid exec 接管合并 + 注入文案含合并指令与 SKIPPED 豁免」随执行体一并退役；探活失败/无 pending 路径一律走记录型 fallback。**部署方向铁律：同步只能从仓库 → Mac 副本（`sync-webhook-scripts.sh`），禁止 Mac 副本反向覆盖仓库**
- **404 豁免收窄**：探活 404 后仅当 index 条目 ≤30min 活跃**且** `mission-session` 标签 `role=orchestrator` 双匹配才仍注入；其余一律 fallback，杜绝向无关会话错投（Bug#002 根治）
- **per-SHA 幂等**：fingerprint 键 `session:pr:sha`（同 SHA 重复事件跳过）；成功注入向 pending `injections[]` 追加 `{sha, injected_at, message_id}` 审计条目（顶层 `injected_at`/`message_id` 兼容字段保留，watchdog 依赖）
- **session_id 捕获（禁止猜测）**：`--session-id` 显式传参 > null + `ci_session_id_unresolved` 告警；进程血缘探测经实测结构性不可行（droid 为共享 daemon，无 pid→session 注册表），按 cwd/mtime 猜测正是 Bug#002 根因，已从代码面删除

## 8. 演进路线

- M2：引擎移植（copy-not-move）——`src/infra_core/engine/` 落地 scanner 家族 + argparse（`--repo-root` / `--report-only`）
- M3：memory 规则包迁入 `packs/memory/`；version_sync 整体迁入 + resign 注入钩子
- M4：workflow 抽取为 reusable workflows + composite actions，消费仓切 thin caller
- M5：webhook 脚本同步源迁入
- M6：引擎仓自扫配置修复（INFRA-659）+ shared-workflows 退役（VAL-HARD-104）+ check_config_yml rule_packs 展开计数（v0.7.1/#104）
