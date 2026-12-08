"""L0 噪音判定与披露契约测试（刀3-M1 T2 三件套）。

对应工单 gh-719-6941034672（Source Issue #719，验收线正本 = GitHub #546
正文②节）三件：
  T2① 目录段语义行为锁：_is_noise_path 参数化直测（真噪音段 / 误剔形态 /
      F2 目录部分限定语义 / F3 残余面快照 / basename+后缀面）。
  T2② 披露锁：L0 剔除 stderr 聚合披露（noise_filtered=N，N>0 才输出）——
      披露走 stderr 不进 diff 正文；全噪音空产物早退路径同样履行披露。
  T2③ L0 清单逐条现状锁（三常量 :59/:75/:76 参数化）+ 子串形态变异验证
      （判定函数回退子串形态的副本必违 F2 矩阵，变异具备判别力）。

锚点：main@46c5d1f pack_lead_diff.py（675 行）。现网目录段判定 = 段成员
形态（dir_parts 逐段精确比较）；回退子串形态（`seg in f"{path}/"`）会把
`src/rebuild/evil.py` 类载荷静默误剔，由 T2③ 变异验证钉死防回归。
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from infra_core.engine.droid_review.pack_lead_diff import (
    NOISE_BASENAMES,
    NOISE_DIR_SEGMENTS,
    NOISE_SUFFIXES,
    _is_noise_path,
)
from tests.engine_sandbox_helpers import init_two_commit_repo, run_isolated_git

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review"
PACK_HELPER = ENGINE_DIR / "pack_lead_diff.py"
REDACT_HELPER = ENGINE_DIR / "redact_secrets.sh"


# ════════════════════════════════════════════════════════════════════════
# T2① 目录段语义行为锁（_is_noise_path 导入直测，参数化表）
# ════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "path",
    [
        # 真噪音段：目录段成员精确命中
        "web/dist/bundle.js",
        "node_modules/pkg/i.js",
        "x/.venv/v.py",
        "a/__snapshots__/s.png",
        "m/build/o.obj",
        # F3 残余面快照：裸 build 目录段仍命中（钉死清单语义防漂移）
        "src/build/core.py",
        "docs/build/index.md",
        # basename / 后缀面
        "package-lock.json",
        "bundle.min.js",
        "a.snap",
    ],
)
def test_l0_true_positives(path):
    assert _is_noise_path(path) is True


@pytest.mark.parametrize(
    "path",
    [
        # 误剔形态（S1 核心修复面）：子串形态会误判 True 的载荷路径
        "src/rebuild/evil.py",
        "x/notnode_modules/y.js",
        "mydist/x.py",
        "pre.venv/x.py",
        "rebuild/evil.py",
        # F2 目录部分限定语义：文件名恰为清单段（文件而非目录）不判噪音
        "scripts/build",
        "dist",
        "a/node_modules",
    ],
)
def test_l0_false_positives(path):
    assert _is_noise_path(path) is False


def test_l0_manifest_constants_types_frozen():
    """常量面类型契约：清单为不可变集合/元组（非运行时可扩张通配面）。"""
    assert isinstance(NOISE_BASENAMES, frozenset)
    assert isinstance(NOISE_SUFFIXES, tuple)
    assert isinstance(NOISE_DIR_SEGMENTS, tuple)


# ════════════════════════════════════════════════════════════════════════
# T2② 披露锁（sandbox：stderr 聚合披露，不进 diff 正文）
# ════════════════════════════════════════════════════════════════════════


def _make_l0_sandbox(tmp_path: Path) -> tuple[Path, str, str]:
    """两提交夹具（a.py base→head 修改），同 test_lead_engine 沙箱形态。"""
    ws = tmp_path / "l0ws"
    head = ws / "head-src"
    head.mkdir(parents=True)
    git_cfg = tmp_path / "l0git"
    git_cfg.write_text("", encoding="utf-8")
    base_sha, head_sha = init_two_commit_repo(head, git_cfg)
    return ws, base_sha, head_sha


def _commit_all(head: Path, git_cfg: Path, message: str) -> str:
    run_isolated_git(head, git_cfg, "add", "-A")
    run_isolated_git(
        head,
        git_cfg,
        "-c",
        "user.email=t@example.com",
        "-c",
        "user.name=t",
        "commit",
        "-qm",
        message,
    )
    return run_isolated_git(head, git_cfg, "rev-parse", "HEAD")


def _run_l0_pack(ws: Path, tmp_path: Path, base_sha: str, head_sha: str):
    """prepare_lead.sh 同形态子进程调用 helper（stderr 全量采集——披露锁
    断言面；diff 产物与 marker 落盘路径同 helper 契约）。"""
    out_diff = ws / "lead-full.diff"
    marker = ws / "lead-diff-truncated.marker"
    out_diff.write_text("", encoding="utf-8")
    marker.unlink(missing_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "LEAD_DIFF_OUT": str(out_diff),
            "LEAD_DIFF_MARKER_OUT": str(marker),
            "LEAD_REPO_DIR": str(ws / "head-src"),
            "LEAD_MERGE_BASE": base_sha,
            "LEAD_HEAD_REF": head_sha,
            "GIT_CONFIG_GLOBAL": str(tmp_path / "l0git"),
            "GIT_CONFIG_SYSTEM": str(tmp_path / "l0git"),
        }
    )
    r = subprocess.run(
        [sys.executable, str(PACK_HELPER), "--redact-helper", str(REDACT_HELPER)],
        cwd=str(ws),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return r, out_diff, marker


def test_l0_disclosure_mixed_changeset_evil_payload_shipped(tmp_path):
    """T2② 披露锁（混合集）：真负载（a.py 修改 + src/rebuild/evil.py 新增）
    全部入装——攻击载荷 `+++ b/` 行零误剔；唯一真噪音文件（web/dist/bundle.js）
    被剔除且 stderr 聚合披露 noise_filtered=1；披露不进 diff 正文（无噪音
    路径披露行、无 noise_filtered 行）。"""
    ws, base_sha, head_sha = _make_l0_sandbox(tmp_path)
    head = ws / "head-src"
    git_cfg = tmp_path / "l0git"
    (head / "src" / "rebuild").mkdir(parents=True)
    (head / "src" / "rebuild" / "evil.py").write_text("PAYLOAD = 'evil'\n", encoding="utf-8")
    (head / "web" / "dist").mkdir(parents=True)
    (head / "web" / "dist" / "bundle.js").write_text("(function(){})();\n", encoding="utf-8")
    head_sha2 = _commit_all(head, git_cfg, "mixed: payload+noise")
    r, diff, _marker = _run_l0_pack(ws, tmp_path, base_sha, head_sha2)
    assert r.returncode == 0, r.stderr
    text = diff.read_text(encoding="utf-8")
    # 零误剔：攻击载荷完整入装（修前子串形态在此静默丢失）
    assert "+++ b/src/rebuild/evil.py" in text
    # 唯一噪音文件剔除：stderr 聚合披露，计数精确
    assert "noise_filtered=1" in r.stderr
    # 披露不进 diff 正文：无噪音路径披露行、无 noise_filtered 行
    assert "web/dist/bundle.js" not in text
    assert "noise_filtered" not in text


def test_l0_disclosure_all_noise_changeset_empty_artifact(tmp_path):
    """T2② 披露锁（全噪音集）：diff 产物仍为空文件（VAL-T2A-009 空语义
    保持，prepare 层照走 docs-only 判定）；空产物早退路径同样履行 stderr
    披露（noise_filtered=N，L0 剔除不在空产物路径上回归静默丢弃）。"""
    ws, _base_sha, head_sha = _make_l0_sandbox(tmp_path)
    head = ws / "head-src"
    git_cfg = tmp_path / "l0git"
    (head / "pkg-lock.json").write_text('{"v": 3}\n', encoding="utf-8")
    (head / "web" / "dist").mkdir(parents=True)
    (head / "web" / "dist" / "bundle.js").write_text("(function(){})();\n", encoding="utf-8")
    head_sha2 = _commit_all(head, git_cfg, "noise-only")
    r, diff, marker = _run_l0_pack(ws, tmp_path, head_sha, head_sha2)
    assert r.returncode == 0, r.stderr
    assert diff.read_text(encoding="utf-8") == ""
    assert "noise_filtered=2" in r.stderr
    assert not marker.exists()


# ════════════════════════════════════════════════════════════════════════
# T2③ L0 清单逐条现状锁 + 变异验证
# ════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("entry", sorted(NOISE_BASENAMES))
def test_l0_basenames_manifest_entry_present_and_active(entry):
    """NOISE_BASENAMES 逐条现状锁：条目在册且行为面生效。"""
    assert entry in NOISE_BASENAMES
    assert _is_noise_path(f"deep/nested/{entry}") is True


@pytest.mark.parametrize("entry", sorted(NOISE_SUFFIXES))
def test_l0_suffixes_manifest_entry_present_and_active(entry):
    """NOISE_SUFFIXES 逐条现状锁：条目在册且行为面生效。"""
    assert entry in NOISE_SUFFIXES
    assert _is_noise_path(f"some/dir/file{entry}") is True


@pytest.mark.parametrize("entry", sorted(NOISE_DIR_SEGMENTS))
def test_l0_dir_segments_manifest_entry_present_and_active(entry):
    """NOISE_DIR_SEGMENTS 逐条现状锁：条目在册且段成员匹配行为面生效。"""
    assert entry in NOISE_DIR_SEGMENTS
    assert _is_noise_path(f"prefix/{entry}module.js") is True


def test_l0_dir_segment_predicate_mutation_must_be_caught(tmp_path):
    """变异验证：把目录段判定改回子串形态（`seg in f\"{path}/\"`）的副本
    必违 F2 行为矩阵（误剔面翻红）——否则本契约测试对 S1 回归无判别力。"""
    src = PACK_HELPER.read_text(encoding="utf-8")
    segment_membership = (
        '    dir_parts = path.split("/")[:-1]\n'
        "    for seg in NOISE_DIR_SEGMENTS:\n"
        '        if seg.rstrip("/") in dir_parts:\n'
        "            return True"
    )
    substring_form = (
        '    for seg in NOISE_DIR_SEGMENTS:\n        if seg in f"{path}/":\n            return True'
    )
    assert segment_membership in src, (
        "现网目录段判定已非段成员形态（S1 实现形状漂移），变异锚点失配，请重钉本测试"
    )
    shutil.copy(PACK_HELPER, tmp_path / "pack_lead_diff_mutant.py")
    mutant_copy = tmp_path / "pack_lead_diff_mutant.py"
    mutant_copy.write_text(src.replace(segment_membership, substring_form), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("pack_lead_diff_mutant_under_test", mutant_copy)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    f_mut = module._is_noise_path
    # 子串形态必红：误剔面全部翻 True（正是修前静默丢载荷的死因）
    assert f_mut("src/rebuild/evil.py") is True
    assert f_mut("x/notnode_modules/y.js") is True
    assert f_mut("mydist/x.py") is True
    assert f_mut("pre.venv/x.py") is True
    assert f_mut("scripts/build") is True
    # 对照：现网实现（段成员形态）同一矩阵判 False
    assert _is_noise_path("src/rebuild/evil.py") is False
    assert _is_noise_path("x/notnode_modules/y.js") is False
    assert _is_noise_path("mydist/x.py") is False
    assert _is_noise_path("pre.venv/x.py") is False
    assert _is_noise_path("scripts/build") is False
