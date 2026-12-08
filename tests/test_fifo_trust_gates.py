"""FIFO 双保险契约测试（v3.2.2 §3.4，VAL-M1-005）＋ autofix 腿退役锁定锚。

FIFO（§3.4，VAL-M1-005）：拆 processing 标签墙后合并串行化靠「截断 + 单飞」
双保险，二者必须同时成立：
- resolve 步在输出 pr_numbers 之前完成 behind 截断（按 created_at 只留最老
  1 个），禁止只在 matrix 腿内截断而输出未截断列表；
- merge matrix max-parallel:1（修订对 max-parallel:5 的旧 pin）。

autofix 腿退役锁定（百炼直连卫生清理甲-1，2026-11-15，gh-689）：droid-autofix.yml
（"Droid Autofix" workflow）是百炼直连漏网腿——模型供给仍走
BAILIAN_API_KEY＋coding.dashscope.aliyuncs.com/v1（qwen3.7-plus），与
droid-task.yml 头注「2026-10-04 迁移：BAILIAN 已退役（fz-r5-drift-addendum
§1）」矛盾；死链实证＝自动开火开关 AUTOFIX_AUTO_ENABLED=false 69 天未翻值、
全史 run 全 skipped、dispatch 手动路径全史零条。2026-11-15 甲-1 全退役：
workflow 本体 git rm，本文件原 TestAutofixTrustGate（读 yml 的信任门组件
契约，9 用例）改写为退役锁定锚——信任门三面契约（同仓 self-heal 触发器／
零下载式安装／slot-release 凭证 dispatch-only）转锚现役载体：
- 同仓 self-heal 触发器：quality-gate.yml unlock-rerun :73 / quality-gate :106
  （workflow_run 信任门同款 head_repository.full_name == github.repository 门）；
- 零下载式安装：selfheal-bootstrap.yml（销账腿零安装步零 curl 下载）；
- slot-release 凭证 dispatch-only：droid-task.yml slot-release job
  （pull_request_target 面仅 same-repo close 可达，dispatch 为人工兜底）；
  凭证面契约（DISPATCH_TOKEN 传输 / DISPATCH_STAMP_KEY 验签分离）由
  test_droid_task_executor.py slot-release 契约组在役自守。

notify_filter 终态（VAL-AF-003，2026-11-11 退役）＋显示名映射锁：过滤对象本体
已亡，全树零死名断言保留（不依赖已删除的 yml）。

行为测试（triage default 模式跑真实脚本）：多 PR 双向输入下 behind 按
created_at 只留最老 1 个、其余剔除，且禁止原地突变输入（纯函数语义）。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
PIPELINE_YML = REPO_ROOT / ".github" / "workflows" / "auto-merge-pipeline.yml"
TRIAGE_SH = REPO_ROOT / "src" / "infra_core" / "shell" / "auto_merge_triage.sh"
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
CI_YML = WORKFLOW_DIR / "ci.yml"
QUALITY_GATE_YML = WORKFLOW_DIR / "quality-gate.yml"
SELFHEAL_BOOTSTRAP_YML = WORKFLOW_DIR / "selfheal-bootstrap.yml"
DROID_TASK_YML = WORKFLOW_DIR / "droid-task.yml"
AUTOFIX_YML = WORKFLOW_DIR / "droid-autofix.yml"

TWO_GATES = ("substrate-gate-suite", "quality-gate")


def _load(path: Path) -> dict[str, Any]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), f"{path.name} 必须是 YAML mapping"
    return doc


def _pipeline() -> dict[str, Any]:
    return _load(PIPELINE_YML)


def _resolve_script() -> str:
    """resolve job 的 id=resolve 步骤 run 脚本（fleet 截断载体）。"""
    steps = _pipeline()["jobs"]["resolve"]["steps"]
    resolve_steps = [s for s in steps if s.get("id") == "resolve"]
    assert len(resolve_steps) == 1, "resolve job 必须恰含一个 id=resolve 步骤"
    return resolve_steps[0]["run"]


def _pr(
    number: int,
    *,
    merge_state: str = "CLEAN",
    created_at: str = "2026-01-01T00:00:00Z",
    labels: list[str] | None = None,
    fork: bool = False,
) -> dict[str, Any]:
    """构造 gh pr view 取数形态的 PR 对象（REST 两门全绿背景，R-29(b)）。

    类别仅由 mergeStateStatus 驱动：CLEAN → mergeable（全门绿），
    BEHIND → behind。createdAt 是 resolve fleet 截断的排序键（gh pr list
    --json createdAt 字段）。fork=True 模拟跨仓 PR（isCrossRepository），
    是 behind 截断资格过滤（round-1 P1-2）的判定字段。
    """
    check_runs = {
        "total_count": len(TWO_GATES),
        "check_runs": [
            {
                "id": idx + 1,
                "name": gate,
                "status": "completed",
                "conclusion": "success",
                "started_at": "2026-10-19T00:00:00Z",
            }
            for idx, gate in enumerate(TWO_GATES)
        ],
    }
    # FINAL-PLAN §2：mergeable 须 merge-queue + isQueueHead（默认队头便于旧用例）
    label_names = list(labels) if labels is not None else ["merge-queue"]
    return {
        "number": number,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": merge_state,
        "isDraft": False,
        "statusCheckRollup": [
            {"name": gate, "status": "completed", "conclusion": "success"} for gate in TWO_GATES
        ],
        "labels": [{"name": name} for name in label_names],
        "headRefOid": f"{number:040x}",
        "checkRuns": check_runs,
        "createdAt": created_at,
        "isCrossRepository": fork,
        "isQueueHead": True,
    }


def _run_triage(prs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """对（已 resolve 的）PR 列表跑 triage default 模式，返回分类 JSON。"""
    result = subprocess.run(
        ["bash", str(TRIAGE_SH)],
        input=json.dumps(prs),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, f"triage 失败: {result.stderr}"
    return json.loads(result.stdout)


class TestFifoDoubleInsurance:
    """v3.2.2 §3.4（VAL-M1-005）：截断 + max-parallel:1 双保险同时成立。"""

    def test_resolve_truncates_behind_before_output(self) -> None:
        """resolve 步在输出 pr_numbers 之前完成 behind 截断（按 created_at 留最老 1 个）。"""
        script = _resolve_script()
        # 截断三要素：behind 识别、created_at 排序、只留 1 个
        assert "BEHIND" in script, "resolve 步必须识别 behind 类 PR"
        assert ".createdAt" in script, "resolve 截断必须按 created_at 排序（FIFO）"
        assert "[0:1]" in script, "behind 截断必须只留 1 个"
        # 禁止「输出未截断列表后在各腿内截断」：resolve 步内联 triage 执行体
        # 即意味着分类被推迟到 matrix 腿——截断必须 precede 输出，而非腿内补救。
        assert "TRIAGE_EOF" not in script, "resolve 步禁止内联 triage heredoc"
        assert "auto_merge_triage.sh" not in script, "resolve 步禁止引用 triage 脚本文件"
        # 截断必须发生在 pr_numbers 写入 job output 之前
        echo_line = 'pr_numbers=$PRS" >> "$GITHUB_OUTPUT"'
        assert echo_line in script, "resolve 步必须显式输出 pr_numbers"
        assert script.index("[0:1]") < script.index(echo_line), (
            "behind 截断必须先于 pr_numbers 输出（禁止输出未截断列表）"
        )

    def test_merge_matrix_max_parallel_is_one(self) -> None:
        """merge matrix max-parallel:1（FIFO 单飞腿；修订旧 pin 5）。"""
        strategy = _pipeline()["jobs"]["auto-merge"]["strategy"]
        assert strategy["max-parallel"] == 1, (
            "FIFO 双保险之单飞腿：max-parallel 必须为 1（修订对 5 的旧 pin）"
        )
        assert strategy["fail-fast"] is False, "串行腿不得因单腿失败放弃队列"

    def test_triage_resolvable_prs_truncates_behind_to_oldest(self) -> None:
        """行为测试：多 PR 输入下 behind 按 created_at 只留最老 1 个，其余剔除。

        截断对象 = behind 类（VAL-M1-005 契约）；mergeable 候选不截断，
        由 merge matrix max-parallel:1 串行执行（双保险另一腿）。
        """
        oldest = _pr(1, merge_state="BEHIND", created_at="2026-01-01T00:00:00Z")
        middle = _pr(2, merge_state="BEHIND", created_at="2026-06-01T00:00:00Z")
        newest = _pr(3, merge_state="BEHIND", created_at="2026-12-01T00:00:00Z")
        candidate = _pr(9)
        # 输入乱序：最老的不在首位（排序必须按 createdAt 而非输入顺序）
        out = _run_triage([newest, candidate, middle, oldest])
        assert [p["number"] for p in out["mergeable"]] == [9]
        assert [p["number"] for p in out["behind"]] == [1], (
            "behind 类必须按 created_at 只留最老 1 个（其余剔除，等待后续 sweep）"
        )

    def test_triage_mergeable_only_queue_head(self) -> None:
        """刀6-M1b 1.1① 读闸降级改判（#740）：mergeable 不再以队头为门槛。

        旧语义（FINAL-PLAN §2 原版：仅 isQueueHead 者进 mergeable，非队头落
        pending）已改判——队列优先级让位于不漏合，非队头绿 PR 同样 mergeable
        （FIFO 串行由 max-parallel:1 + default 截最老 1 承担）；队头信息降级
        为信息位（照常注入与落日志）。
        """
        a = _pr(10, created_at="2026-01-01T00:00:00Z")
        a["isQueueHead"] = True
        b = _pr(11, created_at="2026-06-01T00:00:00Z")
        b["isQueueHead"] = False
        out = _run_triage([b, a])
        # default 模式 mergeable 侧截最老 1（执行节流）：b(11) 更新被截
        assert [p["number"] for p in out["mergeable"]] == [10]
        assert out["pending"] == []
        # 查询模式不截断：非队头绿 PR 报真实分类 mergeable（读闸改判后的行为面）
        category = subprocess.run(
            ["bash", str(TRIAGE_SH), "--get-category", "11"],
            input=json.dumps([b, a]),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert category.returncode == 0, category.stderr
        assert category.stdout.strip() == "mergeable", (
            "非队头绿 PR 查询面必须报 mergeable（1.1① 改判：队列资格不再 gate 合并）"
        )

    def test_triage_multiple_behind_only_kept_pr_has_update_branch(self) -> None:
        """被剔除的 behind 候选不产生任何动作（update-branch 单飞截断后成立）。"""
        older = _pr(1, merge_state="BEHIND", created_at="2026-01-01T00:00:00Z")
        newer = _pr(2, merge_state="BEHIND", created_at="2026-06-01T00:00:00Z")
        out = _run_triage([newer, older])
        assert [p["number"] for p in out["behind"]] == [1]
        assert all(p["action"] == "update-branch" for p in out["behind"])

    def test_triage_resolvable_prs_single_behind_untouched(self) -> None:
        """单个 behind PR：截断是 no-op，原样保留（不误删唯一候选）。"""
        only = _pr(1, merge_state="BEHIND", created_at="2026-01-01T00:00:00Z")
        out = _run_triage([only])
        assert [p["number"] for p in out["behind"]] == [1]

    def test_triage_resolvable_prs_does_not_mutate_input(self) -> None:
        """截断必须产新列表：禁止原地突变输入数组（跨载体共享数据）。"""
        prs = [
            _pr(3, merge_state="BEHIND", created_at="2026-12-01T00:00:00Z"),
            _pr(1, merge_state="BEHIND", created_at="2026-01-01T00:00:00Z"),
        ]
        snapshot = json.loads(json.dumps(prs))
        _run_triage(prs)
        assert prs == snapshot, "triage 必须是纯函数：禁止原地删除/重排输入元素"

    def test_triage_resolvable_prs_preserves_actions_on_kept_pr(self) -> None:
        """被保留的最老 behind 仍带 update-branch 动作字段（不因截断丢失）。"""
        older = _pr(1, merge_state="BEHIND", created_at="2026-01-01T00:00:00Z")
        newer = _pr(2, merge_state="BEHIND", created_at="2026-06-01T00:00:00Z")
        out = _run_triage([newer, older])
        assert out["behind"][0]["action"] == "update-branch"

    def test_truncation_eligibility_filters_do_not_merge_and_forks(self) -> None:
        """round-1 P1-2：截断前必须过滤 do-not-merge / fork 等 update-branch
        资格不符的候选。

        旧语义：截断面向全部 behind 类——最老的 PR 若持 do-not-merge（或为
        fork，update-branch 需 head 仓写权限），它永远占据 behind=1 槽位且
        自身不可 update-branch，后续可收敛的 behind 候选被无限期饿死。
        终态语义：先按资格过滤（do-not-merge / fork 剔出截断面），再在可
        update-branch 的候选中按 created_at 截 behind=1。被过滤者不产动作
        （维持自身分类），仅不占 FIFO 槽位。
        """
        prs = [
            _pr(
                1, merge_state="BEHIND", created_at="2026-01-01T00:00:00Z", labels=["do-not-merge"]
            ),
            _pr(2, merge_state="BEHIND", created_at="2026-06-01T00:00:00Z"),
            _pr(3, merge_state="BEHIND", created_at="2026-12-01T00:00:00Z", fork=True),
        ]
        out = _run_triage(prs)
        # #1 do-not-merge：自身类别不变（逃生舱优先级最高），不占 behind 槽
        assert [p["number"] for p in out["do_not_merge"]] == [1]
        # #3 fork：BEHIND 分类不变，但不可 update-branch（资格过滤，不占槽）
        assert [p["number"] for p in out["behind"]] == [2], (
            "截断必须在资格过滤后进行：do-not-merge/fork 不占 behind=1 槽位，可收敛的 #2 才能被选出"
        )

    def test_truncation_all_candidates_ineligible_keeps_no_behind_slot(self) -> None:
        """全部 behind 候选资格不符时：不产生 update-branch 动作（无槽可选）。"""
        prs = [
            _pr(
                1, merge_state="BEHIND", created_at="2026-01-01T00:00:00Z", labels=["do-not-merge"]
            ),
            _pr(2, merge_state="BEHIND", created_at="2026-02-01T00:00:00Z", fork=True),
        ]
        out = _run_triage(prs)
        assert out["behind"] == [], "资格全不符时 behind 槽位必须为空（无候选可 update-branch）"
        assert sorted(p["number"] for p in out["do_not_merge"]) == [1]
        assert out["unknown"] == [], "fork BEHIND 候选按 behind 分类（资格过滤只影响截断面）"

    def test_fork_flag_carried_through_fetch_contract(self) -> None:
        """fork 资格判定的取数契约：resolve 截断腿必须取回 fork 标志字段。

        gh pr list 的 isCrossRepository（布尔）是 fork 判定字段——与
        mergeStateStatus/createdAt 同一次取回。resolve 步 fleet 取数缺该
        字段时截断腿无法过滤 fork 候选（P1-2 的取数半边）。
        """
        script = _resolve_script()
        assert "isCrossRepository" in script, (
            "resolve fleet 取数缺 isCrossRepository（fork 资格过滤失效）"
        )
        assert "do-not-merge" in script or "do_not_merge" in script, (
            "resolve 截断缺 do-not-merge 资格过滤（最老不可收敛 PR 永占 behind 槽）"
        )


class TestAutofixTrustGate:
    """autofix 腿退役锁定锚（原 v3.2.2 §3.3 VAL-M1-007 信任门组件契约转锚）。

    droid-autofix.yml 本体已随百炼直连卫生清理甲-1 全退役（2026-11-15，
    gh-689）git rm；原读 yml 的门禁组件断言随载体作废。信任门三面契约
    不随腿退役失效——转锚现役载体在役自守：
    """

    def test_workflow_retired_absent(self) -> None:
        """droid-autofix.yml 缺位（退役锁定首锚，防回潮）。"""
        assert not AUTOFIX_YML.exists(), (
            "droid-autofix.yml 已随百炼直连卫生清理甲-1 全退役（2026-11-15，gh-689）"
            "git rm；该腿模型供给走 BAILIAN_API_KEY 与 2026-10-04 BAILIAN 退役裁定"
            "矛盾且全史零真跑——复活须先经前门工单重裁（含非百炼模型供给面）"
        )

    def test_workflow_tree_zero_autofix_name(self) -> None:
        """全 workflow 树零 droid-autofix.yml 活引用（非注释行口径）。

        注释行历史注记不计（droid-task.yml 三行 persist-credentials 先例
        史注属零触碰面历史注记，与退役契约件域一口径一致）。
        """
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            text = "\n".join(
                ln
                for ln in path.read_text(encoding="utf-8").splitlines()
                if not ln.lstrip().startswith("#")
            )
            if "droid-autofix.yml" in text:
                offenders.append(path.name)
        assert not offenders, f"已退役 autofix 腿文件名在 workflow 树活引用残留：{offenders}"

    def test_facet_same_repo_selfheal_trigger_alive(self) -> None:
        """信任门转锚①：同仓 self-heal 触发器在役（quality-gate.yml）。

        原 autofix job 级 if 的「workflow_run 仅同仓 PR」信任门语义由现役
        unlock-rerun :73 与 quality-gate :106 的 head_repository.full_name ==
        github.repository 门承接（VAL-M1-007 同款载体，workflow_run 对象
        实有该字段）。
        """
        qg = _load(QUALITY_GATE_YML)
        unlock_if = str(qg["jobs"]["unlock-rerun"].get("if") or "")
        judge_if = str(qg["jobs"]["quality-gate"].get("if") or "")
        same_repo_needle = (
            "github.event.workflow_run.head_repository.full_name == github.repository"
        )
        assert same_repo_needle in unlock_if, (
            "unlock-rerun 须保留同仓 workflow_run 信任门（autofix 退役后信任门转锚载体）"
        )
        assert same_repo_needle in judge_if, (
            "quality-gate wr 腿须保留同仓信任门（autofix 退役后信任门转锚载体）"
        )

    def test_facet_selfheal_bootstrap_zero_download_install(self) -> None:
        """信任门转锚②：selfheal-bootstrap 零下载式安装（自愈链引导面）。

        原 autofix Install Droid CLI 步（curl app.factory.ai/cli 下载式）随腿
        退役后，workflow 树的下载式安装载体仅余 D1-c 宿主候选择优 fallback
        （lead/executor——host-first 主路径，由各自契约自守）。自愈链引导腿
        （selfheal-bootstrap）必须保持零安装步零下载（销账腿零 checkout 口径）。
        """
        assert SELFHEAL_BOOTSTRAP_YML.exists(), "selfheal-bootstrap.yml 须在役（转锚载体）"
        raw = SELFHEAL_BOOTSTRAP_YML.read_text(encoding="utf-8")
        assert "Install Droid CLI" not in raw, "selfheal-bootstrap 不得引入内联安装步"
        assert "app.factory.ai/cli" not in raw, "selfheal-bootstrap 不得引入下载式安装"
        assert "curl" not in raw, "selfheal-bootstrap 保持零 curl（单文件 gh api 拉取口径）"

    def test_facet_slot_release_dispatch_only_credentials(self) -> None:
        """信任门转锚③：slot-release 凭证面 dispatch-only（droid-task.yml）。

        原 autofix 推送面凭证 DISPATCH_TOKEN（PAT）随腿退役；现役凭证面
        契约＝slot-release job 仅 dispatch / same-repo close 可达（fork close
        在 job 门被拒），凭证经 env 注入零命令行暴露；stamp 密钥分离由
        test_droid_task_executor.py slot-release 契约组在役自守（本锚锁触发
        形态）。
        """
        task = _load(DROID_TASK_YML)
        slot = task["jobs"]["slot-release"]
        slot_if = " ".join(str(slot.get("if") or "").split())
        assert "github.event_name == 'workflow_dispatch'" in slot_if, (
            "slot-release 须保留 workflow_dispatch 触发形态（凭证面 dispatch-only）"
        )
        assert "github.event.pull_request.head.repo.full_name == github.repository" in slot_if, (
            "slot-release pull_request_target 腿须保留 same-repo 门（fork close 不可达）"
        )
        assert slot["permissions"]["contents"] == "read", (
            "slot-release GITHUB_TOKEN 保持只读（写面走 DISPATCH_TOKEN env）"
        )

    def test_notify_filter_matches_exact_job_name(self) -> None:
        """VAL-AF-003 终态：notify-only 过滤面随 ci.yml 死通知腿退役（2026-11-11）。

        被过滤对象与过滤步载体（droid-autofix.yml notify_filter 步）均已亡；
        本契约不依赖已删除 yml——锁定全 workflow 树零 notify_filter 步 id。
        注销档案：evidence/notify-leg-retirement-2026-11-11/。
        """
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            try:
                doc = _load(path)
            except AssertionError:
                continue
            for job in doc.get("jobs", {}).values():
                steps = job.get("steps") or [] if isinstance(job, dict) else []
                if any(isinstance(s, dict) and s.get("id") == "notify_filter" for s in steps):
                    offenders.append(path.name)
        assert not offenders, (
            f"notify_filter 步已随死通知腿退役（2026-11-11），禁止回流：{offenders}"
        )


class TestNotifyJobNameMappingLock:
    """VAL-AF-003 退役锁定：被过滤 job 显示名在 workflow 树零残留。

    锁定不依赖任何已删除 yml——对象本体（ci.yml 通知 job）与过滤步载体
    （droid-autofix.yml）均已亡，本组契约是对现役 workflow 树的零死名断言。
    """

    def test_no_workflow_references_retired_notify_name(self) -> None:
        """全部 workflow 零退役通知 job 显示名字面量。"""
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            if "Notify CI complete" in path.read_text(encoding="utf-8"):
                offenders.append(path.name)
        assert not offenders, f"退役通知 job 名残留：{offenders}"

    def test_no_workflow_references_retired_autofix_notify_needles(self) -> None:
        """全部 workflow 零死通知腿配置/凭证针（strict 开关与网关凭证族）。"""
        needles = (
            "WEBHOOK_NOTIFY_STRICT",
            "CI_NOTIFY_WEBHOOK_URL",
            "GATEWAY_GW_TOKEN",
            "N8N_CI_TOKEN",
        )
        offenders = []
        for path in sorted(WORKFLOW_DIR.glob("*.yml")):
            text = path.read_text(encoding="utf-8")
            offenders.extend(f"{path.name}: {needle}" for needle in needles if needle in text)
        assert not offenders, f"死通知腿配置/凭证针残留：{offenders}"

    def test_ci_notify_job_absent(self) -> None:
        """ci.yml 零通知腿 job（本体拆除面）。"""
        assert "notify-ci-complete" not in _load(CI_YML)["jobs"], (
            "notify-ci-complete 已随死通知腿退役（2026-11-11），禁止回流 ci.yml"
        )
