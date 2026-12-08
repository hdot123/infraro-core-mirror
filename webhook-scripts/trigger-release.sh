#!/bin/bash
# shellcheck disable=SC2034
# trigger-release.sh — 发版公告 → droid exec 异步触发器
# 由 adnanh/webhook 调用，立即返回 accepted，后台执行 droid + release-gateway skill
#
# 架构：architecture.md §3 C3
# 行为：
# 1. 读 repositories.yml 选 engineConsumer: true 的仓
# 2. per-tag 幂等锁 ~/.factory/webhook/locks/release-announce-{tag}.json
# 3. 逐仓（错误隔离）：cd repoPath → git pull --ff-only → droid exec --tag release-gateway
# 4. --dry-run 模式：只打印 tag/锁路径/选仓清单，零副作用
#
# 参照：trigger-droid.sh 解析、write-pending-ci.sh 原子锁、trigger-error-droid.sh 错误隔离

set -uo pipefail

# === Env-overridable constants (测试友好) ===
WEBHOOK_BASE="${WEBHOOK_BASE:-${HOME}/.factory/webhook}"
LOCKS_DIR="${LOCKS_DIR:-${WEBHOOK_BASE}/locks}"
LOG_DIR="${LOG_DIR:-${WEBHOOK_BASE}/logs}"
REPO_CONFIG="${REPO_CONFIG:-${HOME}/.factory/config/repositories.yml}"
# S3（死因码 ⑮）：重试有界上限（env 可覆盖）；超限=保留锁+WARN 告警+不派发
MAX_DISPATCH_ATTEMPTS="${MAX_DISPATCH_ATTEMPTS:-3}"

# === 参数 ===
TAG="${1:-}"
RELEASE_URL="${2:-}"
SOURCE_REPO="${3:-}"

# === 日志 ===
LOG_FILE="${LOG_DIR}/trigger-release.log"
mkdir -p "$LOG_DIR" 2>/dev/null

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOG_FILE"; }

# === Python binary ===
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 || command -v python)}"

# === with_timeout() — macOS 无 timeout 命令，纯 bash 实现（参照 trigger-error-droid.sh）===
with_timeout() {
    local timeout_sec=$1; shift
    local tmp_output
    tmp_output=$(mktemp)
    "$@" > "$tmp_output" 2>&1 &
    local pid=$!
    local elapsed=0
    while [ "$elapsed" -lt "$timeout_sec" ]; do
        kill -0 "$pid" 2>/dev/null || break
        sleep 1; elapsed=$((elapsed + 1))
    done
    if kill -0 "$pid" 2>/dev/null; then
        kill -TERM "$pid" 2>/dev/null; sleep 5
        if kill -0 "$pid" 2>/dev/null; then
            kill -KILL "$pid" 2>/dev/null
        fi
        wait "$pid" 2>/dev/null
        cat "$tmp_output"; rm -f "$tmp_output"; return 124
    fi
    wait "$pid" 2>/dev/null; local rc=$?
    cat "$tmp_output"; rm -f "$tmp_output"; return "$rc"
}

# === 辅助函数 ===

# 选仓：读 repositories.yml，返回 engineConsumer: true 的仓清单（repoKey|repoPath 格式）
select_consumers() {
    if [ ! -f "$REPO_CONFIG" ]; then
        return
    fi

    "$PYTHON_BIN" -c "
import os, yaml, sys
try:
    with open('$REPO_CONFIG') as f:
        cfg = yaml.safe_load(f)
    for team in cfg.get('teams', {}).values():
        for repo in team.get('repos', []):
            if repo.get('engineConsumer', False):
                repo_key = repo.get('repoKey', '')
                repo_path = repo.get('repoPath', '')
                if repo_key and repo_path:
                    print(f'{repo_key}|{os.path.expanduser(repo_path)}')
except Exception as e:
    print(f'ERROR: {e}', file=sys.stderr)
    sys.exit(1)
"
}

# 原子写锁（tmp + mv）
# S3：锁 JSON 增状态字段 done_consumers（数组，初始 []）与 attempts（计数，初始 0）；
# 既有四字段（tag/repo/consumers/created_at）零删改。
write_lock_atomic() {
    local lock_file="$1"
    local tag="$2"
    local repo="$3"
    local consumers="$4"
    local done_consumers="${5:-}"
    local attempts="${6:-0}"
    local created_at
    created_at=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    local tmp_file="${lock_file}.tmp.$$"

    "$PYTHON_BIN" -c "
import json, sys
data = {
    'tag': sys.argv[1],
    'repo': sys.argv[2],
    'consumers': sys.argv[3].split(',') if sys.argv[3] else [],
    'created_at': sys.argv[4],
    'done_consumers': sys.argv[5].split(',') if sys.argv[5] else [],
    'attempts': int(sys.argv[6])
}
with open(sys.argv[7], 'w') as f:
    json.dump(data, f, indent=2)
" "$tag" "$repo" "$consumers" "$created_at" "$done_consumers" "$attempts" "$tmp_file"

    # 验证 JSON 合法
    if ! "$PYTHON_BIN" -c "import json; json.load(open('$tmp_file'))" 2>/dev/null; then
        rm -f "$tmp_file"
        return 1
    fi

    mv -f "$tmp_file" "$lock_file"
}

# S3：锁状态原子更新（派发循环结束后一次性调用；重入不重写既有字段只增补状态）。
# 读取磁盘最新锁 → 合并本轮 done 增量 → attempts+1 → tmp+mv 原子改写。
update_lock_state_atomic() {
    local lock_file="$1"
    local done_keys="$2"   # 本轮新完成的消费者（逗号分隔）

    local tmp_file="${lock_file}.tmp.$$"

    "$PYTHON_BIN" -c "
import json, sys
lock_path, done_arg = sys.argv[1], sys.argv[2]
# F-17: 成员判定走 set 承载（O(1) 查表），合并结果保持既有顺序语义
new_done = [k for k in done_arg.split(',') if k]
with open(lock_path) as f:
    data = json.load(f)
existing = data.get('done_consumers') or []
existing_set = set(existing)
merged = existing + [k for k in new_done if k not in existing_set]
data['done_consumers'] = merged
data['attempts'] = int(data.get('attempts', 0)) + 1
with open(sys.argv[3], 'w') as f:
    json.dump(data, f, indent=2)
" "$lock_file" "$done_keys" "$tmp_file" || { rm -f "$tmp_file"; return 1; }

    # 验证 JSON 合法
    if ! "$PYTHON_BIN" -c "import json; json.load(open('$tmp_file'))" 2>/dev/null; then
        rm -f "$tmp_file"
        return 1
    fi

    mv -f "$tmp_file" "$lock_file"
}

# tag 含 / 时安全转换锁文件名
safe_lock_filename() {
    local tag="$1"
    # 将 / 替换为 -
    echo "$tag" | sed 's/\//-/g'
}

# === 主流程 ===

# 参数校验
if [ -z "$TAG" ]; then
    log "ERROR: TAG parameter required"
    exit 1
fi

# dry-run 模式
DRY_RUN=0
if [ "$TAG" = "--dry-run" ]; then
    DRY_RUN=1
    TAG="${2:-}"
    RELEASE_URL="${3:-}"
    SOURCE_REPO="${4:-}"
fi

if [ -z "$TAG" ]; then
    log "ERROR: TAG parameter required"
    exit 1
fi

# 锁文件路径（tag 含 / 时安全转换）
safe_tag=$(safe_lock_filename "$TAG")
LOCK_FILE="${LOCKS_DIR}/release-announce-${safe_tag}.json"
mkdir -p "$LOCKS_DIR" 2>/dev/null

# 选仓
CONSUMERS_LIST=$(select_consumers)
if [ -z "$CONSUMERS_LIST" ]; then
    CONSUMER_COUNT=0
else
    CONSUMER_COUNT=$(echo "$CONSUMERS_LIST" | wc -l | tr -d ' ')
fi

# dry-run：只打印，零副作用
if [ "$DRY_RUN" -eq 1 ]; then
    echo "=== DRY-RUN MODE ==="
    echo "Tag: $TAG"
    echo "Lock path: $LOCK_FILE"
    echo "Selected consumers:"
    if [ "$CONSUMER_COUNT" -gt 0 ]; then
        echo "$CONSUMERS_LIST" | while IFS='|' read -r repo_key repo_path; do
            echo "  - $repo_key ($repo_path)"
        done
    else
        echo "  (none)"
    fi
    exit 0
fi

# 无消费者：安静退出，不写锁
if [ "$CONSUMER_COUNT" -eq 0 ]; then
    log "无消费者（engineConsumer: true），跳过派发"
    exit 0
fi

# 幂等检查（S3 每消费者完成记录 + 有界重试）
# 锁不存在 → 照旧写锁派发；锁存在且全部消费者 ∈ done_consumers → 幂等跳过；
# 锁存在但有未完成 → 仅重试未完成者（有界：attempts 上限，超限=保留锁+WARN+exit 0）。
REENTRY_MODE=0
PENDING_KEYS=""
if [ -f "$LOCK_FILE" ]; then
    PENDING_KEYS=$("$PYTHON_BIN" -c "
import json, sys
try:
    with open(sys.argv[1]) as f:
        d = json.load(f)
    consumers = d.get('consumers') or []
    done = set(d.get('done_consumers') or [])
    print(' '.join(c for c in consumers if c not in done))
except Exception:
    print('READ_ERROR')
" "$LOCK_FILE" 2>/dev/null)
    if [ "$PENDING_KEYS" = "READ_ERROR" ] || [ -z "$PENDING_KEYS" ]; then
        # 读取失败（锁损坏保守跳过）或全部消费者完成 → 幂等跳过
        log "幂等跳过：锁已存在 $LOCK_FILE"
        exit 0
    fi
    # 有未完成消费者 → 有界重试
    LOCK_ATTEMPTS=$("$PYTHON_BIN" -c "
import json, sys
with open(sys.argv[1]) as f:
    print(json.load(f).get('attempts', 0))
" "$LOCK_FILE" 2>/dev/null || echo 0)
    if [ "${LOCK_ATTEMPTS:-0}" -ge "$MAX_DISPATCH_ATTEMPTS" ]; then
        log "WARN: 派发重试次数达上限（attempts=${LOCK_ATTEMPTS} >= MAX_DISPATCH_ATTEMPTS=${MAX_DISPATCH_ATTEMPTS}），保留锁不派发: $LOCK_FILE"
        exit 0
    fi
    REENTRY_MODE=1
    log "锁已存在但有未完成消费者（${PENDING_KEYS// /,}），重入仅重试未完成者: $LOCK_FILE"
fi

# 提取消费者清单（逗号分隔的 repoKey 列表）
CONSUMER_KEYS=$(echo "$CONSUMERS_LIST" | cut -d'|' -f1 | tr '\n' ',' | sed 's/,$//')

# 写锁（原子 tmp + mv）——仅首跑；重入不重写锁既有字段（状态增补在派发循环后）
if [ "$REENTRY_MODE" -eq 0 ]; then
    if ! write_lock_atomic "$LOCK_FILE" "$TAG" "$SOURCE_REPO" "$CONSUMER_KEYS"; then
        log "ERROR: 锁写入失败"
        exit 1
    fi
    log "锁已创建: $LOCK_FILE (consumers: $CONSUMER_KEYS)"
    # 派发清单=全部消费者
    DISPATCH_LIST="$CONSUMERS_LIST"
else
    # 派发清单=仅未完成消费者（PENDING_KEYS 空格分隔 → 过滤 CONSUMERS_LIST）
    # bash 3.2 解析限制规避（返工单 gh-775-7021068313）：禁「管道→while→case(;;)→命令替换」
    # 嵌套——case 携 ;; 出现在管道喂 while 的命令替换内时 bash 3.2 解析器报
    # syntax error near unexpected token `;;'。改用 flat while＋herestring 喂入＋
    # 字符串前缀匹配，语义与原 case " $PENDING_KEYS " in *" $repo_key "*) 等价
    # （空格定界词表匹配，零 regex 元数据风险）。DISPATCH_LIST 在下方后台子壳内
    # 消费，变量在主进程累积后由子壳继承，无管道子壳丢变量问题。
    # herestring（<<<）bash 3.2 兼容。
    DISPATCH_LIST=""
    while IFS='|' read -r repo_key repo_path || [ -n "${repo_key:-}" ]; do
        [ -z "${repo_key:-}" ] && continue
        case " $PENDING_KEYS " in
            *" $repo_key "*) DISPATCH_LIST="$DISPATCH_LIST$repo_key|$repo_path"$'\n' ;;
            *) ;;
        esac
    done <<< "$CONSUMERS_LIST"
    # 摘除尾部换行（与命令替换形态输出对齐，语义零变化）
    DISPATCH_LIST="${DISPATCH_LIST%$'\n'}"
fi

# === 派发账本接线（VAL-BUD-002，a′ 收门 observe-first）===
# 计量+记账进后台子 shell（与派发同生命周期：锁命中/dry-run/无消费者路径零账本副作用）。
# source 守卫式：lib 缺失（sync 漂移窗口）只禁用本次计量记账，禁绝派发即违规。
# budget rc 恒 0（超限/不可达只 WARN+遥测）；claim rc=2（账本不可用）fail-open 继续派发。
_LEDGER_LIB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/dispatch-ledger.sh"
if [ -f "$_LEDGER_LIB" ]; then
    # shellcheck disable=SC1090,SC1091  # 沙盒/部署路径动态解析，非跟随面
    source "$_LEDGER_LIB"
else
    log "WARN: dispatch ledger lib unavailable (sync drift?), budget/ledger metering disabled this invocation"
fi

# 后台派发（hook 立即应答）
(
    # 派发账本：预算计量（budget rc 恒 0，超限/不可达只 WARN+遥测放行）+ 原子记账
    DISPATCH_UUID=$("$PYTHON_BIN" -c 'import uuid; print(uuid.uuid4())' 2>/dev/null || date -u +%Y%m%dT%H%M%SZ)
    if declare -F ledger_budget_check >/dev/null 2>&1; then
        ledger_budget_check "trigger-release" "release-announce"
    fi
    if declare -F ledger_claim >/dev/null 2>&1; then
        ledger_claim "$DISPATCH_UUID" "trigger-release" "$TAG" "release ${TAG}" "" "release-announce"
        _ledger_rc=$?
        ledger_append "$DISPATCH_UUID" "$TAG" "dispatch_attempted" "source=trigger-release kind=release-announce"
        if [ "$_ledger_rc" -eq 2 ]; then
            log "WARN: dispatch ledger unavailable, fail-open continue (tag=${TAG})"
        fi
    fi

    # 遍历消费者（S3：进程替代管道——循环内累积的 DONE_KEYS 需在循环结束后落盘，
    # 管道子壳会丢变量；循环体派发语义（prompt/ECHO_DROID 桩/with_timeout/session_id
    # 提取）零改动）
    DONE_KEYS=""
    while IFS='|' read -r repo_key repo_path || [ -n "${repo_key:-}" ]; do
        [ -z "${repo_key:-}" ] && continue

        # S3：DROID_EXIT 逐轮重置（修复 ${DROID_EXIT:-0} 只兜底不清零——首个非零后
        # 残留值污染后续消费者判定）
        DROID_EXIT=0



        log "=== 派发 ${repo_key:-unknown} (${repo_path:-unknown}) ==="

        # cd 到仓（S3 失败分类：派发前失败 → 不入 done_consumers，进重试集）
        if ! cd "${repo_path:-}" 2>/dev/null; then
            log "ERROR: cd ${repo_path:-unknown} 失败，跳过"
            continue
        fi

        # 检查工作树是否干净（S3 失败分类：派发前失败 → 不入 done_consumers）
        if ! git diff-index --quiet HEAD -- 2>/dev/null; then
            log "跳过 ${repo_key:-unknown}: 工作树脏（有未提交改动）"
            continue
        fi

        # git pull --ff-only（S3 失败分类：派发前失败 → 不入 done_consumers）
        if ! git pull --ff-only >/dev/null 2>&1; then
            log "跳过 ${repo_key:-unknown}: git pull --ff-only 失败（可能是分叉或网络问题）"
            continue
        fi

        # droid exec
        log "执行 droid exec for ${repo_key:-unknown}"

        PROMPT="infra-core ${TAG} 已发布，请按 release-gateway skill 执行升级。

## 公告信息
- **Tag**: ${TAG}
- **Release URL**: ${RELEASE_URL}
- **Source Repo**: ${SOURCE_REPO}
- **Trigger Source**: release-announce

请按 release-gateway skill 的 bump 配方执行：
1. 验证目标 tag 已真实上线
2. 全仓搜索 infra-core pin 面
3. bump 到新 tag
4. 跑测试
5. 开 PR + write-pending-ci.sh --source session --context \"engine pin bump to ${TAG}\" <PR>
"

        if [ "${ECHO_DROID:-0}" = "1" ]; then
            log "[STUB_DROID] Would run: with_timeout 3600 droid exec --auto high --output-format json --tag '{\"name\":\"release-gateway\",\"metadata\":{\"tag\":\"${TAG}\",\"sourceRepo\":\"${SOURCE_REPO}\",\"triggerSource\":\"release-announce\"}}' \"<prompt>\""
            DROID_OUTPUT='{"type":"result","session_id":"stub-session-id-12345","result":"dry-run ok"}'
            DROID_EXIT=0
        else
            DROID_OUTPUT=$(with_timeout 3600 droid exec \
                --auto high \
                --output-format json \
                --tag "{\"name\":\"release-gateway\",\"metadata\":{\"tag\":\"${TAG}\",\"sourceRepo\":\"${SOURCE_REPO}\",\"triggerSource\":\"release-announce\"}}" \
                "$PROMPT" 2>&1) || DROID_EXIT=$?
        fi

        DROID_EXIT=${DROID_EXIT:-0}

        if [ "$DROID_EXIT" -ne 0 ]; then
            log "WARN: droid exec 非零退出 ($DROID_EXIT) for ${repo_key:-unknown}，错误隔离继续下一仓"
        fi

        # S3 失败分类：droid exec 已执行（含非零退出）→ 计入 done_consumers
        # （只记状态不自动重试——防重复 bump PR，副作用面不重放）
        DONE_KEYS="${DONE_KEYS:+$DONE_KEYS,}$repo_key"

        # 提取 session_id
        SESSION_ID=$(echo "$DROID_OUTPUT" | "$PYTHON_BIN" -c "
import json, sys
try:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        if d.get('type') == 'result' and 'session_id' in d:
            print(d['session_id'])
            break
except:
    pass
" 2>/dev/null)

        if [ -n "$SESSION_ID" ]; then
            log "session_id: $SESSION_ID"
        else
            log "WARN: 无法提取 session_id"
        fi

        log "=== 完成 ${repo_key:-unknown} ==="
    done < <(echo "$DISPATCH_LIST")

    # S3：状态落盘只在派发循环结束后一次性原子更新（tmp+mv 同款纪律，
    # 循环中途零写锁；重入路径不重写锁既有字段，只增补 done_consumers/attempts）
    if [ -f "$LOCK_FILE" ]; then
        update_lock_state_atomic "$LOCK_FILE" "$DONE_KEYS" \
            || log "WARN: 锁状态更新失败（保留磁盘现状）: $LOCK_FILE"
    fi
) >> "$LOG_FILE" 2>&1 &
SUBSHELL_PID=$!

log "后台派发已启动: PID=$SUBSHELL_PID"

# 立即返回（hook 应答）
exit 0
