#!/usr/bin/env bash
# Repo delivery consistency check: version alignment across release artifacts
# Checks: (1) pyproject version, (2) .release-please-manifest.json,
#         (3) uv.lock root package, (4) src/infra_core/__init__.py __version__
# (latest git tag is a --full-only extra section)
#
# Usage: bash scripts/repo_health_check.sh [--ci|--full]
#   --ci:   Local-only checks (default)
#   --full: Include gh CLI remote checks
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

MODE="ci"
case "${1:-}" in
    --ci)   MODE="ci" ;;
    --full) MODE="full" ;;
    "")     MODE="ci" ;;
    *)      echo "Usage: $0 [--ci|--full]"; exit 2 ;;
esac

ERRORS=0

echo "=== Repo Delivery Consistency Check (${MODE} mode) ==="
echo ""

# ─── Extract version + name from pyproject.toml ───
# Note: Using python tomllib instead of grep+sed for reliability.
# (memory-core used grep+sed due to ubuntu python inline parsing issues,
# but infra-core's CI venv is fresh and reliable.)
# F-03：version 与 name 同一次 tomllib.load 消费（原形态 uv.lock 段二次
# 全量解析同一文件只取 name）——此处缓存到 PYPROJECT_NAME，uv.lock 段复用。
# 值交接不走 eval（repr 是 Python 字面量语义，含单引号值经 bash 双引号展开
# 会执行 $(…)/反引号）：版本两行按 PYPROJECT_VERSION/PYPROJECT_NAME 顺序
# 打印，IFS= read -r 读回（值内反斜杠/引号原样保留）。
PYPROJECT_VALUES=$(python3 -c "
import tomllib
with open('pyproject.toml', 'rb') as f:
    data = tomllib.load(f)
project = data['project']
print(project['version'])
print(project['name'])
")
PYPROJECT_VERSION=$(printf '%s\n' "$PYPROJECT_VALUES" | sed -n '1p')
PYPROJECT_NAME=$(printf '%s\n' "$PYPROJECT_VALUES" | sed -n '2p')

echo "pyproject.toml version: $PYPROJECT_VERSION"

# ─── Check 1: .release-please-manifest.json alignment ───
echo ""
echo "=== .release-please-manifest.json version ==="

if [[ -f ".release-please-manifest.json" ]]; then
    MANIFEST_VERSION=$(python3 -c "
import json
with open('.release-please-manifest.json', 'r') as f:
    data = json.load(f)
# The manifest uses '.' as the key for the root package
print(data.get('.', data.get('infra-core', 'NOT_FOUND')))
")

    echo "Manifest version: $MANIFEST_VERSION"

    if [[ "$PYPROJECT_VERSION" == "$MANIFEST_VERSION" ]]; then
        echo "✓ Versions aligned"
    else
        echo "✗ Version mismatch: pyproject=$PYPROJECT_VERSION manifest=$MANIFEST_VERSION"
        ERRORS=$((ERRORS + 1))
    fi
else
    echo "✗ .release-please-manifest.json not found"
    ERRORS=$((ERRORS + 1))
fi

# ─── Check 1b: uv.lock root package version alignment (INFRA-712) ───
# release-please 的 Release PR 只 bump pyproject.toml 不 relock（PR #136 实证：
# 仅改 manifest/CHANGELOG/pyproject/__init__，uv.lock 根包版本原地踏步），0.7.2
# 漂移即由此而来（PR #163 补救）。本检查把 uv.lock 根包版本纳入交付一致性，
# 漂移在 lint-bundle 即红，不再等到运行时依赖解析失败。
# 解析用 tomllib（uv.lock 是 TOML），根包条目按 pyproject [project].name 匹配，
# 不硬编码包名（重命名包时检查自动跟随）。
echo ""
echo "=== uv.lock root package version ==="

if [[ -f "uv.lock" ]]; then
    # set -e 下命令替换失败会直接退出，用 if ! 包裹转入错误分支
    # （F-03：pyproject 侧复用头部单次解析缓存的 PYPROJECT_NAME，uv.lock
    # 段只解析锁定文件本身；root-name 查找按 pyproject [project].name 动态
    # 来源语义不变）
    if ! UVLOCK_STATUS=$(PYPROJECT_NAME="$PYPROJECT_NAME" python3 -c "
import json, os, sys, tomllib

with open('uv.lock', 'rb') as f:
    lock = tomllib.load(f)

root = next((p for p in lock.get('package', []) if p.get('name') == os.environ['PYPROJECT_NAME']), None)
if root is None:
    print(json.dumps({'error': f'root package {os.environ[\"PYPROJECT_NAME\"]!r} not found in uv.lock'}))
    sys.exit(1)

print(json.dumps({'name': os.environ['PYPROJECT_NAME'], 'version': root['version']}))
"); then
        echo "✗ Failed to parse uv.lock root package: $UVLOCK_STATUS"
        ERRORS=$((ERRORS + 1))
    else
        UVLOCK_VERSION=$(echo "$UVLOCK_STATUS" | python3 -c "import json,sys; print(json.load(sys.stdin)['version'])")

        if [[ "$PYPROJECT_VERSION" == "$UVLOCK_VERSION" ]]; then
            echo "✓ Versions aligned (root package = $UVLOCK_VERSION)"
        else
            echo "✗ Version mismatch: pyproject=$PYPROJECT_VERSION uv.lock root=$UVLOCK_VERSION"
            echo "  Run 'uv lock' to relock, then commit uv.lock together with pyproject.toml"
            ERRORS=$((ERRORS + 1))
        fi
    fi
else
    echo "⚠ uv.lock not found (skipped; repos without a lockfile are out of scope)"
fi

# ─── Check 1c: src/infra_core/__init__.py __version__ alignment ───
# 第四源（刀9 M-REL S1）：release-please Release PR 会 bump __init__.py 的
# __version__（x-release-please-version 注释行），漂移只查三源会漏掉该面。
# 解析只用正则（python re 模块），禁 import 包——健康检查不得把被测包
# 拉进解释器（src 布局下 import 依赖安装态，且失败模式会与版本漂移混流）。
echo ""
echo "=== src/infra_core/__init__.py __version__ ==="

if [[ -f "src/infra_core/__init__.py" ]]; then
    # set -e 下命令替换失败会直接退出，用 if ! 包裹转入错误分支
    if ! INIT_VERSION=$(python3 -c "
import re
with open('src/infra_core/__init__.py', 'r', encoding='utf-8') as f:
    text = f.read()
match = re.search(r'^__version__\s*=\s*\"([^\"]+)\"', text, flags=re.MULTILINE)
if match is None:
    raise SystemExit(1)
print(match.group(1))
"); then
        echo "✗ Failed to parse __version__ from src/infra_core/__init__.py"
        ERRORS=$((ERRORS + 1))
    else
        if [[ "$PYPROJECT_VERSION" == "$INIT_VERSION" ]]; then
            echo "✓ Versions aligned (__version__ = $INIT_VERSION)"
        else
            echo "✗ Version mismatch: pyproject=$PYPROJECT_VERSION __init__=$INIT_VERSION"
            ERRORS=$((ERRORS + 1))
        fi
    fi
else
    echo "⚠ src/infra_core/__init__.py not found (skipped; repos without the package init are out of scope)"
fi

# ─── Check 2 (FULL only): Latest tag alignment ───
if [[ "$MODE" == "full" ]]; then
    echo ""
    echo "=== Latest git tag alignment ==="

    LATEST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || echo "")

    if [[ -z "$LATEST_TAG" ]]; then
        echo "⚠ No git tags found (first release pending)"
    else
        # Strip leading 'v' if present
        TAG_VERSION="${LATEST_TAG#v}"
        echo "Latest tag: $LATEST_TAG (version: $TAG_VERSION)"

        if [[ "$PYPROJECT_VERSION" == "$TAG_VERSION" ]]; then
            echo "✓ Tag aligned with pyproject"
        else
            echo "⚠ Tag mismatch: pyproject=$PYPROJECT_VERSION tag=$TAG_VERSION"
            echo "  (This is expected if release-please hasn't run yet)"
        fi
    fi
fi

# ─── Summary ───
echo ""
if [[ "$ERRORS" -gt 0 ]]; then
    echo "✗ Repo consistency check FAILED ($ERRORS error(s))"
    exit 1
fi

echo "✓ Repo consistency check OK"
