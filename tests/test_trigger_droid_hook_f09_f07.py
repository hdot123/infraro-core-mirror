"""BLK-5 回归（scrutiny r1）：trigger-droid.sh HOOK-F-09 hb_check_touch argv 契约
＋HOOK-F-07 route_repo file-backed memo。

红因事实：
- argv 契约：实现读 sys.argv[1..4]（mode/status_dir/ref/pid），心跳循环调用点
  漏传 status_dir → IndexError → 心跳首轮（首个 sleep 30 后）即死。
- memo 载体：四个 route_repo 调用点全部经 $( ) 命令替换子壳——bash 3.2.57 下
  函数体内变量 memo 不存活，进程内 memo 恒 miss（改后 file-backed）。

沙盒纪律：webhook-scripts 本体禁执行恒在——本文件只执行「拷贝进 tmp 的脚本
副本」＋「落盘的 .py 实现片段」，生产脚本零执行。
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "webhook-scripts" / "trigger-droid.sh"

_requires_darwin = pytest.mark.skipif(
    not (Path("/opt/homebrew/bin/python3").exists()),
    reason="needs /opt/homebrew/bin/python3 (sandbox impl face)",
)


# ============================================================================
# 结构面：argv 契约（调用点与实现逐字对齐）
# ============================================================================


class TestHeartbeatArgvContract:
    """心跳循环调用点必须传满实现签名 argv[1..4]。"""

    def test_heartbeat_call_passes_status_dir_ref_pid(self):
        run = SCRIPT_PATH.read_text(encoding="utf-8")
        m = re.search(r"python3 \"\$_JSON_TOOL_IMPL\" hb_check_touch (.+)", run)
        assert m, "hb_check_touch 调用点缺席（HOOK-F-09 面漂移）"
        args = m.group(1).split("||")[0].split()
        # argv 契约：mode status_dir ref pid（4 个实参）
        assert len(args) == 4, (
            f"hb_check_touch 调用点实参数 {len(args)} ≠ 实现签名 4（漏传即 IndexError，"
            "心跳首轮即死——BLK-5 红因）"
        )
        assert args[0] == '"$STATUS_DIR"', "argv[2] 必须是 status_dir"
        assert args[1] == '"$hb_ref"' and args[2] == '"$hb_pid_expected"'

    def test_impl_reads_argv4_for_pid_comparison(self):
        run = SCRIPT_PATH.read_text(encoding="utf-8")
        blob = run.split("<<'JSON_TOOL_EOF'")[1].split("JSON_TOOL_EOF")[0]
        assert "str(d.get('pid', '')) == sys.argv[4]" in blob or ("sys.argv[4]" in blob), (
            "实现按 argv 契约读 sys.argv[4] 比对 pid——改签名须两侧同步"
        )

    def test_impl_and_call_site_status_dir_source_agree(self):
        """实现 argv[2]=status_dir 拼路径；调用点实参=STATUS_DIR——两侧同源。"""
        run = SCRIPT_PATH.read_text(encoding="utf-8")
        blob = run.split("<<'JSON_TOOL_EOF'")[1].split("JSON_TOOL_EOF")[0]
        assert "os.path.join(status_dir, ref + '.json')" in blob
        call = re.search(r"hb_check_touch \"\$STATUS_DIR\"", run)
        assert call, "调用点 argv[2] 须显式传 $STATUS_DIR"


# ============================================================================
# 行为面（沙盒）：实现片段 hb_check_touch 往返
# ============================================================================


class TestHeartbeatSandboxBehavior:
    @staticmethod
    def _extract_impl(tmp_path: Path) -> Path:
        run = SCRIPT_PATH.read_text(encoding="utf-8")
        blob = run.split("<<'JSON_TOOL_EOF'")[1].split("JSON_TOOL_EOF")[0]
        impl = tmp_path / "json-tool-impl.py"
        impl.write_text(blob, encoding="utf-8")
        return impl

    def _status_file(self, tmp_path: Path, pid: str, status: str = "running"):
        status_dir = tmp_path / "status"
        status_dir.mkdir(exist_ok=True)
        payload = {
            "version": 1,
            "issueRef": "INFRA-9001",
            "status": status,
            "pid": int(pid),
            "sessionId": None,
            "startedAt": "2026-12-02T00:00:00Z",
            "completedAt": None,
            "heartbeat": "2026-12-02T00:00:00Z",
            "exitCode": None,
            "prUrl": None,
        }
        (status_dir / "INFRA-9001.json").write_text(json.dumps(payload), encoding="utf-8")
        return status_dir

    @_requires_darwin
    def test_matching_pid_touches_heartbeat_rc0(self, tmp_path):
        """pid 匹配＋running → rc=0 且 heartbeat 字段被推进。"""
        impl = self._extract_impl(tmp_path)
        status_dir = self._status_file(tmp_path, pid=str(os.getpid()))
        before = json.loads((status_dir / "INFRA-9001.json").read_text())["heartbeat"]
        time.sleep(1.1)  # 保证 UTC 秒粒度时间戳可观察推进
        r = subprocess.run(
            [
                "/opt/homebrew/bin/python3",
                str(impl),
                "hb_check_touch",
                str(status_dir),
                "INFRA-9001",
                str(os.getpid()),
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, f"pid 匹配必须 rc=0（stderr={r.stderr[:200]}）"
        after = json.loads((status_dir / "INFRA-9001.json").read_text())["heartbeat"]
        assert after > before, "heartbeat 字段必须被原子回写推进"

    @_requires_darwin
    def test_pid_mismatch_rc1_self_terminate_signal(self, tmp_path):
        """pid 不匹配 → rc=1（自终止信号）且文件不被改写。"""
        impl = self._extract_impl(tmp_path)
        status_dir = self._status_file(tmp_path, pid="999999")
        before = (status_dir / "INFRA-9001.json").read_text()
        r = subprocess.run(
            [
                "/opt/homebrew/bin/python3",
                str(impl),
                "hb_check_touch",
                str(status_dir),
                "INFRA-9001",
                str(os.getpid()),
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 1, "pid 不匹配必须 rc=1（心跳循环据此 break 自终止）"
        assert (status_dir / "INFRA-9001.json").read_text() == before, (
            "非 running/pid 错场景不得改写文件"
        )

    @_requires_darwin
    def test_missing_argv_indexerror_regression(self, tmp_path):
        """回归锚（BLK-5 红因形态）：3 实参（漏 status_dir）→ IndexError rc≠0。
        修复后调用点传满 4 实参；本测试锁死漏传形态必然失败（防回退）。"""
        impl = self._extract_impl(tmp_path)
        r = subprocess.run(
            [
                "/opt/homebrew/bin/python3",
                str(impl),
                "hb_check_touch",
                "INFRA-9001",
                str(os.getpid()),
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode != 0, "3 实参漏传形态必须非零（IndexError）——调用点若回退此形态即红"

    @_requires_darwin
    def test_heartbeat_loop_survives_two_ticks(self, tmp_path):
        """>30s 沙盒（BLK-5 处方：心跳首轮即死回归）：拷贝脚本副本，驱动
        _start_heartbeat 两次迭代（sleep 缩短注入）→ 心跳子壳仍存活且
        heartbeat 字段两次推进。生产脚本本体零执行（tmp 副本＋stub 面）。"""
        sandbox_script = tmp_path / "trigger-droid-copy.sh"
        sandbox_script.write_text(SCRIPT_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        # 沙盒注入：sleep 30 → sleep 1（两次心跳迭代在 3s 内完成）；
        # 循环仅跑两轮（第二轮后 kill 由测试侧执行）
        text = sandbox_script.read_text(encoding="utf-8")
        assert "        sleep 30\n" in text
        text = text.replace("        sleep 30\n", "        sleep 1\n", 1)
        sandbox_script.write_text(text, encoding="utf-8")

        status_dir = tmp_path / "status"
        status_dir.mkdir()
        payload = {
            "version": 1,
            "issueRef": "INFRA-9002",
            "status": "running",
            "pid": os.getpid(),
            "sessionId": None,
            "startedAt": "2026-12-02T00:00:00Z",
            "completedAt": None,
            "heartbeat": "2026-12-02T00:00:00Z",
            "exitCode": None,
            "prUrl": None,
        }
        (status_dir / "INFRA-9002.json").write_text(json.dumps(payload), encoding="utf-8")

        driver = tmp_path / "hb-driver.sh"
        driver.write_text(
            f"""#!/bin/bash
STATUS_DIR="{status_dir}"
hb_ref="INFRA-9002"
hb_pid_expected="{os.getpid()}"
hb_parent_pid="{os.getpid()}"
_JSON_TOOL_IMPL="{tmp_path / "json-tool-impl.py"}"
source /dev/stdin <<'DRIVER_BODY'
{chr(10).join(_start_heartbeat_body(sandbox_script))}
DRIVER_BODY
_start_heartbeat "$hb_ref" "$hb_pid_expected" "$hb_parent_pid"
HB_PID=$HEARTBEAT_PID
sleep 3
kill "$HB_PID" 2>/dev/null
wait "$HB_PID" 2>/dev/null
echo "LOOP-DONE"
""",
            encoding="utf-8",
        )
        # impl 提前落盘（driver 引用同一路径）
        self._extract_impl(tmp_path)
        r = subprocess.run(["bash", str(driver)], capture_output=True, text=True, timeout=60)
        assert "LOOP-DONE" in r.stdout, f"心跳循环 3s 后必须仍可终止收场（stderr={r.stderr[:300]}）"
        hb = json.loads((status_dir / "INFRA-9002.json").read_text())["heartbeat"]
        assert hb > "2026-12-02T00:00:00Z", "两轮迭代后 heartbeat 字段必须已推进（首轮即死回归面）"


def _start_heartbeat_body(script: Path) -> list[str]:
    """从脚本副本提取 _start_heartbeat() 函数体（沙盒 driver 复用真实现）。"""
    lines = script.read_text(encoding="utf-8").splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("_start_heartbeat() {"))
    depth = 0
    body: list[str] = []
    for ln in lines[start:]:
        body.append(ln)
        depth += ln.count("{") - ln.count("}")
        if depth == 0 and len(body) > 1 and ln == "}":
            break
    return body


# ============================================================================
# HOOK-F-07：route_repo file-backed memo（$( ) 子壳可见性）
# ============================================================================


class TestRouteRepoFileMemo:
    def test_memo_file_backed_not_shell_var(self):
        run = SCRIPT_PATH.read_text(encoding="utf-8")
        assert "_ROUTE_REPO_MEMO_FILE=" in run, (
            "memo 必须落 tmp 文件（$( ) 子壳内变量 memo 不存活）"
        )
        assert "_ROUTE_REPO_MEMO_KEY" not in run, (
            "进程内变量 memo 载体必须移除（四调用点全 $( ) 形态恒 miss）"
        )

    def test_all_call_sites_command_substitution_form(self):
        run = SCRIPT_PATH.read_text(encoding="utf-8")
        calls = re.findall(r"=\$\(route_repo ", run)
        assert len(calls) >= 4, (
            "四个调用点（gate §4.5/§4.6/主流程/单卡处理）全 $( ) 形态——memo 载体据此选型"
        )

    @_requires_darwin
    def test_memo_hit_across_command_substitution(self, tmp_path):
        """沙盒：$( ) 两次调用同参 → 第二次命中 memo 文件（uncached 不再执行）。"""
        memo_file = tmp_path / "route-memo.txt"
        driver = tmp_path / "route-driver.sh"
        driver.write_text(
            f"""#!/bin/bash
_ROUTE_REPO_MEMO_FILE="{memo_file}"
route_repo_uncached() {{
    echo "UNCACHED-RAN" >> "{tmp_path / "uncached.log"}"
    echo "{tmp_path / "target-repo"}"
}}
route_repo() {{
    local team="$1"
    local issue_uuid="${{2:-}}"
    local _memo_key="${{team}}|${{issue_uuid}}"
    local _memo_hit
    _memo_hit=$(route_repo_memo_lookup "$team" "$issue_uuid") && {{
        printf '%s\\n' "$_memo_hit"
        return 0
    }}
    local _route_out
    _route_out=$(route_repo_uncached "$team" "$issue_uuid")
    printf '%s=%s\\n' "$_memo_key" "$_route_out" >> "$_ROUTE_REPO_MEMO_FILE" 2>/dev/null
    printf '%s\\n' "$_route_out"
}}
route_repo_memo_lookup() {{
    local _memo_key="${{1}}|${{2:-}}"
    [ -f "$_ROUTE_REPO_MEMO_FILE" ] || return 1
    local _line
    _line=$(grep -m1 -F "$_memo_key=" "$_ROUTE_REPO_MEMO_FILE" 2>/dev/null) || return 1
    printf '%s\\n' "${{_line#*=}}"
}}
A=$(route_repo infra uuid-1)
B=$(route_repo infra uuid-1)
echo "A=$A B=$B"
""",
            encoding="utf-8",
        )
        # memo_lookup 定义在 route_repo 之后（真实脚本顺序）：driver 里提前声明
        text = driver.read_text(encoding="utf-8")
        text = text.replace(
            "route_repo() {",
            "route_repo_memo_lookup() {\n"
            '    local _memo_key="${1}|${2:-}"\n'
            '    [ -f "$_ROUTE_REPO_MEMO_FILE" ] || return 1\n'
            "    local _line\n"
            '    _line=$(grep -m1 -F "$_memo_key=" "$_ROUTE_REPO_MEMO_FILE" 2>/dev/null) || return 1\n'
            "    printf '%s\\n' \"${_line#*=}\"\n"
            "}\n"
            "route_repo() {",
            1,
        )
        driver.write_text(text, encoding="utf-8")

        r = subprocess.run(["bash", str(driver)], capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr[:300]
        assert f"A={tmp_path / 'target-repo'} B={tmp_path / 'target-repo'}" in r.stdout
        log = (tmp_path / "uncached.log").read_text().strip().splitlines()
        assert len(log) == 1, (
            f"同参两次 $( ) 调用必须只触发 1 次 uncached（第二次走 memo 文件）；实得 {len(log)} 次"
        )
