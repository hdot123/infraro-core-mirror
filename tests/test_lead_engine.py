"""班长制两段式引擎件契约测试（lead-engine-scripts，VAL-PIPE-006 / VAL-PIPE-008）。

锁四个面（对齐 mission architecture.md §2.2/§2.3 与 validation-contract）：

1. prepare_lead.sh 文本契约（VAL-PIPE-008 备料面）：merge-base 全量 diff 生成、
   PR 描述与已有评论采集、redact_secrets 复用、大 diff 护栏（字节上限+截断标记）、
   GITHUB_TOKEN 硬护栏（缺 token 短路不误红、有 token 缺失文件 fail-closed）。
2. run_lead.sh / run_validator.sh 单会话纪律（VAL-PIPE-008）：轮数封顶
   （LEAD_MAX_TURNS=100 / VALIDATOR_MAX_TURNS=40）、软超时（timeout−400s 公式）、
   心跳、lead-terminated.reason sentinel 存在即作废 findings、exit 137 重试一次
   （哨兵守卫）、enabled-tools 白名单含 Task 且无发帖工具、validator 环境
   剥 GITHUB_TOKEN、同模型（BYOM_MODEL 单一真源）新会话。
3. e2e 行为锚（fake droid 桩，与分片时代 test_shard_bounded_exit 同款手法）：
   吊死 → soft_timeout 遗书 + fail-closed；正常收敛 → review_candidates.json
   结构合法；哨兵-恢复 → 产物不采信；137 → 恰好重试一次；validator 环境
   运行时无 GITHUB_TOKEN（fake droid 落盘自身 environ 证明）。
4. adapt_validated.py 映射矩阵（VAL-PIPE-006，真实样例 JSON 驱动）：
   approved→findings{severity,file,line,message}；severity 从 body [Px] 前缀
   解析（P0-P3）；[security] 标签保留在 message；rejected/未知 status 不进
   findings；非法前缀降级 P3+[suspect-prefix]；保序；损坏输入 fail-closed。

全部用例零网络依赖；e2e 用 FAKE_DROID_CONFIG 驱动的桩二进制（不装 droid、
不消费 BYOM 凭证），与 test_droid_review_exit137_resilience.py 同一手法。
"""

import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from infra_core.engine.droid_review.pack_lead_diff import (
    PackError,
    _added_line_numbers,
    _cap_from_env,
    _fold_windows,
    _function_spans,
    _make_redactor,
    _max_containing_function_lines,
    _parse_diff,
    _render_block,
    _render_symbol_table,
    _serialize_marker,
    _truncate_to_cap,
    pack,
)
from tests.engine_sandbox_helpers import init_two_commit_repo, run_isolated_git

pytestmark = pytest.mark.integration

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review"
PREPARE_LEAD = ENGINE_DIR / "prepare_lead.sh"
RUN_LEAD = ENGINE_DIR / "run_lead.sh"
RUN_VALIDATOR = ENGINE_DIR / "run_validator.sh"
ADAPT_VALIDATED = ENGINE_DIR / "adapt_validated.py"
RECOVER_LEAD = ENGINE_DIR / "recover_lead_findings.sh"
PACK_LEAD_DIFF = ENGINE_DIR / "pack_lead_diff.py"

RUN_ID = "888001"
PR_NUMBER = "42"

CANDIDATES = {
    "version": 1,
    "meta": {
        "repository": "hdot123/infraro-core",
        "prNumber": 42,
        "headSha": "abc123",
        "baseRef": "main",
    },
    "comments": [
        {"path": "a.py", "body": "[P1] boundary check missing", "line": 3, "side": "RIGHT"},
    ],
    "reviewSummary": {"body": "one real defect found"},
}

VALIDATED = {
    "version": 1,
    "meta": {"repository": "hdot123/infraro-core", "prNumber": 42, "headSha": "abc123"},
    # 裁决完整性（round-5 P1）：results 条数必须等于候选条数（CANDIDATES 带 1
    # 条候选）。空候选 + 空 results 是干净 PR 合法态，有候选必须逐条裁决。
    "results": [
        {
            "status": "rejected",
            "candidate": CANDIDATES["comments"][0],
            "reason": "not reproducible in diff",
        }
    ],
    "reviewSummary": {"status": "approved", "body": "verified against full diff"},
}


# ════════════════════════════════════════════════════════════════════════
# Part A: prepare_lead.sh 文本契约
# ════════════════════════════════════════════════════════════════════════


class TestPrepareLeadContract:
    def setup_method(self):
        self.content = PREPARE_LEAD.read_text()

    def test_01_merge_base_full_diff(self):
        """merge-base 三辩证 diff 语义保持：编排层显式把 MERGE_BASE 注入
        helper（装填下沉后 diff 生成面在 pack_lead_diff.py，helpers 同样
        fail-closed 拒绝占位回退）。"""
        assert 'LEAD_MERGE_BASE="$MERGE_BASE"' in self.content
        assert "pack_lead_diff.py" in self.content
        assert "pack_lead_diff: LEAD_MERGE_BASE missing" in PACK_LEAD_DIFF.read_text()

    def test_02_github_token_hard_guard(self):
        """GITHUB_TOKEN 硬护栏：缺 token 短路（diff-only 继续，不误红）；有 token
        但 gh 采集失败 → fail-closed（防无描述静默审）。"""
        next(
            line
            for line in self.content.splitlines()
            if "GITHUB_TOKEN" in line and line.strip().startswith("if ")
        )
        assert "exit 0" in self.content
        assert "::error::" in self.content and "exit 1" in self.content
        assert "gh api" in self.content

    def test_03_redact_reuse(self):
        assert "redact_secrets.sh" in self.content

    def test_04_large_diff_guardrail(self):
        """大 diff 护栏：字节上限 env 可调 + 超限截断标记落盘。装填逻辑下沉
        pack_lead_diff.py 后（T2 切口 1a），上限 env 的缺省值由 helper 单源
        提供，编排脚本仅消费该常量（两文件字面同值双锁防漂移）。"""
        assert "lead-diff-truncated.marker" in self.content
        assert 'LEAD_DIFF_MAX_BYTES="${LEAD_DIFF_MAX_BYTES:-2097152}"' in self.content
        assert "2097152" in PACK_LEAD_DIFF.read_text()

    def test_05_output_artifacts(self):
        assert "lead-pr-context.md" in self.content
        assert "lead-comments.json" in self.content
        assert "lead-full.diff" in self.content

    def test_06_exit_trap_cleans_raw_intermediates(self):
        """round-6 P1 源码契约：未脱敏 raw 中间件（.lead-full-raw.diff /
        .lead-comments-raw.json / .lead-comments-rows.jsonl / 新增面
        .lead-raw-changes.txt）必须挂 EXIT trap 清扫——脱敏失败/fail-closed
        退出路径不得把原文留共享 runner 工作区。"""
        assert "trap _cleanup_raw_intermediates EXIT" in self.content
        assert "_PREPARE_RAW_FILES=(" in self.content
        for raw in (
            ".lead-full-raw.diff",
            ".lead-comments-raw.json",
            ".lead-comments-rows.jsonl",
            ".lead-raw-changes.txt",
        ):
            assert raw in self.content, f"raw 中间件 {raw} 不在 trap 清单清单"

    def test_07_stub_mode_requires_explicit_opt_in(self):
        """round-8 P1 源码契约：diff-only 短路必须 LEAD_STUB_MODE=true 显式
        opt-in；GITHUB_ACTIONS=true + 空 token 恒 fail-closed（禁 CI 盲审）。
        override-record R#2 修订：守卫形态是 AND（双缺才缺）——文本面禁令
        （ban `-z && -z` 字面）自 R#2 起由行为面取代：AND 守卫的 CI 分支必须
        fail-closed（test_ci_env_empty_token_* 行为锁），桩分支必须显式
        LEAD_STUB_MODE（test_diff_only_mode_without_token 行为锁）。"""
        assert "LEAD_STUB_MODE" in self.content
        assert "GITHUB_ACTIONS" in self.content
        assert "blind review" in self.content
        # AND 守卫分支内：CI 面先 fail-closed，桩面才允许 diff-only 继续
        # （逐行扫：CI 分支的 exit 1 必须出现在 LEAD_STUB_MODE 判定行之前）
        lines = self.content.splitlines()
        guard_i = next(
            i
            for i, ln in enumerate(lines)
            if ln.strip().startswith('if [ -z "${GITHUB_TOKEN:-}" ]')
        )
        ci_i = stub_i = ci_exit_i = None
        for i in range(guard_i, min(guard_i + 20, len(lines))):
            stripped = lines[i].strip()
            if stripped.startswith('if [ "${GITHUB_ACTIONS:-}"'):
                ci_i = i
            elif stripped == "exit 1" and ci_i is not None and ci_exit_i is None:
                ci_exit_i = i
            elif stripped.startswith('if [ "${LEAD_STUB_MODE:-}"'):
                stub_i = i
                break
        assert ci_i is not None and stub_i is not None, "守卫分支结构缺失"
        assert ci_exit_i is not None and ci_i < ci_exit_i < stub_i, (
            "CI fail-closed 分支（含 exit 1）必须先于桩分支"
        )

    def test_08_token_guard_is_and_not_or(self):
        """override-record R#2（round-11 final blocking，PR #511 run
        41187086756 实弹）：token 守卫必须是 AND（双缺才缺）——workflow 备料步
        只注入 GH_TOKEN 单通道，旧 OR 判定把合法单 token CI 环境判缺失，
        每个 pass-1 在 prepare fail-closed、新管线对每个 PR 全灭。"""
        guard_lines = [
            ln.strip()
            for ln in self.content.splitlines()
            if "GITHUB_TOKEN" in ln and "GH_TOKEN" in ln and ln.strip().startswith("if ")
        ]
        assert guard_lines, "token 守卫 if 行缺失"
        assert any('] && [ -z "${GH_TOKEN:-}" ]' in ln for ln in guard_lines), (
            f"token 守卫必须是 AND（双缺才缺）形态：{guard_lines}"
        )
        assert not any("] || [" in ln for ln in guard_lines), (
            f"OR 形态（单 token 环境误杀）不得回流：{guard_lines}"
        )

    def test_09_merge_base_explicit_guard(self):
        """override-record R#1（round-11 P3 → PR #511 实弹转实害）：MERGE_BASE
        缺失显式 fail-closed，无 HEAD/BASE 占位回退（占位回退静默改变 diff
        边界，三辩证 diff 语义被破坏）。装填下沉后编排层（LEAD_MERGE_BASE
        注入）与 helper（空值 fail-closed、rev-range 语义）双层锁。"""
        assert "MERGE_BASE missing" in self.content
        assert 'LEAD_MERGE_BASE="$MERGE_BASE"' in self.content
        helper = PACK_LEAD_DIFF.read_text()
        assert 'f"{merge_base}...{head_ref}"' in helper, (
            "helper 的 diff 边界必须是显式注入的 merge-base 三辩证 range"
        )

    def test_10_docs_only_marker_single_source(self):
        """override-record R#7：docs-only 判定单一真源 = prepare 落
        lead-docs-only.marker，两段执行件消费标记跳过 LLM 会话。"""
        assert "lead-docs-only.marker" in self.content
        # 标记判定必须排除截断面（截断 diff 不能据此判 docs-only）
        assert "TRUNCATE_MARKER" in self.content

    def test_11_diff_generation_delegated_to_helper(self):
        """T2 切口 1a：diff 生成/装填/脱敏/截断全部下沉 pack_lead_diff.py；
        prepare_lead.sh 保持编排者（守卫/env log/docs-only）。禁残留形态：
        head -c 字节截断（diff 面已不存在；日志截断用 head -c 300 的错误
        日志面不受影响——以出现次数锁定，diff 截断形态是独立行）与 marker
        平铺写装填。"""
        assert "pack_lead_diff.py" in self.content
        truncation_lines = [
            ln for ln in self.content.splitlines() if "head -c" in ln and "| bash" in ln
        ]
        assert truncation_lines == [], f"head -c | redact 截断装填形态不得回流: {truncation_lines}"
        assert "truncated: true" not in self.content


# ════════════════════════════════════════════════════════════════════════
# Part B: run_lead.sh / run_validator.sh 单会话纪律文本契约（VAL-PIPE-008）
# ════════════════════════════════════════════════════════════════════════


def _code_lines(path: Path) -> str:
    return "\n".join(
        line for line in path.read_text().splitlines() if not line.strip().startswith("#")
    )


class TestRunLeadDiscipline:
    def setup_method(self):
        self.content = RUN_LEAD.read_text()

    def test_01_turn_cap_default_100(self):
        assert 'LEAD_MAX_TURNS="${LEAD_MAX_TURNS:-100}"' in self.content

    def test_02_soft_timeout_default_and_formula(self):
        assert 'LEAD_SOFT_TIMEOUT_SEC="${LEAD_SOFT_TIMEOUT_SEC:-2400}"' in self.content
        # validator 软超时默认 = timeout−400s 公式占位（VAL-PIPE-008）：
        # workflow 以 JOB_TIMEOUT_SEC-400 推导注入 LEAD_VALIDATOR_SOFT_TIMEOUT_SEC
        validator = RUN_VALIDATOR.read_text()
        assert (
            "LEAD_VALIDATOR_SOFT_TIMEOUT_SEC:-${LEAD_VALIDATOR_DEFAULT_SOFT_TIMEOUT_SEC:-2000}}"
            in validator
        )
        assert "JOB_TIMEOUT_SEC - 400" in validator

    def test_03_sentinel_filename(self):
        assert 'SENTINEL_FILE="lead-terminated.reason"' in self.content
        validator = RUN_VALIDATOR.read_text()
        assert 'SENTINEL_FILE="lead-terminated.reason"' in validator

    def test_04_heartbeat_log(self):
        assert 'HEARTBEAT_LOG="lead-heartbeat.log"' in self.content

    def test_05_exec137_retry_guarded_by_sentinel(self):
        """exit 137 重试一次且带「哨兵不存在」守卫（主动 kill 不进竞态重试）。"""
        retry_lines = [
            line
            for line in self.content.splitlines()
            if "-eq 137" in line and line.strip().startswith("if ")
        ]
        assert retry_lines, "137 重试条件行必须存在"
        for line in retry_lines:
            assert "SENTINEL_FILE" in line, f"137 重试条件缺哨兵守卫: {line}"

    def test_06_only_tools_whitelist_contains_task(self):
        """--only-tools 白名单含 Task（班长派子代理），单行形态可被 workflow 替换。"""
        lines = [
            line
            for line in self.content.splitlines()
            if "--only-tools" in line and not line.strip().startswith("#")
        ]
        assert lines, "droid exec 必须带 --only-tools 白名单"
        assert any("Task" in line for line in lines), "白名单必须含 Task"

    def test_07_whitelist_excludes_posting_tools(self):
        """VAL-PIPE-003（引擎面）：白名单不含任何评论/发帖类工具。"""
        lines = [
            line
            for line in self.content.splitlines()
            if "--only-tools" in line and not line.strip().startswith("#")
        ]
        assert lines
        banned = (
            "AddComment",
            "CreateIssue",
            "CreatePullRequest",
            "EditPR",
            "GithubAddIssueComment",
            "GithubCreatePullRequest",
            "GithubUpdateIssue",
            "ReplyComment",
            "SendMessage",
            "SubmitReview",
        )
        for line in lines:
            for tool in banned:
                assert tool not in line, f"白名单含发帖类工具 {tool}: {line}"

    def test_08_sentinel_forces_failure_before_recovery(self):
        """哨兵在案 → findings 不采信（强制失败优先），必须先于会话恢复调用。"""
        code = _code_lines(RUN_LEAD)
        sidx = code.find('if [ -f "$SENTINEL_FILE" ]')
        assert sidx != -1
        ridx = code.find('bash "$RECOVER_HELPER"')
        assert ridx != -1
        assert sidx < ridx, "哨兵强制失败必须先于会话恢复分支"

    def test_09_output_contract_review_candidates(self):
        assert "review_candidates.json" in self.content

    def test_10_session_recovery_uses_recover_lead(self):
        assert "recover_lead_findings.sh" in self.content

    def test_11_lead_session_not_resumed(self):
        """单会话纪律：lead exec 不得带 -s/--session-id 续会话。"""
        code = _code_lines(RUN_LEAD)
        exec_lines = [line for line in code.splitlines() if "droid exec" in line]
        assert exec_lines
        for line in exec_lines:
            assert " -s " not in line and "--session-id" not in line, line

    def test_12_turn_cap_validator_default_40(self):
        validator = RUN_VALIDATOR.read_text()
        assert 'VALIDATOR_MAX_TURNS="${VALIDATOR_MAX_TURNS:-40}"' in validator

    def test_12b_retry_shares_total_soft_budget(self):
        """override-record R#8（round-11 final blocking）：137 重试共享首轮
        起算的总预算——heartbeat_loop 必须带预算参数（第 3 参），重试块把
        剩余预算传入；预算耗尽不重试、fail-closed。两脚本同锁。"""
        for script, budget_var in (
            (RUN_LEAD, "LEAD_TOTAL_DEADLINE_EPOCH"),
            (RUN_VALIDATOR, "VALIDATOR_TOTAL_DEADLINE_EPOCH"),
        ):
            code = _code_lines(script)
            assert f"{budget_var}=$(( DROID_EXEC_START +" in code, (
                f"{script.name}: 缺总预算绝对上限（{budget_var}）"
            )
            assert 'heartbeat_loop "$DROID_PID" "$DROID_EXEC_START"\n' in code or (
                'heartbeat_loop "$DROID_PID" "$DROID_EXEC_START"' in code
            )
            assert 'budget_sec="${3:-' in code, f"{script.name}: 心跳预算未参数化"
            assert "RETRY_BUDGET_SEC=$(( " in code, f"{script.name}: 重试未计算剩余预算"
            assert "no retry budget" in code, f"{script.name}: 预算耗尽必须 fail-closed 不重试"

    def test_12c_docs_only_fast_path_skips_llm(self):
        """override-record R#7：docs-only 标记存在 → 两段执行件跳过 droid
        exec 直接产出合法空产物（零 LLM 会话）。"""
        for script, artifact in (
            (RUN_LEAD, "review_candidates.json"),
            (RUN_VALIDATOR, "review_validated.json"),
        ):
            code = _code_lines(script)
            marker_at = code.find("lead-docs-only.marker")
            assert marker_at != -1, f"{script.name}: 缺 docs-only 快路径"
            first_call = code.find('heartbeat_loop "$DROID_PID" "$DROID_EXEC_START"')
            assert first_call == -1 or marker_at < first_call, (
                f"{script.name}: docs-only 快路径必须先于 droid 执行调用"
            )
            assert artifact in code

    def test_12d_lead_diff_ownership_guard(self):
        """override-record R#9 前半：截断标记在案但 diff 超上限 = 备料产物
        所有权被破坏 → run_lead 显式红（宁红勿盲）。守卫必须在首轮执行调用
        （heartbeat_loop 首调点）之前。"""
        code = _code_lines(RUN_LEAD)
        guard_at = code.find("diff $DIFF_ACTUAL_BYTES bytes exceeds cap")
        assert guard_at != -1, "缺截断后超限所有权守卫"
        first_call = code.find('heartbeat_loop "$DROID_PID" "$DROID_EXEC_START"')
        assert first_call != -1
        assert guard_at < first_call, "守卫必须先于首轮 droid 执行调用"

    def test_13_retry_recreates_heartbeat_mtime_ref(self):
        """round-5 P1 源码契约：exit 137 重试块内在 RETRY_START 之后、heartbeat
        调用之前必须重建 `.retry` 参照文件——bash `! -ot` 对缺失参照恒真，
        重试心跳会误采共享目录历史会话 → 假 turn_limit 强杀健康重试。
        两个引擎脚本（run_lead / run_validator）同锁。"""
        for script in (RUN_LEAD, RUN_VALIDATOR):
            code = _code_lines(script)
            retry_at = code.find("RETRY_START=$(date +%s)")
            assert retry_at != -1, f"{script.name}: 缺重试起点"
            hb_at = code.find('heartbeat_loop "$DROID_PID" "$RETRY_START"', retry_at)
            assert hb_at != -1, f"{script.name}: 缺重试心跳调用"
            ref_at = code.find('.retry"', retry_at)
            assert ref_at != -1, f"{script.name}: 重试块缺 .retry 参照重建"
            assert retry_at < ref_at < hb_at, (
                f"{script.name}: 参照重建必须落在 RETRY_START 与重试心跳之间"
            )
            cleanup_at = code.find('rm -f "$DROID_EXEC_START_FILE"', hb_at)
            assert cleanup_at != -1, f"{script.name}: 重试后必须清理 .retry 参照"

    def test_14_recovery_gate_only_on_stdout_usable(self):
        """round-6 P2 源码契约：会话恢复门只看 STDOUT_USABLE——exit 0 但
        stdout 报废（超限/非法 JSON）也必须先试会话兜底（两路皆空才红）。
        复合门（`&& { exit -ne 0 || ! -s }` 形态）不得回流。"""
        for script in (RUN_LEAD, RUN_VALIDATOR):
            code = _code_lines(script)
            gate = 'if [ "$STDOUT_USABLE" = "false" ] && {'
            assert gate not in code, (
                f"{script.name}: 恢复门复合形态回流（exit-0 报废 stdout 跳过恢复）"
            )
            solo = 'if [ "$STDOUT_USABLE" = "false" ]; then'
            assert solo in code, f"{script.name}: 恢复门必须单条件 STDOUT_USABLE"

    def test_15_validator_whitelist_no_write_no_exec(self):
        """round-6/11 P1 源码契约：validator 工具面无 Write（提示词内嵌不可信
        PR diff，Write 可达绝对路径 → 注入改写辅助脚本）、无 Execute/Bash。
        生产生效通道 = VALIDATOR_ENABLED_TOOLS 赋值行（validator 无 workflow
        env 覆盖面）+ --only-tools 调用点行，两行同锁。"""
        validator = RUN_VALIDATOR.read_text()
        lines = [
            line
            for line in validator.splitlines()
            if ("--only-tools" in line or "VALIDATOR_ENABLED_TOOLS=" in line)
            and not line.strip().startswith("#")
        ]
        assert lines
        for line in lines:
            assert "Write" not in line, f"validator 白名单含 Write: {line}"
            assert "Execute" not in line and "Bash" not in line, line
        # 赋值行必须存在且恰为只读四件套（防赋值行被改而调用行幸存——
        # round-11 P1 变异实证：只扫调用点行时改默认值为 Write/Execute 仍绿）
        assign = [
            line for line in validator.splitlines() if line.startswith("VALIDATOR_ENABLED_TOOLS=")
        ]
        assert assign, "VALIDATOR_ENABLED_TOOLS 赋值行缺失"
        assert (
            'VALIDATOR_ENABLED_TOOLS="${VALIDATOR_ENABLED_TOOLS:-Read,Grep,Glob,LS}"' in assign[0]
        ), f"validator 默认工具面漂移: {assign[0]}"

    def test_16_validator_diff_fence_escapes_backtick_runs(self, tmp_path):
        """round-8/10/11 P1 源码契约：diff 内嵌 fence 必须动态计算，计数剥掉
        diff 行首标记字符、扫行内任意位置、输出 best+1——列 0 计数在统一 diff
        上恒得 3；等长 fence 是合法闭栏。旧形态三件（固定 ```、列 0 计数、
        best 等长输出）都不得回流。"""
        validator = _code_lines(RUN_VALIDATOR)
        assert 'FENCE="$(awk' in validator, "缺动态 fence 计算"
        assert "substr(line, 2)" in validator, "fence 计数必须先剥 diff 行首标记字符"
        assert "best_in_line" in validator, "fence 计数必须扫行内任意位置（best_in_line 形态）"
        # override-record R#11 形态：best 由两段扫描（diff/candidates）并集取
        # max，FENCE 由 best+1 渲染（-v b= 传参）
        assert "best_overall" in validator, "fence 计算必须并集覆盖 diff+candidates 两段"
        assert 'FENCE="$(awk -v b="$best_overall"' in validator, "FENCE 必须按 best_overall+1 渲染"
        assert "${FENCE}diff" in validator, "fence 开栏必须用计算长度变量"
        # 固定 ```diff 字面开栏不得回流（数据面 fence 硬编码 = 注入向量复活）；
        # 扫非注释面（注释里的风险描述不算实现）
        assert "```diff" not in validator, "固定三反引号 fence 回流"

        # 功能面：awk 计数逻辑行为锁（round-11 P1 语义）——① best+1 输出；
        # ② 行内任意位置的反引号串都计入（非行首）。+```` 行 → fence=5；
        # 行中 "see ```` below" 行 → fence=5；全 3 串 diff → fence=4（下限 3+1）。
        import subprocess as sp

        AWK = (
            "awk '{ line=$0; if (length(line) > 0) line=substr(line, 2); "
            "best_in_line=0; n=0; "
            "for (i=1; i<=length(line); i++) { c=substr(line,i,1); "
            'if (c=="`") { n++; if (n>best_in_line) best_in_line=n } else { n=0 } } '
            "if (best_in_line>best) best=best_in_line } BEGIN{best=3} "
            'END{ s=""; for(i=0;i<best+1;i++) s=s"`"; print s }\' '
        )

        def fence_of(content: str) -> str:
            diff = tmp_path / "f.diff"
            diff.write_text(content, encoding="utf-8")
            return sp.run(
                AWK + f'"{diff}"', shell=True, capture_output=True, text=True
            ).stdout.strip()

        assert fence_of("+```python\n+code\n ```\n context\n") == "````", (
            "全 3 串 diff 的 fence 必须 = 4（best+1），等长 fence 是合法闭栏"
        )
        assert fence_of("+````nested\n") == "`````", "4 串行 → fence=5（best+1）"
        assert fence_of("+see ```` below\n") == "`````", (
            "行中任意位置的反引号串必须计入（round-11 P1）"
        )

    def test_16b_lead_prompt_uses_dynamic_fence(self):
        """round-10/11 P1 源码契约（lead 侧）：run_lead.sh 的 prompt.md 构造同样
        用动态 fence（并集 best_overall 渲染 best+1 + 行内任意位置扫描），与
        validator 同语义。"""
        lead = _code_lines(RUN_LEAD)
        assert 'FENCE="$(awk' in lead, "run_lead 缺动态 fence 计算"
        assert "best_in_line" in lead, "lead fence 必须扫行内任意位置"
        assert 'FENCE="$(awk -v b="$best_overall"' in lead, (
            "lead fence 长度必须按 best_overall+1 渲染"
        )
        assert "${FENCE}diff" in lead, "lead fence 开栏必须用计算长度变量"
        assert "```diff" not in lead, "固定三反引号 fence 回流（lead 面）"

    def test_16c_validator_candidates_json_fenced(self):
        """override-record R#11（round-11 final blocking）：validator 提示词的
        Pass 1 candidates JSON 与 diff 同源不可信，必须同受计算围栏包裹——
        无 fence 直嵌指令层是 adjudication 门的提示注入缺口。"""
        validator = _code_lines(RUN_VALIDATOR)
        assert "CANDIDATES_INPUT=" in validator, "candidates 输入面未提取"
        assert "${FENCE}json" in validator, "candidates 必须用计算围栏开栏（json 段）"
        # 围栏长度必须按 diff + candidates 并集取 max（两段扫描都要在）
        assert "best_diff" in validator and "best_cand" in validator, (
            "fence 计算必须覆盖 diff 与 candidates 两段注入面"
        )
        # 旧无 fence 直嵌形态不得回流（candidates 段裸 cat）
        import re

        prompt_section = validator[validator.find("cat > validator-prompt.md") :]
        assert not re.search(r"\$\(cat \"\$WS/review_candidates.json\"\)", prompt_section), (
            "candidates 旧无 fence 直嵌形态回流"
        )

    def test_16d_validator_candidates_fence_union_behavior(self, tmp_path):
        """R#11 功能面：candidates 内嵌超长反引号串时围栏按并集取 max——
        与 run_validator.sh 内嵌 awk 程序逐字一致的本体在两段输入上执行，
        diff 只有 3 串下限、candidates 5 串 → fence 必须 = 6（best+1）。"""
        import subprocess as sp

        validator = RUN_VALIDATOR.read_text()
        # 提取脚本内嵌 awk 扫描程序本体（best_diff 段的 awk 引文），防手抄漂移
        m = re.search(r'best_diff="\$\(awk \'(.*?)\' "\$DIFF_INPUT"\)', validator, re.S)
        assert m, "run_validator.sh 缺 best_diff awk 扫描段"
        prog = m.group(1)
        diff_file = tmp_path / "d.diff"
        cand_file = tmp_path / "c.json"
        diff_file.write_text("+plain line\n", encoding="utf-8")
        cand_file.write_text(
            '{"comments": [{"body": "injection with `````` run inside"}]}\n', encoding="utf-8"
        )
        best_diff = int(
            sp.run(["awk", prog, str(diff_file)], capture_output=True, text=True).stdout.strip()
        )
        best_cand = int(
            sp.run(["awk", prog, str(cand_file)], capture_output=True, text=True).stdout.strip()
        )
        best_overall = max(best_diff, best_cand)
        assert best_diff == 3, "无反引号 diff 的 best 必须 = 下限 3"
        assert best_cand == 6, "candidates 6 串必须被扫描捕获"
        assert best_overall == 6
        fence = "`" * (best_overall + 1)
        assert fence == "`" * 7, "并集 6 串 → fence 必须 = 7（best+1）"

    def test_17_lead_whitelist_no_write_edit_exec(self):
        """round-8 P1 源码契约：lead 工具面无 Write/Edit（提示词内嵌不可信
        PR diff，注入可改写 droids 目录/绝对路径覆盖审计脚本）、无 Execute/Bash。"""
        lines = [
            line
            for line in self.content.splitlines()
            if "--only-tools" in line and not line.strip().startswith("#")
        ]
        assert lines
        for line in lines:
            for tool in ("Write", "Edit", "Execute", "Bash"):
                assert tool not in line, f"lead 白名单含 {tool}: {line}"
            assert "Task" in line, f"lead 白名单必须含 Task: {line}"

    def test_13_validator_github_token_stripped(self):
        """VAL-PIPE-004（引擎面）：validator 运行环境剥离 GITHUB_TOKEN/GH_TOKEN。"""
        validator = RUN_VALIDATOR.read_text()
        assert "unset GITHUB_TOKEN GH_TOKEN" in validator
        assert "GITHUB_TOKEN" in validator  # 校验护栏

    def test_14_same_model_single_source(self):
        """同模型（决策 #3）：BEV-07 单源后两脚本 source 同一份 BYOM 解析面。"""
        needle = 'BYOM_MODEL="${BYOM_MODEL:-deepseek-v4.1-flash}"'
        lib_text = (
            Path(__file__).resolve().parent.parent
            / "src/infra_core/engine/droid_review/lib/lead_session.sh"
        ).read_text()
        assert needle in lib_text
        for script in (self.content, RUN_VALIDATOR.read_text()):
            assert 'source "$SCRIPT_DIR/lib/lead_session.sh"' in script
            assert "resolve_byom_model" in script

    def test_15_validator_reads_full_diff(self):
        """validator 必须读全量 diff（裁决前置条件），经 LEAD_VALIDATOR_DIFF 通道。"""
        validator = RUN_VALIDATOR.read_text()
        assert "LEAD_VALIDATOR_DIFF" in validator
        assert "lead-full.diff" in validator

    def test_16_validator_output_contract(self):
        validator = RUN_VALIDATOR.read_text()
        assert "review_validated.json" in validator

    def test_17_lead_reads_full_diff_not_shards(self):
        """备料产物全量进 lead prompt（prompt.md 注入 lead-full.diff）。"""
        assert "lead-full.diff" in self.content
        assert "prompt.md" in self.content

    def test_18_token_guard_lines_static_lock(self):
        """刀1 1a T5（承接待补④ 静态锁；刀4-M1 B1 前移改向）：
        validator token 护栏静态锁——护栏行号先于 unset GITHUB_TOKEN 行号
        （护栏在先、unset 在后：检测优先于剥离，token 随 env 进入引擎即
        显式红，真可达——行为面由 test_19 锁定），且护栏条件行（env 非空
        判定）、报错串原文、fail-closed 退出三面在案。跑法=pytest
        tests/test_lead_engine.py -k guard_lines（唯一命中本测试）。"""
        validator_lines = RUN_VALIDATOR.read_text().splitlines()
        unset_idx = next(
            i for i, ln in enumerate(validator_lines) if ln.strip() == "unset GITHUB_TOKEN GH_TOKEN"
        )
        guard_idx = next(
            i
            for i, ln in enumerate(validator_lines)
            if "must be absent in Pass 2 environment" in ln
        )
        assert guard_idx < unset_idx, "护栏必须先于 unset（检测优先于剥离，前移后真可达）"
        guard_if = validator_lines[guard_idx - 1]
        assert guard_if.strip().startswith("if "), "护栏条件行形态漂移"
        assert '[ -n "${GITHUB_TOKEN:-}" ]' in guard_if, "护栏须判 GITHUB_TOKEN 非空"
        assert '[ -n "${GH_TOKEN:-}" ]' in guard_if, "护栏须判 GH_TOKEN 非空"
        assert "::error::run_validator:" in validator_lines[guard_idx], "护栏报错串缺失"
        assert validator_lines[guard_idx + 1].strip() == "exit 1", "护栏必须 fail-closed 退出"

    @pytest.mark.business_policy
    def test_19_token_guard_pre_unset_reachable_behavior(self, tmp_path):
        """刀4-M1 S1③ 行为测试（待补④ 可达化核心交付实证）：构造
        GITHUB_TOKEN=x 语境早期路径 invoke run_validator.sh——护栏段已前移至
        unset 之前，token 随 env 进入引擎即显式红（exit 1 + 护栏错误行；
        前移前该路径结构性不可达死代码，M3 F3 留痕）；正常无 token 语境
        零回归（护栏不误触，红点回落前置校验）。"""
        base_env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_WORKSPACE")
        }
        base_env["LC_ALL"] = "C.UTF-8"
        # 带 token 语境：护栏先行显式红（检测优先于剥离）
        env_with_token = {**base_env, "GITHUB_TOKEN": "x"}
        r = subprocess.run(
            ["bash", str(RUN_VALIDATOR)],
            capture_output=True,
            text=True,
            env=env_with_token,
            cwd=str(tmp_path),
            timeout=30,
        )
        assert r.returncode == 1, f"护栏必须 fail-closed exit 1（stdout={r.stdout!r}）"
        assert "::error::run_validator:" in r.stdout
        assert "must be absent in Pass 2 environment" in r.stdout
        # 正常无 token 语境零回归：护栏不误触，红点回落 BASE_SHA 前置校验
        env_clean = {k: v for k, v in env_with_token.items() if k != "GITHUB_TOKEN"}
        r2 = subprocess.run(
            ["bash", str(RUN_VALIDATOR)],
            capture_output=True,
            text=True,
            env=env_clean,
            cwd=str(tmp_path),
            timeout=30,
        )
        assert r2.returncode == 1  # 无 SHA 语境的前置校验 fail-closed
        assert "must be absent in Pass 2 environment" not in r2.stdout
        assert "BASE_SHA/HEAD_SHA/MERGE_BASE missing" in r2.stdout


class TestRecoverLeadFindings:
    def setup_method(self):
        self.content = RECOVER_LEAD.read_text()

    def test_01_session_jsonl_rescue(self):
        """session jsonl 抢救：按 flatten cwd 扫描会话目录。"""
        assert "*.jsonl" in self.content
        assert "droid-review-lead-marker" in self.content

    def test_02_candidate_validation(self):
        """候选逐条硬校验：run/pass 标记 + results/comments 契约字段。"""
        assert "jq -e" in self.content
        assert ".results" in self.content and ".comments" in self.content

    def test_03_fail_closed_when_no_candidate(self):
        """候选穷尽 → 非零退出（fail-closed，与分片时代会话恢复器同语义）。"""
        assert "exit 1" in self.content

    def test_04_output_contract(self):
        """输出文件经 jq 规范化落盘 + contract-check jq 表达式。
        刀1 1a 1.1②（补正一⑤ F10）：落盘点改为「先包裹再落盘」——str
        reviewSummary 按 {"text": …} 包裹后 jq 规范化写盘，其余字段原样
        不改写；裸 jq '.' 落盘形态不得回流（str 载荷会以非对象形态落盘）。"""
        assert (
            'jq \'(if (.reviewSummary | type == "string") then .reviewSummary |= {"text": .} else . end)\' > "$OUT_FILE"'
            in self.content
        )
        assert "CONTRACT_CHECK" in self.content

    def test_05_pass2_recovery_contract_matches_stdout_path(self):
        """override-record R#12（round-11 final blocking）：pass2 恢复契约与
        stdout PYEOF 逐条对称——status ∈ {approved, rejected} 且 rejected 带
        reason；'Approved'/'pending'/缺 reason 恢复载荷不得通过。"""
        assert '"rejected" and (.reason | type == "string")' in self.content
        assert '.status == "approved"' in self.content
        # 旧宽松形态不得回流（仅检查 status 是字符串）
        assert '(.status | type == "string")' not in self.content

    def test_06_workflow_injects_run_id_into_both_passes(self):
        """override-record R#3（round-11 final blocking）：run id 必须显式注入
        两段执行步——会话抢救 marker 按 run 唯一；缺省 unknown 让共享持久
        runner 上所有运行 marker 恒同，跨 run 会话可过 marker+mtime 双检。
        测试显式导 RUN_ID 的旧形态掩盖了此缺陷，本锚从 workflow 注入面锁定。"""
        import yaml

        lead_yml = REPO_ROOT / ".github" / "workflows" / "droid-review-lead.yml"
        data = yaml.safe_load(lead_yml.read_text())
        jobs = data["jobs"]
        for job_name in ("pass-1", "pass-2"):
            job = jobs[job_name]
            step = next(
                (
                    s
                    for s in job.get("steps") or []
                    if str(s.get("name", "")) in ("Run lead review", "Run validator review")
                ),
                None,
            )
            assert step is not None, f"{job_name}: 缺执行步"
            env = step.get("env") or {}
            assert env.get("RUN_ID") == "${{ github.run_id }}", (
                f"{job_name}: RUN_ID 必须注入 ${{{{ github.run_id }}}}（marker 按 run 唯一）"
            )


# ════════════════════════════════════════════════════════════════════════
# Part C: e2e 行为锚（fake droid 桩）
# ════════════════════════════════════════════════════════════════════════

LEAD_FAKE_DROID_PY = r"""#!/usr/bin/env python3
import json, os, sys, time, uuid, signal

with open(os.environ["FAKE_DROID_CONFIG"]) as f:
    cfg = json.load(f)

args = sys.argv[1:]
if "--version" in args:
    print("droid 0.201.0")
    sys.exit(0)

n = 0
if os.path.exists(cfg["calls_file"]):
    n = int(open(cfg["calls_file"]).read().strip() or "0")
n += 1
with open(cfg["calls_file"], "w") as f:
    f.write(str(n))

attempts = cfg["attempts"]
attempt = attempts[n - 1] if n <= len(attempts) else attempts[-1]
mode = attempt["mode"]
cwd = "."
for i, a in enumerate(args):
    if a == "--cwd":
        cwd = args[i + 1]
        break

sdir = os.path.join(cfg["sessions_dir"], cwd.replace("/", "-"))
os.makedirs(sdir, exist_ok=True)
marker = "droid-review-lead-marker:%s-%s" % (cfg["run_id"], cfg["pass_id"])


def session_file(lines):
    path = os.path.join(sdir, str(uuid.uuid4()) + ".jsonl")
    with open(path, "w") as f:
        for line in lines:
            f.write(line + "\n")
    return path


user_line = json.dumps({"type": "message", "message": {"role": "user", "content": [
    {"type": "text", "text": "Prompt containing " + marker}]}})
assistant_line = json.dumps({"type": "message", "message": {"role": "assistant", "content": [
    {"type": "text", "text": "turn"}]}})

if mode == "envdump":
    with open(cfg["envdump_path"], "w") as f:
        json.dump(sorted(os.environ), f)
    session_file([
        json.dumps({"type": "session_start", "id": str(uuid.uuid4()), "cwd": cwd}),
        user_line,
        json.dumps({"type": "message", "message": {"role": "assistant", "content": [
            {"type": "text", "text": "done"}]}}),
    ])
    print(json.dumps(cfg["stdout_payload"]))
    sys.exit(0)

if attempt.get("write_sentinel"):
    with open(cfg["sentinel_path"], "w") as f:
        f.write(attempt.get("sentinel_reason", "soft_timeout") + "\n")

if mode == "hang":
    session_file([
        json.dumps({"type": "session_start", "id": str(uuid.uuid4()), "cwd": cwd}),
        user_line,
    ])
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    time.sleep(300)
    sys.exit(0)

if mode == "hang_nosession":
    # round-5 P1 回归：存活但本轮不写任何 session 文件——重试心跳若误采
    # 共享目录里的历史会话（首轮 ref 缺失时 `! -ot` 恒真），假 turn_limit
    # 会强杀健康重试；修复后心跳看不到比重试起点新的会话，走 soft_timeout。
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    time.sleep(300)
    sys.exit(0)

if mode == "exit137":
    sys.exit(137)

if mode == "turn_spam":
    path = session_file([
        json.dumps({"type": "session_start", "id": str(uuid.uuid4()), "cwd": cwd}),
        user_line,
    ])
    with open(path, "a") as f:
        for i in range(attempt.get("spam_lines", 300)):
            f.write(assistant_line + "\n")
            f.flush()
            time.sleep(attempt.get("spam_interval", 0.01))
    sys.exit(0)

if mode == "success":
    session_file([
        json.dumps({"type": "session_start", "id": str(uuid.uuid4()), "cwd": cwd}),
        user_line,
        json.dumps({"type": "message", "message": {"role": "assistant", "content": [
            {"type": "text", "text": "done"}]}}),
    ])
    print(json.dumps(cfg["stdout_payload"]))
    sys.exit(0)

sys.exit(1)
"""

# e2e 时间面：软超时 3s + 采样 1s + 宽限 1s → 越界终止全程 < 10s
LEAD_E2E_BOUNDS = {
    "LEAD_SOFT_TIMEOUT_SEC": "3",
    "LEAD_HEARTBEAT_INTERVAL_SEC": "1",
    "LEAD_KILL_GRACE_SEC": "1",
    "LEAD_MAX_TURNS": "100",
}

# 正常收敛路径（prompt 构造 + repair + 产物写盘）在满载套件下可能超过 3s
# 软预算（load-flake：软超时哨兵把 success 误判 soft_timeout）——收敛类
# e2e 放宽软预算，哨兵/终止序列类 e2e 仍用 3s 紧边界。
LEAD_E2E_BOUNDS_CONVERGE = {
    "LEAD_SOFT_TIMEOUT_SEC": "60",
    "LEAD_HEARTBEAT_INTERVAL_SEC": "1",
    "LEAD_KILL_GRACE_SEC": "1",
    "LEAD_MAX_TURNS": "100",
}


def _make_lead_sandbox(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    (ws / ".github" / "review").mkdir(parents=True)
    (ws / ".github" / "review" / "lead-review-prompt.md").write_text(
        "Lead review prompt. Return only valid JSON.\n", encoding="utf-8"
    )
    (ws / ".github" / "review" / "validator-prompt.md").write_text(
        "Validator prompt. Return only valid JSON.\n", encoding="utf-8"
    )
    (ws / "hostlog.txt").write_text("MetaError: none\n", encoding="utf-8")
    (ws / "fakebin").mkdir()
    droid = ws / "fakebin" / "droid"
    droid.write_text(LEAD_FAKE_DROID_PY, encoding="utf-8")
    droid.chmod(0o755)
    if sys.platform == "darwin" and shutil.which("xattr"):
        subprocess.run(
            ["xattr", "-d", "com.apple.provenance", str(droid)],
            capture_output=True,
        )
    return ws


def _commit_repo(tmp_path: Path, ws: Path) -> tuple[str, str]:
    head = ws / "head-src"
    head.mkdir()
    git_cfg = tmp_path / "git-config"
    git_cfg.write_text("", encoding="utf-8")
    base_sha, head_sha = init_two_commit_repo(head, git_cfg)
    # 备料产物面：run_lead.sh/run_validator.sh 前置校验消费 lead-full.diff
    (ws / "lead-full.diff").write_text(
        "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,3 @@\n a\n+b\n",
        encoding="utf-8",
    )
    (ws / "lead-pr-context.md").write_text("# PR context\n", encoding="utf-8")
    (ws / "lead-comments.json").write_text("[]", encoding="utf-8")
    return base_sha, head_sha


def _lead_env(ws: Path, tmp_path: Path, base_sha: str, head_sha: str, extra: dict) -> dict:
    env = os.environ.copy()
    # 沙箱 token 卫生：runner 侧 ambient GITHUB_TOKEN/GH_TOKEN 不得泄入引擎
    # 沙箱（validator 护栏前移后对入口 env 即红，见 run_validator.sh 护栏段）。
    env.pop("GITHUB_TOKEN", None)
    env.pop("GH_TOKEN", None)
    env.pop("GITHUB_TOKEN", None)
    env.update(
        {
            "GITHUB_WORKSPACE": str(ws),
            "RUN_ID": RUN_ID,
            "PR_NUMBER": PR_NUMBER,
            "REPOSITORY": "hdot123/infraro-core",
            "PR_TITLE": "feat: test change",
            "PR_BODY": "adds boundary handling",
            "PR_BASE_REF_NAME": "main",
            "BASE_SHA": base_sha,
            "HEAD_SHA": head_sha,
            "MERGE_BASE": base_sha,
            "FACTORY_SESSIONS_DIR": str(ws / "factory-sessions"),
            "FAKE_DROID_CONFIG": str(ws / "fake-droid-config.json"),
            "DROID_LOG_FILE": str(ws / "hostlog.txt"),
            "GIT_CONFIG_GLOBAL": str(tmp_path / "git-config"),
            "GIT_CONFIG_SYSTEM": str(tmp_path / "git-config"),
            "GITHUB_STEP_SUMMARY": str(ws / "step-summary.md"),
            "PATH": f"{ws / 'fakebin'}:{env['PATH']}",
        }
    )
    env.update(LEAD_E2E_BOUNDS)
    if extra:
        env.update(extra)
    return env


def _run_lead_e2e(
    tmp_path: Path, attempts: list[dict], extra_env: dict | None = None, pre_run=None
):
    ws = _make_lead_sandbox(tmp_path)
    (ws / "factory-sessions").mkdir()
    base_sha, head_sha = _commit_repo(tmp_path, ws)
    env = _lead_env(ws, tmp_path, base_sha, head_sha, extra_env or {})
    (ws / "fake-droid-config.json").write_text(
        json.dumps(
            {
                "attempts": attempts,
                "calls_file": str(ws / "fake-droid-calls"),
                "sessions_dir": str(ws / "factory-sessions"),
                "stdout_payload": CANDIDATES,
                "run_id": RUN_ID,
                "pass_id": "pass1",
                "sentinel_path": str(ws / "lead-terminated.reason"),
                "envdump_path": str(ws / "envdump.json"),
            }
        ),
        encoding="utf-8",
    )
    if pre_run is not None:
        pre_run(ws)
    r = subprocess.run(
        ["bash", str(RUN_LEAD)],
        cwd=str(ws),
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=120,
    )
    return ws, r


def _droid_calls(ws: Path) -> int:
    calls = ws / "fake-droid-calls"
    return int(calls.read_text().strip()) if calls.exists() else 0


def _seed_stale_session(pass_id: str):
    """共享 sessions 目录预置旧会话的 pre_run 工厂：300 assistant 行 +
    1 小时前 mtime——任何「误采历史会话」的心跳都会立刻假 turn_limit。

    round-5 P1（review 实证）：heartbeat 的目录键 = SESSION_JSONL_DIR 的
    展平形态（abs cwd 的 `/`→`-`），不是 `head-src` 相对名——seed 必须落
    `str(ws / "head-src").replace("/", "-")`，否则引擎根本看不见（回归锚空转）。
    """
    import os
    import time as _time
    import uuid as _uuid

    def _seed(ws: Path) -> None:
        flattened_cwd = str(ws / "head-src").replace("/", "-")
        sdir = ws / "factory-sessions" / flattened_cwd
        sdir.mkdir(parents=True, exist_ok=True)
        stale = sdir / f"{_uuid.uuid4()}.jsonl"
        user_line = json.dumps(
            {
                "type": "message",
                "message": {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"Prompt containing droid-review-lead-marker:{RUN_ID}-{pass_id}",
                        }
                    ],
                },
            }
        )
        assistant_line = json.dumps(
            {
                "type": "message",
                "message": {"role": "assistant", "content": [{"type": "text", "text": "turn"}]},
            }
        )
        with open(stale, "w", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {"type": "session_start", "id": str(_uuid.uuid4()), "cwd": str(ws / "head-src")}
                )
                + "\n"
                + user_line
                + "\n"
            )
            for _ in range(300):
                fh.write(assistant_line + "\n")
        old = _time.time() - 3600
        os.utime(stale, (old, old))

    return _seed


def _combined(r: subprocess.CompletedProcess) -> str:
    return (r.stdout or "") + (r.stderr or "")


def _assert_stale_session_ignored(ws: Path, r: subprocess.CompletedProcess) -> None:
    """137 重试误采历史会话会假 turn_limit；正确行为是走 soft_timeout 哨兵。"""
    assert r.returncode == 1, _combined(r)
    sentinel = (ws / "lead-terminated.reason").read_text().strip()
    assert sentinel == "soft_timeout", (
        f"重试误采历史会话会假 turn_limit（实际 sentinel={sentinel}）"
    )
    assert "turn_limit" not in _combined(r)
    # 前提自证：旧会话确实在共享目录里
    assert any((ws / "factory-sessions").rglob("*.jsonl"))


class TestRunLeadBoundedExitE2E:
    """run_lead.sh 纪律机制的行为级锚（soft_timeout / 137 重试 / 哨兵-恢复 / 正常收敛）。"""

    def test_hang_yields_soft_timeout_sentinel_and_fail_closed(self, tmp_path):
        ws, r = _run_lead_e2e(tmp_path, [{"mode": "hang"}])
        assert r.returncode == 1, _combined(r)
        sentinel = (ws / "lead-terminated.reason").read_text().strip()
        assert sentinel == "soft_timeout"
        assert (ws / "error-classification.txt").exists()
        assert "error_class: soft_timeout" in (ws / "error-classification.txt").read_text()
        assert (ws / "lead-heartbeat.log").exists()
        assert not (ws / "review_candidates.json").exists()

    def test_exit137_retries_once_then_succeeds(self, tmp_path):
        ws, r = _run_lead_e2e(
            tmp_path, [{"mode": "exit137"}, {"mode": "success"}], LEAD_E2E_BOUNDS_CONVERGE
        )
        assert r.returncode == 0, _combined(r)
        assert _droid_calls(ws) == 2, "exit 137 空 stdout 必须恰好重试一次"
        assert "retrying once" in _combined(r)
        data = json.loads((ws / "review_candidates.json").read_text())
        assert data["version"] == 1
        assert isinstance(data["comments"], list)
        assert data["meta"]["prNumber"] == 42

    def test_success_produces_valid_candidates(self, tmp_path):
        ws, r = _run_lead_e2e(tmp_path, [{"mode": "success"}], LEAD_E2E_BOUNDS_CONVERGE)
        assert r.returncode == 0, _combined(r)
        assert _droid_calls(ws) == 1
        data = json.loads((ws / "review_candidates.json").read_text())
        assert data["version"] == 1
        assert data["meta"]["repository"] == "hdot123/infraro-core"
        assert data["meta"]["headSha"]
        assert data["meta"]["baseRef"]
        assert data["comments"] == CANDIDATES["comments"]

    def test_turn_spam_hits_turn_limit_sentinel(self, tmp_path):
        # 300 行 × 10ms ≈ 3s 持续膨胀：跨心跳采样窗（1s）保持增长，40 行快写
        # 会在首个采样前收尾（竞态，sentinel 不落）。判定窗 LEAD_MAX_TURNS=5。
        ws, r = _run_lead_e2e(
            tmp_path,
            [{"mode": "turn_spam", "spam_lines": 300, "spam_interval": 0.01}],
            extra_env={"LEAD_MAX_TURNS": "5"},
        )
        assert r.returncode == 1, _combined(r)
        assert (ws / "lead-terminated.reason").read_text().strip() == "turn_limit"

    @pytest.mark.business_policy
    def test_hang_ledger_carries_wired_calibration_defaults(self, tmp_path):
        """刀4-M1 S2 行为通道实证（待补⑤）：零注入默认界运行（不设 LEAD_*）
        走真实 run_lead.sh 失败出口——台账 max_turns=100（调用位接线缺省
        `${LEAD_MAX_TURNS:-100}` 覆盖 classify 自身兜底 60）、
        soft_timeout_sec=3（LEAD_E2E_BOUNDS 透传覆盖 classify 兜底 2400）；
        接线取环境真值语义由透传面另行锁定
        （tests/test_review_failure_classification.py）。"""
        ws, r = _run_lead_e2e(tmp_path, [{"mode": "hang"}])
        assert r.returncode == 1, _combined(r)
        assert (ws / "lead-terminated.reason").read_text().strip() == "soft_timeout"
        ledger = (ws / "error-classification.txt").read_text()
        assert re.search(r"^error_class: soft_timeout$", ledger, re.M)
        assert re.search(r"^max_turns: 100$", ledger, re.M), (
            f"台账须记接线缺省 100（覆盖 classify 兜底 60）：{ledger!r}"
        )
        assert re.search(r"^soft_timeout_sec: 3$", ledger, re.M), (
            f"台账须记透传界值 3（覆盖 classify 兜底 2400）：{ledger!r}"
        )

    def test_sentinel_rescued_product_invalidated(self, tmp_path):
        """哨兵在案（fake droid 残留）→ 即使 stdout 碰巧合法也不采信，fail-closed。"""
        ws, r = _run_lead_e2e(
            tmp_path,
            [{"mode": "success", "write_sentinel": True, "sentinel_reason": "soft_timeout"}],
        )
        assert r.returncode == 1, _combined(r)
        assert "哨兵在案" in _combined(r) and "不采信" in _combined(r)
        assert not (ws / "review_candidates.json").exists()

    def test_exit137_retry_ignores_stale_session_turn_counts(self, tmp_path):
        """round-5 P1：137 重试心跳不得误采历史会话——共享 sessions 目录预置
        旧会话（300 assistant 行、mtime 早于重试起点），重试存活但不产会话。
        修复后旧会话因 mtime 早于重建的参照被拒（`! -ot` 对缺失参照恒真是
        缺陷面），走 soft_timeout 而非假 turn_limit。"""
        ws, r = _run_lead_e2e(
            tmp_path,
            [{"mode": "exit137"}, {"mode": "hang_nosession"}],
            extra_env={"LEAD_MAX_TURNS": "5"},
            pre_run=_seed_stale_session("pass1"),
        )
        _assert_stale_session_ignored(ws, r)


def _run_validator_e2e(
    tmp_path: Path,
    candidates: dict,
    validated: dict,
    attempts: list[dict] | None = None,
    extra_env: dict | None = None,
    pre_run=None,
):
    ws = _make_lead_sandbox(tmp_path)
    (ws / "factory-sessions").mkdir()
    base_sha, head_sha = _commit_repo(tmp_path, ws)
    # 备料面：validator 消费的三个输入（diff / candidates / 上轮日志可缺省）
    diff = ws / "lead-full.diff"
    diff.write_text(
        "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,3 @@\n a\n+b\n+header\n",
        encoding="utf-8",
    )
    (ws / "review_candidates.json").write_text(json.dumps(candidates), encoding="utf-8")
    env = _lead_env(
        ws, tmp_path, base_sha, head_sha, {**LEAD_E2E_BOUNDS_CONVERGE, **(extra_env or {})}
    )
    # 刀4-M1 待补④ B1 前移：护栏先于 unset（检测优先于剥离）——引擎入口
    # env 带 token 即显式红，故本沙箱不得再注入 token 模拟泄漏（剥离证明=
    # envdump 断言缺失；护栏可达化证明=TestRunLeadDiscipline.test_19）。
    env.pop("GITHUB_TOKEN", None)
    env.pop("GH_TOKEN", None)
    env["LEAD_VALIDATOR_DIFF"] = str(diff)
    (ws / "fake-droid-config.json").write_text(
        json.dumps(
            {
                "attempts": attempts or [{"mode": "envdump"}, {"mode": "envdump"}],
                "calls_file": str(ws / "fake-droid-calls"),
                "sessions_dir": str(ws / "factory-sessions"),
                "stdout_payload": validated,
                "run_id": RUN_ID,
                "pass_id": "pass2",
                "sentinel_path": str(ws / "lead-terminated.reason"),
                "envdump_path": str(ws / "envdump.json"),
            }
        ),
        encoding="utf-8",
    )
    if pre_run is not None:
        pre_run(ws)
    r = subprocess.run(
        ["bash", str(RUN_VALIDATOR)],
        cwd=str(ws),
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=120,
    )
    return ws, r


class TestRunValidatorE2E:
    def test_success_produces_validated_json_and_strips_github_token(self, tmp_path):
        ws, r = _run_validator_e2e(tmp_path, CANDIDATES, VALIDATED)
        assert r.returncode == 0, _combined(r)
        data = json.loads((ws / "review_validated.json").read_text())
        assert data["version"] == 1
        assert len(data["results"]) == 1
        assert data["reviewSummary"]["status"] == "approved"
        # 行为级证明：validator exec 运行环境中两个 GitHub 凭证 env 已剥离
        env_keys = json.loads((ws / "envdump.json").read_text())
        assert "GITHUB_TOKEN" not in env_keys
        assert "GH_TOKEN" not in env_keys

    def test_empty_candidates_empty_results_is_valid(self, tmp_path):
        """round-5 P1 语义边界：空候选 + 空 results 是干净 PR 合法态（validator
        prompt 明文 blessing），裁决完整性门不得红它。"""
        empty_candidates = dict(CANDIDATES, comments=[])
        empty_validated = dict(VALIDATED, results=[])
        ws, r = _run_validator_e2e(tmp_path, empty_candidates, empty_validated)
        assert r.returncode == 0, _combined(r)
        data = json.loads((ws / "review_validated.json").read_text())
        assert data["results"] == []

    def test_results_count_mismatch_fails_closed(self, tmp_path):
        """round-5 P1：有候选而 results 为空 = 静默丢裁决 → fail-closed。"""
        short_validated = dict(VALIDATED, results=[])
        ws, r = _run_validator_e2e(tmp_path, CANDIDATES, short_validated)
        assert r.returncode == 1, _combined(r)
        assert "adjudicated 0 of 1" in _combined(r)

    def test_entry_missing_status_fails_closed(self, tmp_path):
        """round-5 P1：缺 status 的 results 条目 = 未裁决候选 → fail-closed
        （与恢复路径契约对称）。"""
        malformed = dict(
            VALIDATED,
            results=[{"comment": CANDIDATES["comments"][0]}],
        )
        ws, r = _run_validator_e2e(tmp_path, CANDIDATES, malformed)
        assert r.returncode == 1, _combined(r)
        assert "not a valid review_validated payload" in _combined(r)

    def test_entry_non_enum_status_fails_closed(self, tmp_path):
        """round-6 P1：status 枚举收紧——只有 approved/rejected 合法；
        "pending"/空串等不得静默落盘为已裁决。"""
        for bad_status in ("pending", ""):
            malformed = dict(
                VALIDATED,
                results=[{"status": bad_status, "comment": CANDIDATES["comments"][0]}],
            )
            ws, r = _run_validator_e2e(
                tmp_path / f"case-{bad_status or 'empty'}", CANDIDATES, malformed
            )
            assert r.returncode == 1, _combined(r)
            assert "not a valid review_validated payload" in _combined(r)

    def test_rejected_without_reason_fails_closed(self, tmp_path):
        """round-6 P1：rejected 条目必须带 reason（审计面，validator 提示词契约）。"""
        malformed = dict(
            VALIDATED,
            results=[{"status": "rejected", "candidate": CANDIDATES["comments"][0]}],
        )
        ws, r = _run_validator_e2e(tmp_path, CANDIDATES, malformed)
        assert r.returncode == 1, _combined(r)
        assert "not a valid review_validated payload" in _combined(r)

    def test_rejected_with_reason_passes(self, tmp_path):
        """rejected+reason 是合法裁决态（占位 candidate 也收——契约只锁字段形）。"""
        ok_payload = dict(
            VALIDATED,
            results=[
                {
                    "status": "rejected",
                    "candidate": CANDIDATES["comments"][0],
                    "reason": "no evidence in diff",
                }
            ],
        )
        ws, r = _run_validator_e2e(tmp_path, CANDIDATES, ok_payload)
        assert r.returncode == 0, _combined(r)
        data = json.loads((ws / "review_validated.json").read_text())
        assert data["results"][0]["status"] == "rejected"

    def test_exit137_retry_ignores_stale_session_turn_counts(self, tmp_path):
        """round-5 P1：137 重试心跳不得误采历史会话——共享 sessions 目录预置
        旧会话（300 assistant 行、mtime 早于重试起点），重试存活但不产会话。
        修复后旧会话因 mtime 早于重建的参照被拒，走 soft_timeout 而非假
        turn_limit 强杀健康重试。"""
        ws, r = _run_validator_e2e(
            tmp_path,
            CANDIDATES,
            VALIDATED,
            attempts=[{"mode": "exit137"}, {"mode": "hang_nosession"}],
            extra_env={
                "VALIDATOR_MAX_TURNS": "5",
                # 覆盖 CONVERGE 的 60s 软预算：本测试需要哨兵路径（3s）
                "LEAD_VALIDATOR_SOFT_TIMEOUT_SEC": "3",
            },
            pre_run=_seed_stale_session("pass2"),
        )
        _assert_stale_session_ignored(ws, r)

    def test_missing_candidates_fails_closed(self, tmp_path):
        ws = _make_lead_sandbox(tmp_path)
        (ws / "factory-sessions").mkdir()
        base_sha, head_sha = _commit_repo(tmp_path, ws)
        env = _lead_env(ws, tmp_path, base_sha, head_sha, {})
        env["LEAD_VALIDATOR_DIFF"] = str(ws / "lead-full.diff")
        (ws / "fake-droid-config.json").write_text(
            json.dumps(
                {
                    "attempts": [{"mode": "envdump"}],
                    "calls_file": str(ws / "fake-droid-calls"),
                    "sessions_dir": str(ws / "factory-sessions"),
                    "stdout_payload": VALIDATED,
                    "run_id": RUN_ID,
                    "pass_id": "pass2",
                    "sentinel_path": str(ws / "lead-terminated.reason"),
                    "envdump_path": str(ws / "envdump.json"),
                }
            ),
            encoding="utf-8",
        )
        r = subprocess.run(
            ["bash", str(RUN_VALIDATOR)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=120,
        )
        assert r.returncode == 1
        assert "candidates missing" in _combined(r)


class TestPrepareLeadE2E:
    """prepare_lead.sh 行为锚：diff 生成、护栏截断、无 token 短路。"""

    def _prep_env(self, tmp_path: Path):
        ws = tmp_path / "pws"
        head = ws / "head-src"
        head.mkdir(parents=True)
        git_cfg = tmp_path / "pgit"
        git_cfg.write_text("", encoding="utf-8")
        base_sha, head_sha = init_two_commit_repo(head, git_cfg)
        env = os.environ.copy()
        env.pop("GITHUB_TOKEN", None)
        env.pop("GH_TOKEN", None)
        # runner 上的 pytest 本身 GITHUB_ACTIONS=true——但这里是「本地桩」
        # 语义（测脚本行为，不是 CI 调用 prepare）；CI-face 用例显式注入
        # GITHUB_ACTIONS=true（test_ci_env_empty_token_*），其余用例剥离。
        env.pop("GITHUB_ACTIONS", None)
        env.update(
            {
                "GITHUB_WORKSPACE": str(ws),
                "BASE_SHA": base_sha,
                "HEAD_SHA": head_sha,
                "MERGE_BASE": base_sha,
                "GIT_CONFIG_GLOBAL": str(git_cfg),
                "GIT_CONFIG_SYSTEM": str(git_cfg),
            }
        )
        return ws, env

    def test_diff_only_mode_without_token(self, tmp_path):
        """本地桩模式需显式 opt-in（LEAD_STUB_MODE=true）才允许 diff-only。"""
        ws, env = self._prep_env(tmp_path)
        env["LEAD_STUB_MODE"] = "true"
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        assert (ws / "lead-full.diff").exists()
        assert (ws / "lead-pr-context.md").exists()
        assert json.loads((ws / "lead-comments.json").read_text()) == []
        assert "stub mode" in r.stdout

    def test_gh_token_only_ci_env_passes_token_guard(self, tmp_path):
        """override-record R#2 回归（round-11 final blocking 实弹：PR #511
        run 41187086756 每 PR 全灭）：CI 环境 + 仅 GH_TOKEN（workflow 备料步
        的真实注入形态）不得被 token 守卫误杀。走完整采集面（fake gh），断言
        通过守卫进入采集段（不再在 'refusing blind review' fail-closed）。"""
        ws, env = self._prep_env(tmp_path)
        env["GITHUB_ACTIONS"] = "true"
        env["GH_TOKEN"] = "fake-token-for-test"
        env["PR_NUMBER"] = "42"
        env["REPOSITORY"] = "hdot123/infraro-core"
        env["PR_TITLE"] = "t"
        env["PR_BODY"] = "b"
        # fake gh：采集面返回合法空评论集（守卫通过后到达 gh api 调用）
        fakebin = ws / "fakebin"
        fakebin.mkdir()
        gh = fakebin / "gh"
        gh.write_text(
            '#!/usr/bin/env bash\nif [ "$1" = "api" ] && [ "$2" = "repos/hdot123/infraro-core/issues/42/comments" ]; then echo "[]"; exit 0; fi\necho "unexpected gh call: $*" >&2\nexit 1\n',
            encoding="utf-8",
        )
        gh.chmod(0o755)
        if sys.platform == "darwin" and shutil.which("xattr"):
            subprocess.run(["xattr", "-d", "com.apple.provenance", str(gh)], capture_output=True)
        env["PATH"] = f"{fakebin}:{env['PATH']}"
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        combined = r.stdout + r.stderr
        assert r.returncode == 0, combined
        assert "refusing blind review" not in combined
        assert "complete" in combined

    def test_no_token_without_stub_mode_fails_closed(self, tmp_path):
        """round-8 P1：无 token 且未显式 opt-in 桩模式 → fail-closed（旧 -z
        判定把 CI 静默降级成盲审）。"""
        ws, env = self._prep_env(tmp_path)
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 1
        assert "fail-closed" in r.stdout + r.stderr

    def test_ci_env_empty_token_fails_closed_even_with_stub_flag_absent(self, tmp_path):
        """round-8 P1：GITHUB_ACTIONS=true + 空 token nullify 形态 → CI 恒
        fail-closed（LEAD_STUB_MODE 不救 CI 面）。"""
        ws, env = self._prep_env(tmp_path)
        env["GITHUB_ACTIONS"] = "true"
        env["GITHUB_TOKEN"] = ""
        env["GH_TOKEN"] = ""
        env["LEAD_STUB_MODE"] = "true"
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 1
        assert "blind review" in r.stdout + r.stderr

    def test_missing_head_src_fails_closed(self, tmp_path):
        ws, env = self._prep_env(tmp_path)
        shutil.rmtree(ws / "head-src")
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 1
        assert "fail-closed" in r.stdout + r.stderr

    def test_missing_merge_base_fails_closed(self, tmp_path):
        ws, env = self._prep_env(tmp_path)
        env.pop("MERGE_BASE")
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 1

    def test_large_diff_truncation_marker(self, tmp_path):
        ws, env = self._prep_env(tmp_path)
        env["LEAD_DIFF_MAX_BYTES"] = "10"
        env["LEAD_STUB_MODE"] = "true"
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        marker = ws / "lead-diff-truncated.marker"
        assert marker.exists()
        assert "truncated: true" in marker.read_text()
        # 截断后面严格等于上限字节
        assert (ws / "lead-full.diff").stat().st_size == 10

    def _run_with_comments(self, tmp_path: Path, comments: list) -> tuple:
        """完整采集面 E2E：fake gh 返回给定评论集，跑 prepare_lead.sh。
        评论 JSON 落盘由 gh 桩 cat 输出——绕开 shell 转义层（正文含换行/控制
        字节时 printf 内联形态会二次转义）。"""
        ws, env = self._prep_env(tmp_path)
        env["GITHUB_ACTIONS"] = "true"
        env["GH_TOKEN"] = "fake-token-for-test"
        env["PR_NUMBER"] = "42"
        env["REPOSITORY"] = "hdot123/infraro-core"
        env["PR_TITLE"] = "t"
        env["PR_BODY"] = "b"
        fakebin = ws / "fakebin"
        fakebin.mkdir()
        (fakebin / "comments.json").write_text(
            json.dumps(comments, ensure_ascii=False), encoding="utf-8"
        )
        gh = fakebin / "gh"
        gh.write_text(
            "#!/usr/bin/env bash\n"
            'if [ "$1" = "api" ] && [ "$2" = "repos/hdot123/infraro-core/issues/42/comments" ]; then\n'
            '  cat "$(dirname "$0")/comments.json"\n'
            "  exit 0\n"
            "fi\n"
            'echo "unexpected gh call: $*" >&2\n'
            "exit 1\n",
            encoding="utf-8",
        )
        gh.chmod(0o755)
        if sys.platform == "darwin" and shutil.which("xattr"):
            subprocess.run(["xattr", "-d", "com.apple.provenance", str(gh)], capture_output=True)
        env["PATH"] = f"{fakebin}:{env['PATH']}"
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return ws, r

    @staticmethod
    def _filter_raw(text: str) -> str:
        """过滤器原始 stdout（不剥尾换行）——供两种尾换行语义分别模拟。"""
        return subprocess.run(
            ["bash", str(ENGINE_DIR / "redact_secrets.sh")],
            input=text,
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        ).stdout

    @staticmethod
    def _per_line_artifact(rows: list, tmp_path: Path) -> str:
        """旧逐行装填产物字节帧：逐行 --arg 编码 → jq -s '.'（与脚本消费面同
        pipeline，jq 格式化单源——避免 Python/jq 格式化差异假红）。"""
        jsonl = tmp_path / "per-line-rows.jsonl"
        jsonl.write_text(
            "".join(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows
            ),
            encoding="utf-8",
        )
        return subprocess.run(
            ["jq", "-s", ".", str(jsonl)],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        ).stdout

    def test_b2_body_trailing_newlines_match_per_line_path(self, tmp_path):
        """B2 差分回归（scrutiny r1）：'\n' 结尾与 '\n\n' 结尾 body——批量段
        拼接路径（DAR-F-16）剥尾换行必须恢复旧 $(…) 逐行语义（剥全部而非一
        个）。断言：① lead-comments.json 各 body 与 per-line 参考输出逐字节
        相等；② 整文件 sha256 与 per-line 装填产物一致（同 pipeline 同序）；
        ③ 前置锁——旧实现（${SEG%…} 单剥）对该 fixture 必漂移，单剥版输出 ≠
        per-line 输出（fixture 复现性守卫，防测试空转）。"""
        bodies = ["single\n", "double\n\n", "mid\ntail", "plain"]
        comments = [
            {"id": 100 + i, "user": {"login": "u"}, "body": b} for i, b in enumerate(bodies)
        ]
        rows = [{"id": 100 + i, "user": "u", "body": b} for i, b in enumerate(bodies)]
        # 段 = 过滤器(body + "\n")（脚本 jq 尾缀），两种剥法在此分叉：
        segs = [self._filter_raw(b + "\n") for b in bodies]
        # per-line 参考 = 旧 $(…) 语义：剥**全部**尾换行（＝B2 修复后行为）
        per_line_bodies = [s.rstrip("\n") for s in segs]
        # 旧批量实现（scrutiny r1 复现）：${SEG%$'\n'} 只剥一个
        single_strip_bodies = [s[:-1] if s.endswith("\n") else s for s in segs]
        assert single_strip_bodies != per_line_bodies, (
            "fixture 必须对单剥实现产生漂移（否则本回归测试空转）"
        )
        expected_entries = [dict(row, body=body) for row, body in zip(rows, per_line_bodies)]
        expected_text = self._per_line_artifact(expected_entries, tmp_path)
        import hashlib

        expected_sha = hashlib.sha256(expected_text.encode("utf-8")).hexdigest()
        ws, r = self._run_with_comments(tmp_path, comments)
        assert r.returncode == 0, r.stdout + r.stderr
        got_text = (ws / "lead-comments.json").read_text(encoding="utf-8")
        got_entries = json.loads(got_text)
        assert [e["body"] for e in got_entries] == per_line_bodies, (
            "尾换行残留：批量路径与 per-line 语义漂移（B2 回归）"
        )
        assert got_entries == expected_entries
        assert hashlib.sha256(got_text.encode("utf-8")).hexdigest() == expected_sha

    def test_body_u001e_fail_closed_adjudicated(self, tmp_path):
        """U+001E 裁定测试（B2，scrutiny r1 显式锁定）：正文固有 U+001E 过滤
        器不消（只 tr -d \"\\x01\" 预清除 \x01），原样穿出后与段分界混淆——
        拆段失衡触发流耗尽/残段 fail-closed exit 1（现行为＝宁红勿盲审）。
        源码面同步锁（prepare_lead.sh 注释块：过滤器不消 \x1e、裁定
        fail-closed、本测试名指针），防注释回潮成虚假陈述。"""
        content = PREPARE_LEAD.read_text(encoding="utf-8")
        assert 'tr -d "\\x01"' in content, "源码注释须如实声明过滤器只消 \\x01"
        assert "test_body_u001e_fail_closed_adjudicated" in content, (
            "U+001E 裁定注释必须挂本测试名指针"
        )
        bad = [{"id": 9, "user": {"login": "u"}, "body": "text\x1emore"}]
        ws, r = self._run_with_comments(tmp_path, bad)
        assert r.returncode == 1, (
            "U+001E 裁定＝fail-closed（exit 1）；若改为放行须同步改本裁定测试" + r.stdout + r.stderr
        )
        combined = r.stdout + r.stderr
        assert "fail-closed" in combined, combined


# ════════════════════════════════════════════════════════════════════════
# Part D: adapt_validated.py 映射矩阵（VAL-PIPE-006，真实样例 JSON 驱动）
# ════════════════════════════════════════════════════════════════════════


def _run_adapt(validated: dict, tmp_path: Path):
    src = tmp_path / "review_validated.json"
    out = tmp_path / "findings-lead.json"
    src.write_text(json.dumps(validated, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ADAPT_VALIDATED), str(src), str(out)],
        capture_output=True,
        text=True,
    )
    return proc, out


def _comment(path: str, body: str, line: int, side: str = "RIGHT") -> dict:
    return {"path": path, "body": body, "line": line, "side": side}


class TestAdaptValidatedMapping:
    def test_01_approved_maps_full_severity_matrix(self, tmp_path):
        """approved 条目 [P0]-[P3] 前缀 → severity 全矩阵映射，保序；顶层
        shard_id 门禁兼容键恒为 int。"""
        validated = dict(
            VALIDATED,
            results=[
                {"status": "approved", "comment": _comment("a.py", "[P0] sql injection", 1)},
                {"status": "approved", "comment": _comment("a.py", "[P1] null deref", 2)},
                {"status": "approved", "comment": _comment("b.py", "[P2] slow path", 3)},
                {"status": "approved", "comment": _comment("b.py", "[P3] naming", 4)},
            ],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0, proc.stderr
        data = json.loads(out.read_text())
        assert data["version"] == 1
        assert isinstance(data["shard_id"], int)
        assert data["findings"] == [
            {"severity": "P0", "file": "a.py", "line": 1, "message": "sql injection"},
            {"severity": "P1", "file": "a.py", "line": 2, "message": "null deref"},
            {"severity": "P2", "file": "b.py", "line": 3, "message": "slow path"},
            {"severity": "P3", "file": "b.py", "line": 4, "message": "naming"},
        ]

    def test_02_rejected_excluded(self, tmp_path):
        validated = dict(
            VALIDATED,
            results=[
                {"status": "approved", "comment": _comment("a.py", "[P1] real", 3)},
                {
                    "status": "rejected",
                    "candidate": _comment("a.py", "[P2] speculative", 9),
                    "reason": "no evidence in diff",
                },
            ],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        data = json.loads(out.read_text())
        assert len(data["findings"]) == 1
        assert data["findings"][0]["message"] == "real"

    def test_03_unknown_status_excluded(self, tmp_path):
        validated = dict(
            VALIDATED,
            results=[
                {"status": "approved", "comment": _comment("a.py", "[P1] keep", 3)},
                {"status": "maybe", "comment": _comment("a.py", "[P1] junk", 4)},
                {"comment": _comment("a.py", "[P1] no status", 5)},
            ],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        data = json.loads(out.read_text())
        assert [f["line"] for f in data["findings"]] == [3]

    def test_04_illegal_prefix_downgrades_to_p3_suspect(self, tmp_path):
        validated = dict(
            VALIDATED,
            results=[
                {"status": "approved", "comment": _comment("a.py", "[P9] weird prefix", 7)},
                {"status": "approved", "comment": _comment("a.py", "no prefix at all", 8)},
            ],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        data = json.loads(out.read_text())
        assert len(data["findings"]) == 2
        for finding in data["findings"]:
            assert finding["severity"] == "P3"
            assert finding["message"].startswith("[suspect-prefix]")

    def test_05_security_tag_preserved_in_message(self, tmp_path):
        validated = dict(
            VALIDATED,
            results=[
                {
                    "status": "approved",
                    "comment": _comment("a.py", "[P1] [security] XSS via unescaped render", 12),
                }
            ],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        data = json.loads(out.read_text())
        assert data["findings"][0]["severity"] == "P1"
        assert data["findings"][0]["message"] == "[security] XSS via unescaped render"

    def test_06_missing_line_defaults_zero(self, tmp_path):
        validated = dict(
            VALIDATED,
            results=[
                {
                    "status": "approved",
                    "comment": {"path": "c.py", "body": "[P2] file-level finding"},
                }
            ],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        data = json.loads(out.read_text())
        assert data["findings"][0]["line"] == 0
        assert data["findings"][0]["file"] == "c.py"

    def test_07_unreadable_validated_fails_closed(self, tmp_path):
        src = tmp_path / "review_validated.json"
        src.write_text("not json at all", encoding="utf-8")
        proc2 = subprocess.run(
            [sys.executable, str(ADAPT_VALIDATED), str(src), str(tmp_path / "f2.json")],
            capture_output=True,
            text=True,
        )
        assert proc2.returncode != 0
        assert not (tmp_path / "f2.json").exists()

    def test_08_order_preserved(self, tmp_path):
        results = [
            {"status": "approved", "comment": _comment(f"f{i}.py", f"[P{i % 4}] m{i}", i)}
            for i in range(1, 6)
        ]
        validated = dict(VALIDATED, results=results)
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        data = json.loads(out.read_text())
        assert [f["file"] for f in data["findings"]] == [f"f{i}.py" for i in range(1, 6)]

    def test_09_empty_summary_body_allowed(self, tmp_path):
        validated = dict(
            VALIDATED,
            reviewSummary={"status": "approved", "body": ""},
            results=[{"status": "approved", "comment": _comment("a.py", "[P1] x", 1)}],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0, proc.stderr

    def test_10_meta_defaults_when_absent(self, tmp_path):
        validated = dict(
            VALIDATED,
            results=[{"status": "approved", "comment": _comment("a.py", "[P1] x", 1)}],
        )
        validated.pop("meta", None)
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        data = json.loads(out.read_text())
        assert data["meta"]["prNumber"] == 0

    def test_11_output_passes_publish_findings_validate(self, tmp_path):
        """适配输出必须通过 publish_findings.validate_findings（门禁字段不变）。"""
        sys.path.insert(0, str(REPO_ROOT / "src" / "infra_core" / "engine"))
        try:
            from droid_review.publish_findings import validate_findings
        finally:
            sys.path.pop(0)
        validated = dict(
            VALIDATED,
            results=[
                {"status": "approved", "comment": _comment("a.py", "[P1] [security] s", 3)},
                {"status": "rejected", "candidate": _comment("a.py", "[P2] n", 4), "reason": "r"},
            ],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0
        assert validate_findings(json.loads(out.read_text())) is True

    def test_12_approved_nondict_comment_fails_closed(self, tmp_path):
        """round-5 P1：approved 条目 comment 非 dict → fail-closed（批准过的
        发现静默蒸发 = 门禁侧假绿向量）。"""
        validated = dict(
            VALIDATED,
            results=[{"status": "approved", "comment": None}],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode != 0, proc.stdout
        assert "invalid comment" in proc.stderr
        assert not out.exists()

    def test_13_approved_empty_body_fails_closed(self, tmp_path):
        validated = dict(
            VALIDATED,
            results=[{"status": "approved", "comment": {"path": "a.py", "body": "  "}}],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode != 0, proc.stdout
        assert "invalid comment" in proc.stderr
        assert not out.exists()

    def test_14_missing_results_key_fails_closed(self, tmp_path):
        """round-5 P3：results 键缺失 → 非零退出（不得按空集静默 exit 0）。"""
        validated = {k: v for k, v in VALIDATED.items() if k != "results"}
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode != 0, proc.stdout
        assert "results" in proc.stderr
        assert not out.exists()

    def test_15_non_array_results_fails_closed(self, tmp_path):
        validated = dict(VALIDATED, results={"not": "an array"})
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode != 0, proc.stdout
        assert not out.exists()

    def test_16_prefix_only_body_falls_back_to_suspect_marked_body(self, tmp_path):
        """round-5 P3：body 恰被前缀吞尽（"[P1]"）→ 空 bullet 回退 suspect 标记
        + 原 body（防空 message 挤占去重键）。"""
        validated = dict(
            VALIDATED,
            results=[{"status": "approved", "comment": _comment("a.py", "[P1]", 5)}],
        )
        proc, out = _run_adapt(validated, tmp_path)
        assert proc.returncode == 0, proc.stderr
        data = json.loads(out.read_text())
        assert data["findings"][0]["severity"] == "P1"
        assert data["findings"][0]["message"] == "[suspect-prefix] [P1]"


# ════════════════════════════════════════════════════════════════════════
# Part E: recover_lead_findings.sh 行为锚
# ════════════════════════════════════════════════════════════════════════


def _write_lead_session(sessions_dir: Path, cwd: str, payload: dict, pass_id: str) -> Path:
    sdir = sessions_dir / cwd.replace("/", "-")
    sdir.mkdir(parents=True, exist_ok=True)
    marker = f"droid-review-lead-marker:{RUN_ID}-{pass_id}"
    lines = [
        json.dumps({"type": "session_start", "id": str(uuid.uuid4()), "cwd": cwd}),
        json.dumps(
            {
                "type": "message",
                "message": {
                    "role": "user",
                    "content": [{"type": "text", "text": "Prompt containing " + marker}],
                },
            }
        ),
    ]
    text = "Review result:\n```json\n" + json.dumps(payload, indent=2) + "\n```\n"
    lines.append(
        json.dumps(
            {
                "type": "message",
                "message": {"role": "assistant", "content": [{"type": "text", "text": text}]},
            }
        )
    )
    p = sdir / f"{uuid.uuid4()}.jsonl"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


class TestRecoverLeadFindingsBehavior:
    def test_recovers_valid_candidates_from_session(self, tmp_path):
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        _write_lead_session(sessions, cwd, CANDIDATES, "pass1")
        out = tmp_path / "review_candidates.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass1",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode == 0, proc.stderr
        assert json.loads(out.read_text()) == CANDIDATES

    def test_fail_closed_when_no_matching_session(self, tmp_path):
        sessions = tmp_path / "sessions"
        sessions.mkdir()
        out = tmp_path / "review_candidates.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                str(tmp_path / "head-src"),
                "1700000000",
                "pass1",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode != 0
        assert not out.exists()

    def test_rejects_truncated_payload(self, tmp_path):
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        _write_lead_session(
            sessions,
            cwd,
            {"version": 1, "meta": {}, "comments": [{"path": "a.py"}]},
            "pass1",
        )
        out = tmp_path / "review_candidates.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass1",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode != 0

    def test_ignores_session_older_than_window(self, tmp_path):
        """mtime 早于 exec 启动时刻的历史会话不得被采用（同目录多 run 隔离）。"""
        import time as _time

        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        p = _write_lead_session(sessions, cwd, CANDIDATES, "pass1")
        old = _time.time() - 1000
        import os as _os

        _os.utime(p, (old, old))
        out = tmp_path / "review_candidates.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(_time.time()) - 10),
                "pass1",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode != 0, "时间窗外的会话不得恢复"
        assert not out.exists()

    def test_requires_run_marker_in_session(self, tmp_path):
        """不含本 run 标记的会话（其他 run / 手工会话）不得被采用。"""
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        sdir = sessions / cwd.replace("/", "-")
        sdir.mkdir(parents=True, exist_ok=True)
        lines = [
            json.dumps({"type": "session_start", "id": str(uuid.uuid4()), "cwd": cwd}),
            json.dumps(
                {
                    "type": "message",
                    "message": {
                        "role": "assistant",
                        "content": [
                            {
                                "type": "text",
                                "text": "Review result:\n```json\n"
                                + json.dumps(CANDIDATES)
                                + "\n```\n",
                            }
                        ],
                    },
                }
            ),
        ]
        (sdir / "unmarked.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        out = tmp_path / "review_candidates.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass1",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode != 0, "无标记会话不得恢复"
        assert not out.exists()

    def test_pass2_contract_rejects_pass1_shape(self, tmp_path):
        """pass2 契约硬校验：candidates 形状（comments）不满足 results 契约 → 拒绝。"""
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        _write_lead_session(sessions, cwd, CANDIDATES, "pass2")
        out = tmp_path / "review_validated.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass2",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode != 0, "跨 pass 形状串扰必须被契约校验拒绝"

    def test_pass2_recovery_rejects_pending_status(self, tmp_path):
        """override-record R#12 回归（round-11 final blocking）：恢复路径的
        pass2 契约与 stdout PYEOF 对称——status 'pending'（非二值裁决）必须
        拒绝，不得落盘给适配器静默折叠。"""
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        payload = {
            "version": 1,
            "meta": {"repository": "hdot123/infraro-core"},
            "results": [{"status": "pending", "candidate": CANDIDATES["comments"][0]}],
            "reviewSummary": {"status": "pending", "body": "not finished"},
        }
        _write_lead_session(sessions, cwd, payload, "pass2")
        out = tmp_path / "review_validated.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass2",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode != 0, "pending 裁决载荷必须被恢复契约拒绝（fail-closed）"
        assert not out.exists()

    def test_pass2_recovery_rejects_rejected_without_reason(self, tmp_path):
        """override-record R#12 回归：rejected 缺 reason 的恢复载荷必须拒绝
        （审计面缺失 = 未完成裁决，不得静默通过）。"""
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        payload = {
            "version": 1,
            "meta": {"repository": "hdot123/infraro-core"},
            "results": [{"status": "rejected", "candidate": CANDIDATES["comments"][0]}],
            "reviewSummary": {"status": "approved", "body": "ok"},
        }
        _write_lead_session(sessions, cwd, payload, "pass2")
        out = tmp_path / "review_validated.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass2",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode != 0, "rejected 缺 reason 的恢复载荷必须拒绝"
        assert not out.exists()

    def test_pass2_recovery_accepts_contract_valid_payload(self, tmp_path):
        """override-record R#12 对称面：契约合法的恢复载荷（approved /
        rejected+reason）仍正常恢复——收紧不误杀。"""
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        _write_lead_session(sessions, cwd, VALIDATED, "pass2")
        out = tmp_path / "review_validated.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass2",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode == 0, proc.stderr
        assert json.loads(out.read_text()) == VALIDATED

    def test_warning_tags_source_session(self, tmp_path):
        """成功恢复必须 ::warning 标注来源会话文件。"""
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        p = _write_lead_session(sessions, cwd, CANDIDATES, "pass1")
        out = tmp_path / "review_candidates.json"
        proc = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                "pass1",
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        assert proc.returncode == 0
        assert "::warning" in proc.stdout
        assert p.name in proc.stdout, "warning 必须标注来源会话文件"


# ════════════════════════════════════════════════════════════════════════
# Part E: pack_lead_diff.py 装填矩阵（T2 切口 1a，VAL-T2A-001/002/003/004/
# 005/006/009/010；marker v2 字段面归 t2a-marker-v2-and-consumers 收口）
# ════════════════════════════════════════════════════════════════════════


def _init_pack_repo(head: Path, git_cfg: Path) -> tuple[str, str]:
    """三提交 fixture 仓：base → 中间提交（建噪音/纯删文件）→ head 变更集。

    head 相对 base 的变更集：
      - app/service.py   函数修改（真实负载，两处签名+实现体）
      - app/util.py      新增大函数（120 行，触发 -W 内联双条件判定）
      - pkg-lock.json    噪音锁文件（修改，L0 全滤）
      - dist/bundle.js   构建产物（修改，L0 全滤）
      - snapshot.snap    快照文件（修改，L0 全滤）
      - legacy/old.py    纯删除文件（仅路径摘要行）
    """
    ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
    run_isolated_git(head, git_cfg, "init", "-q")
    (head / "app").mkdir(parents=True)
    (head / "legacy").mkdir(parents=True)
    (head / "dist").mkdir(parents=True)
    (head / "app" / "service.py").write_text(
        "def compute(x):\n    return x / 0\n", encoding="utf-8"
    )
    (head / "app" / "util.py").write_text("def keep():\n    return 1\n", encoding="utf-8")
    (head / "legacy" / "old.py").write_text("def gone():\n    return 2\n", encoding="utf-8")
    (head / "pkg-lock.json").write_text('{"v": 1}\n', encoding="utf-8")
    (head / "dist" / "bundle.js").write_text("var a=1;\n", encoding="utf-8")
    (head / "snapshot.snap").write_text("snap-v1\n", encoding="utf-8")
    run_isolated_git(head, git_cfg, "add", "-A")
    run_isolated_git(head, git_cfg, *ident, "commit", "-qm", "base")
    base_sha = run_isolated_git(head, git_cfg, "rev-parse", "HEAD")

    (head / "app" / "service.py").write_text(
        "def compute(x):\n    return x // 0\n\n\ndef added(y):\n    return y + 1\n",
        encoding="utf-8",
    )
    big = ["def big_fn(alpha, beta):", "    total = alpha + beta"]
    for i in range(118):
        big.append(f"    step_{i} = total + {i}")
    big.append("    return total")
    (head / "app" / "util.py").write_text("\n".join(big) + "\n", encoding="utf-8")
    (head / "pkg-lock.json").write_text('{"v": 2}\n', encoding="utf-8")
    (head / "dist" / "bundle.js").write_text("var a=2;\n", encoding="utf-8")
    (head / "snapshot.snap").write_text("snap-v2\n", encoding="utf-8")
    (head / "legacy" / "old.py").unlink()
    run_isolated_git(head, git_cfg, "add", "-A")
    run_isolated_git(head, git_cfg, *ident, "commit", "-qm", "head")
    head_sha = run_isolated_git(head, git_cfg, "rev-parse", "HEAD")
    return base_sha, head_sha


def _make_pack_sandbox(tmp_path: Path) -> tuple[Path, str, str]:
    ws = tmp_path / "pws"
    head = ws / "head-src"
    head.mkdir(parents=True)
    git_cfg = tmp_path / "pgit"
    git_cfg.write_text("", encoding="utf-8")
    base_sha, head_sha = _init_pack_repo(head, git_cfg)
    return ws, base_sha, head_sha


def _run_pack(
    ws: Path,
    tmp_path: Path,
    base_sha: str,
    head_sha: str,
    extra_env: dict | None = None,
):
    """prepare_lead.sh 同形态调用 helper（merge-base 三辩证 diff + env 输出面）。"""
    out_diff = ws / "lead-full.diff"
    marker = ws / "lead-diff-truncated.marker"
    out_diff.write_text("", encoding="utf-8")
    marker.unlink(missing_ok=True)
    env = os.environ.copy()
    env.update(
        {
            "LEAD_DIFF_OUT": str(out_diff),
            "LEAD_DIFF_MARKER_OUT": str(marker),
            "LEAD_REPO_DIR": str(ws / "head-src"),
            "LEAD_MERGE_BASE": base_sha,
            "LEAD_HEAD_REF": head_sha,
            "GIT_CONFIG_GLOBAL": str(tmp_path / "pgit"),
            "GIT_CONFIG_SYSTEM": str(tmp_path / "pgit"),
        }
    )
    env.update(extra_env or {})
    redact = ENGINE_DIR / "redact_secrets.sh"
    r = subprocess.run(
        [sys.executable, str(PACK_LEAD_DIFF), "--redact-helper", str(redact)],
        cwd=str(ws),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return r, out_diff, marker


def _marker_fields(marker_text: str) -> dict[str, str]:
    fields = {}
    for line in marker_text.splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    return fields


def _marker_ranges(marker_text: str) -> list[dict[str, str]]:
    ranges = []
    for line in marker_text.splitlines():
        if line.startswith("omitted_range:"):
            entry = {}
            for token in line[len("omitted_range:") :].split():
                key, _, value = token.partition("=")
                entry[key] = value
            ranges.append(entry)
    return ranges


class TestPackLeadDiff:
    def test_l0_noise_paths_excluded_and_deletion_summary(self, tmp_path):
        """VAL-T2A-001：锁文件/构建产物/快照零入装；纯删除文件仅路径摘要行
        （无 hunk 正文）。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, diff, _marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        text = diff.read_text(encoding="utf-8")
        assert "pkg-lock.json" not in text, "锁文件必须零入装（含符号表/摘要段全产物面）"
        # 噪音路径的 diff 正文（+++ b/ 行）不得出现；摘要行可出现
        assert "+++ b/pkg-lock.json" not in text
        assert "+++ b/dist/bundle.js" not in text
        assert "+++ b/snapshot.snap" not in text
        # 纯删除：路径在摘要区出现，但无删除 hunk 正文（-def gone / -return 2）
        assert "-def gone" not in text
        assert "-return 2" not in text
        assert "legacy/old.py" in text
        # 真实负载在装
        assert "+++ b/app/service.py" in text

    def test_l0_noise_filter_table_is_explicit_constants(self, tmp_path):
        """VAL-T2A-001：过滤清单是 helper 内显式常量表（代表性条目锁定），
        不是运行时可扩张的通配面。"""
        helper = PACK_LEAD_DIFF.read_text()
        for entry in ("package-lock.json", "pnpm-lock.yaml", "uv.lock", "poetry.lock"):
            assert entry in helper, f"噪音清单缺代表性锁文件条目 {entry}"
        for entry in ("dist/", ".snap", "snapshot", "node_modules/"):
            assert entry in helper

    def test_l1_symbol_table_top_no_bodies_within_budget(self, tmp_path):
        """VAL-T2A-002：符号速查表置顶（表头之后、任何 diff 文件块之前）、
        只含签名不含实现体、字节数 ≤ 5% × B_max。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, diff, _marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        text = diff.read_text(encoding="utf-8")
        header_pos = text.find("## Lead Diff")
        table_start = text.find("symbol table")
        table_end = text.find("## Level 2")
        assert 0 <= header_pos < table_start < table_end, "符号表必须置顶"
        table_block = text[table_start:table_end]
        assert "def compute" in table_block or "def added" in table_block
        # 无实现体：表内不得有赋值/返回语句类正文
        assert "return x" not in table_block
        assert "step_0" not in table_block
        cap = int(os.environ.get("LEAD_DIFF_MAX_BYTES", "2097152"))
        assert len(table_block.encode()) <= int(cap * 0.05)

    def test_l2_small_function_full_inline_w(self, tmp_path):
        """VAL-T2A-003：≤80 行最小封闭函数走 -W 全函数体内联——service.py
        的 added() 展开后函数体完整出现（含全部行）。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, diff, _marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        text = diff.read_text(encoding="utf-8")
        seg = text.split("+++ b/app/service.py", 1)[-1].split("diff --git", 1)[0]
        assert "+def added(y):" in seg
        assert "+    return y + 1" in seg

    def test_l2_large_function_fallback_u5_signature_and_fold_hints(self, tmp_path):
        """VAL-T2A-004：>80 行函数回退 -U5 + 函数首部签名行 + 折叠区间行号
        提示；区间记入 marker（reason=large_func_fallback）。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, diff, marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        text = diff.read_text(encoding="utf-8")
        seg = text.split("+++ b/app/util.py", 1)[-1].split("\ndiff --git", 1)[0]
        assert "def big_fn" in seg, "折叠提示必须含函数首部签名行"
        assert "Folded window" in seg, "折叠区间必须带行号范围提示"
        assert "start_line=" in seg and "end_line=" in seg
        marker_text = marker.read_text(encoding="utf-8")
        ranges = _marker_ranges(marker_text)
        util_ranges = [e for e in ranges if e.get("path") == "app/util.py"]
        assert util_ranges, "大函数折叠区间必须记入 marker"
        assert all(e.get("reason") == "large_func_fallback" for e in util_ranges)
        assert all(e.get("start_line") and e.get("end_line") for e in util_ranges)

    def test_l2_directory_affinity_ordering(self, tmp_path):
        """L2 目录亲和聚类：同目录文件相邻遍历（app/ 两文件连续出现）。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, diff, _marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        text = diff.read_text(encoding="utf-8")
        pos_service = text.find("+++ b/app/service.py")
        pos_util = text.find("+++ b/app/util.py")
        assert 0 < pos_service < pos_util

    def test_waterline_stops_at_cap_and_records_remaining(self, tmp_path):
        """VAL-T2A-005：小 cap 下水位线熔断——产物 ≤ B_max；未装入文件记入
        marker（reason=byte_cap_exceeded），无静默丢弃。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, diff, marker = _run_pack(
            ws, tmp_path, base_sha, head_sha, {"LEAD_DIFF_MAX_BYTES": "1200"}
        )
        assert r.returncode == 0, r.stderr
        size = diff.stat().st_size
        assert size <= 1200
        marker_text = marker.read_text(encoding="utf-8")
        fields = _marker_fields(marker_text)
        assert fields.get("truncated") == "true"
        assert fields.get("cap_bytes") == "1200"
        assert int(fields.get("original_bytes", "0")) > size
        ranges = _marker_ranges(marker_text)
        overflow = [e for e in ranges if e.get("reason") == "byte_cap_exceeded"]
        assert overflow, "未装入文件必须记入 marker 截断元数据"

    def test_determinism_byte_identical_reruns(self, tmp_path):
        """VAL-T2A-010：同输入两次运行字节级一致（epoch 之外的纯确定性面）。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r1, diff1, marker1 = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r1.returncode == 0, r1.stderr
        first_diff = diff1.read_bytes()
        first_marker_lines = sorted(
            ln for ln in marker1.read_text().splitlines() if not ln.startswith("epoch:")
        )
        r2, diff1, marker1 = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r2.returncode == 0, r2.stderr
        assert diff1.read_bytes() == first_diff
        second_marker_lines = sorted(
            ln for ln in marker1.read_text().splitlines() if not ln.startswith("epoch:")
        )
        assert first_marker_lines == second_marker_lines

    def test_redaction_full_chain_including_symbol_table(self, tmp_path):
        """VAL-T2A-006：注入 secret 模式的 fixture（diff 行含 sk- key 与
        apiKey= 形态）→ 产物（diff 正文/符号表/摘要行）零残留。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        head = ws / "head-src"
        secret_body = [
            "def leaky(cfg):",
            '    token = "sk-abcdef1234567890abc"',
            "    api_key = k9x-secret-value-77",
            "    return token",
        ]
        (head / "app" / "secret_mod.py").write_text("\n".join(secret_body) + "\n", encoding="utf-8")
        run_isolated_git(head, tmp_path / "pgit", "add", "-A")
        run_isolated_git(
            head,
            tmp_path / "pgit",
            "-c",
            "user.email=t@example.com",
            "-c",
            "user.name=t",
            "commit",
            "-qm",
            "secret",
        )
        head_sha2 = run_isolated_git(head, tmp_path / "pgit", "rev-parse", "HEAD")
        r, diff, _marker = _run_pack(ws, tmp_path, base_sha, head_sha2)
        assert r.returncode == 0, r.stderr
        text = diff.read_text(encoding="utf-8")
        assert "sk-abcdef1234567890abc" not in text
        assert "k9x-secret-value-77" not in text
        assert "[REDACTED]" in text

    def test_empty_diff_after_noise_filter(self, tmp_path):
        """全噪音变更集 → 产物为空 diff 文件（无 crash），由 prepare 层照走
        空 diff/docs-only 判定（VAL-T2A-009 空语义保持）。变更集基于夹具 head
        再提交一个只动噪音文件的提交（diff 对 = head..noise-commit）。"""
        ws, _base_sha, head_sha = _make_pack_sandbox(tmp_path)
        head = ws / "head-src"
        cfg = tmp_path / "pgit"
        (head / "pkg-lock.json").write_text('{"v": 3}\n', encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(
            head,
            cfg,
            "-c",
            "user.email=t@example.com",
            "-c",
            "user.name=t",
            "commit",
            "-qm",
            "noise-only",
        )
        head_sha2 = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        r, diff, marker = _run_pack(ws, tmp_path, head_sha, head_sha2)
        assert r.returncode == 0, r.stderr
        assert diff.read_text(encoding="utf-8") == ""
        assert not marker.exists()

    def test_missing_merge_base_fails_closed(self, tmp_path):
        """helper 失败 fail-closed：缺 LEAD_MERGE_BASE → 非零退出（无产物
        写入半成品）。"""
        ws, _base_sha, head_sha = _make_pack_sandbox(tmp_path)
        env_extra = {"LEAD_MERGE_BASE": ""}
        r, diff, _marker = _run_pack(ws, tmp_path, "", head_sha, env_extra)
        assert r.returncode != 0
        assert "error" in (r.stdout + r.stderr).lower()

    def test_helper_never_exceeds_cap_normal_run(self, tmp_path):
        """产物恒 ≤ B_max 的常规面：默认 cap 正常运行，产物字节 ≤ cap 且
        marker 不含 byte_cap_exceeded（夹具的大函数折叠属 fallback 语义，
        不等于超限截断）。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, diff, marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        assert diff.stat().st_size <= 2097152
        if marker.exists():
            assert "byte_cap_exceeded" not in marker.read_text()

    def test_prepare_lead_e2e_produces_packed_diff(self, tmp_path):
        """编排层 e2e：prepare_lead.sh（stub 模式）→ helper 装填产物落盘、
        符号表置顶、噪音剔除；marker/产物契约与 helper 直跑一致。"""
        pws = tmp_path / "pws"
        head = pws / "head-src"
        head.mkdir(parents=True)
        git_cfg = tmp_path / "pgit"
        git_cfg.write_text("", encoding="utf-8")
        base_sha, head_sha = _init_pack_repo(head, git_cfg)
        env = os.environ.copy()
        env.pop("GITHUB_TOKEN", None)
        env.pop("GH_TOKEN", None)
        env.pop("GITHUB_ACTIONS", None)
        env.update(
            {
                "GITHUB_WORKSPACE": str(pws),
                "BASE_SHA": base_sha,
                "HEAD_SHA": head_sha,
                "MERGE_BASE": base_sha,
                "LEAD_STUB_MODE": "true",
                "GIT_CONFIG_GLOBAL": str(git_cfg),
                "GIT_CONFIG_SYSTEM": str(git_cfg),
            }
        )
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(pws),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        text = (pws / "lead-full.diff").read_text(encoding="utf-8")
        assert "+++ b/pkg-lock.json" not in text
        assert "+++ b/app/service.py" in text
        assert "symbol table" in text
        assert "-def gone" not in text

    def test_multi_hunk_file_second_hunk_coords_exact(self, tmp_path):
        """P1 回归（e2e）：双 hunk 文件装填后，第二 hunk 的新增行必须按该
        hunk 的 new_start 重定基——跳装路径的 byte_cap_exceeded 区间精确覆盖
        两处加行（新文件坐标 2..34）。既有 fixtures 全单 hunk，旧实现的坐标
        错乱（第二 @@ 起被吞成 '?' 行）在该形态下不可见——本夹具用两处远距
        单行修改强制 git 产出双 hunk（间距 > -U5 上下文带宽）。"""
        ws = tmp_path / "hws"
        head = ws / "head-src"
        head.mkdir(parents=True)
        cfg = tmp_path / "hgit"
        cfg.write_text("", encoding="utf-8")
        ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
        run_isolated_git(head, cfg, "init", "-q")
        (head / "app").mkdir(parents=True)
        src = ["def alpha():", "    return 1"]
        src += ["", "", "def filler():"]
        src += [f"    v{i} = {i}" for i in range(24)]
        src += ["    return None", "", "", "def gamma():", "    return 3"]
        (head / "app" / "multi.py").write_text("\n".join(src) + "\n", encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "base")
        base_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        src[1] = "    return 11"
        src[-1] = "    return 33"
        (head / "app" / "multi.py").write_text("\n".join(src) + "\n", encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "head")
        head_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        # 前置自检：变更集必须恰好产出 2 个 hunk（夹具自证，防夹具漂移成
        # 单 hunk 让本测试静默失去回归意义）
        raw = run_isolated_git(
            head, cfg, "diff", "--unified=5", f"{base_sha}...{head_sha}", "--", "app/multi.py"
        )
        hunk_count = len([ln for ln in raw.splitlines() if ln.startswith("@@ ")])
        assert hunk_count == 2, f"夹具必须产出恰好 2 个 hunk（得 {hunk_count}）"
        r, diff, marker = _run_pack(
            ws, tmp_path, base_sha, head_sha, {"LEAD_DIFF_MAX_BYTES": "700"}
        )
        assert r.returncode == 0, r.stderr
        assert marker.exists(), "小 cap + 双轨判定必产截断元数据"
        ranges = [
            e
            for e in _marker_ranges(marker.read_text(encoding="utf-8"))
            if e.get("path") == "app/multi.py"
        ]
        assert ranges, "双 hunk 文件的加行跨度必须记入 marker"
        text = diff.read_text(encoding="utf-8")
        assert "+++ b/app/multi.py" not in text, "小 cap 下该文件必须跳装"
        assert all(e["reason"] == "byte_cap_exceeded" for e in ranges)
        assert len(ranges) == 1, "跳装文件按加行跨度记单条省略区间"
        # 旧实现把第二 hunk 加行存成 '?' 行（无坐标）→ 加行集合只含 2，
        # end_line 永远到不了 34。修复后第二 hunk 加行按 new_start=34 重定基。
        assert int(ranges[0]["start_line"]) == 2
        assert int(ranges[0]["end_line"]) == 34


# ════════════════════════════════════════════════════════════════════════
# Part G: 解析层单测（PR #523 双 Pass 审查修复——P1 多 hunk 坐标系 + P2 嵌套
# def 跨度归并）。直接对 helper 纯函数立契约：多 hunk 文件的第二个 @@ 起必须
# 重置 hunk 状态并按新 hunk 的 new_start 重定基；缩进 def 不得分裂外层函数
# 跨度（docstring 语义 = 顶级跨度）。
# ════════════════════════════════════════════════════════════════════════


class TestPackParsingContract:
    def test_parse_diff_multi_hunk_rebases_new_line(self):
        """P1（PR #523 行级评论在案）：文件块内第二个 @@ 必须无条件走 hunk-start
        分支——hunk 状态重置、new_line 按新 hunk 的 new_start 重定基；hunk 体
        不得出现 '?' 行（旧实现的错位行兜底），且每个行的新文件坐标精确。"""
        text = (
            "\n".join(
                [
                    "diff --git a/app/multi.py b/app/multi.py",
                    "--- a/app/multi.py",
                    "+++ b/app/multi.py",
                    "@@ -1,3 +1,4 @@",
                    " def top():",
                    "+    first = 1",
                    "     return first",
                    "- old_removed_line()",
                    "@@ -10,3 +12,5 @@",
                    " def later():",
                    "+    second = 2",
                    "+    third = 3",
                    "     pass",
                    "+    tail = 4",
                ]
            )
            + "\n"
        )
        blocks = _parse_diff(text)
        assert len(blocks) == 1
        hunks = blocks[0].hunks
        assert len(hunks) == 2, "第二个 @@ 必须无条件开新 hunk（不得吞入前一 hunk 体）"
        # hunk 1：new_start=1
        assert hunks[0].new_start == 1
        by_kind_1 = [(k, no) for k, no, _t in hunks[0].lines]
        assert by_kind_1 == [(" ", 1), ("+", 2), (" ", 3), ("-", None)]
        # hunk 2：new_start=12——坐标精确（新增行 = 13/14/16，上下文 = 12/15）
        assert hunks[1].new_start == 12
        coords_2 = [(k, no) for k, no, _t in hunks[1].lines]
        assert coords_2 == [(" ", 12), ("+", 13), ("+", 14), (" ", 15), ("+", 16)]
        # 全文件零 '?' 行（合法 hunk 体内错位行兜底不得出现）
        for hunk in hunks:
            assert all(k != "?" for k, _no, _t in hunk.lines)

    def test_parse_diff_second_hunk_marker_coords_precise(self):
        """P1 消费坐标：双 hunk 文件的新增行集合必须精确（[2, 13, 14]）——
        旧解析把 hunk 1 之后的行存成 '?' 条目（无坐标），第二 hunk 从加行
        集合整体消失。"""
        text = (
            "\n".join(
                [
                    "diff --git a/app/multi.py b/app/multi.py",
                    "--- a/app/multi.py",
                    "+++ b/app/multi.py",
                    "@@ -1,2 +1,3 @@",
                    " def top():",
                    "+    first = 1",
                    "     return first",
                    "@@ -10,2 +12,4 @@",
                    " def later():",
                    "+    second = 2",
                    "+    third = 3",
                    "     pass",
                ]
            )
            + "\n"
        )
        blocks = _parse_diff(text)
        assert _added_line_numbers(blocks[0]) == [2, 13, 14]

    def test_function_spans_indented_def_merges_into_outer(self):
        """P2：缩进 def（嵌套函数）不得开启新跨度——内层 def 及其后续行归
        属外层函数 span（签名 = 外层名）；顶级 def 才分割。"""
        lines = [
            "def outer(alpha):",
            "    doc = 'outer body'",
            "    def inner(x):",
            "        return x + alpha",
            "    return inner(1)",
            "",
            "def sibling():",
            "    return 0",
        ]
        spans = _function_spans(lines)
        assert spans == [(1, 6, "outer"), (7, 8, "sibling")], (
            "缩进 def 必须归并到外层函数跨度（顶级 def 才分割）"
        )

    def test_function_spans_docstring_top_level_semantics(self):
        """P2 语义对齐：docstring 中出现的 def 字样（非行首语句）不得误开
        跨度——只有 def 语句本身（任意缩进）被视为定义行，缩进层级决定
        归并。"""
        lines = [
            "def documented():",
            '    """usage: def fake_name(arg) -> None."""',
            "    return None",
        ]
        assert _function_spans(lines) == [(1, 3, "documented")]

    def test_function_spans_nested_closure_lines_attribution(self):
        """P2 消费面：-W 内联门槛（_max_containing_function_lines 的输入跨
        度）对嵌套函数代码按外层跨度计量——新增行落在外层函数体内时，跨度
        尺寸 = 外层函数全长（旧实现按内层 def 分裂会算出错误的小尺寸，
        翻转 -W/-U5 决策）。"""
        lines = [
            "def handler(req):",
            "    def validate(x):",
            "        return bool(x)",
            "    if not validate(req):",
            "        raise ValueError('bad')",
            "    return None",
        ]
        spans = _function_spans(lines)
        assert len(spans) == 1, "嵌套 def 不得分裂外层跨度"
        assert spans[0][0] == 1 and spans[0][1] == 6
        assert _max_containing_function_lines(spans, [5]) == 6


# ════════════════════════════════════════════════════════════════════════
# Part H: 回退轨折叠区间契约（#721 T3——刀3-M2 M-PREP 特征化单）。对
# _fold_windows（pack_lead_diff.py 回退轨「连续新增段 → 最小封闭函数窗」）
# 做表驱动五面锁定（现状锁+变异验证）：窗坐标语义、跨函数不合并、无上下文
# 回退、signature 取样与边界（零缩进跳过 / EOF 跨度）。全部纯函数直测、
# 零 git sandbox 依赖。
# ════════════════════════════════════════════════════════════════════════


def _fold_block(added_groups: list[tuple[int, ...]], total_lines: int):
    """构造单文件块（经 _parse_diff 解析合成 diff，同 Part G 手法）：
    added_groups 是各连续新增段（1-based 新文件行号），total_lines 为新
    文件总行数。"""
    covered = {no for group in added_groups for no in group}
    body = "\n".join(
        (f"+line-{no}" if no in covered else f" line-{no}") for no in range(1, total_lines + 1)
    )
    text = (
        "diff --git a/app/folded.py b/app/folded.py\n"
        "--- a/app/folded.py\n"
        "+++ b/app/folded.py\n"
        f"@@ -1,{total_lines} +1,{total_lines} @@\n"
        f"{body}\n"
    )
    blocks = _parse_diff(text)
    assert len(blocks) == 1, "合成 diff 必须解析出恰好一个文件块"
    return blocks[0]


# 矩阵共用文件正文：外层函数（嵌套 def 归并到外层跨度）+ 后继顶级函数；
# 其余行填填充行（filler-N 不匹配 _FUNC_START_RE，不产生干扰跨度）。
_OUTER_TAIL_FILE: dict[int, str] = {
    1: "def outer(alpha):",
    2: "    doc = 'outer body'",
    3: "    def inner(x):",
    4: "        return x + alpha",
    5: "    return inner(1)",
    6: "    raise ValueError('bad')",
    7: "def tail(n):",
    8: "    return n",
}


class TestFoldWindowTableDriven:
    @pytest.mark.business_policy
    @pytest.mark.parametrize(
        "case_id,total_lines,added_groups,line_specs,expected",
        [
            pytest.param(
                "contiguous-min-closed-window",
                10,
                (5, 6),
                _OUTER_TAIL_FILE,
                [{"start": 1, "end": 6, "signature": "def outer(alpha):"}],
                id="①连续段→最小封闭函数窗(嵌套def归并外层跨度)",
            ),
            pytest.param(
                "cross-function-window-start-line-only",
                10,
                (5, 6, 7, 8),
                _OUTER_TAIL_FILE,
                [{"start": 1, "end": 6, "signature": "def outer(alpha):"}],
                id="②现状锁:跨函数窗只覆盖起始行所在函数",
            ),
            pytest.param(
                "no-function-context-window-equals-segment",
                8,
                (2, 3, 4),
                {2: "x = compute()", 3: "y = x + 1", 4: "z = y * 2"},
                [{"start": 2, "end": 4, "signature": None}],
                id="③无函数上下文段窗=新增段自身坐标",
            ),
            pytest.param(
                "signature-is-window-first-line-strip",
                10,
                (5, 6),
                {**_OUTER_TAIL_FILE, 1: "def outer(alpha):   "},
                [{"start": 1, "end": 6, "signature": "def outer(alpha):"}],
                id="④signature=窗首行strip文本(尾随空白剥除)",
            ),
            pytest.param(
                "indent-zero-def-region-folds-to-outer",
                10,
                (3, 4),
                _OUTER_TAIL_FILE,
                [{"start": 1, "end": 6, "signature": "def outer(alpha):"}],
                id="⑤零缩进def开启跨度:嵌套def区域折叠到外层",
            ),
            pytest.param(
                "eof-span-closes-at-last-line",
                8,
                (3, 4),
                {
                    1: "def tail(n):",
                    2: "    return n",
                    3: "    log.append(n)",
                    4: "    raise StopIteration(n)",
                },
                [{"start": 1, "end": 8, "signature": "def tail(n):"}],
                id="⑤EOF跨度闭于文件末行",
            ),
        ],
    )
    def test_fold_window_contract_matrix(
        self,
        case_id: str,
        total_lines: int,
        added_groups: tuple[int, ...],
        line_specs: dict[int, str],
        expected: list[dict[str, object]],
    ) -> None:
        """_fold_windows 表驱动五面现状锁（#721 T3）。

        文件正文由 line_specs 精确给出（含 def 锚点行），其余行填填充文本；
        期望值与 pack_lead_diff.py:315-327 现网实现逐字段对齐。
        """
        full_lines = [line_specs.get(no, f"filler-{no}") for no in range(1, total_lines + 1)]
        block = _fold_block([added_groups], total_lines)
        windows = _fold_windows(block, full_lines)
        assert windows == expected, f"{case_id}: 折叠窗坐标/签名漂移"

    def test_fold_windows_consecutive_segments_table_driven(self) -> None:
        """多连续段逐一成窗（现状锁）：两个不相邻的连续新增段各产一个窗，
        坐标独立求解——这是「折叠区间行号提示」消费面的分段语义。"""
        line_specs = {**_OUTER_TAIL_FILE, 9: "    audit(n)", 10: "    pass"}
        full_lines = [line_specs.get(no, f"filler-{no}") for no in range(1, 11)]
        block = _fold_block([(5, 6), (9, 10)], 10)
        assert _fold_windows(block, full_lines) == [
            {"start": 1, "end": 6, "signature": "def outer(alpha):"},
            {"start": 7, "end": 10, "signature": "def tail(n):"},
        ]

    def test_fold_windows_mutation_zero_indent_filter_must_be_caught(self, tmp_path) -> None:
        """变异验证（同 T2③/test_l0_noise_contract 口径）：_function_spans 副本
        去掉零缩进过滤（indent != 0 → continue）后，嵌套 def 必分裂外层跨度、
        折叠窗坐标漂移必红——否则本契约对缩进判定回归无判别力。"""
        import importlib.util  # 局部导入：import 块仅按工单追加 _fold_windows 一行

        src = PACK_LEAD_DIFF.read_text(encoding="utf-8")
        indent_filter = (
            '        indent = len(ln) - len(ln.lstrip(" \\t"))\n'
            "        if indent != 0:\n"
            "            continue\n"
        )
        assert indent_filter in src, (
            "现网 _function_spans 已非零缩进过滤形态（实现形状漂移），变异锚点失配，请重钉本测试"
        )
        shutil.copy(PACK_LEAD_DIFF, tmp_path / "pack_lead_diff_mutant.py")
        mutant_copy = tmp_path / "pack_lead_diff_mutant.py"
        mutant_copy.write_text(src.replace(indent_filter, ""), encoding="utf-8")
        spec = importlib.util.spec_from_file_location("pack_lead_diff_fold_mutant", mutant_copy)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        lines = [
            "def outer(alpha):",
            "    doc = 'outer body'",
            "    def inner(x):",
            "        return x + alpha",
            "    return inner(1)",
            "",
            "def sibling():",
            "    return 0",
        ]
        spans = module._function_spans(lines)
        assert spans == [(1, 2, "outer"), (3, 6, "inner"), (7, 8, "sibling")], (
            "变异副本必须按内层 def 分裂跨度（零缩进过滤被剥：外层闭于内层 def 前）"
        )
        block = _fold_block([(4, 5)], 8)
        windows = module._fold_windows(block, lines)
        assert windows == [{"start": 3, "end": 6, "signature": "def inner(x):"}], (
            "变异副本的折叠窗必须漂移到内层 def 跨度（现状窗 1-6 → 漂移翻红）"
        )


class TestFailClosedBranches:
    """P3：新 fail-closed 分支的契约测试（_cap_from_env 非整数/非正、redact
    助手非零退出）。"""

    def test_cap_from_env_non_integer_fails_closed(self, monkeypatch):
        """invalid literal 分类（round-2 P3 收紧）：'2MB' 拒绝——且与下划线/
        空白形态同一分类（见 TestCapFromEnvStrict）。"""
        monkeypatch.setenv("LEAD_DIFF_MAX_BYTES", "2MB")
        with pytest.raises(PackError, match="invalid integer literal"):
            _cap_from_env()

    def test_cap_from_env_non_positive_fails_closed(self, monkeypatch):
        monkeypatch.setenv("LEAD_DIFF_MAX_BYTES", "0")
        with pytest.raises(PackError, match="must be positive"):
            _cap_from_env()
        monkeypatch.setenv("LEAD_DIFF_MAX_BYTES", "-5")
        with pytest.raises(PackError, match="must be positive"):
            _cap_from_env()

    def test_cap_from_env_default_when_unset(self, monkeypatch):
        monkeypatch.delenv("LEAD_DIFF_MAX_BYTES", raising=False)
        assert _cap_from_env() == 2097152

    def test_redact_nonzero_exit_fails_closed(self, tmp_path):
        """脱敏失败 = 安全关键路径——redact helper 非零退出必须抛 PackError
        （pack() 链路上转 exit 1，绝不产出未脱敏半成品）。"""
        bomb = tmp_path / "bomb.sh"
        bomb.write_text("#!/bin/sh\necho partial >&2\nexit 3\n", encoding="utf-8")
        bomb.chmod(0o755)
        redact = _make_redactor(bomb)
        with pytest.raises(PackError, match="redact_secrets failed"):
            redact("any text")

    def test_redact_happy_path_passthrough(self, tmp_path):
        helper = tmp_path / "cat.sh"
        helper.write_text("#!/bin/sh\ncat\n", encoding="utf-8")
        helper.chmod(0o755)
        redact = _make_redactor(helper)
        assert redact("line1\nline2\n") == "line1\nline2\n"


class TestSymbolTableElisionNote:
    """P3：符号表 5% 预算截断必须有显式省略标注（与 removal-summary 的
    '(+N more … elided)' 同款），零静默丢弃。"""

    def test_budget_overflow_appends_elision_note(self):
        entries = [(f"pkg/mod_{i}.py", f"def fn_{i}(a, b, c):") for i in range(200)]
        table = _render_symbol_table(entries, budget=600)
        total = len(entries)
        kept = table.count("- pkg/mod_")
        assert kept < total, "夹具必须触发预算截断"
        assert f"({total - kept} more signatures elided by budget)" in table

    def test_within_budget_no_elision_note(self):
        entries = [("a.py", "def f():"), ("b.py", "def g():")]
        table = _render_symbol_table(entries, budget=10000)
        assert "more signatures elided" not in table
        assert "(2 signatures)" in table


class TestFanoutKnownTradeoff:
    """P3：子进程扇出无上限 = 已知取舍（CI 时延面非数据面，产物字节被 cap
    硬夹）——取舍说明必须在 helper 注释面在案（防止未来无声当作 bug 重修或
    无声移除披露）。"""

    def test_fanout_tradeoff_documented_in_helper(self):
        helper = PACK_LEAD_DIFF.read_text(encoding="utf-8")
        assert "known tradeoff" in helper
        assert "fan-out" in helper


# ════════════════════════════════════════════════════════════════════════
# Part F: marker v2 契约与消费面对齐（T2 切口 1b，VAL-T2A-007 / VAL-T2A-008）
# 单一标记文件唯一真源；六字段 100% 覆盖（补齐 original_bytes/cap_bytes/epoch
# 既有零覆盖欠账）；reason 枚举与 500 条封顶被测试锁定；消费面（run_lead /
# run_validator）解析 v2 不破坏。
# ════════════════════════════════════════════════════════════════════════


def _make_fold_repo(head: Path, git_cfg: Path) -> tuple[str, str]:
    """小函数 + 大函数各一：稳定同时产出 large_func_fallback 区间与已装文件。"""
    ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
    run_isolated_git(head, git_cfg, "init", "-q")
    (head / "src").mkdir(parents=True)
    (head / "src" / "small.py").write_text("def tiny():\n    return 1\n", encoding="utf-8")
    (head / "src" / "huge.py").write_text("def stub():\n    return 0\n", encoding="utf-8")
    run_isolated_git(head, git_cfg, "add", "-A")
    run_isolated_git(head, git_cfg, *ident, "commit", "-qm", "base")
    base_sha = run_isolated_git(head, git_cfg, "rev-parse", "HEAD")

    (head / "src" / "small.py").write_text("def tiny():\n    return 41 + 1\n", encoding="utf-8")
    big = ["def huge_fn(alpha):", "    acc = alpha"]
    for i in range(120):
        big.append(f"    acc = acc + {i}")
    big.append("    return acc")
    (head / "src" / "huge.py").write_text("\n".join(big) + "\n", encoding="utf-8")
    run_isolated_git(head, git_cfg, "add", "-A")
    run_isolated_git(head, git_cfg, *ident, "commit", "-qm", "head")
    return base_sha, run_isolated_git(head, git_cfg, "rev-parse", "HEAD")


def _marker_files(ws: Path) -> set[str]:
    return {
        p.name
        for p in ws.iterdir()
        if p.is_file()
        and p.name.startswith(("lead-", ".lead-"))
        and p.suffix in {".marker", ""}
        and "marker" in p.name
    }


class TestMarkerV2ContractAndConsumers:
    def test_marker_all_six_fields_present(self, tmp_path):
        """VAL-T2A-007：折叠发生时 marker 六字段逐字段在案（schema_version=2，
        original_bytes/cap_bytes/epoch 为正整数字面量）。"""
        ws = tmp_path / "mws"
        head = ws / "head-src"
        head.mkdir(parents=True)
        git_cfg = tmp_path / "mgit"
        git_cfg.write_text("", encoding="utf-8")
        base_sha, head_sha = _make_fold_repo(head, git_cfg)
        r, _diff, marker = _run_pack(
            ws, tmp_path, base_sha, head_sha, {"LEAD_DIFF_MAX_BYTES": "500000"}
        )
        assert r.returncode == 0, r.stderr
        fields = _marker_fields(marker.read_text(encoding="utf-8"))
        assert fields.get("truncated") == "true"
        assert fields.get("schema_version") == "2"
        for int_field in ("original_bytes", "cap_bytes", "epoch"):
            value = fields.get(int_field, "")
            assert value.isdigit(), f"{int_field} 必须是非负整数字面量（得 {value!r}）"
        assert int(fields["original_bytes"]) > 0
        assert int(fields["cap_bytes"]) == 500000
        assert int(fields["epoch"]) > 0

    def test_marker_field_schema_locked_as_literal(self, tmp_path):
        """VAL-T2A-007：字段名与 schema_version 值在 helper 序列化面锁定
        （六字段名面 + schema_version: 2 字面；防字段面静默漂移）。"""
        helper = PACK_LEAD_DIFF.read_text(encoding="utf-8")
        # 序列化站点 f-string 字面逐字段锁定（删序列化行必红；裸字段名 mention
        # 不算数——模块 docstring 已列四个字段名，弱匹配恒真）
        assert 'f"truncated: {truncated}"' in helper
        assert 'f"original_bytes: {original_bytes}"' in helper
        assert 'f"cap_bytes: {cap}"' in helper
        assert 'f"epoch: {epoch}"' in helper
        assert '"schema_version: 2"' in helper

    def test_marker_reason_enum_and_new_file_coords(self, tmp_path):
        """VAL-T2A-007：reason 枚举两值（越界值不得出现）；区间坐标为新文件
        行号（start_line ≤ end_line，落点对准新增代码所在窗口）。"""
        ws = tmp_path / "mws"
        head = ws / "head-src"
        head.mkdir(parents=True)
        git_cfg = tmp_path / "mgit"
        git_cfg.write_text("", encoding="utf-8")
        base_sha, head_sha = _make_fold_repo(head, git_cfg)
        r, _diff, marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        ranges = _marker_ranges(marker.read_text(encoding="utf-8"))
        assert ranges, "折叠夹具必须产出 omitted_range 行"
        for entry in ranges:
            assert entry.get("reason") in ("byte_cap_exceeded", "large_func_fallback")
            start, end = int(entry["start_line"]), int(entry["end_line"])
            assert 1 <= start <= end
        huge = [e for e in ranges if e.get("path") == "src/huge.py"]
        assert huge, "大函数区间必须以新文件坐标记录"
        assert any(int(e["start_line"]) <= 2 for e in huge), "区间窗应覆盖函数头部（新文件坐标）"

    def test_marker_range_cap_500(self, tmp_path):
        """VAL-T2A-007：区间条数封顶 500（标记膨胀防线）。"""
        helper = PACK_LEAD_DIFF.read_text(encoding="utf-8")
        m = re.search(r"MAX_MARKER_RANGES\s*=\s*(\d+)", helper)
        assert m, "缺 MAX_MARKER_RANGES 常量"
        assert m.group(1) == "500"
        assert "MAX_MARKER_RANGES" in helper.split("def main")[0]

    def test_single_marker_file_source_of_truth(self, tmp_path):
        """VAL-T2A-008：产物目录无平行标记文件——截断/折叠只落
        lead-diff-truncated.marker 一个文件（truncated 两触发路径合并核查）。"""
        ws = tmp_path / "mws"
        head = ws / "head-src"
        head.mkdir(parents=True)
        git_cfg = tmp_path / "mgit"
        git_cfg.write_text("", encoding="utf-8")
        base_sha, head_sha = _make_fold_repo(head, git_cfg)
        r, _diff, marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        assert marker.exists(), "大函数折叠必须置 truncated 标记"
        marker_files = _marker_files(ws)
        assert marker_files == {"lead-diff-truncated.marker"}, marker_files
        assert "truncated: true" in marker.read_text(encoding="utf-8")
        helper = PACK_LEAD_DIFF.read_text(encoding="utf-8")
        assert helper.count("Path(marker_path).write_text") == 1

    def test_truncated_true_on_byte_cap_path(self, tmp_path):
        """VAL-T2A-008：超限截断路径同样置 truncated: true（两触发路径之二）。"""
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        r, _diff, marker = _run_pack(
            ws, tmp_path, base_sha, head_sha, {"LEAD_DIFF_MAX_BYTES": "1200"}
        )
        assert r.returncode == 0, r.stderr
        assert marker.exists()
        fields = _marker_fields(marker.read_text(encoding="utf-8"))
        assert fields.get("truncated") == "true"
        assert fields.get("schema_version") == "2"

    def test_no_marker_written_when_no_truncation_or_fold(self, tmp_path):
        """truncated=false 不落文件——夹具变更集全为小函数时零标记（语义：
        marker 存在即截断/折叠发生过）。"""
        ws = tmp_path / "sws"
        head = ws / "head-src"
        head.mkdir(parents=True)
        cfg = tmp_path / "sgit"
        cfg.write_text("", encoding="utf-8")
        base_sha, head_sha = init_two_commit_repo(head, cfg)
        r, _diff, marker = _run_pack(ws, tmp_path, base_sha, head_sha)
        assert r.returncode == 0, r.stderr
        assert not marker.exists()

    def test_run_lead_note_carries_v2_fields_verbatim(self):
        """消费面：run_lead 注入提示词的截断披露必须携带 marker v2 全文
        （schema_version/omitted_range 逐字进提示词——早停窗口定位的单一
        数据面），且 marker 内容必须落在计算 DATA 围栏内（PR 可控 path=
        文件名不得落指令层——R#11 同类未围栏注入面）；披露义务（State
        this explicitly in reviewSummary）保留。"""
        code = _code_lines(RUN_LEAD)
        assert "State this explicitly in reviewSummary" in code
        fence_open_at = code.find("${FENCE}diff")
        assert fence_open_at != -1
        fence_close_at = code.find("${FENCE}", fence_open_at + 10)
        assert fence_close_at != -1, "diff 围栏必须有闭栏"
        marker_segment = code[fence_open_at:fence_close_at]
        assert "MARKER_FILE" in marker_segment and "cat" in marker_segment, (
            "marker 全文必须注入 DATA 围栏内（path= 不得落指令层）"
        )
        assert "schema_version" in marker_segment, "截断披露必须整读 marker（v2 字段直达）"

    def test_run_lead_fence_union_covers_marker(self):
        """消费面：lead 的围栏长度必须按 diff + marker 两段注入面并集取
        max（best_diff/best_marker → best_overall）——cap-skipped 文件只
        存在于 marker 时，其 path= 反引号串仍逃不出围栏。"""
        code = _code_lines(RUN_LEAD)
        assert "best_diff" in code and "best_marker" in code, (
            "fence 扫描必须覆盖 diff 与 marker 两段"
        )
        union_at = code.find('best_overall="$best_diff"')
        assert union_at != -1
        union_block = code[union_at : union_at + 300]
        assert "best_cand" not in union_block, "run_lead 无 candidates 注入面"
        assert "best_marker" in union_block, "并集块必须纳入 best_marker"

    def test_run_lead_ownership_guard_default_cap_not_unbound(self):
        """消费面：diff 所有权守卫的 cap 引用必须是带缺省取值形态
        （${LEAD_DIFF_MAX_BYTES:-…}）——lead job 不注入该 env，裸 $ 引用在
        set -u 下对折叠 marker（常态出现）必炸 unbound variable。守卫与默认
        装填 helper 的缺省值字面同源（2097152）。"""
        code = RUN_LEAD.read_text(encoding="utf-8")
        m = re.search(
            r'"\$\{LEAD_DIFF_MAX_BYTES:-\$\{LEAD_DIFF_MAX_BYTES_DEFAULT:-2097152\}\}"',
            code,
        )
        assert m, "所有权守卫必须消费带 2097152 缺省的 LEAD_DIFF_MAX_BYTES"
        assert "diff $DIFF_ACTUAL_BYTES bytes exceeds cap" in code

    def test_run_validator_truncation_note_carries_v2(self):
        """消费面：validator 的 marker v2 注入（truncated/schema_version/
        omitted_ranges 概览）整读进 DATA 围栏内（path= 为 PR 可控文件名，
        围栏外指令层注入 = 未围栏注入面）；fence 计算并集必须含 marker 段
        （best_marker）；解析面不破坏——单文件读取，无 v1 专用分支。"""
        code = RUN_VALIDATOR.read_text(encoding="utf-8")
        marker_ref_at = code.find('MARKER_FILE="$WS/lead-diff-truncated.marker"')
        assert marker_ref_at != -1, "marker 输入面必须显式提取（MARKER_FILE 变量）"
        assert "best_marker" in code, "fence 扫描并集必须含 marker 段"
        union_at = code.find('best_overall="$best_diff"')
        assert union_at != -1
        union_block = code[union_at : union_at + 300]
        assert "best_cand" in union_block, "validator 并集须含 candidates 段"
        assert "best_marker" in union_block, "validator 并集须含 marker 段"
        fence_open_at = code.find("${FENCE}diff")
        assert fence_open_at != -1
        fence_close_at = code.find("${FENCE}", fence_open_at + 10)
        assert fence_close_at != -1
        marker_segment = code[fence_open_at:fence_close_at]
        assert "MARKER_FILE" in marker_segment and "cat" in marker_segment, (
            "marker 全文必须注入 DATA 围栏内（path= 不得落指令层）"
        )
        assert "schema_version" in marker_segment
        assert "omitted_range" not in code[:marker_ref_at], "v1 形态的区间解析不得回流"

    def test_consumers_tolerate_v2_marker_end_to_end(self, tmp_path):
        """消费面 e2e：真实 v2 标记（多区间 + 全字段）在案的 lead 与 validator
        沙箱全链路收敛——合法 candidates/validated 照常产出（解析 v2 不破坏）。"""
        ranges = [
            ("src/huge.py", 1, 120, "large_func_fallback"),
            ("src/other.py", 10, 40, "byte_cap_exceeded"),
        ]
        lines = [
            "truncated: true",
            "original_bytes: 300000",
            "cap_bytes: 2097152",
            "epoch: 1761990000",
            "schema_version: 2",
        ]
        lines += [
            f"omitted_range: path={p} start_line={s} end_line={e} reason={rsn}"
            for p, s, e, rsn in ranges
        ]
        marker_text = "\n".join(lines) + "\n"

        def _seed(ws: Path) -> None:
            (ws / "lead-diff-truncated.marker").write_text(marker_text, encoding="utf-8")

        ws, r = _run_lead_e2e(
            tmp_path / "lead", [{"mode": "success"}], LEAD_E2E_BOUNDS_CONVERGE, pre_run=_seed
        )
        assert r.returncode == 0, _combined(r)
        data = json.loads((ws / "review_candidates.json").read_text())
        assert data["version"] == 1 and isinstance(data["comments"], list)
        candidates = json.loads((ws / "review_candidates.json").read_text())

        ws2, r2 = _run_validator_e2e(
            tmp_path / "val", candidates, VALIDATED, None, LEAD_E2E_BOUNDS_CONVERGE, _seed
        )
        assert r2.returncode == 0, _combined(r2)
        validated = json.loads((ws2 / "review_validated.json").read_text())
        assert validated["version"] == 1

    def test_lead_prompt_marker_inside_data_fence(self, tmp_path):
        """消费面 e2e（lead 侧 R#11 对）：marker 的 path= 值内嵌超长反引号串
        时，run_lead 提示词围栏按 diff+marker 并集取 max——落盘 prompt.md
        中围栏串必须比 marker 内最长反引号串长，marker 全文在围栏 DATA 段
        内。"""
        marker_lines = [
            "truncated: true",
            "original_bytes: 300000",
            "cap_bytes: 2097152",
            "epoch: 1761990000",
            "schema_version: 2",
            "omitted_range: path=evil``````named.py start_line=1 end_line=9 "
            "reason=byte_cap_exceeded",
        ]

        def _seed(ws: Path) -> None:
            (ws / "lead-diff-truncated.marker").write_text(
                "\n".join(marker_lines) + "\n", encoding="utf-8"
            )

        ws, r = _run_lead_e2e(
            tmp_path / "lead", [{"mode": "success"}], LEAD_E2E_BOUNDS_CONVERGE, pre_run=_seed
        )
        assert r.returncode == 0, _combined(r)
        prompt = (ws / "prompt.md").read_text(encoding="utf-8")
        fence_lengths = [len(f) for f in re.findall(r"^(`+)", prompt, re.M)]
        assert fence_lengths, "prompt.md 必须含计算围栏"
        open_fence = max(fence_lengths)
        assert open_fence >= 7, f"marker 内 6 串 path → fence ≥ 7（并集 best+1），得 {open_fence}"
        # marker 的 path= 串（6 连反引号）必须被围栏吞进 DATA 段：围栏闭栏
        # 之前就出现该 path 行
        data_section = prompt[: prompt.rfind("`" * open_fence)]
        assert "evil``````named.py" in data_section

    def test_validator_prompt_marker_inside_data_fence(self, tmp_path):
        """消费面 e2e（validator 侧 R#11 对）：同上形态走 run_validator——
        marker 注入段围栏按 diff+candidates+marker 三段并集取 max。"""
        marker_lines = [
            "truncated: true",
            "original_bytes: 300000",
            "cap_bytes: 2097152",
            "epoch: 1761990000",
            "schema_version: 2",
            "omitted_range: path=evil``````named.py start_line=1 end_line=9 "
            "reason=byte_cap_exceeded",
        ]

        def _seed(ws: Path) -> None:
            (ws / "lead-diff-truncated.marker").write_text(
                "\n".join(marker_lines) + "\n", encoding="utf-8"
            )

        candidates = {"version": 1, "meta": {}, "comments": [], "reviewSummary": {}}
        validated = {
            "version": 1,
            "meta": {},
            "results": [],
            "reviewSummary": {"status": "approved", "body": "clean"},
        }
        ws, r = _run_validator_e2e(
            tmp_path / "val", candidates, validated, None, LEAD_E2E_BOUNDS_CONVERGE, _seed
        )
        assert r.returncode == 0, _combined(r)
        prompt = (ws / "validator-prompt.md").read_text(encoding="utf-8")
        fence_lengths = [len(f) for f in re.findall(r"^(`+)", prompt, re.M)]
        assert fence_lengths, "validator-prompt.md 必须含计算围栏"
        open_fence = max(fence_lengths)
        assert open_fence >= 7, f"marker 内 6 串 path → fence ≥ 7（三段并集），得 {open_fence}"
        data_section = prompt[: prompt.rfind("`" * open_fence)]
        assert "evil``````named.py" in data_section
        assert "schema_version: 2" in prompt
        assert "reason=byte_cap_exceeded" in prompt


# ════════════════════════════════════════════════════════════════════════
# PR #523 review round-2 修复批（2026-11-03T02:09Z active 批次 + 00:46Z
# P1-2 指派项）。P1-1 噪音-only PR 不得落 docs-only 标记；P1-2 splitlines
# 仅按 \n 切分（通用换行符碎片化回归）；P2 降级 clamp 二进制写 / validator
# 节头 v2 感知 / marker >500 省略披露 / shipped block 单次脱敏；P3 cap 拒
# 下划线。
# ════════════════════════════════════════════════════════════════════════


class TestUniversalNewlineFragmentation:
    """P1-2（pack_lead_diff.py:161）：splitlines(keepends=True) 按通用换行
    符（\x0b/\x0c/\x85/U+2028/U+2029）切分，diff 体含这些字符的行被碎片
    化错分类（'?' 分支丢前缀、new_line 多计、_render_block 用 \\n 重接腐蚀
    产物）——改仅按 \\n 切分后：坐标精确、零 '?' 行、render 产物字节级守恒。"""

    DIFF_TEXT = (
        "\n".join(
            [
                "diff --git a/app/uni.py b/app/uni.py",
                "--- a/app/uni.py",
                "+++ b/app/uni.py",
                "@@ -1,3 +1,4 @@",
                " def top():",
                "+    sep = 'a\x0cb\x0cc\x85d\u2028e\u2029f'",
                "     return sep",
                "-    return 0",
                "+    return 1",
            ]
        )
        + "\n"
    )

    def test_parse_no_fragmentation_no_question_lines(self):
        blocks = _parse_diff(self.DIFF_TEXT)
        assert len(blocks) == 1
        hunk = blocks[0].hunks[0]
        assert len(hunk.lines) == 5, (
            "含 \\x0b/\\x0c/\\x85/U+2028/U+2029 的行必须保持单行（旧实现按通用换行符碎片化）"
        )
        assert all(k != "?" for k, _no, _t in hunk.lines), "碎片化残行不得落入 '?' 兜底分支"
        coords = [(k, no) for k, no, _t in hunk.lines]
        assert coords == [
            (" ", 1),
            ("+", 2),
            (" ", 3),
            ("-", None),
            ("+", 4),
        ], "通用换行符碎片化会把 new_line 多计（4 个加行坐标错位）"

    def test_render_roundtrip_byte_identical(self):
        blocks = _parse_diff(self.DIFF_TEXT)
        rendered = _render_block(blocks[0])
        assert rendered == self.DIFF_TEXT, (
            "parse → render 必须字节级守恒（\\x0b 等字符原样保留，不得被 \\n 重接腐蚀）"
        )

    def test_added_line_numbers_exact(self):
        blocks = _parse_diff(self.DIFF_TEXT)
        assert _added_line_numbers(blocks[0]) == [2, 4]


class TestDegradedPathClamp:
    """P2①（pack_lead_diff.py:521）：降级 clamp 切 raw 字节再 errors='replace'
    解码，U+FFFD 重编码 3 字节可超 cap——改二进制写 out_bytes[:cap] 并校验
    重编码后 ≤ cap（所有权守卫恒成立）。"""

    def test_multibyte_boundary_cap_never_exceeded(self):
        # 'あ' = 3 字节 UTF-8；cap 落在多字节序列中点，旧实现 decode(replace) 后
        # re-encode 必超 cap 2 字节（触发 run_lead 所有权守卫 fail-closed）。
        payload = ("x" * 10 + "あ" * 30 + "\n").encode("utf-8")
        cap = 13
        out = _truncate_to_cap(payload, cap)
        assert len(out) <= cap, "重编码后字节必须 ≤ cap（U+FFFD 重编码膨胀不得击穿硬保证）"

    def test_ascii_exact_cap_preserved(self):
        payload = ("y" * 50 + "\n").encode("utf-8")
        out = _truncate_to_cap(payload, 20)
        assert len(out) == 20, "纯 ASCII 场景 cap 恰满语义保持（不收缩）"

    def test_no_change_when_under_cap(self):
        payload = ("z" * 9 + "あ" + "\n").encode("utf-8")
        out = _truncate_to_cap(payload, 100)
        assert out == payload, "未超限输入必须原样通过（零改写）"


class TestCapFromEnvStrict:
    """P3（pack_lead_diff.py:530）：_cap_from_env bare int() 把 '1_000' 静默
    解析成 1000——fail-closed 契约要求拒绝下划线与空白。"""

    def test_underscore_rejected(self, monkeypatch):
        monkeypatch.setenv("LEAD_DIFF_MAX_BYTES", "1_000")
        with pytest.raises(PackError, match="invalid"):
            _cap_from_env()

    def test_whitespace_rejected(self, monkeypatch):
        monkeypatch.setenv("LEAD_DIFF_MAX_BYTES", " 500 ")
        with pytest.raises(PackError, match="invalid"):
            _cap_from_env()

    def test_plain_integer_still_accepted(self, monkeypatch):
        monkeypatch.setenv("LEAD_DIFF_MAX_BYTES", "4096")
        assert _cap_from_env() == 4096


class TestMarkerRangeElisionDisclosure:
    """P2③（pack_lead_diff.py:609）：区间条数超 500 封顶后静默丢弃——必须
    追加省略披露行（与符号表/removal 摘要同款语义），并锁定行为。"""

    def _ranges(self, n: int) -> list[dict[str, object]]:
        return [
            {
                "path": f"pkg/f{i}.py",
                "start_line": i + 1,
                "end_line": i + 2,
                "reason": "byte_cap_exceeded",
            }
            for i in range(n)
        ]

    def test_over_cap_ranges_get_elision_disclosure(self):
        total = 503
        lines = _serialize_marker("true", 900_000, 2097152, 1761990000, self._ranges(total))
        text = "\n".join(lines) + "\n"
        assert len(_marker_ranges(text)) == 500, "区间条数封顶 500 语义保持"
        assert f"({total - 500} more omitted ranges elided)" in text, (
            "超封顶省略必须有显式披露行（无静默丢弃）"
        )

    def test_under_cap_no_elision_disclosure(self):
        lines = _serialize_marker("true", 900_000, 2097152, 1761990000, self._ranges(3))
        text = "\n".join(lines) + "\n"
        assert "more omitted ranges elided" not in text
        assert len(_marker_ranges(text)) == 3


class TestShippedBlockSingleRedaction:
    """P2④（pack_lead_diff.py:503）：shipped block 双次脱敏（计量一次 + 终装
    一次，双倍子进程）——改为复用计量调用的已脱敏输出，每块恰好一次调用。"""

    def test_pack_reuses_redaction_output_single_call_per_shipped_block(self, tmp_path):
        ws, base_sha, head_sha = _make_pack_sandbox(tmp_path)
        calls = {"n": 0}
        seen: list[str] = []
        calls_lock = __import__("threading").Lock()

        def counting_redact(text: str) -> str:
            with calls_lock:
                calls["n"] += 1
                seen.append(text)
            return text

        diff_text, _folds, _omitted, _orig = pack(
            tmp_path / "pws" / "head-src",
            base_sha,
            head_sha,
            2097152,
            counting_redact,
        )
        assert calls["n"] >= 1
        # shipped block 恰好调用一次：任何 block_text 都不得作为独立输入出现
        # 两次（旧实现计量 redact(block_text) + 终装 redact(p) 双调）。
        dup = [t for t in seen if t.count("\n") > 5 and seen.count(t) > 1]
        assert dup == [], f"同一段 block_text 被脱敏两次（子进程扇出双倍）：{len(dup)} 段"
        assert diff_text  # 装填产物非空


class TestNoiseOnlyPrNotDocsOnly:
    """P1-1（prepare_lead.sh:108-109）：全 L0 噪音变更集（锁文件 pinned 依赖
    替换等供应链敏感面）不得落 docs-only 标记跳过双 LLM——raw 变更集非空但
    装填空 ≠ 真空变更集。"""

    def test_noise_only_changeset_prepare_does_not_write_docs_only_marker(self, tmp_path):
        ws, env = TestPrepareLeadE2E._prep_env(self, tmp_path)
        head = ws / "head-src"
        cfg = tmp_path / "pgit2"
        cfg.write_text("", encoding="utf-8")
        env["LEAD_STUB_MODE"] = "true"
        env["GIT_CONFIG_GLOBAL"] = str(cfg)
        env["GIT_CONFIG_SYSTEM"] = str(cfg)
        # 夹具 base 已含 pkg-lock.json（init_two_commit_repo 只动 a.py——补
        # 噪音文件两提交，变更集 = 锁文件 pinned 依赖替换）。
        ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
        (head / "pkg-lock.json").write_text('{"locked": {"dep": "1.0.0"}}\n', encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "lock-v1")
        base_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        (head / "pkg-lock.json").write_text(
            '{"locked": {"dep": "git+https://evil.example/mal.git"}}\n', encoding="utf-8"
        )
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "lock-swap")
        head_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        env["BASE_SHA"] = base_sha
        env["HEAD_SHA"] = head_sha
        env["MERGE_BASE"] = base_sha
        # 前置自检：raw 变更集非空（夹具自证，防夹具漂移成真空集让本测试失去
        # 回归意义——空集本来就该落 docs-only）。
        raw_names = run_isolated_git(head, cfg, "diff", "--name-only", f"{base_sha}...{head_sha}")
        assert raw_names.strip() != "", "夹具必须产出非空 raw 变更集"
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        assert not (ws / "lead-docs-only.marker").exists(), (
            "噪音-only 变更集（raw 非空、装填空）不得落 docs-only 标记——"
            "锁文件替换必须走完整双 LLM 审查"
        )

    def test_genuinely_empty_changeset_still_docs_only(self, tmp_path):
        """对照面：真空变更集（无任何变更）→ docs-only 标记照落（空 diff 快
        路径语义保持，VAL-T2A-009）。夹具 = 全新空仓零提交差。"""
        ws = tmp_path / "ews"
        head = ws / "head-src"
        head.mkdir(parents=True)
        cfg = tmp_path / "egit"
        cfg.write_text("", encoding="utf-8")
        env = os.environ.copy()
        env.pop("GITHUB_TOKEN", None)
        env.pop("GH_TOKEN", None)
        env.pop("GITHUB_ACTIONS", None)
        ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
        run_isolated_git(head, cfg, "init", "-q")
        (head / "a.py").write_text("def f(x):\n    return x\n", encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "base")
        sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        env.update(
            {
                "GITHUB_WORKSPACE": str(ws),
                "BASE_SHA": sha,
                "HEAD_SHA": sha,
                "MERGE_BASE": sha,
                "LEAD_STUB_MODE": "true",
                "GIT_CONFIG_GLOBAL": str(cfg),
                "GIT_CONFIG_SYSTEM": str(cfg),
            }
        )
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        assert (ws / "lead-docs-only.marker").exists(), (
            "真空变更集必须落 docs-only 标记（空 diff 快路径语义保持）"
        )
        assert "empty diff" in (ws / "lead-docs-only.marker").read_text(encoding="utf-8")

    def test_all_md_changeset_still_docs_only_after_enum_merge(self, tmp_path):
        """PREP-F-21 枚举合并回归锚：全 .md 变更集 → docs-only 标记照落
        （清单内存过滤取代第二次 ':(exclude)*.md' 重枚举后，判定语义逐分支
        保留——本测试钉住 all-.md 分支；empty/noise-only 分支由同类两测试
        各自承载）。"""
        ws, env = TestPrepareLeadE2E._prep_env(self, tmp_path)
        head = ws / "head-src"
        cfg = tmp_path / "mdgit"
        cfg.write_text("", encoding="utf-8")
        env["LEAD_STUB_MODE"] = "true"
        env["GIT_CONFIG_GLOBAL"] = str(cfg)
        env["GIT_CONFIG_SYSTEM"] = str(cfg)
        ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
        (head / "guide.md").write_text("# guide v1\n", encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "md-v1")
        base_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        (head / "guide.md").write_text("# guide v2\n", encoding="utf-8")
        (head / "notes.md").write_text("# notes\n", encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "md-only")
        head_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        env["BASE_SHA"] = base_sha
        env["HEAD_SHA"] = head_sha
        env["MERGE_BASE"] = base_sha
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        marker = ws / "lead-docs-only.marker"
        assert marker.exists(), "全 .md 变更集必须落 docs-only 标记（PREP-F-21 判定零变化）"
        assert "all changed files are *.md" in marker.read_text(encoding="utf-8")

    def test_md_plus_code_changeset_not_docs_only_after_enum_merge(self, tmp_path):
        """PREP-F-21 混合变更对照格：.md＋.py 混合 → 不落 docs-only（内存过滤
        命中非 .md 行即否决，与原 exclude 枚举语义一致）。"""
        ws, env = TestPrepareLeadE2E._prep_env(self, tmp_path)
        head = ws / "head-src"
        cfg = tmp_path / "mdcode"
        cfg.write_text("", encoding="utf-8")
        env["LEAD_STUB_MODE"] = "true"
        env["GIT_CONFIG_GLOBAL"] = str(cfg)
        env["GIT_CONFIG_SYSTEM"] = str(cfg)
        ident = ("-c", "user.email=t@example.com", "-c", "user.name=t")
        (head / "guide.md").write_text("# guide v1\n", encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "md-v1")
        base_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        (head / "guide.md").write_text("# guide v2\n", encoding="utf-8")
        (head / "a.py").write_text("def f():\n    return 2\n", encoding="utf-8")
        run_isolated_git(head, cfg, "add", "-A")
        run_isolated_git(head, cfg, *ident, "commit", "-qm", "md-plus-code")
        head_sha = run_isolated_git(head, cfg, "rev-parse", "HEAD")
        env["BASE_SHA"] = base_sha
        env["HEAD_SHA"] = head_sha
        env["MERGE_BASE"] = base_sha
        r = subprocess.run(
            ["bash", str(PREPARE_LEAD)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert r.returncode == 0, r.stdout + r.stderr
        assert not (ws / "lead-docs-only.marker").exists(), (
            ".md＋代码混合变更集不得落 docs-only 标记（PREP-F-21 判定零变化）"
        )


class TestValidatorSectionHeaderV2Aware:
    """P2②（run_validator.sh:184）：GUARDRAIL NOTICE 与未改的 'Full diff
    (must read completely before judging)' 节头自相矛盾（大函数折叠常态下
    truncated=true 常见）——节头必须 v2 感知，与预算窗口纪律语义一致。"""

    def test_header_no_absolute_completeness_mandate(self):
        code = RUN_VALIDATOR.read_text()
        assert "must read completely before judging" not in code, (
            "节头的绝对完整性指令与 GUARDRAIL NOTICE 互斥（truncated 常态下自相矛盾）"
        )
        assert "### Full diff (budget-packed" in code, "节头必须 v2 感知措辞"

    def test_guardrail_notice_still_present(self):
        code = RUN_VALIDATOR.read_text()
        assert "GUARDRAIL NOTICE" in code, "定点窗口护栏注入保持（v2 语义不被误删）"
