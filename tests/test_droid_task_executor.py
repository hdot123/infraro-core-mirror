"""Droid Task Executor 契约测试（R1 mission — VAL-EX-001 ~ VAL-EX-007）。

覆盖 unified-executor feature 的全部验证断言：
- VAL-EX-001: droid-task.yml 触发类型/runs-on/timeout
- VAL-EX-002: 二级并发护栏（workflow 级 team 组 + job 级 task 组，cancel-in-progress: false）
- VAL-EX-003: composite setup-byom-go-github 存在且 BYOM-only（factory_credits 零依赖）
- VAL-EX-004: prompt 模板移植完整（error-gateway Issue-first + linear-gateway Fixes REF）
- VAL-EX-005: if:failure() 兜底建 Issue
- VAL-EX-006: dry-run 闭环（由 gh workflow run 验证，本文件锁定结构前提）
- VAL-EX-007: 回归绿（本测试文件本身是回归基线的一部分）
- VAL-FD-001（刀0.6）: github-frontdoor kind 执行面契约（TestFrontdoorKindSurface，
  TDD 红先行，实现 = droid-frontdoor.yml + Build prompt 第三分支 + 帽安装步）
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"
COMPOSITE_DIR = REPO_ROOT / ".github" / "actions" / "setup-byom-go-github"
COMPOSITE = COMPOSITE_DIR / "action.yml"


def _load(path: Path) -> dict:
    """Load YAML, handling the on: → True pitfall."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path.name} must parse to a mapping"
    return data


def _triggers(data: dict) -> dict:
    """YAML 1.1 parses bare 'on' as boolean True."""
    return data.get("on") or data.get(True) or {}


def _steps_by_name(steps: list[dict]) -> dict[str, dict]:
    """Index steps by name for easy lookup."""
    return {s.get("name", ""): s for s in steps}


# ── VAL-EX-001: 触发类型/runs-on/timeout ──────────────────────────────


class TestTriggerAndRunSurface:
    """VAL-EX-001: droid-task.yml 触发与运行面正确。"""

    def test_trigger_is_repository_dispatch_droid_task(self):
        """on: repository_dispatch: types: [droid-task]"""
        triggers = _triggers(_load(WORKFLOW))
        assert "repository_dispatch" in triggers, (
            "droid-task.yml must trigger on repository_dispatch"
        )
        rd = triggers["repository_dispatch"]
        assert rd is not None
        types = rd.get("types", [])
        assert "droid-task" in types, (
            f"repository_dispatch types must include 'droid-task', got {types}"
        )

    def test_runs_on_self_hosted_pve_linux(self):
        """runs-on: [pve-linux]（2026-09-25 所有者裁定：私有仓一律自建）"""
        data = _load(WORKFLOW)
        job = data["jobs"]["execute"]
        assert job["runs-on"] == ["pve-linux"], (
            f"runs-on must be the private self-hosted pool, got {job['runs-on']}"
        )

    def test_timeout_minutes_60(self):
        """timeout-minutes: 60"""
        data = _load(WORKFLOW)
        job = data["jobs"]["execute"]
        assert job["timeout-minutes"] == 60, (
            f"timeout-minutes must be 60, got {job['timeout-minutes']}"
        )


# ── VAL-EX-002: 并发护栏 ──────────────────────────────────────────────


class TestConcurrencyGuard:
    """VAL-EX-002: 二级并发护栏在位（R1 设计 §3.2：team 组 + task 组）。"""

    def test_workflow_concurrency_group_uses_team_key(self):
        """workflow 级 concurrency.group: droid-team-{team_key}（准入闸）"""
        data = _load(WORKFLOW)
        conc = data.get("concurrency")
        assert conc is not None, "droid-task.yml must have top-level concurrency"
        group = conc.get("group", "")
        assert "droid-team-" in group, (
            f"workflow concurrency group must contain 'droid-team-', got: {group}"
        )
        assert "team_key" in group, (
            f"workflow concurrency group must reference team_key, got: {group}"
        )

    def test_workflow_concurrency_team_group_has_fallback_chain(self):
        """team 组表达式含内联回退链（task_id → kind → default）。

        P8-H1：team_key 恒空的 github-frontdoor 前门单原先全部落 kind 组——
        同组 1 running + 1 pending，更早的 pending run 被静默 drop（Outbox
        重发兜底是已退役部件的说法，无任何重投）。回退链头插 task_id（前门
        单天然单飞粒度 gh-<issue>-<comment>，同评论重投串行不丢弃、不同评论
        互不挤占），老 kind 场景维持 kind → default 链。
        """
        data = _load(WORKFLOW)
        group = data["concurrency"]["group"]
        assert "github.event.client_payload.kind" in group, (
            f"team group must keep the kind fallback, got: {group}"
        )
        assert "'default'" in group, f"team group must have final 'default' fallback, got: {group}"
        task_id_pos = group.find("client_payload.task_id")
        kind_pos = group.find("client_payload.kind")
        assert task_id_pos != -1 and task_id_pos < kind_pos, (
            f"team group fallback chain must lead with task_id before kind "
            f"(P8-H1 drop-elimination), got: {group}"
        )

    def test_job_concurrency_group_uses_task_id(self):
        """job 级 concurrency.group: droid-task-{task_id}（单飞语义下沉到 execute job）"""
        data = _load(WORKFLOW)
        job = data["jobs"]["execute"]
        conc = job.get("concurrency")
        assert conc is not None, "execute job must have job-level concurrency (task 单飞)"
        group = conc.get("group", "")
        assert "droid-task-" in group, (
            f"job concurrency group must contain 'droid-task-', got: {group}"
        )
        assert "task_id" in group, f"job concurrency group must reference task_id, got: {group}"

    def test_cancel_in_progress_is_false(self):
        """cancel-in-progress: false（workflow 级与 job 级均不取消正在运行的同组任务）"""
        data = _load(WORKFLOW)
        conc = data["concurrency"]
        assert conc.get("cancel-in-progress") is False, (
            f"workflow cancel-in-progress must be false, got: {conc.get('cancel-in-progress')}"
        )
        job_conc = data["jobs"]["execute"]["concurrency"]
        assert job_conc.get("cancel-in-progress") is False, (
            f"job cancel-in-progress must be false, got: {job_conc.get('cancel-in-progress')}"
        )


# ── P8-H1: 吞单兜底（并发组区分键）+ P8-M2: dispatch 铸造口前门校验 ──────────


class TestP8H1CastStampCastChannelGate:
    """P8-H1/M2：执行器铸造口契约。

    H1（吞单兜底）：并发组带 task_id 区分键，前门单（team_key 恒空）按评论
    单飞不再互相挤占 drop；文件头 48-52 的 Outbox 兜底说法同步更正（退役
    部件表述删除，如实描述 drop 语义）。

    M2（铸造口收窄）：repository_dispatch 铸造通道加前门校验——payload 必带
    cast-stamp（HMAC-SHA256(key=DISPATCH_STAMP_KEY 值, msg=规范化 payload)），
    绕过前门直铸的 github-frontdoor 单在 Validate 步 fail-closed 拒收。
    身份链强度不再等于「最弱的一把可派发 token」（stamp 密钥只有验签密钥
    持有者可算出，与派发权分离绑定）。

    A2 密钥分离（2026-11-12，件3）：stamp 密钥自 DISPATCH_TOKEN 分离为独立
    secret DISPATCH_STAMP_KEY——传输凭证退回纯传输面，持 dispatch token 者
    不再能自算 stamp 直派（钥匙与锁分离）。分离是 A2 的核心断言面：
    P_CAST_KEY 绑定新密钥、DISPATCH_TOKEN 不再出现在任何 HMAC 密钥路径。
    """

    STAMP_ENV = "P_CAST_STAMP"

    def _validate_run(self) -> str:
        data = _load(WORKFLOW)
        return _steps_by_name(data["jobs"]["execute"]["steps"])["Validate payload"]["run"]

    def test_validate_requires_cast_stamp(self):
        """Validate 步要求 payload 带 cast-stamp（铸造口校验在位）"""
        run = self._validate_run()
        assert self.STAMP_ENV in run, (
            f"Validate payload must verify the cast stamp ({self.STAMP_ENV}) — "
            "P8-M2 cast-channel gate"
        )
        assert "hmac" in run.lower(), "cast-stamp 校验必须 HMAC（防伪造/防重放错单）"

    def test_validate_stamp_verification_fail_closed(self):
        """stamp 缺失或不匹配 → exit 1（绕前门直铸被拒，fail-closed）"""
        run = self._validate_run()
        assert "::error::" in run, "stamp 校验失败必须 ::error 留痕"
        assert "exit 1" in run, "stamp 校验失败必须 fail-closed（exit 1）"

    def test_stamp_key_is_stamp_key_not_payload_value(self):
        """stamp 密钥=DISPATCH_STAMP_KEY（A2 验签密钥），不得用 payload 自身字段当密钥"""
        run = self._validate_run()
        assert "DISPATCH_STAMP_KEY" in run, "stamp 密钥必须是 DISPATCH_STAMP_KEY（A2 分离密钥）"
        steps = _steps_by_name(_load(WORKFLOW)["jobs"]["execute"]["steps"])
        env = steps["Validate payload"].get("env", {})
        key_env = env.get("P_CAST_KEY", "")
        assert "secrets.DISPATCH_STAMP_KEY" in key_env, (
            f"P_CAST_KEY must inject secrets.DISPATCH_STAMP_KEY, got: {key_env!r}"
        )
        stamp_env = env.get(self.STAMP_ENV, "")
        assert "client_payload" in stamp_env, (
            f"{self.STAMP_ENV} must read the stamp from the payload, got: {stamp_env!r}"
        )
        assert "secrets." not in stamp_env, "stamp 值不得消费 secrets（密钥面只在 P_CAST_KEY）"

    def test_stamp_key_secret_exists_in_repo(self):
        """A2 新 secret DISPATCH_STAMP_KEY 已上线（gh secret list 存在性核对，永不取值）"""
        import subprocess

        proc = subprocess.run(
            ["gh", "secret", "list", "-R", "hdot123/infraro-core", "--json", "name"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if proc.returncode != 0:
            pytest.skip("gh secret list unavailable outside repo auth context")
        names = {s["name"] for s in json.loads(proc.stdout or "[]")}
        assert "DISPATCH_STAMP_KEY" in names, (
            "DISPATCH_STAMP_KEY secret must exist (A2 密钥分离面) — create via "
            "`gh secret set DISPATCH_STAMP_KEY` before merging"
        )

    def test_validate_step_hmac_face_free_of_dispatch_token(self):
        """A2 分离红线：Validate 步内 DISPATCH_TOKEN 不再出现在任何 HMAC 密钥路径。

        该步的传输面零 DISPATCH_TOKEN 消费（checkout/gh 写面在其他步骤）——
        因此本步出现 DISPATCH_TOKEN 字面即验签密钥面残留（分离不彻底）。
        """
        run = self._validate_run()
        assert "DISPATCH_TOKEN" not in run, (
            "Validate payload step must not reference DISPATCH_TOKEN anywhere "
            "(A2 key separation: the stamp key face is DISPATCH_STAMP_KEY; the "
            "transport token has no role inside this step)"
        )

    def test_header_outbox_narrative_removed(self):
        """文件头 Outbox 兜底说法更正：退役部件表述删除（P8-H1 文面半件）。

        假说法有两处载体：文件头叙述与 concurrency 注释块同句复述——同一段
        假叙述不留任何一处。「Outbox」字面仅允许出现在更正注释里（宣告该部件
        已退役、说法已更正），不得再以现行兜底身份出现。
        """
        raw = WORKFLOW.read_text(encoding="utf-8")
        for no, line in enumerate(raw.splitlines(), 1):
            if "Outbox" not in line:
                continue
            stripped = line.strip()
            assert stripped.startswith("#"), (
                f"line {no}: Outbox must only appear inside correction comments "
                f"(P8-H1), got: {stripped}"
            )
            assert "退役" in line or "旧文本" in line or "旧版" in line, (
                f"line {no}: Outbox mention must be part of the retirement "
                f"correction narrative (P8-H1), got: {stripped}"
            )
        assert "更早的 pending run 被 drop" in raw, "drop 语义须如实描述（不重试不重投）"


# ── VAL-EX-003: composite BYOM-only ──────────────────────────────────


class TestCompositeByomOnly:
    """VAL-EX-003: composite setup-byom-go-github 存在且 BYOM-only（factory_credits 零依赖）。

    2026-10-04 迁移：BAILIAN 已退役，droid-task 执行腿换 setup-byom-go-github
    （与 droid-review 同款 CF AI Gateway go-github 链路）。droid CLI 安装不再由
    composite 承担，上移至 workflow「Install Droid CLI」步骤（droid-review 同款
    宿主候选择优 D1-c 逻辑）。
    """

    def test_composite_action_file_exists(self):
        """.github/actions/setup-byom-go-github/action.yml 存在"""
        assert COMPOSITE.exists(), f"Composite action must exist at {COMPOSITE}"

    def test_composite_uses_inputs_not_secrets(self):
        """composite 内不得直接引用 secrets.*，须经 inputs"""
        raw = COMPOSITE.read_text(encoding="utf-8")
        # 排除注释行后检查 secrets. 引用
        for line in raw.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            # 跳过行内注释部分
            code_part = line.split("#")[0] if "#" in line else line
            assert "secrets." not in code_part, (
                f"composite must not reference secrets.* directly (use inputs instead): {line.strip()}"
            )

    def test_composite_declares_byom_inputs(self):
        """inputs.go-github-run-token 声明（CF 路由模式：opencode key 退出注入面）"""
        data = _load(COMPOSITE)
        inputs = data.get("inputs", {})
        assert "opencode-go-key" not in inputs, (
            "CF 路由模式（2026-10-18）：CI 不携带 opencode key（Worker 剥离客户端 Authorization）"
        )
        assert "go-github-run-token" in inputs, "composite must declare go-github-run-token input"
        assert inputs["go-github-run-token"].get("required") is True

    def test_composite_is_composite_type(self):
        """runs.using: composite"""
        data = _load(COMPOSITE)
        assert data["runs"]["using"] == "composite"

    def test_composite_no_factory_credits_dependency(self):
        """VAL-EX-003: composite 无 factory_credits / FACTORY_API_KEY 依赖。

        settings.json 写入逻辑（python 段）不得含 factoryCredits 键，
        整个文件不得引用 FACTORY_API_KEY 环境变量。
        """
        raw = COMPOSITE.read_text(encoding="utf-8")
        assert "FACTORY_API_KEY" not in raw, (
            "composite must not reference FACTORY_API_KEY env var (禁 factory_credits 铁律)"
        )
        assert "factoryCredits" not in raw, "composite must never write factoryCredits (BYOM-only)"

    def test_composite_writes_settings_json_with_custom_models(self):
        """settings.json 写入含 customModels，指向 go-github 网关入口域名"""
        raw = COMPOSITE.read_text(encoding="utf-8")
        assert "customModels" in raw, "composite must write customModels to settings.json"
        assert "gh.lumivane.dpdns.org" in raw, "composite must point to the go-gateway entry domain"

    def test_composite_model_is_dynamic_droid_review(self):
        """模型供给 = dynamic/droid-review（peak/off-peak 动态路由）"""
        raw = COMPOSITE.read_text(encoding="utf-8")
        assert "dynamic/droid-review" in raw, "composite must use dynamic/droid-review model supply"

    def test_composite_no_bailian_residue(self):
        """退役裁定（fz-r5-drift-addendum §1）：composite 不得再引用 Bailian 端点"""
        raw = COMPOSITE.read_text(encoding="utf-8")
        assert "dashscope" not in raw and "ailian" not in raw, (
            "composite must not reference Bailian/dashscope endpoints (BAILIAN retired)"
        )

    def test_workflow_uses_composite_action(self):
        """droid-task.yml 使用 ./.github/actions/setup-byom-go-github"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        setup_steps = [
            s
            for s in steps
            if s.get("uses", "").startswith("./.github/actions/setup-byom-go-github")
        ]
        assert len(setup_steps) == 1, (
            f"workflow must use setup-byom-go-github composite exactly once, found {len(setup_steps)}"
        )
        # CF 路由模式（2026-10-18）：只传网关 run token，opencode key 不再注入
        setup_step = setup_steps[0]
        with_block = setup_step.get("with", {})
        assert "opencode-go-key" not in with_block, (
            "CF 路由模式：CI 不携带 opencode key（上游认证由 CF 端 provider 存储 credential 承担）"
        )
        assert "go-github-run-token" in with_block, (
            "setup-byom-go-github must receive go-github-run-token input"
        )

    def test_workflow_has_droid_cli_install_step(self):
        """droid CLI 安装在 workflow 步骤（迁移后不再由 composite 承担）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        install = steps.get("Install Droid CLI", {})
        run = install.get("run", "")
        assert "app.factory.ai/cli" in run, "install step must use official download source"
        assert "droid --version" not in run or "BEST_PATH" in run, (
            "install step must resolve and verify the effective droid binary"
        )

    def test_workflow_install_before_setup_byom(self):
        """安装先于 BYOM settings 写入（Execute 前二进制+凭证须均就绪）"""
        data = _load(WORKFLOW)
        names = [s.get("name", "") for s in data["jobs"]["execute"]["steps"]]
        assert names.index("Install Droid CLI") < names.index(
            "Setup BYOM (go-github / DeepSeek V4.1 Flash)"
        )


# ── VAL-EX-004: prompt 模板契约（刀0.6 切换点改写）──────────────────────


class TestPromptTemplates:
    """VAL-EX-004: prompt 模板契约。

    直狠版裁定 2026-11-06：老链停收——error-gateway/linear-gateway 两 Build
    prompt 分支已随 kind 白名单收窄删面（原 VAL-EX-004 的两老分支模板断言
    一并退役）。本类改钉 github-frontdoor prompt 分支契约（fd-hat-and-executor
    实现）：工单正文原样透传 + 交活契约 + 元数据不进 prompt。
    """

    def test_frontdoor_prompt_step_exists(self):
        """github-frontdoor prompt 步骤存在（切换点后唯一 Build prompt 分支）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        assert "Build prompt (github-frontdoor)" in steps

    def test_frontdoor_prompt_is_only_build_prompt_branch(self):
        """老两分支已删面：Build prompt 步骤恰一个（github-frontdoor）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        build_steps = [n for n in steps if n.startswith("Build prompt")]
        assert build_steps == ["Build prompt (github-frontdoor)"], (
            f"切换点后 Build prompt 只能是前门分支，got: {build_steps}"
        )

    def test_frontdoor_prompt_condition(self):
        """前门分支条件正确"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Build prompt (github-frontdoor)"]
        condition = step.get("if", "")
        assert "github-frontdoor" in condition, (
            f"frontdoor prompt condition must reference github-frontdoor, got: {condition}"
        )

    def test_frontdoor_prompt_has_delivery_contract(self):
        """前门 prompt 含交活契约要素（task_id 分支/回执/PR 描述固定节）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps["Build prompt (github-frontdoor)"]["run"]
        assert "P_TASK_ID" in run, "frontdoor prompt must reference task_id"
        assert "P_PROMPT_HINT" in run, "frontdoor prompt must transmit prompt_hint verbatim"
        assert "feature 分支" in run, "frontdoor prompt must require a feature branch"
        assert "回执" in run, "frontdoor prompt must require a receipt comment"

    def test_prompt_uses_env_vars_not_inline_expressions(self):
        """prompt 步骤通过 env: 映射传值（不直接在 run 内用 ${{ }} 展开 payload）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Build prompt (github-frontdoor)"]
        env = step.get("env", {})
        assert len(env) > 0, "frontdoor prompt branch must use env: mapping to pass payload values"


# ── VAL-EX-005: 失败兜底 ──────────────────────────────────────────────


class TestFailureFallback:
    """VAL-EX-005 并轨退役契约（m2，2026-11-10）：Failure fallback 腿退役为
    薄壳拦截告警——立卡/标签/幂等检索/频控语义整体移交统一承接件
    （Exception Catcher workflow＋scripts/exception_catcher.py，其契约在
    tests/test_exception_catcher.py 锁定，infra-failed 机器队列血统与
    needs-triage 禁面同源继承）。本类锁定退役面：薄壳零写动作、零立卡路径。

    历史语义（退役前）：if:failure() 建 Issue 兜底（中文标题指纹＋task_id
    幂等检索、Linear 二道闸、1h≥2 频控评论、infra-failed 标签）。"""

    def test_failure_fallback_step_exists(self):
        """Failure fallback 步骤存在（退役后＝薄壳拦截告警步）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        # 找到包含 failure fallback 的步骤
        fallback_steps = {
            k: v for k, v in steps.items() if "failure" in k.lower() or "fallback" in k.lower()
        }
        assert len(fallback_steps) >= 1, (
            f"workflow must have a failure fallback step, found steps: {list(steps.keys())}"
        )

    def test_failure_fallback_has_if_failure_condition(self):
        """failure fallback 步骤有 if: failure() 条件"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        fallback = [
            s
            for s in steps
            if "failure" in s.get("name", "").lower() or "fallback" in s.get("name", "").lower()
        ]
        assert len(fallback) >= 1
        step = fallback[0]
        condition = step.get("if", "")
        assert "failure()" in condition, (
            f"failure fallback must have if: failure() condition, got: {condition}"
        )

    def test_failure_fallback_is_thin_shell_no_ticketing(self):
        """并轨红线（单一事实源）：兜底腿退役为薄壳拦截告警——零 gh issue
        写动作、零独立检索、零频控分支（立卡事实源唯一＝Exception Catcher）。"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        fallback = [
            s
            for s in steps
            if "failure" in s.get("name", "").lower() or "fallback" in s.get("name", "").lower()
        ]
        assert len(fallback) == 1, "兜底面只允许一个薄壳步（多步＝并行立卡路径复活）"
        run = fallback[0]["run"]
        for forbidden in ("gh issue create", "gh issue list", "gh issue comment", "gh api"):
            assert forbidden not in run, (
                f"退役薄壳步不得残留写/检索动作（{forbidden}）——承接面唯一在 Exception Catcher"
            )
        assert "Exception Catcher" in run, (
            "薄壳步必须指明承接件去向（Exception Catcher 提示——失败承接单一事实源）"
        )

    def test_failure_fallback_shell_never_labels(self):
        """needs-triage 契约（原锁点保留等强）：薄壳步零 --label 面（不产出
        任何标签，含 needs-triage——人工分诊队列污染红线）；标签语义由承接件
        机器队列血统（automation/infra-failed/self-heal）继承。"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        fallback = [
            s
            for s in steps
            if "failure" in s.get("name", "").lower() or "fallback" in s.get("name", "").lower()
        ]
        run = fallback[0]["run"]
        assert "--label" not in run, "退役薄壳步零标签面（--label 残留＝标签路径复活）"
        assert "needs-triage" not in run, (
            "failure fallback must NOT label issues needs-triage (reserved for human triage queue)"
        )

    def test_failure_fallback_shell_is_notice_only_zero_write(self):
        """薄壳步形态＝拦截告警（::notice::）零短路退出面残留（旧频控/第二闸
        的 exit 0 分支已随腿退役——告警步自然收场不吞 execute 的失败信号）。"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        fallback = [
            s
            for s in steps
            if "failure" in s.get("name", "").lower() or "fallback" in s.get("name", "").lower()
        ]
        run = fallback[0]["run"]
        assert "::notice::" in run, "退役薄壳步=拦截告警形态（::notice::）"
        assert "LINEAR_API_KEY" not in (fallback[0].get("env") or {}), (
            "薄壳步不再消费 LINEAR_API_KEY（Linear 二道闸语义由承接件恢复/升级判定继承）"
        )


# ── INFRA-1034: Gate A 工作流级硬闸（兜底第二闸已随 m2 并轨退役） ────────


class TestLinearGateAHardGate:
    """INFRA-1034 复盘：Gate A 从 prompt 指令上浮为工作流级硬闸。

    事故：INFRA-1033（Release 0.18.3）已完成（tag 先于 run 23 秒），droid 仍被
    拉起跑 8 分钟后模型端崩溃（num_turns=0），if:failure() 兜底盲目产出噪音
    镜像 Issue INFRA-1034。硬闸在拉起 droid 前查 Linear 终态短路。
    """

    GATE_NAME = "Pre-flight (Linear Gate A)"

    def test_preflight_step_exists(self):
        """Pre-flight (Linear Gate A) 步骤存在"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        assert self.GATE_NAME in steps, (
            f"workflow must have '{self.GATE_NAME}' step, found: {list(steps.keys())}"
        )

    def test_preflight_only_runs_for_linear_gateway(self):
        """硬闸仅对 linear-gateway 生效（error-gateway 无 Linear issue）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps[self.GATE_NAME]
        condition = step.get("if", "")
        assert "linear-gateway" in condition, (
            f"pre-flight gate must be scoped to linear-gateway, got: {condition}"
        )

    def test_preflight_queries_linear_state_type(self):
        """硬闸查询 Linear issue state.type（GraphQL，非 prompt 指令）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps[self.GATE_NAME]["run"]
        assert "api.linear.app/graphql" in run, "gate must call Linear GraphQL API directly"
        assert "state" in run and "type" in run, "gate must query state.type"
        assert "completed" in run, "gate must branch on completed state"

    def test_preflight_uses_linear_api_key_secret(self):
        """硬闸从 secrets.LINEAR_API_KEY 取凭证（缺失 warn 放行不阻塞）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        env = steps[self.GATE_NAME].get("env", {})
        assert env.get("LINEAR_API_KEY") == "${{ secrets.LINEAR_API_KEY }}", (
            f"gate must use LINEAR_API_KEY secret, got: {env.get('LINEAR_API_KEY')!r}"
        )
        run = steps[self.GATE_NAME]["run"]
        assert "::warning::" in run and "exit 0" in run, (
            "gate must warn-and-continue when secret missing (best-effort hardening)"
        )

    def test_preflight_fail_closed_on_unresolvable_state(self):
        """API 可达但解析不出 state.type → fail-closed（exit 1），不静默放行"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps[self.GATE_NAME]["run"]
        assert "::error::" in run, "gate must emit ::error:: when state unresolvable"

    def test_preflight_emits_skip_output(self):
        """completed → 输出 skip=true（供后续步骤条件短路）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps[self.GATE_NAME]["run"]
        assert "skip=true" in run and "GITHUB_OUTPUT" in run, (
            "gate must write skip=true to GITHUB_OUTPUT on completed state"
        )

    def test_execute_and_prompt_steps_gated_by_skip(self):
        """Execute droid 与 prompt 构建步骤都被 P8-M3 聚合步 go 输出门控。

        P8-M3：linear_gate/inflight_gate 的空串偶然链收敛为聚合步显式
        `go == 'true'` 判定（聚合步 always() 运行、显式默认值）。
        """
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        for name in (
            "Checkout target repo",
            "Configure git identity",
            "Build prompt (github-frontdoor)",
            "Execute droid",
        ):
            condition = steps[name].get("if", "")
            assert "steps.gates.outputs.go == 'true'" in condition, (
                f"'{name}' must be gated on the P8-M3 gate-verdict aggregator, got: {condition}"
            )

    def test_preflight_gate_id_has_step_id(self):
        """硬闸步骤声明 id: linear_gate（供 outputs 引用）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        assert steps[self.GATE_NAME].get("id") == "linear_gate", (
            "pre-flight gate must have id: linear_gate for step output references"
        )


class TestFailureFallbackSecondGate:
    """INFRA-1034 复盘第二闸的并轨退役契约（m2，2026-11-10）。

    原语义（已退役）：droid 失败后复查 Linear 终态，completed → 只评论既有
    Issue 不新建（完成态任务上的模型端崩溃是噪音）；复查失败 fail-open。
    迁移去向：Gate A 硬闸（Pre-flight，拉起前短路）语义不变；承接件恢复/
    升级判定的归属核验（不同 task 异源绝不误关）在指纹/认源面继承二道闸
    语义（tests/test_exception_catcher.py）。退役面锁定＝薄壳步零 Linear
    复查消费面。"""

    def test_shell_consumes_no_linear_state(self):
        """薄壳步零 Linear 复查面（api.linear.app / identifier 消费面清空）"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        fallback = [
            s
            for s in steps
            if "failure" in s.get("name", "").lower() or "fallback" in s.get("name", "").lower()
        ]
        run = fallback[0]["run"]
        assert "api.linear.app" not in run, "薄壳步零 Linear API 消费（二道闸已退役）"
        assert "P_IDENTIFIER" not in (fallback[0].get("env") or {}), (
            "薄壳步 env 零 identifier 供给面"
        )

    def test_noise_gate_survives_in_preflight_hard_gate(self):
        """噪音闸存活面：Gate A 硬闸（Pre-flight Linear Gate A）不动——completed
        终态短路在拉起 droid 前仍有效（INFRA-1034 的主防线保留）。"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        gate = steps["Pre-flight (Linear Gate A)"]
        run = gate["run"]
        assert "api.linear.app/graphql" in run
        assert "completed" in run and "exit 1" in run

    def test_migration_note_points_to_catcher(self):
        """退役注释指向承接件（并轨可追溯：语义迁移面在文件内自述）。"""
        text = WORKFLOW.read_text(encoding="utf-8")
        assert "单一事实源" in text and "Exception Catcher" in text, (
            "退役注释块必须自述承接去向（单一事实源＝Exception Catcher）"
        )


# ── VAL-EX-006: dry-run 结构前提 ──────────────────────────────────────


class TestDryRunPrerequisites:
    """VAL-EX-006: dry-run 闭环的结构前提（实际 dry-run 由 gh workflow run 验证）。"""

    def test_workflow_has_execute_step(self):
        """workflow 有 droid exec 执行步骤"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        assert "Execute droid" in steps, "workflow must have 'Execute droid' step"

    def test_execute_step_uses_auto_high(self):
        """droid exec 使用 --auto high 模式"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Execute droid"]
        run = step["run"]
        assert "--auto high" in run, "droid exec must use --auto high mode"

    def test_execute_step_uses_tag_metadata(self):
        """droid exec 使用 --tag 传递元数据"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Execute droid"]
        run = step["run"]
        assert "--tag" in run, "droid exec must pass --tag metadata"

    def test_execute_step_injects_factory_api_key(self):
        """Execute droid 步骤 env 注入 FACTORY_API_KEY（CLI 身份认证层）。

        参照 droid-review.yml「Run shard review」同款形态：workflow step env
        直注 secrets.FACTORY_API_KEY。BYOM settings.json 只覆盖模型路由，
        不覆盖 CLI 登录门禁（2026-10-04 18:40Z run 实证：缺该 env 时
        droid exec 启动即 Authentication failed）。注：VAL-EX-003 的
        FACTORY_API_KEY 禁令仅约束 composite action 文件，workflow 不受限。
        """
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Execute droid"]
        env = step.get("env", {})
        assert env.get("FACTORY_API_KEY") == "${{ secrets.FACTORY_API_KEY }}", (
            "Execute droid step must inject FACTORY_API_KEY from secrets "
            f"(got: {env.get('FACTORY_API_KEY')!r})"
        )

    def test_execute_job_github_token_contents_read_only(self):
        """P8-M5：execute job 的 GITHUB_TOKEN 收为只读（兜底过权消除）。

        2026-09-19 governance（VAL-CORE-004）下放 job 级的 contents:write 是注释
        自认的「兜底过权」——实际写面（checkout/push/兜底 Issue）全部走
        DISPATCH_TOKEN。write 声明把凭证卫生失效设计成不报警（静默 403 兜底），
        与前门「GITHUB_TOKEN 恒只读」的同仓口径相悖。P8-M5 收权：job 级只读，
        「兜底过权」注释同步删除。
        """
        data = _load(WORKFLOW)
        top_perms = data.get("permissions", {})
        assert top_perms.get("contents") == "read", (
            f"workflow top-level must be read baseline, got {top_perms}"
        )
        job_perms = data["jobs"]["execute"].get("permissions", {})
        assert job_perms.get("contents") == "read", (
            f"execute job GITHUB_TOKEN must be contents: read (P8-M5 收权), got {job_perms}"
        )

    def test_execute_job_github_token_issues_read_only(self):
        """P8-M5：issues 同批收只读（失败兜底建 Issue 走 DISPATCH_TOKEN，非 GITHUB_TOKEN）"""
        data = _load(WORKFLOW)
        job_perms = data["jobs"]["execute"].get("permissions", {})
        assert job_perms.get("issues") == "read", (
            f"execute job GITHUB_TOKEN must be issues: read (P8-M5 收权), got {job_perms}"
        )

    def test_validate_payload_step_exists(self):
        """workflow 有 payload 验证步骤"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        assert "Validate payload" in steps, (
            "workflow must validate client_payload before processing"
        )

    def test_validate_payload_checks_required_fields(self):
        """payload 验证检查 kind/task_id/repo 三个必需字段"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Validate payload"]
        run = step["run"]
        assert "kind" in run
        assert "task_id" in run
        assert "repo" in run

    def test_validate_payload_rejects_invalid_kind(self):
        """payload 验证拒绝非法 kind 值（刀0.6 切换点：白名单仅 github-frontdoor）

        直狠版裁定 2026-11-06：老 kind（linear-gateway/error-gateway）停收，
        老链断的第一道闸=Validate fail-closed；老 kind 字面仅允许出现在
        拒绝说明文案里（宣告退役），白名单判断面必须只有 github-frontdoor。
        """
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Validate payload"]
        run = step["run"]
        assert "github-frontdoor" in run, (
            "Validate payload kind whitelist must include github-frontdoor (刀0.6 前门)"
        )
        assert '"$KIND" != "github-frontdoor"' in run, (
            "whitelist decision must accept only github-frontdoor"
        )
        assert (
            '"$KIND" != "error-gateway"' not in run and '"$KIND" != "linear-gateway"' not in run
        ), "old-kind whitelist decision literals must be deleted (老链停收)"


# ── 刀0.6 前门（github-frontdoor）执行面契约 ─────────────────────────


class TestFrontdoorKindSurface:
    """刀0.6：github-frontdoor kind 的执行器面（Build prompt 第三分支等）。

    TDD 红锚：以下断言先于实现落库（fd-tests-first），实现 feature
    （fd-frontdoor-workflow / fd-hat-and-executor）完成时转绿。
    """

    def test_build_prompt_frontdoor_step_exists(self):
        """Build prompt (github-frontdoor) 步骤存在"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        assert "Build prompt (github-frontdoor)" in steps, (
            "droid-task.yml must have a 'Build prompt (github-frontdoor)' step (刀0.6 前门分支)"
        )

    def test_build_prompt_frontdoor_condition(self):
        """第三分支条件 = kind == 'github-frontdoor' ∧ 双闸 skip 链（既有链条不收窄）"""
        data = _load(WORKFLOW)
        step = _steps_by_name(data["jobs"]["execute"]["steps"])["Build prompt (github-frontdoor)"]
        condition = step.get("if", "")
        assert "github.event.client_payload.kind == 'github-frontdoor'" in condition, (
            f"frontdoor prompt condition must key on kind == 'github-frontdoor', got: {condition}"
        )
        assert "steps.gates.outputs.go == 'true'" in condition, (
            f"frontdoor branch must keep the gate chain via the P8-M3 aggregator, got: {condition}"
        )

    def test_validate_payload_accepts_frontdoor_kind(self):
        """Validate payload 白名单校验对 github-frontdoor 放行（刀0.6 切换点：

        直狠版裁定 2026-11-06 老链停收——原「白名单为三值判或、老两分支字节不动」
        断言作废，改钉「白名单仅 github-frontdoor、老 kind 判或字面删面」。）
        """
        data = _load(WORKFLOW)
        run = _steps_by_name(data["jobs"]["execute"]["steps"])["Validate payload"]["run"]
        assert '"$KIND" != "github-frontdoor"' in run, (
            "Validate payload must whitelist github-frontdoor exclusively "
            "(old-kind branches deleted at the knife06 cutover)"
        )

    def test_frontdoor_prompt_reads_role_field(self):
        """前门 prompt 分支读取 payload.role（执行器侧 role 纵深校验）"""
        data = _load(WORKFLOW)
        step = _steps_by_name(data["jobs"]["execute"]["steps"])["Build prompt (github-frontdoor)"]
        env = step.get("env", {})
        assert any("client_payload.role" in str(v) for v in env.values()), (
            "frontdoor prompt step must map payload role via env (VAL-PILOT-008 同款)"
        )

    def test_frontdoor_task_id_env_mapped(self):
        """task_id（gh-<issue>-<comment>）经 env 进前门分支（幂等键与单飞组对齐）"""
        data = _load(WORKFLOW)
        step = _steps_by_name(data["jobs"]["execute"]["steps"])["Build prompt (github-frontdoor)"]
        run = step.get("run", "")
        assert "P_TASK_ID" in run, "frontdoor prompt branch must reference P_TASK_ID"

    def test_hat_install_step_fail_closed(self):
        """developer 帽安装步：engine 单源 + 缺件 ::error fail-closed（lead.yml 同构）"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        install = next((s for s in steps if "developer.md" in str(s.get("run", ""))), None)
        assert install is not None, (
            "droid-task.yml must install the developer hat (.github/task/droids/developer.md)"
        )
        run = install["run"]
        assert "::error::" in run, "缺件必须 ::error fail-closed（lead.yml 同构）"
        assert "engine/" in run, "帽子源必须是 engine 检出（单源，禁 head 侧覆盖）"

    def test_hat_installed_into_runner_droids_dir(self):
        """帽子拷入 target-repo/.factory/droids/（droid exec 项目定义路径）"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        install = next((s for s in steps if "developer.md" in str(s.get("run", ""))), None)
        assert install is not None
        assert ".factory/droids" in install["run"], (
            "hat must be installed into .factory/droids/ (droid CLI project droids path)"
        )


# ── VAL-EX-007 基础：结构回归 ──────────────────────────────────────────


class TestWorkflowStructureRegression:
    """VAL-EX-007 基础：workflow 结构回归断言（全量 pytest + actionlint 由 CI 执行）。"""

    def test_workflow_name_is_descriptive(self):
        """workflow 名清晰表达用途"""
        data = _load(WORKFLOW)
        name = data.get("name", "")
        assert "Droid Task" in name or "droid" in name.lower(), (
            f"workflow name should be descriptive, got: {name}"
        )

    def test_workflow_file_has_header_comment(self):
        """workflow 文件有头注释说明设计依据与模型供给链路"""
        raw = WORKFLOW.read_text(encoding="utf-8")
        assert "BYOM" in raw or "byom" in raw, "workflow file should mention BYOM in header or body"
        assert "BYOK" not in raw.replace("BYOK→BYOM", ""), (
            "workflow must not retain standalone BYOK wording (BAILIAN retired)"
        )

    def test_self_checkout_step_exists_and_uses_dispatch_token(self):
        """Checkout executor host repo (self) 步骤存在且使用 DISPATCH_TOKEN"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        checkout = steps.get("Checkout executor host repo (self)", {})
        with_block = checkout.get("with", {})
        token = with_block.get("token", "")
        assert "DISPATCH_TOKEN" in token, f"self-checkout must use DISPATCH_TOKEN, got: {token}"

    def test_checkout_step_uses_dispatch_token(self):
        """checkout target repo 步骤使用 DISPATCH_TOKEN 凭证"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        checkout = steps.get("Checkout target repo", {})
        with_block = checkout.get("with", {})
        token = with_block.get("token", "")
        assert "DISPATCH_TOKEN" in token, f"checkout must use DISPATCH_TOKEN, got: {token}"

    def test_step_order_self_checkout_before_setup_before_target_checkout(self):
        """步骤顺序：Validate → Self checkout → Install CLI → Setup BYOM → Target checkout

        VAL-RTR-002 新语义（2026-09-10 用户裁定 U6）：执行面集中 infra-core，
        droid-task.yml 必须先 checkout 本仓（composite 可用）再 checkout 目标仓。
        """
        data = _load(WORKFLOW)
        names = [s.get("name", "") for s in data["jobs"]["execute"]["steps"]]
        # 核心断言：self-checkout → install → setup → target checkout 顺序
        assert names.index("Validate payload") < names.index("Checkout executor host repo (self)")
        assert names.index("Checkout executor host repo (self)") < names.index("Install Droid CLI")
        assert names.index("Install Droid CLI") < names.index(
            "Setup BYOM (go-github / DeepSeek V4.1 Flash)"
        )
        assert names.index("Setup BYOM (go-github / DeepSeek V4.1 Flash)") < names.index(
            "Checkout target repo"
        )
        assert names.index("Checkout target repo") < names.index("Execute droid")

    def test_execute_droid_runs_in_target_repo_subdirectory(self):
        """Execute droid 步骤含 working-directory: target-repo（VAL-RTR-002）。

        目标仓检出至子目录 target-repo 后，droid 必须在该子目录内执行，
        否则 payload.repo 语义被违背（droid 会在 infra-core 工作区而非目标仓运行）。
        """
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Execute droid"]
        assert step.get("working-directory") == "target-repo", (
            f"Execute droid must run in target-repo subdirectory, "
            f"got working-directory={step.get('working-directory')!r}"
        )

    def test_no_hardcoded_local_paths(self):
        """公开仓库不含本地绝对路径（/Users/... 等）"""
        raw = WORKFLOW.read_text(encoding="utf-8")
        assert "/Users/" not in raw, "workflow must not contain hardcoded local paths (/Users/...)"
        raw_composite = COMPOSITE.read_text(encoding="utf-8")
        assert "/Users/" not in raw_composite, (
            "composite must not contain hardcoded local paths (/Users/...)"
        )


# ── git 身份预配（2026-10-04 INFRA-1283 首执行实证：runner 无 identity 致 commit 被拒）──


class TestGitIdentityConfiguration:
    """Configure git identity 步骤契约：droid 的 commit 必须有 repo 级身份。"""

    def test_git_identity_step_exists(self):
        """Configure git identity 步骤存在，位于 target checkout 之后、Build prompt 之前"""
        data = _load(WORKFLOW)
        names = [s.get("name", "") for s in data["jobs"]["execute"]["steps"]]
        assert "Configure git identity" in names, (
            "droid-task.yml must have a 'Configure git identity' step"
        )
        assert names.index("Checkout target repo") < names.index("Configure git identity")
        assert names.index("Configure git identity") < names.index(
            "Build prompt (github-frontdoor)"
        )

    def test_git_identity_user_name_exact_match(self):
        """user.name 必须精确为 droid-task[bot]"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps["Configure git identity"].get("run", "")
        assert 'git config user.name "droid-task[bot]"' in run, (
            "identity step must set user.name to droid-task[bot]"
        )

    def test_git_identity_user_email_exact_match(self):
        """user.email 必须精确为 droid-task[bot]@users.noreply.github.com"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps["Configure git identity"].get("run", "")
        assert 'git config user.email "droid-task[bot]@users.noreply.github.com"' in run, (
            "identity step must set user.email to droid-task[bot]@users.noreply.github.com"
        )

    def test_git_identity_configured_in_target_repo_subdir(self):
        """target-repo 子目录也必须配置（Execute droid 的 working-directory 在此，commit 发生于此）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps["Configure git identity"].get("run", "")
        assert "git -C target-repo config user.name" in run, (
            "identity step must also configure target-repo subdirectory (droid commits there)"
        )


# ── VAL-PILOT-008: run 脚本注入面加固 ──────────────────────────────────

# run 脚本内的内联 ${{ }} 表达式是脚本注入面（self-hosted runner 上 payload 值
# 未经验证直接进入 bash 词法层）。契约：droid-task.yml 所有 run 脚本不得内联
# github.event.client_payload 表达式，payload 值一律经 env: 传入脚本。
_INLINE_CLIENT_PAYLOAD_RE = re.compile(r"\$\{\{\s*github\.event\.client_payload")


class TestPayloadInjectionHardening:
    """VAL-PILOT-008: run 脚本零内联 client_payload 表达式（env 传参）。"""

    def _run_scripts(self) -> list[tuple[str, str]]:
        """(step name, run script) 列表。"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        return [(s.get("name", ""), s.get("run", "") or "") for s in steps]

    def test_no_run_script_inlines_client_payload(self):
        """全部 run 脚本零内联 github.event.client_payload 表达式"""
        violations = [
            (name, _INLINE_CLIENT_PAYLOAD_RE.findall(run))
            for name, run in self._run_scripts()
            if _INLINE_CLIENT_PAYLOAD_RE.search(run)
        ]
        assert not violations, (
            "run scripts must not inline github.event.client_payload expressions "
            f"(script injection surface on self-hosted runners); pass via env: instead. "
            f"Violations: {[(name, exprs) for name, exprs in violations]}"
        )

    def test_validate_payload_step_uses_env_mapping(self):
        """Validate payload 步骤经 env: 传参（行为不变的搬运）"""
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        step = steps["Validate payload"]
        env = step.get("env", {})
        expected_vars = {
            "KIND": "kind",
            "TASK_ID": "task_id",
            "REPO": "repo",
            "P_ERROR_TYPE": "context.error_type",
            "P_METHOD": "context.method",
            "P_FAILED_EVENT": "context.failed_event",
            "P_IDENTIFIER": "context.identifier",
            "P_TEAM_KEY": "context.team_key",
            "P_TITLE": "context.title",
        }
        for var, payload_path in expected_vars.items():
            assert var in env, f"Validate payload env must map {var} (payload {payload_path})"
            assert payload_path in env[var], (
                f"Validate payload env[{var}] must reference payload "
                f"{payload_path}, got: {env[var]}"
            )

    def test_validate_payload_run_references_env_vars_only(self):
        """Validate payload 脚本零内联 payload 表达式（VAL-PILOT-008 注入面纪律）。

        P8-M2 后 run 内含 cast-stamp 验签 python 块——工单 JSON 自事件文件读
        （GITHUB_EVENT_PATH 经 os.environ，env 面取数），禁的是 `${{ }}` 内联
        payload 表达式进 bash 词法层，非 python 端事件文件读取面。
        """
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps["Validate payload"]["run"]
        assert not re.search(r"\$\{\{[^}]*client_payload", run), (
            "Validate payload run must not inline ${{ }} payload expressions "
            "(VAL-PILOT-008 injection-face ban; event-file reads via env are fine)"
        )
        # 验证脚本消费的变量都在 env 块中声明（防 env 名/脚本引用漂移）
        env_keys = set(steps["Validate payload"].get("env", {}).keys())
        script_vars = set(re.findall(r"\$\{([A-Z_][A-Z0-9_]*)\}", run))
        undeclared = script_vars - env_keys - {"GITHUB_OUTPUT"}
        assert not undeclared, (
            f"Validate payload script references undeclared env vars: {sorted(undeclared)}"
        )

    def test_validation_behavior_preserved(self):
        """行为不变：必需字段检查与白名单仍在（刀0.6 切换点改写）。

        直狠版裁定 2026-11-06：kind 白名单面收窄为仅 github-frontdoor，老两 kind
        的 context 字段校验分支（error-gateway 三字段/linear-gateway 卡字段）随删
        （停收的 kind 无字段可验）；前门单的 role 必带校验为新必需字段面。
        """
        data = _load(WORKFLOW)
        steps = _steps_by_name(data["jobs"]["execute"]["steps"])
        run = steps["Validate payload"]["run"]
        assert '-z "$KIND" || -z "$TASK_ID" || -z "$REPO"' in run, (
            "empty-field check for kind/task_id/repo must be preserved"
        )
        assert '"$KIND" != "github-frontdoor"' in run, (
            "kind whitelist check must accept only github-frontdoor"
        )
        assert "github-frontdoor requires payload.role" in run, (
            "frontdoor orders must carry a role (executor-side defense in depth)"
        )


class TestP8M2FixReleaseStepCastKeyEnv:
    """P8-M2 修复（scrutiny r1）：Release 步必须注入铸造侧读取名的 env 键。

    dispatch_droid_task（inflight_cap.py）经 os.environ 读 DISPATCH_STAMP_KEY
    （A2 密钥分离后的验签密钥名），Release 步必须注入同名键——GH_TOKEN 仍
    承担 gh CLI 传输面（DISPATCH_TOKEN），两键异名异值面。执行器面契约锁
    「步骤 env 键名==代码读取名」，与铸单侧跨面契约
    （TestP8M2FixEnvNameAlignmentAndFailClosed）互为镜像、双面同锁。
    """

    def test_release_step_env_has_stamp_key(self):
        data = _load(WORKFLOW)
        steps = data["jobs"]["slot-release"]["steps"]
        release = next(s for s in steps if s.get("name") == "Release next evolution backlog card")
        env = release.get("env", {})
        assert "DISPATCH_STAMP_KEY" in env, (
            "Release 步 env 缺 DISPATCH_STAMP_KEY 键——cast-stamp 铸造侧读同名键，"
            "缺键=铸造 fail-closed 红拒（P8-M2 修复面 + A2 密钥分离）"
        )
        assert env["DISPATCH_STAMP_KEY"] == "${{ secrets.DISPATCH_STAMP_KEY }}", (
            "DISPATCH_STAMP_KEY 必须绑定 secrets.DISPATCH_STAMP_KEY（A2 独立验签密钥）"
        )

    def test_release_step_keeps_gh_token_gh_cli_face(self):
        """GH_TOKEN 是 gh CLI 的消费面（api/label 调用），修复不得动它。"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["slot-release"]["steps"]
        release = next(s for s in steps if s.get("name") == "Release next evolution backlog card")
        env = release.get("env", {})
        assert env.get("GH_TOKEN") == "${{ secrets.DISPATCH_TOKEN }}", (
            "GH_TOKEN（gh CLI 消费面）必须保持 secrets.DISPATCH_TOKEN 绑定"
        )

    def test_slot_release_stamp_face_uses_separated_key(self):
        """A2 分离面：slot-release 步的 stamp 密钥不得绑定 secrets.DISPATCH_TOKEN。"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["slot-release"]["steps"]
        release = next(s for s in steps if s.get("name") == "Release next evolution backlog card")
        env = release.get("env", {})
        stamp_binding = env.get("DISPATCH_STAMP_KEY", "")
        assert "secrets.DISPATCH_TOKEN" not in stamp_binding, (
            "slot-release stamp 密钥面不得再绑 DISPATCH_TOKEN（A2：传输凭证不作 HMAC 密钥）"
        )


import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"
ASSERT_SCRIPT = REPO_ROOT / "scripts" / "assert_factory_credits_zero.py"


def _run_script(tmp_path: Path, payload: str) -> subprocess.CompletedProcess:
    out = tmp_path / "droid-output.json"
    out.write_text(payload, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(ASSERT_SCRIPT), str(out)],
        capture_output=True,
        text=True,
        timeout=30,
    )


class TestFactoryCreditsAssertion:
    """修复单步骤③（VAL-FIX-003）：factory_credits==0 机器校验挂执行 run 收尾路径。

    消费对象＝Execute droid 步 tee 出的 exec JSONL 事件流（/tmp/droid-output.json）；
    usage.factory_credits 非 0 ＝干活 agent 走了 Factory 收费通道（模型接线失效的
    机器可见信号，接线前实帧 43357755307 实证 12663）→ 步红留痕不吞错。
    """

    def test_assertion_step_exists_after_execute_droid(self):
        """断言步存在，位于 Execute droid 之后、Failure fallback 之前。"""
        import yaml

        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        names = [s.get("name", "") for s in data["jobs"]["execute"]["steps"]]
        assert "Assert factory_credits (BYOM-only)" in names, (
            "execute job must assert factory_credits==0 after every droid exec run "
            "(BYOM-only machine check, VAL-FIX-003)"
        )
        assert names.index("Execute droid") < names.index("Assert factory_credits (BYOM-only)")
        assert names.index("Assert factory_credits (BYOM-only)") < names.index(
            "Failure fallback (Unified failure catcher)"
        )

    def test_assertion_step_runs_only_on_execute_success(self):
        """断言步门在 execute 成功帧（失败帧归 Exception Catcher 承接，不重复立卡面）。"""
        import yaml

        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        steps = {s.get("name", ""): s for s in data["jobs"]["execute"]["steps"]}
        step = steps["Assert factory_credits (BYOM-only)"]
        assert step.get("if") == "steps.execute.outcome == 'success'"

    def test_assertion_script_file_exists(self):
        """断言脚本落仓 scripts/（runner 侧 self-checkout 后可执行）。"""
        assert ASSERT_SCRIPT.is_file(), f"missing {ASSERT_SCRIPT}"

    def test_script_green_on_zero_credits(self, tmp_path):
        """绿拍：factory_credits==0 → exit 0＋摘要行。"""
        proc = _run_script(
            tmp_path,
            '{"type":"result","usage":{"input_tokens":10,"output_tokens":5,"factory_credits":0}}\n',
        )
        assert proc.returncode == 0
        assert "GREEN" in proc.stdout
        assert "factory_credits=0" in proc.stdout

    def test_script_red_on_nonzero_credits(self, tmp_path):
        """红拍：factory_credits 非 0 → exit 1＋::error:: 留痕带实数。"""
        proc = _run_script(
            tmp_path,
            '{"type":"result","usage":{"input_tokens":10,"output_tokens":5,'
            '"factory_credits":12663}}\n',
        )
        assert proc.returncode == 1
        assert "::error::" in proc.stdout + proc.stderr
        assert "12663" in proc.stdout + proc.stderr

    def test_script_red_on_missing_result_event(self, tmp_path):
        """红拍：流里无 result 事件（agent 半途死）→ 无 usage 可断言，不得绿。"""
        proc = _run_script(tmp_path, '{"type":"assistant","usage":{}}\n')
        assert proc.returncode == 1
        assert "::error::" in proc.stdout + proc.stderr

    def test_script_red_on_missing_usage_segment(self, tmp_path):
        """红拍：result 事件无 usage 段 → 计费通道不可核，不得绿。"""
        proc = _run_script(tmp_path, '{"type":"result"}\n')
        assert proc.returncode == 1
        assert "::error::" in proc.stdout + proc.stderr

    def test_script_red_on_non_numeric_credits(self, tmp_path):
        """红拍：factory_credits 键非数值（含字符串 "0"）→ 不可核，不得绿。"""
        proc = _run_script(
            tmp_path,
            '{"type":"result","usage":{"factory_credits":"0"}}\n',
        )
        assert proc.returncode == 1
        assert "::error::" in proc.stdout + proc.stderr

    def test_script_red_on_missing_output_file(self, tmp_path):
        """红拍：exec 输出流缺失 → 无从断言，不得绿。"""
        proc = subprocess.run(
            [sys.executable, str(ASSERT_SCRIPT), str(tmp_path / "absent.json")],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc.returncode == 1
        assert "::error::" in proc.stdout + proc.stderr

    def test_script_tolerates_actions_log_timestamp_prefix(self, tmp_path):
        """raw Actions 日志行带 ISO 时间戳前缀——历史 run 回放断言须可解析（红绿两拍共用面）。"""
        proc = _run_script(
            tmp_path,
            '2026-11-15T07:13:24.7428094Z {"type":"result","usage":{"factory_credits":0}}\n',
        )
        assert proc.returncode == 0
        assert "GREEN" in proc.stdout
