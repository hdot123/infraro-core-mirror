"""Regression lock for the workflow-contract loader dedup (INFRA-1396 / INFRA-1397).

'_load_workflow' / '_get_triggers' were copied between
test_release_announce_contract.py and test_infra_watch_contract.py, which fired
CODE_HYGIENE_DUPLICATE_BLOCK (#336 / #337; #337 already reopened once on
regression). Both modules were converted to import from
tests/workflow_contract_helpers.py (#624, INFRA-1396).

Lock face (2026-11-12): the file has no direct consumer —
test_release_announce_contract.py retired its component with the push leg
(#642, rewritten as a retirement lock that shares nothing with this helper)
and test_infra_watch_contract.py retired with infra-watch.yml (#647 件2/A3,
same conversion). The consumer tuple is kept non-empty as a tripwire: it
performs one no-op validation pass over test_runner_image_pin_sentinel_contract.py
(the de facto fourth consumer by imports) and this module fails if the helper
API drifts in a way the sentinel contract suite would not catch, or if a
consumer regrows a local loader copy.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.workflow_contract_helpers import get_triggers, load_workflow

pytestmark = pytest.mark.schema

TESTS_DIR = Path(__file__).resolve().parent
# No direct consumers remain (both origin suites converted to retirement locks:
# release-announce #642, infra-watch #647 件2/A3). Kept non-empty as a tripwire:
# one no-op validation pass over the de facto fourth consumer by imports.
CONSUMERS = ("test_runner_image_pin_sentinel_contract.py",)
SHARED_NAMES = {"load_workflow", "get_triggers"}


def _module_tree(name: str) -> ast.Module:
    return ast.parse((TESTS_DIR / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("module", CONSUMERS)
def test_consumer_has_no_local_loader_copy(module: str) -> None:
    defined = {
        node.name
        for node in ast.walk(_module_tree(module))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    reintroduced = defined & {"_load_workflow", "_get_triggers", *SHARED_NAMES}
    assert not reintroduced, f"{module} redefines shared helpers: {sorted(reintroduced)}"


@pytest.mark.parametrize("module", CONSUMERS)
def test_consumer_imports_shared_helpers(module: str) -> None:
    imported: set[str] = set()
    for node in ast.walk(_module_tree(module)):
        if isinstance(node, ast.ImportFrom) and node.module == "tests.workflow_contract_helpers":
            imported.update(alias.name for alias in node.names)
    assert SHARED_NAMES <= imported, f"{module} must import {sorted(SHARED_NAMES)}"


@pytest.mark.parametrize(
    ("wf", "expected"),
    [
        ({True: {"push": None}}, {"push": None}),
        (
            {"on": {"schedule": [{"cron": "*/15 * * * *"}]}},
            {"schedule": [{"cron": "*/15 * * * *"}]},
        ),
        ({True: "workflow_dispatch"}, {"workflow_dispatch": None}),
        ({True: ["push", "release"]}, {"push": None, "release": None}),
        ({True: None}, {}),
        ({}, {}),
    ],
)
def test_get_triggers_normalizes_on_block(wf: dict, expected: dict) -> None:
    assert get_triggers(wf) == expected


def test_load_workflow_fails_on_missing_file(tmp_path: Path) -> None:
    with pytest.raises(pytest.fail.Exception, match="missing.yml not found"):
        load_workflow(tmp_path / "missing.yml")


def test_load_workflow_rejects_non_mapping(tmp_path: Path) -> None:
    path = tmp_path / "list.yml"
    path.write_text("- a\n- b\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="must be a YAML mapping"):
        load_workflow(path)
