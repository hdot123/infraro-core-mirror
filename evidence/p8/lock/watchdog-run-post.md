# POST-flip watchdog run (deterministic, workflow_dispatch on main) after flip at 2026-11-07T14:14Z
# run 42383503082 | URL: https://github.com/hdot123/infraro-core/actions/runs/42383503082
# trigger: gh api -X POST .../workflows/droid-review-watchdog.yml/dispatches -f ref=main (file-declared trigger, line 111)
# schedule-event note: cron '11,41' deliveries stalled since 09:11Z (pre-flip; Branch Cleanup cron fired 14:29Z so repo scheduling is alive — GitHub-side omission, not flip-caused; gates are job-level and event-independent)
# captured 2026-11-07T14:51:01Z; run conclusion: skipped
# reading: expectation per VAL-P8-LOCK.md §3.3 — all five kill-switch-gated jobs skipped
event: workflow_dispatch
absence-sentinel | skipped
self-heal-rerun | skipped
cancel-on-ci-fail | skipped
quota-sweep | skipped
cancel-on-pr-closed | skipped
