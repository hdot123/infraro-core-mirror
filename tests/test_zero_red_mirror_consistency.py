"""零红镜像一致性特征化测试（T-QG3，M-QG 拆单二 · 刀2-MQ-B #714）

特征化锁现状（落地即绿，不引入生产改动，两被锁文件只读零改动）：
同一「latest-per-name 实例选择」语义在两处实现面的镜像同构——

* ``scripts/check_zero_red.sh`` :81-87（零红扫描，ci-ok 侧）：全页合并后
  单次 ``jq -s`` 聚合，``group_by(.name)`` + 每组 ``sort_by(.id) | last``
  取最新实例；仅最新实例红才红；
* ``actions/auto-merge/action.yml`` :231（自动合并旁路扫描，M-MERGE 侧）：
  ``group_by(.name)[] | sort_by(.id) | last`` 同构取最新实例。

同语义面=实例选择（latest-per-name）。**已知差异显式登记**（不锁一致）：
cancelled 结论两侧按各自设计面处置——zero-red 容忍 cancelled 为灰
（check_zero_red.sh :97，INFRA-1321），auto-merge 计红（action.yml :231
红结论名单含 cancelled）。本文件以解析侧样本自证镜像选择逻辑同构，
文本锚（rg 锚文）锁两侧实位在场。

与既有零红测试同型（test_check_zero_red.py）：解析面用例零网络依赖。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
ZERO_RED = REPO_ROOT / "scripts" / "check_zero_red.sh"
AUTO_MERGE = REPO_ROOT / "actions" / "auto-merge" / "action.yml"

pytestmark = pytest.mark.business_policy

# 两侧锚文（工单 G3 口径的镜像面行号：check_zero_red.sh :81-85 / action.yml :231）。
ZERO_RED_ANCHORS = (
    "group_by(.name)",
    "map(sort_by(.id) | last)",
)
AUTO_MERGE_ANCHORS = (
    "[group_by(.name)[] | sort_by(.id) | last |",
    'select(.conclusion == "failure" or .conclusion == "cancelled" or .conclusion == "timed_out" or .conclusion == "action_required")',
)


def _run_jq(expr: str, payload: str, *, slurp: bool = False) -> list[str]:
    """以 jq（``-r`` 原始输出）对 payload 求值，返回结果行列表。

    ``slurp=True`` 时走 ``jq -s``——与 check_zero_red.sh 相同：先吞入全部分页
    行为对象数组，再让 expr 以 ``map(.check_runs[])`` 开头做全流聚合。
    """
    args = ["-r"]
    if slurp:
        args.append("-s")
    out = subprocess.run(  # noqa: S603
        ["jq", *args, expr],
        input=payload,
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, f"jq 求值失败 rc={out.returncode}: {out.stderr}"
    return [line for line in out.stdout.splitlines()]


def _check_runs_pages(instances: list[dict[str, object]]) -> str:
    """把实例清单包装成 check-runs 分页流（每页一个对象，``jq -s`` 输入形态）。"""
    pages = [
        json.dumps({"check_runs": [instance]}, separators=(",", ":")) for instance in instances
    ]
    return "\n".join(pages)


def _check_runs_array(instances: list[dict[str, object]]) -> str:
    """裸数组形态（action.yml 面 FILTERED_CHECKS 等价物）。"""
    return json.dumps(instances, separators=(",", ":"))


class TestLatestPerNameMirrorAnchors:
    """两侧锚文在场（只读对比面；文本锚锁镜像各自实位）。"""

    def test_zero_red_script_carries_latest_per_name_selection(self) -> None:
        text = ZERO_RED.read_text(encoding="utf-8")
        for anchor in ZERO_RED_ANCHORS:
            assert anchor in text, f"check_zero_red.sh 缺 latest-per-name 锚文：{anchor!r}"

    def test_auto_merge_action_carries_latest_per_name_selection(self) -> None:
        text = AUTO_MERGE.read_text(encoding="utf-8")
        for anchor in AUTO_MERGE_ANCHORS:
            assert anchor in text, f"action.yml 缺 latest-per-name 锚文：{anchor!r}"


class TestLatestPerNameMirrorConsistency:
    """latest-per-name 实例选择同语义：同一实例集，两侧选择逻辑同构（jq 自证）。"""

    INSTANCES = [
        {"name": "pytest", "id": 10, "status": "completed", "conclusion": "success"},
        {"name": "pytest", "id": 11, "status": "completed", "conclusion": "failure"},
        {"name": "lint-bundle", "id": 20, "status": "completed", "conclusion": "failure"},
        {"name": "lint-bundle", "id": 21, "status": "completed", "conclusion": "success"},
    ]

    def test_zero_red_selects_latest_instance_per_name(self) -> None:
        """check_zero_red.sh 面：group_by(.name) + sort_by(.id)|last 逐名取最新。"""
        expr = (
            'map(.check_runs[]) | map(select(.name != "ci-ok"))'
            ' | group_by(.name) | map(sort_by(.id) | last) | .[] | .name + ":" + .conclusion'
        )
        got = _run_jq(expr, _check_runs_pages(self.INSTANCES), slurp=True)
        # group_by 按名排序输出：lint-bundle 在前。
        assert got == ["lint-bundle:success", "pytest:failure"], (
            f"latest-per-name 选择漂移（同 id 更大实例必须取代旧实例）；实际 {got!r}"
        )

    def test_auto_merge_selects_latest_instance_per_name(self) -> None:
        """action.yml 面：group_by(.name)[] | sort_by(.id)|last 同构取最新。"""
        expr = '[group_by(.name)[] | sort_by(.id) | last | .name + ":" + .conclusion][]'
        got = _run_jq(expr, _check_runs_array(self.INSTANCES))
        assert got == ["lint-bundle:success", "pytest:failure"], (
            f"latest-per-name 选择漂移（同 id 更大实例必须取代旧实例）；实际 {got!r}"
        )


class TestCancelledKnownDivergence:
    """cancelled 结论分歧：已知差异显式登记（零红容忍 :97 vs action.yml 计红 :231）。

    「同语义」=实例选择面；两侧红结论集按各自设计面文档化，本组不锁一致、
    只锁两侧各自现状（分歧回归任一侧漂移即红）。
    """

    CANCELLED_INSTANCES = [
        {"name": "pytest", "id": 30, "status": "completed", "conclusion": "cancelled"},
    ]

    def test_zero_red_tolerates_cancelled_as_grey(self) -> None:
        """零红扫描面：cancelled 不在红名单（INFRA-1321 灰语义）。"""
        expr = (
            "map(.check_runs[]) | group_by(.name) | map(sort_by(.id) | last) | .[]"
            ' | select(.status == "completed" and (.conclusion | IN("success", "skipped", "neutral", "cancelled") | not))'
            " | .name"
        )
        got = _run_jq(expr, _check_runs_pages(self.CANCELLED_INSTANCES), slurp=True)
        assert got == [], f"cancelled 在零红面必须是灰（不红）；实际 {got!r}"
        text = ZERO_RED.read_text(encoding="utf-8")
        assert "success|skipped|neutral|cancelled" in text.replace("\\", ""), (
            "check_zero_red.sh cancelled 容忍名单漂移（:97 锚）"
        )

    def test_auto_merge_counts_cancelled_as_red(self) -> None:
        """自动合并旁路面：cancelled 计红（红结论名单含 cancelled）。"""
        expr = (
            "[group_by(.name)[] | sort_by(.id) | last"
            ' | select(.conclusion == "failure" or .conclusion == "cancelled"'
            ' or .conclusion == "timed_out" or .conclusion == "action_required")] | length'
        )
        payload = _check_runs_array(self.CANCELLED_INSTANCES)
        got = _run_jq(expr, payload)
        assert got == ["1"], f"cancelled 在 auto-merge 面必须计红；实际 {got!r}"
        text = AUTO_MERGE.read_text(encoding="utf-8")
        assert 'or .conclusion == "cancelled"' in text, (
            "action.yml 红结论名单 cancelled 锚漂移（:231 锚）"
        )
