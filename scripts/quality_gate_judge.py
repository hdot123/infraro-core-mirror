#!/usr/bin/env python3
"""Quality Gate terminal-sampling judge (pipeline cutover · FINAL-PLAN §1.2 / §2 QG).

doc-lane F3 (2026-11-20) semantic upgrade — bounded terminal sampling replaces
the single-shot snapshot that surfaced NOT_READY transition frames as red
(#784 run 44706998700, #490 five false-reds):

* SUCCESS   — all expected peers completed/success (exit 0)
* NOT_READY — wait budget exhausted without every peer terminal; reason
              carries ``PENDING_TIMEOUT`` (exit 1, non-red non-green: the
              workflow maps it to a neutral carrier, never failure)
* FAILURE   — a peer completed non-success (exit 1, real red, judged/blocked
              exactly as before — the wait must never mask true red)

Sampling loop (production defaults): every 30s, budget 570s inside the 10min
job timeout. Transient API errors (api_transient family) are absorbed into the
wait budget; the last transient error is recorded in the PENDING_TIMEOUT
reason. True resolve parse failures stay immediate FAILURE (no budget burned).

PR context adjudicates the doc-lane first (``--lane`` fed by the workflow from
a default-branch-supplied scripts/check_doc_lane.py, same anti-self-judge
supply as the judge itself): a lane PR judges only ``doc-checks``; anything
else — ``full``, corrupt, empty — falls back to the classic surface (fail-safe
toward zero regression for non-lane PRs).

Always prints one machine-readable line::

    QG_RESULT={"outcome":"NOT_READY","reason":"PENDING_TIMEOUT:...","lane":..., ...}

Callers: the workflow maps NOT_READY → neutral carrier (PR leg cancels its own
run; wr leg POSTs a neutral check) while unlock-rerun / sentinel / triage keep
treating NOT_READY as the retryable non-red marker.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

# Surfaces aggregated into the quality-gate check. droid-review is intentionally
# absent (independently required; triggered downstream on QG success).
PR_EXPECTED = ("ci-ok", "substrate-gate-suite", "qa-ok")
PUSH_EXPECTED = ("ci-ok", "substrate-gate-suite")

# doc-lane F3：lane PR 的 peer 集只含 doc-checks（ci.yml 文档确定性检查 job，
# F2 落地）；非 lane PR peer 集比特级不变。载体恰为 lane 字面才进 lane 集；
# 其余（full/损坏/空）fail-safe 回 full 面——doc-checks 不得混入非 lane 集零
# 回归铁则。
LANE_EXPECTED = ("doc-checks",)
LANE_VERDICT = "lane"

# f6b（2026-11-21 E2E 实证）：判定器 --pr 模式的输出行恒带 `` pr=N`` 附加
# 字段（log_verdict details 面），整行恰等匹配致 lane PR 判官探测恒回落
# full、peer 分叉失效。lane 标记改前缀匹配：行首恰为 ``DOC_LANE=lane``
# （词边界，``DOC_LANE=lane-ish`` 不入）即 lane；full/畸形/空输出照回 full
# （非恰 lane 字面不得进 lane 面，doc-checks 不混入非 lane 集）。
LANE_MARKER_RE = re.compile(r"^DOC_LANE=lane(?:\s|$)")

# 终局采样节拍：预算 ≈9.5min（570s），10min job timeout 留安全边际；间隔
# 30s。CLI 可注入秒级测试值（测试不真等）。
WAIT_BUDGET_SECONDS = 570.0
POLL_INTERVAL_SECONDS = 30.0

# 预算耗尽留痕标记（闸1 Q4 裁定）：neutral 收尾的结构化死因前缀；unlock-
# rerun 链（上限 3）与 CI/QA workflow_run 事件链照常补终判。
PENDING_TIMEOUT = "PENDING_TIMEOUT"

RED_CONCLUSIONS = frozenset(
    {
        "failure",
        "timed_out",
        "action_required",
        "neutral",
        "stale",
        "startup_failure",
    }
)

QG_RESULT_PREFIX = "QG_RESULT="

# 瞬时 API 故障标记（死因码③ judge_api_transient_raw_disconnect）：规范化层
# 把 urllib 之外的裸连接故障族（RemoteDisconnected 双继承 http.client.HTTPException
# 与 OSError）一并转 RuntimeError 并携带本标记——fetch/resolve 两路由此区分
# 「网络抖动 → NOT_READY」与「真解析失败 → FAILURE/pr_resolve_error」。
API_TRANSIENT_MARKER = "api_transient"


def _normalize_api_error(prefix: str, exc: Exception) -> RuntimeError:
    """规范化层：HTTPError/URLError/裸连接故障族 → 携标记的 RuntimeError。

    RemoteDisconnected 在 http.client 里同时继承 HTTPException 与 OSError；
    http.client.HTTPException 与裸 OSError（socket 层故障）现网不经捕获裸奔
    上抛 → wr 腿整腿 crash、质量态被伪装成红。统一在此转 RuntimeError。

    分类判据：HTTPError = 拿到了 HTTP 应答（4xx 等确定性 API 回答，不带
    标记）；其余（URLError / 裸连接族）= 未拿到 HTTP 应答的网络态故障，
    一律携 api_transient 标记——resolve 路径据此落 NOT_READY 而非伪装质量红。
    """
    if isinstance(exc, urllib.error.HTTPError):
        body = exc.read().decode("utf-8", errors="replace")
        return RuntimeError(f"{prefix} HTTP {exc.code}: {body[:500]}")
    if isinstance(exc, urllib.error.URLError):
        return RuntimeError(f"{prefix} {API_TRANSIENT_MARKER}: {exc}")
    if isinstance(exc, (http.client.HTTPException, OSError)):
        return RuntimeError(f"{prefix} {API_TRANSIENT_MARKER}: {exc!r}")
    return RuntimeError(f"{prefix} {exc!r}")


def _ensure_normalized(exc: BaseException, prefix: str) -> RuntimeError:
    """调用点兜底：非 RuntimeError 的裸故障族补过一次规范化层。

    正常流里 fetch/resolve 内部已规范化；本层防规范化面被绕过（重构回退）
    时整腿 crash——裸 HTTPException/OSError 兜转携标记 RuntimeError。
    """
    if isinstance(exc, RuntimeError):
        return exc
    if isinstance(exc, (http.client.HTTPException, OSError)):
        return _normalize_api_error(prefix, exc)
    return RuntimeError(f"{prefix} {exc!r}")


def expected_checks_for(
    upstream_event: str,
    lane: str | None = None,
) -> tuple[str, ...]:
    """Peer surface per context.

    pull_request 语境先分叉 lane：恰为 ``lane`` 字面 → 只判 doc-checks；
    其余（full/损坏/None）→ 现行三 surface 零变化。push/wr-push 语境不判
    lane（lane 判定只定义在 PR 语境），qa-ok 仍只存在于 pull_request。
    """
    if upstream_event == "pull_request":
        if lane == LANE_VERDICT:
            return LANE_EXPECTED
        return PR_EXPECTED
    return PUSH_EXPECTED


def _latest_by_name(check_runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per check name: prefer any non-completed run as pending; else latest by id."""
    by_name: dict[str, list[dict[str, Any]]] = {}
    for run in check_runs:
        name = run.get("name")
        if not isinstance(name, str):
            continue
        by_name.setdefault(name, []).append(run)

    latest: dict[str, dict[str, Any]] = {}
    for name, runs in by_name.items():
        pending = [r for r in runs if r.get("status") != "completed"]
        if pending:
            # Any in-flight instance → surface not ready (single-shot).
            pick = max(pending, key=lambda r: int(r.get("id") or 0))
            latest[name] = {
                "status": pick.get("status") or "pending",
                "conclusion": pick.get("conclusion"),
                "id": pick.get("id"),
            }
            continue
        completed = [
            r
            for r in runs
            if r.get("status") == "completed" and r.get("conclusion") not in (None, "cancelled")
        ]
        if completed:
            pick = max(completed, key=lambda r: int(r.get("id") or 0))
            latest[name] = {
                "status": "completed",
                "conclusion": pick.get("conclusion"),
                "id": pick.get("id"),
            }
            continue
        # Only cancelled (or empty conclusion) leftovers → treat as not ready.
        if runs:
            pick = max(runs, key=lambda r: int(r.get("id") or 0))
            latest[name] = {
                "status": pick.get("status") or "completed",
                "conclusion": pick.get("conclusion") or "cancelled",
                "id": pick.get("id"),
            }
    return latest


def judge_gates(
    *,
    expected: tuple[str, ...] | list[str],
    check_runs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Pure judge. Returns a result dict with outcome SUCCESS|NOT_READY|FAILURE.

    NOT_READY ＝「帧非终局」单帧判定（生产路径由 main 的等待预算包住：
    耗尽才落 PENDING_TIMEOUT 留痕）；FAILURE 真红优先于未齐，不被等待掩盖。
    """
    latest = _latest_by_name(check_runs)
    gates: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    not_ready: list[str] = []
    failed: list[str] = []

    for name in expected:
        state = latest.get(name)
        if state is None:
            missing.append(name)
            gates[name] = {"status": "missing", "conclusion": None}
            continue
        status = state.get("status") or "missing"
        conclusion = state.get("conclusion")
        gates[name] = {"status": status, "conclusion": conclusion, "id": state.get("id")}
        if status != "completed":
            not_ready.append(name)
        elif conclusion == "success":
            continue
        elif conclusion in RED_CONCLUSIONS:
            failed.append(name)
        else:
            # cancelled / unknown completed → peer not stably ready
            not_ready.append(name)

    if failed:
        return {
            "outcome": "FAILURE",
            "expected": list(expected),
            "gates": gates,
            "failed": failed,
            "not_ready": not_ready,
            "missing": missing,
        }
    if missing or not_ready:
        return {
            "outcome": "NOT_READY",
            "expected": list(expected),
            "gates": gates,
            "failed": failed,
            "not_ready": not_ready + missing,
            "missing": missing,
        }
    return {
        "outcome": "SUCCESS",
        "expected": list(expected),
        "gates": gates,
        "failed": [],
        "not_ready": [],
        "missing": [],
    }


def fetch_check_runs(repository: str, commit_sha: str, token: str) -> list[dict[str, Any]]:
    """GET /repos/{repo}/commits/{sha}/check-runs (single page, per_page=100)."""
    url = f"https://api.github.com/repos/{repository}/commits/{commit_sha}/check-runs?per_page=100"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "infraro-core-quality-gate-judge",
        },
        method="GET",
    )
    try:
        # Hardcoded api.github.com; no user-controlled scheme (B310 exempt).
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310  # nosec B310
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 — 规范化层单点（含 HTTPError/URLError/裸连接族）
        raise _normalize_api_error("check-runs", exc) from exc
    runs = payload.get("check_runs")
    if not isinstance(runs, list):
        raise RuntimeError("check-runs response missing check_runs array (auth/rate-limit?)")
    return runs


def resolve_pr_number(
    repository: str,
    head_sha: str,
    token: str,
    *,
    hint: str | None = None,
) -> str | None:
    """Stable PR number: event hint first, else commits/{sha}/pulls (never head_branch)."""
    if hint and str(hint).strip().isdigit():
        return str(int(hint))
    url = f"https://api.github.com/repos/{repository}/commits/{head_sha}/pulls"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "infraro-core-quality-gate-judge",
        },
        method="GET",
    )
    try:
        # Hardcoded api.github.com; no user-controlled scheme (B310 exempt).
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310  # nosec B310
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 — 规范化层单点（含 HTTPError/URLError/裸连接族）
        raise _normalize_api_error("commits/pulls", exc) from exc
    if not isinstance(payload, list) or not payload:
        return None
    number = payload[0].get("number")
    return str(number) if number is not None else None


def emit_result(result: dict[str, Any]) -> None:
    line = QG_RESULT_PREFIX + json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    print(line, flush=True)


def outcome_exit_code(outcome: str) -> int:
    return 0 if outcome == "SUCCESS" else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repository", default=os.environ.get("REPOSITORY", ""))
    p.add_argument("--head-sha", default=os.environ.get("HEAD_SHA", ""))
    p.add_argument(
        "--upstream-event",
        default=os.environ.get("UPSTREAM_EVENT", "pull_request"),
        help="Originating workflow_run.event (pull_request|push|...)",
    )
    p.add_argument(
        "--pr-number-hint",
        default=os.environ.get("PR_NUMBER_HINT", ""),
        help="Optional PR number from workflow_run.pull_requests[0]",
    )
    p.add_argument(
        "--resolve-pr",
        action="store_true",
        help="Resolve/confirm PR number (required for pull_request upstream)",
    )
    p.add_argument(
        "--token",
        default=os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "",
    )
    p.add_argument(
        "--check-runs-json",
        default="",
        help="Optional path to fixture JSON ({check_runs:[...]}) — skips API fetch",
    )
    p.add_argument(
        "--lane",
        default=os.environ.get("DOC_LANE", ""),
        help="doc-lane verdict override (lane|full); wins over --lane-script probe",
    )
    p.add_argument(
        "--lane-script",
        default="",
        help="Path to check_doc_lane.py; judge probes --pr N itself (fail-safe → full)",
    )
    p.add_argument(
        "--wait-budget-seconds",
        type=float,
        default=float(os.environ.get("QG_WAIT_BUDGET_SECONDS", WAIT_BUDGET_SECONDS)),
        help="Terminal-sampling wait budget (production 570s; tests inject sub-second)",
    )
    p.add_argument(
        "--poll-interval-seconds",
        type=float,
        default=float(os.environ.get("QG_POLL_INTERVAL_SECONDS", POLL_INTERVAL_SECONDS)),
        help="Sampling interval while waiting for terminal peer frames (production 30s)",
    )
    return p


def probe_lane_verdict(
    lane_script: str,
    pr_number: str | None,
) -> str:
    """doc-lane 判定探测（F3）：跑 check_doc_lane.py --pr N → 输出行以
    ``DOC_LANE=lane`` 打头才进 lane 面（行尾附加字段如 ``pr=N`` 容忍，
    f6b）；取不到/异常/非 lane 输出/PR 号畸形 → fail-safe 回 full（零回归
    方向，doc-checks 不进误面）。"""
    if not lane_script or not pr_number:
        return "full"
    if not Path(lane_script).is_file():
        return "full"
    try:
        pr_num = int(pr_number)
    except ValueError:
        return "full"
    try:
        proc = subprocess.run(  # noqa: S603 — 固定参数列表，无 shell
            [sys.executable, lane_script, "--pr", str(pr_num)],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "full"
    verdict = LANE_MARKER_RE.match(proc.stdout.strip()) is not None
    return "lane" if proc.returncode == 0 and verdict else "full"


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    upstream = args.upstream_event or "pull_request"
    # lane 分叉只在 PR 语境；probe/override 载体损坏（非 lane/full 字面）一律
    # fail-safe 回 full。override 优先（workflow 已知判定时直传），否则按
    # --lane-script 探测（PR 号解析后执行——见下）。
    lane = "full"
    if upstream == "pull_request":
        override = str(args.lane or "").strip()
        lane = override if override in ("lane", "full") else "full"
        lane_probe_pending = lane == "full" and bool(args.lane_script)
    else:
        lane_probe_pending = False
    expected = expected_checks_for(upstream, lane=lane)

    pr_number: str | None = None
    if args.resolve_pr or upstream == "pull_request":
        if not args.repository or not args.head_sha or not args.token:
            if not args.check_runs_json:
                emit_result(
                    {
                        "outcome": "FAILURE",
                        "reason": "missing_resolve_inputs",
                        "expected": list(expected),
                    }
                )
                return 1
        if args.token and args.repository and args.head_sha:
            deadline = time.monotonic() + args.wait_budget_seconds
            while True:
                try:
                    pr_number = resolve_pr_number(
                        args.repository,
                        args.head_sha,
                        args.token,
                        hint=args.pr_number_hint or None,
                    )
                    break
                except Exception as exc:  # noqa: BLE001 — 兜底面：裸故障族不得杀红本腿
                    normalized = _ensure_normalized(exc, "pr_resolve")
                    transient = API_TRANSIENT_MARKER in str(normalized)
                    if transient and time.monotonic() < deadline:
                        # 网络抖动（api_transient）吸收进等待预算继续采样；
                        # 真 resolve 失败（HTTP 4xx 等）立即 FAILURE 不烧预算。
                        if args.poll_interval_seconds > 0:
                            time.sleep(args.poll_interval_seconds)
                        continue
                    if transient:
                        # 预算耗尽仍解析不到：与 fetch 耗尽同形 PENDING_TIMEOUT 留痕。
                        emit_result(
                            {
                                "outcome": "NOT_READY",
                                "reason": f"{PENDING_TIMEOUT}:{normalized}",
                                "expected": list(expected),
                                "pr_number": pr_number,
                                "head_sha": args.head_sha,
                            }
                        )
                        return 1
                    emit_result(
                        {
                            # 真 resolve 失败（HTTP 4xx 等）→ 维持
                            # FAILURE/pr_resolve_error（网络抖动不在此面）。
                            "outcome": "FAILURE",
                            "reason": f"pr_resolve_error:{normalized}",
                            "expected": list(expected),
                        }
                    )
                    return 1
        elif args.pr_number_hint and str(args.pr_number_hint).strip().isdigit():
            pr_number = str(int(args.pr_number_hint))
        if upstream == "pull_request" and not pr_number:
            emit_result(
                {
                    "outcome": "FAILURE",
                    "reason": "unresolved_pr",
                    "expected": list(expected),
                    "head_sha": args.head_sha,
                }
            )
            return 1
        if lane_probe_pending:
            # PR 号已稳 → judge 自身跑 lane 判定器（main 同源供给脚本）。
            lane = probe_lane_verdict(args.lane_script, pr_number)
            lane_probe_pending = False
            expected = expected_checks_for(upstream, lane=lane)

    if args.check_runs_json:
        payload = json.loads(Path(args.check_runs_json).read_text(encoding="utf-8"))
        check_runs = payload.get("check_runs", payload if isinstance(payload, list) else [])
        if not isinstance(check_runs, list):
            emit_result({"outcome": "FAILURE", "reason": "bad_fixture", "expected": list(expected)})
            return 1
        # fixture 单发帧：无等待面（测试/重放语境），直接判定。
        result = judge_gates(expected=expected, check_runs=check_runs)
    else:
        if not args.repository or not args.head_sha or not args.token:
            emit_result(
                {
                    "outcome": "FAILURE",
                    "reason": "missing_api_inputs",
                    "expected": list(expected),
                }
            )
            return 1
        # 终局采样主循环：非终态帧与瞬态 API 错都吸收进等待预算（不出时序
        # 型假红，#784/#490 病根）；预算耗尽 → NOT_READY + PENDING_TIMEOUT
        # 留痕（workflow 层 neutral 承载）；终态 failure → 立即 FAILURE 真红
        # 照判照拦。API 单发超时 30s 不变。
        deadline = time.monotonic() + args.wait_budget_seconds
        last_transient: str | None = None
        while True:
            try:
                check_runs = fetch_check_runs(args.repository, args.head_sha, args.token)
            except Exception as exc:  # noqa: BLE001 — 兜底面：裸故障族不得杀红本腿
                # Transient API errors are absorbed into the wait budget (peer
                # may be fine); never skip / fake success. 死因码③：裸连接故
                # 障族经规范化层携 api_transient 标记。
                normalized = _ensure_normalized(exc, "check-runs")
                if API_TRANSIENT_MARKER in str(normalized) and time.monotonic() < deadline:
                    last_transient = f"api_error:{normalized}"
                    if args.poll_interval_seconds > 0:
                        time.sleep(args.poll_interval_seconds)
                    continue
                if API_TRANSIENT_MARKER in str(normalized):
                    emit_result(
                        {
                            "outcome": "NOT_READY",
                            "reason": f"{PENDING_TIMEOUT}:{normalized}",
                            "expected": list(expected),
                            "lane": lane,
                            "pr_number": pr_number,
                            "head_sha": args.head_sha,
                        }
                    )
                    return 1
                emit_result(
                    {
                        "outcome": "FAILURE",
                        "reason": f"api_error:{normalized}",
                        "expected": list(expected),
                        "lane": lane,
                        "pr_number": pr_number,
                        "head_sha": args.head_sha,
                    }
                )
                return 1
            result = judge_gates(expected=expected, check_runs=check_runs)
            if result["outcome"] != "NOT_READY":
                break
            if time.monotonic() >= deadline:
                result["reason"] = (
                    f"{PENDING_TIMEOUT}:wait budget {args.wait_budget_seconds:.0f}s exhausted"
                    " without terminal peer frames"
                )
                if last_transient:
                    result["reason"] += f"; last_transient={last_transient}"
                break
            if args.poll_interval_seconds > 0:
                time.sleep(args.poll_interval_seconds)
    result["pr_number"] = pr_number
    result["head_sha"] = args.head_sha
    result["upstream_event"] = upstream
    result["lane"] = lane
    emit_result(result)
    print(
        f"quality-gate judge: outcome={result['outcome']} "
        f"pr={pr_number or '-'} sha={args.head_sha or '-'} "
        f"lane={lane} expected={list(expected)}",
        flush=True,
    )
    return outcome_exit_code(str(result["outcome"]))


if __name__ == "__main__":
    sys.exit(main())
