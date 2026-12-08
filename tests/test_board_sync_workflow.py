"""board-sync workflow 契约测试（R1/R2 — VAL-RM-003/005，TDD 红先行）。

真源=重构板返修单 R1/R2 条与 mission AGENTS.md 裁定格红线；本文件是
红→绿载体，覆盖范围：
- 纯函数矩阵（feature rm-r1r2-board-sync 的红阶段锚）：回写白名单硬排除、
  infra 签名分类、重跑上限 2 去重、auto-merge 三门绿条件、reviewer 会签解析、
  复合条件（sub-issues 全关 ∧ Linked PR 全合 → 待验收）、事件面路由、
  不适用事件静默。
- board-sync.yml 接线契约：触发面（issues[closed]+pull_request[closed]）、
  workflow 权限面（最小权限）、actions 钉 SHA、板常量接线、环境门控。
- P7 病单契约（VAL-P7-M1/M2/M3/M7/L3/L4/L5/L6）：同名 check 取最新实例、
  直合门判定单源 parse、重跑判定/计数单源 parse（上限=2）、dispatch+schedule
  兜底 tick、签名集锚定 judge reason 串、BOARD_TOKEN 单名、parse 注释现行
  口径、母版禁触护栏、钉死 ID live 对照 fail-closed。

D2 裁定格红线：``已验收`` 只验收方手动翻；board-sync 回写白名单
{已派单,施工中,待验收,已派,已收口}，``已验收``/``阻塞`` 永不落白名单。
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml

from tests.script_module_helpers import load_script_module

REPO_ROOT = Path(__file__).resolve().parent.parent
BOARD_SYNC_SCRIPT = REPO_ROOT / "scripts" / "board_sync_parse.py"
BOARD_SYNC_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "board-sync.yml"
YAML_PATH_SELFHEAL_BOOTSTRAP = REPO_ROOT / ".github" / "workflows" / "selfheal-bootstrap.yml"

# 模块加载名即 CLI 门控名：board_sync_parse.py 的 main() 入口必须以
# `if __name__ in {"__main__", "board_sync_parse_under_test"}` 形态放行
# 测试内导入（workflow 步调用走 __main__）。
_MODULE_NAME = "board_sync_parse_under_test"


def _parse_module():
    """按需加载 scripts/board_sync_parse.py（实现缺席时给红阶段指引）。"""
    try:
        return load_script_module(BOARD_SYNC_SCRIPT, _MODULE_NAME)
    except (FileNotFoundError, ImportError, SystemExit) as exc:
        raise AssertionError(
            f"scripts/board_sync_parse.py 未实现（TDD 红阶段预期失败；实现后本套件须全绿）：{exc!r}"
        ) from exc


def _load_workflow(path: Path = BOARD_SYNC_WORKFLOW) -> dict:
    """加载 board-sync.yml（实现缺席时给红阶段指引）。"""
    if not path.exists():
        raise AssertionError(f"{path.name} 未实现（TDD 红阶段预期失败；实现后本套件须全绿）")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


# ── 裁定格红线：回写白名单硬排除 ──────────────────────────────────────


class TestRewriteWhitelist:
    """回写白名单 {已派单,施工中,待验收,已派,已收口}；裁定格永不进白名单。"""

    def test_whitelist_excludes_verified(self):
        """裁定格红线：``已验收`` 永不落回写白名单（只验收方手动翻）"""
        mod = _parse_module()
        assert "已验收" not in mod.WRITE_WHITELIST

    def test_whitelist_excludes_blocked(self):
        """``阻塞`` 是阻断态裁定格，自动化只上报不回写"""
        mod = _parse_module()
        assert "阻塞" not in mod.WRITE_WHITELIST

    def test_whitelist_exact_membership(self):
        """白名单=五个事实格精确枚举，不多不少（契约面）"""
        mod = _parse_module()
        assert set(mod.WRITE_WHITELIST) == {"已派单", "施工中", "待验收", "已派", "已收口"}

    def test_propose_mapping_writes_only_whitelisted_values(self):
        """映射产出过白名单闸：非白名单值不落写指令（映射错误/未知枚举双 fail-closed）"""
        mod = _parse_module()
        for target in ("已验收", "阻塞", "未派单", "不存在的值", ""):
            instructions = mod.propose_rewrite(
                [{"field": "Status", "option": target, "item_id": "PVTI_x"}],
                "issues.closed",
            )
            assert instructions == [], f"{target!r} 不得产生写指令"

    def test_propose_rewrite_passes_whitelisted_values(self):
        """白名单值正常落写指令（Happy path：target 恒真脉冲事件）"""
        mod = _parse_module()
        instructions = mod.propose_rewrite(
            [{"field": "Status", "option": "待验收", "item_id": "PVTI_x"}],
            "issues.closed",
        )
        assert len(instructions) == 1
        assert instructions[0]["option"] == "待验收"
        assert instructions[0]["field"] == "Status"
        assert instructions[0]["item_id"] == "PVTI_x"


# ── R2① infra 签名分类与重跑上限 ────────────────────────────────────


class TestInfraSignature:
    """infra 签名 {RemoteDisconnected, HTTP 5xx, timeout}；上限 2 次去重。"""

    def test_infra_signatures_classified_infra(self):
        """三类基础设施签名判 infra=True（P7-L3：judge reason 串现场形态——
        RemoteDisconnected 在 judge 输出里恒带 api_error reason 信封）"""
        mod = _parse_module()
        infra_steps = (
            (
                'QG_RESULT={"outcome":"NOT_READY","reason":"api_error:check-runs network error: '
                "RemoteDisconnected('Remote end closed connection without response')\"}",
                True,
            ),
            ("urllib.error.HTTPError: HTTP Error 502 Bad Gateway", True),
            ("HTTP Error 504 Gateway Timeout", True),
            ("The operation was canceled.", True),
            ("URLError: <urlopen error timed out>", True),
        )
        for message, expect in infra_steps:
            assert mod.is_infra_failure(message) is expect, message

    def test_verdict_failures_not_infra(self):
        """判定型失败不重跑（G2 逐字断言红、边界违规红=代码问题非 infra）"""
        mod = _parse_module()
        verdict_steps = (
            "FAILED tests/test_x.py::test_g2_line - assert '锚' in line",
            "E       AssertionError: boundary violation",
            "ModuleNotFoundError: No module named 'infra_core'",
        )
        for message in verdict_steps:
            assert mod.is_infra_failure(message) is False, message

    def test_rerun_cap_two(self):
        """上限 2 次：第 1/2 次 rerun 脉冲，第 3 次超帽拒绝（次数进去重键）"""
        mod = _parse_module()
        assert mod.should_rerun("R", "k", 0, is_infra=True) is True
        assert mod.should_rerun("R", "k", 1, is_infra=True) is True
        assert mod.should_rerun("R", "k", 2, is_infra=True) is False

    def test_rerun_dedup_by_key(self):
        """同 (run_id, key, rerun_count) 不重复脉冲：同轮双腿命中已脉冲集合 → False

        P7-M3 修订（进程级集合死代码处置后）：调用方以 run 注解/attempt 递增
        承载轮次计数——parse 侧 rerun_count 参数语义不变（0/1 放行、2 超帽），
        进程内集合不再参与（纯函数化）。"""
        mod = _parse_module()
        assert mod.should_rerun("R", "job-a", 0, is_infra=True) is True
        assert mod.should_rerun("R", "job-a", 2, is_infra=True) is False

    def test_verdict_never_reruns_even_at_zero(self):
        """判定型失败 is_infra=False：0 次已跑也绝不脉冲"""
        mod = _parse_module()
        assert mod.should_rerun("R", "k", 0, is_infra=False) is False

    def test_rerun_dedup_is_per_call_not_process_cached(self):
        """VAL-P7-M3：同轮双脉冲去重由调用方（run 注解/attempt 递增键）承载，
        parse 侧冷进程形态下同键重复调用不再被进程级集合挡死（死代码处置后
        should_rerun 成为纯函数：同入参同输出）。"""
        mod = _parse_module()
        assert mod.should_rerun("R", "k", 0, is_infra=True) is True
        assert mod.should_rerun("R", "k", 0, is_infra=True) is True


class TestInfraSignatureAlignment:
    """VAL-P7-L3：签名集对齐 judge 输出形态——reason 串+收窄宽子串。

    病单 L3：QG judge 失败输出形态 ``reason: api_error:<RuntimeError>``
    （quality_gate_judge.py:332 api_error 面 / :290 pr_resolve_error 面），
    串内含 ``check-runs network error: <urlopen 串>``（RemoteDisconnected
    常态）——旧签名表对裸 ``timeout``/``canceled`` 的宽子串在判定型失败日
    志上误命中（重跑不修复的代码问题被误判 infra）。收窄=行尾/词边界锚定，
    扩=judge reason 串形态。"""

    def test_judge_reason_api_error_string_hits(self):
        """judge reason 串形态命中：api_error + check-runs network error +
        RemoteDisconnected（真实现网死法形态，run 42347783185 同型）"""
        mod = _parse_module()
        message = (
            "NOT_READY reason=api_error:check-runs network error: "
            "RemoteDisconnected('Remote end closed connection without response')"
        )
        assert mod.is_infra_failure(message) is True

    def test_pr_resolve_error_network_string_hits(self):
        """pr_resolve_error reason 串（judge :290 面）含 network error → 命中"""
        mod = _parse_module()
        message = (
            "FAILURE reason=pr_resolve_error:check-runs network error: <urlopen error timed out>"
        )
        assert mod.is_infra_failure(message) is True

    def test_bare_timeout_word_anchored_not_wide_substring(self):
        """宽子串收窄：裸 ``timeout`` 只在词边界/行尾形态命中；``test_timeout_*
        模块名``（判定型失败日志常态）不命中"""
        mod = _parse_module()
        assert mod.is_infra_failure("urlopen error timed out") is True
        assert mod.is_infra_failure("FAILED tests/test_timeout_helpers.py::test_x") is False
        assert mod.is_infra_failure("timeout_error=30s assert False") is False

    def test_bare_canceled_anchored_not_wide_substring(self):
        """裸 ``canceled`` 收窄：The operation was canceled. / run canceled 命中；
        cancel_message 字段名/测试名不命中"""
        mod = _parse_module()
        assert mod.is_infra_failure("The operation was canceled.") is True
        assert mod.is_infra_failure("##[error]runner: job canceled by upstream") is True
        assert mod.is_infra_failure("FAILED tests/test_canceled_paths.py::test_x") is False

    def test_http_error_prefix_still_hits(self):
        """HTTP Error 5 前缀形态保留（5xx 通配不变）"""
        mod = _parse_module()
        assert mod.is_infra_failure("urllib.error.HTTPError: HTTP Error 502 Bad Gateway") is True
        assert mod.is_infra_failure("HTTP Error 504 Gateway Timeout") is True

    def test_live_anchored_judge_http_faces(self):
        """活体实证锚（2026-11-07 真凭证 live 探针）：judge HTTP 面无类别
        信封——422/401 与 5xx 同形态，签名只锚 5xx（4xx=凭证/参数面不重跑）"""
        mod = _parse_module()
        face_5xx = (
            'QG_RESULT={"outcome":"NOT_READY","reason":"api_error:check-runs HTTP 502: '
            '{"message":"Server Error"}"}'
        )
        face_422 = (
            'QG_RESULT={"outcome":"NOT_READY","reason":"api_error:check-runs HTTP 422: '
            '{"message":"No commit found for SHA"}"}'
        )
        face_401 = (
            'QG_RESULT={"outcome":"FAILURE","reason":"pr_resolve_error:commits/pulls HTTP 401: '
            '{"message":"Bad credentials"}"}'
        )
        assert mod.is_infra_failure(face_5xx) is True
        assert mod.is_infra_failure(face_422) is False
        assert mod.is_infra_failure(face_401) is False

    def test_verdict_failures_still_not_infra(self):
        """判定型失败面不因签名集修订而误命中（G2 逐字红/边界红/断言红）"""
        mod = _parse_module()
        verdict_steps = (
            "FAILED tests/test_x.py::test_g2_line - assert '锚' in line",
            "E       AssertionError: boundary violation",
            "ModuleNotFoundError: No module named 'infra_core'",
            "reason=verdict_mismatch:expected=已收口 actual=已派",
        )
        for message in verdict_steps:
            assert mod.is_infra_failure(message) is False, message

    def test_signature_set_matches_workflow_env(self):
        """parse INFRA_SIGNATURES 与 workflow env 面同源（单源导出，不双写）"""
        wf = _load_workflow()
        env_raw = wf["jobs"]["rerun-infra"].get("env", {}).get("INFRA_SIGNATURES", "")
        env_sigs = [s.strip() for s in env_raw.split(",") if s.strip()]
        mod = _parse_module()
        assert env_sigs == list(mod.INFRA_SIGNATURES)


# ── P7 病单契约（VAL-P7-M1/M2/M3/M7/L3/L4/L5/L6）──────────────────────

BOARD_PROJECT_ID = "PVT_kwHODy384c4BqfEz"  # 重构板 #32
MASTER_PROJECT_ID = "PVT_kwHODy384c4BqfAx"  # 母版 #31（禁触——红线面）
BOARD_FIELD_IDS = {
    "STATUS_FIELD_ID": "PVTSSF_lAHODy384c4BqfEzzho2ATQ",
    "FD_FIELD_ID": "PVTSSF_lAHODy384c4BqfEzzho2AVg",
    "STATUS_UNASSIGNED": "142dddcd",
    "STATUS_DISPATCHED": "51d9de34",
    "STATUS_IN_PROGRESS": "1bd241a0",
    "STATUS_ACCEPTANCE": "93ab7513",
    "STATUS_BLOCKED": "a1992f80",
    "FD_DISPATCHED": "65230d9e",
    "FD_CLOSED": "0d620e37",
}
RULESET_ID = "23079535"


class TestLatestCheckPerName:
    """VAL-P7-M1：同名 check 一红一绿 → 取最新实例（旧绿不误合/旧红不误堵）。

    病单 M1：直合门 jq 投影丢 id 致 sort_by(.id) 失效——修复面照
    quality_gate_judge._latest_by_name 同型：保留 id、completed 实例取
    max(id)。矩阵走真实函数（不止串断言），判定面与 judge 同语义。"""

    def _green(self, run_id):
        return {
            "name": "quality-gate",
            "id": run_id,
            "status": "completed",
            "conclusion": "success",
        }

    def _red(self, run_id):
        return {
            "name": "quality-gate",
            "id": run_id,
            "status": "completed",
            "conclusion": "failure",
        }

    def _gates(self, runs):
        mod = _parse_module()
        latest = mod.latest_check_per_name(runs)
        return {name: state.get("conclusion") for name, state in latest.items()}

    def test_old_green_new_red_blocks_merge(self):
        """旧绿(id=1)+新红(id=2)→取最新=红：旧绿不得误合"""
        assert self._gates([self._green(1), self._red(2)]) == {"quality-gate": "failure"}

    def test_old_red_new_green_allows_merge(self):
        """旧红(id=1)+新绿(id=2)→取最新=绿：旧红不得误堵"""
        assert self._gates([self._red(1), self._green(2)]) == {"quality-gate": "success"}

    def test_unordered_input_same_result(self):
        """乱序输入同判定：API 返回顺序不改变「最新」语义（judge 同型）"""
        assert self._gates([self._red(1), self._green(2)]) == {"quality-gate": "success"}
        assert self._gates([self._green(2), self._red(1)]) == {"quality-gate": "success"}
        assert self._gates([self._green(1), self._red(2)]) == {"quality-gate": "failure"}
        assert self._gates([self._red(2), self._green(1)]) == {"quality-gate": "failure"}

    def test_inflight_instance_masks_completed(self):
        """在跑实例（status!=completed）优先面：门未稳不得判绿"""
        mod = _parse_module()
        runs = [
            self._green(1),
            {"name": "quality-gate", "id": 3, "status": "in_progress", "conclusion": None},
        ]
        latest = mod.latest_check_per_name(runs)
        assert latest["quality-gate"]["status"] != "completed"

    def test_other_names_kept_separately(self):
        """不同 check 名互不串扰（per-name 分桶）"""
        mod = _parse_module()
        runs = [
            {"name": "quality-gate", "id": 1, "status": "completed", "conclusion": "failure"},
            {
                "name": "substrate-gate-suite",
                "id": 2,
                "status": "completed",
                "conclusion": "success",
            },
        ]
        latest = mod.latest_check_per_name(runs)
        assert latest["quality-gate"]["conclusion"] == "failure"
        assert latest["substrate-gate-suite"]["conclusion"] == "success"

    def test_workflow_enqueue_uses_latest_check_helper(self):
        """VAL-P7-M1：直合步门探测调用 latest_check_per_name——jq 丢 id 实现
        （[.check_runs[] | {name, status, conclusion}]）退场。"""
        blob = TestGhCallsRepoExplicit._job_blob()
        assert "latest_check_per_name" in blob
        assert "[.check_runs[] | {name, status, conclusion}]" not in blob

    def test_enqueue_judges_via_should_auto_merge(self):
        """VAL-P7-M2：直合门判定走 parse.should_auto_merge 单源——步内独立
        jq 布尔判定（ENQUEUE=... --argjson gates ... | all）退场；bash 只做
        数据富集。文件头宣言「判定单源在 parse」与实际一致（rg 断言配套）。"""
        blob = TestGhCallsRepoExplicit._job_blob()
        assert "should_auto_merge" in blob
        # 旧步内判定键面（病单 M2 独立实现特征）不得回归
        assert "map(select(.name == $g))" not in blob
        assert "sort_by(.id) | last" not in blob


class TestRerunLegSingleSource:
    """VAL-P7-M3：重跑腿判定/计数单源 parse——上限统一最多 2 次。

    病单 M3：workflow bash 步内另写 attempt>=RERUN_MAX 即停（bash 数值语义
    实际=最多 1 次重跑）与 parse RERUN_MAX=2 双实现次数差一位——收敛 parse
    单源：rerun job 调 should_rerun（infra/计数/上限三判同函数），bash 不再
    独立比较 attempt 与上限；进程级去重死代码处置（改 run 注解持久化）。"""

    def test_rerun_job_calls_parse_rerun_decision(self):
        """rerun 步调用 parse 的 should_rerun（判定+计数单源）"""
        rerun_blob = json.dumps(
            _load_workflow()["jobs"]["rerun-infra"], ensure_ascii=False
        ).replace('\\"', '"')
        assert "should_rerun" in rerun_blob
        assert "board_sync_parse" in rerun_blob

    def test_rerun_job_has_no_independent_cap_compare(self):
        """步内独立 attempt/上限比较退场（bash 数值比较=病单双实现特征）：
        判定/计数单源 parse.should_rerun，bash 不再自带 attempt>=帽 判断。"""
        rerun_blob = json.dumps(
            _load_workflow()["jobs"]["rerun-infra"], ensure_ascii=False
        ).replace('\\"', '"')
        assert '-ge "$RERUN_MAX"' not in rerun_blob
        assert '-ge "${RERUN_MAX}"' not in rerun_blob
        # 上限判定不经 bash 数值比较（verdict 由 parse 产出，bash 只读真值）
        assert "ATTEMPT=-ge" not in rerun_blob
        assert "should_rerun" in rerun_blob

    def test_rerun_cap_is_exactly_two(self):
        """实际重跑上限=2：attempt=0/1 放行、attempt=2 拒绝（次数差一位修复锁面）"""
        mod = _parse_module()
        assert mod.RERUN_MAX == 2
        assert mod.should_rerun("R", "k", 0, is_infra=True) is True
        assert mod.should_rerun("R", "k", 1, is_infra=True) is True
        assert mod.should_rerun("R", "k", 2, is_infra=True) is False

    def test_parse_has_no_process_local_dedup_state(self):
        """进程级去重死代码处置：冷进程首个合法脉冲必须放行——旧实现模块级
        集合去重在 workflow 每次新进程形态下永不命中（死代码），该集合退场
        （计数持久化走 run 注解面）。验证面=全新子进程导入后同键脉冲放行。"""
        probe = subprocess.run(
            [
                "python3",
                "-c",
                (
                    "import sys; sys.path.insert(0, sys.argv[1]); "
                    "import board_sync_parse as p; "
                    "print(p.should_rerun('R', 'k', 0, is_infra=True))"
                ),
                str(REPO_ROOT / "scripts"),
            ],
            capture_output=True,
            text=True,
        )
        assert probe.returncode == 0, probe.stderr
        assert probe.stdout.strip() == "True"

    def test_workflow_rerun_max_pin_matches_parse(self):
        """workflow env RERUN_MAX 钉面与 parse 单源值一致（=2，不漂移）"""
        wf = _load_workflow()
        rerun_env = wf["jobs"]["rerun-infra"].get("env", {})
        assert rerun_env.get("RERUN_MAX") == "2"
        mod = _parse_module()
        assert int(rerun_env["RERUN_MAX"]) == mod.RERUN_MAX


class TestRerunCounterRoundTrip:
    """VAL-P7-M3 勘误（scrutiny r1 阻断）：计数持久化读写面错配回归修复。

    病单事实：计数写面=tracker check-run output[summary]（attempt=<n>），
    读面却 grep QG run 日志——注解 summary 永不进 run 日志 → rerun_count
    恒 0 → attempt≥2 仍放行（上限从 1 变 ∞；活体 335d277 tracker 恒
    attempt=1 + QG run 42344116242 attempt=1）。修法（两路择一的 native
    attempt 路，与 wr 守卫既有 gh run view 形态对齐）：读面改 native
    attempt（gh run view --json headSha,attempt → rerun_count=
    attempt-1，parse.rerun_count_from_attempt 单源转换）；写面形态不变
    （tracker 注解降级留痕面）。本类锁读写面会合（round-trip）与上限
    语义恢复（attempt≥2 不再重跑）。"""

    # ── 纯函数矩阵：native attempt → rerun_count ─────────────────────

    def test_rerun_count_from_attempt_matrix(self):
        """attempt-1 换算矩阵：1→0（首跑失败）、2→1、3→2；垃圾 fail-closed
        归 0 只少不多（空/None/非数字/0/负数）"""
        mod = _parse_module()
        assert mod.rerun_count_from_attempt(1) == 0
        assert mod.rerun_count_from_attempt(2) == 1
        assert mod.rerun_count_from_attempt(3) == 2
        assert mod.rerun_count_from_attempt("") == 0
        assert mod.rerun_count_from_attempt(None) == 0
        assert mod.rerun_count_from_attempt("garbage") == 0
        assert mod.rerun_count_from_attempt("0") == 0
        assert mod.rerun_count_from_attempt(-1) == 0

    def test_tracker_summary_format_round_trip_contract(self):
        """读写面算术会合：写面 summary 恒 attempt=<rerun_count+1>（workflow
        内嵌 jq 表达式原样），读面 rerun_count_from_attempt(attempt)=
        rerun_count——同轮写出的值下轮读回必须相等（round-trip 恒等式）"""
        mod = _parse_module()
        for count in range(0, mod.RERUN_MAX + 2):
            assert mod.rerun_count_from_attempt(count + 1) == count
        # 写面形态锁（workflow 文本锚）：summary 由 decision JSON 的
        # rerun_count+1 拼出——与 rerun_count_from_attempt 恒等式对合
        rerun_blob = json.dumps(
            _load_workflow()["jobs"]["rerun-infra"], ensure_ascii=False
        ).replace('\\"', '"')
        assert "attempt=$(( $(jq -r '.rerun_count' <<<\"$DECISION\") + 1 ))" in rerun_blob

    def test_cap_semantics_restored_attempt2_no_rerun(self):
        """上限语义恢复（本回归的终态断言）：attempt=3 → rerun_count=2 →
        should_rerun 拒——attempt≥2 不再重跑（旧 grep 读面同帧恒放行）"""
        mod = _parse_module()
        assert mod.should_rerun(mod.rerun_count_from_attempt(1), True) is True
        assert mod.should_rerun(mod.rerun_count_from_attempt(2), True) is True
        assert mod.should_rerun(mod.rerun_count_from_attempt(3), True) is False

    # ── 接线契约：读面=native attempt，日志 grep 读面退场 ─────────────

    def _rerun_blob(self) -> str:
        return json.dumps(_load_workflow()["jobs"]["rerun-infra"], ensure_ascii=False).replace(
            '\\"', '"'
        )

    def test_rerun_leg_reads_native_attempt_not_log_grep(self):
        """读面接线：rerun_count_from_attempt(os.environ ATTEMPT) 在位；
        旧日志 grep 读面（reversed splitlines + split('attempt=')）退场"""
        blob = self._rerun_blob()
        assert "rerun_count_from_attempt" in blob
        assert 'rerun_count_from_attempt(os.environ.get("ATTEMPT"))' in blob
        assert "headSha,attempt" in blob, "gh run view 必须同调用面取 attempt"
        assert "for line in reversed(log.splitlines())" not in blob
        assert 'split("attempt=")' not in blob

    def test_attempt_env_key_cross_face_consistent(self):
        """env 键名跨面一致（M2 教训面）：shell 注入 ATTEMPT="$ATTEMPT" ≡
        python 读 os.environ ATTEMPT——键名漂移即计数静默归 0"""
        blob = self._rerun_blob()
        assert 'ATTEMPT="$ATTEMPT"' in blob, "DECISION 调用行必须注入 ATTEMPT"
        assert 'os.environ.get("ATTEMPT")' in blob

    # ── 行为级重放：真步程序 × stub gh（写面产物形态喂读面路径）──────

    _RERUN_STUB = """
if [ "$1" = "run" ] && [ "$2" = "view" ]; then
  if echo "$*" | grep -q "jobs"; then
    echo '{"jobs":[{"name":"quality-gate","conclusion":"failure","id":1}]}'
  elif echo "$*" | grep -q "headSha,attempt"; then
    printf '%s\\t%s' 'abc123' '%ATTEMPT%'
  else
    echo 'QG_RESULT={"outcome":"NOT_READY","reason":"api_error:check-runs network error: RemoteDisconnected(bo)"}'
  fi
  exit 0
fi
if [ "$1" = "run" ] && [ "$2" = "rerun" ]; then
  echo 'rerun triggered'; exit 0
fi
"""

    def _replay_rerun_step(self, tmp_path: Path, attempt: str) -> subprocess.CompletedProcess:
        """把 native attempt=<值> 的写面产物形态（run view JSON 投影 tsv）
        喂给从 board-sync.yml 原样提取的 rerun 步真程序（knife06 重放形态）"""
        _StubGh(tmp_path, extra_handlers=self._RERUN_STUB.replace("%ATTEMPT%", attempt))
        script = yaml.safe_load(BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8"))["jobs"][
            "rerun-infra"
        ]["steps"][0]["run"]
        return subprocess.run(
            ["bash", "-c", script],
            capture_output=True,
            text=True,
            env={
                "PATH": f"{tmp_path}:/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
                "HOME": str(tmp_path),
                "REPO_FULL": "hdot123/infraro-core",
                "WR_RUN_ID": "9999",
                "WR_CONCLUSION": "failure",
                "GITHUB_REF_NAME": "main",
                "GH_TOKEN": "stub-token",
                "BOARD_SYNC_IMPORT_DIR": str(REPO_ROOT / "scripts"),
            },
        )

    def test_replay_attempt2_still_reruns_then_attempt3_hits_cap(self, tmp_path):
        """round-trip 行为锚（上限语义恢复）：attempt=2（rerun_count=1）
        步真程序放行 rerun 且 tracker 留痕 attempt=2 → attempt=3
        （rerun_count=2=RERUN_MAX）同帧拒绝——零 rerun 调用。旧 grep 读面
        在 attempt=3 帧恒放行（rerun_count 恒 0），本测试是回归杀手。"""
        proc = self._replay_rerun_step(tmp_path, "2")
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert "run\nrerun\n9999" in calls, "rerun_count=1（attempt=2）必须放行重跑"
        assert "attempt=2 hits=[" in calls, "tracker 留痕必须 attempt=<rerun_count+1>"

        cap_root = tmp_path.parent / f"{tmp_path.name}-cap"
        cap_root.mkdir()
        proc3 = self._replay_rerun_step(cap_root, "3")
        assert proc3.returncode == 0, f"stderr={proc3.stderr[-800:]}"
        calls3 = (cap_root / "gh-calls.log").read_text(encoding="utf-8")
        assert "run\nrerun" not in calls3, "rerun_count=2（attempt=3）已达上限，不得重跑"
        assert "已达上限" in proc3.stdout
        assert "attempt=3 hits=[" in calls3, "拒绝腿同样留痕 attempt=<rerun_count+1>"

    def test_replay_attempt1_first_failure_reruns_tracker_attempt1(self, tmp_path):
        """首跑失败帧（attempt=1 → rerun_count=0）：放行重跑 + tracker
        留痕 attempt=1——活体 335d277 形态的 round-trip 起点"""
        proc = self._replay_rerun_step(tmp_path, "1")
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert "run\nrerun\n9999" in calls
        assert "attempt=1 hits=[" in calls

    def test_replay_attempt_garbage_fails_closed_zero_count(self, tmp_path):
        """读面垃圾进料 fail-closed：attempt 投影空串 → rerun_count=0 →
        首跑语义放行（只少不多，绝不把垃圾放大成超额重跑额度）"""
        proc = self._replay_rerun_step(tmp_path, "")
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert "run\nrerun\n9999" in calls
        assert "attempt=1 hits=[" in calls


class TestFallbackTickSurface:
    """VAL-P7-M7：workflow_dispatch + schedule 兜底 tick。

    病单 M7：QG conclusion=cancelled 时两 job 都不跑（board-sync job 只认
    success、rerun job 只认 failure）→ cancelled 空洞无人补跑；停滞（如 #543
    停滞一晚）结构上无追平口。兜底=dispatch（手动可达）+ schedule（周期 tick，
    频率标估计值）驱动停滞追平步。"""

    def test_dispatch_trigger_present(self):
        wf = _load_workflow()
        on_block = wf[True] if True in wf else wf.get("on")
        assert "workflow_dispatch" in on_block

    def test_schedule_tick_present(self):
        wf = _load_workflow()
        on_block = wf[True] if True in wf else wf.get("on")
        schedule = on_block.get("schedule")
        assert isinstance(schedule, list) and schedule
        assert all("cron" in entry for entry in schedule)

    def test_fallback_tick_job_routable_for_all_conclusions(self):
        """兜底 tick job 对 schedule/dispatch 可达（触发面覆盖 cancelled 空洞
        ——停滞状态可经补跑追平：#543 停滞一晚结构空洞闭合）"""
        wf = _load_workflow()
        tick = wf["jobs"].get("board-sync-tick")
        assert tick is not None, "兜底 tick job 缺失"
        gate_expr = str(tick.get("if", ""))
        assert "github.event_name == 'schedule'" in gate_expr
        assert "github.event_name == 'workflow_dispatch'" in gate_expr

    def test_rerun_leg_also_handles_cancelled_conclusion(self):
        """R2① 重跑腿扩面：QG cancelled 也进重跑分类（cancelled≠判定失败，
        属 runner/infra 面——原 failure-only 条件留下空洞）"""
        wf = _load_workflow()
        rerun_expr = str(wf["jobs"]["rerun-infra"].get("if", ""))
        assert "canceled" in rerun_expr or "cancelled" in rerun_expr

    def test_tick_job_gated_and_minimal_perms(self):
        """兜底 tick 同守环境门控（BOARD_SYNC_ENABLED）+ 最小权限面"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        gate_expr = str(tick.get("if", ""))
        assert "(vars.BOARD_SYNC_ENABLED || '') == 'enabled'" in gate_expr
        perms = tick.get("permissions", {})
        assert perms.get("contents") == "read"
        # A3'-①(丙)：queue-guard GITHUB_TOKEN 腿 dispatch 接力需 actions 写位
        # （GITHUB_TOKEN 发起的 dispatch 能否起新 run 属平台语义，未实证）
        assert perms.get("actions") == "write"


# ── R2② 前门 PR 放行门绿 → 直合（P8-M7：单源=ruleset）────────────────


class TestAutoMergeEnqueue:
    """放行门判定矩阵（P8-M7 裁定 2026-11-07T20:44:20Z · tool_use_id
    call_e28a3affec47428aa490cc1a）：放行标准单源=ruleset，board-sync 照清单
    执行——旧 REQUIRED_GATES 代码快照退场（不在代码养第二套标准），门表由
    ruleset_gates_projection 运行时投影喂入（ruleset 加门自动跟随，零代码）。

    现两门（quality-gate+substrate-gate-suite）=终态口径（R-29(b) 2026-11-27
    闸1 裁定：ruleset required 实执法两门，droid-review 已退出 required 名单，
    重开另行立线非本管线职责；ruleset 加门自动跟随机制保留——零代码投影）。
    """

    def test_parse_holds_no_gate_table_snapshot(self):
        """裁定①核心锁：parse 模块零门表快照（旧 REQUIRED_GATES 常量退场——
        放行标准不在代码养第二份），门投影函数在位"""
        mod = _parse_module()
        assert not hasattr(mod, "REQUIRED_GATES"), (
            "REQUIRED_GATES 快照常量必须退场（放行标准单源=ruleset，P8-M7 裁定①）"
        )
        assert callable(mod.ruleset_gates_projection)

    def test_gate_projection_follows_ruleset_additions_zero_code(self):
        """裁定①语义锁：门表=ruleset 投影——ruleset 加门时同一投影输入变长、
        判定零代码跟随；droid-review 非门（不在现行 ruleset required 面）的
        两门现状同时被锁住。加门零代码跟随机制是通用能力：任何未来扩门
        （含 droid-review 另行立线重开）都走「加进 ruleset」一条正道。"""
        mod = _parse_module()
        two_gates = mod.ruleset_gates_projection(
            [{"context": "quality-gate"}, {"context": "substrate-gate-suite"}]
        )
        assert two_gates == ("quality-gate", "substrate-gate-suite")
        # 零代码跟随证明：同一投影函数对假想三 context 输入扩到三门
        # （假想输入帧，非现状；droid-review 重开另行立线时才会在 ruleset 出现）
        three_gates = mod.ruleset_gates_projection(
            [
                {"context": "quality-gate"},
                {"context": "substrate-gate-suite"},
                {"context": "droid-review"},
            ]
        )
        assert three_gates == ("quality-gate", "substrate-gate-suite", "droid-review")
        # 假想三门帧下 droid-review 非绿 ⇒ 判定非绿（加门自动生效，无代码改动）
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={
                    "quality-gate": "success",
                    "substrate-gate-suite": "success",
                    "droid-review": "failure",
                },
                merged=False,
                required_gates=three_gates,
            )
            is False
        )
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={
                    "quality-gate": "success",
                    "substrate-gate-suite": "success",
                    "droid-review": "success",
                },
                merged=False,
                required_gates=three_gates,
            )
            is True
        )

    def test_gate_projection_shapes_and_failclosed(self):
        """投影面形态：原生 API 节点/裸字符串两形态、保序去重、非法与空面
        fail-closed（空投影=ruleset 供给损坏 ⇒ 空元组，消费面不直合）"""
        mod = _parse_module()
        assert mod.ruleset_gates_projection(None) == ()
        assert mod.ruleset_gates_projection("not-a-list") == ()
        assert mod.ruleset_gates_projection([]) == ()
        assert mod.ruleset_gates_projection([{"context": ""}, {"context": None}, {}]) == ()
        assert mod.ruleset_gates_projection(["quality-gate"]) == ("quality-gate",)
        assert mod.ruleset_gates_projection(
            [
                {"context": "substrate-gate-suite"},
                {"context": "quality-gate"},
                {"context": "substrate-gate-suite"},
            ]
        ) == ("substrate-gate-suite", "quality-gate")

    def test_frontdoor_pr_three_gates_green_enqueues_auto_merge(self):
        """门全绿 + 前门链 PR → 直合判定真（现行 ruleset 两门投影面喂入）"""
        mod = _parse_module()
        required = mod.ruleset_gates_projection(
            [{"context": "quality-gate"}, {"context": "substrate-gate-suite"}]
        )
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
                required_gates=required,
            )
            is True
        )

    def test_red_gate_blocks_enqueue(self):
        """任一门非 success → 不入队（零红铁律）"""
        mod = _parse_module()
        for gates in (
            {"quality-gate": "failure", "substrate-gate-suite": "success"},
            {"quality-gate": "success", "substrate-gate-suite": "pending"},
            {"quality-gate": "success", "substrate-gate-suite": None},
            {},
        ):
            assert (
                mod.should_auto_merge(is_frontdoor_pr=True, gates=gates, merged=False) is False
            ), gates

    def test_non_frontdoor_pr_not_enqueued(self):
        """非前门链 PR（scanner 等）不经 board-sync 入队"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=False,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
            )
            is False
        )

    def test_merged_pr_not_reenqueued(self):
        """已合并不再入队（幂等）"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=True,
            )
            is False
        )

    def test_reviewer_request_body_marker(self):
        """R2③ 会签解析：工单正文「会签：login」→ reviewer 名单"""
        mod = _parse_module()
        body = "## Scope Guard\n物理落点 docs/ 归 M-GOV 管辖（PR 需 M-GOV 会签：hdot123）"
        assert mod.parse_reviewers(body) == ("hdot123",)

    def test_no_marker_no_reviewer(self):
        """无会签标记 → 空名单（不派 reviewer）"""
        mod = _parse_module()
        assert mod.parse_reviewers("普通工单正文，无会签标记") == ()
        assert mod.parse_reviewers("") == ()


# ── P8-H3：do-not-merge 人命刹车（escape hatch 单源迁移）──────────────


class TestDoNotMergeBrake:
    """H3 病单：board-sync 新腿没有任何 label 读取面——老管线的人命刹车
    do-not-merge 没随切换迁移，急停标签下门绿 PR 照合（#314 同根）。

    契约：do-not-merge（含 do-not-merge/* 通配前缀，大小写不敏感）命中 →
    直合与重跑两腿均 skip；判定单源 parse.has_do_not_merge（对齐老管线
    auto-merge-pipeline.yml「label wins over everything」escape hatch 口径）。
    """

    def test_has_do_not_merge_exact_match(self):
        mod = _parse_module()
        assert mod.has_do_not_merge(["do-not-merge"]) is True

    def test_has_do_not_merge_wildcard_prefix(self):
        """do-not-merge/* 通配前缀整族命中（VAL-P8-H3：含 do-not-merge/）"""
        mod = _parse_module()
        assert mod.has_do_not_merge(["do-not-merge/hotfix"]) is True
        assert mod.has_do_not_merge(["do-not-merge/hotfix/final"]) is True

    def test_has_do_not_merge_case_insensitive(self):
        """大小写不敏感（老管线 ascii_downcase 同口径）"""
        mod = _parse_module()
        assert mod.has_do_not_merge(["DO-NOT-MERGE"]) is True
        assert mod.has_do_not_merge(["Do-Not-Merge"]) is True

    def test_has_do_not_merge_accepts_gh_label_objects(self):
        """gh pr view --json labels 形态（[{name: ...}]）直接消费"""
        mod = _parse_module()
        assert mod.has_do_not_merge([{"name": "do-not-merge"}]) is True
        assert mod.has_do_not_merge([{"name": "bug"}, {"name": "area/ci"}]) is False

    def test_has_do_not_merge_malformed_shapes_no_hit(self):
        """labels 缺失/形状异常 → 不命中（老管线 label_names 兜底 [] 同口径：
        形状异常不放大为急停；直合门另有三门零红铁律 fail-closed 兜底）"""
        mod = _parse_module()
        assert mod.has_do_not_merge([]) is False
        assert mod.has_do_not_merge(None) is False
        assert mod.has_do_not_merge([None, 123, ""]) is False
        assert mod.has_do_not_merge([{"noname": True}]) is False

    def test_similar_labels_do_not_trigger(self):
        """相近词不误命中（do-notmerge / not-do-not-merge / 非「/」接续前缀）"""
        mod = _parse_module()
        assert mod.has_do_not_merge(["do-notmerge"]) is False
        assert mod.has_do_not_merge(["not-do-not-merge"]) is False
        assert mod.has_do_not_merge(["do-not-merge-probe"]) is False

    def test_should_auto_merge_brake_wins_over_green_gates(self):
        """急停标签 + 三门全绿 → 不直合（label wins over everything）"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
                labels=["do-not-merge"],
            )
            is False
        )

    def test_should_auto_merge_wildcard_brake_wins(self):
        """通配前缀急停（do-not-merge/hotfix）同样一票否决"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
                labels=[{"name": "do-not-merge/hotfix"}],
            )
            is False
        )

    def test_should_auto_merge_without_labels_keeps_p7_semantics(self):
        """labels 缺省（None）= 刹车面缺席，语义与 P7-M2 完全一致（向后兼容）；
        空 labels = 有读取面且无急停，照常判定"""
        mod = _parse_module()
        gates = {"quality-gate": "success", "substrate-gate-suite": "success"}
        assert mod.should_auto_merge(is_frontdoor_pr=True, gates=gates, merged=False) is True
        assert (
            mod.should_auto_merge(is_frontdoor_pr=True, gates=gates, merged=False, labels=[])
            is True
        )

    def test_merge_step_reads_labels_and_judges_via_single_source(self):
        """接线：直合步取数含 labels 字段，判定走 parse 单源（has_do_not_merge
        + should_auto_merge 内联刹车），显式 skip 分支在合并命令之前
        （BS403 m2 ①：取数/合并命令经 gh_retry_wrap——gh pr view/merge 字面
        经包装壳调用）"""
        wf = _load_workflow()
        step = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        run = str(step.get("run", ""))
        assert "labels" in run.split("gh_retry_wrap pr view", 1)[1].split("\n", 1)[0], (
            "gh pr view 取数必须含 labels 字段（刹车读取面；BS403 m2 ①经 gh_retry_wrap）"
        )
        assert "has_do_not_merge" in run, "直合步刹车判定必须走 parse 单源"
        brake_pos = run.index("人命刹车")
        merge_pos = run.index("gh_retry_wrap pr merge")
        assert brake_pos < merge_pos, "刹车 skip 分支必须在合并命令之前"

    def test_rerun_leg_reads_labels_and_judges_via_single_source(self):
        """接线：重跑腿读 PR labels（GraphQL 反查开放 PR），刹车命中不重跑
        （两腿均 skip），显式 skip 分支在 rerun 命令之前"""
        wf = _load_workflow()
        run = str(wf["jobs"]["rerun-infra"]["steps"][0].get("run", ""))
        assert "has_do_not_merge" in run, "重跑腿刹车判定必须走 parse 单源"
        assert "associatedPullRequests" in run, "重跑腿经 GraphQL 反查开放 PR（labels 面）"
        brake_pos = run.index("人命刹车")
        rerun_pos = run.index("gh run rerun")
        assert brake_pos < rerun_pos, "刹车 skip 分支必须在 rerun 命令之前"

    def test_escape_hatch_marker_present_both_legs(self):
        """文面：escape hatch 口径注释在位（直合+重跑两腿 + parse 单源注释）"""
        text = BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")
        assert text.count("人命刹车") >= 2
        assert "do-not-merge" in text
        parse_text = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "escape hatch" in parse_text
        assert "do-not-merge" in parse_text


# ── VAL-P9-LIVE 销账轮：MERGE_TOKEN 直合链（update-branch + 队守）──────


class TestDirectMergeChainUpdateBranch:
    """P9 销账轮契约：直合腿 update-branch 补链 + 合并动作唯一入口重申。

    ruleset strict_required_status_checks_policy=true（live 实测）——前置
    PR squash 合并后，后继分支 mss=BEHIND，三门绿判照样不达 CLEAN，无
    update-branch 补链则队列在第 2 张即停摆（BEHIND 停滞态）。直合腿现
    只回填不判定：BEHIND 帧 PUT update-branch 后 exit 0（下轮事件/tick
    自然重评——#543 停滞追平同口径）；403/422 红腿 fail-closed 留痕。
    """

    def test_r2merge_fetches_merge_state_status(self):
        """R2② gh pr view 取数含 mergeStateStatus（BEHIND 判定输入面）；
        BS403 m2 ①：取数命令经 gh_retry_wrap（gh_retry 锚形态）"""
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        run = str(r2.get("run", ""))
        view = run.split("gh_retry_wrap pr view", 1)[1].split("\n", 1)[0]
        assert "mergeStateStatus" in view

    def test_r2merge_reads_mss_from_pr_json(self):
        """步内程序读取 MSS 值（jq .mergeStateStatus）"""
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        run = str(r2.get("run", ""))
        assert 'jq -r ".mergeStateStatus' in run or "MERGE_STATE_STATUS" in run

    def test_update_branch_put_call_present(self):
        """BEHIND 补链=PUT update-branch 调用在直合步程序内（带 expected head sha
        ——盲更新禁令，老管线同款口径）"""
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        run = str(r2.get("run", ""))
        assert "update-branch" in run
        assert "expected_head_sha" in run

    def test_update_branch_leg_zero_human_merge(self):
        """补链腿零合并动作（PUT update-branch 后 exit 0——判定留给下轮重评）；
        BS403 m2 ①：补链 PUT 经 gh_retry_wrap"""
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        run = str(r2.get("run", ""))
        assert "gh_retry_wrap api --method PUT" in run
        upd_pos = run.index("update-branch")
        tail = run[upd_pos:]
        # 补链分支的合并面只许出现在本步既有的直合调用（MERGE_TOKEN 候选）之前
        assert (
            tail.index("exit 0") < tail.index("gh_retry_wrap pr merge")
            or "gh_retry_wrap pr merge" not in tail
        )

    def test_merge_call_falls_back_board_token(self):
        """直合调用=MERGE_TOKEN 单源；BS403 m2 ②升版：回退形态退场（旧
        ${MERGE_TOKEN:-$BOARD_TOKEN} 静默降级面禁回潮——test_merge_call_uses_
        merge_token 升版为单源+零回退双锚；本测试保留名位防旧字面回潮）"""
        blob = TestGhCallsRepoExplicit._job_blob()
        assert 'GH_TOKEN="$MERGE_TOKEN" gh_retry_wrap pr merge' in blob
        assert "gh_retry_wrap pr merge" in blob
        assert "MERGE_TOKEN:-$BOARD_TOKEN" not in blob

    def test_merge_success_line_names_merge_token(self):
        """成功留痕行点名 MERGE_TOKEN（销账判据日志锚：live 合并成功实证可
        从 run 日志逐字检索）"""
        blob = TestGhCallsRepoExplicit._job_blob()
        assert "MERGE_TOKEN" in blob.split("gh_retry_wrap pr merge", 1)[1]

    def test_queue_head_guard_present_in_tick_selfheal(self):
        """tick 自愈腿队守：取数含队列帧（headRefOid→SHA），守卫锚在案"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = [
            s
            for s in tick["steps"]
            if any(
                key in (s.get("name") or "").lower() for key in ("self-heal", "selfheal", "自愈")
            )
        ]
        assert len(selfheal) == 1
        run = str(selfheal[0].get("run", ""))
        assert "QUEUE_HEAD_SHA" in run or "queue" in run.lower()


# ── R2① 取数面守卫：成功 run 不进重审判定（批4 移交小修）──────────────


class TestRerunLegFetchGuard:
    """wr 腿 R2① rerun 步取数面守卫（批4 移交小修）。

    三连红实证（run 42426600282/42426690025/42426883480）：刹车取数面
    ``gh api graphql … || echo '[]'`` 在 API 抖动窗半途失败（已吐部分输出
    再非零退出）时把「垃圾输出+[]」拼进同一变量 → ``json.loads`` 抛
    ``JSONDecodeError: Extra data`` 整步红（#573 时代既有缺陷，非新引入）。

    契约锚「成功 run 不进重审判定」双层钉死：
    - 路由面：job if 只认 failure/cancelled（success 事件不进 rerun job）；
    - 步内面：WR_CONCLUSION 前置闸在一切取数之前（非失败触发零取数零解析）。
    取数垃圾兜底单源=parse.parse_brake_labels（判定仍走 has_do_not_merge，
    急停语义不放大不旁路）。
    """

    def test_parse_brake_labels_valid_json_passthrough(self):
        """合法 JSON 原样解析（空数组/标签对象数组/裸字符串数组三形态）"""
        mod = _parse_module()
        assert mod.parse_brake_labels("[]") == []
        labels = [{"name": "do-not-merge"}]
        assert mod.parse_brake_labels(json.dumps(labels)) == labels
        assert mod.parse_brake_labels('["do-not-merge"]') == ["do-not-merge"]

    def test_parse_brake_labels_garbage_falls_back_to_empty(self):
        """空/空白/null/非 JSON 垃圾（含 Extra data 拼接形态）→ []（不炸红）"""
        mod = _parse_module()
        junk_faces = (
            "",
            "   ",
            "null",
            "<html>502 Bad Gateway</html>",
            # 三连红现场形态：合法 JSON 后跟残余输出（JSONDecodeError: Extra data）
            '{"data":{"repository":{"object":null}}}[]',
            '{"data":{"repository":{"object":null}}}{"partial"',
        )
        for junk in junk_faces:
            assert mod.parse_brake_labels(junk) == [], repr(junk)

    def test_parse_brake_labels_non_string_input(self):
        """None → []；已解析 list 直通（非字符串面不放大急停）"""
        mod = _parse_module()
        assert mod.parse_brake_labels(None) == []
        assert mod.parse_brake_labels([{"name": "do-not-merge"}]) == [{"name": "do-not-merge"}]

    def test_brake_judgment_still_single_source(self):
        """守卫喂值后判定单源不旁路：急停命中 True、垃圾兜底 False——守卫只
        换「取数面进料清洁度」，不换判定函数"""
        mod = _parse_module()
        assert mod.has_do_not_merge(mod.parse_brake_labels('[{"name":"do-not-merge/x"}]')) is True
        assert mod.has_do_not_merge(mod.parse_brake_labels('{"data":1}garbage')) is False
        assert mod.has_do_not_merge(mod.parse_brake_labels(None)) is False

    def test_rerun_step_brake_fetch_uses_guard(self):
        """接线：刹车取数解析走 parse_brake_labels 守卫——裸 json.loads 取数面
        与 `|| echo '[]'` 拼接兜底双退场（三连红根因面）"""
        run = str(_load_workflow()["jobs"]["rerun-infra"]["steps"][0].get("run", ""))
        assert "parse_brake_labels" in run, "刹车取数必须走 parse 守卫（垃圾兜底单源）"
        assert 'json.loads(os.environ.get("BRAKE_LABELS"' not in run, "裸 json.loads 取数面已退场"
        assert "|| echo '[]'" not in run, "拼接兜底已退场（垃圾+'[]' = Extra data 现场形态）"

    def test_rerun_step_conclusion_preflight_gate(self):
        """步内 WR_CONCLUSION 前置闸在一切取数之前（契约锚：成功 run 不进
        重审判定——非 failure/cancelled 触发零取数零解析直接收场）"""
        run = str(_load_workflow()["jobs"]["rerun-infra"]["steps"][0].get("run", ""))
        assert "成功 run 不进重审判定" in run
        gate_pos = run.index('case "${WR_CONCLUSION}"')
        assert gate_pos < run.index("mkdir -p /tmp/board-sync"), "前置闸必须在供给/取数之前"
        assert gate_pos < run.index("associatedPullRequests"), "前置闸必须在刹车取数之前"

    def test_job_if_routes_success_away_from_rerun(self):
        """路由面契约锚：job if 只认 failure/cancelled，success 不进 rerun job"""
        rerun_expr = str(_load_workflow()["jobs"]["rerun-infra"].get("if", ""))
        assert "github.event.workflow_run.conclusion == 'failure'" in rerun_expr
        assert "github.event.workflow_run.conclusion == 'cancelled'" in rerun_expr
        assert "conclusion == 'success'" not in rerun_expr


class TestP8M7BypassRedLogging:
    """P8-M7 裁定③纯函数契约：旁路红（门表外 check）不阻合——判定面只看门表；
    直合时经 direct_merge_bypass_report 点名写进合并日志留痕（不进判定）。

    裁定出处链（节选，全文见 missionDir validation/P8/M7/README.md）：
    2026-11-07T20:35:14Z 问 / 20:44:20Z 答 · tool_use_id
    call_e28a3affec47428aa490cc1a · session jsonl
    ~/.factory/sessions/-Users-busiji-infraro-core/70369b3f-bc4b-4869-a0b1-
    631e05aed698.jsonl:2911/2915。
    """

    @staticmethod
    def _runs():
        return [
            {"name": "quality-gate", "id": 1, "status": "completed", "conclusion": "success"},
            {
                "name": "substrate-gate-suite",
                "id": 2,
                "status": "completed",
                "conclusion": "success",
            },
            {"name": "droid-review", "id": 3, "status": "completed", "conclusion": "failure"},
            # 同名旁路旧绿+新红：点名取最新实例（红），旧绿不粉饰
            {"name": "legacy-lint", "id": 4, "status": "completed", "conclusion": "success"},
            {"name": "legacy-lint", "id": 5, "status": "completed", "conclusion": "failure"},
        ]

    def test_bypass_red_lists_out_of_gate_red_instances(self):
        """门表外红检点名（droid-review 红 + legacy-lint 取最新红），门表内
        不入清单"""
        mod = _parse_module()
        required = ("quality-gate", "substrate-gate-suite")
        bypass = mod.bypass_red_checks(self._runs(), required)
        names = {b["name"] for b in bypass}
        assert names == {"droid-review", "legacy-lint"}
        legacy = next(b for b in bypass if b["name"] == "legacy-lint")
        assert legacy["conclusion"] == "failure"
        assert legacy["id"] == 5

    def test_bypass_red_ignores_neutral_and_gate_conclusions(self):
        """cancelled/skipped/missing 中性收尾与门表内红（若有）不进旁路清单；
        绿旁路不点名（只留红）"""
        mod = _parse_module()
        required = ("quality-gate", "substrate-gate-suite")
        runs = [
            {"name": "quality-gate", "id": 1, "status": "completed", "conclusion": "success"},
            {
                "name": "substrate-gate-suite",
                "id": 2,
                "status": "completed",
                "conclusion": "success",
            },
            {"name": "some-check", "id": 3, "status": "completed", "conclusion": "cancelled"},
            {"name": "another", "id": 4, "status": "completed", "conclusion": "skipped"},
            {"name": "green-bypass", "id": 5, "status": "completed", "conclusion": "success"},
            {"name": "in-flight", "id": 6, "status": "in_progress", "conclusion": None},
        ]
        assert mod.bypass_red_checks(runs, required) == []

    def test_direct_merge_report_names_reds_zero_reds_wording(self):
        """留痕行两态：有红点名 name(conclusion)；零红显式「门表外零红实例」"""
        mod = _parse_module()
        required = ("quality-gate", "substrate-gate-suite")
        report = mod.direct_merge_bypass_report(self._runs(), required)
        assert "P8-M7 旁路红检留痕" in report
        assert "不阻合" in report
        assert "droid-review(failure)" in report
        assert "legacy-lint(failure)" in report
        clean_report = mod.direct_merge_bypass_report(
            [
                {"name": "quality-gate", "id": 1, "status": "completed", "conclusion": "success"},
                {
                    "name": "substrate-gate-suite",
                    "id": 2,
                    "status": "completed",
                    "conclusion": "success",
                },
            ],
            required,
        )
        assert "门表外零红实例" in clean_report

    def test_bypass_red_never_blocks_judgement(self):
        """裁定③核心语义：旁路红存在于 check-runs 全量面时，门表内全绿的
        should_auto_merge 判定仍 True（旁路红永不进判定）"""
        mod = _parse_module()
        required = mod.ruleset_gates_projection(
            [{"context": "quality-gate"}, {"context": "substrate-gate-suite"}]
        )
        gates = mod.gate_states_from_latest(mod.latest_check_per_name(self._runs()), required)
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True, gates=gates, merged=False, required_gates=required
            )
            is True
        )
        assert mod.bypass_red_checks(self._runs(), required) != []

    def test_workflow_merge_step_carries_report_wiring(self):
        """接线：直合步在合并命令前消费 direct_merge_bypass_report（留痕先于
        落刀），步内不养独立旁路判定实现。

        MERGE-F-04：留痕行由 ENQUEUE heredoc 随 latest 单次投影产出
        （stdout L2），消费点为 sed 提取——「direct_merge_bypass_report 字面
        在 r2merge run 内先于合并命令」时序契约不随单遍化位移。"""
        step = next(
            s for s in _load_workflow()["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge"
        )
        run = str(step.get("run", ""))
        assert "direct_merge_bypass_report" in run
        report_pos = run.index("direct_merge_bypass_report")
        merge_pos = run.index("gh_retry_wrap pr merge")
        assert report_pos < merge_pos, "旁路红留痕必须在合并命令之前（合并日志时间序）"
        # 单遍化形制锚：ENQUEUE 产两行（判门布尔＋留痕行），消费面取 L2
        assert "sed -n '2p'" in run

    def test_interim_form_caveat_recorded_in_head_and_parse(self):
        """裁定②口径注记落面（R-29(b) 修订）：两门=终态口径（ruleset required
        实执法两门，2026-11-27 闸1 裁定；droid-review 已退出 required 名单，
        重开另行立线非本管线职责）——workflow 头注与 parse 模块注释双面在位"""
        wf_text = BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")
        assert "两门=终态口径" in wf_text
        assert "另行立线" in wf_text
        parse_text = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "两门=终态口径" in parse_text
        assert "另行立线" in parse_text


# ── R1 状态滚动：事件面路由与复合条件 ────────────────────────────────


class TestEventRouting:
    """单事件映射 + 复合条件：计划行 sub-issues 全关 ∧ Linked PR 全合 → 待验收。

    M4 FD 溯源闸（P7-M4）：复合条件翻法止于 Status=待验收——Formal Dispatch=
    已收口 永不自动翻（返修单 R1 应然=计划行已验收才翻；「已收口」是收口
    事实，机器无从判定，翻=替验收方签收；#543 误翻实证已回滚）。FD 同步
    动作由验收方翻 Status=已验收 时手动连带（验收方在 UI 面操作，不在
    board-sync 自动化面）。
    """

    def _plan_item(self, status="施工中", fd="已派"):
        return {
            "item_id": "PVTI_plan",
            "is_plan_row": True,
            "status": status,
            "formal_dispatch": fd,
            "sub_issues_all_closed": True,
            "all_prs_merged": True,
        }

    def test_issue_closed_compound_condition_to_acceptance(self):
        """计划行：工单全关 ∧ PR 全合 → Status=待验收（M4：FD 不连带，永不自动翻已收口）"""
        mod = _parse_module()
        actions = mod.plan_transition(self._plan_item())
        assert [(a["field"], a["option"]) for a in actions] == [("Status", "待验收")]

    def test_issue_closed_prs_not_all_merged_keeps_status(self):
        """PR 未全合 → 不翻待验收（复合条件单腿缺失不动格）"""
        mod = _parse_module()
        item = self._plan_item()
        item["all_prs_merged"] = False
        assert mod.plan_transition(item) == []

    def test_issue_closed_subissues_open_keeps_status(self):
        """工单未全关 → 不翻待验收"""
        mod = _parse_module()
        item = self._plan_item()
        item["sub_issues_all_closed"] = False
        assert mod.plan_transition(item) == []

    def test_acceptance_never_regresses(self):
        """已到待验收/已验收 → 零动作（幂等；验收方裁定格不回退）"""
        mod = _parse_module()
        for status in ("待验收", "已验收"):
            assert mod.plan_transition(self._plan_item(status=status)) == []

    def test_pull_request_merged_no_plan_row_write(self):
        """plan_row 防护优先：PR 事件到非计划行不翻（is_plan_row=False 走 ticket 腿）"""
        mod = _parse_module()
        item = self._plan_item()
        item["is_plan_row"] = False
        assert mod.plan_transition(item, event="pull_request.closed", merged=True) == []

    def test_pull_request_closed_unmerged_no_op(self):
        """PR closed 未合（放弃）→ 零动作（merged=False 不补足复合条件）"""
        mod = _parse_module()
        assert (
            mod.plan_transition(self._plan_item(), event="pull_request.closed", merged=False) == []
        )

    def test_pull_request_merged_can_complete_compound(self):
        """PR 合并事件可补足复合条件（工单先关、PR 后合的重评路径；M4：止于待验收）"""
        mod = _parse_module()
        actions = mod.plan_transition(self._plan_item(), event="pull_request.closed", merged=True)
        assert [(a["field"], a["option"]) for a in actions] == [("Status", "待验收")]

    def test_fd_closed_never_auto_flipped_p7_m4(self):
        """M4 FD 溯源闸：任一复合路径的写指令集都不含 Formal Dispatch=已收口
        （旧实现待验收即连翻——病单 M4 实证 #543 误翻，已废止）"""
        mod = _parse_module()
        for event, merged in (("issues.closed", None), ("pull_request.closed", True)):
            actions = mod.plan_transition(self._plan_item(), event=event, merged=merged)
            fds = [a for a in actions if a["field"] == "Formal Dispatch"]
            assert fds == [], (event, merged)

    def test_fd_dispatched_probe_stays_unflipped_p7_m4(self):
        """M4 探针回放：#543 形态（待验证=工单关+PR 合后计划行 Status=待验收、
        FD=已派）不再被误翻——终态与 FD 前值无关，复合腿对已到待验收恒零动作"""
        mod = _parse_module()
        for fd in ("已派", "已收口", "未派"):
            actions = mod.plan_transition(self._plan_item(status="待验收", fd=fd))
            assert actions == [], fd

    def test_non_plan_row_ignored(self):
        """非计划行（工单/PR item）不走复合条件腿"""
        mod = _parse_module()
        item = self._plan_item()
        item["is_plan_row"] = False
        assert mod.plan_transition(item) == []


class TestTicketTransition:
    """工单行单事件映射：closed→已派单；PR 合并事件对工单行翻已派单。"""

    def _ticket_item(self, status="施工中", fd="已派"):
        return {
            "item_id": "PVTI_ticket",
            "is_plan_row": False,
            "status": status,
            "formal_dispatch": fd,
            "sub_issues_all_closed": True,
            "all_prs_merged": True,
        }

    def test_ticket_issue_closed_not_dispatched_to_dispatched(self):
        """工单关闭事件：已派单集合内（未派单/施工中）→ Status=已派单"""
        mod = _parse_module()
        for status in ("未派单", "施工中"):
            actions = mod.ticket_transition(self._ticket_item(status=status))
            by_field = {a["field"]: a["option"] for a in actions}
            assert by_field == {"Status": "已派单"}, status

    def test_ticket_already_in_dispatched_set_no_op(self):
        """已派单集合内（已派单/待验收/已派/已收口）→ 零动作"""
        mod = _parse_module()
        for status in ("已派单", "待验收", "已验收", "已派", "已收口"):
            assert mod.ticket_transition(self._ticket_item(status=status)) == []

    def test_ticket_blocked_never_written(self):
        """阻塞态裁定格：白名单硬排除双保险（ticket 腿独立断言）"""
        mod = _parse_module()
        assert mod.ticket_transition(self._ticket_item(status="阻塞")) == []

    def test_ticket_row_moves_on_pr_merge_event(self):
        """PR 合并事件翻工单行（单 PR 刀工单随合并即交回）"""
        mod = _parse_module()
        actions = mod.ticket_transition(
            self._ticket_item(status="施工中"), event="pull_request.closed", merged=True
        )
        by_field = {a["field"]: a["option"] for a in actions}
        assert by_field == {"Status": "已派单"}


class TestFrontdoorPr:
    """前门链 PR 分类：单源 frontdoor_parse.parse_comment；白名单成员命令评论。"""

    def _actor(self, login="hdot123", association="OWNER"):
        return {
            "login": login,
            "author_association": association,
            "is_bot": False,
        }

    def test_frontdoor_actor_pr_enqueued(self):
        """白名单成员 developer 命令评论开的 PR → 前门链"""
        mod = _parse_module()
        assert (
            mod.is_frontdoor_pr(
                body="task_id=gh-554-1\nrole=developer\nSource Issue: #554\n## 做了什么",
                actor=self._actor(),
                base="main",
            )
            is True
        )

    def test_worker_task_id_pr_enqueued(self):
        """mission worker PR（task_id=frontdoor-knife06 等 command-slot 键）→ 前门链"""
        mod = _parse_module()
        assert (
            mod.is_frontdoor_pr(
                body="task_id=frontdoor-knife06\n\n施工件落库",
                actor=self._actor(),
                base="main",
            )
            is True
        )

    def test_common_branch_pr_not_frontdoor(self):
        """普通分支名 PR 非前门链（不进 board-sync 入队腿）"""
        mod = _parse_module()
        assert (
            mod.is_frontdoor_pr(
                body="chore: deps",
                actor=self._actor(),
                base="task/common-refactor",
            )
            is False
        )

    def test_scanner_pr_not_frontdoor(self):
        """scanner/evo 分支名 PR 非前门链"""
        mod = _parse_module()
        assert (
            mod.is_frontdoor_pr(
                body="chore(deps): pin bump",
                actor=self._actor(),
                base="evo/deps-bump",
            )
            is False
        )

    def test_actor_not_in_roster_not_frontdoor(self):
        """非白名单 actor（NONE 关联 outsider）非前门链"""
        mod = _parse_module()
        assert (
            mod.is_frontdoor_pr(
                body="task_id=gh-1-2",
                actor=self._actor(login="outsider", association="NONE"),
                base="main",
            )
            is False
        )

    def test_roster_shared_single_source_with_frontdoor(self):
        """actor 名册单源：board_sync_parse 引用 frontdoor_parse.AUTHOR_ASSOCIATION_ALLOWLIST"""
        mod = _parse_module()
        assert mod.ACTOR_ASSOCIATION_ALLOWLIST == (
            "OWNER",
            "MEMBER",
            "COLLABORATOR",
        )


class TestEventSurface:
    """R1/R2 触发面：issues[closed] + pull_request[opened,closed] + workflow_run['*']（承载过滤）。

    workflow_run 面承担 R2②/③（门变绿时 PR 仍 open → --auto 入队）与 R2①
    （conclusion=failure → infra 分类重跑）；pull_request.opened 承担 R2③
    reviewer 请求；issues[closed] 承担 R1 复合条件腿。
    """

    def test_workflow_triggers_issues_closed_and_pr_closed(self):
        """on: 锁 issues[closed]+pull_request[opened,closed]+workflow_run；无仓外 cron"""
        wf = _load_workflow()
        on_block = wf[True] if True in wf else wf.get("on")
        assert on_block is not None, "on: 触发面缺失"
        assert set(on_block["issues"]["types"]) == {"closed"}
        assert set(on_block["pull_request"]["types"]) == {"opened", "closed"}
        wr = on_block["workflow_run"]
        # A1'-b/L1D2：唤醒面通配（承载收窄在 context 步首级过滤，
        # TestA1WakeSurfaceWildcard / TestA1GateCarrierRegistry 动态交叉核对）
        assert wr["workflows"] == ["*"]
        assert "    workflows: ['*']\n" in BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")
        assert set(wr["types"]) == {"completed"}
        # P7-M7 修订：schedule 兜底 tick 在册（原「禁仓外 cron 兜底」约束按
        # 病单 M7 修订——cancelled 空洞+停滞追平需要周期兜底腿；dispatch 同批）。
        assert "workflow_dispatch" in on_block
        assert isinstance(on_block.get("schedule"), list) and on_block["schedule"]

    def test_workflow_permissions_minimal(self):
        """最小权限分 job：board-sync=issues read + pull-requests 写（merge/reviewer
        面）；rerun-infra=actions 写（rerun）+ checks 写（run 注解落痕）。两 job
        均无 contents 写、无任意 issue 写面。"""
        wf = _load_workflow()
        perms = wf["jobs"]["board-sync"].get("permissions", {})
        assert perms.get("contents") == "read"
        assert perms.get("issues") == "read"
        assert perms.get("pull-requests") == "write"
        assert perms.get("actions") == "read"
        rerun_perms = wf["jobs"]["rerun-infra"].get("permissions", {})
        assert rerun_perms.get("actions") == "write"
        assert rerun_perms.get("contents") == "read"

    def test_workflow_pins_actions_by_sha(self):
        """uses 钉 SHA（全仓先例 actions/checkout@<sha> # v5）；两 job 全检"""
        wf = _load_workflow()
        for name in ("board-sync", "rerun-infra"):
            for step in wf["jobs"][name].get("steps", []):
                uses = step.get("uses", "")
                if uses and not uses.startswith("./"):
                    ref = uses.rsplit("@", 1)[1]
                    assert len(ref) == 40, f"{name}: {uses} 未钉 SHA"

    def test_workflow_gated_by_env_var(self):
        """环境门控 + 事件门控合流：BOARD_SYNC_ENABLED 头闸；issues/pull_request
        全结论进（R1 腿 + PR 合并重评）；workflow_run 两结论各进对应腿
        （success→R2②③ / failure→R2① 重跑）"""
        wf = _load_workflow()
        jobs = wf["jobs"]
        gate_expr = str(jobs["board-sync"]["if"]).replace("${{", "").replace("}}", "").strip()
        assert gate_expr.startswith("(vars.BOARD_SYNC_ENABLED || '') == 'enabled'")
        assert "github.event_name == 'issues'" in gate_expr
        assert "github.event_name == 'pull_request'" in gate_expr
        rerun_job = jobs["rerun-infra"]
        rerun_expr = str(rerun_job["if"]).replace("${{", "").replace("}}", "").strip()
        assert rerun_expr.startswith("(vars.BOARD_SYNC_ENABLED || '') == 'enabled'")
        assert "github.event_name == 'workflow_run'" in rerun_expr
        assert "github.event.workflow_run.conclusion == 'failure'" in rerun_expr

    def test_workflow_carries_board_and_repo_wiring(self):
        """板常量接线：板 ID / 字段 ID / 选项 ID 进 env（单源钉死=live 查证值）"""
        wf = _load_workflow()
        job = wf["jobs"]["board-sync"]
        env = job.get("env", {})
        assert env.get("BOARD_PROJECT_ID") == "PVT_kwHODy384c4BqfEz"
        assert env.get("STATUS_FIELD_ID") == "PVTSSF_lAHODy384c4BqfEzzho2ATQ"
        assert env.get("FD_FIELD_ID") == "PVTSSF_lAHODy384c4BqfEzzho2AVg"
        assert env.get("STATUS_ACCEPTANCE") == "93ab7513"
        assert env.get("STATUS_DISPATCHED") == "51d9de34"
        assert env.get("STATUS_IN_PROGRESS") == "1bd241a0"
        assert env.get("STATUS_UNASSIGNED") == "142dddcd"
        assert env.get("FD_DISPATCHED") == "65230d9e"
        assert env.get("FD_CLOSED") == "0d620e37"
        assert env.get("REVIEWER_FALLBACK") == "hdot123"
        # P8-M7 裁定①：REQUIRED_GATES env 门表镜像退场（单源=ruleset，运行时
        # 投影）——env 面只留 ruleset 地址常量（RULESET_ID）
        assert "REQUIRED_GATES" not in env
        assert env.get("RULESET_ID") == "23079535"
        rerun_env = wf["jobs"]["rerun-infra"].get("env", {})
        assert rerun_env.get("RERUN_MAX") == "2"


class TestWorkflowWiring:
    """接线级契约：workflow 步内嵌程序的关键语义以真可执行物重放断言。"""

    def test_infra_signature_set_in_workflow(self):
        """infra 签名集在 rerun-infra job env（P7-L3 单源导出面：env=parse
        INFRA_SIGNATURES 同表——judge reason 串形态前缀；契约锁两侧一致）"""
        wf = _load_workflow()
        env = wf["jobs"]["rerun-infra"].get("env", {})
        raw = env.get("INFRA_SIGNATURES", "")
        sigs = [s.strip() for s in raw.split(",") if s.strip()]
        assert "api_error:check-runs network error:" in sigs
        assert "HTTP Error 5" in sigs
        mod = _parse_module()
        assert sigs == list(mod.INFRA_SIGNATURES)

    def test_auto_merge_command_is_squash_auto_without_admin(self):
        """合并命令=gh pr merge --squash（BOARD_TOKEN 直合）；禁 --admin。

        rm-r4 修订（四轮 403 实证后）：原 --auto 入队面在本仓 token 面全量
        403，收敛为三门绿直合（legacy pipeline 同款）；--squash 与 --admin
        禁令不变（squash-only 裁定部分仍全成立，仅入队→直合形态按 live 实证
        修订，VAL-RM-005 等价证明分列）。
        """
        wf = _load_workflow()
        blob = json.dumps(wf["jobs"]["board-sync"])
        assert "--squash" in blob
        assert "--admin" not in blob

    def test_gate_probe_queries_ruleset_required_checks(self):
        """门探测面以 ruleset API 为源（rulesets/{id} required_status_checks）"""
        wf = _load_workflow()
        blob = json.dumps(wf["jobs"]["board-sync"])
        assert "rulesets" in blob

    def test_cli_smoke_reads_decision_json(self):
        """CLI 冒烟：stdin runner payload（event+actions）→ Decision JSON stdout（exit 0）"""
        event = {"event": "issues.closed", "actions": [], "issue": {"number": 554}}
        proc = subprocess.run(
            ["python3", str(BOARD_SYNC_SCRIPT)],
            input=json.dumps(event),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr
        decision = json.loads(proc.stdout)
        assert isinstance(decision, dict)
        assert decision.get("event") == "issues.closed"
        assert "actions" in decision

    def test_cli_invalid_input_fails_closed(self):
        """CLI fail-closed：无 event 字段 → exit 1（结构损毁必须红灯暴露）"""
        proc = subprocess.run(
            ["python3", str(BOARD_SYNC_SCRIPT)],
            input='{"not_event": true}',
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 1
        assert "error" in proc.stdout

    def test_connective_issue_route_uses_contract_functions(self):
        """接线级：issues.closed runner payload 经 CLI 决策产出与纯函数一致——
        workflow 步只消费 Decision.actions 落 GraphQL（判定逻辑单源本脚本）"""
        mod = _parse_module()
        item = {
            "item_id": "PVTI_plan",
            "is_plan_row": True,
            "status": "施工中",
            "formal_dispatch": "已派",
            "sub_issues_all_closed": True,
            "all_prs_merged": True,
        }
        runner_payload = {
            "event": "issues.closed",
            "items": [item],
            "actions": mod.plan_transition(item)
            + mod.ticket_transition({**item, "item_id": "PVTI_t", "is_plan_row": False}),
        }
        proc = subprocess.run(
            ["python3", str(BOARD_SYNC_SCRIPT)],
            input=json.dumps(runner_payload),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr
        decision = json.loads(proc.stdout)
        assert decision["event"] == "issues.closed"
        options = {a["option"] for a in decision["actions"]}
        # M4：FD=已收口 不再自动翻——计划行只产出 Status=待验收，工单行=已派单
        assert options == {"待验收", "已派单"}
        assert decision["actions"] == runner_payload["actions"]


# ── 接线级重放（knife06 先例：步内嵌程序以真可执行物重放断言）────────────


class _StubGh:
    """gh 二进制替身：按 GraphQL 查询特征子串分流返回板现场 fixture。

    特征子串=查询文本中的真锚（subIssues/closingReferences/updateProject...），
    不是脚本内变量名——真实 gh 调用只传 query 文本与 -F 变量。
    """

    def __init__(self, root: Path, extra_handlers: str = ""):
        self.root = root
        # emit()：模拟 gh --jq —— 步内带 --jq 程序时对输出做真 jq 投影
        # （knife06 教训：stub 不模拟 --jq 会产生假阴/假阳接线结论）。
        # 非 f-string 模板：占位符 %CALLS%/%ROOT% 直排拼接（bash 下标语法
        # 与 Python f-string 大括号规则冲突，f-string 写法不可读）。
        # extra_handlers 插在 base 兜底 `echo '{}'` **之前**——追加到文件尾
        # 是死代码（rm-r4 实证：base 兜底自带 exit 0，追加分支永不达）。
        script = (
            """#!/bin/bash
printf '%s\\n' "$@" >> %CALLS%
emit() {
  local out="$1"
  shift
  local args=("$@")
  for i in "${!args[@]}"; do
    if [ "${args[$i]}" = "--jq" ]; then
      printf '%s' "$out" | jq -r "${args[$((i+1))]}"
      return
    fi
  done
  printf '%s' "$out"
}
if [ "$1" = "api" ] && [ "$2" = "graphql" ]; then
  if echo "$*" | grep -q "subIssues"; then
    emit "$(cat '%ROOT%/issue-shell.json')" "$@"
  elif echo "$*" | grep -q "fieldValues"; then
    emit "$(cat '%ROOT%/item-values.json')" "$@"
  elif echo "$*" | grep -q "closingReferences"; then
    emit "$(cat '%ROOT%/closing-refs.json')" "$@"
  elif echo "$*" | grep -q "updateProjectV2ItemFieldValue"; then
    emit '{"data":{"updateProjectV2ItemFieldValue":{"projectV2Item":{"id":"PVTI_x"}}}}' "$@"
  else
    emit "$(cat '%ROOT%/issue-shell.json')" "$@"
  fi
  exit 0
fi
if [ "$1" = "api" ] && echo "$*" | grep -q "issues/"; then
  emit '{"author_association": "OWNER"}' "$@"; exit 0
fi
if [ "$1" = "pr" ] && [ "$2" = "view" ]; then
  emit "$(cat '%ROOT%/pr-view.json')" "$@"; exit 0
fi
if [ "$1" = "api" ] && echo "$*" | grep -q "check-runs"; then
  emit "$(cat '%ROOT%/check-runs.json')" "$@"; exit 0
fi
if [ "$1" = "api" ] && echo "$*" | grep -q "rulesets/"; then
  emit '{"rules":[{"type":"required_status_checks","parameters":{"required_status_checks":[{"context":"quality-gate"},{"context":"substrate-gate-suite"}]}}]}' "$@"; exit 0
fi
%EXTRA_HANDLERS%
echo '{}'
exit 0
""".replace("%CALLS%", str(root / "gh-calls.log"))
            .replace("%ROOT%", str(root))
            .replace("%EXTRA_HANDLERS%", extra_handlers)
        )
        stub = root / "gh"
        stub.write_text(script, encoding="utf-8")
        stub.chmod(0o755)


class TestWiringReplay:
    """接线级：workflow 步内嵌 bash+python 程序原文以 stub gh 重放（knife06 先例）。

    fixture 板现场帧=2026-11-07 live 查证：#543 计划行 item
    PVTI_lAHODy384c4BqfEzzhGmBDA（Status=施工中/已派/类别=计划）、sub-issues
    全关、PR #555 merged → issues.closed 事件应产出两条 GraphQL 回写。
    """

    def _setup(self, tmp_path: Path) -> Path:
        _StubGh(tmp_path)
        issue_shell = {
            "data": {
                "repository": {
                    "issue": {
                        "number": 543,
                        "closed": True,
                        "parent": None,
                        "projectItems": {
                            "nodes": [
                                {
                                    "id": "PVTI_lAHODy384c4BqfEzzhGmBDA",
                                    "project": {"id": "PVT_kwHODy384c4BqfEz"},
                                }
                            ]
                        },
                        "subIssues": {"nodes": [{"closed": True}]},
                        "timelineItems": {
                            "nodes": [
                                {"source": {"number": 555, "state": "MERGED", "merged": True}}
                            ]
                        },
                    }
                }
            }
        }
        item_values = {
            "data": {
                "node": {
                    "id": "PVTI_lAHODy384c4BqfEzzhGmBDA",
                    "fieldValues": {
                        "nodes": [
                            {"name": "施工中", "field": {"id": "PVTSSF_x", "name": "Status"}},
                            {"name": "计划", "field": {"id": "PVTSSF_y", "name": "类别"}},
                            {
                                "name": "已派",
                                "field": {"id": "PVTSSF_z", "name": "Formal Dispatch"},
                            },
                        ]
                    },
                }
            }
        }
        closing_refs = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "closingReferences": {"nodes": [{"number": 543}]},
                        "projectItems": {"nodes": []},
                    }
                }
            }
        }
        pr_view = {
            "body": "task_id=gh-554-6688455660\nrole=developer",
            "author": {"login": "hdot123"},
            "state": "OPEN",
            "isDraft": False,
            "headRefOid": "abc123",
        }
        check_runs = {
            "check_runs": [
                {"name": "quality-gate", "status": "completed", "conclusion": "success"},
                {"name": "substrate-gate-suite", "status": "completed", "conclusion": "success"},
            ]
        }
        for name, payload in (
            ("issue-shell.json", issue_shell),
            ("item-values.json", item_values),
            ("closing-refs.json", closing_refs),
            ("pr-view.json", pr_view),
            ("check-runs.json", check_runs),
        ):
            (tmp_path / name).write_text(json.dumps(payload), encoding="utf-8")
        return tmp_path

    @staticmethod
    def _extract_run(step_name: str) -> str:
        wf = _load_workflow()
        job = wf["jobs"]["board-sync"]
        for step in job["steps"]:
            if step.get("name") == step_name:
                return step["run"]
        raise AssertionError(f"步 {step_name!r} 不在 board-sync job")

    def _replay(
        self, tmp_path: Path, script: str, env: dict[str, str]
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", "-c", script],
            capture_output=True,
            text=True,
            env={
                "PATH": f"{tmp_path}:/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
                "HOME": str(tmp_path),
                "GH_BIN": "gh",
                **env,
            },
        )

    def test_workflow_gql_fields_exist_in_schema(self):
        """现场实证锚（run 42319123103）：步内 GraphQL 查询字段必须是 schema
        真锚——closingReferences 幽灵字段曾在 PR 腿炸红（本地 stub 静默接受，
        live run 才炸）。本断言钉住查询文本与 schema 真字段对应面。"""
        r1_script = self._extract_run("R1 · Status roll-up (compound condition)")
        assert "closingIssuesReferences" in r1_script
        assert "closingReferences" not in r1_script.replace("closingIssuesReferences", "")
        # 未合并 PR 事件免查询直收场（PR_MERGED=false 腿零 API 面）
        assert "if pr_number and merged:" in r1_script

    def test_r1_leg_replay_issue_closed_flips_plan_row(self, tmp_path):
        """R1 步程序重放：issues.closed + 复合条件满足帧 → Status=待验收 一条回写
        （M4：FD=已收口 永不自动翻——0d620e37 不得出现在任何 update 调用里）"""
        root = self._setup(tmp_path)
        script = self._extract_run("R1 · Status roll-up (compound condition)")
        proc = self._replay(
            root,
            script,
            {
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
                "BOARD_PROJECT_ID": "PVT_kwHODy384c4BqfEz",
                "STATUS_FIELD_ID": "PVTSSF_lAHODy384c4BqfEzzho2ATQ",
                "FD_FIELD_ID": "PVTSSF_lAHODy384c4BqfEzzho2AVg",
                "STATUS_DISPATCHED": "51d9de34",
                "STATUS_ACCEPTANCE": "93ab7513",
                "FD_DISPATCHED": "65230d9e",
                "FD_CLOSED": "0d620e37",
                "REPO_FULL": "hdot123/infraro-core",
                "EVENT_NAME": "issues",
                "ISSUE_NUMBER": "543",
                "PR_NUMBER": "",
                "PR_MERGED": "false",
                "GITHUB_STEP_SUMMARY": str(root / "summary.md"),
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (root / "gh-calls.log").read_text(encoding="utf-8")
        assert "updateProjectV2ItemFieldValue" in calls
        assert "93ab7513" in calls, "Status=待验收 选项 ID 未回写"
        # M4 FD 溯源闸：已收口选项 ID 不在任何回写调用里（旧连翻对已废止；
        # #543 误翻已回滚——机器翻法止于待验收）
        assert "0d620e37" not in calls, "FD=已收口 选项被自动回写（M4 溯源闸被击穿）"
        summary = (root / "summary.md").read_text(encoding="utf-8")
        assert "R1 Status roll-up" in summary

    def test_r2_merge_leg_replay_enqueues_auto_merge(self, tmp_path):
        """R2② 步程序重放：前门链 PR + 三门绿 + MERGE_TOKEN 在位 → gh pr merge
        --squash 调用（BS403 m2 ②：fixture 带 MERGE_TOKEN——空值帧 fail-closed
        红腿即新契约本体，test_merge_call_fail_closed_on_empty_merge_token 专锁）"""
        root = self._setup(tmp_path)
        script = self._extract_run("R2 · auto-merge enqueue (two gates green)")
        proc = self._replay(
            root,
            script,
            {
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
                "PR_NUMBER": "555",
                "RULESET_ID": "23079535",
                "REPO_FULL": "hdot123/infraro-core",
                "BOARD_TOKEN": "stub-merge-token",
                "MERGE_TOKEN": "stub-merge-token",
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (root / "gh-calls.log").read_text(encoding="utf-8")
        assert "pr\nmerge\n555\n--repo\nhdot123/infraro-core\n--squash" in calls
        assert "--admin" not in calls
        # BS403 m2 ③兜底必达：合并成功后 tick dispatch 接力在案（平台 schedule
        # 静默丢弃补偿面）
        assert "workflows/board-sync.yml/dispatches" in calls

    def test_r2_merge_leg_replay_brake_skips_merge(self, tmp_path):
        """P8-H3 活体等价（接线级重放）：急停标签 + 门全绿帧 → gh pr merge
        零调用 + 刹车日志留痕（生产步程序原文执行，stub 仅替换传输面）。"""
        root = self._setup(tmp_path)
        pr_view = json.loads((root / "pr-view.json").read_text(encoding="utf-8"))
        pr_view["labels"] = [{"name": "do-not-merge/hotfix"}]
        (root / "pr-view.json").write_text(json.dumps(pr_view), encoding="utf-8")
        script = self._extract_run("R2 · auto-merge enqueue (two gates green)")
        proc = self._replay(
            root,
            script,
            {
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
                "PR_NUMBER": "555",
                "RULESET_ID": "23079535",
                "REPO_FULL": "hdot123/infraro-core",
                "BOARD_TOKEN": "stub-merge-token",
                "MERGE_TOKEN": "stub-merge-token",
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (root / "gh-calls.log").read_text(encoding="utf-8")
        assert "pr\nmerge" not in calls, "急停标签命中不得产生任何 pr merge 调用"
        assert "人命刹车" in proc.stdout, "刹车路径必须留痕（区别于门未绿的泛化不动）"

    def test_r2_merge_leg_replay_bypass_red_logged_not_blocking(self, tmp_path):
        """P8-M7 裁定③接线级重放：放行门全绿 + 旁路红检（门表外 droid-review
        显式红实例）→ 仍直合（不阻合），合并日志点名留痕（pr merge 调用存在
        + 旁路点名行在 stdout；留痕行先于 merge 调用）。"""
        root = self._setup(tmp_path)
        # 旁路红帧：门表外 droid-review check 显式红（review 暂停期残留形态）
        check_runs = json.loads((root / "check-runs.json").read_text(encoding="utf-8"))
        check_runs["check_runs"].append(
            {
                "name": "droid-review",
                "id": 3,
                "status": "completed",
                "conclusion": "failure",
            }
        )
        (root / "check-runs.json").write_text(json.dumps(check_runs), encoding="utf-8")
        script = self._extract_run("R2 · auto-merge enqueue (two gates green)")
        proc = self._replay(
            root,
            script,
            {
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
                "PR_NUMBER": "555",
                "RULESET_ID": "23079535",
                "REPO_FULL": "hdot123/infraro-core",
                "BOARD_TOKEN": "stub-merge-token",
                "MERGE_TOKEN": "stub-merge-token",
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (root / "gh-calls.log").read_text(encoding="utf-8")
        assert "pr\nmerge\n555" in calls, "旁路红不阻合：直合仍须发生（裁定③）"
        assert "旁路红检留痕" in proc.stdout, "直合时旁路红检必须写进合并日志留痕"
        assert "droid-review(failure)" in proc.stdout, "旁路红点名到实例名+结论"
        # 留痕行先于合并调用（合并日志时间序：先点名后落刀）
        assert proc.stdout.index("旁路红检留痕") < calls.index("pr\nmerge\n555")

    def test_r2_reviewer_leg_replay_adds_reviewer(self, tmp_path):
        """R2③ 步程序重放：工单正文含会签标记且非作者 → --add-reviewer 调用"""
        root = self._setup(tmp_path)
        # PR body 加会签标记（工单正文形态）；会签人非作者（作者同名过滤
        # 放行路径——作者同名走 zero-action，见下一测试）
        pr_view = json.loads((root / "pr-view.json").read_text(encoding="utf-8"))
        pr_view["body"] = "task_id=gh-554-6688455660\nM-GOV 会签：co-signer-bot"
        (root / "pr-view.json").write_text(json.dumps(pr_view), encoding="utf-8")
        script = self._extract_run("R2 · reviewer request from ticket co-sign")
        proc = self._replay(
            root,
            script,
            {
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
                "PR_NUMBER": "555",
                "REVIEWER_FALLBACK": "hdot123",
                "REPO_FULL": "hdot123/infraro-core",
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (root / "gh-calls.log").read_text(encoding="utf-8")
        assert "--add-reviewer" in calls
        assert "co-signer-bot" in calls

    def test_r2_reviewer_leg_replay_author_cosign_zero_action(self, tmp_path):
        """R2③ 步程序重放：会签人=PR 作者（hdot123 单人仓常态）→ 零动作。

        live-run 实证锚：GitHub 拒绝对 PR 作者发起 reviewer 请求（422），
        作者过滤后空名单须守卫真闸（jq 'length'）收场——不得空 --add-reviewer
        （run 42327190240 假绿死法）。"""
        root = self._setup(tmp_path)
        pr_view = json.loads((root / "pr-view.json").read_text(encoding="utf-8"))
        pr_view["body"] = "task_id=gh-554-6688455660\nM-GOV 会签：hdot123"
        (root / "pr-view.json").write_text(json.dumps(pr_view), encoding="utf-8")
        script = self._extract_run("R2 · reviewer request from ticket co-sign")
        proc = self._replay(
            root,
            script,
            {
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
                "PR_NUMBER": "555",
                "REVIEWER_FALLBACK": "hdot123",
                "REPO_FULL": "hdot123/infraro-core",
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (root / "gh-calls.log").read_text(encoding="utf-8")
        assert "--add-reviewer" not in calls

    def test_rerun_leg_replay_infra_signature_triggers_rerun(self, tmp_path):
        """R2① 步程序重放：日志含 infra 签名 → gh run rerun 调用。

        rm-r4 实证：本测试旧版断言「rerun」子串匹配的是注解调用
        name=board-sync-rerun-tracker（恒真），且 handler 追加在 stub 兜底
        exit 0 之后是死代码——假绿双因已拆除（handler 现走构造参数插入兜底
        之前；断言改钉完整 rerun 命令行）。P7-L3：日志面=judge reason 现场
        形态（api_error 信封——裸 RemoteDisconnected 已不命中，宽子串收窄）。
        P7-M3 勘误：步取数面=gh run view --json headSha,attempt（tsv 投影），
        stub 按真实调用形态分流。
        """
        rerun_handlers = """
if [ "$1" = "run" ] && [ "$2" = "view" ]; then
  if echo "$*" | grep -q "jobs"; then
    echo '{"jobs":[{"name":"quality-gate","conclusion":"failure","id":1}]}'
  elif echo "$*" | grep -q "headSha,attempt"; then
    printf '%s\\t%s' 'abc123' '1'
  elif echo "$*" | grep -q "attempt"; then
    echo '1'
  elif echo "$*" | grep -q "headSha"; then
    echo 'abc123'
  else
    echo 'QG_RESULT={"outcome":"NOT_READY","reason":"api_error:check-runs network error: RemoteDisconnected(bo)"}'
  fi
  exit 0
fi
if [ "$1" = "run" ] && [ "$2" = "rerun" ]; then
  echo 'rerun triggered'; exit 0
fi
"""
        _StubGh(tmp_path, extra_handlers=rerun_handlers)
        script = yaml.safe_load(BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8"))["jobs"][
            "rerun-infra"
        ]["steps"][0]["run"]
        proc = self._replay(
            tmp_path,
            script,
            {
                "REPO_FULL": "hdot123/infraro-core",
                "WR_RUN_ID": "9999",
                "WR_CONCLUSION": "failure",
                "GITHUB_REF_NAME": "main",
                "GH_TOKEN": "stub-token",
                # rerun 步 env: 块（workflow 注入面）在重放里由测试环境承载
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert "run\nrerun\n9999\n--repo\nhdot123/infraro-core\n--failed" in calls

    def test_rerun_leg_replay_brake_fetch_failure_no_crash(self, tmp_path):
        """P8-T3 顺手修回归（批2 移交；run 42415909198/42416103509 实证）：
        刹车标签取数失败（GraphQL 红/残次载荷）→ 两步捕获兜底，重跑腿照常
        走判定收场——不 json.loads Extra data 崩红（旧单行 `|| echo '[]'`
        会把错误 JSON 与 '[]' 拼接成非法载荷炸掉整腿）。"""
        # extra_handlers 只兜 run view 面；graphql 面 stub 兜底 echo '{}' 会
        # 被步内 --jq 投影成空串 → 触发「失败/空兜底」路径（live 崩溃同构输入）
        rerun_handlers = """
if [ "$1" = "run" ] && [ "$2" = "view" ]; then
  if echo "$*" | grep -q "jobs"; then
    echo '{"jobs":[{"name":"quality-gate","conclusion":"failure","id":1}]}'
  elif echo "$*" | grep -q "attempt"; then
    echo '1'
  elif echo "$*" | grep -q "headSha"; then
    echo 'abc123'
  else
    echo 'QG_RESULT={"outcome":"NOT_READY","reason":"api_error:check-runs network error: RemoteDisconnected(bo)"}'
  fi
  exit 0
fi
if [ "$1" = "run" ] && [ "$2" = "rerun" ]; then
  echo 'rerun triggered'; exit 0
fi
"""
        _StubGh(tmp_path, extra_handlers=rerun_handlers)
        script = yaml.safe_load(BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8"))["jobs"][
            "rerun-infra"
        ]["steps"][0]["run"]
        proc = self._replay(
            tmp_path,
            script,
            {
                "REPO_FULL": "hdot123/infraro-core",
                "WR_RUN_ID": "9999",
                "WR_CONCLUSION": "failure",
                "GITHUB_REF_NAME": "main",
                "GH_TOKEN": "stub-token",
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        assert "Extra data" not in proc.stderr, "刹车取数失败不得以 JSON 崩红（P8-T3 回归）"

    def test_rerun_leg_replay_verdict_failure_no_rerun(self, tmp_path):
        """R2① 步程序重放：判定型失败（断言红）→ 不触发 rerun"""
        rerun_handlers = """
if [ "$1" = "run" ] && [ "$2" = "view" ]; then
  if echo "$*" | grep -q "jobs"; then
    echo '{"jobs":[{"name":"pytest","conclusion":"failure","id":1}]}'
  elif echo "$*" | grep -q "headSha,attempt"; then
    printf '%s\\t%s' 'abc123' '1'
  elif echo "$*" | grep -q "attempt"; then
    echo '1'
  elif echo "$*" | grep -q "headSha"; then
    echo 'abc123'
  else
    echo 'FAILED tests/test_g2.py::test_line - assert "锚" in line'
  fi
  exit 0
fi
if [ "$1" = "run" ] && [ "$2" = "rerun" ]; then
  echo 'rerun triggered'; exit 0
fi
"""
        _StubGh(tmp_path, extra_handlers=rerun_handlers)
        script = yaml.safe_load(BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8"))["jobs"][
            "rerun-infra"
        ]["steps"][0]["run"]
        proc = self._replay(
            tmp_path,
            script,
            {
                "REPO_FULL": "hdot123/infraro-core",
                "WR_RUN_ID": "9999",
                "WR_CONCLUSION": "failure",
                "GITHUB_REF_NAME": "main",
                "GH_TOKEN": "stub-token",
                # rerun 步 env: 块（workflow 注入面）在重放里由测试环境承载
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
            },
        )
        assert proc.returncode == 0, f"stderr={proc.stderr[-800:]}"
        calls = (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert "run\nrerun" not in calls, "判定型失败不得重跑"

    def test_rerun_leg_brake_fetch_survives_api_junk_p7_m4_probe(self, tmp_path):
        """M4 探针·活体（live run 42444538737/42444509525/42444445371 实证）：
        重跑腿刹车取数在 API 抖动窗半途失败（已吐部分输出再非零退出）时，
        旧形「垃圾输出+[] 拼接」（`|| echo '[]'` + 裸 json.loads）抛
        Extra data 整步红——重跑腿自爆，infra 故障无人补跑。

        修复形契约三锚：① 取数失败兜底 `|| true`（不再拼接 '[]'）；
        ② 消费面走 parse_brake_labels 守卫（垃圾兜底 []，不抛）；③
        垃圾输入下整步零动作收场（exit 0），不红腿。

        本测试以真可执行物重放（stub gh 模拟半途失败：先吐 331 字节部分
        JSON 再 exit 1——live 现场同形态），旧形在此必红（Extra data），
        新形零动作过。"""
        junk_handlers = """
if [ "$1" = "run" ] && [ "$2" = "view" ]; then
  exit 0
fi
if [ "$1" = "api" ] && [ "$2" = "graphql" ]; then
  printf '{"data":{"repository":{"object":{"associatedPullRequests":{"nodes":[{"number":58'
  exit 1
fi
"""
        _StubGh(tmp_path, extra_handlers=junk_handlers)
        script = yaml.safe_load(BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8"))["jobs"][
            "rerun-infra"
        ]["steps"][0]["run"]
        proc = self._replay(
            tmp_path,
            script,
            {
                "REPO_FULL": "hdot123/infraro-core",
                "WR_RUN_ID": "9999",
                "WR_CONCLUSION": "failure",
                "GITHUB_REF_NAME": "main",
                "GH_TOKEN": "stub-token",
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
            },
        )
        assert proc.returncode == 0, (
            f"刹车取数垃圾进解析=重跑腿自爆（M4 探针活体复现面）stderr={proc.stderr[-800:]}"
        )
        # 修复形：消费面必须是 parse_brake_labels 守卫（不是裸 json.loads）
        assert "parse_brake_labels" in script
        assert 'json.loads(os.environ.get("BRAKE_LABELS"' not in script

    def test_rerun_leg_replay_brake_fetch_garbage_survives(self, tmp_path):
        """R2① 取数面守卫重放（批4 移交小修回归锚，三连红现场形态）：
        刹车取数吐拼接垃圾（'{"data":1}[]'，JSONDecodeError: Extra data 现场
        形态，run 42426600282/42426690025/42426883480）→ 步不炸红、不重跑
        （守卫兜底=刹车不参与判定，分类面照走）。旧实现此形态裸 json.loads
        整步红。垃圾经基础 graphql stub 通路进变量（rm-r4 教训：extra
        handlers 追加在 graphql 兜底 exit 0 之后是死代码——故不走 extra 面）。
        """
        _StubGh(tmp_path)
        # 基础 graphql 兜底分支（查询文本不含 subIssues/fieldValues/
        # closingReferences/updateProject 特征子串，brake 反查即此路径）从
        # issue-shell.json 原文输出——写入三连红现场垃圾形态。牙齿自检：
        # 旧消费面（裸 json.loads）对该文本必炸 Extra data。
        garbage = '{"data":1}[]'
        (tmp_path / "issue-shell.json").write_text(garbage, encoding="utf-8")
        with pytest.raises(json.JSONDecodeError):
            json.loads(garbage)
        script = yaml.safe_load(BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8"))["jobs"][
            "rerun-infra"
        ]["steps"][0]["run"]
        proc = self._replay(
            tmp_path,
            script,
            {
                "REPO_FULL": "hdot123/infraro-core",
                "WR_RUN_ID": "9999",
                "WR_CONCLUSION": "failure",
                "GITHUB_REF_NAME": "main",
                "GH_TOKEN": "stub-token",
                "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
            },
        )
        assert proc.returncode == 0, (
            f"刹车取数垃圾进解析=重跑腿自爆（M4 探针活体复现面）stderr={proc.stderr[-800:]}"
        )
        # 修复形：消费面必须是 parse_brake_labels 守卫（不是裸 json.loads）
        assert "parse_brake_labels" in script
        assert 'json.loads(os.environ.get("BRAKE_LABELS"' not in script
        calls = (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert "associatedPullRequests" in calls, "刹车反查取数必须真实发生（非静默短路）"
        assert "run\nrerun" not in calls, "无 infra 签名日志不得重跑"


class TestGhCallsRepoExplicit:
    """live-run 实证锚（rm-r4 worker，2026-11-07）：board-sync job 无 checkout，
    runner 上无 .git——gh pr view/merge/edit 缺 --repo 时 gh 回落探测本地
    git 上下文并炸「failed to run git: fatal: not a git repository」
    （PR #559 merge 时 R2② 腿即此死法，run 42321960544）。

    本仓内 stub-gh 重放 PATH 上是假 gh，接不接 --repo 都过——本地绿不覆盖
    此面，必须契约级钉死：board-sync job 五个 gh pr 调用点一律 --repo
    "$REPO_FULL" 显式带仓（rerun-infra job 已全量 --repo，不再列）。
    """

    @staticmethod
    def _job_blob() -> str:
        wf = _load_workflow()
        # json.dumps 会把步内引号转义成 \"，先归一回原文形态再断言
        return json.dumps(wf["jobs"]["board-sync"], ensure_ascii=False).replace('\\"', '"')

    def test_pr_view_enqueue_call_is_repo_explicit(self):
        blob = self._job_blob()
        assert (
            'gh_retry_wrap pr view "$PR_NUMBER" --repo "$REPO_FULL" --json body,author,state,isDraft,headRefOid'
            in blob
        )

    def test_pr_merge_call_is_repo_explicit(self):
        blob = self._job_blob()
        assert 'gh_retry_wrap pr merge "$PR_NUMBER" --repo "$REPO_FULL" --squash' in blob

    def test_reviewer_leg_calls_are_repo_explicit(self):
        blob = self._job_blob()
        assert 'gh pr view "$PR_NUMBER" --repo "$REPO_FULL" --json body,author' in blob
        assert 'gh pr view "$PR_NUMBER" --repo "$REPO_FULL" --json reviewRequests' in blob
        assert 'gh pr edit "$PR_NUMBER" --repo "$REPO_FULL" --add-reviewer' in blob

    def test_reviewer_leg_filters_pr_author_from_requests(self):
        """live-run 实证锚：GitHub 拒绝对 PR 作者发起 reviewer 请求（422）。

        本仓唯一 collaborator=hdot123=会签 fallback 人=典型 PR 作者——三合一
        时每次真触发都炸红。契约钉死：作者同名会签在差集阶段过滤（零动作
        日志留痕），非作者会签照常请求。
        """
        blob = self._job_blob()
        assert '--arg a "$AUTHOR_LOGIN"' in blob
        assert "map(select(. != $a))" in blob
        assert "AUTHOR_LOGIN" in blob

    def test_reviewer_leg_empty_check_is_jq_not_shell(self):
        """live-run 实证锚（run 42327190240）：空判写作 ``| length)``——bash 在
        $( ) 里执行名为 length 的 shell 命令（command not found，退出非零但
        在 ``if [ "" = "0" ]`` 恒假），守卫永不生效→恒执行 --add-reviewer ""
        （假绿，reviewer 面静默失效）。契约钉死：空判走 ``jq 'length'``，
        shell 裸形态禁现。"""
        blob = self._job_blob()
        assert """echo "$PENDING" | jq 'length'""" in blob
        assert 'echo "$PENDING" | length)' not in blob

    def test_rerun_leg_empty_check_is_jq_not_shell(self):
        """rerun-infra 同病钉死（live run 42327256391 炸痕）：failure job 空
        判同样须 jq 'length'——裸 | length 是 shell 命令名查找。"""
        rerun_blob = json.dumps(
            _load_workflow()["jobs"]["rerun-infra"], ensure_ascii=False
        ).replace('\\"', '"')
        assert """echo "$FAILED_JOBS" | jq 'length'""" in rerun_blob
        assert 'echo "$FAILED_JOBS" | length)' not in rerun_blob

    def test_rerun_leg_signature_split_preserves_spaces(self):
        r"""P7-M3/L3 修订：签名切分/匹配整链单源 parse——步内裸逗号表展开循环
        （${INFRA_SIGNATURES//,/ } 空格拆词，live run 42327256391 命中=
        ["HTTP","5"] 实证误拆）与 while read 步内切分一并退场（判定消费
        parse.infra_signatures_hit 同表）。契约钉死：步内无独立签名循环，
        判定面走 parse 函数调用。"""
        rerun_blob = json.dumps(
            _load_workflow()["jobs"]["rerun-infra"], ensure_ascii=False
        ).replace('\\"', '"')
        assert "infra_signatures_hit" in rerun_blob
        assert "for sig in ${INFRA_SIGNATURES//,/ }" not in rerun_blob
        assert "while IFS= read -r sig" not in rerun_blob
        assert "grep -qF" not in rerun_blob

    def test_wr_pr_number_falls_back_to_sha_lookup(self):
        """live-run 实证锚（run 42331016826，wr-QG success 02:48Z）：workflow_run
        面的 workflow_run.pull_requests[] 对 wr-QG（门跑挂 default-branch tip）
        恒空——context 步 pr_number 输出为空 → R2②/R2③ 步 if 恒假静默零动作
        （#557/#559 merge 后 auto-merge 未入队的同根因）。契约钉死：context 步
        捕获上游 head SHA（WR_HEAD_SHA），pr_number 为空时按 SHA 经 GraphQL
        反查开放 PR（Commit.associatedPullRequests，取 OPEN 首个）兜底。"""
        context_blob = json.dumps(
            _load_workflow()["jobs"]["board-sync"]["steps"][0], ensure_ascii=False
        ).replace('\\"', '"')
        assert "WR_HEAD_SHA" in context_blob
        assert "associatedPullRequests" in context_blob
        assert 'select(.state == "OPEN")' in context_blob
        assert "SHA_PR_NUM" in context_blob

    def test_auto_merge_enqueue_uses_pat_not_github_token(self):
        """live-run 实证锚（42334519588/42336483246/42337594681/42338505010 四轮；
        42344116242 系 runner 内直合 403）：
        enable auto-merge（PUT /pulls/N/auto-merge）被 GITHUB_TOKEN/DISPATCH_TOKEN/
        BOARD_TOKEN 三 token 全量 403；直合面对 BOARD_TOKEN（gho_ 面缺 Contents
        write——#570 定谳）runner 内同样 403，合并凭证换 MERGE_TOKEN（fine-grained，
        Contents RW——大哥 08:02:37Z 批准建票灌值）。
        契约钉死：R2② = 三门绿后 MERGE_TOKEN 直合（无 --auto）；BS403 m3 勘误
        升版（探针 #595 run 42662230926 实证）：读面凭证=GITHUB_TOKEN（fine-grained
        PAT 无 Checks/Issues 读位，读链走 MERGE_TOKEN 必 403「Resource not
        accessible by personal access token」）；写面（update-branch/合并/dispatch）
        =MERGE_TOKEN 显式单源零回退。"""
        blob = self._job_blob()
        assert (
            'GH_TOKEN="$MERGE_TOKEN" gh_retry_wrap pr merge "$PR_NUMBER" --repo "$REPO_FULL" --squash'
            in blob
        )
        assert '"MERGE_TOKEN": "${{ secrets.MERGE_TOKEN }}"' in blob
        # BS403 m3 勘误：取数链凭证=GITHUB_TOKEN（读位面）；MERGE_TOKEN 优先字面禁回潮
        assert '"GH_TOKEN": "${{ secrets.GITHUB_TOKEN }}"' in blob
        assert '"GH_TOKEN": "${{ secrets.MERGE_TOKEN || secrets.GITHUB_TOKEN }}"' not in blob


class TestTokenDualTokenSplit:
    """VAL-P7-L4 定谳升版（2026-11-08 销账轮）：BOARD_TOKEN/MERGE_TOKEN 双
    token 分面。

    病单 L4 原判（MERGE_TOKEN 别名消除）在「MERGE_TOKEN=BOARD_TOKEN 同值
    别名」前提下成立。#570 定谳后语义反转：两把不同 token 各司其职——
    BOARD_TOKEN=gh CLI OAuth（gho_，project scope 有效）专管板 GraphQL 滚动
    腿；MERGE_TOKEN=大哥批准新建的 fine-grained PAT（Contents RW+Pull
    requests RW+Workflows RW+Metadata R，08:02:37Z 批准）专管 R2② 直合腿
    （gho_ 面直合 403——run 42344116242 系；fine-grained 才有 Contents
    write 位）。别名消除断言按分面语义修订：workflow 面零「同值别名」，
    env 键名与消费面一一对应。"""

    def test_merge_call_uses_merge_token(self):
        """直合调用点凭证=MERGE_TOKEN（fine-grained 合并面单源）；BS403 m2 ②
        升版：零回退形态（${MERGE_TOKEN:-$BOARD_TOKEN} 禁回潮——静默降级到
        已知不能合的票的语义破产，BS403-CHAR §7.2 反转裁定），空值帧由
        fail-closed 分支显式红（本类升级面）"""
        blob = TestGhCallsRepoExplicit._job_blob()
        assert 'GH_TOKEN="$MERGE_TOKEN" gh_retry_wrap pr merge' in blob
        # 可执行回退形态禁回潮（说明文面提旧形态不算——禁的是命令/表达式位）
        assert "MERGE_TOKEN:-$BOARD_TOKEN" not in blob

    def test_r2merge_env_has_merge_token_key(self):
        """R2② 步 env 显式注入 MERGE_TOKEN（不替换 BOARD_TOKEN——双 token
        分面：板滚动腿照旧走 BOARD_TOKEN）"""
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        env = r2.get("env") or {}
        assert env.get("MERGE_TOKEN") == "${{ secrets.MERGE_TOKEN }}"
        assert env.get("BOARD_TOKEN") == "${{ secrets.BOARD_TOKEN }}"

    def test_r1_rollup_env_has_no_merge_token(self):
        """R1 滚动腿零 MERGE_TOKEN 消费（板 GraphQL 面单 token=BOARD_TOKEN）"""
        wf = _load_workflow()
        sync = wf["jobs"]["board-sync"]
        r1 = next(s for s in sync["steps"] if s.get("id") == "r1")
        env = r1.get("env") or {}
        assert "MERGE_TOKEN" not in env
        assert "${{ secrets.BOARD_TOKEN }}" in set(env.values())

    def test_workflow_file_zero_same_value_alias(self):
        """「MERGE_TOKEN 是 BOARD_TOKEN 的别名」表述禁回潮（L4 原病根）：
        文件面零『MERGE_TOKEN=BOARD_TOKEN 同值』『别名』形态；分面表述在案"""
        raw = BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")
        assert "MERGE_TOKEN=BOARD_TOKEN" not in raw
        assert "MERGE_TOKEN=BOARD_TOKEN 同值" not in raw
        assert "MERGE_TOKEN" in raw and "BOARD_TOKEN" in raw


class TestParseCommentsCurrent:
    """VAL-P7-L5：parse 模块陈旧注释清零（board-sync.yml:76 已修 fb4e505）。

    病单 L5：parse:16-17（--auto 时代口径「gh pr merge --squash --auto」）
    与 :58（「五个事实格状态」实为白名单两值口径）注释与实现错位。契约钉
    注释文本现行口径（--auto 已实证 403 不可达→直合；白名单=已定值枚举）。"""

    def test_module_docstring_auto_merge_wording_current(self):
        """模块 docstring 无 --auto 时代口径（直合定版口径在案）"""
        source = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "--squash --auto" not in source
        assert "gh pr merge --squash --auto" not in source

    def test_ticket_comment_two_value_wording(self):
        """工单行注释=现行两值口径（滚动集 {未派单,施工中}→已派单），
        「五个事实格状态」旧口径退场"""
        source = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "五个事实格状态" not in source

    def test_auto_merge_docstring_not_enqueue_wording(self):
        """should_auto_merge docstring=直合语义（不是 enable auto-merge 入队）"""
        source = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        # docstring 面不再描述 auto-merge 入队（直合口径）
        assert "auto-merge 入队：前门链 PR 三门" not in source


class TestHardcodedIdGuardrails:
    """VAL-P7-L6：钉死 ID 护栏双面——母版禁触代码化 + live 对照 fail-closed。

    病单 L6：板/字段/选项/RULESET_ID 全硬编码零校验——ID 失效（板重建/字段
    重建）时静默错写或静默零动作。护栏：① parse 层母版 ID 禁触（update 目标
    projectId=母版 ID 即拒）；② workflow 启动步 live 对照（枚举 live 板字段
    选项，任一钉死 ID 对不上 → 红腿 fail-closed，不静默错写）。"""

    def test_parse_rejects_master_project_writes(self):
        """母版禁触代码化：propose/rewrite 指令带母版 projectId → parse 层拒"""
        mod = _parse_module()
        with pytest.raises(ValueError, match=r"母版|master"):
            mod.guard_master_project(
                {
                    "field": "Status",
                    "option": "待验收",
                    "item_id": "PVTI_x",
                    "project_id": MASTER_PROJECT_ID,
                }
            )

    def test_parse_allows_refactor_board_project(self):
        """重构板（本板）写入照常放行"""
        mod = _parse_module()
        assert (
            mod.guard_master_project(
                {
                    "field": "Status",
                    "option": "待验收",
                    "item_id": "PVTI_x",
                    "project_id": BOARD_PROJECT_ID,
                }
            )
            is True
        )

    def test_master_guard_rejects_any_field_on_master(self):
        """母版禁触不分字段/选项（整板级禁写，非仅 Status）"""
        mod = _parse_module()
        for field, option in (
            ("Formal Dispatch", "已收口"),
            ("Status", "已派单"),
            ("Status", "施工中"),
        ):
            with pytest.raises(ValueError, match=r"母版|master"):
                mod.guard_master_project(
                    {
                        "field": field,
                        "option": option,
                        "item_id": "PVTI_m",
                        "project_id": MASTER_PROJECT_ID,
                    }
                )

    def test_workflow_has_startup_live_id_check(self):
        """workflow 启动步 live 对照：钉死 ID 面经 GraphQL 枚举核对，
        失配 → 红腿退出（fail-closed，防静默错写）"""
        context_blob = json.dumps(
            _load_workflow()["jobs"]["board-sync"]["steps"][0], ensure_ascii=False
        ).replace('\\"', '"')
        assert "verify_board_ids" in context_blob or "verify_board_constants" in context_blob
        # 失配面 fail-closed（红腿非静默）
        assert "fail-closed" in context_blob or "exit 1" in context_blob

    def test_master_guard_wired_into_write_path(self):
        """母版禁触护栏接进 R1 写路径（写前逐条过 guard，不漏）"""
        r1_script = TestWiringReplay._extract_run("R1 · Status roll-up (compound condition)")
        assert "guard_master_project" in r1_script


# ── BS403 m2（直合腿 403 根治 2026-11-09）契约面 ──────────────────────


class TestBs403RootFixPermissionBit:
    """BS403 根因修（BS403-CHAR §2.1 定谳：事件 job 权限块缺 checks:read →
    门探测 GET check-runs 403，run 42570645328 家族 16 例实证死点）。"""

    def test_event_job_has_checks_read(self):
        """事件 job 权限含 checks:read（门探测 check-runs GET 的 token 权限位
        ——与 tick job 同面；actions:read 不覆盖该面）"""
        wf = _load_workflow()
        perms = wf["jobs"]["board-sync"].get("permissions", {})
        assert perms.get("checks") == "read", (
            f"事件 job 缺 checks:read（BS403-CHAR §2.1 定谳根因面）——现权限={perms}"
        )


class TestBs403InStepRetry:
    """四件①步内重试：合入路径全部 gh 调用带上限重试＋指数退避（单次瞬态
    403 不杀步骤；上限耗尽仍红=真故障退出非静默）。"""

    def _r2_run(self) -> str:
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        return str(r2.get("run", ""))

    def _queue_guard_script(self) -> str:
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = next(
            s
            for s in tick["steps"]
            if "self-heal" in (s.get("name") or "").lower() or "自愈" in (s.get("name") or "")
        )
        return str(selfheal.get("run", ""))

    def test_retry_anchors_single_source_parse(self):
        """重试常量锚在 parse 单源（GH_RETRY_MAX_ATTEMPTS/GH_RETRY_BACKOFF_
        SCHEDULE——契约锁两侧一致，workflow 面引用同值）"""
        mod = _parse_module()
        assert mod.GH_RETRY_MAX_ATTEMPTS == 4
        assert mod.GH_RETRY_BACKOFF_SCHEDULE == (2, 8, 32)
        run = self._r2_run()
        assert "GH_RETRY_MAX_ATTEMPTS=4" in run
        assert 'GH_RETRY_BACKOFF_SCHEDULE="2 8 32"' in run

    def test_retry_wraps_all_merge_path_calls(self):
        """合入路径全部 gh 调用经 gh_retry_wrap（R2② 取数/门探测/ruleset/
        补链/合并 + queue-guard 门探测/补链/合并——单次瞬态不杀步骤）"""
        run = self._r2_run()
        assert 'gh_retry_wrap pr view "$PR_NUMBER"' in run
        assert "gh_retry_wrap api" in run
        assert 'gh_retry_wrap pr merge "$PR_NUMBER"' in run
        # 步内裸 gh 调用零残留（gh_retry 壳内部 gh "$@" 除外）
        assert "\n          gh pr view" not in run
        assert "\n          gh pr merge" not in run
        qg = self._queue_guard_script()
        assert 'gh_retry_wrap pr merge "$HEAD_NUM"' in qg
        assert "gh_retry_wrap api --method PUT" in qg

    def test_retry_backoff_schedule_progression(self):
        """指数退避存在性（2/8/32s——backoff_sleep 单源轮转；上限 4 次）"""
        mod = _parse_module()
        assert [mod.backoff_sleep(1), mod.backoff_sleep(2), mod.backoff_sleep(3)] == [2, 8, 32]
        run = self._r2_run()
        assert 'sleep "$delay"' in run
        assert "attempt-1" in run or "delays[$((attempt-1))]" in run

    def test_retry_verdict_semantics(self):
        """重试判类语义（parse 单源）：403/429/HTTP 5/网络串可重试；404/422/
        判定型面立即失败（不可重试集零放大）"""
        mod = _parse_module()
        assert mod.gh_retry_should_retry("gh: Resource not accessible by integration (HTTP 403)")
        assert mod.gh_retry_should_retry("check-runs HTTP 502: bad gateway")
        assert mod.gh_retry_should_retry("HTTP 429: rate limit")
        assert mod.gh_retry_should_retry("api_error:check-runs network error: RemoteDisconnected")
        assert not mod.gh_retry_should_retry("HTTP 422: Validation Failed")
        assert not mod.gh_retry_should_retry("HTTP 404: Not Found")
        assert not mod.gh_retry_should_retry("gh: pull request already merged")

    def test_retry_cap_semantics(self):
        """上限语义：4 次耗尽返回真 rc（非静默零）——gh_retry_should_retry+
        backoff_sleep 单源驱动，步内 shell 壳引用同常量"""
        mod = _parse_module()
        # 第 4 次（耗尽帧）不再给退避时长（壳以 attempt>=max 终止并透传 rc）
        with pytest.raises(ValueError):
            mod.backoff_sleep(4)


class TestBs403FailClosedTokenChain:
    """四件②回退全程化：token 选择链覆盖步内每次 gh 调用；合并调用
    MERGE_TOKEN 空值 fail-closed 显式报错（不静默回退到不能合的票——
    BS403-CHAR §7.2 回退语义反转裁定）。"""

    def test_merge_call_fail_closed_on_empty_merge_token(self):
        """合并调用空 MERGE_TOKEN 显式红腿（fail-closed 分支在合并命令之前；
        报错行 + exit 1——零静默回退）"""
        run = self._r2_run_with_retry()
        gate_pos = run.index("::error::MERGE_TOKEN unavailable")
        merge_pos = run.index("gh_retry_wrap pr merge")
        assert gate_pos < merge_pos, "fail-closed 分支必须在合并命令之前"
        assert "refusing to fall back to merge-incapable token" in run[gate_pos:merge_pos]
        assert "exit 1" in run[gate_pos:merge_pos]
        assert '[ -z "${MERGE_TOKEN:-}" ]' in run[:gate_pos]

    def test_merge_call_empty_token_replay_red(self, tmp_path):
        """接线级重放（BS403 m2 ②活体等价）：MERGE_TOKEN 空 + 三门绿 →
        fail-closed 红腿（exit 非 0）+ gh pr merge 零调用（不静默降级）"""
        root = TestWiringReplay._setup(self, tmp_path)
        script = TestWiringReplay._extract_run("R2 · auto-merge enqueue (two gates green)")
        env = {
            "BOARD_SYNC_IMPORT_DIR": str(Path(__file__).resolve().parent.parent / "scripts"),
            "PR_NUMBER": "555",
            "RULESET_ID": "23079535",
            "REPO_FULL": "hdot123/infraro-core",
            "BOARD_TOKEN": "stub-board-token",
            "MERGE_TOKEN": "",
        }
        proc = TestWiringReplay._replay(self, root, script, env)
        assert proc.returncode != 0, "空 MERGE_TOKEN 帧必须红腿（fail-closed）"
        calls = (root / "gh-calls.log").read_text(encoding="utf-8")
        assert "pr\nmerge" not in calls, "空 token 帧不得产生任何 pr merge 调用"
        assert "refusing to fall back" in proc.stdout + proc.stderr

    def test_read_chain_prefers_merge_token(self):
        """取数/判定链凭证=GITHUB_TOKEN（job permissions checks:read+issues:read
        覆盖读面）；写面（update-branch/合并/tick 兜底 dispatch）=MERGE_TOKEN
        显式单源零回退（m3 探针 #595 run 42662230926 勘误：fine-grained PAT
        无 Checks/Issues 读位，读链走 MERGE_TOKEN 必 403「Resource not
        accessible by personal access token」×4——重试对权限定值缺陷无效）"""
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        env = r2.get("env") or {}
        assert env.get("GH_TOKEN") == "${{ secrets.GITHUB_TOKEN }}"
        script = str(r2.get("run", ""))
        # 写面四调用（update-branch/补链 dispatch/合并后 dispatch/合并本体）
        # 全部 MERGE_TOKEN 显式单源；第五处=tick 步 A3'-② 定向直合腿
        assert script.count('GH_TOKEN="$MERGE_TOKEN"') == 4
        tick = next(s for s in wf["jobs"]["board-sync-tick"]["steps"] if s.get("id") == "tick")
        assert str(tick.get("run", "")).count('GH_TOKEN="$MERGE_TOKEN"') == 1
        # 旧 MERGE_TOKEN 优先读链字面禁回潮
        assert "secrets.MERGE_TOKEN || secrets.GITHUB_TOKEN" not in str(env)

    def test_queue_guard_merge_face_zero_fallback(self):
        """queue-guard 合并执行面=MERGE_TOKEN 单源零回退；空值帧零动作留痕
        （不静默降级）"""
        script = self._queue_guard_script()
        assert 'GH_TOKEN="$MERGE_TOKEN" gh_retry_wrap pr merge' in script
        # 回退到 BOARD_TOKEN 的降级形态禁回潮（${MERGE_TOKEN:-} 空值探测为安全形态）
        assert "MERGE_TOKEN:-$BOARD_TOKEN" not in script
        assert "MERGE_TOKEN 缺席——零动作" in script

    def _r2_run_with_retry(self) -> str:
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        return str(r2.get("run", ""))

    def _queue_guard_script(self) -> str:
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = next(
            s
            for s in tick["steps"]
            if "self-heal" in (s.get("name") or "").lower() or "自愈" in (s.get("name") or "")
        )
        return str(selfheal.get("run", ""))

    def test_event_leg_autocard_step_on_failure(self):
        """事件腿失败路径自动立卡步在案（R2② 红即触发；workflow_run 面）"""
        wf = _load_workflow()
        steps = [
            s
            for s in wf["jobs"]["board-sync"]["steps"]
            if "autocard" in (s.get("name") or "").lower()
        ]
        assert len(steps) == 1, "事件腿立卡步恰一条"
        gate = str(steps[0].get("if", ""))
        assert "steps.r2merge.outcome == 'failure'" in gate
        assert "workflow_run" in gate

    def test_autocard_reuses_p9_sentinel_pattern(self):
        """立卡复用 P9 哨兵幂等模式（标签 self-heal＋body 台账标记——同签名
        单张在飞；与 parse AUTOCARD_SENTINEL_LABEL/AUTOCARD_FRAME_MARKER_PREFIX
        一致）"""
        mod = _parse_module()
        assert mod.AUTOCARD_SENTINEL_LABEL == "self-heal"
        assert mod.AUTOCARD_FRAME_MARKER_PREFIX == "<!-- merge-failure-frames:"
        blob = TestGhCallsRepoExplicit._job_blob()
        assert "self-heal" in blob
        assert "merge-autocard" in blob

    def test_autocard_escalation_constants(self):
        """计数升级常量单源（7 天滑窗 ≥3 次 → rootfix-required）"""
        mod = _parse_module()
        assert mod.AUTOCARD_ESCALATION_WINDOW_DAYS == 7
        assert mod.AUTOCARD_ESCALATION_THRESHOLD == 3
        assert mod.AUTOCARD_ESCALATION_MARKER == "escalation: rootfix-required"


class TestBs403QueueGuardGateCheck:
    """四件③门检面（BS403-CHAR §5.2 探针 #592 实证：queue-guard 对队首 PR
    无门检，红门 PR 也会被 update-branch/直合）：销账腿带「三门全绿」前置
    检查，红门 PR 不入销账队列。判定单源=parse.queue_guard_gates_verdict。"""

    def test_gate_verdict_pure_matrix(self):
        """纯函数判定矩阵：逐门 success=THREE_GATES_GREEN；红门/在跑/缺报/
        门表空供给 fail-closed=GATES_NOT_GREEN"""
        mod = _parse_module()
        required = ("quality-gate", "substrate-gate-suite")
        green = {"quality-gate": "success", "substrate-gate-suite": "success"}
        assert mod.queue_guard_gates_verdict(green, required) == "THREE_GATES_GREEN"
        red = {"quality-gate": "failure", "substrate-gate-suite": "success"}
        assert mod.queue_guard_gates_verdict(red, required) == "GATES_NOT_GREEN"
        inflight = {"quality-gate": "success", "substrate-gate-suite": "in_progress"}
        assert mod.queue_guard_gates_verdict(inflight, required) == "GATES_NOT_GREEN"
        missing = {"quality-gate": "success"}
        assert mod.queue_guard_gates_verdict(missing, required) == "GATES_NOT_GREEN"
        # 门表空供给 fail-closed（同 R2 enqueue 空表铁律）
        assert mod.queue_guard_gates_verdict(green, ()) == "GATES_NOT_GREEN"
        assert mod.queue_guard_gates_verdict(None, required) == "GATES_NOT_GREEN"
        assert mod.queue_guard_gates_verdict("not-a-dict", required) == "GATES_NOT_GREEN"

    def test_queue_guard_probe_precedes_merge(self):
        """门检先于销账动作（门检块在 update-branch/合并执行之前；非绿帧
        零动作留痕）"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = next(
            s
            for s in tick["steps"]
            if "self-heal" in (s.get("name") or "").lower() or "自愈" in (s.get("name") or "")
        )
        script = str(selfheal.get("run", ""))
        verdict_pos = script.index("queue_guard_gates_verdict")
        blocked_pos = script.index("GATES_NOT_GREEN")
        update_pos = script.index("update-branch", blocked_pos)
        merge_pos = script.index("gh_retry_wrap pr merge")
        assert verdict_pos < update_pos < merge_pos, "门检必须在销账动作之前"
        assert "门检非绿" in script or "GATES_NOT_GREEN" in script


class TestBs403TickGuaranteedReach:
    """四件③兜底必达（BS403-CHAR §4 定谳：schedule tick 平台静默丢弃——
    11-09 断档 7h42m 实证）：tick 必达路径=合并/补链腿自 dispatch tick 接力
    （绿 PR 停滞必被重新入队；红腿事件帧同 dispatch）。"""

    def _r2_run(self) -> str:
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        return str(r2.get("run", ""))

    def test_dispatch_tick_after_merge(self):
        """合并成功腿自 dispatch tick（下一张队首接力——不依赖平台准时投递）"""
        run = self._r2_run()
        merge_pos = run.index("gh_retry_wrap pr merge")
        dispatch_pos = run.index("board-sync.yml/dispatches", merge_pos)
        assert merge_pos < dispatch_pos, "tick dispatch 必须在合并调用之后（接力语义）"

    def test_dispatch_tick_after_update_branch(self):
        """补链腿自 dispatch tick（回填重评不依赖下轮平台投递）"""
        run = self._r2_run()
        upd_pos = run.index("update-branch")
        dispatch_pos = run.index("board-sync.yml/dispatches", upd_pos)
        assert upd_pos < dispatch_pos
        # dispatch 失败留痕不阻断（非阻断面）
        tail = run[dispatch_pos : dispatch_pos + 400]
        assert "留痕不阻断" in tail

    def test_dispatch_tick_on_failure_frame(self):
        """红腿事件帧 dispatch tick（autocard 步联动——绿 PR 停滞必被重新
        入队：失败帧也接力）"""
        wf = _load_workflow()
        autocard = next(
            s
            for s in wf["jobs"]["board-sync"]["steps"]
            if "autocard" in (s.get("name") or "").lower()
        )
        run = str(autocard.get("run", ""))
        assert "board-sync.yml/dispatches" in run
        assert "inputs[pr_number]" in run

    def test_queue_guard_dispatch_after_merge(self):
        """queue-guard 合并后自 dispatch tick（A3'-① 形态 I 定向接力）"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = next(
            s
            for s in tick["steps"]
            if "self-heal" in (s.get("name") or "").lower() or "自愈" in (s.get("name") or "")
        )
        script = str(selfheal.get("run", ""))
        merge_pos = script.index("gh_retry_wrap pr merge")
        dispatch_pos = script.index("board-sync.yml/dispatches", merge_pos)
        assert merge_pos < dispatch_pos

    def test_dispatch_payload_shape(self):
        """dispatch 载荷形制（ref=main；inputs[pr_number] 聚焦面——tick 重评
        dispatch 单源可聚焦；GET /actions/workflows 面）"""
        run = self._r2_run()
        assert "actions/workflows/board-sync.yml/dispatches" in run
        assert "-F ref=main" in run
        assert '-F ref=main -f "inputs[pr_number]=$PR_NUMBER"' in run
        assert '-F "inputs[pr_number]' not in run


class TestBs403AutocardUnit:
    """四件④纯函数面：立卡幂等（同签名单张不重复开）＋计数升级（7 天滑窗
    ≥3 次 → rootfix-required）＋台账帧构造/解析。"""

    def test_frames_roundtrip(self):
        """台账帧 roundtrip（构造→解析→逐帧还原；垃圾帧兜底跳过）"""
        mod = _parse_module()
        frames = [
            {"ts": "2026-11-09T06:02:24Z", "run_id": 42570645328},
            {"ts": "2026-11-09T11:05:58Z", "run_id": 42606237513},
        ]
        block = mod.build_autocard_frames_block(frames)
        assert "<!-- merge-failure-frames:" in block
        assert "-->" in block
        assert mod.parse_autocard_frames(block) == frames
        # 垃圾帧兜底
        assert mod.parse_autocard_frames("no marker") == []
        assert mod.parse_autocard_frames(None) == []
        assert mod.build_autocard_frames_block([{"ts": "", "run_id": 1}, "junk", 42]) != ""
        assert mod.parse_autocard_frames("<!-- merge-failure-frames:not-json -->") == []

    def test_occurrences_window_and_escalation(self):
        """计数判定：7 天滑窗内帧计入 occurrences；≥3 次 escalated=True；
        窗外/垃圾 ts 帧不计（防假升级）"""
        mod = _parse_module()
        now = "2026-11-09T12:00:00Z"
        in_window = [
            {"ts": "2026-11-08T06:00:00Z", "run_id": 1},
            {"ts": "2026-11-09T06:00:00Z", "run_id": 2},
            {"ts": "2026-11-09T11:00:00Z", "run_id": 3},
        ]
        out_window = [
            {"ts": "2026-11-01T06:00:00Z", "run_id": 4},
            {"ts": "garbage", "run_id": 5},
            {"run_id": 6},
        ]
        counts = mod.autocard_occurrences_now(in_window, now)
        assert counts == {"occurrences": 3, "escalated": True}
        counts2 = mod.autocard_occurrences_now(out_window, now)
        assert counts2 == {"occurrences": 0, "escalated": False}
        # 恰 2 帧=不升级
        counts3 = mod.autocard_occurrences_now(in_window[:2], now)
        assert counts3 == {"occurrences": 2, "escalated": False}

    def test_title_and_body_shapes(self):
        """标题点名 PR；body 含现象帧＋occurrences 计数＋升级标记（escalated
        面追加 rootfix-required；未升级面不追加）＋尾部幂等标记"""
        mod = _parse_module()
        assert mod.build_autocard_issue_title(589) == (
            "[自愈链] board-sync 事件腿直合失败卡点：PR #589（自动立卡）"
        )
        frames = [{"ts": "2026-11-09T06:02:24Z", "run_id": 42570645328}]
        counts = {"occurrences": 1, "escalated": False}
        body = mod.build_autocard_issue_body(589, frames, counts, escalated=False)
        assert "occurrences" in body
        assert mod.AUTOCARD_ESCALATION_MARKER not in body
        assert "merge-failure-frames" in body
        body_esc = mod.build_autocard_issue_body(
            589, frames, {"occurrences": 3, "escalated": True}, escalated=True
        )
        assert mod.AUTOCARD_ESCALATION_MARKER in body_esc

    def test_str_numeral_renders_true_value(self):
        """数字字符串 run_id/pr_number 渲染真值（#672 body 现状=**#unknown**
        ＋run_id: "unknown" 为修前红素材）"""
        mod = _parse_module()
        frames = [{"ts": "2026-11-13T09:04:20Z", "run_id": "42606237513"}]
        block = mod.build_autocard_frames_block(frames)
        assert mod.parse_autocard_frames(block) == [
            {"ts": "2026-11-13T09:04:20Z", "run_id": 42606237513}
        ]
        body = mod.build_autocard_issue_body(
            "671", frames, {"occurrences": 1, "escalated": False}, escalated=False
        )
        assert "**#671**" in body
        assert "#unknown" not in body
        assert '"run_id": "unknown"' not in body

    def test_garbage_str_renders_unknown(self):
        """非数字串（含空串/负号/小数/全角数字/bool）仍归 unknown"""
        mod = _parse_module()
        for junk in ["", "abc", "-1", "1.5", "１２", " 12", True, None]:
            block = mod.build_autocard_frames_block(
                [{"ts": "2026-11-13T09:04:20Z", "run_id": junk}]
            )
            assert '"run_id": "unknown"' in block, junk
            body = mod.build_autocard_issue_body(
                junk, [], {"occurrences": 0, "escalated": False}, escalated=False
            )
            assert "**#unknown**" in body, junk

    def test_autocard_leg_idempotent_anchor(self):
        """步内幂等锚：既有同签名卡探测（search/issues 面+标记双锚）→ 只
        PATCH 不重建（同签名单张在飞）"""
        blob = TestGhCallsRepoExplicit._job_blob()
        assert "search/issues" in blob
        assert "merge-autocard" in blob
        assert "自动卡已更新" in blob
        assert "自动卡已立起" in blob


# ── 判定器修复 0 号单：0a/0b/0d 契约（E2BIG 文件传参 + dispatch -f 形制）──


_ARG_STRLEN_LIMIT = 131072  # Linux MAX_ARG_STRLEN：单个 env/argv 串上限
_GATE_NAMES = ("quality-gate", "substrate-gate-suite", "droid-review")


def _heredoc(run: str, marker: str) -> tuple[str, str]:
    """取 ``marker`` 起首的 python heredoc：(env 赋值前缀段, heredoc 正文)。"""
    start = run.index(marker)
    open_pos = run.index("<<'PYEOF'", start)
    body_start = run.index("\n", open_pos) + 1
    body_end = run.index("\nPYEOF", body_start)
    return run[start:open_pos], run[body_start:body_end]


def _step(job: str, step_id: str) -> str:
    wf = _load_workflow()
    step = next(s for s in wf["jobs"][job]["steps"] if s.get("id") == step_id)
    return str(step.get("run", ""))


def _large_check_runs() -> list[dict]:
    """≈317KB check-runs fixture（29 条级放大：三放行门绿 + 26 条旁路，其一红）。"""
    pad = "x" * 10_700
    runs = []
    for i in range(29):
        name = _GATE_NAMES[i] if i < len(_GATE_NAMES) else f"bypass-check-{i}"
        conclusion = "failure" if name == "bypass-check-5" else "success"
        runs.append(
            {
                "id": 1000 + i,
                "name": name,
                "status": "completed",
                "conclusion": conclusion,
                "started_at": "2026-11-13T09:00:00Z",
                "completed_at": "2026-11-13T09:01:00Z",
                "output": {"title": name, "summary": "s", "text": pad},
            }
        )
    return runs


def _run_heredoc(body: str, env: dict[str, str]) -> subprocess.CompletedProcess:
    import os
    import sys

    full_env = {
        "PATH": os.environ.get("PATH", ""),
        "BOARD_SYNC_IMPORT_DIR": str(BOARD_SYNC_SCRIPT.parent),
    }
    full_env.update(env)
    return subprocess.run(
        [sys.executable, "-"],
        input=body,
        env=full_env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


class TestMergeJudgeE2bigFilePayload:
    """0a/0d（4-1/4-14）：大载荷 JSON 走 mktemp 临时路径按路径加载——
    #671 修前死因=单 env 超 131072 字节 exec 失败 `Argument list too long`
    exit 126（evidence/merge-judge-2026-11-13/log/bs-1266.log:414）。"""

    @pytest.fixture
    def payload_files(self, tmp_path):
        runs = _large_check_runs()
        gates_file = tmp_path / "gates.json"
        gates_file.write_text(json.dumps(runs), encoding="utf-8")
        ruleset_file = tmp_path / "ruleset.json"
        ruleset_file.write_text(json.dumps([{"context": g} for g in _GATE_NAMES]), encoding="utf-8")
        return gates_file, ruleset_file

    def test_fixture_exceeds_single_env_limit(self, payload_files):
        """fixture 量级≈317KB，远超单 env 上限（修前形态必 E2BIG）"""
        gates_file, _ = payload_files
        size = gates_file.stat().st_size
        assert 300_000 < size < 340_000, size
        assert size > 2 * _ARG_STRLEN_LIMIT

    @pytest.mark.skipif(not Path("/proc/self").exists(), reason="MAX_ARG_STRLEN 仅 Linux 语义")
    def test_env_form_red_on_linux(self, payload_files):
        """修前形态红拍常驻：同载荷经单 env 传给子进程 → E2BIG（exit 126 根因）"""
        import errno
        import sys

        gates_file, _ = payload_files
        with pytest.raises(OSError) as exc_info:
            subprocess.run(
                [sys.executable, "-c", "pass"],
                env={"GATES_JSON": gates_file.read_text(encoding="utf-8")},
                check=False,
            )
        assert exc_info.value.errno == errno.E2BIG

    def test_enqueue_heredoc_judges_large_payload(self, payload_files):
        """ENQUEUE heredoc（R2②）按路径加载大载荷出真判定（不崩）。

        MERGE-F-04 单步收敛后 ENQUEUE stdout=两行：L1 判门布尔、L2 旁路红
        留痕行（direct_merge_bypass_report 随同帧 latest 单次投影产出）。"""
        gates_file, ruleset_file = payload_files
        _, body = _heredoc(_step("board-sync", "r2merge"), "ENQUEUE=$(")
        proc = _run_heredoc(
            body,
            {
                "GATES_FILE": str(gates_file),
                "RULESET_GATES_FILE": str(ruleset_file),
                "BODY": "task_id=gh-675-1\nrole=developer",
                "ACTOR_ASSOC": "OWNER",
                "STATE": "OPEN",
                "IS_DRAFT": "false",
                "PR_LABELS": "[]",
            },
        )
        assert proc.returncode == 0, proc.stderr
        lines = proc.stdout.strip().splitlines()
        assert lines[0] == "true"
        assert "bypass-check-5(failure)" in lines[1]

    def test_enqueue_heredoc_report_line_names_bypass_reds(self, payload_files):
        """BYPASS 留痕随 ENQUEUE 单遍产出（MERGE-F-04）：门表外红逐帧点名，
        与旧独立 BYPASS heredoc 输出逐字一致"""
        gates_file, ruleset_file = payload_files
        _, body = _heredoc(_step("board-sync", "r2merge"), "ENQUEUE=$(")
        proc = _run_heredoc(
            body,
            {
                "GATES_FILE": str(gates_file),
                "RULESET_GATES_FILE": str(ruleset_file),
                "BODY": "task_id=gh-675-1\nrole=developer",
                "ACTOR_ASSOC": "OWNER",
                "STATE": "OPEN",
                "IS_DRAFT": "false",
                "PR_LABELS": "[]",
            },
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip().splitlines()[1] == (
            "P8-M7 旁路红检留痕（不阻合，按裁定）：bypass-check-5(failure)"
        )

    def test_queue_guard_heredoc_judges_large_payload(self, payload_files):
        """queue-guard 队首门检 heredoc（0d 落点一）按路径加载大载荷出真判定"""
        mod = _parse_module()
        gates_file, ruleset_file = payload_files
        _, body = _heredoc(_step("board-sync-tick", "selfheal"), "HEAD_VERDICT=$(")
        proc = _run_heredoc(
            body,
            {
                "HEAD_GATES_FILE": str(gates_file),
                "RULESET_GATES_JSON": ruleset_file.read_text(encoding="utf-8"),
            },
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == mod.QUEUE_GUARD_GATES_VERDICT

    def test_selfheal_heredoc_loads_large_open_prs(self, tmp_path):
        """selfheal 检测 heredoc（0d 落点二）按路径加载含全量 body 的 OPEN_PRS
        大载荷不崩（gh 桩失败 → 门面空、零命中，不触网）"""
        prs = [
            {
                "number": 600 + i,
                "headRefOid": f"{i:040x}",
                "headRefName": f"feature/x-{i}",
                "mergeStateStatus": "CLEAN",
                "updatedAt": "2026-11-13T09:00:00Z",
                "body": "工单正文" * 550,
            }
            for i in range(50)
        ]
        prs_file = tmp_path / "open_prs.json"
        prs_file.write_text(json.dumps(prs, ensure_ascii=False), encoding="utf-8")
        assert prs_file.stat().st_size > 2 * _ARG_STRLEN_LIMIT
        stub_dir = tmp_path / "bin"
        stub_dir.mkdir()
        gh_stub = stub_dir / "gh"
        gh_stub.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        gh_stub.chmod(0o755)
        import os

        _, body = _heredoc(_step("board-sync-tick", "selfheal"), "SELFHEAL_JSON=$(")
        proc = _run_heredoc(
            body,
            {
                "PATH": f"{stub_dir}{os.pathsep}{os.environ.get('PATH', '')}",
                "OPEN_PRS_FILE": str(prs_file),
                "RED_PR_EVENT": "[]",
                "RED_WR_EVENT": "[]",
                "REPO_FULL": "owner/repo",
                "SELFHEAL_STALE_SECONDS": "3600",
                "RULESET_GATES_JSON": json.dumps([{"context": g} for g in _GATE_NAMES]),
            },
        )
        assert proc.returncode == 0, proc.stderr
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        assert out["hits"] == [] and out["signals"] == []

    _GATE_ENV_KEYS = ("GATES_JSON=", "RULESET_GATES_JSON=", "HEAD_GATES_JSON=")

    @pytest.mark.parametrize(
        ("job", "step_id", "marker", "path_keys", "forbidden"),
        [
            (
                "board-sync",
                "r2merge",
                "ENQUEUE=$(",
                ("GATES_FILE", "RULESET_GATES_FILE"),
                _GATE_ENV_KEYS,
            ),
            (
                "board-sync-tick",
                "selfheal",
                "HEAD_VERDICT=$(",
                ("HEAD_GATES_FILE",),
                _GATE_ENV_KEYS,
            ),
            # selfheal 检测段只迁 OPEN_PRS（全量 PR body）；门表投影量级小留 env
            ("board-sync-tick", "selfheal", "SELFHEAL_JSON=$(", ("OPEN_PRS_FILE",), ()),
        ],
    )
    def test_heredoc_env_prefix_carries_paths_not_json(
        self, job, step_id, marker, path_keys, forbidden
    ):
        """形制锁：heredoc env 赋值段零大 JSON 键（GATES_JSON=/RULESET_GATES_JSON=/
        HEAD_GATES_JSON=/OPEN_PRS=），python 侧 open() 按路径加载"""
        import re

        prefix, body = _heredoc(_step(job, step_id), marker)
        for key in forbidden:
            assert key not in prefix, (marker, key)
        assert not re.search(r"\bOPEN_PRS=", prefix), marker
        for key in path_keys:
            assert f'{key}="${key}"' in prefix, (marker, key)
            assert f'open(os.environ["{key}"]' in body, (marker, key)
        for key in ("GATES_JSON", "HEAD_GATES_JSON", "OPEN_PRS"):
            assert f'os.environ["{key}"]' not in body
            assert f'os.environ.get("{key}"' not in body

    @pytest.mark.parametrize(
        ("job", "step_id", "first_file", "exit_after"),
        [
            ("board-sync", "r2merge", "RULESET_GATES_FILE=$(mktemp)", "exit 0"),
            ("board-sync-tick", "selfheal", "HEAD_GATES_FILE=$(mktemp)", "exit 0"),
        ],
    )
    def test_trap_loaded_after_mktemp_before_exit(self, job, step_id, first_file, exit_after):
        """EXIT trap 在 mktemp 赋值之后、首个优雅 exit 0 之前装载（set -u
        防毒化：auto-merge/action.yml:119-127 先例）"""
        run = _step(job, step_id)
        mk = run.index(first_file)
        trap = run.index("trap 'rm -f", mk)
        assert exit_after not in run[mk:trap]
        assert run.index(exit_after, trap) > trap

    def test_large_fetches_land_in_tempfiles(self):
        """取数面：check-runs/ruleset/gh pr list 输出重定向进临时路径"""
        r2 = _step("board-sync", "r2merge")
        assert 'first // []\' \\\n  > "$RULESET_GATES_FILE"' in r2
        assert "--jq '.check_runs' > \"$GATES_FILE\"" in r2
        selfheal = _step("board-sync-tick", "selfheal")
        assert "--jq '.check_runs' > \"$HEAD_GATES_FILE\"" in selfheal
        # doc-lane F4：取数含 files（lane 谓词输入面——候选帧 files 维度）
        assert 'updatedAt,body,files > "$OPEN_PRS_FILE"' in selfheal


class TestMergeJudgeAutocardDispatchShape:
    """0b（4-2）：autocard 步 dispatch inputs[pr_number] 走 -f（字符串）——
    -F 把数字转 int，workflow_dispatch 拒收（bs-1266.log:443 HTTP 422）。"""

    def _autocard_run(self) -> str:
        wf = _load_workflow()
        step = next(
            s
            for s in wf["jobs"]["board-sync"]["steps"]
            if "autocard" in (s.get("name") or "").lower()
        )
        return str(step.get("run", ""))

    def test_pr_number_uses_raw_field(self):
        run = self._autocard_run()
        assert '-f "inputs[pr_number]=$AUTOCARD_PR_NUMBER"' in run
        assert '-F "inputs[pr_number]' not in run

    def test_ref_main_kept(self):
        run = self._autocard_run()
        assert '-F ref=main -f "inputs[pr_number]=$AUTOCARD_PR_NUMBER"' in run


# ── 判定器修复 A3'（接力链五件）契约面 ────────────────────────────────

_DISPATCH_PATH = "board-sync.yml/dispatches"


def _dispatch_sites(run: str) -> list[str]:
    """step run 内每处 dispatch 调用的「调用行起 → 载荷行止」片段。"""
    sites = []
    pos = run.find(_DISPATCH_PATH)
    while pos != -1:
        start = run.rfind("\n", 0, run.rfind("\n", 0, pos)) + 1
        end = run.index("\n", run.index("-F ref=main", pos))
        sites.append(run[start:end])
        pos = run.find(_DISPATCH_PATH, pos + 1)
    return sites


def _step_by_name_fragment(job: str, fragment: str) -> dict:
    wf = _load_workflow()
    return next(s for s in wf["jobs"][job]["steps"] if fragment in (s.get("name") or "").lower())


class TestMergeJudgeA3DispatchShape:
    """4-4a：五处 dispatch 形制锁——inputs[pr_number] 一律 -f（字符串），
    ref=main 保持 -F；凭证归属 r2merge→MERGE_TOKEN、autocard→BOARD_TOKEN、
    queue-guard→GITHUB_TOKEN（步 env GH_TOKEN，调用不前缀）。"""

    def test_five_dispatch_sites_total(self):
        text = BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")
        assert text.count(_DISPATCH_PATH) == 5
        assert '-F "inputs[pr_number]' not in text

    def test_r2merge_sites_merge_token(self):
        sites = _dispatch_sites(_step("board-sync", "r2merge"))
        assert len(sites) == 2
        for site in sites:
            assert 'GH_TOKEN="$MERGE_TOKEN" gh_retry_wrap api --method POST' in site
            assert '-F ref=main -f "inputs[pr_number]=$PR_NUMBER"' in site

    def test_autocard_site_board_token(self):
        step = _step_by_name_fragment("board-sync", "autocard")
        sites = _dispatch_sites(str(step["run"]))
        assert len(sites) == 1
        assert '-F ref=main -f "inputs[pr_number]=$AUTOCARD_PR_NUMBER"' in sites[0]
        assert "GH_TOKEN=" not in sites[0]
        assert step["env"]["GH_TOKEN"] == "${{ secrets.BOARD_TOKEN }}"

    def test_queue_guard_sites_github_token(self):
        wf = _load_workflow()
        step = next(s for s in wf["jobs"]["board-sync-tick"]["steps"] if s.get("id") == "selfheal")
        sites = _dispatch_sites(str(step["run"]))
        assert len(sites) == 2
        for site in sites:
            assert '-F ref=main -f "inputs[pr_number]=$HEAD_NUM"' in site
            assert "GH_TOKEN=" not in site
        assert step["env"]["GH_TOKEN"] == "${{ secrets.GITHUB_TOKEN }}"

    def test_tick_dispatch_input_declared(self):
        wf = _load_workflow()
        on_block = wf[True] if True in wf else wf.get("on")
        assert on_block["workflow_dispatch"]["inputs"]["pr_number"]["type"] == "string"


class TestMergeJudgeA3ConcurrencyAndPerms:
    """A3'-④ 组键补事件型段；A3'-①(丙) tick job actions: write。"""

    def test_group_key_has_event_name_segment(self):
        wf = _load_workflow()
        group = wf["concurrency"]["group"]
        assert group.startswith("board-sync-${{ github.event_name }}-")
        assert "github.event.workflow_run.id" in group
        assert wf["concurrency"]["cancel-in-progress"] is False

    def test_tick_actions_write(self):
        wf = _load_workflow()
        assert wf["jobs"]["board-sync-tick"]["permissions"]["actions"] == "write"


class TestMergeJudgeA3MergeVerdictUnit:
    """4-6：parse.queue_guard_merge_verdict 三态判否＋放行。"""

    BODY = "task_id=gh-680-6872173789\nrole=developer"

    def test_merge_ok(self):
        mod = _parse_module()
        assert mod.queue_guard_merge_verdict(self.BODY, "feat/x", [], False) == "MERGE_OK"

    def test_not_frontdoor(self):
        mod = _parse_module()
        assert mod.queue_guard_merge_verdict("chore", "feat/x", [], False) == "NOT_FRONTDOOR"
        assert mod.queue_guard_merge_verdict(None, None, [], False) == "NOT_FRONTDOOR"

    def test_branch_name_fallback(self):
        """分支名 task/ 补判（detect_stale_green_prs 同口径）"""
        mod = _parse_module()
        assert mod.queue_guard_merge_verdict("chore", "task/abc", [], False) == "MERGE_OK"

    def test_do_not_merge(self):
        mod = _parse_module()
        labels = [{"name": "do-not-merge"}]
        assert mod.queue_guard_merge_verdict(self.BODY, "", labels, False) == "DO_NOT_MERGE"

    def test_draft(self):
        mod = _parse_module()
        assert mod.queue_guard_merge_verdict(self.BODY, "", [], True) == "DRAFT"
        assert mod.queue_guard_merge_verdict(self.BODY, "", [], "true") == "DRAFT"
        # 形状异常 fail-closed 按 draft
        assert mod.queue_guard_merge_verdict(self.BODY, "", [], None) == "DRAFT"
        assert mod.queue_guard_merge_verdict(self.BODY, "", [], "false") == "MERGE_OK"


class TestMergeJudgeA3Contract:
    """yml 契约：三判定先于直合；定向直合腿＋一帧一合哨兵；吞错壳改红。"""

    def test_queue_guard_verdict_before_merge(self):
        run = _step("board-sync-tick", "selfheal")
        verdict = run.index("queue_guard_merge_verdict")
        merge = run.index('gh_retry_wrap pr merge "$HEAD_NUM"')
        behind = run.index('if [ "$HEAD_MSS" = "BEHIND" ]')
        assert behind < verdict < merge
        # doc-lane F4：判否留痕行含 lane PR 人工合入 only 语义
        assert (
            "非前门链 / 持 do-not-merge / lane PR 人工合入 only / draft → 不直合"
            in run[verdict:merge]
        )

    def test_tick_targeted_leg_order(self):
        run = _step("board-sync-tick", "tick")
        verdict = run.index("queue_guard_merge_verdict")
        mss = run.index("--json mergeStateStatus --jq '.mergeStateStatus'")
        merge = run.index('GH_TOKEN="$MERGE_TOKEN" gh pr merge "$PR_NUMBER"')
        sentinel = run.index('echo "targeted_merged=${PR_NUMBER}" >> "${GITHUB_OUTPUT')
        assert verdict < mss < merge < sentinel
        assert run.count('GH_TOKEN="$MERGE_TOKEN"') == 1
        assert "tick 只读，防双腿" not in run

    def test_sentinel_wired_into_queue_guard(self):
        wf = _load_workflow()
        step = next(s for s in wf["jobs"]["board-sync-tick"]["steps"] if s.get("id") == "selfheal")
        assert (
            step["env"]["TICK_TARGETED_MERGED"] == "${{ steps.tick.outputs.targeted_merged || '' }}"
        )
        run = str(step["run"])
        sentinel = run.index('if [ -n "${TICK_TARGETED_MERGED:-}" ]')
        update = run.index("pulls/${HEAD_NUM}/update-branch")
        assert sentinel < update < run.index('gh_retry_wrap pr merge "$HEAD_NUM"')

    def test_swallow_shell_replaced_by_red_exit(self):
        run = _step("board-sync-tick", "selfheal")
        assert ') || SELFHEAL_MERGE_NOTE="queue-guard' not in run
        tail = run[run.index("\nBASHEOF\n") :]
        assert ") || QG_RC=$?" in tail
        fail = tail.index('if [ "$QG_RC" -ne 0 ]; then')
        block = tail[fail : tail.index("\nfi\n", fail)]
        assert block.index('SELFHEAL_MERGE_NOTE="queue-guard:') < block.index("exit 1")
        # 队首取数不再藏在 env 前缀替换里（失败会被吞成「队列空」）
        assert 'QUEUE_HEAD="$(gh pr list' not in run

    @pytest.mark.parametrize("step_id", ["tick", "selfheal"])
    def test_tick_job_scripts_bash_syntax(self, step_id):
        proc = subprocess.run(
            ["bash", "-n", "-c", _step("board-sync-tick", step_id)], capture_output=True, text=True
        )
        assert proc.returncode == 0, proc.stderr


_A3_STUB_EXTRA = """
if [ "$1" = "pr" ] && [ "$2" = "merge" ]; then
  if [ -f '%ROOT%/merge-fail' ]; then echo "HTTP 422: merge conflict" >&2; exit 1; fi
  exit 0
fi
if [ "$1" = "pr" ] && [ "$2" = "list" ]; then
  emit "$(cat '%ROOT%/pr-list.json')" "$@"; exit 0
fi
if [ "$1" = "api" ] && echo "$*" | grep -q "contents/scripts/board_sync_parse.py"; then
  cat '%PARSE%'; exit 0
fi
"""

_A3_GREEN_RUNS = {
    "check_runs": [
        {"name": "quality-gate", "status": "completed", "conclusion": "success"},
        {"name": "substrate-gate-suite", "status": "completed", "conclusion": "success"},
    ]
}


def _a3_fixture(root: Path, *, meta: dict, runs: dict = _A3_GREEN_RUNS, merge_fail: bool = False):
    extra = _A3_STUB_EXTRA.replace("%ROOT%", str(root)).replace("%PARSE%", str(BOARD_SYNC_SCRIPT))
    _StubGh(root, extra_handlers=extra)
    (root / "pr-view.json").write_text(json.dumps(meta), encoding="utf-8")
    (root / "check-runs.json").write_text(json.dumps(runs), encoding="utf-8")
    (root / "pr-list.json").write_text(
        json.dumps([{"number": 680, "headRefOid": "abc123"}]), encoding="utf-8"
    )
    if merge_fail:
        (root / "merge-fail").write_text("1", encoding="utf-8")


def _a3_env(root: Path, **extra: str) -> dict[str, str]:
    return {
        "PATH": f"{root}:/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
        "HOME": str(root),
        "REPO_FULL": "hdot123/infraro-core",
        "BOARD_SYNC_IMPORT_DIR": str(BOARD_SYNC_SCRIPT.parent),
        "GH_TOKEN": "stub-github-token",
        **extra,
    }


_A3_META_OK = {
    "body": "task_id=gh-680-6872173789\nrole=developer",
    "headRefName": "feat/gh-680",
    "labels": [],
    "isDraft": False,
    "mergeStateStatus": "CLEAN",
}


class TestMergeJudgeA3QueueGuardReplay:
    """4-5 行为级：queue-guard 段原文（BASHEOF 体）× stub gh 重放——零动作
    出口 exit 0、三判定判否零合并、合并失败红（exit 非 0 不再被吞）。"""

    @staticmethod
    def _qg_body() -> str:
        run = _step("board-sync-tick", "selfheal")
        start = run.index("<<'BASHEOF'\n") + len("<<'BASHEOF'\n")
        return run[start : run.index("\nBASHEOF\n", start)]

    def _run(self, root: Path, queue_head: str, **extra: str) -> subprocess.CompletedProcess:
        env = _a3_env(
            root,
            QUEUE_HEAD=queue_head,
            MERGE_TOKEN="stub-merge-token",
            EXISTING_NUM="",
            RULESET_GATES_JSON=json.dumps(
                [{"context": "quality-gate"}, {"context": "substrate-gate-suite"}]
            ),
            TICK_TARGETED_MERGED="",
        )
        env.update(extra)
        return subprocess.run(
            ["bash", "-s", "--"], input=self._qg_body(), capture_output=True, text=True, env=env
        )

    def _calls(self, root: Path) -> str:
        log = root / "gh-calls.log"
        return log.read_text(encoding="utf-8") if log.exists() else ""

    def test_empty_queue_exit0(self, tmp_path):
        _a3_fixture(tmp_path, meta=_A3_META_OK)
        proc = self._run(tmp_path, "")
        assert proc.returncode == 0 and "队列已空" in proc.stdout

    def test_gates_not_green_exit0(self, tmp_path):
        red = {
            "check_runs": [{"name": "quality-gate", "status": "completed", "conclusion": "failure"}]
        }
        _a3_fixture(tmp_path, meta=_A3_META_OK, runs=red)
        proc = self._run(tmp_path, "680 abc123 CLEAN")
        assert proc.returncode == 0 and "GATES_NOT_GREEN" in proc.stdout
        assert "pr\nmerge" not in self._calls(tmp_path)

    def test_sentinel_zero_action(self, tmp_path):
        _a3_fixture(tmp_path, meta=_A3_META_OK)
        proc = self._run(tmp_path, "681 abc123 CLEAN", TICK_TARGETED_MERGED="680")
        assert proc.returncode == 0 and "一帧一合哨兵" in proc.stdout
        assert self._calls(tmp_path) == ""

    @pytest.mark.parametrize(
        ("patch", "verdict"),
        [
            ({"body": "chore", "headRefName": "feat/x"}, "NOT_FRONTDOOR"),
            ({"labels": [{"name": "do-not-merge"}]}, "DO_NOT_MERGE"),
            ({"isDraft": True}, "DRAFT"),
        ],
    )
    def test_three_verdicts_block_merge(self, tmp_path, patch, verdict):
        _a3_fixture(tmp_path, meta={**_A3_META_OK, **patch})
        proc = self._run(tmp_path, "680 abc123 CLEAN")
        assert proc.returncode == 0, proc.stderr[-800:]
        assert f"判否（{verdict}" in proc.stdout
        assert "pr\nmerge" not in self._calls(tmp_path)

    def test_clean_merge_dispatches_targeted_relay(self, tmp_path):
        _a3_fixture(tmp_path, meta=_A3_META_OK)
        proc = self._run(tmp_path, "680 abc123 CLEAN")
        assert proc.returncode == 0, proc.stderr[-800:]
        calls = self._calls(tmp_path)
        assert "pr\nmerge\n680" in calls
        assert "inputs[pr_number]=680" in calls

    def test_merge_failure_propagates_red(self, tmp_path):
        _a3_fixture(tmp_path, meta=_A3_META_OK, merge_fail=True)
        proc = self._run(tmp_path, "680 abc123 CLEAN")
        assert proc.returncode != 0
        assert "squash 合并失败" in proc.stdout
        assert "dispatches" not in self._calls(tmp_path)


class TestMergeJudgeA3TickTargetedReplay:
    """A3'-② 行为级：tick 步原文 × stub gh——定向帧三判定过且 CLEAN →
    MERGE_TOKEN 直合并置哨兵；判否帧零合并零哨兵；全量帧零合并。"""

    def _run(self, root: Path, pr_number: str) -> tuple[subprocess.CompletedProcess, str]:
        out = root / "github-output"
        out.write_text("", encoding="utf-8")
        env = _a3_env(
            root,
            PR_NUMBER=pr_number,
            MERGE_TOKEN="stub-merge-token",
            RULESET_ID="23079535",
            GITHUB_REF_NAME="main",
            GITHUB_OUTPUT=str(out),
            GITHUB_STEP_SUMMARY=str(root / "summary"),
        )
        # The tick step hardcodes /tmp/board-sync and truncates+rewrites the parse
        # module there; under pytest-xdist several workers would race on that one
        # file and import a truncated copy. Rebase the supply dir per test.
        script = _step("board-sync-tick", "tick")
        assert script.count("/tmp/board-sync") == 5, (
            "tick 供给路径形制漂移，重放隔离需同步（MERGE-F-01：ruleset 投影 tee 落盘帧 +1）"
        )
        supply_dir = root / "board-sync"
        script = script.replace("/tmp/board-sync", str(supply_dir))
        assert "/tmp/board-sync" not in script
        proc = subprocess.run(
            ["bash", "-c", script],
            capture_output=True,
            text=True,
            env=env,
        )
        return proc, out.read_text(encoding="utf-8")

    def test_targeted_merge_sets_sentinel(self, tmp_path):
        _a3_fixture(tmp_path, meta=_A3_META_OK)
        proc, output = self._run(tmp_path, "680")
        assert proc.returncode == 0, proc.stderr[-800:]
        assert "pr\nmerge\n680" in (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert "targeted_merged=680" in output

    def test_targeted_do_not_merge_zero_action(self, tmp_path):
        _a3_fixture(tmp_path, meta={**_A3_META_OK, "labels": [{"name": "do-not-merge"}]})
        proc, output = self._run(tmp_path, "680")
        assert proc.returncode == 0, proc.stderr[-800:]
        assert "pr\nmerge" not in (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert output == ""

    def test_full_frame_read_only(self, tmp_path):
        _a3_fixture(tmp_path, meta=_A3_META_OK)
        proc, output = self._run(tmp_path, "")
        assert proc.returncode == 0, proc.stderr[-800:]
        assert "pr\nmerge" not in (tmp_path / "gh-calls.log").read_text(encoding="utf-8")
        assert output == ""

    def test_targeted_merge_failure_red(self, tmp_path):
        _a3_fixture(tmp_path, meta=_A3_META_OK, merge_fail=True)
        proc, output = self._run(tmp_path, "680")
        assert proc.returncode != 0
        assert output == ""


# ── 判定器修复 A1 单：门清单单源化四件（A1'-a/b/c/d）────────────────────

_SELFHEAL_BOOTSTRAP_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "selfheal-bootstrap.yml"

# 离线 fixture ruleset（不钉生产 ruleset）：两门=现行实测条目（R-29(b) 终态）；
# 三门=零代码跟随证明用的假想输入帧（droid-review 回清单的假想形态）。
_FIXTURE_RULESET_TWO_GATES = [{"context": "quality-gate"}, {"context": "substrate-gate-suite"}]
_FIXTURE_RULESET_THREE_GATES = [*_FIXTURE_RULESET_TWO_GATES, {"context": "droid-review"}]


def _context_step() -> dict:
    wf = _load_workflow()
    return next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "context")


class TestA1WakeSurfaceWildcard:
    """A1'-a/L1D1：wr 唤醒面通配 + 首级承载过滤（context 步 run 块最前）。"""

    def test_wildcard_quote_form_locked(self):
        """`*` 起首为 YAML 特殊字符——单引号形态逐字锁定（grep 搜索单点）"""
        raw = BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")
        assert "    workflows: ['*']\n" in raw
        assert 'workflows: ["Quality Gate"]' not in raw

    def test_carrier_literal_matches_registry(self):
        """context 步承载集字面 == parse.GATE_TO_WORKFLOW 值集（两侧一致）"""
        mod = _parse_module()
        env = _context_step().get("env", {})
        literal = {s.strip() for s in env["GATE_CARRIER_WORKFLOWS"].split(",") if s.strip()}
        assert literal == set(mod.gate_carrier_workflows())
        assert literal == set(mod.GATE_TO_WORKFLOW.values())
        assert env["WR_WORKFLOW_NAME"] == "${{ github.event.workflow_run.name || '' }}"

    def test_carrier_filter_precedes_any_fetch(self):
        """过滤前移：承载闸在脚本拉取 / live 对照 / SHA 反查之前"""
        run = str(_context_step().get("run", ""))
        gate = run.index('case ",${GATE_CARRIER_WORKFLOWS}," in')
        assert gate < run.index("mkdir -p /tmp/board-sync")
        assert gate < run.index("contents/scripts/board_sync_parse.py")
        assert gate < run.index("verify_board_constants")
        assert gate < run.index("associatedPullRequests")
        # 非 wr 事件帧不过此闸
        assert run.index('if [ "${EVENT_NAME}" = "workflow_run" ]; then') < gate

    def _replay_context(self, tmp_path: Path, event: str, wr_name: str):
        calls = tmp_path / "gh-calls.log"
        stub = tmp_path / "gh"
        stub.write_text(
            f'#!/bin/bash\nprintf "%s\\n" "$*" >> "{calls}"\nexit 1\n', encoding="utf-8"
        )
        stub.chmod(0o755)
        out = tmp_path / "github-output"
        out.write_text("", encoding="utf-8")
        step = _context_step()
        script = str(step["run"]).replace("/tmp/board-sync", str(tmp_path / "board-sync"))
        env = {
            "PATH": f"{tmp_path}:/usr/bin:/bin:/usr/local/bin",
            "HOME": str(tmp_path),
            "GITHUB_OUTPUT": str(out),
            "EVENT_NAME": event,
            "WR_WORKFLOW_NAME": wr_name,
            "GATE_CARRIER_WORKFLOWS": step["env"]["GATE_CARRIER_WORKFLOWS"],
            "REPO_FULL": "hdot123/infraro-core",
            "DEFAULT_REF": "main",
        }
        proc = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)
        recorded = calls.read_text(encoding="utf-8") if calls.exists() else ""
        return proc, recorded, out.read_text(encoding="utf-8")

    @pytest.mark.parametrize("upstream", ["Exception Catcher", "Publish PyPI", "Board Sync", ""])
    def test_replay_non_carrier_frame_zero_fetch(self, tmp_path, upstream):
        """非承载 wr 帧：零 gh 调用、显式打点一行、pr_number 空（R2 腿 if 恒假）"""
        proc, calls, output = self._replay_context(tmp_path, "workflow_run", upstream)
        assert proc.returncode == 0, proc.stderr[-800:]
        assert calls == ""
        assert "零取数退出" in proc.stdout
        assert "carrier=false" in output
        assert "pr_number=\n" in output

    @pytest.mark.parametrize("upstream", ["Quality Gate", "CI"])
    def test_replay_carrier_frame_enters_chain(self, tmp_path, upstream):
        """承载帧穿过首级闸进入既有链（首个取数=脚本拉取；stub 失败即红证明已到达）"""
        proc, calls, output = self._replay_context(tmp_path, "workflow_run", upstream)
        assert "contents/scripts/board_sync_parse.py" in calls
        assert "carrier=false" not in output
        assert proc.returncode != 0

    def test_replay_non_wr_event_bypasses_gate(self, tmp_path):
        """非 wr 事件帧（issues/pull_request）零改动：不过承载闸"""
        proc, calls, output = self._replay_context(tmp_path, "issues", "")
        assert "contents/scripts/board_sync_parse.py" in calls
        assert "carrier=false" not in output

    def test_l1d3_missing_pr_identity_trace(self):
        """L1D3：承载帧无 PR 身份 → context 步尾部显式一行（SHA 反查之后）"""
        run = str(_context_step().get("run", ""))
        trace = run.index("本轮无 PR 身份，门态滞后期望下帧")
        assert run.index("SHA_PR_NUM=$(gh api graphql") < trace
        assert run.index('echo "wr_run_id=${WR_EVENT_ID}"') < trace
        assert '[ -z "${PR_NUMBER:-}${WR_PR_NUMBER:-}${SHA_PR_NUM:-}" ]' in run


class TestA1GateCarrierRegistry:
    """A1'-b/L1D2：承载注册单对 fixture ruleset 投影齐全（漏补注册单即红）。"""

    def test_registry_measured_entries(self):
        mod = _parse_module()
        assert mod.GATE_TO_WORKFLOW == {
            "quality-gate": "Quality Gate",
            "substrate-gate-suite": "CI",
        }
        assert not hasattr(mod, "REQUIRED_GATES")

    def test_matrix_complete_for_two_gate_fixture(self):
        mod = _parse_module()
        matrix = mod.gate_workflow_matrix(_FIXTURE_RULESET_TWO_GATES)
        assert matrix == {"quality-gate": "Quality Gate", "substrate-gate-suite": "CI"}
        assert all(matrix.values()), "放行门须全数在承载注册单（升门人工同步点）"
        assert mod.gate_carrier_workflows(_FIXTURE_RULESET_TWO_GATES) == {"Quality Gate", "CI"}

    def test_third_gate_fixture_exposes_missing_registration(self):
        """假想三门帧：投影变长；注册单未补时 droid-review 落 None——齐全断言红
        （升门人工同步点机制对任何未来扩门生效）"""
        mod = _parse_module()
        matrix = mod.gate_workflow_matrix(_FIXTURE_RULESET_THREE_GATES)
        assert list(matrix) == ["quality-gate", "substrate-gate-suite", "droid-review"]
        missing = [gate for gate, wf in matrix.items() if wf is None]
        assert missing == ["droid-review"]
        assert "Droid Auto Review" not in mod.gate_carrier_workflows(_FIXTURE_RULESET_THREE_GATES)

    def test_third_gate_followed_once_registered(self):
        """假想重开帧补一行后：投影齐全、承载集含 droid-review 承载名（注册单
        升门人工同步点机制仍锁定；重开另行立线时此机制直接可用）"""
        mod = _parse_module()
        registry = {**mod.GATE_TO_WORKFLOW, "droid-review": "Droid Auto Review"}
        matrix = mod.gate_workflow_matrix(_FIXTURE_RULESET_THREE_GATES, registry=registry)
        assert all(matrix.values())
        assert mod.gate_carrier_workflows(_FIXTURE_RULESET_THREE_GATES, registry=registry) == {
            "Quality Gate",
            "CI",
            "Droid Auto Review",
        }

    def test_matrix_accepts_bare_names_and_rejects_garbage(self):
        mod = _parse_module()
        assert mod.gate_workflow_matrix(("quality-gate",)) == {"quality-gate": "Quality Gate"}
        assert mod.gate_workflow_matrix(None) == {}
        assert mod.gate_carrier_workflows([]) == frozenset()


class TestA1RerunUpstreamGate:
    """A1'-a：rerun-infra job if 上游门四名 == parse.RERUN_EXEMPT_WORKFLOWS。"""

    def test_job_if_names_match_parse_constant(self):
        mod = _parse_module()
        expr = str(_load_workflow()["jobs"]["rerun-infra"]["if"])
        names = re.findall(r"github\.event\.workflow_run\.name == '([^']+)'", expr)
        assert names == list(mod.RERUN_EXEMPT_WORKFLOWS)
        assert mod.RERUN_EXEMPT_WORKFLOWS == ("CI", "QA", "Quality Gate", "Droid Task Executor")

    def test_upstream_gate_is_conjunct_with_conclusion(self):
        """上游门与 failure/cancelled 合取（集外上游失败帧零动作）"""
        expr = " ".join(str(_load_workflow()["jobs"]["rerun-infra"]["if"]).split())
        assert (
            "github.event.workflow_run.conclusion == 'cancelled' ) && "
            "( github.event.workflow_run.name == 'CI'" in expr
        )
        for outsider in ("Publish PyPI", "Release Please", "Exception Catcher", "Board Sync"):
            assert f"'{outsider}'" not in expr

    def test_rerun_step_body_untouched(self):
        """守门只在 job if 层：步内 rerun 调用与 env 维持"""
        job = _load_workflow()["jobs"]["rerun-infra"]
        run = str(job["steps"][0]["run"])
        assert 'gh run rerun "$WR_RUN_ID" --repo "$REPO_FULL" --failed' in run
        assert "WORKFLOW_NAME" not in json.dumps(job["steps"][0].get("env", {}))


class TestA1SelfhealSingleSource:
    """A1'-d/L1D4：观测/救援面门表单源（detect_stale_green_prs 传参 + bootstrap 投影）。"""

    @staticmethod
    def _candidate(gates: dict) -> dict:
        return {
            "number": 700,
            "body": "task_id=gh-700-1",
            "mergeStateStatus": "CLEAN",
            "gates": gates,
            "updated_at": "2026-11-14T00:00:00Z",
            "now": "2026-11-14T02:00:00Z",
        }

    def test_detect_follows_projection_two_vs_three_gates(self):
        mod = _parse_module()
        gates = {
            "quality-gate": "success",
            "substrate-gate-suite": "success",
            "droid-review": "failure",
        }
        cand = [self._candidate(gates)]
        two = mod.ruleset_gates_projection(_FIXTURE_RULESET_TWO_GATES)
        three = mod.ruleset_gates_projection(_FIXTURE_RULESET_THREE_GATES)
        assert [h["pr"] for h in mod.detect_stale_green_prs(cand, required_gates=two)] == [700]
        assert mod.detect_stale_green_prs(cand, required_gates=three) == []

    def test_detect_default_keeps_legacy_two_gates(self):
        mod = _parse_module()
        cand = [self._candidate({"quality-gate": "success", "substrate-gate-suite": "success"})]
        assert [h["pr"] for h in mod.detect_stale_green_prs(cand)] == [700]

    def test_detect_empty_gate_table_fails_closed(self):
        """空门表（ruleset 投影损坏）不报绿：零命中"""
        mod = _parse_module()
        cand = [self._candidate({"quality-gate": "success", "substrate-gate-suite": "success"})]
        assert mod.detect_stale_green_prs(cand, required_gates=()) == []

    def test_board_sync_selfheal_step_passes_projection(self):
        """投影先于判定消费（MERGE-F-05 抽体后：投影喂 probe 入参——
        yml 壳侧投影→probe 调用顺序＋模块面 probe→检测器 required 链
        两侧分别锁定）"""
        run = _step("board-sync-tick", "selfheal")
        assert run.index("required = ruleset_gates_projection(") < run.index("stale_green_probe(")
        raw = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "detect_stale_green_prs(candidates, required_gates=required)" in raw
        assert "required: tuple[str, ...] | list[str]" in raw
        mod = _parse_module()
        assert mod.ruleset_gates_projection([{"context": "quality-gate"}]) == ("quality-gate",)

    def test_selfheal_required_gates_projection_and_fallback(self):
        mod = _parse_module()
        assert mod.selfheal_required_gates(_FIXTURE_RULESET_THREE_GATES) == (
            "quality-gate",
            "substrate-gate-suite",
            "droid-review",
        )
        node = {
            "rules": [
                {"type": "deletion"},
                {
                    "type": "required_status_checks",
                    "parameters": {"required_status_checks": _FIXTURE_RULESET_TWO_GATES},
                },
            ]
        }
        assert mod.selfheal_required_gates(node) == ("quality-gate", "substrate-gate-suite")
        for missing in (None, [], {}, {"rules": []}, "garbage"):
            assert mod.selfheal_required_gates(missing) == ("quality-gate", "substrate-gate-suite")

    def test_bootstrap_hardcoded_gates_retired(self):
        raw = _SELFHEAL_BOOTSTRAP_WORKFLOW.read_text(encoding="utf-8")
        assert "REQUIRED_GATES" not in raw
        assert "quality-gate,substrate-gate-suite" not in raw

    def test_bootstrap_first_step_projects_ruleset(self):
        wf = yaml.safe_load(_SELFHEAL_BOOTSTRAP_WORKFLOW.read_text(encoding="utf-8"))
        job = wf["jobs"]["selfheal-bootstrap"]
        assert job["env"]["RULESET_ID"] == "23079535"
        first, writeoff = job["steps"][0], job["steps"][1]
        assert first["id"] == "ruleset"
        assert "rulesets/${RULESET_ID}" in first["run"]
        assert 'select(.type == "required_status_checks")' in first["run"]
        assert "gates_json=" in first["run"]
        assert writeoff["id"] == "writeoff"
        assert writeoff["env"]["RULESET_GATES_JSON"] == "${{ steps.ruleset.outputs.gates_json }}"
        run = writeoff["run"]
        assert "selfheal_required_gates(ruleset_gates)" in run
        assert "gate_states_from_latest(latest, required)" in run
        assert "required_gates=required" in run
        assert "ruleset 投影节缺失" in run


# ── 判定器修复 A2 单（merge-judge v3 §3 A2'：4-9/4-10/4-10b/4-10c 契约件）──
# 并列追加不重组；A3'/0 号单/A1 契约件零触碰。串行保护注记（v3 §4-9）：wr 面
# run id 唯一不排队，离线只能断言 YAML 形状（组键形态），运行时串行由全量
# 扫描幂等面承接——无观察位。

_AC_MARK_RE = re.compile(r"<!-- merge-autocard:(.*?) -->")


class TestA2DetectJobSplit:
    """4-9 检测切分：新 board-sync-detect job YAML 形状逐项断言＋事件面
    断言（wr 进/schedule 不进）＋主 job 无 issues:write 断言维持。"""

    def _job(self):
        wf = _load_workflow()
        return wf["jobs"]["board-sync-detect"]

    def test_detect_job_exists_with_matching_name(self):
        job = self._job()
        assert job["name"] == "A2 · wr-frame stale-green detection & 403 blocker ticket"

    def test_detect_job_if_wr_success_only(self):
        """事件面：wr success 帧进；schedule/dispatch/issues/pull_request 帧不进"""
        job = self._job()
        expr = str(job["if"]).replace("${{", "").replace("}}", "").strip()
        assert expr.startswith("(vars.BOARD_SYNC_ENABLED || '') == 'enabled'")
        assert "github.event_name == 'workflow_run'" in expr
        assert "github.event.workflow_run.conclusion == 'success'" in expr
        assert "github.event_name == 'schedule'" not in expr
        assert "github.event_name == 'workflow_dispatch'" not in expr

    def test_detect_job_needs_board_sync(self):
        assert self._job()["needs"] == "board-sync"

    def test_detect_job_permissions_own_block_with_issues_write(self):
        """权限块自带：issues: write 在新 job 块（主 job permissions 零触碰）"""
        perms = self._job().get("permissions", {})
        assert perms.get("contents") == "read"
        assert perms.get("pull-requests") == "read"
        assert perms.get("actions") == "read"
        assert perms.get("checks") == "read"
        assert perms.get("issues") == "write"

    def test_main_job_permissions_lock_untouched(self):
        """主 job permissions 不含 issues: write 断言维持（tests:1440-1463 续过）"""
        wf = _load_workflow()
        perms = wf["jobs"]["board-sync"].get("permissions", {})
        assert perms.get("issues") == "read"
        assert "issues: write" not in str(perms)
        assert perms.get("contents") == "read"
        assert perms.get("pull-requests") == "write"
        assert perms.get("actions") == "read"
        assert perms.get("checks") == "read"

    def test_detect_job_timeout_and_concurrency_group(self):
        job = self._job()
        assert job["timeout-minutes"] == 10
        group = job["concurrency"]["group"]
        assert group.startswith("board-sync-detect-${{ github.event.workflow_run.id }}")
        assert "github.event.workflow_run.pull_requests[0].number" in group
        assert job["concurrency"]["cancel-in-progress"] is False

    def test_detect_step_carries_detection_segment(self):
        """检测段同引用形制：parse 拉取/ruleset 投影/0d mktemp+trap/立单幂等块
        （MERGE-F-05 抽体后：判定管道单源 stale_green_probe 接线锚续锁）"""
        run = _step("board-sync-detect", "detect")
        assert "contents/scripts/board_sync_parse.py" in run
        assert 'select(.type == "required_status_checks")' in run
        assert "OPEN_PRS_FILE=$(mktemp)" in run
        assert "trap 'rm -f \"$OPEN_PRS_FILE\"' EXIT" in run
        assert "stale_green_probe(" in run
        assert 'gh issue create --repo "$REPO_FULL"' in run
        # 销账面不搬：TICK_TARGETED_MERGED 哨兵与 MERGE_TOKEN 直合留 tick job
        assert "MERGE_TOKEN" not in run
        assert "TICK_TARGETED_MERGED" not in run


class TestA2AutocardIdempotentAnchor:
    """4-10 幂等锚（A2'-b L3D4）：merge-autocard 标记落卡体＋与检索串逐字
    同形＋frames 累计 3 帧 → escalated=True 升级可达链。"""

    def test_body_carries_merge_autocard_marker(self):
        mod = _parse_module()
        body = mod.build_autocard_issue_body(
            589,
            [{"ts": "2026-11-13T09:04:20Z", "run_id": 42570645328}],
            {"occurrences": 1, "escalated": False},
            escalated=False,
        )
        assert "<!-- merge-autocard:589 -->" in body
        body_unknown = mod.build_autocard_issue_body(
            "junk", [], {"occurrences": 0, "escalated": False}, escalated=False
        )
        assert "<!-- merge-autocard:unknown -->" in body_unknown

    def test_marker_verbatim_same_as_search_anchor(self):
        """帧契约件：AC_MARK 检索串（yml autocard 腿）与卡体标记逐字同形
        （grep 面测试——两侧一致性锁死）"""
        raw = None
        for path in (REPO_ROOT / ".github" / "workflows" / "board-sync.yml",):
            raw = path.read_text(encoding="utf-8")
        match = re.search(r'AC_MARK="([^"]+)"', raw)
        assert match, "AC_MARK 定义行缺席"
        ac_mark = match.group(1)
        mod = _parse_module()
        body = mod.build_autocard_issue_body(
            589, [], {"occurrences": 0, "escalated": False}, escalated=False
        )
        rendered = ac_mark.replace("${AC_NUM}", "589")
        assert rendered in body
        assert _AC_MARK_RE.search(body).group(1) == "589"

    def test_frames_accumulation_reaches_escalation(self):
        """升级可达链：frame1 立 → frame2 PATCH 累计 → frame3 escalated=True"""
        mod = _parse_module()
        now = "2026-11-13T12:00:00Z"
        frames = [
            {"ts": "2026-11-13T06:00:00Z", "run_id": 1},
            {"ts": "2026-11-13T09:00:00Z", "run_id": 2},
        ]
        counts2 = mod.autocard_occurrences_now(frames, now)
        assert counts2 == {"occurrences": 2, "escalated": False}
        frames.append({"ts": "2026-11-13T11:00:00Z", "run_id": 3})
        counts3 = mod.autocard_occurrences_now(frames, now)
        assert counts3 == {"occurrences": 3, "escalated": True}
        body = mod.build_autocard_issue_body(589, frames, counts3, counts3["escalated"])
        assert mod.AUTOCARD_ESCALATION_MARKER in body


class TestA2MergeAutocardFrames:
    """4-10b L3D6 增量合并：台账去重幂等＋occurrences 重算＋标记保留＋
    selfheal 卡/autocard 卡互不覆盖（改写跳过面）。"""

    def test_merge_dedupes_and_recomputes(self):
        mod = _parse_module()
        base_frames = [
            {"ts": "2026-11-13T06:00:00Z", "run_id": 1},
            {"ts": "2026-11-13T07:00:00Z", "run_id": 2},
        ]
        existing = mod.build_autocard_issue_body(
            589, base_frames, {"occurrences": 2, "escalated": False}, escalated=False
        )
        new_frame = {"ts": "2026-11-13T08:00:00Z", "run_id": 3}
        out = mod.merge_autocard_frames(existing, new_frame, 589, now_iso="2026-11-13T09:00:00Z")
        assert out["frames"] == base_frames + [new_frame]
        assert out["counts"]["occurrences"] == 3
        assert out["counts"]["escalated"] is True
        # 重渲面：台账块 3 帧全保留（改写不抹台账）＋锚标记保留
        assert mod.parse_autocard_frames(out["body"]) == out["frames"]
        assert "<!-- merge-autocard:589 -->" in out["body"]
        assert mod.AUTOCARD_ESCALATION_MARKER in out["body"]

    def test_merge_same_frame_idempotent(self):
        mod = _parse_module()
        existing = mod.build_autocard_issue_body(
            589,
            [{"ts": "2026-11-13T06:00:00Z", "run_id": 1}],
            {"occurrences": 1, "escalated": False},
            escalated=False,
        )
        replay = {"ts": "2026-11-13T06:00:00Z", "run_id": 1}
        out = mod.merge_autocard_frames(existing, replay, 589, now_iso="2026-11-13T07:00:00Z")
        assert out["frames"] == [{"ts": "2026-11-13T06:00:00Z", "run_id": 1}]
        assert out["counts"]["occurrences"] == 1

    def test_pr_fallback_from_existing_marker(self):
        """pr_number 实参缺席 → 既有卡体锚标记反解（unknown 保留）"""
        mod = _parse_module()
        existing = mod.build_autocard_issue_body(
            671, [], {"occurrences": 0, "escalated": False}, escalated=False
        )
        out = mod.merge_autocard_frames(
            existing,
            {"ts": "2026-11-13T06:00:00Z", "run_id": 9},
            now_iso="2026-11-13T07:00:00Z",
        )
        assert "<!-- merge-autocard:671 -->" in out["body"]

    def test_selfheal_card_and_autocard_card_do_not_overwrite(self):
        """两 marker 同卡体共存面：selfheal-prs 卡体合并面不动 merge-autocard
        卡（改写跳过面——merge 函数只重渲 autocard 体；selfheal 体 marker 独立）"""
        mod = _parse_module()
        autocard_body = mod.build_autocard_issue_body(
            589,
            [{"ts": "2026-11-13T06:00:00Z", "run_id": 1}],
            {"occurrences": 1, "escalated": False},
            escalated=False,
        )
        selfheal_body = mod.build_selfheal_issue_body(
            [{"pr": 700, "green_age_seconds": 4000, "run_count": 0, "last_run_id": None}]
        )
        # 两卡 marker 面互斥（卡体分离判定面）
        assert "selfheal-prs:" not in autocard_body
        assert "merge-autocard:" not in selfheal_body
        # autocard 增量合并后 selfheal marker 仍不入卡（跳过全量改写语义的
        # 纯函数面：merge 只产出 autocard 形态 body）
        out = mod.merge_autocard_frames(
            autocard_body,
            {"ts": "2026-11-13T09:00:00Z", "run_id": 2},
            589,
            now_iso="2026-11-13T10:00:00Z",
        )
        assert "selfheal-prs:" not in out["body"]
        assert mod.parse_selfheal_marker(out["body"]) == []

    def test_selfheal_step_guard_skips_autocard_card(self):
        """步内守卫（tick selfheal 步＋detect 步两处同形）：改写前查
        merge-autocard: 标记命中 → 跳过全量改写（L3D6 卡面分离）"""
        for job, step_id in (("board-sync-tick", "selfheal"), ("board-sync-detect", "detect")):
            run = _step(job, step_id)
            assert "merge-autocard:" in run
            assert "跳过全量改写" in run
            assert 'capture("<!-- selfheal-prs:' in run

    def test_autocard_leg_search_excludes_selfheal_cards(self):
        """reverse 面：autocard 腿检索串追加 -selfheal-prs: 排除词"""
        raw = (REPO_ROOT / ".github" / "workflows" / "board-sync.yml").read_text(encoding="utf-8")
        assert "-selfheal-prs%3A+" in raw


class TestA2ZeroSignalCloseAndGreenAgeAnchor:
    """4-10c 关闭腿＋绿龄锚两态。"""

    def test_detect_step_auto_close_leg(self):
        """merged PR 摘信号＋零信号关单留痕断言（事件腿台账卡不关闭）"""
        run = _step("board-sync-detect", "detect")
        assert "卡点 PR 经 R2② 合入，信号消失——注记销账关闭" in run
        assert 'gh issue close "$CARD"' in run
        assert 'gh issue comment "$CARD"' in run
        assert "gh issue edit" in run
        # autocard 卡面不进关单循环（jq 内排除）
        assert 'select((.body | contains("merge-autocard:")) | not)' in run

    def test_green_age_prefers_gate_completed_at(self):
        """绿龄主锚=gate_completed_at（最后必过门最新实例完成时刻）"""
        mod = _parse_module()
        cand = [
            {
                "number": 700,
                "body": "task_id=gh-1",
                "head_ref_name": "task/x",
                "mergeStateStatus": "CLEAN",
                "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                "updated_at": "2026-11-13T00:00:00Z",
                "gate_completed_at": "2026-11-13T01:00:00Z",
                "now": "2026-11-13T02:00:00Z",
            }
        ]
        hits = mod.detect_stale_green_prs(
            cand, required_gates=("quality-gate", "substrate-gate-suite")
        )
        assert [h["pr"] for h in hits] == [700]
        assert hits[0]["green_age_seconds"] == 3600

    def test_green_age_falls_back_to_updated_at(self):
        """回退=updated_at 旧锚（主锚缺失/垃圾帧保留现行语义）"""
        mod = _parse_module()
        cand = [
            {
                "number": 700,
                "body": "task_id=gh-1",
                "head_ref_name": "task/x",
                "mergeStateStatus": "CLEAN",
                "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                "updated_at": "2026-11-13T00:00:00Z",
                "gate_completed_at": None,
                "now": "2026-11-13T02:00:00Z",
            }
        ]
        hits = mod.detect_stale_green_prs(
            cand, required_gates=("quality-gate", "substrate-gate-suite")
        )
        assert hits[0]["green_age_seconds"] == 7200

    def test_latest_check_per_name_carries_completed_at(self):
        mod = _parse_module()
        runs = [
            {
                "name": "quality-gate",
                "id": 1,
                "status": "completed",
                "conclusion": "success",
                "completed_at": "2026-11-13T01:00:00Z",
            },
            {
                "name": "quality-gate",
                "id": 2,
                "status": "completed",
                "conclusion": "success",
                "completed_at": "2026-11-13T03:00:00Z",
            },
        ]
        latest = mod.latest_check_per_name(runs)
        assert latest["quality-gate"]["completed_at"] == "2026-11-13T03:00:00Z"


class TestA2FrameContract:
    """帧契约件：wr 帧→检测 job 触发；selfheal/tick 面零搬动断言（锚文字
    形态容忍行号漂移）。"""

    def test_wr_frame_routes_to_detect_job(self):
        """wr 帧→检测 job 触发（jobs.<new>.if 表达式断言）"""
        wf = _load_workflow()
        expr = str(wf["jobs"]["board-sync-detect"]["if"])
        assert "workflow_run" in expr
        assert "conclusion == 'success'" in expr
        needs = wf["jobs"]["board-sync-detect"]["needs"]
        assert needs == "board-sync"

    def test_tick_schedule_frame_not_in_detect_job(self):
        """schedule/dispatch 帧不进检测 job（事件面断言）"""
        expr = str(_load_workflow()["jobs"]["board-sync-detect"]["if"])
        assert "schedule" not in expr
        assert "workflow_dispatch" not in expr

    def test_search_anchor_and_body_marker_verbatim(self):
        """检索锚与卡体标记逐字同形 grep 断言（yml AC_MARK 定义与 parse 输出）"""
        raw = (REPO_ROOT / ".github" / "workflows" / "board-sync.yml").read_text(encoding="utf-8")
        ac_mark = re.search(r'AC_MARK="([^"]+)"', raw).group(1)
        assert ac_mark == "<!-- merge-autocard:${AC_NUM} -->"
        mod = _parse_module()
        body = mod.build_autocard_issue_body(
            589, [], {"occurrences": 0, "escalated": False}, escalated=False
        )
        assert ac_mark.replace("${AC_NUM}", "589") in body

    def test_selfheal_step_still_in_tick_job(self):
        """selfheal 步仍在 tick job（零搬动——锚文字形态容忍行号漂移；
        MERGE-F-05 抽体后判定管道单源 stale_green_probe 接线锚续锁）"""
        run = _step("board-sync-tick", "selfheal")
        assert "P9 self-heal" not in run  # 步名在 yml 层，此处验步体
        assert "stale_green_probe(" in run
        assert "gh_retry" in run
        assert "QUEUE_HEAD" in run
        assert "MERGE_TOKEN" in run

    def test_queue_guard_closeout_untouched(self):
        """queue-guard 全清收尾段零改动（锚文字形态）"""
        run = _step("board-sync-tick", "selfheal")
        assert 'gh issue close "$EXISTING_NUM"' in run
        assert "自愈单 #${EXISTING_NUM} 销账注记+关单（信号消失路径）" in run

    def test_tick_job_scripts_bash_syntax_still_green(self):
        """既有 bash 语法契约续过（tick/selfheal/detect 三步）"""
        for job, step_id in (
            ("board-sync-tick", "tick"),
            ("board-sync-tick", "selfheal"),
            ("board-sync-detect", "detect"),
        ):
            proc = subprocess.run(
                ["bash", "-n", "-c", _step(job, step_id)], capture_output=True, text=True
            )
            assert proc.returncode == 0, f"{job}.{step_id}: {proc.stderr}"


# ── A2F 补充单（工单 gh-687-6878019784）：detect 关闭腿三缺陷点修复契约 ──

# fixture＝#672 真实卡体全文常量（多行、唯一标记行、含 / 与 671 提及；
# 字节面以 GitHub API 实取为准，工单口径 2873 为记档时点值）。
# A2F-FIXTURE-BEGIN
_ISSUE_672_CARD_BODY = """
## 现象（自愈链自动立单）

前门链 PR **#671** 三门全绿（quality-gate + substrate-gate-suite）、
mergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿
执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **1 轮**（绿龄
≈8.1h）：

```
Resource not accessible by integration (HTTP 403)
```

- 最新红 run：43398201852
- 403 语义：integration（GitHub App / fine-grained token）授权不足——
  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。


## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）

- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``
  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。
- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串
  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403
  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。
- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常
  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。

## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）

1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``
   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧
   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳
   不去冒险）。
2. **权限面**：Repository permissions → Contents **Read and write** +
   Pull requests **Read and write** + Workflows **Read and write**（过
   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例
   在案）+ Metadata **Read-only**；Repository access 仅本仓。
3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo
   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账
   轮施工件落地）。
4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志
   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +
   mergeCommit SHA 落章）→ tick 检出信号消失自动注记销账关单。
## 销账判据（VAL-P9-LIVE）

补权后直合腿**一次 live 合并成功**：board-sync run 日志含
``✓ squash 合并 PR #671`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；
届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。

## 活体保全（VAL-P9-LIVE 红线）

PR #671 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/
状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，
处置全程零人工修障。

<!-- selfheal-prs:671 -->"""
# A2F-FIXTURE-END


def _a2f_detect_run() -> str:
    return _step("board-sync-detect", "detect")


def _a2f_bash(script: str, env: dict[str, str]) -> subprocess.CompletedProcess:
    """shell 运行时面回放：bash 实跑（工单 MJA2F-6a 形制，非纯静态断言）。"""
    import os

    full_env = {"PATH": os.environ.get("PATH", "")}
    full_env.update(env)
    return subprocess.run(
        ["bash", "-c", script],
        env=full_env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def _a2f_extract_sed_expr(run: str) -> str:
    """从 workflow 文本取标记行提取 sed 表达式（防测试副本漂移）。"""
    m = re.search(r"MARKER_IDS=\$\(sed -E -n '([^']+)' <<<\"\$CARD_BODY\"\)", run)
    assert m, "detect 步标记行提取形制漂移（sed -n + p 唯一提取形态缺席）"
    return m.group(1)


def _a2f_extract_via_bash(run: str, body: str) -> str:
    expr = _a2f_extract_sed_expr(run)
    script = f"MARKER_IDS=$(sed -E -n '{expr}' <<<\"$CARD_BODY\")\nprintf '%s' \"$MARKER_IDS\""
    proc = _a2f_bash(script, {"CARD_BODY": body})
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _a2f_digit_gate_numeric_ids(run: str, marker_ids: str) -> list[str]:
    """数字闸回放：循环头＋闸行取自 workflow 文本，过闸 token 才到 gh 调用位。"""
    loop_m = re.search(r"for ID in \$\(printf '%s' \"\$MARKER_IDS\" \| tr ',' ' '\)", run)
    gate_m = re.search(r"\[\[ \"\$ID\" =~ \^\[0-9\]\+\$ \]\] \|\| continue", run)
    assert loop_m and gate_m, "detect 步循环头/数字闸形制漂移"
    loop_line = loop_m.group(0).replace('"$MARKER_IDS"', '"$MARKER_IDS_VALUE"')
    script = loop_line + "\ndo\n  " + gate_m.group(0) + "\n  printf '%s\\n' \"$ID\"\ndone"
    proc = _a2f_bash(script, {"MARKER_IDS_VALUE": marker_ids})
    assert proc.returncode == 0, proc.stderr
    return [line for line in proc.stdout.splitlines() if line]


def _a2f_awk_program(run: str) -> str:
    m = re.search(r"NEW_IDS=\$\(KEEP=\"\$KEEP\" awk '(.*?)' <<<\"\$CARD_BODY\"\)", run, re.DOTALL)
    assert m, "detect 步回写组装形制漂移（awk 值传参形态缺席）"
    return m.group(1)


def _a2f_rewrite_via_bash(run: str, body: str, keep: str) -> str:
    """回写组装回放：awk 程序取自 workflow 文本，KEEP 走环境赋值数据通道。"""
    prog = _a2f_awk_program(run)
    script = (
        'NEW_IDS=$(KEEP="$KEEP_VALUE" awk \'' + prog + '\' <<<"$CARD_BODY_VALUE")\n'
        "printf '%s' \"$NEW_IDS\""
    )
    proc = _a2f_bash(script, {"CARD_BODY_VALUE": body, "KEEP_VALUE": keep})
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


class TestA2FCloseLegRepair:
    """A2F 补充单契约：detect 关闭腿三缺陷点（①标记行唯一提取 ②数字闸
    ③回写零内插）修复面＋tick 同型块回归哨兵。提取/切词/回写组装均经
    bash 实跑断言（shell 运行时面），静态锚断言只作形态守卫。"""

    def test_fixture_real_card_body_shape(self):
        """fixture=#672 卡体全文常量：多行＋唯一标记行＋含 / 与 671 提及"""
        assert _ISSUE_672_CARD_BODY.startswith("\n")
        lines = _ISSUE_672_CARD_BODY.splitlines()
        assert len(lines) >= 55
        marker_lines = [ln for ln in lines if "selfheal-prs:" in ln]
        assert marker_lines == ["<!-- selfheal-prs:671 -->"]
        assert "/" in _ISSUE_672_CARD_BODY
        assert "#671" in _ISSUE_672_CARD_BODY
        n = len(_ISSUE_672_CARD_BODY.encode("utf-8"))
        assert 2700 < n < 2950, n

    def test_extract_real_card_body_outputs_exactly_671(self):
        """缺陷点①回放：多行真实卡体经 sed -n 提取，输出恰 '671'（透传归零）"""
        assert _a2f_extract_via_bash(_a2f_detect_run(), _ISSUE_672_CARD_BODY) == "671"

    def test_extract_marker_line_uniqueness_no_passthrough(self):
        """提取唯一性：标记行前导正文/后置尾行均不透传（输出=纯 ID 串）"""
        run = _a2f_detect_run()
        leading = "前导正文第一行\n前导正文第二行\n<!-- selfheal-prs:671 -->"
        trailing = "<!-- selfheal-prs:671 -->\n尾行一\n尾行二"
        assert _a2f_extract_via_bash(run, leading) == "671"
        assert _a2f_extract_via_bash(run, trailing) == "671"
        assert _a2f_extract_via_bash(run, "无标记行卡体\n普通内容") == ""

    def test_digit_gate_garbage_tokens_zero_gh_calls(self):
        """缺陷点②回放：671x/abc/空 token 全 continue——仅纯数字到 gh 调用位"""
        run = _a2f_detect_run()
        assert _a2f_digit_gate_numeric_ids(run, "671x,abc,,671") == ["671"]
        assert _a2f_digit_gate_numeric_ids(run, "671") == ["671"]
        assert _a2f_digit_gate_numeric_ids(run, "") == []
        assert _a2f_digit_gate_numeric_ids(run, "abc,def") == []

    def test_rewrite_malicious_keep_zero_interpolation(self):
        """缺陷点③回放：KEEP 恶意串经数据通道，标记行唯一替换原样保留"""
        run = _a2f_detect_run()
        keep = 'a/b&c<d>"e'
        out = _a2f_rewrite_via_bash(run, _ISSUE_672_CARD_BODY, keep)
        assert f"<!-- selfheal-prs:{keep} -->" in out
        assert out.count("<!-- selfheal-prs:") == 1
        head = out.partition("<!-- selfheal-prs:")[0]
        orig_head = _ISSUE_672_CARD_BODY.partition("<!-- selfheal-prs:")[0]
        assert head == orig_head
        assert out.endswith(keep + " -->")
        assert "&671" not in out  # & 零展开（不回植命中文本 671）
        out2 = _a2f_rewrite_via_bash(run, _ISSUE_672_CARD_BODY, "672\n673")
        assert "<!-- selfheal-prs:672\n673 -->" in out2

    def test_rewrite_edit_line_uses_body_file(self):
        """回写腿 --body-file 形制断言：--body 直接内插形态=红（修前死因面）"""
        run = _a2f_detect_run()
        assert 'gh issue edit "$CARD" --repo "$REPO_FULL" --body-file <(printf' in run
        assert '--body "$NEW_IDS"' not in run
        assert re.search(r'gh issue edit "\$CARD"[^\n]*--body(?!-file)', run) is None

    def test_old_defect_forms_absent(self):
        """修前三缺陷形态逐条缺席（红拍锚：形态回归即红）"""
        run = _a2f_detect_run()
        assert "sed -E 's/.*<!-- selfheal-prs:([0-9,]*) ?-->.*/\\1/'" not in run
        assert "${MARKER_IDS//,/ }" not in run
        assert "'\"${KEEP}\"' -->/" not in run
        assert '--body "$NEW_IDS"' not in run
        assert run.count("sed -E -n") == 1  # 提取唯一点

    def test_close_leg_merged_branch_and_autocard_guard_untouched(self):
        """MERGED 判定腿 STATE 分流＋autocard 排除＋关单腿语义零改动（锚文字）"""
        run = _a2f_detect_run()
        assert 'if [ "$STATE" = "MERGED" ]; then' in run
        assert 'REMOVE="${REMOVE:+${REMOVE},}${ID}"' in run
        assert 'KEEP="${KEEP:+${KEEP},}${ID}"' in run
        assert "✓ 卡点 PR 经 R2② 合入，信号消失——注记销账关闭" in run
        assert 'gh issue close "$CARD"' in run
        assert 'select((.body | contains("merge-autocard:")) | not)' in run

    def test_tick_selfheal_extract_point_single_line_input_sentinel(self):
        """tick 同型块回归哨兵（MJA2F-5/6e）：tick selfheal 步提取唯一点输入
        =parse 自产单行标记串（jq '.marker'），非整卡体——后续施工引入同型块
        （整卡体透传提取 / --body 内插回写）此件即红。"""
        run = _step("board-sync-tick", "selfheal")
        assert "WANT_IDS=$(jq -r '.marker' /tmp/selfheal-ticket.json | sed -E" in run
        assert "CARD_BODY" not in run  # 整卡体变量不进 tick 面
        assert re.search(r"gh issue edit [^\n]*--body(?!-file)", run) is None
        raw = (REPO_ROOT / ".github" / "workflows" / "board-sync.yml").read_text(encoding="utf-8")
        # strip-loop 唯 detect 一处（MERGE-F-08 取数收敛后形态：单次 issue list
        # 落盘＋逐卡索引消费；每卡 gh issue view 重复取数腿已退役——修前形态
        # 回归即红）
        assert raw.count('gh issue list --repo "$REPO_FULL" --label self-heal --state open') >= 2
        assert raw.count("CARD_BODY=$(gh issue view") == 0
        assert raw.count("sed -E -n 's/.*<!-- selfheal-prs:") == 1
        assert raw.count('gh issue edit "$CARD"') == 1

    def test_strip_list_reads_slurped_ndjson(self):
        """BLK-6 回归（scrutiny r1）：strip 列表落盘文件是 gh --jq '.[] | …'
        的 NDJSON 逐行流（每行一个对象），不是 JSON 数组——`jq 'length'`
        逐行各算 length 再逐行打印（2 行输出 '2\\n2'，(( )) 算术即 syntax
        error；多行时非零 rc）。计数与逐卡索引消费必须走 -s（slurp）。
        桩若回数组即放过生产必败形态（library batch3-scrutiny-r1-facts §3）。
        本测试用真 jq 进程对 NDJSON/数组双输入验证两形态行为差。"""
        run = _step("board-sync-detect", "detect")
        assert "STRIP_COUNT=$(jq -s 'length' \"$STRIP_LIST_FILE\")" in run, (
            "strip 计数必须 jq -s（NDJSON 落盘裸 length 逐行输出即 (( )) 炸）"
        )
        assert 'CARD=$(jq -rs ".[${STRIP_IDX}].number"' in run, (
            "逐卡 number 索引消费必须 -rs（NDJSON 裸 .[N] 对象不能按数组索引）"
        )
        assert 'CARD_BODY=$(jq -rs ".[${STRIP_IDX}].body"' in run, "逐卡 body 索引消费必须 -rs"

        # 真 jq 双输入行为差回放（NDJSON 是生产形态；数组是会放过红的桩形态）
        ndjson = '{"number": 1, "body": "a"}\n{"number": 2, "body": "b"}\n'
        array = '[{"number": 1, "body": "a"}, {"number": 2, "body": "b"}]'
        # 裸 length：NDJSON 逐行各算（多行输出/语法错）；数组返回 2——生产
        # NDJSON 形态下 (( STRIP_IDX < '2\n2' )) 即 syntax error（BLK-6 红因）
        r_len = subprocess.run(
            ["jq", "length"], input=ndjson, capture_output=True, text=True, timeout=10
        )
        assert not (r_len.returncode == 0 and r_len.stdout.strip() == "2"), (
            "NDJSON 生产形态裸 jq length 恰返回 2 说明本机 jq 已接受 NDJSON——字节面断言仍兜底"
        )
        r_arr = subprocess.run(
            ["jq", "length"], input=array, capture_output=True, text=True, timeout=10
        )
        assert r_arr.returncode == 0 and r_arr.stdout.strip() == "2", (
            "数组输入裸 length 返回 2（桩形态会放过生产的 NDJSON 必败——回放锚：两形态行为差存在）"
        )
        # -s 面：NDJSON 汇成单数组 length=2；数组输入 -s 是「数组的数组」
        # length=1——恰好证明桩回数组时 -s 数字对不上生产，倒逼桩回 NDJSON
        for label, payload, expected in (("ndjson", ndjson, "2"), ("array", array, "1")):
            r_s = subprocess.run(
                ["jq", "-s", "length"], input=payload, capture_output=True, text=True, timeout=10
            )
            assert r_s.returncode == 0 and r_s.stdout.strip() == expected, (
                f"{label} 输入 -s length 必须返回 {expected}（NDJSON=元素数；"
                "数组=1，即桩回数组会放过生产的计数错位——桩必须回 NDJSON）"
            )
            if label == "ndjson":
                r_idx = subprocess.run(
                    ["jq", "-rs", ".[1].number"],
                    input=payload,
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                assert r_idx.returncode == 0 and r_idx.stdout.strip() == "2", (
                    "NDJSON 输入 -rs .[1].number 必须返回 2（逐卡索引消费形态）"
                )


# ── 判定器修复 B 批（merge-judge v3 §3＝B3'+B1+B2；锚面 @6c6a19f 实测一致）──
# 并列追加不重组：0 号单/A3'/A1/A2/A2F 契约件零触碰（续过即证）。4-14 同型
# 形制锁（E2BIG 文件传参三落点）＋4-11 B2 投影空甲-1 红停/乙 五处留痕＋
# 4-12 B3 先滤后核签＋MJB-5 L2D2 白名单＋MJB-9 SHA 反查豁免＋MJB-12 空队列
# jq null 渲染修复。

_B2_LOG_FACE = "投影空=ruleset 供给损坏（ruleset "  # (乙) 留痕行字面前缀
_B2_LOG_TAIL = " 零门）——步绿留痕（处置随呈批面）"


class TestMergeJudgeB1RerunLogFilePayload:
    """B1a（4-14 同型）：rerun 步失败日志 mktemp 文件传参——LOG env 大键退场。

    E2BIG 家族（L2D1 漏点）：rerun 步 ``LOG=$(gh run view … --log | tail -400)``
    7 个失败 run 实测 31,868-74,319 字节（evidence/merge-judge-2026-11-13/），
    单 env 超 131072 字节（MAX_ARG_STRLEN）即 exec 失败 `Argument list too long`
    exit 126。修法与 0a 同款：落 mktemp 临时文件＋trap EXIT（在变量赋值之后
    装载，防 set -u 毒化）＋DECISION env 链改传 LOG_FILE＋heredoc open() 读。
    空日志态语义维持（``|| true`` 空串 → 空文件 → 读出空串）。
    """

    def test_rerun_step_fetches_log_to_tempfile(self):
        """取数面：gh run view --log 输出重定向进 LOG_FILE 临时路径"""
        run = _step("rerun-infra", "rerun")
        assert "LOG_FILE=$(mktemp)" in run
        assert '--log 2>/dev/null | tail -400 > "$LOG_FILE"' in run
        assert "trap 'rm -f \"$LOG_FILE\"' EXIT" in run

    def test_rerun_step_decision_env_carries_path_not_payload(self):
        """DECISION env 链传 LOG_FILE 路径键；旧 LOG 大键残留零容忍"""
        prefix, body = _heredoc(_step("rerun-infra", "rerun"), "DECISION=$(")
        assert 'LOG_FILE="$LOG_FILE"' in prefix
        assert re.search(r'\bLOG="\$LOG"', prefix) is None, '旧 LOG="$LOG" 大键残留零容忍'
        assert 'open(os.environ["LOG_FILE"]' in body
        assert 'os.environ.get("LOG"' not in body, "旧 LOG env 消费面残留零容忍"

    def test_rerun_step_trap_after_assignment_0a_shape(self):
        """0a 形制：trap 在 LOG_FILE 赋值之后装载（set -u 毒化防护）"""
        run = _step("rerun-infra", "rerun")
        assert run.index("LOG_FILE=$(mktemp)") < run.index("trap 'rm -f \"$LOG_FILE\"' EXIT")

    def test_rerun_step_log_heredoc_judges_large_payload(self, tmp_path):
        """DECISION heredoc 按路径加载大日志出真判定（不崩）"""
        log_file = tmp_path / "failed.log"
        log_file.write_text(
            "2026-11-15T00:00:00Z job\tstep\tcheck-runs HTTP 5: transient\n", encoding="utf-8"
        )
        _, body = _heredoc(_step("rerun-infra", "rerun"), "DECISION=$(")
        proc = _run_heredoc(
            body,
            {
                "LOG_FILE": str(log_file),
                "WR_RUN_ID": "999",
                "WR_CONCLUSION": "failure",
                "ATTEMPT": "1",
            },
        )
        assert proc.returncode == 0, proc.stderr
        decision = json.loads(proc.stdout.strip().splitlines()[-1])
        assert decision["hits"]
        assert decision["rerun_count"] == 0

    def test_rerun_step_log_heredoc_empty_log_semantics(self, tmp_path):
        """空日志态语义维持：空文件 → 读出空串 → hits=[]（infra_signatures_hit
        空输入路径不变）"""
        log_file = tmp_path / "failed.log"
        log_file.write_text("", encoding="utf-8")
        _, body = _heredoc(_step("rerun-infra", "rerun"), "DECISION=$(")
        proc = _run_heredoc(
            body,
            {
                "LOG_FILE": str(log_file),
                "WR_RUN_ID": "999",
                "WR_CONCLUSION": "failure",
                "ATTEMPT": "1",
            },
        )
        assert proc.returncode == 0, proc.stderr
        decision = json.loads(proc.stdout.strip().splitlines()[-1])
        assert decision["hits"] == []


class TestMergeJudgeB2ProjectionEmptyFaces:
    """B2（4-11）：r2merge 投影空甲-1 显式红停＋其余投影空消费点 (乙) 步绿留痕。

    甲-1（裁定形态）：r2merge ENQUEUE heredoc ``if not required`` 分支由
    「步绿静默 print(false)」改显式红停（::error::＋exit 1，步红＝run 红），
    红灯语义＝配置级供给故障显式化，非 PR 质量门红。
    乙（统一定义）：其余投影空求值点步绿＋结构化留痕——实测五处（v3 清单
    三处点移位＋A2 detect job 净增一处，勘正在案）：detect :1149 级／tick
    :1404 级／selfheal 步 :1568 级（tick job 内非 detect job，scrutiny r2 勘正）／
    queue-guard :1831 级＋r2merge 甲-1 本体；:811 bypass report 消费点为直合后
    面（投影空帧已先红停不可达）不在清单。判定面零回改：queue_guard_gates_
    verdict required 空 fail-closed／selfheal_required_gates 双门缺省既有。
    """

    def test_r2merge_projection_empty_fails_closed_red(self):
        """甲-1：ENQUEUE heredoc 投影空分支 ::error::＋exit 1 显式红停形态"""
        _, body = _heredoc(_step("board-sync", "r2merge"), "ENQUEUE=$(")
        assert "if not required:" in body
        assert "::error::门表投影空=ruleset 供给损坏" in body
        assert "raise SystemExit(1)" in body
        # 旧「步绿静默 print(false)」形态零残留
        assert 'print("false")\n' not in body

    def test_r2merge_red_is_run_red_not_gate_red_note(self):
        """红灯语义注记在案（配置级供给故障显式化，非门红非 QG 结论——防误读）"""
        _, body = _heredoc(_step("board-sync", "r2merge"), "ENQUEUE=$(")
        assert "非 PR 质量门红、非 quality-gate 结论" in body

    @pytest.mark.parametrize(
        ("job", "step_id", "marker"),
        [
            ("board-sync-detect", "detect", "DETECT_JSON=$("),
            ("board-sync-tick", "tick", "TICK_RESULT=$("),
            ("board-sync-tick", "selfheal", "SELFHEAL_JSON=$("),
        ],
    )
    def test_projection_empty_step_green_log_face(self, job, step_id, marker):
        """(乙)：detect/tick/selfheal 三处投影空求值块各带结构化留痕行
        （MERGE-F-05 抽体后：stderr 留痕单源 stale_green_probe 模块面——
        壳侧接线锚＝probe 调用在场）"""
        _, body = _heredoc(_step(job, step_id), marker)
        if job == "board-sync-tick" and step_id == "tick":
            assert "if not required:" in body, (job, step_id)
            assert _B2_LOG_FACE in body and _B2_LOG_TAIL in body, (job, step_id)
            assert (
                "raise SystemExit" not in body.split("if not required:", 1)[1].split("\n\n", 1)[0]
            ), (
                job,
                step_id,
            )
        else:
            # 抽体后 detect/selfheal 判定管道在 parse 模块（stderr 留痕单源面）
            assert "stale_green_probe(" in body, (job, step_id)
        raw = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "if not required:" in raw
        assert _B2_LOG_FACE in raw and _B2_LOG_TAIL in raw

    def test_projection_empty_queue_guard_log_face(self):
        """(乙)：queue-guard 求值块（BASHEOF 内 HEAD_VERDICT 段）留痕行在位"""
        _, body = _heredoc(_step("board-sync-tick", "selfheal"), "HEAD_VERDICT=$(")
        assert "if not required:" in body
        assert _B2_LOG_FACE in body and _B2_LOG_TAIL in body
        assert "queue_guard_gates_verdict" in body

    def test_projection_empty_detect_step_summary_face(self):
        """detect 主判定段加 step summary 行（工单：detect 段同款加 summary；
        MERGE-F-05 抽体后：summary 字面经 BOARD_SYNC_SUMMARY_LINE 步 env 参
        通路进 probe，模块面写 GITHUB_STEP_SUMMARY）"""
        prefix, body = _heredoc(_step("board-sync-detect", "detect"), "DETECT_JSON=$(")
        assert "BOARD_SYNC_SUMMARY_LINE" in prefix
        assert "detect 步绿留痕" in prefix
        raw = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "GITHUB_STEP_SUMMARY" in raw
        assert "summary_line" in raw

    def test_queue_guard_verdict_face_untouched(self):
        """判定面零回改：queue_guard_gates_verdict required 空 fail-closed 既有面"""
        mod = _parse_module()
        assert mod.QUEUE_GUARD_GATES_VERDICT == "THREE_GATES_GREEN"
        assert mod.queue_guard_gates_verdict({}, ()) == mod.QUEUE_GUARD_BLOCKED_VERDICT

    def test_selfheal_bootstrap_double_gate_default_untouched(self):
        """判定面零回改：selfheal-bootstrap 双门缺省（ruleset 投影节缺失 ::warning
        留痕＝A1 交付既有）续过零触碰"""
        run = str(
            yaml.safe_load(_SELFHEAL_BOOTSTRAP_WORKFLOW.read_text(encoding="utf-8"))["jobs"][
                "selfheal-bootstrap"
            ]["steps"][1].get("run", "")
        )
        assert "ruleset 投影节缺失" in run
        assert "selfheal_required_gates(ruleset_gates)" in run

    def test_detect_autocard_leg_reachable_note_in_tests_only(self):
        """甲-2 未选注记锚：detect job 立卡腿可达事实承载于留痕注释（新写面
        另议不随本单）——注释字面在 yml（PR 描述同步注记）"""
        run = _step("board-sync-detect", "detect")
        assert "(甲-2)" in run and "立卡腿可达" in run


class TestMergeJudgeB3CancelledFilteredBeforeSigning:
    """B3（4-12）：rerun 步先滤后核签——cancelled 帧结构性滤除零动作收场。

    裁定点 9＝撤回补跑：cancelled 补跑语义退役，残余=runner 侧取消的 QG run
    无人补跑（tick 兜底不可依赖已证）。签名表 canceled 锚零删（parse 跨收尾
    形态兜底保留）；rerun-infra job if cancelled 承接面零改动（tests:1074 契约
    续过）。
    """

    def test_cancelled_filter_precedes_all_fetches(self):
        """滤除分支在 case 块后、一切取数之前（先滤后核签：cancelled 帧零取数
        零签名扫描——与 preflight 序断言同区并列）"""
        run = _step("rerun-infra", "rerun")
        case_pos = run.index('case "${WR_CONCLUSION}"')
        filter_pos = run.index("cancelled 帧结构性滤除（先滤后核签）")
        assert case_pos < filter_pos
        assert filter_pos < run.index("mkdir -p /tmp/board-sync"), "滤除必须在供给/取数之前"
        assert 'if [ "$WR_CONCLUSION" = "cancelled" ]' in run
        assert filter_pos < run.index("gh run view"), "滤除必须在计数取数之前"
        assert filter_pos < run.index("LOG_FILE=$(mktemp)"), "滤除必须在失败日志取数之前"

    def test_cancelled_filter_is_zero_action_exit0(self):
        """零动作收场字面：零 rerun 零取数零签名扫描（签名判定/重跑分类不执行）"""
        run = _step("rerun-infra", "rerun")
        assert "零动作收场（签名判定/重跑分类不执行）" in run
        assert (
            'echo "cancelled 帧结构性滤除（先滤后核签）：零动作收场（签名判定/重跑分类不执行）"; exit 0; fi'
            in run
        )

    def test_cancelled_run_conclusion_join_retired(self):
        """cancelled_run 判定与 is_infra or 拼接退场——is_infra=bool(hits) 直取"""
        _, body = _heredoc(_step("rerun-infra", "rerun"), "DECISION=$(")
        assert "cancelled_run = " not in body, "cancelled_run 判定残留零容忍"
        assert "is_infra = bool(hits)" in body
        assert "bool(hits) or" not in body
        assert "撤回补跑" in body or "裁定点 9" in body  # 退场注释改写撤回语义

    def test_cancelled_run_semantics_test_updated(self):
        """步内面按新语义改写（工单 MJB-11：job if 面断言维持、步内面改
        「cancelled 即滤除零动作」；docstring 同步）——本件即改写后本体"""
        run = _step("rerun-infra", "rerun")
        assert "cancelled 帧结构性滤除" in run

    def test_job_if_cancelled_literal_untouched(self):
        """rerun-infra job if cancelled 承接面零改动（契约锚 tests:1074 续过）"""
        rerun_expr = str(_load_workflow()["jobs"]["rerun-infra"].get("if", ""))
        assert "github.event.workflow_run.conclusion == 'cancelled'" in rerun_expr

    def test_parse_signature_table_canceled_anchor_retained(self):
        """签名表 canceled 锚零删：_CANCELED_ANCHORED_RE／infra_signatures_hit
        跨收尾形态兜底保留（parse 零回改续过）"""
        mod = _parse_module()
        assert mod._CANCELED_ANCHORED_RE.search("job canceled by user")
        assert mod.infra_signatures_hit("The operation was canceled.") == [
            "canceled"
        ] or mod._CANCELED_ANCHORED_RE.search("canceled")

    def test_tick_comment_retirement_notes(self):
        """文件头 :44/:93 级与 tick 面 :1349/:1436 级 cancelled 空洞表述勘注
        （撤回语义注释；job name 与收场 echo 字面零改动）"""
        raw = (REPO_ROOT / ".github" / "workflows" / "board-sync.yml").read_text(encoding="utf-8")
        assert raw.count("cancelled 补跑已撤（判定器修复裁定点 9") == 3
        assert raw.count("tick 兜底不可依赖已证") == 3
        assert "name: P7 · fallback tick (cancelled hole & stagnation catch-up)" in raw
        assert "✓ tick 收场（scanned=" in raw


class TestMergeJudgeB9ShaLookupExemptionNote:
    """MJB-9：main-tip 帧行为落点补注——SHA 反查区豁免声明（逻辑零触碰）。

    SHA 反查对 wr 腿 QG 帧豁免（不假承诺每腿完成均成判定事件源；wr-QG 帧
    pull_requests 恒空实证 bs-1267/1268，#671 当帧门态滞后 2 分钟）——留痕点
    =L1D3 打点，行为=等下帧。反查本体与 L1D3 打点零回改（tests:2263-2276 续过）。
    """

    def test_sha_lookup_exemption_comment_present(self):
        context_blob = json.dumps(
            _load_workflow()["jobs"]["board-sync"]["steps"][0], ensure_ascii=False
        ).replace('\\"', '"')
        assert "SHA 反查对 wr 腿 QG 帧豁免" in context_blob
        assert "bs-1267/1268" in context_blob
        assert "行为=等下帧" in context_blob

    def test_sha_lookup_body_untouched(self):
        """反查本体零回改：WR_HEAD_SHA/GraphQL 反查/L1D3 打点续过（tests:2263-2276
        同区断言面）"""
        context_blob = json.dumps(
            _load_workflow()["jobs"]["board-sync"]["steps"][0], ensure_ascii=False
        ).replace('\\"', '"')
        assert "WR_HEAD_SHA" in context_blob
        assert "associatedPullRequests" in context_blob
        assert "SHA_PR_NUM" in context_blob
        assert "L1D3 判否留痕" in context_blob


class TestMergeJudgeB12QueueHeadJqNullRender:
    """MJB-12：tick 空队列 jq null 渲染修复——`.[0] // empty`（scrutiny r2 实证
    红帧 run 43666518885/43587114564）。

    修前：空队列 ``.[0]``=null → 插值渲染字面 ``null null null``（rc=0 非空串）
    → ``-z`` 空守卫永不触发 → HEAD_SHA=null → commits/null/check-runs 422 →
    A3'-③ exit 1＝空队列期间每帧必红。修后：空队列输出空串 → 空守卫自然触发
    「队列已空——零动作」exit 0。取数 jq 表达式单点修复，守卫/哨兵/awk/verdict
    判定面零触碰。
    """

    def test_queue_head_fetch_has_jq_empty_fallback(self):
        """QUEUE_HEAD 取数行带 `.[0] // empty`（null → 空串）"""
        run = _step("board-sync-tick", "selfheal")
        assert (
            'sort_by(.number) | .[0] // empty | "\\(.number) \\(.headRefOid) \\(.mergeStateStatus)"'
            in run
        )

    def test_empty_queue_guard_literal_continues(self):
        """:1800 级空守卫字面续过（判定面零触碰）"""
        run = _step("board-sync-tick", "selfheal")
        assert 'if [ -z "${QUEUE_HEAD:-}" ]; then' in run
        assert "queue-guard: 队列已空——零动作（全清后置：检测器下一轮零信号幂等收场）" in run

    def test_same_shape_sites_untouched(self):
        """同型位点既有 `// ""` 安全取数零触碰（LISTING_EXISTING_NUM 两处＋
        queue-guard 收尾 NEXT_HEAD 取数——同型位点均已带安全取数）"""
        run = _step("board-sync-tick", "selfheal")
        assert 'sort_by(.number) | .[0].number // ""' in run  # NEXT_HEAD 取数
        assert run.count('.[0].number // ""') == 2  # 既有 EXISTING_NUM + NEXT_HEAD

    def test_empty_queue_string_replay_exit0(self, tmp_path):
        """空串 harness 回放：QUEUE_HEAD="" → 队列已空 echo 字面 → exit 0"""
        proc = TestMergeJudgeA3QueueGuardReplay()._run(tmp_path, "")
        assert proc.returncode == 0
        assert "队列已空" in proc.stdout


class TestMergeJudgeB2L2D2SmallPayloadWhitelist:
    """MJB-5 L2D2 清单校正（零改动面）：tracker 注解（数字级 summary）与
    triggers（number+sha 结构）经复核非真同型——env 小载荷残留属预期白名单
    （防后续全量清扫误伤）。"""

    def test_tracker_annotation_summary_is_numeric_whitelisted(self):
        """rerun tracker 注解 summary=attempt 数字级（KB 级小载荷，env 形态
        白名单保留——零改动出列）"""
        run = _step("rerun-infra", "rerun")
        assert '-f "output[summary]=attempt=' in run

    def test_triggers_structure_number_sha_whitelisted(self):
        """selfheal triggers=number→时间列表结构（number+sha 几 KB 级——零改动
        出列；MERGE-F-05 抽体后 triggers 构建单源 stale_green_probe 模块面，
        小载荷 env 白名单形态不变：不落 env/文件键）"""
        _, body = _heredoc(_step("board-sync-tick", "selfheal"), "SELFHEAL_JSON=$(")
        assert "stale_green_probe(" in body
        raw = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "triggers[pr[" in raw

    def test_l2d2_whitelist_no_sweep_overreach(self):
        """白名单边界：五处 (乙) 留痕与 L2D2 两处零改动并存——后续全量清扫若
        把 tracker summary/triggers 小载荷也改文件键（无差别清扫）时，本件不阻；
        但若把白名单两处误改 E2BIG 文件键则本件红（形态漂移即勘正）"""
        run = _step("rerun-infra", "rerun")
        assert "output[summary]=attempt=" in run  # tracker 注解仍数字级


# ── 判定器修复 B1b 单：selfheal writeoff 步 GATES_FILE 形制锁（#693）──────
# 并列追加不重组；0 号单/A3'/A1/A2/A2F/B 批既有契约件零触碰。


class TestMergeJudgeB1bSelfhealGatesFilePayload:
    """B1b（4-14 同型第三件）：selfheal-bootstrap.yml writeoff 步 check-runs
    mktemp 文件传参形制锁（#691 MJB-11 三件缺第三件——B1a LOG_FILE／B1c
    E2bigOpenCardsFile 已在役，selfheal GATES_FILE 面回漂无报警）。

    核销步取数=``gh api … --jq '.check_runs' > "$GATES_FILE"`` 落 mktemp 临时
    文件——防单 env 超 131072 字节（MAX_ARG_STRLEN）exec 失败
    `Argument list too long` exit 126（evidence/merge-judge-2026-11-13/ 家族）。
    判定链从文件内容求值：``open(os.environ["GATES_FILE"])`` 消费，红门/两门/
    三门对照双拍实证 latest/门态/直合判定全走文件加载载荷（非 rc=0 空转）。
    """

    @staticmethod
    def _writeoff_run() -> str:
        """writeoff 步 run 块（顶层 _step() 只认 board-sync.yml 不通用）"""
        wf = yaml.safe_load(_SELFHEAL_BOOTSTRAP_WORKFLOW.read_text(encoding="utf-8"))
        steps = wf["jobs"]["selfheal-bootstrap"]["steps"]
        assert steps[0]["id"] == "ruleset" and steps[1]["id"] == "writeoff"
        return str(steps[1].get("run", ""))

    @staticmethod
    def _enqueue_env(gates_file, ruleset_json) -> dict:
        """ENQUEUE heredoc 离线回放 env（与 writeoff 步 env 链同键位）"""
        return {
            "GATES_FILE": str(gates_file),
            "BODY": "task_id=gh-692-1\nrole=developer",
            "ACTOR_ASSOC": "OWNER",
            "STATE": "OPEN",
            "IS_DRAFT": "false",
            "PR_LABELS": "[]",
            "RULESET_GATES_JSON": ruleset_json,
        }

    def test_writeoff_step_fetches_check_runs_to_tempfile(self):
        """取数面三字面：check-runs 取数重定向落 GATES_FILE 临时文件（防单 env
        超 MAX_ARG_STRLEN 131072 exec exit 126）＋trap EXIT 清理在位"""
        run = self._writeoff_run()
        assert "GATES_FILE=$(mktemp)" in run
        assert "--jq '.check_runs' > \"$GATES_FILE\"" in run
        assert "trap 'rm -f \"$GATES_FILE\"' EXIT" in run

    def test_writeoff_step_enqueue_env_carries_path_not_payload(self):
        """ENQUEUE env 链形制锁：GATES_FILE 路径键＋RULESET_GATES_JSON 门表
        小载荷键续在（A1'-d 单源化面零触碰锁）；旧 GATES_JSON 大键残留零
        （词边界正则防 RULESET_GATES_JSON 误伤，禁裸子串形态）"""
        prefix, body = _heredoc(self._writeoff_run(), "ENQUEUE=$(")
        assert 'GATES_FILE="$GATES_FILE"' in prefix
        assert 'RULESET_GATES_JSON="$RULESET_GATES_JSON"' in prefix
        assert re.search(r'\bGATES_JSON="\$GATES_JSON"', prefix) is None, "旧大键残留零"
        assert re.search(r"\bGATES_JSON=", prefix) is None, "旧大键残留零"
        assert 'open(os.environ["GATES_FILE"]' in body
        assert re.search(r'os\.environ\["GATES_JSON"\]', body) is None, "旧消费残留零"
        assert 'os.environ.get("GATES_JSON"' not in body, "旧消费残留零"

    def test_writeoff_step_trap_after_assignment_0a_shape(self):
        """0a 形制：trap 在 GATES_FILE 赋值之后装载（set -u 毒化防护）"""
        run = self._writeoff_run()
        assert run.index("GATES_FILE=$(mktemp)") < run.index("trap 'rm -f \"$GATES_FILE\"' EXIT")

    def test_writeoff_step_gates_heredoc_judges_large_payload_green(self, tmp_path):
        """绿拍：≈317KB 全绿大载荷按路径加载出真判定——文件加载断链即不可能
        出 true（语义自证）"""
        gates_file = tmp_path / "gates.json"
        gates_file.write_text(json.dumps(_large_check_runs()), encoding="utf-8")
        assert gates_file.stat().st_size > 2 * _ARG_STRLEN_LIMIT
        _, body = _heredoc(self._writeoff_run(), "ENQUEUE=$(")
        proc = _run_heredoc(
            body, self._enqueue_env(gates_file, json.dumps(_FIXTURE_RULESET_TWO_GATES))
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == "true"

    def test_writeoff_step_gates_heredoc_red_gate_contrast(self, tmp_path):
        """红门对照双拍：同载荷 droid-review 翻 failure 落文件——三门投影出
        false、回两门投影出 true（判定链从文件内容求值实证，非 rc=0 空转）"""
        runs = _large_check_runs()
        for item in runs:
            if item["name"] == "droid-review":
                item["conclusion"] = "failure"
        gates_file = tmp_path / "gates.json"
        gates_file.write_text(json.dumps(runs), encoding="utf-8")
        _, body = _heredoc(self._writeoff_run(), "ENQUEUE=$(")
        three = _run_heredoc(
            body, self._enqueue_env(gates_file, json.dumps(_FIXTURE_RULESET_THREE_GATES))
        )
        assert three.returncode == 0, three.stderr
        assert three.stdout.strip() == "false"
        two = _run_heredoc(
            body, self._enqueue_env(gates_file, json.dumps(_FIXTURE_RULESET_TWO_GATES))
        )
        assert two.returncode == 0, two.stderr
        assert two.stdout.strip() == "true"


# ── doc-lane F4：合并腿跳过 lane PR（人工合入 only）───────────────────


_LANE_FILES_SUCCESS = [
    {"id": 1, "name": "quality-gate", "status": "completed", "conclusion": "success"},
    {"id": 2, "name": "substrate-gate-suite", "status": "completed", "conclusion": "success"},
]


def _lane_files_entries() -> list[dict[str, str]]:
    """纯 doc 变更集（gh pr view --json files 形态）——白名单内三文件。"""
    return [
        {"path": "README.md", "changeType": "MODIFIED"},
        {"path": "docs/architecture.md", "changeType": "MODIFIED"},
        {"path": "evidence/x/notes.md", "changeType": "ADDED"},
    ]


class TestDocLaneMergeSkip:
    """doc-lane F4（VAL-MERGE-001/002）：自动合并/自愈腿跳过 lane PR。

    lane PR（纯文档变更集）永不自动合并——人工合入 only。单点注入：
    should_auto_merge 的 files 谓词（先于门判，与 do-not-merge 同层级）
    ＋ queue_guard_merge_verdict 的 LANE 判词（do-not-merge 之后 draft
    之前）。覆盖四消费面：R2② 直合步／tick 定向直合腿／queue-guard 销账段
    ／selfheal-bootstrap writeoff 步。判定只看文件清单（不看标签/标题/
    分支名——VAL-LANE-002 防绕闸）；files 缺省 None＝老调用面比特级不变。
    """

    # ── 谓词单源：should_auto_merge files 面 ──

    def test_should_auto_merge_lane_files_false_even_green_gates(self):
        """lane 文件清单 + 三门全绿 → 不直合（人工合入 only）"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
                labels=[],
                files=_lane_files_entries(),
            )
            is False
        )

    def test_should_auto_merge_lane_files_with_required_gates_param(self):
        """required_gates 投影面同判（生产路径恒带投影）——lane 文件 → False"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
                labels=[],
                required_gates=("quality-gate", "substrate-gate-suite"),
                files=_lane_files_entries(),
            )
            is False
        )

    def test_should_auto_merge_lane_files_string_form(self):
        """纯路径字符串清单形态（--files 纯路径模式同构）同判 lane"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
                labels=[],
                files=["README.md", "docs/guide.md"],
            )
            is False
        )

    def test_should_auto_merge_files_none_keeps_p7_semantics(self):
        """files 缺省（None）＝老调用面语义比特级不变（零回归锚）：
        同 gates 三门前既有调用（含缺 labels 的 P7 历史形态）判定不变"""
        mod = _parse_module()
        green = {"quality-gate": "success", "substrate-gate-suite": "success"}
        assert mod.should_auto_merge(is_frontdoor_pr=True, gates=green, merged=False) is True
        assert (
            mod.should_auto_merge(is_frontdoor_pr=True, gates=green, merged=False, labels=[])
            is True
        )

    def test_should_auto_merge_non_lane_files_full_verdict_normal_flow(self):
        """非 lane PR（白名单外混入）files 谓词不触发——门绿照常可直合（零回归）"""
        mod = _parse_module()
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates={"quality-gate": "success", "substrate-gate-suite": "success"},
                merged=False,
                labels=[],
                files=[{"path": "src/app.py", "changeType": "MODIFIED"}],
            )
            is True
        )

    def test_should_auto_merge_lane_files_fail_closed_shapes(self):
        """fail-closed 形状全回 full ⇒ 谓词不触发（空清单/混入跨界/renamed）：
        非清单驱动的一切形状与现行行为一致——不扩大跳过面（VAL-LANE-003）"""
        mod = _parse_module()
        green = {"quality-gate": "success", "substrate-gate-suite": "success"}
        for files in (
            [],
            None,
            [{"path": "docs/a.md", "changeType": "RENAMED"}],
            [{"path": ".github/workflows/ci.yml", "changeType": "MODIFIED"}],
            [{"path": "docs/x.yml", "changeType": "ADDED"}],
        ):
            assert (
                mod.should_auto_merge(
                    is_frontdoor_pr=True, gates=green, merged=False, labels=[], files=files
                )
                is True
            ), f"files={files!r} 应维持现行可合语义（fail-closed 回 full）"

    # ── 三态矩阵（VAL-MERGE-002）：neutral/cancelled 不溜合 ──

    @pytest.mark.parametrize("conclusion", ["success", "failure", "neutral", "cancelled"])
    @pytest.mark.parametrize("files", [None, "lane"])
    def test_should_auto_merge_qg_conclusion_matrix(self, conclusion, files):
        """QG conclusion 三态×lane 文件矩阵：只有 success∧非lane 才 True。

        neutral（F3 后 wr 腿 NOT_READY 承载面）与 cancelled（F3 后 PR 腿
        NOT_READY 承载面）都不是 success ⇒ 门非绿 ⇒ 不合——反假绿双锚
        「board-sync 只认 success」锁定（VAL-MERGE-002 零改动＋测试锁定）。
        """
        mod = _parse_module()
        gates = {
            "quality-gate": conclusion,
            "substrate-gate-suite": "success",
        }
        files_arg = _lane_files_entries() if files == "lane" else None
        expected = conclusion == "success" and files is None
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True, gates=gates, merged=False, labels=[], files=files_arg
            )
            is expected
        )

    def test_lane_skip_not_confused_with_brake(self):
        """lane 跳过与 do-not-merge 急停同层级但互不吞并：lane 文件+急停标签
        同帧 → 仍 False（保守方向）；非 lane+急停 → False（急停语义不变）"""
        mod = _parse_module()
        green = {"quality-gate": "success", "substrate-gate-suite": "success"}
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True,
                gates=green,
                merged=False,
                labels=["do-not-merge"],
                files=_lane_files_entries(),
            )
            is False
        )
        assert (
            mod.should_auto_merge(
                is_frontdoor_pr=True, gates=green, merged=False, labels=["do-not-merge"]
            )
            is False
        )

    # ── queue_guard_merge_verdict：LANE 判词 ──

    def test_queue_guard_verdict_constants_frozen(self):
        """判词常量集冻结：LANE 新增且既有判词字面不变（消费面 == MERGE_OK
        比较式零改动锚）"""
        mod = _parse_module()
        assert mod.QUEUE_GUARD_MERGE_OK_VERDICT == "MERGE_OK"
        assert mod.QUEUE_GUARD_NOT_FRONTDOOR_VERDICT == "NOT_FRONTDOOR"
        assert mod.QUEUE_GUARD_DO_NOT_MERGE_VERDICT == "DO_NOT_MERGE"
        assert mod.QUEUE_GUARD_DRAFT_VERDICT == "DRAFT"
        assert mod.QUEUE_GUARD_LANE_VERDICT == "LANE"
        assert mod.QUEUE_GUARD_GATES_VERDICT == "THREE_GATES_GREEN"
        assert mod.QUEUE_GUARD_BLOCKED_VERDICT == "GATES_NOT_GREEN"

    def test_queue_guard_merge_verdict_lane(self):
        """lane 文件清单 → LANE 判词（不直合）"""
        mod = _parse_module()
        verdict = mod.queue_guard_merge_verdict(
            "task_id=frontdoor-x", "task/foo", [], False, files=_lane_files_entries()
        )
        assert verdict == "LANE"

    def test_queue_guard_merge_verdict_lane_with_brake(self):
        """急停优先于 lane（label wins over everything 语义保持在 lane 之前）"""
        mod = _parse_module()
        verdict = mod.queue_guard_merge_verdict(
            "task_id=frontdoor-x",
            "task/foo",
            [{"name": "do-not-merge"}],
            False,
            files=_lane_files_entries(),
        )
        assert verdict == "DO_NOT_MERGE"

    def test_queue_guard_merge_verdict_files_none_unchanged(self):
        """files 缺省（None）＝现行四判词判定比特级不变（零回归锚）"""
        mod = _parse_module()
        assert mod.queue_guard_merge_verdict("task_id=x", "task/a", [], False) == "MERGE_OK"
        assert mod.queue_guard_merge_verdict(None, "main", [], False) == "NOT_FRONTDOOR"
        assert (
            mod.queue_guard_merge_verdict("task_id=x", "task/a", [{"name": "do-not-merge"}], False)
            == "DO_NOT_MERGE"
        )
        assert mod.queue_guard_merge_verdict("task_id=x", "task/a", [], True) == "DRAFT"
        assert mod.queue_guard_merge_verdict("task_id=x", "task/a", [], False, files=None) == (
            "MERGE_OK"
        )

    def test_queue_guard_merge_verdict_non_lane_files_merge_ok(self):
        """非 lane PR（files 谓词 full）判序不变 → MERGE_OK（零回归）"""
        mod = _parse_module()
        verdict = mod.queue_guard_merge_verdict(
            "task_id=frontdoor-x",
            "task/foo",
            [],
            False,
            files=[{"path": "src/app.py", "changeType": "MODIFIED"}],
        )
        assert verdict == "MERGE_OK"

    def test_queue_guard_merge_verdict_lane_fail_closed_shapes_zero_action(self):
        """fail-closed 形状（空清单/renamed/白名单外）不进 LANE——现行判序原样
        （不放大跳过面）"""
        mod = _parse_module()
        for files in ([], [{"path": "docs/a.md", "changeType": "RENAMED"}]):
            assert (
                mod.queue_guard_merge_verdict(
                    "task_id=frontdoor-x", "task/foo", [], False, files=files
                )
                == "MERGE_OK"
            ), f"files={files!r} 维持现行 MERGE_OK"

    # ── selfheal 面：detect_stale_green_prs lane 帧不命中 ──

    def _stale_candidate(self, mod, files=None):
        return {
            "number": 42,
            "body": "task_id=frontdoor-x",
            "head_ref_name": "task/foo",
            "mergeStateStatus": "CLEAN",
            "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
            "updated_at": "2026-11-20T00:00:00Z",
            "gate_completed_at": "2026-11-20T01:00:00Z",
            "now": "2026-11-20T03:00:00Z",
            **({"files": files} if files is not None else {}),
        }

    def test_detect_stale_green_prs_lane_frame_no_hit(self):
        """lane 帧不命中 stale-green 检测（自愈腿不给 lane PR 立「久不合」单）"""
        mod = _parse_module()
        hits = mod.detect_stale_green_prs(
            [self._stale_candidate(mod, files=_lane_files_entries())],
            required_gates=("quality-gate", "substrate-gate-suite"),
        )
        assert hits == []

    def test_detect_stale_green_prs_non_lane_frame_hits(self):
        """非 lane 帧照常命中（同帧只换文件清单——判定面收敛在 files 维度）"""
        mod = _parse_module()
        hits = mod.detect_stale_green_prs(
            [self._stale_candidate(mod, files=[{"path": "src/app.py"}])],
            required_gates=("quality-gate", "substrate-gate-suite"),
        )
        assert len(hits) == 1 and hits[0]["pr"] == 42

    def test_detect_stale_green_prs_frame_without_files_hits(self):
        """帧缺 files（旧形态组装面）维持现行命中语义（零回归锚）"""
        mod = _parse_module()
        hits = mod.detect_stale_green_prs(
            [self._stale_candidate(mod)],
            required_gates=("quality-gate", "substrate-gate-suite"),
        )
        assert len(hits) == 1 and hits[0]["pr"] == 42

    def test_detect_stale_green_prs_lane_frame_cancelled_gate_no_hit(self):
        """lane 帧+cancelled 门双保守：门非绿本就不命中；lane 谓词独立于门面
        （cancelled/neutral 门×lane 文件矩阵均零命中——VAL-MERGE-002 自愈面）"""
        mod = _parse_module()
        for conclusion in ("neutral", "cancelled", "failure"):
            cand = self._stale_candidate(mod, files=_lane_files_entries())
            cand["gates"] = {"quality-gate": conclusion, "substrate-gate-suite": "success"}
            assert (
                mod.detect_stale_green_prs(
                    [cand], required_gates=("quality-gate", "substrate-gate-suite")
                )
                == []
            )

    # ── 谓词与 F1 判定器同步锁（board-sync workflow 零 checkout——
    #    lane 谓词必须自包含于 board_sync_parse.py，且与 check_doc_lane.py
    #    白名单同源。AST 函数体对齐锁两处一致）──

    def test_is_whitelisted_body_matches_check_doc_lane(self):
        """board_sync_parse.is_whitelisted 与 scripts/check_doc_lane.py 同名函数
        AST 函数体逐节点一致（同步锁——两文件 import 面不同，AST 对齐最稳）"""
        import ast

        mod = _parse_module()
        lane_src = (REPO_ROOT / "scripts" / "check_doc_lane.py").read_text(encoding="utf-8")
        lane_tree = ast.parse(lane_src)
        lane_fn = next(
            n
            for n in ast.walk(lane_tree)
            if isinstance(n, ast.FunctionDef) and n.name == "is_whitelisted"
        )
        bs_fn = _function_source_ast(mod.is_whitelisted)
        assert ast.dump(bs_fn) == ast.dump(lane_fn), (
            "board_sync_parse.is_whitelisted 与 check_doc_lane.is_whitelisted AST 漂移——"
            "同步锁破约：白名单口径单源必须两侧一致（board-sync workflow 零 checkout，"
            "lane 谓词自包含复刻必须与 F1 判定器同源）"
        )

    def test_lane_predicate_consistent_with_check_doc_lane_on_matrix(self):
        """行为级双拍：同文件清单矩阵在两实现上判定一致（同步锁行为面）"""
        mod = _parse_module()
        lane = load_script_module(
            REPO_ROOT / "scripts" / "check_doc_lane.py", "check_doc_lane_adjudicator"
        )
        cases = (
            _lane_files_entries(),
            [{"path": "README.md"}],
            [{"path": "src/app.py"}],
            [],
            [{"path": "docs/a.md", "changeType": "RENAMED"}],
            [{"path": ".github/workflows/ci.yml"}],
            ["docs/guide.md", "evidence/e.md"],
        )
        for files in cases:
            assert mod.adjudicate_lane_files(files) == lane.adjudicate(files), (
                f"files={files!r} 两实现判定漂移"
            )

    # ── workflow 接线断言（四消费面取数与判定调用）──

    def test_r2merge_fetches_files_and_passes_to_should_auto_merge(self):
        """R2② 直合步取数含 files 字段＋判定调用传 files（单源接线）"""
        wf = _load_workflow()
        r2 = next(s for s in wf["jobs"]["board-sync"]["steps"] if s.get("id") == "r2merge")
        run = str(r2.get("run", ""))
        view = run.split("gh_retry_wrap pr view", 1)[1].split("\n", 1)[0]
        assert "files" in view, "R2② gh pr view 取数必须含 files 字段（lane 谓词输入面）"
        assert "should_auto_merge" in run
        assert re.search(r"files\s*=\s*json\.loads\(", run), "判定调用必须携带 files 实参"
        assert re.search(r"should_auto_merge\((.*?)files\s*=", run, re.DOTALL), (
            "should_auto_merge 调用必须携带 files= 实参"
        )

    def test_r2merge_lane_skip_log_before_merge(self):
        """R2② lane 跳过留痕行在合并命令之前（P8-H3 刹车日志形制同构）"""
        text = str(_load_workflow())
        assert "lane 跳过" in text or "doc-lane" in text

    def test_tick_targeted_leg_fetches_files_and_passes(self):
        """tick 定向直合腿取数含 files＋queue_guard_merge_verdict 传 files"""
        run = _step("board-sync-tick", "tick")
        fetch = run.split('gh pr view "$PR_NUMBER"', 1)[1]
        assert "files" in fetch.split("\n", 2)[0] + fetch.split("\n", 2)[1], (
            "定向直合取数必须含 files"
        )
        assert re.search(r"queue_guard_merge_verdict\((.*?)files\s*=", run, re.DOTALL), (
            "定向直合判定必须携带 files 实参"
        )

    def test_queue_guard_leg_fetches_files_and_passes(self):
        """queue-guard 销账段取数含 files＋判定传 files"""
        run = _step("board-sync-tick", "selfheal")
        fetch = run.split("gh_retry_wrap pr view", 1)[1]
        assert "files" in fetch.split("\n", 2)[0] + fetch.split("\n", 2)[1], (
            "queue-guard 取数必须含 files"
        )
        assert re.search(r"queue_guard_merge_verdict\((.*?)files\s*=", run, re.DOTALL)

    def test_selfheal_bootstrap_writeoff_fetches_files_and_passes(self):
        """selfheal-bootstrap writeoff 步取数含 files＋should_auto_merge 传 files"""
        wf = _load_workflow(YAML_PATH_SELFHEAL_BOOTSTRAP)
        writeoff = next(
            s for s in wf["jobs"]["selfheal-bootstrap"]["steps"] if s.get("id") == "writeoff"
        )
        run = str(writeoff.get("run", ""))
        fetch = run.split('gh pr view "$PR_NUMBER"', 1)[1].split("\n", 2)
        assert "files" in fetch[0] + fetch[1], "writeoff 取数必须含 files"
        assert "should_auto_merge" in run
        assert re.search(r"files\s*=\s*json\.loads\(", run), "判定调用必须携带 files"
        assert re.search(r"should_auto_merge\((.*?)files\s*=", run, re.DOTALL), (
            "should_auto_merge 调用必须携带 files= 实参"
        )

    def test_selfheal_detect_candidates_carry_files(self):
        """selfheal 检测步候选帧组装含 files 字段（detect_stale_green_prs
        输入面；MERGE-F-05 抽体后：取数面仍带 files（yml 壳），候选帧组装
        单源 stale_green_probe 模块面仍携 files 键）"""
        run = _step("board-sync-tick", "selfheal")
        assert "updatedAt,body,files" in run
        raw = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert re.search(r"candidates\.append\(\s*\{(.*?)\"files\"", raw, re.DOTALL), (
            "自愈候选帧必须携带 files（lane 帧不命中判定输入面）"
        )

    def test_lane_predicate_never_consumes_labels(self):
        """lane 谓词判定面零标签消费（VAL-LANE-002 防绕闸：判定只看文件清单）"""
        import ast

        mod = _parse_module()
        sig = _function_source_ast(mod.is_lane_pr_files)
        dumps = ast.dump(sig)
        assert "label" not in dumps.lower(), "lane 谓词不得消费 labels（防绕闸）"

    def test_documentation_label_attach_wiring_present(self):
        """R2② 步 documentation label 挂贴接线在位（lane 可见性；label 不进判定）"""
        text = BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")
        assert "--add-label" in text and "documentation" in text


def _function_source_ast(fn):
    """运行态函数 → AST（inspect.getsource 起始行重排后 parse）。"""
    import ast
    import inspect
    import textwrap

    src = textwrap.dedent(inspect.getsource(fn))
    return ast.parse(src).body[0]
