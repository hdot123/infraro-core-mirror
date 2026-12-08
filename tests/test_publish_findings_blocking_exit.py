"""T1 三态退出矩阵：publish_findings 终态解耦的契约测试（VAL-T1-001/002/003）。

矩阵（architecture.md §2.1，门禁红绿物理结果零变化——GitHub Actions 只区分
零/非零，非零一律让 Publish 步失败、check droid-review 红）：

- publish_success_pass：发布成功且无 active P0/P1 → exit 0，
  stats.outcome = "publish_success"。
- gate_blocking_P0P1：发布成功且存在实锤 P0/P1（基线抑制后的 active 集）→
  行级评论与汇总发布完成后 exit 3（专用码，区别于 infra 的 1）；
  ::error:: 注解 title 承载 gate_blocking 类别；stats.outcome = "gate_blocking"。
- infra_or_execution_failure：findings 载入/校验、基线解析类既有 fail-closed
  路径维持 exit 1；::error:: 注解承载 infra_failure 类别；
  stats.outcome = "infra_failure"。
- usage（argparse）维持 exit 2。
"""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine"
sys.path.insert(0, str(ENGINE_DIR))

from droid_review import publish_findings as pf  # noqa: E402
from droid_review.publish_findings import main  # noqa: E402

from tests.publish_findings_helpers import post_body_recorder  # noqa: E402


def _write_findings(tmp_path: Path, findings: list[dict]) -> None:
    (tmp_path / "findings-shard-0.json").write_text(
        json.dumps({"shard_id": 0, "findings": findings}),
        encoding="utf-8",
    )


def _stub_publication(monkeypatch) -> None:
    monkeypatch.setattr(
        "droid_review.publish_findings.scan_round_markers", lambda pr, repo: ([], 0)
    )
    monkeypatch.setattr("droid_review.publish_findings.resolve_stale_bot_threads", MagicMock())


def _run_main(monkeypatch, tmp_path: Path, findings: list[dict]) -> None:
    _write_findings(tmp_path, findings)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "sys.argv",
        [
            "publish_findings.py",
            "--pattern",
            "findings-shard-0.json",
            "--pr-number",
            "42",
            "--repository",
            "o/r",
        ],
    )
    _stub_publication(monkeypatch)
    with patch("subprocess.run", return_value=MagicMock(stdout=b"")):
        main()


def _last_stats(capsys) -> dict:
    """顶层 stats JSON 是 stdout 的最后一个 "\n{" 裸对象（嵌套键均带缩进）。"""
    out = capsys.readouterr().out
    return json.loads(out[out.rindex("\n{") + 1 :])


def _infra_stats(captured) -> dict:
    """infra 短退路径的最小 outcome 行（stdout 单行紧凑 JSON）。

    入参是已消费的 capsys.readouterr() 结果（readouterr 会重置捕获，
    out/err 必须取自同一次快照）。
    """
    lines = [ln for ln in captured.out.splitlines() if ln.startswith("{")]
    assert lines, "infra 短退必须落一行机器可读 outcome JSON"
    return json.loads(lines[-1])


class TestExitCodeConstants:
    """退出码常量面：workflow/运维对齐的单一真源。"""

    def test_matrix_constants(self):
        assert pf.EXIT_INFRA_FAILURE == 1
        assert pf.EXIT_USAGE == 2
        assert pf.EXIT_GATE_BLOCKING == 3
        assert pf.EXIT_OUTCOME == {
            "0": "publish_success",
            "1": "infra_failure",
            "3": "gate_blocking",
        }


class TestPublishSuccessPass:
    """VAL-T1-001：无 active P0/P1 → 发布后 exit 0 + stats.outcome=publish_success。"""

    @pytest.mark.parametrize(
        "findings",
        [
            [],
            [{"severity": "P2", "file": "a.py", "line": 1, "message": "nit"}],
            [{"severity": "P3", "file": "a.py", "line": 2, "message": "note"}],
        ],
        ids=["zero-findings", "p2-only", "p3-only"],
    )
    def test_no_blocking_publishes_then_exits_zero(self, monkeypatch, tmp_path, findings, capsys):
        if findings:
            _run_main(monkeypatch, tmp_path, findings)
        else:
            monkeypatch.chdir(tmp_path)
            monkeypatch.setattr(
                "sys.argv",
                [
                    "publish_findings.py",
                    "--pattern",
                    "findings-shard-*.json",
                    "--pr-number",
                    "42",
                    "--repository",
                    "o/r",
                ],
            )
            _stub_publication(monkeypatch)
            with patch("subprocess.run", return_value=MagicMock(stdout=b"")):
                main()

        stats = _last_stats(capsys)
        assert stats["outcome"] == "publish_success"
        err = capsys.readouterr().err
        assert "::error::" not in err


class TestGateBlockingP0P1:
    """VAL-T1-002：active P0/P1 → 发布完成后 exit 3 + Gate 类别注解 +
    stats.outcome=gate_blocking（发布顺序不变：先发布后退出）。"""

    @pytest.mark.parametrize("severity", ["P0", "P1"])
    def test_blocking_severity_exits_three_after_publish(
        self, monkeypatch, tmp_path, severity, capsys
    ):
        finding = {
            "severity": severity,
            "file": "a.py",
            "line": 1,
            "message": "issue",
        }
        with pytest.raises(SystemExit) as exc:
            _run_main(monkeypatch, tmp_path, [finding])
        assert exc.value.code == 3

        stats = _last_stats(capsys)
        assert stats["outcome"] == "gate_blocking"
        assert stats["blocking_findings"]["count"] == 1

    def test_gate_annotation_carries_category_title(self, monkeypatch, tmp_path, capsys):
        finding = {
            "severity": "P0",
            "file": "a.py",
            "line": 1,
            "message": "issue",
        }
        with pytest.raises(SystemExit):
            _run_main(monkeypatch, tmp_path, [finding])
        err = capsys.readouterr().err
        error_lines = [ln for ln in err.splitlines() if ln.startswith("::error::")]
        assert error_lines, "blocking 退出必须发出 ::error:: 注解"
        assert any("title=Droid Review gate_blocking" in ln for ln in error_lines), (
            f"注解 title 必须承载 gate_blocking 类别，实际: {error_lines}"
        )

    def test_mixed_blocking_and_nonblocking_counts_active_set(self, monkeypatch, tmp_path, capsys):
        """P2 与 P1 并存：任一 active P0/P1 即 gate_blocking（门禁判定面不变）。"""
        findings = [
            {"severity": "P2", "file": "a.py", "line": 1, "message": "nit"},
            {"severity": "P1", "file": "b.py", "line": 9, "message": "bug"},
        ]
        with pytest.raises(SystemExit) as exc:
            _run_main(monkeypatch, tmp_path, findings)
        assert exc.value.code == 3
        stats = _last_stats(capsys)
        assert stats["outcome"] == "gate_blocking"
        assert stats["blocking_findings"]["by_severity"] == {"P0": 0, "P1": 1}

    def test_publish_happens_before_exit(self, monkeypatch, tmp_path):
        """发布顺序不变：summary comment 已 POST 之后才以 3 退出。"""
        posts, capture_run = post_body_recorder()

        _write_findings(tmp_path, [{"severity": "P1", "file": "a.py", "line": 1, "message": "x"}])
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            "sys.argv",
            [
                "publish_findings.py",
                "--pattern",
                "findings-shard-0.json",
                "--pr-number",
                "42",
                "--repository",
                "o/r",
            ],
        )
        _stub_publication(monkeypatch)
        with patch("subprocess.run", side_effect=capture_run):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 3
        assert posts, "退出前必须已完成 summary comment 发布"


class TestInfraOrExecutionFailure:
    """VAL-T1-003：既有 fail-closed 路径维持 exit 1 + infra 类别标注。"""

    def _run_argv(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            "sys.argv",
            [
                "publish_findings.py",
                "--pattern",
                "findings-shard-0.json",
                "--pr-number",
                "42",
                "--repository",
                "o/r",
            ],
        )
        _stub_publication(monkeypatch)
        with patch("subprocess.run", return_value=MagicMock(stdout=b"")):
            with pytest.raises(SystemExit) as exc:
                main()
        return exc.value.code

    def test_invalid_findings_schema_exits_one_with_infra_category(
        self, monkeypatch, tmp_path, capsys
    ):
        """findings 文件契约非法（shard_id 非 int）→ exit 1（非 3）。"""
        (tmp_path / "findings-shard-0.json").write_text(
            json.dumps({"shard_id": "zero", "findings": []}),
            encoding="utf-8",
        )
        assert self._run_argv(monkeypatch, tmp_path) == 1
        captured = capsys.readouterr()
        assert _infra_stats(captured)["outcome"] == "infra_failure"
        error_lines = [ln for ln in captured.err.splitlines() if ln.startswith("::error::")]
        assert any("title=Droid Review infra_failure" in ln for ln in error_lines), (
            f"infra 退出必须打 infra_failure 类别注解，实际: {error_lines}"
        )

    def test_malformed_findings_json_exits_one_with_infra_category(
        self, monkeypatch, tmp_path, capsys
    ):
        (tmp_path / "findings-shard-0.json").write_text("{not json", encoding="utf-8")
        assert self._run_argv(monkeypatch, tmp_path) == 1
        captured = capsys.readouterr()
        assert _infra_stats(captured)["outcome"] == "infra_failure"
        assert any(
            ln.startswith("::error::") and "title=Droid Review infra_failure" in ln
            for ln in captured.err.splitlines()
        )

    def test_baseline_parse_failure_exits_one_with_infra_category(
        self, monkeypatch, tmp_path, capsys
    ):
        """基线 JSON 非法（fail-closed）→ exit 1（非 3）。"""
        _write_findings(tmp_path, [{"severity": "P2", "file": "a.py", "line": 1, "message": "n"}])
        (tmp_path / "baseline.json").write_text("{not json", encoding="utf-8")
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            "sys.argv",
            [
                "publish_findings.py",
                "--pattern",
                "findings-shard-0.json",
                "--pr-number",
                "42",
                "--repository",
                "o/r",
                "--baseline",
                "baseline.json",
            ],
        )
        _stub_publication(monkeypatch)
        with patch("subprocess.run", return_value=MagicMock(stdout=b"")):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1
        captured = capsys.readouterr()
        assert _infra_stats(captured)["outcome"] == "infra_failure"
        assert any(
            ln.startswith("::error::") and "title=Droid Review infra_failure" in ln
            for ln in captured.err.splitlines()
        )


class TestUsageExitCode:
    """usage 类维持 exit 2（argparse 既有语义，不归入任何 outcome）。"""

    def test_missing_required_flag_exits_two(self, monkeypatch, capsys):
        monkeypatch.setattr(
            "sys.argv",
            [
                "publish_findings.py",
                "--pattern",
                "findings-shard-*.json",
                # --pr-number / --repository 缺失
            ],
        )
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 2
        assert "outcome" not in capsys.readouterr().out
