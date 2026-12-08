"""缺席哨兵并入 watchdog 契约（FINAL-PLAN §2 哨兵 + §1.2 NOT_READY）。"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
SENTINEL_SH = REPO_ROOT / "scripts" / "droid_absence_sentinel.sh"
WATCHDOG_YML = REPO_ROOT / ".github" / "workflows" / "droid-review-watchdog.yml"


def _classify(payload: list[dict] | dict) -> list[dict]:
    result = subprocess.run(
        ["bash", str(SENTINEL_SH), "classify"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


class TestAbsenceSentinelMergedIntoWatchdog:
    def test_job_exists_on_schedule_dispatch(self) -> None:
        doc = yaml.safe_load(WATCHDOG_YML.read_text(encoding="utf-8"))
        job = doc["jobs"]["absence-sentinel"]
        assert "schedule" in job["if"]
        assert "workflow_dispatch" in job["if"]
        assert "WATCHDOG_KILL_SWITCH" in job["if"]

    def test_ttl_matches_two_cron_windows_not_thirty_min_iou(self) -> None:
        text = WATCHDOG_YML.read_text(encoding="utf-8")
        assert "WATCHDOG_ABSENCE_TTL_SECONDS || '3600'" in text
        assert "droid_absence_sentinel.sh" in text
        # cron 仍为 11,41（30min 窗）；TTL=2 窗；yaml 把 on: 解析为 True 键
        on = yaml.safe_load(text)[True]
        cron = on["schedule"][0]["cron"]
        assert cron.split()[0] == "11,41"
        assert "3600" in text

    def test_no_standalone_sentinel_workflow(self) -> None:
        """缺席哨兵不得另立 workflow（并入 watchdog absence-sentinel job）。

        锁面按职能收敛（2026-11-12 D5）：原 glob ``*sentinel*`` 按「哨兵」字样
        一票否决，误伤 D5 指纹比对件 runner-image-pin-sentinel.yml（镜像钉版
        新鲜度对账——职能与缺席哨兵无关，其失败承接统一在异常承接件，CI 实弹
        qa run 43153174996 拦截实证）。守卫对象＝缺席哨兵炉灶：独立 workflow
        名单按 absence 职能名收敛；watchdog 侧结构锁由本类前两例承担
        （absence-sentinel job 必须在 watchdog 上）。
        """
        forbidden = [
            p.name
            for p in (REPO_ROOT / ".github" / "workflows").glob("*.yml")
            if "absence" in p.name.lower()
        ]
        assert forbidden == [], f"禁止另起缺席哨兵炉灶: {forbidden}"


class TestAbsenceClassify:
    def _green_gates(self, *, not_ready: bool = False) -> list[dict]:
        q_conc = "failure" if not_ready else "success"
        return [
            {
                "id": 1,
                "name": "substrate-gate-suite",
                "status": "completed",
                "conclusion": "success",
            },
            {
                "id": 2,
                "name": "quality-gate",
                "status": "completed",
                "conclusion": q_conc,
                "not_ready": not_ready,
            },
        ]

    def test_absent_past_ttl_marks_explicit_red(self) -> None:
        out = _classify(
            [
                {
                    "number": 9,
                    "head_sha": "abc",
                    "labels": [],
                    "now_epoch": 10_000,
                    "gates_green_since_epoch": 0,
                    "check_runs": self._green_gates(),
                    "droid_runs": [],
                }
            ]
        )
        assert out[0]["decision"] == "mark_absent"
        assert out[0]["action"] == "explicit_red"

    def test_does_not_kill_in_progress(self) -> None:
        runs = self._green_gates()
        runs.append({"id": 3, "name": "droid-review", "status": "in_progress", "conclusion": None})
        out = _classify(
            [
                {
                    "number": 9,
                    "labels": [],
                    "now_epoch": 10_000,
                    "gates_green_since_epoch": 0,
                    "check_runs": runs,
                    "droid_runs": [],
                }
            ]
        )
        assert out[0]["decision"] == "skip_in_progress"

    def test_within_ttl_skips_even_if_queued_label(self) -> None:
        out = _classify(
            [
                {
                    "number": 9,
                    "labels": ["merge-queue"],
                    "now_epoch": 100,
                    "gates_green_since_epoch": 0,
                    "check_runs": self._green_gates(),
                    "droid_runs": [],
                }
            ]
        )
        assert out[0]["decision"] == "skip_ttl"

    def test_not_ready_is_not_quality_red_escalation(self) -> None:
        out = _classify(
            [
                {
                    "number": 8,
                    "labels": [],
                    "now_epoch": 10_000,
                    "gates_green_since_epoch": 0,
                    "check_runs": self._green_gates(not_ready=True),
                    "droid_runs": [],
                }
            ]
        )
        assert out[0]["decision"] == "skip_not_ready"
        assert "NOT_READY" in out[0]["reason"]


class TestP8M9RetiredLabelNoConsumption:
    """P8-M9：退役标签 merge-queue 不再被哨兵当「合法排队」豁免。

    merge-queue 属 FIFO 老管线介质（pr-queue-controller/merge-board 已停）；
    哨兵豁免（legit_queued）让它成为退役标签的活消费者——存量带签 PR 被
    持续豁免缺席告警。摘除后 merge-queue 标签对哨兵无任何语义（与空标签
    同判）。droid-review-queue 同为退役面（droid-review 已停），同批摘除。
    """

    def _green_gates(self, *, not_ready: bool = False) -> list[dict]:
        return [
            {
                "id": 1,
                "name": "substrate-gate-suite",
                "status": "completed",
                "conclusion": "success",
            },
            {
                "id": 2,
                "name": "quality-gate",
                "status": "completed",
                "conclusion": "failure" if not_ready else "success",
                "not_ready": not_ready,
            },
        ]

    def test_merge_queue_label_no_longer_exempts(self) -> None:
        """TTL 过 + 两门绿 + 持 merge-queue → mark_absent（旧形态豁免已退场）"""
        out = _classify(
            [
                {
                    "number": 21,
                    "head_sha": "sha21",
                    "labels": ["merge-queue"],
                    "now_epoch": 10_000,
                    "gates_green_since_epoch": 0,
                    "check_runs": self._green_gates(),
                    "droid_runs": [],
                }
            ]
        )
        assert out[0]["decision"] == "mark_absent"
        assert out[0]["action"] == "explicit_red"

    def test_retired_queue_labels_mean_nothing(self) -> None:
        """droid-review-queue（同为退役面）同判：TTL 过即显式红"""
        out = _classify(
            [
                {
                    "number": 22,
                    "head_sha": "sha22",
                    "labels": ["droid-review-queue"],
                    "now_epoch": 10_000,
                    "gates_green_since_epoch": 0,
                    "check_runs": self._green_gates(),
                    "droid_runs": [],
                }
            ]
        )
        assert out[0]["decision"] == "mark_absent"

    def test_legit_queued_branch_retired_from_jq(self) -> None:
        """结构面钉死：jq 程序零 legit_queued 分支 + 零标签字面比较 token
        （防豁免分支复活；文档注释提及退役标签不属消费面，不误报）"""
        text = SENTINEL_SH.read_text(encoding="utf-8")
        assert "legit_queued" not in text, "豁免分支必须整体摘除（防复活）"
        assert '"merge-queue"' not in text, "jq 程序零 merge-queue 字面比较"
        assert '"droid-review-queue"' not in text, "jq 程序零 droid-review-queue 字面比较"
