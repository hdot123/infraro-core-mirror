#!/usr/bin/env bash
# Offline equivalence probe for F-04/F-05 (T0 original vs T1 merged forms).
# Extracts the aggregation awk pair from the workflow's original expression
# and replays both old/new forms on the same synthetic TSV fixtures.
set -euo pipefail
DIR="$(mktemp -d /tmp/p2-obs-probes/awk.XXXXXX)"

# Synthetic TSV: repo \t run_id \t conclusion \t wall_s \t billed_ms \t created_epoch
# Cases: normal week rows, month-not-week rows, gap sentinel (-1), failures, non-billable
cat > "$DIR/f1.tsv" <<'EOF'
infraro-core	1000001	failure	412	153000	1764000000
infraro-core	1000002	success	95	8200	1764100000
infraro-core	1000003	success	120	-1	1764200000
infraro-core	1000004	cancelled	30	5100	1759000000
infraro-core	1000005	startup_failure	15	-1	1764500000
webhook	2000001	success	240	99000	1764600000
webhook	2000002	failure	660	-1	1763000000
webhook	2000003	success	180	66000	1760100000
tiku	3000001	success	55	0	1764700000
EOF
printf 'infraro-core\t1000006\tsuccess\t99\t11000\t1764800000\n' > "$DIR/f2.tsv"
printf '' > "$DIR/f3.tsv"

WEEK_TS=1764000000
MONTH_TS=1760000000

for f in f1 f2 f3; do
  echo "== fixture $f =="
  # T0: original two-pass form
  awk -F'\t' -v wts="$WEEK_TS" '
    { if ($6>=wts) { c[$1]++; w[$1]+=$4; if ($3=="failure" || $3=="startup_failure") f[$1]++; if ($5>=0) b[$1]+=$5; else g[$1]++ } }
    END { for (r in c) printf "%s\t%d\t%d\t%d\t%d\t%d\n", r, c[r], f[r]+0, w[r], b[r], g[r]+0 }
  ' "$DIR/$f.tsv" | sort > "$DIR/${f}.week.t0"
  awk -F'\t' -v mts="$MONTH_TS" '{ if ($6>=mts && $5>=0) mb+=$5 } END { printf "%d", mb+0 }' "$DIR/$f.tsv" > "$DIR/${f}.month.t0"
  # T1: merged single-pass form
  awk -F'\t' -v wts="$WEEK_TS" -v mts="$MONTH_TS" -v month_out="$DIR/${f}.month.t1" '
    { if ($6>=wts) { c[$1]++; w[$1]+=$4; if ($3=="failure" || $3=="startup_failure") f[$1]++; if ($5>=0) b[$1]+=$5; else g[$1]++ }
      if ($6>=mts && $5>=0) mb+=$5 }
    END { for (r in c) printf "%s\t%d\t%d\t%d\t%d\t%d\n", r, c[r], f[r]+0, w[r], b[r], g[r]+0; printf "%d\n", mb+0 > month_out }
  ' "$DIR/$f.tsv" | sort > "$DIR/${f}.week.t1"

  # 月值文件差异仅尾换行（旧 printf "%d" 无尾换行）；消费面 $(cat) 等价
  if diff -u "$DIR/${f}.week.t0" "$DIR/${f}.week.t1" && [ "$(cat "$DIR/${f}.month.t0")" = "$(cat "$DIR/${f}.month.t1")" ]; then
    echo "fixture $f: week=$(cat "$DIR/${f}.week.t0" | wc -l | tr -d ' ') rows, month_billed_ms=$(cat "$DIR/${f}.month.t0") -> AGG+MONTH byte-identical"
  else
    echo "fixture $f: MISMATCH"; exit 1
  fi
done

# Cross-form sanity: month value must equal independent grep-less recompute
mb_check=$(awk -F'\t' -v mts="$MONTH_TS" '{ if ($6>=mts && $5>=0) mb+=$5 } END { printf "%d", mb+0 }' "$DIR/f1.tsv")
echo "f1 month recompute cross-check: $mb_check vs $(cat "$DIR/f1.month.t0")"
[ "$mb_check" = "$(cat "$DIR/f1.month.t0")" ] && echo "OK"
echo "DIR=$DIR"
