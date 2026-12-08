"""Droid Autofix 腿退役契约（百炼直连卫生清理甲-1，2026-11-15，gh-689）。

沿革：
- 本文件原为 notify-only 失败过滤步契约（R1 — VAL-AF-001/VAL-AF-002）：
  过滤对象＝ci.yml 的 notify-ci-complete job（"Notify CI complete to
  webhook gateway"），该 job 是死通知腿，2026-11-11 整体退役
  （frontdoor-notify-leg），过滤步随之拆除并转退役锁定。
- 2026-11-15 甲-1 全退役（gh-689）：过滤步载体 droid-autofix.yml 本体
  git rm（百炼直连漏网腿——模型供给仍走 BAILIAN_API_KEY＋
  coding.dashscope.aliyuncs.com/v1，与 droid-task.yml 头注「BAILIAN
  2026-10-04 已退役」矛盾；死链实证＝AUTOFIX_AUTO_ENABLED=false 69 天未翻
  ＋全史 run 全 skipped＋dispatch 手动路径全史零条）。原读 yml 的
  _load/_steps 依赖拆除，守卫三面转纯文本/结构断言（不依赖已删除 yml）。

本契约锁定退役不回潮（退役连引用面条款：本体拆除≠引用面清零）：
- droid-autofix.yml 文件缺位；
- ci.yml 零 notify-ci-complete job（死通知腿本体面）；
- 全 workflow 树零六针字面量（死通知腿＋autofix 腿的名称/凭证/端点族）。
判定口径红线文件 check_zero_red.sh 不在扫描面（零 diff 裁定，排除名由
test_check_zero_red.py 既有契约自守）。
"""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
AUTOFIX_YML = WORKFLOW_DIR / "droid-autofix.yml"

RETIRED_NOTIFY_JOB_NAME = "Notify CI complete to webhook gateway"

# 六针：死通知腿族（job key/显示名/strict 开关/网关 URL/网关凭证/n8n 凭证）
# ＋autofix 腿名（随甲-1 退役一并锁定）。
RETIRED_NEEDLES = (
    "notify-ci-complete",
    RETIRED_NOTIFY_JOB_NAME,
    "WEBHOOK_NOTIFY_STRICT",
    "CI_NOTIFY_WEBHOOK_URL",
    "GATEWAY_GW_TOKEN",
    "N8N_CI_TOKEN",
)


class TestNotifyFilterRetired:
    """notify_filter 过滤面退役锁定（对象 job 与载体 workflow 均已不存在）。"""

    def test_autofix_workflow_file_absent(self):
        """droid-autofix.yml 缺位（甲-1 全退役本体面，防回潮）。"""
        assert not AUTOFIX_YML.exists(), (
            "droid-autofix.yml 已随百炼直连卫生清理甲-1 全退役（2026-11-15，gh-689）"
            "git rm，禁止复活——复活须先经前门工单重裁"
        )

    def test_ci_yml_no_notify_job(self):
        """ci.yml 零 notify-ci-complete job（死通知腿本体拆除面）。"""
        data = yaml.safe_load(CI_YML.read_text(encoding="utf-8"))
        assert "notify-ci-complete" not in data["jobs"]

    def test_workflow_tree_zero_retired_notify_literals(self):
        """全 workflow 树零退役腿字面量（死通知腿六针族）。

        判定口径红线文件 check_zero_red.sh 不在扫描面（红线零 diff 裁定，
        排除名由其自身契约守护）。
        """
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            text = path.read_text(encoding="utf-8")
            offenders.extend(
                f"{path.name}: {needle}" for needle in RETIRED_NEEDLES if needle in text
            )
        assert not offenders, f"退役腿字面量残留（须一并拆除）：{offenders}"


class TestNotifyFilterCarrierRetired:
    """过滤步载体（droid-autofix.yml）退役锁定——原 ctx/cap 步形态断言作废。

    原契约「ctx/cap 步在位」锚已删除的 yml；载体退役后对象不存在，过滤
    形态（notify-only 失败）结构性不可产——本组锁定载体缺位即足够。
    """

    def test_carrier_absent_so_notify_only_shape_unreachable(self):
        """载体缺位 ⇒ notify-only 失败形态不可产（锁定逻辑等价面）。"""
        assert not AUTOFIX_YML.exists(), (
            "过滤步载体已退役删除；载体在场即视为甲-1 退役回潮（禁止单独复刻"
            " notify_filter 步——test_workflow_tree_zero_retired_notify_literals 六针零字面量共守）"
        )
