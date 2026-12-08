# shellcheck shell=bash
# shellcheck disable=SC2034
# BEV-07 字节等两族单源（RUL-P7-B3）：pick_session_jsonl / BYOM 解析代码行。
# 语义差族（heartbeat/terminate/137/PYEOF）保持两脚本各自实现，零触碰。
# 源文件零执行：仅由 run_lead.sh / run_validator.sh source。

pick_session_jsonl() {
  SESSION_JSONL=""
  [ -d "$SESSION_JSONL_DIR" ] || return 0
  local candidate f
  candidate=""
  for f in "$SESSION_JSONL_DIR"/*.jsonl; do
    [ -f "$f" ] || continue
    if [ -z "$candidate" ] || [ "$f" -nt "$candidate" ]; then
      candidate="$f"
    fi
  done
  if [ -n "$candidate" ] && [ ! "$candidate" -ot "$DROID_EXEC_START_FILE" ]; then
    SESSION_JSONL="$candidate"
  fi
}

resolve_byom_model() {
if [ -z "${BYOM_MODEL:-}" ]; then
  BYOM_MODEL="$(python3 -c "import json,os; d=json.load(open(os.path.expanduser('~/.factory/settings.json'))); print(d['customModels'][0].get('model') or d['customModels'][0].get('id') or 'deepseek-v4.1-flash')" 2>/dev/null || true)"
fi
BYOM_MODEL="${BYOM_MODEL:-deepseek-v4.1-flash}"
}
