# Substrate Gate Stock Registry (Engine Repo)

存量登记表：五道门（`substrate/gates/gate0..4`）的红项与豁免逐条登记（豁免/存量 = 登记 + owner + 归属 feature）。
门先红着上线、如实暴露存量；存量由归属 feature 清理，清完一行移除一行；全部转绿后由 misc feature 统一补挂 required checks（解冻判据③）。

各门脚本解析对应章节表格的第一列：
- Gate 0：无主顶层条目（豁免区）；
- Gate 1：登记的模板文件名（匹配 interface break 前缀）；
- Gate 2：登记的 finding 详情子串；
- Gate 3：登记的路径前缀（敏感扫描 stock）。

## Gate 0: exemption zone (unowned top-level entries)

| Entry | Kind | Owner | Owning feature | Reason |
|---|---|---|---|---|
| `cf/` | exemption | hdot123 | engine-substrate-boundary | gh-proxy 部署面已落地豁免区（迁出或豁免区+扫描域扩展） |
| `webhook-scripts/` | exemption | hdot123 | engine-substrate-boundary | 17 条目含宿主路径硬编码，已落地豁免区 |
| `LICENSE` | exemption | hdot123 | - | 静态法律文本，无扫描域需要 |
| `evidence/` | exemption | hdot123 | evidence archive | verbatim archival material, no scanning needed |
| `AGENTS.md` | exemption | hdot123 | area/ci | Factory Always-on project guidance (docs-only; Testing Guidance for ARC vs local) |
| `library/` | exemption | hdot123 | a0-closeout-rules-repo | mission governance knowledge archive (closeout rules verbatim copy, docs-only, no scan domain needed) |

## Gate 1: registered interface stock (declaration templates)

| Template | Break | Owner | Owning feature | Detail |
|---|---|---|---|---|
| `watchdog.yml` | per-key | hdot123 | declaration-template-interface-fix | 传未声明键 engine_ref + 未声明 secrets dispatch_token/dispatch-token + 缺必填 mode/run_id/run_attempt（run 级 startup_failure） |
| `droid-review.yml` | per-key | hdot123 | declaration-template-interface-fix | 必填 secret FACTORY_API_KEY 从不到达引擎 shards（零 secrets 转发） |
| `governance.yml` | per-key | hdot123 | declaration-template-interface-fix | 缺 action 必填输入 protected-patterns |
| `auto-merge.yml` | per-key | hdot123 | docs-snake-remirror-v0.18.5 | 引擎 snake 收敛后传未声明 secret dispatch-token（kebab 转发待 S3 重镜像） |
| `heartbeat.yml` | per-key | hdot123 | docs-snake-remirror-v0.18.5 | 引擎 snake 收敛后传未声明 secret dispatch-token（kebab 转发待 S3 重镜像） |
| `scan.yml` | per-key | hdot123 | docs-snake-remirror-v0.18.5 | 引擎 snake 收敛后传未声明 secrets dispatch-token/linear-api-key（kebab 转发待 S3 重镜像） |

## Gate 2: registered stock

| Item | Kind | Owner | Owning feature | Detail |
|---|---|---|---|---|
| `CODE_HYGIENE_DUPLICATE_BLOCK` #9 | find_existing_summary_comment duplicate | hdot123 | eng-issue-triage | `actions/droid-review-aggregate/publish_findings.py::L156 <-> src/infra_core/engine/droid_review/publish_findings.py::L156` - duplicate between actions and engine versions (intentional, separate deployment cycles) |
| `CODE_HYGIENE_DUPLICATE_BLOCK` #10 | _parse_paginated_json duplicate | hdot123 | eng-issue-triage | `actions/droid-review-aggregate/publish_findings.py::L133 <-> src/infra_core/engine/droid_review/publish_findings.py::L133` - duplicate between actions and engine versions (intentional, separate deployment cycles) |
| `CODE_HYGIENE_DUPLICATE_BLOCK` #16 | find_existing_inline_comments duplicate | hdot123 | eng-issue-triage | `actions/droid-review-aggregate/publish_findings.py::L194 <-> src/infra_core/engine/droid_review/publish_findings.py::L194` - duplicate between actions and engine versions (intentional, separate deployment cycles) |
| `CODE_HYGIENE_DUPLICATE_BLOCK` #20 | test helper function duplicate | hdot123 | eng-issue-triage | `tests/test_sweep_pipeline_fix.py::L117 <-> tests/test_real_shell_adversarial_matrix.py::L113` - `_run_extracted_guard` function duplicated across test modules (acceptable, test-specific) |
| `CODE_HYGIENE_DUPLICATE_BLOCK` #22 | test helper function duplicate | hdot123 | eng-issue-triage | `tests/test_sweep_pipeline_fix.py::L39 <-> tests/test_real_shell_adversarial_matrix.py::L35` - `_extract_pipeline` function duplicated across test modules (acceptable, test-specific) |
| `CODE_HYGIENE_DUPLICATE_BLOCK` #23 | test helper function duplicate | hdot123 | eng-issue-triage | `tests/test_sweep_pipeline_fix.py::L57 <-> tests/test_real_shell_adversarial_matrix.py::L53` - `_extract_case_guard` function duplicated across test modules (acceptable, test-specific) |
| `CODE_HYGIENE_DUPLICATE_BLOCK` #24 | test helper function duplicate | hdot123 | eng-issue-triage | `tests/test_sweep_pipeline_fix.py::L74 <-> tests/test_real_shell_adversarial_matrix.py::L70` - `_run_extracted_guard` function duplicated across test modules (acceptable, test-specific) |
| `CODE_HYGIENE_DUPLICATE_BLOCK` #25 | 88% similarity false positive | hdot123 | eng-issue-triage | `tests/test_trigger_release_contract.py::L35 <-> tests/test_trigger_ci_droid_routing.py::L28` - `_make_env` function with 88% similarity (acceptable, similar but distinct test patterns) |
| `in-flight OPEN PR #1278` | stock | hdot123 | legacy-repo-disposition | 冻结仓 memory 在途 PR（守卫吸收平台脱敏用户段；owner 主动修复工作，PR 合并后自动清零） |
| `in-flight OPEN PR #1277` | stock | hdot123 | legacy-repo-disposition | 冻结仓 memory 在途 PR（health-report host 断链修复；owner 主动修复工作，PR 合并后自动清零） |
| `residual branch: fix/guard-user-token-resilience` | stock | hdot123 | legacy-repo-disposition | 冻结仓 memory 未合并分支（PR #1278 head；合并后随分支删除清零） |
| `residual branch: fix/health-report-host-env` | stock | hdot123 | legacy-repo-disposition | 冻结仓 memory 未合并分支（PR #1277 head；合并后随分支删除清零） |
| `in-flight OPEN PR #1279` | stock | hdot123 | legacy-repo-disposition | 冻结仓 memory 在途 PR（引擎面重锚声明层模板锚 v0.19.0；owner 主动修复工作，PR 合并后自动清零） |
| `residual branch: feat/engine-reanchor-v0.19.0` | stock | hdot123 | legacy-repo-disposition | 冻结仓 memory 未合并分支（PR #1279 head；合并后随分支删除清零） |

注：Gate 2 LOCAL-ONE 项已清零（前置：worker-routing-new-world 已合并部署 + 本机 repositories.yml 双仓登记已实测）。旧世界终局封存（old-world-archive-endgame）后仅存 registered stock。后续新漂移直接转红。

## Gate 3: registered exposure stock (path prefixes)

| Path prefix | Category | Owner | Owning feature | Detail |
|---|---|---|---|---|
| `cf/` | ip/local-path/email/1password/runner-topology | hdot123 | engine-substrate-boundary | gh-proxy 部署文档含生产 IP 白名单、PAT 条目名、宿主路径（VAL-SUB-005 已裁定随 boundary 整块处理） |
| `webhook-scripts/` | local-path/ip | hdot123 | engine-substrate-boundary | 17 条目宿主路径硬编码（substrate.md 已核实） |
| `tests/` | fixture | hdot123 | - | 测试 fixture 的示例 IP/邮箱/路径（secret 类仍由 check_boundary + secret scanning 把守） |
| `docs/onboarding/` | runner-topology | hdot123 | engine-substrate-boundary | runbook 模板含 pve-runner 标签（H5 runner 形态裁定随 boundary） |
| `runner-tools.toml` | runner-topology | hdot123 | engine-substrate-boundary | 工具链清单注释含 runner 主机名 |
| `CHANGELOG.md` | runner-topology | hdot123 | - | 历史发版条目中的 [REDACTED-HOST] 提及（历史事实，不改写） |
| `scripts/check_boundary.py` | self-reference | hdot123 | - | BOUNDARY guard 自身的规则正则字面量（与 check_boundary 的自豁免同构） |
| `src/infra_core/engine/evolution_adapters.py` | local-path | hdot123 | engine-substrate-boundary | docstring 注释中的宿主路径提及（ transplant 注释） |
| `substrate/gates/` + gate0-exemptions.md | self-reference | substrate-gate-suite | - | 扫描器自身正则字面量 + 存量表原文引用（gate3 扫描自排除，此处登记备案） |
| `.github/actionlint.yaml` | runner-topology | hdot123 | substrate-r2-fix-registry-hardening | actionlint 配置含 [REDACTED-HOST]/[REDACTED-HOST] 标签（3 行，pve-linux runner 类型声明） |
| `.github/workflows/ci.yml` | runner-topology | hdot123 | substrate-r2-fix-registry-hardening | ci.yml 注释提及 [REDACTED-HOST] 出口拓扑与 [REDACTED-HOST] runner（188/190 行） |
| `.github/workflows/droid-review-shards.yml` | runner-topology | hdot123 | substrate-r2-fix-registry-hardening | droid-review-shards.yml 注释提及 [REDACTED-HOST] pve runner、[REDACTED-HOST] 出口拓扑、[REDACTED-HOST]（444/446/468 行） |
| `.github/workflows/droid-review.yml` | runner-topology | hdot123 | substrate-r2-fix-registry-hardening | droid-review.yml 注释提及 [REDACTED-HOST] pve runner、[REDACTED-HOST] 出口拓扑、[REDACTED-HOST]（334/336/358 行） |
| `evidence/` | archive | hdot123 | evidence archive | 旧集存档（含 archive-pre-cutover workflow 副本）不参与曝光扫描；scanner 亦排除该前缀 |
| `docs/governance/external-parts-registry.md` | ip | hdot123 | redfix-2026-11-10 | 外部件登记册记载 github worker 出口 IP 白名单 47.111.21.195（治理登记事实，非代码曝光；redfix 父单 C2 交付物） |
| `docs/specs/key-registry.toml` | ip/1password | hdot123 | key-registry | 钥匙总管理台账登记面：Tailscale 主机 IP [REDACTED-IP]（:520，MCP 1P Connect 链路登记事实）＋1P GitHub 族条目名引用六条（:611-671，台账既定只记条目名不记值，非代码曝光） |

## Gate 4

无存量：bootstrap 脚本 + 15 分钟热启动断言编码为本 suite 交付物（计时执行留证随 F4 首跑补证）。
