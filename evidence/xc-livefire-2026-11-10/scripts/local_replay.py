#!/usr/bin/env python3
"""m3 收证本地重演：以 INFRA-1619 真实 run 数据喂 exception_catcher 纯函数，
复现事件面立卡决策（环1-4）＋恢复判定（环5）＋去重/升级/异源隔离（环2 面）。
零写 API；复现脚本与 01/02 档配套（2026-11-11）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import exception_catcher as xc  # noqa: E402

RUN = {
    "id": 42833723029,
    "conclusion": "failure",
    "created_at": "2026-11-10T14:24:15Z",
    "head_sha": "c8807bc8b7b8002b1142e5e0858269f8921c6d9c",
}
LOG = (
    "Execute droid task\tValidate payload\t2026-11-10T14:25:53.2678383Z "
    "##[error]Invalid kind: linear-gateway (only github-frontdoor is accepted; "
    "linear-gateway/error-gateway retired at the knife06 cutover)\n"
    "Execute droid task\tValidate payload\t2026-11-10T14:25:53.2715245Z "
    "##[error]Process completed with exit code 1."
)
EVENT = {
    "workflow": "Droid Task Executor",
    "event": "workflow_run",
    "branch_context": "main",
    "pr_base": None,
    "run": RUN,
    "failed_job": "Execute droid task",
    "failed_log": LOG,
    "run_urls": ["https://github.com/hdot123/infraro-core/actions/runs/42833723029"],
    "task": {"task_id": "INFRA-1619", "kind": "linear-gateway"},
}
BODY = (
    "<!-- xc-fingerprint: xc|Droid Task Executor|Execute droid task|main|"
    "task=INFRA-1619|kind=linear-gateway -->\n<!-- xc-frames:\n"
    '{"ts": "2026-11-10T14:24:15Z", "run_id": 42833723029}\n-->'
)


def main() -> int:
    d = xc.decide(EVENT)
    assert d["action"] == "create", d["action"]
    assert d["issue"]["title"] == "droid-task 执行失败: INFRA-1619 (linear-gateway)"
    assert d["labels"] == ["automation", "infra-failed"]
    assert d["fingerprint"] == (
        "xc|Droid Task Executor|Execute droid task|main|task=INFRA-1619|kind=linear-gateway"
    )
    print("[环4] 立卡决策:", d["issue"]["title"], d["labels"])
    print("[环4] 指纹:", d["fingerprint"])
    print("[环4] 卡体首行错误与成因面在档 01 §4c（逐字节贴证）")

    a = xc.frames_next_action(620, BODY, "2026-11-10T14:30:00Z", 42833723029)
    assert a[0] is None and a[1] == BODY, "replay must be silent"
    print("[环2a] 同 run 重放 → None（signal-set 无变化静默）")

    b = xc.frames_next_action(620, BODY, "2026-11-10T15:20:00Z", 42835000000)
    frames_b = xc.parse_frames(b[1])
    esc_b = xc.escalation_decision(frames_b, now_iso="2026-11-10T15:20:00Z", escalated=False)
    assert b[0] == "append_frame" and len(frames_b) == 2 and esc_b["should_escalate"]
    print("[环2b] 同源第二帧 → append_frame, 2 帧, should_escalate=True（默认档 7200s≥2）")

    cross = xc.escalation_decision(
        [{"ts": "2026-11-10T14:24:15Z"}, {"ts": "2026-11-10T16:47:17Z"}],
        now_iso="2026-11-10T16:48:00Z",
        escalated=False,
    )
    assert cross["occurrences"] == 1 and not cross["should_escalate"]
    print("[环2c] 异源混帧 → occurrences=1 不虚增（per-card 台账隔离）")

    rec = xc.recovery_decision(
        {"number": 620, "state": "open", "body": BODY}, "success", 42858660237
    )
    assert rec and rec["action"] == "close"
    print("[环5] 恢复判定:", rec["comment_body"])

    assert xc.recovery_decision({"number": 620, "state": "closed", "body": BODY}, "success") is None
    print("[环5] 已关卡重复审计 → None（不重复关）")

    zero_diff = (
        "check_zero_red/quality_gate_judge 判定口径零改动由 git diff 5a6228d 实测（档 01 §5）"
    )
    print("[口径]", zero_diff)
    print("ALL LOOPS PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
