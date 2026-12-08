"""scrutiny r1 修复判例锁（fix-scrutiny-r1-wall-gaps · VAL-EVT-001 复现面 / VAL-SYM-005 四面 / VAL-CROSS-003 探针面）。

# wall-registry-change: true

四组判例（全部契约先行：本件先红后绿）：

* 多行 flow 形态 YAML 名单捕获（VAL-EVT-001 复现）：``workflows:`` 后跨行
  flow 序列（``[`` 在后续行闭合，逐项带引号/逗号分隔）与逐项行形态——
  wr_name/wr_dispatch 此前零捕获（exception-catcher.yml:59-66 实证漏洞），
  修复后必须与 PyYAML 真解析逐项对平；单元判例 + 真树 round-trip 常驻。
* --impact 四面推导（VAL-SYM-005）：消费方清单从 api/entry 面扩展
  events_consumed/artifacts/state_reads 三面（断言原文点名四面来源）；
  M-QG 的登记事件消费方（M-MERGE）必须在输出且 capability 可回溯登记。
* 符号捕获加固（B1 假绿面收口）：反斜杠续行与首符号内联括号 from-import
  经 regex fallback 退化为模块级捕获（entry 面放行）的假绿形态——修复后
  两形态按符号子句逐符号执法；fallback 对含尾逗号/反斜杠的不可解析 from
  行拒绝宽化到 entry 授权。
* 真树三合一探针（VAL-CROSS-003 承载面）：单次守卫运行同时红三类判词
  （未登记符号 + 未登记事件 + 未登记状态读）且原因含模块归属——
  编号 transcript 落 evidence/step4-api-wall/b3-fix/（断言验证权在
  user-testing validator，本件只锁守卫能力本身）。

* 引号体 -c 载荷探针（step5-M3 · VAL-M3-002）：真树注入未登记符号引号体
  载荷红／登记符号载荷绿／树还原基线绿三段判例＋真树全仓引号体判词零违规
  （41 处标准库 -c 现状零误伤锁）。

判词纪律：只增不改——既有判词语义、exit code（0/1/2）与 fail-closed 行为
零变更；真树探针注入窗口持单源树探针互斥锁 tests/tree_probe_lock.py
（跨套件竞态纪律，hardening 快照口径同锁族）。
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.tree_probe_lock import tree_probe_lock

try:
    import yaml as _yaml  # PyYAML：dev 依赖在案（types-PyYAML 同批）；
except ImportError:  # pragma: no cover
    _yaml = None

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_PATH = REPO_ROOT / "scripts" / "check_module_wall.py"
CAPABILITIES_PATH = REPO_ROOT / "docs" / "specs" / "module-capabilities.toml"
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
# 真树探针互斥锁单源＝tests/tree_probe_lock.py（hardening 快照口径同锁族，
# run 45087850044 竞态修复）。

pytestmark = [pytest.mark.business_policy, pytest.mark.security]

RULE_EVENT = "unregistered-event-consumption"
RULE_STATE = "unregistered-state-read"
RULE_DIRECT_IMPORT = "non-whitelisted-direct-import"


def _load_guard():
    spec = importlib.util.spec_from_file_location(
        "check_module_wall_scrutiny_under_test", GUARD_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_module_wall_scrutiny_under_test"] = module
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
# ① 多行 flow 形态名单捕获（VAL-EVT-001 复现 · wr_name/wr_dispatch 双函数）
# ---------------------------------------------------------------------------


def test_wr_name_multiline_flow_list(guard):
    """跨行 flow 序列（exception-catcher.yml 实证形态）逐项捕获。"""
    text = (
        "name: consumer\n"
        "on:\n"
        "  workflow_run:\n"
        "    workflows:\n"
        "      [\n"
        '        "CI",\n'
        '        "Quality Gate",\n'
        "      ]\n"
        "    types: [completed]\n"
    )
    assert guard.wr_name(text) == ("CI", "Quality Gate")


def test_wr_name_multiline_flow_all_one_per_line(guard):
    """逐项行形态（``[`` 首行起、每行一项）：同型捕获零遗漏。"""
    text = (
        "on:\n"
        "  workflow_run:\n"
        "    workflows: [\n"
        "      'Upstream Alpha',\n"
        "      'Upstream Beta',\n"
        "    ]\n"
        "    types: [completed]\n"
    )
    assert guard.wr_name(text) == ("Upstream Alpha", "Upstream Beta")


def test_wr_dispatch_multiline_flow_list(guard):
    """repository_dispatch types 多行 flow 形态同捕获（wr_dispatch 同盲区收口）。"""
    text = (
        "on:\n"
        "  repository_dispatch:\n"
        "    types:\n"
        "      [\n"
        '        "hook-task",\n'
        '        "frontdoor-task",\n'
        "      ]\n"
    )
    assert guard.wr_dispatch(text) == ("hook-task", "frontdoor-task")


def test_wr_dispatch_types_multiline_one_per_line(guard):
    text = "on:\n  repository_dispatch:\n    types: [\n      'evt-a',\n      'evt-b',\n    ]\n"
    assert guard.wr_dispatch(text) == ("evt-a", "evt-b")


def test_wr_name_inline_and_block_forms_unchanged(guard):
    """既有两形态语义零削弱（inline 与 dash-block 判例同批回归）。"""
    inline = "on:\n  workflow_run:\n    workflows: ['CI', 'QA']\n"
    assert guard.wr_name(inline) == ("CI", "QA")
    block = "on:\n  workflow_run:\n    workflows:\n      - CI\n      - QA\n"
    assert guard.wr_name(block) == ("CI", "QA")
    assert guard.wr_name("on:\n  workflow_run:\n    workflows: ['*']\n") == ("*",)


@pytest.mark.skipif(_yaml is None, reason="PyYAML unavailable")
def test_real_tree_wr_names_roundtrip_against_yaml_parse():
    """真树 round-trip（契约原文）：全部 workflow 的 workflow_run 名单与真实
    YAML 解析逐项对平——解析盲区（含本批多行 flow 形态）即红。"""
    mismatched: list[str] = []
    for path in sorted(WORKFLOW_DIR.glob("*.y*ml")):
        raw = path.read_text(encoding="utf-8")
        doc = _yaml.safe_load(raw)
        triggers = (doc or {}).get("on") or (doc or {}).get(True) or {}
        wr = triggers.get("workflow_run") if isinstance(triggers, dict) else None
        expected = tuple(wr.get("workflows") or ()) if isinstance(wr, dict) else ()
        rd = triggers.get("repository_dispatch") if isinstance(triggers, dict) else None
        expected_dispatch = tuple(rd.get("types") or ()) if isinstance(rd, dict) else ()
        got = _GUARD.wr_name(raw)
        got_dispatch = _GUARD.wr_dispatch(raw)
        if sorted(got) != sorted(expected) or "*" not in got and got != tuple(expected):
            if sorted(got) != sorted(expected):
                mismatched.append(f"{path.name}: wr_name={got} yaml={expected}")
        if sorted(got_dispatch) != sorted(expected_dispatch):
            mismatched.append(f"{path.name}: wr_dispatch={got_dispatch} yaml={expected_dispatch}")
    assert mismatched == [], f"守卫捕获与真实 YAML 解析不一致: {mismatched}"


def test_real_tree_exception_catcher_five_producers_captured(guard):
    """实证漏洞面锁定：exception-catcher.yml（多行 flow 形态）五源名单全捕获。"""
    raw = (WORKFLOW_DIR / "exception-catcher.yml").read_text(encoding="utf-8")
    names = guard.wr_name(raw)
    assert set(names) == {
        "CI",
        "QA",
        "Quality Gate",
        "Droid Task Executor",
        "Runner Image Pin Sentinel",
    }
    assert names == guard.wr_name(raw), "捕获须稳定"


def test_probe_tree_multiline_flow_ghost_producer_red_then_removal_green():
    """主探针（契约原文形态）：多行 flow 形态注入未登记 producer → 红；
    撤销 → 绿。载体＝ci.yml（M-TIERS：个体 producer 名执法不被通配例外豁免，
    exception-catcher 同形态载体则归 M-MERGE 通配面）。"""
    with tree_probe_lock():
        import shutil
        import tempfile

        tmp_root = Path(tempfile.mkdtemp(prefix="scrutiny-probe-"))
        target = tmp_root / "tree"
        target.mkdir()
        try:
            manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
            for raw_path in manifest.split(b"\0"):
                if not raw_path:
                    continue
                rel = raw_path.decode("utf-8", "surrogateescape")
                dst = target / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(REPO_ROOT / rel, dst)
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
            villain = target / ".github" / "workflows" / "ci.yml"
            original = villain.read_text(encoding="utf-8")
            assert "workflow_run:\n" not in original
            injected = original.replace(
                "on:\n",
                "on:\n"
                "  workflow_run:\n"
                "    workflows:\n"
                "      [\n"
                '        "Ghost Producer",\n'
                "      ]\n"
                "    types: [completed]\n",
                1,
            )
            assert injected != original, "探针手术锚点未命中（on: 段漂移）"
            villain.write_text(injected, encoding="utf-8")
            code, out = _run_guard(target, "--full-repo")
            assert code == 1, f"多行 flow 未登记 producer 应红（exit 1）:\n{out}"
            assert RULE_EVENT in out
            assert "Ghost Producer" in out
            assert ".github/workflows/ci.yml" in out
            villain.write_text(original, encoding="utf-8")
            code, out = _run_guard(target, "--full-repo")
            assert code == 0, f"撤销后应绿（exit 0）:\n{out}"
            assert "clean" in out
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)


# ---------------------------------------------------------------------------
# ③ --impact 四面推导（VAL-SYM-005）
# ---------------------------------------------------------------------------


def _impact(root: Path, target: str) -> tuple[int, str]:
    return _run_guard(root, "--impact", target)


def test_impact_event_carrier_is_real_consumer_side_listener():
    """event capability 载体＝消费方 events_consumed 登记名在消费方在册
    workflow 触发段（workflow_run 名单/repository_dispatch types）字面命中
    的真实监听文件，非目标模块首个在册 workflow 启发式回溯。

    r4 user-testing 抓获的守卫缺陷（check_module_wall.py 旧
    _impact_event_carrier）：对目标模块一律返回其首个在册 workflow 路径
    ——M-CAP 的 "Droid Task Executor" 边曾锚 droid-task.yml（被触发的
    dispatcher 非监听者；消费方 M-MERGE 真监听在 exception-catcher.yml），
    M-TIERS 的全部 producer 曾恒报 ci.yml（首条在册 workflow；
    "Runner Image Pin Sentinel" 真载体是 runner-image-pin-sentinel.yml，
    CI/QA/QG 等名单消费方的真监听各在各自己在册文件）。本判例三源独立
    重推（TOML 登记名单 × workflow 触发段扫描 × 模块归属），与守卫输出
    按 (consumer, name) 逐条对平。"""
    import re

    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    mods = tomllib.loads((REPO_ROOT / "docs/specs/modules.toml").read_text("utf-8"))
    owner_of_wf = {}
    for row in mods["module"]:
        for p in row["paths"]:
            if p.startswith(".github/workflows/"):
                owner_of_wf[p] = row["id"]

    # 全仓触发段扫描：name → 监听文件清单（wr 名单或 dispatch types 字面命中；
    # 名单 flow 序列跨行闭合——DOTALL 捕获到闭括号，与守卫 _yaml_block 同形状）。
    def _flow_list_items(body: str) -> list[str]:
        return [
            a or b or c.strip("'\"")
            for a, b, c in re.findall(r"'([^']+)'|\"([^\"]+)\"|([^,\s][^,]*?)(?:,|\s*$)", body)
        ]

    all_listener: dict[str, list[str]] = {}
    for path in sorted(WORKFLOW_DIR.glob("*.yml")):
        text = path.read_text("utf-8")
        rel = path.relative_to(REPO_ROOT).as_posix()
        for m in re.finditer(r"^\s*workflows:\s*\[(.*?)\]", text, re.M | re.S):
            for item in _flow_list_items(m.group(1)):
                all_listener.setdefault(item, []).append(rel)
        # 逐项行形态（workflows: 换行 - item）：捕获至缩进浅于键行的下一键。
        for km in re.finditer(r"^(\s*)workflows:\s*$", text, re.M):
            indent = len(km.group(1))
            lines = text[km.end() :].splitlines()
            for line in lines:
                li = line.lstrip(" \t")
                ci = len(line) - len(li)
                if not li:
                    continue
                if ci <= indent:
                    break
                im = re.match(r"-\s+(.*)$", li)
                if im:
                    qm = re.match(r"'([^']+)'|\"([^\"]+)\"|(\S+)", im.group(1).strip())
                    if qm:
                        name = qm.group(1) or qm.group(2) or qm.group(3)
                        all_listener.setdefault(name.strip("'\""), []).append(rel)
        dm = re.search(r"^\s*types:\s*\[(.*?)\]", text, re.M | re.S)
        if re.search(r"^\s*repository_dispatch:", text, re.M) and dm:
            for item in _flow_list_items(dm.group(1)):
                all_listener.setdefault(item, []).append(rel)

    def expected_carriers(target_mod: str) -> set[tuple[str, str, str]]:
        """登记消费名单 ∩ 目标模块生产词表 → {(consumer, name, carrier)}。

        载体＝消费方在册 workflow 中触发段字面含该登记名的文件（排序首）；
        消费方在册文件零字面命中＝登记 dormant（消费经编排链中介）→ 载体
        空串，锚不悬空也不指到无关文件。"""
        wf_names: set[str] = set()
        owner_paths = [p for p in owner_of_wf if owner_of_wf[p] == target_mod]
        for path in WORKFLOW_DIR.glob("*.yml"):
            rel = path.relative_to(REPO_ROOT).as_posix()
            if rel not in owner_paths:
                continue
            m = re.search(r"^name:\s*(.+?)\s*$", path.read_text("utf-8"), re.M)
            if m:
                wf_names.add(m.group(1).strip().strip("'\""))
        produced = set(caps["module"].get(target_mod, {}).get("events_produced") or [])
        vocabulary = wf_names | produced
        expected: set[tuple[str, str, str]] = set()
        for consumer_id, cap in caps["module"].items():
            if consumer_id == target_mod:
                continue
            ev = cap.get("events_consumed") or {}
            wanted = [
                n
                for n in (*(ev.get("producers") or []), *(ev.get("dispatch") or []))
                if n in vocabulary
            ]
            owned_paths = [p for p in owner_of_wf if owner_of_wf[p] == consumer_id]
            for name in wanted:
                owned_hits = sorted(rel for rel in all_listener.get(name, []) if rel in owned_paths)
                carrier = owned_hits[0] if owned_hits else ""
                expected.add((consumer_id, name, carrier))
        return expected

    # 失败探针点名两处已知失真（r4 synthesis 原始复现面）：
    # (a) M-CAP 边（消费方 M-MERGE × "Droid Task Executor"）载体曾锚
    #     droid-task.yml（生产侧 dispatcher）；修后＝消费方真监听文件
    #     exception-catcher.yml（其 workflow_run 名单字面含该名）；
    # (b) M-TIERS 的 "Runner Image Pin Sentinel" 边（消费方 M-MERGE）载体
    #     曾恒 ci.yml；修后＝runner-image-pin-sentinel.yml（监听该名的
    #     exception-catcher 在 M-MERGE 在册文件中字面命中）。
    code, out = _impact(REPO_ROOT, "M-CAP")
    assert code == 0, out
    data = json.loads(out[out.index("{") :])
    got = {
        (consumer["module"], c["name"], c["path"])
        for consumer in data["consumers"]
        for c in consumer["capabilities"]
        if c["kind"] == "event"
    }
    assert got == expected_carriers("M-CAP"), (
        f"M-CAP: 载体推导 {sorted(got)} ≠ 真实监听文件 {sorted(expected_carriers('M-CAP'))}"
    )
    assert ("M-MERGE", "Droid Task Executor", ".github/workflows/exception-catcher.yml") in got
    assert not any(p == ".github/workflows/droid-task.yml" for _, _, p in got), (
        "载体不得是生产侧 dispatcher 文件"
    )

    code, out = _impact(REPO_ROOT, "M-TIERS")
    assert code == 0, out
    data = json.loads(out[out.index("{") :])
    got = {
        (consumer["module"], c["name"], c["path"])
        for consumer in data["consumers"]
        for c in consumer["capabilities"]
        if c["kind"] == "event"
    }
    expected = expected_carriers("M-TIERS")
    assert got == expected, f"M-TIERS: 载体推导 {sorted(got)} ≠ 真实监听文件 {sorted(expected)}"
    assert (
        "M-MERGE",
        "Runner Image Pin Sentinel",
        ".github/workflows/exception-catcher.yml",
    ) in got
    assert ("M-HEAL", "CI", ".github/workflows/droid-review-watchdog.yml") in got
    assert ("M-DAR", "CI", "") in got  # dormant 名单：M-DAR 在册 lead workflow 无 wr 段
    assert ("M-PUB", "CI", "") in got  # dormant 名单：M-PUB 在册文件无一监听 CI
    assert not any(p == ".github/workflows/ci.yml" for _, _, p in got), (
        "载体不得恒为目标模块首条在册 workflow（ci.yml 非消费方监听者）"
    )

    # 全模块对平腿：16 模块逐一，守卫输出 == 三源独立重推。
    for target_mod in sorted(caps["module"]):
        expected = expected_carriers(target_mod)
        code, out = _impact(REPO_ROOT, target_mod)
        assert code == 0, out
        data = json.loads(out[out.index("{") :])
        got = {
            (consumer["module"], c["name"], c["path"])
            for consumer in data["consumers"]
            for c in consumer["capabilities"]
            if c["kind"] == "event"
        }
        assert got == expected, (
            f"{target_mod}: 载体推导 {sorted(got)} ≠ 真实监听文件 {sorted(expected)}"
        )


def test_impact_mqg_includes_event_consumer_mmerge():
    """断言点名面：M-QG 的输出须含登记事件消费方（M-MERGE，capability
    可回溯登记面）。载体口径随 r4 修复升级：path＝消费方 M-MERGE 在册
    workflow 中真监听 "Quality Gate" 的文件（auto-merge.yml，其 wr 名单
    字面含该名）——旧断言锁的是目标模块首 workflow 启发式（恰为本批
    r4 user-testing 裁定的失真面），此处按修后语义零削弱收口。"""
    code, out = _impact(REPO_ROOT, "M-QG")
    assert code == 0, out
    data = __import__("json").loads(out[out.index("{") :])
    assert data["target"] == "M-QG"
    consumers = {c["module"]: c for c in data["consumers"]}
    assert "M-MERGE" in consumers, f"M-QG 事件消费方缺席: {sorted(consumers)}"
    caps = consumers["M-MERGE"]["capabilities"]
    names = {c["name"] for c in caps if c["kind"] == "event"}
    assert names == {"Quality Gate"}, f"M-QG 工作流消费面缺失: {names}"
    assert all(c["path"] == ".github/workflows/auto-merge.yml" for c in caps), (
        "event capability 载体须是消费方真实监听文件（auto-merge.yml wr 名单含 'Quality Gate'）"
    )


def test_impact_event_faces_match_registry_cross_module():
    """events 面推导与登记对平（≥3 模块抽查的事件腿）：消费方模块的
    events_consumed 登记名单若含目标模块工作流 display name → 输出含该
    消费方（零硬编码模块对）。"""
    caps = tomllib.loads(CAPABILITIES_PATH.read_text(encoding="utf-8"))
    modules = caps["module"]

    def workflow_names_of(target_mod: str) -> set[str]:
        names: set[str] = set()
        mrows = tomllib.loads((REPO_ROOT / "docs/specs/modules.toml").read_text("utf-8"))
        owner_paths = [
            p for row in mrows["module"] if row["id"] == target_mod for p in row["paths"]
        ]
        for path in WORKFLOW_DIR.glob("*.yml"):
            rel = path.relative_to(REPO_ROOT).as_posix()
            if not any((p.endswith("/") and rel.startswith(p)) or p == rel for p in owner_paths):
                continue
            import re

            m = re.search(r"^name:\s*(.+)$", path.read_text(encoding="utf-8"), re.M)
            if m:
                names.add(m.group(1).strip().strip("'\""))
        return names

    checked = 0
    for target_mod in ("M-QG", "M-DAR", "M-CAP"):
        target_names = workflow_names_of(target_mod)
        expected: dict[str, set[str]] = {}
        for mid, cap in modules.items():
            if mid == target_mod:
                continue
            ev = cap.get("events_consumed") or {}
            hit = {p for p in (ev.get("producers") or []) if p in target_names}
            if hit:
                expected[mid] = hit
        code, out = _impact(REPO_ROOT, target_mod)
        assert code == 0, out
        data = __import__("json").loads(out[out.index("{") :])
        event_consumers_got = {
            c["module"]
            for c in data["consumers"]
            if any(k["kind"] == "event" for k in c["capabilities"])
        }
        assert event_consumers_got == set(expected), (
            f"{target_mod}: events 面推导 {sorted(event_consumers_got)} ≠ 登记 {sorted(expected)}"
        )
        checked += 1
    assert checked == 3


def test_impact_state_read_faces_list_cross_module_readers():
    """state_reads 面：读他模块状态树的消费方进输出（.evolution/ 归 M-EVO）。"""
    code, out = _impact(REPO_ROOT, "M-EVO")
    assert code == 0, out
    data = __import__("json").loads(out[out.index("{") :])
    consumers = {c["module"]: c for c in data["consumers"]}
    assert "M-CAP" in consumers, "M-CAP（读 .evolution/config.yml）缺席 M-EVO 消费面"
    assert any(
        k["kind"] == "state-read" and k["path"] == ".evolution/config.yml"
        for k in consumers["M-CAP"]["capabilities"]
    )
    assert "M-RPACK" in consumers, "M-RPACK（读 .evolution/mirrors.toml）缺席"
    assert any(
        k["kind"] == "state-read" and k["path"] == ".evolution/mirrors.toml"
        for k in consumers["M-RPACK"]["capabilities"]
    )


def test_impact_artifact_faces_list_download_consumers():
    """artifacts 面：下载方进生产方输出（findings 链 M-PUB 消费 M-DAR 制品）。"""
    code, out = _impact(REPO_ROOT, "M-DAR")
    assert code == 0, out
    data = __import__("json").loads(out[out.index("{") :])
    consumers = {c["module"]: c for c in data["consumers"]}
    assert "M-PUB" in consumers, "M-PUB（findings 下载方）缺席 M-DAR 消费面"
    assert any(k["kind"] == "artifact" for k in consumers["M-PUB"]["capabilities"])


def test_impact_api_faces_regression_unchanged():
    """api/entry 面既有语义零削弱：M-CAP 输出仍含 M-EVO api 腿（B1 判例回归）。"""
    code, out = _impact(REPO_ROOT, "M-CAP")
    assert code == 0, out
    data = __import__("json").loads(out[out.index("{") :])
    consumers = {c["module"]: c for c in data["consumers"]}
    assert "M-EVO" in consumers
    assert any(k["kind"] == "api" for k in consumers["M-EVO"]["capabilities"])


# ---------------------------------------------------------------------------
# ④ 符号捕获加固（反斜杠续行 / 内联首符号括号两假绿形态收口）
# ---------------------------------------------------------------------------


def test_py_import_names_backslash_continuation_captures_symbols(guard):
    """反斜杠续行 from-import：符号子句逐符号捕获（不再退化模块级假绿）。"""
    text = (
        "from infra_core.engine.inflight_cap import \\\n"
        "    resolve_max_inflight_prs, authorize_slot_release_trigger\n"
    )
    assert guard.py_import_names(text) == [
        (
            "infra_core.engine.inflight_cap",
            ("resolve_max_inflight_prs", "authorize_slot_release_trigger"),
            False,
        )
    ]


def test_py_import_names_inline_first_symbol_paren_captures_symbols(guard):
    """首符号内联括号形态（``import (a,`` 续行）：逐符号捕获。"""
    text = (
        "from infra_core.engine.inflight_cap import (resolve_max_inflight_prs,\n"
        "    authorize_slot_release_trigger)\n"
    )
    assert guard.py_import_names(text) == [
        (
            "infra_core.engine.inflight_cap",
            ("resolve_max_inflight_prs", "authorize_slot_release_trigger"),
            False,
        )
    ]


def test_fallback_import_names_rejects_symbol_clause_from_line(guard):
    """fallback 拒宽化：不可解析 from 行含符号子句标记（尾逗号/反斜杠/括号）
    时不再产裸名模块级授权。"""
    for line in (
        "from pkg.mod import sym_a,",
        "from pkg.mod import sym_a \\",
        "from pkg.mod import (sym_a,",
    ):
        assert guard._fallback_import_names(line) == [], f"fallback 应拒: {line!r}"
    # 非 from 行的裸名通道不受影响（老口径语义保留）
    assert guard._fallback_import_names("import pkg.mod") == ["pkg.mod"]


def test_probe_tree_backslash_form_unregistered_symbol_red():
    """探针树红判例：反斜杠续行 import 未登记符号 → 红（点名单个符号）。"""
    with tree_probe_lock():
        import shutil
        import tempfile

        tmp_root = Path(tempfile.mkdtemp(prefix="scrutiny-sym-"))
        target = tmp_root / "tree"
        target.mkdir()
        try:
            manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
            for raw_path in manifest.split(b"\0"):
                if not raw_path:
                    continue
                rel = raw_path.decode("utf-8", "surrogateescape")
                dst = target / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(REPO_ROOT / rel, dst)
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
            villain = target / "scripts" / "check_boundary.py"
            original = villain.read_text(encoding="utf-8")
            villain.write_text(
                original + "from infra_core.engine.extract_anchor import \\\n"
                "    _probe_backslash_symbol\n",
                encoding="utf-8",
            )
            code, out = _run_guard(target, "--full-repo")
            assert code == 1, f"反斜杠续行未登记符号应红（exit 1）:\n{out}"
            assert RULE_DIRECT_IMPORT in out
            assert "_probe_backslash_symbol" in out, f"红输出须点名未登记符号:\n{out}"
            villain.write_text(original, encoding="utf-8")
            code, out = _run_guard(target, "--full-repo")
            assert code == 0, out
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)


def test_real_tree_fullrepo_green_after_hardening(guard, rules):
    """真树基线（加固后零回归）：full-repo exit 0 violations=0 unresolved=0。"""
    with tree_probe_lock():
        report = guard.evaluate_full_repo(rules, REPO_ROOT)
    assert report.violations == [], [v.rule for v in report.violations[:5]]
    assert report.unresolved == 0


def test_probe_tree_inline_payload_unregistered_symbol_red():
    """探针树红判例（step5-M3 · VAL-M3-001）：workflow 内联 python -c 载荷
    import 未登记符号 → 红（新判词 unregistered-inline-payload-symbol）；
    同载荷改走登记符号（同真源 inflight_cap 公开面）→ 绿对照。"""
    with tree_probe_lock():
        import shutil
        import tempfile

        tmp_root = Path(tempfile.mkdtemp(prefix="scrutiny-payload-"))
        target = tmp_root / "tree"
        target.mkdir()
        try:
            manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
            for raw_path in manifest.split(b"\0"):
                if not raw_path:
                    continue
                rel = raw_path.decode("utf-8", "surrogateescape")
                dst = target / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(REPO_ROOT / rel, dst)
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
            villain = target / ".github" / "workflows" / "ci.yml"
            original = villain.read_text(encoding="utf-8")
            payload = (
                "\nwall-probe-inline-payload:\n"
                "  runs-on: ubuntu-latest\n"
                "  steps:\n"
                "    - run: |\n"
                "        RES=$(python3 -c '\n"
                "        from infra_core.engine.inflight_cap import _probe_payload_symbol\n"
                "        ')\n"
            )
            villain.write_text(original + payload, encoding="utf-8")
            code, out = _run_guard(target, "--full-repo")
            assert code == 1, f"内联载荷未登记符号应红（exit 1）:\n{out}"
            assert "unregistered-inline-payload-symbol" in out
            assert "_probe_payload_symbol" in out, f"红输出须点名未登记符号:\n{out}"
            # 绿对照：同载荷改走符号级登记面在册符号 → 恢复全绿（判词方向正确）。
            villain.write_text(
                original + payload.replace("_probe_payload_symbol", "extract_infra_ids"),
                encoding="utf-8",
            )
            code, out = _run_guard(target, "--full-repo")
            assert code == 0, out
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)


# ---------------------------------------------------------------------------
# 引号体 -c 载荷探针（step5-M3 · VAL-M3-002）：真树注入红/绿/恢复三段
# ---------------------------------------------------------------------------

RULE_QUOTED_PAYLOAD = "unregistered-quoted-payload-import"


def _quoted_probe_tree():
    """真树 tracked 清单探针树（与 scrutiny-sym 探针同构，持树互斥锁）。"""
    import shutil
    import tempfile

    tmp_root = Path(tempfile.mkdtemp(prefix="quoted-probe-"))
    target = tmp_root / "tree"
    target.mkdir()
    manifest = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT, timeout=60)
    for raw_path in manifest.split(b"\0"):
        if not raw_path:
            continue
        rel = raw_path.decode("utf-8", "surrogateescape")
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, dst)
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
    return tmp_root, target


def _quoted_probe_cleanup(tmp_root):
    import shutil

    shutil.rmtree(tmp_root, ignore_errors=True)


def test_probe_tree_quoted_payload_unregistered_symbol_red():
    """真树注入红判例：ci.yml 追加未登记符号引号体载荷 → 守卫 exit 1 且判词点名。"""
    with tree_probe_lock():
        tmp_root, target = _quoted_probe_tree()
        try:
            villain = target / ".github" / "workflows" / "ci.yml"
            original = villain.read_text(encoding="utf-8")
            villain.write_text(
                original + "\nwall-probe-step:\n  runs-on: ubuntu-latest\n  steps:\n    - run: |\n"
                "        R=$(python3 -c '\n"
                "        import json\n"
                "        from infra_core.engine.inflight_cap import no_such_quoted_probe_symbol\n"
                "        ')\n",
                encoding="utf-8",
            )
            code, out = _run_guard(target, "--full-repo")
            assert code == 1, f"引号体未登记符号载荷应红（exit 1）:\n{out}"
            assert RULE_QUOTED_PAYLOAD in out, f"红输出须带引号体判词:\n{out}"
            assert "no_such_quoted_probe_symbol" in out
            assert "M-CAP" in out, f"红输出须点名目标模块归属:\n{out}"
            villain.write_text(original, encoding="utf-8")
            code, out = _run_guard(target, "--full-repo")
            assert code == 0, out
        finally:
            _quoted_probe_cleanup(tmp_root)


def test_probe_tree_quoted_payload_registered_symbol_and_restore_green():
    """真树注入绿判例：登记符号（extract_infra_ids）载荷 exit 0；树还原后基线绿。"""
    with tree_probe_lock():
        tmp_root, target = _quoted_probe_tree()
        try:
            villain = target / ".github" / "workflows" / "ci.yml"
            original = villain.read_text(encoding="utf-8")
            villain.write_text(
                original + "\nwall-probe-step3:\n  runs-on: ubuntu-latest\n  steps:\n    - run: |\n"
                "        R=$(python3 -c '\n"
                "        from infra_core.engine.inflight_cap import extract_infra_ids\n"
                "        ')\n",
                encoding="utf-8",
            )
            code, out = _run_guard(target, "--full-repo")
            assert code == 0, f"登记符号引号体载荷应绿（exit 0）:\n{out[-400:]}"
            villain.write_text(original, encoding="utf-8")
            code, out = _run_guard(target, "--full-repo")
            assert code == 0, out
        finally:
            _quoted_probe_cleanup(tmp_root)


def test_real_tree_quoted_payload_rule_present_and_zero_hits(guard, rules):
    """真树对平：判词常量在册＋真树全仓引号体判词零违规（41 处现状零误伤）。"""
    assert guard.RULE_QUOTED_PAYLOAD == "unregistered-quoted-payload-import"
    with tree_probe_lock():
        report = guard.evaluate_full_repo(rules, REPO_ROOT)
    assert [v for v in report.violations if v.rule == RULE_QUOTED_PAYLOAD] == []


def test_real_tree_inline_payload_imports_all_registered(guard, rules):
    """真树正向锁：droid-task 全部内联 -c 载荷符号子句逐个落在符号级登记面。"""
    text = (REPO_ROOT / ".github" / "workflows" / "droid-task.yml").read_text(encoding="utf-8")
    owner = rules.resolve(".github/workflows/droid-task.yml")
    assert owner.id == "M-CAP"
    captured = [(m, s) for m, s, star in guard.inline_payload_imports(text) if s and not star]
    inflight_syms = set().union(
        *(set(s) for m, s in captured if m == "infra_core.engine.inflight_cap")
    )
    assert inflight_syms == {
        "is_evolution_card_title",
        "unreserve_release_pending",
        "authorize_slot_release_trigger",
        "extract_infra_ids",
    }
    path = "src/infra_core/engine/inflight_cap.py"
    for module, syms in captured:
        target_owner = rules.resolve(path)
        assert target_owner.id == "M-CAP"
        assert set(syms) <= set(rules.api_symbols_for(target_owner.id, path)), (
            module,
            syms,
        )
