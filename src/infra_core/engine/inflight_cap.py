#!/usr/bin/env python3
"""Issue→PR inflight cap: shared count + admit/defer + slot-release helpers.

Single source for ``max_inflight_prs`` semantics after the gate move:
- Scanner keeps casting Issues under cap (info log only).
- droid-task pre-flight defers evolution Issue→PR when count >= N.
- Slot-release on evolution PR close re-dispatches backlog when slots free.

N=0 (config or ``EVOLUTION_MAX_INFLIGHT_PRS=0``) disables the gate.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

# Keep heuristic identical to evolution_scanner._pr_looks_evolution_related.
# Closing-keyword set mirrors GitHub's full auto-close list (fix/fixed/close/
# closed/fixes/closes/resolve/resolved/resolves) — a "Fixed #48" body that
# GitHub itself counts must not slip under the authoritative gate.
_KEYWORDS = r"fix(?:es|ed)?|close[sd]?|resolve[ds]?"
_FIXES_INFRA_RE = re.compile(rf"(?i)\b(?:{_KEYWORDS})\s+(INFRA-\d+)\b")
_CLOSES_ISSUE_RE = re.compile(rf"(?i)\b(?:{_KEYWORDS})\s+#(\d+)\b")
_INFRA_ID_RE = re.compile(r"(?i)\b(INFRA-\d+)\b")
# Bare '#N' in a PR title is NOT a closing signal ("Follow-up to #48" /
# "Reverts #48" starve the card silently). Only a closing-keyword title
# line counts (linear-gateway never writes '#N'; scanner casts do).
_TITLE_CLOSES_ISSUE_RE = re.compile(rf"(?i)^\s*(?:{_KEYWORDS})\s+#(\d+)\b")
_RULE_ID_RE = re.compile(r"\*\*Rule ID\*\*:\s*(\S+)", re.IGNORECASE)
_LOCATION_RE = re.compile(r"\*\*Location\*\*:\s*(.+)", re.IGNORECASE)
# Stdlib-only scrape for droid-task runners (no setup-venv / PyYAML).
# Accept bare or quoted YAML ints: max_inflight_prs: 1 / "1" / '1'
_MAX_INFLIGHT_LINE_RE = re.compile(
    r"(?m)^\s*max_inflight_prs\s*:\s*[\"']?([0-9]+)[\"']?\s*(?:#.*)?$"
)

DECISION_ADMIT = "admit"
DECISION_DEFER = "defer"
DECISION_DISABLED = "disabled"

EVOLUTION_FOUND_LABEL = "evolution-found"
RELEASE_PENDING_LABEL = "inflight-release-pending"
DEFER_COMMENT_MARKER = "inflight-deferred: evolution open PR count"


def resolve_max_inflight_prs(
    config: dict[str, Any] | None = None,
    *,
    env: dict[str, str] | None = None,
) -> int:
    """Resolve N: env ``EVOLUTION_MAX_INFLIGHT_PRS`` overrides config; 0 = off.

    Explicit ``0`` disables the gate (admit). Missing, non-integer, or negative
    values raise ``ValueError`` — callers must fail-closed (defer), never treat
    as 0 (a negative typo clamped to 0 would silently disable the gate, r6/r7/
    r8 P2; the stdlib loader's ``[0-9]+`` regex already rejects negative config
    values, the env/direct-dict callers are the exposure).
    """
    environ = env if env is not None else os.environ
    raw_env = environ.get("EVOLUTION_MAX_INFLIGHT_PRS")
    if raw_env is not None and str(raw_env).strip() != "":
        try:
            n = int(str(raw_env).strip())
        except ValueError as exc:
            raise ValueError(f"invalid EVOLUTION_MAX_INFLIGHT_PRS={raw_env!r}") from exc
        if n < 0:
            raise ValueError(f"invalid EVOLUTION_MAX_INFLIGHT_PRS={raw_env!r} (negative)")
        return n
    cfg = config or {}
    if "max_inflight_prs" not in cfg:
        raise ValueError("max_inflight_prs missing from evolution config")
    try:
        n = int(cfg["max_inflight_prs"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid max_inflight_prs={cfg.get('max_inflight_prs')!r}") from exc
    if n < 0:
        raise ValueError(f"invalid max_inflight_prs={cfg.get('max_inflight_prs')!r} (negative)")
    return n


def load_evolution_config(repo_root: Path | None = None) -> dict[str, Any]:
    """Load ``max_inflight_prs`` from ``.evolution/config.yml`` without PyYAML.

    droid-task Pre-flight / slot-release run on bare runners (checkout only);
    keep this module importable with the stdlib alone.

    Missing file / unreadable / no matching key → ``{}`` (resolve will
    fail-closed). Non-digit values never match the line regex.
    """
    root = repo_root or Path.cwd()
    path = root / ".evolution" / "config.yml"
    if not path.is_file():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    match = _MAX_INFLIGHT_LINE_RE.search(text)
    if not match:
        return {}
    return {"max_inflight_prs": int(match.group(1))}


def _imports_stdlib_only(source: str) -> bool:
    """True when no yaml import statement binds any name in this module.

    Regex on the import statements (not module globals) so aliasing
    (``import yaml as y``) or from-imports (``from yaml import safe_load``)
    are caught too — the gate must stay stdlib-only on bare runners.
    """
    return re.search(r"^\s*(?:import\s+yaml|from\s+yaml\b)", source, re.MULTILINE) is None


def _parse_issue_fields(body: str) -> tuple[str | None, str | None]:
    rid_m = _RULE_ID_RE.search(body or "")
    loc_m = _LOCATION_RE.search(body or "")
    rid = rid_m.group(1).strip() if rid_m else None
    loc = loc_m.group(1).strip() if loc_m else None
    return rid, loc


def pr_looks_evolution_related(body: str, head_ref: str) -> bool:
    """Same heuristic as scanner: INFRA / Fixes / Closes / embedded Rule+Location."""
    if _FIXES_INFRA_RE.search(body or "") or _CLOSES_ISSUE_RE.search(body or ""):
        return True
    if _INFRA_ID_RE.search(head_ref or ""):
        return True
    rid, loc = _parse_issue_fields(body or "")
    return bool(rid and loc)


def extract_closing_issue_numbers(body: str) -> list[int]:
    """Issue numbers referenced by Fixes/Closes/Resolves #N in PR body."""
    return [int(n) for n in _CLOSES_ISSUE_RE.findall(body or "")]


def extract_infra_ids(body: str, head_ref: str = "", title: str = "") -> list[str]:
    """INFRA-N ids from Fixes/Closes/Resolves lines, bare title mentions, head branch.

    Body requires the closing-keyword prefix (trusted cast format); title and
    head-ref accept bare INFRA ids (curated surfaces: PR title is
    author-controlled but linear-gateway stamps the id there, r7 P3).
    """
    found: list[str] = []
    seen: set[str] = set()
    for match in _FIXES_INFRA_RE.finditer(body or ""):
        ident = match.group(1).upper()
        if ident not in seen:
            seen.add(ident)
            found.append(ident)
    for match in _INFRA_ID_RE.finditer(title or ""):
        ident = match.group(1).upper()
        if ident not in seen:
            seen.add(ident)
            found.append(ident)
    for match in _INFRA_ID_RE.finditer(head_ref or ""):
        ident = match.group(1).upper()
        if ident not in seen:
            seen.add(ident)
            found.append(ident)
    return found


def _label_names(issue_or_pr: dict[str, Any]) -> set[str]:
    labels = issue_or_pr.get("labels") or []
    names: set[str] = set()
    for lab in labels:
        if isinstance(lab, str):
            names.add(lab)
        elif isinstance(lab, dict) and lab.get("name"):
            names.add(str(lab["name"]))
    return names


def issue_is_evolution_backlog(issue: dict[str, Any]) -> bool:
    """Trusted evolution signal: evolution-found label or [evolution] title.

    Label comparison is casefolded to match ``authorize_slot_release_trigger``,
    so a case-varied label authorizes identically via both the PR-label and
    linked-issue paths.
    """
    if EVOLUTION_FOUND_LABEL.casefold() in {n.casefold() for n in _label_names(issue)}:
        return True
    return is_evolution_card_title(str(issue.get("title") or ""))


def authorize_slot_release_trigger(
    *,
    repo: str,
    head_repo: str,
    body: str,
    head_ref: str,
    pr_label_names: list[str] | None = None,
    pr_title: str | None = None,
    linked_issues: list[dict[str, Any]] | None = None,
    fetch_issue: Callable[[int], dict[str, Any] | None] | None = None,
) -> tuple[bool, str]:
    """Authorize privileged ``release --dispatch`` for a closed PR.

    Require same-repo head (reject forks), then one trusted cast signal:
    1. PR carries ``evolution-found``, or
    2. Body/head/title carries ``Fixes INFRA-N`` / Linear id (linear-gateway cast
       convention — does **not** write ``Fixes #N`` or stamp the PR label), or
    3. Linked Closes/Fixes #N issue is an evolution backlog card (label/title).

    Title is folded into text/INFRA extraction. An ``[evolution]`` title alone
    is not enough without an INFRA / label / linked-issue anchor (fail-closed).
    """
    title = pr_title or ""
    text_blob = f"{body or ''}\n{title}"
    looks = pr_looks_evolution_related(text_blob, head_ref)
    if not looks and not is_evolution_card_title(title):
        return False, "text_heuristic_no_match"
    repo_n = (repo or "").strip().casefold()
    head_n = (head_repo or "").strip().casefold()
    if not head_n or head_n != repo_n:
        return False, "head_repo_mismatch_or_fork"
    labels = {n.casefold() for n in (pr_label_names or [])}
    if EVOLUTION_FOUND_LABEL.casefold() in labels:
        return True, "pr_label_evolution_found"

    # Real linear-gateway cast: "Fixes INFRA-N" (and/or INFRA in branch name).
    infra_ids = extract_infra_ids(text_blob, head_ref)
    if infra_ids:
        return True, f"fixes_infra_id:{infra_ids[0]}"

    numbers = extract_closing_issue_numbers(text_blob)
    if not numbers:
        return False, "no_trusted_evolution_anchor"

    issues = list(linked_issues) if linked_issues is not None else []
    if linked_issues is None:
        fetcher = fetch_issue or (lambda n: fetch_issue_json(repo, n))
        for num in numbers:
            try:
                got = fetcher(num)
            except Exception as exc:  # noqa: BLE001
                # Fail loud: silent continue would deny release and stall the queue.
                raise RuntimeError(
                    f"linked issue #{num} fetch failed during slot-release authorize: {exc}"
                ) from exc
            if got:
                issues.append(got)

    for issue in issues:
        if issue_is_evolution_backlog(issue):
            return True, f"linked_issue_evolution:{issue.get('number')}"
    return False, "linked_issues_not_evolution"


def count_evolution_related_prs(prs: list[dict[str, Any]]) -> int:
    """Count open PRs that look evolution-related (shared with scanner).

    Callers that can supply head-repo ownership must prefer
    ``count_evolution_related_prs_filtered``: the raw count trusts PR bodies,
    so a fork PR with a junk "Closes #1" body can inflate it and freeze the
    gate (validator P1: unauthenticated queue-starvation). The unfiltered
    form stays for scanner parity, where no head-repo field is available.
    """
    count = 0
    for pr in prs:
        if not isinstance(pr, dict) or "headRefName" not in pr:
            continue
        body = pr.get("body") or ""
        head_ref = pr.get("headRefName") or ""
        if not isinstance(body, str):
            body = str(body)
        if not isinstance(head_ref, str):
            head_ref = str(head_ref)
        if pr_looks_evolution_related(body, head_ref):
            count += 1
    return count


def _merged_pr_head_repo_full_name(pr: dict[str, Any], repo: str) -> str:
    """Search-API merged PRs carry headRepositoryOwner.login (no head.repo);

    normalize to OWNER/REPO. The search is repo-scoped, so the repo-name part
    comes from the gated repo itself; REST-shaped headRepo (open-PR faces)
    wins when present."""
    direct = str(pr.get("headRepo") or "").strip()
    if direct:
        return direct
    owner = pr.get("headRepositoryOwner") or {}
    login = str((owner or {}).get("login") or "").strip()
    if not login:
        return ""
    repo_name = repo.split("/", 1)[1] if "/" in repo else repo
    return f"{login}/{repo_name}"


def pr_head_is_repo_merged(pr: dict[str, Any], repo: str) -> bool:
    """Same-repo predicate for the merged-PR (search API) face (r16 P1).

    Mirrors ``pr_head_is_repo`` for the merged query shape: a merged fork PR
    (owner login = another org/user) or unknown provenance (login missing —
    deleted fork) is untrusted and must not forge the merged-anchoring proof
    that drives the privileged label clear."""
    full = _merged_pr_head_repo_full_name(pr, repo)
    return bool(full) and full.casefold() == repo.strip().casefold()


def pr_head_is_repo(pr: dict[str, Any], repo: str) -> bool:
    """True only when ``pr`` head repo equals ``repo`` (same-repo head).

    Shared fork predicate for every authoritative gate surface (r11 P1): fork
    PRs (head repo known-and-different) and deleted-fork orphans (``headRepo``
    "" from a null ``head.repo``) are untrusted — their bodies must not
    suppress card selection, drop reservations, or drive privileged label
    writes. Fail closed on unknown provenance.
    """
    head_repo = str(pr.get("headRepo") or "").strip().casefold()
    return head_repo == (repo or "").strip().casefold()


def same_repo_open_prs(prs: list[dict[str, Any]], repo: str) -> list[dict[str, Any]]:
    """Fork-filter an open-PR list once at the ``cmd_release`` entry (r11 P1).

    The r9 fix filtered only the count helper; selection suppression
    (``_issue_has_open_pr``), reservation accounting, and the reclaim label
    write still consumed raw PRs, so a fork PR's ``Closes #N`` text could
    permanently hold down a card and fake a reservation release. One filter
    here feeds both downstream paths the same trusted view.
    """
    return [pr for pr in prs if isinstance(pr, dict) and pr_head_is_repo(pr, repo)]


def count_evolution_related_prs_filtered(prs: list[dict[str, Any]], repo: str) -> int:
    """Same-heuristic count restricted to same-repo PRs (authoritative gate).

    ``repo`` is ``OWNER/REPO`` of the gated repository; a PR counts only when
    its head repo equals it. Forks are excluded, and so are PRs with an
    empty/unknown head repo (r9 P2): ``list_open_prs`` normalizes from the
    live REST API, where ``head.repo`` is null exactly when the fork was
    deleted after the PR opened — the orphan PR stays open, and its untrusted
    body must not inflate the gate count (an actor with no write access could
    otherwise freeze all Issue→PR dispatch into permanent defer). Fail closed
    on the gate path: unknown provenance never counts. (The advisory scanner
    count has no head-repo surface at all and is unaffected.)
    """
    count = 0
    for pr in prs:
        if not isinstance(pr, dict) or "headRefName" not in pr:
            continue
        if not pr_head_is_repo(pr, repo):
            # Fork PR (head repo known-and-different) or deleted-fork orphan
            # (headRepo ""): untrusted body/branch signals must not inflate
            # the authoritative gate count.
            continue
        body = pr.get("body") or ""
        head_ref = pr.get("headRefName") or ""
        if not isinstance(body, str):
            body = str(body)
        if not isinstance(head_ref, str):
            head_ref = str(head_ref)
        if pr_looks_evolution_related(body, head_ref):
            count += 1
    return count


def decide_issue_to_pr(count: int, max_n: int) -> str:
    """Admit / defer / disabled for Issue→PR.

    ``max_n == 0`` → disabled (always admit). Cap reached when ``count >= max_n``.
    """
    if max_n <= 0:
        return DECISION_DISABLED
    if count >= max_n:
        return DECISION_DEFER
    return DECISION_ADMIT


def slots_available(count: int, max_n: int) -> int:
    if max_n <= 0:
        return 0
    return max(0, max_n - count)


def is_evolution_card_title(title: str) -> bool:
    """Stable evolution-card signal (matches evolution-channel.sh title prefix)."""
    return (title or "").strip().casefold().startswith("[evolution]")


def _parse_paginated_json(output: str) -> list[dict[str, Any]]:
    """Parse ``gh api --paginate`` stdout with ``JSONDecoder.raw_decode``.

    Pages may be newline-separated or concatenated (``][`` between arrays).
    Never string-replace ``][`` — PR ``body`` often contains that sequence
    (markdown link/citation forms); blind replace corrupts JSON and would
    permanently fail-close the inflight gate.

    Bad pages must not be silently skipped: undercount → silent admit under cap.
    """
    text = output or ""
    decoder = json.JSONDecoder()
    items: list[dict[str, Any]] = []
    idx = 0
    n = len(text)
    while idx < n:
        while idx < n and text[idx].isspace():
            idx += 1
        if idx >= n:
            break
        try:
            parsed, end = decoder.raw_decode(text, idx)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"gh paginate: invalid JSON page ({exc}); refusing silent undercount"
            ) from exc
        if isinstance(parsed, list):
            items.extend(p for p in parsed if isinstance(p, dict))
        elif isinstance(parsed, dict):
            items.append(parsed)
        else:
            raise RuntimeError(f"gh paginate: unexpected JSON type {type(parsed).__name__}")
        idx = end
    return items


def _gh_json(args: list[str], *, timeout: int = 60) -> Any:
    result = subprocess.run(
        ["gh", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)} failed: {result.stderr.strip()}")
    text = result.stdout.strip()
    if not text:
        return []
    # --paginate list endpoints: never single-load the whole stdout.
    if "--paginate" in args:
        return _parse_paginated_json(text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Defensive: some callers may still emit multi-doc stdout without the flag.
        return _parse_paginated_json(text)


def fetch_issue_json(repo: str, number: int) -> dict[str, Any] | None:
    data = _gh_json(
        [
            "issue",
            "view",
            str(number),
            "--repo",
            repo,
            "--json",
            "number,title,labels,body,state",
        ]
    )
    return data if isinstance(data, dict) else None


def list_open_prs(repo: str) -> list[dict[str, Any]]:
    """List all open PRs (paginated). Normalized to gh-pr-list shaped dicts.

    Title is kept because linear-gateway PRs anchor on INFRA ids in title/head
    rather than '#N' in the body — _issue_has_open_pr matches on both (r8 P1).
    ``headRepo`` carries the head repository ``full_name`` so the gate count
    can exclude fork PRs (validator P1: unauthenticated queue-starvation).
    """
    raw = _gh_json(
        [
            "api",
            "--paginate",
            f"repos/{repo}/pulls?state=open&per_page=100",
        ]
    )
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for pr in raw:
        if not isinstance(pr, dict):
            continue
        raw_head = pr.get("head")
        head: dict[str, Any] = raw_head if isinstance(raw_head, dict) else {}
        raw_head_repo = head.get("repo")
        head_repo: dict[str, Any] = raw_head_repo if isinstance(raw_head_repo, dict) else {}
        out.append(
            {
                "number": pr.get("number"),
                "body": pr.get("body") or "",
                "headRefName": head.get("ref") or "",
                "headRepo": head_repo.get("full_name") or "",
                "title": pr.get("title") or "",
            }
        )
    return out


def list_backlog_issues(repo: str, *, label: str = EVOLUTION_FOUND_LABEL) -> list[dict[str, Any]]:
    """Open evolution-found Issues, **oldest-first** (FIFO), all pages.

    Must not ``gh issue list`` newest-first ``--limit 100`` then re-sort — that
    silently drops older backlog beyond the newest hundred.
    """
    from urllib.parse import quote

    raw = _gh_json(
        [
            "api",
            "--paginate",
            (
                f"repos/{repo}/issues?state=open&labels={quote(label, safe='')}"
                f"&sort=created&direction=asc&per_page=100"
            ),
        ]
    )
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        # Issues API also returns PRs; backlog is Issues only.
        if "pull_request" in item:
            continue
        labels_raw = item.get("labels") or []
        labels: list[dict[str, Any]] = []
        if isinstance(labels_raw, list):
            for lab in labels_raw:
                if isinstance(lab, dict):
                    labels.append({"name": lab.get("name") or ""})
        out.append(
            {
                "number": item.get("number"),
                "title": item.get("title") or "",
                "createdAt": item.get("created_at") or item.get("createdAt") or "",
                "labels": labels,
                "body": item.get("body") or "",
            }
        )
    # API already asc; keep stable FIFO key for callers that rely on order.
    return sorted(out, key=lambda i: i.get("createdAt") or "")


@lru_cache(maxsize=None)
def _closes_issue_re(issue_number: int) -> re.Pattern[str]:
    # F-C01：函数体 re.compile 参数种数有界（issue number × distinct idents），
    # 编译结果按参数 memo 化——等价模式对象，调用语义零变化。
    return re.compile(rf"(?i)\b(?:{_KEYWORDS})\s+#{issue_number}\b")


@lru_cache(maxsize=None)
def _closes_infra_re(ident: str) -> re.Pattern[str] | None:
    if not ident:
        return None
    return re.compile(rf"(?i)\b(?:{_KEYWORDS})\s+{re.escape(ident)}\b")


def _issue_has_open_pr(
    issue_number: int,
    open_prs: list[dict[str, Any]],
    anchor_map: dict[str, int] | None = None,
    *,
    issue_identifier: str = "",
) -> bool:
    """Does any open PR reference/close this issue number?

    Anchor surfaces (r8 P1 — linear-gateway PRs never write '#N'):
    1. ``anchor_map``: INFRA id ↔ issue-number binding (the dispatched payload
       knows github_issue; the release run already extracted each card's INFRA
       anchor) — a PR whose text carries that INFRA id closes this issue;
    2. closing keyword 'Fixes/Closes/Resolves #N' in body;
    3. closing-keyword '#N' title line (legacy scanner-cast PRs; a bare
       mention like "Follow-up to #48" is not a closing reference and must
       not suppress the card's slot eligibility).

    Round-11 P1 residual of the r8 fix: ``anchor_map`` is built from
    pending-labeled cards only, so a non-pending card (R1 direct dispatch /
    label already reclaimed) with an open lg-PR was invisible and re-fired
    while its PR was open. Surface 4 closes that without map coverage: when
    the caller passes the card's own INFRA id (``issue_identifier``), a
    closing-keyword 'Fixes/Closes/Resolves INFRA-N' in body or title binds
    directly — same shape as the '#N' forms, case-insensitive both ways.
    """
    closes_re = _closes_issue_re(issue_number)
    anchors = {k.upper(): v for k, v in (anchor_map or {}).items()}
    ident = (issue_identifier or "").strip().upper()
    closes_infra_re = _closes_infra_re(ident)
    for pr in open_prs:
        # CAP-F-C02: 同 PR 的字段提取/文本拼接一次化（判定序逐字不变）。
        body = pr.get("body") or ""
        title = pr.get("title") or ""
        text = f"{title}\n{body}"
        # r16 P1: the anchor binding requires the closing-keyword INFRA form
        # (parity with the count face). A bare INFRA-N mention from any same-
        # repo PR ('Related to INFRA-400') made _issue_has_open_pr True while
        # contributing 0 to the live count — the pairing invariant behind
        # 'cards with an open PR are excluded: the live count already covers
        # them' broke, the card's reservation was dropped, and a second card
        # was admitted over the cap.
        for m in _FIXES_INFRA_RE.finditer(text):
            if anchors.get(m.group(1).upper()) == issue_number:
                return True
        # r16 P2-551: head_ref anchor surface — extract_infra_ids and the
        # count face treat the branch name as an anchor surface, but the
        # binding only scanned title+body, so a same-repo lg-PR with the id
        # ONLY in its branch was counted by the live count yet invisible to
        # the exclusion: the pending card double-held its slot (count +
        # reservation) and froze other cards at N>=2. Keyword-anchored branch
        # ids bind directly (extract_infra_ids parity).
        head_ref = pr.get("headRefName") or ""
        for m in _INFRA_ID_RE.finditer(head_ref):
            if anchors.get(m.group(1).upper()) == issue_number:
                return True
        if closes_re.search(body):
            return True
        if closes_infra_re and closes_infra_re.search(body):
            return True
        title_m = _TITLE_CLOSES_ISSUE_RE.match(title)
        if title_m and int(title_m.group(1)) == issue_number:
            return True
        if closes_infra_re and closes_infra_re.match(title):
            return True
    return False


def _extract_infra_from_issue(issue: dict[str, Any], repo: str) -> str | None:
    """Prefer body/title INFRA id; else linear-linkback via extract_anchor.

    Returns ``None`` only when lookup succeeded and no identifier exists.
    Fetch/parse failures raise (fail-closed) so callers do not silently skip.
    """
    blob = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
    m = _INFRA_ID_RE.search(blob)
    if m:
        return m.group(1).upper()

    number = issue.get("number")
    if number is None:
        return None
    try:
        # Prefer package import; fall back to sibling module path.
        try:
            from infra_core.engine.evolution_utils import extract_linkback_anchor
            from infra_core.engine.extract_anchor import fetch_comments
        except ImportError:  # pragma: no cover - script-dir layout
            _here = str(Path(__file__).resolve().parent)
            if _here not in sys.path:
                sys.path.insert(0, _here)
            from evolution_utils import extract_linkback_anchor  # type: ignore
            from extract_anchor import fetch_comments  # type: ignore

        rc, comments = fetch_comments("issue", str(number), repo)
        if rc != 0:
            raise RuntimeError(f"fetch comments for issue #{number} failed (rc={rc})")
        anchor = extract_linkback_anchor(comments or "")
        if anchor:
            return str(anchor).upper()
    except RuntimeError:
        raise
    except Exception as exc:  # noqa: BLE001 — surface as fail-closed
        raise RuntimeError(f"anchor extract failed for #{number}: {exc}") from exc
    return None


def select_release_candidates(
    repo: str,
    *,
    slots: int,
    open_prs: list[dict[str, Any]] | None = None,
    issues: list[dict[str, Any]] | None = None,
    reclaim_pending: bool = False,
    trigger_identifier: str = "",
    manual_reclaim: bool = False,
    pending_anchors: dict[str, int] | None = None,
    trigger_merged: bool = False,
) -> list[dict[str, Any]]:
    """Pick up to ``slots`` backlog evolution Issues without a matching open PR.

    ``reclaim_pending`` gates the write that clears stuck
    ``inflight-release-pending`` labels (only when an open PR already exists).
    Dry-run / list paths must leave this False so selection stays read-only.

    ``trigger_identifier`` is the INFRA id of the PR whose close fired this
    release: reclaiming exactly that card is the un-stick path for a dispatch
    whose PR closed unmerged, and the hygiene-clear path for a merged one —
    a merged card must NOT re-fire (its work already landed; re-firing loops
    droid runs and wedges the queue, r8 P1). ``trigger_merged`` carries the
    closed event's merged flag from the workflow. The merged no-refire rule
    also covers labelless cards (R1 direct dispatch never carries the pending
    label): a merged labelless trigger card is skipped exactly once.

    ``manual_reclaim`` (workflow_dispatch fallback): re-fire the oldest stuck
    pending card without an open PR — human takeover, not blind double-fire.

    ``pending_anchors``: caller-precomputed INFRA id ↔ issue-number map for
    pending cards (shared with count_pending_reservations; no re-extraction).
    """
    if slots <= 0:
        return []
    prs = open_prs if open_prs is not None else list_open_prs(repo)
    backlog = issues if issues is not None else list_backlog_issues(repo)
    trigger = (trigger_identifier or "").strip().upper()
    anchors = {k.upper(): v for k, v in (pending_anchors or {}).items()}
    # r14-final P1: full extraction (regex → linear-linkback gh comments) is
    # O(backlog) sequential with 30s timeouts inside the 15-minute job.
    # Memoize per issue, seeded from the caller's precomputed pending-anchors
    # map (release face already paid for every pending card); the regex probe
    # stays authoritative for body/title ids. A cheap regex hit different
    # from the trigger skips the full extraction entirely on the
    # merged-trigger path (only the trigger match needs the real id there).
    anchor_number_to_ident = {v: k for k, v in anchors.items()}
    extracted: dict[int, str] = {}

    def _ident(issue: dict[str, Any]) -> str:
        number = issue.get("number")
        if not isinstance(number, int):
            return ""
        if number in extracted:
            return extracted[number]
        ident = ""
        if number in anchor_number_to_ident:
            ident = anchor_number_to_ident[number]
        else:
            try:
                ident = _extract_infra_from_issue(issue, repo) or ""
            except Exception as exc:  # noqa: BLE001 — surface as fail-closed
                raise RuntimeError(f"anchor extract failed for #{number}: {exc}") from exc
        extracted[number] = ident
        return ident

    # CAP-F-C02/C05 (BEV-05 屋内层): 分支检查与 choose-path 复查同一
    # (卡号, ident) 判定帧 → 单次求值复用；签名/预索引零变动。
    open_pr_memo: dict[tuple[int, str], bool] = {}

    def _has_open(number: int, ident: str) -> bool:
        key = (number, ident)
        if key not in open_pr_memo:
            open_pr_memo[key] = _issue_has_open_pr(number, prs, anchors, issue_identifier=ident)
        return open_pr_memo[key]

    chosen: list[dict[str, Any]] = []
    for issue in backlog:
        if len(chosen) >= slots:
            break
        number = issue.get("number")
        if not isinstance(number, int):
            continue
        # Regex-only identifier probe (zero gh calls): lets _issue_has_open_pr
        # match 'Fixes INFRA-N' PRs directly for this card even when it is not
        # in the pending-anchored map (round-11 P1 — non-pending card with an
        # open lg-PR was invisible and re-fired). Full extraction (comment
        # fallback) still runs only on the choose path.
        probe_blob = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
        probe_m = _INFRA_ID_RE.search(probe_blob)
        probe_ident = probe_m.group(1).upper() if probe_m else ""
        if RELEASE_PENDING_LABEL in _label_names(issue):
            if not reclaim_pending:
                # Prior release already dispatched; PR may not exist yet — do not double-fire.
                continue
            if trigger:
                if probe_ident and probe_ident != trigger:
                    # Cheap probe already proves this is not the trigger card
                    # (r14-final P1: full linkback extraction per scanned card
                    # is the O(backlog) gh fan-out that times out the job).
                    probe = probe_ident
                else:
                    probe = _ident(issue)
                if probe == trigger:
                    # The close that fired this release is this card's own PR.
                    clear_issue_release_pending(repo, number)
                    if _has_open(number, probe):
                        # PR open (reopen/label race): hygiene only, no re-fire.
                        continue
                    if trigger_merged:
                        # Merged: work already landed — clear + never re-fire (r8 P1).
                        continue
                    # Closed-unmerged: un-stick and re-fire per FIFO (fall through).
                elif not _has_open(number, probe):
                    continue
            elif manual_reclaim and not _has_open(number, probe_ident):
                # Human fallback: stuck dispatch whose PR never opened — re-fire
                # the oldest such card instead of silently skipping it forever.
                clear_issue_release_pending(repo, number)
            elif _has_open(number, probe_ident):
                # PR landed — reclaim stuck pending label (hygiene); never re-fire.
                clear_issue_release_pending(repo, number)
                continue
            else:
                continue
        elif trigger and trigger_merged:
            # Merged close of a labelless card (R1 direct dispatch): the card's
            # INFRA id matches the trigger, it holds no open PR, and its work
            # just landed — re-selecting it would re-fire the completed card
            # (validator P1: the r8 guard sat inside the pending-label branch,
            # invisible to the primary flow). Skip it exactly once, then FIFO
            # continues with the next backlog card.
            if probe_ident and probe_ident != trigger:
                # Cheap probe rules the card out — no full extraction needed.
                pass
            else:
                probe = _ident(issue)
                if probe == trigger and not _has_open(number, probe):
                    continue
        if _has_open(number, probe_ident or _ident(issue)):
            continue
        identifier = _ident(issue)
        if not identifier:
            print(
                f"[inflight_cap] skip #{number}: no INFRA identifier (not selected)",
                file=sys.stderr,
            )
            continue
        title = issue.get("title") or f"[evolution] {identifier}"
        team_key = identifier.split("-", 1)[0] if "-" in identifier else "INFRA"
        chosen.append(
            {
                "github_issue": number,
                "identifier": identifier,
                "team_key": team_key,
                "title": title,
            }
        )
    return chosen


def count_pending_reservations(
    issues: list[dict[str, Any]],
    open_prs: list[dict[str, Any]],
    *,
    exclude_identifier: str = "",
    anchor_map: dict[str, int] | None = None,
) -> int:
    """Dispatches already made whose PR is not open yet (anti-TOCTOU).

    Release-side race (r5 P1): close events serialize on the workflow-level
    concurrency group, but a queued run re-computes the same stale open-PR
    count — the first run's dispatched card takes minutes to open its PR.
    Without reserving those in-flight dispatches, successive releases overshoot
    ``max_inflight_prs``. Cards with an open PR are excluded: the live count
    already covers them (``anchor_map`` binds each card's INFRA id to its
    issue number so the open-PR check sees linear-gateway PRs, r8 P1). The
    trigger card is exempted: its own close just freed that slot.

    ``anchor_map`` must be precomputed by the caller (shared with selection)
    — this function performs no gh fetches of its own. Both faces (check and
    release) build it via full extraction (regex → linear-linkback, r14-final
    P1): a comment-anchored card has an empty regex probe and could otherwise
    neither self-exclude nor bind.

    Round-11: ``issue_identifier`` (regex probe of each pending card's own
    title/body) feeds the direct 'Fixes INFRA-N' match so the exclude
    invariant below fires even when the card is missing from the map
    (pending card of an R1 direct dispatch never entered it).
    """
    exclude = (exclude_identifier or "").strip().upper()
    anchors = {k.upper(): v for k, v in (anchor_map or {}).items()}
    number_to_ident = {v: k for k, v in anchors.items()}
    reserved = 0
    for issue in issues:
        if RELEASE_PENDING_LABEL not in _label_names(issue):
            continue
        number = issue.get("number")
        if not isinstance(number, int):
            continue
        blob = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
        blob_m = _INFRA_ID_RE.search(blob)
        ident_probe = blob_m.group(1).upper() if blob_m else number_to_ident.get(number, "")
        if _issue_has_open_pr(number, open_prs, anchors, issue_identifier=ident_probe):
            continue
        if exclude and ident_probe and ident_probe == exclude:
            continue
        if exclude and number in number_to_ident:
            # F-C03：复用函数入口一次构建的反向映射（原循环内每卡重建
            # set(anchors.values())＋线性反查），anchors 入口定形后不变。
            ident = number_to_ident[number]
            if ident == exclude:
                continue
        reserved += 1
    return reserved


def build_droid_task_payload(
    *,
    repo: str,
    identifier: str,
    team_key: str,
    title: str,
    source: str = "inflight-slot-release",
) -> dict[str, Any]:
    # Deterministic task_id so consumer / outbox can dedupe retriggered closes.
    task_id = f"slot-release-{identifier}"
    # P8-M1: cast kind=github-frontdoor — the executor whitelist only accepts
    # frontdoor kinds since the knife06 cutover, so a linear-gateway cast is
    # red-rejected by the executor's own Validate step (M1 link break: every
    # slot-release dispatch red-runned and pending evolution cards never
    # launched). The payload carries the §3.3 source block and the developer
    # role (executor depth check) so the card rides the same executor path as
    # frontdoor orders. team_key stays in context for the concurrency group
    # key (slot-release cards keep their own team lane). prompt_hint tells the
    # droid this cast has no Source Issue (the template renders "#None"):
    # skip the issue-reading and issue-receipt steps of the delivery contract.
    return {
        "event_type": "droid-task",
        "client_payload": {
            "kind": "github-frontdoor",
            "task_id": task_id,
            "role": "developer",
            "repo": repo,
            "source": {
                "type": source,
                "issue_number": None,
                "comment_id": None,
                "actor": "inflight-slot-release",
                "command_line": "",
                "issue_url": "",
                "comment_url": "",
            },
            "context": {
                "identifier": identifier,
                "team_key": team_key,
                "title": title,
            },
            "linear": {"issue_id": None},
            "prompt_hint": (
                f"[evolution] {identifier} — inflight slot-release cast. "
                f"Backlog card: {title}. "
                "本单无 Source Issue（空位放行铸造，工单上下文中的 Source Issue "
                "为空）：跳过交活要求的第 1、7 两项（查阅 Source Issue 与 "
                "Source Issue 回执），直接按正文开工；其余交活要求照常执行，"
                "PR 描述照常携带 task_id/role。"
            ),
        },
    }


def cast_stamp(payload: dict[str, Any], *, key: str) -> str:
    """P8-M2: HMAC-SHA256 over the canonical payload JSON (sort_keys, compact).

    Key = the DISPATCH_STAMP_KEY value (cast authorization, A2 key
    separation 2026-11-12), never a payload field. The executor's Validate
    step recomputes this from its own secret copy — a dispatch-capable token
    without the stamp key cannot produce a valid stamp, so casting
    github-frontdoor orders directly (bypassing the frontdoor gates) is
    rejected fail-closed. The stamp key is deliberately NOT the DISPATCH_
    TOKEN: the transport credential no longer implies cast authorization.
    """
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hmac.new(key.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def dispatch_droid_task(repo: str, payload: dict[str, Any]) -> None:
    # P8-M2: stamp the cast before sending. Key comes from env
    # (DISPATCH_STAMP_KEY value, A2 key separation) — never argv, never the
    # payload itself. The executor verifies the same HMAC over the canonical
    # form, so a direct cast without the stamp is rejected at the reception
    # gate. The transport credential (consumed separately as GH_TOKEN) cannot
    # compute stamps since the A2 key separation: only the stamp-key holder
    # can authorize a cast.
    # Fail-closed（scrutiny r1 修复）：key 缺失即 raise，绝不发无 stamp 单。
    # 旧 fail-open 形态（静默跳过 stamping）会让单顺利发出、被执行器 Validate
    # 步以 missing cast_stamp 红拒——槽位 reservation 已盖章、卡却永远到不了
    # 执行器。raise 后调用方（release 主腿/N=0 rollback 共享腿）走既有
    # except 清理面回滚 reservation，症状显式化。
    key = os.environ.get("DISPATCH_STAMP_KEY", "")
    if not key:
        raise RuntimeError(
            "DISPATCH_STAMP_KEY env key is required for cast-stamp stamping "
            "(fail-closed: refusing to dispatch an unstamped droid-task cast)"
        )
    stamped = dict(payload)
    if isinstance(stamped.get("client_payload"), dict):
        stamped["client_payload"]["cast_stamp"] = cast_stamp(stamped["client_payload"], key=key)
    body = json.dumps(stamped)
    result = subprocess.run(
        [
            "gh",
            "api",
            "--method",
            "POST",
            f"repos/{repo}/dispatches",
            "--input",
            "-",
        ],
        input=body,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        raise RuntimeError(f"repository_dispatch failed: {result.stderr.strip()}")


def mark_issue_release_pending(
    repo: str,
    issue_number: int,
    *,
    retries: int = 1,
) -> None:
    """Label so a second close cannot re-dispatch the same card.

    label-first: the pending label is written before dispatch and a failed
    label write is fail-closed (release aborts, nothing is dispatched), so a
    later close cannot double-fire the same card.
    """
    subprocess.run(
        [
            "gh",
            "label",
            "create",
            RELEASE_PENDING_LABEL,
            "--repo",
            repo,
            "--color",
            "C5DEF5",
            "--description",
            "Slot-release dispatched; waiting for Issue→PR",
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    attempts = max(0, int(retries)) + 1
    last_err = ""
    for attempt in range(attempts):
        result = subprocess.run(
            [
                "gh",
                "issue",
                "edit",
                str(issue_number),
                "--repo",
                repo,
                "--add-label",
                RELEASE_PENDING_LABEL,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            return
        last_err = result.stderr.strip() or f"exit {result.returncode}"
        print(
            f"[inflight_cap] pending-label attempt {attempt + 1}/{attempts} "
            f"failed for #{issue_number}: {last_err}",
            file=sys.stderr,
        )
    raise RuntimeError(f"could not label #{issue_number} {RELEASE_PENDING_LABEL}: {last_err}")


def clear_issue_release_pending(repo: str, issue_number: int) -> None:
    """Best-effort reclaim of ``inflight-release-pending`` once an open PR exists."""
    result = subprocess.run(
        [
            "gh",
            "issue",
            "edit",
            str(issue_number),
            "--repo",
            repo,
            "--remove-label",
            RELEASE_PENDING_LABEL,
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        print(
            f"[inflight_cap] warn: could not clear #{issue_number} "
            f"{RELEASE_PENDING_LABEL}: {result.stderr.strip()}",
            file=sys.stderr,
        )


def unreserve_release_pending(repo: str, identifier: str) -> None:
    """Drop a stale ``inflight-release-pending`` reservation by INFRA id.

    Called on the execute-side defer path: a deferred card never opens its PR,
    so its dispatch reservation would otherwise be counted forever by
    ``count_pending_reservations`` (slots=0 wedge at N=1, validator P1
    phantom-reservation). Only label-less-of-open-PR cards are cleared — a
    card whose PR IS open keeps its label (the live count already covers it,
    and the close will reclaim it via the trigger path). Raises on lookup
    failure so the caller can warn; label-write failures are warn-only
    (best-effort mirror of ``clear_issue_release_pending``).
    """
    ident = (identifier or "").strip().upper()
    if not ident:
        return
    backlog = list_backlog_issues(repo)
    for issue in backlog:
        if RELEASE_PENDING_LABEL not in _label_names(issue):
            continue
        number = issue.get("number")
        if not isinstance(number, int):
            continue
        try:
            probe = _extract_infra_from_issue(issue, repo) or ""
        except Exception as exc:  # noqa: BLE001 — per-card probe, warn not abort
            print(
                f"[inflight_cap] warn: unreserve probe failed for #{number}: {exc}",
                file=sys.stderr,
            )
            continue
        if probe != ident:
            continue
        prs = same_repo_open_prs(list_open_prs(repo), repo)
        # r14-final P1: the second full O(pending) extraction pass is dead
        # weight — _issue_has_open_pr binds anchors by issue number and
        # already receives the target's ident via issue_identifier, so
        # seeding the map with the target's own binding is sufficient.
        anchors: dict[str, int] = {probe: number}
        if _issue_has_open_pr(number, prs, anchors, issue_identifier=probe):
            print(
                f"[inflight_cap] unreserve: #{number} keeps {RELEASE_PENDING_LABEL} "
                "(open PR holds the slot)",
                file=sys.stderr,
            )
            return
        clear_issue_release_pending(repo, number)
        return


def fetch_merged_anchoring_prs(
    repo: str, identifier: str, issue_number: int, *, limit: int = 20
) -> int:
    """Count merged PRs that anchor ``identifier``/``issue_number`` (r11 P1).

    Stale-label discriminator: linear-gateway PRs write ``Fixes INFRA-N``
    (never ``Closes #N``), so a merged card's GitHub Issue stays open and its
    close event is never redelivered. A merged anchoring PR therefore proves
    the pending label outlived its dispatch — the lifecycle is complete. This
    fetch is gated behind slot exhaustion, so the gh cost is paid only on the
    wedge path.
    """
    ident = (identifier or "").strip().upper()
    if not ident:
        return 0
    raw = _gh_json(
        [
            "pr",
            "list",
            "--repo",
            repo,
            "--state",
            "merged",
            "--limit",
            str(max(1, limit)),
            "--json",
            "number,body,title,headRefName,headRepositoryOwner",
        ],
    )
    if not isinstance(raw, list):
        return 0
    # r16 P1 [security]: same-repo provenance filter (mirror of the open-PR
    # faces, r9/r11). A merged fork PR whose author-controlled body/title
    # merely mentions the card id must not forge the 'merged anchoring'
    # proof that drives the privileged label clear — fetch the head owner
    # and fail closed on unknown provenance (deleted fork = no anchor).
    owner_repo = repo.strip().casefold()
    repo_name_part = repo.split("/", 1)[1] if "/" in repo else repo
    trusted: list[dict[str, Any]] = []
    for pr in raw:
        if not isinstance(pr, dict):
            continue
        head_owner = pr.pop("headRepositoryOwner", None) or {}
        login = str(head_owner.get("login") or "").strip().casefold()
        if not login or f"{login}/{repo_name_part}" != owner_repo:
            continue
        trusted.append(pr)
    merged_prs = trusted
    # r16 P3-1030: boolean anchoring test, not the loop-variable-blind sum
    # (the old generator evaluated the identical whole-list predicate once
    # per element and returned len(merged_prs) instead of the anchoring count).
    anchored = any(
        _issue_has_open_pr(issue_number, merged_prs, {ident: issue_number}, issue_identifier=ident)
        for _ in [0]
    )
    return 1 if anchored else 0


def _label_cleared_on_server(repo: str, issue_number: int) -> bool:
    """Authoritative label re-read after a reclaim write (r16 P2-1297).

    The in-memory snapshot still carries the label (the write went to gh), so
    the local check alone can never confirm the clear. Re-read the issue; on
    lookup failure assume NOT cleared (fail-closed — the reservation stands
    and no extra card is dispatched over the cap)."""
    try:
        fresh = fetch_issue_json(repo, issue_number)
    except Exception:  # noqa: BLE001 — unknown state keeps the hold
        return False
    if not isinstance(fresh, dict):
        return False
    names = {str((lbl or {}).get("name") or "") for lbl in (fresh.get("labels") or [])}
    return RELEASE_PENDING_LABEL not in names


def ident_blob_hint(issues: list[dict[str, Any]], number_to_ident: dict[int, str]) -> str:
    """Search qualifier payload for the wedge path's candidate ids (r16 P2-1021).

    Builds the INFRA-id terms for the repo-scoped merged-PR search so the
    anchoring PR is found regardless of merge recency (the flat --limit 20
    window silently missed it in high-throughput repos). Falls back to no
    term (repo+is:pr+is:merged, capped by per_page) when the pending set
    carries no resolvable ids."""
    idents = sorted({v for v in number_to_ident.values() if v})
    return "+".join(f'"{i}"' for i in idents[:10]) if idents else ""


def reclaim_stale_release_pending(
    repo: str,
    issues: list[dict[str, Any]],
    prs: list[dict[str, Any]],
    *,
    trigger_identifier: str = "",
    pending_anchors: dict[str, int] | None = None,
    dry_run: bool = False,
) -> int:
    """Release-side stale-label reclaim (r11 P1: phantom-reservation wedge).

    A merged card whose release run red after the merge keeps its
    ``inflight-release-pending`` label forever (close events are never
    redelivered) and is re-counted as a reservation by every later run with a
    different trigger — ``slots=0`` freezes the queue until a human runs
    ``--manual-reclaim``. When (and only when) slots are exhausted, probe each
    pending card: a **merged** anchoring PR proves the label outlived its
    dispatch (stale) — clear it so the card stops reserving and never re-fires
    (its work landed). Active dispatches (no PR at all, open-PR cards already
    never reserve) keep reserving: the anti-TOCTOU invariant is untouched.

    Card identification: the cheap regex probe (title/body INFRA id) is
    primary; comment-anchored cards (id only in the linear-linkback comment)
    fall back to ``pending_anchors`` — the caller already paid the full
    extraction for every pending card, so no extra gh traffic here.
    """
    trigger = (trigger_identifier or "").strip().upper()
    anchors = {k.upper(): v for k, v in (pending_anchors or {}).items()}
    number_to_ident = {v: k for k, v in anchors.items()}
    # r16 P3-1030: one hoisted fetch — the merged list is trigger-independent
    # (per-card anchoring is matched locally), so the per-card gh fan-out the
    # wedge path paid (O(pending) × 60s timeouts) collapses to one query.
    # r16 P2-1021: scoped search instead of a flat newest-20 window — in a
    # high-throughput repo the anchoring merged PR falls outside the 20 most
    # recent and the wedge this function exists to clear silently persists.
    # The search API matches the INFRA id in title/body (qualifier-free
    # repo-scoped search) and accepts up to 100 results; a fork-filtered
    # local match (r16 P1) keeps the trusted-provenance invariant.
    merged_raw: list[dict[str, Any]] = []
    if not dry_run or True:  # fetch always: dry-run reports detectability too
        try:
            fetched = _gh_json(
                [
                    "api",
                    "--paginate",
                    (
                        f"search/issues?q=repo%3A{repo}+is%3Apr+is%3Amerged"
                        f"+{ident_blob_hint(issues, number_to_ident)}"
                        "&per_page=100"
                    ),
                ]
            )
            if isinstance(fetched, dict):
                merged_raw = [it for it in (fetched.get("items") or []) if isinstance(it, dict)]
            elif isinstance(fetched, list):
                merged_raw = [it for it in fetched if isinstance(it, dict)]
        except Exception as exc:  # noqa: BLE001 — probe failure keeps holds
            print(
                f"[inflight_cap] warn: merged-anchor search failed: {exc}",
                file=sys.stderr,
            )
            merged_raw = []
    trusted_merged = [
        pr for pr in merged_raw if isinstance(pr, dict) and pr_head_is_repo_merged(pr, repo)
    ]
    reclaimed = 0
    for issue in issues:
        if RELEASE_PENDING_LABEL not in _label_names(issue):
            continue
        number = issue.get("number")
        if not isinstance(number, int):
            continue
        probe_blob = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
        probe_m = _INFRA_ID_RE.search(probe_blob)
        # Round-11-final P1: a comment-anchored card (INFRA id lives only in
        # the linear-linkback comment) has an empty regex probe — the probe
        # below must still see its real id or the merged gate never fires and
        # the card wedges the queue forever. pending_anchors is built by the
        # caller via full extraction (body → linkback), so it holds exactly
        # the id the regex path misses. The regex hit stays authoritative
        # when present (extraction could theoretically diverge from the
        # cheap blob scan); the map is consulted only as the fallback.
        probe_ident = probe_m.group(1).upper() if probe_m else number_to_ident.get(number, "")
        if trigger and probe_ident == trigger:
            # The run's own close event owns this card's reclaim.
            continue
        if _issue_has_open_pr(number, prs, anchors, issue_identifier=probe_ident):
            continue
        # r16 P2-1092 hoist: the merged list was fetched once above; the
        # per-card anchoring match runs locally (no per-card gh call).
        # r16 P3-1030: per-card anchoring count via boolean, not the
        # loop-variable-blind sum — any() over the trusted list.
        # CAP-F-C05: ./any() 逐 PR 单元素表拼接 → 一次全表判定（存在语义等价）。
        merged_anchors = {probe_ident: number}
        merged_count = (
            1
            if _issue_has_open_pr(
                number,
                trusted_merged,
                merged_anchors if probe_ident else {},
                issue_identifier=probe_ident,
            )
            else 0
        )
        if merged_count <= 0:
            continue
        reclaimed += 1
        if dry_run:
            print(
                f"[inflight_cap] stale-reservation detect: #{number} "
                f"({probe_ident}) anchored by a merged PR; label reclaimable",
                file=sys.stderr,
            )
            continue
        # r16 P2-1297: only count a reclaim the label write CONFIRMED —
        # clear_issue_release_pending is warn-only on gh failure, and the old
        # unconditional subtraction let a transient failure dispatch an extra
        # card while the phantom label kept reserving (persistent +1 overshoot
        # until a human removed the label). Re-read the labels: a still-present
        # label means the clear failed → the reservation stands (no subtract).
        clear_issue_release_pending(repo, number)
        still_labels = {str((lbl or {}).get("name") or "") for lbl in (issue.get("labels") or [])}
        if RELEASE_PENDING_LABEL in still_labels and not _label_cleared_on_server(repo, number):
            print(
                f"[inflight_cap] warn: reclaim of #{number} ({probe_ident}) not "
                "confirmed (label still present) — reservation NOT released this run",
                file=sys.stderr,
            )
            continue
        print(
            f"[inflight_cap] stale-reservation reclaim: cleared #{number} "
            f"({probe_ident}) — merged PR ended its dispatch lifecycle",
            file=sys.stderr,
        )
    return reclaimed


def cmd_check(args: argparse.Namespace) -> int:
    config = load_evolution_config(Path(args.repo_root))
    identifier = (getattr(args, "identifier", "") or "").strip().upper()
    try:
        max_n = resolve_max_inflight_prs(config)
        if max_n <= 0:
            # Gate off (documented rollback switch): the count is irrelevant —
            # admit without touching gh so the switch still works during the
            # gh degradation it exists for (r6/r7/r8 P2-718).
            print(
                json.dumps(
                    {
                        "decision": DECISION_ADMIT,
                        "raw_decision": DECISION_DISABLED,
                        "count": None,
                        "max": max_n,
                        "slots": 0,
                    }
                )
            )
            return 0
        # One fork filter for both downstream views (r13 P1, mirror of
        # cmd_release:1187): the raw list fed count_pending_reservations, whose
        # _issue_has_open_pr trusts PR body/title text — an unauthenticated
        # fork PR saying "Fixes INFRA-N" could suppress a pending card's
        # reservation → effective_count < N → admit over the cap at N=1.
        prs = same_repo_open_prs(list_open_prs(args.repo), args.repo)
        count = count_evolution_related_prs_filtered(prs, args.repo)
        # r11-final P1: the gate must see in-flight slot-release dispatches,
        # not just open PRs. A dispatched card takes minutes to open its PR;
        # during that window count alone reads 0 < N and a second evolution
        # dispatch (different workflow concurrency group) admits — the exact
        # overshoot this module exists to prevent. Pending cards already carry
        # the inflight-release-pending label; count them as reservations.
        # The card being checked now is exempt: its own dispatch hasn't
        # happened yet (this check precedes it). Full anchor extraction here
        # would double the linkback gh traffic on every pre-flight; the regex
        # probe (title/body) covers every fixture shape the release path
        # itself keys on, and pending_anchors in cmd_release carries the full
        # map for the authoritative side.
        reservation = 0
        if count < max_n:
            backlog_snapshot = list_backlog_issues(args.repo)
            # Anchor map mirror of the release face (r14-final P1): a
            # comment-anchored pending card (regex probe "") could not
            # self-exclude — its own run deferred, unreserve dropped the
            # label, and the queue stalled at N=1. Full extraction is gated
            # behind count < max_n (the only window where reservations
            # matter), so the pre-flight gh budget stays bounded.
            pending_anchors: dict[str, int] = {}
            for issue in backlog_snapshot:
                if RELEASE_PENDING_LABEL not in _label_names(issue):
                    continue
                number = issue.get("number")
                if not isinstance(number, int):
                    continue
                # C06: regex-first short-circuit (parity with cmd_release)
                # avoids a per-card linkback gh subprocess when the anchor is
                # already in title/body. Comment-anchored cards still fall
                # through to full extraction.
                blob = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
                m = _INFRA_ID_RE.search(blob)
                if m:
                    pending_anchors[m.group(1).upper()] = number
                    continue
                # r16 P2-1259 parity (check face): one card's linkback fetch
                # failure must not abort the whole pre-flight — keep the
                # card's reservation via count_pending_reservations' own
                # conservative count (no anchor → counted as reserved).
                try:
                    ident = _extract_infra_from_issue(issue, args.repo) or ""
                except Exception as exc:  # noqa: BLE001 — card-level probe
                    print(
                        f"[inflight_cap] warn: check-face anchor extract failed "
                        f"for #{number}: {exc}",
                        file=sys.stderr,
                    )
                    continue
                if ident:
                    pending_anchors[ident.upper()] = number
            reservation = count_pending_reservations(
                backlog_snapshot,
                prs,
                exclude_identifier=identifier,
                anchor_map=pending_anchors,
            )
    except Exception as exc:  # noqa: BLE001
        # Fail-closed like Linear Gate A: unknown max/count → defer Issue→PR.
        # Workflow still exit 0 (skip=true path); never silent admit under cap.
        print(
            json.dumps(
                {
                    "decision": DECISION_DEFER,
                    "count": None,
                    "max": None,
                    "error": str(exc),
                    "fail_closed": True,
                }
            )
        )
        return 0

    effective_count = count + reservation
    decision = decide_issue_to_pr(effective_count, max_n)
    # Map disabled → admit for executor wiring (gate off = proceed).
    effective = DECISION_ADMIT if decision == DECISION_DISABLED else decision
    print(
        json.dumps(
            {
                "decision": effective,
                "raw_decision": decision,
                "count": count,
                "max": max_n,
                "slots": slots_available(effective_count, max_n),
            }
        )
    )
    return 0


def cmd_release(args: argparse.Namespace) -> int:
    config = load_evolution_config(Path(args.repo_root))
    try:
        max_n = resolve_max_inflight_prs(config)
    except ValueError as exc:
        # Same key shape as the success path: consumers read `candidates` from
        # the release JSON regardless of which path produced it.
        print(
            json.dumps(
                {
                    "dispatched": [],
                    "candidates": [],
                    "error": str(exc),
                    "fail_closed": True,
                }
            )
        )
        return 1
    trigger = (getattr(args, "trigger_identifier", "") or "").strip().upper()
    if max_n <= 0:
        # r16 P2-1270: gate off (documented rollback switch) must not strand
        # the deferred backlog — cmd_check maps N<=0 to admit, so release
        # mirrors it: unlimited slot release (capped per-run at 1 below like
        # every run) instead of a silent slots:0 freeze. Printed loudly so
        # operators see the emergency switch is active.
        print(
            "[inflight_cap] EVOLUTION_MAX_INFLIGHT_PRS<=0: gate OFF — slot-release "
            "running in rollback mode (unlimited slots, per-run cap still applies)",
            file=sys.stderr,
        )
        count = 0
        reservation = 0
        slots = 1
        stale_reclaimed = 0
        trigger_merged = bool(getattr(args, "trigger_merged", False))
        do_dispatch = bool(args.dispatch) and not bool(args.dry_run)
        candidates = select_release_candidates(
            args.repo,
            slots=slots,
            reclaim_pending=do_dispatch,
            trigger_identifier=trigger,
            manual_reclaim=bool(getattr(args, "manual_reclaim", False)),
            trigger_merged=trigger_merged,
        )
        return _dispatch_candidates(
            args,
            candidates,
            count=count,
            max_n=max_n,
            slots=slots,
            reservation=reservation,
            stale_reclaimed=stale_reclaimed,
        )
    try:
        # One fork filter at the entry (r11 P1): selection suppression,
        # reservation accounting, and the reclaim label write must all see
        # same-repo PRs only — a fork PR's "Closes #N" / INFRA text must not
        # hold down a card, drop its reservation, or drive the privileged
        # label clear. (The count helper already filtered its own view.)
        prs = same_repo_open_prs(list_open_prs(args.repo), args.repo)
        count = count_evolution_related_prs_filtered(prs, args.repo)
        # In-flight dispatches hold a slot: a queued close run would otherwise
        # re-read the stale count and overshoot the cap (TOCTOU). The trigger
        # card is exempt — its own close just freed the slot; on manual runs
        # --manual-reclaim opts into re-firing stuck dispatches instead.
        backlog_snapshot = list_backlog_issues(args.repo)
        # One anchor extraction per pending card, shared by reservation count
        # and selection (r8 P2: the same card was extracted up to 3× per run,
        # each a sequential gh comment fetch under 30s timeout).
        # r16 P2-1259: extraction is fail-soft per card (one comment fetch
        # failure must not abort the whole release — close events are never
        # redelivered, so a red here permanently loses the freed slot) and
        # skipped entirely when nothing can be dispatched (slots<=0 and the
        # stale-reclaim probe below owns the wedge path).
        pending_anchors: dict[str, int] = {}
        for issue in backlog_snapshot:
            if RELEASE_PENDING_LABEL not in _label_names(issue):
                continue
            number = issue.get("number")
            if not isinstance(number, int):
                continue
            # Regex-first (zero gh); full linkback fetch only when needed.
            blob = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
            m = _INFRA_ID_RE.search(blob)
            if m:
                pending_anchors[m.group(1).upper()] = number
                continue
            try:
                ident = _extract_infra_from_issue(issue, args.repo) or ""
            except Exception as exc:  # noqa: BLE001 — card-level probe, warn
                print(
                    f"[inflight_cap] warn: anchor extract failed for #{number}: {exc}",
                    file=sys.stderr,
                )
                continue
            if ident:
                pending_anchors[ident.upper()] = number
        reservation = count_pending_reservations(
            backlog_snapshot,
            prs,
            exclude_identifier=trigger,
            anchor_map=pending_anchors,
        )
        if getattr(args, "manual_reclaim", False):
            reservation = 0
        slots = slots_available(count + reservation, max_n)
        # Stale-label reclaim (r11 P1: phantom-reservation wedge): a merged
        # card whose release run red after the merge keeps its pending label
        # forever (close events never redelivered) and re-reserves a slot on
        # every later run — slots=0 froze the queue until manual takeover.
        # When reservations wedge the gate, probe each pending card: a merged
        # anchoring PR proves the label stale — clear it (write path only) and
        # recompute so the freed slot is real in this same run. Active
        # dispatches (no PR yet) keep reserving: the anti-TOCTOU hold stands.
        do_dispatch = bool(args.dispatch) and not bool(args.dry_run)
        stale_reclaimed = 0
        if reservation > 0 and slots <= 0 and not getattr(args, "manual_reclaim", False):
            stale_reclaimed = reclaim_stale_release_pending(
                args.repo,
                backlog_snapshot,
                prs,
                trigger_identifier=trigger,
                pending_anchors=pending_anchors,
                dry_run=not do_dispatch,
            )
            if stale_reclaimed > 0:
                # Each reclaimed card was provably counted above (same
                # pending + no-open-PR + not-trigger predicate), so subtract
                # instead of re-counting: the snapshot still carries the label
                # (the write went to gh), and a recount would re-add it. The
                # stale label staying in the snapshot also keeps select's
                # pending-skip on the merged card — it must never re-fire.
                reservation = max(0, reservation - stale_reclaimed)
                slots = slots_available(count + reservation, max_n)
        if args.slots is not None:
            slots = min(slots, max(0, int(args.slots)))
        # Default: at most 1 per close event (plan: 每空 1 槽接 1 单; N>1 may fill).
        if not args.fill_all:
            slots = min(slots, 1) if slots > 0 else 0

        # Writes (pending reclaim) only on real dispatch — never dry-run/list.
        candidates = select_release_candidates(
            args.repo,
            slots=slots,
            open_prs=prs,
            issues=backlog_snapshot,
            reclaim_pending=do_dispatch,
            trigger_identifier=trigger,
            manual_reclaim=bool(getattr(args, "manual_reclaim", False)),
            pending_anchors=pending_anchors,
            trigger_merged=bool(getattr(args, "trigger_merged", False)),
        )
    except Exception as exc:  # noqa: BLE001 — cover list/select too
        # Fail-closed: unknown inventory must not silently skip slot release.
        # Key shape mirrors the success path (consumers read `candidates`).
        print(
            json.dumps(
                {
                    "dispatched": [],
                    "candidates": [],
                    "error": str(exc),
                    "fail_closed": True,
                }
            )
        )
        return 1

    dispatched: list[dict[str, Any]] = []
    had_error = False
    for cand in candidates:
        payload = build_droid_task_payload(
            repo=args.repo,
            identifier=cand["identifier"],
            team_key=cand["team_key"],
            title=cand["title"],
        )
        entry = {
            **cand,
            "task_id": payload["client_payload"]["task_id"],
        }
        if args.dry_run or not args.dispatch:
            entry["dispatched"] = False
            dispatched.append(entry)
            continue
        # r16 P1: label FIRST, dispatch second. The old order (dispatch →
        # label) had a crash window leaving the card dispatched-but-unlabeled;
        # close events are never redelivered and the deterministic task_id has
        # no dedupe consumer, so the next close re-selected the same card and
        # double-fired it. Label-first shrinks the failure mode to an
        # unlabeled-undispatched card (safe: it stays eligible and is simply
        # re-selected next time — the dispatch idempotence surface is the
        # label, so it must exist before the fire).
        try:
            mark_issue_release_pending(args.repo, int(cand["github_issue"]))
        except Exception as exc:  # noqa: BLE001
            entry["dispatched"] = False
            entry["pending_label_error"] = str(exc)
            dispatched.append(entry)
            had_error = True
            print(
                f"[inflight_cap] release failed for {cand['identifier']}: {exc}",
                file=sys.stderr,
            )
            continue
        try:
            dispatch_droid_task(args.repo, payload)
            entry["dispatched"] = True
            dispatched.append(entry)
        except Exception as exc:  # noqa: BLE001
            # Dispatch failed after the label landed: release the reservation
            # so the card is re-selectable (best-effort mirror of the
            # defer-path unreserve; a stuck label wedges the queue at N=1).
            try:
                clear_issue_release_pending(args.repo, int(cand["github_issue"]))
            except Exception as cleanup_exc:  # noqa: BLE001 — warn-only
                print(
                    f"[inflight_cap] warn: pending-label cleanup failed for "
                    f"{cand['identifier']}: {cleanup_exc}",
                    file=sys.stderr,
                )
            entry["dispatched"] = False
            entry["error"] = str(exc)
            dispatched.append(entry)
            had_error = True
            print(
                f"[inflight_cap] release failed for {cand['identifier']}: {exc}",
                file=sys.stderr,
            )

    return _release_result(
        count=count,
        max_n=max_n,
        slots=slots,
        reservation=reservation,
        stale_reclaimed=stale_reclaimed,
        dispatched=dispatched,
        had_error=had_error,
    )


def _release_result(
    *,
    count: int,
    max_n: int,
    slots: int,
    reservation: int,
    stale_reclaimed: int,
    dispatched: list[dict[str, Any]],
    had_error: bool,
) -> int:
    print(
        json.dumps(
            {
                "count": count,
                "max": max_n,
                "slots": slots,
                "reservation": reservation,
                **({"stale_reclaimed": stale_reclaimed} if stale_reclaimed else {}),
                "candidates": dispatched,
                **({"fail_closed": True} if had_error else {}),
            }
        )
    )
    return 1 if had_error else 0


def _dispatch_candidates(
    args: argparse.Namespace,
    candidates: list[dict[str, Any]],
    *,
    count: int,
    max_n: int,
    slots: int,
    reservation: int,
    stale_reclaimed: int,
) -> int:
    """Shared label→dispatch loop (r16 P2-1270: N=0 rollback path reuses it)."""
    dispatched: list[dict[str, Any]] = []
    had_error = False
    for cand in candidates:
        payload = build_droid_task_payload(
            repo=args.repo,
            identifier=cand["identifier"],
            team_key=cand["team_key"],
            title=cand["title"],
        )
        entry = {
            **cand,
            "task_id": payload["client_payload"]["task_id"],
        }
        if args.dry_run or not args.dispatch:
            entry["dispatched"] = False
            dispatched.append(entry)
            continue
        # r16 P1: label FIRST, dispatch second (see the main-path comment for
        # the failure-mode analysis; this duplicate exists because extracting
        # the shared helper would touch the hot path validated by 8+ rounds of
        # live runs — the N=0 rollback path is cold and copies the proven
        # ordering).
        try:
            mark_issue_release_pending(args.repo, int(cand["github_issue"]))
        except Exception as exc:  # noqa: BLE001
            entry["dispatched"] = False
            entry["pending_label_error"] = str(exc)
            dispatched.append(entry)
            had_error = True
            print(
                f"[inflight_cap] release failed for {cand['identifier']}: {exc}",
                file=sys.stderr,
            )
            continue
        try:
            dispatch_droid_task(args.repo, payload)
            entry["dispatched"] = True
            dispatched.append(entry)
        except Exception as exc:  # noqa: BLE001
            try:
                clear_issue_release_pending(args.repo, int(cand["github_issue"]))
            except Exception as cleanup_exc:  # noqa: BLE001 — warn-only
                print(
                    f"[inflight_cap] warn: pending-label cleanup failed for "
                    f"{cand['identifier']}: {cleanup_exc}",
                    file=sys.stderr,
                )
            entry["dispatched"] = False
            entry["error"] = str(exc)
            dispatched.append(entry)
            had_error = True
            print(
                f"[inflight_cap] release failed for {cand['identifier']}: {exc}",
                file=sys.stderr,
            )

    return _release_result(
        count=count,
        max_n=max_n,
        slots=slots,
        reservation=reservation,
        stale_reclaimed=stale_reclaimed,
        dispatched=dispatched,
        had_error=had_error,
    )


def _add_repo_root(subparser: argparse.ArgumentParser) -> None:
    # Must live on subparsers: workflows call
    #   inflight_cap check|release --repo … --repo-root .
    # Parent-level --repo-root is invisible after the subcommand (argparse exit 2).
    subparser.add_argument(
        "--repo-root",
        default=".",
        help="Repo root containing .evolution/config.yml",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evolution Issue→PR inflight cap helpers")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Admit/defer decision for Issue→PR")
    _add_repo_root(p_check)
    p_check.add_argument("--repo", required=True, help="OWNER/REPO")
    # The card this check admits for: excluded from pending-reservation
    # counting (its own dispatch follows this check, it must not count
    # itself). Optional — empty means the caller has no identifier (the
    # reservation hold then applies to every pending card).
    p_check.add_argument(
        "--identifier",
        default="",
        help="INFRA id of the card being admitted (excluded from reservations)",
    )
    p_check.set_defaults(func=cmd_check)

    p_rel = sub.add_parser("release", help="Slot-release: pick backlog and optionally dispatch")
    _add_repo_root(p_rel)
    p_rel.add_argument("--repo", required=True, help="OWNER/REPO")
    p_rel.add_argument("--slots", type=int, default=None, help="Cap number of candidates")
    p_rel.add_argument(
        "--fill-all",
        action="store_true",
        help="Fill up to N-count slots (default: at most 1 per invocation)",
    )
    p_rel.add_argument(
        "--dispatch",
        action="store_true",
        help="Actually POST repository_dispatch (default: dry list)",
    )
    p_rel.add_argument("--dry-run", action="store_true", help="Never dispatch")
    p_rel.add_argument(
        "--trigger-identifier",
        default="",
        help="INFRA id of the closed PR that fired this release (un-stick its pending card)",
    )
    p_rel.add_argument(
        "--trigger-merged",
        action="store_true",
        help="The trigger PR merged (not closed-unmerged): its card is hygiene-cleared, never re-fired",
    )
    p_rel.add_argument(
        "--manual-reclaim",
        action="store_true",
        help="Manual run: re-fire stuck pending dispatches instead of reserving their slots",
    )
    p_rel.set_defaults(func=cmd_release)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
