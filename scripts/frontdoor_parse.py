#!/usr/bin/env python3
"""前门解析校验（刀0.6）——issue_comment 事件 JSON → 受理/拒绝 Decision 纯函数。

原案 §3.2/§3.3/§4.1；拒绝路径全部 fail-closed，非命令评论静默忽略（不拒绝、
不留痕）。本模块零 IO 副作用：不读仓、不 checkout、不执行评论内容——只做
字符串解析与门禁判定（fork 零暴露，原案 §3.2.3）。

门序（任一不满足即拒，枚举码见 REJECT_CODES）：
1. GATE  PR 评论不算入口（issue 带 pull_request 键即拒，D1=(a) 触发面裁定）；
2. AUTH  author_association ∈ {OWNER, MEMBER, COLLABORATOR}——只认 GitHub API
   返回的 association 字段，永不认正文自述（原案 §3.2.1）；
3. AUTH  机器人账号永不受理：``[bot]``/``-bot`` 后缀或 user.type=Bot（回链防环）；
4. ROLE/忽略  首行命令语法 `@droid <role> [-- 说明]`（D2=(a)）：剥掉代码围栏与
   引用块后仍须位于首行；role 缺省 developer；一期仅 developer 可派（tester/
   fixer → ROLE 拒收，枚举缝裁决见 VALID_ROLES 注）；``@droid <词>`` 词不在
   枚举 → ROLE；首行不是命令 → 静默忽略（accept=False 且 code=None）；
5. GATE  缺 issue number / comment id → 无法构成幂等键，结构拒；
6. RATE  单作者滑窗限流：10 分钟内最多受理 3 单（估计建议值常量化），只数受理，
   拒绝与非命令不占额度（原案 §3.2.4）。

幂等键：task_id = gh-<issue_number>-<comment_id>；comment id 全局唯一且不可变，
同一评论重复投递/人工重跑前门 → task_id 恒定（原案 §3.3）。

CLI（供 droid-frontdoor.yml workflow 步调用）::

    echo '<issue_comment 事件 JSON>' | python3 scripts/frontdoor_parse.py

stdout 输出 Decision JSON；exit 0=受理（可 dispatch），1=拒绝/忽略/输入不合法。
输入可选键：``now``（浮点秒，回放/测试锚定）、``rate_history``
（``{login: [ts, ...]}``——前门 workflow 从 GitHub API 汇总近窗受理记录后种入限流窗，
因为每次 run 都是独立进程，进程内滑窗天然不含历史）。

GATE/DUP 中「在飞闸、幂等重投」两道由前门 workflow 结合执行器现场判定，本纯函数
只提供 PR 评论与结构两类 GATE 判定；原案 §3.2.5 的 LINEAR 码随老 kind 停收裁撤
（直狠版裁定 2026-11-06），不入本枚举。
"""

from __future__ import annotations

import json
import sys
import time
from collections import deque
from dataclasses import dataclass
from typing import Any

# ── 常量（阈值为原案估计建议值，拍板调整只改这里）─────────────────────────

COMMAND_TOKEN = "@droid"
DEFAULT_ROLE = "developer"
# 一期仅 developer 可派：执行器帽名册一期只有 developer（原案 §4.1 首批交付），
# tester/fixer 在前门以 ROLE 拒收——放行会「门前受理+烧 👍 受理标记→执行器红灯+G4
# DUP 永拒」，标记不可重试（scrutiny r1 role 枚举缝裁决 2026-11-06）。二期扩帽时
# 同步放开本枚举并收紧 tests/test_frontdoor_parse.py::TestRoleDispatchSurface。
VALID_ROLES: tuple[str, ...] = ("developer",)
AUTHOR_ASSOCIATION_ALLOWLIST: tuple[str, ...] = ("OWNER", "MEMBER", "COLLABORATOR")
RATE_WINDOW_SECONDS = 600
RATE_MAX_ACCEPTS_PER_WINDOW = 3
REJECT_CODES: tuple[str, ...] = ("AUTH", "RATE", "ROLE", "GATE", "DUP")


@dataclass(frozen=True)
class Decision:
    """受理/拒绝判定（字段名即 workflow 与 job summary 留痕契约，缺省项落 null）。"""

    accept: bool
    code: str | None = None
    task_id: str | None = None
    role: str | None = None
    command_line: str | None = None
    actor: str | None = None
    gate: str | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "accept": self.accept,
            "code": self.code,
            "task_id": self.task_id,
            "role": self.role,
            "command_line": self.command_line,
            "actor": self.actor,
            "gate": self.gate,
            "reason": self.reason,
        }


class RateLimitState:
    """单作者受理滑窗（进程内状态；跨 run 历史由 workflow 经 CLI 种入）。"""

    def __init__(
        self,
        window_seconds: int = RATE_WINDOW_SECONDS,
        max_accepts: int = RATE_MAX_ACCEPTS_PER_WINDOW,
    ) -> None:
        self.window_seconds = window_seconds
        self.max_accepts = max_accepts
        self._history: dict[str, deque[float]] = {}

    def _bucket(self, actor: str) -> deque[float]:
        return self._history.setdefault(actor, deque())

    def prune(self, actor: str, now: float) -> None:
        bucket = self._bucket(actor)
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def count(self, actor: str) -> int:
        return len(self._bucket(actor))

    def record(self, actor: str, now: float) -> None:
        self._bucket(actor).append(float(now))

    def seed(self, actor: str, timestamps: list[float]) -> None:
        bucket = self._bucket(actor)
        bucket.extend(float(ts) for ts in timestamps)
        # prune 依赖时间序（队首最旧），种子无序时排序保证滑窗语义正确
        self._history[actor] = deque(sorted(bucket))


def parse_comment(
    event: dict[str, Any],
    rate_state: RateLimitState | None = None,
    now: float | None = None,
) -> Decision:
    """issue_comment 事件 JSON → Decision（纯函数，门序见模块 docstring）。

    ``event`` 形态=GitHub issue_comment 事件子集：issue.number / comment.id /
    comment.body / comment.user.login / comment.user.type / author_association
    （association 事件里在 comment 层，测试 fixture 在顶层——两形态都认，缺省
    NONE 走 fail-closed）。``rate_state``/``now`` 供测试与 workflow 注入滑窗状态
    与时钟；缺省各用独立空窗与 time.time()。
    """
    comment = event.get("comment") or {}
    issue = event.get("issue") or {}
    user = comment.get("user") or {}
    actor = str(user.get("login") or "")
    user_type = str(user.get("type") or "")
    association = str(
        comment.get("author_association") or event.get("author_association") or "NONE"
    ).upper()
    issue_number = issue.get("number")
    comment_id = comment.get("id")
    task_id = (
        f"gh-{issue_number}-{comment_id}" if _is_int(issue_number) and _is_int(comment_id) else None
    )

    if isinstance(issue, dict) and issue.get("pull_request"):
        return _reject(
            "GATE",
            task_id=task_id,
            actor=actor,
            gate="pr_comment",
            reason="issue_comment 落在 PR 上，非一期入口（D1=(a)）",
        )
    if association not in AUTHOR_ASSOCIATION_ALLOWLIST:
        return _reject(
            "AUTH",
            task_id=task_id,
            actor=actor,
            gate="author_allowlist",
            reason=f"author_association={association or 'MISSING'} 不在白名单",
        )
    if _is_bot_account(actor, user_type):
        return _reject(
            "AUTH",
            task_id=task_id,
            actor=actor,
            gate="bot_reject",
            reason="机器人账号永不受理（回链防环）",
        )

    line = _first_meaningful_line(str(comment.get("body") or ""))
    parts = line.split() if line else []
    if not parts or parts[0] != COMMAND_TOKEN:
        return Decision(
            accept=False,
            code=None,
            task_id=task_id,
            role=None,
            command_line=None,
            actor=actor,
            gate="command_format",
            reason="首行非命令，按普通评论忽略",
        )
    role, tail_ok = _split_command(parts)
    if role is None:
        return _reject(
            "ROLE",
            task_id=task_id,
            actor=actor,
            gate="role",
            reason=f"role '{parts[1]}' 不在枚举 {list(VALID_ROLES)}",
            command_line=line,
        )
    if not tail_ok:
        return Decision(
            accept=False,
            code=None,
            task_id=task_id,
            role=None,
            command_line=None,
            actor=actor,
            gate="command_format",
            reason="role 后须接 '-- 说明' 或行尾",
        )
    if task_id is None:
        return _reject(
            "GATE",
            task_id=None,
            actor=actor,
            gate="task_id",
            reason="缺 issue number / comment id，无法构成幂等键",
        )

    state = rate_state if rate_state is not None else RateLimitState()
    now_ts = float(now) if now is not None else time.time()
    state.prune(actor, now_ts)
    if state.count(actor) >= state.max_accepts:
        return _reject(
            "RATE",
            task_id=task_id,
            actor=actor,
            gate="rate_limit",
            reason=f"作者 {actor} 窗口内受理已达 {state.max_accepts} 单上限",
            command_line=line,
            role=role,
        )
    state.record(actor, now_ts)
    return Decision(
        accept=True,
        code=None,
        task_id=task_id,
        role=role,
        command_line=line,
        actor=actor,
        gate=None,
        reason=None,
    )


def main() -> int:
    """CLI 入口：stdin 事件 JSON → stdout Decision JSON；exit 0 受理 / 1 其余。"""
    if sys.stdin is None or sys.stdin.isatty():
        print(
            "usage: echo '<issue_comment 事件 JSON>' | python3 scripts/frontdoor_parse.py",
            file=sys.stderr,
        )
        return 1
    try:
        event = json.loads(sys.stdin.read())
    except ValueError:
        event = None
    if not isinstance(event, dict):
        decision = Decision(
            accept=False,
            code="GATE",
            gate="input",
            reason="事件 JSON 解析失败或不是 object（fail-closed）",
        )
    else:
        state = RateLimitState()
        history = event.get("rate_history")
        if isinstance(history, dict):
            for login, stamps in history.items():
                if isinstance(stamps, list):
                    state.seed(str(login), stamps)
        now = event.get("now")
        decision = parse_comment(
            event,
            rate_state=state,
            now=float(now) if isinstance(now, (int, float)) and not isinstance(now, bool) else None,
        )
    print(json.dumps(decision.to_dict(), ensure_ascii=False))
    return 0 if decision.accept else 1


def _reject(
    code: str,
    *,
    task_id: str | None,
    actor: str,
    gate: str,
    reason: str,
    command_line: str | None = None,
    role: str | None = None,
) -> Decision:
    if code not in REJECT_CODES:
        raise ValueError(f"未知拒绝码 {code}，枚举见 REJECT_CODES")
    return Decision(
        accept=False,
        code=code,
        task_id=task_id,
        role=role,
        command_line=command_line,
        actor=actor,
        gate=gate,
        reason=reason,
    )


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_bot_account(login: str, user_type: str) -> bool:
    """``[bot]``/``-bot`` 后缀精确匹配——'notabot' 这类含 bot 子串的真人不受影响。"""
    lowered = (login or "").lower()
    return user_type.lower() == "bot" or lowered.endswith("[bot]") or lowered.endswith("-bot")


def _first_meaningful_line(body: str) -> str | None:
    """剥掉代码围栏与引用块后的首个非空行；整篇只剩围栏/引用 → None。

    引用块整行丢弃（``>`` 开头）——引用他人的 @droid 不是本作者的命令；
    代码围栏整段丢弃——围栏内的 @droid 是示例文本不是命令（原案 §3.2.2）。
    """
    in_fence = False
    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not line or line.startswith(">"):
            continue
        return line
    return None


def _split_command(parts: list[str]) -> tuple[str | None, bool]:
    """`@droid <role> [-- 说明]` 拆分 → (role, tail_ok)。

    role=None：第二个词不在枚举（ROLE 拒，原案「格式合法但角色非法」）；
    tail_ok=False：role 后跟了不以 ``--`` 开头的散词——首行不匹配语法，
    按非命令忽略（原案 §3.2.2）。
    """
    if len(parts) == 1:
        return DEFAULT_ROLE, True
    second = parts[1]
    if second == "--":
        return DEFAULT_ROLE, True
    if second not in VALID_ROLES:
        return None, True
    if len(parts) == 2 or parts[2] == "--":
        return second, True
    return second, False


# CLI 门控：主流程只认 __main__ 形态；tests 经 script_module_helpers.load_script_module
# 以模块名 frontdoor_parse_under_test 导入本文件（该名即 test_frontdoor_parse.py 的
# _MODULE_NAME），测试导入不得触发 stdin 主流程。
if __name__ == "__main__":
    raise SystemExit(main())
