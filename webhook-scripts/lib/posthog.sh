#!/usr/bin/env bash
# lib/posthog.sh — Unified PostHog event reporting for webhook scripts
# Source this file instead of defining send_posthog_event inline.
#
# Required caller setup (before sourcing or before first call):
#   POSTHOG_EVENT_NAME   — PostHog event name (e.g. "ci_webhook_failure")
#   POSTHOG_DISTINCT_ID  — distinct_id convention (e.g. "ci-webhook")
#
# Optional:
#   POSTHOG_DRY_RUN=1    — Print event JSON to stdout, do NOT send
#   POSTHOG_API_KEY      — API key from environment (skip if empty/unset)
#   PYTHON_BIN            — python3 binary path (auto-detected)
#   LOG_FILE              — Log output destination (default: ~/.factory/webhook/logs/posthog-fallback.log)
#
# Usage:
#   send_posthog_event <error_type> <identifier> <stage> <detail>
#
# JSON is constructed via python3 to prevent shell injection.
# shellcheck disable=SC2034,SC2154

# Guard against double-sourcing
if [[ -n "${_POSTHOG_SH_LOADED:-}" ]]; then
    # shellcheck disable=SC2317
    return 0 2>/dev/null || true
fi
_POSTHOG_SH_LOADED=1

# Dynamic Python binary detection (macOS: /opt/homebrew/bin/python3, Linux: python3)
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 2>/dev/null || echo /opt/homebrew/bin/python3)}"

# VAL-INJ-011: Resolve PostHog receipt log destination with deterministic fallback
# Ensures parent directory exists (idempotent mkdir). Replaces the old ${LOG_FILE:-/dev/null}
# default that silently dropped events when callers didn't set LOG_FILE.
_posthog_resolve_log() {
    local dest="${LOG_FILE:-${HOME}/.factory/webhook/logs/posthog-fallback.log}"
    mkdir -p "$(dirname "$dest")" 2>/dev/null || true
    printf '%s' "$dest"
}

send_posthog_event() {
    local event_type="${1:-}"
    local identifier="${2:-}"
    local stage="${3:-}"
    local detail="${4:-}"

    # POSTHOG_DRY_RUN=1: print only, do not send (test isolation guard)
    if [[ "${POSTHOG_DRY_RUN:-0}" == "1" ]]; then
        echo "[POSTHOG_DRY_RUN] event=${POSTHOG_EVENT_NAME:-unset} distinct_id=${POSTHOG_DISTINCT_ID:-unset} error_type=$event_type identifier=$identifier stage=$stage detail=$detail"
        return 0
    fi

    # M4: PostHog key from environment; skip if not set
    if [[ -z "${POSTHOG_API_KEY:-}" ]]; then
        echo "[POSTHOG] Skipping event (no POSTHOG_API_KEY): ${event_type:-unknown}" >&2
        return 0
    fi

    # Validate required caller configuration
    if [[ -z "${POSTHOG_EVENT_NAME:-}" ]]; then
        echo "[POSTHOG] ERROR: POSTHOG_EVENT_NAME not set by caller, skipping event" >&2
        return 0
    fi
    if [[ -z "${POSTHOG_DISTINCT_ID:-}" ]]; then
        echo "[POSTHOG] ERROR: POSTHOG_DISTINCT_ID not set by caller, skipping event" >&2
        return 0
    fi

    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    # HOOK-F-20：单进程发送——payload 组装与 HTTP POST 同一 python 进程完成
    # （原形态=python 组 payload＋curl POST 两个外部进程/事件）。进程数 2→1，
    # 事件面（endpoint/batch 语义/超时/回写日志/失败 rc 语义）照旧。
    "${PYTHON_BIN}" -c "
import json, sys, urllib.request

api_key = sys.argv[1]
event_name = sys.argv[2]
error_type = sys.argv[3]
identifier = sys.argv[4]
stage = sys.argv[5]
detail = sys.argv[6]
distinct_id = sys.argv[7]
timestamp = sys.argv[8]
log_dest = sys.argv[9]

payload = json.dumps({
    'api_key': api_key,
    'batch': [{
        'event': event_name,
        'properties': {
            'error_type': error_type,
            'identifier': identifier,
            'stage': stage,
            'detail': detail,
            'distinct_id': distinct_id
        },
        'timestamp': timestamp
    }]
})
req = urllib.request.Request(
    'https://us.posthog.com/batch/',
    data=payload.encode(),
    headers={'Content-Type': 'application/json'},
    method='POST'
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode()
    with open(log_dest, 'a') as f:
        f.write(body)
except Exception:
    pass
" "$POSTHOG_API_KEY" "$POSTHOG_EVENT_NAME" "$event_type" "$identifier" "$stage" "$detail" "$POSTHOG_DISTINCT_ID" "$timestamp" "$(_posthog_resolve_log)" || true
}

# Variant: send_posthog_event_named — per-call event name override
# Usage: send_posthog_event_named <event_name> <error_type> <identifier> <stage> <detail>
# Use when a script sends multiple events with different PostHog event names
# (e.g., local_branch_cleanup.sh sends local_branch_cherry_failed, local_branch_orphan_content, etc.)
send_posthog_event_named() {
    local event_name="${1:-}"
    shift
    local saved_event_name="${POSTHOG_EVENT_NAME:-}"
    POSTHOG_EVENT_NAME="$event_name"
    send_posthog_event "$@"
    POSTHOG_EVENT_NAME="$saved_event_name"
}

# Variant: send_posthog_event_kv — accepts arbitrary key=value pairs as properties
# Usage: send_posthog_event_kv <event_type> key1=val1 key2=val2 ...
# Values must be valid JSON fragments (strings need quotes, numbers don't).
# Use this when properties are dynamic/variable rather than the standard 4 fields.
send_posthog_event_kv() {
    local event_type="${1:-}"
    shift
    # Remaining args are key=value pairs

    # POSTHOG_DRY_RUN=1: print only, do not send
    if [[ "${POSTHOG_DRY_RUN:-0}" == "1" ]]; then
        echo "[POSTHOG_DRY_RUN] event=${POSTHOG_EVENT_NAME:-unset} distinct_id=${POSTHOG_DISTINCT_ID:-unset} error_type=$event_type props=$*"
        return 0
    fi

    # M4: PostHog key from environment; skip if not set
    if [[ -z "${POSTHOG_API_KEY:-}" ]]; then
        echo "[POSTHOG] Skipping event (no POSTHOG_API_KEY): ${event_type:-unknown}" >&2
        return 0
    fi

    # Validate required caller configuration
    if [[ -z "${POSTHOG_EVENT_NAME:-}" ]]; then
        echo "[POSTHOG] ERROR: POSTHOG_EVENT_NAME not set by caller, skipping event" >&2
        return 0
    fi
    if [[ -z "${POSTHOG_DISTINCT_ID:-}" ]]; then
        echo "[POSTHOG] ERROR: POSTHOG_DISTINCT_ID not set by caller, skipping event" >&2
        return 0
    fi

    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    # Build properties JSON from key=value pairs via python3 (safe construction)
    # HOOK-F-20：send_posthog_event_kv 同口径单进程发送（组装＋POST 同一 python）。
    "${PYTHON_BIN}" -c "
import json, sys, urllib.request

event_type = sys.argv[1]
event_name = sys.argv[2]
distinct_id = sys.argv[3]
api_key = sys.argv[4]
timestamp = sys.argv[5]
log_dest = sys.argv[6]
# Remaining args are key=value pairs
props = {}
for arg in sys.argv[7:]:
    if '=' in arg:
        k, v = arg.split('=', 1)
        # Try to parse as JSON (handles numbers, booleans, quoted strings)
        try:
            props[k] = json.loads(v)
        except (json.JSONDecodeError, ValueError):
            props[k] = v
payload = json.dumps({
    'api_key': api_key,
    'batch': [{
        'event': event_name,
        'properties': dict(props, distinct_id=distinct_id),
        'timestamp': timestamp,
        'error_type': event_type
    }]
})
req = urllib.request.Request(
    'https://us.posthog.com/batch/',
    data=payload.encode(),
    headers={'Content-Type': 'application/json'},
    method='POST'
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode()
    with open(log_dest, 'a') as f:
        f.write(body)
except Exception:
    pass
" "$event_type" "$POSTHOG_EVENT_NAME" "$POSTHOG_DISTINCT_ID" "$POSTHOG_API_KEY" "$timestamp" "$(_posthog_resolve_log)" "$@" || true
}
