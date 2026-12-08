"""Gate 0: coverage completeness invariant (engine repo).

Every git-tracked top-level entry of the repository must fall inside at least
one checker's scan domain. Entries outside every domain are "unowned" and must
be registered in the stock registry (substrate/gate0-exemptions.md, Gate 0
section) with an owner and an owning feature -- an unregistered unowned entry
fails this gate.

Scan-domain map (engine repo, charter round-3 item A3: substrate/ is owned by
the gate suite itself):

======================  ====================================================
entry                   scan domain
======================  ====================================================
.github/                actionlint + SHA-pinning/ci-structure/guard contracts
src/                    ruff + mypy --strict + pytest
tests/                  pytest
scripts/                shellcheck + mypy --strict
actions/                composite-action contracts + SHA pinning
docs/                   doc classification guard + documentation contract
substrate/              substrate gate suite (this suite's own domain)
.evolution/             evolution governance workflows (paths filter) + evolution tests
webhook-scripts/        REGISTERED exemption zone (pending boundary ruling)
cf/                     REGISTERED exemption zone (pending boundary ruling)
pyproject.toml          pytest/deptry config + version sync
uv.lock                 setup-venv pinned install surface
release-please-*.json   release/version sync contracts
runner-tools.toml       runner toolchain contract
README.md/CHANGELOG.md  documentation contract + repo_health_check
GOVERNANCE.md           documentation contract + governance constitution integrity tests
test_shell_guards.sh    shellcheck
LICENSE                 REGISTERED exemption (static legal text)
======================  ====================================================
"""

from __future__ import annotations

from gate_common import (
    REGISTRY_PATH,
    REPO_ROOT,
    _parse_entries,
    _parse_rows,
    _registry_lines,
    tracked_files,
)


def registry_entries_from_lines(lines: list[str], section_header: str) -> list[str]:
    """registry_entries 的行序列注入版（F-Q05：main 单次全文读取双消费）。"""
    return _parse_entries(lines, section_header)


def registry_rows_from_lines(lines: list[str], section_header: str) -> list[dict[str, str]]:
    """registry_rows 的行序列注入版（同上）。"""
    return _parse_rows(lines, section_header)


# Entries fully inside a checker's scan domain (see module docstring).
COVERED_ENTRIES = frozenset(
    {
        ".github",
        ".gitignore",
        "src",
        "tests",
        "scripts",
        "actions",
        "docs",
        "substrate",
        ".evolution",
        "pyproject.toml",
        "uv.lock",
        "release-please-config.json",
        ".release-please-manifest.json",
        "runner-tools.toml",
        "README.md",
        "CHANGELOG.md",
        "GOVERNANCE.md",
        "test_shell_guards.sh",
    }
)


def top_level_entries() -> set[str]:
    """All git-tracked top-level entries (dirs keep a trailing slash label)."""
    entries: set[str] = set()
    for path in tracked_files(REPO_ROOT):
        rel = path.relative_to(REPO_ROOT)
        first = rel.parts[0]
        entries.add(f"{first}/" if len(rel.parts) > 1 else first)
    return entries


def registry_row_problems(rows: list[dict[str, str]]) -> list[str]:
    """五列形校验（S4）：空列/缺列 = 红；feature 列 ``-`` = 合法显式占位。

    语义：``-``（及全 ``-`` 段）表示「该域无扫描域需要」（LICENSE 行实证），
    是显式合法占位；空串才是缺位。owner/reason 列无占位面——豁免 =
    登记 + owner + 归属 feature + 处置理由，任一缺位照红。
    """
    problems: list[str] = []
    for row in rows:
        entry = row["entry"]
        if not entry or set(entry) <= {"-"}:
            problems.append(f"zero-column row (empty Entry): {row}")
            continue
        if not row["owner"]:
            problems.append(f"missing Owner column: {entry}")
        if not row["feature"]:
            problems.append(f"missing 'Owning feature' column: {entry}")
        if not row["reason"]:
            problems.append(f"missing Reason column: {entry}")
    return problems


def zombie_registry_rows(rows: list[dict[str, str]], entries: set[str]) -> list[str]:
    """僵尸登记行检测（S4）：Entry 指向现网不存在条目 → 告警不翻红。

    登记表是豁免登记非安全边界：僵尸行从校验集中移除（不再参与
    registered 判定），以 ::warning:: 显式披露，退出码不受影响。
    尾斜杠归一化比较（登记 token 与 top-level label 同为 ``dir/`` 形）。
    """
    live = {e.rstrip("/") for e in entries}
    zombies: list[str] = []
    for row in rows:
        token = row["entry"].rstrip("/")
        if token and token not in live:
            zombies.append(row["entry"])
    return zombies


def main() -> int:
    if not REGISTRY_PATH.exists():
        print(f"FAIL: stock registry missing: {REGISTRY_PATH}")
        return 1

    entries = top_level_entries()
    unowned = sorted(e for e in entries if e.rstrip("/") not in COVERED_ENTRIES)
    # 显式传 repo_root=REPO_ROOT：绕开函数定义期默认参数（REPO_ROOT 在 def 时
    # 冻结，测试替换模块全局不生效——test_gate1_fail_closed 同款陷阱）。
    # F-Q05：登记表全文经 _registry_lines 单次读取共享给两消费函数（旧形态
    # main 内背靠背各读一遍全文）；entries/rows 走解析参数注入版本。
    registry_lines = _registry_lines(REPO_ROOT)
    registered = set(registry_entries_from_lines(registry_lines, "Gate 0"))
    rows = registry_rows_from_lines(registry_lines, "Gate 0")

    # 僵尸登记行（S4）：现网不存在的 Entry → 告警披露 + 移出校验集（不翻红）。
    zombies = zombie_registry_rows(rows, entries)
    for zombie in zombies:
        print(f"::warning::gate0: zombie registry row (entry absent from repo): {zombie}")
    if zombies:
        zombie_tokens = {z.rstrip("/") for z in zombies}
        registered = {tok for tok in registered if tok.rstrip("/") not in zombie_tokens}

    row_problems = registry_row_problems(rows)

    def is_registered(entry: str) -> bool:
        return entry in registered or entry.rstrip("/") in registered

    unregistered = [entry for entry in unowned if not is_registered(entry)]

    print("# Gate 0: Coverage Completeness (engine repo)")
    print(f"- tracked top-level entries: {len(entries)}")
    print(f"- inside a checker scan domain: {len(entries & COVERED_ENTRIES)}")
    print(f"- unowned: {len(unowned)} (registered: {len(unowned) - len(unregistered)})")
    if unowned:
        print("- unowned entries:")
        for entry in unowned:
            marker = "registered" if is_registered(entry) else "UNREGISTERED"
            print(f"  - {entry} [{marker}]")
    print(f"- registry: {REGISTRY_PATH}")
    print(f"- registry rows: {len(rows)} (zombie: {len(zombies)})")

    if unregistered:
        print("FAIL: unowned entries missing from the Gate 0 registry (owner + feature):")
        for entry in unregistered:
            print(f"  - {entry}")
        return 1
    if row_problems:
        print("FAIL: Gate 0 registry rows malformed (五列形：'-' 占位合法，空缺/缺列 = 红):")
        for problem in row_problems:
            print(f"  - {problem}")
        return 1
    print("PASS: every top-level entry is covered or registered (exemption = registration + owner)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
