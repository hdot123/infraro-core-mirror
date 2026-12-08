r"""Cross-module disclosure ledger（刀1 1b M-PUB T-P1 主交付）.

契约面（本文件，全部新键 · 不改既有 stats 形状）：
- 载体 scripts/droid_review/cross_module_findings.json（与基线同目录同构），
  六键 schema：fingerprint / owning_module / evidence_anchor / cleanup_knife /
  status / first_seen；词表外键或缺键 fail-closed（与基线条目族同源出口）
- status 词表 open/cleared/waived：open=无条件进披露列表（零逐 finding 匹配）；
  cleared/waived=不披露不抑制；词表外值 fail-closed（红跑，不静默放宽）
- first_seen 必须 ISO 日期且不得晚于今天（未来日期=伪时序，fail-closed）
- 条数上限 LEDGER_MAX_ENTRIES 独立登记，绝不计入 BASELINE_MAX_ENTRIES
- open 条目整体进 stats 披露分账 ledger_disclosed{count,refs}（refs=各条
  fingerprint）；零逐 finding 匹配、零抑制——披露不扣押：台账永不进 blocking
  计数，唯一例外=命中段谓词确认 + 条目 owning_module == finding 所在文件的
  归属模块（本 PR 模块经 modules.toml 最长前缀归属的操作化）→ 仍 blocking
- 信任边界不弱化（基线同款）：ref 通道请求且 ref 为空串 → 零披露零抑制；
  ref 取不到 → 空表（绝不回落工作区）；ref 非空时条目只从服务端 ref 加载
- CLI 零新参数（P7）：台账加载走发布器内置常量路径，ref 通道复用既有
  --baseline-ref 三态透传；ref 缺省 = 常量路径磁盘读（本地/测试）
- 既有 fake_run 夹具（test_publish_findings_baseline.py:1116-1135/:1185-1200
  形状）下台账读取失败按空表处理——披露面降级为空，基线抑制面照常
- 零 findings early-return（--pattern 零命中）stats 形状不变（分账键零出现）
- 命中段谓词（键位规格=PR #665 §findings 匹配键位，error_class 归并）：
  contract_validation 显式信号首位；哨兵/退出码/进程形态/词指纹按规格序；
  全未命中 → unclassified
"""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine"
sys.path.insert(0, str(ENGINE_DIR))

from droid_review.publish_findings import (  # noqa: E402
    LEDGER_MAX_ENTRIES,
    classify_finding_key,
    load_cross_module_ledger,
    resolve_owning_module,
)

pytestmark = pytest.mark.business_policy


def _make_ledger_entry(**overrides):
    entry = {
        "fingerprint": "a" * 64,
        "owning_module": "M-PUB",
        "evidence_anchor": "run:41633953966#531-str-review-summary",
        "cleanup_knife": "刀5",
        "status": "open",
        "first_seen": "2026-11-12",
    }
    entry.update(overrides)
    return entry


def _write_ledger(tmp_path: Path, entries: list[dict]) -> Path:
    """落默认常量路径布局（main() 零新参数口径：cwd 相对常量路径）。"""
    ledger_dir = tmp_path / "scripts" / "droid_review"
    ledger_dir.mkdir(parents=True, exist_ok=True)
    path = ledger_dir / "cross_module_findings.json"
    path.write_text(
        json.dumps({"version": 1, "entries": entries}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def _finding_contract_violation(file: str = "run_lead.sh", line: int = 474) -> dict:
    """键位规格（1a PR #665 §findings 匹配键位）：contract_validation = 显式
    CONTRACT_VIOLATION 信号；findings 载荷经 error_class 字段归并后进入谓词。"""
    return {
        "severity": "P1",
        "file": file,
        "line": line,
        "message": "reviewSummary str not accepted",
        "contract_violation": "1",
        "shard_id": 0,
    }


def _finding_plain(file: str = "a.py", line: int = 10) -> dict:
    return {"severity": "P2", "file": file, "line": line, "message": "minor", "shard_id": 0}


# ── ① 六键 schema 与词表 ────────────────────────────────────────────


class TestLedgerSchema:
    def test_valid_six_key_ledger_loads(self, tmp_path):
        path = _write_ledger(tmp_path, [_make_ledger_entry()])
        entries = load_cross_module_ledger(path)
        assert len(entries) == 1
        assert entries[0]["fingerprint"] == "a" * 64

    def test_missing_key_fail_closed(self, tmp_path):
        entry = _make_ledger_entry()
        del entry["cleanup_knife"]
        path = _write_ledger(tmp_path, [entry])
        with pytest.raises(SystemExit) as exc:
            load_cross_module_ledger(path)
        assert exc.value.code == 1

    def test_unknown_key_fail_closed(self, tmp_path):
        path = _write_ledger(tmp_path, [_make_ledger_entry(bogus="x")])
        with pytest.raises(SystemExit) as exc:
            load_cross_module_ledger(path)
        assert exc.value.code == 1

    def test_status_outside_vocabulary_fail_closed(self, tmp_path):
        path = _write_ledger(tmp_path, [_make_ledger_entry(status="resolved")])
        with pytest.raises(SystemExit) as exc:
            load_cross_module_ledger(path)
        assert exc.value.code == 1

    def test_status_vocabulary_accepted(self, tmp_path):
        path = _write_ledger(
            tmp_path,
            [
                _make_ledger_entry(status="open"),
                _make_ledger_entry(status="cleared", fingerprint="b" * 64),
                _make_ledger_entry(status="waived", fingerprint="c" * 64),
            ],
        )
        entries = load_cross_module_ledger(path)
        assert {e["status"] for e in entries} == {"open", "cleared", "waived"}

    def test_first_seen_must_be_iso_date(self, tmp_path):
        path = _write_ledger(tmp_path, [_make_ledger_entry(first_seen="not-a-date")])
        with pytest.raises(SystemExit) as exc:
            load_cross_module_ledger(path)
        assert exc.value.code == 1

    def test_first_seen_future_date_fail_closed(self, tmp_path):
        path = _write_ledger(tmp_path, [_make_ledger_entry(first_seen="2099-01-01")])
        with pytest.raises(SystemExit) as exc:
            load_cross_module_ledger(path)
        assert exc.value.code == 1

    def test_missing_ledger_file_is_empty_table(self, tmp_path):
        assert load_cross_module_ledger(tmp_path / "absent.json") == []

    def test_empty_entries_table_loads(self, tmp_path):
        path = _write_ledger(tmp_path, [])
        assert load_cross_module_ledger(path) == []

    def test_entry_cap_independent_from_baseline_cap(self, tmp_path):
        import droid_review.publish_findings as pf

        # 条数上限独立登记：台账 cap ≠ 基线 cap（台账 20 / 基线 10）
        assert LEDGER_MAX_ENTRIES == 20
        assert pf.BASELINE_MAX_ENTRIES == 10
        assert LEDGER_MAX_ENTRIES != pf.BASELINE_MAX_ENTRIES
        # 恰好 cap 条全过；超 cap fail-closed
        entries = [_make_ledger_entry(fingerprint=f"{i:064x}") for i in range(LEDGER_MAX_ENTRIES)]
        path = _write_ledger(tmp_path, entries)
        assert len(load_cross_module_ledger(path)) == LEDGER_MAX_ENTRIES
        over = _write_ledger(tmp_path, entries + [_make_ledger_entry(fingerprint="f" * 64)])
        with pytest.raises(SystemExit) as exc:
            load_cross_module_ledger(over)
        assert exc.value.code == 1

    def test_malformed_json_fail_closed(self, tmp_path):
        path = _write_ledger(tmp_path, [])
        path.write_text("{not json", encoding="utf-8")
        with pytest.raises(SystemExit) as exc:
            load_cross_module_ledger(path)
        assert exc.value.code == 1

    def test_shipped_ledger_carries_valid_schema(self):
        """真实载体（仓内台账）六键 schema+词表可直接加载（G4① 在位实证）。"""
        shipped = REPO_ROOT / "scripts" / "droid_review" / "cross_module_findings.json"
        assert shipped.exists(), "台账载体必须在位"
        entries = load_cross_module_ledger(shipped)
        assert isinstance(entries, list)


# ── ② 信任边界（基线同款，不弱化回归） ──────────────────────────────


class TestLedgerTrustBoundary:
    def test_empty_ref_yields_no_disclosure(self, tmp_path):
        """ref 通道被请求但 BASE 未解析（空串）→ 零披露零抑制（fail-closed）。"""
        path = _write_ledger(tmp_path, [_make_ledger_entry()])
        assert load_cross_module_ledger(path, repository="o/r", ref="") == []

    def test_ref_fetch_failure_yields_empty_table_no_workspace_fallback(self, tmp_path):
        """ref 取不到（网络/权限/不存在/夹具空 stdout）→ 空表；绝不回落工作区。

        MagicMock(stdout=b"") 即 test_publish_findings_baseline.py:1116-1135
        fake_run 夹具形状：json 解析失败走 _fetch_ref_file_lines 捕获面 → 空表。"""
        path = _write_ledger(tmp_path, [_make_ledger_entry()])
        with patch("subprocess.run", return_value=MagicMock(stdout=b"")):
            entries = load_cross_module_ledger(path, repository="o/r", ref="d" * 40)
        assert entries == []
        assert path.exists()

    def test_nonempty_ref_loads_entries_from_server_side_ref(self, tmp_path):
        """ref 非空 → 条目只从 gh api contents?ref= 服务端加载。"""
        import base64

        path = _write_ledger(tmp_path, [_make_ledger_entry()])
        captured: dict = {}

        def fake_run(cmd, **kwargs):
            captured["cmd"] = cmd
            payload = {
                "content": base64.b64encode(
                    json.dumps({"version": 1, "entries": [_make_ledger_entry()]}).encode()
                ).decode()
            }
            return MagicMock(stdout=json.dumps(payload).encode())

        with patch("subprocess.run", side_effect=fake_run):
            entries = load_cross_module_ledger(path, repository="o/r", ref="e" * 40)
        assert len(entries) == 1
        joined = " ".join(captured["cmd"])
        assert "repos/o/r/contents/" in joined
        assert "?ref=" in joined

    def test_ref_channel_never_reads_workspace_path(self, tmp_path):
        """ref 非空但服务端无台账文件 → 空表；工作区（含伪造条目）不入账。"""
        forged = _write_ledger(tmp_path, [_make_ledger_entry(status="cleared")])

        def not_found_run(cmd, **kwargs):
            raise RuntimeError("gh: Not Found")

        with patch("subprocess.run", side_effect=not_found_run):
            entries = load_cross_module_ledger(forged, repository="o/r", ref="9" * 40)
        assert entries == []


# ── ③ 披露分账（披露不扣押；main() 接线，CLI 零新参数） ─────────────


class TestLedgerDisclosure:
    def _run_main(self, monkeypatch, tmp_path, findings, ledger_entries, *, modules_toml=None):
        """跑 main() 并归一化退出码（exit 0 时 main() 正常 return，不抛 SystemExit）。"""
        _write_ledger(tmp_path, ledger_entries)
        findings_path = tmp_path / "findings-lead-0.json"
        findings_path.write_text(
            json.dumps({"shard_id": 0, "findings": findings}), encoding="utf-8"
        )
        if modules_toml is not None:
            toml_dir = tmp_path / "docs" / "specs"
            toml_dir.mkdir(parents=True, exist_ok=True)
            (toml_dir / "modules.toml").write_text(modules_toml, encoding="utf-8")
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            "sys.argv",
            [
                "publish_findings.py",
                "--pattern",
                "findings-lead-0.json",
                "--pr-number",
                "1",
                "--repository",
                "o/r",
            ],
        )
        monkeypatch.setattr(
            "droid_review.publish_findings.scan_round_markers", lambda pr, repo: ([], 0)
        )
        monkeypatch.setattr("droid_review.publish_findings.resolve_stale_bot_threads", MagicMock())
        from droid_review.publish_findings import main

        with patch("subprocess.run", return_value=MagicMock(stdout=b"")):
            try:
                main()
            except SystemExit as exc:
                return exc.code
        return 0

    @staticmethod
    def _stats(capsys):
        stdout = capsys.readouterr().out
        json_blob = stdout[stdout.index("{") : stdout.rindex("}") + 1]
        return json.loads(json_blob)

    def test_open_hit_disclosed_not_blocking_exit_zero(self, monkeypatch, tmp_path, capsys):
        """披露不扣押：open 条目在账 → 无条件披露；跨模块命中不进 blocking，
        exit 0、outcome publish_success、基线分账面零变化。谓词命中面用 P2
        载荷承载（隔离 ledger 效应——P1 载荷自身即 blocking）。"""
        entry = _make_ledger_entry(owning_module="M-PUB")
        finding = dict(_finding_contract_violation(file="run_lead.sh", line=5))
        finding["severity"] = "P2"
        rc = self._run_main(
            monkeypatch,
            tmp_path,
            [finding],
            [entry],
            modules_toml="\n".join(
                [
                    "schema_version = 1",
                    "[meta]",
                    'path_match = "longest-prefix"',
                    "[[module]]",
                    'id = "M-DAR"',
                    'paths = ["run_lead.sh"]',
                ]
            ),
        )
        assert rc == 0
        stats = self._stats(capsys)
        assert stats["ledger_disclosed"]["count"] == 1
        assert entry["fingerprint"] in stats["ledger_disclosed"]["refs"]
        assert stats["blocking_findings"]["count"] == 0
        assert stats["outcome"] == "publish_success"
        assert stats["adjudicated_suppressed"]["count"] == 0
        assert stats["adjudicated_suppressed"]["unconfirmed"]["count"] == 0

    def test_disclosure_unconditional_zero_per_finding_matching(
        self, monkeypatch, tmp_path, capsys
    ):
        """零逐 finding 匹配：披露列表不依赖命中——open 条目只要在账即披露，
        未命中载荷也零扣押（exit 0）。"""
        entry = _make_ledger_entry()
        rc = self._run_main(monkeypatch, tmp_path, [_finding_plain()], [entry])
        assert rc == 0
        stats = self._stats(capsys)
        assert stats["ledger_disclosed"]["count"] == 1
        assert entry["fingerprint"] in stats["ledger_disclosed"]["refs"]
        assert stats["blocking_findings"]["count"] == 0

    def test_cleared_waived_never_disclose(self, monkeypatch, tmp_path, capsys):
        entry_cleared = _make_ledger_entry(status="cleared", fingerprint="b" * 64)
        entry_waived = _make_ledger_entry(status="waived", fingerprint="c" * 64)
        rc = self._run_main(
            monkeypatch,
            tmp_path,
            [_finding_plain()],
            [entry_cleared, entry_waived],
        )
        assert rc == 0
        stats = self._stats(capsys)
        assert stats["ledger_disclosed"]["count"] == 0
        assert stats["ledger_disclosed"]["refs"] == []

    def test_ledger_read_failure_discloses_empty_table(self, monkeypatch, tmp_path, capsys):
        """ref 空串（CI，BASE 未解析）→ 零披露零抑制，主流程照常（空表降级）。"""
        _write_ledger(tmp_path, [_make_ledger_entry()])
        (tmp_path / "findings-lead-0.json").write_text(
            json.dumps({"shard_id": 0, "findings": [_finding_plain()]}), encoding="utf-8"
        )
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            "sys.argv",
            [
                "publish_findings.py",
                "--pattern",
                "findings-lead-0.json",
                "--pr-number",
                "1",
                "--repository",
                "o/r",
                "--baseline-ref",
                "",
            ],
        )
        monkeypatch.setattr(
            "droid_review.publish_findings.scan_round_markers", lambda pr, repo: ([], 0)
        )
        monkeypatch.setattr("droid_review.publish_findings.resolve_stale_bot_threads", MagicMock())
        from droid_review.publish_findings import main

        with patch("subprocess.run", return_value=MagicMock(stdout=b"")):
            main()
        stats = self._stats(capsys)
        assert stats["ledger_disclosed"]["count"] == 0

    def test_same_module_hit_stays_blocking(self, monkeypatch, tmp_path, capsys):
        """命中段归属判据（P3）：命中条目 owning_module == finding 文件归属
        （本 PR 模块）→ 仍 blocking（exit 3）；披露列表照记（披露≠豁免）。
        本模块命中加压面用 P2 载荷隔离（P1 载荷自身即 blocking）。"""
        entry = _make_ledger_entry(fingerprint="contract_validation", owning_module="M-PUB")
        finding = dict(_finding_contract_violation(file="run_lead.sh", line=5))
        finding["severity"] = "P2"
        rc = self._run_main(
            monkeypatch,
            tmp_path,
            [_finding_contract_violation()],
            [entry],
            modules_toml="\n".join(
                [
                    "schema_version = 1",
                    "[meta]",
                    'path_match = "longest-prefix"',
                    "[[module]]",
                    'id = "M-PUB"',
                    'paths = ["run_lead.sh"]',
                ]
            ),
        )
        assert rc == 3
        stats = self._stats(capsys)
        assert stats["blocking_findings"]["count"] == 1
        assert stats["outcome"] == "gate_blocking"
        assert stats["ledger_disclosed"]["count"] == 1
        # 加压改写面：P2 载荷命中本模块 → severity 承载为 P1 进 blocking 维度
        assert stats["blocking_findings"]["by_severity"]["P1"] == 1

    def test_same_module_nonmatching_finding_not_escalated(self, monkeypatch, tmp_path, capsys):
        """加压前置=谓词确认：本模块 P2 载荷但归并键未命中任何 open 条目 →
        零加压零披露扣押（exit 0，披露列表仍无条件记 open 条目）。"""
        entry = _make_ledger_entry(fingerprint="z" * 64, owning_module="M-PUB")
        rc = self._run_main(
            monkeypatch,
            tmp_path,
            [_finding_plain(file="run_lead.sh", line=5)],
            [entry],
            modules_toml="\n".join(
                [
                    "schema_version = 1",
                    "[meta]",
                    'path_match = "longest-prefix"',
                    "[[module]]",
                    'id = "M-PUB"',
                    'paths = ["run_lead.sh"]',
                ]
            ),
        )
        assert rc == 0
        stats = self._stats(capsys)
        assert stats["blocking_findings"]["count"] == 0
        assert stats["ledger_disclosed"]["count"] == 1

    def test_same_module_nonblocking_severity_still_blocks(self, monkeypatch, tmp_path, capsys):
        """本模块命中加压：非 P0/P1 严重度的本模块命中也进 blocking（P3 判据
        补压面），severity 加压承载后 blocking_findings.by_severity 同步计入。"""
        entry = _make_ledger_entry(fingerprint="contract_validation", owning_module="M-PUB")
        finding = dict(_finding_contract_violation(file="run_lead.sh", line=5))
        finding["severity"] = "P2"
        rc = self._run_main(
            monkeypatch,
            tmp_path,
            [finding],
            [entry],
            modules_toml="\n".join(
                [
                    "schema_version = 1",
                    "[meta]",
                    'path_match = "longest-prefix"',
                    "[[module]]",
                    'id = "M-PUB"',
                    'paths = ["run_lead.sh"]',
                ]
            ),
        )
        assert rc == 3
        stats = self._stats(capsys)
        assert stats["blocking_findings"]["count"] == 1
        # P2 载荷加压承载为 P1 → by_severity P1 计 1（by_severity 维度只含
        # P0/P1 词表，P2 不入维度）
        assert stats["blocking_findings"]["by_severity"]["P1"] == 1
        assert "P2" not in stats["blocking_findings"]["by_severity"]
        assert stats["ledger_disclosed"]["count"] == 1

    def test_unmapped_finding_file_discloses_not_blocks(self, monkeypatch, tmp_path, capsys):
        """finding 文件未归属（toml 未登记）→ 按跨模块处理：披露不扣押。
        谓词命中面用 P2 载荷（P1 载荷自身即 blocking，隔离 ledger 效应）。"""
        entry = _make_ledger_entry(owning_module="M-PUB")
        finding = dict(_finding_contract_violation())
        finding["severity"] = "P2"
        rc = self._run_main(
            monkeypatch,
            tmp_path,
            [finding],
            [entry],
            modules_toml="\n".join(
                [
                    "schema_version = 1",
                    "[meta]",
                    'path_match = "longest-prefix"',
                    "[[module]]",
                    'id = "M-DOC"',
                    'paths = ["elsewhere/"]',
                ]
            ),
        )
        assert rc == 0
        stats = self._stats(capsys)
        assert stats["blocking_findings"]["count"] == 0
        assert stats["ledger_disclosed"]["count"] == 1

    def test_zero_findings_early_return_stats_shape_unchanged(self, monkeypatch, tmp_path, capsys):
        """零 findings early-return：stats 形状不变（P9 口径），分账键零出现。"""
        _write_ledger(tmp_path, [_make_ledger_entry()])
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(
            "sys.argv",
            [
                "publish_findings.py",
                "--pattern",
                "findings-none-*.json",
                "--pr-number",
                "1",
                "--repository",
                "o/r",
            ],
        )
        from droid_review.publish_findings import main

        main()
        stdout = capsys.readouterr().out
        json_blob = stdout[stdout.index("{") : stdout.rindex("}") + 1]
        output = json.loads(json_blob)
        assert output["total_findings"] == 0
        assert output["outcome"] == "publish_success"
        assert "ledger_disclosed" not in output

    def test_stats_without_ledger_file_still_carries_disclosure_key(
        self, monkeypatch, tmp_path, capsys
    ):
        """台账缺省（本地/载体未在 cwd）→ 分账键存在但全零（形状稳定面）。"""
        rc = self._run_main(monkeypatch, tmp_path, [_finding_plain()], [])
        assert rc == 0
        stats = self._stats(capsys)
        assert stats["ledger_disclosed"]["count"] == 0
        assert stats["ledger_disclosed"]["refs"] == []


# ── ④ 命中段谓词与归属 ──────────────────────────────────────────────


class TestHitSegment:
    def test_classify_contract_validation_by_explicit_signal(self):
        """键位规格（PR #665）：CONTRACT_VIOLATION=1 显式信号 → contract_validation。"""
        assert classify_finding_key(_finding_contract_violation()) == "contract_validation"

    def test_classify_contract_signal_beats_word_fingerprints(self):
        """信号档优先：词指纹（401/unauthorized）在场时显式信号仍首位。"""
        finding = dict(_finding_contract_violation())
        finding["message"] = "401 unauthorized"
        assert classify_finding_key(finding) == "contract_validation"

    def test_classify_unclassified_fallback(self):
        assert classify_finding_key(_finding_plain(file="a.py", line=1)) == "unclassified"
        assert classify_finding_key({**_finding_plain(), "droid_exit": 1}) == "unclassified"

    def test_classify_soft_timeout_by_sentinel_reason(self):
        finding = dict(_finding_plain())
        finding["lead_terminated_reason"] = "soft_timeout"
        assert classify_finding_key(finding) == "soft_timeout"

    def test_classify_turn_limit_by_sentinel_reason(self):
        finding = dict(_finding_plain())
        finding["lead_terminated_reason"] = "turn_limit"
        assert classify_finding_key(finding) == "turn_limit"

    def test_classify_exit_137(self):
        finding = dict(_finding_plain())
        finding["droid_exit"] = 137
        assert classify_finding_key(finding) == "exit_137"

    def test_classify_silent_death_shape(self):
        finding = dict(_finding_plain())
        finding.update({"droid_exit": 1, "both_streams_empty": 1, "duration_sec": 3})
        assert classify_finding_key(finding) == "silent_death"
        # duration ≥ 10 不构成 silent_death（键位规格窗口 < 10）
        finding["duration_sec"] = 10
        assert classify_finding_key(finding) == "unclassified"

    def test_classify_word_fingerprints_on_message(self):
        base = dict(_finding_plain())
        # model_not_allowed = MetaError ∧ "Model not allowed"（键位规格双词）
        assert (
            classify_finding_key({**base, "message": "MetaError: Model not allowed"})
            == "model_not_allowed"
        )
        assert (
            classify_finding_key({**base, "message": "Invalid model specifier"})
            == "model_unresolvable"
        )
        assert classify_finding_key({**base, "message": "HTTP 401 unauthorized"}) == "auth_401"
        assert classify_finding_key({**base, "message": "429 quota exceeded"}) == "rate_limit_429"

    def test_ledger_match_key_must_equal_classification(self, tmp_path):
        """台账条目键与谓词归并键同源：ledger fingerprint 字段即 error_class 键。"""
        entry = _make_ledger_entry(fingerprint="contract_validation")
        finding = _finding_contract_violation()
        assert classify_finding_key(finding) == entry["fingerprint"]

    def test_resolve_owning_module_longest_prefix(self, tmp_path):
        toml_path = tmp_path / "modules.toml"
        toml_path.write_text(
            "\n".join(
                [
                    "schema_version = 1",
                    "[meta]",
                    'path_match = "longest-prefix"',
                    "[[module]]",
                    'id = "M-DAR"',
                    'paths = ["engine/droid_review/"]',
                    "[[module]]",
                    'id = "M-PUB"',
                    'paths = ["engine/droid_review/publish_findings.py"]',
                ]
            ),
            encoding="utf-8",
        )
        assert (
            resolve_owning_module("engine/droid_review/publish_findings.py", toml_path) == "M-PUB"
        )
        assert resolve_owning_module("engine/droid_review/run_lead.sh", toml_path) == "M-DAR"
        assert resolve_owning_module("unmapped/path.py", toml_path) is None

    def test_resolve_owning_module_missing_toml_is_none(self, tmp_path):
        assert resolve_owning_module("a.py", tmp_path / "absent.toml") is None
