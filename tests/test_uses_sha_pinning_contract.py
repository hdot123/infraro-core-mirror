"""SHA pinning contract tests (F3).

Guard tests to ensure all remote uses references are pinned to 40-char SHA
and self-repo action references are content-equivalent to origin/main.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

# Repository root
REPO_ROOT = Path(__file__).parent.parent

# Workflow and action directories to scan
SCAN_DIRS = [
    REPO_ROOT / ".github" / "workflows",
    REPO_ROOT / ".github" / "actions",
    REPO_ROOT / "actions",
]

# Onboarding thin-caller templates distributed to consumer repos. Batch 3
# owner ruling (2026-11-16, conservative default): template pins must be
# content-equivalent to the repo frames (hard failure on drift — same release
# as the repo's own pins, strictest grading; relaxation is an explicit future
# owner decision, not a default). Consumer sovereignty over the pin begins at
# adoption (copy-then-own, template header clause); in-repo the template is a
# guarded artifact like any workflow.
TEMPLATE_DIRS = [
    REPO_ROOT / "docs" / "onboarding" / "templates",
]

# SHA pattern: owner/repo@<40-hex> or owner/repo/path@<40-hex>
SHA_PATTERN = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")

# Self-repo action directories (infra-core actions referenced by infra-core workflows)
SELF_REPO_ACTIONS = {
    "actions/auto-merge",
    "actions/branch-cleanup",
    "actions/governance-check",
    "actions/droid-review-aggregate",
}


def extract_uses_from_file(file_path: Path) -> list[tuple[str, int, str]]:
    """Extract all uses references from a YAML file.

    Returns list of (file_path, line_number, uses_value) tuples.
    """
    uses_list = []
    try:
        content = file_path.read_text(encoding="utf-8")
        lines = content.split("\n")

        for line_num, line in enumerate(lines, start=1):
            # Skip comment lines
            if line.strip().startswith("#"):
                continue

            # Match uses: <value>
            match = re.search(r"uses:\s*([^\s#]+)", line)
            if match:
                uses_value = match.group(1)
                uses_list.append((str(file_path), line_num, uses_value))
    except Exception as e:
        pytest.fail(f"Failed to parse {file_path}: {e}")

    return uses_list


def collect_all_uses() -> list[tuple[str, int, str]]:
    """Collect all uses references from workflow and action files."""
    all_uses = []

    # G-2: onboarding templates join the scan surface so their pins are no
    # longer unguarded; template-vs-live grading happens at assertion level.
    for scan_dir in [*SCAN_DIRS, *TEMPLATE_DIRS]:
        if not scan_dir.exists():
            continue

        # Scan YAML files
        for yaml_file in scan_dir.rglob("*.yml"):
            all_uses.extend(extract_uses_from_file(yaml_file))

        for yaml_file in scan_dir.rglob("*.yaml"):
            all_uses.extend(extract_uses_from_file(yaml_file))

    return all_uses


def is_local_reference(uses_value: str) -> bool:
    """Check if uses reference is local (./) or docker://."""
    return uses_value.startswith("./") or uses_value.startswith("docker://")


def is_self_repo_reference(uses_value: str) -> bool:
    """Check if uses reference points to self-repo action."""
    return uses_value.startswith("hdot123/infraro-core/")


def _is_ancestor(ancestor: str, descendant: str) -> bool | None:
    """git merge-base --is-ancestor exit status; None = indeterminate.

    forward-pin exemption (G-1): a pin that contains all of origin/main's
    history (main is an ancestor of the pin) is a forward bump — the pin is
    at or ahead of main, so the origin/main frame cannot observe drift it
    doesn't know about and is exempted; the HEAD frame remains authoritative.
    """
    try:
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, descendant],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return None
    if result.returncode == 0:
        return True
    # 1 = not an ancestor is a definitive answer; anything else (missing
    # object, bad ref) is indeterminate — must not be treated as exemption.
    return False if result.returncode == 1 else None


def _is_template_path(file_path: Path) -> bool:
    """True when the file carrying the pin lives in an onboarding template dir.

    Kept as a classifier for diagnostics; since the batch 3 owner ruling
    (2026-11-16) template pins are graded identically to live in-repo pins
    (hard failure on drift) — same release as the repo's own pins.
    """
    try:
        file_path.relative_to(REPO_ROOT / "docs" / "onboarding" / "templates")
        return True
    except ValueError:
        return False


class TestUsesShaPinning:
    """Test that all remote uses are pinned to 40-char SHA."""

    def test_all_remote_uses_pinned_to_full_sha(self):
        """All remote uses must match ^[^@\\s]+@[0-9a-f]{40}$ pattern.

        Local ./ references and docker:// are exempt.
        """
        all_uses = collect_all_uses()
        violations = []

        for file_path, line_num, uses_value in all_uses:
            # Skip local and docker references
            if is_local_reference(uses_value):
                continue

            # Check SHA pattern
            if not SHA_PATTERN.match(uses_value):
                violations.append(f"{file_path}:{line_num} uses: {uses_value}")

        assert not violations, (
            f"Found {len(violations)} uses references not pinned to 40-char SHA:\n"
            + "\n".join(violations)
        )

    def test_sha_references_have_version_comment(self):
        """Each SHA-locked uses line should have a # vTag comment for readability."""
        all_uses = collect_all_uses()
        missing_comments = []

        for file_path, line_num, uses_value in all_uses:
            # Skip local and docker references
            if is_local_reference(uses_value):
                continue

            # Check if line has version comment
            try:
                with open(file_path, encoding="utf-8") as f:
                    lines = f.readlines()
                    line = lines[line_num - 1]

                    # Check for # comment after uses value
                    # Use split("#", 1) to handle comments containing # (e.g., PR #138)
                    if "#" not in line or "v" not in line.split("#", 1)[-1]:
                        missing_comments.append(f"{file_path}:{line_num} uses: {uses_value}")
            except OSError as e:
                # 文件读取失败不静默：输出 stderr 警告保留可观测性，
                # 该检查本身为 warning 级（最终 skip），失败行不计入结果
                print(
                    f"[test_sha_references_have_version_comment] Warning: "
                    f"Failed to read {file_path}:{line_num}: {e}",
                    file=sys.stderr,
                )

        # This is a warning-level check, not a hard failure
        # We just want to encourage version comments
        if missing_comments:
            pytest.skip(f"Found {len(missing_comments)} SHA references without version tag")


class TestSelfRepoActionFreshness:
    """Test that self-repo action references are content-equivalent on dual reference frames.

    Both origin/main (cross-PR staleness) and HEAD (PR self-modification without
    pin bump) must be content-equivalent to the pinned SHA.
    """

    def get_pinned_sha(self, uses_value: str) -> str | None:
        """Extract SHA from uses value like 'owner/repo@<sha>'."""
        match = re.search(r"@([0-9a-f]{40})", uses_value)
        return match.group(1) if match else None

    def get_action_dir_from_uses(self, uses_value: str) -> str | None:
        """Extract action directory from uses value.

        E.g., 'hdot123/infraro-core/actions/auto-merge@<sha>' -> 'actions/auto-merge'
        """
        # Remove owner/repo prefix
        match = re.search(r"hdot123/infraro-core/([^@]+)@", uses_value)
        if match:
            return match.group(1).rstrip("/")
        return None

    def check_content_equivalent(self, pinned_sha: str, action_dir: str) -> tuple[bool, str]:
        """Check pinned SHA is content-equivalent on both reference frames.

        Frame origin/main: git diff <pinned_sha>..origin/main -- <action_dir> empty
        (catches cross-PR staleness — the action drifted on main after pinning).
        Frame HEAD: git diff <pinned_sha>..HEAD -- <action_dir> empty
        (catches PR self-modification of an action without bumping its pin —
        on pull_request events the checkout is refs/pull/N/merge which contains
        the PR's own changes, so HEAD sees what the PR actually ships).

        G-1 forward-pin exemption: when origin/main is an ancestor of the pin
        (git merge-base --is-ancestor origin/main <pin>), the pin carries all
        of main's history — a bump to a PR-head SHA that main doesn't know
        yet. The main frame is exempted (its non-empty diff is the PR's own
        forward change, not drift) and HEAD stays authoritative. This kills
        the false red on correct forward bumps without reopening the #702
        blind spot: a stale pin (pin older than main) never satisfies
        is-ancestor, so genuine staleness still fails on the main frame.

        G-3: a single skipped frame no longer passes invisibly — each skipped
        frame emits ::warning naming the frame; zero executed frames fail
        closed (unchanged).

        Both executed frames empty => green. Returns (is_equivalent,
        failing_frame_reason); reason is empty when equivalent.
        """
        frames = ["origin/main", "HEAD"]
        executed_frames = 0
        skipped_frames: list[str] = []

        # G-1: forward bump — pin contains all of origin/main's history.
        main_is_ancestor_of_pin = _is_ancestor("origin/main", pinned_sha)
        if main_is_ancestor_of_pin:
            frames = ["HEAD"]
        elif main_is_ancestor_of_pin is None:
            # Ancestry indeterminate (missing object/ref): do NOT grant the
            # exemption; run both frames and let actual diffs decide.
            pass

        for frame in frames:
            try:
                result = subprocess.run(
                    ["git", "diff", f"{pinned_sha}..{frame}", "--", action_dir],
                    cwd=REPO_ROOT,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                executed_frames += 1

                # Non-empty diff means drifted on this frame
                if result.returncode != 0 or result.stdout.strip():
                    return (
                        False,
                        f"drifted vs {frame}: "
                        f"git diff {pinned_sha}..{frame} -- {action_dir} "
                        f"is non-empty (returncode={result.returncode})",
                    )
            except subprocess.TimeoutExpired as e:
                skipped_frames.append(f"{frame} (timeout: {e})")
            except FileNotFoundError:
                skipped_frames.append(f"{frame} (git not available)")
            except Exception as e:
                skipped_frames.append(f"{frame} (git diff failed: {e})")

        # Fail-closed: skipping is only acceptable if at least one frame
        # was actually executed; zero executed frames must not pass silently.
        if executed_frames == 0:
            pytest.fail(
                "no reference frame executed (all of "
                f"{['origin/main', 'HEAD']} diffs skipped) — cannot verify "
                "content equivalence, failing closed"
            )

        # G-3: single-frame degradation stays green but must be visible —
        # ::warning names each skipped frame so a silently degraded guard
        # shows up in the run log instead of passing invisibly.
        if skipped_frames:
            print(
                "::warning::self-repo pin equivalence ran on a reduced frame "
                f"set (executed {executed_frames}, skipped: "
                f"{'; '.join(skipped_frames)}) — partial verification only",
                file=sys.stderr,
            )

        return True, ""

    def test_self_repo_action_refs_content_equivalent(self):
        """Self-repo action references must be content-equivalent on dual frames.

        For each workflow reference to hdot123/infraro-core/actions/<name>@<sha>,
        verify that BOTH git diff <sha>..origin/main -- actions/<name> AND
        git diff <sha>..HEAD -- actions/<name> are empty. The HEAD frame closes
        the structural blind spot where a PR modifies an action but does not
        bump its own pin: the origin/main-only check stays green on the PR
        surface and only turns red after merge to main.

        G-2 (scan surface): onboarding thin-caller templates under
        docs/onboarding/templates are scanned too. Batch 3 owner ruling
        (2026-11-16, conservative default): template pins must be
        content-equivalent to the repo frames just like live in-repo pins —
        a stale template pin is a hard failure, not a warning. The
        consumer-sovereignty clause lives in the template headers (pin
        ownership transfers on adoption); until adoption the template IS a
        repo artifact and drifts with the same guard.
        """
        all_uses = collect_all_uses()
        stale_actions = []

        for file_path, line_num, uses_value in all_uses:
            # Only check self-repo references
            if not is_self_repo_reference(uses_value):
                continue

            pinned_sha = self.get_pinned_sha(uses_value)
            if not pinned_sha:
                continue

            action_dir = self.get_action_dir_from_uses(uses_value)
            if not action_dir:
                continue

            # Check content equivalence on both frames
            is_equivalent, reason = self.check_content_equivalent(pinned_sha, action_dir)
            if not is_equivalent:
                stale_actions.append(
                    f"{file_path}:{line_num} uses: {uses_value}\n"
                    f"  action_dir: {action_dir}\n"
                    f"  pinned_sha: {pinned_sha}\n"
                    f"  reason: {reason}"
                )

        assert not stale_actions, (
            f"Found {len(stale_actions)} self-repo action references not content-equivalent:\n"
            + "\n".join(stale_actions)
        )
