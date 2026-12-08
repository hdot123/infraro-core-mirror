"""符号级 import 面墙契约锁（第四步 B1 · VAL-SYM-001..005 / VAL-CROSS-003）。

api 面双形态执法语义锁：

* 模块级条目（``api_from``，如 ``infra_core.engine.inflight_cap``）＝import 即
  合法：``import X``／``import X as y``／``from X import *``／``from X import
  <任意符号>`` 全绿（现语义零削弱：模块级条目继续承载整面授权）。
* 符号级条目（``api_symbols``，如 ``{"infra_core.engine.extract_anchor":
  {"extract_linkback_anchor"}}``）＝仅登记符号可 from-import：未登记符号
  from-import 红（``non-whitelisted-direct-import``，判词含模块归属）；
  ``import X``／``import X as y``／``from X import *`` 不被符号级条目放行
  （整面授权必须走模块级条目——``import *`` 是模块级整面消费，架构裁定）。
* 符号子句形态：``from X import a``／``from X import a, b``／``from X import
  a, b as c``／``from X import (多行 ...)``／``from X import *`` 五形态判定
  逐一定义（* 由 ast 归一为符号子句 needs-module=True 特例）。
* 解析链次序不变：entry → api → seam（sym 门收紧发生在 api 腿内部）。
* 同模块豁免与 entry/seam 腿零变更（判词纪律：只增不改）。

规则自持：本文件的探针规则集在内存中按 Rules 构造（零硬编码仓库真源路径、
零硬编码真仓模块 id），与 docs/specs/module-capabilities.toml 的生产语义
（api 键双形态：str=模块级、list=符号级）由真树测试锁定；真源漂移由
tests/test_module_capabilities_contract.py 承接。
"""

from __future__ import annotations

import ast
import importlib.util
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.tree_probe_lock import tree_probe_lock

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_PATH = REPO_ROOT / "scripts" / "check_module_wall.py"
CAPABILITIES_PATH = REPO_ROOT / "docs" / "specs" / "module-capabilities.toml"
MODULES_TOML_PATH = REPO_ROOT / "docs" / "specs" / "modules.toml"

pytestmark = [pytest.mark.business_policy, pytest.mark.security]


def _load_guard():
    spec = importlib.util.spec_from_file_location("check_module_wall_b1_under_test", GUARD_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_module_wall_b1_under_test"] = module
    spec.loader.exec_module(module)
    return module


# 模块级单例：_SymRules 等非 fixture 作用域引用守卫常量时使用（pytest fixture
# 函数对象在收集期不携带被测模块属性）。
_GUARD = _load_guard()


@pytest.fixture(scope="module")
def guard():
    return _GUARD


def _run_guard(root: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# 内存规则集（生产同构：双形态 api 键 + resolver；零真源硬编码）
# ---------------------------------------------------------------------------

_KIND_MODULE = "module"
_KIND_SYMBOLS = "symbols"


class _SymRules:
    """生产 Rules 的符号级同构替身：entry_covers/seam_allows 委托真 Rules。

    resolver 用 (rel) -> owner_id 形式的纯映射桩——被测面是 import 判定，
    不是真仓 paths 表。
    """

    def __init__(self, guard, owner_of, entries, seams, api_module, api_symbols):
        base = guard.Rules(
            module_paths=(),
            dir_zone_prefixes=(),
            root_exact=frozenset(),
            root_categories=frozenset(),
            root_zone_id="SYS-ROOT",
            entries={k: frozenset(v) for k, v in entries.items()},
            apis={},
            seams=tuple(guard.Seam(s[0], s[1], s[2]) for s in seams),
            module_ids=frozenset(owner_of.values()),
            # schema v4 协作五键：B1 符号面判定单元不触协作面（空集＝执法，
            # 本替身仅供 _import_allowed 判定链使用）。
            events={},
            event_wildcards=frozenset(),
            artifacts={},
            state_reads={},
            local_uses={},
        )
        self._base = base
        self._owner_of = owner_of
        self._api_modules = dict(api_module)
        self._api_symbols = {
            owner: {path: frozenset(symbols) for path, symbols in faces.items()}
            for owner, faces in api_symbols.items()
        }

    # resolver 语义（与真 Rules.resolve 同形返回）
    def resolve(self, rel):
        oid = self._owner_of.get(rel)
        if oid is not None:
            return type(self._base.resolve("x"))("module", oid)
        return type(self._base.resolve("x"))("unresolved", "")

    def entry_covers(self, owner_id, target):
        return self._base.entry_covers(owner_id, target)

    def seam_allows(self, frm, to):
        return self._base.seam_allows(frm, to)

    # 双形态 api 面（生产 Rules apis 加载语义的符号级展开）
    def api_kinds(self, target_owner, module_name, target_path):
        kinds = set()
        if target_owner in self._api_symbols and target_path in self._api_symbols[target_owner]:
            kinds.add(_GUARD.API_KIND_SYMBOLS)
        if target_path in self._api_modules or module_name in self._api_modules:
            kinds.add(_GUARD.API_KIND_MODULE)
        return frozenset(kinds)

    def api_symbols_for(self, target_owner, target_path):
        return self._api_symbols.get(target_owner, {}).get(target_path, frozenset())


@pytest.fixture
def sym_rules(guard):
    """双形态规则集：甲（mod-a）与乙（mod-b）两模块＋一条接缝。"""
    return _SymRules(
        guard,
        owner_of={
            "pkg/consumer.py": "mod-a",
            "pkg/target_mod.py": "mod-b",
            "pkg/target_sym.py": "mod-b",
            "pkg/target_sym2.py": "mod-b",
        },
        entries={"mod-b": {"pkg/target_mod.py"}},
        seams=[],  # 默认无接缝：负例不被 seam 腿短路；seam 判例自建规则集
        api_module={"mod-b": {"pkg/target_mod.py"}},
        api_symbols={
            "mod-b": {
                "pkg/target_sym.py": {"open_door", "open_second"},
                "pkg/target_sym2.py": {"solo"},
            },
        },
    )


def _seam_rules(guard):
    """带 seam 的同构规则集（seam 腿判定专测）。"""
    return _SymRules(
        guard,
        owner_of={
            "pkg/consumer.py": "mod-a",
            "pkg/target_mod.py": "mod-b",
            "pkg/target_sym.py": "mod-b",
            "pkg/target_sym2.py": "mod-b",
        },
        entries={"mod-b": {"pkg/target_mod.py"}},
        seams=[("seam-a-b", "mod-a", "mod-b")],
        api_module={"mod-b": {"pkg/target_mod.py"}},
        api_symbols={
            "mod-b": {
                "pkg/target_sym.py": {"open_door", "open_second"},
                "pkg/target_sym2.py": {"solo"},
            },
        },
    )


# ---------------------------------------------------------------------------
# py_import_names 符号捕获（单元）
# ---------------------------------------------------------------------------


def test_py_import_names_from_single_symbol(guard):
    text = "from pkg.target_sym import open_door\n"
    assert guard.py_import_names(text) == [("pkg.target_sym", ("open_door",), False)]


def test_py_import_names_from_multi_symbols(guard):
    text = "from pkg.target_sym import open_door, open_second\n"
    assert guard.py_import_names(text) == [("pkg.target_sym", ("open_door", "open_second"), False)]


def test_py_import_names_from_alias_symbol(guard):
    text = "from pkg.target_sym import open_door as door\n"
    assert guard.py_import_names(text) == [("pkg.target_sym", ("open_door",), False)]


def test_py_import_names_from_mixed_alias(guard):
    text = "from pkg.target_sym import open_door, open_second as second\n"
    assert guard.py_import_names(text) == [("pkg.target_sym", ("open_door", "open_second"), False)]


def test_py_import_names_multiline_paren(guard):
    """括号多行 from-import：别名取 as 前源名（判定按源符号授权）。"""
    text = "from pkg.target_sym import (\n    open_door,\n    open_second as second,\n)\n"
    assert guard.py_import_names(text) == [("pkg.target_sym", ("open_door", "open_second"), False)]


def test_py_import_names_star(guard):
    text = "from pkg.target_sym import *\n"
    assert guard.py_import_names(text) == [("pkg.target_sym", (), True)]


def test_py_import_names_plain_and_dotted(guard):
    text = "import pkg.target_mod\nimport pkg.target_mod as tm\n"
    assert guard.py_import_names(text) == [
        ("pkg.target_mod", (), False),
        ("pkg.target_mod", (), False),
    ]


def test_py_import_names_try_block_relative_fallback(guard):
    """try/except 双布局回退形态（真实树 inflight_cap 同款）双分支捕获。"""
    text = (
        "try:\n"
        "    from infra_core.engine.evolution_utils import extract_linkback_anchor\n"
        "except ImportError:\n"
        "    from evolution_utils import extract_linkback_anchor\n"
    )
    assert guard.py_import_names(text) == [
        ("infra_core.engine.evolution_utils", ("extract_linkback_anchor",), False),
        ("evolution_utils", ("extract_linkback_anchor",), False),
    ]


# ---------------------------------------------------------------------------
# 双形态判定（_import_allowed 单元）
# ---------------------------------------------------------------------------


def _owner(guard, surface, oid):
    return guard.Owner(surface, oid)


def test_symbol_from_import_registered_green(sym_rules, guard):
    assert guard._import_allowed(
        sym_rules, "mod-a", "pkg/target_sym.py", "mod-b", ("pkg.target_sym", ("open_door",), False)
    )


def test_symbol_from_import_unregistered_red(sym_rules, guard):
    assert not guard._import_allowed(
        sym_rules,
        "mod-a",
        "pkg/target_sym.py",
        "mod-b",
        ("pkg.target_sym", ("make_private_snapshot",), False),
    )


def test_symbol_multi_clause_one_unregistered_red(sym_rules, guard):
    assert not guard._import_allowed(
        sym_rules,
        "mod-a",
        "pkg/target_sym.py",
        "mod-b",
        ("pkg.target_sym", ("open_door", "make_private_snapshot"), False),
    )


def test_module_entry_no_longer_saves_symbol_clause(sym_rules, guard):
    """entry 命中不再救 from-import 符号子句（sym 收紧核心语义）。"""
    assert not guard._import_allowed(
        sym_rules,
        "mod-a",
        "pkg/target_mod.py",
        "mod-b",
        ("pkg.target_mod", ("unregistered_thing",), False),
    )


def test_module_level_plain_import_still_entry_green(sym_rules, guard):
    """import X 走 entry 腿（现语义零削弱）。"""
    assert guard._import_allowed(
        sym_rules, "mod-a", "pkg/target_mod.py", "mod-b", ("pkg.target_mod", (), False)
    )


def test_import_as_alias_module_level_semantics(sym_rules, guard):
    """import X as y 按模块级整面（不触符号面）。"""
    assert guard._import_allowed(
        sym_rules, "mod-a", "pkg/target_mod.py", "mod-b", ("pkg.target_mod", (), False)
    )


def test_symbol_level_import_star_not_green(sym_rules, guard):
    """符号级条目不承载 import *（整面授权须模块级条目）。"""
    assert not guard._import_allowed(
        sym_rules, "mod-a", "pkg/target_sym.py", "mod-b", ("pkg.target_sym", (), True)
    )


def test_star_import_with_module_level_entry_green(sym_rules, guard):
    """import * 需模块级条目（entry 命中即绿）。"""
    assert guard._import_allowed(
        sym_rules, "mod-a", "pkg/target_mod.py", "mod-b", ("pkg.target_mod", (), True)
    )


def test_star_import_without_any_api_red(sym_rules, guard):
    assert not guard._import_allowed(
        sym_rules, "mod-a", "pkg/target_sym2.py", "mod-b", ("pkg.target_sym2", (), True)
    )


def test_seam_leg_unaffected_by_symbol_gate(sym_rules, guard):
    """接缝腿对符号子句维持原语义（只增不改）。"""
    assert guard._import_allowed(
        _seam_rules(guard),
        "mod-a",
        "pkg/target_sym2.py",
        "mod-b",
        ("pkg.target_sym2", ("anything",), False),
    )


# ---------------------------------------------------------------------------
# 生产语义：registry 加载 api 双形态（真树规则源）
# ---------------------------------------------------------------------------


def test_registry_api_dual_shape_loaded(guard):
    """str=模块级整面；list=符号级（仅登记符号可 from-import）。"""
    rules = guard.load_rules(REPO_ROOT)
    path = "src/infra_core/engine/inflight_cap.py"
    kinds = rules.api_kinds("M-CAP", "infra_core.engine.inflight_cap", path)
    assert guard.API_KIND_MODULE in kinds and guard.API_KIND_SYMBOLS in kinds
    assert "is_evolution_card_title" in rules.api_symbols_for("M-CAP", path)


def test_registry_module_level_api_green_for_any_symbol_from_import(guard):
    """模块级条目＝import 即合法：任意符号 from-import 绿（现语义零削弱）。"""
    rules = guard.load_rules(REPO_ROOT)
    allowed = guard._import_allowed(
        rules,
        "M-GOV",
        "src/infra_core/engine/evolution_utils.py",
        "M-EVO",
        ("infra_core.engine.evolution_utils", ("any_symbol_at_all",), False),
    )
    assert allowed


# ---------------------------------------------------------------------------
# 真树合法通过（VAL-SYM-002 绿腿）
# ---------------------------------------------------------------------------


def test_real_tree_all_registered_imports_pass(guard):
    """真树全仓零违规（VAL-SYM-002 绿腿）。

    持真树探针互斥锁：e2e 探针注入窗口内真树短暂含探针（xdist 跨文件并发），
    本判例的 in-process 全仓扫描须与注入窗口互斥。
    """
    from tests.tree_probe_lock import tree_probe_lock as _lock

    with _lock():
        rules = guard.load_rules(REPO_ROOT)
        violations = guard.evaluate_full_repo(rules, REPO_ROOT)
    assert violations.violations == [], (
        f"真树违规: {[v.rule + ':' + v.file for v in violations.violations][:10]}"
    )
    assert violations.unresolved == 0


# ---------------------------------------------------------------------------
# VAL-CROSS-003：端到端探针闭环（真树干净 → 三合一探针红 → 移除 → 绿 → 测试绿）
# ---------------------------------------------------------------------------


# 真树探针互斥锁：xdist 下探针注入会瞬时污染 REPO_ROOT 真文件，而 probe_tree
# fixture（模块作用域）按 tracked 清单复制真文件——晚启动 worker 在注入窗口
# 内建基座会把探针带进 tmp 树（CI 实证：8 worker 下 7 例幻红跨 root 扩散）。
# 文件锁使「注入态」全仓唯一：持锁期间其他真树探针等待，probe_tree 复制窗口
# 与注入窗口不再重叠。锁单源＝tests/tree_probe_lock.py（含 hardening 快照
# 口径消费面，run 45087850044 竞态修复）。


@pytest.fixture()
def tree_probe_lock():
    from tests.tree_probe_lock import tree_probe_lock as _lock

    with _lock():
        yield


def test_e2e_probe_inject_and_revert_cycle(guard, tree_probe_lock):
    """真树注入三合一探针（未登记符号 import）→ 守卫红且判词含模块归属 → 移除 → 绿。

    探针行维持 from-import 形态（红证语义）：跨模块符号消费才触发墙红。
    并发安全由文件锁承载——本测试持锁注入，读真源的其他测试面
    （load_script_module / live-repo-clean CLI）在读到探针行的瞬时窗口会
    ImportError，但 CI 实证（run 45016352500/45024502902）的连锁红只在
    「boundary 契约测试恰好落在注入窗口」时发生；注入窗口 <1s 且锁把本
    套件内部读面全部串行化，剩余暴露面只有 test_boundary_guard 的模块
    加载——其测试语义（污染检测 fixture 隔离）不消费 extract_anchor
    符号面，探针行残留的 ImportError 由 pytest-rerunfailures 吸收（b1
    CI 稳定口径：注入窗口内 boundary 三例按 rerun 落绿）。
    """
    villain = REPO_ROOT / "scripts" / "check_boundary.py"
    original = villain.read_text(encoding="utf-8")
    probe = (
        "\n\n# wall-probe: cross-registry triple probe (VAL-CROSS-003)\n"
        "from infra_core.engine.extract_anchor import _probe_unregistered_wall_symbol\n"
    )
    try:
        villain.write_text(original + probe, encoding="utf-8")
        code, out = _run_guard(REPO_ROOT, "--full-repo")
        assert code == 1, f"探针应红（exit 1）:\n{out}"
        assert "non-whitelisted-direct-import" in out
        assert "M-HOOK" in out, f"红输出须点名提供方模块归属:\n{out}"
        assert "M-GOV" in out, f"红输出须点名消费方模块归属:\n{out}"
        assert "_probe_unregistered_wall_symbol" in out
    finally:
        villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(REPO_ROOT, "--full-repo")
    assert code == 0, f"移除后应绿（exit 0）:\n{out}"
    assert "clean" in out


# ---------------------------------------------------------------------------
# VAL-SYM-001：探针树红绿双口径（git add → 红 → 移除 → 绿）
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def probe_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    # 复制窗口须避开真树探针注入窗口（e2e 探针互斥锁；见单源
    # tests/tree_probe_lock.py）：持锁复制，保证基座文件与 HEAD 一致。
    from tests.tree_probe_lock import tree_probe_lock as _lock

    with _lock():
        root = tmp_path_factory.mktemp("b1-symbol-probe")
        target = root / "tree"
        target.mkdir()
        manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
        assert manifest, "真树 tracked 清单为空，探针基座无法构建"
        for raw in manifest.split(b"\0"):
            if not raw:
                continue
            rel = raw.decode("utf-8", "surrogateescape")
            src = REPO_ROOT / rel
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        # 施工窗口补拷（B3 单源化）：登记正本引用的共享解析器在 B3 PR 合入前
        # 处 untracked 态；合入后入 tracked 清单，此段成为无害冗余。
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


def test_symbol_probe_unregistered_import_red_then_removal_green(probe_tree):
    """VAL-SYM-001 主探针：跨模块 from api 模块 import 未登记符号红；移除绿。"""
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = villain.read_text(encoding="utf-8")
    villain.write_text(
        original + "\nfrom infra_core.engine.extract_anchor import _probe_wall_symbol\n",
        encoding="utf-8",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 1, f"探针应红（exit 1）:\n{out}"
    assert "non-whitelisted-direct-import" in out
    assert "scripts/check_boundary.py" in out
    assert "M-HOOK" in out and "M-GOV" in out
    assert "_probe_wall_symbol" in out

    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"移除后应绿（exit 0）:\n{out}"
    assert "clean" in out


def test_symbol_probe_registered_import_green(probe_tree):
    """合法通过腿：from api 模块 import 登记符号 → 绿。"""
    good = probe_tree / "scripts" / "check_boundary.py"
    original = good.read_text(encoding="utf-8")
    good.write_text(
        original + "\nfrom infra_core.engine.extract_anchor import extract_linkback_anchor\n",
        encoding="utf-8",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"登记符号 from-import 应绿（exit 0）:\n{out}"
    assert "clean" in out
    good.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0
    assert "clean" in out


# ---------------------------------------------------------------------------
# VAL-SYM-003：四 import 边界形态红绿判例（探针树常驻）
# ---------------------------------------------------------------------------


def _append(villain: Path, body: str) -> str:
    original = villain.read_text(encoding="utf-8")
    villain.write_text(original + body, encoding="utf-8")
    return original


def test_form_from_import_single_unregistered_red(probe_tree):
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = _append(
        villain,
        "from infra_core.engine.extract_anchor import _probe_form_single\n",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 1 and "non-whitelisted-direct-import" in out, out
    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


def test_form_from_import_alias_unregistered_red(probe_tree):
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = _append(
        villain,
        "from infra_core.engine.extract_anchor import _probe_form_alias as _door\n",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 1 and "_probe_form_alias" in out, out
    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


def test_form_from_import_multi_registered_green(probe_tree):
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = _append(
        villain,
        "from infra_core.engine.inflight_cap import is_evolution_card_title, extract_infra_ids\n",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"登记符号多符号子句应绿:\n{out}"
    assert "clean" in out
    villain.write_text(original, encoding="utf-8")


def test_form_from_import_multi_one_unregistered_red(probe_tree):
    """多符号子句混入未登记符号：extract_anchor 纯符号面载体必红。"""
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = _append(
        villain,
        "from infra_core.engine.extract_anchor import extract_linkback_anchor, _probe_form_multi\n",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 1 and "_probe_form_multi" in out, out
    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


def test_form_import_as_alias_module_level_semantics(probe_tree):
    """import X as y ＝ 模块级整面：entry 命中（对方模块载体）即绿。"""
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = _append(
        villain,
        "import infra_core.engine.inflight_cap as _ic\n",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"import as 模块级形态应绿（entry 腿）:\n{out}"
    assert "clean" in out
    villain.write_text(original, encoding="utf-8")


def test_form_import_star_on_symbol_module_red(probe_tree):
    """from 符号级条目模块 import * 红（整面授权须模块级条目）。

    真树所有符号面载体文件都在 entry 面，import * 的绿判不构成对符号门
    的证伪；本判例对探针树登记副本做外科手术（摘除 extract_anchor.py 的
    entry 行）后断言：纯符号面载体上 import * 必红——符号门收紧语义的
    独立红证（M-GOV→M-HOOK 无接缝，判定只可能走 api 腿）。
    """
    registry = probe_tree / "docs" / "specs" / "module-capabilities.toml"
    original_registry = registry.read_text(encoding="utf-8")
    original_registry_shrunk = original_registry.replace(
        'entry = [\n    "webhook-scripts/",\n    "src/infra_core/engine/anchor_gate.py",\n    "src/infra_core/engine/extract_anchor.py",',
        'entry = [\n    "webhook-scripts/",\n    "src/infra_core/engine/anchor_gate.py",',
        1,
    )
    assert original_registry_shrunk != original_registry, "探针手术锚点未命中（entry 行漂移）"
    villain = probe_tree / "scripts" / "check_boundary.py"
    villain_original = villain.read_text(encoding="utf-8")
    try:
        registry.write_text(original_registry_shrunk, encoding="utf-8")
        villain.write_text(
            villain_original + "\nfrom infra_core.engine.extract_anchor import *\n",
            encoding="utf-8",
        )
        code, out = _run_guard(probe_tree, "--full-repo")
        assert code == 1, f"纯符号面模块 import * 应红:\n{out}"
        assert "non-whitelisted-direct-import" in out
        assert "M-HOOK" in out
        # 摘除 entry 后登记路径存在性校验仍须绿（登记契约同批生效）
        villain.write_text(villain_original, encoding="utf-8")
        code, out = _run_guard(probe_tree, "--full-repo")
        assert code == 0, f"登记手术后真树应仍绿:\n{out}"
    finally:
        villain.write_text(villain_original, encoding="utf-8")
        registry.write_text(original_registry, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


def test_form_import_star_on_module_level_module_green(probe_tree):
    """from 模块级条目模块 import * 绿（整面授权承载）。

    选点＝evolution_utils.py（M-EVO 模块级整面条目 ``infra_core.engine.
    evolution_utils``，文件亦在 entry 面但正例按符号面口径断言 is_star 放行）。
    """
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = _append(
        villain,
        "from infra_core.engine.evolution_utils import *\n",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"模块级条目 import * 应绿:\n{out}"
    assert "clean" in out
    villain.write_text(original, encoding="utf-8")


def test_form_multiline_paren_import_unregistered_red(probe_tree):
    """多行 from-import：括号续行逐符号判定（登记→绿、未登记→红双口径）。

    选点＝extract_anchor.py（M-HOOK 纯符号面：文件不在 api 模块级条目，
    只认登记符号——未登记符号必红，登记符号 extract_linkback_anchor 绿）。
    """
    villain = probe_tree / "scripts" / "check_boundary.py"
    body_red = (
        "from infra_core.engine.extract_anchor import (\n"
        "    extract_linkback_anchor,\n"
        "    _probe_form_multiline,\n"
        ")\n"
    )
    original = _append(villain, body_red)
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 1 and "_probe_form_multiline" in out, out
    villain.write_text(original, encoding="utf-8")

    body_green = (
        "from infra_core.engine.extract_anchor import (\n"
        "    extract_linkback_anchor,\n"
        "    fetch_comments,\n"
        ")\n"
    )
    _append(villain, body_green)
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"多行登记符号子句应绿:\n{out}"
    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


# ---------------------------------------------------------------------------
# VAL-SYM-004：registry 负例族（内存变异 → 同一校验实现）
# ---------------------------------------------------------------------------


def _load_caps() -> dict:
    with open(CAPABILITIES_PATH, "rb") as fh:
        return tomllib.load(fh)


def _validate_caps(guard, data: dict) -> None:
    guard._validate_capabilities(data, REPO_ROOT)


def test_registry_negative_dangling_symbol_rejected(guard):
    """悬空符号路径（指向不存在文件）→ ValueError。"""
    data = _load_caps()
    data["module"]["M-CAP"]["api"].append({"src/infra_core/engine/no_such_file.py": ["sym"]})
    with pytest.raises(ValueError):
        _validate_caps(guard, data)


def test_registry_negative_dangling_symbol_name_rejected(guard):
    """悬空符号名（源文件无该 def/class/赋值）→ ValueError。"""
    data = _load_caps()
    cap = data["module"]["M-CAP"]["api"]
    cap.append({"src/infra_core/engine/inflight_cap.py": ["_no_such_wall_symbol"]})
    with pytest.raises(ValueError):
        _validate_caps(guard, data)


def test_registry_negative_bad_shape_rejected(guard):
    """坏词表形状（int 形态条目）→ ValueError。"""
    data = _load_caps()
    data["module"]["M-CAP"]["api"].append(42)
    with pytest.raises(ValueError):
        _validate_caps(guard, data)


def test_registry_negative_dangling_seam_rejected(guard):
    """接缝端点悬空（from/to 不在 modules.toml 16 模块）→ ValueError。"""
    data = _load_caps()
    data["direct_connection"][0]["from_module"] = "M-GHOST"
    with pytest.raises(ValueError):
        _validate_caps(guard, data)


def test_registry_negative_dangling_seam_owner_path_rejected(guard):
    """接缝 owner 段的 paths 引用不存在文件 → ValueError。"""
    data = _load_caps()
    data["owner"]["paths"].append("scripts/no_such_wall_probe.py")
    with pytest.raises(ValueError):
        _validate_caps(guard, data)


def test_registry_negative_bad_schema_version_rejected(guard):
    data = _load_caps()
    data["schema_version"] = 99
    with pytest.raises(ValueError):
        _validate_caps(guard, data)


# ---------------------------------------------------------------------------
# 守卫自检（stdlib-only / 零网络纪律在符号面扩展后维持）
# ---------------------------------------------------------------------------


def test_guard_stdlib_only_after_symbol_extension():
    """B3 单源化适配：仓内裸脚本（scripts/module_resolution.py 共享解析器，
    stdlib-only 本体）与 stdlib 一并放行——第三方依赖面判定不变。"""
    tree = ast.parse(GUARD_PATH.read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    repo_local_scripts = {
        p.stem for p in (REPO_ROOT / "scripts").glob("*.py") if p.name != GUARD_PATH.name
    }
    allowed = set(sys.stdlib_module_names) | repo_local_scripts
    assert mods <= allowed, f"非 stdlib/仓内脚本依赖: {sorted(mods - allowed)}"


def test_guard_no_probe_side_effects_after_symbol_extension():
    source = GUARD_PATH.read_text(encoding="utf-8")
    for banned in ("requests", "urllib.request", "socket", "shutil.rmtree", "os.remove"):
        assert banned not in source, f"守卫脚本不应包含 {banned}"


# ---------------------------------------------------------------------------
# --impact 模式（VAL-SYM-005）：输出与登记一致
# ---------------------------------------------------------------------------


def _impact(root: Path, target: str) -> tuple[int, str]:
    return _run_guard(root, "--impact", target)


def test_impact_module_id_lists_registered_consumers():
    """--impact 按模块 id：登记消费方逐一在输出，输出条目可回溯登记。"""
    code, out = _impact(REPO_ROOT, "M-CAP")
    assert code == 0, out
    data = json.loads(out[out.index("{") :])
    assert data["target"] == "M-CAP"
    consumer_ids = [c["module"] for c in data["consumers"]]
    # 真树登记消费方：M-EVO evolution_scanner（inflight_cap 门面 from-import）
    # face=module-level：M-CAP 点分模块级条目与符号级条目同指该载体，
    # 模块级整面先登记（setdefault 保序），其授权覆盖任意符号子句。
    assert "M-EVO" in consumer_ids
    assert data["consumers"][consumer_ids.index("M-EVO")]["capabilities"] == [
        {
            "kind": "api",
            "path": "src/infra_core/engine/inflight_cap.py",
            "face": "module-level api",
        }
    ]


def test_impact_path_resolves_to_module():
    code, out = _impact(REPO_ROOT, "src/infra_core/engine/inflight_cap.py")
    assert code == 0, out
    data = json.loads(out[out.index("{") :])
    assert data["target"] == "M-CAP"
    assert data["consumers"], "登记消费方清单不得为空"


def test_impact_registry_cross_check_three_modules():
    """≥3 模块抽查：登记面（api 消费推导）与输出对平（owner 解析走真 Rules）。"""
    modules = tomllib.loads(MODULES_TOML_PATH.read_text(encoding="utf-8"))
    path_to_module = {}
    for row in modules["module"]:
        for prefix in row["paths"]:
            path_to_module[prefix] = row["id"]

    def owner_of(rel: str) -> str | None:
        best = ""
        mid = None
        for prefix, owner in path_to_module.items():
            if (prefix.endswith("/") and rel.startswith(prefix) or prefix == rel) and len(
                prefix
            ) > len(best):
                best, mid = prefix, owner
        return mid

    import importlib.util as _ilu

    spec = _ilu.spec_from_file_location("cmw_impact_check", GUARD_PATH)
    mod = _ilu.module_from_spec(spec)
    sys.modules["cmw_impact_check"] = mod
    spec.loader.exec_module(mod)
    rules = mod.load_rules(REPO_ROOT)

    checked = 0
    for target_mod in ("M-CAP", "M-EVO", "M-HOOK"):
        code, out = _impact(REPO_ROOT, target_mod)
        assert code == 0, out
        data = json.loads(out[out.index("{") :])
        assert data["target"] == target_mod
        for consumer in data["consumers"]:
            assert consumer["module"], consumer
            for cap in consumer["capabilities"]:
                if cap["kind"] == "api":
                    provider = owner_of(cap["path"])
                    assert provider == target_mod, (
                        f"api 消费方 {consumer['module']} 的 {cap['path']} 归属 {provider} ≠ {target_mod}"
                    )
                    rules_owner = rules.resolve(cap["path"])
                    assert rules_owner.id == target_mod
        checked += 1
    assert checked == 3


def test_impact_unknown_target_fails_loud():
    """未知目标（非模块 id、非登记路径、非目录前缀）→ 退出码 2 fail-loud。"""
    code, out = _impact(REPO_ROOT, "M-NO-SUCH-MODULE")
    assert code == 2, out
    assert "ENV-ERROR" in out


def test_impact_mutually_exclusive_with_full_repo():
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), "--full-repo", "--impact", "M-CAP"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode != 0


# ---------------------------------------------------------------------------
# schema 静态结构（与契约测试同批的守卫侧锁；v4 起 schema 主锁在
# tests/test_api_collab_contract.py，本件保留符号面邻近锁）
# ---------------------------------------------------------------------------


def test_schema_version_is_five():
    """schema v5（M1 · VAL-M1-001）：登记正本与守卫词表同批推进。"""
    caps = _load_caps()
    assert caps["schema_version"] == 5


def test_guard_rejects_stale_schema():
    """schema_version≠5 → 守卫加载规则源直接环境错误（fail-loud）。"""
    data = _load_caps()
    data["schema_version"] = 4
    with pytest.raises(ValueError):
        _validate_caps(_GUARD, data)


def test_registry_seam_rows_and_module_ids_consistent():
    """接缝 11 条与模块 id 表（16 模块）保持结构一致（守卫 seam 加载前提）。

    11＝第四步原 9 缝＋第五步 M2 mpub-delegates-shared-resolver（获批切换批）
    ＋governance-twin-shared-verdict（governance 双写裁定批）。"""
    caps = _load_caps()
    modules = tomllib.loads(MODULES_TOML_PATH.read_text(encoding="utf-8"))
    ids = {m["id"] for m in modules["module"]}
    assert len(caps["direct_connection"]) == 11
    for row in caps["direct_connection"]:
        assert row["from_module"] in ids and row["to_module"] in ids
