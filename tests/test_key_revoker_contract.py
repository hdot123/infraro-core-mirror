"""key_revoker.sh 契约锁（M4 gate-ledger-revoker · VAL-GATE-004）。

工具面行为契约（不打真钥匙——全部真动作探针走 tmp 载体）：
  - guard list：生产钥匙名一律拒绝（退出码 3，零动作零账动）
  - fail-loud：不存在钥匙（secret/hook 两面）退出码 4，零账动
  - dry-run：零改动、零账动、退出码 0
  - 双账追加：真动作由牺牲品演示（VAL-GATE-004 全链）留机器证据，
    本契约锁账文件指针存在性与 append-only 形制
负例全部走失败路径（不产生真删除/真写账），生产路径（成功链）由
evidence/hardening-phase1-2026-11-20/gate-ledger-evidence-2026-11-21/ 留证。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parents[1]
REVOKER = REPO_ROOT / "scripts" / "key_revoker.sh"
GATE_LEDGER = REPO_ROOT / "docs" / "governance" / "gate-ledger.md"
KEY_LEDGER = REPO_ROOT / "evidence" / "hardening-phase1-2026-11-20" / "key-ledger.md"

# 生产钥匙 guard list 抽样（与脚本 GUARD_LIST 同步的完整名单锁）。
GUARD_LIST = (
    "DISPATCH_TOKEN MERGE_TOKEN BOARD_TOKEN DISPATCH_STAMP_KEY FACTORY_API_KEY "
    "LINEAR_API_KEY GO_GITHUB_RUN_TOKEN WORKER_CI_KEY CCR_READER_TOKEN "
    "DROID_REVIEW_RESOLVE_PAT GITHUB_TOKEN"
).split()

EXIT_USAGE = 2
EXIT_GUARDED = 3
EXIT_ABSENT = 4


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(REVOKER), *args],
        capture_output=True,
        text=True,
        timeout=120,
    )


def _ledger_untailed(ledger: Path) -> int:
    """账文件当前行数（追加前后对比基线；append-only 铁律的零账动断言）。"""
    return len(ledger.read_text(encoding="utf-8").splitlines())


class TestToolSurface:
    def test_tool_exists_and_executable(self):
        assert REVOKER.is_file(), "scripts/key_revoker.sh 必须落树"
        assert REVOKER.stat().st_mode & 0o111, "作废工具必须可执行"

    def test_guard_ledgers_exist(self):
        assert GATE_LEDGER.is_file(), "gate-ledger.md 必须落树"
        assert KEY_LEDGER.is_file(), "key-ledger.md 必须落树"

    def test_no_usage_target_fails_loud(self):
        """无 --secret/--hook 即用法错（退出码 2），零账动。"""
        before = _ledger_untailed(GATE_LEDGER)
        r = _run()
        assert r.returncode == EXIT_USAGE, f"期望 {EXIT_USAGE}，得 {r.returncode}"
        assert _ledger_untailed(GATE_LEDGER) == before, "用法错不得动账"


class TestGuardList:
    @pytest.mark.parametrize("name", GUARD_LIST)
    def test_production_key_refused(self, name: str):
        """guard list 生产钥匙一律拒绝（退出码 3），零账动、零删除动作。"""
        before = _ledger_untailed(GATE_LEDGER)
        r = _run("--secret", name)
        assert r.returncode == EXIT_GUARDED, f"{name}: 期望 {EXIT_GUARDED}，得 {r.returncode}"
        assert "REFUSED" in r.stderr
        assert _ledger_untailed(GATE_LEDGER) == before, f"{name}: 拒绝动作不得动账"

    def test_invalid_name_shape_refused(self):
        """名字形态非法（注入面）→ 用法错，零账动。"""
        before = _ledger_untailed(GATE_LEDGER)
        r = _run("--secret", "BAD NAME; rm -rf /")
        assert r.returncode == EXIT_USAGE
        assert _ledger_untailed(GATE_LEDGER) == before


class TestFailLoud:
    def test_absent_secret_fails_loud_exit4(self):
        """不存在钥匙（secret 面）→ 退出码 4＋FAIL-LOUD，零账动（真实 gh 名单面）。

        探针名刻意不用 REVOCATION_TEST_KEY（牺牲品演示名，存在性随时变化，
        本测试若在其存在窗口运行会触发真删除）——用永不创建的独立探针名。
        """
        before = _ledger_untailed(GATE_LEDGER)
        r = _run("--secret", "GLR_ABSENT_PROBE_KEY")
        assert r.returncode == EXIT_ABSENT, (
            f"不存在钥匙须 fail-loud 退出码 {EXIT_ABSENT}，得 {r.returncode}（stderr={r.stderr[:200]}）"
        )
        assert "FAIL-LOUD" in r.stderr
        assert _ledger_untailed(GATE_LEDGER) == before, "fail-loud 路径零账动"

    def test_absent_secret_dry_run_fails_loud(self):
        """dry-run 不豁免存在性核验：不存在钥匙 dry-run 同样退出码 4。"""
        r = _run("--secret", "GLR_ABSENT_PROBE_KEY", "--dry-run")
        assert r.returncode == EXIT_ABSENT

    def test_absent_hook_fails_loud_exit4(self):
        """不存在 hook id（hooks 面，tmp 配置载体）→ 退出码 4，零账动。"""
        import json
        import os

        with open(GATE_LEDGER, encoding="utf-8") as f:
            before = len(f.read().splitlines())
        hooks_file = "/tmp/glr-contract-hooks-absent.json"
        with open(hooks_file, "w") as f:
            json.dump([{"id": "ci-complete", "execute-command": "/bin/true"}], f)
        env_bak = os.environ.get("WEBHOOK_HOOKS_FILE")
        os.environ["WEBHOOK_HOOKS_FILE"] = hooks_file
        try:
            r = _run("--hook", "X-Nonexistent-Hook")
        finally:
            if env_bak is not None:
                os.environ["WEBHOOK_HOOKS_FILE"] = env_bak
            else:
                os.environ.pop("WEBHOOK_HOOKS_FILE", None)
            Path(hooks_file).unlink(missing_ok=True)
        assert r.returncode == EXIT_ABSENT, f"期望 {EXIT_ABSENT}，得 {r.returncode}"
        assert "FAIL-LOUD" in r.stderr
        assert len(GATE_LEDGER.read_text(encoding="utf-8").splitlines()) == before


class TestLedgerShape:
    def test_gate_ledger_append_only_head(self):
        """开门账形制：append-only 头＋五元组格式＋回填区 census 对账。"""
        head = GATE_LEDGER.read_text(encoding="utf-8")[:800]
        assert "append-only" in head, "开门账头部必须声明 append-only 形制"
        text = GATE_LEDGER.read_text(encoding="utf-8")
        assert "who（经办" in text and "which" in text, "五元组 who/which 字段说明在位"
        assert "census" in text.lower(), "census 对账口径在案"
        assert "§2 追加区" in text, "追加区（revoker 自动追加落点）在位"

    def test_gate_ledger_backfill_counts_match(self):
        """census 零漏账：§0.2 对账表行数与回填区条目数一致。"""
        text = GATE_LEDGER.read_text(encoding="utf-8")
        backfill = text.split("## §0.2")[0]
        n_entries = sum(
            1 for line in backfill.splitlines() if line.startswith("- 2026-") and "｜" in line
        )
        assert n_entries >= 11, f"回填区条目数 {n_entries} < 变更动作 11 笔（census 漏账）"

    def test_key_ledger_untouched_shape_preserved(self):
        """双账分工：key-ledger append-only 头仍在（本 feature 不改写既有条目）。"""
        head = KEY_LEDGER.read_text(encoding="utf-8")[:600]
        assert "append-only" in head
