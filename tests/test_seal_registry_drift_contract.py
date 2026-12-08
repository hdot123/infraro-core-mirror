"""封印指纹 ↔ 登记面双端一致探针（第九阶段 P2 · F-TD-18-a 盲区补钉）。

现实背景：P1 封印漂移事件是 F-TD-18-a 的活体复现——受封印管辖文件在 PR 侧
合规 append（留账文件），但指纹快照只在 main push 的 CI 腿对平，PR 侧看不到；
main push 才红。本件把「登记面↔封印指纹」一致性前移到测试侧：

* 正例：真树按落盘封印锚重算，16 模块指纹＋汇总全量对平（零不一致）；
* 负例（路径内漂移）：密闭合成树上先生成相符指纹，再只改一个受封印管辖的
  文件（不改指纹），重算必须红——证明「路径内漂移在测试侧可见」；
* 登记桥：合成树的 paths 声明与封印文档 paths 同源于同一 TOML（登记面漂移
  亦被对平比较覆盖，files 清单集合随 paths 变化而改变）。

只加 tests/ 探针，不改两 TOML／workflow／封印管辖文件；封印不动（verify rc=0
由既有 CI 腿与本件正例双端锁定）。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.tree_probe_lock import tree_probe_lock

pytestmark = [pytest.mark.business_policy, pytest.mark.security]

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = REPO_ROOT / "scripts" / "hardening_baseline.py"
SNAPSHOT_DIR = REPO_ROOT / "evidence" / "step3-modularization" / "baseline-fingerprints"
MODULES_TOML = REPO_ROOT / "docs" / "specs" / "modules.toml"

# 与 tests/test_hardening_baseline_contract.py 同款动态加载（脚本非包内模块）。
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("seal_drift_hardening_under_test", TOOL_PATH)
hb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hb)


def _synth_tree(tmp_path: Path, content: str, label: str) -> Path:
    """密闭合成仓：16 模块缩为 1，一文件入封印；git 索引即可供指纹工具读取。"""
    root = tmp_path / label
    root.mkdir()
    toml = root / "docs" / "specs" / "modules.toml"
    toml.parent.mkdir(parents=True)
    toml.write_text(
        '[[module]]\nid = "M-X"\npaths = ["managed/owned.py"]\n',
        encoding="utf-8",
    )
    owned = root / "managed" / "owned.py"
    owned.parent.mkdir(parents=True)
    owned.write_text(content, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    return root


class TestSealRegistryDoubleEnd:
    def test_live_tree_seal_matches_registration_faces(self) -> None:
        """真树正例：落盘封印与登记面（两 TOML）双端一致，漂移即红。

        真树并发探针窗口（wall e2e 注入）与指纹重算必须互斥——沿用单源树锁。
        """
        with tree_probe_lock():
            failures = hb.verify_snapshots(
                REPO_ROOT, MODULES_TOML, SNAPSHOT_DIR, SNAPSHOT_DIR / "summary.json"
            )
        assert not failures, f"封印指纹与登记面漂移（测试侧红）: {failures}"

    def test_path_internal_drift_red_before_main_push(self, tmp_path: Path) -> None:
        """负例：封印管辖文件改动而指纹未更新 → 对平必须红（不等 main push）。"""
        root = _synth_tree(tmp_path, "x = 1\n", "drift-red")
        out_dir = tmp_path / "seals-red"
        out_dir.mkdir()
        toml = root / "docs" / "specs" / "modules.toml"
        sealed_file = root / "managed" / "owned.py"

        result = hb.build_fingerprints(root, toml, expected_modules=1)
        hb.write_snapshots(result, out_dir, out_dir / "summary.json")

        clean = hb.verify_snapshots(
            root, toml, out_dir, out_dir / "summary.json", expected_modules=1
        )
        assert clean == [], f"密闭基线应绿，实得: {clean}"

        # 只改封印管辖文件（路径内），指纹保持原样——P1 漂移的同型复现。
        sealed_file.write_text("x = 2\n", encoding="utf-8")

        drift = hb.verify_snapshots(
            root, toml, out_dir, out_dir / "summary.json", expected_modules=1
        )
        assert drift, "路径内漂移必须在测试侧红，不能等 main push 才发现"
        assert any("M-X" in item for item in drift), f"漂移判词未指向管辖模块: {drift}"

    def test_registration_path_drift_red(self, tmp_path: Path) -> None:
        """负例：登记面 paths 漂移（新增管辖文件）而指纹未更新 → 同样红。"""
        root = _synth_tree(tmp_path, "x = 1\n", "registry-red")
        out_dir = tmp_path / "seals-registry-red"
        out_dir.mkdir()
        toml = root / "docs" / "specs" / "modules.toml"
        result = hb.build_fingerprints(root, toml, expected_modules=1)
        hb.write_snapshots(result, out_dir, out_dir / "summary.json")
        assert (
            hb.verify_snapshots(root, toml, out_dir, out_dir / "summary.json", expected_modules=1)
            == []
        )

        extra = root / "managed" / "added.py"
        extra.write_text("y = 3\n", encoding="utf-8")
        toml.write_text(
            '[[module]]\nid = "M-X"\npaths = ["managed/owned.py", "managed/added.py"]\n',
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "-A"], cwd=root, check=True)

        drift = hb.verify_snapshots(
            root, toml, out_dir, out_dir / "summary.json", expected_modules=1
        )
        assert drift and any("M-X" in item for item in drift), (
            f"登记面新增路径而指纹未更新必须红: {drift}"
        )
