#!/usr/bin/env python3
"""wiki-refresh.sh 四分支路由直测（工单 gh-775 预案 A·T3，M3 待补②承接）。

补齐 GitHub 成功路径（test_mac_members_wiring.py TestWikiRefreshWiring 已覆盖）
之外真缺的四分支：

1. GitLab payload 分支：project.git_http_url → gitlabProject 精确匹配；
   以及 basename fallback 分支（跨 org 同名仓误路由风险——**特征化锁定，
   登记非认可**：fallback 用 basename 碰撞匹配 githubRepo，GitLab 侧
   org/team 不同而仓同名时会误路由到 GitHub 映射的本地路径，现网行为如此，
   语义修订归后续单，本锁只防无声漂移）；
2. 路由缺失错误分支：REPO_PATH 空 / 非目录 → exit 1 + 错误日志；
3. 非 main 跳过分支：branch != main → SKIP exit 0（路由面前置短路）；
4. unknown payload 分支：双参数皆空 → PAYLOAD_SOURCE=unknown。

平台硬要求（工单钉死）：新用例**禁 darwin skip 门**（禁 @_requires_darwin），
必须 Linux CI 可跑——路由面在 flock/droid 之前，无需 darwin 工具链。
沙盒 tmp config（REPO_CONFIG 指向临时 repositories.yml），不触宿主文件；
repositories.yml 路由表本体不入测（宿主面黑箱）。

wiki-refresh.sh:128 裸 flock 同型缺陷只登记不修（1.8⑦-a 候选，本刀不施工）；
脚本本体零 diff。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WIKI_SCRIPT = REPO_ROOT / "webhook-scripts" / "wiki-refresh.sh"


def _venv_site_packages() -> Path | None:
    """定位当前解释器的 site-packages（route_repo 的 python3 需可 import yaml）。

    wiki-refresh.sh 头部把 /usr/bin 前插进 PATH，沙盒 venv 前插不赢；但
    ``python3 -c`` 继承 PYTHONPATH——把本仓 .venv 的 site-packages 挂上后
    /usr/bin/python3 也能 import yaml（纯 Python 包，跨同版本解释器可用），
    零宿主文件触碰。venv 缺位时返回 None（此时依赖系统 python3 自带 yaml）。
    """
    import sysconfig

    purelib = Path(sysconfig.get_paths()["purelib"])
    if (purelib / "yaml").is_dir():
        return purelib
    # 后备：脚本头前插 /usr/bin 会遮蔽 venv python3，此时直接探测仓库 .venv
    # 的 site-packages（与 sys.executable 无关——uv venv 可能 symlink 到系统解释器）。
    guessed = (
        REPO_ROOT
        / ".venv"
        / f"lib/python{sys.version_info.major}.{sys.version_info.minor}"
        / "site-packages"
    )
    return guessed if (guessed / "yaml").is_dir() else None


def _write_repositories_yml(path: Path, repos: list[dict]) -> Path:
    """写沙盒 repositories.yml（YAML 文本直写，测试自身零 yaml 依赖）。"""
    lines = ["teams:", "  infra:", "    repos:"]
    for repo in repos:
        lines.append("      - repoKey: " + repo.get("repoKey", "key"))
        if "githubRepo" in repo:
            lines.append("        githubRepo: " + repo["githubRepo"])
        if "gitlabProject" in repo:
            lines.append("        gitlabProject: " + repo["gitlabProject"])
        lines.append("        repoPath: " + repo["repoPath"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _make_env(tmp_path: Path, repo_config: Path) -> dict:
    """沙盒环境：WEBHOOK_BASE/REPO_CONFIG 全指临时目录，PYTHONPATH 接 venv yaml。"""
    webhook_base = tmp_path / "webhook"
    (webhook_base / "logs").mkdir(parents=True, exist_ok=True)
    (webhook_base / "locks").mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["WEBHOOK_BASE"] = str(webhook_base)
    env["REPO_CONFIG"] = str(repo_config)
    # macOS bash 3.2 CJK ctype 规避口径（先例 test_mac_members_wiring._sandbox_env）
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    sp = _venv_site_packages()
    if sp is not None:
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{sp}{os.pathsep}{existing}" if existing else str(sp)
    return env


def _run_wiki_refresh(env: dict, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(WIKI_SCRIPT), *args],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        cwd=str(REPO_ROOT),
    )


def _combined_output(env: dict, result: subprocess.CompletedProcess) -> str:
    """stdout + stderr + 沙盒 wiki-refresh-*.log 汇总（日志经 tee 双写）。"""
    parts = [result.stdout, result.stderr]
    logs_dir = Path(env["WEBHOOK_BASE"]) / "logs"
    for p in sorted(logs_dir.glob("wiki-refresh-*.log")):
        parts.append(p.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def _locks_dir(env: dict) -> Path:
    return Path(env["WEBHOOK_BASE"]) / "locks"


GITLAB_URL = "https://gitlab.com/team/wiki-repo.git"


class TestWikiRefreshRoutingContract:
    """四分支路由直测（禁 darwin skip 门，Linux CI 可跑；沙盒 tmp config）。"""

    def test_gitlab_payload_routes_via_gitlab_project_exact_match(self, tmp_path):
        """分支①：GitLab payload（project.git_http_url）→ gitlabProject 精确匹配。

        路由成功后 flock 锁键取 basename(REPO_PATH)（gitlab 分支 REPO_KEY 派生）；
        repoPath 为普通目录（非 git 仓）→ git pull 失败前台短路 exit 1，恰好把
        断言面收敛在路由分支本身（不进后台派发腿，纯同步主进程断言）。
        """
        routed = tmp_path / "routed-wiki"
        routed.mkdir()
        config = _write_repositories_yml(
            tmp_path / "repositories.yml",
            [
                {
                    "repoKey": "wiki-key",
                    "gitlabProject": "team/wiki-repo",
                    "repoPath": str(routed),
                }
            ],
        )
        env = _make_env(tmp_path, config)

        result = _run_wiki_refresh(env, [GITLAB_URL, "", "refs/heads/main", "abc1234"])
        out = _combined_output(env, result)

        assert "PAYLOAD_SOURCE=gitlab" in out, f"应分类为 gitlab payload:\n{out}"
        assert f"Routed: {GITLAB_URL} -> {routed}" in out, f"gitlabProject 精确匹配应路由:\n{out}"
        # gitlab 分支 REPO_KEY = basename(repoPath)，锁文件名派生面
        assert (_locks_dir(env) / "wiki-routed-wiki.lock").exists(), (
            f"flock 锁键应取 basename(REPO_PATH):\n{out}"
        )
        # 前台短路（路由分支之后的 pull 面非本断言域，但确认未进后台派发腿）
        assert "ERROR: git pull origin main failed" in out
        assert result.returncode == 1

    def test_gitlab_basename_fallback_characterization(self, tmp_path):
        """分支①附属（特征化锁定，登记非认可）：gitlabProject 无匹配时按
        githubRepo 的 basename 碰撞 fallback 路由。

        已知风险：跨 org 同名仓（GitLab team/wiki-repo vs GitHub other-org/wiki-repo）
        会被误路由到 GitHub 映射的本地路径——现网行为如此，本锁只锁定现状防
        无声漂移，语义认可与修法归后续单（工单 1.8⑦ 候选裁量面）。
        """
        routed = tmp_path / "fallback-routed"
        routed.mkdir()
        # 注意：gitlabProject 是别的项目（非 payload 的 team/wiki-repo），
        # 精确匹配面全部落空 → 只剩 basename fallback 一条腿。
        config = _write_repositories_yml(
            tmp_path / "repositories.yml",
            [
                {
                    "repoKey": "gh-key",
                    "githubRepo": "other-org/wiki-repo",
                    "gitlabProject": "somewhere/else-project",
                    "repoPath": str(routed),
                }
            ],
        )
        env = _make_env(tmp_path, config)

        result = _run_wiki_refresh(env, [GITLAB_URL, "", "refs/heads/main", "abc1234"])
        out = _combined_output(env, result)

        assert f"Routed: {GITLAB_URL} -> {routed}" in out, (
            f"basename fallback 应路由到同名 githubRepo 的本地路径:\n{out}"
        )
        assert (_locks_dir(env) / "wiki-fallback-routed.lock").exists()

    def test_missing_route_errors_with_exit_1(self, tmp_path):
        """分支②：路由缺失（config 无匹配 → REPO_PATH 空；匹配但 repoPath 非
        目录）→ exit 1 + 「Cannot route payload」错误日志 + 修配指引行。"""
        existing_dir = tmp_path / "existing-dir"
        existing_dir.mkdir()
        config = _write_repositories_yml(
            tmp_path / "repositories.yml",
            [
                {
                    "repoKey": "other-key",
                    "githubRepo": "someone/no-match",
                    "gitlabProject": "nomatch/other",
                    "repoPath": str(existing_dir),
                },
                {
                    "repoKey": "dangling-key",
                    "gitlabProject": "dangling/repo",
                    "repoPath": str(tmp_path / "not-a-dir"),
                },
            ],
        )
        env = _make_env(tmp_path, config)

        # 风味一：无任何匹配（精确与 basename 都落空）→ REPO_PATH 空
        r1 = _run_wiki_refresh(env, [GITLAB_URL, "", "refs/heads/main", "abc1234"])
        out1 = _combined_output(env, r1)
        assert r1.returncode == 1, f"路由缺失必须 exit 1:\n{out1}"
        assert "ERROR: Cannot route payload to valid local path" in out1
        assert "Check repositories.yml githubRepo/gitlabProject mapping" in out1

        # 风味二：精确匹配命中但 repoPath 非目录 → 同错误分支
        r2 = _run_wiki_refresh(
            env, ["https://gitlab.com/dangling/repo.git", "", "refs/heads/main", "abc1234"]
        )
        out2 = _combined_output(env, r2)
        assert r2.returncode == 1, f"repoPath 非目录必须 exit 1:\n{out2}"
        assert "ERROR: Cannot route payload to valid local path" in out2

    def test_non_main_branch_skips_with_exit_0(self, tmp_path):
        """分支③：非 main 分支 → SKIP 日志 + exit 0（路由面前置短路，零锁写入）。"""
        config = _write_repositories_yml(tmp_path / "repositories.yml", [])
        env = _make_env(tmp_path, config)

        result = _run_wiki_refresh(env, [GITLAB_URL, "", "refs/heads/feature-x", "abc1234"])
        out = _combined_output(env, result)

        assert result.returncode == 0, f"非 main 分支必须 exit 0:\n{out}"
        assert "SKIP: branch=feature-x is not main" in out
        # 短路发生在路由之前：不建 wiki 锁、不写 Routed 行
        assert not list(_locks_dir(env).glob("wiki-*.lock")), "跳过路径不得创建路由锁"
        assert "Routed:" not in out

    def test_unknown_payload_source_classified_and_errors(self, tmp_path):
        """分支④：双参数皆空（$1/$2 都空）→ PAYLOAD_SOURCE=unknown，main 分支
        继续走到路由 → 无源可路由 → 错误分支 exit 1（错误行带 source=unknown）。"""
        config = _write_repositories_yml(
            tmp_path / "repositories.yml",
            [{"repoKey": "k", "githubRepo": "o/r", "repoPath": str(tmp_path)}],
        )
        env = _make_env(tmp_path, config)

        result = _run_wiki_refresh(env, ["", "", "refs/heads/main", "abc1234"])
        out = _combined_output(env, result)

        assert "PAYLOAD_SOURCE=unknown" in out, f"双空参数应分类 unknown:\n{out}"
        assert result.returncode == 1, f"unknown 源不可路由必须 exit 1:\n{out}"
        assert "ERROR: Cannot route payload to valid local path (source=unknown" in out
