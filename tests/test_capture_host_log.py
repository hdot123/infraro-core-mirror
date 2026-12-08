"""capture_host_log.sh 采集规则契约测试（刀1 1a M-DAR T2，承接待补② 基线补齐）。

采集规则（脚本用法头注口径）：
1. 特征行命中（Egrep：MetaError / Model not allowed / Invalid model /
   routing|route / fallback / version x.y）；
2. 每命中行带 2 行前导上下文（-B 2，路由错误的原因行常在前面）；
3. 合并去重（保原始顺序）→ redact_secrets.sh 脱敏 → head 截断至上限；
4. 日志缺席 / 零命中 → 空文件 + exit 0（尽力而为，不因采集失败改写主退出码）。
1a 的 1.1① 会在失败出口新增诊断面字段——本套件先锁采集器行为基线防面内漂移。
"""

import os
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
CAPTURE = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review" / "capture_host_log.sh"


def _run_capture(tmp_path: Path, log_text: str | None, max_lines: int | None = None):
    out = tmp_path / "captured.txt"
    env = {**os.environ, "DROID_LOG_FILE": str(tmp_path / "droid-log-single.log")}
    if log_text is not None:
        Path(env["DROID_LOG_FILE"]).write_text(log_text, encoding="utf-8")
    if max_lines is not None:
        env["CAPTURE_MAX_LINES"] = str(max_lines)
    r = subprocess.run(
        ["bash", str(CAPTURE), str(out)],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(tmp_path),
        timeout=30,
    )
    text = out.read_text(encoding="utf-8") if out.exists() else ""
    return r, text


def test_feature_lines_captured(tmp_path):
    log = "\n".join(
        [
            "INFO routine line",
            "MetaError: upstream rejected the request",
            "Model not allowed for this workspace",
            "Invalid model: gpt-nonexistent",
            "routing decision: secondary pool",
            "fallback chain exhausted",
            "droid version 0.201.0 ready",
        ]
    )
    r, text = _run_capture(tmp_path, log)
    assert r.returncode == 0
    for needle in (
        "MetaError",
        "Model not allowed",
        "Invalid model",
        "routing",
        "fallback",
        "version 0.201.0",
    ):
        assert needle in text, f"特征行未命中采集: {needle}"


def test_leading_context_two_lines(tmp_path):
    """-B 2 前导上下文：命中行前 2 行随行采集，未关联尾行不入。"""
    log = "ctx-line-1\nctx-line-2\nMetaError: boom downstream\nplain tail\n"
    r, text = _run_capture(tmp_path, log)
    assert r.returncode == 0
    assert "ctx-line-1" in text and "ctx-line-2" in text
    assert "MetaError: boom" in text
    assert "plain tail" not in text


def test_redaction_before_write(tmp_path):
    """脱敏先于落盘：凭证样字（apiKey=/Bearer）必须灭在采集件里，行结构保留。"""
    log = (
        "MetaError: request rejected, apiKey=supersecret123 invalid\n"
        "MetaError: auth Bearer live-token-abc rejected\n"
    )
    r, text = _run_capture(tmp_path, log)
    assert r.returncode == 0
    assert "supersecret123" not in text and "live-token-abc" not in text
    assert "[REDACTED]" in text
    assert "MetaError" in text


def test_bounded_truncation(tmp_path):
    """有界截断：CAPTURE_MAX_LINES 硬夹输出行数（默认 50 语义同源）。"""
    log = "\n".join(f"MetaError: e{i:02d}" for i in range(20))
    r, text = _run_capture(tmp_path, log, max_lines=5)
    assert r.returncode == 0
    lines = [ln for ln in text.splitlines() if ln]
    assert len(lines) == 5
    assert lines[0] == "MetaError: e00"
    assert lines[-1] == "MetaError: e04"


def test_merge_dedup_preserves_original_order(tmp_path):
    """-B 块重叠合并：丢弃分隔行、按首次出现保序去重（原始顺序不变）。"""
    log = "route: planning\nMetaError: A\nMetaError: B\nfallback: trying next\n"
    r, text = _run_capture(tmp_path, log)
    assert r.returncode == 0
    assert "--" not in text
    lines = [ln for ln in text.splitlines() if ln]
    assert lines == [
        "route: planning",
        "MetaError: A",
        "MetaError: B",
        "fallback: trying next",
    ]


def test_missing_log_best_effort_exit_zero(tmp_path):
    """日志缺席 → 空文件 + exit 0（尽力而为语义）。"""
    r, text = _run_capture(tmp_path, None)
    assert r.returncode == 0
    assert text == ""


def test_no_match_empty_capture_exit_zero(tmp_path):
    """日志在板零命中 → 空文件 + exit 0。"""
    r, text = _run_capture(tmp_path, "hello world\nnothing matches here\n")
    assert r.returncode == 0
    assert text == ""
