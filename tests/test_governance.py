"""治理自检测试（VAL-SCAF-006 判定表全覆盖 + dry-run CLI + action 等价性）"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

import infra_core.governance
from infra_core.governance import (
    DEFAULT_PROTECTED_PATTERNS,
    EXIT_DENY,
    check_governance,
)

pytestmark = [pytest.mark.security, pytest.mark.business_policy]


class TestCheckGovernance:
    """check_governance 判定表（第五步 M2 收敛后 API：tuple[bool, str]）

    收敛裁定把包内判定 API 对齐 action 侧 (allowed, reason) 双元组；
    命中模式经 deny reason 承载（sorted joined），旧 GovernanceVerdict
    结构化字段随 98% AST 等价双写一并退役（生产零消费者，裁定证据见
    evidence/step5-api-unification/m2/10-governance-verdict-record.md）。"""

    def test_non_owner_touching_protected_path_denied(self):
        allowed, reason = check_governance(
            changed_files=[".evolution/config.yml"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert ".evolution/**" in reason, f"deny reason 应承载命中模式: {reason}"

    def test_non_owner_editing_readme_allowed(self):
        allowed, reason = check_governance(
            changed_files=["README.md", "docs/architecture.md"],
            pr_author="someone-else",
        )
        assert allowed is True
        assert "未触碰受保护路径" in reason

    def test_owner_touching_protected_path_allowed(self):
        allowed, reason = check_governance(
            changed_files=[".evolution/config.yml", ".github/workflows/ci.yml"],
            pr_author="hdot123",
        )
        assert allowed is True
        assert "owner（hdot123）修改受保护路径" in reason

    def test_empty_author_fail_closed(self):
        allowed, reason = check_governance(changed_files=["README.md"], pr_author="")
        assert allowed is False
        assert "fail-closed" in reason

    def test_empty_changed_files_allowed(self):
        allowed, reason = check_governance(changed_files=[], pr_author="someone-else")
        assert allowed is True
        assert "未触碰受保护路径" in reason

    def test_directory_entry_itself_matches(self):
        """目录条目本身（如路径恰为 `.evolution`）也算触碰受保护路径"""
        allowed, reason = check_governance(changed_files=[".evolution"], pr_author="someone-else")
        assert allowed is False
        assert ".evolution/**" in reason

    def test_renamed_into_protected_path_detected(self):
        allowed, _ = check_governance(
            changed_files=[".evolution/moved.yml"],
            pr_author="someone-else",
        )
        assert allowed is False

    def test_engine_source_protected(self):
        allowed, reason = check_governance(
            changed_files=["src/infra_core/engine/evolution_scanner.py"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert "src/infra_core/engine/**" in reason

    def test_webhook_scripts_protected(self):
        allowed, reason = check_governance(
            changed_files=["webhook-scripts/MANIFEST.sh"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert "webhook-scripts/**" in reason

    def test_workflows_dir_protected(self):
        allowed, reason = check_governance(
            changed_files=[".github/workflows/ci.yml"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert ".github/workflows/**" in reason

    def test_docs_specs_registry_protected(self):
        allowed, reason = check_governance(
            changed_files=["docs/specs/modules.toml"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert "docs/specs/**" in reason

    def test_module_wall_guard_protected(self):
        allowed, reason = check_governance(
            changed_files=["scripts/check_module_wall.py"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert "scripts/check_module_wall.py" in reason

    def test_step4_crosswalk_generator_protected(self):
        allowed, reason = check_governance(
            changed_files=["evidence/step4-api-wall/closeout/gen-crosswalk-table.py"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert "evidence/step4-api-wall/closeout/gen-crosswalk-table.py" in reason

    def test_owner_touching_registry_face_allowed(self):
        allowed, _ = check_governance(
            changed_files=["docs/specs/modules.toml", "scripts/check_module_wall.py"],
            pr_author="hdot123",
        )
        assert allowed is True

    def test_unprotected_src_allowed_for_non_owner(self):
        """受保护模式只覆盖 engine 子树，packs/cli 等源码不拦"""
        allowed, _ = check_governance(
            changed_files=["src/infra_core/cli.py", "src/infra_core/packs/__init__.py"],
            pr_author="someone-else",
        )
        assert allowed is True

    def test_custom_patterns_respected(self):
        allowed, reason = check_governance(
            changed_files=["zone/thing.yml"],
            pr_author="someone-else",
            protected_patterns=["zone/**"],
        )
        assert allowed is False
        assert "zone/**" in reason

    def test_mixed_changes_single_protected_denied(self):
        """非受保护 + 受保护混合变更：只要触碰受保护路径即拒绝非 owner"""
        allowed, reason = check_governance(
            changed_files=["README.md", ".evolution/config.yml", "tests/test_x.py"],
            pr_author="someone-else",
        )
        assert allowed is False
        assert ".evolution/**" in reason
        assert "README.md" not in reason, "deny reason 只承载命中模式，不列未命中文件"


class TestGovernanceDryRunCli:
    """CLI dry-run（VAL-SCAF-006 证据 (b)：本地模拟三分支判定）"""

    def _run(self, *cli_args: str) -> subprocess.CompletedProcess[str]:
        # Subprocess must be able to import infra_core even when the package
        # is not pip-installed (source checkout): prepend src/ to PYTHONPATH.
        # In CI (pip install -e) this is redundant but harmless.
        env = dict(os.environ)
        src_dir = str(Path(__file__).resolve().parent.parent / "src")
        env["PYTHONPATH"] = (
            src_dir + os.pathsep + env.get("PYTHONPATH", "") if env.get("PYTHONPATH") else src_dir
        )
        return subprocess.run(
            [sys.executable, "-m", "infra_core.governance", *cli_args],
            capture_output=True,
            text=True,
            env=env,
        )

    def test_dry_run_non_owner_protected_path_denied(self):
        result = self._run("--author", "someone-else", "--files", ".evolution/config.yml")
        assert result.returncode == EXIT_DENY
        assert "拒绝" in result.stdout or "只有" in result.stdout
        assert "Traceback" not in result.stderr

    def test_dry_run_non_owner_unprotected_allowed(self):
        result = self._run("--author", "someone-else", "--files", "README.md")
        assert result.returncode == 0
        assert "Traceback" not in result.stderr

    def test_dry_run_owner_protected_path_allowed(self):
        result = self._run("--author", "hdot123", "--files", ".evolution/config.yml")
        assert result.returncode == 0
        assert "Traceback" not in result.stderr

    def test_dry_run_files_from_stdin(self):
        env = dict(os.environ)
        src_dir = str(Path(__file__).resolve().parent.parent / "src")
        env["PYTHONPATH"] = (
            src_dir + os.pathsep + env.get("PYTHONPATH", "") if env.get("PYTHONPATH") else src_dir
        )
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "infra_core.governance",
                "--author",
                "someone-else",
                "--files-from",
                "-",
            ],
            input=".github/workflows/ci.yml\nREADME.md\n",
            capture_output=True,
            text=True,
            env=env,
        )
        assert result.returncode == EXIT_DENY

    def test_dry_run_custom_owner_and_patterns(self):
        result = self._run(
            "--author",
            "alice",
            "--owner",
            "alice",
            "--patterns",
            "zone/**",
            "--files",
            "zone/a.yml",
        )
        assert result.returncode == 0

    def test_default_patterns_match_contract(self):
        """默认受保护模式与 governance 契约一致（U-4 扩展：登记面＋守卫本体＋
        step4 closeout 生成器纳入保护面）"""
        assert DEFAULT_PROTECTED_PATTERNS == (
            ".evolution/**",
            ".github/workflows/**",
            "src/infra_core/engine/**",
            "webhook-scripts/**",
            "docs/specs/**",
            "scripts/check_module_wall.py",
            "evidence/step4-api-wall/closeout/gen-crosswalk-table.py",
        )


class TestActionScriptEquivalence:
    """action 内嵌脚本与包内模块判定等价（消费仓在任意 base 使用 action，
    不能假设 infra-core 已安装，故 action 自带脚本；两者必须判定一致）"""

    ACTION_SCRIPT = (
        Path(__file__).resolve().parent.parent
        / "actions"
        / "governance-check"
        / "governance_check.py"
    )

    CASES = [
        # (changed_files, author, owner, patterns)
        ([".evolution/config.yml"], "someone-else", "hdot123", None),
        (["README.md", "docs/architecture.md"], "someone-else", "hdot123", None),
        ([".evolution/config.yml", ".github/workflows/ci.yml"], "hdot123", "hdot123", None),
        ([], "someone-else", "hdot123", None),
        (["README.md"], "", "hdot123", None),
        ([".evolution"], "someone-else", "hdot123", None),
        (["src/infra_core/engine/evolution_scanner.py"], "someone-else", "hdot123", None),
        (["webhook-scripts/MANIFEST.sh"], "someone-else", "hdot123", None),
        (["src/infra_core/cli.py"], "someone-else", "hdot123", None),
        (["zone/a.yml", "zone/b.yml"], "alice", "bob", ["zone/**"]),
        (["zone/a.yml"], "alice", "alice", ["zone/**"]),
    ]

    def _run_action_script(
        self,
        files: list[str],
        author: str,
        owner: str,
        patterns: list[str] | None,
    ):
        cmd = [sys.executable, str(self.ACTION_SCRIPT), "--author", author, "--owner", owner]
        if patterns is not None:
            cmd += ["--patterns", ",".join(patterns)]
        for f in files:
            cmd += ["--files", f]
        return subprocess.run(cmd, capture_output=True, text=True)

    def test_action_script_exists(self):
        assert self.ACTION_SCRIPT.exists()

    def test_equivalent_verdicts_on_decision_table(self):
        from infra_core.governance import check_governance as pkg_check

        for files, author, owner, patterns in self.CASES:
            pkg_allowed, _ = pkg_check(
                changed_files=files,
                pr_author=author,
                owner_login=owner,
                protected_patterns=patterns or list(DEFAULT_PROTECTED_PATTERNS),
            )
            action = self._run_action_script(files, author, owner, patterns)
            assert action.returncode == (0 if pkg_allowed else 1), (
                f"判定不一致：files={files} author={author} owner={owner} "
                f"patterns={patterns} pkg.allowed={pkg_allowed} "
                f"action.exit={action.returncode} action.stderr={action.stderr}"
            )
            assert "Traceback" not in action.stderr, action.stderr

    def test_action_script_stdin_mode(self):
        result = subprocess.run(
            [
                sys.executable,
                str(self.ACTION_SCRIPT),
                "--author",
                "someone-else",
                "--files-from",
                "-",
            ],
            input=".evolution/config.yml\n",
            capture_output=True,
            text=True,
        )
        assert result.returncode == EXIT_DENY


ACTION_YML = Path(__file__).resolve().parent.parent / "actions" / "governance-check" / "action.yml"


class TestActionFetchStepContract:
    """governance-check 拉取步契约（M-GOV 刀2-MG-8，VAL-MGOV-002 S2 声明）。

    文本半：PR_NUMBER env 表达式在位 + fail-closed 注释与 exit 1 分支在位 +
    S2 声明头注特征串（pull_request* context）在位。行为半：伪造 gh 不可达
    （PATH 注入假 gh）执行 governance_check.py 拉取路径 → 断言 exit 1。
    """

    def test_fetch_step_text_contract(self):
        doc = yaml.safe_load(ACTION_YML.read_text(encoding="utf-8"))
        step = doc["runs"]["steps"][0]
        assert step.get("shell") == "bash", "拉取步必须是 bash shell"

        # ① PR_NUMBER env 表达式在位（pull_request 事件号；非 PR 上下文为空）
        env = step.get("env") or {}
        pr_number_expr = str(env.get("PR_NUMBER", ""))
        assert "github.event.pull_request.number" in pr_number_expr, (
            f"拉取步 PR_NUMBER env 必须读 github.event.pull_request.number，实际 {pr_number_expr!r}"
        )

        script = str(step.get("run", ""))

        # ② fail-closed 注释 + exit 1 分支在位（API 失败绝不静默放行）
        assert "fail-closed" in script, "拉取步必须声明 fail-closed 语义"
        assert "exit 1" in script, "拉取步必须有 exit 1 分支（fail-closed）"
        assert "repos/${REPO}/pulls/${PR_NUMBER}/files" in script, (
            "拉取步必须调 PR files API（PR_NUMBER 空时必然失败）"
        )

        # ③ S2 声明头注特征串在位（非 PR 调用方须显式适配，本 action 不代为放宽）
        assert "pull_request* context" in script, (
            "拉取步头注必须含 S2 作用域声明特征串「pull_request* context」"
        )

    def test_fetch_step_fails_closed_when_gh_unreachable(self, tmp_path: Path):
        """行为半：gh 不可达（PATH 前置假 gh，退出码 3）→ 拉取失败 → exit 1。"""
        fake_gh_dir = tmp_path / "bin"
        fake_gh_dir.mkdir()
        fake_gh = fake_gh_dir / "gh"
        fake_gh.write_text("#!/usr/bin/env bash\nexit 3\n", encoding="utf-8")
        fake_gh.chmod(0o755)

        env = dict(os.environ)
        env["PATH"] = f"{fake_gh_dir}{os.pathsep}{env['PATH']}"
        env.update(
            {
                "GH_TOKEN": "stub-token",
                "PR_NUMBER": "42",
                "PR_AUTHOR": "someone-else",
                "REPO": "hdot123/infraro-core",
                "OWNER_LOGIN": "hdot123",
                "PROTECTED_PATTERNS": ".evolution/**",
                "GITHUB_ACTION_PATH": "",
            }
        )

        action_doc = yaml.safe_load(ACTION_YML.read_text(encoding="utf-8"))
        step = action_doc["runs"]["steps"][0]
        script_path = tmp_path / "fetch_step.sh"
        script_path.write_text(step["run"], encoding="utf-8")
        result = subprocess.run(
            ["bash", str(script_path)],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(tmp_path),
            timeout=60,
        )
        assert result.returncode == 1, (
            f"gh 不可达时拉取步必须 exit 1（fail-closed），"
            f"实际 {result.returncode}：{result.stdout + result.stderr}"
        )
        assert "fail-closed" in result.stdout + result.stderr or "无法获取" in (
            result.stdout + result.stderr
        ), "必须显式报拉取失败（不静默放行）"


class TestGovernanceActionByteTwin:
    """第五步 M2 governance 双写裁定（收敛单源判定体）的字节锁面。

    src/infra_core/governance.py 为权威正本，actions/governance-check/
    governance_check.py 为自包含分发副本（composite action 不能假设包已
    安装），两者逐字节一致并经 .evolution/mirrors.toml 登记轨道豁免
    DUPLICATE 检测。豁免带保险：任一侧漂移即本测试红 + 检测自动恢复。
    先例：TestBundledPublishCopy（publish_findings 字节孪生）。
    """

    PACKAGE_MODULE = Path(infra_core.governance.__file__)
    ACTION_SCRIPT = (
        Path(__file__).resolve().parent.parent
        / "actions"
        / "governance-check"
        / "governance_check.py"
    )

    def test_action_script_byte_identical_to_package_module(self):
        assert self.ACTION_SCRIPT.exists(), "action 分发副本缺失"
        assert self.PACKAGE_MODULE.exists(), "包内权威正本缺失"
        assert self.ACTION_SCRIPT.read_bytes() == self.PACKAGE_MODULE.read_bytes(), (
            "governance 字节孪生漂移：actions/governance-check/governance_check.py 与 "
            "src/infra_core/governance.py 必须逐字节一致（第五步 M2 裁定收敛单源判定体，"
            "mirrors.toml 登记轨道）。改动判定逻辑必须双侧逐字节同步并经 PR 评审。"
        )

    def test_mirrors_manifest_declares_pair(self):
        from infra_core.packs.memory.hygiene import load_mirrors

        mirrors = load_mirrors(Path(__file__).resolve().parent.parent)
        pairs = {frozenset((m.path_a, m.path_b)) for m in mirrors}
        assert (
            frozenset(
                (
                    "actions/governance-check/governance_check.py",
                    "src/infra_core/governance.py",
                )
            )
            in pairs
        ), "mirrors.toml 必须登记 governance 字节孪生对（豁免轨道登记缺失）"

    def test_decision_table_equivalence_post_twin(self):
        """字节一致前提下的等价语义回归（11 决策表，行为面兜底）。

        字节锁保证实现单源；本测试保证两个入口（包内 check_governance vs
        action 脚本 CLI）在同输入下判定一致不退化（dry-run 双向行为面）。
        """
        for files, author, owner, patterns in TestActionScriptEquivalence.CASES:
            pkg = check_governance(
                changed_files=files,
                pr_author=author,
                owner_login=owner,
                protected_patterns=patterns or list(DEFAULT_PROTECTED_PATTERNS),
            )
            action = TestActionScriptEquivalence()._run_action_script(
                files, author, owner, patterns
            )
            assert action.returncode == (0 if pkg[0] else 1), (
                f"孪生判定不一致：files={files} author={author} pkg.allowed={pkg[0]} "
                f"action.exit={action.returncode} stderr={action.stderr}"
            )
