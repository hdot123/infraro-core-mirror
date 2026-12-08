# 消费仓接入指南（Consumer Onboarding）

把组织级演进引擎（scanner / 审计 / 门禁）接入一个新仓库，只需要三件事：
复制 thin-caller workflow 模板、声明 `.evolution/config.yml`、配置 secrets。
执行体全部由 `hdot123/infraro-core` 的 reusable workflows / composite actions
承载，消费仓**零脚本副本**。引擎版本由 workflow 引用（SHA 级真源）决定——
`job.workflow_sha` 解析当前 reusable workflow 文件所在 commit，经
`pip install git+https://…infraro-core.git@<ref>` 直接交付，PEP 610
`direct_url.json` `commit_id` 双断言防漂移。Python 消费仓的 `pyproject.toml`
pin 仅决定本地 CLI 面版本（齐步走义务保留），见 §5。

模板目录：[`docs/onboarding/templates/`](./templates/)（可整目录复制）。

---

## 1. 前置条件

- GitHub 仓（org 内私有仓亦可引用本公开引擎）；
- runner 标签 `[self-hosted, pve-linux]` 可用（org 共享池 `memory-runnerz`）；
- 仓owner能配置 Actions secrets / variables。

## 2. Thin-caller workflow 模板

| 模板文件 | workflow 名（字节级契约） | 触发 |
|---|---|---|
| `templates/evolution-scan.thin-caller.yml` | `Evolution Scan` | schedule `13,43 * * * *` + dispatch |
| `templates/evolution-heartbeat.thin-caller.yml` | `Evolution Heartbeat` | schedule `47 */2 * * *` + dispatch |
| `templates/branch-cleanup.thin-caller.yml` | `Branch Cleanup` | schedule `0 * * * *` + `pull_request [closed]` + dispatch |
| `templates/evolution-governance.thin-caller.yml` | `Evolution Governance` | `pull_request_target [main]` |

**命名契约（NEVER break）**：workflow `name:` 与 job 显示名是 auto-merge /
branch protection / watchdog 的隐式契约网，复制模板后**不要改名**。
governance 模板的 job `name: Block non-owner governance modifications`
是 branch protection required check 的精确名。

安装：

```bash
cp docs/onboarding/templates/*.thin-caller.yml <你的仓>/.github/workflows/
cp docs/onboarding/templates/actionlint.yaml <你的仓>/.github/
# 去掉 .thin-caller 后缀
cd <你的仓>/.github/workflows
for f in *.thin-caller.yml; do mv "$f" "${f%.thin-caller.yml}.yml"; done
```

> `.github/actionlint.yaml` 声明自建 runner label（`pve-linux`），缺了它
> `actionlint` 会对模板的 `runs-on` 报 unknown-label。本地验证需在 git 仓内
> 执行（actionlint 以 repo root 定位该配置）。

## 3. `.evolution/config.yml`

消费仓根目录声明规则包（governance 保护该文件，非 owner 改动会被
`Evolution Governance` 门禁拒绝）：

```yaml
# Human-maintained governance config. Scanner reads only, never writes.
max_issues_per_tick: 1
max_self_audit_issues_per_tick: 1
max_code_hygiene_issues_per_tick: 1
max_inflight_prs: 10
severity_order: [critical, warning, info]
dedup_label: evolution-found
isolation_threshold: 3
failure_label: evolution-isolated

# 规则包：展开 infra_core.packs.memory 的 ToolSpec 清单
# （daily_kb_audit / audit_layout / code_hygiene_audit / error_patterns /
#   evolution_self_audit，命令均为 infra-* 入口，--repo-root 指向扫描目标）
rule_packs:
  - pack: memory

# 协议自有工具以 inline audit_tools 声明（memory-* 命令属于消费仓自身协议栈）
audit_tools:
  - name: consistency_check
    command: "memory-consistency-check --json"
    output_format: json

snapshot_limit: 100
```

要点：

- `rule_packs` 同名 inline 条目**按名覆盖** pack 定义（override-by-name）；
  `enabled: false` 显式禁用单个工具（私用项目差异化场景）。
- registry 模式的 error_patterns（`output_format: registry_jsonl` +
  `source_file`）是 memory-core dogfood 特有覆盖；一般消费仓直接用 pack
  默认（stdout jsonl）即可。

### suppress.json（抑制已知 findings）

消费仓可在 `.evolution/suppress.json` 声明需抑制的 finding 列表（非 Python 消费仓
首次接入时建议创建空结构以避免 EVOLUTION_SUPPRESS_MISSING critical finding）：

```json
{
  "suppressed": []
}
```

scanner 读取该文件后会跳过 `suppressed` 列表中的 finding（按 rule+path 匹配），
不创建 GitHub issue。适用于已确认但不需立即修复的 legacy findings 或误报。

## 4. Secrets 清单

| Secret | 用途 | 哪些模板需要 |
|---|---|---|
| `DISPATCH_TOKEN` | PAT（owner 身份）：Issue/label 写入、auto-merge、self-heal | scan / heartbeat / branch-cleanup / auto-merge |
| `FACTORY_API_KEY` | droid-review BYOM 调用 | droid-review 系 |
| `LUMIVANE_KONG_KEY` | droid-review BYOM 公网代理 | droid-review 系 |
| `LINEAR_API_KEY` | Linear 状态核验（auto_close_resolved fail-closed） | scan / branch-cleanup |
| `N8N_CI_WEBHOOK_URL` | 已闲置（n8n 2026-09-08 退役；2026-10-12 重设计起通知 URL 改走仓库变量 `CI_NOTIFY_WEBHOOK_URL`；**2026-11-11 通知腿整体退役后该变量面亦废弃**——CI 完成通知链已拆除，见 architecture §C9.5 退役注）；secret 名为历史资产名，退役收尾时删除 | 仅宿主 webhook 子系统 |
| `N8N_CI_TOKEN` | ~~CI 完成通知第二跳凭证~~（通知腿 2026-11-11 整体退役，消费面已清零；secret 名为历史资产名，退役收尾时删除） | 仅宿主 webhook 子系统 |

> 前四个是消费仓接入演进引擎所需；后两个仅宿主 webhook 子系统使用。
> Values 不落仓库、不落日志；`gh secret set <NAME>` 写入。

Repo **variables**（`gh api repos/<org>/<repo>/actions/variables`）按需配置：
`BRANCH_AGE_MERGED_HOURS` / `BRANCH_AGE_CLOSED_HOURS` /
`BRANCH_AGE_ORPHAN_HOURS`（branch-cleanup 阈值）、`LINEAR_PROJECT_<REPO>_ID`
（Linear 项目同步）、droid-review 预算组（`LEAD_TIMEOUT_MINUTES` /
`VALIDATOR_TIMEOUT_MINUTES` / `LEAD_MAX_TURNS` / `VALIDATOR_MAX_TURNS` 等，
缺省回退内置默认值）；
宿主侧另有 CI 完成通知 URL `CI_NOTIFY_WEBHOOK_URL` 与 strict 开关 `WEBHOOK_NOTIFY_STRICT`（**两者均已随通知腿 2026-11-11 退役而废弃**，仓库 variables 面删除另行清理；见 architecture §C9.5 退役注）。

## 5. 引擎版本（SHA 真源 + provenance）

**workflow 引用（`@tag`）是引擎版本的唯一主真源**（SHA 级）。消费仓在 thin-caller 的
`uses:` 行引用引擎仓 reusable workflow（形如
`hdot123/infraro-core/.github/workflows/evolution-scan.yml@<release-tag>`——
`<release-tag>` 替换为实际已发 release tag，勿照抄任何文档中的旧示例 pin；
可复制模板自带快照基线锚，接入后升级节奏见 §6），
reusable workflow 内部通过 `job.workflow_sha`（定义当前 job 的 workflow 文件 commit，
官方文档语义）解析出引擎 commit SHA，经 `pip install git+https://…infraro-core.git@<ref>`
直接交付（私有真源仓凭 workflow 运行时凭据安装；镜像仓 release 为唯一公开消费面）。
PEP 610 `direct_url.json` 的 `vcs_info.commit_id` 双断言防 pip 同版本静默跳过。

**Python 消费仓**的 `pyproject.toml` pin 仅决定本地 CLI 面版本（齐步走义务保留）：

```toml
dependencies = [
    "infraro-core @ git+https://github.com/hdot123/infraro-core.git@<release-tag>",
]
```

> `<release-tag>` 为占位符——升 pin 时替换为实际已发 release tag
> （`gh release list -R hdot123/infraro-core` 或 releases 页面核对）。
> 分发名自 2026-09-30 起为 `infraro-core`（改名裁定：`infra-core` 已被
> 第三方占用；改 pin 前旧引擎以旧名注册，provenance 断言会确定性 fast-fail）。

**非 Python 消费仓**无 `pyproject.toml`，CI 中 `Install package` 步会检测并跳过
（`no pyproject.toml, skip consumer install`），引擎完全由 workflow 引用交付。

`workflow_call` inputs 支持 `engine_ref`（optional string，default ''）用于灰度/回滚；
不传时默认走 `job.workflow_sha`。inputs/secrets 一律 **snake_case**
（如 `dispatch_token`、`lead_max_turns`）。

### droid-review 消费面（班长制 lead 形态，单 tag 姿态）

droid-review 管线自 v0.35.0 起为**班长制两段式**（single-lead review）：
消费载体 = reusable workflow `droid-review-lead.yml`，聚合发布载体 =
composite action `actions/droid-review-aggregate`（lead 产物形状）。
消费仓接入 = **改 pin 一行**——thin caller 的 `uses:` 行换成：

```yaml
uses: hdot123/infraro-core/.github/workflows/droid-review-lead.yml@<release-tag>
```
（`<release-tag>` 替换为实际已发的 `vX.Y.Z` tag——首个含班长制切换的 tag 为
v0.35.0，随切换 PR 合入后的 release train 发布；升 pin 前先确认目标 tag 已存在
——`gh api repos/hdot123/infraro-core/tags` 或 releases 页面皆可核对。）

旧分片时代镜像载体（v0.35.0 及更早 tag 的分片 reusable + `shards` 输入的
聚合 action）已**弃用（deprecated）**：不再维护、不承诺支持、不与新 tag
并行支持。升 pin 前旧 tag 消费面处于弃用状态，升 pin 即完成迁移——不存在
任何需要双 tag 并存或灰度回退的中间态（`engine_ref` 仅用于 SHA 级回滚
引用，不构成第二种支持形态）。

caller 侧接线（自仓壳同款，`docs/architecture.md` §droid-review）：

- `uses:` 本 reusable（`droid-review-lead.yml`），透传
  `pr_number` / `head_sha` 与预算组 inputs（`lead_timeout_minutes` /
  `validator_timeout_minutes` / `lead_max_turns` / `validator_max_turns`）；
- 本地聚合 job `droid-review`（check 名承载）内运行
  `actions/droid-review-aggregate`，inputs 为 lead 形态：
  `github-token` / `pr-number` / `head-sha` / `docs-only` /
  `lead-pipeline-result`（caller lead 调用 job 的 needs 结果）/
  `base-sha`（reusable 输出透传，缺省回落 PR 事件 base sha）——
  旧 `shards` / `shards-result` 输入已随分片退役删除。

## 6. 升级分发（公告规则）

infra-core 每次 release 发布（含 patch）后自动广播升级公告，已声明的消费仓由
Mac 侧派发 droid 会话自动接单开 pin-bump PR，走 CI → auto-merge 闭环。

### 接入方式

在宿主 `repositories.yml` 的仓条目中声明 `engineConsumer: true` 即接入自动升级，
除此之外**零预埋**——消费仓不需要安装任何 workflow、脚本或 secret。

### 七项语义

① **声明即接入**：`engineConsumer: true` 是唯一路由依据，声明后下一次 release
公告即向该仓派发接单会话。

② **接单形态**：下游 droid 会话按 `release-gateway` skill 配方全仓搜索
infra-core pin 面、bump 到新 tag、本地自测后开 PR。消费仓**零预埋**——不需要
提前安装任何 workflow、脚本或配置。

③ **公告粒度**：每次 release 全量含 patch，无任何过滤（无论 release 由
release-please 还是人工发布、无论 minor 还是 patch）。

④ **同 tag 幂等**：同一 tag 重复公告不产生重复接单——per-tag 幂等锁拦截，
锁已存在时跳过派发、零副作用。

⑤ **兜底与补齐**：轮询自动补齐（≤1 个轮询间隔，默认 5 分钟）为默认机制；
手动 reconcile 为可选兜底（对 Mac 本机 webhook 端点直接 curl 即可）；推送面
（webhook）休眠可唤醒（配 Service Token 后秒级加速）
- **重试窗口**：推送面仅有 run 内 15-30s 有限 curl 重试（--retry 3），窗口级
  离线不重试不补发——但轮询面会在下个周期自动发现并补齐

⑥ **已知限制**：
- **HTTP 200 ≠ 接单成功**：webhook 对 trigger-rule 不满足的请求也返回 200
  （adnanh/webhook 实证），200 只证明公告已送达路由层，不证明规则命中或脚本执行
- **推送面（休眠期）离线窗口公告会丢**：Mac 侧 webhook 服务不可达期间
  （离线/崩溃）的推送公告不会重试或补发，但轮询面会在下个轮询间隔自动补齐
- **公网公告 Cloudflare Access 302（临时，Service Token 生效前兜底=轮询自动补齐）**：
  公网推送路径当前被 Cloudflare Access 全域门禁拦截（用户安全姿态"默认不对外公开"），
  轮询模式零公网入站成为默认触发面。仓内侧已适配可选 CF-Access-Client-Id/Secret 头
  （引用 secrets CF_ACCESS_CLIENT_ID / CF_ACCESS_CLIENT_SECRET，secrets 未配置时优雅
  跳过），Service Token 与 gate 策略由用户侧落地。生效前兜底 = 轮询自动补齐（≤1 个
  轮询间隔）；推送面唤醒后为秒级加速道
- **release 事件平台行为**（历史注：推送面已 2026-11-11 退役，本条保留作考古口径）：GitHub Actions 的 `on: release` 按 tag commit
  解析 workflow 文件——对 tag commit 早于原 `release-announce.yml` 落地 main 的
  旧 release 做 draft→publish 重发**不会触发公告**（2026-09-04 实证：
  published ReleaseEvent 已发、workflow state=active、历史零 run）。现行补救 =
  轮询自动补齐（下个轮询周期发现新 release）或手动 reconcile。该限制属 GitHub
  平台行为而非实现缺陷，生产语义不受影响（release-please 自当前 main 切新 tag，
  未来自然发版正常触发）

⑦ **与 §5 手动 bump 指引的边界划分**：
- **已声明 `engineConsumer: true` 的仓**：升级由公告自动接单，无需按 §5 手动
  bump tag 字符串——接单会话自动完成全仓搜索 + bump + 测试 + PR
- **未声明的仓**：沿用 §5 手动 bump 指引，自行跟踪 infra-core release 并手动
  更新 pin tag
- 两处不矛盾：自动接单是 §5 手动操作的自动化替代，适用于已声明的消费仓

### 送达语义

- **2xx 终态**：视为公告已送达路由层，无告警
- **非 2xx 终态**（404 / 5xx / 网络失败）：走告警路径（`::warning::` + best-effort
  PostHog 事件），发版流程**不 fail**——公告永不阻塞发版

### 逐仓错误隔离

派发层逐仓执行，单仓失败（工作树脏 / pull 失败 / droid exec 异常）不影响其他仓，
跳过原因记入日志。

**工作树脏检测范围**：仅覆盖 tracked 改动（git status --porcelain 检测已跟踪文件的修改/删除），
untracked 文件不拦截派发（会话层保护兜底，session 8c635f22 实证无害）。

## 7. 权限同步守则（Reusable Workflow Permissions）

消费仓若通过 thin-caller workflow 调用 infra-core 的 reusable workflow（如
`auto-merge-pipeline.yml`、`evolution-scan-pipeline.yml` 等），必须遵守以下权限同步原则：

**原则**：调用方（consumer thin-caller）授予的权限集合必须**覆盖**被调用的可复用 workflow（callee）
顶层声明的全部权限。GitHub Actions 要求 reusable workflow 的权限必须是 caller 权限的子集，
否则会导致 `startup_failure`（0-1s 零 job）。

**实操规则**：
1. 当 infra-core 可复用 workflow 顶层新增 `permissions` 条目时，消费方薄调用方必须同步放行对应权限
2. 调用方的 job-level permissions 同样需要覆盖 callee 所需集合
3. 升级 infra-core pin 版本时，必须核对 callee 顶层权限 vs 调用方授予集
4. 引擎授权门（§9）入口 job 声明 `actions: read`（`gh api` 回退路径；`vars`
   上下文路径零权限）——caller 的顶层/job 级权限集需含 `actions: read`（或 write）。
   授权门判定脚本**内联**在载体 job（INFRA-1317 形态终裁：零 checkout 载体上
   composite action 无法解析、reusable 嵌套调用被平台拒绝，内联 run 是唯一
   可解析形态）——复制模板即得，无需跨仓 pin 授权门。
   引擎 pipeline 顶层本就声明该权限，缺它在 startup 阶段即失败（0 job）

**实例**：`actions: read` 由 PR #176（commit 71917c1）引入，自 v0.10.0 起存在。
PR #1113 把 infra-core pin 从 v0.7.2 直升 v0.11.1 的大跨跳跨过了引入版本，
memory 仓的 `auto-merge.yml` 调用方 job 权限原为 `contents: write / pull-requests: write / checks: read`，
缺少 `actions: read`，导致 main 上 Auto Merge 自 2026-09-04T23:20:46Z 起连续 `startup_failure`。
修复：memory `auto-merge.yml` 顶层块与 job 级 permissions 均补 `actions: read`。
（出处：library/memory-v0.11.1-permission-audit.md 归因勘误节）

**检查方法**：升级 infra-core pin 后，执行：
```bash
# 查看 callee 顶层 permissions
gh api repos/hdot123/infraro-core/contents/.github/workflows/<callee>.yml \
  --jq '.content' | base64 -d | grep -A 10 "^permissions:"

# 对比 caller 的 job-level permissions
grep -A 10 "permissions:" .github/workflows/<caller>.yml
```

## 8. 验证接入

```bash
# 模板静态检查
actionlint .github/workflows/*.yml
# 本地报告模式试扫（不写 GitHub）——Python 消费仓
pip install -e '.[dev]'
infra-cli scan --report-only --repo-root . --output /tmp/scan.json
```

### 非 Python 消费仓本地验证

非 Python 消费仓（如 Node/Rust）无 `pip install -e .`，本地验证引擎 CLI
需使用引擎仓自身的 venv：

```bash
# 在引擎仓（infra-core）宿主执行
cd /path/to/infra-core
python3.12 -m venv .venv && .venv/bin/pip install -e ".[dev]"
# 版本核对：确认安装的版本与消费仓 workflow 引用的 tag 一致
.venv/bin/infra-cli --version
# 报告模式试扫目标消费仓
.venv/bin/infra-cli scan --report-only --repo-root /path/to/consumer-repo --output /tmp/scan.json
```

> 注意：本地验证使用宿主引擎 venv，版本可能与 CI 中 workflow 引用交付的版本不同。
> CI 中的版本由 `job.workflow_sha`（reusable workflow 文件 commit）决定，
> 本地验证仅用于规则包逻辑验证，不作为版本一致性断言。

首次 PR 触发 `Evolution Governance`（若接入该门禁）与 scan 定时器后，
在 Actions 页确认 workflow 注册名与本表一致。

## 9. 引擎授权门（Engine Authorization Gate）

引擎管线入口（`auto-merge-pipeline` / `droid-review-lead` / `branch-cleanup`）
带 **授权门 job**：进入管线前读本仓 repo variable 判定消费授权，未授权的仓在
入口秒级 fail-loud（`未授权消费引擎，走授权流程`），下游 job 因 `needs` 不会
启动。引擎仓 `hdot123/infraro-core` 自身豁免。判定只消费只读 `GITHUB_TOKEN`
（`actions: read`），不依赖 PAT、不延长管线。

### 授权三件套（缺一不可）

| 件套 | 载体 | 作用 |
|---|---|---|
| ① variable | 消费仓 repo variable `ENGINE_CONSUMERS=authorized` | 授权门判定源（缺失/异值 = 未授权） |
| ② PAT 范围 | 消费仓 `DISPATCH_TOKEN`（fine-grained：Contents RW + Pull requests RW + Actions R，仓范围含本仓） | auto-merge / branch-cleanup 的写操作凭证 |
| ③ runner 注册 | 消费仓 self-hosted runner（`pve-runner-<repo>`）在线且被 runner group 选中 | droid-review / evolution 系 job 的执行载体 |

### 授权四步（顺序执行）

1. **variable**：`gh variable set ENGINE_CONSUMERS --body authorized -R <org>/<repo>`
   ——写入后授权门对该仓放行（未写入时所有引擎管线入口对该仓 fail-loud）。
2. **PAT**：owner 侧创建 fine-grained PAT（仅本仓；Contents RW / Pull requests RW /
   Actions R）→ `gh secret set DISPATCH_TOKEN -R <org>/<repo>`（值不落仓库、不落日志）。
3. **runner**：`pve-runner-<repo>` 注册在线，且 runner group 的 selected repositories
   含本仓（只验标签匹配不算过）。
4. **6 阶段验收**：按 `engine-onboarding-gateway` 清单逐项验收（静态契约 → 引擎试扫 →
   平台配置 → 端到端 → 故障处置 → 验收报告），全 ✅/➖ 才算接入完成。

> **守卫 + 审计**：入口守卫在所有引擎管线入口生效，判定优先级 = 引擎仓豁免 →
> `vars` 上下文值（零权限、零 API 调用，命中即短路）→ `gh api` 回退；每周一
> 02:00 UTC 的 `Engine Consumer Audit` 扫描全账号对引擎的 workflow 引用，与各仓
> `ENGINE_CONSUMERS` 对照，未授权引用在引擎仓开幂等告警 Issue（同指纹只追加
> 评论；零违规恢复时自动评论并关闭；variable 不可读记 unknown 不计违规）。
>
> **权限与实测结论**：`GITHUB_TOKEN`（即使 job 声明 `actions: read`）读
> `/repos/{o}/{r}/actions/variables/{name}` 实测返回 403（Variables 权限面不在
> GITHUB_TOKEN 授权集内），故授权门以 `vars` 上下文为第一判定源（变量归属已实测
> = caller 仓）；`actions: read` 保留给 `gh api` 回退路径，caller 授予集需覆盖
> 该权限（见 §7 权限同步守则）。
