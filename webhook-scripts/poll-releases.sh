#!/bin/bash
# shellcheck disable=SC2034
# poll-releases.sh — 列表式轮询 GitHub Releases，发现新 tag 后调用既有 trigger-release.sh
#
# 架构：architecture.md §3 C9（2026-09-05 裁定：轮询为默认触发面）
# 行为：
# 1. `gh api 'repos/hdot123/infraro-core/releases?per_page=20'` 列表式轮询
#    （凭据用 gh 已有 auth，不落日志）
# 2. 遍历非 draft release 的 tag，latest 与非 latest 一视同仁
# 3. per-tag 锁为"已见状态"：有锁 → 跳过记日志；无锁 → 调用 trigger-release.sh
# 4. --init 首装自举：一次性为全部现存 tag 预建锁（防历史 tag 首跑全量派发）
#    --init 在 API 失败/解析失败时 exit 非零（禁静默半自举）
# 5. 正常模式首跑哨兵：锁目录无 .poll-bootstrap-done 标记时禁绝派发
#    （仅记日志提示先跑 --init），--init 成功后落哨兵
# 6. bash 3.2.57 兼容；常规轮询 API 失败/超时 → 日志留痕 + exit 0
#
# 参照：trigger-release.sh 锁体系与日志惯例

set -uo pipefail

# === Env-overridable constants (测试友好) ===
WEBHOOK_BASE="${WEBHOOK_BASE:-${HOME}/.factory/webhook}"
LOCKS_DIR="${LOCKS_DIR:-${WEBHOOK_BASE}/locks}"
LOG_DIR="${LOG_DIR:-${WEBHOOK_BASE}/logs}"
REPO="hdot123/infraro-core"
TRIGGER_SCRIPT="${TRIGGER_SCRIPT:-${HOME}/.factory/webhook/scripts/trigger-release.sh}"

# === Python binary (对齐 trigger-release.sh PYTHON_BIN 惯例) ===
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 || command -v python)}"

# === 哨兵标记（自举完成指示）===
BOOTSTRAP_SENTINEL="${LOCKS_DIR}/.poll-bootstrap-done"

# === 日志 ===
LOG_FILE="${LOG_DIR}/poll-releases.log"
mkdir -p "$LOG_DIR" 2>/dev/null

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOG_FILE"; }

# === 参数 ===
INIT_MODE=0
if [ "${1:-}" = "--init" ]; then
    INIT_MODE=1
fi

# === tag 含 / 时安全转换锁文件名（与 trigger-release.sh 同口径）===
safe_lock_filename() {
    local tag="$1"
    echo "$tag" | sed 's/\//-/g'
}

# === --init 首装自举 ===
if [ "$INIT_MODE" -eq 1 ]; then
    log "=== --init 自举模式开始 ==="

    # 调用 GitHub API 获取全部非 draft release
    # 加固：API 失败时 exit 非零（禁静默半自举）
    api_output=$(gh api "repos/${REPO}/releases?per_page=100" 2>&1) || {
        log "ERROR: --init API 调用失败（非零退出）: $api_output"
        exit 1
    }

    # 提取全部非 draft release 的 tag_name
    # 加固：解析失败时 exit 非零
    tags=$(echo "$api_output" | "$PYTHON_BIN" -c "
import json, sys
try:
    releases = json.load(sys.stdin)
    for r in releases:
        if not r.get('draft', False):
            print(r['tag_name'])
except Exception as e:
    print(f'ERROR: {e}', file=sys.stderr)
    sys.exit(1)
") || {
        log "ERROR: --init JSON 解析失败（非零退出）"
        exit 1
    }

    if [ -z "$tags" ]; then
        log "--init: 无 release 可自举"
        # 无 release 也算自举完成（无需派发），落哨兵
        mkdir -p "$LOCKS_DIR" 2>/dev/null
        touch "$BOOTSTRAP_SENTINEL"
        log "--init: 哨兵已落 $BOOTSTRAP_SENTINEL"
        exit 0
    fi

    mkdir -p "$LOCKS_DIR" 2>/dev/null

    echo "$tags" | while IFS= read -r tag || [ -n "${tag:-}" ]; do
        [ -z "${tag:-}" ] && continue
        safe_tag=$(safe_lock_filename "$tag")
        lock_file="${LOCKS_DIR}/release-announce-${safe_tag}.json"

        if [ -f "$lock_file" ]; then
            log "--init: 锁已存在，跳过 $tag"
            continue
        fi

        # 创建占位锁（表示"已见"，无 consumers）
        created_at=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
        "$PYTHON_BIN" -c "
import json, sys
data = {
    'tag': sys.argv[1],
    'repo': sys.argv[2],
    'consumers': [],
    'created_at': sys.argv[3],
    'bootstrap': True
}
with open(sys.argv[4], 'w') as f:
    json.dump(data, f, indent=2)
" "$tag" "$REPO" "$created_at" "$lock_file"

        log "--init: 预建锁 $tag → $lock_file"
    done

    # 自举成功，落哨兵
    touch "$BOOTSTRAP_SENTINEL"
    log "=== --init 自举完成，哨兵已落 $BOOTSTRAP_SENTINEL ==="
    exit 0
fi

# === 正常轮询模式 ===
log "=== 轮询开始 ==="

# 哨兵检查：无哨兵时禁绝派发（提示先跑 --init）
if [ ! -f "$BOOTSTRAP_SENTINEL" ]; then
    log "ERROR: 哨兵缺失（$BOOTSTRAP_SENTINEL 不存在），禁止派发。请先运行 poll-releases.sh --init"
    exit 0
fi

# 调用 GitHub API（认证，凭据用 gh 已有 auth）
api_output=$(gh api "repos/${REPO}/releases?per_page=20" 2>&1) || {
    log "ERROR: API 调用失败，下周期重试: $api_output"
    exit 0
}

# 提取非 draft release 的 tag_name 和 html_url
releases=$(echo "$api_output" | "$PYTHON_BIN" -c "
import json, sys
try:
    releases = json.load(sys.stdin)
    for r in releases:
        if not r.get('draft', False):
            tag = r['tag_name']
            url = r.get('html_url', '')
            print(f'{tag}|{url}')
except Exception as e:
    print(f'ERROR: {e}', file=sys.stderr)
    sys.exit(1)
") || {
    log "ERROR: JSON 解析失败，下周期重试"
    exit 0
}

if [ -z "$releases" ]; then
    log "无 release 可轮询"
    exit 0
fi

# 派发账本接线（VAL-BUD-002，observe-first）＋ HOOK-F-18 环外提升（BLK-2 修订）：
# lib 存在性判定＋source 账本库提升到环外一次（多 tag 同轮发布时重复 source 面
# 消除）。UUID 生成必须留在环内（scrutiny r1 BLK-2）：ledger_claim 以 UUID 为键、
# 键已存在时返 1 不记账——环外单 UUID 使同轮第 2+ tag 全部丢账（ledger 键返 1）。
# UUID 是 per-iteration 身份，不是 per-invocation 常量；per-tag 一次 python 子进程
# 的重复面按 per-tag 语义保留。守卫式 source：lib 缺失（sync 漂移窗口）只禁用
# 本次计量记账，禁绝派发即违规。预算窗口（自然日）内 ledger_budget_check 每 tag
# 各计一次的语义保留（环内逐 tag 调用，见下）。
_LEDGER_LIB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/dispatch-ledger.sh"
if [ -f "$_LEDGER_LIB" ]; then
    # shellcheck disable=SC1090,SC1091  # 沙盒/部署路径动态解析，非跟随面
    source "$_LEDGER_LIB"
else
    log "WARN: dispatch ledger lib unavailable (sync drift?), budget/ledger metering disabled this invocation"
fi

# 遍历每个 release
echo "$releases" | while IFS='|' read -r tag release_url || [ -n "${tag:-}" ]; do
    [ -z "${tag:-}" ] && continue

    safe_tag=$(safe_lock_filename "$tag")
    lock_file="${LOCKS_DIR}/release-announce-${safe_tag}.json"

    if [ -f "$lock_file" ]; then
        # S3 锁谓词同语义升级（与 trigger-release.sh 幂等谓词一致）：
        # 全部消费者完成 → 跳过；有未完成消费者 → 调 trigger-release.sh 重入
        # （其内部只重试未完成者）。锁缺失 done_consumers/consumers 字段时按
        # 空集处理（--init bootstrap 占位锁 consumers:[] 语义=全部完成/无需重试，
        # 不得触发重派）。
        PENDING=$("$PYTHON_BIN" -c "
import json, sys
try:
    with open(sys.argv[1]) as f:
        d = json.load(f)
    consumers = d.get('consumers') or []
    done = d.get('done_consumers') or []
    print(' '.join(c for c in consumers if c not in done))
except Exception:
    print('READ_ERROR')
" "$lock_file" 2>/dev/null)
        if [ -z "$PENDING" ] || [ "$PENDING" = "READ_ERROR" ]; then
            log "锁已存在且全部消费者完成，跳过 $tag"
            continue
        fi
        log "锁已存在但有未完成消费者（${PENDING// /,}），重入 trigger-release.sh 重试: $tag"
    else
        log "发现新 release: ${tag}，调用 trigger-release.sh"
    fi

    # 派发账本接线（VAL-BUD-002，observe-first）：计量+记账在下游 trigger-release
    # 调用之前（本通道派发事实在此产生；下游 trigger-release 自行 claim，双记录
    # 分属两 source 是预期对账形态）。守卫式 source 提升到环外（HOOK-F-18）：
    # lib 缺失（sync 漂移窗口）只禁用本次计量记账，禁绝派发即违规。budget rc
    # 恒 0（超限/不可达只 WARN+遥测）；claim rc=2（账本不可用）fail-open 继续派发。
    # HOOK-F-18（BLK-2 修订）：lib 装载环外单次；UUID 生成回环内 per-tag——
    # ledger_claim 以 UUID 为键、键已存在返 1 不记账，环外单 UUID 使同轮
    # 第 2+ tag 丢账。预算窗口（自然日）内 ledger_budget_check 每 tag 各计
    # 一次的语义保留。
    DISPATCH_UUID=$("$PYTHON_BIN" -c 'import uuid; print(uuid.uuid4())' 2>/dev/null || date -u +%Y%m%dT%H%M%SZ)
    if declare -F ledger_budget_check >/dev/null 2>&1; then
        ledger_budget_check "poll-releases" "poll-releases"
    fi
    if declare -F ledger_claim >/dev/null 2>&1; then
        ledger_claim "$DISPATCH_UUID" "poll-releases" "$tag" "release poll ${tag}" "" "poll-releases"
        _ledger_rc=$?
        ledger_append "$DISPATCH_UUID" "$tag" "dispatch_attempted" "source=poll-releases kind=poll-releases"
        if [ "$_ledger_rc" -eq 2 ]; then
            log "WARN: dispatch ledger unavailable, fail-open continue (tag=${tag})"
        fi
    fi

    # 调用既有 trigger-release.sh（锁创建与逐仓派发由其负责）
    if [ -x "$TRIGGER_SCRIPT" ]; then
        "$TRIGGER_SCRIPT" "$tag" "$release_url" "$REPO" >> "$LOG_FILE" 2>&1 || {
            log "WARN: trigger-release.sh 非零退出，错误隔离继续下一个 tag"
        }
    else
        log "ERROR: trigger-release.sh 不存在或不可执行: $TRIGGER_SCRIPT"
    fi
done

log "=== 轮询完成 ==="
exit 0
