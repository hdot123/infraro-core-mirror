# rollback path for VAL-P8-LOCK (三翻回原值)

Authorization: requires 大哥 explicit re-authorization before executing (翻值是止血裁定，恢复=重启写面).

Commands (each followed by value readback):
  gh api -X PATCH repos/hdot123/infraro-core/actions/variables/MERGE_BOARD_ENABLED -f value=enabled
  gh api -X PATCH repos/hdot123/infraro-core/actions/variables/PR_QUEUE_KILL_SWITCH -f value=disabled
  gh api -X PATCH repos/hdot123/infraro-core/actions/variables/WATCHDOG_KILL_SWITCH -f value=disabled

Readback per var:
  gh api repos/hdot123/infraro-core/actions/variables/<NAME> --jq .value

Per-var effects and risks (counter-intuitive semantics — check VAL-P8-LOCK.md §3.4/§5, do NOT trust variable names):
  MERGE_BOARD_ENABLED→enabled : merge-board:48 gate opens; no cron while page disabled_manually; activates old-board work only if page also re-enabled (H7).
  PR_QUEUE_KILL_SWITCH→disabled : pr-queue-controller:33-34 gate opens; same page-gated caveat.
  WATCHDOG_KILL_SWITCH→disabled : EFFECT IMMEDIATELY (watchdog page state=active, cron 11,41): next tick resumes quota-sweep (Linear write) and absence-sentinel (checks:write) — pre-flip baseline run 42358693716 shows exactly this shape. Highest-risk rollback item; requires explicit 大哥 go.

Post-rollback verification: next schedule watchdog run returns to baseline shape (quota-sweep/absence-sentinel success); old-three page states unaffected by vars (unless separately re-enabled).
