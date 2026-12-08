#!/usr/bin/env bash
# prepare_lead.sh — 班长制两段式审查备料（lead-engine-scripts）
#
# 职责（architecture.md §2.1 prepare 步）：
# 1. head-src 单 clone 内的 merge-base 全量 diff 生成与预算感知装填下沉
#    pack_lead_diff.py（T2 切口 1a：L0 噪音剔除 / L1 符号速查表 / L2 -W 内联
#    或 -U5+折叠提示 / 水位线熔断 / L3 全量脱敏；BASE/HEAD SHA 由 workflow
#    注入，merge-base 显式注入纪律不变）；本脚本保持编排者身份
# 2. PR 标题/正文 + 已有评论 JSON 采集（gh api，失败 fail-closed——无描述
#    静默审会让班长缺上下文，宁红勿盲）
# 3. 脱敏复用：PR 描述/评论经 redact_secrets.sh（diff 面的脱敏在 helper 内
#    完成——含符号表/折叠提示行的全链路）；debug artifact 只准携带脱敏内容
# 4. 大 diff 护栏：LEAD_DIFF_MAX_BYTES（默认 2MB）由 helper 执行水位线熔断，
#    产物恒 ≤ 上限；超限截断/大函数折叠落 lead-diff-truncated.marker（v2 字
#    段面，向后兼容既有 4 字段）
#
# GITHUB_TOKEN 硬护栏（本地冒烟/桩环境）：token 缺失 → 跳过 PR 描述与评论
# 采集，仅产出 diff 后短路退出 0（非错误路径；CI 有 token 时描述/评论缺失
# 必须显式失败，不得静默盲审）。
#
# 输出（写入 GITHUB_WORKSPACE，run_lead.sh / run_validator.sh 消费）：
#   lead-full.diff          — merge-base 全量 diff（脱敏，≤ 上限）
#   lead-pr-context.md      — PR 标题/正文（脱敏）
#   lead-comments.json      — 已有 PR 评论 JSON 数组（脱敏）
#   lead-diff-truncated.marker — 仅超限截断/大函数折叠时存在（v2 字段面）
#   lead-env.log            — 备料环境记录（debug artifact 面）
#
# 环境：GITHUB_WORKSPACE, BASE_SHA, HEAD_SHA, MERGE_BASE, PR_NUMBER, REPOSITORY,
#       PR_TITLE, PR_BODY, PR_BASE_REF_NAME, GH_TOKEN（可选）
set -euo pipefail

WS="${GITHUB_WORKSPACE:-$PWD}"
DIFF_FILE="$WS/lead-full.diff"
CONTEXT_FILE="$WS/lead-pr-context.md"
COMMENTS_FILE="$WS/lead-comments.json"
TRUNCATE_MARKER="$WS/lead-diff-truncated.marker"
ENV_LOG="$WS/lead-env.log"

# 未脱敏原文零落盘残留（round-5 P1）：脱敏失败/fail-closed 退出路径不得把
# 原始 diff/评论留工作区——共享自托管 runner 的后续 run 会扫进自己的 artifact。
# trap 清单 = 全部 raw 中间件；成功尾部的 rm 保持（双保险幂等）。
_PREPARE_RAW_FILES=(
  "$WS/.lead-full-raw.diff"
  "$WS/.lead-comments-raw.json"
  "$WS/.lead-comments-rows.jsonl"
  "$WS/.lead-comments-redacted.jsonl"
  "$WS/.lead-raw-changes.txt"
  "$WS/.lead-comments-bodies.bin"
  "$WS/.lead-comments-bodies-redacted.bin"
)
_cleanup_raw_intermediates() {
  local f
  for f in "${_PREPARE_RAW_FILES[@]}"; do
    rm -f "$f"
  done
}
trap _cleanup_raw_intermediates EXIT
rm -f "$WS/.lead-full-raw.diff"

if [ -z "${BASE_SHA:-}" ] || [ -z "${HEAD_SHA:-}" ] || [ -z "${MERGE_BASE:-}" ]; then
  echo "::error::prepare_lead: BASE_SHA/HEAD_SHA/MERGE_BASE missing — fail-closed"
  exit 1
fi

rm -f "$TRUNCATE_MARKER"
{
  echo "BASE_SHA=$BASE_SHA"
  echo "HEAD_SHA=$HEAD_SHA"
  echo "MERGE_BASE=$MERGE_BASE"
  echo "PR_NUMBER=${PR_NUMBER:-unknown}"
  echo "REPOSITORY=${REPOSITORY:-unknown}"
  echo "LEAD_DIFF_MAX_BYTES=${LEAD_DIFF_MAX_BYTES:-2097152}"
} > "$ENV_LOG"

# ── 1. 备料守卫（head-src 单 clone，相对仓库根路径）──
if [ ! -d "$WS/head-src/.git" ]; then
  echo "::error::prepare_lead: head-src checkout not found — fail-closed"
  exit 1
fi

git -C "$WS/head-src" config --global --add safe.directory "$WS/head-src" 2>/dev/null || true
# merge-base 预计算（override-record R#1）：MERGE_BASE 必须由调用方显式注入。
# 空值直接 fail-closed——占位回退（HEAD/BASE 任意替代）会静默改变 diff 边界
# （三辩证 diff 语义被破坏，审查覆盖面不可知），宁红勿盲。
if [ -z "${MERGE_BASE:-}" ]; then
  echo "::error::prepare_lead: MERGE_BASE missing (caller must export the precomputed merge-base; no fallback placeholder is allowed) — fail-closed"
  exit 1
fi
REDACT_HELPER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/redact_secrets.sh"

# ── 1+4. merge-base 全量 diff → 预算感知装填（T2 切口 1a 下沉 helper）──
# diff 生成/L0 噪音剔除/L1 符号速查表/L2 自适应函数上下文（-W 内联或 -U5+
# 折叠提示）/水位线熔断/L3 全量脱敏全部在 pack_lead_diff.py 内完成（bash 3.2
# 无关联数组，复杂逻辑走 Python 是仓既定模式）；本脚本保持编排者身份：守卫、
# env log、PR 上下文/评论采集、docs-only 判定。helper 非零退出 → fail-closed
# （不回退裸 diff——半成品装填比无装填更危险）。
# RAW_DIFF 仅作旧版工作区残留清扫（helper 直写脱敏产物，不再经未脱敏中转）。
# 备料单次推导（T2 切口 1a 下沉 helper，:103 锚行守恒——call-surface 契约）。
PACK_HELPER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/pack_lead_diff.py"
LEAD_DIFF_MAX_BYTES="${LEAD_DIFF_MAX_BYTES:-2097152}"
if ! LEAD_REPO_DIR="$WS/head-src" \
     LEAD_MERGE_BASE="$MERGE_BASE" \
     LEAD_HEAD_REF="HEAD" \
     LEAD_DIFF_OUT="$DIFF_FILE" \
     LEAD_DIFF_MARKER_OUT="$TRUNCATE_MARKER" \
     LEAD_DIFF_MAX_BYTES="$LEAD_DIFF_MAX_BYTES" \
     python3 "$PACK_HELPER" --redact-helper "$REDACT_HELPER"; then
  echo "::error::prepare_lead: pack_lead_diff failed — fail-closed"
  exit 1
fi

if [ ! -s "$DIFF_FILE" ]; then
  echo "::warning::prepare_lead: packed diff is empty (vacuum changeset or fully filtered noise — docs-only adjudication decides below)"
fi

# ── docs-only 判定（override-record R#7，round-11 P2；round-2 修复批 P1）──
# 分片时代 caller 的 DOCS_ONLY 快路径随班长换装消失——docs-only PR 烧满两段
# LLM 会话（100+40 分钟预算）只为产出零 findings。此处就地判定（单一真源，
# 防两段 workflow 重复实现漂移）：真空变更集（raw pathspec 空）或全 .md 变更
# （且 diff 未被护栏截断）→ 落标记；run_lead.sh / run_validator.sh 据此跳过
# LLM 会话直接产出空 candidates/validated（聚合规约照走：No findings to
# publish = 绿短退）。
# P1（PR #523 round-2）：「装填后为空」≠「真空变更集」——全 L0 噪音变更集
# （锁文件 pinned 依赖替换等供应链敏感面）被 helper 剔光后 lead-full.diff 为
# 空，旧形态据 [-s DIFF_FILE] 落 docs-only 标记零审查跳过双 LLM。判定必须
# 照 all-.md 分支探测 raw pathspec：raw 变更集非空但装填空 → 不落标记、
# 不进快路径（空 diff 走常规审查路径，模型对锁文件替换做出裁量）。
DOCS_ONLY_MARKER="$WS/lead-docs-only.marker"
rm -f "$DOCS_ONLY_MARKER"
# PREP-F-21 枚举合并：raw 变更清单单次枚举落盘（.lead-raw-changes.txt，trap 同批登记），
# 三判定分支共用同一清单（空清单 / 全 .md 内存过滤 grep -v '\.md$'）语义逐分支保留。
RAW_CHANGES_FILE="$WS/.lead-raw-changes.txt"
git -C "$WS/head-src" diff --name-only "${MERGE_BASE}...HEAD" -- . > "$RAW_CHANGES_FILE"
RAW_PATHSPEC_EMPTY=0
if ! grep -q . "$RAW_CHANGES_FILE"; then
  RAW_PATHSPEC_EMPTY=1
fi
if [ "$RAW_PATHSPEC_EMPTY" -eq 1 ]; then
  echo "reason: empty diff" > "$DOCS_ONLY_MARKER"
elif [ ! -f "$TRUNCATE_MARKER" ] \
  && ! grep -v '\.md$' "$RAW_CHANGES_FILE" | grep -q .; then
  echo "reason: all changed files are *.md" > "$DOCS_ONLY_MARKER"
elif [ ! -s "$DIFF_FILE" ]; then
  # raw 变更集非空但装填为空（全噪音剔除）——显式披露，不落 docs-only 标记
  # （空装填产物照常落盘，下游常规审查路径消费）。
  echo "::warning::prepare_lead: raw changeset present but packed diff is empty after noise filtering — full review path proceeds"
fi

# ── 2. PR 描述 + 已有评论（gh api）──
# round-8 P1：桩模式需要显式 opt-in（LEAD_STUB_MODE=true）——空串 token nullify
# 形态（如 pass-2 的 GITHUB_TOKEN: ""）或 CI 供 token 失败时，旧 -z 判定把 CI
# 静默降级成盲审（正好是头注释禁止的形态）。CI 环境恒 fail-closed；本地桩
# 环境由调用方显式声明。
# override-record R#2（round-11 final blocking，PR #511 run 41187086756 实弹
# 复现）：守卫是「双缺才缺」——workflow 的 prepare 步只注入 GH_TOKEN 单通道，
# 旧 OR 判定把合法单 token CI 环境误判为缺 token，每次 pass-1 在备料即
# fail-closed（'refusing blind review'），新管线对每个 PR 全灭。AND 形态：
# 任一 token 在位即放行，双缺才进 CI/桩分支。
if [ -z "${GITHUB_TOKEN:-}" ] && [ -z "${GH_TOKEN:-}" ]; then
  if [ "${GITHUB_ACTIONS:-}" = "true" ]; then
    echo "::error::prepare_lead: running in GitHub Actions but GITHUB_TOKEN/GH_TOKEN empty — refusing blind review (set LEAD_STUB_MODE=true only for local stubs) — fail-closed"
    exit 1
  fi
  if [ "${LEAD_STUB_MODE:-}" = "true" ]; then
    echo "::warning::prepare_lead: LEAD_STUB_MODE — skipping PR description/comments capture (local stub mode)"
    : > "$CONTEXT_FILE"
    echo "[]" > "$COMMENTS_FILE"
    echo "prepare_lead: diff-only complete ($(wc -c < "$DIFF_FILE" | tr -d ' ') bytes)"
    exit 0
  fi
  echo "::error::prepare_lead: no GITHUB_TOKEN/GH_TOKEN and not in GitHub Actions — set LEAD_STUB_MODE=true for local diff-only runs — fail-closed"
  exit 1
fi

PR_NUMBER="${PR_NUMBER:-}"
REPOSITORY="${REPOSITORY:-}"
if [ -z "$PR_NUMBER" ] || [ -z "$REPOSITORY" ]; then
  echo "::error::prepare_lead: PR_NUMBER/REPOSITORY missing with GITHUB_TOKEN set — fail-closed"
  exit 1
fi

PR_TITLE="${PR_TITLE:-}"
PR_BODY="${PR_BODY:-}"
# 事件上下文缺失（workflow_dispatch 等）：GH_TOKEN + PR_NUMBER 都在 → 从 API
# 拉标题/正文（手动 dispatch 指定 PR 号是文档化路径，不得因事件无 pull_request
# 载荷而永远不可达）。API 失败仍 fail-closed。
if [ -z "$PR_TITLE" ] && [ -z "$PR_BODY" ] && [ -n "$PR_NUMBER" ] && [ -n "$REPOSITORY" ]; then
  GH_TOKEN_ENV="${GITHUB_TOKEN:-$GH_TOKEN}"
  if PR_DATA=$(GH_TOKEN="$GH_TOKEN_ENV" gh api "repos/$REPOSITORY/pulls/$PR_NUMBER" 2>"$WS/.lead-pr-data-error.log"); then
    PR_TITLE=$(printf '%s' "$PR_DATA" | jq -r '.title // ""')
    PR_BODY=$(printf '%s' "$PR_DATA" | jq -r '.body // ""')
    echo "prepare_lead: PR title/body fetched from API (event context absent)"
  else
    echo "::error::prepare_lead: failed to fetch PR title/body: $(head -c 300 "$WS/.lead-pr-data-error.log")"
    rm -f "$WS/.lead-pr-data-error.log"
    exit 1
  fi
  rm -f "$WS/.lead-pr-data-error.log"
fi
if [ -z "$PR_TITLE" ] && [ -z "$PR_BODY" ]; then
  echo "::error::prepare_lead: PR_TITLE/PR_BODY both empty (workflow must pass event context) — fail-closed"
  exit 1
fi

# 脱敏后落盘（H1 六件套 ②：一切进入 debug artifact 的文本先过过滤器）
{
  echo "# PR context"
  echo ""
  echo "## Title"
  echo "$PR_TITLE" | bash "$REDACT_HELPER"
  echo ""
  echo "## Body"
  printf '%s\n' "$PR_BODY" | bash "$REDACT_HELPER"
} > "$CONTEXT_FILE"

# 已有评论：逐条过脱敏（jq 逐字段），整体失败 → fail-closed
RAW_COMMENTS="$WS/.lead-comments-raw.json"
GH_TOKEN_ENV="${GITHUB_TOKEN:-$GH_TOKEN}"
if ! GH_TOKEN="$GH_TOKEN_ENV" gh api "repos/$REPOSITORY/issues/$PR_NUMBER/comments" --paginate > "$RAW_COMMENTS" 2>"$WS/.lead-comments-error.log"; then
  echo "::error::prepare_lead: failed to fetch existing comments: $(head -c 300 "$WS/.lead-comments-error.log")"
  rm -f "$RAW_COMMENTS" "$WS/.lead-comments-error.log"
  exit 1
fi
rm -f "$WS/.lead-comments-error.log"

jq '[.[] | {id, user: (.user.login // ""), body: .body, path: (// empty)}]' \
  "$RAW_COMMENTS" > /dev/null 2>&1 || true
# jq 面脱敏：body 逐条过 redact（redact_secrets.sh 是行过滤器，stdin→stdout）。
# 任何一段管线失败（helper 缺失/非零/jq 错）→ fail-closed exit 1，绝不把未脱敏
# 原文落盘（shard-20 P1：|| printf row 回退把原文泄漏进 debug artifact）。
# body 经 --arg 传入（jq 负责 JSON 编码；不要 jq -Rs 预编码——二次编码会把
# 引号字面量塞进 body，shard-20 修复首版实证）。
# 输出契约 = 单个 JSON 数组（头注释输出面）：行流积累后 wrap，零评论 = []，
# 严格单文档可解析（run_lead.sh 的 jq length / --argjson 消费面依赖此形态）。
jq -c '.[] | {id, user: (.user.login // ""), body}' "$RAW_COMMENTS" \
  > "$WS/.lead-comments-rows.jsonl"
REDACTED_ROWS="$WS/.lead-comments-redacted.jsonl"
# ── DAR-F-16 批量脱敏（过滤器本体零改动，调用粒度逐行→整段）──
# ① 全体 body 以「body+\n」段拼接（段间 \x1e 记录分隔、段尾 \x1e 终结），单次
#   jq -s -j 推导——替代逐行 jq -r（原 N 行 = N 次 jq 解析 + N 次过滤器冷
#   启动）；\n 尾缀 = 逐行 -r 语义逐字节复刻，嵌入 \n 保持体位，\x1e 作跨
#   body 分隔（JSON 字符串语义禁裸控制字节面。正文固有 \x1e 过滤器不消
#   ——它只 tr -d "\x01" 预清除 \x01，\x1e 原样穿过滤器混入分界；U+001E
#   裁定＝fail-closed：多出的分界触发流耗尽/残段 exit 1（宁红勿盲审，
#   test_body_u001e_fail_closed_adjudicated 锁定现行为）。
# ② 整段单次过过滤器（bash redact + sed 27 表达式 1 次冷启动）；PH=\x01 预
#   清除与逐行应用语义不变（过滤器按 \n 切行，body 内部行照常处理）。
# ③ 装填对账面：段数与行数固有相等（每 body 恒产一段），流耗尽/有剩余段即
#   fail-closed（宁红勿盲审）；逐行等价字节帧对照随施工帧登记（probe 面）。
# 输出契约不变：REDACTED_ROWS 为紧凑行流，wrap 后 = 单数组。
: > "$REDACTED_ROWS"
_BODIES_BIN="$WS/.lead-comments-bodies.bin"
_BODIES_REDACTED_BIN="$WS/.lead-comments-bodies-redacted.bin"
jq -s -j '.[] | (.body + "\n\u001e")' "$WS/.lead-comments-rows.jsonl" > "$_BODIES_BIN"
if [ -s "$_BODIES_BIN" ]; then
  bash "$REDACT_HELPER" < "$_BODIES_BIN" > "$_BODIES_REDACTED_BIN" || {
    echo "::error::prepare_lead: comment redaction failed — fail-closed"
    exit 1
  }
fi

# ── DAR-F-15 装填重建（单次解析，P1 消除）──
# P1（round-10）语义保留：装填循环内 jq 只用 -n 显式零输入形态（无文件操作
# 符会读循环 stdin 吞掉剩余行——N 条评论产 N-1 份第一条）。
# 分段复原：过滤产物按 \x1e 拆段（纯 bash 参数展开，零子进程）；段末 \n =
# 逐行 -r 尾缀逐字节复刻；行封装装填照旧逐行（段数 = 行数由固有结构保证，
# 装填 jq 对空段/残段 fail-closed，宁红勿盲审）。
# B2（scrutiny r1）：尾换行按旧 $(…) 剥全部语义 while 循环剥——单次 ${SEG%…}
# 只剥一个换行，'\n'/'\n\n' 结尾 body 会残留尾换行进 lead-comments.json，
# 与旧逐行路径产物漂移（差分回归测试锚 TestPrepareLeadE2E 尾换行组）。
RS=$'\x1e'
redacted_stream="$(cat "$_BODIES_REDACTED_BIN" 2>/dev/null || true)"
unset _BODIES_BIN _BODIES_REDACTED_BIN
while IFS= read -r row; do
  [ -n "$row" ] || continue
  SEG="${redacted_stream%%"$RS"*}"
  [ -n "$redacted_stream" ] || {
    echo "::error::prepare_lead: comment redaction stream exhausted (row/segment count mismatch) — fail-closed"
    exit 1
  }
  # B2：剥全部尾换行恢复旧 $(…) 命令替换语义（单次 ${SEG%…} 只剥一个，
  # '\n'/'\n\n' 结尾 body 残留漂移——差分回归锚 TestPrepareLeadE2E）。
  while [[ "$SEG" == *$'\n' ]]; do
    SEG="${SEG%$'\n'}"
  done
  REDACTED_BODY="$SEG"
  redacted_stream="${redacted_stream#*"$RS"}"
  # 单进程装填：行封装与 body 再编码一次完成（-n 零输入，P1 形态保持）。
  jq -n -c --argjson row "$row" --arg body "$REDACTED_BODY" '$row | .body = $body' \
    >> "$REDACTED_ROWS" || {
      echo "::error::prepare_lead: comment row reassembly failed — fail-closed"
      exit 1
    }
done < "$WS/.lead-comments-rows.jsonl"
[ -z "$redacted_stream" ] || {
  echo "::error::prepare_lead: comment redaction stream has leftover segments — fail-closed"
  exit 1
}

jq -s '.' "$REDACTED_ROWS" > "$COMMENTS_FILE"
_cleanup_raw_intermediates
jq -e 'type == "array"' "$COMMENTS_FILE" > /dev/null || {
  echo "::error::prepare_lead: lead-comments.json is not a JSON array — fail-closed"
  exit 1
}

echo "prepare_lead: complete — diff $(wc -l < "$DIFF_FILE" | tr -d ' ') lines, $(jq 'length' "$COMMENTS_FILE") existing comments"
