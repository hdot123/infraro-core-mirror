"""刀6-M3（M-CAP）T2：droid-task.yml「Validate payload」步守卫行为矩阵（env 驱动实跑）。

仓内先例：tests/test_stale_orphan_fallback.py:218 邻域 env 驱动 subprocess 实跑
shell 面同款。run 体纯 env 传参、零内联表达式，可独立执行：步骤 env 值全部经
环境变量注入，事件文件形与 repository_dispatch 运行时一致（{"client_payload":
{...}}）经 GITHUB_EVENT_PATH 注入临时文件；cast-stamp 验签 python heredoc 属
run 体一部分，随 bash 实跑**原样执行、公式零改写**（合法腿另经
tests/cast_stamp_helpers.py run_stamp_verifier() 独立复核验签面）。

行为矩阵四行（现网真实守卫面 = kind 白名单 + role 校验 + cast-stamp 三面）：
  a. 合法前门卡（KIND=github-frontdoor、TASK_ID、REPO 齐 + P_ROLE=developer +
     合法 cast-stamp）→ rc=0；
  b. 缺 P_ROLE → rc=1 且输出含 `::error::github-frontdoor requires payload.role`；
  c. 无 cast-stamp → rc=1 且输出含 cast-stamp 缺失 ::error 字面；
  d. 错 cast-stamp → rc=1 且输出含 HMAC mismatch ::error 字面。

退役注记（必载）：方案页 T2 矩阵两行「缺 context.title → ::error::linear-gateway
requires context.title」「error-gateway 缺 error_type → rc=1」在施工基线
main@3411af6 已不存在——刀0.6 切换点（直狠版裁定 2026-11-06）停收老 kind，
Validate 步老分支已删（现网守卫 = kind 白名单 + role 校验 + cast-stamp 三面）；
该两行以本注记承接不再实现（tests/test_droid_task_executor.py 现行守卫三断言
为替代锁定面），本单 T2 矩阵四行即现网真实守卫面。

硬约束：本测试从 droid-task.yml 只读提取 run 体，全程零改动 droid-task.yml 本体。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import subprocess
import tempfile
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"

VALIDATE_STEP_NAME = "Validate payload"
CAST_KEY = "unit-test-cast-key"


def _validate_run_body() -> str:
    """droid-task.yml「Validate payload」步 run 脚本原文（只读提取）。"""
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = data["jobs"]["execute"]["steps"]
    step = next(s for s in steps if s.get("name") == VALIDATE_STEP_NAME)
    return step["run"]


def _stamp_for(face: dict, *, key: str) -> str:
    """铸造侧 stamp 公式（与 inflight_cap.cast_stamp 同式：canonical JSON HMAC-SHA256）。"""
    canonical = json.dumps(face, sort_keys=True, separators=(",", ":"))
    return hmac.new(key.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def _frontdoor_payload(*, role: str | None = "developer") -> dict:
    """前门卡 payload（repository_dispatch client_payload 形）。"""
    payload: dict = {
        "kind": "github-frontdoor",
        "task_id": "gh-743-6970876232",
        "repo": "hdot123/infraro-core",
        "context": {
            "identifier": "INFRA-1703",
            "team_key": "INFRA",
            "title": "[工单] 刀6-M3 M-CAP 并发闸语义对齐单",
        },
    }
    if role is not None:
        payload["role"] = role
    return payload


def _run_validate_body(
    client_payload: dict, *, stamp: str, role: str
) -> subprocess.CompletedProcess:
    """以运行时同款 env 形实跑 Validate 步 run 体，返回 CompletedProcess。"""
    run_body = _validate_run_body()
    with tempfile.TemporaryDirectory() as tmp:
        event_path = Path(tmp) / "event.json"
        script_path = Path(tmp) / "validate_step.sh"
        event_path.write_text(
            json.dumps({"client_payload": client_payload}, ensure_ascii=False),
            encoding="utf-8",
        )
        script_path.write_text(run_body, encoding="utf-8")
        env = dict(os.environ)
        env["KIND"] = str(client_payload.get("kind", ""))
        env["TASK_ID"] = str(client_payload.get("task_id", ""))
        env["REPO"] = str(client_payload.get("repo", ""))
        env["P_ROLE"] = role
        env["P_CAST_STAMP"] = stamp
        env["P_CAST_KEY"] = CAST_KEY
        env["GITHUB_EVENT_PATH"] = str(event_path)
        return subprocess.run(
            ["bash", str(script_path)],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )


class TestValidatePayloadGuardMatrix:
    """Validate payload 步守卫行为矩阵四行（现网真实守卫面）。"""

    def test_row_a_legal_frontdoor_card_passes(self):
        """a. 合法前门卡（kind/task_id/repo + P_ROLE=developer + 合法 stamp）→ rc=0"""
        payload = _frontdoor_payload(role="developer")
        stamp = _stamp_for(payload, key=CAST_KEY)
        payload["cast_stamp"] = stamp
        proc = _run_validate_body(payload, stamp=stamp, role="developer")
        assert proc.returncode == 0, (
            f"合法前门卡必须放行（rc=0），rc={proc.returncode}, output={proc.stdout!r} {proc.stderr!r}"
        )
        assert "✓ Payload validated" in proc.stdout, f"放行须留验证通过痕迹，output={proc.stdout!r}"
        # 验签 heredoc 原样执行面独立复核：同一 (payload, key, stamp) 经共享夹具
        # run_stamp_verifier() 必须判「✓ cast-stamp verified」（公式零改写）。
        from tests.cast_stamp_helpers import run_stamp_verifier

        verdict = run_stamp_verifier(client_payload=payload, key=CAST_KEY, stamp=stamp)
        assert "✓ cast-stamp verified" in verdict, f"验签面独立复核失败，output={verdict!r}"

    def test_row_b_missing_role_rejected(self):
        """b. 缺 P_ROLE → rc=1 且输出含 ::error::github-frontdoor requires payload.role"""
        payload = _frontdoor_payload(role=None)
        stamp = _stamp_for(payload, key=CAST_KEY)
        payload["cast_stamp"] = stamp
        proc = _run_validate_body(payload, stamp=stamp, role="")
        assert proc.returncode == 1, f"缺 role 必须拒收（rc=1），rc={proc.returncode}"
        assert "::error::github-frontdoor requires payload.role" in proc.stdout, (
            f"拒收输出须含 role 缺失 ::error 字面，output={proc.stdout!r}"
        )

    def test_row_c_missing_stamp_rejected(self):
        """c. 无 cast-stamp → rc=1 且输出含 cast-stamp 缺失 ::error 字面"""
        payload = _frontdoor_payload(role="developer")
        proc = _run_validate_body(payload, stamp="", role="developer")
        assert proc.returncode == 1, f"无 stamp 必须拒收（rc=1），rc={proc.returncode}"
        assert "::error::cast-stamp: missing cast_stamp" in proc.stdout, (
            f"拒收输出须含 cast-stamp 缺失 ::error 字面，output={proc.stdout!r}"
        )

    def test_row_d_wrong_stamp_rejected(self):
        """d. 错 cast-stamp（非持钥人自算）→ rc=1 且输出含 HMAC mismatch ::error 字面"""
        payload = _frontdoor_payload(role="developer")
        wrong_stamp = _stamp_for(payload, key="attacker-key")
        payload["cast_stamp"] = wrong_stamp
        proc = _run_validate_body(payload, stamp=wrong_stamp, role="developer")
        assert proc.returncode == 1, f"错 stamp 必须拒收（rc=1），rc={proc.returncode}"
        assert "::error::cast-stamp: HMAC mismatch" in proc.stdout, (
            f"拒收输出须含 HMAC mismatch ::error 字面，output={proc.stdout!r}"
        )


class TestValidateRunBodyDriftLiterals:
    """防漂移字面断言（只读 run 体，零改动 droid-task.yml 本体）。"""

    def test_run_body_role_guard_literals(self):
        """run 体含 role 校验两字面（-z 判空 + ::error 拒收文案）"""
        run = _validate_run_body()
        assert '-z "${P_ROLE:-}"' in run, "run 体须含 P_ROLE 判空字面（防漂移）"
        assert "::error::github-frontdoor requires payload.role" in run, (
            "run 体须含 role 缺失拒收 ::error 字面（防漂移）"
        )
