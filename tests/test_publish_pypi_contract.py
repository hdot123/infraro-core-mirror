"""publish-pypi.yml 发布面契约测试（刀9 M-REL T1，十锁特征化）

背景：publish-pypi.yml 是 PyPI 分发唯一通道（Trusted Publishing / OIDC
零密钥）。pypa action 路线已因 ARC docker.sock 挂载错位废弃（v0.31.0 起
dist 必丢），现行形态＝runner venv 内 OIDC 换票 + twine 直传（方案 B，
P8-M15 全文件 argv 零 token 收口）。本契约把该形态的十个关键面锁死，
防后续编辑回退到 Docker action / secrets 引用 / argv 传 token 等已判死
路线。

结构口径沿 tests/test_pypi_dist_name_contract.py 先例：yaml.safe_load 语义
解析，探针只作用于剥整行注释后的 run 代码与结构化字段，workflow 原文
注释（:10/:124 等 secrets 字样注释）天然不参与扫描。
"""

import re
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
WF_REL = ".github/workflows/publish-pypi.yml"

SECRETS_RE = re.compile(r"\$\{\{\s*secrets\.|secrets\.[A-Z]")


def _load_workflow() -> dict:
    return yaml.safe_load((REPO_ROOT / WF_REL).read_text(encoding="utf-8"))


def _strip_comment_lines(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not ln.strip().startswith("#"))


def _step_run_codes(wf: dict) -> list[str]:
    """返回各 step 剥整行注释后的 run 代码（先例：剥注释后扫描）。"""
    codes: list[str] = []
    for job in wf.get("jobs", {}).values():
        for step in job.get("steps", []):
            run = step.get("run")
            if isinstance(run, str):
                codes.append(_strip_comment_lines(run))
    return codes


def _publish_job(wf: dict) -> dict:
    jobs = wf.get("jobs", {})
    assert "publish" in jobs, "publish job must exist"
    return jobs["publish"]


class TestTriggerSurface:
    """锁①：触发面＝tag push v* ＋ workflow_dispatch 手动口。"""

    def test_trigger_is_tags_vstar_and_workflow_dispatch(self):
        on = _load_workflow().get("on") or _load_workflow().get(True, {})
        # yaml 1.1 会把裸 on 解析为布尔 True，两种键都兜住
        assert "push" in on, f"must trigger on push; got on={on}"
        tags = on["push"].get("tags")
        assert "'v*'" in tags or "v*" in tags, f"push trigger must filter tags v*; got {tags}"
        assert "workflow_dispatch" in on, (
            f"manual verification trigger workflow_dispatch must exist; got on={on}"
        )


class TestZeroSecrets:
    """锁②：剥整行注释后全文件零 secrets 引用（零密钥铁律）。"""

    def test_no_secrets_references_after_comment_strip(self):
        raw = (REPO_ROOT / WF_REL).read_text(encoding="utf-8")
        stripped = _strip_comment_lines(raw)
        hits = SECRETS_RE.findall(stripped)
        assert not hits, (
            f"{WF_REL} 引用了 secrets（{hits}）——本文件铁律为零密钥"
            "（OIDC Trusted Publishing），注释中的 secrets 字样不豁免代码引用"
        )


class TestUvBuildShape:
    """锁③：uv build 步形状＝宿主缺失即 exit 1 ＋ env -u UV_CACHE_DIR uv build。"""

    def test_build_step_command_shape(self):
        wf = _load_workflow()
        build_codes = [c for c in _step_run_codes(wf) if "uv build" in c]
        assert build_codes, "uv build step must exist"
        code = build_codes[0]
        assert "command -v uv" in code, "build step must probe host uv (host-first contract)"
        assert "exit 1" in code, "build step must fail fast when host uv is missing"
        assert "env -u UV_CACHE_DIR uv build" in code, (
            "build must run 'env -u UV_CACHE_DIR uv build' (UV_CACHE_DIR empty-string guard)"
        )


class TestOidcFailFast:
    """锁④：OIDC 换票与 mint-token 双腿 fail-fast（::error:: 形态）。"""

    def test_oidc_exchange_and_mint_token_fail_fast(self):
        wf = _load_workflow()
        codes = _step_run_codes(wf)
        joined = "\n".join(codes)
        assert '|| { echo "::error::OIDC' in joined, (
            'OIDC 换票腿必须 fail-fast（|| { echo "::error::OIDC ..."; exit 1; }）'
        )
        assert '|| { echo "::error::PyPI mint-token' in joined, (
            'mint-token 腿必须 fail-fast（|| { echo "::error::PyPI mint-token ..."; exit 1; }）'
        )


class TestTokenShape:
    """锁⑤：token 形状＝add-mask 在场＋TWINE 环境变量形＋twine 行无 argv 密码。"""

    def test_add_mask_present(self):
        wf = _load_workflow()
        joined = "\n".join(_step_run_codes(wf))
        assert "::add-mask::" in joined, "mint 出的 API token 必须 ::add-mask::（日志面防护）"

    def test_twine_password_via_environment(self):
        wf = _load_workflow()
        joined = "\n".join(_step_run_codes(wf))
        assert 'export TWINE_PASSWORD="${API_TOKEN}"' in joined, (
            "twine 凭证必须经 TWINE_PASSWORD 环境变量传入（P8-M15 argv 零 token）"
        )
        assert "export TWINE_USERNAME=__token__" in joined

    def test_twine_upload_line_has_no_password_argv(self):
        """剥注释后 twine upload 行禁 -p/--password 传值（argv 禁令锁）。"""
        wf = _load_workflow()
        for code in _step_run_codes(wf):
            for line in code.splitlines():
                if "twine upload" in line:
                    assert not re.search(r"\s(-p|--password)(\s|$|=)", line), (
                        f"twine upload 行不得携带 argv 密码形态（-p/--password）：{line!r}"
                    )
        # 且 twine upload 必须在场（锁⑨ 的正断言在此互证）
        assert any("twine upload" in c for c in _step_run_codes(wf)), (
            "twine upload 必须在场（方案 B 直传形态）"
        )


class TestTwinePin:
    """锁⑥：twine==7.0.0 文件内单一事实源。"""

    def test_twine_pin_single_source_of_truth(self):
        raw = (REPO_ROOT / WF_REL).read_text(encoding="utf-8")
        stripped = _strip_comment_lines(raw)
        hits = re.findall(r"twine==[0-9][^\s\"']*", stripped)
        assert hits == ["twine==7.0.0"], (
            f"twine 版本 pin 必须唯一且为 7.0.0（单一事实源）；got {hits}"
        )


class TestWorkspaceDetox:
    """锁⑦：workspace 排毒步＋构建前 rm -rf dist 在案。"""

    def test_workspace_guard_and_dist_cleanup(self):
        wf = _load_workflow()
        job = _publish_job(wf)
        detox_steps = [
            s
            for s in job["steps"]
            if "detox" in str(s.get("name", "")).lower()
            or "guard" in str(s.get("name", "")).lower()
        ]
        assert detox_steps, "workspace guard (sparse residue detox) step must exist"
        code = detox_steps[0].get("run", "")
        assert "rm -rf dist" in code, "detox step must 'rm -rf dist' before build"


class TestFailureDiagnostics:
    """锁⑧：失败诊断 artifact＝retention-days 14 ＋ if: failure()。"""

    def test_failure_artifact_retention_and_condition(self):
        wf = _load_workflow()
        job = _publish_job(wf)
        artifact_steps = [s for s in job["steps"] if "upload-artifact" in str(s.get("uses", ""))]
        assert artifact_steps, "failure diagnostics upload-artifact step must exist"
        step = artifact_steps[0]
        assert step.get("if") == "failure()", (
            f"诊断 artifact 必须挂 if: failure(); got {step.get('if')!r}"
        )
        assert step.get("with", {}).get("retention-days") == 14, (
            f"诊断 artifact retention-days 必须为 14; got {step.get('with')}"
        )


class TestNoRegressionShapes:
    """锁⑨：回退形态禁——pypa action/attestations/docker 发布 action 均禁。"""

    def test_no_pypa_gh_action_publish(self):
        wf = _load_workflow()
        for job in wf.get("jobs", {}).values():
            for step in job.get("steps", []):
                uses = str(step.get("uses", ""))
                assert "pypa/gh-action-pypi-publish" not in uses, (
                    f"pypa action 发布路线已废弃（ARC docker 挂载错位）；got {uses}"
                )

    def test_no_attestations_key(self):
        wf = _load_workflow()
        for job in wf.get("jobs", {}).values():
            for step in job.get("steps", []):
                assert "attestations" not in step, (
                    f"attestations 键已显式关闭（OIDC claims 链路未修复前不回开）：{step}"
                )
        assert "attestations:" not in _strip_comment_lines(
            (REPO_ROOT / WF_REL).read_text(encoding="utf-8")
        ), "剥注释后全文件不得出现 attestations: 键"

    def test_no_docker_publish_action(self):
        wf = _load_workflow()
        for job in wf.get("jobs", {}).values():
            for step in job.get("steps", []):
                uses = str(step.get("uses", ""))
                assert not re.search(r"docker/[a-z-]*publish|build-push-action", uses), (
                    f"docker 发布 action 形态禁用；got {uses}"
                )

    def test_twine_upload_present(self):
        wf = _load_workflow()
        assert any("twine upload" in c for c in _step_run_codes(wf)), (
            "twine upload 必须在场（方案 B 直传本体）"
        )


class TestPublishPermissions:
    """锁⑩：publish job permissions 形状特征化（S4 裁定保留后）。"""

    def test_publish_job_permissions_shape(self):
        wf = _load_workflow()
        perms = _publish_job(wf)["permissions"]
        assert perms == {"contents": "read", "id-token": "write", "actions": "write"}, (
            f"publish job permissions 必须特征化为三键形状; got {perms}"
        )
