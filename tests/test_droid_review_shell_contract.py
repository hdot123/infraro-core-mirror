"""B 先行契约：droid-review.yml 瘦 Actions 壳 + 单源 lead 两段式 + 本地聚合。

锁定：
- 触发面：pull_request_target（原生 head check）+ workflow_run(Quality Gate kick)
  + workflow_dispatch；**禁止** pull_request（已摘：消 gate-align 假绿 + PR∥PRT 互砍）
- gh api 数据面取数策略（S2 成文政策，2026-10-28 裁定维持）：
  `gh api` 命令侧禁携带 `--arg`/`--argjson`（gh CLI 的 api 子命令无此二旗标，
  组合形态在参数解析层直接报错而非静默产出；kick 腿现存 3 行休眠缺陷由
  #490 修复，守卫以特征清单豁免、清单外组合行即红）；裸 `--jq '<expr>'`
  合规且是 workflow 现存大量合法用法（preflight 判定、kick 反查等），
  守卫只锁组合不禁裸 --jq；需要变量绑定时管道到本地 jq
  （`gh api ... | jq --arg ...`）。
- workflow_run 仅 kick-after-qg（rerun PRT）；禁 rollup 长等 / 刮日志认 PR
- concurrency 组键强制 PR 号 + live|kick 分桶；禁 head_branch / github.ref 回落
- 聚合 job key+name `droid-review` 留壳本地（ruleset 23079535）
- 无 pr-head-check-mirror（禁双写）
- artifact 前缀 `droid-review-debug-`
- 凭证显式传递（SNAKE-CONVERGENCE）
- authorization-gate 载体内联单源（INFRA-1317；分片载体已随
  retire-shards-and-archive 退役，载体现为 lead + pipeline + cleanup + 模板）
"""

import re
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
SHELL_YML = REPO_ROOT / ".github/workflows/droid-review.yml"
LEAD_YML = REPO_ROOT / ".github/workflows/droid-review-lead.yml"
GATE_REUSABLE_YML = REPO_ROOT / ".github/workflows/engine-authorization-gate.yml"
GATE_COMPOSITE_DIR = REPO_ROOT / ".github/actions/engine-authorization-gate"
GATE_CARRIER_RELS = (
    ".github/workflows/auto-merge-pipeline.yml",
    ".github/workflows/branch-cleanup.yml",
    "docs/onboarding/templates/branch-cleanup.thin-caller.yml",
    ".github/workflows/droid-review-lead.yml",
)

# 壳残留分片业务体结构禁令（班长换装 2026-10-29 后为负向防回潮面：
# 分片实现件已随 retire-shards-and-archive 退役，任何回潮（壳内联或注释
# 引用活代码路径）即红。分片入口文件名由显式 stem→filename 映射构造
# （round-6 P3：startswith 推断扩展名在命名约定破坏时产出不存在的文件名、
# 静默作废该条目——映射保持字面等价且不把已退役文件名写成活引用）。
_SHARD_ENTRY_FILES = (
    "plan_" + "shards" + ".py",
    "run_" + "shard" + ".sh",
)
SHARD_BODY_RESIDUE_PATTERNS = (
    *_SHARD_ENTRY_FILES,
    "Install Droid CLI",
    "Setup BYOM",
    "Upload file statuses",
)


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _triggers(doc: dict) -> dict:
    return doc.get(True) or doc.get("on") or {}


def _strip_inline_comment(line: str) -> str:
    """去掉行尾 # 注释（尊重引号），防 S2 用注释切开 --jq / --arg。

    （#490 round-4 P2 实证：仅剥全行注释时 `gh api ... --jq 'e' # 注` 续行
    `--arg` 可绕过同行组合判定。）
    """
    out: list[str] = []
    in_s = in_d = False
    for c in line:
        if c == "'" and not in_d:
            in_s = not in_s
        elif c == '"' and not in_s:
            in_d = not in_d
        elif c == "#" and not in_s and not in_d:
            break
        out.append(c)
    return "".join(out).rstrip()


def _logical_shell_lines(script: str) -> list[str]:
    """拼续行、丢全行/行内注释，供 S2 逻辑行判定与 kick 腿 `| jq` 断言。

    续行拼接防 `gh api ... \\` + 下一行 `--arg` 的拆行逃逸（#490 round-1
    P2 实证：按物理行判定时 workflow 主流续行风格完全绕开守卫）。
    """
    out: list[str] = []
    buf = ""
    for raw in script.splitlines():
        stripped = _strip_inline_comment(raw.strip())
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.endswith("\\"):
            buf += stripped[:-1] + " "
            continue
        buf += stripped
        out.append(buf)
        buf = ""
    if buf:
        out.append(buf)
    return out


def _split_unquoted_pipes(line: str) -> list[str]:
    """按「不在引号内」的 | 切段（round-3 P1：引号内的 jq 管道不是 shell 管道）。

    `gh api ... --jq '.check_runs[] | length' --arg ...` 中单引号里的 | 属 jq
    表达式，不能切段——原 split("|",1)[0] 会把 --arg 丢进被丢弃段而漏判。
    仅认未加引号的 | 为命令分隔（引号未闭合到行尾时，此前已遇到的未引号 |
    已按分隔处理——跨行 jq 表达式的开引号不影响其左侧管道的切分）。
    """
    segments: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    for ch in line:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            buf.append(ch)
        elif ch == "\\":
            buf.append(ch)
        elif ch == "|":
            segments.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    segments.append("".join(buf))
    return segments


def _gh_api_arg_offender(logical_line: str) -> bool:
    """S2 判别式：任一 gh api 命令段（未加引号管道切分）携带 --arg/--argjson 即违例。

    政策（见模块 docstring）：只锁组合不禁裸 --jq；grep 到裸 --jq 不报警。
    判定域=未加引号 | 切出的各命令段：`gh api ... | jq --arg` 的 --arg 绑在
    本地 jq 上属合规推荐写法，不得误伤；引号内 jq 表达式的 | 不是分隔符。
    令牌化匹配防 `--argx` 类前缀误伤。
    """
    for segment in _split_unquoted_pipes(logical_line):
        tokens = {t.strip("'\"") for t in segment.split()}
        if "gh api" in segment and bool(tokens & {"--arg", "--argjson"}):
            return True
    return False


class TestDroidReviewShellContract:
    def test_shell_triggers_b_form(self) -> None:
        """PRT + QG workflow_run kick + dispatch；禁止 pull_request（第一刀）。"""
        triggers = _triggers(_load(SHELL_YML))
        # 闭集：仅允许三触发；新增任意 key（schedule/workflow_call/…）即红
        assert set(triggers) == {
            "pull_request_target",
            "workflow_run",
            "workflow_dispatch",
        }
        wr = triggers["workflow_run"]
        assert wr["workflows"] == ["Quality Gate"]
        jobs = _load(SHELL_YML)["jobs"]
        assert "kick-after-qg" in jobs
        assert "preflight" in jobs
        preflight_if = str(jobs["preflight"].get("if", ""))
        assert "pull_request_target" in preflight_if
        # spacing-immune：禁再引入 pull_request 准入（不含 pull_request_target）
        preflight_norm = " ".join(preflight_if.replace('"', "'").split())
        assert re.search(r"event_name\s*==\s*'pull_request'(?!_)", preflight_norm) is None
        assert "workflow_run" not in preflight_if
        kick_if = str(jobs["kick-after-qg"].get("if", ""))
        assert "workflow_run" in kick_if
        assert "Quality Gate" in kick_if
        # S1：真绿 QG 常为 event==workflow_run；须 OR 联结（禁 && 静默永不 kick）
        kick_if_n = " ".join(kick_if.replace('"', "'").split())
        assert re.search(
            r"event\s*==\s*'pull_request'\s*\|\|[\s\S]*?event\s*==\s*'workflow_run'",
            kick_if_n,
        ), f"S1: pull_request/workflow_run 须 OR 联结: {kick_if_n}"
        lead_if = " ".join(str(jobs["lead"].get("if", "")).split())
        assert "needs.preflight.outputs.ready == 'true'" in lead_if

    def test_kick_no_sparse_checkout_on_shared_work(self) -> None:
        """P1：kick 禁 sparse——共享 pve _work 铁律（#48）；全量 checkout 即可。"""
        kick = _load(SHELL_YML)["jobs"]["kick-after-qg"]
        raw = SHELL_YML.read_text(encoding="utf-8")
        # 锁定 kick job 结构无 sparse 输入（注释可提禁令，parsed with 不得含）
        for step in kick.get("steps") or []:
            with_block = step.get("with") or {}
            assert "sparse-checkout" not in with_block, (
                "kick-after-qg 禁 sparse-checkout（会写 core.sparseCheckout=true）"
            )
            assert "sparse-checkout-cone-mode" not in with_block
        # 防注释外再引入：kick 段到下一 job 不得出现 sparse-checkout: 键
        kick_chunk = raw.split("kick-after-qg:", 1)[1].split("\n  preflight:", 1)[0]
        assert "sparse-checkout:" not in kick_chunk
        assert "sparse-checkout-cone-mode:" not in kick_chunk
        # 仍须全量 checkout（取空信封脚本）+ 前置 Workspace guard
        uses = [str(s.get("uses", "")) for s in (kick.get("steps") or [])]
        assert any(u.startswith("actions/checkout") for u in uses)
        assert any(
            "sparse" in str(s.get("name", "")) and "Workspace" in str(s.get("name", ""))
            for s in (kick.get("steps") or [])
        )

    def test_kick_correlates_by_pr_not_log_scrape(self) -> None:
        """kick 用 Actions API + PR 号关联；禁刮 job 日志认 PR。"""
        kick = _load(SHELL_YML)["jobs"]["kick-after-qg"]
        runs = "\n".join(str(s["run"]) for s in (kick.get("steps") or []) if "run" in s)
        # 复用模块级 helper（INFRA-1533：原嵌套副本与 L59/L78 定义同源重复，
        # 触发 CODE_HYGIENE_DUPLICATE_BLOCK）
        logical = _logical_shell_lines(runs)
        assert "event=pull_request_target" in runs
        assert "pull_requests" in runs
        assert "gh run rerun" in runs
        # live|kick 分桶后：只 rerun completed；在飞 PRT 则 exit 0（勿红 kick）
        assert '.status == "completed"' in runs
        assert "still in-flight" in runs
        assert "/logs" not in runs
        assert "Cheap-gates preflight for PR #" not in runs
        assert "MAX_ATTEMPTS=200" not in runs
        # S2：禁 gh api（含续行 + 行内注释切开）夹带 --jq --arg*；须管道到 jq
        assert any("| jq" in ln or "|jq" in ln for ln in logical), "S2: 非注释逻辑行须含 | jq 管道"
        for ln in logical:
            assert not ("gh api" in ln and "--jq" in ln and "--arg" in ln), (
                f"S2: gh api 逻辑行夹带 --jq --arg*: {ln}"
            )
        # S5：空信封走 scripts/kick_after_qg_empty_envelope.sh（短路+预算+近 tip）；
        # 禁 check-suites；禁信封 SHA commits/pulls；closed skip 仍在 workflow
        joined = "\n".join(logical)
        assert "check-suites" not in joined
        assert "kick_after_qg_empty_envelope.sh" in joined
        assert "nothing to kick" in joined or "empty-envelope resolve" in joined
        assert "commits/${ENVELOPE_SHA}/pulls" not in joined
        assert 'commits/"${ENVELOPE_SHA}"/pulls' not in joined
        assert "PR #${PR_NUMBER} fetch failed" in joined  # state 探测 fail loud
        assert "state=${PR_STATE" in joined or "state=${PR_STATE:-unknown}" in joined
        perms = kick.get("permissions") or {}
        assert perms.get("checks") == "read"
        # script itself holds probe semantics
        script = (REPO_ROOT / "scripts" / "kick_after_qg_empty_envelope.sh").read_text(
            encoding="utf-8"
        )
        assert "check_name=quality-gate" in script
        assert "KICK_MAX_API_CALLS" in script
        assert "probe budget exhausted" in script
        assert "cannot be a PR head" in script
        assert "already carries quality-gate" in script
        assert "tail -n" in script  # P2: near-tip, not oldest page-1
        assert "check-suites" not in script

    def test_shell_concurrency_pr_keyed_no_main_fallback(self) -> None:
        """组键强制 PR 号 + live|kick 分桶；禁 head_branch 回落；cancel 仅同桶。"""
        conc = _load(SHELL_YML).get("concurrency", {})
        assert conc.get("cancel-in-progress") is True
        group = conc.get("group", "")
        assert "droid-review-pr-" in group
        assert "pull_request.number" in group or "pull_requests[0].number" in group
        assert "inputs.pr_number" in group
        assert "orphan-" in group or "run_id" in group
        # NEW-1：锁表达式形态（禁只查字面量——常量 'live' 后缀会静默回退互砍）
        assert "github.event_name == 'workflow_run' && 'kick' || 'live'" in group or (
            'github.event_name == "workflow_run" && "kick" || "live"' in group
        )
        assert "head_branch" not in group
        assert "github.ref" not in group

    def test_shell_workflow_name_unchanged(self) -> None:
        assert _load(SHELL_YML)["name"] == "Droid Auto Review"

    def test_shell_has_no_inline_shard_jobs(self) -> None:
        jobs = _load(SHELL_YML)["jobs"]
        for banned in ("setup", "plan-shards", "review-shard"):
            assert banned not in jobs, f"壳残留内联分片 job：{banned}"
        raw = SHELL_YML.read_text(encoding="utf-8")
        for pattern in SHARD_BODY_RESIDUE_PATTERNS:
            assert pattern not in raw, f"壳残留分片业务体结构：{pattern}"

    def test_shell_calls_lead_exactly_once(self) -> None:
        """班长换装（2026-10-29）：壳单点调用 lead reusable；shards 调用退役。"""
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert raw.count("uses: ./.github/workflows/droid-review-lead.yml") == 1
        assert _load(SHELL_YML)["jobs"]["lead"]["uses"].endswith(
            ".github/workflows/droid-review-lead.yml"
        )
        assert "-shards.yml" not in raw, "shards 调用已退役（单 tag 姿态），壳内回潮即双管线并行"

    def test_shell_forwards_budget_vars_and_dispatch_inputs(self) -> None:
        with_block = _load(SHELL_YML)["jobs"]["lead"]["with"]
        assert with_block["lead_timeout_minutes"] == "${{ vars.LEAD_TIMEOUT_MINUTES || '60' }}"
        assert (
            with_block["validator_timeout_minutes"]
            == "${{ vars.VALIDATOR_TIMEOUT_MINUTES || '40' }}"
        )
        assert with_block["lead_max_turns"] == "${{ vars.LEAD_MAX_TURNS || '100' }}"
        assert with_block["validator_max_turns"] == "${{ vars.VALIDATOR_MAX_TURNS || '40' }}"
        assert "preflight.outputs.pr_number" in with_block["pr_number"]
        assert "preflight.outputs.head_sha" in with_block["head_sha"]
        # round-6 P3：正向断言只可加不可减——退役的 shard_* inputs 残留
        # （继续向 lead reusable 传未知 input）也必须红。
        for retired in (
            "shard_max_files",
            "shard_max_count",
            "shard_max_parallel",
            "shard_timeout_minutes",
        ):
            assert retired not in with_block, f"退役 shard input 残留: {retired}"

    def test_shell_passes_all_lead_secrets_snake_form(self) -> None:
        secrets_block = _load(SHELL_YML)["jobs"]["lead"]["secrets"]
        assert set(secrets_block.keys()) == {
            "factory_api_key",
            "go_github_run_token",
            "worker_ci_key",
        }
        assert secrets_block["factory_api_key"] == "${{ secrets.FACTORY_API_KEY }}"

    def test_aggregate_job_key_name_and_always_check(self) -> None:
        """聚合 job key+display name `droid-review`；PRT/dispatch always 真跑。"""
        agg = _load(SHELL_YML)["jobs"]["droid-review"]
        assert agg.get("name") == "droid-review"
        agg_if = " ".join(str(agg.get("if", "")).split())
        assert "always()" in agg_if
        assert "pull_request_target" in agg_if
        assert "workflow_dispatch" in agg_if
        # 第一刀：禁 pull_request 聚合路径（spacing-immune；不含 pull_request_target）
        assert re.search(r"event_name\s*==\s*'pull_request'(?!_)", agg_if.replace('"', "'")) is None
        assert "needs.preflight.result == 'success'" in agg_if
        needs = agg.get("needs")
        # 班长换装：needs 列表恰为 preflight+lead（上游调用 job 名 shards → lead）
        assert list(needs) == ["preflight", "lead"]
        assert agg.get("runs-on") == ["pve-linux"]
        runs = "\n".join(str(s["run"]) for s in (agg.get("steps") or []) if "run" in s)
        assert "NOT_READY" in runs
        # gate-align 假绿文案不得残留
        assert "cutover transition" not in runs
        assert "no secrets/LLM" not in runs

    def test_lead_job_gated_on_cheap_gates(self) -> None:
        lead_if = " ".join(str(_load(SHELL_YML)["jobs"]["lead"].get("if", "")).split())
        assert "needs.preflight.outputs.ready == 'true'" in lead_if
        assert "processing" not in SHELL_YML.read_text(encoding="utf-8")

    def test_aggregate_permissions_unchanged(self) -> None:
        agg = _load(SHELL_YML)["jobs"]["droid-review"]
        assert agg["permissions"] == {
            "contents": "read",
            "pull-requests": "write",
            "issues": "write",
            "actions": "write",
        }

    def test_no_mirror_job_sole_writer(self) -> None:
        """B：单一写者；禁 pr-head-check-mirror job / REST PATCH|POST check。"""
        jobs = _load(SHELL_YML)["jobs"]
        assert "pr-head-check-mirror" not in jobs
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert "\n  pr-head-check-mirror:" not in raw
        assert "name: pr-head-check-mirror" not in raw
        assert "--method PATCH" not in raw
        assert "--method POST" not in raw
        assert not (REPO_ROOT / ".github/workflows/droid-review-pr-rollup.yml").exists()

    def test_aggregate_restores_base_checkout_and_venv(self) -> None:
        agg = _load(SHELL_YML)["jobs"]["droid-review"]
        steps = agg.get("steps") or []
        names = [str(s.get("name", "")) for s in steps]
        guard_at = next(i for i, n in enumerate(names) if "Guard upstream job failures" in n)

        checkout_at = next(
            (
                i
                for i, s in enumerate(steps[:guard_at])
                if str(s.get("name", "")) == "Checkout repository (BASE)"
            ),
            None,
        )
        assert checkout_at is not None, "聚合 job guard 前缺 'Checkout repository (BASE)' 步"
        checkout = steps[checkout_at]
        assert str(checkout["with"]["ref"]) == "${{ needs.lead.outputs.base_sha }}"
        assert checkout["uses"].startswith("actions/checkout@")

        venv_at = next(
            (
                i
                for i, s in enumerate(steps[:guard_at])
                if str(s.get("name", "")) == "Setup venv (per-run isolation)"
            ),
            None,
        )
        assert venv_at is not None, "聚合 job guard 前缺 'Setup venv (per-run isolation)' 步"
        assert str(steps[venv_at]["uses"]) == "./.github/actions/setup-venv"

        guard_step_at = next(
            (
                i
                for i, s in enumerate(steps[:guard_at])
                if "Workspace guard" in str(s.get("name", ""))
            ),
            None,
        )
        assert guard_step_at is not None, "聚合 job 缺 workspace 残留排毒步"
        assert guard_step_at < checkout_at < venv_at, "排毒 → checkout → venv 步序必须与基线一致"

    def test_lead_reusable_declares_base_sha_output(self) -> None:
        """round-6 P2：聚合 checkout 消费 needs.lead.outputs.base_sha——reusable
        必须声明同名 workflow_call output（缺声明 → ref 解析为空 → 聚合静默
        checkout 错误基线）。"""
        lead = _load(LEAD_YML)
        triggers = lead.get(True) or lead.get("on") or {}
        outputs = (triggers.get("workflow_call") or {}).get("outputs") or {}
        assert "base_sha" in outputs, "lead reusable 缺 base_sha output 声明"
        value = str(outputs["base_sha"].get("value") or "")
        assert value.strip(), "base_sha output 缺 value 映射"

    def test_aggregate_artifact_pattern_lead(self) -> None:
        """班长换装（VAL-PIPE-011）：前缀 droid-review-debug- 不变，工件段名
        shard → lead；壳侧不得再引用 shard 工件面。"""
        raw = SHELL_YML.read_text(encoding="utf-8")
        assert "droid-review-debug-${{ github.run_id }}-lead*" in raw
        assert "-shard-*" not in raw
        lead_raw = LEAD_YML.read_text(encoding="utf-8")
        assert "droid-review-debug-${{ github.run_id }}-lead" in lead_raw, (
            "lead reusable 上传名缺 droid-review-debug-<run_id>-lead 锚"
        )
        # 上传面仍在 reusable 内（与 shard 时代同构：聚合只下载）
        assert "actions/upload-artifact@" in lead_raw

    def test_auto_resolve_chain_preserved(self) -> None:
        job = _load(SHELL_YML)["jobs"]["auto-resolve-threads"]
        needs = job["needs"]
        assert set(needs) == {"preflight", "droid-review", "lead"}
        resolve_if = " ".join(str(job.get("if", "")).split())
        assert "needs.droid-review.result == 'success'" in resolve_if
        assert "needs.preflight.outputs.ready == 'true'" in resolve_if


class TestS2GhApiNoArgFlags:
    """S2 成文政策（2026-10-28 裁定维持）：gh api 命令侧禁 --arg/--argjson。

    负/正双向锁定（P2-4，#490 round-4 审查定位的守卫缺位在 main 补齐）：
    - 报警面：gh api 与 --arg/--argjson 组合即违例，续行拆行 / 行内注释
      切开均不可逃逸（判别跑在拼续行+剥注释后的逻辑行上）；
    - 合规面：裸 `gh api --jq '<expr>'` 不报警——它是 workflow 现存大量
      合法用法（preflight 判定、kick 反查）；变量绑定走 `| jq --arg` 管道。

    历史休眠缺陷（droid-review.yml kick 腿 3 行组合形态，gh CLI 解析层
    直接报错从未执行成功）已随 #490 合入清零；现判定为零组合行——任何
    新组合行立即红。放宽/扩大守卫语义必须同步改本注释。
    """

    # kick 腿成文豁免（合规 | jq 管道，非休眠缺陷）：`$(gh api ... \` 换行接
    # `| jq --argjson ... '<多行 jq>'` 的逻辑行含跨 $(...) 引号——扁平引号扫描
    # 器把 $( 后引号外的 | 记作引号内（bash 中 $() 独立重开引号域）。豁免精确
    # 锚定 RUN_ID/LIVE_ID 赋值形态 + | jq 管道特征，防泛化成任意组合行通行证。
    S2_DORMANT_OFFENDER_PREFIXES = (
        'RUN_ID="$(gh api',
        'LIVE_ID="$(gh api',
    )

    def _is_sanctioned_kick_pipe(self, tagged_line: str) -> bool:
        """豁免判定：kick 腿前缀 + 该行 --arg* 只出现在 `| jq` 管道之后。"""
        if not tagged_line.startswith("[kick-after-qg] "):
            return False
        body = tagged_line[len("[kick-after-qg] ") :]
        if not any(body.startswith(p) for p in self.S2_DORMANT_OFFENDER_PREFIXES):
            return False
        # 合规形态：gh api 段（到管道为止）不含 --arg*；--arg* 全在 jq 段
        head, pipe, tail = body.partition("| jq")
        if not pipe:
            return False
        head_tokens = head.split()
        return not any(t in ("--arg", "--argjson") for t in head_tokens)

    def _all_workflow_scripts(self) -> list[tuple[str, str]]:
        doc = _load(SHELL_YML)
        pieces = []
        for job_name, job in doc.get("jobs", {}).items():
            for step in job.get("steps") or []:
                script = str(step.get("run") or "")
                if script:
                    pieces.append((job_name, script))
        return pieces

    def _offender_lines(self) -> list[str]:
        return [
            f"[{job_name}] {ln}"
            for job_name, script in self._all_workflow_scripts()
            for ln in _logical_shell_lines(script)
            if _gh_api_arg_offender(ln)
        ]

    def test_gh_api_with_arg_flags_alarms(self) -> None:
        """负测试：gh api 组合 --arg/--argjson 必须报警（含续行/注释逃逸形态）。"""
        offenders = self._offender_lines()
        unregistered = [ln for ln in offenders if not self._is_sanctioned_kick_pipe(ln)]
        assert not unregistered, (
            "S2：gh api 逻辑行携带 --arg/--argjson（组合形态在 gh CLI 解析层即报错，"
            "变量绑定须走 | jq 管道）。豁免仅限 kick 腿成文 | jq 管道形态，"
            f"新增：{unregistered}"
        )

    def test_gh_api_arg_escape_forms_are_detected(self) -> None:
        """判别器对三种功能逃逸形态均报警：同行 / 续行拆分 / 注释行夹续行中。

        注：行尾注释后的 `\\` 会被注释吞掉（bash 语义），「注释切开 --jq 与
        --arg」不构成可执行的单命令逃逸——真正的逃逸面是续行拆分与注释行
        插在续行序列中，判别器（拼续行+剥注释后的逻辑行）对此必须报警。
        """
        same_line = 'RUN_ID="$(gh api "repos/x/y/runs" --jq --argjson pr "$PR" \'...\')"'
        split_lines = _logical_shell_lines(
            'gh api "repos/x/y/runs" \\\n  --jq --argjson pr "$PR_NUMBER" \'[.x]\''
        )
        comment_interleaved = _logical_shell_lines(
            'RUN_ID="$(gh api "repos/x/y/runs" \\\n'
            "  --jq '.a' \\\n"
            "  # probe comment \\\n"
            '  --arg sha "$SHA" \'[.x]\')"'
        )
        assert _gh_api_arg_offender(same_line), "同行组合未报警"
        assert any(_gh_api_arg_offender(ln) for ln in split_lines), "续行拆分组合未报警"
        assert any(_gh_api_arg_offender(ln) for ln in comment_interleaved), (
            "注释行夹续行中组合未报警"
        )

    def test_quoted_jq_pipe_with_arg_flags_is_detected(self) -> None:
        """round-3 P1：引号内 jq 管道不是 shell 管道——切分必须 quote-aware。

        `--jq '.check_runs[] | length' --argjson ...` 的 | 在单引号 jq 表达式
        内，原 split("|",1)[0] 把 --argjson 丢进被丢弃段而漏判。
        """
        quoted_pipe = (
            "gh api \"repos/x/y/runs\" --jq '.check_runs[] | length' "
            "--argjson pr \"$PR\" '[.workflow_runs[]]'"
        )
        assert _gh_api_arg_offender(quoted_pipe), "引号内管道后的 --arg 组合未报警"
        # 前置管道形态：cmd | gh api ... --arg 同段报警
        pre_pipe = 'echo x | gh api "repos/x/y/runs" --arg sha "$SHA" -X POST'
        assert _gh_api_arg_offender(pre_pipe), "前置管道的 gh api 组合未报警"

    def test_bare_gh_api_jq_is_compliant(self) -> None:
        """正测试：裸 gh api --jq 合规不报警（政策只锁组合不禁裸 --jq）。"""
        bare_forms = [
            "gh api \"repos/x/y/pulls/1\" --jq '.head.sha'",
            'EXISTING="$(gh api "repos/x/y/check-runs" --jq \'[.check_runs[]] | length\')"',
        ]
        assert not any(_gh_api_arg_offender(ln) for ln in bare_forms), (
            "裸 --jq 被误报警——S2 政策只禁 gh api 命令侧 --arg/--argjson 组合"
        )
        # 管道到本地 jq 的变量绑定形态合规（成文推荐写法）
        piped = 'gh api "repos/x/y/runs" | jq -r --argjson pr "$PR" \'.x\''
        assert not _gh_api_arg_offender(piped), "管道 | jq --arg 形态被误报警"

    def test_known_dormant_offenders_are_exact_inventory(self) -> None:
        """特征清单与实况互锁：判别器报警行 == kick 腿成文豁免清单（恰 3 行）。

        quote-aware 判别器对跨 $(...) 引号的 kick 管道形态保守报警（扁平扫描
        器不知 $() 独立引号域），豁免清单精确锚定这 3 行；清单外任何新组合行
        立即红（不静默增长），豁免泛化（前缀命中但 --arg 在 gh api 段）也红。
        """
        offenders = self._offender_lines()
        sanctioned = [ln for ln in offenders if self._is_sanctioned_kick_pipe(ln)]
        unsanctioned = [ln for ln in offenders if not self._is_sanctioned_kick_pipe(ln)]
        assert len(sanctioned) == 3 and all(
            ln.startswith("[kick-after-qg]") for ln in sanctioned
        ), f"豁免清单漂移（预期恰 3 行 kick 腿 | jq 管道）：{sanctioned}"
        assert unsanctioned == [], f"清单外新增组合行属回归：{unsanctioned}"


class TestAuthorizationGateSingleSource:
    """INFRA-1317 终裁：matches_token 授权判定内联四载体、字节级单源。"""

    def test_carriers_carry_identical_inline_script(self) -> None:
        import textwrap

        normalized = set()
        for rel in GATE_CARRIER_RELS:
            job = _load(REPO_ROOT / rel)["jobs"]["authorization-gate"]
            steps = job.get("steps") or []
            assert len(steps) == 1, f"{rel} 守卫 job 必须单 step（内联判定）"
            assert "uses" not in steps[0], f"{rel} 守卫 step 不得引用 action"
            run = steps[0].get("run")
            assert isinstance(run, str) and "matches_token" in run
            normalized.add(textwrap.dedent(run).strip() + "\n")
        assert len(normalized) == 1, "四载体判定脚本多形态漂移"

    def test_reusable_form_abolished(self) -> None:
        assert not GATE_REUSABLE_YML.exists()

    def test_composite_form_abolished(self) -> None:
        assert not GATE_COMPOSITE_DIR.exists()

    def test_repo_wide_no_fifth_copy(self) -> None:
        offenders = []
        allowed_names = {Path(rel).name for rel in GATE_CARRIER_RELS}
        for path in (REPO_ROOT / ".github").rglob("*.yml"):
            if path.name in allowed_names:
                continue
            if "matches_token" in path.read_text(encoding="utf-8"):
                offenders.append(str(path.relative_to(REPO_ROOT)))
        assert not offenders, f"第五份拷贝回潮：{offenders}"
