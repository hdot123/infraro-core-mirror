"""release-please.yml relock 凭证与韧性守卫契约（刀9 M-REL T2，五锁）

背景：relock 步（INFRA-712）把 uv.lock 回推 Release PR 分支。推送凭证
必须从 checkout 持久化的 GITHUB_TOKEN 切换为 DISPATCH_TOKEN（PAT）——
GITHUB_TOKEN 身份的 push 被 GitHub 递归抑制规则吞掉 pull_request_target
workflow（PR #171 实证：relock 提交上 droid-review check 永久缺失，
Release PR 死锁）。同时 schedule 驱动的 relock 面临瞬时网络抖动（死因码
⑭），fetch/lock 需有界重试，push 因半成功状态风险不得重试（留待下轮
sweep 幂等补偿）。
"""

import re
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
WF_REL = ".github/workflows/release-please.yml"

# 恰 3 次的有界重试循环头（负向先行排除 5 次探测循环 "1 2 3 4 5"）
RETRY_LOOP_RE = re.compile(r"for\s+attempt\s+in\s+1\s+2\s+3(?!\s*4)")


def _load_workflow() -> dict:
    return yaml.safe_load((REPO_ROOT / WF_REL).read_text(encoding="utf-8"))


def _relock_step(wf: dict) -> dict:
    """定位 relock 步：name.lower() 含 'relock'（先例：test_repo_health_check.py:126）。"""
    job = wf["jobs"]["release-please"]
    steps = [s for s in job["steps"] if "relock" in str(s.get("name", "")).lower()]
    assert steps, "relock step (INFRA-712) must exist in release-please.yml"
    return steps[0]


def _relock_run(wf: dict) -> str:
    run = _relock_step(wf).get("run", "")
    assert run, "relock step must carry a run block"
    return run


class TestRelockCredentialBinding:
    """锁①②：relock 步 GH_TOKEN 绑 DISPATCH_TOKEN。"""

    def test_relock_step_located_by_name_contains_relock(self):
        wf = _load_workflow()
        step = _relock_step(wf)
        assert "relock" in str(step.get("name", "")).lower()

    def test_relock_env_gh_token_binds_dispatch_token(self):
        wf = _load_workflow()
        env = _relock_step(wf).get("env", {})
        assert env.get("GH_TOKEN") == "${{ secrets.DISPATCH_TOKEN }}", (
            f"relock 步 GH_TOKEN 必须绑定 secrets.DISPATCH_TOKEN; got {env}"
        )


class TestReleasePleaseActionToken:
    """锁③：release-please-action 步 with.token == DISPATCH_TOKEN 且 ≠ GITHUB_TOKEN。"""

    def test_action_step_uses_dispatch_token_not_github_token(self):
        wf = _load_workflow()
        job = wf["jobs"]["release-please"]
        action_steps = [
            s for s in job["steps"] if "release-please-action" in str(s.get("uses", ""))
        ]
        assert action_steps, "release-please-action step must exist"
        token = action_steps[0].get("with", {}).get("token")
        assert token == "${{ secrets.DISPATCH_TOKEN }}", (
            f"release-please-action token 必须为 secrets.DISPATCH_TOKEN; got {token!r}"
        )
        assert "GITHUB_TOKEN" not in str(token), (
            "release-please-action 不得退回 GITHUB_TOKEN（PAT 身份链路）"
        )


class TestCredentialSwitchOrder:
    """锁④：unset extraheader → gh auth setup-git → git push 位置严格递增。"""

    def test_credential_switch_order_strictly_increasing(self):
        wf = _load_workflow()
        run = _relock_run(wf)
        unset_pos = run.find("unset-all http.https://github.com/.extraheader")
        setup_pos = run.find("gh auth setup-git")
        push_pos = run.find('git push origin "$BRANCH"')
        assert unset_pos != -1, (
            "relock run 必须含 unset-all http.https://github.com/.extraheader"
            "（剥离 checkout 持久化 GITHUB_TOKEN）"
        )
        assert setup_pos != -1, "relock run 必须含 gh auth setup-git（挂 PAT credential helper）"
        assert push_pos != -1, "relock run 必须含 git push"
        assert unset_pos < setup_pos < push_pos, (
            f"凭证切换顺序必须严格递增 unset({unset_pos}) < setup-git({setup_pos}) "
            f"< push({push_pos})——顺序颠倒会把 GITHUB_TOKEN 身份带进 push"
        )


class TestRelockResilienceShape:
    """锁⑤：S5 重试形状——fetch/lock 各 3 次有界重试＋sleep 15 退避＋job 级
    timeout-minutes: 30；git push 无重试包裹。"""

    def test_job_level_timeout_minutes_30(self):
        wf = _load_workflow()
        timeout = wf["jobs"]["release-please"].get("timeout-minutes")
        assert timeout == 30, (
            f"release-please job 必须挂 job 级 timeout-minutes: 30; got {timeout!r}"
        )

    def test_fetch_and_lock_each_have_bounded_retry(self):
        wf = _load_workflow()
        run = _relock_run(wf)
        lines = run.splitlines()

        def _retry_window(cmd_fragment: str) -> str:
            """定位命令所在行，向上找最近的 for attempt 循环头，截取循环体。"""
            for idx, line in enumerate(lines):
                if cmd_fragment in line:
                    for back in range(idx, -1, -1):
                        m = RETRY_LOOP_RE.search(lines[back])
                        if m:
                            # 循环体＝循环头之后到该命令行（含）——断言命令被循环包裹
                            return "\n".join(lines[back : idx + 1])
                    return "\n".join(lines[: idx + 1])
            return ""

        fetch_window = _retry_window('git fetch origin "$BRANCH":"$BRANCH"')
        assert fetch_window and RETRY_LOOP_RE.search(fetch_window), (
            'git fetch origin "$BRANCH":"$BRANCH" 必须被 3 次有界重试循环包裹'
            "（for attempt in 1 2 3）"
        )

        lock_window = _retry_window("env -u UV_CACHE_DIR uv lock")
        assert lock_window and RETRY_LOOP_RE.search(lock_window), (
            "env -u UV_CACHE_DIR uv lock 必须被 3 次有界重试循环包裹（for attempt in 1 2 3）"
        )

    def test_retry_loops_carry_sleep_15_backoff(self):
        wf = _load_workflow()
        run = _relock_run(wf)
        loops = RETRY_LOOP_RE.findall(run)
        assert len(loops) >= 2, (
            f"relock run 至少两个 3 次重试循环（fetch/lock 各一）; got {len(loops)}"
        )
        assert "sleep 15" in run, "重试循环必须带 sleep 15 退避"

    def test_git_push_not_wrapped_in_retry(self):
        """push 行不得被任何重试循环包裹（半成功状态风险，失败留下轮 sweep 补偿）。"""
        wf = _load_workflow()
        run = _relock_run(wf)
        lines = run.splitlines()
        push_idx = next(
            (i for i, ln in enumerate(lines) if 'git push origin "$BRANCH"' in ln), None
        )
        assert push_idx is not None, "git push 行必须在场"
        # 向上扫描：push 之前最近的 for attempt 循环头与对应的 done 边界。
        # 由于 shell 无结构化作用域，取保守口径：push 行与上方最近的循环头
        # 之间必须存在 done（循环已闭合），否则视为 push 落在循环体内。
        loop_head_idxs = [i for i, ln in enumerate(lines) if RETRY_LOOP_RE.search(ln)]
        heads_before_push = [i for i in loop_head_idxs if i < push_idx]
        assert heads_before_push, "重试循环必须在场（fetch/lock），push 在其后"
        nearest_head = heads_before_push[-1]
        done_positions = [
            i
            for i, ln in enumerate(lines[nearest_head + 1 : push_idx], start=nearest_head + 1)
            if ln.strip() == "done"
        ]
        assert done_positions, (
            f"git push 行（L{push_idx}）不得落在重试循环体内——最近循环头"
            f"（L{nearest_head}）与 push 之间必须存在闭合的 done"
        )
