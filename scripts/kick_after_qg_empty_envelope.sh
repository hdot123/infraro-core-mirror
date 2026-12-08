#!/usr/bin/env bash
# Resolve empty-envelope wr-QG → PR number + head SHA for kick-after-qg.
#
# Inputs (env):
#   GITHUB_REPOSITORY, QG_RUN_ID, ENVELOPE_SHA, QG_UPSTREAM_EVENT
# Optional budget knobs:
#   KICK_MAX_PRS          max open PRs to scan (default 8)
#   KICK_MAX_SHAS_PER_PR  tip + near-tip SHAs per PR (default 4)
#   KICK_MAX_API_CALLS    check-runs (+commits) budget (default 24)
#
# Stdout (on hit):  "PR_NUMBER\tHEAD_SHA"
# Exit:
#   0  hit (stdout set) OR intentional nothing-to-kick / budget degrade
#   1  hard failure (API that must not be swallowed)
#
# Nothing-to-kick / degrade always prints ::notice:: and exits 0 (勿红 kick).
#
# IMPORTANT: match_qg_on_sha / bump_api must NOT run inside $(...) command
# substitution — bump mutates API_USED and budget exit must reach this shell.
set -euo pipefail

KICK_MAX_PRS="${KICK_MAX_PRS:-8}"
KICK_MAX_SHAS_PER_PR="${KICK_MAX_SHAS_PER_PR:-4}"
KICK_MAX_API_CALLS="${KICK_MAX_API_CALLS:-24}"
API_USED=0
MATCH_SHA=""

bump_api() {
  API_USED=$((API_USED + 1))
  if [ "$API_USED" -gt "$KICK_MAX_API_CALLS" ]; then
    echo "::notice::kick-after-qg: probe budget exhausted (api=${API_USED}>${KICK_MAX_API_CALLS}) qg_run=${QG_RUN_ID} — degrade exit 0" >&2
    return 1
  fi
  return 0
}

# Sets MATCH_SHA. Returns: 0=hit, 1=miss, 2=hard fail, 3=budget degrade.
# shellcheck disable=SC2317
match_qg_on_sha() {
  local sha="$1"
  local body
  MATCH_SHA=""
  if ! bump_api; then
    return 3
  fi
  if ! body="$(gh api "repos/${GITHUB_REPOSITORY}/commits/${sha}/check-runs?check_name=quality-gate&status=completed&per_page=20")"; then
    echo "::error::kick-after-qg: check-runs fetch failed for sha=${sha} (qg_run=${QG_RUN_ID})" >&2
    return 2
  fi
  # shellcheck disable=SC2016
  MATCH_SHA="$(printf '%s' "$body" | jq -r --arg rid "$QG_RUN_ID" '
    [.check_runs[]
      | select(.conclusion == "success")
      | select((.details_url // "") | test("/actions/runs/" + $rid + "([^0-9]|$)"))]
    | .[0].head_sha // empty
  ')"
  if [ -n "${MATCH_SHA:-}" ]; then
    return 0
  fi
  return 1
}

notice_exit0() {
  echo "::notice::kick-after-qg: $1" >&2
  exit 0
}

budget_exit0() {
  # bump_api already printed the canonical notice.
  exit 0
}

# --- short-circuit: upstream cannot be a PR head ---
case "${QG_UPSTREAM_EVENT:-}" in
  push|schedule|release|create|delete|workflow_dispatch)
    notice_exit0 "nothing to kick — upstream_event=${QG_UPSTREAM_EVENT} cannot be a PR head (qg_run=${QG_RUN_ID} envelope=${ENVELOPE_SHA}); exit 0"
    ;;
esac

# Envelope suppression 仅认「ENVELOPE_SHA == 默认分支 tip」精确相等（push→CI→QG
# wr-leg 的 default-branch 形态）。禁 check-run 形态探测：PR-leg QG 的原生 job
# check（details_url …/runs/<id>/job/<n>）与 wr-POST 的同名 check-run 在 API 面
# 不可区分（2026-10-29 实证 qg_run 40796208116/#487、40796603198/#495、
# 40798811440/#496），信封=PR head 时按形态短路误判 → 应发的 kick 被静默吞掉
# → 恢复链断。fetch 失败降级进扫描（fail-closed 方向：错杀抑制断链；多余
# kick 仅伤同 tip 既有绿轮，already_success 会短退）。
if [ -n "${ENVELOPE_SHA:-}" ] && [ "$ENVELOPE_SHA" != "null" ]; then
  if ! MAIN_TIP_SHA="$(gh api "repos/${GITHUB_REPOSITORY}/branches/main" 2>/dev/null | jq -r '.commit.sha // empty' 2>/dev/null)"; then
    MAIN_TIP_SHA=""
  fi
  if [ -n "${MAIN_TIP_SHA:-}" ] && [ "$MAIN_TIP_SHA" != "null" ]; then
    if [ "$ENVELOPE_SHA" = "$MAIN_TIP_SHA" ]; then
      notice_exit0 "nothing to kick — envelope ${ENVELOPE_SHA} is the default branch tip and already carries quality-gate for qg_run=${QG_RUN_ID} (wr-leg push QG); exit 0"
    fi
  else
    echo "::warning::kick-after-qg: default branch head fetch failed; skipping envelope suppression (qg_run=${QG_RUN_ID} envelope=${ENVELOPE_SHA})" >&2
  fi
fi

if ! bump_api; then
  budget_exit0
fi
if ! OPEN_JSON="$(gh api --paginate "repos/${GITHUB_REPOSITORY}/pulls?state=open&sort=updated&direction=desc&per_page=100")"; then
  echo "::error::kick-after-qg: list open PRs failed (qg_run=${QG_RUN_ID}); cannot resolve empty envelope" >&2
  exit 1
fi

# bash 3.2 兼容（mapfile/readarray 是 bash 4+，macOS 自带 bash 无法本地测试）；
# 行为与 `mapfile -t CANDIDATES < <(...)` 等价：按行切分，无尾随空元素。
CANDIDATES=()
while IFS= read -r row; do
  CANDIDATES+=("$row")
done < <(printf '%s' "$OPEN_JSON" | jq -r '.[] | "\(.number)\t\(.head.sha)"' | head -n "$KICK_MAX_PRS")
PR_NUMBER=""
HEAD_SHA=""

for row in "${CANDIDATES[@]:-}"; do
  cand_num="${row%%$'\t'*}"
  cand_tip="${row#*$'\t'}"
  if [ -z "${cand_tip:-}" ] || [ "$cand_tip" = "$cand_num" ]; then
    continue
  fi

  # tip first; then near-tip commits (API returns oldest-first — take the TAIL).
  # Take last KICK_MAX_SHAS_PER_PR (tip usually last), tip-first dedupe — 禁
  # tail -n (MAX-1) 再 prepend tip：tip 已在尾页时会浪费一个 tip 槽位。
  SHA_LIST="$cand_tip"
  if [ "$KICK_MAX_SHAS_PER_PR" -gt 1 ]; then
    if ! bump_api; then
      budget_exit0
    fi
    if COMMITS_JSON="$(gh api --paginate "repos/${GITHUB_REPOSITORY}/pulls/${cand_num}/commits?per_page=100")"; then
      NEAR="$(printf '%s' "$COMMITS_JSON" | jq -r '.[].sha' | tail -n "$KICK_MAX_SHAS_PER_PR" || true)"
      SHA_LIST=$(printf '%s\n%s\n' "$cand_tip" "$NEAR" | awk 'NF && !seen[$0]++' | head -n "$KICK_MAX_SHAS_PER_PR")
    else
      echo "::warning::kick-after-qg: pulls/${cand_num}/commits fetch failed; probing tip only" >&2
    fi
  fi

  probed=0
  while IFS= read -r cand_sha; do
    [ -z "${cand_sha:-}" ] && continue
    probed=$((probed + 1))
    if [ "$probed" -gt "$KICK_MAX_SHAS_PER_PR" ]; then
      break
    fi
    set +e
    match_qg_on_sha "$cand_sha"
    match_rc=$?
    set -e
    if [ "$match_rc" -eq 3 ]; then
      budget_exit0
    fi
    if [ "$match_rc" -eq 2 ]; then
      exit 1
    fi
    if [ "$match_rc" -eq 0 ]; then
      PR_NUMBER="$cand_num"
      HEAD_SHA="$MATCH_SHA"
      break 2
    fi
  done <<< "$SHA_LIST"
done

if [ -z "$PR_NUMBER" ] || [ "$PR_NUMBER" = "null" ]; then
  notice_exit0 "nothing to kick — no open PR carries quality-gate for qg_run=${QG_RUN_ID} (envelope=${ENVELOPE_SHA} upstream_event=${QG_UPSTREAM_EVENT:-unknown} api=${API_USED}); exit 0"
fi

printf '%s\t%s\n' "$PR_NUMBER" "$HEAD_SHA"
exit 0
