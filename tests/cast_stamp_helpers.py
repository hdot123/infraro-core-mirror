"""P8-M2 cast-stamp 契约共用夹具。

从 droid-task.yml「Validate payload」步提取验签 python 块**原样执行**
（与 GitHub run 同一逻辑），供执行器侧（test_droid_task_executor）与
铸单侧（test_inflight_cap_gate）共用——禁两处各写一份公式漂移。
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"


def validate_step_run() -> str:
    """droid-task.yml「Validate payload」步 run 脚本原文。"""
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = data["jobs"]["execute"]["steps"]
    step = next(s for s in steps if s.get("name") == "Validate payload")
    return step["run"]


def extract_stamp_verifier_script(run: str) -> str:
    """取 run 内首个 `python3 - <<'PY'` heredoc 的 python 正文。"""
    marker = "python3 - <<'PY'"
    start = run.find(marker)
    assert start != -1, "Validate payload 须含 cast-stamp 验签 python heredoc"
    body_start = run.find("\n", start) + 1
    end = run.find("\nPY", body_start)
    assert end != -1, "heredoc 终止符缺失"
    return run[body_start:end]


def run_stamp_verifier(*, client_payload: dict, key: str, stamp: str) -> str:
    """以执行器验签块原样判定 (payload, key, stamp) → 'yes' | 'no'。

    event 文件形与 repository_dispatch 运行时一致：{"client_payload": {...}}。
    """
    snippet = extract_stamp_verifier_script(validate_step_run())
    with tempfile.TemporaryDirectory() as tmp:
        event_path = os.path.join(tmp, "event.json")
        out_path = os.path.join(tmp, "out.txt")
        with open(event_path, "w", encoding="utf-8") as fh:
            json.dump({"client_payload": client_payload}, fh, ensure_ascii=False)
        env = dict(os.environ)
        env["P_CAST_KEY"] = key
        env["P_CAST_STAMP"] = stamp
        env["GITHUB_EVENT_PATH"] = event_path
        proc = subprocess.run(
            ["python3", "-c", snippet],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        Path(out_path).write_text(proc.stdout, encoding="utf-8")
        return proc.stdout.strip()
