"""Tests for evolution heartbeat monitor.

INFRA-213: Tests the scanner liveness check (gh run list) and main() orchestration.
"""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

pytestmark = pytest.mark.e2e

# Engine modules (transplanted from memory-core scripts/) live in src/infra_core/engine
_engine_dir = Path(__file__).resolve().parent.parent / "src" / "infra_core" / "engine"
sys.path.insert(0, str(_engine_dir))

import evolution_heartbeat  # noqa: E402


def _gh_result(stdout: str = "", returncode: int = 0, stderr: str = "") -> MagicMock:
    """Create a mock subprocess.run result."""
    return MagicMock(returncode=returncode, stdout=stdout, stderr=stderr)


@pytest.fixture(autouse=True)
def _isolate_dispatch_throttle(tmp_path):
    """INFRA-1314: point the dispatch-throttle dir at a per-test sandbox.

    The cooldown marker is module state backed by a real file (.evolution/ in
    the CWD). Without isolation, a marker recorded by an earlier test (or a
    real repo run the same day) throttles every dispatch call in later tests.
    """
    sandbox = tmp_path / "throttle-sandbox"
    with patch.object(evolution_heartbeat, "_DISPATCH_THROTTLE_DIR", sandbox):
        yield sandbox


def _recent_run(hours_ago: float, conclusion: str = "success") -> dict:
    """Create a gh run list entry from N hours ago."""
    ts = (datetime.now(UTC) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"status": "completed", "conclusion": conclusion, "createdAt": ts}


# ---------------------------------------------------------------------------
# check_scanner_liveness
# ---------------------------------------------------------------------------


def test_scanner_alive_recent_success():
    """Scanner ran 30 minutes ago → alive."""
    runs = [_recent_run(0.5, "success")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    assert result["hours_since_last_run"] < 1.0


def test_scanner_stale_no_recent_runs():
    """Last scanner run was 5 hours ago → stale."""
    runs = [_recent_run(5.0, "success")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "stale" in result["message"].lower()


def test_scanner_no_runs_at_all():
    """No scanner runs found → not alive."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result("[]")
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "No scanner runs" in result["message"]


def test_scanner_gh_failure():
    """gh command fails → not alive, error message."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=1, stderr="auth error")
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "Cannot query" in result["message"]


def test_scanner_mixed_runs_finds_recent():
    """Multiple runs, one recent → alive (picks the most recent)."""
    runs = [
        _recent_run(5.0, "failure"),
        _recent_run(0.5, "success"),
        _recent_run(3.0, "success"),
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    assert result["hours_since_last_run"] < 1.0


def test_scanner_recent_failure_still_alive():
    """1-2 recent failures → still 'alive' (it ran, just errored).

    The age rule detects if the scanner STOPPED, not if it errored once or
    twice. Only a sustained all-failure streak (see
    test_scanner_three_consecutive_failures_stale) flips liveness to stale.
    """
    runs = [_recent_run(0.5, "failure"), _recent_run(1.5, "failure")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    assert result["last_status"] == "failure"


def test_scanner_subprocess_timeout():
    """subprocess raises exception → not alive, error message."""
    with patch("evolution_heartbeat.subprocess.run", side_effect=Exception("timeout")):
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "failed" in result["message"].lower()


# ---------------------------------------------------------------------------
# VAL-HB-001/002: conclusion dimension — a fresh history that only failed
# ---------------------------------------------------------------------------


def test_consecutive_failure_staleness_locked_to_three():
    """N=3, aligned with GRACE_PERIOD_TICKS (evolution_utils) — not a tuning knob."""
    assert evolution_heartbeat.CONSECUTIVE_FAILURE_STALENESS == 3


def test_scanner_three_consecutive_failures_stale():
    """Newest 3 runs all concluded 'failure' and aged past threshold → stale.

    Age alone called this alive (blind spot: a cron that only errors never
    produces results). Runs older than the 3-run window must not matter.

    INFRA-1314: the conclusion dimension is age-gated — a FRESH failure streak
    is a data anomaly (alive by age, see test_infra1314_*), so this test ages
    the runs beyond the liveness threshold.
    """
    runs = [
        _recent_run(2.5, "failure"),
        _recent_run(4.0, "failure"),
        _recent_run(5.5, "failure"),
        _recent_run(7.0, "success"),
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "stale" in result["message"].lower()
    assert "fail" in result["message"].lower()
    assert result["last_status"] == "failure"
    assert result["liveness_data_ok"] is True
    assert isinstance(result["hours_since_last_run"], float)
    assert result["hours_since_last_run"] > 2.0


def test_scanner_two_failures_one_success_alive():
    """2 failures + 1 success in the newest 3 → age rule keeps it alive (no false positive)."""
    runs = [
        _recent_run(0.5, "failure"),
        _recent_run(1.5, "failure"),
        _recent_run(2.5, "success"),
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    assert result["last_status"] == "failure"


def test_scanner_fewer_than_three_runs_keeps_age_rule():
    """Run history shorter than the streak window → age rule only (not enough evidence)."""
    runs = [_recent_run(0.5, "failure"), _recent_run(1.5, "failure")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True


def test_scanner_three_failures_with_pending_newest_alive():
    """Newest run still in progress (conclusion None) breaks the streak → age rule.

    Non-failure conclusions (success/neutral/pending/None) all keep the age rule.
    """
    pending = _recent_run(0.3)
    pending.update(status="in_progress", conclusion=None)
    runs = [pending, _recent_run(1.5, "failure"), _recent_run(2.5, "failure")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    assert result["last_status"] == "in_progress"


def test_scanner_three_failures_with_neutral_newest_alive():
    """A neutral conclusion in the newest 3 also keeps the age rule."""
    runs = [
        _recent_run(0.5, "neutral"),
        _recent_run(1.5, "failure"),
        _recent_run(2.5, "failure"),
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True


def test_heartbeat_workflow_three_consecutive_failures_stale():
    """Same shared probe → the heartbeat reverse-watch sees the streak too (VAL-HB-001).

    INFRA-1314: aged beyond the threshold (fresh streaks are alive-by-age).
    """
    runs = [
        _recent_run(3.5, "failure"),
        _recent_run(5.0, "failure"),
        _recent_run(6.5, "failure"),
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_heartbeat_workflow_liveness()

    assert result["alive"] is False
    assert "stale" in result["message"].lower()


# ---------------------------------------------------------------------------
# main() orchestration
# ---------------------------------------------------------------------------


def test_main_all_ok_returns_0():
    """Scanner alive + no issues without PR → exit 0."""
    runs = [_recent_run(0.5, "success")]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory stale"}
        mock_hist.return_value = {"stale": True, "message": "advisory stale"}
        with patch("evolution_heartbeat.check_pr_coverage") as mock_cov:
            mock_cov.return_value = {
                "issues_without_pr": 0,
                "total_issues": 0,
                "missing": [],
            }
            rc = evolution_heartbeat.main()

    assert rc == 0


def test_main_scanner_stale_returns_1():
    """Scanner stale + dispatch REJECTED → exit 1, alert created.

    INFRA-597 contract change (ported from memory-core hotfix): a *successful*
    dispatch now suppresses the scanner_stale alert (see test_infra597_* below).
    The alert path is only entered when self-heal itself fails (or the outage
    is severe).
    """
    runs = [_recent_run(5.0, "success")]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(False, None)),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is True
    assert kwargs["issues_without_pr"] == 0


def test_main_advisory_checks_do_not_trigger_alert():
    """File-based checks stale but scanner alive → exit 0, no alert.

    This is the core INFRA-213 fix: cache-dependent checks showing stale
    must NOT trigger alerts when the scanner is confirmed alive.
    """
    runs = [_recent_run(0.3, "success")]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "marker missing"}
        mock_hist.return_value = {"stale": True, "message": "history missing"}
        with patch("evolution_heartbeat.check_pr_coverage") as mock_cov:
            mock_cov.return_value = {
                "issues_without_pr": 0,
                "total_issues": 0,
                "missing": [],
            }
            rc = evolution_heartbeat.main()

    assert rc == 0


# ---------------------------------------------------------------------------
# VAL-HB: heartbeat self-heal (P1)
# ---------------------------------------------------------------------------

_ALERT_BODY_ISSUES_WITHOUT_PR = (
    "## Evolution Heartbeat Alert\n\n"
    "**Detected**: 2026-08-14T16:48:41.340399+00:00\n"
    "**Scope**: evolution-found\n\n"
    "### Anomalies\n\n"
    "- 1 evolution-found issue(s) without associated PR\n"
)

_ALERT_BODY_SCANNER_STALE = (
    "## Evolution Heartbeat Alert\n\n"
    "**Detected**: 2026-08-14T16:48:41.340399+00:00\n"
    "**Scope**: evolution-found\n\n"
    "### Anomalies\n\n"
    "- evolution-scan workflow has not run recently (scanner may have stopped)\n"
)

_ALERT_BODY_BOTH = (
    "## Evolution Heartbeat Alert\n\n"
    "**Detected**: 2026-08-14T16:48:41.340399+00:00\n"
    "**Scope**: evolution-found\n\n"
    "### Anomalies\n\n"
    "- evolution-scan workflow has not run recently (scanner may have stopped)\n"
    "- 1 evolution-found issue(s) without associated PR\n"
)


def test_heartbeat_001_anomaly_resolved_auto_closes_alert():
    """VAL-HB-001: anomaly disappeared → alert issue auto-closed + Chinese self-heal comment."""
    open_alerts = [
        {"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR},
    ]
    # Current anomaly set: no anomalies (scanner alive, no issues without PR)
    current_anomalies: set[str] = set()

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=0)
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == [646]

    # Verify gh was called: first to comment, then to close
    gh_calls = [call.args[0] for call in mock_run.call_args_list]
    # Should have a comment call and a close call
    comment_calls = [c for c in gh_calls if "comment" in c]
    close_calls = [c for c in gh_calls if "close" in c]
    assert len(comment_calls) == 1
    assert len(close_calls) == 1
    # The comment body should contain Chinese self-heal text
    # Find the comment call and check its --body argument
    for call in mock_run.call_args_list:
        args = call.args[0]
        if "comment" in args:
            body_idx = args.index("--body") + 1
            body = args[body_idx]
            assert "自愈" in body
            assert "646" in body or "evolution-found" in body.lower() or "已消失" in body


def test_heartbeat_001b_both_anomalies_cleared():
    """VAL-HB-001 variant: issue with both anomalies, both cleared → close."""
    open_alerts = [
        {"number": 700, "body": _ALERT_BODY_BOTH},
    ]
    current_anomalies: set[str] = set()

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=0)
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == [700]


def test_heartbeat_002_anomaly_persists_no_close():
    """VAL-HB-002: anomaly still present → alert stays OPEN, zero close actions."""
    open_alerts = [
        {"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR},
    ]
    # Current anomaly set: issues_without_pr still present
    current_anomalies: set[str] = {"issues_without_pr"}

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=0)
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == []
    # No gh calls should have been made for close or comment
    for call in mock_run.call_args_list:
        args = call.args[0]
        assert "close" not in args, "Should not close when anomaly persists"


def test_heartbeat_002b_partial_clear_no_close():
    """VAL-HB-002 variant: one anomaly cleared but other persists → no close."""
    open_alerts = [
        {"number": 700, "body": _ALERT_BODY_BOTH},
    ]
    # Only scanner_stale persists; issues_without_pr cleared
    current_anomalies: set[str] = {"scanner_stale"}

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=0)
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == []


def test_heartbeat_003_no_anomaly_no_action():
    """VAL-HB-003: no current anomalies, no open alerts → zero close, zero create."""
    current_anomalies: set[str] = set()
    open_alerts: list[dict] = []

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=0)
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == []
    mock_run.assert_not_called()


def test_extract_recorded_anomalies_from_body():
    """Unit: parse anomaly types from alert issue body."""
    assert evolution_heartbeat.extract_recorded_anomalies(_ALERT_BODY_ISSUES_WITHOUT_PR) == {
        "issues_without_pr"
    }
    assert evolution_heartbeat.extract_recorded_anomalies(_ALERT_BODY_SCANNER_STALE) == {
        "scanner_stale"
    }
    assert evolution_heartbeat.extract_recorded_anomalies(_ALERT_BODY_BOTH) == {
        "scanner_stale",
        "issues_without_pr",
    }
    assert evolution_heartbeat.extract_recorded_anomalies("") == set()


def test_compute_current_anomalies_from_checks():
    """Unit: compute current anomaly set from liveness + coverage results."""
    # Scanner alive, no issues without PR → empty
    assert (
        evolution_heartbeat.compute_current_anomalies(
            {"alive": True},
            {"issues_without_pr": 0},
        )
        == set()
    )

    # Scanner stale → scanner_stale
    assert evolution_heartbeat.compute_current_anomalies(
        {"alive": False},
        {"issues_without_pr": 0},
    ) == {"scanner_stale"}

    # Issues without PR → issues_without_pr
    assert evolution_heartbeat.compute_current_anomalies(
        {"alive": True},
        {"issues_without_pr": 3},
    ) == {"issues_without_pr"}

    # Both
    assert evolution_heartbeat.compute_current_anomalies(
        {"alive": False},
        {"issues_without_pr": 1},
    ) == {"scanner_stale", "issues_without_pr"}


# ---------------------------------------------------------------------------
# VAL-HB-004: fail-closed hardening
# ---------------------------------------------------------------------------


def test_heartbeat_004_check_pr_coverage_gh_failure_marks_data_unknown():
    """VAL-HB-004: gh subprocess failure in check_pr_coverage must NOT return
    issues_without_pr=0 with data_ok=True. Must signal data_ok=False."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        # Simulate gh issue list failing (transient auth error / network)
        mock_run.return_value = _gh_result(returncode=1, stderr="fatal: unable to access")
        result = evolution_heartbeat.check_pr_coverage()

    assert result["data_ok"] is False, "check_pr_coverage must set data_ok=False when gh fails"


def test_heartbeat_004_resolve_cleared_alerts_skips_when_coverage_data_unknown():
    """VAL-HB-004: resolve_cleared_alerts must zero-close when coverage data is unknown.
    Even if anomalies appear 'cleared', we must not self-heal on unreliable data."""
    open_alerts = [
        {"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR},
    ]
    # current_anomalies is empty (would look like anomaly cleared)
    current_anomalies: set[str] = set()

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
            coverage_data_ok=False,
        )

    assert closed == [], "Must not close any alerts when coverage data is unknown"
    mock_run.assert_not_called(), "No gh calls should be made when data is unknown"


def test_heartbeat_004_main_skips_self_heal_on_coverage_data_unknown():
    """VAL-HB-004: main() must skip self-heal when check_pr_coverage reports data_ok=False."""
    runs = [_recent_run(0.5, "success")]  # scanner alive
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.list_open_alert_issues") as mock_list,
    ):
        # gh run list succeeds (scanner alive)
        # gh issue list for check_pr_coverage fails
        def side_effect(args, **kwargs):
            if "run" in args and "list" in args:
                return _gh_result(json.dumps(runs))
            if "issue" in args and "list" in args and "--label" in args:
                # This is check_pr_coverage's gh issue list call → fail
                label_idx = args.index("--label") + 1
                if args[label_idx] == evolution_heartbeat.EVOLUTION_FOUND_LABEL:
                    return _gh_result(returncode=1, stderr="network error")
                # This is list_open_alert_issues → return empty
                return _gh_result("[]")
            return _gh_result(returncode=0)

        mock_run.side_effect = side_effect
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_list.return_value = [{"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR}]

        rc = evolution_heartbeat.main()

    # Scanner alive + coverage unknown → no anomaly from coverage, but self-heal skipped
    # Exit 0 because no confirmed anomaly
    assert rc == 0

    # Strengthened assertion: verify zero gh issue close/comment subprocess calls
    # (not just "skip self-heal" but actively prove no gh close/comment was invoked)
    close_or_comment_calls = [
        c
        for c in mock_run.call_args_list
        if ("comment" in c.args[0] or "close" in c.args[0])
        and "run" not in c.args[0]  # exclude "gh run list"
    ]
    assert len(close_or_comment_calls) == 0, (
        f"Zero gh close/comment calls expected when coverage data unknown, "
        f"but found {len(close_or_comment_calls)}: {[c.args[0] for c in close_or_comment_calls]}"
    )


# ---------------------------------------------------------------------------
# Close/comment returncode hardening
# ---------------------------------------------------------------------------


def test_heartbeat_close_failure_not_added_to_closed_list():
    """gh issue close fails → issue NOT in closed list, error logged."""
    open_alerts = [
        {"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR},
    ]
    current_anomalies: set[str] = set()

    with patch("evolution_heartbeat.subprocess.run") as mock_run:

        def side_effect(args, **kwargs):
            if "comment" in args:
                return _gh_result(returncode=0)  # comment succeeds
            if "close" in args:
                return _gh_result(returncode=1, stderr="permission denied")  # close fails
            return _gh_result(returncode=0)

        mock_run.side_effect = side_effect
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == [], "Failed close must not be in closed list"


def test_heartbeat_comment_failure_prevents_close():
    """gh issue comment fails → skip close entirely (no orphan close without audit trail)."""
    open_alerts = [
        {"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR},
    ]
    current_anomalies: set[str] = set()

    with patch("evolution_heartbeat.subprocess.run") as mock_run:

        def side_effect(args, **kwargs):
            if "comment" in args:
                return _gh_result(returncode=1, stderr="rate limited")  # comment fails
            if "close" in args:
                return _gh_result(returncode=0)  # close would succeed
            return _gh_result(returncode=0)

        mock_run.side_effect = side_effect
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == [], "Close must be skipped when comment fails"
    # Verify close was NOT called (no orphan close)
    for call in mock_run.call_args_list:
        args = call.args[0]
        if "close" in args and "comment" not in args:
            raise AssertionError("Close should not be called when comment fails")


# ---------------------------------------------------------------------------
# String coupling elimination: roundtrip test
# ---------------------------------------------------------------------------


def test_anomaly_text_roundtrip_scanner_stale():
    """create_alert_issue body must be parseable by extract_recorded_anomalies.
    This roundtrip test prevents wording drift that would cause silent never-heal."""
    # Simulate what create_alert_issue writes for scanner_stale
    body = evolution_heartbeat._build_alert_body(scanner_stale=True, issues_without_pr=0)
    parsed = evolution_heartbeat.extract_recorded_anomalies(body)
    assert parsed == {"scanner_stale"}, (
        f"Roundtrip failed: create_alert_issue body not parseable. Got {parsed}"
    )


def test_anomaly_text_roundtrip_issues_without_pr():
    """Roundtrip: issues_without_pr anomaly text."""
    body = evolution_heartbeat._build_alert_body(scanner_stale=False, issues_without_pr=3)
    parsed = evolution_heartbeat.extract_recorded_anomalies(body)
    assert parsed == {"issues_without_pr"}, (
        f"Roundtrip failed: create_alert_issue body not parseable. Got {parsed}"
    )


def test_anomaly_text_roundtrip_both():
    """Roundtrip: both anomalies."""
    body = evolution_heartbeat._build_alert_body(scanner_stale=True, issues_without_pr=2)
    parsed = evolution_heartbeat.extract_recorded_anomalies(body)
    assert parsed == {"scanner_stale", "issues_without_pr"}, (
        f"Roundtrip failed: create_alert_issue body not parseable. Got {parsed}"
    )


def test_anomaly_constants_match():
    """Module-level constants used by both producer and consumer must be identical."""
    # Verify the constants exist and are used consistently
    assert hasattr(evolution_heartbeat, "_ANOMALY_SCANNER_STALE_MARKER")
    assert hasattr(evolution_heartbeat, "_ANOMALY_ISSUES_WITHOUT_PR_MARKER")
    assert hasattr(evolution_heartbeat, "_SELF_HEAL_MARKER")

    # Verify extract_recorded_anomalies uses the constants
    body_with_scanner = f"some text {evolution_heartbeat._ANOMALY_SCANNER_STALE_MARKER} more text"
    assert evolution_heartbeat.extract_recorded_anomalies(body_with_scanner) == {"scanner_stale"}

    body_with_pr = f"some text {evolution_heartbeat._ANOMALY_ISSUES_WITHOUT_PR_MARKER} more text"
    assert evolution_heartbeat.extract_recorded_anomalies(body_with_pr) == {"issues_without_pr"}


# ---------------------------------------------------------------------------
# Repeat comment protection (duplicate prevention)
# ---------------------------------------------------------------------------


def test_issue_has_self_heal_comment_detects_existing():
    """_issue_has_self_heal_comment: detects existing self-heal comment."""
    comments_json = json.dumps(
        {
            "comments": [
                {"body": "Some regular comment"},
                {"body": "🩹 **自愈**：以下异常已消失，自动关闭此告警：\n\n- test"},
            ]
        }
    )
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(stdout=comments_json)
        result = evolution_heartbeat._issue_has_self_heal_comment(646)

    assert result is True
    # Verify gh was called correctly
    mock_run.assert_called_once()
    args = mock_run.call_args[0][0]
    assert args[:3] == ["gh", "issue", "view"]
    assert "646" in args


def test_issue_has_self_heal_comment_no_match():
    """_issue_has_self_heal_comment: no self-heal marker → False."""
    comments_json = json.dumps(
        {
            "comments": [
                {"body": "Some regular comment"},
                {"body": "Another comment without the marker"},
            ]
        }
    )
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(stdout=comments_json)
        result = evolution_heartbeat._issue_has_self_heal_comment(646)

    assert result is False


def test_issue_has_self_heal_comment_gh_failure_fail_open():
    """_issue_has_self_heal_comment: gh failure → fail-open (return False)."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=1, stderr="error")
        result = evolution_heartbeat._issue_has_self_heal_comment(646)

    assert result is False


def test_resolve_cleared_alerts_skips_duplicate_comment():
    """resolve_cleared_alerts: existing self-heal comment → skip duplicate, still try close."""
    open_alerts = [
        {"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR},
    ]
    current_anomalies: set[str] = set()

    # Simulate: gh issue view returns existing self-heal comment, close succeeds
    def side_effect(args, **kwargs):
        if "view" in args:  # gh issue view for checking comments
            return _gh_result(
                stdout=json.dumps({"comments": [{"body": "🩹 **自愈**：previous attempt"}]})
            )
        if "close" in args:
            return _gh_result(returncode=0)  # close succeeds this time
        return _gh_result(returncode=0)

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = side_effect
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == [646], "Should close after detecting existing comment"
    # Verify no duplicate comment was posted
    comment_calls = [c for c in mock_run.call_args_list if "comment" in c.args[0]]
    assert len(comment_calls) == 0, "Should not post duplicate self-heal comment"


def test_resolve_cleared_alerts_skips_duplicate_comment_close_fails():
    """resolve_cleared_alerts: existing self-heal comment + close fails → not in closed list."""
    open_alerts = [
        {"number": 646, "body": _ALERT_BODY_ISSUES_WITHOUT_PR},
    ]
    current_anomalies: set[str] = set()

    def side_effect(args, **kwargs):
        if "view" in args:  # gh issue view for checking comments
            return _gh_result(
                stdout=json.dumps({"comments": [{"body": "🩹 **自愈**：previous attempt"}]})
            )
        if "close" in args:
            return _gh_result(returncode=1, stderr="still failing")  # close fails again
        return _gh_result(returncode=0)

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = side_effect
        closed = evolution_heartbeat.resolve_cleared_alerts(
            current_anomalies,
            open_alerts,
        )

    assert closed == [], "Should not add to closed list when close fails"
    # Verify no duplicate comment was posted
    comment_calls = [c for c in mock_run.call_args_list if "comment" in c.args[0]]
    assert len(comment_calls) == 0, "Should not post duplicate self-heal comment"


# ---------------------------------------------------------------------------
# r38 consumer-template-reconciliation: scanner workflow filename env override
# ---------------------------------------------------------------------------


def test_scanner_workflow_default_is_contract_name():
    """r38: without env override, SCANNER_WORKFLOW is the engine contract name."""
    assert evolution_heartbeat.SCANNER_WORKFLOW_DEFAULT == "evolution-scan.yml"
    # Module was imported without EVOLUTION_SCANNER_WORKFLOW set in this suite,
    # so the resolved constant equals the default.
    assert evolution_heartbeat.SCANNER_WORKFLOW == "evolution-scan.yml"


def test_scanner_workflow_env_override_respected():
    """r38: EVOLUTION_SCANNER_WORKFLOW overrides the probed/dispatched filename."""
    import importlib

    old = os.environ.pop("EVOLUTION_SCANNER_WORKFLOW", None)
    try:
        os.environ["EVOLUTION_SCANNER_WORKFLOW"] = "scan.yml"
        mod = importlib.reload(evolution_heartbeat)
        assert mod.SCANNER_WORKFLOW == "scan.yml"
    finally:
        if old is None:
            os.environ.pop("EVOLUTION_SCANNER_WORKFLOW", None)
        else:
            os.environ["EVOLUTION_SCANNER_WORKFLOW"] = old
        importlib.reload(evolution_heartbeat)


def test_scanner_workflow_env_override_whitespace_only_falls_back():
    """r38: blank/whitespace env value falls back to the contract default."""
    import importlib

    old = os.environ.pop("EVOLUTION_SCANNER_WORKFLOW", None)
    try:
        os.environ["EVOLUTION_SCANNER_WORKFLOW"] = "   "
        mod = importlib.reload(evolution_heartbeat)
        assert mod.SCANNER_WORKFLOW == "evolution-scan.yml"
    finally:
        if old is None:
            os.environ.pop("EVOLUTION_SCANNER_WORKFLOW", None)
        else:
            os.environ["EVOLUTION_SCANNER_WORKFLOW"] = old
        importlib.reload(evolution_heartbeat)


def test_scanner_workflow_env_override_used_in_liveness_probe(monkeypatch):
    """r38: check_scanner_liveness probes the overridden filename."""
    monkeypatch.setattr(evolution_heartbeat, "SCANNER_WORKFLOW", "scan.yml")
    runs = [_recent_run(0.5, "success")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    probed_workflow = mock_run.call_args[0][0][mock_run.call_args[0][0].index("--workflow") + 1]
    assert probed_workflow == "scan.yml"


def test_scanner_workflow_env_override_used_in_self_heal_dispatch(monkeypatch):
    """r38: trigger_scanner_dispatch targets the overridden filename."""
    monkeypatch.setattr(evolution_heartbeat, "SCANNER_WORKFLOW", "scan.yml")
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=0)
        result = evolution_heartbeat.trigger_scanner_dispatch()

    assert result == (True, None)
    args = mock_run.call_args[0][0]
    assert args[-1] == "scan.yml"


# ---------------------------------------------------------------------------
# INFRA-578: scanner self-heal dispatch (ported from memory-core hotfix)
# ---------------------------------------------------------------------------


def test_infra578_trigger_scanner_dispatch_success():
    """INFRA-578: dispatch succeeds → (True, None), correct gh workflow run command."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=0)
        result = evolution_heartbeat.trigger_scanner_dispatch()

    assert result == (True, None)
    mock_run.assert_called_once()
    args = mock_run.call_args[0][0]
    expected = [
        "gh",
        "workflow",
        "run",
        *evolution_heartbeat.gh_repo_args(),
        evolution_heartbeat.SCANNER_WORKFLOW,
    ]
    assert args == expected


def test_infra578_trigger_scanner_dispatch_failure():
    """INFRA-578: gh workflow run fails → (False, detail) (alert still raised by main).

    INFRA-722: the stderr detail is returned so the alert issue body can carry
    it (token/permission drift diagnosable from the alert alone).
    """
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=1, stderr="workflow not found")
        result = evolution_heartbeat.trigger_scanner_dispatch()

    assert result[0] is False
    assert "workflow not found" in result[1]


def test_infra722_trigger_scanner_dispatch_403_detail():
    """INFRA-722: HTTP 403 rejection detail is returned verbatim for the alert body."""
    stderr = (
        "could not create workflow dispatch event: HTTP 403: "
        "Resource not accessible by personal access token"
    )
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=1, stderr=stderr)
        accepted, detail = evolution_heartbeat.trigger_scanner_dispatch()

    assert accepted is False
    assert detail == stderr


def test_infra578_trigger_scanner_dispatch_timeout():
    """INFRA-578: subprocess timeout → (False, detail), no exception escapes."""
    with patch(
        "evolution_heartbeat.subprocess.run", side_effect=subprocess.TimeoutExpired("gh", 30)
    ):
        result = evolution_heartbeat.trigger_scanner_dispatch()

    assert result[0] is False
    assert result[1] is not None


def test_infra578_main_stale_scanner_triggers_dispatch():
    """INFRA-578: main() with stale scanner must attempt self-heal dispatch before alerting.

    INFRA-597: with the dispatch mocked to FAIL here, the alert must still be
    created (observability preserved when self-heal is broken).
    """
    runs = [_recent_run(5.0, "success")]  # stale
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch(
            "evolution_heartbeat.trigger_scanner_dispatch", return_value=(False, None)
        ) as mock_dispatch,
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1
    mock_dispatch.assert_called_once()
    # Alert must still be created because dispatch was rejected
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is True
    assert kwargs["issues_without_pr"] == 0


def test_infra578_main_alive_scanner_skips_dispatch():
    """INFRA-578: main() with alive scanner must NOT dispatch (no spurious triggers)."""
    runs = [_recent_run(0.5, "success")]  # alive
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch") as mock_dispatch,
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    mock_dispatch.assert_not_called()


def test_infra578_main_dispatch_failure_still_alerts():
    """INFRA-578: dispatch fails → alert still created, exit 1 (observability preserved)."""
    runs = [_recent_run(5.0, "success")]  # stale
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(False, None)),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is True
    assert kwargs["issues_without_pr"] == 0


# ---------------------------------------------------------------------------
# INFRA-597: alert suppression on successful self-heal dispatch
# ---------------------------------------------------------------------------


def test_infra597_successful_dispatch_suppresses_alert():
    """INFRA-597: stale scanner + dispatch ACCEPTED (non-severe) → no alert issue, exit 0.

    Root cause of the 4-day alert storm (#1046/#1051/#1055/#1059): GitHub
    load-shed dropped cron slots for both workflows; the heartbeat detected a
    transient 5.8h gap, healed it via workflow_dispatch (run completed), and
    STILL created an alert issue that synced to Linear and dispatched an
    agent session. Alert semantics must be "self-heal failed", not "staleness
    occurred".
    """
    runs = [_recent_run(5.0, "success")]  # stale but non-severe (< 8h)
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists") as mock_exists,
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    mock_create.assert_not_called()
    mock_exists.assert_not_called()


def test_infra597_suppression_heals_prior_alert():
    """INFRA-597: dispatch accepted → prior open scanner_stale alert gets self-heal closed.

    This is the #1059 scenario: by the time this fix lands, the transient
    alert may still be open. With suppression active, the current anomaly set
    treats the scanner as recovered, so resolve_cleared_alerts closes it with
    the standard self-heal comment instead of waiting for the next scan run.
    """
    # stale but non-severe (5.0h < 8h)：liveness 数据经 mock 的 check_scanner_liveness
    # 注入（hours_since_last_run=5.0），无需 gh run list 桩数据
    open_alerts = [{"number": 1059, "body": _ALERT_BODY_SCANNER_STALE}]

    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_scanner_liveness") as mock_liveness,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.list_open_alert_issues", return_value=open_alerts),
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue"),
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        mock_liveness.return_value = {
            "alive": False,
            "hours_since_last_run": 5.0,
            "last_status": "success",
            "message": "Scanner stale: last run 5.0h ago",
        }

        # _issue_has_self_heal_comment (gh issue view) → no prior comment;
        # self-heal comment + close succeed
        def side_effect(args, **kwargs):
            if "view" in args:
                return _gh_result(stdout=json.dumps({"comments": []}))
            return _gh_result(stdout="[]", returncode=0)

        mock_run.side_effect = side_effect
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    close_calls = [c.args[0] for c in mock_run.call_args_list if "close" in c.args[0]]
    assert len(close_calls) == 1, "Prior alert #1059 must be self-heal closed"


def test_infra597_severe_outage_alerts_despite_dispatch():
    """INFRA-597: outage > SCANNER_SEVERE_STALENESS_HOURS → alert even if dispatch accepted.

    Repeated dispatch success with no new run appearing implies systemic
    failure (broken workflow, disabled runner, auth issue). The suppression
    must not silence a genuinely long outage.
    """
    runs = [_recent_run(12.0, "success")]  # severe (> 8h)
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is True
    assert kwargs["scanner_stale_hours"] is not None
    assert kwargs["scanner_stale_hours"] > 12.0 - 1.0  # ~12h, not 5h


def test_infra597_suppression_does_not_affect_coverage_anomaly():
    """INFRA-597: suppression only covers scanner_stale; issues_without_pr still alerts."""
    runs = [_recent_run(5.0, "success")]  # stale but non-severe
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 2,
            "total_issues": 5,
            "missing": [11, 12],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is False
    assert kwargs["issues_without_pr"] == 2  # still alerting


def test_infra597_suppression_boundary_exact_severe_threshold():
    """INFRA-597: just BELOW the severe threshold (8h) is NOT severe — suppress.

    Uses 7.9h instead of exactly 8.0h to avoid a time-of-test race: the age is
    recomputed from `runs` timestamps, and a few ms of drift would push a
    nominally-exact 8.0h over the strict `>` boundary and flip the outcome.
    """
    runs = [_recent_run(7.9, "success")]  # below 8h → non-severe
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists") as mock_exists,
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    mock_create.assert_not_called()
    mock_exists.assert_not_called()


def test_infra597_alert_body_includes_stale_hours():
    """INFRA-597: alert body for a dispatch-failed stale carries the outage duration.

    The duration makes the new alert semantics ('self-heal failed or severe')
    visible in the Linear/GitHub mirror without opening the run log.
    """
    body = evolution_heartbeat._build_alert_body(
        scanner_stale=True, issues_without_pr=0, scanner_stale_hours=5.8
    )
    parsed = evolution_heartbeat.extract_recorded_anomalies(body)
    assert parsed == {"scanner_stale"}, "Roundtrip must survive the new suffix"
    assert "5.8h" in body


def test_infra722_alert_body_includes_dispatch_error():
    """INFRA-722: alert body carries the self-heal dispatch rejection detail.

    2026-09-02 incident: a 3h-queued heartbeat executed with the pre-rotation
    DISPATCH_TOKEN snapshot and got HTTP 403; the alert body only said
    'self-heal dispatch failed or outage is severe' — the 403 lived solely in
    run logs. The detail line must appear in the body AND the roundtrip must
    still parse so the self-heal close keeps working.
    """
    stderr = (
        "could not create workflow dispatch event: HTTP 403: "
        "Resource not accessible by personal access token"
    )
    body = evolution_heartbeat._build_alert_body(
        scanner_stale=True, issues_without_pr=0, scanner_stale_hours=3.1, dispatch_error=stderr
    )
    parsed = evolution_heartbeat.extract_recorded_anomalies(body)
    assert parsed == {"scanner_stale"}, "Detail line must not register phantom anomalies"
    assert "self-heal dispatch error" in body
    assert "HTTP 403" in body


def test_infra722_main_passes_dispatch_error_to_alert():
    """INFRA-722: main() forwards the dispatch rejection detail to create_alert_issue."""
    runs = [_recent_run(5.0, "success")]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch(
            "evolution_heartbeat.trigger_scanner_dispatch",
            return_value=(False, "HTTP 403: Resource not accessible by personal access token"),
        ),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["dispatch_error"] == "HTTP 403: Resource not accessible by personal access token"


def test_infra597_severity_threshold_locked():
    """INFRA-597: SCANNER_SEVERE_STALENESS_HOURS must stay well above observed
    transient load-shed gaps (5.8h on 2026-08-28) and below a genuinely dead
    pipeline. Locks the value to force a review if either reality shifts.
    """
    threshold = evolution_heartbeat.SCANNER_SEVERE_STALENESS_HOURS
    assert threshold >= 6, "Must exceed the largest observed transient gap (5.8h)"
    assert threshold <= 24, "A dead pipeline must alert within a day"


# ---------------------------------------------------------------------------
# INFRA-588: heartbeat reverse-watch (scanner → heartbeat self-heal)
# ---------------------------------------------------------------------------


def test_infra588_check_heartbeat_workflow_liveness_alive():
    """INFRA-588: heartbeat ran 1h ago (cron is 2h, threshold 3h) → alive."""
    runs = [_recent_run(1.0, "success")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_heartbeat_workflow_liveness()

    assert result["alive"] is True


def test_infra588_check_heartbeat_workflow_liveness_stale():
    """INFRA-588: heartbeat last ran 5h ago (> 3h threshold) → stale.

    This is the 2026-08-27 scenario: heartbeat cron slots load-shed for 20+ h
    after healing the scanner, leaving the pipeline unwatched.
    """
    runs = [_recent_run(5.0, "success")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_heartbeat_workflow_liveness()

    assert result["alive"] is False
    assert "stale" in result["message"].lower()


def test_infra588_check_heartbeat_workflow_liveness_gh_failure():
    """INFRA-588: gh query fails → not alive (fail-safe, no exception)."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=1, stderr="auth error")
        result = evolution_heartbeat.check_heartbeat_workflow_liveness()

    assert result["alive"] is False
    assert "Cannot query" in result["message"]


def test_infra588_liveness_probe_queries_heartbeat_workflow():
    """INFRA-588: the heartbeat probe must query evolution-heartbeat.yml, not the scan workflow."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps([_recent_run(0.5, "success")]))
        evolution_heartbeat.check_heartbeat_workflow_liveness()

    cmd = mock_run.call_args[0][0]
    assert "evolution-heartbeat.yml" in cmd, f"Probe must target heartbeat workflow, got: {cmd}"
    assert "evolution-scan.yml" not in cmd


def test_infra588_scanner_liveness_queries_scan_workflow():
    """INFRA-588 regression: shared _check_workflow_liveness must not break scanner probe target."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps([_recent_run(0.5, "success")]))
        evolution_heartbeat.check_scanner_liveness()

    cmd = mock_run.call_args[0][0]
    assert "evolution-scan.yml" in cmd, f"Scanner probe must target scan workflow, got: {cmd}"
    assert "evolution-heartbeat.yml" not in cmd


def test_infra588_trigger_heartbeat_dispatch_success():
    """INFRA-588: dispatch succeeds → True, correct gh workflow run command."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(stdout="", returncode=0)
        ok = evolution_heartbeat.trigger_heartbeat_dispatch()

    assert ok is True
    cmd = mock_run.call_args[0][0]
    assert cmd == [
        "gh",
        "workflow",
        "run",
        *evolution_heartbeat.gh_repo_args(),
        evolution_heartbeat.HEARTBEAT_WORKFLOW,
    ]


def test_infra588_trigger_heartbeat_dispatch_failure():
    """INFRA-588: gh workflow run fails → False, no exception escapes."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=1, stderr="workflow disabled")
        ok = evolution_heartbeat.trigger_heartbeat_dispatch()

    assert ok is False


def test_infra588_trigger_heartbeat_dispatch_timeout():
    """INFRA-588: subprocess timeout → False, no exception escapes."""
    with patch(
        "evolution_heartbeat.subprocess.run",
        side_effect=subprocess.TimeoutExpired(cmd="gh", timeout=30),
    ):
        ok = evolution_heartbeat.trigger_heartbeat_dispatch()

    assert ok is False


def test_infra588_threshold_covers_cron_drift():
    """INFRA-588: 2h cron + 1h slack threshold (3h) tolerates the observed 2h18m+ drift.

    Locks HEARTBEAT_LIVENESS_THRESHOLD_HOURS so a future edit cannot silently
    shrink it below the cron interval (which would cause perpetual re-dispatch
    loops) or inflate it so far that a dead heartbeat goes unnoticed.
    """
    cron_hours = 2  # evolution-heartbeat.yml: cron '47 */2 * * *'
    threshold = evolution_heartbeat.HEARTBEAT_LIVENESS_THRESHOLD_HOURS
    assert threshold >= cron_hours + 1, (
        f"Threshold must cover cron + 1h drift slack, got {threshold}h"
    )
    assert threshold <= cron_hours * 3, f"Threshold too loose for a 2h cron, got {threshold}h"


# ---------------------------------------------------------------------------
# INFRA-639: unknown staleness must never impersonate a severe outage
# ---------------------------------------------------------------------------


def test_infra639_probe_failure_yields_none_age_not_inf():
    """INFRA-639: gh failure → hours_since_last_run is None, never float('inf').

    2026-08-30 05:54 alert root cause: the probe initialized the age to inf,
    so a transient gh failure (TLS timeout) was classified as a severe outage
    and leaked "for infh" into the alert body.
    """
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(returncode=1, stderr="TLS handshake timeout")
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert result["hours_since_last_run"] is None
    assert result["liveness_data_ok"] is False
    assert result["hours_since_last_run"] != float("inf")


def test_infra639_no_runs_yields_none_age():
    """INFRA-639: zero runs in history → None age with data flag unset, no inf."""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result("[]")
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert result["hours_since_last_run"] is None
    assert result["liveness_data_ok"] is False


def test_infra639_unparseable_timestamps_yield_none_age():
    """INFRA-639: runs exist but no parseable createdAt → None age, stale message
    must not attempt to format the unknown duration."""
    runs = [{"status": "completed", "conclusion": "success", "createdAt": "not-a-date"}]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert result["hours_since_last_run"] is None
    assert result["liveness_data_ok"] is False
    assert "unreadable" in result["message"]


def test_infra639_unknown_age_accepted_dispatch_suppresses_alert():
    """INFRA-639: probe failed (age=None) + dispatch ACCEPTED → no alert, exit 0.

    The incident scenario: the probe could not read scanner run history, the
    age defaulted to inf, inf > 8h classified the outage as severe, and the
    alert fired despite the self-heal dispatch succeeding (2026-08-30 05:54).
    Unknown age must suppress exactly like a non-severe stale.
    """
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists") as mock_exists,
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        # gh run list fails → liveness probe error path (age None)
        mock_run.return_value = _gh_result(returncode=1, stderr="TLS handshake timeout")
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    mock_create.assert_not_called()
    mock_exists.assert_not_called()


def test_infra639_unknown_age_dispatch_rejected_still_alerts_without_inf():
    """INFRA-639: probe failed + dispatch REJECTED → alert still fires (correct),
    but the body must say "duration unknown" instead of formatting inf as "infh"."""
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(False, None)),
    ):
        mock_run.return_value = _gh_result(returncode=1, stderr="TLS handshake timeout")
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is True
    assert kwargs["scanner_stale_hours"] is None

    # The rendered body must never contain an inf artifact
    body = evolution_heartbeat._build_alert_body(
        scanner_stale=True, issues_without_pr=0, scanner_stale_hours=kwargs["scanner_stale_hours"]
    )
    assert "inf" not in body.replace("info", ""), "Body must not leak float('inf') as 'infh'"
    assert "duration unknown" in body
    # Roundtrip must still parse so self-heal close keeps working
    assert evolution_heartbeat.extract_recorded_anomalies(body) == {"scanner_stale"}


def test_infra639_severe_classification_requires_measured_age():
    """INFRA-639: only a *measured* age above the threshold is severe.

    Guards the main() classification contract: None (unknown) must never
    satisfy the severe condition, while a real 12h measurement still does.
    """
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        # Real measured 12h stale → severe → alert despite accepted dispatch
        runs = [_recent_run(12.0, "success")]
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1, "A measured 12h outage is severe and must alert"
    mock_create.assert_called_once()
    assert mock_create.call_args.kwargs["scanner_stale_hours"] > 11.0


def test_infra639_alive_probe_reports_data_ok():
    """INFRA-639: successful probe (alive) → liveness_data_ok=True, age numeric."""
    runs = [_recent_run(0.5, "success")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    assert result["liveness_data_ok"] is True
    assert isinstance(result["hours_since_last_run"], float)


def test_infra639_measured_stale_reports_data_ok():
    """INFRA-639: stale but measured (5h) → age numeric and data_ok=True."""
    runs = [_recent_run(5.0, "success")]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert result["liveness_data_ok"] is True
    assert result["hours_since_last_run"] is not None
    assert result["hours_since_last_run"] > 4.0


# ---------------------------------------------------------------------------
# F5: conclusion_streak penetration through self-heal suppression
# (INFRA-1314 semantics update: a fresh failure streak is "alive by age" —
# see test_infra1314_fresh_failure_streak_alive_by_age below for the new rule)
# ---------------------------------------------------------------------------


def test_conclusion_streak_penetrates_dispatch_suppression():
    """F5: 3 consecutive failures, all OLDER than threshold + dispatch accepted → rc==1 + alert.

    Root cause of INFRA-597 age-type silence: 3x failure streaks were getting
    suppressed by the self-heal mechanism. The failure streak should penetrate
    the suppression chain so alerts are created when there are 3 consecutive
    failures regardless of dispatch acceptance.

    INFRA-1314: streak runs must be beyond the liveness age threshold for the
    workflow to count as stale (fresh-but-failing is a data anomaly, not a dead
    pipeline), so this test ages the runs past 2h.
    """
    # Create 3 runs all with "failure" conclusion, all older than the threshold
    runs = [
        _recent_run(2.5, "failure"),  # newest
        _recent_run(3.5, "failure"),
        _recent_run(4.5, "failure"),  # oldest of the 3
    ]

    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
        }
        rc = evolution_heartbeat.main()

    # Should return 1 (alert condition) and create alert despite dispatch being accepted
    assert rc == 1
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is True
    assert kwargs["issues_without_pr"] == 0


def test_conclusion_streak_keeps_existing_scanner_stale_alert_open():
    """F5: streak scenario keeps existing scanner_stale alert open (no close call).

    With failure streak + dispatch accepted, effective_liveness.alive=False keeps
    scanner_stale in current_anomalies, so resolve_cleared_alerts does NOT close
    the existing alert. The test verifies:
    - rc == 1 (alert condition: stale_alertable=True due to streak)
    - No gh issue close call is made (existing alert remains open)
    """
    runs = [
        _recent_run(0.5, "failure"),
        _recent_run(1.5, "failure"),
        _recent_run(2.5, "failure"),
    ]

    open_alerts = [{"number": 1001, "body": _ALERT_BODY_SCANNER_STALE}]

    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_scanner_liveness") as mock_liveness,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.list_open_alert_issues", return_value=open_alerts),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(True, None)),
        patch("evolution_heartbeat.alert_issue_exists", return_value=True),  # Existing alert
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        # Mock liveness to return a failure streak
        mock_liveness.return_value = {
            "alive": False,
            "hours_since_last_run": 5.0,
            "liveness_data_ok": True,
            "last_status": "failure",
            "conclusion_streak": True,  # F5: failure streak (aged beyond threshold)
            "message": "Scanner stale: last 3 runs concluded failure",
        }

        # Set up the subprocess calls properly for the various commands
        def side_effect(args, **kwargs):
            if "issue" in args and "view" in args:
                # Return issue with no self-heal comment
                return _gh_result(stdout=json.dumps({"comments": []}))
            elif "issue" in args and "comment" in args:
                return _gh_result(stdout="", returncode=0)
            elif "issue" in args and "close" in args:
                return _gh_result(stdout="", returncode=0)
            else:
                return _gh_result(json.dumps(runs))

        mock_run.side_effect = side_effect
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
            "data_ok": True,
        }

        rc = evolution_heartbeat.main()

    # INFRA-1314: existing open alert tracks the anomaly → not a NEW failure.
    # rc == 0 (observe-and-report succeeded); the alert stays open until the
    # anomaly clears and resolve_cleared_alerts closes it.
    assert rc == 0, f"Expected rc==0 (known anomaly, open alert), got {rc}"

    # Verify no gh issue close call is made (existing alert remains open)
    close_calls = [
        call for call in mock_run.call_args_list if "issue" in str(call) and "close" in str(call)
    ]
    assert len(close_calls) == 0, f"Expected no 'issue close' calls, but got {len(close_calls)}"


def test_timed_out_streak_marks_stale():
    """D4: 3 consecutive timed_out conclusions, aged beyond threshold → stale.

    INFRA-1314: the streak only marks stale when the newest run is also older
    than the liveness threshold (age-gated conclusion dimension).
    """
    runs = [
        _recent_run(2.5, "timed_out"),  # newest (beyond 2h threshold)
        _recent_run(3.5, "timed_out"),
        _recent_run(4.5, "timed_out"),  # oldest of the 3
    ]

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "stale" in result["message"].lower()


def test_cancelled_streak_marks_stale():
    """D4: 3 consecutive cancelled conclusions, aged beyond threshold → stale."""
    runs = [
        _recent_run(2.5, "cancelled"),  # newest (beyond 2h threshold)
        _recent_run(3.5, "cancelled"),
        _recent_run(4.5, "cancelled"),  # oldest of the 3
    ]

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "stale" in result["message"].lower()


def test_mixed_failure_conclusions_streak_marks_stale():
    """D4: mixed failure/timed_out/cancelled in 3-run window, aged → stale."""
    runs = [
        _recent_run(2.5, "failure"),  # newest (beyond 2h threshold)
        _recent_run(3.5, "timed_out"),
        _recent_run(4.5, "cancelled"),  # oldest of the 3
    ]

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is False
    assert "stale" in result["message"].lower()


def test_infra1314_fresh_failure_streak_alive_by_age():
    """INFRA-1314: fresh failure streak must NOT mark the workflow stale.

    2026-10 budget-alert root cause: a persistent data anomaly made every
    heartbeat run fail; the fresh-but-failing streak was classified as "stale",
    so the reverse watcher re-dispatched the heartbeat every scanner tick and
    each re-run failed again — 179 no-op dispatches in one week. A fresh run
    (whatever its conclusion) proves the workflow is being triggered; alive by
    age with the streak exposed for observability.
    """
    runs = [
        _recent_run(0.5, "failure"),  # newest, fresh
        _recent_run(1.5, "failure"),
        _recent_run(2.0, "failure"),
    ]

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    assert result["alive"] is True
    assert result["conclusion_streak"] is True
    assert "data anomaly" in result["message"]


def test_infra1314_dispatch_throttle_blocks_rapid_redispatch(tmp_path):
    """INFRA-1314: a dispatch recorded within the cooldown blocks the next one."""
    from evolution_heartbeat import _dispatch_throttled, _record_dispatch

    # autouse fixture _isolate_dispatch_throttle already points the module at a sandbox
    assert _dispatch_throttled("evolution-scan.yml") is False  # no marker yet
    _record_dispatch("evolution-scan.yml")
    assert _dispatch_throttled("evolution-scan.yml") is True  # fresh marker
    # Expired marker stops blocking
    marker = (
        evolution_heartbeat._DISPATCH_THROTTLE_DIR / "dispatch-throttle-evolution-scan.yml.json"
    )
    data = json.loads(marker.read_text())
    old = (
        datetime.now(UTC)
        - timedelta(seconds=evolution_heartbeat.SELF_HEAL_DISPATCH_COOLDOWN_SECONDS + 60)
    ).isoformat()
    data["timestamp"] = old
    marker.write_text(json.dumps(data))
    assert _dispatch_throttled("evolution-scan.yml") is False


def test_infra1314_trigger_scanner_dispatch_respects_cooldown(tmp_path):
    """INFRA-1314: within cooldown, trigger_scanner_dispatch short-circuits without gh.

    Throttling is the mechanism WORKING (a heal was dispatched within the
    window), so the verdict is accepted=True with a "throttled:" notice —
    main() keeps the INFRA-597 suppression holding instead of alerting on a
    pending heal (and the notice never enters the INFRA-722 dispatch_error
    channel, which is reserved for API/token rejections).
    """
    # autouse fixture points the throttle dir at a per-test sandbox
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        evolution_heartbeat._record_dispatch(evolution_heartbeat.SCANNER_WORKFLOW)
        accepted, detail = evolution_heartbeat.trigger_scanner_dispatch()

    assert accepted is True
    assert detail is not None and detail.startswith("throttled:")
    mock_run.assert_not_called()


def test_infra1314_known_anomaly_with_open_alert_exits_zero():
    """INFRA-1314: anomaly already tracked by an open alert issue → exit 0.

    The weekly budget alert traced 165 failing heartbeat runs to this path:
    a triaged anomaly (issue without PR) kept every scheduled tick exiting 1
    for days. A known, already-reported anomaly is not a new failure — the
    observe-and-report job succeeded.
    """
    runs = [_recent_run(0.5, "success")]  # scanner alive
    open_alerts = [
        # open alert whose body records the issues_without_pr anomaly
        {"number": 1001, "body": "- 3 evolution-found issue(s) without associated PR"}
    ]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.list_open_alert_issues", return_value=open_alerts),
        patch("evolution_heartbeat.alert_issue_exists", return_value=True),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat") as mock_marker,
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 3,
            "total_issues": 3,
            "missing": [191, 184, 183],
            "data_ok": True,
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    mock_create.assert_not_called()
    mock_marker.assert_called_once()
    # anomaly_count = 1 (issues_without_pr only; scanner alive)
    assert mock_marker.call_args.args == (1,)


def test_success_in_window_breaks_streak():
    """F5 regression: success in the 3-run window breaks the failure streak → alive."""
    runs = [
        _recent_run(0.5, "success"),  # newest
        _recent_run(1.5, "failure"),
        _recent_run(2.5, "failure"),  # Would be streak if not for the success at front
    ]

    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result(json.dumps(runs))
        result = evolution_heartbeat.check_scanner_liveness()

    # With success in the window, it should not be considered a failure streak,
    # so should fall back to age-based assessment
    assert result["alive"] is True  # Since most recent run is success and fresh


# ---------------------------------------------------------------------------
# VAL-MIRROR-004/006/007: PR_CHECK_WINDOW 扩窗 + r1-dispatched SLA 黄红分级
# ---------------------------------------------------------------------------


def _iso_hours_ago(hours_ago: float) -> str:
    """Create an ISO createdAt timestamp N hours ago (gh issue list format)."""
    return (datetime.now(UTC) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dispatched_issue(number: int, hours_ago: float) -> dict:
    """r1-dispatched open issue without PR, created N hours ago."""
    return {
        "number": number,
        "title": f"[evolution] RULE_{number}",
        "createdAt": _iso_hours_ago(hours_ago),
        "labels": ["r1-dispatched"],
    }


def test_pr_check_window_issue_limit_is_50():
    """VAL-MIRROR-004: PR_CHECK_WINDOW_ISSUES 10→50（13 张存量卡场景无漏检）。"""
    assert evolution_heartbeat.PR_CHECK_WINDOW_ISSUES == 50


def test_check_pr_coverage_passes_window_limit_to_gh_issue_list():
    """VAL-MIRROR-004: gh issue list --limit 必须取自 PR_CHECK_WINDOW_ISSUES 常量。"""
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result("[]")
        evolution_heartbeat.check_pr_coverage()

    list_calls = [c for c in mock_run.call_args_list if c.args[0][0] == "gh"]
    assert len(list_calls) == 1
    args = list_calls[0].args[0]
    limit_idx = args.index("--limit")
    assert args[limit_idx + 1] == str(evolution_heartbeat.PR_CHECK_WINDOW_ISSUES)


def test_check_pr_coverage_json_projection_contract():
    """VAL-MIRROR-006 契约锁定：gh issue list 的 --json 投影必须含 labels，
    且 mock 工厂载荷键集合与投影字段一致。

    回归背景：投影缺 labels → issue.get("labels") 恒空 → r1-dispatched SLA
    分桶永不命中（黄态不可达），而单测 mock 载荷自带 labels 形成假绿。
    双侧断言确保投影与 mock 契约任何一侧漂移都立刻失败。
    """
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.return_value = _gh_result("[]")
        evolution_heartbeat.check_pr_coverage()

    list_calls = [c for c in mock_run.call_args_list if c.args[0][0] == "gh"]
    assert len(list_calls) == 1
    args = list_calls[0].args[0]
    json_idx = args.index("--json")
    fields = {f.strip() for f in args[json_idx + 1].split(",")}

    assert "labels" in fields, "gh issue list --json 投影必须含 labels（SLA 分桶依赖）"
    assert set(_dispatched_issue(0, 1.0).keys()) == fields, (
        "mock 工厂载荷键必须与 --json 投影字段一致（防 mock 与真实契约漂移）"
    )


def test_check_pr_coverage_thirteen_open_cards_all_inspected():
    """VAL-MIRROR-004: 构造 13 张 open 卡 → 全部纳入检查（旧 limit=10 必漏检）。"""
    issues = [
        {"number": 200 + i, "title": f"[evolution] RULE_{i:03d}", "createdAt": _iso_hours_ago(1.0)}
        for i in range(13)
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = [_gh_result(json.dumps(issues))] + [
            _gh_result("[]") for _ in range(13)
        ]
        result = evolution_heartbeat.check_pr_coverage()

    assert result["total_issues"] == 13
    assert result["issues_without_pr"] == 13
    assert result["missing"] == list(range(200, 213))


def test_dispatch_sla_constant_follows_freshness_precedent():
    """VAL-MIRROR-006: 派发 SLA 阈值为模块级常量（仿 FRESHNESS_THRESHOLD_HOURS 先例），48h。"""
    assert evolution_heartbeat.DISPATCH_SLA_HOURS == 48


def test_dispatched_within_sla_is_yellow_excluded_from_red():
    """VAL-MIRROR-006: r1-dispatched 卡 SLA 内无 PR → 黄，不计入 issues_without_pr 红。"""
    issues = [
        _dispatched_issue(301, 2.0),
        {  # 未打标 → 仍是红（issues_without_pr）
            "number": 302,
            "title": "[evolution] RULE_302",
            "createdAt": _iso_hours_ago(2.0),
            "labels": [],
        },
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = [_gh_result(json.dumps(issues)), _gh_result("[]"), _gh_result("[]")]
        result = evolution_heartbeat.check_pr_coverage()

    assert result["issues_without_pr"] == 1  # 只有未打标的 302
    assert result["missing"] == [301, 302]  # missing 仍记录全部无 PR 卡
    assert result["dispatched_within_sla"] == [301]
    assert result["dispatched_over_sla"] == []


def test_dispatched_over_sla_is_red():
    """VAL-MIRROR-006: r1-dispatched 卡超 SLA 无 PR → 红（dispatched_over_sla）。"""
    issues = [_dispatched_issue(303, 72.0)]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = [_gh_result(json.dumps(issues)), _gh_result("[]")]
        result = evolution_heartbeat.check_pr_coverage()

    assert result["dispatched_over_sla"] == [303]
    assert result["dispatched_within_sla"] == []
    assert result["issues_without_pr"] == 0  # 已派发卡不判红（由 SLA 维度接管）


def test_dispatched_card_with_pr_auto_clears():
    """VAL-MIRROR-007: PR 出现 → 豁免自动解除（黄/红桶全空，无人工标签参与）。"""
    issues = [_dispatched_issue(304, 1.0)]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = [
            _gh_result(json.dumps(issues)),
            # gh pr list 命中 PR（EVO-F-01 批量搜索返回的载荷含命中文本，
            # 真实 gh --search "304" 返回的 PR 必然在 title/body 提及 #304）
            _gh_result(json.dumps([{"number": 9, "title": "fix: close #304", "body": ""}])),
        ]
        result = evolution_heartbeat.check_pr_coverage()

    assert result["issues_without_pr"] == 0
    assert result["dispatched_within_sla"] == []
    assert result["dispatched_over_sla"] == []


def test_dispatched_label_matching_is_trimmed_casefolded():
    """标签匹配 trim+大小写折叠（闸门语义与 R1 闸①一致，防御标签形态漂移）。"""
    issues = [_dispatched_issue(305, 1.0)]
    issues[0]["labels"] = [" R1-Dispatched "]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = [_gh_result(json.dumps(issues)), _gh_result("[]")]
        result = evolution_heartbeat.check_pr_coverage()

    assert result["dispatched_within_sla"] == [305]
    assert result["issues_without_pr"] == 0


def test_dispatched_missing_created_at_counts_over_sla():
    """createdAt 缺失/不可解析的已派发卡 → 归红（fail-loud，不静默豁免）。"""
    issues = [
        {
            "number": 306,
            "title": "[evolution] RULE_306",
            "createdAt": "",
            "labels": ["r1-dispatched"],
        }
    ]
    with patch("evolution_heartbeat.subprocess.run") as mock_run:
        mock_run.side_effect = [_gh_result(json.dumps(issues)), _gh_result("[]")]
        result = evolution_heartbeat.check_pr_coverage()

    assert result["dispatched_over_sla"] == [306]
    assert result["dispatched_within_sla"] == []


def test_alert_body_sla_red_wording_roundtrip():
    """VAL-MIRROR-006: 超 SLA 文案含分级标记且可被 extract_recorded_anomalies 回读。"""
    body = evolution_heartbeat._build_alert_body(
        scanner_stale=False, issues_without_pr=0, dispatched_over_sla=[404, 405]
    )
    assert "404" in body and "405" in body
    assert str(evolution_heartbeat.DISPATCH_SLA_HOURS) in body
    parsed = evolution_heartbeat.extract_recorded_anomalies(body)
    assert parsed == {"issues_without_pr"}, "SLA 文案必须复用 issues_without_pr 标记（回读一致）"


def test_main_dispatched_within_sla_yellow_returns_0():
    """VAL-MIRROR-006: 黄态——SLA 内已派发无 PR → 记 monitor heartbeat 且不 exit 1、不建告警。"""
    runs = [_recent_run(0.5, "success")]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat") as mock_monitor,
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 1,
            "missing": [301],
            "data_ok": True,
            "dispatched_within_sla": [301],
            "dispatched_over_sla": [],
        }
        rc = evolution_heartbeat.main()

    assert rc == 0, "黄态（SLA 内已派发）不得 exit 1"
    mock_create.assert_not_called()
    mock_monitor.assert_called_once_with(0)  # 记 monitor heartbeat（无红异常）


def test_main_dispatched_over_sla_red_returns_1():
    """VAL-MIRROR-006: 红态——超 SLA → exit 1 且告警携带超 SLA 分级信息。"""
    runs = [_recent_run(0.5, "success")]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 1,
            "missing": [404],
            "data_ok": True,
            "dispatched_within_sla": [],
            "dispatched_over_sla": [404],
        }
        rc = evolution_heartbeat.main()

    assert rc == 1, "红态（超 SLA）必须 exit 1"
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["dispatched_over_sla"] == [404]
    assert kwargs["issues_without_pr"] == 0


def test_no_triaged_manual_exemption_logic():
    """VAL-MIRROR-007: heartbeat 不得引入 triaged 类人工豁免（豁免由状态推出、PR 出现自动解除）。"""
    source = Path(evolution_heartbeat.__file__).read_text()
    assert "triaged" not in source.lower(), "禁止 triaged 类人工豁免逻辑"


# ---------------------------------------------------------------------------
# INFRA-1314 review-follow-up fixes (PR #298 gate-held findings)
# ---------------------------------------------------------------------------


def test_infra1314_new_anomaly_not_swallowed_by_existing_alert():
    """P1 dedup: existing alert covers issues_without_pr only → new scanner_stale
    must NOT be swallowed; a second alert is created (per-anomaly dedup)."""
    runs = [_recent_run(5.0, "success")]  # scanner stale (beyond 2h threshold)
    existing_alerts = [
        # open alert tracking ONLY issues_without_pr (the long-lived anomaly)
        {"number": 1001, "body": "- 3 evolution-found issue(s) without associated PR"}
    ]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.list_open_alert_issues", return_value=existing_alerts),
        patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(False, "403")),
        patch("evolution_heartbeat.alert_issue_exists", return_value=True),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 1,
            "total_issues": 1,
            "missing": [1001],
            "data_ok": True,
        }
        rc = evolution_heartbeat.main()

    assert rc == 1, "new anomaly must signal (exit 1)"
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_stale"] is True, "new scanner_stale must reach its own alert"


def test_infra1314_known_anomalies_all_covered_still_exits_zero():
    """P1 dedup: open alert already covers every current anomaly → skip + exit 0."""
    runs = [_recent_run(0.5, "success")]  # scanner alive
    existing_alerts = [
        {"number": 1001, "body": "- 3 evolution-found issue(s) without associated PR"}
    ]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.list_open_alert_issues", return_value=existing_alerts),
        patch("evolution_heartbeat.alert_issue_exists", return_value=True),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat") as mock_marker,
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 3,
            "total_issues": 3,
            "missing": [191, 184, 183],
            "data_ok": True,
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    mock_create.assert_not_called()
    mock_marker.assert_called_once()


def test_infra1314_non_dict_marker_json_never_crashes(tmp_path):
    """P3: marker holding valid non-object JSON ('null', list) must not raise —
    throttle bookkeeping must never break the heal itself."""
    marker = evolution_heartbeat._throttle_marker_path("evolution-scan.yml")
    marker.parent.mkdir(parents=True, exist_ok=True)
    for payload in ("null", "[]", '"string"'):
        marker.write_text(payload)
        assert evolution_heartbeat._dispatch_throttled("evolution-scan.yml") is False


def test_infra1314_marker_in_workflow_cache_contract():
    """P1: the 6h cooldown must span CI runs, so the marker file is pinned to
    cross-run storage — the scan workflow's cache step restores it, the scan
    post-run save and the heartbeat save step persist it, and the file is
    gitignored as runtime state. If any of these drift (path renamed, cache
    step removed, save dropped), the throttle silently degrades to per-run
    state again — this test makes that regression loud instead.

    The heartbeat restore step must be restore-only (a full actions/cache
    would post-save the whole .evolution workspace into the history family,
    racing the scanner's own post-run save) and its restore-keys must list
    the cooldown prefix before the history prefix (ordered fallback), or the
    saved marker is never read back."""
    import yaml

    repo_root = Path(evolution_heartbeat.__file__).resolve().parents[3]
    marker_rel = ".evolution/dispatch-throttle-"
    cache_sha = "55cc8345863c7cc4c66a329aec7e433d2d1c52a9"

    scan = yaml.safe_load((repo_root / ".github/workflows/evolution-scan.yml").read_text())
    scan_steps = {s.get("name", s.get("uses", "")): s for s in scan["jobs"]["scan"]["steps"]}
    scan_cache = scan_steps["Cache evolution history"]["with"]
    assert marker_rel in scan_cache["path"], (
        "scan cache step must carry the cooldown marker so heartbeat ticks "
        "can restore it (marker alone in the heartbeat cache would be dropped "
        "by the scan job's cache-less checkout)"
    )

    hb = yaml.safe_load((repo_root / ".github/workflows/evolution-heartbeat.yml").read_text())
    hb_steps = {s.get("name", s.get("uses", "")): s for s in hb["jobs"]["heartbeat"]["steps"]}
    restore_step = hb_steps["Restore evolution state (cooldown marker + history)"]
    # restore-only: the full actions/cache would post-save the whole workspace
    # under evolution-history-<run_id>, reintroducing the last-writer-wins
    # race with the scanner's own post-run save.
    assert restore_step["uses"] == f"actions/cache/restore@{cache_sha}"
    restore = restore_step["with"]
    assert marker_rel in restore["path"]
    # Ordered prefix fallback: the cooldown family must be tried first or the
    # marker saved by this workflow is never restored (history family does not
    # carry it back reliably once restore-only removes the implicit post-save).
    assert restore["restore-keys"].split() == ["evolution-cooldown-", "evolution-history-"]
    save_step = hb_steps["Save dispatch cooldown marker"]
    assert save_step["uses"] == f"actions/cache/save@{cache_sha}"
    save = save_step["with"]
    assert marker_rel in save["path"]
    assert save["key"].startswith("evolution-cooldown-"), (
        "heartbeat saves under its own key family to avoid racing the scan "
        "post-run save (shared key = last writer wins, may drop files)"
    )
    # A cache/save step inside a job overrides the post-run save; it must be
    # branch-scoped the same way as the scan workflow to avoid double-saving
    # on PR branches.
    assert save_step.get("if") == "github.ref == 'refs/heads/main'"

    gitignore = (repo_root / ".gitignore").read_text()
    assert f"{marker_rel}*.json" in gitignore

    # The engine's own writer must target exactly the cached path family
    # (re-bind the default dir — the autouse sandbox fixture points it at a
    # per-test tmp dir).
    with patch.object(evolution_heartbeat, "_DISPATCH_THROTTLE_DIR", Path(".evolution")):
        written = evolution_heartbeat._throttle_marker_path("some-workflow.yml")
    assert str(written) == ".evolution/dispatch-throttle-some-workflow.yml.json"


def test_infra1314_throttled_dispatch_keeps_suppression_and_error_channel_clean():
    """P2: within-cooldown dispatch → suppression holds, no alert, exit 0, and
    the "throttled:" notice never reaches create_alert_issue's dispatch_error."""
    runs = [_recent_run(5.0, "success")]  # scanner stale, non-severe (< 8h)
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch(
            "evolution_heartbeat.trigger_scanner_dispatch",
            return_value=(True, "throttled: dispatch cooldown window active"),
        ) as mock_dispatch,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
            "data_ok": True,
        }
        rc = evolution_heartbeat.main()

    assert rc == 0, "throttled (pending heal) must not alert — suppression holds"
    mock_dispatch.assert_called_once()
    mock_create.assert_not_called()


def test_infra1314_fresh_failing_scanner_alerts_without_dispatch():
    """P2: alive scanner + failure streak must alert on its own anomaly type.

    Previously the streak required the workflow to ALSO go stale (i.e. the
    cron to stop) before anything fired, so a fresh-but-failing scanner was
    permanently unalertable — check_pr_coverage stays clean when runs crash
    before producing findings, making it invisible to every other signal.
    """
    runs = [_recent_run(0.5, "failure") for _ in range(3)]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.trigger_scanner_dispatch") as mock_dispatch,
        patch("evolution_heartbeat.alert_issue_exists", return_value=False),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 0,
            "total_issues": 0,
            "missing": [],
            "data_ok": True,
        }
        rc = evolution_heartbeat.main()

    assert rc == 1, "fresh-but-failing scanner must signal a new anomaly"
    mock_dispatch.assert_not_called(), "alive workflow gets no self-heal dispatch"
    mock_create.assert_called_once()
    kwargs = mock_create.call_args.kwargs
    assert kwargs["scanner_failing"] is True
    assert kwargs["scanner_stale"] is False


def test_infra1314_failure_streak_body_roundtrips_through_dedup():
    """The scanner_failing alert body must be parseable by the same machinery
    the per-anomaly dedup uses — otherwise a persisted streak alert is
    re-created every tick (dedup can't see it) or closed while it persists
    (resolve_cleared_alerts thinks it cleared)."""
    body = evolution_heartbeat._build_alert_body(
        scanner_stale=False, issues_without_pr=0, scanner_failing=True
    )
    assert evolution_heartbeat.extract_recorded_anomalies(body) == {"scanner_failing"}


def test_infra1314_stale_suppression_not_broken_by_streak_flag():
    """Streak plumbing must not resurrect the suppressed stale alert: an
    unhealthy-but-suppressed liveness dict (alive=False via dispatch) with a
    stale-shaped body keeps the INFRA-597 exit-0 dedup contract."""
    runs = [_recent_run(5.0, "success")]
    open_alerts = [{"number": 1001, "body": "- 3 evolution-found issue(s) without associated PR"}]
    with (
        patch("evolution_heartbeat.subprocess.run") as mock_run,
        patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
        patch("evolution_heartbeat.check_history_freshness") as mock_hist,
        patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
        patch("evolution_heartbeat.list_open_alert_issues", return_value=open_alerts),
        patch("evolution_heartbeat.alert_issue_exists", return_value=True),
        patch("evolution_heartbeat.create_alert_issue") as mock_create,
        patch("evolution_heartbeat.write_monitor_heartbeat"),
    ):
        mock_run.return_value = _gh_result(json.dumps(runs))
        mock_hb.return_value = {"stale": True, "message": "advisory"}
        mock_hist.return_value = {"stale": True, "message": "advisory"}
        mock_cov.return_value = {
            "issues_without_pr": 3,
            "total_issues": 3,
            "missing": [191, 184, 183],
            "data_ok": True,
        }
        rc = evolution_heartbeat.main()

    assert rc == 0
    mock_create.assert_not_called()
