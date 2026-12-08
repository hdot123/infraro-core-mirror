"""Contract tests for scripts/check_doc_lane.py (doc-lane adjudicator, gate-1 ruling 2026-11-20).

白名单（闸1 Q1+Q2 合成口径）：根目录 *.md ＋ docs/**/*.md ＋ evidence/**/*.md，
其余一律出局。判定只看 diff 文件清单；混入白名单外任一文件 / diff 为空 /
清单取不到 / 重命名跨界（任一端出白名单）→ fail-closed 回 full。
"""

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.security, pytest.mark.business_policy]

from tests.script_module_helpers import load_script_module

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "check_doc_lane.py"


def _load():
    return load_script_module(SCRIPT_PATH, "check_doc_lane_adjudicator")


# ── 脚本存在性 / 可解析性（guard 契约惯例）──


def test_script_exists():
    """check_doc_lane.py must exist in scripts/."""
    assert SCRIPT_PATH.exists(), f"Script not found: {SCRIPT_PATH}"


def test_script_is_python():
    """check_doc_lane.py must be valid Python syntax."""
    with open(SCRIPT_PATH) as f:
        compile(f.read(), SCRIPT_PATH, "exec")


# ── 单路径白名单判定 ──


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        # 根目录 *.md（闸1 裁决 1：仅根层 4 份 md 的同口径层级）
        ("README.md", True),
        ("AGENTS.md", True),
        ("CHANGELOG.md", True),
        # docs/**/*.md 任意深度
        ("docs/architecture.md", True),
        ("docs/guides/onboarding.md", True),
        ("docs/a/b/c/deep-nested.md", True),
        # evidence/**/*.md 任意深度
        ("evidence/x.md", True),
        ("evidence/knife10-closeout-2026-11-20/closeout-pack.md", True),
        # 白名单外：散落 md（闸1 裁决：.github/substrate/cf/library 出局）
        (".github/PULL_REQUEST_TEMPLATE.md", False),
        (".github/review/lead-review-prompt.md", False),
        ("substrate/gate0-exemptions.md", False),
        ("cf/gh-proxy/README.md", False),
        ("library/closeout-rules.md", False),
        # 目录内非 md（闸1 Q2：docs/evidence 内一切非 md 出局）
        ("docs/x.yml", False),
        ("docs/onboarding/templates/actionlint.yaml", False),
        ("docs/governance/templates/CODEOWNERS", False),
        ("evidence/x.json", False),
        ("evidence/board32/relocate.png", False),
        # 代码/配置/workflow 一律出局
        ("src/infra_core/cli.py", False),
        ("scripts/check_new.py", False),
        ("tests/test_new.py", False),
        (".github/workflows/ci.yml", False),
        ("pyproject.toml", False),
        ("runner-tools.toml", False),
        ("Makefile", False),
        ("notes.txt", False),
        ("", False),
    ],
)
def test_is_whitelisted_single_paths(path, expected):
    """Each path individually classified by the gate-1 whitelist."""
    mod = _load()
    assert mod.is_whitelisted(path) is expected, f"path={path!r}"


# ── 三态判定：纯 doc → lane ──


@pytest.mark.parametrize(
    "files",
    [
        ["README.md"],
        ["CHANGELOG.md", "GOVERNANCE.md", "README.md"],
        ["docs/architecture.md", "docs/guides/pr-pipeline.md"],
        ["evidence/knife9-closeout-2026-11-20/closeout-pack.md"],
        # 三个白名单根混合同发
        ["README.md", "docs/onboarding/consumer.md", "evidence/d/notes.md"],
    ],
)
def test_pure_doc_sets_adjudicate_lane(files):
    mod = _load()
    assert mod.adjudicate(files) == mod.LANE


# ── 三态判定：白名单外混入任一文件 → full（逐类负路径）──


@pytest.mark.parametrize(
    ("offender", "label"),
    [
        (".github/review/lead-review-prompt.md", "github-md"),
        ("substrate/infra-core-termination-record.md", "substrate-md"),
        ("cf/gh-proxy/DEPLOYMENT.md", "cf-md"),
        ("library/closeout-rules.md", "library-md"),
        ("docs/governance/templates/dependabot.yml", "docs-non-md"),
        ("docs/specs/modules.toml", "docs-toml"),
        ("evidence/lead-cutover/archive-pre-sharding/scan.py", "evidence-code"),
        ("evidence/board32-bulk-relocate-2026-11-12/i543_expand.png", "evidence-png"),
        ("evidence/run.log", "evidence-log"),
        ("src/infra_core/engine/evolution_scanner.py", "engine-code"),
        ("scripts/new_guard.py", "scripts-code"),
        ("tests/test_new.py", "tests-code"),
        (".github/workflows/quality-gate.yml", "workflow"),
        ("pyproject.toml", "config"),
        ("LICENSE", "root-non-md"),
        ("uv.lock", "lockfile"),
    ],
)
def test_mixed_any_nonwhitelist_file_goes_full(offender, label):
    """Whitelist files plus exactly one offender must fail closed to full."""
    mod = _load()
    files = ["README.md", "docs/guide.md", "evidence/n.md", offender]
    assert mod.adjudicate(files) == mod.FULL, f"offender class={label}"


def test_offender_alone_goes_full():
    mod = _load()
    assert mod.adjudicate(["src/infra_core/cli.py"]) == mod.FULL


# ── 清单载体多样性：gh pr view --json files 的 dict 载体 ──


def test_gh_files_entries_extracted_by_path():
    """dict 载体按 path 取路径，与纯字符串清单同判。"""
    mod = _load()
    files = [
        {"path": "docs/a.md", "additions": 3, "deletions": 1, "changeType": "MODIFIED"},
        {"path": "README.md", "additions": 10, "deletions": 0, "changeType": "ADDED"},
    ]
    assert mod.adjudicate(files) == mod.LANE


def test_gh_renamed_entry_fails_closed():
    """GitHub files 列表丢失 rename 旧路径 → 无法证明两端都在白名单 → full。

    实证（gh pr view --json files）：entry keys 仅 additions/changeType/
    deletions/path，RENAMED 只带新路径；跨界的 code→md 重命名在该载体上
    会伪装成纯 md 面貌，必须 fail-closed。
    """
    mod = _load()
    files = [
        {"path": "docs/renamed.md", "additions": 5, "deletions": 5, "changeType": "RENAMED"},
    ]
    assert mod.adjudicate(files) == mod.FULL


def test_malformed_entries_fail_closed():
    """None 元素 / 空 path / 空 dict 一律 fail-closed。"""
    mod = _load()
    assert mod.adjudicate([None]) == mod.FULL
    assert mod.adjudicate(["docs/a.md", None]) == mod.FULL
    assert mod.adjudicate([{"path": ""}]) == mod.FULL
    assert mod.adjudicate([{}]) == mod.FULL


# ── 清单取不到 / diff 为空 → fail-closed ──


def test_empty_or_missing_files_fail_closed():
    mod = _load()
    assert mod.adjudicate([]) == mod.FULL, "empty diff must not pass as lane"
    assert mod.adjudicate(None) == mod.FULL, "missing list must not pass as lane"
    assert mod.adjudicate_pr_view(None) == mod.FULL, "PR payload None → full"
    assert mod.adjudicate_pr_view({}) == mod.FULL, "PR payload no files key → full"
    assert mod.adjudicate_pr_view({"files": None}) == mod.FULL
    assert mod.adjudicate_pr_view({"files": []}) == mod.FULL, "PR with empty diff → full"
    assert mod.adjudicate_name_status(None) == mod.FULL, "raw probe unavailable → full"
    assert mod.adjudicate_name_status("") == mod.FULL, "empty raw pathspec → full"


# ── 重命名跨界（raw pathspec 探测，--name-status -z 流）──


def _ns(*rows):
    """按 git diff -z --name-status 的 NUL 分隔形态拼装字节流。"""
    out = []
    for row in rows:
        out.extend(row)
    return "\0".join(out)


def test_rename_within_whitelist_is_lane():
    """docs 内重命名：两端均在白名单 → lane。"""
    mod = _load()
    raw = _ns(("R100", "docs/g.md", "docs/h.md"))
    assert mod.adjudicate_name_status(raw) == mod.LANE


def test_rename_crossing_boundary_full():
    """重命名任一端出白名单 → full（#523 语义升级：跨界重命名不得借道进 lane）。"""
    mod = _load()
    cases = [
        # doc → code：白名单 md 被改名为代码路径
        _ns(("R100", "a.md", "b.py")),
        _ns(("R100", "docs/g.md", "src/infra_core/engine/anchor_gate.py")),
        # code → doc：代码文件借重命名伪装成 md 落入白名单
        _ns(("R100", "m.py", "docs/new.md")),
        _ns(("R100", "scripts/check.py", "README.md")),
        # workflow → doc
        _ns(("R64", ".github/workflows/ci.yml", "docs/workflow-notes.md")),
        # doc → 散落 md 目录（白名单外）
        _ns(("R100", "docs/g.md", "substrate/notes.md")),
        # 白名单内文件 + 一条跨界重命名混合 → 仍 full
        _ns(("M", "README.md"), ("R100", "m.py", "docs/new.md")),
    ]
    for raw in cases:
        assert mod.adjudicate_name_status(raw) == mod.FULL, f"raw={raw!r}"


def test_typechange_and_copy_endpoint_rules():
    """T（原位类型变更，单路径）按路径规则；C（拷贝）走两端规则。"""
    mod = _load()
    # 原位类型变更路径不变 → 按单路径白名单判定
    assert mod.adjudicate_name_status(_ns(("T", "docs/g.md"))) == mod.LANE
    assert mod.adjudicate_name_status(_ns(("T", "src/infra_core/cli.py"))) == mod.FULL
    # 类型变更式重命名在 git 输出中仍为 R 形态（两端可见）→ 两端规则
    assert mod.adjudicate_name_status(_ns(("R100", "a.md", "b.py"))) == mod.FULL
    # 拷贝：源在白名单外（内容来自代码文件）→ fail-closed
    assert mod.adjudicate_name_status(_ns(("C100", "m.py", "docs/guide.md"))) == mod.FULL
    assert mod.adjudicate_name_status(_ns(("C100", "docs/a.md", "docs/b.md"))) == mod.LANE


def test_name_status_plain_statuses_path_rule():
    """A/D/M 按单路径规则；混合纯 doc 面 → lane。"""
    mod = _load()
    raw = _ns(("M", "README.md"), ("A", "docs/new.md"), ("D", "evidence/old.md"))
    assert mod.adjudicate_name_status(raw) == mod.LANE
    assert mod.adjudicate_name_status(_ns(("M", "README.md"), ("A", "ci.yaml"))) == mod.FULL


def test_name_status_local_probe_real_git(tmp_path):
    """与真实 git diff -z --name-status 输出对接（本地回落路径）。"""
    mod = _load()
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.email", "t@example.com"], check=True
    )
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "t"], check=True)
    (tmp_path / "a.md").write_text("doc\n")
    (tmp_path / "m.py").write_text("x = 1\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-qm", "base"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "mv", "a.md", "b.py"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-qm", "rename"], check=True)
    probe = subprocess.run(
        ["git", "-C", str(tmp_path), "diff", "-z", "--name-status", "HEAD~1", "HEAD"],
        check=True,
        capture_output=True,
    )
    assert mod.adjudicate_name_status(probe.stdout.decode()) == mod.FULL


# ── 防绕闸：判定与标签/标题/分支名无关 ──


def test_adjudication_ignores_labels_titles_branch():
    """同文件清单在不同标签/标题/分支名输入下判定一致（VAL-LANE-002）。"""
    mod = _load()
    files = ["docs/architecture.md", "README.md"]
    metadata_variants = [
        {"labels": ["documentation"], "title": "docs: update", "head_ref_name": "docs/x"},
        {"labels": [], "title": "feat: heavy code", "head_ref_name": "feat/bypass-lane"},
        {
            "labels": ["full-pipeline-please"],
            "title": "docs",
            "head_ref_name": "knife10-closeout",
        },
    ]
    baseline = mod.adjudicate(files)
    for meta in metadata_variants:
        assert mod.adjudicate(files) == baseline, f"metadata variant changed verdict: {meta}"
        assert mod.adjudicate_pr_view({"files": files, **meta}) == baseline
    assert baseline == mod.LANE

    mixed = ["docs/architecture.md", "scripts/x.py"]
    mixed_baseline = mod.adjudicate(mixed)
    for meta in metadata_variants:
        assert mod.adjudicate(mixed) == mixed_baseline
        assert mod.adjudicate_pr_view({"files": mixed, **meta}) == mixed_baseline
    assert mixed_baseline == mod.FULL


# ── 日志标记（QG/job 消费面）──


def test_log_marker_lane():
    mod = _load()
    marker = mod.log_verdict(mod.LANE, mod.REASON_PURE_DOC, files=2)
    assert "DOC_LANE=lane" in marker
    assert mod.REASON_PURE_DOC in marker
    assert "files=2" in marker


def test_log_marker_full():
    mod = _load()
    marker = mod.log_verdict(mod.FULL, mod.REASON_NON_WHITELISTED, offender="scripts/x.py")
    assert "DOC_LANE=full" in marker
    assert mod.REASON_NON_WHITELISTED in marker
    assert "offender=scripts/x.py" in marker


def test_log_marker_fail_closed_reasons():
    mod = _load()
    for reason in (
        mod.REASON_EMPTY_DIFF,
        mod.REASON_FILES_UNAVAILABLE,
        mod.REASON_RENAME_CROSSES_BOUNDARY,
    ):
        marker = mod.log_verdict(mod.FULL, reason)
        assert "DOC_LANE=full" in marker
        assert reason in marker


def test_marker_prefix_stable():
    mod = _load()
    assert mod.LOG_MARKER_PREFIX == "DOC_LANE"
    for verdict in (mod.LANE, mod.FULL):
        assert mod.log_verdict(verdict, "x").startswith("DOC_LANE=")


# ── CLI 冒烟（--name-status 本地探测面）──


def _run_cli(args, input_text=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        cwd=REPO_ROOT,
        input=input_text,
        capture_output=True,
        text=True,
    )


def test_cli_name_status_lane(tmp_path):
    ns = tmp_path / "ns.txt"
    ns.write_text("M\0README.md\0A\0docs/new.md\0")
    result = _run_cli(["--name-status", str(ns)])
    assert result.returncode == 0, result.stderr
    assert "DOC_LANE=lane" in result.stdout


def test_cli_name_status_full_and_empty(tmp_path):
    mod = _load()
    mixed = tmp_path / "mixed.txt"
    mixed.write_text("M\0README.md\0A\0scripts/x.py\0")
    result = _run_cli(["--name-status", str(mixed)])
    assert result.returncode == 0
    assert "DOC_LANE=full" in result.stdout

    empty = tmp_path / "empty.txt"
    empty.write_text("")
    result = _run_cli(["--name-status", str(empty)])
    assert result.returncode == 0
    assert "DOC_LANE=full" in result.stdout
    assert mod.REASON_EMPTY_DIFF in result.stdout


def test_cli_no_input_fails_closed():
    """无任何输入模式 → 拒绝执行（exit 2），不产出可当 lane 的标记。"""
    result = _run_cli([])
    assert result.returncode == 2
    assert "DOC_LANE=lane" not in result.stdout


def test_cli_pr_mode_fetch_failure_fails_closed(monkeypatch_config=None):
    """--pr 模式 gh 取清单失败 → 打 full 标记 fail-closed（exit 0，判定已产出）。"""
    env = {"PATH": "/nonexistent-gh-less-path"}
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--pr", "1", "--repo", "hdot123/infraro-core"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env={"PATH": env["PATH"], "HOME": "/tmp"},
    )
    # gh 不可达 → 清单取不到 → 判 full 且留痕（不判 lane）
    assert "DOC_LANE=full" in result.stdout
    assert "DOC_LANE=lane" not in result.stdout
