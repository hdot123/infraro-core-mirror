"""H1 六件套 ① 契约测试（h1-alwayscheck-earlyexit，VAL-H1-002）＋ ci-ok 解耦回归（⑦）。

刀5-M1 轮询器退役窗口削五保二：② 轮询预算常量、③ stale-head 早退、④ head-drift
守卫、⑤ run 探针判定四类契约随轮询器双胞胎
（scripts/check_droid_review.sh ⟷ src/infra_core/shell/check_droid_review.sh）退役整删；
防复活由缺席断言三源承接（tests/test_merge_dependency_dag_contract.py:646/:659-666、
tests/test_ci_structure_contract.py:622/:642、scripts/livetruth_probes.py T1-04 探针），
退役后恒真，本文件不回补替代测试。

保留①  聚合 job if:always() + 上游失败 guard（droid-review.yml）
   - 聚合 job `droid-review`（check 名契约承载体）的 if 必须恒为 always()，
     不得再夹带 `needs.<上游调用 job>.result == 'success'` 之类的抑制条件——
     上游（班长换装后 = lead 调用 job）失败时聚合必须照常运行并落
     **说明性 failure check**。
   - guard 步必须在 Check lead results 之前执行，捕获上游 needs 结果，
     skipped 视为合法跳过，非 success/skipped 显式 exit 1 + ::error 判因。
   - 零新增权限：job 级 permissions 集合锁死（无 checks:write）——check 由
     GitHub 在 job 结束时自动发布，guard 无需任何 API 调用。
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.security

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "droid-review.yml"

AGGREGATE_JOB_KEY = "droid-review"


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _load_workflow() -> dict:
    return yaml.safe_load(WORKFLOW_PATH.read_text())


# ---------------------------------------------------------------------------
# ① 聚合 job if:always() + guard 契约
# ---------------------------------------------------------------------------


class TestAggregateAlwaysCheck:
    """droid-review.yml 聚合 job：if 恒 always()，上游失败必落说明性 failure。"""

    def setup_method(self):
        self.data = _load_workflow()
        self.jobs = self.data.get("jobs", {})
        self.agg = self.jobs.get(AGGREGATE_JOB_KEY)
        assert self.agg is not None, (
            f"聚合 job key `{AGGREGATE_JOB_KEY}` 必须存在（check 名精确契约，"
            "branch-protection/ci-ok 依赖）"
        )

    def test_aggregate_if_is_unconditional_always(self):
        """VAL-H1-002：聚合 job always() + 廉价门 preflight（非标签门）。

        禁止回退 `always() && needs.<上游>.result == 'success'`（上游失败时
        skip 聚合 → check 永不出现 → ci-ok 空转）。preflight.ready 仅推迟
        lead/聚合到 ci-ok+qa-ok 双绿后，不是 processing 标签 SKIPPED 假绿面。
        """
        job_if = " ".join(str(self.agg.get("if", "")).split())
        # B cutover：preflight.result==success 即真跑（含 NOT_READY 显式红）；
        # 禁 ready==true 门把未齐变成 SKIPPED 假绿。第一刀已摘 pull_request。
        # P8-T1（2026-11-08）：前置文件锁 DROID_REVIEW_ENABLED（未设=停），
        # 审查线已停终态的双因子面；聚合 job 的 always() 显红语义不变。
        expected = (
            "always() && (vars.DROID_REVIEW_ENABLED || '') == 'enabled' && "
            "(github.event_name == 'pull_request_target' || "
            "github.event_name == 'workflow_dispatch') && needs.preflight.result == 'success'"
        )
        assert job_if == expected, f"聚合 job if 必须恰为 {expected!r}，实际：{job_if!r}"
        assert "needs.lead.result == 'success'" not in job_if, (
            "禁止 lead.result 抑制聚合（ci-ok 空转根因）"
        )
        assert "processing" not in job_if, "禁止标签门回归"
        assert "outputs.ready == 'true'" not in job_if, (
            "禁止 job 级 ready 门（未齐须显式红，禁 skip）"
        )

    def test_guard_step_exists_before_check_results(self):
        """guard 步存在且先于 Check lead results（上游失败先短路再谈聚合）。"""
        steps = self.agg.get("steps") or []
        guard_at = [
            i
            for i, s in enumerate(steps)
            if "Guard upstream job failures" in str(s.get("name", ""))
        ]
        check_at = [i for i, s in enumerate(steps) if s.get("id") == "check_results"]
        assert len(guard_at) == 1, "Guard upstream job failures 步必须恰有 1 个"
        assert len(check_at) == 1, "check_results 步必须恰有 1 个"
        assert guard_at[0] < check_at[0], (
            "guard 步必须先于 Check lead results——上游失败先落说明性 failure，不再进入聚合发布逻辑"
        )

    def test_guard_captures_all_upstream_results(self):
        """guard 必须捕获全部上游 needs 结果（班长换装后上游收敛为 lead
        调用 job 单点——两段式业务体单源 lead reusable）。"""
        steps = self.agg.get("steps") or []
        guard = next(s for s in steps if "Guard upstream job failures" in str(s.get("name", "")))
        env = guard.get("env") or {}
        for var, expr in (("LEAD_RESULT", "needs.lead.result"),):
            assert env.get(var) == f"${{{{ {expr} }}}}", f"guard env 缺少 {var} ← {expr} 捕获"

    def test_guard_skipped_is_legal_and_failure_is_explanatory(self):
        """skipped=合法跳过；非 success/skipped 显式 exit 1 + ::error 判因。"""
        steps = self.agg.get("steps") or []
        guard = next(s for s in steps if "Guard upstream job failures" in str(s.get("name", "")))
        script = str(guard.get("run") or "")
        # 全部上游结果都做 skipped 豁免（docs-only 空备料 = 合法跳过，lead
        # 调用 job 结论仍 success；skipped 豁免保留对 shell 链的兜底）
        for var in ("LEAD_RESULT",):
            assert '"$' + var + '"' in script, f"guard 脚本必须引用 {var}"
        assert script.count('!= "skipped"') == 1, (
            "全部上游结果都必须豁免 skipped（合法跳过不构成失败）"
        )
        assert "exit 1" in script, "上游失败必须 exit 1（job 落 failure check）"
        assert "::error::" in script, "失败必须带 ::error 说明性判因输出"

    def test_guard_zero_new_permissions(self):
        """零新增权限：聚合 job permissions 集合锁死，无 checks:write。

        check 由 GitHub 在 job 结束时自动发布（job 名 = check 名），guard
        无需任何 API 调用——checks:write 是多余的权限面。
        """
        perms = self.agg.get("permissions") or {}
        assert perms == {
            "contents": "read",
            "pull-requests": "write",
            "issues": "write",
            "actions": "write",
        }, f"聚合 job permissions 必须保持既有四面，实际：{perms}"
        # 全 workflow 任何 job 都不得新增 checks:write（preflight 可读 check-runs），
        # 除 pr-head-check-mirror（#420 workflow_run → PR head REST 镜像，仅此 job）。
        for job_name, job in self.jobs.items():
            job_perms = (job or {}).get("permissions") or {}
            checks_perm = job_perms.get("checks")
            if job_name == "pr-head-check-mirror":
                assert checks_perm == "write", (
                    "mirror job 必须仅 checks:write（workflow_run SHA 漂移）"
                )
                continue
            assert checks_perm in (None, "read"), (
                f"job {job_name} checks 权限只允许 read（廉价门 preflight），实际：{checks_perm!r}"
            )
        assert "checks" not in (self.data.get("permissions") or {}), (
            "workflow 顶层不得新增 checks 权限"
        )

    def test_three_contracts_intact(self):
        """三契约回归：workflow 名 / 聚合 job key 不因本变更漂移。"""
        assert self.data.get("name") == "Droid Auto Review"
        assert AGGREGATE_JOB_KEY in self.jobs


# ---------------------------------------------------------------------------
# ⑦ ci-ok 消费面回归（四实参接口不变）
# ---------------------------------------------------------------------------


class TestCiOkDecoupledFromDroidPoller:
    """ci-ok 不再消费 check_droid_review.sh（廉价门先绿再审）。"""

    def test_ci_yml_does_not_invoke_droid_poller(self):
        ci_raw = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text()
        assert "check_droid_review.sh" not in ci_raw, (
            "ci.yml 不得再调用 check_droid_review.sh（Droid 由 workflow_run 调度）"
        )

    def test_droid_shell_uses_cheap_gates_preflight(self):
        droid_raw = (REPO_ROOT / ".github/workflows/droid-review.yml").read_text()
        assert "check_cheap_gates_green.sh" in droid_raw
        assert "workflow_run:" in droid_raw
