"""老链切换件本地断言（fd-oldchain-cutover — VAL-FD-106）。

直狠版裁定 2026-11-06（承 M-HOOK 口径与 GDR-01）：切换点（刀0.6 施工 PR）起
droid-task 执行器白名单仅收 github-frontdoor，linear-gateway/error-gateway
两老 kind 拒收。本文件钉三面：

- ① 老 kind 分支零残留（VAL-FD-106①，rg 口径的 pytest 断言化）：白名单判断面、
  Build prompt 分支面老 kind 字面零残留；仅两类留存合法——注释、字节冻结死条件
  （Gate A / inflight 帽闸 / 失败兜底复查，VAL-FD-004 零改动锁定，无老 kind 单
  可进闸=天然不可达）与白名单拒绝文案（宣告退役留痕）。
- ③ 1.5′ 本地负向 fixture（VAL-FD-106③，VAL-FD-104 的可本地证明部分）：把
  droid-task.yml「Validate payload」run 脚本原样取出在本地 bash 执行（与 GitHub
  run 同一校验逻辑），老 kind payload 必须 exit 1 且 ::error 拒绝留痕可查；
  Validate payload 是 job 第一步 → 老 kind 单在任何 checkout/droid exec 之前
  被拒（零执行的结构面）。现场「零 run」断言归 fd-live-acceptance（VAL-FD-104）。
- ② 出站派发关+outbox 腿退役登记（R1 Worker 代发 dispatch / webhook outbox
  必达投递 / 失败重投；M-HOOK 口径：关出站、删重投、三轻活保留：收件验签/
  记生命日记/观测对账）为仓外 mission 工件（retirement-register.md），不入仓内
  断言面——退役执行归属刀9（M-HOOK 降史官改造），本刀只做登记留痕。

TDD 红→绿证据：本文件先于「切换件核验」落库，对 pre-cutover 基线（origin/main
@ e024cbc，老链仍活）跑出预期红（老 kind 被放行、老分支在册），对切换点
（feat/frontdoor-knife06 @ 3d745e6）全绿。
"""

import json
import os
import re
import subprocess
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"

OLD_KIND_RE = re.compile(r"linear-gateway|error-gateway")

# 字节冻结死条件（VAL-FD-004「Gate A 零改动」锁定面；切换点后无老 kind 单可进
# 闸，条件恒假=天然不可达。清理归属后续刀位，本刀零触碰）。
FROZEN_DEAD_CODE_LINES = frozenset(
    {
        # Gate A 硬闸（Pre-flight (Linear Gate A)）步骤条件
        "if: github.event.client_payload.kind == 'linear-gateway'",
        # inflight 帽闸（Pre-flight (Inflight cap)）折叠条件首行
        "github.event.client_payload.kind == 'linear-gateway'",
        # 失败兜底第二闸（INFRA-1034 复查，不可达的死守卫）
        'if [ "$P_KIND" = "linear-gateway" ] && [ -n "${LINEAR_API_KEY:-}" ] '
        '&& [ -n "${P_IDENTIFIER:-}" ]; then',
    }
)

# 白名单拒绝文案前缀（宣告退役留痕——1.5′「拒绝记录可查」的载体行）
REJECT_TRACE_PREFIX = 'echo "::error::Invalid kind:'


def _load(path: Path) -> dict:
    """Load YAML, handling the on: → True pitfall."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path.name} must parse to a mapping"
    return data


def _steps_by_name(steps: list[dict]) -> dict[str, dict]:
    """Index steps by name for easy lookup."""
    return {s.get("name", ""): s for s in steps}


def _validate_payload_run() -> str:
    """取出 droid-task.yml「Validate payload」步的 run 脚本原文。"""
    data = _load(WORKFLOW)
    step = _steps_by_name(data["jobs"]["execute"]["steps"])["Validate payload"]
    return step["run"]


# ── ① 老 kind 分支零残留（VAL-FD-106①）─────────────────────────────────


class TestOldKindResidualSweep:
    """切换点清面完整性：decision/branch 面老 kind 零残留。"""

    def test_no_old_kind_build_prompt_branches(self):
        """两老 kind Build prompt 分支已删面，Build prompt 恰一（前门）"""
        data = _load(WORKFLOW)
        names = {s.get("name", "") for s in data["jobs"]["execute"]["steps"]}
        assert "Build prompt (error-gateway)" not in names, (
            "老分支 Build prompt (error-gateway) 必须已删面（老链停收）"
        )
        assert "Build prompt (linear-gateway)" not in names, (
            "老分支 Build prompt (linear-gateway) 必须已删面（老链停收）"
        )
        build = sorted(n for n in names if n.startswith("Build prompt"))
        assert build == ["Build prompt (github-frontdoor)"], (
            f"切换点后 Build prompt 只能是前门分支，got: {build}"
        )

    def test_no_old_kind_code_lines_outside_frozen_faces(self):
        """全文件老 kind 字面清点：非注释行只能是冻结死条件或拒绝留痕文案"""
        unmatched: list[str] = []
        for no, line in enumerate(WORKFLOW.read_text(encoding="utf-8").splitlines(), 1):
            if not OLD_KIND_RE.search(line):
                continue
            stripped = line.strip()
            if stripped.startswith("#") or stripped in FROZEN_DEAD_CODE_LINES:
                continue
            if stripped.startswith(REJECT_TRACE_PREFIX):
                continue
            unmatched.append(f"{no}: {stripped}")
        assert unmatched == [], (
            "老 kind 代码面残留（切换点应零残留；仅注释/冻结死条件/拒绝文案可留存）:\n"
            + "\n".join(unmatched)
        )

    def test_validate_whitelist_decision_is_frontdoor_only(self):
        """Validate 白名单判断面仅 github-frontdoor（老 kind 判或/判等字面零命中）"""
        run = _validate_payload_run()
        assert '"$KIND" != "github-frontdoor"' in run, "白名单判断面必须只认 github-frontdoor"
        for literal in (
            '"$KIND" != "error-gateway"',
            '"$KIND" != "linear-gateway"',
            '"$KIND" == "error-gateway"',
            '"$KIND" == "linear-gateway"',
        ):
            assert literal not in run, f"老 kind 判断字面残留: {literal}"

    def test_reject_trace_announces_retirement(self):
        """拒绝文案宣告退役并点名两老 kind（1.5′「拒绝记录可查」的文案载体）"""
        run = _validate_payload_run()
        assert "retired at the knife06 cutover" in run
        assert "linear-gateway/error-gateway" in run


# ── ③ 1.5′ 本地负向 fixture（VAL-FD-106③）──────────────────────────────


def _task_payload(kind: str) -> dict:
    """工单 payload fixture（context 同时携带两种历史老 kind 的字段形）。"""
    return {
        "kind": kind,
        "task_id": f"oldchain-fixture-{kind}",
        "repo": "acme/fixture-repo",
        "context": {
            "identifier": "INFRA-9001",
            "team_key": "TASK",
            "title": "[evolution] 老链切换负向 fixture（不存在的卡）",
            "error_type": "fixture_error",
            "method": "fixture",
            "failed_event": "00000000-0000-0000-0000-000000000000",
        },
    }


CAST_FIXTURE_KEY = "oldchain-fixture-cast-key"


def _validate_env(payload: dict) -> dict[str, str]:
    """payload → Validate 步 env 面（与 workflow env 映射同形）。

    P8-M2：执行器铸造口校验上线后，合法铸单（前门/空位放行）payload 携带
    cast-stamp（HMAC，键=DISPATCH_STAMP_KEY 值——A2 密钥分离后的独立验签
    密钥，2026-11-12）。回放夹具同构供给：以夹具键算
    stamp、写事件文件（GITHUB_EVENT_PATH 指向），与 GitHub run 的注入形态
    逐面对齐——验签块消费的三个面（stamp/key/event）缺一不可。
    """
    import hashlib
    import hmac
    import tempfile

    ctx = payload.get("context", {})
    stamped = dict(payload)
    stamped.pop("cast_stamp", None)
    canonical = json.dumps(stamped, sort_keys=True, separators=(",", ":"))
    stamp = hmac.new(
        CAST_FIXTURE_KEY.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    stamped["cast_stamp"] = stamp
    # 每次调用独立事件文件：CI pytest 并行（xdist -n8）下共享固定 /tmp 路径
    # 会被并发 worker 互相覆写（bash 读到他人事件 → HMAC mismatch 假红）。
    fd, event_path = tempfile.mkstemp(prefix="oldchain-validate-event-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"client_payload": stamped}, fh, ensure_ascii=False)
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "KIND": payload["kind"],
        "TASK_ID": payload["task_id"],
        "REPO": payload["repo"],
        "P_ROLE": payload.get("role", ""),
        "P_IDENTIFIER": ctx.get("identifier", ""),
        "P_TEAM_KEY": ctx.get("team_key", ""),
        "P_TITLE": ctx.get("title", ""),
        "P_ERROR_TYPE": ctx.get("error_type", ""),
        "P_METHOD": ctx.get("method", ""),
        "P_FAILED_EVENT": ctx.get("failed_event", ""),
        "P_CAST_STAMP": stamp,
        "P_CAST_KEY": CAST_FIXTURE_KEY,
        "GITHUB_EVENT_PATH": event_path,
    }


def _run_validate_script(env: dict[str, str]) -> subprocess.CompletedProcess:
    """原样执行 Validate 步 run 脚本（本地 bash，与 GitHub run 同一逻辑）。"""
    return subprocess.run(
        ["bash", "-c", _validate_payload_run()],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


class TestOldKindNegativeFixture:
    """老 kind payload → 拒收留痕（真·行为执行，非字面断言）。"""

    def test_validate_payload_is_first_step_zero_exec_for_old_kinds(self):
        """Validate payload 是 job 第一步：老 kind 单在任何 checkout/exec 前被拒"""
        data = _load(WORKFLOW)
        steps = data["jobs"]["execute"]["steps"]
        assert steps[0].get("name") == "Validate payload", (
            "Validate payload 必须是 job 第一步（老 kind 单在零副作用面即拒，零执行）"
        )

    def test_linear_gateway_payload_rejected_with_trace(self):
        """linear-gateway 老卡 payload → exit≠0 + ::error 退役留痕"""
        rc = _run_validate_script(_validate_env(_task_payload("linear-gateway")))
        combined = rc.stdout + rc.stderr
        assert rc.returncode != 0, (
            f"linear-gateway 老 payload 必须拒收（exit≠0），stdout={rc.stdout!r}"
        )
        assert "::error::Invalid kind" in combined, f"拒绝留痕缺失，output={combined!r}"
        assert "retired at the knife06 cutover" in combined, (
            f"退役宣告文案缺失，output={combined!r}"
        )

    def test_error_gateway_payload_rejected_with_trace(self):
        """error-gateway 老卡 payload → exit≠0 + ::error 退役留痕"""
        rc = _run_validate_script(_validate_env(_task_payload("error-gateway")))
        combined = rc.stdout + rc.stderr
        assert rc.returncode != 0, (
            f"error-gateway 老 payload 必须拒收（exit≠0），stdout={rc.stdout!r}"
        )
        assert "::error::Invalid kind" in combined, f"拒绝留痕缺失，output={combined!r}"
        assert "retired at the knife06 cutover" in combined, (
            f"退役宣告文案缺失，output={combined!r}"
        )

    def test_frontdoor_payload_admitted_control(self):
        """对照组：github-frontdoor（role=developer）payload 过白名单放行"""
        payload = _task_payload("github-frontdoor")
        payload["role"] = "developer"
        rc = _run_validate_script(_validate_env(payload))
        assert rc.returncode == 0, (
            f"github-frontdoor 对照组必须放行，stdout={rc.stdout!r} stderr={rc.stderr!r}"
        )
        assert "✓ Payload validated" in rc.stdout

    def test_frontdoor_payload_without_role_rejected(self):
        """前门单缺 role → 纵深校验拒收（exit≠0 + ::error）"""
        payload = _task_payload("github-frontdoor")  # 无 role 字段
        rc = _run_validate_script(_validate_env(payload))
        combined = rc.stdout + rc.stderr
        assert rc.returncode != 0, "缺 role 的前门 payload 必须拒收"
        assert "::error::github-frontdoor requires payload.role" in combined, (
            f"role 缺失拒绝留痕缺失，output={combined!r}"
        )
