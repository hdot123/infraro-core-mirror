"""Unit tests for scripts/quality_gate_judge.py (FINAL-PLAN §1.2 三出口).

F3 终局采样语义（doc-lane mission 2026-11-20）：

* 单发快照 → 有界轮询等待：非终态帧在等待预算内反复采样，直到 peer 终态
  或预算耗尽；NOT_READY 不再即时出口（不出时序型假红，#784 run
  44706998700 / #490 五连假红病根）。
* 预算耗尽 → outcome=NOT_READY ＋ ``reason=PENDING_TIMEOUT`` 留痕。
* 瞬态 API 错（api_transient 族）→ 吸收进等待预算继续轮询，不即判红；
  预算耗尽仍 NOT_READY/PENDING_TIMEOUT。
* 真 resolve 解析失败（非 api_transient）→ 维持即时 FAILURE（不烧预算）。
"""

from __future__ import annotations

import http.client
import json
import os
from pathlib import Path

import pytest

from tests.script_module_helpers import load_script_module

REPO_ROOT = Path(__file__).resolve().parent.parent
JUDGE_PATH = REPO_ROOT / "scripts" / "quality_gate_judge.py"

pytestmark = pytest.mark.schema


@pytest.fixture(scope="module")
def judge():
    return load_script_module(JUDGE_PATH, "quality_gate_judge_under_test")


def _run(name: str, status: str, conclusion: str | None, run_id: int = 1) -> dict:
    return {
        "id": run_id,
        "name": name,
        "status": status,
        "conclusion": conclusion,
    }


class TestExpectedChecks:
    def test_pr_includes_qa(self, judge) -> None:
        assert judge.expected_checks_for("pull_request") == (
            "ci-ok",
            "substrate-gate-suite",
            "qa-ok",
        )

    def test_push_drops_qa(self, judge) -> None:
        assert judge.expected_checks_for("push") == ("ci-ok", "substrate-gate-suite")


class TestThreeOutcomes:
    def test_success_both_green(self, judge) -> None:
        result = judge.judge_gates(
            expected=judge.PR_EXPECTED,
            check_runs=[
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
                _run("qa-ok", "completed", "success", 3),
            ],
        )
        assert result["outcome"] == "SUCCESS"
        assert judge.outcome_exit_code(result["outcome"]) == 0

    def test_not_ready_peer_missing(self, judge) -> None:
        result = judge.judge_gates(
            expected=judge.PR_EXPECTED,
            check_runs=[
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
            ],
        )
        assert result["outcome"] == "NOT_READY"
        assert "qa-ok" in result["not_ready"] or "qa-ok" in result["missing"]
        assert judge.outcome_exit_code(result["outcome"]) == 1

    def test_not_ready_peer_in_flight(self, judge) -> None:
        result = judge.judge_gates(
            expected=judge.PR_EXPECTED,
            check_runs=[
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
                _run("qa-ok", "in_progress", None, 3),
            ],
        )
        assert result["outcome"] == "NOT_READY"
        assert judge.outcome_exit_code(result["outcome"]) == 1

    def test_failure_peer_red(self, judge) -> None:
        result = judge.judge_gates(
            expected=judge.PR_EXPECTED,
            check_runs=[
                _run("ci-ok", "completed", "failure", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
                _run("qa-ok", "completed", "success", 3),
            ],
        )
        assert result["outcome"] == "FAILURE"
        assert "ci-ok" in result["failed"]
        assert judge.outcome_exit_code(result["outcome"]) == 1

    def test_failure_beats_not_ready(self, judge) -> None:
        """已红优先于未齐：不得用 NOT_READY 掩盖质量红。"""
        result = judge.judge_gates(
            expected=judge.PR_EXPECTED,
            check_runs=[
                _run("ci-ok", "completed", "failure", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
                # qa-ok missing
            ],
        )
        assert result["outcome"] == "FAILURE"

    def test_latest_by_id_prefers_newer_success(self, judge) -> None:
        result = judge.judge_gates(
            expected=("ci-ok",),
            check_runs=[
                _run("ci-ok", "completed", "failure", 10),
                _run("ci-ok", "completed", "success", 20),
            ],
        )
        assert result["outcome"] == "SUCCESS"

    def test_in_flight_beats_old_success(self, judge) -> None:
        result = judge.judge_gates(
            expected=("ci-ok",),
            check_runs=[
                _run("ci-ok", "completed", "success", 10),
                _run("ci-ok", "queued", None, 30),
            ],
        )
        assert result["outcome"] == "NOT_READY"


class TestNotReadyNotClean:
    def test_not_ready_maps_to_non_success_check(self, judge) -> None:
        """契约：NOT_READY 不得让 quality-gate 以 success/skipped 进入 CLEAN。"""
        result = judge.judge_gates(
            expected=judge.PR_EXPECTED,
            check_runs=[_run("ci-ok", "completed", "success", 1)],
        )
        assert result["outcome"] == "NOT_READY"
        # workflow yml 映射：NOT_READY → check conclusion=failure
        assert judge.outcome_exit_code("NOT_READY") == 1
        assert "SUCCESS" != result["outcome"]


class TestCancelledWithoutSuccessor:
    """死因码⑧ 特征化锁：cancelled-without-successor → NOT_READY。

    judge 的 :89/:128 防御（completed 池剔除 cancelled；全 cancelled 残局
    报 conclusion=cancelled → NOT_READY）此前在码无测试锁，本类补锁：
    peer 腿被取消（且无更高 attempt success 接棒）是「未稳态」不是质量红，
    三出口必须落 NOT_READY（exit 1），不得 SUCCESS、不得 FAILURE。
    无生产改动（judge 防御已存在，仅补测试锁）。
    """

    def test_cancelled_peer_without_successor_is_not_ready(self, judge) -> None:
        """cancelled peer + 无接棒 run → NOT_READY（非 FAILURE 非 SUCCESS）。"""
        result = judge.judge_gates(
            expected=judge.PR_EXPECTED,
            check_runs=[
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
                _run("qa-ok", "completed", "cancelled", 3),
            ],
        )
        assert result["outcome"] == "NOT_READY"
        assert result["gates"]["qa-ok"]["conclusion"] == "cancelled"
        assert judge.outcome_exit_code(result["outcome"]) == 1

    def test_all_cancelled_leftover_surface_is_not_ready(self, judge) -> None:
        """整腿只剩 cancelled 残局（completed 池空）→ NOT_READY 特征化。"""
        result = judge.judge_gates(
            expected=("ci-ok",),
            check_runs=[_run("ci-ok", "completed", "cancelled", 9)],
        )
        assert result["outcome"] == "NOT_READY"
        assert "ci-ok" in result["not_ready"]

    def test_cancelled_with_newer_success_is_success(self, judge) -> None:
        """cancelled 旧 attempt + 更高 attempt success 接棒 → SUCCESS（防御不误伤）。"""
        result = judge.judge_gates(
            expected=("ci-ok",),
            check_runs=[
                _run("ci-ok", "completed", "cancelled", 10),
                _run("ci-ok", "completed", "success", 20),
            ],
        )
        assert result["outcome"] == "SUCCESS"


class TestApiTransientErrorsNotReady:
    """T-QG5①/S1 死因码③：瞬时 API 故障 → NOT_READY（api_transient），非 FAILURE。

    病灶：fetch/resolve 两路的规范化层只捕 HTTPError/URLError，
    RemoteDisconnected / http.client.HTTPException / OSError（远程端提前
    掐断连接、裸 socket 故障族）不经捕获裸奔上抛 → wr 腿整腿 crash，
    质量态被伪装成红。修复（S1）：规范化层把三族一并转 RuntimeError 并
    携带 api_transient 标记；fetch 路径 RuntimeError → NOT_READY（既有），
    resolve 路径增判 api_transient → NOT_READY；真解析失败（无 hint 且
    反查空）维持 FAILURE/pr_resolve_error 既有语义（:210 用例不撞车）。
    """

    # (needle, exc, label) 三族注入矩阵：fetch 与 resolve 两路各跑一遍。
    TRANSIENT_INJECTIONS: tuple[tuple[type[BaseException], str], ...] = (
        (http.client.RemoteDisconnected, "RemoteDisconnected"),
        (http.client.HTTPException, "HTTPException"),
        (OSError, "OSError"),
    )

    def _fetch_args(self) -> list[str]:
        # push 语境：跳过 resolve 分支，直达 fetch 路径（surface 组不影响断言）。
        # F3 终局采样：秒级预算/间隔注入（生产默认 570s/30s，测试不真等）。
        return [
            "--upstream-event",
            "push",
            "--head-sha",
            "deadbeef",
            "--repository",
            "hdot123/infraro-core",
            "--wait-budget-seconds",
            "0.4",
            "--poll-interval-seconds",
            "0",
        ]

    def _resolve_args(self, fixture: Path) -> list[str]:
        # 无 pr hint（hint 会短路反查）+ 仓/sha/token 齐备 → resolve 真跑。
        # F3：瞬态反查故障入等待预算重试（秒级注入，不真等）。
        return [
            "--upstream-event",
            "pull_request",
            "--head-sha",
            "deadbeef",
            "--repository",
            "hdot123/infraro-core",
            "--resolve-pr",
            "--check-runs-json",
            str(fixture),
            "--wait-budget-seconds",
            "0.4",
            "--poll-interval-seconds",
            "0",
        ]

    @pytest.mark.parametrize("exc,label", TRANSIENT_INJECTIONS)
    def test_fetch_transient_exception_is_not_ready(
        self,
        judge,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture,
        exc: type[BaseException],
        label: str,
    ) -> None:
        """fetch 路径注入三族 → 入等待预算轮询；持续故障耗尽预算 →
        NOT_READY + PENDING_TIMEOUT 留痕（api_transient 被等待吸收，
        死因码③ 不再即时判红）。"""
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        calls: list[int] = []

        def _boom(*_args: object, **_kwargs: object) -> None:
            calls.append(1)
            raise exc(f"injected {label} from fetch")

        monkeypatch.setattr(judge, "fetch_check_runs", _boom)
        rc = judge.main(self._fetch_args())
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "NOT_READY"
        assert str(payload.get("reason", "")).startswith("PENDING_TIMEOUT"), (
            f"fetch 路径 {label} 预算耗尽必须落 PENDING_TIMEOUT：{payload.get('reason')}"
        )
        assert "api_transient" in str(payload.get("reason", "")), (
            f"耗尽留痕须携带最后一错 api_transient 标记（死因码③）：{payload.get('reason')}"
        )
        assert len(calls) > 1, "瞬态 fetch 故障必须入等待预算轮询（多次采样），不得单发即判红"

    @pytest.mark.parametrize("exc,label", TRANSIENT_INJECTIONS)
    def test_resolve_transient_exception_is_not_ready(
        self,
        judge,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture,
        exc: type[BaseException],
        label: str,
    ) -> None:
        """resolve 路径注入三族 → 入等待预算轮询；持续故障耗尽预算 →
        NOT_READY + PENDING_TIMEOUT（网络抖动不伪装质量红）。"""
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        monkeypatch.delenv("PR_NUMBER_HINT", raising=False)
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                        _run("qa-ok", "completed", "success", 3),
                    ]
                }
            ),
            encoding="utf-8",
        )
        calls: list[int] = []

        def _boom(*_args: object, **_kwargs: object) -> None:
            calls.append(1)
            raise exc(f"injected {label} from resolve")

        monkeypatch.setattr(judge, "resolve_pr_number", _boom)
        rc = judge.main(self._resolve_args(fixture))
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "NOT_READY"
        assert str(payload.get("reason", "")).startswith("PENDING_TIMEOUT"), (
            f"resolve 路径 {label} 预算耗尽必须落 PENDING_TIMEOUT：{payload.get('reason')}"
        )
        assert "api_transient" in str(payload.get("reason", "")), (
            f"耗尽留痕须携带 api_transient 标记（死因码③）：{payload.get('reason')}"
        )
        assert len(calls) > 1, "resolve 瞬态故障必须入等待预算重试，不得单发即判红"

    def test_resolve_real_parse_failure_stays_failure(
        self,
        judge,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture,
    ) -> None:
        """真解析失败（无 hint 且反查空）→ 维持 FAILURE/pr_resolve_error 语义。

        与既有 test_main_unresolved_pr_without_hint（:210）不撞车：既有用例
        走「resolve 返回 None → unresolved_pr」面；本用例走「resolve 抛
        RuntimeError（非 api_transient）→ pr_resolve_error:…」面，锁的是
        S1 增判只分流 api_transient、不得吞掉真解析错误的硬失败语义。
        """
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        monkeypatch.delenv("PR_NUMBER_HINT", raising=False)
        fixture = tmp_path / "checks.json"
        fixture.write_text(json.dumps({"check_runs": []}), encoding="utf-8")

        def _boom(*_args: object, **_kwargs: object) -> None:
            raise RuntimeError("commits/pulls HTTP 422: unprocessable")

        monkeypatch.setattr(judge, "resolve_pr_number", _boom)
        rc = judge.main(self._resolve_args(fixture))
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "FAILURE"
        assert str(payload.get("reason", "")).startswith("pr_resolve_error:")
        assert "api_transient" not in str(payload.get("reason", ""))

    def test_fetch_socket_layer_os_error_end_to_end_is_not_ready(
        self,
        judge,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture,
    ) -> None:
        """负控制（不经 judge 函数 mock、零网络依赖）：socket 建连层注入
        raw OSError，走真 urllib 调用栈直达 main 判定 → 规范化层转
        RuntimeError + api_transient → 入等待预算轮询 → 预算耗尽落
        NOT_READY + PENDING_TIMEOUT + exit 1（死因码③ 端到端锁）。"""
        import socket as _socket

        def _refused(*_args: object, **_kwargs: object) -> None:
            raise OSError("injected socket-layer connection failure")

        monkeypatch.setattr(_socket, "create_connection", _refused)
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.setenv("GITHUB_TOKEN", "")
        rc = judge.main(
            [
                "--upstream-event",
                "push",
                "--head-sha",
                "deadbeefcafe",
                "--repository",
                "hdot123/infraro-core",
                "--wait-budget-seconds",
                "0.4",
                "--poll-interval-seconds",
                "0",
            ]
        )
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "NOT_READY"
        assert str(payload.get("reason", "")).startswith("PENDING_TIMEOUT"), (
            f"预算耗尽必须 PENDING_TIMEOUT 留痕：{payload.get('reason')}"
        )
        assert "api_transient" in str(payload.get("reason", "")), (
            f"端到端 socket 层 OSError 耗尽留痕须携带 api_transient 标记（死因码③）："
            f"{payload.get('reason')}"
        )


class TestEmitAndMainFixture:
    def test_main_fixture_not_ready(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                    ]
                }
            ),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
            ]
        )
        assert rc == 1
        out = capsys.readouterr().out
        assert "QG_RESULT=" in out
        line = [ln for ln in out.splitlines() if ln.startswith("QG_RESULT=")][-1]
        payload = json.loads(line.removeprefix("QG_RESULT="))
        assert payload["outcome"] == "NOT_READY"
        assert payload["pr_number"] == "42"

    def test_main_fixture_success_push(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                    ]
                }
            ),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "push",
                "--head-sha",
                "abc",
                "--check-runs-json",
                str(fixture),
            ]
        )
        assert rc == 0
        out = capsys.readouterr().out
        payload = json.loads(
            [ln for ln in out.splitlines() if ln.startswith("QG_RESULT=")][-1].removeprefix(
                "QG_RESULT="
            )
        )
        assert payload["outcome"] == "SUCCESS"

    def test_main_unresolved_pr_without_hint(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        fixture = tmp_path / "checks.json"
        fixture.write_text(json.dumps({"check_runs": []}), encoding="utf-8")
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--head-sha",
                "abc",
                "--check-runs-json",
                str(fixture),
                "--resolve-pr",
            ]
        )
        assert rc == 1
        out = capsys.readouterr().out
        payload = json.loads(
            [ln for ln in out.splitlines() if ln.startswith("QG_RESULT=")][-1].removeprefix(
                "QG_RESULT="
            )
        )
        assert payload["outcome"] == "FAILURE"
        assert payload.get("reason") == "unresolved_pr"


class TestBoundedTerminalSampling:
    """F3 终局采样（VAL-QG-001..004 单测面）：非终态帧 → 有界轮询等待。

    预算/间隔经 CLI 注入秒级值（生产默认 WAIT_BUDGET_SECONDS=570、
    POLL_INTERVAL_SECONDS=30，10min job timeout 留边际）；测试不真等。
    """

    def test_default_budget_and_interval_match_job_margin(self, judge) -> None:
        """默认预算 ≈9.5min（570s）＋间隔 30s——10min job timeout 内留安全边际。"""
        assert judge.WAIT_BUDGET_SECONDS == 570
        assert judge.POLL_INTERVAL_SECONDS == 30

    def test_in_flight_peer_settles_success_within_budget(
        self, judge, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
    ) -> None:
        """VAL-QG-002：等待中 peer 转终态 success → 终判绿（exit 0）。"""
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        # push 语境（peer=ci-ok+substrate-gate-suite）：substrate 前两帧在途，第三帧终态绿。
        samples: list[list[dict]] = [
            [
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "in_progress", None, 2),
            ],
            [
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "in_progress", None, 2),
            ],
            [
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
            ],
        ]
        fetch_count: list[int] = []

        def _fake_fetch(*_args: object, **_kwargs: object) -> list[dict]:
            fetch_count.append(1)
            return samples[min(len(fetch_count) - 1, len(samples) - 1)]

        monkeypatch.setattr(judge, "fetch_check_runs", _fake_fetch)
        rc = judge.main(
            [
                "--upstream-event",
                "push",
                "--head-sha",
                "deadbeef",
                "--repository",
                "hdot123/infraro-core",
                "--wait-budget-seconds",
                "30",
                "--poll-interval-seconds",
                "0",
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "SUCCESS"
        assert len(fetch_count) == 3, "非终态帧必须轮询到终态才判（本轮询=2 次后转绿）"
        assert "PENDING_TIMEOUT" not in json.dumps(payload)

    def test_in_flight_peer_settles_failure_within_budget(
        self, judge, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
    ) -> None:
        """VAL-QG-003：等待中 peer 转终态 failure → 终判红不放行（真红不被
        等待语义掩盖，exit 1）。"""
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        # push 语境：ci-ok 首帧在途，第二帧终态红。
        samples: list[list[dict]] = [
            [
                _run("ci-ok", "in_progress", None, 1),
                _run("substrate-gate-suite", "completed", "success", 2),
            ],
            [
                _run("ci-ok", "completed", "failure", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
            ],
        ]
        fetch_count: list[int] = []

        def _fake_fetch(*_args: object, **_kwargs: object) -> list[dict]:
            fetch_count.append(1)
            return samples[min(len(fetch_count) - 1, len(samples) - 1)]

        monkeypatch.setattr(judge, "fetch_check_runs", _fake_fetch)
        rc = judge.main(
            [
                "--upstream-event",
                "push",
                "--head-sha",
                "deadbeef",
                "--repository",
                "hdot123/infraro-core",
                "--wait-budget-seconds",
                "30",
                "--poll-interval-seconds",
                "0",
            ]
        )
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "FAILURE"
        assert payload["failed"] == ["ci-ok"]
        assert "PENDING_TIMEOUT" not in json.dumps(payload)

    def test_missing_peer_appears_within_budget(
        self, judge, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
    ) -> None:
        """peer 缺席帧 → 等待 → 出现并转绿 → SUCCESS（不出假红）。"""
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        samples: list[list[dict]] = [
            [_run("ci-ok", "completed", "success", 1)],
            [
                _run("ci-ok", "completed", "success", 1),
                _run("substrate-gate-suite", "completed", "success", 2),
            ],
        ]
        fetch_count: list[int] = []

        def _fake_fetch(*_args: object, **_kwargs: object) -> list[dict]:
            fetch_count.append(1)
            return samples[min(len(fetch_count) - 1, len(samples) - 1)]

        monkeypatch.setattr(judge, "fetch_check_runs", _fake_fetch)
        rc = judge.main(
            [
                "--upstream-event",
                "push",
                "--head-sha",
                "deadbeef",
                "--repository",
                "hdot123/infraro-core",
                "--wait-budget-seconds",
                "30",
                "--poll-interval-seconds",
                "0",
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "SUCCESS"

    def test_budget_exhaustion_pending_timeout_not_ready(
        self, judge, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
    ) -> None:
        """VAL-QG-004：预算耗尽 peer 仍未终局 → NOT_READY ＋ PENDING_TIMEOUT
        留痕（不出 FAILURE 假红收尾；exit 1 非绿）。"""
        monkeypatch.setenv("GH_TOKEN", "fake-token")
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        fetch_count: list[int] = []

        def _fake_fetch(*_args: object, **_kwargs: object) -> list[dict]:
            fetch_count.append(1)
            return [
                _run("ci-ok", "in_progress", None, 1),
                _run("substrate-gate-suite", "completed", "success", 2),
            ]

        monkeypatch.setattr(judge, "fetch_check_runs", _fake_fetch)
        rc = judge.main(
            [
                "--upstream-event",
                "push",
                "--head-sha",
                "deadbeef",
                "--repository",
                "hdot123/infraro-core",
                "--wait-budget-seconds",
                "0.4",
                "--poll-interval-seconds",
                "0",
            ]
        )
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "NOT_READY"
        assert str(payload.get("reason", "")).startswith("PENDING_TIMEOUT"), (
            f"预算耗尽必须 PENDING_TIMEOUT 留痕：{payload.get('reason')}"
        )
        assert payload.get("failed") == [], "耗尽路径不得伪造 failed 面（非假红收尾）"
        assert len(fetch_count) > 1, "非终态帧必须实际轮询多次"


class TestLanePeerFork:
    """F3 lane peer 分叉（VAL-LANE-001 判定半）：lane PR 的 peer 集只含
    doc-checks；非 lane PR peer 集零变化；lane 供给失败 fail-safe 回 full。"""

    def test_pr_lane_peer_set_is_doc_checks_only(self, judge) -> None:
        assert judge.expected_checks_for("pull_request", lane="lane") == ("doc-checks",)

    def test_full_lane_peer_set_is_current_surface(self, judge) -> None:
        assert judge.expected_checks_for("pull_request", lane="full") == judge.PR_EXPECTED
        assert judge.expected_checks_for("pull_request", lane=None) == judge.PR_EXPECTED

    def test_lane_peer_set_push_context_ignores_lane_flag(self, judge) -> None:
        """push 语境无 lane 分叉（lane 判定只定义在 PR 语境）。"""
        assert judge.expected_checks_for("push", lane="lane") == judge.PUSH_EXPECTED

    def test_lane_verdict_failure_or_unavailable_falls_back_full(self, judge) -> None:
        for bad in ("fail-closed", "", "full"):
            assert judge.expected_checks_for("pull_request", lane=bad) == judge.PR_EXPECTED

    def test_lane_leg_success_is_green(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """lane PR：doc-checks 终态 success → 终判绿（exit 0），peer 面只含 doc-checks。"""
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps({"check_runs": [_run("doc-checks", "completed", "success", 1)]}),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane",
                "lane",
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "SUCCESS"
        assert payload["expected"] == ["doc-checks"]
        assert payload["lane"] == "lane"

    def test_lane_leg_failure_is_red(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """lane PR：doc-checks 终态 failure → 终判红不放行（真红照判）。"""
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps({"check_runs": [_run("doc-checks", "completed", "failure", 1)]}),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane",
                "lane",
            ]
        )
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "FAILURE"
        assert payload["failed"] == ["doc-checks"]

    def test_lane_leg_in_flight_is_not_ready(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """lane PR：doc-checks 在途（fixture 单发快照）→ NOT_READY 非红非绿
        （生产语境该帧进等待预算；workflow 层 neutral 承载）。"""
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps({"check_runs": [_run("doc-checks", "in_progress", None, 1)]}),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane",
                "lane",
            ]
        )
        assert rc == 1
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "NOT_READY"
        assert payload["expected"] == ["doc-checks"]

    def test_lane_supply_corrupted_falls_back_full_surface(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """lane 判定载体损坏/非法值 → fail-safe 回 full 面（非 lane 零回归面，
        doc-checks 不得混入 full peer 集）。"""
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                        _run("qa-ok", "completed", "success", 3),
                    ]
                }
            ),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane",
                "bogus",
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["outcome"] == "SUCCESS"
        assert payload["expected"] == list(judge.PR_EXPECTED)
        assert payload["lane"] == "full"


class TestLaneScriptProbe:
    """judge 自身跑 lane 判定器（--lane-script 探测面，F3 接线形态）：
    PR 号解析后 judge 调 check_doc_lane.py --pr N；输出行以 ``DOC_LANE=lane
    reason=pure_doc`` 打头才进 lane 面（--pr 模式行尾恒带 `` pr=N`` 后缀，
    f6b 实证缺陷：整行恰等匹配致 lane PR 恒回落 full）；探测异常/非 lane
    输出/脚本缺席 → fail-safe 回 full。"""

    @staticmethod
    def _subproc(stdout: str, returncode: int = 0):
        import subprocess

        return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr="")

    def test_probe_real_script_pr_output_enters_lane(
        self, judge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """集成盲区闭锁（f6b 缺陷回归锚，TDD 先红）：真脚本 scripts/
        check_doc_lane.py 的 --pr 模式 stdout（恒带 `` pr=N`` 后缀）喂
        probe_lane_verdict 必须判 lane。"""
        real_script = REPO_ROOT / "scripts" / "check_doc_lane.py"
        assert real_script.is_file(), f"Script not found: {real_script}"
        calls: list[list[str]] = []

        def fake_run(cmd, **kwargs):
            calls.append(list(cmd))
            return self._subproc("DOC_LANE=lane reason=pure_doc pr=810\n")

        monkeypatch.setattr(judge.subprocess, "run", fake_run)
        assert judge.probe_lane_verdict(str(real_script), "810") == "lane"
        # 探测调用形态锁定：真脚本＋--pr 模式（f6b 失配就发生在这条路径上）
        assert calls and calls[0][1:4] == [str(real_script), "--pr", "810"]

    def test_probe_verdict_prefix_match_tolerates_real_suffix(
        self, judge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """标记判定面：lane 行前缀匹配容忍行尾附加字段；full/畸形一律 full。"""
        script = tmp_path / "any.py"
        script.write_text("print('noop')\n", encoding="utf-8")
        outputs = {
            "lane": "DOC_LANE=lane reason=pure_doc pr=42\n",
            "lane_bare": "DOC_LANE=lane reason=pure_doc\n",
            "full": "DOC_LANE=full reason=non_whitelisted pr=7\n",
            "prefix": "prefix DOC_LANE=lane reason=pure_doc\n",
            "empty": "",
        }

        def scripted_run(stdout: str):
            def _run(cmd, **kwargs):
                return self._subproc(stdout)

            return _run

        for key, expected in (
            ("lane", "lane"),
            ("lane_bare", "lane"),
            ("full", "full"),
            ("prefix", "full"),
            ("empty", "full"),
        ):
            monkeypatch.setattr(judge.subprocess, "run", scripted_run(outputs[key]))
            assert judge.probe_lane_verdict(str(script), "42") == expected, key

    def test_probe_malformed_pr_argument_stays_full(self, judge, tmp_path: Path) -> None:
        """PR 号非数字 → fail-safe full（int() 不得裸抛——裸崩溃即无
        QG_RESULT 输出，#490 missing_qg_result_line 假红同族面）。"""
        script = tmp_path / "any.py"
        script.write_text("print('noop')\n", encoding="utf-8")
        assert judge.probe_lane_verdict(str(script), "not-a-number") == "full"

    def test_probe_end_to_end_real_script_real_output_lane(
        self, judge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """全链路集成（f6b 盲根闭锁）：真脚本 check_doc_lane.py 以 --pr 模式
        子进程执行（gh 由 shim 替身供给纯 doc 文件清单），其真实 stdout——
        ``DOC_LANE=lane reason=pure_doc pr=810``——由未打补丁的
        probe_lane_verdict 判 lane。缺陷原貌恰是这条真实链路漏检。"""
        real_script = REPO_ROOT / "scripts" / "check_doc_lane.py"
        assert real_script.is_file(), f"Script not found: {real_script}"
        payload = {
            "files": [
                {"path": "README.md", "changeType": "ADDED"},
                {"path": "docs/notes.md", "changeType": "MODIFIED"},
                {"path": "evidence/log.md", "changeType": "ADDED"},
            ]
        }
        gh_dir = tmp_path / "gh-bin"
        gh_dir.mkdir()
        gh_shim = gh_dir / "gh"
        gh_shim.write_text(
            "#!/bin/sh\nprintf '%s' " + json.dumps(json.dumps(payload)) + "\n", encoding="utf-8"
        )
        gh_shim.chmod(0o755)
        monkeypatch.setenv("PATH", f"{gh_dir}{os.pathsep}{os.environ.get('PATH', '')}")
        monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)

        assert judge.probe_lane_verdict(str(real_script), "810") == "lane"

    def test_probe_end_to_end_real_script_real_output_mixed_full(
        self, judge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """同链路负路径：清单混入代码文件 → 真输出 full 标记 → probe 回 full
        （lane 面不得被非 doc 清单混入）。"""
        real_script = REPO_ROOT / "scripts" / "check_doc_lane.py"
        payload = {
            "files": [
                {"path": "README.md", "changeType": "ADDED"},
                {"path": "scripts/evil.py", "changeType": "ADDED"},
            ]
        }
        gh_dir = tmp_path / "gh-bin"
        gh_dir.mkdir()
        gh_shim = gh_dir / "gh"
        gh_shim.write_text(
            "#!/bin/sh\nprintf '%s' " + json.dumps(json.dumps(payload)) + "\n", encoding="utf-8"
        )
        gh_shim.chmod(0o755)
        monkeypatch.setenv("PATH", f"{gh_dir}{os.pathsep}{os.environ.get('PATH', '')}")
        monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)

        assert judge.probe_lane_verdict(str(real_script), "810") == "full"

    def test_probe_lane_script_lane_output_enters_lane(
        self, judge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
    ) -> None:
        fake_script = tmp_path / "fake_lane.py"
        fake_script.write_text("print('DOC_LANE=lane reason=pure_doc')\n", encoding="utf-8")
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps({"check_runs": [_run("doc-checks", "completed", "success", 1)]}),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane-script",
                str(fake_script),
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["lane"] == "lane"
        assert payload["expected"] == ["doc-checks"]
        assert payload["outcome"] == "SUCCESS"

    def test_probe_lane_script_full_output_stays_full(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        fake_script = tmp_path / "fake_lane.py"
        fake_script.write_text("print('DOC_LANE=full reason=non_whitelisted')\n", encoding="utf-8")
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                        _run("qa-ok", "completed", "success", 3),
                    ]
                }
            ),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane-script",
                str(fake_script),
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["lane"] == "full"
        assert payload["expected"] == list(judge.PR_EXPECTED)

    def test_probe_missing_script_falls_back_full(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """探测脚本缺席 → full（fail-safe，不产 lane 假面）。"""
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                        _run("qa-ok", "completed", "success", 3),
                    ]
                }
            ),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane-script",
                str(tmp_path / "nonexistent.py"),
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["lane"] == "full"
        assert payload["expected"] == list(judge.PR_EXPECTED)

    def test_probe_crashing_script_falls_back_full(
        self, judge, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """探测脚本崩溃（非零退出）→ full（fail-safe）。"""
        fake_script = tmp_path / "fake_lane.py"
        fake_script.write_text("raise SystemExit(3)\n", encoding="utf-8")
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                        _run("qa-ok", "completed", "success", 3),
                    ]
                }
            ),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "42",
                "--head-sha",
                "deadbeef",
                "--check-runs-json",
                str(fixture),
                "--lane-script",
                str(fake_script),
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["lane"] == "full"


class TestWrLegLaneProbeIntegration:
    """f6c（实现缺陷 2 闭合半，判官侧）：wr 腿 lane 供给集成面。

    workflow 供给块网门由 tests/test_quality_gate_contract.py::
    TestWrLegLaneSupply 重放锁定（含 wr×pull_request 语境供给行）；本组锁
    判官侧消费面——判官收 ``--lane-script``（wr 腿供给块同款形态：真
    check_doc_lane.py 子进程＋gh shim PR 清单）后 PR 语境真探测并把 lane
    分叉带进 QG_RESULT（f6b 缺陷族补集：f6b 锁探测匹配，本组锁 wr 语境
    「供给到达判官→分叉落 QG_RESULT」整链）。
    """

    def _gh_shim(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, payload: dict) -> None:
        gh_dir = tmp_path / "gh-bin"
        gh_dir.mkdir()
        gh_shim = gh_dir / "gh"
        gh_shim.write_text(
            "#!/bin/sh\nprintf '%s' " + json.dumps(json.dumps(payload)) + "\n",
            encoding="utf-8",
        )
        gh_shim.chmod(0o755)
        monkeypatch.setenv("PATH", f"{gh_dir}{os.pathsep}{os.environ.get('PATH', '')}")
        monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)

    _PURE_DOC = {"files": [{"path": "docs/only.md", "changeType": "ADDED"}]}

    def test_wr_leg_lane_script_supply_judges_lane(
        self, judge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """wr 腿供给形态（真判定器子进程＋shim PR 清单）→ QG_RESULT
        lane=lane＋expected=doc-checks（wr 腿终局判定面，修复前 wr 语境恒
        full 缺省）。"""
        self._gh_shim(tmp_path, monkeypatch, self._PURE_DOC)
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps({"check_runs": [_run("doc-checks", "completed", "success", 1)]}),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "818",
                "--head-sha",
                "4dd995dbeef",
                "--check-runs-json",
                str(fixture),
                "--lane-script",
                str(REPO_ROOT / "scripts" / "check_doc_lane.py"),
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["lane"] == "lane"
        assert payload["expected"] == ["doc-checks"]
        assert payload["outcome"] == "SUCCESS"
        assert payload["pr_number"] == "818"

    def test_wr_leg_mixed_pr_supply_stays_full_surface(
        self, judge, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """wr 腿供给×混合 PR：探测 full → 全闸三 peer 零变化（lane 线不把
        非 lane PR 引入 doc-checks 面）。"""
        self._gh_shim(
            tmp_path,
            monkeypatch,
            {
                "files": [
                    {"path": "docs/a.md", "changeType": "ADDED"},
                    {"path": "scripts/evil.py", "changeType": "ADDED"},
                ]
            },
        )
        fixture = tmp_path / "checks.json"
        fixture.write_text(
            json.dumps(
                {
                    "check_runs": [
                        _run("ci-ok", "completed", "success", 1),
                        _run("substrate-gate-suite", "completed", "success", 2),
                        _run("qa-ok", "completed", "success", 3),
                    ]
                }
            ),
            encoding="utf-8",
        )
        rc = judge.main(
            [
                "--upstream-event",
                "pull_request",
                "--pr-number-hint",
                "819",
                "--head-sha",
                "4dd995dbeef",
                "--check-runs-json",
                str(fixture),
                "--lane-script",
                str(REPO_ROOT / "scripts" / "check_doc_lane.py"),
            ]
        )
        assert rc == 0
        payload = json.loads(
            [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("QG_RESULT=")][
                -1
            ].removeprefix("QG_RESULT=")
        )
        assert payload["lane"] == "full"
        assert payload["expected"] == list(judge.PR_EXPECTED)
