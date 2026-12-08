#!/usr/bin/env python3
"""Gateway patrol threshold evaluator (D-03 迁入承接面).

Mac 侧 gateway-patrol.sh 内联阈值判定逐字平移为受跟踪脚本（语义零变化，
承载形＝独立进程读 stdin 探测 JSON、stdout 输出单行 ALARM JSON）。
判定规则与 Mac 活副本一致：critical 任一命中或 warn ≥2 即告警；指纹＝
告警码集排序拼接 SHA1 前 12 位；probe 非法 JSON 输出非告警帧（由调用方
按 probe 退出码/内容另行计数——连续失败告警在 workflow 侧承接）。
"""

from __future__ import annotations

import hashlib
import json
import sys
from typing import Any


def add_finding(findings: list[dict[str, str]], sev: str, code: str, detail: str) -> None:
    findings.append({"severity": sev, "code": code, "detail": str(detail)[:160]})


def evaluate(probe: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, str]] = []

    containers: dict[str, Any] = probe.get("containers") or {}
    for name in ("kong", "kong-database"):
        st = containers.get(name)
        if not st:
            add_finding(findings, "critical", "container_missing:" + name, "not running")
        elif "Up" not in st:
            add_finding(findings, "critical", "container_unhealthy:" + name, st)

    c5 = int(probe.get("http_5xx_30m") or 0)
    if c5 >= 15:
        add_finding(findings, "critical", "5xx_spike", "5xx in 30m: %d" % c5)
    elif c5 >= 6:
        add_finding(findings, "warn", "5xx_elevated", "5xx in 30m: %d" % c5)

    el = int(probe.get("error_lines_30m") or 0)
    if el >= 5:
        add_finding(findings, "warn", "error_log", "error lines in 30m: %d" % el)

    disk = int(probe.get("disk_root_pct") or 0)
    if disk >= 92:
        add_finding(findings, "critical", "disk_critical", "root disk %d%%" % disk)
    elif disk >= 85:
        add_finding(findings, "warn", "disk_high", "root disk %d%%" % disk)

    cd_raw = probe.get("cert_days_left")
    cd: int | None = None
    if cd_raw is not None:
        cd = int(cd_raw)
    if cd is not None:
        if cd <= 7:
            add_finding(findings, "critical", "cert_expiry", "cert days left: %d" % cd)
        elif cd <= 14:
            add_finding(findings, "warn", "cert_expiring", "cert days left: %d" % cd)

    smoke: dict[str, Any] = probe.get("smoke") or {}
    if smoke.get("ok") is False:
        add_finding(findings, "critical", "smoke_fail", str(smoke.get("error"))[:150])

    ups: dict[str, Any] = probe.get("upstreams") or {}
    if isinstance(ups, dict):
        for name, h in ups.items():
            if isinstance(h, dict) and h.get("unhealthy", 0) > 0:
                add_finding(
                    findings,
                    "critical",
                    "upstream_down:" + str(name),
                    json.dumps(h, ensure_ascii=False),
                )

    crit = [f for f in findings if f["severity"] == "critical"]
    warn = [f for f in findings if f["severity"] == "warn"]
    alarm = bool(crit) or len(warn) >= 2
    # 指纹哈希非安全用途（告警码集去重键），显式声明非安全语义（bandit B324 面）
    fp = hashlib.sha1(
        ("|".join(sorted(f["code"] for f in findings)) or "none").encode(),
        usedforsecurity=False,
    ).hexdigest()[:12]
    sev = "critical" if crit else ("warn" if warn else "ok")
    return {
        "alarm": alarm,
        "severity": sev,
        "fingerprint": fp,
        "findings": findings,
    }


def main() -> None:
    raw = sys.stdin.read()
    try:
        probe: dict[str, Any] = json.loads(raw)
    except Exception:
        print(json.dumps({"alarm": False, "fingerprint": "", "findings": []}))
        raise SystemExit(0)
    print(json.dumps(evaluate(probe), ensure_ascii=False))


if __name__ == "__main__":
    main()
