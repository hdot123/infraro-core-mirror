"""钥匙总管理台账契约锁（M2 key-registry · VAL-KEY-001）。

schema 一次定死：本文件硬编码的键集与词表常量与 docs/specs/key-registry.toml
逐一相等——增删键/轨道/词表必须同批改本测试（禁止二改 schema 单边漂移）。
含负对照：坏键/词表外定性/坏 track_ref/孤儿消费面/密钥值泄漏任一发生即红。

负对照不靠临时改真树文件（避免污染共享 tree 的并发风险），而是把登记文件
解析成 dict 后在内存中做最小变异，再喂给同一套校验函数——生产校验路径与
负对照路径共用同一实现，牙齿与真实检查完全一致。

对账面（expectedBehavior）：
  - test_repo_secrets_match_gh_secret_list：台账条目与 `gh secret list`
    实测名单一一对应（gh 不可用时退化为内置期望名单，一次定死）。
  - test_consumption_surface_reconciles：全仓 secrets.<名> 词边界 grep 与
    台账 consumes 行对账零缺漏（孤儿引用=红；登记多余行=红）。
"""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = REPO_ROOT / "docs/specs/key-registry.toml"

pytestmark = pytest.mark.business_policy

# ---------------------------------------------------------------------------
# schema 键集与词表（一次定死；改登记 schema 必须同批改这里）
# ---------------------------------------------------------------------------

TOP_LEVEL_KEYS = {
    "schema_version",
    "meta",
    "repo_secret",
    "dangling_name",
    "repo_variable",
    "mac_face",
    "onepassword_item",
}
META_KEYS = {
    "owner",
    "registry_kind",
    "value_policy",
    "revocation_ledger",
    "inventory_snapshot",
    "baseline",
    "inventory_date",
    "repo_secret_source",
}
REPO_SECRET_KEYS = {
    "name",
    "kind",
    "holder",
    "access",
    "nature",
    "status",
    "opens",
    "consumes",
    "notes",
    "track_ref",
}
DANGLING_KEYS = {"name", "reason", "status_note"}
REPO_VARIABLE_KEYS = {"name", "referenced"}
MAC_FACE_KEYS = {"id", "face", "holder", "access", "nature", "status", "opens", "members", "notes"}
MAC_MEMBER_KEYS = {"name", "consumer", "state"}
MAC_FACE_OPTIONAL_MEMBER_KEYS = {"length", "members"}
OP_ITEM_KEYS = {"item_name", "item_ref", "maps_to", "state"}

ACCESS_VALUES = {"read", "write", "read_write", "verify"}
NATURE_VALUES = {"use", "cap_change"}
STATUS_VALUES = {"active", "dormant", "zombie", "revoked"}
REPO_SECRET_KINDS = {
    "github_pat",
    "github_oauth_classic",
    "hmac_symmetric",
    "factory_cli_key",
    "linear_token",
    "cf_ai_gateway_run_token",
    "worker_gateway_key",
    "registry_basic_auth",
    "webhook_gateway_token",
    "platform_builtin",
}

# gh secret list 实测名单（2026-11-21 作废批后：装配 11 把删 GATEWAY_GW_TOKEN
# 2026-11-20T19:11:55Z → 10 把，hdot123/infraro-core）——一次定死；
# 同时作为 gh 不可用时的退化期望。gh 在线时以此表与 gh 双向对账。
GITHUB_REPO_EXPECTED_SECRETS = [
    "BOARD_TOKEN",
    "CCR_READER_TOKEN",
    "DISPATCH_STAMP_KEY",
    "DISPATCH_TOKEN",
    "DROID_REVIEW_RESOLVE_PAT",
    "FACTORY_API_KEY",
    "GO_GITHUB_RUN_TOKEN",
    "LINEAR_API_KEY",
    "MERGE_TOKEN",
    "WORKER_CI_KEY",
]

# 平台内建参考条目（不占 11 把编号，gh secret list 不含）。
PLATFORM_BUILTIN_NAMES = {"GITHUB_TOKEN"}

# 改能力钥匙「只盘不动」锁：这些名字在台账中必须仍是 cap_change 且本文件不
# 提供任何作废/轮换动作字段（动作面只允许在 key-ledger）。
CAP_CHANGE_IMMUTABLE = {
    "DISPATCH_TOKEN",
    "MERGE_TOKEN",
    "BOARD_TOKEN",
    "DISPATCH_STAMP_KEY",
    "FACTORY_API_KEY",
}

SCHEMA_VERSION = 1

# 消费面对账扫描面：词边界精确 secrets.<名>；扫描目录=执行/包/脚本面。
SCAN_DIRS = [".github", "actions", "scripts", "src", "substrate", "cf"]
SCAN_SUFFIXES = {".yml", ".yaml", ".py", ".sh", ".toml"}
# workflow_call 蛇形同值形态：独立显式登记（track_ref 指回大写名），不算孤儿。
SNAKE_CASE_ALIASES = {
    "dispatch_token": "DISPATCH_TOKEN",
    "linear_api_key": "LINEAR_API_KEY",
    "factory_api_key": "FACTORY_API_KEY",
    "worker_ci_key": "WORKER_CI_KEY",
    "go_github_run_token": "GO_GITHUB_RUN_TOKEN",
}

# 常见密钥值前缀族：全文件文本扫描（TOML 序列化后），零命中为铁律。
VALUE_LEAK_PREFIXES = (
    "ghp_",
    "gho_",
    "ghu_",
    "ghs_",
    "ghr_",
    "github_pat_",
    "fk-",  # Factory droid CLI key 形态
    "lina_",
    "sk-",
    "op_",  # 1P service account token 形态
)

# gh secret list 静态观察期：命令真实返回名才会采信（防 net 断言抖动）。
_GH_CACHE: list[str] | None = None


# ---------------------------------------------------------------------------
# 加载与校验（生产路径＝负对照路径共用）
# ---------------------------------------------------------------------------


def _load_registry() -> dict[str, Any]:
    with open(REGISTRY_PATH, "rb") as f:
        return tomllib.load(f)


def _validate(data: dict[str, Any]) -> None:
    assert set(data) == TOP_LEVEL_KEYS, (
        f"顶层键集漂移：多 {set(data) - TOP_LEVEL_KEYS} 少 {TOP_LEVEL_KEYS - set(data)}"
    )
    # 零密钥值铁律走共享实现：dict 序列化文本与原始文件文本同一扫描。
    _assert_no_value_leak_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True), "registry dict"
    )
    assert data["schema_version"] == SCHEMA_VERSION, "schema_version 必须为 1（一次定死）"

    meta = data["meta"]
    assert set(meta) == META_KEYS, f"meta 键集漂移：{set(meta) ^ META_KEYS}"
    assert meta["owner"] == "M-SPEC", "台账 owner 必须 M-SPEC（specs 面）"
    assert meta["registry_kind"] == "key-registry"
    assert meta["value_policy"] == "zero-values-names-and-metadata-only"
    assert meta["revocation_ledger"].endswith("key-ledger.md"), (
        "作废流水账指针必须指向 key-ledger.md（append-only）"
    )

    secrets = data["repo_secret"]
    assert len(secrets) == 11, (
        f"repo_secret 条目数必须 11（装配 11 把作废 GATEWAY_GW_TOKEN 后 10 把收口"
        f"＋1 条 platform_builtin 参考），现 {len(secrets)}"
    )
    names = [s["name"] for s in secrets]
    assert len(names) == len(set(names)), "repo_secret 重名"
    for entry in secrets:
        _validate_repo_secret(entry)

    core = {s["name"] for s in secrets if s["kind"] != "platform_builtin"}
    assert core == set(GITHUB_REPO_EXPECTED_SECRETS), (
        f"10 把收口名单漂移：差 {core ^ set(GITHUB_REPO_EXPECTED_SECRETS)}"
    )

    for d in data["dangling_name"]:
        assert set(d) == DANGLING_KEYS, f"dangling_name 键集漂移：{set(d) ^ DANGLING_KEYS}"
        assert d["name"] not in names, f"悬空名 {d['name']} 与在役条目冲突"
        assert d["reason"], "悬空名必须带 reason"

    for v in data["repo_variable"]:
        assert set(v) == REPO_VARIABLE_KEYS, (
            f"repo_variable 键集漂移：{set(v) ^ REPO_VARIABLE_KEYS}"
        )
        assert isinstance(v["referenced"], bool)

    for m in data["mac_face"]:
        assert set(m) == MAC_FACE_KEYS, f"mac_face 键集漂移：{set(m) ^ MAC_FACE_KEYS}"
        assert m["access"] in ACCESS_VALUES, f"{m['id']} access 词表外"
        assert m["nature"] in NATURE_VALUES, f"{m['id']} nature 词表外"
        assert m["status"] in STATUS_VALUES, f"{m['id']} status 词表外"
        for member in m["members"]:
            extra = set(member) - MAC_MEMBER_KEYS - MAC_FACE_OPTIONAL_MEMBER_KEYS
            assert not extra, f"{m['id']} member 坏键 {extra}"
            assert {"name", "consumer", "state"} <= set(member), f"{m['id']} member 缺必备键"
            for opt in set(member) & MAC_FACE_OPTIONAL_MEMBER_KEYS:
                if opt == "length":
                    assert isinstance(member[opt], int) and member[opt] > 0, (
                        f"{m['id']} length 必须正整数（掩码元数据）"
                    )
                else:
                    assert isinstance(member[opt], str)

    for o in data["onepassword_item"]:
        assert set(o) == OP_ITEM_KEYS, f"onepassword_item 键集漂移：{set(o) ^ OP_ITEM_KEYS}"
        assert o["state"], "1P 条目必须带 state"

    _validate_track_refs(data)
    _validate_cap_change_immutability(secrets)
    _validate_consumption_surface(data)


def _validate_repo_secret(entry: dict[str, Any]) -> None:
    assert set(entry) == REPO_SECRET_KEYS, (
        f"{entry['name']} 键集漂移：{set(entry) ^ REPO_SECRET_KEYS}"
    )
    assert entry["kind"] in REPO_SECRET_KINDS, f"{entry['name']} kind 词表外"
    assert entry["access"] in ACCESS_VALUES, f"{entry['name']} access 词表外"
    assert entry["nature"] in NATURE_VALUES, f"{entry['name']} nature 词表外"
    assert entry["status"] in STATUS_VALUES, f"{entry['name']} status 词表外"
    assert entry["holder"], f"{entry['name']} 缺持有人位置"
    assert entry["opens"], f"{entry['name']} 缺能开的门"
    assert isinstance(entry["consumes"], list), f"{entry['name']} consumes 必须列表"
    assert isinstance(entry["notes"], str)
    assert isinstance(entry["track_ref"], str)


def _validate_track_refs(data: dict[str, Any]) -> None:
    for entry in data["repo_secret"]:
        ref = entry["track_ref"]
        if ref:
            assert entry["name"].isupper() or entry["kind"] == "platform_builtin", (
                f"{entry['name']} 大写条目才可带 track_ref"
            )
            assert ref in SNAKE_CASE_ALIASES, f"{entry['name']} track_ref 词表外：{ref}"
            assert SNAKE_CASE_ALIASES[ref] == entry["name"], f"{entry['name']} track_ref 指向名不符"
        if entry["name"] in SNAKE_CASE_ALIASES.values():
            assert ref, f"{entry['name']} 存在蛇形同值形态但未带 track_ref"


def _validate_cap_change_immutability(secrets: list[dict[str, Any]]) -> None:
    by_name = {s["name"]: s for s in secrets}
    for name in CAP_CHANGE_IMMUTABLE:
        assert name in by_name, f"改能力钥匙 {name} 缺登记"
        assert by_name[name]["nature"] == "cap_change", f"{name} 必须定性 cap_change"
        assert by_name[name]["status"] == "active", f"{name} 在役（只盘不动）"


def _assert_no_value_leak_text(text: str, source: str) -> None:
    for prefix in VALUE_LEAK_PREFIXES:
        assert prefix not in text, f"疑似密钥值泄漏（{source}）：前缀 {prefix}"


# ---------------------------------------------------------------------------
# 消费面对账（grep 全量 secrets. 引用 ↔ 台账 consumes 行，零缺漏）
# ---------------------------------------------------------------------------


def _scan_consumption_surface() -> dict[str, list[str]]:
    """词边界精确扫描执行/包/脚本面全部 secrets.<名> 行引用。"""
    found: dict[str, list[str]] = {}
    all_names = [*GITHUB_REPO_EXPECTED_SECRETS, *SNAKE_CASE_ALIASES, "GITHUB_TOKEN"]
    for d in SCAN_DIRS:
        base = REPO_ROOT / d
        if not base.is_dir():
            continue
        for dirpath, _, filenames in os.walk(base):
            for fn in filenames:
                p = Path(dirpath) / fn
                if p.suffix not in SCAN_SUFFIXES:
                    continue
                try:
                    lines = p.read_text(encoding="utf-8").splitlines()
                except UnicodeDecodeError:
                    continue
                rel = p.relative_to(REPO_ROOT).as_posix()
                for i, line in enumerate(lines, 1):
                    for name in all_names:
                        if re.search(rf"(?<![A-Za-z0-9_])secrets\.{name}\b", line):
                            found.setdefault(name, []).append(f"{rel}:{i}")
    return found


def _validate_consumption_surface(data: dict[str, Any]) -> None:
    found = _scan_consumption_surface()
    by_name = {s["name"]: s for s in data["repo_secret"]}
    # 每把一行清单全量对账：actual = 大写精确命中 ＋ 蛇形同值形态命中
    # （SNAKE_CASE_ALIASES：key=蛇形名，value=大写名），expected = 台账 consumes。
    for name in [*GITHUB_REPO_EXPECTED_SECRETS, "GITHUB_TOKEN"]:
        entry = by_name.get(name)
        assert entry is not None, f"扫描名 {name} 缺台账条目"
        alias_hits: list[str] = []
        for snake, upper in SNAKE_CASE_ALIASES.items():
            if upper == name:
                alias_hits.extend(found.get(snake, []))
        expected = sorted(entry["consumes"])
        actual = sorted(found.get(name, [])) + sorted(alias_hits)
        assert sorted(actual) == expected, (
            f"{name} 消费面对账缺漏：孤儿（grep 有账无）="
            f"{sorted(set(actual) - set(expected))}，幽灵（账有 grep 无）="
            f"{sorted(set(expected) - set(actual))}"
        )

    # 孤儿名：grep 命中但台账无条目（含蛇形）即红。
    known = set(GITHUB_REPO_EXPECTED_SECRETS) | set(SNAKE_CASE_ALIASES) | {"GITHUB_TOKEN"}
    orphans = set(found) - known
    assert not orphans, f"孤儿 secrets 引用名（台账未登记）：{sorted(orphans)}"


# ---------------------------------------------------------------------------
# gh secret list 实测对账
# ---------------------------------------------------------------------------


def _gh_secret_list() -> list[str] | None:
    global _GH_CACHE
    if _GH_CACHE is not None:
        return _GH_CACHE
    repo = os.environ.get("GITHUB_REPO", "hdot123/infraro-core")
    try:
        out = subprocess.run(
            ["gh", "secret", "list", "-R", repo],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        _GH_CACHE = []
        return None
    if out.returncode != 0:
        _GH_CACHE = []
        return None
    names = [line.split()[0] for line in out.stdout.splitlines() if line.strip()]
    _GH_CACHE = names
    return names


def _load_and_validate() -> dict[str, Any]:
    data = _load_registry()
    _validate(data)
    return data


def test_schema_keys_frozen():
    """顶层/条目键集与硬编码常量逐一相等。"""
    _load_and_validate()


def test_repo_secrets_match_gh_secret_list():
    """台账 10 把（作废批后）与 gh secret list 实测名单一一对应（双向）。"""
    data = _load_registry()
    core = sorted(s["name"] for s in data["repo_secret"] if s["kind"] != "platform_builtin")
    assert core == sorted(GITHUB_REPO_EXPECTED_SECRETS)
    live = _gh_secret_list()
    if live is None:
        pytest.skip("gh secret list 不可用（离线/未认证）——以内置期望名单为准")
    assert sorted(live) == core, (
        f"gh 实测与台账漂移：gh 有账无={sorted(set(live) - set(core))}，"
        f"账有 gh 无={sorted(set(core) - set(live))}"
    )


def test_consumption_surface_reconciles():
    """全仓 secrets. 词边界 grep 与台账 consumes 行零缺漏（孤儿=红/幽灵=红）。"""
    _load_and_validate()


def test_zombie_and_dangling_bookkeeping():
    """作废/悬空/孤儿变量登记：GW 已作废转悬空防复活＋悬空名不复活＋孤儿变量在册。"""
    data = _load_registry()
    names = {s["name"] for s in data["repo_secret"]}
    assert "GATEWAY_GW_TOKEN" not in names, (
        "GATEWAY_GW_TOKEN 已于 2026-11-20T19:11:55Z 删除（zombie-revocations 授权面），"
        "repo_secret 不得再登记（回读缺席铁律）"
    )
    danglers = {d["name"] for d in data["dangling_name"]}
    assert "GATEWAY_GW_TOKEN" in danglers, "GW 已作废须转悬空表（防幽灵复活）"
    gw = next(d for d in data["dangling_name"] if d["name"] == "GATEWAY_GW_TOKEN")
    assert "2026-11-20T19:11:55Z" in gw["reason"], "GW 悬空行须带作废时点与回读指针"
    rb = next(d for d in data["dangling_name"] if d["name"] == "RELEASE_BROADCAST_TOKEN")
    assert "已退役" in rb["reason"], "RELEASE_BROADCAST_TOKEN 悬空行须登记 hooks 侧退役状态"
    assert by_name_status(data, "DROID_REVIEW_RESOLVE_PAT") == "dormant"
    assert {
        "N8N_CI_TOKEN",
        "N8N_CI_WEBHOOK_URL",
        "INFRA_WATCH_GH_PAT",
        "BAILIAN_API_KEY",
        "RELEASE_BROADCAST_TOKEN",
        "CF_ACCESS_CLIENT_ID",
        "CF_ACCESS_CLIENT_SECRET",
        "LUMIVANE_KONG_KEY",
    } <= danglers
    orphan_vars = {v["name"] for v in data["repo_variable"] if not v["referenced"]}
    assert {
        "AUTOFIX_AUTO_ENABLED",
        "SHARD_MAX_FILES",
        "SHARD_MAX_LINES",
        "SHARD_MAX_PARALLEL",
        "SHARD_TIMEOUT_MINUTES",
        "WEBHOOK_NOTIFY_STRICT",
    } <= orphan_vars
    # PR_QUEUE_KILL_SWITCH 已随 pr_queue_controller 退役批销账
    # （2026-11-25，step5 M2 VAL-M2-004）：repo_variable 表零该条目——
    # 重新登记即红（防幽灵变量回潮；复活须走退役哨文档化通道＋台账同步）。
    assert "PR_QUEUE_KILL_SWITCH" not in {v["name"] for v in data["repo_variable"]}


def by_name_status(data: dict[str, Any], name: str) -> str:
    return {s["name"]: s["status"] for s in data["repo_secret"]}[name]


def test_mac_faces_and_1p_family_complete():
    """轨 2/轨 3 覆盖断言：Mac 散钥面 9 面＋1P GitHub 族 13 条目。"""
    data = _load_registry()
    mac_ids = {m["id"] for m in data["mac_face"]}
    assert mac_ids == {
        "hooks-verify-values",
        "launchd-plaintext",
        "mcp-json-bootstrap",
        "byom-keys",
        "mac-keyring-gh",
        "repositories-yml",
        "auth-v2-family",
        "webhook-backup-copies",
        "cf-worker-wrangler-secrets",
    }
    hooks = next(m for m in data["mac_face"] if m["id"] == "hooks-verify-values")
    hook_names = {mem["name"] for mem in hooks["members"]}
    assert {
        "X-Webhook-Token",
        "X-Gitlab-Token",
        "X-Wiki-Token",
        "X-CI-Secret",
        "X-Error-Token",
        "X-Posthog-Token",
        "X-CI-Token",
        "X-Release-Token",
        "X-Linear-Signature",
    } <= hook_names
    x_release = next(mem for mem in hooks["members"] if mem["name"] == "X-Release-Token")
    assert x_release["state"] == "retired", (
        "X-Release-Token 死腿验签值 2026-11-21 已退役（hooks.json 条目摘除＋回读缺席），"
        "state 必须为 retired"
    )
    op_items = [o["item_name"] for o in data["onepassword_item"]]
    assert len(op_items) == 13 and len(set(op_items)) == 13
    assert any("dispatch-token-automerge" in n for n in op_items)
    assert any("h0-diag-throwaway" in n for n in op_items)


def test_value_leak_scan():
    """零密钥值铁律：原始文件文本与解析 dict 双路扫描密钥值前缀族，零命中。"""
    _assert_no_value_leak_text(REGISTRY_PATH.read_text(encoding="utf-8"), "registry file")
    data = _load_registry()
    _assert_no_value_leak_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True), "registry dict"
    )


def test_revocation_ledger_exists_and_append_only_shape():
    """key-ledger.md 在树＋append-only 形制（时戳流水账头；无删除动作语义）。"""
    ledger = REPO_ROOT / "evidence/hardening-phase1-2026-11-20/key-ledger.md"
    assert ledger.is_file(), "key-ledger.md 必须随本 feature 落树"
    head = ledger.read_text(encoding="utf-8")[:800]
    assert "append-only" in head


# ---------------------------------------------------------------------------
# 负对照（内存变异 → 同一套校验函数，生产路径与负路径共用实现）
# ---------------------------------------------------------------------------


def _negative(mutate):
    data = copy.deepcopy(_load_registry())
    mutate(data)
    with pytest.raises(AssertionError):
        _validate(data)


def test_negative_extra_repo_secret_rejected():
    """多出一把 gh 名单外 secret 即红。"""
    _negative(
        lambda d: d["repo_secret"].append(
            {
                "name": "GHOST_TOKEN",
                "kind": "github_pat",
                "holder": "x",
                "access": "read",
                "nature": "use",
                "status": "active",
                "opens": "x",
                "consumes": [],
                "notes": "",
                "track_ref": "",
            }
        )
    )


def test_negative_missing_secret_rejected():
    """少登记一把即红。"""
    _negative(
        lambda d: d["repo_secret"].__delitem__(
            next(i for i, s in enumerate(d["repo_secret"]) if s["name"] == "CCR_READER_TOKEN")
        )
    )


def test_negative_bad_nature_rejected():
    """定性词表外即红。"""
    _negative(lambda d: d["repo_secret"][0].update({"nature": "maybe"}))


def test_negative_bad_status_rejected():
    """状态词表外即红。"""
    _negative(lambda d: d["repo_secret"][0].update({"status": "retired"}))


def test_negative_bad_track_ref_rejected():
    """track_ref 指向名不符即红。"""
    _negative(lambda d: d["repo_secret"][0].update({"track_ref": "worker_ci_key"}))


def test_negative_orphan_consumption_rejected():
    """账有 grep 无（幽灵消费面）即红。"""
    _negative(lambda d: d["repo_secret"][9]["consumes"].append("scripts/nope.py:1"))


def test_negative_cap_change_flipped_rejected():
    """改能力钥匙被改定性为 use 即红（只盘不动锁）。"""
    _negative(lambda d: d["repo_secret"][0].update({"nature": "use"}))


def test_negative_value_leak_rejected():
    """登记文本出现密钥值前缀即红。"""
    _negative(lambda d: d["repo_secret"][0].update({"notes": "token ghp_sample1234567890"}))
