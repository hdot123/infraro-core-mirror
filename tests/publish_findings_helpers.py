"""Shared publish_findings test helpers (INFRA-1460 dedup).

A nested ``capture_run(cmd, **kwargs)`` fake for ``subprocess.run`` was copied
into many tests in test_publish_findings_baseline.py and
test_publish_findings_blocking_exit.py (CODE_HYGIENE_DUPLICATE_BLOCK). Every
copy recorded the JSON ``body`` of ``gh api --method POST`` calls and returned
``MagicMock(stdout=b"")``; the only variation was whether the POST also had to
target an ``/issues/`` path.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any
from unittest.mock import MagicMock


def post_body_recorder(*, issues_only: bool = True) -> tuple[list[str], Callable[..., MagicMock]]:
    """Return ``(bodies, fake_run)`` for patching ``subprocess.run``.

    ``fake_run`` appends the ``body`` of each matching POST to ``bodies`` in call
    order and returns ``MagicMock(stdout=b"")`` for every call. With
    ``issues_only=False`` any POST is recorded, not just ``/issues/`` ones.
    """
    bodies: list[str] = []

    def fake_run(cmd: list[str], **kwargs: Any) -> MagicMock:
        if "--method" in cmd and "POST" in cmd and (not issues_only or "/issues/" in " ".join(cmd)):
            bodies.append(json.loads(kwargs["input"].decode())["body"])
        return MagicMock(stdout=b"")

    return bodies, fake_run
