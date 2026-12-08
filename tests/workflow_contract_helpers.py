"""Shared workflow-contract test helpers (INFRA-1396 dedup).

INFRA-1396: '_load_workflow' / '_get_triggers' had 96% AST similarity between
test_release_announce_contract.py and test_infra_watch_contract.py. Both loaded a
workflow YAML (fail if missing, assert mapping) and normalized the 'on:' block.

Consolidated here; each contract module passes its own WORKFLOW_PATH.
Public test names and assertions are preserved. Both origin suites were later
converted to retirement locks and stopped importing (release-announce #642,
infra-watch #647 件2/A3); the loader remains for the retirement-converted and
newer contract suites (test_infra_watch_contract.py keeps the shared-import
surface as a retirement-lock assertion, test_runner_image_pin_sentinel_contract.py
as the de facto fourth consumer by imports).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml


def load_workflow(path: Path) -> dict[str, Any]:
    """Load and parse a workflow YAML file, failing loudly if absent or malformed."""
    if not path.exists():
        pytest.fail(f"{path.name} not found at {path}")
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), f"{path.name} must be a YAML mapping"
    return doc


def get_triggers(wf: dict[str, Any]) -> dict[str, Any]:
    """Extract trigger events. YAML parses 'on:' as boolean True key."""
    triggers = wf.get(True, wf.get("on", {}))
    if triggers is None:
        return {}
    if isinstance(triggers, str):
        return {triggers: None}
    if isinstance(triggers, list):
        return {t: None for t in triggers}
    return triggers
