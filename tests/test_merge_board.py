"""Merge Board 契约测试（批 1b：Projects (v2) 看板排序层）。

三要素：
  1. 介质：Projects (v2) 看板（MERGE_BOARD_PROJECT_ID + MERGE_BOARD_COLUMN）
  2. 排序权威：看板列内 POSITION 序（用户拖卡 = 改优先级；机器绝不重排）
  3. 排序消费：每 tick 点名 dispatch auto-merge.yml（每 tick 最多一次；
     权威合并门在 auto-merge）

铁律（2026-11-03 用户裁定，business_policy 锁定）：
  看板顺序只决定「全绿者之间」的优先级；红 PR 不拦截它后面全绿的合并。
  防回归锚：#513 被红队头压 8h 事故。

风格对齐 tests/test_pr_queue_controller.py（subprocess bash + gh 全 mock）。
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
BOARD_SH = REPO_ROOT / "scripts" / "merge_board.sh"
BOARD_YML = REPO_ROOT / ".github" / "workflows" / "merge-board.yml"
TWO_GATES = ("substrate-gate-suite", "quality-gate")


# ── gh mock harness ──────────────────────────────────────────────────────


class GhMock:
    """PATH 前置的 gh stub：全 argv 记录进 JSONL，由 Python 回放器决策。

    规则 = (substring, response) 有序表；argv join 后含 substring 的第一条
    规则匹配。默认规则匹配即消费（one-shot，防泄漏）；前缀 "+" 的规则
    （如 "+pr view 501"）为 sticky：可重复匹配不消费（脚本内多次读板/
    多次 view 同一 PR 的幂等面）。substring 而非精确签名：多行 GraphQL
    query 体按特征子串（mutation 名 / -F 绑定值）定位，稳定可读。
    无匹配 → exit 3（stderr 留痕，测试 fail-loud）。
    """

    def __init__(self, tmp_path: Path) -> None:
        self.dir = tmp_path / "gh-mock"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.calls_file = self.dir / "calls.jsonl"
        self.rules_file = self.dir / "rules.json"
        self.calls_file.write_text("")
        self.rules_file.write_text("[]")
        (self.dir / "gh").write_text(
            "#!/usr/bin/env bash\n"
            'dir="$(cd "$(dirname "$0")" && pwd)"\n'
            'exec python3 "$dir/dispatch.py" "$@"\n'
        )
        (self.dir / "gh").chmod(0o755)
        (self.dir / "dispatch.py").write_text(
            "import json, sys\n"
            "from pathlib import Path\n"
            "\n"
            "d = Path(__file__).parent\n"
            "argv = sys.argv[1:]\n"
            'with open(d / "calls.jsonl", "a") as f:\n'
            '    f.write(json.dumps(argv) + "\\n")\n'
            'rules = json.loads((d / "rules.json").read_text())\n'
            'joined = " ".join(argv)\n'
            "for i, rule in enumerate(rules):\n"
            '    if rule["substr"] in joined:\n'
            '        if not rule["sticky"]:\n'
            "            rest = rules[:i] + rules[i + 1 :]\n"
            '            (d / "rules.json").write_text(json.dumps(rest))\n'
            '        resp = rule["response"]\n'
            '        if resp.get("fail"):\n'
            '            print(resp.get("stderr", "gh-mock failure"), file=sys.stderr)\n'
            '            sys.exit(resp.get("code", 3))\n'
            '        print(resp["stdout"])\n'
            "        sys.exit(0)\n"
            'print(f"gh-mock: no rule matched: {argv}", file=sys.stderr)\n'
            "sys.exit(3)\n"
        )

    def set_rules(self, rules: list[tuple[str, str | dict[str, Any]]]) -> None:
        """覆盖式设置规则表（每测试独立场景；str 视为 stdout）。

        键以 "+" 开头 = sticky（可重复匹配）；匹配子串为去掉 "+" 的余部。
        """
        table = []
        for key, resp in rules:
            sticky = key.startswith("+")
            substr = key[1:] if sticky else key
            table.append(
                {
                    "substr": substr,
                    "sticky": sticky,
                    "response": (resp if isinstance(resp, dict) else {"stdout": resp}),
                }
            )
        self.rules_file.write_text(json.dumps(table))

    def calls(self) -> list[list[str]]:
        return [json.loads(ln) for ln in self.calls_file.read_text().splitlines() if ln]

    def calls_matching(self, needle: str) -> list[list[str]]:
        n = needle[1:] if needle.startswith("+") else needle
        return [c for c in self.calls() if n in " ".join(c)]


@pytest.fixture()
def gh_mock(tmp_path: Path) -> GhMock:
    return GhMock(tmp_path)


def _run_board(
    args: list[str],
    *,
    gh_mock: GhMock,
    env_extra: dict[str, str] | None = None,
    stdin: str = "",
) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "PATH": f"{gh_mock.dir}:{os.environ.get('PATH', '')}",
        "REPO": "hdot123/infraro-core",
        "MERGE_BOARD_PROJECT_ID": "PVT_1",
        "MERGE_BOARD_COLUMN": "Queue",
        "MERGE_BOARD_ISSUE": "Merge Board",
        "MERGE_BOARD_DRY_RUN": "0",
        **(env_extra or {}),
    }
    return subprocess.run(
        ["bash", str(BOARD_SH), *args],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        env=env,
    )


def _gql_response(items: list[dict[str, Any]], options: list[str] | None = None) -> str:
    """Projects v2 board GraphQL 响应（POSITION 序 = 列表序）。"""
    options = options if options is not None else ["Queue", "Done"]
    return json.dumps(
        {
            "data": {
                "node": {
                    "id": "PVT_1",
                    "title": "Merge Board",
                    "items": {
                        "nodes": [
                            {
                                "id": item["itemId"],
                                "content": {
                                    "__typename": "PullRequest",
                                    "id": item["prId"],
                                    "number": item["prNumber"],
                                    "title": item.get("title", f"PR #{item['prNumber']}"),
                                    "url": item.get(
                                        "url", f"https://github.com/x/pull/{item['prNumber']}"
                                    ),
                                },
                                "fieldValueByName": {"name": item.get("column", "Queue")},
                            }
                            for item in items
                        ]
                    },
                    "field": {
                        "id": "PVTSSF_1",
                        "options": [{"id": f"OPT_{name}", "name": name} for name in options],
                    },
                }
            }
        }
    )


def _fleet(prs: list[dict[str, Any]]) -> str:
    """gh pr list 资格集响应。"""
    return json.dumps(
        [
            {
                "number": p["number"],
                "id": p.get("id", f"PR_{p['number']}"),
                "title": p.get("title", f"PR #{p['number']}"),
                "url": p.get("url", f"https://github.com/x/pull/{p['number']}"),
                "isDraft": p.get("isDraft", False),
                "labels": [{"name": ln} for ln in p.get("labels", [])],
            }
            for p in prs
        ]
    )


def _rollup(
    num: int,
    conclusions: dict[str, str] | None = None,
    *,
    behind: bool = False,
    mergeable: str | None = None,
    merge_state_status: str | None = None,
) -> str:
    """gh pr view 富集响应：conclusions 缺省 = 两门全绿（R-29(b) 口径）。"""
    conclusions = conclusions if conclusions is not None else {g: "success" for g in TWO_GATES}
    rollup = [
        {"name": name, "status": "completed", "conclusion": c} for name, c in conclusions.items()
    ]
    return json.dumps(
        {
            "number": num,
            "title": f"PR #{num}",
            "url": f"https://github.com/x/pull/{num}",
            "statusCheckRollup": rollup,
            "mergeStateStatus": merge_state_status or ("BEHIND" if behind else "CLEAN"),
            "mergeable": mergeable,
            "author": {"login": "alice"},
        }
    )


# GraphQL 读板调用特征：query 含 node(id: $project)（"+" 前缀 = sticky，
# 一个 tick 内多次读板幂等复用同一响应；mutation 同理）
BOARD_READ = "+node(id: $project)"
ADD_MUTATION = "+addProjectV2ItemById"
SET_COLUMN_MUTATION = "+updateProjectV2ItemFieldValue"
REMOVE_MUTATION = "+deleteProjectV2Item"


class TestMutationInputShape:
    """T1：GraphQL mutation input 形状锁（刀6-M1a 机会性补锁）。

    merge_board.sh 现网 mutation 串原文锁定：input 键集合改变（增/删/改名）
    即红——防 mutation 静默漂移破坏 Projects v2 写面。
    """

    def _script(self) -> str:
        return BOARD_SH.read_text(encoding="utf-8")

    def _mutation_block(self, start_marker: str, end_marker: str) -> str:
        script = self._script()
        start = script.index(start_marker)
        end = script.index(end_marker, start)
        return script[start:end]

    def test_add_item_mutation_input_shape(self) -> None:
        # addProjectV2ItemById input 必含 projectId+contentId 两键、无 ordering 键
        block = self._mutation_block("addProjectV2ItemById(input:", "item { id }")
        assert "projectId: $project" in block
        assert "contentId: $content" in block
        assert not re.search(r"\bordering\b", block), "input must not carry ordering keys"

    def test_update_item_mutation_input_shape(self) -> None:
        # updateProjectV2ItemFieldValue input 形状（align_board 置列现网原文）：
        # projectId/itemId/fieldId/value{singleSelectOptionId}
        block = self._mutation_block("updateProjectV2ItemFieldValue(input: {", "projectV2Item")
        assert "projectId: $project" in block
        assert "itemId: $item" in block
        assert "fieldId: $field" in block
        assert re.search(r"value:\s*\{\s*singleSelectOptionId:\s*\$option\s*\}", block)

    def test_delete_item_mutation_input_shape(self) -> None:
        # deleteProjectV2Item input 对象 itemId 单键（无其他键）
        block = self._mutation_block("deleteProjectV2Item(input:", "deletedItemId")
        keys = re.findall(r"(\w+):\s*\$\w+", block)
        assert keys == ["itemId"], f"input must be exactly {{itemId}}, got {keys}"


class TestRenderBoard:
    """render-board：纯函数（stdin 富集 JSON → markdown）。"""

    def _render(self, payload: dict[str, Any], gh_mock: GhMock) -> str:
        result = _run_board(["render-board"], gh_mock=gh_mock, stdin=json.dumps(payload))
        assert result.returncode == 0, result.stderr
        return result.stdout

    def test_renders_four_states(self, gh_mock: GhMock) -> None:
        out = self._render(
            {
                "column": "Queue",
                "generated_at": "2026-11-03T10:00:00Z",
                "prs": [
                    {
                        "number": 101,
                        "title": "red one",
                        "url": "https://x/1",
                        "near_green": False,
                        "first_red": "quality-gate",
                        "behind": False,
                    },
                    {
                        "number": 102,
                        "title": "green one",
                        "url": "https://x/2",
                        "near_green": True,
                        "first_red": None,
                        "behind": False,
                    },
                    {
                        "number": 103,
                        "title": "stale",
                        "url": "https://x/3",
                        "near_green": False,
                        "first_red": None,
                        "behind": True,
                    },
                    {
                        "number": 104,
                        "title": "waiting",
                        "url": "https://x/4",
                        "near_green": False,
                        "first_red": None,
                        "behind": False,
                    },
                ],
            },
            gh_mock,
        )
        assert "🔴 红 · quality-gate" in out
        assert "✅ 全绿待合" in out
        assert "⏪ BEHIND" in out
        assert "⏳ 未报齐" in out
        # 看板序即优先级序：101 优先级 1，104 优先级 4
        assert out.index("| 101 ") < out.index("| 102 ") < out.index("| 103 ") < out.index("| 104 ")

    def test_first_red_check_name_extracted(self, gh_mock: GhMock) -> None:
        out = self._render(
            {
                "column": "Queue",
                "generated_at": "2026-11-03T10:00:00Z",
                "prs": [
                    {
                        "number": 7,
                        "title": "t",
                        "url": "https://x/7",
                        "near_green": False,
                        "first_red": "legacy-lint",
                        "behind": False,
                    }
                ],
            },
            gh_mock,
        )
        assert "🔴 红 · legacy-lint" in out

    def test_empty_board_renders_placeholder(self, gh_mock: GhMock) -> None:
        out = self._render(
            {"column": "Queue", "generated_at": "2026-11-03T10:00:00Z", "prs": []}, gh_mock
        )
        assert "看板为空" in out

    def test_iron_rule_stated_in_footer(self, gh_mock: GhMock) -> None:
        out = self._render({"column": "Queue", "generated_at": "t", "prs": []}, gh_mock)
        assert "红 PR 不拦截" in out


class TestBoardAlignment:
    """对齐语义：新 PR append 尾、死 PR 移除、用户排序不被重排。"""

    def test_new_pr_appended_at_tail(self, gh_mock: GhMock) -> None:
        # 看板：#201 → #202；舰队出现新 PR #203 → 只 add #203（落尾）
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 201},
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 202},
                        ]
                    ),
                ),
                (
                    "+pr list",
                    _fleet([{"number": 201}, {"number": 202}, {"number": 203, "id": "PR_3"}]),
                ),
                (
                    ADD_MUTATION,
                    json.dumps({"data": {"addProjectV2ItemById": {"item": {"id": "I3"}}}}),
                ),
                (
                    SET_COLUMN_MUTATION,
                    json.dumps(
                        {"data": {"updateProjectV2ItemFieldValue": {"projectV2Item": {"id": "I3"}}}}
                    ),
                ),
                ("+pr view 201", _rollup(201)),
                ("+pr view 202", _rollup(202)),
                ("+pr view 203", _rollup(203)),
                ("+issue list", "[]"),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        adds = gh_mock.calls_matching(ADD_MUTATION)
        assert adds, f"expected add for new PR #203, calls={gh_mock.calls()}"
        assert any("PR_3" in " ".join(c) for c in adds), adds
        # append 面只 add 新卡；既有卡零重加、零移动
        assert not [c for c in adds if "PR_1" in " ".join(c) or "PR_2" in " ".join(c)]
        assert not gh_mock.calls_matching("moveProjectV2Item"), (
            "must never reorder user-dragged cards"
        )

    def test_closed_pr_removed(self, gh_mock: GhMock) -> None:
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 301},
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 302},
                        ]
                    ),
                ),
                ("+pr list", _fleet([{"number": 301}])),
                (
                    REMOVE_MUTATION,
                    json.dumps({"data": {"deleteProjectV2Item": {"deletedItemId": "I2"}}}),
                ),
                ("+pr view 301", _rollup(301)),
                ("+issue list", "[]"),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        deletes = gh_mock.calls_matching(REMOVE_MUTATION)
        assert deletes and any("-F item=I2" in " ".join(c) for c in deletes), gh_mock.calls()

    def test_user_ordering_never_rewritten(self, gh_mock: GhMock) -> None:
        """乱序看板（202 在 201 前）+ 新 PR：既有相对顺序不变（零 move/零 delete/零 re-add）。"""
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 202},
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 201},
                        ]
                    ),
                ),
                (
                    "+pr list",
                    _fleet([{"number": 201}, {"number": 202}, {"number": 203, "id": "PR_3"}]),
                ),
                (
                    ADD_MUTATION,
                    json.dumps({"data": {"addProjectV2ItemById": {"item": {"id": "I3"}}}}),
                ),
                (
                    SET_COLUMN_MUTATION,
                    json.dumps(
                        {"data": {"updateProjectV2ItemFieldValue": {"projectV2Item": {"id": "I3"}}}}
                    ),
                ),
                ("+pr view 202", _rollup(202)),
                ("+pr view 201", _rollup(201)),
                ("+pr view 203", _rollup(203)),
                ("+issue list", "[]"),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert not gh_mock.calls_matching("moveProjectV2Item"), "reorder forbidden"
        assert not gh_mock.calls_matching(REMOVE_MUTATION), (
            "existing live cards must not be removed"
        )
        adds = gh_mock.calls_matching(ADD_MUTATION)
        # 既有卡不重加：唯一 add 面向新 PR #203
        assert adds and all("PR_3" in " ".join(c) for c in adds), adds
        # 富集按看板序（202 先于 201）：dispatch 目标按看板序第一个全绿 = 202
        assert "dispatch_target=202" in result.stdout, result.stdout

    def test_draft_and_do_not_merge_excluded(self, gh_mock: GhMock) -> None:
        gh_mock.set_rules(
            [
                (BOARD_READ, _gql_response([{"itemId": "I1", "prId": "PR_1", "prNumber": 401}])),
                (
                    "+pr list",
                    _fleet(
                        [
                            {"number": 401},
                            {"number": 402, "isDraft": True},
                            {"number": 403, "labels": ["do-not-merge"]},
                        ]
                    ),
                ),
                ("+pr view 401", _rollup(401)),
                ("+issue list", "[]"),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert not gh_mock.calls_matching(ADD_MUTATION), "draft/do-not-merge must not be added"

    def test_no_merge_queue_label_traffic(self, gh_mock: GhMock) -> None:
        """零 merge-queue 系标签读写（队列介质已退役）。"""
        gh_mock.set_rules(
            [
                (BOARD_READ, _gql_response([])),
                ("+pr list", _fleet([])),
                ("+issue list", "[]"),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        all_calls = " ".join(" ".join(c) for c in gh_mock.calls())
        assert "merge-queue" not in all_calls
        assert "add-label" not in all_calls and "remove-label" not in all_calls


class TestIronRuleDispatch:
    """铁律：看板头部红、尾部全绿 → dispatch 目标必须是尾部全绿者。"""

    def test_head_red_tail_green_dispatches_tail(self, gh_mock: GhMock) -> None:
        # #513 防回归：头部红 PR 不得压住尾部全绿者
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 501},
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 502},
                        ]
                    ),
                ),
                ("+pr list", _fleet([{"number": 501}, {"number": 502}])),
                (
                    "+pr view 501",
                    _rollup(
                        501,
                        {
                            "substrate-gate-suite": "success",
                            "quality-gate": "failure",
                        },
                    ),
                ),
                ("+pr view 502", _rollup(502)),
                ("+issue list", "[]"),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=502" in result.stdout, result.stdout
        dispatched = gh_mock.calls_matching("workflow run")
        assert dispatched, "expected one dispatch call"
        joined = " ".join(dispatched[0])
        assert "auto-merge.yml" in joined and "pr_number=502" in joined, dispatched
        # 每 tick 最多一次
        assert len(dispatched) == 1

    def test_first_green_by_board_order_wins(self, gh_mock: GhMock) -> None:
        # 两个全绿：看板序在前者被点名（顺序只决定全绿者之间的优先级）
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 602},
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 601},
                        ]
                    ),
                ),
                ("+pr list", _fleet([{"number": 601}, {"number": 602}])),
                ("+pr view 602", _rollup(602)),
                ("+pr view 601", _rollup(601)),
                ("+issue list", "[]"),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=602" in result.stdout
        assert len(gh_mock.calls_matching("workflow run")) == 1

    def test_no_green_no_dispatch(self, gh_mock: GhMock) -> None:
        gh_mock.set_rules(
            [
                (BOARD_READ, _gql_response([{"itemId": "I1", "prId": "PR_1", "prNumber": 701}])),
                ("+pr list", _fleet([{"number": 701}])),
                (
                    "+pr view 701",
                    _rollup(
                        701,
                        {
                            "substrate-gate-suite": "success",
                            "quality-gate": "success",
                            "legacy-lint": "failure",
                        },
                    ),
                ),
                ("+issue list", "[]"),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=" in result.stdout
        assert not gh_mock.calls_matching("workflow run")

    def test_empty_rollup_not_green(self, gh_mock: GhMock) -> None:
        # check 未报齐（空 rollup）≠ 全绿：不点名（fail-closed，权威门在 auto-merge）
        empty = json.dumps(
            {
                "number": 801,
                "title": "PR #801",
                "url": "https://github.com/x/pull/801",
                "statusCheckRollup": [],
                "mergeStateStatus": "CLEAN",
                "author": {"login": "alice"},
            }
        )
        gh_mock.set_rules(
            [
                (BOARD_READ, _gql_response([{"itemId": "I1", "prId": "PR_1", "prNumber": 801}])),
                ("+pr list", _fleet([{"number": 801}])),
                ("+pr view 801", empty),
                ("+issue list", "[]"),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=" in result.stdout
        assert not gh_mock.calls_matching("workflow run")


class TestUnmergeableCallout:
    """T2：不可合卡负对照（刀6-M1a 1.1③）＋ enrich 过滤谓词直测。

    行为锁（G4-③）：头卡不可合（CONFLICTING/DIRTY/BLOCKED 三态参数化）＋
    尾卡全绿 → 点名尾卡——不可合卡不占点名，与红卡同属「跳过继续往后找」
    （红不拦绿铁律面零改动：pick_and_dispatch 扫描行为不动）。
    """

    @pytest.mark.parametrize("unmergeable_state", ["CONFLICTING", "BLOCKED", "DIRTY"])
    def test_head_unmergeable_tail_green_dispatches_tail(
        self, gh_mock: GhMock, unmergeable_state: str
    ) -> None:
        if unmergeable_state == "CONFLICTING":
            head = _rollup(501, mergeable="CONFLICTING", merge_state_status="DIRTY")
        elif unmergeable_state == "BLOCKED":
            head = _rollup(501, merge_state_status="BLOCKED")
        else:  # DIRTY
            head = _rollup(501, merge_state_status="DIRTY")
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 501},
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 502},
                        ]
                    ),
                ),
                ("+pr list", _fleet([{"number": 501}, {"number": 502}])),
                ("+pr view 501", head),
                ("+pr view 502", _rollup(502)),
                ("+issue list", "[]"),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=502" in result.stdout, result.stdout
        dispatched = gh_mock.calls_matching("workflow run")
        assert dispatched and "pr_number=502" in " ".join(dispatched[0]), dispatched
        assert len(dispatched) == 1, "every tick allows at most one dispatch"

    def test_all_unmergeable_no_dispatch(self, gh_mock: GhMock) -> None:
        # 板上全部不可合 → 点名面空（fail-closed；不新增阻塞，只是无绿可点）
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 511},
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 512},
                        ]
                    ),
                ),
                ("+pr list", _fleet([{"number": 511}, {"number": 512}])),
                ("+pr view 511", _rollup(511, mergeable="CONFLICTING")),
                ("+pr view 512", _rollup(512, merge_state_status="BLOCKED")),
                ("+issue list", "[]"),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=" in result.stdout
        assert not gh_mock.calls_matching("workflow run")

    def test_unmergeable_stays_on_board_renders_fifth_state(self, gh_mock: GhMock) -> None:
        # 不可合卡移出点名面但保留状态板展示（⛔ 第五态行）
        gh_mock.set_rules(
            [
                (
                    BOARD_READ,
                    _gql_response(
                        [
                            {"itemId": "I1", "prId": "PR_1", "prNumber": 521},
                            {"itemId": "I2", "prId": "PR_2", "prNumber": 522},
                        ]
                    ),
                ),
                ("+pr list", _fleet([{"number": 521}, {"number": 522}])),
                ("+pr view 521", _rollup(521, mergeable="CONFLICTING")),
                ("+pr view 522", _rollup(522)),
                ("+issue list", "[]"),
                ("+issue create", "https://github.com/hdot123/infraro-core/issues/55"),
                ("+issue pin", ""),
                ("+issue view 55", json.dumps({"comments": []})),
                ("+issue comment", ""),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=522" in result.stdout, result.stdout
        # 状态板含不可合行（sentinel 评论 body 携带 ⛔ 行）
        comments = gh_mock.calls_matching("issue comment")
        assert comments, "status board comment expected"
        # 评论 body 经 -f body= 传参；从调用 argv 里找 ⛔（不可合标记）
        assert any("⛔" in " ".join(c) for c in comments), comments

    @staticmethod
    def _extract_jq_program(anchor: str, *, closing: str) -> str:
        """从 merge_board.sh 原文提取指定 jq 程序（直测面 = 仓内正本，零复制）。"""
        script = BOARD_SH.read_text(encoding="utf-8")
        start = script.index(anchor)
        prog_start = script.index("jq -c '", start) + len("jq -c '")
        prog_end = script.index(closing, prog_start)
        return script[prog_start:prog_end]

    def test_enrich_filter_predicate_direct(self) -> None:
        # enrich 谓词直测：CONFLICTING/BLOCKED/DIRTY 三态 → unmergeable 位真值
        enrich_prog = self._extract_jq_program('echo "$row" | jq -c', closing="\n  '")
        cases = [
            ({"mergeable": "CONFLICTING", "mergeStateStatus": "DIRTY"}, "CONFLICTING"),
            ({"mergeable": "MERGEABLE", "mergeStateStatus": "BLOCKED"}, "BLOCKED"),
            ({"mergeable": "MERGEABLE", "mergeStateStatus": "DIRTY"}, "DIRTY"),
            ({"mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN"}, None),
            ({"mergeable": "UNKNOWN", "mergeStateStatus": "BEHIND"}, None),
        ]
        for src, expected in cases:
            row = {
                "number": 1,
                "title": "t",
                "url": "u",
                "statusCheckRollup": [],
                "author": {"login": "a"},
                **src,
            }
            proc = subprocess.run(
                ["jq", "-c", enrich_prog], input=json.dumps(row), capture_output=True, text=True
            )
            assert proc.returncode == 0, proc.stderr
            out = json.loads(proc.stdout)
            assert out["unmergeable_reason"] == expected, (src, out)
            assert out["unmergeable"] is (expected is not None), (src, out)
            assert out["callout_blocked"] is (expected is not None), (src, out)

    def test_filter_unmergeable_predicate_direct(self) -> None:
        # filter 谓词直测：仅 unmergeable != true 的行存活（相对序保持）
        prog = self._extract_jq_program("filter_unmergeable()", closing="'\n}")
        rows = [
            {"number": 1, "unmergeable": True, "unmergeable_reason": "CONFLICTING"},
            {"number": 2, "unmergeable": True, "unmergeable_reason": "BLOCKED"},
            {"number": 3, "unmergeable": True, "unmergeable_reason": "DIRTY"},
            {"number": 4, "unmergeable": False, "unmergeable_reason": None},
            {"number": 5},
        ]
        proc = subprocess.run(
            ["jq", "-c", prog], input=json.dumps(rows), capture_output=True, text=True
        )
        assert proc.returncode == 0, proc.stderr
        assert [r["number"] for r in json.loads(proc.stdout)] == [4, 5]


class TestIdleWithoutVars:
    """vars 未配置 → 空转退出 0（编排器建板接线前脚本不炸）。"""

    def test_missing_project_id_exits_zero(self, gh_mock: GhMock) -> None:
        result = _run_board(
            ["reconcile"], gh_mock=gh_mock, env_extra={"MERGE_BOARD_PROJECT_ID": ""}
        )
        assert result.returncode == 0, result.stderr
        assert "idle" in result.stderr
        assert not gh_mock.calls(), f"no gh calls expected, got {gh_mock.calls()}"


class TestStatusBoard:
    """状态板：置顶 issue 固定评论（幂等复用，按标题查找/创建）。"""

    def test_creates_and_pins_when_missing(self, gh_mock: GhMock) -> None:
        gh_mock.set_rules(
            [
                (BOARD_READ, _gql_response([{"itemId": "I1", "prId": "PR_1", "prNumber": 901}])),
                ("+pr list", _fleet([{"number": 901}])),
                ("+pr view 901", _rollup(901)),
                ("+issue list", "[]"),  # 状态 issue 不存在
                ("+issue create", "https://github.com/hdot123/infraro-core/issues/55"),
                ("+issue pin", ""),
                ("+issue view 55", json.dumps({"comments": []})),  # 尚无 sentinel 评论
                ("+issue comment", ""),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert gh_mock.calls_matching("issue create"), "status issue must be created when missing"
        assert gh_mock.calls_matching("issue pin"), "status issue must be pinned"
        assert gh_mock.calls_matching("issue comment"), "initial status comment must be posted"

    def test_edits_existing_sentinel_comment_not_new(self, gh_mock: GhMock) -> None:
        # 已有 sentinel 评论 → PATCH 该评论，不再新评论
        gh_mock.set_rules(
            [
                (BOARD_READ, _gql_response([{"itemId": "I1", "prId": "PR_1", "prNumber": 911}])),
                ("+pr list", _fleet([{"number": 911}])),
                ("+pr view 911", _rollup(911)),
                ("+issue list", json.dumps([{"number": 66, "title": "Merge Board"}])),
                (
                    "+issue view 66",
                    json.dumps(
                        {
                            "comments": [
                                {"id": 1001, "body": "<!-- merge-board-status --> old"},
                                {"id": 1002, "body": "unrelated human comment"},
                            ]
                        }
                    ),
                ),
                ("+PATCH repos/hdot123/infraro-core/issues/comments/1001", ""),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert gh_mock.calls_matching("issues/comments/1001"), "must PATCH the sentinel comment"
        assert not gh_mock.calls_matching("issue comment"), "must not spam a new comment"
        assert not gh_mock.calls_matching("issue create"), "must reuse existing issue by title"

    def test_reconcile_survives_status_issue_failure(self, gh_mock: GhMock) -> None:
        # 状态面故障不炸 tick（warning 降级；点名 dispatch 已完成）
        gh_mock.set_rules(
            [
                (BOARD_READ, _gql_response([{"itemId": "I1", "prId": "PR_1", "prNumber": 921}])),
                ("+pr list", _fleet([{"number": 921}])),
                ("+pr view 921", _rollup(921)),
                ("+issue list", {"fail": True, "stderr": "boom"}),
                ("+workflow run", ""),
            ]
        )
        result = _run_board(["reconcile"], gh_mock=gh_mock)
        assert result.returncode == 0, result.stderr
        assert "dispatch_target=921" in result.stdout
        assert "warning" in result.stderr


class TestWorkflowContract:
    """merge-board.yml 契约：触发/kill-switch/权限/凭证。"""

    def _load(self) -> dict[str, Any]:
        return yaml.safe_load(BOARD_YML.read_text(encoding="utf-8"))

    def test_name_and_triggers(self) -> None:
        doc = self._load()
        assert doc["name"] == "Merge Board"
        triggers = doc.get("on") or doc.get(True)
        assert triggers["schedule"] == [{"cron": "*/5 * * * *"}]
        assert "workflow_dispatch" in triggers

    def test_kill_switch_requires_enabled(self) -> None:
        doc = self._load()
        cond = doc["jobs"]["board-tick"]["if"]
        assert "MERGE_BOARD_ENABLED" in cond and "'enabled'" in cond, cond
        # vars 引用带 || 兜底（TestRepoVariablesExistence 契约：无兜底引用须已建档）
        raw = BOARD_YML.read_text(encoding="utf-8")
        assert re.search(
            r"vars\.MERGE_BOARD_ENABLED \|\|", raw
        ) or "MERGE_BOARD_ENABLED || ''" in raw.replace("${{ ", "").replace(" }}", "")

    def test_top_level_read_baseline_and_job_permissions(self) -> None:
        doc = self._load()
        assert doc["permissions"] == {"contents": "read"}
        perms = doc["jobs"]["board-tick"]["permissions"]
        assert perms == {
            "contents": "read",
            "issues": "write",
            "actions": "write",
            "pull-requests": "read",
        }

    def test_self_hosted_runner_and_no_cancel(self) -> None:
        doc = self._load()
        job = doc["jobs"]["board-tick"]
        assert job["runs-on"] == ["pve-linux"]
        assert doc["concurrency"]["cancel-in-progress"] is False

    def test_token_prefers_dispatch_pat(self) -> None:
        raw = BOARD_YML.read_text(encoding="utf-8")
        assert "secrets.DISPATCH_TOKEN || secrets.GITHUB_TOKEN" in raw
        # PAT scope 说明（编排器核对 project scope）
        assert "project" in raw

    def test_dispatch_channel_is_auto_merge_shell(self) -> None:
        script = BOARD_SH.read_text(encoding="utf-8")
        assert 'gh workflow run "$WORKFLOW_TARGET"' in script
        assert "auto-merge.yml" in script
        # 零 merge-queue 系标签介质（退役标签名不得出现在任何 gh 调用行）
        gh_lines = [ln for ln in script.splitlines() if "gh " in ln]
        assert not any("merge-queue" in ln for ln in gh_lines), (
            "retired queue labels must not appear in any gh invocation"
        )

    def test_status_board_issue_defaults(self) -> None:
        script = BOARD_SH.read_text(encoding="utf-8")
        assert 'ISSUE_TITLE="${MERGE_BOARD_ISSUE:-Merge Board}"' in script
        raw = BOARD_YML.read_text(encoding="utf-8")
        assert "MERGE_BOARD_ISSUE" in raw


class TestTokenPreflightStep:
    """T6：token 预检步结构断言（刀6-M1a 补正 3️⃣(b)）。

    锁面：预检步存在、位置在 Checkout 与 reconcile 之间、恒 exit 0 语义
    （fail-visible not fail-loud）、::warning:: 诊断通道在位。
    """

    @staticmethod
    def _raw() -> str:
        return BOARD_YML.read_text(encoding="utf-8")

    @staticmethod
    def _steps() -> list[dict[str, Any]]:
        doc = yaml.safe_load(TestTokenPreflightStep._raw())
        return doc["jobs"]["board-tick"]["steps"]

    def test_preflight_step_exists_between_checkout_and_reconcile(self) -> None:
        steps = self._steps()
        names = [s.get("name") for s in steps]
        assert "DISPATCH_TOKEN 预检" in names, names
        assert names.index("DISPATCH_TOKEN 预检") == names.index("Checkout board script") + 1
        assert names.index("Run reconcile tick") == names.index("DISPATCH_TOKEN 预检") + 1

    def test_preflight_always_exits_zero(self) -> None:
        # 恒 exit 0：诊断分支全部显式 exit 0 收口（fail-visible not fail-loud）
        step = next(s for s in self._steps() if s.get("name") == "DISPATCH_TOKEN 预检")
        run = step["run"]
        # 失败分支显式 exit 0 + 末尾总收口 exit 0
        assert run.count("exit 0") >= 2, "each diagnosis path must exit 0 explicitly"
        assert not re.search(r"exit\s+1", run), "preflight must never fail the step"

    def test_preflight_warning_channel_in_place(self) -> None:
        # 诊断输出双通道之一：::warning:: 进 run log（可断言面）
        raw = self._raw()
        assert "::warning::" in raw

    def test_preflight_scopes_probe_three_states(self) -> None:
        # X-OAuth-Scopes 三态探针：gh api -i /user；带头=classic、无头=fine-grained、失败=回落
        step = next(s for s in self._steps() if s.get("name") == "DISPATCH_TOKEN 预检")
        run = step["run"]
        assert "gh api -i /user" in run
        assert "x-oauth-scopes" in run.lower()
        assert "classic PAT" in run and "fine-grained PAT" in run and "GITHUB_TOKEN" in run

    def test_preflight_step_summary_channel_in_place(self) -> None:
        # 诊断输出双通道之二：step summary
        step = next(s for s in self._steps() if s.get("name") == "DISPATCH_TOKEN 预检")
        assert "GITHUB_STEP_SUMMARY" in step["run"]

    @staticmethod
    def _run_preflight_block(tmp_path: Path, gh_mode: str) -> subprocess.CompletedProcess[str]:
        """假 gh 三态驱动预检步 run 块（G2-② 单测面）。

        gh_mode: header / noheader / fail403。
        """
        gh_dir = tmp_path / f"gh-{gh_mode}"
        gh_dir.mkdir(exist_ok=True)
        body = {
            "header": 'printf \'HTTP/2.0 200 OK\\nx-oauth-scopes: repo, project\\n\\n{"login":"u"}\\n\'',
            "noheader": 'printf \'HTTP/2.0 200 OK\\n\\n{"login":"u"}\\n\'',
            "fail403": "printf 'gh: Not Found (HTTP 403)\\n' >&2; exit 1",
        }[gh_mode]
        (gh_dir / "gh").write_text(f"#!/usr/bin/env bash\n{body}\n")
        (gh_dir / "gh").chmod(0o755)
        step = next(
            s for s in TestTokenPreflightStep._steps() if s.get("name") == "DISPATCH_TOKEN 预检"
        )
        summary = tmp_path / f"summary-{gh_mode}.md"
        script = tmp_path / f"preflight-{gh_mode}.sh"
        script.write_text(step["run"])
        env = {
            **os.environ,
            "PATH": f"{gh_dir}:{os.environ.get('PATH', '')}",
            "GITHUB_STEP_SUMMARY": str(summary),
            "GH_TOKEN": "fake",
        }
        return subprocess.run(
            ["bash", str(script)], capture_output=True, text=True, timeout=60, check=False, env=env
        )

    @pytest.mark.parametrize("gh_mode", ["header", "noheader", "fail403"])
    def test_preflight_three_states_bash_logic(self, tmp_path: Path, gh_mode: str) -> None:
        # G2-② 三态单测：带头=classic 列 scopes、无头=fine-grained、失败=回落 GITHUB_TOKEN
        result = self._run_preflight_block(tmp_path, gh_mode)
        summary_file = tmp_path / f"summary-{gh_mode}.md"
        summary_text = summary_file.read_text(encoding="utf-8") if summary_file.exists() else ""
        out = result.stdout + summary_text
        assert result.returncode == 0, f"preflight must always exit 0 ({gh_mode}): {result.stderr}"
        assert "::warning::" in out, f"warning channel required ({gh_mode})"
        if gh_mode == "header":
            assert "classic PAT" in out and "repo, project" in out
        elif gh_mode == "noheader":
            assert "fine-grained PAT" in out
        else:
            assert "403" in out and "GITHUB_TOKEN" in out

    def test_reconcile_failure_error_hint_in_place(self) -> None:
        # R6：reconcile 非 0 退出时 ::error:: 行 + token 类型根因提示；退出码语义不变
        step = next(s for s in self._steps() if s.get("name") == "Run reconcile tick")
        run = step["run"]
        assert "::error::" in run
        assert "project scope" in run, "hint must name classic PAT project scope as root cause"
        assert 'exit "$rc"' in run, "fail-loud exit-code semantics unchanged"
