"""刀4-M2 M-DAR 特征化单（#727 / INFRA-1694）——挂账七码防线现状锁。

刀1 M-DAR 方案死因码对账（#547 ②节承接面）挂账七码（②③④⑤⑥⑦⑧）的代码性
重评估交付：对七码防线在当前 main（7b655ac，刀4-M1 合入后实态）的实态做
「防线在案」现状锁＋②④⑥变异验证双档牙齿（刀3-M2 同款口径）。

纯测试账零生产代码改动：本文件是唯一 diff 面，七码对应防线实现
（run_lead.sh / run_validator.sh / recover_lead_findings.sh / repair_shard_findings.py /
classify_shard_failure.sh / droid-review-lead.yml）一行不动，只把现网行为钉进用例。

写法纪律（工单正文）：
  - 断言优先源码结构/文本面（期望=实测，锚点按当前 main rg -n 重钉）；
  - 行为面仅 ②④⑥ 变异验证：shutil.copy 副本＋文本替换，副本实现必红；
  - 每码重评估结论＝「防线在案＋测试锚（本文件用例名）」，供台账销账（f5）引用。

七码逐码锚行号（main@7b655ac 实测 rg -n；文件行数 run_lead.sh=508 / run_validator.sh=523 /
recover_lead_findings.sh=147 / repair_shard_findings.py=263 / droid-review-lead.yml=867）：
  ② sigkill_flush_race           run_lead.sh:347（137 门）/ :352（min floor）/ :419（两路皆空红）
  ③ model_json_repair_exhausted  repair_shard_findings.py:203-262（main/exit 面）
  ④ adjudication_incomplete      run_validator.sh:468-471（status 枚举/reason）/ :510-513（条数门）
  ⑤ sentinel_budget_breach       run_lead.sh:254/:270-278（哨兵链）/ run_validator.sh:56-61（推导链）
  ⑥ session_recovery_exhausted   recover_lead_findings.sh:91-92（时间窗）/ :98（marker）/ :58-88（契约块）
  ⑦ pass1_artifact_restore_failed droid-review-lead.yml:704/:706/:718/:720
  ⑧ merge_base_unresolvable_pass2 droid-review-lead.yml:891-894/:898-899
"""

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.business_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review"
RUN_LEAD = ENGINE_DIR / "run_lead.sh"
RUN_VALIDATOR = ENGINE_DIR / "run_validator.sh"
RECOVER = ENGINE_DIR / "recover_lead_findings.sh"
REPAIR = ENGINE_DIR / "repair_shard_findings.py"
CLASSIFY = ENGINE_DIR / "classify_shard_failure.sh"
LEAD_YML = REPO_ROOT / ".github" / "workflows" / "droid-review-lead.yml"

_MARKER = pytest.mark.business_policy
_EXPIRED_EPOCH = "1000000000"  # 2001-09：固定过期时间锚，会话 mtime 恒新于它


def _make_contract_probe(script: Path, engine_dir: Path, tmp_path: Path) -> Path:
    """从（现网或副本）脚本提取 stdout PYEOF heredoc，重组为可直驱的契约探针。

    heredoc 前缀（engine 侧载入与 envelope/结构门）按现网 :443-467 原样重放；
    探针以 status='pending' 非法载荷驱动：过 status 二值门 → exit 2（门在岗）；
    门被拆 → 落盘合法文件 exit 0（防线被拆证据红）。
    """
    lines = script.read_text(encoding="utf-8").splitlines()
    start = next(i for i, ln in enumerate(lines) if "<<'PYEOF'" in ln)
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == "PYEOF")
    heredoc = "\n".join(lines[start + 1 : end])
    payload_dir = tmp_path / "payload"
    payload_dir.mkdir(exist_ok=True)
    (payload_dir / "stdout.json").write_text(
        '{"results": [{"status": "pending", "reason": "r"}], "meta": {}, '
        '"reviewSummary": {"body": "b"}, "version": 1}',
        encoding="utf-8",
    )
    probe = payload_dir / "contract_probe.py"
    probe.write_text(
        "import json, sys\n"
        f"sys.path.insert(0, {str(engine_dir)!r})\n"
        "from repair_shard_findings import repair_findings_payload\n"
        "src, out = sys.argv[1], sys.argv[2]\n"
        "with open(src, encoding='utf-8') as fh:\n"
        "    data = json.load(fh)\n"
        "if isinstance(data, dict) and isinstance(data.get('result'), str):\n"
        "    repaired = repair_findings_payload(data['result'])\n"
        "    if repaired is None:\n"
        "        sys.exit(2)\n"
        "    data = repaired\n"
        "if not isinstance(data, dict):\n"
        "    sys.exit(2)\n"
        "results = data.get('results')\n"
        "if not isinstance(results, list):\n"
        "    sys.exit(2)\n" + heredoc,
        encoding="utf-8",
    )
    return probe


def _run_contract_probe(script: Path, tmp_path: Path) -> tuple[int, str]:
    """运行契约探针（_make_contract_probe 产物），返回 (退出码, 合并输出)。

    第三参照现网调用形态传引擎目录（heredoc 自带 sys.path.insert(0, sys.argv[3])）。
    """
    probe = _make_contract_probe(script, ENGINE_DIR, tmp_path)
    payload_dir = probe.parent
    proc = subprocess.run(
        [
            "python3",
            str(probe),
            str(payload_dir / "stdout.json"),
            str(payload_dir / "out.json"),
            str(ENGINE_DIR),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode, proc.stdout + proc.stderr


# ────────────────────────── ② sigkill_flush_race_empty_stdout ──────────────────────────


class TestCode2SigkillFlushRaceEmptyStdout:
    """② 137 空哨兵单次重试段＋两路皆空红（run_lead.sh）。"""

    @_MARKER
    def test_137_gate_three_conditions_and_budget_floor_structure(self):
        """[现状锁] 137 门三条件（:347）＋预算门槛 soft/2（:352）结构在案。"""
        lines = RUN_LEAD.read_text(encoding="utf-8").splitlines()
        # 137 空哨兵门：DROID_EXIT=137 ＋ stdout 空（! -s）＋哨兵不存在（! -f）
        gate = lines[346]
        assert 'if [ "$DROID_EXIT" -eq 137 ]' in gate
        assert '[ ! -s "$DROID_OUTPUT_FILE" ]' in gate
        assert '[ ! -f "$SENTINEL_FILE" ]' in gate
        # 预算门槛 = 剩余预算 ≥ soft 一半；不足即不重试 fail-closed（bounded-exit）
        assert "LEAD_RETRY_MIN_FLOOR=$(( LEAD_SOFT_TIMEOUT_SEC / 2 ))" == lines[351].strip()
        budget_guard = lines[353]
        assert 'if [ "$LEAD_RETRY_BUDGET_SEC" -lt "$LEAD_RETRY_MIN_FLOOR" ]; then' in budget_guard
        # 预算尽出口 fail-closed 丢 ::error（本出口不置位 CONTRACT_VIOLATION）
        no_budget_block = "\n".join(lines[353:361])
        assert (
            "::error::droid exec lead exit 137 with empty stdout and no retry budget "
            "— fail-closed" in no_budget_block
        )
        assert "exit 1" in no_budget_block
        assert "CONTRACT_VIOLATION" not in no_budget_block

    @_MARKER
    def test_both_paths_empty_fail_closed_message(self):
        """[现状锁] 会话兜底两路皆空红（:419）— fail-closed 出口在案。"""
        lines = RUN_LEAD.read_text(encoding="utf-8").splitlines()
        assert (
            "::error::Session jsonl recovery produced no candidates — fail-closed（两路皆空）"
            in lines[418]
        )
        assert 'if bash "$RECOVER_HELPER"' in lines[415]
        assert "exit 1" == lines[424].strip()

    @_MARKER
    def test_mutant_137_gate_text_swap_must_fail(self, tmp_path):
        """[变异验证] 137 门三条件被替换（哨兵存在也重试）→ 副本脚本进重试段：
        输出必现单次重试横幅（现网实态在哨兵在案时无此横幅），最终仍红。"""
        base = self._materialize(tmp_path)
        src = base.read_text(encoding="utf-8")
        old_gate = (
            'if [ "$DROID_EXIT" -eq 137 ] && [ ! -s "$DROID_OUTPUT_FILE" ] '
            '&& [ ! -f "$SENTINEL_FILE" ]; then'
        )
        assert src.count(old_gate) == 1, "锚点漂移：请按现网 rg -n 重钉本用例"
        mutant_gate = (
            'if [ "$DROID_EXIT" -eq 137 ] && [ ! -s "$DROID_OUTPUT_FILE" ] '
            '&& [ -f "$SENTINEL_FILE" ]; then'
        )
        mutant = tmp_path / "run_lead_mutant.sh"
        mutant.write_text(src.replace(old_gate, mutant_gate), encoding="utf-8")
        mutant.chmod(0o755)
        rc, output = self._run_lead_to_137_gate(mutant, tmp_path)
        assert "retrying once" in output, "变异体（哨兵存在仍进 137 门）必须进重试段"
        assert rc != 0, "变异体最终仍须红（重试后哨兵在案走强制失败优先），绿 = 现状锁失效"

    @_MARKER
    def test_real_script_survives_137_gate_with_sentinel(self, tmp_path):
        """[现状锁·行为面] 现网实态：exec 137 且哨兵在案 → 137 门三条件不满足（哨兵
        在）→ 不进重试段，走哨兵红强制失败优先 exit 1（实测退出码）。
        （现网脚本同样先物化到 tmp_path：驱动器会在 script 同目录落 stub/工作区。）"""
        base = self._materialize(tmp_path)
        rc, output = self._run_lead_to_137_gate(base, tmp_path)
        assert rc == 1, "现网实态漂移：哨兵在案轮次未走强制失败优先 exit 1，请按实态重钉"
        assert "retrying once" not in output, (
            "现网实态漂移：哨兵在案时 137 门仍放行重试，防线被绕过，请按实态重钉"
        )

    @staticmethod
    def _materialize(tmp_path: Path) -> Path:
        """物化可执行副本套件：run_lead.sh 副本＋其 fail-closed 出口引用的四辅助
        （recover/classify/redact/capture——SCRIPT_DIR 相对寻址必须同目录）。
        辅助为现网原样副本（可执行），行为由其余用例与既有锁定面背书。"""
        for name in (
            "recover_lead_findings.sh",
            "classify_shard_failure.sh",
            "redact_secrets.sh",
            "capture_host_log.sh",
        ):
            helper = tmp_path / name
            shutil.copy(ENGINE_DIR / name, helper)
            helper.chmod(0o755)
        # BEV-07: run_lead.sh source lib/lead_session.sh——物化副本须同带 lib。
        lib_dir = tmp_path / "lib"
        lib_dir.mkdir()
        shutil.copy(ENGINE_DIR / "lib" / "lead_session.sh", lib_dir / "lead_session.sh")
        copy = tmp_path / "run_lead.sh"
        shutil.copy(RUN_LEAD, copy)
        copy.chmod(0o755)
        return copy

    @staticmethod
    def _run_lead_to_137_gate(script: Path, tmp_path: Path) -> tuple[int, str]:
        """以桩化 droid 把 run_lead.sh 驱动到 137 门（哨兵在案：应走哨兵红、rc=1）。

        桩要点（全部现网实态对齐）：
          - 桩名恰为 `droid`（PATH 前插副本目录，屏蔽本机真 droid 二进制）；
          - exec 期间（sleep 2）在 $WS 写哨兵 lead-terminated.reason —— 绕过 :231
            的哨兵预清理，模拟「心跳 soft_timeout 先行终止后 exec 才退出 137」形态；
          - exec 退出 137 且 stdout 空 → 命中 :347 137 门（变异体哨兵条件被替换后
            会进重试段，重试第二搏直通哨兵红）；
          - 哨兵红出口执行 RECOVER/REDACT/CAPTURE/classify 辅助（副本套件齐备）：
            真 recover（WS 内无匹配会话）非零被 if 吞、真 classify 恒 exit 0、
            redact/capture 兜底 || true —— 互不扰动主判定；
          - 哨兵在案 = 强制失败优先（不进会话恢复、不产 candidates）→ 剧本 exit 1。
        """
        ws = tmp_path / "_ws"
        ws.mkdir(exist_ok=True)
        (ws / "head-src").mkdir(exist_ok=True)
        (ws / "lead-full.diff").write_text("diff --git a/x b/x\n", encoding="utf-8")
        prompt_dir = ws / ".github" / "review"
        prompt_dir.mkdir(parents=True, exist_ok=True)
        (prompt_dir / "lead-review-prompt.md").write_text("# prompt\n", encoding="utf-8")
        stub = script.parent / "droid"
        stub.write_text(
            "#!/usr/bin/env bash\n"
            'echo "stub exec $*" >&2\n'
            "( sleep 2; printf 'soft_timeout\\n' > \"$STUB_WS/lead-terminated.reason\" ) &\n"
            "sleep 2\n"
            "exit 137\n",
            encoding="utf-8",
        )
        stub.chmod(0o755)
        env = {
            "PATH": f"{script.parent}:/usr/bin:/bin:/usr/local/bin",
            "GITHUB_WORKSPACE": str(ws),
            "BASE_SHA": "b" * 40,
            "HEAD_SHA": "c" * 40,
            "MERGE_BASE": "a" * 40,
            "LEAD_SOFT_TIMEOUT_SEC": "600",
            "LEAD_HEARTBEAT_INTERVAL_SEC": "1",
            "LEAD_KILL_GRACE_SEC": "0",
            "LEAD_RETRY_BUDGET_SEC": "600",
            "BYOM_MODEL": "stub",
            "STUB_WS": str(ws),
            "HOME": str(tmp_path / "home"),
            "RUN_ID": "test-727",
        }
        proc = subprocess.run(
            ["bash", str(script)],
            cwd=ws,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        shutil.rmtree(ws, ignore_errors=True)
        return proc.returncode, proc.stdout + proc.stderr


# ────────────────────────── ③ model_json_repair_exhausted ──────────────────────────


class TestCode3ModelJsonRepairExhausted:
    """③ repair_shard_findings.py main/exit 面结构锁（与既有 23 行为测互补）。"""

    @_MARKER
    def test_main_and_exit_face_structure_locked(self):
        """[现状锁] main def（:203）与逐出口 return 码（usage=2 / envelope=1 /
        第一搏=0 / 第二搏修复=1 / 落盘=0 / __main__ sys.exit）逐字在案。"""
        lines = REPAIR.read_text(encoding="utf-8").splitlines()
        # def main 锚（:203）
        assert "def main() -> int | None:" == lines[202].strip()
        # usage 不足参 → return 2（:209）
        assert "return 2" in lines[208]
        assert "if len(sys.argv) != 4:" in lines[203]
        # envelope 读失败（JSON/OSError）→ return 1（:218）
        assert "return 1" in lines[217]
        assert "except (json.JSONDecodeError, OSError) as e:" in lines[215]
        # 第一搏本来就合法 → 落盘 return 0（:242）
        assert "return 0" in lines[241]
        assert "if data is not None and _validate(data, shard_id):" in lines[235]
        # 第二搏 _repair_unescaped_quotes（:245）：修复失败链（return 1）与
        # 过校验失败链（return 1）、合法落盘（return 0）逐段钉窗在案
        second_try = "\n".join(lines[244:259])
        assert "repaired = _repair_unescaped_quotes(candidate)" in second_try
        assert "if repaired is None:" in second_try
        assert "return 1" in second_try
        assert "if not _validate(data, shard_id):" in second_try
        assert "return 0" in second_try
        # __main__ 面以 sys.exit(main()) 收口（:261-262）
        assert 'if __name__ == "__main__":' in lines[260]
        assert "sys.exit(main())" in lines[261]

    @_MARKER
    def test_main_is_not_invoked_by_import_side_effect(self):
        """[现状锁] main 仅在 __main__ 面执行——模块导入零副作用（可被 importlib 副本加载）。"""
        spec = importlib.util.spec_from_file_location("_repair_probe", REPAIR)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert callable(module.main)


# ────────────────────────── ④ adjudication_incomplete ──────────────────────────


class TestCode4AdjudicationIncomplete:
    """④ validator 三重门：status 枚举二值裁决＋rejected 必带 reason＋条数相等门。"""

    @_MARKER
    def test_validator_status_enum_and_reason_gates_structure(self):
        """[现状锁] stdout PYEOF 逐条契约门（:468-471）：status ∉ {approved, rejected}
        → sys.exit(2)；rejected 缺/非 str reason → sys.exit(2)。"""
        lines = RUN_VALIDATOR.read_text(encoding="utf-8").splitlines()
        assert "for entry in results:" == lines[467].strip()
        enum_gate = lines[468]
        assert 'if not isinstance(entry, dict) or entry.get("status") not in' in enum_gate
        assert '"approved", "rejected"' in enum_gate
        assert "sys.exit(2)" in lines[469]
        reason_gate = lines[470]
        assert 'if entry.get("status") == "rejected" and not isinstance(' in reason_gate
        assert 'entry.get("reason"), str)' in reason_gate
        assert "sys.exit(2)" in lines[471]
        # 三重门挂 stdout PYEOF heredoc 逐条契约段内（:443-493，恢复路 CONTRACT_CHECK 两路对称）
        heredoc = "\n".join(lines[442:493])
        assert "<<'PYEOF'" in heredoc
        assert heredoc.count("sys.exit(2)") == 8

    @_MARKER
    def test_validator_count_equality_gate_structure(self):
        """[现状锁] 条数相等门（:510-513）：CAND_COUNT<0 或 RESULT_COUNT≠CAND_COUNT
        → ::error fail-closed。"""
        lines = RUN_VALIDATOR.read_text(encoding="utf-8").splitlines()
        assert (
            "CAND_COUNT=$(jq '.comments | length' \"$WS/review_candidates.json\" "
            "2>/dev/null || echo -1)" == lines[509].strip()
        )
        assert (
            "RESULT_COUNT=$(jq '.results | length' \"$WS/review_validated.json\" "
            "2>/dev/null || echo -1)" == lines[510].strip()
        )
        assert (
            'if [ "$CAND_COUNT" -lt 0 ] || [ "$RESULT_COUNT" != "$CAND_COUNT" ]; then'
            == lines[511].strip()
        )
        assert (
            "::error::validator adjudicated ${RESULT_COUNT} of ${CAND_COUNT} candidates "
            "— every candidate must be adjudicated in order — fail-closed"
        ) in lines[512]

    @_MARKER
    def test_mutant_status_enum_gate_removal_must_fail(self, tmp_path):
        """[变异验证] status 枚举门改放任意字符串 → 副本 PYEOF 契约探针必须绿
        （防线被拆证据红：非法 status 载荷畅通落盘）。"""
        src = RUN_VALIDATOR.read_text(encoding="utf-8")
        old_gate = (
            'if not isinstance(entry, dict) or entry.get("status") not in ("approved", "rejected"):'
        )
        assert src.count(old_gate) == 1, "锚点漂移：请按现网 rg -n 重钉本用例"
        mutant_gate = 'if not isinstance(entry, dict) or not isinstance(entry.get("status"), str):'
        mutant = tmp_path / "run_validator_mutant.sh"
        mutant.write_text(src.replace(old_gate, mutant_gate), encoding="utf-8")
        rc, output = _run_contract_probe(mutant, tmp_path)
        assert rc == 0, (
            f"变异体（status 任意字符串放行）必须让探针畅通（0），红 = 变异未拆门；"
            f"探针输出：{output}"
        )

    @_MARKER
    def test_real_validator_contract_rejects_invalid_status(self, tmp_path):
        """[现状锁·行为面] 现网实态：status='pending' 载荷过现网 PYEOF 门必须以
        sys.exit(2) 拒收（探针退出码恰 2 = 三重门在岗）。"""
        rc, output = _run_contract_probe(RUN_VALIDATOR, tmp_path)
        assert rc == 2, (
            f"现网实态漂移：非法 status 载荷未被现网门以 exit 2 拒收，请按实态重钉；"
            f"探针输出：{output}"
        )


# ────────────────────────── ⑤ sentinel_budget_breach ──────────────────────────


class TestCode5SentinelBudgetBreach:
    """⑤ 预算链三件：soft_timeout 终止调用＋哨兵写入＋validator 超时推导链。"""

    @_MARKER
    def test_lead_soft_timeout_termination_call(self):
        """[现状锁] 心跳越界 → terminate_bounded "$exec_pid" "soft_timeout" "$turns"
        （run_lead.sh:254），显式携带 turns 遗书参数。"""
        lines = RUN_LEAD.read_text(encoding="utf-8").splitlines()
        assert 'terminate_bounded "$exec_pid" "soft_timeout" "$turns"' == lines[253].strip()
        assert "elapsed" in lines[252] and "budget_sec" in lines[252]

    @_MARKER
    def test_terminate_bounded_writes_sentinel_and_exports_turns(self):
        """[现状锁] terminate_bounded（:270-278）：SENTINEL_FILE 写 reason ＋
        TURNS_AT_TERMINATION export（遗书校准字段，classify 消费）。"""
        lines = RUN_LEAD.read_text(encoding="utf-8").splitlines()
        assert "terminate_bounded() {" == lines[269].strip()
        body = "\n".join(lines[269:280])
        assert 'local exec_pid="$1" reason="$2" turns_at_kill="$3"' in body
        assert 'printf \'%s\\n\' "$reason" > "$SENTINEL_FILE"' in body
        assert 'TURNS_AT_TERMINATION="$turns_at_kill"' in body
        assert "export TURNS_AT_TERMINATION" in body

    @_MARKER
    def test_validator_timeout_derivation_chain_documented(self):
        """[现状锁] validator 推导链（run_validator.sh:55-61）：JOB_TIMEOUT_SEC =
        VALIDATOR_TIMEOUT_MINUTES * 60、LEAD_VALIDATOR_SOFT_TIMEOUT_SEC =
        JOB_TIMEOUT_SEC - 400（margin 保证哨兵先于硬杀）、本壳缺省 2000s 兜底。"""
        lines = RUN_VALIDATOR.read_text(encoding="utf-8").splitlines()
        comment = "\n".join(lines[54:60])
        assert "# JOB_TIMEOUT_SEC = VALIDATOR_TIMEOUT_MINUTES * 60、" in comment
        assert "# LEAD_VALIDATOR_SOFT_TIMEOUT_SEC = JOB_TIMEOUT_SEC - 400 推导注入" in comment
        assert "margin 400s 保证哨兵先于 GitHub 硬杀触发" in comment
        assert (
            'LEAD_VALIDATOR_SOFT_TIMEOUT_SEC="${LEAD_VALIDATOR_SOFT_TIMEOUT_SEC:-'
            '${LEAD_VALIDATOR_DEFAULT_SOFT_TIMEOUT_SEC:-2000}}"' == lines[60].strip()
        )


# ────────────────────────── ⑥ session_recovery_exhausted ──────────────────────────


class TestCode6SessionRecoveryExhausted:
    """⑥ 恢复门三条件（marker grep＋时间窗＋pass 契约块）＋双出口。"""

    @_MARKER
    def test_recovery_gate_three_conditions_structure(self):
        """[现状锁] 三条件：marker grep（:98）＋REF_FILE mtime 置 START_EPOCH-1（:91-92）
        ＋pass1/pass2 CONTRACT_CHECK 契约块（:58-88）；find -newer 出局旧于窗口会话。"""
        lines = RECOVER.read_text(encoding="utf-8").splitlines()
        assert 'grep -F -q -- "$MARKER" "$f" 2>/dev/null || continue' == lines[97].strip()
        assert (
            "python3 -c \"import os,sys; open(sys.argv[1], 'w').close(); "
            'os.utime(sys.argv[1], (int(sys.argv[2]), int(sys.argv[2])))"' in lines[90]
        )
        assert '"$REF_FILE" "$((START_EPOCH - 1))"' in lines[91]
        assert "CONTRACT_CHECK='" in lines[57]
        assert "CONTRACT_CHECK='" in lines[73]
        contract = "\n".join(lines[56:89])
        assert ".version == 1" in contract
        assert '(.status == "approved") or' in contract
        assert '.status == "rejected" and (.reason | type == "string")' in contract
        window = "\n".join(lines[99:101])
        assert (
            'done < <(find "$SESSION_DIR" -name \'*.jsonl\' -newer "$REF_FILE" 2>/dev/null)'
            in window
        )

    @_MARKER
    def test_recovery_dual_exits_structure(self):
        """[现状锁] 双出口：恢复成功 warning＋exit 0（:139-140）／两路皆空耗尽红
        ＋exit 1（:145-146）。"""
        lines = RECOVER.read_text(encoding="utf-8").splitlines()
        assert "exit 0" == lines[139].strip()
        warning = lines[138]
        assert "::warning::droid exec stdout 为空（exit 137 完成期竞态）" in warning
        assert "${PASS_ID} 产物自 session jsonl 恢复：$f" in warning
        assert (
            'echo "session recovery: all candidates exhausted — no valid ${PASS_ID} payload"'
            == lines[144].strip()
        )
        assert "exit 1" == lines[145].strip()

    @_MARKER
    def test_mutant_marker_gate_removal_must_fail(self, tmp_path):
        """[变异验证] marker 门删除（任何 jsonl 皆候选）→ 副本恢复器对无 marker 的
        历史 run 会话恢复成功（探针 exit 0 = 串扰防线被拆证据红；现网门在岗时
        同一载荷必走耗尽红 exit 1）。"""
        src = RECOVER.read_text(encoding="utf-8")
        old_gate = 'grep -F -q -- "$MARKER" "$f" 2>/dev/null || continue'
        assert src.count(old_gate) == 1, "锚点漂移：请按现网 rg -n 重钉本用例"
        mutant = tmp_path / "recover_mutant.sh"
        mutant.write_text(src.replace(old_gate, ""), encoding="utf-8")
        mutant.chmod(0o755)
        rc = self._run_recover(mutant, tmp_path, with_marker=False)
        assert rc == 0, "变异体（marker 门被拆、误采无 marker 会话）未复现，变异未生效"

    @_MARKER
    def test_real_recover_exhausts_without_marker_sessions(self, tmp_path):
        """[现状锁·行为面] 现网实态：窗口内的会话无本 run marker（历史 run 串扰
        形态）→ marker 门逐候选出局，双出口走耗尽红 exit 1（不落盘）。"""
        rc = self._run_recover(RECOVER, tmp_path, with_marker=False)
        assert rc == 1, "现网实态漂移：无 marker 会话未被拒，串扰防线失守，请按实态重钉"

    @staticmethod
    def _run_recover(script: Path, tmp_path: Path, *, with_marker: bool) -> int:
        """驱动恢复器 marker 门路径：候选会话 mtime 恒新于过期锚 START_EPOCH（时间
        窗必过、孤立 marker 门单变量），marker 行按参注入；正文为合法 pass1 fenced
        载荷（契约门必过）——exit 码单变量归因：marker 门在岗=候选出局耗尽红 1；
        门被拆=载荷过契约恢复成功 0。"""
        sessions_root = tmp_path / "home" / ".factory" / "sessions"
        droid_cwd = tmp_path / "ws" / "head-src"
        # 会话目录名 = SESSIONS_ROOT + cwd 全路径逐字符 '/'→'-'（与脚本 tr 同源，含前导）
        sessions = sessions_root / str(droid_cwd).replace("/", "-")
        sessions.mkdir(parents=True)
        marker_line = "droid-review-lead-marker:727run-pass1\n" if with_marker else ""
        payload = {
            "version": 1,
            "meta": {"repository": "r", "prNumber": 7},
            "comments": [{"path": "a.py", "body": "b"}],
            "reviewSummary": {"body": "ok"},
        }
        fenced = "```json\n" + json.dumps(payload) + "\n```"
        record = {
            "type": "message",
            "message": {
                "role": "assistant",
                "content": [{"type": "text", "text": fenced}],
            },
        }
        session = sessions / "session-a.jsonl"
        session.write_text(marker_line + json.dumps(record) + "\n", encoding="utf-8")
        env = {
            "PATH": "/usr/bin:/bin:/usr/local/bin",
            "RUN_ID": "727run",
            "HOME": str(tmp_path / "home"),
        }
        proc = subprocess.run(
            [
                "bash",
                str(script),
                str(tmp_path / "ws" / "head-src"),
                _EXPIRED_EPOCH,
                "pass1",
                str(tmp_path / "out.json"),
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return proc.returncode


# ────────────────────────── ⑦ pass1_artifact_restore_failed ──────────────────────────


class TestCode7Pass1ArtifactRestoreFailed:
    """⑦ lead.yml 工件恢复链三锚：pattern 下载（SHA pin）＋sort -V 取最新 attempt
    ＋零 marker 红。"""

    @_MARKER
    def test_pattern_download_with_sha_pin(self):
        """[现状锁] 恒走 pattern（任意 attempt 段，:706），download-artifact v8.0.2
        SHA pin（:704）。（B1 同批重锚：B1 回填块 +10 行，原 :694/:696；
        DAR-F-08 前科：install 步 +20 行，原 :674/:676。）"""
        lines = LEAD_YML.read_text(encoding="utf-8").splitlines()
        assert (
            "uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 "
            "# v8.0.2" == lines[703].strip()
        )
        assert "pattern: droid-review-debug-${{ github.run_id }}-lead*" == lines[705].strip()
        assert "path: pass1-staging" == lines[706].strip()

    @_MARKER
    def test_sort_v_latest_attempt_and_zero_marker_fail_closed(self):
        """[现状锁] deterministic 选择（:718 sort -V | tail -1）＋零 marker 红
        （:719-721 fail-closed）。（B1 同批重锚：原 :708-711。）"""
        lines = LEAD_YML.read_text(encoding="utf-8").splitlines()
        assert (
            'BEST_DIR="$(find pass1-staging -name review_candidates.json -print0 | '
            'xargs -0 -I{} dirname {} | sort -V | tail -1)"' == lines[717].strip()
        )
        assert (
            'if [ -z "$BEST_DIR" ] || [ ! -f "$BEST_DIR/review_candidates.json" ]; then'
            == lines[718].strip()
        )
        assert (
            "::error::pass-1 artifact (review_candidates.json) not found under any "
            "attempt name — fail-closed" in lines[719]
        )
        assert "exit 1" == lines[720].strip()


# ────────────────────────── ⑧ merge_base_unresolvable_pass2 ──────────────────────────


class TestCode8MergeBaseUnresolvablePass2:
    """⑧ pass2 fail-closed 段：sed 提取＋空值红＋exit 1＋workflow 侧第二道 unset
    源锚（本单只读断言，零触碰）。"""

    @pytest.fixture(scope="class")
    @classmethod
    def yml_lines(cls) -> list[str]:
        return LEAD_YML.read_text(encoding="utf-8").splitlines()

    @_MARKER
    def test_merge_base_sed_extract_and_empty_fail_closed(self, yml_lines):
        """[现状锁] MERGE_BASE 唯一真源=lead-env.log（sed 提取 :891）＋空值红
        （:893）＋exit 1（:894）。（B1 同批重锚：原 :871-874。）"""
        assert (
            "MERGE_BASE=\"$(sed -n 's/^MERGE_BASE=//p' lead-env.log | head -1 || true)\""
            == yml_lines[890].strip()
        )
        assert 'if [ -z "${MERGE_BASE:-}" ]; then' == yml_lines[891].strip()
        assert (
            "::error::validator cannot resolve MERGE_BASE (lead-env.log empty or "
            "missing) — fail-closed" in yml_lines[892]
        )
        assert "exit 1" == yml_lines[893].strip()

    @_MARKER
    def test_runtime_second_unset_guard_source_anchor(self, yml_lines):
        """[现状锁] 运行时冗余护栏第二道：显式 unset GITHUB_TOKEN GH_TOKEN（:898）
        紧邻 run_validator.sh 调用。（B1 同批重锚：原 :878-879。）"""
        assert "unset GITHUB_TOKEN GH_TOKEN" == yml_lines[897].strip()
        assert "bash engine/src/infra_core/engine/droid_review/run_validator.sh" == (
            yml_lines[898].strip()
        )


# ────────────────────────── 附加锁 A：CONTRACT_VIOLATION 单点置位 ──────────────────────────


class TestExtraLockAContractViolationSingleSite:
    """附加锁 A：CONTRACT_VIOLATION=1 恰各一处（stdout PYEOF 契约拒收出口，env
    前缀式随 classify 调用）——防置位面回流扩散。"""

    @_MARKER
    def test_contract_violation_set_exactly_once_per_shell(self):
        """[现状锁] run_lead.sh:499／run_validator.sh:500 各恰一处 CONTRACT_VIOLATION=1；
        lead 调用锚 :499-501（PYEOF heredoc 收口 :492 后）、validator :500-502（:493 后）。"""
        lead_lines = RUN_LEAD.read_text(encoding="utf-8").splitlines()
        validator_lines = RUN_VALIDATOR.read_text(encoding="utf-8").splitlines()
        assert sum(1 for ln in lead_lines if "CONTRACT_VIOLATION=1" in ln) == 1
        assert sum(1 for ln in validator_lines if "CONTRACT_VIOLATION=1" in ln) == 1
        assert "CONTRACT_VIOLATION=1 \\" == lead_lines[498].strip()
        assert "CONTRACT_VIOLATION=1 \\" == validator_lines[499].strip()
        # env 前缀式：置位与 SHARD_* 校准字段同行前缀、紧邻 classify 调用（刀4-M1 接线后实态）
        lead_call = "\n".join(lead_lines[498:501])
        validator_call = "\n".join(validator_lines[499:502])
        assert "SHARD_SOFT_TIMEOUT_SEC=" in lead_call
        assert "SHARD_MAX_TURNS=" in lead_call
        assert 'bash "$SCRIPT_DIR/classify_shard_failure.sh" "lead"' in lead_call
        assert "SHARD_SOFT_TIMEOUT_SEC=" in validator_call
        assert "SHARD_MAX_TURNS=" in validator_call
        assert 'bash "$SCRIPT_DIR/classify_shard_failure.sh" "validator"' in validator_call
        # 置位点恰为 PYEOF 契约拒收失败出口（fail-closed echo 之后）
        assert "::error::lead stdout is not a valid review_candidates payload" in (
            "\n".join(lead_lines[493:498])
        )
        assert "::error::validator stdout is not a valid review_validated payload" in (
            "\n".join(validator_lines[494:499])
        )


# ────────────────────────── 附加锁 B：classify v7 档位结构 ──────────────────────────


class TestExtraLockBClassifyV7TierStructure:
    """附加锁 B：classify_shard_failure.sh v7 档位结构——指纹表 elif 链档位去重
    恰 10 类；contract_validation 档锚；SHARD_* 唯一读取点（接线语义归刀4-M1，
    本单以 M1 合入后实态只锁「唯一读取点」现状）。"""

    @_MARKER
    def test_fingerprint_chain_exactly_ten_classes(self):
        """[现状锁] ERROR_CLASS 赋值行恰 11 行＝unclassified 兜底＋十档
        （soft_timeout/turn_limit/contract_validation/exit_137/model_not_allowed/
        model_unresolvable×2/silent_death/auth_401/rate_limit_429——model_unresolvable
        两指纹词合流同一档），去重后恰 10 类。"""
        lines = CLASSIFY.read_text(encoding="utf-8").splitlines()
        assigns = [ln.strip() for ln in lines if ln.lstrip().startswith('ERROR_CLASS="')]
        expected = {
            "unclassified",
            "soft_timeout",
            "turn_limit",
            "contract_validation",
            "exit_137",
            "model_not_allowed",
            "model_unresolvable",
            "auth_401",
            "rate_limit_429",
            "silent_death",
        }
        assert len(assigns) == 11
        assert {a[len('ERROR_CLASS="') : -1] for a in assigns} == expected

    @_MARKER
    def test_contract_validation_tier_anchor(self):
        """[现状锁] contract_validation 档锚（:123-128）：哨兵档之后、词指纹之前，
        仅信引擎显式置位信号（CONTRACT_VIOLATION=1）。"""
        lines = CLASSIFY.read_text(encoding="utf-8").splitlines()
        assert 'elif [ "${CONTRACT_VIOLATION:-}" = "1" ]; then' == lines[122].strip()
        assert 'ERROR_CLASS="contract_validation"' == lines[127].strip()
        anchor_comment = "\n".join(lines[123:127])
        assert "哨兵档之后、词指纹之前的" in anchor_comment
        assert "仅信引擎脚本在 stdout PYEOF 契约拒收失败出口显式置位的信号" in anchor_comment

    @_MARKER
    def test_shard_calibration_fields_single_read_site(self):
        """[现状锁] SHARD_* 校准字段唯一读取点（:161-162，M1 接线后缺省语义不变）；
        classify 调用位 env 前缀接线（lead 4 处／validator 5 处）只经调用位透传。"""
        lines = CLASSIFY.read_text(encoding="utf-8").splitlines()
        assert 'SOFT_TIMEOUT_SEC="${SHARD_SOFT_TIMEOUT_SEC:-2400}"' == lines[160].strip()
        assert 'MAX_TURNS_VAL="${SHARD_MAX_TURNS:-60}"' == lines[161].strip()
        lead_text = RUN_LEAD.read_text(encoding="utf-8")
        validator_text = RUN_VALIDATOR.read_text(encoding="utf-8")
        # 调用位 env 前缀（刀4-M1 待补⑤接线实态）：lead 4 处 / validator 5 处
        assert lead_text.count('SHARD_SOFT_TIMEOUT_SEC="${LEAD_SOFT_TIMEOUT_SEC:-2400}"') == 4
        assert lead_text.count('SHARD_MAX_TURNS="${LEAD_MAX_TURNS:-100}"') == 4
        assert (
            validator_text.count(
                'SHARD_SOFT_TIMEOUT_SEC="${LEAD_VALIDATOR_SOFT_TIMEOUT_SEC:-2000}"'
            )
            == 5
        )
        assert validator_text.count('SHARD_MAX_TURNS="${VALIDATOR_MAX_TURNS:-40}"') == 5
