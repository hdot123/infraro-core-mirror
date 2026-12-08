"""Code hygiene audit: Detect silent exception swallowing patterns.

Migrated from memory-core ``memory_core/tools/code_hygiene_audit.py`` as a
standalone module (stdlib-only, no memory_core dependencies) for the memory
rule pack. Behavior is equivalent to the original:

- AST visitor for silent exception swallowing (bare ``except:`` /
  ``except Exception:`` with trivial body)
- TODO/FIXME/HACK comment detection without issue references (tokenize-based,
  string literals excluded)
- Duplicate code block detection (same-name functions, AST dump similarity)
"""

from __future__ import annotations

import argparse
import ast
import codecs
import io
import json
import os
import re
import sys
import tokenize
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import NamedTuple

# Module-level constants for testability
EXCLUDE_DIRS = frozenset(
    {
        "__pycache__",
        ".venv",
        "node_modules",
        "dist",
        "build",
        ".pytest_cache",
        ".ruff_cache",
        ".eggs",
        ".git",
        "archive",
        # INFRA-559: artifacts/ holds gitignored mission run snapshots
        # (full working copies of past sessions). Scanning them produced
        # thousands of cross-snapshot duplicate-block false positives
        # (snapshot-vs-snapshot and snapshot-vs-live-tree pairs).
        "artifacts",
        # INFRA-1506: evidence/ holds archived pre-cutover .py copies
        # (e.g. archive-pre-cutover/src/...) kept verbatim as audit records;
        # they duplicate the live tree by design and are not a delivery surface
        # (pyproject also excludes evidence/ from ruff/deptry).
        "evidence",
        # INFRA-1508: archive-pre-cutover/ is a verbatim rollback snapshot of
        # live files (see its MANIFEST.md); scanning it pairs every archived
        # function with its live original as a duplicate block. Kept alongside
        # the INFRA-1506 "evidence" entry as defense in depth: the name is
        # skipped even when it appears outside evidence/.
        "archive-pre-cutover",
    }
)
MAX_FILE_SIZE = 1_048_576  # 1MB
SKIP_SUFFIXES = frozenset({".pyi"})
SKIP_PATTERNS = frozenset({"_pb2.py"})

RULE_ID = "SILENT_SWALLOW"
SEVERITY = "warning"
CATEGORY = "code_hygiene"
DESCRIPTION = "Silent exception swallow: except clause uses bare pass with no logging or re-raise"

# Untracked comment detection constants (absorbed from scan_tech_debt.py)
TODO_RULE_ID = "CODE_HYGIENE_UNTRACKED_TODO"
TODO_SEVERITY = "warning"
TODO_DESCRIPTION = "TODO/FIXME/HACK without issue reference"

# Regex patterns: TODO/FIXME/HACK NOT followed by (#NNN) or (GH-NNN).
# \b word boundary ensures the marker is a standalone word, preventing false
# positives on prefixes like "# TODOLIST", "# TODOS", "# TODO_LIST" (INFRA-273).
TODO_PATTERNS = [
    (re.compile(r"#\s*TODO\b(?!\s*[\(#])", re.IGNORECASE), "TODO without issue reference"),
    (re.compile(r"#\s*FIXME\b(?!\s*[\(#])", re.IGNORECASE), "FIXME without issue reference"),
    (re.compile(r"#\s*HACK\b(?!\s*[\(#])", re.IGNORECASE), "HACK without issue reference"),
]

# Duplicate detection constants (absorbed from v5_duplicate_scan.py)
DUPLICATE_RULE_ID = "CODE_HYGIENE_DUPLICATE_BLOCK"
DUPLICATE_SEVERITY = "info"
DUPLICATE_DESCRIPTION = "Duplicate code block detected"
SIMILARITY_THRESHOLD = 0.80
MIN_BODY_LINES = 10
MIN_AST_TOKENS = 50

# Declared mirror manifest (M3): self-contained distribution copies (composite
# actions running in caller repos cannot import src/) are legitimate duplicated
# blocks. The manifest lives at .evolution/mirrors.toml and carries a guard_test
# pointing at the drift guard that keeps the copies in lockstep. The exemption
# here is INSURED: it only applies while the two files are byte-identical, so a
# silent drift automatically restores duplicate detection even before the guard
# test catches up.
MIRRORS_PATH = Path(".evolution") / "mirrors.toml"


@dataclass(frozen=True)
class MirrorPair:
    """One declared mirror pair from .evolution/mirrors.toml."""

    path_a: str
    path_b: str
    guard_test: str


def load_mirrors(repo_root: Path) -> list[MirrorPair]:
    """Load declared mirror pairs from ``.evolution/mirrors.toml``.

    Fail-open on missing/malformed manifest: returns an empty list so the
    scanner falls back to full duplicate detection (a broken manifest must
    never silently widen the exemption surface).
    """
    manifest = repo_root / MIRRORS_PATH
    if not manifest.is_file():
        return []
    try:
        import tomllib
    except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
        import tomli as tomllib  # type: ignore[import-not-found,no-redef]

    try:
        with manifest.open("rb") as f:
            data = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as e:
        print(
            f"[code_hygiene_audit] Warning: failed to parse {MIRRORS_PATH}: {e}",
            file=sys.stderr,
        )
        return []

    mirrors: list[MirrorPair] = []
    for entry in data.get("mirrors", []):
        try:
            mirrors.append(
                MirrorPair(
                    path_a=str(entry["path_a"]),
                    path_b=str(entry["path_b"]),
                    guard_test=str(entry.get("guard_test", "")),
                )
            )
        except (KeyError, TypeError) as e:
            print(
                f"[code_hygiene_audit] Warning: skipping malformed mirror entry: {e}",
                file=sys.stderr,
            )
    return mirrors


def _mirror_exempt(
    file_a: str, file_b: str, repo_root: Path | None, mirrors: list[MirrorPair]
) -> bool:
    """True when (file_a, file_b) is a declared mirror pair that is still
    byte-identical on disk.

    Byte comparison is the insurance: the moment either copy drifts the
    exemption lapses and duplicate detection resumes (VAL-MIRROR-001 guard
    restore). Undeclarable states (missing repo_root, unreadable file) are
    treated as non-exempt — fail toward detection.
    """
    if not mirrors:
        return False
    if repo_root is None:
        return False
    if {file_a, file_b} not in [{m.path_a, m.path_b} for m in mirrors]:
        return False
    try:
        return (repo_root / file_a).read_bytes() == (repo_root / file_b).read_bytes()
    except OSError as e:
        print(
            f"[code_hygiene_audit] Warning: mirror byte-compare failed for "
            f"{file_a} <-> {file_b}: {e}",
            file=sys.stderr,
        )
        return False


class FuncInfo(NamedTuple):
    """Information about a function for duplicate detection."""

    file: str
    name: str
    line_no: int
    body_lines: int
    ast_tokens: int
    ast_dump: str


class SwallowVisitor(ast.NodeVisitor):
    """AST visitor to detect silent exception swallowing patterns."""

    def __init__(
        self,
        filepath: str,
        relpath: str,
        source_lines: list[str] | None = None,
    ) -> None:
        self.filepath = filepath
        self.relpath = relpath
        # Evidence is extracted from the source the caller already read (single
        # read per file per scan); None falls back to re-reading the file.
        self._source_lines = (
            source_lines if source_lines is not None else _read_source(Path(filepath)).splitlines()
        )
        self.stack: list[str] = ["<module>"]
        self.findings: list[dict[str, str]] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Enter class scope."""
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Enter function scope."""
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Enter async function scope."""
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        """Check except handler for silent swallow pattern."""
        if self._is_silent_swallow(node):
            qualname = ".".join(self.stack[1:]) if len(self.stack) > 1 else self.stack[0]
            # Use lineno for unique location (col_offset can be same for different handlers)
            location = self._build_location(qualname, node.lineno)
            evidence = self._extract_evidence(node)
            self.findings.append(
                {
                    "rule_id": RULE_ID,
                    "severity": SEVERITY,
                    "category": CATEGORY,
                    "description": DESCRIPTION,
                    "location": location,
                    "evidence": evidence,
                }
            )
        self.generic_visit(node)

    def _is_silent_swallow(self, handler: ast.ExceptHandler) -> bool:
        """Check if the except handler silently swallows exceptions.

        Only detects:
        1. Bare except: (no type) with trivial body
        2. except Exception: or except BaseException: with trivial body
        """
        body = handler.body

        # Check for bare except (no type) - only report if body is trivial
        if handler.type is None:
            return self._is_trivial_body(body)

        # Check for except Exception: or except BaseException:
        if isinstance(handler.type, ast.Name) and handler.type.id in (
            "Exception",
            "BaseException",
        ):
            return self._is_trivial_body(body)

        return False

    def _is_trivial_body(self, body: list[ast.stmt]) -> bool:
        """Check if the handler body is trivial (pass or docstring only).

        Trivial means:
        - Empty body
        - Single pass statement
        - Single string literal (docstring)
        """
        if len(body) == 0:
            return True
        if len(body) == 1:
            stmt = body[0]
            if isinstance(stmt, ast.Pass):
                return True
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
                # Pure string expression (docstring)
                return True
        return False

    def _build_location(self, qualname: str, lineno: int) -> str:
        """Build location string with length limit of 90 characters.

        Format: relative/path.py::qualname::L{lineno}
        If over 90 chars, truncate qualname from the middle.
        """
        prefix = f"{self.relpath}::"
        suffix = f"::L{lineno}"

        # Available space for qualname
        max_qualname_len = 90 - len(prefix) - len(suffix)

        if len(qualname) > max_qualname_len:
            # Truncate from middle to preserve both ends
            half = max_qualname_len // 2 - 1
            qualname = qualname[:half] + ".." + qualname[-half:]

        return f"{prefix}{qualname}{suffix}"

    def _extract_evidence(self, node: ast.ExceptHandler) -> str:
        """Extract the except clause as evidence string."""
        try:
            lines = self._source_lines

            if node.lineno <= len(lines):
                # Get the except line and the body
                start_line = node.lineno - 1
                end_line = getattr(node, "end_lineno", node.lineno + 1) - 1

                evidence_lines = lines[start_line : min(end_line, start_line + 5)]
                return "\n".join(evidence_lines).strip()
        except Exception as e:
            print(
                "[code_hygiene_audit] Warning: Failed to extract evidence "
                f"from {self.filepath}: {e}",
                file=sys.stderr,
            )

        return "except clause with silent swallow"


def _read_source(filepath: Path) -> str:
    """Read a file and decode it to source text with BOM handling.

    Single shared reader for every per-file consumer in the scan (swallow
    evidence, TODO comments, duplicate extraction) so the full-repo AST scan
    reads each file from disk once instead of 3-4 times.
    """
    raw = filepath.read_bytes()
    if raw.startswith(codecs.BOM_UTF8):
        raw = raw[len(codecs.BOM_UTF8) :]
    return raw.decode("utf-8", errors="replace")


def should_skip_file(path: Path) -> bool:
    """Check if a file should be skipped."""
    # Check file suffix
    if path.suffix in SKIP_SUFFIXES:
        return True

    # Check filename patterns
    filename = path.name
    for pattern in SKIP_PATTERNS:
        if pattern in filename:
            return True

    # Check file size
    try:
        if path.stat().st_size > MAX_FILE_SIZE:
            return True
    except OSError:
        return True

    return False


def should_skip_dir(dirpath: Path) -> bool:
    """Check if a directory should be skipped."""
    return dirpath.name in EXCLUDE_DIRS


def check_todos(
    filepath: Path,
    relpath: str,
    source_lines: list[str] | None = None,
    source: str | None = None,
) -> list[dict[str, str]]:
    """Check for TODO/FIXME/HACK comments without issue references.

    Detects TODO/FIXME/HACK markers that are NOT followed by issue
    references like (#NNN) or (GH-NNN).

    Uses tokenization to inspect only real Python comments, correctly
    ignoring string literals that contain '# TODO' style text (INFRA-272).
    Falls back to a line-by-line scan if tokenization fails (e.g. on
    files with syntax errors) so real TODOs are never silently missed.

    Args:
        filepath: Absolute path to the file
        relpath: Relative path for reporting
        source_lines: Pre-read source lines from the caller (line slicing
            only); when omitted the file is read here
        source: Raw decoded source for the tokenizer (see
            extract_functions_for_duplicate_check: re-joining splitlines
            output shifts comment line numbers after \\x0c/\\x0b/\\x85/
            U+2028/U+2029). Falls back to reading the file when omitted.

    Returns:
        List of findings in 6-field JSON schema
    """
    findings: list[dict[str, str]] = []

    try:
        if source_lines is None:
            source = _read_source(filepath)
            source_lines = source.splitlines()
        elif source is None:
            source = "\n".join(source_lines)

        # Collect (lineno, comment_text) from real COMMENT tokens only.
        # String literals containing "# TODO" are STRING tokens, not COMMENT
        # tokens, so they are correctly excluded (INFRA-272).
        comment_lines: list[tuple[int, str]] = []
        try:
            tokens = tokenize.generate_tokens(io.StringIO(source).readline)
            for tok in tokens:
                if tok.type == tokenize.COMMENT:
                    comment_lines.append((tok.start[0], tok.string))
        except Exception:
            # Fallback: tokenization failed (e.g. syntax error). Scan every
            # line to avoid missing real TODOs in un-parseable files.
            for lineno, line in enumerate(source_lines, start=1):
                hash_pos = line.find("#")
                if hash_pos >= 0:
                    comment_lines.append((lineno, line[hash_pos:]))

        for lineno, text in comment_lines:
            for pattern, label in TODO_PATTERNS:
                if pattern.match(text):
                    # Build finding in 6-field schema
                    findings.append(
                        {
                            "rule_id": TODO_RULE_ID,
                            "severity": TODO_SEVERITY,
                            "category": CATEGORY,
                            "description": label,
                            "location": f"{relpath}::L{lineno}",
                            "evidence": text.strip(),
                        }
                    )

    except OSError as e:
        print(
            f"[code_hygiene_audit] Warning: OSError reading {filepath}: {e}",
            file=sys.stderr,
        )
    except Exception as e:
        print(
            f"[code_hygiene_audit] Warning: Error checking TODOs in {filepath}: {e}",
            file=sys.stderr,
        )

    return findings


def _count_ast_tokens(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Count AST nodes (rough token proxy) in a function body."""
    return sum(1 for _ in ast.walk(func_node))


def _count_body_lines(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef, source_lines: list[str]
) -> int:
    """Count non-empty, non-comment body lines."""
    if not func_node.body:
        return 0
    start = func_node.body[0].lineno - 1
    end = func_node.end_lineno or (start + 1)
    count = 0
    for line in source_lines[start:end]:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            count += 1
    return count


def extract_functions_for_duplicate_check(
    filepath: Path,
    repo_root: Path,
    source_lines: list[str] | None = None,
    source: str | None = None,
) -> list[FuncInfo]:
    """Extract function definitions from a Python file for duplicate detection.

    Only includes functions that meet the size threshold:
    >= MIN_BODY_LINES body lines OR >= MIN_AST_TOKENS AST tokens.

    Args:
        filepath: Absolute path to the file
        repo_root: Repository root for relative path computation
        source_lines: Pre-read source lines from the caller (line slicing
            only); when omitted the file is read here
        source: Raw decoded source for the parser. Must be the un-rejoined
            original text: str.splitlines() also splits on \\x0c/\\x0b/\\x85/
            U+2028/U+2029, which the tokenizer treats as whitespace, so
            parsing re-joined lines shifts reported locations. Falls back to
            reading the file when omitted (BOM handled identically).

    Returns:
        List of FuncInfo for qualifying functions
    """
    try:
        if source_lines is None:
            source = _read_source(filepath)
            source_lines = source.splitlines()
        elif source is None:
            # Standalone caller supplying lines only: keep the historical
            # re-join behaviour rather than guessing at the original bytes.
            source = "\n".join(source_lines)
    except (OSError, UnicodeDecodeError) as e:
        print(
            f"[code_hygiene_audit] Warning: Error reading {filepath}: {e}",
            file=sys.stderr,
        )
        return []

    try:
        tree = ast.parse(source, filename=str(filepath))
    except SyntaxError:
        return []

    try:
        relpath = filepath.relative_to(repo_root).as_posix()
    except ValueError:
        relpath = filepath.name

    funcs: list[FuncInfo] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body_lines = _count_body_lines(node, source_lines)
            ast_tokens = _count_ast_tokens(node)
            if body_lines >= MIN_BODY_LINES or ast_tokens >= MIN_AST_TOKENS:
                # Key = dump of the node wrapped in a synthetic Module, byte-
                # identical to the historical parse(unparse(node)) key (whose
                # parser also produced a Module). The wrapper adds 9 matching
                # characters per side to every SequenceMatcher comparison, so
                # a bare dump shifts ratios and can flip pairs across the
                # SIMILARITY_THRESHOLD edge — the wrapped form keeps the
                # reported set unchanged.
                ast_dump_str = ast.dump(
                    ast.Module(body=[node], type_ignores=[]), annotate_fields=False
                )
                funcs.append(
                    FuncInfo(
                        file=relpath,
                        name=node.name,
                        line_no=node.lineno,
                        body_lines=body_lines,
                        ast_tokens=ast_tokens,
                        ast_dump=ast_dump_str,
                    )
                )
    return funcs


def check_duplicates(
    funcs: list[FuncInfo],
    repo_root: Path | None = None,
    mirrors: list[MirrorPair] | None = None,
) -> list[dict[str, str]]:
    """Compare functions for duplicate code blocks.

    Compares same-name function pairs using raw AST dumps
    (``SequenceMatcher.ratio() >= SIMILARITY_THRESHOLD``).

    Deduplicates pairs by canonicalized (file_a, line_a, file_b, line_b) key.

    Args:
        funcs: List of FuncInfo from all files
        repo_root: Repository root, required together with ``mirrors`` for the
            declared-mirror exemption (byte comparison is anchored to it)
        mirrors: Declared mirror pairs from ``.evolution/mirrors.toml``. Pairs
            whose files are byte-identical are exempt from DUPLICATE reporting;
            if either copy drifts, the exemption lapses and detection resumes.

    Returns:
        List of findings in 6-field JSON schema
    """
    findings: list[dict[str, str]] = []
    declared_mirrors = mirrors or []
    exempt_pairs: set[frozenset[str]] = set()
    if declared_mirrors:
        if repo_root is None:
            raise ValueError(
                "repo_root is required when mirrors are provided "
                "(mirror exemption anchors byte comparison to the repo root)"
            )
        # Whole-file exemption: a declared mirror pair that is byte-identical
        # is one logical artifact published twice, so every same-name function
        # pair between the two copies is exempt. Drift (any byte difference)
        # drops the pair and detection resumes.
        for m in declared_mirrors:
            if _mirror_exempt(m.path_a, m.path_b, repo_root, declared_mirrors):
                exempt_pairs.add(frozenset((m.path_a, m.path_b)))

    # Group by name
    by_name: dict[str, list[FuncInfo]] = {}
    for func in funcs:
        by_name.setdefault(func.name, []).append(func)

    seen_pairs: set[tuple[str, int, str, int]] = set()

    for name, group in by_name.items():
        if len(group) < 2:
            continue
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i], group[j]

                # Skip self-comparison
                if a.file == b.file and a.line_no == b.line_no:
                    continue

                # Canonicalize pair key for dedup
                pair = sorted([(a.file, a.line_no), (b.file, b.line_no)])
                pair_key = (pair[0][0], pair[0][1], pair[1][0], pair[1][1])
                if pair_key in seen_pairs:
                    continue

                # Declared mirror exemption (post-normalization, pre-similarity):
                # the two sides must form exactly one declared, byte-identical
                # mirror pair. Not recorded in seen_pairs so that if the guard
                # drifts mid-scan the pair is still eligible for reporting.
                if exempt_pairs and frozenset((a.file, b.file)) in exempt_pairs:
                    continue

                # F-02: dump-equality short-circuit + length upper-bound
                # prefilter. Both preserve the #905 wrapped key bytes exactly.
                if a.ast_dump == b.ast_dump:
                    ratio = 1.0
                elif (
                    2.0
                    * min(len(a.ast_dump), len(b.ast_dump))
                    / (len(a.ast_dump) + len(b.ast_dump))
                    < SIMILARITY_THRESHOLD
                ):
                    continue
                else:
                    ratio = SequenceMatcher(None, a.ast_dump, b.ast_dump).ratio()
                if ratio >= SIMILARITY_THRESHOLD:
                    seen_pairs.add(pair_key)
                    # NF-1（VAL-FINAL-002 终判修复）：去重键归一化。
                    # 旧形态 f"{a.file}::L{a.line_no} <-> {b.file}::L{b.line_no}"
                    # 有两个不稳定因子：行号（一侧编辑即漂移→新卡重铸，
                    # 实证 #305←#291/#333←#306）与 a/b 迭代顺序（镜像翻面→
                    # 新卡，实证 #339/#340←#336/#337）。跨文件对改发排序后
                    # 的文件对（无行号）；同文件对保留行号（同文件多同名
                    # 函数必须靠行号区分，去行号会让两条不同的对互相吞并）。
                    if a.file == b.file:
                        location = f"{a.file}::L{a.line_no} <-> {b.file}::L{b.line_no}"
                    else:
                        file_a, file_b = sorted((a.file, b.file))
                        location = f"{file_a} <-> {file_b}"
                    evidence = (
                        f"Function '{name}' has {ratio:.0%} AST similarity "
                        f"({a.body_lines} lines / {a.ast_tokens} tokens vs "
                        f"{b.body_lines} lines / {b.ast_tokens} tokens)"
                    )
                    findings.append(
                        {
                            "rule_id": DUPLICATE_RULE_ID,
                            "severity": DUPLICATE_SEVERITY,
                            "category": CATEGORY,
                            "description": DUPLICATE_DESCRIPTION,
                            "location": location,
                            "evidence": evidence,
                        }
                    )

    return findings


def audit_file(
    filepath: Path,
    repo_root: Path,
    source_lines: list[str] | None = None,
    source: str | None = None,
) -> list[dict[str, str]]:
    """Audit a single Python file for silent exception swallowing.

    Returns a list of findings. Returns empty list on error or if no findings.

    ``source_lines`` lets a scanning caller that has already read the file pass
    the decoded lines through, keeping the per-file read count at one for the
    whole scan; standalone callers omit it and the file is read here.
    ``source`` is the raw decoded text for the parser (see
    extract_functions_for_duplicate_check: re-joining splitlines output shifts
    locations after \\x0c/\\x0b/\\x85/U+2028/U+2029); when omitted standalone
    callers fall back to re-joining the lines (historical behaviour).
    """
    try:
        if source_lines is None:
            source = _read_source(filepath)
            source_lines = source.splitlines()
        elif source is None:
            source = "\n".join(source_lines)

        tree = ast.parse(source)

        # Build relative path (fallback to filename if not in repo_root)
        try:
            relpath = filepath.relative_to(repo_root).as_posix()
        except ValueError:
            relpath = filepath.name

        # Visit AST
        visitor = SwallowVisitor(str(filepath), relpath, source_lines=source_lines)
        visitor.visit(tree)

        return visitor.findings

    except SyntaxError:
        # Skip files with syntax errors
        print(
            f"[code_hygiene_audit] Warning: SyntaxError in {filepath}, skipping",
            file=sys.stderr,
        )
        return []
    except RecursionError:
        # Skip files that cause recursion
        print(
            f"[code_hygiene_audit] Warning: RecursionError in {filepath}, skipping",
            file=sys.stderr,
        )
        return []
    except OSError as e:
        # Skip files with OS errors
        print(
            f"[code_hygiene_audit] Warning: OSError in {filepath}: {e}, skipping",
            file=sys.stderr,
        )
        return []
    except Exception as e:
        # Catch-all for unexpected errors
        print(
            f"[code_hygiene_audit] Warning: Error in {filepath}: {e}, skipping",
            file=sys.stderr,
        )
        return []


def scan_directory(target: Path, repo_root: Path) -> list[dict[str, str]]:
    """Scan a directory recursively for Python files with silent exception swallowing.

    Returns a list of all findings.
    """
    all_findings: list[dict[str, str]] = []
    all_funcs: list[FuncInfo] = []

    for root, dirs, files in os.walk(target):
        root_path = Path(root)

        # Filter directories in-place to avoid descending into excluded dirs
        dirs[:] = [d for d in dirs if not should_skip_dir(Path(d))]

        for filename in files:
            if not filename.endswith(".py"):
                continue

            filepath = root_path / filename
            if not filepath.is_file():
                continue

            if should_skip_file(filepath):
                continue

            # Compute relative path for reporting
            try:
                relpath = filepath.relative_to(repo_root).as_posix()
            except ValueError:
                relpath = filepath.name

            # Single read per file per scan: the decoded source feeds the
            # swallow audit, the TODO comment scan and the duplicate extract.
            # Raw text goes to the parsers (tokenizer line model), splitlines
            # output only to evidence/line slicing (see audit_file).
            try:
                source = _read_source(filepath)
                source_lines = source.splitlines()
            except (OSError, UnicodeDecodeError, RecursionError) as e:
                print(
                    f"[code_hygiene_audit] Warning: Error reading {filepath}: {e}, skipping",
                    file=sys.stderr,
                )
                continue

            # Get silent swallow findings
            findings = audit_file(filepath, repo_root, source_lines=source_lines, source=source)
            all_findings.extend(findings)

            # Get TODO/FIXME/HACK findings
            todo_findings = check_todos(filepath, relpath, source_lines=source_lines, source=source)
            all_findings.extend(todo_findings)

            # Extract functions for duplicate detection
            funcs = extract_functions_for_duplicate_check(
                filepath, repo_root, source_lines=source_lines, source=source
            )
            all_funcs.extend(funcs)

    # Run duplicate detection across all collected functions
    duplicate_findings = check_duplicates(
        all_funcs, repo_root=repo_root, mirrors=load_mirrors(repo_root)
    )
    all_findings.extend(duplicate_findings)

    return all_findings


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for code hygiene audit.

    Returns:
        0 if no findings, 1 if findings found
    """
    parser = argparse.ArgumentParser(
        description="Audit Python code for silent exception swallowing patterns"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without side effects (default behavior)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output findings as JSON array",
    )
    parser.add_argument(
        "--repo-root",
        type=str,
        default=None,
        help="Repository root for relative path computation (default: current directory)",
    )
    parser.add_argument(
        "--target",
        type=str,
        default=None,
        help="Target directory or file to scan (default: --repo-root)",
    )
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).resolve() if args.repo_root else Path.cwd()
    target_path = Path(args.target).resolve() if args.target else repo_root

    if not target_path.exists():
        print(
            f"[code_hygiene_audit] Error: Target not found: {args.target}",
            file=sys.stderr,
        )
        return 2

    if target_path.is_file():
        # Single file mode
        if should_skip_file(target_path):
            print(
                f"[code_hygiene_audit] Error: File type excluded: {args.target}",
                file=sys.stderr,
            )
            return 2
        findings = audit_file(target_path, repo_root)
        # Also check for TODOs in single-file mode
        try:
            relpath = target_path.relative_to(repo_root).as_posix()
        except ValueError:
            relpath = target_path.name
        findings.extend(check_todos(target_path, relpath))
        # Also check for duplicates within the same file
        funcs = extract_functions_for_duplicate_check(target_path, repo_root)
        findings.extend(
            check_duplicates(funcs, repo_root=repo_root, mirrors=load_mirrors(repo_root))
        )
    else:
        # Directory mode
        findings = scan_directory(target_path, repo_root)

    # Sort findings by location for consistent output
    findings.sort(key=lambda f: f.get("location", ""))

    if args.json:
        json.dump(findings, sys.stdout, indent=2)
        print()
    else:
        # Human-readable output
        if findings:
            print(f"Found {len(findings)} silent exception swallowing patterns:")
            for finding in findings:
                print(f"  [{finding['severity'].upper()}] {finding['location']}")
                print(f"    {finding['description']}")
        else:
            print("No silent exception swallowing patterns found.")

    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
