"""pr_queue_controller 退役契约（step5 M2 · VAL-M2-004，2026-11-25）。

退役对象：PR merge-queue FIFO controller 双件——
`.github/workflows/pr-queue-controller.yml`（"PR Queue Controller" workflow）
与 `scripts/pr_queue_controller.sh`（控制器本体）。

裁定依据（零活体六面核验，evidence/step5-api-unification/m2/
40-prq-liveness-transcript.txt ＋裁定记录 41 号件）：

- workflow 页面 disabled_manually；末次触发 2026-11-07T09:44Z（18 天零触发，
  总史 4228 run 全终结于 11-07 停机批）；
- `PR_QUEUE_KILL_SWITCH=enabled`（P8-T5 fail-closed 定向：未设=停、
  enabled=止血停位、唯一开位=显式非 enabled 值）——默认关确认；
- 脚本唯一执行调用点＝本体 workflow 自调用；auto-merge 链对队头的消费
  已随 #740（刀6-M1b 1.1①）降级为只读信息位（isQueueHead 由 pipeline
  自算注入，triage 零调用控制器）；merge_board（#527 MERGED）承接排序层；
- 替换链 PR #526/#527 均 MERGED——triad「关单」步零事项；
- （标签介质更正，UT-R1 修复批 2026-11-25 dated correction，DF-7）原裁定记录
  41 号件与本 docstring 曾称「merge-queue / merge-queue-cooldown 标签介质已
  不存在」——实测两标签在仓在册（`gh label list --limit 200` 全量 52 条可
  见；原观察来自 gh 默认 30 条静默截断）。真实且充分的退役依据＝标签零在役
  消费（零 open PR 持标＋merge_board 零读写＋defaultLabels 零播种，锁定于
  test_auto_merge_escape_hatch::test_setup_labels_default_set_excludes_retired_queue_labels）；
- P8 批4 KNIFE-QUEUE 预定移交「老三件退役评估批」，本契约即该刀位落地。

本契约锁定退役不回潮（先例：tests/test_droid_autofix_retired.py——本体
拆除≠引用面清零）：

1. 本体缺位（yml＋sh 双件；文件复活即红）；
2. 四针零活引用双域扫描：
   - 针清单＝pr_queue_controller.sh / pr-queue-controller.yml /
     PR_QUEUE_KILL_SWITCH / `scripts/pr_queue_controller.sh tick`（执行串）；
   - 域一＝workflow 树（.github/workflows/*.yml）全域：**活引用＝非注释行**
     （注释行属历史注记——watchdog G1 注释对齐先例与 droid-task BAILIAN
     退役史注同口径）；非注释行命中即红；
   - 域二＝tracked 全仓扫描：代码文件（.yml/.sh/.py/.toml 等）同样取非注释
     活引用口径；排除面＝evidence/**（不可变历史证据）、tests/（守卫自体）、
     CHANGELOG.md（append-only 历史行）、.mission-research/（未跟踪暂存）；
     白名单面＝登记面叙述（md 全文口径，命中皆登记/历史注记）与三份 spec
     退役注（modules.toml/capabilities 注释行属登记正文）；其余命中即红；
3. 登记销账面：两 spec 零 prq 路径/锚条目＋wr 对平表零该对——
   「注释称退役＋登记仍在册」不一致态结构性不可回潮；
4. 复活通道在档：P8 rollback 文档三步锚存在（复活＝新裁定，走
   wall-registry-change 通道重登记，禁止注释级半复活）。
"""

from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
CONTROLLER_YML = WORKFLOW_DIR / "pr-queue-controller.yml"
CONTROLLER_SH = REPO_ROOT / "scripts" / "pr_queue_controller.sh"
MODULES_TOML = REPO_ROOT / "docs" / "specs" / "modules.toml"
CAPABILITIES_TOML = REPO_ROOT / "docs" / "specs" / "module-capabilities.toml"
KEY_REGISTRY_TOML = REPO_ROOT / "docs" / "specs" / "key-registry.toml"
ROLLBACK_DOC = REPO_ROOT / "evidence" / "p8" / "lock" / "rollback.md"

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

FOUR_NEEDLES = (
    "pr_queue_controller.sh",
    "pr-queue-controller.yml",
    "PR_QUEUE_KILL_SWITCH",
    "scripts/pr_queue_controller.sh tick",
)

# 域二登记面（命中合法：退役登记注/历史叙述/守卫自体）。
REGISTRATION_FACES = (
    "docs/specs/modules.toml",  # M-MERGE paths 退役销账注
    "docs/specs/module-capabilities.toml",  # entry 退役注＋probe_notes 裁定口径
    "docs/specs/key-registry.toml",  # DISPATCH_TOKEN notes 摘除注＋变量销账面
    "docs/guides/exception-point-inventory.md",  # 点位 6 退役注
    "docs/guides/evolution-inflight-pr-cap.md",  # FIFO 写者退役注
    "docs/guides/cancel-on-pr-closed.md",  # 选项 C 退役注
)

# 域二排除面（历史证据/历史行/守卫自体——不计命中）。
EXCLUDED_PREFIXES = ("evidence/", "tests/", ".mission-research/")
EXCLUDED_FILES = ("CHANGELOG.md",)


def _tracked_repo_files() -> list[Path]:
    """git 跟踪文件清单（以 git ls-files 为准；含已删除态由 exists() 过滤）。"""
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


class TestPrqControllerRetired:
    """本体面：workflow 与脚本双件缺位。"""

    def test_workflow_file_absent(self) -> None:
        assert not CONTROLLER_YML.exists(), (
            "pr-queue-controller.yml 已随 pr_queue_controller 退役批销账"
            "（2026-11-25，step5 M2 VAL-M2-004，git rm；零活体六面核验在案）"
            "禁止复活——FIFO 写队面复活须先经退役哨文档化通道重裁"
            "（P8 rollback 三步＋wall-registry-change 重登记）"
        )

    def test_controller_script_absent(self) -> None:
        assert not CONTROLLER_SH.exists(), (
            "pr_queue_controller.sh 已随退役批销账（2026-11-25，VAL-M2-004）"
            "——排序层现行载体＝merge_board（Projects v2 看板，#527）；"
            "脚本复活即登记/代码/文档三方一致性破口"
        )


class TestFourNeedleZeroLiveReference:
    """四针零活引用双域扫描（退役连引用面条款）。"""

    def test_domain1_workflow_tree_zero_live_reference(self) -> None:
        """域一：workflow 树全域四针零活引用（非注释行口径＋本体缺位双牙）。

        注释行属历史注记（watchdog G1「与 pr-queue-controller 同形制」
        史注、auto-merge-pipeline 退役批注均为本批登记的注记面）；
        本体文件名针（.yml/.sh）无论注释与否都算复活——载体在树即违退役，
        文件级 resurrection 由 TestPrqControllerRetired 独立锁。
        """
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            text = _non_comment_text(path)
            offenders.extend(f"{path.name}: {needle}" for needle in FOUR_NEEDLES if needle in text)
        assert not offenders, (
            f"workflow 树四针活引用残留（注释行属历史注记不计；非注释行命中即红）：{offenders}"
        )
        # 载体复活双牙：任何 workflow 内容点名本体文件（含注释行）即红——
        # 「先删哨再挂新引用」的漂白路径在本域不可静默通过。
        yml_carriers = [
            p.name
            for p in sorted(WORKFLOW_DIR.glob("*.yml"))
            if "pr-queue-controller.yml" in p.read_text(encoding="utf-8")
        ]
        assert yml_carriers == [], f"workflow 载体面点名 prq 本体文件（含注释行）: {yml_carriers}"

    def test_domain2_tracked_repo_zero_live_reference(self) -> None:
        """域二：tracked 全仓（排除/白名单面外）四针零活引用。

        代码文件取非注释行活引用口径；登记面（md/叙述）取全文口径。
        排除面＝evidence/**＋tests/＋CHANGELOG.md＋.mission-research/。
        非排除/白名单面命中即红。
        """
        offenders = []
        for path in _tracked_repo_files():
            rel = path.relative_to(REPO_ROOT).as_posix()
            if any(rel.startswith(p) for p in EXCLUDED_PREFIXES) or rel in EXCLUDED_FILES:
                continue
            if not path.exists():
                continue
            if rel in REGISTRATION_FACES:
                continue
            text = _non_comment_text(path)
            offenders.extend(f"{rel}: {n}" for n in FOUR_NEEDLES if n in text)
        assert not offenders, (
            f"四针活引用残留于非排除/白名单面（命中须落登记面，或属清理面施工）：{offenders}"
        )


class TestRegistryWriteoffFaces:
    """登记销账面：两 spec 零 prq 条目——「注释称退役＋登记仍在册」不可回潮。"""

    def test_modules_toml_zero_prq_paths(self) -> None:
        data = tomllib.loads(MODULES_TOML.read_text(encoding="utf-8"))
        hits = [
            f"{m['id']}: {p}"
            for m in data["module"]
            for p in m["paths"]
            if "pr_queue_controller" in p or "pr-queue-controller" in p
        ]
        assert hits == [], f"modules.toml paths 残留 prq 登记条目: {hits}"

    def test_capabilities_toml_zero_prq_entries(self) -> None:
        raw = CAPABILITIES_TOML.read_text(encoding="utf-8")

        # 合法命中面：注释行（登记正文退役注）＋带销账/退役时点注记的赋值行
        # （wildcard.scope 27→26 注记、probe_notes 裁定口径——均以「退役」/
        # 「销账」时点语承载，属登记叙述非条目残留）。
        def _writeoff_note(ln: str) -> bool:
            return ("退役" in ln or "销账" in ln) and "2026-11-25" in ln

        offenders = [
            f"line {i}: {ln.strip()}"
            for i, ln in enumerate(raw.splitlines(), 1)
            if ("pr_queue_controller" in ln or "pr-queue-controller" in ln)
            and not ln.lstrip().startswith("#")
            and not _writeoff_note(ln)
        ]
        assert offenders == [], (
            f"module-capabilities.toml 非注释行 prq 条目残留（entry/callers/guard_test/"
            f"events 注记计数除外——注释行属登记正文）: {offenders}"
        )
        data = tomllib.loads(raw)
        mm = data["module"]["M-MERGE"]
        assert not any(
            "pr-queue-controller" in ref
            for face in ("internal", "external", "workflow")
            for ref in mm["callers"][face]
        ), "M-MERGE callers 残留 prq 锚"
        assert all("pr-queue-controller" not in ref for ref in mm["entry"]), (
            "M-MERGE entry 残留 prq 路径"
        )
        qg = data["module"]["M-QG"]
        assert not any("pr-queue-controller" in ref for ref in qg["callers"]["internal"]), (
            "M-QG callers.internal 残留 prq 锚"
        )

    def test_wr_pairs_table_zero_prq_pair(self) -> None:
        """collab 契约 wr 对平表零 prq 对（与登记 events_consumed 同源收缩）。

        针形说明（UT-R1 修复批 2026-11-25，DF-3）：原针 `"pr-queue-controller.yml"`
        带前导双引号，对全路径键形态 `".github/workflows/pr-queue-controller.yml"`
        永不匹配（引号前是 `/`），探针空转——DF-3 修正为无前导引号针形；修正后
        对退役前真树（504974b 携该对）注入即红（负探针留痕 58 号件）。"""
        text = (REPO_ROOT / "tests" / "test_api_collab_contract.py").read_text(encoding="utf-8")
        assert ".github/workflows/pr-queue-controller.yml" not in text.replace("#", ""), (
            "wr 对平表残留 prq 对（13→11 对收缩被回退即登记/测试漂移）"
        )

    def test_key_registry_zero_prq_variable(self) -> None:
        """key-registry repo_variable 表零 PR_QUEUE_KILL_SWITCH 条目。"""
        data = tomllib.loads(KEY_REGISTRY_TOML.read_text(encoding="utf-8"))
        names = {v["name"] for v in data["repo_variable"]}
        assert "PR_QUEUE_KILL_SWITCH" not in names, (
            "PR_QUEUE_KILL_SWITCH 已随退役批销账——repo_variable 重新登记即红"
            "（防幽灵变量回潮；变量复活须连本体裁定同步）"
        )


class TestRevivalChannelArchived:
    """复活通道在档断言（复活=新裁定，走文档化三步）。"""

    def test_p8_rollback_channel_present(self) -> None:
        """P8 rollback 文档载明 PR_QUEUE_KILL_SWITCH→disabled 三步复活路径。"""
        assert ROLLBACK_DOC.is_file(), "evidence/p8/lock/rollback.md 须在档（复活通道真源）"
        text = ROLLBACK_DOC.read_text(encoding="utf-8")
        assert "PR_QUEUE_KILL_SWITCH" in text, "rollback 须载 kill switch 翻值步"
        assert "pr-queue-controller" in text, "rollback 须载页面 enable 步锚"

    def test_retirement_verdict_archived(self) -> None:
        """裁定记录＋零活体 transcript 双件在档（退役裁定的证据真源）。"""
        evidence = REPO_ROOT / "evidence" / "step5-api-unification" / "m2"
        assert (evidence / "41-prq-retirement-verdict-record.md").is_file()
        assert (evidence / "40-prq-liveness-transcript.txt").is_file()
