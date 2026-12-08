"""Scrutiny r1 缺陷修复批回归锁（RPACK-1 ＋ RPACK-2，PR #894 引入缺陷）。

RPACK-1：DUPLICATE 比较键必须是 Module 包裹形态（字节等价于历史
parse(unparse(node)) 键）。裸 dump 少了恒匹配的 9 字符包裹，抬不动也压不下
两侧共同前缀，SequenceMatcher.ratio() 随之漂移——0.80 阈值缘附近的同名对
会翻面（实证：wrapped 0.800358 报 1 条 vs 裸键 0.799856 报 0 条）。

RPACK-2：三个解析器（swallow AST / TODO tokenizer / duplicate extract）必须
消费原始源文本，splitlines() 输出只允许用于行切片。str.splitlines() 额外切
\\x0c/\\x0b/\\x85/U+2028/U+2029，而 CPython tokenizer 把这些当作普通空白——
解析 re-join 后的行会把其后所有 SILENT_SWALLOW/TODO 行号整体抬高。
"""

import ast
from difflib import SequenceMatcher
from pathlib import Path

import pytest

pytestmark = pytest.mark.security

from infra_core.packs.memory.hygiene import (
    SIMILARITY_THRESHOLD,
    audit_file,
    check_duplicates,
    check_todos,
    extract_functions_for_duplicate_check,
    scan_directory,
)

# ── RPACK-1 锚定对：wrapped 键过阈值、裸键落阈值下（已实测定位） ──

_HEAD = (
    "def twin_fn(data):\n"
    '    """Twin probe for the similarity threshold band."""\n'
    "    total = 0\n"
    "    seen = []\n"
    "    bucket = {}\n"
    "    for item in data:\n"
    "        if item is None:\n"
    "            continue\n"
    "        key = str(item).strip().lower()\n"
    "        if key in seen:\n"
    "            continue\n"
    "        seen.append(key)\n"
    "        total += len(key)\n"
    "        bucket[key] = total\n"
)

_TAIL = (
    "    if total > 100:\n"
    "        total = total // 2\n"
    "    else:\n"
    "        total = total + 7\n"
    "    return total, seen\n"
)


def _region_a(n: int) -> str:
    return "".join(
        f"    buf_a_{i} = (total * {i} + len(seen)) % 65521\n    total = (total + buf_a_{i}) % 65521\n"
        for i in range(n)
    )


def _blob_b(m: int) -> str:
    out = []
    for i in range(m):
        out.append(f"    zz_{i} = acc + 41 * {i} - 7\n    acc = zz_{i} // 3 + cap\n")
    out.append("    cap = acc + 1\n")
    return "".join(out)


_A_SRC = _HEAD + _region_a(10) + _TAIL
# B = A 的同构体＋尾部一小块异构语句：单字符级调参钉住阈值缘
# （wrapped ratio 0.800358 ≥ 0.80；裸 ratio 0.799856 < 0.80）。
_B_SRC = _HEAD + _region_a(10) + _blob_b(8) + "    filler = acc + 13\n" + _TAIL


def _dump_keys(src: str) -> tuple[str, str]:
    fn = ast.parse(src).body[0]
    historical = ast.dump(ast.parse(ast.unparse(fn)), annotate_fields=False)
    bare = ast.dump(fn, annotate_fields=False)
    return historical, bare


def _straddle_ratios() -> tuple[float, float]:
    hist_a, bare_a = _dump_keys(_A_SRC)
    hist_b, bare_b = _dump_keys(_B_SRC)
    wrapped_ratio = SequenceMatcher(None, hist_a, hist_b).ratio()
    bare_ratio = SequenceMatcher(None, bare_a, bare_b).ratio()
    return wrapped_ratio, bare_ratio


class TestDuplicateKeyWrappedForm:
    """RPACK-1：比较键恢复 Module 包裹，检出集对阈值缘不翻面。"""

    def test_extracted_key_matches_historical_parse_unparse_form(self, tmp_path: Path) -> None:
        """生产提取器产出的键与历史 parse(unparse(node)) 键逐字节相等。"""
        src_a = tmp_path / "a.py"
        src_a.write_text(_A_SRC, encoding="utf-8")
        funcs = extract_functions_for_duplicate_check(src_a, tmp_path)
        assert len(funcs) == 1
        historical, _bare = _dump_keys(_A_SRC)
        assert funcs[0].ast_dump == historical

    def test_straddle_pair_reports_with_wrapped_key(self, tmp_path: Path) -> None:
        """0.80 缘上同名对必须报 DUPLICATE（裸键形态下该对静默）。

        缘对构造经生产函数实证：wrapped ratio 过线、裸 ratio 落线之下——
        键退化为裸 dump 时本测试必红（回归牙齿对准比较键形态）。
        """
        wrapped_ratio, bare_ratio = _straddle_ratios()
        # 缘对自检：两侧确实骑在阈值两侧（构造漂移即测试失义，显式红）
        assert wrapped_ratio >= SIMILARITY_THRESHOLD > bare_ratio, (
            f"fixture drifted off the threshold edge: wrapped={wrapped_ratio:.6f} "
            f"bare={bare_ratio:.6f}"
        )

        src_a = tmp_path / "a.py"
        src_b = tmp_path / "b.py"
        src_a.write_text(_A_SRC, encoding="utf-8")
        src_b.write_text(_B_SRC, encoding="utf-8")
        funcs = extract_functions_for_duplicate_check(src_a, tmp_path)
        funcs += extract_functions_for_duplicate_check(src_b, tmp_path)
        findings = check_duplicates(funcs)
        assert len(findings) == 1, (
            f"straddle pair must be reported with the wrapped key; got {findings}"
        )


# ── RPACK-2 锚定文件：0x0c（form feed）在列 0，其后吞错行号不得抬升 ──

_FF_SRC = (
    "def before_ff():\n"
    "    pass\n"
    "\n"
    "\x0c\n"
    "def after_ff():\n"
    "    try:\n"
    "        pass\n"
    "    except Exception:\n"
    "        pass\n"
)
# tokenizer 口径：except 行 = 原文第 8 行（\x0c 是普通空白，不产生新行）。
_EXCEPT_LINE = 8
# splitlines 口径（缺陷形态）：\x0c 自成一行，except 行被抬到第 9 行。


def _write_ff_file(tmp_path: Path) -> Path:
    target = tmp_path / "with_ff.py"
    target.write_text(_FF_SRC, encoding="utf-8")
    return target


class TestParserConsumesRawSource:
    """RPACK-2：原始源直传解析器，splitlines 只做行切片。"""

    def test_silent_swallow_location_uses_tokenizer_line_model(self, tmp_path: Path) -> None:
        """列 0 form feed 后的吞错，行号必须按 tokenizer 口径（不抬升）。"""
        target = _write_ff_file(tmp_path)
        findings = audit_file(target, tmp_path)
        assert len(findings) == 1
        assert findings[0]["location"].endswith(f"::L{_EXCEPT_LINE}"), (
            f"SILENT_SWALLOW location must use the tokenizer line model "
            f"(L{_EXCEPT_LINE}); got {findings[0]['location']}"
        )

    def test_scan_directory_locations_unshifted_after_form_feed(self, tmp_path: Path) -> None:
        """目录扫描路径（生产主消费面）同口径：行号不因 \\x0c 抬升。"""
        _write_ff_file(tmp_path)
        findings = scan_directory(tmp_path, tmp_path)
        swallow = [f for f in findings if f["rule_id"] == "SILENT_SWALLOW"]
        assert len(swallow) == 1
        assert swallow[0]["location"].endswith(f"::L{_EXCEPT_LINE}")

    def test_todo_line_numbers_unshifted_after_form_feed(self, tmp_path: Path) -> None:
        """TODO tokenizer 面同口径：\\x0c 后的 TODO 行号不抬升。"""
        target = tmp_path / "todo_ff.py"
        target.write_text(
            "x = 1\n\x0c\n# TODO without any issue reference\n",
            encoding="utf-8",
        )
        findings = check_todos(target, "todo_ff.py")
        assert len(findings) == 1
        assert findings[0]["location"].endswith("::L3"), (
            f"TODO location must use the tokenizer line model (L3); got {findings[0]['location']}"
        )


def _legacy_rejoin_audit(target: Path, tmp_path: Path):
    """缺陷形态直调：显式传 splitlines 行（不带原始源）→ 走 re-join 兜底。"""
    lines = target.read_text(encoding="utf-8").splitlines()
    return audit_file(target, tmp_path, source_lines=lines)


class TestStandaloneFallbackKeepsHistoricalShape:
    """只传行的独立调用面保持历史 re-join 行为（接口兼容，非主消费面）。"""

    def test_lines_only_caller_rejoins(self, tmp_path: Path) -> None:
        target = _write_ff_file(tmp_path)
        findings = _legacy_rejoin_audit(target, tmp_path)
        # re-join 形态把 \x0c 折成空行——except 行号抬 1（历史口径保留）
        assert len(findings) == 1
        assert findings[0]["location"].endswith(f"::L{_EXCEPT_LINE + 1}")
