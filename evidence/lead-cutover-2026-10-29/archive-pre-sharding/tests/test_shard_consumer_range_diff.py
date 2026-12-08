"""v2 双格式 shard 条目消费端契约（VAL-SHARD-002 / VAL-SHARD-002b）。

覆盖面：
1. filter_shard_diff.py 单元契约：双格式解析（字符串=全文件、对象全文件=
   等价字符串、对象区间=过滤）、区间边界（跨区间 finding 不重不漏、区间内
   无变更→空 diff、非法区间/非法条目→全文件回退、删除文件全文件回退）、
   hunk 头 @@ +c,d 绝对行号逐字节保留（findings 行锚/dedup/baseline 依赖）。
2. run_shard.sh 文本契约：双格式 jq 解析表达式、过滤器接线、prompt 行段
   范围说明 + 「findings 必须锚定区间内」注入、中间文件清理。
3. droid-review-shards.yml 注入链路：toJson(matrix.shard.files) 直传
   （对 v2 对象格式与旧字符串格式均透明）+ run_shard.sh 引擎副本执行。
4. 行锚契约：过滤后 diff 的新侧行号集 == 区间内实际变更行号集（跨区间边界
   同一 hunk 不产生重复行、不丢行）。

对现行 planner 字符串输出零行为变化是本 feature 的现网安全前提：
无区间条目时 filter_diff 逐字节直返，run_shard.sh 的 diff/prompt 出口不变。
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review"
ENGINE_RUN_SHARD = ENGINE_DIR / "run_shard.sh"
ENGINE_FILTER = ENGINE_DIR / "filter_shard_diff.py"
SHARDS_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-review-shards.yml"


def _load_filter_module():
    spec = importlib.util.spec_from_file_location("filter_shard_diff", ENGINE_FILTER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


filter_mod = _load_filter_module()


def _hunk_header(new_start: int, new_count: int, old_start: int = 1, old_count: int = 0) -> str:
    return f"@@ -{old_start},{old_count} +{new_start},{new_count} @@"


def _full_diff(hunks: list[str], path: str = "big.py") -> str:
    header = (
        f"diff --git a/{path} b/{path}\nindex 1111111..2222222 100644\n--- a/{path}\n+++ b/{path}\n"
    )
    return header + "".join(hunks)


# ════════════════════════════════════════════════════════════════════════
# Part 1: filter_shard_diff 单元契约
# ════════════════════════════════════════════════════════════════════════


class TestParseRanges:
    def test_string_entries_yield_no_ranges(self):
        assert filter_mod.parse_ranges(json.dumps(["a.py", "b.py"])) == {}

    def test_object_entry_without_ranges_is_whole_file(self):
        assert filter_mod.parse_ranges(json.dumps([{"path": "a.py"}])) == {}

    def test_object_entry_with_ranges_parsed(self):
        out = filter_mod.parse_ranges(
            json.dumps([{"path": "a.py", "ranges": [[1, 400], [401, 770]]}])
        )
        # 相邻区间合并为单一 span：保留语义（并集）等价，且保证 hunk 内
        # 拼接不产生重复行；disjoint 区间保持分离
        assert out == {"a.py": [(1, 770)]}
        out2 = filter_mod.parse_ranges(
            json.dumps([{"path": "b.py", "ranges": [[1, 400], [500, 770]]}])
        )
        assert out2 == {"b.py": [(1, 400), (500, 770)]}

    def test_mixed_double_format(self):
        out = filter_mod.parse_ranges(
            json.dumps(["keep.py", {"path": "a.py", "ranges": [[1, 10]]}])
        )
        assert out == {"a.py": [(1, 10)]}

    def test_overlapping_and_adjacent_ranges_merged(self):
        out = filter_mod.parse_ranges(
            json.dumps([{"path": "a.py", "ranges": [[1, 100], [101, 200], [50, 150]]}])
        )
        assert out == {"a.py": [(1, 200)]}

    def test_invalid_ranges_fall_back_to_whole_file(self):
        for bad in ([[0, 5]], [[5, 3]], [["x", "y"]], [[1]], [[1, 2, 3]]):
            out = filter_mod.parse_ranges(json.dumps([{"path": "a.py", "ranges": bad}]))
            assert out == {}, f"ranges {bad} must fall back to whole file"

    def test_invalid_entry_shape_falls_back_to_whole_file(self):
        assert filter_mod.parse_ranges(json.dumps([{"ranges": [[1, 5]]}])) == {}
        assert filter_mod.parse_ranges('["a.py", {"path": 3, "ranges": [[1, 2]]}]') == {}

    def test_non_array_input_is_noop(self):
        assert filter_mod.parse_ranges('{"not": "an array"}') == {}


class TestFilterDiff:
    def test_no_ranges_returns_diff_byte_identical(self):
        d = _full_diff([_hunk_header(1, 2) + "\n+a\n+b\n"])
        assert filter_mod.filter_diff(d, {}) == d

    def test_range_intersecting_change_keeps_hunk_with_header_intact(self):
        d = _full_diff([_hunk_header(5, 2, old_start=5, old_count=1) + "\n+new5\n+new6\n old5\n"])
        out = filter_mod.filter_diff(d, {"big.py": [(1, 400)]})
        assert out == d
        assert "@@ -5,1 +5,2 @@" in out

    def test_range_without_changes_yields_empty_diff(self):
        d = _full_diff([_hunk_header(5, 2, old_start=5, old_count=1) + "\n+new5\n+new6\n"])
        out = filter_mod.filter_diff(d, {"big.py": [(1, 4)]})
        assert out == ""

    def test_new_side_line_numbering_is_head_absolute_across_filter(self):
        """跨区间边界同一 hunk：保留行的新侧行号与原 diff 完全一致（不重不漏）。"""
        hunk = _hunk_header(1, 5, old_start=1, old_count=3) + "\n+A1\n+A2\n ctx1\n+B4\n+B5\n"
        d = _full_diff([hunk])
        # 区间 [1,2] 与 [4,5]：+A1/A2 与 +B4/B5 保留，ctx1 落在 3（区间外）丢弃
        out = filter_mod.filter_diff(d, {"big.py": [(1, 2), (4, 5)]})
        assert "@@ -1,3 +1,5 @@" in out
        new_lines = [
            int(m.group(1))
            for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", out, re.M)
        ]
        assert new_lines == [1]
        assert "+A1" in out and "+A2" in out and "+B4" in out and "+B5" in out
        # 上下文行 ctx1（新侧行 3，区间外）被过滤
        assert " ctx1" not in out

    def test_spanning_finding_not_duplicated_across_adjacent_ranges(self):
        """同一 hunk 被相邻区间覆盖（[1,2]+[3,5]）→ 合并语义下不产生重复行。"""
        hunk = _hunk_header(1, 3, old_start=1, old_count=1) + "\n+X1\n+X2\n+X3\n"
        d = _full_diff([hunk])
        out = filter_mod.filter_diff(d, {"big.py": [(1, 2), (3, 5)]})
        assert out.count("+X1") == 1
        assert out.count("+X2") == 1
        assert out.count("+X3") == 1

    def test_out_of_range_hunks_dropped_header_and_all(self):
        d = _full_diff(
            [
                _hunk_header(1, 1, old_start=1, old_count=1) + "\n+early\n",
                _hunk_header(500, 1, old_start=500, old_count=1) + "\n+late\n",
            ]
        )
        out = filter_mod.filter_diff(d, {"big.py": [(1, 100)]})
        assert "+early" in out
        assert "+late" not in out
        assert "500" not in out

    def test_untouched_path_in_ranges_dict_stays_whole(self):
        d1 = _full_diff([_hunk_header(1, 1, old_start=1, old_count=1) + "\n+x\n"], "a.py")
        d2 = _full_diff([_hunk_header(9, 1, old_start=9, old_count=1) + "\n+y\n"], "b.py")
        out = filter_mod.filter_diff(d1 + d2, {"a.py": [(1, 100)]})
        assert "+x" in out
        assert "+y" in out  # b.py 无 ranges 键 → 全文件保留

    def test_deleted_file_block_has_no_new_side_and_survives(self):
        header = (
            "diff --git a/gone.py b/gone.py\ndeleted file mode 100644\n"
            "index 1111111..0000000\n--- a/gone.py\n+++ /dev/null\n"
        )
        body = _hunk_header(1, 0, old_start=1, old_count=2) + "\n-l1\n-l2\n"
        out = filter_mod.filter_diff(header + body, {"gone.py": [(1, 5)]})
        assert "-l1" in out and "-l2" in out

    def test_minus_only_outside_range_hunk_is_dropped(self):
        """回归（E2E 实证）：hunk 新侧行全在区间外时，仅 - 行不得构成保留
        理由（否则区间外变更以孤行 - 漏进行段 diff）。"""
        d = _full_diff([_hunk_header(2, 1, old_start=2, old_count=1) + "\n-line 2\n"])
        out = filter_mod.filter_diff(d, {"big.py": [(12, 20)]})
        assert out == ""
        # 区间相交时 - 行随 hunk 保留（删除侧上下文可见）
        d2 = _full_diff([_hunk_header(2, 1, old_start=2, old_count=1) + "\n-line 2\n"])
        out2 = filter_mod.filter_diff(d2, {"big.py": [(2, 2)]})
        assert "-line 2" in out2

    def test_mode_only_block_without_plus_line_survives(self):
        header = "diff --git a/sh b/sh\nold mode 100644\nnew mode 100755\n"
        out = filter_mod.filter_diff(header, {"sh": [(1, 5)]})
        assert "new mode 100755" in out

    def test_multiline_diff_roundtrip_preserves_interhunk_text(self):
        d = (
            _full_diff([_hunk_header(1, 1, old_start=1, old_count=1) + "\n+a\n"])
            + "\\ No newline at end of file\n"
        )
        out = filter_mod.filter_diff(d, {"big.py": [(1, 10)]})
        assert "\\ No newline at end of file" in out


# ════════════════════════════════════════════════════════════════════════
# Part 2: run_shard.sh 双格式解析 + prompt 注入文本契约
# ════════════════════════════════════════════════════════════════════════


class TestRunShardDoubleFormatContract:
    def test_jq_parse_extracts_path_from_both_formats(self):
        content = ENGINE_RUN_SHARD.read_text()
        assert 'def f: if type == "string" then . else (.path // "") end' in content, (
            "run_shard.sh 必须用双格式 jq 表达式提取文件路径（字符串=全文件，对象=path）"
        )

    def test_range_entries_tsv_extracted_and_cleaned(self):
        content = ENGINE_RUN_SHARD.read_text()
        assert "RANGE_ENTRIES_FILE" in content
        assert 'rm -f "$RANGE_ENTRIES_FILE"' in content, (
            "行段条目中间文件必须在 exec 前清理（机制存在性；行为面由端到端"
            " 测试断言 shard-0-range-entries.tsv 不残留兜底）"
        )

    def test_diff_filter_wired_with_whole_file_fallback(self):
        content = ENGINE_RUN_SHARD.read_text()
        assert "filter_shard_diff.py" in content, "行段 diff 过滤器必须接线"
        assert "fail toward more review" in content, (
            "过滤器故障必须回退整文件 diff（宁多审不漏审，绝不打红 shard）"
        )

    def test_prompt_injects_range_scope_and_anchoring_directive(self):
        """VAL-SHARD-002b：区间条目的 shard，prompt 含行段范围说明与锚定指令。"""
        content = ENGINE_RUN_SHARD.read_text()
        assert "RANGE_SCOPE_SECTION" in content
        assert "## Review scope: line ranges" in content
        assert "absolute line numbers in the PR head version" in content
        # bash 双引号串内反引号以 \` 转义（防命令替换）——匹配时容忍转义形态
        assert re.search(
            r"MUST anchor its \\?`line\\?` inside one of the listed ranges", content
        ), "prompt 必须含「findings 锚定区间内」硬约束（缓解层 1）"
        # 注入点在 prompt 构造段（heredoc 内），不触碰 shard-review-prompt.md 本体
        prompt_heredoc_start = content.index("cat > prompt.md << PROMPT_EOF")
        assert prompt_heredoc_start < content.index("${RANGE_SCOPE_SECTION}", prompt_heredoc_start)


# ════════════════════════════════════════════════════════════════════════
# Part 3: workflow 注入链路 + 端到端接缝（真实 bash + jq）
# ════════════════════════════════════════════════════════════════════════


class TestWorkflowInjectionChain:
    def test_matrix_files_tojson_unchanged(self):
        raw = SHARDS_WORKFLOW.read_text()
        assert "${{ toJson(matrix.shard.files) }}" in raw, (
            "注入链路保持 toJson 直传——对 v2 对象数组与旧字符串数组同样透明，无需改 workflow"
        )


class TestJqSeamExtraction:
    """真实 jq 双格式解析接缝（run_shard.sh 内嵌表达式逐字执行）。"""

    EXPR = 'def f: if type == "string" then . else (.path // "") end; .[] | f'

    def _run(self, payload: str) -> list[str]:
        r = subprocess.run(
            ["jq", "-r", self.EXPR],
            input=payload,
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        return [line for line in r.stdout.splitlines() if line]

    def test_string_array(self):
        assert self._run('["a.py","b.py"]') == ["a.py", "b.py"]

    def test_object_whole_file_entry(self):
        assert self._run('[{"path":"a.py"}]') == ["a.py"]

    def test_object_ranged_entry(self):
        assert self._run('[{"path":"a.py","ranges":[[1,400],[401,770]]}]') == ["a.py"]

    def test_mixed(self):
        out = self._run('["s.py",{"path":"o.py","ranges":[[1,5]]}]')
        assert out == ["s.py", "o.py"]


class TestRangeTsvSeam:
    """真实 jq 区间条目 TSV 提取接缝（run_shard.sh 内嵌表达式逐字执行）。"""

    EXPR = """
  def f:
    if type == "string" then empty
    elif (.ranges // [] | length) == 0 then empty
    else [(.path // ""), (.ranges | tostring)] | @tsv
    end;
  .[] | f"""

    def _run(self, payload: str) -> str:
        r = subprocess.run(
            ["jq", "-r", self.EXPR],
            input=payload,
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        return r.stdout

    def test_strings_produce_no_rows(self):
        assert self._run('["a.py","b.py"]') == ""

    def test_whole_file_object_produces_no_rows(self):
        assert self._run('[{"path":"a.py"}]') == ""

    def test_ranged_object_produces_path_and_ranges(self):
        out = self._run('[{"path":"a.py","ranges":[[1,400],[401,770]]}]')
        assert out == "a.py\t[[1,400],[401,770]]\n"


class TestFilterShardDiffCli:
    """CLI 形态接缝（run_shard.sh 调用形态：argv 传参，失败非零退出）。"""

    def _run_cli(self, diff_text: str, entries_rows: str, tmp_path: Path):
        full = tmp_path / "full.diff"
        out = tmp_path / "out.diff"
        tsv = tmp_path / "entries.tsv"
        full.write_text(diff_text, encoding="utf-8")
        tsv.write_text(entries_rows, encoding="utf-8")
        r = subprocess.run(
            ["python3", str(ENGINE_FILTER), str(full), str(out), str(tsv)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return r, (out.read_text(encoding="utf-8") if out.exists() else None)

    def test_ranged_entry_filters_unchanged_range_to_empty(self, tmp_path):
        d = _full_diff([_hunk_header(2, 1, old_start=2, old_count=1) + "\n+CHANGED\n"])
        r, out = self._run_cli(d, "big.py\t[[1,1]]\n", tmp_path)
        assert r.returncode == 0
        assert out == "", "区间内无变更 → 空 diff 属正常（不报错）"

    def test_ranged_entry_keeps_intersecting_change(self, tmp_path):
        d = _full_diff([_hunk_header(2, 1, old_start=2, old_count=1) + "\n+CHANGED\n"])
        r, out = self._run_cli(d, "big.py\t[[2,2]]\n", tmp_path)
        assert r.returncode == 0
        assert out == d

    def test_invalid_ranges_row_falls_back_to_whole_file(self, tmp_path):
        d = _full_diff([_hunk_header(2, 1, old_start=2, old_count=1) + "\n+CHANGED\n"])
        r, out = self._run_cli(d, "big.py\t[[5,3]]\n", tmp_path)
        assert r.returncode == 0
        assert out == d

    def test_empty_tsv_keeps_diff_untouched(self, tmp_path):
        d = _full_diff([_hunk_header(2, 1, old_start=2, old_count=1) + "\n+CHANGED\n"])
        r, out = self._run_cli(d, "", tmp_path)
        assert r.returncode == 0
        assert out == d


class TestRunShardEndToEndRanges:
    """真实 bash 端到端：对象条目解析 → 区间过滤 → 空 diff 出口（mock 场景）。"""

    def test_ranged_entry_whole_flow_via_bash_parse_segment(self, tmp_path):
        """用 bash 执行 run_shard.sh 的解析段表达式，验证双格式在真实 shell 面
        产出与 Python 过滤器一致的输入（jq 侧崩溃 → 空表回退全文件）。"""
        payload = json.dumps(
            [
                "plain.py",
                {"path": "big.py", "ranges": [[1, 400], [401, 770]]},
            ]
        )
        env = os.environ.copy()
        env["SHARD_FILES"] = payload
        files_expr = 'def f: if type == "string" then . else (.path // "") end; .[] | f'
        r = subprocess.run(
            ["bash", "-c", f"jq -r '{files_expr}' <<< \"$SHARD_FILES\""],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert r.returncode == 0
        assert r.stdout.splitlines() == ["plain.py", "big.py"]

    def test_filter_module_cli_rejects_missing_args(self):
        r = subprocess.run(
            ["python3", str(ENGINE_FILTER)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert r.returncode == 2


class TestCrossRangeAnchorContract:
    """VAL-SHARD-002 行锚契约：过滤后 diff 承载的 findings 行号 = head 绝对
    行号；跨区间边界的同一 finding 不重不漏（dedup 键与 adjudicated baseline
    的 head-absolute 语义对 filtered diff 保持）。

    直接复用 publish_findings 的真实 dedup 与 baseline 匹配逻辑（非复刻），
    锚定「消费端 diff 形态」到「发布端锚消费」的端到端一致性。
    """

    @pytest.fixture
    def publish_module(self):
        import sys

        if str(ENGINE_DIR) not in sys.path:
            sys.path.insert(0, str(ENGINE_DIR))
        import publish_findings

        return importlib.reload(publish_findings)

    def test_findings_from_adjacent_range_shards_dedupe_to_one(self, publish_module):
        """同一 head 绝对行号上的同一发现，被两个相邻区间 shard 各报一次 →
        dedup 键 (file, line, message) 命中，只保留一条。"""
        dup = {"severity": "P1", "file": "big.py", "line": 400, "message": "边界检查缺失"}
        findings = [dup, dict(dup)]
        merged = publish_module.deduplicate_findings(findings)
        assert len(merged) == 1
        assert merged[0]["line"] == 400

    def test_filtered_diff_new_side_lines_are_head_absolute(self):
        """@@ +c,d 头在过滤前后不变 → 发布端读到的行号语义（head 绝对）不变。"""
        # 旧侧 3 行（1-3），新侧 5 行（1-5）：+A1/A2 在 head 行 1-2，ctx 在 3，+B4/B5 在 4-5
        hunk = _hunk_header(1, 5, old_start=1, old_count=3) + "\n+A1\n+A2\n ctx\n+B4\n+B5\n"
        d = _full_diff([hunk])
        out = filter_mod.filter_diff(d, {"big.py": [(1, 2), (4, 5)]})
        m = re.search(r"^@@ -\d+(?:,\d+)? \+(\d+),(\d+) @@", out, re.M)
        assert m is not None
        assert (int(m.group(1)), int(m.group(2))) == (1, 5), (
            "+c,d 是 head 绝对行号事实源，过滤不得改写（dedup/baseline 依赖）"
        )

    def test_baseline_match_uses_head_absolute_line_unchanged_by_filter(
        self, publish_module, monkeypatch, tmp_path
    ):
        """区间过滤不改变 finding.line 的解析面：baseline ±radius 窗口匹配在
        过滤前后对同一 finding 行号同样命中（不因区间漂移误抑制/漏抑制）。"""
        head_lines = [f"head line {i}" for i in range(1, 11)]
        monkeypatch.setattr(
            publish_module, "_fetch_head_file_lines", lambda *a, **k: list(head_lines)
        )
        monkeypatch.setattr(
            publish_module,
            "_read_file_lines",
            lambda path: list(head_lines),
        )
        # 区间条目只影响 diff 形态；finding.line 仍是 head 绝对行号 5
        finding = {"severity": "P2", "file": "big.py", "line": 5, "message": "锚点窗口内发现"}
        entry = {
            "id": "e1",
            "path": "big.py",
            "anchor": "head line 5",
            "context_sha256": publish_module.adjudicated_context_hash(
                head_lines, 4, publish_module.DEFAULT_CONTEXT_RADIUS
            ),
            "severity": "P2",
            "adjudication_ref": "ref-1",
            "created_at": "2026-10-01",
            "expires_at": "2026-12-15",
            "finding_message_pattern": "锚点窗口内发现",
        }
        baseline = tmp_path / "baseline.json"
        baseline.write_text(json.dumps({"entries": [entry]}), encoding="utf-8")
        import sys

        monkeypatch.chdir(tmp_path)
        saved_cwd = sys.path.copy()
        sys.path.insert(0, str(ENGINE_DIR))
        try:
            active, suppressed, _ = publish_module.apply_adjudicated_baseline([finding], baseline)
        finally:
            sys.path[:] = saved_cwd
        assert suppressed and not active, (
            "过滤后 finding.line 仍为 head 绝对行号 → baseline 匹配行为与过滤前一致"
        )

    def test_adjacent_range_coverage_no_gap_no_dup(self):
        """区间条目（[1,2]+[3,5]）过滤后的保留行集 == 全文件 diff 保留行集
        （相邻区间合并语义下无 overlap、无 gap）。"""
        hunk = _hunk_header(1, 3, old_start=1, old_count=1) + "\n+X1\n+X2\n+X3\n"
        d = _full_diff([hunk])

        def new_side_lines(text: str) -> set[int]:
            # 微型 hunk 解析：@@ +c 后，+ 行占 head 行号 c+i（i 只按 +/上下文
            # 行递增；- 行与 \ No newline 不占新侧行号）
            lines = text.splitlines()
            hunk_idx = next(i for i, ln in enumerate(lines) if ln.startswith("@@"))
            m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", lines[hunk_idx])
            new_line = int(m.group(1))
            found: set[int] = set()
            for ln in lines[hunk_idx + 1 :]:
                if ln.startswith("@@"):
                    break
                if ln.startswith("-") or ln.startswith("\\"):
                    continue
                if ln.startswith("+"):
                    found.add(new_line)
                new_line += 1
            return found

        whole = new_side_lines(filter_mod.filter_diff(d, {}))
        split = new_side_lines(filter_mod.filter_diff(d, {"big.py": [(1, 2), (3, 5)]}))
        assert whole == {1, 2, 3}
        assert split == whole, "跨区间边界：不重不漏（并集 = 全文件变更行集）"


# ════════════════════════════════════════════════════════════════════════
# Part 4: run_shard.sh 真实 bash 端到端（对象条目 → 过滤 diff → prompt 注入）
# ════════════════════════════════════════════════════════════════════════

FAKE_DROID_SUCCESS = r"""#!/usr/bin/env python3
import json, os, shutil, sys

args = sys.argv[1:]
if "--version" in args:
    print("droid 0.201.0")
    sys.exit(0)
# 把收到的 prompt 复制到捕获路径（stdout 必须保持纯 findings JSON）
for i, a in enumerate(args):
    if a == "-f" and os.environ.get("FAKE_DROID_PROMPT_CAPTURE"):
        shutil.copyfile(args[i + 1], os.environ["FAKE_DROID_PROMPT_CAPTURE"])
        break
print(json.dumps({"shard_id": 0, "findings": []}))
sys.exit(0)
"""


def _repo_with_two_changes(head: Path, git_cfg: Path) -> tuple[str, str]:
    """30 行文件，head 侧改第 2 行与第 25 行（两处 hunk，中间无变更）。"""
    from tests.shard_sandbox_helpers import run_isolated_git

    ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
    run_isolated_git(head, git_cfg, "init", "-q")
    (head / "f.py").write_text("".join(f"line {i}\n" for i in range(1, 31)), encoding="utf-8")
    run_isolated_git(head, git_cfg, "add", "f.py")
    run_isolated_git(head, git_cfg, *ident, "commit", "-qm", "base")
    base_sha = run_isolated_git(head, git_cfg, "rev-parse", "HEAD")
    lines = (head / "f.py").read_text(encoding="utf-8").splitlines()
    lines[1] = "line 2 CHANGED"
    lines[24] = "line 25 CHANGED"
    (head / "f.py").write_text("\n".join(lines) + "\n", encoding="utf-8")
    run_isolated_git(head, git_cfg, *ident, "commit", "-am", "head")
    head_sha = run_isolated_git(head, git_cfg, "rev-parse", "HEAD")
    return base_sha, head_sha


class TestRunShardE2ERangedEntries:
    @pytest.fixture
    def e2e_ws(self, tmp_path):
        ws = tmp_path / "ws"
        (ws / ".github" / "review").mkdir(parents=True)
        (ws / ".github" / "review" / "shard-review-prompt.md").write_text(
            "You are reviewing a shard. Return only valid JSON.\n", encoding="utf-8"
        )
        head = ws / "head-src"
        head.mkdir()
        git_cfg = tmp_path / "git-config"
        git_cfg.write_text("", encoding="utf-8")
        base_sha, head_sha = _repo_with_two_changes(head, git_cfg)
        fakebin = ws / "fakebin"
        fakebin.mkdir()
        droid = fakebin / "droid"
        droid.write_text(FAKE_DROID_SUCCESS, encoding="utf-8")
        droid.chmod(0o755)
        sessions = tmp_path / "sessions"
        sessions.mkdir()
        return SimpleNamespace(
            ws=ws,
            head=head,
            base_sha=base_sha,
            head_sha=head_sha,
            git_cfg=git_cfg,
            sessions=sessions,
        )

    def _run(self, ns: SimpleNamespace, shard_files: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env.update(
            {
                "GITHUB_WORKSPACE": str(ns.ws),
                "SHARD_ID": "0",
                "SHARD_FILES": shard_files,
                "BASE_REF": ns.base_sha,
                "HEAD_REF": ns.head_sha,
                "MERGE_BASE": ns.base_sha,
                "RUN_ID": "888000",
                "FACTORY_SESSIONS_DIR": str(ns.sessions),
                "GIT_CONFIG_GLOBAL": str(ns.git_cfg),
                "GIT_CONFIG_SYSTEM": str(ns.git_cfg),
                "FAKE_DROID_PROMPT_CAPTURE": str(ns.ws / "captured-prompt.md"),
                "PATH": f"{ns.ws / 'fakebin'}:{env['PATH']}",
                "PYTHONPATH": str(REPO_ROOT / "src") + os.pathsep + env.get("PYTHONPATH", ""),
            }
        )
        return subprocess.run(
            ["bash", str(ENGINE_RUN_SHARD)],
            cwd=str(ns.ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )

    def _prompt_of(self, ns: SimpleNamespace) -> str:
        return (ns.ws / "captured-prompt.md").read_text(encoding="utf-8")

    def test_ranged_entry_filters_diff_and_injects_scope(self, e2e_ws):
        """区间 [1,10]：第 25 行 hunk 被滤掉，第 2 行 hunk 保留；prompt 注入
        行段说明 + 锚定指令；findings 正常产出。"""
        r = self._run(e2e_ws, json.dumps([{"path": "f.py", "ranges": [[1, 10]]}]))
        assert r.returncode == 0, r.stderr
        diff_text = (e2e_ws.ws / "shard-0.diff").read_text(encoding="utf-8")
        assert "line 2 CHANGED" in diff_text
        assert "line 25 CHANGED" not in diff_text
        prompt = self._prompt_of(e2e_ws)
        assert "## Review scope: line ranges" in prompt
        assert "`f.py`: lines 1-10" in prompt
        assert "MUST anchor its `line` inside one of the listed ranges" in prompt
        assert "line 25 CHANGED" not in prompt
        findings = json.loads((e2e_ws.ws / "findings-shard-0.json").read_text(encoding="utf-8"))
        assert findings == {"shard_id": 0, "findings": []}
        assert not (e2e_ws.ws / "shard-0-range-entries.tsv").exists(), (
            "行段条目中间文件必须在 exec 前清理"
        )

    def test_ranged_entry_without_changes_yields_empty_diff_exit_zero(self, e2e_ws):
        """区间内无变更 → 空 diff → 正常空 findings 出口（不报错）。"""
        r = self._run(e2e_ws, json.dumps([{"path": "f.py", "ranges": [[12, 20]]}]))
        assert r.returncode == 0, r.stderr
        assert (
            not (e2e_ws.ws / "shard-0.diff").exists()
            or (e2e_ws.ws / "shard-0.diff").read_text(encoding="utf-8") == ""
        )
        findings = json.loads((e2e_ws.ws / "findings-shard-0.json").read_text(encoding="utf-8"))
        assert findings == {"shard_id": 0, "findings": []}

    def test_string_entry_diff_byte_identical_and_no_scope_section(self, e2e_ws):
        """字符串条目（现状行为）：diff 不被过滤，prompt 无行段小节。"""
        r = self._run(e2e_ws, json.dumps(["f.py"]))
        assert r.returncode == 0, r.stderr
        diff_text = (e2e_ws.ws / "shard-0.diff").read_text(encoding="utf-8")
        assert "line 2 CHANGED" in diff_text and "line 25 CHANGED" in diff_text
        prompt = self._prompt_of(e2e_ws)
        assert "## Review scope: line ranges" not in prompt
        assert "line 25 CHANGED" in prompt

    def test_object_whole_file_entry_equivalent_to_string_entry(self, e2e_ws):
        """对象全文件条目（无 ranges）与字符串条目 prompt 逐字节一致。"""
        r_str = self._run(e2e_ws, json.dumps(["f.py"]))
        prompt_str = self._prompt_of(e2e_ws)
        diff_str = (e2e_ws.ws / "shard-0.diff").read_text(encoding="utf-8")
        r_obj = self._run(e2e_ws, json.dumps([{"path": "f.py"}]))
        prompt_obj = self._prompt_of(e2e_ws)
        diff_obj = (e2e_ws.ws / "shard-0.diff").read_text(encoding="utf-8")
        assert r_str.returncode == r_obj.returncode == 0
        assert prompt_obj == prompt_str, "对象全文件条目必须与字符串条目完全等价"
        assert diff_obj == diff_str


class TestRound2ReviewFixes:
    """round-1 审查修复的回归锁（P1 splitlines / P2 \\ 标记 / P3 unescape）。"""

    def test_form_feed_in_changed_line_not_fragmented(self):
        """P1：含 \\f/\\v/\\u2028 等字符的变更行不得被切碎或静默丢弃。"""
        body = "+def a():\n+def b():\n+src = 1 \x0c 2\n"
        d = _full_diff([_hunk_header(1, 3, old_start=1, old_count=0) + "\n" + body])
        out = filter_mod.filter_diff(d, {"big.py": [(3, 3)]})
        # 行 3 在区间内：该行必须完整保留（含 \x0c），不得只余碎片
        assert "src = 1 \x0c 2" in out
        # 区间外行不得以碎片形式混入
        assert "-\x0c" not in out and "+\x0c" not in out

    def test_no_newline_marker_dropped_with_its_source_line(self):
        """P2：\\ No newline 标记不得重挂到被过滤掉的源行之后的保留行。"""
        # hunk：上下文 A（区间外）→ +E（区间外，文件末尾无换行标记）→ 上下文 B（区间内）
        d = _full_diff(
            [
                _hunk_header(1, 3, old_start=1, old_count=0)
                + "\n"
                + " A\n+E\n\\ No newline at end of file\n B\n"
            ]
        )
        out = filter_mod.filter_diff(d, {"big.py": [(3, 3)]})
        # +E 与其 \ 标记必须一起消失；保留的 B 行不得被谎称缺换行
        assert "+E\n" not in out
        assert "No newline" not in out
        assert " B\n" in out

    def test_no_newline_marker_kept_when_source_line_kept(self):
        d = _full_diff(
            [
                _hunk_header(1, 2, old_start=1, old_count=0)
                + "\n"
                + "+X\n\\ No newline at end of file\n"
            ]
        )
        out = filter_mod.filter_diff(d, {"big.py": [(1, 1)]})
        assert "+X\n" in out
        assert "\\ No newline at end of file\n" in out

    def test_parse_entries_tsv_unescapes_atshv_path(self):
        """P3：@tsv 转义路径（a\\b.py → a\b.py）还原后才能命中过滤键。"""
        tsv = "a\\\\b.py\t[[1,5]]\nplain.py\t[[1,2]]\n"
        out = filter_mod.parse_entries_tsv(tsv)
        assert out == {"a\\b.py": [(1, 5)], "plain.py": [(1, 2)]}

    def test_parse_entries_tsv_unescape_tab_escape(self):
        tsv = "x\\ty.py\t[[1,3]]\n"
        out = filter_mod.parse_entries_tsv(tsv)
        assert out == {"x\ty.py": [(1, 3)]}

    def test_filtered_diff_preserves_trailing_newline_fact(self):
        d = _full_diff([_hunk_header(1, 1, old_start=1, old_count=0) + "\n+a\n"])
        assert filter_mod.filter_diff(d, {"big.py": [(1, 1)]}) == d
        no_trailing = _full_diff([_hunk_header(1, 1, old_start=1, old_count=0) + "\n+a"])
        out = filter_mod.filter_diff(no_trailing, {"big.py": [(1, 1)]})
        assert out == no_trailing

    def test_parse_entries_tsv_nonlist_ranges_falls_back_to_whole_file(self):
        """round-2 P1：ranges 字段为非列表/空列表 → 该路径回退全文件而非零区间。"""
        for bad in ("42", "{}", '"x"', "[]"):
            out = filter_mod.parse_entries_tsv(f"big.py\t{bad}\n")
            assert out == {}, f"ranges {bad} must fall back to whole file, got {out}"

    def test_cli_preserves_lone_cr_bytes_in_content_lines(self, tmp_path):
        """round-2 P1：内容行含裸 \\r/CRLF 时不得被 universal newlines 翻译掉。"""
        import subprocess as sp

        full = tmp_path / "cr.diff"
        out = tmp_path / "out.diff"
        tsv = tmp_path / "e.tsv"
        diff_text = _full_diff(
            [_hunk_header(1, 2, old_start=1, old_count=0) + "\n+line1\r\n+line2\n"]
        )
        full.write_bytes(diff_text.encode("utf-8"))
        tsv.write_text("big.py\t[[1,2]]\n", encoding="utf-8")
        r = sp.run(
            ["python3", str(ENGINE_FILTER), str(full), str(out), str(tsv)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert r.returncode == 0, r.stderr
        data = out.read_bytes()
        # CRLF 行原样保留（\r 不丢、不成为假行界）
        assert b"+line1\r\n" in data
        assert b"+line2" in data

    def test_parse_entries_tsv_invalid_row_poisons_whole_path(self):
        """round-3 P1：同路径多行时任一坏行 → 整路径回退全文件（不留部分区间）。"""
        tsv = "a.py\t[[1,5]]\na.py\tnot-json\na.py\t[[10,20]]\n"
        out = filter_mod.parse_entries_tsv(tsv)
        assert out == {}, "invalid row must poison the whole path to whole-file fallback"

    def test_parse_entries_tsv_empty_list_row_poisons_whole_path(self):
        tsv = "a.py\t[]\na.py\t[[1,5]]\n"
        out = filter_mod.parse_entries_tsv(tsv)
        assert out == {}

    def test_parse_ranges_truthy_non_iterable_falls_back(self):
        """round-3 P2：ranges=5（truthy 非可迭代）→ 回退全文件而非 TypeError。"""
        out = filter_mod.parse_ranges(json.dumps([{"path": "a.py", "ranges": 5}]))
        assert out == {}
