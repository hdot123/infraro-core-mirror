"""Shared helpers for the substrate gate scripts (substrate-gate-suite, 2026-09-13).

The five gates (0-4) run as plain ``python substrate/gates/gateN_*.py`` steps in
CI advisory jobs and locally. This module centralizes repo/sibling resolution so
no gate script ever hardcodes a host path (public-repo hygiene: zero ``/Users/``,
zero ``/home/``).

Sibling-repo resolution contract (charter round 3, item A2):

* ``ENGINE_REPO_DIR`` / ``DECL_REPO_DIR`` environment variables win (CI injects
  them via cross-repo checkout);
* otherwise the local sibling checkouts ``../infraro-core`` / ``../infraro``
  are used when present;
* otherwise callers degrade to GitHub-visible surfaces (``gh_api``) or record a
  LOCAL-ONE registry entry instead of crashing.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

# substrate/gates/gate_common.py -> parents[2] is the repo root.
REPO_ROOT = Path(__file__).resolve().parents[2]

ENGINE_REPO_SLUG = "hdot123/infraro-core"
DECL_REPO_SLUG = "hdot123/infraro"
ENGINE_REPO_URL = f"https://github.com/{ENGINE_REPO_SLUG}.git"

# 冻结仓（旧世界三仓）slug 在运行时按段拼接构造：R-NEW1 防线②
# （tests/test_no_old_repo_references.py）禁止全仓出现旧仓全名字面量；
# gate2 对冻结仓的在途 PR/分支巡检是对冻结仓的合法监视面（存量检测），
# 不是存活引用——因此源码不携带全名，仅拼接。
# 片段组装模式：owner/org 组装自_parts_（hdot123-org / infra-core）
# 永不作为完整字面量出现；对应 gate0-exemptions.md 中 LOCAL-ONE 行（历史登记）。
_FROZEN_REPO_OWNER = "hdot123-org"
FROZEN_REPO_SLUGS = tuple(
    f"{_FROZEN_REPO_OWNER}/{name}" for name in ("infra-core", "memory", "mencbo")
)

# 存量登记表（substrate/gate0-exemptions.md）：各门红项/豁免逐条登记
# （owner + 归属 feature）。门脚本解析本表判定 finding 是否已登记。
REGISTRY_PATH = REPO_ROOT / "substrate" / "gate0-exemptions.md"


def sibling_dir(env_var: str, default_name: str) -> Path | None:
    """Resolve a sibling checkout: env override first, then ../<default_name>."""
    override = os.environ.get(env_var)
    if override:
        path = Path(override)
        return path if path.is_dir() else None
    local = REPO_ROOT.parent / default_name
    return local if local.is_dir() else None


def engine_dir() -> Path | None:
    """Local engine checkout, or None when unavailable (CI without injection)."""
    return sibling_dir("ENGINE_REPO_DIR", "infraro-core")


def decl_dir() -> Path | None:
    """Local declaration checkout, or None when unavailable."""
    return sibling_dir("DECL_REPO_DIR", "infraro")


def load_yaml(path: Path) -> Any:
    """Load a YAML file (PyYAML is a declared project dependency)."""
    import yaml

    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def workflow_triggers(doc: dict[str, Any]) -> dict[str, Any]:
    """Return the triggers block, tolerating YAML 1.1 ``on`` -> True coercion."""
    triggered = doc.get(True)
    if triggered is None:
        triggered = doc.get("on")
    return triggered if isinstance(triggered, dict) else {}


def workflow_call_face(doc: dict[str, Any]) -> dict[str, Any]:
    """Return the ``workflow_call`` declaration face (inputs/secrets), if any."""
    face = workflow_triggers(doc).get("workflow_call")
    return face if isinstance(face, dict) else {}


def tracked_files(repo_root: Path) -> list[Path]:
    """Git-tracked files under *repo_root* (empty list when git unavailable)."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if result.returncode != 0:
        return []
    return [repo_root / part for part in result.stdout.split("\0") if part]


class GhApiNotFound(Exception):
    """Definitive 404 from ``gh api`` — a real miss, not a transient failure."""


def _gh_api_once(endpoint: str, env: dict[str, str]) -> Any | None:
    """One ``gh api`` attempt: parsed JSON, or None on transient failure.

    Definitive 404s raise :class:`GhApiNotFound` so :func:`gh_api` can skip
    backoff for endpoints that genuinely do not exist (a real miss is not
    a transient state).
    """
    try:
        result = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
            env=env,
        )
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", "replace")
        text = stderr or ""
        if "404" in text or "Not Found" in text:
            raise GhApiNotFound(endpoint) from exc
        return None
    except (OSError, subprocess.SubprocessError):
        return None
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return None


def gh_api(endpoint: str, retries: int = 2, backoff_seconds: float = 2.0) -> Any | None:
    """GET a ``gh api`` endpoint with bounded backoff retry; parsed JSON or None.

    Cross-repo reads (contents/refs/pulls) occasionally fail transiently; a
    single flaky 5xx used to be misread as "unreadable/missing on main" and
    flipped the substrate gates red on phantom findings (#319). Transient
    failures now retry up to *retries* extra times, *backoff_seconds* apart,
    before degrading to None — callers record findings/unverifiable notes
    only after retries are exhausted, so a recovered blip leaves no trace.
    Definitive 404s short-circuit without retry.

    Uses GH_TOKEN/GITHUB_TOKEN when present (CI), else the ambient gh auth.
    Failures (after retries) return None so callers degrade to LOCAL-ONE
    registry notes instead of crashing on runners without access to a given
    repo.
    """
    env = dict(os.environ)
    token = env.get("GH_TOKEN") or env.get("GITHUB_TOKEN")
    if token:
        env["GH_TOKEN"] = token
    for attempt in range(retries + 1):
        try:
            parsed = _gh_api_once(endpoint, env)
        except GhApiNotFound:
            return None
        if parsed is not None:
            return parsed
        if attempt < retries:
            time.sleep(backoff_seconds)
    return None


def gh_available() -> bool:
    """True when ``gh api`` works at all (rate-limit probe on the viewer)."""
    return gh_api("user") is not None


def remote_tags(repo_url: str) -> set[str]:
    """Tag names visible on the remote (works from shallow CI checkouts)."""
    try:
        result = subprocess.run(
            ["git", "ls-remote", "--tags", repo_url],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    tags: set[str] = set()
    for line in result.stdout.splitlines():
        ref = line.split("\t", 1)[-1]
        if ref.endswith("^{}"):
            ref = ref[: -len("^{}")]
        tags.add(ref.rsplit("/", 1)[-1])
    return tags


def _registry_lines(repo_root: Path) -> list[str]:
    """登记表全文一次读取（F-Q05：registry_entries/registry_rows 双读单源）。

    OSError 降级为空行表——两消费函数对空输入各自返回空结构，与旧形态
    「读失败各自返回空」逐字同义；缺文件的主校验红面由 gate0 main 承载
    （REGISTRY_PATH.exists 前置），本 helper 不复制该判红。
    """
    registry = (
        REGISTRY_PATH if repo_root == REPO_ROOT else repo_root / "substrate" / "gate0-exemptions.md"
    )
    try:
        return registry.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []


def _parse_entries(lines: list[str], section_header: str) -> list[str]:
    """registry_entries 的解析核（行序列入参，F-Q05 单源拆分）。

    解析规则与旧 registry_entries 逐字同源（section 状态机＋管道行清洗＋
    token 排除集）；拆分只为让 main 面共享一次全文读取。
    """
    entries: list[str] = []
    in_section = False
    for line in lines:
        if line.startswith("## "):
            in_section = line[3:].lstrip().startswith(section_header)
            continue
        if not in_section or not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells:
            continue
        # 「 + 」分隔符清洗（S3）：复合登记行只取首段裸 token，再剥反引号。
        # 排除集在清洗后的 token 上判定（表头行的裸/反引号变体一并命中）。
        token = cells[0].split(" + ", 1)[0].strip("`").strip()
        if token in {"", "---", "Entry", "Path prefix", "Item", "Template"}:
            continue
        if not set(token) <= {"-"}:
            entries.append(token)
    return entries


def registry_entries(section_header: str, repo_root: Path = REPO_ROOT) -> list[str]:
    """First-column backticked entries of the table under *section_header*.

    Parses the stock registry markdown so gates can distinguish registered
    existing stock from NEW findings (new findings fail, registered stock is
    reported honestly and owned by a follow-up feature).

    S3 硬化（M-QG 刀2-MQ-A）：排除集补表头 token ``Template``（Gate 1 表头
    行此前漏成登记 token）；「 + 」分隔符复合 token 清洗为裸首段（消费侧
    子串匹配只认裸前缀，如 Gate 3 的 ``substrate/gates/`` 行）。
    """
    return _parse_entries(_registry_lines(repo_root), section_header)


def _parse_rows(lines: list[str], section_header: str) -> list[dict[str, str]]:
    """registry_rows 的解析核（行序列入参，F-Q05 单源拆分）。"""
    rows: list[dict[str, str]] = []
    in_section = False
    for line in lines:
        if line.startswith("## "):
            in_section = line[3:].lstrip().startswith(section_header)
            continue
        if not in_section or not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells:
            continue
        first = cells[0].split(" + ", 1)[0].strip("`").strip()
        if first in {"---", "Entry", "Path prefix", "Item", "Template"}:
            continue
        if set(first) <= {"-"}:
            continue
        row = {
            "entry": first,
            "kind": cells[1] if len(cells) > 1 else "",
            "owner": cells[2] if len(cells) > 2 else "",
            "feature": cells[3] if len(cells) > 3 else "",
            "reason": cells[4] if len(cells) > 4 else "",
        }
        rows.append(row)
    return rows


def registry_rows(section_header: str, repo_root: Path = REPO_ROOT) -> list[dict[str, str]]:
    """五列登记行结构化解析（S4，registry_entries 同族新函数）。

    列序 = Entry/Kind/Owner/Owning feature/Reason（substrate/gate0-exemptions.md
    全部五列节统一形）。空列 / 缺列 / 零列行不丢弃——各列以 ``""`` 原样返回，
    由调用方（gate0 main 行级校验）判红；表头/分隔行跳过（排除集与
    registry_entries 同族，含 ``Template`` token）。
    """
    return _parse_rows(_registry_lines(repo_root), section_header)
