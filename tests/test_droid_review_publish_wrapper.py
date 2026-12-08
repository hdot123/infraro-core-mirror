r"""scripts/droid_review/publish_findings.py wrapper 专项行为测试（刀1 1b M-PUB T-P5）.

双通道契约（承 M-PUB:待补①）：
- A 面（subprocess 直调）：`python3 scripts/droid_review/publish_findings.py --help`
  rc=0——re-export main 可入 CLI；usage 错参 rc=2 与发布器 argparse 自退同源透传
- B 面（import 面）：`from droid_review.publish_findings import main, validate_findings`
  成功且与引擎权威副本 is 同体（wrapper 是 re-export 薄壳，非独立实现）
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine"
SRC_ROOT = REPO_ROOT / "src"
WRAPPER = REPO_ROOT / "scripts" / "droid_review" / "publish_findings.py"
ENGINE_PUBLISH = ENGINE_DIR / "droid_review" / "publish_findings.py"

sys.path.insert(0, str(ENGINE_DIR))
# wrapper 的绝对导入走 `infra_core.engine...` 包面；本机 site-packages 可能残留
# 旧版非可编辑安装，此处把 repo src/ 钉在 sys.path 首位，保证被测对象=仓库权威
# 树（runner 侧由 `pip install -e .` 提供同一解析，生产通道等价）。
sys.path.insert(0, str(SRC_ROOT))

pytestmark = pytest.mark.business_policy


class TestWrapperChannelA:
    def test_help_exit_zero(self):
        """A 面：直调 wrapper --help rc=0（re-export main 可入）。"""
        cp = self._run_wrapper("--help")
        assert cp.returncode == 0, cp.stderr
        assert "usage:" in cp.stdout

    def test_usage_error_exit_two_passthrough(self):
        """A 面：required 缺参 → argparse 自退 rc=2（发布器同源，透传不吞）。"""
        cp = self._run_wrapper()
        assert cp.returncode == 2, f"expected argparse usage rc=2, got {cp.returncode}"
        assert "usage:" in cp.stderr

    def test_wrapper_engine_help_same_source(self):
        """A/B 同源对照：wrapper --help 与引擎副本 --help 输出一致（零漂移）。"""
        a = self._run_wrapper("--help")
        b = subprocess.run(
            [sys.executable, str(ENGINE_PUBLISH), "--help"],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            check=False,
        )
        assert a.returncode == b.returncode == 0
        assert a.stdout == b.stdout

    @staticmethod
    def _run_wrapper(*args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "PYTHONPATH": str(SRC_ROOT)}
        return subprocess.run(
            [sys.executable, str(WRAPPER), *args],
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            env=env,
            check=False,
        )


class TestWrapperChannelB:
    def test_import_main_and_validate_findings_same_object(self):
        """B 面：wrapper 按模块加载后 main/validate_findings 与引擎权威副本 is 同体。

        wrapper 自身以 `from infra_core.engine.droid_review.publish_findings
        import main, validate_findings` 引擎导入（sys.path 首位钉 repo src/），
        故同体判定走该别名（sys.modules 同一模块对象）。
        `droid_review.publish_findings`（conftest 面包屑别名）与该别名指向
        同一物理文件——双别名各自成模块对象是 Python 语义，契约锁的是
        wrapper→引擎 re-export 零拷贝，不是跨别名模块身份。
        """
        import importlib.util

        import infra_core.engine.droid_review.publish_findings as engine_mod

        spec = importlib.util.spec_from_file_location(
            "scripts_droid_review_publish_findings_wrapper", WRAPPER
        )
        assert spec is not None and spec.loader is not None
        wrapper_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wrapper_mod)

        assert wrapper_mod.main is engine_mod.main
        assert wrapper_mod.validate_findings is engine_mod.validate_findings
        assert wrapper_mod.__all__ == ["main", "validate_findings"]
        # 双别名同物理文件（单一真源：conftest 面包屑与包面别名不分裂实现）
        from droid_review import publish_findings as droid_mod

        assert Path(droid_mod.__file__).resolve() == Path(engine_mod.__file__).resolve()

    def test_import_via_scripts_path_package(self):
        """scripts/droid_review/ 具备包面（__init__）时 import 通道同体（与 A 面直调
        同一物理文件解析，禁双实现）。"""
        pkg_dir = WRAPPER.parent
        assert (pkg_dir / "publish_findings.py").exists()
        engine_text = ENGINE_PUBLISH.read_text(encoding="utf-8")
        wrapper_text = WRAPPER.read_text(encoding="utf-8")
        # wrapper 引擎导入行必须指向引擎权威模块（单一真源）
        assert "from infra_core.engine.droid_review.publish_findings import" in wrapper_text
        assert "def main" not in wrapper_text, "wrapper 不得内嵌独立 main 实现（单一真源漂移面）"
        assert "def main" in engine_text
