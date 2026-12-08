#!/usr/bin/env bash
# recover_lead_findings.sh — lead 两段式会话 jsonl 抢救（exit 137 完成期竞态兜底）
#
# 与分片时代会话恢复器同构（run 33226955612 实证的 stdout 0 字节形态）：
# droid exec 完成审查（session jsonl 最后一行 assistant 已是完整产物 JSON）但
# 在 stdout flush 前被 SIGKILL。stdout 路报废时，本脚本从本 run 的会话产物恢复
# Pass 1（review_candidates）或 Pass 2（review_validated）——stdout 与会话两路
# 皆空才允许 fail-closed。
#
# 用法：
#   recover_lead_findings.sh <droid_cwd> <start_epoch> <pass_id> <out_file>
#     pass_id: pass1（校验 candidates 契约）| pass2（校验 validated 契约）
#   环境变量：RUN_ID（本 run id）、FACTORY_SESSIONS_DIR（默认 ~/.factory/sessions）
#
# 候选选择规则（自共享持久 runner 的串扰防护，逐条硬校验）：
#   1. mtime ≥ start_epoch（本次 droid exec 启动时刻，1 秒余量）——排除历史 run 会话
#   2. 文件含本 run 唯一 prompt 标记 droid-review-lead-marker:<RUN_ID>-<pass_id>
#      ——排除同机并行的其他 run / 其他 pass 会话
#   3. 最后一行 assistant text 中提取 ```json 块，按 pass 契约硬校验
#      （pass1: version/meta/comments/reviewSummary + 逐条 path+body；
#       pass2: version/meta/results/reviewSummary + 逐条 status）
#      ——排除被 SIGKILL 截断的半成品 JSON
#   候选按最新优先迭代（最多 5 个），全部不满足 → 非零退出（fail-closed）。
#
# bash 3.2 兼容；与 run_lead.sh / run_validator.sh 的会话路径拍平规则一致
# （cwd 中 / 替换为 -）。
set -euo pipefail

DROID_CWD="${1:-}"
START_EPOCH="${2:-}"
PASS_ID="${3:-}"
OUT_FILE="${4:-}"

if [ -z "$DROID_CWD" ] || [ -z "$START_EPOCH" ] || [ -z "$PASS_ID" ] || [ -z "$OUT_FILE" ]; then
  echo "usage: recover_lead_findings.sh <droid_cwd> <start_epoch> <pass_id> <out_file>" >&2
  exit 2
fi
case "$PASS_ID" in
  pass1|pass2) ;;
  *) echo "session recovery: pass_id must be pass1 or pass2 (got: $PASS_ID)" >&2; exit 2 ;;
esac

SESSIONS_ROOT="${FACTORY_SESSIONS_DIR:-$HOME/.factory/sessions}"
SESSION_DIR="$SESSIONS_ROOT/$(printf '%s' "$DROID_CWD" | tr '/' '-')"
MARKER="droid-review-lead-marker:${RUN_ID:-unknown}-${PASS_ID}"

if [ ! -d "$SESSION_DIR" ]; then
  echo "session recovery: sessions dir not found: $SESSION_DIR"
  exit 1
fi

# pass 契约硬校验表达式（jq -e；截断/残缺/跨 pass 串扰一律非零退出）。
# #531 形态放宽（刀1 1a 1.1②，run:41633953966 / #522 fb24f46 rebase 重提）：
# str reviewSummary 按 {"text": …} 包裹形态过对象契约，tier 承接字段与
# stdout 路对称（缺省不拒/带外值拒）；实际包裹落盘由下方落盘点执行
# （先包裹再落盘，其余字段原样不改写）。
if [ "$PASS_ID" = "pass1" ]; then
  CONTRACT_CHECK='
    (.version == 1)
    and (.meta | type == "object")
    and (.comments | type == "array")
    and (.reviewSummary
         | if type == "string" then {"text": .} else . end
         | (type == "object")
           and ((.tier == null) or (.tier == "fast_track" or .tier == "deep_review")))
    and ([.comments[] | ((.path | type == "string") and (.body | type == "string"))] | all)
  '
else
  # override-record R#12（round-11 final blocking）：pass2 恢复契约与 stdout
  # 路径 PYEOF 逐条对称——status 必须 ∈ {approved, rejected} 且 rejected 带
  # reason。旧「仅 status 是字符串」契约放行 'Approved'/'pending'/缺 reason
  # 载荷，被 adapt_validated 静默折叠 not-published，validator 批准的 finding
  # fail-open 无红旗。
  CONTRACT_CHECK='
    (.version == 1)
    and (.meta | type == "object")
    and (.results | type == "array")
    and (.reviewSummary
         | if type == "string" then {"text": .} else . end
         | (type == "object")
           and ((.tier == null) or (.tier == "fast_track" or .tier == "deep_review")))
    and ([.results[] |
          ((.status == "approved") or
           (.status == "rejected" and (.reason | type == "string")))] | all)
  '
fi

# mtime 参照文件（便携：GNU/BSD find 都支持 -newer <file>；1 秒余量防同秒误杀）
REF_FILE=$(mktemp "${TMPDIR:-/tmp}/droid-lead-recovery-ref.XXXXXX")
trap 'rm -f "$REF_FILE"' EXIT
python3 -c "import os,sys; open(sys.argv[1], 'w').close(); os.utime(sys.argv[1], (int(sys.argv[2]), int(sys.argv[2])))" \
  "$REF_FILE" "$((START_EPOCH - 1))"

CANDIDATES=()
while IFS= read -r f; do
  [ -n "$f" ] || continue
  [ -f "$f" ] || continue
  grep -F -q -- "$MARKER" "$f" 2>/dev/null || continue
  CANDIDATES+=("$f")
done < <(find "$SESSION_DIR" -name '*.jsonl' -newer "$REF_FILE" 2>/dev/null)

if [ "${#CANDIDATES[@]}" -eq 0 ]; then
  echo "session recovery: no candidate sessions (marker: $MARKER, window: >= $START_EPOCH)"
  exit 1
fi

# 最新优先（候选名为 UUID，无空格；ls -t 失败则保持 find 顺序兜底）
SORTED=""
SORTED=$(printf '%s\n' "${CANDIDATES[@]}" | xargs ls -t 2>/dev/null) || SORTED=$(printf '%s\n' "${CANDIDATES[@]}")

N=0
while IFS= read -r f; do
  [ -n "$f" ] || continue
  N=$((N + 1))
  if [ "$N" -gt 5 ]; then
    break
  fi
  # 最后一行 assistant text（两级管道容错：-R 逐行 fromjson，尾行截断不影响已完整行）
  TEXT=""
  TEXT=$(jq -R 'fromjson? // empty' "$f" 2>/dev/null \
    | jq -rs '
        map(select(.type == "message" and .message.role == "assistant"))
        | last
        | .message.content[]? | select(.type == "text") | .text // empty
      ' 2>/dev/null) || TEXT=""
  if [ -z "$TEXT" ]; then
    echo "session recovery: no assistant text in candidate: $f"
    continue
  fi
  JSON_BLOCK=""
  # shellcheck disable=SC2016  # ```json 是字面量 markdown 围栏，不需要展开
  JSON_BLOCK=$(printf '%s\n' "$TEXT" | sed -n '/```json/,/```/p' | sed '1d;$d' | sed '/^$/d') || JSON_BLOCK=""
  if [ -n "$JSON_BLOCK" ] && printf '%s\n' "$JSON_BLOCK" | jq -e "$CONTRACT_CHECK" >/dev/null 2>&1; then
    # F-05（3 次解析→2 次）：jq -e 本身即全量解析（失败必非零），jq empty 复验属重复验效，删除。
    # 先包裹再落盘（刀1 1a 1.1②）：str reviewSummary → {"text": …}，其余
    # 字段 jq '.' 规范化原样不改写；落盘件保持对象形态（与 stdout PYEOF 路
    # 对称——stdout 路在 PYEOF 内包裹，恢复路在此处包裹，落盘语义一致）。
    printf '%s\n' "$JSON_BLOCK" | jq '(if (.reviewSummary | type == "string") then .reviewSummary |= {"text": .} else . end)' > "$OUT_FILE"
    echo "::warning::droid exec stdout 为空（exit 137 完成期竞态），${PASS_ID} 产物自 session jsonl 恢复：$f"
    exit 0
  fi
  echo "session recovery: candidate rejected (truncated / contract mismatch): $f"
done <<< "$SORTED"

echo "session recovery: all candidates exhausted — no valid ${PASS_ID} payload"
exit 1
# F-05 记账面：净 −1 行已由注释折叠补足（锚行号守恒，tests 按 lines[N] 锚定）。
