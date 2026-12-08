#!/usr/bin/env bash
# Merge Board — Projects (v2) 看板排序层（批 1b；pr_queue_controller 已于
# 2026-11-25 退役销账（step5 M2 VAL-M2-004），本脚本是排序层现行用户控制面）。
# 用户点名「无缝替换 Projects 看板」：GitHub 原生看板 = 排序权威）。
#
# 模型（三要素，测试锁定）：
#   1. 介质：Projects (v2) 看板。定位参数 MERGE_BOARD_PROJECT_ID（project
#      node id）+ MERGE_BOARD_COLUMN（"Status" SingleSelect 字段的值名，
#      默认 "Queue"）。
#   2. 排序权威：看板列内卡片顺序（Projects v2 POSITION 序）。用户网页/手机
#      拖卡改顺序，机器经 GraphQL 读写同一份顺序。绝不动既有卡片相对顺序
#      （新 PR 只 append 到尾；无任何 move 调用）。
#   3. 排序消费：每 tick 按看板序找第一个「近似全绿」PR 点名 dispatch
#      `gh workflow run auto-merge.yml -f pr_number=<N>`（每 tick 最多一次；
#      权威合并门在 auto-merge，本脚本只点名不合并）。不可合卡
#      （mergeable==CONFLICTING ∨ mergeStateStatus∈{DIRTY,BLOCKED}）不占点名：
#      移出点名面与状态板主面，但保留在板上展示（⛔ 第五态行，刀6-M1a 1.1③）。
#
# 铁律（2026-11-03 用户裁定，business_policy 测试锁定）：
#   看板顺序只决定「全绿者之间」的优先级；红 PR 不拦截它后面全绿的合并。
#   防回归锚：#513 被红队头压 8h 事故——红卡原地标红+首个红 check 名，
#   不阻塞尾部全绿者被点名。BEHIND 同理（auto-merge 侧 update-branch 处理）。
#
# 资格面（对齐退役前队列口径，但零 merge-queue 系标签读写）：
#   open、非 draft、无 do-not-merge。merged/closed/失格 → 看板移除。
#
# 状态板：置顶 issue 固定评论（标题 = MERGE_BOARD_ISSUE，默认 "Merge Board"；
# 按标题查找，不存在则创建+pin，幂等复用；每次编辑带 sentinel 的同一条评论）。
#
# 用法：
#   merge_board.sh reconcile      # tick 主路径：读板→对齐→点名→刷新状态板
#   merge_board.sh render-board   # 纯函数：stdin 富集 JSON → stdout markdown
#
# 环境：
#   REPO / GH_TOKEN（Projects v2 GraphQL 需 PAT `project` scope，见 yml 注释）
#   MERGE_BOARD_PROJECT_ID   未配置 → 空转退出 0（编排器建板前不炸）
#   MERGE_BOARD_COLUMN       默认 Queue
#   MERGE_BOARD_ISSUE        默认 Merge Board
#
# 退出码：0 = 正常（含空转）；非 0 = 配置了看板但读写失败（fail-loud，编排器可见）。

set -euo pipefail

PROJECT_ID="${MERGE_BOARD_PROJECT_ID:-}"
COLUMN="${MERGE_BOARD_COLUMN:-Queue}"
ISSUE_TITLE="${MERGE_BOARD_ISSUE:-Merge Board}"
REPO="${REPO:-${GITHUB_REPOSITORY:-}}"
WORKFLOW_TARGET="${MERGE_BOARD_WORKFLOW:-auto-merge.yml}"
DRY_RUN="${MERGE_BOARD_DRY_RUN:-0}"
SENTINEL="<!-- merge-board-status -->"

log() { echo "[merge-board] $*" >&2; }

# ── GraphQL 面板读取 ─────────────────────────────────────────────────────
# 列内卡片按 Projects v2 POSITION 序返回；fieldValueByName("Status") 匹配
# 列名的子集 = 队列卡。content 仅认 PullRequest（Draft PR / Issue 卡不进队列面）。
# shellcheck disable=SC2016  # query 串内 $project 是 GraphQL 变量语法，有意不展开
GQL_BOARD_QUERY='
query($project: ID!) {
  node(id: $project) {
    ... on ProjectV2 {
      id
      title
      items(first: 100) {
        nodes {
          id
          content {
            __typename
            ... on PullRequest {
              id
              number
              title
              url
            }
          }
          fieldValueByName(name: "Status") {
            ... on ProjectV2ItemFieldSingleSelectValue {
              name
            }
          }
        }
      }
      field(name: "Status") {
        ... on ProjectV2SingleSelectField {
          id
          options {
            id
            name
          }
        }
      }
    }
  }
}'

# GraphQL 经 gh api graphql（仓库先例：droid_review/publish_findings.py）。
# -f query= 原样传 query；-F key= 参数化变量。
_graphql() {
  gh api graphql -f query="$1" "${@:2}"
}

# 板快照（MERGE-F-10）：单次 reconcile 的同一生命周期帧只拉一次全板——
# 行投影（read_board）与字段元数据投影（board_field_id/option_id）同帧消
# 费。缓存走文件：调用点全部经 $( ) 子 shell，bash 变量跨子 shell 不存活；
# align_board 改板（add/update/delete mutation）前 _board_raw_reset 失效，
# 富集面（enrich_board 的 read_board）重取改板后帧。字段元数据（field id/
# option id 集合）不随卡片 mutation 变化，消费改板前帧与旧双拉语义等价。
_BOARD_RAW_CACHE_FILE="${TMPDIR:-/tmp}/merge-board-raw-cache.$$"

_board_raw() {
  if [ ! -s "$_BOARD_RAW_CACHE_FILE" ]; then
    _graphql "$GQL_BOARD_QUERY" -F project="$PROJECT_ID" > "$_BOARD_RAW_CACHE_FILE"
  fi
  cat "$_BOARD_RAW_CACHE_FILE"
}

_board_raw_reset() {
  rm -f "$_BOARD_RAW_CACHE_FILE"
}

read_board() {
  # stdout: JSON 数组 [{itemId,prNumber,prId,title,url}]（列内 POSITION 序）
  _board_raw | jq -c --arg col "$COLUMN" '
    [.data.node.items.nodes // []
      | .[]
      | select(
          (.content.__typename == "PullRequest")
          and ((.fieldValueByName.name // "") == $col)
        )
    ]
    | map({
        itemId: .id,
        prNumber: .content.number,
        prId: .content.id,
        title: .content.title,
        url: .content.url
      })
  '
}

board_field_id() {
  _board_raw | jq -r '.data.node.field.id // empty'
}

board_field_option_id() {
  # stdout: 列名对应的 SingleSelect option id（append 时置列用）
  _board_raw | jq -r --arg col "$COLUMN" '
    [.data.node.field.options[]? | select(.name == $col)] | .[0].id // empty
  '
}

# ── PR 舰队（资格面；零 merge-queue 系标签读写）─────────────────────────
eligible_open_prs() {
  # stdout: JSON [{number,id,title,url}]（open + 非 draft + 无 do-not-merge）
  gh pr list --repo "$REPO" --state open --limit 100 \
    --json number,id,title,url,isDraft,labels |
    jq -c '
      def label_names:
        ((.labels // []) |
          if type == "array"
          then map(if type == "object" then (.name? // empty) else . end | select(type == "string"))
          else (if type == "string" then [.] else [] end)
          end);
      [.[]
        | select(.isDraft == false)
        | select(any(label_names[]; . == "do-not-merge") | not)
        | {number, id, title, url}
      ]
    '
}

# ── 对齐：新 PR append 尾 / 死 PR 移除 / 绝不重排 ────────────────────────
# 幂等：append 只对「资格集 − 看板集」逐个 addProjectV2ItemById + 置列（新卡
# 天然落列尾）；移除只对「看板集 − 资格集」逐个 deleteProjectV2Item。
# 既有卡片零移动调用（无 moveProjectV2Item）——用户拖出的排序神圣不可重排。
align_board() {
  local board_json fleet_json
  board_json=$(read_board)
  fleet_json=$(eligible_open_prs)

  local to_add to_remove
  to_add=$(echo "$fleet_json" | jq -c --argjson board "$board_json" \
    '[.[] | select(.number as $n | ($board | map(.prNumber) | index($n)) | not)]')
  to_remove=$(echo "$board_json" | jq -c --argjson fleet "$fleet_json" \
    '[.[] | select(.prNumber as $n | ($fleet | map(.number) | index($n)) | not)]')

  # MERGE-F-10：对齐帧已消费完毕。本函数将执行的任何卡片 mutation 之后板
  # 内容即变——快照帧就此失效（含空集帧：无 mutation 也视为生命周期边界），
  # 同 tick 后续投影（字段元数据/富集面）一律重取新帧。
  _board_raw_reset

  if [ "$to_add" != "[]" ]; then
    local field_id option_id
    field_id=$(board_field_id)
    option_id=$(board_field_option_id)
    echo "$to_add" | jq -c '.[]' | while read -r row; do
      local num pr_id item_id
      num=$(echo "$row" | jq -r '.number')
      pr_id=$(echo "$row" | jq -r '.id')
      if [ "$DRY_RUN" = "1" ]; then
        log "dry-run append #$num → board tail"
        continue
      fi
      # shellcheck disable=SC2016  # mutation 串内 $project/$content 是 GraphQL 变量
      item_id=$(gh api graphql -f query='
          mutation($project: ID!, $content: ID!) {
            addProjectV2ItemById(input: {projectId: $project, contentId: $content}) {
              item { id }
            }
          }' -F project="$PROJECT_ID" -F content="$pr_id" |
        jq -r '.data.addProjectV2ItemById.item.id')
      if [ -n "$item_id" ] && [ -n "$field_id" ] && [ -n "$option_id" ]; then
        # 置列（Status → COLUMN；新卡默认无值，需显式置值才进队列列）
        # shellcheck disable=SC2016  # $project/$item/$field/$option 是 GraphQL 变量
        gh api graphql -f query='
            mutation($project: ID!, $item: ID!, $field: ID!, $option: ID!) {
              updateProjectV2ItemFieldValue(input: {
                projectId: $project, itemId: $item, fieldId: $field,
                value: {singleSelectOptionId: $option}
              }) { projectV2Item { id } }
            }' -F project="$PROJECT_ID" -F item="$item_id" \
          -F field="$field_id" -F option="$option_id" >/dev/null ||
          log "warning: set column failed for #$num (card at tail without column)"
      else
        log "warning: column option '$COLUMN' unresolved; #$num appended without column set"
      fi
      log "append #$num → board tail"
    done
  fi

  if [ "$to_remove" != "[]" ]; then
    echo "$to_remove" | jq -c '.[]' | while read -r row; do
      local num item_id
      num=$(echo "$row" | jq -r '.prNumber')
      item_id=$(echo "$row" | jq -r '.itemId')
      if [ "$DRY_RUN" = "1" ]; then
        log "dry-run remove #$num"
        continue
      fi
      # shellcheck disable=SC2016  # $item 是 GraphQL 变量
      gh api graphql -f query='
          mutation($item: ID!) {
            deleteProjectV2Item(input: {itemId: $item}) { deletedItemId }
          }' -F item="$item_id" >/dev/null ||
        log "warning: remove card #$num failed (may race with merge)"
      log "remove #$num (closed/lost eligibility)"
    done
  fi
}

# ── 富集：近似全绿判定（权威门在 auto-merge）────────────────────────────
# 近似全绿 = statusCheckRollup 非空且全部 conclusion==success。红 = 任一非
# success check（首个红 check 名进状态板）；BEHIND = mergeStateStatus==BEHIND。
# 不可合卡（1.1③ 看板点名通道过滤，2026-11-18 刀6-M1a）：不可合卡与红卡同
# 属「跳过继续往后找」（红不拦绿铁律不变，不新增任何阻塞语义）：
#   - mergeable=="CONFLICTING"（mergeStateStatus 枚举无 CONFLICTING，属 mergeable 字段）
#   - mergeStateStatus ∈ {DIRTY, BLOCKED}（DIRTY=与 base 冲突，BLOCKED=分支保护拦截）
# 单 PR 取数失败不炸 tick（missing:true 兜底行，状态板显示未报齐）。
enrich_pr() {
  local num="$1" row
  if ! row=$(gh pr view "$num" --repo "$REPO" \
    --json number,title,url,statusCheckRollup,mergeStateStatus,mergeable,author 2>/dev/null); then
    echo "{\"number\":$num,\"title\":\"#$num\",\"url\":\"\",\"author\":\"\",\"missing\":true,\"first_red\":null,\"near_green\":false,\"behind\":false,\"unmergeable\":false,\"unmergeable_reason\":null}"
    return 0
  fi
  echo "$row" | jq -c '
    # 全链管道串联（逗号链每段同见原始输入、各产出一个变体对象——点名面靠
    # select 隐式去重、状态板会收到 N 行/PR；管道链每 PR 只产一条完整富集行）
    .author = (.author.login // .author // "")
    | .first_red = (
        [.statusCheckRollup[]? | select((.conclusion // "PENDING") != "success")]
        | .[0].name // null
      )
    | .near_green = (
        ([.statusCheckRollup[]?] | length) > 0
        and ([.statusCheckRollup[]? | select((.conclusion // "PENDING") != "success")] | length) == 0
      )
    | .behind = (.mergeStateStatus == "BEHIND")
    | .unmergeable_reason = (
        if .mergeable == "CONFLICTING" then "CONFLICTING"
        elif .mergeStateStatus == "DIRTY" then "DIRTY"
        elif .mergeStateStatus == "BLOCKED" then "BLOCKED"
        else null
        end
      )
    | .unmergeable = (.unmergeable_reason != null)
    | .callout_blocked = .unmergeable
  '
}

enrich_board() {
  # MERGE-F-12：逐卡串行 gh pr view（板 ≤100 卡）扇出为并发预取（每卡独立
  # 子进程，失败隔离面与 missing:true 兜底语义不进本函数——enrich_pr 内部
  # 原样承载）。look=batch 并发度（8 卡 probe 实测 0.96s→0.21s，pve runner
  # 双核上 GH API 限速余量内）；stdout 仅汇总行，卡帧走结果文件按序回放，
  # 看板序零变化（消费面 filter/pick/render 契约面）。
  local tmpdir
  tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/merge-board-enrich.XXXXXX") || return 1
  local batch_size=8 i=0
  local pids=()
  # 结果文件目录自清理（RETURN trap；mktemp 面零残留）
  trap 'rm -rf "$tmpdir"' RETURN
  while IFS= read -r num; do
    enrich_pr "$num" > "$tmpdir/$i" &
    pids+=("$!")
    i=$((i + 1))
    if (( i % batch_size == 0 )); then
      wait "${pids[@]}" 2>/dev/null || true
      pids=()
    fi
  done < <(jq -r '[.[].prNumber] | .[]')
  if ((${#pids[@]} > 0)); then
    wait "${pids[@]}" 2>/dev/null || true
  fi
  local n
  for ((n = 0; n < i; n++)); do
    cat "$tmpdir/$n"
  done | jq -s '.'
}

# ── 不可合卡过滤（1.1③）：CONFLICTING/DIRTY/BLOCKED 卡移出点名面与状态板主面 ──
# 与红卡同一侧写法：跳过继续往后找，不阻塞、不点名（红不拦绿铁律零改动）。
filter_unmergeable() {
  # stdin: 富集数组（看板序）→ stdout: 可点名子集（相对序保持）
  jq -c '[.[] | select(.unmergeable != true)]'
}

# ── 点名 dispatch + 铁律 ────────────────────────────────────────────────
# 铁律：红不拦绿。按看板序扫描，第一个 near_green 即点名——红/BEHIND/未绿
# 一律跳过继续往后找（它们不阻塞后面的全绿者）。每 tick 最多一次 dispatch。
pick_and_dispatch() {
  # stdin: 富集数组（看板序）→ stdout: dispatch_target=<N|空>
  local target
  target=$(jq -r '[.[] | select(.near_green == true)] | .[0].number // empty')
  if [ -z "$target" ]; then
    log "no near-green PR on board; dispatch skipped"
    echo "dispatch_target="
    return 0
  fi
  log "iron rule: dispatch first near-green by board order → #$target (red/behind cards ahead are skipped, not blocking)"
  if [ "$DRY_RUN" = "1" ]; then
    log "dry-run dispatch $WORKFLOW_TARGET pr_number=$target"
  else
    gh workflow run "$WORKFLOW_TARGET" --repo "$REPO" -f pr_number="$target"
  fi
  echo "dispatch_target=$target"
}

# ── 状态板（置顶 issue 固定评论，幂等）─────────────────────────────────
status_issue_number() {
  gh issue list --repo "$REPO" --state open --limit 100 --json number,title |
    jq -r --arg t "$ISSUE_TITLE" '[.[] | select(.title == $t)] | .[0].number // empty'
}

ensure_status_issue() {
  local num
  num=$(status_issue_number)
  if [ -z "$num" ]; then
    num=$(gh issue create --repo "$REPO" --title "$ISSUE_TITLE" \
      --body "$SENTINEL 初始化占位（本条评论由看板 tick 持续编辑）" | grep -oE '[0-9]+$') || {
      log "warning: create status issue failed; board tick continues without status board"
      return 1
    }
    gh issue pin "$num" --repo "$REPO" >/dev/null 2>&1 ||
      log "warning: pin issue #$num failed (no permission or already pinned)"
    log "created+pinned status issue #$num"
  fi
  echo "$num"
}

_publish_status_board() {
  # stdin: 富集数组（看板序）；markdown 化后编辑固定评论（REST PATCH comment id）
  local issue_num markdown body comment_id
  issue_num=$(ensure_status_issue) || return 0
  markdown=$(render_board)
  body="$SENTINEL
$markdown"
  comment_id=$(gh issue view "$issue_num" --repo "$REPO" --json comments |
    jq -r --arg s "$SENTINEL" '[.comments[] | select(.body | startswith($s))] | .[0].id // empty')
  if [ -n "$comment_id" ]; then
    gh api --method PATCH "repos/$REPO/issues/comments/$comment_id" -f body="$body" >/dev/null ||
      log "warning: edit status comment failed"
  else
    gh issue comment "$issue_num" --repo "$REPO" --body "$body" >/dev/null ||
      log "warning: create status comment failed"
  fi
}

# ── 纯函数：render-board ────────────────────────────────────────────────
# stdin: {column, generated_at, prs: [{number,title,author,url,near_green,first_red,behind,unmergeable}]}
# stdout: markdown（五态行：✅ 全绿待合 / 🔴 红·首个红 check 名 / ⏪ BEHIND /
#         ⛔ 不可合（冲突/阻塞） / ⏳ 未报齐）
render_board() {
  jq -r '
    def state_of(p):
      if p.unmergeable == true then
        "⛔ 不可合（冲突/阻塞" + (if (p.unmergeable_reason // "") != "" then " · " + p.unmergeable_reason else "" end) + "）"
      elif p.near_green then "✅ 全绿待合"
      elif p.first_red != null then "🔴 红 · " + p.first_red
      elif p.behind then "⏪ BEHIND"
      else "⏳ 未报齐"
      end;
    .column as $col
    | .generated_at as $ts
    | (.prs // []) as $prs
    | "## Merge Board · \($col)\n\n更新：\($ts)（每 5min tick；拖卡改序 = 改优先级）\n",
      (if ($prs | length) == 0
       then "_看板为空（无资格 PR：open + 非 draft + 无 do-not-merge）_"
       else "| # | PR | 状态 | 优先级 |\n|---|-----|------|--------|\n" +
         ([ $prs | to_entries[]
           | "| \(.value.number) | [\(.value.title)](\(.value.url)) | \(state_of(.value)) | \(.key + 1) |"
         ] | join("\n"))
       end),
      "\n---\n铁律：看板顺序只决定全绿者之间的优先级；红 PR 不拦截它后面全绿的合并（点名目标 = 看板序第一个全绿者）。"
  '
}

# ── tick 主路径 ─────────────────────────────────────────────────────────
reconcile() {
  if [ -z "$REPO" ]; then
    log "ERROR: REPO unset"
    return 1
  fi
  if [ -z "$PROJECT_ID" ]; then
    log "MERGE_BOARD_PROJECT_ID unset → idle exit 0（编排器建板接线前安全空转）"
    return 0
  fi

  align_board

  local enriched
  enriched=$(read_board | enrich_board)

  echo "$enriched" | filter_unmergeable | pick_and_dispatch

  jq -n --arg col "$COLUMN" --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --argjson prs "$enriched" '{column: $col, generated_at: $ts, prs: $prs}' |
    _publish_status_board
}

cmd="${1:-reconcile}"
case "$cmd" in
  reconcile) reconcile ;;
  render-board) render_board ;;
  *)
    echo "usage: $0 {reconcile|render-board}" >&2
    exit 2
    ;;
esac
