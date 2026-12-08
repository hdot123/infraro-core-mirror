"""文档契约测试（docs-and-governance feature）。

锁定 docs/onboarding/consumer-onboarding.md 与 docs/architecture.md 的公告链路文档契约：
- consumer-onboarding.md 含"升级分发（公告规则）"章节
- 七项语义齐全（声明即接入 / 接单形态 / 公告粒度 / 同 tag 幂等 / Mac 离线兜底 /
  已知限制 / 与 §5 手动 bump 边界划分）
- 已知限制必须包含 2026-09-04 平台行为实证（draft→publish 对旧 release 不触发）
- 无夸大措辞（"必达" / "保证送达" / "100%" 类关键词零命中）
- docs/architecture.md 含公告链路章节
- 链路要素与生产配置逐项一致（活腿＝轮询；推送腿 2026-11-11 退役，见
  test_architecture_chain_elements_consistent）

2026-11-11（frontdoor-notify-leg）：release-announce 推送腿退役删除——
本文件原推送面休眠断言（RELEASE_BROADCAST_URL 删除即休眠/可唤醒）随载体
退役改写：休眠装置本身仍真实（secret 摘除），但「恢复 secret 即唤醒推送」
已不可达（上游转发域名死），断言改锁「退役注在档＋活腿（轮询）语义完整」。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
ONBOARDING_PATH = REPO_ROOT / "docs" / "onboarding" / "consumer-onboarding.md"
ARCHITECTURE_PATH = REPO_ROOT / "docs" / "architecture.md"
README_PATH = REPO_ROOT / "README.md"
RELEASE_MANIFEST_PATH = REPO_ROOT / ".release-please-manifest.json"


def _load_onboarding() -> str:
    """Load consumer-onboarding.md content."""
    if not ONBOARDING_PATH.exists():
        pytest.fail(f"consumer-onboarding.md not found at {ONBOARDING_PATH}")
    return ONBOARDING_PATH.read_text(encoding="utf-8")


ACTIONLINT_TEMPLATE_PATH = REPO_ROOT / "docs" / "onboarding" / "templates" / "actionlint.yaml"
RUNNER_TOOLS_PATH = REPO_ROOT / "runner-tools.toml"

# ── pin 同步契约（step5 M3 · VAL-M3-003）──────────────────────────────────
# 活跃文档/模板不得示范旧 pin 或诱导照抄：旧版本锚（v0.18.4 示例 pin、
# v0.19.0 镜像安装 pin）已随 M3 docs-pin-sync 批清除。历史取证档
# （evidence/）保留旧表述属预期，不在本锁扫描面。

# 活跃消费接入面（docs/onboarding/ 树＝复制即用的接入指南与模板）。
_ONBOARDING_DOC = REPO_ROOT / "docs" / "onboarding" / "consumer-onboarding.md"
_TEMPLATE_DIR = REPO_ROOT / "docs" / "onboarding" / "templates"


def _iter_active_onboarding_text_files():
    """活跃接入面文本件（指南＋模板；actionlint.yaml 无版本语义，仍一并扫）。"""
    yield _ONBOARDING_DOC
    yield from sorted(p for p in _TEMPLATE_DIR.iterdir() if p.is_file())


class TestActiveDocPinSync:
    """VAL-M3-003：活跃文档/模板零旧 pin、零诱导照抄旧锚。

    背景：consumer-onboarding 曾示例 `git+ …@v0.18.4`（旧 pin，AI 照抄诱导
    源）、入口文档曾写镜像安装 `@v0.19.0`（真源口径已至 v0.34.0）。本类把
    「活跃面零旧 pin」升级为契约锁：再引旧锚即红。
    """

    def test_no_retired_example_pins_in_active_onboarding(self):
        """活跃接入面（指南＋模板）不得出现已退役示例 pin v0.18.4 / v0.19.0。"""
        offenders = []
        for path in _iter_active_onboarding_text_files():
            for line_num, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                if re.search(r"v0\.18\.4|v0\.19\.0", line):
                    offenders.append(f"{path.relative_to(REPO_ROOT)}:{line_num}: {line.strip()}")
        assert not offenders, "活跃接入面出现已退役 pin（v0.18.4/v0.19.0）:\n" + "\n".join(
            offenders
        )

    def test_onboarding_pyproject_pin_example_is_placeholder(self):
        """指南 pyproject 依赖 pin 示例必须是 <release-tag> 占位符＋分发名正名。

        v0.18.4 旧示例是照抄诱导源；占位符强制读者去 releases 页核对实际
        tag。分发名自 2026-09-30 起为 infraro-core（infra-core 被第三方占用），
        示例不得再用旧分发名。
        """
        raw = _ONBOARDING_DOC.read_text(encoding="utf-8")
        assert "<release-tag>" in raw, "指南缺 <release-tag> 占位符 pin 示例"
        assert "infra-core @" not in raw, (
            "指南仍用旧分发名 infra-core（2026-09-30 起正名 infraro-core）"
        )

    def test_thin_caller_template_pins_carry_no_copy_warning(self):
        """模板 pin 行必须带「勿照抄」口径：快照基线锚＋消费仓主权声明。

        模板 pin（7fe49b0）是复制时的快照基线，非推荐锚；模板注释须明示
        升级归消费仓主权，防止照抄旧 SHA。
        """
        for name in ("evolution-scan.thin-caller.yml", "evolution-heartbeat.thin-caller.yml"):
            path = _TEMPLATE_DIR / name
            uses_lines = [
                line
                for line in path.read_text(encoding="utf-8").splitlines()
                if "uses: hdot123/infraro-core/" in line
            ]
            assert uses_lines, f"{name} 缺引擎 uses 行"
            for line in uses_lines:
                assert "勿照抄" in line and "消费仓主权" in line, (
                    f"{name} uses 行缺勿照抄/消费仓主权口径: {line.strip()}"
                )


class TestReadmeInstallPinSync:
    """VAL-M3-003 user-testing 轮1 NBI-1：入口文档镜像安装 pin == 发版清单版本。

    README 安装段 `pip install git+ …infraro-core-mirror.git@vX.Y.Z` 是活跃
    消费接入面（非历史档），其 pin 必须与 `.release-please-manifest.json`
    的「.」版本一致——发版链 bump 漏改入口文档即红（防照抄旧锚回归；
    姊妹锁 TestActiveDocPinSync 管旧字面量零出现，本类管版本面相等）。
    """

    def test_readme_mirror_pin_equals_release_manifest(self) -> None:
        manifest = json.loads(RELEASE_MANIFEST_PATH.read_text(encoding="utf-8"))
        expected = manifest.get(".")
        assert expected, "发版清单缺「.」版本键（manifest 口径漂移）"
        raw = README_PATH.read_text(encoding="utf-8")
        pins = re.findall(
            r"pip install git\+https://github\.com/hdot123/infraro-core-mirror\.git@(\S+)",
            raw,
        )
        assert pins, "README 镜像安装 pin 行缺失（消费接入面被移除？）"
        mismatches = [pin for pin in pins if pin != f"v{expected}"]
        assert not mismatches, (
            f"README 安装 pin {mismatches} != 发版清单 v{expected}——发版 bump 漏同步入口文档 pin"
        )

    def test_readme_pin_prose_carries_auto_bump_note(self) -> None:
        """pin 行附近散文须带「发版公告链路自动接单 bump」口径（防快照锚措辞回潮）。"""
        raw = README_PATH.read_text(encoding="utf-8")
        assert "发版公告链路自动接单" in raw or "升级由发版公告链路自动接单 bump" in raw, (
            "README 安装段缺自动 bump 口径（快照锚措辞须带升级语义）"
        )


class TestOnboardingRunnerLabelContract:
    """onboarding runner 标签契约（M-GOV 刀2-MG-11，VAL-MGOV-004）。

    模板与 SSOT 两文件经 yaml/tomllib 解析后 labels 集合精确相等（与 M-TIERS
    R1 收敛口径一致）；consumer-onboarding.md 分发链文案含 pve-linux 引用。
    本类对两被读文件零改动，仅锁漂移。
    """

    def test_template_labels_equal_ssot_labels(self):
        import tomllib

        import yaml

        assert ACTIONLINT_TEMPLATE_PATH.exists(), f"模板缺失：{ACTIONLINT_TEMPLATE_PATH}"
        assert RUNNER_TOOLS_PATH.exists(), f"SSOT 缺失：{RUNNER_TOOLS_PATH}"

        template_doc = yaml.safe_load(ACTIONLINT_TEMPLATE_PATH.read_text(encoding="utf-8"))
        template_labels = set(template_doc["self-hosted-runner"]["labels"])

        ssot_doc = tomllib.loads(RUNNER_TOOLS_PATH.read_text(encoding="utf-8"))
        ssot_labels = set(ssot_doc["runner"]["labels"])

        assert template_labels == ssot_labels, (
            f"onboarding actionlint 模板 labels 与 runner-tools.toml [runner].labels "
            f"漂移（M-TIERS R1 收敛口径：两集合精确相等）："
            f"模板={sorted(template_labels)} SSOT={sorted(ssot_labels)}"
        )
        assert "pve-linux" in template_labels, "pve-linux 标签必须保持（全部 CI job 载体）"

    def test_onboarding_dispatch_chain_references_pve_linux(self):
        """分发链文案含 pve-linux 引用（复制模板与缺标签报错说明两处读取校验）。"""
        content = _load_onboarding()
        assert "pve-linux" in content, "接入指南必须含 pve-linux runner 标签引用"
        # 分发链两处锚点：模板复制安装步 + unknown-label 排障注
        assert "templates/actionlint.yaml" in content, (
            "接入指南必须含模板分发锚点（cp templates/actionlint.yaml 安装步）"
        )
        assert "unknown-label" in content, (
            "接入指南必须含缺标签报错说明（actionlint unknown-label 排障注）"
        )


def _load_architecture() -> str:
    """Load docs/architecture.md content."""
    if not ARCHITECTURE_PATH.exists():
        pytest.fail(f"architecture.md not found at {ARCHITECTURE_PATH}")
    return ARCHITECTURE_PATH.read_text(encoding="utf-8")


def test_onboarding_announcement_section_exists():
    """consumer-onboarding.md 含"升级分发（公告规则）"章节。"""
    content = _load_onboarding()
    # 章节标题匹配（支持中文或英文同义标题）
    pattern = r"^##\s+.*(?:升级分发|公告规则|announcement|broadcast).*"
    match = re.search(pattern, content, re.MULTILINE | re.IGNORECASE)
    assert match is not None, (
        "consumer-onboarding.md must contain a section about upgrade announcement / broadcast rules"
    )


def test_onboarding_seven_semantics_complete():
    """七项语义齐全（声明即接入 / 接单形态 / 公告粒度 / 同 tag 幂等 /
    Mac 离线兜底 / 已知限制 / 与 §5 边界划分）。"""
    content = _load_onboarding()

    # 语义①：声明即接入（engineConsumer: true）
    assert re.search(r"engineConsumer:\s*true", content), (
        "Must mention engineConsumer: true as the routing key"
    )

    # 语义②：接单形态（droid 会话 / release-gateway skill）
    assert re.search(r"(?:droid\s+会话|session|release-gateway)", content), (
        "Must mention droid session or release-gateway skill for order-taking"
    )

    # 语义③：公告粒度（每次 release 含 patch）
    assert re.search(r"(?:每次|全量|含\s*patch|every\s+release)", content, re.IGNORECASE), (
        "Must mention announcement granularity includes every release with patch"
    )

    # 语义④：同 tag 幂等（幂等锁 / 重复公告）
    assert re.search(r"(?:幂等|idempotent|per-tag\s+锁|重复)", content, re.IGNORECASE), (
        "Must mention per-tag idempotency"
    )

    # 语义⑤：Mac 离线兜底（下次发版 / 手动 reconcile）
    assert re.search(
        r"(?:Mac\s+离线|离线.*兜底|手动\s*reconcile|下次发版)", content, re.IGNORECASE
    ), "Must mention Mac offline fallback (next release or manual reconcile)"

    # 语义⑥：已知限制（HTTP 200 ≠ 接单成功 / 离线窗口）
    assert re.search(
        r"(?:HTTP\s+200|200\s*≠|已知限制|known\s+limitation)", content, re.IGNORECASE
    ), "Must mention known limitations (HTTP 200 ≠ success, offline window)"

    # 语义⑦：与 §5 手动 bump 边界划分（已声明 vs 未声明）
    assert re.search(r"(?:§5|手动\s*bump|边界划分|未声明.*手动)", content, re.IGNORECASE), (
        "Must clarify boundary with §5 manual bump guide"
    )


def test_onboarding_platform_behavior_limitation():
    """已知限制必须包含 2026-09-04 平台行为实证（draft→publish 对旧 release 不触发）。"""
    content = _load_onboarding()

    # 平台行为：draft→publish 重发对旧 release 不触发
    assert re.search(
        r"(?:draft.*publish|旧\s*release|tag\s+commit.*早于|2026-09-04)",
        content,
        re.IGNORECASE,
    ), (
        "Known limitations must mention 2026-09-04 platform behavior: "
        "draft→publish re-publish of old releases (tag commit earlier than workflow) does not trigger"
    )


def test_onboarding_retry_window_clarification():
    """M2 scrutiny 纠偏 3a：必须明确重试窗口仅限 run 内 15-30s（--retry 3），窗口级离线不重试不补发。"""
    content = _load_onboarding()

    # 必须提及 run 内有限重试（--retry 3 / 15-30s）
    assert re.search(
        r"(?:run\s+内.*有限.*重试|15-30s.*curl.*重试|--retry\s+3)",
        content,
        re.IGNORECASE,
    ), (
        "Must clarify retry window: run-level 15-30s curl retry (--retry 3), window-level offline not retried"
    )


def test_onboarding_dirty_tree_tracked_scope():
    """M2 scrutiny 纠偏 3b：必须说明工作树脏检测仅覆盖 tracked 改动，untracked 不拦截。"""
    content = _load_onboarding()

    # 必须说明 dirty tree detection 仅覆盖 tracked 文件
    assert re.search(
        r"(?:工作树脏检测.*覆盖\s+tracked|untracked\s+文件不拦截|tracked.*改动.*untracked.*不拦截)",
        content,
        re.IGNORECASE,
    ), "Must clarify dirty tree detection covers tracked changes only, untracked files not blocked"


def test_onboarding_cloudflare_access_limitation():
    """M2 scrutiny 纠偏 3c：必须说明公网公告当前被 Cloudflare Access 拦 302，Service Token 生效前兜底=手动 reconcile。"""
    content = _load_onboarding()

    # 必须提及 Cloudflare Access 302 与 Service Token
    assert re.search(
        r"(?:Cloudflare\s+Access.*302|Service\s+Token.*兜底|CF-Access-Client-Id)",
        content,
        re.IGNORECASE,
    ), (
        "Must mention Cloudflare Access 302 limitation and Service Token fallback to manual reconcile"
    )


def test_onboarding_no_exaggerated_claims():
    """文档不得含夸大措辞（"必达" / "保证送达" / "100%" 类关键词零命中）。"""
    content = _load_onboarding()

    # 扫描夸大措辞
    exaggerated_patterns = [
        r"必达",
        r"保证送达",
        r"100%",
        r"绝对.*送达",
        r"永不丢失",
        r"guaranteed.*delivery",
        r"100\s*percent",
    ]

    for pattern in exaggerated_patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        assert match is None, (
            f"Documentation must not contain exaggerated claims: found '{match.group()}'"
        )


def test_architecture_announcement_chain_section_exists():
    """docs/architecture.md 含公告链路章节。"""
    content = _load_architecture()

    # 章节标题匹配
    pattern = r"^##\s+.*(?:公告|announcement|broadcast|链路).*"
    match = re.search(pattern, content, re.MULTILINE | re.IGNORECASE)
    assert match is not None, "docs/architecture.md must contain a section about announcement chain"


def test_architecture_chain_elements_consistent():
    """链路要素与生产配置逐项一致（活腿＝轮询；推送腿退役注在位）。

    2026-11-11（frontdoor-notify-leg）：release-announce 推送腿退役删除，
    原「公告 URL＝ci-webhook.exa.edu.kg」要素随之失效（该转发域名 DNS 无
    记录，registry 已退役表死证）——本断言改锁活腿要素＋退役时点在档，
    不再要求已死 URL 出现在文档中。
    """
    content = _load_architecture()

    # 退役时点在档（推送腿 2026-11-11 复核注）
    assert re.search(r"2026-11-11", content), "公告链路章节须载明推送腿退役复核时点"

    # Hook ID（历史链路要素，Mac hooks.json 条目仍在档）
    assert re.search(r"release-broadcast", content), "Must mention hook ID: release-broadcast"

    # 脚本
    assert re.search(r"trigger-release\.sh", content), "Must mention trigger-release.sh script"

    # 路由键
    assert re.search(r"engineConsumer:\s*true", content), (
        "Must mention routing key: engineConsumer: true"
    )

    # 接单 skill
    assert re.search(r"release-gateway", content), "Must mention release-gateway skill"

    # 核心语义：fire-and-forget / 2xx 送达 / 非 2xx 告警
    assert re.search(
        r"(?:fire-and-forget|2xx|非\s*2xx|告警|warning)",
        content,
        re.IGNORECASE,
    ), "Must mention core semantics: fire-and-forget, 2xx = delivered, non-2xx = warning"

    # 核心语义：per-tag 幂等
    assert re.search(r"(?:per-tag|幂等|idempotent)", content, re.IGNORECASE), (
        "Must mention per-tag idempotency"
    )

    # 核心语义：逐仓错误隔离
    assert re.search(r"(?:错误隔离|error\s+isolation|逐仓)", content, re.IGNORECASE), (
        "Must mention per-consumer error isolation"
    )

    # 活腿要素：轮询触发面
    assert re.search(r"poll-releases\.sh", content), (
        "Must mention poll-releases.sh (the live trigger surface after push-leg retirement)"
    )


def test_architecture_platform_behavior_limitation():
    """docs/architecture.md 已知限制必须包含平台行为实证（draft→publish 对旧 release 不触发）。"""
    content = _load_architecture()

    # 平台行为：draft→publish 重发对旧 release 不触发
    assert re.search(
        r"(?:draft.*publish|旧\s*release|tag\s+commit.*早于|2026-09-04)",
        content,
        re.IGNORECASE,
    ), (
        "Known limitations must mention 2026-09-04 platform behavior: "
        "draft→publish re-publish of old releases does not trigger announcement"
    )


def test_onboarding_polling_trigger_surface():
    """VAL-ANN-029: consumer-onboarding.md 必须说明轮询触发面为默认触发机制。"""
    content = _load_onboarding()

    # 必须说明轮询为默认触发面
    assert re.search(r"(?:轮询.*默认|polling.*default)", content, re.IGNORECASE), (
        "Must clarify that polling is the default trigger mechanism"
    )


def test_onboarding_launchd_timer():
    """VAL-ANN-030: consumer-onboarding.md 必须说明宿主 launchd 定时器（300s 间隔）。"""
    content = _load_onboarding()

    # 必须提及 launchd 或定时器
    assert re.search(r"(?:launchd|定时器|timer|300.*秒|300s)", content, re.IGNORECASE), (
        "Must mention launchd timer with 300s interval"
    )


def test_onboarding_push_surface_sleep():
    """VAL-ANN-031（2026-11-11 退役改写）：推送面已随 release-announce 腿退役。

    原断言「RELEASE_BROADCAST_URL 删除即休眠/可唤醒」随载体退役失效：
    上游转发域名（ci-webhook.exa.edu.kg）DNS 无记录，恢复 secret 也无法
    唤醒——文档改锁「推送面退役＋活腿（轮询）承担分发」语义在档。
    """
    content = _load_onboarding()

    # 休眠/退役语义在档（原文含休眠装置与 2026-11-11 复核注）
    assert re.search(r"休眠", content), "Must mention push surface sleep/retirement status"

    # 活腿语义：轮询承担升级分发
    assert re.search(r"轮询", content), (
        "Must state polling (poll-releases) carries upgrade distribution"
    )


def test_onboarding_dual_trigger_idempotent():
    """VAL-ANN-032：同 tag 幂等锁语义在档（推送＋轮询双触发的幂等承继）。"""
    content = _load_onboarding()

    # 必须说明幂等锁保证只派发一次
    assert re.search(
        r"(?:幂等.*锁|idempotent.*lock|只派发一次|only\s+dispatch\s+once)", content, re.IGNORECASE
    ), "Must clarify that idempotent lock ensures only one dispatch per tag"


def test_architecture_polling_trigger_surface():
    """VAL-ANN-029: docs/architecture.md 必须说明轮询触发面（poll-releases.sh）为默认触发机制。"""
    content = _load_architecture()

    # 必须提及 poll-releases.sh
    assert re.search(r"poll-releases\.sh", content), (
        "Must mention poll-releases.sh as the polling trigger mechanism"
    )

    # 必须说明轮询为默认触发面
    assert re.search(r"(?:轮询.*默认|polling.*default)", content, re.IGNORECASE), (
        "Must clarify that polling is the default trigger mechanism"
    )


def test_architecture_launchd_timer():
    """VAL-ANN-030: docs/architecture.md 必须说明宿主 launchd 定时器（300s 间隔）。"""
    content = _load_architecture()

    # 必须提及 launchd 或定时器
    assert re.search(r"(?:launchd|定时器|timer|300.*秒|300s)", content, re.IGNORECASE), (
        "Must mention launchd timer with 300s interval"
    )


def test_architecture_push_surface_sleep():
    """VAL-ANN-031（2026-11-11 退役改写）：architecture.md 载明推送面休眠装置
    与死腿复核结论（secret 摘除＋上游转发域名死＝即使误配也无法投递）。"""
    content = _load_architecture()

    # 休眠装置语义在档（C9.3）
    assert re.search(r"休眠", content), "Must mention push surface sleep mechanism"
    # 死腿复核结论在档（2026-11-11）
    assert re.search(r"2026-11-11", content), "Must carry the 2026-11-11 dead-leg review note"


def test_architecture_dual_trigger_idempotent():
    """VAL-ANN-032: docs/architecture.md 必须说明双触发幂等共存（历史语义在档）。"""
    content = _load_architecture()

    # 必须说明幂等锁保证只派发一次
    assert re.search(
        r"(?:幂等.*锁|idempotent.*lock|只派发一次|only\s+dispatch\s+once)", content, re.IGNORECASE
    ), "Must clarify that idempotent lock ensures only one dispatch per tag"


def test_onboarding_permission_sync_covenant_section_exists():
    """VAL-DS-036: consumer-onboarding.md 必须含权限同步守则节（§7）。

    引擎可复用 workflow 顶层 permissions 新增条目时，消费方薄调用方必须同步放行，
    否则 reusable-workflow 权限子集规则不满足 → startup_failure。
    """
    content = _load_onboarding()

    # 必须存在权限同步守则章节
    pattern = r"^##\s+\d+\.\s+.*(?:权限同步|permissions?.*sync|reusable.*workflow.*permissions).*"
    match = re.search(pattern, content, re.MULTILINE | re.IGNORECASE)
    assert match is not None, (
        "consumer-onboarding.md must contain a section about reusable workflow permissions sync covenant"
    )


def test_onboarding_permission_sync_covenant_content():
    """VAL-DS-036: 权限同步守则必须包含核心原则与实例。

    核心原则：调用方授予集必须覆盖 callee 顶层声明集。
    实例：actions: read 由 PR #176 引入，自 v0.10.0 起存在（非 v0.11.1 新增）。
    """
    content = _load_onboarding()

    # 核心原则：caller 必须覆盖 callee 权限
    assert re.search(
        r"(?:调用方.*覆盖|caller.*cover|授予集.*覆盖|permissions.*子集|startup_failure)",
        content,
        re.IGNORECASE,
    ), (
        "Permission sync covenant must state that caller permissions must cover "
        "callee top-level permissions to avoid startup_failure"
    )

    # 实例：actions: read（勘误后口径：PR #176 引入，v0.10.0 起存在）
    assert re.search(r"actions:\s*read", content), (
        "Permission sync covenant must mention the actions: read instance"
    )
    # 勘误口径：必须提及 PR #176 或 v0.10.0 或 v0.7.2→v0.11.1 大跨跳
    assert re.search(
        r"(?:PR\s*#176|v0\.10\.0|v0\.7\.2.*v0\.11\.1|大跨跳|cross-version)",
        content,
        re.IGNORECASE,
    ), (
        "Permission sync covenant must use corrected attribution: "
        "actions: read introduced by PR #176 (v0.10.0+), not v0.11.1. "
        "Trigger = v0.7.2→v0.11.1 large version jump."
    )

    # 实操规则：升级引擎 pin 时核对
    assert re.search(
        r"(?:升级.*pin.*核对|upgrade.*pin.*check|升级.*infra-core.*核对)",
        content,
        re.IGNORECASE,
    ), (
        "Permission sync covenant must include the rule to verify caller permissions when upgrading infra-core pin"
    )
