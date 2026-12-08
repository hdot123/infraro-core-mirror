# 10 号件——正向 P0：CLI 面探针 transcript（VAL-M4-001）

date: 2026-11-26T01:37:59Z（generated_at 来自报告载荷，`date -u` 同窗口）
探针树 main@dca6d4f。隔离帧 cwd=/tmp/m4-probes/x1；`--repo-root` 指向仓库本尊。

== infra-cli --help（argparse 面，零引擎加载）==
（子命令列表：scan/audit/version-sweep/venv 等在册；audit 为占位——本批未选，mission 已知陷阱）
CLIHELP-EXIT=0

== infra-cli scan --help ==
  --repo-root REPO_ROOT
                        目标仓库路径（默认当前目录）
  --report-only         只读模式，不创建 issue
  --output OUTPUT       输出报告路径
SCANHELP-EXIT=0

== infra-cli scan --repo-root /Users/[USER]/infraro-core --report-only ==
[evolution] Disabled audit tools: daily_kb_audit, error_patterns, evolution_self_audit, consistency_check, validate_project
[evolution] Warning: code_hygiene_audit timed out after 300s
[evolution] Warning: 1/2 adapter(s) failed, results may be incomplete
[evolution] Suppressed 1 findings by suppress.json
{
  "generated_at": "2026-11-26T01:37:59.451339+00:00",
  "findings": [ ...2 项（suppress 后残留），结构完整 ...
  ],
  "tool_status": {
    "audit_layout": "ok",
    "code_hygiene_audit": "failed"
  }
}
SCAN-EXIT=0

判读：
- CLI 子命令合法调用全通（--help ×2＋scan --report-only exit 0）。
- code_hygiene_audit "failed"＝内部 300s 超时的已知现象（mission AGENTS/服务口径预声明：退出码仍 0，不作为门禁依赖）；非本批引入。
- --report-only 零写面：无 ensure_labels／无 history 写／无 issue 创建（evolution_scanner.py:1958 分支 sys.exit(0) 先于一切写路径）；tick tracker 内存态。
- 同版本：venv editable infraro-core 0.34.0（importlib.metadata 实测）＝pyproject 真源口径。

== 仓内 api 符号 import 面（thin 委托壳 CLI 姿态）==
`/venv/python scripts/droid_review/publish_findings.py --help`
PUBCLI-EXIT=0（argparse 正常打印 usage：--baseline/--from via gh api contents 等参数面）

委托链锚：scripts/droid_review/publish_findings.py（14 行转发壳）→ infra_core.engine.droid_review.publish_findings（权威实现）→ actions/droid-review-aggregate/publish_findings.py 字节孪生 sha256 e1450db5…（本批重算与 M3 71 号件同源口径）。
