"""班长制 reusable 工作流契约测试（lead-workflow-wiring，VAL-PIPE-002/003/004/011）。

锁定三张契约面：

1. `droid-review.yml`（壳）接线（VAL-PIPE-002，T1 续承）：lead job 以
   `uses: ./.github/workflows/droid-review-lead.yml` 调用新 reusable；
   secrets 转发完整（factory_api_key/go_github_run_token/worker_ci_key）；
   预算 vars 显式转发；聚合 job 工件下载 pattern 改 `findings-lead-*`；
   auto-resolve-threads 工件门与聚合对齐（LEAD 工件 + 完整性单点判定）。
2. `droid-review-lead.yml`（reusable）结构（VAL-PIPE-003/004/011，T2）：
   workflow_call 触发面（inputs/secrets snake 单形态）；pass-1 步骤
   enabled-tools 白名单含 Task 且无任何发帖类工具；pass-2 步骤环境无
   GITHUB_TOKEN/GH_TOKEN；security-reviewer.md 在 droid exec 前拷入
   runner droids 目录（head-src/.factory/droids/，VAL-PIPE-005 最后子句）；
   工件上传 `droid-review-debug-` 前缀（watchdog 配额清扫兼容）。
3. reusable 禁顶层 concurrency（INFRA-626，test_naming_contract 全局面）+
   顶层 permissions 基线 + 逐 job 显式 permissions（workflow_permissions_contract
   全局面）——本文件只做结构锚，避免全局面测试漂移时本文件失焦。

不可回潮面（负向）：壳不得再调用分片 reusable（已退役）；lead reusable
不得内联聚合 job（check 名嵌套陷阱，VAL-GATE-103）；pass-1 白名单不得
经组合语句把发帖工具加回（白名单默认值单行锚定）。
"""

import re
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
SHELL_YML = REPO_ROOT / ".github/workflows/droid-review.yml"
LEAD_YML = REPO_ROOT / ".github/workflows/droid-review-lead.yml"

LEAD_CALLER_JOB = "lead"
UPSTREAM_JOB_KEY = LEAD_CALLER_JOB  # 聚合/auto-resolve needs 的上游调用 job 名

CALLER_SECRETS = {"factory_api_key", "go_github_run_token", "worker_ci_key"}

# 发帖类工具黑名单（与 tests/test_lead_engine.py 引擎面同清单——
# 工具层禁令在 workflow 侧的第二道锚）
POSTING_TOOLS = (
    "AddComment",
    "CreateIssue",
    "CreatePullRequest",
    "EditPR",
    "GithubAddIssueComment",
    "GithubCreatePullRequest",
    "GithubUpdateIssue",
    "ReplyComment",
    "SendMessage",
    "SubmitReview",
)


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _triggers(doc: dict) -> dict:
    return doc.get(True) or doc.get("on") or {}


def _step_runs(job: dict) -> str:
    return "\n".join(str(s.get("run") or "") for s in job.get("steps") or [])


@pytest.fixture(scope="module")
def shell_data() -> dict:
    return _load(SHELL_YML)


@pytest.fixture(scope="module")
def lead_data() -> dict:
    return _load(LEAD_YML)


@pytest.fixture(scope="module")
def lead_call(lead_data) -> dict:
    triggers = _triggers(lead_data)
    assert "workflow_call" in triggers, "droid-review-lead.yml 必须声明 workflow_call 触发器"
    return triggers["workflow_call"]


# ══════════════════════════════════════════════════════════════════════
# Part A: 壳接线（VAL-PIPE-002 / T1 续承）
# ══════════════════════════════════════════════════════════════════════


class TestShellLeadWiring:
    """droid-review.yml 以 uses 调用新 reusable，shards 调用退役。"""

    def test_lead_job_calls_lead_reusable_exactly_once(self, shell_data):
        jobs = shell_data["jobs"]
        assert LEAD_CALLER_JOB in jobs, "壳必须有 lead 调用 job（shards 换装）"
        uses = str(jobs[LEAD_CALLER_JOB].get("uses", ""))
        assert uses.endswith(".github/workflows/droid-review-lead.yml"), (
            f"lead job 必须 uses 新 reusable，实际：{uses!r}"
        )
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert raw.count("uses: ./.github/workflows/droid-review-lead.yml") == 1

    def test_shards_call_retired(self, shell_data):
        """分片调用退役（负向防回潮：分片 reusable 文件已删，uses 路径回潮即红）。"""
        jobs = shell_data["jobs"]
        assert "shards" not in jobs, "壳不得残留 shards 调用 job（换装完成态）"
        raw = SHELL_YML.read_text(encoding="utf-8")
        for fragment in ("review-shards.yml", "plan-shards", "review-shard"):
            assert fragment not in raw, f"壳残留分片调用面片段：{fragment}"
        retired_shards = REPO_ROOT / ".github" / "workflows" / ("droid-review-" + "shards.yml")
        assert not retired_shards.exists(), "分片 reusable 必须已删（单 tag 姿态，防双管线并行）"

    def test_caller_forwards_dispatch_inputs(self, shell_data):
        with_block = shell_data["jobs"][LEAD_CALLER_JOB].get("with", {})
        assert "preflight.outputs.pr_number" in with_block.get("pr_number", "")
        assert "preflight.outputs.head_sha" in with_block.get("head_sha", "")

    def test_caller_forwards_budget_vars(self, shell_data):
        """预算层显式转发（变量入口不迁移：caller 读 vars，reusable 消费 inputs）。"""
        with_block = shell_data["jobs"][LEAD_CALLER_JOB].get("with", {})
        assert with_block.get("lead_timeout_minutes") == "${{ vars.LEAD_TIMEOUT_MINUTES || '60' }}"
        assert (
            with_block.get("validator_timeout_minutes")
            == "${{ vars.VALIDATOR_TIMEOUT_MINUTES || '40' }}"
        )

    def test_caller_secrets_forwarded_complete(self, shell_data):
        secrets_block = shell_data["jobs"][LEAD_CALLER_JOB].get("secrets", {})
        assert set(secrets_block.keys()) == CALLER_SECRETS, (
            f"secrets 转发面漂移：{sorted(secrets_block)}"
        )
        assert secrets_block["factory_api_key"] == "${{ secrets.FACTORY_API_KEY }}"
        assert secrets_block["go_github_run_token"] == "${{ secrets.GO_GITHUB_RUN_TOKEN }}"
        assert secrets_block["worker_ci_key"] == "${{ secrets.WORKER_CI_KEY }}"

    def test_caller_job_no_env(self, shell_data):
        """凭证只经 secrets 透传（BYOM 契约：壳调用 job 零 env）。"""
        assert not (shell_data["jobs"][LEAD_CALLER_JOB].get("env") or {}), (
            "壳 lead 调用 job 零 env（凭证只经 secrets: 透传）"
        )

    def test_aggregate_needs_lead_upstream(self, shell_data):
        agg = shell_data["jobs"]["droid-review"]
        assert list(agg.get("needs")) == ["preflight", LEAD_CALLER_JOB]
        auto = shell_data["jobs"]["auto-resolve-threads"]
        assert set(auto.get("needs")) == {"preflight", "droid-review", LEAD_CALLER_JOB}

    def test_prepare_step_exports_merge_base_to_same_step(self, lead_data):
        """override-record R#1（round-11 P3 → PR #511 run 41187086756 实弹
        转实害）：prepare_lead.sh 与 merge-base 计算同 step 执行，GITHUB_ENV
        对同 step 后续命令无效——备料步必须 `export MERGE_BASE`（同进程可见），
        GITHUB_ENV 写入仅供 pass-2 的 lead-env.log 之外的后续 step 消费。"""
        pass1 = lead_data["jobs"]["pass-1"]
        step = next(
            (
                s
                for s in pass1.get("steps") or []
                if "Prepare lead inputs" in str(s.get("name") or "")
            ),
            None,
        )
        assert step is not None, "pass-1 缺备料步"
        run = str(step.get("run") or "")
        assert "MERGE_BASE=$(git merge-base" in run
        assert re.search(r"^(\s*)export MERGE_BASE$", run, re.M), (
            "备料步必须 export MERGE_BASE（GITHUB_ENV 不作用于同 step 进程）"
        )
        export_at = run.find("export MERGE_BASE")
        call_at = run.find("bash engine/src/infra_core/engine/droid_review/prepare_lead.sh")
        assert call_at != -1
        assert 0 < export_at < call_at, "export 必须先于 prepare_lead.sh 调用"

    def test_validator_no_dead_env_merge_base(self, lead_data):
        """override-record R#13（round-11 P3）：GITHUB_ENV 不跨 job 传播——
        pass-2 Run validator review 的 `MERGE_BASE: ${{ env.MERGE_BASE }}`
        是恒空 dead 通道，正确性静默依赖 lead-env.log 兜底。dead 映射不得
        回流：validator 的合并基唯一真源 = lead-env.log。"""
        pass2 = lead_data["jobs"]["pass-2"]
        step = next(
            (
                s
                for s in pass2.get("steps") or []
                if "Run validator review" in str(s.get("name") or "")
            ),
            None,
        )
        assert step is not None
        assert "MERGE_BASE" not in (step.get("env") or {}), (
            "pass-2 恒空 env.MERGE_BASE 映射回流（GITHUB_ENV 不跨 job）"
        )
        run = str(step.get("run") or "")
        assert "lead-env.log" in run, "validator 必须经 lead-env.log 恢复合并基"
        assert "${{ env.MERGE_BASE }}" not in run

    def test_purge_pass1_diagnostics_before_pass2_upload(self, lead_data):
        """override-record R#10（round-11 final blocking）：pass-2 下载 pass-1
        工件后、上传 validator 工件前，必须清除 pass-1 属主诊断文件
        （lead-terminated.reason / error-classification.txt /
        droid-host-log-redacted.txt）——否则 run_validator 提前退出时 pass-1
        副本被冒充为 validator 诊断产物上传（stale-file 冒充）。"""
        pass2 = lead_data["jobs"]["pass-2"]
        steps = pass2.get("steps") or []
        download_at = next(
            (
                i
                for i, s in enumerate(steps)
                if str(s.get("uses", "")).startswith("actions/download-artifact")
            ),
            None,
        )
        purge_at = next(
            (
                i
                for i, s in enumerate(steps)
                if "Purge pass-1-owned diagnostics" in str(s.get("name") or "")
            ),
            None,
        )
        assert download_at is not None and purge_at is not None
        assert download_at < purge_at, "清除步必须紧随下载步"
        purge_run = str(steps[purge_at].get("run") or "")
        for name in (
            "lead-terminated.reason",
            "error-classification.txt",
            "droid-host-log-redacted.txt",
        ):
            assert name in purge_run, f"清除清单缺 pass-1 属主文件 {name}"


class TestShellContractsUnchanged:
    """三分支退出 / job 名 / 并发组 / workflow 名一字不动（T1 锁定面）。"""

    def test_workflow_name_unchanged(self, shell_data):
        assert shell_data["name"] == "Droid Auto Review"

    def test_aggregate_job_key_and_name(self, shell_data):
        agg = shell_data["jobs"]["droid-review"]
        assert agg.get("name") == "droid-review"

    def test_three_branch_exit_intact(self, shell_data):
        """NOT_READY 红 / already_success 绿短退 / 上游失败解释红三分支保留。"""
        runs = _step_runs(shell_data["jobs"]["droid-review"])
        assert "already_success" in runs and "exit 0" in runs
        assert "NOT_READY" in runs and "exit 1" in runs
        assert "explanatory failure" in runs or "upstream job(s) failed" in runs

    def test_concurrency_group_unchanged(self, shell_data):
        group = shell_data["concurrency"]["group"]
        assert "droid-review-pr-" in group
        assert "github.event_name == 'workflow_run' && 'kick' || 'live'" in group or (
            'github.event_name == "workflow_run" && "kick" || "live"' in group
        )
        assert shell_data["concurrency"]["cancel-in-progress"] is True


class TestShellArtifactPatternLead:
    """聚合下载与 publish pattern 改 findings-lead-*（VAL-PIPE-011 前缀不变）。"""

    def test_aggregate_download_pattern_is_lead(self, shell_data):
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert "droid-review-debug-${{ github.run_id }}-lead" in raw, (
            "聚合 job 下载 pattern 必须锚定 lead 工件名"
        )
        assert "-shard-*" not in raw, "壳侧 shard 工件引用必须清零（换装完成态）"

    def test_publish_pattern_is_lead_findings(self, shell_data):
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert '--pattern "findings/**/findings-lead-*.json"' in raw, (
            "Publish findings 必须消费 findings-lead-* 产物（递归 glob 布局兼容不变）"
        )
        assert "findings-shard-" not in raw, "壳侧 shard findings 消费必须清零"

    def test_aggregate_step_runs_adapt_validated(self, lead_data):
        """validated→findings 适配在 reusable pass-2 侧（聚合只消费
        findings-lead-*；适配步位置是接线设计点，非聚合职责）。"""
        lead_runs = "\n".join(
            str(s.get("run") or "")
            for spec in lead_data["jobs"].values()
            for s in spec.get("steps") or []
        )
        assert "adapt_validated.py" in lead_runs, "reusable 缺 validated→findings 适配步"
        assert "findings-lead-0.json" in lead_runs

    def test_auto_resolve_gate_aligned_with_lead_artifacts(self, shell_data):
        """auto-resolve-threads 工件门随聚合对齐（findings-lead-* + lead 工件名）。"""
        auto_runs = _step_runs(shell_data["jobs"]["auto-resolve-threads"])
        assert "findings-lead-" in auto_runs, "auto-resolve 门禁源必须消费 findings-lead-*"
        assert "findings-shard-" not in auto_runs
        auto_text = str(shell_data["jobs"]["auto-resolve-threads"])
        assert "droid-review-debug-${{ github.run_id }}-lead" in auto_text, (
            "auto-resolve 下载 pattern 必须锚定 lead 工件名（与聚合同款）"
        )

    def test_baseline_invocation_preserved(self, shell_data):
        """adjudicated 基线通道不变（VAL-PIPE-007 等效前提）。"""
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert "--baseline scripts/droid_review/adjudicated_findings.json" in raw
        assert '--baseline-ref "$BASELINE_REF"' in raw


class TestShellZeroDownloadGuard:
    """round-5 P1：pinned download-artifact v8 pattern 零匹配不报错——lead 成功
    但 findings-lead-* 零落盘时 publish_findings「No findings to publish」exit 0
    → check 假绿。零命中必须在发布前显式红（fail-closed 对齐 auto-resolve 门）。"""

    def test_zero_download_guard_step_exists_and_fails_closed(self, shell_data):
        steps = shell_data["jobs"]["droid-review"]["steps"]
        dl_at = next(
            i for i, s in enumerate(steps) if "download-artifact" in str(s.get("uses", ""))
        )
        pub_at = next(
            i for i, s in enumerate(steps) if str(s.get("name", "")) == "Publish findings"
        )
        assert dl_at < pub_at, "下载步必须先于 Publish findings"
        guards = [
            s
            for s in steps[dl_at + 1 : pub_at]
            if s.get("run")
            and "findings-lead-*.json" in str(s.get("run"))
            and "::error::" in str(s.get("run"))
            and "exit 1" in str(s.get("run"))
        ]
        assert guards, "下载步与发布步之间必须有零 artifact fail-closed 守卫步"

    def test_stale_findings_cleared_before_download(self, shell_data):
        """共享自托管工作区残留清扫必须先于下载步（残留会被当本轮产物发布）。"""
        steps = shell_data["jobs"]["droid-review"]["steps"]
        dl_at = next(
            i for i, s in enumerate(steps) if "download-artifact" in str(s.get("uses", ""))
        )
        cleanups = [
            s
            for i, s in enumerate(steps[:dl_at])
            if s.get("run") and "rm -rf findings" in str(s.get("run"))
        ]
        assert cleanups, "下载步之前必须有 findings 工作区清扫步"


# ══════════════════════════════════════════════════════════════════════
# Part B: reusable workflow_call 面（T2）
# ══════════════════════════════════════════════════════════════════════


class TestPublishThreeStateExit:
    """T1 三态退出矩阵传播（VAL-T1-004，architecture.md §2.1）。

    publish_findings 终态：0=publish_success / 3=gate_blocking / 1=infra_failure。
    GitHub Actions 只区分零/非零——两种非零都必须让 Publish 步失败（禁
    `|| true` 类吞码），check droid-review 的物理红绿零变化；可辨识层
    （退出码、::error:: 类别、stats.outcome）由脚本契约测试锁定。工作流
    契约面锁定：Publish 步裸调用不吞码；守卫步/零工件守卫维持 exit 1
    （infra 语义）。
    """

    def test_publish_step_naked_invocation_no_swallow(self, shell_data):
        """Publish 步裸调用 publish_findings（无 || true / continue-on-error 吞码）。"""
        steps = shell_data["jobs"]["droid-review"]["steps"]
        pub = next(s for s in steps if str(s.get("name", "")) == "Publish findings")
        run = str(pub.get("run"))
        assert "publish_findings.py" in run
        assert "|| true" not in run, "Publish 步禁止吞码——非零退出必须让步骤失败"
        assert pub.get("continue-on-error") is not True

    def test_aggregate_publish_window_free_of_exit_code_swallowing(self, shell_data):
        """Publish 步所在 job 全局无 `|| true` 对 publish 调用的吞码包裹。"""
        steps = shell_data["jobs"]["droid-review"]["steps"]
        pub_at = next(
            i for i, s in enumerate(steps) if str(s.get("name", "")) == "Publish findings"
        )
        pub_run = str(steps[pub_at].get("run"))
        assert re.search(r"publish_findings\.py.*\|\|\s*true", pub_run, re.S) is None

    def test_gate_and_infra_failures_both_redden_publish_step(self, shell_data):
        """任意非零（3=gate_blocking / 1=infra）都红：Publish 步无零码兜底路径。"""
        steps = shell_data["jobs"]["droid-review"]["steps"]
        pub_at = next(
            i for i, s in enumerate(steps) if str(s.get("name", "")) == "Publish findings"
        )
        window = "\n".join(str(s.get("run") or "") for s in steps[pub_at : pub_at + 1])
        assert "exit 0" not in window.replace("pipefail", ""), "Publish 步内不得有 exit 0 兜底分支"

    def test_zero_artifact_guard_keeps_infra_exit_one(self, shell_data):
        """零工件守卫维持 exit 1（infra 语义，不随矩阵变成 3）。"""
        raw = SHELL_YML.read_text(encoding="utf-8")
        guard_zone = raw.split("Validate findings download (zero-artifact fail-closed)")[1]
        guard_zone = guard_zone.split("- name: Publish findings")[0]
        assert "exit 1" in guard_zone, "零工件守卫必须维持 exit 1 = infra 语义"
        assert "exit 3" not in guard_zone, "零工件守卫不得使用 gate_blocking 码"

    def test_not_ready_guard_keeps_infra_exit_one(self, shell_data):
        """NOT_READY 分支维持 exit 1（infra 语义），三分支退出结构不回潮。"""
        runs = _step_runs(shell_data["jobs"]["droid-review"])
        assert "NOT_READY" in runs and "exit 1" in runs
        assert "already_success" in runs and "exit 0" in runs

    def test_publish_invocation_surface_unchanged(self, shell_data):
        """Publish 调用面（pattern/baseline 参数）不变——矩阵变更只动退出层。"""
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert '--pattern "findings/**/findings-lead-*.json"' in raw
        assert '--baseline-ref "$BASELINE_REF"' in raw


class TestResolveShortCircuitWiring:
    """T1 Step 1b：聚合 job 注入 resolve off 信号；PAT job 门不动（VAL-T1-005/006）。

    双层设计的工作流面：聚合 job 的 Publish 步跑在纯 GITHUB_TOKEN 语境——
    GraphQL resolveReviewThread 恒 403（#208 实证），注入显式 off 信号让
    publish_findings 整体短路 resolve 循环（零无效调用风暴）。PAT 版
    auto-resolve-threads job（DROID_REVIEW_RESOLVE_PAT）是唯一存活的自动
    resolve 器，其门禁与 token 契约原样不动。
    """

    OFF_SIGNAL_VAR = "DROID_REVIEW_RESOLVE_DISABLED"

    def test_aggregate_publish_step_injects_off_signal(self, shell_data):
        """聚合 job Publish 步 env 显式注入 DROID_REVIEW_RESOLVE_DISABLED。"""
        steps = shell_data["jobs"]["droid-review"]["steps"]
        pub = next(s for s in steps if str(s.get("name", "")) == "Publish findings")
        step_env = pub.get("env") or {}
        raw = SHELL_YML.read_text(encoding="utf-8")
        pub_zone = raw.split("- name: Publish findings", 1)[1].split("- name:", 1)[0]
        assert self.OFF_SIGNAL_VAR in step_env, (
            "Publish 步必须显式注入 off 信号（受限凭证语境整体短路 resolve）"
        )
        # 值锁定为字面量 off 语义（非表达式插值），聚合 job 恒为受限语境
        assert str(step_env[self.OFF_SIGNAL_VAR]).strip() in {"1", "true", "True", "yes", "on"}, (
            "off 信号值必须是显式 on 语义字面量"
        )
        assert self.OFF_SIGNAL_VAR in pub_zone

    def test_aggregate_job_never_receives_pat_secret(self, shell_data):
        """聚合 job 与 PAT secret 无交集——resolve 能力只走 PAT job。"""
        raw = SHELL_YML.read_text(encoding="utf-8")
        # 注释块（job 4 头注）先于 job key 出现 PAT 名——按 job key 行切片，
        # 命中的必是真实 config 而非注释；断言钉在 secrets 引用形态（值位），
        # 注释提及名字不构成 token 边界违反。
        job_raw = raw.split("\n  droid-review:", 1)[1].split("\n  auto-resolve-threads:", 1)[0]
        assert "secrets.DROID_REVIEW_RESOLVE_PAT" not in job_raw, (
            "聚合 job 禁止引用 PAT secret（token 边界：受限语境 + off 信号配对）"
        )
        steps = shell_data["jobs"]["droid-review"]["steps"]
        for step in steps:
            for value in (step.get("env") or {}).values():
                assert "DROID_REVIEW_RESOLVE_PAT" not in str(value), (
                    f"聚合 job 步骤 {step.get('name')} env 值引用 PAT secret"
                )

    def test_pat_resolve_job_gate_unchanged(self, shell_data):
        """auto-resolve-threads 的 needs.droid-review.result == 'success' 门原样。"""
        job = shell_data["jobs"]["auto-resolve-threads"]
        job_if = str(job.get("if", ""))
        assert "always()" in job_if
        assert "needs.preflight.outputs.ready == 'true'" in job_if
        assert "needs.droid-review.result == 'success'" in job_if, (
            "PAT job 门禁继承语义不得变动（VAL-T1-006 契约）"
        )

    def test_pat_resolve_token_contract_unchanged(self):
        """auto-resolve-threads 的 GH_TOKEN 仍恰为 DROID_REVIEW_RESOLVE_PAT。"""
        raw = SHELL_YML.read_text(encoding="utf-8")
        job_zone = raw.split("\n  auto-resolve-threads:", 1)[1]
        assert "GH_TOKEN: ${{ secrets.DROID_REVIEW_RESOLVE_PAT }}" in job_zone, (
            "PAT token 契约不动（resolveReviewThread mutation 唯一权限载体）"
        )

    def test_off_signal_env_name_consistent_between_workflow_and_engine(self, shell_data):
        """工作流 env 变量名与引擎消费名一致（拼写漂移即门控失效）。"""
        engine = (REPO_ROOT / "src/infra_core/engine/droid_review/publish_findings.py").read_text(
            encoding="utf-8"
        )
        assert self.OFF_SIGNAL_VAR in engine, "引擎侧必须消费同名 off 信号变量"
        steps = shell_data["jobs"]["droid-review"]["steps"]
        pub = next(s for s in steps if str(s.get("name", "")) == "Publish findings")
        assert self.OFF_SIGNAL_VAR in (pub.get("env") or {})


class TestLeadWorkflowCallSurface:
    def test_inputs_snake_single_form(self, lead_call):
        for name in lead_call.get("inputs", {}):
            assert "-" not in name and name == name.lower(), f"input 键必须 snake 小写: {name}"

    def test_inputs_declared(self, lead_call):
        inputs = lead_call.get("inputs", {})
        for name in (
            "engine_ref",
            "pr_number",
            "head_sha",
            "lead_timeout_minutes",
            "validator_timeout_minutes",
            "lead_max_turns",
            "validator_max_turns",
        ):
            assert name in inputs, f"workflow_call 缺少 input: {name}"

    def test_secrets_declared_complete(self, lead_call):
        secrets = lead_call.get("secrets", {})
        assert set(secrets.keys()) == CALLER_SECRETS, f"secrets 声明面漂移：{sorted(secrets)}"
        assert secrets["factory_api_key"].get("required") is True
        for name in secrets:
            assert "-" not in name and name == name.lower()

    def test_outputs_exposed_for_local_aggregate(self, lead_call):
        outputs = lead_call.get("outputs", {})
        for name in ("pr_number", "base_sha", "head_sha"):
            assert name in outputs, f"workflow_call 缺少 output: {name}"

    def test_no_top_level_concurrency(self, lead_data):
        """INFRA-626：reusable 携带顶层 concurrency 与 caller 组名组合会自死锁。"""
        assert "concurrency" not in lead_data, "reusable 顶层 concurrency 禁令违反"

    def test_top_level_permissions_baseline(self, lead_data):
        assert lead_data.get("permissions") == {"contents": "read"}

    def test_all_jobs_have_explicit_permissions(self, lead_data):
        for job_name, spec in lead_data["jobs"].items():
            assert "permissions" in spec, f"job {job_name} 缺显式 permissions"
        for job_name, spec in lead_data["jobs"].items():
            perms = spec.get("permissions") or {}
            assert perms.get("id-token") != "write", f"job {job_name} 出现 id-token: write"

    def test_no_aggregate_job_inside_reusable(self, lead_data):
        """VAL-GATE-103：reusable 内部 job 的 check 名是嵌套格式——聚合绝不进 reusable。"""
        for banned in ("droid-review", "auto-resolve-threads"):
            assert banned not in lead_data["jobs"], f"reusable 内不得定义聚合 job {banned}"


# ══════════════════════════════════════════════════════════════════════
# Part C: pass-1 工具面 + security droid 拷贝（VAL-PIPE-003 / 005 尾句）
# ══════════════════════════════════════════════════════════════════════


def _lead_job(lead_data: dict) -> dict:
    jobs = lead_data["jobs"]
    candidates = [spec for spec in jobs.values() if "pass-1" in str(spec.get("name", ""))]
    if candidates:
        return candidates[0]
    for key, spec in jobs.items():
        if any("Run lead review" in str(s.get("name", "")) for s in spec.get("steps") or []):
            return spec
    raise AssertionError("droid-review-lead.yml 缺 pass-1 job")


def _validator_job(lead_data: dict) -> dict:
    for spec in lead_data["jobs"].values():
        if any("Run validator review" in str(s.get("name", "")) for s in spec.get("steps") or []):
            return spec
    raise AssertionError("droid-review-lead.yml 缺 pass-2 job")


def _whitelist_surface(job: dict) -> str:
    """pass-1 工具白名单可见面：run 脚本 + 全部 step/job env 值。

    LEAD_ENABLED_TOOLS 既可经 env 注入（workflow 面锁定形态），也可出现在
    run 脚本（引擎默认值引用面）；两个通道都必须过发帖工具黑名单扫描。
    """
    pieces = [str(s.get("run") or "") for s in job.get("steps") or []]
    pieces.append(str(job.get("env") or {}))
    for s in job.get("steps") or []:
        pieces.append(str(s.get("env") or {}))
    return "\n".join(pieces)


class TestPass1ToolSurface:
    def setup_method(self):
        self.data = _load(LEAD_YML)
        self.job = _lead_job(self.data)
        self.runs = _step_runs(self.job)
        self.surface = _whitelist_surface(self.job)
        self.steps_by_name = {str(s.get("name") or ""): s for s in self.job.get("steps") or []}

    def test_pass1_job_exists_with_timeout(self):
        job = self.job
        timeout = str(job.get("timeout-minutes", ""))
        assert "lead_timeout_minutes" in timeout, f"pass-1 timeout 必须由 input 驱动：{timeout!r}"

    def test_soft_timeout_formula_chain(self):
        """VAL-PIPE-008（workflow 侧公式链）：soft = timeout−400s 推导注入 +
        vars 可调 + 钳制（soft < hard kill）。"""
        assert "MARGIN_SEC=400" in self.runs, "软超时公式缺 margin 400s 推导"
        assert "clamping to" in self.runs, "vars 软超时必须钳制（防 >= job timeout）"
        run_step = self.steps_by_name.get("Run lead review")
        assert run_step is not None
        env_text = yaml.safe_dump(run_step.get("env") or {})
        assert "LEAD_SOFT_TIMEOUT_SEC: ${{ vars.LEAD_SOFT_TIMEOUT_SEC }}" in env_text, (
            "pass-1 vars.LEAD_SOFT_TIMEOUT_SEC 注入面缺失"
        )

    def test_pass2_soft_timeout_formula_chain(self):
        """pass-2 同款公式链：validator_timeout−400s 在引擎侧推导（lead 文件
        只注入 vars 通道 + minutes 输入）。"""
        validator_job = _validator_job(self.data)
        step = next(
            (
                s
                for s in validator_job.get("steps") or []
                if "Run validator review" in str(s.get("name") or "")
            ),
            None,
        )
        assert step is not None
        env_text = yaml.safe_dump(step.get("env") or {})
        assert (
            "LEAD_VALIDATOR_SOFT_TIMEOUT_SEC: ${{ vars.LEAD_VALIDATOR_SOFT_TIMEOUT_SEC }}"
            in env_text
        )

    def test_enabled_tools_whitelist_contains_task(self):
        assert "LEAD_ENABLED_TOOLS" in self.surface, (
            "pass-1 步骤必须注入 enabled-tools 白名单（env 或 run 面可见）"
        )
        wl_lines = [
            ln
            for ln in self.surface.splitlines()
            if "LEAD_ENABLED_TOOLS" in ln or "--only-tools" in ln
        ]
        assert any("Task" in ln for ln in wl_lines), f"白名单必须含 Task：{wl_lines}"

    def test_whitelist_excludes_posting_tools(self):
        wl_lines = [
            ln
            for ln in self.surface.splitlines()
            if "LEAD_ENABLED_TOOLS" in ln or "--only-tools" in ln
        ]
        assert wl_lines, "白名单行缺失"
        for line in wl_lines:
            for tool in POSTING_TOOLS:
                assert tool not in line, f"pass-1 白名单含发帖类工具 {tool}: {line}"

    def test_whitelist_excludes_write_edit_exec(self):
        """round-8 P1：lead 会话面无 Write/Edit（提示词内嵌不可信 PR diff——
        注入可改写 droids 目录瘫痪安全子代理、或绝对路径覆盖审计脚本），
        无 Execute/Bash（VAL-PIPE-003 原有不变量）。workflow env 与引擎默认
        值两个通道都锁。"""
        wl_lines = [
            ln
            for ln in self.surface.splitlines()
            if "LEAD_ENABLED_TOOLS" in ln or "--only-tools" in ln
        ]
        assert wl_lines, "白名单行缺失"
        for line in wl_lines:
            for tool in ("Write", "Edit", "Execute", "Bash"):
                assert tool not in line, f"pass-1 白名单含 {tool}: {line}"

    def test_pass1_session_env_strips_github_tokens(self):
        """round-8 P1（VAL-PIPE-004 对齐 pass-2）：lead 会话零 GitHub 面——
        run_lead.sh 不调 gh，token 是纯提示注入可达面。Run lead review 步的
        GITHUB_TOKEN/GH_TOKEN 必须显式置空。"""
        lead_job = _lead_job(self.data)
        run_step = next(
            (s for s in lead_job.get("steps") or [] if str(s.get("name", "")) == "Run lead review"),
            None,
        )
        assert run_step is not None, "pass-1 缺 Run lead review 步"
        step_env = run_step.get("env") or {}
        assert step_env.get("GITHUB_TOKEN", "MISSING") == "", (
            "pass-1 会话 env 不得携带 GITHUB_TOKEN（round-8 P1）"
        )
        assert step_env.get("GH_TOKEN", "MISSING") == "", (
            "pass-1 会话 env 不得携带 GH_TOKEN（round-8 P1）"
        )

    def test_no_posting_tool_injection_anywhere(self):
        """黑名单工具名不得出现在 pass-1 job 任何 run 脚本（防旁路注入）。"""
        for tool in POSTING_TOOLS:
            assert tool not in self.runs, f"pass-1 脚本面出现发帖类工具 {tool}"

    def test_security_droid_copied_before_exec(self):
        """VAL-PIPE-005 尾句：security-reviewer.md 在 droid exec 前拷入 runner
        droids 目录（head-src/.factory/droids/，droid CLI 项目路径优先于个人路径）。"""
        steps = self.job.get("steps") or []
        copy_at = [
            i for i, s in enumerate(steps) if "security-reviewer.md" in str(s.get("run") or "")
        ]
        assert copy_at, "pass-1 缺 security-reviewer.md 拷入 droids 目录步骤"
        exec_at = next(
            (i for i, s in enumerate(steps) if "Run lead review" in str(s.get("name") or "")),
            None,
        )
        assert exec_at is not None, "pass-1 缺 Run lead review 步"
        assert max(copy_at) < exec_at, "拷贝步必须先于 droid exec（文件需在启动前就位）"
        joined = "\n".join(
            str(s.get("run") or "")
            for s in steps
            if "security-reviewer.md" in str(s.get("run") or "")
        )
        assert ".factory/droids" in joined, "拷贝目标必须是 droids 目录"
        assert "head-src" in joined, "拷贝必须落 head-src（droid exec --cwd 的项目根）"
        # mkdir -p 先行（目录可能不存在）；BASE/engine 侧定义拷入覆盖 head 侧同名文件
        assert "mkdir -p" in joined
        assert "cp" in joined


class TestPass2NoToken:
    def setup_method(self):
        self.data = _load(LEAD_YML)
        self.job = _validator_job(self.data)
        self.runs = _step_runs(self.job)
        self.steps_by_name = {str(s.get("name") or ""): s for s in self.job.get("steps") or []}

    def test_validator_job_exists_with_timeout(self):
        timeout = str(self.job.get("timeout-minutes", ""))
        assert "validator_timeout_minutes" in timeout, (
            f"pass-2 timeout 必须由 input 驱动：{timeout!r}"
        )

    def test_env_strips_github_token(self):
        """T2 锁定：pass-2 job env 剥离 GITHUB_TOKEN/GH_TOKEN。
        override-record R#9（round-11 final blocking）：`.get(key, "")` 是
        fail-open 形态——runner 默认注入 GITHUB_TOKEN，除非显式置空；删掉
        workflow 里的空串 env 条目后 key 缺失，get 缺省 "" 恒过。job 级通道
        用 MISSING 缺省（缺失即红）；step 级不得重新注入非空值（token 唯一
        来源 = job 级空串置空）。"""
        job_env = self.job.get("env") or {}
        assert job_env.get("GITHUB_TOKEN", "MISSING") == "", "pass-2 job env 不得携带 GITHUB_TOKEN"
        assert job_env.get("GH_TOKEN", "MISSING") == "", (
            "pass-2 job env 不得携带 GH_TOKEN（round-5 P1：job 级通道此前未锁）"
        )
        run_step = self.steps_by_name.get("Run validator review")
        assert run_step is not None
        step_env = run_step.get("env") or {}
        assert not step_env.get("GITHUB_TOKEN"), (
            "pass-2 步骤级不得重新注入 GITHUB_TOKEN（job 级已置空）"
        )
        assert not step_env.get("GH_TOKEN"), "pass-2 步骤级不得重新注入 GH_TOKEN"

    def test_no_github_token_in_validator_scripts(self):
        """pass-2 步骤脚本面零 token 来源引用（validator-exec 自身的 unset/护栏
        在引擎脚本内，workflow 注入面必须零携带）。字面量与 github.token 表达式
        两个通道都封（round-5 P1：只扫 secrets.GITHUB_TOKEN 漏 github.token）。"""
        job_text = str(self.job)
        for banned in ("secrets.GITHUB_TOKEN", "secrets.GH_TOKEN", "github.token"):
            assert banned not in job_text, f"pass-2 不得引用 token 来源：{banned}"

    def test_validator_no_gh_api_write(self):
        """validator 脚本面无 gh 写调用（无 token 也无从调用；防静默降级）。
        子命令面封堵：gh pr comment / gh review submit / gh issue edit 等
        写路径不含 gh api 字面量，只扫 gh api 会漏（round-5 P1）。"""
        import re

        assert not re.search(r"\bgh\s+(api|pr|issue|review|repo)\b", self.runs), (
            "pass-2 步骤不得调用 gh API/PR/issue/review 面"
        )


class TestPass2ByomSync:
    """round-5 P1 → round-6 P1 收紧：BYOM action 领取 secrets（go_github_run_token/
    worker_ci_key）——head 覆盖 = 被审 PR 供码领密钥（exfil 向量）。action 恒用
    engine pin 版本；pin 面缺 action → fail-closed 显式红（提示升 pin）。"""

    def setup_method(self):
        self.data = _load(LEAD_YML)

    def _assert_job_has_engine_pin_guard(self, job: dict, label: str) -> None:
        steps = job.get("steps") or []
        sync_at = next(
            (
                i
                for i, s in enumerate(steps)
                if str(s.get("name", "")) == "Sync BYOM action from PR head"
            ),
            None,
        )
        assert sync_at is not None, f"{label} 缺 Sync BYOM action from PR head 步"
        uses_at = next(
            (
                i
                for i, s in enumerate(steps)
                if str(s.get("uses", "")).startswith(
                    "./engine/.github/actions/setup-byom-go-github"
                )
            ),
            None,
        )
        assert uses_at is not None, f"{label} 缺 setup-byom-go-github 调用步"
        assert sync_at < uses_at, f"{label} 同步步必须先于 setup-byom-go-github 调用"
        sync_run = str(steps[sync_at].get("run") or "")
        # head→engine 覆盖必须绝迹（secrets 面基础设施不可被 head 换装）
        assert "cp head-src/.github/actions/setup-byom-go-github" not in sync_run, (
            f"{label}: head 版 BYOM action 覆盖复活（secrets exfil 向量）"
        )
        # pin 缺 action 必须 fail-closed（不许静默警告放行）
        assert "::error::" in sync_run and "exit 1" in sync_run, (
            f"{label}: pin 面缺 action 必须 fail-closed"
        )

    def test_pass1_uses_engine_pin_byom_action(self):
        self._assert_job_has_engine_pin_guard(_lead_job(self.data), "pass-1")

    def test_pass2_uses_engine_pin_byom_action(self):
        self._assert_job_has_engine_pin_guard(_validator_job(self.data), "pass-2")


class TestEngineHelperOverrideSurface:
    """round-6 P1 → round-10 P1 彻底收紧：head→engine 脚本覆盖整体废除。

    head 供码脚本带密运行（prepare_lead.sh 带 GH_TOKEN、run_lead.sh/
    run_validator.sh 带 FACTORY_API_KEY）= PR 在评审完成前执行持密代码；
    engine pin SHA 真源模型不得被旁路。任何 head-src/src/infra_core →
    engine/src/infra_core 的 cp 循环回流即红。
    """

    def test_audit_helpers_not_head_overridable(self):
        lead_data = _load(LEAD_YML)
        runs = "\n".join(
            str(s.get("run") or "")
            for spec in lead_data["jobs"].values()
            for s in spec.get("steps") or []
        )
        for helper in ("redact_secrets.sh", "classify_shard_failure.sh", "capture_host_log.sh"):
            assert helper not in runs, (
                f"{helper} 出现在 lead workflow run 面——审计/脱敏面不得被 head 覆盖"
            )

    def test_no_head_to_engine_script_copy_loop(self):
        """round-10 P1：head→engine 脚本覆盖循环整体废除（任何形态回流即红）。"""
        lead_data = _load(LEAD_YML)
        for job_name, spec in lead_data["jobs"].items():
            runs = str(spec.get("steps") or [])
            assert "head-src/src/infra_core/engine/droid_review" not in runs, (
                f"job {job_name}: head→engine 脚本覆盖回流（head 供码带密运行向量）"
            )
        raw = LEAD_YML.read_text(encoding="utf-8")
        for banned in (
            "for _h in prepare_lead.sh",
            "run_lead.sh run_validator.sh recover_lead_findings.sh",
        ):
            assert banned not in raw, f"head 覆盖循环字面回流: {banned}"


# ══════════════════════════════════════════════════════════════════════
# Part D: 工件前缀与上传面（VAL-PIPE-011 / T2）
# ══════════════════════════════════════════════════════════════════════


def _upload_steps(lead_data: dict) -> list[dict]:
    out = []
    for spec in lead_data["jobs"].values():
        for step in spec.get("steps") or []:
            if str(step.get("uses", "")).startswith("actions/upload-artifact"):
                out.append(step)
    return out


class TestArtifactPrefixContract:
    def test_upload_prefix_preserved(self, lead_data):
        uploads = _upload_steps(lead_data)
        assert uploads, "lead reusable 缺工件上传步"
        for step in uploads:
            name = step["with"]["name"]
            assert name.startswith("droid-review-debug-"), f"前缀漂移：{name}"
            assert "-lead" in name, f"lead 工件名缺 -lead 段：{name}"

    def test_upload_carries_two_pass_outputs(self, lead_data):
        paths = "\n".join(str(s["with"].get("path") or "") for s in _upload_steps(lead_data))
        for required in (
            "review_candidates.json",
            "review_validated.json",
            "findings-lead-0.json",
            "lead-full.diff",
            "lead-heartbeat.log",
            "lead-terminated.reason",
            "error-classification.txt",
            "droid-host-log-redacted.txt",
            "droid-exec-lead-stdout.json",
            "droid-exec-validator-stdout.json",
        ):
            assert required in paths, f"lead 工件缺 {required}（debug 审计面）"

    def test_upload_excludes_raw_stderr_and_sessions(self, lead_data):
        paths = "\n".join(str(s["with"].get("path") or "") for s in _upload_steps(lead_data))
        assert "lead-exec-error.log" not in paths, "未脱敏 stderr 不得进 artifact"
        assert "validator-exec-error.log" not in paths
        assert ".factory/sessions" not in paths
        for step in _upload_steps(lead_data):
            assert step["with"].get("include-hidden-files") is not True

    def test_pass1_artifact_excludes_pass2_products(self, lead_data):
        """round-5 P1 + round-11 P1：pass-1 工件（-lead 段）不得携带 pass-2
        产物——共享 runner 上一轮的陈旧副本会混进本工件：双标记判定被污染
        （review_validated.json / findings-lead-0.json），陈旧哨兵/stdout 被误归
        本 run 的 lead 诊断面（validator-prompt.md / droid-exec-validator-
        stdout.json / lead-validator-heartbeat.log）。五个文件只允许出现在
        -lead-validator 工件清单（lead-terminated.reason 两段都有，除外）。"""
        uploads = {
            str(s["with"].get("name") or ""): str(s["with"].get("path") or "")
            for s in _upload_steps(lead_data)
        }
        # 工件名带 run_attempt 段（防 rerun 撞名，r9）：按段尾锚分类。
        pass1 = [
            p
            for name, p in uploads.items()
            if name.endswith("-lead") or "-lead-${{ github.run_attempt }}" in name
        ]
        pass2 = [
            p
            for name, p in uploads.items()
            if name.endswith("-lead-validator")
            or "-lead-validator-${{ github.run_attempt }}" in name
        ]
        assert pass1 and pass2, f"双工件面缺失：{sorted(uploads)}"
        for stale in (
            "review_validated.json",
            "findings-lead-0.json",
            "validator-prompt.md",
            "droid-exec-validator-stdout.json",
            "lead-validator-heartbeat.log",
        ):
            for p in pass1:
                assert stale not in p, f"pass-1 工件清单不得携带 pass-2 产物 {stale}"
            assert any(stale in p for p in pass2), f"-lead-validator 工件必须携带 {stale}"

    def test_watchdog_compatibility_comment_present(self, lead_data):
        """前缀消费面（watchdog 配额清扫）知识落位：reusable 头注明示前缀契约。"""
        header = "\n".join(LEAD_YML.read_text(encoding="utf-8").splitlines()[:30])
        assert "droid-review-debug-" in header


# ══════════════════════════════════════════════════════════════════════
# Part E: reusable 引擎自包含（与 shards 同款取源纪律）
# ══════════════════════════════════════════════════════════════════════


class TestLeadEngineSelfContainment:
    def setup_method(self):
        self.raw = LEAD_YML.read_text(encoding="utf-8")
        self.data = _load(LEAD_YML)
        runs = []
        for spec in self.data["jobs"].values():
            runs.append(_step_runs(spec))
        self.all_runs = "\n".join(runs)

    def test_engine_scripts_from_engine_checkout(self):
        assert "engine/src/infra_core/engine/droid_review/prepare_lead.sh" in self.all_runs
        assert "engine/src/infra_core/engine/droid_review/run_lead.sh" in self.all_runs
        assert "engine/src/infra_core/engine/droid_review/run_validator.sh" in self.all_runs

    def test_engine_checkout_declared(self):
        assert "repository: hdot123/infraro-core" in self.raw
        assert "job.workflow_sha" in self.raw, "引擎 checkout 必须锚 job.workflow_sha（SHA 真源）"

    def test_head_checkout_declared(self):
        assert "head-src" in self.raw, "pass-1/pass-2 需 head-src checkout（droid exec --cwd）"

    def test_byom_action_invoked(self):
        """BYOM 链路沿用：setup-byom-go-github composite + inputs 凭证。"""
        assert "setup-byom-go-github" in self.raw
        assert "go-github-run-token: ${{ secrets.go_github_run_token }}" in self.raw
        assert "worker-ci-key: ${{ secrets.worker_ci_key }}" in self.raw

    def test_merge_base_computed_in_head_src(self):
        assert "git merge-base" in self.all_runs, "备料前置：head-src 内 merge-base 预计算"

    def test_no_sparse_checkout(self):
        """round-11 P1（#48 铁律，共享 runner 毒化）：sparse-checkout 子命令
        在本 reusable 任何 job 不得出现；唯一允许面 = 排毒步的
        core.sparseCheckout 检测行（config --type=bool --get）。旧 OR 形态
        （'sparse-checkout' not in raw or 'core.sparseCheckout' in raw）在排毒
        步在板时恒真 = fail-open。"""
        assert "sparse-checkout" not in self.raw, (
            "lead reusable 出现 sparse-checkout（#48：共享 runner 工作区毒化向量）"
        )
        assert "core.sparseCheckout" in self.raw, "排毒步检测面缺失（sparse 残留不可见）"

    def test_self_hosted_runner(self, lead_data):
        for job_name, spec in lead_data["jobs"].items():
            runs_on = spec.get("runs-on")
            assert runs_on == ["pve-linux"], f"job {job_name} runs-on 漂移：{runs_on}"
