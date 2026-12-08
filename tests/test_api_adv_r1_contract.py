"""F4 对抗复核 r1/r2 修正判例（VAL-ADV-001 处置留痕）。

r1 发现→判例映射（F1/F3/F7/F8/F9，报告＝evidence/step4-api-wall/adversarial/02）：
- F1a 开括号行内注释假绿（`from X import (  # noqa` 零捕获）：单元捕获判例
  ＋探针树注入未登记符号红→移除绿；登记符号同形态绿（合法不误伤）。
- F1b 复合语句/嵌套 import 零捕获（``x=1; import``／``if c:``／``try:``）：
  整文件 AST 路径单元判例＋探针树红；``from pkg import sub`` 前缀包腿红。
- F7 artifact 名遮蔽（step ``name:`` 吞 with.name）：单元判例锁 with 段内
  取名＋引号/merge uses 形态捕获。
- F8 本地 uses 缩界：引号包裹捕获、``..`` 穿越归一化、engine/ 豁免限定
  M-DAR。
- F3 登记面词表补齐：两守卫脚本（module_resolution/hardening_baseline）在
  REGISTRY_FACE_FILES。
- F9 过时注释更正：源码文本锁（「恒绿，不进执法行选」措辞不复活）。

r2 发现→判例映射（报告＝evidence/step4-api-wall/adversarial/07）：
- §1 前缀腿误拦（from pkg import sub 落符号面判红）：合成名整面放行查询
  （entry＋api 模块级）三态判例——登记面绿／私有子模块红／包根整面掩护
  收口。
- §4 连续 dash artifact step 被吞：with 扫描不越下一 step 起始行。
- §5 flow 映射本地 uses 零捕获：``,``/``}`` 终止前瞻。
- §6 注释伪配平（`# 1) reason`／`# (wip`）：注释剥除后配平。
- §2 退行分段（`;`／块前缀）：行扫描路径复合语句捕获。
- porcelain rename 箭头（`R100 old -> new`）解析容错。
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_PATH = REPO_ROOT / "scripts" / "check_module_wall.py"


@pytest.fixture(scope="module")
def guard():
    spec = importlib.util.spec_from_file_location("check_module_wall_adv_r1", GUARD_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_module_wall_adv_r1"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def adv_rules(guard):
    return guard.load_rules(REPO_ROOT)


def _run_guard(root: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode, proc.stdout + proc.stderr


@pytest.fixture(scope="module")
def adv_probe_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    from tests.tree_probe_lock import tree_probe_lock as _lock

    with _lock():
        root = tmp_path_factory.mktemp("adv-r1-probe")
        target = root / "tree"
        target.mkdir()
        manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
        assert manifest, "真树 tracked 清单为空，探针基座无法构建"
        import shutil

        for raw in manifest.split(b"\0"):
            if not raw:
                continue
            rel = raw.decode("utf-8", "surrogateescape")
            src = REPO_ROOT / rel
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        for rel in ("scripts/module_resolution.py",):
            src = REPO_ROOT / rel
            if src.is_file() and not (target / rel).is_file():
                (target / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target / rel)
        subprocess.run(["git", "init", "-q"], check=True, cwd=target)
        subprocess.run(["git", "add", "-A"], check=True, cwd=target)
        subprocess.run(
            [
                "git",
                "-c",
                "user.email=probe@example.invalid",
                "-c",
                "user.name=probe",
                "commit",
                "-q",
                "-m",
                "probe base",
            ],
            check=True,
            cwd=target,
        )
    return target


# ---------------------------------------------------------------------------
# F1a：开括号行内注释形态捕获（假绿通道收口）
# ---------------------------------------------------------------------------


def test_py_import_names_inline_comment_paren_captured(guard):
    """``from X import (  # noqa`` 开括号行内注释：符号全量捕获（r1 A2/A3）。"""
    text = (
        "from infra_core.engine.extract_anchor import (  # noqa: E402\n    ghost_symbol_xyz,\n)\n"
    )
    assert guard.py_import_names(text) == [
        ("infra_core.engine.extract_anchor", ("ghost_symbol_xyz",), False)
    ]


def test_py_import_names_first_symbol_inline_comment_captured(guard):
    """首符号行内注释（``(a,  # c``）：后续符号不吞（r1 A4）。"""
    text = "from pkg.mod import (open_door,  # 说明\n    ghost_symbol,\n)\n"
    assert guard.py_import_names(text) == [("pkg.mod", ("open_door", "ghost_symbol"), False)]


def test_adv_r1_inline_comment_paren_ghost_red_then_removal_green(adv_probe_tree):
    """探针树红腿：预置发现①同形态注入未登记符号 → 红；移除 → 绿。"""
    villain = adv_probe_tree / "scripts" / "check_boundary.py"
    original = villain.read_text(encoding="utf-8")
    villain.write_text(
        original
        + "\nfrom infra_core.engine.extract_anchor import (  # noqa: E402\n    _adv_r1_ghost_symbol,\n)\n",
        encoding="utf-8",
    )
    code, out = _run_guard(adv_probe_tree, "--full-repo")
    assert code == 1, f"开括号行内注释形态未登记符号应红（r1 假绿通道收口）:\n{out}"
    assert "non-whitelisted-direct-import" in out
    assert "_adv_r1_ghost_symbol" in out

    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(adv_probe_tree, "--full-repo")
    assert code == 0, f"移除后应绿:\n{out}"
    assert "clean" in out


def test_adv_r1_inline_comment_paren_registered_symbol_green(adv_probe_tree):
    """绿腿：登记符号经同形态 import 不误伤（合法通过）。"""
    good = adv_probe_tree / "scripts" / "check_boundary.py"
    original = good.read_text(encoding="utf-8")
    good.write_text(
        original
        + "\nfrom infra_core.engine.extract_anchor import (  # noqa: E402\n    extract_linkback_anchor,\n)\n",
        encoding="utf-8",
    )
    code, out = _run_guard(adv_probe_tree, "--full-repo")
    assert code == 0, f"登记符号同形态应绿:\n{out}"
    assert "clean" in out
    good.write_text(original, encoding="utf-8")


# ---------------------------------------------------------------------------
# F1b：复合语句/嵌套 import 捕获＋from pkg import sub 前缀包腿
# ---------------------------------------------------------------------------


def test_py_import_names_compound_statements_captured(guard):
    """复合语句形态（AST 整文件路径）：赋值同行/嵌套块/tab 起头全捕获。"""
    assert guard.py_import_names("x = 1\nfrom pkg.mod import ghost_a\n") == [
        ("pkg.mod", ("ghost_a",), False)
    ]
    assert guard.py_import_names("if True:\n    import pkg.mod\n") == [("pkg.mod", (), False)]
    assert guard.py_import_names("try:\n    import pkg.mod\nexcept ImportError:\n    pass\n") == [
        ("pkg.mod", (), False)
    ]
    assert guard.py_import_names("from\tpkg.mod\timport\tghost_b\n") == [
        ("pkg.mod", ("ghost_b",), False)
    ]


def test_adv_r1_compound_statement_ghost_red(adv_probe_tree):
    """探针树红腿：赋值同行 from-import 未登记符号（r1 A5 假绿收口）。"""
    villain = adv_probe_tree / "scripts" / "check_boundary.py"
    original = villain.read_text(encoding="utf-8")
    villain.write_text(
        original + "\nx = 1; from infra_core.engine.extract_anchor import _adv_r1_ghost_two\n",
        encoding="utf-8",
    )
    code, out = _run_guard(adv_probe_tree, "--full-repo")
    assert code == 1, f"复合语句形态未登记符号应红:\n{out}"
    assert "_adv_r1_ghost_two" in out
    villain.write_text(original, encoding="utf-8")


def test_adv_r1_from_pkg_prefix_private_module_red(adv_probe_tree):
    """前缀包腿红腿：``from scripts import hardening_baseline`` 命中他模块
    私有文件 → 红（r1 B9 假绿收口；子模块试探按归属判定）。"""
    villain = adv_probe_tree / "scripts" / "guard_cli.py"
    original = villain.read_text(encoding="utf-8")
    villain.write_text(original + "\nfrom scripts import hardening_baseline\n", encoding="utf-8")
    code, out = _run_guard(adv_probe_tree, "--full-repo")
    assert code == 1, f"前缀包子模块消费应红:\n{out}"
    assert "non-whitelisted-direct-import" in out
    assert "hardening_baseline" in out
    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(adv_probe_tree, "--full-repo")
    assert code == 0, f"移除后应绿:\n{out}"


def test_adv_r1_prefix_leg_no_widening_on_unresolvable_symbol(adv_rules, guard, tmp_path):
    """前缀包腿零宽化：符号名不可解析为子模块文件时零产出（观测豁免维持）。"""
    viol = guard._import_violations(
        adv_rules,
        REPO_ROOT,
        "scripts/check_boundary.py",
        guard.Owner(guard.SURFACE_MODULE, "M-GOV"),
        "from . import definitely_not_a_module_xyz\n",
    )
    assert viol == []


# ---------------------------------------------------------------------------
# F7：artifact 名遮蔽收口（step name 不吞 with.name；引号/merge 形态）
# ---------------------------------------------------------------------------


def test_wr_artifact_ops_step_name_does_not_shadow_with_name(guard):
    """step 显示名（uses 之后、with 之前）不再误配为 artifact 名（r1 AR4b）。"""
    text = (
        "  - uses: actions/upload-artifact@cf430e0\n"
        "    name: coverage-xml\n"
        "    with:\n"
        "      name: ghost-artifact-unregistered\n"
    )
    assert guard.wr_artifact_ops(text) == [("upload", "ghost-artifact-unregistered")]


def test_wr_artifact_ops_quoted_and_merge_uses_captured(guard):
    """引号包裹与 /merge 子 action 形态捕获（r1 AR2/AR3 绕行收口）。"""
    text = (
        '  - uses: "actions/upload-artifact@cf430e0"\n'
        "    with:\n"
        '      name: "ghost-quoted"\n'
        "  - uses: actions/download-artifact/merge@9000827\n"
        "    with:\n"
        "      pattern: ghost-merge-pattern\n"
    )
    assert guard.wr_artifact_ops(text) == [
        ("upload", "ghost-quoted"),
        ("download", "ghost-merge-pattern"),
    ]


# ---------------------------------------------------------------------------
# F8：本地 uses 缩界（引号捕获／.. 归一化／engine/ 豁免限定 M-DAR）
# ---------------------------------------------------------------------------


def test_wr_local_uses_quoted_forms_captured(guard):
    """引号包裹的本地 uses 捕获（r1 LU1/LU2 绕行收口）。"""
    text = (
        "  - uses: './.github/actions/ghost-quoted'\n"
        '  - uses: "./actions/ghost-dq/"  # trailing comment\n'
    )
    assert guard.wr_local_uses(text) == [
        "./.github/actions/ghost-quoted",
        "./actions/ghost-dq/",
    ]


def test_local_uses_traversal_normalized_red(adv_rules, guard):
    """``..`` 穿越归一化后再判定：伪 entry 前缀不再豁免（r1 LU3）。"""
    viol = guard._local_uses_violations(
        adv_rules,
        REPO_ROOT,
        ".github/workflows/droid-review-watchdog.yml",
        guard.Owner(guard.SURFACE_MODULE, "M-HEAL"),
        "  - uses: ./.github/actions/setup-venv/../../../scripts/ghost\n",
    )
    assert len(viol) == 1
    assert viol[0].rule == "unregistered-local-uses"
    assert "scripts/ghost" in viol[0].detail


def test_local_uses_engine_exemption_dar_only(adv_rules, guard):
    """engine/ pin 载体豁免限定 M-DAR：他模块 ./engine/… 不豁免（r1 LU4）。"""
    dar = guard._local_uses_violations(
        adv_rules,
        REPO_ROOT,
        ".github/workflows/droid-review-lead.yml",
        guard.Owner(guard.SURFACE_MODULE, "M-DAR"),
        "  - uses: ./engine/whatever\n",
    )
    assert dar == []
    heal = guard._local_uses_violations(
        adv_rules,
        REPO_ROOT,
        ".github/workflows/droid-review-watchdog.yml",
        guard.Owner(guard.SURFACE_MODULE, "M-HEAL"),
        "  - uses: ./engine/ghost\n",
    )
    assert len(heal) == 1
    assert heal[0].rule == "unregistered-local-uses"


# ---------------------------------------------------------------------------
# F3：登记面词表补齐（混合变更守卫覆盖面）
# ---------------------------------------------------------------------------


def test_registry_face_files_include_guard_scripts(guard):
    """两守卫脚本入登记面词表（r1 F3：词表漏 [owner].paths 两件收口）。"""
    assert "scripts/module_resolution.py" in guard.REGISTRY_FACE_FILES
    assert "scripts/hardening_baseline.py" in guard.REGISTRY_FACE_FILES


# ---------------------------------------------------------------------------
# F9：过时注释更正（源码文本锁）
# ---------------------------------------------------------------------------


def test_stale_local_uses_constant_green_comment_retired():
    """「本地 uses 恒绿不执法」假绿措辞不复活（实际语义＝四腿执法其余红）。"""
    source = GUARD_PATH.read_text(encoding="utf-8")
    assert "恒绿，不进执法行选" not in source


# ---------------------------------------------------------------------------
# r2 §1：前缀/合成腿三态（登记面绿／私有子模块红／幽灵零产出零宽化）
# ---------------------------------------------------------------------------


def test_r2_composite_name_registered_face_green(adv_rules, guard):
    """`from infra_core import guard`（api 模块级条目按合成名命中）→ 绿。"""
    viol = guard._import_violations(
        adv_rules,
        REPO_ROOT,
        "scripts/quality_gate_judge.py",
        guard.Owner(guard.SURFACE_MODULE, "M-QG"),
        "from infra_core import guard\n",
    )
    assert viol == []


def test_r2_composite_name_entry_face_green(adv_rules, guard):
    """`from infra_core import cli`（子模块目标在对方 entry 门面）→ 绿。"""
    viol = guard._import_violations(
        adv_rules,
        REPO_ROOT,
        "scripts/quality_gate_judge.py",
        guard.Owner(guard.SURFACE_MODULE, "M-QG"),
        "from infra_core import cli\n",
    )
    assert viol == []


def test_r2_composite_name_private_submodule_red(adv_rules, guard):
    """`from scripts import hardening_baseline`（私有子模块、零登记）→ 红。"""
    viol = guard._import_violations(
        adv_rules,
        REPO_ROOT,
        "scripts/quality_gate_judge.py",
        guard.Owner(guard.SURFACE_MODULE, "M-QG"),
        "from scripts import hardening_baseline\n",
    )
    assert len(viol) == 1
    assert viol[0].rule == "non-whitelisted-direct-import"
    assert "hardening_baseline" in viol[0].detail


def test_r2_unresolvable_symbol_zero_output(adv_rules, guard):
    """幽灵符号（不可解析为子模块文件）→ 零产出（零宽化观测豁免语义）。"""
    viol = guard._import_violations(
        adv_rules,
        REPO_ROOT,
        "scripts/quality_gate_judge.py",
        guard.Owner(guard.SURFACE_MODULE, "M-QG"),
        "from infra_core import definitely_not_a_module_xyz\n",
    )
    assert viol == []


# ---------------------------------------------------------------------------
# r2 §4/§5/§6/§2：artifact dash 连续 step／flow 映射 uses／注释配平／退行分段
# ---------------------------------------------------------------------------


def test_r2_consecutive_dash_artifact_steps(adv_rules, guard):
    """无名 dash step 后接具名 step：两个操作都产出、不吞下一 uses（r2 §4）。"""
    text = (
        "- uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9\n"
        "- uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9\n"
        "  with:\n"
        "    name: coverage-xml\n"
    )
    assert guard.wr_artifact_ops(text) == [
        ("upload", "<unnameed-artifact-step>"),
        ("upload", "coverage-xml"),
    ]


def test_r2_flow_map_local_uses_captured(adv_rules, guard):
    """flow 映射写法 `{ uses: ./ghost, with: {...} }` 捕获（r2 §5）。"""
    assert guard.wr_local_uses("- { uses: ./ghost, with: {x: 1} }\n") == ["./ghost"]


def test_r2_comment_paren_balance(guard):
    """注释内伪配平括号不计配平（r2 §6）：`# 1) reason`／`# (wip` 两形态。"""
    assert guard.py_import_names("from extract_anchor import (  # 1) reason\n    ghost_x,\n)") == [
        ("extract_anchor", ("ghost_x",), False)
    ]
    assert guard.py_import_names(
        "from extract_anchor import (  # (wip\n    ghost_y,\n)\nimport os\n"
    ) == [("extract_anchor", ("ghost_y",), False), ("os", (), False)]


def test_r2_fallback_segment_compound_capture(guard):
    """退行扫描分段（`;` 分段／块前缀）复合语句捕获（r2 §2）。"""
    assert guard.py_import_names("x = 1; from extract_anchor import ghost_a\n") == [
        ("extract_anchor", ("ghost_a",), False)
    ]
    assert guard.py_import_names("if True: import hardening_baseline\n") == [
        ("hardening_baseline", (), False)
    ]


def test_r2_porcelain_rename_arrow_parsed(guard):
    """porcelain `R100 old -> new` 箭头形态与 name-status 同解析（r2 收口）。"""
    cs = guard.parse_changes("R100  scripts/a.py -> scripts/b.py\n")
    assert [(c.status, c.old_path, c.path) for c in cs] == [("R", "scripts/a.py", "scripts/b.py")]
