"""班长制换装退役批次契约测试（retire-shards-and-archive，VAL-PIPE-009）。

锁定分片旧件退役完成态（三面）：

1. 删除面：architecture.md §2.4 删除清单逐项不存在于工作树
   （workflow / prompt / 引擎脚本 / 镜像壳 / 分片契约测试）；
2. 存档面：`evidence/lead-cutover-2026-10-29/archive-pre-sharding/` 快照
   与删除清单一一对应（快照缺件 = 删除不可回滚）；
3. 活引用面：全仓活代码 grep 分片入口零命中（evidence/ 历史档案与
   archive 快照除外——历史档案记录的是「曾经的事实」，不属清理面）。

工具面锁（VAL-PIPE-008 关联）：保留复用件（repair_shard_findings.py /
classify_shard_failure.sh / redact_secrets.sh / capture_host_log.sh）继续
在板——lead 两段引擎与失败诊断消费它们，误删即断新管线。

grep 豁免面口径：evidence/（历史档案，含本批次 archive 快照）+ CHANGELOG.md
（发版历史事实）+ docs/governance|security|guides（既有治理/审计文档的
历史论述）。活代码 = .github / src / scripts / actions / tests / README.md。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent

# architecture.md §2.4 删除清单（本批次退役件全集，含继承删除的
# recover_shard_findings.sh——唯一消费者 run_shard.sh 同批退役；
# exit137_resilience 测试随其唯一被测主体退役，等价锁定已由 lead 侧承接）
RETIRED_PATHS = (
    ".github/workflows/droid-review-shards.yml",
    ".github/review/shard-review-prompt.md",
    "src/infra_core/engine/droid_review/plan_shards.py",
    "src/infra_core/engine/droid_review/filter_shard_diff.py",
    "src/infra_core/engine/droid_review/run_shard.sh",
    "src/infra_core/engine/droid_review/recover_shard_findings.sh",
    "scripts/droid_review/plan_shards.py",
    "scripts/droid_review/run_shard.sh",
    "tests/test_droid_review_shards_workflow.py",
    "tests/test_droid_review_sharding.py",
    "tests/test_plan_shards_line_budget.py",
    "tests/test_shard_bounded_exit.py",
    "tests/test_shard_consumer_range_diff.py",
    "tests/test_run_shard_error_classification.py",
    "tests/test_droid_review_prompt_contract.py",
    "tests/test_droid_review_exit137_resilience.py",
    "tests/shard_sandbox_helpers.py",
)

ARCHIVE_DIR = REPO_ROOT / "evidence" / "lead-cutover-2026-10-29" / "archive-pre-sharding"

# 保留复用件（§2.4 保留清单——lead 两段消费，退役批次不得连带误删）
RETAINED_PATHS = (
    "src/infra_core/engine/droid_review/publish_findings.py",
    "src/infra_core/engine/droid_review/repair_shard_findings.py",
    "src/infra_core/engine/droid_review/classify_shard_failure.sh",
    "src/infra_core/engine/droid_review/redact_secrets.sh",
    "src/infra_core/engine/droid_review/capture_host_log.sh",
    "src/infra_core/engine/droid_review/recover_lead_findings.sh",
    "src/infra_core/engine/droid_review/prepare_lead.sh",
    "src/infra_core/engine/droid_review/run_lead.sh",
    "src/infra_core/engine/droid_review/run_validator.sh",
    "src/infra_core/engine/droid_review/adapt_validated.py",
)

# 活代码扫描面（grep 豁免：evidence/ 历史档案 + CHANGELOG.md 发版史 +
# docs/ 治理文档既有论述——历史事实不改写，见模块 docstring 口径）
LIVE_SCAN_PATHS = (".github", "src", "scripts", "actions", "tests", "README.md")

# 分片入口符号：plan_shards / run_shard / filter_shard_diff /
# recover_shard_findings / shards workflow / shard prompt。
# 词边界防误伤：run_shard 不得命中 run_sharded 之类；droid-review-shards
# 精确字面量（lead 相关命名 droid-review-lead 不含该子串）。
# 本测试文件自身的清单/断言含这些字面量（退役清单即其唯一合法落位），
# grep 扫描面对本文件豁免（自指豁免，与 check_boundary 自豁免同构）。
SELF_EXEMPT = "tests/test_retire_shards_contract.py"
RETIRED_ENTRY_PATTERNS = (
    "plan_shards",
    "run_shard",
    "filter_shard_diff",
    "recover_shard_findings",
    "droid-review-shards",
    "shard-review-prompt",
)


def _git_grep(pattern: str) -> str:
    """git grep 活代码面（tracked 文件，豁免路径不进扫描面）。"""
    result = subprocess.run(
        [
            "git",
            "-C",
            str(REPO_ROOT),
            "grep",
            "-n",
            "-E",
            pattern,
            "--",
            *LIVE_SCAN_PATHS,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout


class TestRetiredFilesDeleted:
    """§2.4 删除清单：分片旧件全部离开工作树。"""

    @pytest.mark.parametrize("rel", RETIRED_PATHS)
    def test_retired_path_absent(self, rel: str) -> None:
        assert not (REPO_ROOT / rel).exists(), f"分片旧件未退役：{rel}"

    def test_shards_workflow_directory_no_stragglers(self) -> None:
        """workflows 目录无 shard 形态残留文件（新增 shard 命名文件即红）。"""
        leftovers = [p.name for p in (REPO_ROOT / ".github" / "workflows").glob("*shard*")]
        assert not leftovers, f"workflows 目录残留 shard 命名文件：{leftovers}"


class TestArchiveSnapshotComplete:
    """删除前快照完整（对照删除清单，缺件 = 删除不可回滚）。"""

    @pytest.mark.parametrize("rel", RETIRED_PATHS)
    def test_snapshot_present(self, rel: str) -> None:
        snapshot = ARCHIVE_DIR / rel
        assert snapshot.is_file(), f"快照缺件（对照删除清单）：{rel}"
        assert snapshot.stat().st_size > 0, f"快照为空文件：{rel}"

    def test_manifest_lists_all_retired_paths(self) -> None:
        manifest = (ARCHIVE_DIR / "MANIFEST.md").read_text(encoding="utf-8")
        for rel in RETIRED_PATHS:
            assert f"`{rel}`" in manifest, f"MANIFEST 未登记退役路径：{rel}"


class TestLiveReferencesZero:
    """活代码面 grep 分片入口零命中（历史档案/evidence 除外）。"""

    @pytest.mark.parametrize("pattern", RETIRED_ENTRY_PATTERNS)
    def test_entry_pattern_zero_hits(self, pattern: str) -> None:
        hits = [
            line
            for line in _git_grep(pattern).splitlines()
            if not line.startswith(SELF_EXEMPT + ":")
        ]
        assert not hits, (
            f"活代码残留分片入口引用 {pattern!r}（evidence/CHANGELOG/docs 治理"
            f"历史档案已豁免，活代码必须清零）：\n" + "\n".join(hits)
        )

    def test_git_grep_paths_honored(self) -> None:
        """扫描面口径自检：git grep 路径限定生效（evidence 不进扫描面）。"""
        result = subprocess.run(
            [
                "git",
                "-C",
                str(REPO_ROOT),
                "grep",
                "-l",
                "-E",
                "plan_shards",
                "--",
                *LIVE_SCAN_PATHS,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        for line in result.stdout.splitlines():
            assert line.startswith(LIVE_SCAN_PATHS), f"扫描面外路径命中：{line}"


class TestRetainedReuseIntact:
    """保留复用件继续在板（误删即断新管线）。"""

    @pytest.mark.parametrize("rel", RETAINED_PATHS)
    def test_retained_path_present(self, rel: str) -> None:
        assert (REPO_ROOT / rel).is_file(), f"保留复用件缺失：{rel}"

    def test_lead_engine_consumes_retained_helpers(self) -> None:
        """lead 两段引擎仍消费保留件（保留清单的存在性由消费关系背书）。"""
        lead = (REPO_ROOT / "src/infra_core/engine/droid_review/run_lead.sh").read_text(
            encoding="utf-8"
        )
        validator = (REPO_ROOT / "src/infra_core/engine/droid_review/run_validator.sh").read_text(
            encoding="utf-8"
        )
        assert "repair_shard_findings" in lead and "repair_shard_findings" in validator
        assert "classify_shard_failure.sh" in lead and "classify_shard_failure.sh" in validator
        assert "recover_lead_findings.sh" in lead


class TestPublishGateEquivalence:
    """VAL-PIPE-007 门禁语义等效锚（pattern 更名后由本文件等价锁定）。

    分片载体测试（test_publish_findings_blocking_exit 等原锚 findings-shard-*)
    已删；这里锁发布器核心常量与 P0/P1 红灯语义在新工件名（findings-lead-*）
    下不变——门禁语义与工件命名解耦。
    """

    PUBLISH = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review" / "publish_findings.py"

    def test_gate_constants_unchanged(self) -> None:
        content = self.PUBLISH.read_text(encoding="utf-8")
        assert "REQUIRED_FINDING_FIELDS" in content
        assert "BLOCKING_SEVERITIES" in content
        assert "VALID_SEVERITIES" in content

    def test_caller_publish_pattern_is_lead_shape(self) -> None:
        """聚合发布 pattern 已切 lead 形状（分片 pattern 清零）。"""
        raw = (REPO_ROOT / ".github" / "workflows" / "droid-review.yml").read_text(encoding="utf-8")
        assert '"findings/**/findings-lead-*.json"' in raw
        assert "findings-shard-" not in raw

    def test_blocking_exit_semantics_test_surface_alive(self) -> None:
        r"""P0/P1→exit 1 测试面存活（pytest 收集层验证，防测试面整体缩水）。

        round-11 P1：`"test" in stdout` 会被 pytest 噪声（session starts /
        rootdir）满足——收集计数为 0 也绿。锁 collected 数（`\d+ passed`），
        面缩水到 0 即红。
        """
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/test_publish_findings_blocking_exit.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, f"门禁测试面收集失败：{result.stderr[-800:]}"
        assert re.search(r"\d+ passed", result.stdout), (
            "门禁测试面收集为零（publish 门禁断言面缩水——无 passed 计数行）"
        )
