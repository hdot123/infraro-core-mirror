# infraro-core

组织级演进引擎：自进化/审计/门禁体系的共享基础设施。

## 定位

infraro-core 是从 memory-core 抽离的组织级共享引擎，提供：

> **可见性现状（2026-09-25 flip 完成）**：本仓已转为**私有引擎仓**（真源）；对外交付统一经公开镜像仓 [hdot123/infraro-core-mirror](https://github.com/hdot123/infraro-core-mirror)——release 机械同步、确定性脱敏变换（内网标识过滤替换）、只读（无 issue/PR）。此前的公开仓直连交付形态已由「私有真源 + 官方公开镜像」取代。

- **四层体系**（Evolution Core / Governance / Rule Packs / Delivery）：Evolution Core 核心能力（scanner、utils、adapters、heartbeat、self-audit、version-sync）+ Governance 治理判定（`governance.py` + `substrate/gates/`）+ Rule Packs 规则包（memory pack：daily-audit、layout-audit、hygiene、error-patterns 等）+ Delivery 交付编排（workflows / actions / shell / webhook 脚本 / droid-review 分片发布 / 锚点助手与 anchor_gate 等寄居件）。权威归属表与路径清单见 [`docs/architecture.md` §1.1](docs/architecture.md)
- **webhook 脚本**：manifest + trigger 家族（生产同步源）+ dispatch-ledger 派发账本与日预算计量（observe-first，超限告警放行）
- **CI/CD**：reusable workflows + composite actions
- **CLI**：infra-cli 统一入口
- **发版公告链路**：引擎发版时自动广播升级公告，消费仓自动接单开 pin-bump PR（详见[发版公告与下游自动接单](#发版公告与下游自动接单)）

**全仓模块化现状（第三步 2026-11-22 落地）**：16 功能模块＋6 共享区（charter 化）覆盖全仓 100%——登记改判不搬文件，模块 id/schema 零变更，守卫与面墙执法面净增。登记真源 [`docs/specs/modules.toml`](docs/specs/modules.toml)＋[`docs/specs/module-capabilities.toml`](docs/specs/module-capabilities.toml)；守卫 [`scripts/check_module_wall.py`](scripts/check_module_wall.py) CI 恒跑。收档包见 [`evidence/step3-modularization/closeout/`](evidence/step3-modularization/closeout/)。

**API 面墙现状（第四步 2026-11-24 落地）**：面墙执法从归属判词升格为 **API 契约**——符号级 import（api 双形态）、事件/制品/状态读/本地 uses 协作判词、混合变更守卫（mixed-registry-change）；判词 4→9，全部「只增不改」。登记真源不变（两 TOML，schema v3/v4 协作键）；守卫 [`scripts/check_module_wall.py`](scripts/check_module_wall.py) 仍 stdlib-only、CI guards 恒跑（`--full-repo`）。`--impact` 受影响消费方推导（四面：api/events/artifacts/state_reads）；对照表机械生成闭环 [`evidence/step4-api-wall/closeout/gen-crosswalk-table.py`](evidence/step4-api-wall/closeout/gen-crosswalk-table.py)（render/verify/selftest）。顺带根治 QG 合入链死锁（wr 腿独立 concurrency 组＋判别器修复）。收档包 [`evidence/step4-api-wall/closeout/`](evidence/step4-api-wall/closeout/)（三态区分；12 条静态不可判定形态登记于 [`docs/specs/module-capabilities.toml`](docs/specs/module-capabilities.toml) `probe_classification` uncovered，不虚称全覆盖）。

## 旧世界引擎层下线状态

- org 旧引擎仓（hdot123-org / infra-core，运行时拼接构造的冻结仓）已于 2026-09-18 正式下线：archived=true，18/19 workflow 已停用（仅 Dependency Graph 内置件保留，GitHub 不可禁用）。
- 全部能力已迁移到新世界双仓：引擎仓 hdot123/infraro-core + 声明仓 hdot123/infraro。
- 交付标准详见声明仓 docs/delivery-standard.md（三层交付模型 + 机械验收门）。
- 终局处置记录见 substrate/infra-core-termination-record.md。

## 安装

要求 Python 3.12（`requires-python = "==3.12.*"` 锁定）。

### 获取 Python 3.12

```bash
# 方式一：Homebrew
brew install python@3.12

# 方式二：uv（推荐的 Python 版本管理器）
uv python install 3.12
```

### 安装 infraro-core

```bash
# 从源码安装（开发模式）
pip install -e .

# 从公开镜像仓安装（免认证；pin 到已发布 release tag，当前最新 v0.35.0——
# 升级由发版公告链路自动接单 bump；下方 pin 为快照基线，勿照抄旧锚）
# 真源（本仓）已于 2026-09-25 转为私有，镜像仓是唯一公开消费面，release 机械同步
pip install git+https://github.com/hdot123/infraro-core-mirror.git@v0.35.0

# 安装开发依赖
pip install -e ".[dev]"
```

## 使用

### CLI 命令

```bash
# 查看帮助
infra-cli --help

# 扫描仓库（只读模式，不创建 issue）
infra-cli scan --report-only --repo-root /path/to/repo

# 审计（尚未实现，cli.py 当前固定 return 1）
infra-cli audit --target /path/to/project

# 版本同步
infra-cli version-sweep --target /path/to/project

# venv 环境工具组（创建独立 venv 并安装依赖）
infra-cli venv create --path .venv --extras dev
```

独立审计入口（随包安装提供）：`infra-self-audit`、`infra-daily-audit`、`infra-layout-audit`、`infra-hygiene-audit`、`infra-error-patterns`。

### 规则包

消费仓通过 `.evolution/config.yml` 声明使用的规则包：

```yaml
rule_packs:
  - pack: memory

audit_tools:
  - name: consistency_check
    command: "memory-consistency-check --json"
    output_format: json
```

### 消费仓接入

新仓库接入引擎只需三件事：复制 thin-caller workflow 模板、声明 `.evolution/config.yml`、配置 secrets，引擎版本由 workflow 引用（SHA 级真源 job.workflow_sha）决定，经 pip install git+ 从**镜像仓**交付（唯一公开消费面，真源引擎仓已转私有），非 Python 仓通过条件安装守卫自动跳过。接入资格注意三套独立控制：仓库权限、scheduler 白名单、runner 类型互相独立（公开仓 GitHub-hosted runner / 私有仓自建 runner），仓库权限不蕴含引擎资格。详见[消费仓接入指南](docs/onboarding/consumer-onboarding.md)，thin-caller 模板位于 `docs/onboarding/templates/`。


## 发版公告与下游自动接单

infraro-core 发版时，通过轮询触发面（默认，唯一在役）自动广播升级公告，消费仓（`engineConsumer: true`）自动接单开 pin-bump PR，CI → auto-merge 闭环。

**链路要素**：
- **轮询触发面**（默认，唯一在役）：`poll-releases.sh` + launchd 定时轮询 GitHub Releases API，发现新 release 后调用 `trigger-release.sh`
- 推送触发面：原 `release-announce.yml` workflow 已随死推送腿退役删除（2026-11-11——上游转发域名已死＋secret 休眠装置在位，推送面零 POST；退役注见 docs/architecture.md §C9.3）
- **接单 skill**：`release-gateway` skill 指导 droid 升级消费仓 infraro-core pin（pyproject git+、workflow @tag、测试断言、文档等）
- **幂等保证**：per-tag 锁文件，重复触发零副作用

**消费仓接入**：在 `~/.factory/config/repositories.yml` 中添加 `engineConsumer: true` 标记即可自动接收升级公告。

详细架构：[`docs/architecture.md` §7 发版公告链路](docs/architecture.md) § C9 轮询触发面；消费仓接入指南：[`docs/onboarding/consumer-onboarding.md`](docs/onboarding/consumer-onboarding.md)。组织治理规范与「批准即执行」变更 playbook：[`docs/governance/`](docs/governance/)（org-governance-spec.md / change-playbook.md / source-of-truth.md / templates/ / correction-plan.md），供下一个 mission 执行。

## 架构

```
infraro-core/
├── src/infra_core/
│   ├── engine/          # 自进化引擎单源（scanner/utils/adapters/heartbeat/self-audit/version-sync/锚点助手）
│   ├── packs/           # 规则包（memory 等，经 entry points 发现；memory 为平铺模块 + 门面）
│   ├── shell/           # shell 辅助层（auto-merge/branch-cleanup 家族源码）
│   ├── governance.py    # 治理自检（受保护路径修改判定，fail-closed）
│   └── cli.py           # infra-cli 统一入口
├── actions/             # composite actions（auto-merge / branch-cleanup / droid-review-aggregate / governance-check）
├── .github/workflows/   # reusable workflows + CI/QA 门禁
├── webhook-scripts/     # webhook 脚本（生产同步源）
└── tests/               # 测试套件
```

## 开发

### 版本对齐说明

CI 通过 `runner-tools.toml` 固定工具版本（见 `[tools]` 段）。本地开发建议与 CI 对齐：

```bash
# ruff：CI 钉 0.16.3，本地建议安装同版本
pip install ruff==0.16.3

# actionlint / shellcheck：CI 使用宿主二进制，本地需单独安装
brew install actionlint shellcheck
```

版本不一致可能导致本地通过但 CI 失败（或反之），以 CI 为准。

### 本地开发流程

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest

# 代码检查
ruff check .
ruff format --check .

# GitHub Actions 检查
actionlint
```

### 全流程测试计划与 live-truth 探针

- 全流程测试计划入口：[docs/guides/fullstack-test-plan.md](docs/guides/fullstack-test-plan.md)
- live-truth 探针用法：`python3 scripts/livetruth_probes.py --t1`（本地零凭证）/ `--t2`（gh 只读巡检）/ `--t3`（Mac 本机快照） / `--t4`（月度聚合·人工触发）；T3 挂载为周检的设计口径见脚本头注释

## 治理自检 dry-run

governance 门禁（workflow `Evolution Governance` + composite action `actions/governance-check`）的判定核心可本地模拟验证（fail-closed、路径感知）：

```bash
# 非 owner 修改受保护路径 → 退出码 1（拒绝）
python -m infra_core.governance --author someone-else --files .evolution/config.yml

# 非 owner 修改普通文件 → 退出码 0（放行）
python -m infra_core.governance --author someone-else --files README.md

# owner 修改受保护路径 → 退出码 0（放行）
python -m infra_core.governance --author hdot123 --files .evolution/config.yml
```

## 命名契约

以下字符串构成隐式契约网络，任何一处改动会静默杀死 auto-merge/watchdog：

- workflow 名：`Droid Auto Review`、`Evolution Governance`、`CI`、`QA`
- check 名：`droid-review`（job key）、`Block non-owner governance modifications`（governance job 显示名）
- artifact 前缀：`droid-review-debug-`
- workflow 文件名：`evolution-scan.yml`

详见 [architecture.md](docs/architecture.md)。

## License

MIT

## 防线现状（2026-09 审计防线加固）

本仓库已完成四项审计防线加固，

- **接口门（Gate1）fail-closed**：模板 / tags 不可验证时显式红而非软通过（`substrate/gates/gate1_interface.py:306,327-332`）；
- **heartbeat liveness conclusion 维度**：conclusion ∈ {failure, timed_out, cancelled} 连续 3 次判 stale，streak 告警穿透 self-heal 抑制链（`src/infra_core/engine/evolution_heartbeat.py` streak 判定+穿透）；
- **零红聚合时序**：ci-ok 内零红聚合在 droid-review 轮询之后执行（`.github/workflows/ci.yml` ci-ok step-order + `TestCiOkStepOrder`）；
- **Core↛Delivery 反向 import**：由 AST 契约测试强制（`tests/test_core_delivery_import_contract.py`）。

## CI / 分支保护 / 治理基线（2026-09 现状）

### CI 结构

CI 门由可复用 workflow 组成，聚合为显式 check：

- `quality-gate`：外层聚合门，把 ci / qa / substrate 三路结论收敛为单一 required check
- `ci-ok`：pytest（`-rA` 逐测试结果行）、集成 / e2e / guards / health-check 聚合门（内部已轮询 droid-review）
- `qa-ok`：QA 门聚合（正确处理 schedule-only job 的 skipped 状态）
- `substrate-gate-suite`：substrate 五门聚合（job 显示名即 required context）

release-please 发版链路经 `setup-venv` composite action 使用 uv relock，保证发版 PR 与 tag 的锁文件一致性。

### 分支保护硬化

main 分支 ruleset（active，作用域 `~DEFAULT_BRANCH`）：

- required checks = `quality-gate` + `substrate-gate-suite`（R-29(b) 两门口径，2026-11-27），strict（要求分支最新）
- pull_request：squash-only、0 审批（自动化骨干仓）+ unattributed 变更额外审批、review 线程必须解决
- `non_fast_forward`（禁强推）、`deletion`（禁删分支）、`required_linear_history`；bypass actors 为空——owner 亦无豁免
- fork PR 由 droid-review fail-closed 身份检查拦截（见下文 Fork PR 政策；审查暂停期 droid-review 不在 required 名单——R-29(b) 两门口径）

### 治理基线（2026-09 账号级全量施工）

- **GITHUB_TOKEN 默认权限 `read`**，且禁止 GITHUB_TOKEN 审批 PR；workflow 级 write 已下放到 job 级
- **allowed actions 收敛为 `selected`**：github-owned + verified 放行，叠加 `hdot123/*` 白名单；本仓额外保留 `googleapis/*`（release-please 链路依赖）
- **secret scanning + push protection 已启用**（本仓 2026-09-25 转私，公开交付面由镜像仓承担，私有仓计划限制依旧，见治理报告 blocked-by-plan 清单）
- **`production` environment**：发版与公告链路 job 走 required reviewer 审批门（branch main + tag `v*`）
- **CODEOWNERS + Dependabot**：owner 兜底 + 敏感路径；依赖更新覆盖 github-actions / pip（本仓）
- **预算守卫**：`.github/workflows/actions-budget-guard.yml` 每周汇总各仓 runs 分钟数与失败率，超阈值开 automation Issue
- **派发预算计量（observe-first）**：Mac 侧派发脚本（trigger 家族 + gateway-patrol）与 `droid-task.yml` 的 `Budget record (observe-only)` 步骤统一接入 dispatch-ledger 日预算计量——当日 UTC 窗口按 source 计数，上限 env 配置；正常发 `budget_ok`、超限发 `budget_over_limit` 并告警后放行（不拒发），基建不可用 fail-open（`budget_unavailable`）。对账面：`~/.factory/webhook/status/ledger/`（records + by-ref + events.jsonl 事件流），漂移经 `sync-webhook-scripts.sh --check` 把关
- 账号级 27 仓（Tier A/B/C）已按同一基线施工，本仓为参照实现；其余仓为同构副本

### droid-review 自定义模型（go-github + dynamic routing）

BYOM 链路（droid exec AI 评审）已同步至 main @ a17ad26 的最新配置（服役 PR #137 合入）。新链路基于 CF AI Gateway 的 go-github worker + 动态路由，完全脱离旧 NVIDIA Kong 内网。

- **baseUrl**：`https://gh.lumivane.dpdns.org/compat`（CF AI Gateway go-github 网关 + 动态路由）
- **模型**：`dynamic/droid-review`（路由名不变，上游映射在 dashboard 侧配置；2026-10-30 起上游 = GLM 官方 coding 端点），模型 id `custom:DeepSeek-V4.1-Flash-Go`（不含内部拓扑字符串，避免 substrate gate3 泄露检查）
- **认证要素（CF 路由模式，2026-10-30 起）**：`cf-aig-authorization: Bearer <GO_GITHUB_RUN_TOKEN>` + `x-ci-key: <WORKER_CI_KEY>`（Worker 门禁）。客户端 `Authorization` 由 Worker 一律剥离、不透传——上游 provider 认证统一由 CF AI Gateway 端存储的 credential 承担（GLM key 只存 CF 端，CI 不携带）。`x-opencode-session`/`x-opencode-request` 已随上游切换退役（新 opencode SDK 与 GLM 官方均为标准 Bearer，专用头不再发送）
- **密钥位置**：1Password vault `sever`（「Cloudflare AI Gateway / lumivane / 调用凭证」对应 GO_GITHUB_RUN_TOKEN；WORKER_CI_KEY 两处同源=Worker secret CI_KEY+本仓 Actions secret）；仓库/runner-hub secrets 注入，文档零明文密钥
- **手动重试**：`droid-review.yml`（workflow_dispatch）接受同款 secret（`go-github-run-token` / `worker-ci-key`）；班长制两段式切换后分片 reusable 已退役（2026-10-30）

## 异常承接（Exception Catcher）

统一异常承接件（mission「异常承接机制补全」落地）：五源失败 run 的单源承接口，取代 droid-task 旧失败兜底腿（旧腿已退役并入承接件，存量卡经双闸标题检索收养，单一事实源）。

- **触发面**：[`.github/workflows/exception-catcher.yml`](.github/workflows/exception-catcher.yml) —— workflow_run 五源监听（CI / QA / Quality Gate / Board Sync / Droid Task Executor，failure 与 timed_out 均承接）＋ schedule 对账兜底（并发丢弃 run / 持续红 / 开放卡恢复三类盲区）＋ workflow_dispatch 手动口；pve 自建 runner 执行。
- **判定单源**：[`scripts/exception_catcher.py`](scripts/exception_catcher.py) 纯函数模块（决策与副作用分离），测试 [`tests/test_exception_catcher.py`](tests/test_exception_catcher.py)（134 例）。
- **行为链**：失败 → 指纹去重（一源一张未消卡）→ 中文 issue 卡（run 链 / 失败 job / 失败 step / 首错 / 成因判定）→ xc-frames 台账计数 → 恢复检测（同源转绿自动评论+关闭）→ 升级（2h 滑窗 ≥2 帧 → rootfix-required 标签＋卡内 @，标签幂等）；needs-triage 不经此件自动打。
- **权限与滚出**：顶层只读权限，job 级 issues:write 经 DISPATCH_TOKEN；`XC_KILL_SWITCH` 总闸（默认关）＋ `XC_DRY_RUN` 三态（默认 auto，先观察后动手）。当前 `XC_KILL_SWITCH=enabled`、`XC_DRY_RUN=auto`，live 轮经 dispatch `dry_run=false` 实弹验证（卡 #619-#632 全链自动立卡/去重/升级/恢复关闭）。
- **红线**：`scripts/check_zero_red.sh` 与 `scripts/quality_gate_judge.py` 零改动（相对基线 5a6228d 零 diff）。
- **治理文档**：失败点位清单 [`docs/guides/exception-point-inventory.md`](docs/guides/exception-point-inventory.md)、切割/退役验尸协议 [`docs/guides/cutover-autopsy-protocol.md`](docs/guides/cutover-autopsy-protocol.md)、外部部件登记册 [`docs/governance/external-parts-registry.md`](docs/governance/external-parts-registry.md)（含影子派发面清理存证：腾讯 SCF 派发器/拓扑函数已退役删除，接收器＋COS 台账保留为记账管线）。

## Fork PR 政策（droid-review）

自 v0.15.2 起（PR #250），droid-review 链对 `pull_request_target` 事件做 fail-closed 身份检查：PR head 来自 fork（`head.repo` != 本仓）或 `head.repo` 缺失时，AI 审查直接失败退出，防止 fork 经 AGENTS.md 注入指令操纵审查。同仓分支 PR 不受影响；维护者可通过 `workflow_dispatch` 手动触发审查.

<!-- Variables updated: 2026-09-25 -->

## doc-lane 分流与人工合入 only（2026-11 闸门面）

纯文档 PR（doc-lane）走独立检查面，且**永不自动合并**——人工合入 only：

- **lane 判定**：白名单＝根目录 `*.md`＋`docs/**/*.md`＋`evidence/**/*.md`，判定只看 diff 文件清单（不看标签/标题/分支名）；单源 [`scripts/check_doc_lane.py`](scripts/check_doc_lane.py)（board-sync 侧自包含复刻与之一致，AST 同步锁）。diff 为空／清单取不到／重命名跨界／混入白名单外任一文件 → fail-closed 回全流程。
- **lane 内检查**：三项文档确定性检查（逐字契约 `tests/test_documentation_contract.py`＋分类守卫 `scripts/check_doc_classification.py`＋边界扫描 `scripts/check_boundary.py`）；代码闸照跑不作 lane required。
- **合并腿跳过**：board-sync 四自动合并腿（R2② 直合／tick 定向直合／queue-guard 销账／selfheal-bootstrap writeoff）与老 auto-merge 管线（`classify_pr` → `pending`）对 lane PR 一律零合并动作（判定单源 `scripts/board_sync_parse.py::should_auto_merge`／`queue_guard_merge_verdict` 的 `LANE` 判词）；lane PR 自动挂 `documentation` 标签（仅可见性，判定禁止消费标签）。
- **反假绿双锚**：QG 判官非终态等待耗尽收 neutral/cancelled（非红非绿，留痕 `PENDING_TIMEOUT`），合并判定只认 `success`——neutral/cancelled 天然不溜合；skipped 禁止语义不动。

## 闸门面：QG 终局采样（F3）

Quality Gate 判官（[`scripts/quality_gate_judge.py`](scripts/quality_gate_judge.py)）从单发快照升级为**有界终局采样**（间隔 30s、预算 ≈9.5min）：peer 非终态帧不再即时假红；终态 success→绿、failure→红照判照拦；等待耗尽→ `PENDING_TIMEOUT` 留痕＋neutral/cancelled 承载（unlock-rerun 上限 3 次与 CI/QA workflow_run 事件链补终判）。lane PR 的 QG peer 集只含 `doc-checks`。


