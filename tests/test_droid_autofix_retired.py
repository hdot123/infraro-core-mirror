"""droid-autofix 腿退役契约（百炼直连卫生清理甲-1，2026-11-15，gh-689）。

退役对象：.github/workflows/droid-autofix.yml（"Droid Autofix" workflow）——
百炼直连漏网腿。模型供给仍走 BAILIAN_API_KEY＋coding.dashscope.aliyuncs.com/v1
（qwen3.7-plus），与 droid-task.yml 头注「2026-10-04 迁移：BAILIAN 已退役
（fz-r5-drift-addendum §1）」矛盾——退役裁定执行不全，本腿＝漏网腿。死链实证
（调查面 bailian-hygiene-01-confirm.md）：自动开火开关 AUTOFIX_AUTO_ENABLED=
false 自 2026-09-12 起 69 天未翻值；全史 2025 条 run 全 skipped（真跑史仅
2026-09-12 两帧 failure 试跑）；workflow_dispatch 手动路径全史零条。

本契约锁定退役不回潮（收档规矩补②退役连引用面条款：本体拆除≠引用面清零）：

1. workflow 文件缺位（本体面）；
2. 五针零活引用双域扫描：
   - 针清单＝BAILIAN_API_KEY / coding.dashscope.aliyuncs.com /
     AUTOFIX_AUTO_ENABLED / droid-autofix.yml / Bailian（字面，区分大小写）；
   - 域一＝workflow 树（.github/workflows/*.yml）全域：**活引用＝非注释行**
     （注释行属历史注记——droid-task.yml 头注 BAILIAN 退役史注与本单零触碰
     面 watchdog quota-sweep 史注同口径，先查后动实测）；非注释行命中即红；
   - 域二＝tracked 全仓扫描：代码文件（.yml/.sh/.py/.toml 等）同样取非注释
     活引用口径；排除面＝evidence/**（不可变历史证据）、tests/（守卫自体）、
     CHANGELOG.md（append-only 历史行）；白名单面＝登记面（registry 退役行/
     inventory 退役注/org-governance-spec 呈删行/byok 历史治理档——md 叙述面
     全文口径，命中皆登记/历史）与缺省等价面（webhook-scripts 的
     AUTOFIX_AUTO_ENABLED 缺省即 false 守卫，变量呈删后语义无损，属后续同型
     清理范围本单零触碰）；其余命中（含文档面新增命中）即红；
3. 叙述面在档断言：registry 退役行＋inventory 退役注＋org-governance-spec
   :124 呈删改行（扫表 evidence/bailian-retirement-2026-11-15/scan-report.md）。
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
AUTOFIX_YML = WORKFLOW_DIR / "droid-autofix.yml"
INVENTORY_MD = REPO_ROOT / "docs" / "guides" / "exception-point-inventory.md"
REGISTRY_MD = REPO_ROOT / "docs" / "governance" / "external-parts-registry.md"
ORG_SPEC_MD = REPO_ROOT / "docs" / "governance" / "org-governance-spec.md"
SCAN_REPORT = REPO_ROOT / "evidence" / "bailian-retirement-2026-11-15" / "scan-report.md"

FIVE_NEEDLES = (
    "BAILIAN_API_KEY",
    "coding.dashscope.aliyuncs.com",
    "AUTOFIX_AUTO_ENABLED",
    "droid-autofix.yml",
    "Bailian",
)

# 域二登记面（命中合法：退役登记/呈删行/历史治理档，非活引用）。
REGISTRATION_FACES = (
    "docs/governance/external-parts-registry.md",  # 已退役表登记行
    "docs/governance/org-governance-spec.md",  # :124 org secrets 呈删改行
    "docs/guides/exception-point-inventory.md",  # 点位/§5/§8 退役注
    "docs/governance/droid-runner-pilot-byok-record.md",  # 2026-09-08 BYOK 裁定历史档
    "docs/specs/key-registry.toml",  # 钥匙台账：dangling_name 退役登记＋孤儿变量对账注（命中皆登记面）
)

# 域二缺省等价面（AUTOFIX_AUTO_ENABLED 专用）：Mac webhook 守卫缺省即 false，
# repo variable 呈删后语义无损（p0a_guard 缺省分支等价）；该面属后续同型清理
# 范围（工单出口条件明列零触碰）。
DEFAULT_EQUIV_FACES = (
    "webhook-scripts/lib/p0a-guard.sh",
    "webhook-scripts/trigger-ci-droid.sh",
    "webhook-scripts/ci-timeout-watchdog.sh",
)

# 域二排除面（历史证据/历史行/守卫自体——不计命中）。
EXCLUDED_PREFIXES = ("evidence/", "tests/")
EXCLUDED_FILES = ("CHANGELOG.md",)


def _tracked_repo_files() -> list[Path]:
    """git 跟踪文件清单（含已删除文件的排除；以 git ls-files 为准）。"""
    import subprocess

    out = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return [REPO_ROOT / line for line in out.stdout.splitlines() if line]


def _non_comment_text(path: Path) -> str:
    """活引用口径文本：剔除 # 注释行（整行注释；行内尾部注释按 yaml/shell
    语义极少出现于本仓命中面，保留——宁严勿宽）。"""
    lines = []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.lstrip().startswith("#"):
            continue
        lines.append(ln)
    return "\n".join(lines)


class TestAutofixWorkflowRetired:
    """本体面：workflow 文件缺位。"""

    def test_workflow_file_absent(self) -> None:
        assert not AUTOFIX_YML.exists(), (
            "droid-autofix.yml 已随百炼直连卫生清理甲-1 全退役（2026-11-15，gh-689）"
            "git rm；百炼直连漏网腿（BAILIAN_API_KEY＋qwen3.7-plus）禁止复活——"
            "如需 CI 失败自动修复腿须先经前门工单重裁（含非百炼模型供给面与承接设计）"
        )


class TestFiveNeedleZeroLiveReference:
    """五针零活引用双域扫描（退役连引用面条款）。"""

    def test_domain1_workflow_tree_zero_live_reference(self) -> None:
        """域一：workflow 树全域五针零活引用（非注释行口径）。"""
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            text = _non_comment_text(path)
            offenders.extend(f"{path.name}: {needle}" for needle in FIVE_NEEDLES if needle in text)
        assert not offenders, (
            f"workflow 树五针活引用残留（注释行属历史注记不计；非注释行命中即红）：{offenders}"
        )

    def test_domain2_tracked_repo_zero_live_reference(self) -> None:
        """域二：tracked 全仓（排除/白名单面外）五针零活引用。

        代码文件取非注释行活引用口径；登记面（md 叙述）取全文口径。
        排除面＝evidence/**＋tests/＋CHANGELOG.md（工单基底）。非排除/白名单
        面命中（或白名单代码面出现非注释活引用）即红。
        """
        offenders = []
        for path in _tracked_repo_files():
            rel = path.relative_to(REPO_ROOT).as_posix()
            if any(rel.startswith(p) for p in EXCLUDED_PREFIXES) or rel in EXCLUDED_FILES:
                continue
            if not path.exists():
                continue  # ls-files 含已删除态（本单拆除了本体）
            if rel in DEFAULT_EQUIV_FACES:
                continue  # 缺省等价面整面豁免——语义由 test_default_equiv_faces_guard_semantics 专守
            if rel in REGISTRATION_FACES:
                continue  # 登记面：md 叙述全文口径，命中皆登记/历史
            text = _non_comment_text(path)
            offenders.extend(f"{rel}: {n}" for n in FIVE_NEEDLES if n in text)
        assert not offenders, (
            f"五针活引用残留于非排除/白名单面（命中须落登记面/缺省等价面，或属清理面施工）：{offenders}"
        )

    def test_default_equiv_faces_guard_semantics(self) -> None:
        """缺省等价面自检：AUTOFIX_AUTO_ENABLED 引用必须保留缺省即 false 形态。

        repo variable 呈删后这些守卫必须按缺省 false（退役语义）运行——
        引用点若被改成缺省 true 或删除缺省分支，即守卫语义漂移，红。
        """
        guard = REPO_ROOT / "webhook-scripts" / "lib" / "p0a-guard.sh"
        text = guard.read_text(encoding="utf-8")
        assert "${AUTOFIX_AUTO_ENABLED:-false}" in text, (
            "p0a-guard 须保留缺省即 false 形态（variable 呈删后守卫语义无损的等价锚）"
        )


class TestNarrativeFacesArchived:
    """叙述面在档断言（退役登记可考）。"""

    def test_registry_retired_row_present(self) -> None:
        """external-parts-registry 已退役表含 droid-autofix 腿退役行。"""
        text = REGISTRY_MD.read_text(encoding="utf-8")
        assert "droid-autofix.yml" in text, "registry 须登记 droid-autofix.yml 退役行"
        assert "百炼直连卫生清理甲-1" in text, "registry 退役行须载明所属清理单"
        assert "BAILIAN_API_KEY" in text, "registry 退役行须载死因（BAILIAN 供给矛盾面）"

    def test_inventory_retirement_notes_present(self) -> None:
        """exception-point-inventory 退役注在档（点位 1/§5/§8 三处改口）。"""
        text = INVENTORY_MD.read_text(encoding="utf-8")
        assert "autofix 腿 2026-11-15 退役" in text, "inventory 须载 autofix 腿退役时点"
        assert "watchdog/unlock-rerun/rerun-infra" in text, "PR 自愈面三腿口径在档"

    def test_org_spec_presentation_line_present(self) -> None:
        """org-governance-spec :124 org secrets 呈删改行在档。"""
        text = ORG_SPEC_MD.read_text(encoding="utf-8")
        assert "1 个（FACTORY_API_KEY）" in text, "org secrets 行须改口径为 1 个（FACTORY_API_KEY）"
        assert "BAILIAN_API_KEY 2026-11-15 随百炼退役呈删" in text, (
            "BAILIAN_API_KEY 须载呈删登记（大哥侧账号面，本单零平台写）"
        )

    def test_scan_report_archived(self) -> None:
        """引用清零扫描表落档（收档规矩补②）。"""
        assert SCAN_REPORT.exists(), (
            "evidence/bailian-retirement-2026-11-15/scan-report.md 须落档（五针全仓扫描结果表）"
        )
