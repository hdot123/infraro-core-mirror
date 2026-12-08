"""真树变更互斥锁单源契约（CI 竞态红修复 · run 45087850044 锁面）。

六道锁：

* 单源常量：所有真树探针互斥消费面（wall/api 套件与 hardening_baseline
  快照口径）的锁路径必须解析自 ``_TREE_PROBE_LOCK_PATH`` 单源——任何消费面
  回退到本地字面量复制（同名同位即翻倍）即红。
* 注入窗口互斥：真树探针注入窗口（唯一真树变更写手，改 M-GOV 属主
  scripts/check_boundary.py）与指纹工具真树全量口径互斥——持注入锁期间
  ``hardening_baseline.build_fingerprints(root, toml)``（ref=None 工作树口径）
  两次全量重算逐项相等且无时戳漂移（断言口径＝既有幂等判例，
  tests/test_hardening_baseline_contract.py::TestIdempotence 同款）。
* 锁工具闭环：``tree_probe_lock()`` 上下文可重入共享文件锁（fcntl.flock
  LOCK_EX，路径缺席时自动创建）；锁文件位于仓库根 ``..``（与 tmp 树构建
  共用一把），同进程二次进入不自我死锁。
* 文件锁唯一性：fcntl flock 语义对齐既有实现（两持锁进程互斥）——子进程
  持锁时父进程尝试拿锁必被挡（fork 继承 fd 的 flock 语义）；解锁后立即可
  重入。
* 快照口径消费面齐备：TestVerifyMode 两个真树口径判例
  （test_verify_against_own_anchor_commit_exit_zero ＋
  test_verify_cli_roundtrip_tmp_snapshot_exit_zero）与幂等判例族、
  live 汇总守恒判例必须显式声明树变更互斥（源码断言：消费面函数体内出现
  单源 helper 调用）——结构性红，防未来新增真树口径判例再裸奔。
* 探针写手锁定窗口：真树探针写手（tests/test_api_symbol_contract.py 的
  test_e2e_probe_inject_and_revert_cycle）必须在锁内完成「注入→红→还原→绿」
  全程（源码断言）；还原后路径恢复。

历史：锁实现此前在 test_module_wall / test_api_symbol / test_api_collab /
test_api_b3 / test_api_scrutiny_fix 五文件内联复制，消费面互不同源，
test_hardening_baseline_contract 的真树快照口径完全无锁——CI test-groups
腿（-n 4 xdist）注入窗口撞上指纹重算窗口即翻红（run 45087850044，
M-GOV files/sha256/汇总指纹三处不一致）。本件把锁单源化并把全部真树口径
消费面收进同一锁族；断言本体零变化（只加锁）。
"""

from __future__ import annotations

import ast
import fcntl
import importlib.util
import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCKS_HELPER = REPO_ROOT / "tests" / "tree_probe_lock.py"
HARDENING_TOOL = REPO_ROOT / "scripts" / "hardening_baseline.py"
SYMBOL_CONTRACT = REPO_ROOT / "tests" / "test_api_symbol_contract.py"

pytestmark = [pytest.mark.business_policy, pytest.mark.security]

_spec = importlib.util.spec_from_file_location("hardening_baseline_race_under_test", HARDENING_TOOL)
hb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hb)

_lock_spec = importlib.util.spec_from_file_location("tree_probe_lock_under_test", LOCKS_HELPER)
tpl = importlib.util.module_from_spec(_lock_spec)
_lock_spec.loader.exec_module(tpl)


# ---------------------------------------------------------------------------
# 单源常量
# ---------------------------------------------------------------------------


def test_single_source_lock_constant_is_canonical_name():
    """单源常量＝仓根外共享锁文件名（与既有五文件内联实现同名同位）。"""
    assert tpl._TREE_PROBE_LOCK_PATH == REPO_ROOT.parent / ".wall-e2e-probe.lock"


def _consumer_lock_literals(rel: str) -> set[str]:
    """收集消费面文件 AST 里的 ``Path(...)/ ".wall-e2e-probe.lock"`` 型字面量。"""
    tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
    hits: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if ".wall-e2e-probe.lock" in node.value:
                hits.add(node.value)
    return hits


@pytest.mark.parametrize(
    "rel",
    [
        "tests/test_module_wall.py",
        "tests/test_api_symbol_contract.py",
        "tests/test_api_collab_contract.py",
        "tests/test_api_b3_contract.py",
        "tests/test_api_scrutiny_fix_contract.py",
    ],
)
def test_wall_suites_import_single_source_lock(rel: str):
    """五套件锁路径全部解析自单源 helper，禁止回退本地字面量复制。"""
    src = (REPO_ROOT / rel).read_text(encoding="utf-8")
    assert "tree_probe_lock" in src, f"{rel} 未消费单源锁 helper"
    assert "from tests.tree_probe_lock import" in src or ("import tree_probe_lock" in src), (
        f"{rel} 未显式 import 单源锁 helper"
    )
    literals = _consumer_lock_literals(rel)
    assert literals == set(), f"{rel} 残留本地锁路径字面量（须单源）: {literals}"


def test_hardening_contract_consumes_single_source_lock():
    """hardening 契约件必须 import 单源锁 helper（真树口径消费面收编）。"""
    src = (REPO_ROOT / "tests" / "test_hardening_baseline_contract.py").read_text(encoding="utf-8")
    assert "from tests.tree_probe_lock import" in src, "hardening 契约件未接入单源锁"
    literals = _consumer_lock_literals("tests/test_hardening_baseline_contract.py")
    assert literals == set(), f"hardening 契约件残留本地锁字面量: {literals}"


# ---------------------------------------------------------------------------
# 锁工具本体
# ---------------------------------------------------------------------------


def test_lock_context_is_reentrant_within_process():
    """同进程重入不自我死锁（与既有「模块级 fixture＋函数级 with」用法兼容）。"""
    with tpl.tree_probe_lock():
        with tpl.tree_probe_lock():
            assert tpl._TREE_PROBE_LOCK_PATH.is_file()


_CHILD_HOLD_CODE = """import fcntl, os, sys, time
fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT)
fcntl.flock(fd, fcntl.LOCK_EX)
print("held", flush=True)
deadline = time.monotonic() + float(sys.argv[2])
while not os.path.exists(sys.argv[3]) and time.monotonic() < deadline:
    time.sleep(0.05)
fcntl.flock(fd, fcntl.LOCK_UN)
os.close(fd)
"""


def test_file_lock_excludes_second_holder(tmp_path: Path):
    """fcntl flock 互斥：第二进程持 LOCK_EX 必被挡；持锁者退出后立即可入。

    子进程持锁→stdout 就绪信号→父进程 LOCK_EX|LOCK_NB 确认挡（EWOULDBLOCK）→
    放行信号→子进程解锁退出→父进程立即可重入。全同步流程；子进程走独立
    解释器（无继承锁，避 fork-in-threaded 风险）。
    """
    import errno
    import subprocess as sp

    release = tmp_path / "release"
    proc = sp.Popen(
        [
            sys.executable,
            "-c",
            _CHILD_HOLD_CODE,
            str(tpl._TREE_PROBE_LOCK_PATH),
            "10",
            str(release),
        ],
        stdout=sp.PIPE,
        text=True,
    )
    try:
        ack = proc.stdout.readline().strip()
        assert ack == "held", f"子进程未报告持锁即退出: {ack!r}"
        fd = os.open(str(tpl._TREE_PROBE_LOCK_PATH), os.O_RDWR | os.O_CREAT)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                assert exc.errno in (errno.EWOULDBLOCK, errno.EACCES), (
                    f"第二持有者未被 flock 挡（互斥失效）: {exc}"
                )
            else:
                pytest.fail("第二持有者未被 flock 挡（互斥失效）")
        finally:
            os.close(fd)
        release.write_text("1", encoding="utf-8")
        proc.wait(timeout=10)
        assert proc.returncode == 0, f"子进程未按放行信号退出 rc={proc.returncode}"
        with tpl.tree_probe_lock():
            pass  # 持锁者退出后父进程立即可重入
    finally:
        release.write_text("1", encoding="utf-8")
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)


# ---------------------------------------------------------------------------
# 注入窗口 × 指纹工具真树口径互斥
# ---------------------------------------------------------------------------


class TestSnapshotFacesHoldTreeProbeLock:
    """TestVerifyMode 真树口径判例与幂等族必须显式持树变更互斥（结构性红）。"""

    @pytest.mark.parametrize(
        ("class_name", "method_name"),
        [
            ("TestVerifyMode", "test_verify_against_own_anchor_commit_exit_zero"),
            ("TestVerifyMode", "test_verify_cli_roundtrip_tmp_snapshot_exit_zero"),
            ("TestIdempotence", "test_same_tree_reruns_identical"),
            ("TestIdempotence", "test_ref_mode_reruns_identical"),
            ("TestDeterminismAndSummary", "test_live_summary_conserves_total_files"),
        ],
    )
    def test_face_declares_tree_probe_lock(self, class_name: str, method_name: str):
        tree = ast.parse(
            (REPO_ROOT / "tests" / "test_hardening_baseline_contract.py").read_text(
                encoding="utf-8"
            )
        )
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                fn = next(
                    (
                        f
                        for f in node.body
                        if isinstance(f, ast.FunctionDef) and f.name == method_name
                    ),
                    None,
                )
                assert fn is not None, f"{class_name}.{method_name} 缺席"
                src = ast.unparse(fn)
                assert "tree_probe_lock" in src, (
                    f"{class_name}.{method_name} 真树口径未持树变更互斥锁 "
                    "（run 45087850044 竞态面复辟）"
                )
                return
        pytest.fail(f"{class_name} 缺席")

    def test_real_tree_probe_writer_locked_in_symbol_suite(self):
        """真树探针写手必须在锁内完成注入→红→还原→绿全程（源码断言）。"""
        tree = ast.parse(SYMBOL_CONTRACT.read_text(encoding="utf-8"))
        fn = next(
            (
                f
                for node in ast.walk(tree)
                if isinstance(node, ast.FunctionDef)
                for f in [node]
                if f.name == "test_e2e_probe_inject_and_revert_cycle"
            ),
            None,
        )
        assert fn is not None, "真树探针写手缺席"
        src = ast.unparse(fn)
        for anchor in ("tree_probe_lock", "villain.write_text", "original, encoding"):
            assert anchor in src, f"探针写手缺锚点 {anchor}（注入/还原须在锁内）"


def test_snapshot_faces_hold_lock_functional_roundtrip():
    """功能绿腿：锁内对真树全量重算两次逐项相等（幂等判例的锁内复跑）。"""
    with tpl.tree_probe_lock():
        result_a = hb.build_fingerprints(REPO_ROOT, REPO_ROOT / "docs/specs/modules.toml")
        result_b = hb.build_fingerprints(REPO_ROOT, REPO_ROOT / "docs/specs/modules.toml")
    keys = ("files", "sha256_of_files_payload", "file_count")
    for module_id, doc in result_a["modules"].items():
        other = result_b["modules"][module_id]
        for key in keys:
            assert doc[key] == other[key], f"模块 {module_id} 键 {key} 两次重算不一致"
