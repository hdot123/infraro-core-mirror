"""前门契约测试（刀0.6 — VAL-FD-001 / VAL-FD-102，TDD 红先行）。

覆盖范围：
- frontdoor_parse 纯函数矩阵（feature fd-parse-script 的红→绿载体）：
  NONE fixture→AUTH（验收 1.2 替代法主证据）、首行命令格式矩阵、
  role 非法→ROLE、bot 后缀拒收、task_id=gh-<issue>-<comment> 幂等键、限流窗计数。
- 前门 workflow 契约骨架（feature fd-frontdoor-workflow 的锚点）。
- 三邻居契约（droid-task.yml 改动面的红锚）：
  executor kind 白名单含 github-frontdoor、record_dispatch 接收闸、
  inflight_cap payload 契约——与 test_droid_task_executor.py /
  test_record_dispatch.py / test_inflight_cap_gate.py 的既有断言同口径。

D2=(a) 语法：首行 `@droid <role> [-- 说明]`，role 缺省 developer；
首行制：剥离引用块/代码围栏后仍须位于首行。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

from tests.script_module_helpers import load_script_module

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTDOOR_SCRIPT = REPO_ROOT / "scripts" / "frontdoor_parse.py"
FRONTDOOR_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-frontdoor.yml"
EXECUTOR_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"
DEVELOPER_HAT = REPO_ROOT / ".github" / "task" / "droids" / "developer.md"

# 模块加载名即 CLI 门控名：frontdoor_parse.py 的 main() 入口必须以
# `if __name__ in {"__main__", "frontdoor_parse_under_test"}` 形态放行
# 测试内导入（run_cli_json_contract / workflow 步调用走 __main__）。
_MODULE_NAME = "frontdoor_parse_under_test"


def _parse_module():
    """按需加载 scripts/frontdoor_parse.py（实现缺席/CLI 缺口时给红阶段指引）。"""
    try:
        return load_script_module(FRONTDOOR_SCRIPT, _MODULE_NAME)
    except (FileNotFoundError, ImportError, SystemExit) as exc:
        raise AssertionError(
            "scripts/frontdoor_parse.py 未实现或 CLI 入口门控不正确 "
            f"（TDD 红阶段预期失败；实现后本套件须全绿）：{exc!r}"
        ) from exc


def _field(decision, name):
    """Decision 字段读取（dict 或 dataclass 两形态都认，字段名即契约）。"""
    if isinstance(decision, dict):
        return decision.get(name)
    return getattr(decision, name, None)


def _comment_fixture(
    number: int = 1,
    comment_id: int = 42,
    body: str = "@droid developer",
    login: str = "hdot123",
    association: str = "MEMBER",
    is_bot: bool = False,
) -> dict:
    """issue_comment[created] 事件的评论 fixture（frontdoor_parse 的输入契约）。"""
    return {
        "issue": {"number": number},
        "comment": {
            "id": comment_id,
            "body": body,
            "user": {"login": login, "type": "Bot" if is_bot else "User"},
        },
        "author_association": association,
    }


# ── VAL-FD-102 / 验收 1.2：NONE fixture → AUTH ───────────────────────


class TestAuthorAllowlist:
    """association 白名单（OWNER/MEMBER/COLLABORATOR），NONE 一律 AUTH 拒绝。"""

    def test_none_association_rejected_auth(self):
        """验收 1.2 替代法主证据：association=NONE → 拒绝且 code=AUTH"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(association="NONE"))
        assert _field(decision, "accept") is False, "NONE association 必须拒绝"
        assert _field(decision, "code") == "AUTH"

    def test_whitelist_associations_accepted(self):
        """OWNER / MEMBER / COLLABORATOR 三值白名单内放行"""
        mod = _parse_module()
        for association in ("OWNER", "MEMBER", "COLLABORATOR"):
            decision = mod.parse_comment(_comment_fixture(association=association))
            assert _field(decision, "accept") is True, f"{association} 必须放行"
            assert _field(decision, "code") is None

    def test_first_time_contributor_rejected_auth(self):
        """FIRST_TIME_CONTRIBUTOR 白名单外 → AUTH（fail-closed 口径）"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(association="FIRST_TIME_CONTRIBUTOR"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") == "AUTH"

    def test_rejection_reports_author_for_summary(self):
        """拒绝 Decision 须带 actor（job summary frontdoor.rejected 留痕字段）"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(login="outsider", association="NONE"))
        assert _field(decision, "actor") == "outsider"


# ── D2=(a) 首行命令格式矩阵 ──────────────────────────────────────────


class TestParseCommandMatrix:
    """首行 `@droid <role> [-- 说明]`：合法/缺省/说明/非首行/代码块/引用块。"""

    def test_valid_command_accepted(self):
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="@droid developer"))
        assert _field(decision, "accept") is True
        assert _field(decision, "code") is None
        assert _field(decision, "role") == "developer"

    def test_command_line_captured_verbatim(self):
        """command_line 记首行原文（账本事件必备字段）"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="@droid tester"))
        assert _field(decision, "command_line") == "@droid tester"

    def test_missing_role_defaults_to_developer(self):
        """裸 `@droid` → role 缺省 developer（D2=(a)）"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="@droid"))
        assert _field(decision, "accept") is True
        assert _field(decision, "role") == "developer"

    def test_explanation_tail_accepted(self):
        """`-- 任务补充说明` 形态放行，说明文本不进 Decision 固定字段"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="@droid developer -- 修复登录超时"))
        assert _field(decision, "accept") is True
        assert _field(decision, "role") == "developer"

    def test_command_on_second_line_is_not_a_command(self):
        """验收 1.4：命令在第二行 → 非命令忽略（accept=False 且无拒绝码，不留痕）"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="先聊聊思路\n@droid developer"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") is None, "非命令忽略不得产生拒绝码"
        assert _field(decision, "role") is None

    def test_command_inside_code_fence_ignored(self):
        """验收 1.4：代码围栏内的 @droid 不算命令（剥离后仍须首行）"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="```\n@droid developer\n```"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") is None

    def test_command_inside_block_quote_ignored(self):
        """验收 1.4：引用块内的 @droid 不算命令"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="> @droid developer"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") is None

    def test_command_mention_token_required(self):
        """无 @ 前缀（droid developer）不算命令——mention token 必须精确"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="droid developer"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") is None

    def test_plain_chat_comment_is_not_a_command(self):
        """普通闲聊评论 → 非命令，不拒绝不留痕"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="这个 Issue 的复现步骤有人补一下吗"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") is None


# ── role 枚举与 ROLE 拒绝码 ──────────────────────────────────────────


class TestRoleValidation:
    """role 非法 → ROLE（不进执行器）；合法枚举一期 developer/tester/fixer。"""

    def test_invalid_role_rejected_with_role_code(self):
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(body="@droid reviewer"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") == "ROLE"

    def test_role_enum_matches_phase_one(self):
        """一期仅 developer 可派（role 枚举缝裁决，VALID_ROLES 注记）"""
        mod = _parse_module()
        assert set(mod.VALID_ROLES) == {"developer"}

    def test_plan_roles_beyond_phase_one_rejected(self):
        """tester/fixer（原案 §4.1 全枚举）一期在前门 ROLE 拒收（二期开放时改断言）"""
        mod = _parse_module()
        for role in ("tester", "fixer"):
            decision = mod.parse_comment(_comment_fixture(body=f"@droid {role}"))
            assert _field(decision, "accept") is False
            assert _field(decision, "code") == "ROLE"


# ── bot 拒收（防自触发回路）──────────────────────────────────────────


class TestBotRejection:
    """`[bot]` 后缀 / Bot 类型账号永不受理（原案 §3.3 回链防环）。"""

    def test_bot_login_suffix_rejected_auth(self):
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(login="droid-task-bot"))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") == "AUTH"

    def test_bot_user_type_rejected_auth(self):
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(login="github-actions[bot]", is_bot=True))
        assert _field(decision, "accept") is False
        assert _field(decision, "code") == "AUTH"

    def test_bot_rejection_code_is_auth_not_gate(self):
        """bot 拒收紧钉 AUTH 码——Gate 码专闸门占用，混用会稀释留痕语义"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(login="some-app[bot]"))
        assert _field(decision, "code") == "AUTH"

    def test_human_login_with_bot_substring_accepted(self):
        """后缀精确匹配：login 含 'bot' 子串但无 -bot 后缀的是真人（防误杀）"""
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(login="notabot"))
        assert _field(decision, "accept") is True


# ── task_id 幂等键 ───────────────────────────────────────────────────


class TestTaskIdIdempotency:
    """task_id = gh-<issue_number>-<comment_id>：评论 id 恒定 → 工单恒一。"""

    def test_task_id_format_issue_comment(self):
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(number=5, comment_id=12345))
        assert _field(decision, "task_id") == "gh-5-12345"

    def test_task_id_uses_both_numbers(self):
        mod = _parse_module()
        decision = mod.parse_comment(_comment_fixture(number=77, comment_id=999))
        assert _field(decision, "task_id") == "gh-77-999"

    def test_task_id_deterministic_across_calls(self):
        """同一评论重复投递事件 → task_id 恒定（幂等重跑安全）"""
        mod = _parse_module()
        fixture = _comment_fixture(number=9, comment_id=4242)
        first = mod.parse_comment(fixture)
        again = mod.parse_comment(fixture)
        assert _field(first, "task_id") == _field(again, "task_id") == "gh-9-4242"

    def test_distinct_comments_distinct_task_ids(self):
        """不同评论 → 不同 task_id（幂等键唯一性，防误合单）"""
        mod = _parse_module()
        one = mod.parse_comment(_comment_fixture(comment_id=1))
        two = mod.parse_comment(_comment_fixture(comment_id=2))
        assert _field(one, "task_id") != _field(two, "task_id")


# ── 单作者限流窗 ─────────────────────────────────────────────────────


class TestAuthorRateLimit:
    """同一作者窗口内最多受理 3 单（3/10min，原案估计建议值），超限 RATE。

    计数语义：只数受理（accept）的命令；拒绝/非命令不占窗口额度。
    """

    def test_rate_limit_constants_pinned(self):
        """窗口与额度常量化（原案 §3.2.4：3 单 / 10 分钟）"""
        mod = _parse_module()
        assert mod.RATE_WINDOW_SECONDS == 600
        assert mod.RATE_MAX_ACCEPTS_PER_WINDOW == 3

    def test_three_accepted_then_fourth_rejected_rate(self):
        mod = _parse_module()
        now = 1_000_000.0
        state = mod.RateLimitState()
        for _ in range(3):
            decision = mod.parse_comment(_comment_fixture(comment_id=1), rate_state=state, now=now)
            assert _field(decision, "accept") is True
        fourth = mod.parse_comment(_comment_fixture(comment_id=2), rate_state=state, now=now)
        assert _field(fourth, "accept") is False
        assert _field(fourth, "code") == "RATE"

    def test_window_expiry_resets_budget(self):
        """窗口滑出（10 分钟前）→ 额度重置放行"""
        mod = _parse_module()
        state = mod.RateLimitState()
        for cid in (1, 2, 3):
            decision = mod.parse_comment(
                _comment_fixture(comment_id=cid), rate_state=state, now=1_000_000.0
            )
            assert _field(decision, "accept") is True
        later = mod.parse_comment(
            _comment_fixture(comment_id=4), rate_state=state, now=1_000_000.0 + 601
        )
        assert _field(later, "accept") is True

    def test_rate_limit_is_per_author(self):
        """额度按作者隔离：作者 A 用尽，作者 B 不受影响"""
        mod = _parse_module()
        state = mod.RateLimitState()
        for cid in (1, 2, 3):
            mod.parse_comment(
                _comment_fixture(comment_id=cid, login="author-a"), rate_state=state, now=50.0
            )
        other = mod.parse_comment(
            _comment_fixture(comment_id=4, login="author-b"), rate_state=state, now=50.0
        )
        assert _field(other, "accept") is True

    def test_rejections_do_not_consume_budget(self):
        """只数受理：AUTH 拒绝不占窗口额度（原案口径「受理 3 单」）"""
        mod = _parse_module()
        state = mod.RateLimitState()
        mod.parse_comment(
            _comment_fixture(comment_id=1, association="MEMBER"), rate_state=state, now=50.0
        )
        for cid in (2, 3):
            rejected = mod.parse_comment(
                _comment_fixture(comment_id=cid, association="NONE"), rate_state=state, now=50.0
            )
            assert _field(rejected, "code") == "AUTH"
        for cid in (4, 5):
            accepted = mod.parse_comment(
                _comment_fixture(comment_id=cid, association="MEMBER"), rate_state=state, now=50.0
            )
            assert _field(accepted, "accept") is True, "拒绝不得挤占受理额度"


# ── CLI 入口契约（workflow 步调用面）─────────────────────────────────


class TestCliEntryContract:
    """frontdoor_parse.py 必须有 stdin JSON → stdout Decision JSON 的 CLI 入口。"""

    def test_module_has_main_entrypoint(self):
        mod = _parse_module()
        assert callable(getattr(mod, "main", None)), "frontdoor_parse.py 必须暴露 main() 入口"

    def test_cli_gate_covers_test_module_name(self):
        """main() 门控必须放行本测试的模块加载名（否则 import 即触发 CLI）"""
        source = FRONTDOOR_SCRIPT.read_text(encoding="utf-8")
        assert _MODULE_NAME in source, (
            "frontdoor_parse.py 的 CLI 门控须含测试模块加载名 "
            f'{_MODULE_NAME}（`if __name__ in {{"__main__", "{_MODULE_NAME}"}}` 形态），'
            "否则测试内导入即执行 argparse"
        )


# ── 前门 workflow 契约骨架（fd-frontdoor-workflow 红锚）──────────────


def _load_frontdoor_workflow() -> dict:
    data = yaml.safe_load(FRONTDOOR_WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(data, dict), "droid-frontdoor.yml must parse to a mapping"
    return data


def _frontdoor_steps_by_name(data: dict) -> dict[str, dict]:
    (job,) = data["jobs"].values()
    return {s.get("name", ""): s for s in job["steps"]}


class TestFrontdoorWorkflowContract:
    """droid-frontdoor.yml：单触发面 / 零 checkout / 钉 SHA / 拒绝留痕 / dispatch。"""

    def test_workflow_file_exists(self):
        assert FRONTDOOR_WORKFLOW.is_file(), (
            "droid-frontdoor.yml 不存在（fd-frontdoor-workflow 红锚）"
        )

    def test_trigger_is_issue_comment_created_only(self):
        """D1=(a)：仅 issue_comment[created]；PR 评论/分派等触发面一期不开"""
        data = _load_frontdoor_workflow()
        triggers = data.get("on") or data.get(True) or {}
        assert list(triggers.keys()) == ["issue_comment"], (
            f"一期触发面仅 issue_comment，got: {list(triggers.keys())}"
        )
        assert triggers["issue_comment"] is None or "created" in (
            triggers["issue_comment"].get("types") or []
        )

    def test_no_checkout_anywhere(self):
        """前门全程零 checkout（fork 零暴露红线）"""
        data = _load_frontdoor_workflow()
        for job_name, job in data["jobs"].items():
            for step in job.get("steps", []):
                uses = str(step.get("uses", ""))
                assert "checkout" not in uses.lower(), (
                    f"{job_name}/{step.get('name')}: 前门禁止 checkout（原案 §3.2.3）"
                )

    def test_actions_pinned_to_sha(self):
        """外部 action 全钉 commit SHA（仓 sha_pinning_required 口径）"""
        data = _load_frontdoor_workflow()
        for job_name, job in data["jobs"].items():
            for step in job.get("steps", []):
                uses = str(step.get("uses", ""))
                if not uses or uses.startswith("./"):
                    continue
                ref = uses.split("@", 1)[1] if "@" in uses else ""
                assert len(ref) >= 40, (
                    f"{job_name}/{step.get('name')}: 外部 action 须钉 SHA，got: {uses}"
                )

    def test_rejection_codes_enum_present(self):
        """拒绝码枚举 AUTH/RATE/ROLE/GATE/DUP 至少以留痕形式出现在 workflow 内"""
        raw = FRONTDOOR_WORKFLOW.read_text(encoding="utf-8")
        for code in ("AUTH", "RATE", "ROLE", "GATE", "DUP"):
            assert code in raw, f"拒绝码 {code} 必须在前门 workflow 留痕面出现"

    def test_reject_branch_isolated_from_dispatch(self):
        """VAL-FD-102 控制流隔离：拒绝路径（job summary/exit）与 dispatch 步结构分离"""
        data = _load_frontdoor_workflow()
        steps = _frontdoor_steps_by_name(data)
        dispatch_names = [n for n in steps if "dispatch" in n.lower()]
        assert dispatch_names, "前门必须有 dispatch 步"
        for name in dispatch_names:
            step = steps[name]
            run = step.get("run", "")
            summary_lines = [ln for ln in run.splitlines() if "$GITHUB_STEP_SUMMARY" in ln]
            assert not summary_lines or all(
                "reject" in ln.lower() or "拒绝" in ln for ln in summary_lines
            ), f"{name}: dispatch 步不得混入拒绝留痕写面（拒绝与派发须结构隔离）"

    def test_dispatch_uses_repository_dispatch_droid_task(self):
        """归一派发：repository_dispatch[droid-task]，token=DISPATCH_TOKEN"""
        data = _load_frontdoor_workflow()
        raw = FRONTDOOR_WORKFLOW.read_text(encoding="utf-8")
        assert "repository_dispatch" in raw or "gh api repos/*/dispatches" in raw, (
            "前门必须以 repository_dispatch(droid-task) 派发"
        )
        assert "DISPATCH_TOKEN" in raw, "派发 token 必须复用 DISPATCH_TOKEN（零新增密钥）"
        steps = _frontdoor_steps_by_name(data)
        dispatch_runs = " ".join(steps[n].get("run", "") for n in steps if "dispatch" in n.lower())
        assert "droid-task" in dispatch_runs, "dispatch 的 event_type 必须是 droid-task"

    def test_parse_step_consumes_frontdoor_parse_script(self):
        """解析步必须调用 scripts/frontdoor_parse.py（纯函数校验单点）"""
        data = _load_frontdoor_workflow()
        raw = FRONTDOOR_WORKFLOW.read_text(encoding="utf-8")
        assert "frontdoor_parse" in raw, "前门 workflow 必须调用 frontdoor_parse 解析校验"
        del data  # 结构校验已由上面各断言覆盖

    def test_pr_comment_gated_in_parse(self):
        """PR 评论不算 Issue 评论入口：issue 带 pull_request 键 → parse 拒 GATE"""
        mod = _parse_module()
        fixture = _comment_fixture()
        fixture["issue"]["pull_request"] = {"url": "https://api.github.com/repos/o/r/pulls/1"}
        decision = mod.parse_comment(fixture)
        assert _field(decision, "accept") is False
        assert _field(decision, "code") == "GATE"
        assert _field(decision, "gate") == "pr_comment"


class TestFrontdoorWiring:
    """接线级契约：G3 jq 程序原文重放——production 构造的事件形态必须触发 parse 的门。

    背景（scrutiny r1 D1=(a)）：PR 评论排除若只在 parse 有分支、而 workflow 的 G3
    jq 输入不带 pull_request 标记，则生产管线里该分支是死代码。本类以 G3 步的
    jq 程序原文跑真 jq，把 issue_comment[created] 事件的 PR 形态/Issue 形态重放
    成 parse 的输入事件，再喂 CLI 断言最终 Decision——禁子串断言。
    """

    ISSUE_COMMENT_EVENT = {
        "issue": {
            "number": 7,
            "html_url": "https://github.com/o/r/issues/7",
            "pull_request": {"url": "https://api.github.com/repos/o/r/pulls/7"},
        },
        "comment": {
            "id": 4242,
            "body": "@droid developer",
            "user": {"login": "hdot123", "type": "User"},
            "author_association": "MEMBER",
            "html_url": "https://github.com/o/r/issues/7#issuecomment-4242",
        },
        "author_association": "MEMBER",
    }

    @classmethod
    def _run_g3_jq(cls, event: dict) -> str:
        """以 G3 步同参数跑真 jq，产出 parse 输入事件 JSON 文本。

        重放面=生产 run 原文：COMMENT_HAS_PR 派生自事件上下文
        （github.event.issue.pull_request——评论 REST API 响应**不带**该键，现场
        API 实证，不能从 $comment 读）→ FRONTDOOR_INPUT_JQ 程序（$comment_has_pr
        /$pr_marker 经 --argjson 注入）。
        """
        data = _load_frontdoor_workflow()
        steps = _frontdoor_steps_by_name(data)
        parse_step = next((s for s in steps.values() if s.get("id") == "parse"), None)
        assert parse_step is not None, "前门须有 id=parse 的 Gate 3 步"
        program = (parse_step.get("env") or {}).get("FRONTDOOR_INPUT_JQ")
        assert program, "Gate 3 的 jq 程序须单源 FRONTDOOR_INPUT_JQ（接线测试重放对象）"
        run = parse_step.get("run", "")
        assert "COMMENT_HAS_PR" in run, "Gate 3 须从 github.event.issue.pull_request 派生标记"
        assert "pr_marker" in program, "Gate 3 程序须经 $pr_marker 注入事件 PR 对象"
        pr = event["issue"].get("pull_request")
        comment_path = "/tmp/frontdoor-wiring-comment.json"
        history_path = "/tmp/frontdoor-wiring-rate.json"
        Path(comment_path).write_text(json.dumps(event["comment"]), encoding="utf-8")
        Path(history_path).write_text("{}", encoding="utf-8")
        marker = (
            {
                "url": pr.get("url"),
                "html_url": pr.get("html_url"),
                "number": event["issue"]["number"],
            }
            if pr is not None
            else None
        )
        result = subprocess.run(
            [
                "jq",
                "-n",
                "--slurpfile",
                "comment",
                comment_path,
                "--argjson",
                "issue_number",
                str(event["issue"]["number"]),
                "--argjson",
                "comment_has_pr",
                "true" if pr is not None else "false",
                "--argjson",
                "pr_marker",
                json.dumps(marker),
                "--argjson",
                "now",
                "1000000",
                "--slurpfile",
                "rate_history",
                history_path,
                program,
            ],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"G3 jq 程序执行失败：{result.stderr}"
        return result.stdout

    @classmethod
    def _decide(cls, event: dict) -> dict:
        """G3 jq 重放 → parse CLI → 最终 Decision JSON（整条接线）"""
        g3_input = cls._run_g3_jq(event)
        script_path = str(FRONTDOOR_SCRIPT)
        result = subprocess.run(
            [sys.executable, script_path],
            input=g3_input,
            capture_output=True,
            text=True,
        )
        assert result.returncode in (0, 1), f"frontdoor_parse 异常退出：{result.stderr}"
        decision = json.loads(result.stdout)
        assert isinstance(decision, dict) and "accept" in decision, "非法 Decision"
        return decision

    def test_pr_shaped_event_gated_via_production_wiring(self):
        """PR 形事件经 G3 jq 程序原文重放 → GATE 拒（PR 拒收分支生产可达）"""
        decision = self._decide(self.ISSUE_COMMENT_EVENT)
        assert decision["accept"] is False
        assert decision["code"] == "GATE", (
            "PR 形事件经生产 G3 接线后必须 GATE 拒——此前的缺陷形态是 "
            "G3 不传 pull_request 标记导致 parse 的 PR 分支在生产管线不可达"
        )
        assert decision["gate"] == "pr_comment"

    def test_issue_shaped_event_accepted_via_production_wiring(self):
        """Issue 形事件（无 pull_request 键）经 G3 接线 → 受理（老链回归保护）"""
        event = json.loads(json.dumps(self.ISSUE_COMMENT_EVENT))
        del event["issue"]["pull_request"]
        decision = self._decide(event)
        assert decision["accept"] is True
        assert decision["task_id"] == "gh-7-4242"
        assert decision["role"] == "developer"


# ── executor（droid-task.yml）前门新面契约（fd-hat-and-executor 红锚）──


def _executor_steps_by_name() -> dict[str, dict]:
    data = yaml.safe_load(EXECUTOR_WORKFLOW.read_text(encoding="utf-8"))
    steps = data["jobs"]["execute"]["steps"]
    return {s.get("name", ""): s for s in steps}


class TestExecutorFrontdoorContract:
    """droid-task.yml 的新 kind 面：白名单/Build prompt 第三分支/帽子安装步。"""

    def test_validate_payload_whitelist_accepts_frontdoor(self):
        """kind 白名单校验须放行 github-frontdoor"""
        run = _executor_steps_by_name()["Validate payload"]["run"]
        assert "github-frontdoor" in run, "Validate payload 白名单须含 github-frontdoor"

    def test_build_prompt_frontdoor_step_exists(self):
        """Build prompt (github-frontdoor) 步骤存在"""
        assert "Build prompt (github-frontdoor)" in _executor_steps_by_name()

    def test_build_prompt_frontdoor_condition(self):
        """第三分支条件 = kind == 'github-frontdoor' ∧ P8-M3 聚合步 go 链"""
        cond = _executor_steps_by_name()["Build prompt (github-frontdoor)"].get("if", "")
        assert "github.event.client_payload.kind == 'github-frontdoor'" in cond
        assert "steps.gates.outputs.go == 'true'" in cond

    def test_hat_install_step_fail_closed_engine_single_source(self):
        """developer 帽安装步：engine 单源检出 + 缺件 ::error fail-closed（lead.yml 同构）"""
        steps = _executor_steps_by_name()
        install = next((v for v in steps.values() if "developer.md" in str(v.get("run", ""))), None)
        assert install is not None, "执行器须有 developer 帽子安装步"
        run = install["run"]
        assert "::error::" in run, "帽子缺件必须 ::error fail-closed"
        assert "engine/" in run, "帽子源必须是 engine 检出（单源，禁 head 侧覆盖）"
        assert ".github/task/droids/developer.md" in run, "帽子落点 = .github/task/droids/"

    def test_hat_installed_into_runner_droids_dir(self):
        """帽子拷入 target-repo/.factory/droids/（droid exec 项目定义路径）"""
        steps = _executor_steps_by_name()
        install = next((v for v in steps.values() if "developer.md" in str(v.get("run", ""))), None)
        assert ".factory/droids" in install["run"], "帽子必须装进 .factory/droids/"

    def test_role_read_in_frontdoor_prompt_branch(self):
        """前门 Build prompt 分支读取 payload.role（白名单校验在执行器侧纵深防御）"""
        run = _executor_steps_by_name()["Build prompt (github-frontdoor)"]["run"]
        assert "P_ROLE" in run or "role" in run, "前门 prompt 分支必须读取 role 字段"

    def test_source_metadata_never_enter_prompt_face(self):
        """红线：source 块（actor/association）不得进任何 prompt 面（防注入绕白名单）"""
        for name, step in _executor_steps_by_name().items():
            run = str(step.get("run", ""))
            if "prompt" in name.lower() or "droid-prompt" in run:
                assert "author_association" not in run, f"{name}: association 不得进 prompt 面"
                assert "actor" not in run.replace("P_ACTOR_EXIT", ""), (
                    f"{name}: actor 元数据不得进 prompt 面"
                )


class TestFrontdoorM24AcceptMarkFailClosed:
    """P8-M24：G4 双派窗口收窄——👍 受理标记落失败从 warning 升级为可见告警。

    病单形态：Dispatch 步先派发后落 👍，落标记失败仅 ::warning——搜索索引
    延迟窗口内同评论重投无法靠 G4(a) 👍 主锚判 DUP（交活检索 (b) 又因索引
    延迟大概率落空），静默双派。收窄措施：标记写失败 = job 红 + ::error
    留痕（窗口内重投会在 G4(a) 看到 👍 缺失 + 前门 run 红，人工可判重）。
    派发本体已发生，exit 1 不撤单（无法撤），只把「无标记可判重」的事实
    从告警级升到红灯级。
    """

    def test_accept_mark_failure_is_error_not_warning(self):
        """Dispatch 步：👍 写失败必须 ::error 且非零退出（不再 warning+exit 0）"""
        steps = _frontdoor_steps_by_name(_load_frontdoor_workflow())
        dispatch_step = next(
            (s for name, s in steps.items() if name.startswith("Dispatch repository_dispatch")),
            None,
        )
        assert dispatch_step is not None, "前门须有 Dispatch 步"
        run = dispatch_step.get("run", "")
        warning_pos = run.find("::warning::👍")
        error_pos = run.find("::error::👍")
        assert warning_pos == -1, "👍 受理标记写失败不得再用 ::warning（P8-M24 升级为可见告警）"
        assert error_pos != -1, "👍 写失败必须 ::error 留痕（双派窗口收窄）"
        # 失败路径必须非零退出：|| echo warning 形态即静默吞错，禁止
        tail = run[error_pos:]
        assert re.search(r"exit 1", tail), "👍 写失败后必须 exit 1（红灯可见，重投窗口有留痕可判）"

    def test_dispatch_order_dispatch_first_mark_after(self):
        """方向性保持：先派发后落标记（派发失败不留标记，重投安全重试）"""
        steps = _frontdoor_steps_by_name(_load_frontdoor_workflow())
        dispatch_step = next(
            (s for name, s in steps.items() if name.startswith("Dispatch repository_dispatch")),
            None,
        )
        run = dispatch_step.get("run", "")
        dispatch_pos = run.find("dispatches")
        mark_pos = run.find("content=+1")
        assert dispatch_pos != -1 and mark_pos != -1 and dispatch_pos < mark_pos, (
            "派发必须先于 👍 落标记（原案方向性：派发失败可安全重投）"
        )

    def test_dispatch_order_dispatch_first_mark_after(self):
        """方向性保持：先派发后落标记（派发失败不留标记，重投安全重试）"""
        steps = _frontdoor_steps_by_name(_load_frontdoor_workflow())
        dispatch_step = next(
            (s for name, s in steps.items() if name.startswith("Dispatch repository_dispatch")),
            None,
        )
        run = dispatch_step.get("run", "")
        dispatch_pos = run.find("dispatches")
        mark_pos = run.find("content=+1")
        assert dispatch_pos != -1 and mark_pos != -1 and dispatch_pos < mark_pos, (
            "派发必须先于 👍 落标记（原案方向性：派发失败可安全重投）"
        )


class TestFrontdoorH1PayloadStampFace:
    """P8-H1/M2 配套＋A2 密钥分离：前门 payload 构造面为执行器铸造口校验供给 stamp。

    前门是合法铸单方（DISPATCH_STAMP_KEY 持有者，A2 独立验签密钥），payload
    须携带 cast-stamp（HMAC，键=DISPATCH_STAMP_KEY 值经 env 注入），执行器
    Validate 步验签——前门单照常放行，绕前门直铸（无 stamp/错 stamp）与
    持传输 token 自算 stamp 的直派（A2 分离面）均被拒。
    """

    def test_prepare_step_emits_cast_stamp(self):
        """Prepare payload 步：计算 cast-stamp 并写入 payload 或输出"""
        steps = _frontdoor_steps_by_name(_load_frontdoor_workflow())
        prepare = next(
            (s for name, s in steps.items() if name.startswith("Prepare normalized payload")),
            None,
        )
        assert prepare is not None, "前门须有 Prepare payload 步"
        run = prepare.get("run", "")
        assert "hmac" in run.lower(), "Prepare 步必须计算 HMAC cast-stamp"
        assert "DISPATCH_STAMP_KEY" in run or "DISPATCH_STAMP_KEY" in str(prepare.get("env", {})), (
            "stamp 密钥必须来自 DISPATCH_STAMP_KEY（A2 独立验签密钥，经 env 注入，不进命令行 argv）"
        )

    def test_stamp_key_not_transport_token(self):
        """A2 分离红线：前门 stamp 密钥面不得绑定 secrets.DISPATCH_TOKEN。

        Prepare 步的传输面零 DISPATCH_TOKEN 消费（GH_TOKEN 写面在其他步骤）
        ——本步出现 DISPATCH_TOKEN 字面即验签密钥面残留（分离不彻底）。
        """
        steps = _frontdoor_steps_by_name(_load_frontdoor_workflow())
        prepare = next(
            (s for name, s in steps.items() if name.startswith("Prepare normalized payload")),
            None,
        )
        raw = json.dumps({"env": prepare.get("env", {}), "run": prepare.get("run", "")})
        assert "DISPATCH_TOKEN" not in raw, (
            "Prepare 步 stamp 密钥面残留 DISPATCH_TOKEN（A2：传输凭证不作 HMAC 密钥）"
        )
        env = prepare.get("env", {})
        assert env.get("FRONTDOOR_CAST_KEY") == "${{ secrets.DISPATCH_STAMP_KEY }}", (
            f"FRONTDOOR_CAST_KEY 必须绑定 secrets.DISPATCH_STAMP_KEY, got: {env.get('FRONTDOOR_CAST_KEY')!r}"
        )

    def test_stamp_env_not_inline_expression(self):
        """VAL-PILOT-008 同款：stamp 密钥经 env 注入，run 体内联 secrets 表达式违规"""
        steps = _frontdoor_steps_by_name(_load_frontdoor_workflow())
        prepare = next(
            (s for name, s in steps.items() if name.startswith("Prepare normalized payload")),
            None,
        )
        env = prepare.get("env", {})
        stamp_env = next((v for v in env.values() if "DISPATCH_STAMP_KEY" in str(v)), None)
        assert stamp_env is not None, "Prepare 步 env 须注入 DISPATCH_STAMP_KEY 密钥面"
        run = prepare.get("run", "")
        assert "secrets." not in run, "run 体不得内联 secrets.* 表达式（注入面纪律）"


# ── developer 帽子文件契约（fd-hat-and-executor 红锚）────────────────


class TestDeveloperHatContract:
    """developer.md 同构 security-reviewer.md：frontmatter 四键 + 正文三节。"""

    def test_hat_file_exists(self):
        assert DEVELOPER_HAT.is_file(), (
            ".github/task/droids/developer.md 不存在（fd-hat-and-executor 红锚）"
        )

    def test_hat_frontmatter_four_keys(self):
        raw = DEVELOPER_HAT.read_text(encoding="utf-8")
        for key in ("name:", "description:", "model:", "tools:"):
            assert key in raw, f"帽子 frontmatter 缺 {key}"
        assert "model: inherit" in raw, "帽子 model 必须为 inherit（动态路由纪律）"

    def test_hat_body_sections(self):
        raw = DEVELOPER_HAT.read_text(encoding="utf-8")
        assert "边界" in raw, "帽子正文须含不干什么边界节"


# ── role 枚举与帽名册一致性（一期仅 developer 可派）──────────────────


class TestRoleDispatchSurface:
    """role 枚举缝裁决（scrutiny r1 建议，2026-11-06）：一期仅 developer 可派。

    parse 侧接受 tester/fixer 但执行器只装 developer 帽——若放行 tester 单，
    执行器红灯后该评论 👍 已在 → G4 DUP 永拒，标记被烧且不可重试。裁决：
    前门侧将 tester/fixer 以 ROLE 码拒收（二期开放时同步收紧本测试），
    执行器侧保留纵深第二道（两处名册显式互检，防单侧漂移）。
    """

    def test_parse_only_accepts_developer_role(self):
        """tester/fixer 在前门即 ROLE 拒收（标记不被烧，可修正后重试）"""
        mod = _parse_module()
        for role in ("tester", "fixer"):
            decision = mod.parse_comment(_comment_fixture(body=f"@droid {role}"))
            assert _field(decision, "accept") is False, f"{role} 一期不可派（仅 developer）"
            assert _field(decision, "code") == "ROLE"

    def test_parse_role_enum_matches_phase_one(self):
        """parse 侧枚举与一期帽名册一致（developer-only）"""
        mod = _parse_module()
        assert set(mod.VALID_ROLES) == {"developer"}

    def test_frontdoor_role_enum_pins_executor_hat_roster(self):
        """名册互检①：前门 parse 的 VALID_ROLES 必须与执行器白名单一致"""
        mod = _parse_module()
        run = _executor_steps_by_name()["Build prompt (github-frontdoor)"]["run"]
        for role in mod.VALID_ROLES:
            assert f"{role}) ;;" in run or f"{role});;" in run, (
                f"执行器 role 白名单须含前门枚举值 {role}（两处名册互检，防单侧漂移）"
            )

    def test_executor_whitelist_roles_are_all_dispatchable(self):
        """名册互检②：执行器白名单里的每个 role 都须在前门枚举内（无不可达帽）"""
        mod = _parse_module()
        cond = _executor_steps_by_name()["Build prompt (github-frontdoor)"].get("if", "")
        assert "github-frontdoor" in cond
        run = _executor_steps_by_name()["Build prompt (github-frontdoor)"]["run"]
        for allowed in ("developer", "tester", "fixer"):
            if f"{allowed}) ;;" in run or f"{allowed});;" in run:
                assert allowed in mod.VALID_ROLES, (
                    f"执行器白名单含 {allowed} 但前门枚举不含——两处名册不一致"
                )
