"""刀7-B M-HEAL T-HEAL-5：sentinel tick 时源/探测失败/特征化三组行为账。

全部走 tick 层假 gh 三桩（REST 路径形独立分派，禁单一子串碰撞分派）：
  - (a) 时源重现：两门 completed_at 已绿且远早于 updated_at 高估窗 →
    age 以两门 completed_at 较晚者计时（现网 updatedAt 近似 → age 高估 →
    mark_absent 误杀；S3(a) 落地后转 skip_ttl/healthy）
  - (c) runs 探测失败：decision=skip_probe_failed、不贴红、零 check-run
    POST（S3(c) 落地前现网回落 '[]' → 误贴 absent 红）
  - (b) 特征化：classify 输入含 force_absence=true 与不含的决策输出完全
    一致（P8-M9 已删分支防复活，出生即绿）＋ sentinel.sh 零 force_absence
    字面（rg 口径防复活锁）

测试纪律（工单红线）：假 gh 按 REST 路径形独立分派
（pulls?state=open / commits/<sha>/check-runs / actions/runs?head_sha=
三 URL 形态互不干扰，禁单子串碰撞分派——单A 件 tests/test_heal_probe_tls_
hardening.py:123 垫片 `*updated_at*` 分派与 pr list `--jq` 投影含
updated_at 字面的碰撞教训）；ABSENCE_SENTINEL_DRY_RUN=1；GH_RETRY_SLEEP=0；
bash 3.2 兼容；TMPDIR 隔离；无 GNU date 专属依赖（时戳统一 RFC3339 Z 形）。
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import textwrap
from pathlib import Path

import pytest

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
SENTINEL_SH = REPO_ROOT / "scripts" / "droid_absence_sentinel.sh"

REPO = "org/repo"
HEAD_SHA = "aa11aa11aa11aa11aa11aa11aa11aa11aa11aa11"

# (a) 组时刻序列：两门 completed_at 17:45/17:50（较晚者 17:50 = 变绿时刻），
# updated_at 09:00（高估窗：现网近似会把 17:50 才绿的 PR 当 09:00 起算 →
# age 高估 ≥8h → mark_absent 误杀）。墙钟 now 由测试自足控制（可控 now 桩
# 优先）：PR_LIST_UPDATE env 注入的固定 now-iso = 18:20:00Z（距 17:50 恰
# 30min < TTL 3600s → 修复后应 skip_ttl；若时源回退 updated_at 近似 →
# age=9h20m > TTL → mark_absent 误杀，先红可判）。
NOW_ISO = "2026-11-18T18:20:00Z"
GATE_COMPLETED_EARLY = "2026-11-18T17:45:00Z"
GATE_COMPLETED_LATE = "2026-11-18T17:50:00Z"
UPDATED_AT_OVERESTIMATE = "2026-11-18T09:00:00Z"


def _green_gates_check_runs(*, with_completed_at: bool = True) -> list[dict]:
    return [
        {
            "id": 1,
            "name": "substrate-gate-suite",
            "status": "completed",
            "conclusion": "success",
            **({"completed_at": GATE_COMPLETED_EARLY} if with_completed_at else {}),
        },
        {
            "id": 2,
            "name": "quality-gate",
            "status": "completed",
            "conclusion": "success",
            **({"completed_at": GATE_COMPLETED_LATE} if with_completed_at else {}),
        },
    ]


# 假 gh：REST 路径形独立分派（三 URL 形态互不干扰）。每个分支的 glob 模式
# 只锚定自身路径形（尾 * 吸收 query 后缀），任一分支不得以他形态的子串
# （如 updated_at）为判据。PR_LIST_NOW 注入可控墙钟（date -u +%s 垫片值）。
FAKE_GH = r"""#!/bin/bash
# 刀7-B T-HEAL-5 测试假 gh（测试基础设施，非生产面；bash 3.2 兼容）
LOG="${GH_CALL_LOG:?GH_CALL_LOG unset}"
printf '%s\n' "$*" >>"$LOG"
if [ "$1" = "api" ]; then shift; fi
url=""
prev=""
for a in "$@"; do
  if [ -n "$prev" ]; then prev=""; continue; fi
  if [ "$a" = "--jq" ]; then prev="$a"; continue; fi
  case "$a" in
    repos/*) url="$a" ;;
  esac
done
case "$url" in
  repos/*/pulls?state=open*)
    printf '%s\n' "$PR_LIST_JSON"
    exit 0
    ;;
  repos/*/commits/*/check-runs*)
    printf '%s\n' "$CHECK_RUNS_JSON"
    exit 0
    ;;
  repos/*/actions/runs?head_sha=*)
    if [ -n "${RUNS_FAIL_RC:-}" ]; then
      echo "gh: tls: failed to connect: TLS handshake timeout" >&2
      exit "$RUNS_FAIL_RC"
    fi
    printf '%s\n' "${RUNS_JSON:-[]}"
    exit 0
    ;;
  *)
    echo "unexpected gh api url: $url" >&2
    exit 99
    ;;
esac
"""

# date 垫片：`date -u +%s` 输出可控墙钟（三组时序判定的唯一 now 源）；
# 其余形（GNU -d / BSD -j -f 解析面）透传真实 date——tick 的 RFC3339 解析
# 在两平台各有合法分支（GNU -d 优先、BSD -j -f 回退），无需垫片干预。
FAKE_DATE_NOW = r"""#!/bin/bash
# 刀7-B T-HEAL-5 date 垫片：仅垫 `date -u +%s` now 面（测试基础设施）
self_dir=$(dirname "$0")
real_date=""
ifs_old="$IFS"
IFS=:
for d in $PATH; do
  IFS="$ifs_old"
  [ -z "$d" ] && d=.
  [ "$d" = "$self_dir" ] && continue
  if [ -x "$d/date" ]; then
    real_date="$d/date"
    break
  fi
done
IFS="$ifs_old"
if [ -z "$real_date" ]; then
  echo "fake-date: real date not found on PATH (self=$self_dir)" >&2
  exit 1
fi
if [ "$1" = "-u" ] && [ "$2" = "+%s" ] && [ $# -eq 2 ]; then
  printf '%s\n' "${FAKE_NOW_EPOCH:?FAKE_NOW_EPOCH unset}"
  exit 0
fi
exec "$real_date" "$@"
"""


def _write_stub(tmp: Path, name: str, body: str) -> Path:
    bin_dir = tmp / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    f = bin_dir / name
    f.write_text(textwrap.dedent(body), encoding="utf-8")
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return bin_dir


def _run_tick(
    tmp_path: Path,
    *,
    pr_list: list[dict],
    check_runs: list[dict] | None = None,
    runs_json: str = "[]",
    runs_fail_rc: int | None = None,
    now_epoch: str,
) -> dict:
    """tick 层执行器：三桩按 REST 路径形独立分派，返回 rc/stdout/decisions/calls。"""
    _write_stub(tmp_path, "gh", FAKE_GH)
    _write_stub(tmp_path, "date", FAKE_DATE_NOW)
    call_log = tmp_path / "gh-call.log"
    call_log.write_text("", encoding="utf-8")
    env = {
        **os.environ,
        "PATH": f"{tmp_path / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}",
        "REPO": REPO,
        "ABSENCE_SENTINEL_DRY_RUN": "1",
        "GH_RETRY_SLEEP": "0",
        "TMPDIR": str(tmp_path),
        "GH_CALL_LOG": str(call_log),
        "PR_LIST_JSON": json.dumps(pr_list),
        "CHECK_RUNS_JSON": json.dumps(
            {"total_count": len(check_runs or []), "check_runs": check_runs or []}
        ),
        "RUNS_JSON": runs_json,
        "FAKE_NOW_EPOCH": now_epoch,
    }
    if runs_fail_rc is not None:
        env["RUNS_FAIL_RC"] = str(runs_fail_rc)
    proc = subprocess.run(
        ["bash", str(SENTINEL_SH), "tick"],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    decisions = json.loads(proc.stdout) if proc.stdout.strip() else None
    calls = [ln for ln in call_log.read_text(encoding="utf-8").splitlines() if ln]
    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "decisions": decisions,
        "calls": calls,
    }


class TestTickTimesourceCompletedAt:
    """(a) 时源重现：age 以两门 completed_at 较晚者计时（非 updated_at 近似）。"""

    def test_green_gates_completed_at_within_ttl_skips(self, tmp_path: Path) -> None:
        """两门 completed_at 已绿且远早于 updated_at 高估窗 → skip_ttl（非误杀）。

        时刻序列：updated_at=09:00（高估窗起点）、两门 completed_at
        17:45/17:50、墙钟 now=18:20（距 17:50 恰 30min < TTL 3600s）。
        S3(a) 前：gates_green_since 取 updated_at → age=9h20m → mark_absent
        误贴红；S3(a) 后：completed_at 较晚者 17:50 起算 → skip_ttl。
        """
        result = _run_tick(
            tmp_path,
            pr_list=[
                {
                    "number": 42,
                    "sha": HEAD_SHA,
                    "labels": [],
                    "updated_at": UPDATED_AT_OVERESTIMATE,
                }
            ],
            check_runs=_green_gates_check_runs(with_completed_at=True),
            runs_json="[]",
            now_epoch="1795026000",  # 2026-11-18T18:20:00Z
        )
        assert result["returncode"] == 0, result["stderr"]
        assert result["decisions"] is not None and len(result["decisions"]) == 1
        dec = result["decisions"][0]
        assert dec["decision"] == "skip_ttl", (
            f"时源应取两门 completed_at 较晚者（17:50 起算 age=30min<TTL）——"
            f"decision={dec['decision']!r}（mark_absent=updatedAt 近似误杀回归）"
        )
        assert dec.get("action") != "explicit_red"

    def test_completed_at_past_ttl_still_marks_absent(self, tmp_path: Path) -> None:
        """正杀对照格：completed_at 起算 age 确超 TTL → 仍 mark_absent（不偏废）。"""
        result = _run_tick(
            tmp_path,
            pr_list=[
                {
                    "number": 42,
                    "sha": HEAD_SHA,
                    "labels": [],
                    "updated_at": UPDATED_AT_OVERESTIMATE,
                }
            ],
            check_runs=_green_gates_check_runs(with_completed_at=True),
            runs_json="[]",
            now_epoch="1795050000",  # 距 17:50（1795024200）≈7.2h > TTL
        )
        assert result["returncode"] == 0, result["stderr"]
        dec = result["decisions"][0]
        assert dec["decision"] == "mark_absent"
        assert dec["action"] == "explicit_red"

    def test_missing_completed_at_falls_back_to_updated_at(self, tmp_path: Path) -> None:
        """回退格：任一门 completed_at 缺失 → 回退 updated_at 近似（现网行为）。"""
        result = _run_tick(
            tmp_path,
            pr_list=[
                {
                    "number": 42,
                    "sha": HEAD_SHA,
                    "labels": [],
                    "updated_at": NOW_ISO,  # 近期 updated_at（墙钟 18:20 前 20s 内）
                }
            ],
            check_runs=_green_gates_check_runs(with_completed_at=False),
            runs_json="[]",
            now_epoch="1795026000",  # 18:20:00Z；updated_at 18:20 → age≈0
        )
        assert result["returncode"] == 0, result["stderr"]
        dec = result["decisions"][0]
        assert dec["decision"] == "skip_ttl", (
            f"缺 completed_at 应回退 updated_at 近似（age≈0 → skip_ttl），实际 {dec['decision']!r}"
        )


class TestTickRunsProbeFailureSkip:
    """(c) runs 探测失败：skip_probe_failed、不贴红、零 check-run POST。"""

    def test_runs_probe_failure_skips_without_red(self, tmp_path: Path) -> None:
        """runs 桩 rc=1 → decision=skip_probe_failed、无 explicit_red、零 POST。"""
        result = _run_tick(
            tmp_path,
            pr_list=[
                {
                    "number": 42,
                    "sha": HEAD_SHA,
                    "labels": [],
                    "updated_at": UPDATED_AT_OVERESTIMATE,
                }
            ],
            check_runs=_green_gates_check_runs(with_completed_at=True),
            runs_json="[]",
            runs_fail_rc=1,
            now_epoch="1795050000",  # completed_at 起算已超 TTL——若无 S3(c) 必误杀
        )
        assert result["returncode"] == 0, result["stderr"]
        assert result["decisions"] is not None and len(result["decisions"]) == 1
        dec = result["decisions"][0]
        assert dec["decision"] == "skip_probe_failed", (
            f"runs 探测失败应输出 skip_probe_failed（现网回落 [] → mark_absent "
            f"误杀回归），实际 {dec['decision']!r}"
        )
        assert "action" not in dec, "skip_probe_failed 不得携带 explicit_red action"
        assert not any("-X POST" in c for c in result["calls"]), (
            "探测失败场景出现 check-run POST（误杀面）："
            f"{[c for c in result['calls'] if '-X POST' in c]}"
        )
        assert "skip_probe_failed" in result["stderr"], "log 行缺探测失败语义标注"


class TestClassifyForceAbsenceCharacterization:
    """(b) 特征化：force_absence 死分支已删（P8-M9）——防复活锁，出生即绿。"""

    @staticmethod
    def _classify(payload: dict) -> dict:
        proc = subprocess.run(
            ["bash", str(SENTINEL_SH), "classify"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)

    def test_force_absence_field_has_no_effect(self) -> None:
        """classify 输入含 force_absence=true 与不含 → 决策输出逐字段一致。"""
        base = {
            "number": 9,
            "head_sha": HEAD_SHA,
            "labels": [],
            "now_epoch": 10_000,
            "gates_green_since_epoch": 0,
            "check_runs": [
                {
                    "id": 1,
                    "name": "substrate-gate-suite",
                    "status": "completed",
                    "conclusion": "success",
                },
                {
                    "id": 2,
                    "name": "quality-gate",
                    "status": "completed",
                    "conclusion": "success",
                },
            ],
            "droid_runs": [],
        }
        without = self._classify(base)
        with_field = self._classify({**base, "force_absence": True})
        assert with_field == without, (
            "force_absence 字段不得影响 classify 决策（死分支防复活特征化锁）："
            f"without={without!r} with_field={with_field!r}"
        )

    def test_sentinel_source_has_zero_force_absence(self) -> None:
        """防复活锁：sentinel.sh 内零 force_absence 字面（rg 口径=0）。"""
        text = SENTINEL_SH.read_text(encoding="utf-8")
        assert "force_absence" not in text, (
            "sentinel.sh 出现 force_absence 字面——死分支复活（P8-M9 回归）"
        )
