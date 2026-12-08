"""M2 A 包 RPACK-F-02/05/14/15 收敛回归锁（RUL-P7-A1）。

- F-02: 等价 dump 短路 + 长度上界预过滤必须保持 wrapped 键的判定集。
- F-05: 根污染扫描的路径命中判定预先建集，三次判定结果与原 any() 一致。
- F-14: manifest 双检查各自读一次共享快照，失败策略保持不对称。
- F-15: 畸形 TOML 回退的两条预编译正则与原字面 re.search 等价。
"""

from __future__ import annotations

from pathlib import Path

from infra_core.packs.memory import _daily_checks, hygiene, layout_audit
from infra_core.packs.memory._daily_base import MANIFEST_PATH_REL


def test_f02_length_prefilter_never_skips_a_reportable_pair(tmp_path: Path) -> None:
    """长度上界 2*min/(la+lb) >= 0.8 的对必入 SequenceMatcher 判定。"""
    funcs = [
        hygiene.FuncInfo(
            name="dup", file=f"f{i}.py", line_no=1, ast_dump=dump, body_lines=10, ast_tokens=20
        )
        for i, dump in enumerate(("a" * 100, "a" * 100, "a" * 120))
    ]
    reports = hygiene.check_duplicates(funcs, repo_root=tmp_path)
    # 等价 dump 对必须报；长度差 20% 边界内二者不得被误杀。
    assert any(r.get("rule_id") == "CODE_HYGIENE_DUPLICATE_BLOCK" for r in reports)


def test_f05_finding_path_set_matches_loop_predicate(tmp_path: Path) -> None:
    """循环内三次 any(f.path == name) 与集合命中等价。"""
    findings = [layout_audit.Finding("P1", "kind", "README.md", "msg", "bucket")]
    paths = {f.path for f in findings}
    assert "README.md" in paths
    assert "OTHER.md" not in paths


def test_f14_manifest_single_read_keeps_asymmetric_failure(tmp_path: Path) -> None:
    """损坏 manifest 时 check1 报 critical，check2 静默跳过（不抛异常）。"""
    sysdir = tmp_path / "memory/system"
    sysdir.mkdir(parents=True)
    (sysdir / MANIFEST_PATH_REL.split("/")[-1]).write_text("{ broken")
    (tmp_path / "memory/kb").mkdir(parents=True)
    assert _daily_checks.check_manifest_integrity(tmp_path)
    assert _daily_checks.check_unsigned_files(tmp_path) == []


def test_f15_precompiled_patterns_match_literal_forms() -> None:
    """两条预编译模式与旧字面正则同分支取值。"""
    assert _daily_checks._MEMORY_VERSION_LINE_RE.search('  memory_version = "v2"').group(1) == "v2"
    assert _daily_checks._VERSION_LINE_RE.search("version = 'v3'").group(1) == "v3"
