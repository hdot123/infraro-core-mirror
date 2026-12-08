"""Droid CLI 安装防遮蔽契约测试（INFRA-1053）＋ autofix 载体退役锁定（gh-689）。

历史回归保护（INFRA-1053，run 34678442362）：下载式 Droid CLI 安装步骤必须
无条件做 GITHUB_PATH 前置接线并校验生效二进制，禁止 ``if ! command -v droid``
存在性守卫。

背景（run 34678442362，2026-09-12）：pve runner 预装 /usr/local/bin/droid
（Layer 1 离线化旧版 0.208.1）。旧安装逻辑 ``if ! command -v droid`` 在宿主
PATH 命中时跳过接线循环，GITHUB_PATH 从未写入安装目录，后续步骤静默解析到
被遮蔽的旧版二进制——安装器装 0.218.1、实际执行 0.208.1，droid exec 以
num_turns=0 / "Exec failed" 崩溃，droid-task.yml 兜底创建失败 Issue
（INFRA-1053）。9/14 run 34816858939 证明遮蔽持续存在（成功也是侥幸）。

2026-11-15 甲-1 全退役（百炼直连卫生清理，gh-689）：唯一纯下载式载体
droid-autofix.yml（自愈执行器；安装逻辑源头 droid-runner-pilot.yml 已按
BYOK 裁定移除，治理记录归档于
docs/governance/droid-runner-pilot-byok-record.md）已随腿整体 git rm。
本契约相应转换：
- 纯下载式载体清点＝零（「零下载式载体在役」定性，TestShadowingGuardScope）；
- TestDroidCliInstallShadowingGuard 参数化夹具改零载体直通——守卫断言改为
  遍历现行清点（当前为空集即直通全绿）；若未来出现新的纯下载式载体，
  断言自动重新武装（对该载体强制 INFRA-1053 全套义务）。

残余的 ``app.factory.ai/cli`` 引用均属 D1-c 宿主候选择优形态的 fallback 腿
（droid-task.yml / droid-review-lead.yml：宿主双路径皆缺失才下载），是
host-first 反向契约（宿主优先、版本门限）的在役自守对象
（test_droid_cli_host_first.py），不在本契约强制范围。

droid-review*.yml 与 droid-task.yml 的 host-first / 候选择优是相反契约
（见 test_droid_cli_host_first.py 与 test_droid_task_executor.py），不在本
契约覆盖范围。
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
AUTOFIX = WORKFLOW_DIR / "droid-autofix.yml"

INSTALL_STEP_NAME = "Install Droid CLI"
DOWNLOAD_SOURCE = "app.factory.ai/cli"
# D1-c 宿主候选择优标记：含此标记的安装步是「host-first 选择 + 缺失才 fallback
# 下载」形态（host-first 反向契约自守对象），不属于纯下载式载体。
HOST_SELECTION_MARKER = "HOST_CANDIDATES"


def _pure_download_carriers() -> list[tuple[str, str]]:
    """清点 workflow 树中的纯下载式安装载体（(文件名, 安装步脚本) 列表）。

    纯下载式载体＝含 ``Install Droid CLI`` 步、脚本引用 ``app.factory.ai/cli``
    且不含 D1-c 宿主候选择优标记（HOST_CANDIDATES）的步骤。甲-1 退役后该
    清点为空集；新载体出现即自动进入清点并被守卫断言强制。
    """
    carriers: list[tuple[str, str]] = []
    for path in sorted(WORKFLOW_DIR.glob("*.yml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        for job in data.get("jobs", {}).values() or []:
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict) or step.get("name") != INSTALL_STEP_NAME:
                    continue
                script = str(step.get("run") or "")
                if DOWNLOAD_SOURCE in script and HOST_SELECTION_MARKER not in script:
                    carriers.append((path.name, script))
    return carriers


class TestShadowingGuardScope:
    """契约范围（甲-1 退役锁定）：工作流缺位＋零下载式安装载体在役定性。"""

    def test_autofix_carrier_removed(self) -> None:
        """唯一纯下载式载体 droid-autofix.yml 已随甲-1 退役删除。"""
        assert not AUTOFIX.exists(), (
            "droid-autofix.yml 已随百炼直连卫生清理甲-1 全退役（2026-11-15，gh-689）"
            "git rm；该文件是 INFRA-1053 契约的唯一纯下载式载体，复活须先经前门工单重裁"
        )

    def test_zero_pure_download_carriers_in_service(self) -> None:
        """全 workflow 树零纯下载式安装载体（「零下载式载体在役」定性锚）。

        非排除面命中即红：新 ``Install Droid CLI`` 步引用官方安装源而不做
        D1-c 宿主候选择优（或零下载式直装）即视为纯下载式载体回流。
        """
        carriers = _pure_download_carriers()
        assert not carriers, (
            "纯下载式 Droid CLI 安装载体回流（须走 D1-c 宿主候选择优或零下载式"
            f"安装，并落 INFRA-1053 防遮蔽义务）：{[name for name, _ in carriers]}"
        )

    def test_residual_download_references_are_host_selection_fallback(self) -> None:
        """残余 ``app.factory.ai/cli`` 引用全部属 D1-c 宿主候选择优 fallback 腿。

        定性口径：凡安装步引用下载源，脚本必须含 HOST_CANDIDATES 标记
        （宿主双路径择优在位、下载仅为双路径皆缺失时的 fallback）——该形态
        由 test_droid_cli_host_first.py 反向契约在役自守；不含标记即纯下载式
        载体，上一条清点锚会红。
        """
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8"))
            except yaml.YAMLError:
                continue
            if not isinstance(data, dict):
                continue
            for job in data.get("jobs", {}).values() or []:
                if not isinstance(job, dict):
                    continue
                for step in job.get("steps") or []:
                    if not isinstance(step, dict):
                        continue
                    script = str(step.get("run") or "")
                    if DOWNLOAD_SOURCE in script and HOST_SELECTION_MARKER not in script:
                        offenders.append(path.name)
        assert not offenders, f"非 D1-c 形态的下载源引用残留：{offenders}"

    def test_droid_review_host_first_contract_untouched(self) -> None:
        """host-first 宿主优先契约不应被本修复移除（与本契约相反方向）。

        见 test_droid_cli_host_first.py：review 链路刻意宿主优先（Layer 1
        离线化预装 + 版本 ≥0.200 门限），与下载式载体的 fresh-install-first
        是两个相反契约，互不覆盖。
        """
        # 班长换装（2026-10-29）：Install Droid CLI 步单源于 lead reusable
        # （自仓壳零内联安装步；分片 reusable 已随 retire-shards-and-archive
        # 退役）——host-first 锚点落 lead 载体 pass-1/pass-2 两处。
        for path in (REPO_ROOT / ".github" / "workflows" / "droid-review-lead.yml",):
            raw = path.read_text(encoding="utf-8")
            assert "command -v droid" in raw, f"{path.name} host-first 宿主探测不应被本修复移除"
            assert "-ge 200" in raw, f"{path.name} 宿主版本门限不应被移除"
        shell_raw = (REPO_ROOT / ".github" / "workflows" / "droid-review.yml").read_text(
            encoding="utf-8"
        )
        assert "Install Droid CLI" not in shell_raw, "自仓壳不得残留内联安装步（单源 reusable）"


class TestDroidCliInstallShadowingGuard:
    """INFRA-1053：安装产物必须前置接线并校验生效二进制（防宿主旧版遮蔽）。

    甲-1 退役后纯下载式载体清点为零——以下守卫断言对现行清点直通全绿；
    若未来出现新的纯下载式载体（进入 _pure_download_carriers() 清点），
    断言自动重新武装，对该载体逐条强制 INFRA-1053 义务。
    """

    def test_no_existence_guard_around_path_wiring(self) -> None:
        """禁止 ``if ! command -v droid`` 存在性守卫包住接线循环。

        宿主预装 droid 时该守卫使接线被跳过，GITHUB_PATH 永不写入——
        这正是 run 34678442362 的失败根因。
        """
        for name, script in _pure_download_carriers():
            assert "if ! command -v droid" not in script, (
                f"{name}: 禁止用 command -v 存在性守卫包住 PATH 接线"
                "（宿主预装旧版时会静默跳过接线）"
            )

    def test_probes_install_destination_unconditionally(self) -> None:
        """安装后必须无条件探测安装产物路径（~/.factory/bin、~/.local/bin、/usr/local/bin）。"""
        for name, script in _pure_download_carriers():
            assert '"$HOME/.factory/bin"' in script, f"{name}: 缺少 ~/.factory/bin 探测"
            assert '"$HOME/.local/bin"' in script, f"{name}: 缺少 ~/.local/bin 探测"

    def test_wires_github_path_after_install(self) -> None:
        """安装产物目录必须无条件写入 GITHUB_PATH（后续步骤解析新版）。"""
        for name, script in _pure_download_carriers():
            assert '>> "$GITHUB_PATH"' in script, f"{name}: 缺少 GITHUB_PATH 接线"
            wiring_at = script.index('>> "$GITHUB_PATH"')
            download_at = script.index(DOWNLOAD_SOURCE)
            assert download_at < wiring_at, f"{name}: GITHUB_PATH 接线必须发生在安装之后"

    def test_exports_path_for_current_step(self) -> None:
        """当前步骤内必须 export PATH（GITHUB_PATH 只对后续步骤生效）。

        不 export 时本步内的遮蔽校验会拿宿主旧版误报/漏报。
        """
        for name, script in _pure_download_carriers():
            assert "export PATH=" in script, (
                f"{name}: 缺少步骤内 export PATH（GITHUB_PATH 不影响当前步骤的 PATH 解析）"
            )

    def test_effective_binary_must_match_installed(self) -> None:
        """生效二进制与安装产物不一致时必须显式报错（禁止静默用旧版）。"""
        for name, script in _pure_download_carriers():
            assert "::error::PATH shadowing" in script, (
                f"{name}: 缺少遮蔽显式报错（生效二进制 ≠ 安装产物时应 fail-fast）"
            )

    def test_missing_binary_fails_explicitly(self) -> None:
        """探测不到安装产物时必须显式报错（不允许静默落到宿主二进制）。"""
        for name, script in _pure_download_carriers():
            assert "::error::droid binary not found" in script, (
                f"{name}: 缺少安装产物缺失的显式报错"
            )

    def test_effective_version_logged(self) -> None:
        """安装产物与生效二进制路径都必须输出（CI 日志可审计遮蔽）。"""
        for name, script in _pure_download_carriers():
            assert "droid installed at:" in script, f"{name}: 缺少安装产物路径输出"
            assert "droid effective at:" in script, f"{name}: 缺少生效二进制路径输出"
            assert "droid --version" in script, f"{name}: 缺少生效版本输出"

    def test_probes_fresh_install_only(self) -> None:
        """探测必须带 mtime 新鲜度门禁（防宿主预装旧版冒充安装产物）。

        droid-review R2（2026-10-04）：无新鲜度判定时，宿主 stale
        /usr/local/bin/droid（INFRA-1053 的 0.208.1）会被探测循环选中，
        EFFECTIVE == DROID_BIN 自我确认后静默跑旧版——探测必须证明候选是
        本轮安装产物（mtime >= 安装前时刻），证明不了就拒绝。
        """
        for name, script in _pure_download_carriers():
            assert "PRE_INSTALL_TS=$(date +%s)" in script, f"{name}: 缺少安装前时间戳基准"
            assert '[ "$bin_ts" -ge "$PRE_INSTALL_TS" ]' in script, (
                f"{name}: 缺少 mtime >= 安装前时刻的新鲜度判定"
            )
            assert "refusing host-preinstalled binaries" in script, (
                f"{name}: 无新装产物时必须显式拒绝宿主预装二进制（fail-closed，不回落）"
            )

    def test_host_resolution_audited_before_wiring(self) -> None:
        """接线前必须记录宿主解析结果（遮蔽审计）。

        droid-review R2：export PATH 后 EFFECTIVE 恒等于 DROID_BIN，路径
        比较无法探测遮蔽；接线前的 command -v 结果才是后续步骤（GITHUB_PATH
        生效前）会命中的二进制，必须进日志供审计。
        """
        for name, script in _pure_download_carriers():
            assert "HOST_SHADOW=$(command -v droid || true)" in script, (
                f"{name}: 缺少接线前宿主解析审计"
            )
            wiring = script.index("export PATH=")
            audit = script.index("HOST_SHADOW=$(command -v droid || true)")
            assert audit < wiring, f"{name}: 宿主解析审计必须发生在 export PATH 接线之前"
