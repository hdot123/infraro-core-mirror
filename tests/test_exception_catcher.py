"""exception_catcher 纯函数模块＋承接 workflow 契约测试（m2 统一承接件 — VAL-M2-001~007，TDD 红先行）。

真源=validation-contract.md m2 断言 + mission AGENTS.md 边界 + architecture.md
组件设计 §2.1/2.2；模式母本=board_sync_parse.py / tests/test_board_sync_workflow.py。

覆盖面（断言对账）：
- VAL-M2-001：指纹构建（workflow+失败 job+分支上下文；droid-task 含 task_id/kind）、
  卡内容构建（run 链/失败 job/失败步/首行错误/成因初判）、xc-frame 计数台账、
  恢复判定、升级判定、噪声过滤全路径。
- VAL-M2-002：去重语义（同源一张未消卡；signal-set 无变化静默；异源各建各卡）。
- VAL-M2-003：恢复流转（源头转绿/消失 → 评论+关闭；未转绿不关闭）。
- VAL-M2-004：升级语义（滑窗超阈值 → 升级标+卡内 @；未超不升级；通知路唯一——
  模块源码无外部通知端点调用）。
- VAL-M2-005/007（TestWorkflowWiring）：承接 workflow 触发面 5 源＋schedule、
  pve runs-on、顶层只读＋job 级 issues:write/actions:read、写面 DISPATCH_TOKEN、
  kill-switch 默认关＋dry-run 三态、零 checkout＋ast 校验、无吞错路径。
- VAL-M2-006（TestRedlineUntouched）：判定口径两文件零改动（对基线 5a6228d）。
- 纯函数红线：模块零 I/O 副作用（决策与执行分离，board_sync_parse 同款）。
- 噪声过滤四路径：fork-PR qa-ok 红不立卡、8 禁用 workflow 不承接、
  needs-triage 永不自动打（tests/test_droid_task_executor.py 契约红线）、
  PR 阶段红只承接自愈未消的。
- 实弹约束：日志解析按 job 名+行内容，不依赖 step 字段（UNKNOWN STEP 实弹证实）。
- INFRA-913 教训：检索串与标题同源生成。
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml

from tests.script_module_helpers import load_script_module

REPO_ROOT = Path(__file__).resolve().parent.parent
CATCHER_SCRIPT = REPO_ROOT / "scripts" / "exception_catcher.py"

# 模块加载名即 CLI 门控名：exception_catcher.py 的 main() 入口必须以
# `if __name__ == "__main__"` 形态放行（workflow 步调用走 __main__，测试导入
# 用 _MODULE_NAME 别名不触发 stdin 主流程）。
_MODULE_NAME = "exception_catcher_under_test"


@pytest.fixture(scope="module")
def xc():
    """按需加载 scripts/exception_catcher.py（实现缺席时给红阶段指引）。"""
    try:
        return load_script_module(CATCHER_SCRIPT, _MODULE_NAME)
    except (FileNotFoundError, ImportError, SystemExit) as exc:
        raise AssertionError(
            f"scripts/exception_catcher.py 未实现（TDD 红阶段预期失败；实现后本套件须全绿）：{exc!r}"
        ) from exc


# ═══════════════════════════════ 噪声过滤（四路径） ═══════════════════════════════


class TestNoiseFilter:
    """噪声过滤：fork-PR qa-ok 红不立卡、禁用件不承接、needs-triage 永不自动打、
    PR 阶段红只承接自愈未消的（VAL-M2-001）。"""

    def test_fork_pr_qa_ok_red_not_ticketed(self, xc):
        """fork-PR qa-ok 红被过滤不立卡（adjudicated_findings.json 裁定正确行为）。"""
        decision = xc.decide(
            {
                "workflow": "QA",
                "event": "workflow_run",
                "branch_context": "pr",
                "pr_base": "main",
                "pr_is_fork": True,
                "run": {"id": 700, "conclusion": "failure"},
            }
        )
        assert decision["action"] == "skip"
        assert "fork" in decision["reason"]

    def test_fork_pr_non_qa_ok_job_is_noise(self, xc):
        """fork-PR 阶段红（含 qa-ok 聚合外的失败 job）一律不承接（自愈面管不到 fork）。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "pull_request",
                "branch_context": "pr",
                "pr_base": "main",
                "pr_is_fork": True,
                "run": {"id": 701, "conclusion": "failure"},
            }
        )
        assert decision["action"] == "skip"
        assert "fork" in decision["reason"]

    def test_same_repo_pr_red_not_fork_noise(self, xc):
        """同仓 PR 红不判 fork 噪声——走 PR 阶段判定链（自愈未消 gate）。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "workflow_run",
                "branch_context": "pr",
                "pr_base": "main",
                "pr_is_fork": False,
                "selfheal_exhausted": False,
                "run": {"id": 702, "conclusion": "failure"},
            }
        )
        assert decision["action"] == "skip"
        assert "fork" not in decision["reason"]
        assert "自愈" in decision["reason"]

    def test_disabled_workflows_not_ticketed(self, xc):
        """8 个页面禁用 workflow 不承接（逐一名单锚定，inventory §8）。"""
        disabled = [
            "Auto Merge",
            "Droid Auto Review",
            "Evolution Governance",
            "Evolution Heartbeat Reusable",
            "Evolution Scan Reusable",
            "PR Queue Controller",
            "Merge Board",
            "Release Please",
        ]
        assert sorted(xc.DISABLED_WORKFLOW_NAMES) == sorted(disabled)
        for name in disabled:
            decision = xc.decide(
                {
                    "workflow": name,
                    "event": "workflow_run",
                    "branch_context": "main",
                    "pr_base": "main",
                    "run": {"id": 800, "conclusion": "failure"},
                }
            )
            assert decision["action"] == "skip", name
            assert "禁用" in decision["reason"], name

    def test_needs_triage_never_autolabelled(self, xc):
        """needs-triage 永不自动打：任何承接路径的建卡标签集都不含 needs-triage
        （tests/test_droid_task_executor.py:445-461 契约红线）。"""
        for event in (
            {
                "workflow": "CI",
                "event": "workflow_run",
                "branch_context": "main",
                "run": {"id": 901},
            },
            {"workflow": "QA", "event": "schedule", "branch_context": "main", "run": {"id": 902}},
            {
                "workflow": "Droid Task Executor",
                "event": "workflow_run",
                "branch_context": "main",
                "task": {"task_id": "gh-100-1", "kind": "linear-gateway"},
                "run": {"id": 903},
            },
            {
                "workflow": "Evolution Governance",
                "event": "workflow_run",
                "branch_context": "main",
                "run": {"id": 904},
            },
        ):
            decision = xc.decide(event)
            if decision["action"] == "create":
                assert "needs-triage" not in decision["labels"], event

    def test_qa_main_red_label_is_infra_failed_not_needs_triage(self, xc):
        """QA 主分支红建卡标签=infra-failed（不污染人工分诊队列）。"""
        decision = xc.decide(
            {
                "workflow": "QA",
                "event": "schedule",
                "branch_context": "main",
                "run": {"id": 905, "conclusion": "failure"},
            }
        )
        assert decision["action"] == "create"
        assert "infra-failed" in decision["labels"]
        assert "needs-triage" not in decision["labels"]

    def test_pr_red_blocked_until_self_heal_exhausted(self, xc):
        """PR 阶段红、自愈未消（watchdog/unlock-rerun/autofix 兜得住）→ 不立卡。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "pull_request",
                "branch_context": "pr",
                "pr_base": "main",
                "selfheal_exhausted": False,
                "run": {"id": 910, "conclusion": "failure"},
            }
        )
        assert decision["action"] == "skip"
        assert "自愈" in decision["reason"]

    def test_pr_red_ticketed_when_self_heal_exhausted(self, xc):
        """PR 阶段红、自愈已消不掉（重跑耗尽/开关关闭）→ 承接立卡。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "pull_request",
                "branch_context": "pr",
                "pr_base": "main",
                "selfheal_exhausted": True,
                "run": {"id": 911, "conclusion": "failure"},
            }
        )
        assert decision["action"] == "create"
        assert decision["route"] == "pr"

    def test_pr_red_with_main_conductor_red_routes_to_main(self, xc):
        """PR 分支上但源是 main 传导红（workflow_run 事件基分支=main）→ 主线承接，
        非 PR 噪声面（点位②传导红落此）。"""
        decision = xc.decide(
            {
                "workflow": "Quality Gate",
                "event": "workflow_run",
                "branch_context": "main",
                "pr_base": "main",
                "selfheal_exhausted": False,
                "run": {"id": 912, "conclusion": "failure"},
            }
        )
        assert decision["route"] == "main"

    def test_fork_noise_takes_precedence_over_selfheal_gate(self, xc):
        """fork 噪声过滤优先于自愈 gate：fork+自愈已消也不立卡。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "pull_request",
                "branch_context": "pr",
                "pr_base": "main",
                "pr_is_fork": True,
                "selfheal_exhausted": True,
                "run": {"id": 913, "conclusion": "failure"},
            }
        )
        assert decision["action"] == "skip"
        assert "fork" in decision["reason"]


# ═══════════════════════════════ 指纹构建（VAL-M2-002 面） ═══════════════════════════════


class TestFingerprint:
    """指纹构建：workflow+失败 job+分支上下文；droid-task 含 task_id/kind；
    同源同指纹（一源一张未消卡）、异源异指纹、标题与检索串同源（INFRA-913）。"""

    def test_fingerprint_deterministic_same_input(self, xc):
        """同入参同指纹（纯函数，可重放）。"""
        kwargs = {
            "workflow": "CI",
            "failed_job": "check_zero_red_aggregation",
            "branch_context": "main",
            "task_id": None,
            "task_kind": None,
        }
        fp1 = xc.build_failure_fingerprint(**kwargs)
        fp2 = xc.build_failure_fingerprint(**kwargs)
        assert fp1 == fp2
        assert fp1["fingerprint"]

    def test_fingerprint_same_source_same_card_key(self, xc):
        """同源重复失败事件指纹一致——去重键稳定（一源一张未消卡前提）。"""
        fp1 = xc.build_failure_fingerprint("CI", "check_zero_red_aggregation", "main")
        fp2 = xc.build_failure_fingerprint("CI", "check_zero_red_aggregation", "main")
        assert fp1["fingerprint"] == fp2["fingerprint"]

    def test_fingerprint_differs_by_branch_context(self, xc):
        """main 类与 PR 类分支上下文不同指纹（同 workflow/job）。"""
        fp_main = xc.build_failure_fingerprint("CI", "pytest", "main")
        fp_pr = xc.build_failure_fingerprint("CI", "pytest", "pr")
        assert fp_main["fingerprint"] != fp_pr["fingerprint"]

    def test_fingerprint_differs_by_failed_job(self, xc):
        """不同失败 job 不同指纹（按 job 名分指纹——Board Sync 多腿依据）。"""
        fp_a = xc.build_failure_fingerprint("Board Sync", "board-sync", "main")
        fp_b = xc.build_failure_fingerprint("Board Sync", "board-sync-tick", "main")
        assert fp_a["fingerprint"] != fp_b["fingerprint"]

    def test_fingerprint_differs_by_workflow(self, xc):
        """不同 workflow 不同指纹。"""
        fp_a = xc.build_failure_fingerprint("CI", "pytest", "main")
        fp_b = xc.build_failure_fingerprint("Quality Gate", "pytest", "main")
        assert fp_a["fingerprint"] != fp_b["fingerprint"]

    def test_droid_task_fingerprint_includes_task_id_kind(self, xc):
        """droid-task 并轨指纹含 task_id/kind 上下文（Linear 二道闸语义保留），
        不同 task 不同指纹；指纹标题沿用既有「droid-task 执行失败」短语
        （droid-task.yml 兜底卡标题指纹约定，INFRA-913 同源）。"""
        fp1 = xc.build_failure_fingerprint(
            "Droid Task Executor", "execute", "main", task_id="gh-100-1", task_kind="linear-gateway"
        )
        fp2 = xc.build_failure_fingerprint(
            "Droid Task Executor", "execute", "main", task_id="gh-101-2", task_kind="code-task"
        )
        assert fp1["task_id"] == "gh-100-1"
        assert fp1["task_kind"] == "linear-gateway"
        assert fp1["fingerprint"] != fp2["fingerprint"]
        assert "droid-task 执行失败" in fp1["legacy_task_phrase"]
        assert fp1["task_id"] in fp1["legacy_task_phrase"]

    def test_droid_task_fingerprint_without_task_context_is_deterministic(self, xc):
        """task 上下文缺失（timed_out/丢弃 run 面无 payload）→ task_id=None 且指纹确定。"""
        fp1 = xc.build_failure_fingerprint("Droid Task Executor", "execute", "main")
        fp2 = xc.build_failure_fingerprint("Droid Task Executor", "execute", "main")
        assert fp1["task_id"] is None
        assert fp1["fingerprint"] == fp2["fingerprint"]

    def test_search_string_generated_from_title_same_source(self, xc):
        """检索串与标题同源生成（INFRA-913 教训）：search_query 引用标题原文——
        非独立拼串；标题含 SEARCH_PHRASE_PREFIX 前缀（[...] 包装）。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        title = xc.build_issue_title(fp)
        assert title.startswith(f"[{xc.SEARCH_PHRASE_PREFIX}]")
        assert xc.SEARCH_PHRASE_PREFIX in title
        assert xc.build_search_query(fp) == f'"{title}" in:title'

        fp_task = xc.build_failure_fingerprint(
            "Droid Task Executor", "execute", "main", task_id="gh-100-1", task_kind="linear-gateway"
        )
        title_task = xc.build_issue_title(fp_task)
        assert "droid-task 执行失败" in title_task
        assert "gh-100-1" in title_task
        assert title_task in xc.build_search_query(fp_task)


# ═══════════════════════════════ 卡内容构建 ═══════════════════════════════


class TestCardContent:
    """卡内容构建：run 链/失败 job/失败步/首行错误/成因初判（VAL-M2-001）。"""

    def test_card_content_main_fields(self, xc):
        """主线红卡：标题/正文含失败 job、首行错误、成因初判、run 链。"""
        fp = xc.build_failure_fingerprint("CI", "check_zero_red_aggregation", "main")
        log = (
            "2026-11-10T08:00:00Z job started\n"
            "##[error] Process completed with exit code 1\n"
            "Traceback (most recent call last):\n"
        )
        card = xc.build_issue_card(
            fp,
            run_urls=["https://example/runs/1", "https://example/runs/2"],
            log=log,
            failed_job="check_zero_red_aggregation",
            failed_step="zero-red scan",
        )
        assert card["title"].startswith(f"[{xc.SEARCH_PHRASE_PREFIX}]")
        for frag in (
            "check_zero_red_aggregation",
            "##[error] Process completed with exit code 1",
            "https://example/runs/1",
            "https://example/runs/2",
        ):
            assert frag in card["body"], frag
        assert card["cause"]
        assert card["first_error"] == "##[error] Process completed with exit code 1"

    def test_card_content_droid_task_fields(self, xc):
        """droid-task 卡：task_id/kind/repo/source 上下文保留（并轨单一事实源）。"""
        fp = xc.build_failure_fingerprint(
            "Droid Task Executor", "execute", "main", task_id="gh-100-1", task_kind="linear-gateway"
        )
        card = xc.build_issue_card(
            fp,
            run_urls=["https://example/runs/9"],
            log="droid exec failed: model-side abort",
            failed_job="execute",
            failed_step=None,
            task={
                "task_id": "gh-100-1",
                "kind": "linear-gateway",
                "repo": "hdot123/infraro-core",
                "source": "linear",
            },
        )
        assert card["title"].startswith("droid-task 执行失败")
        assert "gh-100-1" in card["title"]
        for frag in (
            "gh-100-1",
            "linear-gateway",
            "hdot123/infraro-core",
            "https://example/runs/9",
        ):
            assert frag in card["body"], frag

    def test_first_error_line_extraction(self, xc):
        """首行错误=日志中首个错误形态行（错误类优先按位置序）。"""
        log = (
            "Collecting tests\n"
            "judge: check-runs HTTP 502 upstream\n"
            "Traceback (most recent call last):\n"
            '  File "x.py", line 1\n'
        )
        picked = xc.extract_first_error_line(log)
        assert picked is not None
        assert "HTTP 502" in picked

    def test_first_error_line_error_class_precedes(self, xc):
        """无 5xx 时取错误类首行（Traceback/exit code 形态）。"""
        log = "step started\n##[error] Process completed with exit code 1\nsecond line\n"
        assert xc.extract_first_error_line(log) == "##[error] Process completed with exit code 1"

    def test_first_error_line_benign_log_returns_none(self, xc):
        """无错误形态的日志 → None（不虚构首行错误）。"""
        assert xc.extract_first_error_line("Collecting tests\n3 passed in 2.1s\n") is None

    def test_parse_failed_log_ignores_unknown_step(self, xc):
        """实弹约束：`gh run view --log-failed` 的 step 字段返回 UNKNOWN STEP——
        解析按 job 名+行内容，UNKNOWN STEP 被丢弃不进卡，失败 job 保留。"""
        parsed = xc.parse_failed_log(
            failed_job="execute",
            failed_step="UNKNOWN STEP",
            log_text="##[error] Process completed with exit code 1\n",
        )
        assert parsed["failed_job"] == "execute"
        assert parsed["failed_step"] is None
        assert parsed["first_error"] == "##[error] Process completed with exit code 1"

    def test_parse_failed_log_keeps_varied_step(self, xc):
        """非 UNKNOWN 的 step 名保留（UNKNOWN 歧义仅对字面 UNKNOWN STEP/unknown）。"""
        parsed = xc.parse_failed_log(
            failed_job="execute", failed_step="Launch droid", log_text="boom\n"
        )
        assert parsed["failed_step"] == "Launch droid"

    def test_cause_verdict_initial_classes(self, xc):
        """成因初判分类（扩展 INFRA_SIGNATURES 思路）：5xx/超时各归其类。"""
        assert xc.cause_verdict("judge: check-runs HTTP 502 upstream") == xc.CAUSE_INFRA
        assert xc.cause_verdict("urlopen error timed out") == xc.CAUSE_TIMEOUT
        assert xc.CAUSE_INFRA != xc.CAUSE_TIMEOUT

    def test_cause_verdict_fork_qa_ok_adjudicated(self, xc):
        """fork-PR qa-ok 红判「裁定正确行为」——不误报为需修缺陷
        （adjudicated_findings.json qa-ok-fork-failclosed-design-pinned）。"""
        verdict = xc.cause_verdict(
            "required job skipped: qa-ok aggregator on fork pr", workflow="QA"
        )
        assert verdict == xc.CAUSE_FORK_QA_OK

    def test_cause_verdict_fallback_unknown(self, xc):
        """无签名命中 → 待查类（不虚构归因）。"""
        verdict = xc.cause_verdict("AssertionError: expected 3 == 5")
        assert "待查" in verdict


# ═══════════════════════════════ xc-frame 计数台账（VAL-M2-002 面） ═══════════════════════════════


class TestFramesLedger:
    """body 内 <!-- xc-frames: --> 逐次追加；signal-set 无变化静默（防重放噪音）。"""

    def test_parse_frames_absent_and_garbage(self, xc):
        """无标记 → []；块内垃圾行跳过不放大。"""
        assert xc.parse_frames("普通正文") == []
        marker_body = (
            f"{xc.XC_FRAME_MARKER_PREFIX}\n"
            "not-json-at-all\n"
            '{"ts": "2026-11-10T08:00:00Z", "run_id": 1}\n'
            "-->"
        )
        frames = xc.parse_frames(marker_body)
        assert len(frames) == 1
        assert frames[0]["run_id"] == 1

    def test_frames_block_roundtrip(self, xc):
        """单帧写→读一致（台账单行 JSON 形态）。"""
        frame = {"ts": "2026-11-10T08:00:00Z", "run_id": 42444538737}
        body = xc.append_frame("", frame)
        assert xc.parse_frames(body) == [frame]

    def test_append_frame_on_empty_body_creates_marker(self, xc):
        """空 body 首帧 → 生成带标记的台账块。"""
        body = xc.append_frame("", {"ts": "t1", "run_id": 1})
        assert xc.XC_FRAME_MARKER_PREFIX in body
        assert "-->" in body
        assert len(xc.parse_frames(body)) == 1

    def test_append_frame_appends_not_replaces(self, xc):
        """逐次追加：两帧都在台账且保序。"""
        body = xc.append_frame("", {"ts": "t1", "run_id": 1})
        body2 = xc.append_frame(body, {"ts": "t2", "run_id": 2})
        frames = xc.parse_frames(body2)
        assert [f["run_id"] for f in frames] == [1, 2]

    def test_signal_set_unchanged_silent(self, xc):
        """signal-set 无变化（同 run_id 同 ts 重放）→ 静默（action=None，body 不动）。"""
        body = xc.append_frame("", {"ts": "2026-11-10T08:00:00Z", "run_id": 5})
        action, new_body = xc.frames_next_action(1, body, "2026-11-10T08:00:00Z", 5)
        assert action is None
        assert new_body == body

    def test_ts_only_change_is_replay_noise_silent(self, xc):
        """同 run_id 仅 ts 变化（事件重放）→ 静默，不虚增计数。"""
        body = xc.append_frame("", {"ts": "2026-11-10T08:00:00Z", "run_id": 5})
        action, _ = xc.frames_next_action(1, body, "2026-11-10T09:00:00Z", 5)
        assert action is None

    def test_signal_set_changed_appends_frame(self, xc):
        """signal-set 变化（新 run_id）→ 追加动作＋新 body 含两帧。"""
        body = xc.append_frame("", {"ts": "2026-11-10T08:00:00Z", "run_id": 5})
        action, new_body = xc.frames_next_action(1, body, "2026-11-10T09:00:00Z", 6)
        assert action == "append_frame"
        assert [f["run_id"] for f in xc.parse_frames(new_body)] == [5, 6]

    def test_dedupe_same_source_updates_existing_card_only(self, xc):
        """去重语义：同源第二次失败=对既有卡追加 frame，不产生第二张卡的动作
        （build_issue_card 仅在无卡路径调用——decide 的 trace 面可证）。"""
        event = {
            "workflow": "CI",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 920, "conclusion": "failure"},
            "failed_job": "pytest",
            "existing_issue": {
                "number": 42,
                "state": "open",
                "body": xc_frames_empty_body(xc),
            },
            "now": "2026-11-10T09:00:00Z",
        }
        decision = xc.decide(event)
        assert decision["action"] == "append_frame"
        assert decision["issue_number"] == 42
        frames = xc.parse_frames(decision["body"])
        assert len(frames) == 1 and frames[0]["run_id"] == 920


def xc_frames_empty_body(xc) -> str:
    """既有卡 body 样例（承接件立卡形态：归属指纹标记在位）。"""
    fp = xc.build_failure_fingerprint("CI", "pytest", "main")
    return f"## 既有卡正文\n\n{xc.XC_FINGERPRINT_MARKER_TEMPLATE.format(fingerprint=fp['fingerprint'])}\n"


# ═══════════════════════ 块后内容保留（scrutiny MERGE-1 回归锁） ═══════════════════════


class TestAppendFramePreservesSuffix:
    """append_frame 必须保留台账块之后的内容（scrutiny r1 MERGE-1 回归锁）。

    #900 单遍化改造曾丢弃 parse_frames_block 的 _suffix：块后的人工批注/
    fingerprint 标记随追加轮静默消失——标记被删后 parse_card_fingerprint
    返 None，恢复审计对平失配。旧形 re.sub 只剥块、保块后内容，本组测试
    锁定该语义。
    """

    def _body_with_trailing_fingerprint(self, xc) -> str:
        """立卡形态＋块后手工追加的归属指纹标记（触发缺陷的真实形态）。"""
        body = xc.append_frame("", {"ts": "t1", "run_id": 1})
        return body + "\n<!-- xc-fingerprint: abc123 -->\n"

    def test_content_after_block_survives_append(self, xc):
        """块后正文在追加轮保留（缺陷形态直接丢弃）。"""
        body = self._body_with_trailing_fingerprint(xc)
        new_body = xc.append_frame(body, {"ts": "t2", "run_id": 2})
        assert "<!-- xc-fingerprint: abc123 -->" in new_body, (
            f"content after the frames block must survive append_frame; got:\n{new_body}"
        )
        assert "xc-fingerprint: abc123" in new_body

    def test_fingerprint_parseable_after_append(self, xc):
        """块后 fingerprint 标记在追加后仍可解析（恢复审计对平不断链）。"""
        body = self._body_with_trailing_fingerprint(xc)
        new_body = xc.append_frame(body, {"ts": "t2", "run_id": 2})
        assert xc.parse_card_fingerprint(new_body) == "abc123"

    def test_appended_block_goes_after_preserved_content(self, xc):
        """重建的台账块落最后（旧形 re.sub 剥块后 block 接尾语义）。"""
        body = self._body_with_trailing_fingerprint(xc)
        new_body = xc.append_frame(body, {"ts": "t2", "run_id": 2})
        marker_at = new_body.index(xc.XC_FRAME_MARKER_PREFIX)
        fp_at = new_body.index("xc-fingerprint: abc123")
        assert fp_at < marker_at, (
            f"rebuilt block must come after preserved trailing content; got:\n{new_body}"
        )
        # 块后内容与块之间保持旧形的双换行衔接
        assert new_body[marker_at - 2 : marker_at] == "\n\n"

    def test_two_frames_before_suffix_preserved(self, xc):
        """多次追加迭代后块后内容仍在（逐轮保留不衰减）。"""
        body = self._body_with_trailing_fingerprint(xc)
        body = xc.append_frame(body, {"ts": "t2", "run_id": 2})
        body = xc.append_frame(body, {"ts": "t3", "run_id": 3})
        assert "xc-fingerprint: abc123" in body
        assert [f["run_id"] for f in xc.parse_frames(body)] == [1, 2, 3]
        assert xc.parse_card_fingerprint(body) == "abc123"

    def test_byte_equivalence_with_legacy_re_sub_semantics(self, xc):
        """无块后内容时与旧形 re.sub 语义逐字节等价（历史形态不回归）。"""
        frame1, frame2 = {"ts": "t1", "run_id": 1}, {"ts": "t2", "run_id": 2}
        body = xc.append_frame("", frame1)
        # 旧形（#900 前）参考实现：parse_frames 全块扫描＋re.sub 剥块
        legacy_frames = xc.parse_frames(body)
        legacy_frames.append(frame2)
        legacy_block = xc.build_frames_block(legacy_frames)
        legacy_pattern = re.escape(xc.XC_FRAME_MARKER_PREFIX) + r"\n.*?\n?-->"
        legacy_stripped = re.sub(legacy_pattern, "", body, flags=re.DOTALL).rstrip()
        legacy_body = f"{legacy_stripped}\n\n{legacy_block}".lstrip()
        assert xc.append_frame(body, frame2) == legacy_body


# ═══════════════════════════════ 恢复判定（VAL-M2-003） ═══════════════════════════════


class TestRecovery:
    """恢复判定：源头转绿/消失 → 评论+关闭；未转绿不关闭。"""

    def test_recovery_close_when_source_green(self, xc):
        decision = xc.recovery_decision(
            {"number": 42, "state": "open"}, source_conclusion="success", last_run_id=920
        )
        assert decision == {
            "action": "close",
            "issue_number": 42,
            "comment_body": decision["comment_body"],
        }
        assert "恢复" in decision["comment_body"]
        assert "920" in decision["comment_body"]

    def test_recovery_close_when_source_gone(self, xc):
        """源头消失（来源结论缺——无最新实例）→ 评论+关闭（防幻影红卡挂着）。"""
        decision = xc.recovery_decision(
            {"number": 43, "state": "open"}, source_conclusion=None, last_run_id=921
        )
        assert decision["action"] == "close"
        assert "恢复" in decision["comment_body"]

    def test_recovery_garbage_conclusion_fail_closed(self, xc):
        """垃圾结论串（采集面损毁）→ 不恢复关闭（损坏证据 fail-closed，
        宁可挂红卡人工看，不可凭脏数据关卡）。"""
        assert (
            xc.recovery_decision(
                {"number": 49, "state": "open"}, source_conclusion="garbage", last_run_id=927
            )
            is None
        )

    def test_recovery_stays_open_on_red(self, xc):
        """未转绿（failure）不关闭。"""
        assert (
            xc.recovery_decision(
                {"number": 44, "state": "open"}, source_conclusion="failure", last_run_id=922
            )
            is None
        )

    def test_recovery_neutral_conclusions_not_recovery(self, xc):
        """cancelled/skipped 非绿非红——不判恢复（中性收尾面）。"""
        assert (
            xc.recovery_decision(
                {"number": 45, "state": "open"}, source_conclusion="cancelled", last_run_id=923
            )
            is None
        )
        assert (
            xc.recovery_decision(
                {"number": 46, "state": "open"}, source_conclusion="skipped", last_run_id=924
            )
            is None
        )

    def test_recovery_closed_card_no_action(self, xc):
        """卡已关（人工或前轮）→ 零动作。"""
        assert (
            xc.recovery_decision(
                {"number": 47, "state": "closed"}, source_conclusion="success", last_run_id=925
            )
            is None
        )

    def test_timed_out_is_red_not_recovery(self, xc):
        """timed_out 属红（check_zero_red 语义表同口径）——不误判恢复。"""
        assert (
            xc.recovery_decision(
                {"number": 48, "state": "open"}, source_conclusion="timed_out", last_run_id=926
            )
            is None
        )


# ═══════════════════════════════ 升级判定（VAL-M2-004） ═══════════════════════════════


class TestEscalation:
    """升级判定：滑动窗口超阈值 → 升级标+卡内 @ 本人（唯一通知路）。"""

    def test_escalation_threshold_constants_conservative_defaults(self, xc):
        """升级阈值/窗口为模块常量，默认档=呈裁②未裁前保守档（2 小时窗口/窗口内
        同源 ≥2 次当日未消）。"""
        assert xc.XC_ESCALATION_WINDOW_SECONDS == 7200
        assert xc.XC_ESCALATION_THRESHOLD == 2

    def test_below_threshold_no_escalation(self, xc):
        """窗口内 1 帧 → 不升级（单发失败不 @）。"""
        frames = [{"ts": "2026-11-10T08:50:00Z", "run_id": 1}]
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["should_escalate"] is False

    def test_at_threshold_escalates(self, xc):
        """窗口内 ≥2 次 → 升级（保守档阈值=2）。"""
        frames = [
            {"ts": "2026-11-10T08:10:00Z", "run_id": 1},
            {"ts": "2026-11-10T08:50:00Z", "run_id": 2},
        ]
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["should_escalate"] is True

    def test_sliding_window_excludes_expired_frames(self, xc):
        """滑窗：窗外旧帧不计入（4 旧帧仍 < 2 窗内帧 → 不升级）。"""
        frames = [
            {"ts": "2026-11-10T05:00:00Z", "run_id": 1},
            {"ts": "2026-11-10T05:30:00Z", "run_id": 2},
            {"ts": "2026-11-10T05:40:00Z", "run_id": 3},
            {"ts": "2026-11-10T05:50:00Z", "run_id": 4},
        ]
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["should_escalate"] is False
        assert result["occurrences"] == 0

    def test_boundary_frame_at_window_start_included(self, xc):
        """窗界帧（恰在 now-2h）计入滑窗（闭区间）。"""
        frames = [
            {"ts": "2026-11-10T07:00:00Z", "run_id": 1},
            {"ts": "2026-11-10T08:50:00Z", "run_id": 2},
        ]
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["should_escalate"] is True
        assert result["occurrences"] == 2

    def test_missing_ts_frames_not_counted(self, xc):
        """垃圾/缺 ts 帧不计窗（防垃圾帧虚增计数假升级）。"""
        frames = [
            {"ts": "2026-11-10T08:30:00Z", "run_id": 1},
            {"run_id": 2},
            {"ts": "garbage", "run_id": 3},
        ]
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["should_escalate"] is False

    def test_escalation_body_mentions_owner_and_carries_label(self, xc):
        """升级动作体：卡内 @ 本人（唯一通知路）＋升级标（机器队列血统，非 needs-triage）。"""
        body = xc.build_escalation_body(
            [
                {"ts": "2026-11-10T08:30:00Z", "run_id": 1},
                {"ts": "2026-11-10T08:50:00Z", "run_id": 2},
            ],
            now_iso="2026-11-10T09:00:00Z",
        )
        assert f"@{xc.XC_OWNER_LOGIN}" in body
        assert "2 小时" in body
        assert xc.XC_ESCALATION_SIGNAL in body

    def test_escalation_label_machine_queue_pedigree(self, xc):
        """升级标沿机器队列血统，永不使用 needs-triage。"""
        assert xc.XC_ESCALATION_LABEL == "rootfix-required"
        assert xc.XC_ESCALATION_LABEL != "needs-triage"

    def test_escalation_not_reapplied_when_already_escalated(self, xc):
        """已升级卡不重复升级（幂等）。"""
        frames = [
            {"ts": "2026-11-10T08:10:00Z", "run_id": 1},
            {"ts": "2026-11-10T08:50:00Z", "run_id": 2},
        ]
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=True)
        assert result["should_escalate"] is False

    def test_escalation_silent_without_body(self, xc):
        """body 缺失（检索缺正文面）→ 不盲判升级。"""
        result = xc.escalation_decision(None, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["should_escalate"] is False


# ═══════════════════════════════ 路由面 ═══════════════════════════════


class TestRouting:
    """监听面路由：workflow_run 5 源 + schedule 扫描 + 事件面守卫。"""

    def test_route_board_sync_cut_from_monitoring(self, xc):
        """互听环断路面（A1'-a，2026-11-14）：Board Sync 移出监听面，路由零承接。"""
        assert "Board Sync" not in xc.MONITORED_WORKFLOW_NAMES
        assert (
            xc.route_monitoring(
                "Board Sync", event="workflow_run", branch_context="main", pr_base=None
            )
            is None
        )
        assert sorted(xc.MONITORED_WORKFLOW_NAMES) == sorted(
            ["CI", "QA", "Quality Gate", "Droid Task Executor", "Runner Image Pin Sentinel"]
        )

    def test_route_main_ci(self, xc):
        assert (
            xc.route_monitoring("CI", event="workflow_run", branch_context="main", pr_base=None)
            == "main"
        )

    def test_route_qa_schedule_sweep(self, xc):
        """schedule 扫描面（丢弃 run/timed_out 盲区对账）也落主线承接。"""
        assert (
            xc.route_monitoring("QA", event="schedule", branch_context="main", pr_base=None)
            == "main"
        )

    def test_route_pr_requires_base_main(self, xc):
        """PR 分支但基分支非 main（非主干 PR 链）→ 不承接。"""
        assert (
            xc.route_monitoring("CI", event="workflow_run", branch_context="pr", pr_base="feat-x")
            is None
        )

    def test_route_pr_base_main(self, xc):
        assert (
            xc.route_monitoring("CI", event="workflow_run", branch_context="pr", pr_base="main")
            == "pr"
        )

    def test_route_pull_request_event(self, xc):
        """pull_request 事件面（PR 阶段红自愈未消判定入口）。"""
        assert (
            xc.route_monitoring("CI", event="pull_request", branch_context="pr", pr_base="main")
            == "pr"
        )

    def test_route_droid_task_main_only(self, xc):
        """执行器：main tip run 主线承接；PR 分支 run（盲区面）不承接
        （schedule 对账兜住）。"""
        assert (
            xc.route_monitoring(
                "Droid Task Executor", event="workflow_run", branch_context="main", pr_base=None
            )
            == "main"
        )
        assert (
            xc.route_monitoring(
                "Droid Task Executor", event="workflow_run", branch_context="pr", pr_base="feat-x"
            )
            is None
        )

    def test_route_pin_sentinel_main_only(self, xc):
        """指纹比对件（六源第 6）：main 面 workflow_run/schedule 承接；
        PR 分支 run 不承接（schedule 对账兜住）；事件面分流与既源同规。"""
        assert (
            xc.route_monitoring(
                "Runner Image Pin Sentinel",
                event="workflow_run",
                branch_context="main",
                pr_base=None,
            )
            == "main"
        )
        assert (
            xc.route_monitoring(
                "Runner Image Pin Sentinel", event="schedule", branch_context="main", pr_base=None
            )
            == "main"
        )
        assert (
            xc.route_monitoring(
                "Runner Image Pin Sentinel",
                event="workflow_run",
                branch_context="pr",
                pr_base="feat-x",
            )
            is None
        )
        # 监听面名单含第 6 源（模块与接线测试同表锚定）。
        assert "Runner Image Pin Sentinel" in xc.MONITORED_WORKFLOW_NAMES

    def test_route_unknown_workflow_rejected(self, xc):
        """监听面外的 workflow（含禁用件）一律不承接。"""
        assert (
            xc.route_monitoring(
                "Evolution Governance", event="workflow_run", branch_context="main", pr_base=None
            )
            is None
        )
        assert (
            xc.route_monitoring(
                "Some Random Workflow", event="workflow_run", branch_context="main", pr_base=None
            )
            is None
        )

    def test_route_rejects_non_main_branch_context_alias(self, xc):
        """分支上下文只认 main/pr 两类——其他（残名/平台件噪声面）拒绝。"""
        assert (
            xc.route_monitoring("CI", event="workflow_run", branch_context="main-2", pr_base=None)
            is None
        )


# ═══════════════════════════════ CLI 契约（workflow 步接线面） ═══════════════════════════════


class TestCliContract:
    """CLI：stdin 事件 JSON → Decision JSON；结构不合法 exit 1（损毁红灯暴露）。
    board-sync 同款零副作用形态；测试导入（_MODULE_NAME 别名）不触发 stdin 主流程。"""

    def test_cli_decide_roundtrip(self, xc, capsys, monkeypatch):
        payload = {
            "workflow": "CI",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 930, "conclusion": "failure"},
            "failed_job": "pytest",
            "actions": ["gh issue create", "gh issue comment"],
        }
        monkeypatch.setattr(
            "sys.stdin", type("S", (), {"read": staticmethod(lambda: json.dumps(payload))})()
        )
        exit_code = xc.main()
        out = json.loads(capsys.readouterr().out)
        assert exit_code == 0
        # CLI 输出 = decide 判定面 + event/actions 回显（判定逻辑单源在纯函数侧）。
        expected = xc.decide(payload)
        for key, value in expected.items():
            assert out[key] == value, key
        assert out["event"] == payload["event"]
        assert out["actions"] == payload["actions"]

    def test_cli_invalid_payload_rejected(self, xc, capsys, monkeypatch):
        monkeypatch.setattr("sys.stdin", type("S", (), {"read": staticmethod(lambda: "[]")})())
        exit_code = xc.main()
        out = json.loads(capsys.readouterr().out)
        assert exit_code == 1
        assert "error" in out

    def test_cli_missing_actions_field_rejected(self, xc, capsys, monkeypatch):
        """缺 actions 清单=结构损毁 → exit 1（不静默放行）。"""
        payload = {
            "workflow": "CI",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 1},
        }
        monkeypatch.setattr(
            "sys.stdin", type("S", (), {"read": staticmethod(lambda: json.dumps(payload))})()
        )
        exit_code = xc.main()
        out = json.loads(capsys.readouterr().out)
        assert exit_code == 1
        assert "error" in out


# ═══════════════════════════════ 纯函数红线（零 I/O 副作用） ═══════════════════════════════


class TestPurity:
    """模块零 I/O 副作用：决策与执行分离（board_sync_parse 同款，expectedBehavior）。"""

    def test_module_imports_are_pure(self, xc):
        """导入面只许标准库纯面：json/re/sys/datetime/typing/__future__。"""
        source = CATCHER_SCRIPT.read_text(encoding="utf-8")
        allowed = {"json", "re", "sys", "__future__", "typing", "datetime"}
        imported = set()
        for line in source.splitlines():
            stripped = line.strip()
            if stripped.startswith("import "):
                imported.add(stripped.split()[1].split(".")[0].rstrip(","))
            elif stripped.startswith("from ") and " import " in stripped:
                module = stripped.split()[1]
                if not module.startswith("."):
                    imported.add(module.split(".")[0])
        assert imported <= allowed, f"发现纯函数红线外导入: {imported - allowed}"

    def test_module_has_no_external_notification_channel(self, xc):
        """VAL-M2-004 通知路唯一：模块源码无网络/进程/子进程调用面——
        升级通知仅靠卡内 @ 文本（GitHub 站内），无其他通知端点。"""
        source = CATCHER_SCRIPT.read_text(encoding="utf-8")
        for banned in (
            "urllib",
            "requests",
            "socket",
            "subprocess",
            "urlopen",
            "http.client",
            "posthog",
        ):
            assert banned not in source, banned

    def test_decide_does_not_mutate_inputs(self, xc):
        """decide 纯度：同入参两次调用同输出，且入参结构不被改写（可重放）。"""
        import copy

        event = {
            "workflow": "CI",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 940, "conclusion": "failure"},
            "failed_job": "pytest",
            "failed_log": "##[error] exit code 1\n",
            "existing_issue": {"number": 42, "state": "open", "body": "正文<!-- xc-frames:\n-->\n"},
            "now": "2026-11-10T09:00:00Z",
        }
        snapshot = copy.deepcopy(event)
        out1 = xc.decide(event)
        out2 = xc.decide(event)
        assert out1 == out2
        assert event == snapshot


# ═══════════════ 卡指纹提取与同源匹配（schedule 对账面，VAL-M2-005/006 支撑） ═══════════════


class TestCardFingerprint:
    """卡指纹提取/重建与同源匹配：schedule 扫描对账时，开放卡 ↔ 当下观测的
    失败源靠 fingerprint 串对上；无标记卡（非承接件立的卡/legacy droid-task
    兜底卡）≠ 任何源。模式母本＝TestFingerprint／TestFramesLedger。"""

    def test_parse_card_fingerprint_extracted_from_card_body(self, xc):
        """立卡 body（build_issue_card 落位的指纹标记行）可直接提取还原。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        card = xc.build_issue_card(
            fp, run_urls=["https://example/run/1"], log="x", failed_job="pytest", failed_step=None
        )
        assert xc.parse_card_fingerprint(card["body"]) == fp["fingerprint"]

    def test_parse_card_fingerprint_survives_frame_append(self, xc):
        """指纹标记跨台账追加轮稳定（帧内不放指纹键——build_frames_block
        重序列化只保 ts/run_id，放帧内会丢）。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        card = xc.build_issue_card(fp, run_urls=[], log="", failed_job="pytest", failed_step=None)
        after = xc.append_frame(card["body"], {"ts": "2026-11-10T09:00:00Z", "run_id": 2})
        assert xc.parse_card_fingerprint(after) == fp["fingerprint"]

    def test_parse_card_fingerprint_missing_marker_means_no_fingerprint(self, xc):
        """无指纹标记（非承接件立的卡/legacy droid-task 兜底卡）→ None
        ——对账面绝不把无标记卡当作任何源的本卡（不误关不误更）。"""
        body = "## droid-task 执行失败\n\n**Task ID**: `gh-1`\n"
        assert xc.parse_card_fingerprint(body) is None

    def test_parse_card_fingerprint_garbage_tolerated(self, xc):
        """垃圾形态（空标记/纯正文垃圾）→ None（不抛异常）。"""
        assert xc.parse_card_fingerprint("<!-- xc-fingerprint:  -->\n") is None
        assert xc.parse_card_fingerprint("") is None
        assert xc.parse_card_fingerprint(123) is None  # type: ignore[arg-type]

    def test_parse_card_fingerprint_takes_first_marker(self, xc):
        """多标记取首个（立卡时落位唯一；防御未来重复落位形态）。"""
        body = "<!-- xc-fingerprint: xc|A -->\n<!-- xc-fingerprint: xc|B -->\n"
        assert xc.parse_card_fingerprint(body) == "xc|A"

    def test_fingerprint_source_match_same_source(self, xc):
        """同源指纹（workflow+job+分支+task 全等）→ True。"""
        fp = xc.build_failure_fingerprint("CI", "type-bundle", "main")
        assert xc.fingerprint_source_match(fp["fingerprint"], fp["fingerprint"]) is True

    def test_fingerprint_source_match_differs_on_job_or_branch(self, xc):
        """失败 job 或分支上下文不同 → 不同源（各建各卡的判别面）。"""
        fp_a = xc.build_failure_fingerprint("CI", "type-bundle", "main")
        fp_b = xc.build_failure_fingerprint("CI", "guards", "main")
        fp_c = xc.build_failure_fingerprint("CI", "type-bundle", "pr")
        assert xc.fingerprint_source_match(fp_a["fingerprint"], fp_b["fingerprint"]) is False
        assert xc.fingerprint_source_match(fp_a["fingerprint"], fp_c["fingerprint"]) is False

    def test_fingerprint_source_match_task_context_matters(self, xc):
        """task_id 不同的 droid-task 源不同源（Linear 二道闸语义保留在指纹面）。"""
        fp_x = xc.build_failure_fingerprint(
            "Droid Task Executor",
            "Execute droid task",
            "main",
            task_id="gh-1",
            task_kind="error-gateway",
        )
        fp_y = xc.build_failure_fingerprint(
            "Droid Task Executor",
            "Execute droid task",
            "main",
            task_id="gh-2",
            task_kind="error-gateway",
        )
        assert xc.fingerprint_source_match(fp_x["fingerprint"], fp_y["fingerprint"]) is False
        assert xc.fingerprint_source_match(fp_x["fingerprint"], fp_x["fingerprint"]) is True

    def test_fingerprint_source_match_garbage_never_matches(self, xc):
        """垃圾/空串指纹绝不匹配任何源（脏数据 fail-closed：宁可挂红卡人工看）。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        for bad in ("", None, "garbage", "xc||"):
            assert xc.fingerprint_source_match(bad, fp["fingerprint"]) is False

    def test_decide_never_closes_unowned_open_card(self, xc):
        """VAL-M2-002 归属核验：异源红源事件不得恢复关闭他人卡（decide 对
        existing 卡做指纹认源——认不上按无卡处理，恢复关闭只动归属卡）。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "schedule",
                "branch_context": "main",
                "run": {"id": 902, "conclusion": "success", "created_at": "2026-11-10T02:00:00Z"},
                "failed_job": "guards",
                # existing 卡是 CI|pytest 源的卡（本事件源=CI|guards，不同源）
                "existing_issue": {
                    "number": 42,
                    "state": "open",
                    "body": "<!-- xc-fingerprint: xc|CI|pytest|main|task=-|kind=- -->\n<!-- xc-frames:\n-->\n",
                },
            }
        )
        assert decision["action"] != "close"

    def test_decide_legacy_droidtask_card_recovered_by_title_taskid(self, xc):
        """legacy droid-task 兜底卡（无指纹标记）按「标题含执行失败短语＋
        task_id」约定认源（与旧兜底检索同源口径）——同 task 绿源可恢复关闭；
        异 task 绝不误关。"""
        run_base = {
            "id": 903,
            "conclusion": "success",
            "created_at": "2026-11-10T03:00:00Z",
        }
        legacy_card = {
            "number": 88,
            "state": "open",
            "title": "droid-task 执行失败: INFRA-1612 (linear-gateway)",
            "body": "## droid-task 执行失败\n\n**Task ID**: `INFRA-1612`\n",
        }
        same = xc.decide(
            {
                "workflow": "Droid Task Executor",
                "event": "schedule",
                "branch_context": "main",
                "run": dict(run_base),
                "failed_job": "Execute droid task",
                "task": {"task_id": "INFRA-1612", "kind": "linear-gateway"},
                "existing_issue": legacy_card,
            }
        )
        assert same["action"] == "close"
        other = xc.decide(
            {
                "workflow": "Droid Task Executor",
                "event": "schedule",
                "branch_context": "main",
                "run": dict(run_base),
                "failed_job": "Execute droid task",
                "task": {"task_id": "INFRA-9999", "kind": "linear-gateway"},
                "existing_issue": dict(legacy_card),
            }
        )
        assert other["action"] != "close"

    def test_decide_same_source_recovery_still_closes(self, xc):
        """归属核验不破坏既有恢复面：同源指纹卡＋绿源 → 照常评论+关闭。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "schedule",
                "branch_context": "main",
                "run": {"id": 904, "conclusion": "success", "created_at": "2026-11-10T04:00:00Z"},
                "failed_job": "pytest",
                "existing_issue": {
                    "number": 43,
                    "state": "open",
                    "body": "<!-- xc-fingerprint: xc|CI|pytest|main|task=-|kind=- -->\n<!-- xc-frames:\n-->\n",
                },
            }
        )
        assert decision["action"] == "close"


# ═══════════════ 承接 workflow 接线契约（VAL-M2-005 / VAL-M2-007） ═══════════════

CATCHER_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "exception-catcher.yml"
DROID_TASK_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"
# VAL-M2-006 判定口径红线基线＝两文件 blob id 锚定（严格零 diff，无白名单例外）。
# ① 基线出处：刀2-MQ-A（#709）S1 judge 改面（scripts/quality_gate_judge.py 异常
#    映射补全）＝该工单验收线明令的施工交付，红线「判定口径两文件对施工基线严格
#    零 diff」按设计意图在新基线上复核；blob id 取自 PR #710 head（e677e1a）两文件
#    树条目（git rev-parse <sha>:<path> 实值）。
# ② 选用 blob id 而非 commit 锚：PR head squash 合入后成 orphan，commit 锚不可持续
#    解引（PR #653 先例实证，旧锚 5a6228d 已在实际 checkout 上报 bad revision）；
#    blob id 对浅 checkout 恒可解引（git rev-parse HEAD:<path> 不依赖 commit 祖先）。
# ③ 裁决链：orchestrator 2026-11-16 裁定（刀2-MQ-A 交付后补授权单修 pin 基线，
#    连带本测试件进补单 #711 边界）。
# ④ doc-lane F3（2026-11-20）重锚：judge 单发快照→有界终局采样＋lane peer 分叉
#    （mission 施工面 B，QG_RESULT 三出口/NOT_READY 词汇/infra 分类前缀全保留，
#    board-sync 重跑腿消费面零变化）；blob id 取自 feat/doclane-qg-terminal
#    head（3dbfd18）树条目实值。判定口径消费面（check_zero_red 签名/哨兵
#    not_ready 标记/triage 判空语义）逐一核验未变。
# ⑤ doc-lane f6b（2026-11-22）重锚：lane 探测整行恒等→前缀匹配（LANE_MARKER_RE，
#    容忍判定器 --pr 输出行尾 pr=N 附加字段，E2E 实证失配缺陷）；判定口径
#    （三出口/NOT_READY 词汇/infra 分类/fail-safe 回 full 语义）逐一核验未变；
#    blob id 取自 feat/doclane-fix-judge-lane-probe head（3e524f8）树条目实值。
ZERO_RED_BLOB = "e65e680bb92fa5ff2f966e591bcbbd67aad697f8"  # scripts/check_zero_red.sh
JUDGE_BLOB = "a70070eeb88a5367edb7b03fbc4b6a5732291071"  # scripts/quality_gate_judge.py
# 五源：2026-11-12 D5 扩容加入 Runner Image Pin Sentinel 指纹比对件（其自身
# 失败不另设看护 workflow，统一进承接件既有点位）；2026-11-14 判定器修复
# A1'-a 互听环断路面移出 Board Sync（Board Sync 通配唤醒监听本件，本件再监听
# 它即成 EC↔BS 双向环）。
MONITORED_FIVE = ["CI", "QA", "Quality Gate", "Droid Task Executor", "Runner Image Pin Sentinel"]

# 并轨红线（VAL-M2-009）：旧 Failure fallback 腿退役后，droid-task.yml 仓内
# 不得残留任何自立卡路径（gh issue create 立卡 / 旧「droid-task 执行失败」
# 独立检索）——唯一立卡事实源＝统一承接件。
LEGACY_PHRASE = "droid-task 执行失败"


def _load_droid_task_workflow() -> dict:
    """加载 droid-task.yml（退役施工红阶段：薄壳拦截告警未落位前给出指引）。"""
    if not DROID_TASK_WORKFLOW.exists():
        raise AssertionError(".github/workflows/droid-task.yml 缺席（仓结构异常）")
    return yaml.safe_load(DROID_TASK_WORKFLOW.read_text(encoding="utf-8"))


def _droid_task_fallback_steps(wf: dict) -> list[dict]:
    """droid-task.yml execute job 的 failure 兜底面步骤（按名字面过滤）。

    退役薄壳契约锚：并轨后该面只允许一个步骤（薄壳拦截告警），由
    TestDroidTaskMerge.test_retired_fallback_is_thin_shell_single_step 锁定
    数量与形态；多于此数＝并轨退化（并行立卡路径复活）。
    """
    execute = wf["jobs"]["execute"]
    return [
        s
        for s in execute.get("steps", [])
        if "failure" in (s.get("name") or "").lower() or "fallback" in (s.get("name") or "").lower()
    ]


def _task_ctx_extractor_blob() -> str:
    """承接 workflow 采集步脚本全文（task 上下文提取正则契约锚面）。"""
    wf = _load_catcher_workflow()
    collect = next(
        s for s in wf["jobs"]["catch"]["steps"] if "Collect events" in (s.get("name") or "")
    )
    return collect["run"]


def _write_side_blob() -> str:
    """承接 workflow 写步（Decide & execute）脚本全文（双闸/标签自建契约锚面）。"""
    wf = _load_catcher_workflow()
    write = next(
        s for s in wf["jobs"]["catch"]["steps"] if "Decide & execute" in (s.get("name") or "")
    )
    return write["run"]


# ═══════════ 并轨与标签（VAL-M2-009 / VAL-M2-010，m2 收口刀） ═══════════


class TestDroidTaskMerge:
    """droid-task 失败承接并轨：统一承接件为单一事实源——旧「Failure fallback
    (create Issue)」腿退役为薄壳拦截告警（不建卡），仓内不存在第二条自立卡
    路径；task_id/kind 上下文与 Linear 二道闸语义保留在承接件指纹/卡内容。"""

    def test_retired_fallback_is_thin_shell_single_step(self):
        """旧兜底腿退役为单一薄壳步骤：if 钉 failure 兜底位（保留护栏位形），
        不含任何 gh issue create／旧独立检索路径——立卡事实源唯一。"""
        wf = _load_droid_task_workflow()
        fallbacks = _droid_task_fallback_steps(wf)
        assert len(fallbacks) == 1, (
            f"并轨红线：failure 兜底面必须且只允许一个薄壳步骤（现有 "
            f"{len(fallbacks)} 个——多步＝并行立卡路径复活），步骤名单："
            f"{[s.get('name') for s in fallbacks]}"
        )
        shell = fallbacks[0]
        # 位置语义保留不放宽：钉在原兜底位（failure() ∧ execute 步失败）。
        assert shell.get("if") == "failure() && steps.execute.outcome == 'failure'", (
            f"薄壳步必须钉在原兜底位（failure() ∧ execute 步失败），got: {shell.get('if')!r}"
        )
        assert "Unified failure catcher" in (shell.get("name") or ""), (
            "薄壳步名必须指明承接件去向（Unified failure catcher）"
        )
        script = shell.get("run") or ""
        assert "gh issue create" not in script, (
            "薄壳步不得自立卡（gh issue create 是旧腿立卡路径）——失败承接"
            "事实源唯一在统一承接件（exception-catcher.yml）"
        )
        assert "::notice::" in script and "Exception Catcher" in script, (
            "薄壳步只做拦截告警（::notice:: 指向 Exception Catcher），不落任何写动作"
        )

    def test_no_parallel_ticketing_path_in_droid_task(self):
        """执行器立卡面扫描：failure 兜底腿（薄壳步）＋ gates 残面（P8-M4 死
        代码，删除待裁定）外不残留任何自立卡路径（gh issue create / 旧短语
        独立检索）——并轨后单一事实源（exception-catcher.yml）。"""
        wf = _load_droid_task_workflow()
        text = DROID_TASK_WORKFLOW.read_text(encoding="utf-8")
        # 执行器立卡面＝薄壳步（全文件唯一 gh issue create 面已由上一测试锁定）
        shell = _droid_task_fallback_steps(wf)[0]
        assert "gh issue create" not in (shell.get("run") or "")
        assert "gh issue list" not in (shell.get("run") or ""), (
            "薄壳步残留旧独立检索（幂等检索面唯一在承接件）"
        )
        assert "gh issue comment" not in (shell.get("run") or ""), (
            "薄壳步残留旧频控评论面（追帧/评论面唯一在承接件台账）"
        )
        create_by_re = re.compile(r"gh\s+api[^\n]*issues[^\n]*-X\s+POST|issues[^\n]*-f\s+title=")
        assert not create_by_re.search(text), (
            "droid-task.yml 残留经 gh api 的建卡路径（绕道立卡＝双轨）"
        )

    def test_double_gate_adopts_legacy_cards_by_title_taskid(self):
        """收口二选一（Orchestrator note，与主线退役决策一致）：存量 legacy
        兜底卡并入统一台账面的机制在写面双闸②——统一指纹检索零命中 ∧ 本源
        带 task 上下文 → search_title_task_id（与旧兜底幂等检索同短语同源，
        in:title is:open）检索存量卡，标题含「执行失败短语: <task_id>」且无指纹
        标记 → 认领（盖指纹标记＋追帧），不双卡。"""
        blob = _write_side_blob()
        assert "search_title_task_id" in blob, (
            "写面双闸必须接 legacy 标题检索函数（search_title_task_id）——"
            "存量兜底卡并入统一台账面的检索面"
        )
        assert "LEGACY_DROID_TASK_PHRASE_PREFIX" in blob, (
            "legacy 认源标题短语须与模块常量同源（禁止 workflow 侧独立拼串——INFRA-913）"
        )

    def test_search_title_task_id_module_shape(self, xc):
        """search_title_task_id 单源形态：与旧兜底检索同短语（执行失败短语＋
        task_id）＋状态限定 is:open 限定词（裸 ` open` 词在 --search 语境是
        文本关键词而非状态限定词——m2 scrutiny 实弹丢 OPEN 卡教训）；空
        task_id 拒绝（无锚不成检索）。"""
        query = xc.search_title_task_id("INFRA-1615")
        assert query == f'"{LEGACY_PHRASE}: INFRA-1615" in:title is:open'
        assert "is:open" in query and "in:title" in query
        assert not re.search(r"(?<!:)\bopen\b", query), "裸 open 词残留（非状态限定词面）"
        with pytest.raises(ValueError):
            xc.search_title_task_id("   ")

    def test_catcher_never_closes_other_task_legacy_card(self, xc):
        """误关拦截回归：legacy 标题认源面 task_id 不符绝不关闭（异 task 异源
        ——Linear 二道闸语义在认源面同构保留）。"""
        legacy_card = {
            "number": 77,
            "state": "open",
            "title": f"{LEGACY_PHRASE}: INFRA-1000 (github-frontdoor)",
            "body": "## droid-task 执行失败\n\n**Task ID**: `INFRA-1000`\n",
        }
        decision = xc.decide(
            {
                "workflow": "Droid Task Executor",
                "event": "schedule",
                "branch_context": "main",
                "run": {"id": 950, "conclusion": "success", "created_at": "2026-11-10T06:00:00Z"},
                "failed_job": "Execute droid task",
                "task": {"task_id": "INFRA-2000", "kind": "github-frontdoor"},
                "existing_issue": legacy_card,
            }
        )
        assert decision["action"] != "close"


class TestLabelCompliance:
    """标签体系合规（VAL-M2-010）：承接件标签全沿机器队列血统；缺失标签由
    承接件运行时自建（ensure-label 面）；卡文与评论全中文；needs-triage 永不
    出现（契约红线，与 test_droid_task_executor 双仓锁定）。"""

    def test_decide_labels_are_machine_queue_pedigree(self, xc):
        """decide 产出的标签集＝机器队列血统（automation＋infra-failed/self-heal），
        绝不含 needs-triage；立卡 Decision 自带检索串（双闸面）。"""
        event = {
            "workflow": "CI",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 960, "conclusion": "failure"},
            "failed_job": "pytest",
        }
        decision = xc.decide(event)
        assert decision["action"] == "create"
        labels = decision["labels"]
        assert "automation" in labels
        assert "infra-failed" in labels
        assert xc.NEEDS_TRIAGE_LABEL not in labels
        assert (
            xc.build_search_query(xc.build_failure_fingerprint("CI", "pytest", "main"))
            == decision["search_query"]
        )

    def test_missing_labels_runtime_ensure_facet_in_workflow(self):
        """缺失标签（rootfix-required/infra-failed 等）运行时自建：承接 workflow
        写面有 ensure-label 面（gh label create；already-exists 容忍）。"""
        write_blob = _write_side_blob()
        # 机制形态=decide&execute 步 python 列表形 ["gh", "label", "create", ...]
        assert '"gh", "label", "create"' in write_blob, (
            "承接 workflow 写步必须有标签运行时自建面（gh label create 调用面）"
        )
        assert "already exists" in write_blob, "已存在标签的容忍面（幂等自建）"

    def test_prebuilt_missing_labels_declared_on_repo(self):
        """施工预建面：缺失机器队列标在仓预建清单中声明
        （docs/infrastructure/labels.md——setup-labels.yml reusable 播种面）
        ——运行时自建之外的确定性预建机制。"""
        labels_doc = (REPO_ROOT / "docs" / "infrastructure" / "labels.md").read_text(
            encoding="utf-8"
        )
        for lineage in ("automation", "self-heal", "infra-failed", "rootfix-required"):
            assert f"`{lineage}`" in labels_doc, f"预建清单缺机器队列标：{lineage}"
        assert "setup-labels" in labels_doc, "预建清单须指明播种机制（setup-labels reusable）"

    def test_card_content_is_chinese(self, xc):
        """卡文与评论全中文（仓规）：立卡正文含中文段名；恢复/升级评论中文。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        card = xc.build_issue_card(
            fp,
            run_urls=["https://example/runs/1"],
            log="boom\n",
            failed_job="pytest",
            failed_step=None,
        )
        for frag in ("失败", "成因初判", "Run 链"):
            assert frag in card["body"], frag
        recovery = xc.recovery_decision(
            {"number": 1, "state": "open"}, source_conclusion="success", last_run_id=1
        )
        assert "恢复" in recovery["comment_body"]
        escalation = xc.build_escalation_body(
            [
                {"ts": "2026-11-10T08:50:00Z", "run_id": 1},
                {"ts": "2026-11-10T08:55:00Z", "run_id": 2},
            ],
            now_iso="2026-11-10T09:00:00Z",
        )
        assert "升级触发" in escalation

    def test_needs_triage_never_in_write_facet(self):
        """needs-triage 契约双仓锁定：承接件全文件与 droid-task 兜底薄壳写面
        零出现（人工分诊队列污染红线；P8-M4 死代码区的残留提及在被挡死分支
        内、无写面——删除待另一裁定，不在本并轨面）。"""
        catcher_text = CATCHER_WORKFLOW.read_text(encoding="utf-8")
        assert "needs-triage" not in catcher_text, (
            "exception-catcher.yml 出现 needs-triage——承接写面红线"
        )
        shell_run = _droid_task_fallback_steps(_load_droid_task_workflow())[0].get("run") or ""
        assert "needs-triage" not in shell_run, "droid-task 兜底薄壳步出现 needs-triage——写面红线"


def _load_catcher_workflow() -> dict:
    """加载 exception-catcher.yml（实现缺席时给红阶段指引）。"""
    if not CATCHER_WORKFLOW.exists():
        raise AssertionError(
            ".github/workflows/exception-catcher.yml 未实现（TDD 红阶段预期失败；实现后本套件须全绿）"
        )
    return yaml.safe_load(CATCHER_WORKFLOW.read_text(encoding="utf-8"))


def _on_block(wf: dict) -> dict:
    """on: 触发面（PyYAML 把裸 `on` 解析成布尔 True 键——board-sync 同款兼容）。"""
    return wf[True] if True in wf else wf.get("on")


class TestWorkflowWiring:
    """承接 workflow 接线契约：触发面/runs-on/权限/滚出门/零 checkout/无吞错。"""

    def test_workflow_triggers_five_sources_completed(self):
        """workflow_run 触发面＝五源 completed（INFRA-212：无 check_run 触发器；
        D5 扩容＋Runner Image Pin Sentinel；A1'-a 断路面移出 Board Sync）。"""
        wf = _load_catcher_workflow()
        wr = _on_block(wf)["workflow_run"]
        assert sorted(wr["workflows"]) == sorted(MONITORED_FIVE)
        assert "Board Sync" not in wr["workflows"]
        assert wr["types"] == ["completed"]

    def test_workflow_triggers_match_module_monitored_names(self, xc):
        """触发面与模块路由面同表（断路面两处同步移除，防单侧回潮）。"""
        wf = _load_catcher_workflow()
        wr = _on_block(wf)["workflow_run"]
        assert set(wr["workflows"]) == set(xc.MONITORED_WORKFLOW_NAMES)

    def test_workflow_has_schedule_and_dispatch(self):
        """schedule 扫描兜底（盲区①丢弃 run/②timed_out/③恢复审计）＋dispatch
        手动补跑口（board-sync-tick cancelled-hole 同款补洞形态）。"""
        wf = _load_catcher_workflow()
        on_block = _on_block(wf)
        assert on_block["schedule"]
        assert on_block["workflow_dispatch"]
        blob = json.dumps(wf, ensure_ascii=False)
        assert "Droid Task Executor" in blob  # 对账面含执行器扫描（丢弃 run 盲区）

    def test_no_check_run_trigger(self):
        """INFRA-212：check_run 事件不投递第三方 workflow——触发面绝无 check_run。"""
        wf = _load_catcher_workflow()
        assert "check_run" not in _on_block(wf)

    def test_runs_on_copies_board_sync_pve(self):
        """runs-on 照抄 board-sync 现行 pve 写法（[pve-linux]；不自创标签）。"""
        wf = _load_catcher_workflow()
        bs = yaml.safe_load(
            (REPO_ROOT / ".github" / "workflows" / "board-sync.yml").read_text(encoding="utf-8")
        )
        board_sync_runs_on = next(iter(bs["jobs"].values()))["runs-on"]
        for job in wf["jobs"].values():
            assert job["runs-on"] == board_sync_runs_on == ["pve-linux"]

    def test_top_level_permissions_read_only(self):
        """顶层权限只读（INFRA-688 基线：GITHUB_TOKEN 恒只读）。"""
        wf = _load_catcher_workflow()
        assert wf["permissions"] == {"contents": "read"}

    def test_job_permissions_minimal_write(self):
        """job 级权限＝issues:write + actions:read（+contents:read 拉脚本）；
        无 pull-requests:write 越权面。"""
        wf = _load_catcher_workflow()
        perms = wf["jobs"]["catch"]["permissions"]
        assert perms["issues"] == "write"
        assert perms["actions"] == "read"
        assert perms["contents"] == "read"
        assert "pull-requests" not in perms
        assert "checks" not in perms

    def test_write_side_uses_dispatch_token(self):
        """写面凭证=DISPATCH_TOKEN（既有 secret 单源零回退；GITHUB_TOKEN 恒只读）。"""
        wf = _load_catcher_workflow()
        blob = json.dumps(wf["jobs"]["catch"], ensure_ascii=False)
        assert "DISPATCH_TOKEN" in blob
        assert "MERGE_TOKEN" not in blob and "BOARD_TOKEN" not in blob

    def test_kill_switch_default_off(self):
        """vars kill-switch 总闸默认关：未设/空 ≠ enabled → job skip
        （fail-closed 安全默认，BOARD_SYNC_ENABLED 同形制）。"""
        wf = _load_catcher_workflow()
        gate_expr = str(wf["jobs"]["catch"]["if"])
        assert "(vars.XC_KILL_SWITCH || '') == 'enabled'" in gate_expr

    def test_labels_never_need_triage(self):
        """needs-triage 永不自动打（契约红线，test_droid_task_executor 同款）：
        workflow 写面不产出 needs-triage 标签；标签集全部机器队列血统。"""
        wf = _load_catcher_workflow()
        blob = json.dumps(wf["jobs"]["catch"], ensure_ascii=False)
        assert "needs-triage" not in blob
        for lineage in ("automation", "infra-failed", "self-heal", "rootfix-required"):
            assert lineage in blob

    def test_kill_switch_double_guard_in_step(self):
        """kill-switch 步内双保险（job if 已拦，变量 run 间隙被翻转的兜底）。"""
        wf = _load_catcher_workflow()
        guard = next(s for s in wf["jobs"]["catch"]["steps"] if s.get("id") == "guard")
        script = guard["run"]
        assert "KILL_SWITCH" in script
        assert "XC_MODE=skip" in script

    def test_dry_run_modes_present(self):
        """先观察后动手：dry-run 三态（auto=前 N 次 observe／true 锁 observe／
        false 锁 live）＋ observe 面 [dry-run] 只打印不写 API。"""
        wf = _load_catcher_workflow()
        blob = json.dumps(wf["jobs"]["catch"], ensure_ascii=False)
        assert "XC_DRY_RUN" in blob
        assert "[dry-run]" in blob  # observe 输出注明模式（patterns.md 反模式）
        guard = next(s for s in wf["jobs"]["catch"]["steps"] if s.get("id") == "guard")
        assert "observe" in guard["run"] and "live" in guard["run"]

    def test_zero_checkout_with_ast_integrity_check(self):
        """监听器零 checkout：无 actions/checkout 步；决策脚本走默认分支同源
        单文件拉取＋ast 完整性校验（board-sync 模式，防 merge-ref 自判）。"""
        wf = _load_catcher_workflow()
        for job in wf["jobs"].values():
            for step in job.get("steps", []):
                uses = step.get("uses", "")
                assert "actions/checkout" not in uses
        fetch = next(
            s
            for s in wf["jobs"]["catch"]["steps"]
            if "Fetch decision script" in (s.get("name") or "")
        )
        script = fetch["run"]
        assert "ast.parse" in script
        assert "contents/scripts/exception_catcher.py" in script
        assert "default_branch" in json.dumps(fetch.get("env", {}))

    def test_schedule_sweep_covers_dropped_and_timed_out(self):
        """对账面三类盲区采集：丢弃 run（非 completed 超龄）、timed_out/failure
        红 run、开放卡恢复审计（代码面锚：三段语义齐在采集步）。"""
        wf = _load_catcher_workflow()
        collect = next(
            s for s in wf["jobs"]["catch"]["steps"] if "Collect events" in (s.get("name") or "")
        )
        script = collect["run"]
        assert "timed_out" in script
        assert "completed" in script  # 丢弃判=非 completed 超龄
        assert "OPEN_CARDS_FILE" in script  # 恢复审计卡清单供给（B1c 文件键形态）
        assert "STALE_CUTOFF" in script  # 丢弃超龄判

    def test_task_ctx_extraction_covers_executor_env_dump_keys(self):
        """task 上下文采集面覆盖执行器日志两代键名（实弹双面）：Validate 步
        转储键 TASK_ID/KIND ＋ Execute droid 步转储键 P_TASK_ID/P_KIND——
        缺任一代键名正则＝执行步失败面丢 task 上下文（指纹退化 None）。"""
        script = _task_ctx_extractor_blob()
        for key in ("TASK_ID", "KIND", "P_TASK_ID", "P_KIND"):
            assert key in script, (
                f"采集面缺 {key} 键名（执行器日志 env 转储键族不齐——task 上下文丢失面）"
            )

    def test_task_ctx_regex_anchored_to_env_dump_shape(self):
        """提取正则锚定 gh log 行形态（ISO 时间戳前缀＋键冒号空格＋非空值捕获
        组），且两代键名齐备：Validate 步转储（裸键）与 Execute droid 步转储
        （P_ 前缀键）。实弹教训（run 42757958102）：job_log_slice 后的行是
        「时间戳 + 两空格 + KEY: value」，裸 ^\\s+ 锚被时间戳挡住采不到——
        契约测试以真实 gh 日志形态回放锁定（test_task_ctx_extraction_live_shape）。"""
        script = _task_ctx_extractor_blob()
        prefixed_tid = re.compile(r"\(\?:P_\)\?TASK_ID: \(\\S\+\)")
        prefixed_kind = re.compile(r"\(\?:P_\)\?KIND: \(\\S\+\)")
        timestamp_anchor = re.compile(r"\[\\d:\.\]\+Z\\s\+")
        # 两代键族经 (?:P_)? 可选前缀合并为单正则（裸键 Validate 面＋P_ 前缀键
        # Execute 面同一捕获面）；时间戳锚实弹教训见 live_shape 回放测试。
        assert prefixed_tid.search(script) and prefixed_kind.search(script), (
            "采集正则须用 (?:P_)? 可选前缀合并形态覆盖两代键族（TASK_ID/P_TASK_ID、KIND/P_KIND）"
        )
        assert timestamp_anchor.search(script), (
            "正则须锚定 gh log 行时间戳前缀（[\\d:.]+Z\\s+——裸 ^\\s+ 锚实弹采不到）"
        )

    def test_task_ctx_extraction_live_shape(self):
        """真实 gh 日志形态回放（run 42757958102 失败面样本）：时间戳前缀＋
        裸键转储（TASK_ID: INFRA-1615 / KIND: linear-gateway）必须被采集正则
        命中；Execute 步 P_ 前缀键形态同构可采。"""
        real_validate_line = (
            "Execute droid task\tValidate payload\t"
            "2026-11-10T04:46:32.5508117Z   TASK_ID: INFRA-1615"
        )
        real_kind_line = (
            "Execute droid task\tValidate payload\t"
            "2026-11-10T04:46:32.5508117Z   KIND: linear-gateway"
        )
        execute_step_line = (
            "Execute droid task\tExecute droid\t2026-11-10T04:47:10.0000000Z   P_TASK_ID: gh-100-1"
        )
        anchor = re.compile(r"[\d:.]+Z\s+(?:P_)?TASK_ID: (\S+)", re.MULTILINE)
        kind_anchor = re.compile(r"[\d:.]+Z\s+(?:P_)?KIND: (\S+)", re.MULTILINE)
        tid = anchor.search(real_validate_line + "\n" + execute_step_line)
        kind = kind_anchor.search(real_kind_line)
        assert tid and tid.group(1) == "INFRA-1615", "裸键转储行必须被时间戳锚命中"
        assert kind and kind.group(1) == "linear-gateway"
        tid2 = anchor.search(execute_step_line)
        assert tid2 and tid2.group(1) == "gh-100-1", "P_ 前缀键转储行必须被同一锚命中"

    def test_recovery_audit_uses_branch_segment_not_job_segment(self):
        """恢复审计指纹分段解析：branch_context 段（序 3，0 起）判主线卡——
        段序=xc|workflow|failed_job|branch_context|task|kind。用 failed_job
        段（序 2）比对 main＝索引错位缺陷（主线卡恢复审计永不命中）。"""
        script = _task_ctx_extractor_blob()
        assert "parts[3]" in script, (
            "恢复审计未用 branch_context 段（parts[3]）——指纹段序错位会使主线卡永不审计"
        )
        assert "audit_branch = parts[3]" in script, (
            "审计分支段须显式命名（audit_branch）——防段序漂移回归"
        )

    def test_recovery_audit_reconstructs_task_context_from_card_fingerprint(self):
        """live 轮缺陷③（2026-11-11，实弹卡 #622 永不自愈 + 幽灵卡 #626）：
        恢复审计重建观测事件必须携带卡面指纹的 task/kind 段——缺 task 上下文
        时 decide() 按 task=- 重建指纹，归属核验（全等比对）对带任务卡永不
        命中（持卡无法自动关卡）＋幽灵指纹（task=-）与真实源错配。"""
        script = _task_ctx_extractor_blob()
        assert 'removeprefix("task=")' in script and 'removeprefix("kind=")' in script, (
            "审计面未从卡面指纹反解 task/kind 段——持卡归属核验将按 task=- 重建指纹永不命中"
        )
        assert '"task": (' in script, (
            "审计事件缺 task 上下文供给——decide() 归属核验面退化为 task=- 幽灵指纹"
        )

    def test_recovery_audit_green_candidates_main_branch_only(self):
        """审计绿判候选收紧（live 轮缺陷③绿判面）：主线卡的恢复绿源必须取
        默认分支上的最新同 workflow 实例——PR 分支 run（headBranch≠main）不
        构成主线源实例（#626 案：拿 PR 面 success run 误判主线恢复＋结论错配）。"""
        script = _task_ctx_extractor_blob()
        # 审计段在 headBranch==default_ref 过滤之后构造绿判候选（锚：过滤谓词
        # 与 default_ref 在同一脚本且先于 audit_ev 构造出现）。MERGE-F-19 后
        # 过滤面上移进 per-wf 预聚合（_wf_axes 构建谓词），二分消费在卡循环——
        # 语义锚改为「预聚合谓词先于 audit_ev」。
        assert script.index('(_r.get("headBranch") or "") == default_ref') < script.index(
            "audit_ev = {"
        ), "审计绿判候选未按主线分支过滤——PR 面 success run 会被误用作主线恢复源"

    def test_wf_axes_container_mutability_parity(self):
        """BLK-1 parity 探针（scrutiny r1）：F-19 预聚合轴容器必须是可变
        list-of-lists。setdefault 默认值若是 tuple `([], [])`，append 腿
        （tuple 内 list 仍可变）不炸，炸在排序回写 `_axes[0] = …` 的 tuple
        项赋值 TypeError——≥1 完成主 run 的任何轮次炸整个 schedule 对账腿。
        探针按「提取体含被测符号」纪律先自证提取面（防多 heredoc 非唯一
        marker 命错提取体），再以字节面锁定容器形态＋同输入行为回放（改前
        形态必炸）。"""
        script = _task_ctx_extractor_blob()
        # 提取体自证：探针命中的必须是 F-19 预聚合所在 heredoc（含 _wf_axes）
        assert "_wf_axes" in script, (
            "提取体未含 _wf_axes——探针命错 heredoc（多 heredoc 非唯一 marker 陷阱），"
            "下方断言不构成证据"
        )

        # 字节面：setdefault 默认值必须为 list-of-lists（tuple 形态禁绝）
        assert '_wf_axes.setdefault(_r["_wf"], [[], []])' in script, (
            "F-19 预聚合轴容器默认值须为 [[], []]（可变）——([], []) tuple 形态"
            "在排序回写段 TypeError（BLK-1）"
        )

        # 行为面：改前形态（tuple 轴容器）必须炸——同输入回放锁死回归方向。
        # 炸点不在 append（tuple 内 list 仍可变），在排序回写 `_axes[0] = …`
        # 的 tuple 项赋值（TypeError: 'tuple' object does not support item
        # assignment）——与生产两段结构逐字同形。
        def preagg(named: list[dict], default: object) -> dict:
            axes: dict = {}
            for r in named:
                a = axes.setdefault(r["wf"], default)
                a[0].append(r["ts"])
                a[1].append(r)
            for a in axes.values():
                order = sorted(range(len(a[0])), key=lambda i: a[0][i])
                a[0] = [a[0][i] for i in order]
                a[1] = [a[1][i] for i in order]
            return axes

        def run_probe(default):
            return preagg([{"wf": "CI", "ts": "t1"}, {"wf": "CI", "ts": "t2"}], default)

        ok = run_probe([[], []])  # 修复形态：正常建轴排序
        assert ok["CI"][0] == ["t1", "t2"]
        with pytest.raises(TypeError):
            run_probe(([], []))  # 改前形态：排序回写项赋值 TypeError

    def test_recovery_audit_event_decide_reaches_same_source_card(self):
        """端到端：审计事件（按卡面指纹反解 task/kind）→ decide() 重建指纹与
        卡面指纹标记全等 → 持卡可被自己的恢复审计认源（#622 自愈面）。"""
        card_fp = "xc|Droid Task Executor|Execute droid task|main|task=xc-livefire-red-01|kind=github-frontdoor"
        parts = card_fp.split("|")

        def seg(v: str) -> str | None:
            return v if v not in ("-", "") else None

        audit_task = seg(parts[4].removeprefix("task="))
        audit_kind = seg(parts[5].removeprefix("kind="))
        task_ctx = {"task_id": audit_task, "kind": audit_kind or ""} if audit_task else None
        from scripts import exception_catcher as xc_mod

        rebuilt = xc_mod.build_failure_fingerprint(
            parts[1],
            parts[2],
            parts[3],
            task_id=task_ctx.get("task_id") if task_ctx else None,
            task_kind=task_ctx.get("kind") if task_ctx else None,
        )["fingerprint"]
        assert rebuilt == card_fp, "审计面重建指纹必须与卡面指纹标记逐字符全等（归属核验单源）"
        assert xc_mod.fingerprint_source_match(card_fp, rebuilt)
        # None 段形态（幽灵面修复后不再产生，但反解契约须保 None→task=- 一致）
        none_fp = "xc|CI|ci-ok|main|task=-|kind=-"
        np = none_fp.split("|")
        assert seg(np[4].removeprefix("task=")) is None
        rebuilt_none = xc_mod.build_failure_fingerprint(np[1], np[2], np[3])["fingerprint"]
        assert rebuilt_none == none_fp

    def test_sweep_red_face_liveness_guard_recent_instance_wins(self):
        """live 轮缺陷④（2026-11-11，#630/#631/#632 振荡实证）：对账红面必须
        带「最新实例现态」守卫——源已有比旧红更新的主线实例时，旧红失败面
        不再立卡/追帧（否则恢复审计关卡→红面重立，30 分钟一张循环）。
        锚面：wf_latest 活跃性表先于红面 best 收集构造，且 `is not r` 守卫
        在旧红进闸前拦截。"""
        script = _task_ctx_extractor_blob()
        assert "wf_latest" in script, "红面缺活跃性守卫表（wf_latest）——关卡后旧红重立振荡面"
        assert script.index("wf_latest = {}") < script.index("best = {}"), (
            "活跃性守卫表必须先于红面 best 收集构造（旧红进闸前可判现态）"
        )
        assert "wf_latest.get(wf) is not r" in script, (
            "旧红必须按最新实例同一性（is not r）被拦截——守卫缺失＝关卡后重立振荡"
        )

    def test_double_gate_silent_on_unchanged_signal_set(self):
        """双闸①写面 signal-set 静默 ride-along（live 轮 #629 空编辑实证）：
        双闸改写体消费 frames_next_action 的静默信号（None→action=none 不产
        gh 写动作）——防同 run 重放零 diff body 空编辑。"""
        script = _write_side_blob()
        assert "frame_action, new_body = xc.frames_next_action" in script, (
            "双闸改写体未接静默信号（仅弃帧取 body）——重放面会零 diff 空编辑"
        )
        assert "if frame_action is None:" in script, (
            "双闸缺静默分支（action=none）——零 diff 编辑写面未收口"
        )

    def test_no_silent_death_paths(self):
        """VAL-M2-007 无静默死路径：任何步无 continue-on-error 配置值；
        承接主链（fetch/collect/decide 步）无条件跳过语义（除 skip 模式显式早退）。"""
        wf = _load_catcher_workflow()
        for job in wf["jobs"].values():
            assert "continue-on-error" not in (job or {})
            for step in job.get("steps", []):
                assert "continue-on-error" not in (step or {})
        blob = json.dumps(wf["jobs"]["catch"], ensure_ascii=False)
        assert "exit 1" in blob  # 承接失败显式红腿（fetch 损坏/gh 写失败）

    def test_concurrency_serializes(self):
        """并发组：workflow_run 面按上游 run id 串行（防重放双写）＋不取消
        （排队不砍，幂等回写）。"""
        wf = _load_catcher_workflow()
        conc = wf["concurrency"]
        assert "workflow_run.id" in conc["group"] or "github.event.workflow_run.id" in conc["group"]
        assert conc["cancel-in-progress"] is False


class TestRedlineUntouched:
    """VAL-M2-006 判定口径红线：两文件对施工基线严格零 diff（无白名单例外）。"""

    def test_zero_red_and_judge_zero_diff(self):
        """判定口径两文件对基线严格零 diff：HEAD 树条目 blob id 与锚定常量
        相等判定（blob 相等 ⇔ 内容零 diff，与旧 `git diff <base> -- <两文件>`
        空输出判据同语义；blob id 对浅 checkout 恒可解引）。"""
        zero_red_head = subprocess.run(
            ["git", "rev-parse", "HEAD:scripts/check_zero_red.sh"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        judge_head = subprocess.run(
            ["git", "rev-parse", "HEAD:scripts/quality_gate_judge.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        assert zero_red_head.returncode == 0, zero_red_head.stderr
        assert judge_head.returncode == 0, judge_head.stderr
        assert zero_red_head.stdout.strip() == ZERO_RED_BLOB, (
            f"scripts/check_zero_red.sh 偏离红线基线：{zero_red_head.stdout.strip()}"
        )
        assert judge_head.stdout.strip() == JUDGE_BLOB, (
            f"scripts/quality_gate_judge.py 偏离红线基线：{judge_head.stdout.strip()}"
        )


# ═══════════ 升级机制生产接线回归（scrutiny round1 四子缺陷收口，VAL-M3-004） ═══════════
#
# 四子缺陷（m2-fix-escalation-wiring）：
#   (a) 事件面恒 create / 双闸 create→append_frame 改写时 escalate 字段被丢弃
#       → 写面双闸改写体必须重建升级块（滑窗重算）；
#   (b) 恢复审计跳过窗（XC_AUDIT_SKIP_WINDOW_HOURS）≥ 升级滑窗（2h）＝审计
#       触到的卡窗内帧恒 0 → 跳过窗必须小于滑窗；
#   (c) 升级幂等检测死代码（body 永不含评论——升级信号以评论发布）→ 幂等
#       标记走 labels（rootfix-required 在场检查）；
#   (d) 立卡首帧不落账 → threshold=2 实需 3 次（off-by-one）→ create 落创始帧。
# 三个 ride-along：双闸②检索 is:open 限定词（形态锁上文）；双闸②进闸前重取
# action＋create 分支顶部绑定 src_fp；escalation_decision docstring 对齐。


class TestEscalationWiringFix:
    """升级生产接线四子缺陷回归：事件面可达升级、跳过窗<滑窗、幂等标签面、
    创始帧落账（VAL-M3-004 收口）。"""

    def test_event_face_create_decision_carries_founding_frame(self, xc):
        """缺陷 d：立卡 Decision 的 body 自带创始帧（第 1 次失败进台账）——
        threshold=2 真实语义＝第 2 次失败即升级，无 off-by-one。"""
        decision = xc.decide(
            {
                "workflow": "CI",
                "event": "workflow_run",
                "branch_context": "main",
                "run": {"id": 970, "conclusion": "failure", "created_at": "2026-11-10T09:00:00Z"},
                "failed_job": "pytest",
                "now": "2026-11-10T09:00:00Z",
            }
        )
        assert decision["action"] == "create"
        frames = xc.parse_frames(decision["issue"]["body"])
        assert len(frames) == 1, "立卡 body 必须含创始帧（首帧不落账=off-by-one）"
        assert frames[0]["run_id"] == 970
        assert frames[0]["ts"] == "2026-11-10T09:00:00Z"

    def test_event_face_second_failure_escalates_off_two_frames(self, xc):
        """缺陷 d 端到端：创始帧＋第 2 帧 → decide 在 append_frame 上产 escalate
        （threshold=2 恰两次失败触发，语义闭环）。"""
        first = xc.decide(
            {
                "workflow": "CI",
                "event": "workflow_run",
                "branch_context": "main",
                "run": {"id": 971, "conclusion": "failure", "created_at": "2026-11-10T08:50:00Z"},
                "failed_job": "pytest",
                "now": "2026-11-10T08:50:00Z",
            }
        )
        assert first["action"] == "create"
        second = xc.decide(
            {
                "workflow": "CI",
                "event": "workflow_run",
                "branch_context": "main",
                "run": {"id": 972, "conclusion": "failure", "created_at": "2026-11-10T09:10:00Z"},
                "failed_job": "pytest",
                "now": "2026-11-10T09:10:00Z",
                "existing_issue": {
                    "number": 91,
                    "state": "open",
                    "labels": [],
                    "body": first["issue"]["body"],
                },
            }
        )
        assert second["action"] == "append_frame"
        assert second.get("escalate") is True, "两次失败（创始帧+追帧）必须触发升级"
        assert second["escalation_label"] == xc.XC_ESCALATION_LABEL
        assert f"@{xc.XC_OWNER_LOGIN}" in second["escalation_body"]

    def test_escalation_idempotency_by_label_not_body_signal(self, xc):
        """缺陷 c：幂等标记走 labels（rootfix-required 在场）——升级信号以评论
        发布而 body 永不含评论，body 检测是死代码。已升级卡同源新失败只追帧
        不重复升级（labels 裸串与 {name} 对象两形态都认）。"""
        base_event = {
            "workflow": "CI",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 973, "conclusion": "failure", "created_at": "2026-11-10T09:10:00Z"},
            "failed_job": "pytest",
            "now": "2026-11-10T09:10:00Z",
        }
        card_body = xc.append_frame(
            xc_frames_empty_body(xc), {"ts": "2026-11-10T08:55:00Z", "run_id": 900}
        )
        for label_form in (["rootfix-required"], [{"name": "rootfix-required"}]):
            decision = xc.decide(
                {
                    **base_event,
                    "existing_issue": {
                        "number": 92,
                        "state": "open",
                        "labels": label_form,
                        "body": card_body,
                    },
                }
            )
            assert decision["action"] == "append_frame"
            assert decision.get("escalate") is not True, (
                f"已升级卡（labels={label_form}）同源新失败不得重复升级/重复 @"
            )
        # 模块源码不再用 body 内信号检测幂等（XC_ESCALATION_SIGNAL 只在升级
        # 评论体发布面出现，decide 幂等面只查 labels）。
        source = CATCHER_SCRIPT.read_text(encoding="utf-8")
        decide_zone = source[source.index("def decide(") :]
        assert "XC_ESCALATION_SIGNAL in body" not in decide_zone, (
            "升级幂等检测残留 body 面死代码（升级信号以评论发布、body 永不含评论）"
        )

    def test_audit_skip_window_below_escalation_window(self, xc):
        """缺陷 b：恢复审计跳过窗必须小于升级滑窗（7200s=2h）。跳过窗≥滑窗＝
        审计触到的卡最末帧恒在窗外，升级滑窗内帧恒 0（恢复审计面升级死代码）。"""
        wf = _load_catcher_workflow()
        env = wf["jobs"]["catch"]["env"]
        assert "XC_AUDIT_SKIP_WINDOW_HOURS" in env
        skip_hours = float(env["XC_AUDIT_SKIP_WINDOW_HOURS"])
        escalation_window_hours = xc.XC_ESCALATION_WINDOW_SECONDS / 3600
        assert skip_hours < escalation_window_hours, (
            f"审计跳过窗 {skip_hours}h ≥ 升级滑窗 {escalation_window_hours}h"
            "＝恢复审计面永不升级（滑窗内帧恒 0）"
        )

    def test_write_side_double_gate_rewrite_preserves_escalation(self):
        """缺陷 a：写面双闸 create→append_frame 改写体必须重建升级块——
        窗口帧重算＋未升级幂等检查齐在（escalate 字段不再被改写丢弃）。"""
        blob = _write_side_blob()
        assert "escalate_block(" in blob, (
            "双闸改写体无升级块重建（escalate 字段被丢弃＝事件面永不升级）"
        )
        assert blob.count("escalate_block(") >= 2, (
            "双闸①双闸②两个改写体都必须重建升级块（任一改写面漏重建=该面永不升级）"
        )
        # MERGE-F-22 单层化后改写体不再预截窗（window_frames 预过滤退场）——
        # 滑窗语义单源=escalation_decision 函数内自截窗；改写体直接传完整台账。
        assert "window_frames(" not in blob, (
            "双闸改写体禁止预截窗残留（MERGE-F-22 单层化：滑窗过滤单源=模块内）"
        )
        assert "xc.parse_frames(new_body)" in blob, (
            "双闸改写体必须把追帧后的完整台账帧集直传升级块（滑窗判定在模块内自截窗）"
        )
        assert "XC_ESCALATION_LABEL" in blob, (
            "双闸改写体无 labels 幂等检查面（升级标记在场检查——缺陷 c 写面同构）"
        )

    def test_write_side_double_gate_binds_src_fp_before_rewrites(self):
        """ride-along：src_fp 在双闸改写前绑定（create 分支顶部）——双闸①
        检索失败（returncode≠0）时双闸②不再引用未绑定名；且每个事件循环内
        进双闸②前重取 action（防陈旧 create 面重复进闸）。"""
        blob = _write_side_blob()
        assert 'src_fp = decision.get("fingerprint") or ""' in blob
        # 双闸②进闸前重取 action（防陈旧 action 面）
        assert 'action = decision.get("action")' in blob
        # 双闸收口（执行支消费最终 action）
        assert blob.count('action = decision.get("action")') >= 2

    def test_write_side_search_faces_query_open_cards_state_filtered(self):
        """双闸检索面状态过滤回归：双闸①统一检索走 --state open（标志位），
        双闸② legacy 检索串带 is:open 限定词——--search 语境裸 open 词是文本
        关键词非状态限定（m2 scrutiny 实弹丢 OPEN 卡）。"""
        blob = _write_side_blob()
        assert '"--state", "open"' in blob
        # 双闸②检索串由 xc.search_title_task_id 单源产出（is:open 在模块内锁定）
        assert "xc.search_title_task_id(tid)" in blob

    def test_escalation_decision_window_semantics_full_ledger(self, xc):
        """escalation_decision 消费完整台账帧集（函数内自截窗）——workflow 侧
        无需预截断也可正确判窗（docstring 对齐最终形态：调用方传完整台账）。"""
        frames = [
            {"ts": "2026-11-10T05:00:00Z", "run_id": 1},  # 窗外（now-2h 之前）
            {"ts": "2026-11-10T08:10:00Z", "run_id": 2},  # 窗内
            {"ts": "2026-11-10T08:50:00Z", "run_id": 3},  # 窗内
        ]
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["occurrences"] == 2
        assert result["should_escalate"] is True

    def test_event_face_to_escalation_branch_reachable_end_to_end(self, xc):
        """事件面（workflow_run 红 run）升级可达性证明：同源两 run（间隔<2h）
        经 decide 两轮——第二轮产 escalate Decision（事件面升级分支接线贯通）。"""
        ev1 = {
            "workflow": "Quality Gate",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 5001, "conclusion": "failure", "created_at": "2026-11-10T08:20:00Z"},
            "failed_job": "quality-gate",
        }
        d1 = xc.decide(ev1)
        assert d1["action"] == "create"
        # 第二次同源失败经「检索命中已有卡→existing_issue」路径（事件面在
        # decide 前由 workflow 步检索供给 existing——写面双闸同构面）。
        ev2 = {
            "workflow": "Quality Gate",
            "event": "workflow_run",
            "branch_context": "main",
            "run": {"id": 5002, "conclusion": "failure", "created_at": "2026-11-10T08:55:00Z"},
            "failed_job": "quality-gate",
            "existing_issue": {
                "number": 93,
                "state": "open",
                "labels": [],
                "body": d1["issue"]["body"],
            },
        }
        d2 = xc.decide(ev2)
        assert d2["action"] == "append_frame"
        assert d2.get("escalate") is True
        assert d2["escalation_body"]
        assert d2["escalation_label"] == "rootfix-required"

    def test_recovery_audit_face_escalation_reachable_end_to_end(self, xc):
        """恢复审计面升级可达性证明（离线仿真）：skip 窗(0.5h)不挡审计轮的
        滑窗帧计数——卡最末帧 08:00、审计红源追帧 08:40（skip 窗外 40min，
        但 08:40 距当下审计锚 <2h 滑窗 → 两帧都在滑窗内）恰达阈值即升级，
        证明恢复审计面（schedule）升级分支接线贯通。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        card_body = (
            f"正文\n\n{xc.XC_FINGERPRINT_MARKER_TEMPLATE.format(fingerprint=fp['fingerprint'])}\n"
        )
        body1 = xc.append_frame(card_body, {"ts": "2026-11-10T08:00:00Z", "run_id": 6001})
        # 审计轮（08:40）：skip 窗（0.5h）外不跳过；红源 run 追帧＋滑窗判
        # ——两帧（08:00 创始＋08:40 追帧）均在 2h 滑窗内 → 达阈值升级。
        d_audit = xc.decide(
            {
                "workflow": "CI",
                "event": "schedule",
                "branch_context": "main",
                "run": {"id": 6002, "conclusion": "failure", "created_at": "2026-11-10T08:40:00Z"},
                "failed_job": "pytest",
                "existing_issue": {"number": 94, "state": "open", "labels": [], "body": body1},
            }
        )
        assert d_audit["action"] == "append_frame"
        assert d_audit.get("escalate") is True, (
            "恢复审计面（schedule）滑窗内帧数达阈值必须可达升级分支——"
            "skip 窗（0.5h）< 滑窗（2h）是此前被跳过窗卡死升级的收口前提"
        )
        assert d_audit["escalation_label"] == "rootfix-required"

    def test_skip_window_guards_escalation_retrigger_from_audit(self, xc):
        """skip 窗守卫语义（活跃失败面）对升级面的正向作用：刚追完帧的卡
        在 skip 窗内（审计触不到）不会因同 run 重放反复重算升级；skip 窗
        外（>0.5h）审计恢复工作。此处锁 skip 窗小于滑窗的搭配语义：
        skip 窗只挡「本轮刚追帧」的卡，不挡任何窗内帧已≥阈值的卡进入
        升级判定（升级判定的输入是滑窗帧集，skip 窗只影响审计轮次进入）。"""
        # skip 窗（0.5h）< 滑窗（2h）⇒ 任意卡最末帧落 skip 窗内（<0.5h）
        # 必然也落滑窗内（<2h）；skip 窗外的卡滑窗帧照常计——审计触达面
        # 与升级判定面不互相吞没。此不变量由上两测试组合证成，此处锁常量
        # 关系防回归改值破坏。
        wf = _load_catcher_workflow()
        skip_hours = float(wf["jobs"]["catch"]["env"]["XC_AUDIT_SKIP_WINDOW_HOURS"])
        assert 0 < skip_hours < xc.XC_ESCALATION_WINDOW_SECONDS / 3600

    def test_founding_frame_ts_missing_not_counted_in_window(self, xc):
        """防虚增回归：独立调用 build_issue_card 无 now 供给 → 台账标记块
        落位但零帧（垃圾帧防线剥掉空 ts 帧——无幻影帧，升级窗判零计数；
        build_issue_card 独立消费面安全）。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        card = xc.build_issue_card(fp, run_urls=[], log="", failed_job="pytest", failed_step=None)
        assert xc.XC_FRAME_MARKER_PREFIX in card["body"], "台账标记块必须随立卡落位"
        frames = xc.parse_frames(card["body"])
        assert frames == [], "无时间锚的独立调用不得产幻影帧"
        result = xc.escalation_decision(frames, now_iso="2026-11-10T09:00:00Z", escalated=False)
        assert result["occurrences"] == 0


# ═══════════ 审计面 labels 供给锁（scrutiny round2 blocking，VAL-M3-004 残余） ═══════════
#
# 缺陷：schedule 审计面（对账采集）取开放卡清单时 --json 字段表漏 labels，
# existing_issue 构造也不透传 card["labels"]——decide() 的升级幂等面
# （existing.get("labels") 查 rootfix-required 在场）在审计面恒空 → 已升级
# 卡经审计轮追帧时被重复升级/重复 @。事件面双闸①取数已带 labels，两取数
# 点分叉＝审计面单侧缺口。修法：采集面字段表加 labels＋existing_issue 透传。


class TestAuditFaceLabelsSupply:
    """审计面（schedule 对账）labels 供给锁：采集面字段表含 labels、
    existing_issue 透传卡 labels——supply-locking 双锚，单侧修复任一遗漏
    （只改字段表不透传／只透传而字段表缺）都被锁红。"""

    def test_open_cards_collection_requests_labels_field(self):
        """采集面 gh issue list 字段表必须显式含 labels（gh --json 不主动
        返回 labels——缺字段＝审计面拿到恒空标签集，幂等判定失效）。
        判定器修复 B1c 同单改写（原 ``XC_OPEN_CARDS_RAW=$(gh issue list``
        env 载荷形态随文件键退场）：取数面锚改为 mktemp 落盘文件键形态。"""
        script = _task_ctx_extractor_blob()
        assert "(gh issue list --repo" in script and "--state open --limit 200" in script, (
            "采集面开放卡清单调用锚漂移（gh issue list 落盘形态）——"
            "清单取数面重构后本锚须同步更新（m3 实弹 jq 缺陷修复 2026-11-11；"
            "判定器修复 B1c 2026-11-15 改 mktemp 文件键）"
        )
        assert "--json number,title,body,state,labels" in script, (
            "审计面开放卡清单 --json 字段表缺 labels（gh 不主动返回 labels＝"
            "decide 升级幂等面在审计面恒空 → 已升级卡重复 @）"
        )
        assert "XC_OPEN_CARDS_FILE" in script and "OPEN_CARDS_FILE" in script, (
            "B1c 文件键形态退场回潮：卡清单须落 mktemp 临时文件"
            "（XC_OPEN_CARDS_FILE→OPEN_CARDS_FILE 两键贯通）"
        )
        assert "XC_OPEN_CARDS_RAW" not in script, (
            "旧 XC_OPEN_CARDS_RAW env 大键残留零容忍（E2BIG 回潮面）"
        )

    def test_audit_event_existing_issue_carries_labels(self):
        """审计事件 existing_issue 构造必须透传 card labels（decide() 读
        existing.get("labels") 做升级幂等——漏传＝已升级卡在审计面被重复 @）。
        以审计面真实事件形态仿真取数面：labels 到达 decide 幂等判定。"""
        script = _task_ctx_extractor_blob()
        assert '"labels": card.get("labels")' in script, (
            "审计事件 existing_issue 未透传 card labels（decide 幂等面读"
            " existing.get('labels')——漏传＝已升级卡在审计面被重复 @）"
        )


class TestAuditFaceCardListingJqSafety:
    """审计面开放卡清单 jq 缺陷锁（m3 实弹 2026-11-11 发现）。

    实弹发现：gh 内置 jq 对单表达式含两个多字节字面量的 or 谓词存在解析
    缺陷——`startswith("[统一异常承接") or contains("droid-task 执行失败")`
    误吞管道操作数，报「expected an object but got: string」；同形 ASCII
    表达式与单多字节分支均正常。采集步旧写法以 `|| echo "[]"` 把该失败
    静默成空清单 → 恢复审计面（盲区③）零输入、从未跑过（活体：m3 live
    dispatch 轮 3 次对账全部「恢复审计」零事件、开放卡零关卡）。

    契约：清单标题谓词必须在 Python 面按模块常量过滤；gh --jq 面只许
    ASCII 安全投影；`|| echo "[]"` 只许兜原始取数（不许吞谓词面）。
    """

    def test_open_cards_listing_has_no_multibyte_jq_predicate(self):
        """gh --jq 投影里不得出现多字节字面量谓词（gh 内置 jq 缺陷面）。"""
        script = _task_ctx_extractor_blob()
        listing_call = ""
        for ln in script.splitlines():
            if "gh issue list" in ln and "--json" not in ln:
                listing_call += ln + "\n"
            elif listing_call and "--json" in ln:
                listing_call += ln + "\n"
                break
        assert listing_call, "采集面开放卡清单 gh issue list 调用缺席"
        assert "统一异常承接" not in listing_call, (
            "开放卡清单 jq 谓词含多字节字面量（gh 内置 jq 对双多字节 or "
            "表达式解析缺陷——m3 实弹证实静默清空审计面）"
        )
        assert "droid-task 执行失败" not in listing_call, (
            "开放卡清单 jq 谓词含 legacy 多字节短语（gh 内置 jq 缺陷面）"
        )
        assert "--jq" not in listing_call or "startswith" not in listing_call, (
            "开放卡清单 --jq 投影不得承担标题谓词（Python 面单源过滤）"
        )

    def test_open_cards_title_predicate_lives_in_python_with_module_constants(self):
        """标题谓词必须在 Python 面消费模块常量（SEARCH_PHRASE_PREFIX /
        LEGACY_DROID_TASK_PHRASE_PREFIX 单源——INFRA-913 同教训：短语字面
        不许在调用面独立拼串）。"""
        script = _task_ctx_extractor_blob()
        assert "xc.SEARCH_PHRASE_PREFIX" in script, (
            "开放卡清单 Python 谓词未消费 SEARCH_PHRASE_PREFIX 模块常量"
        )
        assert "xc.LEGACY_DROID_TASK_PHRASE_PREFIX" in script, (
            "开放卡清单 Python 谓词未消费 LEGACY_DROID_TASK_PHRASE_PREFIX 模块常量"
        )
        assert "PYJQ" in script or "PYTHONPATH" in script, (
            "开放卡清单 Python 过滤块缺席（谓词须在 Python 面执行）"
        )

    def test_audit_face_escalated_card_not_rementioned_end_to_end(self, xc):
        """supply-locking 端到端：审计面事件形态（existing_issue 带已升级卡
        labels）→ decide 只追帧不产升级块——已升级卡审计轮不重复 @。"""
        fp = xc.build_failure_fingerprint("CI", "pytest", "main")
        card_body = (
            f"正文\n\n{xc.XC_FINGERPRINT_MARKER_TEMPLATE.format(fingerprint=fp['fingerprint'])}\n"
        )
        body1 = xc.append_frame(card_body, {"ts": "2026-11-10T06:00:00Z", "run_id": 7001})
        # 已升级卡形态（审计面经修复后的取数面拿到 labels）
        d_audit = xc.decide(
            {
                "workflow": "CI",
                "event": "schedule",
                "branch_context": "main",
                "run": {"id": 7002, "conclusion": "failure", "created_at": "2026-11-10T06:30:00Z"},
                "failed_job": "pytest",
                "existing_issue": {
                    "number": 96,
                    "state": "open",
                    "labels": [{"name": "rootfix-required"}],
                    "body": body1,
                },
            }
        )
        assert d_audit["action"] == "append_frame"
        assert d_audit.get("escalate") is not True, (
            "审计面已升级卡（labels 带 rootfix-required）同源新失败只追帧，"
            "不得重复升级/重复 @（labels 缺供＝此断言红）"
        )


# ═══════════ ride-along：src_fp 绑定位置三面一致＋死常量清除 ═══════════


class TestSrcFpBindingConsistency:
    """src_fp 绑定/注释/测试三面一致：绑定必须在 create 分支顶部（双闸①
    检索失败 returncode≠0 时双闸②认源路径不引用未绑定名），注释与实际
    位置对齐，测试钉住绑定位置（不再允许 returncode==0 分支内绑定）。"""

    def test_src_fp_bound_at_create_branch_top_before_double_gates(self):
        blob = _write_side_blob()
        # 绑定语句必须先于双闸①检索命中循环（真正上移，非注释声称）。
        bind = 'src_fp = decision.get("fingerprint") or ""'
        assert bind in blob
        assert blob.index("if search.returncode == 0:") > blob.index(bind), (
            "src_fp 绑定仍在双闸① returncode==0 分支内（未真上移）——"
            "检索失败＋双闸②认源路径会引用未绑定名"
        )
        assert blob.index(bind) < blob.index("for hit in hits:"), "src_fp 必须在检索命中循环前绑定"
        # 注释对齐真实位置（不再声称「已在分支顶部绑定」而绑定在下文分支内）。
        assert "src_fp 在 create 分支顶部绑定" in blob, (
            "写面注释须与 src_fp 真实绑定位置一致（三面一致）"
        )

    def test_legacy_gate_uses_bound_src_fp_marker(self):
        """双闸②认源体消费的指纹标记必须用上移后的 src_fp（绑定在 create
        分支顶部 → 两闸与标记构造共享同一绑定面）。"""
        blob = _write_side_blob()
        assert "fingerprint=src_fp" in blob

    def test_dead_escalation_window_constant_removed(self):
        """死常量 ESC_WINDOW_HOURS 清除（写面重算直接消费模块常量，
        中间常量无消费面＝死代码）。"""
        blob = _write_side_blob()
        assert "ESC_WINDOW_HOURS" not in blob, (
            "写面残留死常量 ESC_WINDOW_HOURS（无消费面的中间常量）"
        )


# ═══ 判定器修复 B 批（merge-judge v3 §3）：B1c 文件键形制锁＋MJB-10 sweep 五名 ═══


class TestMergeJudgeE2bigOpenCardsFilePayload:
    """B1c（4-14 同型第三落点）：开放卡清单 mktemp 文件传参形制锁。

    卡清单含 200 张全量 body 叠加可超单 env 上限（MAX_ARG_STRLEN=131072，
    exec 失败 `Argument list too long` exit 126）。修法与 0 号单
    TestMergeJudgeE2bigFilePayload 先例形制同款：取数落 mktemp 临时文件
    （XC_OPEN_CARDS_FILE，``|| echo "[]"`` 空兜底语义保留为空文件写入）＋
    trap EXIT＋对账主消费面 OPEN_CARDS_FILE 文件键（JSONDecodeError 兜底
    分支语义不变）。
    """

    def test_open_cards_fetch_lands_in_tempfile(self):
        """取数面：gh issue list 输出重定向进 XC_OPEN_CARDS_FILE（空兜底保留）"""
        script = _task_ctx_extractor_blob()
        assert "XC_OPEN_CARDS_FILE=$(mktemp)" in script
        assert "trap 'rm -f \"$XC_OPEN_CARDS_FILE\"' EXIT" in script
        assert '2>/dev/null || echo "[]") > "$XC_OPEN_CARDS_FILE"' in script

    def test_open_cards_filter_heredoc_reads_path_key(self):
        """PYJQ 过滤块按路径加载（open＋json.loads）；旧 env 大键零残留"""
        script = _task_ctx_extractor_blob()
        prefix, body = _cards_heredoc(script, "XC_OPEN_CARDS=$(")
        assert 'XC_OPEN_CARDS_FILE="$XC_OPEN_CARDS_FILE"' in prefix
        assert re.search(r'XC_OPEN_CARDS_RAW="\$XC_OPEN_CARDS_RAW"', prefix) is None
        assert 'open(os.environ["XC_OPEN_CARDS_FILE"]' in body
        assert "json.JSONDecodeError" in body  # 兜底分支语义不变
        assert "XC_OPEN_CARDS_RAW" not in script

    def test_reconciliation_face_reads_file_key(self):
        """对账主消费面：OPEN_CARDS_FILE 文件键贯通；OPEN_CARDS_JSON 旧键零残留"""
        script = _task_ctx_extractor_blob()
        assert 'OPEN_CARDS_FILE="$XC_OPEN_CARDS_FILE"' in script
        assert 'open(os.environ["OPEN_CARDS_FILE"]' in script
        assert "OPEN_CARDS_JSON" not in script

    def test_cards_heredoc_filters_large_payload_end_to_end(self, tmp_path):
        """端到端回放：PYJQ 过滤块按路径加载大载荷出真判定（多卡含全量 body；
        PYTHONPATH 指向 scripts＝workflow 步 ``PYTHONPATH=/tmp/xc`` 同构面）"""
        cards = [
            {
                "number": 900 + i,
                "title": f"[统一异常承接] 卡 {i}",
                "body": "x" * 2000,
                "state": "open",
                "labels": [{"name": "automation"}],
            }
            for i in range(60)
        ]
        cards.append(
            {"number": 999, "title": "无关卡", "body": "y" * 2000, "state": "open", "labels": []}
        )
        cards_file = tmp_path / "open_cards.json"
        cards_file.write_text(json.dumps(cards, ensure_ascii=False), encoding="utf-8")
        assert cards_file.stat().st_size > 100_000
        script = _task_ctx_extractor_blob()
        _, body = _cards_heredoc(script, "XC_OPEN_CARDS=$(")
        env = {
            "XC_OPEN_CARDS_FILE": str(cards_file),
            "PATH": os_environ_path(),
            "PYTHONPATH": str(CATCHER_SCRIPT.parent),
        }
        proc = subprocess.run(
            [get_sys_executable(), "-"],
            input=body,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        out = json.loads(proc.stdout)
        assert len(out) == 60  # 60 张承接前缀卡过滤命中；无关卡被 Python 谓词滤除


def _cards_heredoc(script: str, marker: str) -> tuple[str, str]:
    """取采集步 ``marker`` 起首的 PYJQ heredoc：(env 前缀段, heredoc 正文)。"""
    start = script.index(marker)
    open_pos = script.index("<<'PYJQ'", start)
    body_start = script.index("\n", open_pos) + 1
    body_end = script.index("\nPYJQ", body_start)
    return script[start:open_pos], script[body_start:body_end]


def get_sys_executable() -> str:
    import sys

    return sys.executable


def os_environ_path() -> str:
    import os

    return os.environ.get("PATH", "")


class TestMergeJudgeSweepFiveNames:
    """MJB-10：EC sweep 六名改五名＋字面锁（:297 级）。

    「Board Sync」摘除＝A1 互听环断路面遗留（A3 附录二/A1 postmerge §四指定
    并入本单）——对账 sweep 面与模块 MONITORED_WORKFLOW_NAMES 承接口径一致
    （MONITORED_FIVE 五名逐字）。
    """

    @staticmethod
    def _sweep_line(script: str) -> str:
        return next(ln for ln in script.splitlines() if ln.strip().startswith("for WF in"))

    def test_sweep_line_carries_monitored_five_exactly(self):
        """sweep for WF 行含 MONITORED_FIVE 五名逐字"""
        sweep_line = self._sweep_line(_task_ctx_extractor_blob())
        for name in MONITORED_FIVE:
            assert f'"{name}"' in sweep_line, (name, sweep_line)

    def test_sweep_line_has_no_board_sync(self):
        """sweep 面零 "Board Sync"（互听环断路面遗留摘除，字面锁）"""
        sweep_line = self._sweep_line(_task_ctx_extractor_blob())
        assert "Board Sync" not in sweep_line

    def test_module_monitored_names_untouched(self, xc):
        """模块面承接口径不变（A1 交付既有面零触碰——:1106/:716 断言同口径续过）"""
        assert sorted(xc.MONITORED_WORKFLOW_NAMES) == sorted(MONITORED_FIVE)
        assert "Board Sync" not in xc.MONITORED_WORKFLOW_NAMES
