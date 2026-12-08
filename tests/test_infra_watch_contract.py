"""infra-watch 退役契约（原组件契约测试随退役整体转换，2026-11-12）。

背景（#647 件2/A3 派工；收档规矩补②退役连引用面条款）：infra-watch.yml
（"Infra watch"，*/15 cron 巡查＋PostHog 告警＋stuck-green 兜底腿）是清零令
活体件：
- 巡查告警自始通知只留痕（PostHog 事件 runner-offline / stuck-run），无立卡
  无承接（exception-point-inventory 点位 14 定级「无」）；
- stuck-green 兜底腿向 merge-board 发 dispatch——merge-board 已页面禁用＋
  `MERGE_BOARD_ENABLED=disabled` 步级门禁断开（P8-T1 双因子停位），死腿；
- 跨仓轮询凭证 `INFRA_WATCH_GH_PAT` 专用 secret 随本体退役撤销。

处置（2026-11-12）：workflow 本体 git rm；本文件由组件形态契约（49 用例）
改写为退役锁定；活文档引用同步清零（exception-point-inventory 点位 14 标注
退役、modules.toml M-OBS paths 移除、external-parts-registry 已退役表登记）；
引用面全仓扫描清零表
`evidence/a3-infra-watch-retirement-2026-11-12/scan-report.md`。
本契约锁定退役不回潮（退役连引用面条款：本体拆除≠引用面清零）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
INFRA_WATCH_WF = WORKFLOW_DIR / "infra-watch.yml"
INVENTORY_MD = REPO_ROOT / "docs" / "guides" / "exception-point-inventory.md"
MODULES_SPEC = REPO_ROOT / "docs" / "specs" / "modules.toml"

pytestmark = pytest.mark.schema


class TestInfraWatchRetired:
    """infra-watch 巡查件退役锁定（#647 件2/A3）。"""

    def test_workflow_file_removed(self) -> None:
        """infra-watch.yml 已删除（清零令活体件不保留）。"""
        assert not INFRA_WATCH_WF.exists(), (
            "infra-watch.yml 已随清零令退役删除（2026-11-12，#647 件2/A3）；"
            "巡查告警无承接、兜底 dispatch 目标已双因子停位，禁止复活——"
            "如需基建巡查须先经前门工单重裁（含承接面设计）"
        )

    def test_no_workflow_references_secret(self) -> None:
        """全 workflow 树零 INFRA_WATCH_GH_PAT 引用（凭证面随本体清零）。"""
        offenders = [
            path.name
            for path in sorted(WORKFLOW_DIR.glob("*.yml"))
            if "INFRA_WATCH_GH_PAT" in path.read_text(encoding="utf-8")
        ]
        assert not offenders, f"infra-watch 凭证引用残留：{offenders}"

    def test_no_workflow_references_patrol(self) -> None:
        """全 workflow 树零 infra-watch 名称引用（dispatch 源/路由面）。"""
        offenders = [
            path.name
            for path in sorted(WORKFLOW_DIR.glob("*.yml"))
            if "infra-watch" in path.read_text(encoding="utf-8")
        ]
        assert not offenders, f"infra-watch 名称引用残留：{offenders}"

    def test_inventory_point_14_notes_retirement(self) -> None:
        """exception-point-inventory 点位 14 标注退役（活文档历史可考）。"""
        content = INVENTORY_MD.read_text(encoding="utf-8")
        assert "~~14~~" in content, "点位 14 须按退役行形态标注（对齐点位 13 先例）"
        assert "2026-11-12" in content, "须载明 infra-watch 退役时点"

    def test_modules_toml_path_deregistered(self) -> None:
        """modules.toml 不再登记已删除的载体（路径存在性契约红面防护）。"""
        assert "infra-watch.yml" not in MODULES_SPEC.read_text(encoding="utf-8"), (
            "已删除载体不得残留在 M-OBS paths"
        )
