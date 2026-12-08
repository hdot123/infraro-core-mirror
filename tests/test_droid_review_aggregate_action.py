"""droid-review-aggregate composite action 契约测试（capability-export，lead 形态）

锁定聚合发布 composite 的不变量（班长制换装后形态）：
- composite 形态（不改 caller 的 check 名——`droid-review` 精确契约）
- inputs 为 lead 形态：github-token / pr-number / head-sha / docs-only /
  base-sha / lead-pipeline-result（shards/shards-result 双键已随分片退役）
- 内嵌 publish_findings.py 与引擎权威副本字节一致（自包含分发，先例：
  actions/branch-cleanup 的 test_branch_cleanup_action_copies.py）
- composite 内禁止 vars./secrets. context 引用（GitHub composite 上下文不可用，
  2026-08-27 branch-cleanup vars 事故先例；token 由 caller 以 input 传入）
- artifact 下载 pattern 保持 droid-review-debug- 前缀且锚 lead 工件（-lead*）
- 发布 glob 锚 findings-lead-*（与自仓聚合 job 单一形态）
- run 块引用脚本必须在 action 目录内解析（$GITHUB_ACTION_PATH，禁止 ../ 越出）
"""

import json
import re
from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.schema, pytest.mark.business_policy]

REPO_ROOT = Path(__file__).resolve().parent.parent
ACTION_DIR = REPO_ROOT / "actions/droid-review-aggregate"
ACTION_YML = ACTION_DIR / "action.yml"
ENGINE_PUBLISH = REPO_ROOT / "src/infra_core/engine/droid_review/publish_findings.py"


@pytest.fixture(scope="module")
def action_data() -> dict:
    return yaml.safe_load(ACTION_YML.read_text())


class TestCompositeShape:
    def test_is_composite(self, action_data):
        assert action_data["runs"]["using"] == "composite"

    def test_required_inputs(self, action_data):
        inputs = action_data["inputs"]
        for name in (
            "github-token",
            "pr-number",
            "head-sha",
            "docs-only",
            "lead-pipeline-result",
        ):
            assert name in inputs, f"composite 缺少 input: {name}"
        assert inputs["github-token"].get("required") is True
        # shard 形态输入不得回流（分片已退役，capability-export 收敛面）
        for retired in ("shards", "shards-result"):
            assert retired not in inputs, f"shard 形态 input 复活: {retired}"

    def test_base_sha_input_optional(self, action_data):
        """base-sha 为可选 input（caller 透传 lead reusable 的 base_sha 输出；
        缺省回落 PR 事件 base sha，均缺=不抑制 fail-closed）。"""
        base_sha = action_data["inputs"].get("base-sha")
        assert base_sha is not None, "composite 缺少可选 input: base-sha"
        assert base_sha.get("required") is False
        assert base_sha.get("default") == ""

    def test_all_run_steps_declare_shell(self, action_data):
        """composite run 步骤必须显式 shell: bash（缺省即失败）"""
        for step in action_data["runs"]["steps"]:
            if "run" in step:
                assert step.get("shell") == "bash", f"step {step.get('name')} 缺少 shell: bash"


class TestCompositeContextGuard:
    """composite action 内 vars/secrets context 不可用（branch-cleanup 事故先例）。

    模板校验（Unrecognized named-value）只有 actionlint 能查 workflow 层的
    引用，composite 内部引用要到运行时才爆——这里静态锁定零出现。
    """

    def test_no_vars_context(self):
        raw = ACTION_YML.read_text()
        assert not re.search(r"\$\{\{\s*vars\.", raw), "composite 内禁止 vars. context"

    def test_no_secrets_context(self):
        raw = ACTION_YML.read_text()
        assert not re.search(r"\$\{\{\s*secrets\.", raw), (
            "composite 内禁止 secrets. context——token 必须经 input 传入"
        )

    def test_token_flows_from_input_to_env(self, action_data):
        publish_step = next(
            (s for s in action_data["runs"]["steps"] if s.get("name") == "Publish findings"),
            None,
        )
        assert publish_step is not None
        assert publish_step["env"]["GH_TOKEN"] == "${{ inputs.github-token }}"


class TestArtifactAndScriptPaths:
    def test_download_pattern_keeps_debug_prefix(self, action_data):
        download_step = next(
            (
                s
                for s in action_data["runs"]["steps"]
                if s.get("uses", "").startswith("actions/download-artifact")
            ),
            None,
        )
        assert download_step is not None, "缺少 findings artifact 下载步骤"
        pattern = download_step["with"]["pattern"]
        assert pattern.startswith("droid-review-debug-"), f"pattern 前缀漂移：{pattern}"
        # r14 P1（翻转 r9 的 attempt 锚）：partial rerun（re-run failed jobs）
        # 只以新 attempt 号重跑失败的聚合腿，成功腿保留旧 attempt 上传名——
        # attempt 锚 pattern 零命中 → fail-closed 守卫再红 → 标准恢复路径永不
        # 转绿（只剩 full re-run）。pattern 无 attempt 锚 + 上传名带段，同锁
        # 撞名与恢复两面（陈旧副本由 findings 去重/轮次语义消化）。
        assert pattern == "droid-review-debug-${{ github.run_id }}-lead*", (
            f"pattern 必须 attempt 无关且无字面引号（r15 P1 孤立引号零命中）：{pattern}"
        )
        assert not pattern.endswith("-${{ github.run_attempt }}"), (
            "attempt 锚下载 pattern 必须移除（re-run failed jobs 不可恢复）"
        )
        assert "-shard-" not in pattern, "shard 工件面回流"

    def test_publish_script_resolves_within_action_dir(self, action_data):
        """run 块引用脚本必须 $GITHUB_ACTION_PATH/<script>（禁止 ../ 越出）"""
        publish_step = next(
            (s for s in action_data["runs"]["steps"] if s.get("name") == "Publish findings"),
            None,
        )
        assert "$GITHUB_ACTION_PATH/publish_findings.py" in publish_step["run"]
        for step in action_data["runs"]["steps"]:
            if "run" in step:
                assert "../" not in step["run"], f"step {step.get('name')} run 块包含路径穿越"

    def test_publish_script_exists_in_action_dir(self):
        assert (ACTION_DIR / "publish_findings.py").exists()

    def test_publish_args_unchanged(self, action_data):
        """--pattern/--pr-number/--repository/--commit-id/--baseline-ref 接口与引擎版一致"""
        publish_step = next(
            (s for s in action_data["runs"]["steps"] if s.get("name") == "Publish findings"),
            None,
        )
        run_block = publish_step["run"]
        for arg in ("--pattern", "--pr-number", "--repository", "--commit-id", "--baseline-ref"):
            assert arg in run_block


class TestBundledPublishCopy:
    """action 内嵌 publish_findings.py 与引擎权威副本字节一致（drift 防护）"""

    def test_copy_matches_engine_copy(self):
        assert ENGINE_PUBLISH.exists(), "引擎权威副本缺失"
        bundled = (ACTION_DIR / "publish_findings.py").read_bytes()
        engine = ENGINE_PUBLISH.read_bytes()
        assert bundled == engine, (
            "actions/droid-review-aggregate/publish_findings.py 与 "
            "src/infra_core/engine/droid_review/publish_findings.py 漂移——"
            "action 自包含分发要求字节一致，改动必须双侧同步并经 PR 评审"
        )

    def test_copy_git_mode_matches_engine(self):
        import subprocess

        result = subprocess.run(
            [
                "git",
                "ls-files",
                "--stage",
                str(ACTION_DIR / "publish_findings.py"),
                str(ENGINE_PUBLISH),
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        modes = [line.split()[1] for line in result.stdout.splitlines() if line.strip()]
        assert len(modes) == 2, f"git index 应含两份副本，实际: {result.stdout!r}"
        assert modes[0] == modes[1], f"git 文件模式漂移：{modes}"

    def test_bundled_module_resolution_matches_shared(self):
        """共享解析器分发包副本与 scripts/ 正本字节一致（M2 获批切换批）。

        发布器切共享解析器后，聚合 action 自包含分发要求 module_resolution.py
        随包平铺（caller 仓 runner 无法 import 引擎仓 scripts/）；镜像仓打包
        须携带该件，漂移即红。"""
        shared = REPO_ROOT / "scripts" / "module_resolution.py"
        assert shared.exists(), "scripts/module_resolution.py 正本缺失"
        bundled = ACTION_DIR / "module_resolution.py"
        assert bundled.exists(), "聚合 action 分发包缺 module_resolution.py"
        assert bundled.read_bytes() == shared.read_bytes(), (
            "actions/droid-review-aggregate/module_resolution.py 与 "
            "scripts/module_resolution.py 漂移——分发包副本必须与正本字节一致"
        )


class TestFailClosedSemantics:
    def test_zero_artifact_fail_closed_guard(self, action_data):
        """round-6 P1（与自仓聚合 job 同款）：下载步之后、发布步之前必须有
        零 artifact fail-closed 守卫——pinned download-artifact pattern 零匹配
        不报错，零落盘时 publish「No findings to publish」exit 0 → 消费仓
        check 假绿。守卫必须含 ::error:: + exit 1。"""
        steps = action_data["runs"]["steps"]
        dl_at = next(
            i
            for i, s in enumerate(steps)
            if s.get("uses", "").startswith("actions/download-artifact")
        )
        pub_at = next(i for i, s in enumerate(steps) if s.get("name") == "Publish findings")
        guards = [
            s
            for s in steps[dl_at + 1 : pub_at]
            if s.get("run")
            and "findings-lead-*.json" in str(s.get("run"))
            and "::error::" in str(s.get("run"))
            and "exit 1" in str(s.get("run"))
        ]
        assert guards, "下载步与发布步之间必须有零 artifact fail-closed 守卫步"

    def test_stale_findings_cleared_before_download(self, action_data):
        """round-6 P1（与自仓聚合 job 同款）：共享 runner 残留清扫必须先于
        下载步——残留的他仓 findings 会被当本轮产物发布。"""
        steps = action_data["runs"]["steps"]
        dl_at = next(
            i
            for i, s in enumerate(steps)
            if s.get("uses", "").startswith("actions/download-artifact")
        )
        cleanups = [
            s for s in steps[:dl_at] if s.get("run") and "rm -rf findings" in str(s.get("run"))
        ]
        assert cleanups, "下载步之前必须有 findings 工作区清扫步"

    def test_lead_pipeline_failure_blocks(self, action_data):
        """check_results 步骤：lead-pipeline-result 非 success/skipped → fail-closed"""
        check_step = next(
            (s for s in action_data["runs"]["steps"] if s.get("id") == "check_results"),
            None,
        )
        assert check_step is not None
        run_block = check_step["run"]
        assert '!= "success"' in run_block or "!= 'success'" in run_block
        assert "::error::" in run_block
        assert "exit 1" in run_block
        assert "LEAD_RESULT" in check_step["env"], "lead 结果须经 env 进入判定"
        assert check_step["env"]["LEAD_RESULT"] == "${{ inputs.lead-pipeline-result }}"

    def test_docs_only_still_publishes_success_check(self, action_data):
        """docs-only → should_publish=false（跳过发布但 job success，VAL-DRSKIP-005）"""
        check_step = next(
            (s for s in action_data["runs"]["steps"] if s.get("id") == "check_results"),
            None,
        )
        assert 'echo "should_publish=false" >> "$GITHUB_OUTPUT"' in check_step["run"]


class TestBaselineStepOutputWiring:
    """基线 step 输出接线结构锁（round-4 P1）。

    Publish step 经 env 读 steps.resolve_base_ref.outputs.BASELINE_REF，而
    GitHub step outputs 只能经 id 寻址——生产 step 缺 id 时该表达式恒为
    空串，CI 每次都传 --baseline-ref ''，基线抑制整体静默失效（fail-closed
    方向无害但功能死）。锁消费方与 id 生产方成对存在，防再犯。
    """

    PRODUCER_ID = "resolve_base_ref"

    def test_publish_step_consumes_baseline_step_output(self, action_data):
        publish_step = next(
            (s for s in action_data["runs"]["steps"] if s.get("name") == "Publish findings"),
            None,
        )
        assert publish_step is not None
        env_ref = publish_step["env"].get("BASELINE_REF", "")
        assert f"steps.{self.PRODUCER_ID}.outputs.BASELINE_REF" in env_ref

    def test_baseline_producer_step_declares_id(self, action_data):
        producers = [s for s in action_data["runs"]["steps"] if s.get("id") == self.PRODUCER_ID]
        assert len(producers) == 1, (
            f"必须有且仅有一个 id: {self.PRODUCER_ID} 的 step——step outputs "
            "只能经 id 寻址，生产 step 缺 id 则消费表达式恒空串"
        )

    def test_every_step_output_reference_has_producer_id(self, action_data):
        """通用结构锁：action 内所有 steps.<id>.outputs.* 引用必须有同文件的
        id: <id> 生产方（round-4 P1 同类问题防再犯）。"""
        raw = ACTION_YML.read_text()
        declared_ids = {s.get("id") for s in action_data["runs"]["steps"] if s.get("id")}
        referenced = set(re.findall(r"steps\.([A-Za-z0-9_-]+)\.outputs\.", raw))
        missing = referenced - declared_ids
        assert not missing, (
            f"steps.*.outputs 引用缺少 id 生产方: {sorted(missing)}——"
            "缺 id 的输出引用恒为空串，静默失效"
        )

    def test_baseline_prefers_server_side_lead_base_sha(self, action_data):
        """基线信任边界：BASELINE_REF 解析优先 caller 透传的 lead base_sha
        （服务端解析），回落 PR 事件 base sha；两者皆缺 → 空串=不抑制
        （fail-closed，绝不回落工作区 checkout）。"""
        producer = next(
            (s for s in action_data["runs"]["steps"] if s.get("id") == self.PRODUCER_ID),
            None,
        )
        assert producer is not None
        env = producer["env"]
        assert env.get("BASE_SHA_INPUT") == "${{ inputs.base-sha }}"
        assert env.get("EVENT_BASE_SHA") == "${{ github.event.pull_request.base.sha }}"
        run_block = producer["run"]
        assert run_block.index("BASE_SHA_INPUT") < run_block.index("EVENT_BASE_SHA"), (
            "base-sha input 须优先于事件 base sha 判定"
        )

    def test_caller_base_sha_validated_before_trusted(self, action_data):
        """override-record R#6（round-11 final blocking）：caller 透传的
        base-sha 不再被无条件信任——40-hex 格式校验 + 事件 base sha 交叉核验
        （不一致 = 信任事件面、透传值弃用 + 警告）。同仓 PR 分支可改 workflow
        `with:` 映射，未校验值（如 head SHA）会把全部当前 findings 标成
        baseline 抑制、静默击穿审查门。"""
        producer = next(
            (s for s in action_data["runs"]["steps"] if s.get("id") == self.PRODUCER_ID),
            None,
        )
        assert producer is not None
        run_block = producer["run"]
        assert "grep -Eq '^[0-9a-f]{40}$'" in run_block, "缺 40-hex SHA 格式校验"
        assert "not a 40-hex SHA" in run_block, "格式校验失败必须弃用透传值"
        assert '!= "$EVENT_BASE_SHA"' in run_block, "缺事件 base sha 交叉核验"
        assert "trusting server-resolved event SHA" in run_block, (
            "交叉核验不一致必须信任服务端事件面"
        )


class TestFindingsGlobLayout:
    """发布 glob 必须同时匹配 download-artifact 的两种落盘布局（单/多工件）。

    actions/download-artifact 的落盘规则（src/download-artifact.ts）：

        path: isSingleArtifactDownload || mergeMultiple || artifacts.length === 1
                ? resolvedPath                            # 扁平
                : path.join(resolvedPath, artifact.name)   # 按 artifact 名嵌套

    即单 artifact 落扁平布局 findings/findings-lead-0.json，多 artifact
    （lead + lead-validator）才落嵌套布局
    findings/<artifact-name>/findings-lead-*.json。非递归 glob 只匹配嵌套
    布局，单工件 PR 发布静默为空（实证：PR #158 run 36284997045 aggregation
    job 打印 "No findings to publish"，而 artifact 内确有 findings 文件；
    近四个 PR 148/150/152/153 均无 summary 评论，属既有问题）。

    移植自 PR #159（chore/droid-review-closeout）TestFindingsGlobLayout，
    按冻结纪律移植式吸收、不 rebase 该分支；班长换装后工件名随 lead 形态。
    """

    RECURSIVE_PATTERN = "findings/**/findings-lead-*.json"
    NON_RECURSIVE_PATTERN = "findings/*/findings-lead-*.json"

    @staticmethod
    def _write_findings(path: Path, pass_id: int) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "shard_id": pass_id,
                    "findings": [{"severity": "P3", "file": "a.py", "line": 1, "message": "m"}],
                }
            ),
            encoding="utf-8",
        )

    @staticmethod
    def _load(pattern: str, cwd: Path, monkeypatch: pytest.MonkeyPatch) -> list[dict]:
        from infra_core.engine.droid_review.publish_findings import load_findings_files

        monkeypatch.chdir(cwd)
        return load_findings_files(pattern)

    def test_flat_single_artifact_layout_is_published(self, tmp_path, monkeypatch):
        """单 artifact 扁平落盘（artifacts.length === 1）必须可发布。"""
        self._write_findings(tmp_path / "findings" / "findings-lead-0.json", 0)
        findings = self._load(self.RECURSIVE_PATTERN, tmp_path, monkeypatch)
        assert len(findings) == 1
        assert findings[0]["shard_id"] == 0

    def test_nested_multi_artifact_layout_is_published(self, tmp_path, monkeypatch):
        """多 artifact 嵌套落盘（path/<artifact-name>/）必须可发布。"""
        self._write_findings(
            tmp_path / "findings" / "droid-review-debug-1-lead" / "findings-lead-0.json", 0
        )
        self._write_findings(
            tmp_path / "findings" / "droid-review-debug-1-lead-validator" / "findings-lead-1.json",
            1,
        )
        findings = self._load(self.RECURSIVE_PATTERN, tmp_path, monkeypatch)
        assert sorted(f["shard_id"] for f in findings) == [0, 1]

    def test_non_recursive_glob_regression_guard(self, tmp_path, monkeypatch):
        """回归钉子：旧 glob 匹配不到单 artifact 扁平布局（本 bug 根因）。"""
        self._write_findings(tmp_path / "findings" / "findings-lead-0.json", 0)
        assert self._load(self.NON_RECURSIVE_PATTERN, tmp_path, monkeypatch) == []

    def test_workflow_publish_step_uses_recursive_pattern(self):
        """自仓 droid-review.yml 的发布步必须用递归 glob（pattern 消费
        findings-lead-*，递归形态沿用）。"""
        data = yaml.safe_load((REPO_ROOT / ".github/workflows/droid-review.yml").read_text())
        step = next(
            (
                s
                for s in data["jobs"]["droid-review"]["steps"]
                if s.get("name") == "Publish findings"
            ),
            None,
        )
        assert step is not None, "缺少 Publish findings 步骤"
        assert '--pattern "findings/**/findings-lead-*.json"' in step["run"]
        assert "findings-shard-" not in step["run"]

    def test_action_publish_step_uses_recursive_pattern(self, action_data):
        """composite action（消费仓载体）的发布步必须用递归 glob。"""
        step = next(
            (s for s in action_data["runs"]["steps"] if s.get("name") == "Publish findings"),
            None,
        )
        assert step is not None, "缺少 Publish findings 步骤"
        assert f'--pattern "{self.RECURSIVE_PATTERN}"' in step["run"]
        assert "findings-shard-" not in step["run"], "shard 工件名回流"
