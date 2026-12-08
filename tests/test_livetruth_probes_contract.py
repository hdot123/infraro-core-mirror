"""live-truth 探针脚本契约测试（scripts/livetruth_probes.py）。

回归锁：v2-F5 引入的探针脚本承担「文档数字断言唯一真源」的入口职责，
本文件锁定其结构契约，防止后续演进悄悄破坏：

1. 模块可加载（无网络/gh 凭证依赖即 import 成功——T1 探针本身是纯静态
   读取，凭证依赖只允许出现在 T2/T3 执行路径上）；
2. 三态模型常量齐全（PASS / FAIL / PENDING-EXTERNAL）；
3. 三层探针注册表存在且 id/层前缀一致（T1-* 只在 T1_PROBES，以此类推）；
4. 矩阵映射完整：17 行承重断言每行至少被一个探针锚定（#14 明确为
   「不设门」锚文档形态，仍需 T1-14 在板）；
5. 腐速三档常量在板（SLOW/MEDIUM/FAST）；
6. run_suite 退出码契约：零 FAIL → 0，有 FAIL → 1（PENDING-EXTERNAL
   不计入失败）；
7. 探针异常收敛契约：_run_spec 捕获任意异常转 FAIL，不中断套件；
8. CLI 契约：--t1/--t2/--t3/--list 互斥必选（argparse mutually exclusive
   group required=True）。

属性标记：schema（与 workflow/清单契约测试同档，随 -m schema 分组跑）。
"""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.schema

REPO_ROOT = Path(__file__).resolve().parent.parent
PROBE_SCRIPT = REPO_ROOT / "scripts" / "livetruth_probes.py"

MATRIX_ROWS = {f"#{i}" for i in range(1, 18)}  # 矩阵 17 行


def _load_probe_module() -> ModuleType:
    """以独立模块名加载探针脚本。

    必须先注册进 sys.modules：脚本用了 `from __future__ import annotations` +
    `@dataclass(frozen=True)`，dataclass 解析字符串注解（KW_ONLY 检测）时按
    `cls.__module__` 反查 sys.modules，未注册会 AttributeError。
    """
    spec = importlib.util.spec_from_file_location("livetruth_probes_under_test", PROBE_SCRIPT)
    assert spec is not None and spec.loader is not None, f"无法加载探针脚本：{PROBE_SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


@pytest.fixture(scope="module")
def probes() -> ModuleType:
    return _load_probe_module()


class TestProbeModuleContract:
    def test_module_loads_without_network(self, probes: ModuleType) -> None:
        """探针模块在无 gh/网络环境下可加载（T1 纯静态、零凭证）。"""
        assert hasattr(probes, "main")

    def test_three_state_constants(self, probes: ModuleType) -> None:
        """三态判定常量在板：PASS / FAIL / PENDING-EXTERNAL。"""
        assert probes.PASS == "PASS"
        assert probes.FAIL == "FAIL"
        assert probes.PEND == "PENDING-EXTERNAL"

    def test_speed_tiers(self, probes: ModuleType) -> None:
        """腐速三档常量在板（慢/中/快 → 重跑周期分档依据）。"""
        assert {probes.SLOW, probes.MEDIUM, probes.FAST} == {"慢", "中", "快"}


class TestProbeRegistryContract:
    def test_three_layers_registered(self, probes: ModuleType) -> None:
        """三层注册表在板且非空：T1 本地 / T2 gh 只读 / T3 Mac 周检。"""
        for name in ("T1_PROBES", "T2_PROBES", "T3_PROBES"):
            registry = getattr(probes, name, None)
            assert isinstance(registry, list) and registry, f"{name} 缺失或为空"

    def test_layer_prefix_consistency(self, probes: ModuleType) -> None:
        """探针 id 前缀与所在注册表层一致（T1-* 只出现在 T1_PROBES）。"""
        for layer in ("T1", "T2", "T3"):
            registry = getattr(probes, f"{layer}_PROBES")
            for spec in registry:
                assert spec.probe_id.startswith(f"{layer}-"), (
                    f"{spec.probe_id} 注册在 {layer}_PROBES 但前缀不符"
                )
                assert spec.layer == layer

    def test_probe_ids_unique(self, probes: ModuleType) -> None:
        """全部探针 id 唯一（四层并集无重复）。"""
        all_ids = [
            spec.probe_id
            for spec in [*probes.T1_PROBES, *probes.T2_PROBES, *probes.T3_PROBES, *probes.T4_PROBES]
        ]
        assert len(all_ids) == len(set(all_ids)), "探针 id 存在重复"

    def test_matrix_17_rows_all_anchored(self, probes: ModuleType) -> None:
        """矩阵 17 行承重断言每行至少被一个探针锚定（matrix 字段 #N）。"""
        anchored: set[str] = set()
        for spec in [*probes.T1_PROBES, *probes.T2_PROBES, *probes.T3_PROBES]:
            anchored.update(
                tok.strip() for tok in spec.matrix.split("+") if tok.strip().startswith("#")
            )
        missing = MATRIX_ROWS - anchored
        assert not missing, f"矩阵行未被任何探针锚定: {sorted(missing)}"


class TestT304EngineConsumerCountLock:
    """T3-04 计数锁契约：探针口径与宿主登记终态同步（2026-11-25 清理批＋2026-11-26 重登记批）。

    口径锁（静态）＋行为锁（沙盒动态）双层：防口径漂移（退役三仓旧值 3 或
    清理批空集 0），也防探针比较逻辑被掏空（恒 PASS）。
    """

    def test_caliber_declares_one_with_dated_rationale(self, probes: ModuleType) -> None:
        """计数口径常量＝1 且带双日期注记（2026-11-25 清理叙述保留＋2026-11-26 重登记注记）。"""
        assert probes.ENGINE_CONSUMER_EXPECTED == 1
        src = PROBE_SCRIPT.read_text(encoding="utf-8")
        assert "2026-11-25" in src, "口径常量须带宿主清理日期注记（历史叙述保留）"
        assert "2026-11-26" in src, "口径常量须带重登记日期注记（防旧日期注记自相矛盾）"
        assert "memory/mencbo/infraro 三仓" not in src, "退役三仓旧口径散文须清除"
        assert "计数==3" not in src, "旧计数==3 口径残留"

    def test_registry_title_synced(self, probes: ModuleType) -> None:
        """T3-04 注册项标题与口径 1 同步（防注册表漂移）。"""
        spec = next(s for s in probes.T3_PROBES if s.probe_id == "T3-04")
        assert spec.title == "engineConsumer 计数对平（口径 1）"
        assert spec.matrix == "#17"

    def test_probe_fails_when_count_below_caliber(
        self, probes: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """沙盒配置 0 声明 vs 口径 1 → FAIL（欠登记必须红，非恒 PASS）。"""
        config = tmp_path / "repositories.yml"
        config.write_text("teams:\n  infra:\n    repos:\n      - repoKey: x\n", encoding="utf-8")
        monkeypatch.setattr(probes, "REPOSITORIES_YML", config)
        result = probes.t3_04_engine_consumer_map()
        assert result.state == probes.FAIL

    def test_probe_passes_when_count_matches_caliber(
        self, probes: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """沙盒配置 1 声明 vs 口径 1 → PASS（比较逻辑真生效）。"""
        config = tmp_path / "repositories.yml"
        config.write_text(
            "teams:\n  infra:\n    repos:\n      - repoKey: x\n        engineConsumer: true\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(probes, "REPOSITORIES_YML", config)
        result = probes.t3_04_engine_consumer_map()
        assert result.state == probes.PASS

    def test_probe_fails_when_over_declared(
        self, probes: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """沙盒配置 2 声明 vs 口径 1 → FAIL（超登记必须红，口径非下限）。"""
        config = tmp_path / "repositories.yml"
        config.write_text(
            "teams:\n"
            "  infra:\n"
            "    repos:\n"
            "      - repoKey: x\n"
            "        engineConsumer: true\n"
            "      - repoKey: y\n"
            "        engineConsumer: true\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(probes, "REPOSITORIES_YML", config)
        result = probes.t3_04_engine_consumer_map()
        assert result.state == probes.FAIL

    def test_probe_fails_when_config_missing(
        self, probes: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """配置缺失 → FAIL（选仓真源不可观测不可静默绿）。"""
        monkeypatch.setattr(probes, "REPOSITORIES_YML", tmp_path / "nonexistent.yml")
        result = probes.t3_04_engine_consumer_map()
        assert result.state == probes.FAIL

    def test_probe_counts_yaml_key_not_raw_substring(
        self, probes: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NBI-7（2026-11-26）：计数走 YAML 解析键真值，不吃字面子串。

        散文/注释里的 `engineConsumer: true` 字样（注释形态≠声明）不得计入；
        `engineConsumer: false` 显式假值也不得计入（字面子串计数会误吃
        「: true」前缀命中「: false」行外散文，解析面只认布尔真值）。
        """
        config = tmp_path / "repositories.yml"
        config.write_text(
            "teams:\n"
            "  infra:\n"
            "    repos:\n"
            "      # engineConsumer: true（散文注释，不得计入）\n"
            "      - repoKey: x\n"
            "        engineConsumer: false\n"
            "      - repoKey: y\n"
            '        note: "engineConsumer: true quoted prose"\n',
            encoding="utf-8",
        )
        monkeypatch.setattr(probes, "REPOSITORIES_YML", config)
        result = probes.t3_04_engine_consumer_map()
        # 口径 1：零真声明 → FAIL（欠登记红）；判词须点名散文/假值不计入路径。
        assert result.state == probes.FAIL

    def test_probe_fails_when_yaml_unparseable(
        self, probes: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """YAML 不可解析 → FAIL（fail-closed，不静默按 0 计）。"""
        config = tmp_path / "repositories.yml"
        config.write_text(":::: not-yaml ::::\n", encoding="utf-8")
        monkeypatch.setattr(probes, "REPOSITORIES_YML", config)
        result = probes.t3_04_engine_consumer_map()
        assert result.state == probes.FAIL

    def test_probe_ignores_unrelated_boolean_trues(
        self, probes: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NBI-7 负向补刀：其它布尔真键（非 engineConsumer）不得计入。"""
        config = tmp_path / "repositories.yml"
        config.write_text(
            "teams:\n"
            "  infra:\n"
            "    repos:\n"
            "      - repoKey: x\n"
            "        disabled_manually: true\n"
            "        some_flag: true\n"
            "      - repoKey: y\n"
            "        engineConsumer: true\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(probes, "REPOSITORIES_YML", config)
        result = probes.t3_04_engine_consumer_map()
        # 口径 1：唯一计入项 = repoKey:y 的 engineConsumer 真值（其它布尔真键
        # 不计入，散文/假值不计入）→ 恰 1 → PASS。
        assert result.state == probes.PASS
        assert "1 处" in result.detail


class TestRunSuiteSemantics:
    def test_exit_code_zero_fail_only(self, probes: ModuleType) -> None:
        """run_suite 契约：零 FAIL → 0；有 FAIL → 1（PENDING 不计失败）。"""
        spec_pass = probes.ProbeSpec(
            "X-99",
            "测试 PASS",
            "X",
            probes.SLOW,
            "-",
            lambda: probes.ProbeResult("X-99", "测试 PASS", probes.PASS, "ok"),
        )
        assert probes.run_suite("UT", [spec_pass]) == 0

        spec_fail = probes.ProbeSpec(
            "X-98",
            "测试 FAIL",
            "X",
            probes.SLOW,
            "-",
            lambda: probes.ProbeResult("X-98", "测试 FAIL", probes.FAIL, "bad"),
        )
        assert probes.run_suite("UT", [spec_fail]) == 1

        spec_pend = probes.ProbeSpec(
            "X-97",
            "测试 PENDING",
            "X",
            probes.SLOW,
            "-",
            lambda: probes.ProbeResult("X-97", "测试 PENDING", probes.PEND, "external"),
        )
        assert probes.run_suite("UT", [spec_pend]) == 0

    def test_exception_converges_to_fail(self, probes: ModuleType) -> None:
        """_run_spec 契约：探针函数抛任意异常 → 收敛为 FAIL 结果，不外抛。"""

        def boom() -> probes.ProbeResult:
            raise RuntimeError("探针内部错误")

        spec = probes.ProbeSpec("X-96", "异常收敛", "X", probes.SLOW, "-", boom)
        result = probes._run_spec(spec)
        assert result.state == probes.FAIL
        assert "RuntimeError" in result.detail


class TestCliContract:
    def test_no_args_is_usage_error(self, probes: ModuleType, capsys) -> None:
        """CLI 契约：--t1/--t2/--t3/--list 互斥必选，缺省 → SystemExit 2。"""
        with pytest.raises(SystemExit) as excinfo:
            probes.main()
        assert excinfo.value.code == 2


class TestT211AncestorClosure:
    """round-5 P1：T2-11 闭合判据必须核验 tag commit 属于当前 main 历史。

    旧实现 fetch 了 main 却未消费——tag 指向离线/未合并 commit 时假 PASS。
    修复后 PASS 路径经 compare API（base=tag…head=main）落 ancestor 判定，
    annotated tag 先 deref 到 commit 本体。
    """

    def test_pass_path_checks_ancestry_via_compare(self, probes: ModuleType) -> None:
        import inspect

        src = inspect.getsource(probes.t2_11_release_leg)
        assert "compare/" in src, "PASS 路径必须走 compare API 落 ancestor 判定"
        assert '"ahead", "identical"' in src, "ancestor 判据（ahead/identical）缺失"
        assert "git/tags/" in src, "annotated tag deref 分支缺失"

    def test_pending_only_on_404(self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
        """round-6 P1：PEND 只归 404（tag 未发）；403/401/传输层失败 = 探针
        面自身故障 → FAIL（fail-closed，不把 gh 抖动掩饰成「等发版」）。"""
        from types import SimpleNamespace

        for bad_status in (403, 401, 0):

            def fake_gh(url: str, _bad=bad_status):
                if url.endswith("/commits/main"):
                    return SimpleNamespace(ok=True, status=200, err=""), {"sha": "m" * 40}
                return SimpleNamespace(ok=False, status=_bad, err="gh api failed"), None

            monkeypatch.setattr(probes, "gh_json", fake_gh)
            result = probes.t2_11_release_leg()
            assert result.state == probes.FAIL, (
                f"gh status={bad_status} 必须 FAIL（fail-closed），不得 PEND"
            )

        def fake_gh_404(url: str):
            if url.endswith("/commits/main"):
                return SimpleNamespace(ok=True, status=200, err=""), {"sha": "m" * 40}
            return SimpleNamespace(ok=False, status=404, err="HTTP 404"), None

        monkeypatch.setattr(probes, "gh_json", fake_gh_404)
        result = probes.t2_11_release_leg()
        assert result.state == probes.PEND, "404（tag 未发）才是唯一 PEND 态"

    def _run_with_gh(
        self,
        probes: ModuleType,
        monkeypatch: pytest.MonkeyPatch,
        compare_status: str,
    ) -> "object":
        from types import SimpleNamespace

        calls: list[str] = []

        def fake_gh(url: str):
            calls.append(url)
            if url.endswith("/commits/main"):
                return SimpleNamespace(ok=True), {"sha": "m" * 40}
            if f"/git/ref/tags/{probes.RELEASE_LEG_TAG}" in url:
                return SimpleNamespace(ok=True), {"object": {"sha": "t" * 40, "type": "commit"}}
            if f"/commits/{'t' * 40}" in url:
                return SimpleNamespace(ok=True), {"parents": []}
            if f"/compare/{'t' * 40}...main" in url:
                return SimpleNamespace(ok=True), {"status": compare_status}
            raise AssertionError(f"unexpected url: {url}")

        monkeypatch.setattr(probes, "gh_json", fake_gh)
        result = probes.t2_11_release_leg()
        assert any(f"/compare/{'t' * 40}...main" in c for c in calls), (
            "PASS 判定必须实际发出 compare 请求"
        )
        return result

    def test_tag_off_main_fails_closed(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """tag commit 不在 main 历史（compare=diverged）→ FAIL（旧实现假 PASS）。"""
        result = self._run_with_gh(probes, monkeypatch, "diverged")
        assert result.state == probes.FAIL
        assert "不在当前 main 历史" in result.detail

    def test_tag_ancestor_of_main_passes(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """tag commit 是 main 祖先（compare=ahead）→ PASS。"""
        result = self._run_with_gh(probes, monkeypatch, "ahead")
        assert result.state == probes.PASS

    def test_tag_equal_to_main_passes(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """tag commit == main tip（compare=identical）→ PASS。"""
        result = self._run_with_gh(probes, monkeypatch, "identical")
        assert result.state == probes.PASS

    def test_annotated_tag_is_dereferenced(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """annotated tag（object.type=tag）必须先 deref 到 commit 再 compare。"""
        from types import SimpleNamespace

        calls: list[str] = []

        def fake_gh(url: str):
            calls.append(url)
            if url.endswith("/commits/main"):
                return SimpleNamespace(ok=True), {"sha": "m" * 40}
            if f"/git/ref/tags/{probes.RELEASE_LEG_TAG}" in url:
                return SimpleNamespace(ok=True), {"object": {"sha": "o" * 40, "type": "tag"}}
            if f"/git/tags/{'o' * 40}" in url:
                return SimpleNamespace(ok=True), {"object": {"sha": "c" * 40, "type": "commit"}}
            if f"/commits/{'c' * 40}" in url:
                return SimpleNamespace(ok=True), {"parents": []}
            if f"/compare/{'c' * 40}...main" in url:
                return SimpleNamespace(ok=True), {"status": "ahead"}
            raise AssertionError(f"unexpected url: {url}")

        monkeypatch.setattr(probes, "gh_json", fake_gh)
        result = probes.t2_11_release_leg()
        assert any(f"/git/tags/{'o' * 40}" in c for c in calls), "annotated tag 必须 deref"
        assert any(f"/compare/{'c' * 40}...main" in c for c in calls), (
            "deref 后的 commit 必须进入 compare 判定"
        )
        assert result.state == probes.PASS


class TestT209PendingOverdueFails:
    """刀9-② T4：t2_09 pending-overdue → FAIL 行为锁（M3 补正 1 F10）。

    实现现网达标（:905-975 域），只落锁防 S2 扩层回归：release published_at
    超 30min 而 mirror 无 tag → FAIL（不藏进 PENDING-EXTERNAL）；PEND 仅归
    404 态语义与既有 T2-11 测试同构。
    """

    def test_overdue_release_fails_not_pends(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """release 已发布超 30min 而 mirror 无 tag → FAIL（第三态不藏缺陷）。"""
        from datetime import datetime, timedelta, timezone
        from types import SimpleNamespace

        published = (datetime.now(timezone.utc) - timedelta(minutes=120)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )

        def fake_gh(url: str):
            if url.startswith(f"repos/{probes.MIRROR_REPO}/tags"):
                return SimpleNamespace(ok=True), []  # mirror 无任何 tag
            if url.endswith(f"/releases/tags/{probes.RELEASE_LEG_TAG}"):
                return SimpleNamespace(ok=True), {"published_at": published}
            raise AssertionError(f"unexpected url: {url}")

        monkeypatch.setattr(probes, "gh_json", fake_gh)
        result = probes.t2_09_mirror_tag_worker_ci_key()
        assert result.state == probes.FAIL, (
            f"发布超 30min 而 mirror 缺 tag 必须 FAIL，实际 {result.state}（{result.detail}）"
        )
        assert "mirror 同步断链" in result.detail

    def test_fresh_release_stays_pending(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """发布未超 30min → 维持 PENDING-EXTERNAL（等镜像同步窗口）。"""
        from datetime import datetime, timedelta, timezone
        from types import SimpleNamespace

        published = (datetime.now(timezone.utc) - timedelta(minutes=5)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )

        def fake_gh(url: str):
            if url.startswith(f"repos/{probes.MIRROR_REPO}/tags"):
                return SimpleNamespace(ok=True), []
            if url.endswith(f"/releases/tags/{probes.RELEASE_LEG_TAG}"):
                return SimpleNamespace(ok=True), {"published_at": published}
            raise AssertionError(f"unexpected url: {url}")

        monkeypatch.setattr(probes, "gh_json", fake_gh)
        result = probes.t2_09_mirror_tag_worker_ci_key()
        assert result.state == probes.PEND


def _workflow_code_lines() -> list[str]:
    """budget-guard workflow 剥整行注释后的非注释行（防注释刷绿）。"""
    raw = (REPO_ROOT / ".github" / "workflows" / "actions-budget-guard.yml").read_text(
        encoding="utf-8"
    )
    return [ln for ln in raw.splitlines() if not ln.strip().startswith("#")]


def _assert_threshold_quota_alignment(lines: list[str]) -> None:
    """S1 验收断言（可复用于变异负例副本）。"""
    code = "\n".join(lines)
    assert "3000" in code, "非注释行必须命中 3000（MONTH_BUDGET_MIN）"
    assert "2400" in code, "非注释行必须命中 2400（MONTH_EARLY_WARN_MIN）"
    assert "MONTH_BUDGET_MIN" in code, "月额度常量名在场"
    assert "MONTH_EARLY_WARN_MIN" in code, "月早警常量名在场"


class TestThresholdQuotaAlignment:
    """刀9-② T5：S1 阈值×hosted 额度对齐验收锁。"""

    def test_threshold_quota_constants_in_code(self) -> None:
        """剥注释后 3000/2400＋常量名在场（周档 2000/20000 与月档双列口径）。"""
        _assert_threshold_quota_alignment(_workflow_code_lines())

    def test_mutation_negative_no_3000_copy_fails(self) -> None:
        """变异负例：无 3000 常量副本对本断言函数必红（自验留痕）。"""
        degraded = [ln for ln in _workflow_code_lines() if "3000" not in ln]
        with pytest.raises(AssertionError):
            _assert_threshold_quota_alignment(degraded)


class TestT4LayerContract:
    """刀9-② T6：S2 t4 月度聚合探针层（矩阵外补层）契约。"""

    def test_t4_registry_registered(self, probes: ModuleType) -> None:
        """① T4_PROBES 在板非空＋全 spec layer==T4/前缀 T4-/speed==SLOW/matrix=='-'。"""
        registry = getattr(probes, "T4_PROBES", None)
        assert isinstance(registry, list) and registry, "T4_PROBES 缺失或为空"
        for spec in registry:
            assert spec.layer == "T4", f"{spec.probe_id} layer 必须为 T4"
            assert spec.probe_id.startswith("T4-"), f"{spec.probe_id} 前缀必须 T4-"
            assert spec.speed == probes.SLOW, f"{spec.probe_id} 必须为 SLOW 档"
            assert spec.matrix == "-", f"{spec.probe_id} 必须矩阵外（matrix='-'）"
        ids = [spec.probe_id for spec in registry]
        assert "T4-01" in ids and "T4-02" in ids, "月聚合＋缺类点名两探针都必须在板"

    def test_t4_repos_constant_25_matching_workflow(self, probes: ModuleType) -> None:
        """修3 常量锁：T4_REPOS 25 仓在板，与 budget-guard workflow REPOS
        清单同源（方案 S2 采样面=25 治理仓，非引擎单仓）。"""
        import re

        repos = getattr(probes, "T4_REPOS", None)
        assert isinstance(repos, (list, tuple)) and len(repos) == 25, (
            f"T4_REPOS 必须 25 仓清单在板，实际 {type(repos)}"
        )
        import yaml

        workflow = (REPO_ROOT / ".github" / "workflows" / "actions-budget-guard.yml").read_text(
            encoding="utf-8"
        )
        doc = yaml.safe_load(workflow)
        script = [s for s in doc["jobs"]["budget-report"]["steps"] if s.get("run")][-1]["run"]
        m = re.search(r'REPOS="(.*?)"', script, re.S)
        assert m, "workflow REPOS 清单形态锚点缺失"
        workflow_repos = m.group(1).replace("\\\n", " ").split()
        assert set(workflow_repos) == set(repos), (
            "T4_REPOS 必须与 budget-guard REPOS 清单同源（采样面保真）"
        )

    def test_t4_aggregate_classifies_and_buckets(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """⑥ 聚合离线单测防空桩（修3 多仓形态）：fake gh 按 repo 路径供样 →
        ≥2 仓被取样、跨仓计数聚合正确、单仓页帽（不足页即停）仍生效。

        供样：infraro-core 第 1 页满页（100 条含 success 填充）驱动翻页、
        第 2 页不足页（3 条）即停；webhook 单页 2 条（failure/cancelled）；
        其余仓单页 success 填充（不贡献 failure/cancelled 计数）。
        """
        from types import SimpleNamespace

        page1 = {
            "workflow_runs": [
                {"name": "infra-watch", "conclusion": "failure"},
                {"name": "CI / auto-merge", "conclusion": "cancelled"},
                {"name": "release-please/components", "conclusion": "failure"},
            ]
            + [{"name": "CI", "conclusion": "success"}] * 97
        }
        page2 = {
            "workflow_runs": [
                {"name": "budget", "conclusion": "failure"},
                {"name": "mystery-legacy-flow", "conclusion": "failure"},
                {"name": "infra-watch", "conclusion": "success"},
            ]
        }
        page_webhook = {
            "workflow_runs": [
                {"name": "infra-watch", "conclusion": "failure"},
                {"name": "release-please/main", "conclusion": "cancelled"},
            ]
        }
        page_quiet = {"workflow_runs": [{"name": "CI", "conclusion": "success"}]}
        samples = {
            "infraro-core": [page1, page2],
            "webhook": [page_webhook],
        }
        calls: list[str] = []
        pages_seen: dict[str, int] = {}

        def fake_gh(url: str):
            assert "actions/runs" in url and "created=" in url and "page=" in url, (
                f"取样必须带 created 月起点与页码参数: {url}"
            )
            calls.append(url)
            repo = url.split("/actions/runs")[0].rsplit("/", 1)[-1]
            page = pages_seen.get(repo, 0)
            pages_seen[repo] = page + 1
            pages = samples.get(repo, [page_quiet])
            return SimpleNamespace(ok=True), pages[min(page, len(pages) - 1)]

        monkeypatch.setattr(probes, "gh_json", fake_gh)
        agg = probes.t4_fetch_month_aggregate()
        repos_called = {u.split("/actions/runs")[0].rsplit("/", 1)[-1] for u in calls}
        assert len(repos_called) >= 2, (
            f"修3 多仓取样：至少 ≥2 仓被取样，实际 {sorted(repos_called)}"
        )
        assert "infraro-core" in repos_called and "webhook" in repos_called, (
            "多仓取样必须覆盖供样仓（infraro-core＋webhook）"
        )
        assert pages_seen["infraro-core"] == 2, (
            f"单仓页帽：不足页（第 2 页 3 条）必须即停，实际 {pages_seen['infraro-core']} 页"
        )
        assert agg["total"] == 7, (
            f"跨仓计数聚合：failure/cancelled 必须 7（引擎仓 5＋webhook 2，success 不计），实际 {agg}"
        )
        assert agg["classes"]["infra_watch"] == 2, "infra-watch 两仓各 1 failure 例（跨仓累计）"
        assert agg["classes"]["auto_merge"] == 1, "auto-merge 一例（子串命中）"
        assert agg["classes"]["release_family"] == 2, "release 族两仓各 1 例（跨仓累计）"
        assert agg["classes"]["budget_guard"] == 1
        assert agg["classes"]["unclassified"] == 1, "mystery-legacy-flow 必须归 unclassified"

    def test_t4_aggregate_gh_failure_fails(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """⑥ gh 传输失败 → 探针 FAIL（三态纪律，不静默跳过）。"""
        from types import SimpleNamespace

        monkeypatch.setattr(
            probes,
            "gh_json",
            lambda url: (SimpleNamespace(ok=False, status=0, err="transport down"), None),
        )
        agg = probes.t4_fetch_month_aggregate()
        assert agg is None, "gh 失败取样必须返回 None（FAIL 路径）"

    def test_t4_01_pass_on_gh_success(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T4-01：gh 成功即 PASS 观测快照（计数分布入明细）。"""
        from types import SimpleNamespace

        monkeypatch.setattr(
            probes,
            "gh_json",
            lambda url: (
                SimpleNamespace(ok=True),
                {"workflow_runs": [{"name": "infra-watch", "conclusion": "failure"}]},
            ),
        )
        result = probes.t4_01_month_failure_aggregate()
        assert result.state == probes.PASS
        assert "T4-01" == result.probe_id
        assert "1" in result.detail

    def test_t4_02_unclassified_disclosure(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T4-02：unclassified 缺类点名（同源派生视角）。"""
        from types import SimpleNamespace

        monkeypatch.setattr(
            probes,
            "gh_json",
            lambda url: (
                SimpleNamespace(ok=True),
                {"workflow_runs": [{"name": "mystery-flow", "conclusion": "cancelled"}]},
            ),
        )
        result = probes.t4_02_unclassified_disclosure()
        assert result.probe_id == "T4-02"
        assert "mystery-flow" in result.detail, "缺类必须点名 workflow 名"

    def test_t4_cli_flag_in_mutually_exclusive_group(
        self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        """③ 互斥组含 --t4：--t4 --t1 双旗 → SystemExit 2；单 --t4 → run_suite
        跑通 rc=0（monkeypatch T4_PROBES 为全 PASS 探针）。"""
        monkeypatch.setattr("sys.argv", ["livetruth_probes.py", "--t4", "--t1"])
        with pytest.raises(SystemExit) as excinfo:
            probes.main()
        assert excinfo.value.code == 2

        monkeypatch.setattr(
            probes,
            "T4_PROBES",
            [
                probes.ProbeSpec(
                    "T4-01",
                    "测试",
                    "T4",
                    probes.SLOW,
                    "-",
                    lambda: probes.ProbeResult("T4-01", "测试", probes.PASS, "ok"),
                )
            ],
        )
        monkeypatch.setattr("sys.argv", ["livetruth_probes.py", "--t4"])
        rc = probes.main()
        assert rc == 0
        out = capsys.readouterr().out
        assert "T4" in out

    def test_t4_help_ok(self, probes: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        """④ --t4 --help rc=0 且 help 文本含 --t4。"""
        monkeypatch.setattr("sys.argv", ["livetruth_probes.py", "--t4", "--help"])
        with pytest.raises(SystemExit) as excinfo:
            probes.main()
        assert excinfo.value.code == 0
        assert "--t4" in capsys.readouterr().out

    def test_print_listing_includes_t4(self, probes: ModuleType, capsys) -> None:
        """⑤ print_listing 输出含 T4 探针 id（并集四层）。"""
        probes.print_listing()
        out = capsys.readouterr().out
        for spec in probes.T4_PROBES:
            assert spec.probe_id in out, f"清单必须含 {spec.probe_id}"
        assert "T4" in out

    def test_t4_max_pages_constant(self, probes: ModuleType) -> None:
        """页帽常量在板（T4_MAX_PAGES=5，不足页即停）。"""
        assert getattr(probes, "T4_MAX_PAGES", None) == 5
        assert isinstance(probes.T4_WORKFLOW_CLASS_MAP, dict) and probes.T4_WORKFLOW_CLASS_MAP
