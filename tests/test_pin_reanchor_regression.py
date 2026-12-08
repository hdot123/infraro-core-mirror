"""Pin re-anchor regression tests (G-1 tail pattern, #932/#934/#939)."""

import re
from pathlib import Path


def test_pin_reanchor_regression_932() -> None:
    """G-1 尾段回归锚：opt-hook-d3 分支 pin 重锚后双载体同值（#932/#934 先例）。"""
    wf = Path(".github/workflows/branch-cleanup.yml").read_text(encoding="utf-8")
    tpl = Path("docs/onboarding/templates/branch-cleanup.thin-caller.yml").read_text(
        encoding="utf-8"
    )
    wf_pin = re.search(r"actions/branch-cleanup@([0-9a-f]{40})", wf)
    tpl_pin = re.search(r"actions/branch-cleanup@([0-9a-f]{40})", tpl)
    assert wf_pin is not None and tpl_pin is not None
    assert wf_pin.group(1) == tpl_pin.group(1)


def test_pin_reanchor_regression_939() -> None:
    """G-1 尾段回归锚：branch-cleanup 双载体 pin 重锚后须同步同值（#939/#934 先例）。"""
    wf = Path(".github/workflows/branch-cleanup.yml").read_text(encoding="utf-8")
    tpl = Path("docs/onboarding/templates/branch-cleanup.thin-caller.yml").read_text(
        encoding="utf-8"
    )
    wf_pin = re.search(r"actions/branch-cleanup@([0-9a-f]{40})", wf)
    tpl_pin = re.search(r"actions/branch-cleanup@([0-9a-f]{40})", tpl)
    assert wf_pin is not None and tpl_pin is not None
    assert wf_pin.group(1) == tpl_pin.group(1), "双载体 pin 须同值"


def test_governance_check_g1_forward_pin_dual_carrier() -> None:
    """G-1 两段式第一段回归锚（#943）：governance-check 双载体 pin 同值。

    #943 本批改了 actions/governance-check，forward pin 前移至含该改动的分支
    HEAD（main 是其祖先，main 帧豁免；HEAD 帧内容等价）。两处 pin 必须逐字
    同值；任何一处单独漂移都会让 self-repo pin 内容等价测试在合入后转红。
    squash 后的尾段重锚由本 feature 小 PR 收口。
    """
    wf = Path(".github/workflows/evolution-governance.yml").read_text(encoding="utf-8")
    tpl = Path("docs/onboarding/templates/evolution-governance.thin-caller.yml").read_text(
        encoding="utf-8"
    )
    wf_pin = re.search(r"actions/governance-check@([0-9a-f]{40})", wf)
    tpl_pin = re.search(r"actions/governance-check@([0-9a-f]{40})", tpl)
    assert wf_pin is not None and tpl_pin is not None
    assert wf_pin.group(1) == tpl_pin.group(1), "governance-check 双载体 pin 须同值"


def test_governance_check_g1_tail_reanchor_main_tip() -> None:
    """G-1 尾段回归锚（#943 后小 PR）：governance-check 双载体 pin 同值。

    #943 squash 合入后分支 HEAD pin 不可达致 content-equivalence 红；尾段按
    squash 前 main tip 重锚。两处 pin 必须逐字同值——这是尾段小 PR 的最小
    不变量（pin 可达性/内容等价由 pin 契约测试的双帧判定保证）。
    """
    wf = Path(".github/workflows/evolution-governance.yml").read_text(encoding="utf-8")
    tpl = Path("docs/onboarding/templates/evolution-governance.thin-caller.yml").read_text(
        encoding="utf-8"
    )
    wf_pin = re.search(r"actions/governance-check@([0-9a-f]{40})", wf)
    tpl_pin = re.search(r"actions/governance-check@([0-9a-f]{40})", tpl)
    assert wf_pin is not None and tpl_pin is not None
    assert wf_pin.group(1) == tpl_pin.group(1), "governance-check 双载体 pin 须同值"
    assert wf_pin.group(1) != "98cde543521206c43aa3b8681167c9f8dbd46bb2", (
        "尾段须脱离 #943 已 squash 的旧分支锚"
    )
