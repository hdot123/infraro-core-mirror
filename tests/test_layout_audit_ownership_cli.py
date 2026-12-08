"""T2+T7：layout_audit --ownership 参数化 CLI 契约 + default_classifier 孤儿退役锁.

T7（TestDefaultClassifierRetired）：pack.py 不再含 ``def default_classifier``
（S1a 孤儿退役的内容断言，静态形状锁——先例为
tests/test_error_pattern_detector_silent_swallow.py 的 function_body/static
inspection 模式）。

T2（TestLayoutAuditOwnershipCLI）：``infra-layout-audit --ownership <path>``
参数化审计任意 ownership.toml：
- ② 显式传入弱化文件（删除全部默认域）→ findings 含 kind="domain_missing"（P0）
  且 path 指向传入文件路径；同一弱化文件放派生路径不传旗 → 同一 finding。
- ③ 缺省特征化：无 ownership.toml → 恰一条 kind="ownership_missing"（P1）；
  合法默认全量域表 → 零 ownership schema findings 且 rc==0。
- ④ 显式不作为：``domains = 5``（类型错态）→ 现状崩栈特征化（已知缺口
  1.8⑧ 登记交 M3.2，本单不修不锁）。

本文件禁 skip/xfail。
"""

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.schema

from infra_core.packs.memory.layout_audit import main as layout_main

REPO_ROOT = Path(__file__).resolve().parent.parent
PACK_SOURCE_PATH = REPO_ROOT / "src" / "infra_core" / "packs" / "memory" / "pack.py"

# 与 layout_audit._DEFAULT_DOMAIN_LEVELS / _DEFAULT_RESOURCE_LEVELS 同基线的
# 合法默认全量域表（用于 T2③ 的零 schema findings 特征化）。
_FULL_OWNERSHIP_TOML = """\
[[domains]]
name = "memory_docs"
path = "memory/docs"
level = "critical"
recursive = true

[[domains]]
name = "memory_kb"
path = "memory/kb"
level = "critical"
recursive = true

[[domains]]
name = "memory_system"
path = "memory/system"
level = "critical"
recursive = true

[[domains]]
name = "project_map"
path = "memory/project-map"
level = "critical"
recursive = true

[[domains]]
name = "audit"
path = "audit"
level = "critical"
recursive = true

[[domains]]
name = "review"
path = "review"
level = "critical"
recursive = true

[[domains]]
name = "memory_log"
path = "memory/log"
level = "standard"
recursive = true

[[resources]]
name = "agents_md"
path = "AGENTS.md"
level = "critical"

[[resources]]
name = "audit_summary"
path = "audit/SUMMARY.md"
level = "critical"

[[resources]]
name = "readme_md"
path = "README.md"
level = "critical"

[[resources]]
name = "changelog_md"
path = "CHANGELOG.md"
level = "critical"

[[resources]]
name = "contributing_md"
path = "CONTRIBUTING.md"
level = "critical"

[[resources]]
name = "memory_lock"
path = "memory/LOCK"
level = "critical"

[[resources]]
name = "adapter_toml"
path = "memory/adapter.toml"
level = "critical"

[[resources]]
name = "ownership_toml"
path = "memory/system/ownership.toml"
level = "critical"

[[resources]]
name = "migrations_log"
path = "memory/migrations.log"
level = "standard"

[[resources]]
name = "manifest_json"
path = "memory/manifest.json"
level = "critical"

[[resources]]
name = "error_log"
path = "memory/log/errors.jsonl"
level = "standard"
"""

# 「删除全部默认域」弱化态：仅 resources（空）＋无 domains 节。
_WEAKENED_OWNERSHIP_TOML = "resources = []\n"


def _make_target(tmp_path: Path) -> Path:
    """造一个含 memory/ 子树的最小审计目标目录."""
    target = tmp_path / "target-project"
    (target / "memory" / "system").mkdir(parents=True)
    (target / "memory" / "docs").mkdir(parents=True)
    (target / "memory" / "kb").mkdir(parents=True)
    return target


class TestDefaultClassifierRetired:
    """T7：pack.py 的 default_classifier 孤儿函数必须退役（S1a）."""

    def test_pack_source_has_no_default_classifier_def(self) -> None:
        content = PACK_SOURCE_PATH.read_text(encoding="utf-8")
        assert "def default_classifier" not in content, (
            "pack.py must not define default_classifier (S1a orphan retirement); "
            "the classifier seam is ownership_reader via layout_audit injection"
        )


class TestLayoutAuditOwnershipCLI:
    """T2：--ownership 参数化审计任意 ownership.toml（S1a）."""

    def test_explicit_ownership_weakened_file_reports_domain_missing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """T2②：显式 --ownership 指向弱化文件 → P0 domain_missing，path=传入路径."""
        target = _make_target(tmp_path)
        own_toml = tmp_path / "own.toml"
        own_toml.write_text(_WEAKENED_OWNERSHIP_TOML, encoding="utf-8")

        rc = layout_main(["--target", str(target), "--json", "--ownership", str(own_toml)])

        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        matches = [f for f in payload["findings"] if f["kind"] == "domain_missing"]
        assert matches, (
            "weakened ownership (all default domains deleted) must produce domain_missing"
        )
        finding = matches[0]
        assert finding["severity"] == "P0"
        assert finding["path"] == str(own_toml)

    def test_derived_path_without_flag_same_semantics(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """T2②对照：同一弱化文件放派生路径、不传 --ownership → 同一 finding 语义."""
        target = _make_target(tmp_path)
        derived = target / "memory" / "system" / "ownership.toml"
        derived.write_text(_WEAKENED_OWNERSHIP_TOML, encoding="utf-8")

        rc = layout_main(["--target", str(target), "--json"])

        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        matches = [f for f in payload["findings"] if f["kind"] == "domain_missing"]
        assert matches, (
            "derived-path weakened ownership must produce the same domain_missing "
            "finding as the --ownership injected path (path-parameterized, same semantics)"
        )
        finding = matches[0]
        assert finding["severity"] == "P0"

    def test_missing_ownership_reports_exactly_one_ownership_missing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """T2③：无 ownership.toml → 恰一条 kind="ownership_missing"（P1）."""
        target = _make_target(tmp_path)
        # 确保 memory/system/ownership.toml 不存在
        assert not (target / "memory" / "system" / "ownership.toml").exists()

        rc = layout_main(["--target", str(target), "--json"])

        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        ownership_missing = [f for f in payload["findings"] if f["kind"] == "ownership_missing"]
        assert len(ownership_missing) == 1, (
            "a target without ownership.toml must yield exactly one ownership_missing finding"
        )
        assert ownership_missing[0]["severity"] == "P1"

    def test_full_default_ownership_no_schema_findings(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """T2③：合法默认全量域表 → 零 ownership schema findings 且 rc==0."""
        target = _make_target(tmp_path)
        derived = target / "memory" / "system" / "ownership.toml"
        derived.write_text(_FULL_OWNERSHIP_TOML, encoding="utf-8")

        rc = layout_main(["--target", str(target), "--json"])

        assert rc == 0
        payload = json.loads(capsys.readouterr().out)
        schema_kinds = {"domain_missing", "domain_weakened", "ownership_missing"}
        schema_findings = [f for f in payload["findings"] if f["kind"] in schema_kinds]
        assert schema_findings == [], (
            "a full default ownership table must produce zero ownership schema findings"
        )

    def test_malformed_ownership_type_error_current_behavior(self, tmp_path: Path) -> None:
        """T2④：domains = 5（类型错态）→ 现状崩栈特征化.

        断言现状（TypeError 崩栈）：已知缺口 1.8⑧ 登记交 M3.2，
        本单不修不锁。
        """
        target = _make_target(tmp_path)
        own_toml = tmp_path / "own.toml"
        own_toml.write_text("domains = 5\n", encoding="utf-8")

        with pytest.raises(TypeError):
            layout_main(["--target", str(target), "--json", "--ownership", str(own_toml)])
