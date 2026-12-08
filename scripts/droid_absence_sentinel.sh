#!/usr/bin/env bash
# Droid 缺席哨兵（并入 watchdog；FINAL-PLAN §2 哨兵行）
#
# 判定（纯函数 / classify 子命令可单测）：
#   - ①②（substrate + quality）已绿，且墙钟超过 ABSENCE_TTL_SECONDS 仍无
#     droid-review 实例 → 缺席 → 显式红（由 caller 贴 check / 重派）
#   - quality-gate NOT_READY → 跳过（≠质量红；可重试、不升级骂街）
#   - 存在 in_progress/queued 的 droid-review check 或 workflow run → 不误杀
#   - P8-M9：退役队列标签（merge-queue / droid-review-queue）豁免已摘除
#     ——FIFO 老管线介质退役后标签不再是「合法排队」凭证，TTL 过即显式红
#
# 时限口径：默认 ABSENCE_TTL_SECONDS=3600 = 2× watchdog cron 窗（11,41 每
# 30min）。禁止写死「30min 空头支票」——单窗不足以覆盖投递抖动。
#
# 用法：
#   droid_absence_sentinel.sh classify   # stdin: 见下方 schema → stdout JSON decision
#   droid_absence_sentinel.sh tick       # 扫 open PR（需 GH_TOKEN/REPO）
#
# classify stdin schema（每 PR 一对象，或数组）:
#   {
#     "number": 1,
#     "head_sha": "...",
#     "labels": ["area/ci"],
#     "now_epoch": 1700000000,
#     "gates_green_since_epoch": 1699990000,   # ①② 变绿时刻；缺省用 now-∞
#     "check_runs": [{"name","status","conclusion","not_ready"?}],
#     "droid_runs": [{"status":"in_progress"|"queued"|"completed",...}]
#   }
#   labels 面注（P8-M9）：队列类标签（merge-queue 等）已无任何豁免语义，
#   classify 对标签零判定消费（字段保留=取数契约不变）。

set -euo pipefail

ABSENCE_TTL_SECONDS="${ABSENCE_TTL_SECONDS:-3600}"
REPO="${REPO:-${GITHUB_REPOSITORY:-}}"
DRY_RUN="${ABSENCE_SENTINEL_DRY_RUN:-0}"
CHECK_NAME="${ABSENCE_CHECK_NAME:-droid-review}"

log() { echo "[absence-sentinel] $*" >&2; }

classify() {
  jq -c --argjson ttl "$ABSENCE_TTL_SECONDS" --arg check "$CHECK_NAME" '
    def as_arr: if type == "array" then . else [.] end;
    def names(pr): ((pr.labels // []) | map(if type == "object" then (.name // empty) else . end));
    def runs(pr): (pr.check_runs // []);
    def latest(pr; gate):
      [runs(pr)[] | select(.name == gate and .id != null)] | sort_by(.id // -1) | last;
    def gate_success(pr; gate):
      latest(pr; gate) as $r
      | $r != null and $r.status == "completed" and ($r.conclusion // "") == "success";
    def quality_not_ready(pr):
      latest(pr; "quality-gate") as $r
      | $r != null and $r.status == "completed"
        and ($r.conclusion // "") == "failure" and ($r.not_ready == true);
    def droid_instances(pr):
      [runs(pr)[] | select(.name == $check)];
    def droid_in_progress(pr):
      any(droid_instances(pr)[]; .status == "in_progress" or .status == "queued")
      or any((pr.droid_runs // [])[]; .status == "in_progress" or .status == "queued");
    def droid_absent(pr):
      (droid_instances(pr) | length) == 0;
    def age_ok(pr):
      ((pr.now_epoch // 0) - (pr.gates_green_since_epoch // 0)) >= $ttl;
    as_arr
    | map(
        if quality_not_ready(.) then
          {number, decision: "skip_not_ready", reason: "quality-gate NOT_READY (retryable, not quality-red)"}
        elif (gate_success(.; "substrate-gate-suite") | not) then
          {number, decision: "skip_gates", reason: "substrate not green"}
        elif (gate_success(.; "quality-gate") | not) then
          {number, decision: "skip_gates", reason: "quality-gate not green"}
        elif droid_in_progress(.) then
          {number, decision: "skip_in_progress", reason: "droid-review in_progress/queued (do not kill)"}
        elif (droid_absent(.) | not) then
          {number, decision: "skip_present", reason: "droid-review instance exists"}
        elif (age_ok(.) | not) then
          {number, decision: "skip_ttl", reason: ("within TTL " + ($ttl|tostring) + "s")}
        else
          {number, decision: "mark_absent", reason: "absent past TTL", head_sha, action: "explicit_red"}
        end
      )
  '
}

post_explicit_red() {
  local pr="$1" sha="$2" reason="$3"
  if [ -z "$sha" ]; then
    log "PR #$pr: no head sha; skip post"
    return 0
  fi
  if [ "$DRY_RUN" = "1" ]; then
    log "dry-run explicit red PR #$pr sha=$sha ($reason)"
    return 0
  fi
  # 贴同名 droid-review failure，ruleset 面显式非绿（缺席≠skip 假绿）
  local payload
  payload=$(jq -n \
    --arg name "$CHECK_NAME" \
    --arg sha "$sha" \
    --arg title "ABSENCE_SENTINEL: not-started" \
    --arg summary "Watchdog absence sentinel: droid-review missing after TTL=${ABSENCE_TTL_SECONDS}s. reason=$reason. NOT a quality-red escalation path for NOT_READY." \
    '{
      name: $name,
      head_sha: $sha,
      status: "completed",
      conclusion: "failure",
      output: {title: $title, summary: $summary}
    }')
  if echo "$payload" | gh api -X POST "repos/$REPO/check-runs" --input - >/dev/null; then
    log "posted explicit red on #$pr ($sha)"
  else
    log "warning: check-run post failed for #$pr"
  fi
}

tick() {
  if [ -z "$REPO" ]; then
    log "ERROR: REPO unset"
    return 1
  fi
  local now prs
  now=$(date -u +%s)
  # 探测稳韧层（刀7-A M-HEAL S1）：GET 探测专用软重试（内联函数体与
  # watchdog/handlers 副本字节一致，T-HEAL-2 逐字节锁）。瞬时错误（TLS
  # 握手超时/EOF/timeout/HTTP 5xx）3 次尝试指数退避 1s/2s/4s，
  # GH_RETRY_SLEEP 乘数旋钮供测试置 0，单探测累计重试预算 20s 硬顶；
  # 404/403 等永久错立即按原路径失败。retries-exhausted → rc 1。
  retry_gh_api_soft() {
    local attempt=1 rc
    local sleep_base="${GH_RETRY_SLEEP:-1}"
    local budget_deadline=$(( $(date +%s) + 20 ))
    while true; do
      local err_file
      err_file=$(mktemp)
      rc=0
      gh api "$@" 2>"$err_file" || rc=$?
      if [ "$rc" -eq 0 ]; then
        rm -f "$err_file"
        return 0
      fi
      if grep -Eq 'TLS handshake timeout|EOF|timeout|HTTP 5xx' "$err_file"; then
        if [ "$attempt" -ge 3 ] || [ "$(date +%s)" -ge "$budget_deadline" ]; then
          rm -f "$err_file"
          return 1
        fi
        sleep $(( sleep_base * (2 ** (attempt - 1)) ))
        attempt=$((attempt + 1))
        continue
      fi
      rm -f "$err_file"
      return 1
    done
  }
  # 裸探测包裹（F5 死因码①同指纹第四路径）：set -euo pipefail 下裸赋值失败
  # 即 tick rc=1（watchdog 裸调用无兜底）。全败 → log warning＋本轮空
  # decisions（不红不误杀）。
  # 刀7-A1（scrutiny round1 阻断①修复）：gh api 面无 --repo/--state/--limit/
  # --json 旗（真 gh 拒收 unknown flag: --repo → 零请求零重试恒降级）——
  # pr list 子命令形改 REST 路径形；字段映射 headRefOid→head.sha、
  # labels→labels[].name、updatedAt→updated_at（下游取数行同步）。
  if ! prs=$(retry_gh_api_soft "repos/$REPO/pulls?state=open&per_page=50" --jq '[.[] | {number, sha: (.head.sha // ""), labels: [(.labels // [])[] | (.name // .)], updated_at}]'); then
    log "warning: gh pr list probe exhausted (TLS/transient); degrading this round to empty decisions."
    echo "[]"
    return 0
  fi
  # HEAL-F-01（逐 PR jq 收敛）：decisions 改行累积（每 tick 一次 wrap），替代
  # 「回显全量数组→jq 追加→重赋值」逐迭代全量过 jq 重建（原 O(N) 次全量解析
  # ＋ O(N²) 字节搬运）；本轮空 decisions 语义保持（零行累积 → wrap 出 []）。
  # classify 决策树本体零改动（S3(a)/S3(c) 契约面）；decisions 行流按逐行
  # tojson 追加，wrap 用 -s 汇成单数组（输出契约不变：stdout = JSON 数组）。
  local dec_rows_file
  dec_rows_file=$(mktemp)
  while read -r row; do
    [ -z "$row" ] && continue
    local num sha row_updated_at row_labels
    {
      read -r num
      read -r sha
      read -r row_updated_at
      read -r row_labels
    } < <(printf '%s' "$row" | jq -r '.number, (.sha // empty), (.updated_at // ""), (.labels | tojson)')
    local checks since
    checks='[]'
    since=''
    if [ -n "$sha" ]; then
      # HEAL-F-01（单进程双产出）：check-runs 投影与 gates_green_since 一次 jq
      # 完成（两行输出：checks JSON / since）——替代投影＋since 两次全量解析。
      # since 行可能为空（空行）——第二个 read 对空行返回 0、流尽返回 1，
      # 以显式 || since='' 兜底（禁 set -e 误杀；下同）。
      {
        read -r checks || checks=''
        read -r since || since=''
      } < <(gh api "repos/$REPO/commits/$sha/check-runs" --paginate \
        | jq -rs '( [.[] | .check_runs // [] | if type=="array" then .[] else empty end]
                   | map(select(.id!=null) | {
                       id, name, status, conclusion, completed_at,
                       not_ready: (((.output.title//"")+"\n"+(.output.summary//"")+"\n"+(.name//""))|test("NOT_READY"))
                     }) ) as $checks
                  | ([ $checks[] | select(.name == "substrate-gate-suite" or .name == "quality-gate")
                    | select(.status == "completed") | .completed_at | select(. != null and . != "") ]
                    | if length == 2 then max else "" end) as $since
                  | ($checks | tojson), $since' 2>/dev/null) || true
      [ -n "$checks" ] || checks='[]'
    fi
    # S3(c) runs 探测失败新语义：探测失败（rc≠0，含瞬时抖动）不得折算成
    # 「无 droid run」参与判定（死因码⑧误杀路径：在飞 PR 误贴 absent 显式
    # 红）——该 PR 本轮输出 decision=skip_probe_failed、不贴红；decisions
    # JSON 增该值（tick 侧独立分类输出，classify 决策树本体零改动）。
    local droid_runs probe_failed=0
    if ! droid_runs=$(gh api "repos/$REPO/actions/runs?head_sha=$sha&per_page=20" \
      --jq '[.workflow_runs[] | select(.name=="Droid Auto Review") | {id,status,conclusion}]' 2>/dev/null); then
      probe_failed=1
      droid_runs='[]'
    fi
    if [ "$probe_failed" = "1" ]; then
      local dec
      dec=$(jq -nc --argjson number "$num" --arg head_sha "$sha" \
        '{number:$number, decision:"skip_probe_failed", reason:"runs probe failed (transient; no red, no kill)", head_sha:$head_sha}')
      printf '%s\n' "$dec" >> "$dec_rows_file"
      log "PR #$num → skip_probe_failed (runs probe failed; not red, not absent-kill)"
      continue
    fi
    # gates_green_since（S3(a) 时源修正）：优先两门（substrate-gate-suite /
    # quality-gate）check-run completed_at 较晚者——classify 消费的精确变绿
    # 时刻；任一门 completed_at 缺失或非 completed 状态时回退既有 updated_at
    # 近似（回退行为与现网一致；NOTES 标明）。since 已在上方 check-runs 单
    # jq 双产出面取齐；时戳解析沿用 GNU date -d 与 BSD date -j -f 双形态
    # 先例（下行 since_epoch）。
    if [ -z "${since:-}" ]; then
      since="$row_updated_at"
    fi
    local since_epoch
    since_epoch=$(date -u -d "$since" +%s 2>/dev/null || date -u -j -f "%Y-%m-%dT%H:%M:%SZ" "$since" +%s)
    local payload
    payload=$(jq -n \
      --argjson number "$num" \
      --arg head_sha "$sha" \
      --argjson labels "$row_labels" \
      --argjson now_epoch "$now" \
      --argjson gates_green_since_epoch "$since_epoch" \
      --argjson check_runs "$checks" \
      --argjson droid_runs "$droid_runs" \
      '{number:$number,head_sha:$head_sha,labels:$labels,now_epoch:$now_epoch,
        gates_green_since_epoch:$gates_green_since_epoch,check_runs:$check_runs,droid_runs:$droid_runs}')
    local dec decision reason
    # HEAL-F-01 后处理单进程：.[0] 展开＋decision/reason 提取一次完成（三行：
    # dec 对象行 / decision / reason），替代 .[0]＋decision＋reason 三次 jq。
    {
      read -r dec
      read -r decision
      read -r reason
    } < <(echo "$payload" | classify | jq -r '.[0] | (tojson), .decision, (.reason // "")') || {
      rm -f "$dec_rows_file"
      return 1
    }
    printf '%s\n' "$dec" >> "$dec_rows_file"
    if [ "$decision" = "mark_absent" ]; then
      post_explicit_red "$num" "$sha" "$reason"
    else
      log "PR #$num → $decision ($reason)"
    fi
  done < <(echo "$prs" | jq -c '.[]')
  if [ -s "$dec_rows_file" ]; then
    jq -s -c '.' "$dec_rows_file"
  else
    echo "[]"
  fi
  rm -f "$dec_rows_file"
}

cmd="${1:-tick}"
case "$cmd" in
  classify) classify ;;
  tick) tick ;;
  *)
    echo "usage: $0 {classify|tick}" >&2
    exit 2
    ;;
esac
