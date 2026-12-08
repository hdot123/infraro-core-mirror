"""P9 自愈链契约测试（VAL-P9-HEAL / VAL-P9-LIVE，TDD 红先行）。

真源=mission AGENTS.md「#570 自愈处置（2026-11-08 晨裁·定级严重·刀2 开并行
的前置关口）」+ 验证契约 P9 面一（VAL-P9-HEAL/VAL-P9-LIVE）+ 风暴实证
2026-11-08 03:47-04:22 十二连红（run 42444184433→42446536349，全数 R2
enqueue 步 `gh pr merge` → 403）。

链路四段：①检测器 detect_stale_green_prs（三要素：前门链 PR ∧ 全 checks 绿
∧ mergeStateStatus CLEAN，绿龄时距可观测）②聚合 dedupe_stale_pr_signals
（同一 PR 反复 403 红 run 聚合为单卡点信号+绿龄取最大，防单据风暴）
③立单 build_selfheal_issue_body（403 原文+run 引用+补权规格呈裁四件）
④形态=board-sync-tick 扩展腿（每 tick 直合失败检测+幂等哨兵立单）。

边界红线（本套件钉死）：零 squash 零补权——链闭合前五 PR（#574/#575/#577/
#578/#579）保持 OPEN 活体证据；立单面只读+开单，永不产出合并动作；补权
规格只呈裁不代批。
"""

from __future__ import annotations

from pathlib import Path

import yaml

from tests.script_module_helpers import load_script_module

REPO_ROOT = Path(__file__).resolve().parent.parent
BOARD_SYNC_SCRIPT = REPO_ROOT / "scripts" / "board_sync_parse.py"
BOARD_SYNC_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "board-sync.yml"

_MODULE_NAME = "selfheal_parse_under_test"

# 首批活体样本（2026-11-08 晨裁裁定面：五 PR 保持 OPEN 作活体证据）。
LIVE_SAMPLE_PRS = (574, 575, 577, 578, 579)


def _parse_module():
    try:
        return load_script_module(BOARD_SYNC_SCRIPT, _MODULE_NAME)
    except (FileNotFoundError, ImportError, SystemExit) as exc:
        raise AssertionError(
            f"scripts/board_sync_parse.py 自愈链函数未实现（TDD 红阶段预期失败）：{exc!r}"
        ) from exc


def _load_workflow() -> dict:
    return yaml.safe_load(BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8"))


def _load_workflow_text() -> str:
    return BOARD_SYNC_WORKFLOW.read_text(encoding="utf-8")


SELFHEAL_BOOTSTRAP_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "selfheal-bootstrap.yml"


def _load_bootstrap_workflow() -> dict:
    return yaml.safe_load(SELFHEAL_BOOTSTRAP_WORKFLOW.read_text(encoding="utf-8"))


def _load_bootstrap_text() -> str:
    return SELFHEAL_BOOTSTRAP_WORKFLOW.read_text(encoding="utf-8")


# ── ① 检测器：三要素（绿 PR 久不合） ─────────────────────────────────


class TestDetectStaleGreenPrs:
    """detect_stale_green_prs：直合候选 ∧ 全 checks 绿 ∧ mergeStateStatus CLEAN。"""

    def test_hit_on_three_factors(self):
        """三要素齐→命中：body task_id + 全绿 + CLEAN"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 574,
                    "body": "task_id=frontdoor-slot-a",
                    "mergeStateStatus": "CLEAN",
                    "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                }
            ]
        )
        assert [p["pr"] for p in hit] == [574]

    def test_branch_fallback_eligibility(self):
        """body 无 task_id 但分支 task/ 前缀→兜底命中（活体 #578/#579 形态：
        body 面缺键而分支在直合队列——误排除即漏报）"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 579,
                    "body": "fix(executor): 铸造腿 env 死线修复",
                    "head_ref_name": "task/p8-m2-dispatch-env-fix",
                    "mergeStateStatus": "CLEAN",
                    "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                }
            ]
        )
        assert [p["pr"] for p in hit] == [579]

    def test_branch_fallback_requires_task_prefix(self):
        """body 判否且分支非 task/ 前缀→不命中（fallback 只收窄补判）"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 580,
                    "body": "普通 chore PR",
                    "head_ref_name": "chore/docs",
                    "mergeStateStatus": "CLEAN",
                    "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                }
            ]
        )
        assert hit == []

    def test_gate_red_excluded(self):
        """任一门非绿（BLOCKED 时距无关）不命中——卡点在门不在凭证面"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 574,
                    "body": "task_id=frontdoor-slot-a",
                    "mergeStateStatus": "BLOCKED",
                    "gates": {"quality-gate": "success", "substrate-gate-suite": "failure"},
                }
            ]
        )
        assert hit == []

    def test_state_not_clean_excluded(self):
        """mergeStateStatus 非 CLEAN（BEHIND/DIRTY/UNKNOWN）不命中"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 574,
                    "body": "task_id=frontdoor-slot-a",
                    "mergeStateStatus": "BEHIND",
                    "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                }
            ]
        )
        assert hit == []

    def test_both_gates_required(self):
        """缺任一必需门（如 substrate 缺报）不命中——零绿铁律 fail-closed"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 574,
                    "body": "task_id=frontdoor-slot-a",
                    "mergeStateStatus": "CLEAN",
                    "gates": {"quality-gate": "success"},
                }
            ]
        )
        assert hit == []

    def test_merged_pr_excluded(self):
        """状态因子的 OPEN 面：candidate 帧仅对 open PR 组装（步内 pr list
        state=open 单源），判定面收非 CLEAN——本锚锁非 CLEAN 兜底"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 574,
                    "body": "task_id=frontdoor-slot-a",
                    "mergeStateStatus": "DIRTY",
                    "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                }
            ]
        )
        assert hit == []

    def test_malformed_entry_tolerated(self):
        """形状异常条目（缺字段/非对象）兜底跳过——检测面不炸红"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs([None, {"number": "abc"}, 123])  # type: ignore[list-item]
        assert hit == []

    def test_green_age_seconds_reported(self):
        """命中条目带 green_age_seconds（滞留时距可观测——三要素之证据面）"""
        mod = _parse_module()
        hit = mod.detect_stale_green_prs(
            [
                {
                    "number": 575,
                    "body": "task_id=frontdoor-slot-b",
                    "mergeStateStatus": "CLEAN",
                    "gates": {"quality-gate": "success", "substrate-gate-suite": "success"},
                    "updated_at": "2026-11-08T02:05:03Z",
                    "now": "2026-11-08T03:05:03Z",
                }
            ]
        )
        assert hit[0]["green_age_seconds"] == 3600


# ── ② 风暴聚合：同一 PR 反复 403 归并为单卡点信号 ──────────────────────


class TestStormAggregation:
    """dedupe_stale_pr_signals：反复 403 红 run 聚合为单信号（幂等立单）。"""

    def test_repeated_runs_collapse_to_one(self):
        """同一 PR 十二轮红 run → 单信号（run 列表全量留证，不丢证据）"""
        mod = _parse_module()
        runs = [
            {"pr": 574, "run_id": 42444184433 + i, "failed_at": f"2026-11-08T0{i % 9}:00:00Z"}
            for i in range(12)
        ]
        out = mod.dedupe_stale_pr_signals(runs)
        assert len(out) == 1
        assert out[0]["pr"] == 574
        assert len(out[0]["runs"]) == 12

    def test_distinct_prs_stay_distinct(self):
        """不同 PR 各自成信号（聚合键=PR 号，不跨 PR 归并）"""
        mod = _parse_module()
        runs = [{"pr": 574, "run_id": 1}, {"pr": 575, "run_id": 2}, {"pr": 574, "run_id": 3}]
        out = mod.dedupe_stale_pr_signals(runs)
        assert {s["pr"] for s in out} == {574, 575}
        by_pr = {s["pr"]: s for s in out}
        assert len(by_pr[574]["runs"]) == 2

    def test_last_run_id_carried(self):
        """信号携带 last_run_id（最新 403 证据引用）"""
        mod = _parse_module()
        out = mod.dedupe_stale_pr_signals([{"pr": 577, "run_id": 111}, {"pr": 577, "run_id": 999}])
        assert out[0]["last_run_id"] == 999

    def test_green_age_max_not_reset(self):
        """反复红不重置绿龄——green_age_seconds 取样本最大（久滞留不漂移）"""
        mod = _parse_module()
        out = mod.dedupe_stale_pr_signals(
            [
                {"pr": 578, "run_id": 1, "green_age_seconds": 7200},
                {"pr": 578, "run_id": 2, "green_age_seconds": 3600},
            ]
        )
        assert out[0]["green_age_seconds"] == 7200

    def test_empty_runs(self):
        """零红 run → 零信号"""
        mod = _parse_module()
        assert mod.dedupe_stale_pr_signals([]) == []

    def test_run_count_is_red_runs_not_hits(self):
        """run_count=红 run 样本数（run_id 非空）——裸命中 bloom 进信号但不
        计红轮次（证据面：count 只反映 403 现场轮数）"""
        mod = _parse_module()
        out = mod.dedupe_stale_pr_signals(
            [
                {"pr": 574, "run_id": None, "green_age_seconds": 100},
                {"pr": 574, "run_id": 42446536349, "green_age_seconds": 100},
            ]
        )
        assert len(out) == 1
        assert out[0]["run_count"] == 1
        assert out[0]["last_run_id"] == 42446536349


# ── ③ 自动立单：工单体（403 原文 + run 引用 + 补权规格呈裁） ────────────


class TestSelfhealIssueBody:
    """build_selfheal_issue_body：立单体自带 403 原文/run 引用/补权规格。

    聚合口径（防单据风暴）：链每次 tick 至多开一张单——多信号归并单张
    （同根因=一份补权批准面），但**每个 PR 的证据（403 原文/run 引用/红轮
    次）必须在单内逐名在案**（单信号 body 同样含全件）。"""

    def _body_with_evidence(self) -> str:
        mod = _parse_module()
        return mod.build_selfheal_issue_body(
            [
                {"pr": 574, "last_run_id": 42446536349, "green_age_seconds": 7200, "run_count": 3},
                {"pr": 575, "last_run_id": 42446497308, "green_age_seconds": 100, "run_count": 2},
                {"pr": 577, "last_run_id": 42446141989, "green_age_seconds": 50, "run_count": 2},
                {"pr": 578, "last_run_id": 42446400923, "green_age_seconds": 40, "run_count": 2},
                {"pr": 579, "last_run_id": 42446536349, "green_age_seconds": 30, "run_count": 2},
            ]
        )

    def test_contains_403_verbatim(self):
        """403 原文逐字入单（Resource not accessible by integration）"""
        assert "Resource not accessible by integration" in self._body_with_evidence()

    def test_contains_run_reference_per_pr(self):
        """每张 PR 的红 run 引用入单（红 run id 逐一可回溯）"""
        body = self._body_with_evidence()
        for rid in (42446536349, 42446497308, 42446141989, 42446400923):
            assert str(rid) in body

    def test_contains_merge_endpoint_and_token_id(self):
        """根因定位锚入单：合并端点+涉事 token 名（BOARD_TOKEN 真身+
        MERGE_TOKEN 补权票）"""
        body = self._body_with_evidence()
        assert "/pulls/" in body and "BOARD_TOKEN" in body
        assert "MERGE_TOKEN" in body

    def test_contains_permission_spec(self):
        """补权规格四件入单（2026-11-08 定谳版）：哪把 token（新建 fine-grained
        灌 MERGE_TOKEN）/权限四面（Contents/PR/Workflows RW+Metadata R）/
        补在哪（1P→secret→直合腿）/呈裁面"""
        body = self._body_with_evidence()
        assert "Contents" in body
        assert "Workflows" in body
        assert "Pull requests" in body
        assert "Metadata" in body
        assert "fine-grained" in body
        assert "呈" in body  # 呈大哥批准面（一键批准，不代批）

    def test_contains_preservation_clause(self):
        """活体保全条款入单：PR 保持 OPEN、禁人工 squash、销账判据=live 直合"""
        body = self._body_with_evidence()
        assert "保持 OPEN" in body
        assert "squash" in body
        assert "mergeCommit" in body

    def test_single_signal_body_complete(self):
        """单信号 body 同样全件（现象/根因/规格/销账/保全）"""
        mod = _parse_module()
        body = mod.build_selfheal_issue_body(
            {"pr": 578, "last_run_id": 42446400923, "green_age_seconds": 1, "run_count": 1}
        )
        for needle in (
            "Resource not accessible by integration",
            "42446400923",
            "BOARD_TOKEN",
            "Contents",
            "保持 OPEN",
            "mergeCommit",
        ):
            assert needle in body

    def test_title_names_pr_single(self):
        """单信号立单标题点名 PR 号"""
        mod = _parse_module()
        title = mod.build_selfheal_issue_title({"pr": 574, "run_count": 5})
        assert "574" in title

    def test_multi_signal_single_ticket(self):
        """多信号=一张归并单（标题含全量 PR 号——同根因一份批准面）"""
        mod = _parse_module()
        title = mod.build_selfheal_issue_title(
            [{"pr": p, "run_count": 2} for p in (574, 575, 577, 578, 579)]
        )
        for p in (574, 575, 577, 578, 579):
            assert str(p) in title


class TestSelfhealIdempotencyMarker:
    """幂等标记（tick 重入面：信号集未变不重复写单）。"""

    def test_marker_roundtrip(self):
        mod = _parse_module()
        body = mod.build_selfheal_issue_body([{"pr": 578}, {"pr": 574}])
        assert mod.parse_selfheal_marker(body) == [574, 578]

    def test_marker_absent(self):
        mod = _parse_module()
        assert mod.parse_selfheal_marker("普通 issue 正文") == []
        assert mod.parse_selfheal_marker("") == []

    def test_marker_garbage_tolerated(self):
        mod = _parse_module()
        assert mod.parse_selfheal_marker("<!-- selfheal-prs:abc -->") == []


# ── 立单配置面（常量契约） ───────────────────────────────────────────


class TestSelfhealIssueConfig:
    """哨兵标签与阈值在案（幂等立单的配置面）。"""

    def test_sentinel_label_defined(self):
        """哨兵标签常量在案（立单打标——防单据风暴的幂等键）"""
        mod = _parse_module()
        assert mod.SELFHEAL_SENTINEL_LABEL == "self-heal"

    def test_threshold_exported(self):
        """滞留阈值常量在案（三要素之阈值，config 源=env 可覆盖）"""
        mod = _parse_module()
        assert mod.SELFHEAL_STALE_THRESHOLD_SECONDS > 0


# ── ④ 形态：tick 扩展腿接线（board-sync.yml） ────────────────────────


def _selfheal_steps(tick: dict) -> list[dict]:
    """tick job 内自愈腿步（名含 self-heal/selfheal/自愈/R2-fix 任一，大小写不敏感）。"""
    return [
        s
        for s in tick["steps"]
        if any(
            key in (s.get("name") or "").lower() or key in (s.get("name") or "")
            for key in ("self-heal", "selfheal", "自愈", "R2-fix")
        )
    ]


class TestSelfhealTickLegWiring:
    """board-sync.yml 自愈腿接线契约（照 P8-M7 tick 形态扩展）。"""

    def test_selfheal_step_exists_in_tick_job(self):
        """自愈腿=board-sync-tick job 内步（schedule+dispatch 兜底触发面）"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = _selfheal_steps(tick)
        assert len(selfheal) == 1, (
            f"tick job 应恰一条自愈腿步；现有 steps={[s.get('name') for s in tick['steps']]}"
        )

    def test_selfheal_step_runs_after_tick(self):
        """自愈腿排在 P7-M7 tick 重评步之后（检测吃 tick 判定面/共用供给）"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        names = [s.get("name", "") for s in tick["steps"]]
        tick_idx = next(i for i, n in enumerate(names) if n.startswith("Fallback tick"))
        selfheal_idx = next(
            i
            for i, n in enumerate(names)
            if any(
                key in n.lower() or key in n for key in ("self-heal", "selfheal", "自愈", "R2-fix")
            )
        )
        assert tick_idx < selfheal_idx

    def test_selfheal_step_uses_board_token_for_issue_write(self):
        """立单写面凭证=BOARD_TOKEN（同板 GraphQL 写面——GITHUB_TOKEN 无 project
        scope 先例；issue 创建面也走 BOARD_TOKEN 统一身份）"""
        text = _load_workflow_text()
        assert "BOARD_TOKEN" in text
        # 自愈腿步内显式用 BOARD_TOKEN 建单
        assert "GH_TOKEN" in text

    def test_selfheal_never_merges_direct_call(self):
        """自愈腿零裸 gh pr merge 调用（立单只读+开单——链闭合前零 squash
        红线）；销账轮豁免：queue-guard 内联合并执行是「大哥已批准建票后的
        销账动作面」，条件闸（全清帧+队首一致+票在位）代码化在案"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        for step in tick["steps"]:
            script = step.get("run", "") or ""
            if "gh pr merge" in script:
                # queue-guard 销账腿三重条件闸必须先于合并调用
                guard_pos = script.index("queue-guard")
                merge_pos = script.index("gh pr merge")
                assert guard_pos < merge_pos
                assert "MERGE_TOKEN" in script
                for anchor in ("queue-guard", "MERGE_TOKEN"):
                    assert anchor in script
            else:
                continue

    def test_bootstrap_workflow_file_locked(self):
        """销账执行腿=独立 workflow 文件锁（未设=停——P8-T1 双因子形制；
        启用=销账轮运维显式翻值动作）"""
        wf = _load_bootstrap_workflow()
        job = wf["jobs"]["selfheal-bootstrap"]
        jif = str(job.get("if") or "")
        assert "(vars.SELFHEAL_BOOTSTRAP_ENABLED || '') == 'enabled'" in jif
        assert jif.index("always") if "always" in jif else True
        assert jif.index("SELFHEAL_BOOTSTRAP_ENABLED") < jif.index("github.event_name")

    def test_bootstrap_dispatch_only(self):
        """销账执行腿触发面=workflow_dispatch 人工单飞（零 push/schedule 面
        ——每次执行=一次显式批准后的动作，非自动面）"""
        raw = _load_bootstrap_text()
        assert "workflow_dispatch" in raw
        for banned in ("push:", "schedule:", "pull_request_target:"):
            assert banned not in raw, f"销账腿不得自动触发：{banned}"

    def test_bootstrap_merge_call_uses_merge_token(self):
        """销账执行腿合并凭证=MERGE_TOKEN 单源（文件面零 BOARD_TOKEN——
        gho_ 403 票不进本腿）"""
        raw = _load_bootstrap_text()
        assert 'GH_TOKEN="$MERGE_TOKEN" gh pr merge' in raw
        assert "BOARD_TOKEN" not in raw
        assert "--admin" not in raw

    def test_bootstrap_beheading_probe_update_branch(self):
        """EXEC-0 探针分叉：BEHIND 帧 update-branch（expected_head_sha 防盲
        更新）+ 判定留痕行（CONTENT-WRITE-OK / MERGE-BLOCK）"""
        raw = _load_bootstrap_text()
        assert "update-branch" in raw
        assert "expected_head_sha" in raw
        assert "CONTENT-WRITE-OK" in raw
        assert "MERGE-BLOCK" in raw

    def test_bootstrap_one_pr_per_dispatch(self):
        """销账执行腿一次 dispatch 至多一张（队首单飞——队列序裁定执行面；
        老管线 auto-merge-pipeline §3.4 同口径）"""
        raw = _load_bootstrap_text()
        assert "sort_by(.number) | .[0]" in raw
        assert "exit 0" in raw

    def test_selfheal_step_preserves_open_prs(self):
        """自愈腿步脚本含活体保全语义（OPEN 保全/不 squash 声明在脚本内）"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = _selfheal_steps(tick)
        assert len(selfheal) == 1
        script = selfheal[0]["run"]
        assert "保持 OPEN" in script

    def test_r2_merge_leg_untouched_in_this_chain(self):
        """R2② 直合腿本体在链（合并动作唯一入口；BS403 m2 ①：合并命令经
        gh_retry_wrap 壳——gh pr merge 字面在壳调用形态内）"""
        wf = _load_workflow()
        sync = wf["jobs"]["board-sync"]
        r2 = next(s for s in sync["steps"] if s.get("id") == "r2merge")
        assert "gh_retry_wrap pr merge" in (r2.get("run") or "")
        assert "BOARD_TOKEN" in str(r2.get("env") or {}) or "BOARD_TOKEN" in (r2.get("run") or "")

    def test_selfheal_env_threshold_configurable(self):
        """滞留阈值 env 可配置（SELFHEAL_STALE_SECONDS 注入检测步）"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = _selfheal_steps(tick)
        env = selfheal[0].get("env", {})
        assert "SELFHEAL_STALE_SECONDS" in env


class TestWriteoffLegRuntimeFixes:
    """销账轮 live 首跑两缺陷回归（run 42499348987 实证）：①tick job 无
    checks:read → GITHUB_TOKEN 读 check-runs 全 403 → 门全 null → 检测零命中
    （steps.context 子进程吞红，tick_result 假绿收场）；②BEHIND 停摆——
    strict up-to-date ruleset 下首张合并后余队 mss=BEHIND，检测器不命中 →
    步在 queue-guard 前收场 → 队列停在第二张。"""

    def test_tick_job_has_checks_read(self):
        """tick job 权限含 checks:read（门探测 check-runs GET 的 token 权限位
        ——actions:read 不覆盖该面，缺位即全门 null 假绿）"""
        wf = _load_workflow()
        perms = wf["jobs"]["board-sync-tick"].get("permissions", {})
        assert perms.get("checks") == "read", (
            f"tick job 缺 checks:read（门探测面 token 权限位）——现权限={perms}"
        )

    def test_queue_guard_unconditional_with_behind_probe(self):
        """队守销账腿=无条件执行器：BEHIND 帧 EXEC-0 探针分支（update-branch
        补链）+CLEAN 帧直合——不再依赖检测命中帧（全清帧守卫内联在腿内）"""
        wf = _load_workflow()
        tick = wf["jobs"]["board-sync-tick"]
        selfheal = _selfheal_steps(tick)
        assert len(selfheal) == 1
        script = selfheal[0].get("run", "")
        # EXEC-0 探针分支在案（BEHIND→update-branch；403=MERGE-BLOCK 红腿）
        assert "update-branch" in script
        assert "MERGE-BLOCK" in script
        assert "CONTENT-WRITE-OK" in script
        # 直合调用凭证=MERGE_TOKEN 单源（BS403 m2 ①：经 gh_retry_wrap 壳）
        assert 'GH_TOKEN="$MERGE_TOKEN" gh_retry_wrap pr merge' in script
        # BS403 m2 ③门检契约（BS403-CHAR §5.2 红门销账缺陷根治面）：
        # 队守销账腿带「三门全绿」前置检查——判定单源=queue_guard_gates_verdict，
        # GATES_NOT_GREEN 帧零动作（红门 PR 不入销账队列）
        assert "queue_guard_gates_verdict" in script
        assert "GATES_NOT_GREEN" in script
        assert "THREE_GATES_GREEN" in script
        # 队首=OPEN 最小号（queue head 守卫三重闸：MERGE_TOKEN 在位∧最小号
        # 一致∧BEHIND/CLEAN 分支），每次执行至多一张
        assert "sort_by(.number) | .[0]" in script

    def test_bootstrap_beheading_probe_parallel_contract(self):
        """独立 bootstrap 腿与本 queue-guard 腿同语义（EXEC-0 分叉锚一致）——
        两执行器共享探针判据，语义漂移禁回潮"""
        raw = _load_bootstrap_text()
        assert "update-branch" in raw
        assert "MERGE-BLOCK" in raw and "CONTENT-WRITE-OK" in raw
