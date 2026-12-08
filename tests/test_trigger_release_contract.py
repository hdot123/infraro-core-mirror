"""trigger-release.sh 契约测试

覆盖 VAL-MAC-007~023, VAL-MAC-025~026, VAL-MAC-035:
- 幂等锁机制（同 tag 重放零副作用）
- 锁文件形状正确且原子写入
- engineConsumer: true 选仓逻辑
- 无消费者安静退出且不写锁
- 干净仓 ff 拉取
- 脏工作树跳过
- 分叉仓跳过不 force
- 单点失败错误隔离
- droid 调用形状（tag/metadata/session_id）
- dry-run 输出三要素且零副作用
- shellcheck + bash -n 通过
- bash 3.2 运行时兼容
- MANIFEST 登记
- tag 含 / 的锁文件名安全

测试隔离：使用 stub droid + fixture 仓 + env 覆盖（WEBHOOK_BASE/LOCKS_DIR 等）。

竞态族（VAL-F-001）：固定 sleep 等后台子壳在负载 runner 上竞态（run 38389808723
实证 PR 上下文 -n 8 同样红），已改为 _wait_for_log_marker 轮询子壳完成标记做
确定性同步；pushrun_sensitive 标记保留为 push 语境（GITHUB_EVENT_NAME=push）
保险层——PR 上下文与本地照常全量执行；族清单与行为契约见
tests/test_pushrun_sensitive_contract.py。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent
TRIGGER_SCRIPT = REPO_ROOT / "webhook-scripts" / "trigger-release.sh"


def _make_env(tmp_path: Path, home_override: Path | None = None) -> dict:
    """构造测试环境变量（env 覆盖优先，对齐 write-pending-ci.sh 常数惯例）"""
    env = os.environ.copy()

    # 隔离 webhook 目录
    webhook_base = tmp_path / "webhook"
    webhook_base.mkdir(exist_ok=True)
    env["WEBHOOK_BASE"] = str(webhook_base)

    locks_dir = tmp_path / "locks"
    locks_dir.mkdir(exist_ok=True)
    env["LOCKS_DIR"] = str(locks_dir)

    log_dir = tmp_path / "logs"
    log_dir.mkdir(exist_ok=True)
    env["LOG_DIR"] = str(log_dir)

    # 跨平台 Python
    env["PYTHON_BIN"] = sys.executable

    # HOME 隔离
    if home_override:
        env["HOME"] = str(home_override)

    return env


def _create_repositories_yml(tmp_path: Path, consumers: list[dict]) -> Path:
    """创建测试用 repositories.yml"""
    import yaml

    config = {"teams": {"infra": {"repos": consumers}}}
    config_path = tmp_path / "repositories.yml"
    config_path.write_text(yaml.dump(config, default_flow_style=False))
    return config_path


def _create_fixture_repo(
    tmp_path: Path, name: str, dirty: bool = False, diverged: bool = False
) -> Path:
    """创建 fixture git 仓（干净可 ff / 工作树脏 / 本地分叉）"""
    import subprocess as sp

    # 直接创建一个本地 git 仓，不设置 remote/upstream
    # 这样可以避免复杂的 push/pull 设置
    repo = tmp_path / name
    repo.mkdir()
    sp.run(["git", "init"], cwd=repo, capture_output=True, check=True)
    sp.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo,
        capture_output=True,
        check=True,
    )
    sp.run(["git", "config", "user.name", "Test User"], cwd=repo, capture_output=True, check=True)

    # 初始提交
    (repo / "README.md").write_text(f"# {name}\n")
    sp.run(["git", "add", "."], cwd=repo, capture_output=True, check=True)
    sp.run(["git", "commit", "-m", "initial"], cwd=repo, capture_output=True, check=True)

    if dirty:
        # 工作树脏：未提交改动
        (repo / "dirty.txt").write_text("dirty\n")
    elif diverged:
        # 本地分叉：本地有未推送的提交（但因为没有 remote，这只是一个状态标记）
        (repo / "local.txt").write_text("local\n")
        sp.run(["git", "add", "."], cwd=repo, capture_output=True, check=True)
        sp.run(["git", "commit", "-m", "local commit"], cwd=repo, capture_output=True, check=True)

    return repo


def _get_head_sha(repo: Path) -> str:
    """获取仓 HEAD sha"""
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def _wait_for_log_marker(log_file: Path, marker: str, timeout: float = 60.0) -> str:
    """轮询等待后台派发子壳写入完成标记（VAL-F-001 确定性化）。

    固定 sleep 在负载 runner 上不可靠（run 38389808723：PR 上下文 -n 8 负载下
    子壳 2~3s 内未写完日志，断言读到不完整内容轮换红）。以子壳日志标记为锚
    轮询，60s 等待窗覆盖观测尾延迟；标记超时未出现直接失败——空等通过会
    掩盖派发腿真实回归。返回最终日志内容供诊断。
    """
    deadline = time.monotonic() + timeout
    content = ""
    while time.monotonic() < deadline:
        if log_file.exists():
            content = log_file.read_text(errors="ignore")
            if marker in content:
                return content
        time.sleep(0.2)
    raise AssertionError(
        f"等待后台派发日志标记超时（{timeout:.0f}s）: {marker!r} 未出现，日志尾部:\n"
        f"{content[-2000:]}"
    )


def _count_stub_droid_calls(log_file: Path) -> int:
    """统计 stub droid 调用次数"""
    if not log_file.exists():
        return 0
    content = log_file.read_text()
    return content.count("[STUB_DROID]")


def _read_lock(locks_dir: Path, tag: str) -> dict | None:
    """读取指定 tag 的锁 JSON；不存在返回 None（非法 JSON 直接抛异常）。"""
    lock_file = locks_dir / f"release-announce-{tag.replace('/', '-')}.json"
    if not lock_file.exists():
        return None
    return json.loads(lock_file.read_text())


def _wait_for_lock_state(
    locks_dir: Path,
    tag: str = "v1.0.0",
    done: set[str] | None = None,
    attempts_gte: int | None = None,
    timeout: float = 30.0,
) -> dict:
    """轮询等待锁状态达到预期（确定性等待，禁裸 sleep 的 T5 等价物）。

    - done：要求 done_consumers ⊇ done（全部在场）；
    - attempts_gte：要求 attempts >= 该值。
    状态落盘在派发循环结束后原子更新，主进程返回时可能尚未写完——以锁内容
    本身为锚轮询，30s 窗覆盖后台子壳尾延迟（本地文件写，远短于日志标记族
    的 60s 窗）；超时直接失败（空等通过会掩盖状态落盘真实回归）。返回最终
    锁数据供诊断。
    """
    deadline = time.monotonic() + timeout
    last: dict | None = None
    while time.monotonic() < deadline:
        last = _read_lock(locks_dir, tag)
        if last is not None:
            ok = True
            if done is not None:
                ok = ok and done.issubset(set(last.get("done_consumers", [])))
            if attempts_gte is not None:
                ok = ok and last.get("attempts", 0) >= attempts_gte
            if ok:
                return last
        time.sleep(0.2)
    raise AssertionError(
        f"等待锁状态超时（{timeout:.0f}s）: tag={tag} done⊇{done} attempts>={attempts_gte}，"
        f"当前锁:\n{json.dumps(last, ensure_ascii=False, indent=2)}"
    )


def _extract_session_ids(log_file: Path) -> list[str]:
    """从日志提取 session_id"""
    if not log_file.exists():
        return []
    content = log_file.read_text()
    session_ids = []
    for line in content.splitlines():
        if "session_id:" in line:
            # 格式：session_id: <id>
            parts = line.split("session_id:")
            if len(parts) > 1:
                session_ids.append(parts[1].strip())
    return session_ids


class TestDryRun:
    """VAL-MAC-021/022: dry-run 输出三要素且零副作用"""

    def test_dry_run_outputs_three_elements(self, tmp_path):
        """--dry-run 打印 tag、锁路径、选中仓清单"""
        env = _make_env(tmp_path)
        config_path = _create_repositories_yml(
            tmp_path,
            [
                {
                    "repoKey": "memory-core",
                    "repoPath": str(tmp_path / "memory"),
                    "engineConsumer": True,
                },
                {"repoKey": "other", "repoPath": str(tmp_path / "other"), "engineConsumer": False},
            ],
        )
        env["REPO_CONFIG"] = str(config_path)

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "--dry-run",
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0
        output = result.stdout
        assert "v1.0.0" in output, "应输出 tag"
        assert "release-announce-v1.0.0.json" in output, "应输出锁路径"
        assert "memory-core" in output, "应输出选中仓清单"
        assert "other" not in output, "不应输出非消费者"

    def test_dry_run_zero_side_effects(self, tmp_path):
        """--dry-run 无锁文件、无 stub droid 调用、仓 HEAD 不变"""
        env = _make_env(tmp_path)
        repo = _create_fixture_repo(tmp_path, "test_repo")
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        head_before = _get_head_sha(repo)
        locks_dir = Path(env["LOCKS_DIR"])

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "--dry-run",
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0
        assert len(list(locks_dir.glob("*.json"))) == 0, "不应生成锁文件"
        head_after = _get_head_sha(repo)
        assert head_before == head_after, "仓 HEAD 不应变化"


class TestConsumerSelection:
    """VAL-MAC-011/012/013: engineConsumer 过滤逻辑"""

    def test_engine_consumer_true_selected(self, tmp_path):
        """engineConsumer: true 的仓被选中"""
        env = _make_env(tmp_path)
        config_path = _create_repositories_yml(
            tmp_path,
            [
                {
                    "repoKey": "memory-core",
                    "repoPath": str(tmp_path / "memory"),
                    "engineConsumer": True,
                },
                {"repoKey": "other", "repoPath": str(tmp_path / "other"), "engineConsumer": False},
            ],
        )
        env["REPO_CONFIG"] = str(config_path)

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "--dry-run",
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert "memory-core" in result.stdout
        assert "other" not in result.stdout

    def test_tilde_path_expanded(self, tmp_path):
        """VAL-MAC-011 补充：~/ 前缀路径应被展开为绝对路径"""
        env = _make_env(tmp_path)
        # 创建 ~/test-tilde-repo 目录
        home = Path.home()
        tilde_repo = home / "test-tilde-repo-expanduser"
        # 池内 runner 异构（muse1 的 HOME 不可写）：无法在真实 HOME 下建探针目录时降级
        try:
            tilde_repo.mkdir(exist_ok=True)
        except OSError as e:
            pytest.skip(
                f"HOME not writable on this runner ({e.errno}); tilde expansion probe needs it"
            )
        try:
            config_path = _create_repositories_yml(
                tmp_path,
                [
                    {
                        "repoKey": "tilde-test",
                        "repoPath": "~/test-tilde-repo-expanduser",
                        "engineConsumer": True,
                    }
                ],
            )
            env["REPO_CONFIG"] = str(config_path)

            result = subprocess.run(
                [
                    str(TRIGGER_SCRIPT),
                    "--dry-run",
                    "v1.0.0",
                    "https://example.com/release",
                    "hdot123/infraro-core",
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
            )

            assert result.returncode == 0
            output = result.stdout
            # 应输出展开后的绝对路径，而非 ~/...
            assert str(tilde_repo) in output, f"应展开 ~ 为绝对路径，实际输出：{output}"
            assert "~/" not in output, "不应包含未展开的 ~/"
        finally:
            # 清理测试目录
            if tilde_repo.exists():
                shutil.rmtree(tilde_repo)

    def test_no_consumers_quiet_exit_no_lock(self, tmp_path):
        """无消费者时安静退出且不写锁"""
        env = _make_env(tmp_path)
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "other", "repoPath": str(tmp_path / "other"), "engineConsumer": False}],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0
        assert len(list(locks_dir.glob("*.json"))) == 0, "不应写锁"
        if log_file.exists():
            content = log_file.read_text()
            assert "无消费者" in content or "no consumers" in content.lower()


class TestIdempotentLock:
    """VAL-MAC-007/008: 幂等锁机制"""

    def test_lock_file_shape_and_atomic_write(self, tmp_path):
        """锁文件为合法 JSON，含六字段（含 done_consumers/attempts 状态域），原子写入无残迹

        S3-续锁族四锚重写：fixture 由 _create_fixture_repo（无 remote，pull 恒失败
        走跳过路径——旧 fixture 钉死的正是缺陷行为）改 _create_bare_remote 真成功
        路径；断言在既有四字段零删改基础上新增 done_consumers/attempts 状态字段。
        （本用例只断言主进程同步写锁形状，不依赖后台子壳时序，不入竞态族。）
        """
        env = _make_env(tmp_path)
        remote, repo = _create_bare_remote(tmp_path, "test_repo")
        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0

        # 检查锁文件
        lock_files = list(locks_dir.glob("release-announce-*.json"))
        assert len(lock_files) == 1, "应生成一个锁文件"

        lock_file = lock_files[0]
        lock_data = json.loads(lock_file.read_text())

        assert lock_data["tag"] == "v1.0.0"
        assert lock_data["repo"] == "hdot123/infraro-core"
        assert isinstance(lock_data["consumers"], list)
        assert "test" in lock_data["consumers"]
        assert "created_at" in lock_data
        # S3 新增状态字段（既有四字段零删改）
        assert "done_consumers" in lock_data, "锁应含 done_consumers 状态字段"
        assert "attempts" in lock_data, "锁应含 attempts 计数字段"
        assert isinstance(lock_data["done_consumers"], list)
        assert isinstance(lock_data["attempts"], int)

        # 无 tmp 残留
        assert len(list(locks_dir.glob("*.tmp*"))) == 0, "不应有 tmp 残留"

    @pytest.mark.pushrun_sensitive
    def test_same_tag_idempotent_replay(self, tmp_path):
        """同 tag 二次触发零副作用（全部消费者 ∈ done_consumers 后重放=幂等跳过锁零改写）

        S3-续锁族四锚重写：fixture 改 _create_bare_remote 真成功路径＋stub droid
        全 done 后二跑，断言「全部完成后重放=幂等跳过且锁零改写」（旧 fixture 的
        「锁存在即跳过」钉死的正是 lock_before_dispatch_skip_permanent 缺陷行为）。
        """
        env = _make_env(tmp_path)
        remote, repo = _create_bare_remote(tmp_path, "test_repo")
        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        # 第一次触发
        result1 = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result1.returncode == 0

        # 等后台子壳跑完消费者并落盘状态（完成标记→锁状态更新在后）
        _wait_for_lock_state(locks_dir, done={"test"})

        lock_file = list(locks_dir.glob("release-announce-*.json"))[0]
        lock_data_before = json.loads(lock_file.read_text())
        mtime_before = lock_file.stat().st_mtime_ns
        # 全部完成后重放的幂等前提
        assert lock_data_before["done_consumers"] == ["test"]

        # 第二次触发（全部消费者已完成 → 幂等跳过）
        result2 = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result2.returncode == 0

        lock_data_after = json.loads(lock_file.read_text())
        mtime_after = lock_file.stat().st_mtime_ns

        # 锁未改写
        assert lock_data_before == lock_data_after
        assert mtime_before == mtime_after

        # 日志含幂等跳过记录（主进程同步落盘）
        assert log_file.exists()
        content = log_file.read_text()
        assert "幂等跳过" in content, "重放日志应含幂等跳过记录"


class TestErrorIsolation:
    """VAL-MAC-015/016/017: 错误隔离"""

    @pytest.mark.pushrun_sensitive
    def test_droid_exec_failure_isolated(self, tmp_path):
        """droid exec 失败时错误隔离：不中断其他仓，记录错误日志"""
        env = _make_env(tmp_path)

        # 创建两个仓：一个正常，一个会触发 droid exec 失败
        _, good_repo = _create_bare_remote(tmp_path, "good_repo")
        _, bad_repo = _create_bare_remote(tmp_path, "bad_repo")

        # 创建会失败的 stub droid（对 bad_repo 返回非零退出码）
        stub_droid = tmp_path / "droid"
        stub_droid.write_text("#!/bin/bash\nexit 1\n")
        stub_droid.chmod(0o755)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"

        config_path = _create_repositories_yml(
            tmp_path,
            [
                {"repoKey": "good", "repoPath": str(good_repo), "engineConsumer": True},
                {"repoKey": "bad", "repoPath": str(bad_repo), "engineConsumer": True},
            ],
        )
        env["REPO_CONFIG"] = str(config_path)

        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        locks_dir = Path(env["LOCKS_DIR"])

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

        # 主进程应立即返回 0
        assert result.returncode == 0

        # 等待后台派发完成（bad 是消费者序列末位，其完成标记保证 good 腿与
        # bad 的非零退出 WARN 都已落盘）
        content = _wait_for_log_marker(log_file, "=== 完成 bad ===")

        # 日志应包含错误信息
        assert (
            "非零退出" in content
            or "non-zero" in content.lower()
            or "exit code" in content.lower()
            or "error" in content.lower()
        )

        # S3 语义域新增锁状态断言：droid exec 非零 → 只记状态不自动重试
        # （bad 计入 done_consumers——防重复 bump PR，副作用面不重放；good 同为 done）
        lock_file = locks_dir / "release-announce-v1.0.0.json"
        _wait_for_lock_state(locks_dir, done={"good", "bad"})
        lock_data = json.loads(lock_file.read_text())
        assert "bad" in lock_data["done_consumers"], (
            "droid exec 非零退出应计入 done_consumers（只记状态不自动重试，防重复 bump PR）"
        )
        assert "good" in lock_data["done_consumers"]

        # 重放：全部消费者 ∈ done_consumers → 幂等跳过、不再派发
        # （本用例 stub droid 为纯 exit 1 桩零捕获，以完成标记计数为派发代理）
        bad_markers_before = content.count("=== 完成 bad ===")
        result_replay = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result_replay.returncode == 0
        log_content = log_file.read_text()
        assert "幂等跳过" in log_content, "全部 done 后重放应幂等跳过"
        assert log_content.count("=== 完成 bad ===") == bad_markers_before, (
            "droid exec 非零已计入 done_consumers，重放不得重派（防重复 bump PR）"
        )

    @pytest.mark.pushrun_sensitive
    def test_dirty_tree_skipped(self, tmp_path):
        """脏工作树跳过且不动用户改动"""
        env = _make_env(tmp_path)
        repo = _create_fixture_repo(tmp_path, "dirty_repo", dirty=True)
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "dirty", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        head_before = _get_head_sha(repo)

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0
        head_after = _get_head_sha(repo)
        assert head_before == head_after, "HEAD 不应变化"

        # 脏树跳过行由后台子壳写：轮询「跳过 dirty」标记后再断言（VAL-F-001）
        content = _wait_for_log_marker(log_file, "跳过 dirty")
        assert "脏" in content or "dirty" in content.lower() or "跳过" in content

    @pytest.mark.pushrun_sensitive
    def test_diverged_repo_skipped_no_force(self, tmp_path):
        """分叉仓跳过且不 force"""
        env = _make_env(tmp_path)
        repo = _create_fixture_repo(tmp_path, "diverged_repo", diverged=True)
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "diverged", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0

        # 等待后台派发写完跳过日志（ff-only 失败 → 「跳过 diverged」标记）
        content = _wait_for_log_marker(log_file, "跳过 diverged")
        # 应记录跳过原因，且无 force 行为
        assert "跳过" in content or "fail" in content.lower()
        assert "force" not in content.lower() or "不 force" in content


class TestTagSafety:
    """VAL-MAC-035: tag 含 / 的锁文件名安全"""

    def test_tag_with_slash_safe_in_dry_run(self, tmp_path):
        """tag 含 / 时脚本不崩溃，不在 LOCKS_DIR 之外创建文件"""
        env = _make_env(tmp_path)
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(tmp_path / "test"), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        locks_before = set(locks_dir.iterdir()) if locks_dir.exists() else set()

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "--dry-run",
                "release/v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

        assert result.returncode == 0
        # 不应在 LOCKS_DIR 之外创建文件
        locks_after = set(locks_dir.iterdir()) if locks_dir.exists() else set()
        assert locks_before == locks_after, "dry-run 不应创建文件"


class TestShellQuality:
    """VAL-MAC-023/025/026: 脚本质量"""

    def test_shellcheck_zero_warnings(self):
        """shellcheck 零告警"""
        from tests.shellcheck_helpers import assert_shellcheck_clean

        # 共享 helper（INFRA-297 判例）：内嵌实现与 poll_releases 门禁文件构成
        # 完全一致的同源复刻，会触发 CODE_HYGIENE_DUPLICATE_BLOCK（backlog #7）
        assert_shellcheck_clean(TRIGGER_SCRIPT)

    def test_bash_syntax_check(self):
        """bash -n 通过"""
        result = subprocess.run(
            ["bash", "-n", str(TRIGGER_SCRIPT)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0, f"bash -n failed:\n{result.stderr}"

    def test_bash_3_2_compatible(self, tmp_path):
        """bash 3.2 运行时兼容"""
        env = _make_env(tmp_path)
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(tmp_path / "test"), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        # 用系统 bash（3.2.57 on macOS）运行
        result = subprocess.run(
            [
                "/bin/bash",
                str(TRIGGER_SCRIPT),
                "--dry-run",
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == 0, f"bash 3.2 failed:\n{result.stderr}"

    def test_no_case_in_piped_while_command_substitution(self):
        """禁 case 出现在「管道喂 while 的命令替换」构造内（bash 3.2 解析炸弹静态锁）

        返工单 gh-775-7021068313：darwin bash 3.2.57 对
        ``VAR=$(... | while ...; do ... case ... ;; esac; done)`` 形态报
        ``syntax error near unexpected token `;;'``（case 携 ;; 出现在管道喂
        while 的命令替换内=bash 3.2 解析器限制；Linux bash 5 可过故 CI 不拦）。
        本锁扫描 trigger-release.sh 全文，逐处 ``case `` 核对嵌套语境：任何
        case 语句若处于「管道喂 while」的命令替换作用域内即红。合法形态白名单：
        flat while＋herestring 喂入（``done <<<``）或进程替代（``done < <(...)``）。
        """
        content = TRIGGER_SCRIPT.read_text()
        lines = content.splitlines()

        violations = []
        # 逐 case 定位：从文件头到该 case 行做字符级 $( / ) 净平衡扫描（跳过引号
        # 内字面量由 bash -n 兜底，此处保守计数）。case 行处净深度 >0 即处于命令
        # 替换体内；再回找该层命令替换的开口行，检查开口行至 case 行间是否含
        # 「| while」（管道直接喂 while）——两条件齐备即 bash 3.2 解析炸弹形态。
        open_stack: list[int] = []  # 每个未闭合 $( 的开口行号（0-based）
        for idx, line in enumerate(lines):
            pos = 0
            while pos < len(line):
                ch = line[pos]
                if ch == "$" and pos + 1 < len(line) and line[pos + 1] == "(":
                    open_stack.append(idx)
                    pos += 2
                    continue
                if ch == "`":
                    open_stack.append(idx)
                    pos += 1
                    continue
                if ch == ")" and open_stack:
                    open_stack.pop()
                pos += 1
            # 行级平衡处理后，若本行含 case 且处于命令替换内 → 定位开口行核查
            if "case " in line and open_stack:
                scope_start = open_stack[-1]
                # 开口行须是「| while」形态（管道喂 while）；开口行自身或到 case
                # 行之间的行内均可承载该管道（while 头与 case 之间允许换行）
                scope = "\n".join(lines[scope_start : idx + 1])
                if re.search(r"\|\s*while\b", scope):
                    violations.append(
                        f"line {idx + 1}: case 处于管道喂 while 的命令替换内 "
                        f"(命令替换开口 line {scope_start + 1}): {line.strip()}"
                    )

        assert not violations, (
            "bash 3.2 解析炸弹（管道→while→case→命令替换）被检出，"
            "Linux CI 可过但 darwin bash 3.2.57 必炸；改用 flat while＋herestring/"
            "进程替代形态: " + "\n".join(violations)
        )

    def test_manifest_registration(self):
        """MANIFEST.sh 登记 trigger-release.sh"""
        manifest_path = REPO_ROOT / "webhook-scripts" / "MANIFEST.sh"
        content = manifest_path.read_text()
        assert "trigger-release.sh" in content, "MANIFEST.sh 应登记 trigger-release.sh"


def _create_stub_droid(tmp_path: Path) -> Path:
    """创建 stub droid 脚本，捕获 argv 并返回 JSON"""
    stub_path = tmp_path / "droid"
    stub_script = """#!/bin/bash
# Stub droid: 捕获调用信息到日志文件
CAPTURE_FILE="${DROID_CAPTURE_FILE:-/tmp/droid_capture.log}"

# 记录完整调用（含 [STUB_DROID] 标记供测试计数）
{
    echo "[STUB_DROID] === $(date) ==="
    echo "ARGV: $*"
    # 提取关键参数
    TAG=""
    METADATA=""
    for arg in "$@"; do
        case "$arg" in
            --tag) shift; TAG="$1" ;;
            *) ;;
        esac
    done
    echo "TAG: $TAG"
} >> "$CAPTURE_FILE"

# 返回 JSON（含 session_id）
cat <<EOF
{"type":"result","session_id":"test-session-$$","result":"ok"}
EOF
"""
    stub_path.write_text(stub_script)
    stub_path.chmod(0o755)
    return stub_path


def _create_bare_remote(tmp_path: Path, name: str) -> tuple[Path, Path]:
    """创建 bare remote + 可 clone 的仓（用于测试 git pull --ff-only）

    关键：CI runner 的 init.defaultBranch 可能不是 main（如 master），
    因此必须在 clone 之前就把 bare remote 的 HEAD 指向 main，
    并在首次 push 后显式设置 upstream tracking，确保 git pull --ff-only 可用。
    """
    import subprocess as sp

    # 创建 bare remote
    remote = tmp_path / f"{name}_remote.git"
    remote.mkdir()
    sp.run(["git", "init", "--bare", str(remote)], capture_output=True, check=True)
    # 在 clone 之前设置 bare remote HEAD 指向 main，不依赖宿主 init.defaultBranch
    sp.run(
        ["git", "symbolic-ref", "HEAD", "refs/heads/main"],
        cwd=remote,
        capture_output=True,
        check=True,
    )

    # 创建可 clone 的仓并设置 remote
    repo = tmp_path / name
    sp.run(["git", "clone", str(remote), str(repo)], capture_output=True, check=True)
    sp.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo,
        capture_output=True,
        check=True,
    )
    sp.run(["git", "config", "user.name", "Test User"], cwd=repo, capture_output=True, check=True)

    # 初始提交
    (repo / "README.md").write_text(f"# {name}\n")
    sp.run(["git", "add", "."], cwd=repo, capture_output=True, check=True)
    sp.run(["git", "commit", "-m", "initial"], cwd=repo, capture_output=True, check=True)
    # 确保本地分支名为 main（CI runner 的 defaultBranch 可能不是 main）
    sp.run(["git", "branch", "-M", "main"], cwd=repo, capture_output=True, check=True)
    sp.run(["git", "push", "origin", "main"], cwd=repo, capture_output=True, check=True)
    # 显式设置 upstream tracking，确保 git pull --ff-only 能找到正确的 tracking branch
    sp.run(
        ["git", "branch", "--set-upstream-to=origin/main", "main"],
        cwd=repo,
        capture_output=True,
        check=True,
    )

    return remote, repo


class TestCleanRepoFastForward:
    """VAL-MAC-014: 干净仓先 ff 拉取再派发"""

    @pytest.mark.pushrun_sensitive
    def test_clean_repo_pulls_before_dispatch(self, tmp_path):
        """干净仓执行 git pull --ff-only，HEAD 推进到 upstream tip"""
        env = _make_env(tmp_path)
        remote, repo = _create_bare_remote(tmp_path, "clean_repo")

        # 在 remote 添加一个提交（模拟 upstream 领先）
        import subprocess as sp

        tmp_clone = tmp_path / "tmp_clone"
        sp.run(["git", "clone", str(remote), str(tmp_clone)], capture_output=True, check=True)
        sp.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=tmp_clone,
            capture_output=True,
            check=True,
        )
        sp.run(
            ["git", "config", "user.name", "Test User"],
            cwd=tmp_clone,
            capture_output=True,
            check=True,
        )
        (tmp_clone / "new_file.txt").write_text("new content\n")
        sp.run(["git", "add", "."], cwd=tmp_clone, capture_output=True, check=True)
        sp.run(
            ["git", "commit", "-m", "upstream commit"],
            cwd=tmp_clone,
            capture_output=True,
            check=True,
        )
        # 确保本地分支名为 main（CI runner 的 defaultBranch 可能不是 main）
        sp.run(
            ["git", "branch", "-M", "main"],
            cwd=tmp_clone,
            capture_output=True,
            check=True,
        )
        sp.run(["git", "push", "origin", "main"], cwd=tmp_clone, capture_output=True, check=True)

        # 创建 stub droid
        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")

        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "clean", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        head_before = _get_head_sha(repo)

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0

        # 等待后台派发完成（ff 拉取 + droid 派发收尾标记）
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        _wait_for_log_marker(log_file, "=== 完成 clean ===")

        head_after = _get_head_sha(repo)
        assert head_before != head_after, "HEAD 应推进（git pull --ff-only 生效）"

        # 检查 stub droid 被调用
        assert _count_stub_droid_calls(Path(env["DROID_CAPTURE_FILE"])) >= 1


class TestErrorIsolationMultipleConsumers:
    """VAL-MAC-017: 单点失败错误隔离（多消费者）"""

    @pytest.mark.pushrun_sensitive
    def test_multiple_consumers_one_fails_others_succeed(self, tmp_path):
        """多消费者场景：一个仓失败，其他仓仍被派发"""
        env = _make_env(tmp_path)

        # 创建两个仓：一个正常，一个 repoPath 不存在
        remote1, repo1 = _create_bare_remote(tmp_path, "good_repo")
        bad_repo_path = tmp_path / "nonexistent_repo"  # 不创建

        # 创建 stub droid
        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")

        config_path = _create_repositories_yml(
            tmp_path,
            [
                {"repoKey": "good", "repoPath": str(repo1), "engineConsumer": True},
                {"repoKey": "bad", "repoPath": str(bad_repo_path), "engineConsumer": True},
            ],
        )
        env["REPO_CONFIG"] = str(config_path)

        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        locks_dir = Path(env["LOCKS_DIR"])

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0

        # 等待后台派发完成（bad 是末位消费者，其 cd 失败 ERROR 行保证 good 腿
        # 日志已先行落盘——cd 失败路径 continue，无完成标记，以 ERROR 行为锚）
        content = _wait_for_log_marker(log_file, "ERROR: cd")

        # 检查日志：应同时包含坏仓失败记录和好仓派发记录
        # 坏仓应被跳过
        assert "bad" in content and ("不存在" in content or "ERROR" in content or "跳过" in content)
        # 好仓应被派发
        assert "good" in content and "派发" in content

        # 检查 stub droid 被调用至少一次（好仓）
        assert _count_stub_droid_calls(Path(env["DROID_CAPTURE_FILE"])) >= 1

        # S3 语义域新增锁状态断言：cd 失败（派发前失败）→ good 计入 done、
        # bad 留重试集（不入 done_consumers）
        _wait_for_lock_state(locks_dir, done={"good"})
        lock_data = json.loads((locks_dir / "release-announce-v1.0.0.json").read_text())
        assert "good" in lock_data["done_consumers"], "成功消费者应计入 done_consumers"
        assert "bad" not in lock_data["done_consumers"], (
            "cd 失败（派发前失败）消费者应留在重试集，不入 done_consumers"
        )


class TestDroidCallShape:
    """VAL-MAC-018/019/020: droid 调用形状与 session_id 提取"""

    @pytest.mark.pushrun_sensitive
    def test_droid_called_with_correct_options(self, tmp_path):
        """droid exec 携带 --auto high --output-format json --tag release-gateway"""
        env = _make_env(tmp_path)
        remote, repo = _create_bare_remote(tmp_path, "test_repo")

        # 创建 stub droid
        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        capture_file = tmp_path / "droid_capture.log"
        env["DROID_CAPTURE_FILE"] = str(capture_file)

        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v2.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0

        # 等待后台派发完成（完成标记保证 droid 桩已执行、捕获文件已写）
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        _wait_for_log_marker(log_file, "=== 完成 test ===")

        # 检查 stub droid 捕获文件
        assert capture_file.exists(), "stub droid 应被调用"
        content = capture_file.read_text()

        # 验证关键选项
        assert "--auto high" in content, "应包含 --auto high"
        assert "--output-format json" in content, "应包含 --output-format json"
        assert "--tag" in content, "应包含 --tag"
        assert "release-gateway" in content, "tag 应含 release-gateway"
        assert "v2.0.0" in content, "指令文本应含公告 tag"

    @pytest.mark.pushrun_sensitive
    def test_metadata_contains_tag_sourceRepo_triggerSource(self, tmp_path):
        """metadata 含 tag/sourceRepo/triggerSource 三元组"""
        env = _make_env(tmp_path)
        remote, repo = _create_bare_remote(tmp_path, "test_repo")

        # 创建 stub droid
        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        capture_file = tmp_path / "droid_capture.log"
        env["DROID_CAPTURE_FILE"] = str(capture_file)

        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v3.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0

        # 等待后台派发完成（完成标记保证 droid 桩已执行、捕获文件已写）
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        _wait_for_log_marker(log_file, "=== 完成 test ===")

        # 检查 metadata JSON
        assert capture_file.exists()
        content = capture_file.read_text()

        # metadata 应含三元组
        assert '"tag"' in content or "tag" in content, "应含 tag 键"
        assert "v3.0.0" in content, "tag 值应为公告 tag"
        assert "sourceRepo" in content, "应含 sourceRepo"
        assert "hdot123/infraro-core" in content, "sourceRepo 应为公告 repo"
        assert "triggerSource" in content, "应含 triggerSource"
        assert "release-announce" in content, "triggerSource 应为 release-announce"

    @pytest.mark.pushrun_sensitive
    def test_session_id_extracted_to_log(self, tmp_path):
        """droid 桩返回的 session_id 被记录进日志"""
        env = _make_env(tmp_path)
        remote, repo = _create_bare_remote(tmp_path, "test_repo")

        # 创建 stub droid（返回固定 session_id）
        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")

        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v4.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

        assert result.returncode == 0

        # 等待后台派发完成（session_id 行在完成标记之前写入）
        _wait_for_log_marker(log_file, "=== 完成 test ===")

        # 检查日志含 session_id
        assert log_file.exists()
        session_ids = _extract_session_ids(log_file)
        assert len(session_ids) > 0, "日志应含 session_id"
        assert any("test-session-" in sid for sid in session_ids), (
            "session_id 应来自 stub droid 返回"
        )


class TestBackgroundDispatch:
    """VAL-MAC-034: hook 及时应答，派发后台化"""

    @pytest.mark.pushrun_sensitive
    def test_script_returns_immediately_dispatch_runs_in_background(self, tmp_path):
        """脚本立即返回，派发在后台执行"""
        env = _make_env(tmp_path)
        remote, repo = _create_bare_remote(tmp_path, "test_repo")

        # 创建慢速 stub droid（sleep 5s）
        stub_droid = _create_stub_droid(tmp_path)
        stub_script = """#!/bin/bash
sleep 5
echo '{"type":"result","session_id":"slow-session","result":"ok"}'
"""
        stub_droid.write_text(stub_script)
        stub_droid.chmod(0o755)

        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"

        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "test", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        start_time = time.time()

        result = subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v5.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

        elapsed = time.time() - start_time

        # 脚本应在 3 秒内返回（远小于 5s sleep）
        assert elapsed < 3, f"脚本应快速返回，实际耗时 {elapsed:.2f}s"
        assert result.returncode == 0

        # 检查日志：应记录后台派发启动
        if log_file.exists():
            content = log_file.read_text()
            assert "后台" in content or "background" in content.lower() or "PID" in content


class TestS3LockRetrySemantics:
    """T5 矩阵（S3 死因码 ⑮ lock_before_dispatch_skip_permanent 修法锁）

    每消费者完成记录（done_consumers）＋有界重试（attempts/MAX_DISPATCH_ATTEMPTS）
    ＋派发前失败三路（cd/脏/pull）入重试集、droid exec 非零只记状态不重试
    （防重复 bump PR）＋DROID_EXIT 逐轮重置＋零锁泄漏。
    用例名 t5_ 前缀（验收机判过滤锚）；等待一律 _wait_for_log_marker/
    _wait_for_lock_state 轮询，禁裸 sleep。
    """

    # 派发完成代理锚：后台子壳每轮消费者循环写「=== 完成 <key> ===」
    MARKER_DONE = "=== 完成 {} ==="

    def _run_trigger(self, env: dict) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                str(TRIGGER_SCRIPT),
                "v1.0.0",
                "https://example.com/release",
                "hdot123/infraro-core",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    # --- T5-1 派发前三路失败锁状态（cd / 脏树 / pull ff 失败 → 重试集）---

    def _setup_consumer(self, tmp_path: Path, repo_path: Path):
        env = _make_env(tmp_path)
        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "flaky", "repoPath": str(repo_path), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)
        return env

    def _t5_1_common_tail(self, env: dict, log_marker: str, locks_dir: Path):
        result = self._run_trigger(env)
        assert result.returncode == 0
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"
        _wait_for_log_marker(log_file, log_marker)
        _wait_for_lock_state(locks_dir, attempts_gte=1)
        lock_data = _read_lock(locks_dir, "v1.0.0")
        assert "flaky" not in lock_data["done_consumers"], (
            "派发前失败（cd/脏树/pull）消费者不入 done_consumers（进重试集）"
        )
        # 重试集非空（consumers - done_consumers）
        pending = set(lock_data["consumers"]) - set(lock_data["done_consumers"])
        assert pending == {"flaky"}, f"重试集应为 {{flaky}}，实际 {pending}"
        # T5-7 面：锁恒合法 JSON、无 tmp 残留
        assert len(list(locks_dir.glob("*.tmp*"))) == 0, "不应有 tmp 残留"

    @pytest.mark.pushrun_sensitive
    def test_t5_1_pre_dispatch_cd_failure_leaves_consumer_in_retry_set(self, tmp_path):
        """T5-1a：cd 失败（repoPath 不存在）→ 锁保留、消费者不入 done_consumers"""
        env = self._setup_consumer(tmp_path, tmp_path / "nonexistent_repo")
        self._t5_1_common_tail(env, "ERROR: cd", Path(env["LOCKS_DIR"]))

    @pytest.mark.pushrun_sensitive
    def test_t5_1_dirty_tree_failure_leaves_consumer_in_retry_set(self, tmp_path):
        """T5-1b：工作树脏 → 锁保留、消费者不入 done_consumers"""
        repo = _create_fixture_repo(tmp_path, "dirty_repo", dirty=True)
        env = self._setup_consumer(tmp_path, repo)
        self._t5_1_common_tail(env, "跳过 flaky", Path(env["LOCKS_DIR"]))

    @pytest.mark.pushrun_sensitive
    def test_t5_1_pull_ff_failure_leaves_consumer_in_retry_set(self, tmp_path):
        """T5-1c：git pull --ff-only 失败（本地分叉）→ 锁保留、消费者不入 done_consumers"""
        repo = _create_fixture_repo(tmp_path, "diverged_repo", diverged=True)
        env = self._setup_consumer(tmp_path, repo)
        self._t5_1_common_tail(env, "跳过 flaky", Path(env["LOCKS_DIR"]))

    # --- T5-2 droid exec 非零退出：只记状态不自动重试 ---

    @pytest.mark.pushrun_sensitive
    def test_t5_2_droid_nonzero_counts_done_no_redispatch_on_replay(self, tmp_path):
        """T5-2：droid exec 非零 → 计入 done_consumers、重放不重派（防重复 bump PR）"""
        env = _make_env(tmp_path)
        _, repo = _create_bare_remote(tmp_path, "victim_repo")

        stub_droid = tmp_path / "droid"
        stub_droid.write_text("#!/bin/bash\nexit 1\n")
        stub_droid.chmod(0o755)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"

        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "victim", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        result = self._run_trigger(env)
        assert result.returncode == 0

        content = _wait_for_log_marker(log_file, self.MARKER_DONE.format("victim"))
        assert "非零退出" in content
        _wait_for_lock_state(locks_dir, done={"victim"})
        lock_data = _read_lock(locks_dir, "v1.0.0")
        assert "victim" in lock_data["done_consumers"], (
            "droid exec 非零应计入 done_consumers（只记状态不自动重试）"
        )

        # 重放：幂等跳过、零重派
        done_markers_before = log_file.read_text().count(self.MARKER_DONE.format("victim"))
        result_replay = self._run_trigger(env)
        assert result_replay.returncode == 0
        content_replay = log_file.read_text()
        assert "幂等跳过" in content_replay
        assert content_replay.count(self.MARKER_DONE.format("victim")) == done_markers_before, (
            "droid 非零已入 done_consumers，重放不得重派（防重复 bump PR）"
        )
        assert len(list(locks_dir.glob("*.tmp*"))) == 0

    # --- T5-3 部分成功重放仅重试未完成 ---

    @pytest.mark.pushrun_sensitive
    def test_t5_3_partial_success_replay_retries_only_pending_consumers(self, tmp_path):
        """T5-3：good 成功 bad（cd 失败）留重试集 → 重放仅重派 bad，重放后全 done"""
        env = _make_env(tmp_path)
        _, good_repo = _create_bare_remote(tmp_path, "good_repo")
        # bad 用不存在路径（cd 失败 → 不入 done_consumers，进重试集）
        bad_repo_path = tmp_path / "nonexistent_repo"

        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")

        config_path = _create_repositories_yml(
            tmp_path,
            [
                {"repoKey": "good", "repoPath": str(good_repo), "engineConsumer": True},
                {"repoKey": "bad", "repoPath": str(bad_repo_path), "engineConsumer": True},
            ],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        # 第一跑：good done、bad 留重试集
        result1 = self._run_trigger(env)
        assert result1.returncode == 0
        _wait_for_log_marker(log_file, self.MARKER_DONE.format("good"))
        _wait_for_log_marker(log_file, "ERROR: cd")
        _wait_for_lock_state(locks_dir, done={"good"})
        lock_data = _read_lock(locks_dir, "v1.0.0")
        assert lock_data["done_consumers"] == ["good"]
        assert lock_data["attempts"] == 1
        droid_calls_after_first = _count_stub_droid_calls(Path(env["DROID_CAPTURE_FILE"]))
        assert droid_calls_after_first == 1, "第一跑应只派发 good"

        # 补建 bad 路径（治愈 cd 失败 → 重放可派发）
        bad_repo_path.mkdir()

        # 重放：仅重试未完成者（bad），good 不重派。
        # 「跳过 bad」为 run2 特有锚（run1 是 cd 失败 ERROR 行、无跳过行）：
        # bad 现为空目录非 git 仓，git diff-index 失败判脏树 → 仍留重试集（本轮语义正确）
        result2 = self._run_trigger(env)
        assert result2.returncode == 0
        _wait_for_log_marker(log_file, "跳过 bad")
        _wait_for_lock_state(locks_dir, attempts_gte=2)
        lock_data2 = _read_lock(locks_dir, "v1.0.0")
        assert lock_data2["done_consumers"] == ["good"], "good 不因重放重派"
        assert "bad" not in lock_data2["done_consumers"]
        assert (
            _count_stub_droid_calls(Path(env["DROID_CAPTURE_FILE"])) == droid_calls_after_first
        ), "重放只重试未完成者，good 不得重派"

        # 完全体重放（bad 也治好为真仓）→ 全部派发后 done 满员
        shutil.rmtree(bad_repo_path)
        _, bad_repo = _create_bare_remote(tmp_path, "nonexistent_repo")
        result3 = self._run_trigger(env)
        assert result3.returncode == 0
        _wait_for_log_marker(log_file, self.MARKER_DONE.format("bad"))
        _wait_for_lock_state(locks_dir, done={"good", "bad"}, attempts_gte=3)
        lock_data3 = _read_lock(locks_dir, "v1.0.0")
        assert set(lock_data3["done_consumers"]) == {"good", "bad"}, "重放后应全绿"
        assert (
            _count_stub_droid_calls(Path(env["DROID_CAPTURE_FILE"])) == droid_calls_after_first + 1
        ), "完全体重放只应新派发 bad 一次"

    # --- T5-4 attempts 超上限：保留锁＋WARN 告警＋不派发 ---

    @pytest.mark.pushrun_sensitive
    def test_t5_4_attempts_cap_keeps_lock_and_warns(self, tmp_path):
        """T5-4：attempts 打满上限后重放 → 不派发、锁保留、log WARN 告警行在场"""
        env = _make_env(tmp_path)
        # 路径不存在 → 恒进重试集（attempts 每跑 +1）
        env["REPO_CONFIG"] = str(
            _create_repositories_yml(
                tmp_path,
                [
                    {
                        "repoKey": "flaky",
                        "repoPath": str(tmp_path / "nonexistent_repo"),
                        "engineConsumer": True,
                    }
                ],
            )
        )

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        # 打满上限（默认 3）——逐轮以 attempts 递增为锚确保前跑状态落盘后再起下一跑
        for round_no in range(1, 4):
            result = self._run_trigger(env)
            assert result.returncode == 0
            _wait_for_log_marker(log_file, "ERROR: cd")
            _wait_for_lock_state(locks_dir, attempts_gte=round_no)
        lock_data = _read_lock(locks_dir, "v1.0.0")
        assert lock_data["attempts"] == 3

        # 超限重放：保留锁＋WARN 告警＋不派发（幂等/告警均主进程同步落盘）
        content_before = log_file.read_text()
        cd_errors_before = content_before.count("ERROR: cd")
        result_over = self._run_trigger(env)
        assert result_over.returncode == 0
        content_over = log_file.read_text()
        assert "WARN" in content_over and "MAX_DISPATCH_ATTEMPTS" in content_over, (
            "超限重放应有 WARN 告警行（含 MAX_DISPATCH_ATTEMPTS 字样）"
        )
        assert content_over.count("ERROR: cd") == cd_errors_before, "超限重放不得派发"
        # 锁保留且零改写（attempts 不再递增）
        lock_over = _read_lock(locks_dir, "v1.0.0")
        assert lock_over == lock_data, "超限路径应保留锁且零改写"
        assert len(list(locks_dir.glob("*.tmp*"))) == 0

    # --- T5-5 全部完成后重放幂等跳过、锁零改写 ---

    @pytest.mark.pushrun_sensitive
    def test_t5_5_all_done_replay_idempotent_skip_zero_lock_rewrite(self, tmp_path):
        """T5-5：全部消费者 ∈ done_consumers 后重放 → 幂等跳过且锁零改写"""
        env = _make_env(tmp_path)
        _, repo = _create_bare_remote(tmp_path, "solo_repo")

        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")

        config_path = _create_repositories_yml(
            tmp_path,
            [{"repoKey": "solo", "repoPath": str(repo), "engineConsumer": True}],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        # 首跑至全 done
        result1 = self._run_trigger(env)
        assert result1.returncode == 0
        _wait_for_log_marker(log_file, self.MARKER_DONE.format("solo"))
        _wait_for_lock_state(locks_dir, done={"solo"})

        lock_before = _read_lock(locks_dir, "v1.0.0")
        mtime_before = (locks_dir / "release-announce-v1.0.0.json").stat().st_mtime_ns
        droid_calls_before = _count_stub_droid_calls(Path(env["DROID_CAPTURE_FILE"]))
        assert lock_before["done_consumers"] == ["solo"]

        # 重放：幂等跳过、锁零改写、零重派
        result2 = self._run_trigger(env)
        assert result2.returncode == 0
        _wait_for_log_marker(log_file, "幂等跳过")
        lock_after = _read_lock(locks_dir, "v1.0.0")
        mtime_after = (locks_dir / "release-announce-v1.0.0.json").stat().st_mtime_ns
        assert lock_after == lock_before, "幂等跳过应锁零改写"
        assert mtime_after == mtime_before, "幂等跳过应零锁文件触碰"
        assert _count_stub_droid_calls(Path(env["DROID_CAPTURE_FILE"])) == droid_calls_before, (
            "全部完成后重放不得重派"
        )
        assert len(list(locks_dir.glob("*.tmp*"))) == 0

    # --- T5-6 DROID_EXIT 逐轮重置（首败后残留非零不误判后续消费者）---

    @pytest.mark.pushrun_sensitive
    def test_t5_6_droid_exit_reset_per_round(self, tmp_path):
        """T5-6：首消费者 stub 非零、后续消费者 stub 成功 → 后续成功者正常 done

        现网缺陷：`DROID_EXIT=${DROID_EXIT:-0}` 只兜底不清零，首个非零后残留
        值污染后续消费者的分支判断。修法=循环体开头显式 DROID_EXIT=0。
        """
        env = _make_env(tmp_path)
        _, first_repo = _create_bare_remote(tmp_path, "first_repo")
        _, second_repo = _create_bare_remote(tmp_path, "second_repo")

        # 每轮会话判定的桩：first 消费者（按消费者清单序为首位）非零退出，
        # second 成功返回带 session_id 的 JSON
        stub_droid = tmp_path / "droid"
        stub_droid.write_text(
            "#!/bin/bash\n"
            'case "$PWD" in\n'
            "  *first_repo*) exit 1 ;;\n"
            '  *) echo \'{"type":"result","session_id":"t5-6-session","result":"ok"}\' ;;\n'
            "esac\n"
        )
        stub_droid.chmod(0o755)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"

        config_path = _create_repositories_yml(
            tmp_path,
            [
                {"repoKey": "first", "repoPath": str(first_repo), "engineConsumer": True},
                {"repoKey": "second", "repoPath": str(second_repo), "engineConsumer": True},
            ],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        result = self._run_trigger(env)
        assert result.returncode == 0

        content = _wait_for_log_marker(log_file, self.MARKER_DONE.format("second"))
        # 首败非零 WARN 在场（droid 非零只记状态——first 计入 done）
        assert "非零退出" in content
        _wait_for_lock_state(locks_dir, done={"first", "second"})
        lock_data = _read_lock(locks_dir, "v1.0.0")
        assert set(lock_data["done_consumers"]) == {"first", "second"}, (
            "首败后残留非零不得误判后续成功消费者（DROID_EXIT 逐轮重置）"
        )
        # 后续成功者正常走完派发（末位完成标记在场即证）——T5-6 核心断言
        assert self.MARKER_DONE.format("second") in content
        # 非零 WARN 行只允许 first 一条：残留非零会让成功的 second 也被误判
        # 非零退出（变异负例③的判别锚——摘除逐轮重置后本计数变 2 必红）
        assert content.count("非零退出") == 1, (
            "成功消费者不得被首败残留的 DROID_EXIT 非零误判（非零 WARN 应仅 first 一条）"
        )

    # --- T5-7 零锁泄漏（跨失败/重试/超限路径锁恒合法 JSON、无 tmp 残留）---

    @pytest.mark.pushrun_sensitive
    def test_t5_7_zero_lock_leak_across_paths(self, tmp_path):
        """T5-7：全程 locks_dir 无 *.tmp* 残留、锁文件始终为合法 JSON（含失败/重试/超限）"""
        env = _make_env(tmp_path)
        _, repo = _create_bare_remote(tmp_path, "leak_repo")
        # cd 失败消费者（恒进重试集直至超限）
        bad_repo_path = tmp_path / "nonexistent_repo"

        _create_stub_droid(tmp_path)
        env["PATH"] = f"{tmp_path}:{os.environ.get('PATH', '')}"
        env["DROID_CAPTURE_FILE"] = str(tmp_path / "droid_capture.log")

        config_path = _create_repositories_yml(
            tmp_path,
            [
                {"repoKey": "leak", "repoPath": str(repo), "engineConsumer": True},
                {"repoKey": "bad", "repoPath": str(bad_repo_path), "engineConsumer": True},
            ],
        )
        env["REPO_CONFIG"] = str(config_path)

        locks_dir = Path(env["LOCKS_DIR"])
        log_file = Path(env["LOG_DIR"]) / "trigger-release.log"

        # 循环跑打满上限（每轮之间锁都必须是合法 JSON、零 tmp 残留）；
        # 以 attempts 递增为锚确保前跑状态落盘后再起下一跑（防后台子壳交叠）
        for round_no in range(1, 4):
            result = self._run_trigger(env)
            assert result.returncode == 0
            _wait_for_log_marker(log_file, "ERROR: cd")
            _wait_for_lock_state(locks_dir, attempts_gte=round_no)
            lock_data = _read_lock(locks_dir, "v1.0.0")
            assert isinstance(lock_data["done_consumers"], list)
            assert isinstance(lock_data["attempts"], int)
            assert len(list(locks_dir.glob("*.tmp*"))) == 0, f"第 {round_no} 轮不应有 tmp 残留"

        # 超限重放：锁保留合法、仍零 tmp 残留
        result_over = self._run_trigger(env)
        assert result_over.returncode == 0
        assert "MAX_DISPATCH_ATTEMPTS" in log_file.read_text()
        lock_over = _read_lock(locks_dir, "v1.0.0")
        assert lock_over["attempts"] == 3
        assert len(list(locks_dir.glob("*.tmp*"))) == 0, "超限路径不应有 tmp 残留"
        # bad 的 cd 失败 ERROR 行只出现 3 次（第 4 轮超限不派发）
        assert log_file.read_text().count("ERROR: cd") == 3
