"""真树变更互斥锁单源 helper（wall/api 契约套件与指纹快照口径共用）。

读窗口把 M-GOV 属主真文件短暂改写为探针态（不可 import 的 from-import 行），
凡按工作树口径读真文件的测试面（真树全仓守卫扫描、tmp 探针树基座复制、
hardening_baseline 指纹重算/verify roundtrip、守卫脚本模块加载）都必须在同一
把文件锁内进行——注入窗口与读窗口互斥，CI xdist（test-groups -n 4）跨文件
并发下不再撞红（run 45087850044：verify roundtrip 与真树探针注入撞窗，
M-GOV files/sha256/汇总指纹三处不一致）。

锁文件定位在仓库根 ``..``（xdist worker 共享的仓外构建产物区，不入仓）：
五套件既有内联实现的同名同位语义原样收编，锁覆盖「真树被改窗口」全程。
"""

from __future__ import annotations

import fcntl
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

REPO_ROOT = Path(__file__).resolve().parents[1]

_TREE_PROBE_LOCK_PATH = REPO_ROOT.parent / ".wall-e2e-probe.lock"

# 模块级 fd＋重入计数：flock 锁随进程 fd 生效——同一 xdist worker 内模块级
# fixture（probe_tree 基座复制）持锁期间函数体再进同锁不得自我死锁，也不得
# 在内层 with 退出时提前放锁（老实现按需重开 fd 会在嵌套场景提前释放）。
# fd 对应的文件对象必须常驻（只留 .fileno() 会被 GC 关闭 → EBADF）。
# fd 是进程资源，xdist 多 worker 各持一份，跨进程互斥由 flock 语义承载。
# 单线程口径：每个 worker 进程串行执行用例。
_lock_file = None
_lock_fd: int | None = None
_lock_depth = 0


def _ensure_lock_fd() -> int:
    global _lock_file, _lock_fd
    if _lock_fd is None:
        _TREE_PROBE_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
        _lock_file = _TREE_PROBE_LOCK_PATH.open("a+")
        _lock_fd = _lock_file.fileno()
    return _lock_fd


@contextmanager
def tree_probe_lock() -> Iterator[None]:
    """真树变更互斥锁：进入＝LOCK_EX 排他持有，退出＝按重入深度释放。

    同进程同线程可重入（嵌套 with 只在最外层进出时 flock）；跨进程互斥由
    flock 承载。锁窗口必须覆盖真树被改/被读全程（注入→断言→还原）。
    """
    global _lock_depth
    fd = _ensure_lock_fd()
    if _lock_depth == 0:
        fcntl.flock(fd, fcntl.LOCK_EX)
    _lock_depth += 1
    try:
        yield
    finally:
        _lock_depth -= 1
        if _lock_depth == 0:
            fcntl.flock(fd, fcntl.LOCK_UN)
