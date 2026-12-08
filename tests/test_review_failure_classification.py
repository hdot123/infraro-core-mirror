"""classify_shard_failure.sh 契约测试（刀1 1a M-DAR T1，承接待补①）。

两面锁定：
1. 九类既有指纹基线（v6 冻结清单）：哨兵优先序（soft_timeout/turn_limit/
   exit_137）、词指纹归码（model_not_allowed/model_unresolvable/auth_401/
   rate_limit_429）、silent_death 特征门（exit 1 + 双流空 + <10s）、
   unclassified 兜底（非零退出且无指纹 → unclassified，非静默丢弃）、双流空
   判定语义。「+1 类不破旧九类」由本套件在 1.1① 结构改动前先行锁死。
2. contract_validation 新档（1a 1.1①，补正一① F8/F9 收敛）：elif 链排哨兵/
   137 档之后、词指纹之前；仅信 CONTRACT_VIOLATION=1 显式信号（stdout 正文
   含 401/429 词不误吞）；双落盘（error-classification.txt + step summary）
   携带 error_class=contract_validation。

finding 匹配键位规格（GDR-04 第四件，1a→1b 握手契约；同步落 PR body §键位
规格与台账 amendment，三载体一致）——指纹表每条的匹配键位 = 判定读取的
<字段名> 集合，1b 披露台账按 error_class 归并、按以下键位复核，零逐 finding
匹配、零抑制：
  contract_validation → env.CONTRACT_VIOLATION == "1"（显式信号，唯一布尔位）
  soft_timeout / turn_limit → 哨兵文件 lead-terminated.reason 内容
  exit_137 → 进程退出码 droid_exit == 137
  silent_death → droid_exit == 1 ∧ both_streams_empty == 1 ∧ 0 ≤ duration_sec < 10
  model_not_allowed → COMBINED ∧ "MetaError" ∧ "Model not allowed"
  model_unresolvable → COMBINED ∧ ("Invalid model" ∨ fallback 耗尽指纹)
  auth_401 → COMBINED ∧ ("401" 词 ∨ "unauthorized" 词)
  rate_limit_429 → COMBINED ∧ ("429" 词 ∨ "quota exceeded" 词)
  unclassified → droid_exit != 0 ∧ 全指纹未命中
其中 COMBINED = stderr 全文 + stdout 全文（stderr_log/stdout_file 拼接）。
"""

import os
import re
import subprocess
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review"
CLASSIFY = ENGINE_DIR / "classify_shard_failure.sh"
LEAD_SHELL = ENGINE_DIR / "run_lead.sh"
VALIDATOR_SHELL = ENGINE_DIR / "run_validator.sh"


def _run_classify(
    tmp_path: Path,
    exit_code: int,
    stderr_text: str = "",
    stdout_text: str = "",
    sentinel: str | None = None,
    start_epoch: int | None = None,
    extra_env: dict | None = None,
):
    """直跑分类器（bash 3.2 兼容脚本，行为级直测）；返回 (proc, 落盘件, step summary)。"""
    stderr_log = tmp_path / "exec-error.log"
    stderr_log.write_text(stderr_text, encoding="utf-8")
    stdout_file = tmp_path / "exec-stdout.json"
    stdout_file.write_text(stdout_text, encoding="utf-8")
    args = [
        "bash",
        str(CLASSIFY),
        "shard-1",
        str(exit_code),
        str(start_epoch if start_epoch is not None else int(time.time()) - 5),
        "droid",
        "0.201.0",
        str(stderr_log),
        str(stdout_file),
    ]
    sentinel_path = tmp_path / "lead-terminated.reason"
    # 哨兵文件跨用例不残留：缺省形态必须真是「哨兵不存在」，而非上一个用例的遗留
    sentinel_path.unlink(missing_ok=True)
    if sentinel is not None:
        sentinel_path.write_text(sentinel + "\n", encoding="utf-8")
        args.append(str(sentinel_path))
    out_file = tmp_path / "error-classification.txt"
    summary_file = tmp_path / "step-summary.md"
    env = {
        **os.environ,
        "RUN_ID": "t1-classify",
        "ERROR_CLASS_FILE": str(out_file),
        "GITHUB_STEP_SUMMARY": str(summary_file),
    }
    if extra_env:
        env.update(extra_env)
    r = subprocess.run(args, capture_output=True, text=True, env=env, cwd=str(tmp_path), timeout=30)
    out_text = out_file.read_text(encoding="utf-8") if out_file.exists() else ""
    summary_text = summary_file.read_text(encoding="utf-8") if summary_file.exists() else ""
    return r, out_text, summary_text


class TestContractValidationArchive:
    """contract_validation 档（1a 1.1①）：仅信显式信号 + 链位优先序。"""

    def test_explicit_signal_classifies_contract_validation(self, tmp_path):
        stdout_text = (
            '{"result": "..."}\n'
            "::error::lead stdout is not a valid review_candidates payload — fail-closed\n"
        )
        r, out, summary = _run_classify(
            tmp_path,
            exit_code=1,
            stdout_text=stdout_text,
            extra_env={"CONTRACT_VIOLATION": "1"},
        )
        assert r.returncode == 0
        assert re.search(r"^error_class: contract_validation$", out, re.M)
        assert "contract_validation" in summary
        assert "::error::" in r.stdout and "contract_validation" in r.stdout

    def test_signal_only_explicit_env_is_trusted(self, tmp_path):
        """无 CONTRACT_VIOLATION=1 时，即使 stdout 是契约拒收原文也不归本档
        （仅信显式信号；词指纹/兜底语义保持）。"""
        r, out, _ = _run_classify(
            tmp_path,
            exit_code=1,
            stderr_text="probe 401 unauthorized\n",
            stdout_text="lead stdout is not a valid review_candidates payload — fail-closed",
        )
        assert re.search(r"^error_class: auth_401$", out, re.M)
        assert "contract_validation" not in out

    def test_stdout_body_auth_words_not_swallowed(self, tmp_path):
        """显式信号在板：stdout 正文含 401/unauthorized/429/quota 词不误吞
        （信号档先于词指纹，COMBINED 词扫描不得改写归码）。"""
        stdout_text = (
            "lead stdout is not a valid review_candidates payload — fail-closed\n"
            "payload echo contained: GET /api 401 unauthorized, 429 quota exceeded\n"
        )
        r, out, _ = _run_classify(
            tmp_path,
            exit_code=0,
            stdout_text=stdout_text,
            extra_env={"CONTRACT_VIOLATION": "1"},
        )
        assert r.returncode == 0
        assert re.search(r"^error_class: contract_validation$", out, re.M)

    def test_sentinels_take_priority_over_signal(self, tmp_path):
        """elif 链位（补正一①）：contract_validation 落哨兵档之后的链首位——
        哨兵档（soft_timeout/turn_limit）先于信号档（主动越界不因信号置位
        改写归码）；引擎 137 出口（重试/预算尽/两路皆空）不置位信号，信号档
        与 exit_137 在真实路径互斥。"""
        _, out1, _ = _run_classify(
            tmp_path,
            exit_code=143,
            stdout_text="contract reject",
            sentinel="soft_timeout",
            extra_env={"CONTRACT_VIOLATION": "1"},
        )
        assert re.search(r"^error_class: soft_timeout$", out1, re.M)
        _, out2, _ = _run_classify(
            tmp_path,
            exit_code=143,
            stdout_text="contract reject",
            sentinel="turn_limit",
            extra_env={"CONTRACT_VIOLATION": "1"},
        )
        assert re.search(r"^error_class: turn_limit$", out2, re.M)

    def test_signal_sits_at_chain_first_slot_after_sentinels(self, tmp_path):
        """链首位实证（补正一①「elif 链首位（哨兵档之后、auth_401 之前）」）：
        静态面断言信号档 elif 行紧随 turn_limit 档、先于 exit_137 档。"""
        lines = CLASSIFY.read_text(encoding="utf-8").splitlines()
        turn_limit_i = next(i for i, ln in enumerate(lines) if 'ERROR_CLASS="turn_limit"' in ln)
        signal_i = next(
            i for i, ln in enumerate(lines) if 'ERROR_CLASS="contract_validation"' in ln
        )
        exit_137_i = next(i for i, ln in enumerate(lines) if 'ERROR_CLASS="exit_137"' in ln)
        auth_i = next(i for i, ln in enumerate(lines) if 'ERROR_CLASS="auth_401"' in ln)
        assert turn_limit_i < signal_i < exit_137_i, (
            "contract_validation 档必须落哨兵档之后的链首位（先于 exit_137 档）"
        )
        assert signal_i < auth_i


class TestNineClassBaseline:
    """九类既有指纹基线（v6 冻结清单行为级直测；+1 类不破旧九类）。"""

    def test_nine_class_fingerprint_baseline(self, tmp_path):
        cases = [
            # (sentinel, droid_exit, stderr 指纹, 期望归码)
            ("soft_timeout", 143, "", "soft_timeout"),
            ("turn_limit", 143, "", "turn_limit"),
            (None, 137, "", "exit_137"),
            (None, 1, "MetaError: Model not allowed for id X", "model_not_allowed"),
            (None, 1, "Invalid model: gpt-x", "model_unresolvable"),
            (None, 1, "all fallback failed — no available model", "model_unresolvable"),
            (None, 1, "request failed with 401 unauthorized", "auth_401"),
            (None, 1, "429 quota exceeded, slow down", "rate_limit_429"),
        ]
        for sentinel, code, stderr, expected in cases:
            _, out, _ = _run_classify(
                tmp_path, exit_code=code, stderr_text=stderr, sentinel=sentinel
            )
            assert re.search(rf"^error_class: {expected}$", out, re.M), (
                f"sentinel={sentinel} exit={code} stderr={stderr!r} → 期望 {expected}"
            )

    def test_silent_death_gate(self, tmp_path):
        """exit 1 + 双流空 + <10s → silent_death（二进制秒死特征门）。"""
        _, out, _ = _run_classify(
            tmp_path,
            exit_code=1,
            stderr_text="",
            stdout_text="",
            start_epoch=int(time.time()) - 2,
        )
        assert re.search(r"^error_class: silent_death$", out, re.M)

    def test_unclassified_bailouts(self, tmp_path):
        """unclassified 兜底二形态：exit!=0 有内容无指纹；双流空但 ≥10s
        （silent_death <10s 门不满足）——均归 unclassified，非静默丢弃。"""
        _, out, _ = _run_classify(
            tmp_path, exit_code=1, stderr_text="something broke\n", stdout_text='{"partial": 1}'
        )
        assert re.search(r"^error_class: unclassified$", out, re.M)
        _, out2, _ = _run_classify(
            tmp_path,
            exit_code=1,
            stderr_text="",
            stdout_text="",
            start_epoch=int(time.time()) - 15,
        )
        assert re.search(r"^error_class: unclassified$", out2, re.M)

    def test_error_classification_file_carries_match_key_fields(self, tmp_path):
        """GDR-04 第四件（finding 匹配键位）产物面：落盘件携带键位字段，
        1b 披露台账按这些键复核归并。"""
        _, out, _ = _run_classify(tmp_path, exit_code=1, stderr_text="MetaError: Model not allowed")
        for key in (
            "shard_id:",
            "run_id:",
            "error_class:",
            "droid_exit:",
            "sentinel:",
            "both_streams_empty:",
        ):
            assert key in out


class TestShardCalibrationWiring:
    """刀4-M1 S2④ 接线测试锁（待补⑤）：SHARD_* 校准字段经两壳调用位
    env 前缀透传各面真实界值；读取面 classify_shard_failure.sh 缺省语义
    不变（最后兜底 2400/60）。"""

    def test_default_path_ledger_still_2400_60(self, tmp_path):
        """①默认路径现状锁：直调 classify 无 env → 台账仍 2400/60
        （读取面兜底语义不变，classify_shard_failure.sh 零 diff）。"""
        _, out, summary = _run_classify(tmp_path, exit_code=1, stderr_text="something broke\n")
        assert re.search(r"^soft_timeout_sec: 2400$", out, re.M), f"兜底须仍 2400：{out!r}"
        assert re.search(r"^max_turns: 60$", out, re.M), f"兜底须仍 60：{out!r}"
        assert "soft_timeout_sec | 2400" in summary
        assert "max_turns | 60" in summary

    def test_env_calibration_values_flow_into_ledger(self, tmp_path):
        """②透传行为锁：env 注入即入台账——SHARD_MAX_TURNS=100 → max_turns
        100；SHARD_SOFT_TIMEOUT_SEC=2000 → soft_timeout_sec 2000（两字段独立
        可校准；调用位接线靠本语义把各面真实界值送进台账）。"""
        _, out1, _ = _run_classify(
            tmp_path,
            exit_code=1,
            stderr_text="something broke\n",
            extra_env={"SHARD_MAX_TURNS": "100"},
        )
        assert re.search(r"^max_turns: 100$", out1, re.M)
        assert re.search(r"^soft_timeout_sec: 2400$", out1, re.M), "未注入的软超时须保持兜底"
        _, out2, _ = _run_classify(
            tmp_path,
            exit_code=1,
            stderr_text="something broke\n",
            extra_env={"SHARD_SOFT_TIMEOUT_SEC": "2000"},
        )
        assert re.search(r"^soft_timeout_sec: 2000$", out2, re.M)
        assert re.search(r"^max_turns: 60$", out2, re.M), "未注入的轮界须保持兜底"

    @pytest.mark.parametrize("shell_name", ["run_lead.sh", "run_validator.sh"])
    def test_every_classify_call_site_wires_calibration_env(self, shell_name):
        """③调用位接线静态锁：两壳每处 classify 调用行都携带 SHARD_*
        env 前缀（lead 恰四处、validator 恰五处），并全部经对应面的真实界
        变量透传；禁全局 `export SHARD_`（出口 1）。"""
        shell = LEAD_SHELL if shell_name == "run_lead.sh" else VALIDATOR_SHELL
        expected_calls = 4 if shell_name == "run_lead.sh" else 5
        lines = shell.read_text(encoding="utf-8").splitlines()
        call_idx = [i for i, ln in enumerate(lines) if "classify_shard_failure.sh" in ln]
        assert len(call_idx) == expected_calls, (
            f"{shell_name} classify 调用位应恰 {expected_calls} 处：{call_idx}"
        )
        for i in call_idx:
            stmt = lines[i]
            if stmt.lstrip().startswith("#"):
                stmt = lines[i + 1]
            # 续行合并：`\` 结尾的上文行属同一语句（CONTRACT_VIOLATION=1 \
            # SHARD_…=… \ bash … 形态），合并成语句窗后判定前缀。
            window = [stmt]
            k = i
            while k > 0 and lines[k - 1].rstrip().endswith("\\"):
                window.insert(0, lines[k - 1])
                k -= 1
            joined = " ".join(window)
            assert "SHARD_SOFT_TIMEOUT_SEC=" in joined, (
                f"{shell_name}:{i + 1} classify 调用缺 SHARD_SOFT_TIMEOUT_SEC env 前缀"
            )
            assert "SHARD_MAX_TURNS=" in joined, (
                f"{shell_name}:{i + 1} classify 调用缺 SHARD_MAX_TURNS env 前缀"
            )
        assert "export SHARD_" not in shell.read_text(encoding="utf-8"), (
            f"{shell_name} 禁全局 export SHARD_（仅调用位 env 前缀）"
        )

    def test_call_sites_wire_face_true_bounds(self):
        """接线值域：lead 面经 `${LEAD_SOFT_TIMEOUT_SEC:-2400}` /
        `${LEAD_MAX_TURNS:-100}`，validator 面经 `${LEAD_VALIDATOR_SOFT_TIMEOUT_SEC:-2000}` /
        `${VALIDATOR_MAX_TURNS:-40}`——各面真实界值（与两壳 :52-:53 / :59-:60
        缺省一致），不得互串或落台账失真值。"""
        lead = LEAD_SHELL.read_text(encoding="utf-8")
        validator = VALIDATOR_SHELL.read_text(encoding="utf-8")
        lead_wiring = (
            'SHARD_SOFT_TIMEOUT_SEC="${LEAD_SOFT_TIMEOUT_SEC:-2400}" '
            'SHARD_MAX_TURNS="${LEAD_MAX_TURNS:-100}"'
        )
        validator_wiring = (
            'SHARD_SOFT_TIMEOUT_SEC="${LEAD_VALIDATOR_SOFT_TIMEOUT_SEC:-2000}" '
            'SHARD_MAX_TURNS="${VALIDATOR_MAX_TURNS:-40}"'
        )
        assert lead.count(lead_wiring) == 4, "lead 四调用位须全量携带 lead 面真实界接线"
        assert validator.count(validator_wiring) == 5, (
            "validator 五调用位须全量携带 validator 面真实界接线"
        )
        assert lead_wiring not in validator, "validator 不得串用 lead 面界值"
        assert validator_wiring not in lead, "lead 不得串用 validator 面界值"
