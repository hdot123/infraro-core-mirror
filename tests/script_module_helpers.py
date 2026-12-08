"""Helper utilities for loading script modules in tests."""

import importlib.util
import subprocess
import sys
import time
from pathlib import Path

# 真树探针互斥锁文件名（tests/test_api_symbol_contract.py _E2E_PROBE_LOCK
# 同源）：wall 契约测试在注入窗口内瞬时改写 scripts/check_boundary.py，
# 并发 worker 的模块加载可能读到探针行（含不可 import 符号的 from-import）
# ——加载失败时短暂退避重试，注入窗口（<1s）过后即复原。
_PROBE_LOCK_NAME = ".wall-e2e-probe.lock"


def load_script_module(script_path: Path, module_name: str):
    """Dynamically load a script as a module for testing.

    This allows testing script functions without executing them as main programs.
    """
    last_exc: Exception | None = None
    for attempt in range(8):
        try:
            spec = importlib.util.spec_from_file_location(module_name, script_path)
            if spec is None or spec.loader is None:
                raise ImportError(f"Cannot load script: {script_path}")

            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)

            return module
        except ImportError as exc:
            last_exc = exc
            # 退避重试读窗口：wall e2e 探针注入（~1s）内 check_boundary.py
            # 短暂含不可 import 的探针行；锁存在与否不是可靠信号（xdist
            # worker 可能恰在锁释放后的文件写回完成前读旧内容），按固定
            # 退避重载直到成功或重试耗尽（>3s 已远超注入窗口）。
            time.sleep(0.5 * (attempt + 1))
    raise last_exc  # type: ignore[misc]


def run_cli_json_contract(script_path: Path, repo_root: Path) -> None:
    """共享的 guard 脚本 ``--json`` CLI 契约断言（INFRA-696）。

    多个 guard 契约测试（check_boundary / check_doc_classification）此前各自
    内联同一段 ``--json`` 冒烟断言，触发 CODE_HYGIENE_DUPLICATE_BLOCK
    （同名函数 test_cli_json_output 100% AST 相似）。收敛到本 helper 单点维护，
    各测试文件只保留薄包装调用。
    """
    result = subprocess.run(
        [sys.executable, str(script_path), "--json"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"CLI failed: {result.stderr}"
    assert "findings" in result.stdout, "JSON output must contain 'findings'"
    assert "count" in result.stdout, "JSON output must contain 'count'"


def run_live_repo_clean_contract(script_path: Path, repo_root: Path, check_name: str) -> None:
    """共享的 guard 脚本 live-repo-clean 契约断言（INFRA-697）。

    check_boundary 与 check_doc_classification 的 test_live_repo_clean 此前
    各自内联同一段「对真实仓库跑一遍、期望 exit 0」断言（97% AST 相似），
    触发 CODE_HYGIENE_DUPLICATE_BLOCK。收敛到本 helper 单点维护，差异化的
    失败提示文案由 *check_name* 参数提供。
    """
    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"Live repo failed {check_name} check:\nstdout: {result.stdout}\nstderr: {result.stderr}"
    )


def init_test_git_repo(repo_path: Path) -> None:
    """Initialize a minimal git repository for testing."""
    subprocess.run(["git", "init"], cwd=repo_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "Initial commit"],
        cwd=repo_path,
        check=True,
        capture_output=True,
    )
