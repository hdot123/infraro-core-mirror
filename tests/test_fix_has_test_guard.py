"""Contract tests for scripts/check_fix_has_test.py (INFRA-569)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.security, pytest.mark.business_policy]

from tests.script_module_helpers import init_test_git_repo, load_script_module

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "check_fix_has_test.py"


def test_script_exists():
    """check_fix_has_test.py must exist in scripts/."""
    assert SCRIPT_PATH.exists(), f"Script not found: {SCRIPT_PATH}"


def test_script_is_python():
    """check_fix_has_test.py must be valid Python syntax."""
    with open(SCRIPT_PATH) as f:
        compile(f.read(), SCRIPT_PATH, "exec")


def test_no_args_exits_clean():
    """Without --pr or --base, must exit 0 (non-PR context)."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, "Must exit 0 when no --pr/--base given"


def test_fix_pattern_detection():
    """Must detect fix:/hotfix:/bugfix: commit patterns."""
    mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_pattern")

    test_cases = [
        ("fix: correct null pointer", True),
        ("fix!: breaking fix", True),
        ("fix(api): endpoint bug", True),
        ("hotfix: urgent repair", True),
        ("bugfix: data loss", True),
        ("feat: add feature", False),
        ("chore: cleanup", False),
    ]

    for commit_msg, should_match in test_cases:
        match = mod.FIX_PATTERN.match(commit_msg)
        if should_match:
            assert match is not None, f"Should match: {commit_msg}"
        else:
            assert match is None, f"Should not match: {commit_msg}"


def test_code_dirs_config():
    """CODE_DIRS must be configured for infra-core package."""
    mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_dirs")

    assert hasattr(mod, "_CODE_DIRS"), "_CODE_DIRS must be defined"
    assert len(mod._CODE_DIRS) > 0, "_CODE_DIRS must not be empty"
    # Should include src/infra_core or similar
    assert any("src" in d or "infra_core" in d for d in mod._CODE_DIRS), (
        f"_CODE_DIRS should include infra-core source paths: {mod._CODE_DIRS}"
    )


def test_non_code_only_exempt():
    """Non-code-only changes must be exempt."""
    mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_exempt")

    # All docs/config files -> should be exempt
    non_code_files = ["README.md", "docs/guide.md", "pyproject.toml", ".github/workflows/ci.yml"]
    assert mod.is_non_code_only(non_code_files), "Non-code files should be exempt"

    # Mixed files -> not exempt
    mixed_files = ["src/infra_core/engine.py", "README.md"]
    assert not mod.is_non_code_only(mixed_files), "Mixed files should not be exempt"


def test_has_test_files_detection():
    """Must detect test file changes."""
    mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_detect")

    # Files in tests/ -> should detect
    test_files = ["tests/test_engine.py", "src/infra_core/engine.py"]
    assert mod.has_test_files(test_files), "Should detect tests/ files"

    # No test files -> should not detect
    non_test_files = ["src/infra_core/engine.py", "README.md"]
    assert not mod.has_test_files(non_test_files), "Should not detect non-test files"


def test_cli_json_output(tmp_path):
    """CLI must support --json output mode."""
    # Create a minimal test repo
    repo = tmp_path / "test_repo"
    repo.mkdir()
    init_test_git_repo(repo)

    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--json"],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    # Should not crash with --json flag
    assert result.returncode in (0, 1), f"Unexpected exit code: {result.returncode}"


# ============================================================================
# 仓库上下文双重防线（2026-08-28，mirror memory PR #1060 / INFRA-597）
# 自建 runner 配置 git url.<mirror>.insteadOf 全局重写后，gh 基于 workspace
# remote 的仓库推断误判 "no known GitHub host"，guard 以 exit 2 阻塞一切 PR。
# GITHUB_REPOSITORY 已设置（CI）→ gh pr view 显式 --repo；
# GH_REPO 存在 → _run 透传完整 env（gh 原生识别）；
# 未设置（本地调试）→ 保持原命令形态。
# ============================================================================


def test_get_pr_data_uses_repo_flag_from_github_repository_env(monkeypatch):
    """CI 环境（GITHUB_REPOSITORY 已设置）→ gh pr view 显式 --repo。"""
    mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_repo_env")
    captured = {}

    def fake_run(cmd, *args, **kwargs):
        captured["cmd"] = list(cmd)

        class R:
            stdout = json.dumps({"commits": [], "files": [], "author": "x"})
            stderr = ""

        return R()

    monkeypatch.setenv("GITHUB_REPOSITORY", "hdot123/infraro-core")
    monkeypatch.setattr(mod, "_run", fake_run)
    data = mod.get_pr_data(42)
    assert data == {"commits": [], "files": [], "author": "x"}
    assert captured["cmd"] == [
        "gh",
        "pr",
        "view",
        "42",
        "--repo",
        "hdot123/infraro-core",
        "--json",
        "commits,files,author",
    ]


def test_get_pr_data_no_repo_flag_without_github_repository_env(monkeypatch):
    """GITHUB_REPOSITORY 未设置（本地调试）→ 保持原命令形态（无 --repo）。"""
    mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_no_env")
    captured = {}

    def fake_run(cmd, *args, **kwargs):
        captured["cmd"] = list(cmd)

        class R:
            stdout = json.dumps({"commits": [], "files": [], "author": "x"})
            stderr = ""

        return R()

    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    monkeypatch.setattr(mod, "_run", fake_run)
    mod.get_pr_data(42)
    assert captured["cmd"] == ["gh", "pr", "view", "42", "--json", "commits,files,author"]


def test_get_pr_data_passes_full_env_when_gh_repo_set(monkeypatch):
    """GH_REPO 存在 → _run 透传完整 env（gh 原生识别 GH_REPO）。"""
    mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_gh_repo")
    captured = {}

    def fake_run(cmd, *args, **kwargs):
        captured["cmd"] = list(cmd)
        captured["kwargs"] = dict(kwargs)

        class R:
            stdout = json.dumps({"commits": [], "files": [], "author": "x"})
            stderr = ""

        return R()

    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    monkeypatch.setenv("GH_REPO", "hdot123/infraro-core")
    monkeypatch.setattr(mod, "_run", fake_run)
    mod.get_pr_data(42)
    # 无 --repo（GITHUB_REPOSITORY 未设置），但 env 必须透传（非 None）
    assert captured["cmd"] == ["gh", "pr", "view", "42", "--json", "commits,files,author"]
    assert captured["kwargs"].get("env") is not None


# ============================================================================
# gh pr view 瞬时故障重试行为锁（M-GOV 刀2-MG-12，TD-503-02 契约固化）
# 三场景（函数名写死，G5 计数判据 ≥3）：
#   1. 前两次 HTTP 503 → 退避重试 → 第三次成功；
#   2. 全部尝试 503 → SystemExit 2（重试耗尽）；
#   3. HTTP 404（非瞬时）→ 一次即 SystemExit 2，零重试。
# ============================================================================


class TestGhFetchRetryBehavior:
    """get_pr_data 重试行为（mock _run 三场景，不触真 gh）。"""

    @staticmethod
    def _make_fake_run(stdout_payload: str | None, stderr: str):
        """构造 _run 替身：stdout_payload 非 None 即成功返回，否则抛
        CalledProcessError(stderr=stderr)。"""

        class R:
            def __init__(self, payload: str):
                self.stdout = payload
                self.stderr = ""

        def fake_run(cmd, *args, **kwargs):
            if stdout_payload is not None:
                return R(stdout_payload)
            raise subprocess.CalledProcessError(returncode=1, cmd=cmd, stderr=stderr)

        return fake_run

    @staticmethod
    def _load_and_run(monkeypatch, fake_run) -> dict[str, str]:
        mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_retry")
        sleeps: list[float] = []
        monkeypatch.setattr(mod.time, "sleep", lambda s: sleeps.append(s))
        monkeypatch.setattr(mod, "_run", fake_run)
        data = mod.get_pr_data(42)
        assert data["author"] == "x"
        assert sleeps == [10, 20], f"退避序列必须为 [10, 20]（10*attempt），实际 {sleeps}"
        return {"status": "ok", "sleeps": ",".join(str(s) for s in sleeps)}

    def test_transient_503_retries_then_succeeds(self, monkeypatch):
        """前两次 CalledProcessError("HTTP 503") → 第三次成功；退避 sleep 被调用
        且返回数据。"""
        calls = {"n": 0}

        class R:
            stdout = json.dumps({"commits": [], "files": [], "author": "x"})
            stderr = ""

        def fake_run(cmd, *args, **kwargs):
            calls["n"] += 1
            if calls["n"] <= 2:
                raise subprocess.CalledProcessError(
                    returncode=1, cmd=cmd, stderr="gh: Server error (HTTP 503)"
                )
            return R()

        result = self._load_and_run(monkeypatch, fake_run)
        assert result["status"] == "ok"
        assert calls["n"] == 3, f"必须恰好第三次成功（两次重试），实际调用 {calls['n']} 次"

    def test_retry_exhausted_exits_2(self, monkeypatch):
        """全部尝试 503 → SystemExit 2（重试耗尽，fail-loud）。"""
        mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_retry_exhausted")
        sleeps: list[float] = []
        monkeypatch.setattr(mod.time, "sleep", lambda s: sleeps.append(s))

        def fake_run(cmd, *args, **kwargs):
            raise subprocess.CalledProcessError(
                returncode=1, cmd=cmd, stderr="gh: Server error (HTTP 503)"
            )

        monkeypatch.setattr(mod, "_run", fake_run)
        with pytest.raises(SystemExit) as excinfo:
            mod.get_pr_data(42)
        assert excinfo.value.code == 2, f"重试耗尽必须 SystemExit 2，实际 {excinfo.value.code}"
        assert len(sleeps) == 2, f"三次尝试间应有两次退避 sleep，实际 {sleeps}"

    def test_non_transient_404_fails_immediately(self, monkeypatch):
        """404 一次即 SystemExit 2 无重试（非瞬时错误不进退避循环）。"""
        mod = load_script_module(SCRIPT_PATH, "check_fix_has_test_retry_404")
        sleeps: list[float] = []
        monkeypatch.setattr(mod.time, "sleep", lambda s: sleeps.append(s))
        calls = {"n": 0}

        def fake_run(cmd, *args, **kwargs):
            calls["n"] += 1
            raise subprocess.CalledProcessError(
                returncode=1, cmd=cmd, stderr="gh: Not Found (HTTP 404)"
            )

        monkeypatch.setattr(mod, "_run", fake_run)
        with pytest.raises(SystemExit) as excinfo:
            mod.get_pr_data(42)
        assert excinfo.value.code == 2, f"404 必须 SystemExit 2，实际 {excinfo.value.code}"
        assert calls["n"] == 1, f"404 非瞬时错误必须零重试，实际调用 {calls['n']} 次"
        assert sleeps == [], f"404 路径不得退避 sleep，实际 {sleeps}"
