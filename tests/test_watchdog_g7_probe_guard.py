"""刀7-A M-HEAL T-HEAL-4：G7 三 curl 超时钳制 + 兜底字面量双锁 + payload 注入面直测。

(a) 三处 Linear GraphQL curl（lookup / issueCreate / comment）各含
    `--connect-timeout 5 --max-time 15`（S2 落地前缺超时即红=真先红尾巴：
    慢死连接可在 set -euo pipefail 下挂住整个 sweep，10 分钟 timeout 被
    三个无界 curl 逐个吃穿）；
(b) 网络层兜底字面量双锁（与 tests/test_droid_review_watchdog_quota_sweep.py
    的 G7 降级断言同构，落本文件成第二道锁）：lookup/create 失败落显式
    标记值 + comment 原生 || 降级 warning，逐字保留；
(c) payload 注入面直测：行内 jq -n 构造的 GraphQL payload（payload 为
    行内构造非 lib helper——原稿 lib path-B 已删）对 mock LINEAR_PROJECT_ID
    做引号注入直测：外部值经 --arg + tojson 转义，`"` / `\\` / `$(...)`
    无法逃出 JSON 字符串面。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
WATCHDOG_PATH = REPO_ROOT / ".github/workflows/droid-review-watchdog.yml"

TIMEOUT_FLAGS = "--connect-timeout 5 --max-time 15"


def _sweep_run() -> str:
    data = yaml.safe_load(WATCHDOG_PATH.read_text(encoding="utf-8"))
    steps = data["jobs"]["quota-sweep"]["steps"]
    runs = [s["run"] for s in steps if isinstance(s.get("run"), str)]
    assert runs, "quota-sweep 无 run step"
    return runs[0]


def _linear_curl_count(run: str) -> int:
    return run.count("https://api.linear.app/graphql")


class TestG7CurlTimeoutClamps:
    """(a) 三 curl 超时钳制（S2：真先红尾巴——落地前本类红）。"""

    def test_exactly_three_linear_curls(self):
        run = _sweep_run()
        assert _linear_curl_count(run) == 3, (
            f"Linear GraphQL curl 应恰 3 处（lookup/create/comment），实际 {_linear_curl_count(run)}"
        )

    def test_all_three_curls_have_timeout_clamps(self):
        """三 curl 逐一携带 --connect-timeout 5 --max-time 15（无界挂死回归即红）。"""
        run = _sweep_run()
        lines = run.splitlines()
        curl_starts = [i for i, ln in enumerate(lines) if "curl -s" in ln]
        assert len(curl_starts) == 3, f"curl -s 起始行应恰 3 处，实际 {len(curl_starts)}"
        for i in curl_starts:
            # curl 命令跨行续行（\ 续行）：以调用终点（graphql URL 行）为界拼回
            j = i
            while "api.linear.app/graphql" not in lines[j]:
                j += 1
                assert j < len(lines), "curl 续行未闭合到 graphql URL（结构漂移）"
            command = "\n".join(lines[i : j + 1])
            assert TIMEOUT_FLAGS in command, (
                f"第 {i + 1} 行起的 Linear curl 缺超时钳制 {TIMEOUT_FLAGS!r}：\n{command}"
            )

    def test_timeout_clamp_count_exact_three(self):
        run = _sweep_run()
        assert run.count(TIMEOUT_FLAGS) == 3, (
            "超时钳制标记应恰 3 处（lookup/create/comment 各一；多则冗余少则漏钳）"
        )


class TestG7FallbackLiteralsDualLock:
    """(b) 网络层兜底字面量双锁（quota_sweep G7 降级断言同构，第二道锁）。"""

    def test_lookup_fallback_literal_preserved(self):
        run = _sweep_run()
        assert "|| LOOKUP_RESP='G7_LOOKUP_FAILED'" in run, (
            "G7 lookup curl 缺网络层兜底（Linear 不可达即红整个 sweep）"
        )

    def test_create_fallback_literal_preserved(self):
        run = _sweep_run()
        assert "|| CREATE_RESP='G7_CREATE_FAILED'" in run, (
            "G7 create curl 缺网络层兜底（Linear 不可达即红整个 sweep）"
        )

    def test_comment_fallback_warning_preserved(self):
        run = _sweep_run()
        assert (
            'https://api.linear.app/graphql >/dev/null 2>&1 || echo "::warning::Linear comment failed (G7 degraded to logs; sweep continues)."'
            in run
        ), "G7 comment curl 原生 || 降级 warning 兜底字面量漂移"

    def test_fallback_precedes_downstream_parse(self):
        """兜底次序：失败标记先于下游解析（失败值受门控、直入下游即红）。"""
        run = _sweep_run()
        assert run.index("G7_LOOKUP_FAILED") < run.index(".data.project.issues.nodes | type")
        assert run.index("G7_CREATE_FAILED") < run.index(".data.issueCreate.issue.id")


class TestG7PayloadInjectionSurface:
    """(c) payload 注入面直测：行内 jq -n GraphQL 构造对 mock 项目 ID 的引号注入。

    注入不变量口径：恶意值经 --arg + tojson 后在最终 GraphQL query 里是
    单个被引号包裹的 JSON 字符串字面量（恶意 `"` 被转义为 `\\"`），无法
    提前闭合字面量注入 GraphQL 结构（如 `}) { success } } }`）或命令
    替换。断言=①恶意值语义保留（JSON 层解析回原值）；②query 内不出现
    「转义后的提前闭合」攻击载荷原文（原文出现=引号未被转义=逃逸成功）。
    """

    @staticmethod
    def _run_jq_construct(query_template_args: list[str]) -> str:
        """执行与 workflow 行内同构的 jq -n 构造，返回 payload JSON 文本。"""
        proc = subprocess.run(
            ["jq", "-n", *query_template_args],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        return proc.stdout

    @staticmethod
    def _assert_no_early_closing(doc_query: str, malicious: str, label: str) -> None:
        # 提前闭合攻击面：载荷里的 `"` 若未经转义，其后的 GraphQL 结构注入
        # 文本（如 `}) { success } } }` / `} } #`）会以未转义原样出现在
        # 字面量外。口径：恶意值含 `"` + GraphQL 闭合字符的组合若以
        # 「未转义引号」形态出现即逃逸；断言字面量内部只有 `\\"` 形态。
        assert '\\"' + '"' not in doc_query.replace(malicious.replace('"', '\\"'), "<ESCAPED>"), (
            f"{label}: 恶意引号未被完整转义（存在逃逸残留）：{doc_query!r}"
        )

    def test_lookup_payload_quotes_survive_malicious_project_id(self):
        """lookup payload：含引号/反斜杠/命令替换的项目 ID 经 --arg+tojson 转义不逃逸。"""
        malicious = 'abc") }) { id } } } # $(rm -rf /)'
        payload = self._run_jq_construct(
            [
                "--arg",
                "pid",
                malicious,
                "--arg",
                "title",
                "[watchdog] quota-sweep observability",
                '{query: ("query { project(id: \\($pid | tojson)) { issues(first: 1, filter: { title: { eq: \\($title | tojson) } }) { nodes { id } } } }")}',
            ]
        )
        doc = json.loads(payload)
        # ①语义保留：转义后的字面量解析回原值（id 参数携带完整恶意串）
        assert malicious.replace('"', '\\"') in doc["query"], (
            f"项目 ID 转义形态缺失（外部值被改写）：{doc['query']!r}"
        )
        # ②零逃逸：不存在把恶意串提前送出字面量的未转义闭合
        self._assert_no_early_closing(doc["query"], malicious, "lookup payload")
        # GraphQL 结构面：注入的 `})` 序列只能以转义形态（在字面量内）存在
        assert doc["query"].count('abc\\"') == 1

    def test_create_payload_quotes_survive_malicious_title(self):
        """issueCreate payload：恶意 title 经 --arg+tojson 转义不逃出 JSON 字符串面。"""
        malicious = 'x") }) { issue { id } } } # '
        payload = self._run_jq_construct(
            [
                "--arg",
                "pid",
                "proj-123",
                "--arg",
                "title",
                malicious,
                '{query: ("mutation { issueCreate(input: { title: \\($title | tojson), description: \\"Auto-created by quota-sweep (G7). Do not close while the watchdog schedule is enabled.\\", projectId: \\($pid | tojson) }) { issue { id } } }")}',
            ]
        )
        doc = json.loads(payload)
        assert malicious.replace('"', '\\"') in doc["query"], (
            f"title 转义形态缺失：{doc['query']!r}"
        )
        self._assert_no_early_closing(doc["query"], malicious, "create payload")
        assert doc["query"].count('x\\"') == 1

    def test_comment_payload_quotes_survive_malicious_body(self):
        """issueCommentCreate payload：含引号/命令替换的 body 不逃逸字面量面。"""
        malicious = 'body") }) { success } } } # `id` $(touch /tmp/pwn)'
        payload = self._run_jq_construct(
            [
                "--arg",
                "issueId",
                "issue-1",
                "--arg",
                "body",
                malicious,
                '{query: ("mutation { issueCommentCreate(input: { issueId: \\($issueId | tojson), body: \\($body | tojson) }) { success } }")}',
            ]
        )
        doc = json.loads(payload)
        assert malicious.replace('"', '\\"') in doc["query"], f"body 转义形态缺失：{doc['query']!r}"
        self._assert_no_early_closing(doc["query"], malicious, "comment payload")
        assert doc["query"].count('body\\"') == 1

    def test_workflow_payload_construction_uses_jq_not_concat(self):
        """行内 payload 构造走 jq -n --arg（非裸字符串拼接）——payload 为行内构造。"""
        run = _sweep_run()
        assert run.count("jq -n --arg") >= 3, "行内 jq -n --arg 构造面少于 3 处（payload 构造漂移）"
