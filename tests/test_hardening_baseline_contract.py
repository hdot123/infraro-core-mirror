"""hardening_baseline.py 契约锁（第一阶段硬化 · VAL-SEAL-002）。

16 模块指纹工具的六道锁：

* 归属解析：与 modules.toml 头注同口径（目录前缀 / 精确文件 / 最长前缀），
  并与 M-PUB 的 finding 归属（publish_findings.resolve_owning_module）对真树全量对账；
* 基线快照存在性：``evidence/step3-modularization/baseline-fingerprints/``
  （第三步模块化活锚；历史两锚 evidence/hardening-phase1-2026-11-20/ 原样永不覆盖）
  恰 16 份模块文档＋1 份汇总，每份覆盖完整 files 明细＋sha256＋测试资产清点；
* 幂等：同 tree 重算两次逐项相等（无时戳、无排序自由度）；
* 对平：--verify 对未改动 tree 退出码 0；负对照（内容漂移 / 增删文件 / 删快照）退出码 1；
* determinism 探针：合成 tree 同一规则不同目录路径指纹相同、内容变一位即漂移；
* 汇总守恒：16 模块 file_count 之和 == 汇总 total_files_covered。
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from tests.tree_probe_lock import tree_probe_lock

pytestmark = [pytest.mark.business_policy, pytest.mark.security]

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = REPO_ROOT / "scripts" / "hardening_baseline.py"
MODULES_TOML = REPO_ROOT / "docs" / "specs" / "modules.toml"
SNAPSHOT_DIR = REPO_ROOT / "evidence" / "step3-modularization" / "baseline-fingerprints"
SUMMARY_PATH = SNAPSHOT_DIR / "summary.json"
MODULE_COUNT = 16
MAPPING_REL = "docs/specs/modules.toml"

_spec = importlib.util.spec_from_file_location("hardening_baseline_under_test", TOOL_PATH)
hb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hb)

_engine_dir = REPO_ROOT / "src" / "infra_core" / "engine"
if str(_engine_dir) not in sys.path:
    sys.path.insert(0, str(_engine_dir))

from droid_review.publish_findings import resolve_owning_module  # noqa: E402

# ---------------------------------------------------------------------------
# 归属解析（含与 M-PUB 归属的对账）
# ---------------------------------------------------------------------------


class TestOwnershipResolution:
    def test_longest_prefix_wins(self, tmp_path: Path) -> None:
        toml = tmp_path / MAPPING_REL
        toml.parent.mkdir(parents=True)
        toml.write_text(
            """
[[module]]
id = "M-A"
paths = ["engine/"]

[[module]]
id = "M-B"
paths = ["engine/publish.py"]
""",
            encoding="utf-8",
        )
        table = hb.load_module_paths(toml, expected_modules=None)
        assert hb.resolve_owner("engine/publish.py", table) == "M-B"

    def test_tie_break_is_first_declared_module_id(self, tmp_path: Path) -> None:
        """B3 单源化适配：平手裁决=先登记者胜（架构 §4 择定口径，契约锁）。

        适配理由：旧实现平手取 id 字典序最小；B3 单源化后解析委托共享解析器
        （scripts/module_resolution.py），平手裁决统一为「先登记者胜」——真树
        无平手碰撞，两口径在真树上全量等价（test_full_tree_matches_mpub_resolver
        ＋test_shared_resolver_parity_full_tree 双锁）。断言语义由「字典序」
        更新为「声明序」，合成样本不变（M-ZZ 先声明、M-AA 后声明）。
        """
        toml = tmp_path / MAPPING_REL
        toml.parent.mkdir(parents=True)
        toml.write_text(
            """
[[module]]
id = "M-ZZ"
paths = ["shared/x"]

[[module]]
id = "M-AA"
paths = ["shared/x"]
""",
            encoding="utf-8",
        )
        table = hb.load_module_paths(toml, expected_modules=None)
        assert hb.resolve_owner("shared/x", table) == "M-ZZ"

    def test_miss_is_unregistered(self, tmp_path: Path) -> None:
        toml = tmp_path / MAPPING_REL
        toml.parent.mkdir(parents=True)
        toml.write_text(
            """
[[module]]
id = "M-A"
paths = ["engine/"]
""",
            encoding="utf-8",
        )
        table = hb.load_module_paths(toml, expected_modules=None)
        assert hb.resolve_owner("cf/anything.py", table) is None

    def test_exact_file_pattern_does_not_prefix_match(self, tmp_path: Path) -> None:
        toml = tmp_path / MAPPING_REL
        toml.parent.mkdir(parents=True)
        toml.write_text(
            """
[[module]]
id = "M-A"
paths = ["engine.py"]
""",
            encoding="utf-8",
        )
        table = hb.load_module_paths(toml, expected_modules=None)
        assert hb.resolve_owner("engine.py.bak", table) is None

    def test_modules_toml_declares_sixteen_modules(self) -> None:
        data = tomllib.loads(MODULES_TOML.read_text(encoding="utf-8"))
        assert len(data["module"]) == MODULE_COUNT

    def test_full_tree_matches_mpub_resolver(self) -> None:
        """真树全量对账：两套独立实现的归属逐文件一致。"""
        table = hb.load_module_paths(MODULES_TOML)
        proc = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-files"],
            capture_output=True,
            text=True,
            check=True,
        )
        files = [line for line in proc.stdout.splitlines() if line]
        mismatches = [
            f"{path}: baseline={hb.resolve_owner(path, table)} "
            f"mpub={resolve_owning_module(path, MODULES_TOML)}"
            for path in files
            if hb.resolve_owner(path, table) != resolve_owning_module(path, MODULES_TOML)
        ]
        assert not mismatches, f"归属对账不一致 {len(mismatches)} 件: {mismatches[:10]}"


# ---------------------------------------------------------------------------
# 基线快照存在性与内容完整性（VAL-SEAL-002 落盘面）
# ---------------------------------------------------------------------------


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class TestBaselineSnapshots:
    def test_snapshot_dir_has_exactly_seventeen_files(self) -> None:
        suffixes = (
            "SPEC",
            "DAR",
            "PUB",
            "PREP",
            "GOV",
            "TIERS",
            "QG",
            "MERGE",
            "CAP",
            "HEAL",
            "FIX",
            "EVO",
            "RPACK",
            "REL",
            "OBS",
            "HOOK",
        )
        expected = sorted([f"M-{suffix}.json" for suffix in suffixes] + ["summary.json"])
        files = sorted(p.name for p in SNAPSHOT_DIR.iterdir() if p.is_file())
        assert files == expected

    def test_summary_covers_sixteen_modules(self) -> None:
        summary = _load_json(SUMMARY_PATH)
        modules = summary["modules"]
        assert len(modules) == MODULE_COUNT
        data = tomllib.loads(MODULES_TOML.read_text(encoding="utf-8"))
        assert set(modules) == {m["id"] for m in data["module"]}

    def test_every_module_doc_has_files_and_hashes(self) -> None:
        table = hb.load_module_paths(MODULES_TOML)
        for path in sorted(SNAPSHOT_DIR.glob("M-*.json")):
            doc = _load_json(path)
            assert doc["module"] == path.stem
            assert doc["file_count"] == len(doc["files"])
            assert doc["file_count"] >= 1
            entries = doc["files"]
            assert len({entry["path"] for entry in entries}) == len(entries), "路径重复条目"
            # 仓内存在合法的字节等价副本（镜像对），sha256 允许重复、格式必须合法
            for entry in entries:
                assert len(entry["sha256"]) == 64
                int(entry["sha256"], 16)
                # 每个登记文件按当前归属规则必须解析回本文档的模块
                assert hb.resolve_owner(entry["path"], table) == doc["module"], (
                    f"归属漂移: {entry['path']} 不再归 {doc['module']}"
                )

    def test_every_module_doc_has_test_asset_inventory(self) -> None:
        for path in sorted(SNAPSHOT_DIR.glob("M-*.json")):
            assets = _load_json(path)["test_assets"]
            assert assets["dir"] == "tests"
            assert isinstance(assets["tracked"], int)
            assert assets["tracked"] == (
                len(assets["test_modules"]) + len(assets["helpers"]) + len(assets["fixtures"])
            )
            # 真树 tests/ 只有 test 模块与 helper/fixture 伴生件（无子目录树）
            for name in assets["test_modules"]:
                assert name.startswith("test_") and name.endswith(".py")

    def test_mapping_paths_frozen_against_modules_toml(self) -> None:
        data = tomllib.loads(MODULES_TOML.read_text(encoding="utf-8"))
        declared = {m["id"]: m["paths"] for m in data["module"]}
        for path in sorted(SNAPSHOT_DIR.glob("M-*.json")):
            doc = _load_json(path)
            assert doc["paths"] == declared[doc["module"]]

    def test_summary_file_counts_conserved(self) -> None:
        summary = _load_json(SUMMARY_PATH)
        assert summary["modules_covered"] == MODULE_COUNT
        assert summary["integrity"]["file_error_count"] == 0
        assert summary["integrity"]["modules_with_file_errors"] == []
        assert (
            sum(m["file_count"] for m in summary["modules"].values())
            == summary["total_files_covered"]
        )

    def test_baseline_files_present_on_disk(self) -> None:
        """抽查 3 件：快照 sha256 与 HEAD 内容实测 sha256 一致。

        对 HEAD 而非工作树取值：共享工作树可能有其他在飞案未提交改动（如闸门面
        workflow 的并发编辑）；快照若按脏树内容落盘并提交，此测试即红（fail-closed）。
        """
        import hashlib

        sample_docs = sorted(SNAPSHOT_DIR.glob("M-*.json"))[:1] + [
            SNAPSHOT_DIR / "M-HOOK.json",
            SNAPSHOT_DIR / "M-EVO.json",
        ]
        for path in sample_docs:
            doc = _load_json(path)
            for entry in doc["files"][:2]:
                proc = subprocess.run(
                    ["git", "-C", str(REPO_ROOT), "show", f"HEAD:{entry['path']}"],
                    capture_output=True,
                    check=True,
                )
                live = hashlib.sha256(proc.stdout).hexdigest()
                assert live == entry["sha256"], f"指纹漂移: {entry['path']}"

    def test_unregistered_count_is_nonnegative_int(self) -> None:
        summary = _load_json(SUMMARY_PATH)
        assert isinstance(summary["unregistered_file_count"], int)
        assert summary["unregistered_file_count"] >= 0


# ---------------------------------------------------------------------------
# 幂等与对平（VAL-SEAL-002 幂等证据 / --verify 行为）
# ---------------------------------------------------------------------------


def _assert_same_payload(result_a: dict[str, Any], result_b: dict[str, Any]) -> None:
    assert json.dumps(result_a, ensure_ascii=False, sort_keys=True) == json.dumps(
        result_b, ensure_ascii=False, sort_keys=True
    )


class TestIdempotence:
    def test_same_tree_reruns_identical(self) -> None:
        """同 tree 重算两次逐项相等（工作树口径；持树探针互斥锁）。"""
        with tree_probe_lock():
            result_a = hb.build_fingerprints(REPO_ROOT, MODULES_TOML)
            result_b = hb.build_fingerprints(REPO_ROOT, MODULES_TOML)
        _assert_same_payload(result_a, result_b)

    def test_ref_mode_reruns_identical(self) -> None:
        """ref 口径重算两次逐项相等（读 git 对象面；持树探针互斥锁）。"""
        summary = _load_json(SUMMARY_PATH)
        anchor = summary["tree_mode"]["resolved_commit"]
        if not hb.ref_resolvable(REPO_ROOT, anchor):
            pytest.skip(
                f"锚 commit {anchor} 在浅检出 clone 中对象缺席（fetch-depth=1）,"
                "该环境下不可判定，全历史检出（本地/pytest job）覆盖本用例"
            )
        with tree_probe_lock():
            result_a = hb.build_fingerprints(REPO_ROOT, MODULES_TOML, ref=anchor)
            result_b = hb.build_fingerprints(REPO_ROOT, MODULES_TOML, ref=anchor)
        _assert_same_payload(result_a, result_b)

    def test_synthetic_tree_reruns_identical(self, tmp_path: Path) -> None:
        root = _synthetic_repo(tmp_path, "x = 1\n", "repo")
        result_a = hb.build_fingerprints(root, root / MAPPING_REL, expected_modules=1)
        result_b = hb.build_fingerprints(root, root / MAPPING_REL, expected_modules=1)
        _assert_same_payload(result_a, result_b)


class TestVerifyMode:
    def test_verify_against_own_anchor_commit_exit_zero(self) -> None:
        """落盘 seal 的防篡改检查：按汇总记录的锚 commit 重算指纹并与快照比对=0。

        对锚 commit（而非移动中的 origin/main）对平：anchor 永在历史中，CI 稳定；
        快照内容若被手改，重算即不一致。浅检出（fetch-depth=1）clone 缺锚对象，
        对平不可判定，显式跳过（全历史检出的 pytest job 覆盖本用例）。
        显式 --output-dir：第三步批1 起 seal 活锚在 evidence/step3-modularization/
        （SNAPSHOT_DIR），而工具 CLI 默认目录仍是第一阶段历史锚——防篡改对象是
        当前落盘 seal，须指向同一目录。

        持树探针互斥锁：wall e2e 探针注入窗口内真树文件短暂含探针行，锚
        commit 对平虽走 git 对象面（--ref），锁内执行与工作树口径消费面同族
        互斥（run 45087850044 竞态修复）。
        """
        summary = _load_json(SUMMARY_PATH)
        anchor = summary["tree_mode"]["resolved_commit"]
        assert anchor, "seal 必须记录锚 commit"
        if not hb.ref_resolvable(REPO_ROOT, anchor):
            pytest.skip(
                f"锚 commit {anchor} 在浅检出 clone 中对象缺席（fetch-depth=1）,"
                "该环境下不可判定，全历史检出（本地/pytest job）覆盖本用例"
            )
        with tree_probe_lock():
            proc = subprocess.run(
                [
                    sys.executable,
                    str(TOOL_PATH),
                    "--verify",
                    "--ref",
                    anchor,
                    "--output-dir",
                    str(SNAPSHOT_DIR),
                ],
                capture_output=True,
                text=True,
                cwd=str(REPO_ROOT),
            )
        assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
        assert "verify: OK" in proc.stdout

    def test_verify_cli_roundtrip_tmp_snapshot_exit_zero(self, tmp_path: Path) -> None:
        """CLI 级密闭对平：生成到 tmp → 对平 tmp 快照=0（不经落盘 seal 与真 ref）。

        持树探针互斥锁（run 45087850044 竞态修复）：两腿均走 ref=None 工作树
        口径（git ls-files 清单＋逐文件直读 sha256），wall e2e 探针注入窗口
        （M-GOV 属主 check_boundary.py 短暂含探针行）与指纹重算窗口必须互斥，
        否则 gen 腿采样到注入态、ver 腿对平未注入态 → M-GOV files/sha256/
        汇总指纹三处不一致。
        """
        out_dir = tmp_path / "roundtrip"
        with tree_probe_lock():
            gen = subprocess.run(
                [sys.executable, str(TOOL_PATH), "--output-dir", str(out_dir)],
                capture_output=True,
                text=True,
                cwd=str(REPO_ROOT),
            )
            assert gen.returncode == 0, f"stdout={gen.stdout}\nstderr={gen.stderr}"
            ver = subprocess.run(
                [sys.executable, str(TOOL_PATH), "--verify", "--output-dir", str(out_dir)],
                capture_output=True,
                text=True,
                cwd=str(REPO_ROOT),
            )
        assert ver.returncode == 0, f"stdout={ver.stdout}\nstderr={ver.stderr}"
        assert "verify: OK" in ver.stdout

    def test_verify_synthetic_hermetic_exit_zero_on_unchanged_tree(self, tmp_path: Path) -> None:
        """密闭合成仓生成→对平，不经真树与真 ref，验证对平通路本身。"""
        root = _synthetic_repo(tmp_path, "x = 1\n", "repo-hermetic")
        result = hb.build_fingerprints(root, root / MAPPING_REL, expected_modules=1)
        out_dir = tmp_path / "snaps-hermetic"
        summary_path = out_dir / "summary.json"
        hb.write_snapshots(result, out_dir, summary_path)
        failures = hb.verify_snapshots(
            root, root / MAPPING_REL, out_dir, summary_path, expected_modules=1
        )
        assert failures == []

    def test_verify_exit_one_on_content_drift(self, tmp_path: Path) -> None:
        result = hb.build_fingerprints(REPO_ROOT, MODULES_TOML)
        out_dir = tmp_path / "snaps"
        summary_path = out_dir / "summary.json"
        hb.write_snapshots(result, out_dir, summary_path)
        mutant = tmp_path / "mutant.toml"
        mutant.write_text(
            MODULES_TOML.read_text(encoding="utf-8").replace('id = "M-FIX"', 'id = "M-FXX"', 1),
            encoding="utf-8",
        )
        failures = hb.verify_snapshots(REPO_ROOT, mutant, out_dir, summary_path)
        assert failures, "映射漂移必须被判红"

    def test_verify_exit_one_on_added_tracked_file(self, tmp_path: Path) -> None:
        """模块管辖区内新增已跟踪文件 → 对平必红（密闭合成仓，无真树依赖）。"""
        root = _synthetic_repo(tmp_path, "x = 1\n", "repo-add")
        result = hb.build_fingerprints(root, root / MAPPING_REL, expected_modules=1)
        out_dir = tmp_path / "snaps-add"
        summary_path = out_dir / "summary.json"
        hb.write_snapshots(result, out_dir, summary_path)
        (root / "mod" / "b.py").write_text("y = 2\n", encoding="utf-8")
        subprocess.run(["git", "add", "mod/b.py"], cwd=str(root), check=True)
        failures = hb.verify_snapshots(
            root, root / MAPPING_REL, out_dir, summary_path, expected_modules=1
        )
        assert failures, "模块区新增已跟踪文件必须被判红"

    def test_verify_ignores_unregistered_growth(self, tmp_path: Path) -> None:
        """未归属区新增文件不触发对平红（mission 期预期，墙守卫管辖）。"""
        root = _synthetic_repo(tmp_path, "x = 1\n", "repo-unreg")
        result = hb.build_fingerprints(root, root / MAPPING_REL, expected_modules=1)
        out_dir = tmp_path / "snaps-unreg"
        summary_path = out_dir / "summary.json"
        hb.write_snapshots(result, out_dir, summary_path)
        (root / "cf").mkdir()
        (root / "cf" / "new_thing.py").write_text("z = 3\n", encoding="utf-8")
        failures = hb.verify_snapshots(
            root, root / MAPPING_REL, out_dir, summary_path, expected_modules=1
        )
        assert failures == []

    def test_verify_exit_one_on_deleted_snapshot(self, tmp_path: Path) -> None:
        failures = hb.verify_snapshots(
            REPO_ROOT, MODULES_TOML, tmp_path / "missing", tmp_path / "missing" / "summary.json"
        )
        assert failures
        assert any("缺少" in line for line in failures)


# ---------------------------------------------------------------------------
# determinism 探针（合成 tree）与汇总守恒
# ---------------------------------------------------------------------------


def _synthetic_repo(tmp_path: Path, content: str, dir_name: str = "engine") -> Path:
    """密闭合成仓：git init＋add 后 tracked_files 才有清单可枚举。"""
    root = tmp_path / dir_name
    (root / "mod").mkdir(parents=True)
    toml = root / MAPPING_REL
    toml.parent.mkdir(parents=True)
    toml.write_text(
        """
[[module]]
id = "M-A"
paths = ["mod/"]
""",
        encoding="utf-8",
    )
    (root / "mod" / "a.py").write_text(content, encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "test_a.py").write_text("def test_x():\n    assert True\n", encoding="utf-8")
    (root / "tests" / "conftest.py").write_text("", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=str(root), check=True)
    subprocess.run(["git", "add", "-A"], cwd=str(root), check=True)
    return root


class TestDeterminismAndSummary:
    def test_synthetic_tree_content_flip_changes_fingerprint(self, tmp_path: Path) -> None:
        root_a = _synthetic_repo(tmp_path, "x = 1\n", "repo-a")
        root_b = _synthetic_repo(tmp_path, "x = 2\n", "repo-b")
        fp_a = hb.build_fingerprints(root_a, root_a / MAPPING_REL, expected_modules=1)
        fp_b = hb.build_fingerprints(root_b, root_b / MAPPING_REL, expected_modules=1)
        assert (
            fp_a["summary"]["modules"]["M-A"]["sha256_of_files_payload"]
            != fp_b["summary"]["modules"]["M-A"]["sha256_of_files_payload"]
        )

    def test_synthetic_tree_dir_layout_irrelevant_to_fingerprint(self, tmp_path: Path) -> None:
        root_a = _synthetic_repo(tmp_path, "x = 1\n", "loc-one")
        root_b = _synthetic_repo(tmp_path, "x = 1\n", "loc-two-deeper-nest")
        fp_a = hb.build_fingerprints(root_a, root_a / MAPPING_REL, expected_modules=1)
        fp_b = hb.build_fingerprints(root_b, root_b / MAPPING_REL, expected_modules=1)
        assert (
            fp_a["summary"]["modules"]["M-A"]["sha256_of_files_payload"]
            == fp_b["summary"]["modules"]["M-A"]["sha256_of_files_payload"]
        )

    def test_missing_mapped_file_lands_in_integrity_errors(self, tmp_path: Path) -> None:
        root = _synthetic_repo(tmp_path, "x = 1\n")
        (root / "mod" / "a.py").unlink()
        result = hb.build_fingerprints(root, root / MAPPING_REL, expected_modules=1)
        doc = result["modules"]["M-A"]
        assert doc["file_errors"] and doc["file_errors"][0]["path"] == "mod/a.py"
        assert doc["file_count"] == 0
        assert result["summary"]["integrity"]["modules_with_file_errors"] == ["M-A"]

    def test_live_summary_conserves_total_files(self) -> None:
        """live 汇总守恒（工作树口径；持树探针互斥锁）。"""
        with tree_probe_lock():
            result = hb.build_fingerprints(REPO_ROOT, MODULES_TOML)
        summary = result["summary"]
        assert summary["total_files_covered"] == sum(
            doc["file_count"] for doc in result["modules"].values()
        )
        assert summary["modules_covered"] == MODULE_COUNT
        assert summary["total_tracked_files"] == (
            summary["total_files_covered"] + summary["unregistered_file_count"]
        )


class TestMemoAndBatchRegression:
    """进程内收敛批回归锁（p2-opt · fix-has-test 回归测试义务）。

    两项收敛（平铺表对象身份 memo＋ref 模式 cat-file 批量预取）不得改变
    判定产物：memo 跨表不串扰、批量 sha 与 git 权威逐件一致、错误记录语义
    与逐文件形态逐字一致。
    """

    def test_flat_table_memo_no_cross_table_bleed(self, tmp_path: Path) -> None:
        toml_a = tmp_path / "a" / MAPPING_REL
        toml_a.parent.mkdir(parents=True)
        toml_a.write_text(
            '\n[[module]]\nid = "M-ONE"\npaths = ["shared/x"]\n',
            encoding="utf-8",
        )
        toml_b = tmp_path / "b" / MAPPING_REL
        toml_b.parent.mkdir(parents=True)
        toml_b.write_text(
            '\n[[module]]\nid = "M-TWO"\npaths = ["shared/x"]\n',
            encoding="utf-8",
        )
        table_a = hb.load_module_paths(toml_a, expected_modules=None)
        table_b = hb.load_module_paths(toml_b, expected_modules=None)
        assert hb.resolve_owner("shared/x", table_a) == "M-ONE"
        assert hb.resolve_owner("shared/x", table_b) == "M-TWO"
        assert hb.resolve_owner("shared/x", table_a) == "M-ONE"

    def test_ref_batch_shas_match_git_authority(self, tmp_path: Path) -> None:
        """批量 sha 映射与逐文件 git cat-file 权威值逐件一致（含 missing 错误语义）。"""
        root = _synthetic_repo(tmp_path, "x = 1\n")
        subprocess.run(
            ["git", "-c", "user.email=p@x", "-c", "user.name=p", "commit", "-q", "-m", "c"],
            cwd=str(root),
            check=True,
        )
        paths = ["mod/a.py", "tests/test_a.py", "tests/conftest.py"]
        shas, errors = hb.ref_blob_sha256_batch(root, "HEAD", paths)
        assert errors == []
        for path in paths:
            expected = subprocess.check_output(
                ["git", "-C", str(root), "cat-file", "blob", f"HEAD:{path}"]
            )
            assert shas[path] == hashlib.sha256(expected).hexdigest()
        missing_shas, missing_errors = hb.ref_blob_sha256_batch(root, "HEAD", ["no/such.py"])
        assert missing_shas == {}
        assert missing_errors[0]["path"] == "no/such.py"
        assert "does not exist" in missing_errors[0]["error"]

    def test_build_fingerprints_ref_mode_batch_matches_walk_semantics(self, tmp_path: Path) -> None:
        """ref 模式批量路径指纹与 git 权威逐件一致（错误清单在可解析 ref 下恒空）。

        对照（worktree-mode 缺文件→file_errors 语义）由
        test_missing_mapped_file_lands_in_integrity_errors 持有——ref 模式下
        ls-tree 清单内的对象恒可解析（git 权威面），批量 sha 即权威值。
        """
        root = _synthetic_repo(tmp_path, "x = 1\n")
        subprocess.run(
            ["git", "-c", "user.email=p@x", "-c", "user.name=p", "commit", "-q", "-m", "c"],
            cwd=str(root),
            check=True,
        )
        result = hb.build_fingerprints(root, root / MAPPING_REL, ref="HEAD", expected_modules=1)
        doc = result["modules"]["M-A"]
        assert doc["file_errors"] == []
        expected = subprocess.check_output(
            ["git", "-C", str(root), "cat-file", "blob", "HEAD:mod/a.py"]
        )
        assert doc["files"][0]["sha256"] == hashlib.sha256(expected).hexdigest()


def _repo_with_gitlink(tmp_path: Path) -> Path:
    """密闭合成仓＋gitlink 条目（submodule cacheinfo），HEAD 已提交。"""
    root = _synthetic_repo(tmp_path, "x = 1\n", "repo-gitlink")
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "update-index",
            "--add",
            "--cacheinfo",
            "160000,0123456789012345678901234567890123456789,sub",
        ],
        check=True,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.email=p@x",
            "-c",
            "user.name=p",
            "commit",
            "-q",
            "-m",
            "c2",
        ],
        check=True,
    )
    return root


class TestBatchParserHeaderGuards:
    """SPEC-1（scrutiny r1 回归锁）：批量响应头行判定守卫。

    #893 批量形态曾对非两字段 missing 头与 gitlink（<oid> submodule，尾
    token 非 blob size）无守卫——int(fields[-1]) 炸出未捕获 ValueError，
    从 build_fingerprints 逸出（旧逐文件形态记 file_errors 不中断整体）。
    """

    def test_missing_path_with_space_lands_in_errors(self, tmp_path: Path) -> None:
        """带空格路径的缺席条目（三字段头）按末 token 判缺席，不炸 int()。"""
        root = _synthetic_repo(tmp_path, "x = 1\n", "repo-space")
        subprocess.run(
            ["git", "-c", "user.email=p@x", "-c", "user.name=p", "commit", "-q", "-m", "c"],
            cwd=str(root),
            check=True,
        )
        shas, errors = hb.ref_blob_sha256_batch(root, "HEAD", ["has space/x.py", "mod/a.py"])
        assert "mod/a.py" in shas, shas
        assert len(errors) == 1
        assert errors[0]["path"] == "has space/x.py"
        assert errors[0]["error"] == "fatal: path 'HEAD:has space/x.py' does not exist"

    def test_gitlink_lands_in_errors_not_value_error(self, tmp_path: Path) -> None:
        """gitlink（<oid> submodule 头）转错误清单记录，不炸未捕获 ValueError。"""
        root = _repo_with_gitlink(tmp_path)
        shas, errors = hb.ref_blob_sha256_batch(root, "HEAD", ["sub", "mod/a.py"])
        assert set(shas) == {"mod/a.py"}, shas
        assert len(errors) == 1
        assert errors[0]["path"] == "sub"
        assert "unsupported cat-file response" in errors[0]["error"]

    def test_build_fingerprints_ref_mode_survives_gitlink(self, tmp_path: Path) -> None:
        """端到端：模块管辖区含 gitlink 时 ref 模式记 file_errors 不中断。"""
        root = _repo_with_gitlink(tmp_path)
        toml = root / MAPPING_REL
        toml.write_text(
            '\n[[module]]\nid = "M-A"\npaths = ["mod/", "sub"]\n',
            encoding="utf-8",
        )
        result = hb.build_fingerprints(root, toml, ref="HEAD", expected_modules=1)
        doc = result["modules"]["M-A"]
        assert doc["file_count"] == 1, doc["files"]
        assert [e["path"] for e in doc["file_errors"]] == ["sub"]

    def test_plain_missing_error_message_unchanged(self, tmp_path: Path) -> None:
        """两字段 plain missing 的错误记录逐字节不变（历史语义锁定）。"""
        root = _synthetic_repo(tmp_path, "x = 1\n", "repo-plain")
        shas, errors = hb.ref_blob_sha256_batch(root, "HEAD", ["no/such.py"])
        assert shas == {}
        assert errors == [
            {"path": "no/such.py", "error": "fatal: path 'HEAD:no/such.py' does not exist"}
        ]
