#!/bin/bash
# key_revoker.sh — 钥匙一键作废工具（第一阶段硬化 M4 · F11 · VAL-GATE-004）
#
# 两动作（可单选，缺省双动作）：
#   --secret <NAME>   删 repo secret（gh secret delete）→ gh secret list 回读缺席
#   --hook    <NAME>  hooks.json 验签条目退役（整 hook 卸载，webhook file-watcher
#                     自动重载）→ 结构化回读配置缺席＋路由 404
# 作废成功后自动追加双账：本仓 gate ledger 与 key-ledger（append-only）。
#
# 铁律：
#   - fail-loud：钥匙不存在/无资格作废/回读复验失败 → 非零退出码，不写账。
#   - 生产钥匙保护：GUARD_LIST 名单一律拒绝（只盘不动；作废面仅限已裁授权名）。
#   - 零密钥值：全程只记名/位置/元数据，不打印任何值面。
#   - 改配置前先备份（webhook hooks：<file>.<desc>-retention-<date>.bak，mode 600）。
#   - dry-run：打印将执行的动作面，零改动零退出码非零（探针用）。
#
# 退出码：0 成功｜2 用法错｜3 生产钥匙 guard list 拒绝｜4 钥匙不存在（fail-loud）｜
#         5 回读复验失败（作废未生效）｜6 前置条件缺失（gh/文件面）
#
# 用法：
#   scripts/key_revoker.sh --secret REVOCATION_TEST_KEY
#   scripts/key_revoker.sh --hook X-Release-Token
#   scripts/key_revoker.sh --secret NAME --dry-run
#
# 环境变量：GITHUB_REPO（缺省 hdot123/infraro-core）、
#           WEBHOOK_HOOKS_FILE（缺省 ~/.factory/webhook/hooks.json）、
#           WEBHOOK_PROBE_URL（缺省 http://127.0.0.1:5555/hooks/）、
#           GATE_LEDGER_FILE、KEY_LEDGER_FILE（缺省仓内两账路径）。

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GITHUB_REPO="${GITHUB_REPO:-hdot123/infraro-core}"
WEBHOOK_HOOKS_FILE="${WEBHOOK_HOOKS_FILE:-$HOME/.factory/webhook/hooks.json}"
WEBHOOK_PROBE_URL="${WEBHOOK_PROBE_URL:-http://127.0.0.1:5555/hooks/}"
GATE_LEDGER_FILE="${GATE_LEDGER_FILE:-$REPO_ROOT/docs/governance/gate-ledger.md}"
KEY_LEDGER_FILE="${KEY_LEDGER_FILE:-$REPO_ROOT/evidence/hardening-phase1-2026-11-20/key-ledger.md}"

SECRET_NAME=""
HOOK_NAME=""
DRY_RUN=0

usage() { echo "usage: $0 --secret <NAME> | --hook <NAME> [--dry-run]" >&2; exit 2; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        --secret) [[ -n "${2:-}" ]] || usage; SECRET_NAME="$2"; shift 2 ;;
        --hook)   [[ -n "${2:-}" ]] || usage; HOOK_NAME="$2"; shift 2 ;;
        --dry-run) DRY_RUN=1; shift ;;
        *) usage ;;
    esac
done

[[ -n "$SECRET_NAME" || -n "$HOOK_NAME" ]] || usage
[[ -z "$SECRET_NAME" || "$SECRET_NAME" =~ ^[A-Za-z0-9_]+$ ]] || { echo "ERR: secret 名非法（限 [A-Za-z0-9_]）: $SECRET_NAME" >&2; exit 2; }

# 生产钥匙 guard list：只盘不动（mission 呈裁项 A3 面）；工具仅服务已裁授权名
# （牺牲品/僵尸），名单内任何动作一律拒绝。回读资格 = 静态零引用（作废候选前提）。
GUARD_LIST=(DISPATCH_TOKEN MERGE_TOKEN BOARD_TOKEN DISPATCH_STAMP_KEY FACTORY_API_KEY LINEAR_API_KEY GO_GITHUB_RUN_TOKEN WORKER_CI_KEY CCR_READER_TOKEN DROID_REVIEW_RESOLVE_PAT GITHUB_TOKEN)
for guarded in "${GUARD_LIST[@]}"; do
    if [[ "$SECRET_NAME" == "$guarded" ]]; then
        echo "REFUSED: $SECRET_NAME 在役改能力/使用钥匙（guard list，只盘不动）——作废须大哥现批" >&2
        exit 3
    fi
done

now_utc() { date -u +%Y-%m-%dT%H:%M:%SZ; }
TODAY_TAG="$(date -u +%Y%m%d)"
TS="$(now_utc)"
FEATURE_TAG="gate-ledger-revoker"

ledger_append() {
    # $1=ledger 文件 $2=整行条目（append-only：>> 单一写入形态）
    printf '%s\n' "$2" >> "$1"
}

# ---------------------------------------------------------------------------
# 前置条件
# ---------------------------------------------------------------------------
if [[ -n "$SECRET_NAME" ]]; then
    command -v gh >/dev/null 2>&1 || { echo "ERR: gh 不可用" >&2; exit 6; }
fi
if [[ -n "$HOOK_NAME" ]]; then
    [[ -f "$WEBHOOK_HOOKS_FILE" ]] || { echo "ERR: hooks 配置不存在: $WEBHOOK_HOOKS_FILE" >&2; exit 6; }
    command -v curl >/dev/null 2>&1 || { echo "ERR: curl 不可用" >&2; exit 6; }
fi

# ---------------------------------------------------------------------------
# 动作一：repo secret 删除
# ---------------------------------------------------------------------------
revoke_secret() {
    local name="$1"
    echo "== [secret] $name 作废开始 $(now_utc) =="

    # G06: 单次 list 快照复用给存在性与 fail-loud 计数（2→1 次调用）。
    # NF 过滤空行语义原样保留（gh 输出无表头行）。
    local pre_list
    pre_list="$(mktemp)"
    # `|| true` 保留旧管道语义：gh 自身失败时 grep 缺席 → FAIL-LOUD（退出码 4），
    # 不让 set -e 提前吞掉判词（key revoker contract 锁 FAIL-LOUD in stderr）。
    gh secret list -R "$GITHUB_REPO" > "$pre_list" || true
    local pre_count
    pre_count="$(awk 'NF' "$pre_list" | wc -l | tr -d ' ')"
    if ! awk 'NF{print $1}' "$pre_list" | grep -Fxq "$name"; then
        echo "FAIL-LOUD: $name 不在 ${pre_count} 把在册名单中——无对象可作废（退出码 4）" >&2
        rm -f "$pre_list"
        exit 4
    fi
    rm -f "$pre_list"
    echo "PRE: $name 在册确认（作废候选：静态零引用）"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "DRY-RUN: 将执行 gh secret delete $name -R $GITHUB_REPO ＋ 回读缺席 ＋ 双账追加"
        return 0
    fi

    gh secret delete "$name" -R "$GITHUB_REPO"
    echo "ACT: gh secret delete 完成"

    # 回读验证：即刻缺席（GitHub list 面存在短暂传播迟滞——有界重试 3 次×2s，
    # 重试耗尽仍现身才判作废未生效）。G06: 每次回读快照复用给最终计数（≤2 次调用）。
    local attempt readback_list
    readback_list="$(mktemp)"
    for attempt in 1 2 3; do
        gh secret list -R "$GITHUB_REPO" > "$readback_list"
        if awk 'NF{print $1}' "$readback_list" | grep -Fxq "$name"; then
            if [[ "$attempt" -lt 3 ]]; then
                echo "READBACK-WAIT: 第 $attempt 次回读仍在册（list 传播迟滞候选），2s 后重试"
                sleep 2
                continue
            fi
            echo "READBACK-FAIL: $name 删除后 3 次回读均在册——作废未生效" >&2
            rm -f "$readback_list"
            exit 5
        fi
        break
    done
    local count
    count="$(awk 'NF' "$readback_list" | wc -l | tr -d ' ')"
    rm -f "$readback_list"
    echo "READBACK: $name 缺席确认（在册 $count 把）"

    # 双账追加（append-only；钥匙静态状态由台账 feature 同批收口）。
    # 注意：$VAR 直接邻接全角字符时必须 ${VAR} 花括号定界——部分 bash/locale
    # 会把后续全角字节吞进变量名（set -u 下即 unbound 崩溃，牺牲品链实证）。
    ledger_append "$KEY_LEDGER_FILE" \
        "- ${TS}｜revoke-executed｜${name}（repo secret，牺牲品/授权作废面）｜scripts/key_revoker.sh --secret ${name}（gh secret delete -R ${GITHUB_REPO}）｜回读：gh secret list 即刻缺席（在册 ${count} 把）｜$FEATURE_TAG"
    ledger_append "$GATE_LEDGER_FILE" \
        "- ${TS}｜key-revoke｜${FEATURE_TAG}（scripts/key_revoker.sh）｜钥匙面：${name} repo secret｜一键作废执行；回读 gh secret list 缺席（在册 ${count} 把）；动作细节见 key-ledger 同秒条目｜evidence：key-ledger.md ${TS} 行"
    echo "LEDGER: key-ledger ＋ gate-ledger 各追一条（revoke-executed）"
}

# ---------------------------------------------------------------------------
# 动作二：hooks.json 验签条目退役
# ---------------------------------------------------------------------------
revoke_hook() {
    local name="$1"
    echo "== [hook] $name 退役开始 $(now_utc) =="

    [[ -f "$WEBHOOK_HOOKS_FILE" ]] || { echo "ERR: hooks 配置不存在" >&2; exit 6; }

    # 结构化探针：hook id 级匹配（零值面——只比对 id 字段名）
    local hit
    hit="$(python3 - "$WEBHOOK_HOOKS_FILE" "$name" <<'PYEOF'
import json, sys
hooks = json.load(open(sys.argv[1]))
print("present" if any(h.get("id") == sys.argv[2] for h in hooks) else "absent")
PYEOF
)"
    if [[ "$hit" != "present" ]]; then
        echo "FAIL-LOUD: hook id $name 不在 hooks 配置（$(python3 -c "import json,sys;print(len(json.load(open(sys.argv[1]))))" "$WEBHOOK_HOOKS_FILE") 条）——无对象可退役（退出码 4）" >&2
        exit 4
    fi
    echo "PRE: hook id $name 在册确认"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "DRY-RUN: 将备份 $WEBHOOK_HOOKS_FILE → *.retention-$TODAY_TAG.bak (600) → 结构化卸载该 hook → 回读配置缺席＋路由 404 → 双账追加"
        return 0
    fi

    local backup="$WEBHOOK_HOOKS_FILE.pre-hook-retention-$TODAY_TAG.bak"
    cp "$WEBHOOK_HOOKS_FILE" "$backup"
    chmod 600 "$backup"
    echo "BACKUP: $backup (mode 600)"

    python3 - "$WEBHOOK_HOOKS_FILE" "$name" <<'PYEOF'
import json, sys
path, name = sys.argv[1], sys.argv[2]
hooks = json.load(open(path))
kept = [h for h in hooks if h.get("id") != name]
assert len(kept) == len(hooks) - 1, "卸载计数异常，拒绝写入"
with open(path, "w") as f:
    json.dump(kept, f, ensure_ascii=False, indent=2)
    f.write("\n")
PYEOF
    echo "ACT: hook id $name 条目卸载（webhook file-watcher 自动重载）"

    # 回读①：结构化配置缺席
    local after
    after="$(python3 - "$WEBHOOK_HOOKS_FILE" "$name" <<'PYEOF'
import json, sys
hooks = json.load(open(sys.argv[1]))
name = sys.argv[2]
hit = any(h.get("id") == name for h in hooks)
print(f"{'present' if hit else 'absent'} total={len(hooks)}")
PYEOF
)"
    if [[ "$after" != absent* ]]; then
        echo "READBACK-FAIL: 配置回读非缺席: $after" >&2
        exit 5
    fi
    echo "READBACK①: 配置缺席确认（${after}）"

    # 回读②：路由 404（webhook 探针语义：退役路由 404，活路由未认证 200）
    local code
    code="$(curl -s -o /dev/null -w '%{http_code}' -X POST "${WEBHOOK_PROBE_URL}${name}")"
    if [[ "$code" != "404" ]]; then
        echo "READBACK-FAIL: 路由探针 HTTP ${code}（期望 404＝已退役；file-watcher 重载可能未完成）" >&2
        exit 5
    fi
    echo "READBACK②: 路由 HTTP 404（退役态）"

    # 双账追加
    ledger_append "$KEY_LEDGER_FILE" \
        "- ${TS}｜retire-executed｜${name}（hooks.json 验签条目）｜scripts/key_revoker.sh --hook ${name}（备份 .pre-hook-retention-${TODAY_TAG}.bak mode 600＋结构化卸载＋file-watcher 重载）｜回读：配置结构化缺席＋路由 HTTP 404｜$FEATURE_TAG"
    ledger_append "$GATE_LEDGER_FILE" \
        "- ${TS}｜key-retire｜${FEATURE_TAG}（scripts/key_revoker.sh）｜Mac 验签面：${name} hooks.json 条目｜一键退役执行；回读配置缺席＋路由 404；动作细节见 key-ledger 同秒条目｜evidence：key-ledger.md ${TS} 行"
    echo "LEDGER: key-ledger ＋ gate-ledger 各追一条（retire-executed）"
}

if [[ -n "$SECRET_NAME" ]]; then
    revoke_secret "$SECRET_NAME"
fi
if [[ -n "$HOOK_NAME" ]]; then
    revoke_hook "$HOOK_NAME"
fi

echo "DONE: 作废链完成 $(now_utc)（exit 0）"
exit 0
