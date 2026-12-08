"""刀7-A M-HEAL T-HEAL-1/T-HEAL-2：探测稳韧层执行型矩阵 + 内联函数字节一致锁。

T-HEAL-1（执行型矩阵，死法①四面注入）：TLS 瞬断（假 gh stderr 含
`TLS handshake timeout`、rc=1）注入四面探测点（watchdog guardrails 双探测 /
quota-sweep 双探测 / handlers 两 handler GET 采集 / sentinel pr-list 裸探测），
逐面断言「出口=0 或设计内降级」（::warning:: + WATCHDOG_MODE=skip / continue
熔断 / 空采集 / 空 decisions），且负断言成立（F2 防线：探测全败零
rerun/cancel/rerun-failed-jobs POST 调用）。伴随格：provider 竞态健康格
（假 gh rc=0 最小可用响应）四面出口=0（现网即绿、非先红格——先红格是
TLS 注入格）。

T-HEAL-2（静态字节一致锁）：五处内联 retry_gh_api_soft 函数体（watchdog
guardrails/sweep 两副本 + handlers 两副本 + sentinel 一副本）行序列逐字节
相等（行首缩进归一），防副本漂移；POST 类调用零 retry 包裹形状专项自查；
:321 ASSOC_PR jq `.pull_requests[0].number` 字面形态保留（contract :188-190
同面，禁改写为 `(.pull_requests // [])` 形）。

执行纪律（R8）：GH_RETRY_SLEEP=0（旋钮置 0 零真实等待）、假 gh 经 PATH
注入、被测 run 块经 yaml.safe_load 只读提取写入 pytest tmp_path（隔离）、
bash 3.2 兼容（无 GNU date 专属依赖面、无关联数组/[[ ]]）。
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.business_policy, pytest.mark.e2e]

REPO_ROOT = Path(__file__).resolve().parent.parent
WATCHDOG_YML = REPO_ROOT / ".github" / "workflows" / "droid-review-watchdog.yml"
HANDLERS_YML = REPO_ROOT / ".github" / "workflows" / "droid-review-watchdog-handlers.yml"
SENTINEL_SH = REPO_ROOT / "scripts" / "droid_absence_sentinel.sh"

RETRY_FN_NAME = "retry_gh_api_soft"
TRANSIENT_RX = "TLS handshake timeout|EOF|timeout|HTTP 5xx"

# 测试假 gh（bash 3.2 兼容）：可编程失败模式。
#   - GH_TLS_FAIL=1：探测面 stderr 打 TLS handshake timeout、rc=1（先红注入
#     格）。sweep 分页列举（args 含 status=failure）与健康模式同响应（空
#     窗口）——TLS 格的 FAILED_RUNS 由测试经 preset_line 预置注入，走
#     「3 个 run 探测全败」路径触发熔断（分页失败降级是既有面，非本单触面）
#   - 默认健康模式：按探测子命令返回最小可用响应（provider 竞态伴随格）
#   - 旗形硬化（刀7-A1 R1）：镜像真 gh 语义——gh api 面拒收 pr 子命令与
#     --repo/--state/--limit/--json/-e 旗（usage 错误 rc=1、零请求），
#     --jq 恒吃恰一参数（多位置参数拒收）；合法 repos/ 路径形全放行
#   - 全部调用参数逐行记录 GH_CALL_LOG（-X POST 面负断言）；失败调用另记
#     GH_FAIL_LOG_ONLY（探测失败次数对账：每探测恰 3 次尝试）
FAKE_GH = r"""#!/bin/bash
# 刀7-A T-HEAL-1 测试假 gh（测试基础设施，非生产面）
LOG="${GH_CALL_LOG:?GH_CALL_LOG unset}"
# ---- 旗形硬化（刀7-A1 R1）：gh api 面镜像真 gh 语义拒收非法旗形 ----
# 真 gh 实录：`gh api pr list --repo x` → "unknown flag: --repo" rc=1 零请求；
# `gh api X --jq -e 'prog'` → -e 被 --jq 吞成 jq 值、prog 溢出成第二位置
# 参数 → "accepts 1 arg(s), received 2" rc=1。拒收发生在 GH_CALL_LOG 记录前
# （真 gh 零请求发出，被拒调用不得进调用日志）。
if [ "$1" = "api" ]; then
  shift
  positional=0
  prev_flag=""
  for arg in "$@"; do
    if [ -n "$prev_flag" ]; then
      # 旗值参数（--jq/-X/--input… 的值）：既非旗也非位置参数
      prev_flag=""
      continue
    fi
    case "$arg" in
      --repo|--state|--limit|--json|-e)
        echo "gh: unknown flag: $arg" >&2
        echo "Usage: gh api <endpoint> [flags]" >&2
        exit 1
        ;;
    esac
    case "$arg" in
      -X|--method|--input|--jq|-H|--header|-F|--field|--raw-field|--cache)
        prev_flag="$arg"
        continue
        ;;
    esac
    case "$arg" in
      -*) ;; # 其余旗（--paginate 等）放行
      *) positional=$((positional + 1)) ;;
    esac
  done
  # pr 子命令形（gh api 面首位置参数非 URL 路径——真 gh 无此子命令面）
  case "${1:-}" in
    pr|pr\ *)
      echo "gh: unknown command \"pr\" for \"gh api\"" >&2
      exit 1
      ;;
  esac
  # gh api 恒吃恰一位置参数（endpoint）
  if [ "$positional" -ne 1 ]; then
    echo "gh: accepts 1 arg(s), received $positional" >&2
    exit 1
  fi
fi
printf '%s\n' "$*" >>"$LOG"
if [ "${GH_TLS_FAIL:-0}" = "1" ]; then
  case "$*" in
    *status=failure*) ;;
    *)
      echo "gh: tls: failed to connect: TLS handshake timeout" >&2
      if [ -n "${GH_FAIL_LOG_ONLY:-}" ]; then
        printf '%s\n' "$*" >>"${GH_FAIL_LOG_ONLY}"
      fi
      exit 1
      ;;
  esac
fi
case "$*" in
  *.pull_requests\ \|\ length*) echo '0' ;;
  *pull_requests\[0\]*)
    # GH_FAKE_NO_PR=1：关联 PR 探测回空（// empty → 空输出，no-PR 健康格）
    if [ "${GH_FAKE_NO_PR:-0}" != "1" ]; then echo '271'; fi
    ;;
  *--jq\ .state*) echo 'open' ;;
  *run_attempt*) echo '1' ;;
  *updated_at*) echo '2026-11-18T00:00:00Z' ;;
  *head_sha=*status=in_progress*) ;;
  *head_sha=*status=queued*) ;;
  *status=failure*) echo '{"total_count":0,"workflow_runs":[]}' ;;
  *) echo '[]' ;;
esac
exit 0
"""

# 测试件自足 date 垫片（刀7-A1 R5 / INC-2026-11-18-A2）：GNU `date -u -d`
# 在 Darwin illegal option（Mac 裸跑 2 格红实证）——测试件 tmp bin 内
# 注入双形态包装器（GNU -d / BSD -j -f 各走各的形，自足、零外部 gdate）。
# 优先注入 PATH，被测 run 块与 sentinel tick 里的 date 调用全部走垫片：
#   - `date -u -d "<spec>" +%s`：RFC3339 时戳 → 自算 epoch（线性公式）；
#     相对窗（"N hours ago"）→ 固定时戳（形态断言不受绝对值影响）
#   - 非 -d 形（含 BSD -j -f 与裸 +%s/%Y…）：透传真实 date（垫片只兜 GNU
#     专属面，透传形两平台皆合法）
FAKE_DATE = r"""#!/bin/bash
# 刀7-A1 date 垫片：GNU/BSD 双形态自足（测试基础设施，非生产面）
# 真实 date 定位：垫片经 PATH 注入后自身即 PATH 首位 date——透传必须排除
# 自身目录（$0 所在目录）扫 PATH 找真实 date，否则 exec date 无限自递归。
self_dir=$(dirname "$0")
real_date=""
ifs_old="$IFS"
IFS=:
for d in $PATH; do
  IFS="$ifs_old"
  [ -z "$d" ] && d=.
  [ "$d" = "$self_dir" ] && continue
  if [ -x "$d/date" ]; then
    real_date="$d/date"
    break
  fi
done
IFS="$ifs_old"
if [ -z "$real_date" ]; then
  echo "fake-date: real date not found on PATH (self=$self_dir)" >&2
  exit 1
fi
args=("$@")
has_dash_d=0
for a in "${args[@]}"; do
  [ "$a" = "-d" ] && has_dash_d=1
done
if [ "$has_dash_d" != "1" ]; then
  # 非 GNU -d 形：透传真实 date（BSD -j -f / 裸格式面在两平台宿主 date 皆合法）
  exec "$real_date" "$@"
fi
# GNU 形：拆出 -d 的 spec 与其余旗/格式参数
spec=""
skip=0
for a in "${args[@]}"; do
  if [ "$skip" = "1" ]; then spec="$a"; skip=0; continue; fi
  if [ "$a" = "-d" ]; then skip=1; continue; fi
done
case "$spec" in
  *hours\ ago|*hour\ ago)
    # 仅 sweep CUTOFF 用（输出形态断言不受绝对值影响）
    echo "2026-11-18T00:00:00Z"
    exit 0
    ;;
  [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z)
    # RFC3339 时戳 → epoch：2001-01-01Z=978307200 基准线性公式
    # （天数 = 整年×365 + 闰日 yy/4 + 月累计 + 日-1；被测面只有 2020s 时戳，
    # 2001-2099 窗内公式精确）
    y="${spec:0:4}"; mo="${spec:5:2}"; d="${spec:8:2}"
    h="${spec:11:2}"; mi="${spec:14:2}"; s="${spec:17:2}"
    yy=$((y - 2001))
    leaps=$((yy / 4))
    case "$mo" in
      01) mc=0;; 02) mc=31;; 03) mc=59;; 04) mc=90;; 05) mc=120;;
      06) mc=151;; 07) mc=181;; 08) mc=212;; 09) mc=243;; 10) mc=273;;
      11) mc=304;; 12) mc=334;; *) mc=0;;
    esac
    is_leap=$(( (y % 4 == 0 && y % 100 != 0) || y % 400 == 0 ))
    if [ "$is_leap" = "1" ] && [ "$mo" -gt 2 ]; then
      mc=$((mc + 1))
    fi
    echo $(( (yy * 365 + leaps + mc + d - 1) * 86400 + h * 3600 + mi * 60 + s + 978307200 ))
    exit 0
    ;;
  *)
    # 未预期 spec：硬红（防静默假绿）
    echo "fake-date: unhandled -d spec: $spec" >&2
    exit 1
    ;;
esac
"""


def _load_yml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _job(data: dict, name: str) -> dict:
    assert name in data["jobs"], f"job {name} 缺失"
    return data["jobs"][name]


def _run_block_by_name(job: dict, keyword: str) -> str:
    """按 step name 子串取 run 块（内容锚选择器，禁行号锚；大小写不敏感）。"""
    for step in job.get("steps") or []:
        if keyword.lower() in str(step.get("name", "")).lower() and isinstance(
            step.get("run"), str
        ):
            return step["run"]
    raise AssertionError(f"job 无 name 含 {keyword!r} 的 run step")


def _sweep_run_block(data: dict) -> str:
    steps = _job(data, "quota-sweep")["steps"]
    runs = [s["run"] for s in steps if isinstance(s.get("run"), str)]
    assert runs, "quota-sweep 无 run step"
    return runs[0]


def _watchdog_guardrails_block() -> str:
    data = _load_yml(WATCHDOG_YML)
    return _run_block_by_name(_job(data, "self-heal-rerun"), "Guardrails")


def _watchdog_sweep_block() -> str:
    return _sweep_run_block(_load_yml(WATCHDOG_YML))


def _handlers_self_heal_block() -> str:
    data = _load_yml(HANDLERS_YML)
    return _run_block_by_name(_job(data, "self-heal-rerun"), "rerun")


def _handlers_cancel_block() -> str:
    data = _load_yml(HANDLERS_YML)
    return _run_block_by_name(_job(data, "cancel-on-ci-fail"), "Cancel")


def _extract_function(source: str, name: str = RETRY_FN_NAME) -> list[str]:
    """按花括号配平抽取内联函数定义行序列（内容锚，禁行号锚）。

    配平从函数头行起算：头行自身开 1 个 `{`；尾行取到「累计深度归 0」的
    行（`}` 单行）。判据正则里的 `5xx` 等字面不干扰（行内无花括号）。
    """
    lines = source.splitlines()
    start = None
    depth = 0
    for i, ln in enumerate(lines):
        if start is None:
            if ln.strip().startswith(f"{name}() {{"):
                start = i
                depth = ln.count("{") - ln.count("}")
            continue
        depth += ln.count("{") - ln.count("}")
        if depth == 0:
            return lines[start : i + 1]
    raise AssertionError(f"未在源文本中抽取到 {name} 函数体（花括号配平失败）")


def _canonical_fn_lines(source: str) -> list[str]:
    return [ln.strip() for ln in _extract_function(source)]


def _write_fake_gh_bin(tmp_path: Path) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True)
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    # INC-2026-11-18-A2（R5）：tmp bin 内 date 垫片优先注入 PATH——被测
    # run 块的 GNU `date -u -d` 面（sweep CUTOFF/AGE_SEC）在 BSD date 宿主
    # 上也恒可跑（Mac 裸跑 14 passed；零外部 gdate 依赖）。
    dt = bin_dir / "date"
    dt.write_text(FAKE_DATE, encoding="utf-8")
    dt.chmod(0o755)
    return bin_dir


def _run_extracted_script(
    tmp_path: Path,
    script_body: str,
    *,
    append_line: str | None = None,
    env_extra: dict[str, str] | None = None,
    preset_line: str | None = None,
) -> dict:
    """T-HEAL-1 执行器：run 块 → 隔离脚本 → PATH 注入假 gh → bash 执行。

    append_line 注入脚本顶（GH_TLS_FAIL 开关等）；preset_line 注入
    `if [ -z "$FAILED_RUNS" ]` 空检之前（sweep FAILED_RUNS 预置非空——
    早于空检会被 Nothing-to-do 分支拦下、晚于归一化会被覆写）。
    返回 {returncode, stdout, stderr, call_log, fail_log, env_file}。
    """
    script = tmp_path / "extracted-run-block.sh"
    body = script_body
    if append_line is not None:
        body = append_line + "\n" + body
    if preset_line is not None:
        # 注入点：FAILED_RUNS 归一化之后、`if [ -z "$FAILED_RUNS" ]` 空检之前
        # ——晚了会被空检拦进 Nothing-to-do 分支，绕开 run 循环。
        marker = 'if [ -z "$FAILED_RUNS" ]; then'
        assert marker in body, "preset_line 注入点缺失（sweep 空检锚漂移）"
        body = body.replace(marker, preset_line + "\n" + marker, 1)
    script.write_text(body, encoding="utf-8")
    bin_dir = _write_fake_gh_bin(tmp_path)
    call_log = tmp_path / "gh-call.log"
    fail_log = tmp_path / "gh-fail.log"
    env_file = tmp_path / "github_env.out"
    call_log.write_text("", encoding="utf-8")
    fail_log.write_text("", encoding="utf-8")
    env: dict[str, str] = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
        "GH_RETRY_SLEEP": "0",
        "GH_CALL_LOG": str(call_log),
        "GH_FAIL_LOG_ONLY": str(fail_log),
        "GITHUB_ENV": str(env_file),
    }
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        ["bash", str(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    calls = [ln for ln in call_log.read_text(encoding="utf-8").splitlines() if ln]
    fails = [ln for ln in fail_log.read_text(encoding="utf-8").splitlines() if ln]
    env_written = env_file.read_text(encoding="utf-8") if env_file.exists() else ""
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "calls": calls,
        "fails": fails,
        "env_written": env_written,
    }


def _assert_zero_post(result: dict, context: str) -> None:
    """F2 防线负断言：探测全败场景零 -X POST（rerun/cancel/rerun-failed-jobs）。"""
    post_calls = [c for c in result["calls"] if "-X POST" in c]
    assert post_calls == [], f"{context}: 探测全败仍出现 POST 调用（fail-open 回归）：{post_calls}"
    for forbidden in ("rerun-failed-jobs", "/rerun", "/cancel"):
        assert not any(forbidden in c for c in result["calls"]), (
            f"{context}: 探测全败仍出现 {forbidden} API 调用（零重试零包裹红线）"
        )


class TestHealProbeTlsInjectionMatrix:
    """T-HEAL-1：四面 × TLS 注入（先红格）＋ provider 竞态健康格（伴随格）。"""

    # ------------------------------------------------------------------
    # 面 1：watchdog self-heal-rerun guardrails 步（G3 :321/:323 双探测）
    # ------------------------------------------------------------------
    def test_guardrails_tls_exhaustion_degrades_to_skip(self, tmp_path):
        """:321/:323 注入全败 → ::warning:: + WATCHDOG_MODE=skip（禁 proceeding）。

        F2 防线：空 ASSOC_PR 若走 proceeding 继续 rerun = fail-open；
        本格锁定探测失败哨兵降级 skip，且零 POST、双探测各恰 3 次尝试。
        """
        result = _run_extracted_script(
            tmp_path,
            _watchdog_guardrails_block(),
            append_line="GH_TLS_FAIL=1; export GH_TLS_FAIL",
            env_extra={
                "KILL_SWITCH": "disabled",
                "DRY_RUN": "false",
                "REPO": "org/repo",
                "RUN_ID": "123",
            },
        )
        assert result["returncode"] == 0, (
            f"guardrails TLS 注入格出口非 0（裸 exit 1 红即死法①复现）：{result['stderr']}"
        )
        assert "WATCHDOG_MODE=skip" in result["env_written"], (
            "GITHUB_ENV 未落 WATCHDOG_MODE=skip（降级哨兵缺失）"
        )
        assert "proceeding" not in result["stdout"], (
            "全败场景仍走 proceeding 分支（F2 fail-open 回归）"
        )
        assert "::warning::" in result["stdout"], "全败场景缺 ::warning:: 降级标记"
        _assert_zero_post(result, "guardrails")
        # 双探测 × 3 次尝试（工单契约：共 3 次尝试；GH_RETRY_SLEEP=0 零等待）
        assert len(result["fails"]) == 6, (
            f"guardrails 双探测失败调用数应=6（2 探测 × 3 次尝试），实际 {len(result['fails'])}"
        )

    def test_guardrails_healthy_open_pr_proceeds(self, tmp_path):
        """伴随格（非先红格）：探测健康 rc=0（关联 open PR #271）→ proceeding 正常推进。"""
        result = _run_extracted_script(
            tmp_path,
            _watchdog_guardrails_block(),
            env_extra={
                "KILL_SWITCH": "disabled",
                "DRY_RUN": "false",
                "REPO": "org/repo",
                "RUN_ID": "123",
            },
        )
        assert result["returncode"] == 0, result["stderr"]
        assert (
            "proceeding" not in result["stdout"] or "belongs to open PR #271" in (result["stdout"])
        )
        assert "belongs to open PR #271" in result["stdout"], (
            "健康格未读出关联 PR（jq 字面提取面断裂）"
        )
        _assert_zero_post(result, "guardrails-healthy")

    def test_guardrails_no_pr_branch_push_proceeds(self, tmp_path):
        """刀7-A1 新格：无关联 PR（branch push run）健康路径 → proceeding 可达。

        fake gh 返回 pull_requests 空（ASSOC_PR 空＋length=0）→ 走 proceeding
        分支（branch push run 文案）、WATCHDOG_MODE 正常落 env（非 skip）、
        零伪 TLS 警告（::warning::）——旧 `-e` 非法形在此格恒降级 skip 的
        假阴性由 R1 垫片硬化＋本格共同锁死（再出货即红）。
        """
        result = _run_extracted_script(
            tmp_path,
            _watchdog_guardrails_block(),
            env_extra={
                "KILL_SWITCH": "disabled",
                "DRY_RUN": "false",
                "REPO": "org/repo",
                "RUN_ID": "123",
                "GH_FAKE_NO_PR": "1",
            },
        )
        assert result["returncode"] == 0, result["stderr"]
        assert "proceeding" in result["stdout"], (
            f"无 PR 健康路径未达 proceeding 分支（修复断裂复现）：{result['stdout']!r}"
        )
        assert "WATCHDOG_MODE=skip" not in result["env_written"], (
            "无 PR 健康路径误落 skip（伪 TLS 警告降级）"
        )
        assert "::warning::" not in result["stdout"], "健康路径出现伪 TLS 警告"
        assert "WATCHDOG_MODE=" in result["env_written"], "WATCHDOG_MODE 未正常落 env"
        _assert_zero_post(result, "guardrails-no-pr-healthy")

    # ------------------------------------------------------------------
    # 面 2：watchdog quota-sweep 步（:697/:703 双探测 + 连续全败熔断）
    # ------------------------------------------------------------------
    def test_sweep_tls_exhaustion_breaker_degrades_exit_zero(self, tmp_path):
        """3 个 run 探测全败 → 熔断 ::warning:: 降级 exit 0；禁 ATTEMPT=0 误判；零 POST。"""
        result = _run_extracted_script(
            tmp_path,
            _watchdog_sweep_block(),
            append_line="GH_TLS_FAIL=1; export GH_TLS_FAIL",
            env_extra={
                "KILL_SWITCH": "disabled",
                "DRY_RUN": "false",
                "QUOTA_SCAN_WINDOW_HOURS": "6",
                "QUOTA_RECOVERY_WINDOW_SECONDS": "1800",
                "WATCHDOG_MAX_ATTEMPT": "3",
                "MAX_PAGES": "2",
                "EVENT_NAME": "schedule",
                "REPO": "org/repo",
            },
            # FAILED_RUNS 预置非空（3 个 run——恰触发连续全败熔断阈）
            preset_line="FAILED_RUNS='999\n998\n997'",
        )
        assert result["returncode"] == 0, (
            f"sweep TLS 注入格出口非 0（熔断降级断裂，死法①复现）：{result['stderr']}"
        )
        assert "consecutive" in result["stdout"] and "Aborting sweep" in result["stdout"], (
            "连续全败熔断未触发（缺 Aborting sweep 降级日志）"
        )
        assert "::warning::" in result["stdout"], "熔断缺 ::warning:: 标记"
        _assert_zero_post(result, "quota-sweep")
        # 3 run × 单探测 3 次尝试（首个探测全败即 continue，UPDATED_AT 探测未达）
        assert len(result["fails"]) == 9, (
            f"sweep 3-run 熔断失败调用数应=9，实际 {len(result['fails'])}"
        )

    def test_sweep_healthy_no_failed_runs_green(self, tmp_path):
        """伴随格（非先红格）：健康探测、窗口内零失败 run → sweep 正常收口 exit 0。"""
        result = _run_extracted_script(
            tmp_path,
            _watchdog_sweep_block(),
            env_extra={
                "KILL_SWITCH": "disabled",
                "DRY_RUN": "false",
                "QUOTA_SCAN_WINDOW_HOURS": "6",
                "QUOTA_RECOVERY_WINDOW_SECONDS": "1800",
                "WATCHDOG_MAX_ATTEMPT": "3",
                "MAX_PAGES": "2",
                "EVENT_NAME": "schedule",
                "REPO": "org/repo",
            },
        )
        assert result["returncode"] == 0, result["stderr"]
        assert "No failed Droid Auto Review runs in window" in result["stdout"]
        _assert_zero_post(result, "quota-sweep-healthy")

    # ------------------------------------------------------------------
    # 面 3：handlers 两 handler GET 探测（:96-97 job-log / :131-132 runs/queued）
    # ------------------------------------------------------------------
    def test_self_heal_handler_tls_empty_logs_no_rerun(self, tmp_path):
        """self-heal handler 采集全败 → 空日志走「不匹配特征不 rerun」分支，零 POST。"""
        result = _run_extracted_script(
            tmp_path,
            _handlers_self_heal_block(),
            append_line="GH_TLS_FAIL=1; export GH_TLS_FAIL",
            env_extra={
                "GH_TOKEN": "x",
                "REPO": "org/repo",
                "RUN_ID": "123",
                "RUN_ATTEMPT": "1",
                "MAX_ATTEMPT": "3",
            },
        )
        assert result["returncode"] == 0, (
            f"self-heal handler TLS 注入格出口非 0（死法①复现）：{result['stderr']}"
        )
        assert "No auto-rerun" in result["stdout"], "采集全败未走「不匹配特征不 rerun」分支"
        _assert_zero_post(result, "self-heal-handler")
        assert len(result["fails"]) == 3, (
            f"self-heal 采集探测失败调用数应=3，实际 {len(result['fails'])}"
        )

    def test_self_heal_handler_healthy_green(self, tmp_path):
        """伴随格（非先红格）：健康采集（良性日志）→ 不匹配特征不 rerun，exit 0。"""
        result = _run_extracted_script(
            tmp_path,
            _handlers_self_heal_block(),
            env_extra={
                "GH_TOKEN": "x",
                "REPO": "org/repo",
                "RUN_ID": "123",
                "RUN_ATTEMPT": "1",
                "MAX_ATTEMPT": "3",
            },
        )
        assert result["returncode"] == 0, result["stderr"]
        assert "No auto-rerun" in result["stdout"]
        _assert_zero_post(result, "self-heal-handler-healthy")

    def test_cancel_handler_tls_empty_list_no_cancel(self, tmp_path):
        """cancel handler runs/queued 采集全败 → 空列表零 cancel POST。"""
        result = _run_extracted_script(
            tmp_path,
            _handlers_cancel_block(),
            append_line="GH_TLS_FAIL=1; export GH_TLS_FAIL",
            env_extra={
                "GH_TOKEN": "x",
                "REPO": "org/repo",
                "HEAD_SHA": "abc123",
            },
        )
        assert result["returncode"] == 0, (
            f"cancel handler TLS 注入格出口非 0（死法①复现）：{result['stderr']}"
        )
        assert "Cancelled 0 review run(s)" in result["stdout"], (
            "采集全败未按空列表降级（零 cancel 契约断裂）"
        )
        _assert_zero_post(result, "cancel-handler")
        assert len(result["fails"]) == 6, (
            f"cancel 双列举失败调用数应=6（in_progress/queued × 3 次尝试），实际 {len(result['fails'])}"
        )

    def test_cancel_handler_healthy_green(self, tmp_path):
        """伴随格（非先红格）：健康列举空列表 → 零 cancel，exit 0。"""
        result = _run_extracted_script(
            tmp_path,
            _handlers_cancel_block(),
            env_extra={
                "GH_TOKEN": "x",
                "REPO": "org/repo",
                "HEAD_SHA": "abc123",
            },
        )
        assert result["returncode"] == 0, result["stderr"]
        assert "Cancelled 0 review run(s)" in result["stdout"], (
            f"健康空列表应零 cancel 收口，实际 stdout={result['stdout']!r}"
        )
        _assert_zero_post(result, "cancel-handler-healthy")

    # ------------------------------------------------------------------
    # 面 4：sentinel tick（pr-list 裸探测包裹）
    # ------------------------------------------------------------------
    def test_sentinel_tick_tls_degrades_to_empty_decisions(self, tmp_path):
        """pr-list 探测全败 → log warning + 空 decisions `[]`（不红不误杀）。"""
        script = tmp_path / "sentinel-tick.sh"
        script.write_text(SENTINEL_SH.read_text(encoding="utf-8"), encoding="utf-8")
        bin_dir = _write_fake_gh_bin(tmp_path)
        call_log = tmp_path / "gh-call.log"
        fail_log = tmp_path / "gh-fail.log"
        call_log.write_text("", encoding="utf-8")
        fail_log.write_text("", encoding="utf-8")
        env = {
            **os.environ,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "REPO": "org/repo",
            "GH_RETRY_SLEEP": "0",
            "GH_TLS_FAIL": "1",
            "GH_CALL_LOG": str(call_log),
            "GH_FAIL_LOG_ONLY": str(fail_log),
        }
        proc = subprocess.run(
            ["bash", str(script), "tick"],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        fails = [ln for ln in fail_log.read_text(encoding="utf-8").splitlines() if ln]
        calls = [ln for ln in call_log.read_text(encoding="utf-8").splitlines() if ln]
        assert proc.returncode == 0, (
            f"sentinel TLS 注入格出口非 0（F5 死因码①第四路径复现）：{proc.stderr}"
        )
        assert proc.stdout.strip() == "[]", (
            f"全败场景 decisions 应为空数组 `[]`，实际 stdout={proc.stdout!r}"
        )
        assert "warning" in proc.stderr and "exhausted" in proc.stderr, (
            "全败场景缺 log warning（降级标记缺失）"
        )
        assert not any("-X POST" in c for c in calls), "全败场景出现 POST（check-run 误杀面）"
        assert len(fails) == 3, f"pr-list 探测失败调用数应=3，实际 {len(fails)}"

    def test_sentinel_tick_healthy_green(self, tmp_path):
        """伴随格（非先红格）：健康 pr-list（零 open PR）→ decisions `[]`，exit 0。"""
        script = tmp_path / "sentinel-tick.sh"
        script.write_text(SENTINEL_SH.read_text(encoding="utf-8"), encoding="utf-8")
        bin_dir = _write_fake_gh_bin(tmp_path)
        call_log = tmp_path / "gh-call.log"
        call_log.write_text("", encoding="utf-8")
        env = {
            **os.environ,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "REPO": "org/repo",
            "GH_RETRY_SLEEP": "0",
            "GH_CALL_LOG": str(call_log),
        }
        proc = subprocess.run(
            ["bash", str(script), "tick"],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == "[]", f"健康空仓 decisions 应为 `[]`，实际 {proc.stdout!r}"


class TestHealProbeFunctionBodyByteExact:
    """T-HEAL-2：五处内联函数体逐字节一致锁 + POST 面零包裹 + jq 字面保留。"""

    def _all_five_sources(self) -> list[tuple[str, str]]:
        return [
            ("watchdog-guardrails", _watchdog_guardrails_block()),
            ("watchdog-sweep", _watchdog_sweep_block()),
            ("handlers-self-heal", _handlers_self_heal_block()),
            ("handlers-cancel", _handlers_cancel_block()),
            ("sentinel", SENTINEL_SH.read_text(encoding="utf-8")),
        ]

    def test_five_inline_copies_byte_identical(self):
        """五处内联 retry_gh_api_soft 函数体逐字节一致（行首缩进归一后相等）。"""
        canonical = None
        for label, source in self._all_five_sources():
            lines = _canonical_fn_lines(source)
            assert lines, f"{label}: 未抽取到 {RETRY_FN_NAME} 函数体"
            if canonical is None:
                canonical = lines
                continue
            assert lines == canonical, (
                f"{label}: retry_gh_api_soft 函数体与 watchdog-guardrails 副本漂移"
                f"（T-HEAL-2 字节一致锁；首差异行："
                f"{next((i, a, b) for i, (a, b) in enumerate(zip(canonical, lines)) if a != b)})"
            )

    def test_function_shape_contract(self):
        """函数体关键形状：瞬时判据/退避旋钮/20s 硬顶/3 次尝试/stderr 捕获。"""
        canonical = _canonical_fn_lines(_watchdog_guardrails_block())
        body = "\n".join(canonical)
        assert f"{RETRY_FN_NAME}() {{" in body
        assert TRANSIENT_RX in body, (
            "瞬时错误判据（TLS handshake timeout|EOF|timeout|HTTP 5xx）缺失"
        )
        assert "GH_RETRY_SLEEP" in body, "GH_RETRY_SLEEP 乘数旋钮缺失"
        assert "+ 20" in body, "20s 累计重试预算硬顶缺失"
        assert "-ge 3" in body, "3 次尝试上界缺失"
        assert "mktemp" in body and "2>" in body, "stderr 捕获面（判据匹配载体）缺失"

    def test_post_calls_not_retry_wrapped(self):
        """POST 类零重试零包裹（F10）：任何 gh api -X POST 行不得经 retry 包裹。"""
        for label, source in self._all_five_sources():
            for ln in source.splitlines():
                if "-X POST" in ln:
                    assert RETRY_FN_NAME not in ln, (
                        f"{label}: POST 行被 retry 包裹（重复 rerun 抬 run_attempt 风险）：{ln.strip()}"
                    )

    def test_assoc_pr_jq_literal_preserved(self):
        """:321 ASSOC_PR jq `.pull_requests[0].number // empty` 字面形态保留（contract :188-190 同面）。"""
        block = _watchdog_guardrails_block()
        literal_lines = [
            ln
            for ln in block.splitlines()
            if ".pull_requests[0].number // empty" in ln and "--jq" in ln
        ]
        assert literal_lines, "G3 读取行丢失 .pull_requests[0].number 字面（contract 锁面断裂）"
        assert any(RETRY_FN_NAME in ln for ln in literal_lines), (
            "G3 读取行未经 retry 包裹（稳韧层缺失）"
        )
        # 禁改写为 (.pull_requests // []) 形（工单明令禁改写形态）
        watchdog_text = WATCHDOG_YML.read_text(encoding="utf-8")
        assert "(.pull_requests // [])" not in watchdog_text, (
            "G3 jq 被改写为 (.pull_requests // []) 形（禁改形态回归）"
        )


class TestFakeGhFlagHardening:
    """刀7-A1 R1/R4：垫片旗形硬化——两阻断缺陷的旧调用形必须被拒收。

    锁有效自证（工单红拍复现口径）：垫片硬化后，`pr list --repo ...` 与
    `--jq -e` 两旧形在垫片面 exit 1 且零调用记录——「再出货即红」由
    T-HEAL-1 四面矩阵（旧形会被垫片拒收 → 探测全败 → 降级断言不满足
    健康路径期望）与本专项格（直接锁拒收行为）双面锁死。
    """

    def _run_fake_gh(self, tmp_path: Path, *args: str, env_extra: dict[str, str] | None = None):
        call_idx = len(list(tmp_path.glob("gh-call-*.log"))) + 1
        bin_dir = _write_fake_gh_bin(tmp_path / f"shim-{call_idx}")
        call_log = tmp_path / f"gh-call-{call_idx}.log"
        call_log.write_text("", encoding="utf-8")
        env = {
            **os.environ,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "GH_CALL_LOG": str(call_log),
        }
        if env_extra:
            env.update(env_extra)
        proc = subprocess.run(
            ["bash", str(bin_dir / "gh"), "api", *args],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        calls = [ln for ln in call_log.read_text(encoding="utf-8").splitlines() if ln]
        return proc, calls

    def test_old_form_pr_list_repo_rejected(self, tmp_path):
        """旧形①拒收：`gh api pr list --repo x --state open ...` → usage 错误 exit 1、零调用记录。"""
        proc, calls = self._run_fake_gh(
            tmp_path,
            "pr",
            "list",
            "--repo",
            "org/repo",
            "--state",
            "open",
            "--limit",
            "50",
            "--json",
            "number,headRefOid,labels,updatedAt",
        )
        assert proc.returncode == 1, (
            f"旧形①（pr list --repo 旗形）应被垫片拒收 exit 1，实际 rc={proc.returncode}"
        )
        assert "unknown flag" in proc.stderr or "unknown command" in proc.stderr, (
            f"旧形①拒收缺 usage 错误面：stderr={proc.stderr!r}"
        )
        assert calls == [], f"被拒收调用不得进调用日志（真 gh 零请求）：{calls}"

    def test_old_form_jq_dash_e_rejected(self, tmp_path):
        """旧形②拒收：`gh api X --jq -e '<prog>'` → accepts 1 arg(s) exit 1、零调用记录。"""
        proc, calls = self._run_fake_gh(
            tmp_path,
            "repos/org/repo/actions/runs/123",
            "--jq",
            "-e",
            '.pull_requests | if type == "array" and length > 0 then true else empty end',
        )
        assert proc.returncode == 1, (
            f"旧形②（--jq -e 非法形）应被垫片拒收 exit 1，实际 rc={proc.returncode}"
        )
        assert "accepts 1 arg(s), received 2" in proc.stderr, (
            f"旧形②拒收缺 accepts 1 arg(s) 错误面：stderr={proc.stderr!r}"
        )
        assert calls == [], f"被拒收调用不得进调用日志（真 gh 零请求）：{calls}"

    def test_legal_forms_pass_through(self, tmp_path):
        """合法形零误伤：repos/ 路径＋--jq 单参数＋--paginate 全放行（既有调用格零回归）。"""
        legal_forms = [
            ("repos/org/repo/actions/runs/123", "--jq", ".pull_requests[0].number // empty"),
            ("repos/org/repo/actions/runs/123", "--jq", ".pull_requests | length"),
            ("repos/org/repo/pulls?state=open&per_page=50", "--jq", "[.[] | {number}]"),
            ("repos/org/repo/commits/abc123/check-runs", "--paginate"),
            (
                "repos/org/repo/actions/runs?head_sha=abc&status=in_progress",
                "--paginate",
                "--jq",
                '.workflow_runs[] | select(.name == "Droid Auto Review") | .id',
            ),
            ("repos/org/repo/actions/runs?status=failure&per_page=50&page=1",),
        ]
        for form in legal_forms:
            proc, calls = self._run_fake_gh(tmp_path, *form)
            assert proc.returncode == 0, (
                f"合法形被误拒收（零误伤红线）：{' '.join(form)!r} → rc={proc.returncode}, "
                f"stderr={proc.stderr!r}"
            )
            assert len(calls) == 1, f"合法调用应恰记录一次：{form!r} → {calls}"

    def test_date_shim_self_contained_no_gdate(self):
        """INC-A2 垫片自足：date 垫片可执行体内零外部 gdate 依赖（rg 口径）。"""
        # 判据口径＝垫片可执行体本身（FAKE_DATE 常量）——注释文字不进垫片
        # 体即不影响执行面，垫片体内出现 gdate 才是真依赖（真机无 gdate
        # 即假阴性）。
        assert "gdate" not in FAKE_DATE, (
            "date 垫片引入外部 gdate 依赖（INC-A2 红线：真机无 gdate 即假阴性）"
        )
