"""T5/T6 契约测试：班长制两段式提示词成文面（lead-prompts-and-security-droid）。

T5（VAL-PIPE-003/004 提示词面）：
- `lead-review-prompt.md`（Pass 1 班长）：JSON 产物契约（review_candidates
  形状）、P0-P3 severity rubric（自分片时代平移后为真源；平移源文件
  已随 retire-shards-and-archive 退役）、
  20 条预算、禁发帖指令、读过的文件清单落 meta。
- `validator-prompt.md`（Pass 2 复核）：逐条裁决、保序、未读完全量 diff 不得
  裁决、严格批准规则（只放行愿意署名发出的条目）、review_validated 形状。

T6（VAL-PIPE-005 安全子代理定义）：
- `.github/review/droids/security-reviewer.md`：存在、frontmatter
  model:inherit、tools 白名单（Read/Grep/Glob/LS/Skill）、STRIDE 方法论、
  输出格式锚（[P0-P3] [security] 前缀 + 空数组=干净）。

判别力：默认锁仓内当前三件；这些文件缺失或锚漂移即红（TDD 先红后绿，
lead-prompts-and-security-droid worker 落地三件后转绿）。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
LEAD_PROMPT_PATH = REPO_ROOT / ".github" / "review" / "lead-review-prompt.md"
VALIDATOR_PROMPT_PATH = REPO_ROOT / ".github" / "review" / "validator-prompt.md"
SECURITY_DROID_PATH = REPO_ROOT / ".github" / "review" / "droids" / "security-reviewer.md"

# severity rubric（P0-P3 定义；分片时代平移源已随 retire-shards-and-archive
# 退役，rubric 真源 = lead 提示词本体——改字即断，
# 防 rubric 无声漂移）

RUBRIC_LINES = [
    "- **P0**: Critical — security vulnerability, data loss, crash in production.",
    "- **P1**: High — correctness bug, logic error, missing error handling; "
    "**also** performance issues that could materially impact users or SLOs "
    "(latency, capacity, cost under real traffic).",
    "- **P2**: Medium — other performance or maintainability concerns that are "
    "real but not clearly user-impacting.",
    "- **P3**: Low — style, minor improvement, suggestion.",
]

LEAD_PROMPT_PATH_STR = str(LEAD_PROMPT_PATH.relative_to(REPO_ROOT))
VALIDATOR_PROMPT_PATH_STR = str(VALIDATOR_PROMPT_PATH.relative_to(REPO_ROOT))


@pytest.fixture(scope="module")
def lead_prompt() -> str:
    return LEAD_PROMPT_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def validator_prompt() -> str:
    return VALIDATOR_PROMPT_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def security_droid() -> str:
    return SECURITY_DROID_PATH.read_text(encoding="utf-8")


# ─────────────────────────── T5: lead prompt ───────────────────────────


class TestLeadPromptContract:
    """T5a：班长提示词契约锚（VAL-PIPE-003 提示词面）。"""

    def test_file_exists(self) -> None:
        assert LEAD_PROMPT_PATH.is_file(), f"缺少班长提示词: {LEAD_PROMPT_PATH_STR}"

    def test_json_output_contract(self, lead_prompt: str) -> None:
        assert "You MUST respond with a valid JSON object" in lead_prompt
        # review_candidates 顶层契约键（run_lead.sh 提取侧硬校验同款）
        for key in ('"version"', '"meta"', '"comments"', '"reviewSummary"'):
            assert key in lead_prompt, f"JSON 契约缺顶层键: {key}"

    def test_comment_shape_contract(self, lead_prompt: str) -> None:
        # 适配器消费面：body 前缀承载 severity、path/line/side 是发布锚
        for key in ('"path"', '"body"', '"line"', '"side"'):
            assert key in lead_prompt, f"comments 条目契约缺键: {key}"
        assert '"RIGHT"' in lead_prompt, "side 锚定 RIGHT（publish_findings 现行锚定面）"

    def test_severity_prefix_carries_rating(self, lead_prompt: str) -> None:
        # severity 不是独立字段：body 前缀 [P0]|[P1]|[P2]|[P3]
        assert "[P0]" in lead_prompt and "[P3]" in lead_prompt
        assert re.search(r"\`\[P[0-3]\]", lead_prompt), "body 前缀 [Px] 示例缺失"

    @pytest.mark.parametrize("line", RUBRIC_LINES)
    def test_rubric_migrated_verbatim(self, lead_prompt: str, line: str) -> None:
        assert line in lead_prompt, f"P0-P3 rubric 未逐字平移: {line[:40]}..."

    def test_findings_budget_20(self, lead_prompt: str) -> None:
        # round-6 P3：\b20\b 单锚会被任意 "20"（行号/超时值）满足——锚预算句本体。
        assert re.search(
            r"at most 20 (candidate )?(comments|findings|items)", lead_prompt, re.IGNORECASE
        ), "20 条预算句锚缺失（at most 20 …）"
        assert "budget" in lead_prompt.lower(), "预算指令段缺失"

    def test_no_posting_directive(self, lead_prompt: str) -> None:
        # 禁发帖：Pass 1 不得发布评论（工具层 + 提示词层双重禁令的提示词面）。
        # round-5 P1：只匹配肯定语态（"Publishing note …"）会掩盖指令被删——
        # 必须锁否定句式 directive。
        assert re.search(
            r"do not (post|comment|publish)|must not (post|publish)",
            lead_prompt.lower(),
        ), "禁发帖指令缺失（需否定句式 directive，肯定语态不算）"

    def test_meta_files_read_manifest(self, lead_prompt: str) -> None:
        # 覆盖审计面：读过的文件清单落 meta（architecture §6 班长漏审预案）。
        # round-6 P3：键名锚会被 JSON 示例单独满足——补指令句锚（删 Coverage
        # Ledger 指令段时必须红）。
        assert re.search(r"`?filesRead`?", lead_prompt), "meta.filesRead 契约锚缺失"
        assert re.search(
            r"track|record|list.{0,30}files (you|personally) read|files you (personally )?read",
            lead_prompt,
            re.IGNORECASE,
        ), "filesRead 指令句锚缺失（键名在板但指令段可被删）"

    def test_subagent_dispatch_directive(self, lead_prompt: str) -> None:
        # 子代理调度：Task 派代码审查子代理（分工自定）+ 安全子代理同轮并行
        assert "Task" in lead_prompt, "Task 派发指令缺失"
        assert re.search(r"security[- ]review", lead_prompt, re.IGNORECASE), (
            "安全子代理调度指令缺失"
        )
        assert re.search(r"parallel|same round|in parallel", lead_prompt, re.IGNORECASE), (
            "同轮并行指令缺失"
        )

    def test_gdr03_prompts_carry_no_tier_scripture(
        self, lead_prompt: str, validator_prompt: str
    ) -> None:
        """刀1 1a T4 既有面（GDR-03 裁定，2026-11-06 大哥裁）：tier 字段＝schema
        预留位、无消费者，1a 零 prompt 分级工作量——两提示词不得出现 tier /
        存量 / 分级裁定指令（1.1③ 按裁定废止；后续刀位如需分级工作量，随该刀
        一并更新本锁）。enum 锁与承接字段宽容语义在 T3
        (tests/test_review_summary_contract.py)。"""
        for name, text in (("lead", lead_prompt), ("validator", validator_prompt)):
            assert not re.search(r"tier|存量|fast_track|deep_review", text, re.IGNORECASE), (
                f"GDR-03: {name} 提示词出现分级裁定字样（1a 零 prompt 分级工作量）"
            )


# ─────────────── T4 扩：BYOM engine pin 静态锁（incoming M-TIERS 承接）───────────────


LEAD_WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "droid-review-lead.yml"
BYOM_ACTION_REL = ".github/actions/setup-byom-go-github"


class TestByomEnginePinStaticLock:
    """刀1 1a T4 扩（incoming M-TIERS:engine_pin_head_override_risk 承接，
    补正一⑤ F5；GDR-03 未触及此件）：setup-byom-go-github 恒 ./engine/ 引用
    （lead.yml :353/:716 形态）+ engine pin 缺失显式红（:342-345/:659-663
    守卫段在案）。head→engine 覆盖自 P1 起整体废除，head 引用形态不得回流。
    """

    def test_setup_byom_always_engine_ref(self) -> None:
        text = LEAD_WORKFLOW_PATH.read_text(encoding="utf-8")
        uses_lines = [ln for ln in text.splitlines() if "uses:" in ln and BYOM_ACTION_REL in ln]
        assert len(uses_lines) == 2, f"setup-byom 调用点应恰为两处: {uses_lines}"
        for ln in uses_lines:
            assert f"uses: ./engine/{BYOM_ACTION_REL}" in ln, (
                f"setup-byom 必须恒用 engine pin 引用: {ln}"
            )
        assert f"uses: ./{BYOM_ACTION_REL}" not in text, (
            "head 覆盖引用形态回流（head→engine 覆盖已废除）"
        )

    def test_engine_pin_missing_fails_closed(self) -> None:
        text = LEAD_WORKFLOW_PATH.read_text(encoding="utf-8")
        guard = f"if [ ! -f engine/{BYOM_ACTION_REL}/action.yml ]; then"
        assert text.count(guard) == 2, "engine pin 缺失守卫段应恰为两处（两段 BYOM 装填）"
        assert text.count(f"engine pin ({BYOM_ACTION_REL}) missing") == 2, (
            "engine pin 缺失显式红 ::error 文案缺失"
        )


# ───────────────────────── T5: validator prompt ─────────────────────────


class TestValidatorPromptContract:
    """T5b：validator 提示词契约锚（VAL-PIPE-004 提示词面）。"""

    def test_file_exists(self) -> None:
        assert VALIDATOR_PROMPT_PATH.is_file(), f"缺少复核提示词: {VALIDATOR_PROMPT_PATH_STR}"

    def test_json_output_contract(self, validator_prompt: str) -> None:
        assert "You MUST respond with a valid JSON object" in validator_prompt
        # review_validated 顶层契约键（run_validator.sh 提取侧硬校验同款）
        for key in ('"version"', '"meta"', '"results"', '"reviewSummary"'):
            assert key in validator_prompt, f"JSON 契约缺顶层键: {key}"

    def test_results_entry_shape(self, validator_prompt: str) -> None:
        for key in ('"status"', '"comment"', '"candidate"', '"reason"'):
            assert key in validator_prompt, f"results 条目契约缺键: {key}"

    def test_per_candidate_in_order(self, validator_prompt: str) -> None:
        # round-6 P3：裸 "order" 子串会被 reorder/border 满足——锁保序语义本体。
        assert re.search(
            r"original order|same order|in order|no reordering|preserve.{0,20}order",
            validator_prompt,
            re.IGNORECASE,
        ), "保序指令缺失"
        assert re.search(
            r"every (candidate|entry)|each (candidate|entry)", validator_prompt, re.IGNORECASE
        ), "逐条裁决指令缺失"

    def test_must_read_full_diff_before_judging(self, validator_prompt: str) -> None:
        assert re.search(
            r"must read the (entire|full|complete) diff", validator_prompt, re.IGNORECASE
        ), "「读完全量 diff 才许裁决」指令缺失"
        assert re.search(
            r"before (issuing|making|adjudicating|emitting|judging)",
            validator_prompt,
            re.IGNORECASE,
        ), "裁决前置条件表述缺失"

    def test_strict_approval_rule(self, validator_prompt: str) -> None:
        # 严格批准：只放行愿意署名发出的条目
        assert re.search(
            r"willing to (sign|stand behind|endorse|defend)", validator_prompt, re.IGNORECASE
        ), "署名放行规则缺失"

    def test_unknown_status_is_rejected(self, validator_prompt: str) -> None:
        assert re.search(r"unknown status", validator_prompt, re.IGNORECASE), (
            "未知 status 按 rejected 契约缺失"
        )
        assert "rejected" in validator_prompt

    def test_approved_is_release_gate(self, validator_prompt: str) -> None:
        assert re.search(
            r"only .*approved.*publish|approved.*only .*publish|only .*approved.*release",
            validator_prompt,
            re.IGNORECASE,
        ), "approved 唯一发布闸门表述缺失"

    def test_validator_no_posting_and_no_token_directives(self, validator_prompt: str) -> None:
        """round-6 P3：validator 提示词的禁发帖/无 token 指令锚——与 lead 侧
        同等强度（round-5 P1 只硬化了 lead 面）。否定句式才算指令在板。"""
        low = validator_prompt.lower()
        assert re.search(
            r"never (attempt to )?(post|comment|publish)|do not (post|comment|publish)", low
        ), "validator 禁发帖否定指令缺失"
        assert re.search(r"no (github )?token|without (a )?(github )?token|token[- ]free", low), (
            "validator 无 token 环境指令缺失"
        )


# ─────────────────────── T6: security-reviewer droid ───────────────────────


def _droid_frontmatter(text: str) -> str:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        pytest.fail("security-reviewer.md 缺 YAML frontmatter")
    return match.group(1)


def _droid_frontmatter_dict(text: str) -> dict:
    import yaml

    front = _droid_frontmatter(text)
    parsed = yaml.safe_load(front)
    assert isinstance(parsed, dict), f"frontmatter 必须解析为 dict: {parsed!r}"
    return parsed


class TestSecurityReviewerDroidContract:
    """T6：安全子代理定义契约锚（VAL-PIPE-005）。"""

    def test_file_exists(self) -> None:
        assert SECURITY_DROID_PATH.is_file(), f"缺少安全子代理定义: {SECURITY_DROID_PATH}"

    def test_model_inherit(self, security_droid: str) -> None:
        front = _droid_frontmatter(security_droid)
        assert re.search(r"^model:\s*inherit\s*$", front, re.MULTILINE), (
            "frontmatter 必须 model: inherit（Pass 1 同模型决策 #3）"
        )
        assert "claude-" not in front, "安全子代理不得钉具体模型"

    def test_tools_whitelist(self, security_droid: str) -> None:
        front = _droid_frontmatter_dict(security_droid)
        # 排他性白名单（shard-39 P1）：解析整个 frontmatter 后断言工具集恰好
        # 等于预期集——增量黑名单（不在行内即过）对新增能力工具（Bash/
        # WebFetch/发帖类）不设防，漂移守卫必须锁死全集；块序列形态同样覆盖。
        tools_list = front.get("tools")
        assert isinstance(tools_list, list), f"tools 必须是列表: {tools_list!r}"
        assert set(tools_list) == {"Read", "Grep", "Glob", "LS", "Skill"}, (
            f"安全子代理 tools 恰为只读侦察五件套，实际: {sorted(tools_list)}"
        )

    def test_stride_methodology(self, security_droid: str) -> None:
        for letter, word in (
            ("S", "Spoofing"),
            ("T", "Tampering"),
            ("R", "Repudiation"),
            ("I", "Information Disclosure"),
            ("D", "Denial of Service"),
            ("E", "Elevation of Privilege"),
        ):
            assert word in security_droid, f"STRIDE 缺 {letter}: {word}"

    def test_output_format_prefix(self, security_droid: str) -> None:
        assert "[security]" in security_droid, "输出格式锚 [security] 标签缺失"
        assert re.search(r"\[P[0-3]\]", security_droid), "[P0-P3] 前缀锚缺失"

    def test_empty_array_means_clean(self, security_droid: str) -> None:
        assert '"securityFindings": []' in security_droid, "空数组=干净契约锚缺失"
        assert re.search(r"clean", security_droid, re.IGNORECASE), "clean 语义缺失"

    def test_scope_limited_to_diff(self, security_droid: str) -> None:
        # round-5 P2：只要求 "diff" 字样会被 frontmatter 描述文本满足——范围
        # 限制短语本体必须锚定（删「只审 diff hunks」约束时本测试必须红）。
        assert re.search(r"review only the (provided )?diff", security_droid, re.IGNORECASE), (
            "范围锚（Review ONLY the provided diff）缺失"
        )
