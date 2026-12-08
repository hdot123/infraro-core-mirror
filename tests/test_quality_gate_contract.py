"""Quality Gate workflow structure contract (governance mission M1, VAL-CORE-002).

2026-10-25 pipeline cutover (FINAL-PLAN §1.2 / §2 QG):

* CI/QA ``workflow_run`` completed 双触发 + 单次判定（删 200×30s 轮询）
* 三出口：NOT_READY / FAILURE / SUCCESS；未齐禁 skipped / 假 success
* check 显示名仍为 ``quality-gate``；substrate-gate-suite 仍由 CI 产出（本文件不产）
* concurrency 组键含 PR 号、禁回落 head_branch/main
* NOT_READY 时 PR 不得因 quality-gate 变 CLEAN（failure 承载未齐）
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.script_module_helpers import load_script_module

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
QG_YML = REPO_ROOT / ".github/workflows/quality-gate.yml"
JUDGE_PY = REPO_ROOT / "scripts/quality_gate_judge.py"

# judge 步把供给判官写死在全局路径 /tmp/quality_gate_judge_main.py（步骤文本
# 锚，禁改）——重放并发跑（xdist 多 worker / 同机多进程）时一个 worker 的
# cp 截断写与另一 worker 的 python3 读竞争＝判官文件半写 SyntaxError →
# missing_qg_result_line 假红（本地 -n 4 活体）。重放临界区经文件锁全机
# 串行化（锁文件放判官路径旁，与步骤同位 /tmp；跨进程有效）。
_REPLAY_LOCK_DIR = Path(tempfile.gettempdir()) / "quality_gate_judge_main.py.replay-lock"


@contextlib.contextmanager
def _judge_supply_exclusive() -> Iterator[None]:
    _REPLAY_LOCK_DIR.parent.mkdir(parents=True, exist_ok=True)
    with open(_REPLAY_LOCK_DIR, "w", encoding="utf-8") as lock_fd:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)


@pytest.fixture(scope="module")
def qg_doc() -> dict[str, Any]:
    doc = yaml.safe_load(QG_YML.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "quality-gate.yml 必须是 YAML mapping"
    return doc


@pytest.fixture(scope="module")
def qg_raw() -> str:
    return QG_YML.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def qg_script(qg_doc: dict[str, Any]) -> str:
    """拼接 quality-gate job 全部 run 步骤脚本文本。"""
    jobs = qg_doc.get("jobs")
    assert isinstance(jobs, dict) and "quality-gate" in jobs, "必须有 quality-gate job"
    steps = jobs["quality-gate"].get("steps") or []
    runs = [str(step["run"]) for step in steps if "run" in step]
    assert runs, "quality-gate job 必须包含至少一个 run 步骤"
    return "\n".join(runs)


@pytest.fixture(scope="module")
def judge_mod():
    return load_script_module(JUDGE_PY, "quality_gate_judge_contract")


def qg_doc_fn() -> dict[str, Any]:
    """活文件解析（函数面：TestWrLegLaneSupply 重放类用，非 fixture）。"""
    doc = yaml.safe_load(QG_YML.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "quality-gate.yml 必须是 YAML mapping"
    return doc


def _parse_github_output(path: Path) -> dict[str, str]:
    """GITHUB_OUTPUT 行面解析（key=value 帧）。"""
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            result[key] = value
    return result


def _run(name: str, status: str, conclusion: str | None, run_id: int = 1) -> dict[str, Any]:
    return {"id": run_id, "name": name, "status": status, "conclusion": conclusion}


# wr 腿重放面常量：供给拉取 ref=事件负载默认分支（DEFAULT_BRANCH 值）、仓域。
_WR_MAIN_REF = "main"
_WR_REPO = "hdot123/infraro-core"


class TestQualityGateNaming:
    def test_workflow_name(self, qg_doc: dict[str, Any]) -> None:
        assert qg_doc["name"] == "Quality Gate"

    def test_check_context_is_quality_gate(self, qg_doc: dict[str, Any]) -> None:
        """job key 与显示名都是 quality-gate —— ruleset required context 精确匹配。"""
        job = qg_doc["jobs"]["quality-gate"]
        assert job.get("name") == "quality-gate", (
            "job 显示名必须字节级为 quality-gate（ruleset required context 按显示名匹配，"
            "改名 = 永久 pending 阻断合并）"
        )


class TestQualityGateTriggers:
    def test_ci_qa_workflow_run_dual_trigger(self, qg_doc: dict[str, Any]) -> None:
        """CI/QA completed + 过渡 pull_request；禁 push / 长轮询。"""
        triggers = qg_doc.get(True) or qg_doc.get("on") or {}
        assert "workflow_run" in triggers, "必须有 workflow_run 触发"
        wr = triggers["workflow_run"]
        assert set(wr.get("workflows") or []) == {"CI", "QA"}
        assert wr.get("types") == ["completed"]
        # #451 鸡生蛋：workflow_run 读 main YAML；cutover 前须双持 pull_request
        # 用 PR-head YAML 铸造同名 check（单次判定，非 200×30s 长轮询）。
        assert "pull_request" in triggers, "过渡双持：pull_request 铸造 quality-gate"
        pr = triggers["pull_request"]
        assert set(pr.get("types") or []) >= {
            "opened",
            "synchronize",
            "reopened",
            "ready_for_review",
        }
        assert "push" not in triggers, "push 面由 CI workflow_run 覆盖，禁止重复触发"

    def test_no_paths_filter(self, qg_doc: dict[str, Any]) -> None:
        triggers = qg_doc.get(True) or qg_doc.get("on") or {}
        for _event, config in triggers.items():
            if isinstance(config, dict):
                assert "paths" not in config
                assert "paths-ignore" not in config

    def test_not_reusable_workflow_call(self, qg_doc: dict[str, Any]) -> None:
        triggers = qg_doc.get(True) or qg_doc.get("on") or {}
        assert "workflow_call" not in triggers


class TestQualityGateSingleShot:
    def test_no_long_poll_loop(self, qg_script: str, qg_raw: str) -> None:
        """禁 200×30s 轮询（judge 内有界轮询面除外：等待逻辑在 judge 脚本
        内，workflow 脚本零 shell sleep——F3 终局采样经 --wait-budget-seconds
        有界预算承载，非 legacy MAX_ATTEMPTS 循环）。"""
        assert "MAX_ATTEMPTS" not in qg_script
        assert "MAX_ATTEMPTS" not in qg_raw
        assert "for attempt in" not in qg_script
        assert "sleep " not in qg_script
        assert "quality_gate_judge.py" in qg_script

    def test_judge_helper_exists(self) -> None:
        assert JUDGE_PY.is_file(), "scripts/quality_gate_judge.py 必须存在（单次判定真源）"


class TestQualityGateAggregationSurface:
    def test_aggregates_ci_ok_and_substrate(self, qg_script: str) -> None:
        judge = JUDGE_PY.read_text(encoding="utf-8")
        assert "ci-ok" in judge
        assert "substrate-gate-suite" in judge
        assert "quality_gate_judge.py" in qg_script

    def test_qa_surface_pr_only(self, judge_mod) -> None:
        assert "qa-ok" in judge_mod.expected_checks_for("pull_request")
        assert "qa-ok" not in judge_mod.expected_checks_for("push")

    def test_droid_review_not_in_surface(self) -> None:
        judge = JUDGE_PY.read_text(encoding="utf-8")
        assert 'PR_EXPECTED = ("ci-ok", "substrate-gate-suite", "qa-ok")' in judge
        assert "droid-review" not in judge.split("PR_EXPECTED", 1)[1].split("PUSH_EXPECTED", 1)[0]

    def test_three_outcomes_structured(self, qg_script: str) -> None:
        judge = JUDGE_PY.read_text(encoding="utf-8")
        for outcome in ("SUCCESS", "NOT_READY", "FAILURE"):
            assert f'"{outcome}"' in judge
        assert "QG_RESULT=" in judge
        assert "QG_RESULT=" in qg_script


class TestQualityGateNotReadyFailClosed:
    """F3 改锁（doc-lane mission 2026-11-20，VAL-QG-001/003/004＋VAL-GUARD-001）：
    NOT_READY 语义从「即时 failure」改为「有界等待 → 耗尽 neutral 留痕」。

    病根：单发快照在 peer 未终局时把过渡帧当红发（#784 run 44706998700、
    #490 五连假红）。新语义三段：非终态帧不判红（等待至终态或预算耗尽）→
    耗尽 conclusion=neutral ＋ PENDING_TIMEOUT 留痕（非红非绿，unlock-rerun
    上限 3 ＋ CI/QA workflow_run 链补终判）→ 终态 failure 照判照拦（真红
    不被等待掩盖）。反假绿双锚不弱化：board-sync 合并判定只认 success
    （neutral 不溜合，board_sync_parse 契约锁）＋ skipped 仍禁止。
    """

    def test_not_ready_is_exit_one_not_skip(self, qg_doc: dict[str, Any], qg_script: str) -> None:
        """未齐必须进程失败（承载非绿出口）；禁 jobs.*.if 把未齐落成 skipped。"""
        job = qg_doc["jobs"]["quality-gate"]
        job_if = str(job.get("if") or "")
        assert "NOT_READY" not in job_if
        assert "JUDGE_RC" in qg_script
        assert 'exit "$JUDGE_RC"' in qg_script

    def test_timeout_carries_neutral_not_false_red(self, qg_script: str) -> None:
        """等待耗尽 → check conclusion=neutral ＋ PENDING_TIMEOUT 留痕；
        NOT_READY 不得再映射 failure 假红（原 :205 锚的语义替换，非弱化：
        非红非绿由 neutral 承载，双锚在合并面继续防假绿）。"""
        assert "NOT_READY) CHECK_CONCLUSION=neutral" in qg_script
        assert "PENDING_TIMEOUT" in qg_script
        assert "NOT_READY) CHECK_CONCLUSION=failure" not in qg_script, (
            "NOT_READY 不得再落 failure（时序型假红病根，#784/#490）"
        )

    def test_success_and_failure_mapping_preserved(self, qg_script: str) -> None:
        """终态语义不动：success→success；FAILURE 真红→failure 照判照拦。"""
        assert "SUCCESS) CHECK_CONCLUSION=success" in qg_script
        assert '"quality-gate"' in qg_script

    def test_await_lands_cancelled_on_pr_leg(self, qg_doc: dict[str, Any], qg_script: str) -> None:
        """PR 腿原生 check 无 neutral 可写：等待耗尽 → judge 打 PENDING_TIMEOUT
        标记后 cancel 本 run，原生 check 落 cancelled（非红非绿，禁 skipped）；
        wr 腿走 Checks API neutral 承载（F3 wr legs POST neutral）。"""
        job_perms = qg_doc["jobs"]["quality-gate"].get("permissions", {})
        assert job_perms.get("actions") == "write", "PR 腿取消 run 须 actions: write 权限"
        assert "CANCEL_ON_PENDING" in qg_script
        assert "actions/runs/${RUN_ID}/cancel" in qg_script
        assert "gh api --method PATCH" not in qg_script

    def test_pull_request_skips_checks_api_write(self, qg_script: str) -> None:
        """pull_request 面禁 PATCH Actions 自建 check（403）；由原生 job 出口承载。"""
        assert '[ "$EVENT_NAME" = "pull_request" ]' in qg_script
        assert "skip Checks API write" in qg_script
        assert "gh api --method PATCH" not in qg_script
        assert "gh api --method POST" in qg_script  # workflow_run 仍 POST 到 head

    def test_not_ready_cannot_mark_pr_clean(self, judge_mod) -> None:
        """契约锁：预算耗尽 NOT_READY/PENDING_TIMEOUT → exit 1 且 check
        conclusion 非 success 非 skipped（非红非绿也不得假绿）。"""
        result = judge_mod.judge_gates(
            expected=("ci-ok", "substrate-gate-suite", "qa-ok"),
            check_runs=[
                {"id": 1, "name": "ci-ok", "status": "completed", "conclusion": "success"},
                {
                    "id": 2,
                    "name": "substrate-gate-suite",
                    "status": "completed",
                    "conclusion": "success",
                },
            ],
        )
        assert result["outcome"] == "NOT_READY"
        assert judge_mod.outcome_exit_code(result["outcome"]) == 1
        check_conclusion = {
            "SUCCESS": "success",
            "NOT_READY": "neutral",
            "FAILURE": "failure",
        }[result["outcome"]]
        assert check_conclusion not in {"success", "skipped"}

    def test_lane_supply_fetched_from_default_branch(self, qg_script: str) -> None:
        """lane 判定面与 judge 同款 P8-M6 形态：PR 语境 contents API 从默认
        分支单文件拉 check_doc_lane.py（反自判），供给损坏 fail-closed 回
        full（不进 lane 假面）。"""
        assert "contents/scripts/check_doc_lane.py" in qg_script
        assert "fail-closed" in qg_script

    def test_lane_peer_fork_wiring(self, qg_script: str) -> None:
        """lane 分叉接线：--lane-script 供给进 judge 调用行；判定只在
        pull_request 语境（push/wr push 语境不判 lane，零回归）；cutover 窗口
        防护——main 同源判官缺 lane 旗标时零旗标跑（强喂旧判官=argparse exit 2
        无 QG_RESULT 假红），判官合入 main 后旗标自动接通。"""
        assert "--lane-script" in qg_script
        assert '[ "$EVENT_NAME" = "pull_request" ]' in qg_script
        assert 'grep -q "lane-script" "$JUDGE_PY"' in qg_script


class TestWrLegLaneSupply:
    """F6 第二轮发现（f6c，实现缺陷 2）：wr 腿 lane 供给缺口。

    病根：judge 步 LANE_ARGS 供给块以 ``EVENT_NAME = "pull_request"`` 网门
    （EVENT_NAME 是本 workflow 自身触发名）——workflow_run 语境恒走不进
    供给块，判官零探测、wr 腿 QG_RESULT 恒 ``lane=full``（#818 wr run
    44930021735 日志 ``lane 判定=<full 缺省>`` 活体）。lane peer 分叉在
    终局真值承载腿缺位（违 VAL-LANE-005）：纯 doc PR 若终判只由 wr 腿
    承载，将按 full 全闸 peer 集采样——更严面（无假绿/无溜合），但纯
    doc PR 会被无关代码红拦（病根②终局腿残留）。

    修法（一线改）：供给网门改 ``UPSTREAM_EVENT = "pull_request"``——
    PR 腿该变量恒钉 pull_request（行为比特级不变）；wr 腿＝上游事件
    （workflow_run.event），上游 pull_request 的 wr run 同款 main 同源
    拉取供给，上游 push（CI/QA push-run）语境不供给（push 面零变化，
    判官 push 语境本就不消费 lane）。
    """

    def _judge_step(self) -> dict[str, Any]:
        steps = self._quality_gate_steps()
        return next(s for s in steps if s.get("id") == "judge")

    def _quality_gate_steps(self) -> list[dict[str, Any]]:
        jobs = qg_doc_fn()["jobs"]
        steps = jobs["quality-gate"].get("steps") or []
        assert steps, "quality-gate job 必须包含步骤"
        return list(steps)

    def test_supply_gate_covers_wr_pull_request_context(self, qg_script: str) -> None:
        """供给块网门必须覆盖 wr 腿 pull_request 上游语境（UPSTREAM_EVENT
        锚点）：PR 腿钉死值不变、wr 腿带上游 pull_request。"""
        assert '[ "$UPSTREAM_EVENT" = "pull_request" ]' in qg_script

    def test_supply_gate_not_event_name_gated(self, qg_script: str) -> None:
        """供给块不得再以 EVENT_NAME 网门：EVENT_NAME 描述本 workflow 自身
        触发（workflow_run 语境永远 workflow_run）＝wr 腿恒缺供给的病根面。
        EVENT_NAME 网门仍合法存在于供给块之外（judge main 同源供给＝PR 腿
        merge-ref 反自判面、neutral 落地开关＝PR 腿承载面、Checks API 写
        跳过＝PR 腿原生出口）——断言域＝供给块区间（LANE_ARGS=() 起，至
        judge 调用行止）。"""
        script = self._judge_step().get("run") or ""
        start = script.index("LANE_ARGS=()")
        end = script.index("JUDGE_OUT=")
        supply_span = script[start:end]
        assert '[ "$EVENT_NAME" = "pull_request" ]' not in supply_span, (
            "LANE_ARGS 供给块仍以 EVENT_NAME 网门（wr 腿 lane 供给缺口病根未除）"
        )
        assert '[ "$UPSTREAM_EVENT" = "pull_request" ]' in supply_span
        # 供给块外 EVENT_NAME 网门现存面不回收（P8-M6/承载面零变化锚）。
        assert '[ "$EVENT_NAME" = "pull_request" ]' in script

    def test_wr_supply_uses_same_main_source_fetch(self, qg_script: str) -> None:
        """wr 腿供给同款 main 同源形态（contents API＋语法完整性闸＋cutover
        窗口旗标探测）——供给块对 PR/wr 两腿共用一份，不得复制分叉。"""
        assert qg_script.count("contents/scripts/check_doc_lane.py") == 1, (
            "lane 判定器供给面必须单点（两腿共用一份供给块，防分叉漂移）"
        )
        assert 'grep -q "lane-script" "$JUDGE_PY"' in qg_script
        assert "ast.parse" in qg_script

    def test_push_upstream_context_gets_no_lane_supply(self, qg_script: str) -> None:
        """push 面零回归（VAL-REG-001 语义锚）：上游 push 语境不供给
        --lane-script；判官 expected_checks_for 的 push 语境本就不消费
        lane（lane="lane" 仍回全闸三 peer），供给面收口即闭环。"""
        assert '[ "$UPSTREAM_EVENT" = "pull_request" ]' in qg_script, (
            "供给唯一锚=UPSTREAM_EVENT；无别的语境面给 push 供 lane 线"
        )

    def _replay_judge_step(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        *,
        event_name: str,
        upstream_event: str,
        checks: list[dict[str, Any]],
    ) -> tuple[subprocess.CompletedProcess[str], Path]:
        """重放 quality-gate job judge 步（yaml.safe_load 活文件提取，无
        recorded copy，步骤文本零改动）。gh shim 按 API 面分流：

        * contents 拉取（ref=main）→ 判官＝真树源码原样＋网络面→单测接口
          的 argv 映射尾块（--check-runs-json 跳 Checks API fetch＋
          PR_NUMBER_HINT 直通跳 resolve HTTP——判官自身单测接口字面，无打
          补丁；lane 探测/分叉/三出口/退出码全真）；判定器＝真树
          check_doc_lane.py（gh shim 供 pr view 清单）；
        * wr 腿 ``check-runs`` POST（承载面真调用）→ 记录 201；
        * 其余调用 exit 127（unexpected＝本语境不该出现的调用面）。
        * PR 腿 merge-ref 判官拉取在本重放语境不存在（重放 shims 的
          contents 面仅认 main）——语境面分叉由 yaml 断言锚定，重放不重复。

        网络面零触达（无 token 出境/无外部 API）。bash 3.2（macOS 开发机）
        /bash 5（Ubuntu runner）空数组 set -u 行为分叉——步骤文本须用
        ${LANE_ARGS[@]+…} 防卸式展开，重放双平台同语义。
        """
        gh_log = tmp_path / "gh-calls.log"
        # 判官隔网包装＝gh shim 对 contents 拉取的应答体：真判官源码原样
        # ＋尾块 __main__ 面换桥（原 ``sys.exit(main())`` 直接吃 workflow
        # argv＝网络面 401 活体；桥＝把步骤组装的真 argv 映射到判官自身
        # 单测接口——--check-runs-json 跳 Checks API fetch＋PR_NUMBER_HINT
        # 直通跳 resolve HTTP。lane 探测/分叉/三出口/退出码全走真判官代
        # 码）。尾块字面漂移即 fail-loud（判官入口面变更须同步本桥）。
        judge_src = (REPO_ROOT / "scripts" / "quality_gate_judge.py").read_text(encoding="utf-8")
        entry_suffix = 'if __name__ == "__main__":\n    sys.exit(main())\n'
        assert judge_src.endswith(entry_suffix), (
            "判官源码尾块 __main__ 面漂移——重放桥须同步（fail-loud）"
        )
        judge_under_replay = tmp_path / "judge-under-replay.py"
        judge_under_replay.write_text(
            judge_src[: -len(entry_suffix)] + "\n\n" + "def _replay_argv_bridge() -> int:\n"
            "    import os\n"
            "    argv = sys.argv[1:]\n"
            "\n"
            "    def _opt(name, default=''):\n"
            "        # 步骤真 argv 含旗标（--resolve-pr 无值）——值查找须越过旗标\n"
            "        # 面（dict 配对式解析会整体错位，lane 线即丢）。\n"
            "        if name not in argv:\n"
            "            return default\n"
            "        i = argv.index(name)\n"
            "        if i + 1 < len(argv) and not argv[i + 1].startswith('--'):\n"
            "            return argv[i + 1]\n"
            "        return default\n"
            "\n"
            "    bridge = [\n"
            "        '--upstream-event', _opt('--upstream-event', 'pull_request'),\n"
            "        '--pr-number-hint', _opt('--pr-number-hint'),\n"
            "        '--head-sha', _opt('--head-sha'),\n"
            "        '--check-runs-json', os.environ['QG_CHECK_RUNS_JSON'],\n"
            "    ]\n"
            "    if '--lane-script' in argv:\n"
            "        bridge += ['--lane-script', _opt('--lane-script')]\n"
            "    return main(bridge)\n"
            "\n"
            'if __name__ == "__main__":\n'
            "    sys.exit(_replay_argv_bridge())\n",
            encoding="utf-8",
        )
        gh_shim = tmp_path / "gh"
        gh_shim.write_text(
            "#!/bin/bash\n"
            f'printf "%s\\n" "$*" >> "{gh_log}"\n'
            'case "$*" in\n'
            f'*"contents/scripts/quality_gate_judge.py?ref={_WR_MAIN_REF}"*)\n'
            '  cat "$QG_JUDGE_REPLAY_SRC" ; exit 0 ;;\n'
            f'*"contents/scripts/check_doc_lane.py?ref={_WR_MAIN_REF}"*)\n'
            '  cat "$QG_LANE_SRC" ; exit 0 ;;\n'
            '*"contents/"*)\n'
            '  echo "gh: unexpected contents ref (fail-closed)" >&2 ; exit 1 ;;\n'
            '*"pr view"*"--json files"*)\n'
            "  printf '%s' \"$QG_PR_FILES_JSON\" ; exit 0 ;;\n"
            '*"check-runs"*)\n'
            '  printf "%s\\n" "$*" >> "' + str(tmp_path / "check-runs-post.log") + '"\n'
            # 步骤侧经 ``echo | gh api --input -`` 管道喂本分支 stdin：真 gh
            # 应答前读尽 stdin，shim 不读先退＝写端 SIGPIPE（管道 exit 141，
            # CI -n 4 两轮实证 flake）——应答前排干 stdin 对齐真 gh 消费面。
            "  cat >/dev/null\n"
            "  printf '{\"id\": 999}\\n'\n"
            "  exit 0 ;;\n"
            "*)\n"
            '  echo "gh: unexpected call" >&2 ; exit 127 ;;\n'
            "esac\n",
            encoding="utf-8",
        )
        gh_shim.chmod(0o755)
        monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ.get('PATH', '')}")

        checks_json = tmp_path / "checks.json"
        checks_json.write_text(json.dumps({"check_runs": checks}), encoding="utf-8")
        gh_output = tmp_path / "github-output.txt"
        gh_env = tmp_path / "github-env.txt"
        gh_summary = tmp_path / "step-summary.md"
        env = {
            "PATH": f"{tmp_path}{os.pathsep}{os.environ.get('PATH', '')}",
            "HOME": str(tmp_path),
            "GITHUB_OUTPUT": str(gh_output),
            "GITHUB_ENV": str(gh_env),
            "GITHUB_STEP_SUMMARY": str(gh_summary),
            "REPOSITORY": _WR_REPO,
            "DEFAULT_BRANCH": _WR_MAIN_REF,
            "EVENT_NAME": event_name,
            "UPSTREAM_EVENT": upstream_event,
            "HEAD_SHA": "4dd995dbeef",
            "PR_NUMBER_HINT": "818",
            "TRIGGER_WORKFLOW": "CI",
            "TRIGGER_CONCLUSION": "success",
            "TRIGGER_RUN_ID": "44930021735",
            "GITHUB_RUN_ID": "987654321",
            "GH_TOKEN": "shim-token",
            "GITHUB_TOKEN": "shim-token",
            "QG_JUDGE_REPLAY_SRC": str(judge_under_replay),
            "QG_LANE_SRC": str(REPO_ROOT / "scripts" / "check_doc_lane.py"),
            "QG_PR_FILES_JSON": json.dumps(
                {"files": [{"path": "docs/only.md", "changeType": "ADDED"}]}
            ),
            "QG_CHECK_RUNS_JSON": str(checks_json),
            "GITHUB_REPOSITORY": _WR_REPO,
        }
        # 沙盒工作树＝wr 腿 ``cp scripts/quality_gate_judge.py $JUDGE_PY``
        # 供给源：生产语义（wr 腿 checkout=default-branch tip，工作树即判官
        # 本体）镜像——沙盒放置判官隔网版（网络面→单测接口桥），步骤文本
        # 零改动。cwd=沙盒根（wr 腿 cp 相对路径解析面）。
        worktree = tmp_path / "worktree"
        (worktree / "scripts").mkdir(parents=True)
        (worktree / "scripts" / "quality_gate_judge.py").write_text(
            judge_under_replay.read_text(encoding="utf-8"), encoding="utf-8"
        )
        monkeypatch.chdir(worktree)
        # 步骤文本把供给判官落死在全局 /tmp 路径（锚禁改）——重放 bash 步
        # 全程持锁，跨 worker/进程串行化（防 cp 截断写×python3 读半写竞争）。
        with _judge_supply_exclusive():
            proc = subprocess.run(
                ["bash", "-c", str(self._judge_step()["run"])],
                capture_output=True,
                text=True,
                timeout=60,
                env=env,
                cwd=worktree,
            )
        return proc, gh_output

    def test_wr_leg_replay_supplies_lane_and_judges_lane_peer(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """wr×pull_request 语境重放（f6c 回归锚，修复前本用例红——供给网
        门把 wr 腿挡在供给块外，LANE_ARGS 恒空）：供给块拉真判定器（gh
        shim main 同源面）→ 判官真探测（shim 供 PR 清单）→ 步骤文本组装
        --lane-script argv → 真判官 main() 判定 → QG_RESULT lane=lane＋
        expected=[doc-checks]（#818 wr run 44930021735 恒 full 缺省面对照）。"""
        proc, output = self._replay_judge_step(
            tmp_path,
            monkeypatch,
            event_name="workflow_run",
            upstream_event="pull_request",
            checks=[_run("doc-checks", "completed", "success", 1)],
        )
        assert proc.returncode == 0, f"judge step must succeed, stderr={proc.stderr}"
        result = _parse_github_output(output)
        assert result["lane"] == "lane", f"wr leg must judge lane=lane, out={result}"
        payload = json.loads(result["result_json"])
        assert payload["outcome"] == "SUCCESS"
        assert payload["expected"] == ["doc-checks"]
        assert payload["pr_number"] == "818"
        assert payload["upstream_event"] == "pull_request"
        # 供给日志面：wr 腿也走 main 同源拉取（反自判形态照走）。
        assert "lane 判定器供给=main 同源" in proc.stdout
        assert "lane 判定=--lane-script" in proc.stdout
        # wr 腿承载面：Checks API POST 真调用发生（非 PR 腿原生跳过面）。
        post_log = tmp_path / "check-runs-post.log"
        assert post_log.exists(), "wr leg must POST quality-gate check via Checks API"
        assert "failure" not in result["outcome"]

    def test_pr_leg_replay_behavior_unchanged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """PR 腿重放：UPSTREAM_EVENT 恒钉 pull_request → lane 供给照走 →
        同 QG_RESULT lane=lane 面（#818 attempt 2 已证面，不回退）。"""
        proc, output = self._replay_judge_step(
            tmp_path,
            monkeypatch,
            event_name="pull_request",
            upstream_event="pull_request",
            checks=[_run("doc-checks", "completed", "success", 1)],
        )
        assert proc.returncode == 0, f"judge step must succeed, stderr={proc.stderr}"
        result = _parse_github_output(output)
        assert result["lane"] == "lane"
        payload = json.loads(result["result_json"])
        assert payload["outcome"] == "SUCCESS"
        assert payload["expected"] == ["doc-checks"]

    def test_wr_push_context_replay_stays_full_no_supply(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """wr×push 语境重放：不供给 --lane-script（zero-regression 面动
        作），判官 expected 全闸 push 双 peer——push 面 peer 全绿即 SUCCESS
        （判官 push 语境本就不消费 lane，doc-checks 帧在场也不入 gates 面）。"""
        proc, output = self._replay_judge_step(
            tmp_path,
            monkeypatch,
            event_name="workflow_run",
            upstream_event="push",
            checks=[
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
            ],
        )
        assert proc.returncode == 0, f"judge step must succeed, stderr={proc.stderr}"
        result = _parse_github_output(output)
        assert result["lane"] == "full"
        payload = json.loads(result["result_json"])
        assert payload["outcome"] == "SUCCESS"
        assert payload["expected"] == ["ci-ok", "substrate-gate-suite"]
        assert set(payload["gates"]) == {"ci-ok", "substrate-gate-suite"}, (
            "push 语境 gates 面恰全闸双 peer（doc-checks 不得混入）"
        )
        assert "lane 判定=<full 缺省>" in proc.stdout


class TestWrLegPeerSilentSemanticLock:
    """刀2-MA-2：死因码④ peer_silent_after_final_event wr 场景语义锁（特征化）。

    场景：wr 腿（CI/QA completed 语境）judge 判 NOT_READY——peer 静默缺席
    （上游 final event 后 peer 无后继事件接棒，十码处置表④）。契约：

    * judge 出口 NOT_READY → wr 腿 check conclusion=failure（禁 success /
      skipped）——「未稳态」不得落绿，PR 不因 peer 静默假 CLEAN；
    * 重试面不扩 unlock-rerun 轮询：设计内自愈（下次上游 completed 事件
      再敲门），rerun 只补 PR 腿（unlock 脚本 ``runs?event=pull_request``
      既有面零改）。

    与 :149-153（PR 场景脚本断言）、:162（judge 三出口出口码）分立，
    不重复不覆盖既有用例。特征化性质无先红义务（锁既有已落地语义）。
    """

    def test_wr_peer_silent_not_ready_is_failure_check(self, qg_script: str, judge_mod) -> None:
        # judge 纯函数面：ci-ok 绿、qa-ok 静默缺席（无后继事件）→ NOT_READY。
        result = judge_mod.judge_gates(
            expected=("ci-ok", "substrate-gate-suite", "qa-ok"),
            check_runs=[
                {"id": 1, "name": "ci-ok", "status": "completed", "conclusion": "success"},
                {
                    "id": 2,
                    "name": "substrate-gate-suite",
                    "status": "completed",
                    "conclusion": "success",
                },
                # qa-ok 静默：final event 后无 run 接棒
            ],
        )
        assert result["outcome"] == "NOT_READY"
        assert judge_mod.outcome_exit_code(result["outcome"]) == 1
        # wr 腿承载面映射（F3 改锁）：NOT_READY → check conclusion=neutral
        # （非红非绿，wr 腿经 Checks API 真值承载；真 FAILURE 仍 failure）。
        assert "NOT_READY) CHECK_CONCLUSION=neutral" in qg_script
        assert "SUCCESS) CHECK_CONCLUSION=success" in qg_script

    def test_unlock_rerun_surface_stays_pr_leg_only(self) -> None:
        # rerun 选靶面只补 PR 腿（脚本 runs?event=pull_request 既有面零改）。
        script = (REPO_ROOT / "scripts" / "quality_gate_unlock_rerun.sh").read_text(
            encoding="utf-8"
        )
        assert "runs?event=pull_request" in script, (
            "unlock-rerun rerun 选靶必须维持 PR 腿既有面（wr 腿不扩轮询）"
        )
        # 本 workflow wr 触发面只听 [CI,QA] completed——不存在 NOT_READY 轮询腿。
        qg = yaml.safe_load(QG_YML.read_text(encoding="utf-8"))
        triggers = qg.get(True) or qg.get("on") or {}
        wr = triggers["workflow_run"]
        assert set(wr["workflows"]) == {"CI", "QA"}
        assert wr["types"] == ["completed"]


class TestQualityGateConcurrency:
    def test_group_includes_pr_number_no_main_fallback(self, qg_doc: dict[str, Any]) -> None:
        conc = qg_doc.get("concurrency") or {}
        group = str(conc.get("group") or "")
        assert "pull_requests[0].number" in group or "pull_request.number" in group, (
            "concurrency 组键必须含 PR 号"
        )
        assert "head_branch" not in group, "禁回落 head_branch（大量样本 = main → 跨 PR 互砍）"
        assert "github.ref" not in group
        assert "run_id" in group or "github.run_id" in group
        assert re.search(r"\bmain\b", group) is None

    def test_wr_leg_uses_independent_concurrency_group(self, qg_doc: dict[str, Any]) -> None:
        """死锁根治契约（#826/#827 活体诊断 2026-11-22）：wr 腿与 PR 腿组分离。

        根因：PR 腿与 wr 腿共用 `quality-gate-pr-<N>` 组且 cancel-in-progress
        —— QA 完成早于判官 570s 预算时，wr 腿 run 入同组即砍死在判的 PR 腿
        run → 原生 quality-gate check 落 cancelled 死锁帧（unlock-rerun 判别
        器对被砍 run 失明）。修复后 wr 腿组键必须经 event_name 分叉走独立前缀
        `quality-gate-wr-`（含 run_id＝wr run 帧天然唯一，CI/QA 双上游同时
        完成也零互砍）；PR 腿组面 `quality-gate-pr-` 保持（re-push 旧帧让位
        新帧语义不变，对齐 unlock-rerun「judge 腿跑完再 rerun」注释语义）。
        """
        group = str((qg_doc.get("concurrency") or {}).get("group") or "")
        assert "github.event_name == 'workflow_run'" in group, (
            "wr 腿必须经 event_name 分叉进独立组；单组键（无分叉）＝死锁根因回潮"
        )
        assert "quality-gate-wr-" in group, "wr 腿独立组名前缀 quality-gate-wr- 缺失"
        assert "quality-gate-pr-" in group, "PR 腿组名前缀 quality-gate-pr- 必须保持"
        assert "github.run_id" in group, "wr 腿组键必须含 github.run_id（wr 帧唯一性）"

    def test_concurrency_cancel_in_progress_preserved(self, qg_doc: dict[str, Any]) -> None:
        """PR 腿 re-push 互砍承载不变：cancel-in-progress 保持 true。

        wr 腿组键含 run_id 帧天然唯一，cancel-in-progress 对 wr 帧永不触发
        （无可取消的同组在飞 run）——单一 true 不损 wr 腿，PR 腿语义零变。
        """
        conc = qg_doc.get("concurrency") or {}
        assert conc.get("cancel-in-progress") is True, (
            "cancel-in-progress 必须保持 true（PR 腿 re-push 旧帧让位新帧）"
        )


class TestQualityGatePrHeadResolution:
    def test_uses_workflow_run_head_sha(self, qg_script: str, qg_raw: str) -> None:
        assert "workflow_run.head_sha" in qg_raw
        assert "HEAD_SHA" in qg_script
        assert "--resolve-pr" in qg_script


class TestP8M6PrLegJudgeFromMain:
    """P8-M6：PR 腿 judge 脚本必须 main 同源——被审 PR 自带 judge 不得自判。

    病单形态：pull_request 语境 checkout merge ref（含本 PR 改动的
    quality_gate_judge.py）跑工作树 judge 产原生 check——PR 改 judge 即可
    自造 success（假绿窗口），且该 check 可成为 board-sync 直合依据之一。

    修法：pull_request 语境强制 main 单文件供给（与 board-sync「默认分支
    单文件拉脚本」同款防篡改形态），judge 面零工作树执行；checkout 面保持
    （judge 之外的步内工具面不受影响——最小 diff，触发面/聚合面零改动）。
    权威面（workflow_run 腿以 main YAML 跑）语义不变。
    """

    def test_pr_leg_judge_script_fetched_from_default_branch(self, qg_script: str) -> None:
        """PR 腿 judge 必须 main 同源供给（contents API 单文件拉取或等效），
        禁直接执行工作树 scripts/quality_gate_judge.py。"""
        assert "contents/scripts/quality_gate_judge.py" in qg_script, (
            "PR 腿 judge 脚本必须经 contents API 从默认分支单文件拉取（main 同源）"
        )
        assert "scripts/quality_gate_judge.py \\\n" not in qg_script, (
            "禁工作树相对路径直跑 judge（PR 自带 judge 自判面）"
        )

    def test_judge_supply_integrity_gate(self, qg_script: str) -> None:
        """供给完整性闸：拉取失败/脚本不可解析 → 红腿（fail-closed，
        不静默回落工作树——回落即重建自判面）。"""
        assert "ast.parse" in qg_script, "拉取的 judge 必须过语法完整性校验"
        assert "fail-closed" in qg_script or "exit 1" in qg_script, "供给损坏必须红腿"

    def test_unified_execution_path_single_judge_invocation(self, qg_script: str) -> None:
        """单点执行：judge 进程恰一次调用、经统一供给路径 $JUDGE_PY——
        语境分叉执行面（PR=工作树/wr=main 各跑各的脚本路径）结构不复存在；
        脚本名只允许出现在两处供给行（contents 拉取 + wr 语境 cp）。"""
        assert qg_script.count("quality_gate_judge.py") == 2, (
            "judge 脚本名恰两处（PR 语境 contents 拉取 + wr 语境 cp 供给），"
            "执行面统一经 $JUDGE_PY 单点"
        )
        assert 'python3 "$JUDGE_PY"' in qg_script, "执行面必须走统一供给路径"


class TestQualityGateDroidEnqueue:
    def test_no_workflow_dispatch_enqueue_job(self, qg_doc: dict[str, Any]) -> None:
        assert "enqueue-droid-review" not in qg_doc["jobs"]
        raw = QG_YML.read_text(encoding="utf-8")
        assert "droid-review.yml/dispatches" not in raw
        assert "workflow run droid-review" not in raw

    def test_no_rest_mirror_droid_job(self, qg_doc: dict[str, Any]) -> None:
        """本文件只产 quality-gate；禁止再 REST 镜像 droid-review。"""
        assert "mirror-droid-review-to-pr-head" not in qg_doc["jobs"]
        raw = QG_YML.read_text(encoding="utf-8")
        assert 'name="droid-review"' not in raw
        assert "name: droid-review" not in raw


class TestQualityGatePermissions:
    def test_top_level_permissions(self, qg_doc: dict[str, Any]) -> None:
        perms = qg_doc.get("permissions")
        assert perms is not None
        assert perms.get("contents") == "read"
        assert perms.get("checks") == "write"
        assert perms.get("pull-requests") == "read"

    def test_job_level_permissions(self, qg_doc: dict[str, Any]) -> None:
        job = qg_doc["jobs"]["quality-gate"]
        assert job.get("permissions", {}).get("checks") == "write"
        assert job.get("permissions", {}).get("contents") == "read"


class TestQualityGateRunnerAndTimeout:
    def test_runs_on_self_hosted_for_short_judge(self, qg_doc: dict[str, Any]) -> None:
        """判定面上自建池（2026-10-26 hosted 退役）；timeout 仍短。"""
        assert qg_doc["jobs"]["quality-gate"].get("runs-on") == ["pve-linux"]

    def test_timeout_bounded_short(self, qg_doc: dict[str, Any]) -> None:
        timeout = qg_doc["jobs"]["quality-gate"].get("timeout-minutes")
        assert timeout is not None and timeout <= 15

    def test_timeout_f0_value_15(self, qg_doc: dict[str, Any]) -> None:
        """RUL-P8-QG1 F0（2026-12-04 勘误批复帧）：job 超时窗 10→15。

        #958 两腿各死于自身 job+10′ 平台窗——判官有效窗 552/568s ＜ 预算
        570s，NOT_READY 判词无落地时间；15min=有效窗 852s，预算耗尽判词
        必落地后自然退出（M2 QG 接头病设计包 v4 §2.5 取值论证）。既有
        ``<=15`` 带内锚（test_timeout_bounded_short）零改动红利。
        """
        assert qg_doc["jobs"]["quality-gate"]["timeout-minutes"] == 15

    def test_timeout_arithmetic_invariant(self, qg_doc: dict[str, Any], judge_mod) -> None:
        """T0a 数值门：窗口算术不变量（判词落地边际 ≥180s）。

        timeout×60 − WAIT_BUDGET − SETUP_BOUND ≥ 180；900−570−60=270 ✓。
        WAIT_BUDGET 从 judge 模块常量导入（真源跟随，防双写漂移）；
        SETUP_BOUND=60＝实测前置 32–48s 上界×1.25（设计包 §2.1）。
        """
        timeout = qg_doc["jobs"]["quality-gate"]["timeout-minutes"]
        setup_bound = 60
        margin = timeout * 60 - judge_mod.WAIT_BUDGET_SECONDS - setup_bound
        assert margin >= 180, f"判词落地边际 {margin}s ＜ 180s（timeout={timeout}min）"

    def test_fork_guard_on_workflow_run(self, qg_doc: dict[str, Any]) -> None:
        job_if = str(qg_doc["jobs"]["quality-gate"].get("if") or "")
        assert "head_repository.full_name == github.repository" in job_if
        assert "pull_request" in job_if and "push" in job_if
