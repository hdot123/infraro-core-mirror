#!/usr/bin/env python3
"""实弹预演（纯函数面，零写 API，零造红）——按 m3-livefire-main runbook 的
事件形态逐环仿真 decide() 决策链，预验证 VAL-M3-001/002/003/004 的判定面。

运行：.venv/bin/python evidence/xc-livefire-2026-11-10/scripts/prelive_sim.py
（只读模块纯函数，不触 GitHub 写面；run id 用 9e11 段假号防撞真 run。）
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import exception_catcher as xc  # noqa: E402

REPO_URL = "https://github.com/hdot123/infraro-core/actions/runs"

CAST_LOG = (
    "Execute droid task\tValidate payload\t2026-11-10T15:00:53.2154028Z \u001b[36;1m"
    "  KIND: github-frontdoor\u001b[0m\n"
    "Execute droid task\tValidate payload\t2026-11-10T15:00:53.2156644Z "
    "  TASK_ID: xc-livefire-red-01\n"
    "Execute droid task\tValidate payload\t2026-11-10T15:00:53.2159000Z "
    "  KIND: github-frontdoor\n"
    "Execute droid task\tValidate payload\t2026-11-10T15:00:53.2170000Z "
    "::error::cast-stamp: missing cast_stamp — direct casts bypassing the "
    "frontdoor gates are rejected (P8-M2)"
)


def cast_event(run_id: int, conclusion: str, ts: str, now: str) -> dict:
    return {
        "workflow": "Droid Task Executor",
        "event": "schedule",
        "branch_context": "main",
        "run": {"id": run_id, "conclusion": conclusion, "created_at": ts},
        "failed_job": "Execute droid task",
        "failed_log": CAST_LOG,
        "run_urls": [f"{REPO_URL}/{run_id}"],
        "task": {"task_id": "xc-livefire-red-01", "kind": "github-frontdoor"},
        "now": now,
    }


def label_names(issue: dict) -> set[str]:
    return {
        lb.get("name") if isinstance(lb, dict) else str(lb) for lb in (issue.get("labels") or [])
    }


def main() -> None:
    out: list[str] = []

    # ── 环1（VAL-M3-001）：cast#1 红 → sweep live → 立卡 ──────────────
    ev1 = cast_event(900000000001, "failure", "2026-11-10T15:00:00Z", "2026-11-10T15:02:00Z")
    d1 = xc.decide(ev1)
    assert d1["action"] == "create", f"环1 期望 create，实得 {d1['action']}"
    title = d1["issue"]["title"]
    labels = d1["labels"]
    body1 = d1["issue"]["body"]
    fp = d1["fingerprint"]
    out.append(f"环1 create：title={title!r} labels={labels} fp={fp}")
    assert title == "droid-task 执行失败: xc-livefire-red-01 (github-frontdoor)", title
    assert set(labels) == {"automation", "infra-failed"}, labels
    assert "cast-stamp" in body1 or "cast_stamp" in body1, "卡文缺首行错误"
    assert xc.parse_card_fingerprint(body1) == fp, "卡文指纹标记缺失/不符"
    frames1 = xc.parse_frames(body1)
    assert len(frames1) == 1 and frames1[0]["run_id"] == 900000000001, frames1

    # 检索串（写面双闸①用）——按同源检索自检唯一性形态
    q = xc.build_search_query(
        xc.build_failure_fingerprint(
            "Droid Task Executor",
            "Execute droid task",
            "main",
            task_id="xc-livefire-red-01",
            task_kind="github-frontdoor",
        )
    )
    out.append(f"环1 检索串：{q}")

    # ── 环2（VAL-M3-002＋004）：cast#2 同源红 → 追帧＋升级 ─────────────
    ev2 = cast_event(900000000002, "failure", "2026-11-10T15:05:00Z", "2026-11-10T15:07:00Z")
    ev2["existing_issue"] = {
        "number": 901,
        "state": "open",
        "body": body1,
        "labels": [{"name": "automation"}, {"name": "infra-failed"}],
    }
    d2 = xc.decide(ev2)
    assert d2["action"] == "append_frame", f"环2 期望 append_frame，实得 {d2['action']}"
    assert d2["issue_number"] == 901
    body2 = d2["body"]
    frames2 = xc.parse_frames(body2)
    out.append(
        f"环2 append_frame：frames 1→{len(frames2)} escalate={d2.get('escalate')} "
        f"label={d2.get('escalation_label')}"
    )
    assert len(frames2) == 2 and frames2[1]["run_id"] == 900000000002, frames2
    assert d2.get("escalate") is True, "环2 期望升级（2 帧 ≥ 阈值 2）"
    assert d2.get("escalation_label") == "rootfix-required"
    esc_body = xc.build_escalation_body(frames2, now_iso="2026-11-10T15:07:00Z")
    assert "@hdot123" in esc_body, "升级评论缺 @ 本人"
    assert "rootfix-required" in esc_body
    out.append(f"环2 升级评论首行：{esc_body.splitlines()[0]}")

    # 双卡面检查：同源检索语义（is:open 限定词形态）
    legacy_q = xc.search_title_task_id("xc-livefire-red-01")
    assert "is:open" in legacy_q, legacy_q
    out.append(f"环2 legacy 检索串：{legacy_q}")

    # ── 环3（VAL-M3-003）：绿 run → 恢复评论＋关闭 ────────────────────
    ev3 = cast_event(900000000003, "success", "2026-11-10T15:40:00Z", "2026-11-10T15:42:00Z")
    ev3["existing_issue"] = {
        "number": 901,
        "state": "open",
        "body": body2,
        "labels": [
            {"name": "automation"},
            {"name": "infra-failed"},
            {"name": "rootfix-required"},
        ],
    }
    d3 = xc.decide(ev3)
    assert d3["action"] == "close", f"环3 期望 close，实得 {d3['action']}"
    close_comment = d3["comment_body"]
    out.append(f"环3 close：comment 首行={close_comment.splitlines()[0]}")
    assert "xc-livefire-red-01" in close_comment or "恢复" in close_comment, close_comment

    # ── 环4（幂等面）：同 run_id 重放 → 静默 ──────────────────────────
    ev4 = cast_event(900000000002, "failure", "2026-11-10T15:05:00Z", "2026-11-10T15:08:00Z")
    ev4["existing_issue"] = {
        "number": 901,
        "state": "open",
        "body": body2,
        "labels": [
            {"name": "automation"},
            {"name": "infra-failed"},
            {"name": "rootfix-required"},
        ],
    }
    d4 = xc.decide(ev4)
    out.append(f"环4 重放：action={d4['action']} reason={d4.get('reason', '')}")
    assert d4["action"] == "none", f"环4 期望 none，实得 {d4['action']}"

    # ── 环5（干扰面）：异源（自然 retired-kind 红）在窗 → 不误并入本卡 ──
    ev5 = cast_event(900000000004, "failure", "2026-11-10T15:45:00Z", "2026-11-10T15:46:00Z")
    ev5["task"] = {"task_id": "INFRA-1620", "kind": "linear-gateway"}
    ev5["failed_log"] = CAST_LOG.replace("xc-livefire-red-01", "INFRA-1620").replace(
        "github-frontdoor", "linear-gateway"
    )
    ev5["existing_issue"] = {
        "number": 901,
        "state": "open",
        "body": body2,
        "labels": [
            {"name": "automation"},
            {"name": "infra-failed"},
            {"name": "rootfix-required"},
        ],
    }
    d5 = xc.decide(ev5)
    out.append(f"环5 异源：action={d5['action']} fp={d5.get('fingerprint', '')}")
    assert d5["action"] == "create", "异源事件应走立卡路径（不并入 901 卡）"
    assert "INFRA-1620" in d5["issue"]["title"], d5["issue"]["title"]

    print("== 实弹预演全绿（纯函数面五环）==")
    for line in out:
        print(line)
    with open("/tmp/xc-prelive-sim.json", "w", encoding="utf-8") as fh:
        json.dump(
            {
                "ring1_create": {"title": title, "labels": labels, "fingerprint": fp},
                "ring2_frames": len(frames2),
                "ring2_escalate": d2.get("escalate"),
                "ring3_close": True,
                "ring4_replay": d4["action"],
                "ring5_foreign_create": d5["issue"]["title"],
            },
            fh,
            ensure_ascii=False,
            indent=2,
        )


if __name__ == "__main__":
    main()
