"""CV seal verify CI 接线契约测试（BL-UTR1-2 · RUL-P7-E1 / 补裁两条件）。

锁定 `.github/workflows/ci.yml` 的 `guards` job 中 main-push-only 只读封印 verify 步：
- 恰一步入口（name 锚），`if` 限 main push（push ＋ refs/heads/main 同时在场）；
- run 经 SEAL_TOOL 变量调用（面墙 path-anchor 只认执行行内逐字模块路径，
  ci.yml 将封印工具当黑盒命令行调用，非模块耦合——RUL-P7-E1 补裁形态）；
- **两条件之一**：变量值恰为 `scripts/hardening_baseline.py` 本尊（机器可见钉死，
  防注释与引用漂移成假接缝）；
- run 内含 --verify --ref HEAD，--output-dir 指向封印目录；只读零回写、
  零 continue-on-error（fail-closed，红经 ci-ok success-only 上传）；
- 不触碰 test_baseline_files_present_on_disk 既有抽样语义（本文件另起接线锁）。

pytestmark 对齐 business_policy + security（与 test_hardening_baseline_contract.py
同门），保证本锁随封印门与守卫门一起执法。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = [pytest.mark.business_policy, pytest.mark.security]

REPO_ROOT = Path(__file__).resolve().parents[1]
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
STEP_NAME = "Baseline seal verify (main push)"
SEAL_TOOL_VALUE = "scripts/hardening_baseline.py"
SEAL_DIR = "evidence/step3-modularization/baseline-fingerprints/"


def _load_ci() -> dict[str, Any]:
    doc = yaml.safe_load(CI_YML.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "CI 编排文件必须是 YAML mapping"
    jobs = doc.get("jobs")
    assert isinstance(jobs, dict) and "guards" in jobs, "guards job 缺席"
    return doc


@pytest.fixture(scope="module")
def seal_steps() -> list[dict[str, Any]]:
    ci = _load_ci()
    steps = ci["jobs"]["guards"].get("steps") or []
    matches = [s for s in steps if s.get("name") == STEP_NAME]
    assert len(matches) == 1, f"封印 verify 步应恰有 1 处（found {len(matches)}）"
    return matches


def test_seal_verify_step_wired_main_push_only(seal_steps: list[dict[str, Any]]) -> None:
    """步级门同时含 push 与 refs/heads/main（PR 腿不做全量门），无掩蔽后缀。"""
    step = seal_steps[0]
    step_if = " ".join(str(step.get("if") or "").split())
    assert "github.event_name == 'push'" in step_if, f"push 门缺席：{step_if!r}"
    assert "github.ref == 'refs/heads/main'" in step_if, f"main-ref 门缺席：{step_if!r}"
    assert "&&" in step_if, f"两条件须同时成立：{step_if!r}"
    assert not step.get("continue-on-error"), "封印 verify 步不得 continue-on-error"


def test_seal_tool_value_pinned(seal_steps: list[dict[str, Any]]) -> None:
    """RUL-P7-E1 补裁条件②：SEAL_TOOL 解析值恰等于封印工具本尊。"""
    run = str(seal_steps[0].get("run") or "")
    assert 'python3 -B "$SEAL_TOOL"' in run, f"变量调用形态漂移：{run!r}"
    assignments = [
        line.strip() for line in run.splitlines() if line.strip().startswith("SEAL_TOOL=")
    ]
    assert len(assignments) == 1, f"SEAL_TOOL 赋值应恰有 1 处（found {len(assignments)}）"
    assert assignments[0] == f"SEAL_TOOL={SEAL_TOOL_VALUE}", (
        f"变量值必须恰为封印工具本尊：{assignments[0]!r}"
    )
    assert SEAL_TOOL_VALUE not in run.split(assignments[0], 1)[1], (
        "执行行不得含逐字模块路径（变量形态避免被 path-anchor 判红）"
    )
    assert (REPO_ROOT / SEAL_TOOL_VALUE).is_file(), "封印工具本体缺席（接线悬空）"


def test_seal_verify_invocation_and_seal_dir(seal_steps: list[dict[str, Any]]) -> None:
    """run 含 --verify --ref HEAD，输出目录指向封印目录；无网络无 token 面。"""
    run = " ".join(str(seal_steps[0].get("run") or "").split())
    assert "--verify" in run, f"verify 参数缺席：{run!r}"
    assert "--ref HEAD" in run, f"HEAD ref 缺席：{run!r}"
    assert f"--output-dir {SEAL_DIR}" in run, f"封印目录漂移：{run!r}"
    assert "GH_TOKEN" not in run, "只读验证步不应消费 token"
    assert "curl" not in run and "wget" not in run, "只读验证步不应触网"
    assert ">>" not in run and "hardening_baseline.py --ref" not in run, (
        "只读验证步不得回写快照（封印再生是独立 OWNER 动作）"
    )
