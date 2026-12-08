#!/usr/bin/env python3
"""setup-labels.yml github-script 幂等行为契约（工单 gh-775 预案 A·T2，M3 待补①承接）。

锁 .github/workflows/setup-labels.yml `actions/github-script` step（id=create）
的 catch 分支语义：createLabel 抛 HTTP 422（label 已存在）→ skipped++ 且 log
``Already exists``；非 422 错误 → re-throw（step 失败）；正常创建 → created++；
结尾 setOutput created_count / skipped_count。

实现口径（工单钉死）：
1. 从 workflow YAML 抽取 github-script step 的 JS 主体（script: 块）——不复制
   副本，改 workflow 即改被测面；
2. 预处理两步：替换 ``${{ inputs.labels_json }}`` 插值表达式为受控测试值；
   主体包 ``async`` 函数（github-script 的 script 参数本身是 async 函数体，
   裸执行顶层 await 会 SyntaxError）；
3. 本机 Node 执行，mock ``github.rest.issues.createLabel`` / ``core`` / 全局
   ``context``；缺 node = 测试**失败非跳过**（先例 tests/cf_contract_helpers.py
   assert_node_contract）。

特征化锁定声明（登记非认可）：本契约只锁定现网行为——422 一律计 skipped 会
吞掉 422 家族里的校验类失败（如 validation_failed / name already_exists 之外
的 422 变体），语义上并不完备；按工单口径先锁现状，语义修订归后续单。

变异负例（B4③）：mock 改抛 {status: 400}（非 422）时 re-throw 用例必红
（防恒绿假锁）；自验后复原，输出摘行留 PR 描述。
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "setup-labels.yml"


# ============================================================================
# workflow YAML 抽取（改 workflow 即改被测面，零副本漂移）
# ============================================================================


def _extract_github_script_body(workflow_text: str) -> str:
    """从 setup-labels.yml 抽取 github-script step 的 script: 块 JS 主体。

    定位锚：`uses: actions/github-script` 所在 step 内 `script: |` 之后的
    缩进块（block scalar，位于 uses 行之下的 with: 域内）。workflow 结构变更
    （step 改名/挪位）会使锚失配 → 用例红，逼同步本抽取器。
    """
    lines = workflow_text.splitlines()
    uses_idx = None
    for i, line in enumerate(lines):
        if "actions/github-script" in line:
            uses_idx = i
            break
    assert uses_idx is not None, "未找到 actions/github-script step（workflow 结构漂移？）"

    # 从 uses 行向下找同 step 的 `script: |` 行（with: 域内）
    script_header_idx = None
    for j in range(uses_idx + 1, len(lines)):
        if re.match(r"^\s*script:\s*\|\s*$", lines[j]):
            script_header_idx = j
            break
    assert script_header_idx is not None, "未找到 script: | 块（workflow 结构漂移？）"

    header = lines[script_header_idx]
    indent = len(header) - len(header.lstrip())
    body_lines: list[str] = []
    for line in lines[script_header_idx + 1 :]:
        if line.strip() == "":
            body_lines.append("")
            continue
        cur_indent = len(line) - len(line.lstrip())
        if cur_indent <= indent:
            break
        body_lines.append(line)
    body = "\n".join(body_lines)
    assert body.strip(), "script 块抽取为空（workflow 结构漂移？）"
    return body


def _node_available() -> str:
    """node 在场断言（缺 node=失败非跳过，先例 cf_contract_helpers.assert_node_contract）。"""
    node = shutil.which("node")
    assert node is not None, (
        "node not found in PATH — required for setup-labels idempotent contract"
    )
    result = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, f"node --version exited {result.returncode}: {result.stderr}"
    major = int(result.stdout.strip().lstrip("v").split(".")[0])
    assert major >= 18, f"node version {result.stdout.strip()} < 18"
    return node


# 测试输入：两个受控标签（新标签 + 已存在标签路径分开 mock）
_LABELS_INPUT = json.dumps(
    [
        {"name": "brand-new", "color": "112233", "description": "created path"},
        {"name": "already-there", "color": "445566", "description": "skipped path"},
    ]
)

# Node 宿主程序：mock github/core/context 三件 → 包 async 函数执行 script 主体。
# mock 断言通过 exit code + stdout 上的 JSON 结果行回传（RUN_RESULT: 前缀）。
# 占位符 __SCRIPT_BODY__（非 str.format：JS 花括号与 format 语法冲突）。
_NODE_HOST_TEMPLATE = """
const calls = [];
const outputs = {};
const logs = [];
const core = {
  setOutput: (k, v) => { outputs[k] = v; },
  setFailed: (msg) => { console.error("CORE_SET_FAILED: " + msg); process.exitCode = 1; },
  info: (msg) => logs.push(String(msg)),
};
const consoleLog = (...a) => logs.push(a.map(String).join(" "));
// script 主体用全局 console.log 输出（github-script 环境），此处拦截入 logs
const _origLog = console.log;
console.log = (...a) => { logs.push(a.map(String).join(" ")); };
// mock github.rest.issues.createLabel：按 EXISTING_NAMES 清单抛 {status: 422}
const existing = new Set(JSON.parse(process.env.EXISTING_NAMES));
const failStatus = process.env.FAIL_STATUS || "";
const github = {
  rest: {
    issues: {
      createLabel: async (params) => {
        calls.push(params);
        if (existing.has(params.name)) {
          const err = new Error("Validation Failed");
          err.status = failStatus === "" ? 422 : Number(failStatus);
          throw err;
        }
        return { status: 201 };
      },
    },
  },
};
const context = { repo: { owner: "test-owner", repo: "test-repo" } };

(async () => {
  __SCRIPT_BODY__
})().then(
  () => {
    console.log = _origLog;
    console.log("RUN_RESULT: " + JSON.stringify({ calls, outputs, logs }));
  },
  (e) => {
    console.log = _origLog;
    console.log("RUN_ERROR: " + String(e && e.status ? e.status : e));
    process.exitCode = 1;
  }
);
"""


def _run_script_in_node(
    node_bin: str,
    script_body: str,
    tmp_path: Path,
    *,
    existing_names: list[str],
    fail_status: str = "",
) -> subprocess.CompletedProcess:
    """组装宿主 JS → node 执行 script 主体，回传 CompletedProcess。"""
    host = _NODE_HOST_TEMPLATE.replace("__SCRIPT_BODY__", script_body)
    js_file = tmp_path / "setup_labels_host.js"
    js_file.write_text(host, encoding="utf-8")

    import os

    env = os.environ.copy()
    env["EXISTING_NAMES"] = json.dumps(existing_names)
    env["FAIL_STATUS"] = fail_status
    return subprocess.run(
        [node_bin, str(js_file)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        cwd=str(tmp_path),
    )


def _parse_run_result(stdout: str) -> dict:
    """解析宿主 stdout 的 RUN_RESULT JSON 行。"""
    for line in stdout.splitlines():
        if line.startswith("RUN_RESULT: "):
            return json.loads(line[len("RUN_RESULT: ") :])
    raise AssertionError(f"stdout 未含 RUN_RESULT 行（宿主异常？）:\n{stdout}")


@pytest.fixture
def node_bin() -> str:
    return _node_available()


@pytest.fixture
def script_body() -> str:
    """github-script 主体：抽取 + 预处理（插值替换为受控测试输入值）。"""
    raw = _extract_github_script_body(WORKFLOW.read_text(encoding="utf-8"))
    assert "${{ inputs.labels_json }}" in raw, (
        "script 主体未含 inputs.labels_json 插值锚（结构漂移？）"
    )
    return raw.replace("${{ inputs.labels_json }}", _LABELS_INPUT)


class TestSetupLabelsIdempotentContract:
    """422→skipped 幂等行为锁（mock createLabel/core，node 执行真 script 主体）。"""

    def test_new_label_created_and_existing_422_skipped(self, node_bin, script_body, tmp_path):
        """新标签 created++；已存在标签（createLabel 抛 {status: 422}）skipped++ 且 log
        ``Already exists``；outputs created_count=1 / skipped_count=1。"""
        r = _run_script_in_node(node_bin, script_body, tmp_path, existing_names=["already-there"])
        assert r.returncode == 0, f"node 执行失败:\n{r.stdout}\n{r.stderr}"
        result = _parse_run_result(r.stdout)

        assert [c["name"] for c in result["calls"]] == ["brand-new", "already-there"]
        assert "Created: brand-new" in result["logs"], f"应 log Created 行: {result['logs']}"
        assert "Already exists: already-there" in result["logs"], (
            f"422 应 log Already exists 行: {result['logs']}"
        )
        assert result["outputs"] == {"created_count": 1, "skipped_count": 1}, result["outputs"]

    def test_non_422_error_is_rethrown(self, node_bin, script_body, tmp_path):
        """非 422 错误（mock 抛 {status: 400}）必须 re-throw：step 失败（非零退出）、
        已存在标签不计入 skipped、outputs 不落（catch 只兜 422）。"""
        r = _run_script_in_node(
            node_bin,
            script_body,
            tmp_path,
            existing_names=["already-there"],
            fail_status="400",
        )
        assert r.returncode != 0, "非 422 错误必须 re-throw（node 退出非零）"
        assert "RUN_ERROR: 400" in r.stdout, f"re-throw 应带原错误 status=400: {r.stdout}"
        assert "RUN_RESULT" not in r.stdout, "re-throw 路径不得走到 setOutput 汇总"

    def test_all_new_labels_created_counts(self, node_bin, script_body, tmp_path):
        """无已存在标签：created=2 / skipped=0，无 Already exists 行。"""
        r = _run_script_in_node(node_bin, script_body, tmp_path, existing_names=[])
        assert r.returncode == 0, f"node 执行失败:\n{r.stdout}\n{r.stderr}"
        result = _parse_run_result(r.stdout)
        assert result["outputs"] == {"created_count": 2, "skipped_count": 0}
        assert not any("Already exists" in ln for ln in result["logs"])
        assert "Summary: 2 created, 0 skipped" in result["logs"]


class TestSetupLabelsWorkflowTextLocks:
    """workflow 文本锁（setup-labels.yml:39-40 域，码⑥ 缺口登记的 T2 同文件补锁）。"""

    def test_concurrency_group_namespaced_and_no_cancel(self):
        """concurrency 组名必须带 setup-labels-reusable 自命名空间前缀（防与 caller
        顶层组撞名自死锁），且 cancel-in-progress: false（幂等串行不取消）。"""
        text = WORKFLOW.read_text(encoding="utf-8")
        assert re.search(r"group:\s*setup-labels-reusable-\$\{\{", text), (
            "concurrency 组名必须以 setup-labels-reusable- 前缀自命名空间"
            "（INFRA-626 禁令：撞 caller 顶层组 = run 级自死锁）"
        )
        assert "cancel-in-progress: false" in text, (
            "cancel-in-progress: false 必须在场（label 创建幂等串行，取消会撕裂计数）"
        )
