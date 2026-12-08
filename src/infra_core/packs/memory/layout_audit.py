#!/usr/bin/env python3.12
"""Audit project memory layout and detect legacy/residue patterns.

Migrated from memory-core ``memory_core/tools/audit_project_layout.py`` into
the infra-core memory rule pack. Behaviour is kept equivalent; the only
adaptations are:

- ownership primitives come from ``.ownership_reader`` instead of
  ``memory_core.ownership`` (no memory_core dependency)
- ``classify_owned_path`` is injectable (``Callable[[str], Owned | None]``);
  when not injected it defaults to ``ownership_reader.classify_owned_path``
- ``--repo-root`` is accepted as an alias of ``--target``
- ``validate_ownership_schema`` is provided locally against the memory-core
  default domain set (resources are not parsed by ownership_reader, so
  resource-level validation does not apply under the default classifier)
- RPACK-F-07: ``audit_project_layout`` carries its ownership.toml parse on
  the ``AuditResult`` and ``plan_residue_migration`` reuses it, collapsing
  the audit→plan chain to a single tomllib parse; standalone plan entries
  and injected ``--ownership`` audits keep the legacy re-parse

Usage:
    infra-layout-audit --target /path/to/project
    infra-layout-audit --repo-root /path/to/project --json
    infra-layout-audit --target /path/to/project --json --severity P0

This tool performs read-only analysis of a project directory to identify:
- Memory structure patterns (.memory, memory/, project-map/, etc.)
- Root pollution (scattered reports, dumps, backups)
- Manifest integrity issues
- Legacy multi-generation memory conflicts

Output:
    JSON with findings array containing severity, kind, path, message, suggested_bucket
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Callable, cast

from . import ownership_reader as _default_ownership

# Precompiled INDEX.md markdown-reference pattern (legacy literal form
# ``re.findall(r"\[.*?\]\((.*?)\)", ...)`` — identical semantics, compiled once).
_MARKDOWN_LINK_RE = re.compile(r"\[.*?\]\((.*?)\)")

# Injected classifier contract: takes a project-relative path (forward
# slashes) and returns an ``Owned`` instance when the path is owned/protected,
# ``None`` when it is not. memory-core consumers may inject their own
# ``memory_core.ownership.classify_owned_path``-based callable for semantic
# parity; the anti-drift contract test asserts identical outputs.
ClassifyOwnedPath = Callable[[str], Any]

# RPACK-F-07 sentinel: ``AuditResult._ownership_raw`` value when the audit side
# did not capture a parse (standalone construction, injected ``--ownership``
# path, or no ownership.toml at all). Distinct from ``None`` (captured parse
# that came back missing/unparseable), which the plan side must reuse.
# Runtime value is a unique ``object``; the cast only reconciles the declared
# ``dict | None`` type of the field/parameter defaults that consume it — the
# sentinel is never used as a dict, only compared by identity (``is``).
_PARSE_NOT_CAPTURED = cast("dict[str, Any] | None", object())


@dataclass
class Finding:
    """A single audit finding."""

    severity: str  # P0, P1, P2
    kind: str
    path: str
    message: str
    suggested_bucket: str


@dataclass
class AuditResult:
    """Complete audit result."""

    target: str
    findings: list[Finding] = field(default_factory=list)
    scanned_dirs: int = 0
    scanned_files: int = 0
    # RPACK-F-07: raw ownership.toml parse produced by ``audit_project_layout``
    # so the plan side can reuse it instead of re-parsing. Defaults to the
    # ``_PARSE_NOT_CAPTURED`` sentinel: standalone ``AuditResult()`` consumers
    # keep the legacy re-parse; serialized forms (``to_dict``) never include it.
    _ownership_raw: dict[str, Any] | None = field(
        default=_PARSE_NOT_CAPTURED, repr=False, compare=False
    )
    # Suppress consumption: number of findings dropped by .evolution/suppress.json
    # entries before the severity filter. Not part of equality semantics so
    # AuditResult comparisons (guards) stay keyed on the actionable set.
    suppressed_count: int = field(default=0, repr=False, compare=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "findings": [
                {
                    "severity": f.severity,
                    "kind": f.kind,
                    "path": f.path,
                    "message": f.message,
                    "suggested_bucket": f.suggested_bucket,
                }
                for f in self.findings
            ],
            "summary": {
                "total": len(self.findings),
                "p0": len([f for f in self.findings if f.severity == "P0"]),
                "p1": len([f for f in self.findings if f.severity == "P1"]),
                "p2": len([f for f in self.findings if f.severity == "P2"]),
                "scanned_dirs": self.scanned_dirs,
                "scanned_files": self.scanned_files,
                "suppressed": self.suppressed_count,
            },
        }


# Root pollution move destination used by memory-apply-residue-plan
ROOT_POLLUTION_DEST = "memory/artifacts/reports"


# Step 2.8: FORBIDDEN_OVERWRITE_PATTERNS replaced with classify_owned_path() calls
# The following patterns are now detected via classify_owned_path():
# - AGENTS.md (owned resource)
# - INDEX.md (owned via project_map domain)
# - project-map/** (owned domain)
# - CLAUDE.md (owned resource via domain)
# - memory/system/** (owned domain)
# - memory/** (owned domain)
# Legacy kept for backward compatibility during transition
LEGACY_FORBIDDEN_OVERWRITE_PATTERNS = [
    "AGENTS.md",
    "INDEX.md",
    "project-map/**",
    "CLAUDE.md",
]

# Action types for migration plan
ACTION_ADOPT_EXISTING_MEMORY = "adopt_existing_memory"
ACTION_MOVE_ROOT_POLLUTION = "move_root_pollution"
ACTION_IGNORE_RUNTIME_ARTIFACT = "ignore_runtime_artifact"
ACTION_MARK_LEGACY_READONLY = "mark_legacy_readonly"
ACTION_MANUAL_DECISION_REQUIRED = "manual_decision_required"


ROOT_DOCUMENT_ENTRYPOINT_DIRS = {
    "doc",
    "docs",
    "documentation",
}

# Root files that are allowed/expected (should NOT be flagged as pollution)
ALLOWED_ROOT_FILES = {
    # Documentation
    "README.md",
    "README.rst",
    "README.txt",
    "README",
    "CHANGELOG.md",
    "CHANGELOG.rst",
    "CHANGELOG.txt",
    "CHANGELOG",
    "CHANGES.md",
    "CHANGES.rst",
    "CHANGES.txt",
    "CHANGES",
    "HISTORY.md",
    "HISTORY.rst",
    "HISTORY.txt",
    "HISTORY",
    "LICENSE",
    "LICENSE.md",
    "LICENSE.txt",
    "COPYING",
    "COPYING.md",
    "COPYING.txt",
    "NOTICE",
    "NOTICE.md",
    "NOTICE.txt",
    "CONTRIBUTING.md",
    "CONTRIBUTING.rst",
    "CONTRIBUTING.txt",
    "CODE_OF_CONDUCT.md",
    "CODE_OF_CONDUCT.rst",
    "CODE_OF_CONDUCT.txt",
    "SECURITY.md",
    "SECURITY.rst",
    "SECURITY.txt",
    "AUTHORS",
    "AUTHORS.md",
    "AUTHORS.txt",
    "MAINTAINERS",
    "MAINTAINERS.md",
    "MAINTAINERS.txt",
    "AGENTS.md",
    "CLAUDE.md",
    "CLAUDE",
    "INDEX.md",
    "INDEX",
    "NOW.md",
    # Config
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    ".pre-commit-config.yaml",
    ".pre-commit-config.yml",
    # Python
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "requirements.txt",
    "requirements-dev.txt",
    "requirements-test.txt",
    "Pipfile",
    "MANIFEST.in",
    ".python-version",
    "poetry.lock",
    "uv.lock",
    # Node
    "package.json",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    ".npmignore",
    ".npmrc",
    ".nvmrc",
    # Rust
    "Cargo.toml",
    "Cargo.lock",
    # Go
    "go.mod",
    "go.sum",
    # Docker
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    ".dockerignore",
    # CI/CD
    ".gitlab-ci.yml",
    ".travis.yml",
    "appveyor.yml",
    "azure-pipelines.yml",
    "Jenkinsfile",
    "Makefile",
    "makefile",
    "GNUmakefile",
    # IDE
    ".vscode",
    ".idea",
    ".vs",
}

ALLOWED_ROOT_PATTERNS = [
    # README variants
    "README*",
    # CHANGELOG variants
    "CHANGELOG*",
    "CHANGES*",
    "HISTORY*",
    # License variants
    "LICENSE*",
    "COPYING*",
    "NOTICE*",
    # Config files
    ".*ignore",
    ".*rc",
    ".*rc.*",
    # Package files
    "setup.*",
    "pyproject.*",
    "requirements*.txt",
    # Lock files
    "*.lock",
    "Poetry.lock",
    "uv.lock",
    # CI templates
    ".github/**/*",
    ".circleci/**/*",
]

# Root pollution patterns (files that should not be in root)
ROOT_POLLUTION_PATTERNS = [
    ("*report*.md", "P1", "root_report", "Root-level report file"),
    ("*audit*.md", "P1", "root_audit", "Root-level audit file"),
    ("p[0-9]-*.md", "P1", "root_plan", "Root-level phase plan file"),
    ("*.bak", "P2", "root_backup", "Root-level backup file"),
    ("*.backup.*", "P2", "root_backup", "Root-level backup file"),
    ("*dump*.json", "P1", "root_dump", "Root-level dump file"),
    ("*dump*.md", "P1", "root_dump", "Root-level dump file"),
]

# Memory structure patterns to detect
MEMORY_STRUCTURE_PATTERNS = {
    ".memory": ("dot_memory", "Modern memory-core structure"),
    "memory": ("current_memory", "Current memory/ directory"),
    "project-map": ("project_map", "Project map directory"),
    "workspace/memory": ("workspace_memory", "Workspace memory directory"),
    "workspace/project-map": ("workspace_project_map", "Workspace project-map directory"),
    "history-projects": ("history_projects", "History projects directory"),
    "memory/artifacts/memory-hook": ("artifacts_memory_hook", "Memory hook artifacts"),
}


def _is_allowed_root_file(name: str) -> bool:
    """Check if a root file is allowed/expected."""
    return name in ALLOWED_ROOT_FILES or any(
        fnmatch.fnmatch(name, pattern) for pattern in ALLOWED_ROOT_PATTERNS
    )


def _check_root_pollution(root: Path, result: AuditResult) -> None:
    """Check for root-level pollution files and forbidden document entrypoints."""
    for item in root.iterdir():
        name = item.name
        if item.is_symlink() and name in ROOT_DOCUMENT_ENTRYPOINT_DIRS:
            result.findings.append(
                Finding(
                    severity="P1",
                    kind="root_docs_symlink",
                    path=name,
                    message=f"Root-level document symlink is forbidden; use memory/docs/: {name}",
                    suggested_bucket="root_pollution",
                )
            )
            continue
        if item.is_dir() and name in ROOT_DOCUMENT_ENTRYPOINT_DIRS:
            result.findings.append(
                Finding(
                    severity="P1",
                    kind="root_docs_dir",
                    path=name,
                    message=f"Root-level document directory is forbidden; use memory/docs/: {name}",
                    suggested_bucket="root_pollution",
                )
            )
            continue
        if item.is_dir():
            continue
        if _is_allowed_root_file(name):
            continue
        for pattern, severity, kind, message in ROOT_POLLUTION_PATTERNS:
            if fnmatch.fnmatch(name, pattern):
                result.findings.append(
                    Finding(
                        severity=severity,
                        kind=kind,
                        path=str(item.relative_to(root)),
                        message=f"{message}: {name}",
                        suggested_bucket="root_pollution",
                    )
                )
                break


def load_suppressions(repo_root: Path) -> list[dict[str, Any]]:
    """Load suppression list from .evolution/suppress.json.

    Returns empty list when file is missing or empty (non-blocking).
    """
    suppress_path = repo_root / ".evolution" / "suppress.json"
    if not suppress_path.exists():
        return []
    try:
        with suppress_path.open(encoding="utf-8") as f:
            data = json.load(f)
        entries = data.get("suppressed", [])
        if not isinstance(entries, list):
            print(
                "[evolution] Warning: suppress.json 'suppressed' is not a list, treating as empty",
                file=sys.stderr,
            )
            return []

        # Validate expires fields once during load to avoid repeated warnings
        valid_entries: list[dict[str, Any]] = []
        for entry in entries:
            # Schema guard: skip non-dict entries (structural error)
            if not isinstance(entry, dict):
                print(
                    f"[evolution] Warning: suppression entry is not a dict, skipping: {entry!r}",
                    file=sys.stderr,
                )
                continue

            valid_entries.append(entry)
            expires_str = entry.get("expires")

            if expires_str is None:
                # VAL-SUPPRESS-001: Missing expires field → deprecation warning (backward compat, entry still works)
                print(
                    f"[evolution] DeprecationWarning: suppression entry "
                    f"{entry.get('rule_id', 'UNKNOWN')} @ {entry.get('location', 'UNKNOWN')} "
                    f"is missing 'expires' field; treating as permanent suppression. "
                    f"Add 'expires: YYYY-MM-DD' to suppress.json.",
                    file=sys.stderr,
                )
            else:
                try:
                    date.fromisoformat(str(expires_str))
                except (ValueError, TypeError):
                    print(
                        f"[evolution] Warning: malformed expires value '{expires_str}' "
                        f"in suppression entry {entry.get('rule_id', 'UNKNOWN')} @ {entry.get('location', 'UNKNOWN')}, "
                        f"treating as expired",
                        file=sys.stderr,
                    )

        return valid_entries
    except (json.JSONDecodeError, OSError) as e:
        print(f"[evolution] Warning: Failed to load suppress.json: {e}", file=sys.stderr)
        return []


def _is_suppression_expired(entry: dict[str, Any]) -> bool:
    """Check if a suppression entry has expired based on its expires field.

    Returns:
        True if the entry is expired (should not suppress)
        False if the entry is valid (should suppress)
    """
    expires_str = entry.get("expires")

    # No expires field = permanent suppression (backward compatibility)
    if expires_str is None:
        return False

    # Try to parse ISO 8601 date
    try:
        expires_date = date.fromisoformat(str(expires_str))
        today = datetime.now(UTC).date()
        return expires_date < today
    except (ValueError, TypeError):
        # Malformed expires value = fail open (don't suppress)
        # Warning is emitted during load_suppressions() to avoid repetition
        return True


def _finding_is_suppressed(
    severity: str, kind: str, path: str, suppressions: list[dict[str, Any]]
) -> bool:
    """Match an audit finding against suppression entries (rule = kind.upper())."""
    for entry in suppressions:
        rule_match = entry.get("rule_id", "") in ("*", kind.upper())
        loc_match = entry.get("location", "") in ("*", path)
        if rule_match and loc_match and not _is_suppression_expired(entry):
            return True
    return False


def _check_memory_structures(root: Path, result: AuditResult) -> None:
    """Check for memory structure patterns."""
    # Adopted-memory gate: when the target has an adopted memory system
    # (memory/system exists AND at least one system marker file), the three
    # adoption-era kinds are structural expectations, not findings. A bare
    # empty memory/system dir (no marker) is not an adopted system and keeps
    # the legacy reporting behaviour.
    system_dir = root / "memory" / "system"
    adopted_memory_system = system_dir.exists() and any(
        (system_dir / marker).exists()
        for marker in ("memory.lock", "ownership.toml", "manifest.json")
    )
    for rel_path, (kind, description) in MEMORY_STRUCTURE_PATTERNS.items():
        if adopted_memory_system and kind in (
            "current_memory",
            "project_map",
            "artifacts_memory_hook",
        ):
            continue
        full_path = root / rel_path
        if full_path.exists():
            # P0 for dot_memory (modern), P1 for current_memory and others
            if kind == "dot_memory":
                severity = "P0"
            elif kind == "current_memory":
                severity = "P1"
            else:
                severity = "P1"
            result.findings.append(
                Finding(
                    severity=severity,
                    kind=kind,
                    path=rel_path,
                    message=f"Detected {description}",
                    suggested_bucket=_suggest_bucket_for_memory(kind),
                )
            )


def _suggest_bucket_for_memory(kind: str) -> str:
    """Suggest a bucket for memory structure findings."""
    bucket_map = {
        "dot_memory": "direct_manage",
        "current_memory": "direct_manage",
        "project_map": "continue_active",
        "workspace_memory": "needs_human_decision",
        "workspace_project_map": "needs_human_decision",
        "history_projects": "legacy_readonly",
        "artifacts_memory_hook": "continue_active",
    }
    return bucket_map.get(kind, "needs_human_decision")


def _check_manifest(root: Path, result: AuditResult) -> None:
    """Check memory/system/manifest.json for issues."""
    manifest_path = root / "memory" / "system" / "manifest.json"
    if not manifest_path.exists():
        return

    try:
        content = manifest_path.read_text(encoding="utf-8")
        data = json.loads(content)
    except (json.JSONDecodeError, OSError) as e:
        result.findings.append(
            Finding(
                severity="P1",
                kind="manifest_invalid",
                path="memory/system/manifest.json",
                message=f"Manifest is invalid JSON: {e}",
                suggested_bucket="needs_human_decision",
            )
        )
        return

    entries = data.get("entries", [])
    # Precise prefix matching: only flag true runtime paths.
    # Normalize to forward slashes before matching.
    runtime_prefixes = (
        "memory/artifacts/",
        "memory/system/cache/",
        "tmp/",
        "memory/log/",
    )

    for entry in entries:
        path = entry.get("path", "")
        # Use rel_path (project-relative) for prefix matching to avoid
        # false positives when the project lives under /tmp/ or another
        # path that happens to contain a runtime prefix substring.
        rel_path = entry.get("rel_path", "")
        # Normalize to forward slashes for consistent prefix matching
        normalized_path = rel_path.replace("\\", "/") or path.replace("\\", "/")
        for prefix in runtime_prefixes:
            if normalized_path.startswith(prefix) or f"/{prefix}" in normalized_path:
                result.findings.append(
                    Finding(
                        severity="P2",
                        kind="manifest_includes_runtime",
                        path="memory/system/manifest.json",
                        message=f"Manifest includes runtime/tmp/log path: {path}",
                        suggested_bucket="runtime_ignore",
                    )
                )
                break


def _check_multi_generation_conflict(root: Path, result: AuditResult) -> None:
    """Check for multi-generation memory conflicts.

    Conflict rules:
    - memory/system + memory: NOT a conflict (both are current/valid)
    - memory/system + memory + project-map: NOT a conflict
    - Current root layout (memory/system/memory/project-map) + workspace/memory: CONFLICT
    - Current root layout + workspace/project-map: CONFLICT
    - history-projects: Does NOT participate in active conflict
    """
    has_system_memory = (root / "memory" / "system").exists()
    has_current_memory = (root / "memory").exists()
    has_project_map = (root / "project-map").exists()
    has_workspace_memory = (root / "workspace" / "memory").exists()
    has_workspace_project_map = (root / "workspace" / "project-map").exists()

    # Build list of active current structures (excluding history-projects)
    current_structures = []
    if has_system_memory:
        current_structures.append("memory/system")
    if has_current_memory:
        current_structures.append("memory/")
    if has_project_map:
        current_structures.append("project-map/")

    # Build list of workspace legacy structures
    workspace_structures = []
    if has_workspace_memory:
        workspace_structures.append("workspace/memory/")
    if has_workspace_project_map:
        workspace_structures.append("workspace/project-map/")

    # Conflict: current root layout + workspace structures
    if current_structures and workspace_structures:
        locations = current_structures + workspace_structures
        result.findings.append(
            Finding(
                severity="P0",
                kind="multi_generation_conflict",
                path=root.name,
                message=(
                    f"Root memory structures conflict with workspace legacy: {', '.join(locations)}"
                ),
                suggested_bucket="needs_human_decision",
            )
        )


def _check_agents_md(root: Path, result: AuditResult) -> None:
    """Check AGENTS.md for marker-based vs legacy content."""
    agents_path = root / "AGENTS.md"
    if not agents_path.exists():
        return

    try:
        content = agents_path.read_text(encoding="utf-8")
    except OSError:
        return

    has_begin_marker = "<!-- MEMORY_HOOK_BEGIN -->" in content
    has_end_marker = "<!-- MEMORY_HOOK_END -->" in content

    if has_begin_marker and has_end_marker:
        # Modern marker-based structure
        result.findings.append(
            Finding(
                severity="P2",
                kind="agents_md_marked",
                path="AGENTS.md",
                message="AGENTS.md has MEMORY_HOOK markers (modern format)",
                suggested_bucket="direct_manage",
            )
        )
    elif "memory" in content.lower() or "hook" in content.lower():
        # Legacy unmarked content
        result.findings.append(
            Finding(
                severity="P1",
                kind="agents_md_unmarked",
                path="AGENTS.md",
                message="AGENTS.md contains memory/hook references without markers",
                suggested_bucket="needs_human_decision",
            )
        )


def _check_index_md(root: Path, result: AuditResult) -> None:
    """Check for root INDEX.md that might be business content."""
    index_path = root / "INDEX.md"
    if not index_path.exists():
        return

    try:
        content = index_path.read_text(encoding="utf-8")
        # Check if it looks like a business INDEX vs memory INDEX
        if "project-map" not in content.lower() and "memory" not in content.lower():
            result.findings.append(
                Finding(
                    severity="P2",
                    kind="index_md_business",
                    path="INDEX.md",
                    message="INDEX.md appears to be business content (not memory structure)",
                    suggested_bucket="continue_active",
                )
            )
    except OSError:
        pass


def _scan_directory_stats(root: Path, result: AuditResult) -> None:
    """Collect basic scan statistics."""
    result.scanned_dirs = 0
    result.scanned_files = 0

    for item in root.iterdir():
        if item.is_dir():
            result.scanned_dirs += 1
        else:
            result.scanned_files += 1


# Default ownership domains/resources mirroring memory-core's
# DEFAULT_OWNERSHIP_DOMAINS / DEFAULT_OWNERSHIP_RESOURCES. Used as the
# reference baseline for schema weakening checks; ownership_reader does not
# parse [[resources]], so resources are read from the TOML directly here.
_DEFAULT_DOMAIN_LEVELS: dict[str, str] = {
    "memory_docs": "critical",
    "memory_kb": "critical",
    "memory_system": "critical",
    "project_map": "critical",
    "audit": "critical",
    "review": "critical",
    "memory_log": "standard",
}

_DEFAULT_RESOURCE_LEVELS: dict[str, str] = {
    "agents_md": "critical",
    "audit_summary": "critical",
    "readme_md": "critical",
    "changelog_md": "critical",
    "contributing_md": "critical",
    "memory_lock": "critical",
    "adapter_toml": "critical",
    "ownership_toml": "critical",
    "migrations_log": "standard",
    "manifest_json": "critical",
    "error_log": "standard",
}

# least -> most strict
_LEVEL_ORDER = {"recommended": 0, "standard": 1, "critical": 2}


def _load_ownership_toml_raw(
    root: Path, ownership_path: Path | None = None
) -> dict[str, Any] | None:
    """Parse memory/system/ownership.toml into a raw dict.

    Args:
        root: Project root used to derive the default ownership path.
        ownership_path: Explicit ownership.toml path (S1a ``--ownership``
            injection). When None, the derived path
            ``root / "memory" / "system" / "ownership.toml"`` is used
            (behavior unchanged).

    Returns:
        None if the file is missing or unparseable (memory-core's loader
        falls back to defaults in that case - no weakening to report);
        the parsed dict otherwise (``{}`` for a valid-but-empty file, which
        memory-core validates against defaults and flags as fully deleted).
    """
    path = (
        ownership_path
        if ownership_path is not None
        else root / "memory" / "system" / "ownership.toml"
    )
    if not path.exists():
        return None
    try:
        import tomllib

        with open(path, "rb") as f:
            data = tomllib.load(f)
    except Exception:
        return None
    return data if isinstance(data, dict) else {}


def _validate_ownership_schema(data: dict[str, Any]) -> list[str]:
    """Validate an ownership config for schema weakening.

    Local equivalent of ``memory_core.ownership.validate_ownership_schema``
    working on the raw parsed TOML (domains + resources). Detects:

    - Deleted default domains / resources
    - Downgraded protection levels

    Note: memory-core additionally reports non-recursive critical domains,
    but those errors match neither the "downgraded" nor "deleted" branch in
    ``_check_ownership_findings`` and are silently dropped there, so they are
    intentionally not produced here.
    """
    errors: list[str] = []

    domains = [d for d in data.get("domains", []) if isinstance(d, dict)]
    resources = [r for r in data.get("resources", []) if isinstance(r, dict)]

    current_domain_names = {str(d.get("name", "")) for d in domains}
    missing_domains = set(_DEFAULT_DOMAIN_LEVELS) - current_domain_names
    if missing_domains:
        errors.append(f"Deleted default domains: {', '.join(sorted(missing_domains))}")

    current_resource_names = {str(r.get("name", "")) for r in resources}
    missing_resources = set(_DEFAULT_RESOURCE_LEVELS) - current_resource_names
    if missing_resources:
        errors.append(f"Deleted default resources: {', '.join(sorted(missing_resources))}")

    for current in domains:
        name = str(current.get("name", ""))
        default_level = _DEFAULT_DOMAIN_LEVELS.get(name)
        if default_level is None:
            continue
        level = str(current.get("level", "standard")).lower()
        if _LEVEL_ORDER.get(level, 1) < _LEVEL_ORDER[default_level]:
            errors.append(
                f"Domain '{name}' downgraded from {default_level.upper()} to {level.upper()}"
            )

    for current in resources:
        name = str(current.get("name", ""))
        default_level = _DEFAULT_RESOURCE_LEVELS.get(name)
        if default_level is None:
            continue
        level = str(current.get("level", "standard")).lower()
        if _LEVEL_ORDER.get(level, 1) < _LEVEL_ORDER[default_level]:
            errors.append(
                f"Resource '{name}' downgraded from {default_level.upper()} to {level.upper()}"
            )

    return errors


def _config_from_ownership_raw(
    ownership_raw: dict[str, Any] | None,
) -> "_default_ownership.OwnershipConfig":
    """Build the reader-side OwnershipConfig from an already-parsed raw dict.

    RPACK-F-07 single-parse counterpart of
    ``ownership_reader.load_ownership_toml``: identical per-domain projection
    (key normalization, level lowercasing, recursive default, non-dict
    entries skipped). ``None`` (missing or unparseable ownership.toml on the
    audit side) maps to the empty config exactly like the reader's
    missing/unparseable branches, so the downstream default-domain fallback
    in ``_resolve_classifier`` sees the same input.
    """
    if ownership_raw is None or not isinstance(ownership_raw, dict):
        return _default_ownership.OwnershipConfig()

    domains: list[_default_ownership.OwnedDomain] = []
    for d in ownership_raw.get("domains", []):
        if not isinstance(d, dict):
            continue
        domains.append(
            _default_ownership.OwnedDomain(
                name=str(d.get("name", "")),
                path=str(d.get("path", "")).replace("\\", "/").strip("/"),
                level=str(d.get("level", "standard")).lower(),
                recursive=bool(d.get("recursive", True)),
                description=str(d.get("description", "")),
            )
        )

    return _default_ownership.OwnershipConfig(domains=domains)


def _resolve_classifier(
    target: Path,
    classify_owned_path: ClassifyOwnedPath | None,
    ownership_raw: dict[str, Any] | None = _PARSE_NOT_CAPTURED,
) -> ClassifyOwnedPath:
    """Resolve the effective classifier for a target project.

    Returns the injected classifier when provided; otherwise builds a
    default classifier from ``ownership_reader.classify_owned_path`` bound
    to the target's ownership configuration. When the target has no
    ownership.toml (or it is unparseable), a default-domain configuration is
    built so the classifier still recognizes standard owned paths - this
    mirrors memory-core's ``load_memory_ownership`` fallback-to-defaults.

    RPACK-F-07: ``ownership_raw`` carrying the audit side's raw parse (dict or
    None) is converted to the reader config directly, collapsing the
    audit→plan chain to a single tomllib parse; the ``_PARSE_NOT_CAPTURED``
    sentinel keeps the legacy re-parse (standalone plan entries, injected
    ``--ownership`` audits). An explicit ``classify_owned_path`` always wins.
    """
    if classify_owned_path is not None:
        return classify_owned_path

    if ownership_raw is _PARSE_NOT_CAPTURED:
        config = _default_ownership.load_ownership_toml(target)
    else:
        config = _config_from_ownership_raw(ownership_raw)
    if not config.domains:
        domain_paths = {
            "memory_docs": "memory/docs",
            "memory_kb": "memory/kb",
            "memory_system": "memory/system",
            "project_map": "memory/project-map",
            "audit": "audit",
            "review": "review",
            "memory_log": "memory/log",
        }
        domains = [
            _default_ownership.OwnedDomain(
                name=name,
                path=domain_paths[name],
                level=level,
                recursive=True,
                description=f"Default {name} ownership domain (memory-core parity)",
            )
            for name, level in _DEFAULT_DOMAIN_LEVELS.items()
        ]
        config = _default_ownership.OwnershipConfig(domains=domains)

    def _default_classifier(rel_path: str) -> _default_ownership.Owned | None:
        result = _default_ownership.classify_owned_path(rel_path, ownership=config)
        return result if isinstance(result, _default_ownership.Owned) else None

    return _default_classifier


def audit_project_layout(
    target: Path,
    severity_filter: str | None = None,
    classify_owned_path: ClassifyOwnedPath | None = None,
    ownership_path: Path | None = None,
) -> AuditResult:
    """Perform a full audit of the project layout.

    Args:
        target: Path to the project root to audit.
        severity_filter: If provided, only return findings of this severity or higher.
        classify_owned_path: Optional injected ``Callable[[str], Owned | None]``
            classifier. When None (default), ``ownership_reader.classify_owned_path``
            is used. Accepted for API symmetry with ``plan_residue_migration``;
            the audit path itself validates ownership.toml rather than
            classifying individual paths.
        ownership_path: Optional explicit ownership.toml path to audit (S1a
            ``--ownership`` CLI flag). When None (default), the derived path
            ``target / "memory" / "system" / "ownership.toml"`` is used
            (behavior unchanged).

    Returns:
        AuditResult containing all findings.
    """
    result = AuditResult(target=str(target.resolve()))

    if not target.exists():
        result.findings.append(
            Finding(
                severity="P0",
                kind="target_missing",
                path=str(target),
                message=f"Target path does not exist: {target}",
                suggested_bucket="needs_human_decision",
            )
        )
        return result

    if not target.is_dir():
        result.findings.append(
            Finding(
                severity="P0",
                kind="target_not_dir",
                path=str(target),
                message=f"Target path is not a directory: {target}",
                suggested_bucket="needs_human_decision",
            )
        )
        return result

    _scan_directory_stats(target, result)
    _check_memory_structures(target, result)
    _check_multi_generation_conflict(target, result)
    _check_root_pollution(target, result)
    _check_manifest(target, result)
    _check_agents_md(target, result)
    _check_index_md(target, result)

    # Step 2.8: New ownership-related finding kinds
    _check_ownership_findings(target, result, ownership_path=ownership_path)

    # Suppress consumption: drop findings matched by .evolution/suppress.json
    # before the severity filter so the count reflects the actionable set.
    suppressions = load_suppressions(target)
    if suppressions:
        before = len(result.findings)
        result.findings = [
            f
            for f in result.findings
            if not _finding_is_suppressed(f.severity, f.kind, f.path, suppressions)
        ]
        result.suppressed_count = before - len(result.findings)

    # Apply severity filter if requested
    if severity_filter:
        severity_order = {"P0": 0, "P1": 1, "P2": 2}
        min_level = severity_order.get(severity_filter, 0)
        result.findings = [
            f for f in result.findings if severity_order.get(f.severity, 2) <= min_level
        ]

    return result


def _check_ownership_findings(
    root: Path, result: AuditResult, ownership_path: Path | None = None
) -> None:
    """Step 2.8: Check for ownership-related findings.

    New finding kinds:
    - ownership_missing: ownership.toml does not exist
    - domain_missing: Critical domain paths missing
    - domain_weakened: Protection level weakened
    - marker_tampered: AGENTS.md markers tampered
    - index_inconsistent: Index files inconsistent
    - owned_file_unreadable: Cannot read owned file

    Args:
        root: Project root used to derive the default ownership path.
        result: AuditResult collecting findings.
        ownership_path: Explicit ownership.toml path (S1a ``--ownership``
            injection). When None, the derived path
            ``root / "memory" / "system" / "ownership.toml"`` is used and
            finding paths keep their legacy relative form (behavior
            unchanged).
    """
    # Check ownership.toml exists
    resolved_ownership_path = (
        ownership_path
        if ownership_path is not None
        else root / "memory" / "system" / "ownership.toml"
    )
    # Findings report the derived relative path by default (legacy contract);
    # an explicitly injected path is reported as given.
    finding_path = (
        str(ownership_path) if ownership_path is not None else "memory/system/ownership.toml"
    )
    if not resolved_ownership_path.exists():
        result.findings.append(
            Finding(
                severity="P1",
                kind="ownership_missing",
                path=finding_path,
                message="ownership.toml not found - ownership declaration missing",
                suggested_bucket="needs_human_decision",
            )
        )
    else:
        # Try to load and validate ownership
        try:
            data = _load_ownership_toml_raw(root, ownership_path=ownership_path)
            # RPACK-F-07: carry the derived-path parse on the result so the
            # plan side reuses it (single tomllib parse per audit→plan chain).
            # An injected --ownership path is NOT captured: the plan side must
            # keep parsing the target's own (derived) ownership.toml, so the
            # sentinel stays and the legacy re-parse applies there.
            if ownership_path is None:
                result._ownership_raw = data
            if data is not None:
                schema_errors = _validate_ownership_schema(data)
                for error in schema_errors:
                    if "downgraded" in error.lower():
                        result.findings.append(
                            Finding(
                                severity="P0",
                                kind="domain_weakened",
                                path=finding_path,
                                message=f"Ownership protection weakened: {error}",
                                suggested_bucket="needs_human_decision",
                            )
                        )
                    elif "deleted" in error.lower():
                        result.findings.append(
                            Finding(
                                severity="P0",
                                kind="domain_missing",
                                path=finding_path,
                                message=f"Ownership domain/resource deleted: {error}",
                                suggested_bucket="needs_human_decision",
                            )
                        )
        except OSError as e:
            result.findings.append(
                Finding(
                    severity="P1",
                    kind="owned_file_unreadable",
                    path=finding_path,
                    message=f"Cannot read ownership.toml: {e}",
                    suggested_bucket="needs_human_decision",
                )
            )

    # Check index consistency
    index_paths = [
        ("memory/docs/INDEX.md", root / "memory" / "docs" / "INDEX.md"),
        ("memory/kb/INDEX.md", root / "memory" / "kb" / "INDEX.md"),
        ("project-map/INDEX.md", root / "project-map" / "INDEX.md"),
    ]
    for rel_path, full_path in index_paths:
        if full_path.exists():
            try:
                content = full_path.read_text(encoding="utf-8")
                # Check for broken internal references
                refs = _MARKDOWN_LINK_RE.findall(content)
                for ref in refs:
                    if not ref.startswith("http") and not ref.startswith("#"):
                        ref_path = root / ref
                        if not ref_path.exists():
                            result.findings.append(
                                Finding(
                                    severity="P2",
                                    kind="index_inconsistent",
                                    path=rel_path,
                                    message=f"Broken reference to {ref}",
                                    suggested_bucket="needs_human_decision",
                                )
                            )
            except OSError as e:
                result.findings.append(
                    Finding(
                        severity="P1",
                        kind="owned_file_unreadable",
                        path=rel_path,
                        message=f"Cannot read index file: {e}",
                        suggested_bucket="needs_human_decision",
                    )
                )


@dataclass
class PlanAction:
    """A single action in the migration plan."""

    action: str  # adopt_existing_memory, create_missing_memory, move_root_pollution, etc.
    path: str
    severity: str
    kind: str
    message: str
    source_bucket: str
    target_bucket: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "path": self.path,
            "severity": self.severity,
            "kind": self.kind,
            "message": self.message,
            "source_bucket": self.source_bucket,
            "target_bucket": self.target_bucket,
            "metadata": self.metadata,
        }


@dataclass
class MigrationPlan:
    """Migration plan for residue cleanup with stable schema."""

    # Core schema fields
    target: str
    buckets: dict[str, list[dict[str, Any]]]  # Retained for compatibility
    actions: list[PlanAction]
    risk_level: str  # critical, high, medium, low
    requires_human_confirmation: bool
    backup_plan: dict[str, Any]
    rollback_plan: dict[str, Any]
    forbidden_overwrites: list[str]
    must_commit_together: list[list[str]]
    # Legacy field
    total_items: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "buckets": self.buckets,
            "actions": [a.to_dict() for a in self.actions],
            "risk_level": self.risk_level,
            "requires_human_confirmation": self.requires_human_confirmation,
            "backup_plan": self.backup_plan,
            "rollback_plan": self.rollback_plan,
            "forbidden_overwrites": self.forbidden_overwrites,
            "must_commit_together": self.must_commit_together,
            "summary": {
                "total_items": self.total_items,
                "action_count": len(self.actions),
                "bucket_counts": {k: len(v) for k, v in self.buckets.items()},
            },
        }


def _determine_action(finding: Finding, has_conflict: bool) -> PlanAction:
    """Determine the appropriate action for a finding.

    Maps findings to specific action types based on kind and context.
    """
    action_map: dict[str, str] = {
        "dot_memory": ACTION_ADOPT_EXISTING_MEMORY,
        "agents_md_marked": ACTION_ADOPT_EXISTING_MEMORY,
        "current_memory": ACTION_ADOPT_EXISTING_MEMORY,
        "workspace_memory": ACTION_MARK_LEGACY_READONLY,
        "workspace_project_map": ACTION_MARK_LEGACY_READONLY,
        "history_projects": ACTION_MARK_LEGACY_READONLY,
        "project_map": ACTION_ADOPT_EXISTING_MEMORY,
        "artifacts_memory_hook": ACTION_IGNORE_RUNTIME_ARTIFACT,
        "manifest_includes_runtime": ACTION_IGNORE_RUNTIME_ARTIFACT,
        "root_report": ACTION_MOVE_ROOT_POLLUTION,
        "root_audit": ACTION_MOVE_ROOT_POLLUTION,
        "root_plan": ACTION_MOVE_ROOT_POLLUTION,
        "root_docs_dir": ACTION_MOVE_ROOT_POLLUTION,
        "root_docs_symlink": ACTION_MOVE_ROOT_POLLUTION,
        "root_dump": ACTION_MOVE_ROOT_POLLUTION,
        "root_now": ACTION_MOVE_ROOT_POLLUTION,
        "root_backup": ACTION_IGNORE_RUNTIME_ARTIFACT,
        "index_md_business": ACTION_ADOPT_EXISTING_MEMORY,
        "agents_md_unmarked": ACTION_MANUAL_DECISION_REQUIRED,
        "multi_generation_conflict": ACTION_MANUAL_DECISION_REQUIRED,
        "target_missing": ACTION_MANUAL_DECISION_REQUIRED,
        "target_not_dir": ACTION_MANUAL_DECISION_REQUIRED,
        "manifest_invalid": ACTION_MANUAL_DECISION_REQUIRED,
    }

    action = action_map.get(finding.kind, ACTION_MANUAL_DECISION_REQUIRED)

    # Note: has_conflict affects risk_level and requires_human_confirmation at plan level,
    # but individual actions should keep their original type unless they ARE the conflict

    # Determine target bucket based on action
    target_bucket_map: dict[str, str | None] = {
        ACTION_ADOPT_EXISTING_MEMORY: "direct_manage",
        ACTION_MARK_LEGACY_READONLY: "legacy_readonly",
        ACTION_IGNORE_RUNTIME_ARTIFACT: "runtime_ignore",
        ACTION_MOVE_ROOT_POLLUTION: "root_pollution",
        ACTION_MANUAL_DECISION_REQUIRED: "needs_human_decision",
    }

    target_bucket = target_bucket_map.get(action)
    metadata: dict[str, Any] = {
        "has_conflict": has_conflict,
    }
    if action == ACTION_MOVE_ROOT_POLLUTION:
        metadata["destination"] = f"{ROOT_POLLUTION_DEST}/{Path(finding.path).name}"

    return PlanAction(
        action=action,
        path=finding.path,
        severity=finding.severity,
        kind=finding.kind,
        message=finding.message,
        source_bucket=finding.suggested_bucket,
        target_bucket=target_bucket,
        metadata=metadata,
    )


def _calculate_risk_level(
    findings: list[Finding],
    has_multi_generation: bool,
    has_root_vs_workspace_conflict: bool,
) -> str:
    """Calculate overall risk level for the migration plan.

    Risk levels: critical, high, medium, low
    """
    # Check for critical conditions: multi-generation conflicts or root vs workspace conflicts
    if has_multi_generation or has_root_vs_workspace_conflict:
        return "critical"

    # P0 from current memory structures (dot_memory) is not critical
    # Only count P0 from actual conflicts
    conflict_p0_count = len(
        [f for f in findings if f.severity == "P0" and f.kind == "multi_generation_conflict"]
    )
    if conflict_p0_count > 0:
        return "critical"

    # Count P1 findings
    p1_count = len([f for f in findings if f.severity == "P1"])
    if p1_count > 0:
        return "high"

    # Count P2 findings
    p2_count = len([f for f in findings if f.severity == "P2"])
    if p2_count > 0:
        return "medium"

    return "low"


def _requires_human_confirmation(
    findings: list[Finding],
    has_multi_generation: bool,
    has_root_vs_workspace_conflict: bool,
) -> bool:
    """Determine if human confirmation is required.

    Human confirmation required for:
    - Multi-generation conflicts (root vs workspace)
    - Root memory/project-map vs workspace memory/project-map conflicts
    - Any manual decision actions
    - Forbidden overwrite patterns

    NOT required for:
    - Current memory structures (.memory, memory/, project-map/)
    - History projects (legacy_readonly)
    """
    if has_multi_generation:
        return True

    if has_root_vs_workspace_conflict:
        return True

    for finding in findings:
        if finding.kind in ("multi_generation_conflict", "agents_md_unmarked"):
            return True
        # Only workspace legacy structures require confirmation, not current ones
        if finding.kind in ("workspace_memory", "workspace_project_map"):
            return True

    return False


def _generate_backup_plan(findings: list[Finding], target: Path) -> dict[str, Any]:
    """Generate backup plan for critical files.

    Returns backup instructions for files that must be preserved.
    """
    files_to_backup: list[str] = []

    for finding in findings:
        if (
            finding.kind in ("dot_memory", "legacy_memory", "project_map")
            or finding.kind in ("agents_md_marked", "agents_md_unmarked")
            or finding.kind == "index_md_business"
        ):
            files_to_backup.append(finding.path)

    return {
        "backup_root": str(target / "memory" / "system" / "backups" / "migration"),
        "files_to_backup": files_to_backup,
        "backup_strategy": "copy_before_modify",
        "timestamp_format": "iso8601",
    }


def _generate_rollback_plan(findings: list[Finding], target: Path) -> dict[str, Any]:
    """Generate rollback plan in case migration fails.

    Returns rollback instructions.
    """
    rollback_steps: list[dict[str, str]] = []

    for finding in findings:
        if finding.kind == "dot_memory":
            rollback_steps.append(
                {
                    "step": f"Restore {finding.path} from backup",
                    "command": f"cp -r $BACKUP_DIR/{finding.path} {finding.path}",
                }
            )
        elif finding.kind in (
            "root_report",
            "root_audit",
            "root_plan",
            "root_dump",
            "root_now",
            "root_docs_dir",
            "root_docs_symlink",
        ):
            destination = f"{ROOT_POLLUTION_DEST}/{Path(finding.path).name}"
            rollback_steps.append(
                {
                    "step": f"Restore {finding.path} to root",
                    "command": f"mv {destination} ./{finding.path}",
                }
            )

    return {
        "rollback_available": len(rollback_steps) > 0,
        "rollback_steps": rollback_steps,
        "rollback_trigger": "on_error_or_manual_abort",
    }


def _generate_must_commit_together(findings: list[Finding]) -> list[list[str]]:
    """Generate groups of files that must be committed together.

    Returns list of file groups that are interdependent.
    """
    groups: list[list[str]] = []

    # Check for multi-generation conflicts that need coordinated handling
    memory_structures: list[str] = []
    for finding in findings:
        if finding.kind in ("dot_memory", "legacy_memory", "workspace_memory"):
            memory_structures.append(finding.path)

    if len(memory_structures) > 1:
        groups.append(memory_structures)

    # AGENTS.md and INDEX.md should be committed together if both exist
    critical_docs: list[str] = []
    for finding in findings:
        if (
            finding.kind in ("agents_md_marked", "agents_md_unmarked")
            or finding.kind == "index_md_business"
        ):
            critical_docs.append(finding.path)

    if len(critical_docs) > 1:
        groups.append(critical_docs)

    return groups


def _check_root_vs_workspace_conflict(
    findings: list[Finding],
) -> bool:
    """Check for root memory/project-map vs workspace memory/project-map conflicts.

    Current root structures (.memory, memory/, project-map/) coexisting with
    workspace legacy structures (workspace/memory, workspace/project-map) is a conflict.
    """
    has_root_memory = any(
        f.kind in ("dot_memory", "current_memory", "project_map") for f in findings
    )
    has_workspace_memory = any(
        f.kind in ("workspace_memory", "workspace_project_map") for f in findings
    )

    return has_root_memory and has_workspace_memory


def _scan_root_pollution(
    target: Path,
    audit_result: AuditResult,
    buckets: dict[str, list[dict[str, Any]]],
    actions: list[PlanAction],
) -> None:
    """Scan root-level files/directories and populate root_pollution bucket."""
    # F-05: build the path set once instead of three loop-internal full scans.
    finding_paths = {f.path for f in audit_result.findings}
    # Suppress consumption: this scan rebuilds root-pollution actions from the
    # filesystem, so it must consult the same exemption table as the audit side
    # or suppressed findings reappear as plan actions.
    suppressions = load_suppressions(target)
    for item in target.iterdir():
        name = item.name
        if item.is_symlink() and name in ROOT_DOCUMENT_ENTRYPOINT_DIRS:
            if name not in finding_paths and not _finding_is_suppressed(
                "P1", "root_docs_symlink", name, suppressions
            ):
                buckets["root_pollution"].append(
                    {
                        "path": name,
                        "severity": "P1",
                        "kind": "root_docs_symlink",
                        "message": (
                            f"Root-level document symlink is forbidden; use memory/docs/: {name}"
                        ),
                    }
                )
                actions.append(
                    PlanAction(
                        action=ACTION_MOVE_ROOT_POLLUTION,
                        path=name,
                        severity="P1",
                        kind="root_docs_symlink",
                        message=(
                            f"Root-level document symlink is forbidden; use memory/docs/: {name}"
                        ),
                        source_bucket="root_pollution",
                        target_bucket="root_pollution",
                        metadata={"destination": f"{ROOT_POLLUTION_DEST}/{name}"},
                    )
                )
            continue
        if item.is_dir() and name in ROOT_DOCUMENT_ENTRYPOINT_DIRS:
            if name not in finding_paths and not _finding_is_suppressed(
                "P1", "root_docs_dir", name, suppressions
            ):
                buckets["root_pollution"].append(
                    {
                        "path": name,
                        "severity": "P1",
                        "kind": "root_docs_dir",
                        "message": (
                            f"Root-level document directory is forbidden; use memory/docs/: {name}"
                        ),
                    }
                )
                actions.append(
                    PlanAction(
                        action=ACTION_MOVE_ROOT_POLLUTION,
                        path=name,
                        severity="P1",
                        kind="root_docs_dir",
                        message=(
                            f"Root-level document directory is forbidden; use memory/docs/: {name}"
                        ),
                        source_bucket="root_pollution",
                        target_bucket="root_pollution",
                        metadata={"destination": f"{ROOT_POLLUTION_DEST}/{name}"},
                    )
                )
            continue
        if (
            item.is_file()
            and name.endswith(".md")
            and not _is_allowed_root_file(name)
            and name not in finding_paths
        ):
            # Check for root-level markdown files that might be business content
            buckets["needs_human_decision"].append(
                {
                    "path": name,
                    "severity": "P2",
                    "kind": "unknown_md_file",
                    "message": f"Unclassified markdown file in root: {name}",
                }
            )
            actions.append(
                PlanAction(
                    action=ACTION_MANUAL_DECISION_REQUIRED,
                    path=name,
                    severity="P2",
                    kind="unknown_md_file",
                    message=f"Unclassified markdown file in root: {name}",
                    source_bucket="needs_human_decision",
                    target_bucket="needs_human_decision",
                )
            )


def _populate_forbidden_overwrites(
    target: Path,
    classify_owned_path: ClassifyOwnedPath | None = None,
    ownership_raw: dict[str, Any] | None = _PARSE_NOT_CAPTURED,
) -> list[str]:
    """Populate forbidden_overwrites list using classify_owned_path.

    Uses the injected classifier when provided; otherwise defaults to
    ``ownership_reader.classify_owned_path`` bound to the target's
    effective ownership configuration. When ``ownership_raw`` carries the
    audit side's parse (RPACK-F-07), the default classifier is built from it
    instead of re-parsing ownership.toml.

    Returns list of owned paths that should never be overwritten.
    Falls back to LEGACY_FORBIDDEN_OVERWRITE_PATTERNS if ownership loading fails.
    """
    forbidden: list[str] = []
    try:
        classifier = _resolve_classifier(target, classify_owned_path, ownership_raw=ownership_raw)
        # Check all files in the project
        for item in target.rglob("*"):
            if item.is_file():
                try:
                    rel_path = item.relative_to(target).as_posix()
                    classification = classifier(rel_path)
                    if classification is not None:
                        forbidden.append(rel_path)
                except (ValueError, OSError):
                    pass
    except Exception:
        # Fallback to legacy patterns if ownership loading fails
        forbidden = LEGACY_FORBIDDEN_OVERWRITE_PATTERNS.copy()
    return forbidden


def plan_residue_migration(
    audit_result: AuditResult,
    target: Path,
    classify_owned_path: ClassifyOwnedPath | None = None,
) -> MigrationPlan:
    """Generate a migration plan from audit findings with stable schema.

    Args:
        audit_result: Audit findings from ``audit_project_layout``. When it
            carries the audit side's ownership.toml parse (RPACK-F-07), the
            plan side reuses it instead of re-parsing the same file.
        target: Path to the project root being analyzed.
        classify_owned_path: Optional injected ``Callable[[str], Owned | None]``
            classifier used to compute ``forbidden_overwrites``. When None
            (default), ``ownership_reader.classify_owned_path`` is used.

    This function generates a comprehensive migration plan that includes:
    - actions: Detailed actions to take
    - risk_level: Overall risk assessment (critical, high, medium, low)
    - requires_human_confirmation: Whether manual review is needed
    - backup_plan: Instructions for backing up critical files
    - rollback_plan: Instructions for rolling back if needed
    - forbidden_overwrites: List of files/patterns that must never be overwritten
    - must_commit_together: Groups of files that are interdependent

    Buckets (retained for compatibility):
        - direct_manage: Items that can be directly managed by memory-core
        - continue_active: Items that should continue to be used as-is
        - legacy_readonly: Legacy items that should be kept read-only
        - runtime_ignore: Runtime/tmp items that should be ignored
        - needs_human_decision: Items requiring manual review
        - root_pollution: Root-scattered files that need cleanup

    Actions:
        - adopt_existing_memory: Adopt existing memory structure into management
        - create_missing_memory: Create missing memory structure (placeholder)
        - move_root_pollution: Move root-scattered files to appropriate location
        - ignore_runtime_artifact: Ignore runtime/tmp artifacts
        - mark_legacy_readonly: Mark legacy items as read-only
        - manual_decision_required: Requires human review and decision
    """
    buckets: dict[str, list[dict[str, Any]]] = {
        "direct_manage": [],
        "continue_active": [],
        "legacy_readonly": [],
        "runtime_ignore": [],
        "needs_human_decision": [],
        "root_pollution": [],
    }

    # Check for conflicts
    has_multi_generation = any(f.kind == "multi_generation_conflict" for f in audit_result.findings)
    has_root_vs_workspace = _check_root_vs_workspace_conflict(audit_result.findings)

    # Generate actions from findings
    actions: list[PlanAction] = []
    for finding in audit_result.findings:
        action = _determine_action(finding, has_multi_generation)
        actions.append(action)

        # Also populate buckets for backward compatibility
        bucket = finding.suggested_bucket
        item = {
            "path": finding.path,
            "severity": finding.severity,
            "kind": finding.kind,
            "message": finding.message,
        }
        if bucket in buckets:
            buckets[bucket].append(item)
        else:
            buckets["needs_human_decision"].append(item)

    # Scan root-level pollution
    _scan_root_pollution(target, audit_result, buckets, actions)

    # Calculate risk level
    risk_level = _calculate_risk_level(
        audit_result.findings,
        has_multi_generation,
        has_root_vs_workspace,
    )

    # Determine if human confirmation is required
    requires_confirmation = _requires_human_confirmation(
        audit_result.findings,
        has_multi_generation,
        has_root_vs_workspace,
    )

    # Generate backup and rollback plans
    backup_plan = _generate_backup_plan(audit_result.findings, target)
    rollback_plan = _generate_rollback_plan(audit_result.findings, target)

    # Generate must_commit_together groups
    must_commit_together = _generate_must_commit_together(audit_result.findings)

    # Populate forbidden_overwrites using classify_owned_path.
    # RPACK-F-07: reuse the audit side's captured parse when present
    # (single tomllib parse per audit→plan chain); standalone AuditResult
    # inputs keep the legacy re-parse via the sentinel.
    forbidden_overwrites = _populate_forbidden_overwrites(
        target,
        classify_owned_path,
        ownership_raw=getattr(audit_result, "_ownership_raw", _PARSE_NOT_CAPTURED),
    )

    total_items = sum(len(v) for v in buckets.values())

    return MigrationPlan(
        target=str(target.resolve()),
        buckets=buckets,
        actions=actions,
        risk_level=risk_level,
        requires_human_confirmation=requires_confirmation,
        backup_plan=backup_plan,
        rollback_plan=rollback_plan,
        forbidden_overwrites=forbidden_overwrites
        if forbidden_overwrites
        else LEGACY_FORBIDDEN_OVERWRITE_PATTERNS.copy(),
        must_commit_together=must_commit_together,
        total_items=total_items,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit project memory layout and detect legacy/residue patterns."
    )
    target_group = parser.add_mutually_exclusive_group(required=True)
    target_group.add_argument(
        "--target",
        type=Path,
        default=None,
        help="Path to the project root to audit.",
    )
    target_group.add_argument(
        "--repo-root",
        "--repo_root",
        dest="repo_root",
        type=Path,
        default=None,
        help="Alias of --target: path to the project root to audit.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON.",
    )
    parser.add_argument(
        "--severity",
        type=str,
        choices=["P0", "P1", "P2"],
        default=None,
        help="Filter findings by severity (P0=most severe).",
    )
    parser.add_argument(
        "--ownership",
        type=Path,
        default=None,
        help=(
            "Explicit ownership.toml path to audit (default: derived "
            "<target>/memory/system/ownership.toml, behavior unchanged)."
        ),
    )
    args = parser.parse_args(argv)

    target = args.target if args.target is not None else args.repo_root

    result = audit_project_layout(
        target, severity_filter=args.severity, ownership_path=args.ownership
    )

    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        print("=" * 70)
        print("Project Memory Layout Audit Report")
        print("=" * 70)
        print(f"Target: {result.target}")
        print(f"Scanned: {result.scanned_dirs} dirs, {result.scanned_files} files")
        print("-" * 70)

        if not result.findings:
            print("No findings. Project appears clean.")
        else:
            for f in result.findings:
                print(f"[{f.severity}] {f.kind}: {f.path}")
                print(f"    Message: {f.message}")
                print(f"    Suggested bucket: {f.suggested_bucket}")
                print()

        summary = result.to_dict()["summary"]
        print("-" * 70)
        print(
            f"Summary: {summary['total']} findings "
            f"(P0: {summary['p0']}, P1: {summary['p1']}, P2: {summary['p2']})"
        )
        print("=" * 70)

    return 0


def plan_main(argv: list[str] | None = None) -> int:
    """Entry point for the residue migration plan CLI."""
    parser = argparse.ArgumentParser(
        description="Generate migration plan for memory residue cleanup."
    )
    target_group = parser.add_mutually_exclusive_group(required=True)
    target_group.add_argument(
        "--target",
        type=Path,
        default=None,
        help="Path to the project root to analyze.",
    )
    target_group.add_argument(
        "--repo-root",
        "--repo_root",
        dest="repo_root",
        type=Path,
        default=None,
        help="Alias of --target: path to the project root to analyze.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=True,
        help="Output results as JSON (default: True).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write plan to file instead of stdout.",
    )
    args = parser.parse_args(argv)

    target = args.target if args.target is not None else args.repo_root

    # First run audit
    audit_result = audit_project_layout(target)

    # Generate migration plan
    plan = plan_residue_migration(audit_result, target)

    plan_dict = plan.to_dict()

    if args.output:
        args.output.write_text(json.dumps(plan_dict, indent=2, ensure_ascii=False))
        print(f"Migration plan written to: {args.output}")
    else:
        print(json.dumps(plan_dict, indent=2, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
