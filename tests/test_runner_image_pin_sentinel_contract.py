"""runner-image-pin-sentinel.yml 契约测试（D5 指纹比对件）。

锁定 .github/workflows/runner-image-pin-sentinel.yml 的形状契约（D5 处置包
第三节：钉版后新鲜度靠异步指纹比对保证）：
- 触发器：schedule 每 6h + workflow_dispatch（手动补跑口，schedule 静默丢
  弃先例的补洞形态，board-sync-tick 同款）
- 单一真源：钉版指纹只读 repo variable ARC_RUNNER_PINNED_DIGEST（机读面），
  缺失/格式漂移 fail loud（红面进统一异常承接件）
- registry 面：CCR 解析 :latest manifest digest（registry v2 API 直连，
  token 流程降级面），取 Docker-Content-Digest；config blob digest 不是
  比对对象（8c882e43… 事故面勿采信）
- 比对语义：一致静默绿（零写面）；不一致去重开/更新《镜像新版待验》卡
  （同 registry 指纹一张未消卡，标题内嵌指纹全文；同指纹重跑追加 run
  台账不重复开卡），卡内附两指纹全文
- 漂移面绿腿：卡已立/更＝承接完成，比对结论红腿只留给比对件自身故障
  （variable 缺失 / registry API 失败）——失败承接走统一异常承接件
  （第 6 源），不另设看护 workflow
- 凭证面：CCR 只读凭证 secrets.CCR_READER_TOKEN（本件唯一新增凭证）；
  GITHUB_TOKEN 恒只读；卡写面 DISPATCH_TOKEN（承接件同款）；零明文密钥
- 滚出门：vars.PIN_SENTINEL_ENABLED 总闸默认关（fail-closed 安全默认）
- pve 自建 runner 执行（比对件不依赖被监控对象之外的 hosted 面）；零
  actions/checkout；timeout 上界；显式权限（顶层只读基线＋job 级 issues:write）

风格对齐 tests/test_release_announce_contract.py（#642 同款退役锁转换）。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.workflow_contract_helpers import get_triggers, load_workflow

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "runner-image-pin-sentinel.yml"
WORKFLOW_NAME = "Runner Image Pin Sentinel"
CATCHER_WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "exception-catcher.yml"
CATCHER_SCRIPT_PATH = REPO_ROOT / "scripts" / "exception_catcher.py"


def _get_jobs(wf: dict[str, Any]) -> dict[str, Any]:
    jobs = wf.get("jobs", {})
    assert isinstance(jobs, dict) and jobs, "workflow must define non-empty jobs mapping"
    return jobs


def _job_steps(wf: dict[str, Any]) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    for job in _get_jobs(wf).values():
        steps.extend(step for step in job.get("steps") or [])
    return steps


def _all_run_scripts(wf: dict[str, Any]) -> str:
    return "\n".join(str(step["run"]) for step in _job_steps(wf) if "run" in step)


def _executable_scripts(wf: dict[str, Any]) -> str:
    """Run scripts with heredoc card bodies stripped（卡文是落卡内容、非执行面，
    canary 仪式文字里合法提及集群侧命令；守卫只约束执行面）。
    heredoc 终止符是块标量剥离公共缩进后的行首 ``EOF``；落入卡文的原文行
    保留原始缩进，不会匹配行首锚——先定位 ``cat … <<EOF`` 起始行，再从下一
    行扫到行首 ``EOF`` 终止行，两段之间整段剔除。"""
    lines: list[str] = []
    for step in _job_steps(wf):
        if "run" not in step:
            continue
        script_lines = str(step["run"]).splitlines()
        skipping = False
        for ln in script_lines:
            if not skipping and "<<EOF" in ln:
                lines.append(ln)  # 保留 heredoc 起始行本身
                skipping = True
                continue
            if skipping:
                if ln.rstrip() == "EOF":
                    skipping = False
                continue  # heredoc 体整段剔除（含终止行）
            lines.append(ln)
    return "\n".join(lines)


def _step_by_name(wf: dict[str, Any], prefix: str) -> dict[str, Any]:
    matches = [step for step in _job_steps(wf) if (step.get("name") or "").startswith(prefix)]
    assert len(matches) == 1, f"expected exactly one step named {prefix!r}*, got {len(matches)}"
    return matches[0]


def _all_step_env_blocks(wf: dict[str, Any]) -> dict[str, str]:
    merged: dict[str, str] = {}
    for key, value in (wf.get("env") or {}).items():
        merged[key] = str(value)
    for job in _get_jobs(wf).values():
        for key, value in (job.get("env") or {}).items():
            merged[key] = str(value)
        for step in job.get("steps") or []:
            for key, value in (step.get("env") or {}).items():
                merged[key] = str(value)
    return merged


@pytest.fixture(scope="module")
def workflow() -> dict[str, Any]:
    return load_workflow(WORKFLOW_PATH)


@pytest.fixture(scope="module")
def scripts(workflow: dict[str, Any]) -> str:
    return _all_run_scripts(workflow)


class TestTriggers:
    """每 6h 定时 + 手动补跑口双触发器契约。"""

    def test_schedule_is_every_six_hours_offpeak(self, workflow: dict[str, Any]) -> None:
        """schedule 腿为每 6h 一轮（D5 处置包口径），且分针避开 :00/:30 高峰位。"""
        triggers = get_triggers(workflow)
        assert "schedule" in triggers, "必须含 schedule 触发器"
        crons = [s["cron"] for s in triggers["schedule"]]
        assert "6,23,40,57 */6 * * *" in crons, f"cron 应为 6,23,40,57 */6 * * *，实际 {crons}"

    def test_workflow_dispatch_present(self, workflow: dict[str, Any]) -> None:
        """workflow_dispatch 手动补跑口在（schedule 静默丢弃面的补洞形态）。"""
        triggers = get_triggers(workflow)
        assert "workflow_dispatch" in triggers


class TestGate:
    """滚出治理：总闸默认关，fail-closed 安全默认。"""

    def test_kill_switch_gates_job(self, workflow: dict[str, Any]) -> None:
        """唯一 job 挂 PIN_SENTINEL_ENABLED 总闸（未设/空 ≠ enabled → skip）。"""
        jobs = _get_jobs(workflow)
        assert len(jobs) == 1, "比对件保持单 job 轻量形态"
        (job,) = jobs.values()
        cond = str(job.get("if") or "")
        assert "vars.PIN_SENTINEL_ENABLED" in cond
        assert "== 'enabled'" in cond


class TestSingleSourceOfTruth:
    """钉版指纹单一真源＝repo variable（机读面）。"""

    def test_pinned_digest_from_repo_variable(self, workflow: dict[str, Any]) -> None:
        """读面只走 vars.ARC_RUNNER_PINNED_DIGEST（机读单一真源）。"""
        assert "vars.ARC_RUNNER_PINNED_DIGEST" in str(_all_step_env_blocks(workflow))

    def test_no_file_or_cluster_side_pin_source(self, workflow: dict[str, Any]) -> None:
        """比对件零集群侧依赖：执行面不出现 node11/声明文件路径/kubectl/ssh
        （钉版真源只在 variable，集群面通过 variable 间接对齐；heredoc 卡文
        内的 canary 仪式文字属落卡内容，不在守卫面）。"""
        exec_scripts = _executable_scripts(workflow)
        for needle in ("04-ars", "values-infraro", "ssh ", "kubectl"):
            assert needle not in exec_scripts, f"比对件执行面不应出现集群侧触点：{needle}"

    def test_missing_variable_fails_loud(self, scripts: str) -> None:
        """variable 缺席/缺 sha256: 前缀 → exit 1 变红（进统一异常承接件）。"""
        read_step = _all_run_scripts(load_workflow(WORKFLOW_PATH))
        assert "::error::" in read_step
        assert "exit 1" in read_step


class TestRegistryResolution:
    """registry :latest manifest digest 解析契约。"""

    def test_ccr_registry_and_repo_wired(self, workflow: dict[str, Any]) -> None:
        """CCR 域名/repo 走 env 注入（无硬编码扩散面）。"""
        env = _all_step_env_blocks(workflow)
        assert env.get("CCR_REGISTRY") == "ccr.ccs.tencentyun.com"
        assert env.get("CCR_REPO") == "k8s-runner/my-runner"

    def test_reader_token_from_secret(self, workflow: dict[str, Any]) -> None:
        """CCR 只读凭证走 secrets.CCR_READER_TOKEN（唯一新增凭证）。"""
        assert "secrets.CCR_READER_TOKEN" in str(_all_step_env_blocks(workflow))

    def test_manifest_digest_via_docker_content_digest_header(self, scripts: str) -> None:
        """比对对象＝Docker-Content-Digest（manifest digest，pod imageID 同
        语义）；manifest v2/oci 双形态 Accept 头齐备。"""
        resolve_step = _step_by_name(load_workflow(WORKFLOW_PATH), "Resolve registry")
        script = str(resolve_step.get("run") or "")
        assert "Docker-Content-Digest" in script
        assert "application/vnd.docker.distribution.manifest.v2+json" in script
        assert "application/vnd.oci.image.manifest.v1+json" in script

    def test_config_blob_digest_not_the_comparison_object(self, scripts: str) -> None:
        """解析步锚定 config blob 非比对对象的注释口径（8c882e43… 事故面）。"""
        script = str(_step_by_name(load_workflow(WORKFLOW_PATH), "Resolve registry").get("run"))
        assert "config blob" in script

    def test_api_failure_fails_loud(self, scripts: str) -> None:
        """registry API 失败（网络不可达/形态漂移/双通道解析失败）→ exit 1 红面。"""
        script = str(_step_by_name(load_workflow(WORKFLOW_PATH), "Resolve registry").get("run"))
        assert script.count("exit 1") >= 3
        assert "::error::" in script


class TestCompareSemantics:
    """比对语义：一致静默绿；漂移去重卡。"""

    def test_match_is_silent_green(self, scripts: str) -> None:
        """一致面零写面（无 gh issue 触点）→ exit 0 静默绿。"""
        script = str(_step_by_name(load_workflow(WORKFLOW_PATH), "Compare digests").get("run"))
        match_block = script.split("fi", 1)[0]
        assert "gh issue" not in match_block, "一致面不得触碰卡写面（静默绿口径）"

    def test_drift_card_title_carries_registry_digest(self, scripts: str) -> None:
        """漂移卡标题内嵌 registry 指纹全文（去重键＋两指纹全文落卡面）。"""
        script = str(_step_by_name(load_workflow(WORKFLOW_PATH), "Compare digests").get("run"))
        assert CARD_TITLE_PREFIX in script or "镜像新版待验" in script
        assert "PINNED_DIGEST" in script
        assert "LATEST" in script

    def test_drift_dedup_on_open_card_title(self, scripts: str) -> None:
        """同指纹一张未消卡：open 卡标题谓词去重，命中追加台账不重复开卡。"""
        script = str(_step_by_name(load_workflow(WORKFLOW_PATH), "Compare digests").get("run"))
        assert "gh issue list" in script
        assert "select(.title == env.TITLE)" in script
        assert "gh issue comment" in script
        assert "gh issue create" in script

    def test_card_body_carries_canary_ritual(self, scripts: str) -> None:
        """卡内附 canary 仪式（拉→验一单→改钉/钉版不动回写失败证据）。"""
        script = str(_step_by_name(load_workflow(WORKFLOW_PATH), "Compare digests").get("run"))
        assert "canary" in script

    def test_drift_step_stays_green(self, scripts: str) -> None:
        """漂移面 exit 0：卡已立/更＝承接完成；红面只留给比对件自身故障。"""
        script = str(_step_by_name(load_workflow(WORKFLOW_PATH), "Compare digests").get("run"))
        assert "exit 0" in script


class TestExceptionLayerIntegration:
    """失败承接：不另设看护，统一异常承接件既有点位接入。"""

    def test_catcher_watches_sentinel_as_sixth_source(self) -> None:
        """承接件 workflow_run 触发面含第 6 源（比对件 workflow 名）。"""
        wf = load_workflow(CATCHER_WORKFLOW_PATH)
        wr = get_triggers(wf)["workflow_run"]
        assert WORKFLOW_NAME in wr["workflows"]

    def test_catcher_schedule_sweep_scans_sentinel(self) -> None:
        """承接件 schedule 对账循环含第 6 源（丢弃/持续红盲区面兜住）。"""
        blob = load_workflow(CATCHER_WORKFLOW_PATH)
        catch_job = blob["jobs"]["catch"]
        collect = next(s for s in catch_job["steps"] if "Collect events" in (s.get("name") or ""))
        assert WORKFLOW_NAME in str(collect.get("run"))

    def test_catcher_module_monitored_set_contains_sentinel(self) -> None:
        """判定单源 MONITORED_WORKFLOW_NAMES 含第 6 源（脚本与 workflow 同表）。"""
        text = CATCHER_SCRIPT_PATH.read_text(encoding="utf-8")
        assert WORKFLOW_NAME in text

    def test_no_guard_workflow_created(self) -> None:
        """不新增看护：仓内无 sentinel-watch/guard 类第二件（比对件失败承接
        单一在承接件）。"""
        workflows_dir = REPO_ROOT / ".github" / "workflows"
        names = [p.name for p in workflows_dir.glob("*.yml")]
        offenders = [
            n for n in names if n.startswith("runner-image-pin") and n != WORKFLOW_PATH.name
        ]
        assert not offenders, f"出现疑似第二看护件：{offenders}"


class TestCredentialsAndHygiene:
    """凭证与卫生契约。"""

    def test_github_token_read_only_and_card_write_via_dispatch_token(
        self, workflow: dict[str, Any]
    ) -> None:
        """GITHUB_TOKEN 恒只读；卡写面 DISPATCH_TOKEN（承接件写面单源惯例）。"""
        env = str(_all_step_env_blocks(workflow))
        assert "${{ secrets.GITHUB_TOKEN }}" in env
        assert "${{ secrets.DISPATCH_TOKEN }}" in env

    def test_no_plaintext_secret_values(self, workflow: dict[str, Any]) -> None:
        """零明文密钥/本地路径（公开面卫生＋boundary 守卫面）。"""
        text = WORKFLOW_PATH.read_text(encoding="utf-8")
        assert "/Users/" not in text and "/root/" not in text
        assert "github_pat_" not in text and "gho_" not in text

    def test_no_checkout_step(self, workflow: dict[str, Any]) -> None:
        """零 checkout（对账件轻量形态，board-sync/承接件同款）。"""
        for step in _job_steps(workflow):
            assert "actions/checkout" not in str(step.get("uses") or "")

    def test_timeout_bounded_and_pve_runner(self, workflow: dict[str, Any]) -> None:
        """timeout 上界 + pve 自建 runner（自建面自查面，不占 hosted）。"""
        (job,) = _get_jobs(workflow).values()
        assert job.get("runs-on") == ["pve-linux"]
        assert isinstance(job.get("timeout-minutes"), int) and job["timeout-minutes"] <= 15


CARD_TITLE_PREFIX = "镜像新版待验"
