#!/usr/bin/env bash
# Branch cleanup: delete orphan branches with PR protection
# Usage:
#   bash scripts/branch_cleanup.sh --scheduled     # Daily sweep (24h threshold)
#   bash scripts/branch_cleanup.sh --immediate <branch-name>  # PR-close trigger (only this branch)
#
# Retirement list (INFRA-388): branches listed in
# scripts/branch_cleanup_retired.txt (same directory as this script, one
# branch name per non-comment line, editable via $BRANCH_RETIREMENT_FILE)
# are exempt from the unmerged-unique-commits protection when their work was
# superseded by an equivalent implementation on main. Retirement never
# bypasses the open-PR protection or the 24h age threshold.
set -euo pipefail

# Parse arguments
MODE=""
TARGET_BRANCH=""

if [[ $# -eq 0 ]]; then
  echo "Error: No mode specified."
  echo "Usage: $0 --scheduled | --immediate <branch-name>"
  exit 1
fi

case "$1" in
  --scheduled)
    MODE="scheduled"
    ;;
  --immediate)
    MODE="immediate"
    if [[ $# -lt 2 ]]; then
      echo "Error: --immediate mode requires a branch name argument."
      echo "Usage: $0 --immediate <branch-name>"
      exit 1
    fi
    TARGET_BRANCH="$2"
    ;;
  *)
    echo "Error: Invalid mode '$1'."
    echo "Usage: $0 --scheduled | --immediate <branch-name>"
    exit 1
    ;;
esac

# Initialize tracking arrays
DELETED_BRANCHES=()
PROTECTED_BRANCHES=()

# Retirement list (INFRA-388): resolve path relative to this script so the
# mechanism works from any working directory. Override via env for testing.
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
RETIREMENT_FILE="${BRANCH_RETIREMENT_FILE:-$SCRIPT_DIR/branch_cleanup_retired.txt}"

# is_retired <branch-name>: exit 0 when the branch is on the retirement list.
# Reads only the branch-name column (before '|'), ignoring comments/blanks.
is_retired() {
  [[ -f "$RETIREMENT_FILE" ]] || return 1
  local target="$1" entry_name
  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ -z "$line" || "$line" == \#* ]] && continue
    entry_name=$(echo "$line" | cut -d'|' -f1 | xargs)
    [[ "$entry_name" == "$target" ]] && return 0
  done < "$RETIREMENT_FILE"
  return 1
}

# Get tiered thresholds (in hours) - can be overridden via environment variables
# Validate that values are positive integers, fall back to defaults if invalid
MERGED_HOURS="${BRANCH_AGE_MERGED_HOURS:-1}"
if ! [[ "$MERGED_HOURS" =~ ^[1-9][0-9]*$ ]]; then
  echo "Warning: BRANCH_AGE_MERGED_HOURS='$MERGED_HOURS' is not a positive integer, using default (1h)"
  MERGED_HOURS=1
fi

CLOSED_HOURS="${BRANCH_AGE_CLOSED_HOURS:-4}"
if ! [[ "$CLOSED_HOURS" =~ ^[1-9][0-9]*$ ]]; then
  echo "Warning: BRANCH_AGE_CLOSED_HOURS='$CLOSED_HOURS' is not a positive integer, using default (4h)"
  CLOSED_HOURS=4
fi

ORPHAN_HOURS="${BRANCH_AGE_ORPHAN_HOURS:-24}"
if ! [[ "$ORPHAN_HOURS" =~ ^[1-9][0-9]*$ ]]; then
  echo "Warning: BRANCH_AGE_ORPHAN_HOURS='$ORPHAN_HOURS' is not a positive integer, using default (24h)"
  ORPHAN_HOURS=24
fi

# Convert hours to seconds for easier comparison
MERGED_SECONDS=$((MERGED_HOURS * 3600))
CLOSED_SECONDS=$((CLOSED_HOURS * 3600))
ORPHAN_SECONDS=$((ORPHAN_HOURS * 3600))

NOW_EPOCH=$(date +%s)

echo "=== Branch Cleanup Script ==="
echo "Mode: $MODE"
echo "Tiered thresholds: MERGED=${MERGED_HOURS}h CLOSED=${CLOSED_HOURS}h ORPHAN=${ORPHAN_HOURS}h"
echo ""

# Determine which branches to process
if [[ "$MODE" == "immediate" ]]; then
  # IMMEDIATE MODE: Process ONLY the specified branch
  echo "Immediate mode: processing only branch '$TARGET_BRANCH'"

  # Check if branch exists
  if ! git rev-parse --verify "origin/$TARGET_BRANCH" >/dev/null 2>&1; then
    echo "Branch '$TARGET_BRANCH' not found on remote. Nothing to do."
    echo "deleted_count=0"
    echo "protected_count=0"
    exit 0
  fi

  # Never delete main
  if [[ "$TARGET_BRANCH" == "main" ]]; then
    echo "ERROR: Cannot delete main branch."
    echo "deleted_count=0"
    echo "protected_count=0"
    exit 1
  fi

  BRANCHES="$TARGET_BRANCH"
else
  # SCHEDULED MODE: Process all non-main branches
  echo "Scheduled mode: processing all non-main branches"

  # Get all remote branches except main
  # Also drop GitHub's synthetic pull-request refs (pull/N/merge): they are
  # not real branches, and actions/checkout leaves them in cached clones on
  # self-hosted runners (INFRA-589: one sweep wasted ~4min of gh API calls
  # checking ~120 of them).
  # || true prevents set -e + pipefail from exiting when grep finds no matches
  BRANCHES=$(git branch -r | grep -v 'origin/main' | grep -v 'HEAD' | grep -v 'pull/' | sed 's|origin/||' | xargs) || true

  if [[ -z "$BRANCHES" ]]; then
    echo "No branches found (besides main). Nothing to clean."
    echo "deleted_count=0"
    echo "protected_count=0"
    exit 0
  fi
fi

echo "Checking branches: $BRANCHES"
echo ""

# MERGE-F-13：scheduled 清扫逐分支 gh pr list（n 支分支 n 次串行 REST）扇出
# 为并发预取（look=8；TAP 逐分支 per-branch 查询语义保留——分支→PR 集映射
# 逐字等价，且 gh 失败帧 "" 与空表 "[]" 语义分流保持：""=API 错误帧照旧
# fail-closed skip 分支）。
GH_PR_DIR=""
cleanup_pr_cache() {
  [[ -n "$GH_PR_DIR" ]] && rm -rf "$GH_PR_DIR"
  return 0
}
trap cleanup_pr_cache EXIT

fetch_all_pr_lists() {
  local look=8 count=0
  GH_PR_DIR=$(mktemp -d "${TMPDIR:-/tmp}/branch-cleanup-prs.XXXXXX")
  local idx=0
  for BRANCH in $BRANCHES; do
    (
      local out
      if out=$(gh pr list --head "$BRANCH" --state all --json "number,state" \
        ${GITHUB_REPOSITORY:+--repo "${GITHUB_REPOSITORY}"} 2>/dev/null); then
        printf '%s' "$out" > "$GH_PR_DIR/$idx"
      else
        : > "$GH_PR_DIR/$idx"
      fi
    ) &
    count=$((count + 1))
    idx=$((idx + 1))
    if (( count % look == 0 )); then wait; fi
  done
  wait
}

fetch_all_pr_lists

# Process each branch
# MERGE-F-13：本循环消费预取结果（零 gh REST 往返；索引位与分支序一致——
# fetch_all_pr_lists 同一遍 $BRANCHES 序）。索引序列驱动（空元素安全：
# set -u 下用默认展开取文件内容）。
PR_IDX=0
for BRANCH in $BRANCHES; do
  echo "--- Checking branch: $BRANCH ---"

  # Never delete main (safety check)
  if [[ "$BRANCH" == "main" ]]; then
    echo "  Skipping main branch (protected)."
    PR_IDX=$((PR_IDX + 1))
    continue
  fi

  # Fetch all PRs for this branch in one API call
  # 仓库上下文双重防线（2026-08-28）：自建 runner insteadOf 镜像重写使 gh 无法
  # 从 remote 解析 host。GITHUB_REPOSITORY env（Actions 默认注入）→ 追加 --repo。
  # （取数已并发预取；此处读预取帧。空文件=gh 失败帧，保持 API error
  # fail-closed skip 语义——与修前 2>/dev/null 失败路径逐字同语义。）
  ALL_PRS=$(cat "$GH_PR_DIR/$PR_IDX" 2>/dev/null || true)
  PR_IDX=$((PR_IDX + 1))
  if [[ ! -s "${GH_PR_DIR:-/nonexistent}/$((PR_IDX - 1))" ]]; then
    echo "  API error checking PRs for $BRANCH, skipping (fail-closed)."
    continue
  fi

  # Count PRs by state: OPEN, CLOSED (not merged), MERGED
  OPEN_PR_COUNT=$(echo "$ALL_PRS" | jq '[.[] | select(.state == "OPEN")] | length')
  MERGED_PR_COUNT=$(echo "$ALL_PRS" | jq '[.[] | select(.state == "MERGED")] | length')
  CLOSED_NOT_MERGED_COUNT=$(echo "$ALL_PRS" | jq '[.[] | select(.state == "CLOSED")] | length')

  # Skip if has open PR
  if [[ "$OPEN_PR_COUNT" != "0" ]]; then
    echo "  Has open PR ($OPEN_PR_COUNT), skipping."
    continue
  fi

  # Safety check: count commits in branch but not in main (2-dot range).
  # These are the commits that would be lost if the branch is deleted.
  UNIQUE_COUNT=$(git rev-list --count "origin/main..origin/$BRANCH" 2>/dev/null || echo "0")

  # Content-containment check (INFRA-383): after a squash merge the branch's
  # original commit SHAs never appear in main, so UNIQUE_COUNT stays > 0 forever
  # even though the content is fully merged. Detect this by merging the branch
  # into main in-memory: if the merge result tree equals main's tree, the branch
  # adds nothing and deleting it loses no content.
  CONTENT_MERGED="unknown"
  if [[ "$UNIQUE_COUNT" -gt 0 ]]; then
    MAIN_TREE=$(git rev-parse "origin/main^{tree}" 2>/dev/null || echo "")
    MERGE_TREE=$(git merge-tree --write-tree "origin/main" "origin/$BRANCH" 2>/dev/null | head -n 1 || echo "")
    if [[ -n "$MAIN_TREE" && -n "$MERGE_TREE" && "$MAIN_TREE" == "$MERGE_TREE" ]]; then
      CONTENT_MERGED="yes"
      echo "  Content fully contained in main (squash-merge equivalent), no code would be lost."
    else
      CONTENT_MERGED="no"
    fi
  fi

  # Protect branches with unmerged unique commits from CLOSED (not merged) PRs
  # or MERGED PRs whose content was reverted from main.
  # These branches contain code that would be lost if deleted.
  # Guard expanded (orchestrator 2026-08-20裁决): MERGED branches also go through
  # content-equivalence check. After a squash-merge + revert, main no longer has
  # the content, so deleting the branch = data loss.
  # Exception (INFRA-383): if the content check proves the branch tree adds
  # nothing to main (squash-merged elsewhere), it is NOT protected.
  # Exception (INFRA-388): branches on the checked-in retirement list are NOT
  # protected — their work was superseded by an equivalent implementation on
  # main and a PR review approved the deletion (retirement list merge).
  if [[ "$UNIQUE_COUNT" -gt 0 ]] && [[ "$CLOSED_NOT_MERGED_COUNT" -gt 0 || "$MERGED_PR_COUNT" -gt 0 ]] && [[ "$CONTENT_MERGED" != "yes" ]]; then
    if is_retired "$BRANCH"; then
      echo "  Retired (INFRA-388): work superseded per $RETIREMENT_FILE, protection waived."
    else
      echo "  ⚠️  PROTECTED: branch has $UNIQUE_COUNT unique commit(s) and $((CLOSED_NOT_MERGED_COUNT + MERGED_PR_COUNT)) CLOSED/MERGED PR(s) — would lose unique code."
      PROTECTED_BRANCHES+=("$BRANCH ($UNIQUE_COUNT unique commits)")
      continue
    fi
  fi

  # Get last commit date for this branch as epoch seconds
  if ! LAST_COMMIT_EPOCH=$(git log -1 --format='%ct' "origin/$BRANCH" 2>/dev/null); then
    echo "  Could not get last commit date, skipping."
    continue
  fi

  if [[ -z "$LAST_COMMIT_EPOCH" ]]; then
    echo "  Could not get last commit date, skipping."
    continue
  fi

  LAST_COMMIT_DATE=$(date -u -d "@$LAST_COMMIT_EPOCH" '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || date -u -r "$LAST_COMMIT_EPOCH" '+%Y-%m-%dT%H:%M:%SZ')

  # Determine if branch should be deleted
  SHOULD_DELETE=false

  if [[ "$MODE" == "immediate" ]]; then
    # IMMEDIATE MODE: No age check, delete if no open PR
    echo "  Immediate mode: orphan branch with no open PR, deleting."
    SHOULD_DELETE=true
  else
    # SCHEDULED MODE: Determine tier based on PR state
    TIER_SECONDS=""
    TIER_NAME=""
    
    if [[ "$MERGED_PR_COUNT" -gt 0 ]]; then
      TIER_SECONDS="$MERGED_SECONDS"
      TIER_NAME="MERGED (${MERGED_HOURS}h)"
    elif [[ "$CLOSED_NOT_MERGED_COUNT" -gt 0 ]]; then
      TIER_SECONDS="$CLOSED_SECONDS"
      TIER_NAME="CLOSED (${CLOSED_HOURS}h)"
    else
      TIER_SECONDS="$ORPHAN_SECONDS"
      TIER_NAME="ORPHAN (${ORPHAN_HOURS}h)"
    fi
    
    TIER_CUTOFF=$((NOW_EPOCH - TIER_SECONDS))
    
    if [[ "$LAST_COMMIT_EPOCH" -lt "$TIER_CUTOFF" ]]; then
      echo "  No open PR, tier=$TIER_NAME, last commit ($LAST_COMMIT_DATE) is older than threshold."
      SHOULD_DELETE=true
    else
      echo "  Last commit ($LAST_COMMIT_DATE) is within $TIER_NAME threshold, skipping."
    fi
  fi

  # Delete branch if eligible
  if [[ "$SHOULD_DELETE" == "true" ]]; then
    echo "  Deleting branch: $BRANCH"

    # Delete remote branch
    if git push origin --delete "$BRANCH" 2>/dev/null; then
      echo "  Branch deleted successfully."
      DELETED_BRANCHES+=("$BRANCH")
    else
      echo "  Failed to delete branch (may already be deleted)."
    fi
  fi

  echo ""
done

# Output results
DELETED_COUNT=${#DELETED_BRANCHES[@]}
PROTECTED_COUNT=${#PROTECTED_BRANCHES[@]}

echo "deleted_count=$DELETED_COUNT"
echo "protected_count=$PROTECTED_COUNT"

if [[ "$DELETED_COUNT" -gt 0 ]]; then
  echo ""
  echo "Deleted $DELETED_COUNT branch(es):"
  printf '%s\n' "${DELETED_BRANCHES[@]}"
fi

if [[ "$PROTECTED_COUNT" -gt 0 ]]; then
  echo ""
  echo "Protected $PROTECTED_COUNT branch(es) with unmerged unique commits:"
  printf '%s\n' "${PROTECTED_BRANCHES[@]}"
fi

if [[ "$DELETED_COUNT" -eq 0 ]] && [[ "$PROTECTED_COUNT" -eq 0 ]]; then
  echo ""
  echo "No orphan branches to delete."
fi
