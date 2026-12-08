"""面墙守卫 CI 接线契约测试（M4 升硬闸 · ci-integration · VAL-GATE-001）。

锁定面墙守卫在 CI 守卫位（guards job）的恒跑接线语义：
- 守卫位内恰一步全仓模式调用（push 腿与 PR 腿同一执行面，全仓模式不依赖事件语境）；
- PR 腿另设恰一步 changeset 守卫（U-3 · VAL-S6-CHG-001）：PR-only 条件门、
  merge-base 三点 name-status diff 落盘、--changes 判词调用（rename 改界／
  mixed-registry-change 混合变更）、声明通道（PR body 检测
  wall-registry-change: true → 注入 changeset 首行声明）；
- 该步零条件门（step 级 if 缺席）、零 continue-on-error——红即红，无 skip 软出口；
- 守卫位 job 级门＝仓定版两腿语义（push 恒跑 ∨ same-source PR），fork 面由
  聚合门禁显红承接（TestForkSameSourceGate 同构论证，不在本文件重复）；
- 聚合门禁（ci-ok）以 success-only 判定收口守卫位，红逐级上传至不可合（VAL-GATE-002 的
  结构前置——真红实证由攻击考卷探针 PR 承担，见 evidence/ci-integration.md）；
- 接线面与守卫本体互相锁定：脚本或两份登记规则源缺席即红，防悬空接线。

与 tests/test_ci_structure_contract.py 的分工：该文件锁 job 拓扑与既有守卫脚本
集合；本文件只锁面墙守卫这一步的接线语义（VAL-GATE-001 验收面）。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
GUARDS_JOB = "guards"
CI_OK_JOB = "ci-ok"
WALL_GUARD_SCRIPT = "scripts/check_module_wall.py"
WALL_GUARD_INVOCATION = f"python {WALL_GUARD_SCRIPT} --full-repo"
RULES_SOURCES = (
    "docs/specs/modules.toml",
    "docs/specs/module-capabilities.toml",
)
# 与 ci.yml 既有执行 job 同款两腿门：push 恒跑 ∨ same-source PR（空白归一后比对）。
TWO_LEG_GATE = (
    "github.event_name == 'push' || "
    "github.event.pull_request.head.repo.full_name == github.repository"
)
# PR-only changeset 守卫步的门形态（与 guards job 既有 PR-only 步同款）。
PR_ONLY_GATE = "github.event_name == 'pull_request'"
# 声明标记（守卫 CLI 判据 REGISTRY_CHANGE_DECLARATION 同字面；--changes 判词
# 只认「# wall-registry-change: true」注释行形态）。
DECLARATION_MARKER = "wall-registry-change: true"

pytestmark = [pytest.mark.business_policy, pytest.mark.security]


def _load_ci() -> dict[str, Any]:
    doc = yaml.safe_load(CI_YML.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "CI 编排文件必须是 YAML mapping"
    jobs = doc.get("jobs")
    assert isinstance(jobs, dict), "CI 编排文件必须定义 jobs mapping"
    return doc


@pytest.fixture(scope="module")
def ci() -> dict[str, Any]:
    return _load_ci()


def _guards_steps(ci: dict[str, Any]) -> list[dict[str, Any]]:
    steps = ci["jobs"][GUARDS_JOB].get("steps") or []
    assert steps, "guards job 必须有 steps"
    return steps


def _wall_guard_steps(ci: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        s
        for s in _guards_steps(ci)
        if WALL_GUARD_SCRIPT in str(s.get("run") or "") and "--full-repo" in str(s.get("run") or "")
    ]


def _changes_guard_steps(ci: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        s
        for s in _guards_steps(ci)
        if WALL_GUARD_SCRIPT in str(s.get("run") or "") and "--changes" in str(s.get("run") or "")
    ]


def _job_if(ci: dict[str, Any], job: str) -> str:
    return " ".join(str(ci["jobs"][job].get("if", "")).split())


def test_wall_guard_step_wired_exactly_once(ci: dict[str, Any]) -> None:
    """守卫位内恰一步调用面墙守卫，且是全仓模式（两腿同一执行面）。"""
    matches = _wall_guard_steps(ci)
    assert len(matches) == 1, f"面墙守卫调用应恰有 1 处（found {len(matches)}）"
    run = " ".join(str(matches[0]["run"]).split())
    assert run == WALL_GUARD_INVOCATION, f"调用形态漂移：{run!r}"


def test_changes_guard_step_wired_pr_only(ci: dict[str, Any]) -> None:
    """PR 腿恰一步 changeset 守卫（U-3 · VAL-S6-CHG-001）。

    锁定四处语义：
    - 恰一步调用 --changes（与全仓步分工：full-repo 恰 1＋changes 恰 1）；
    - step 级 PR-only 条件门（push 腿无 changeset，事件语境缺失即空 diff 面）；
    - merge-base 三点 diff 落盘（name-status 形态，非 name-only——rename 改界
      判词依赖双路径行）；
    - 声明通道在场：PR body 检测声明字样 → changeset 首行注入声明注释行
      （行首 # 前缀形态——--changes 判词只认注释行，裸字样不构成声明）。
    """
    matches = _changes_guard_steps(ci)
    assert len(matches) == 1, f"changeset 守卫调用应恰有 1 处（found {len(matches)}）"
    step = matches[0]
    run = " ".join(str(step.get("run") or "").split())
    # PR-only 条件门（skip 软出口豁免：本步的门就是事件语境本身）。
    step_if = " ".join(str(step.get("if") or "").split())
    assert step_if == PR_ONLY_GATE, f"changeset 守卫步必须 PR-only：{step_if!r}"
    assert not step.get("continue-on-error"), "changeset 守卫步不得 continue-on-error"
    # merge-base 三点 diff → changeset 文件（name-status 双路径形态）。
    assert 'git diff --name-status "origin/${{ github.base_ref }}...HEAD"' in run, (
        f"三点 merge-base diff 漂移：{run!r}"
    )
    assert "git diff --name-status" in run, f"必须 name-status 形态（rename 判词依赖）: {run!r}"
    assert "--changes" in run, f"changeset 判词调用缺席：{run!r}"
    assert "$RUNNER_TEMP" in run, f"diff 落盘必须走 RUNNER_TEMP（勿污染工作区）：{run!r}"
    # 声明通道：body 检测 + 首行注释形态注入。
    assert "wall-registry-change: true" in run, f"声明通道缺席：{run!r}"
    assert "github.event.pull_request.number" in run, f"PR body 拉取锚缺席：{run!r}"
    assert "# " + DECLARATION_MARKER in run, (
        f"声明注入必须是注释行形态（首行 '# {DECLARATION_MARKER}'）：{run!r}"
    )


def test_wall_guard_step_unconditional(ci: dict[str, Any]) -> None:
    """该步零条件门、零 continue-on-error——push 腿与 PR 腿恒执行，红即红。

    exit code 软化（``|| true`` 等掩蔽后缀）由调用形态恰等断言承接
    （VAL-PROBE-002：守卫退出码语义 0/1/2 必须原样上抛给 ci-ok，
    F5 收档探针实证 ``in`` 子串形态对此逃逸后收口）。
    """
    step = _wall_guard_steps(ci)[0]
    assert "if" not in step, "面墙守卫步不得携带 step 级条件门（skip 软出口）"
    assert not step.get("continue-on-error"), "面墙守卫步不得 continue-on-error"


def test_guards_job_carries_two_leg_gate(ci: dict[str, Any]) -> None:
    """守卫位 job 级门＝仓定版两腿语义（push 恒跑 ∨ same-source PR）。"""
    assert _job_if(ci, GUARDS_JOB) == TWO_LEG_GATE


def test_workflow_triggers_cover_both_legs(ci: dict[str, Any]) -> None:
    """触发面覆盖 push(main) 与 PR 双腿（opened/synchronize/reopened 至少在册）。"""
    on = ci.get("on") or ci.get(True) or {}  # YAML 1.1 裸 on 键可被解析为布尔 True
    push = on.get("push") or {}
    assert "main" in (push.get("branches") or []), "push 腿必须覆盖 main"
    pr = on.get("pull_request") or {}
    assert pr, "PR 腿触发面缺席"
    types = pr.get("types")
    if types is not None:
        for required in ("opened", "synchronize", "reopened"):
            assert required in types, f"PR 触发类型缺 {required}"


def test_guards_job_free_of_error_masking(ci: dict[str, Any]) -> None:
    """守卫位整体（job 级＋全部 steps）无 continue-on-error 掩蔽面。"""
    job = ci["jobs"][GUARDS_JOB]
    assert not job.get("continue-on-error"), "守卫位 job 级不得 continue-on-error"
    for step in _guards_steps(ci):
        assert not step.get("continue-on-error"), (
            f"守卫位 step「{step.get('name')}」不得 continue-on-error"
        )


def test_ci_ok_collects_guards_success_only(ci: dict[str, Any]) -> None:
    """聚合门禁 needs 收口守卫位，且判定只认 success（skip ≠ 放行）。"""
    needs = ci["jobs"][CI_OK_JOB].get("needs") or []
    assert GUARDS_JOB in needs, "聚合门禁未收口守卫位"
    steps = ci["jobs"][CI_OK_JOB].get("steps") or []
    script = "\n".join(str(step.get("run") or "") for step in steps)
    expected = (
        f'[[ "${{{{ needs.{GUARDS_JOB}.result }}}}" == "success" ]] '
        f'|| {{ echo "FAIL: {GUARDS_JOB}"; FAILED=1; }}'
    )
    assert expected in script, "聚合门禁对守卫位的 success-only 判定漂移"


def test_wiring_targets_exist(ci: dict[str, Any]) -> None:
    """接线不悬空：守卫本体与两份登记规则源在树（absent 即红）。"""
    assert (REPO_ROOT / WALL_GUARD_SCRIPT).is_file(), "面墙守卫本体缺席"
    for rel in RULES_SOURCES:
        assert (REPO_ROOT / rel).is_file(), f"登记规则源缺席：{rel}"
