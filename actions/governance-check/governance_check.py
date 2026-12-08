#!/usr/bin/env python3
"""治理自检：受保护路径的修改权限检查（权威正本）

infra-core 自身的 governance 门禁（workflow 名 `Evolution Governance`）的
核心逻辑。fail-closed：无法判定时拒绝，绝不静默放行。

本文件与 actions/governance-check/governance_check.py 构成字节孪生双载体
（mirrors.toml 登记，TestGovernanceActionByteTwin 字节锁）：action 侧是
自包含分发副本（composite action 在 caller 仓运行，不能假设 infra-core
包已安装），本文件是权威正本。改动判定逻辑必须双侧逐字节同步并经
`python -m infra_core.governance` 行为回归（判定表测试与双向 dry-run）。

设计约束（VAL-SCAF-006）：
- 路径感知：只有当 PR 实际改动受保护路径时才要求 owner 身份
- 参数化：owner-login 与 protected-patterns 由调用方传入
- 可 dry-run：本地以 changed-files 列表 + author 参数即可验证判定表
"""

from __future__ import annotations

import argparse
import fnmatch
import sys

DEFAULT_OWNER_LOGIN = "hdot123"
DEFAULT_PROTECTED_PATTERNS = (
    ".evolution/**",
    ".github/workflows/**",
    "src/infra_core/engine/**",
    "webhook-scripts/**",
    "docs/specs/**",
    "scripts/check_module_wall.py",
    "evidence/step4-api-wall/closeout/gen-crosswalk-table.py",
)

EXIT_ALLOW = 0
EXIT_DENY = 1
EXIT_ERROR = 2


def _match_any(path: str, patterns: tuple[str, ...]) -> list[str]:
    """返回与 path 匹配的模式列表（目录模式覆盖目录条目本身）"""
    matched: list[str] = []
    for pattern in patterns:
        if fnmatch.fnmatch(path, pattern):
            matched.append(pattern)
            continue
        prefix = pattern.split("/**", 1)[0]
        if prefix and (path == prefix or path.startswith(prefix + "/")):
            matched.append(pattern)
    return matched


def check_governance(
    changed_files: list[str],
    pr_author: str,
    owner_login: str = DEFAULT_OWNER_LOGIN,
    protected_patterns: tuple[str, ...] | list[str] = DEFAULT_PROTECTED_PATTERNS,
) -> tuple[bool, str]:
    """返回 (allowed, reason)。判定表 fail-closed：

    - author 未知（空）→ 拒绝（无法认证身份）
    - 未触碰受保护路径 → 放行（与作者无关）
    - 触碰受保护路径 + author == owner → 放行
    - 触碰受保护路径 + author != owner → 拒绝
    """
    patterns = tuple(protected_patterns)

    if not pr_author:
        return False, "PR 作者身份未知（fail-closed 拒绝）"

    matched_patterns: set[str] = set()
    touched: list[str] = []
    for path in changed_files:
        hits = _match_any(path, patterns)
        if hits:
            matched_patterns.update(hits)
            touched.append(path)

    if not touched:
        return True, "未触碰受保护路径，放行"

    if pr_author == owner_login:
        return True, f"owner（{owner_login}）修改受保护路径，放行"

    return (
        False,
        f"非 owner（{pr_author}）修改受保护路径，只有 {owner_login} 可以修改："
        + ", ".join(sorted(matched_patterns)),
    )


def _parse_patterns(raw: str) -> tuple[str, ...]:
    """解析逗号分隔的模式串（composite action input 形态）"""
    return tuple(p.strip() for p in raw.split(",") if p.strip())


def main(argv: list[str] | None = None) -> int:
    """CLI 入口：供 workflow 与本地 dry-run 复用

    用法：
        python -m infra_core.governance \
            --author <login> [--owner <login>] [--patterns <逗号分隔模式>] \
            [--files <路径>]... [--files-from <文件，每行一个路径>]

    退出码：0 放行 / 1 拒绝 / 2 用法或输入错误
    """
    parser = argparse.ArgumentParser(
        prog="governance-check",
        description="治理自检：受保护路径修改权限判定（fail-closed）",
    )
    parser.add_argument("--author", required=True, help="PR 作者 login")
    parser.add_argument("--owner", default=DEFAULT_OWNER_LOGIN, help="owner login（默认 hdot123）")
    parser.add_argument(
        "--patterns",
        default=",".join(DEFAULT_PROTECTED_PATTERNS),
        help="受保护路径模式（逗号分隔，fnmatch 语法）",
    )
    parser.add_argument(
        "--files",
        action="append",
        default=[],
        help="变更文件路径（可重复传入）",
    )
    parser.add_argument(
        "--files-from",
        dest="files_from",
        help="从文件读取变更路径（每行一个，忽略空行；'-' 表示 stdin）",
    )
    args = parser.parse_args(argv)

    files: list[str] = list(args.files)
    if args.files_from:
        try:
            if args.files_from == "-":
                files.extend(line.strip() for line in sys.stdin if line.strip())
            else:
                with open(args.files_from, encoding="utf-8") as fh:
                    files.extend(line.strip() for line in fh if line.strip())
        except OSError as exc:
            print(f"错误：无法读取变更文件列表：{exc}", file=sys.stderr)
            return EXIT_ERROR

    # G01: parse patterns once per invocation (two consumers below).
    patterns = _parse_patterns(args.patterns)
    if touched := [p for p in files if _match_any(p, patterns)]:
        print(f"受保护路径变更：{', '.join(touched)}")

    allowed, reason = check_governance(
        changed_files=files,
        pr_author=args.author,
        owner_login=args.owner,
        protected_patterns=patterns,
    )
    print(("✓ " if allowed else "❌ ") + reason)
    return EXIT_ALLOW if allowed else EXIT_DENY


if __name__ == "__main__":
    sys.exit(main())
