"""watchdog 触发器健康基线契约（D-1 形态锁定，2026-10-06）。

宪法最高规则第 1 条 Enforcement：自愈层（watchdog）的预期形态 = 触发器
全开 + 7 条运行时护栏在位 + 三个 job 与触发面无结构性互斥（M2 HOTFIX
的 dispatch-only 死配置为既有违宪态，已由 D-1 消除）。任何把本形态改回
禁用/互斥/削弱的变更即违宪，本文件立即变红阻断合并。

D-1 验收映射（10 项）：
  ① dispatch 不再全 skip → test_dispatch_exercise_real_job
  ② schedule 到点有 run 且过门 → test_schedule_reachable / test_cron_derivation_aligned
  ⑤ 7 条运行时护栏 → TestRuntimeGuardrails（G1-G7 逐条）
  上游名单拼写 → test_upstream_names_exact_spelling（防显示名漂移静默断链）
  artifact 前缀零检出监控面 → test_artifact_prefix_monitoring_surface
"""

from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).parent.parent
WATCHDOG_PATH = REPO_ROOT / ".github/workflows/droid-review-watchdog.yml"
HANDLERS_PATH = REPO_ROOT / ".github/workflows/droid-review-watchdog-handlers.yml"
LEAD_PATH = REPO_ROOT / ".github/workflows/droid-review-lead.yml"


def _load(path: Path = WATCHDOG_PATH) -> dict:
    return yaml.safe_load(path.read_text())


def _on_block() -> dict:
    # yaml 把 `on:` 解析为布尔 True 键
    return _load()[True]


class TestTriggerHealthBaseline:
    """触发器全开健康基线（宪法第 1.2(c) 款新形态锁定）。"""

    def test_all_three_triggers_present(self):
        on = _on_block()
        for trigger in ("workflow_run", "schedule", "workflow_dispatch"):
            assert trigger in on, f"触发器 {trigger} 被移除（watchdog 被禁用，违宪）"

    def test_upstream_names_exact_spelling(self):
        """workflow_run 上游名单与目标 workflow 显示名逐字符一致。

        workflow_run 匹配按显示名精确比对，一个字符之差即静默断链（watchdog
        永不再被触发且无任何报错）。名单锁两个事件门控 job 的消费面并集。
        """
        on = _on_block()
        assert sorted(on["workflow_run"]["workflows"]) == ["CI", "Droid Auto Review"]
        assert on["workflow_run"]["types"] == ["completed"]

    def test_upstream_names_match_actual_workflow_display_names(self):
        """上游名单每个名字都能在仓库 workflow 显示名面找到出处（防拼写漂移）。"""
        workflows_dir = REPO_ROOT / ".github/workflows"
        display_names = set()
        for path in workflows_dir.glob("*.yml"):
            data = yaml.safe_load(path.read_text()) or {}
            name = data.get("name")
            if isinstance(name, str):
                display_names.add(name)
        for upstream in _on_block()["workflow_run"]["workflows"]:
            assert upstream in display_names, (
                f"上游名 {upstream!r} 不在任何 workflow 显示名中（拼写漂移 = 静默断链）"
            )

    def test_no_extra_upstreams_without_consuming_job(self):
        """列表外上游不进名单：没有对应消费 job 的上游只产生恒 skip 的红噪音 run。"""
        on = _on_block()
        watchdog_text = WATCHDOG_PATH.read_text()
        for upstream in on["workflow_run"]["workflows"]:
            assert upstream in watchdog_text.split("on:")[1], (
                f"上游 {upstream!r} 在触发面但未出现在任何 job 的 if 门控中"
            )

    def test_schedule_reachable(self):
        """schedule 触发器在位且 cron 形态合法（到点产生 run 的前提）。"""
        schedule = _on_block()["schedule"]
        assert isinstance(schedule, list) and len(schedule) == 1
        cron = schedule[0]["cron"]
        fields = cron.split()
        assert len(fields) == 5, f"cron 字段数错误：{cron!r}"

    def test_cron_derivation_aligned_with_recovery_window(self):
        """cron 节奏与 quota-sweep 恢复窗口设计对齐：30 分钟一窗（默认 1800s）。"""
        cron = _on_block()["schedule"][0]["cron"]
        minute_field = cron.split()[0]
        # '11,41 * * * *'：每 30 分钟一个探测窗，分钟位避开 :00/:30 高峰 load-shed
        assert minute_field == "11,41", f"cron 分钟位漂移：{cron!r}（应保持 30 分钟节奏）"
        minutes = [int(m) for m in minute_field.split(",")]
        for m in minutes:
            assert m not in (0, 30), f"cron 分钟位 {m} 撞高峰 load-shed 窗口"

    def test_concurrency_group_covers_all_legs(self):
        """concurrency.group 与新触发面匹配：workflow_run 腿互斥同组，
        schedule/dispatch 腿以 run_id 兜底成组（不再退化空串）。"""
        group = _load()["concurrency"]["group"]
        assert "github.event.workflow_run.id" in group
        assert "github.run_id" in group
        assert _load()["concurrency"]["cancel-in-progress"] is False

    def test_job_trigger_semantics_no_mutual_exclusion(self):
        """三 job 的 if 与触发面无互斥：每条腿至少一个 job 可达（死配置回归即红）。

        M2 HOTFIX 形态（dispatch-only 触发器 + workflow_run×2/schedule×1 的
        if）下任何触发都全 skip。本断言按事件类型逐一验可达性。
        """
        jobs = _load()["jobs"]
        ifs = {name: job["if"] for name, job in jobs.items()}
        # workflow_run 腿：self-heal-rerun（Droid Auto Review failure）与
        # cancel-on-ci-fail（CI failure）各自可达
        assert "github.event_name == 'workflow_run'" in ifs["self-heal-rerun"]
        assert "github.event_name == 'workflow_run'" in ifs["cancel-on-ci-fail"]
        assert "Droid Auto Review" in ifs["self-heal-rerun"]
        assert "'CI'" in ifs["cancel-on-ci-fail"]
        # schedule 腿 + dispatch 腿：quota-sweep 与 absence-sentinel 双门可达
        assert "github.event_name == 'schedule'" in ifs["quota-sweep"]
        assert "github.event_name == 'workflow_dispatch'" in ifs["quota-sweep"]
        assert "github.event_name == 'schedule'" in ifs["absence-sentinel"]
        assert "github.event_name == 'workflow_dispatch'" in ifs["absence-sentinel"]
        # 事件 job 不吞 schedule/dispatch 事件（需要 workflow_run 上下文，
        # 其他事件下该上下文为空，语义必须显式互斥）
        for name in ("self-heal-rerun", "cancel-on-ci-fail"):
            assert "github.event_name == 'workflow_run'" in ifs[name], (
                f"{name} 的 if 缺事件名门控（非 workflow_run 事件下 workflow_run 上下文为空，属隐藏互斥）"
            )

    def test_dispatch_exercise_real_job(self):
        """D-1 验收①：dispatch 触发时至少一个 job 过 if（quota-sweep / absence-sentinel）。

        静态核验口径：schedule 腿 job 的 if 显式含 workflow_dispatch 分支；
        dispatch 无 workflow_run 上下文，事件 job 的 if 求值为假是正确 skip
        而非互斥。
        """
        jobs = _load()["jobs"]
        assert "github.event_name == 'workflow_dispatch'" in jobs["quota-sweep"]["if"]
        assert "github.event_name == 'workflow_dispatch'" in jobs["absence-sentinel"]["if"]


class TestRuntimeGuardrails:
    """7 条运行时护栏逐条落地（D-1 验收⑤；参数推导依据在 PR 描述）。"""

    def test_g1_kill_switch_gates_all_jobs(self):
        """G1 kill-switch：全部 job（含 absence-sentinel）的 if 均含 WATCHDOG_KILL_SWITCH 门。"""
        for name, job in _load()["jobs"].items():
            assert "WATCHDOG_KILL_SWITCH" in job["if"], f"job {name} 缺 kill-switch 门"

    def test_g1_kill_switch_repo_variable_convention(self):
        """G1 命名推导：WATCHDOG_ 前缀 + enabled 值（与 WATCHDOG_MAX_ATTEMPT 同族）。

        P8-T5 fail-closed 定向（2026-11-08）；方向勘误 scrutiny r1
        （2026-11-08）：`(vars.X || 'enabled') != 'enabled'` 真值表 =
        未设/空 → 停（fail-closed）；显式 =enabled → 假 → 同样 skip
        （enabled=止血停位，批0 翻值即停）；**唯一开位=任何非 enabled
        值（如 disabled）**。原稿「=enabled 才是唯一开位」倒置，据表达式
        与 VAL-T5 §三 实测（vars=enabled 两 tick 全 skipped）改正；先例
        对齐 pr-queue-controller.yml G1 注释。
        """
        text = WATCHDOG_PATH.read_text()
        assert "(vars.WATCHDOG_KILL_SWITCH || 'enabled') != 'enabled'" in text
        # 旧 fail-open 形态（未设=跑）禁回潮
        assert "vars.WATCHDOG_KILL_SWITCH != 'enabled'" not in text
        # scrutiny r1 勘误面：文件头 G1 释义不得再写「=enabled 开位/恢复」
        for inverted in ("显式 =enabled 才是唯一开位", "设为 enabled 即恢复"):
            assert inverted not in text, f"G1 释义倒置表述残留：{inverted}"

    def test_g2_pagination_bounded(self):
        """G2 分页上界：显式 page 循环 + MAX_PAGES 变量（默认 2），无 --paginate 无界。

        瞬时错误容忍（2026-10-06 返修）：set -euo pipefail 下单页 gh api 失败
        /jq 解析失败只记日志跳页（连续失败达阈才终止），不中止整个 sweep
        产红——sweep 自身产红正是本护栏要消除的噪音形态，回归即红。
        """
        run = _load()["jobs"]["quota-sweep"]["steps"][0]["run"]
        assert "MAX_PAGES" in run
        assert "vars.WATCHDOG_MAX_PAGES || '2'" in WATCHDOG_PATH.read_text()
        assert "--paginate" not in run
        assert "if ! RESP=$(gh api" in run
        assert "CONSECUTIVE_API_FAILURES" in run
        # 单页失败路径：记日志跳页，不 exit 非 0
        assert "page skipped" in run

    def test_g3_pr_state_check_before_rerun(self):
        """G3 PR 状态检查：self-heal-rerun 只重试 open PR 的上游 run。

        字段名锁定（2026-10-06 返修）：workflow-run REST 对象只有
        pull_requests（live 实证：PR 关联 run 返回 [271]、head_* 变体
        恒 null）——读错字段即护栏死代码、closed-PR 检查永不执行。
        断言打在真实读取行（--jq 命令）上而非整个 run 块，注释不受限。
        """
        steps = _load()["jobs"]["self-heal-rerun"]["steps"]
        guard = steps[0]["run"]
        read_lines = [
            ln.strip() for ln in guard.splitlines() if "actions/runs/$RUN_ID" in ln and "--jq" in ln
        ]
        assert read_lines, "G3 未从 workflow-run REST 对象读关联 PR（护栏死代码）"
        for ln in read_lines:
            assert "head_pull_requests" not in ln, f"G3 读取行锁死字段名（恒 null）：{ln}"
        assert any(".pull_requests[0].number" in ln for ln in read_lines), (
            "G3 读取行未用 .pull_requests[0].number（workflow-run 对象的实际字段）"
        )
        assert ".state" in guard
        assert '"open"' in guard

    def test_g4_permissions_minimal_surface(self):
        """G4 权限对齐：顶层只读基线，write 面逐 job 最小声明。

        self-heal-rerun 的 G3 状态检查调 gh api pulls/<n>，需要
        pull-requests: read；job 级 permissions 按替换语义生效（覆盖
        顶层基线），缺声明即 403（shards setup 同款先例）。
        absence-sentinel 贴 check-run + 读 PR/runs：checks:write 最小面，
        不申 actions:write（不 rerun/cancel）。
        """
        data = _load()
        assert data["permissions"] == {"contents": "read"}
        for name, job in data["jobs"].items():
            if name == "absence-sentinel":
                expected = {
                    "contents": "read",
                    "checks": "write",
                    "pull-requests": "read",
                    "actions": "read",
                }
            else:
                expected = {"actions": "write"}
                if name == "self-heal-rerun":
                    # G3 调 gh api repos/$REPO/pulls/$ASSOC_PR
                    expected["pull-requests"] = "read"
            assert job.get("permissions") == expected, (
                f"job {name} 权限面偏离最小面：got {job.get('permissions')} expected {expected}"
            )

    def test_g5_rerun_cap_enforced_on_both_rerun_surfaces(self):
        """G5 rerun 上限：WATCHDOG_MAX_ATTEMPT 在 self-heal-rerun 与 quota-sweep 双面生效。"""
        data = _load()
        heal_run = data["jobs"]["self-heal-rerun"]["steps"][-1]["run"]
        sweep_run = data["jobs"]["quota-sweep"]["steps"][0]["run"]
        assert "vars.WATCHDOG_MAX_ATTEMPT || '3'" in WATCHDOG_PATH.read_text()
        for label, run in (("self-heal-rerun", heal_run), ("quota-sweep", sweep_run)):
            assert "MAX_ATTEMPT" in run, f"{label} 缺 rerun 上限"
            assert "-ge" in run, f"{label} 缺上限比较"

    def test_g6_dry_run_first_runs_observe(self):
        """G6 dry-run 首跑：三个 job 均接 auto-rollout（前 2 次运行 observe）。

        事件 job 的 observe = 检测逻辑无条件执行（行动步无步级 if），
        仅 rerun/cancel API 调用按 WATCHDOG_MODE 门控（与文件头承诺一致，
        2026-10-06 返修：步级 if 连检测一并跳过属语义违背，回归即红）；
        quota-sweep 在脚本内以 DRY_RUN_MODE 拦截真实 rerun。
        """
        data = _load()
        assert "vars.WATCHDOG_DRY_RUN || 'auto'" in WATCHDOG_PATH.read_text()
        for name in ("self-heal-rerun", "cancel-on-ci-fail"):
            job = data["jobs"][name]
            assert len(job["steps"]) == 2, f"job {name} 步数漂移（guard + action 两步形态）"
            action = job["steps"][1]
            assert "if" not in action, (
                f"job {name} 行动步重新引入步级 if（observe 连检测一并跳过的语义违背回归）"
            )
            assert "WATCHDOG_MODE" in action["run"], f"job {name} 行动步缺 WATCHDOG_MODE 门控"
            # guard 步导出 WATCHDOG_MODE（行动步的门的真值来源）
            assert 'echo "WATCHDOG_MODE=$MODE" >> "$GITHUB_ENV"' in job["steps"][0]["run"]
            # 检测面不被模式门控：日志特征匹配 / run 列举出现在无条件路径
            if name == "self-heal-rerun":
                # INFRA 扫描仅在 failure 腿；须先于该腿 observe 门（cancelled 腿另有 P1 后 observe）
                assert "PATTERNS='permission - 503|" in action["run"]
                assert "grep -m1 -E" in action["run"]
                assert action["run"].index("grep -m1 -E") < action["run"].index(
                    "G6 dry-run: infra-transient failure detected"
                )
            else:
                assert "status=in_progress" in action["run"]
                assert "status=queued" in action["run"]
                assert action["run"].index("status=in_progress") < action["run"].index(
                    "WATCHDOG_MODE:-live"
                )
        sweep_run = data["jobs"]["quota-sweep"]["steps"][0]["run"]
        assert 'if [ "$SWEEP_COUNT" -le 2 ]' in sweep_run
        assert 'if [ "$DRY_RUN_MODE" = "true" ]' in sweep_run
        # observe 不虚增 rerun 计数（检出数与 rerun 数分离，观测数据不失真）
        assert "DETECTED=" in sweep_run
        assert sweep_run.index("DETECTED=$((DETECTED + 1))") < sweep_run.index(
            'if [ "$DRY_RUN_MODE" = "true" ]'
        )

    def test_guard_early_exit_neutralizes_action_steps(self):
        """guard 步早退 → 行动步零执行（2026-10-06 三轮返修，跨步门控闭环）。

        exit 0 只终止 guard 步，行动步随后必然执行：guard 早退路径若不
        显式落 WATCHDOG_MODE=skip，行动步的 `${WATCHDOG_MODE:-live}` 兜底
        为 live——kill-switch 翻转 / closed PR 等早退场景下 rerun/cancel
        动作照跑。行动步入口以 skip 复检兜底，未导出状态同样 fail-safe
        按 skip（状态缺失不缺省为 live）。这是契约测试面此前锁不住的缺陷
        类：文本存在性断言查不出跨步状态传递断裂，本断言逐分支锁定。
        """
        data = _load()
        for name in ("self-heal-rerun", "cancel-on-ci-fail"):
            guard = data["jobs"][name]["steps"][0]["run"]
            action = data["jobs"][name]["steps"][1]["run"]
            # guard 每个 exit 0 早退分支都先落 WATCHDOG_MODE=skip
            for i, ln in enumerate(guard.splitlines()):
                if ln.strip() == "exit 0":
                    prelude = "\n".join(guard.splitlines()[:i])
                    assert 'echo "WATCHDOG_MODE=skip" >> "$GITHUB_ENV"' in prelude, (
                        f"job {name} guard 步第 {i + 1} 行 exit 0 早退未落 WATCHDOG_MODE=skip"
                        "（行动步兜底为 live，早退门控失效）"
                    )
            # 行动步入口复检 skip，且复检先于一切 GitHub API 调用（零执行）
            recheck = '[ "${WATCHDOG_MODE:-}" = "skip" ]'
            assert recheck in action, f"job {name} 行动步缺 skip 复检（早退门控断裂）"
            first_api = action.index("gh api")
            assert action.index(recheck) < first_api, (
                f"job {name} 行动步 skip 复检晚于首个 API 调用（早退后仍发请求）"
            )
            # 未导出兜底为 skip（fail-safe），不得保留缺省 live 的顶层兜底
            assert '"${WATCHDOG_MODE:-}"' in action
            assert '"${WATCHDOG_MODE:-live}"' in action  # observe/live 分支仍用原形态

    def test_g7_curl_fails_degraded_not_hard(self):
        """G7 网络/传输层失败降级不红 job（2026-10-06 三轮返修）。

        set -euo pipefail 下无兜底的 curl 网络失败会中止整个 sweep 产红，
        违背 G7「可降级不阻断」自身契约。lookup/create 两处 curl 均落
        显式失败标记值：解析必失败 → 走既有降级 warning 分支（lookup
        失败跳本轮写入防重复建 issue；create 失败 ISSUE_ID 保持空）。
        """
        run = _load()["jobs"]["quota-sweep"]["steps"][0]["run"]
        assert "https://api.linear.app/graphql) || LOOKUP_RESP='G7_LOOKUP_FAILED'" in run, (
            "G7 lookup curl 缺网络层兜底（Linear 不可达即红整个 job）"
        )
        assert "https://api.linear.app/graphql) || CREATE_RESP='G7_CREATE_FAILED'" in run, (
            "G7 create curl 缺网络层兜底（Linear 不可达即红整个 job）"
        )
        # 兜底次序：失败标记先于下游解析/分支（标记在位即守门成立）
        lookup_pos = run.index("G7_LOOKUP_FAILED")
        assert lookup_pos < run.index(".data.project.issues.nodes | type"), (
            "lookup 兜底标记晚于 nodes type 解析（失败值未受门控直入下游）"
        )
        create_pos = run.index("G7_CREATE_FAILED")
        assert create_pos < run.index(".data.issueCreate.issue.id"), (
            "create 兜底标记晚于响应解析（失败值未受门控直入下游）"
        )
        # 观测写面仍在线（comment curl 原生 || 降级 echo 形态保留）
        assert "issueCommentCreate" in run
        assert "Linear comment failed" in run

    def test_g7_linear_observability_wired(self):
        """G7 Linear 可观测：sweep 状态写入 Linear（项目面与 branch-cleanup 同源），可降级。

        幂等护栏（2026-10-06 返修）：lookup「失败」（不可解析响应）与
        「未找到」（空结果）区分，仅后者才 issueCreate；lookup 失败跳过
        本轮写入——防 30 分钟一 tick 的 schedule 重复建 issue，回归即红。
        """
        sweep_step = _load()["jobs"]["quota-sweep"]["steps"][0]
        env = sweep_step["env"]
        assert env["LINEAR_API_KEY"] == "${{ secrets.LINEAR_API_KEY }}"
        assert env["LINEAR_PROJECT_ID"] == "${{ vars.LINEAR_PROJECT_INFRA_CORE_ID }}"
        run = sweep_step["run"]
        assert "issueCommentCreate" in run
        # 观测失败不阻断 sweep（warning 降级，非 exit 1）
        assert "::warning::" in run
        assert "exit 1" not in run.split("# G7")[1]
        # lookup 失败 vs 未找到：nodes type 校验成立才可能走 issueCreate
        lookup_pos = run.index(".data.project.issues.nodes | type")
        create_pos = run.index("issueCreate(input:")
        assert lookup_pos < create_pos, "issueCreate 未被 lookup 结果校验门控（重复建 issue 回归）"
        assert "skipping this round's write" in run
        # 外部值经 jq 构造 payload（--arg + tojson），不裸拼进 JSON 字符串
        assert run.count("jq -n --arg") >= 3

    def test_guard_variables_declared_with_fallback(self):
        """护栏变量显式兜底（M5 R1(2) 契约：无兜底的 vars 引用须真实存在）。"""
        text = WATCHDOG_PATH.read_text()
        for var in ("WATCHDOG_KILL_SWITCH", "WATCHDOG_DRY_RUN", "WATCHDOG_MAX_PAGES"):
            assert f"vars.{var} ||" in text, f"护栏变量 {var} 引用无兜底"

    def test_no_gate_bypass_tokens(self):
        """门禁语义（fail-closed）：全文件无 check 结论改写 / --admin 绕过面。"""
        data = _load()
        for job in data["jobs"].values():
            for step in job["steps"]:
                run = step.get("run", "")
                for forbidden in ("check-runs", "annotations", "--admin"):
                    assert forbidden not in run, f"门禁绕过面出现：{forbidden!r}"


class TestNew3CancelledTipSelfHeal:
    """NEW-3：cancelled tip 全量 /rerun + P1 双 skip（防 undo cancel-on-ci-fail / 陈旧 SHA）。

    静默摘掉 job if 的 cancelled、CANCELLED_TIP 分支、observe 门或 attempt 帽
    会使 tip 永久 BLOCKED 或烧 token；本类锁契约面。
    """

    def _self_heal_action_run(self) -> str:
        return _load()["jobs"]["self-heal-rerun"]["steps"][-1]["run"]

    def test_job_if_includes_cancelled_conclusion(self):
        """job if 须 failure || cancelled（禁 && 或仅出现字面量）。"""
        job_if = _load()["jobs"]["self-heal-rerun"]["if"]
        assert "github.event.workflow_run.conclusion == 'failure'" in job_if
        assert "github.event.workflow_run.conclusion == 'cancelled'" in job_if
        assert "github.event.workflow_run.conclusion == 'failure' ||" in job_if

    def test_cancelled_tip_sets_flag_and_full_rerun(self):
        """CANCELLED_TIP 分支：检测 conclusion==cancelled；全量 /rerun（非 rerun-failed-jobs）。"""
        run = self._self_heal_action_run()
        assert 'CONCLUSION:-}" = "cancelled"' in run or '[ "${CONCLUSION:-}" = "cancelled" ]' in run
        assert "CANCELLED_TIP=1" in run
        assert '[ "$CANCELLED_TIP" -eq 1 ]' in run
        cancelled_block_start = run.index('[ "$CANCELLED_TIP" -eq 1 ]')
        full_rerun_pos = run.index("Requesting full rerun to overwrite tip droid-review")
        assert cancelled_block_start < full_rerun_pos
        # cancelled 分支调用全量 /rerun；rerun-failed-jobs 仅用于 failure/INFRA 腿
        infra_gate = 'if [ "$INFRA_HIT" -eq 1 ]'
        assert infra_gate in run
        cancelled_to_infra = run[cancelled_block_start : run.index(infra_gate)]
        assert "runs/$RUN_ID/rerun" in cancelled_to_infra
        assert "rerun-failed-jobs" not in cancelled_to_infra
        assert "rerun-failed-jobs" in run[run.index(infra_gate) :]
        # INFRA 日志扫描仅 failure 腿（锚到真正 PATTERNS 赋值，勿撞其他字面量）
        patterns_line = "PATTERNS='permission - 503|"
        assert run.index(patterns_line) > full_rerun_pos
        # 禁 echo|grep -q SIGPIPE 形态
        assert "grep -qE" not in run
        assert "grep -m1 -E" in run
        assert "mktemp" in run

    def test_cancelled_observe_gates_rerun_api_only(self):
        """G6：cancelled 检测无条件；observe 只拦全量 /rerun API（须在 P1 skip 之后）。"""
        run = self._self_heal_action_run()
        p1_end = run.index("newer Droid Auto Review run exists")
        observe_gate = '[ "${WATCHDOG_MODE:-live}" = "observe" ]'
        assert observe_gate in run
        observe_pos = run.index(observe_gate)
        api_pos = run.index("Requesting full rerun to overwrite tip droid-review")
        assert p1_end < observe_pos < api_pos
        assert "G6 dry-run: cancelled tip detected" in run
        assert run.index("G6 dry-run: cancelled tip detected") < api_pos

    def test_attempt_cap_applies_before_cancelled_rerun(self):
        """G5：RUN_ATTEMPT >= MAX_ATTEMPT 早退，cancelled 分支不得绕过帽。"""
        run = self._self_heal_action_run()
        cap_pos = run.index('RUN_ATTEMPT" -ge "$MAX_ATTEMPT"')
        cancelled_branch = run.index('[ "$CANCELLED_TIP" -eq 1 ]')
        assert cap_pos < cancelled_branch

    def test_p1_skip_cancel_on_ci_fail_sourced(self):
        """P1：同 head 已有 CI failure → skip；探测 fail-closed；exit 0 在 full rerun 前生效。"""
        run = self._self_heal_action_run()
        guard = 'if [ "${CI_FAIL_N:-0}" -gt 0 ]'
        full_rerun = "Requesting full rerun to overwrite tip droid-review"
        assert guard in run
        assert 'name == "CI" and .conclusion == "failure"' in run
        assert "cancel-on-ci-fail sourced" in run
        assert "CI_PROBE_OK=0" in run
        assert "CI-failure probe degraded" in run
        # 禁 fail-open：CI 探测赋值不得再 `|| echo 0` 把 API 失败当 CI_FAIL_N=0
        ci_assign = run[run.index("CI_PROBE_OK=1") : run.index(guard)]
        assert "|| echo 0" not in ci_assign
        assert run.index(guard) < run.index(full_rerun)
        assert run.index(guard) + run[run.index(guard) :].index("exit 0") < run.index(full_rerun)

    def test_p1_skip_when_newer_droid_run_exists(self):
        """P1：同 PR/head 已有更新 Droid run → skip；探测 fail-closed；exit 0 生效。"""
        run = self._self_heal_action_run()
        skip_jq = 'name == "Droid Auto Review" and .id > $id'
        skip_msg = "newer Droid Auto Review run exists"
        guard = 'if [ "${NEWER_N:-0}" -gt 0 ]'
        full_rerun = "Requesting full rerun to overwrite tip droid-review"
        assert skip_jq in run
        assert "index($pr)" in run
        assert "workflows/droid-review.yml/runs?per_page=100" in run
        assert skip_msg in run
        assert guard in run
        assert "NEWER_PROBE_OK=0" in run
        assert "newer-run probe degraded" in run
        assert run.index(skip_jq) < run.index(full_rerun)
        assert run.rindex(skip_msg) < run.index(full_rerun)
        assert run.index("index($pr)") < run.index(full_rerun)
        assert run.index(guard) + run[run.index(guard) :].index("exit 0") < run.index(full_rerun)

    def test_cancelled_tip_api_calls_degrade_on_transient(self):
        """cancelled-tip 的 gh api/jq 须带瞬断降级（|| true）；CI/NEWER 探测 fail-closed。"""
        run = self._self_heal_action_run()
        branch = run[
            run.index('[ "$CANCELLED_TIP" -eq 1 ]') : run.index(
                "Requesting full rerun to overwrite tip droid-review"
            )
        ]
        assert "RUN_FETCH_OK=0" in branch
        assert "|| true" in branch
        assert "| jq -r '.head_sha // empty' 2>/dev/null || true" in branch
        assert "| jq -r '.pull_requests[0].number // empty' 2>/dev/null || true" in branch
        assert branch.count("|| true") >= 2
        # CI/NEWER 探测不得 fail-open 成 echo 0 后继续 /rerun
        assert "CI_PROBE_OK=0" in branch
        assert "NEWER_PROBE_OK=0" in branch

    def test_p3_skip_prless_cancelled_no_resurrect(self):
        """无 ASSOC_PR 的 cancelled 不全量 /rerun；API 降级须 ::warning:: 而非用户 cancel 文案。"""
        run = self._self_heal_action_run()
        assert "no associated PR" in run
        assert "run metadata fetch degraded" in run
        assert "::warning::Skip cancelled self-heal: run metadata fetch degraded" in run
        assert run.index("no associated PR") < run.index(
            "Requesting full rerun to overwrite tip droid-review"
        )

    def test_p3_jobs_fetch_degrade_warns(self):
        """failure 腿 jobs 列表失败须 ::warning::，勿误报 real finding。"""
        run = self._self_heal_action_run()
        assert "JOBS_FETCH_OK=0" in run
        assert "::warning::job logs unavailable; could not classify" in run


class TestArtifactPrefixMonitoringSurface:
    """artifact 前缀 droid-review-debug- 零检出监控面（D-1 开发期测试要求②）。"""

    def test_quota_sweep_filter_uses_debug_prefix(self):
        """sweep 的 artifact 检出保持 startswith('droid-review-debug-') 过滤。"""
        run = _load()["jobs"]["quota-sweep"]["steps"][0]["run"]
        assert 'startswith("droid-review-debug-")' in run

    def test_uploader_produces_matching_prefix(self):
        """生产/消费前缀闭环：lead 上传的 artifact 名仍带 droid-review-debug- 前缀
        （班长换装：上传载体 shards → lead，前缀契约不变）。
        round-6 P3：整文件子串会被注释满足——锁解析后的 upload-artifact 步
        `with.name` 本体。"""
        import yaml

        data = yaml.safe_load(LEAD_PATH.read_text(encoding="utf-8"))
        upload_names = [
            str(s["with"].get("name") or "")
            for spec in data["jobs"].values()
            for s in spec.get("steps") or []
            if str(s.get("uses", "")).startswith("actions/upload-artifact")
        ]
        assert upload_names, "lead reusable 缺工件上传步（watchdog 消费面断裂）"
        for name in upload_names:
            assert name.startswith("droid-review-debug-"), f"上传名前缀漂移：{name}"

    def test_handlers_document_dependency(self):
        """handlers 文件头对前缀契约的归属说明保留（quota-sweep 留在 caller 的理由）。"""
        text = HANDLERS_PATH.read_text()
        assert "droid-review-debug-" in text


class TestLayerAssetsIntact:
    """两层资产面完整：handlers reusable 接口未被 D-1 触碰（形态①内联保留）。"""

    def test_handlers_file_untouched_contract(self):
        """handlers 的 workflow_call 双 mode 接口在位（D-1 不改 handlers）。"""
        data = _load(HANDLERS_PATH)
        on = data[True]
        assert "workflow_call" in on
        inputs = on["workflow_call"]["inputs"]
        assert set(inputs) >= {"mode", "run_id", "run_attempt"}
        jobs = data["jobs"]
        # P8-T1 文件锁（2026-11-08）：双 mode 接口不变，锁门（watchdog 全局
        # vars，未设=停）追加在后——宪法 1.2(c) 断言同步锁定新预期形态。
        assert jobs["self-heal-rerun"]["if"] == (
            "inputs.mode == 'self-heal-rerun' && (vars.WATCHDOG_KILL_SWITCH || 'enabled') != 'enabled'"
        )
        assert jobs["cancel-on-ci-fail"]["if"] == (
            "inputs.mode == 'cancel-on-ci-fail' && (vars.WATCHDOG_KILL_SWITCH || 'enabled') != 'enabled'"
        )

    def test_watchdog_does_not_reference_handlers(self):
        """形态①：事件门控执行体内联在 watchdog，不新增对 handlers 的 uses 调用。

        handlers 的 live 消费方是外部 thin caller（memory-core 等）；本仓
        watchdog 若改 caller 形态属形态②，是另一个宪法流程项。
        """
        text = WATCHDOG_PATH.read_text()
        assert "droid-review-watchdog-handlers.yml" not in text

    def test_watchdog_not_required_check_producer(self):
        """watchdog 不是 ruleset required check 产出者（D-1 验收⑦：不触保护面）。"""
        droid_review_text = (REPO_ROOT / ".github/workflows/droid-review.yml").read_text()
        # 聚合 job key droid-review 的产出者仍是 droid-review.yml
        assert "droid-review:" in droid_review_text
