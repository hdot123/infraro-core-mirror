"""version_sync 锁常量与锁预算行为特征化锁（刀8 M-EVO T5 / S6 佐证）。

`SYNC_LOCK_STALE_SECONDS`（10.0s）与 `SYNC_LOCK_WAIT_SECONDS`（2.0s）两常量
此前零测试锁定；它们共同定义 `.sync.lock` 并发守卫的预算语义：

- stale 阈值：锁龄超过它视为 abandoned（持锁进程崩溃残留），可打断；
- wait 预算：并发持锁时给对方一个短窗完成，而不是首个 EEXIST 即放弃。

本文件锁两层：
1. **常量字面锁**——两常量精确 ==10.0 / ==2.0（漂移须走裁定并同步本锁）；
2. **wait 窗口重试语义冒烟**——新鲜锁（非 stale）竞争：wait 预算耗尽后
   `owned=False`（现网「lock_skipped/同步让位」语义的特征化），以及
   abandoned stale 锁被现网打破（unlink 后成功接管）。

特征化锁（出生即绿）：锁现网已存在的行为防漂移，非修复格。S6=
version_sync 面内零改动声明的行为不变佐证。
"""

import os
import time

import pytest

from infra_core.engine.version_sync import (
    SYNC_LOCK_STALE_SECONDS,
    SYNC_LOCK_WAIT_SECONDS,
    _sync_lock,
)

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]


class TestLockConstants:
    """两常量字面锁（version_sync.py:80/:84）。"""

    def test_stale_seconds_is_ten(self):
        assert SYNC_LOCK_STALE_SECONDS == 10.0, (
            "SYNC_LOCK_STALE_SECONDS 漂移——锁弃用阈值变更须走裁定并同步本锁"
            "（tests/test_version_sync_lock_constants.py）"
        )

    def test_wait_seconds_is_two(self):
        assert SYNC_LOCK_WAIT_SECONDS == 2.0, (
            "SYNC_LOCK_WAIT_SECONDS 漂移——锁等待预算变更须走裁定并同步本锁"
            "（tests/test_version_sync_lock_constants.py）"
        )

    def test_both_are_floats(self):
        """两常量均为 float（时间预算语义，防被改成 int 秒数后精度劣化）。"""
        assert isinstance(SYNC_LOCK_STALE_SECONDS, float)
        assert isinstance(SYNC_LOCK_WAIT_SECONDS, float)


class TestLockWaitBudgetSemantics:
    """锁预算行为冒烟：wait 窗口重试语义特征化。"""

    def test_fresh_lock_contention_exhausts_wait_and_yields(self, tmp_path, monkeypatch):
        """新鲜锁竞争：wait 预算耗尽 → owned=False（同步让位，现网语义）。

        场景：另一持锁者刚创建 .sync.lock（mtime=now，远未到 10s stale 阈值）。
        本侧在 2.0s wait 窗口内反复重试失败，窗口耗尽后必须放弃锁
        （owned=False）——`_patch_three_files_under_lock` 对此返回
        lock_skipped=True（「sync lock held by concurrent holder」），即
        并发下同步让位的现网特征。
        """
        lock_dir = tmp_path / "memory" / "system"
        lock_dir.mkdir(parents=True)
        lock_path = lock_dir / ".sync.lock"
        lock_path.write_text(f"{os.getpid()}", encoding="utf-8")  # 新鲜竞争锁

        started = time.monotonic()
        with _sync_lock(tmp_path) as owned:
            pass  # 上下文退出即断言前置完成；owned 在 with 内捕获
        elapsed = time.monotonic() - started

        # 现网特征：新鲜锁（不可打断）+ 竞争 → wait 预算耗尽后让位
        assert owned is False, "新鲜锁竞争在 wait 预算耗尽后必须 owned=False（让位）"
        assert elapsed >= SYNC_LOCK_WAIT_SECONDS * 0.9, (
            f"让位前必须真实等待 wait 窗口（实测 {elapsed:.2f}s < "
            f"{SYNC_LOCK_WAIT_SECONDS * 0.9:.2f}s）"
        )
        # 让位方不得动他人持有的锁文件
        assert lock_path.exists(), "让位方不得删除并发持有者的锁文件"

    def test_abandoned_stale_lock_is_broken_and_taken_over(self, tmp_path):
        """abandoned stale 锁：超过 stale 阈值 → 被打破（unlink）并接管。

        场景：.sync.lock 的 mtime 被回拨到 10s stale 阈值之外（模拟持锁
        进程崩溃残留）。现网语义：锁被视为 abandoned，unlink 后本侧成功
        O_CREAT|O_EXCL 接管（owned=True），退出时清理自己的锁。
        """
        lock_dir = tmp_path / "memory" / "system"
        lock_dir.mkdir(parents=True)
        lock_path = lock_dir / ".sync.lock"
        lock_path.write_text("999999", encoding="utf-8")  # 崩溃残留锁

        # 回拨锁龄到 stale 阈值之外（阈值 + 余量）
        stale_age = SYNC_LOCK_STALE_SECONDS + 5.0
        old = time.time() - stale_age
        os.utime(lock_path, (old, old))

        with _sync_lock(tmp_path) as owned:
            assert owned is True, "abandoned stale 锁必须被打破并接管（owned=True）"
            # 接管方持有期间锁文件在位（自己写的 pid）
            assert lock_path.exists()

        # 退出时清理自己的锁
        assert not lock_path.exists(), "owned 方退出时必须清理自己持有的锁"

    def test_uncontended_lock_acquires_immediately(self, tmp_path):
        """无竞争：锁立即获取（不消耗 wait 预算）。"""
        lock_dir = tmp_path / "memory" / "system"
        lock_dir.mkdir(parents=True)

        started = time.monotonic()
        with _sync_lock(tmp_path) as owned:
            assert owned is True
        elapsed = time.monotonic() - started

        assert elapsed < SYNC_LOCK_WAIT_SECONDS * 0.5, (
            f"无竞争获取不应消耗 wait 预算（实测 {elapsed:.3f}s）"
        )
        assert not (lock_dir / ".sync.lock").exists()
