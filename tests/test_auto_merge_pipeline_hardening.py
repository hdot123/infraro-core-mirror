"""auto-merge-pipeline.yml 硬化不变量测试（M4 gate-watchdog-automerge）

memory-core 的 test_auto_merge_triage.py 曾在 auto-merge.yml（内联形态）上
锁定 INFRA-416/428 两轮硬化不变量。M4 切换后执行体迁入本仓 auto-merge-pipeline.yml
（reusable），硬化 pin 随之迁移到本文件——在 reusable 载体上逐条锁定，
防止切换过程中弱化或丢失：

- VAL-T416-001/002 + VAL-428-003：CONFLICTING 通知 sentinel 幂等 + 去重命中 exit 0
- VAL-T416-003：triage NotFound → skip（竞态守卫）
- VAL-T416-004：mergeable=UNKNOWN 重取一次
- VAL-T416-006：job timeout-minutes: 10
- VAL-428-002g：triage 取数含 isDraft + statusCheckRollup（early-fire 防护）
- VAL-428-004：update-branch 失败降级绿腿（竞态守卫）
- VAL-428-005：stalled 类别 + head SHA sentinel + stalled 标志输出/消费
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
PIPELINE_PATH = REPO_ROOT / ".github/workflows/auto-merge-pipeline.yml"


def _sh_quote(s: str) -> str:
    """POSIX 单引号转义（bash 测试打桩用）。"""
    return "'" + s.replace("'", "'\"'\"'") + "'"


def _load() -> dict[str, Any]:
    doc = yaml.safe_load(PIPELINE_PATH.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "auto-merge-pipeline.yml 必须是 YAML mapping"
    return doc


def _step(data: dict[str, Any], name: str) -> dict[str, Any]:
    steps = data["jobs"]["auto-merge"]["steps"]
    return next(s for s in steps if s.get("name") == name)


class TestNotifyStepIdempotency:
    """VAL-T416-001/002 + VAL-428-003：CONFLICTING 通知幂等。"""

    def test_notify_step_has_sentinel_dedup(self) -> None:
        """notify 步骤按 head SHA sentinel 去重评论，且查询既有评论/head SHA。"""
        run_block = _step(_load(), "Handle CONFLICTING PR (notify)")["run"]
        assert "auto-merge-conflict-" in run_block, (
            "notify 步骤必须包含 head SHA sentinel（幂等去重）"
        )
        assert "--json comments" in run_block or "--json headRefOid" in run_block, (
            "notify 步骤必须查询既有评论/head SHA"
        )

    def test_notify_skip_branch_does_not_comment(self) -> None:
        """已有同 SHA sentinel 时跳过评论：去重分支在 gh pr comment 之前短路。"""
        run_block = _step(_load(), "Handle CONFLICTING PR (notify)")["run"]
        assert "Skipping duplicate notification" in run_block, (
            "去重命中分支必须显式跳过且不调 gh pr comment"
        )
        assert run_block.index("Skipping duplicate notification") < run_block.index("gh pr comment")

    def test_notify_dedup_hit_exits_zero(self) -> None:
        """去重命中分支必须 exit 0（通知已送达=职责完成），否则未解决冲突每轮永久红腿。"""
        run_block = _step(_load(), "Handle CONFLICTING PR (notify)")["run"]
        segment = run_block.split("Skipping duplicate notification", 1)[1]
        segment_before_comment = segment.split("gh pr comment", 1)[0]
        assert "exit 0" in segment_before_comment
        assert "exit 1" not in segment_before_comment


class TestTriageStepHardening:
    """VAL-T416-003/004 + VAL-428-002g/005c：triage 步骤硬化。"""

    def test_triage_step_handles_pr_not_found(self) -> None:
        """PR 被并行腿合并后 gh pr view NotFound → skip 而非红腿。"""
        run_block = _step(_load(), "Triage PR mergeable state")["run"]
        assert "not found" in run_block or "Could not resolve" in run_block, (
            "triage 步骤必须识别 NotFound 并降级 skip（竞态守卫）"
        )
        assert "action=skip" in run_block

    def test_triage_step_retries_unknown_state(self) -> None:
        """mergeable=UNKNOWN 时等待重取一次，仍未知交 schedule 兜底。"""
        run_block = _step(_load(), "Triage PR mergeable state")["run"]
        assert '"$MERGEABLE" = "UNKNOWN"' in run_block, "triage 步骤必须对 UNKNOWN 状态做一次重取"
        assert "UNKNOWN retry" in run_block

    def test_workflow_triage_fetches_rollup_and_draft(self) -> None:
        """取数必须包含 isDraft + statusCheckRollup（early-fire/draft 盲合并防护）。"""
        triage_run = _step(_load(), "Triage PR mergeable state")["run"]
        fetch_line = next(
            (ln for ln in triage_run.splitlines() if "--json" in ln and "gh pr view" in ln),
            None,
        )
        assert fetch_line is not None, "triage 步骤未找到 gh pr view --json 取数行"
        assert "statusCheckRollup" in fetch_line, (
            "取数缺少 statusCheckRollup（early-fire 防护失效）"
        )
        assert "isDraft" in fetch_line, "取数缺少 isDraft（draft 盲合并防护失效）"

    def test_triage_outputs_stalled_flag(self) -> None:
        """triage 步骤输出 stalled 标志供 stalled 步骤门控。"""
        triage_run = _step(_load(), "Triage PR mergeable state")["run"]
        assert "stalled=" in triage_run, "triage 步骤未输出 stalled 标志"


class TestRestThreeGatesEnrichment:
    """v3.2.2 §3.2（VAL-M1-003）：pipeline 载体 triage 取数富集 REST check-runs(head_sha)。"""

    def test_triage_step_enriches_rest_check_runs(self) -> None:
        """triage 步骤在分类前经 REST check-runs(head_sha) 富集 checkRuns 字段。"""
        triage_run = _step(_load(), "Triage PR mergeable state")["run"]
        assert "check-runs" in triage_run, "triage 步骤必须经 REST check-runs(head_sha) 富集"
        assert "headRefOid" in triage_run, "REST 取数必须绑定当前 head SHA"
        assert "checkRuns" in triage_run, "取数结果必须注入 checkRuns 字段供 triage 消费"

    def test_triage_fetch_includes_head_sha(self) -> None:
        """取数 --json 行含 headRefOid（head SHA 绑定，webhook/dispatch/merge 同款铁律）。"""
        triage_run = _step(_load(), "Triage PR mergeable state")["run"]
        fetch_line = next(
            (ln for ln in triage_run.splitlines() if "--json" in ln and "gh pr view" in ln),
            None,
        )
        assert fetch_line is not None
        assert "headRefOid" in fetch_line, "triage 取数缺 headRefOid（REST 门判 SHA 绑定失效）"


class TestRestReadLegSingleCapture:
    """Round-2 P1 #8（#381 终局分级）：check-runs 读腿失败时单次捕获归一。

    失效模式（62ac55c 基线 pipeline:360）：`gh|jq -s ... || echo "[]"` 形态在
    set -euo pipefail 下 gh 失败（空 stdout）时 jq -s 在空输入上仍输出 '[]'
    且 rc=0，但 pipefail 使管道整体非零 → `|| echo "[]"` 也执行 → 命令替换
    捕获两行 '[]\n[]'：(a) 等值比较 `[ "$X" = "[]" ]` 永不命中 → ::warning::
    可观测性丢失；(b) 内嵌 --argjson 的两行 JSON 非法 → jq 红腿退出，与注释
    承诺的「失败可观测但不红腿，交下一轮 sweep」相反（fail-loud 毒化 head）。

    修复契约（与 #6/#7 实例选择语义不同构——本条是错误处理路径修复）：
    1. 读腿必须先落原始响应（失败时显式置单 '[]'），管道与兜底不得共存于
       同一次命令替换；
    2. 后续等值/聚合消费必须拿归一后的单一值。
    """

    def _triage_run(self) -> str:
        return _step(_load(), "Triage PR mergeable state")["run"]

    def test_no_inline_or_fallback_on_enrichment_capture(self) -> None:
        """富集命令替换禁止 `| jq ... || echo` 管道+兜底共存形态（#8 根因形态）。"""
        triage_run = self._triage_run()
        capture_lines = [
            ln for ln in triage_run.splitlines() if "gh api" in ln and "check-runs" in ln
        ]
        assert capture_lines, "triage 必须保留 REST 富集读腿（本契约的锚点）"
        for ln in capture_lines:
            assert "||" not in ln, (
                "check-runs 读腿命令替换内禁止管道+`|| echo` 兜底共存"
                "（pipefail 下 jq 空 stdin 输出 '[]' 且兜底同触发 → 双 '[]\\n[]'，"
                f"#8 fail-loud 根因形态），实际行：{ln.strip()}"
            )

    def test_read_leg_writes_raw_response_file(self) -> None:
        """读腿必须先落原始响应再本地归一（单次捕获，失败显式置单 '[]'）。"""
        triage_run = self._triage_run()
        assert "RUNNER_TEMP" in triage_run and "check_runs_raw" in triage_run, (
            "check-runs 读腿必须先落原始响应文件（RUNNER_TEMP/check_runs_raw.*，"
            "失败时显式置单 '[]'——单次捕获归一，#8 修复形态）"
        )
        assert 'echo "[]"' in triage_run, (
            "读腿失败分支必须显式输出单 '[]'（fail-closed 且 warning 可达）"
        )

    def test_warning_and_argjson_consume_normalized_value(self) -> None:
        "::warning:: 等值判断与 --argjson 注入必须消费归一后的单值（双 '[]' 形态即红）。"
        triage_run = self._triage_run()
        # 富集空结果的等值判断行（等值消费归一后的单值；::warning:: 在 if 块内）
        eq_lines = [
            ln
            for ln in triage_run.splitlines()
            if ln.strip().startswith('if [ "$CHECK_RUNS_JSON" = "[]" ]')
        ]
        assert eq_lines, (
            '富集空结果必须以等值比较消费归一后的单值 [ "$CHECK_RUNS_JSON" = "[]" ] '
            '（#8：双行 "[]" 使等值永不命中 → ::warning:: 可观测性丢失）'
        )
        # 注入行必须消费归一后的单值变量
        inject_line = next(
            (ln for ln in triage_run.splitlines() if "--argjson cr" in ln),
            None,
        )
        assert inject_line is not None, "必须保留 --argjson cr 注入行"
        assert "$CHECK_RUNS_JSON" in inject_line, (
            f"注入行必须引用归一后的单值变量，实际：{inject_line.strip()}"
        )
        # 原始管道聚合形态（`| jq -s ... || echo "[]"`）整体禁止（含换行续行拼接）
        assert "| jq -s" not in triage_run or '|| echo "[]" |' not in triage_run, (
            "管道聚合与兜底输出拼接形态残留（#8 双 '[]' 根因）"
        )


class TestStalledStep:
    """VAL-428-005：stalled 处理步骤存在且幂等。"""

    def test_workflow_has_stalled_step_with_sentinel(self) -> None:
        data = _load()
        steps = data["jobs"]["auto-merge"]["steps"]
        stalled_step = next(
            (s for s in steps if "stalled" in str(s.get("name", "")).lower()),
            None,
        )
        assert stalled_step is not None, "缺少 stalled 处理步骤"
        run_block = stalled_step["run"]
        assert "auto-merge-stalled-" in run_block, "stalled 步骤必须按 head SHA sentinel 幂等"
        assert "gh pr comment" in run_block

    def test_stalled_step_consumes_flag(self) -> None:
        """stalled 步骤的 if 条件必须消费 triage 的 stalled 标志。"""
        data = _load()
        steps = data["jobs"]["auto-merge"]["steps"]
        stalled_step = next(s for s in steps if "stalled" in str(s.get("name", "")).lower())
        assert "steps.triage.outputs.stalled" in str(stalled_step.get("if", ""))


class TestUpdateBranchRaceGuard:
    """VAL-428-004：update-branch 失败降级绿腿（并行腿竞态正常收敛）。"""

    def test_update_branch_race_guard(self) -> None:
        run_block = _step(_load(), "Handle BEHIND PR (update-branch self-heal)")["run"]
        assert "if ! gh pr update-branch" in run_block or (
            "gh pr update-branch" in run_block and "exit 0" in run_block
        ), "update-branch 必须有失败降级分支（竞态守卫），不允许裸 exit 1"


class TestJobBounds:
    """VAL-T416-006：单腿时长限定，防 gh/网络挂死堆叠。"""

    def test_auto_merge_job_has_timeout(self) -> None:
        assert _load()["jobs"]["auto-merge"].get("timeout-minutes") == 10

    def test_matrix_bounds(self) -> None:
        strategy = _load()["jobs"]["auto-merge"]["strategy"]
        # v3.2.2 §3.4 FIFO 双保险之单飞腿（VAL-M1-005）：max-parallel:1
        # 串行合并/更新分支；截断腿在 resolve 输出前（test_fifo_trust_gates 锁定）。
        assert strategy["max-parallel"] == 1
        assert strategy["fail-fast"] is False


class TestCheckRunsArgLimitHardening:
    """sh1 P1（PR-C #411 round-1）：check-runs 载荷禁止经 argv 全量内嵌。

    失效模式：归一后的 CHECK_RUNS_JSON 以单个 --argjson 注入 jq。check-run
    全量对象携带 output.summary/output.text（各至多 64KB），busy head SHA 上
    单参数可超 Linux MAX_ARG_STRLEN（128KiB）→ jq E2BIG（"Argument list too
    long"）→ set -e 下 PR_DATA 赋值红腿 triage 步——毒化 head SHA 零红扫描，
    正是 round-2 #8「读腿失败可观测但不红腿」承诺禁止的红腿向量（'[]' 归一
    不覆盖该 E2BIG 路径）。

    修复契约：归一化时即瘦身（只留 triage 消费面字段 id/name/status/
    conclusion/started_at/not_ready 布尔，剥 output 大文本），--argjson 通道
    保留但载荷恒小；瘦身步必须有与归一同步的空值兜底（jq 红腿 → 空集 →
    fail-closed 非绿，不红腿）。
    """

    def _triage_run(self) -> str:
        return _step(_load(), "Triage PR mergeable state")["run"]

    def test_normalized_check_runs_are_slimmed_before_injection(self) -> None:
        """归一化必须内联瘦身到 triage 消费面（含 not_ready 布尔），禁止全量
        check-run 对象进入注入变量。"""
        triage_run = self._triage_run()
        # 多行 jq：定位赋值起点
        assert "CHECK_RUNS_JSON=" in triage_run, "CHECK_RUNS_JSON 归一化行缺失"
        assert "not_ready" in triage_run, "瘦身须保留 NOT_READY 布尔（§1.2）"
        assert "id, name, status, conclusion, started_at" in triage_run, (
            "归一化必须内联瘦身 id/name/status/conclusion/started_at"
        )
        # 大字段不得作为注入载荷键（探测用 output.title 仅在 not_ready 表达式内）
        assert "details_url" not in triage_run.split("CHECK_RUNS_JSON=")[1].split("PR_DATA=")[0]
        assert "description" not in triage_run.split("CHECK_RUNS_JSON=")[1].split("PR_DATA=")[0]

    def test_injection_argjson_carries_slim_variable_only(self) -> None:
        """--argjson 载荷必须是瘦身后的单一变量，禁止在注入行二次内嵌原始列。"""
        triage_run = self._triage_run()
        inject_line = next(ln for ln in triage_run.splitlines() if "--argjson cr" in ln)
        assert inject_line.count('"$CHECK_RUNS_JSON"') == 1, (
            "注入行必须且只能引用一次瘦身后的 $CHECK_RUNS_JSON（二次内嵌=E2BIG 回归）"
        )

    def test_slimming_failure_fails_closed_not_red(self) -> None:
        """瘦身 jq 失败（非零）必须兜底空集 + 可观测 warning，交下一轮 sweep；
        禁止 set -e 在赋值处红腿（与 #8「不红腿 fail-closed」承诺同轴）。"""
        triage_run = self._triage_run()
        assert "CHECK_RUNS_JSON=" in triage_run
        assert '|| echo "[]"' in triage_run, "瘦身归一必须有 jq 失败兜底空集（fail-closed 不红腿）"
        assert "slimmed" in triage_run, (
            "瘦身失败/空集路径必须打 ::warning:: 可观测（triage 将 fail-closed 非绿）"
        )


class TestResolveFleetScanContract:
    """queue 退役批 1（事件腿舰队化）：workflow_run resolve 不再按 head SHA
    反查单 PR，改为与 schedule 同款全量 open PR 扫描。

    旧行为的反查腿会漏掉「事件源 PR 之外的全绿 PR」——事件只覆盖触发者
    自己，舰队里其余全绿 PR 只能等名义 */30 实测小时级的 schedule 兜底
    （全绿 PR 被压 8h 的主因之一）。舰队化后事件只是「该扫一轮」的提醒铃；
    全绿判定/三门/零红门逻辑不动（绿判单点在 triage），多条候选按创建
    时间最老优先串行（matrix max-parallel:1）。
    """

    def _resolve_run(self) -> str:
        doc = _load()
        steps = doc["jobs"]["resolve"]["steps"]
        resolve_steps = [s for s in steps if s.get("id") == "resolve"]
        assert len(resolve_steps) == 1, "resolve job 必须恰含一个 id=resolve 步骤"
        return resolve_steps[0]["run"]

    def test_workflow_run_branch_scans_full_fleet(self) -> None:
        """workflow_run 分支必须是全量 open 扫描（与 schedule 同款）。

        --limit 200（lead 审查 P1）：gh pr list 默认 cap 30，open PR 超限
        时最老的被静默丢弃——最老优先排序恰好在 cap 处失效。
        """
        script = self._resolve_run()
        wr_branch = script.split("workflow_run)", 1)[1].split("schedule)", 1)[0]
        assert (
            'gh pr list --repo "$REPO" --state open --limit 200 --json number --jq' in wr_branch
        ), (
            "workflow_run 分支必须全量扫描 open PR（舰队化，queue 退役批 1；--limit 200 抬高 gh 默认 30 cap）"
        )
        assert "truncate_fleet" in wr_branch, "全量扫描后必须过 behind 截断（双保险另一腿）"

    def test_workflow_run_branch_no_head_sha_reverse_lookup(self) -> None:
        """反查腿必须删除：按 headRefOid == 事件 head SHA 过滤单 PR 的形态
        在 resolve 步内零残留（残留即舰队化未完成）。"""
        script = self._resolve_run()
        assert "headRefOid ==" not in script, (
            "resolve 步禁止残留 head SHA 反查（舰队化后事件只是提醒铃）"
        )
        assert "WR_HEAD_SHA" not in script, "resolve 步禁止残留反查专用变量"

    def test_resolve_env_no_workflow_run_head_sha(self) -> None:
        """反查的取数变量（WR_HEAD_SHA env）必须一并删除（死变量零残留）。"""
        doc = _load()
        env = doc["jobs"]["resolve"]["steps"][0].get("env") or {}
        assert "WR_HEAD_SHA" not in env, "resolve env 禁止残留 WR_HEAD_SHA（反查已退役）"

    def test_output_list_oldest_first(self) -> None:
        """输出列表整体按 createdAt 升序（最老优先串行）。

        舰队化后一个 sweep 可能带出多条全绿候选；matrix max-parallel:1 按
        输出顺序串行执行，故截断函数必须对保留面（非 behind 槽候选）也做
        created_at 排序——否则执行顺序退化为 gh pr list 默认序。
        """
        script = self._resolve_run()
        # 截断函数内保留面必须过 sort_by(.created)（与 behind 槽同轴）
        keep_line = next(
            (ln for ln in script.splitlines() if "select(.behind and .eligible | not)" in ln),
            None,
        )
        assert keep_line is not None, "截断函数缺保留面（keep）构造"
        assert "sort_by(.created)" in keep_line, (
            "保留面必须按 createdAt 排序（最老优先串行，queue 退役批 1）"
        )

    def test_fleet_fetch_carries_explicit_limit(self) -> None:
        """fleet 取数腿必须显式 --limit（lead 审查 P1）。

        gh pr list 默认 cap 30：open PR >30 时 fleet 状态取数丢最老段，
        截断排序的输入面残缺（最老 behind 候选可能不在 fleet 里 → 被当
        unmatched 保留，behind 槽位竞争面失真）。
        """
        script = self._resolve_run()
        fleet_lines = [
            ln
            for ln in script.splitlines()
            if "gh pr list" in ln and "--json number,mergeStateStatus" in ln
        ]
        assert fleet_lines, "truncate_fleet 缺 fleet 状态取数腿"
        for ln in fleet_lines:
            assert "--limit 200" in ln, (
                f"fleet 取数必须显式 --limit 200（gh 默认 30 cap 丢最老段）: {ln.strip()}"
            )

    def test_all_scan_branches_carry_limit(self) -> None:
        """三条全量扫描腿（dispatch/workflow_run/schedule）都带 --limit 200。"""
        script = self._resolve_run()
        scan_lines = [
            ln for ln in script.splitlines() if "gh pr list" in ln and "--json number --jq" in ln
        ]
        assert len(scan_lines) == 3, (
            f"应恰有 3 条全量扫描腿（dispatch/workflow_run/schedule），实际 {len(scan_lines)}"
        )
        for ln in scan_lines:
            assert "--limit 200" in ln, (
                f"扫描腿必须显式 --limit 200（gh 默认 30 cap）: {ln.strip()}"
            )


def _run_truncate_fleet(
    pr_numbers: list[int],
    fleet_rows: list[dict[str, Any]] | None,
) -> tuple[str, str]:
    """对 mock 舰队跑 truncate_fleet（从 resolve 脚本源提取），返回 (stdout, stderr)。

    fleet_rows=None 模拟 fleet 取数失败（gh 非零）——降级路径必须回传原列表。
    """
    import re
    import tempfile

    script = next(
        iter([s["run"] for s in _load()["jobs"]["resolve"]["steps"] if s.get("id") == "resolve"])
    )
    match = re.search(r"(truncate_fleet\(\) \{.*?\n\})\n", script, re.DOTALL)
    assert match, "resolve 脚本未找到 truncate_fleet 函数体"
    func = match.group(1)

    with tempfile.TemporaryDirectory() as tmp:
        shim = Path(tmp) / "bin"
        shim.mkdir()
        if fleet_rows is None:
            stub_body = 'if [ "$1" = "pr" ]; then echo "api down" >&2; exit 1; fi\nexit 0\n'
        else:
            stub_body = (
                'if [ "$1" = "pr" ] && [ "$2" = "list" ]; then printf \'%s\\n\' '
                + _sh_quote(json.dumps(fleet_rows))
                + "; exit 0; fi\nexit 0\n"
            )
        (shim / "gh").write_text(
            "#!/usr/bin/env bash\n" + stub_body,
            encoding="utf-8",
        )
        (shim / "gh").chmod(0o755)
        harness = (
            func + "\nset -uo pipefail\n" + f"truncate_fleet {_sh_quote(json.dumps(pr_numbers))}\n"
        )
        proc = subprocess.run(
            ["bash", "-c", harness],
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "PATH": f"{shim}:{os.environ['PATH']}",
                "REPO": "hdot123/infraro-core",
            },
            timeout=30,
        )
        assert proc.returncode == 0, f"truncate_fleet harness 失败: {proc.stderr}"
        return proc.stdout.strip(), proc.stderr


class TestTruncateFleetBehavior:
    """truncate_fleet 行为级测试（lead 审查 P3-⑥）。

    旧测试只有子串检查（sort_by/[0:1] 存在性），无法证伪任何实现。本组
    从 resolve 脚本源提取真实函数体，在 gh 打桩下验证四类行为：keep+oldest
    组合、fork/do-not-merge 资格过滤（留在 keep）、createdAt 缺失视为最旧、
    fleet 取数失败降级原列表。
    """

    def test_keep_plus_single_oldest_behind(self) -> None:
        """非 behind 候选全保留 + behind 槽只留最老 1 个（按 createdAt）。"""
        fleet = [
            {
                "number": 1,
                "mergeStateStatus": "CLEAN",
                "createdAt": "2026-03-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
            {
                "number": 2,
                "mergeStateStatus": "BEHIND",
                "createdAt": "2026-01-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
            {
                "number": 3,
                "mergeStateStatus": "BEHIND",
                "createdAt": "2026-02-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
        ]
        out, _ = _run_truncate_fleet([1, 2, 3], fleet)
        assert json.loads(out) == [1, 2], (
            f"keep(非 behind)=1 + behind 槽最老(#2, 2026-01) → [1,2]，实际 {out}"
        )

    def test_output_oldest_first_within_keep(self) -> None:
        """keep 面按 createdAt 升序（最老优先串行）。"""
        fleet = [
            {
                "number": 5,
                "mergeStateStatus": "CLEAN",
                "createdAt": "2026-03-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
            {
                "number": 4,
                "mergeStateStatus": "CLEAN",
                "createdAt": "2026-01-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
            {
                "number": 6,
                "mergeStateStatus": "CLEAN",
                "createdAt": "2026-02-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
        ]
        out, _ = _run_truncate_fleet([5, 4, 6], fleet)
        assert json.loads(out) == [4, 6, 5], f"keep 面须 createdAt 升序 [4,6,5]，实际 {out}"

    def test_fork_and_do_not_merge_stay_out_of_behind_slot(self) -> None:
        """fork / do-not-merge 的 behind 候选不占 behind 槽（留在 keep，等待
        下一轮），可收敛候选不被饿死（round-1 P1-2 行为面）。"""
        fleet = [
            {
                "number": 1,
                "mergeStateStatus": "BEHIND",
                "createdAt": "2025-12-01T00:00:00Z",
                "isCrossRepository": True,
                "labels": [],
            },  # 最老但 fork → 不入槽
            {
                "number": 2,
                "mergeStateStatus": "BEHIND",
                "createdAt": "2026-01-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [{"name": "do-not-merge"}],
            },  # 次老但逃生舱 → 不入槽
            {
                "number": 3,
                "mergeStateStatus": "BEHIND",
                "createdAt": "2026-02-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },  # 可收敛 → 入槽
        ]
        out, _ = _run_truncate_fleet([1, 2, 3], fleet)
        assert json.loads(out) == [1, 2, 3], (
            f"fork/do-not-merge behind 候选留在 keep 面 + 唯一可收敛者入槽："
            f"期望 [1,2,3]（keep=[1,2] oldest=[3]），实际 {out}"
        )

    def test_missing_created_at_sorts_oldest(self) -> None:
        """createdAt 缺失按最旧排序（空串排序首，fail-open 只影响相互排序）。"""
        fleet = [
            {"number": 1, "mergeStateStatus": "BEHIND", "isCrossRepository": False, "labels": []},
            {
                "number": 2,
                "mergeStateStatus": "BEHIND",
                "createdAt": "2026-01-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
        ]
        out, _ = _run_truncate_fleet([1, 2], fleet)
        assert json.loads(out) == [1], f"createdAt 缺失(#1)视为最旧 → behind 槽取 #1，实际 {out}"

    def test_fleet_fetch_failure_degrades_to_original_list(self) -> None:
        """fleet 取数失败降级：回传原列表（单飞腿仍串行，只损失 FIFO 严格性）。"""
        out, err = _run_truncate_fleet([7, 8, 9], None)
        assert json.loads(out) == [7, 8, 9], f"降级必须保持原列表，实际 {out}"
        assert "fleet state fetch failed" in err, "降级必须打 ::warning:: 可观测"

    def test_mid_sweep_race_pr_kept_with_warning(self) -> None:
        """舰队竞态（lead 审查 P3-①）：扫描与 fleet 取数之间消失的 PR 不被
        jq 静默吞掉——留在输出面（createdAt 缺失按最旧排首，权威分类在
        per-PR triage）并打警告。"""
        fleet = [
            {
                "number": 1,
                "mergeStateStatus": "CLEAN",
                "createdAt": "2026-01-01T00:00:00Z",
                "isCrossRepository": False,
                "labels": [],
            },
            # PR 2 在两次取数之间被并行腿合并 → fleet 缺席
        ]
        out, err = _run_truncate_fleet([1, 2], fleet)
        assert sorted(json.loads(out)) == [1, 2], (
            f"fleet 缺席 PR 必须保留在 sweep 输出（per-PR triage 决定 skip），实际 {out}"
        )
        assert "fleet race" in err and "2" in err, (
            f"缺席 PR 必须计数打 ::warning::（可观测），实际 stderr: {err}"
        )


class TestBehindSweepBrakeContract:
    """queue 退役批 1（BEHIND 刹车）：sweep 级 update-branch 预算上限。

    事件腿舰队化后一个 sweep 可能带出多个 behind 腿；无上限时会连环触发
    多次 CI 全量重跑打满 self-hosted 池。刹车 = 每 sweep 最多 2 个
    update-branch，超限候选绿腿跳过留下一轮收敛。
    """

    def _behind_run(self) -> str:
        return _step(_load(), "Handle BEHIND PR (update-branch self-heal)")["run"]

    def test_brake_cap_is_two(self) -> None:
        """sweep 预算上限 = 2（常量 UPDATE_BRANCH_SWEEP_CAP=2）。"""
        assert "UPDATE_BRANCH_SWEEP_CAP=2" in self._behind_run(), (
            "BEHIND 步必须有 sweep 级 update-branch 预算上限（cap=2）"
        )

    def test_brake_counts_via_run_jobs_api(self) -> None:
        """计数载体 = 本 run 的 jobs API（matrix 腿是独立 job，本地文件不可共享）。

        与 actions/auto-merge 自排除的 /runs/$RUN_ID 先例同款：concurrency
        组串行 + max-parallel:1 保证计数时无并发腿。
        """
        run = self._behind_run()
        assert "actions/runs/$RUN_ID/jobs" in run, (
            "刹车计数必须经本 run 的 jobs API（跨 matrix 腿共享计数面）"
        )
        env = _step(_load(), "Handle BEHIND PR (update-branch self-heal)").get("env") or {}
        assert env.get("RUN_ID") == "${{ github.run_id }}", (
            "RUN_ID env 必须接线 github.run_id（jobs API 计数锚点）"
        )

    def test_brake_counts_marker_step_not_behind_step(self) -> None:
        """预算计数锚点 = 标记步而非 BEHIND 主步（lead 审查 P3-③）。

        旧口径数 BEHIND 主步 conclusion==success——竞态退让（update-branch
        失败降级绿腿）与预算退让腿同样 success，白占预算名额，真候选被挤到
        下一轮。计数必须锚定「update-branch executed (budget marker)」标记
        步：该步仅在 behind.outputs.executed=='true'（真正执行成功）时运行。
        """
        run = self._behind_run()
        assert 'BEHIND_MARKER_STEP_NAME="update-branch executed (budget marker)"' in run, (
            "计数锚点必须是标记步名（BEHIND_MARKER_STEP_NAME）"
        )
        data = _load()
        steps = data["jobs"]["auto-merge"]["steps"]
        names = [str(s.get("name")) for s in steps]
        assert "update-branch executed (budget marker)" in names, (
            "必须存在预算标记步（真执行腿才 success，供 jobs API 计数区分）"
        )
        marker = next(s for s in steps if s.get("name") == "update-branch executed (budget marker)")
        assert str(marker.get("if", "")).strip() == "steps.behind.outputs.executed == 'true'", (
            "标记步必须以 behind.outputs.executed 为门（竞态退让腿 executed 为空 → 不计数）"
        )
        behind_step = _step(_load(), "Handle BEHIND PR (update-branch self-heal)")
        assert behind_step.get("id") == "behind", "BEHIND 主步必须有 id=behind（标记步引用其输出）"
        # executed=true 只在 update-branch 成功后写入（竞态退让分支不写）
        assert 'echo "executed=true" >> "$GITHUB_OUTPUT"' in run
        race_branch = run.split("likely raced with a parallel leg", 1)[1].split("fi", 1)[0]
        assert "executed=true" not in race_branch, "竞态退让分支不得置 executed（不占预算）"

    def test_brake_exhausted_skips_green(self) -> None:
        """超限分支必须绿腿跳过（行为级：mock 预算耗尽的 jobs 响应跑完整步脚本）。

        lead 审查 P3-④（旧断言不可证伪）：旧形态在 "budget exhausted" 后
        现场查 "exit 0"，其命中必然来自脚本尾部的成功路径 exit——任何实现
        都能通过。行为级断言：用耗尽的 jobs mock 跑真实步脚本（gh/jq 命令
        打桩），必须零个 update-branch 调用且退出码 0。
        """
        import tempfile

        script = self._behind_run()
        exhausted_jobs = json.dumps(
            {
                "count": 2,
                "jobs": [
                    {
                        "name": f"Auto Merge PR (3) / {i}",
                        "steps": [
                            {
                                "name": "update-branch executed (budget marker)",
                                "conclusion": "success",
                            }
                        ],
                    }
                    for i in range(2)
                ],
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            shim = Path(tmp) / "bin"
            shim.mkdir()
            calls = Path(tmp) / "calls.log"
            # gh 打桩：jobs API 回耗尽 mock；update-branch 记录调用（必须零次）
            (shim / "gh").write_text(
                "#!/usr/bin/env bash\n"
                'if [ "$1" = "api" ]; then printf \'%s\\n\' '
                + _sh_quote(exhausted_jobs)
                + "; exit 0; fi\n"
                'if [ "$1" = "pr" ] && [ "$2" = "update-branch" ]; then echo update-branch >> '
                + _sh_quote(str(calls))
                + "; exit 0; fi\n"
                "exit 0\n",
                encoding="utf-8",
            )
            (shim / "gh").chmod(0o755)
            env = {
                **os.environ,
                "PATH": f"{shim}:{os.environ['PATH']}",
                "GH_TOKEN": "stub",
                "REPO": "hdot123/infraro-core",
                "PR_NUMBER": "77",
                "RUN_ID": "424242",
                "RUNNER_TEMP": tmp,
                "GITHUB_OUTPUT": str(Path(tmp) / "out.txt"),
            }
            proc = subprocess.run(
                ["bash", "-c", script],
                capture_output=True,
                text=True,
                env=env,
                timeout=30,
            )
            assert proc.returncode == 0, (
                f"预算耗尽腿必须绿腿退出，实际 {proc.returncode}\nstdout: {proc.stdout}\nstderr: {proc.stderr}"
            )
            assert "budget exhausted" in proc.stdout, (
                f"必须命中预算耗尽分支（mock USED=2/cap=2）\nstdout: {proc.stdout}"
            )
            assert not calls.exists() or calls.read_text(encoding="utf-8").strip() == "", (
                "预算耗尽腿禁止执行 update-branch（超限候选留下一轮 sweep）"
            )

    def test_brake_fetch_failure_fails_open(self) -> None:
        """取数失败 fail-open（行为级：jobs API 失败 → USED=0 → 放行 update-branch）。

        lead 审查 P3-④（旧断言不可证伪）：旧形态在 "fetch failed" 后按
        "fi" 切窗口查 USED=0/exit 1——窗口切分依赖实现细节且任何 USED=0
        赋值都能混过（后续正常路径必有变量）。行为级断言：gh api 全失败
        的 mock 跑真实步脚本，必须以 USED=0 放行（update-branch 被调用）
        且零红腿。
        """
        import tempfile

        script = self._behind_run()
        with tempfile.TemporaryDirectory() as tmp:
            shim = Path(tmp) / "bin"
            shim.mkdir()
            calls = Path(tmp) / "calls.log"
            (shim / "gh").write_text(
                "#!/usr/bin/env bash\n"
                'if [ "$1" = "api" ]; then echo "network down" >&2; exit 1; fi\n'
                'if [ "$1" = "pr" ] && [ "$2" = "update-branch" ]; then echo ok >> '
                + _sh_quote(str(calls))
                + "; exit 0; fi\n"
                "exit 0\n",
                encoding="utf-8",
            )
            (shim / "gh").chmod(0o755)
            env = {
                **os.environ,
                "PATH": f"{shim}:{os.environ['PATH']}",
                "GH_TOKEN": "stub",
                "REPO": "hdot123/infraro-core",
                "PR_NUMBER": "78",
                "RUN_ID": "424243",
                "RUNNER_TEMP": tmp,
                "GITHUB_OUTPUT": str(Path(tmp) / "out.txt"),
            }
            proc = subprocess.run(
                ["bash", "-c", script],
                capture_output=True,
                text=True,
                env=env,
                timeout=30,
            )
            assert proc.returncode == 0, (
                f"取数失败必须 fail-open 绿腿（USED=0 放行），实际 {proc.returncode}\n"
                f"stdout: {proc.stdout}\nstderr: {proc.stderr}"
            )
            assert "fail-open this leg" in proc.stdout, "必须打 fail-open 可观测日志"
            assert calls.exists() and calls.read_text(encoding="utf-8").strip() == "ok", (
                "USED=0 放行时 update-branch 必须被执行（fail-open ≠ 跳过动作）"
            )
            out = Path(tmp, "out.txt")
            assert "executed=true" in out.read_text(encoding="utf-8"), (
                "放行且执行成功必须置 executed=true（计入预算）"
            )

    def test_brake_jq_failure_falls_back_zero(self) -> None:
        """计数 jq 失败回退 0（lead 审查 P3-②，fail-open 契约）。

        旧形态 `USED=$(jq ...)` 无兜底：jq 对形状漂移输入非零退出时，
        set -e 在赋值处红腿——违反「刹车是限流守卫非安全门，不红腿断
        合并链」的既定契约。必须有 `|| echo 0` 兜底。
        """
        run = self._behind_run()
        assert "|| echo 0" in run, (
            "预算计数 jq 必须带 || echo 0 失败回退（fail-open 契约，lead 审查 P3-②）"
        )

    def test_race_guard_preserved(self) -> None:
        """竞态守卫语义不变：update-branch 失败降级绿腿（VAL-428-004 兼容）。"""
        run = self._behind_run()
        assert "if ! gh pr update-branch" in run and "exit 0" in run
