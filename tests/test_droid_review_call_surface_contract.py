"""droid-review 家族调用面登记契约锁（第五步 M2 · VAL-M2-005）。

目标：droid-review 家族（lead/publish_findings/aggregate 调用链）的调用面
统一登记齐备且与实际调用链一致——既有登记只锚了引擎链的最外层（workflow
四锚＋转发壳两锚），lead 链引擎内部调用边（run_lead/run_validator→同目录
helper 四族、prepare_lead→pack/redact）与聚合侧脚本调用点（kick/provenance）
此前缺席。本锁把「登记齐备」机械化：真实调用边存在 ⇒ 登记锚在场（反向：
登记锚悬空由通用锚核验 `_assert_callers_anchors_resolve` 在生产路径拦截）。

只收调用面：engine/droid_review/ 内部业务逻辑（触发条件/结果处理/审查行为）
零变更由本测试的「登记锚指向真实调用点」断言间接承载——登记面漂移即红，
生产代码本体不在本测试触碰面内。
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CAPABILITIES_PATH = REPO_ROOT / "docs/specs/module-capabilities.toml"

pytestmark = pytest.mark.business_policy


def _load_capabilities() -> dict:
    with open(CAPABILITIES_PATH, "rb") as f:
        return tomllib.load(f)


def _callers(data: dict, module_id: str) -> dict:
    cap = data["module"][module_id]["callers"]
    return {face: set(cap[face]) for face in ("internal", "external", "workflow")}


def _anchor_body(path: str, line: int) -> str:
    """锚行真实文本（1-based；守卫锚核验同口径）。"""
    fpath = REPO_ROOT / path
    total = sum(1 for _ in open(fpath, encoding="utf-8", errors="replace"))
    assert 1 <= line <= total, f"锚行号越界: {path}:{line}"
    for i, raw in enumerate(open(fpath, encoding="utf-8", errors="replace"), start=1):
        if i == line:
            return raw.strip()
    raise AssertionError(f"锚行不可达: {path}:{line}")


def _assert_anchor_matches(path: str, line: int, token: str, face: str) -> None:
    body = _anchor_body(path, line)
    assert token in body, (
        f"callers.{face} 锚语义漂移（行内容不含 {token!r}）: {path}:{line} → {body!r}"
    )


# ---------------------------------------------------------------------------
# M-DAR：lead 链引擎内部调用边（run_lead/run_validator → 同目录 helper 四族）
# ---------------------------------------------------------------------------

# 首个真实调用点（只锚首个出现行；helper 在失败分支的重复调用不逐一登记，
# 与既有登记「首个调用点」口径一致）。逐锚机械对平在下方测试体单源维护。


def test_dar_engine_internal_edges_registered() -> None:
    """lead 链引擎内部调用边在 M-DAR callers.internal 登记（齐备＝机械对平）。"""
    data = _load_capabilities()
    _assert_dar_internal_covers(_callers(data, "M-DAR")["internal"])


@pytest.mark.parametrize(
    ("path", "line", "token"),
    [
        ("src/infra_core/engine/droid_review/run_lead.sh", 357, '"$REDACT_HELPER"'),
        ("src/infra_core/engine/droid_review/run_lead.sh", 358, '"$CAPTURE_HELPER"'),
        ("src/infra_core/engine/droid_review/run_lead.sh", 360, "classify_shard_failure.sh"),
        ("src/infra_core/engine/droid_review/run_lead.sh", 416, '"$RECOVER_HELPER"'),
        (
            "src/infra_core/engine/droid_review/run_lead.sh",
            458,
            "from repair_shard_findings import repair_findings_payload",
        ),
        ("src/infra_core/engine/droid_review/run_validator.sh", 352, '"$REDACT_HELPER"'),
        ("src/infra_core/engine/droid_review/run_validator.sh", 353, '"$CAPTURE_HELPER"'),
        ("src/infra_core/engine/droid_review/run_validator.sh", 355, "classify_shard_failure.sh"),
        ("src/infra_core/engine/droid_review/run_validator.sh", 405, '"$RECOVER_HELPER"'),
        ("src/infra_core/engine/droid_review/prepare_lead.sh", 210, '"$REDACT_HELPER"'),
        ("src/infra_core/engine/droid_review/capture_host_log.sh", 57, '"$REDACT_HELPER"'),
        (
            "src/infra_core/engine/droid_review/pack_lead_diff.py",
            643,
            'with_name("redact_secrets.sh")',
        ),
    ],
)
def test_dar_anchor_semantics_on_tree(path: str, line: int, token: str) -> None:
    """引擎内部调用边锚行在树语义核验（行文本含真实调用 token，防行号漂移）。"""
    _assert_anchor_matches(path, line, token, "internal")


def test_dar_mpub_placeholder_absent() -> None:
    """登记面无占位条目（mpub 收口批后共享解析器边走 direct_connection 载体）。"""
    data = _load_capabilities()
    internal = _callers(data, "M-DAR")["internal"]
    assert not any("module_resolution" in row for row in internal), (
        "M-DAR callers.internal 不得含 module_resolution 解析器边（该边属 "
        "direct_connection mpub-delegates-shared-resolver 缝载体，登记双写即漂移）"
    )


def test_dar_validators_repair_edge_registered() -> None:
    """validator→repair 边（run_validator.sh:448 既有锚）语义在树。"""
    _assert_anchor_matches(
        "src/infra_core/engine/droid_review/run_validator.sh",
        448,
        "from repair_shard_findings import repair_findings_payload",
        "internal",
    )


def test_dar_lead_repair_twin_edge_registered() -> None:
    """lead→repair 孪生边（run_lead.sh:458，UT-R1 修复批补登记）语义在树。

    该锚与 validator 侧 :448 逐行同构（同一 inline import 双载体），首评审
    因只对平 run_validator 而漏登记——契约锁逐锚点名，防再次漏列。"""
    _assert_anchor_matches(
        "src/infra_core/engine/droid_review/run_lead.sh",
        458,
        "from repair_shard_findings import repair_findings_payload",
        "internal",
    )


def test_dar_redact_consumers_beyond_run_lead_registered() -> None:
    """redact_secrets.sh 两处次级消费边在树语义核验（UT-R1 修复批补登记）。

    - capture_host_log.sh:57 管道脱敏腿（run_lead/run_validator 之外的第
      三消费面）；
    - pack_lead_diff.py:643 默认 helper 解析（2026-12-01 重锚，原 :615，
      PREP-F-18/19 行位移；:408 subprocess 实调；
      prepare_lead 调 pack 的 pack 边登记于 M-PREP，pack→redact 按**被调方
      归属**登记于 M-DAR——归属口径=helper 供体模块）。"""
    _assert_anchor_matches(
        "src/infra_core/engine/droid_review/capture_host_log.sh",
        57,
        '"$REDACT_HELPER"',
        "internal",
    )
    _assert_anchor_matches(
        "src/infra_core/engine/droid_review/pack_lead_diff.py",
        643,
        'with_name("redact_secrets.sh")',
        "internal",
    )


def test_dar_forwarding_shell_edge_registered() -> None:
    """转发壳边（scripts/droid_review/adapt_validated.py:14 既有锚）语义在树。"""
    _assert_anchor_matches(
        "scripts/droid_review/adapt_validated.py",
        14,
        "from infra_core.engine.droid_review.adapt_validated import adapt_validated, main",
        "internal",
    )


# ---------------------------------------------------------------------------
# M-PREP：prepare_lead → pack 边（diff 装填腿）
# ---------------------------------------------------------------------------


def test_prep_pack_edge_registered() -> None:
    """prepare_lead.sh:107 对 pack_lead_diff.py 的调用边在 M-PREP callers.internal。"""
    data = _load_capabilities()
    internal = _callers(data, "M-PREP")["internal"]
    assert "src/infra_core/engine/droid_review/prepare_lead.sh:107" in internal
    _assert_anchor_matches(
        "src/infra_core/engine/droid_review/prepare_lead.sh", 107, '"$PACK_HELPER"', "internal"
    )


def test_prep_existing_anchors_semantics_on_tree() -> None:
    """M-PREP 既有双锚（run_lead.sh:24/:72）语义在树（防外部批次行号漂移）。"""
    _assert_anchor_matches(
        "src/infra_core/engine/droid_review/run_lead.sh", 24, "run_validator.sh", "internal"
    )
    _assert_anchor_matches(
        "src/infra_core/engine/droid_review/run_lead.sh", 72, "DEFAULT_CAP_BYTES", "internal"
    )


# ---------------------------------------------------------------------------
# M-PUB：聚合侧脚本调用点（kick/provenance）＋发布器调用点
# ---------------------------------------------------------------------------


def test_pub_workflow_scripts_edges_registered() -> None:
    """kick（:154）与 provenance（:312）调用点在 M-PUB callers.workflow 登记。"""
    data = _load_capabilities()
    workflow = _callers(data, "M-PUB")["workflow"]
    expected = {
        ".github/workflows/droid-review.yml:361",
        ".github/workflows/droid-review.yml:154",
        ".github/workflows/droid-review.yml:312",
        ".github/workflows/droid-review.yml:561",
        "actions/droid-review-aggregate/action.yml:164",
    }
    missing = expected - workflow
    assert not missing, f"M-PUB callers.workflow 缺聚合侧调用点锚: {sorted(missing)}"


@pytest.mark.parametrize(
    ("path", "line", "token"),
    [
        (
            ".github/workflows/droid-review.yml",
            361,
            "uses: ./.github/workflows/droid-review-lead.yml",
        ),
        (".github/workflows/droid-review.yml", 154, "bash scripts/kick_after_qg_empty_envelope.sh"),
        (
            ".github/workflows/droid-review.yml",
            312,
            "bash scripts/check_droid_review_provenance.sh",
        ),
        (
            ".github/workflows/droid-review.yml",
            561,
            "python3 scripts/droid_review/publish_findings.py",
        ),
        (
            "actions/droid-review-aggregate/action.yml",
            164,
            '"$GITHUB_ACTION_PATH/publish_findings.py"',
        ),
    ],
)
def test_pub_anchor_semantics_on_tree(path: str, line: int, token: str) -> None:
    """聚合侧调用点锚行在树语义核验。"""
    _assert_anchor_matches(path, line, token, "workflow")


def test_pub_forwarding_shell_edge_registered() -> None:
    """发布器转发壳边（scripts/droid_review/publish_findings.py:9 既有锚）语义在树。"""
    _assert_anchor_matches(
        "scripts/droid_review/publish_findings.py",
        9,
        "from infra_core.engine.droid_review.publish_findings import main, validate_findings",
        "internal",
    )


# ---------------------------------------------------------------------------
# M-SPEC：登记正本消费锚（mpub 重构后行号换真）
# ---------------------------------------------------------------------------


def test_spec_registry_read_anchors_registered() -> None:
    """登记正本消费锚（publish_findings 双载体 :110 常量＋:41 import）在 M-SPEC。"""
    data = _load_capabilities()
    internal = _callers(data, "M-SPEC")["internal"]
    expected = {
        "scripts/check_module_wall.py:62",
        "scripts/check_module_wall.py:63",
        "scripts/hardening_baseline.py:44",
        "src/infra_core/engine/droid_review/publish_findings.py:110",
        "src/infra_core/engine/droid_review/publish_findings.py:41",
        "actions/droid-review-aggregate/publish_findings.py:110",
        "actions/droid-review-aggregate/publish_findings.py:41",
    }
    missing = expected - internal
    assert not missing, f"M-SPEC callers.internal 缺登记正本消费锚: {sorted(missing)}"


@pytest.mark.parametrize(
    ("path", "line", "token"),
    [
        ("scripts/check_module_wall.py", 62, "from module_resolution import build_table"),
        ("scripts/check_module_wall.py", 63, "from module_resolution import resolve"),
        ("scripts/hardening_baseline.py", 44, "from module_resolution import resolve"),
        (
            "src/infra_core/engine/droid_review/publish_findings.py",
            110,
            'DEFAULT_MODULES_TOML_PATH = "docs/specs/modules.toml"',
        ),
        (
            "src/infra_core/engine/droid_review/publish_findings.py",
            41,
            "from module_resolution import resolve_delegating",
        ),
        (
            "actions/droid-review-aggregate/publish_findings.py",
            110,
            'DEFAULT_MODULES_TOML_PATH = "docs/specs/modules.toml"',
        ),
        (
            "actions/droid-review-aggregate/publish_findings.py",
            41,
            "from module_resolution import resolve_delegating",
        ),
    ],
)
def test_spec_anchor_semantics_on_tree(path: str, line: int, token: str) -> None:
    """登记正本消费锚行在树语义核验。"""
    _assert_anchor_matches(path, line, token, "internal")


# ---------------------------------------------------------------------------
# 负对照：登记缩水（真牙——内存变异喂同一断言体，红即缩水被拦）
# ---------------------------------------------------------------------------

_DAR_EXPECTED_INTERNAL = {
    "src/infra_core/engine/droid_review/run_validator.sh:448",
    "scripts/droid_review/adapt_validated.py:14",
    "src/infra_core/engine/droid_review/run_lead.sh:357",
    "src/infra_core/engine/droid_review/run_lead.sh:358",
    "src/infra_core/engine/droid_review/run_lead.sh:360",
    "src/infra_core/engine/droid_review/run_lead.sh:416",
    "src/infra_core/engine/droid_review/run_lead.sh:458",
    "src/infra_core/engine/droid_review/run_validator.sh:352",
    "src/infra_core/engine/droid_review/run_validator.sh:353",
    "src/infra_core/engine/droid_review/run_validator.sh:355",
    "src/infra_core/engine/droid_review/run_validator.sh:405",
    "src/infra_core/engine/droid_review/prepare_lead.sh:210",
    "src/infra_core/engine/droid_review/capture_host_log.sh:57",
    "src/infra_core/engine/droid_review/pack_lead_diff.py:643",
}


def _assert_dar_internal_covers(internal: set[str]) -> None:
    missing = _DAR_EXPECTED_INTERNAL - internal
    assert not missing, f"M-DAR callers.internal 缺 lead 链引擎内部调用边: {sorted(missing)}"


def test_negative_dar_edge_removed_rejected() -> None:
    """M-DAR 内部边任一缺席即红（登记缩水不可静默——变异喂同一断言体）。"""
    data = _load_capabilities()
    internal = _callers(data, "M-DAR")["internal"]
    _assert_dar_internal_covers(internal)  # 正树先绿（真牙前提）
    for victim in sorted(_DAR_EXPECTED_INTERNAL):
        mutated = internal - {victim}
        with pytest.raises(AssertionError, match="缺 lead 链引擎内部调用边"):
            _assert_dar_internal_covers(mutated)


def test_negative_spec_registry_anchor_removed_rejected() -> None:
    """M-SPEC 登记正本消费锚缺行即红（变异喂同一断言体）。"""
    spec_expected = {
        "scripts/check_module_wall.py:62",
        "scripts/check_module_wall.py:63",
        "scripts/hardening_baseline.py:44",
        "src/infra_core/engine/droid_review/publish_findings.py:110",
        "src/infra_core/engine/droid_review/publish_findings.py:41",
        "actions/droid-review-aggregate/publish_findings.py:110",
        "actions/droid-review-aggregate/publish_findings.py:41",
    }
    data = _load_capabilities()
    internal = _callers(data, "M-SPEC")["internal"]
    assert not (spec_expected - internal), "正树 M-SPEC 锚集应完整（真牙前提）"
    victim = "src/infra_core/engine/droid_review/publish_findings.py:110"
    with pytest.raises(AssertionError, match="缺登记正本消费锚"):
        assert not (spec_expected - (internal - {victim})), (
            "M-SPEC callers.internal 缺登记正本消费锚"
        )
