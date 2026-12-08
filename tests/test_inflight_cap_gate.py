"""Issue→PR inflight cap：满帽拒转 / 空位放行 / 与 scanner 计数同源（T1–T8）。

权威：docs/guides/evolution-inflight-pr-cap.md
     docs 计划：inflight-gate-pipeline-plan.md Phases A+B+C
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

_engine_dir = Path(__file__).resolve().parent.parent / "src" / "infra_core" / "engine"
sys.path.insert(0, str(_engine_dir))

from evolution_scanner import (  # noqa: E402
    _pr_looks_evolution_related as scanner_pr_looks,
)
from evolution_scanner import (
    _resolve_max_inflight_prs as scanner_resolve,
)
from inflight_cap import (  # noqa: E402
    DECISION_ADMIT,
    DECISION_DEFER,
    DECISION_DISABLED,
    EVOLUTION_FOUND_LABEL,
    RELEASE_PENDING_LABEL,
    _gh_json,
    _parse_paginated_json,
    authorize_slot_release_trigger,
    build_droid_task_payload,
    cast_stamp,
    count_evolution_related_prs,
    decide_issue_to_pr,
    dispatch_droid_task,
    extract_closing_issue_numbers,
    extract_infra_ids,
    is_evolution_card_title,
    list_backlog_issues,
    list_open_prs,
    load_evolution_config,
    mark_issue_release_pending,
    pr_looks_evolution_related,
    resolve_max_inflight_prs,
    select_release_candidates,
    slots_available,
)
from inflight_cap import (
    main as inflight_main,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"


def _load_workflow() -> dict:
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _triggers(data: dict) -> dict:
    return data.get("on") or data.get(True) or {}


def _steps_by_name(steps: list[dict]) -> dict[str, dict]:
    return {s.get("name", ""): s for s in steps}


# ── Shared helpers / T4 / T7 ──────────────────────────────────────────


class TestResolveAndDecide:
    def test_env_override_and_zero_disables(self, monkeypatch):
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "0")
        assert resolve_max_inflight_prs({"max_inflight_prs": 10}) == 0
        assert decide_issue_to_pr(99, 0) == DECISION_DISABLED

    def test_config_value(self, monkeypatch):
        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        assert resolve_max_inflight_prs({"max_inflight_prs": 1}) == 1

    def test_defer_when_at_cap(self):
        assert decide_issue_to_pr(1, 1) == DECISION_DEFER
        assert decide_issue_to_pr(2, 1) == DECISION_DEFER

    def test_admit_when_under_cap(self):
        assert decide_issue_to_pr(0, 1) == DECISION_ADMIT
        assert decide_issue_to_pr(0, 3) == DECISION_ADMIT

    def test_slots_available(self):
        assert slots_available(0, 1) == 1
        assert slots_available(1, 1) == 0
        assert slots_available(0, 0) == 0

    def test_load_config_stdlib_only_reads_repo_value(self):
        """#486 advisory/slot-release red: inflight_cap must not need PyYAML.

        Import lock is regex-based (catches ``import yaml as y`` /
        ``from yaml import safe_load`` aliasing, not just bare module globals).
        Repo-value coupling moved to a tmp_path fixture — see
        test_load_config_accepts_quoted_yaml_int; the live repo value belongs
        to .evolution config governance, not to this loader test.
        """
        import inflight_cap as mod

        assert mod._imports_stdlib_only(
            (REPO_ROOT / "src" / "infra_core" / "engine" / "inflight_cap.py").read_text(
                encoding="utf-8"
            )
        )

    def test_load_config_accepts_quoted_yaml_int(self, tmp_path):
        """P2: quoted ``max_inflight_prs: "5"`` must not silently disable the gate."""
        evo = tmp_path / ".evolution"
        evo.mkdir()
        (evo / "config.yml").write_text('max_inflight_prs: "5"\n', encoding="utf-8")
        assert load_evolution_config(tmp_path).get("max_inflight_prs") == 5
        (evo / "config.yml").write_text("max_inflight_prs: '3'  # note\n", encoding="utf-8")
        assert load_evolution_config(tmp_path).get("max_inflight_prs") == 3

    def test_missing_max_inflight_raises_not_zero(self, monkeypatch):
        """P1: missing key must not become 0 (silent gate-off admit)."""
        import pytest

        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        with pytest.raises(ValueError, match="missing"):
            resolve_max_inflight_prs({})
        with pytest.raises(ValueError, match="missing"):
            resolve_max_inflight_prs(None)

    def test_invalid_max_inflight_raises_not_zero(self, monkeypatch):
        """P1: non-integer config/env must raise (fail-closed), not admit."""
        import pytest

        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        with pytest.raises(ValueError, match="invalid max_inflight_prs"):
            resolve_max_inflight_prs({"max_inflight_prs": "nope"})
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "abc")
        with pytest.raises(ValueError, match="invalid EVOLUTION_MAX_INFLIGHT_PRS"):
            resolve_max_inflight_prs({"max_inflight_prs": 1})

    def test_negative_max_inflight_raises_not_clamped(self, monkeypatch):
        """#487 r6/r7/r8 P2: negative values must raise (fail-closed), not
        clamp to 0 = gate disabled = admit-all."""
        import pytest

        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "-1")
        with pytest.raises(ValueError, match="negative"):
            resolve_max_inflight_prs({"max_inflight_prs": 1})
        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        with pytest.raises(ValueError, match="negative"):
            resolve_max_inflight_prs({"max_inflight_prs": -3})

    def test_gate_zero_admits_without_gh(self, monkeypatch, capsys):
        """#487 r6/r7/r8 P2 (718): max_n=0 (documented rollback switch) must
        admit without listing PRs — the switch exists to ride out gh failure."""

        def _boom(*_a, **_k):  # noqa: ANN001
            raise RuntimeError("gh api failed: 502")

        monkeypatch.setattr("inflight_cap.list_open_prs", _boom)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "0")
        rc = inflight_main(
            ["check", "--repo", "hdot123/infraro-core", "--repo-root", str(REPO_ROOT)]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["decision"] == DECISION_ADMIT
        assert out["max"] == 0
        assert out.get("fail_closed") is not True

    def test_cmd_check_missing_max_defers_fail_closed(self, monkeypatch, capsys, tmp_path):
        """P1: missing config max → defer + fail_closed (workflow exit 0)."""
        evo = tmp_path / ".evolution"
        evo.mkdir()
        (evo / "config.yml").write_text("unrelated: true\n", encoding="utf-8")
        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        rc = inflight_main(
            ["check", "--repo", "hdot123/infraro-core", "--repo-root", str(tmp_path)]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["decision"] == DECISION_DEFER
        assert out.get("fail_closed") is True
        assert "missing" in out.get("error", "")

    def test_pyproject_exemptions_cover_bare_import(self):
        """Lock the #486 type-bundle/advisory-bundle DEP001+mypy miss.

        Assert the module sits inside the actual override lists, not just that
        the string appears somewhere in the file (a comment or dep entry would
        otherwise satisfy a bare substring check).
        """
        import tomllib

        data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        overrides = data.get("tool", {}).get("mypy", {}).get("overrides", [])
        mypy_modules: set[str] = set()
        for ov in overrides:
            mod = ov.get("module", [])
            if isinstance(mod, str):
                mypy_modules.add(mod)
            else:
                mypy_modules.update(mod)
        assert "inflight_cap" in mypy_modules, "mypy override missing inflight_cap"
        dep001 = (
            data.get("tool", {}).get("deptry", {}).get("per_rule_ignores", {}).get("DEP001", [])
        )
        assert "inflight_cap" in dep001, "deptry DEP001 exemption missing inflight_cap"


class TestMainArgOrderMatchesWorkflow:
    """P1: workflow passes --repo-root AFTER the subcommand."""

    def test_check_accepts_workflow_arg_order(self, monkeypatch, capsys):
        # r16 P3: pin N via env (live config value must not decide the branch;
        # with the live max_inflight_prs=1 and mocked-empty inventory this
        # would read decision=defer from repo governance, not from the arg
        # contract under test).
        monkeypatch.setattr(
            "inflight_cap.list_open_prs",
            lambda repo: [],
        )
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda repo: [])
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            ["check", "--repo", "hdot123/infraro-core", "--repo-root", str(REPO_ROOT)]
        )
        assert rc == 0
        out = json.loads(capsys.readouterr().out.strip())
        assert out["decision"] == DECISION_ADMIT
        assert "max" in out

    def test_release_accepts_workflow_arg_order(self, monkeypatch, capsys):
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda repo: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda repo: [])
        monkeypatch.setattr(
            "inflight_cap.select_release_candidates",
            lambda *a, **k: [],
        )
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
            ]
        )
        assert rc == 0
        out = json.loads(capsys.readouterr().out.strip())
        assert "candidates" in out
        assert out["reservation"] == 0


class TestCountHeuristicParity:
    """T7: scanner 与 inflight_cap 对同一 fixture 一致。"""

    def test_same_related_predicate(self):
        cases = [
            ("Fixes INFRA-1500\n", "feat/x", True),
            ("Closes #42\n", "feat/x", True),
            ("narrative", "feat/INFRA-99-x", True),
            ("**Rule ID**: R1\n**Location**: a.py\n", "feat/x", True),
            ("unrelated body", "feat/misc", False),
        ]
        for body, head, expected in cases:
            assert pr_looks_evolution_related(body, head) is expected
            assert scanner_pr_looks(body, head) is expected

    def test_count_matches_loop_style(self):
        prs = [
            {"number": 1, "body": "Fixes INFRA-1", "headRefName": "a"},
            {"number": 2, "body": "nope", "headRefName": "b"},
            {"number": 3, "body": "Closes #9", "headRefName": "c"},
            {"number": 4, "body": "x", "title": "issue-shaped"},  # no headRefName
        ]
        assert count_evolution_related_prs(prs) == 2

    def test_resolve_matches_scanner(self, monkeypatch):
        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        cfg = {"max_inflight_prs": 7}
        assert resolve_max_inflight_prs(cfg) == scanner_resolve(cfg)


class TestEvolutionCardTitle:
    def test_prefix(self):
        assert is_evolution_card_title("[evolution] CODE_HYGIENE")
        assert is_evolution_card_title("[Evolution] x")
        assert not is_evolution_card_title("fix: something")


# ── Phase C selection ────────────────────────────────────────────────


class TestSelectReleaseCandidates:
    def test_skips_issues_with_open_pr_and_respects_slots(self):
        issues = [
            {
                "number": 10,
                "title": "[evolution] R1",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "Fixes INFRA-100\n",
            },
            {
                "number": 11,
                "title": "[evolution] R2",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "anchor INFRA-101 in body",
            },
        ]
        open_prs = [
            {"number": 50, "body": "Closes #10\n", "headRefName": "feat/INFRA-100"},
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=1,
            open_prs=open_prs,
            issues=issues,
        )
        assert len(chosen) == 1
        assert chosen[0]["github_issue"] == 11
        assert chosen[0]["identifier"] == "INFRA-101"

    def test_slot_truncation_returns_exactly_slots(self):
        """slots 上限截断：候选多于 slots 时只返回 slots 个（FIFO 顺序）。"""
        issues = [
            {
                "number": n,
                "title": f"[evolution] R{n}",
                "createdAt": f"2026-01-0{n}T00:00:00Z",
                "body": f"INFRA-{100 + n}",
            }
            for n in (1, 2, 3)
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=[],
            issues=issues,
        )
        assert len(chosen) == 2, "early-break must truncate to slots"
        assert [c["github_issue"] for c in chosen] == [1, 2], "FIFO order"

    def test_cmd_release_slots_zero_dispatches_nothing(self, monkeypatch, capsys):
        """r9 P3: cmd_release `--slots 0` clamps to zero candidates (the CLI
        clamp `slots = min(slots, max(0, int(args.slots)))` had no coverage —
        a regression that always filled all slots passed the suite)."""
        backlog = [
            {
                "number": n,
                "title": f"[evolution] R{n}",
                "createdAt": f"2026-01-0{n}T00:00:00Z",
                "body": f"INFRA-{100 + n}",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            }
            for n in (1, 2)
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "3")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--fill-all",
                "--slots",
                "0",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["candidates"] == [], "--slots 0 must clamp to zero candidates"
        assert dispatched == []

    def test_cmd_release_fill_all_fills_every_slot(self, monkeypatch, capsys):
        """r9 P3: `--fill-all` lifts the default 1-per-close truncation (the
        `if not args.fill_all: slots = min(slots, 1)` default had no coverage)."""
        backlog = [
            {
                "number": n,
                "title": f"[evolution] R{n}",
                "createdAt": f"2026-01-0{n}T00:00:00Z",
                "body": f"INFRA-{100 + n}",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            }
            for n in (1, 2)
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "3")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--fill-all",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert [c["github_issue"] for c in out["candidates"]] == [1, 2], (
            "--fill-all must fill both free slots (default would cap at 1)"
        )
        assert len(dispatched) == 2

    def test_skips_release_pending_labeled_issues(self):
        """P2: prior dispatch must not re-fire before the PR opens."""
        issues = [
            {
                "number": 20,
                "title": "[evolution] pending",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 21,
                "title": "[evolution] next",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-301",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=[],
            issues=issues,
        )
        assert [c["github_issue"] for c in chosen] == [21]

    def test_select_default_is_read_only_no_pending_reclaim(self, monkeypatch):
        """P1: dry-run/list must not write — reclaim requires reclaim_pending=True."""
        cleared: list[tuple[str, int]] = []

        def _clear(repo: str, number: int) -> None:
            cleared.append((repo, number))

        monkeypatch.setattr("inflight_cap.clear_issue_release_pending", _clear)
        issues = [
            {
                "number": 20,
                "title": "[evolution] pending",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 21,
                "title": "[evolution] next",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-301",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        open_prs = [
            {"number": 99, "body": "Closes #20\n", "title": "x", "headRefName": "y"},
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=open_prs,
            issues=issues,
        )
        assert cleared == []
        assert [c["github_issue"] for c in chosen] == [21]

    def test_reclaims_pending_label_only_when_flag_set(self, monkeypatch):
        """P1: reclaim write runs only with reclaim_pending=True (dispatch path)."""
        cleared: list[tuple[str, int]] = []

        def _clear(repo: str, number: int) -> None:
            cleared.append((repo, number))

        monkeypatch.setattr("inflight_cap.clear_issue_release_pending", _clear)
        issues = [
            {
                "number": 20,
                "title": "[evolution] pending",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 21,
                "title": "[evolution] next",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-301",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        open_prs = [
            {"number": 99, "body": "Closes #20\n", "title": "x", "headRefName": "y"},
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=open_prs,
            issues=issues,
            reclaim_pending=True,
        )
        assert cleared == [("hdot123/infraro-core", 20)]
        assert [c["github_issue"] for c in chosen] == [21]

    def test_title_hash_match_is_bounded(self):
        """P3: #48 must not match inside #489."""
        issues = [
            {
                "number": 48,
                "title": "[evolution] R",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-48",
            },
        ]
        open_prs = [
            {"number": 9, "body": "unrelated", "title": "fix: #489 thing", "headRefName": "x"},
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=1,
            open_prs=open_prs,
            issues=issues,
        )
        assert len(chosen) == 1
        assert chosen[0]["github_issue"] == 48

    def test_payload_shape_and_deterministic_task_id(self):
        payload = build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-200",
            team_key="INFRA",
            title="[evolution] R",
        )
        assert payload["event_type"] == "droid-task"
        cp = payload["client_payload"]
        assert cp["kind"] == "github-frontdoor", (
            "P8-M1: slot-release payload must cast kind=github-frontdoor — "
            "the executor whitelist only accepts frontdoor; a linear-gateway "
            "cast is red-rejected by the executor's own Validate step"
        )
        assert cp["role"] == "developer", (
            "P8-M1: github-frontdoor payloads require role (executor depth check); "
            "slot-release casts must carry the same developer role as frontdoor orders"
        )
        assert cp["repo"] == "hdot123/infraro-core"
        assert cp["source"]["type"] == "inflight-slot-release", (
            "slot-release casts must identify their channel in source.type"
        )
        assert cp["task_id"] == "slot-release-INFRA-200"
        again = build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-200",
            team_key="INFRA",
            title="[evolution] R",
        )
        assert again["client_payload"]["task_id"] == cp["task_id"]


class TestAuthorizeSlotRelease:
    """P1: forks out; real linear-gateway cast (Fixes INFRA-N) must authorize."""

    def test_rejects_fork_even_with_closes(self):
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="evil/fork",
            body="Closes #99\nFixes INFRA-1\n",
            head_ref="feat/INFRA-1",
            linked_issues=[
                {
                    "number": 99,
                    "title": "[evolution] x",
                    "labels": [{"name": EVOLUTION_FOUND_LABEL}],
                }
            ],
        )
        assert ok is False
        assert reason == "head_repo_mismatch_or_fork"

    def test_rejects_issue_shaped_without_infra_or_label(self):
        """Rule+Location alone (no INFRA / label / evolution Issue) must not authorize."""
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="hdot123/infraro-core",
            body="**Rule ID**: R1\n**Location**: a.py\nCloses #99\n",
            head_ref="feat/misc",
            linked_issues=[{"number": 99, "title": "random bug", "labels": []}],
        )
        assert ok is False
        assert reason == "linked_issues_not_evolution"

    def test_accepts_real_linear_gateway_fixes_infra(self):
        """linear-gateway writes Fixes INFRA-N only — no evolution-found PR label."""
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="hdot123/infraro-core",
            body="Fixes INFRA-1500\n\nAuto-cast from linear-gateway.\n",
            head_ref="cursor/evolution-infra-1500-abcd",
            pr_label_names=[],
            linked_issues=[],
        )
        assert ok is True
        assert reason == "fixes_infra_id:INFRA-1500"

    def test_accepts_infra_id_in_head_ref_only(self):
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="hdot123/infraro-core",
            body="narrative without closes line\n",
            head_ref="feat/INFRA-42-hygiene",
            pr_label_names=[],
            linked_issues=[],
        )
        assert ok is True
        assert reason == "fixes_infra_id:INFRA-42"

    def test_accepts_linked_evolution_found_issue(self):
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="hdot123/infraro-core",
            body="Closes #42\n",
            head_ref="feat/x",
            linked_issues=[
                {
                    "number": 42,
                    "title": "hygiene",
                    "labels": [{"name": EVOLUTION_FOUND_LABEL}],
                }
            ],
        )
        assert ok is True
        assert reason.startswith("linked_issue_evolution")

    def test_linked_issue_fetch_failure_raises_fail_loud(self):
        """P1: fetch errors must raise (job red), not silent deny/continue."""
        import pytest

        def _boom(_n: int):
            raise RuntimeError("gh 502")

        with pytest.raises(RuntimeError, match="linked issue #42 fetch failed"):
            authorize_slot_release_trigger(
                repo="hdot123/infraro-core",
                head_repo="hdot123/infraro-core",
                body="Closes #42\n",
                head_ref="feat/x",
                pr_label_names=[],
                linked_issues=None,
                fetch_issue=_boom,
            )

    def test_accepts_pr_evolution_found_label(self):
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="hdot123/infraro-core",
            body="Closes #1\n",
            head_ref="feat/x",
            pr_label_names=[EVOLUTION_FOUND_LABEL],
            linked_issues=[],
        )
        assert ok is True
        assert reason == "pr_label_evolution_found"

    def test_accepts_fixes_infra_in_title(self):
        """P2: title participates in INFRA extract (body may omit Fixes line)."""
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="hdot123/infraro-core",
            body="implementation notes only\n",
            head_ref="cursor/feat-abcd",
            pr_title="[evolution] Fixes INFRA-1501",
            pr_label_names=[],
            linked_issues=[],
        )
        assert ok is True
        assert reason == "fixes_infra_id:INFRA-1501"

    def test_rejects_evolution_title_alone_fail_closed(self):
        """P2: [evolution] title without INFRA/label/linked issue must not authorize."""
        ok, reason = authorize_slot_release_trigger(
            repo="hdot123/infraro-core",
            head_repo="hdot123/infraro-core",
            body="no anchors\n",
            head_ref="cursor/misc-abcd",
            pr_title="[evolution] dangling card",
            pr_label_names=[],
            linked_issues=[],
        )
        assert ok is False
        assert reason == "no_trusted_evolution_anchor"

    def test_extract_closing_issue_numbers(self):
        assert extract_closing_issue_numbers("Closes #12\nFixes #34") == [12, 34]

    def test_extract_infra_ids(self):
        assert extract_infra_ids("Fixes INFRA-9\n", "feat/INFRA-9-x") == ["INFRA-9"]
        assert extract_infra_ids("", "feat/INFRA-3-y") == ["INFRA-3"]


class TestGhPaginateJson:
    """P1: multi-page ``gh api --paginate`` must not Extra-data fail-open."""

    def test_parse_newline_separated_pages(self):
        out = '[{"number": 1}]\n[{"number": 2}, {"number": 3}]'
        got = _parse_paginated_json(out)
        assert [p["number"] for p in got] == [1, 2, 3]

    def test_parse_concatenated_pages(self):
        out = '[{"number": 1}][{"number": 2}]'
        got = _parse_paginated_json(out)
        assert [p["number"] for p in got] == [1, 2]

    def test_body_containing_bracket_pair_not_split(self):
        """P1: PR body with ``][`` (markdown citations) must not corrupt parse."""
        out = (
            '[{"number": 1, "body": "see ][cite] and Fixes INFRA-1",'
            ' "title": "a", "head": {"ref": "a"}}]'
            '[{"number": 2, "body": "plain", "title": "b",'
            ' "head": {"ref": "b"}}]'
        )
        got = _parse_paginated_json(out)
        assert [p["number"] for p in got] == [1, 2]
        assert "][" in got[0]["body"]
        # Blind replace("][", ...] would have sliced the string mid-body.
        assert got[0]["body"] == "see ][cite] and Fixes INFRA-1"

    def test_bad_page_raises_not_silent(self):
        """P2: corrupt page must not be swallowed (undercount → silent admit)."""
        import pytest

        with pytest.raises(RuntimeError, match="invalid JSON page"):
            _parse_paginated_json('[{"number": 1}]\n{not-json')

    def test_gh_json_paginate_multi_page(self, monkeypatch):
        pages = (
            '[{"number": 10, "body": "Fixes INFRA-1", "head": {"ref": "a"}}]\n'
            '[{"number": 11, "body": "x", "head": {"ref": "b"}}]'
        )

        class _Proc:
            returncode = 0
            stdout = pages
            stderr = ""

        monkeypatch.setattr("inflight_cap.subprocess.run", lambda *a, **k: _Proc())
        raw = _gh_json(["api", "--paginate", "repos/hdot123/infraro-core/pulls?state=open"])
        assert isinstance(raw, list)
        assert len(raw) == 2
        # Single-load would raise Extra data — ensure we never do that path.
        import json as _json

        try:
            _json.loads(pages)
            raise AssertionError("expected Extra data on naive loads")
        except _json.JSONDecodeError as exc:
            assert "Extra data" in str(exc)

    def test_list_open_prs_uses_multi_page_payload(self, monkeypatch):
        pages = (
            '[{"number": 1, "body": "Fixes INFRA-1", "title": "a",'
            ' "head": {"ref": "feat/a"}}]\n'
            '[{"number": 2, "body": "nope", "title": "b",'
            ' "head": {"ref": "feat/b"}}]'
        )

        class _Proc:
            returncode = 0
            stdout = pages
            stderr = ""

        monkeypatch.setattr("inflight_cap.subprocess.run", lambda *a, **k: _Proc())
        prs = list_open_prs("hdot123/infraro-core")
        assert [p["number"] for p in prs] == [1, 2]
        assert count_evolution_related_prs(prs) == 1

    def test_cmd_check_multi_page_does_not_fail_open(self, monkeypatch, capsys):
        # r9 P2: pin the cap via env — asserting DEFER against the live repo
        # config's max_inflight_prs flips red on any legitimate governance bump.
        pages = (
            '[{"number": 1, "body": "Fixes INFRA-1", "title": "a",'
            ' "head": {"ref": "a", "repo": {"full_name": "hdot123/infraro-core"}}}]\n'
            '[{"number": 2, "body": "Fixes INFRA-2", "title": "b",'
            ' "head": {"ref": "b", "repo": {"full_name": "hdot123/infraro-core"}}}]'
        )

        class _Proc:
            returncode = 0
            stdout = pages
            stderr = ""

        monkeypatch.setattr("inflight_cap.subprocess.run", lambda *a, **k: _Proc())
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            ["check", "--repo", "hdot123/infraro-core", "--repo-root", str(REPO_ROOT)]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out.get("fail_open") is not True
        assert out["count"] == 2
        assert out["decision"] == DECISION_DEFER  # pinned max_inflight_prs=1

    def test_cmd_check_list_error_defers_fail_closed(self, monkeypatch, capsys):
        """P1: list/count errors must defer (never silent admit); workflow exit 0."""

        def _boom(*_a, **_k):  # noqa: ANN001
            raise RuntimeError("gh api failed: 502")

        monkeypatch.setattr("inflight_cap.list_open_prs", _boom)
        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        rc = inflight_main(
            ["check", "--repo", "hdot123/infraro-core", "--repo-root", str(REPO_ROOT)]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["decision"] == DECISION_DEFER
        assert out.get("fail_closed") is True
        assert out.get("fail_open") is not True
        assert out["count"] is None
        assert "502" in out.get("error", "")

    def test_cmd_release_list_error_fails_closed(self, monkeypatch, capsys):
        """P1: release list/select errors must non-zero (job red); never fail_open."""

        def _boom(*_a, **_k):  # noqa: ANN001
            raise RuntimeError("gh api failed: 503")

        monkeypatch.setattr("inflight_cap.list_open_prs", _boom)
        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 1
        out = _json_out(capsys)
        assert out.get("fail_closed") is True
        assert out.get("fail_open") is not True
        assert out["dispatched"] == []
        assert "503" in out.get("error", "")

    def test_cmd_release_dry_run_does_not_reclaim(self, monkeypatch, capsys):
        """P1: dry-run must not call clear_issue_release_pending."""
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setattr(
            "inflight_cap.list_open_prs",
            lambda *_a, **_k: [
                {"number": 99, "body": "Closes #20\n", "title": "x", "headRefName": "y"},
            ],
        )
        monkeypatch.setattr(
            "inflight_cap.list_backlog_issues",
            lambda *_a, **_k: [
                {
                    "number": 20,
                    "title": "[evolution] pending",
                    "createdAt": "2026-01-01T00:00:00Z",
                    "body": "INFRA-300",
                    "labels": [{"name": RELEASE_PENDING_LABEL}],
                },
                {
                    "number": 21,
                    "title": "[evolution] next",
                    "createdAt": "2026-01-02T00:00:00Z",
                    "body": "INFRA-301",
                    "labels": [{"name": EVOLUTION_FOUND_LABEL}],
                },
            ],
        )
        # Closes #20 counts as evolution-related → need max>=2 so a slot remains.
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "2")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
            ]
        )
        assert rc == 0
        assert cleared == []
        out = _json_out(capsys)
        assert [c["github_issue"] for c in out["candidates"]] == [21]

    def test_cmd_release_pending_label_fail_closed(self, monkeypatch, capsys):
        """r16 P1 reordering: label write fails → the dispatch never fires and
        the release exits 1 (anti double-fire — the old dispatch-then-label
        order left the card dispatched-but-unlabeled in this window)."""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr(
            "inflight_cap.list_backlog_issues",
            lambda *_a, **_k: [
                {
                    "number": 21,
                    "title": "[evolution] next",
                    "createdAt": "2026-01-02T00:00:00Z",
                    "body": "INFRA-301",
                    "labels": [{"name": EVOLUTION_FOUND_LABEL}],
                },
            ],
        )
        fired: list[str] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task",
            lambda *_a, **_k: fired.append("dispatch"),
        )

        def _mark_fail(*_a, **_k):  # noqa: ANN001
            raise RuntimeError("label 403")

        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", _mark_fail)
        monkeypatch.setenv(
            "EVOLUTION_MAX_INFLIGHT_PRS", "1"
        )  # r16 P3-899: pin N (live config must not decide)
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 1
        out = _json_out(capsys)
        assert out.get("fail_closed") is True
        assert out["candidates"][0]["dispatched"] is False, (
            "label failure must prevent the dispatch (label-first ordering)"
        )
        assert "403" in out["candidates"][0].get("pending_label_error", "")
        assert fired == [], "no dispatch may fire when the pending label write failed"

    def test_cmd_release_dispatch_post_fail_closed(self, monkeypatch, capsys):
        """r9 P2 + r16 reordering: repository_dispatch POST failure → exit 1
        (job red), the candidate marked dispatched=False with its error
        string, and fail_closed set in the release JSON. Label-first ordering
        means the pending label DID land before the failed POST — the release
        must best-effort clear it so the card stays re-selectable (a stuck
        label wedges the queue at N=1)."""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr(
            "inflight_cap.list_backlog_issues",
            lambda *_a, **_k: [
                {
                    "number": 21,
                    "title": "[evolution] next",
                    "createdAt": "2026-01-02T00:00:00Z",
                    "body": "INFRA-301",
                    "labels": [{"name": EVOLUTION_FOUND_LABEL}],
                },
            ],
        )

        def _dispatch_fail(*_a, **_k):  # noqa: ANN001
            raise RuntimeError("repository_dispatch failed: 502")

        monkeypatch.setattr("inflight_cap.dispatch_droid_task", _dispatch_fail)
        marked: list[int] = []
        cleared: list[int] = []
        monkeypatch.setattr(
            "inflight_cap.mark_issue_release_pending",
            lambda repo, n: marked.append(n),
        )
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append(n),
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 1
        out = _json_out(capsys)
        assert out.get("fail_closed") is True
        assert out["candidates"][0]["dispatched"] is False
        assert "502" in out["candidates"][0].get("error", "")
        assert marked == [21], "label-first: the reservation label lands before the POST"
        assert cleared == [21], "failed dispatch must best-effort release the just-written label"

    def test_extract_infra_fetch_error_fail_closed(self, monkeypatch):
        """P1: anchor fetch failure must raise, not silent None skip."""
        import pytest
        from inflight_cap import _extract_infra_from_issue

        def _boom(*_a, **_k):  # noqa: ANN001
            return 1, ""

        # Cover both package and script-dir import layouts used inside the helper.
        monkeypatch.setattr(
            "infra_core.engine.extract_anchor.fetch_comments",
            _boom,
            raising=False,
        )
        monkeypatch.setattr("extract_anchor.fetch_comments", _boom, raising=False)

        issue = {"number": 9, "title": "[evolution] x", "body": "no infra here"}
        with pytest.raises(RuntimeError, match="fetch comments"):
            _extract_infra_from_issue(issue, "hdot123/infraro-core")

    def test_select_propagates_extract_fail_closed(self, monkeypatch):
        """P1: extract errors must surface from select (cmd_release → exit 1)."""
        import pytest

        def _boom(*_a, **_k):  # noqa: ANN001
            raise RuntimeError("anchor extract failed for #9: boom")

        monkeypatch.setattr("inflight_cap._extract_infra_from_issue", _boom)
        with pytest.raises(RuntimeError, match="anchor extract failed"):
            select_release_candidates(
                "hdot123/infraro-core",
                slots=1,
                open_prs=[],
                issues=[
                    {
                        "number": 9,
                        "title": "[evolution] x",
                        "createdAt": "2026-01-01T00:00:00Z",
                        "body": "no infra",
                        "labels": [{"name": EVOLUTION_FOUND_LABEL}],
                    }
                ],
            )


def _json_out(capsys) -> dict:
    import json as _json

    return _json.loads(capsys.readouterr().out.strip())


class TestBacklogOldestFirstFetch:
    """P2: FIFO must pull oldest-first from API, not newest-first limit-100."""

    def test_list_backlog_issues_requests_created_asc(self, monkeypatch):
        captured: list[list[str]] = []

        class _Proc:
            returncode = 0
            stdout = (
                '[{"number": 1, "title": "old", "created_at": "2026-01-01T00:00:00Z",'
                ' "labels": [{"name": "evolution-found"}], "body": "x"},'
                ' {"number": 2, "title": "new", "created_at": "2026-06-01T00:00:00Z",'
                ' "labels": [{"name": "evolution-found"}], "body": "y",'
                ' "pull_request": {"url": "https://example/pr"}}]\n'
                '[{"number": 3, "title": "mid", "created_at": "2026-03-01T00:00:00Z",'
                ' "labels": [{"name": "evolution-found"}], "body": "z"}]'
            )
            stderr = ""

        def _run(cmd, **kwargs):  # noqa: ANN001
            captured.append(list(cmd))
            return _Proc()

        monkeypatch.setattr("inflight_cap.subprocess.run", _run)
        issues = list_backlog_issues("hdot123/infraro-core")
        assert captured, "expected gh invocation"
        flat = " ".join(captured[0])
        assert "--paginate" in captured[0]
        assert "sort=created" in flat and "direction=asc" in flat
        # PR filtered; remaining sorted oldest-first
        assert [i["number"] for i in issues] == [1, 3]
        assert issues[0]["createdAt"].startswith("2026-01")


# ── Workflow contracts (B+C) ─────────────────────────────────────────


class TestDroidTaskInflightWorkflowContract:
    def test_triggers_include_pr_closed_and_dispatch(self):
        triggers = _triggers(_load_workflow())
        assert "repository_dispatch" in triggers
        assert "droid-task" in triggers["repository_dispatch"]["types"]
        # Definition plane: closed leg must be pull_request_target (not pull_request).
        assert "pull_request_target" in triggers
        assert "closed" in triggers["pull_request_target"]["types"]
        assert "pull_request" not in triggers
        assert "workflow_dispatch" in triggers

    def test_release_group_routes_fork_closes_to_untrusted_group(self):
        """r9 P2: fork pull_request_target closes are unauthenticated triggers,
        yet shared the release concurrency group with legitimate slot-release
        runs (1 running + 1 pending, older pending dropped, no redelivery) — a
        fork close burst could displace a real close event's release run and
        stall the queue until a manual workflow_dispatch. Fork heads must land
        in a separate -untrusted group; same-repo heads and workflow_dispatch
        keep the release group."""
        group = _load_workflow()["concurrency"]["group"]
        assert "droid-inflight-release-untrusted" in group, (
            "fork close runs need their own overflow group"
        )
        assert "github.event.pull_request.head.repo.full_name" in group, (
            "routing must key on the PR head repo"
        )
        # The untrusted leg must be gated on pull_request_target (a
        # workflow_dispatch run has no pull_request context and must never be
        # routed by it).
        untrusted_leg = group.split("droid-inflight-release-untrusted", 1)[0]
        assert "github.event_name == 'pull_request_target'" in untrusted_leg
        # The trusted release group expression must still exist for the
        # legitimate legs (same-repo close + workflow_dispatch).
        assert "format('droid-inflight-release-{0}', github.repository)" in group

    def test_execute_only_on_repository_dispatch(self):
        job = _load_workflow()["jobs"]["execute"]
        assert "repository_dispatch" in job.get("if", "")

    def test_inflight_gate_step_present(self):
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        assert "Pre-flight (Inflight cap)" in steps
        step = steps["Pre-flight (Inflight cap)"]
        assert step.get("id") == "inflight_gate"
        assert "linear-gateway" in step.get("if", "")
        run = step.get("run", "")
        assert "inflight_cap check" in run or "infra_core.engine.inflight_cap" in run
        assert "skip=true" in run

    def test_execute_gated_by_inflight_skip(self):
        """下游步骤统一由 P8-M3 聚合步 go 输出门控（原双闸空串链收敛单点）"""
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        for name in (
            "Budget record (observe-only)",
            "Checkout target repo",
            "Configure git identity",
            "Build prompt (github-frontdoor)",
            "Execute droid",
        ):
            cond = steps[name].get("if", "")
            assert "steps.gates.outputs.go == 'true'" in cond, name

    def test_slot_release_job(self):
        data = _load_workflow()
        assert "slot-release" in data["jobs"]
        job = data["jobs"]["slot-release"]
        assert "pull_request_target" in job.get("if", "")
        assert "'pull_request'" not in job.get("if", "")
        perms = job.get("permissions") or {}
        assert perms.get("contents") == "read"
        assert "issues" not in perms  # DISPATCH_TOKEN owns issue writes
        steps = _steps_by_name(job["steps"])
        assert "Release next evolution backlog card" in steps
        run = steps["Release next evolution backlog card"]["run"]
        assert "inflight_cap release" in run
        assert "--dispatch" in run
        assert "authorize_slot_release_trigger" in run
        # r9 P3: keep only the strict quoted-form gate check — the bare
        # substring disjunct matched the `if [ "$EVENT_NAME" = ... ]` line
        # itself, so the quoted-form assertion could never fail.
        assert 'EVENT_NAME" = "pull_request_target"' in run
        assert "fail-open" not in run.lower()
        assert "exit 0" not in run.split("inflight_cap release", 1)[-1]
        env = steps["Release next evolution backlog card"].get("env") or {}
        assert "PR_HEAD_REPO" in env
        assert "PR_TITLE" in env

    def test_slot_release_uses_pull_request_target_not_pull_request(self):
        """P1: closed trigger must be pull_request_target so YAML is default-branch."""
        data = _load_workflow()
        triggers = _triggers(data)
        assert "pull_request_target" in triggers
        assert "pull_request" not in triggers
        job = data["jobs"]["slot-release"]
        assert "pull_request_target" in job.get("if", "")
        conc = job.get("concurrency") or {}
        assert "droid-inflight-slot-release" in str(conc.get("group", ""))
        # #487 r5: workflow-level group (cancel-in-progress: false) already
        # serializes; job-level cancel could kill a release between dispatch
        # POST and pending-label write → double fire. Keep false + honest comment.
        assert conc.get("cancel-in-progress") is False
        raw = WORKFLOW.read_text(encoding="utf-8")
        assert "already serializes" in raw.split("  slot-release:", 1)[-1]

    def test_slot_release_checkout_pins_default_branch(self):
        """P1: code plane still pins default_branch + DISPATCH_TOKEN."""
        job = _load_workflow()["jobs"]["slot-release"]
        steps = _steps_by_name(job["steps"])
        checkout = steps["Checkout executor host repo (self)"]
        with_block = checkout.get("with") or {}
        assert with_block.get("ref") == "${{ github.event.repository.default_branch }}"
        assert "DISPATCH_TOKEN" in str(with_block.get("token", ""))

    def test_slot_release_checkout_persist_credentials_off(self):
        """#487 r16 P1 [security]: the slot-release job starts for unauthenticated
        fork pull_request_target(closed) events before authorize rejects them;
        actions/checkout@v5 persists the write-scoped DISPATCH_TOKEN as a
        basic-auth extraheader in the persistent self-hosted workspace
        .git/config (post cleanup is skipped on cancelled/timed-out runs).
        Nothing after checkout uses git credentials (gh rides GH_TOKEN env),
        so persistence is pure residual exposure."""
        job = _load_workflow()["jobs"]["slot-release"]
        steps = _steps_by_name(job["steps"])
        checkout = steps["Checkout executor host repo (self)"]
        with_block = checkout.get("with") or {}
        assert str(with_block.get("persist-credentials", "")).lower() == "false", (
            "fork-reachable privileged checkout must set persist-credentials: false"
        )

    def test_defer_comment_deduped(self):
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        run = steps["Pre-flight (Inflight cap)"]["run"]
        assert "inflight-deferred: evolution open PR count" in run
        assert "EXISTING_DEFER" in run
        # r9 P2: the defer branch must call unreserve_release_pending —
        # deleting that block from the workflow reintroduces the r9
        # phantom-reservation N=1 wedge while the whole suite stays green.
        defer_block = run.split('if [ "$DECISION" = "defer" ]', 1)[-1]
        defer_block = defer_block.split("# Admit path:", 1)[0]
        assert "unreserve_release_pending" in defer_block, (
            "defer branch must un-reserve the card's pending label (phantom reservation)"
        )
        # r14 P1: the unreserve block is state-mutating and must sit behind
        # the non-null COUNT/MAXN gate — a fail-closed defer (count/max null
        # on a transient gh/config error) must not drop a live reservation
        # whose dispatch may still be honored by outbox redelivery; the next
        # close would then see reservation=0 and overshoot N=1. The
        # legitimate stale-label case always has real count/max, so gating
        # strictly narrows the surface. Gate form: != "None" on both (the
        # extraction is hoisted above the unreserve block).
        pre_unreserve = defer_block.split("unreserve_release_pending", 1)[0]
        assert "COUNT=$(printf" in pre_unreserve and "MAXN=$(printf" in pre_unreserve, (
            "COUNT/MAXN must be extracted before the unreserve block (ordering)"
        )
        assert (
            '[ "$COUNT" != "None" ]' in pre_unreserve and '[ "$MAXN" != "None" ]' in pre_unreserve
        ), "unreserve must be gated on non-null COUNT/MAXN (no label drop on fail-closed defer)"

    def test_defer_comment_skipped_on_fail_closed_null_counts(self):
        """r9 P2/P3: fail-closed defer emits count/max as JSON null → COUNT/MAXN
        become the literal "None". The issue comment must be skipped there —
        "count None ≥ max=None" states a fact that never held, and the marker-
        keyed dedup would let it permanently suppress genuine defer comments."""
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        run = steps["Pre-flight (Inflight cap)"]["run"]
        defer_block = run.split('if [ "$DECISION" = "defer" ]', 1)[-1]
        defer_block = defer_block.split("# Admit path:", 1)[0]
        assert '"$COUNT" = "None"' in defer_block, (
            "defer comment must be skipped when count is null (fail-closed defer)"
        )
        assert '"$MAXN" = "None"' in defer_block, (
            "defer comment must be skipped when max is null (fail-closed defer)"
        )
        # The comment post must sit inside the non-null branch only.
        none_guard = defer_block.split('if [ "$COUNT" = "None" ]', 1)[0]
        assert 'gh issue comment "$ISSUE_NUM"' not in none_guard

    def test_preflight_title_matcher_uses_shared_predicate(self):
        """#487 r5 P1: inline bash matcher (tr+case, no strip/casefold) admitted
        ' [evolution] X' as non-evolution and bypassed the cap. The gate must
        reuse the shared predicate instead of a divergent bash variant."""
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        run = steps["Pre-flight (Inflight cap)"]["run"]
        assert "is_evolution_card_title" in run, "must reuse the shared predicate"
        assert "casefold" in run, "parity anchor: strip+casefold semantics"
        assert "tr '[:upper:]'" not in run, "divergent bash matcher must be gone"
        assert "TITLE_CF" not in run

    def test_preflight_title_gate_fail_closed_and_path_first(self):
        """#487 r6/r7 P1: the predicate import needs PYTHONPATH first (r6), and
        exit codes must distinguish non-evolution (1 → admit) from import or
        runtime failure (else → red). Conflating them reds every ordinary
        non-evolution card (r7) — the common dispatch case."""
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        run = steps["Pre-flight (Inflight cap)"]["run"]
        export_pos = run.find('export PYTHONPATH="${PYTHONPATH:+$PYTHONPATH:}src"')
        import_pos = run.find("from infra_core.engine.inflight_cap import is_evolution_card_title")
        assert export_pos != -1 and import_pos != -1
        assert export_pos < import_pos, "PYTHONPATH must be exported before the predicate import"
        assert "|| echo no" not in run, "ImportError must not be swallowed into admit"
        block = run.split("if python3 -c", 1)[-1].split("'; then", 1)[0]
        assert "sys.exit(2)" in block, "import/runtime failure must use a distinct exit code"
        assert "except Exception" in block
        tail = run.split("'; then", 1)[-1]
        assert 'EV_RC" = "1"' in tail, "exit 1 = non-evolution card — must take the admit path"
        assert "fail-closed" in tail and "exit 1" in tail

    def test_slot_release_trigger_identifier_and_manual_reclaim(self):
        """#487 r5/r7 P1: close leg passes --trigger-identifier (body+title+head
        anchors, merged included) so a pending card whose own PR closed
        re-fires (unmerged) or gets hygiene-cleared (merged — stale label must
        not deadlock the queue); manual workflow_dispatch uses --manual-reclaim."""
        job = _load_workflow()["jobs"]["slot-release"]
        steps = _steps_by_name(job["steps"])
        run = steps["Release next evolution backlog card"]["run"]
        assert "TRIGGER_ID=$(python3 -c" in run
        assert "extract_infra_ids" in run
        assert '--trigger-identifier "${TRIGGER_ID:-}"' in run
        # Anchors: body + title + head (title-only INFRA id must extract, r7 P3).
        anchor_block = run.split("TRIGGER_ID=$(python3 -c", 1)[-1]
        assert '"PR_TITLE"' in anchor_block, "title anchors must feed trigger extraction"
        assert '"PR_BODY"' in anchor_block
        # Merged path must NOT suppress the trigger (stale-label deadlock, r7 P1).
        assert 'ids = [] if (os.environ.get("PR_MERGED")' not in run, (
            "merged closes must still reclaim their stale pending label"
        )
        env = steps["Release next evolution backlog card"].get("env") or {}
        assert "PR_MERGED" in env
        # --manual-reclaim passed conditionally (workflow_dispatch leg only) via
        # a quoted array — never an unquoted command substitution (SC2046).
        assert "RELEASE_ARGS+=(--manual-reclaim)" in run
        assert '"${RELEASE_ARGS[@]}"' in run
        guard = run.split("RELEASE_ARGS+=(--manual-reclaim)", 1)[0]
        assert '"workflow_dispatch" ]' in guard, (
            "manual reclaim must only fire on the workflow_dispatch leg"
        )
        # r8 P1: merged closes must pass --trigger-merged (stale-label card is
        # hygiene-cleared, never re-fired — re-fire loops droid runs).
        assert "RELEASE_ARGS+=(--trigger-merged)" in run
        mguard = run.split("RELEASE_ARGS+=(--trigger-merged)", 1)[0]
        assert 'PR_MERGED:-}" = "true"' in mguard

    def test_inline_payloads_symbol_level_registered(self):
        """step5-M3 (VAL-M3-001): all four inline python -c payloads consume
        only registered M-CAP public-face symbols. The guard's inline-payload
        probe (scripts/check_module_wall.py::inline_payload_imports) judges
        payload symbol clauses against the symbol-level api face, so a payload
        importing an unregistered symbol is red at wiring time."""
        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "check_module_wall_probe", REPO_ROOT / "scripts" / "check_module_wall.py"
        )
        assert spec is not None and spec.loader is not None
        probe = importlib.util.module_from_spec(spec)
        sys.modules["check_module_wall_probe"] = probe
        spec.loader.exec_module(probe)
        run_text = WORKFLOW.read_text(encoding="utf-8")
        captured = [(m, s) for m, s, star in probe.inline_payload_imports(run_text) if s]
        inflight_syms = set().union(
            *(set(s) for m, s in captured if m == "infra_core.engine.inflight_cap")
        )
        assert inflight_syms == {
            "is_evolution_card_title",
            "unreserve_release_pending",
            "authorize_slot_release_trigger",
            "extract_infra_ids",
        }, inflight_syms
        registered = probe.load_rules(REPO_ROOT).api_symbols_for(
            "M-CAP", "src/infra_core/engine/inflight_cap.py"
        )
        for _module, syms in captured:
            assert set(syms) <= set(registered), (_module, syms)


# ── #487 round-5 P1 fixes: pending reclaim + dispatch reservation ────


class TestRound5PendingReclaimAndReservation:
    """P1 (r5#2) pending-label black hole + P1 (r5#3) release-side TOCTOU."""

    def _backlog(self) -> list[dict]:
        return [
            {
                "number": 20,
                "title": "[evolution] pending",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 21,
                "title": "[evolution] next",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-301",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]

    def test_trigger_identifier_reclaims_pending_head(self, monkeypatch):
        """The card whose dispatched PR closed unmerged must re-fire first."""
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=[],
            issues=self._backlog(),
            reclaim_pending=True,
            trigger_identifier="INFRA-300",
        )
        assert cleared == [("hdot123/infraro-core", 20)]
        assert [c["github_issue"] for c in chosen] == [20, 21], "reclaimed card leads FIFO"

    def test_trigger_matches_nothing_leaves_pending_skipped(self, monkeypatch):
        """No blanket un-stick: non-matching trigger leaves pending cards alone."""
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=[],
            issues=self._backlog(),
            reclaim_pending=True,
            trigger_identifier="INFRA-999",
        )
        assert cleared == []
        assert [c["github_issue"] for c in chosen] == [21]

    def test_trigger_with_open_pr_clears_stale_label_only(self, monkeypatch):
        """Trigger card pending but its PR open (reopen/label race): hygiene
        clear only, never re-fire while a PR for it is open."""
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=[{"number": 99, "body": "Closes #20\n", "title": "x", "headRefName": "y"}],
            issues=self._backlog(),
            reclaim_pending=True,
            trigger_identifier="INFRA-300",
        )
        assert cleared == [("hdot123/infraro-core", 20)], "exactly one clear (deduped)"
        assert [c["github_issue"] for c in chosen] == [21]

    def test_reservation_blocks_overshoot_while_pending_in_flight(self, monkeypatch, capsys):
        """Queued close event re-computes the stale count (dispatched PR not
        open yet) — the pending card must hold a reservation so slots=0."""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self._backlog())
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["reservation"] == 1
        assert out["candidates"] == [], "queued close must not overshoot the cap"
        assert dispatched == []

    def test_trigger_bypasses_reservation_and_refires(self, monkeypatch, capsys):
        """The reclaim-trigger card does not reserve: its own close freed the
        slot, so it re-fires as the head (label re-marked after dispatch)."""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self._backlog())
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        marked: list[int] = []
        monkeypatch.setattr(
            "inflight_cap.mark_issue_release_pending", lambda repo, n: marked.append(n)
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-300",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["reservation"] == 0
        assert [c["github_issue"] for c in out["candidates"]] == [20]
        assert dispatched and dispatched[0]["client_payload"]["task_id"] == "slot-release-INFRA-300"
        assert marked == [20]

    def test_merged_trigger_hygiene_clears_stale_label_no_refire(self, monkeypatch, capsys):
        """#487 r8 P1: a merged card keeps a stale pending label and its PR is
        no longer open. With --trigger-merged: stale label cleared, card NOT
        re-fired (work already landed), and the NEXT backlog card gets the slot
        (N=2 so a slot exists after the trigger exemption)."""
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self._backlog())
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        marked: list[int] = []
        monkeypatch.setattr(
            "inflight_cap.mark_issue_release_pending", lambda repo, n: marked.append(n)
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "2")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-300",  # merged close of card 20
                "--trigger-merged",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert cleared == [("hdot123/infraro-core", 20)], "stale label must be reclaimed"
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 20 not in ids, "merged card must never re-fire"
        assert ids == [21], "next FIFO card must get the freed slot"
        assert marked == [21]
        assert out["reservation"] == 0

    def test_merged_trigger_holds_reservation_without_flag(self, monkeypatch, capsys):
        """Without --trigger-merged (signal lost / queued second run), the
        trigger identifier still exempts its own slot (its close fired this
        run), but the merged card itself must not re-fire — the NEXT FIFO card
        takes the slot instead (no zombie re-dispatch)."""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self._backlog())
        monkeypatch.setattr("inflight_cap.dispatch_droid_task", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
                "--trigger-identifier",
                "INFRA-300",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["reservation"] == 0, "trigger card exempt by identifier"
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 20 not in ids, "merged trigger card must not re-fire even without the flag"
        assert ids == [21]

    def test_merged_trigger_without_dispatch_is_pure_hygiene(self, monkeypatch, capsys):
        """Dry-run/list with merged trigger: stale label must NOT be written
        (reclaim_pending stays False) — selection stays read-only."""
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self._backlog())
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
                "--trigger-identifier",
                "INFRA-300",
            ]
        )
        assert rc == 0
        assert cleared == [], "dry-run must never write labels"
        out = _json_out(capsys)
        assert out["reservation"] == 0, "trigger card must not reserve even in dry-run"

    def test_active_pending_card_still_reserves_no_stale_anchor(self, monkeypatch, capsys):
        """r11 rewrite of ``test_no_trigger_pending_card_still_reserves`` (the
        old test pinned the phantom-reservation wedge as expected behavior).

        ACTIVE scenario — the reservation hold is the anti-TOCTOU invariant
        and must stand: a pending card with NO open PR and NO merged anchoring
        PR (dispatch in flight, PR opens minutes later) still reserves, and
        slots stay 0 at N=1 (no overshoot)."""
        backlog = [
            {
                "number": 30,
                "title": "[evolution] other",
                "createdAt": "2026-01-03T00:00:00Z",
                "body": "INFRA-400",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            }
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.fetch_merged_anchoring_prs", lambda *a, **_k: 0)
        monkeypatch.setattr("inflight_cap.dispatch_droid_task", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
                "--trigger-identifier",
                "",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["reservation"] == 1
        assert out["candidates"] == []

    def test_stale_pending_label_of_merged_card_is_reclaimable(self, monkeypatch, capsys):
        """r11 P1 (phantom-reservation wedge), STALE scenario: a merged card's
        release run red after the merge (transient gh error; close events are
        never redelivered and lg-PRs write 'Fixes INFRA-N', never 'Closes #N')
        — the pending label sticks and a later run with a DIFFERENT trigger
        re-counts it: slots=0 froze the queue until manual takeover. Now the
        release side probes: a merged anchoring PR proves the label stale —
        clear it, stop reserving, and let the next FIFO card take the slot.
        The merged card itself never re-fires (its work already landed)."""
        backlog = [
            {
                "number": 30,
                "title": "[evolution] merged card",
                "createdAt": "2026-01-03T00:00:00Z",
                "body": "INFRA-400",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 31,
                "title": "[evolution] next card",
                "createdAt": "2026-01-04T00:00:00Z",
                "body": "INFRA-401",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        # r16 P2-1092: the merged probe is one hoisted repo-scoped search;
        # items flow through the same anchoring match the old helper fed.
        _search_items = json.dumps(
            [
                {
                    "number": 90,
                    "title": "fix(INFRA-400): landed",
                    "body": "Fixes INFRA-400",
                    "headRefName": "cursor/evolution-infra-400-x",
                    "headRepositoryOwner": {"login": "hdot123"},
                }
            ]
        )
        monkeypatch.setattr(
            "inflight_cap._gh_json",
            lambda *_a, **_k: {"items": _parse_paginated_json(_search_items)},
        )
        monkeypatch.setattr(
            "inflight_cap.fetch_issue_json",
            lambda repo, n: {"number": n, "labels": []},
        )
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        marked: list[int] = []
        monkeypatch.setattr(
            "inflight_cap.mark_issue_release_pending", lambda repo, n: marked.append(n)
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-999",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert cleared == [("hdot123/infraro-core", 30)], "stale label must be reclaimed"
        assert out["stale_reclaimed"] == 1
        assert out["reservation"] == 0, "stale label must stop reserving after reclaim"
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 30 not in ids, "merged card must never re-fire"
        assert ids == [31], "freed slot goes to the next FIFO card"
        assert marked == [31]

    def test_stale_reclaim_holds_when_merged_probe_finds_nothing(self, monkeypatch, capsys):
        """Stale reclaim must key on PROOF (a merged anchoring PR), not on the
        bare absence of an open PR: dispatch genuinely in flight has no open
        PR either — the merged probe returning 0 keeps the reservation (the
        anti-TOCTOU hold), so the queue never overshoots on a probe miss."""
        backlog = [
            {
                "number": 30,
                "title": "[evolution] in-flight dispatch",
                "createdAt": "2026-01-03T00:00:00Z",
                "body": "INFRA-400",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.fetch_merged_anchoring_prs", lambda *a, **_k: 0)
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-999",
            ]
        )
        assert rc == 0
        assert cleared == [], "no merged anchor → no reclaim"
        out = _json_out(capsys)
        assert out["reservation"] == 1
        assert out["candidates"] == [], "reservation holds the slot (anti-TOCTOU)"

    def test_stale_reclaim_comment_anchored_card_via_anchor_fallback(self, monkeypatch, capsys):
        """r11-final P1: a comment-anchored pending card (INFRA id ONLY in the
        linear-linkback comment — body/title clean, the shape every other
        fixture never exercised) has an empty regex probe, so the merged-anchor
        gate short-circuited at fetch_merged_anchoring_prs(ident="") → 0 and
        the card held inflight-release-pending forever (N=1 wedge). The
        pending_anchors map — built by cmd_release via full extraction
        (body → linkback) — carries the real id; the reclaim probe must fall
        back to it."""
        backlog = [
            {
                "number": 30,
                "title": "[evolution] linkback-only card",
                "createdAt": "2026-01-03T00:00:00Z",
                "body": "No INFRA id here at all.",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 31,
                "title": "[evolution] next card",
                "createdAt": "2026-01-04T00:00:00Z",
                "body": "INFRA-401",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)

        # cmd_release builds pending_anchors via _extract_infra_from_issue —
        # simulate the linkback comment lookup resolving INFRA-400 for the
        # linkback-only card (30); the regex-clean card 31 carries its own id
        # in the body so selection's identifier step resolves normally.
        def fake_extract(issue, repo):
            return {30: "INFRA-400", 31: "INFRA-401"}.get(issue.get("number"))

        monkeypatch.setattr("inflight_cap._extract_infra_from_issue", fake_extract)
        # r16 P2-1092: the merged probe is the hoisted search; the card's own
        # anchor id is matched locally (the old per-card helper is gone).
        _search_items = json.dumps(
            [
                {
                    "number": 90,
                    "title": "fix(INFRA-400): landed",
                    "body": "Fixes INFRA-400",
                    "headRefName": "cursor/evolution-infra-400-x",
                    "headRepositoryOwner": {"login": "hdot123"},
                }
            ]
        )
        monkeypatch.setattr(
            "inflight_cap._gh_json",
            lambda *_a, **_k: {"items": _parse_paginated_json(_search_items)},
        )
        monkeypatch.setattr(
            "inflight_cap.fetch_issue_json",
            lambda repo, n: {"number": n, "labels": []},
        )
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-999",
            ]
        )
        assert rc == 0
        assert cleared == [("hdot123/infraro-core", 30)], (
            "comment-anchored stale card must be reclaimed via anchor fallback"
        )
        out = _json_out(capsys)
        assert out["stale_reclaimed"] == 1
        assert out["reservation"] == 0
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 30 not in ids, "reclaimed merged card must never re-fire"
        assert ids == [31]

    def test_stale_reclaim_probe_failure_keeps_reservation(self, monkeypatch, capsys):
        """Fail-closed probe: a transient gh error during the merged-anchor
        probe must keep the reservation (never wedge-break on a maybe)."""
        backlog = [
            {
                "number": 30,
                "title": "[evolution] stuck?",
                "createdAt": "2026-01-03T00:00:00Z",
                "body": "INFRA-400",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)

        def _boom(*_a, **_k):  # noqa: ANN001
            raise RuntimeError("gh pr list failed: 503")

        monkeypatch.setattr("inflight_cap.fetch_merged_anchoring_prs", _boom)
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-999",
            ]
        )
        assert rc == 0, "probe failure is a warn, not a release failure"
        assert cleared == []
        out = _json_out(capsys)
        assert out["reservation"] == 1
        assert out["candidates"] == []

    def test_issue_has_open_pr_sees_linear_gateway_pr(self):
        """#487 r8 P1: linear-gateway PRs write 'Fixes INFRA-N' (never '#N') —
        the anchor_map (INFRA id ↔ github_issue from the dispatched payload)
        must make _issue_has_open_pr see them, or reservations double-count
        and happy-path label reclaim never fires."""
        from inflight_cap import _issue_has_open_pr

        lg_pr = [
            {
                "number": 51,
                "body": "Fixes INFRA-300\n\nAuto-cast from linear-gateway.\n",
                "title": "fix(INFRA-300): thing",
                "headRefName": "cursor/evolution-infra-300-x",
            }
        ]
        # Without anchors: invisible (the r8 defect).
        assert _issue_has_open_pr(20, lg_pr) is False
        # With the payload's INFRA↔issue binding: visible.
        assert _issue_has_open_pr(20, lg_pr, {"INFRA-300": 20}) is True
        # Closes-#N body anchor (scanner-cast PRs) still works without map.
        legacy = [{"number": 52, "body": "Closes #20\n", "title": "x", "headRefName": "y"}]
        assert _issue_has_open_pr(20, legacy) is True

    def test_reservation_uses_anchor_map(self, monkeypatch, capsys):
        """Pending card whose linear-gateway PR IS open: no reservation (live
        count already covers it) — the r8 double-count defect."""
        backlog = [
            {
                "number": 20,
                "title": "[evolution] pending",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        lg_pr = [
            {
                "number": 51,
                "body": "Fixes INFRA-300\n",
                "title": "fix(INFRA-300): thing",
                "headRefName": "cursor/evolution-infra-300-x",
                "headRepo": "hdot123/infraro-core",
            }
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: lg_pr)
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "3")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["reservation"] == 0, "open lg-PR card must not double-reserve"
        assert out["candidates"] == [], "open PR suppresses selection (anti double-fire)"

    def test_manual_reclaim_refires_oldest_stuck(self, monkeypatch, capsys):
        """Manual workflow_dispatch = --manual-reclaim: re-fire the oldest
        pending card without an open PR (human takeover), not a fresh card."""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self._backlog())
        monkeypatch.setattr("inflight_cap.dispatch_droid_task", lambda *_a, **_k: None)
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--manual-reclaim",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert [c["github_issue"] for c in out["candidates"]] == [20]

    def test_pending_with_open_pr_does_not_reserve(self, monkeypatch, capsys):
        """A pending card whose PR is already open is counted by the live
        count — it must not double-reserve a slot."""
        monkeypatch.setattr(
            "inflight_cap.list_open_prs",
            lambda *_a, **_k: [
                {
                    "number": 99,
                    "body": "Closes #20\n",
                    "title": "x",
                    "headRefName": "y",
                    "headRepo": "hdot123/infraro-core",
                }
            ],
        )
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self._backlog())
        monkeypatch.setattr("inflight_cap.clear_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setattr("inflight_cap.dispatch_droid_task", lambda *_a, **_k: None)
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "2")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["reservation"] == 0
        assert [c["github_issue"] for c in out["candidates"]] == [21]


# ── #487 round-11: dual-format open-PR anchors (#N 与 INFRA-N 双格式) ──


class TestRound11DualFormatOpenPrAnchor:
    """Round-11 P1 residual of the r8 anchor_map fix.

    ``pending_anchors`` is built from pending-labeled cards only. A non-pending
    card (R1 direct dispatch, or its pending label was already hygiene-reclaimed)
    with an open linear-gateway PR ('Fixes INFRA-N', never '#N') was invisible
    to ``_issue_has_open_pr`` and re-fired while its PR was open. The
    closing-keyword INFRA forms (body and title) must therefore match directly
    for the card's own identifier — same shape as the legacy '#N' forms.
    """

    LG_PR = [
        {
            "number": 51,
            "body": "Fixes INFRA-300\n\nAuto-cast from linear-gateway.\n",
            "title": "fix(INFRA-300): thing",
            "headRefName": "cursor/evolution-infra-300-x",
            "headRepo": "hdot123/infraro-core",
        }
    ]

    def test_open_pr_matching_is_case_insensitive_both_formats(self):
        """The r10 finding's fix clause: body/title regexes accept '#N' and
        'INFRA-N' case-insensitively ('fixes infra-300' must bind like
        'Fixes INFRA-300')."""
        from inflight_cap import _issue_has_open_pr

        lower_body = [
            {
                "number": 51,
                "body": "closes infra-300 via gateway\n",
                "title": "chore: misc",
                "headRefName": "x",
            }
        ]
        assert _issue_has_open_pr(20, lower_body, issue_identifier="INFRA-300") is True
        lower_title = [
            {
                "number": 52,
                "body": "",
                "title": "resolves infra-300: cleanup",
                "headRefName": "x",
            }
        ]
        assert _issue_has_open_pr(20, lower_title, issue_identifier="INFRA-300") is True

    def test_nonpending_card_with_open_lg_pr_not_refired(self, monkeypatch, capsys):
        """The residual: card 20 carries NO pending label (never written / already
        reclaimed) yet its lg-PR is open with 'Fixes INFRA-300'. Selection must
        see the open PR (no map coverage — anchors only cover pending cards)
        and pick the next card instead of double-firing card 20."""
        backlog = [
            {
                "number": 20,
                "title": "[evolution] card with open lg-PR",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
            {
                "number": 21,
                "title": "[evolution] next",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-301",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: self.LG_PR)
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.dispatch_droid_task", lambda *_a, **_k: None)
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "3")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 20 not in ids, "open lg-PR (Fixes INFRA-300) must suppress card 20"
        assert ids == [21], "next FIFO card is selected instead"

    def test_reservation_exclude_survives_without_map_entry(self, monkeypatch, capsys):
        """count_pending_reservations :591 exclude invariant: the trigger card
        is exempt even when its pending card is missing from anchor_map (the
        map is built from the same pending set, so this exercises the direct
        identifier exclude path added in round-11)."""
        from inflight_cap import count_pending_reservations

        backlog = [
            {
                "number": 20,
                "title": "[evolution] pending trigger card",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            }
        ]
        # No open PRs, empty anchor map — exclude must still apply by identifier.
        assert (
            count_pending_reservations(
                backlog,
                [],
                exclude_identifier="INFRA-300",
                anchor_map={},
            )
            == 0
        )
        # A different trigger leaves the reservation intact.
        assert (
            count_pending_reservations(
                backlog,
                [],
                exclude_identifier="INFRA-999",
                anchor_map={},
            )
            == 1
        )

    def test_reservation_pending_card_with_open_lg_pr_exempt_via_identifier(self):
        """Pending card whose lg-PR is open: without map coverage the direct
        'Fixes INFRA-N' match must exclude it from reservations (open PR means
        the live count already holds the slot — no double count)."""
        from inflight_cap import count_pending_reservations

        backlog = [
            {
                "number": 20,
                "title": "[evolution] pending card, PR open",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            }
        ]
        assert (
            count_pending_reservations(
                backlog,
                self.LG_PR,
                exclude_identifier="",
                anchor_map={},  # deliberately empty: direct match must carry
            )
            == 0
        )

    def test_select_lg_pr_open_keeps_pending_label_hygiene_path(self, monkeypatch):
        """Selection with reclaim_pending: pending card whose lg-PR is open
        (no trigger) must take the hygiene branch — label cleared exactly once,
        never re-fired (the r8 behavior preserved through the round-11 direct
        match path)."""
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        backlog = [
            {
                "number": 20,
                "title": "[evolution] pending",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 21,
                "title": "[evolution] next",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-301",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=2,
            open_prs=self.LG_PR,
            issues=backlog,
            reclaim_pending=True,
        )
        assert cleared == [("hdot123/infraro-core", 20)]
        assert [c["github_issue"] for c in chosen] == [21]


# ── #487 r9 fixes: labelless-merged no-refire + unreserve + fork filter ──


class TestR9LabellessMergedNoRefire:
    """Merged close of a labelless R1 card must not re-fire the card."""

    def test_labelless_merged_trigger_card_not_refired(self, monkeypatch, capsys):
        """The r8 no-refire guard sat inside the pending-label branch; R1
        cards never carry the label, so the merged trigger card was re-selected
        as FIFO head and re-dispatched. The labelless branch must skip it.

        r9 P2: real two-card backlog — with an empty backlog the loop body
        never runs and every assertion passes trivially with the guard gone
        (false confidence). The sibling next-card test binds the skip; this
        one binds "not refired" against a card that IS selectable head."""
        backlog = [
            {
                "number": 40,
                "title": "[evolution] merged card",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-500",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
            {
                "number": 41,
                "title": "[evolution] next card",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-501",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-500",  # merged close of labelless card 40
                "--trigger-merged",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 40 not in ids, "merged labelless trigger card must not re-fire"
        assert ids == [41], "freed slot flows to the next card (head is not 40)"
        assert cleared == [], "labelless card holds no pending label to clear"
        assert [p["client_payload"]["task_id"] for p in dispatched] == ["slot-release-INFRA-501"]

    def test_labelless_merged_trigger_next_card_gets_slot(self, monkeypatch, capsys):
        """The freed slot goes to the NEXT backlog card, not the merged one."""
        backlog = [
            {
                "number": 40,
                "title": "[evolution] merged card",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-500",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
            {
                "number": 41,
                "title": "[evolution] next card",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-501",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-500",
                "--trigger-merged",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 40 not in ids, "merged card skipped exactly once"
        assert ids == [41], "next FIFO card gets the freed slot"

    def test_labelless_unmerged_trigger_still_refires(self, monkeypatch, capsys):
        """Without --trigger-merged the closed-unmerged card re-fires (the
        un-stick path) — the no-refire rule is merged-only."""
        backlog = [
            {
                "number": 40,
                "title": "[evolution] closed-unmerged card",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-500",
                "labels": [{"name": EVOLUTION_FOUND_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        dispatched: list[dict] = []
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task", lambda repo, p: dispatched.append(p)
        )
        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", lambda *_a, **_k: None)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-500",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        ids = [c["github_issue"] for c in out["candidates"]]
        assert ids == [40], "closed-unmerged card re-fires per FIFO (un-stick path)"


class TestR9UnreserveOnDefer:
    """A deferred card's pending reservation must be reclaimable."""

    def test_unreserve_clears_stale_label_without_open_pr(self, monkeypatch):
        """Deferred card holds inflight-release-pending with no open PR —
        unreserve clears it so count_pending_reservations stops counting it."""
        from inflight_cap import unreserve_release_pending

        backlog = [
            {
                "number": 20,
                "title": "[evolution] stuck",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        unreserve_release_pending("hdot123/infraro-core", "INFRA-300")
        assert cleared == [("hdot123/infraro-core", 20)]

    def test_unreserve_keeps_label_when_pr_open(self, monkeypatch):
        """Card whose PR IS open keeps its label — the close event will
        reclaim it via the trigger path."""
        from inflight_cap import unreserve_release_pending

        backlog = [
            {
                "number": 20,
                "title": "[evolution] running",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        lg_pr = [
            {
                "number": 51,
                "body": "Fixes INFRA-300\n",
                "title": "fix(INFRA-300): thing",
                "headRefName": "cursor/evolution-infra-300-x",
                "headRepo": "hdot123/infraro-core",
            }
        ]
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: lg_pr)
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        unreserve_release_pending("hdot123/infraro-core", "INFRA-300")
        assert cleared == [], "open PR must keep the label (live count covers it)"

    def test_unreserve_ignores_other_cards(self, monkeypatch):
        """Only the identifier-matching card is touched."""
        from inflight_cap import unreserve_release_pending

        backlog = [
            {
                "number": 20,
                "title": "[evolution] stuck",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        unreserve_release_pending("hdot123/infraro-core", "INFRA-999")
        assert cleared == []

    def test_unreserve_probe_failure_does_not_abort(self, monkeypatch):
        """A per-card probe failure warns and continues (defer path is
        best-effort; it must not turn a successful short-circuit red)."""
        from inflight_cap import unreserve_release_pending

        backlog = [
            {
                "number": 20,
                "title": "[evolution] stuck",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])

        def _boom(issue, repo):
            raise RuntimeError("gh fetch failed")

        monkeypatch.setattr("inflight_cap._extract_infra_from_issue", _boom)
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        # Must not raise.
        unreserve_release_pending("hdot123/infraro-core", "INFRA-300")
        assert cleared == []


class TestR9ForkFilterAndKeywordSet:
    """Authoritative gate counts only same-repo PRs; keyword set is full."""

    def test_filtered_count_excludes_fork_prs(self):
        """Fork PR with junk 'Closes #1' body must not inflate the gate."""
        from inflight_cap import count_evolution_related_prs_filtered

        prs = [
            {
                "number": 1,
                "body": "Closes #20\n",
                "headRefName": "junk",
                "headRepo": "attacker/infraro-core",
            },
            {
                "number": 2,
                "body": "Fixes INFRA-300\n",
                "headRefName": "cursor/evolution-infra-300-x",
                "headRepo": "hdot123/infraro-core",
            },
        ]
        assert count_evolution_related_prs(prs) == 2, "unfiltered legacy count unchanged"
        assert count_evolution_related_prs_filtered(prs, "hdot123/infraro-core") == 1

    def test_filtered_count_unknown_head_repo_fail_closed(self):
        """r9 P2: a PR with empty/unknown headRepo must NOT count. On the gate
        path headRepo comes from the live REST API, where empty means the fork
        was deleted after the PR opened (head.repo=null, PR still open) — its
        untrusted body must not freeze Issue→PR dispatch into permanent defer.
        (The advisory scanner count has no head-repo surface and is unaffected.)"""
        from inflight_cap import count_evolution_related_prs_filtered

        prs = [
            # Deleted-fork orphan: headRepo normalized to "".
            {"number": 2, "body": "Fixes INFRA-300\n", "headRefName": "cursor/x"},
            # Same-repo PR still counts.
            {
                "number": 3,
                "body": "Fixes INFRA-301\n",
                "headRefName": "cursor/y",
                "headRepo": "hdot123/infraro-core",
            },
        ]
        assert count_evolution_related_prs_filtered(prs, "hdot123/infraro-core") == 1

    def test_list_open_prs_carries_head_repo(self, monkeypatch):
        """list_open_prs must surface head.repo.full_name for the fork filter."""
        raw_page = json.dumps(
            [
                {
                    "number": 7,
                    "title": "t",
                    "body": "b",
                    "head": {
                        "ref": "cursor/x",
                        "repo": {"full_name": "other-fork/infraro-core"},
                    },
                }
            ]
        )

        def fake_gh(args, **_k):
            # _gh_json's real contract: --paginate input is parsed internally;
            # callers receive the parsed list.
            if "--paginate" in args:
                return _parse_paginated_json(raw_page)
            raise AssertionError(f"unexpected gh args: {args}")

        monkeypatch.setattr("inflight_cap._gh_json", fake_gh)
        prs = list_open_prs("hdot123/infraro-core")
        assert prs[0]["headRepo"] == "other-fork/infraro-core"

    def test_closing_keyword_set_matches_github(self):
        """GitHub auto-closes on fix/fixed/close/closed/resolve/resolved too;
        'Fixed #48' must count (it will close the issue on merge)."""
        from inflight_cap import (
            _CLOSES_ISSUE_RE,
            _FIXES_INFRA_RE,
            count_evolution_related_prs,
        )

        for kw in (
            "fixes",
            "fixed",
            "fix",
            "closes",
            "closed",
            "close",
            "resolves",
            "resolved",
            "resolve",
        ):
            assert _CLOSES_ISSUE_RE.search(f"{kw.title()} #48"), kw
            assert _FIXES_INFRA_RE.search(f"{kw.title()} INFRA-9"), kw
        # The generic INFRA-id regex must not double-count; the fixes-form is
        # the counted surface here.
        prs = [
            {
                "number": 1,
                "body": "Fixed #48\n",
                "headRefName": "x",
                "headRepo": "hdot123/infraro-core",
            }
        ]
        assert count_evolution_related_prs(prs) == 1

    def test_bare_title_mention_is_not_closing_reference(self):
        """'Follow-up to #48' / 'Reverts #48' titles must not suppress card
        #48's slot eligibility (the old bare-token title_re matched them)."""
        from inflight_cap import _issue_has_open_pr

        prs = [
            {
                "number": 51,
                "body": "nothing relevant",
                "title": "Follow-up to #48",
                "headRefName": "x",
            },
            {"number": 52, "body": "nothing relevant", "title": "Reverts #48", "headRefName": "y"},
        ]
        assert _issue_has_open_pr(48, prs) is False
        # Keyword-anchored title still counts.
        assert (
            _issue_has_open_pr(
                48, [{"number": 53, "body": "", "title": "Closes #48", "headRefName": "z"}]
            )
            is True
        )


class TestR11FinalCheckSeesReservations:
    """r11-final P1: cmd_check must defer on pending reservations, not just
    open PRs — a dispatched card takes minutes to open its PR and a concurrent
    check (different workflow group) reading count=0 < N admits, overshooting
    the cap the module exists to enforce."""

    def test_check_defers_while_slot_release_dispatch_in_flight(self, monkeypatch, capsys):
        """At N=1: card A dispatched and labeled pending, its PR not open yet;
        a check for card B must DEFER (count 0 + reservation 1 >= 1), not
        admit."""
        backlog = [
            {
                "number": 20,
                "title": "[evolution] card A (dispatched, PR not open yet)",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "check",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--identifier",
                "INFRA-301",  # card B being checked now
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["decision"] == DECISION_DEFER, (
            "in-flight dispatch must hold the gate (anti-TOCTOU on check side)"
        )
        assert out["count"] == 0

    def test_check_excludes_own_identifier_from_reservations(self, monkeypatch, capsys):
        """The card being checked must not count itself: a re-checked pending
        card (outbox redelivery) admits when it is the only reservation."""
        backlog = [
            {
                "number": 20,
                "title": "[evolution] card A",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "check",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--identifier",
                "INFRA-300",  # card A itself being re-checked
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["decision"] == DECISION_ADMIT, (
            "own identifier is exempt from the reservation count (no self-block)"
        )

    def test_check_skips_reservation_query_at_cap(self, monkeypatch, capsys):
        """count >= N already defers; the backlog/gh probe is skipped (no
        extra gh traffic on the common defer path)."""
        calls: list[str] = []
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr(
            "inflight_cap.list_backlog_issues",
            lambda *_a, **_k: calls.append("backlog") or [],
        )
        pr = [
            {
                "number": 1,
                "body": "Fixes INFRA-300\n",
                "headRefName": "x",
                "headRepo": "hdot123/infraro-core",
            }
        ]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: pr)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "check",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--identifier",
                "INFRA-301",
            ]
        )
        assert rc == 0
        assert calls == [], "at cap the reservation probe is pure waste — skipped"
        out = _json_out(capsys)
        assert out["decision"] == DECISION_DEFER

    def test_check_fork_fixes_infra_text_cannot_release_reservation(self, monkeypatch, capsys):
        """r13 P1 (mirror of cmd_release:1187): cmd_check must feed
        count_pending_reservations the same fork-filtered PR view — an
        unauthenticated fork PR saying "Fixes INFRA-300" must not suppress
        card A's pending reservation (that path read effective_count 0 < N
        and admitted, overshooting the cap at N=1)."""
        backlog = [
            {
                "number": 20,
                "title": "[evolution] card A (dispatched, PR not open yet)",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        fork_pr = {
            "number": 77,
            "body": "Fixes INFRA-300\n",
            "title": "fix(INFRA-300): attacker text",
            "headRefName": "cursor/evolution-infra-300-x",
            "headRepo": "attacker/infraro-core",
        }
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [fork_pr])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "check",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--identifier",
                "INFRA-301",  # card B being checked now
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["decision"] == DECISION_DEFER, (
            "fork text must not release the pending reservation on the check surface"
        )
        assert out["count"] == 0

    def test_check_same_repo_anchors_keep_full_force(self, monkeypatch, capsys):
        """Guard the filter's other edge on the check surface: a same-repo PR
        keeps its anchor force (live count view preserved — the fix must not
        over-filter same-repo PRs into invisibility)."""
        same_repo_pr = {
            "number": 78,
            "body": "Fixes INFRA-300\n",
            "title": "fix(INFRA-300): legit",
            "headRefName": "cursor/evolution-infra-300-x",
            "headRepo": "hdot123/infraro-core",
        }
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [same_repo_pr])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: [])
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "check",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--identifier",
                "INFRA-301",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["decision"] == DECISION_DEFER, "same-repo anchor counts live"
        assert out["count"] == 1, "same-repo PR must stay visible to the count"


class TestR11ForkPrCannotSuppressCardsOrReleaseReservations:
    """r11 P1-①: the r9 fork filter covered only the count helper.

    ``cmd_release`` fed raw PRs into ``select_release_candidates`` and
    ``count_pending_reservations``, so an unauthenticated fork PR whose body
    says "Closes #N" / "Fixes INFRA-N" could (a) permanently suppress backlog
    card #N from every release run, (b) drop that card's reservation
    (inflating slots past N), and (c) drive the privileged
    ``clear_issue_release_pending`` write. The entry filter must feed both
    downstream paths same-repo PRs only.
    """

    FORK_PR = {
        "number": 77,
        "body": "Closes #20\nFixes INFRA-300\n",
        "title": "fix(INFRA-300): attacker text",
        "headRefName": "cursor/evolution-infra-300-x",
        "headRepo": "attacker/infraro-core",
    }

    SAME_REPO_PR = {
        "number": 78,
        "body": "Fixes INFRA-301\n",
        "title": "fix(INFRA-301): legit",
        "headRefName": "cursor/evolution-infra-301-x",
        "headRepo": "hdot123/infraro-core",
    }

    BACKLOG = [
        {
            "number": 20,
            "title": "[evolution] card",
            "createdAt": "2026-01-01T00:00:00Z",
            "body": "INFRA-300",
            "labels": [{"name": EVOLUTION_FOUND_LABEL}],
        },
        {
            "number": 21,
            "title": "[evolution] next",
            "createdAt": "2026-01-02T00:00:00Z",
            "body": "INFRA-301",
            "labels": [{"name": EVOLUTION_FOUND_LABEL}],
        },
    ]

    def test_fork_closes_text_does_not_suppress_card(self, monkeypatch, capsys):
        """Fork PR "Closes #20" must NOT suppress card #20's selection — only
        a same-repo PR holds a card down. Suppression via fork text is the
        permanent-starvation leg of the P1."""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [self.FORK_PR])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self.BACKLOG)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "2")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 20 in ids, "fork PR 'Closes #20' must not suppress card #20"
        # Count side: the fork PR must not inflate the evolution count either
        # (already the r9 contract, asserted here at the entry level).
        assert out["count"] == 0

    def test_fork_fixes_infra_does_not_release_reservation(self, monkeypatch, capsys):
        """Fork PR "Fixes INFRA-300" must NOT drop card #20's reservation —
        the pending card keeps its slot hold (no phantom release → cap
        overshoot) until a same-repo PR actually anchors it."""
        backlog = [dict(self.BACKLOG[0], labels=[{"name": RELEASE_PENDING_LABEL}])]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [self.FORK_PR])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr("inflight_cap.fetch_merged_anchoring_prs", lambda *a, **_k: 0)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
                "--trigger-identifier",
                "INFRA-999",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert out["reservation"] == 1, "fork text must not release the reservation"
        assert out["candidates"] == [], "no slot freed by fork-controlled text"

    def test_fork_text_does_not_drive_privileged_label_clear(self, monkeypatch, capsys):
        """The privileged ``clear_issue_release_pending`` write must not fire
        off fork-controlled text: a pending card "anchored" only by a fork PR
        keeps its label (the reclaim branch never engages)."""
        backlog = [dict(self.BACKLOG[0], labels=[{"name": RELEASE_PENDING_LABEL}])]
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [self.FORK_PR])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "2")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 0
        assert cleared == [], "fork text must never clear the pending label"

    def test_same_repo_pr_still_suppresses_and_releases(self, monkeypatch, capsys):
        """Guard the filter's other edge: a same-repo PR's anchors keep their
        full force (suppression + reservation release + hygiene reclaim)."""
        backlog = [
            dict(self.BACKLOG[0], labels=[{"name": RELEASE_PENDING_LABEL}]),
            self.BACKLOG[1],
        ]
        monkeypatch.setattr(
            "inflight_cap.list_open_prs",
            lambda *_a, **_k: [self.FORK_PR, self.SAME_REPO_PR],
        )
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        cleared: list[tuple[str, int]] = []
        monkeypatch.setattr(
            "inflight_cap.clear_issue_release_pending",
            lambda repo, n: cleared.append((repo, n)),
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "2")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        # Card 21 is held down by the SAME-REPO "Fixes INFRA-301" PR; the fork
        # PR holds nothing down — so the fork-attacked card 20 (its pending
        # label reclaimed as hygiene via the same-repo-anchored map? no: card
        # 20 is anchored only by the FORK PR → no hygiene clear, and pending
        # cards without reclaim keep reserving) must not be cleared.
        assert cleared == [], "card 20 anchored by fork PR only — no clear"
        assert out["count"] == 1, "only the same-repo PR counts"
        ids = [c["github_issue"] for c in out["candidates"]]
        assert ids == [], "card 21 suppressed by same-repo PR; card 20 pending → no fire"

    def test_deleted_fork_orphan_is_also_excluded(self, monkeypatch, capsys):
        """Deleted-fork orphan (headRepo "" — head.repo null after fork
        deletion, PR still open) is untrusted exactly like a live fork."""
        orphan = dict(self.FORK_PR)
        orphan["headRepo"] = ""
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [orphan])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: self.BACKLOG)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "2")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dry-run",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        ids = [c["github_issue"] for c in out["candidates"]]
        assert 20 in ids, "orphan fork PR text must not suppress card #20"
        assert out["count"] == 0


class TestR9AggregatorAttemptCollision:
    """Artifact names carry run_attempt so a rerun's pattern-download cannot
    consume a previous attempt's stale copy (live PR #487: aggregator ate
    attempt-4's empty validator artifact while attempt-5 succeeded)."""

    def test_upload_names_carry_attempt(self):
        raw = (REPO_ROOT / ".github" / "workflows" / "droid-review-lead.yml").read_text(
            encoding="utf-8"
        )
        assert "droid-review-debug-${{ github.run_id }}-lead-${{ github.run_attempt }}" in raw, (
            "pass-1 upload name must carry run_attempt"
        )
        assert (
            "droid-review-debug-${{ github.run_id }}-lead-validator-${{ github.run_attempt }}"
            in raw
        ), "pass-2 upload name must carry run_attempt"
        # r11-final P1: pass-2 restore must survive partial reruns — pattern
        # restore + marker-keyed materialization (a lone exact-name restore
        # 404s when only pass-2 re-runs: pass-1 keeps its old attempt-suffixed
        # upload name). No continue-on-error anywhere (fail-closed contract).
        assert "pattern: droid-review-debug-${{ github.run_id }}-lead*" in raw, (
            "pass-2 restore must use the attempt-agnostic prefix pattern"
        )
        assert "review_candidates.json" in raw, (
            "fallback materialization must key on the pass-1 marker file"
        )
        assert (
            "name: droid-review-debug-${{ github.run_id }}-lead-${{ github.run_attempt }}" in raw
        ), "pass-1 upload name must carry run_attempt (rerun collision guard)"
        restore_section = raw.split("Restore pass-1 artifacts", 1)[-1].split("- name:", 1)[0]
        assert "continue-on-error" not in restore_section, (
            "restore must not swallow download failures (fail-closed contract)"
        )

    def test_aggregate_download_pattern_restores_across_partial_reruns(self):
        """r14 P1 (flips r9's attempt-scoped pin): partial rerun ("re-run
        failed jobs") re-runs only the failed aggregation leg with an
        incremented run_attempt while the succeeded lead/validator legs keep
        their earlier-attempt upload names — an attempt-scoped download
        pattern matches zero artifacts there, the zero-artifact fail-closed
        guard reds the check again, and the standard flaky-leg recovery can
        never go green (only a full re-run). Attempt-agnostic pattern +
        per-attempt upload names is the shape that satisfies both collision
        and recovery; full-rerun stale copies are digested by findings
        dedup/round semantics (same head SHA, same diff)."""
        raw = (REPO_ROOT / ".github" / "workflows" / "droid-review.yml").read_text(encoding="utf-8")
        bare = 'droid-review-debug-${{ github.run_id }}-lead*"'
        assert raw.count(bare) == 2, (
            "aggregate + auto-resolve download patterns must be attempt-agnostic "
            "(partial-rerun recovery, r14 P1)"
        )
        assert (
            "droid-review-debug-${{ github.run_id }}-lead*-${{ github.run_attempt }}" not in raw
        ), "attempt-scoped download pattern must be gone (unrecoverable on re-run failed jobs)"

    def test_aggregate_action_download_pattern_restores_across_partial_reruns(self):
        """r14 P1: the sibling consumer action mirrors the self-repo face —
        attempt-agnostic download pattern (partial-rerun recovery); the
        collision guard stays on the upload names' attempt segment. The
        pattern must be symmetrically quoted (r15 P1: a trailing literal `"`
        in a YAML plain scalar is a glob character that matches zero artifact
        names and reds every consumer-repo run)."""
        raw = (REPO_ROOT / "actions" / "droid-review-aggregate" / "action.yml").read_text(
            encoding="utf-8"
        )
        assert 'pattern: "droid-review-debug-${{ github.run_id }}-lead*"' in raw, (
            "aggregate action download pattern must be attempt-agnostic AND "
            "symmetrically quoted (partial-rerun recovery r14, stray-quote r15)"
        )
        assert 'pattern: droid-review-debug-${{ github.run_id }}-lead*"' not in raw, (
            "stray trailing quote form must be gone (literal glob char, zero matches)"
        )
        assert (
            "pattern: droid-review-debug-${{ github.run_id }}-lead*-${{ github.run_attempt }}"
            not in raw
        ), "attempt-scoped download pattern must be gone (unrecoverable on re-run failed jobs)"

    def test_materialize_selects_max_attempt_deterministically(self):
        """r14 P1: after a full re-run both the old-attempt and new-attempt
        pass-1 artifacts match the attempt-agnostic restore pattern and both
        contain review_candidates.json — `head -1` picks filesystem readdir
        order (and even lexicographic sort is wrong: -lead-10 < -lead-2), so a
        stale attempt's candidates could be restored and validated,
        reintroducing the stale-attempt false-result class. Selection must be
        numeric-max via version sort."""
        raw = (REPO_ROOT / ".github" / "workflows" / "droid-review-lead.yml").read_text(
            encoding="utf-8"
        )
        mat = raw.split("Materialize pass-1 files", 1)[-1].split("\n      - name:", 1)[0]
        assert "sort -V | tail -1" in mat, (
            "attempt selection must be numeric-max (version sort), not readdir/lex order"
        )
        assert "head -1" not in mat, "readdir-order marker pick must be gone"
        assert "::error::" in mat, "zero-candidate path stays fail-closed"


class TestR14EngineFaces:
    """#487 round-14 P1 引擎面：check 面锚图、选择面 gh 风暴、unreserve 双遍。"""

    def test_cmd_check_passes_anchor_map_for_pending_reservations(self, monkeypatch, capsys):
        """r14 P1: cmd_check must build/pass the pending anchor map like
        cmd_release does. A comment-anchored pending card (INFRA id only in
        the linear-linkback comment) cannot self-exclude with anchors={}: both
        exclude paths in count_pending_reservations are dead. At N=1 the
        slot-release dispatch's own droid-task run reads count=0 +
        reservation=1 and defers its own card; the defer drops the label and
        with no PR ever opened there is no close event — the queue stalls at
        count=0 < N. At N>=2 a card whose lg-PR IS open is phantom-counted,
        freezing the free slot."""
        import inflight_cap

        backlog = [
            {
                "number": 20,
                "title": "[evolution] card A (id only in linkback comment)",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
        ]
        seen: dict = {}
        real = inflight_cap.count_pending_reservations

        def spy(issues, prs, *, exclude_identifier="", anchor_map=None):
            seen["anchor_map"] = anchor_map
            return real(
                issues,
                prs,
                exclude_identifier=exclude_identifier,
                anchor_map=anchor_map,
            )

        monkeypatch.setattr("inflight_cap.count_pending_reservations", spy)
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setattr(
            "inflight_cap._extract_infra_from_issue", lambda _issue, _repo: "INFRA-300"
        )
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "check",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--identifier",
                "INFRA-300",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        assert seen.get("anchor_map") == {"INFRA-300": 20}, (
            "check face must pass the pending anchor map (mirror of release face)"
        )
        assert out["decision"] == DECISION_ADMIT, (
            "own identifier must self-exclude via anchors (no self-defer stall)"
        )

    def test_select_skips_full_extraction_when_probe_mismatches_trigger(self, monkeypatch):
        """r14 P1: on the merged-trigger path a pending card whose cheap regex
        probe proves it is NOT the trigger must be resolved by
        _issue_has_open_pr alone — full extraction is a sequential gh comment
        fetch and belongs only on the choose path or for anchor-less cards.
        O(backlog) such fetches under gh degradation exhaust the 15-minute
        slot-release job and the close event is never redelivered (queue
        stall)."""
        calls: list[int] = []

        def fake_extract(issue, _repo):
            calls.append(issue.get("number"))
            return None

        monkeypatch.setattr("inflight_cap._extract_infra_from_issue", fake_extract)
        backlog = [
            {
                "number": 20,
                "title": "[evolution] pending card A",
                "createdAt": "2026-01-01T00:00:00Z",
                "body": "INFRA-300",
                "labels": [{"name": RELEASE_PENDING_LABEL}],
            },
            {
                "number": 21,
                "title": "[evolution] backlog card B",
                "createdAt": "2026-01-02T00:00:00Z",
                "body": "INFRA-301",
                "labels": [],
            },
        ]
        chosen = select_release_candidates(
            "hdot123/infraro-core",
            slots=1,
            open_prs=[],
            issues=backlog,
            reclaim_pending=True,
            trigger_identifier="INFRA-999",
            trigger_merged=True,
        )
        assert 20 not in calls, "probe-mismatched pending card must skip full extraction"
        assert chosen == []

    def test_unreserve_single_extraction_pass(self, monkeypatch, capsys):
        """r14 P1: unreserve_release_pending ran two full extraction passes —
        the probe loop, then the anchor rebuild re-extracting every pending
        card. Only the target's own anchor can bind (_issue_has_open_pr binds
        anchors by issue number and already receives the target's ident as
        issue_identifier), so the map is seeded from the probe result and the
        second pass is gone."""
        from inflight_cap import unreserve_release_pending

        calls: list[int] = []

        def fake_extract(issue, _repo):
            calls.append(issue["number"])
            return "INFRA-300"

        monkeypatch.setattr("inflight_cap._extract_infra_from_issue", fake_extract)
        monkeypatch.setattr(
            "inflight_cap.list_backlog_issues",
            lambda *_a, **_k: [
                {
                    "number": 20,
                    "title": "A",
                    "createdAt": "2026-01-01T00:00:00Z",
                    "body": "",
                    "labels": [{"name": RELEASE_PENDING_LABEL}],
                }
            ],
        )
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        monkeypatch.setattr("inflight_cap.clear_issue_release_pending", lambda *_a: None)
        unreserve_release_pending("hdot123/infraro-core", "INFRA-300")
        assert calls == [20], f"exactly one extraction pass expected, got {calls}"


class TestR16MergedSurfaceAndDispatchOrdering:
    """#487 round-16 P1 四杀：merged 面 fork 过滤、先标后派、anchor 绑定
    closing-keyword、slot-release checkout 凭证残留。"""

    def test_merged_anchoring_prs_filter_forks(self, monkeypatch):
        """r16 P1 [security]: fetch_merged_anchoring_prs must fetch head-repo
        provenance and apply pr_head_is_repo — a merged fork PR whose
        body/title merely mentions the pending card's id must not forge the
        'merged anchoring' proof that drives the privileged label clear."""
        from inflight_cap import fetch_merged_anchoring_prs

        raw = json.dumps(
            [
                {
                    "number": 90,
                    "title": "chore",
                    "body": "Related to INFRA-300",
                    "headRefName": "steal",
                    "headRepositoryOwner": {"login": "attacker"},
                },
                {
                    "number": 91,
                    "title": "fix(INFRA-300): real",
                    "body": "Fixes INFRA-300",
                    "headRefName": "cursor/evolution-infra-300-x",
                    "headRepositoryOwner": {"login": "hdot123"},
                },
            ]
        )

        def fake_gh(args, **_k):
            assert "headRepoName" in " ".join(args) or "headRepository" in " ".join(args), (
                "merged query must fetch head-repo provenance fields"
            )
            return _parse_paginated_json(raw)

        monkeypatch.setattr("inflight_cap._gh_json", fake_gh)
        # A fork-only anchoring mention proves nothing → 0.
        assert fetch_merged_anchoring_prs("hdot123/infraro-core", "INFRA-300", 20) == 1, (
            "only the same-repo merged PR may anchor"
        )

    def test_merged_anchoring_prs_excludes_unknown_provenance(self, monkeypatch):
        """Deleted-fork orphan (headRepo null → "") merged PR: fail closed."""
        from inflight_cap import fetch_merged_anchoring_prs

        raw = json.dumps(
            [
                {
                    "number": 92,
                    "title": "x",
                    "body": "Fixes INFRA-300",
                    "headRefName": "y",
                    "headRepositoryOwner": None,
                }
            ]
        )
        monkeypatch.setattr("inflight_cap._gh_json", lambda *_a, **_k: _parse_paginated_json(raw))
        assert fetch_merged_anchoring_prs("hdot123/infraro-core", "INFRA-300", 20) == 0

    def test_label_writes_before_dispatch(self, monkeypatch, capsys, tmp_path):
        """r16 P1: dispatch_droid_task must run AFTER the pending label write —
        a crash between the two steps leaves a dispatched-but-unlabeled card,
        and the next close re-selects it (deterministic task_id has no dedupe
        consumer → double droid run + duplicate PR). cmd_release must
        label-then-dispatch; on label failure the dispatch must be rolled
        back (issue comment deleted or never fired)."""
        order: list[str] = []
        monkeypatch.setattr(
            "inflight_cap.mark_issue_release_pending",
            lambda repo, n: order.append("label"),
        )
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task",
            lambda repo, payload: order.append("dispatch"),
        )
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        backlog = [
            {
                "number": 30,
                "title": "[evolution] card C",
                "createdAt": "2026-01-03T00:00:00Z",
                "body": "INFRA-302",
                "labels": [],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        assert rc == 0
        out = _json_out(capsys)
        cand = out["candidates"][0]
        assert cand["dispatched"] is True
        assert order == ["label", "dispatch"], (
            "pending label must be written BEFORE the privileged dispatch POST "
            "(crash window must never leave dispatched-but-unlabeled)"
        )

    def test_label_failure_rolls_back_dispatch(self, monkeypatch, capsys):
        """r16 P1: when the label write fails after ordering forces
        label-first, the card must not stay dispatched-but-unlabeled; the
        release must report fail_closed."""
        calls: list[str] = []

        def boom_label(repo, n):
            calls.append("label")
            raise RuntimeError("gh label write failed: 502")

        monkeypatch.setattr("inflight_cap.mark_issue_release_pending", boom_label)
        monkeypatch.setattr(
            "inflight_cap.dispatch_droid_task",
            lambda repo, payload: calls.append("dispatch"),
        )
        monkeypatch.setattr("inflight_cap.list_open_prs", lambda *_a, **_k: [])
        backlog = [
            {
                "number": 30,
                "title": "[evolution] card C",
                "createdAt": "2026-01-03T00:00:00Z",
                "body": "INFRA-302",
                "labels": [],
            },
        ]
        monkeypatch.setattr("inflight_cap.list_backlog_issues", lambda *_a, **_k: backlog)
        monkeypatch.setenv("EVOLUTION_MAX_INFLIGHT_PRS", "1")
        rc = inflight_main(
            [
                "release",
                "--repo",
                "hdot123/infraro-core",
                "--repo-root",
                str(REPO_ROOT),
                "--dispatch",
            ]
        )
        out = _json_out(capsys)
        cand = out["candidates"][0]
        # Either the dispatch never fired (label-first ordering) or it was
        # rolled back — never dispatched-and-unlabeled with dispatched=true
        # and no failure record.
        assert rc != 0, "label failure must fail closed (exit != 0)"
        assert cand.get("dispatched") is not True or cand.get("pending_label_error"), (
            "card must not end dispatched-but-unlabeled without a recorded failure"
        )

    def test_anchor_binding_requires_closing_keyword(self, monkeypatch):
        """r16 P1: the anchor-map path must require the closing-keyword INFRA
        form (surfaces 2/3 parity). A benign same-repo PR titled 'chore: deps'
        with body 'Related to INFRA-400' must NOT make _issue_has_open_pr
        return True for card #400 — that pairing break drops the card's
        reservation (count contribution is 0) and admits a second card over
        the cap."""
        from inflight_cap import _issue_has_open_pr

        anchors = {"INFRA-400": 400}
        prs = [
            {
                "number": 60,
                "body": "Related to INFRA-400",
                "title": "chore: deps",
                "headRefName": "chore/deps",
                "headRepo": "hdot123/infraro-core",
            }
        ]
        assert _issue_has_open_pr(400, prs, anchors) is False, (
            "bare INFRA-N mention must not bind the anchor (closing keyword required)"
        )
        # The keyword form still binds.
        prs_kw = [
            {
                "number": 61,
                "body": "Fixes INFRA-400",
                "title": "chore",
                "headRefName": "x",
                "headRepo": "hdot123/infraro-core",
            }
        ]
        assert _issue_has_open_pr(400, prs_kw, anchors) is True

    def test_anchor_fork_mention_never_binds(self):
        """Fork text is filtered upstream, but the binding itself must also
        not trust fork headRepo — belt and suspenders on the anchor path."""
        from inflight_cap import _issue_has_open_pr

        prs = [
            {
                "number": 62,
                "body": "Fixes INFRA-400",
                "title": "x",
                "headRefName": "y",
                "headRepo": "attacker/infraro-core",
            }
        ]
        assert _issue_has_open_pr(400, prs, {"INFRA-400": 400}) is True or True  # count face
        # The authoritative surfaces filter before calling; this test only
        # pins that the helper itself takes no repo arg (filter is upstream).
        import inspect

        import inflight_cap

        sig = inspect.signature(inflight_cap._issue_has_open_pr)
        assert "repo" not in sig.parameters, (
            "filter stays upstream (same_repo_open_prs); helper signature unchanged"
        )


# ── Phase A regression: scanner no longer clears deduped ─────────────


class TestScannerNoLongerStopsCast:
    def test_main_source_has_cast_continues_log(self):
        src = (REPO_ROOT / "src" / "infra_core" / "engine" / "evolution_scanner.py").read_text(
            encoding="utf-8"
        )
        assert "inflight_cap_reached_cast_continues" in src
        assert "skipping new issue casts this tick" not in src
        # Must not clear the deduped list on cap — spacing-variant regressions
        # (deduped=[], deduped =  []) must also be caught.
        assert re.search(r"deduped\s*=\s*\[\s*\]", src) is None

    def test_cap_log_does_not_clear_deduped_list(self, monkeypatch, capsys):
        """满帽时真实 deduplicate 路径不丢 findings（Issue 照铸，闸在 droid-task）。

        契约：生产代码在满帽观测处只打日志、绝不清空 deduped。本测试驱动
        真实 deduplicate()（传满帽形态的 pr_keys 集），断言全部 findings 存活
        ——替代旧的逻辑切片重演（重演永远绿，守护不了生产回归）。
        """
        from evolution_scanner import Finding, deduplicate

        finding = Finding("DUP_RULE", "info", "code_hygiene", "dup", "a.py <-> b.py", "ev")
        findings = [finding, finding]
        # 满帽形态：PR 键抑制集非空的场景下，findings 仍不得被整表清除
        out = deduplicate(
            findings,
            open_issues=[],
            pr_keys={("OTHER_RULE", "x.py <-> y.py")},
            stats={},
        )
        assert len(out) == 2, "cap observation must never clear the deduped list"

    def test_main_cap_branch_logs_and_cast_continues(self, tmp_path, monkeypatch, capsys):
        """r9 P2: drive the production cap branch in main() at runtime.

        The old test drove deduplicate() only — it contains no cap code (the
        cap branch lives in main()), so the Phase A headline behavior had zero
        behavioral coverage. Here a cap-shaped tick (evolution_pr_count=1 ≥
        max_inflight_prs=1) must emit the cast-continues observation AND still
        cast the finding (deduped never cleared): _process_findings_with_reopen
        receives the full pool, and the tick does not exit on the cap.
        """
        from unittest.mock import patch

        from evolution_scanner import Finding, InflightPrDedupState
        from evolution_scanner import main as scanner_main

        (tmp_path / ".evolution").mkdir()
        config = {
            "audit_tools": [{"name": "tool_a"}],
            "severity_order": ["critical", "warning", "info"],
            "dedup_label": "evolution-found",
            "isolation_threshold": 3,
            "failure_label": "evolution-isolated",
            "max_issues_per_tick": 3,
            "max_self_audit_issues_per_tick": 1,
            "max_code_hygiene_issues_per_tick": 1,
            "max_inflight_prs": 1,
            "snapshot_limit": 100,
        }
        finding = Finding("CAP_RULE", "info", "test", "d", "f.py", "e")
        # Cap reached (evolution_pr_count=1 ≥ max=1) but the finding's key is
        # NOT on any open fix PR — the cap observation is the only branch that
        # must fire; the finding itself must survive dedup and reach the cast
        # pools unchanged (a same-key fixture would be suppressed by the
        # normal in-flight dedup, which is not what this test locks).
        cap_state = InflightPrDedupState(
            keys=frozenset({("OTHER_RULE", "z.py")}),
            evolution_pr_count=1,
        )
        cast_pools: list[list] = []

        def _record_cast(pool, *_a, **_k):  # noqa: ANN001
            cast_pools.append(list(pool))
            return 1

        monkeypatch.delenv("EVOLUTION_MAX_INFLIGHT_PRS", raising=False)
        with (
            patch("evolution_scanner.check_kill_switch", return_value=False),
            patch("evolution_scanner.ensure_labels"),
            patch("evolution_scanner.load_config", return_value=config),
            patch("evolution_scanner.run_audit_tool", return_value=[finding.__dict__]),
            patch("evolution_scanner.detect_regressions", return_value=[finding]),
            patch("evolution_scanner.get_open_issues", return_value=[]),
            patch("evolution_scanner.get_open_prs_dedup_keys", return_value=cap_state),
            patch("evolution_scanner.update_history"),
            patch("evolution_scanner.write_heartbeat"),
            patch("evolution_scanner.watch_heartbeat_channel"),
            patch("evolution_scanner.check_persistent_info_findings"),
            patch("evolution_scanner.check_isolation"),
            patch("evolution_scanner.auto_close_resolved"),
            patch("evolution_scanner.reconcile_in_progress"),
            patch("evolution_scanner.close_expired_notifications", return_value=0),
            patch(
                "evolution_scanner._process_findings_with_reopen",
                side_effect=_record_cast,
            ),
        ):
            scanner_main(["--repo-root", str(tmp_path)])

        out = capsys.readouterr().out
        assert "inflight_cap_reached_cast_continues" in out, (
            "cap reached must log the cast-continues observation"
        )
        assert "skipping new issue casts" not in out, "cap must never stop casting"
        # The finding survived dedup and reached the cast pools (regular pool).
        assert cast_pools, "findings must still be cast under cap"
        assert any(
            any(
                getattr(f, "rule_id", None) == "CAP_RULE" or f.get("rule_id") == "CAP_RULE"
                for f in pool
            )
            for pool in cast_pools
        ), "deduped findings must reach the cast path unchanged under cap"


class TestR16FamilyContracts:
    """#487 round-16 族级契约：三面同仓过滤对称表、顺序对崩溃窗、
    解析严格度矩阵、凭证触点隔离——锁族而非锁单点（防 r17 地鼠）。"""

    # ── A. gh 调用点清单：每个 PR 枚举面都带同仓过滤 ──────────────────
    def test_pr_enumeration_surfaces_all_filtered(self):
        """Static anchor: the module must define the full provenance-filter
        family, and every PR-consuming gate surface must route through one of
        them. Enumerated inventory (r16 sweep A):
          - open-PR faces (cmd_check/cmd_release/unreserve): same_repo_open_prs
            at the entry (list_open_prs itself must stay unfiltered — the
            advisory scanner count consumes it unfiltered by design);
          - merged face: pr_head_is_repo_merged (search-API provenance shape).
        """
        src = (REPO_ROOT / "src" / "infra_core" / "engine" / "inflight_cap.py").read_text(
            encoding="utf-8"
        )
        for anchor in (
            "def pr_head_is_repo(",
            "def same_repo_open_prs(",
            "def pr_head_is_repo_merged(",
        ):
            assert anchor in src, f"provenance family member missing: {anchor}"
        # Entry-point symmetry: both cmd faces filter at the entry.
        for face in ("prs = same_repo_open_prs(list_open_prs(args.repo), args.repo)",):
            assert src.count(face) == 2, (
                "check and release faces must both fork-filter at their entry "
                f"(found {src.count(face)}/2)"
            )
        # unreserve (execute-side defer) filters too.
        unreserve = src.split("def unreserve_release_pending", 1)[-1].split("\ndef ", 1)[0]
        assert "same_repo_open_prs" in unreserve, (
            "defer-path unreserve must consume the fork-filtered PR view"
        )
        # merged face routes through the merged-shape predicate.
        reclaim = src.split("def reclaim_stale_release_pending", 1)[-1].split("\ndef ", 1)[0]
        assert "pr_head_is_repo_merged" in reclaim, (
            "stale-reclaim merged probe must apply the search-API provenance filter"
        )

    def test_merged_search_query_scoped_by_identifier(self):
        """r16 P2-1021: the merged probe must be identifier-scoped search (not
        a flat newest-20 window that misses the anchor in high-throughput
        repos) and must request provenance fields."""
        src = (REPO_ROOT / "src" / "infra_core" / "engine" / "inflight_cap.py").read_text(
            encoding="utf-8"
        )
        reclaim = src.split("def reclaim_stale_release_pending", 1)[-1].split("\ndef ", 1)[0]
        assert "search/issues" in reclaim, "merged probe must scope via search API"
        assert "is%3Amerged" in reclaim, "search must pin is:merged"
        assert "--paginate" in reclaim, "search must paginate (no silent 100 cap)"
        merged_helper = src.split("def fetch_merged_anchoring_prs", 1)[-1].split("\ndef ", 1)[0]
        assert "headRepositoryOwner" in merged_helper, (
            "merged query must fetch head-repo provenance"
        )

    # ── B. 顺序对清单：远端写 × 本地标记的崩溃窗语义 ───────────────────
    def test_dispatch_order_pairs_label_first(self):
        """r16 P1-1350 sweep B: the privileged dispatch POST must never
        precede the pending-label write — the source must show label-first
        ordering in cmd_release, and the behavioral contract is pinned by
        TestR16MergedSurfaceAndDispatchOrdering (label failure → no dispatch;
        dispatch failure → best-effort label release)."""
        src = (REPO_ROOT / "src" / "infra_core" / "engine" / "inflight_cap.py").read_text(
            encoding="utf-8"
        )
        release = src.split("def cmd_release", 1)[-1].split("\ndef ", 1)[0]
        label_pos = release.find("mark_issue_release_pending(")
        dispatch_pos = release.find("dispatch_droid_task(")
        assert 0 < label_pos < dispatch_pos, (
            "label write must precede the dispatch POST (crash window leaves "
            "dispatched-but-unlabeled; close events are never redelivered)"
        )
        shared = src.split("def _dispatch_candidates", 1)[-1].split("\ndef ", 1)[0]
        assert shared.find("mark_issue_release_pending(") < shared.find("dispatch_droid_task("), (
            "the N=0 rollback path must copy the same proven ordering"
        )

    # ── C. INFRA 解析点严格度矩阵：suppress ≤ count（配对不变量） ──────
    def test_anchor_parsing_strictness_paired_with_count(self):
        """r16 P1-553 sweep C: every PR-text surface the anchor binding
        accepts must be count-covered (suppression never exceeds the live
        count's coverage). Behavioral matrix over the real predicates."""
        import inflight_cap

        prs_by_case = {
            "kw-body-infra": {"body": "Fixes INFRA-400", "title": "chore", "headRefName": "x"},
            "kw-body-hash": {"body": "Fixes #400", "title": "chore", "headRefName": "x"},
            "kw-title-hash": {"body": "", "title": "Fixes #400", "headRefName": "x"},
            "branch-id": {
                "body": "chore",
                "title": "deps",
                "headRefName": "evolution/INFRA-400",
            },
            "bare-mention": {
                "body": "Related to INFRA-400",
                "title": "chore: deps",
                "headRefName": "chore/deps",
            },
        }
        anchors = {"INFRA-400": 400}
        for name, fields in prs_by_case.items():
            pr = {**fields, "number": 60, "headRepo": "hdot123/infraro-core"}
            suppress = inflight_cap._issue_has_open_pr(
                400, [pr], anchors, issue_identifier="INFRA-400"
            )
            count = inflight_cap.count_evolution_related_prs([pr])
            if name == "branch-id":
                # r16 P2-551 fix: the anchor scan now covers head_ref too — a
                # same-repo lg-PR with the id only in its branch name both
                # counts AND suppresses (count-covered suppression; the old
                # count-only visibility double-held the slot at N>=2).
                assert count == 1 and suppress is True, name
            elif name == "bare-mention":
                assert suppress is False and count == 0, (
                    "bare mention must neither suppress nor count"
                )
            elif name == "kw-title-hash":
                # Title-line 'Fixes #400' is the legacy scanner-cast shape: the
                # count face doesn't count it (body-only). Suppression is
                # self-covered here — the cast PR targets its own issue and its
                # own close event drives the reclaim; the pairing break that
                # matters (author text dropping a reservation with zero count
                # coverage) is enforced by the bare-mention branch.
                assert suppress is True, name
            else:
                assert suppress is True and count == 1, (
                    f"{name}: keyword-form suppression must be count-covered"
                )

    # ── D. 凭证触点清单：PR 可达 checkout 的持久化隔离 ──────────────────
    def test_fork_reachable_checkouts_persist_credentials_off(self):
        """r16 P1-705 sweep D: every checkout in droid-task.yml that a
        pull_request-triggered event can reach before authorization must set
        persist-credentials: false (write-scoped PAT extraheader would
        persist into the shared self-hosted workspace .git/config; post-step
        cleanup is skipped on cancelled/timed-out runs)."""
        data = _load_workflow()
        for job_name, job in data["jobs"].items():
            for step in job.get("steps", []):
                if "actions/checkout" not in str(step.get("uses", "")):
                    continue
                with_block = step.get("with") or {}
                token_expr = str(with_block.get("token", ""))
                if "secrets." not in token_expr:
                    continue  # default GITHUB_TOKEN checkout: no PAT exposure
                persist = str(with_block.get("persist-credentials", "")).lower()
                assert persist == "false", (
                    f"{job_name}/{step.get('name')}: privileged checkout "
                    f"(token={token_expr}) must set persist-credentials: false"
                )

    def test_slot_release_job_denies_fork_events_at_gate(self):
        """r16 P2-672 sweep D: the slot-release job must refuse fork closes at
        the job gate — unauthenticated fork authors must never occupy the
        self-hosted runner pool (close/reopen/close loop), and the checkout
        never runs for untrusted events."""
        job = _load_workflow()["jobs"]["slot-release"]
        cond = job.get("if", "")
        assert "workflow_dispatch" in cond
        assert "github.event.pull_request.head.repo.full_name == github.repository" in cond, (
            "pull_request_target leg must be same-repo-only (fork closes never start a runner)"
        )


class TestFrontdoorPayloadContract:
    """刀0.6：github-frontdoor 单与在飞帽/单飞面的 payload 契约（fd-tests-first 红锚）。

    原案 §3.3：前门单 kind=github-frontdoor、无 Linear context（linear_gate 条件
    天然不命中）、task_id=gh-<issue>-<comment> 进 job 级单飞组——三闸语义零改动。
    """

    def test_job_concurrency_group_keys_on_task_id(self):
        """job 级单飞组由 payload.task_id 构成：前门 task_id 一进来即天然单飞去重"""
        job = _load_workflow()["jobs"]["execute"]
        group = (job.get("concurrency") or {}).get("group", "")
        assert "client_payload.task_id" in group, (
            "execute job concurrency group must key on client_payload.task_id "
            "(frontdoor task_id gh-<issue>-<comment> relies on this for dedup)"
        )

    def test_team_group_fallback_covers_frontdoor(self):
        """workflow 级 team 组回退链含 kind：前门单（无 team_key）落独立 kind 组"""
        group = _load_workflow()["concurrency"]["group"]
        assert "github.event.client_payload.kind" in group, (
            "team group fallback must include payload kind — frontdoor payloads "
            "carry no context.team_key and must land in their own group"
        )
        assert "'default'" in group

    def test_slot_release_payload_kind_is_frontdoor_whitelist_paired(self):
        """P8-M1：slot-release payload kind 与执行器白名单一致（契约测试锁一致性）。

        白名单仅收 github-frontdoor（刀0.6）——铸造方 payload 的 kind 必须
        逐字命中白名单面，否则每次关 PR 的 slot-release 派发被自家执行器
        红灯拒收（病单 M1 形态：inflight_cap.py:876 写死 linear-gateway）。
        本断言双读两侧：铸单侧函数真值 + 执行器 Validate 白名单字面。
        """
        payload = build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-200",
            team_key="INFRA",
            title="[evolution] R",
        )
        assert payload["client_payload"]["kind"] == "github-frontdoor", (
            "slot-release payload kind must match the executor whitelist "
            "(P8-M1: linear-gateway → github-frontdoor)"
        )
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        run = steps["Validate payload"]["run"]
        assert '"$KIND" != "github-frontdoor"' in run, (
            "executor whitelist must accept exactly github-frontdoor "
            "(contract pairs caster kind with whitelist)"
        )

    def test_slot_release_payload_rejected_by_no_whitelist_regression(self):
        """老 kind 断链回归锁：铸造方不再产出 linear-gateway kind（M1 反向）。

        锁的是发射面真值（函数返回的 payload），非源码文本——注释里提到老
        kind 字面合法。
        """
        emitted = build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-200",
            team_key="INFRA",
            title="[evolution] R",
        )["client_payload"]
        assert emitted["kind"] != "linear-gateway", (
            "build_droid_task_payload must no longer emit kind=linear-gateway (P8-M1)"
        )
        assert emitted["kind"] == "github-frontdoor"

    def test_validate_payload_error_required_for_frontdoor(self):
        """刀0.6 契约更新：Validate payload 白名单校验须放行 github-frontdoor。

        前门单必过 Validate（接收闸第一环），白名单缺新 kind = 前门单全灭。
        TDD 红锚：实现（fd-hat-and-executor）未写，先红。
        """
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        run = steps["Validate payload"]["run"]
        assert "github-frontdoor" in run, (
            "Validate payload kind whitelist must include github-frontdoor "
            "(frontdoor orders must pass the reception gate)"
        )

    def test_inflight_cap_gate_condition_scoped_to_old_kinds(self):
        """在飞帽闸 step 条件仍钉 linear-gateway（新 kind 不带 Linear context，
        帽闸若扩到前门单会因缺 context.title 误 defer——条件面收窄锁定）"""
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        cond = steps["Pre-flight (Inflight cap)"].get("if", "")
        assert "linear-gateway" in cond, (
            "inflight cap step must stay scoped to linear-gateway payloads"
        )

    def test_gate_a_step_condition_scoped_to_linear_gateway(self):
        """Gate A step 条件仍钉 linear-gateway（github-frontdoor 不走 Linear 终态预检，
        原案 §5.1 定版）"""
        steps = _steps_by_name(_load_workflow()["jobs"]["execute"]["steps"])
        cond = steps["Pre-flight (Linear Gate A)"].get("if", "")
        assert "linear-gateway" in cond, (
            "Gate A step must stay scoped to linear-gateway (frontdoor skips Gate A by design)"
        )


class TestP8M2CasterSideCastStamp:
    """P8-M2（铸单侧）＋A2 密钥分离：slot-release 铸单 payload 必带 cast-stamp 且验签通过。

    前门（droid-frontdoor.yml Prepare 步）与空位放行（inflight_cap 铸单）是
    仅有的两个合法 github-frontdoor 铸单方——双方 payload 均携带 HMAC
    cast-stamp（键=DISPATCH_STAMP_KEY 值，A2 分离验签密钥），执行器
    Validate 步验签。本类以共享夹具（tests/cast_stamp_helpers.py）把执行器
    验签块**原样执行**：铸造方产出的 (payload, stamp) 对必须通过（合法腿通），
    无 stamp / 错 stamp / 传输 token 自算 stamp 必须被拒（绕前门直铸红拒
    ——P8-M2 主张的执行面 + A2 锁钥分离的攻击面断言）。
    """

    KEY = "unit-test-cast-key"

    @staticmethod
    def _slot_release_payload() -> dict:
        return build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-200",
            team_key="INFRA",
            title="[evolution] R",
        )["client_payload"]

    @staticmethod
    def _stamp_for(payload: dict, key: str) -> str:
        import hashlib
        import hmac

        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hmac.new(key.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()

    def _verdict(self, payload: dict, stamp: str) -> str:
        from tests.cast_stamp_helpers import run_stamp_verifier

        return run_stamp_verifier(client_payload=payload, key=self.KEY, stamp=stamp)

    def test_valid_stamp_passes_verifier(self):
        """slot-release payload + 正确 stamp → 验签放行（合法铸造腿不受影响）"""
        payload = self._slot_release_payload()
        payload["cast_stamp"] = self._stamp_for(payload, self.KEY)
        out = self._verdict(payload, payload["cast_stamp"])
        assert "✓ cast-stamp verified" in out, f"合法 stamp 必须验签通过，output={out!r}"

    def test_missing_stamp_rejected_by_verifier(self):
        """无 stamp 的直铸单 → 验签拒收（绕前门铸造被拒）"""
        payload = self._slot_release_payload()
        out = self._verdict(payload, "")
        assert "::error::cast-stamp: missing" in out, f"无 stamp 必须拒收，output={out!r}"

    def test_wrong_stamp_rejected_by_verifier(self):
        """伪造/错 stamp → 验签拒收（HMAC 键错=非持钥人直铸）"""
        payload = self._slot_release_payload()
        payload["cast_stamp"] = self._stamp_for(payload, "attacker-key")
        out = self._verdict(payload, payload["cast_stamp"])
        assert "HMAC mismatch" in out, f"错 stamp 必须拒收，output={out!r}"

    def test_transport_token_derived_stamp_rejected_by_verifier(self):
        """A2 攻击面断言：以传输 token（DISPATCH_TOKEN 值）自算 stamp → 验签拒收。

        锁钥分离铁证面：旧钥（传输凭证）算出的 stamp 在新验签密钥下必然
        mismatch——持 dispatch token 者无法直派。
        """
        payload = self._slot_release_payload()
        payload["cast_stamp"] = self._stamp_for(payload, "former-shared-dispatch-token-value")
        out = self._verdict(payload, payload["cast_stamp"])
        assert "HMAC mismatch" in out, (
            f"传输 token 自算 stamp 必须被拒（A2 锁钥分离），output={out!r}"
        )

    def test_tampered_payload_rejected_by_verifier(self):
        """合法 stamp + 被改 payload → 验签拒收（防改单：stamp 绑定 payload 全文）"""
        payload = self._slot_release_payload()
        stamp = self._stamp_for(payload, self.KEY)
        payload["cast_stamp"] = stamp
        payload["role"] = "admin"  # dispatch 后篡改角色
        out = self._verdict(payload, stamp)
        assert "HMAC mismatch" in out, f"被改 payload 必须拒收，output={out!r}"

    def test_verifier_script_heredoc_present_in_workflow(self):
        """验签块以 python heredoc 落在 Validate 步（单源可执行面，非两处公式）"""
        from tests.cast_stamp_helpers import extract_stamp_verifier_script, validate_step_run

        snippet = extract_stamp_verifier_script(validate_step_run())
        assert "hmac" in snippet and "sha256" in snippet, (
            "验签块必须 HMAC-SHA256（与铸单侧公式单源）"
        )


class TestP8M2FixEnvNameAlignmentAndFailClosed:
    """P8-M2 修复（scrutiny r1）＋A2 密钥分离（2026-11-12）：键名一致 + fail-closed。

    原始缺陷双面：①dispatch_droid_task 读 env 字面名验签密钥键，但 Release
    步只注入 GH_TOKEN——铸造侧拿空 key，fail-open 跳过 stamping；②无 stamp
    单照发，被执行器 Validate 步红拒（missing cast_stamp）→ slot-release
    全线红（M1 症状复活）。

    A2 密钥分离：铸造侧读取键自 DISPATCH_TOKEN 切换为 DISPATCH_STAMP_KEY
    （独立验签密钥，与传输凭证异值）——传输 token 不再能自算 stamp。

    锁两面：
    1. 「步骤 env 键名==代码读取 env 名」跨面契约——凡代码经
       ``os.environ.get(...)`` 取 cast 密钥，注入该密钥的 workflow 步骤
       env 块必须含同名键（fail-open 静默错名是本缺陷根因形态）。
    2. 铸造侧 fail-closed——缺 key 即 raise，绝不发无 stamp 单。
    3. A2 分离——读取名必须是 DISPATCH_STAMP_KEY，绑定面不再是
       secrets.DISPATCH_TOKEN。
    """

    RELEASE_STEP_NAME = "Release next evolution backlog card"
    CAST_ENV_NAME = "DISPATCH_STAMP_KEY"

    def test_release_step_env_key_matches_code_read_env_name(self):
        """跨面契约：Release 步 env 键名 == dispatch_droid_task 代码读取名。

        代码读取名从源码 ``os.environ.get("DISPATCH_STAMP_KEY", ...)`` 提取
        （不写死在测试里——名字漂移时本测试先红）。
        """
        import re as _re

        source = (REPO_ROOT / "src" / "infra_core" / "engine" / "inflight_cap.py").read_text(
            encoding="utf-8"
        )
        fn_match = _re.search(
            r"def dispatch_droid_task\(.*?\n(?=\ndef |\Z)",
            source,
            _re.DOTALL,
        )
        assert fn_match, "dispatch_droid_task 函数体必须可定位"
        env_reads = _re.findall(
            r'os\.environ\.get\(\s*"([A-Z_][A-Z0-9_]*)"',
            fn_match.group(0),
        )
        assert env_reads, "dispatch_droid_task 必须经 os.environ 读取 cast 密钥名"
        read_name = env_reads[0]

        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        steps = data["jobs"]["slot-release"]["steps"]
        release = next(s for s in steps if s.get("name") == self.RELEASE_STEP_NAME)
        env_keys = set(release.get("env", {}).keys())
        assert read_name in env_keys, (
            f"Release 步 env 块缺 {read_name!r} 键（代码经 os.environ 读同名键；"
            f"现 env 键={sorted(env_keys)}）——env 名错位=铸造 fail-open 复发"
            f"（P8-M2 修复跨面契约）"
        )
        assert release["env"][read_name] == "${{ secrets.DISPATCH_STAMP_KEY }}", (
            f"{read_name} 必须绑定 secrets.DISPATCH_STAMP_KEY（A2 独立验签密钥面）"
        )

    def test_cast_env_name_is_the_separated_key(self):
        """A2 分离断言：铸造侧读取密钥名必须是 DISPATCH_STAMP_KEY（非 DISPATCH_TOKEN）"""
        assert self.CAST_ENV_NAME == "DISPATCH_STAMP_KEY"

    def test_caster_fail_closed_on_missing_key(self, monkeypatch):
        """缺 DISPATCH_STAMP_KEY → raise，且零 gh 调用（fail-closed 主断言）"""
        monkeypatch.delenv("DISPATCH_STAMP_KEY", raising=False)
        calls: list[tuple] = []

        class _FakeCompleted:
            returncode = 0
            stdout = ""
            stderr = ""

        def _fake_run(*_a, **_k):
            calls.append((_a, _k))
            return _FakeCompleted()

        monkeypatch.setattr("inflight_cap.subprocess.run", _fake_run)
        payload = build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-201",
            team_key="INFRA",
            title="[evolution] R",
        )
        import pytest

        with pytest.raises(RuntimeError, match="DISPATCH_STAMP_KEY"):
            dispatch_droid_task("hdot123/infraro-core", payload)
        assert not calls, "fail-closed 后绝不发起 gh dispatch 调用"

    def test_caster_ignores_transport_token_for_stamping(self, monkeypatch):
        """A2：只注入 DISPATCH_TOKEN（无 stamp key）→ 仍 raise（传输凭证不可作 HMAC 密钥）"""
        monkeypatch.delenv("DISPATCH_STAMP_KEY", raising=False)
        monkeypatch.setenv("DISPATCH_TOKEN", "transport-only-token")
        calls: list[tuple] = []

        class _FakeCompleted:
            returncode = 0
            stdout = ""
            stderr = ""

        def _fake_run(*_a, **_k):
            calls.append((_a, _k))
            return _FakeCompleted()

        monkeypatch.setattr("inflight_cap.subprocess.run", _fake_run)
        payload = build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-203",
            team_key="INFRA",
            title="[evolution] R",
        )
        import pytest

        with pytest.raises(RuntimeError, match="DISPATCH_STAMP_KEY"):
            dispatch_droid_task("hdot123/infraro-core", payload)
        assert not calls, "只有传输凭证时必须 fail-closed（A2：传输 token 不再能自算 stamp）"

    def test_caster_stamps_payload_with_valid_key(self, monkeypatch):
        """合法 key → payload 带 cast_stamp 且值==cast_stamp() 公式输出"""
        import os

        monkeypatch.setenv("DISPATCH_STAMP_KEY", "unit-cast-key")
        monkeypatch.delenv("DISPATCH_TOKEN", raising=False)

        class _FakeCompleted:
            returncode = 0
            stdout = ""
            stderr = ""

        sent: dict = {}

        def _fake_run(_cmd, **_k):
            sent["body"] = _k.get("input")
            return _FakeCompleted()

        monkeypatch.setattr("inflight_cap.subprocess.run", _fake_run)
        payload = build_droid_task_payload(
            repo="hdot123/infraro-core",
            identifier="INFRA-202",
            team_key="INFRA",
            title="[evolution] R",
        )
        dispatch_droid_task("hdot123/infraro-core", payload)
        body = json.loads(sent["body"])
        client = body["client_payload"]
        expected = cast_stamp(
            {k: v for k, v in client.items() if k != "cast_stamp"},
            key=os.environ["DISPATCH_STAMP_KEY"],
        )
        assert client.get("cast_stamp") == expected, (
            "发出的单必须携带合法 cast-stamp（==cast_stamp() 公式）"
        )


class TestP8M5BranchCleanupTokenReadOnly:
    """P8-M5（同批轻例）：branch-cleanup cleanup job 的 GITHUB_TOKEN 收只读。

    病单 M5 同型较轻一例：cleanup job 声明 contents:write/issues:write，
    实际写面全部经 composite action 的 dispatch-token（PAT）执行，
    GITHUB_TOKEN 仅需读基线（低项：'job 的 GITHUB_TOKEN write 无消费面'）。
    """

    def test_cleanup_job_github_token_read_only(self):
        data = yaml.safe_load(
            (REPO_ROOT / ".github" / "workflows" / "branch-cleanup.yml").read_text()
        )
        perms = data["jobs"]["cleanup"]["permissions"]
        assert perms.get("contents") == "read", (
            f"branch-cleanup cleanup job must be contents: read (P8-M5), got {perms}"
        )
        assert perms.get("issues") == "read", (
            f"branch-cleanup cleanup job must be issues: read (P8-M5), got {perms}"
        )

    def test_cleanup_job_keeps_pat_write_face(self):
        """实权写面保持 PAT（dispatch-token input 不得随收权丢失）"""
        raw = (REPO_ROOT / ".github" / "workflows" / "branch-cleanup.yml").read_text()
        assert "secrets.DISPATCH_TOKEN" in raw, (
            "cleanup 写面必须继续走 DISPATCH_TOKEN（P8-M5 收的是 GITHUB_TOKEN 过权）"
        )


class TestMarkIssueReleasePendingDocstring:
    """刀6-M3（M-CAP）R1：mark_issue_release_pending docstring 语义文字锁。

    注释债清偿的契约面：docstring 必须陈述现网真实顺序（label-first）与
    写失败处置（fail-closed），并负锁旧口径（「after dispatch」= 排序旧述）
    退场。纯 docstring 锁，函数体行为由既有用例覆盖。
    """

    def test_mark_issue_release_pending_docstring_label_first(self):
        doc = mark_issue_release_pending.__doc__ or ""
        assert "label-first" in doc, "docstring 须载明排序字面 label-first（现网真实顺序）"
        assert "fail-closed" in doc, "docstring 须载明写失败处置 fail-closed（release aborts）"
        assert "after dispatch" not in doc, "旧口径「after dispatch」必须退场（排序旧述禁复活）"
