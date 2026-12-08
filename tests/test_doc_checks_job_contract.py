"""doc-checks job 契约测试（doc-lane mission F2，编排器裁定 2026-11-20）。

锁定 ci.yml 的 doc-lane 装配面：

1. 新 job ``doc-checks``：全部 PR 恒真跑三项文档确定性检查（逐字契约 pytest
   ＋分类守卫＋边界扫描）——编排器裁定：三项本就是现行仓内守卫面（零回归），
   且避免反假绿契约族的 SKIPPED≡通过 面（ci-ok 对 skipped job 判红，
   #358/#372 同构）。lane 特异性不在本 job 的开关，而在 gate-tests 轻路径
   与 QG peer 集（F3）。
2. lane 检查集恰为三项（VAL-LANE-005）：``anchor_gate.py``（Linear 回链锚）
   禁止出现在 ci.yml 任何位置。
3. ``gate-tests``（substrate-gate-suite，ruleset required 不能缺席）：job 内
   首步 doc-lane 判定（复用 F1 模块 fail-closed 语义），五道门步挂 lane 关
   （lane PR 跳重测试），lane 时聚合步显式 success＋留痕；非 lane PR 五道
   门比特级不变（VAL-REG-001 的 ci.yml 面）。
4. ci-ok 最小增量：needs＋doc-checks 一行 success-only 判定，十 job 逐行
   字节不变，零 skipped 容忍。
5. 触发面零 paths filter（test_workflow_permissions_contract 禁区不触碰）。

行号基线：origin/main@89dc573（F1 合并后）。
"""

from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
CI_YML = REPO_ROOT / ".github/workflows/ci.yml"

# 执行 job 的 same-source 信任门（push 析取放行形态，round-3 ⑥——与
# test_ci_structure_contract.TestForkSameSourceGate 锁定的形态一致）。
DOC_CHECKS_IF = (
    "github.event_name == 'push' || "
    "github.event.pull_request.head.repo.full_name == github.repository"
)

# gate-tests 五道门步的 lane 关（无 always() 前缀：保留现行失败短路语义，
# 非 lane PR 失败路径行为比特级不变）。
LANE_OFF_IF = "steps.doc_lane.outputs.lane != 'true'"
LANE_ON_IF = "steps.doc_lane.outputs.lane == 'true'"

# F1 判定模块的 lane 单行日志标记——probe 步必须以其整行精确匹配判 lane
# （任何其他输出形态一律 fail-closed 回全量门）。
LANE_MARKER_EXACT = "DOC_LANE=lane reason=pure_doc"

# 五道门的现行命令（origin/main 字面，非 lane 路径必须逐字节不变）。
GATE_COMMANDS = (
    "python substrate/gates/gate0_coverage.py",
    "python substrate/gates/gate1_interface.py",
    "python substrate/gates/gate2_cross_repo.py",
    "python substrate/gates/gate3_exposure.py",
    "python substrate/gates/gate4_timing_bootstrap.py",
)

# ci-ok 现行十 job 逐项判定行的字节级模板（VAL-REG-001：除新增 doc-checks
# 一行外，聚合脚本判定面比特级不变）。
CI_OK_LEGACY_JOBS = (
    "pytest",
    "lint-bundle",
    "type-bundle",
    "advisory-bundle",
    "test-groups",
    "guards",
    "integration-tests",
    "e2e-tests",
    "health-check",
    "gate-tests",
)

CI_OK_NEEDS_EXACT = frozenset(
    {
        "pytest",
        "lint-bundle",
        "type-bundle",
        "advisory-bundle",
        "test-groups",
        "guards",
        "integration-tests",
        "e2e-tests",
        "health-check",
        "gate-tests",
        "doc-checks",
    }
)

# 上下文门特征串（#358/#372 假绿面，零容忍——lane 条件式绝不查标签）。
CONTEXT_GATE_NEEDLES = (
    "contains(github.event.pull_request.labels",
    "contains(github.event.pull_request.head.labels",
    "github.actor",
    "github.event.pull_request.draft",
)


def _load_jobs() -> dict[str, dict[str, Any]]:
    doc = yaml.safe_load(CI_YML.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "ci.yml 必须是 YAML mapping"
    jobs = doc.get("jobs")
    assert isinstance(jobs, dict), "ci.yml 必须定义 jobs mapping"
    return jobs


@pytest.fixture(scope="module")
def ci_jobs() -> dict[str, dict[str, Any]]:
    return _load_jobs()


def _norm_if(step: dict[str, Any]) -> str:
    return " ".join(str(step.get("if", "")).split())


def _job_run_script(jobs: dict[str, dict[str, Any]], job: str) -> str:
    """拼接某 job 全部 run 步骤的脚本文本（YAML block scalar 已去缩进）。"""
    steps = jobs[job].get("steps") or []
    runs = [str(step["run"]) for step in steps if "run" in step]
    assert runs, f"{job} 必须包含至少一个 run 步骤"
    return "\n".join(runs)


def _steps_with_run(jobs: dict[str, dict[str, Any]], job: str) -> list[dict[str, Any]]:
    return [s for s in (jobs[job].get("steps") or []) if isinstance(s, dict) and "run" in s]


class TestDocChecksJobStructure:
    """新 job doc-checks：全 PR 恒真跑恰三项文档确定性检查。"""

    def test_job_present(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        assert "doc-checks" in ci_jobs, "doc-checks job 缺席（F2 装配面未落地）"

    def test_job_if_push_disjunction_same_source(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """if 恰为 push 析取放行＋same-source 信任门（fork PR 不跑共享 runner）。

        精确相等断言（而非子串）：lane 面禁止任何额外上下文过滤（labels/
        actor/draft）混入 if。
        """
        assert _norm_if(ci_jobs["doc-checks"]) == DOC_CHECKS_IF

    def test_job_if_no_context_gate(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        job_if = _norm_if(ci_jobs["doc-checks"])
        for needle in CONTEXT_GATE_NEEDLES:
            assert needle not in job_if, (
                f"doc-checks 的 if 携带上下文门特征 {needle!r}"
                "（SKIPPED≡通过假绿面，#358/#372 同构）"
            )

    def test_job_runs_exactly_three_doc_checks(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """恰三项（VAL-LANE-005 单测半）：逐字契约 pytest＋分类守卫＋边界扫描，
        各恰好出现一次（防止静默增删检查项）。"""
        script = _job_run_script(ci_jobs, "doc-checks")
        assert "pytest -q tests/test_documentation_contract.py --no-cov -rA" in script
        assert "python scripts/check_doc_classification.py" in script
        assert "python scripts/check_boundary.py" in script
        assert script.count("test_documentation_contract.py") == 1
        assert script.count("check_doc_classification.py") == 1
        assert script.count("check_boundary.py") == 1

    def test_anchor_gate_absent_from_ci(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """anchor_gate.py（Linear 回链锚）禁止接入 lane 面——ci.yml 全文零出现。"""
        raw = CI_YML.read_text(encoding="utf-8")
        assert "anchor_gate" not in raw, (
            "anchor_gate 是 Linear 回链锚（闸1 Q3 禁令），不得混入 doc-lane 检查面"
        )

    def test_job_runner_and_permissions(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        job = ci_jobs["doc-checks"]
        assert job.get("runs-on") == ["pve-linux"], "doc-checks 必须跑私有自建池（与全 CI 一致）"
        assert job.get("permissions") == {"contents": "read"}, (
            "doc-checks 必须 contents:read 最小权限（checkout 面即可）"
        )
        assert job.get("continue-on-error") is None, "doc-checks 禁 continue-on-error"

    def test_job_carries_workspace_guard_and_venv(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """与其他执行 job 同构：sparse 残留排毒＋per-run venv。"""
        steps = ci_jobs["doc-checks"].get("steps") or []
        uses = [str(s.get("uses", "")) for s in steps if isinstance(s, dict)]
        assert any(u.startswith("./.github/actions/setup-venv") for u in uses), (
            "doc-checks 缺 setup-venv（per-run 隔离惯例）"
        )
        script = _job_run_script(ci_jobs, "doc-checks")
        assert "core.sparseCheckout" in script, "doc-checks 缺 workspace guard 排毒步"

    def test_job_has_report_workdir_step(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        steps = ci_jobs["doc-checks"].get("steps") or []
        report = [
            s
            for s in steps
            if isinstance(s, dict)
            and str(s.get("uses", "")).startswith("./.github/actions/report-workdir-size")
        ]
        assert len(report) == 1, "doc-checks 缺 report-workdir-and-mem 计量步（全 job 惯例）"


class TestGateTestsLaneProbe:
    """gate-tests job 内 doc-lane 判定步（F1 模块复用，fail-closed）。"""

    def test_adjudication_step_present(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        probe = [
            s
            for s in (ci_jobs["gate-tests"].get("steps") or [])
            if isinstance(s, dict) and s.get("id") == "doc_lane"
        ]
        assert len(probe) == 1, "gate-tests 必须恰含一个 id=doc_lane 判定步"
        assert "if" not in probe[0], "判定步必须无条件跑（判不出的面一律回全量门）"

    def test_probe_uses_f1_module_name_status_mode(
        self, ci_jobs: dict[str, dict[str, Any]]
    ) -> None:
        probe = next(
            s
            for s in ci_jobs["gate-tests"].get("steps") or []
            if isinstance(s, dict) and s.get("id") == "doc_lane"
        )
        script = str(probe["run"])
        assert "scripts/check_doc_lane.py" in script, "判定必须复用 F1 模块（不内联白名单）"
        assert "--name-status" in script, "CI 端探测必须走 raw pathspec 模式"

    def test_probe_raw_pathspec_merge_base(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """#523 教训：raw pathspec 探测（git diff -z --name-status vs merge-base）。"""
        probe = next(
            s
            for s in ci_jobs["gate-tests"].get("steps") or []
            if isinstance(s, dict) and s.get("id") == "doc_lane"
        )
        script = str(probe["run"])
        assert "git diff -z --name-status" in script
        assert "git merge-base origin/main HEAD" in script

    def test_probe_fail_closed_exact_marker_match(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """probe 必须 fail-closed：默认 full，仅整行精确命中 lane 标记才判 lane。"""
        probe = next(
            s
            for s in ci_jobs["gate-tests"].get("steps") or []
            if isinstance(s, dict) and s.get("id") == "doc_lane"
        )
        script = str(probe["run"])
        assert "set -euo pipefail" in script, "probe 步必须 fail-closed shell"
        assert "LANE=false" in script, "probe 默认必须 full（fail-closed 初始态）"
        assert LANE_MARKER_EXACT in script, (
            f"probe 必须以整行精确匹配 {LANE_MARKER_EXACT!r} 判 lane"
        )

    def test_probe_publishes_step_output(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        probe = next(
            s
            for s in ci_jobs["gate-tests"].get("steps") or []
            if isinstance(s, dict) and s.get("id") == "doc_lane"
        )
        script = str(probe["run"])
        assert "GITHUB_OUTPUT" in script, "判定结果必须落 step output（门步 if 消费）"
        assert "lane=$LANE" in script

    def test_gate_tests_checkout_full_history(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """merge-base 探测依赖全量历史：gate-tests checkout 必须 fetch-depth: 0。"""
        steps = ci_jobs["gate-tests"].get("steps") or []
        checkouts = [
            s
            for s in steps
            if isinstance(s, dict) and str(s.get("uses", "")).startswith("actions/checkout")
        ]
        assert len(checkouts) == 1
        with_block = checkouts[0].get("with") or {}
        assert with_block.get("fetch-depth") == 0, (
            "gate-tests checkout 需 fetch-depth: 0（doc-lane merge-base 探测）"
        )

    def test_gate_tests_topology_unchanged(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """gate-tests 无 needs（拓扑零增量：lane 判定在 job 内自含）。"""
        assert "needs" not in ci_jobs["gate-tests"], (
            "gate-tests 不得引入 needs（lane 判定 job 内自含，拓扑与现行一致）"
        )


class TestSubstrateLightPath:
    """substrate-gate-suite 轻路径：lane PR 跳重测试＋留痕；非 lane 比特级不变。"""

    def _carrying_steps(self, ci_jobs: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for step in _steps_with_run(ci_jobs, "gate-tests"):
            run = str(step["run"])
            for gate in GATE_COMMANDS:
                if gate in run:
                    found[gate] = step
        return found

    def test_all_five_gates_present_under_lane_off(
        self, ci_jobs: dict[str, dict[str, Any]]
    ) -> None:
        """五道门全在场且各自恰好挂 lane 关（非 lane 路径全量执行）。"""
        carrying = self._carrying_steps(ci_jobs)
        assert set(carrying) == set(GATE_COMMANDS), (
            f"五道门步缺失或重复：{sorted(set(GATE_COMMANDS) - set(carrying))}"
        )
        for gate, step in carrying.items():
            assert _norm_if(step) == LANE_OFF_IF, (
                f"{gate} 的步级 if 必须恰为 lane 关 {LANE_OFF_IF!r}，实际：{_norm_if(step)!r}"
            )

    def test_lane_off_condition_has_no_context_gate(
        self, ci_jobs: dict[str, dict[str, Any]]
    ) -> None:
        for step in _steps_with_run(ci_jobs, "gate-tests"):
            expr = _norm_if(step)
            if "doc_lane.outputs.lane" in expr:
                for needle in CONTEXT_GATE_NEEDLES:
                    assert needle not in expr, (
                        f"lane 条件式携带上下文门特征 {needle!r}（标签面零容忍）"
                    )

    def test_non_lane_gate_commands_bit_identical(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """零回归锚（VAL-REG-001）：五道门命令行与现行 main 逐字节一致，
        lane 关只决定「是否执行」，不改写命令本身。"""
        carrying = self._carrying_steps(ci_jobs)
        for gate in GATE_COMMANDS:
            run = str(carrying[gate]["run"])
            assert gate in run and run.strip() == gate, (
                f"{gate} 命令行被改写（非 lane 路径必须比特级不变）：{run!r}"
            )

    def test_lightpath_aggregation_step(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """lane 留痕步：lane=true 才渲染；显式留痕 DOC_LANE；无 else 分支
        （非 lane 输出面比特级不变）；禁 continue-on-error。"""
        publish = [s for s in _steps_with_run(ci_jobs, "gate-tests") if _norm_if(s) == LANE_ON_IF]
        assert len(publish) == 1, "gate-tests 必须恰含一个 lane 留痕步（lane==true）"
        step = publish[0]
        script = str(step["run"])
        assert "DOC_LANE=lane" in script, "留痕步必须打 DOC_LANE=lane 日志标记"
        assert "else" not in script, "留痕步不得有 else 分支（非 lane 不渲染任何输出）"
        assert step.get("continue-on-error") is None
        assert "continue-on-error" not in script

    def test_lane_skip_disclosed_not_masked(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """反假绿锚：五个门步无 continue-on-error、留痕步无失败吸收——lane 跳
        过只在日志留痕层披露，required check 结论仍由 job 显式产出。"""
        for step in _steps_with_run(ci_jobs, "gate-tests"):
            assert step.get("continue-on-error") is None, (
                f"gate-tests 步骤 {step.get('name', '?')} 禁止 continue-on-error"
            )


class TestDagContractSync:
    """DAG 契约白名单必须与 ci.yml 新步级 if 同步登记（TestCarrierStepIfWhitelist
    的 seen == allowed 精确集合比较依赖两侧同批更新）。"""

    DAG_CONTRACT = REPO_ROOT / "tests" / "test_merge_dependency_dag_contract.py"

    def test_whitelist_registers_both_lane_expressions(self) -> None:
        dag_src = self.DAG_CONTRACT.read_text(encoding="utf-8")
        assert LANE_OFF_IF in dag_src, (
            "DAG 契约 STEP_IF_ALLOWED_BY_JOB 未登记 lane 关（门步 if 精确集合比对将红）"
        )
        assert LANE_ON_IF in dag_src, "DAG 契约未登记 lane 留痕步 if（精确集合比对将红）"


class TestStructureSnapshotSync:
    """ci 结构契约的 EXPECTED_JOBS 快照必须同步纳入 doc-checks
    （test_expected_job_set_present 的精确集合比对依赖同批更新）。"""

    STRUCTURE_CONTRACT = REPO_ROOT / "tests" / "test_ci_structure_contract.py"

    def test_expected_jobs_snapshot_includes_doc_checks(self) -> None:
        src = self.STRUCTURE_CONTRACT.read_text(encoding="utf-8")
        assert '"doc-checks",' in src, "EXPECTED_JOBS 快照未同步 doc-checks（job 集合精确匹配将红）"


class TestCiOkAggregation:
    """ci-ok 最小增量：needs＋一行 success-only 判定；现行面比特级不变。"""

    def test_ci_ok_needs_exact_set(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        needs = set(ci_jobs["ci-ok"].get("needs") or [])
        assert needs == CI_OK_NEEDS_EXACT, (
            f"ci-ok needs 必须恰为现行十 job＋doc-checks：差集 {needs ^ CI_OK_NEEDS_EXACT}"
        )

    def test_legacy_enforcement_lines_byte_identical(
        self, ci_jobs: dict[str, dict[str, Any]]
    ) -> None:
        script = _job_run_script(ci_jobs, "ci-ok")
        for job in CI_OK_LEGACY_JOBS:
            expected = (
                f'[[ "${{{{ needs.{job}.result }}}}" == "success" ]] '
                f'|| {{ echo "FAIL: {job}"; FAILED=1; }}'
            )
            assert expected in script, f"ci-ok 现行判定行漂移：{job}"

    def test_doc_checks_enforcement_line_success_only(
        self, ci_jobs: dict[str, dict[str, Any]]
    ) -> None:
        script = _job_run_script(ci_jobs, "ci-ok")
        expected = (
            '[[ "${{ needs.doc-checks.result }}" == "success" ]] '
            '|| { echo "FAIL: doc-checks"; FAILED=1; }'
        )
        assert expected in script, "ci-ok 缺 doc-checks success-only 判定行"

    def test_no_skipped_tolerance_in_ci_ok(self, ci_jobs: dict[str, dict[str, Any]]) -> None:
        """反假绿锚（#358/#372）：ci-ok 逐项判定行零 skipped 容忍——doc-checks
        判定不得引入 SKIPPED≡通过 形态（全 PR 恒真跑使 skip 面不存在）。
        只扫判定行本体（`needs.<job>.result` 判定模式），不扫注释散文。"""
        script = _job_run_script(ci_jobs, "ci-ok")
        result_lines = [
            line for line in script.splitlines() if "needs." in line and ".result" in line
        ]
        assert result_lines, "ci-ok needs 门判定行缺失"
        tolerant = [
            line
            for line in result_lines
            if "skipped" in line and "!= " not in line  # 容忍向判定（skipped 放行形）
        ]
        assert not tolerant, f"ci-ok 判定行出现 skipped 容忍形（假绿面）: {tolerant}"

    def test_doc_checks_line_in_needs_gate_step_not_zero_red_step(
        self, ci_jobs: dict[str, dict[str, Any]]
    ) -> None:
        """新增判定行必须落在首步 needs 门内（先红先退），不得移入零红扫描步。"""
        steps = _steps_with_run(ci_jobs, "ci-ok")
        needs_gate = str(steps[0]["run"])
        assert "needs.doc-checks.result" in needs_gate, (
            "doc-checks 判定必须位于首步 needs 门（先红先退语义）"
        )


class TestTriggerSurfaceRegression:
    """触发面零 paths filter（test_workflow_permissions_contract 禁区不触碰，
    本 feature 自证不引入）。"""

    def test_ci_triggers_have_no_paths_filters(self) -> None:
        doc = yaml.safe_load(CI_YML.read_text(encoding="utf-8"))
        triggers = doc.get(True) or doc.get("on") or {}
        assert isinstance(triggers, dict)
        for event_name, event_config in triggers.items():
            if not isinstance(event_config, dict):
                continue
            assert "paths" not in event_config, f"trigger {event_name} 出现 paths filter"
            assert "paths-ignore" not in event_config, (
                f"trigger {event_name} 出现 paths-ignore filter"
            )
