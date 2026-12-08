"""qa-ok 聚合门契约特征化测试（T-QG4，M-QG 拆单二 · 刀2-MQ-B #714）

特征化锁现状（落地即绿，不引入生产改动，qa.yml 只读零改动）：锁
``.github/workflows/qa.yml`` 聚合 job ``qa-ok`` 的三面拓扑不变量——

* needs 五件名单（qa.yml :337-342，工单口径 :314-318）恰为
  ``cli-e2e / coverage-audit / security-tests / schema-tests / boundary-security``；
* ``full-regression`` 恒不在 needs（:343-345 注释语义，工单口径 :319-321：
  nightly 红不阻断 qa-ok，memory-core 同型先例），防止被顺手挂回；
* ``qa-ok`` job 级 ``if: always()``（:347 实位，工单口径 :323）：聚合门
  恒运行——与 ci-ok ``always()`` 同型契约（见 test_ci_structure_contract.py
  ``TestCiOkEnforcement`` / ``CI_OK_IF``），跳过式假绿面（SKIPPED ≡ 通过）
  防回归。

与 test_ci_structure_contract.py 同型：YAML 读面 + 结构断言，零网络依赖。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
QA_YML = REPO_ROOT / ".github" / "workflows" / "qa.yml"

pytestmark = pytest.mark.schema

# qa-ok needs 五件名单（工单 G 判据逐字；qa.yml 现行 :337-342）。
QA_OK_NEEDS = ("cli-e2e", "coverage-audit", "security-tests", "schema-tests", "boundary-security")
# schedule-only nightly 件：恒不在 qa-ok needs（:343-345 注释语义）。
FULL_REGRESSION = "full-regression"
QA_OK_IF = "always()"


def _load_jobs() -> dict[str, dict[str, Any]]:
    doc = yaml.safe_load(QA_YML.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "qa.yml 必须是 YAML mapping"
    jobs = doc.get("jobs")
    assert isinstance(jobs, dict), "qa.yml 必须定义 jobs mapping"
    return jobs


def _qa_ok_needs(jobs: dict[str, dict[str, Any]]) -> list[str]:
    needs = jobs["qa-ok"].get("needs") or []
    assert isinstance(needs, list), "qa-ok needs 必须是名单（block list 形态）"
    return [str(item) for item in needs]


class TestQaOkNeedsRoster:
    """qa-ok needs 五件名单恰好收缩（工单口径 qa.yml :314-318）。"""

    def test_qa_ok_job_present(self) -> None:
        jobs = _load_jobs()
        assert "qa-ok" in jobs, "qa.yml 必须定义聚合 job qa-ok"
        assert str(jobs["qa-ok"].get("name", "qa-ok")) == "qa-ok", "qa-ok 不得改名（聚合锚点）"

    def test_needs_roster_exactly_five(self) -> None:
        needs = _qa_ok_needs(_load_jobs())
        assert tuple(needs) == QA_OK_NEEDS, (
            f"qa-ok needs 五件名单漂移；实际 {needs!r}，期望 {list(QA_OK_NEEDS)!r}"
        )

    def test_needs_names_all_exist_as_jobs(self) -> None:
        jobs = _load_jobs()
        for name in _qa_ok_needs(jobs):
            assert name in jobs, f"qa-ok needs 引用了不存在的 job：{name}"


class TestFullRegressionNeverInNeeds:
    """full-regression 恒不在 qa-ok needs（工单口径 qa.yml :319-321 注释语义）。"""

    def test_full_regression_job_exists_but_not_in_needs(self) -> None:
        jobs = _load_jobs()
        assert FULL_REGRESSION in jobs, (
            "qa.yml 必须仍定义 full-regression（schedule-only nightly 件）"
        )
        needs = _qa_ok_needs(jobs)
        assert FULL_REGRESSION not in needs, (
            "full-regression 不得挂回 qa-ok needs（nightly 红不阻断 qa-ok 的注释语义）"
        )

    def test_nightly_exemption_comment_documented(self) -> None:
        """豁免语义必须以注释形式在场（非静默省略——防误读为漏配）。"""
        text = QA_YML.read_text(encoding="utf-8")
        assert "full-regression intentionally NOT in needs" in text, (
            "qa.yml full-regression 豁免注释漂移（:343-345）"
        )


class TestQaOkAlwaysRuns:
    """qa-ok job 级 ``if: always()``（工单口径 qa.yml :323，实位随行号平移）。"""

    def test_qa_ok_if_is_always(self) -> None:
        jobs = _load_jobs()
        actual = " ".join(str(jobs["qa-ok"].get("if", "")).split())
        assert actual == QA_OK_IF, f"qa-ok 必须恒 always()（跳过式假绿面防回归）；实际 {actual!r}"

    def test_aggregation_step_reports_every_needs_result(self) -> None:
        """聚合步逐件判 needs 结果（coverage-audit 容忍 skip，其余须 success）。"""
        jobs = _load_jobs()
        steps = jobs["qa-ok"].get("steps") or []
        runs = "\n".join(str(step["run"]) for step in steps if "run" in step)
        for name in QA_OK_NEEDS:
            assert f"needs.{name}.result" in runs, f"qa-ok 聚合步缺 {name} 结果判据"
        assert "coverage-audit" in runs and "skipped" in runs, (
            "coverage-audit 的 schedule-only skip 容忍语义漂移"
        )
