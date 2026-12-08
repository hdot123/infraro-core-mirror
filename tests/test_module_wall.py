"""面墙守卫契约测试（M3 wall-guard · VAL-WALL-001..004 / VAL-CROSS-001..002）。

负例四种犯规全部走 tmp 探针 tree（真树 tracked 清单复制＋git init——探针 tree
自带 git 语义，不污染真树，不触碰共享工作树）；正例＝真树全仓扫描零未命中零
误报。守卫规则源只有两份登记文件（modules.toml＋module-capabilities.toml），
本测试硬编码零路径、零模块 id、零接缝 id——规则漂移由登记契约测试负责，这里
只锁守卫的执法行为。

运行口径：探针 tree 在 tmp 下自建 git 仓（守卫 --full-repo 需 git ls-files）；
真树全仓正例直接在 REPO_ROOT 跑（守卫只读）。
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.tree_probe_lock import tree_probe_lock

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_PATH = REPO_ROOT / "scripts" / "check_module_wall.py"
MODULES_TOML = REPO_ROOT / "docs/specs/modules.toml"
CAPABILITIES_TOML = REPO_ROOT / "docs/specs/module-capabilities.toml"

pytestmark = [pytest.mark.business_policy, pytest.mark.security]


# ---------------------------------------------------------------------------
# 守卫加载（脚本非包，importlib 直载）
# ---------------------------------------------------------------------------


def _load_guard():
    spec = importlib.util.spec_from_file_location("check_module_wall_under_test", GUARD_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_module_wall_under_test"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def guard():
    return _load_guard()


@pytest.fixture(scope="module")
def rules(guard):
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


def _registry_seam_count() -> int:
    """登记真源缝计数（防字面漂移事故的动态口径，2026-11-25 M2 红链 RCA）。

    从 module-capabilities.toml 实读 direct_connection 条目数——与守卫
    load_rules 同源同文件，登记加/删缝时本计数自动跟随，断言不再持字面值。
    形状不符时显式失败（不静默返回 0——0 会把守卫计数红误判成登记红）。
    """
    data = tomllib.loads(CAPABILITIES_TOML.read_text(encoding="utf-8"))
    rows = data.get("direct_connection")
    if not isinstance(rows, list) or not rows:
        raise AssertionError(f"{CAPABILITIES_TOML} direct_connection 缺失或非非空列表，规则源异常")
    return len(rows)


# ---------------------------------------------------------------------------
# 探针 tree（tmp 下按真树 tracked 清单复制——不依赖 git 对象面：`tar -x -` 的
# 裸 `-` 操作数在 GNU tar（Linux CI）里是成员名而非 stdin（bsdtar 才收 stdin
# 别名），CI 三 job 同根因红）；文件面=真树快照，git 面自建。
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def probe_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    # 复制窗口持真树探针互斥锁（单源 tests/tree_probe_lock.py，与 hardening
    # 快照口径同一锁族）：真文件注入窗口内建基座会把探针带进 tmp
    # 树（CI xdist 实证：晚启动 worker 幻红跨 root 扩散）。
    with tree_probe_lock():
        root = tmp_path_factory.mktemp("wall-probe")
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
        # 施工窗口补拷（B3 单源化）：登记正本引用的共享解析器在本批 PR 合入前
        # 处 untracked 态——登记契约核验要求它在探针树可见；合入后入 tracked
        # 清单，此段成为无害冗余。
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
# 通用断言帮手
# ---------------------------------------------------------------------------


def _expect_red(code: int, out: str, must_mention: str | None = None) -> None:
    assert code == 1, f"探针应红（exit 1），got {code}:\n{out}"
    if must_mention is not None:
        assert must_mention in out, f"红输出须点名 {must_mention}:\n{out}"
    assert "RED" in out or "unregistered" in out, out


def _expect_green(code: int, out: str) -> None:
    assert code == 0, f"探针移除后应绿（exit 0）:\n{out}"
    assert "clean" in out


# ---------------------------------------------------------------------------
# 正例：真树全仓（VAL-CROSS-001 / VAL-WALL-003 / VAL-WALL-004 绿腿）
# ---------------------------------------------------------------------------


def test_full_repo_clean(guard, rules):
    """真树全仓扫描：零未命中＋零违规（守卫对当前树退出码 0；持探针锁）。"""
    with tree_probe_lock():
        report = guard.evaluate_full_repo(rules, REPO_ROOT)
    assert report.unresolved == 0, (
        f"未命中文件: {[v.file for v in report.violations if v.rule == 'unregistered-new-file'][:10]}"
    )
    assert report.violations == [], (
        f"全仓违规: {[v.rule + ':' + v.file for v in report.violations][:10]}"
    )
    assert report.resolved_module > 0
    assert report.resolved_syszone > 0


def test_full_repo_counts_match_registration_tables(guard, rules):
    """全仓解析计数：命中 16 模块＋命中系统区＋未命中=0；16 模块恰有 paths（持探针锁）。"""
    modules = tomllib.loads(MODULES_TOML.read_text(encoding="utf-8"))
    caps = tomllib.loads(CAPABILITIES_TOML.read_text(encoding="utf-8"))
    assert len(modules["module"]) == 16
    with tree_probe_lock():
        report = guard.evaluate_full_repo(rules, REPO_ROOT)
        resolved_ids = set()
        for rel in guard.find_tracked(REPO_ROOT):
            owner = rules.resolve(rel)
            assert owner.surface in ("module", "syszone"), rel
            if owner.surface == "module":
                resolved_ids.add(owner.id)
    assert report.resolved_module + report.resolved_syszone == report.files_scanned
    assert report.unresolved == 0
    # 每个模块 id 至少解析到一件文件（paths 非空且与树一致）
    zone_ids = {z["id"] for z in caps["syszone"]["zones"]}
    missing = {m["id"] for m in modules["module"]} - resolved_ids
    assert missing == set(), f"模块 paths 在树上零命中: {sorted(missing)}"
    assert zone_ids, "系统区规则为空"


def test_full_repo_cli_exit_zero():
    """CLI 口径（services.yaml wall-guard-full 同款）：真树退出码 0（持探针锁）。"""
    with tree_probe_lock():
        code, out = _run_guard(REPO_ROOT, "--full-repo")
    _expect_green(code, out)


def test_json_report_shape():
    """--json 输出机器可读：计数键齐、clean=True。

    真树口径持真树探针互斥锁（单源 tests/tree_probe_lock.py）：e2e 探针
    注入窗口内真树短暂红，本判例须与注入窗口互斥（CI business_policy
    分组实证 1 例窗口撞红）。
    """
    with tree_probe_lock():
        proc = subprocess.run(
            [sys.executable, str(GUARD_PATH), "--full-repo", "--json"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    import json

    data = json.loads(proc.stdout)
    assert data["clean"] is True
    assert data["resolved"]["unresolved"] == 0
    assert data["files_scanned"] > 0
    # 缝计数对平登记真源（动态）：从 module-capabilities.toml 实读
    # direct_connection 条目数对平 JSON 报告 seams 计数，而非硬编码字面值。
    # 背景：字面锁（==9）曾漏随登记推进（+mpub/governance 两缝 → 10/11），
    # 本地门禁集不含本文件故 runner 面才暴露——本例改动态对平后从根上消灭
    # 「锁值漏随登记推进」一类事故（登记增删缝时本例自动跟随，零手工同步）。
    expected_seams = _registry_seam_count()
    assert expected_seams > 0, "direct_connection 注册表解析为零缝，规则源异常"
    assert len(data["seams"]) == expected_seams, (
        f"JSON 报告 seams 计数与登记真源不平：report={len(data['seams'])} registry={expected_seams}"
    )


# ---------------------------------------------------------------------------
# 负例 1：未登记新文件红（VAL-WALL-001）
# ---------------------------------------------------------------------------


def test_probe_unregistered_new_file_red(probe_tree):
    """scripts/evil_probe.py 未落任何归属 → 红＋点名；移除 → 全绿。

    守卫执法面=git 追踪面（登记面口径，与登记契约测试 test_syszone_covers_full_tree
    的 git ls-files 口径一致）；探针先 add 再验，红后撤出（reset＋删除）复原。
    """
    evil = probe_tree / "scripts" / "evil_probe.py"
    evil.write_text("# probe: unregistered file\n", encoding="utf-8")
    subprocess.run(["git", "add", "scripts/evil_probe.py"], check=True, cwd=probe_tree)
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_red(code, out, "scripts/evil_probe.py")
    assert "unregistered-new-file" in out

    subprocess.run(
        ["git", "rm", "--cached", "-q", "scripts/evil_probe.py"], check=True, cwd=probe_tree
    )
    evil.unlink()
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


def test_probe_changeset_unregistered_new_file_red(probe_tree):
    """变更集模式同名负例：name-status 流 A 未登记文件 → 红。"""
    evil = probe_tree / "scripts" / "evil_probe_cs.py"
    evil.write_text("# probe\n", encoding="utf-8")
    changes = probe_tree / "_probe_changes.txt"
    changes.write_text("A\tscripts/evil_probe_cs.py\n", encoding="utf-8")
    code, out = _run_guard(probe_tree, "--changes", "_probe_changes.txt")
    _expect_red(code, out, "scripts/evil_probe_cs.py")

    changes.unlink()
    evil.unlink()
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


def test_probe_changeset_registered_new_file_green(probe_tree):
    """变更集正例：新增文件落系统区已登记前缀 → 绿。"""
    new_doc = probe_tree / "docs" / "probe-new-note.md"
    new_doc.write_text("# probe registered new file\n", encoding="utf-8")
    changes = probe_tree / "_probe_changes_ok.txt"
    changes.write_text("A\tdocs/probe-new-note.md\n", encoding="utf-8")
    code, out = _run_guard(probe_tree, "--changes", "_probe_changes_ok.txt")
    _expect_green(code, out)
    changes.unlink()
    new_doc.unlink()
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


# ---------------------------------------------------------------------------
# 负例 2：白名单外跨模块直连 import 红（VAL-WALL-002）
# ---------------------------------------------------------------------------

# 探针选点：M-DAR 管辖的 engine/droid_review 包根 __init__——该根名不在 M-DAR
# api 登记（api 只登记两个子模块）也不在 entry 面，M-GOV→M-DAR 无接缝 →
# 消费包根即白名单外直连，必红。对照正例＝import 登记 api 子模块 → 绿。
_PROBE_IMPORT_BODY = '''"""probe cross-module direct import (villain file)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import infra_core.engine.droid_review  # noqa: F401  probe: 包根不在登记 api 面


def main() -> int:
    return 0
'''


def test_probe_non_whitelisted_direct_import_red(probe_tree):
    """M-GOV 管辖守卫脚本新增对 M-DAR 包根（未登记面）的直连 import → 红且点名两端。"""
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = villain.read_text(encoding="utf-8")
    villain.write_text(original + "\n\n" + _PROBE_IMPORT_BODY, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_red(code, out, "scripts/check_boundary.py")
    assert "non-whitelisted-direct-import" in out
    assert "M-DAR" in out
    assert "M-GOV" in out

    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


def test_probe_public_api_import_green(probe_tree):
    """同模块改走对方登记 api 面 import → 绿（对照证明牙齿方向正确）。"""
    good = probe_tree / "scripts" / "check_boundary.py"
    original = good.read_text(encoding="utf-8")
    good_body = '''"""probe public-face import (good citizen)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import infra_core.engine.droid_review.adapt_validated  # noqa: F401  登记 api 面


def main() -> int:
    return 0
'''
    good.write_text(original + "\n\n" + good_body, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)
    good.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


# ---------------------------------------------------------------------------
# 负例 3：消费形态路径锚红（VAL-WALL-002 的路径引用腿）
# ---------------------------------------------------------------------------


def test_probe_consumption_path_anchor_red(probe_tree):
    """M-TIERS 的 ci.yml 执行 M-EVO 管辖文件（非登记入口、无接缝）→ 红。"""
    villain = probe_tree / ".github" / "workflows" / "ci.yml"
    original = villain.read_text(encoding="utf-8")
    villain.write_text(
        original
        + "\n# wall-probe: cross-module consumption anchor\n"
        + "probe-step:\n"
        + "  runs-on: ubuntu-latest\n"
        + "  steps:\n"
        + "    - run: python3 src/infra_core/engine/evolution_utils.py\n",
        encoding="utf-8",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_red(code, out, ".github/workflows/ci.yml")
    assert "path-anchor-violation" in out

    villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


def test_path_anchor_caches_green_red_identical_to_uncached(guard, rules):
    """锚定执法缓存面回归锁（p2-opt 批）：缓存命中/未命中两形态判定逐字一致。

    缓存收敛（锚定模式逐前缀一次成型＋前缀→owner 逐实例缓存）不得改判词：
    同一消费行先跑冷判定（缓存未成型），再跑热判定（缓存已成型），红/绿形态
    与违规明细必须逐字节一致——缓存只省重复解析/编译，不改任何判定输入。
    """
    victim = "src/infra_core/engine/evolution_utils.py"
    consumer_line = f"    - run: python3 {victim}\n"

    owner = rules.resolve("scripts/check_module_wall.py")
    cold = guard._path_anchor_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", owner, consumer_line
    )
    hot = guard._path_anchor_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", owner, consumer_line
    )
    assert len(cold) == len(hot)
    for c, h in zip(cold, hot):
        assert c.rule == h.rule and c.file == h.file and c.detail == h.detail

    # 红形态（M-TIERS→M-EVO 无缝无入口）：两形态同红且点名逐字一致。
    tier_owner = rules.resolve(".github/workflows/ci.yml")
    cold_red = guard._path_anchor_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", tier_owner, consumer_line
    )
    hot_red = guard._path_anchor_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", tier_owner, consumer_line
    )
    assert cold_red and hot_red
    assert [(v.rule, v.detail) for v in cold_red] == [(v.rule, v.detail) for v in hot_red]


def test_load_rules_memo_same_data_across_calls(guard):
    """登记正本 memo 回归锁（p2-opt 批）：二次装载与首次装载判定面全等。

    memo 收敛（stat 键进程内 memo）不得改变装载产物：两次 load_rules 的
    resolve 行为对同一输入集逐件一致——缓存命中返回的共享载体判定不变。
    """
    rules_a = guard.load_rules(REPO_ROOT)
    rules_b = guard.load_rules(REPO_ROOT)
    probes = [
        "scripts/check_module_wall.py",
        "src/infra_core/engine/evolution_utils.py",
        ".github/workflows/ci.yml",
        "docs/architecture.md",
        "cf/nothing-here.txt",
    ]
    for rel in probes:
        a, b = rules_a.resolve(rel), rules_b.resolve(rel)
        assert (a.surface, a.id) == (b.surface, b.id)


def test_is_conditional_import_fallback_pattern_cache_stable(guard):
    """回退判定模式缓存回归锁（p2-opt 批）：按名缓存重复调用判定稳定。

    模块级化＋按名缓存不得改变豁免判定：同参数重复调用结果一致，不同 bare
    名互不串扰（缓存键＝顶名）。
    """
    text = (
        "try:\n"
        "    from evolution_utils import x\n"
        "except ImportError:\n"
        "    from infra_core.engine.evolution_utils import x\n"
    )
    first = guard._is_conditional_import_fallback(text, "evolution_utils")
    second = guard._is_conditional_import_fallback(text, "evolution_utils")
    assert first and second
    other = (
        "try:\n"
        "    from other_helpers import x\n"
        "except ImportError:\n"
        "    from infra_core.engine.other_helpers import x\n"
    )
    assert guard._is_conditional_import_fallback(other, "other_helpers")
    assert not guard._is_conditional_import_fallback(other, "evolution_utils")


def test_probe_local_uses_registered_entry_green(probe_tree):
    """本地 uses: 消费对方登记 composite 门面 → 绿（entry 覆盖语义；对照）。"""
    good = probe_tree / ".github" / "workflows" / "ci.yml"
    original = good.read_text(encoding="utf-8")
    good.write_text(
        original
        + "\nprobe-uses-step:\n"
        + "  runs-on: ubuntu-latest\n"
        + "  steps:\n"
        + "    - uses: ./actions/branch-cleanup/\n",
        encoding="utf-8",
    )
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)
    good.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


# ---------------------------------------------------------------------------
# 负例 4：跨归属 rename 改界红（VAL-WALL-004）
# ---------------------------------------------------------------------------


def test_probe_boundary_crossing_rename_red(probe_tree):
    """M-QG 管辖 gate 脚本 rename 到 M-OBS 管辖路径 → 红且指明界变更；git mv 复原。"""
    subprocess.run(
        ["git", "mv", "substrate/gates/gate1_interface.py", "scripts/gate1_interface.py"],
        check=True,
        cwd=probe_tree,
    )
    changes = probe_tree / "_probe_rename.txt"
    changes.write_text(
        "R100\tsubstrate/gates/gate1_interface.py\tscripts/gate1_interface.py\n",
        encoding="utf-8",
    )
    code, out = _run_guard(probe_tree, "--changes", "_probe_rename.txt")
    _expect_red(code, out, "scripts/gate1_interface.py")
    assert "boundary-crossing-rename" in out

    subprocess.run(
        ["git", "mv", "scripts/gate1_interface.py", "substrate/gates/gate1_interface.py"],
        check=True,
        cwd=probe_tree,
    )
    changes.unlink()
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


def test_probe_same_zone_rename_green(probe_tree):
    """同归属 rename（M-RPACK 目录前缀区内移动）→ 绿。"""
    src = probe_tree / "src" / "infra_core" / "packs" / "memory" / "daily_audit.py"
    dst = probe_tree / "src" / "infra_core" / "packs" / "memory" / "daily_audit_probe_moved.py"
    subprocess.run(["git", "mv", str(src), str(dst)], check=True, cwd=probe_tree)
    changes = probe_tree / "_probe_rename_ok.txt"
    changes.write_text(
        "R100\tsrc/infra_core/packs/memory/daily_audit.py\tsrc/infra_core/packs/memory/daily_audit_probe_moved.py\n",
        encoding="utf-8",
    )
    code, out = _run_guard(probe_tree, "--changes", "_probe_rename_ok.txt")
    _expect_green(code, out)
    subprocess.run(["git", "mv", str(dst), str(src)], check=True, cwd=probe_tree)
    changes.unlink()
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


def test_probe_rename_to_unregistered_path_red(probe_tree):
    """rename 到未登记新路径（系统区精确名之外）→ 红（未登记新文件同口径）。"""
    src = probe_tree / "scripts" / "check_zero_red.sh"
    dst = probe_tree / "scripts" / "check_zero_red_probe_moved.sh"
    subprocess.run(["git", "mv", str(src), str(dst)], check=True, cwd=probe_tree)
    changes = probe_tree / "_probe_rename_u.txt"
    changes.write_text(
        "R100\tscripts/check_zero_red.sh\tscripts/check_zero_red_probe_moved.sh\n",
        encoding="utf-8",
    )
    code, out = _run_guard(probe_tree, "--changes", "_probe_rename_u.txt")
    _expect_red(code, out, "scripts/check_zero_red_probe_moved.sh")

    subprocess.run(["git", "mv", str(dst), str(src)], check=True, cwd=probe_tree)
    changes.unlink()
    code, out = _run_guard(probe_tree, "--full-repo")
    _expect_green(code, out)


# ---------------------------------------------------------------------------
# 引用扫描模式（--references）
# ---------------------------------------------------------------------------


def test_references_mode_green_on_real_files():
    """--references 对真实跨模块文件跑引用扫描 → 绿（真树口径持探针锁）。"""
    with tree_probe_lock():
        refs = ",".join(
            [
                "scripts/ci_health_check.sh",
                "src/infra_core/engine/extract_anchor.py",
                "scripts/droid_review/publish_findings.py",
            ]
        )
        code, out = _run_guard(REPO_ROOT, "--references", refs)
    _expect_green(code, out)


def test_references_mode_missing_path_env_error():
    """--references 路径不存在 → 环境错误退出码 2（不静默绿）。"""
    code, out = _run_guard(REPO_ROOT, "--references", "scripts/no_such_probe_file.py")
    assert code == 2, out
    assert "ENV-ERROR" in out


# ---------------------------------------------------------------------------
# 环境与防污染（fail-loud / probe 隔离）
# ---------------------------------------------------------------------------


def test_missing_rules_env_error(tmp_path: Path):
    """规则源缺失 → 退出码 2＋ENV-ERROR（fail loud，不静默绿）。"""
    code, out = _run_guard(tmp_path, "--full-repo")
    assert code == 2, out
    assert "ENV-ERROR" in out


def test_malformed_syszone_env_error(tmp_path: Path):
    """规则源畸形（syszone.zones 缺失）→ 退出码 2。"""
    (tmp_path / "docs" / "specs").mkdir(parents=True)
    (tmp_path / "docs" / "specs" / "modules.toml").write_text(
        '[[module]]\nid = "M-X"\npaths = ["a/"]\n', encoding="utf-8"
    )
    (tmp_path / "docs" / "specs" / "module-capabilities.toml").write_text(
        "schema_version = 2\n[meta]\nowner = 'x'\n", encoding="utf-8"
    )
    code, out = _run_guard(tmp_path, "--full-repo")
    assert code == 2, out
    assert "ENV-ERROR" in out


def test_empty_repo_env_error(tmp_path: Path):
    """空仓（git ls-files 空）→ 退出码 2，不空绿。"""
    subprocess.run(["git", "init", "-q"], check=True, cwd=tmp_path)
    code, out = _run_guard(tmp_path, "--full-repo")
    assert code == 2, out
    assert "ENV-ERROR" in out


def test_probe_tree_is_git_isolated(probe_tree: Path):
    """探针 tree 有独立 git 面（互不污染真树/共享树）。"""
    top = subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], cwd=probe_tree, text=True
    ).strip()
    real_top = subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], cwd=REPO_ROOT, text=True
    ).strip()
    assert Path(top).resolve() != Path(real_top).resolve()


def test_probe_tree_matches_real_tree_file_count(probe_tree: Path, guard):
    """探针树文件面＝真树 tracked 面（清单复制快照一致性）。

    B3 施工窗口注：基座补拷段（scripts/module_resolution.py）在该件 untracked
    时曾使探针面多一件——登记自举后（新增脚本同批进 modules.toml paths 并
    提交）两侧恒等，恢复集合相等断言；补拷段成为冗余无害。
    """
    probe_files = set(guard.find_tracked(probe_tree))
    real_files = set(guard.find_tracked(REPO_ROOT))
    assert probe_files == real_files


# ---------------------------------------------------------------------------
# 变更集解析单元（porcelain / name-status / 歧义输入 fail-loud）
# ---------------------------------------------------------------------------


def test_parse_changes_name_status(guard):
    changes = guard.parse_changes("M\tsrc/a.py\nA\tscripts/new.py\nD\told.txt\n")
    assert [(c.status, c.path, c.old_path) for c in changes] == [
        ("M", "src/a.py", "src/a.py"),
        ("A", "scripts/new.py", "scripts/new.py"),
        ("D", "old.txt", "old.txt"),
    ]


def test_parse_changes_porcelain_and_scores(guard):
    changes = guard.parse_changes(
        "M  src/a.py\nR100\told.txt\tnew.txt\nR97\tx.py\ty.py\n?? stray\n"
    )
    assert [(c.status, c.path, c.old_path) for c in changes] == [
        ("M", "src/a.py", "src/a.py"),
        ("R", "new.txt", "old.txt"),
        ("R", "y.py", "x.py"),
        ("M", "?? stray", "?? stray"),
    ]


def test_parse_changes_rename_missing_pair_env_error(guard):
    with pytest.raises(guard.EnvironmentError_):
        guard.parse_changes("R\tjust-one-path\n")


def test_parse_changes_unmerged_env_error(guard):
    for head in ("UU", "AA", "DD", "AU", "AD", "DU", "UD", "UA", "DA"):
        with pytest.raises(guard.EnvironmentError_):
            guard.parse_changes(f"{head}\tsome/path.txt\n")


def test_parse_changes_comments_and_blank_skipped(guard):
    changes = guard.parse_changes("# comment\n\nM\tsrc/a.py\n")
    assert [(c.status, c.path) for c in changes] == [("M", "src/a.py")]


def test_parse_changes_score_on_non_rename_env_error(guard):
    with pytest.raises(guard.EnvironmentError_):
        guard.parse_changes("A50\tscripts/new.py\n")


# ---------------------------------------------------------------------------
# import 解析与豁免判定的单元（牙齿校准）
# ---------------------------------------------------------------------------


def test_import_candidate_paths_src_layout(guard):
    assert "src/infra_core/packs/memory/hygiene.py" in guard.import_candidate_paths(
        "infra_core.packs.memory.hygiene", "scripts/check_boundary.py"
    )


def test_import_candidate_paths_relative(guard):
    cands = guard.import_candidate_paths(
        "..governance", "src/infra_core/packs/memory/daily_audit.py"
    )
    assert "src/infra_core/packs/governance.py" in cands or "src/infra_core/governance.py" in cands


def test_conditional_fallback_pair_detected(guard):
    text = (
        "try:\n"
        "    from evolution_utils import x\n"
        "except ImportError:\n"
        "    from infra_core.engine.evolution_utils import x\n"
    )
    assert guard._is_conditional_import_fallback(text, "evolution_utils")


def test_plain_bare_import_not_fallback(guard):
    assert not guard._is_conditional_import_fallback(
        "from evolution_utils import x\n", "evolution_utils"
    )
    assert not guard._is_conditional_import_fallback(
        "def f():\n    from evolution_utils import x\n    return x\n", "evolution_utils"
    )


def test_sloppy_yaml_import_name_not_matched(guard):
    text = "  - name: steps\nimport_pod_spec: value\n"
    assert [n for n in guard.py_import_names(text) if n == "import_pod_spec"] == []


def test_entry_covers_dir_prefix(guard, rules):
    assert rules.entry_covers("M-HOOK", "webhook-scripts/trigger-droid.sh")
    assert not rules.entry_covers("M-HOOK", "scripts/merge_board.sh")


def test_seam_allows_registered_direction_only(guard, rules):
    assert rules.seam_allows("M-EVO", "M-CAP")
    assert not rules.seam_allows("M-CAP", "M-EVO")
    assert not rules.seam_allows("M-GOV", "M-RPACK")


# ---------------------------------------------------------------------------
# 内联 python -c 载荷符号级登记判词（step5-M3 · VAL-M3-001）
# ---------------------------------------------------------------------------


def test_inline_payload_imports_captures_quoted_bodies(guard):
    """单/双引号体、换行起 import、惰性 import 全捕获；stdlib 载荷零符号子句误伤。"""
    single = "x=$(python3 -c '\nimport os\nfrom pkg.mod import sym_a\n')"
    assert guard.inline_payload_imports(single) == [
        ("os", (), False),
        ("pkg.mod", ("sym_a",), False),
    ]
    double = 'python3 -c "from pkg.mod import sym_b"'
    assert guard.inline_payload_imports(double) == [("pkg.mod", ("sym_b",), False)]
    lazy = "y=$(python3 -c '\nimport os\nif os.environ.get(\"X\"):\n    from pkg.mod import lazy_sym\n')"
    assert guard.inline_payload_imports(lazy) == [
        ("os", (), False),
        ("pkg.mod", ("lazy_sym",), False),
    ]
    stdlib = "x=$(python3 -c 'import json,sys; print(json.load(sys.stdin))')"
    assert [(m, s, star) for m, s, star in guard.inline_payload_imports(stdlib) if s or star] == []


def test_inline_payload_symbol_verdict_on_registered_workflow(guard, rules):
    """正向绿腿：droid-task 四内联载荷全走 M-CAP 符号级登记面（现树零违规）。"""
    text = (REPO_ROOT / ".github" / "workflows" / "droid-task.yml").read_text(encoding="utf-8")
    owner = rules.resolve(".github/workflows/droid-task.yml")
    assert owner.surface == "module" and owner.id == "M-CAP"
    violations = guard.reference_violations(
        rules, REPO_ROOT, ".github/workflows/droid-task.yml", owner, text
    )
    assert [v for v in violations if v.rule == "unregistered-inline-payload-symbol"] == []


def test_inline_payload_unregistered_symbol_red(guard, rules):
    """负向红腿：未登记符号进内联 -c 载荷必红，点名目标模块与登记面。"""
    text = (
        (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        + "\n"
        + "wall-probe-step:\n"
        + "  runs-on: ubuntu-latest\n"
        + "  steps:\n"
        + "    - run: |\n"
        + "        RES=$(python3 -c '\n"
        + "        from infra_core.engine.inflight_cap import no_such_payload_symbol\n"
        + "        ')\n"
    )
    owner = rules.resolve(".github/workflows/ci.yml")
    violations = guard.reference_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", owner, text
    )
    hits = [v for v in violations if v.rule == "unregistered-inline-payload-symbol"]
    assert len(hits) == 1
    assert "no_such_payload_symbol" in hits[0].detail
    assert "src/infra_core/engine/inflight_cap.py" in hits[0].detail
    assert "M-CAP" in hits[0].detail


def test_inline_payload_module_level_entry_or_seam_not_covered(guard, rules):
    """收紧语义三面：模块级 api 条目、entry 面、direct_connection 缝均不放行载荷符号。

    M-CAP→M-CAP 同主（same-owner，import 判词放行的主腿）、api 模块级整面条
    （inflight_cap str 条目）与 M-EVO→M-CAP 缝（seam_allows 为真）三腿对载荷
    符号子句一律不放行——载荷消费唯一合法形态=符号级显式登记。
    """
    assert rules.seam_allows("M-EVO", "M-CAP"), "先决：该方向确有在册缝（收紧面才有意义）"
    cap_path = "src/infra_core/engine/inflight_cap.py"
    assert rules.api_symbols_for("M-CAP", cap_path), "先决：符号级登记面在册"
    for consumer, target, module in (
        ("M-EVO", ".github/workflows/evolution-scan.yml", "infra_core.engine.inflight_cap"),
        ("M-EVO", ".github/workflows/evolution-scan.yml", "infra_core.engine.evolution_scanner"),
    ):
        text = (
            "probe:\n"
            "  run: |\n"
            f"    OUT=$(python3 -c '\n"
            f"    from {module} import definitely_not_a_registered_symbol\n"
            "    ')\n"
        )
        owner = rules.resolve(target)
        assert owner.surface == "module" and owner.id == consumer, (target, owner)
        violations = guard.reference_violations(rules, REPO_ROOT, target, owner, text)
        hits = [v for v in violations if v.rule == "unregistered-inline-payload-symbol"]
        assert len(hits) == 1, (module, [v.rule for v in violations])
        assert "definitely_not_a_registered_symbol" in hits[0].detail


def test_root_doc_category_resolves(guard, rules):
    owner = rules.resolve("probe-root-note.md")
    assert owner.surface == "syszone"


def test_root_non_doc_unknown_stays_unresolved(guard, rules):
    owner = rules.resolve("probe-root-unknown.xyz")
    assert owner.surface == "unresolved"


def test_changes_mode_stdin_accepted(probe_tree: Path):
    """--changes - 走 stdin（CI 接线 F11 的对接形态预演）。"""
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), "--changes", "-"],
        cwd=probe_tree,
        input="M\tscripts/check_zero_red.sh\n",
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_no_mode_env_error():
    """三模式互斥必选：无模式 → argparse 错（退出码非 0 非 1）。"""
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode not in (0, 1)


# ---------------------------------------------------------------------------
# 性能（VAL-CROSS-002）：全仓 <30s；本地三次实测进 evidence
# ---------------------------------------------------------------------------


def test_full_repo_under_30s(probe_tree):
    import time

    worst = 0.0
    for _ in range(3):
        start = time.monotonic()
        code, out = _run_guard(probe_tree, "--full-repo")
        elapsed = time.monotonic() - start
        worst = max(worst, elapsed)
        assert code == 0, out
    assert worst < 30.0, f"全仓扫描最坏耗时 {worst:.2f}s ≥ 30s"


# ---------------------------------------------------------------------------
# CLI 参数自检（--references/--changes/--full-repo 互斥由 argparse 强制）
# ---------------------------------------------------------------------------


def test_mutually_exclusive_modes_rejected():
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), "--full-repo", "--references", "scripts/merge_board.sh"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode != 0


def test_probe_tree_fixture_has_no_tar_or_archive_dependency():
    """回归锁（CI 红修复）：探针基座构建零 tar／git archive 依赖。

    基座原以 `git archive HEAD | tar -x -` 解包；GNU tar（Linux runner）把裸 `-`
    操作数当成员名而非 stdin（bsdtar 才收 stdin 别名），CI 探针 fixture 全数
    setup 红。只扫 probe_tree fixture 函数体的字符串字面量，防回潮。
    """
    import ast

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    fixture = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "probe_tree"
    )
    literals = {
        node.value
        for node in ast.walk(fixture)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    offenders = sorted(literals & {"tar", "-x", "archive"})
    assert offenders == [], f"探针基座不得依赖 tar/archive: {offenders}"


def test_guard_module_has_no_probe_side_effects():
    """守卫脚本本身零网络、零写盘副作用面（只读检查器纪律）。"""
    source = GUARD_PATH.read_text(encoding="utf-8")
    for banned in (
        "requests",
        "urllib.request",
        "socket",
        "open(...'w",
        "shutil.rmtree",
        "os.remove",
    ):
        assert banned not in source, f"守卫脚本不应包含 {banned}"


def test_guard_stdlib_only():
    """守卫依赖=stdlib＋仓内裸脚本单源（mission 纪律：无新第三方依赖）。

    B3 单源化适配：scripts/module_resolution.py 是仓内共享解析器（stdlib-only
    本体，与守卫同 scripts/ 平铺形态）——仓内裸脚本 import 不属第三方依赖面，
    与 sys.stdlib_module_names 一并放行；其自身 stdlib-only 由
    tests/test_api_b3_contract.py::test_shared_resolver_module_exists_and_stdlib_only 锁。
    """
    import ast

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


# ---------------------------------------------------------------------------
# python -c 引号体 import 判词（step5-M3 · VAL-M3-002 · 只增）
# ---------------------------------------------------------------------------


def test_quoted_payload_imports_captures_quoted_bodies(guard):
    """单/双引号体、换行起 import、载荷体缩进/复合语句形态全捕获；stdlib 载荷零仓内误捕。"""
    single = "x=$(python3 -c '\nimport os\nfrom pkg.mod import sym_a\n')"
    assert guard.quoted_payload_imports(single) == [
        ("os", (), False),
        ("pkg.mod", ("sym_a",), False),
    ]
    double = 'python3 -c "from pkg.mod import sym_b"'
    assert guard.quoted_payload_imports(double) == [("pkg.mod", ("sym_b",), False)]
    indented = (
        "run: |\n"
        "    R=$(python3 -c '\n"
        "        import json\n"
        "        try:\n"
        "            from pkg.mod import sym_c\n"
        "        except ImportError:\n"
        "            sym_c = None\n"
        "        ')\n"
    )
    assert [(m, s, star) for m, s, star in guard.quoted_payload_imports(indented) if s] == [
        ("pkg.mod", ("sym_c",), False)
    ]
    stdlib = "x=$(python3 -c 'import json,sys; print(json.load(sys.stdin))')"
    assert [(m, s, star) for m, s, star in guard.quoted_payload_imports(stdlib) if s or star] == []


def test_quoted_payload_unregistered_symbol_red(guard, rules):
    """负向红腿：未登记符号进引号体载荷必红，点名目标模块与符号级登记面。"""
    text = (
        (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        + "\n"
        + "wall-probe-step:\n"
        + "  runs-on: ubuntu-latest\n"
        + "  steps:\n"
        + "    - run: |\n"
        + "        R=$(python3 -c '\n"
        + "        import json\n"
        + "        from infra_core.engine.inflight_cap import no_such_quoted_probe_symbol\n"
        + "        ')\n"
    )
    owner = rules.resolve(".github/workflows/ci.yml")
    assert owner.surface == "module" and owner.id == "M-TIERS"
    violations = guard.reference_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", owner, text
    )
    hits = [v for v in violations if v.rule == "unregistered-quoted-payload-import"]
    assert len(hits) == 1, [v.rule for v in violations]
    assert "no_such_quoted_probe_symbol" in hits[0].detail
    assert "src/infra_core/engine/inflight_cap.py" in hits[0].detail
    assert "M-CAP" in hits[0].detail
    # 双判词并存锁（rebase 对平批）：同一未登记符号子句由 inline（VAL-M3-001，
    # 无 same-owner 豁免）与 quoted（VAL-M3-002）两判词各执法一次——合计两条
    # 违规、每判词恰一条；每判词自身对同一载荷 import 不重复执法（合并去重锁）。
    inline_hits = [v for v in violations if v.rule == "unregistered-inline-payload-symbol"]
    assert len(inline_hits) == 1, [v.rule for v in violations]
    assert len(violations) == 2, [v.rule for v in violations]


def test_quoted_payload_registered_symbol_green(guard, rules):
    """正向绿腿：登记符号（M-CAP 符号级面六符号）走引号体载荷零违规。"""
    text = (
        (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        + "\n"
        + "wall-probe-step3:\n"
        + "  runs-on: ubuntu-latest\n"
        + "  steps:\n"
        + "    - run: |\n"
        + "        R=$(python3 -c '\n"
        + "        from infra_core.engine.inflight_cap import extract_infra_ids\n"
        + "        ')\n"
    )
    owner = rules.resolve(".github/workflows/ci.yml")
    violations = guard.reference_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", owner, text
    )
    assert violations == [], [v.rule for v in violations]


def test_quoted_payload_bare_import_keeps_module_level_verdict(guard, rules):
    """整面形态零削弱：载荷裸 import 登记模块面维持既有整面判定（绿对照）。"""
    text = (
        (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        + "\n"
        + "wall-probe-step4:\n"
        + "  runs-on: ubuntu-latest\n"
        + "  steps:\n"
        + "    - run: |\n"
        + "        R=$(python3 -c 'import infra_core.engine.inflight_cap; print(infra_core.engine.inflight_cap)')\n"
    )
    owner = rules.resolve(".github/workflows/ci.yml")
    violations = guard.reference_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", owner, text
    )
    assert violations == [], [v.rule for v in violations]


def test_quoted_payload_module_level_face_does_not_cover_symbols(guard, rules):
    """收紧语义：模块级 api 条目／entry 门面／接缝不放行载荷符号子例（§3.3 口径）。

    M-CAP api 键 str 条目 infra_core.engine.inflight_cap（整面授权）对直接
    import 的任意符号子句放行——载荷消费不受此整面掩护，唯一合法形态=符号级
    登记。M-TIERS→M-CAP 无缝（先决核验），entry 门面在目标侧照旧不查。
    """
    assert not rules.seam_allows("M-TIERS", "M-CAP"), "先决：消费方→目标无在册缝（收紧面才有意义）"
    assert rules.api_kinds(
        "M-CAP", "infra_core.engine.inflight_cap", "src/infra_core/engine/inflight_cap.py"
    ) & {"module"}, "先决：模块级整面条目在册（直接 import 同符号绿＝对照面）"
    text = (
        "probe:\n"
        "  run: |\n"
        "    OUT=$(python3 -c '\n"
        "    from infra_core.engine.inflight_cap import definitely_not_a_registered_symbol\n"
        "    ')\n"
    )
    owner = rules.resolve(".github/workflows/ci.yml")
    violations = guard.reference_violations(
        rules, REPO_ROOT, ".github/workflows/ci.yml", owner, text
    )
    hits = [v for v in violations if v.rule == "unregistered-quoted-payload-import"]
    assert len(hits) == 1
    assert "definitely_not_a_registered_symbol" in hits[0].detail
    assert "symbol-level registration" in hits[0].detail


def test_quoted_payload_real_tree_zero_false_positives(guard, rules):
    """零误伤绿腿：真树全仓守卫语义（--full-repo 判定循环）违规=0（41 处现状）。"""
    with tree_probe_lock():
        report = guard.evaluate_full_repo(rules, REPO_ROOT)
    quoted = [v for v in report.violations if v.rule == "unregistered-quoted-payload-import"]
    assert quoted == []


def test_quoted_payload_rule_name_added_only(guard):
    """判词字面与既有九判词零碰撞（只增不改）。"""
    legacy = {
        guard.RULE_UNREGISTERED,
        guard.RULE_BOUNDARY,
        guard.RULE_DIRECT_IMPORT,
        guard.RULE_PATH_ANCHOR,
        guard.RULE_EVENT,
        guard.RULE_ARTIFACT,
        guard.RULE_STATE,
        guard.RULE_LOCAL_USES,
        guard.RULE_MIXED,
    }
    assert guard.RULE_QUOTED_PAYLOAD == "unregistered-quoted-payload-import"
    assert guard.RULE_QUOTED_PAYLOAD not in legacy
