#!/usr/bin/env python3
"""exception_catcher 决策纯函数（m2 统一异常承接件）——承接判定单源。

真源=validation-contract.md VAL-M2-001~004 + mission AGENTS.md 边界 +
architecture.md §2.1；模式母本=board_sync_parse.py（判定逻辑全在纯函数，
workflow 步只做采集与执行——决策与副作用分离，零 IO：不做 GraphQL 调用、
不建卡、不评论，只产出 Decision，由 exception-catcher.yml workflow 步按
判定落 gh API 动作）。

职责面（VAL-M2-001 全路径）：
- 指纹构建：源＝workflow 名＋失败 job 名＋分支上下文（main 类 vs PR 类），
  同源同指纹＝一源一张未消卡的去重键；droid-task 并轨后指纹含 task_id/kind
  上下文（Linear 二道闸语义保留），标题沿用既有「droid-task 执行失败」短语
  （droid-task.yml 兜底卡标题指纹约定）。
- 卡内容构建：run 链、失败 job、失败步、首行错误、成因初判（扩展
  board_sync_parse.INFRA_SIGNATURES 分类思路，不改原表）。实弹约束：
  `gh run view --log-failed` 的 step 字段返回 `UNKNOWN STEP`——解析按
  job 名＋行内容，不依赖 step 字段。
- xc-frame 计数台账：卡 body 内 ``<!-- xc-frames: ... -->`` 逐次追加单行
  JSON frame；signal-set（run_id 集）无变化则静默（防事件重放噪音）。
- 恢复判定：源头转绿/消失 → 评论＋关闭；cancelled/skipped 中性收尾面
  不判恢复（与 check_zero_red.sh 语义表同口径）。
- 升级判定：滑动窗口内同源失败超阈值 → 升级标＋卡内 @ 本人（GitHub 站内
  通知＝唯一通知路；模块内不存在任何其他通知端点调用面）。阈值/窗口为
  模块常量，初始档＝呈裁②未裁前保守档（2 小时滑窗 ≥2 次），裁定后改常量。
- 噪声过滤四路径：fork-PR qa-ok 红（adjudicated_findings.json
  qa-ok-fork-failclosed-design-pinned 已裁定为正确行为）不立卡；8 个页面
  禁用 workflow 不承接；``needs-triage`` 永不自动打（契约红线，标签集恒
  机器队列血统）；PR 阶段红只承接自愈未消的。
- INFRA-913 教训：Issue 检索串与标题同源生成（build_search_query 消费
  build_issue_title 的同一标题，禁止两处独立拼串）。

CLI（exception-catcher.yml workflow 步调用）::

    echo '<事件富集 JSON>' | python3 scripts/exception_catcher.py

stdout 输出 Decision JSON；exit 0=有动作或正常零动作，exit 1=输入不合法
（结构/字段缺失——结构损毁必须红灯暴露，不静默放行）。
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

# ── 噪声过滤表 ────────────────────────────────────────────────────────

# 8 个页面禁用 workflow（GitHub API state=disabled_manually，inventory §8
# 名单一一对应）。其失败属噪声不承接；若未来解禁，本名单仍按名拒绝立卡。
# 注意：禁用件不产 workflow_run completed 事件，本表是纵深防御面。
DISABLED_WORKFLOW_NAMES: frozenset[str] = frozenset(
    {
        "Auto Merge",
        "Droid Auto Review",
        "Evolution Governance",
        "Evolution Heartbeat Reusable",
        "Evolution Scan Reusable",
        "PR Queue Controller",
        "Merge Board",
        "Release Please",
    }
)

# 承接监听面 workflow 名（workflow_run 触发器五源同表）。Runner Image Pin
# Sentinel＝D5 指纹比对件（2026-11-12）：其自身失败（variable 缺失/registry
# API 失败/卡面写失败）不另设看护，统一进本件。Board Sync 于 2026-11-14 移出
# （互听环断路面：Board Sync 通配唤醒监听本件，本件再监听它即成双向环）。
MONITORED_WORKFLOW_NAMES: frozenset[str] = frozenset(
    {
        "CI",
        "QA",
        "Quality Gate",
        "Droid Task Executor",
        "Runner Image Pin Sentinel",
    }
)

# fork-PR 噪声源（adjudicated_findings.json qa-ok-fork-failclosed-design-pinned：
# fork PR 永不可合并，qa-ok 聚合红是 fail-closed 设计的正确行为，不立卡）。
FORK_NOISE_WORKFLOW_NAMES: frozenset[str] = frozenset({"QA"})

# ── 标签契约（机器队列血统；needs-triage 永不自动打——契约红线） ─────────

TICKET_LABELS_MAIN: tuple[str, ...] = ("automation", "infra-failed")
TICKET_LABELS_PR: tuple[str, ...] = ("automation", "self-heal")
NEEDS_TRIAGE_LABEL = "needs-triage"  # 契约：任何自动路径绝不产出此值

# ── 成因初判分类（扩展 INFRA_SIGNATURES 思路：不改动 board_sync_parse 原表） ──

CAUSE_INFRA = "infra（API/网络/HTTP 5xx 类瞬时故障）"
CAUSE_TIMEOUT = "timeout（runner/API 超时面）"
CAUSE_FORK_QA_OK = "fork-PR qa-ok 聚合红（fail-closed 设计正确行为，已裁定不立卡）"
CAUSE_CONDUCTOR = "main 传导红（同 SHA 上其他 check 红毒化聚合）"
CAUSE_UNKNOWN_PREFIX = "待查（无已知签名命中）"

_INFRA_SIGNATURES: tuple[str, ...] = (
    "api_error:check-runs network error:",
    "pr_resolve_error:check-runs network error:",
    "check-runs HTTP 5",
    "pulls HTTP 5",
    "HTTP Error 5",
)
_TIMEOUT_ANCHORED_RE = re.compile(r"(?<![A-Za-z0-9_])(timed? ?out\b|timed out\b)", re.IGNORECASE)
_ERROR_LINE_RE = re.compile(
    r"(##\[\w*\]?error|Error|error:|Traceback|exit code [1-9]|HTTP \d|timed out|timed? ?out\b|"
    r"FAILED|FAILURE|Exception|denied|refused)",
    re.IGNORECASE,
)
_FORK_QA_OK_LINE_RE = re.compile(r"skipped", re.IGNORECASE)

# 实弹证实（environment.md）：`gh run view --log-failed` step 字段返回
# `UNKNOWN STEP`——不可信面，解析丢弃不进卡。
UNKNOWN_STEP_SENTINEL = "UNKNOWN STEP"

# ── xc-frame 计数台账 ─────────────────────────────────────────────────

XC_FRAME_MARKER_PREFIX = "<!-- xc-frames:"

# 卡归属指纹标记（schedule 对账面消费——parse_card_fingerprint 单源解析）。
# 立卡时 build_issue_card 落位；指纹不随台账追加轮轮换（跨追加轮稳定）。
XC_FINGERPRINT_MARKER_TEMPLATE = "<!-- xc-fingerprint: {fingerprint} -->"

# ── 升级判定常量（呈裁②未裁前保守档：2 小时滑窗内同源 ≥2 次当日未消）；
# 裁定后改此处常量即可（threshold/window 二元组单点）。 ────────────────────

XC_ESCALATION_WINDOW_SECONDS = 7200
XC_ESCALATION_THRESHOLD = 2

# 卡内 @ 本人＝唯一通知路（PostHog 仅观测留痕，不承担通知）。
XC_OWNER_LOGIN = "hdot123"
XC_ESCALATION_LABEL = "rootfix-required"
XC_ESCALATION_SIGNAL = "escalation: rootfix-required"

# ── INFRA-913 教训：检索串与标题同源 ─────────────────────────────────

SEARCH_PHRASE_PREFIX = "统一异常承接"

# legacy droid-task 兜底卡标题短语（旧腿退役后的存量卡检索锚——旧腿幂等检索
# 与标题共用同一短语；并轨后 search_title_task_id 以此单源拼第二道检索）。
LEGACY_DROID_TASK_PHRASE_PREFIX = "droid-task 执行失败"


def _parse_iso8601(ts: str) -> datetime | None:
    """ISO8601 宽容解析（Z/偏移均可）；垃圾/缺失 → None。"""
    if not isinstance(ts, str) or not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _now_utc(now_iso: str | None) -> datetime:
    """当前时刻锚：调用方注入 now_iso（纯函数可重放）；缺省真时钟。"""
    if isinstance(now_iso, str) and now_iso:
        parsed = _parse_iso8601(now_iso)
        if parsed is not None:
            return parsed
    return datetime.now(timezone.utc)


# ── 指纹构建 ──────────────────────────────────────────────────────────


def build_failure_fingerprint(
    workflow: str,
    failed_job: str,
    branch_context: str,
    task_id: str | None = None,
    task_kind: str | None = None,
) -> dict[str, Any]:
    """失败指纹：源＝workflow＋失败 job＋分支上下文（去重键＝一源一张未消卡）。

    droid-task 并轨：task_id/kind 进指纹上下文（不同 task 各自成源——线性
    二道闸语义保留在指纹面），并保留既有兜底卡标题短语（legacy_task_phrase，
    供标题/检索同源面使用）；task 上下文缺失（timed_out/丢弃 run 面无
    payload）→ task_id=None 且指纹确定（同入参同指纹）。分支上下文只认
    main/pr 两类（route_monitoring 同表）。
    """
    if branch_context not in {"main", "pr"}:
        raise ValueError(f"非法分支上下文: {branch_context}（只认 main/pr）")
    task_id = str(task_id) if task_id else None
    task_kind = str(task_kind) if task_kind else None
    legacy_phrase = (
        f"{LEGACY_DROID_TASK_PHRASE_PREFIX}: {task_id} ({task_kind})"
        if task_id
        else f"{LEGACY_DROID_TASK_PHRASE_PREFIX}（task 上下文缺失——统一承接件立卡）"
    )
    return {
        "fingerprint": "|".join(
            (
                "xc",
                workflow,
                failed_job,
                branch_context,
                f"task={task_id or '-'}",
                f"kind={task_kind or '-'}",
            )
        ),
        "workflow": workflow,
        "failed_job": failed_job,
        "branch_context": branch_context,
        "task_id": task_id,
        "task_kind": task_kind,
        "legacy_task_phrase": legacy_phrase,
    }


# ── 标题与检索串（同源生成——INFRA-913 教训） ──────────────────────────


def build_issue_title(fp: dict[str, Any]) -> str:
    """卡标题（单源：build_search_query 消费同一标题构造检索串）。

    droid-task 源沿用既有兜底卡标题指纹（「droid-task 执行失败」短语＋
    task_id），保证并轨不双轨（存量卡可被同源检索命中）；其余源统一
    SEARCH_PHRASE_PREFIX 前缀。
    """
    if fp.get("task_id"):
        return str(fp["legacy_task_phrase"])
    return (
        f"[{SEARCH_PHRASE_PREFIX}] {fp['workflow']} 失败：{fp['failed_job']}"
        f"（{'主线' if fp['branch_context'] == 'main' else 'PR'}）"
    )


def build_search_query(fp: dict[str, Any]) -> str:
    """检索串（与标题同源：直接引用标题构造，禁止独立拼串——INFRA-913）。"""
    return f'"{build_issue_title(fp)}" in:title'


def search_title_task_id(task_id: str) -> str:
    """legacy droid-task 兜底卡的第二道检索串（droid-task 并轨双闸面）。

    承接件立卡指纹走统一前缀标题（build_issue_title），但存量 legacy 兜底卡
    标题是「droid-task 执行失败: <task_id> (<kind>)」——统一前缀检索对它们
    不命中。并轨不双轨要求存量卡并入统一台账面：本函数与旧兜底步的幂等
    检索同短语同源（「droid-task 执行失败」+ task_id），workflow 采集/写步
    在统一检索零命中且 task 上下文在位时以本串补一道检索（INFRA-913 同
    教训：短语字面单源，禁止调用侧自行拼串）。
    """
    tid = str(task_id).strip()
    if not tid:
        raise ValueError("search_title_task_id 需要非空 task_id（legacy 卡标题锚）")
    # 状态限定必须用 is:open 限定词：--search 语境里裸 ` open` 词是文本关键词
    # 而非状态限定词（m2 scrutiny 实弹证实会丢 OPEN 卡）。
    return f'"{LEGACY_DROID_TASK_PHRASE_PREFIX}: {tid}" in:title is:open'


# ── 日志解析（按 job 名＋行内容，不依赖 step 字段） ──────────────────────


def parse_failed_log(
    failed_job: str,
    failed_step: str | None,
    log_text: str,
) -> dict[str, Any]:
    """失败日志解析帧：失败 job 保留、step 名可信则保留（UNKNOWN STEP 丢弃）、
    首行错误按行内容提取。"""
    step = failed_step if failed_step and failed_step != UNKNOWN_STEP_SENTINEL else None
    return {
        "failed_job": failed_job,
        "failed_step": step,
        "first_error": extract_first_error_line(log_text),
    }


def extract_first_error_line(log_text: str) -> str | None:
    """首行错误提取：日志中首个错误形态行（原样截取，不虚构）。"""
    if not isinstance(log_text, str) or not log_text:
        return None
    for line in log_text.splitlines():
        if _ERROR_LINE_RE.search(line):
            return line.strip()
    return None


def cause_verdict(first_error: str | None, workflow: str = "") -> str:
    """成因初判（扩展 INFRA_SIGNATURES 分类思路；board_sync_parse 原表不动）。"""
    message = first_error or ""
    if workflow in FORK_NOISE_WORKFLOW_NAMES and _FORK_QA_OK_LINE_RE.search(message):
        return CAUSE_FORK_QA_OK
    for sig in _INFRA_SIGNATURES:
        if sig in message:
            return CAUSE_INFRA
    if _TIMEOUT_ANCHORED_RE.search(message):
        return CAUSE_TIMEOUT
    return CAUSE_UNKNOWN_PREFIX


# ── xc-frame 计数台账 ─────────────────────────────────────────────────


def parse_frames_block(body: str) -> tuple[list[dict[str, Any]], str, str]:
    """卡 body → (台账帧列表, 块前原文, 块后原文)（无标记/垃圾行跳过不放大）。

    单遍扫描（MERGE-F-23）：一次正则定位台账块（起止 span 一次取定），帧集
    与剥离切片共享同一遍——append_frame 旧形「parse_frames 全块扫描＋re.sub
    第二遍正则定位剥离」的双遍解析由本函数单遍承载。前/后段=块 marker 行起
    （含前导空行语义）至 --> 止的外侧原文。
    """
    if not isinstance(body, str):
        return [], "", ""
    match = re.search(re.escape(XC_FRAME_MARKER_PREFIX) + r"\n(.*?)\n?-->", body, re.DOTALL)
    if not match:
        return [], body, ""
    frames: list[dict[str, Any]] = []
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            frame = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(frame, dict):
            frames.append(frame)
    return frames, body[: match.start()], body[match.end() :]


def parse_frames(body: str) -> list[dict[str, Any]]:
    """卡 body → 台账帧列表（无标记/垃圾行跳过不放大）。"""
    return parse_frames_block(body)[0]


def build_frames_block(frames: list[Any]) -> str:
    """台账标记块构造（逐帧单行 JSON；垃圾帧兜底跳过）。"""
    lines = []
    for frame in frames if isinstance(frames, list) else []:
        if not isinstance(frame, dict):
            continue
        ts = frame.get("ts")
        if not isinstance(ts, str) or not ts:
            continue
        run_id = frame.get("run_id")
        run_part = int(run_id) if isinstance(run_id, int) else "unknown"
        lines.append(json.dumps({"ts": ts, "run_id": run_part}, ensure_ascii=False))
    return f"{XC_FRAME_MARKER_PREFIX}\n" + "\n".join(lines) + ("\n-->" if lines else " -->")


def append_frame(body: str, frame: dict[str, Any]) -> str:
    """body 追加一帧台账（空 body 也生成标记块；既有标记块原地追加保序）。

    单遍解析（MERGE-F-23）：parse_frames_block 一次定位台账块并同遍产出帧集
    与块外侧原文——旧形 parse_frames 全块扫描＋re.sub 第二遍正则定位剥离的
    双遍解析退场。产出与旧形逐字节等价：无块体（含空体）→ prefix 即原文；
    有块体 → prefix＋suffix 拼接（镜像旧 re.sub 只剥块、保块后内容的语义——
    块后的 fingerprint 标记等若被丢弃，恢复审计对平即失配），重建后的台账
    块落最后（旧形 re.sub 剥块后 block 即接在 rstrip 后文本尾部）。
    """
    frames, prefix, suffix = parse_frames_block(body)
    stripped = (prefix + suffix).rstrip()
    frames.append(frame)
    block = build_frames_block(frames)
    return f"{stripped}\n\n{block}".lstrip()


def _signal_set(frames: list[dict[str, Any]]) -> set[int | str]:
    """signal-set＝台账内已记录 run_id 集（事件重放去重键）。"""
    signals: set[int | str] = set()
    for frame in frames:
        run_id = frame.get("run_id")
        if isinstance(run_id, (int, str)):
            signals.add(run_id)
    return signals


def frames_next_action(
    issue_number: int, body: str, ts: str, run_id: Any
) -> tuple[str | None, str]:
    """台账判定：signal-set 无变化（同 run_id 重放，含仅 ts 变化）→ 静默
    （None, 原文）；新 run_id → （append_frame, 追加后 body）。"""
    frames = parse_frames(body)
    current = run_id if isinstance(run_id, (int, str)) else "unknown"
    if current in _signal_set(frames):
        return None, body
    return "append_frame", append_frame(body, {"ts": ts, "run_id": run_id})


# ── 卡指纹提取与同源匹配（schedule 对账面） ───────────────────────────
#
# schedule 扫描恢复审计消费面：立卡时 build_issue_card 在卡 body 内落一行
# ``<!-- xc-fingerprint: ... -->`` 归属指纹标记；对账时与当下观测源的
# fingerprint 全等比对＝同源（恢复关闭只动归属卡）。不放台账帧内——
# build_frames_block 重序列化只保 ts/run_id，帧内键会在追加轮被剥掉；
# 独立标记行跨追加轮稳定。缺标记（无块/legacy droid-task 兜底卡）→ None，
# 绝不匹配任何源——脏数据 fail-closed（宁可挂红卡人工看，不可凭无凭证
# 匹配误关他人卡）。


def parse_card_fingerprint(body: str) -> str | None:
    """卡 body → 归属指纹串（``<!-- xc-fingerprint: ... -->`` 标记行）；
    缺/垃圾 → None。取首个标记（立卡时落位唯一；多个时首标记即归属锚）。"""
    if not isinstance(body, str):
        return None
    match = re.search(r"<!-- xc-fingerprint: (.*?) -->", body)
    if match:
        fp = match.group(1).strip()
        if fp:
            return fp
    return None


def fingerprint_source_match(card_fingerprint: Any, source_fingerprint: Any) -> bool:
    """同源判定：两侧均为非空 str 且全等才 True（垃圾/缺失一律 False）。"""
    if not isinstance(card_fingerprint, str) or not card_fingerprint:
        return False
    if not isinstance(source_fingerprint, str) or not source_fingerprint:
        return False
    return card_fingerprint == source_fingerprint


# ── 卡内容构建 ────────────────────────────────────────────────────────


def build_issue_card(
    fp: dict[str, Any],
    run_urls: list[str],
    log: str,
    failed_job: str,
    failed_step: str | None,
    task: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """卡内容：标题（与检索串同源）＋正文（run 链/失败 job/失败步/首行错误/
    成因初判/task 上下文）＋**创始帧落账**——台账标记随立卡落位且含第 1 帧
    （立卡本身即首次失败证据；threshold=N 语义＝N 次失败升级，无创始帧会
    off-by-one 成 N+1 次）。帧 ts/run_id 取 fp["now"]/fp["run_id"]（decide
    供给；独立调用缺省 → ts=""，升级窗判按垃圾帧跳过不虚增）。"""
    parsed = parse_failed_log(failed_job, failed_step, log)
    first_error = parsed["first_error"]
    cause = cause_verdict(first_error, workflow=fp.get("workflow", ""))
    title = build_issue_title(fp)
    links = "\n".join(f"- {url}" for url in run_urls) or "-（无 run 链）"
    step_line = parsed["failed_step"] or "（不可信/缺——按 job 名与行内容定位）"
    task_section = ""
    if task:
        task_section = (
            "\n## Task 上下文\n\n"
            f"- **Task ID**: `{task.get('task_id', '')}`\n"
            f"- **Kind**: {task.get('kind', '')}\n"
            f"- **Repo**: {task.get('repo', '')}\n"
            f"- **Source**: {task.get('source', '')}\n"
        )
    # 创始帧落账（阈值语义闭环）：threshold=N 的真实语义＝N 次失败触发升级。
    # 立卡本身即第 1 次失败证据，必须进台账——否则阈值 2 实需 3 次失败
    # （off-by-one）。卡片运行时间锚（now）由调用方事件帧供给，缺则回退
    # run 首选时间戳（run.created_at），再缺则空 ts（升级窗判按垃圾帧跳过）。
    ts_now = str(fp.get("now") or "") if isinstance(fp.get("now"), str) else ""
    if not ts_now:
        ts_now = ""
    founding_frame = {"ts": ts_now, "run_id": fp.get("run_id")}
    frames_block = build_frames_block([founding_frame])
    body = f"""\
## 失败现象（统一异常承接件自动立卡）

- **源 workflow**：{fp.get("workflow", "")}
- **失败 job**：{failed_job}
- **失败步**：{step_line}
- **首行错误**：`{first_error or "（未提取到错误形态行）"}`
- **成因初判**：{cause}

## Run 链

{links}
{task_section}
## 处置面

- 同源（workflow＋失败 job＋分支上下文＋task）只此一张未消卡：后续失败按
  台账追加计数（signal-set 变化才动，防重放噪音）。
- 源头转绿后承接件自动评论＋关闭本卡；超阈值自动升级 @ 本人。

{XC_FINGERPRINT_MARKER_TEMPLATE.format(fingerprint=fp["fingerprint"])}
{frames_block}
"""
    return {"title": title, "body": body, "first_error": first_error, "cause": cause, "labels": ()}


# ── 恢复判定（VAL-M2-003） ────────────────────────────────────────────

# 恢复绿判＝源头转绿或消失；cancelled/skipped 为中性收尾面（不判恢复，
# 与 check_zero_red.sh 语义表「容 cancelled 不容 timed_out」同口径——
# timed_out 属红，绝不误判恢复）。
GREEN_CONCLUSIONS: frozenset[str] = frozenset({"success"})


def recovery_decision(
    issue: dict[str, Any] | None,
    source_conclusion: str | None,
    last_run_id: Any = None,
) -> dict[str, Any] | None:
    """恢复判定：卡开 ∧（源头转绿 ∨ 源头消失）→ 评论＋关闭 Decision；否则 None。

    恢复关闭仅在采集面可信时成立：source_conclusion=None＝源头消失（无最新
    实例——同 SHA 重跑被丢弃、run 清单无源等）；垃圾结论串（采集面损毁）
    绝不触发恢复关闭（损坏证据 fail-closed：宁可挂红卡人工看，不可凭脏数据
    关卡——与 GREEN_CONCLUSIONS 白名单单源绿判一致）。红结论（failure/
    timed_out 等）绝不恢复（红≠转绿）。
    """
    if not isinstance(issue, dict) or issue.get("state") != "open":
        return None
    if source_conclusion is not None and source_conclusion not in GREEN_CONCLUSIONS:
        return None
    source_desc = source_conclusion or "消失（无最新实例）"
    last_ref = str(last_run_id) if last_run_id else "（无 run 记录）"
    return {
        "action": "close",
        "issue_number": issue.get("number"),
        "comment_body": (
            f"✓ 源头已恢复（最新同源结论：{source_desc}，run {last_ref}）"
            "——恢复程序达成，承接件自动关闭本卡。"
        ),
    }


# ── 升级判定（VAL-M2-004） ────────────────────────────────────────────


def escalation_decision(
    frames: list[Any] | None,
    now_iso: str,
    escalated: bool,
) -> dict[str, Any]:
    """升级判定：窗内（ts 落 [now-window, now]）同源帧数 ≥ 阈值 ∧ 未升级 → 升级。

    窗口截断：本函数自身按 XC_ESCALATION_WINDOW_SECONDS 过滤窗外帧——调用方
    传完整台账帧集即可，无需预截断（窗界帧闭区间计入；垃圾/缺失 ts 帧不计窗，
    防垃圾帧虚增计数假升级）；已升级卡不重复升级（幂等——escalated 入参由
    调用方按卡面幂等标记判定，见 XC_ESCALATION_LABEL 标签在场检查）；frames
    缺失（检索缺正文面）不盲判。窗口语义单源＝本常量 XC_ESCALATION_WINDOW_SECONDS。
    """
    window_start = _now_utc(now_iso) - timedelta(seconds=XC_ESCALATION_WINDOW_SECONDS)
    now = _now_utc(now_iso)
    recent = 0
    for frame in frames if isinstance(frames, list) else []:
        if not isinstance(frame, dict):
            continue
        ts = frame.get("ts")
        if not isinstance(ts, str) or not ts:
            continue
        t = _parse_iso8601(ts)
        if t is not None and window_start <= t <= now:
            recent += 1
    return {
        "occurrences": recent,
        "should_escalate": (not escalated) and recent >= XC_ESCALATION_THRESHOLD,
    }


def build_escalation_body(frames: list[Any], now_iso: str) -> str:
    """升级评论体：卡内 @ 本人（唯一通知路）＋窗口/阈值语义＋**{XC_ESCALATION_SIGNAL}**
    （{XC_ESCALATION_WINDOW_SECONDS // 3600} 小时滑窗内同源 ≥{XC_ESCALATION_THRESHOLD} 次——
    超阈值升级，呈裁②未裁前保守档；裁定后改模块常量 XC_ESCALATION_*）。

    本评论即升级通知的全部：无邮件、无 webhook、无 PostHog 通知调用
    （PostHog 仅观测留痕、可选，不承担通知）。
    """
    result = escalation_decision(frames, now_iso=now_iso, escalated=False)
    window_hours = XC_ESCALATION_WINDOW_SECONDS // 3600
    return f"""\
@{XC_OWNER_LOGIN} 升级触发：同源失败 **{result["occurrences"]}** 次落窗\
（{window_hours} 小时滑窗 ≥{XC_ESCALATION_THRESHOLD} 次，保守档——呈裁②未裁前默认）。

**{XC_ESCALATION_SIGNAL}**（机器队列血统标，非人工分诊队列）

- 通知路说明：本评论即唯一通知（GitHub 站内 @）；无邮件/webhook/外部通道。
- 源头转绿后本卡自动关闭，升级标随之失效。
"""


# ── 监听面路由 ────────────────────────────────────────────────────────


def route_monitoring(
    workflow: str,
    event: str,
    branch_context: str,
    pr_base: str | None = None,
) -> str | None:
    """监听面路由：事件+workflow+分支上下文 → "main" | "pr" | None（不承接）。

    - 只承接 MONITORED_WORKFLOW_NAMES 五源（workflow_run 触发器同表；Board
      Sync 已移出——互听环断路面）；
    - workflow_run 事件的 run head base=main 才是主线传导面（PR 分支上的
      workflow_run run 是盲区，schedule 对账面处理）；
    - 执行器 run 在 PR head 分支上不承接（盲区——schedule 对账）。
    """
    if workflow not in MONITORED_WORKFLOW_NAMES:
        return None
    if branch_context not in {"main", "pr"}:
        return None
    if event in {"pull_request", "pull_request_target"}:
        return "pr" if pr_base == "main" else None
    if event in {"workflow_run", "schedule", "workflow_dispatch"}:
        if branch_context == "main":
            return "main"
        return "pr" if pr_base == "main" else None
    return None


# ── 噪声过滤四路径 + 统一决策入口 ─────────────────────────────────────


def decide(event: dict[str, Any]) -> dict[str, Any]:
    """统一决策入口：事件富集帧 → Decision（立卡/追加台账/评论关闭/升级/静默）。

    噪声过滤四路径（优先级自上而下）：
    1. 禁用 workflow 不承接（infrastructure §8 名单）；
    2. fork-PR 阶段红不立卡（qa-ok 聚合红已裁定为正确行为）；
    3. PR 阶段红只承接自愈未消的（selfheal_exhausted=True 才承接）；
    4. 监听面外/非主线非 PR 的事件静默。
    """
    workflow = event.get("workflow")
    branch_context = event.get("branch_context")
    event_name = event.get("event")
    run_raw = event.get("run")
    run: dict[str, Any] = run_raw if isinstance(run_raw, dict) else {}

    # 噪声路径①（最外层，先于路由）：8 个页面禁用 workflow 不承接。
    # 按名硬编码拒绝＝纵深防御面：禁用件不产 workflow_run 事件，但若未来
    # 解禁（inventory §8 注意事项），本表仍按名拒绝立卡。
    if workflow in DISABLED_WORKFLOW_NAMES:
        return {
            "action": "skip",
            "reason": f"禁用 workflow（页面 disabled_manually 名单）：{workflow}",
            "route": None,
        }

    # 路由守卫：监听面外/基分支不对/分支上下文垃圾 → 静默。
    route = route_monitoring(
        workflow or "", event_name or "", branch_context or "", event.get("pr_base")
    )
    if route is None:
        return {
            "action": "skip",
            "reason": "非承接监听面（workflow/事件/分支上下文不匹配）",
            "route": None,
        }

    # 噪声路径②：fork-PR 阶段红不立卡（qa-ok 聚合红已裁定为正确行为——
    # adjudicated_findings.json qa-ok-fork-failclosed-design-pinned）。
    if branch_context == "pr" and event.get("pr_is_fork"):
        return {
            "action": "skip",
            "reason": (
                "fork-PR 阶段红不承接（fork 永不可合并，自愈面不管；"
                "qa-ok 聚合红为 fail-closed 正确行为）"
            ),
            "route": route,
        }

    # PR 阶段红只承接自愈未消的（watchdog/unlock-rerun/autofix 兜不住才接）。
    if route == "pr" and not event.get("selfheal_exhausted"):
        return {
            "action": "skip",
            "reason": "PR 阶段红自愈未消（watchdog/unlock-rerun/autofix 仍在兜）→ 不立卡",
            "route": route,
        }

    task_raw = event.get("task")
    task_ctx: dict[str, Any] = task_raw if isinstance(task_raw, dict) else {}
    fp = build_failure_fingerprint(
        workflow or "",
        event.get("failed_job") or "",
        branch_context or "",
        task_id=task_ctx.get("task_id"),
        task_kind=task_ctx.get("kind"),
    )
    now = event.get("now") or ""
    ts = run.get("created_at") or now or ""
    run_id = run.get("id")

    labels = TICKET_LABELS_PR if route == "pr" else TICKET_LABELS_MAIN
    assert NEEDS_TRIAGE_LABEL not in labels  # 契约红线：needs-triage 永不自动打

    existing_raw = event.get("existing_issue")
    existing: dict[str, Any] | None = existing_raw if isinstance(existing_raw, dict) else None
    # 归属核验（防误关他人卡）：existing 卡必须与本源同源才可恢复/追帧。
    # 卡内指纹标记是归属锚；无标记卡（legacy droid-task 兜底卡）按「标题含
    # 执行失败短语＋task_id」约定认源（与旧兜底检索同源口径）。认不上 →
    # 按无卡处理：不误关、不误追帧，走立卡检索路径（workflow 步二次检索
    # 兜底防并发双卡）。
    if existing is not None:
        card_body = str(existing.get("body") or "")
        card_fp = parse_card_fingerprint(card_body)
        if card_fp is not None:
            same_source = fingerprint_source_match(card_fp, fp["fingerprint"])
        else:
            task_id = fp.get("task_id")
            card_title = str(existing.get("title") or "")
            same_source = (
                bool(task_id) and f"{LEGACY_DROID_TASK_PHRASE_PREFIX}: {task_id}" in card_title
            )
        if not same_source:
            existing = None

    # 恢复面：已有未消卡 ∧ 源头转绿/消失 → 评论+关闭。
    if existing is not None and existing.get("state") == "open":
        recovery = recovery_decision(
            existing, source_conclusion=run.get("conclusion"), last_run_id=run_id
        )
        if recovery is not None:
            return {
                "action": "close",
                "route": route,
                "fingerprint": fp["fingerprint"],
                "issue_number": existing.get("number"),
                "comment_body": recovery["comment_body"],
            }

        # 已有卡 → 台账判定（signal-set 无变化静默；变化追加）＋升级判定。
        body = existing.get("body") or ""
        number_raw = existing.get("number")
        issue_number = number_raw if isinstance(number_raw, int) else 0
        action, new_body = (
            frames_next_action(issue_number, body, ts, run_id)
            if body
            else ("append_frame", append_frame(body or "", {"ts": ts, "run_id": run_id}))
        )
        if action is None:
            return {
                "action": "none",
                "reason": "signal-set 无变化（事件重放）→ 静默",
                "route": route,
                "fingerprint": fp["fingerprint"],
                "issue_number": existing.get("number"),
            }
        # 升级幂等（标签面单源）：升级信号以评论发布而 body 永不含评论——
        # 幂等标记必须在 body/labels 内。取 labels（gh issue JSON 的 labels
        # 字段，元素为 {name: ...} 对象或裸串两形态都收），rootfix-required
        # 在场＝已升级，不再重复 @（同源新失败只追帧不重复升级）。
        label_names = {
            lb.get("name") if isinstance(lb, dict) else str(lb)
            for lb in (existing.get("labels") or [])
        }
        escalated = XC_ESCALATION_LABEL in label_names
        esc = escalation_decision(parse_frames(new_body), now_iso=now or ts, escalated=escalated)
        decision: dict[str, Any] = {
            "action": "append_frame",
            "route": route,
            "fingerprint": fp["fingerprint"],
            "issue_number": existing.get("number"),
            "body": new_body,
        }
        if esc["should_escalate"]:
            decision["escalate"] = True
            decision["escalation_body"] = build_escalation_body(
                parse_frames(new_body), now_iso=now or ts
            )
            decision["escalation_label"] = XC_ESCALATION_LABEL
        return decision

    # 无卡 → 立卡 Decision（workflow 步按指纹检索后再建，双闸防并发双卡）。
    log_raw = event.get("failed_log")
    log = log_raw if isinstance(log_raw, str) else ""
    task = event.get("task") if isinstance(event.get("task"), dict) else None
    # 创始帧锚：事件帧缺 now 时回退 run.created_at（采集步不产 now——失败
    # run 的时间戳即失败时刻，创始帧必须落账否则 threshold off-by-one）。
    fp["now"] = now or ts
    fp["run_id"] = run_id
    card = build_issue_card(
        fp,
        run_urls=event.get("run_urls") or [],
        log=log,
        failed_job=event.get("failed_job") or "",
        failed_step=event.get("failed_step"),
        task=task,
    )
    return {
        "action": "create",
        "route": route,
        "fingerprint": fp["fingerprint"],
        "labels": list(labels),
        "search_query": build_search_query(fp),
        "issue": {
            "title": card["title"],
            "body": card["body"],
        },
        "first_error": card["first_error"],
        "cause": card["cause"],
    }


# ── CLI：stdin 事件 JSON → Decision JSON stdout ──────────────────────


def main() -> int:
    """stdin = workflow 步预富集的事件 JSON；stdout = Decision JSON。

    契约：payload 含 ``workflow``/``event``/``branch_context`` 与 ``run`` 对象、
    ``actions``（步内 bash 按判定面可执行动作清单）；CLI 只做校验+decide 回显
    ——零副作用（判定逻辑单源在纯函数侧，与 board_sync_parse 同款）。
    """
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        if not isinstance(payload, dict):
            raise ValueError("input must be a JSON object")
        for key in ("workflow", "event", "branch_context"):
            if not isinstance(payload.get(key), str):
                raise ValueError(f"input must carry string '{key}'")
        if not isinstance(payload.get("run"), dict):
            raise ValueError("input must carry a 'run' object")
        if not isinstance(payload.get("actions"), list):
            raise ValueError("input must carry an 'actions' list")
    except (json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"error": f"invalid input: {exc}"}, ensure_ascii=False))
        return 1

    decision = decide(payload)
    decision["event"] = payload["event"]
    decision["actions"] = payload["actions"]
    print(json.dumps(decision, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
