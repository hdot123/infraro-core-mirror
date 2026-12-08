"""Contract tests for repo_health_check.sh"""

import re
import shutil
import subprocess
import tempfile
import tomllib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "repo_health_check.sh"


@pytest.mark.business_policy
def test_repo_health_check_script_exists() -> None:
    """repo_health_check.sh must exist in scripts/"""
    assert SCRIPT.exists(), "scripts/repo_health_check.sh must exist"


@pytest.mark.business_policy
def test_repo_health_check_passes_on_clean_repo() -> None:
    """repo_health_check.sh must pass on a clean repo"""
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        capture_output=True,
        cwd=REPO_ROOT,
        env=_script_env(),
    )
    assert result.returncode == 0, f"Repo health check failed: {result.stderr.decode()}"


@pytest.mark.business_policy
def test_repo_health_check_checks_uvlock_root_version_alignment() -> None:
    """Check 1b must fail on uv.lock root package version drift (INFRA-712).

    release-please Release PR 只 bump pyproject 不 relock（PR #136 实证），
    0.7.2 漂移即由此产生（PR #163 补救）。本契约在临时 git 仓库里构造
    uv.lock 根包版本回退，断言脚本以非零退出并报告漂移——锁定守护
    有效性，防止后续编辑静默移除该检查。
    """
    if not shutil.which("git"):
        pytest.skip("git not available")

    with tempfile_git_repo() as repo:
        # 构造漂移：uv.lock 根包版本篡改为错误值
        lock_path = repo / "uv.lock"
        original = lock_path.read_text(encoding="utf-8")
        # Find the infra-core package section and change its version
        # The structure is [[package]]\nname = "infra-core"\nversion = "0.18.5"\n...
        pyproject_name = read_pyproject_name(repo)
        pyproject_version = read_pyproject_version(repo)

        # Look for the package entry pattern that includes both name and version
        package_marker = f'name = "{pyproject_name}"\nversion = "{pyproject_version}"'
        drifted = original.replace(package_marker, f'name = "{pyproject_name}"\nversion = "0.0.1"')

        # Alternative approach: find the editable source package and modify its version
        if drifted == original:
            # Use a more robust pattern matching approach
            import re

            pattern = rf'(\[\[package\]\]\s*\nname\s*=\s*"{re.escape(pyproject_name)}"\s*\nversion\s*=\s*")([^"]+)(")'
            drifted = re.sub(pattern, r"\g<1>0.0.1\g<3>", original)

        assert drifted != original, (
            "test fixture failed to construct drift - original and drifted content are identical"
        )
        lock_path.write_text(drifted, encoding="utf-8")

        result = subprocess.run(
            ["bash", str(SCRIPT)],
            capture_output=True,
            text=True,
            cwd=repo,
            env=_script_env(),
        )
        combined = result.stdout + result.stderr
        assert result.returncode != 0, (
            f"repo_health_check.sh must fail on uv.lock root version drift; got 0. output:\n{combined}"
        )
        assert "uv.lock" in combined and "mismatch" in combined, (
            f"failure output must name the uv.lock drift:\n{combined}"
        )


@pytest.mark.business_policy
def test_repo_health_check_uvlock_check_uses_pyproject_name_not_hardcoded() -> None:
    """Check 1b root package lookup must key off pyproject [project].name.

    硬编码包名的检查在包重命名后失效（找旧名 → not found → 误报或漏报）。
    本契约锁定脚本正文包含动态名字来源（tomllib 解析 pyproject），
    防止后续编辑退化为硬编码 "infra-core" 字面匹配。
    """
    script_text = SCRIPT.read_text(encoding="utf-8")
    # 动态名字来源：python 内联块读 pyproject 的 [project].name
    assert "tomllib" in script_text, "must parse uv.lock/pyproject with tomllib"
    assert "project['name']" in script_text, (
        "root package name must come from pyproject, not hardcoded"
    )


@pytest.mark.business_policy
def test_release_please_workflow_relocks_uvlock_on_release_pr() -> None:
    """release-please.yml must carry the INFRA-712 relock step.

    Release PR 只 bump pyproject 不 relock 是漂移源头（PR #136 实证）。
    本契约锁定 release-please.yml 含 relock 步骤的关键要素，防后续
    编辑静默删除使漂移复发。
    """
    import yaml

    wf_path = REPO_ROOT / ".github" / "workflows" / "release-please.yml"
    wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
    job = wf["jobs"]["release-please"]
    steps = job["steps"]

    # action step 保留 id=release（step 标识，便于日志与外部引用定位；
    # relock 分支探测已改用 gh 标签查询，不再消费 action outputs）
    action_steps = [s for s in steps if "release-please-action" in str(s.get("uses", ""))]
    assert action_steps, "release-please-action step must exist"
    assert action_steps[0].get("id") == "release", "action step keeps id=release"

    relock_steps = [s for s in steps if "relock" in s.get("name", "").lower()]
    assert relock_steps, "relock step (INFRA-712) must exist in release-please.yml"
    run = relock_steps[0].get("run", "")
    for fragment in (
        "uv lock",  # 实际 relock 命令
        "gh pr list",  # 分支探测：按标签查询，不依赖 action 输出
        "autorelease: pending",  # 只在 Release PR 存在时执行（v4 无 release_branch output）
        "git push",  # 回推到 Release PR 分支
    ):
        assert fragment in run, f"relock step must contain {fragment!r}; got:\n{run}"


@pytest.mark.business_policy
def test_release_please_relock_degrades_gracefully_without_uv() -> None:
    """Relock step uses host-pinned uv on self-hosted runners (RUL-P7-A1 F-02).

    The relock consume face never reads VENV_PATH; uv is pinned by
    runner-tools.toml Layer 1 on the pve-linux self-hosted runner, so the
    per-run setup-venv provisioning step was removed. The old
    "command -v uv" probe + graceful skip remains forbidden: uv failure
    must surface loudly via CI, never silently skip the lock.
    """
    import yaml

    wf_path = REPO_ROOT / ".github" / "workflows" / "release-please.yml"
    wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
    steps = wf["jobs"]["release-please"]["steps"]

    # Checkout stays for the release action and relock workspace.
    has_checkout = any("actions/checkout" in str(s.get("uses", "")) for s in steps)
    assert has_checkout, "checkout step must exist for action references"
    # setup-venv is deliberately absent: host-pinned uv is guaranteed.
    has_setup_venv = any("setup-venv" in str(s.get("uses", "")) for s in steps)
    assert not has_setup_venv, "setup-venv must be removed (F-02 host-pinned uv)"

    relock_steps = [s for s in steps if "relock" in s.get("name", "").lower()]
    assert relock_steps, "relock step must exist"
    run = relock_steps[0].get("run", "")
    assert "command -v uv" not in run, (
        "relock step must use host-pinned uv, not probe hospitable uv"
    )
    assert "uv lock" in run, "relock step must run 'uv lock'"


# ─── T4: Check 1c __init__.py version alignment（四源化，红先项） ───


def _run_health_check(repo: Path, *args: str):
    return subprocess.run(
        ["bash", str(repo / "scripts" / "repo_health_check.sh"), *args],
        capture_output=True,
        text=True,
        cwd=repo,
        env=_script_env(),
    )


def _read_init_version(repo: Path) -> str:
    import re

    text = (repo / "src" / "infra_core" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, flags=re.MULTILINE)
    assert match, "fixture failed to parse __version__ from temp repo __init__.py"
    return match.group(1)


@pytest.mark.business_policy
def test_repo_health_check_init_version_aligned_ci_green() -> None:
    """Check 1c（T4-①a）：对齐态 --ci 必须绿且输出含 __init__ 段。"""
    with tempfile_git_repo() as repo:
        result = _run_health_check(repo, "--ci")
        combined = result.stdout + result.stderr
        assert result.returncode == 0, f"aligned repo must pass --ci; output:\n{combined}"
        assert "__init__" in combined, (
            f"--ci output must include the __init__ source segment:\n{combined}"
        )


@pytest.mark.business_policy
def test_repo_health_check_init_version_drift_fails() -> None:
    """Check 1c（T4-①b）：__version__ 漂移必须 rc≠0 且报告 __init__。"""
    with tempfile_git_repo() as repo:
        init_path = repo / "src" / "infra_core" / "__init__.py"
        original = init_path.read_text(encoding="utf-8")
        current = _read_init_version(repo)
        drifted = original.replace(f'__version__ = "{current}"', '__version__ = "0.0.1"', 1)
        assert drifted != original, "fixture failed to construct __init__ version drift"
        init_path.write_text(drifted, encoding="utf-8")

        result = _run_health_check(repo)
        combined = result.stdout + result.stderr
        assert result.returncode != 0, (
            f"repo_health_check.sh must fail on __init__ version drift; got 0. output:\n{combined}"
        )
        assert "__init__" in combined and "mismatch" in combined, (
            f"failure output must name the __init__ drift:\n{combined}"
        )


@pytest.mark.business_policy
def test_repo_health_check_init_version_missing_file_skips_green() -> None:
    """Check 1c（T4-①c）：__init__.py 缺失＝⚠ skipped 语义，不计错不红。"""
    with tempfile_git_repo() as repo:
        init_path = repo / "src" / "infra_core" / "__init__.py"
        init_path.unlink()

        result = _run_health_check(repo, "--ci")
        combined = result.stdout + result.stderr
        assert result.returncode == 0, (
            f"missing __init__.py must stay green (skipped semantics); output:\n{combined}"
        )
        assert "⚠" in combined, f"missing __init__.py must emit the ⚠ skipped marker:\n{combined}"
        assert "__init__" in combined, (
            f"skipped marker must name src/infra_core/__init__.py:\n{combined}"
        )


@pytest.mark.business_policy
def test_repo_health_check_init_version_parsed_by_regex_not_import() -> None:
    """Check 1c（T4-③）：__version__ 必须正则解析，禁止 import 包。"""
    import re

    script_text = SCRIPT.read_text(encoding="utf-8")
    # 解析器所在区段：Check 1c 段（以 "__init__" 段标题起，至下一个 Check 段止）
    marker = script_text.find("__init__")
    assert marker != -1, "script must reference __init__ (Check 1c missing)"
    segment = script_text[marker:]
    assert "__version__" in segment, "Check 1c must read __version__ from __init__.py"
    assert "import infra_core" not in segment and "importlib" not in segment, (
        "Check 1c must regex-parse __version__, never import the package"
    )
    assert re.search(r"re\.search|__version__\\s", segment) or "grep" in segment, (
        "Check 1c must use regex-style parsing (re.search or equivalent)"
    )


@pytest.mark.business_policy
def test_repo_health_check_init_version_header_names_four_sources() -> None:
    """Check 1c（T4-④）：脚本头注释与 1c 输出含四项源名。"""
    script_text = SCRIPT.read_text(encoding="utf-8")
    header = script_text.split("set -euo pipefail")[0]
    for source in ("pyproject", "manifest", "uv.lock", "__init__"):
        assert source in header, (
            f"script header comment must name the {source!r} source (four-source alignment scope)"
        )
    assert "--full" in header, "header must note latest tag as a --full-only extra section"


# ─── T6: 离线对齐集 vs 发布窗口集分工锁 ───


@pytest.mark.business_policy
def test_repo_health_check_ci_mode_covers_four_sources_without_tag_section() -> None:
    """T6-①：--ci 输出含四源段且不含 Latest git tag 段（离线对齐集）。"""
    with tempfile_git_repo() as repo:
        result = _run_health_check(repo, "--ci")
        combined = result.stdout + result.stderr
        for marker in (
            "pyproject.toml version",
            ".release-please-manifest.json version",
            "uv.lock root package version",
            "__init__",
        ):
            assert marker in combined, (
                f"--ci output must include the {marker!r} segment:\n{combined}"
            )
        assert "Latest git tag" not in combined, (
            f"--ci output must NOT include the 'Latest git tag' section "
            f"(offline alignment set; gate3 owns the release-window tag check):\n{combined}"
        )


@pytest.mark.business_policy
def test_repo_health_check_full_mode_includes_tag_section() -> None:
    """T6-②：--full 输出含 Latest git tag 段（tag 检查为 git describe 本地口径）。"""
    with tempfile_git_repo() as repo:
        result = _run_health_check(repo, "--full")
        combined = result.stdout + result.stderr
        assert "Latest git tag alignment" in combined, (
            f"--full output must include the 'Latest git tag alignment' section "
            f"(git describe local probe, no gh dependency):\n{combined}"
        )
        assert "gh " not in combined.replace("gh CLI remote checks", ""), (
            f"--full tag check must stay on the local git describe probe "
            f"(no gh dependency):\n{combined}"
        )


# ─── OBS-1: pyproject 值交接面（eval 消除——命令注入负例） ───


def _read_pyproject_raw(repo: Path) -> str:
    return (repo / "pyproject.toml").read_text(encoding="utf-8")


def test_repo_health_check_pyproject_name_with_quote_no_command_injection() -> None:
    """含单引号＋命令替换载荷的包名必须原样透传，不触发 eval 展开（OBS-1）。

    负例构造：pyproject name 含单引号＋命令替换形态载荷（`printf` 落哨兵
    文件）。旧 eval+repr 形态下，CPython 对含单引号值发射双引号字面量，
    bash 双引号内 $(…) 会执行；交接面改成单次 python 直印＋行读回后，
    载荷只是数据。断言：脚本正常完成对齐检查（版本对齐段输出在位），
    且载荷未执行（哨兵文件不存在）。
    """
    sentinel = "injection_sentinel_marker.txt"
    payload_name = f"it's-$({{ printf x > {sentinel} ; }})-`printf y >> {sentinel}`"
    with tempfile_git_repo() as repo:
        text = _read_pyproject_raw(repo)
        m = re.search(r'name = "([^"]+)"', text)
        assert m, "fixture failed to locate pyproject name"
        drifted = text.replace(f'name = "{m.group(1)}"', f'name = "{payload_name}"', 1)
        assert drifted != text, "fixture failed to construct payload name"
        (repo / "pyproject.toml").write_text(drifted, encoding="utf-8")

        result = _run_health_check(repo, "--ci")
        combined = result.stdout + result.stderr
        # 载荷未执行：哨兵文件不存在（执行过任一替换段即会落盘）
        assert not (repo / sentinel).exists(), (
            f"command substitution payload was EXECUTED; output:\n{combined}"
        )
        # 值只作数据消费：版本对齐段照常运行（脚本不因载荷崩/中断）
        assert "pyproject.toml version" in combined, (
            f"version alignment section must still run with payload name; output:\n{combined}"
        )


def test_repo_health_check_pyproject_extraction_no_shell_eval_surface() -> None:
    """pyproject 值交接面禁止 shell 求值（repr 非 shell 引用语义——结构性锁定）。"""
    script_text = SCRIPT.read_text(encoding="utf-8")
    # 只扫执行面（strip 头注），头注解释「为何不用 eval」属文档不算违例。
    code_lines = [line for line in script_text.splitlines() if not line.lstrip().startswith("#")]
    assert not any(re.search(r"\beval\b", line) for line in code_lines), (
        "repo_health_check.sh must not evaluate any Python-emitted value in the shell "
        "(repr is Python literal semantics, not shell quoting; shell-evaluating it "
        "re-introduces the OBS-1 command-injection surface)"
    )


# ─── helpers ───


def _script_env() -> dict[str, str] | None:
    """Ensure subprocess `python3` has tomllib (>= 3.11).

    本机默认 python3 可能是 3.9（无 tomllib）；仓库 requires-python 是
    ==3.12.*，CI runner 预装 3.12 无此问题。本地运行测试时若当前解释器
    有 tomllib 而 PATH 上的 python3 没有，把当前解释器目录前置到子进程
    PATH，保证被测脚本的 `python3` 与测试解释器同源。
    """
    import os
    import sys

    probe = subprocess.run(["python3", "-c", "import tomllib"], capture_output=True)
    if probe.returncode == 0:
        return None
    if sys.version_info < (3, 11):
        return None  # 当前解释器也没有 tomllib，无法补救，按原样运行
    return {**os.environ, "PATH": f"{Path(sys.executable).parent}:{os.environ.get('PATH', '')}"}


def read_pyproject_version(repo: Path) -> str:
    with (repo / "pyproject.toml").open("rb") as f:
        return str(tomllib.load(f)["project"]["version"])


def read_pyproject_name(repo: Path) -> str:
    with (repo / "pyproject.toml").open("rb") as f:
        return str(tomllib.load(f)["project"]["name"])


@contextmanager
def tempfile_git_repo() -> Iterator[Path]:
    """Materialize a temp git repo mirroring REPO_ROOT's checked-in files.

    repo_health_check.sh 顶部 `git rev-parse --show-toplevel && cd` 会把
    工作目录钉到真实仓库根，无法在子目录内构造漂移——必须把脚本连同
    pyproject.toml/uv.lock 复制进临时 git 仓库再运行。
    """
    with tempfile.TemporaryDirectory(prefix="infra712-health-") as name:
        repo = Path(name)
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        for rel in (
            "pyproject.toml",
            "uv.lock",
            "scripts/repo_health_check.sh",
            "src/infra_core/__init__.py",
        ):
            src = REPO_ROOT / rel
            dst = repo / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        # .release-please-manifest.json 若缺失会让 Check 1 先报错，淹没了被测
        # 的 Check 1b 输出；复制以保持单一失败源
        manifest = REPO_ROOT / ".release-please-manifest.json"
        if manifest.exists():
            shutil.copy2(manifest, repo / ".release-please-manifest.json")
        yield repo
