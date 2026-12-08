"""T-QG1：Gate 0 登记表解析与行级校验行为锁（M-QG 刀2-MQ-A · S3/S4 验收）。

锁定 ``substrate/gates/gate_common.registry_entries`` 硬化与
``gate0_coverage`` main 校验段三件扩面（行级解析 registry_rows /
'-' 占位合法 / 僵尸行告警）的契约：

* S3 解析硬化：Gate 1 排除集补表头 token ``Template``（表头行不再漏成
  登记 token）；反引号/「 + 」分隔符 token 清洗（复合行只留首段裸 token）；
  僵尸登记行（Entry 指向现网不存在条目）告警并从校验集移除，不翻红；
* S4 行级校验：五列（Entry/Kind/Owner/Owning feature/Reason）形校验——
  ``-`` = 合法显式占位（语义「无扫描域需要」，LICENSE 行实证），空列 /
  缺列 / 零列 = 红；登记表缺失 = 红；
* 主未登记条目红（既有语义回归锁）。

全部用例走 tmp_path 合成登记表 + monkeypatch 模块级 REPO_ROOT /
REGISTRY_PATH（定义期默认参数经显式 kwargs 绕开），零 git/网络依赖，
不触碰真实 substrate/gate0-exemptions.md。
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GATES_DIR = REPO_ROOT / "substrate" / "gates"

if str(GATES_DIR) not in sys.path:
    sys.path.insert(0, str(GATES_DIR))

import gate0_coverage  # noqa: E402
import gate_common  # noqa: E402

pytestmark = pytest.mark.business_policy


def _write_registry(tmp_path: Path, sections: dict[str, list[str]]) -> Path:
    """在 tmp_path 下合成登记表（列宽自由，管道对齐非解析前提）。"""
    registry = tmp_path / "substrate" / "gate0-exemptions.md"
    registry.parent.mkdir(parents=True, exist_ok=True)
    parts = ["# Substrate Gate Stock Registry", ""]
    for header, rows in sections.items():
        parts.append(f"## {header}")
        parts.append("")
        parts.append("| Entry | Kind | Owner | Owning feature | Reason |")
        parts.append("|---|---|---|---|---|")
        parts.extend(rows)
        parts.append("")
    registry.write_text("\n".join(parts), encoding="utf-8")
    return registry


def _monkeypatch_repo(monkeypatch: pytest.MonkeyPatch, repo: Path) -> None:
    """把两个门模块的仓库根指到合成 repo（REGISTRY_PATH 定义期默认参数须显式换）。"""
    registry = repo / "substrate" / "gate0-exemptions.md"
    monkeypatch.setattr(gate_common, "REPO_ROOT", repo)
    monkeypatch.setattr(gate_common, "REGISTRY_PATH", registry)
    monkeypatch.setattr(gate0_coverage, "REPO_ROOT", repo)
    monkeypatch.setattr(gate0_coverage, "REGISTRY_PATH", registry)


def _track_entries(monkeypatch: pytest.MonkeyPatch, entries: list[str]) -> None:
    """合成 top_level_entries()：被追踪顶层条目免建真 git 树。"""
    monkeypatch.setattr(gate0_coverage, "top_level_entries", lambda: set(entries))


def _run_gate0() -> tuple[int, str]:
    import io
    from contextlib import redirect_stdout

    buffer = io.StringIO()
    with redirect_stdout(buffer):
        rc = gate0_coverage.main()
    return rc, buffer.getvalue()


class TestRegistryEntriesParsing:
    """registry_entries 解析行为锁（S3 验收）。"""

    def test_gate1_header_row_template_token_excluded(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Gate 1 表头行 ``| ``Template`` |...`` 不得漏成登记 token（S3 唯一行为实点）。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        _write_registry(
            tmp_path,
            {
                "Gate 1: registered interface stock (declaration templates)": [
                    "| `Template` | Break | Owner | Owning feature | Detail |",
                    "| `watchdog.yml` | per-key | hdot123 | feature-a | detail |",
                ],
            },
        )
        entries = gate_common.registry_entries("Gate 1", repo_root=tmp_path)
        assert entries == ["watchdog.yml"], (
            f"表头 token 'Template' 必须被排除、模板行正常收录: {entries}"
        )

    def test_backtick_plus_separator_token_cleaned(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """反引号包裹含「 + 」分隔的复合 token → 清洗为裸首段。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        _write_registry(
            tmp_path,
            {
                "Gate 3: registered exposure stock (path prefixes)": [
                    "| `substrate/gates/` + gate0-exemptions.md | self-reference | suite | - | x |",
                    "| `cf/` | ip | hdot123 | feature-b | y |",
                ],
            },
        )
        entries = gate_common.registry_entries("Gate 3", repo_root=tmp_path)
        assert entries == ["substrate/gates/", "cf/"], (
            f"「 + 」分隔复合 token 必须清洗为裸首段: {entries}"
        )

    def test_section_scoping_and_non_table_lines_ignored(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """节外行/非表行零收录（节作用域既有语义回归）。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        registry = _write_registry(
            tmp_path,
            {
                "Gate 0: exemption zone (unowned top-level entries)": [
                    "| `cf/` | exemption | hdot123 | feature-c | z |",
                ],
                "Gate 2: registered stock": [
                    "| `in-flight OPEN PR #1` | stock | hdot123 | feature-d | w |",
                ],
            },
        )
        text = registry.read_text(encoding="utf-8")
        registry.write_text(text + "\n散置裸 token `LEAKED/` 行（非表行）\n", encoding="utf-8")
        g0 = gate_common.registry_entries("Gate 0", repo_root=tmp_path)
        g2 = gate_common.registry_entries("Gate 2", repo_root=tmp_path)
        assert g0 == ["cf/"]
        assert g2 == ["in-flight OPEN PR #1"]

    def test_registry_file_missing_returns_empty(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """登记表缺失 → 空列表（OSError 降级既有语义，主校验侧另红）。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        assert gate_common.registry_entries("Gate 0", repo_root=tmp_path) == []


class TestGate0RowValidation:
    """gate0 main 行级校验（S4 验收）：五列形、'-' 占位、缺表红。"""

    def _gate0_registry(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rows: list[str]
    ) -> None:
        _monkeypatch_repo(monkeypatch, tmp_path)
        _track_entries(monkeypatch, ["cf/"])
        _write_registry(
            tmp_path,
            {"Gate 0: exemption zone (unowned top-level entries)": rows},
        )

    def test_dash_placeholder_is_legal(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """feature 列 ``-`` = 合法显式占位（LICENSE 行实证语义），行级绿。"""
        self._gate0_registry(
            tmp_path,
            monkeypatch,
            ["| `cf/` | exemption | hdot123 | - | 静态法律文本，无扫描域需要 |"],
        )
        rc, out = _run_gate0()
        assert rc == 0, out
        assert "PASS" in out

    def test_empty_feature_column_is_red(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """feature 列空缺 → 红（五列形校验，缺列非法）。"""
        self._gate0_registry(
            tmp_path,
            monkeypatch,
            ["| `cf/` | exemption | hdot123 | | 缺 feature 占位 |"],
        )
        rc, out = _run_gate0()
        assert rc == 1
        assert "FAIL" in out
        assert "cf/" in out

    def test_missing_column_is_red(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """行缺列（四列）→ 红。"""
        self._gate0_registry(
            tmp_path,
            monkeypatch,
            ["| `cf/` | exemption | hdot123 | feature-e |"],
        )
        rc, out = _run_gate0()
        assert rc == 1
        assert "FAIL" in out
        assert "cf/" in out

    def test_zero_column_row_is_red(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """零列残行（首列为空）→ 红。"""
        self._gate0_registry(
            tmp_path, monkeypatch, ["| | exemption | hdot123 | feature-f | oops |"]
        )
        rc, out = _run_gate0()
        assert rc == 1
        assert "FAIL" in out

    def test_unregistered_unowned_entry_stays_red(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """无主未登记条目红（既有主语义回归锁）。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        _track_entries(monkeypatch, ["mystery/"])
        _write_registry(
            tmp_path,
            {"Gate 0: exemption zone (unowned top-level entries)": []},
        )
        rc, out = _run_gate0()
        assert rc == 1
        assert "mystery/" in out
        assert "UNREGISTERED" in out

    def test_missing_registry_file_is_red(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """登记表缺失 → 红（fail-closed，解析器空列表不算放行）。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        _track_entries(monkeypatch, ["cf/"])
        assert gate0_coverage.REGISTRY_PATH == tmp_path / "substrate" / "gate0-exemptions.md"
        rc, out = _run_gate0()
        assert rc == 1
        assert "missing" in out

    def test_owner_column_dash_is_red(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """owner 列空缺同样红（豁免 = 登记 + owner；'-' 合法面仅限 feature 列）。"""
        self._gate0_registry(
            tmp_path,
            monkeypatch,
            ["| `cf/` | exemption | | feature-g | owner 缺位 |"],
        )
        rc, out = _run_gate0()
        assert rc == 1
        assert "FAIL" in out


class TestZombieRegistryRows:
    """僵尸登记行检测（S4）：Entry 指向现网不存在条目 → 告警不翻红。"""

    def test_zombie_row_warns_and_passes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """僵尸行 → ::warning:: 显式告警 + 从校验集移除（exit 0 不翻红）。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        _track_entries(monkeypatch, ["cf/"])
        _write_registry(
            tmp_path,
            {
                "Gate 0: exemption zone (unowned top-level entries)": [
                    "| `cf/` | exemption | hdot123 | - | 活条目 |",
                    "| `artifacts/` | exemption | hdot123 | area/ci | 僵尸行（现网无此目录） |",
                ],
            },
        )
        rc, out = _run_gate0()
        assert rc == 0, f"僵尸行告警不翻红（登记表是豁免登记非安全边界）: {out}"
        assert "::warning::" in out
        assert "artifacts/" in out
        assert "zombie" in out.lower() or "僵尸" in out

    def test_all_live_rows_no_warning(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """全部行指向活条目 → 零告警（阴性对照）。"""
        _monkeypatch_repo(monkeypatch, tmp_path)
        _track_entries(monkeypatch, ["cf/", "webhook-scripts/"])
        _write_registry(
            tmp_path,
            {
                "Gate 0: exemption zone (unowned top-level entries)": [
                    "| `cf/` | exemption | hdot123 | - | 活 |",
                    "| `webhook-scripts/` | exemption | hdot123 | feature-h | 活 |",
                ],
            },
        )
        rc, out = _run_gate0()
        assert rc == 0
        assert "::warning::" not in out


class TestRealRegistrySmoke:
    """真实登记表冒烟：现网 Gate 0 节解析 + 行级校验全绿（活仓回归）。"""

    def test_real_registry_gate0_rows_wellformed(self) -> None:
        """真实 gate0-exemptions.md 的 Gate 0 节五列形全绿（'-' 占位合法）。"""
        rows = gate_common.registry_rows("Gate 0")
        assert rows, "真实登记表 Gate 0 节必须有行"
        for row in rows:
            assert row["owner"], f"owner 列缺位: {row}"
            assert row["feature"], f"feature 列空缺（'-' 占位合法，空缺非法）: {row}"

    def test_real_registry_gate1_has_no_template_token(self) -> None:
        """真实登记表 Gate 1 节解析不含表头 token（S3 硬化活面验证）。"""
        entries = gate_common.registry_entries("Gate 1")
        assert entries, "真实登记表 Gate 1 节必须有行"
        assert "Template" not in entries, f"表头 token 漏收: {entries}"
        assert "watchdog.yml" in entries

    def test_real_repo_gate0_main_passes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """真实仓跑 gate0 main → exit 0（S4 落地后含僵尸行清理面的活仓回归）。"""
        monkeypatch.setattr(gate0_coverage, "REPO_ROOT", REPO_ROOT)
        monkeypatch.setattr(
            gate0_coverage, "REGISTRY_PATH", REPO_ROOT / "substrate" / "gate0-exemptions.md"
        )
        rc, out = _run_gate0()
        assert rc == 0, out
        assert "::warning::" not in out, f"真实仓 Gate 0 节不得残留僵尸行: {out}"
