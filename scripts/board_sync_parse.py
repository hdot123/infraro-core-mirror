#!/usr/bin/env python3
"""board-sync 决策纯函数（R1/R2 状态滚动与 PR 承接腿）——契约面单源。

真源=重构板返修单 R1/R2 + mission AGENTS.md 裁定格红线（「已验收」只验收方
手动翻）。本模块零 IO 副作用：不做 GraphQL 调用、不跑 rerun、不执行 merge，
只产出判定/Decision（写指令/命中清单），由 board-sync.yml workflow 步按
判定落 API 动作——判定逻辑与副作用分离，纯函数矩阵可测。

回写白名单（裁定格红线）：``已验收``（验收方裁定格）与 ``阻塞``（阻断态）
永不落白名单；非白名单值在 propose_rewrite 入口硬拒（映射错误/未知枚举双
fail-closed，负测在 tests/test_board_sync_workflow.py::TestRewriteWhitelist）。

R2 三机制（消费本模块产出的 Decision）：
- infra 重跑：签名分类 infra_signatures_hit（judge reason 串形态+词边界
  锚定，P7-L3）；重跑判定/计数 should_rerun 单源（上限 RERUN_MAX=2，轮次
  计数读面单源 rerun_count_from_attempt——native run attempt-1，
  P7-M3 勘误：check-run 注解只是留痕面，run 日志里没有注解 summary）；
  判定型失败（断言红/边界红）绝不重跑。
- 门绿直合：前门链 PR 的放行门=ruleset（branch protection main）required
  checks 权威面——本模块零门表快照（REQUIRED_GATES 已退场，P8-M7 裁定
  2026-11-07T20:44:20Z：放行标准单源=ruleset，扩门只走「加进 ruleset」
  一条正道，不在代码养第二套标准），门表由 workflow 步运行时投影
  （ruleset_gates_projection）喂 required_gates 实参，ruleset 加门自动
  跟随（零代码）；现两门=终态口径（R-29(b) 2026-11-27：ruleset required
  实执法两门，droid-review 已退出 required 名单，重开另行立线）。全绿 →
  ``gh pr merge --squash``（MERGE_TOKEN 直合——P9 销账轮 #570 定谳双
  token 分面：MERGE_TOKEN=大哥批准新建 fine-grained PAT 专供合并面，
  BOARD_TOKEN 专供板 GraphQL 滚动面；enable auto-merge 本仓 token 面
  四轮 403 实证不可达）；同名 check 一红一绿取最新实例
  （latest_check_per_name，P7-M1）；急停标签 do-not-merge（含
  do-not-merge/* 通配族，has_do_not_merge）命中即不直合（P8-H3 人命
  刹车，老管线 escape hatch 单源迁移——label wins over everything）；
  旁路红检（门表外 check）不阻合，直合时经 direct_merge_bypass_report
  点名写进合并日志留痕（P8-M7 裁定③）。
- reviewer 请求：工单正文「会签：<login>」→ PR 落 reviewer 请求（一期 fallback
  hdot123）。

判定器修复 A2 单（merge-judge 修复计划 v3 §3 A2'-a/b/c）：L3D4 幂等锚对齐
（build_autocard_issue_body 构造尾部落 ``<!-- merge-autocard:<pr> -->`` 标记
——与 board-sync.yml autocard 腿 AC_MARK 检索串逐字同形，同签名单卡幂等
真成立）；L3D6 台账块增量合并（merge_autocard_frames 写面单源——改写前查
既有卡 merge-failure-frames 块，frames 按 ts+run_id 去重后重渲，历史不抹）；
绿龄锚切面（detect_stale_green_prs 优先 gate_completed_at=最后必过门最新
实例 completed_at 的最大值；缺失/垃圾回退 updated_at 旧锚，现行语义保留）。

护栏面（P7-L6）：钉死板/字段/选项 ID 经 verify_board_constants 启动 live
对照（任一失效 fail-closed 红腿）；母版（MASTER_PROJECT_ID）禁触从注释
升级为代码护栏 guard_master_project（R1 写路径逐条过闸）。

CLI（board-sync.yml workflow 步调用）::

    echo '<事件富集 JSON>' | python3 scripts/board_sync_parse.py

stdout 输出 Decision JSON；exit 0=有动作或正常零动作（静默不适用事件），
exit 1=输入不合法（结构/字段缺失——结构损毁必须红灯暴露，不静默放行）。
"""

from __future__ import annotations

import json
import os
import re
import sys
from bisect import bisect_right
from datetime import datetime, timedelta, timezone
from pathlib import PurePosixPath
from typing import Any

# ── 常量（值面由 tests/test_board_sync_workflow.py 契约锁定）──────────────

WRITE_WHITELIST: frozenset[str] = frozenset({"已派单", "施工中", "待验收", "已派", "已收口"})

# infra 失败签名（P7-L3 对齐 judge 输出形态）：QG judge 失败时把整段
# QG_RESULT= 行打进 job log（quality-gate.yml judge 步 echo JUDGE_OUT），
# 重跑腿扫的是该行原文。reason 串形态：
#   api_error:check-runs network error: RemoteDisconnected(...)  ← judge :332
#   pr_resolve_error:check-runs network error: ...               ← judge :290
#   api_error:check-runs HTTP 5xx: ...（fetch_check_runs HTTPError 面）
#   pr_resolve_error:commits/pulls HTTP 5xx: ...（resolve_pr_number 面）
# 前两条=行首前缀锚（api_error:/pr_resolve_error: + network error: 定长）；
# 「check-runs HTTP N」面无 reason 类别信封（4xx/5xx 同形态——活体实证
# 2026-11-07：真凭证+假 SHA → api_error:check-runs HTTP 422；假凭证 →
# check-runs HTTP 401）→ 以「check-runs HTTP 5」/「pulls HTTP 5」锚定 5xx
# （4xx=凭证/参数面，重跑不修复，不误重跑）。另：runner/API 超时面（judge
# 超时自身/Actions 面收尾）——「timeout」「canceled」收窄为词边界锚定
# （timed out / canceled. / canceled$），不再是裸子串：「test_timeout_helpers」
# 「canceled_paths」等判定型失败日志词不再误命中（原宽子串病单 L3：命中=
# 误重跑不修复的代码问题）。
INFRA_SIGNATURES: tuple[str, ...] = (
    "api_error:check-runs network error:",
    "pr_resolve_error:check-runs network error:",
    "check-runs HTTP 5",
    "pulls HTTP 5",
    "HTTP Error 5",
)

RERUN_MAX = 2

# 放行门单源=ruleset（branch protection main，id 23079535）required_status_
# checks——本模块不再持门表快照（旧 REQUIRED_GATES 常量退场，P8-M7 裁定：
# 扩门只走「加进 ruleset」，不在代码养第二套标准）。门表投影在 workflow 步
# 运行时完成（ruleset API → ruleset_gates_projection → required_gates 实参），
# ruleset 加门自动跟随（零代码）。现两门=终态口径（R-29(b) 2026-11-27：
# ruleset required 实执法两门，droid-review 已退出 required 名单；重开另行
# 立线，届时扩门走「加进 ruleset」正道）。

# 判定器修复 A1'-a 承载注册单（门 context → 承载该门 check 的 workflow 名）。
# 不是门表快照：哪些门放行仍只认 ruleset 投影；本表只回答「某门的 check 由
# 哪个 workflow 跑」，供 board-sync 通配唤醒面（workflow_run: ['*']）做首级
# 承载过滤——非承载 workflow 完成帧零取数退出。
# 升门人工同步点（同 tests 零快照禁令形制）：ruleset 加门时本表须同 PR 补
# 一行，否则契约测试（gate_workflow_matrix 对 fixture ruleset 投影齐全断言）
# 红。droid-review 若另行立线重开（加回 ruleset required）→ 补
# "droid-review": "Droid Auto Review" 一行，并同步 board-sync.yml context 步
# GATE_CARRIER_WORKFLOWS 字面（两侧一致由契约测试锁定）。
GATE_TO_WORKFLOW: dict[str, str] = {
    "quality-gate": "Quality Gate",
    "substrate-gate-suite": "CI",
}

# rerun-infra 上游门（A1'-a）：通配唤醒后，只有这四个上游 workflow 的
# failure/cancelled 帧进 infra 重跑分类；集外上游（Publish PyPI/Release
# Please 等）零动作。job if 表达式无法 import 本模块——board-sync.yml
# rerun-infra job if 写死同集四名字面（INFRA_SIGNATURES 先例），契约测试锁
# 两侧逐字一致。
RERUN_EXEMPT_WORKFLOWS: tuple[str, ...] = (
    "CI",
    "QA",
    "Quality Gate",
    "Droid Task Executor",
)


def gate_workflow_matrix(
    required_status_checks: Any,
    registry: dict[str, str] | None = None,
) -> dict[str, str | None]:
    """门表投影 → 承载 workflow 名（保序；未注册门值为 None）。

    输入同 ruleset_gates_projection（ruleset API required_status_checks 节或
    裸 context 名列表/元组）。值为 None 的门=注册单漏补（升门未同步），
    消费面据此判红。
    """
    table = GATE_TO_WORKFLOW if registry is None else registry
    if isinstance(required_status_checks, tuple):
        required_status_checks = list(required_status_checks)
    return {gate: table.get(gate) for gate in ruleset_gates_projection(required_status_checks)}


def gate_carrier_workflows(
    required_status_checks: Any = None,
    registry: dict[str, str] | None = None,
) -> frozenset[str]:
    """承载 workflow 名集合：缺省（None）=注册单全值集（context 步首级过滤
    同表）；给定门表投影时只取已注册门的承载名。"""
    table = GATE_TO_WORKFLOW if registry is None else registry
    if required_status_checks is None:
        return frozenset(table.values())
    matrix = gate_workflow_matrix(required_status_checks, registry=table)
    return frozenset(name for name in matrix.values() if name)


def selfheal_required_gates(ruleset_node: Any) -> tuple[str, ...]:
    """selfheal 面门表（A1'-d）：ruleset 投影单源，投影节缺失 fail-closed 落
    should_auto_merge 双门缺省（与其 required_gates=None 缺省同表）。

    ruleset_node 接受 ruleset_gates_projection 同形输入（workflow 步 jq 投影
    产出），或整份 rulesets/{id} API 响应（.rules[] 内取 required_status_checks
    节）。缺省回落由调用步打点留痕（本模块零 IO）。
    """
    if isinstance(ruleset_node, dict):
        checks = None
        for rule in ruleset_node.get("rules") or []:
            if isinstance(rule, dict) and rule.get("type") == "required_status_checks":
                checks = (rule.get("parameters") or {}).get("required_status_checks")
                break
        ruleset_node = checks
    gates = ruleset_gates_projection(ruleset_node)
    if gates:
        return gates
    return ("quality-gate", "substrate-gate-suite")


# 工单行状态滚动集：closed 事件把滚动集内状态统一翻到「已派单」（工单已关=
# 活已交回；待验收/已验收/已派/已收口是行内已滚动态或裁定格，均不动——
# 滚动集只有 {未派单, 施工中} 两个入场值）。
TICKET_DISPATCHED_TARGET = "已派单"
TICKET_ROLLING_STATUSES: frozenset[str] = frozenset({"未派单", "施工中"})

# reviewer 请求 fallback（一期会签落点=hdot123，返修单 R2③ 原文）。
REVIEWER_FALLBACK = "hdot123"

# 前门 actor 名册（单源：frontdoor_parse.AUTHOR_ASSOCIATION_ALLOWLIST 同表）。
ACTOR_ASSOCIATION_ALLOWLIST: tuple[str, ...] = ("OWNER", "MEMBER", "COLLABORATOR")

# 前门链 PR 判定键：body 带 task_id=（gh-<issue>-<comment>=前门派发 PR /
# frontdoor-<slot>=mission worker 施工 PR，历史 #532/#534/#537/#555 双面同键）。
# 分支名不参与判定（task/ 前缀 PR 存在非前门工作流使用面，误纳即错入队）。
FRONTDOOR_TASK_ID_RE = re.compile(r"task_id=(?:gh-\d+-\d+|frontdoor-[\w-]+)")

# 人命刹车（P8-H3，老管线 escape hatch 单源迁移）：do-not-merge 精确名 +
# do-not-merge/ 通配前缀整族，大小写不敏感（老管线 ascii_downcase 同口径，
# #314 事故根因修复语义——「仅开 PR，不合并」wins over everything）。
DO_NOT_MERGE_LABEL_RE = re.compile(r"^do-not-merge(?:/|$)", re.IGNORECASE)

# doc-lane F4（人工合入 only，VAL-MERGE-001）：纯文档 PR 永不自动合并。
# board-sync workflow 零 checkout（单文件拉本模块），lane 谓词必须自包含于此；
# is_whitelisted 与 scripts/check_doc_lane.py 同名函数 AST 函数体逐节点一致
# （同步锁 tests/test_board_sync_workflow.py::TestDocLaneMergeSkip 锁定，
# docstring 亦须逐字一致——AST dump 含 docstring 节点），白名单口径单源=F1
# 判定器：根 *.md＋docs/**/*.md＋evidence/**/*.md，其余一律出局。判定只看
# 文件清单，不看标签/标题/分支名（VAL-LANE-002 防绕闸）。
LANE_VERDICT = "lane"
FULL_VERDICT = "full"

# 旁路红检结论集（P8-M7 裁定③留痕面）：completed 后的显式红结论。cancelled/
# skipped 不算红（中性收尾面）；判定面永远只看门表内（旁路红不阻合）。
RED_CONCLUSIONS: frozenset[str] = frozenset(
    {"failure", "timed_out", "startup_failure", "action_required"}
)
REVIEWER_MARKER_RE = re.compile(
    r"会签[：:]\s*@?([A-Za-z0-9-](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38})"
)
# 显式「会签：」冒号形态（尾部无可解析 login）才触发 fallback；裸「会签」
# 子串若带否定前缀（无/不需/免）则连 fallback 也不触发。
REVIEWER_EMPTY_TAIL_RE = re.compile(r"(?<!无)(?<!不需)(?<!免)会签[：:]\s*$", re.MULTILINE)
REVIEWER_NEGATED_RE = re.compile(r"(?:无|不需|免)会签")

# 超时/取消面词边界锚（P7-L3 收窄）：judge 侧 urlopen 超时形态
# <urlopen error timed out>；Actions/runner 收尾形态 The operation was
# canceled. / job canceled by …。锚=左侧非字母数字（行首/标点/空格）。
_TIMEOUT_ANCHORED_RE = re.compile(r"(?<![A-Za-z0-9_])(timed? ?out\b|timed out\b)", re.IGNORECASE)
_CANCELED_ANCHORED_RE = re.compile(r"(?<![A-Za-z0-9_])canceled\b\.?", re.IGNORECASE)

# ── 裁定格红线：映射产出过白名单闸 ────────────────────────────────────


def propose_rewrite(writes: list[dict[str, Any]], event: str) -> list[dict[str, Any]]:
    """写指令白名单闸：仅放行 (field, option) 双落白名单的指令。

    field 限 Status/Formal Dispatch 两事实格字段（字段名硬编码——新增可写
    字段须先过契约测试）。任意映射错误或未知枚举值在本入口被丢弃（双
    fail-closed）：调用方（workflow 步）拿到的写指令必然可安全落 GraphQL。
    """
    allowed_fields = {"Status", "Formal Dispatch"}
    return [
        w
        for w in writes
        if w.get("field") in allowed_fields
        and w.get("option") in WRITE_WHITELIST
        and bool(w.get("item_id"))
        and bool(event)
    ]


# ── R1 状态滚动：单事件映射 + 复合条件 ────────────────────────────────


def plan_transition(
    item: dict[str, Any], event: str = "issues.closed", merged: bool | None = None
) -> list[dict[str, Any]]:
    """计划行复合条件（工单全关 ∧ Linked PR 全合 → 待验收 + 已收口）。

    判定型防护：
    - pull_request.closed 未合（放弃/关闭）→ 零动作（merged=False 不补足）；
    - 已到待验收 → 零动作（幂等；已验收是验收方裁定格，绝不回退/覆写）；
    - 非 [计划] 行 → 不走本腿（工单行走 ticket_transition）。

    复合条件可由任一事件补足：最后一单工单 closed（issues.closed）或 Linked
    PR merged（pull_request.closed merged=True，工单先关 PR 后合的重评路径）。

    M4 FD 溯源闸（P7-M4）：Formal Dispatch=已收口 只许由验收方在计划行翻到
    Status=已验收时手动连带，机器翻法（工单全关∧PR 全合）到此止步于
    Status=待验收——「已收口」是收口事实（谁验的/何时验的），机器无从
    判定，翻就是替验收方签收。旧实现（待验收即连翻 FD=已收口）已废止，
    #543 误翻实例已回滚（P7-M4 回执）。Status=已验收 属裁定格，本函数
    照红线永不产出（返回 []），FD 同步动作由验收方手动落。
    """
    if event == "pull_request.closed" and merged is not True:
        return []
    if not item.get("is_plan_row"):
        return []
    if item.get("status") in {"待验收", "已验收", "已派", "已收口"}:
        return []
    if not (item.get("sub_issues_all_closed") and item.get("all_prs_merged")):
        return []
    # M4 FD 溯源闸：FD=已收口 永不自动翻（旧连翻对一并移除）——机器翻法
    # 终点=Status=待验收；FD 同步是验收方翻已验收时的手动连带动作。
    return [{"field": "Status", "option": "待验收", "item_id": item["item_id"]}]


def ticket_transition(
    item: dict[str, Any], event: str = "issues.closed", merged: bool | None = None
) -> list[dict[str, Any]]:
    """工单行单事件映射：closed → Status=已派单（滚动集 {未派单,施工中} 内）。

    待验收/已验收/已派/已收口/阻塞 → 零动作（白名单红线 + 幂等双保险）；
    PR 合并事件对工单行同样翻已派单（单 PR 刀的工单随合并即交回）。
    """
    if event == "pull_request.closed" and merged is not True:
        return []
    if item.get("is_plan_row"):
        return []
    if item.get("status") not in TICKET_ROLLING_STATUSES:
        return []
    writes = [
        {"field": "Status", "option": TICKET_DISPATCHED_TARGET, "item_id": item["item_id"]},
    ]
    return propose_rewrite(writes, event)


# ── R2① infra 签名分类与重跑判定（单源：判定+计数同函数）──────────────

# 母版板 ID（#31，裁定格母版——禁触。P7-L6 护栏：写入面代码化拦截）。
MASTER_PROJECT_ID = "PVT_kwHODy384c4BqfAx"


def infra_signatures_hit(message: str) -> list[str]:
    """签名扫描：返回命中的签名串（workflow 步注解留痕消费同一函数）。

    前缀签名=子串匹配（judge reason 形态是定长行首串，误命中面已由锚定
    收窄）；timeout/canceled=词边界锚定正则（P7-L3 收窄宽子串）。
    """
    hits: list[str] = []
    for sig in INFRA_SIGNATURES:
        if sig in message:
            hits.append(sig)
    if _TIMEOUT_ANCHORED_RE.search(message):
        hits.append("timeout")
    if _CANCELED_ANCHORED_RE.search(message):
        hits.append("canceled")
    return hits


def is_infra_failure(message: str) -> bool:
    """infra 失败判定（P7-L3：judge reason 串+词边界锚定，宽子串已收窄）。

    签名命中⇒True。判定型失败（断言红/边界红/模块缺失）无此形态⇒False。"""
    return bool(infra_signatures_hit(message))


def rerun_count_from_attempt(attempt: Any) -> int:
    """native attempt → 已重跑次数（P7-M3 计数读面单源）。

    rerun_count=attempt-1（0=首跑失败）；attempt 缺席/非正整数 fail-closed
    归 0——垃圾进料永不放大重跑额度（只少不多）。写面对应 board-sync.yml
    rerun 步 POST check-run summary 的 attempt=<n>（n=rerun_count+1）；
    读面 gh run view --json attempt 与写面同源（run attempt 本身即 GitHub
    持久化重跑轮次），check-run 注解降级为留痕面。
    """
    try:
        attempt_int = int(attempt)
    except (TypeError, ValueError):
        return 0
    if attempt_int < 1:
        return 0
    return attempt_int - 1


def should_rerun(*args: Any, **kwargs: Any) -> bool:
    """重跑判定单源（P7-M3）：is_infra ∧ 次数帽 RERUN_MAX。

    兼容两种调用形态（历史旧测/调用点先位置后关键字）：
      should_rerun(rerun_count, is_infra)               # 新形态（P7-M3 单源）
      should_rerun(rerun_count, is_infra, run_id=…)     # 新形态+留痕键
      should_rerun(run_id, key, rerun_count, is_infra)  # 旧形态（P7 前契约）
      should_rerun(run_id=…, key=…, rerun_count=…, is_infra=…)  # 旧形态全 kw
    形态判别=kwargs 带 run_id/key → 旧形态；args 首元非整型 → 旧形态位置
    调用；其余 → 新形态。rerun_count=当前 attempt 已重跑次数（0=首跑失败）；
    ≥RERUN_MAX 拒绝。轮次计数读面单源=rerun_count_from_attempt（native
    attempt-1，GitHub run 状态本身就是持久化计数）；进程级集合去重是死代码
    （workflow 每次重跑都是新进程，进程内集合永不命中）——
    已退场，本函数纯函数化：同入参同输出。run_id/key 不参与判定（注解留痕）。
    """
    if kwargs.get("run_id") or kwargs.get("key"):
        # 旧形态 kw 面：run_id/key 至少其一在 kwargs；剩余面（含 3 位置参数
        # should_rerun('R','k',0,is_infra=True) 混合形态）按旧序收拢
        if len(args) == 2:
            rerun_count, is_infra = args
        else:
            rerun_count = kwargs.get("rerun_count", 0)
            is_infra = kwargs.get("is_infra", False)
        run_id = kwargs.get("run_id", "")
        key = kwargs.get("key", "")
    elif len(args) >= 2 and isinstance(args[0], str) and isinstance(args[1], str):
        # 旧形态（P7 前契约）：位置或 kw 混合——run_id/key 恒字符串，
        # 新形态 rerun_count 恒数字（args 首元 str 即旧形态判别键）
        if len(args) == 4:
            run_id, key, rerun_count, is_infra = args
        elif len(args) == 3:
            run_id, key, rerun_count = args
            is_infra = kwargs.get("is_infra", False)
        else:
            run_id = args[0]
            key = args[1] if len(args) > 1 else ""
            rerun_count = kwargs.get("rerun_count", 0)
            is_infra = kwargs.get("is_infra", False)
    elif len(args) >= 2 and isinstance(args[0], str) and isinstance(args[1], bool):
        # 歧义面（should_rerun('R', True) 形态）——拒之，防误判
        raise TypeError(
            "ambiguous should_rerun call: string first arg with bool second arg; "
            f"got args={args!r} kwargs={sorted(kwargs)}"
        )
    else:
        if kwargs and "is_infra" not in kwargs:
            raise TypeError("should_rerun: is_infra is required")
        rerun_count = args[0] if args else kwargs.get("rerun_count", 0)
        is_infra = args[1] if len(args) > 1 else kwargs.get("is_infra", False)
        run_id = key = ""
    rerun_count = int(rerun_count or 0)  # 注解读面可能给字符串数字
    del run_id, key  # 注解留痕由调用方承载；判定面只认 infra+次数
    return bool(is_infra) and rerun_count < RERUN_MAX


# ── R2② 三门绿直合判定 + 同名 check 取最新（P7-M1/M2 单源）───────────


def latest_check_per_name(
    check_runs: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """同名 check 取最新实例（quality_gate_judge._latest_by_name 同型，
    病单 M1：旧 jq 投影丢 id 致 sort_by(.id) 失效——旧绿误合/旧红误堵）。

    语义对齐 judge：
    - 每名分桶后，任一在跑实例（status != completed）→ 该名判「未稳」
      （取 max id 的在跑实例回传）；
    - 全 completed 且存在非 cancelled 实例 → 取 max(id)（id 单调=最新）；
    - 只剩 cancelled 残例 → 回传 cancelled（读者面判非绿，不静默放行）。
    A2'-a 绿龄锚面：回传实例携带 ``completed_at``（实例原文；在跑实例为
    None）——绿龄主锚取最后必过门最新实例完成时刻的最大值（工单 MJA2-8）。
    """
    by_name: dict[str, list[dict[str, Any]]] = {}
    for run in check_runs:
        name = run.get("name")
        if not isinstance(name, str):
            continue
        by_name.setdefault(name, []).append(run)

    latest: dict[str, dict[str, Any]] = {}
    for name, runs in by_name.items():
        pending = [r for r in runs if r.get("status") != "completed"]
        if pending:
            pick = max(pending, key=lambda r: int(r.get("id") or 0))
            latest[name] = {
                "status": pick.get("status") or "pending",
                "conclusion": pick.get("conclusion"),
                "id": pick.get("id"),
                "completed_at": pick.get("completed_at"),
            }
            continue
        completed = [
            r
            for r in runs
            if r.get("status") == "completed" and r.get("conclusion") not in (None, "cancelled")
        ]
        if completed:
            pick = max(completed, key=lambda r: int(r.get("id") or 0))
            latest[name] = {
                "status": "completed",
                "conclusion": pick.get("conclusion"),
                "id": pick.get("id"),
                "completed_at": pick.get("completed_at"),
            }
            continue
        if runs:
            pick = max(runs, key=lambda r: int(r.get("id") or 0))
            latest[name] = {
                "status": pick.get("status") or "completed",
                "conclusion": pick.get("conclusion") or "cancelled",
                "id": pick.get("id"),
                "completed_at": pick.get("completed_at"),
            }
    return latest


def has_do_not_merge(labels: Any) -> bool:
    """急停标签命中（P8-H3 单源）：labels 含 do-not-merge（含 do-not-merge/*
    通配前缀，大小写不敏感）→ True——直合与重跑两腿均 skip。

    对齐老管线 auto-merge-pipeline.yml「do-not-merge label wins over everything
    (escape hatch)」口径（#314 事故根因修复）。消费面两种形态均可：
    - gh pr view --json labels 原生（[{"name": "..."}]）
    - 裸字符串数组（["do-not-merge"]）
    形状异常（None/标量/无 name 对象）兜底不命中——不放大为急停（与老管线
    label_names 兜底 [] 一致；急停误放行由三门零红铁律 fail-closed 兜底，
    急停误命中堵合的风险面则不引入）。
    """
    if not isinstance(labels, (list, tuple)):
        return False
    for label in labels:
        name = label.get("name") if isinstance(label, dict) else label
        if isinstance(name, str) and DO_NOT_MERGE_LABEL_RE.match(name):
            return True
    return False


def is_whitelisted(path: str) -> bool:
    """单路径白名单判定：根 *.md ＋ docs/**/*.md ＋ evidence/**/*.md。"""
    p = PurePosixPath(path)
    parts = p.parts
    if not parts:
        return False
    if len(parts) == 1:
        return p.suffix == ".md"
    if parts[0] in ("docs", "evidence"):
        return p.suffix == ".md"
    return False


def adjudicate_lane_files(files: Any) -> str:
    """doc-lane 三态判定（gh pr view --json files 清单 → lane/full）。

    与 check_doc_lane.adjudicate 同判定（同步锁行为面双拍）：空清单/取不到
    （None）/任一白名单外文件/无法证明两端在白名单的 rename（RENAMED/
    CHANGE_TYPE_UNSPECIFIED 载体缺旧路径）→ fail-closed full。
    判定只看清单本身，不看标签/标题/分支名。
    """
    if files is None:
        return FULL_VERDICT
    entries: list[tuple[str, str | None]] = []
    for item in files:
        if isinstance(item, dict):
            path = item.get("path")
            if not isinstance(path, str) or not path:
                return FULL_VERDICT
            entries.append((path, item.get("changeType")))
        elif isinstance(item, str):
            if not item:
                return FULL_VERDICT
            entries.append((item, None))
        else:
            return FULL_VERDICT
    if not entries:
        return FULL_VERDICT
    for path, change_type in entries:
        if change_type in ("RENAMED", "CHANGE_TYPE_UNSPECIFIED"):
            # 载体缺旧路径：无法核对白名单出侧 → fail-closed
            return FULL_VERDICT
        if not is_whitelisted(path):
            return FULL_VERDICT
    return LANE_VERDICT


def is_lane_pr_files(files: Any) -> bool:
    """lane PR 谓词：文件清单恰判 lane → True（合并腿 skip 输入面）。"""
    return adjudicate_lane_files(files) == LANE_VERDICT


def parse_brake_labels(raw: Any) -> list[Any]:
    """刹车取数面守卫：原始取数串 → labels 列表（垃圾兜底 []，不放大急停）。

    背景（P7-M4 探针活体，三连红实证 run 42444538737/42444509525/42444445371；
    批4 移交面同源 run 42426600282/42426690025/42426883480；P8-WR-LEG-NOISE
    同根因先行修复在 #578——本函数与其收敛同形，两 PR 合并时 git 取同文无
    冲突）：rerun 步刹车取数 ``gh api graphql … --jq … || echo '[]'``
    在 API 抖动窗半途失败（已吐部分输出再非零退出）时，「垃圾输出+[]」拼
    进同一变量，消费面裸 ``json.loads`` 抛 ``JSONDecodeError: Extra data``
    整步红——重跑腿自爆，infra 故障无人补跑。
    守卫语义：合法 JSON 数组原样解析；空/空白/null/非 JSON/拼接垃圾 → []。
    兜底=「刹车不参与判定」（labels 缺失既有口径同向），急停判定仍单源
    has_do_not_merge——守卫只换取数面进料清洁度，不改急停语义。
    """
    if isinstance(raw, (list, tuple)):
        return list(raw)
    if not isinstance(raw, str):
        return []
    text = raw.strip()
    if not text or text == "null":
        return []
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def should_auto_merge(
    is_frontdoor_pr: bool,
    gates: dict[str, str | None],
    merged: bool,
    labels: Any = None,
    required_gates: tuple[str, ...] | list[str] | None = None,
    files: Any = None,
) -> bool:
    """直合门判定单源（P7-M2）：前门链 PR ∧ 放行门（required_gates，缺省
    保持 P7 双门历史面）全绿 ∧ 未合并 ∧ 无急停标签（P8-H3 labels 面，缺省
    None=老调用面刹车不参与判定）。

    doc-lane F4（VAL-MERGE-001）：files 非 None 且恰判 lane → False（先于
    门判，与 do-not-merge 同层级——lane PR 人工合入 only，永不自动合并）。
    缺省 None＝老调用面语义比特级不变（零回归锚）；files 形状 fail-closed
    回 full 的清单不触发本谓词（跳过面不放大）。

    P8-M7 裁定：放行标准单源=ruleset——required_gates 由 workflow 步运行时
    经 ruleset_gates_projection 从 ruleset API 投影喂入（ruleset 加门自动
    跟随，本函数零代码）；缺省 None 仅承载 P7 既有测试/调用面（两门字面），
    生产路径恒带投影面。

    gates 传 latest_check_per_name 产出（name → {status, conclusion, ...} 或
    name → conclusion 直传均可——取值面统一走 conclusion）；门面=
    required_gates 逐门判定；缺失/pending/failure 一律非绿（零红铁律
    fail-closed）。急停标签（do-not-merge 含通配族）命中即 False，优先级
    高于门面绿判——label wins over everything（P8-H3 escape hatch）。
    判定语义=门绿直合（BOARD_TOKEN squash），enable auto-merge 入队面在本仓
    token 面四轮 403 实证不可达（rm-r4 定版）。"""
    if has_do_not_merge(labels):
        return False
    if files is not None and is_lane_pr_files(files):
        return False
    if not is_frontdoor_pr or merged:
        return False
    if required_gates is None:
        required_gates = ("quality-gate", "substrate-gate-suite")
    return all(
        (isinstance(state := gates.get(g), dict) and state.get("conclusion") == "success")
        or gates.get(g) == "success"
        for g in required_gates
    )


def ruleset_gates_projection(
    required_status_checks: list[dict[str, Any]] | list[str] | None,
) -> tuple[str, ...]:
    """ruleset API required_status_checks → 放行门表投影（P8-M7 单源面）。

    形态（rulesets/{id} .rules[] 中 type=required_status_checks 节点的
    .parameters.required_status_checks）：
    - [{"context": "quality-gate"}, ...]（原生 API）
    - ["quality-gate", ...]（裸字符串，契约/重放便利面）
    投影=保序去重 context 字面；非法形态/空表 → 空元组（消费面 fail-closed：
    门表不可判 ⇒ 不直合，不静默放行）。
    """
    if not isinstance(required_status_checks, list):
        return ()
    gates: list[str] = []
    for item in required_status_checks:
        if isinstance(item, dict):
            context = item.get("context")
        else:
            context = item
        if isinstance(context, str) and context.strip() and context not in gates:
            gates.append(context)
    return tuple(gates)


def bypass_red_checks(
    check_runs: list[dict[str, Any]],
    required_gates: tuple[str, ...] | list[str],
    latest: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """旁路红检点名（P8-M7 裁定③）：门表外 check 的最新红实例清单。

    latest_check_per_name 投影后逐名判定：名不在 required_gates（旁路面）∧
    最新实例 conclusion ∈ RED_CONCLUSIONS（failure/timed_out/startup_failure/
    action_required）→ 记入返回。旁路红不阻合（裁定①现语义锁定），但直合时
    由 workflow 步把本清单写进合并日志留痕（裁决口径：不进判定，只进日志）。

    latest=调用方已算的同名取最新投影（R2② 单步 ENQUEUE 路径复用判门腿
    已算的 latest，省一次 O(checks) 遍历）；缺省 None 时函数自算（独立
    调用面/测试面行为不变）。
    """
    if latest is None:
        latest = latest_check_per_name(check_runs)
    gate_names = set(required_gates)  # 旁路面=门表外（droid-review 红检等）
    bypass: list[dict[str, Any]] = []
    for name, state in latest.items():
        if name in gate_names:
            continue
        conclusion = state.get("conclusion") if isinstance(state, dict) else None
        if conclusion in RED_CONCLUSIONS:
            bypass.append(
                {
                    "name": name,
                    "conclusion": conclusion,
                    "id": state.get("id") if isinstance(state, dict) else None,
                }
            )
    return bypass


def direct_merge_bypass_report(
    check_runs: list[dict[str, Any]],
    required_gates: tuple[str, ...] | list[str],
    latest: dict[str, dict[str, Any]] | None = None,
) -> str:
    """直合合并日志的旁路红检留痕行（P8-M7 裁定③）。

    有旁路红 → 「P8-M7 旁路红检留痕（不阻合，按裁定）：name(conclusion), …」；
    无旁路红 → 「P8-M7 旁路红检留痕：门表外零红实例」。workflow 步在 gh pr
    merge 成功路径前置本行（echo 进合并日志留痕）。

    latest 语义同 bypass_red_checks（调用方已算投影直传，缺省自算）。
    """
    bypass = bypass_red_checks(check_runs, required_gates, latest)
    if bypass:
        joined = ", ".join(f"{b['name']}({b['conclusion']})" for b in bypass)
        return f"P8-M7 旁路红检留痕（不阻合，按裁定）：{joined}"
    return "P8-M7 旁路红检留痕：门表外零红实例"


def gate_states_from_latest(
    latest: dict[str, dict[str, Any]], gates: tuple[str, ...] | list[str]
) -> dict[str, str | None]:
    """latest_check_per_name 产出 → {gate: conclusion}（should_auto_merge 消费面）。

    门表实参=运行时投影（ruleset_gates_projection 产出）；不再有模块级缺省
    门表快照（P8-M7 单源=ruleset）。"""
    out: dict[str, str | None] = {}
    for gate in gates:
        state = latest.get(gate)
        out[gate] = state.get("conclusion") if isinstance(state, dict) else None
    return out


# ── R2③ 前门 PR 分类 + 会签解析 ─────────────────────────────────────


def is_frontdoor_pr(body: str, actor: dict[str, Any], base: str) -> bool:
    """前门链 PR 分类：白名单成员 ∧ body 带 task_id= 键（双条件同时成立）。

    task_id 键=前门派发（gh-<issue>-<comment>）与 mission worker 施工 PR
    （frontdoor-<slot>）共用键——本 PR 链才有 auto-merge/reviewer 三件语义；
    普通分支 chore PR（即使 OWNER 所开）不是前门链。is_bot 一票否决。
    """
    if not isinstance(body, str) or not isinstance(actor, dict) or not isinstance(base, str):
        return False
    if actor.get("is_bot"):
        return False
    association = str(actor.get("author_association", "NONE")).upper()
    if association not in ACTOR_ASSOCIATION_ALLOWLIST:
        return False
    return bool(FRONTDOOR_TASK_ID_RE.search(body))


def parse_reviewers(body: str) -> tuple[str, ...]:
    """工单正文会签解析：「会签：<login>」→ reviewer 名单（去重保序）。

    一期 fallback：显式冒号形态「会签：」尾部无可解析 login →
    (REVIEWER_FALLBACK,)；裸「会签」子串（否定句/无标记正文）→ 空名单。
    """
    if not isinstance(body, str):
        return ()
    reviewers: list[str] = []
    for match in REVIEWER_MARKER_RE.finditer(body):
        login = match.group(1)
        if login and login not in reviewers:
            reviewers.append(login)
    if reviewers:
        return tuple(reviewers)
    if REVIEWER_NEGATED_RE.search(body):
        return ()
    if REVIEWER_EMPTY_TAIL_RE.search(body):
        return (REVIEWER_FALLBACK,)
    return ()


# ── P7-L6 护栏：母版禁触代码化 + 钉死 ID live 对照 ────────────────────


def guard_master_project(write: dict[str, Any]) -> bool:
    """母版禁触护栏（裁定格红线代码化）：写入指令目标 projectId=母版 → 拒。

    R1 写路径逐条过本闸（workflow 步消费面）；project_id 缺省视为非母版
    （写指令由 workflow 步组装时必然携带板 ID——缺字段在 propose_rewrite/
    workflow 侧已有闸）。母版整板禁写（不分字段/选项）。"""
    project_id = write.get("project_id")
    if project_id == MASTER_PROJECT_ID:
        raise ValueError(
            f"母版禁触：目标 projectId={project_id} 是母版 #31（裁定格母版，"
            "board-sync 只写重构板）——写入被护栏拦截"
        )
    return True


def verify_board_constants(
    live_options: dict[str, dict[str, list[str]]],
    pinned: dict[str, str],
) -> list[str]:
    """钉死 ID live 对照（P7-L6）：pinned 选项 ID 逐一对照 live 板枚举。

    live_options 形态：{字段名: {选项名: [live 选项 ID, ...]}}（live 枚举
    原样）；pinned 形态：{"字段名|选项名": "<钉死 ID>", ...}。返回失配清单
    （空=全对齐）；非空=workflow 启动步红腿退出（fail-closed，防静默错写）。
    """
    mismatches: list[str] = []
    for key, pinned_id in pinned.items():
        field, _, option = key.partition("|")
        live_ids = live_options.get(field, {}).get(option)
        if not live_ids:
            mismatches.append(f"{key}: live 板无此字段/选项（ID 失效或板重建）")
        elif pinned_id not in live_ids:
            mismatches.append(f"{key}: pinned={pinned_id} 不在 live 枚举 {live_ids}")
    return mismatches


# ── P9 自愈链（#570 直合 403 销账链）：检测/聚合/立单纯函数 ─────────────


def detect_stale_green_prs(
    candidates: list[Any],
    required_gates: tuple[str, ...] | list[str] | None = None,
) -> list[dict[str, Any]]:
    """「绿 PR 久不合」三要素检测（VAL-P9-HEAL 首段，首批活体=#574-#579）。

    candidates 每项=步内富集的一条 PR 现场帧（board-sync-tick 自愈腿组装）：
      {number, body, head_ref_name?, mergeStateStatus, gates,
       updated_at?, now?}
    gates=latest_check_per_name/gate_states_from_latest 同型产出
    （{gate: conclusion}）。

    三要素（裁决口径：全 checks 绿 + mergeStateStatus CLEAN + 滞留时距在案）：
    1. 直合候选（is_frontdoor_pr 单源复用；head_ref_name 兜底：body 判否时
       分支名 task/ 前缀补判——活体实证 #578/#579 body 无 task_id= 键而分支
       在直合队列，误排除即漏报）；
    2. 直合门全绿（should_auto_merge 同判定；required_gates=workflow 步 ruleset
       投影喂入，A1'-d 单源；缺省 None 落 should_auto_merge 双门缺省，空门表
       fail-closed 零命中——门表不可判不报绿）；
    3. mergeStateStatus == CLEAN（branch protection 判可直合）。
    时距证据面（A2'-a 绿龄锚，工单 MJA2-8）：命中条目携带
    ``green_age_seconds``——主锚=最后必过门 check 最新实例 completed_at 的
    最大值（候选帧组装面注入 ``gate_completed_at`` 字段）；缺失/垃圾回退
    ``now - updated_at`` 旧锚（现行语义保留）；两锚皆缺 → 绿龄自取数时刻
    起算=0，不阻断命中判定。已知盲区（v3 §3 裁定点 3' 管辖）：转绿那一帧
    绿龄≈0，命中要等下一帧触发。

    判定面零 IO：候选帧由步内 gh 取数组装，垃圾帧（非 dict/缺键）兜底跳过
    不放大（检测器炸红=卡点信号被自爆淹没，违背链路设计）。
    """
    if required_gates is not None and not tuple(required_gates):
        return []
    hits: list[dict[str, Any]] = []
    for cand in candidates if isinstance(candidates, list) else []:
        if not isinstance(cand, dict):
            continue
        number = cand.get("number")
        if not isinstance(number, int):
            continue
        body = cand.get("body")
        if not isinstance(body, str):
            continue
        actor = {"login": "", "author_association": "OWNER", "is_bot": False}
        if not is_frontdoor_pr(body, actor, ""):
            head_ref = cand.get("head_ref_name")
            if not (isinstance(head_ref, str) and head_ref.startswith("task/")):
                continue
        gates = cand.get("gates")
        if not isinstance(gates, dict):
            continue
        if not should_auto_merge(
            True,
            gates,
            merged=False,
            labels=[],
            required_gates=required_gates,
            files=cand.get("files"),
        ):
            continue
        if cand.get("mergeStateStatus") != "CLEAN":
            continue
        green_age = 0
        now = cand.get("now")
        gate_completed_at = cand.get("gate_completed_at")
        primary_anchor_hit = False
        if isinstance(gate_completed_at, str) and isinstance(now, str):
            try:
                delta = datetime.fromisoformat(now.replace("Z", "+00:00")) - datetime.fromisoformat(
                    gate_completed_at.replace("Z", "+00:00")
                )
                green_age = max(int(delta.total_seconds()), 0)
                primary_anchor_hit = True
            except (ValueError, TypeError):
                green_age = 0
        if not primary_anchor_hit:
            # 回退=updated_at 旧锚（A2'-a：主锚缺失/垃圾帧保留现行语义）
            updated_at = cand.get("updated_at")
            if isinstance(updated_at, str) and isinstance(now, str):
                try:
                    delta = datetime.fromisoformat(
                        now.replace("Z", "+00:00")
                    ) - datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
                    green_age = max(int(delta.total_seconds()), 0)
                except (ValueError, TypeError):
                    green_age = 0
        hits.append(
            {
                "pr": number,
                "mergeStateStatus": cand.get("mergeStateStatus"),
                "green_age_seconds": green_age,
            }
        )
    return hits


def dedupe_stale_pr_signals(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """风暴聚合：同一 PR 反复 403 红 run → 单卡点信号（VAL-P9-HEAL 防单据风暴）。

    风暴实证（2026-11-08 03:47-04:22Z）：每 QG/CI 完成 event 触发一轮直合
    尝试→403→红 run，十二连红无冷却无聚合。聚合键=PR 号：entries 每项=一条
    红样本（或无 run 归属的裸命中——``run_id`` 为 None 时只计命中不计红轮），
    同 PR 多轮红 run 归并为一条信号（``runs`` 全量留证不丢证据面），不同 PR
    各自成信号。

    携带面：``run_count``（红轮次=run_id 非空样本数）/ ``last_run_id``（最新
    403 证据引用）/ ``green_age_seconds``（样本最大——反复红不重置滞留时距，
    久滞留判定不漂移）。形状异常条目兜底跳过。
    """
    if not isinstance(entries, list):
        return []
    order: list[int] = []
    by_pr: dict[int, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        pr = entry.get("pr")
        if not isinstance(pr, int):
            continue
        slot = by_pr.get(pr)
        if slot is None:
            slot = {
                "pr": pr,
                "runs": [],
                "run_count": 0,
                "last_run_id": None,
                "green_age_seconds": 0,
            }
            by_pr[pr] = slot
            order.append(pr)
        run_id = entry.get("run_id")
        if isinstance(run_id, int):
            slot["runs"].append(entry)
            slot["run_count"] += 1
            slot["last_run_id"] = max(slot["last_run_id"] or 0, run_id)
        age = entry.get("green_age_seconds")
        if isinstance(age, int):
            slot["green_age_seconds"] = max(slot["green_age_seconds"], age)
    return [by_pr[pr] for pr in order]


# 自愈哨兵标签（幂等立单键：带此标签的开放 issue 存在 → 不再开新单）。
SELFHEAL_SENTINEL_LABEL = "self-heal"

# 「久不合」滞留阈值（三要素之时距面，秒；env SELFHEAL_STALE_SECONDS 可覆盖
# ——tick 步注入。默认 1h：风暴实证里红 run 密度分钟级，阈值取保守慢面）。
SELFHEAL_STALE_THRESHOLD_SECONDS = 3600

# 403 原文（run 42446536349 等 12 连红逐字面）——立单体证据引用面。
SELFHEAL_403_VERBATIM = "Resource not accessible by integration (HTTP 403)"

# 幂等立单标记（body 内嵌当前信号 PR 集——tick 幂等面：集合未变不重复写单）。
SELFHEAL_ISSUE_MARKER_PREFIX = "<!-- selfheal-prs:"


def _normalize_signals(signals: Any) -> list[dict[str, Any]]:
    """立单构造入参归一：单信号 dict → [dict]；list 原样（形状异常→[]）。"""
    if isinstance(signals, dict):
        return [signals]
    if isinstance(signals, list):
        return [s for s in signals if isinstance(s, dict)]
    return []


def selfheal_issue_marker(prs: list[int]) -> str:
    """幂等标记构造：``<!-- selfheal-prs:574,575 -->``（升序去重）。"""
    return f"{SELFHEAL_ISSUE_MARKER_PREFIX}{','.join(str(p) for p in sorted(set(prs)))} -->"


def parse_selfheal_marker(body: str) -> list[int]:
    """幂等标记解析：body → 既有信号 PR 集（无标记/垃圾 → []）。"""
    if not isinstance(body, str):
        return []
    match = re.search(re.escape(SELFHEAL_ISSUE_MARKER_PREFIX) + r"([0-9,]*) ?-->", body)
    if not match:
        return []
    out: list[int] = []
    for piece in match.group(1).split(","):
        if piece.isdigit():
            out.append(int(piece))
    return out


def build_selfheal_issue_title(signals: Any) -> str:
    """自愈立单标题（单信号点名 PR 号；多信号归并为单张——同根因一份批准面）。"""
    sigs = _normalize_signals(signals)
    if not sigs:
        return "[自愈链] 直合 403 卡点（信号面为空）"
    if len(sigs) == 1:
        return f"[自愈链] 绿 PR 直合 403 卡点：#{sigs[0].get('pr')} 直合腿合并被拒（补权规格呈批）"
    pr_list = " ".join(f"#{s.get('pr')}" for s in sigs)
    return (
        f"[自愈链] board-sync 直合 403：绿 PR 久不合 ×{len(sigs)}"
        f"（{pr_list}——补权规格呈大哥一键批准）"
    )


# ── MERGE-F-05/F-09（RUL-P8-C 重开施工 2026-12-04）：判定管道单源＋归因预聚合 ──

# 时窗归因窗口（detect/selfheal 双 heredoc 同值字面随抽体单源至此）。
# 语义=命中 PR 头 check 完成（或在跑启动）后 0..6.5 分钟内的红 run 归该
# PR（首班活体滞后中位数 6s/最大 402s/护栏 90s 内 11/12 全含——6.5 分钟
# 窗降噪限漂移，出窗红轮不计）。
RED_RUN_WINDOW = timedelta(minutes=6, seconds=30)


def _parse_run_timestamp(raw: Any) -> datetime | None:
    """run 时间字段解析（``%Y-%m-%dT%H:%M:%SZ`` UTC；垃圾帧 → None）。

    detect/selfheal 双 heredoc 内 ``_parse_t`` 的单源化本体——垃圾输入
    （缺字段/非串/格式漂移）兜底 None 不放大（判定面零 IO 红线）。"""
    try:
        return datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return None


def _in_window(t: datetime, red_t: datetime) -> bool:
    """触发时刻→红 run 时窗判定（窗口常量单源；noop 包装供计数桩插桩）。"""
    return t <= red_t <= t + RED_RUN_WINDOW


def _attribute_by_window(
    red_t: datetime,
    triggers: dict[int, list[datetime]],
    hit_ids: set[int] | frozenset[int],
) -> list[int]:
    """③路时窗配对（MERGE-F-09 预聚合）：每 pr 排序索引＋bisect 最近前驱，
    跨 pr 全局最小 lag（修前逐对扫描判据逐位保留）。

    与修前逐对扫描（``for pr in triggers: for t in times:``）的等价面：
    - 每 pr 最优候选=最后一个 ≤ red_t 的触发时刻（更大 t ⇒ 更小 lag，
      且窗口右界 ``red_t <= t + W`` 下界约束由 bisect 前驱段一并承载：
      若最大合法 t 出窗则该 pr 无任何窗内时刻）——bisect 单点定位代替
      逐 t 扫描；
    - 全局判据不变——``lag < best_lag`` 严格小于，pr 按 triggers 插入序
      遍历（dict 序），并列最小 lag 首插入者胜（「首最小」tie-break
      逐位保留）。

    复杂度：单红查询 O(P×(T log T) + P)（生产 triggers 值已排序，退化
    O(P×T)）——修前 O(P×T)/红且每对都做窗口比较；本实现 ``_in_window``
    求值面（比较计数桩插桩点）收缩到 ≤P/红。"""
    best, best_lag = None, None
    for pr_num, times in triggers.items():
        if pr_num not in hit_ids or not times:
            continue
        ts = sorted(times)
        # 最近前驱=最后一个 ≤ red_t（bisect_right：t == red_t 也是窗内
        # 合法候选——lag=0，修前 ``t <= red_t`` 闭区间判定保留）。
        j = bisect_right(ts, red_t) - 1
        if j < 0:
            continue
        t_pred = ts[j]
        if _in_window(t_pred, red_t):
            lag = (red_t - t_pred).total_seconds()
            if best_lag is None or lag < best_lag:
                best, best_lag = pr_num, lag
    return [best] if best else []


def attribute_red_runs(
    red_pr: list[dict[str, Any]],
    red_wr: list[dict[str, Any]],
    triggers: dict[int, list[datetime]],
    hit_ids: set[int] | frozenset[int],
    sha_by_pr: dict[str, int],
) -> dict[int, list[int]]:
    """红样本归因单源（detect/selfheal 双块抽体；MERGE-F-09 预聚合版）。

    三路语义逐位保留（修前双 heredoc 内联环回放对拍锁在
    tests/test_merge_f05f09_characterization.py）：
    ① PR 腿红 run → ``prs``（pull_requests[] 结构化关联）按原序过滤
    命中候选集；
    ② wr 腿红 run head_sha=某 PR 头 → SHA 关联（命中候选集才归）；
    ③ 其余（wr 腿 main-tip 常态）→ 时窗配对 _attribute_by_window。

    形状异常（缺 id/created_at 垃圾帧）跳过不放大；复杂度：修前
    O(P×R×T) 逐对扫描 → O(R×P log T) 预聚合索引面。"""
    run_ids: dict[int, list[int]] = {}
    for run in red_pr + red_wr:
        rid = run.get("id")
        red_t = _parse_run_timestamp(run.get("created_at"))
        if rid is None or red_t is None:
            continue
        if run.get("prs"):
            attributed = [p for p in run["prs"] if p in hit_ids]
        elif run.get("head_sha") in sha_by_pr:
            pr_num = sha_by_pr[run["head_sha"]]
            attributed = [pr_num] if pr_num in hit_ids else []
        else:
            attributed = _attribute_by_window(red_t, triggers, hit_ids)
        for p in attributed:
            run_ids.setdefault(p, []).append(rid)
    return run_ids


def stale_green_probe(
    open_prs: list[Any],
    runs_by_idx: list[Any],
    red_pr: list[Any],
    red_wr: list[Any],
    threshold: int,
    required: tuple[str, ...] | list[str],
    now: datetime,
    *,
    ticket_path: str | None = None,
    summary_line: str | None = None,
) -> dict[str, Any]:
    """自愈链检测探针单源（MERGE-F-05 抽体）：detect/selfheal 双 heredoc
    的判定管道收敛至此——步内壳只留取数面（gh 并发池）与 stdout/ticket
    落盘两行消费（双壳 AST 同构锁在特征化测试）。

    管道段（与修前双 heredoc 逐行对应，判词面契约零变化）：
    投影空留痕（stderr＋detect 步 summary，经 ``env`` 参通路）→ 候选帧
    富集（per-gate 最新实例/绿龄锚素材/触发时窗素材）→
    detect_stale_green_prs 三要素检测＋阈值过滤 → attribute_red_runs
    三路红样本归因 → dedupe_stale_pr_signals 风暴聚合 → 立单三件构造
    （title/body/marker）。

    IO 契约：本函数只写 ``ticket_path``（有信号帧）与 GITHUB_STEP_SUMMARY
    （投影空帧且 ``summary_line`` 非空且 runner 默认路径在场时 append——
    detect-only 面经步骤 env ``BOARD_SYNC_SUMMARY_LINE`` 参通路承载）两处
    调用方显式给定面；测试传两参缺省 None 走只读契约。返回 dict：
    hits/signals/now 恒有；title/body/marker 仅有信号帧携带——壳按
    「零信号不落 ticket」消费（修前 sys.exit(0) 语义同构）。"""
    prs = open_prs if isinstance(open_prs, list) else []
    now_iso = now.isoformat().replace("+00:00", "Z")
    if not required:
        ruleset_ref = os.environ.get("RULESET_ID", "")
        print(
            f"投影空=ruleset 供给损坏（ruleset {ruleset_ref} 零门）——步绿留痕（处置随呈批面）",
            file=sys.stderr,
        )
        summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_line and summary_path:
            with open(summary_path, "a", encoding="utf-8") as fh:
                fh.write(summary_line + "\n")

    candidates: list[dict[str, Any]] = []
    sha_by_pr: dict[str, int] = {}
    triggers: dict[int, list[datetime]] = {}
    for pr, runs in zip(prs, runs_by_idx):
        # A2'-a 绿龄锚素材（工单 MJA2-8）：per-gate 最新实例 completed_at
        # 的 map-max=最后必过门完成时刻（检测器主锚 gate_completed_at；
        # completed_at 缺失/垃圾的门不计入——任一必过门无完成时刻则整帧
        # 回退 updated_at 旧锚，缺门完成时刻≠门绿判定，此处只取数）。
        completed_map = latest_check_per_name(runs)
        gates = gate_states_from_latest(completed_map, required)
        gate_completed_times = [
            g.get("completed_at")
            for name, g in completed_map.items()
            if name in required and isinstance(g, dict)
        ]
        gate_completed_at = (
            max(t for t in gate_completed_times if t)
            if gate_completed_times and all(gate_completed_times)
            else None
        )
        candidates.append(
            {
                "number": pr["number"],
                "body": pr.get("body") or "",
                "head_ref_name": pr.get("headRefName") or "",
                "mergeStateStatus": pr.get("mergeStateStatus"),
                "gates": gates,
                "updated_at": pr.get("updatedAt"),
                "gate_completed_at": gate_completed_at,
                "now": now_iso,
                "files": pr.get("files"),
            }
        )
        sha_by_pr[pr["headRefOid"]] = pr["number"]
        # 触发时窗素材：该 PR 头上全部 check 完成+在跑启动时刻（完成
        # /在跑均是 wr 链触发源——直合尝试随每次完成/启动 event 发出；
        # completed_at 空的在跑实例取 started_at 兜底）
        triggers[pr["number"]] = sorted(
            filter(
                None,
                (
                    _parse_run_timestamp(r.get("completed_at"))
                    or _parse_run_timestamp(r.get("started_at"))
                    for r in runs
                ),
            )
        )
    hits = [
        h
        for h in detect_stale_green_prs(candidates, required_gates=required)
        if h.get("green_age_seconds", 0) >= threshold
    ]
    hit_ids = {h["pr"] for h in hits}
    # 红样本归因（零日志解析；归因三路注释真源=attribute_red_runs docstring，
    # 双步同语义面单源——出窗红轮不计）。
    run_ids = attribute_red_runs(red_pr, red_wr, triggers, hit_ids, sha_by_pr)
    signals = []
    for h in hits:
        # 聚合入参=样本面（dedupe 单源语义）：命中本体=bloom 进位（无
        # run_id → 只入信号不计红轮）；红 run 逐条入（run_id → 计入
        # run_count/取最新为 last_run_id）。
        signals.append({"pr": h["pr"], "green_age_seconds": h.get("green_age_seconds", 0)})
        for rid in run_ids.get(h["pr"], []):
            signals.append(
                {"pr": h["pr"], "run_id": rid, "green_age_seconds": h.get("green_age_seconds", 0)}
            )
    merged = dedupe_stale_pr_signals(signals)
    out: dict[str, Any] = {"hits": hits, "signals": merged, "now": now_iso}
    if merged:
        out["title"] = build_selfheal_issue_title(merged)
        out["body"] = build_selfheal_issue_body(merged)
        out["marker"] = selfheal_issue_marker([s["pr"] for s in merged])
        if ticket_path:
            with open(ticket_path, "w", encoding="utf-8") as fh:
                json.dump(
                    {"title": out["title"], "body": out["body"], "marker": out["marker"]},
                    fh,
                    ensure_ascii=False,
                )
    return out


# ── BS403（直合腿 403 根治 2026-11-09）：事件腿失败自动立卡＋计数升级 ──

# 步内重试常量（m2 ①单源锚——workflow gh_retry 壳引用同值；契约锁两侧一致）。
# 上限 4 次（首跳+3 重试）；退避 2/8/32s（指数级，单次瞬态 403 不杀步骤——
# run 42570645328 家族 16 例单发即死形态根治面）。
GH_RETRY_MAX_ATTEMPTS = 4
GH_RETRY_BACKOFF_SCHEDULE: tuple[int, ...] = (2, 8, 32)

# 可重试失败签名（403 含 Resource not accessible 文案——瞬态帧经重试消化；
# 429/HTTP 5xx/网络串同族；422/404/判定型面=参数/权限定值失败，重试不修复，
# 立即红腿——零放大）。
GH_RETRYABLE_PATTERNS: tuple[str, ...] = (
    "HTTP 403",
    "Resource not accessible by integration",
    "HTTP 429",
    "HTTP 5",
    "network error",
    "RemoteDisconnected",
    "ConnectionReset",
    "timed out",
    "connection refused",
)


def gh_retry_should_retry(stderr_tail: str) -> bool:
    """重试判类（纯面）：stderr 尾段命中可重试签名 → True；否则立即失败。"""
    if not isinstance(stderr_tail, str) or not stderr_tail:
        return False
    return any(sig in stderr_tail for sig in GH_RETRYABLE_PATTERNS)


def backoff_sleep(attempt: int) -> int:
    """退避时长轮转（纯面）：attempt 从 1 起；耗尽帧（≥上限）=非法入参
    （ValueError——壳在上限帧终止不调此函数，调了即契约违例暴露）。"""
    if not isinstance(attempt, int) or attempt < 1 or attempt > GH_RETRY_MAX_ATTEMPTS - 1:
        raise ValueError(f"backoff attempt out of range: {attempt}")
    return GH_RETRY_BACKOFF_SCHEDULE[attempt - 1]


# 事件腿同签名失败自动卡：哨兵标签沿用 self-heal 惯例（同 P9 tick 检测卡，
# 防两张卡互相看不到对方）；body 标记面分开（merge-failure-frames 专用）。
AUTOCARD_SENTINEL_LABEL = "self-heal"

# 幂等标记（body 内嵌逐帧台账——同签名单张在飞，事件腿重入幂等键）。
AUTOCARD_FRAME_MARKER_PREFIX = "<!-- merge-failure-frames:"

# 卡体幂等锚（A2'-b L3D4 对齐，工单 MJA2-4）：构造面把 ``merge-autocard:<pr>``
# 标记真写进卡体，与 board-sync.yml autocard 腿 AC_MARK 检索串逐字同形
# （unknown 帧同样落标记，pr 渲染同 _numeral_or_unknown 形态）——同签名单卡
# 幂等自此真成立。删除本标记 = L3D4 修复失效（v3 §3 一致性约束）。

# 升级判定常量（7 天滑窗同签名 ≥3 次 → 根治标记追加；m2 裁定面）。
AUTOCARD_ESCALATION_WINDOW_DAYS = 7
AUTOCARD_ESCALATION_THRESHOLD = 3
AUTOCARD_ESCALATION_MARKER = "escalation: rootfix-required"

# 兜底必达门检判据（m2 ③）：queue-guard 销账只认「放行门逐门 success」帧
# ——红门/在跑/缺报门 PR 不入销账队列（探针 #592 红门险被无门检合入实证）。
QUEUE_GUARD_GATES_VERDICT = "THREE_GATES_GREEN"
QUEUE_GUARD_BLOCKED_VERDICT = "GATES_NOT_GREEN"
# A3'-⑤ queue-guard / tick 定向直合三判定判词（queue_guard_merge_verdict 单源）
QUEUE_GUARD_MERGE_OK_VERDICT = "MERGE_OK"
QUEUE_GUARD_NOT_FRONTDOOR_VERDICT = "NOT_FRONTDOOR"
QUEUE_GUARD_DO_NOT_MERGE_VERDICT = "DO_NOT_MERGE"
QUEUE_GUARD_DRAFT_VERDICT = "DRAFT"
# doc-lane F4 判词（VAL-MERGE-001）：lane PR 永不自动合并——tick/queue-guard
# 消费面只认 == MERGE_OK，新判词天然零动作（判序在 do-not-merge 之后 draft 之前）
QUEUE_GUARD_LANE_VERDICT = "LANE"


def parse_autocard_frames(body: str) -> list[dict[str, Any]]:
    """自动卡幂等标记解析：body → 台账帧列表（无标记/垃圾 → []）。

    台账帧单行 JSON 形态（``{"ts": "...", "run_id": 42570645328}``），逐帧
    一行嵌在标记块内——事件腿重入按帧追加（幂等键=标记在位，不去重建卡）。
    """
    if not isinstance(body, str):
        return []
    match = re.search(
        re.escape(AUTOCARD_FRAME_MARKER_PREFIX) + r"\n(.*?)\n?-->",
        body,
        re.DOTALL,
    )
    if not match:
        return []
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
    return frames


def _numeral_or_unknown(value: Any) -> int | str:
    """int 或纯 ASCII 数字字符串 → int 真值；其余（含 bool/垃圾串）→ "unknown"。

    workflow 侧经 env/jq 传入的 run_id/pr_number 常为数字字符串，只认 int
    会把真值渲染降级成 unknown。
    """
    if isinstance(value, bool):
        return "unknown"
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isascii() and value.isdigit():
        return int(value)
    return "unknown"


def build_autocard_frames_block(frames: list[Any]) -> str:
    """自动卡台账标记块构造（逐帧单行 JSON；垃圾帧兜底跳过）。"""
    lines = []
    for frame in frames if isinstance(frames, list) else []:
        if not isinstance(frame, dict):
            continue
        ts = frame.get("ts")
        if not isinstance(ts, str) or not ts:
            continue
        run_id = frame.get("run_id")
        run_part = _numeral_or_unknown(run_id)
        lines.append(json.dumps({"ts": ts, "run_id": run_part}, ensure_ascii=False))
    return f"{AUTOCARD_FRAME_MARKER_PREFIX}\n" + "\n".join(lines) + ("\n-->" if lines else " -->")


def autocard_occurrences_now(frames: list[Any], now_iso: str) -> dict[str, Any]:
    """升级计数判定（纯面）：7 天滑窗内同签名帧数 → occurrences/escalated。

    滑窗锚=帧 ts（ISO8601，Z/偏移均可）；垃圾/缺失 ts 帧不计窗（防垃圾帧
    虚增计数触发假升级）。now_iso 为当前时刻锚。
    """
    try:
        now = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        now = datetime.now(timezone.utc)
    window_start = now - timedelta(days=AUTOCARD_ESCALATION_WINDOW_DAYS)
    recent = 0
    for frame in frames if isinstance(frames, list) else []:
        if not isinstance(frame, dict):
            continue
        ts = frame.get("ts")
        if not isinstance(ts, str) or not ts:
            continue
        try:
            t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            continue
        if window_start <= t <= now:
            recent += 1
    return {
        "occurrences": recent,
        "escalated": recent >= AUTOCARD_ESCALATION_THRESHOLD,
    }


def build_autocard_issue_title(pr_number: Any) -> str:
    """事件腿自动卡标题（点名 PR 号；同 P9 立单标题惯例）。"""
    return f"[自愈链] board-sync 事件腿直合失败卡点：PR #{pr_number}（自动立卡）"


def build_autocard_issue_body(
    pr_number: Any,
    frames: list[Any],
    counts: dict[str, Any],
    escalated: bool,
) -> str:
    """事件腿自动卡 body（现象帧＋计数面＋升级标记＋幂等标记块）。

    escalated=True 时 body 追加根治升级标记（7 天同签名 ≥3 次 → 根治工单
    强制升级面——m2 ④裁定）。尾部恒附台账标记（事件腿重入幂等键）＋
    ``merge-autocard:<pr>`` 幂等锚标记（A2'-b L3D4：pr 渲染同
    _numeral_or_unknown 形态，unknown 帧同样落标记——与 board-sync.yml
    autocard 腿 AC_MARK 检索串逐字同形，同签名单卡幂等检索锚真实在档）。
    """
    pr = _numeral_or_unknown(pr_number)
    occurrences = counts.get("occurrences", 0) if isinstance(counts, dict) else 0
    escalation_block = ""
    if escalated:
        escalation_block = (
            f"\n**{AUTOCARD_ESCALATION_MARKER}**"
            f"（{AUTOCARD_ESCALATION_WINDOW_DAYS} 天滑窗同签名 ≥"
            f"{AUTOCARD_ESCALATION_THRESHOLD} 次——强制升级根治工单面）\n"
        )
    return f"""\

## 现象（事件腿直合失败自动卡）

前门链 PR **#{pr}** 直合腿 gh 调用失败（事件腿失败路径自动立卡——BS403
根治施工 ④：事件腿同签名失败自动立/更新卡）。

- occurrences（{AUTOCARD_ESCALATION_WINDOW_DAYS} 天滑窗同签名帧数）：**{occurrences}**
- 升级状态：{"已升级（rootfix-required）" if escalated else "未升级（<3 次）"}
{escalation_block}
## 处置面

- 重试/兜底自愈由 board-sync 步内 gh_retry（上限 4 次·指数退避）＋tick
  queue-guard 销账腿接力；本卡只记录故障帧与计数。
- 同签名单张在飞：本卡由事件腿幂等更新（台账见尾标记），不重建新卡。

{build_autocard_frames_block(frames)}

<!-- merge-autocard:{pr} -->
"""


def merge_autocard_frames(
    existing_body: Any,
    new_frame: Any,
    pr_number: Any = None,
    now_iso: str | None = None,
) -> dict[str, Any]:
    """L3D6 台账块增量合并（A2'-c 写面单源，工单 MJA2-6）。

    输入=既有卡 body（``merge-failure-frames`` 台账块承载 frames 历史）＋
    新失败帧（{ts, run_id}）；输出={body, frames, counts}：
    - frames=既有台账帧＋新帧按 ``(ts, run_id)`` 键去重（同帧重放不重复计）；
    - counts=autocard_occurrences_now 重算（7 天滑窗计数面）；
    - body=build_autocard_issue_body 重渲（occurrences/升级面/merge-autocard
      锚标记全部随 frames 重算落卡体——改写不抹台账，全块改写只在函数内
      完成，调用面零自拼 body）。
    卡面 pr 身份：pr_number 实参优先；缺席时从既有卡体
    ``<!-- merge-autocard:<pr> -->`` 锚标记反解；两者皆缺 → unknown（与
    构造面 unknown 帧落标记语义同向）。形状异常（body 非串/帧缺 ts）按空
    台账/垃圾帧兜底语义处理（与 parse_autocard_frames 同向）。
    now_iso：滑窗判定时刻锚（与 autocard_occurrences_now 同参位形，缺省
    None=wall-clock 现行为不变；测试/确定性调用面显式传入——固定日期帧
    在 wall-clock 锚下会随日历滑出 7 天窗，注入锚消除该老化面）。
    """
    frames = parse_autocard_frames(existing_body) if isinstance(existing_body, str) else []
    frame = new_frame if isinstance(new_frame, dict) else None
    if frame is not None and (not isinstance(frame.get("ts"), str) or not frame.get("ts")):
        frame = None
    if frame is not None:
        seen = {(f.get("ts"), f.get("run_id")) for f in frames if isinstance(f, dict)}
        if (frame.get("ts"), frame.get("run_id")) not in seen:
            frames.append(frame)
    if now_iso is None:
        now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    counts = autocard_occurrences_now(frames, now_iso)
    pr = pr_number
    if pr is None and isinstance(existing_body, str):
        match = re.search(r"<!-- merge-autocard:(.*?) -->", existing_body)
        if match:
            pr = match.group(1)
    body = build_autocard_issue_body(pr, frames, counts, counts["escalated"])
    return {"body": body, "frames": frames, "counts": counts}


def queue_guard_gates_verdict(gates: Any, required: Any) -> str:
    """销账门检判定（纯面）：逐放行门 success → THREE_GATES_GREEN，否则
    GATES_NOT_GREEN（含在跑/pending/缺报/门表空供给 fail-closed 面）。

    m2 ③契约锚：queue-guard 对队首 PR 的门检单源——红门 PR 不入销账队列
    （BS403-CHAR §5.2 探针 #592 实证缺陷修）。required 空=门表供给损坏
    （ruleset 投影空）→ fail-closed 不放行（同 R2 enqueue 空表铁律）。
    """
    req = tuple(g for g in (required or ()) if isinstance(g, str))
    if not req:
        return QUEUE_GUARD_BLOCKED_VERDICT
    if not isinstance(gates, dict):
        return QUEUE_GUARD_BLOCKED_VERDICT
    return (
        QUEUE_GUARD_GATES_VERDICT
        if all(gates.get(g) == "success" for g in req)
        else QUEUE_GUARD_BLOCKED_VERDICT
    )


def queue_guard_merge_verdict(
    body: Any, head_ref_name: Any, labels: Any, is_draft: Any, files: Any = None
) -> str:
    """queue-guard CLEAN 直合／tick 定向直合三判定（纯面，门检之后、合并之前）。

    判序与判词：前门链（is_frontdoor_pr，body task_id= 键；body 判否时分支名
    ``task/`` 前缀补判——detect_stale_green_prs 同口径，actor 同按 OWNER）→
    NOT_FRONTDOOR；急停（has_do_not_merge）→ DO_NOT_MERGE；doc-lane F4
    （VAL-MERGE-001，files 非 None 恰判 lane）→ LANE；draft → DRAFT；
    全过 → MERGE_OK。is_draft 只认 bool 或 "true"/"false" 串，其余形状按 draft
    fail-closed（不放大为可合）。files 缺省 None＝老调用面判定比特级不变。

    口径差：R2② 事件腿前门链只认 body（不含分支名补判），本判定较宽。
    """
    actor = {"login": "", "author_association": "OWNER", "is_bot": False}
    frontdoor = isinstance(body, str) and is_frontdoor_pr(body, actor, "")
    if not frontdoor and not (isinstance(head_ref_name, str) and head_ref_name.startswith("task/")):
        return QUEUE_GUARD_NOT_FRONTDOOR_VERDICT
    if has_do_not_merge(labels):
        return QUEUE_GUARD_DO_NOT_MERGE_VERDICT
    if files is not None and is_lane_pr_files(files):
        return QUEUE_GUARD_LANE_VERDICT
    if isinstance(is_draft, bool):
        draft = is_draft
    elif isinstance(is_draft, str) and is_draft.strip().lower() in {"true", "false"}:
        draft = is_draft.strip().lower() == "true"
    else:
        draft = True
    if draft:
        return QUEUE_GUARD_DRAFT_VERDICT
    return QUEUE_GUARD_MERGE_OK_VERDICT


def parse_queue_guard_head_frame(head_json: str) -> dict[str, Any] | None:
    """queue-guard 队首帧解析（纯面）：jq tsv 三列（number sha mss）→ dict。

    空帧（队列空）→ None（销账零动作）；列缺/垃圾 → None（fail-closed）。
    """
    if not isinstance(head_json, str):
        return None
    parts = head_json.split()
    if len(parts) != 3:
        return None
    try:
        return {"number": parts[0], "sha": parts[1], "mss": parts[2]}
    except (ValueError, IndexError):
        return None


def _selfheal_root_cause_section() -> str:
    """根因定位+补权规格段（token 身份 × 权限面 × 端点对照，呈裁四件）。

    2026-11-08 定谳升版（销账轮）：原「BOARD_TOKEN 编辑页原地补权」路线
    作废——BOARD_TOKEN 真身=gh CLI OAuth（gho_，钥匙串 gh:github.com），
    PAT 页无补权入口。大哥已批建新 fine-grained PAT 灌 MERGE_TOKEN
    （AskUser 08:02:37Z 批准）：双 token 分面（板滚动=BOARD_TOKEN gho_，
    合并=MERGE_TOKEN fine-grained），呈裁面转为「灌值确认」而非「补权批准」。
    """
    return """\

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
   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。
"""


def build_selfheal_issue_body(signals: Any) -> str:
    """自愈立单体（VAL-P9-HEAL ③④面：403 原文+run 引用+补权规格呈裁）。

    单信号=逐 PR 全量单（现象/证据/根因/规格/保全/销账全段）；多信号=归并
    单张（同根因 BOARD_TOKEN 一份补权批准面——五 PR 一样板各一节证据，不
    复读根因段）。尾部恒附幂等标记（selfheal_issue_marker——tick 重入面）。

    活体保全条款（VAL-P9-LIVE）：涉事 PR 保持 OPEN 作故障现场；任何人工
    squash/合并=毁坏故障现场，违裁。销账判据=补权后直合腿一次 live 合并
    成功（mergeCommit 落章）。
    """
    sigs = _normalize_signals(signals)
    if not sigs:
        return "（自愈链信号面为空——本单应为误开，可直接关闭。）"

    def _run_ref(s: dict[str, Any]) -> str:
        rid = s.get("last_run_id")
        return str(rid) if rid else "（聚合样本无 run id）"

    def _age(s: dict[str, Any]) -> str:
        age = s.get("green_age_seconds", 0)
        return f"≈{(age / 3600):.1f}h" if isinstance(age, (int, float)) else "≈0h"

    if len(sigs) == 1:
        s = sigs[0]
        pr = s.get("pr")
        run_count = s.get("run_count", 1)
        return f"""\

## 现象（自愈链自动立单）

前门链 PR **#{pr}** 三门全绿（quality-gate + substrate-gate-suite）、
mergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿
执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **{run_count} 轮**（绿龄
{_age(s)}）：

```
{SELFHEAL_403_VERBATIM}
```

- 最新红 run：{_run_ref(s)}
- 403 语义：integration（GitHub App / fine-grained token）授权不足——
  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。

{_selfheal_root_cause_section()}\
## 销账判据（VAL-P9-LIVE）

补权后直合腿**一次 live 合并成功**：board-sync run 日志含
``✓ squash 合并 PR #{pr}`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；
届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。

## 活体保全（VAL-P9-LIVE 红线）

PR #{pr} **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/
状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，
处置全程零人工修障。

{selfheal_issue_marker([s.get("pr", 0) for s in sigs])}
"""

    pr_list = " ".join(f"#{s.get('pr')}" for s in sigs)
    table_rows = "\n".join(
        f"| #{s.get('pr')} | {_age(s)} | {s.get('run_count', 1)} | {_run_ref(s)} |" for s in sigs
    )
    return f"""\

## 现象（自愈链自动立单·风暴归并）

**{len(sigs)}** 张前门链 PR（{pr_list}）三门全绿（quality-gate +
substrate-gate-suite）、mergeStateStatus=CLEAN（branch protection 判可直
合），board-sync R2② 直合腿 ``gh pr merge --squash`` 逐张被拒。同一 PR
反复 403 红 run 已聚合为单信号（防单据风暴）：

| PR | 绿龄 | 红轮次 | 最新红 run |
|---|---|---|---|
{table_rows}

```
{SELFHEAL_403_VERBATIM}
```

- 403 语义：integration（GitHub App / fine-grained token）授权不足——
  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。
- 风暴实证：2026-11-08 03:47-04:22Z 十二连红（每 QG/CI 完成 event 触发一轮
  直合尝试→403→红 run，无冷却无聚合）；本链把同 PR 反复红聚合为单信号。

{_selfheal_root_cause_section()}\
## 销账判据（VAL-P9-LIVE）

补权后直合腿逐张**一次 live 合并成功**：board-sync run 日志含
``✓ squash 合并 PR #<n>`` 且对应 PR ``state=MERGED`` + mergeCommit SHA 落
章；PR 逐张合并后信号逐张消失，全清时自愈链 tick 自动注记销账并关闭本单。

## 活体保全（VAL-P9-LIVE 红线）

上表 PR **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/
状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，
处置全程零人工修障。

{selfheal_issue_marker([s.get("pr", 0) for s in sigs])}
"""


# ── CLI：stdin 事件 JSON → Decision JSON stdout ──────────────────────


def main() -> int:
    """stdin = workflow 步预富集的 runner payload；stdout = Decision JSON。

    契约：payload 含 ``event``（事件面名）与 ``actions``（步内 bash 调本模块
    纯函数产出的写指令/命令清单）；CLI 回显成 Decision 供 summary 落痕与
    下游消费。判定逻辑单源在纯函数侧，CLI 只做结构与回显——零副作用。
    """
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        if not isinstance(payload, dict) or not isinstance(payload.get("event"), str):
            raise ValueError("input must be a JSON object with string 'event'")
        if not isinstance(payload.get("actions"), list):
            raise ValueError("input must carry an 'actions' list")
    except (json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"error": f"invalid input: {exc}"}, ensure_ascii=False))
        return 1

    decision = {
        "event": payload["event"],
        "actions": payload["actions"],
        "issue": payload.get("issue"),
        "pull_request": payload.get("pull_request"),
        "run": payload.get("run"),
    }
    print(json.dumps(decision, ensure_ascii=False))
    return 0


# CLI 门控：主流程只认 __main__ 形态；tests 经 script_module_helpers.load_script_module
# 以模块名 board_sync_parse_under_test 导入本文件（该名即 test_board_sync_workflow.py 的
# _MODULE_NAME），测试导入不得触发 stdin 主流程。
if __name__ == "__main__":
    raise SystemExit(main())
