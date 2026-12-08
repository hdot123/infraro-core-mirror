"""Contract tests for ci_health_check.sh"""

import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "ci_health_check.sh"


@pytest.mark.business_policy
def test_ci_health_check_script_exists():
    """ci_health_check.sh must exist in scripts/"""
    assert SCRIPT.exists(), "scripts/ci_health_check.sh must exist"


@pytest.mark.business_policy
def test_ci_health_check_passes_on_clean_repo():
    """ci_health_check.sh must pass on a clean repo"""
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        capture_output=True,
        cwd=REPO_ROOT,
    )
    assert result.returncode == 0, f"Health check failed: {result.stderr.decode()}"


# ─── OBS-2: 负路径输出同构（missing-job 行序＋null/非映射显式分支） ───


@contextmanager
def tempfile_ci_repo() -> Iterator[Path]:
    """临时 git 仓：ci_health_check.sh 顶部钉 repo root，负路径须整仓复制。

    脚本按 `.github/workflows/ci.yml` 相对路径读，且 Check 3 枚举 guard
    scripts——缺件会淹没被测的 Check 2 输出，故连 guard 脚本一起复制，
    保持单一失败源。
    """
    with tempfile.TemporaryDirectory(prefix="obs2-ci-health-") as name:
        repo = Path(name)
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        for rel in (
            ".github/workflows/ci.yml",
            "scripts/ci_health_check.sh",
            "scripts/check_boundary.py",
            "scripts/check_doc_classification.py",
            "scripts/check_fix_has_test.py",
            "scripts/check_pr_ref_consistency.py",
        ):
            src = REPO_ROOT / rel
            dst = repo / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        yield repo


def _run_ci_health(repo: Path):
    return subprocess.run(
        ["bash", str(repo / "scripts" / "ci_health_check.sh")],
        capture_output=True,
        text=True,
        cwd=repo,
    )


@pytest.mark.business_policy
def test_ci_health_check_missing_job_keeps_syntax_ok_line():
    """job 缺席负路径：syntax-OK 行必须先于缺席清单出现（行序同构，OBS-2a）。

    F-02 单探针收敛曾把该行吞掉（missing-job 路径只剩 ✗ 行）；原两段形态
    先报「✓ YAML syntax is valid」再报缺席——负路径诊断不能丢语法判定行。
    """
    with tempfile_ci_repo() as repo:
        ci = repo / ".github" / "workflows" / "ci.yml"
        text = ci.read_text(encoding="utf-8")
        assert "  ci-ok:" in text, "fixture expects ci-ok job present in ci.yml"
        ci.write_text(text.replace("  ci-ok:", "  ci-ok-renamed:", 1), encoding="utf-8")

        result = _run_ci_health(repo)
        lines = result.stdout.splitlines()
        assert result.returncode != 0, "missing ci-ok job must fail the health check"
        syntax_idx = next(
            (i for i, line in enumerate(lines) if line == "✓ YAML syntax is valid"), None
        )
        missing_idx = next(
            (i for i, line in enumerate(lines) if line.startswith("✗ Missing required jobs:")), None
        )
        assert syntax_idx is not None, (
            f"syntax-OK line must survive the missing-job path; stdout:\n{result.stdout}"
        )
        assert missing_idx is not None, (
            f"missing-jobs line must name the absent job; stdout:\n{result.stdout}"
        )
        assert syntax_idx < missing_idx, (
            f"syntax-OK line must precede the missing-jobs verdict; stdout:\n{result.stdout}"
        )
        assert "ci-ok" in result.stdout


@pytest.mark.business_policy
def test_ci_health_check_jobs_null_reports_mapping_not_syntax_failure():
    """jobs: null 必须走显式非映射诊断，不得误报 YAML 语法失败（OBS-2b）。

    单探针收敛形态把 `'x' in None` 的 TypeError 兜进 syntax-fail 臂——
    语法本无错，误报会误导诊断（audit 面信噪比受损）。
    """
    with tempfile_ci_repo() as repo:
        ci = repo / ".github" / "workflows" / "ci.yml"
        text = ci.read_text(encoding="utf-8")
        head = text.split("jobs:", 1)[0]
        ci.write_text(head + "jobs: null\n", encoding="utf-8")

        result = _run_ci_health(repo)
        assert result.returncode != 0, "jobs: null must fail the health check"
        assert "✓ YAML syntax is valid" in result.stdout, (
            f"jobs: null is not a syntax error; syntax-OK line required; stdout:\n{result.stdout}"
        )
        assert "YAML syntax validation failed" not in result.stdout, (
            f"jobs: null must NOT be misreported as a syntax failure; stdout:\n{result.stdout}"
        )
        assert "not a mapping" in result.stdout, (
            f"explicit non-mapping diagnosis required; stdout:\n{result.stdout}"
        )


@pytest.mark.business_policy
def test_ci_health_check_null_document_reports_parse_reason():
    """空/全注释文档（safe_load → None）负路径要带原因行（OBS-2c 同构）。

    原两段形态 python 直印的 'YAML parsed as empty/null' 经命令替换可见；
    收敛形态将其吞进 ✗ 行之后。锁定原因行随判定一起出现。
    """
    with tempfile_ci_repo() as repo:
        ci = repo / ".github" / "workflows" / "ci.yml"
        ci.write_text("# only comments, no document\n", encoding="utf-8")

        result = _run_ci_health(repo)
        assert result.returncode != 0, "null document must fail the health check"
        assert "YAML syntax validation failed" in result.stdout
        assert "empty/null" in result.stdout, (
            f"null-document reason line must be reported; stdout:\n{result.stdout}"
        )


@pytest.mark.business_policy
def test_ci_health_check_missing_jobs_key_reports_reason():
    """缺 jobs 键负路径：原因行必须出现（OBS-2d 同构）。"""
    with tempfile_ci_repo() as repo:
        ci = repo / ".github" / "workflows" / "ci.yml"
        text = ci.read_text(encoding="utf-8")
        head = text.split("jobs:", 1)[0]
        ci.write_text(head + "other_key: value\n", encoding="utf-8")

        result = _run_ci_health(repo)
        assert result.returncode != 0, "missing jobs key must fail the health check"
        assert "Missing required top-level key: jobs" in result.stdout, (
            f"missing-key reason line must be reported; stdout:\n{result.stdout}"
        )


@pytest.mark.business_policy
def test_ci_health_check_green_path_output_order_unchanged():
    """绿路径输出序不变：syntax-OK 行先于 required-jobs 行（负路径改动的绿面哨）。"""
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    lines = result.stdout.splitlines()
    syntax_idx = next(i for i, line in enumerate(lines) if line == "✓ YAML syntax is valid")
    jobs_idx = next(i for i, line in enumerate(lines) if line.startswith("✓ Required jobs"))
    assert syntax_idx < jobs_idx, f"green-path line order changed; stdout:\n{result.stdout}"
