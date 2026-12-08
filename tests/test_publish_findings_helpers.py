"""Regression lock for the publish_findings capture_run dedup (INFRA-1460).

Nested ``capture_run`` fakes for ``subprocess.run`` were copy-pasted across
test_publish_findings_baseline.py (six copies) and
test_publish_findings_blocking_exit.py, which fired
CODE_HYGIENE_DUPLICATE_BLOCK (#398 cluster, #524 cross-file). They now share
tests/publish_findings_helpers.post_body_recorder. This module fails if a
consumer regrows a local copy or drops the shared import, and pins the
recorder's POST filtering that those suites depend on.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from tests.publish_findings_helpers import post_body_recorder

TESTS_DIR = Path(__file__).resolve().parent
CONSUMERS = (
    "test_publish_findings_baseline.py",
    "test_publish_findings_blocking_exit.py",
)


def _module_tree(name: str) -> ast.Module:
    return ast.parse((TESTS_DIR / name).read_text(encoding="utf-8"))


def _post(path: str) -> list[str]:
    return ["gh", "api", "--method", "POST", path]


def _payload(body: str) -> bytes:
    return json.dumps({"body": body}).encode()


@pytest.mark.parametrize("module", CONSUMERS)
def test_consumer_has_no_local_capture_run(module: str) -> None:
    defined = {
        node.name
        for node in ast.walk(_module_tree(module))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert "capture_run" not in defined, f"{module} redefines a local capture_run"


@pytest.mark.parametrize("module", CONSUMERS)
def test_consumer_imports_shared_recorder(module: str) -> None:
    imported: set[str] = set()
    for node in ast.walk(_module_tree(module)):
        if isinstance(node, ast.ImportFrom) and node.module == "tests.publish_findings_helpers":
            imported.update(alias.name for alias in node.names)
    assert "post_body_recorder" in imported, f"{module} must import post_body_recorder"


def test_recorder_keeps_only_issue_posts_by_default() -> None:
    bodies, fake_run = post_body_recorder()
    fake_run(_post("repos/o/r/issues/1/comments"), input=_payload("summary"))
    fake_run(_post("repos/o/r/pulls/1/comments"), input=_payload("inline"))
    fake_run(["gh", "api", "repos/o/r/issues/1/comments"], input=_payload("get"))
    assert bodies == ["summary"]


def test_recorder_any_post_mode_records_every_post_in_order() -> None:
    bodies, fake_run = post_body_recorder(issues_only=False)
    fake_run(_post("repos/o/r/pulls/1/comments"), input=_payload("inline"))
    fake_run(_post("repos/o/r/issues/1/comments"), input=_payload("summary"))
    fake_run(["gh", "api", "repos/o/r/issues/1/comments"])
    assert bodies == ["inline", "summary"]


def test_recorder_returns_empty_stdout() -> None:
    _, fake_run = post_body_recorder()
    assert fake_run(["gh", "api", "user"]).stdout == b""
