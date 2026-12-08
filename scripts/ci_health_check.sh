#!/usr/bin/env bash
# CI health check: validates infra-core structural integrity
# Three checks: (1) gateway/key module import smoke, (2) ci.yml structure, (3) guard script existence
#
# Usage: bash scripts/ci_health_check.sh
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

ERRORS=0

# ─── Check 1: Gateway/key module import smoke ───
echo "=== Gateway/key module import smoke ==="

# In CI, the package is installed via setup-venv. Locally, we might need to add src to PYTHONPATH.
# Try importing with the package as-is, and if that fails, try with src in PYTHONPATH.
python3 -c "
import sys
from pathlib import Path

# Try importing directly first (works in CI where package is installed)
modules = [
    'infra_core.engine.evolution_scanner',
    'infra_core.engine.evolution_utils',
    'infra_core.engine.evolution_adapters',
    'infra_core.engine.evolution_heartbeat',
    'infra_core.engine.version_sync',
    'infra_core.packs.memory',
]

failed = []
for mod in modules:
    try:
        __import__(mod)
        print(f'✓ {mod}')
    except ImportError as e:
        failed.append((mod, str(e)))

# If all imports failed, try adding src to PYTHONPATH (for local testing)
if len(failed) == len(modules):
    src_path = str(Path('src').resolve())
    sys.path.insert(0, src_path)
    print(f'Retrying with src/ in PYTHONPATH...')
    failed = []
    for mod in modules:
        try:
            __import__(mod)
            print(f'✓ {mod}')
        except Exception as e:
            print(f'✗ {mod}: {e}')
            failed.append(mod)

if failed:
    sys.exit(1)
" || { echo "✗ Module import check failed"; ERRORS=$((ERRORS + 1)); }

if [[ "$ERRORS" -eq 0 ]]; then
    echo "✓ All key modules importable"
fi

# ─── Check 2: ci.yml self-structure validation ───
echo ""
echo "=== CI config integrity check ==="

CI_FILE=".github/workflows/ci.yml"

# 2a. Check ci.yml is non-empty
if [[ ! -s "$CI_FILE" ]]; then
    echo "✗ $CI_FILE is empty or missing"
    ERRORS=$((ERRORS + 1))
else
    echo "✓ $CI_FILE is non-empty"
fi

# 2b+2c. Validate YAML syntax and verify core required jobs in one parse
# （2026-08-29 容量收敛：19 job → 10 job（bundle 化），清单随 ci.yml 同步。
# F-02：语法门与 job 探测共享单次 yaml.safe_load——原形态为 1 次语法解析
# ＋10 个子进程逐 job 重解析全文＝11 次全量解析、12 个解释器启动。
# 负路径输出与原两段形态逐行同构：job 缺席路径先出 syntax-OK 行再报缺席
# 清单；空/缺席键文档补回原因行（原形态 python 直印 stdout，单探针改造
# 时被命令替换吞掉）；jobs: null/非映射走显式诊断分支——不落入语法失败臂
# （`'x' in None` 是 TypeError，报「语法失败」会误导诊断）。）
REQUIRED_JOBS=("pytest" "lint-bundle" "type-bundle" "advisory-bundle" "test-groups" "guards" "integration-tests" "e2e-tests" "health-check" "ci-ok")
if [[ "$ERRORS" -eq 0 ]]; then
    PROBE_OUT=""
    if ! PROBE_OUT=$(python3 -c "
import sys, yaml
with open(sys.argv[1], 'r') as f:
    data = yaml.safe_load(f)
if data is None:
    print('SYNTAXFAIL|YAML parsed as empty/null')
    exit(1)
if not isinstance(data, dict):
    print('SYNTAXFAIL|YAML parsed as non-mapping document: ' + type(data).__name__)
    exit(1)
if 'jobs' not in data:
    print('SYNTAXFAIL|Missing required top-level key: jobs')
    exit(1)
jobs = data.get('jobs', {})
if not isinstance(jobs, dict):
    print('JOBSMAP|jobs is not a mapping: ' + ('null' if jobs is None else type(jobs).__name__))
    exit(1)
missing = [job for job in sys.argv[2].split() if job not in jobs]
if missing:
    print('JOBSMISS|' + ', '.join(missing))
    exit(1)
" "$CI_FILE" "${REQUIRED_JOBS[*]}" 2>/dev/null); then
        case "$PROBE_OUT" in
            JOBSMISS*)
                echo "✓ YAML syntax is valid"
                echo "✗ Missing required jobs: ${PROBE_OUT#JOBSMISS|}"
                ;;
            JOBSMAP*)
                echo "✓ YAML syntax is valid"
                echo "✗ jobs is not a mapping: ${PROBE_OUT#JOBSMAP|}"
                ;;
            *)
                echo "✗ YAML syntax validation failed"
                if [[ -n "${PROBE_OUT#SYNTAXFAIL|}" && "$PROBE_OUT" == SYNTAXFAIL* ]]; then
                    echo "  (${PROBE_OUT#SYNTAXFAIL|})"
                fi
                ;;
        esac
        ERRORS=$((ERRORS + 1))
    else
        echo "✓ YAML syntax is valid"
        echo "✓ Required jobs (10-job bundle set: pytest/lint-bundle/type-bundle/advisory-bundle/test-groups/guards/integration-tests/e2e-tests/health-check/ci-ok) present"
    fi
fi

# ─── Check 3: Guard script 4-piece existence ───
echo ""
echo "=== Guard script existence check ==="

GUARD_SCRIPTS=(
    "scripts/check_boundary.py"
    "scripts/check_doc_classification.py"
    "scripts/check_fix_has_test.py"
    "scripts/check_pr_ref_consistency.py"
)

for script in "${GUARD_SCRIPTS[@]}"; do
    if [[ -f "$script" ]]; then
        echo "✓ $script exists"
    else
        echo "✗ $script missing"
        ERRORS=$((ERRORS + 1))
    fi
done

# ─── Summary ───
echo ""
if [[ "$ERRORS" -gt 0 ]]; then
    echo "✗ CI health check FAILED ($ERRORS error(s))"
    exit 1
fi

echo "✓ CI health check OK"
