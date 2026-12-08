r"""刀5-M2 M-PUB 退役特征化单（Issue #733，白名单恰一件）.

三块交付（纯测试账，零生产代码改动；publish_findings.py 双树只测不改）：
1. 退役面现状锁（刀5-M1 退役窗口落地面钉进用例）：双胞胎两脚本/对应已删
   测试面在 main 缺席；退役轮询契约常量全仓零命中（rg 排除 evidence/ 归档
   树与 .git）；docs/specs/modules.toml 双胞胎行缺席且 provenance 行在位
   （防误删锚）；防复活三源在位且跑绿；h1 两保留类 collect=8（6+2）。
2. 挂账⑦ round_cap_bypass_publish 封顶分支披露完备性实测验收（销账依据）：
   MAX_REVIEW_ROUNDS=3 封顶场景 findings 全量进 terminal summary 披露、
   零 inline 投放、贴 needs-human 标签、零静默抑制；未封顶对照组 inline
   正常投放。
3. 台账 cleared 形状锁：kick_rerun_missing_target status=cleared +
   evidence_anchor 含 droid-review.yml:228（刀5-M1 销账落地实态，PR #732）；
   contract_validation（M-DAR/刀4）仍 open 不动；六键 schema 完整。

写法纪律（C8）：现状锁优先源码结构/文本面（期望=实测，先现网跑通取证再
逐字钉进断言）；行为面用 fake main + stdout/退出码取证；变异验证（C7）用
shutil.copy 副本 + importlib 副本加载/合成树，副本实现必红。本文件自身
不得出现两个零命中扫描 needle 的连续字面量（自扫描卫生锁，防自指命中）。
"""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine"
sys.path.insert(0, str(ENGINE_DIR))

from droid_review.publish_findings import (  # noqa: E402
    MAX_REVIEW_ROUNDS,
    NEEDS_HUMAN_LABEL,
    count_round_markers,
    next_review_round,
)

pytestmark = pytest.mark.business_policy

# 自扫描卫生：两个零命中 needle 在本文件源码内永不以连续字面量出现
# （否则 C1 全仓 rg 扫描会被本测试文件自指命中）；join 构造防 ruff format
# 折叠隐式串接。
POLL_CONTRACT_NEEDLE = "_".join(["POLL", "CONTRACT", "PATH"])
POLLER_HARNESS_NEEDLE = "_".join(["poller", "harness"])

PUBLISHER_PATH = ENGINE_DIR / "droid_review" / "publish_findings.py"
PUBLISHER_SOURCE = PUBLISHER_PATH.read_text(encoding="utf-8")


# ── 共享断言器（现网取证钉死；真实根与变异根共用，C7 复用）──────────────

_RETIRED_PATHS = (
    "scripts/check_droid_review.sh",
    "src/infra_core/shell/check_droid_review.sh",
    f"tests/{POLLER_HARNESS_NEEDLE}.py",
    "tests/test_check_droid_review.py",
)

# pyproject.toml:92 注释行豁免（工单 C1 原文；唯一合法残留，逐字钉死）
_HARNESS_EXEMPT_FILES = {"./pyproject.toml"}
_HARNESS_EXEMPT_LINE = (
    "# F811: test files re-export shared pytest fixtures (e.g. "
    + POLLER_HARNESS_NEEDLE
    + ".fake_bin)"
)


def _rg_search(root: Path, pattern: str, extra_excludes: tuple[str, ...] = ()) -> str:
    """在 root 下跑 rg -n（排除 .git 与 evidence/ 归档树）；rg 不可用则跳过。

    返回 stdout 文本；退出码 1=零命中（合法），2=出错（环境缺 rg → skip，
    全量归 CI·QA 的既有纪律下本机搜索器缺失不伪造红）。
    """
    cmd = ["rg", "-n", pattern, ".", "--glob", "!.git/**", "--glob", "!evidence/**"]
    cmd.extend(f"--glob=!{g}" for g in extra_excludes)
    try:
        proc = subprocess.run(cmd, cwd=root, capture_output=True)
    except FileNotFoundError:
        pytest.skip("rg unavailable on this machine (full-gate owns CI)")
    assert proc.returncode in (0, 1), f"rg failed: {proc.stderr.decode(errors='replace')}"
    return proc.stdout.decode("utf-8", "replace")


def _assert_c1_absence_lock(root: Path) -> None:
    """[现状锁] C1 断言器：退役四路径缺席 + 两 needle 零命中/豁免 + modules.toml。"""
    # ① 四路径 not exists（REPO_ROOT 下）
    for rel in _RETIRED_PATHS:
        assert not (root / rel).exists(), f"退役面复活：{rel} 不得在位"
    # ② 退役轮询契约常量全仓零命中
    poll_hits = _rg_search(root, POLL_CONTRACT_NEEDLE)
    assert poll_hits == "", f"退役轮询契约常量残留命中：{poll_hits}"
    # ③ 轮询夹具 harness 活面零残留（pyproject:92 注释行逐字豁免）
    harness_out = _rg_search(root, POLLER_HARNESS_NEEDLE)
    harness_lines = [ln for ln in harness_out.splitlines() if ln]
    stray = {ln.split(":", 1)[0] for ln in harness_lines} - _HARNESS_EXEMPT_FILES
    assert not stray, f"轮询夹具活面残留（豁免集外）：{sorted(stray)}"
    for ln in harness_lines:
        if ln.split(":", 1)[0] in _HARNESS_EXEMPT_FILES:
            assert _HARNESS_EXEMPT_LINE in ln, f"豁免行文本漂移（须逐字注释行）：{ln}"
    # ④ modules.toml：双胞胎行缺席 + provenance 行在位（防误删锚）
    modules = (root / "docs" / "specs" / "modules.toml").read_text(encoding="utf-8")
    assert '"scripts/check_droid_review.sh"' not in modules
    assert '"src/infra_core/shell/check_droid_review.sh"' not in modules
    assert '    "scripts/check_droid_review_provenance.sh",' in modules


def _assert_c4_cap_anchor_set(mod: Any, source_text: str) -> None:
    """[现状锁] C4 断言器：封顶哨兵常量/函数锚/分支窗逐锚文本（真实与变异共用）。"""
    # 常量锚（:117-118，含哨兵注释行）
    assert mod.MAX_REVIEW_ROUNDS == 3
    assert mod.NEEDS_HUMAN_LABEL == "needs-human"
    assert (
        "# 每 PR 最多 3 轮 inline findings；第 4 轮起只发终态 summary 并打 needs-human"
        in source_text
    )
    # 函数锚（:1026/:1031/:1233）
    assert callable(mod.count_round_markers)
    assert callable(mod.next_review_round)
    assert callable(mod.post_terminal_summary)
    assert "def count_round_markers(bodies: list[str]) -> int:" in source_text
    assert "def next_review_round(rounds: list[int]) -> int:" in source_text
    assert "def post_terminal_summary(" in source_text
    # docstring 终态语义（:1241）
    assert "no inline comments accompany it" in (mod.post_terminal_summary.__doc__ or "")
    # round_capped 分支窗（:1600-1608）：判定→skip inline→terminal summary→标签→else inline
    cond = "round_capped = round_number > MAX_REVIEW_ROUNDS"
    assert cond in source_text
    branch_idx = source_text.index("if round_capped:", source_text.index(cond))
    else_idx = source_text.index("\n    else:", branch_idx)
    window = source_text[branch_idx:else_idx]
    for needle in (
        '"skipping inline comments and posting terminal summary..."',
        "post_terminal_summary(",
        "unique, args.pr_number, args.repository, round_number, suppressed=suppress_findings",
        "add_needs_human_label(args.pr_number, args.repository)",
    ):
        assert needle in window, f"封顶分支窗锚漂移：{needle!r}"
    assert "# Post inline comments (batch of 50 max per GitHub API limit)" in source_text


def _assert_ledger_cleared_shape(payload: dict) -> None:
    """[现状锁] C6 断言器：六键 schema + kick 条目 cleared 形状 + 另一条不动。"""
    entries = payload["entries"]
    assert payload.get("version") == 1
    by_fp = {e["fingerprint"]: e for e in entries}
    six_keys = {
        "fingerprint",
        "owning_module",
        "evidence_anchor",
        "cleanup_knife",
        "status",
        "first_seen",
    }
    for e in entries:
        assert set(e) == six_keys, f"台账六键 schema 破损：{sorted(e)}"
        assert e["status"] in {"open", "cleared", "waived"}, f"status 词表外：{e['status']}"
    kick = by_fp["kick_rerun_missing_target"]
    assert kick["status"] == "cleared"
    assert "droid-review.yml:228" in kick["evidence_anchor"]
    assert kick["owning_module"] == "M-PUB"
    assert kick["cleanup_knife"] == "刀5"
    assert "PR #732" in kick["evidence_anchor"]  # 刀5-M1 销账回执锚
    other = by_fp["contract_validation"]
    assert other["status"] == "open"  # M-DAR/刀4 仍 open，本批不动
    assert other["owning_module"] == "M-DAR"
    assert other["cleanup_knife"] == "刀4"


# ── C5 行为夹具（fake main；沿 baseline/disclosure 夹具形态，零改既有文件）──


def _load_publisher_module(name: str, source_dir: Path) -> Any:
    """importlib 副本加载（C8 纪律）：source_dir 需含 droid_review/publish_findings.py。"""
    copy_path = source_dir / "droid_review" / "publish_findings.py"
    spec = importlib.util.spec_from_file_location(name, copy_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _write_findings_fixture(tmp_path: Path, findings: list[dict]) -> None:
    (tmp_path / "findings-shard-0.json").write_text(
        json.dumps({"shard_id": 0, "findings": findings}), encoding="utf-8"
    )


def _run_publish_main(
    mod: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: Any,
    rounds: list[int],
) -> tuple[int, str, str]:
    """跑指定模块的 main()（fake main 形态），返回 (退出码, stdout, gh 评论体)。

    读侧 dedup/轮次状态按需合成置空（既有 fake_run 夹具同源纪律）；写侧取证：
    inline/summary/terminal/标签统一走 gh api POST，由 subprocess.run mock 的
    input 载荷捕获（POST 评论体不上 stdout）——评论体 + stdout 文本 + 退出码
    三面取证，零网络。
    """
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "publish_findings.py",
            "--pattern",
            "findings-shard-0.json",
            "--pr-number",
            "4242",
            "--repository",
            "o/r",
            "--commit-id",
            "c" * 40,
        ],
    )
    monkeypatch.setattr(
        mod, "scan_round_markers", lambda pr, repo: (rounds, max(rounds) if rounds else 0)
    )
    monkeypatch.setattr(mod, "resolve_stale_bot_threads", lambda *a, **k: None)
    monkeypatch.setattr(mod, "find_existing_inline_comments", lambda pr, repo: set())
    monkeypatch.setattr(mod, "find_existing_summary_comment", lambda pr, repo, round_number=1: None)
    captured: dict[str, str] = {}

    def fake_run(cmd, **kwargs):
        payload = kwargs.get("input")
        if payload and "--method" in cmd and "POST" in cmd:
            try:
                captured["body"] = json.loads(payload.decode("utf-8"))["body"]
            except (ValueError, KeyError):
                pass
        return MagicMock(stdout=b"")

    with patch("subprocess.run", side_effect=fake_run):
        with pytest.raises(SystemExit) as exc:
            mod.main()
    return exc.value.code, capsys.readouterr().out, captured.get("body", "")


def _finding(sev: str, file: str, line: int, message: str) -> dict:
    return {"severity": sev, "file": file, "line": line, "message": message}


def _assert_capped_disclosure_invariants(out: str, body: str, findings: list[dict]) -> None:
    """[行为] C5 断言器（封顶四不变量；真实与变异共用，C7 复用）。

    取证面：out=main stdout+stats（轮次/跳 inline/标签触发）；body=gh api POST
    捕获的 terminal summary 评论体（全量披露本体）。四不变量：
    ① 零 inline 投放；② terminal summary 生成且 findings 全量披露（计数与
    逐条一致、round marker 携带维持轮次单调）；③ needs-human 标签触发；
    ④ 零静默抑制（无 findings 被丢弃/吞没——全量入 post_terminal_summary 实参）。
    """
    assert "Round cap reached (round 4 > 3)" in out
    assert "skipping inline comments and posting terminal summary..." in out
    # ① inline 分支不执行（投放与 dedup 跳过都不出现）
    assert "Posting inline comments..." not in out
    assert "Inline comment posted" not in out
    assert "⊘ Skipped (already exists)" not in out
    # ② terminal summary 生成 + 全量逐条披露 + 计数一致（body=评论体捕获）
    assert "✓ Terminal summary posted (round cap 3 reached)" in out
    assert body != "", "terminal summary 评论体未被捕获（gh POST 路径未触发）"
    assert "<!-- droid-review-summary -->" in body
    assert "<!-- droid-review-round-4 -->" in body  # 轮次单调 marker
    assert "Round Cap Reached" in body
    assert f"**Total findings (this round)**: {len(findings)}" in body
    assert "**Blocking (P0/P1)**: 2" in body
    for f in findings:
        frag = f"- **{f['severity']}** `{f['file']}:{f['line']}`: {f['message']}"
        assert frag in body, f"封顶披露缺条目：{frag}"
    # ③ 标签附加路径触发（stdout + gh 标签载荷两证）
    assert "Attaching needs-human label..." in out
    assert "✓ Label attached: needs-human" in out
    # ④ 零静默抑制：suppressed 披露段缺席 + stats 全量口径
    assert "adjudicated-suppressed" not in body
    assert "[suppressed" not in body
    stats = json.loads(out[out.rindex("\n{") :])
    assert stats["round_capped"] is True
    assert stats["review_round"] == 4
    assert stats["total_findings"] == len(findings)
    assert stats["adjudicated_suppressed"]["count"] == 0
    assert stats["blocking_findings"]["count"] == 2


# ── C1 退役面缺席锁 [现状锁] ────────────────────────────────────────────


class TestMpubRetiredSurfaceAbsent:
    """刀5-M1 退役窗口落地面现状锁：退役面在 main 缺席（not exists / 零命中）。"""

    def test_retired_twin_scripts_absent_from_repo_root(self):
        assert not (REPO_ROOT / _RETIRED_PATHS[0]).exists()
        assert not (REPO_ROOT / _RETIRED_PATHS[1]).exists()

    def test_retired_test_surface_absent_from_repo_root(self):
        assert not (REPO_ROOT / f"tests/{POLLER_HARNESS_NEEDLE}.py").exists()
        assert not (REPO_ROOT / _RETIRED_PATHS[3]).exists()

    def test_poll_contract_path_zero_hits_repo_wide(self):
        out = _rg_search(REPO_ROOT, POLL_CONTRACT_NEEDLE)
        assert out == "", f"退役轮询契约常量残留命中：{out}"

    def test_poller_fixture_live_surface_zero_residual(self):
        out = _rg_search(REPO_ROOT, POLLER_HARNESS_NEEDLE)
        lines = [ln for ln in out.splitlines() if ln]
        stray = {ln.split(":", 1)[0] for ln in lines} - _HARNESS_EXEMPT_FILES
        assert not stray, f"活面残留（豁免集外）：{sorted(stray)}"
        for ln in lines:
            if ln.split(":", 1)[0] in _HARNESS_EXEMPT_FILES:
                assert _HARNESS_EXEMPT_LINE in ln

    def test_modules_toml_twin_rows_absent_provenance_row_anchored(self):
        modules = (REPO_ROOT / "docs" / "specs" / "modules.toml").read_text(encoding="utf-8")
        assert '"scripts/check_droid_review.sh"' not in modules
        assert '"src/infra_core/shell/check_droid_review.sh"' not in modules
        assert '    "scripts/check_droid_review_provenance.sh",' in modules

    def test_full_absence_lock_green_on_live_repo(self):
        """整链断言器在真实仓根跑绿（现状锁承接实证；C7 变异根共用同一断言器）。"""
        _assert_c1_absence_lock(REPO_ROOT)


# ── C2 防复活锁三源在位 [现状锁] ────────────────────────────────────────


class TestAntiRevivalThreeSourceAnchors:
    """防复活锁自身不被移除：三源源码存在 + 对应缺席断言文本在位 + 跑绿。"""

    def test_source1_dag_contract_ci_ok_absence_in_place(self):
        src = (REPO_ROOT / "tests" / "test_merge_dependency_dag_contract.py").read_text(
            encoding="utf-8"
        )
        assert "def test_ci_ok_does_not_poll_droid_review(self) -> None:" in src
        assert "ci-ok 不再轮询 droid-review（廉价门先绿再审；Droid 由 workflow_run 触发）" in src
        assert 'assert "check_droid_review.sh" not in script' in src

    def test_source2_ci_structure_constant_and_absence_in_place(self):
        src = (REPO_ROOT / "tests" / "test_ci_structure_contract.py").read_text(encoding="utf-8")
        assert 'DROID_REVIEW_STEP_SCRIPT = "scripts/check_droid_review.sh"' in src
        assert "assert DROID_REVIEW_STEP_SCRIPT not in script_blob" in src
        assert "ci-ok 不得调用 check_droid_review.sh（Droid 由 workflow_run 在廉价门后触发）" in src

    def test_source3_livetruth_t1_04_probe_in_place(self):
        src = (REPO_ROOT / "scripts" / "livetruth_probes.py").read_text(encoding="utf-8")
        assert "def t1_04_ci_ok_poll_contract() -> ProbeResult:" in src
        assert '"check_droid_review.sh" not in ci_raw' in src
        assert 'matrix="#14（调度面）"' in src

    def test_anti_revival_three_sources_run_green(self):
        """三源跑绿＝防复活锁承接实证（G3 判据同源）。"""
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/test_merge_dependency_dag_contract.py::TestMergeDependencyDag::test_ci_ok_does_not_poll_droid_review",
                "tests/test_ci_structure_contract.py",
                "tests/test_livetruth_probes_contract.py",
                "-q",
                "--no-header",
                "-p",
                "no:cacheprovider",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr


# ── C3 h1 两保留类在位 [现状锁] ─────────────────────────────────────────


class TestH1SurvivorClassesInPlace:
    """h1 两保留类（TestAggregateAlwaysCheck 6 + TestCiOkDecoupledFromDroidPoller 2）。"""

    def test_h1_survivor_exactly_two_classes(self):
        src = (REPO_ROOT / "tests" / "test_h1_alwayscheck_earlyexit.py").read_text(encoding="utf-8")
        class_names = [
            ln.split("class ", 1)[1].split("(")[0].split(":")[0].strip()
            for ln in src.splitlines()
            if ln.lstrip().startswith("class ")
        ]
        assert class_names == ["TestAggregateAlwaysCheck", "TestCiOkDecoupledFromDroidPoller"]
        for removed in (
            "TestPollingBudgetConstant",
            "TestEarlyExitUpstreamFailure",
            "TestStaleHeadEarlyExit",
            "TestHeadDriftGuardC4",
            "TestWorkflowRunProbeVerdicts",
        ):
            assert removed not in src, f"五削减类残留：{removed}"

    def test_h1_survivor_collect_count_is_8(self):
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/test_h1_alwayscheck_earlyexit.py",
                "--collect-only",
                "-q",
                "--no-header",
                "-p",
                "no:cacheprovider",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        m = re.search(r"(\d+) tests? collected in", proc.stdout)
        assert m is not None, proc.stdout + proc.stderr
        assert m.group(1) == "8", f"h1 collect 计数漂移（M1 勘误 v2 口径=8）：{proc.stdout}"


# ── C4 挂账⑦ 锚与哨兵结构锁 [现状锁] ───────────────────────────────────


class TestCapAnchorStructureLock:
    """publish_findings.py（引擎权威树）封顶哨兵逐锚在位（挂账⑦ 销账依据）。"""

    def test_cap_constant_anchors_in_place(self):
        assert MAX_REVIEW_ROUNDS == 3
        assert NEEDS_HUMAN_LABEL == "needs-human"
        assert (
            "# 每 PR 最多 3 轮 inline findings；第 4 轮起只发终态 summary 并打 needs-human"
            in PUBLISHER_SOURCE
        )
        assert "MAX_REVIEW_ROUNDS = 3" in PUBLISHER_SOURCE
        assert 'NEEDS_HUMAN_LABEL = "needs-human"' in PUBLISHER_SOURCE

    def test_cap_function_anchors_in_place(self):
        assert "def count_round_markers(bodies: list[str]) -> int:" in PUBLISHER_SOURCE
        assert "def next_review_round(rounds: list[int]) -> int:" in PUBLISHER_SOURCE
        assert "def post_terminal_summary(" in PUBLISHER_SOURCE
        assert "no inline comments accompany it" in PUBLISHER_SOURCE

    def test_cap_branch_window_anchors_in_place(self):
        """round_capped 分支窗 :1600-1608 逐锚（判定/跳 inline/terminal/标签/else inline）。"""
        _assert_c4_cap_anchor_set(sys.modules["droid_review.publish_findings"], PUBLISHER_SOURCE)

    def test_cap_helpers_behavior_round_trip(self):
        """哨兵函数行为面小回环（marker 正则逐字锚 + 首轮/递增语义）。"""
        assert count_round_markers([]) == 0
        assert count_round_markers(["<!-- droid-review-round-2 -->"]) == 1
        assert next_review_round([]) == 1
        assert next_review_round([1, 2, 3]) == 4


# ── C5 封顶分支披露完备性实测 [行为] ────────────────────────────────────


class TestCappedBranchDisclosureCompleteness:
    """挂账⑦ 行为级实测：封顶场景全量披露、零 inline、贴标签、零静默抑制。"""

    def test_capped_round_publishes_full_terminal_disclosure_no_inline(
        self, tmp_path, monkeypatch, capsys
    ):
        findings = [
            _finding("P1", "src/demo/a.py", 10, "blocking defect one"),
            _finding("P2", "src/demo/b.py", 20, "advisory defect two"),
            _finding("P1", "src/demo/c.py", 30, "blocking defect three"),
        ]
        _write_findings_fixture(tmp_path, findings)
        mod = sys.modules["droid_review.publish_findings"]
        code, out, body = _run_publish_main(mod, tmp_path, monkeypatch, capsys, rounds=[1, 2, 3])
        assert code == 3  # blocking 全量入门禁统计（T1 gate_blocking）
        _assert_capped_disclosure_invariants(out, body, findings)

    def test_uncapped_round_posts_inline_control_group(self, tmp_path, monkeypatch, capsys):
        """对照组：round_number ≤ cap（第 3 轮）inline 正常投放、terminal 缺席。"""
        findings = [_finding("P1", "src/demo/a.py", 10, "blocking defect one")]
        _write_findings_fixture(tmp_path, findings)
        mod = sys.modules["droid_review.publish_findings"]
        code, out, body = _run_publish_main(mod, tmp_path, monkeypatch, capsys, rounds=[1, 2])
        assert code == 3
        assert "Posting inline comments..." in out
        assert "Inline comment posted" in out
        assert "Round cap reached" not in out
        assert "✓ Terminal summary posted" not in out
        assert "Attaching needs-human label..." not in out
        assert "Round Cap Reached" not in body
        assert "<!-- droid-review-summary -->" in body  # 对照组普通 summary 照常
        stats = json.loads(out[out.rindex("\n{") :])
        assert stats["round_capped"] is False
        assert stats["review_round"] == 3


# ── C6 台账 cleared 形状锁 [现状锁] ────────────────────────────────────


class TestLedgerClearedShapeLock:
    """kick_rerun_missing_target 刀5-M1 销账落地实态锁（台账只读断言）。"""

    def test_ledger_kick_entry_cleared_shape(self):
        payload = json.loads(
            (REPO_ROOT / "scripts" / "droid_review" / "cross_module_findings.json").read_text(
                encoding="utf-8"
            )
        )
        _assert_ledger_cleared_shape(payload)

    def test_ledger_contract_validation_entry_untouched_open(self):
        payload = json.loads(
            (REPO_ROOT / "scripts" / "droid_review" / "cross_module_findings.json").read_text(
                encoding="utf-8"
            )
        )
        by_fp = {e["fingerprint"]: e for e in payload["entries"]}
        other = by_fp["contract_validation"]
        assert other["status"] == "open"
        assert other["owning_module"] == "M-DAR"
        assert other["cleanup_knife"] == "刀4"
        assert other["first_seen"] == "2026-09-18"


# ── C7 变异验证 [变异验证] ─────────────────────────────────────────────


class TestMutationVerification:
    """对现状锁/行为锁做负向注入：副本/合成场景喂同一断言器必红。"""

    def test_mutation_cap_constant_text_change_breaks_anchor_lock(self, tmp_path):
        """MAX_REVIEW_ROUNDS 文本篡改（3→5）→ C4 锚断言红（副本加载同一断言器）。"""
        src = PUBLISHER_SOURCE
        assert "MAX_REVIEW_ROUNDS = 3" in src
        mutated = src.replace("MAX_REVIEW_ROUNDS = 3", "MAX_REVIEW_ROUNDS = 5", 1)
        mutant_dir = tmp_path / "droid_review"
        mutant_dir.mkdir()
        mutant_file = mutant_dir / "publish_findings.py"
        shutil.copy(PUBLISHER_PATH, mutant_file)  # 副本（C8 纪律）
        mutant_file.write_text(mutated, encoding="utf-8")  # 变异注入
        mutant = _load_publisher_module("mpub_mutant_cap_constant", tmp_path)
        assert mutant.MAX_REVIEW_ROUNDS == 5
        with pytest.raises(AssertionError):
            _assert_c4_cap_anchor_set(mutant, mutated)

    def test_mutation_cap_condition_inversion_breaks_capped_disclosure(
        self, tmp_path, monkeypatch, capsys
    ):
        """封顶分支条件反转（cap+99）→ 封顶场景走 inline 分支 → 行为断言红。"""
        cond = "round_capped = round_number > MAX_REVIEW_ROUNDS"
        assert cond in PUBLISHER_SOURCE
        mutated = PUBLISHER_SOURCE.replace(cond, cond + " + 99", 1)
        mutant_dir = tmp_path / "droid_review"
        mutant_dir.mkdir()
        mutant_file = mutant_dir / "publish_findings.py"
        shutil.copy(PUBLISHER_PATH, mutant_file)  # 副本（C8 纪律）
        mutant_file.write_text(mutated, encoding="utf-8")  # 变异注入
        mutant = _load_publisher_module("mpub_mutant_cap_inverted", tmp_path)
        findings = [
            _finding("P1", "src/demo/a.py", 10, "blocking defect one"),
            _finding("P2", "src/demo/b.py", 20, "advisory defect two"),
            _finding("P1", "src/demo/c.py", 30, "blocking defect three"),
        ]
        _write_findings_fixture(tmp_path, findings)
        code, out, body = _run_publish_main(mutant, tmp_path, monkeypatch, capsys, rounds=[1, 2, 3])
        stats = json.loads(out[out.rindex("\n{") :])
        assert stats["round_capped"] is False  # 副本实现：封顶语义被反转
        with pytest.raises(AssertionError):
            _assert_capped_disclosure_invariants(out, body, findings)

    def test_mutation_twin_revival_breaks_absence_lock(self, tmp_path):
        """双胞胎路径人为复活 → C1 缺席断言红（合成树喂同一断言器）。"""
        revived = tmp_path / "scripts" / "check_droid_review.sh"
        revived.parent.mkdir(parents=True)
        revived.write_text("#!/bin/sh\n# revived twin\n", encoding="utf-8")
        with pytest.raises(AssertionError):
            _assert_c1_absence_lock(tmp_path)

    def test_mutation_ledger_status_flip_breaks_cleared_shape(self, tmp_path):
        """台账 status 回改 open → C6 形状锁红（合成副本喂同一断言器）。"""
        payload = json.loads(
            (REPO_ROOT / "scripts" / "droid_review" / "cross_module_findings.json").read_text(
                encoding="utf-8"
            )
        )
        for e in payload["entries"]:
            if e["fingerprint"] == "kick_rerun_missing_target":
                e["status"] = "open"
        with pytest.raises(AssertionError):
            _assert_ledger_cleared_shape(payload)


# ── 自证：本文件自扫描卫生锁（零命中 needle 不自指命中）──────────────────


class TestSelfScanHygiene:
    """本文件源码不得出现两个零命中 needle 的连续字面量（防 C1 扫描自指命中）。"""

    def test_self_scan_no_retired_needles_in_own_source(self):
        src = Path(__file__).read_text(encoding="utf-8")
        assert POLL_CONTRACT_NEEDLE not in src
        assert POLLER_HARNESS_NEEDLE not in src
