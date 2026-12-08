"""MERGE-F-05/F-09 特征化锁面（RUL-P8-C 重开授权；批 3 §A3/A4 方案落地）。

- MERGE-F-05：board-sync detect/selfheal 双触发面 heredoc 抽体等价——
  金样矩阵 ≥6 组输入下两执行体输出逐字节相等（现树态先证同构，红即方案
  出局）＋真实差异行白名单（差异只能来自注释/步骤 env 面）＋board-sync
  契约同集（test_board_sync_workflow 全集续绿）。
- MERGE-F-09：双 O(n²) 归因环预聚合——归因金样矩阵 ≥8 组（含同刻并列
  「首最小」敏感组、时窗边界 ±1s 组）＋比较计数桩（修前 O(P×R×T) 逐对
  扫描帧 → 施工后窗口判定计数严格下降、归因结论零变化）＋双块同步锁。
- 勘误口径（m1-batch3 修复批 2026-12-04）：体窗 151/155、双块 diff 24、
  文件总行 2083——行号/窗口引用一律当轮重测，不转抄旧值。
- 冻结面：合并判定语义（success-only、lane/neutral/cancelled 三态）、
  判词面契约、取数面（gh 形制）零变化；金样逐字节锁定。
- 时间冻结：金样经 sys.modules["datetime"] shim 冻结 now（测试面控制，
  生产代码零变化）——两路执行体同帧可比；金样捕获环境变量
  ``MERGE_F05F09_GOLD_CAPTURE`` 指向输出路径（显式动作才刷新金样）。
"""

from __future__ import annotations

import ast
import difflib
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.script_module_helpers import load_script_module
from tests.test_board_sync_workflow import _heredoc, _run_heredoc, _step

REPO_ROOT = Path(__file__).resolve().parent.parent
BOARD_SYNC_SCRIPT = REPO_ROOT / "scripts" / "board_sync_parse.py"
GOLD_CAPTURE_ENV = "MERGE_F05F09_GOLD_CAPTURE"

_MODULE_NAME = "board_sync_parse_under_test"

_GATES3 = ("quality-gate", "substrate-gate-suite", "droid-review")
_FROZEN_NOW = datetime(2026, 11, 13, 9, 30, 0, tzinfo=timezone.utc)
_FROZEN_NOW_ISO = "2026-11-13T09:30:00Z"
_THRESHOLD = 3600
_TIP_SHA = "cafe" * 20  # main-tip 形态假 sha（不与任何 fixture pr sha 相交）

# 冻结 now 的 datetime shim（前置注入 stdin 程序头；生产代码零变化）。
# 注意：strptime 内部（Lib/_strptime 链）会访问 owning module 的 date/time
# 等属性——shim 必须镜像真实 datetime 模块全部公开名（只覆写 datetime 类
# 为冻结子类），否则 _parse_t 静默吞 AttributeError 全链解析失效。
_FROZEN_TIME_PRELUDE = """\
import sys, types
import datetime as _real
from datetime import datetime as _D, timedelta as _TD, timezone as _TZ

class _FrozenDateTime(_D):
    @classmethod
    def now(cls, tz=None):
        base = _D(2026, 11, 13, 9, 30, 0, tzinfo=_TZ.utc)
        return base if tz is None else base.astimezone(tz)

_shim = types.ModuleType("datetime")
for _name in dir(_real):
    if not _name.startswith("_"):
        setattr(_shim, _name, getattr(_real, _name))
_shim.datetime = _FrozenDateTime
sys.modules["datetime"] = _shim
"""

# gh 桩：按 head sha 查 GH_RUNS_BY_SHA_FILE 映射返回 check-runs JSON
# （零网络；未命中回 default）。
_GH_STUB = """#!/usr/bin/env python3
import json, os, sys
table = json.load(open(os.environ["GH_RUNS_BY_SHA_FILE"], encoding="utf-8"))
target = sys.argv[2] if len(sys.argv) > 2 else ""
sha = target.split("commits/", 1)[1].split("/", 1)[0] if "commits/" in target else ""
print(table.get(sha, table.get("default", "[]")))
"""

# 金样（捕获后固化的逐字节帧）：{case_id: {"stdout": ..., "ticket": ...}}。
# ticket 为空串表示零信号帧（步内 sys.exit(0)，不落 /tmp/selfheal-ticket.json）。
GOLD: dict[str, dict[str, str]] = {
    "c01-zero-red": {
        "stdout": '{"hits": [{"pr": 801, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}], "signals": [{"pr": 801, "runs": [], "run_count": 0, "last_run_id": null, "green_age_seconds": 5400}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#801 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#801** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **0 轮**（绿龄\\n≈1.5h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：（聚合样本无 run id）\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #801`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #801 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:801 -->\\n", "marker": "<!-- selfheal-prs:801 -->"}',
    },
    "c02-pr-leg": {
        "stdout": '{"hits": [{"pr": 802, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}], "signals": [{"pr": 802, "runs": [{"pr": 802, "run_id": 1, "green_age_seconds": 5400}], "run_count": 1, "last_run_id": 1, "green_age_seconds": 5400}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#802 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#802** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **1 轮**（绿龄\\n≈1.5h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：1\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #802`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #802 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:802 -->\\n", "marker": "<!-- selfheal-prs:802 -->"}',
    },
    "c03-sha-hit": {
        "stdout": '{"hits": [{"pr": 803, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}], "signals": [{"pr": 803, "runs": [{"pr": 803, "run_id": 2, "green_age_seconds": 5400}], "run_count": 1, "last_run_id": 2, "green_age_seconds": 5400}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#803 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#803** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **1 轮**（绿龄\\n≈1.5h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：2\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #803`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #803 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:803 -->\\n", "marker": "<!-- selfheal-prs:803 -->"}',
    },
    "c04-sha-nonhit": {
        "stdout": '{"hits": [{"pr": 805, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}], "signals": [{"pr": 805, "runs": [], "run_count": 0, "last_run_id": null, "green_age_seconds": 5400}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#805 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#805** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **0 轮**（绿龄\\n≈1.5h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：（聚合样本无 run id）\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #805`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #805 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:805 -->\\n", "marker": "<!-- selfheal-prs:805 -->"}',
    },
    "c05-fallback-in-window": {
        "stdout": '{"hits": [{"pr": 806, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}], "signals": [{"pr": 806, "runs": [{"pr": 806, "run_id": 4, "green_age_seconds": 5400}], "run_count": 1, "last_run_id": 4, "green_age_seconds": 5400}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#806 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#806** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **1 轮**（绿龄\\n≈1.5h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：4\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #806`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #806 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:806 -->\\n", "marker": "<!-- selfheal-prs:806 -->"}',
    },
    "c06-fallback-out-window": {
        "stdout": '{"hits": [{"pr": 807, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}], "signals": [{"pr": 807, "runs": [], "run_count": 0, "last_run_id": null, "green_age_seconds": 5400}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#807 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#807** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **0 轮**（绿龄\\n≈1.5h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：（聚合样本无 run id）\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #807`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #807 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:807 -->\\n", "marker": "<!-- selfheal-prs:807 -->"}',
    },
    "c07-tie-first-minimal": {
        "stdout": '{"hits": [{"pr": 901, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}, {"pr": 902, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}, {"pr": 904, "mergeStateStatus": "CLEAN", "green_age_seconds": 5160}, {"pr": 903, "mergeStateStatus": "CLEAN", "green_age_seconds": 5160}], "signals": [{"pr": 901, "runs": [{"pr": 901, "run_id": 6, "green_age_seconds": 5400}], "run_count": 1, "last_run_id": 6, "green_age_seconds": 5400}, {"pr": 902, "runs": [], "run_count": 0, "last_run_id": null, "green_age_seconds": 5400}, {"pr": 904, "runs": [{"pr": 904, "run_id": 7, "green_age_seconds": 5160}], "run_count": 1, "last_run_id": 7, "green_age_seconds": 5160}, {"pr": 903, "runs": [], "run_count": 0, "last_run_id": null, "green_age_seconds": 5160}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] board-sync 直合 403：绿 PR 久不合 ×4（#901 #902 #904 #903——补权规格呈大哥一键批准）", "body": "\\n## 现象（自愈链自动立单·风暴归并）\\n\\n**4** 张前门链 PR（#901 #902 #904 #903）三门全绿（quality-gate +\\nsubstrate-gate-suite）、mergeStateStatus=CLEAN（branch protection 判可直\\n合），board-sync R2② 直合腿 ``gh pr merge --squash`` 逐张被拒。同一 PR\\n反复 403 红 run 已聚合为单信号（防单据风暴）：\\n\\n| PR | 绿龄 | 红轮次 | 最新红 run |\\n|---|---|---|---|\\n| #901 | ≈1.5h | 1 | 6 |\\n| #902 | ≈1.5h | 0 | （聚合样本无 run id） |\\n| #904 | ≈1.4h | 1 | 7 |\\n| #903 | ≈1.4h | 0 | （聚合样本无 run id） |\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n- 风暴实证：2026-11-08 03:47-04:22Z 十二连红（每 QG/CI 完成 event 触发一轮\\n  直合尝试→403→红 run，无冷却无聚合）；本链把同 PR 反复红聚合为单信号。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿逐张**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #<n>`` 且对应 PR ``state=MERGED`` + mergeCommit SHA 落\\n章；PR 逐张合并后信号逐张消失，全清时自愈链 tick 自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\n上表 PR **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:901,902,903,904 -->\\n", "marker": "<!-- selfheal-prs:901,902,903,904 -->"}',
    },
    "c08-window-boundary": {
        "stdout": '{"hits": [{"pr": 910, "mergeStateStatus": "CLEAN", "green_age_seconds": 4800}], "signals": [{"pr": 910, "runs": [{"pr": 910, "run_id": 10, "green_age_seconds": 4800}, {"pr": 910, "run_id": 11, "green_age_seconds": 4800}], "run_count": 2, "last_run_id": 11, "green_age_seconds": 4800}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#910 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#910** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **2 轮**（绿龄\\n≈1.3h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：11\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #910`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #910 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:910 -->\\n", "marker": "<!-- selfheal-prs:910 -->"}',
    },
    "c09-nonhit-nearer-ignored": {
        "stdout": '{"hits": [{"pr": 912, "mergeStateStatus": "CLEAN", "green_age_seconds": 3960}], "signals": [{"pr": 912, "runs": [{"pr": 912, "run_id": 14, "green_age_seconds": 3960}], "run_count": 1, "last_run_id": 14, "green_age_seconds": 3960}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#912 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#912** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **1 轮**（绿龄\\n≈1.1h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：14\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #912`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #912 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:912 -->\\n", "marker": "<!-- selfheal-prs:912 -->"}',
    },
    "c10-multi-trigger": {
        "stdout": '{"hits": [{"pr": 913, "mergeStateStatus": "CLEAN", "green_age_seconds": 5400}], "signals": [{"pr": 913, "runs": [{"pr": 913, "run_id": 20, "green_age_seconds": 5400}, {"pr": 913, "run_id": 21, "green_age_seconds": 5400}, {"pr": 913, "run_id": 22, "green_age_seconds": 5400}, {"pr": 913, "run_id": 23, "green_age_seconds": 5400}], "run_count": 4, "last_run_id": 23, "green_age_seconds": 5400}], "now": "2026-11-13T09:30:00Z"}\n',
        "ticket": '{"title": "[自愈链] 绿 PR 直合 403 卡点：#913 直合腿合并被拒（补权规格呈批）", "body": "\\n## 现象（自愈链自动立单）\\n\\n前门链 PR **#913** 三门全绿（quality-gate + substrate-gate-suite）、\\nmergeStateStatus=CLEAN（branch protection 判可直合），board-sync R2② 直合腿\\n执行 ``gh pr merge --squash`` 被 GitHub 拒绝 **4 轮**（绿龄\\n≈1.5h）：\\n\\n```\\nResource not accessible by integration (HTTP 403)\\n```\\n\\n- 最新红 run：23\\n- 403 语义：integration（GitHub App / fine-grained token）授权不足——\\n  **与 runner 出口 IP 无关**（P7-H4 归因更正口径）。\\n\\n\\n## 根因定位（token 身份 × 权限面 × 端点对照——2026-11-08 定谳版）\\n\\n- **合并端点**：``POST /repos/{{owner}}/{{repo}}/pulls/<n>/merge``\\n  （``gh pr merge`` 实际调用）——权限表要求仓库权限 **Contents: write**。\\n- **合并凭证**：``secrets.BOARD_TOKEN`` 真身=gh CLI OAuth（gho_，钥匙串\\n  ``gh:github.com``，PAT 页无补权入口）——Contents write 缺位 → 403\\n  （四轮+单轮 live 实证；Web 面判为 integration 授权不足语义）。\\n- **判定凭证**：``secrets.GITHUB_TOKEN``（判定面取数）——判定正常\\n  （三门绿+CLEAN=可直合窗口），缺陷只在合并凭证位。\\n\\n## 补权规格（2026-11-08 定谳·已呈裁批准——AskUser 08:02:37Z，建票路线）\\n\\n1. **哪把 token**：新建 fine-grained PAT 灌 ``secrets.MERGE_TOKEN``\\n   （**不替换 BOARD_TOKEN**——双 token 分面：板 GraphQL 滚动腿照旧\\n   gho_ project scope，fine-grained 对个人账号 Projects v2 支持面不稳\\n   不去冒险）。\\n2. **权限面**：Repository permissions → Contents **Read and write** +\\n   Pull requests **Read and write** + Workflows **Read and write**（过\\n   workflow 文件 PR 合并验证——P6 旧 PAT 缺 workflow scope 死循环先例\\n   在案）+ Metadata **Read-only**；Repository access 仅本仓。\\n3. **补在哪**：值存 1Password 新条目（或交 orchestrator）→ 灌 repo\\n   secret ``MERGE_TOKEN`` → board-sync 直合腿改用 MERGE_TOKEN（随销账\\n   轮施工件落地）。\\n4. **销账判据**（不变）：MERGE_TOKEN 直合腿一次 live 合并成功（run 日志\\n   ``✓ squash 合并 PR #<n>（…MERGE_TOKEN）`` + ``state=MERGED`` +\\n   mergeCommit 落章）→ tick 检出信号消失自动注记销账关单。\\n## 销账判据（VAL-P9-LIVE）\\n\\n补权后直合腿**一次 live 合并成功**：board-sync run 日志含\\n``✓ squash 合并 PR #913`` 且该 PR ``state=MERGED`` + mergeCommit SHA 落章；\\n届时自愈链 tick 检出信号消失→自动注记销账并关闭本单。\\n\\n## 活体保全（VAL-P9-LIVE 红线）\\n\\nPR #913 **保持 OPEN 作故障现场**：链闭合前任何人工 squash/补权外合并/\\n状态变更均毁坏故障现场（事后检查不到错误），违裁。本单由自愈链自动开立，\\n处置全程零人工修障。\\n\\n<!-- selfheal-prs:913 -->\\n", "marker": "<!-- selfheal-prs:913 -->"}',
    },
}


def _parse_module():
    return load_script_module(BOARD_SYNC_SCRIPT, _MODULE_NAME)


def _sha(i: int) -> str:
    return f"{i:040x}"


def _run_entry(name: str, idx: int, completed_at: str, run_id: int | None = None) -> dict:
    return {
        "name": name,
        "id": run_id if run_id is not None else 500 + idx,
        "status": "completed",
        "conclusion": "success",
        "started_at": "2026-11-13T07:55:00Z",
        "completed_at": completed_at,
    }


def _green_runs(completed: str) -> list[dict]:
    return [_run_entry(g, k, completed) for k, g in enumerate(_GATES3)]


def _make_pr(
    number: int,
    *,
    sha_idx: int | None = None,
    frontdoor: bool = True,
    mss: str = "CLEAN",
    runs: list[dict] | None = None,
) -> dict:
    """PR 帧构造（check-runs 面经 runs 映射由 gh 桩供给）。"""
    return {
        "number": number,
        "headRefOid": _sha(sha_idx if sha_idx is not None else number),
        "headRefName": "task/x",
        "mergeStateStatus": mss,
        "updatedAt": "2026-11-13T07:00:00Z",
        "body": "task_id=gh-900-1" if frontdoor else "普通分支 chore PR",
        "files": None,
    }


def _red(
    run_id: int, created: str, *, prs: list[int] | None = None, sha: str | None = None
) -> dict:
    d: dict = {"id": run_id, "created_at": created}
    if prs is not None:
        d["prs"] = prs
    if sha is not None:
        d["head_sha"] = sha
    return d


def _cases() -> list[dict]:
    """金样矩阵 10 组（归因敏感组 ≥8：c02-c10；含同刻并列双序＋边界 ±1s）。

    触发时刻=每 PR check-runs completed_at（gh 桩映射）；WINDOW=6.5 分钟
    （390s）；frozen now=09:30 → 绿龄主锚=09:30−08:00=5400s ≥ 阈值 3600。
    """
    cases: list[dict] = []
    # c01 零红样本：命中全走 bloom 进位（run_count=0）
    cases.append(
        dict(
            cid="c01-zero-red",
            entries=[(_make_pr(801), _green_runs("2026-11-13T08:00:00Z"))],
            red_pr=[],
            red_wr=[],
        )
    )
    # c02 PR 腿结构化关联（prs 交集过滤：[802,999] 只命中 802）
    cases.append(
        dict(
            cid="c02-pr-leg",
            entries=[(_make_pr(802), _green_runs("2026-11-13T08:00:00Z"))],
            red_pr=[_red(1, "2026-11-13T08:01:00Z", prs=[802, 999])],
            red_wr=[],
        )
    )
    # c03 wr 腿 SHA 关联命中
    cases.append(
        dict(
            cid="c03-sha-hit",
            entries=[(_make_pr(803), _green_runs("2026-11-13T08:00:00Z"))],
            red_pr=[],
            red_wr=[_red(2, "2026-11-13T08:02:00Z", sha=_sha(803))],
        )
    )
    # c04 wr 腿 SHA 关联非命中 pr → else [] 分支（bloom 留痕）
    cases.append(
        dict(
            cid="c04-sha-nonhit",
            entries=[
                (_make_pr(804, mss="DIRTY"), _green_runs("2026-11-13T08:00:00Z")),
                (_make_pr(805), _green_runs("2026-11-13T08:00:00Z")),
            ],
            red_pr=[],
            red_wr=[_red(3, "2026-11-13T08:02:00Z", sha=_sha(804))],
        )
    )
    # c05 时窗配对（③路）：lag=100s 在窗内
    cases.append(
        dict(
            cid="c05-fallback-in-window",
            entries=[(_make_pr(806), _green_runs("2026-11-13T08:00:00Z"))],
            red_pr=[],
            red_wr=[_red(4, "2026-11-13T08:01:40Z", sha=_TIP_SHA)],
        )
    )
    # c06 时窗外（lag=500s > 390s）→ 不归因，bloom 留痕
    cases.append(
        dict(
            cid="c06-fallback-out-window",
            entries=[(_make_pr(807), _green_runs("2026-11-13T08:00:00Z"))],
            red_pr=[],
            red_wr=[_red(5, "2026-11-13T08:08:20Z", sha=_TIP_SHA)],
        )
    )
    # c07 同刻并列「首最小」双序：901/902 同刻 08:00（先插 901 胜）；
    # 904/903 同刻 08:04（先插 904 胜——序胜者号码更大，证插入序非数值序）
    cases.append(
        dict(
            cid="c07-tie-first-minimal",
            entries=[
                (_make_pr(901), _green_runs("2026-11-13T08:00:00Z")),
                (_make_pr(902), _green_runs("2026-11-13T08:00:00Z")),
                (_make_pr(904), _green_runs("2026-11-13T08:04:00Z")),
                (_make_pr(903), _green_runs("2026-11-13T08:04:00Z")),
            ],
            red_pr=[],
            red_wr=[
                _red(6, "2026-11-13T08:00:30Z", sha=_TIP_SHA),
                _red(7, "2026-11-13T08:04:30Z", sha=_TIP_SHA),
            ],
        )
    )
    # c08 时窗边界：389s 在窗、390s 恰窗界（t <= red_t <= t+W 闭区间含）、
    # 391s 出窗——同一 pr 三条红 run 归属序=红样本原序
    cases.append(
        dict(
            cid="c08-window-boundary",
            entries=[(_make_pr(910), _green_runs("2026-11-13T08:10:00Z"))],
            red_pr=[],
            red_wr=[
                _red(10, "2026-11-13T08:16:29Z", sha=_TIP_SHA),
                _red(11, "2026-11-13T08:16:30Z", sha=_TIP_SHA),
                _red(12, "2026-11-13T08:16:31Z", sha=_TIP_SHA),
            ],
        )
    )
    # c09 非命中更近触发被忽略：911（DIRTY 非命中）触发 08:20 更近但不在
    # 候选集——red_a（08:20:30）零归因 bloom；red_b（08:24:30）归 912
    cases.append(
        dict(
            cid="c09-nonhit-nearer-ignored",
            entries=[
                (_make_pr(911, mss="DIRTY"), _green_runs("2026-11-13T08:20:00Z")),
                (_make_pr(912), _green_runs("2026-11-13T08:24:00Z")),
            ],
            red_pr=[],
            red_wr=[
                _red(13, "2026-11-13T08:20:30Z", sha=_TIP_SHA),
                _red(14, "2026-11-13T08:24:30Z", sha=_TIP_SHA),
            ],
        )
    )
    # c10 多触发时刻 pr：triggers=[07:58, 08:00]——各自窗口命中、窗界外
    # 早于全部触发（07:50）零归因、两触发之间（07:59:00）归最近前驱 07:58
    multi_runs = [
        _run_entry("quality-gate", 0, "2026-11-13T08:00:00Z", run_id=601),
        _run_entry("substrate-gate-suite", 1, "2026-11-13T08:00:00Z", run_id=602),
        _run_entry("droid-review", 2, "2026-11-13T08:00:00Z", run_id=603),
        _run_entry("quality-gate", 3, "2026-11-13T07:58:00Z", run_id=591),
        _run_entry("substrate-gate-suite", 4, "2026-11-13T07:58:00Z", run_id=592),
        _run_entry("droid-review", 5, "2026-11-13T07:58:00Z", run_id=593),
    ]
    cases.append(
        dict(
            cid="c10-multi-trigger",
            entries=[(_make_pr(913), multi_runs)],
            red_pr=[],
            red_wr=[
                _red(20, "2026-11-13T08:00:10Z", sha=_TIP_SHA),
                _red(21, "2026-11-13T07:58:30Z", sha=_TIP_SHA),
                _red(22, "2026-11-13T07:59:00Z", sha=_TIP_SHA),
                _red(23, "2026-11-13T08:02:00Z", sha=_TIP_SHA),
                _red(24, "2026-11-13T07:50:00Z", sha=_TIP_SHA),
            ],
        )
    )
    return cases


def _write_case_fixtures(tmp_path: Path, case: dict) -> dict[str, str]:
    """落 case fixture：OPEN_PRS 文件＋sha→check-runs 映射＋gh 桩。返回 env。"""
    entries = case["entries"]
    prs_file = tmp_path / f"{case['cid']}-open-prs.json"
    prs_file.write_text(json.dumps([pr for pr, _ in entries], ensure_ascii=False), encoding="utf-8")
    runs_map_file = tmp_path / f"{case['cid']}-runs-map.json"
    runs_map_file.write_text(
        json.dumps(
            {pr["headRefOid"]: json.dumps(runs) for pr, runs in entries}, ensure_ascii=False
        ),
        encoding="utf-8",
    )
    stub_dir = tmp_path / "bin"
    stub_dir.mkdir(exist_ok=True)
    gh_stub = stub_dir / "gh"
    gh_stub.write_text(_GH_STUB, encoding="utf-8")
    gh_stub.chmod(0o755)
    return {
        "PATH": f"{stub_dir}{os.pathsep}{os.environ.get('PATH', '')}",
        "OPEN_PRS_FILE": str(prs_file),
        "RED_PR_EVENT": json.dumps(case["red_pr"]),
        "RED_WR_EVENT": json.dumps(case["red_wr"]),
        "REPO_FULL": "owner/repo",
        "SELFHEAL_STALE_SECONDS": str(_THRESHOLD),
        "RULESET_GATES_JSON": json.dumps([{"context": g} for g in _GATES3]),
        "GH_RUNS_BY_SHA_FILE": str(runs_map_file),
    }


_TICKET_PATH = Path("/tmp/selfheal-ticket.json")


def _run_body(body: str, env: dict[str, str]) -> dict[str, str]:
    """单执行体运行（stdin 注入 shim 头＋heredoc 体；ticket 面捕获后清理）。"""
    _TICKET_PATH.unlink(missing_ok=True)
    proc = _run_heredoc(_FROZEN_TIME_PRELUDE + body, env)
    ticket = ""
    if _TICKET_PATH.exists():
        ticket = _TICKET_PATH.read_text(encoding="utf-8")
    _TICKET_PATH.unlink(missing_ok=True)
    assert proc.returncode == 0, (proc.returncode, proc.stdout[-500:], proc.stderr[-1500:])
    return {"stdout": proc.stdout, "ticket": ticket}


def _direct_probe(case: dict) -> dict[str, str] | None:
    """单源函数直驱路（施工后第三路：与壳路输出必须同字节）。缺席→None。"""
    mod = _parse_module()
    if not hasattr(mod, "stale_green_probe"):
        return None
    probe = mod.stale_green_probe(
        open_prs=[pr for pr, _ in case["entries"]],
        runs_by_idx=[runs for _, runs in case["entries"]],
        red_pr=case["red_pr"],
        red_wr=case["red_wr"],
        threshold=_THRESHOLD,
        required=tuple(_GATES3),
        now=_FROZEN_NOW,
    )
    stdout = (
        json.dumps(
            {"hits": probe["hits"], "signals": probe["signals"], "now": probe["now"]},
            ensure_ascii=False,
        )
        + "\n"
    )
    ticket = ""
    if probe["signals"]:
        ticket = json.dumps(
            {"title": probe["title"], "body": probe["body"], "marker": probe["marker"]},
            ensure_ascii=False,
        )
    return {"stdout": stdout, "ticket": ticket}


class TestMergeF05ProbeEquivalence:
    """MERGE-F-05：双 heredoc 抽体等价锁面。"""

    def test_heredoc_body_diff_within_whitelist(self):
        """差异行白名单：两执行体 diff 只能来自注释/步骤 env 面——任何可执行
        代码差异（旧态 diff 24 行全为注释/已知面，2026-12-04 帧）即红。
        抽体后新形态升级为 AST 同构＋残余 diff 全注释。"""
        _, body_a = _heredoc(_step("board-sync-detect", "detect"), "DETECT_JSON=$(")
        _, body_b = _heredoc(_step("board-sync-tick", "selfheal"), "SELFHEAL_JSON=$(")
        try:
            dump_a = ast.dump(ast.parse(body_a))
            dump_b = ast.dump(ast.parse(body_b))
        except SyntaxError:
            pytest.fail("heredoc 体 Python 语法解析失败（白名单前提破损）")
        if dump_a == dump_b:
            # 新形态（单源抽体后）：代码面 AST 同构，残余 diff 必须全注释
            for line in difflib.ndiff(body_a.splitlines(), body_b.splitlines()):
                if line[:1] not in "+-":
                    continue
                content = line[1:].strip()
                assert content == "" or content.startswith("#"), f"非注释差异行：{line!r}"
            return
        # 旧形态（施工前现树态）：diff 逐行过白名单——注释行、detect 步
        # summary 留痕面（工单限定 detect 步：GITHUB_STEP_SUMMARY 写入两行）。
        for line in difflib.ndiff(body_a.splitlines(), body_b.splitlines()):
            if line[:1] not in "+-":
                continue
            content = line[1:].strip()
            assert (
                content == ""
                or content.startswith("#")
                or "GITHUB_STEP_SUMMARY" in line
                or "detect 步绿留痕" in line
            ), f"白名单外差异行（可执行代码面分叉=同构前提证伪）：{line!r}"

    def test_dual_probe_equivalence_matrix(self, tmp_path):
        """金样矩阵 10 组：detect 体/selfheal 体（施工后加单源函数直驱路）
        同输入下输出逐字节相等且与金样相等（零信号帧含 ticket 缺席面）。"""
        capture_path = os.environ.get(GOLD_CAPTURE_ENV)
        outs: dict[str, dict[str, str]] = {}
        for case in _cases():
            env = _write_case_fixtures(tmp_path, case)
            _, body_a = _heredoc(_step("board-sync-detect", "detect"), "DETECT_JSON=$(")
            _, body_b = _heredoc(_step("board-sync-tick", "selfheal"), "SELFHEAL_JSON=$(")
            out_a = _run_body(body_a, env)
            out_b = _run_body(body_b, env)
            # 同构等价（现树态即证；抽体后恒等）
            assert out_a == out_b, f"{case['cid']}：双触发面输出漂移"
            # 语义面 sanity：stdout 恰一行合法 JSON，hits/signals 同键
            payload = json.loads(out_a["stdout"].strip())
            assert set(payload) == {"hits", "signals", "now"}, case["cid"]
            assert payload["now"] == _FROZEN_NOW_ISO, case["cid"]
            if out_a["ticket"]:
                assert set(json.loads(out_a["ticket"])) == {"title", "body", "marker"}, case["cid"]
            direct = _direct_probe(case)
            if direct is not None:
                assert direct == out_a, f"{case['cid']}：单源直驱路与壳路漂移"
            outs[case["cid"]] = out_a
        if capture_path:
            Path(capture_path).write_text(
                json.dumps(outs, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            return
        assert GOLD, "金样缺席：先以 MERGE_F05F09_GOLD_CAPTURE=<path> 捕获后固化"
        for case in _cases():
            gold = GOLD.get(case["cid"])
            assert gold is not None, f"{case['cid']} 缺金样条目"
            assert outs[case["cid"]] == gold, f"{case['cid']}：金样逐字节漂移"


class TestMergeF09AttributionPreaggregate:
    """MERGE-F-09：归因预聚合锁面（等价＋首最小＋比较计数）。"""

    @staticmethod
    def _legacy_attribution(red_pr, red_wr, triggers, hit_ids, sha_by_pr):
        """修前逐对扫描回放（测试内固化的基线算法——独立于实现的对拍
        oracle）：返回 (run_ids, 窗口关系求值次数)。"""
        comparisons = {"n": 0}

        def parse(raw):
            try:
                return datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            except (ValueError, TypeError, AttributeError):
                return None

        window = timedelta(minutes=6, seconds=30)
        run_ids: dict[int, list[int]] = {}
        for run in red_pr + red_wr:
            rid = run.get("id")
            red_t = parse(run.get("created_at"))
            if rid is None or red_t is None:
                continue
            if run.get("prs"):
                attributed = [p for p in run["prs"] if p in hit_ids]
            elif run.get("head_sha") in sha_by_pr:
                attributed = (
                    [sha_by_pr[run["head_sha"]]] if sha_by_pr[run["head_sha"]] in hit_ids else []
                )
            else:
                best, best_lag = None, None
                for pr_num, times in triggers.items():
                    if pr_num not in hit_ids:
                        continue
                    for t in times:
                        comparisons["n"] += 1
                        if t <= red_t <= t + window:
                            lag = (red_t - t).total_seconds()
                            if best_lag is None or lag < best_lag:
                                best, best_lag = pr_num, lag
                attributed = [best] if best else []
            for p in attributed:
                run_ids.setdefault(p, []).append(rid)
        return run_ids, comparisons["n"]

    def test_attribution_preaggregate_equivalent_and_count_strictly_decreases(self, monkeypatch):
        """比较计数桩：应力 fixture（24 命中×8 时刻＋8 非命中×64 红全走
        ③路）上——预聚合归因结论与修前逐对扫描逐项相等，窗口判定计数严格
        下降（修前 O(P×R×T)≈12288 次 → 施工后 ≤P×R 量级）。"""
        mod = _parse_module()
        if not hasattr(mod, "attribute_red_runs"):
            pytest.fail("MERGE-F-09 attribute_red_runs 缺席（TDD 红阶段预期）")
        base = datetime(2026, 11, 13, 8, 0, 0, tzinfo=timezone.utc)
        triggers: dict[int, list[datetime]] = {}
        hit_ids = set(range(2000, 2024))
        for pr in hit_ids:
            k = pr - 2000
            triggers[pr] = [base + timedelta(seconds=97 * j + k) for j in range(8)]
        for k in range(24, 32):
            triggers[2000 + k] = [base + timedelta(seconds=61 * k)]
        # 同刻并列压测面：前 5 个非命中号复用命中号 2000 的时刻表（值并列）
        for k in range(24, 29):
            triggers[2000 + k] = list(triggers[2000])
        sha_by_pr = {_sha(k): 2000 + k for k in range(32)}
        red_wr = [
            {
                "id": 90000 + r,
                "created_at": (base + timedelta(seconds=(13 * r) % 3900)).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                ),
                "head_sha": _sha(9000 + r),
            }
            for r in range(64)
        ]
        legacy_out, baseline_count = self._legacy_attribution(
            [], red_wr, triggers, hit_ids, sha_by_pr
        )
        assert baseline_count > 10_000, baseline_count  # 64×24×8=12288 量级 sanity

        calls = {"n": 0}
        orig = mod._in_window

        def counting(t, red_t):
            calls["n"] += 1
            return orig(t, red_t)

        monkeypatch.setattr(mod, "_in_window", counting)
        new_out = mod.attribute_red_runs(
            red_pr=[], red_wr=red_wr, triggers=triggers, hit_ids=hit_ids, sha_by_pr=sha_by_pr
        )
        assert new_out == legacy_out, "预聚合归因结论与修前逐对扫描漂移"
        assert calls["n"] < baseline_count, (calls["n"], baseline_count)

    def test_first_minimal_tiebreak_insertion_order(self):
        """首最小显式锁：同刻并列组两序各拍——胜者=triggers 插入序先者
        （非数值序；对拍 oracle=修前逐对扫描回放）。"""
        mod = _parse_module()
        if not hasattr(mod, "attribute_red_runs"):
            pytest.fail("MERGE-F-09 attribute_red_runs 缺席（TDD 红阶段预期）")
        t0 = datetime(2026, 11, 13, 8, 0, 0, tzinfo=timezone.utc)
        red = [{"id": 1, "created_at": "2026-11-13T08:00:30Z", "head_sha": _TIP_SHA}]
        # 序甲：901 先插（小号在前）
        trig_a = {901: [t0], 902: [t0]}
        # 序乙：904 先插（大号在前）
        trig_b = {904: [t0], 903: [t0]}
        for trig, winner in ((trig_a, 901), (trig_b, 904)):
            legacy_out, _ = self._legacy_attribution([], red, trig, {901, 902, 903, 904}, {})
            new_out = mod.attribute_red_runs(
                red_pr=[], red_wr=red, triggers=trig, hit_ids={901, 902, 903, 904}, sha_by_pr={}
            )
            assert new_out == legacy_out == {winner: [1]}, (new_out, legacy_out, winner)


class TestMergeF05SingleSourceContract:
    """契约同集：board-sync 既有契约测试族（test_board_sync_workflow 全集）
    在抽体/预聚合施工后必须原集续绿（子进程整跑，fail-closed）。"""

    def test_board_sync_contract_suite_subjacent_green(self):
        env = dict(os.environ)
        env.pop(GOLD_CAPTURE_ENV, None)
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/test_board_sync_workflow.py",
                "-q",
                "--tb=short",
                "-x",
                "-p",
                "no:randomly",
            ],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=1200,
            check=False,
        )
        assert proc.returncode == 0, (
            "board-sync 契约同集红（抽体施工破坏既有契约面）：\n"
            f"{proc.stdout[-4000:]}\n{proc.stderr[-2000:]}"
        )


class TestMergeF09DualBlockSync:
    """双块同步锁：detect/selfheal 两步壳抽体后同构（AST 面）＋旧 O(n²)
    环零残留＋预聚合单源面在模块。"""

    def test_probe_bodies_ast_identical_residual_diff_comments_only(self):
        _, body_a = _heredoc(_step("board-sync-detect", "detect"), "DETECT_JSON=$(")
        _, body_b = _heredoc(_step("board-sync-tick", "selfheal"), "SELFHEAL_JSON=$(")
        assert ast.dump(ast.parse(body_a)) == ast.dump(ast.parse(body_b)), (
            "双触发面壳体 AST 分叉（单源抽体后判词面必须同构）"
        )
        for line in difflib.ndiff(body_a.splitlines(), body_b.splitlines()):
            if line[:1] in "+-":
                content = line[1:].strip()
                assert content == "" or content.startswith("#"), f"非注释差异行：{line!r}"

    def test_no_legacy_quadratic_loop_in_workflow(self):
        raw = (REPO_ROOT / ".github" / "workflows" / "board-sync.yml").read_text(encoding="utf-8")
        assert raw.count("for pr_num, times in triggers.items()") == 0, (
            "旧 O(P×R×T) 逐对扫描环残留（预聚合施工后 yml 零残留）"
        )

    def test_module_provides_single_source_surface(self):
        raw = BOARD_SYNC_SCRIPT.read_text(encoding="utf-8")
        assert "def stale_green_probe(" in raw
        assert "def attribute_red_runs(" in raw
        assert "from bisect import bisect_right" in raw
        assert "RED_RUN_WINDOW = timedelta(minutes=6, seconds=30)" in raw
        # 双步壳都走单源入口（计数=2：detect+selfheal）
        wf_raw = (REPO_ROOT / ".github" / "workflows" / "board-sync.yml").read_text(
            encoding="utf-8"
        )
        assert wf_raw.count("stale_green_probe(") == 2
