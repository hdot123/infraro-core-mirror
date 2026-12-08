#!/bin/bash
# sync-webhook-scripts.sh - 仓库→生产 webhook 脚本同步器（M5 起真源在本仓）
# 流程：备份 → 同步 → 校验（diff + shellcheck）
# 特性：幂等；--check 只读模式；fail-closed（校验失败退出非零，目标不半更新）
#
# 用法：
#   webhook-scripts/sync-webhook-scripts.sh [--check] [--repo-root PATH] [--prod-root PATH]
#
# 环境变量（覆盖默认路径）：
#   REPO_ROOT   - 仓库根目录（默认：git rev-parse --show-toplevel）
#   PROD_ROOT   - 生产目录（默认：~/.factory/webhook/scripts）
#   BACKUP_ROOT - 备份目录（默认：PROD_ROOT/.sync-backups）

set -uo pipefail

# === 参数解析 ===
CHECK_MODE=0
REPO_ROOT="${REPO_ROOT:-}"
PROD_ROOT="${PROD_ROOT:-}"
BACKUP_ROOT="${BACKUP_ROOT:-}"

usage() {
    echo "Usage: $0 [--check] [--repo-root PATH] [--prod-root PATH] [--backup-root PATH]"
    echo ""
    echo "Options:"
    echo "  --check        只读模式：报告差异，不做任何修改"
    echo "  --repo-root    仓库根目录（默认 git rev-parse --show-toplevel）"
    echo "  --prod-root    生产目标目录（默认 ~/.factory/webhook/scripts）"
    echo "  --backup-root  备份目录（默认 PROD_ROOT/.sync-backups）"
    exit 1
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --check)
            CHECK_MODE=1
            shift
            ;;
        --repo-root)
            REPO_ROOT="$2"
            shift 2
            ;;
        --prod-root)
            PROD_ROOT="$2"
            shift 2
            ;;
        --backup-root)
            BACKUP_ROOT="$2"
            shift 2
            ;;
        -h|--help)
            usage
            ;;
        *)
            echo "ERROR: Unknown option: $1" >&2
            usage
            ;;
    esac
done

# === 路径解析 ===
if [[ -z "$REPO_ROOT" ]]; then
    REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || {
        echo "ERROR: Not in a git repository and --repo-root not set" >&2
        exit 1
    }
fi

if [[ -z "$PROD_ROOT" ]]; then
    PROD_ROOT="${HOME}/.factory/webhook/scripts"
fi

if [[ -z "$BACKUP_ROOT" ]]; then
    BACKUP_ROOT="${PROD_ROOT}/.sync-backups"
fi

REPO_WEBHOOK="${REPO_ROOT}/webhook-scripts"
MANIFEST="${REPO_WEBHOOK}/MANIFEST.sh"

# === 日志 ===
log() {
    echo "[sync-webhook] $*"
}

# === 校验前置条件 ===
if [[ ! -d "$REPO_WEBHOOK" ]]; then
    echo "ERROR: Repo webhook-scripts/ not found at ${REPO_WEBHOOK}" >&2
    exit 1
fi

if [[ ! -f "$MANIFEST" ]]; then
    echo "ERROR: MANIFEST.sh not found at ${MANIFEST}" >&2
    exit 1
fi

if [[ ! -d "$PROD_ROOT" ]]; then
    echo "ERROR: Production directory not found at ${PROD_ROOT}" >&2
    exit 1
fi

# === 加载 manifest ===
# 预定义可选数组，防止 MANIFEST 未声明时 set -u 报 unbound variable
CROSS_DIR_MAPPINGS=()
MANAGED_LIB_FILES=()
# shellcheck source=/dev/null disable=SC1091
source "$MANIFEST"

# === F-13: 三清单一次扁平化 ===
# 五个阶段（--check/备份/staging/校验/提交）共用同一「路径对列表」，每阶段
# 单遍遍历 SYNC_ALL 而不是各自遍历三清单——同一文件单阶段最多触达 1 次。
# 条目 4 字段（竖线分隔）：kind|生产目标名|repo 源路径|展示名
# （cross 类展示名=repo_rel -> target，repo 源在仓相对路径，与三清单各自
# 的消息/路径语义逐字一致）。
SYNC_ALL=()
for file in "${MANAGED_FILES[@]}"; do
    SYNC_ALL+=("file|${file}|${REPO_WEBHOOK}/${file}|${file}")
done
for file in "${MANAGED_LIB_FILES[@]:-}"; do
    [ -z "$file" ] && continue
    SYNC_ALL+=("lib|${file}|${REPO_WEBHOOK}/${file}|${file}")
done
for mapping in "${CROSS_DIR_MAPPINGS[@]:-}"; do
    [ -z "$mapping" ] && continue
    repo_rel="${mapping%%:*}"
    target_name="${mapping##*:}"
    SYNC_ALL+=("cross|${target_name}|${REPO_ROOT}/${repo_rel}|${repo_rel} -> ${target_name}")
done

# === 校验函数 ===
# 校验指定路径的脚本文件（.sh: shellcheck + bash -n；.py: py_compile）
validate_file() {
    local filepath="$1"

    if [[ ! -f "$filepath" ]]; then
        return 0
    fi

    case "$filepath" in
        *.py)
            # Python 文件：语法编译校验
            if ! command -v python3 >/dev/null 2>&1; then
                return 1
            fi
            if ! python3 -m py_compile "$filepath" >/dev/null 2>&1; then
                return 1
            fi
            ;;
        *)
            # Shell 文件：shellcheck + bash -n
            # Run shellcheck validation
            if command -v shellcheck >/dev/null 2>&1; then
                if ! shellcheck "$filepath" >/dev/null 2>&1; then
                    return 1
                fi
            fi

            # bash -n 语法校验
            if ! bash -n "$filepath" 2>/dev/null; then
                return 1
            fi
            ;;
    esac

    return 0
}

# === --check 模式 ===
if [[ "$CHECK_MODE" -eq 1 ]]; then
    log "CHECK MODE: comparing repo vs production (read-only)"
    drift_found=0

    # F-13: 单遍遍历扁平清单（主脚本/lib 用 diff -q，跨目录映射用 sha256 对比）
    for entry in "${SYNC_ALL[@]}"; do
        kind="${entry%%|*}"
        rest="${entry#*|}"
        name="${rest%%|*}"
        rest="${rest#*|}"
        repo_file="${rest%%|*}"
        display="${rest#*|}"
        prod_file="${PROD_ROOT}/${name}"

        case "$kind" in
            file) list_name="MANIFEST" ;;
            lib) list_name="MANAGED_LIB_FILES" ;;
            *) list_name="CROSS_DIR_MAPPINGS" ;;
        esac

        if [[ ! -f "$repo_file" ]]; then
            log "ERROR: ${display} listed in ${list_name} but missing from repo"
            drift_found=1
            continue
        fi

        if [[ ! -f "$prod_file" ]]; then
            log "DRIFT: ${display} exists in repo but not in production"
            drift_found=1
            continue
        fi

        if [[ "$kind" == "cross" ]]; then
            repo_sha="$(shasum -a 256 "$repo_file" 2>/dev/null | awk '{print $1}')"
            prod_sha="$(shasum -a 256 "$prod_file" 2>/dev/null | awk '{print $1}')"
            if [[ "$repo_sha" != "$prod_sha" ]]; then
                log "DRIFT: ${display} differs between repo and production (sha256)"
                drift_found=1
            else
                log "OK: ${display} in sync"
            fi
        else
            if ! diff -q "$repo_file" "$prod_file" >/dev/null 2>&1; then
                log "DRIFT: ${display} differs between repo and production"
                drift_found=1
            else
                log "OK: ${display} in sync"
            fi
        fi
    done

    if [[ "$drift_found" -eq 1 ]]; then
        log "CHECK RESULT: drift detected (run without --check to sync)"
        exit 1
    else
        log "CHECK RESULT: all managed files in sync"
        exit 0
    fi
fi

# === 清扫遗留 .sync-tmp-* 临时目录（kill -9 残留防御）===
# 在开始新的同步前，先清理任何遗留的临时目录
if [[ -d "$PROD_ROOT" ]]; then
    orphan_count=0
    for orphan_dir in "$PROD_ROOT"/.sync-tmp-*; do
        if [[ -d "$orphan_dir" ]]; then
            rm -rf "$orphan_dir"
            ((orphan_count++))
        fi
    done
    if [[ $orphan_count -gt 0 ]]; then
        log "Cleaned up $orphan_count orphan .sync-tmp-* director(y/ies)"
    fi
fi

# === 正常同步模式 ===
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"

# Phase 1: 备份
log "Phase 1: Backing up production files"
mkdir -p "$BACKUP_ROOT"

# 为每个受管文件创建带时间戳的备份（.bak.TIMESTAMP 模式）
# F-13: 单遍遍历扁平清单（lib 与 cross 目标的备份语义逐字保留：
# lib 备份前确保子目录存在，主脚本无此步）
for entry in "${SYNC_ALL[@]}"; do
    kind="${entry%%|*}"
    rest="${entry#*|}"
    name="${rest%%|*}"
    prod_file="${PROD_ROOT}/${name}"
    if [[ -f "$prod_file" ]]; then
        backup_file="${BACKUP_ROOT}/${name}.bak.${TIMESTAMP}"
        # 不覆盖已存在的备份（幂等性）
        if [[ -f "$backup_file" ]]; then
            log "  Backup exists: ${name}.bak.${TIMESTAMP}, skipping"
        else
            # 确保备份目录存在（lib/ 子目录文件需要）
            mkdir -p "$(dirname "$backup_file")"
            cp -p "$prod_file" "$backup_file"
            log "  Backed up: ${name} -> ${name}.bak.${TIMESTAMP}"
        fi
    fi
done

# Phase 2: 同步
log "Phase 2: Syncing repo -> production"

# 先同步到临时目录，校验通过后再原子替换
sync_tmp="${PROD_ROOT}/.sync-tmp-${TIMESTAMP}"
mkdir -p "$sync_tmp"

for entry in "${SYNC_ALL[@]}"; do
    kind="${entry%%|*}"
    rest="${entry#*|}"
    name="${rest%%|*}"
    rest="${rest#*|}"
    repo_file="${rest%%|*}"
    display="${rest#*|}"
    case "$kind" in
        file) list_name="MANIFEST" ;;
        lib) list_name="MANAGED_LIB_FILES" ;;
        *) list_name="CROSS_DIR_MAPPINGS" ;;
    esac
    if [[ ! -f "$repo_file" ]]; then
        log "WARN: ${display} listed in ${list_name} but missing from repo, skipping"
        continue
    fi
    # 确保临时目录中有子目录（lib/ 文件需要；mkdir -p 对平铺名是幂等无害操作）
    mkdir -p "${sync_tmp}/$(dirname "$name")"
    cp -p "$repo_file" "${sync_tmp}/${name}"
    log "  Staged: ${display}"
done

# Phase 3: 校验
log "Phase 3: Validating synced files"
validation_ok=1

validate_staged_file() {
    local name="$1"
    local sync_file="${sync_tmp}/${name}"
    if [[ ! -f "$sync_file" ]]; then
        return 0
    fi
    if ! validate_file "$sync_file"; then
        log "FAIL: Validation failed for ${name}"
        validation_ok=0
    else
        log "  PASS: ${name}"
    fi
}

for entry in "${SYNC_ALL[@]}"; do
    rest="${entry#*|}"
    validate_staged_file "${rest%%|*}"
done

# fail-closed: 校验失败 → 清理临时文件，保留备份，退出非零
if [[ "$validation_ok" -eq 0 ]]; then
    log "FAIL: Validation failed — rolling back (production unchanged)"
    rm -rf "$sync_tmp"
    log "Backups preserved in: ${BACKUP_ROOT}"
    exit 1
fi

# 校验通过：原子替换
log "Phase 4: Committing sync (atomic replace)"
commit_staged_file() {
    local name="$1"
    local sync_file="${sync_tmp}/${name}"
    local prod_file="${PROD_ROOT}/${name}"
    if [[ -f "$sync_file" ]]; then
        mv "$sync_file" "$prod_file"
        log "  Committed: ${name}"
    fi
}

for entry in "${SYNC_ALL[@]}"; do
    kind="${entry%%|*}"
    rest="${entry#*|}"
    name="${rest%%|*}"
    if [[ "$kind" == "lib" ]]; then
        # 确保生产目录中有 lib/ 子目录
        mkdir -p "$(dirname "${PROD_ROOT}/${name}")"
    fi
    commit_staged_file "$name"
done

# 清理临时目录
rm -rf "$sync_tmp"

log "Sync complete. Backups in: ${BACKUP_ROOT}"
exit 0
