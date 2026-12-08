"""OBS-F-01 施工桩（RUL-P8-C 第 4 项）：budget-guard /timing 并发骨架。

背景：actions-budget-guard.yml 逐 repo 循环里的逐 run 串行 /timing 抓取，
M2 OBS-F-01 改造为有界 worker 池并发（TIMING_POOL=8）＋按 SEQ 序号重组写
TSV。三桩（RUL-P8-C 第 4 项授权的三要素，零范围扩展）：

①金样：TSV 六字段行集行序逐字节不变（最硬不变量）——同 fixture 下与
  串行基线逐字节相等；行序 = repo 读取序 × run 读取序级联；延迟反转轮
  证明序来自 SEQ 重组键而非调度时序（防「碰巧稳定」）。
②字面锚：出现次数逐字面相等（次数级锁，比 in 更硬，防字面被复制出新
  副本或丢副本）。方案 A（RUL-P8-C 推荐口径）：次数锁＝改造后次数，双帧
  留痕——串行基线帧见本文件首提交（worker 函数抽取属「迁移」非「复制」，
  重试/缺口字面随体迁移，次数不变）；改造后帧随实现提交（父壳终态重算
  行为新增计数）。既有 test_budget_guard_recovery_close.py 全部存在性
  断言不受次数口径影响，零触碰。
③压测：受控伪随机延迟（fake gh 按 repo+run_id 查延迟表，/bin/sleep 注入
  0.01-0.08s）N=10 轮整步沙盒执行，每轮断言：TSV 逐字节＝金样、缺口注记
  文案逐字节（计数 3＋点名首现序）、-1 哨兵行数、2 次有界重试实际退避
  次数（sleep 日志）、mktemp 幸存面差分（PENDING_TSV 必须清理，R8）。

沙盒纪律：subprocess 真 bash 整步执行（非抽体解释执行）；PATH 注入三态
fake gh（timing 表命中→值 / 表 miss→exit 1 供有界重试 / gap run_id 恒败
——区别于既有先例「miss→printf 0」；本文件私有，既有两测试文件零触碰）
＋fake date 垫片（沿 TestThresholdGuard 先例）＋fake sleep 垫片（15s 退避
/1s 忙等零成本化，真实等待由受控延迟承载，退避次数经 SLEEP_LOG 观测）。
bash 3.2 兼容红线（禁关联数组/wait -n/mapfile——本机 /bin/bash 3.2.57
最保守环境证明，负面断言锁定）。零真网络、零真 gh、live 面不本机实跑。
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from tests.test_budget_guard_recovery_close import _run_script

pytestmark = pytest.mark.security

# ---------------------------------------------------------------------------
# 金样 fixture：3 承载仓 × 19 run（≥3 仓 × ≥5 run/仓 × ≥15 行达标），
# 覆盖面：success 行 / failure 行 / gap run（timing 双败→-1，仓尾/仓首/仓中
# 各 1，防「首个 run 先落行」类隐式时序假设）/ timing=0（self-hosted 形态）
# / 跨仓同 run_id（1102 在 infraro-core 与 workbot 各一行、计费值不同——
# 防按 run_id 单键归并的碰撞误归并，R2；SEQ 单仓内唯一天然免疫）。
# 行序＝repo 读取序 × run 读取序级联（GOLDEN_TSV 即按此序构建）。
# 时间线沿既有沙盒锚：WEEK_TS=1792000000 / MONTH_TS=1791000000，全部 run
# 落周窗＋月窗（月累计 12 min < 2400 早警线、周总计 12 min < 20000、单仓
# ≤7 min < 2000、失败率 ≤20% < 30%——零违规走恢复分支，rc=0）。
# ---------------------------------------------------------------------------
REPOS_UNDER_TEST = ("infraro-core", "webhook", "workbot")

GAP_RUN_IDS = ("9001", "9002", "9003")

# (repo, run_id, conclusion, wall_seconds, created_epoch, billed_ms|None=None→gap)
RUNS_ROWS: tuple[tuple[str, str, str, str, str, str | None], ...] = (
    ("infraro-core", "1101", "success", "3661", "1792000601", "60000"),
    ("infraro-core", "1102", "failure", "120", "1792000602", "0"),
    ("infraro-core", "1103", "success", "61", "1792000603", "120000"),
    ("infraro-core", "1104", "success", "7200", "1792000604", "45000"),
    ("infraro-core", "1105", "success", "30", "1792000605", "30000"),
    ("infraro-core", "1106", "success", "15", "1792000606", "90000"),
    ("infraro-core", "1107", "success", "480", "1792000607", "12000"),
    ("infraro-core", "1108", "success", "95", "1792000608", "66000"),
    ("infraro-core", "9001", "success", "10", "1792000609", None),  # gap（仓尾）
    ("webhook", "9002", "success", "5", "1792000611", None),  # gap（仓首）
    ("webhook", "1201", "success", "45", "1792000612", "45000"),
    ("webhook", "1202", "success", "0", "1792000613", "0"),
    ("webhook", "1203", "failure", "15", "1792000614", "15000"),
    ("webhook", "1204", "success", "75", "1792000615", "75000"),
    ("workbot", "1301", "success", "60", "1792000621", "60000"),
    ("workbot", "1302", "success", "50", "1792000622", "55000"),
    ("workbot", "9003", "failure", "8", "1792000623", None),  # gap（仓中）
    ("workbot", "1102", "success", "20", "1792000624", "7000"),  # 跨仓同 run_id 碰撞组
    ("workbot", "1304", "success", "40", "1792000625", "40000"),
)

# 金样：六字段 TSV 字节帧（行序＝RUNS_ROWS 级联序；gap 行计费列 -1 哨兵）
GOLDEN_TSV = "".join(
    f"{repo}\t{run_id}\t{conclusion}\t{wall}\t{billed if billed is not None else '-1'}\t{created}\n"
    for (repo, run_id, conclusion, wall, created, billed) in RUNS_ROWS
)

# 受控伪随机延迟表（repo, run_id)→秒：值与读取序无关（仓内首慢尾快），
# 延迟反转轮取 0.09-d 对调（快慢互换）——若序来自调度时序则反转轮必漂移。
DELAY_MAP: dict[tuple[str, str], str] = {
    ("infraro-core", "1101"): "0.08",
    ("infraro-core", "1102"): "0.07",
    ("infraro-core", "1103"): "0.06",
    ("infraro-core", "1104"): "0.05",
    ("infraro-core", "1105"): "0.04",
    ("infraro-core", "1106"): "0.03",
    ("infraro-core", "1107"): "0.02",
    ("infraro-core", "1108"): "0.01",
    ("infraro-core", "9001"): "0.05",
    ("webhook", "9002"): "0.06",
    ("webhook", "1201"): "0.02",
    ("webhook", "1202"): "0.07",
    ("webhook", "1203"): "0.01",
    ("webhook", "1204"): "0.08",
    ("workbot", "1301"): "0.03",
    ("workbot", "1302"): "0.05",
    ("workbot", "9003"): "0.01",
    ("workbot", "1102"): "0.08",
    ("workbot", "1304"): "0.02",
}

# 25 仓全集（与 workflow REPOS 清单同源，沿 TestThresholdGuard 先例）：
# 非承载仓 runs 文件为空（可达但零 run，保可达率门槛 25/25 ≥ 0.5 通过）。
ALL_REPOS = (
    "infraro-core",
    "infraro",
    "webhook",
    "workbot",
    "tiku",
    "jiaoxue",
    "wangguan",
    "cloudflare-12-work-1",
    "linear-dashboard",
    "youzy",
    "gateway-admin",
    "cf-registry",
    "global-kb",
    "cf-pages-site",
    "MyProject",
    "github",
    "go-to-cj",
    "DigitalPlat-Domains-auto-renew",
    "Service-Map",
    "oed-doc",
    "TwinAnchor",
    "Openclaw",
    "e2v",
    "pass-env",
    "meskills",
)

# ---------------------------------------------------------------------------
# 桩②字面锚次数表（方案 A 双帧留痕）。当前值＝改造后帧（2026-12-04
# script.count 逐字面机械计量）：重试/缺口字面随体迁移入 run_timing_fetch
# （迁移非复制），纯增量仅两处跨批累加行（赋值 LHS+RHS 各 1 次纯计数，
# +2/+2）；其余七字面次数与串行基线逐字面相等。
#   改造后：BILLED_MS=-1=2 / for attempt in 1 2=1 / sleep 15=2 /
#           TIMING_FETCH_FAILED=8（基线 6＋累加行 2）/
#           TIMING_GAP_REPOS=7（基线 5＝init1+case3+note1，case 随体迁移
#           保持 3＋累加行 2）
#   串行基线帧（script.count 同法计量，745c72d 时点）：BILLED_MS=-1=2 /
#   for attempt=1 / sleep 15=2 / TIMING_FETCH_FAILED=6（递增行单行 2 次）/
#   TIMING_GAP_REPOS=5 / 其余逐面 1（桩件首提交保留在案）。
# 既有 test_budget_guard_recovery_close.py 全部存在性断言不受次数口径影响。
# ---------------------------------------------------------------------------
EXPECTED_COUNTS: dict[str, int] = {
    "BILLED_MS=-1": 2,
    "for attempt in 1 2": 1,
    "sleep 15": 2,
    "TIMING_FETCH_FAILED": 8,
    "TIMING_GAP_REPOS": 7,
    "[.billable[].total_ms] | add // 0": 1,
    "/actions/runs/${run_id}/timing": 1,
    "TIMING_FETCH_FAILED=$((TIMING_FETCH_FAILED + 1))": 1,
    "if ($5>=0) b[$1]+=$5; else g[$1]++": 1,
}

# 并发骨架存在性锁（防并发骨架被静默拆除的回归面；施工前红＝红绿链红帧）
CONCURRENCY_SKELETON_LITERALS = (
    "run_timing_fetch",
    "jobs -rp",
    "TIMING_POOL=8",
    "PENDING_TSV",
    "sort -t$'\\t' -k1,1n",
    "cut -f2-",
)

# bash 3.2 兼容红线（禁 bash≥4 特性；两端一致性——负面断言锁定）
BASH32_BANNED_LITERALS = ("declare -A", "wait -n", "mapfile", "xargs -P")


# ---------------------------------------------------------------------------
# 沙盒垫片（本文件私有；既有 test_budget_guard_recovery_close.py 零触碰）
# ---------------------------------------------------------------------------
_FAKE_GH = """\
#!/usr/bin/env bash
# OBS-F-01 桩用三态 fake gh：①timing 表命中→值；②表 miss→exit 1（喂
# 2 次有界重试路径）；③GAP_RUN_IDS 命中→恒 exit 1。区别于既有先例的
# 「表 miss→printf 0」。延迟表 delay.tsv（repo/run_id/秒）经 /bin/sleep
# 注入受控时延（绝对路径绕开 fake sleep 垫片）。issue 命令族 exit 0
# （list 无输出→恢复分支 no-op；与既有沙盒先例同构）。零真网络。
dir="$(dirname "$0")"
args=" $* "
case "$args" in
  *" issue "*)
    case "$args" in *" issue list "*) : ;; *) printf "https://fake-issue/1\\n" ;; esac
    exit 0;;
esac
repo=""
rid=""
for a in "$@"; do
  case "$a" in
    repos/hdot123/*/actions/runs/*/timing)
      rid="${a%/*}"; rid="${rid##*/}"; repo="${a#repos/hdot123/}"; repo="${repo%%/*}";;
    repos/hdot123/*) repo="${a#repos/hdot123/}"; repo="${repo%%/*}";;
  esac
done
if [ -n "$repo" ] && [ -s "$dir/delay.tsv" ]; then
  d=$(awk -F'\\t' -v r="$repo" -v i="$rid" '$1==r && $2==i{print $3}' "$dir/delay.tsv")
  [ -n "$d" ] && /bin/sleep "$d"
fi
if printf '%s\\n' "$@" | grep -q '/timing'; then
  case " ${GAP_RUN_IDS:-} " in *" $rid "*) exit 1;; esac
  if awk -F'\\t' -v r="$repo" -v i="$rid" '$1==r && $2==i{print $3; found=1} END{exit found?0:1}' \\
      "$dir/timing.tsv"; then
    exit 0
  fi
  exit 1
fi
if printf '%s\\n' "$@" | grep -q 'actions/runs'; then
  [ -f "$dir/runs_${repo}.tsv" ] || exit 1
  since=""
  for a in "$@"; do case "$a" in created=*) since="${a#created=}";; esac; done
  ts=$(date -u -d "${since#>=}" +%s 2>/dev/null || echo 0)
  awk -F'\\t' -v t="$ts" '$4>=t' "$dir/runs_${repo}.tsv"
  exit 0
fi
exit 0
"""

_FAKE_DATE = """\
#!/usr/bin/env bash
# OBS-F-01 桩用 fake date（沿 TestThresholdGuard 垫片形态，day=19 时间线）。
args="$*"
case "$args" in
  *"+%d") echo "19"; exit 0;;
  *"-d -18 days"*) echo "2026-11-01"; exit 0;;
  *"-d -7 days"*|*"-d -${WINDOW_DAYS} days"*|*"-d -1 day"*|*"-d -0 day"*) echo "2026-11-12"; exit 0;;
  *"-d 2026-11-01"*) echo "1791000000"; exit 0;;
  *"-d 2026-11-12"*) echo "1792000000"; exit 0;;
  *"+%s"*) echo "1792000000"; exit 0;;
  *"+%Y-%m-%d") echo "2026-11-19"; exit 0;;
esac
echo "2026-11-19"
"""

# mktemp 落点观测口径（R8 幸存面差分用）：macOS BSD mktemp 不读 TMPDIR
# （当轮实测：TMPDIR 指向观测目录时 mktemp 仍落 /var/folders/.../T——BSD
# mktemp 需要 -p/-t 显式指定），故沙盒 PATH 垫片 mktemp：TMPDIR 在位时
# 透传 -p（落观测目录），无 -p 参数形态兜底（live Linux coreutils mktemp
# 首选 TMPDIR，垫片透传零语义变化）。观测目录也落 PENDING_TSV 的 R8 断言面。
_OBS_FAKE_MKTEMP = """\
#!/usr/bin/env bash
# OBS-F-01 桩用 mktemp 垫片：TMPDIR 在位时透传 -p（BSD mktemp 不读 TMPDIR，
# 当轮实测帧在案），使 TSV/PENDING_TSV 落观测目录供幸存面差分（R8）。
args=()
for a in "$@"; do
  case "$a" in
    -*) : ;;
    *) [ -z "${TMPDIR:-}" ] && args+=("$a") ;;
  esac
done
if [ -n "${TMPDIR:-}" ]; then
  exec /usr/bin/mktemp -p "$TMPDIR" "${args[@]+"${args[@]}"}"
fi
exec /usr/bin/mktemp "${args[@]+"${args[@]}"}"
"""

_FAKE_SLEEP = """\
#!/usr/bin/env bash
# OBS-F-01 桩用 fake sleep：时长记入 SLEEP_LOG（2 次有界重试观测面）。
# 15s 退避零化（真实等待由 fake gh 受控延迟承载）；忙等 sleep 1 用 2ms
# 近似（零化会退化成热自旋与 worker 抢 CPU——当轮实测并发轮抖动根因，
# 垫片保真度修正；live 面真睡 1s，2ms 近似保持轮询语义且不烧 CPU）。
[ -n "${SLEEP_LOG:-}" ] && printf '%s\\n' "$*" >> "${SLEEP_LOG}"
case "$*" in
  15) exit 0;;
  *) /bin/sleep 0.002 2>/dev/null || true;;
esac
exit 0
"""


def _build_sandbox(workdir: Path, delays: dict[tuple[str, str], str] | None) -> tuple[Path, Path]:
    """搭建沙盒：bin/ 垫片＋数据文件，tmp/ 作 TMPDIR（mktemp 幸存面观测）。"""
    sandbox = workdir / "bin"
    sandbox.mkdir(parents=True, exist_ok=True)
    tmpdir = workdir / "tmp"
    tmpdir.mkdir(parents=True, exist_ok=True)

    # runs 数据文件（列 = run_id/conclusion/wall_seconds/created_epoch，
    # 对应真实 gh --jq @tsv 四列；文件内行序＝run 读取序）；非承载仓空文件
    # ＝可达但零 run（可达率门槛 25/25）。
    for repo in ALL_REPOS:
        rows = [r for r in RUNS_ROWS if r[0] == repo]
        (sandbox / f"runs_{repo}.tsv").write_text(
            "".join(f"{rid}\t{c}\t{ws}\t{cr}\n" for (_r, rid, c, ws, cr, _ms) in rows),
            encoding="utf-8",
        )
    # timing 表（三态 fake gh 用）：列 = repo/run_id/billed_ms；gap run 不入表
    (sandbox / "timing.tsv").write_text(
        "".join(
            f"{repo}\t{run_id}\t{billed}\n"
            for (repo, run_id, _c, _ws, _cr, billed) in RUNS_ROWS
            if billed is not None
        ),
        encoding="utf-8",
    )
    # 延迟表（压测/反转轮用）：列 = repo/run_id/秒
    delay_path = sandbox / "delay.tsv"
    if delays:
        delay_path.write_text(
            "".join(f"{r}\t{i}\t{d}\n" for (r, i), d in delays.items()),
            encoding="utf-8",
        )
    else:
        delay_path.write_text("", encoding="utf-8")

    for name, content in (
        ("gh", _FAKE_GH),
        ("date", _FAKE_DATE),
        ("sleep", _FAKE_SLEEP),
        ("mktemp", _OBS_FAKE_MKTEMP),
    ):
        shim = sandbox / name
        shim.write_text(content, encoding="utf-8")
        shim.chmod(0o755)
    return sandbox, tmpdir


def _run_sandbox(
    workdir: Path, delays: dict[tuple[str, str], str] | None = DELAY_MAP
) -> tuple[subprocess.CompletedProcess[str], Path]:
    """整步沙盒执行 run 脚本：真 bash＋PATH 注入三态垫片（零真网络）。"""
    sandbox, tmpdir = _build_sandbox(workdir, delays)
    summary = workdir / "summary.md"
    proc = subprocess.run(
        ["bash", "-c", _run_script()],
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "PATH": f"{sandbox}:{os.environ['PATH']}",
            "GITHUB_STEP_SUMMARY": str(summary),
            "HOME": str(workdir),
            "WINDOW_DAYS": "7",
            "TMPDIR": str(tmpdir),
            "SLEEP_LOG": str(workdir / "sleep.log"),
            "GAP_RUN_IDS": " ".join(GAP_RUN_IDS),
        },
        timeout=120,
    )
    return proc, tmpdir


def _extract_tsv_bytes(tmpdir: Path) -> str:
    """从沙盒 TMPDIR 幸存 mktemp 文件中识别 TSV 并原样返回字节帧。

    现树 TSV/AGG/MONTH_AGG 均不 rm（幸存）；TSV 唯一具备「19 行×5 tab」
    形态（AGG 3 行、MONTH_AGG 1 行、sleep 日志在 tmpdir 外）。字节直比
    不做 parse 再比较——parse 会掩盖行序漂移。并发实现的 PENDING_TSV
    （7 列×6 tab）即使泄漏也不入候选，由幸存面差分断言（R8）单独拦截。
    """
    candidates: list[str] = []
    for path in sorted(tmpdir.iterdir()):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        if len(lines) == len(RUNS_ROWS) and all(line.count("\t") == 5 for line in lines):
            candidates.append(text)
    assert len(candidates) == 1, (
        f"TSV 识别歧义/缺席（tmpdir={sorted(p.name for p in tmpdir.iterdir())}）"
    )
    return candidates[0]


def _assert_frame_invariants(proc: subprocess.CompletedProcess[str], tmpdir: Path, tag: str) -> str:
    """单轮公共断言：rc/金样字节/缺口注记文案/-1 哨兵行数/幸存面差分（R8）。"""
    combined = proc.stdout + proc.stderr
    assert proc.returncode == 0, f"{tag}: rc={proc.returncode}，stderr={proc.stderr[-800:]}"
    tsv = _extract_tsv_bytes(tmpdir)
    assert tsv == GOLDEN_TSV, f"{tag}: TSV 六字段行集行序字节漂移（最硬不变量破）"
    # 缺口语义外显面（R1：父壳终态重算必须复现串行计数与首现序点名）
    assert "Timing API fetch failed for 3 runs" in combined, f"{tag}: 缺口计数文案漂移"
    assert "billed minutes missing (gap) for infraro-core webhook workbot" in combined, (
        f"{tag}: gap 仓点名串漂移（首现序=repo 读取序）"
    )
    assert "UNDER-ESTIMATED" in combined, f"{tag}: 低估计费文案漂移"
    # -1 哨兵行数＝gap run 数（字节断言已锁全集，此处 parse 面兜底）
    gap_rows = [ln for ln in tsv.splitlines() if ln.split("\t")[4] == "-1"]
    assert len(gap_rows) == 3, f"{tag}: -1 哨兵行数漂移（实得 {len(gap_rows)}）"
    # mktemp 幸存面差分（R8）：TSV/AGG/MONTH_AGG 三件既定幸存（现树即不 rm），
    # 并发新增 PENDING_TSV 必须 wait 后清理——出现第 4 件即泄漏即红
    leftovers = sorted(p.name for p in tmpdir.iterdir())
    assert len(leftovers) == 3, f"{tag}: mktemp 幸存面差分（PENDING_TSV 泄漏?）：{leftovers}"
    return tsv


class TestTsvGoldenRowSetRowOrder:
    """桩①：TSV 六字段行集行序金样＋延迟反转轮（序源＝SEQ 重组键证明）。"""

    def test_tsv_bytes_equal_golden(self, tmp_path: Path) -> None:
        """同 fixture 下整步产出 TSV 逐字节＝金样（行集＋行序，串行基线帧）。"""
        workdir = tmp_path / "golden"
        workdir.mkdir()
        started = time.perf_counter()
        proc, tmpdir = _run_sandbox(workdir)
        elapsed = time.perf_counter() - started
        _assert_frame_invariants(proc, tmpdir, f"golden({elapsed:.3f}s)")
        print(f"[wall-frame] golden round elapsed={elapsed:.3f}s")

    def test_row_order_survives_delay_reversal(self, tmp_path: Path) -> None:
        """延迟反转轮（快慢对调）：行序仍逐字节＝金样——序来自重组键非调度时序。"""
        workdir = tmp_path / "reversal"
        workdir.mkdir()
        reversed_map = {key: f"{0.09 - float(v):.2f}" for key, v in DELAY_MAP.items()}
        started = time.perf_counter()
        proc, tmpdir = _run_sandbox(workdir, delays=reversed_map)
        elapsed = time.perf_counter() - started
        _assert_frame_invariants(proc, tmpdir, f"reversal({elapsed:.3f}s)")
        print(f"[wall-frame] reversal round elapsed={elapsed:.3f}s")


class TestLiteralAnchorCounts:
    """桩②：字面锚次数级锁（方案 A：改造后次数双帧留痕）＋骨架/红线锁。"""

    def test_literal_count_table(self) -> None:
        """§2.3 字面全集出现次数逐字面相等（次数级，比 in 更硬）。"""
        script = _run_script()
        for literal, want in EXPECTED_COUNTS.items():
            got = script.count(literal)
            assert got == want, f"字面锚次数漂移：{literal!r} 期望 {want}，实得 {got}"

    def test_concurrency_skeleton_in_place(self) -> None:
        """并发骨架存在性锁（SEQ 入队/jobs -rp 限流/POOL 常量/重组剥序）。

        施工前现树（串行）本用例红＝红绿链红帧；实现后绿并持续锁住骨架
        不被静默拆除。
        """
        script = _run_script()
        for literal in CONCURRENCY_SKELETON_LITERALS:
            assert literal in script, f"并发骨架字面缺席：{literal!r}"

    def test_bash32_redline_no_bash4_features(self) -> None:
        """bash 3.2 兼容红线：禁关联数组/wait -n/mapfile/xargs -P（负面锁）。"""
        script = _run_script()
        for banned in BASH32_BANNED_LITERALS:
            assert banned not in script, f"bash≥4 特性混入（3.2 兼容红线）：{banned!r}"


class TestGapSemanticsStress:
    """桩③：缺口语义 N=10 轮压测（受控伪随机延迟，10/10 全过才算绿）。"""

    def test_gap_semantics_stable_across_10_rounds(self, tmp_path: Path) -> None:
        """10 轮整步连跑：每轮金样字节/缺口注记/哨兵行数/重试退避次数零漂移。"""
        rounds_elapsed: list[float] = []
        for round_no in range(1, 11):
            workdir = tmp_path / f"round-{round_no:02d}"
            workdir.mkdir()
            started = time.perf_counter()
            proc, tmpdir = _run_sandbox(workdir)
            elapsed = time.perf_counter() - started
            rounds_elapsed.append(elapsed)
            _assert_frame_invariants(proc, tmpdir, f"round-{round_no:02d}({elapsed:.3f}s)")
            # 2 次有界重试的运行时证据：3 个 gap run × 每个恰 1 次退避
            # （attempt=1 败→sleep 15；attempt=2 败→落 -1 不再退避）
            sleep_log = (workdir / "sleep.log").read_text(encoding="utf-8").split()
            assert sleep_log.count("15") == 3, (
                f"round-{round_no:02d}: 有界重试退避次数漂移（期望 3，实得"
                f" {sleep_log.count('15')}，全日志={sleep_log}）"
            )
        print(
            f"[wall-frame] stress 10 rounds: total={sum(rounds_elapsed):.3f}s "
            f"per-round={['%.3f' % e for e in rounds_elapsed]}"
        )
