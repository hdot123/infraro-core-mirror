"""Release announce 推送腿退役契约（原组件契约测试随腿退役整体转换，2026-11-11）。

背景（frontdoor-notify-leg 同面核查）：release-announce.yml 是发版公告的
公网**推送腿**（on: release published → POST ci-webhook.exa.edu.kg）。
该推送腿经活消费者核查为死腿：
- 上游转发域名 ci-webhook.exa.edu.kg DNS 无记录＋CF 无路由（external-parts
  registry 已退役表死证）；hook 端 even 满足规则也不可能到达 Mac；
- `RELEASE_BROADCAST_URL` secret 已按 C9.3 休眠装置摘除（gh secret list
  实证不在仓 secret 面）→ 发版事件到来时零 POST、优雅跳过；
- 升级分发的活触发面＝宿主 poll-releases.sh launchd 轮询（每 5 分钟，
  在役），公告派发不依赖推送腿。

处置（2026-11-11）：workflow 本体随腿退役删除（job 永不执行的死推送腿
不保留）；原组件契约测试（tests/test_release_announce_contract.py 57 用例）
随载体一并退役；文档契约同步改写（docs/architecture.md §7 链路要素行、
C9.3 复核注）。原「组件保留不删＝休眠态」口径作废——推送腿退役、轮询腿
在役，升级分发语义由 C9 轮询面全量承接。
本契约锁定退役不回潮与活腿健康（退役连引用面条款：本体拆除≠引用面清零）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
ANNOUNCE_WF = WORKFLOW_DIR / "release-announce.yml"
POLL_CONTRACT = REPO_ROOT / "tests" / "test_poll_releases_contract.py"
ARCHITECTURE_MD = REPO_ROOT / "docs" / "architecture.md"

pytestmark = pytest.mark.schema


class TestPushLegRetired:
    """release-announce 推送腿退役锁定。"""

    def test_workflow_file_removed(self) -> None:
        """release-announce.yml 已删除（死推送腿不保留）。"""
        assert not ANNOUNCE_WF.exists(), (
            "release-announce.yml 已随死推送腿退役删除（2026-11-11）；"
            "升级分发走 poll-releases 轮询腿，禁止复活推送腿——"
            "如需推送加速道须先经前门工单重裁（上游转发域名已死）"
        )

    def test_no_workflow_references_broadcast_secrets(self) -> None:
        """全 workflow 树零推送腿凭证引用（RELEASE_BROADCAST_*）。"""
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            text = path.read_text(encoding="utf-8")
            if "RELEASE_BROADCAST_URL" in text or "RELEASE_BROADCAST_TOKEN" in text:
                offenders.append(path.name)
        assert not offenders, f"推送腿凭证引用残留：{offenders}"

    def test_polling_leg_contract_alive(self) -> None:
        """活腿（poll-releases 轮询）契约测试仍在位——退役推送腿不伤活腿。"""
        assert POLL_CONTRACT.is_file(), "poll-releases 契约测试不得随推送腿退役丢失（活触发面守护）"

    def test_architecture_announce_section_notes_retirement(self) -> None:
        """architecture.md 公告链路章节保留且载明推送腿退役（历史可考）。"""
        content = ARCHITECTURE_MD.read_text(encoding="utf-8")
        assert "发版公告链路" in content
        assert "2026-11-11" in content, "须载明推送腿退役时点"
