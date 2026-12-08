"""能力出口契约测试（capability-export，VAL-PIPE-010 / T8）。

锁定班长制切换后的消费出口形态：
1. 单 tag 姿态——新 lead 镜像 tag（LEAD_EXPORT_TAG，按仓内既有 tag 规范
   `vX.Y.Z` 序列的下一版）是消费面唯一支持路径；旧 shards 载体冻结面只允许
   出现在 livetruth_probes 的历史镜像探针（RELEASE_LEG_TAG 构造字面量），
   活文档/活代码不得把旧 tag 表述为受支持路径。
2. aggregate action 输入面为 lead 形态（字节锁由
   test_droid_review_aggregate_action.py::TestBundledPublishCopy 承担）。
3. consumer-onboarding 文档含「升 pin 一行迁移」指引并标注旧 tag 弃用。
4. livetruth_probes 的 RELEASE_LEG_TAG 冻结面随新 tag 前移——T2-09/T2-11
   探针锚定的历史面不再是分片工作流载体（当前 release 序列上的树已无
   分片 reusable），镜像面随之切到 droid-review-lead。
5. KNOWN_MISSING_BASELINE 不含已退役调参 var（SHARD_SOFT_TIMEOUT_SEC——
   分片退役后该 var 永不建档，基线集只收活引用）。

属性标记：schema（文档/常量结构契约，随 -m schema 分组跑）。
"""

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
ONBOARDING = REPO_ROOT / "docs" / "onboarding" / "consumer-onboarding.md"
ARCHITECTURE = REPO_ROOT / "docs" / "architecture.md"
PROBES = REPO_ROOT / "scripts" / "livetruth_probes.py"
NAMING_CONTRACT = REPO_ROOT / "tests" / "test_naming_contract.py"

# 引擎消费面的 workflow 文件名（lead 形态，单源）。
LEAD_WORKFLOW = "droid-review-lead.yml"

# 旧分片镜像载体构造名（与 livetruth_probes._LEGACY_REVIEW_WORKFLOW_BASE 同源；
# 拆写避免本测试文件成为活引用面——retire 合约 grep 面的自指豁免只覆盖其自身）。
_LEGACY_BASE = "droid-review-" + "shards"


class TestSingleTagPosture:
    """单 tag 姿态：lead 形态是消费面唯一支持路径。"""

    def test_onboarding_uses_lead_workflow_in_pin_example(self):
        """pin 示例（workflow 引用）锚 lead 载体文件，不再引用分片 reusable。"""
        raw = ONBOARDING.read_text(encoding="utf-8")
        assert LEAD_WORKFLOW in raw, f"consumer-onboarding pin 示例未锚 {LEAD_WORKFLOW}"
        assert _LEGACY_BASE not in raw, "旧分片 reusable 出现在消费接入指南（已退役）"

    def test_onboarding_declares_legacy_tag_deprecated(self):
        """旧 shards 镜像 tag 有显式弃用标注（不承诺支持）。"""
        raw = ONBOARDING.read_text(encoding="utf-8")
        assert re.search(r"弃用|deprecated", raw, re.IGNORECASE), (
            "consumer-onboarding 缺少旧 tag 弃用标注"
        )

    def test_onboarding_migration_is_one_line_pin_bump(self):
        """迁移指引形态 = 改 pin 一行（workflow 引用 + pyproject 依赖各一处）。"""
        raw = ONBOARDING.read_text(encoding="utf-8")
        assert "一行" in raw, "consumer-onboarding 缺少「升 pin 一行迁移」指引表述"
        assert "git+" in raw, "consumer-onboarding 缺少 pyproject 依赖 pin 面"

    def test_no_dual_supported_tag_wording(self):
        """无「两种并行支持的 tag」表述：文档不得出现新旧 tag 同时支持的口径
        （弃用标注中的否定句式——「不…并行支持」——不算）。"""
        raw = ONBOARDING.read_text(encoding="utf-8")
        # 先剔除否定句式（弃用标注本身；间隔允许跨行断行），再断言零肯定式双 tag 表述
        cleaned = re.sub(r"不[^。；]{0,16}(并行支持|同时支持)", "", raw)
        cleaned = re.sub(r"不[^。；]{0,16}兼容", "", cleaned)
        dual_support = re.search(
            r"(同时支持|并行支持|两种.{0,6}tag.{0,6}(支持|兼容)|兼容.{0,8}旧.{0,4}tag)",
            cleaned,
            re.IGNORECASE,
        )
        assert dual_support is None, f"疑似双 tag 并行支持表述: {dual_support.group(0)!r}"


class TestAggregateActionLeadShape:
    """aggregate action 输入面收敛为 lead 形态（字节锁在独立测试文件）。"""

    ACTION_YML = REPO_ROOT / "actions" / "droid-review-aggregate" / "action.yml"

    def test_action_file_exists(self):
        assert self.ACTION_YML.exists(), "aggregate action 缺失"

    def test_action_inputs_are_lead_shaped(self):
        import yaml

        data = yaml.safe_load(self.ACTION_YML.read_text())
        inputs = set(data.get("inputs", {}))
        for retired in ("shards", "shards-result"):
            assert retired not in inputs, f"shard 形态 input 复活: {retired}"
        assert "lead-pipeline-result" in inputs

    def test_action_artifact_face_is_lead(self):
        raw = self.ACTION_YML.read_text()
        assert "-lead*" in raw, "下载 pattern 未锚 lead 工件面"
        assert "findings-lead-" in raw, "发布 glob 未锚 findings-lead-*"


class TestLivetruthLegacyFaceAdvanced:
    """livetruth_probes 冻结面随新 tag 前移（探针不锚分片历史镜像面）。"""

    def test_release_leg_tag_defined(self):
        raw = PROBES.read_text(encoding="utf-8")
        m = re.search(r'^RELEASE_LEG_TAG\s*=\s*"([^"]+)"', raw, re.M)
        assert m is not None, "RELEASE_LEG_TAG 常量缺失"
        assert re.fullmatch(r"v\d+\.\d+\.\d+", m.group(1)), (
            f"RELEASE_LEG_TAG 非 vX.Y.Z 形态: {m.group(1)}"
        )
        assert m.group(1) != "v0.20.0", (
            "RELEASE_LEG_TAG 仍锚分片历史面 v0.20.0（capability-export 应前移）"
        )

    def test_mirror_face_targets_lead_carrier(self):
        """镜像冻结面载体切到 droid-review-lead（_legacy_mirror_face=False）；
        shards 基名构造保留（历史面回切机制）。"""
        raw = PROBES.read_text(encoding="utf-8")
        assert "_legacy_mirror_face = False" in raw, (
            "_legacy_mirror_face 未切到 lead 载体（仍锚分片历史镜像面）"
        )
        assert "_LEGACY_REVIEW_WORKFLOW_BASE" in raw


class TestNamingBaselineShardVarRemoved:
    """KNOWN_MISSING_BASELINE 移除 SHARD_SOFT_TIMEOUT_SEC（分片退役后永不建档）。"""

    def test_shard_soft_timeout_not_in_baseline(self):
        raw = NAMING_CONTRACT.read_text(encoding="utf-8")
        assert '"SHARD_SOFT_TIMEOUT_SEC"' not in raw, (
            "KNOWN_MISSING_BASELINE 仍登记已退役 var SHARD_SOFT_TIMEOUT_SEC"
        )

    def test_baseline_audit_assert_kept(self):
        """基线审计断言仍在（建档即红 → 催收敛的护栏不得随条目一并删除）。"""
        raw = NAMING_CONTRACT.read_text(encoding="utf-8")
        assert "KNOWN_MISSING_BASELINE 条目已在 GitHub 建档" in raw


class TestArchitectureConsumerBoundary:
    """docs/architecture.md 引擎/消费边界按 lead 形态表述。"""

    def test_architecture_names_lead_workflow(self):
        raw = ARCHITECTURE.read_text(encoding="utf-8")
        assert "droid-review-lead" in raw, "architecture.md 未锚 lead reusable 载体"

    def test_architecture_no_shards_consumer_face(self):
        raw = ARCHITECTURE.read_text(encoding="utf-8")
        assert _LEGACY_BASE not in raw, "architecture.md 出现已退役分片 reusable 文件名"
