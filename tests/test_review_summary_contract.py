"""reviewSummary 类型契约测试（刀1 1a M-DAR T3，承接待补③）。

锁四面（#522 rebase 重提 + #531 判死形态回归 + tier 承接字段 enum 锁）：
1. str 输入包裹 {"text": str} 后按对象继续校验（run:41633953966 形态——
   reviewSummary 为字符串 + comments 11 条 + envelope 完整，现网
   run_lead.sh/run_validator.sh 的 isinstance(summary, dict) 直接判死）；
2. tier 承接字段（GDR-03：schema 预留位、无消费者）三态——缺省不拒 /
   fast_track|deep_review 过 / 带外值拒；tier 入 review_candidates.json
   落盘件且 jq 可读；
3. dict 输入零回归（既有对象载荷行为不变）；
4. recover_lead_findings.sh 路径先 jq 包裹 .reviewSummary 再落盘、落盘件
   保持对象形态（stdout 路与恢复路两路对称，包裹落盘原样不改写）。
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review"
RUN_LEAD = ENGINE_DIR / "run_lead.sh"
RUN_VALIDATOR = ENGINE_DIR / "run_validator.sh"
RECOVER_LEAD = ENGINE_DIR / "recover_lead_findings.sh"

RUN_ID = "531001"

CANDIDATES_11 = {
    "version": 1,
    "meta": {
        "repository": "hdot123/infraro-core",
        "prNumber": 531,
        "headSha": "deadbeef",
        "baseRef": "main",
    },
    "comments": [
        {"path": f"f{i}.py", "body": f"[P2] issue {i}", "line": i, "side": "RIGHT"}
        for i in range(11)
    ],
    # run:41633953966 判死形态：reviewSummary 是字符串而非对象
    "reviewSummary": "11 findings: 2 P0, 4 P1, 5 P2 — boundary handling missing across modules",
}

VALIDATED_STR_SUMMARY = {
    "version": 1,
    "meta": {"repository": "hdot123/infraro-core", "prNumber": 531, "headSha": "deadbeef"},
    # 逐条数门（run_validator.sh 裁决完整性）：results 必须与候选 11 条对齐
    "results": [
        {
            "status": "approved",
            "candidate": c,
        }
        for c in CANDIDATES_11["comments"]
    ],
    "reviewSummary": "adjudicated 11 of 11 candidates; approved",
}

VALIDATED = {
    "version": 1,
    "meta": {"repository": "hdot123/infraro-core", "prNumber": 42, "headSha": "abc123"},
    "results": [
        {
            "status": "rejected",
            "candidate": {
                "path": "a.py",
                "body": "[P1] boundary check missing",
                "line": 3,
                "side": "RIGHT",
            },
            "reason": "not reproducible in diff",
        }
    ],
    "reviewSummary": {"status": "approved", "body": "verified against full diff"},
}


def _write_lead_session(sessions_dir: Path, cwd: str, payload, pass_id: str) -> Path:
    """与 tests/test_lead_engine.py 同款会话写装（payload 允许任意 JSON 值）。"""
    sdir = sessions_dir / cwd.replace("/", "-")
    sdir.mkdir(parents=True, exist_ok=True)
    marker = f"droid-review-lead-marker:{RUN_ID}-{pass_id}"
    lines = [
        json.dumps({"type": "session_start", "id": "sess-t3", "cwd": cwd}),
        json.dumps(
            {
                "type": "message",
                "message": {
                    "role": "user",
                    "content": [{"type": "text", "text": "Prompt containing " + marker}],
                },
            }
        ),
    ]
    text = "Review result:\n```json\n" + json.dumps(payload, indent=2) + "\n```\n"
    lines.append(
        json.dumps(
            {
                "type": "message",
                "message": {"role": "assistant", "content": [{"type": "text", "text": text}]},
            }
        )
    )
    p = sdir / "t3-session.jsonl"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


# ─────────────── run_lead.sh / run_validator.sh 行为面（红转绿主战场）───────────────


def _run_lead_pass(tmp_path: Path, stdout_payload, extra_env: dict | None = None):
    """单跑 run_lead.sh 的 stdout 契约段：fake droid 桩输出给定载荷后 exit 0。"""
    ws = tmp_path / "ws"
    (ws / ".github" / "review").mkdir(parents=True)
    (ws / ".github" / "review" / "lead-review-prompt.md").write_text(
        "Return only valid JSON.\n", encoding="utf-8"
    )
    (ws / ".github" / "review" / "validator-prompt.md").write_text(
        "Return only valid JSON.\n", encoding="utf-8"
    )
    fakebin = ws / "fakebin"
    fakebin.mkdir()
    (ws / "lead-full.diff").write_text(
        "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,3 @@\n a\n+b\n",
        encoding="utf-8",
    )
    (ws / "lead-comments.json").write_text("[]", encoding="utf-8")
    droid = fakebin / "droid"
    droid.write_text(
        "#!/usr/bin/env python3\n"
        "import json,sys\n"
        "sys.stdout.write(json.dumps(FAKE_PAYLOAD))\n"
        "sys.exit(0)\n".replace("FAKE_PAYLOAD", json.dumps(stdout_payload)),
        encoding="utf-8",
    )
    droid.chmod(0o755)
    if os.sys.platform == "darwin":
        subprocess.run(["xattr", "-d", "com.apple.provenance", str(droid)], capture_output=True)
    env = {
        **os.environ,
        "GITHUB_WORKSPACE": str(ws),
        "RUN_ID": RUN_ID,
        "PR_NUMBER": "531",
        "REPOSITORY": "hdot123/infraro-core",
        "PR_TITLE": "t",
        "PR_BODY": "b",
        "PR_BASE_REF_NAME": "main",
        "BASE_SHA": "1111111111111111111111111111111111111111",
        "HEAD_SHA": "2222222222222222222222222222222222222222",
        "MERGE_BASE": "1111111111111111111111111111111111111111",
        "PATH": f"{fakebin}:{os.environ['PATH']}",
    }
    if extra_env:
        env.update(extra_env)
    r = subprocess.run(
        ["bash", str(RUN_LEAD)],
        cwd=str(ws),
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
    )
    out = ws / "review_candidates.json"
    data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    return r, data, ws


def _run_validator_pass(tmp_path: Path, stdout_payload, candidates: dict):
    """单跑 run_validator.sh 的 stdout 契约段（candidates 预置，逐条数门对齐）。"""
    ws = tmp_path / "ws"
    (ws / ".github" / "review").mkdir(parents=True)
    (ws / ".github" / "review" / "validator-prompt.md").write_text(
        "Return only valid JSON.\n", encoding="utf-8"
    )
    fakebin = ws / "fakebin"
    fakebin.mkdir()
    (ws / "review_candidates.json").write_text(json.dumps(candidates), encoding="utf-8")
    diff = ws / "lead-full.diff"
    diff.write_text(
        "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,3 @@\n a\n+b\n+header\n",
        encoding="utf-8",
    )
    droid = fakebin / "droid"
    droid.write_text(
        "#!/usr/bin/env python3\n"
        "import json,sys\n"
        "sys.stdout.write(json.dumps(FAKE_PAYLOAD))\n"
        "sys.exit(0)\n".replace("FAKE_PAYLOAD", json.dumps(stdout_payload)),
        encoding="utf-8",
    )
    droid.chmod(0o755)
    if os.sys.platform == "darwin":
        subprocess.run(["xattr", "-d", "com.apple.provenance", str(droid)], capture_output=True)
    env = {
        **os.environ,
        "GITHUB_WORKSPACE": str(ws),
        "RUN_ID": RUN_ID,
        "PR_NUMBER": "531",
        "REPOSITORY": "hdot123/infraro-core",
        "PR_TITLE": "t",
        "PR_BODY": "b",
        "PR_BASE_REF_NAME": "main",
        "BASE_SHA": "1111111111111111111111111111111111111111",
        "HEAD_SHA": "2222222222222222222222222222222222222222",
        "MERGE_BASE": "1111111111111111111111111111111111111111",
        "LEAD_VALIDATOR_DIFF": str(diff),
        "PATH": f"{fakebin}:{os.environ['PATH']}",
    }
    env.pop("GITHUB_TOKEN", None)
    env.pop("GH_TOKEN", None)
    r = subprocess.run(
        ["bash", str(RUN_VALIDATOR)],
        cwd=str(ws),
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
    )
    out = ws / "review_validated.json"
    data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    return r, data, ws


class TestStrSummaryWrapped:
    """#531 形态（run:41633953966）：str reviewSummary 包裹后过、exit 0。

    红态锚（1.1② 施工前）：isinstance(summary, dict) 直接判死——stdout 路报
    「not a valid payload」fail-closed，review_candidates.json 不落盘。
    """

    def test_lead_str_summary_531_form_exits_zero(self, tmp_path):
        r, data, _ = _run_lead_pass(tmp_path, CANDIDATES_11)
        combined = (r.stdout or "") + (r.stderr or "")
        assert r.returncode == 0, (
            f"#531 形态 str reviewSummary 不得判死（红态=契约拒收）。输出: {combined[:600]}"
        )
        assert data is not None
        assert len(data["comments"]) == 11
        # 包裹语义：str → {"text": str}，落盘件保持对象形态
        assert isinstance(data["reviewSummary"], dict)
        assert data["reviewSummary"]["text"] == CANDIDATES_11["reviewSummary"]

    def test_validator_str_summary_531_form_exits_zero(self, tmp_path):
        r, data, _ = _run_validator_pass(tmp_path, VALIDATED_STR_SUMMARY, CANDIDATES_11)
        combined = (r.stdout or "") + (r.stderr or "")
        assert r.returncode == 0, f"validator 侧 str reviewSummary 不得判死。输出: {combined[:600]}"
        assert data is not None
        assert isinstance(data["reviewSummary"], dict)
        assert data["reviewSummary"]["text"] == VALIDATED_STR_SUMMARY["reviewSummary"]
        assert len(data["results"]) == len(CANDIDATES_11["comments"])


class TestTierEnumThreeState:
    """tier 承接字段（GDR-03 预留位）三态锁：缺省不拒 / 合法过 / 带外拒。

    enum = fast_track | deep_review（刀1 1a 方案新定，无 prompt 分级工作量）。
    下游消费 = 1b 经 review_candidates.json 直读（1a 落盘可读即可）。
    """

    @pytest.mark.parametrize("tier", ["fast_track", "deep_review"])
    def test_valid_tier_passes_and_lands_in_candidates(self, tmp_path, tier):
        payload = dict(CANDIDATES_11)
        payload["reviewSummary"] = {"body": "ok", "tier": tier}
        r, data, ws = _run_lead_pass(tmp_path, payload)
        assert r.returncode == 0, (r.stdout or "") + (r.stderr or "")
        assert data["reviewSummary"]["tier"] == tier
        # VAL-DAR-011：tier 入 review_candidates.json 且 jq 可读
        jq = subprocess.run(
            ["jq", "-r", ".reviewSummary.tier", str(ws / "review_candidates.json")],
            capture_output=True,
            text=True,
        )
        assert jq.returncode == 0 and jq.stdout.strip() == tier

    def test_missing_tier_not_rejected(self, tmp_path):
        payload = dict(CANDIDATES_11)
        payload["reviewSummary"] = {"body": "no tier carried"}
        r, data, _ = _run_lead_pass(tmp_path, payload)
        assert r.returncode == 0, (r.stdout or "") + (r.stderr or "")
        assert "tier" not in data["reviewSummary"]

    def test_out_of_band_tier_rejected(self, tmp_path):
        payload = dict(CANDIDATES_11)
        payload["reviewSummary"] = {"body": "bad tier", "tier": "turbo"}
        r, data, _ = _run_lead_pass(tmp_path, payload)
        assert r.returncode != 0, "带外 tier 值必须拒（enum 锁 fail-closed）"
        assert data is None

    def test_non_string_tier_rejected(self, tmp_path):
        payload = dict(CANDIDATES_11)
        payload["reviewSummary"] = {"body": "numeric tier", "tier": 1}
        r, data, _ = _run_lead_pass(tmp_path, payload)
        assert r.returncode != 0
        assert data is None

    def test_validator_tier_enum_same_lock(self, tmp_path):
        """validator 侧同 enum 锁：带外 tier 同拒（两路对称）。"""
        bad = dict(VALIDATED, reviewSummary={"status": "approved", "tier": "turbo"})
        r, data, _ = _run_validator_pass(
            tmp_path, bad, dict(VALIDATED, comments=[{"path": "a.py"}])
        )
        assert r.returncode != 0
        assert data is None


class TestDictInputZeroRegression:
    """既有 dict 载荷零回归：包裹放宽不改变对象输入的任何行为。"""

    def test_lead_dict_summary_unchanged(self, tmp_path):
        payload = dict(CANDIDATES_11)
        payload["reviewSummary"] = {"body": "object form stays object form"}
        r, data, _ = _run_lead_pass(tmp_path, payload)
        assert r.returncode == 0, (r.stdout or "") + (r.stderr or "")
        assert data["reviewSummary"] == {"body": "object form stays object form"}

    def test_validator_dict_summary_unchanged(self, tmp_path):
        candidates = dict(VALIDATED, comments=[{"path": "a.py"}])
        r, data, _ = _run_validator_pass(tmp_path, VALIDATED, candidates)
        assert r.returncode == 0, (r.stdout or "") + (r.stderr or "")
        assert data["reviewSummary"] == {"status": "approved", "body": "verified against full diff"}


class TestRecoverPathWrapsBeforePersist:
    """recover_lead_findings.sh 双 jq 契约位（:58/:71）：str reviewSummary 先
    jq 包裹再落盘；落盘原样不改写其余字段。"""

    def _recover(self, tmp_path: Path, payload, pass_id: str, out_name: str):
        sessions = tmp_path / "sessions"
        cwd = str(tmp_path / "head-src")
        _write_lead_session(sessions, cwd, payload, pass_id)
        out = tmp_path / out_name
        r = subprocess.run(
            [
                "bash",
                str(RECOVER_LEAD),
                cwd,
                str(int(tmp_path.stat().st_mtime) - 10),
                pass_id,
                str(out),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "FACTORY_SESSIONS_DIR": str(sessions), "RUN_ID": RUN_ID},
        )
        data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
        return r, data

    def test_pass1_str_summary_wrapped_and_persisted(self, tmp_path):
        r, data = self._recover(tmp_path, CANDIDATES_11, "pass1", "rc1.json")
        assert r.returncode == 0, r.stdout + r.stderr
        assert isinstance(data["reviewSummary"], dict)
        assert data["reviewSummary"]["text"] == CANDIDATES_11["reviewSummary"]
        assert len(data["comments"]) == 11

    def test_pass2_str_summary_wrapped_and_persisted(self, tmp_path):
        r, data = self._recover(tmp_path, VALIDATED_STR_SUMMARY, "pass2", "rc2.json")
        assert r.returncode == 0, r.stdout + r.stderr
        assert isinstance(data["reviewSummary"], dict)
        assert data["reviewSummary"]["text"] == VALIDATED_STR_SUMMARY["reviewSummary"]

    def test_dict_payload_persisted_verbatim(self, tmp_path):
        """对象载荷落盘原样（包裹只针对 str，其余字段不改写）。"""
        r, data = self._recover(tmp_path, VALIDATED, "pass2", "rc3.json")
        assert r.returncode == 0, r.stdout + r.stderr
        assert data["reviewSummary"] == {"status": "approved", "body": "verified against full diff"}
