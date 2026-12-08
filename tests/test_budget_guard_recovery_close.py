"""budget-guard 恢复即关契约测试（Issue #125 方案 A）。

背景：actions-budget-guard.yml 的开单逻辑此前只有"违规→开单/追加评论"
分支；某周恢复合规后，上一违规窗口遗留的 open 告警单永远不会被自动关闭。

契约（本套测试钉死）：
- else 分支（零违规）必须搜索本仓 open 状态、label 为 automation、标题匹配
  "Actions budget alert:" 前缀的 issue（与开单分支同构的标题指纹幂等查重）
- 命中则对每张执行 gh issue close --comment（评论携带本周 SUMMARY 报告并
  说明这是恢复窗口自动关闭）
- 找不到则维持幂等 no-op 日志

模式先例：tests/test_engine_authorization_gate_contract.py 的 B 面契约测试
（解析 yml 提取 run 脚本后断言字符串锚点，如 'in:title \\"${ALERT_TITLE}\\"'）。
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

import yaml

pytestmark = __import__("pytest").mark.security

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "actions-budget-guard.yml"


def _run_script() -> str:
    """提取预算守卫 job 主 step 的 run 脚本（契约测试被测对象）。"""
    doc: dict[str, Any] = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = doc["jobs"]["budget-report"]["steps"]
    run_steps = [s for s in steps if s.get("run")]
    assert run_steps, "budget-report job 必须有 run 脚本 step"
    return run_steps[-1]["run"]


class TestBudgetGuardRecoveryClose:
    """恢复即关（Issue #125 方案 A）：零违规窗口自动关闭遗留告警单。"""

    def test_else_branch_searches_stale_alerts_by_title_fingerprint(self) -> None:
        """else 分支必须按标题前缀指纹搜索 open 告警单（与开单分支同构）。"""
        script = _run_script()
        assert 'in:title \\"Actions budget alert:\\"' in script, (
            'else 分支必须以 in:title "Actions budget alert:" 搜索串查重'
            "（与现有开单分支的标题指纹幂等模式同构）"
        )

    def test_else_branch_closes_with_recovery_comment(self) -> None:
        """命中遗留告警单时执行 gh issue close --comment，评论含恢复说明。"""
        script = _run_script()
        assert "gh issue close" in script, "else 分支必须关闭遗留告警单"
        assert 'gh issue close "${ALERT}"' in script, (
            "必须对搜索命中的每张告警单执行关闭（STALE_ALERTS 循环变量）"
        )
        assert "--comment" in script, "关闭必须带恢复报告评论"
        assert "Recovery window" in script, "评论必须说明这是恢复窗口自动关闭"
        assert "${SUMMARY}" in script, "恢复评论必须携带本周 SUMMARY（No violations 结论 + 表格）"

    def test_else_branch_search_scopes_open_state_and_label(self) -> None:
        """搜索必须限定 open 状态 + automation label（不误关历史/其他单）。"""
        script = _run_script()
        assert "--state open" in script, "搜索必须限定 open 状态"
        assert '--label "${LABEL}"' in script, "搜索必须带 automation label"

    def test_else_branch_noop_when_no_stale_alert(self) -> None:
        """未命中时保持幂等 no-op 日志（不因搜索失败破坏工作流）。"""
        script = _run_script()
        assert "STALE_ALERTS=$(gh issue list" in script, (
            "搜索结果必须先落入变量再判空（容忍 gh 失败的 || echo 兜底）"
        )
        assert '|| echo ""' in script, "gh issue list 失败必须兜底为空串（fail-open）"
        assert "idempotent no-op" in script, "未命中路径保留幂等 no-op 日志锚点"

    def test_violation_branch_untouched(self) -> None:
        """开单分支（违规路径）的幂等结构不受本次改动影响。"""
        script = _run_script()
        assert 'if [ -n "$VIOLATIONS" ]; then' in script, "违规分支结构保持"
        assert "gh issue create" in script and "gh issue comment" in script, (
            "开单/追加评论幂等结构保持"
        )

    def test_close_loop_covers_all_matches(self) -> None:
        """循环关闭全部命中（正常一张，历史残留多张也全关）。"""
        script = _run_script()
        assert "for ALERT in $STALE_ALERTS; do" in script, "必须循环处理全部命中"
        assert "done" in script, "循环必须闭合"


class TestBudgetGuardBillingSplit:
    """计费口径修正（INFRA-1314）：阈值只对 GitHub-hosted 计费分钟生效。

    背景：此前分钟数 = run 墙钟时长（run_started_at→updated_at）累加，把
    self-hosted runner 的免费时长全额计入预算。上窗口 infraro-core 全部
    workflow 跑 [pve-linux]，墙钟 7000 min/周触发 2000 min
    阈值假告警——实际该仓计费分钟为 0（GitHub 不对自建 runner 计费）。

    契约（本套测试钉死）：
    - 计费分钟来源 = 逐 run /timing API 的 billable 总毫秒（self-hosted run
      的 billable 为空对象 → jq add // 0 → 0 分钟）
    - 墙钟秒仅作全 runner 活跃信号列示（wall min 列），不进任何阈值判定
    - timing 单 run 拉取失败按 0 计并累计告警（fail-open 低估，不假报违规）
    """

    def test_billed_minutes_sourced_from_timing_api(self) -> None:
        """计费分钟必须取自 /timing billable 毫秒，而非墙钟代理。"""
        script = _run_script()
        assert "/actions/runs/${run_id}/timing" in script, (
            "计费分钟必须逐 run 调 /timing API（billable.total_ms）"
        )
        assert "[.billable[].total_ms] | add // 0" in script, (
            "billable 聚合口径：空对象（self-hosted）归 0，多平台求和"
        )

    def test_threshold_uses_billed_ms_not_wall_seconds(self) -> None:
        """分钟阈值判定只看 billed_ms 换算的分钟，墙钟只列示。"""
        script = _run_script()
        assert "minutes=$(( billed_ms / 60000 ))" in script, (
            "阈值分钟必须由 billed_ms 换算（毫秒→分钟）"
        )
        assert "wall_minutes=$(( wall_seconds / 60 ))" in script, "墙钟秒只换算为 wall_minutes 列示"
        assert 'if [ "$minutes" -gt "$PER_REPO_MAX_MINUTES" ]; then' in script, (
            "单仓阈值判定变量必须是 billed minutes"
        )
        assert '"$TOTAL_MINUTES" -gt "$ACCOUNT_MAX_MINUTES"' in script, (
            "账号总阈值判定变量必须是 billed minutes 累加"
        )

    def test_timing_failure_records_gap_not_zero(self) -> None:
        """P8-T5 缺口化（2026-11-08）：单 run timing 失败计费分钟记缺失
        （-1 哨兵 = unbilled gap），不按 0 计（0 会把「取数失败」伪装成
        「免费跑完」——token 失效窗口整周显 0 分钟「健康」的 fail-open
        病单点名形态）；TIMING_FETCH_FAILED 计数器与 gap 仓点名保留。"""
        script = _run_script()
        assert "TIMING_FETCH_FAILED=0" in script, "计数器初始化存在"
        assert "TIMING_FETCH_FAILED=$((TIMING_FETCH_FAILED + 1))" in script, "单 run 失败递增计数器"
        assert "BILLED_MS=-1" in script, "失败 run 计费分钟必须置 -1 缺口哨兵（不按 0 计）"
        assert "if ($5>=0) b[$1]+=$5; else g[$1]++" in script, (
            "gap run 计费列必须排除出阈值求值（缺失 ≠ 0）"
        )
        assert "TIMING_GAP_REPOS" in script, "gap 仓点名变量在位"

    def test_summary_labels_gap_as_underestimate(self) -> None:
        """汇总把缺口注记为「低估面」（不显健康）；报告仓数与清单一致（25）。"""
        script = _run_script()
        assert "UNDER-ESTIMATED" in script, "缺口注记必须点名阈值为低估面（非健康）"
        assert "unbilled runs (gap)" in script, "汇总表必须有 unbilled-run（gap）列"
        assert "${FETCHED_OK}/25" in script, (
            "Repos scanned 分母必须与 25 仓清单一致（27/25/27 病单收敛）"
        )

    def test_wall_minutes_column_labelled_not_threshold(self) -> None:
        """汇总表把两列分清：wall min（全 runner）与 billed min（hosted）。"""
        script = _run_script()
        assert "wall min (all runners)" in script, "墙钟列必须标注覆盖全 runner"
        assert "billed min (hosted)" in script, "计费列必须标注仅 hosted"

    def test_failure_rate_semantics_unchanged(self) -> None:
        """失败率阈值继续覆盖全部 run（健康信号与计费无关）。"""
        script = _run_script()
        assert (
            'if [ "$completed" -gt 0 ] && [ "$rate" -gt "$MAX_FAILURE_RATE_PCT" ]; then' in script
        ), "失败率判定结构保持"
        assert '"$rate" -gt "$MAX_FAILURE_RATE_PCT"' in script


def _code_lines(text: str) -> list[str]:
    """剥整行注释（防「注释刷绿」：只对非注释行做锚点断言）。"""
    return [ln for ln in text.splitlines() if not ln.strip().startswith("#")]


class TestBudgetIssueOpenBranch:
    """开单分支现状锁（F-21 未裁口径）：EXISTING 检索形态按现状钉死。

    与 test_violation_branch_untouched 互补——该用例锁分支结构存在性，本类
    锁开单域关键行字节形态。GOV F-21（检索 `|| echo ""` 吞错）未裁不动工：
    本类把现状锁死，将来 S1c 修单落地时由彼单反转此锁。
    """

    def test_title_fingerprint_literal_in_place(self) -> None:
        """① TITLE 指纹锁：窗口标题字面在场（每窗口一个 open issue 的幂等键）。"""
        script = _run_script()
        assert 'TITLE="Actions budget alert: ${SINCE} ~ ${UNTIL}"' in script, (
            "开单分支标题指纹必须保持既有字面（幂等开单的标题键）"
        )

    def test_existing_search_form_pinned_as_is(self) -> None:
        """② EXISTING 检索锁：in:title 指纹＋gh issue list＋`|| echo ""` 吞错
        形态现状钉死（F-21 未裁口径——将来修 S1c 时此锁反转由彼单处理）。"""
        script = _run_script()
        assert "EXISTING=$(gh issue list" in script, "EXISTING 检索变量形态保持"
        assert '--search "in:title \\"${TITLE}\\"" --json number' in script, (
            "查重必须按标题指纹（in:title）检索 open issue"
        )
        assert '|| echo ""' in script, (
            "检索失败吞错形态按现状钉死（F-21 未裁不动工；修单落地时反转本锁）"
        )

    def test_issue_create_and_echo_in_place(self) -> None:
        """③ gh issue create＋成功回显在场（开单动作与可观测回显）。"""
        script = _run_script()
        assert "gh issue create" in script, "开单分支必须有 gh issue create"
        assert 'echo "Opened budget alert issue: ${CREATED}"' in script, (
            "开单成功必须回显 issue 链接（可观测性锚点）"
        )


class TestThresholdGuard:
    """刀9-② S1/S1b 行为锁：可达率门槛＋月窗双档＋timeout 预算重排。"""

    def test_s1b_timeout_45_minutes(self) -> None:
        """④ S1b：timeout-minutes == 45（月窗双档预算；INFRA-1314 依据）。"""
        doc: dict[str, Any] = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        job = doc["jobs"]["budget-report"]
        assert job["timeout-minutes"] == 45, (
            "timeout-minutes 必须 45（30 → 45：月窗双档预算，INFRA-1314）"
        )

    def test_s1b_timing_retry_and_pagination_forms(self) -> None:
        """④ S1b：timing 有界重试（for attempt in 1 2＋sleep 15）＋--paginate
        每仓一次会话形态在场；既有缺口语义（BILLED_MS=-1/TIMING_FETCH_FAILED）
        不因重试回归（P8-T5 口径不变）。"""
        script = _run_script()
        assert "for attempt in 1 2" in script, "timing 拉取必须包 2 次有界重试"
        assert "sleep 15" in script, "重试间退避 sleep 15"
        assert "--paginate" in script, "run 级 --paginate 每仓一次会话形态维持在场"
        assert "BILLED_MS=-1" in script, "缺口语义哨兵不回归（P8-T5）"
        assert "TIMING_FETCH_FAILED" in script, "缺口计数器不回归（P8-T5）"

    def _run_workflow_script(
        self,
        tmp_path: Path,
        gh_mode: str,
        day_of_month: str = "19",
        runs_rows: list[tuple[str, str, str, str, str, str]] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """沙箱执行 run 脚本：PATH 注入 fake gh＋fake date 垫片（BSD date 无 -d
        的垫片先例=方案 F10 注记）；env 指向 temp GITHUB_STEP_SUMMARY。

        day_of_month：fake date +%d 输出（默认 '19'，既有用例行为不变）；修1
        八进制用例传 '08' 复现零填充日八进制崩溃。
        runs_rows：可达仓 runs 样本，元组 = (repo, run_id, conclusion,
        wall_seconds, created_epoch, billed_ms)；fake gh 按 created= 过滤参数
        供样（拉取窗口行为可见），timing 按 URL run_id 供 billed 毫秒。
        """
        script = _run_script()
        sandbox = tmp_path / "bin"
        sandbox.mkdir(parents=True, exist_ok=True)

        # 25 仓全集（与 workflow REPOS 清单同源）：fake gh 需识别全部仓名才能
        # 对不可达仓返回 exit 1。
        all_repos = [
            "infraro-core",
            "infraro",
            "webhook",
            "workbot",
            "tiku",
            "jiaoxue",
            "wangguan",
            "cloudflare-12-work-1",
            "linear-dashboard",
            "youzy",
            "gateway-admin",
            "cf-registry",
            "global-kb",
            "cf-pages-site",
            "MyProject",
            "github",
            "go-to-cj",
            "DigitalPlat-Domains-auto-renew",
            "Service-Map",
            "oed-doc",
            "TwinAnchor",
            "Openclaw",
            "e2v",
            "pass-env",
            "meskills",
        ]
        reachable_repos = (
            ["infraro-core", "webhook"]
            if gh_mode == "2of25"
            # 24/25 正常态：真实清单前 24 仓可达、仅 meskills 不可达
            else all_repos[:24]
        )
        reachable = set(reachable_repos)

        if runs_rows is None:
            # 既有用例默认样本：单行周内 run（60s 计费＝1 min，无违规）
            runs_rows = [("infraro-core", "111", "success", "3600", "1792000500", "60000")]

        # 可达仓样本落 TSV 数据文件（真制表符，避免多层转义）：
        # runs_<repo>.tsv 列 = run_id/conclusion/wall_seconds/created_epoch
        # （对应真实 gh --jq 输出四列）；timing_<repo>.tsv 列 = run_id/billed_ms
        for repo in reachable:
            rows = [row for row in runs_rows if row[0] == repo]
            runs_tsv = sandbox / f"runs_{repo}.tsv"
            runs_tsv.write_text(
                "".join(
                    f"{rid}\t{c}\t{ws}\t{created}\n" for (_r, rid, c, ws, created, _ms) in rows
                ),
                encoding="utf-8",
            )
            timing_tsv = sandbox / f"timing_{repo}.tsv"
            timing_tsv.write_text(
                "".join(f"{rid}\t{ms}\n" for (_r, rid, _c, _ws, _created, ms) in rows),
                encoding="utf-8",
            )

        # 静态 fake gh：按 URL 解析 repo/run_id；runs 请求按 created= 参数过滤
        # 供样（$4>=起点 epoch）；timing 按 run_id 查表；issue 命令族 exit 0
        # （list 无输出→EXISTING 空→create 打印假 URL）；runs 数据文件缺失＝
        # 不可达仓 exit 1。
        gh_sh = sandbox / "gh"
        gh_sh.write_text(
            "#!/usr/bin/env bash\n"
            'dir="$(dirname "$0")"\n'
            'args=" $* "\n'
            'case "$args" in\n'
            '  *" issue "*)\n'
            '    case "$args" in *" issue list "*) : ;; *) printf "https://fake-issue/1\\n" ;; esac\n'
            "    exit 0;;\n"
            "esac\n"
            'repo=""\n'
            'rid=""\n'
            'for a in "$@"; do\n'
            '  case "$a" in\n'
            "    repos/hdot123/*/actions/runs/*/timing)\n"
            '      rid="${a%/*}"; rid="${rid##*/}"; repo="${a#repos/hdot123/}"; repo="${repo%%/*}";;\n'
            '    repos/hdot123/*) repo="${a#repos/hdot123/}"; repo="${repo%%/*}";;\n'
            "  esac\n"
            "done\n"
            "if printf '%s\\n' \"$@\" | grep -q '/timing'; then\n"
            "  if awk -F'\\t' -v r=\"$rid\" '$1==r{print $2; found=1} END{exit found?0:1}' \\\n"
            '      "$dir/timing_${repo}.tsv"; then exit 0; fi\n'
            "  printf '0\\n'; exit 0\n"
            "fi\n"
            "if printf '%s\\n' \"$@\" | grep -q 'actions/runs'; then\n"
            '  [ -f "$dir/runs_${repo}.tsv" ] || exit 1\n'
            '  since=""\n'
            '  for a in "$@"; do case "$a" in created=*) since="${a#created=}";; esac; done\n'
            '  ts=$(date -u -d "${since#>=}" +%s 2>/dev/null || echo 0)\n'
            "  awk -F'\\t' -v t=\"$ts\" '$4>=t' \"$dir/runs_${repo}.tsv\"\n"
            "  exit 0\n"
            "fi\n"
            "exit 0\n",
            encoding="utf-8",
        )
        gh_sh.chmod(0o755)

        # fake date 垫片：按调用形态给固定输出。沙盒锚定时间线（周窗 7 天）：
        #   UNTIL=2026-11-19（+%Y-%m-%d 无 -d）；SINCE=-7 days→2026-11-12；
        #   MONTH_SINCE=-18 days（day=19）→2026-11-01；epoch 映射：
        #   -d 2026-11-12 +%s→1792000000（WEEK_TS）；-d 2026-11-01 +%s→
        #   1791000000（MONTH_TS）。day=08 时（修1 后）月起点派生=-7 days→
        #   2026-11-12（FETCH_SINCE 与 SINCE 同值，八进制用例只断言 rc/报错面）。
        fake_now = "2026-11-19"
        date_sh = sandbox / "date"
        date_sh.write_text(
            "#!/usr/bin/env bash\n"
            'args="$*"\n'
            'case "$args" in\n'
            f'  *"+%d") echo "{day_of_month}"; exit 0;;\n'
            '  *"-d -18 days"*) echo "2026-11-01"; exit 0;;\n'
            f'  *"-d -7 days"*|*"-d -${{WINDOW_DAYS}} days"*|*"-d -1 day"*|*"-d -0 day"*) '
            f'echo "2026-11-12"; exit 0;;\n'
            '  *"-d 2026-11-01"*) echo "1791000000"; exit 0;;\n'
            '  *"-d 2026-11-12"*) echo "1792000000"; exit 0;;\n'
            '  *"+%s"*) echo "1792000000"; exit 0;;\n'
            f'  *"+%Y-%m-%d") echo "{fake_now}"; exit 0;;\n'
            "esac\n"
            f'echo "{fake_now}"\n',
            encoding="utf-8",
        )
        date_sh.chmod(0o755)

        summary = tmp_path / "summary.md"
        proc = subprocess.run(
            ["bash", "-c", script],
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "PATH": f"{sandbox}:{os.environ['PATH']}",
                "GITHUB_STEP_SUMMARY": str(summary),
                "HOME": str(tmp_path),
                "WINDOW_DAYS": "7",
            },
            timeout=120,
        )
        return proc

    def test_s1_fetch_ratio_refuses_degraded_window(self, tmp_path: Path) -> None:
        """⑤ S1① 行为锁：2/25 可达态（<0.5 门槛）→ ::error::＋拒报 rc=1。"""
        proc = self._run_workflow_script(tmp_path, gh_mode="2of25")
        combined = proc.stdout + proc.stderr
        assert proc.returncode == 1, (
            f"2/25 降级态必须拒报（rc=1）；实际 rc={proc.returncode}，stderr={proc.stderr[-800:]}"
        )
        assert "::error::" in combined, "拒报必须走 ::error:: 注解"
        assert "below minimum fetch ratio" in combined, "错误文案必须点名低于最小可达率门槛"

    def test_s1_fetch_ratio_allows_healthy_window(self, tmp_path: Path) -> None:
        """⑤ S1① 行为锁：24/25 可达态（≥0.5）→ 正常聚合 rc=0＋Repos scanned 24/25。"""
        proc = self._run_workflow_script(tmp_path, gh_mode="24of25")
        assert proc.returncode == 0, (
            f"24/25 正常态必须正常聚合（rc=0）；实际 rc={proc.returncode}，stderr={proc.stderr[-800:]}"
        )
        assert "Repos scanned: 24/25" in proc.stdout + proc.stderr, (
            "汇总必须报告 Repos scanned: 24/25"
        )

    def test_s1_fetch_ratio_env_plumbing(self) -> None:
        """⑤ S1①：BUDGET_MIN_FETCH_RATIO 兜底形态＋step env 映射行在场。"""
        script = _run_script()
        assert 'BUDGET_MIN_FETCH_RATIO="${BUDGET_MIN_FETCH_RATIO:-0.5}"' in script, (
            "门槛必须有 ${BUDGET_MIN_FETCH_RATIO:-0.5} 兜底形态"
        )
        workflow_raw = WORKFLOW.read_text(encoding="utf-8")
        assert "BUDGET_MIN_FETCH_RATIO: ${{ inputs.min_fetch_ratio || '0.5' }}" in workflow_raw, (
            "step env 必须映射 dispatch input min_fetch_ratio（缺省 0.5）"
        )
        assert "min_fetch_ratio:" in workflow_raw, "workflow_dispatch inputs 必须含 min_fetch_ratio"

    def test_s1_month_window_dial_constants(self) -> None:
        """⑥ S1②：月档常量与月桶表达式在场（剥注释后扫，防注释刷绿）。"""
        script = _run_script()
        code = "\n".join(_code_lines(script))
        assert "MONTH_BUDGET_MIN=3000" in code, "hosted 月额度常量 MONTH_BUDGET_MIN=3000 在场"
        assert "MONTH_EARLY_WARN_MIN=2400" in code, "80% 早警常量 MONTH_EARLY_WARN_MIN=2400 在场"
        assert "if ($6>=mts && $5>=0) mb+=$5" in code, (
            "月桶第二道 awk 表达式（created 分桶求和）在场"
        )
        assert "MONTH_EARLY_WARN_MIN" in code and "-ge" in code, (
            "月判定比较行（-ge MONTH_EARLY_WARN_MIN）在场"
        )
        assert "ACCOUNT_MONTH_WINDOW_DAYS" in script, (
            "月窗口径注释（ACCOUNT_MONTH_WINDOW_DAYS=账单月至今）在场"
        )

    def test_s1_tsv_created_column_and_second_awk(self) -> None:
        """⑥ S1②：TSV 第 6 列 created 时间戳（--jq 扩列）＋独立第二道月桶 awk。"""
        script = _run_script()
        assert 'sub("\\\\.[0-9]+Z$"; "Z")' in script or "fromdateiso8601 | tostring" in script, (
            "--jq 表达式必须扩列 created 时间戳（第 6 列）"
        )
        assert "awk -F'\\t' -v mts=\"$MONTH_TS\"" in script, (
            "月桶必须是独立第二道 awk（既有聚合 awk 行零改动）"
        )
        assert 'MONTH_BILLED_MIN=$(( $(cat "$MONTH_AGG") / 60000 ))' in script, (
            "月累计分钟 = 月桶毫秒和 / 60000"
        )


class TestOctalDayOfMonthGuard:
    """刀9-②r1 修1（blocking-1）：月起点派生八进制崩溃修复。

    背景：`$(( $(date -u +%d) - 1 ))` 在每月 UTC 8/9 日把零填充 `08`/`09`
    当八进制（value too great for base），`set -euo pipefail` 下周守卫整段
    死——无周报、无告警、红腿被误归因 token/网络。

    契约（本套测试钉死）：
    - :101 域月起点派生必须带 `10#` 强制十进制基（非注释行）；
    - 沙盒行为锁：fake date +%d 返回 '08' 时健康态（24/25 可达）整段 run
      脚本 rc=0，且 stderr 无八进制报错；
    - 既有用例默认 day='19' 行为不变（既有 12 用例零破坏）。
    """

    def test_octal_day_decimal_base_form_in_place(self) -> None:
        """修1 存在性锁：月起点派生行带 10# 十进制基（剥注释后非注释行）。"""
        script = _run_script()
        code = "\n".join(_code_lines(script))
        assert "10#$(date -u +%d)" in code, (
            "月起点派生必须为 10#$(date -u +%d) 十进制基形态（零填充 08/09 日崩溃根修）"
        )

    def test_octal_day_08_sandbox_run_succeeds(self, tmp_path: Path) -> None:
        """修1 行为锁：day=08（零填充）健康态整段 rc=0 且无八进制报错。"""
        proc = self._run_workflow_script_sandbox(tmp_path, day_of_month="08")
        combined = proc.stdout + proc.stderr
        assert proc.returncode == 0, (
            f"day=08 月起点派生必须十进制解析（rc=0）；实际 rc={proc.returncode}，"
            f"stderr={proc.stderr[-800:]}"
        )
        assert "value too great for base" not in combined, (
            "day=08 不得再触发八进制解析崩溃（value too great for base）"
        )
        assert "Repos scanned: 24/25" in combined, "健康态周报照常产出（守卫不死）"

    def test_octal_day_19_default_unchanged(self, tmp_path: Path) -> None:
        """修1 既有行为锁：day='19'（无零填充）健康态 rc=0 不回归。"""
        proc = self._run_workflow_script_sandbox(tmp_path, day_of_month="19")
        combined = proc.stdout + proc.stderr
        assert proc.returncode == 0, f"day=19 既有行为不得回归；stderr={proc.stderr[-800:]}"
        assert "value too great for base" not in combined

    @staticmethod
    def _run_workflow_script_sandbox(
        tmp_path: Path, day_of_month: str
    ) -> subprocess.CompletedProcess[str]:
        """复用 TestThresholdGuard 的沙盒垫片（同 fixture 形态，day 参数化）。"""
        guard = TestThresholdGuard()
        return guard._run_workflow_script(tmp_path, "24of25", day_of_month=day_of_month)


class TestMonthWindowFetchPlumbing:
    """刀9-②r1 修2（blocking-2）：拉取窗口接通月窗＋周桶守卫保 7 天语义。

    背景：现网唯一 created= 过滤是 7 天 SINCE，MONTH_SINCE/MONTH_TS 只喂月桶
    awk 与告警文案——月累计恒等于周值，「账号月累计（账单月至今）」文案与
    实际窗口不符（S1 根因码 budget_threshold_quota_mismatch 实未修复）。

    契约（本套测试钉死）：
    - 存在性锁：FETCH_SINCE=min(SINCE, MONTH_SINCE) 派生行、
      created=">=${FETCH_SINCE}"、WEEK_TS 派生、-v wts="$WEEK_TS"、$6>=wts
      全部在场（剥整行注释后断言，防注释刷绿）；
    - 行为锁：跨周样本（本周行＋月内早于周起点行）timing 计费使月累计
      ≥2400 → 输出含「月累计」违规行与 2400 早警文案；周档聚合（周
      TOTAL_MINUTES/单仓分钟）不含早于周起点的行；单周 sub-2400 不触发。
    """

    def test_fetch_since_derivation_and_created_filter_in_place(self) -> None:
        """修2 存在性锁①：FETCH_SINCE 派生行＋created= 换窗喂给拉取过滤。"""
        script = _run_script()
        code = "\n".join(_code_lines(script))
        assert "FETCH_SINCE=" in code, "FETCH_SINCE 派生行必须在场（拉取窗口=月窗∩周窗）"
        assert 'created=">=${FETCH_SINCE}"' in code, (
            "run 级拉取 created 过滤必须喂 FETCH_SINCE（月档拉取窗口接通）"
        )

    def test_week_bucket_guard_in_place(self) -> None:
        """修2 存在性锁②：WEEK_TS 派生行＋周聚合 awk 周起点守卫（-v wts＋$6>=wts）。"""
        script = _run_script()
        code = "\n".join(_code_lines(script))
        assert 'WEEK_TS=$(date -u -d "${SINCE}" +%s)' in code, (
            "周起点 epoch 派生 WEEK_TS 必须紧邻 SINCE 派生在场"
        )
        assert '-v wts="$WEEK_TS"' in code, "周聚合 awk 必须注入周起点守卫变量"
        assert "$6>=wts" in code, "周桶条件 $6>=wts 必须在场（周语义不因拉取窗口扩大漂移）"

    def test_month_window_cross_week_triggers_month_violation(self, tmp_path: Path) -> None:
        """修2 行为锁①：跨周样本触发月累计违规行（含 2400 与月额度 3000 语境）。

        沙盒锚定时间线（fake date）：UNTIL=2026-11-19、SINCE=2026-11-12（周
        起点 epoch 1792000000）、MONTH_SINCE=2026-11-01（epoch 1791000000）。
        样本：infraro-core 本周行 100 min（created 1792000500）＋月内早于周
        起点行 2400 min（created 1791000500）；周合计=100（<2000 单仓阈值），
        月合计=2500 ≥2400 早警线。
        """
        rows = [
            ("infraro-core", "111", "success", "3600", "1792000500", "6000000"),
            ("infraro-core", "112", "success", "3600", "1791000500", "144000000"),
        ]
        guard = TestThresholdGuard()
        proc = guard._run_workflow_script(tmp_path, "24of25", runs_rows=rows)
        combined = proc.stdout + proc.stderr
        assert proc.returncode == 0, f"跨周样本健康态必须 rc=0；stderr={proc.stderr[-800:]}"
        assert "月累计" in combined, (
            f"跨周样本月累计 2500≥2400 必须触发月累计违规行；输出尾段={combined[-1200:]}"
        )
        assert "2400" in combined, "月累计违规文案必须含早警线 2400"
        assert "3000" in combined, "月累计违规文案必须含月额度 3000 语境"

    def test_week_semantics_excludes_pre_week_rows(self, tmp_path: Path) -> None:
        """修2 行为锁②：周语义保全——周档聚合不含早于周起点的行。

        同一跨周样本：周 TOTAL_MINUTES=100（仅本周行），≠月合计 2500；单仓
        周分钟列=100（跨周旧行 2400 min 不进周档）。
        """
        rows = [
            ("infraro-core", "111", "success", "3600", "1792000500", "6000000"),
            ("infraro-core", "112", "success", "3600", "1791000500", "144000000"),
        ]
        guard = TestThresholdGuard()
        proc = guard._run_workflow_script(tmp_path, "24of25", runs_rows=rows)
        combined = proc.stdout + proc.stderr
        assert proc.returncode == 0
        # 周账号合计：TOTAL_MINUTES=100（Account billed total ... 100 min）
        assert "**100 min** / week" in combined, (
            f"周档 TOTAL_MINUTES 必须只计本周行（100 min），不含跨周旧行；输出尾段={combined[-1500:]}"
        )
        # 单仓周分钟：表格 infraro-core 行 billed 列=100（2400 min 旧行不进周档）
        assert "| infraro-core | 1 | 0 | 0% | 60 | 100 | 0 |" in combined, (
            "单仓周档必须整行只计本周行（billed=100），跨周旧行不计入"
        )

    def test_single_week_below_threshold_no_month_violation(self, tmp_path: Path) -> None:
        """修2 行为锁③：单周 sub-2400 样本无「月累计」违规行（月档不误报）。"""
        rows = [
            ("infraro-core", "111", "success", "3600", "1792000500", "6000000"),
            ("infraro-core", "112", "success", "3600", "1792000100", "6000000"),
        ]
        guard = TestThresholdGuard()
        proc = guard._run_workflow_script(tmp_path, "24of25", runs_rows=rows)
        combined = proc.stdout + proc.stderr
        assert proc.returncode == 0
        assert "月累计" not in combined, (
            f"单周月累计 200<2400 不得触发月累计违规行；输出尾段={combined[-1200:]}"
        )
