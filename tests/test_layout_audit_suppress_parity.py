"""suppress 消费面双锁：复制函数 AST 体锁 + 键派生行为矩阵锁。
形态照 tests/test_board_sync_workflow.py::TestDocLaneMergeSkip 的双层锁。
"""

import ast
import inspect
import json
import textwrap
from pathlib import Path

import pytest

pytestmark = pytest.mark.schema
from infra_core.packs.memory.layout_audit import (
    _finding_is_suppressed,
)
from infra_core.packs.memory.layout_audit import (
    _is_suppression_expired as audit_expired,
)
from infra_core.packs.memory.layout_audit import (
    load_suppressions as audit_load,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SCANNER = REPO_ROOT / "src" / "infra_core" / "engine" / "evolution_scanner.py"


def _function_source_ast(fn) -> ast.FunctionDef:
    src = textwrap.dedent(inspect.getsource(fn))
    return ast.parse(src).body[0]


def _scanner_function_ast(name: str) -> ast.FunctionDef:
    tree = ast.parse(SCANNER.read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


class TestCopiedFunctionBodyParity:
    def test_load_suppressions_body_matches_evolution_scanner(self) -> None:
        assert ast.dump(_function_source_ast(audit_load)) == ast.dump(
            _scanner_function_ast("load_suppressions")
        )

    def test_is_suppression_expired_body_matches_evolution_scanner(self) -> None:
        assert ast.dump(_function_source_ast(audit_expired)) == ast.dump(
            _scanner_function_ast("_is_suppression_expired")
        )


class TestSuppressionMatchMatrix:
    def _engine_predicate(self):
        import sys

        engine_dir = str(REPO_ROOT / "src" / "infra_core" / "engine")
        if engine_dir not in sys.path:
            sys.path.insert(0, engine_dir)
        import evolution_scanner

        return evolution_scanner

    def _findings(self, scanner):
        mk = scanner.Finding
        # engine Finding 是 6 字段 dataclass（rule_id/severity/category/
        # description/location/evidence）；audit 侧用 kind.upper() + path 派生
        # 同键，两侧判定必须相等。
        return [
            mk("ROOT_DOCS_DIR", "P1", "root_pollution", "x", "docs", "x"),
            mk("ANOTHER_RULE", "P1", "root_pollution", "x", "other/path", "x"),
            mk("CURRENT_MEMORY", "P1", "direct_manage", "x", "memory", "x"),
        ]

    @pytest.mark.parametrize(
        "entry",
        [
            {"rule_id": "ROOT_DOCS_DIR", "location": "docs", "expires": "2099-12-31"},
            {"rule_id": "ROOT_DOCS_DIR", "location": "docs"},
            {"rule_id": "ROOT_DOCS_DIR", "location": "docs", "expires": "2000-01-01"},
            {"rule_id": "ROOT_DOCS_DIR", "location": "docs", "expires": "not-a-date"},
            {"rule_id": "*", "location": "*", "expires": "2099-12-31"},
            {"rule_id": "CURRENT_MEMORY", "location": "memory", "expires": "2099-12-31"},
            {"rule_id": "CURRENT_MEMORY", "location": "other", "expires": "2099-12-31"},
            {"rule_id": "NO_SUCH_RULE", "location": "docs", "expires": "2099-12-31"},
        ],
        ids=[
            "repo-real-unexpired",
            "no-expires-permanent",
            "expired",
            "malformed-expires",
            "wildcard",
            "derived-key",
            "location-mismatch",
            "rule-mismatch",
        ],
    )
    def test_expires_tristate_and_key_derivation_matrix(self, entry: dict) -> None:
        scanner = self._engine_predicate()
        for finding in self._findings(scanner):
            audit_verdict = _finding_is_suppressed(
                finding.severity, finding.rule_id.lower(), finding.location, [entry]
            )
            engine_verdict = scanner._matches_suppression(finding, entry)
            assert audit_verdict == engine_verdict, (
                f"finding={finding.kind}@{finding.path} entry={entry!r} 双拍判定漂移"
            )

    def test_repo_suppress_json_matrix_all_entries(self) -> None:
        scanner = self._engine_predicate()
        audit_entries = audit_load(REPO_ROOT)
        engine_entries = scanner.load_suppressions(REPO_ROOT)
        assert audit_entries == engine_entries
        assert len(audit_entries) == 4
        for finding in self._findings(scanner):
            assert _finding_is_suppressed(
                finding.severity, finding.rule_id.lower(), finding.location, audit_entries
            ) == any(scanner._matches_suppression(finding, e) for e in engine_entries)

    def test_load_suppressions_fail_open(self, tmp_path: Path) -> None:
        assert audit_load(tmp_path) == []
        (tmp_path / ".evolution").mkdir()
        (tmp_path / ".evolution" / "suppress.json").write_text("{broken", encoding="utf-8")
        assert audit_load(tmp_path) == []
        (tmp_path / ".evolution" / "suppress.json").write_text(
            json.dumps({"suppressed": "not-a-list"}), encoding="utf-8"
        )
        assert audit_load(tmp_path) == []

    def test_derived_key_is_kind_upper(self, tmp_path: Path) -> None:
        payload = {
            "suppressed": [
                {"rule_id": "ROOT_DOCS_DIR", "location": "docs", "expires": "2099-12-31"}
            ]
        }
        (tmp_path / "memory" / "system").mkdir(parents=True)
        (tmp_path / "docs").mkdir()
        (tmp_path / ".evolution").mkdir()
        (tmp_path / ".evolution" / "suppress.json").write_text(
            json.dumps(payload), encoding="utf-8"
        )
        from infra_core.packs.memory.layout_audit import audit_project_layout

        findings = audit_project_layout(tmp_path).findings
        assert not [f for f in findings if f.kind == "root_docs_dir"]
