"""刀6-M3（M-CAP）T1：并发闸口径指南登记节契约测试。

锁三面（全部只读现状面，零行为改动）：
① test_registry_section_exists——docs/guides/evolution-inflight-pr-cap.md 含
   「并发闸基线登记」节标题字面（S2 登记节在册）；
② test_registry_values_match_config——.evolution/config.yml `max_inflight_prs`
   （yaml.safe_load 解析）== 登记节正文数值字面（本单后 config 值=2、登记节值=2，
   两值互证自洽；既有单测取值基线 5/3 为 monkeypatch 自值面，与本锁无关——
   登记值锁自洽非对单测，F17 订正口径），并断言登记节含 EVOLUTION_MAX_INFLIGHT_PRS
   （env 回退）与 droid-team-（组键形状）字面；
③ test_seam_steps_registered——droid-task.yml jobs.execute 步骤名集含 Validate
   payload / Pre-flight (Linear Gate A) / Pre-flight (Inflight cap) / Budget record
   (observe-only) 四名（YAML 步骤名断言，非行号字面，防行号过期），且登记节正文
   含这四个步骤名字面（接缝在册）。

加厚注记：③ 的 droid-task.yml 断言锚现状既有四步名（2026-11-18 铸单日 YAML
实测在位），刀6-M3 本单 droid-task.yml 零 diff、断言为只读现状锁。
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
GUIDE = REPO_ROOT / "docs" / "guides" / "evolution-inflight-pr-cap.md"
CONFIG = REPO_ROOT / ".evolution" / "config.yml"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"

REGISTRY_SECTION_TITLE = "并发闸基线登记"
SEAM_STEP_NAMES = (
    "Validate payload",
    "Pre-flight (Linear Gate A)",
    "Pre-flight (Inflight cap)",
    "Budget record (observe-only)",
)


def _registry_section() -> str:
    """登记节正文（自「## 并发闸基线登记」标题行起至文件尾）。"""
    text = GUIDE.read_text(encoding="utf-8")
    idx = text.index(f"## {REGISTRY_SECTION_TITLE}")
    return text[idx:]


class TestCapGuideRegistryContract:
    def test_registry_section_exists(self):
        """①登记节在册：指南含「并发闸基线登记」节标题字面"""
        text = GUIDE.read_text(encoding="utf-8")
        assert f"## {REGISTRY_SECTION_TITLE}" in text, (
            "口径指南须含「并发闸基线登记」登记节（刀6-M3 S2）"
        )

    def test_registry_values_match_config(self):
        """②登记值与 config 值互证 + 回退/组键字面在册"""
        config_value = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["max_inflight_prs"]
        section = _registry_section()
        match = re.search(r"`max_inflight_prs` 基线值：\*\*(\d+)\*\*", section)
        assert match, "登记节正文须载 max_inflight_prs 基线值数值字面"
        assert int(match.group(1)) == config_value, (
            f"登记节值({match.group(1)}) 与 config 值({config_value}) 必须一致（互证自洽）"
        )
        assert "EVOLUTION_MAX_INFLIGHT_PRS" in section, "env 回退字面必须在册"
        assert "droid-team-" in section, "组键形状字面必须在册"

    def test_seam_steps_registered(self):
        """③接缝步骤名在册：YAML 步骤名断言（防行号过期）+ 登记节正文名字面"""
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        names = {s.get("name") for s in data["jobs"]["execute"]["steps"]}
        for step_name in SEAM_STEP_NAMES:
            assert step_name in names, f"droid-task.yml jobs.execute 须含步骤 {step_name!r}"
        section = _registry_section()
        for step_name in SEAM_STEP_NAMES:
            assert step_name in section, f"登记节须在册接缝步骤名 {step_name!r}"
