#!/usr/bin/env python3
"""
TD-DR-01 findings 发布器：下载、校验、去重、inline/summary 发布。

职责：
1. 读取各 shard 的 findings JSON（从 artifacts 下载后）
2. Schema 校验（非法 → fail-closed）
3. 去重（相同 file+line+message 跨 shard 去重）
4. inline comment 行号校验（对照 patch hunks）
5. 422 降级 summary comment
6. 批次 ≤50（GitHub API 限制）
7. 按 shard 分节统计严重度
8. 已裁定 findings 基线抑制（U2'，仅收设计项/误报；键=路径+锚点串+锚点
   ±radius 行窗口内容哈希——窗口内代码一变即失效；抑制项在 summary 显式
   列出 [adjudicated-suppressed]，门禁读过滤后严重度）
9. 终态/分节 summary 的 P0/P1 永不折叠（终裁 §3a：阻塞级 finding 折叠即
   披露缺陷，round-5 第 4 条被折叠实证）
10. 基线信任边界（round-2 P1）：基线条目只从服务端 BASE ref 经 gh api
   contents 加载（--baseline-ref），绝不读 PR 可影响的工作区 checkout——
   PR 树自带伪造基线文件不得自灭 findings；BASE 取不到=不抑制（fail-closed）
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

# 共享解析器单源（守卫/指纹工具同源判定；B3 单源化，获批切换批）。布局矩阵
# 两腿：包安装面（scripts/ 随 editable 安装进 sys.path）与测试/平铺面（engine/
# 目录注入 sys.path 时裸名 sibling 解析）。聚合 action 分发包同款平铺布局
# （module_resolution.py 与本文件同目录）；scripts/ 不在 path 时按同目录解析。
_scripts_dir = Path(__file__).resolve().parent.parent.parent.parent.parent / "scripts"
if str(_scripts_dir) not in sys.path:
    sys.path.insert(0, str(_scripts_dir))
from module_resolution import resolve_delegating as _resolve_delegating  # noqa: E402

REQUIRED_FINDING_FIELDS = {"severity", "file", "line", "message"}
VALID_SEVERITIES = {"P0", "P1", "P2", "P3"}
BLOCKING_SEVERITIES = frozenset({"P0", "P1"})

# ── 三态终态矩阵（T1 状态分离）──
# GitHub Actions 只区分零/非零退出，三个终态在 check droid-review 面的物理
# 红绿结果完全一致；区分只存在于可辨识层（退出码、::error:: 注解类别、
# stats.outcome）。3 的选择避开 1（infra fail-closed 语义）与 2（argparse
# usage 语义）。守卫步/零工件守卫类工作流面 fail-closed 语义 = 1（infra）。
EXIT_SUCCESS = 0
EXIT_INFRA_FAILURE = 1
EXIT_USAGE = 2
EXIT_GATE_BLOCKING = 3
EXIT_OUTCOME = {
    "0": "publish_success",
    "1": "infra_failure",
    "3": "gate_blocking",
}


def _fail_infra(message: str) -> None:
    """既有 fail-closed 路径的统一出口：infra 类别注解 + exit 1。

    与正常路径的完整 stats 对齐：stdout 落最小机器可读 outcome（VAL-T1-003
    注解/stats 双面可辨）；详细原因走 ::error:: 注解与日志。
    """
    print(json.dumps({"outcome": EXIT_OUTCOME[str(EXIT_INFRA_FAILURE)]}))
    print(f"::error::title=Droid Review infra_failure::{message}", file=sys.stderr)
    sys.exit(EXIT_INFRA_FAILURE)


# ── 已裁定 findings 基线（U2'，用户 2026-10-22 批准 D2）──
# 基线只收经终审裁定为设计项/误报的 finding；真缺陷永不入。键 = 路径 +
# 锚点串 + 锚点 ±context_radius 行（strip 后）内容 SHA-256 + severity；
# message 片段为确认层（sh9 P1 fail-closed：任一片段命中 → 抑制 confirmed；
# 零片段命中 → 不抑制，[adjudicated-suppressed-unconfirmed] 留在 blocking，
# stats unconfirmed 计数可观测）。双树键：findings 以 PR-head 行号报告而发布器工作区是
# BASE checkout，故 head 侧窗口（gh api raw contents）必须与 BASE 窗口同样
# 哈希命中——PR 在锚点窗口内改代码时条目失效，PR 自引新缺陷不误杀。护栏：
# 仅 main 维护、条目 ≤10、每条带 adjudication_ref、created_at/expires_at 必
# 填且 TTL ≤90 天、基线文件缺失=不抑制、基线非法=fail-closed（红跑而非静默）。
ADJUDICATED_SUPPRESSED_MARK = "[adjudicated-suppressed]"
ADJUDICATED_SUPPRESSED_UNCONFIRMED_MARK = "[adjudicated-suppressed-unconfirmed]"
DEFAULT_BASELINE_PATH = "scripts/droid_review/adjudicated_findings.json"
BASELINE_MAX_ENTRIES = 10
BASELINE_MAX_TTL_DAYS = 90
DEFAULT_CONTEXT_RADIUS = 3

# ── 跨模块披露台账（刀1 1b M-PUB 主交付，披露不扣押）──
# 载体与基线同目录（scripts/droid_review/cross_module_findings.json），与
# adjudicated_findings.json 同构（{"version":1,"entries":[...]}）。六键 schema：
# fingerprint/owning_module/evidence_anchor/cleanup_knife/status/first_seen；
# status 词表 open/cleared/waived（open=进披露列表；cleared/waived=不披露不
# 抑制；词表外 fail-closed）。语义与基线根本分野：台账条目零逐 finding 匹配、
# 零抑制——open 条目经命中段谓词（1a PR #665 键位规格，error_class 归并）确认
# 后整体进 stats 披露分账 ledger_disclosed{count,refs}，绝不进 blocking/exit 3。
# 唯一例外：命中条目 owning_module == finding 所在文件的归属模块（modules.toml
# 最长前缀=本 PR 模块的操作化）时该 finding 仍 blocking
# （披露不扣押≠本模块自报扣押豁免）。条数上限独立（LEDGER_MAX_ENTRIES），
# 不计 BASELINE_MAX_ENTRIES。信任边界与基线同款：ref 通道请求且 ref 为空串 →
# 零披露零抑制；ref 取不到 → 空表，绝不回落工作区。
LEDGER_STATUSES = frozenset({"open", "cleared", "waived"})
LEDGER_ENTRY_KEYS = frozenset(
    {"fingerprint", "owning_module", "evidence_anchor", "cleanup_knife", "status", "first_seen"}
)
LEDGER_MAX_ENTRIES = 20
DEFAULT_LEDGER_PATH = "scripts/droid_review/cross_module_findings.json"
DEFAULT_MODULES_TOML_PATH = "docs/specs/modules.toml"

# Marker for cross-run dedup: summary comments contain this marker so reruns
# can detect and skip/update instead of duplicating.
SUMMARY_MARKER = "<!-- droid-review-summary -->"

# Bot login for auto-resolve eligibility（本发布器 inline/summary 均以此身份发出）。
# GraphQL author.login 与 REST user.login 拼写不一致（同一 bot 注释前者返回
# 裸 github-actions，后者返回 github-actions[bot]，缺陷 #001b 实证），资格
# 过滤必须接受双拼写，否则过滤零命中静默 return。
GITHUB_ACTIONS_BOT_LOGIN = "github-actions[bot]"
BOT_LOGIN_SPELLINGS = frozenset({"github-actions", GITHUB_ACTIONS_BOT_LOGIN})

# ── Round-cap sentinel（轮次上限，切断 review→session→push 无限循环）──
# 每 PR 最多 3 轮 inline findings；第 4 轮起只发终态 summary 并打 needs-human
# label 交还人工（仿 droid-autofix-attempt 先例，隐藏 HTML 注释埋点）。
MAX_REVIEW_ROUNDS = 3
NEEDS_HUMAN_LABEL = "needs-human"
# Line-anchored: the sentinel is machine-embedded on its own line; prose
# quotes of the marker (text around it on the same line) must not count.
_ROUND_MARKER_RE = re.compile(r"^[ \t]*<!--\s*droid-review-round-(\d+)\s*-->[ \t]*$", re.M)


def round_marker(round_number: int) -> str:
    """Per-round sentinel embedded in the summary comment body."""
    return f"<!-- droid-review-round-{round_number} -->"


_REVIEW_THREADS_QUERY = """\
query($owner:String!,$name:String!,$pr:Int!,$cursor:String){
  repository(owner:$owner,name:$name){
    pullRequest(number:$pr){
      reviewThreads(first:50,after:$cursor){
        nodes{
          id isResolved isOutdated path
          comments(first:1){nodes{author{login __typename} body}}
        }
        pageInfo{hasNextPage endCursor}
      }
    }
  }
}"""

_RESOLVE_THREAD_MUTATION = (
    "mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{id isResolved}}}"
)

# 分页保险上限：50/page × 100 = 5000 thread，防异常 pageInfo 造成死循环
_MAX_REVIEW_THREAD_PAGES = 100

# ── Resolve 凭证门控（T1 Step 1b，VAL-T1-005）──
# 标准 GITHUB_TOKEN 对 resolveReviewThread 恒 403（Resource not accessible by
# integration，#208 实证）——聚合 job 纯 GITHUB_TOKEN 语境下整个 resolve 循环
# 是无效调用风暴。调用方（droid-review.yml 聚合 Publish 步）注入显式 off
# 信号整体短路（零 GraphQL query/变更）；PAT 版 auto-resolve-threads job 是
# 唯一存活的自动 resolve 器，语境不注入、门开行为不变。
_RESOLVE_DISABLED_ENV = "DROID_REVIEW_RESOLVE_DISABLED"
_RESOLVE_DISABLED_TRUTHY = frozenset({"1", "true", "yes", "on"})

# 运行时 fail-fast 兜底（VAL-T1-006）：门控漏配时，首个 resolve 变更撞
# FORBIDDEN/Resource not accessible 即中止剩余尝试（防配置漂移再起逐条
# 重试全列表的风暴）；其余失败维持既有 fail-open 逐条重试。
_RESOLVE_FORBIDDEN_MARKERS = (
    "resource not accessible",
    "forbidden",
    "http 403",
)


def resolve_disabled_from_env() -> bool:
    """Read the caller-injected off signal for the resolve loop."""
    return os.environ.get(_RESOLVE_DISABLED_ENV, "").strip().lower() in _RESOLVE_DISABLED_TRUTHY


def _looks_forbidden(stderr_text: str) -> bool:
    lowered = stderr_text.lower()
    return any(marker in lowered for marker in _RESOLVE_FORBIDDEN_MARKERS)


def validate_findings(data: dict[str, Any]) -> bool:
    """
    校验 findings JSON schema。

    合法格式：
    {
      "shard_id": int,
      "findings": [
        {"severity": "P0"|"P1"|"P2"|"P3", "file": str, "line": int, "message": str}
      ]
    }

    非法 → False（调用方应 fail-closed）。
    """
    if not isinstance(data, dict):
        return False

    # shard_id 必须是 int
    if "shard_id" not in data or not isinstance(data["shard_id"], int):
        return False

    # findings 必须是 list
    if "findings" not in data or not isinstance(data["findings"], list):
        return False

    # 每条 finding 必须含必需字段且类型正确
    for finding in data["findings"]:
        if not isinstance(finding, dict):
            return False
        # 必需字段检查
        if not REQUIRED_FINDING_FIELDS.issubset(finding.keys()):
            return False
        # 类型检查
        if not isinstance(finding["severity"], str):
            return False
        if not isinstance(finding["file"], str):
            return False
        if not isinstance(finding["line"], int):
            return False
        if not isinstance(finding["message"], str):
            return False
        # 严重度枚举
        if finding["severity"] not in VALID_SEVERITIES:
            return False

    return True


def deduplicate_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    跨 shard 去重：相同 (file, line, message) 只保留一条。
    """
    seen = set()
    unique = []
    for f in findings:
        key = (f["file"], f["line"], f["message"])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


def adjudicated_context_hash(
    lines: list[str], anchor_index0: int, radius: int = DEFAULT_CONTEXT_RADIUS
) -> str:
    """窗口内容哈希：锚点 ±radius 行（strip 后）的 SHA-256。

    strip 行内空白：shard 对 PR head 逐字报告、基线哈希对 BASE 树计算，两侧
    仅缩进漂移不应失效条目；语义内容（非空白）变化仍失配。
    """
    lo = max(0, anchor_index0 - radius)
    hi = min(len(lines), anchor_index0 + radius + 1)
    window = "\n".join(line.strip() for line in lines[lo:hi])
    return hashlib.sha256(window.encode("utf-8")).hexdigest()


def _fetch_head_file_lines(repository: str, head_sha: str, path: str) -> list[str] | None:
    """读取 PR head 树文件行（gh api contents，findings 的行号同源于该树）。

    发布器工作区是 BASE checkout（fetch-depth:1），head 树只能经 API 取。
    失败（网络/权限/路径不存在）返回 None——调用方 fail toward the gate
    （不抑制），绝不因取不到 head 内容而放宽门禁。
    """
    import base64
    from urllib.parse import quote

    cmd = [
        "gh",
        "api",
        f"repos/{repository}/contents/{quote(path)}?ref={head_sha}",
        "--header",
        "Accept: application/vnd.github+json",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, check=True)
        payload = json.loads(result.stdout.decode())
        content = payload.get("content", "")
        if not isinstance(content, str):
            return None
        return base64.b64decode(content).decode("utf-8", errors="replace").splitlines()
    except (
        subprocess.CalledProcessError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as e:
        print(
            f"Warning: head-tree fetch failed for {path}@{head_sha[:7]}: {e} "
            "— suppression disabled for this entry (fail toward the gate)",
            file=sys.stderr,
        )
        return None


def _fetch_ref_file_lines(repository: str, ref: str, path: str) -> list[str] | None:
    """按服务端 ref（BASE sha）读文件行——基线条目的唯一信任通道。

    发布工作区是 BASE checkout，但 PR 树可自带伪造基线，工作区读法不可信；
    只有服务器解析的 <ref> 上的内容才配作为裁定证据。失败（网络/权限/文件
    不存在）返回 None——调用方 fail toward the gate（不抑制），绝不回落读
    工作区（回落即信任边界漏洞本体）。
    """
    import base64
    from urllib.parse import quote

    cmd = [
        "gh",
        "api",
        f"repos/{repository}/contents/{quote(path)}?ref={ref}",
        "--header",
        "Accept: application/vnd.github+json",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, check=True)
        payload = json.loads(result.stdout.decode())
        content = payload.get("content", "")
        if not isinstance(content, str):
            return None
        return base64.b64decode(content).decode("utf-8", errors="replace").splitlines()
    except (
        subprocess.CalledProcessError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as e:
        print(
            f"Warning: ref-tree fetch failed for {path}@{ref[:7]}: {e} "
            "— no suppression this round (fail toward the gate)",
            file=sys.stderr,
        )
        return None


def load_adjudicated_baseline(
    path: Path | str, repository: str | None = None, ref: str | None = None
) -> list[dict[str, Any]]:
    """加载并护栏校验基线文件。

    信任边界（round-2 P1）：ref 传入时条目只从 `gh api contents?ref=<ref>`
    读取（与 _fetch_head_file_lines 同通道，ref=服务端解析的 BASE sha）——
    发布工作区是 BASE checkout，但 PR 树可自带伪造基线文件，工作区路径不
    可作为条目信任源。ref 侧取不到（网络/权限/文件不存在）→ 返回空表
    （不抑制），绝不回落读工作区（回落即漏洞本体）。ref 为空串（CI 请求
    了 ref 通道但 base 未解析）→ 同样空表：绝不退回 path。ref 非空但
    repository 为空串（argparse required=True 不拒空串）→ 同样空表：
    ref 通道无从服务，工作区更不可信（round-5 P1：旧守卫 `if repository:`
    被空串跳过即落到磁盘读）。ref 缺省 None（本地/测试路径）退化为直读
    path。

    护栏（终裁 U2' 条款，全部 fail-closed）：文件缺失 → 空表（不抑制）；
    JSON/schema/条目上限/TTL/裁定引用/severity 任一非法 → exit 1（红跑，
    绝不静默放宽）。返回激活态条目列表（已剔除过期）。
    """
    if ref is not None:
        if not ref:
            print(
                "Adjudicated baseline: no BASE ref available — no suppression "
                "(fail toward the gate; workspace path is not trusted)"
            )
            return []
        if not repository:
            # ref 通道被请求但 repository 为空串：gh api 无从寻址（argparse
            # required=True 不拒空串）。此组合下任何回落都只能落回工作区
            # 磁盘——正是本函数声称堵死的路径，故同样空表 fail-closed。
            print(
                f"Adjudicated baseline: empty repository with BASE ref {ref[:7]} "
                "— no suppression (fail toward the gate; workspace path is not trusted)"
            )
            return []
        lines = _fetch_ref_file_lines(repository, ref, DEFAULT_BASELINE_PATH)
        if lines is None:
            print(
                "Adjudicated baseline unavailable from BASE ref "
                f"{ref[:7]} — no suppression (fail toward the gate)"
            )
            return []
        return _validate_adjudicated_entries(
            _parse_baseline_json("\n".join(lines), f"BASE ref {ref[:7]}")
        )

    path = Path(path)
    if not path.exists():
        print(f"Adjudicated baseline not found at {path} — no suppression")
        return []
    return _validate_adjudicated_entries(
        _parse_baseline_json(path.read_text(encoding="utf-8"), str(path))
    )


def _parse_baseline_json(text: str, origin: str) -> tuple[list[Any], str]:
    """解析基线 JSON 为 (entries, origin)；解析失败 fail-closed exit 1。"""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        _fail_infra(f"invalid JSON in adjudicated baseline {origin}: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        _fail_infra(f'adjudicated baseline {origin} must be {{"entries": [...]}}')
    return data["entries"], origin


def _validate_adjudicated_entries(
    entries_with_origin: tuple[list[Any], str],
) -> list[dict[str, Any]]:
    entries, origin = entries_with_origin
    if len(entries) > BASELINE_MAX_ENTRIES:
        _fail_infra(
            f"adjudicated baseline has {len(entries)} entries "
            f"(cap {BASELINE_MAX_ENTRIES}) — baseline is a scalpel, not a blanket"
        )
    today = date.today()
    active: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            _fail_infra(f"baseline entry must be an object: {entry!r}")
        for field in (
            "id",
            "path",
            "anchor",
            "context_sha256",
            "severity",
            "adjudication_ref",
            "created_at",
            "expires_at",
            "finding_message_pattern",
        ):
            if not isinstance(entry.get(field), str) or not entry[field]:
                _fail_infra(f"baseline entry {entry.get('id')!r} missing/invalid field {field!r}")
        digest = entry["context_sha256"]
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            _fail_infra(f"baseline entry {entry['id']!r} context_sha256 must be a 64-hex digest")
        # severity 锚与 findings 词表同源（source-of-truth：VALID_SEVERITIES）：
        # 词表外严重度永远匹配不到任何 finding，只可能是笔误或伪造条目。
        if entry["severity"] not in VALID_SEVERITIES:
            _fail_infra(
                f"baseline entry {entry['id']!r} severity {entry['severity']!r} "
                f"outside findings vocabulary {sorted(VALID_SEVERITIES)}"
            )
        # message 锚归一化后必须留下至少一个非空片段：零片段的 pattern 对任意
        # finding message 子串包含命中（空锚匹配一切），等于无键抑制。
        if not _message_fragments(entry["finding_message_pattern"]):
            _fail_infra(
                f"baseline entry {entry['id']!r} finding_message_pattern has no "
                "non-empty fragment after normalization — would match every message"
            )
        try:
            created = date.fromisoformat(entry["created_at"])
            expires = date.fromisoformat(entry["expires_at"])
        except ValueError as e:
            _fail_infra(f"baseline entry {entry['id']!r} bad date: {e}")
        # TTL 锚定真实日历：created_at 晚于今天（或晚于 expires_at）= 永活条
        # 目/伪时序，裁定必须发生在过去才能被缓存。
        if created > today or created > expires:
            _fail_infra(
                f"baseline entry {entry['id']!r} created_at {entry['created_at']} "
                "is in the future or after expires_at — adjudication must precede expiry"
            )
        if (expires - created).days > BASELINE_MAX_TTL_DAYS:
            _fail_infra(
                f"baseline entry {entry['id']!r} TTL > {BASELINE_MAX_TTL_DAYS} days "
                "— expired adjudications must be re-earned, not cached"
            )
        if expires >= today:
            active.append(entry)
        else:
            print(f"Baseline entry {entry['id']!r} expired ({entry['expires_at']}) — inactive")
    return active


# ── 跨模块披露台账（披露不扣押；刀1 1b M-PUB）──
# 与基线根本分野：台账零逐 finding 匹配、零抑制——open 条目无条件进 stats
# 披露分账 ledger_disclosed{count,refs}，绝不进 blocking/exit 3；唯一例外是
# 命中段谓词确认 + 条目 owning_module == finding 所在文件的归属模块（本 PR
# 模块经 modules.toml 最长前缀归属的操作化），此时该 finding 仍 blocking
# （披露不扣押≠本模块自报扣押豁免）。


def _parse_ledger_json(text: str, origin: str) -> tuple[list[Any], str]:
    """解析台账 JSON 为 (entries, origin)；解析失败 fail-closed exit 1。

    与 _parse_baseline_json 同构出口（{"version":1,"entries":[...]}），但
    schema 走台账六键族——两族字段零交集（对抗 F3），护栏互不借用。"""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        _fail_infra(f"invalid JSON in cross-module findings ledger {origin}: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        _fail_infra(f'cross-module findings ledger {origin} must be {{"entries": [...]}}')
    return data["entries"], origin


def _validate_ledger_entries(entries_with_origin: tuple[list[Any], str]) -> list[dict[str, Any]]:
    """台账六键护栏：缺键/多键/status 词表外/first_seen 伪时序 fail-closed。

    条数上限独立登记（LEDGER_MAX_ENTRIES，绝不计 BASELINE_MAX_ENTRIES）；
    cleared/waived 条目保留在返回表（语义由披露端分账，不在加载端丢弃——
    加载端丢条目会让「词表内的 closed 状态」与「条目不存在」不可辨）。"""
    entries, origin = entries_with_origin
    if len(entries) > LEDGER_MAX_ENTRIES:
        _fail_infra(
            f"cross-module findings ledger has {len(entries)} entries "
            f"(cap {LEDGER_MAX_ENTRIES}) — ledger is a disclosure book, not a backlog"
        )
    today = date.today()
    for entry in entries:
        if not isinstance(entry, dict):
            _fail_infra(f"ledger entry must be an object: {entry!r}")
        keys = set(entry.keys())
        if keys != LEDGER_ENTRY_KEYS:
            missing = sorted(LEDGER_ENTRY_KEYS - keys)
            unknown = sorted(keys - LEDGER_ENTRY_KEYS)
            _fail_infra(
                f"ledger entry {entry.get('fingerprint', entry.get('owning_module', '?'))!r} "
                f"schema mismatch — missing={missing} unknown={unknown} "
                f"(six-key contract: {sorted(LEDGER_ENTRY_KEYS)})"
            )
        for field in ("fingerprint", "owning_module", "evidence_anchor", "cleanup_knife"):
            if not isinstance(entry[field], str) or not entry[field].strip():
                _fail_infra(f"ledger entry has empty/invalid {field!r}: {entry[field]!r}")
        if entry["status"] not in LEDGER_STATUSES:
            _fail_infra(
                f"ledger entry {entry['fingerprint'][:12]!r} status {entry['status']!r} "
                f"outside vocabulary {sorted(LEDGER_STATUSES)}"
            )
        try:
            first_seen = date.fromisoformat(entry["first_seen"])
        except (TypeError, ValueError) as e:
            _fail_infra(
                f"ledger entry {entry['fingerprint'][:12]!r} bad first_seen "
                f"{entry['first_seen']!r}: {e}"
            )
        # 伪时序护栏（基线 created_at 同款）：首次观测必须发生在过去。
        if first_seen > today:
            _fail_infra(
                f"ledger entry {entry['fingerprint'][:12]!r} first_seen "
                f"{entry['first_seen']} is in the future — observation must precede today"
            )
    return entries


def load_cross_module_ledger(
    path: Path | str = DEFAULT_LEDGER_PATH,
    repository: str | None = None,
    ref: str | None = None,
) -> list[dict[str, Any]]:
    """加载跨模块披露台账；信任边界与基线同款（round-2 P1 口径不弱化）。

    ref 传入时：空串（CI 请求了 ref 通道但 BASE 未解析）→ 空表（零披露零
    抑制，绝不回落工作区）；repository 空串 → 空表；ref 侧取不到（网络/
    权限/不存在/解析失败）→ 空表。台账是披露面非扣押面，读取失败统一降级
    为空表（既有 fake_run 夹具形状 stdout=b"" 即空表路径），绝不抛出打断
    主流程。ref 缺省 None（本地/测试）退化为直读 path。
    """
    if ref is not None:
        if not ref:
            print(
                "Cross-module ledger: no BASE ref available — no disclosure "
                "(fail toward silence-less zero; workspace path is not trusted)"
            )
            return []
        if not repository:
            # 与基线同款：ref 通道被请求但 repository 为空串，gh api 无从寻址，
            # 任何回落都只能落回 PR 可影响的工作区磁盘——台账条目同属不可信源。
            print(
                f"Cross-module ledger: empty repository with BASE ref {ref[:7]} "
                "— no disclosure (workspace path is not trusted)"
            )
            return []
        # 披露面降级语义：取不到=空表（不抛出）。基线通道的异常白名单捕获
        # 在 _fetch_ref_file_lines 内，此处再兜一层（披露失败不连坐主流程）。
        try:
            lines = _fetch_ref_file_lines(repository, ref, DEFAULT_LEDGER_PATH)
        except Exception as e:  # noqa: BLE001 - disclosure face degrades, never propagates
            print(
                f"Warning: ledger ref-tree fetch failed for {DEFAULT_LEDGER_PATH}@{ref[:7]}: {e} "
                "— no disclosure this round",
                file=sys.stderr,
            )
            lines = None
        if lines is None:
            print(
                "Cross-module ledger unavailable from BASE ref "
                f"{ref[:7]} — no disclosure (empty book)"
            )
            return []
        return _validate_ledger_entries(_parse_ledger_json("\n".join(lines), f"BASE ref {ref[:7]}"))

    path = Path(path)
    if not path.exists():
        print(f"Cross-module ledger not found at {path} — empty disclosure book")
        return []
    return _validate_ledger_entries(_parse_ledger_json(path.read_text(encoding="utf-8"), str(path)))


def _finding_combined_text(finding: dict[str, Any]) -> str:
    """COMBINED 面（1a 键位规格）：stderr 全文 + stdout 全文；载荷缺省空串。"""
    return f"{finding.get('stderr', '')}\n{finding.get('stdout', '')}"


def classify_finding_key(finding: dict[str, Any]) -> str:
    """finding → 匹配键（error_class 归并），键位规格=1a PR #665 §findings 匹
    配键位（GDR-04 第四件交付；台账 fingerprint 字段即本函数返回键）。

    优先序与 1a classify_shard_failure.sh 同构：显式信号档（CONTRACT_VIOLATION=1）
    首位、哨兵文件 reason 档次之、进程退出码/形态档再次、词指纹档最后、
    全未命中 → unclassified。词指纹作用于 COMBINED+message 归并面（引擎把
    stderr/stdout 拼接传参；findings 载荷以 stderr/stdout/message 字段承载）。"""
    # ① 显式信号档：唯一布尔位，词指纹不参与
    if str(finding.get("contract_violation", "")) == "1":
        return "contract_validation"
    # ② 哨兵档：lead-terminated.reason 内容
    sentinel = str(finding.get("lead_terminated_reason", "")).strip()
    if sentinel in ("soft_timeout", "turn_limit"):
        return sentinel
    # ③ 进程退出码/形态档
    droid_exit = finding.get("droid_exit")
    if droid_exit == 137:
        return "exit_137"
    if (
        droid_exit == 1
        and finding.get("both_streams_empty") == 1
        and isinstance(finding.get("duration_sec"), (int, float))
        and 0 <= finding["duration_sec"] < 10
    ):
        return "silent_death"
    # ④ 词指纹档（COMBINED + message 归一化小写面）
    haystack = f"{_finding_combined_text(finding)}\n{finding.get('message', '')}".casefold()
    if "metaerror" in haystack and "model not allowed" in haystack:
        return "model_not_allowed"
    if "invalid model" in haystack or "fallback exhausted" in haystack:
        return "model_unresolvable"
    if "401" in haystack or "unauthorized" in haystack:
        return "auth_401"
    if "429" in haystack or "quota exceeded" in haystack:
        return "rate_limit_429"
    return "unclassified"


def resolve_owning_module(file_path: str, modules_toml: Path | str) -> str | None:
    """finding 文件 → 归属模块 id（共享解析器单源 · B3 单源化切换）。

    判定全委托 scripts/module_resolution.resolve_delegating（守卫/指纹工具
    同源）；本函数只承载发布侧 None 降级语义（映射文件缺失/损坏/登记行形态
    非法 → None 未归属，按跨模块处理——归属面缺失不得制造扣押）。平手口径
    ＝先登记者胜（共享解析器锁定；真树登记无平手，test_paths_exist_and_are_
    unique 锁「双归属红」）。切换经用户批准（2026-11-24，原 pending_exceptions
    mpub-resolver-single-source 销账）。

    聚合 action 侧的孪生副本以分发包形态携带 module_resolution.py（同目录
    平铺），导入面与权威正本一致（字节锁 TestBundledPublishCopy）。"""
    return _resolve_delegating(file_path, modules_toml)


def ledger_disclosure_and_blockings(
    findings: list[dict[str, Any]],
    ledger_path: Path | str | None,
    repository: str | None = None,
    base_ref: str | None = None,
    modules_toml: Path | str = DEFAULT_MODULES_TOML_PATH,
) -> tuple[list[str], list[str]]:
    """披露分账 + 本模块命中判定（命中段）。

    返回 (disclosed_fingerprints, self_module_hits)：前者=全部 open 条目
    fingerprint（零逐 finding 匹配，无条件披露）；后者=谓词确认命中且条目
    owning_module == finding 文件归属模块的 finding 键（file:line）——调用方
    对后者加压 blocking（披露不扣押≠本模块自报扣押豁免）。台账读取失败按
    空表处理（披露面降级，不连坐主流程）。
    """
    entries = load_cross_module_ledger(
        ledger_path if ledger_path is not None else DEFAULT_LEDGER_PATH,
        repository=repository,
        ref=base_ref,
    )
    open_entries = [e for e in entries if e["status"] == "open"]
    disclosed = [e["fingerprint"] for e in open_entries]
    # 命中段：谓词确认（error_class 归并键 == fingerprint）才谈归属。
    open_by_key: dict[str, list[dict[str, Any]]] = {}
    for entry in open_entries:
        open_by_key.setdefault(entry["fingerprint"], []).append(entry)
    hits: list[str] = []
    for finding in findings:
        key = classify_finding_key(finding)
        matched = open_by_key.get(key)
        if not matched:
            continue
        owning = resolve_owning_module(str(finding.get("file", "")), modules_toml)
        if owning is not None and all(e["owning_module"] == owning for e in matched):
            hits.append(f"{finding.get('file', '')}:{finding.get('line', '')}")
    return disclosed, hits


def _message_fragments(pattern: str) -> list[str]:
    """pattern 归一化后的非空 `/` 片段（匹配与护栏共用同一份切分）。"""
    return [f for f in _normalized_message(pattern).split("/") if f]


def _normalized_message(message: str) -> str:
    """message 归一化：casefold + 空白折叠 + 连字符转空格——锚比较容忍审查
    措辞漂移（大小写/空白/连字与否）。"""
    return " ".join(message.casefold().replace("-", " ").split())


def _message_matches(finding_message: str, pattern: str) -> bool:
    """message 确认层（全片段）：pattern 的 `/` 分隔片段全部归一化包含于 finding。

    仅测试锚：契约断言历史裁定措辞变体仍全片段命中。抑制主路径不使用本函数
    （任一片段命中即 confirmed，见 _message_any_fragment_matches /
    apply_adjudicated_baseline）。
    """
    normalized = _normalized_message(finding_message)
    return all(fragment in normalized for fragment in _message_fragments(pattern))


def _message_any_fragment_matches(finding_message: str, pattern: str) -> bool:
    """message 确认层（任一片段）：至少一个 `/` 片段归一化包含于 finding message。"""
    normalized = _normalized_message(finding_message)
    fragments = _message_fragments(pattern)
    return any(fragment in normalized for fragment in fragments)


def apply_adjudicated_baseline(
    findings: list[dict[str, Any]],
    baseline_path: Path | str | None,
    repository: str | None = None,
    head_sha: str | None = None,
    base_ref: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """按基线把 findings 分流为 (active, confirmed_suppressed, unconfirmed)。

    主键（候选抑制）：路径相等、severity 与条目一致、finding 行锚定到锚点
    行（±radius 容差）、BASE 与 PR-head 双树窗口哈希都等于条目哈希。message
    为确认层：任一片段命中 → 抑制（[adjudicated-suppressed]）；全不命中 →
    不抑制（[adjudicated-suppressed-unconfirmed] 留在 active，fail-closed），
    交 unconfirmed 列表供 stats 机器可观测。防误杀由窗口哈希承担（锚点窗口
    内代码变更即失效）。base_ref 传入时条目只从该服务端 ref 加载；head 侧
    取不到文件 = 该条目本轮不抑制（宁红勿漏）。
    """
    if not findings or baseline_path is None:
        return findings, [], []
    active_entries = load_adjudicated_baseline(baseline_path, repository=repository, ref=base_ref)
    if not active_entries:
        return findings, [], []
    by_path: dict[str, list[tuple[dict[str, Any], list[str] | None, list[str] | None, int]]] = (
        defaultdict(list)
    )
    for entry in active_entries:
        lines = _read_file_lines(entry["path"])
        head_lines = (
            _fetch_head_file_lines(repository, head_sha, entry["path"])
            if repository and head_sha
            else None
        )
        radius = entry.get("context_radius", DEFAULT_CONTEXT_RADIUS)
        by_path[entry["path"]].append((entry, lines, head_lines, radius))

    def match(
        prepared: tuple[dict[str, Any], list[str] | None, list[str] | None, int],
        finding: dict[str, Any],
    ) -> bool:
        entry, lines, head_lines, radius = prepared
        # 仅同严重度可抑制：裁定针对的是该严重度的那个发现；位置重报但升级
        # （P1→P0）或降级（P1→P2）都算新缺陷，保持 blocking。
        if finding.get("severity") != entry["severity"]:
            return False
        if lines is None:
            return False
        # 行号 ±radius 容差：shard 对 PR head 逐字报告，PR 侧行号相对 BASE
        # 偏移（qa.yml:323 vs main :325 实证）；双树窗口哈希仍锁内容。
        candidates = [finding["line"] - 1 + d for d in range(-radius, radius + 1)]
        for idx in candidates:
            if idx < 0 or not (0 <= idx < len(lines)):
                continue
            if adjudicated_context_hash(lines, idx, radius) != entry["context_sha256"]:
                continue
            if head_sha and repository:
                # findings 行号同源 head 树：锚点在 head 副本上解析，双树窗口
                # 必须一致；head 内容变了（PR 改了锚点窗口）即不抑制。
                if head_lines is None:
                    return False
                head_anchors = [
                    i
                    for i, line in enumerate(head_lines)
                    if entry["anchor"] in line.strip() and abs(i - (finding["line"] - 1)) <= radius
                ]
                if not head_anchors:
                    return False
                if any(
                    adjudicated_context_hash(head_lines, h_idx, radius) != entry["context_sha256"]
                    for h_idx in head_anchors
                ):
                    return False
            return True
        return False

    active, suppressed, unconfirmed = [], [], []
    for finding in findings:
        prepared_list = by_path.get(finding.get("file", ""), [])
        hit = next((p for p in prepared_list if match(p, finding)), None)
        if hit is None:
            active.append(finding)
        else:
            entry = hit[0]
            marked = dict(finding)
            marked["adjudicated_suppressed"] = True
            marked["suppression_ref"] = entry["id"]
            marked["adjudication_ref"] = entry["adjudication_ref"]
            if _message_any_fragment_matches(
                finding.get("message", ""), entry["finding_message_pattern"]
            ):
                marked["suppression_mark"] = ADJUDICATED_SUPPRESSED_MARK
                suppressed.append(marked)
            else:
                # 分级确认层 fail-closed（sh9 P1）：主键命中但零片段 = 措辞
                # 全新，真新缺陷与裁定措辞漂移不可区分 → 不抑制，留在
                # active 吃门禁（P0/P1 → exit 1），unconfirmed 列表交 stats
                # 可观测（adjudicated_suppressed.unconfirmed）。
                marked["suppression_mark"] = ADJUDICATED_SUPPRESSED_UNCONFIRMED_MARK
                active.append(marked)
                unconfirmed.append(marked)
    return active, suppressed, unconfirmed


def _read_file_lines(path: str | Path) -> list[str] | None:
    """读取 BASE 工作树文件行（发布器运行在 BASE checkout）。

    BASE 侧哈希只覆盖一半的键；PR-head 侧窗口由 _fetch_head_file_lines 经
    gh api 补齐（findings 行号同源 head 树，head checkout 不在工作区）。
    """
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as e:
        print(f"Warning: baseline anchor file {path} unreadable: {e}", file=sys.stderr)
        return None


def _suppressed_section_lines(suppressed: list[dict[str, Any]]) -> list[str]:
    """抑制项披露小节（共享体例：显式列出 + 标记，绝不静默丢弃）。"""
    if not suppressed:
        return []
    lines = [
        "",
        "### ⚖️ Adjudicated-suppressed findings (not blocking)",
        "",
        f"{len(suppressed)} finding(s) matched the main-maintained adjudicated "
        "baseline (design decisions / false positives only). Listed for audit; "
        "code changes at the anchored location invalidate the entry.",
        "",
    ]
    for f in suppressed:
        ref = f.get("adjudication_ref", "")
        suffix = f" — adjudication: {ref}" if ref else ""
        mark = f.get("suppression_mark", ADJUDICATED_SUPPRESSED_MARK)
        lines.append(
            f"- {mark} **{f['severity']}** `{f['file']}:{f['line']}`: {f['message']}{suffix}"
        )
    lines.append("")
    return lines


def group_by_shard(findings: list[dict[str, Any]]) -> dict[int, list[dict[str, Any]]]:
    """按 shard_id 分组（用于 summary comment 分节）。"""
    # 这里假设 findings 已带 shard_id 字段（从 validate_findings 解包后注入）
    groups = defaultdict(list)
    for f in findings:
        groups[f.get("shard_id", -1)].append(f)
    return dict(groups)


def count_by_severity(findings: list[dict[str, Any]]) -> dict[str, int]:
    """统计严重度分布。"""
    counts = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
    for f in findings:
        sev = f["severity"]
        if sev in counts:
            counts[sev] += 1
    return counts


def count_blocking_findings(findings: list[dict[str, Any]]) -> int:
    """P0/P1 为合并阻断严重度（droid-review check 必须 fail-closed）。"""
    return sum(1 for f in findings if f.get("severity") in BLOCKING_SEVERITIES)


def load_findings_files(pattern: str) -> list[dict[str, Any]]:
    """
    从匹配 pattern 的文件加载 findings（glob 模式）。
    返回合并后的 findings 列表（带 shard_id 注入）。
    """
    all_findings = []
    for path in Path().glob(pattern):
        try:
            data = json.loads(path.read_text())
            if not validate_findings(data):
                _fail_infra(f"invalid findings schema in {path}")
            # 注入 shard_id 到每条 finding（便于后续分组）
            for f in data["findings"]:
                f["shard_id"] = data["shard_id"]
            all_findings.extend(data["findings"])
        except json.JSONDecodeError as e:
            _fail_infra(f"invalid JSON in {path}: {e}")
    return all_findings


def _parse_paginated_json(output: str) -> list[dict[str, Any]]:
    """Parse gh api --paginate output, which may be one or more JSON arrays.

    gh --paginate concatenates page outputs. For list endpoints each page
    is a JSON array; the combined output is either a single array or
    multiple arrays on separate lines. This helper handles both forms.
    """
    items: list[dict[str, Any]] = []
    for line in output.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, list):
            items.extend(parsed)
        elif isinstance(parsed, dict):
            items.append(parsed)
    return items


def find_existing_summary_comment(
    pr_number: int,
    repository: str,
    round_number: int | None = None,
) -> int | None:
    """
    Retrieve existing PR comments and find one containing the SUMMARY_MARKER.

    Uses --paginate to fetch all pages (GitHub defaults to 30 per page).
    When round_number is given, only a summary carrying the same round's
    marker counts as a duplicate — a previous round's summary is history,
    not a rerun of this one. Returns the comment ID if found, None otherwise.
    """
    try:
        result = subprocess.run(
            [
                "gh",
                "api",
                f"repos/{repository}/issues/{pr_number}/comments",
                "--paginate",
            ],
            capture_output=True,
            check=True,
        )
        comments = _parse_paginated_json(result.stdout.decode())
        for comment in comments:
            body = comment.get("body", "")
            if SUMMARY_MARKER not in body:
                continue
            if round_number is not None:
                same_round = _ROUND_MARKER_RE.search(body)
                if not same_round or int(same_round.group(1)) != round_number:
                    continue
            comment_id = comment.get("id")
            if isinstance(comment_id, int):
                return comment_id
    except (
        subprocess.CalledProcessError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as e:
        # Fail-open for dedup: if we can't retrieve, just post normally
        print(f"Warning: could not retrieve existing comments for dedup: {e}", file=sys.stderr)
    return None


def scan_round_markers(pr_number: int, repository: str) -> tuple[list[int], int]:
    """
    Scan issue + review comments for ``<!-- droid-review-round-N -->`` markers.

    Returns (sorted distinct rounds, max round); max is 0 when no marker found.
    Reviews comment bodies too so inline posts can never inflate the count.
    Fail-open: any API failure → ([], 0), i.e. treated as first round.
    """
    # F-05: two comment endpoints are independent; per-endpoint fail-open
    # stays local (one bad endpoint never hides the other's rounds).
    # Local import keeps the frozen module-level anchor lines (:41/:110) intact.
    from concurrent.futures import ThreadPoolExecutor

    endpoints = (
        f"repos/{repository}/issues/{pr_number}/comments",
        f"repos/{repository}/pulls/{pr_number}/comments",
    )

    def _scan_one(endpoint: str) -> set[int]:
        found: set[int] = set()
        try:
            result = subprocess.run(
                ["gh", "api", endpoint, "--paginate"],
                capture_output=True,
                check=True,
            )
            comments = _parse_paginated_json(result.stdout.decode())
        except (subprocess.CalledProcessError, json.JSONDecodeError, ValueError) as e:
            print(f"Warning: could not scan round markers from {endpoint}: {e}", file=sys.stderr)
            return found
        for comment in comments:
            match = _ROUND_MARKER_RE.search(comment.get("body", ""))
            if match:
                found.add(int(match.group(1)))
        return found

    rounds: set[int] = set()
    with ThreadPoolExecutor(max_workers=2) as pool:
        for found in pool.map(_scan_one, endpoints):
            rounds.update(found)
    ordered = sorted(rounds)
    return ordered, (ordered[-1] if ordered else 0)


def count_round_markers(bodies: list[str]) -> int:
    """Count comment bodies that carry a round sentinel marker (test-facing)."""
    return sum(1 for body in bodies if _ROUND_MARKER_RE.search(body))


def next_review_round(rounds: list[int]) -> int:
    """Derive this run's round number: max prior marker + 1 (first run → 1)."""
    return (max(rounds) + 1) if rounds else 1


def find_existing_inline_comments(pr_number: int, repository: str) -> set[tuple[str, int]]:
    """
    Retrieve existing PR review comments and return set of (path, line) tuples.

    Uses --paginate to fetch all pages (GitHub defaults to 30 per page).
    This enables cross-run dedup: reruns skip posting if same location already commented.
    """
    existing = set()
    try:
        result = subprocess.run(
            [
                "gh",
                "api",
                f"repos/{repository}/pulls/{pr_number}/comments",
                "--paginate",
            ],
            capture_output=True,
            check=True,
        )
        comments = _parse_paginated_json(result.stdout.decode())
        for comment in comments:
            path = comment.get("path")
            line = comment.get("line")
            if path and line:
                existing.add((path, int(line)))
    except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError, ValueError) as e:
        # Fail-open for dedup: if we can't retrieve, just post normally
        print(
            f"Warning: could not retrieve existing inline comments for dedup: {e}",
            file=sys.stderr,
        )
    return existing


def post_inline_comment(
    finding: dict[str, Any],
    pr_number: int,
    repository: str,
    commit_id: str,
) -> bool:
    """
    Post inline review comment on PR (with cross-run dedup).

    Checks for existing comments at the same (file, line) before posting.
    Returns True if successful or skipped (dedup), False if API call failed.
    """
    # Cross-run dedup: skip if same (file, line) already has a comment
    existing = find_existing_inline_comments(pr_number, repository)
    key = (finding["file"], finding["line"])
    if key in existing:
        print(f"  ⊘ Skipped (already exists): {finding['file']}:{finding['line']}")
        return True

    body = f"**[{finding['severity']}]** {finding['message']}"

    payload = {
        "body": body,
        "commit_id": commit_id,
        "path": finding["file"],
        "line": finding["line"],
        "side": "RIGHT",
    }

    try:
        subprocess.run(
            [
                "gh",
                "api",
                f"repos/{repository}/pulls/{pr_number}/comments",
                "--method",
                "POST",
                "--input",
                "-",
            ],
            input=json.dumps(payload).encode(),
            check=True,
            capture_output=True,
        )
        print(f"  ✓ Inline comment posted: {finding['file']}:{finding['line']}")
        return True
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode() if e.stderr else ""
        if "422" in stderr:
            print(f"  ⚠ 422 error (line may be invalid): {finding['file']}:{finding['line']}")
            return False
        print(f"  ✗ Failed to post inline comment: {stderr}", file=sys.stderr)
        return False


def post_summary_comment(
    findings: list[dict[str, Any]],
    pr_number: int,
    repository: str,
    by_shard: dict[int, list[dict[str, Any]]],
    round_number: int = 1,
    suppressed: list[dict[str, Any]] | None = None,
) -> bool:
    """
    Post summary comment on PR with findings grouped by shard (with dedup).

    The body carries the round sentinel so later runs can count review rounds.
    Dedup is round-aware: a summary already carrying this run's marker is a
    rerun of the same review round → skip; an older round's summary is history
    and a fresh summary is posted.
    Returns True if successful or skipped (dedup).
    """
    existing_comment_id = find_existing_summary_comment(
        pr_number, repository, round_number=round_number
    )
    if existing_comment_id is not None:
        print(f"  ⊘ Skipped summary (same round {round_number} exists, id={existing_comment_id})")
        return True

    total_counts = count_by_severity(findings)

    body_lines = [
        SUMMARY_MARKER,
        round_marker(round_number),
        "## 🔍 Droid Auto Review — Findings Summary",
        "",
        f"**Total findings**: {len(findings)}",
        "",
        "**By severity**:",
    ]

    for sev in ["P0", "P1", "P2", "P3"]:
        count = total_counts.get(sev, 0)
        if count > 0:
            body_lines.append(f"- **{sev}**: {count}")

    body_lines.append("")
    body_lines.append("---")
    body_lines.append("")
    body_lines.extend(_suppressed_section_lines(suppressed or []))

    # Group by shard
    for shard_id in sorted(by_shard.keys()):
        shard_findings = by_shard[shard_id]
        shard_counts = count_by_severity(shard_findings)

        body_lines.append(f"### Shard {shard_id} ({len(shard_findings)} findings)")
        body_lines.append("")

        for sev in ["P0", "P1", "P2", "P3"]:
            count = shard_counts.get(sev, 0)
            if count > 0:
                body_lines.append(f"- **{sev}**: {count}")

        body_lines.append("")
        body_lines.append("<details>")
        body_lines.append(f"<summary>Details ({len(shard_findings)} items)</summary>")
        body_lines.append("")

        # §3a（终裁）：P0/P1 永不折叠——截断只允许吃非阻塞严重度。折叠行的
        # 计数 = 非阻塞余量；被截的阻塞级逐条展开披露（阻塞全量可见）。
        listed = shard_findings[:20]
        rest = shard_findings[20:]
        rest_non_blocking = [f for f in rest if f["severity"] not in BLOCKING_SEVERITIES]
        rest_blocking = [f for f in rest if f["severity"] in BLOCKING_SEVERITIES]

        for f in listed:
            body_lines.append(f"- **{f['severity']}** `{f['file']}:{f['line']}`: {f['message']}")

        for f in rest_blocking:
            body_lines.append(f"- **{f['severity']}** `{f['file']}:{f['line']}`: {f['message']}")
        if rest_non_blocking:
            body_lines.append(f"- ... and {len(rest_non_blocking)} more")

        body_lines.append("")
        body_lines.append("</details>")
        body_lines.append("")

    body = "\n".join(body_lines)

    try:
        subprocess.run(
            [
                "gh",
                "api",
                f"repos/{repository}/issues/{pr_number}/comments",
                "--method",
                "POST",
                "--input",
                "-",
            ],
            input=json.dumps({"body": body}).encode(),
            check=True,
            capture_output=True,
        )
        print("✓ Summary comment posted")
        return True
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode() if e.stderr else ""
        print(f"✗ Failed to post summary comment: {stderr}", file=sys.stderr)
        return False


def post_terminal_summary(
    findings: list[dict[str, Any]],
    pr_number: int,
    repository: str,
    round_number: int,
    suppressed: list[dict[str, Any]] | None = None,
) -> bool:
    """
    Post the round-cap terminal summary (no inline comments accompany it).

    States that the per-PR review round cap (MAX_REVIEW_ROUNDS) is exhausted
    and hands the remaining findings back to a human. Still carries the round
    sentinel so the round count stays monotonic across capped PRs.
    """
    total_counts = count_by_severity(findings)
    blocking = [f for f in findings if f.get("severity") in BLOCKING_SEVERITIES]

    body_lines = [
        SUMMARY_MARKER,
        round_marker(round_number),
        "## 🔒 Droid Auto Review — Round Cap Reached",
        "",
        f"This PR has reached the automatic review round limit "
        f"({MAX_REVIEW_ROUNDS} rounds). Automated review is stopped and the "
        f"remaining findings are handed back to a human reviewer "
        f"(`{NEEDS_HUMAN_LABEL}` label).",
        "",
        f"**Total findings (this round)**: {len(findings)}",
        f"**Blocking (P0/P1)**: {len(blocking)}",
        "",
        "**By severity**:",
    ]
    for sev in ["P0", "P1", "P2", "P3"]:
        count = total_counts.get(sev, 0)
        if count > 0:
            body_lines.append(f"- **{sev}**: {count}")

    body_lines.append("")
    body_lines.append("<details>")
    body_lines.append(f"<summary>Details ({len(findings)} items)</summary>")
    body_lines.append("")
    # §3a（终裁）：P0/P1 永不折叠——round-5 第 4 条 P1 被折叠进 "... and 42
    # more" 实证。截断只允许吃非阻塞严重度：折叠行计数 = 非阻塞余量，被截的
    # 阻塞级逐条展开披露。
    listed = findings[:50]
    rest = findings[50:]
    rest_non_blocking = [f for f in rest if f["severity"] not in BLOCKING_SEVERITIES]
    for f in listed:
        body_lines.append(f"- **{f['severity']}** `{f['file']}:{f['line']}`: {f['message']}")
    for f in rest:
        if f["severity"] in BLOCKING_SEVERITIES:
            body_lines.append(f"- **{f['severity']}** `{f['file']}:{f['line']}`: {f['message']}")
    if rest_non_blocking:
        body_lines.append(f"- ... and {len(rest_non_blocking)} more")
    body_lines.append("")
    body_lines.append("</details>")
    body_lines.extend(_suppressed_section_lines(suppressed or []))

    body = "\n".join(body_lines)

    try:
        subprocess.run(
            [
                "gh",
                "api",
                f"repos/{repository}/issues/{pr_number}/comments",
                "--method",
                "POST",
                "--input",
                "-",
            ],
            input=json.dumps({"body": body}).encode(),
            check=True,
            capture_output=True,
        )
        print(f"✓ Terminal summary posted (round cap {MAX_REVIEW_ROUNDS} reached)")
        return True
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode() if e.stderr else ""
        print(f"✗ Failed to post terminal summary: {stderr}", file=sys.stderr)
        return False


def add_needs_human_label(pr_number: int, repository: str) -> bool:
    """
    Attach the needs-human label to the PR (issues: write permission suffices).

    Fail-open: a label failure must never break the publishing flow.
    """
    try:
        subprocess.run(
            [
                "gh",
                "api",
                f"repos/{repository}/issues/{pr_number}/labels",
                "--method",
                "POST",
                "--input",
                "-",
            ],
            input=json.dumps({"labels": [NEEDS_HUMAN_LABEL]}).encode(),
            check=True,
            capture_output=True,
        )
        print(f"✓ Label attached: {NEEDS_HUMAN_LABEL}")
        return True
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode() if e.stderr else ""
        print(f"Warning: could not attach {NEEDS_HUMAN_LABEL} label: {stderr}", file=sys.stderr)
        return False


def resolve_stale_bot_threads(
    pr_number: int,
    repository: str,
    current_findings: list[dict[str, Any]],
) -> None:
    """
    Resolve dissolvable bot review threads after publishing (fail-open).

    只清「已消解证据」的 thread，门禁不弱化：
    - outdated + github-actions bot + unresolved → resolveReviewThread
    - active bot thread 锚定位置不在本轮 findings（P2/P3 语义的已消解）→ resolve
    - 本轮 P0/P1 findings 对应 path 的 active bot thread 保持 unresolved（真门禁）
    - 人类作者 thread 永不触碰

    GraphQL 查询/变更失败仅 Warning，不抛出、不影响发布结果。
    """
    # 凭证门控（T1 Step 1b）：调用方注入显式 off 信号 → 整体短路（零
    # GraphQL query/mutation）。fail-open 外壳语义不变：发布结果不受影响。
    if resolve_disabled_from_env():
        print(
            f"Resolve skipped: {_RESOLVE_DISABLED_ENV} set — restricted-credential "
            "context (GITHUB_TOKEN cannot resolve); PAT job owns auto-resolve",
        )
        return

    owner, _, name = repository.partition("/")
    if not owner or not name:
        print(
            f"Warning: invalid repository slug {repository!r}, skip thread resolve", file=sys.stderr
        )
        return

    # 本轮 P0/P1 锚定位置集合（安全护栏：这些位置绝不自动 resolve）
    blocking_paths = {
        f["file"] for f in current_findings if f.get("severity") in BLOCKING_SEVERITIES
    }

    stale_thread_ids: list[str] = []
    cursor: str | None = None
    pages = 0
    try:
        while pages < _MAX_REVIEW_THREAD_PAGES:
            args = [
                "gh",
                "api",
                "graphql",
                "-F",
                f"owner={owner}",
                "-F",
                f"name={name}",
                "-F",
                f"pr={pr_number}",
                "-f",
                f"query={_REVIEW_THREADS_QUERY}",
            ]
            if cursor is not None:
                args += ["-F", f"cursor={cursor}"]
            result = subprocess.run(args, capture_output=True, check=True)
            payload = json.loads(result.stdout.decode())
            data = payload.get("data", {})
            threads = data.get("repository", {}).get("pullRequest", {}).get("reviewThreads", {})
            nodes = threads.get("nodes", [])
            page_info = threads.get("pageInfo", {})
            for node in nodes:
                thread_id = node.get("id")
                if not thread_id or node.get("isResolved"):
                    continue
                comments = node.get("comments", {}).get("nodes", [])
                first_comment = comments[0] if comments else {}
                author = first_comment.get("author") or {}
                author_login = author.get("login") or ""
                # __typename 是拼写之外的第二道资格线：缺省/非 Bot 一律不自动
                # resolve（资格误判的代价是错误清门禁，宁漏勿错）
                if author.get("__typename") != "Bot":
                    continue
                if author_login not in BOT_LOGIN_SPELLINGS:
                    continue
                if node.get("isOutdated"):
                    stale_thread_ids.append(thread_id)
                    continue
                path = node.get("path") or ""
                # active thread 锚定本轮 P0/P1 位置 → 门禁，保持 unresolved
                if path in blocking_paths:
                    continue
                # 其余 active bot thread（P2/P3 语义已消解：本轮无该位置 finding）→ resolve
                stale_thread_ids.append(thread_id)
            if page_info.get("hasNextPage") and page_info.get("endCursor"):
                cursor = page_info["endCursor"]
                pages += 1
            else:
                break
    except (
        subprocess.CalledProcessError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as e:
        print(f"Warning: could not query review threads for resolve: {e}", file=sys.stderr)
        return

    if not stale_thread_ids:
        return

    resolved = 0
    for thread_id in stale_thread_ids:
        try:
            subprocess.run(
                [
                    "gh",
                    "api",
                    "graphql",
                    "-F",
                    f"id={thread_id}",
                    "-f",
                    f"query={_RESOLVE_THREAD_MUTATION}",
                ],
                capture_output=True,
                check=True,
            )
            resolved += 1
        except subprocess.CalledProcessError as e:
            stderr = e.stderr.decode() if e.stderr else ""
            # 运行时 fail-fast 兜底（T1 Step 1b）：首例 FORBIDDEN/Resource not
            # accessible = 本 token 对 resolve 面整体无权限（非单 thread 瞬时
            # 错误）——继续逐条重试只会复刻无效调用风暴，立即中止剩余尝试。
            if _looks_forbidden(stderr):
                print(
                    f"Warning: resolve forbidden for thread {thread_id} "
                    f"({stderr.strip()}) — credential lacks resolveReviewThread "
                    "permission; aborting remaining resolve attempts",
                    file=sys.stderr,
                )
                break
            print(f"Warning: failed to resolve thread {thread_id}: {stderr}", file=sys.stderr)

    print(f"✓ Auto-resolved {resolved}/{len(stale_thread_ids)} stale bot threads")


def main() -> None:
    """CLI entry: load findings, validate, dedup, publish to GitHub."""
    import argparse

    parser = argparse.ArgumentParser(description="Publish shard review findings")
    parser.add_argument("--pattern", required=True, help="Glob pattern for findings files")
    parser.add_argument("--pr-number", type=int, required=True, help="PR number")
    parser.add_argument("--repository", required=True, help="Repository (owner/name)")
    parser.add_argument("--commit-id", help="Commit ID for inline comments (optional)")
    parser.add_argument(
        "--baseline",
        default=DEFAULT_BASELINE_PATH,
        help=f"Adjudicated-findings baseline file (default: {DEFAULT_BASELINE_PATH})",
    )
    parser.add_argument(
        "--baseline-ref",
        default=None,
        help=(
            "Server-side git ref (BASE sha) to load the baseline from via "
            "gh api contents; empty = CI ref channel with BASE unresolved "
            "(no suppression, fail-closed); omitted = read --baseline from "
            "disk (local/testing)"
        ),
    )

    args = parser.parse_args()

    print(f"Loading findings from: {args.pattern}")
    findings = load_findings_files(args.pattern)

    if not findings:
        # T1 VAL-T1-001：零 findings = 通过态，也要携带机器可读 outcome
        # （workflows/守卫面有以本行为语义锚的契约测试，文案保留）。
        print("No findings to publish")
        print("\n" + json.dumps({"total_findings": 0, "outcome": "publish_success"}, indent=2))
        return

    print(f"Loaded {len(findings)} findings")

    # Deduplicate
    unique = deduplicate_findings(findings)
    print(f"After dedup: {len(unique)} findings")

    # Adjudicated baseline suppression（U2'）：设计项/误报降级披露，门禁读过滤后
    # 严重度。suppress_findings 恒为全量披露（不静默），active 才进门禁统计。
    # sh9 P1（PR-C #411 round-1）：主键命中+零片段 = 未确认报告留在 active
    # （fail-closed 吃门禁），unconfirmed 列表交 stats 机器可观测。
    # repository/head_sha 驱动双树键（head 侧窗口经 gh api 取，缺失=单树语义）。
    # baseline_ref 驱动条目信任边界（round-3 P1：三态原样透传，禁止 or None
    # 压缩——None=本地/测试磁盘模式；''=CI ref 通道但 BASE 未解析 → 空 table
    # fail-closed；sha=从服务端 ref 加载。压缩 ''→None 会把 CI 空值静默改道
    # 工作区磁盘路径，绕回 round-2 修掉的伪造基线洞）。
    active, suppress_findings, unconfirmed_findings = apply_adjudicated_baseline(
        unique,
        args.baseline,
        repository=args.repository,
        head_sha=args.commit_id,
        base_ref=args.baseline_ref,
    )
    if suppress_findings:
        print(
            f"Adjudicated baseline: {len(suppress_findings)} suppressed "
            f"({len(active)} remain active)"
        )
    else:
        print("Adjudicated baseline: no hits")
    if unconfirmed_findings:
        print(
            f"Adjudicated baseline: {len(unconfirmed_findings)} unconfirmed hit(s) at "
            "adjudicated location(s) — NOT suppressed (fail-closed), reported as blocking"
        )
    unique = active

    # 跨模块披露台账（刀1 1b M-PUB，披露不扣押）：open 条目无条件进披露分账
    # （零逐 finding 匹配、零抑制）；仅命中段谓词确认 + 条目 owning_module ==
    # finding 文件归属模块（本 PR 模块）时加压 blocking（自报命中非披露豁免）。
    # 台账加载走内置常量路径（CLI 零新参数，P7），ref 通道复用 --baseline-ref
    # 三态透传；读取失败按空表降级（披露面不连坐主流程）。
    ledger_disclosed, ledger_self_hits = ledger_disclosure_and_blockings(
        unique,
        DEFAULT_LEDGER_PATH,
        repository=args.repository,
        base_ref=args.baseline_ref,
    )
    if ledger_self_hits:
        escalated = 0
        for f in unique:
            hit_key = f"{f.get('file', '')}:{f.get('line', '')}"
            if hit_key in ledger_self_hits and f.get("severity") not in BLOCKING_SEVERITIES:
                # 加压进 blocking 维度（severity 承载门禁语义，词表内取 P1）：
                # 披露列表照记，门禁按 blocking 计数收口。
                f["severity"] = "P1"
                escalated += 1
        print(
            f"Cross-module ledger: {escalated} finding(s) hit an open entry owning this "
            "PR's module — escalated to blocking (self-reported hits are not disclosure-exempt)"
        )

    # Snapshot the full deduped set for safety-critical downstream consumers.
    # The inline-degrade below rebinds ``unique`` to the failed subset
    # (display-only: summary + stats). resolve_stale_bot_threads derives its
    # P0/P1 blocking_paths from the list it receives — feeding it the failed
    # subset would let a single inline 422 auto-resolve every P0/P1-anchored
    # active bot thread, including the just-posted ones. Guard 快照先于降级
    # 采集：unconfirmed 报告留在 active，必须计入 blocking 统计。
    guard_findings = list(unique)

    # Group by shard（round-capped 分支的统计输出也依赖它）
    by_shard = group_by_shard(unique)

    # Round-cap sentinel: count prior rounds from PR comments (fail-open)
    prior_rounds, _max_prior = scan_round_markers(args.pr_number, args.repository)
    round_number = next_review_round(prior_rounds)
    print(f"Review round: {round_number} (cap {MAX_REVIEW_ROUNDS})")
    round_capped = round_number > MAX_REVIEW_ROUNDS

    if round_capped:
        print(
            f"\nRound cap reached (round {round_number} > {MAX_REVIEW_ROUNDS}), "
            "skipping inline comments and posting terminal summary..."
        )
        post_terminal_summary(
            unique, args.pr_number, args.repository, round_number, suppressed=suppress_findings
        )
        print("\nAttaching needs-human label...")
        add_needs_human_label(args.pr_number, args.repository)
    else:
        # Post inline comments (batch of 50 max per GitHub API limit)
        if args.commit_id:
            print("\nPosting inline comments...")
            inline_success = 0
            inline_failed = []

            for f in unique[:50]:
                if post_inline_comment(f, args.pr_number, args.repository, args.commit_id):
                    inline_success += 1
                else:
                    inline_failed.append(f)

            print(f"Inline comments: {inline_success} posted, {len(inline_failed)} failed")

            # Degrade failed inline comments to summary
            if inline_failed:
                print("\nDegrading failed inline comments to summary...")
                unique = inline_failed
                by_shard = group_by_shard(unique)
        else:
            print("No commit-id provided, skipping inline comments")

        # Post summary comment
        print("\nPosting summary comment...")
        post_summary_comment(
            unique,
            args.pr_number,
            args.repository,
            by_shard,
            round_number,
            suppressed=suppress_findings,
        )

    # Auto-resolve stale bot threads（fail-open；P0/P1 active 保持 unresolved）
    # 收全量快照而非降级后的 unique：门禁路径集合必须来自本轮全部 findings。
    # off 信号传播日志放 main（发布完成面可读）；实际短路在函数入口。
    if resolve_disabled_from_env():
        print(f"\nResolve gate: {_RESOLVE_DISABLED_ENV} on — thread resolve skipped")
    else:
        print("\nResolving stale bot threads...")
    resolve_stale_bot_threads(args.pr_number, args.repository, guard_findings)

    # Output statistics（展示用 unique 可为 inline 降级子集；门禁统计必须来自 guard_findings）
    total_counts = count_by_severity(unique)
    blocking_count = count_blocking_findings(guard_findings)
    guard_counts = count_by_severity(guard_findings)
    # T1 三态可辨面：outcome 由退出码派生（EXIT_OUTCOME 单一真源）；usage 类
    # （argparse exit 2）不经过此路径，无 outcome 可标。
    outcome = EXIT_OUTCOME[str(EXIT_GATE_BLOCKING if blocking_count else EXIT_SUCCESS)]
    output = {
        "total_findings": len(unique),
        "review_round": round_number,
        "round_capped": round_capped,
        "outcome": outcome,
        "by_severity": total_counts,
        "adjudicated_suppressed": {
            "count": len(suppress_findings),
            "refs": sorted({f.get("suppression_ref", "") for f in suppress_findings}),
            # sh9 P1 可观测性：主键命中但零片段命中（措辞全新）的报告留在
            # blocking（不抑制），此处机器可读计数/锚点，供门禁告警与裁定复核。
            "unconfirmed": {
                "count": len(unconfirmed_findings),
                "refs": sorted({f.get("suppression_ref", "") for f in unconfirmed_findings}),
            },
        },
        # 跨模块披露台账（刀1 1b M-PUB）：披露不扣押——open 条目整体进披露
        # 列表（refs=fingerprint），零逐 finding 匹配零抑制；台账永不独立触发
        # exit 3，仅本模块命中加压经 blocking_findings 计数体现。
        "ledger_disclosed": {
            "count": len(ledger_disclosed),
            "refs": sorted(set(ledger_disclosed)),
        },
        "blocking_findings": {
            "count": blocking_count,
            "by_severity": {sev: guard_counts[sev] for sev in sorted(BLOCKING_SEVERITIES)},
        },
        "by_shard": {
            shard_id: {
                "count": len(fs),
                "by_severity": count_by_severity(fs),
            }
            for shard_id, fs in sorted(by_shard.items())
        },
    }
    print("\n" + json.dumps(output, indent=2))

    if blocking_count:
        # T1 三态：门禁拦截态独立于 infra 失败（exit 3 ≠ 1）。注解 title 承载
        # 类别（与 _fail_infra 的 infra_failure 注解可辨）；stats.outcome 机器
        # 可读。门禁刚性零变化：GitHub Actions 只区分零/非零，check 照红。
        print(
            f"::error::title=Droid Review gate_blocking::{blocking_count} blocking "
            "finding(s) (P0/P1) — droid-review check must fail",
            file=sys.stderr,
        )
        sys.exit(EXIT_GATE_BLOCKING)


if __name__ == "__main__":
    main()
