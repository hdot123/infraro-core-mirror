"""heartbeat 探针盲区分支锁（刀8 M-EVO T4）。

锁 ``evolution_heartbeat.py`` main() 的分支语义（锚 :1198-1200）：

- **:1200 return 1（探针盲区必须红）**——已有告警覆盖全部异常 且
  ``stale_alertable`` 且 ``liveness_data_ok=False`` → return 1。探针自身
  失明（liveness probe 读不到任何可解析 run 历史）时，即使异常已被
  告警 issue 记录，运行也不能报绿——那是监控盲区，不是全通过。
  本分支现网零覆盖（rg 实证），此锁补齐。
- **:1199 return 0（对照：已有告警覆盖分支）**——同场景但探针数据
  可靠（liveness_data_ok=True）→ return 0：已知、已上报的异常不是
  新失败，运行的任务（观测＋上报）已成功。

黄态分支（:2005/:2094 已有独立命名锁）与本分支无关（对抗 F4 已吸收
改判，禁锁黄态）。夹具形态复用 tests/test_evolution_heartbeat.py 先例
（:2203 既有覆盖分支锁 ``test_infra1314_known_anomalies_all_covered_still_exits_zero``）。

特征化锁（出生即绿）：锁现网已存在的行为防漂移，非修复格。
"""

import json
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
    """Create a mock subprocess.run result（复用 heartbeat 测试先例形态）。"""
    return MagicMock(returncode=returncode, stdout=stdout, stderr=stderr)


def _recent_run(hours_ago: float, conclusion: str = "success") -> dict:
    """Create a gh run list entry from N hours ago."""
    ts = (datetime.now(UTC) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"status": "completed", "conclusion": conclusion, "createdAt": ts}


@pytest.fixture(autouse=True)
def _isolate_dispatch_throttle(tmp_path):
    """INFRA-1314: point the dispatch-throttle dir at a per-test sandbox.

    与既有 tests/test_evolution_heartbeat.py 同款夹具：dispatch-throttle
    marker 是模块状态、由真实文件承载（CWD 下 .evolution/），不隔离则
    先前测试（或当日真实运行）记录的 marker 会 throttle 后续 dispatch。
    """
    sandbox = tmp_path / "throttle-sandbox"
    with patch.object(evolution_heartbeat, "_DISPATCH_THROTTLE_DIR", sandbox):
        yield sandbox


def _covered_alert_body() -> str:
    """已覆盖 scanner_stale 异常的告警 issue body（marker 可被反解）。

    用 ``_build_alert_body(scanner_stale=True, hours=None)`` 的真实产物，
    保证「已覆盖」判定走生产编码路径而非测试自造文本（与
    extract_recorded_anomalies 的 round-trip 同源）。
    """
    return evolution_heartbeat._build_alert_body(
        scanner_stale=True, issues_without_pr=0, scanner_stale_hours=None
    )


class TestProbeBlindnessExitOne:
    """:1200 return 1——探针盲区必须红（现网零覆盖，本锁补齐）。"""

    def test_probe_blind_stale_alertable_covered_alert_exits_one(self):
        """已有告警覆盖全部异常 + stale_alertable + liveness_data_ok=False → return 1。

        场景（INFRA-639/1314 交汇处）：liveness probe 完全失明（gh 失败 →
        age=None、liveness_data_ok=False、alive=False），dispatch 被拒
        （stale_alertable=True），唯一异常 scanner_stale 已被既有告警覆盖。
        告警去重路径命中后，探针盲区仍须 exit 1——监控失明不是全通过。
        """
        existing_alerts = [{"number": 1200, "body": _covered_alert_body()}]
        with (
            patch("evolution_heartbeat.subprocess.run") as mock_run,
            patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
            patch("evolution_heartbeat.check_history_freshness") as mock_hist,
            patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
            patch("evolution_heartbeat.list_open_alert_issues", return_value=existing_alerts),
            patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(False, "403")),
            patch("evolution_heartbeat.alert_issue_exists", return_value=True),
            patch("evolution_heartbeat.create_alert_issue") as mock_create,
            patch("evolution_heartbeat.write_monitor_heartbeat") as mock_marker,
        ):
            # gh run list 失败 → liveness probe error 路径：
            # alive=False / hours_since_last_run=None / liveness_data_ok=False
            mock_run.return_value = _gh_result(returncode=1, stderr="TLS handshake timeout")
            mock_hb.return_value = {"stale": True, "message": "advisory"}
            mock_hist.return_value = {"stale": True, "message": "advisory"}
            mock_cov.return_value = {
                "issues_without_pr": 0,
                "total_issues": 0,
                "missing": [],
                "data_ok": True,
            }
            rc = evolution_heartbeat.main()

        assert rc == 1, "探针盲区（stale_alertable 且 liveness_data_ok=False）必须 exit 1"
        # 告警已覆盖 → 不新建告警、marker 照写（观测任务完成，非新失败）
        mock_create.assert_not_called()
        mock_marker.assert_called_once()

    def test_probe_blind_branch_predicates_actually_hold(self):
        """前置谓词实测：本场景确实满足 stale_alertable 且 liveness_data_ok=False。

        独立验证分支谓词（防夹具漂移后断言空转）：
        - probe 失败 → liveness_data_ok=False、hours=None；
        - dispatch 拒绝 → stale_alertable=True。
        """
        with patch("evolution_heartbeat.subprocess.run") as mock_run:
            mock_run.return_value = _gh_result(returncode=1, stderr="TLS handshake timeout")
            liveness = evolution_heartbeat.check_scanner_liveness()

        assert liveness["alive"] is False
        assert liveness["hours_since_last_run"] is None
        assert liveness["liveness_data_ok"] is False

        # dispatch 被拒（accepted=False）且非 severe（age=None 不计入 severe）
        # → stale_alertable = not alive and (not dispatch_accepted or severe or streak)
        dispatch_accepted = False
        measured_hours = liveness.get("hours_since_last_run")
        severe_outage = (not liveness["alive"]) and (
            measured_hours is not None and measured_hours > 8
        )
        stale_alertable = (not liveness["alive"]) and (
            not dispatch_accepted or severe_outage or liveness.get("conclusion_streak", False)
        )
        assert severe_outage is False, "age=None 必须不计为 severe outage（INFRA-639）"
        assert stale_alertable is True


class TestCoveredAlertExitZeroContrast:
    """:1199 return 0——对照用例：已有告警覆盖分支（探针数据可靠时）。"""

    def test_covered_alert_with_reliable_probe_data_exits_zero(self):
        """已有告警覆盖全部异常 + 探针数据可靠（liveness_data_ok=True）→ return 0.

        对照（复用 :2203 既有锁场景的变体）：scanner stale 但 age 可测
        （5h 前有 success run → hours=5.0、liveness_data_ok=True）且 dispatch
        被拒（stale_alertable=True），唯一异常 scanner_stale 已被既有告警
        覆盖——已知已上报异常不是新失败，exit 0。
        """
        runs = [_recent_run(5.0, "success")]
        existing_alerts = [{"number": 1199, "body": _covered_alert_body()}]
        with (
            patch("evolution_heartbeat.subprocess.run") as mock_run,
            patch("evolution_heartbeat.check_heartbeat_marker") as mock_hb,
            patch("evolution_heartbeat.check_history_freshness") as mock_hist,
            patch("evolution_heartbeat.check_pr_coverage") as mock_cov,
            patch("evolution_heartbeat.list_open_alert_issues", return_value=existing_alerts),
            patch("evolution_heartbeat.trigger_scanner_dispatch", return_value=(False, "403")),
            patch("evolution_heartbeat.alert_issue_exists", return_value=True),
            patch("evolution_heartbeat.create_alert_issue") as mock_create,
            patch("evolution_heartbeat.write_monitor_heartbeat") as mock_marker,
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

        assert rc == 0, "已覆盖异常 + 探针数据可靠 → exit 0（观测上报任务已成功）"
        mock_create.assert_not_called()
        mock_marker.assert_called_once()

    def test_contrast_scenario_liveness_data_ok_is_true(self):
        """对照场景前置实测：stale 但 age 可测 → liveness_data_ok=True。

        保证两用例的 liveness_data_ok 确实取相反值（分支判据的真分歧，
        而非夹具意外同形）。
        """
        runs = [_recent_run(5.0, "success")]
        with patch("evolution_heartbeat.subprocess.run") as mock_run:
            mock_run.return_value = _gh_result(json.dumps(runs))
            liveness = evolution_heartbeat.check_scanner_liveness()

        assert liveness["alive"] is False, "5h > 2h 阈值 → stale"
        assert liveness["liveness_data_ok"] is True, "有可测 age → 探针数据可靠"
