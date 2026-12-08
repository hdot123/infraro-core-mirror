"""事件/制品/状态/uses 协作契约面墙契约锁（第四步 B2 · VAL-EVT/ART/STAT/USES）。

schema v4 协作面（module 段新五键）＋守卫新判词执法语义锁：

* events_consumed —— workflow_run 上游名单消费执法：监听未登记 producer 名红
  （``unregistered-event-consumption``，判词含消费方与 producer 归属）；登记
  后绿。board-sync ``['*']`` 通配以显式例外承载（五要素：scope/reason/risk/
  owner_module/review_condition——例外语义 = 词表全收，契约测试锁五要素存在
  与字段完整）。
* repository_dispatch types 消费同判词：droid-task 事件（M-HOOK→M-CAP）登记。
* artifacts —— upload/download-artifact name/pattern 登记：未登记 pattern 红
  （``unregistered-artifact-pattern``）；findings 制品链（M-DAR 生产→M-PUB
  消费）登记后真树绿。
* state_reads —— 跨模块状态文件读执法（文本扫描读形态：路径字面＋读动词同
  行/邻行）：未登记路径红（``unregistered-state-read``）；.evolution/config.yml
  （M-CAP 读）与 .evolution/mirrors.toml（M-RPACK 读）登记后绿。
* local_uses —— 本地 ``uses: ./path`` 进执法行选：未登记目录红（
  ``unregistered-local-uses``）；已登记（entry/显式 local_uses）绿；远端
  ``uses: owner/repo@ref`` 明确豁免（判词零产出）。
* probes ＋ [probe_classification] —— 动态不可判定形态（pkgutil/__import__/
  sys.path.insert）逐形态归类登记（probe/dynamic-import/seam/text-read），
  未覆盖清单显式成文；静态执法不虚称覆盖动态形态。
* 判词纪律：既有四判词（unregistered-new-file/boundary-crossing-rename/
  non-whitelisted-direct-import/path-anchor-violation）语义零变更；exit code
  0/1/2 与 fail-closed 行为零变更。

规则自持：单元层探针规则集按 Rules 构造（零硬编码真源路径、零硬编码真仓
模块 id）；真源漂移由 tests/test_module_capabilities_contract.py 同批锁。
"""

from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.tree_probe_lock import tree_probe_lock  # noqa: F401 - 契约单源检查锚

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_PATH = REPO_ROOT / "scripts" / "check_module_wall.py"
CAPABILITIES_PATH = REPO_ROOT / "docs" / "specs" / "module-capabilities.toml"
MODULES_TOML_PATH = REPO_ROOT / "docs" / "specs" / "modules.toml"
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
# 真树探针互斥锁（单源 tests/tree_probe_lock.py）：probe_tree 基座复制窗口
# 避开任何真文件注入窗口（CI xdist 实证：晚启动 worker 会把注入态真文件
# 复制进 tmp 基座）；hardening 快照口径同锁族（run 45087850044 竞态修复）。

pytestmark = [pytest.mark.business_policy, pytest.mark.security]

RULE_EVENT = "unregistered-event-consumption"
RULE_ARTIFACT = "unregistered-artifact-pattern"
RULE_STATE = "unregistered-state-read"
RULE_USES = "unregistered-local-uses"


def _load_guard():
    spec = importlib.util.spec_from_file_location("check_module_wall_b2_under_test", GUARD_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_module_wall_b2_under_test"] = module
    spec.loader.exec_module(module)
    return module


_GUARD = _load_guard()


@pytest.fixture(scope="module")
def guard():
    return _GUARD


@pytest.fixture(scope="module")
def rules(guard):
    return guard.load_rules(REPO_ROOT)


def _run_guard(root: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# 内存规则集（生产同构：协作四键；零真源硬编码）
# ---------------------------------------------------------------------------


def _collab_rules(
    guard,
    owner_of: dict[str, str],
    *,
    events: dict[str, set[str]] | None = None,
    event_wildcards: set[str] | None = None,
    artifacts: dict[str, set[str]] | None = None,
    state_reads: dict[str, set[str]] | None = None,
    local_uses: dict[str, set[str]] | None = None,
    entries: dict[str, set[str]] | None = None,
):
    return guard.Rules(
        module_paths=tuple((rel, mid) for rel, mid in owner_of.items()),
        dir_zone_prefixes=(),
        root_exact=frozenset(),
        root_categories=frozenset(),
        root_zone_id="SYS-ROOT",
        entries={k: frozenset(v) for k, v in (entries or {}).items()},
        apis={},
        seams=(),
        module_ids=frozenset(owner_of.values()),
        events={k: frozenset(v) for k, v in (events or {}).items()},
        event_wildcards=frozenset(event_wildcards or ()),
        artifacts={k: tuple(sorted(v)) for k, v in (artifacts or {}).items()},
        state_reads={k: frozenset(v) for k, v in (state_reads or {}).items()},
        local_uses={k: frozenset(v) for k, v in (local_uses or {}).items()},
    )


# ---------------------------------------------------------------------------
# 捕获原语单元（wr_name / wr_dispatch / wr_artifact_ops / wr_local_uses）
# ---------------------------------------------------------------------------


def test_wr_name_inline_list(guard):
    text = "on:\n  workflow_run:\n    workflows: ['CI', 'Droid Auto Review']\n"
    assert guard.wr_name(text) == ("CI", "Droid Auto Review")


def test_wr_name_block_list(guard):
    text = "on:\n  workflow_run:\n    workflows:\n      - CI\n      - QA\n"
    assert guard.wr_name(text) == ("CI", "QA")


def test_wr_name_star_wildcard(guard):
    text = "on:\n  workflow_run:\n    workflows: ['*']\n"
    assert guard.wr_name(text) == ("*",)


def test_wr_name_absent(guard):
    assert guard.wr_name("on:\n  push:\n    branches: [main]\n") == ()


def test_wr_name_only_within_workflow_run_block(guard):
    """workflows: 不在 workflow_run 块内（如 workflow_call inputs 语境）不捕获。"""
    text = (
        "on:\n  workflow_call:\n    inputs:\n      workflows:\n"
        "        description: 'x'\n  schedule:\n    - cron: '0 * * * *'\n"
    )
    assert guard.wr_name(text) == ()


def test_wr_dispatch_types(guard):
    text = "on:\n  repository_dispatch:\n    types: [droid-task]\n"
    assert guard.wr_dispatch(text) == ("droid-task",)


def test_wr_dispatch_absent(guard):
    assert guard.wr_dispatch("on:\n  workflow_dispatch:\n") == ()


def test_wr_artifact_ops_upload_download_pattern(guard):
    text = (
        "steps:\n"
        "  - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9\n"
        "    with:\n"
        "      name: droid-review-debug-${{ github.run_id }}-lead-1\n"
        "  - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333\n"
        "    with:\n"
        '      pattern: "droid-review-debug-${{ github.run_id }}-lead*"\n'
    )
    ops = guard.wr_artifact_ops(text)
    assert ops == [
        ("upload", "droid-review-debug-${{ github.run_id }}-lead-1"),
        ("download", "droid-review-debug-${{ github.run_id }}-lead*"),
    ]


def test_wr_artifact_ops_ignores_remote_uses_only_lines(guard):
    assert guard.wr_artifact_ops("- uses: actions/checkout@v5\n") == []


def test_wr_local_uses_local_vs_remote(guard):
    text = (
        "steps:\n"
        "  - uses: ./.github/actions/setup-venv\n"
        "  - uses: ./actions/branch-cleanup/\n"
        "  - uses: actions/upload-artifact@cf430e0\n"
        "  - uses: ./engine/.github/actions/setup-byom-go-github\n"
    )
    assert guard.wr_local_uses(text) == [
        "./.github/actions/setup-venv",
        "./actions/branch-cleanup/",
        "./engine/.github/actions/setup-byom-go-github",
    ]


# ---------------------------------------------------------------------------
# 事件执法（unregistered-event-consumption · VAL-EVT-001/003）
# ---------------------------------------------------------------------------


def test_event_consumption_unregistered_producer_red(guard):
    rules = _collab_rules(
        guard,
        {"w/consumer.yml": "mod-a"},
        events={"mod-a": {"Upstream One"}},
    )
    text = (
        "name: consumer\non:\n  workflow_run:\n    workflows: ['Upstream One', 'Ghost Flow']\n"
        "jobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n"
    )
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/consumer.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_EVENT]
    assert "Ghost Flow" in violations[0].detail
    assert "mod-a" in violations[0].detail


def test_event_consumption_registered_green(guard):
    rules = _collab_rules(
        guard,
        {"w/consumer.yml": "mod-a"},
        events={"mod-a": {"Upstream One", "Ghost Flow"}},
    )
    text = "on:\n  workflow_run:\n    workflows: ['Upstream One', 'Ghost Flow']\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/consumer.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert violations == []


def test_event_consumption_dispatch_unregistered_red_registered_green(guard):
    rules = _collab_rules(
        guard,
        {"w/executor.yml": "mod-a"},
        events={},
    )
    text = "on:\n  repository_dispatch:\n    types: [droid-task]\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/executor.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_EVENT]
    assert "droid-task" in violations[0].detail

    ok_rules = _collab_rules(guard, {"w/executor.yml": "mod-a"}, events={"mod-a": {"droid-task"}})
    assert (
        guard.reference_violations(
            ok_rules,
            REPO_ROOT,
            "w/executor.yml",
            guard.Owner(guard.SURFACE_MODULE, "mod-a"),
            text,
        )
        == []
    )


def test_event_wildcard_exception_scope_covers_any_producer(guard):
    """board-sync 通配：例外五要素登记后任意 producer 名消费绿（词表全收语义）。"""
    rules = _collab_rules(
        guard,
        {"w/board.yml": "mod-a"},
        events={"mod-a": set()},
        event_wildcards={"mod-a"},
    )
    text = "on:\n  workflow_run:\n    workflows: ['*']\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/board.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert violations == []


def test_event_wildcard_exception_is_scoped_to_registered_module(guard):
    """通配例外只救登记模块他者仍红（例外不可静默外溢）。"""
    rules = _collab_rules(
        guard,
        {"w/board.yml": "mod-a", "w/other.yml": "mod-b"},
        events={"mod-a": set()},
        event_wildcards={"mod-a"},
    )
    text = "on:\n  workflow_run:\n    workflows: ['*']\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/other.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-b"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_EVENT]


# ---------------------------------------------------------------------------
# 制品执法（unregistered-artifact-pattern · VAL-ART-001）
# ---------------------------------------------------------------------------


def test_artifact_pattern_unregistered_red(guard):
    rules = _collab_rules(
        guard,
        {"w/producer.yml": "mod-a"},
        artifacts={"mod-a": ("known-artifact-*",)},
    )
    text = (
        "steps:\n"
        "  - uses: actions/upload-artifact@cf430e030ddbb5b0\n"
        "    with:\n"
        "      name: unregistered-artifact-name\n"
    )
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/producer.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_ARTIFACT]
    assert "unregistered-artifact-name" in violations[0].detail


def test_artifact_pattern_glob_match_green(guard):
    rules = _collab_rules(
        guard,
        {"w/producer.yml": "mod-a"},
        artifacts={"mod-a": ("debug-${{ github.run_id }}-lead*",)},
    )
    text = (
        "steps:\n"
        "  - uses: actions/download-artifact@9000827ccba6bdab\n"
        "    with:\n"
        '      pattern: "debug-${{ github.run_id }}-lead-validator-2"\n'
    )
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/producer.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert violations == []


def test_artifact_cross_module_registration_required(guard):
    """消费方模块未登记对方生产的 pattern → 红（findings 链双端登记语义）。"""
    rules = _collab_rules(
        guard,
        {"w/producer.yml": "mod-a", "w/consumer.yml": "mod-b"},
        artifacts={"mod-a": ("shared-report*", "shared-report-run-1")},
    )
    text = (
        "steps:\n"
        "  - uses: actions/download-artifact@9000827ccba6bdab\n"
        "    with:\n"
        '      pattern: "shared-report-run-1"\n'
    )
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/consumer.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-b"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_ARTIFACT]


# ---------------------------------------------------------------------------
# 状态读执法（unregistered-state-read · VAL-STAT-001）
# ---------------------------------------------------------------------------


_STATE_PROBE_BODY = (
    "run: |\n"
    '  python3 -c "\n'
    "from pathlib import Path\n"
    "text = Path('.evolution/config.yml').read_text(encoding='utf-8')\n"
    "print(len(text))\n"
    '"\n'
)


def test_state_read_unregistered_path_red(guard):
    rules = _collab_rules(
        guard,
        {"s/reader.py": "mod-a"},
        state_reads={"mod-a": {}},
    )
    text = "from pathlib import Path\n\nprint(Path('.evolution/config.yml').read_text())\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "s/reader.py",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_STATE]
    assert ".evolution/config.yml" in violations[0].detail
    assert "mod-a" in violations[0].detail


def test_state_read_registered_green(guard):
    rules = _collab_rules(
        guard,
        {"s/reader.py": "mod-a"},
        state_reads={"mod-a": {".evolution/config.yml"}},
    )
    text = "from pathlib import Path\n\nprint(Path('.evolution/config.yml').read_text())\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "s/reader.py",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert violations == []


def test_state_read_within_own_module_exempt(guard):
    """模块读自身管辖树零登记（同模块豁免与 import 面同语义）。

    判定载体是登记路径表（STATE_READ_PATHS 词表），owner 字段只作归属提示；
    自模块读他者未登记词表路径同样红（词表外的状态树路径无执法对象）。
    """
    rules = _collab_rules(
        guard,
        {"s/reader.py": "mod-a"},
        state_reads={},
    )
    text = "from pathlib import Path\n\nprint(Path('.own/config.yml').read_text())\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "s/reader.py",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert violations == []


def test_state_read_yaml_open_form_red(guard):
    """yaml/sh 读形态（open+读动词与路径同行）同判词覆盖。"""
    rules = _collab_rules(guard, {"s/reader.sh": "mod-a"}, state_reads={})
    text = "run: with open('.evolution/config.yml') as fh: data = fh.read()\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "s/reader.sh",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_STATE]


def test_state_read_observe_forms_not_enforced(guard):
    """观测形态不执法：散文/注释/docstring 路径字面（无读动词同线）零判词。"""
    rules = _collab_rules(guard, {"s/doc.py": "mod-a"}, state_reads={})
    text = '"""config lives in .evolution/config.yml (see guide)."""\n'
    assert (
        guard.reference_violations(
            rules, REPO_ROOT, "s/doc.py", guard.Owner(guard.SURFACE_MODULE, "mod-a"), text
        )
        == []
    )


# ---------------------------------------------------------------------------
# 本地 uses 执法（unregistered-local-uses · VAL-USES-001）
# ---------------------------------------------------------------------------


def test_local_uses_unregistered_dir_red(guard):
    rules = _collab_rules(
        guard,
        {"w/flow.yml": "mod-a"},
        entries={},
        local_uses={},
    )
    text = "steps:\n  - uses: ./actions/not-registered/\n"
    violations = guard.reference_violations(
        rules,
        REPO_ROOT,
        "w/flow.yml",
        guard.Owner(guard.SURFACE_MODULE, "mod-a"),
        text,
    )
    assert [v.rule for v in violations] == [RULE_USES]
    assert "actions/not-registered/" in violations[0].detail


def test_local_uses_registered_entry_green(guard):
    rules = _collab_rules(
        guard,
        {"w/flow.yml": "mod-a"},
        entries={"mod-a": {"actions/branch-cleanup/"}},
        local_uses={},
    )
    text = "steps:\n  - uses: ./actions/branch-cleanup/\n"
    assert (
        guard.reference_violations(
            rules, REPO_ROOT, "w/flow.yml", guard.Owner(guard.SURFACE_MODULE, "mod-a"), text
        )
        == []
    )


def test_local_uses_explicit_registration_green(guard):
    rules = _collab_rules(
        guard,
        {"w/flow.yml": "mod-a", "scripts/parse.py": "mod-b"},
        entries={},
        local_uses={"mod-a": {"scripts/parse.py"}},
    )
    text = "steps:\n  - uses: ./scripts/parse.py\n"
    assert (
        guard.reference_violations(
            rules, REPO_ROOT, "w/flow.yml", guard.Owner(guard.SURFACE_MODULE, "mod-a"), text
        )
        == []
    )


def test_local_uses_engine_pin_exemption_has_judgement(guard):
    """engine pin 载体（./engine/…）= 登记豁免面（seam dar-lead-calls-engine-scripts
    同源语义）；登记面加载语义由真树契约测试锁 M-DAR local_uses 含 engine/ 前缀。"""
    rules = _collab_rules(
        guard,
        {"w/lead.yml": "mod-a"},
        entries={},
        local_uses={"mod-a": {"engine/"}},
    )
    text = "steps:\n  - uses: ./engine/.github/actions/setup-byom-go-github\n"
    assert (
        guard.reference_violations(
            rules, REPO_ROOT, "w/lead.yml", guard.Owner(guard.SURFACE_MODULE, "mod-a"), text
        )
        == []
    )


def test_remote_uses_exempt_no_judgement(guard):
    """远端 uses（owner/repo@ref）不执法＝明确豁免语义（判词零产出）。"""
    rules = _collab_rules(guard, {"w/flow.yml": "mod-a"})
    text = (
        "steps:\n"
        "  - uses: actions/checkout@fbc6f3992d24\n"
        "  - uses: hdot123/other-repo/.github/action@v1\n"
        "  - uses: docker://alpine:3.18\n"
    )
    assert (
        guard.reference_violations(
            rules, REPO_ROOT, "w/flow.yml", guard.Owner(guard.SURFACE_MODULE, "mod-a"), text
        )
        == []
    )


# ---------------------------------------------------------------------------
# 真树合法通过（登记面 × 执法面全绿）＋ 真源锁
# ---------------------------------------------------------------------------


def test_real_tree_full_repo_green_with_collab_faces(guard):
    rules = guard.load_rules(REPO_ROOT)
    report = guard.evaluate_full_repo(rules, REPO_ROOT)
    assert report.violations == [], (
        f"真树违规: {[v.rule + ':' + v.file for v in report.violations][:10]}"
    )
    assert report.unresolved == 0


def test_real_tree_workflow_run_names_match_registry():
    """13 对 workflow_run 名单逐一与登记 events_consumed 对平（登记面完整性）。"""
    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    wf_names = {}
    for path in sorted(WORKFLOW_DIR.glob("*.yml")):
        m = re.search(r"^name:\s*(.+)$", path.read_text(encoding="utf-8"), re.M)
        assert m, path
        wf_names[path.name] = m.group(1).strip()
    modules = tomllib.loads(MODULES_TOML_PATH.read_text(encoding="utf-8"))
    path_owner = {}
    for row in modules["module"]:
        for prefix in row["paths"]:
            path_owner[prefix] = row["id"]
    pairs = 0
    for rel, expected in _EXPECTED_WR_PAIRS().items():
        owner_mod = path_owner.get(rel)
        assert owner_mod, f"{rel} 未归属模块"
        ev = caps["module"][owner_mod].get("events_consumed")
        assert ev, f"{owner_mod} 缺 events_consumed 登记"
        producers = set(ev.get("producers", []))
        for name in expected:
            if name == "*":
                assert ev.get("wildcard", {}).get("scope", "").startswith("workflows"), rel
                assert ev.get("wildcard", {}).get("owner_module") == owner_mod, rel
                for key in ("scope", "reason", "risk", "owner_module", "review_condition"):
                    assert ev["wildcard"].get(key), f"{owner_mod} 通配例外缺 {key}"
            else:
                assert name in producers, (
                    f"{rel} 监听 {name!r} 未登记于 {owner_mod}.events_consumed"
                )
        pairs += 1
    assert pairs == len(_EXPECTED_WR_PAIRS())


def _EXPECTED_WR_PAIRS() -> dict[str, set[str]]:
    return {
        ".github/workflows/auto-merge.yml": {
            "CI",
            "QA",
            "Droid Auto Review",
            "Evolution Governance",
            "Quality Gate",
        },
        ".github/workflows/board-sync.yml": {"*"},
        ".github/workflows/droid-review-watchdog.yml": {"CI", "Droid Auto Review"},
        ".github/workflows/droid-review.yml": {"Quality Gate"},
        ".github/workflows/quality-gate.yml": {"CI", "QA"},
        ".github/workflows/exception-catcher.yml": {
            "CI",
            "QA",
            "Quality Gate",
            "Droid Task Executor",
            "Runner Image Pin Sentinel",
        },
    }
    # pr-queue-controller 对（Quality Gate / Droid Auto Review 2 名）已随
    # 2026-11-25 退役批摘除（step5 M2 VAL-M2-004；本体 yml 拆除，wr 只从
    # 默认分支放行同名 workflow——已退役载体不会再成为消费者）。
    # 退役哨 tests/test_prq_retirement.py 锁本体缺位与登记销账面。


def test_real_tree_dispatch_registry_matches_workflow():
    """droid-task repository_dispatch 事件登记与工作流定义对平（M-HOOK→M-CAP）。"""
    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    ev = caps["module"]["M-CAP"].get("events_consumed")
    assert ev, "M-CAP 缺 events_consumed"
    assert "droid-task" in set(ev.get("dispatch", []))
    text = (WORKFLOW_DIR / "droid-task.yml").read_text(encoding="utf-8")
    assert guard_module().wr_dispatch(text) == ("droid-task",)
    # 生产者面登记：M-HOOK events_produced 含 droid-task
    hook = caps["module"]["M-HOOK"].get("events_produced")
    assert hook and "droid-task" in set(hook), "M-HOOK 缺 events_produced 登记"


def guard_module():
    return _GUARD


def test_real_tree_findings_artifact_chain_registered():
    """findings 制品链双端登记（M-DAR 生产→M-PUB 消费，pattern 锚一致）。"""
    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    dar = caps["module"]["M-DAR"]["artifacts"]
    pub = caps["module"]["M-PUB"]["artifacts"]
    lead_name = "droid-review-debug-${{ github.run_id }}-lead-${{ github.run_attempt }}"
    validator_name = (
        "droid-review-debug-${{ github.run_id }}-lead-validator-${{ github.run_attempt }}"
    )
    pattern = "droid-review-debug-${{ github.run_id }}-lead*"
    dar_rows = {(r["name"], r["op"]) for r in dar}
    assert (lead_name, "upload") in dar_rows
    assert (validator_name, "upload") in dar_rows
    pub_rows = {(r["name"], r["op"]) for r in pub}
    assert (pattern, "download") in pub_rows
    # pattern 锚一致性：M-PUB 消费 pattern 与 M-DAR 上传名前缀匹配（字符串
    # 前缀口径——upload 名带 run_attempt 段，pattern 以 -lead* glob 收口）。
    prefix = "droid-review-debug-${{ github.run_id }}-lead"
    assert lead_name.startswith(prefix)
    assert validator_name.startswith(prefix)
    assert pattern.startswith(prefix)


def test_real_tree_state_reads_registered(guard):
    rules = guard.load_rules(REPO_ROOT)
    assert rules.state_reads.get("M-CAP") == frozenset({".evolution/config.yml"})
    assert rules.state_reads.get("M-RPACK") == frozenset(
        {".evolution/mirrors.toml", ".evolution/suppress.json"}
    )
    # 读点真实在源：M-CAP inflight_cap 读 config.yml；M-RPACK hygiene 读 mirrors.toml；
    # layout audit 读 suppress.json（health 链路与 evolution 链路共用一张豁免表）
    assert "config.yml" in (REPO_ROOT / "src/infra_core/engine/inflight_cap.py").read_text(
        encoding="utf-8"
    )
    hygiene = (REPO_ROOT / "src/infra_core/packs/memory/hygiene.py").read_text(encoding="utf-8")
    assert "mirrors.toml" in hygiene
    # 归属真源：两路径在他模块管辖树（跨模块读登记语义）
    assert rules.state_reads.get("M-CAP") == frozenset({".evolution/config.yml"})
    assert rules.state_reads.get("M-RPACK") == frozenset(
        {".evolution/mirrors.toml", ".evolution/suppress.json"}
    )


def test_real_tree_local_uses_all_registered(guard):
    """真树全部本地 uses 行逐一被登记面覆盖（对方 entry/自模块 entry/local_uses）。"""
    rules = guard.load_rules(REPO_ROOT)
    misses: list[str] = []
    for path in sorted(WORKFLOW_DIR.glob("*.yml")):
        rel = path.relative_to(REPO_ROOT).as_posix()
        owner = rules.resolve(rel)
        text = path.read_text(encoding="utf-8")
        for target in guard.wr_local_uses(text):
            stripped = target[2:] if target.startswith("./") else target
            if stripped.startswith("engine/"):
                continue  # engine pin 载体豁免（判例 test_local_uses_engine_pin_exemption）
            target_owner = rules.resolve(stripped)
            if target_owner.surface != guard.SURFACE_MODULE:
                target_owner = rules.resolve(stripped + "/")
            covered = False
            if target_owner.surface == guard.SURFACE_MODULE:
                if target_owner.id == owner.id:
                    covered = True
                elif rules.entry_covers(target_owner.id, stripped) or rules.entry_covers(
                    target_owner.id, stripped + "/"
                ):
                    covered = True
            if not covered and (
                rules.entry_covers(owner.id, stripped)
                or rules.entry_covers(owner.id, stripped + "/")
            ):
                covered = True
            if not covered and any(
                stripped == reg or stripped.startswith(reg)
                for reg in rules.local_uses.get(owner.id, frozenset())
            ):
                covered = True
            if not covered:
                misses.append(f"{rel}: {target}")
    assert misses == [], f"本地 uses 未登记: {misses}"


def test_real_tree_artifact_ops_all_registered(guard):
    """真树全部 upload/download name/pattern 逐一被登记 artifacts 覆盖。"""
    rules = guard.load_rules(REPO_ROOT)
    import fnmatch as _fn

    misses: list[str] = []

    def _covered(owner_id: str, name: str) -> bool:
        return any(_fn.fnmatch(name, pat) for pat in rules.artifacts.get(owner_id, ()))

    for path in sorted(
        list(WORKFLOW_DIR.glob("*.yml")) + list((REPO_ROOT / "actions").rglob("*.yml"))
    ):
        rel = path.relative_to(REPO_ROOT).as_posix()
        owner = rules.resolve(rel)
        if owner.surface != guard.SURFACE_MODULE:
            continue
        for _op, name in guard.wr_artifact_ops(path.read_text(encoding="utf-8")):
            if not _covered(owner.id, name):
                misses.append(f"{rel}: {name}")
    assert misses == [], f"制品名未登记: {misses}"


def test_real_tree_events_enforcement_green(guard):
    """13 对名单＋dispatch＋通配在真树执法面全绿（登记后证明合法通过）。"""
    rules = guard.load_rules(REPO_ROOT)
    total_red = []
    for path in sorted(WORKFLOW_DIR.glob("*.yml")):
        rel = path.relative_to(REPO_ROOT).as_posix()
        owner = rules.resolve(rel)
        violations = guard.reference_violations(
            rules, REPO_ROOT, rel, owner, path.read_text(encoding="utf-8")
        )
        total_red.extend(
            v for v in violations if v.rule in {RULE_EVENT, RULE_ARTIFACT, RULE_STATE, RULE_USES}
        )
    assert total_red == [], f"协作面执法红: {[v.rule + ':' + v.file for v in total_red][:10]}"


# ---------------------------------------------------------------------------
# 通配例外五要素（VAL-EVT-002）
# ---------------------------------------------------------------------------


def test_wildcard_exception_five_elements_locked():
    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    ev = caps["module"]["M-MERGE"]["events_consumed"]
    wc = ev["wildcard"]
    for key in ("scope", "reason", "risk", "owner_module", "review_condition"):
        assert wc.get(key), f"通配例外缺五要素 {key}"
    assert wc["owner_module"] == "M-MERGE"
    assert "27" in wc["scope"], "例外范围应声明 workflows 全量"
    assert wc["review_condition"], "复审条件不得为空"


# ---------------------------------------------------------------------------
# 动态调用形态归类（VAL-STAT-002：判例＋未覆盖清单不虚称）
# ---------------------------------------------------------------------------


def test_probe_classification_table_shape():
    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    table = caps.get("probe_classification")
    assert isinstance(table, dict) and "entries" in table and "uncovered" in table
    assert table.get("schema_note"), "probe_classification 缺 schema_note"
    kinds = {"probe", "dynamic-import", "seam", "text-read"}
    for row in table["entries"]:
        assert set(row.keys()) == {"id", "owner", "shape", "subject", "basis"}, (
            f"probe_classification 条目键集漂移: {row.get('id')}"
        )
        assert row["shape"] in kinds, f"{row['id']} 形态词表外: {row['shape']}"
        assert row["subject"] and row["basis"], row["id"]
    assert table["uncovered"], "未覆盖清单不得为空（不虚称覆盖）"
    for item in table["uncovered"]:
        assert set(item.keys()) == {"form", "reason"}, f"未覆盖条目键集漂移: {item.get('form')}"
    covered_shapes = {row["shape"] for row in table["entries"]}
    assert covered_shapes <= kinds
    # 四登记探针在册（mission 面：ci_health/livetruth/repo_health/board-sync 拉取 import）
    entry_ids = {row["id"] for row in table["entries"]}
    assert {
        "obs-gateway-module-import-smoke",
        "tiers-doc-baseline-literals",
        "obs-version-alignment-read",
        "merge-inline-parse-fetch",
    } <= entry_ids


def test_dynamic_import_forms_have_classification_rows():
    """pkgutil/__import__/sys.path.insert 三形态逐形有归属判定（登记或缝引用）。"""
    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    table = caps["probe_classification"]
    basis_blob = (
        " ".join(row["basis"] for row in table["entries"])
        + " "
        + " ".join(item["form"] + item["reason"] for item in table["uncovered"])
    )
    for token in ("__import__", "pkgutil", "sys.path"):
        assert token in basis_blob, f"动态形态 {token} 未归类（登记 basis 或未覆盖清单）"


def test_dynamic_forms_absent_from_production_tree():
    """生产树零新增动态 import 逃逸面：__import__/pkgutil 仅存活于登记探针载体。"""
    allowed_subjects = {
        "scripts/ci_health_check.sh",
        ".github/workflows/board-sync.yml",
        "scripts/livetruth_probes.py",
        "scripts/repo_health_check.sh",
    }
    hits: list[str] = []
    for path in (REPO_ROOT / "scripts").glob("*.py"):
        if path.relative_to(REPO_ROOT).as_posix() in allowed_subjects:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if re.search(r"__import__\(|importlib\.import_module\(", text):
            hits.append(path.name)
    assert hits == [], f"登记载体外新增动态 import 面: {hits}"


# ---------------------------------------------------------------------------
# 探针树红绿双口径（VAL-EVT/ART/STAT-001 主探针：git add → 红 → 移除 → 绿）
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def probe_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    # 复制窗口持锁（见单源 tests/tree_probe_lock.py 注释）：基座文件与 HEAD 一致。
    from tests.tree_probe_lock import tree_probe_lock as _lock

    with _lock():
        root = tmp_path_factory.mktemp("b2-collab-probe")
        target = root / "tree"
        target.mkdir()
        manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
        assert manifest, "真树 tracked 清单为空，探针基座无法构建"
        for raw in manifest.split(b"\0"):
            if not raw:
                continue
            rel = raw.decode("utf-8", "surrogateescape")
            src = REPO_ROOT / rel
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        # 施工窗口补拷（B3 单源化）：登记正本引用的共享解析器在 B3 PR 合入前
        # 处 untracked 态；合入后入 tracked 清单，此段成为无害冗余。
        for rel in ("scripts/module_resolution.py",):
            src = REPO_ROOT / rel
            if src.is_file() and not (target / rel).is_file():
                (target / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target / rel)
        subprocess.run(["git", "init", "-q"], check=True, cwd=target)
        subprocess.run(["git", "add", "-A"], check=True, cwd=target)
        subprocess.run(
            [
                "git",
                "-c",
                "user.email=probe@example.invalid",
                "-c",
                "user.name=probe",
                "commit",
                "-q",
                "-m",
                "probe base",
            ],
            check=True,
            cwd=target,
        )
    return target


def _restore(path: Path, original: str) -> None:
    path.write_text(original, encoding="utf-8")


def test_probe_workflow_run_unregistered_red_then_removal_green(probe_tree):
    """VAL-EVT-001 主探针：workflow 新增监听未登记 producer → 红且点名；撤销 → 绿。"""
    villain = probe_tree / ".github" / "workflows" / "ci.yml"
    original = villain.read_text(encoding="utf-8")
    assert "workflow_run:\n" not in original
    injected = original.replace(
        "on:\n",
        "on:\n  workflow_run:\n    workflows: ['Ghost Producer']\n    types: [completed]\n",
        1,
    )
    assert injected != original, "探针手术锚点未命中（on: 段漂移）"
    villain.write_text(injected, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 1, f"未登记 producer 监听应红（exit 1）:\n{out}"
    assert RULE_EVENT in out
    assert "Ghost Producer" in out
    assert ".github/workflows/ci.yml" in out

    _restore(villain, original)
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"撤销后应绿（exit 0）:\n{out}"
    assert "clean" in out


def test_probe_dispatch_unregistered_red_then_registered_green(probe_tree):
    """VAL-EVT-003 主探针：repository_dispatch 未登记事件红；登记后绿。"""
    villain = probe_tree / ".github" / "workflows" / "droid-task.yml"
    original = villain.read_text(encoding="utf-8")
    assert "types: [droid-task]" in original
    injected = original.replace(
        "types: [droid-task]",
        "types: [droid-task, wall-probe-event]",
        1,
    )
    assert injected != original
    villain.write_text(injected, encoding="utf-8")
    registry = probe_tree / "docs" / "specs" / "module-capabilities.toml"
    original_registry = registry.read_text(encoding="utf-8")
    try:
        code, out = _run_guard(probe_tree, "--full-repo")
        assert code == 1, f"未登记 dispatch 事件应红:\n{out}"
        assert RULE_EVENT in out and "wall-probe-event" in out
        assert "M-CAP" in out, f"红输出须点名消费方模块归属:\n{out}"

        # 登记（同批登记面语法）后同探针绿
        registered = original_registry.replace(
            'dispatch = ["droid-task"]', 'dispatch = ["droid-task", "wall-probe-event"]', 1
        )
        assert registered != original_registry, "登记手术锚点未命中（dispatch 行漂移）"
        registry.write_text(registered, encoding="utf-8")
        code, out = _run_guard(probe_tree, "--full-repo")
        assert code == 0, f"登记后应绿:\n{out}"
        assert "clean" in out
    finally:
        registry.write_text(original_registry, encoding="utf-8")
        villain.write_text(original, encoding="utf-8")
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


def test_probe_artifact_pattern_unregistered_red_then_removal_green(probe_tree):
    """VAL-ART-001 主探针：upload 未登记 artifact 名红；撤销绿。"""
    villain = probe_tree / ".github" / "workflows" / "qa.yml"
    original = villain.read_text(encoding="utf-8")
    anchor = "      - name: Upload coverage XML"
    assert anchor in original, "探针手术锚点未命中（Upload coverage XML 行漂移）"
    injected = original.replace(
        anchor,
        "- name: Upload probe artifact\n"
        "        if: always()\n"
        "        uses: actions/upload-artifact@0000000000000000000000000000000000000000\n"
        "        with:\n"
        "          name: wall-probe-unregistered-artifact\n"
        "          path: probe.txt\n" + anchor,
        1,
    )
    assert injected != original
    villain.write_text(injected, encoding="utf-8")
    try:
        code, out = _run_guard(probe_tree, "--full-repo")
        assert code == 1, f"未登记 artifact 名应红:\n{out}"
        assert RULE_ARTIFACT in out and "wall-probe-unregistered-artifact" in out
        assert "M-TIERS" in out, f"红输出须点名生产方模块归属:\n{out}"
    finally:
        _restore(villain, original)
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


def test_probe_state_read_unregistered_red_then_removal_green(probe_tree):
    """VAL-STAT-001 主探针：跨模块读他模块状态树未登记路径红；撤销绿。"""
    villain = probe_tree / "scripts" / "check_boundary.py"
    original = villain.read_text(encoding="utf-8")
    villain.write_text(
        original
        + "\n\nfrom pathlib import Path\nprint(Path('.evolution/config.yml').read_text())\n",
        encoding="utf-8",
    )
    try:
        code, out = _run_guard(probe_tree, "--full-repo")
        assert code == 1, f"未登记状态读应红:\n{out}"
        assert RULE_STATE in out
        assert ".evolution/config.yml" in out
        assert "M-GOV" in out and "M-EVO" in out, f"红输出须点名消费方与提供方模块归属:\n{out}"
    finally:
        _restore(villain, original)
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, f"撤销后应绿:\n{out}"


def test_probe_local_uses_unregistered_red_then_removal_green(probe_tree):
    """VAL-USES-001 主探针：本地 uses 指向未登记目录红；撤销绿。"""
    villain = probe_tree / ".github" / "workflows" / "ci.yml"
    original = villain.read_text(encoding="utf-8")
    anchor = "        uses: ./.github/actions/setup-venv"
    assert anchor in original, "探针手术锚点未命中（setup-venv uses 行漂移）"
    injected = original.replace(
        anchor,
        "        uses: ./actions/wall-probe-unregistered/\n" + anchor,
        1,
    )
    assert injected != original
    villain.write_text(injected, encoding="utf-8")
    try:
        code, out = _run_guard(probe_tree, "--full-repo")
        assert code == 1, f"未登记本地 uses 应红:\n{out}"
        assert RULE_USES in out and "actions/wall-probe-unregistered/" in out
        assert "M-TIERS" in out, f"红输出须点名消费方模块归属:\n{out}"
    finally:
        _restore(villain, original)
    code, out = _run_guard(probe_tree, "--full-repo")
    assert code == 0, out


# ---------------------------------------------------------------------------
# 判词纪律（只增不改）：既有四判词 + exit code 语义零变更
# ---------------------------------------------------------------------------


def test_legacy_judge_words_unchanged(guard):
    assert guard.RULE_UNREGISTERED == "unregistered-new-file"
    assert guard.RULE_BOUNDARY == "boundary-crossing-rename"
    assert guard.RULE_DIRECT_IMPORT == "non-whitelisted-direct-import"
    assert guard.RULE_PATH_ANCHOR == "path-anchor-violation"


def test_new_judge_words_added_only(guard):
    words = {RULE_EVENT, RULE_ARTIFACT, RULE_STATE, RULE_USES}
    legacy = {
        guard.RULE_UNREGISTERED,
        guard.RULE_BOUNDARY,
        guard.RULE_DIRECT_IMPORT,
        guard.RULE_PATH_ANCHOR,
    }
    assert words.isdisjoint(legacy)
    assert len(words) == 4


def test_exit_code_semantics_preserved(probe_tree):
    """exit 0/1/2 三态：真树绿 0 / 探针红 1 / 无规则源环境错 2（--probe-root 悬空）。

    真 0 腿持真树探针互斥锁：B1 套的 e2e 探针注入窗口内真树短暂红（xdist
    跨文件并发），锁对齐两套件的真树全仓口径。
    """
    from tests.tree_probe_lock import tree_probe_lock as _lock

    with _lock():
        code, _ = _run_guard(REPO_ROOT, "--full-repo")
        assert code == 0
    proc = subprocess.run(
        [sys.executable, str(GUARD_PATH), "--full-repo", "--probe-root", "no-such-tree"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "ENV-ERROR" in proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# schema v4 契约同步（守卫侧：MODULE_KEYS 新键 + schema_version=4 + 负例）
# ---------------------------------------------------------------------------


def _load_caps() -> dict:
    with open(CAPABILITIES_PATH, "rb") as fh:
        return tomllib.load(fh)


def _validate_caps(data: dict) -> None:
    _GUARD._validate_capabilities(data, REPO_ROOT)


def test_schema_version_is_five():
    """schema v5（M1 · VAL-M1-001）：登记正本与守卫词表同批推进。"""
    assert _load_caps()["schema_version"] == 5


def test_guard_rejects_stale_schema_v4():
    data = _load_caps()
    data["schema_version"] = 4
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_negative_bad_event_consumer_shape_rejected(guard):
    data = _load_caps()
    data["module"]["M-CAP"]["events_consumed"] = {"producers": "not-a-list"}
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_negative_dangling_event_producer_name_rejected(guard):
    """登记 producer 不在真仓 workflow 名词表 → ValueError（悬空名单红）。"""
    data = _load_caps()
    data["module"]["M-MERGE"]["events_consumed"]["producers"].append("Ghost Flow")
    with pytest.raises(ValueError) as ei:
        _validate_caps(data)
    assert "Ghost Flow" in str(ei.value)
    assert "events_consumed" in str(ei.value)


def test_negative_wildcard_missing_element_rejected(guard):
    data = _load_caps()
    del data["module"]["M-MERGE"]["events_consumed"]["wildcard"]["review_condition"]
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_negative_bad_artifact_row_rejected(guard):
    data = _load_caps()
    data["module"]["M-DAR"]["artifacts"].append({"name": "x", "op": "teleport"})
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_negative_artifact_op_requires_matching_path(guard):
    """op=upload/download 的载体须真实在树（防悬空载体登记）。"""
    data = _load_caps()
    data["module"]["M-OBS"]["artifacts"] = [
        {
            "name": "ghost-artifact",
            "op": "upload",
            "path": "scripts/no_such_wall_carrier.yml",
            "consumers": [],
        }
    ]
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_negative_state_read_owner_mismatch_rejected(guard):
    """state_reads 登记自模块管辖路径 → ValueError（只许跨模块读登记）。"""
    data = _load_caps()
    data["module"]["M-EVO"]["state_reads"] = [".evolution/config.yml"]
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_negative_local_uses_dangling_path_rejected(guard):
    data = _load_caps()
    data["module"]["M-GOV"]["local_uses"] = ["./actions/no-such-action/"]
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_negative_bad_probe_classification_shape_rejected(guard):
    data = _load_caps()
    data["probe_classification"]["entries"].append(
        {"id": "x", "owner": "M-GOV", "shape": "teleport"}
    )
    with pytest.raises(ValueError):
        _validate_caps(data)


def test_guard_stdlib_only_after_collab_extension():
    """B3 单源化适配：仓内裸脚本（scripts/module_resolution.py 共享解析器，
    stdlib-only 本体）与 stdlib 一并放行——第三方依赖面判定不变。"""
    tree = __import__("ast").parse(GUARD_PATH.read_text(encoding="utf-8"))
    mods = set()
    for node in __import__("ast").walk(tree):
        if isinstance(node, __import__("ast").Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, __import__("ast").ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    repo_local_scripts = {
        p.stem for p in (REPO_ROOT / "scripts").glob("*.py") if p.name != GUARD_PATH.name
    }
    allowed = set(sys.stdlib_module_names) | repo_local_scripts
    assert mods <= allowed, f"非 stdlib/仓内脚本依赖: {sorted(mods - allowed)}"
