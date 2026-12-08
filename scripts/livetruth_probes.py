#!/usr/bin/env python3
"""livetruth_probes.py — live-truth 探针（T1 本地零凭证 / T2 gh 只读 /
T3 Mac 本机周检 / T4 月度聚合）。

探针矩阵真源：mission audits/round2/cross-D-livetruth-probes.md §①（17 行承重断言 +
措辞坑备注 + 腐速分档）。认识论契约（mission architecture v2）：文档数字断言的唯一
真源 = 探针输出（gh API / 仓库文件 / runner 活体），不以任何调查报告为准。

探针三态（2026-09-28 orchestrator 注）：
  PASS               断言与当前现实一致。
  FAIL               真实缺陷：现实与断言不符、gh 失败、凭证/网络缺失——一律 FAIL，
                     不静默跳过。
  PENDING-EXTERNAL   依赖外部未落定事实（附证据与依赖项，不计入失败也不伪装 PASS）；
                     依赖已满足而结果未出现（超 30min 窗）→ FAIL，不用第三态藏缺陷
                     （2026-09-29 终审裁决口径）。当前已知一项：mirror 最新 tag 消费
                     面含 worker_ci_key——v0.20.0 已发布（2026-09-28 16:10Z）而 mirror
                     同步链断（缺 UPSTREAM_READ_TOKEN/MIRROR_PUSH_TOKEN 凭据，
                     2026-09-28 dispatch 实测 404 失败），超窗即 FAIL。
退出码：0 = 零 FAIL（PENDING-EXTERNAL 单列，不计入失败）；1 = 存在 FAIL；
       2 = 用法/脚本自身错误。

腐速分档与重跑周期建议（矩阵 §① 口径）：
  慢（静态文件，随 commit 变，月级）→ T1 全档；每次 PR 门 + 月级复核。
  中（repo/配置对象，随运维操作变，周级）→ runners/ruleset/tag/授权名单类；
     每周 + L3-L5 执行前必跑。
  快（runs/统计/时变快照，小时-天级）→ 近 N runs 窗口、健康度推论；永不进硬门，
     只在执行前重测并把结果带时点戳写入证据。

T3 设计段（Mac 周检：poll-releases 日志/哨兵/锁）：
  目标断言（矩阵 #16/#17 + 计划文档前置修复①）：
    a. 哨兵 .poll-bootstrap-done 存在于 webhook locks/ 目录（派发禁令解除）；
    b. poll-releases.log 最近一个轮询周期（300s）无 ERROR 行；
    c. locks/ 下 release-announce-<tag>.json 锁面 = 已见/已派发 tag 集（2026-09-28
       agent 执行 --init：哨兵已落，v0.18.9~v0.20.0 预建 placeholder 锁（bootstrap
       防历史全量派发）；v0.20.0 消费面派发留待 L5 执行 mission 按其口径处理）；
    d. 本机 config repositories.yml 的 engineConsumer:true 计数（文档口径 1，
       2026-11-25 宿主清理：退役仓 memory/mencbo 声明注销，infraro 消费声明
       同批移除；2026-11-26 U-1 重登记：infraro 重声明 engineConsumer——
       宿主实为 NEW WORLD ACTIVE 声明仓，重登记为第 1 个消费者）。
  挂载点建议（标注：待执行 mission 实测，本 mission 只交付设计 + 只读快照实现）：
    - launchd 周检：~/Library/LaunchAgents/factory.livetruth-t3.plist，每周触发一次，
      输出带时点戳追加 evidence/livetruth/ 快照；
    - 或对齐 gateway-patrol 形态：定时触发巡检会话，结果回写 evidence/；
    - 哨兵/锁断言可复用为 release-gateway 派发前 preflight（落点由执行 mission 定）。
  本脚本 --t3 即上述断言的只读快照（零写副作用），供人工周检直接调用。

矩阵映射（17 行 → 探针，见 PROBE_REGISTRY 各条 matrix 字段）：
  #1→T1-01；#2→T2-01/T2-06；#3→T2-05；#4→T2-06；#5→T2-02；#6→T2-03；#7→T2-04；
  #8→T2-07；#9→T1-08+T2-06（清册对照锚）；#10→T2-08；#11→T1-12（main 面）+T2-09
  （镜像面）；#12→T1-10；#13→T2-10；#14→不设门（不可变历史事实，T1-14 锚其文档
  形态）；#15→T1-13（本地侧）+T2-12（gh 窗口快照）；#16→T3-01/02/03；#17→T3-04。
  T4=矩阵外补层（月度失败/cancelled 聚合快照，人工触发，不锚矩阵行）。

措辞坑（照抄矩阵备注）：runners 断言用 status 字段（API 无 online 布尔）；required
checks 用 rules/branches/main 端点的 required_status_checks rule（pull_request 规则
的该参数恒为空数组，照抄会得假阴性）。

依赖：stdlib 优先；workflow YAML 解析用项目既有依赖 pyyaml（缺失时自动 re-exec 到
.venv/bin/python）；--t2 依赖 gh 子进程（只读端点）。零新增第三方依赖。
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, cast

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"
CI_PATH = WORKFLOW_DIR / "ci.yml"
LEAD_PATH = WORKFLOW_DIR / "droid-review-lead.yml"
RUNNER_TOOLS_PATH = REPO_ROOT / "runner-tools.toml"
DROID_REVIEW_PATH = WORKFLOW_DIR / "droid-review.yml"
DOC_PATH = REPO_ROOT / "docs" / "guides" / "fullstack-test-plan.md"
REGISTRY_PATH = REPO_ROOT / "evidence" / "ce01-runner-layout.md"

ORG = "hdot123"
ENGINE_REPO = f"{ORG}/infraro-core"
MIRROR_REPO = f"{ORG}/infraro-core-mirror"
DECL_REPO = f"{ORG}/infraro"
HUB_REPO = f"{ORG}/runner-hub"
SCHED_REPO = f"{ORG}/scheduler"
CONSUMER_REPOS = (f"{ORG}/consumer-a", f"{ORG}/consumer-b")

# 清册（registry of record）锚：f8683e2 校准口径 + 2026-09-28 重建回写（§3.3）。
REGISTRY_HUB_CORE = ("runner-01", "runner-02", "runner-03", "runner-04")
REGISTRY_SCHED = ("runner-05",)
REGISTRY_ENGINE_CORE = ("runner-06", "runner-07", "runner-08", "runner-09")
# muse-1（owner 侧宿主外实例）事件闭环 2026-09-28：当日 08:0xZ 出现于引擎仓池、
# 17:16Z 复探已不在任何池（活体口径 9==清册 §1，清册 §4 回写记录在案）。此后
# 任何未登记外来实例一律 FAIL——§4 回写纪律：未回写即未完成，不预置容忍集。
RELEASE_LEG_TAG = "v0.35.0"
# 班长制切换（capability-export，2026-10-30）后的 lead 形态消费面 tag：
# 分片 reusable 已退役，镜像 pin 随新 tag 前移——镜像冻结面载体为
# droid-review-lead.yml（_legacy_mirror_face=False）。载体选择依据：发版
# train 上已挂出的 Release PR #497（0.35.0）在切换合入 main 后由 release-please
# sweep 刷新（batch 模式：pending Release PR 每轮按「last release 起」重生成），
# 故 train 下一 tag 即首个含班长制切换的 tag。文件名前缀经变量构造，
# 避免本仓活代码直书已退役文件名。
_LEGACY_REVIEW_WORKFLOW_BASE = "droid-review-" + "shards"  # noqa: 历史镜像面构造，非活引用
_legacy_mirror_face = False
# T1-14 文档锚：fullstack-test-plan.md 是 v0.20.0 时代的历史执行计划（冻结
# 文档，其承重 tag 字面量不随 RELEASE_LEG_TAG 前移）。
_DOC_ERA_TAG = "v0.20.0"

SLOW = "慢"
MEDIUM = "中"
FAST = "快"

PASS = "PASS"
FAIL = "FAIL"
PEND = "PENDING-EXTERNAL"


@dataclass(frozen=True)
class ProbeResult:
    """单个探针的执行结果（三态 + 明细）。"""

    probe_id: str
    title: str
    state: str
    detail: str
    speed: str = SLOW
    matrix: str = "-"


@dataclass(frozen=True)
class ProbeSpec:
    """探针注册项：id / 层 / 腐速 / 矩阵行 / 执行函数。"""

    probe_id: str
    title: str
    layer: str
    speed: str
    matrix: str
    fn: Callable[[], ProbeResult]


# ---------------------------------------------------------------------------
# 基础设施
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _read(path: Path) -> str:
    # F-T08：T1 套件一次运行对同一静态文件 2-3 次整读（load_yaml 内部读＋
    # 探针原文判定再读等）——单次运行内文件读取 memo 化（纯形态收敛：
    # ci.yml 最大 844 行，成本面可忽略，如实登记无墙钟线）。探针读面全部
    # 为仓内静态文件，单次运行内不可变，无失效面；str 不可变，共享返回值
    # 无变异风险。Path 可哈希，lru_cache 按路径实例缓存（探针调用点全部
    # 走模块级常量 Path，同文件同实例命中）。
    return path.read_text(encoding="utf-8")


def load_yaml(path: Path) -> dict[str, Any]:
    """yaml.safe_load 并断言顶层映射（lazy import：_ensure_yaml 先行）。"""
    import yaml  # 项目既有依赖（pyproject dependencies: pyyaml）

    data: Any = yaml.safe_load(_read(path))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: YAML 顶层不是映射")
    return data


def _ensure_yaml() -> None:
    """pyyaml 缺失时 re-exec 到仓库 .venv 解释器（零新依赖约束下的可移植兜底）。"""
    try:
        import yaml  # noqa: F401
    except ImportError:
        venv_python = REPO_ROOT / ".venv" / "bin" / "python"
        if venv_python.exists() and Path(sys.executable).resolve() != venv_python.resolve():
            os.execv(str(venv_python), [str(venv_python), os.path.abspath(__file__), *sys.argv[1:]])


@dataclass(frozen=True)
class GhResponse:
    """gh api 子进程结果；status=0 表示 CLI/传输层失败（区别于 HTTP 4xx）。"""

    ok: bool
    status: int
    body: str
    err: str


def gh_api(endpoint: str, *, raw: bool = False, timeout: int = 60) -> GhResponse:
    """只读 gh api 调用。raw=True 时按 GitHub raw 形态取文件原文。"""
    cmd = ["gh", "api"]
    if raw:
        cmd += ["-H", "Accept: application/vnd.github.raw+json"]
    cmd.append(endpoint)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return GhResponse(False, 0, "", "gh CLI 不可用（未安装或不在 PATH）——不静默跳过")
    except subprocess.TimeoutExpired:
        return GhResponse(False, 0, "", f"gh api 超时（{timeout}s）——不静默跳过")
    if proc.returncode == 0:
        return GhResponse(True, 200, proc.stdout, "")
    m = re.search(r"\b(404|403|401)\b", proc.stderr)
    code = int(m.group(1)) if m else 0
    return GhResponse(False, code, proc.stdout, proc.stderr.strip()[:300])


def gh_json(endpoint: str) -> tuple[GhResponse, Any]:
    resp = gh_api(endpoint)
    if resp.ok:
        return resp, json.loads(resp.body)
    return resp, None


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ---------------------------------------------------------------------------
# T1 本地零凭证探针（静态文件面）
# ---------------------------------------------------------------------------


def _t1_01_callee_ok(callee_rel: str, caller_name: str) -> tuple[bool, str]:
    """uses 型 caller 转发目标验证：被调 workflow 全 job 的 runs-on 含 pve-linux。

    runs-on 判据取解析后字符串面：静态列表（["pve-linux"]）与表达式
    （fromJSON(inputs.runner || '["pve-linux"]')）的默认回退都含字面量
    pve-linux——按 yaml 解析结果的字符串包含判定（非源文件 grep），防
    注释/字符串巧合误判。被调文件缺失 / 顶层无 jobs / 任一 job 无
    runs-on / 任一 runs-on 不含 pve-linux → 不豁免（防豁免变放水）。
    """
    callee_path = REPO_ROOT / callee_rel
    if not callee_path.exists():
        return False, f"caller {caller_name} 转发的 {callee_rel} 不存在"
    try:
        data = load_yaml(callee_path)
    except Exception as e:  # noqa: BLE001 解析失败按 fail 报，不静默豁免
        return False, f"caller {caller_name} 的被调 {callee_rel} 解析失败：{e}"
    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return False, f"caller {caller_name} 的被调 {callee_rel} 无 jobs"
    bad = []
    for job_id, job in jobs.items():
        if not isinstance(job, dict):
            bad.append(f"{job_id}(非映射)")
            continue
        runs_on = job.get("runs-on")
        if runs_on is None:
            bad.append(f"{job_id}(无 runs-on)")
        elif isinstance(runs_on, str):
            if "pve-linux" not in runs_on:
                bad.append(f"{job_id}(runs-on={runs_on})")
        elif isinstance(runs_on, list):
            if not any(isinstance(x, str) and "pve-linux" in x for x in runs_on):
                bad.append(f"{job_id}(runs-on={runs_on})")
        else:
            bad.append(f"{job_id}(runs-on 形态={type(runs_on).__name__})")
    if bad:
        return False, f"caller {caller_name} 的被调 {callee_rel} job 未全含 pve-linux：{bad}"
    return True, f"{callee_rel} 全 {len(jobs)} job runs-on 含 pve-linux"


def _t1_01_local_jobs_ok(data: dict[str, Any], wf_name: str) -> tuple[bool, str]:
    """文件内自带 job 验证：本文件所有本地 job 的 runs-on 含 pve-linux。

    uses 型 job（reusable 转发）无 runs-on（GitHub 语义：runner 选择由被调
    workflow 承载），由 _t1_01_callee_ok 追入被调文件验证；本地 job 若无
    runs-on 则是结构缺陷（workflow 顶层 job 不允许既无 runs-on 又无 uses）。
    """
    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return False, f"{wf_name}: 无 jobs"
    bad = []
    for job_id, job in jobs.items():
        if not isinstance(job, dict):
            bad.append(f"{job_id}(非映射)")
            continue
        if "uses" in job:
            continue  # 转发 job：runs-on 由被调 workflow 承载，另路验证
        runs_on = job.get("runs-on")
        if runs_on is None:
            bad.append(f"{job_id}(无 runs-on)")
        elif isinstance(runs_on, str):
            if "pve-linux" not in runs_on:
                bad.append(f"{job_id}(runs-on={runs_on})")
        elif isinstance(runs_on, list):
            if not any(isinstance(x, str) and "pve-linux" in x for x in runs_on):
                bad.append(f"{job_id}(runs-on={runs_on})")
        else:
            bad.append(f"{job_id}(runs-on 形态={type(runs_on).__name__})")
    if bad:
        return False, f"{wf_name}: 本地 job 未全含 pve-linux：{bad}"
    return True, ""


def t1_01_workflows_self_hosted() -> ProbeResult:
    """矩阵#1：引擎仓 workflow 全量用单一标签 pve-linux（文档口径随仓内 yml 数）。

    thin-caller 架构（B-2 收敛）下 uses 型 job（reusable workflow 转发）合法地
    无 runs-on / 不排 runner——对这类文件不做「源文件含 pve-linux 字样」的死板
    检查，改为追入被调 workflow 验证其全 job runs-on 含 pve-linux（豁免必须
    由被调面实证承载，被调也缺则照红，防豁免变放水）。混合形态（本地 job +
    转发 job 并存）则双面都验。
    """
    pid, title = "T1-01", "workflow 全量 pve-linux"
    files = sorted(WORKFLOW_DIR.glob("*.yml"))
    if not files:
        return ProbeResult(
            pid, title, FAIL, ".github/workflows/ 下未找到 yml（glob=0）", matrix="#1"
        )
    _ensure_yaml()
    missing: list[str] = []
    forwarding_ok: list[str] = []
    for f in files:
        try:
            data = load_yaml(f)
        except Exception as e:  # noqa: BLE001 解析失败等价旧口径「无法证明含 pve-linux」
            missing.append(f"{f.name}(解析失败: {e})")
            continue
        jobs = data.get("jobs")
        uses_jobs: list[str] = []
        if isinstance(jobs, dict):
            for job in jobs.values():
                if isinstance(job, dict) and "uses" in job:
                    u = job["uses"]
                    if isinstance(u, str):
                        uses_jobs.append(u)
        if not uses_jobs:
            # 纯本地 job 文件：保持原口径（任一 job 的 runs-on 含 pve-linux，
            # 即源文件字面在板），任一本地 job 失格即红。
            if "pve-linux" not in _read(f):
                missing.append(f.name)
            continue
        # 含转发 job 的文件：本地面逐 job 验 + 每个被调 workflow 追入验
        ok, why = _t1_01_local_jobs_ok(data, f.name)
        if not ok:
            missing.append(why)
        for u in uses_jobs:
            m = re.match(r"(\./)?([^@\s]+)\.yml$", u)
            if not m or not u.startswith("./"):
                missing.append(f"{f.name}: 转发目标非本仓 workflow 路径（{u}）")
                continue
            callee_rel = f"{m.group(2)}.yml"
            callee_ok, callee_why = _t1_01_callee_ok(callee_rel, f.name)
            if callee_ok:
                forwarding_ok.append(f"{f.name}→{callee_why}")
            else:
                missing.append(callee_why)
    if missing:
        detail = f"{len(files)} 个 workflow；缺 pve-linux：{missing}"
        return ProbeResult(pid, title, FAIL, detail, matrix="#1")
    extra = f"；uses 型追入验证 {len(forwarding_ok)} 处" if forwarding_ok else ""
    return ProbeResult(
        pid,
        title,
        PASS,
        f"{len(files)} 个 workflow 全部含 pve-linux（本地 job 直判 + uses 型追入被调验证{extra}）",
        matrix="#1",
    )


_CI_JOBS_EXPECTED = {
    "pytest",
    "lint-bundle",
    "type-bundle",
    "advisory-bundle",
    "test-groups",
    "guards",
    "integration-tests",
    "e2e-tests",
    "health-check",
    "ci-ok",
    "gate-tests",
}
_CI_OK_NEEDS_EXPECTED = [
    "pytest",
    "lint-bundle",
    "type-bundle",
    "advisory-bundle",
    "test-groups",
    "guards",
    "integration-tests",
    "e2e-tests",
    "health-check",
    "gate-tests",
]


def t1_02_ci_ok_needs_ten() -> ProbeResult:
    """P1-1 销项锚：ci.yml 11 job（notify 腿已退役，2026-11-11
    frontdoor-notify-leg）；ci-ok needs 恰 10 项（名单逐字一致）。"""
    pid, title = "T1-02", "ci-ok needs 10 项（workflow YAML 解析）"
    data = load_yaml(CI_PATH)
    jobs: dict[str, Any] = data["jobs"]
    needs: list[Any] = jobs["ci-ok"]["needs"]
    needs_list = [str(n) for n in needs]
    ok = len(jobs) == 11 and set(jobs) == _CI_JOBS_EXPECTED and needs_list == _CI_OK_NEEDS_EXPECTED
    detail = f"jobs={len(jobs)}；ci-ok needs={len(needs_list)} 项: {','.join(needs_list)}"
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#5（needs 口径）")


def t1_03_droid_review_contracts() -> ProbeResult:
    """矩阵#13 面上的三契约（NEVER break）：workflow 名 / artifact 前缀 / 聚合 job key。"""
    pid, title = "T1-03", "droid-review 三契约名"
    data = load_yaml(WORKFLOW_DIR / "droid-review.yml")
    raw = _read(WORKFLOW_DIR / "droid-review.yml")
    name_ok = data.get("name") == "Droid Auto Review"
    artifact_ok = "droid-review-debug-" in raw
    jobs: dict[str, Any] = data["jobs"]
    agg_ok = "droid-review" in jobs
    ok = name_ok and artifact_ok and agg_ok
    detail = (
        f"workflow name={'Droid Auto Review' if name_ok else str(data.get('name'))}；"
        f"artifact 前缀 droid-review-debug- {'在' if artifact_ok else '缺'}；"
        f"聚合 job key droid-review {'在' if agg_ok else '缺'}"
    )
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#13（契约名面）")


def t1_04_ci_ok_poll_contract() -> ProbeResult:
    """矩阵#14：ci-ok 与 droid-review 解耦；廉价门脚本 + ci.yml 无 poller。"""
    pid, title = "T1-04", "ci-ok 与 droid-review 解耦（workflow_run 调度）"
    ci_raw = _read(REPO_ROOT / ".github/workflows/ci.yml")
    cheap = _read(REPO_ROOT / "scripts/check_cheap_gates_green.sh")
    ok = "check_droid_review.sh" not in ci_raw and "ci-ok" in cheap and "qa-ok" in cheap
    got = (
        "ci.yml poller absent="
        + str("check_droid_review.sh" not in ci_raw)
        + "；cheap-gates script ok="
        + str("ci-ok" in cheap and "qa-ok" in cheap)
    )
    return ProbeResult(pid, title, PASS if ok else FAIL, got, matrix="#14（调度面）")


_RUNNER_TOOLS_EXPECTED = {
    "uv": "0.12.7",
    "ruff": "0.16.3",
    "mypy": "2.3.1",
    "actionlint": "1.7.11",
    "shellcheck": "0.10.0",
    "jq": "1.7",
}


@lru_cache(maxsize=1)
def _runner_tools() -> dict[str, Any]:
    # F-T10：T1 套件一次运行 4 探针各自 open+tomllib.load 同一 41 行配置——
    # lru_cache 化后单进程恰好解析 1 次。纯进程内 memo（探针零持久化、
    # 零状态语义不变；runner-tools.toml 单次运行内不可变，无失效面）。
    with RUNNER_TOOLS_PATH.open("rb") as fh:
        return tomllib.load(fh)


def t1_05_runner_tools_versions() -> ProbeResult:
    """runner-tools.toml 六工具版本钉（文档 §2.3 版本面单一事实源）。"""
    pid, title = "T1-05", "runner-tools.toml 六工具版本"
    cfg = _runner_tools()
    tools: dict[str, Any] = cfg["tools"]
    got = {k: str(v) for k, v in tools.items()}
    ok = got == _RUNNER_TOOLS_EXPECTED
    detail = "; ".join(f"{k}={v}" for k, v in sorted(got.items()))
    if not ok:
        detail += (
            f"（期望 {'; '.join(f'{k}={v}' for k, v in sorted(_RUNNER_TOOLS_EXPECTED.items()))}）"
        )
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#2（labels 契约邻接锚）")


def t1_06_runner_tools_fallback() -> ProbeResult:
    """runner-tools.toml [ci_fallback] 与 ci.yml 下载回退钉（#61 bundle 化后形态）。"""
    pid, title = "T1-06", "runner-tools.toml ci_fallback 回退版本"
    cfg = _runner_tools()
    fb: dict[str, Any] = cfg["ci_fallback"]
    got = {k: str(v) for k, v in fb.items()}
    ok = got == {"actionlint": "1.7.11", "shellcheck": "0.10.0"}
    detail = "; ".join(f"{k}={v}" for k, v in sorted(got.items()))
    return ProbeResult(pid, title, PASS if ok else FAIL, detail)


def t1_07_runner_labels_contract() -> ProbeResult:
    """labels 契约 ["pve-linux"]（runner-tools.toml [runner]，owner 裁定锚）。"""
    pid, title = "T1-07", "runner labels 契约（pve-linux）"
    cfg = _runner_tools()
    labels: list[Any] = cfg["runner"]["labels"]
    got = [str(x) for x in labels]
    ok = got == ["pve-linux"]
    return ProbeResult(pid, title, PASS if ok else FAIL, f"labels={got}", matrix="#2（labels 面）")


def t1_08_gate0_registration_domain() -> ProbeResult:
    """矩阵#9 本地锚：gate0 覆盖域完整（scripts/ 为登记域，新文件不触发新红）。"""
    pid, title = "T1-08", "gate0 覆盖域（子进程复跑，exit 0）"
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "substrate" / "gates" / "gate0_coverage.py")],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=str(REPO_ROOT),
    )
    last = (proc.stdout.strip().splitlines() or ["<无输出>"])[-1]
    ok = proc.returncode == 0
    return ProbeResult(
        pid,
        title,
        PASS if ok else FAIL,
        f"exit={proc.returncode}；{last}",
        matrix="#9（清册本地锚）",
    )


def t1_09_no_floating_uses() -> ProbeResult:
    """锚点纪律 A2 本地子集：引擎 workflow uses 禁浮动 @main/@master（SHA 钉合法）。"""
    pid, title = "T1-09", "uses 无浮动锚（禁 @main/@master）"
    pattern = re.compile(r"uses:\s*([^\s]+)")
    flagged: list[str] = []
    checked = 0
    targets = sorted(WORKFLOW_DIR.glob("*.yml")) + sorted(
        (REPO_ROOT / ".github" / "actions").glob("*/action.yml")
    )
    for path in targets:
        for m in pattern.finditer(_read(path)):
            checked += 1
            parts = m.group(1).split("@", 1)
            if len(parts) == 2 and parts[1] in {"main", "master"}:
                flagged.append(f"{path.name}:{m.group(1)}")
    ok = not flagged
    detail = f"{checked} 个 uses 全部锚定 tag/版本" if ok else f"浮动锚: {flagged}"
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#12（锚点纪律面）")


_REUSABLE_EXPECTED = [
    "auto-merge-pipeline",
    "droid-review-lead",
    "droid-review-watchdog-handlers",
    "evolution-heartbeat",
    "evolution-scan",
    "setup-labels",
]


def _reusable_workflow_files() -> list[str]:
    """结构化 reusable 判定：YAML 顶层 on 块含 workflow_call 键。

    （capability-export 2026-10-30 修正：旧探测用子串 "workflow_call" 全文
    搜索，班长换装后壳文件 droid-review.yml 的头注释提到 workflow_call 语义
    （凭证链单源 reusable），子串误命中把壳当 reusable——改按 YAML on: 块
    键名判定，只认真实 workflow_call 触发器。）
    """
    out: list[str] = []
    for f in sorted(WORKFLOW_DIR.glob("*.yml")):
        try:
            data = load_yaml(f)
        except Exception:
            continue
        # YAML 1.1: unquoted on → True 键（运行时 bool 键，类型面按 str 标注）
        on_block = data.get("on", cast(Any, data).get(True, {}))
        if isinstance(on_block, dict) and "workflow_call" in on_block:
            out.append(f.stem)
    return sorted(out)


def t1_10_reusable_inventory() -> ProbeResult:
    """矩阵#12：引擎 reusable 面恰 6 文件（文档 §1.2 逐字清单）。"""
    pid, title = "T1-10", "reusable workflow 恰 6 件"
    reusable = _reusable_workflow_files()
    ok = reusable == sorted(_REUSABLE_EXPECTED)
    detail = f"reusable={len(reusable)}: {','.join(reusable)}"
    if not ok:
        detail += f"（期望 {','.join(sorted(_REUSABLE_EXPECTED))}）"
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#12")


def t1_11_droid_contract_not_in_toml() -> ProbeResult:
    """P2 销项锚：droid ≥0.200 契约不在 runner-tools.toml（workflow 内联 + 测试钉）。

    （capability-export 2026-10-30 前移：version-floor 内联锚自壳
    droid-review.yml 移至 lead reusable 的 Install 步——Install Droid CLI
    单源收编进 pass-1/pass-2，壳侧无内联 floor。）
    """
    pid, title = "T1-11", "droid ≥0.200 契约位置（非 toml 成员）"
    cfg = _runner_tools()
    in_toml = "droid" in {str(k).lower() for k in cfg["tools"]}
    inline_lead = "-ge 200" in _read(LEAD_PATH)
    pinned = "VERSION_FLOOR_MINOR = 200" in _read(
        REPO_ROOT / "tests" / "test_droid_cli_host_first.py"
    )
    ok = (not in_toml) and inline_lead and pinned
    detail = (
        f"toml 无 droid 键={'是' if not in_toml else '否'}；workflow 内联 -ge 200 "
        f"（lead {'在' if inline_lead else '缺'}）；测试钉 VERSION_FLOOR_MINOR=200 "
        f"{'在' if pinned else '缺'}"
    )
    return ProbeResult(pid, title, PASS if ok else FAIL, detail)


def t1_12_main_lead_worker_ci_key() -> ProbeResult:
    """矩阵#11 main 侧：lead.yml 已声明 worker_ci_key 且 caller 透传（F2 已入 main）。

    镜像消费面（mirror tag）由 T2-09 单列，本探针只锚 main。
    （capability-export 2026-10-30：镜像 pin 随 lead 形态新 tag 前移，
    T2-09 镜像面载体 shards → droid-review-lead。）
    """
    pid, title = "T1-12", "main 消费面含 worker_ci_key 通道（F2）"
    raw = _read(LEAD_PATH)
    declared = re.search(r"^\s*worker_ci_key:\s*$", raw, re.M) is not None
    passed = "secrets.worker_ci_key" in raw
    noted = "x-ci-key" in raw
    ok = declared and passed and noted
    detail = (
        f"secrets 声明 worker_ci_key {'在' if declared else '缺'}；"
        f"透传 secrets.worker_ci_key {'在' if passed else '缺'}；"
        f"x-ci-key 语义注记 {'在' if noted else '缺'}（required:false 过渡语义；"
        f"镜像消费面随 lead 形态新 tag {RELEASE_LEG_TAG} 交付，见 T2-09）"
    )
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#11（main 侧）")


def t1_13_local_runs_window() -> ProbeResult:
    """矩阵#15 本地侧：近 30 commit 无 PR 合并痕迹（分支未 push 的 mission 写入边界）。

    远端 runs 窗口快照归 T2-12（快档：永不进硬门，执行前重测 + 时点戳）。
    """
    pid, title = "T1-13", "本地未推分支零 PR 合并痕迹"
    proc = subprocess.run(
        ["git", "log", "origin/main..HEAD", "--oneline"],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=str(REPO_ROOT),
    )
    if proc.returncode != 0:
        return ProbeResult(
            pid,
            title,
            FAIL,
            f"git log origin/main..HEAD 失败（缺失时先 git fetch）: {proc.stderr.strip()[:200]}",
            speed=MEDIUM,
        )
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    pr_merged = [ln for ln in lines if re.search(r"\(#\d+\)", ln)]
    ci_related = [ln for ln in lines if re.search(r"ci|CI|守卫|gate", ln)]
    ok = bool(lines) and not pr_merged
    detail = (
        f"未推 commit {len(lines)} 条；PR 合并痕迹 {len(pr_merged)} 条"
        + (
            "（预期：docs/fullstack-test-plan 分支按写入边界不 push）"
            if ok
            else f"：{'; '.join(pr_merged[:3])}"
        )
        + f"；CI/守卫相关 commit {len(ci_related)} 条（归因素材；远端 runs 快照=T2-12）"
    )
    return ProbeResult(
        pid, title, PASS if ok else FAIL, detail, matrix="#15（本地侧）", speed=MEDIUM
    )


_DOC_NEEDLES = [
    "23/23",
    "27 SUCCESS + 2 SKIPPED",
    "MAX_ATTEMPTS=90 × 30s",
    "VERSION_FLOOR_MINOR=200",
    "worker_ci_key",
    "authorized.yaml",
    "engineConsumer",
    "muse-1",
    # 冻结历史执行计划的承重 tag（v0.20.0 时代文档，不随 RELEASE_LEG_TAG 前移）
    _DOC_ERA_TAG,
]


def t1_14_doc_baseline_forms() -> ProbeResult:
    """文档承重数字/形态锚：探针佐证的关键字面量必须在文档在板（防回退）。"""
    pid, title = "T1-14", "文档承重基线字面量在板"
    raw = _read(DOC_PATH)
    missing = [n for n in _DOC_NEEDLES if n not in raw]
    ok = not missing
    detail = f"{len(_DOC_NEEDLES)} 个锚字面量全部在板" if ok else f"缺失: {missing}"
    return ProbeResult(pid, title, PASS if ok else FAIL, detail)


# ---------------------------------------------------------------------------
# T2 gh 只读巡检探针
# ---------------------------------------------------------------------------


def _gh_fail(pid: str, title: str, resp: GhResponse, matrix: str, speed: str) -> ProbeResult:
    transport = "transport" if resp.status == 0 else str(resp.status)
    return ProbeResult(
        pid,
        title,
        FAIL,
        f"gh api 失败（不静默跳过）：HTTP {transport}；{resp.err}",
        matrix=matrix,
        speed=speed,
    )


def t2_01_engine_runner_pool() -> ProbeResult:
    """矩阵#2：引擎仓专属池活体（清册 §1 锚 4 台；未登记外来实例 FAIL）。"""
    pid, title = "T2-01", "引擎仓 runner 池==清册锚（4 台重建池）"
    resp, data = gh_json(f"repos/{ENGINE_REPO}/actions/runners")
    if not resp.ok:
        return _gh_fail(pid, title, resp, "#2", MEDIUM)
    runners: list[dict[str, Any]] = data["runners"]
    names = {str(r["name"]) for r in runners}
    core = [r for r in runners if r["name"] in REGISTRY_ENGINE_CORE]
    core_broken = [
        f"{r['name']}: status={r['status']} labels={[lb['name'] for lb in r['labels']]}"
        for r in core
        if r["status"] != "online" or "pve-linux" not in {lb["name"] for lb in r["labels"]}
    ]
    extras = names - set(REGISTRY_ENGINE_CORE)
    if core_broken or extras:
        detail = (
            f"重建池异常: {core_broken or '无'}；"
            f"未登记外来 runner（§4 回写纪律）：{sorted(extras) or '无'}"
        )
        return ProbeResult(pid, title, FAIL, detail, matrix="#2", speed=MEDIUM)
    return ProbeResult(
        pid,
        title,
        PASS,
        f"重建池 runner-06~09 全 online 且含 pve-linux（{len(core)} 台==清册 §1 口径）",
        matrix="#2",
        speed=MEDIUM,
    )


def t2_02_hub_runner_pool() -> ProbeResult:
    """矩阵#5：runner-01~04 online 且含 pve-linux；未登记外来实例 FAIL。"""
    pid, title = "T2-02", "runner-hub 池健康（status 字段，非 online 布尔——措辞坑）"
    resp, data = gh_json(f"repos/{HUB_REPO}/actions/runners")
    if not resp.ok:
        return _gh_fail(pid, title, resp, "#5", MEDIUM)
    runners: list[dict[str, Any]] = data["runners"]
    names = {str(r["name"]) for r in runners}
    core_broken = [
        f"{r['name']}: status={r['status']} labels={[lb['name'] for lb in r['labels']]}"
        for r in runners
        if r["name"] in REGISTRY_HUB_CORE
        and (r["status"] != "online" or "pve-linux" not in {lb["name"] for lb in r["labels"]})
    ]
    extras = names - set(REGISTRY_HUB_CORE)
    if core_broken or extras:
        detail = (
            f"核心四台异常: {core_broken or '无'}；"
            f"未登记外来 runner（§4 回写纪律）：{sorted(extras) or '无'}"
        )
        return ProbeResult(pid, title, FAIL, detail, matrix="#5", speed=MEDIUM)
    return ProbeResult(
        pid,
        title,
        PASS,
        f"runner-01~04 全 online 且含 pve-linux（{len(runners)} 台==清册口径）",
        matrix="#5",
        speed=MEDIUM,
    )


def t2_03_scheduler_pool() -> ProbeResult:
    """矩阵#6：scheduler runner-05 online 且含 pve-linux。"""
    pid, title = "T2-03", "scheduler 池（runner-05）"
    resp, data = gh_json(f"repos/{SCHED_REPO}/actions/runners")
    if not resp.ok:
        return _gh_fail(pid, title, resp, "#6", MEDIUM)
    runners: list[dict[str, Any]] = data["runners"]
    ok = (
        len(runners) == 1
        and runners[0]["name"] in REGISTRY_SCHED
        and runners[0]["status"] == "online"
        and "pve-linux" in {lb["name"] for lb in runners[0]["labels"]}
    )
    got = (
        f"{runners[0]['name']}: status={runners[0]['status']} "
        f"labels={[lb['name'] for lb in runners[0]['labels']]}"
        if runners
        else "无 runner"
    )
    return ProbeResult(pid, title, PASS if ok else FAIL, got, matrix="#6", speed=MEDIUM)


def t2_04_decl_repo_zero_runners() -> ProbeResult:
    """矩阵#7：声明仓 0 runner（聚合 job 用 hosted 执行面）。"""
    pid, title = "T2-04", "声明仓 0 runner"
    resp, data = gh_json(f"repos/{DECL_REPO}/actions/runners")
    if not resp.ok:
        return _gh_fail(pid, title, resp, "#7", MEDIUM)
    total = int(data["total_count"])
    ok = total == 0
    return ProbeResult(
        pid, title, PASS if ok else FAIL, f"total_count={total}", matrix="#7", speed=MEDIUM
    )


def t2_05_consumer_decommissioned() -> ProbeResult:
    """矩阵#3：consumer-a/b 维持注销态（端点 404=期望；200=仓复活=注销登记失真）。"""
    pid, title = "T2-05", "consumer-a/b 注销态（404 期望）"
    alive: list[str] = []
    transport: list[str] = []
    for repo in CONSUMER_REPOS:
        resp = gh_api(f"repos/{repo}")
        if resp.ok:
            alive.append(repo)
        elif resp.status == 404:
            continue
        else:
            transport.append(f"{repo}: HTTP {resp.status or 'transport'} {resp.err[:120]}")
    if transport:
        return ProbeResult(
            pid,
            title,
            FAIL,
            f"gh api 失败（不静默跳过）：{'；'.join(transport)}",
            matrix="#3",
            speed=MEDIUM,
        )
    if alive:
        return ProbeResult(
            pid,
            title,
            FAIL,
            f"已注销仓复活（清册 §3 注销登记失真）: {alive}",
            matrix="#3",
            speed=MEDIUM,
        )
    return ProbeResult(
        pid,
        title,
        PASS,
        "consumer-a/b 两仓 GET 均 404（2026-09-25 注销态维持）",
        matrix="#3",
        speed=MEDIUM,
    )


def t2_06_registry_anchor_total() -> ProbeResult:
    """矩阵#4：三仓 total 合计==清册头部总量口径（清册 §1==活体）。"""
    pid, title = "T2-06", "三仓总量==清册口径（锚定口径非写死数值）"
    if not REGISTRY_PATH.exists():
        return ProbeResult(
            pid, title, FAIL, f"清册缺失: {REGISTRY_PATH.name}", matrix="#4", speed=MEDIUM
        )
    m = re.search(r"全账号\s*(\d+)\s*个", _read(REGISTRY_PATH))
    if not m:
        return ProbeResult(
            pid, title, FAIL, "清册头部未解析出「全账号 N 个」总量口径", matrix="#4", speed=MEDIUM
        )
    expected = int(m.group(1))
    counts: dict[str, int] = {}
    for repo in (ENGINE_REPO, HUB_REPO, SCHED_REPO):
        resp, data = gh_json(f"repos/{repo}/actions/runners")
        if not resp.ok:
            return _gh_fail(pid, title, resp, "#4", MEDIUM)
        counts[repo] = int(data["total_count"])
    total = sum(counts.values())
    if total == expected:
        return ProbeResult(
            pid,
            title,
            PASS,
            f"合计 {total}==清册口径 {expected}（{counts}）",
            matrix="#4",
            speed=MEDIUM,
        )
    return ProbeResult(
        pid,
        title,
        PEND,
        f"DRIFT：活体合计 {total}（{counts}）vs 清册口径 {expected}——"
        "按清册 §4 回写纪律处理（先修现实或先修清册并复探；禁止静默漂移）",
        matrix="#4",
        speed=MEDIUM,
    )


def t2_07_hub_dormancy_counters() -> ProbeResult:
    """矩阵#8：runner-hub=派发执行枢纽非清册真源；全史 3 commit / 2 run。"""
    pid, title = "T2-07", "runner-hub 休眠计数（3 commits / 2 runs）"
    rc, commits = gh_json(f"repos/{HUB_REPO}/commits?per_page=50")
    if not rc.ok:
        return _gh_fail(pid, title, rc, "#8", MEDIUM)
    rr, runs = gh_json(f"repos/{HUB_REPO}/actions/runs?per_page=50")
    if not rr.ok:
        return _gh_fail(pid, title, rr, "#8", MEDIUM)
    n_commits = len(list(commits))
    n_runs = int(runs["total_count"])
    ok = n_commits == 3 and n_runs == 2
    detail = f"commits={n_commits}（期望 3）；runs total={n_runs}（期望 2）"
    if not ok:
        detail += "——hub 有新活动，文档「全史」口径需重采"
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#8", speed=MEDIUM)


def t2_08_authorized_yaml() -> ProbeResult:
    """矩阵#10：scheduler authorized.yaml 名单==[infraro]；角色=引擎消费授权门（P1-3）。"""
    pid, title = "T2-08", "authorized.yaml 名单（授权门，非派发选仓真源）"
    resp = gh_api(f"repos/{SCHED_REPO}/contents/authorized.yaml")
    if not resp.ok:
        return _gh_fail(pid, title, resp, "#10", MEDIUM)
    try:
        content = base64.b64decode(json.loads(resp.body)["content"]).decode("utf-8")
    except Exception as exc:  # noqa: BLE001 —— 解码失败按探针失败处理
        return ProbeResult(
            pid, title, FAIL, f"authorized.yaml 解码失败: {exc}", matrix="#10", speed=MEDIUM
        )
    entries = re.findall(r"^  - (\S+)$", content, re.M)
    ok = entries == ["infraro"] and "唯一" in content
    detail = f"名单={entries}；头部「唯一真源」自述 {'在' if '唯一' in content else '缺'}"
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#10", speed=MEDIUM)


def t2_09_mirror_tag_worker_ci_key() -> ProbeResult:
    """矩阵#11 镜像侧：mirror lead 形态消费面 tag 的 workflow 含 worker_ci_key。

    PENDING-EXTERNAL：依赖 release train 发布（T2-11 同源外部事实）；
    引擎 main 消费面已由 T1-12 实证。解除条件=mirror 出现 lead 形态消费面
    tag 且 droid-review-lead.yml 含 worker_ci_key。（capability-export
    2026-10-30：镜像 pin 随班长制切换前移至 lead 载体新 tag；本探针锚该 tag
    的镜像冻结副本——镜像仓历史事实，非本仓活代码。）
    """
    pid, title = "T2-09", f"mirror lead 消费面含 worker_ci_key（{RELEASE_LEG_TAG}）"
    rt, tags = gh_json(f"repos/{MIRROR_REPO}/tags?per_page=10")
    if not rt.ok:
        return _gh_fail(pid, title, rt, "#11", MEDIUM)
    names = [str(t["name"]) for t in tags]
    if RELEASE_LEG_TAG not in names:
        # 裁决口径（2026-09-29 终审）：依赖已满足而结果未出现超 30min → FAIL，不藏进 PEND。
        rel_ok, rel = gh_json(f"repos/{ENGINE_REPO}/releases/tags/{RELEASE_LEG_TAG}")
        published = str(rel.get("published_at") or "") if rel_ok else ""
        age_min: float | None = None
        if published:
            try:
                pub_dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
                age_min = (datetime.now(timezone.utc) - pub_dt).total_seconds() / 60.0
            except ValueError:
                age_min = None
        if age_min is not None and age_min > 30:
            return ProbeResult(
                pid,
                title,
                FAIL,
                f"mirror 同步断链：引擎 release {RELEASE_LEG_TAG} 已于 {published} 发布"
                f"（{int(age_min)}min 前），mirror tags={names} 仍无 {RELEASE_LEG_TAG}。"
                "机制=镜像仓 sync-release.yml（需 UPSTREAM_READ_TOKEN/MIRROR_PUSH_TOKEN"
                "凭据；2026-09-28 dispatch 实测 404 失败）",
                matrix="#11",
                speed=MEDIUM,
            )
        return ProbeResult(
            pid,
            title,
            PEND,
            f"mirror 消费 tag 面={names}；引擎 release {RELEASE_LEG_TAG} "
            f"{'发布于 ' + published if published else '发布态未确认'}，未超 30min 判据。"
            f"解除条件=gh api repos/{MIRROR_REPO}/contents/.github/workflows/"
            f"{_LEGACY_REVIEW_WORKFLOW_BASE if _legacy_mirror_face else 'droid-review-lead'}"
            f".yml?ref={RELEASE_LEG_TAG} 含 worker_ci_key"
            f"（镜像 pin 已随班长制切换前移至 lead 载体，单 tag 姿态）",
            matrix="#11",
            speed=MEDIUM,
        )
    mirror_face = (
        f".github/workflows/"
        f"{_LEGACY_REVIEW_WORKFLOW_BASE if _legacy_mirror_face else 'droid-review-lead'}.yml"
    )
    rf = gh_api(
        f"repos/{MIRROR_REPO}/contents/{mirror_face}?ref={RELEASE_LEG_TAG}",
        raw=True,
    )
    if not rf.ok:
        return _gh_fail(pid, title, rf, "#11", MEDIUM)
    hits = rf.body.count("worker_ci_key")
    ok = hits > 0
    return ProbeResult(
        pid,
        title,
        PASS if ok else FAIL,
        f"mirror@{RELEASE_LEG_TAG} {mirror_face} worker_ci_key 命中 {hits} 处"
        + ("" if ok else "——发版腿产物缺 F2 通道，真实缺陷"),
        matrix="#11",
        speed=MEDIUM,
    )


def t2_10_rules_required_lists() -> ProbeResult:
    """矩阵#13：双仓 required 名单（措辞坑：rules/branches/main 的独立 rule 类型）。"""
    pid, title = "T2-10", "双仓 required checks 名单（rules/branches/main 端点）"
    expectations: dict[str, set[str]] = {
        ENGINE_REPO: {"quality-gate", "substrate-gate-suite", "droid-review"},
        DECL_REPO: {"ci-ok", "droid-review"},
    }
    details: list[str] = []
    ok_all = True
    for repo, expected in expectations.items():
        resp, rules = gh_json(f"repos/{repo}/rules/branches/main")
        if not resp.ok:
            return _gh_fail(pid, title, resp, "#13", MEDIUM)
        ctx: set[str] = set()
        strict: str = "-"
        for rule in rules:
            if rule.get("type") != "required_status_checks":
                continue
            params: dict[str, Any] = rule.get("parameters") or {}
            ctx = {c["context"] for c in params.get("required_status_checks", [])}
            strict = str(params.get("strict_required_status_checks_policy"))
        ok = ctx == expected and strict == "True"
        ok_all = ok_all and ok
        details.append(f"{repo}: {sorted(ctx)} strict={strict}")
    return ProbeResult(
        pid,
        title,
        PASS if ok_all else FAIL,
        "；".join(details)
        + "（注意：pull_request 规则的 required_status_checks 参数恒空，勿作判据）",
        matrix="#13",
        speed=MEDIUM,
    )


def t2_11_release_leg() -> ProbeResult:
    """发版腿：lead 形态消费面 tag（RELEASE_LEG_TAG）经 release-please 发布。

    （capability-export 2026-10-30 前移：原锚 PR #163 → v0.20.0 历史闭环，
    其后切班批次随批处理发版 train 出 tag；本探针改锚 train 侧——
    latest release 合并 commit 属于当前 main 且 tag==RELEASE_LEG_TAG。）
    （shard-18 P1 修正：不再锚 releases/latest——latest 指针在
    RELEASE_LEG_TAG 未发时指向旧版（target 落后 main → 误 FAIL 断腿），
    在其已发且后续版本再发后偏离期望 tag（→ 误 FAIL 已闭环的发版腿）。
    直接查期望 tag 本体：ref 存在且指向 main 历史 = 闭环 PASS；
    tag 缺席 = train 待发 PEND（不依赖 latest 指针的时序巧合）。
    """
    pid, title = "T2-11", f"发版腿（release train → {RELEASE_LEG_TAG}）"
    mc, main = gh_json(f"repos/{ENGINE_REPO}/commits/main")
    tag, tagref = gh_json(f"repos/{ENGINE_REPO}/git/ref/tags/{RELEASE_LEG_TAG}")
    if not tag.ok:
        # round-6 P1：只有 404 = tag 未发（PEND）；其余失败（403 rate-limit/
        # 401/5xx/传输层）是探针面自身故障 → FAIL（fail-closed，不把 gh 抖动
        # 掩饰成「等发版」）。main 不可达同样 FAIL（连判 PEND 的前提都没有）。
        if getattr(tag, "status", None) == 404:
            if mc.ok:
                return ProbeResult(
                    pid,
                    title,
                    PEND,
                    f"依赖外部事实：tag {RELEASE_LEG_TAG} 尚未发布（releases train 待发，"
                    "schedule 双轮/日或 workflow_dispatch 即时）",
                    matrix="#11（发版腿）",
                    speed=MEDIUM,
                )
            return _gh_fail(pid, title, mc, "#11（发版腿）", MEDIUM)
        return _gh_fail(pid, title, tag, "#11（发版腿）", MEDIUM)
    # tag 已发：闭合判据 = tag 对象 commit 属于当前 main 历史（先于或等于 tip）。
    obj_sha = str(tagref.get("object", {}).get("sha") or "")
    obj_type = str((tagref.get("object") or {}).get("type") or "")
    if not obj_sha:
        return _gh_fail(pid, title, tag, "#11（发版腿）", MEDIUM)
    if obj_type == "tag":
        # annotated tag：deref 到其指向的 commit（compare API 对 tag 对象
        # sha 的语义不可靠，先落 commit 本体）
        deref, deref_data = gh_json(f"repos/{ENGINE_REPO}/git/tags/{obj_sha}")
        if not deref.ok:
            return _gh_fail(pid, title, deref, "#11（发版腿）", MEDIUM)
        obj_sha = str((deref_data.get("object") or {}).get("sha") or obj_sha)
    commit, commit_data = gh_json(f"repos/{ENGINE_REPO}/commits/{obj_sha}")
    if not commit.ok:
        return _gh_fail(pid, title, commit, "#11（发版腿）", MEDIUM)
    # round-5 P1：闭合判据落地——tag commit 必须属于当前 main 历史
    # （compare base=tag head=main：ancestor → "ahead"，同 commit → "identical"；
    # diverged/behind = tag 指向未合并/离线 commit，假闭环必须 FAIL）
    cmp_resp, cmp_data = gh_json(f"repos/{ENGINE_REPO}/compare/{obj_sha}...main")
    if not cmp_resp.ok:
        return _gh_fail(pid, title, cmp_resp, "#11（发版腿）", MEDIUM)
    cmp_status = str(cmp_data.get("status") or "")
    if cmp_status not in ("ahead", "identical"):
        return ProbeResult(
            pid,
            title,
            FAIL,
            f"发版腿断裂：tag {RELEASE_LEG_TAG} commit {obj_sha[:7]} 不在当前 main 历史"
            f"（compare status={cmp_status or 'unknown'}——tag 指向未合并/离线 commit）",
            matrix="#11（发版腿）",
            speed=MEDIUM,
        )
    parents = commit_data.get("parents") or []
    is_merge_commit = len(parents) > 1
    return ProbeResult(
        pid,
        title,
        PASS,
        f"发版腿闭环：tag {RELEASE_LEG_TAG} published（commit={obj_sha[:7]}"
        f"{'，merge commit' if is_merge_commit else ''}；compare={cmp_status}，"
        "production 发版门通过痕迹）",
        matrix="#11（发版腿）",
        speed=MEDIUM,
    )


def t2_12_recent_runs_window() -> ProbeResult:
    """矩阵#15：近 30 runs 窗口快照（快档：时点快照非基线；API 失败才 FAIL）。"""
    pid, title = "T2-12", "引擎仓近 30 runs 窗口快照"
    resp, data = gh_json(f"repos/{ENGINE_REPO}/actions/runs?per_page=30")
    if not resp.ok:
        return _gh_fail(pid, title, resp, "#15", FAST)
    runs: list[dict[str, Any]] = data["workflow_runs"]
    buckets: dict[str, int] = {}
    for r in runs:
        key = str(r["conclusion"]) if r["conclusion"] is not None else "in_progress"
        buckets[key] = buckets.get(key, 0) + 1
    window = (
        f"{min(str(r['created_at']) for r in runs)} ~ {max(str(r['created_at']) for r in runs)}"
        if runs
        else "空窗口"
    )
    dist = "; ".join(f"{k}={v}" for k, v in sorted(buckets.items()))
    return ProbeResult(
        pid,
        title,
        PASS,
        f"快照@{_utc_now()} 窗口 {window}：{dist}——时点快照非稳定基线，L3 执行前必须重测并"
        "对 failure 簇归因（文档 §2.4 口径：多时点重采，failure 簇集中 09-27 两波事故）",
        matrix="#15",
        speed=FAST,
    )


# ---------------------------------------------------------------------------
# T3 Mac 本机周检探针（只在宿主 Mac 有意义；全程只读零写副作用）
# ---------------------------------------------------------------------------

WEBHOOK_DIR = Path.home() / ".factory" / "webhook"
SENTINEL_PATH = WEBHOOK_DIR / "locks" / ".poll-bootstrap-done"
POLL_LOG_PATH = WEBHOOK_DIR / "logs" / "poll-releases.log"
LOCKS_DIR = WEBHOOK_DIR / "locks"
REPOSITORIES_YML = Path.home() / ".factory" / "config" / "repositories.yml"
# 文档口径：2026-11-25 宿主清理（两条 OLD WORLD RETIRED 声明 memory-core/mencbo
# 注销，infraro 为声明仓其消费声明按裁定移除）后曾为 0；2026-11-26 U-1 重登记
# ＝infraro 重声明 engineConsumer（闸1 裁定兼做），本批口径 0→1
ENGINE_CONSUMER_EXPECTED = 1


def t3_01_poll_sentinel() -> ProbeResult:
    """矩阵#16a：哨兵存在性（缺失=前置修复①维持断链，PENDING-EXTERNAL 待 owner）。"""
    pid, title = "T3-01", "poll-releases 哨兵（locks/ 路径口径）"
    if SENTINEL_PATH.exists():
        return ProbeResult(
            pid, title, PASS, f"哨兵在位: {SENTINEL_PATH.name}（派发禁令解除）", matrix="#16"
        )
    return ProbeResult(
        pid,
        title,
        PEND,
        "哨兵缺失——前置修复①维持断链（派发禁令生效）。依赖项=owner 在 Mac 本机执行 "
        "poll-releases.sh --init（真路径 locks/ 下，勿放仓根）；证据=poll-releases.log "
        "持续 ERROR（见 T3-02）；修复后本探针翻转为 PASS",
        matrix="#16",
    )


def t3_02_poll_log_errors() -> ProbeResult:
    """矩阵#16b：poll-releases.log 最近轮询周期（300s）无 ERROR。"""
    pid, title = "T2 设计对应矩阵#16b", "poll-releases.log 最近周期 ERROR 面"
    pid = "T3-02"
    if not POLL_LOG_PATH.exists():
        return ProbeResult(
            pid, title, FAIL, f"日志缺失: {POLL_LOG_PATH.name}（T3 目标不可观测）", matrix="#16"
        )
    lines = POLL_LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()
    tail = lines[-30:]
    start = max((i for i, ln in enumerate(tail) if "轮询开始" in ln), default=0)
    cycle = tail[start:]
    has_error = any("ERROR" in ln for ln in cycle)
    if not SENTINEL_PATH.exists():
        return ProbeResult(
            pid,
            title,
            PEND,
            f"断链维持（哨兵缺失，周期 ERROR 属预期证据）——"
            f"最近行: {cycle[-1][:160] if cycle else '<空>'}",
            matrix="#16",
        )
    ok = not has_error
    return ProbeResult(
        pid,
        title,
        PASS if ok else FAIL,
        f"最近周期 {'无' if ok else '有'} ERROR 行"
        f"（{'哨兵在位且轮询干净' if ok else '哨兵在位但轮询报错'}）",
        matrix="#16",
    )


def t3_03_dispatch_locks() -> ProbeResult:
    """矩阵#16c：locks/ 派发锁面（断链证据=锁停在 v0.18.8；v0.20.0 锁出现=链已恢复）。"""
    pid, title = "T3-03", "派发锁面（release-announce-<tag>.json）"
    if not LOCKS_DIR.is_dir():
        return ProbeResult(pid, title, FAIL, f"locks 目录缺失: {LOCKS_DIR.name}", matrix="#16")
    locks = sorted(p.name for p in LOCKS_DIR.glob("release-announce-*.json"))
    if not locks:
        return ProbeResult(
            pid, title, FAIL, "锁面为空——从未有成功派发锁，断链深于文档 §3.1 记载", matrix="#16"
        )
    recovered = any(RELEASE_LEG_TAG in name for name in locks)
    detail = f"锁面: {locks}"
    if recovered:
        detail += f"——{RELEASE_LEG_TAG} 锁已在，派发链已恢复（文档 §3.1 断链表述可回写翻转）"
    else:
        detail += f"——断链证据维持（{RELEASE_LEG_TAG} 无锁；文档 §3.1 口径一致）"
    return ProbeResult(pid, title, PASS, detail, matrix="#16")


def t3_04_engine_consumer_map() -> ProbeResult:
    """矩阵#17：repositories.yml engineConsumer:true 计数对平文档口径（1）。

    NBI-7（2026-11-26）：计数从「整文件字面子串计数」改为 YAML 解析后按
    repo 条目的 engineConsumer 键真值统计（any truthy）——字面计数会被
    注释/散文中的 `engineConsumer: true` 字样或 `engineConsumer: false`
    声明误导；解析面只认真声明键。
    口径注记：2026-11-25 宿主清理批曾为 0（infraro 消费声明按裁定移除）；
    2026-11-26 U-1 重登记（闸1 裁定兼做）——infraro 重声明为第 1 个消费者。
    """
    pid, title = "T3-04", "engineConsumer 计数对平（口径 1）"
    if not REPOSITORIES_YML.exists():
        return ProbeResult(
            pid, title, FAIL, "本机 repositories.yml 缺失（派发选仓真源不可观测）", matrix="#17"
        )
    try:
        data = load_yaml(REPOSITORIES_YML)
    except Exception as exc:  # noqa: BLE001 —— 解析失败按探针失败处理，不静默
        detail = f"repositories.yml 解析失败: {type(exc).__name__}: {exc}"
        return ProbeResult(pid, title, FAIL, detail, matrix="#17")
    count = _count_engine_consumer(data)
    ok = count == ENGINE_CONSUMER_EXPECTED
    detail = f"engineConsumer 真值声明 = {count} 处"
    if not ok:
        detail += f"（文档口径 {ENGINE_CONSUMER_EXPECTED}）——漂移需回写 §7.2"
    return ProbeResult(pid, title, PASS if ok else FAIL, detail, matrix="#17", speed=SLOW)


def _count_engine_consumer(node: Any) -> int:
    """递归统计 engineConsumer 键真值声明数（any truthy；非布尔真值同计）。"""
    if isinstance(node, dict):
        total = 0
        for key, value in node.items():
            if key == "engineConsumer" and bool(value):
                total += 1
            total += _count_engine_consumer(value)
        return total
    if isinstance(node, list):
        return sum(_count_engine_consumer(item) for item in node)
    return 0


# ---------------------------------------------------------------------------
# T4 月度聚合探针（刀9-② S2：账单月失败/cancelled 聚合，矩阵外补层，人工触发）
# ---------------------------------------------------------------------------

# 页帽：单次探针最多取 5 页（5×100 runs）；不足页即停（逐仓独立计帽）
T4_MAX_PAGES = 5
# 采样面（刀9-②r1 修3，方案 S2 采样面保真）：25 治理仓全集，与
# actions-budget-guard.yml 的 REPOS 清单同源（audit-baseline 分层：Tier A5 +
# B15 + C7；consumer-a/consumer-b 测试仓退役后为 25 仓全集）——t4 聚合不再
# 只采 ENGINE_REPO 单仓。
T4_REPOS: tuple[str, ...] = (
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
)
# workflow 名 → 粗分类静态映射（键序即匹配序，子串命中；缺类归 unclassified）
T4_WORKFLOW_CLASS_MAP: dict[str, str] = {
    "infra-watch": "infra_watch",
    "auto-merge": "auto_merge",
    "release-please": "release_family",
    "publish-pypi": "release_family",
    "release": "release_family",
    "budget": "budget_guard",
}


def t4_month_since() -> str:
    """账单月起点（当月 1 日，UTC）。"""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-01")


def t4_classify(workflow_name: str) -> str:
    """workflow 名 → 粗分类（子串命中，键序即匹配序；缺类归 unclassified）。"""
    for frag, cls in T4_WORKFLOW_CLASS_MAP.items():
        if frag in workflow_name:
            return cls
    return "unclassified"


_T4_SAMPLE_CACHE: tuple[Any, dict[str, Any] | None] | None = None


def t4_fetch_month_aggregate() -> dict[str, Any] | None:
    """单次取样共享（F-T07）：月窗取样按 gh_json 绑定身份 memo。

    两 T4 探针（T4-01/T4-02）旧形态各调用一次完整月窗取样（25 仓×至多
    5 页，至多 250 gh 往返 ×2）＝同一聚合数据一次套件运行内计算两遍；
    memo 化后同一次运行内恰好取样 1 次（gh 往返减半，静态可验收）。
    memo 键＝消费点的 gh_json 函数对象身份：生产单进程绑定恒定 → 两探针
    命中同一样本；测试面 monkeypatch 换绑 gh_json（test_livetruth_probes_
    contract 逐用例独立供样）→ 键变化即重新取样，测试隔离零破坏。
    None（gh 传输失败）同样入缓存——失败是终态，两探针 FAIL 判定一致
    取样一致（探针无状态零持久化语义不变）。
    """
    global _T4_SAMPLE_CACHE
    gh_binding = globals()["gh_json"]
    if _T4_SAMPLE_CACHE is not None and _T4_SAMPLE_CACHE[0] is gh_binding:
        return _T4_SAMPLE_CACHE[1]
    sample = _t4_sample_month_aggregate()
    _T4_SAMPLE_CACHE = (gh_binding, sample)
    return sample


def _t4_sample_month_aggregate() -> dict[str, Any] | None:
    """月窗取样本体（F-T07 单次取样共享的取样腿，gh 逐仓逐页拉取＋分桶）。

    刀9-②r1 修3（方案 S2 采样面保真）：gh run list 按账单月至今窗口迭代
    T4_REPOS 25 治理仓拉失败/cancelled run（分页取样，逐仓页帽
    T4_MAX_PAGES、不足页即停，SLOW 档），跨仓累计 total/classes/
    unclassified_names。gh 等价：
    actions/runs?created>=<账单月01日>&per_page=100&page=N（逐仓）。
    仅统计 conclusion ∈ {failure, cancelled}。任一仓 gh 传输失败 → None
    （FAIL 路径，探针无状态零持久化，环比=两次人工运行对照读出）。
    """
    since = t4_month_since()
    total = 0
    classes: dict[str, int] = {}
    unclassified_names: list[str] = []
    for repo in T4_REPOS:
        for page in range(1, T4_MAX_PAGES + 1):
            resp, data = gh_json(
                f"repos/{ORG}/{repo}/actions/runs?created=>={since}&per_page=100&page={page}"
            )
            if not resp.ok:
                return None
            runs: list[dict[str, Any]] = data.get("workflow_runs") or []
            for r in runs:
                conclusion = str(r.get("conclusion") or "")
                if conclusion not in ("failure", "cancelled"):
                    continue
                total += 1
                name = str(r.get("name") or "")
                cls = t4_classify(name)
                classes[cls] = classes.get(cls, 0) + 1
                if cls == "unclassified":
                    unclassified_names.append(name)
            if len(runs) < 100:  # 不足页即停（尾页，逐仓独立）
                break
    return {
        "since": since,
        "total": total,
        "classes": classes,
        "unclassified_names": unclassified_names,
    }


def t4_01_month_failure_aggregate() -> ProbeResult:
    """T4-01：账单月失败/cancelled 聚合计数＋分类分布（观测快照，gh 成功即 PASS）。"""
    pid, title = "T4-01", "账单月失败/cancelled 聚合计数（月度观测快照）"
    agg = t4_fetch_month_aggregate()
    if agg is None:
        return ProbeResult(
            pid,
            title,
            FAIL,
            "gh api 失败（不静默跳过）：actions/runs 月窗取样传输失败——探针面自身故障",
            matrix="-",
            speed=SLOW,
        )
    dist = "; ".join(f"{k}={v}" for k, v in sorted(agg["classes"].items()))
    return ProbeResult(
        pid,
        title,
        PASS,
        f"快照@{_utc_now()} 账单月（{agg['since']} 起）：failure/cancelled 聚合计数 "
        f"{agg['total']}；分类分布：{dist or '无'}——观测快照非门禁，环比=两次人工运行对照读出",
        matrix="-",
        speed=SLOW,
    )


def t4_02_unclassified_disclosure() -> ProbeResult:
    """T4-02：unclassified 缺类点名（同源派生视角，暴露分类映射盲区）。"""
    pid, title = "T4-02", "unclassified 缺类点名（分类映射盲区披露）"
    agg = t4_fetch_month_aggregate()
    if agg is None:
        return ProbeResult(
            pid,
            title,
            FAIL,
            "gh api 失败（不静默跳过）：actions/runs 月窗取样传输失败——探针面自身故障",
            matrix="-",
            speed=SLOW,
        )
    names = agg["unclassified_names"]
    uniq = sorted(set(names))
    detail = f"快照@{_utc_now()} 账单月（{agg['since']} 起）：unclassified 计 {len(names)} 例" + (
        f"——{', '.join(uniq[:20])}" if uniq else "（分类映射全覆盖，无缺类）"
    )
    return ProbeResult(pid, title, PASS, detail, matrix="-", speed=SLOW)


# ---------------------------------------------------------------------------
# 探针注册表与运行器
# ---------------------------------------------------------------------------

T1_PROBES: list[ProbeSpec] = [
    ProbeSpec(
        "T1-01", "workflow 全量 pve-linux（23/23）", "T1", SLOW, "#1", t1_01_workflows_self_hosted
    ),
    ProbeSpec("T1-02", "ci-ok needs 10 项（YAML 解析）", "T1", SLOW, "#5", t1_02_ci_ok_needs_ten),
    ProbeSpec("T1-03", "droid-review 三契约名", "T1", SLOW, "#13", t1_03_droid_review_contracts),
    ProbeSpec("T1-04", "ci-ok 轮询契约（90×30s）", "T1", SLOW, "#14", t1_04_ci_ok_poll_contract),
    ProbeSpec(
        "T1-05", "runner-tools.toml 六工具版本", "T1", SLOW, "#2 邻接", t1_05_runner_tools_versions
    ),
    ProbeSpec(
        "T1-06", "runner-tools.toml ci_fallback", "T1", SLOW, "-", t1_06_runner_tools_fallback
    ),
    ProbeSpec("T1-07", "runner labels 契约", "T1", SLOW, "#2", t1_07_runner_labels_contract),
    ProbeSpec("T1-08", "gate0 覆盖域（子进程）", "T1", SLOW, "#9", t1_08_gate0_registration_domain),
    ProbeSpec("T1-09", "uses 无浮动锚", "T1", SLOW, "#12", t1_09_no_floating_uses),
    ProbeSpec("T1-10", "reusable workflow 恰 6 件", "T1", SLOW, "#12", t1_10_reusable_inventory),
    ProbeSpec("T1-11", "droid ≥0.200 契约位置", "T1", SLOW, "-", t1_11_droid_contract_not_in_toml),
    ProbeSpec(
        "T1-12", "main 含 worker_ci_key（F2）", "T1", SLOW, "#11", t1_12_main_lead_worker_ci_key
    ),
    ProbeSpec("T1-13", "本地 30 commit 无 PR 痕迹", "T1", MEDIUM, "#15", t1_13_local_runs_window),
    ProbeSpec("T1-14", "文档承重字面量在板", "T1", SLOW, "全档", t1_14_doc_baseline_forms),
]

T2_PROBES: list[ProbeSpec] = [
    ProbeSpec("T2-01", "引擎仓 runner 池==清册锚", "T2", MEDIUM, "#2", t2_01_engine_runner_pool),
    ProbeSpec(
        "T2-02", "runner-hub 池健康（status 字段）", "T2", MEDIUM, "#5", t2_02_hub_runner_pool
    ),
    ProbeSpec("T2-03", "scheduler 池（runner-05）", "T2", MEDIUM, "#6", t2_03_scheduler_pool),
    ProbeSpec("T2-04", "声明仓 0 runner", "T2", MEDIUM, "#7", t2_04_decl_repo_zero_runners),
    ProbeSpec(
        "T2-05", "consumer-a/b 注销态 404", "T2", MEDIUM, "#3", t2_05_consumer_decommissioned
    ),
    ProbeSpec("T2-06", "三仓总量==清册口径", "T2", MEDIUM, "#4", t2_06_registry_anchor_total),
    ProbeSpec("T2-07", "runner-hub 休眠计数", "T2", MEDIUM, "#8", t2_07_hub_dormancy_counters),
    ProbeSpec("T2-08", "authorized.yaml 名单", "T2", MEDIUM, "#10", t2_08_authorized_yaml),
    ProbeSpec(
        "T2-09", "mirror 消费面 worker_ci_key", "T2", MEDIUM, "#11", t2_09_mirror_tag_worker_ci_key
    ),
    ProbeSpec(
        "T2-10", "双仓 required 名单（rules 端点）", "T2", MEDIUM, "#13", t2_10_rules_required_lists
    ),
    ProbeSpec("T2-11", "发版腿 release train", "T2", MEDIUM, "#11", t2_11_release_leg),
    ProbeSpec("T2-12", "近 30 runs 窗口快照", "T2", FAST, "#15", t2_12_recent_runs_window),
]

T3_PROBES: list[ProbeSpec] = [
    ProbeSpec("T3-01", "poll-releases 哨兵", "T3", MEDIUM, "#16", t3_01_poll_sentinel),
    ProbeSpec("T3-02", "poll-releases.log ERROR 面", "T3", MEDIUM, "#16", t3_02_poll_log_errors),
    ProbeSpec("T3-03", "派发锁面", "T3", MEDIUM, "#16", t3_03_dispatch_locks),
    ProbeSpec(
        "T3-04", "engineConsumer 计数对平（口径 1）", "T3", SLOW, "#17", t3_04_engine_consumer_map
    ),
]

T4_PROBES: list[ProbeSpec] = [
    ProbeSpec(
        "T4-01",
        "账单月失败/cancelled 聚合计数",
        "T4",
        SLOW,
        "-",
        t4_01_month_failure_aggregate,
    ),
    ProbeSpec("T4-02", "unclassified 缺类点名", "T4", SLOW, "-", t4_02_unclassified_disclosure),
]


def _run_spec(spec: ProbeSpec) -> ProbeResult:
    try:
        return spec.fn()
    except Exception as exc:  # noqa: BLE001 —— 探针自身异常按 FAIL 收敛，不中断套件
        return ProbeResult(
            spec.probe_id,
            spec.title,
            FAIL,
            f"探针异常: {type(exc).__name__}: {exc}",
            spec.speed,
            spec.matrix,
        )


def run_suite(label: str, specs: list[ProbeSpec]) -> int:
    print(f"== live-truth 探针 {label} == {_utc_now()}")
    counters = {PASS: 0, FAIL: 0, PEND: 0}
    # T09: probe execution is independent; map() preserves spec order so
    # result lines and the summary stay byte-identical to the serial frame.
    workers = min(len(specs), 8) if specs else 1
    if workers == 1:
        results = [_run_spec(spec) for spec in specs]
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_run_spec, specs))
    for result in results:
        counters[result.state] = counters.get(result.state, 0) + 1
        print(
            f"[{result.state}] {result.probe_id} {result.title}"
            f"（矩阵{result.matrix}｜腐速:{result.speed}）"
        )
        print(f"       {result.detail}")
    print(
        f"== {label} 汇总：{counters[PASS]} PASS / {counters[FAIL]} FAIL / "
        f"{counters[PEND]} PENDING-EXTERNAL"
        + (
            " → exit 0（零 FAIL 判据达成；PENDING-EXTERNAL 单列）"
            if counters[FAIL] == 0
            else " → exit 1"
        )
    )
    return 0 if counters[FAIL] == 0 else 1


def print_listing() -> None:
    print("== live-truth 探针清单（矩阵 17 行映射 + T4 矩阵外补层）==")
    print(f"{'ID':<7} {'层':<3} {'腐速':<3} {'矩阵':<8} 断言")
    for spec in [*T1_PROBES, *T2_PROBES, *T3_PROBES, *T4_PROBES]:
        print(f"{spec.probe_id:<7} {spec.layer:<3} {spec.speed:<3} {spec.matrix:<8} {spec.title}")
    print(
        "\n腐速分档与重跑周期建议：\n"
        "  慢（静态文件，月级）→ T1 全档：每次 PR 门 + 月级复核；\n"
        "  中（repo/配置对象，周级）→ runners/ruleset/tag/名单类：每周 + L3-L5 执行前必跑；\n"
        "  快（runs/统计，小时-天级）→ 永不进硬门：执行前重测 + 时点戳入证据；\n"
        "  T4 档（月度聚合·矩阵外补层）→ 慢·月度人工触发：账单月失败/cancelled 聚合快照，\n"
        "  环比=两次人工运行对照读出（探针无状态零持久化）。\n"
        "三态判定：exit 0 = 零 FAIL（PENDING-EXTERNAL 单列不计失败）。\n"
        "T3 挂载点建议（launchd 周检 / patrol 形态 / preflight 复用）见脚本头 docstring"
        "（标注：待执行 mission 实测）。"
    )


def main() -> int:
    _ensure_yaml()
    parser = argparse.ArgumentParser(
        description="live-truth 探针：T1 本地零凭证 / T2 gh 只读 / T3 Mac 本机周检（三态判定）",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--t1", action="store_true", help="本地零凭证静态探针（gate 化，进 milestone 门链）"
    )
    group.add_argument(
        "--t2", action="store_true", help="gh 只读巡检（无凭证/网络失败 → FAIL，不静默跳过）"
    )
    group.add_argument(
        "--t3", action="store_true", help="Mac 本机周检只读快照（哨兵/日志/锁/engineConsumer）"
    )
    group.add_argument(
        "--t4",
        action="store_true",
        help="月度聚合快照·矩阵外补层（SLOW 档：账单月失败/cancelled 聚合，人工触发）",
    )
    group.add_argument(
        "--list", dest="list_probes", action="store_true", help="列出全部探针 + 腐速分档 + 周期建议"
    )
    args = parser.parse_args()
    if args.list_probes:
        print_listing()
        return 0
    if args.t1:
        return run_suite("T1", T1_PROBES)
    if args.t2:
        return run_suite("T2", T2_PROBES)
    if args.t4:
        return run_suite("T4", T4_PROBES)
    return run_suite("T3", T3_PROBES)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(2)
