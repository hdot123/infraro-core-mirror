#!/usr/bin/env bash
# Droid Review already_success provenance gate (VAL-GATE-001).
#
# Usage: check_droid_review_provenance.sh <repository> <head_sha>
#
# Answers one question: does <head_sha> carry a green `droid-review`
# check-run whose green is attributable to a real Droid Review workflow
# run on this same head? Only then may preflight short-circuit.
#
# Provenance proof (all must hold):
#   1. check-run name == "droid-review", status completed, conclusion success
#   2. details_url parses as an Actions run URL (job-suffixed form accepted —
#      GitHub check-runs carry /job/<n> tails); the run exists, is itself a
#      completed green, its path equals the Droid Review workflow path, and
#      its head_sha == probed head
#   3. no ambiguity: unverifiable greens are never greens
#
# Exit codes:
#   0 — proven green exists → caller may short-circuit (already_success)
#   1 — no green, or greens exist but none proven → keep gating
#   2 — probe uncertainty (fetch/parse failed) → keep gating (fail-closed)

set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <repository> <head_sha>" >&2
  exit 2
fi

REPOSITORY="$1"
HEAD_SHA="$2"
DR_WORKFLOW_PATH="${DR_WORKFLOW_PATH:-.github/workflows/droid-review.yml}"

if ! body="$(gh api "repos/${REPOSITORY}/commits/${HEAD_SHA}/check-runs?check_name=droid-review&per_page=100" 2>/dev/null)"; then
  echo "::warning::provenance gate: check-runs probe failed — treat as not-proven (fail-closed)" >&2
  exit 2
fi

# 同名绿候选：completed ∧ success ∧ details_url 可解析为 Actions run URL。
# /job/<n> 尾为 GitHub check-runs 生产真实形态，可选接受（run-id 结尾锚死会
# 把真绿全部排除在候选外，already_success 在生产成为死路径——实证本仓
# check-runs API 的 details_url 均带 job 尾）。裸绿（无 details_url，历史
# 铸绿器形态）无归因凭据，直接出局。
# shellcheck disable=SC2016
CANDIDATES="$(printf '%s' "$body" | jq -r '
  [.check_runs[]
    | select(.name == "droid-review")
    | select(.status == "completed")
    | select(.conclusion == "success")
    | select((.details_url // "") | test("/actions/runs/[0-9]+(/job/[0-9]+)?$"))]
  | map(.details_url)
  | .[]
' 2>/dev/null)" || {
  echo "::warning::provenance gate: check-runs payload unparseable — fail-closed" >&2
  exit 2
}

if [[ -z "${CANDIDATES}" ]]; then
  echo "provenance gate: no same-name green on ${HEAD_SHA} — keep gating"
  exit 1
fi

# 逐候选反查 run：run 自身 completed ∧ success ∧ path == Droid Review workflow
# ∧ run.head_sha == probed head。run 侧同验绿，堵 checks:write 持有者把假绿
# details_url 指向在飞/失败 run 的绕过面。反查失败只弃该候选不升级红（不把
# 瞬断当假绿报警）；全部候选不可归因 → 不短退。
PROVEN=""
while read -r url; do
  [[ -n "$url" ]] || continue
  run_id="$(printf '%s' "$url" | sed -n 's|.*/actions/runs/\([0-9][0-9]*\)\(/job/[0-9]*\)\{0,1\}$|\1|p')"
  [[ -n "$run_id" ]] || continue
  if ! run_json="$(gh api "repos/${REPOSITORY}/actions/runs/${run_id}" 2>/dev/null)"; then
    echo "::warning::provenance gate: run ${run_id} lookup failed — candidate discarded (fail-closed)" >&2
    continue
  fi
  # shellcheck disable=SC2016
  ok="$(printf '%s' "$run_json" | jq -r --arg p "$DR_WORKFLOW_PATH" --arg s "$HEAD_SHA" \
    'select(.status == "completed" and .conclusion == "success" and .path == $p and .head_sha == $s) | "yes"' 2>/dev/null || true)"
  if [[ "$ok" == "yes" ]]; then
    PROVEN="$run_id"
    # PROVEN 判定零变化：首个归因命中即锁结果（其余候选照查无消费面——
    # 出口只看 PROVEN 非空，后续候选不改变任何已见态），余下反查纯浪费面。
    break
  fi
done <<< "$CANDIDATES"

if [[ -n "${PROVEN}" ]]; then
  echo "provenance ok: droid-review green attributed to run ${PROVEN} (${DR_WORKFLOW_PATH}) on ${HEAD_SHA}"
  exit 0
fi

echo "provenance gate: same-name green(s) present but none attributable to a Droid Review workflow run on ${HEAD_SHA} — keep gating"
exit 1
