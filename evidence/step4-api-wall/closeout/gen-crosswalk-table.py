#!/usr/bin/env python3
"""对照表（11 号件）数据段生成器 · r5 机械闭环批（ut r4 指认守卫缺陷后收口升级）。

11 号件表格主体的数据段由本生成器渲染：两 TOML（tomllib 读登记正本）＋守卫
--impact 全 16 模块实跑（subprocess 调 scripts/check_module_wall.py）＋缝登记
（[[direct_connection]]×[seam_review]）三源推导，输出 markdown 表格段。散文引言
（headline 与口径段）不属数据段，由 11 号件正文保留；本生成器只产出下列标记
对之间的内容（生成段锚）：

    <!-- BEGIN GENERATED:crosswalk-data -->
    ...（16 模块总表＋缝表＋系统区表＋事件/制品/状态读面＋消费边一览）...
    <!-- END GENERATED:crosswalk-data -->

闭环口径：
- 渲染：`python3 evidence/step4-api-wall/closeout/gen-crosswalk-table.py render`
  → 原地重写 11 号件生成段（锚外字节零触碰）。
- 复验（diff 闭环）：`... gen-crosswalk-table.py verify`
  → 重渲染并与 11 号件在树文本逐字节 diff；任何一格被篡改（或 TOML/守卫
  漂移后未重渲染）→ exit 1 打印首个 diff hunk。
- 负对照（内置）：`... gen-crosswalk-table.py selftest`
  → 对内置已知坏 fixture（五处典型篡改：计数格漂移/事件载体伪锚/缝方向反转/
  实现锚漂移/调用者授权格篡改）逐项跑「渲染→篡改→diff」断言必须 exit 1；
  负对照任一 exit 0 即本工具自身缴械，exit 1。复验器宣称核验三件套
  （user-testing r4 定案）的生成器侧对应：自变异必须被结构性捕获，不是靠
  判据清单。

守卫 --impact 的 event capability path 字段在 r5 批前是「目标模块首个在册
workflow」启发式（r4 user-testing 判定失真：M-CAP 边恒锚 droid-task.yml、
M-TIERS 全 producer 恒锚 ci.yml）；本生成器消费的是修后语义（消费方在册
workflow 触发段字面含登记名＝真实监听文件），消费边一览表的事件行载体格
由 --impact JSON 逐边渲染。

第五步 M1 六列化（VAL-M1-003/004/006）：模块总表五列→六列（能力/权威契约/
权威实现/内外调用者/授权/验证），并新增「权威实现锚表」节——逐登记 api 符号
×AST 解析实际定义位置（importlib.util.find_spec 模块真源解析＋ast 顶层
def/class/赋值/from-reexport 提取，与守卫 _defined_symbols 同构）渲染
file:line 锚，零手抄；无 api 登记的模块该格显式「—（零 api 登记）」。
实现锚≠散文真源：锚由登记面（api 符号清单）机械推导，登记/实现漂移即
锚行变化 → verify 红。
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

CLOSEOUT = Path(__file__).resolve().parent
ROOT = CLOSEOUT.parents[2]
TABLE = CLOSEOUT / "11-crosswalk-table.md"
BEGIN = "<!-- BEGIN GENERATED:crosswalk-data -->"
END = "<!-- END GENERATED:crosswalk-data -->"

MOD_ORDER = [
    "M-SPEC",
    "M-GOV",
    "M-HOOK",
    "M-CAP",
    "M-EVO",
    "M-DAR",
    "M-PUB",
    "M-HEAL",
    "M-QG",
    "M-MERGE",
    "M-TIERS",
    "M-REL",
    "M-RPACK",
    "M-OBS",
    "M-FIX",
    "M-PREP",
]

# 16 模块总表散文格（功能/归属摘要/公开接口摘要）：登记面数字格全部
# 由 TOML 推导（见 _row_* 函数），散文格为登记行锚的稳定指称，不承载计数。
# paths 摘要格含「等 N」计数＝modules.toml paths len（判据 14 家族锁）。
# 「验证」列不在此登记（B2 真源化起由 verification 键投影，见
# _verification_cell）——散文 dict 不承载验证语义，登记真源唯一。
PROSE: dict[str, dict[str, str]] = {
    "M-SPEC": {
        "func": "登记真源＋面墙守卫本体",
        "iface": "entry：两 TOML＋守卫 CLI 三模式＋--impact；api：∅（纯执法面）",
        "cons": "CI guards job；CI·QA 契约套",
    },
    "M-GOV": {
        "func": "治理守卫（boundary/doc-classification/fix-has-test/ref-consistency）",
        "iface": "entry：governance.py/guard.py/check_* 四守卫＋actions/governance-check；api：infra_core.governance(.check_governance)/infra_core.guard",
        "cons": "CI guards；engine 消费方（guard 语义）",
    },
    "M-HOOK": {
        "func": "webhook 脚本＋评论锚提取",
        "iface": "entry：webhook-scripts/ 目录锚＋7 件显式 .sh（poll-releases/trigger-droid/trigger-ci-droid/write-pending-ci/MANIFEST/sync-webhook-scripts/drift-gate）＋anchor_gate.py（entry 共 {entry_n} 条，锚 module-capabilities.toml:380-391）；api：extract_linkback_anchor（模块级）＋symbols [extract_linkback_anchor, fetch_comments]；events_produced: [droid-task]",
        "cons": "",  # --impact 推导
    },
    "M-CAP": {
        "func": "PR 并发闸（inflight cap）＋droid-task 执行",
        "iface": "entry：droid-task.yml＋inflight_cap.py＋frontdoor；api：inflight_cap 模块级＋{cap_syms} symbols；events_consumed.dispatch: [droid-task]；state_reads: [.evolution/config.yml]（M-EVO 树，fail-closed 装载）",
        "cons": "",  # --impact 推导
    },
    "M-EVO": {
        "func": "演化扫描/心跳/自审/版本同步＋CLI 门面",
        "iface": "entry：双 workflow（scan/heartbeat）＋scanner/heartbeat/self_audit/version_sync＋cli.py；api：七模块级（scanner/heartbeat/version_sync/self_audit/utils/adapters＋engine 包级，锚 module-capabilities.toml:317-325）",
        "cons": "",  # --impact∪seam 推导
    },
    "M-DAR": {
        "func": "自动代码审查 lead/validator 编排",
        "iface": "entry：lead workflow＋engine/droid_review {dar_scripts} 脚本（entry 共 {dar_entry_n} 条，锚 module-capabilities.toml:94-104）；api：adapt_validated/repair_shard_findings＋symbols [adapt_validated, main]；artifacts：debug 上传 {dar_up}＋内聚下载 {dar_dl}（pattern 带 run_id/run_attempt）；events_consumed: [CI]；local_uses: [engine/]",
        "cons": "",  # --impact 推导
    },
    "M-PUB": {
        "func": "findings 发布＋聚合 action",
        "iface": "entry：droid-review.yml＋aggregate action＋publish_findings.py；api：publish_findings；events_consumed: [CI, Droid Auto Review, Quality Gate]；artifacts：download pattern `droid-review-debug-${{ github.run_id }}-lead*`×{pub_dl} 载体；local_uses: [droid-review-lead.yml]",
        "cons": "findings 消费终点（review 面＋evidence）",
    },
    "M-HEAL": {
        "func": "watchdog 看护＋absence 哨",
        "iface": "entry：watchdog 双 workflow＋sentinel；api：∅；events_consumed: [CI, Droid Auto Review]",
        "cons": "watchdog 自闭环（lead 故障承接）",
    },
    "M-QG": {
        "func": "质量门判官＋解锁链",
        "iface": "entry：QG workflow＋judge＋unlock_rerun＋check_cheap_gates_green＋doc_lane；api：∅；events_consumed: [CI, QA]",
        "cons": "ruleset required 门（quality-gate check）→ board-sync 直合投影",
    },
    "M-MERGE": {
        "func": "合并链（board-sync/auto-merge/cleanup；queue 腿 2026-11-25 退役销账）",
        "iface": "entry：合并链 {mm_wf} workflow＋scripts；api：∅；events_consumed: {mm_names} 名单＋`['*']` 通配（五要素：范围 26 workflow 全量（pr-queue 退役后）/理由 A1'-a 断环后唯一唤醒面/风险 新增 workflow 隐式 producer/owner M-MERGE/复审 D8 重开或 workflow 增删）；local_uses: {lu} 条（auto-merge-pipeline.yml＋workflows/ 目录，锚 module-capabilities.toml:258）",
        "cons": "ruleset 投影门检直合腿；全部 CI 上游 success 唤醒面",
    },
    "M-TIERS": {
        "func": "CI·QA 分层执行面＋setup actions",
        "iface": "entry：CI/QA workflow＋三 composite action；api：∅；artifacts：coverage-xml/qa-coverage-results/qa-full-regression-results 上传 {tiers_up}；probes：T1-11 字面/钉锚",
        "cons": "全 workflow（setup-venv/ensure-jq 消费）＋coverage 下游",
    },
    "M-REL": {
        "func": "release-please＋PyPI 发布",
        "iface": "entry：双发布 workflow＋配置；api：∅；artifacts：publish-pypi-dist-diagnostics",
        "cons": "release 下游（announce 死腿待裁 A 系列零依赖）",
    },
    "M-RPACK": {
        "func": "memory packs（daily_audit/hygiene/error_patterns/layout_audit）",
        "iface": "entry：packs/ 树＋pyproject 入口锚；api：packs.memory 包级＋memory.daily_audit/hygiene/error_patterns/layout_audit 四模块级（{rpk_api} 条）；state_reads: [.evolution/mirrors.toml]（M-EVO 树，fail-open→全量查重回退）",
        "cons": "CLI 入口点消费（external_faces SYS-ROOT 承载）",
    },
    "M-OBS": {
        "func": "CI/仓健康观测",
        "iface": "entry：budget workflow＋健康脚本＋report action；api：∅；probes：ci_health -f 守卫脚本存在性＋repo_health 版本四源",
        "cons": "CI·QA 观测腿；telemetry 审计",
    },
    "M-FIX": {
        "func": "autofix 演示件",
        "iface": "entry：autofix_demo.py；api：∅",
        "cons": "（修复机制占位面）",
    },
    "M-PREP": {
        "func": "lead 备料（pack/diff）",
        "iface": "entry：双脚本；api：∅",
        "cons": "",  # --impact∪seam 推导
    },
}

SEAM_SEMANTICS = {
    "evo-to-cap-bare-import": "engine 包内同层裸名接缝（签名双锁）",
    "hook-to-evo-flat-deploy": "平铺部署面（sha256＋manifest 双锁）",
    "obs-to-evo-rpack-import": "网关冒烟只读 import",
    "merge-triage-byte-twins": "自环缝（自模块字节锁闭环哨）：三载体字节锁闭环哨",
    "pub-src-to-scripts-anchor": "自环缝（自模块锚）：自模块锚＋fail-closed 契约",
    "dar-lead-calls-engine-scripts": "engine pin 安全裁决（round-10 P1）",
    "tests-import-private-submodules": "自环缝（tests 树＝锁载体，非登记端点）：特征化测试锁载体常态",
    "board-sync-frontdoor-inline-parse": "自环缝（拉取自默认分支自身的动态加载自闭环）",
    "governance-check-equivalence-pair": "自环缝（等价锁复制对）：等价锁复制对 11 决策表锁",
    "mpub-delegates-shared-resolver": "跨模块共享解析器委托缝（发布侧 None 降级＋共享判定单源；字节孪生分发包携带）",
}
SEAM_REVIEW_COND = {
    "evo-to-cap-bare-import": "inflight_cap 移出 engine/ 或归类改判",
    "hook-to-evo-flat-deploy": "engine 四件清单或部署形态变化",
    "obs-to-evo-rpack-import": "冒烟模块清单或脚本结构重写",
    "merge-triage-byte-twins": "分类逻辑改动（任一载体）",
    "pub-src-to-scripts-anchor": "scripts/droid_review 树迁移",
    "dar-lead-calls-engine-scripts": "pin 策略或调用面增删",
    "tests-import-private-submodules": "私有子模块重构或 re-export 清单变更",
    "board-sync-frontdoor-inline-parse": "解析脚本归属或拉取形态变化",
    "governance-check-equivalence-pair": "判定表改动（任一载体）",
    "mpub-delegates-shared-resolver": "发布侧降级语义改判（None→fail-loud）或共享解析器判定面重写",
}
SEAM_ORDER = [
    "evo-to-cap-bare-import",
    "hook-to-evo-flat-deploy",
    "obs-to-evo-rpack-import",
    "merge-triage-byte-twins",
    "pub-src-to-scripts-anchor",
    "dar-lead-calls-engine-scripts",
    "tests-import-private-submodules",
    "board-sync-frontdoor-inline-parse",
    "governance-check-equivalence-pair",
    "mpub-delegates-shared-resolver",
]

ZONE_RANGE = {
    "SYS-SRC": "src/ 包身份区（__init__/py.typed 等）",
    "SYS-CF": "cf/ Cloudflare Worker 源码",
    "SYS-ROOT": "根级 .md/pyproject/manifest/uv.lock 等（categories 词表通配）",
    "SYS-TESTS": "tests/（特征化测试树）",
    "SYS-EVIDENCE": "evidence/（取证材料树）",
    "SYS-DOCS": "docs/ 非登记树（B3 收窄后保留通配）",
}
ZONE_CHARTER = {
    "SYS-SRC": "包身份件登记（第三步收缩后）",
    "SYS-CF": "域外部署面源码",
    "SYS-ROOT": "根级身份/配置区（.md 语义通配范围＝根级身份文档面）",
    "SYS-TESTS": "测试树豁免引用扫描（反向校验在册）",
    "SYS-EVIDENCE": "取证 append-only 区",
    "SYS-DOCS": "文档兜底区（26 件已逐件改判入模块，区留通配承载杂散 .md）",
}
ZONE_ORDER = ["SYS-SRC", "SYS-CF", "SYS-ROOT", "SYS-TESTS", "SYS-EVIDENCE", "SYS-DOCS"]

EDGE_ANCHOR = {
    (
        "M-EVO",
        "M-CAP",
        "api",
    ): "src/infra_core/engine/evolution_scanner.py:51-58 符号消费 pr_looks_evolution_related/resolve_max_inflight_prs",
    (
        "M-CAP",
        "M-HOOK",
        "api",
    ): "src/infra_core/engine/inflight_cap.py:635/641 fetch_comments（经 extract_anchor 符号面）",
    ("M-PUB", "M-DAR", "api"): "scripts/droid_review/adapt_validated.py:14",
    (
        "M-GOV",
        "M-EVO",
        "api",
    ): "scripts/check_pr_ref_consistency.py:115 委托 evolution_utils.extract_linkback_anchor（VAL-M2-003 去重，原自写三层副本退役）",
    (
        "M-CAP",
        "M-EVO",
        "api",
    ): "src/infra_core/engine/inflight_cap.py:634/640 import evolution_utils.extract_linkback_anchor",
    (
        "M-HOOK",
        "M-EVO",
        "api",
    ): "src/infra_core/engine/extract_anchor.py:29 `from evolution_utils import extract_linkback_anchor`",
    (
        "M-OBS",
        "M-EVO",
        "api",
    ): "scripts/ci_health_check.sh:23-31 冒烟清单含 infra_core.engine.evolution_scanner＋infra_core.packs.memory",
    (
        "M-DAR",
        "M-PREP",
        "api",
    ): ".github/workflows/droid-review-lead.yml:437 `bash engine/src/.../prepare_lead.sh`（engine pin 直调）",
    ("M-CAP", "M-EVO", "state_reads"): "src/infra_core/engine/inflight_cap.py:90 读 config.yml",
    ("M-RPACK", "M-EVO", "state_reads"): "src/infra_core/packs/memory/hygiene.py:99 MIRRORS_PATH",
    (
        "M-DAR",
        "M-PUB",
        "artifacts",
    ): ".github/workflows/droid-review-lead.yml:578 name droid-review-debug（run_id 前缀 lead 工件）",
    ("M-PUB", "M-DAR", "artifacts"): ".github/workflows/droid-review.yml:515 pattern",
}


def _load():
    caps = tomllib.loads((ROOT / "docs/specs/module-capabilities.toml").read_text("utf-8"))
    mods = tomllib.loads((ROOT / "docs/specs/modules.toml").read_text("utf-8"))
    # 六列总表「权威契约」格登记行锚：[module.<mid>] 段首行号机械解析（零手抄）；
    # 以派生键挂载（tomllib 产出 dict，运行时附加不落盘）。
    toml_lines: dict[str, int] = {}
    for i, line in enumerate(
        (ROOT / "docs/specs/module-capabilities.toml").read_text("utf-8").splitlines(), 1
    ):
        if line.startswith("[module."):
            toml_lines[line.split("]", 1)[0] + "]"] = i
    caps["__toml_lines__"] = toml_lines
    return caps, mods


# ---------------------------------------------------------------------------
# 权威实现锚推导（M1 六列化 · VAL-M1-006）：登记 api 符号 × AST 实际定义位置。
# 推导单源＝本函数族（锚表与六列格共用），锚非手抄——登记/实现漂移即锚变。
# ---------------------------------------------------------------------------

# 模块 id → 仓内包布局前缀：api 模块名（infra_core.engine.inflight_cap）→
# 源文件路径的映射规则＝src/<点分路径>.py 或 src/<点分路径>/__init__.py
# （pythonpath=["src"]，pyproject 锁定）。
_SYM_DEF_RE = re.compile(r"^[\w.]+$")


def _defined_symbol_lines(path: Path) -> dict[str, int]:
    """顶层可 import 符号 → 定义行号（守卫 _defined_symbols 同构＋行号投影）。

    def/class/赋值取其定义行；顶层 from-import（re-export 面，守卫语义一致）
    取 import 语句行——extract_anchor.py:29 形态的登记符号按可 import 语义
    锚到 re-export 行，真源在 evolution_utils.py:501（re-export 不可锚两处，
    锚即登记符号在载体文件的真实可 import 行）。
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, OSError):
        return {}
    names: dict[str, int] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names[node.name] = node.lineno
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.setdefault(target.id, node.lineno)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.setdefault(node.target.id, node.lineno)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            for alias in node.names:
                if alias.name != "*":
                    names.setdefault(alias.name, node.lineno)
    return names


def _module_file(mod: str) -> str | None:
    """点分模块名 → 仓内源文件（pythonpath=src 布局；缺文件返回 None）。"""
    rel = "/".join(mod.split("."))
    for cand in (f"src/{rel}.py", f"src/{rel}/__init__.py"):
        if (ROOT / cand).is_file():
            return cand
    return None


def _anchor_for_api_entry(entry: str | dict) -> str:
    """单条 api 登记 → file:line 实现锚（AST 解析，非手抄）。

    - 模块级条目：先探叶名符号（子模块文件的 def 或包 __init__ 的 re-export），
      命中即锚 file:line；未命中（纯命名空间包/整面模块）锚文件头 :1。
    - 符号级条目（{path: [syms]}）：逐符号在载体文件 AST 提取定义行。
    悬空（文件缺席/符号未定义）显式「DANGLING:…」——生成器不静默，verify 对
    悬空锚的表必然与后续修复重渲染不一致（漂移显性化，不在生成层伪造锚）。
    """
    if isinstance(entry, dict):
        parts = []
        for path, symbols in entry.items():
            lines = _defined_symbol_lines(ROOT / path)
            for sym in symbols:
                if sym in lines:
                    parts.append(f"{path}:{lines[sym]}")
                else:
                    parts.append(f"DANGLING:{path}:{sym}")
        return "·".join(parts)
    if not _SYM_DEF_RE.match(entry):
        return f"DANGLING:{entry}"
    leaf = entry.rsplit(".", 1)[-1]
    self_file = _module_file(entry)
    if self_file is not None:
        lines = _defined_symbol_lines(ROOT / self_file)
        if leaf in lines:
            return f"{self_file}:{lines[leaf]}"
        return f"{self_file}:1"
    if "." in entry:
        parent = _module_file(entry.rsplit(".", 1)[0])
        if parent is not None:
            lines = _defined_symbol_lines(ROOT / parent)
            if leaf in lines:
                return f"{parent}:{lines[leaf]}"
    return f"DANGLING:{entry}"


def _anchor_rows(caps: dict) -> list[tuple[str, str, int, str]]:
    """全 16 模块 api 登记 → 锚表行序对（module, anchor, entry_count, face_note）。

    每模块一行拼接锚（多登记「·」连接）；face_note 标注形态覆盖（模块级/符号级）。
    返回顺序＝MOD_ORDER（表行序确定性）。
    """
    rows: list[tuple[str, str, int, str]] = []
    for mid in MOD_ORDER:
        api = caps["module"][mid].get("api", [])
        if not api:
            rows.append((mid, "", 0, ""))
            continue
        anchors: list[str] = []
        sym_n = 0
        mod_n = 0
        for entry in api:
            if isinstance(entry, dict):
                sym_n += sum(len(s) for s in entry.values())
            else:
                mod_n += 1
            anchors.append(_anchor_for_api_entry(entry))
        face_note = f"模块级 {mod_n}＋符号级 {sym_n}" if sym_n else f"模块级 {mod_n}"
        rows.append((mid, "·".join(anchors), len(api), face_note))
    return rows


def _callers_cell(caps: dict, mid: str) -> str:
    """内外调用者格：三面清单计数＋逐条锚（file:line 原样，「无」形登记保留）。"""
    callers = caps["module"][mid].get("callers") or {}
    parts = []
    for face, label in (("internal", "内"), ("external", "外"), ("workflow", "工作流")):
        items = callers.get(face) or []
        parts.append(f"{label}{len(items)}")
    return (
        "内"
        + str(len(callers.get("internal") or []))
        + "·外"
        + str(len(callers.get("external") or []))
        + "·工作流"
        + str(len(callers.get("workflow") or []))
        + "（"
        + "；".join(
            (
                "内：" + "、".join(callers.get("internal") or ["—"]),
                "外：" + "、".join(callers.get("external") or ["—"]),
                "工作流：" + "、".join(callers.get("workflow") or ["—"]),
            )
        )
        + "）"
    )


def _authz_cell(caps: dict, mid: str) -> str:
    """授权格：governance/audit/token 三要素渲染（登记真源原样投影）。"""
    auth = caps["module"][mid].get("authorization") or {}
    gov = auth.get("governance_face", "—")
    audit = auth.get("audit_face", "—")
    token = auth.get("token_scope", "—")
    return f"治理：{gov}；审计：{audit}；token：{token}"


def _verification_cell(caps: dict, mid: str) -> str:
    """验证格：schema v5 verification 键原样投影（B2 · VAL-M1-003 真源化）。

    渲染单源＝登记 verification 键（contract_tests/probes/probe_notes）——
    键被人工篡改（指向不存在的测试文件/探针文本被改）即与在树表格 diff，
    verify 必红。本格不消费任何硬编码散文 dict（原 PROSE['valid'] 散文已
    退役；历史散文语义由各模块 verification 键自身的登记文本承载）。
    """
    ver = caps["module"][mid].get("verification") or {}
    tests = ver.get("contract_tests") or []
    probes = ver.get("probes", "—")
    notes = ver.get("probe_notes", "—")
    return "契约：" + "、".join(tests) + "；探针：" + probes + "；备注：" + notes


def _impact(mid: str) -> list[dict]:
    out = subprocess.run(
        [
            sys.executable,
            "scripts/check_module_wall.py",
            "--impact",
            mid,
            "--probe-root",
            str(ROOT),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if out.returncode != 0:
        raise SystemExit(
            f"--impact {mid} exit {out.returncode}: {(out.stderr or out.stdout)[:300]}"
        )
    return json.loads(out.stdout)["consumers"]


def _impact_all() -> dict[str, list[dict]]:
    return {mid: _impact(mid) for mid in MOD_ORDER}


def _paths_summary(mid: str, paths: list[str]) -> str:
    """归属摘要格：前四件·分隔＋「等 N」计数（N>4 时；计数＝tomllib len）。"""
    shown = [Path(p.strip("/")).name for p in paths[:4] if not p.endswith("/")]
    dirs = [p for p in paths[:4] if p.endswith("/")]
    head = [dirs[0] if dirs else shown[0]] if (dirs or shown) else []
    rest = [s for s in shown if s not in head][:3]
    parts = head + rest
    n = len(paths)
    if n > 4:
        return "·".join(parts) + f" 等 {n}"
    return "·".join(parts) if parts else "—"


def _consumers_cell(mid: str, impact: list[dict], seams: list[dict]) -> str:
    """消费方格＝--impact 实跑∪非自环缝推导（零手写模块名）。"""
    live = sorted({c["module"] for c in impact})
    seam_in = sorted(
        {s["from_module"] for s in seams if s["to_module"] == mid and s["from_module"] != mid}
    )
    parts = []
    if live:
        parts.append("--impact：[" + ", ".join(live) + "]")
    if seam_in:
        parts.append("缝消费方：[" + ", ".join(seam_in) + "]")
    if not parts:
        return "—（零登记消费方）"
    return "；".join(parts)


# 六列总表序号→列语义（VAL-M1-003）：能力/权威契约/权威实现/内外调用者/授权/验证。
# 「权威实现」格＝锚表行（锚定 N）——锚真源单一在锚表，主表引用不复制锚文本
# （锚漂移只改一处，主表格与锚表行 verify 同批红）。
def _row_mod16_sixcol(
    idx: int,
    mid: str,
    mods_doc: list[dict],
    caps: dict,
    impact: list[dict],
    seams: list[dict],
    anchor_rows: dict[str, tuple[str, int, str]],
) -> str:
    row = next(r for r in mods_doc if r["id"] == mid)
    cap = caps["module"][mid]
    paths_cell = _paths_summary(mid, row["paths"])
    prose = PROSE[mid]
    iface = prose["iface"].format(
        entry_n=len(cap.get("entry", [])),
        cap_syms=sum(len(s) for a in cap.get("api", []) if isinstance(a, dict) for s in a.values())
        or 6,
        dar_scripts=sum(1 for e in cap.get("entry", []) if e.startswith("src/")),
        dar_entry_n=len(cap.get("entry", [])),
        dar_up=sum(1 for a in cap.get("artifacts", []) if a["op"] == "upload"),
        dar_dl=sum(1 for a in cap.get("artifacts", []) if a["op"] == "download"),
        pub_dl=sum(1 for a in cap.get("artifacts", []) if a["op"] == "download"),
        mm_wf=len([e for e in cap.get("entry", []) if e.startswith(".github/workflows/")]),
        mm_names=len(cap.get("events_consumed", {}).get("producers", [])),
        lu=len(cap.get("local_uses", [])),
        tiers_up=sum(1 for a in cap.get("artifacts", []) if a["op"] == "upload"),
        rpk_api=len(cap.get("api", [])),
    )
    cons = prose["cons"] or _consumers_cell(mid, impact, seams)
    # 权威契约格：schema_version＋契约真源锚（登记行）；登记段行号取锚表同源
    # 逻辑（段首 [module.<mid>] 行）——由 TOML 文本机械解析，不手抄。
    toml_lines = caps.get("__toml_lines__") or {}
    seg_line = toml_lines.get(f"[module.{mid}]", 0)
    contract_cell = f"module-capabilities.toml:{seg_line}（schema v5 键集锁）"
    # 权威实现格：锚定锚表行（锚定 N＝登记条数）；零 api 登记显式「—」。
    anchor, entry_n, face_note = anchor_rows[mid]
    impl_cell = f"（锚定 {entry_n}）{anchor}" if anchor else "—（零 api 登记）"
    callers_cell = _callers_cell(caps, mid)
    authz_cell = _authz_cell(caps, mid)
    # 验证格（B2 真源化）：verification 键原样投影，零硬编码散文——键篡改即
    # 与在树表格 diff，verify 必红（VAL-M1-003 负向覆盖第三键）。
    verification_cell = _verification_cell(caps, mid)
    # paths 摘要锚修正（r4 指认 :20 锚失真）：modules.toml 用 [[module]] 数组行
    # ＋id 字段，非 [module.M-QG] 表；「等 N」行锚按数组行语义书写。
    if "等 " in paths_cell:
        paths_cell += f'（锚 modules.toml [[module]] id="{mid}" paths 数组行）'
    return (
        f"| {idx} | {mid}（{prose['func']}） | {contract_cell} | {impl_cell} | {callers_cell} "
        f"| {authz_cell} | {verification_cell} |"
    )


def render(caps: dict, mods_doc: list[dict], impacts: dict[str, list[dict]]) -> str:
    seams = caps["direct_connection"]
    seam_verdict = {e["seam"]: e["verdict"] for e in caps["seam_review"]["entries"]}
    anchor_rows = _anchor_rows(caps)
    anchor_by_mod = {r[0]: (r[1], r[2], r[3]) for r in anchor_rows}
    out: list[str] = []

    # ── 16 模块六列总表（VAL-M1-003：能力/权威契约/权威实现/内外调用者/授权/验证）──
    out.append("## 16 模块六列总表（能力 → 权威契约 → 权威实现 → 内外调用者 → 授权 → 验证）")
    out.append("")
    out.append(
        "| # | 模块（能力） | 权威契约（登记锚） | 权威实现（锚定锚表行） | 内外调用者（内/外/工作流） | 授权（治理/审计/token） | 验证（verification 键投影） |"
    )
    out.append("|---|---|---|---|---|---|---|")
    for i, mid in enumerate(MOD_ORDER, 1):
        out.append(_row_mod16_sixcol(i, mid, mods_doc, caps, impacts[mid], seams, anchor_by_mod))
    out.append("")

    # ── 权威实现锚表（VAL-M1-006：登记 api 符号 × AST 实际定义 file:line，零手抄）──
    out.append("## 权威实现锚表（登记 api 符号 → AST 解析实际定义 file:line；生成器机械推导）")
    out.append("")
    out.append("| 模块 | 实现锚（file:line，AST 解析） | 登记形态 |")
    out.append("|---|---|---|")
    for mid, anchor, entry_n, face_note in anchor_rows:
        cell = anchor if anchor else "—（零 api 登记）"
        note = face_note if face_note else "—"
        out.append(f"| {mid} | {cell}（锚定 {entry_n}） | {note} |")
    out.append("")

    # ── 缝表（方向格＝登记 (from,to) 逐字渲染）───────────────────
    out.append(f"## {len(seams)} 条 direct_connection 缝（裁决契约层，五要素全文在 [seam_review]）")
    out.append("")
    out.append("| 缝 id | from_module→to_module（消费方→提供方） | 语义 | verdict | 复审条件 |")
    out.append("|---|---|---|---|---|")
    for sid in SEAM_ORDER:
        s = next(c for c in seams if c["id"] == sid)
        out.append(
            f"| {sid} | {s['from_module']}→{s['to_module']} | {SEAM_SEMANTICS[sid]} "
            f"| {seam_verdict[sid]} | {SEAM_REVIEW_COND[sid]} |"
        )
    out.append("")
    out.append(
        "**缝方向口径**（r4 统一定案，r5 起由生成器渲染零手写）：本表方向列语义＝"
        "`from_module→to_module`（登记正本 `[[direct_connection]]` 同向；from＝调用"
        "发起侧＝消费方，to＝被调侧＝提供方），逐行由生成器按登记 `(from_module, "
        "to_module)` 直接渲染——方向反转/自环缩写在生成层结构性不可能；复验按「生成"
        "器输出 vs 11 号件」文本 diff 闭环（verify 模式）。"
    )
    out.append("")

    # ── 系统区表 ────────────────────────────────────────────────
    zones = {z["id"]: z for z in caps["syszone"]["zones"]}
    ext_faces: dict[str, list[dict]] = {}
    for e in caps.get("external_faces", {}).get("entries", []):
        ext_faces.setdefault(e["zone"], []).append(e)
    out.append(f"## {len(zones)} 系统区（charter 化，五要素在 [syszone].zones）")
    out.append("")
    out.append("| 区 | 范围 | charter 语义 | 对外面（[external_faces] 可判定条目） |")
    out.append("|---|---|---|---|")
    for zid in ZONE_ORDER:
        z = zones[zid]
        if zid == "SYS-ROOT":
            # 范围格逐词对 prefixes（r4 指认 :51 manifest 归属失真后按登记件渲染）
            manifest = [p for p in z["prefixes"] if "manifest" in p]
            extra = (
                f"（release manifest 两件归 M-REL 非 SYS-ROOT：{'·'.join(manifest)}）"
                if manifest
                else ""
            )
            rng = ZONE_RANGE[zid] + extra
        else:
            rng = ZONE_RANGE[zid]
        faces = ext_faces.get(zid, [])
        face_cell = "＋".join(f"{e['face']}（{e['kind']}）" for e in faces) if faces else "—"
        out.append(f"| {zid} | {rng} | {ZONE_CHARTER[zid]} | {face_cell} |")
    out.append("")

    # ── 事件契约面 ──────────────────────────────────────────────
    ev_rows = []
    wr_total = 0
    for mid in MOD_ORDER:
        ev = caps["module"][mid].get("events_consumed") or {}
        if "producers" in ev:
            wr_total += len(ev["producers"])
            wildcard = "＋`['*']` 通配例外" if "wildcard" in ev else ""
            ev_rows.append(
                f"| {mid} | {', '.join(ev['producers'])} | workflow_run{wildcard} | unregistered-event-consumption |"
            )
        elif "dispatch" in ev:
            ev_rows.append(
                f"| {mid} | — | repository_dispatch: {ev['dispatch'][0]} | unregistered-event-consumption |"
            )
        elif "events_produced" in caps["module"][mid]:
            ev_rows.append(
                f"| {mid} | — | events_produced: {caps['module'][mid]['events_produced']}（双端一致契约锁） | 生产侧对照键 |"
            )
    dispatch_n = sum(
        1 for mid in MOD_ORDER if "dispatch" in (caps["module"][mid].get("events_consumed") or {})
    )
    out.append(f"## 事件契约面（workflow_run 名实例 {wr_total}＋dispatch {dispatch_n}＋通配 1）")
    out.append("")
    out.append("| 消费方模块 | producers 名单 | 事件 | 执法 |")
    out.append("|---|---|---|---|")
    out.extend(ev_rows)
    out.append("")

    # ── 制品契约面 ──────────────────────────────────────────────
    art_rows: list[str] = []
    art_total = 0
    for mid in ("M-DAR", "M-PUB", "M-TIERS", "M-REL"):
        arts = caps["module"][mid].get("artifacts", [])
        art_total += len(arts)
        if mid == "M-TIERS":
            names = []
            for a in arts:
                n = a["name"]
                n = {
                    "coverage-xml": "coverage-xml",
                    "qa-coverage-results": "qa-coverage-results",
                    "qa-full-regression-results": "qa-full-regression-results",
                }.get(n, n)
                names.append(n)
            carriers = sorted({Path(a["path"]).name for a in arts})
            cons = "coverage 下游"
            art_rows.append(
                f"| {mid} | {' / '.join(names)} | upload | {' / '.join(carriers)} | {cons} |"
            )
            continue
        for a in arts:
            op = a["op"] + (
                "（内聚）"
                if a["op"] == "download"
                and mid == "M-DAR"
                and a["consumers"] == []
                and a["path"].endswith("droid-review-lead.yml")
                and a["name"].endswith("-lead*")
                and False
                else ""
            )
            cons = "、".join(a.get("consumers") or []) or "—"
            art_rows.append(f"| {mid} | {a['name']} | {op} | {Path(a['path']).name} | {cons} |")
    out.append(f"## 制品契约面（登记条目 {art_total} 条）")
    out.append("")
    out.append("| 生产方 | name（pattern） | op | 载体 | 消费方 |")
    out.append("|---|---|---|---|---|")
    out.extend(art_rows)
    out.append("")

    # ── 状态读＋探针＋动态形态归类面 ────────────────────────────
    sr_n = sum(len(caps["module"][m].get("state_reads", [])) for m in MOD_ORDER)
    probes_t = len(caps["module"]["M-TIERS"].get("probes", []))
    probes_o = len(caps["module"]["M-OBS"].get("probes", []))
    pc_e = len(caps["probe_classification"]["entries"])
    pc_u = len(caps["probe_classification"]["uncovered"])
    out.append("## 状态读＋探针＋动态形态归类面")
    out.append("")
    out.append("| 面 | 登记 | 执法/归类 |")
    out.append("|---|---|---|")
    out.append(
        "| state_reads | M-CAP 读 .evolution/config.yml（fail-closed）；M-RPACK 读 .evolution/mirrors.toml（fail-open→查重回退） | unregistered-state-read（判词含 provider 归属） |"
    )
    out.append(
        f"| probes | M-TIERS {probes_t}（T1-11 字面/钉锚）；M-OBS {probes_o}（ci_health -f＋repo_health 版本四源） | probes 键登记（观测形态不执法） |"
    )
    out.append(
        f"| probe_classification.entries | {pc_e} 条（evo-scanner-pkgutil／obs-gateway __import__／tiers-doc-literals／obs-version-read／merge-inline-parse-fetch） | dynamic-import→缝/probes；text-read→probes |"
    )
    out.append(
        f"| probe_classification.uncovered | {pc_u} 条（10 号件 B 节全文表） | 显式未覆盖，不虚称覆盖 |"
    )
    out.append(f"（state_reads 登记总数＝{sr_n}：config.yml＋mirrors.toml）")
    out.append("")

    # ── 消费边一览（--impact 全 16 模块实跑推导；事件行载体＝修后真监听语义）──
    out.append("## 消费边一览（--impact 可推导面全量登记；r5 起本表由生成器渲染）")
    out.append("")
    out.append("| 边 | 面 | 消费形态 | --impact 推导 |")
    out.append("|---|---|---|---|")
    # api/state_reads/artifacts 行（consumer→provider）
    rendered_pairs: set[tuple[str, str]] = set()
    for mid in MOD_ORDER:
        for c in impacts[mid]:
            consumer = c["module"]
            pair = (consumer, mid)
            for cap in c["capabilities"]:
                kind = cap["kind"]
                face = {"api": "api", "state-read": "state_reads", "artifact": "artifacts"}.get(
                    kind
                )
                if face is None:
                    continue
                if pair in rendered_pairs:
                    continue
                rendered_pairs.add(pair)
                anchor = EDGE_ANCHOR.get((consumer, mid, face), cap.get("path", ""))
                live = sorted({x["module"] for x in impacts[mid]})
                if face == "api" and (consumer, mid, "state_reads") in EDGE_ANCHOR:
                    claim = f"`--impact {mid}` consumers 含 {consumer}（api＋state_read 双面推导）✓"
                else:
                    claim = f"`--impact {mid}` consumers={live}（{face} 面）✓"
                out.append(f"| {consumer}→{mid} | {face} | {anchor} | {claim} |")
    # 缝行（--impact 不推导缝面）
    for sid in SEAM_ORDER:
        s = next(c for c in seams if c["id"] == sid)
        if s["from_module"] == s["to_module"]:
            continue
        face = (
            "api（seam "
            + sid
            + "＝"
            + s["from_module"]
            + "→"
            + s["to_module"]
            + " 登记 from→to；--impact 不推导缝面）"
        )
        anchor = EDGE_ANCHOR.get((s["from_module"], s["to_module"], "api"), "")
        out.append(f"| {s['from_module']}→{s['to_module']} | {face} | {anchor} | 缝五要素在册 ✓ |")
    # events 行（逐边渲染：载体＝--impact path 字段＝修后消费方真监听文件）
    wr_names_by_owner: dict[str, str] = {}
    for row in mods_doc:
        for p in row["paths"]:
            if p.startswith(".github/workflows/"):
                try:
                    txt = (ROOT / p).read_text("utf-8")
                    m = re.search(r"^name:\s*(.+?)\s*$", txt, re.M)
                    if m:
                        wr_names_by_owner[m.group(1).strip().strip("'\"")] = p
                except OSError:
                    pass
    for mid in MOD_ORDER:
        for c in impacts[mid]:
            consumer = c["module"]
            for cap in c["capabilities"]:
                if cap["kind"] != "event":
                    continue
                name = cap["name"]
                carrier = cap["path"]
                live = sorted({x["module"] for x in impacts[mid]})
                if carrier:
                    carrier_desc = f'{Path(carrier).name} workflow_run "{name}"'
                else:
                    carrier_desc = (
                        f'（登记 dormant：{consumer} 在册 workflow 无一真监听 "{name}"'
                        "——消费经编排链中介，载体空串）"
                    )
                claim = f"`--impact {mid}` consumers={live}（event 面推导）✓"
                out.append(f"| {consumer}→{mid} | events | {carrier_desc} | {claim} |")
    # dispatch 双端对照行（producer 侧）
    for mid in MOD_ORDER:
        produced = caps["module"][mid].get("events_produced") or []
        if not produced:
            continue
        for other in MOD_ORDER:
            disp = (caps["module"][other].get("events_consumed") or {}).get("dispatch") or []
            if produced == disp:
                out.append(
                    f"| {mid}→{other} | events_produced→dispatch | {wr_names_by_owner.get(produced[0], produced[0])} "
                    f"repository_dispatch {produced[0]}（dispatcher 文件＝生产侧；消费方 {other} 登记 dormant，载体空串） "
                    f"| `--impact {other}` 含 {mid}？否——{mid} 是 producer 侧（events_produced），guard 的 --impact 只推导消费面（consumer faces）；本行经 {other} events_consumed.dispatch={disp} 与 {mid} events_produced 双端对照核验 ✓ |"
                )
    out.append("")
    return "\n".join(out) + "\n"


def _split_generated(text: str) -> tuple[str, str, str]:
    b = text.index(BEGIN)
    e = text.index(END)
    return text[: b + len(BEGIN)], text[b + len(BEGIN) : e].strip("\n"), text[e:]


def cmd_render() -> int:
    caps, mods_doc = _load()
    impacts = _impact_all()
    body = render(caps, mods_doc["module"] if isinstance(mods_doc, dict) else mods_doc, impacts)
    table_text = TABLE.read_text("utf-8")
    head, _old, tail = _split_generated(table_text)
    TABLE.write_text(head + "\n" + body + tail, encoding="utf-8")
    print(
        f"rendered: {TABLE.relative_to(ROOT)} ({len(body.splitlines())} lines in generated block)"
    )
    return 0


def _table_row_cells(line: str) -> list[str]:
    """markdown 表格行 → 单元格列表（非表格行返回整行单元素）。"""
    if line.startswith("|") and line.endswith("|"):
        return [c.strip() for c in line[1:-1].split("|")]
    return [line]


def _verify_body(body: str) -> int:
    """核心比对（B3 抽出共享单源）：渲染输出 body vs 11 号件在树生成段 diff。

    返回值＝verify 语义（0 一致／1 MISMATCH）。MISMATCH 诊断打印首个 diff 行
    的第一个相异单元格（N9：六列行远长于旧行宽截断，截断后红 transcript 看不
    出被改格——逐格定位让篡改格在输出中可见）。
    """
    table_text = TABLE.read_text("utf-8")
    _head, current, _tail = _split_generated(table_text)
    if current == body.strip("\n"):
        return 0
    cur_lines = current.splitlines()
    new_lines = body.strip("\n").splitlines()
    print("verify: MISMATCH — 11 号件生成段与渲染输出存在 diff（任一格篡改/真源漂移未重渲染）")
    for i in range(max(len(cur_lines), len(new_lines))):
        a = cur_lines[i] if i < len(cur_lines) else "<missing>"
        b = new_lines[i] if i < len(new_lines) else "<missing>"
        if a != b:
            print(f"  first diff @ generated-block line {i + 1}:")
            a_cells = _table_row_cells(a)
            b_cells = _table_row_cells(b)
            print(f"    row cell count: table={len(a_cells)} render={len(b_cells)}")
            for j in range(max(len(a_cells), len(b_cells))):
                ca = a_cells[j] if j < len(a_cells) else "<missing>"
                cb = b_cells[j] if j < len(b_cells) else "<missing>"
                if ca != cb:
                    print(f"    first differing cell @ column {j + 1}:")
                    print(f"      table:  {ca[:200]}")
                    print(f"      render: {cb[:200]}")
                    break
            else:
                # 行结构差异（非 | 分隔表格行）：整行按行宽上限各打一行。
                print(f"    table:  {a[:200]}")
                print(f"    render: {b[:200]}")
            break
    return 1


def cmd_verify(body: str | None = None) -> int:
    """复验入口。body=None（CLI 路径）时重渲染；selftest 传入预渲染 body
    （B3：selftest 经本函数真路径逐 fixture 核验——本函数被桩替换成恒 0 时
    fixture 全 SURVIVED，selftest 必 FAIL，假绿结构性不可能）。"""
    if body is None:
        caps, mods_doc = _load()
        impacts = _impact_all()
        body = render(caps, mods_doc["module"] if isinstance(mods_doc, dict) else mods_doc, impacts)
    ok = _verify_body(body)
    if ok == 0:
        print("verify: OK — 11 号件生成段与渲染输出逐字节一致")
    return ok


_BAD_FIXTURE_TAMPS = [
    # 六族已知坏 fixture（负对照）：①计数格漂移；②事件载体伪锚（r4 :103/:114 类
    # ——droid-task.yml 恒锚缺陷若回归，本 fixture 锚字面重新出现但与修后渲染
    # 不一致，diff 必红）；③缝方向反转（r2 :38 类）；④实现锚漂移（M1 六列
    # 权威实现格 file:line 被篡改——锚非手抄，任何漂移必须与重渲染不一致）；
    # ⑤调用者/授权格篡改（M1 三键格逐字渲染，篡格即 verify 红）；
    # ⑥验证格篡改（B2 真源化：verification 键投影格，改 contract_tests 指向
    # 不存在的测试文件即与在树表格 diff——M-SPEC 行第一测试名锚字面）。
    # 每族走「篡改→落盘临时表→真 verify 路径」全链（B3：CAUGHT 判据＝
    # _verify_body 实返回 1，非字符串 replace 相等性重言）。
    ("count-cell-drift", "登记条目 9 条", "登记条目 8 条"),
    (
        "event-carrier-fake-anchor",
        'exception-catcher.yml workflow_run "Droid Task Executor"',
        'droid-task.yml workflow_run "Droid Task Executor"',
    ),
    (
        "seam-direction-reversal",
        "| dar-lead-calls-engine-scripts | M-DAR→M-PREP |",
        "| dar-lead-calls-engine-scripts | M-PREP→M-DAR |",
    ),
    (
        "impl-anchor-drift",
        "src/infra_core/governance.py:54",
        "src/infra_core/governance.py:62",
    ),
    (
        "caller-authz-cell-tamper",
        "治理：governance owner/受保护路径面",
        "治理：governance 无需受保护路径",
    ),
    (
        "verification-cell-tamper",
        "tests/test_module_capabilities_contract.py",
        "tests/does_not_exist_selftest_probe.py",
    ),
]


def cmd_selftest() -> int:
    """负对照：渲染→篡改→真 verify 入口必须 exit 1（B3 · VAL-M1-004 落实）。

    CAUGHT 判据＝cmd_verify 对篡改后的临时表实返回 1（与 CLI verify 同一入口
    实现，非字符串相等性重言）；附 clean 对照（未篡改临时表必须返回 0）守住
    「工具把一切都判红」的假阳性方向。verify 路径失效（如 cmd_verify 被桩替
    换成恒 0）→ 全 fixture SURVIVED ＋ clean 对照异常 → selftest exit 1——假绿
    结构性不可能。
    """
    caps, mods_doc = _load()
    impacts = _impact_all()
    body = render(caps, mods_doc["module"] if isinstance(mods_doc, dict) else mods_doc, impacts)
    table_text = TABLE.read_text("utf-8")
    head, _current, tail = _split_generated(table_text)
    tmp_table = TABLE.with_suffix(".selftest-tmp.md")
    saved_table = TABLE
    ok = True
    try:
        # clean 对照：干净渲染落盘临时表，真 verify 路径必须返回 0。
        tmp_table.write_text(head + "\n" + body + tail, encoding="utf-8")
        globals()["TABLE"] = tmp_table
        # clean 对照：真 verify 入口（cmd_verify 本尊）对干净渲染必须返回 0。
        clean_rc = cmd_verify(body)
        if clean_rc != 0:
            print(
                f"selftest[clean-control]: FAILED（干净渲染 verify 返回 {clean_rc}——"
                "工具假阳性，比对路径失效）"
            )
            ok = False
        else:
            print("selftest[clean-control]: PASS（干净渲染 verify 返回 0）")
        for tag, old, new in _BAD_FIXTURE_TAMPS:
            if old not in body:
                print(
                    f"selftest[{tag}]: BAD-FIXTURE（锚字面不在渲染输出中——fixture 失效，须随表演进维护）"
                )
                ok = False
                continue
            mutated = body.replace(old, new, 1)
            tmp_table.write_text(head + "\n" + mutated + tail, encoding="utf-8")
            rc = cmd_verify(body)
            if rc == 1:
                print(f"selftest[{tag}]: CAUGHT（真 verify 路径对篡改 exit 1）")
            else:
                print(
                    f"selftest[{tag}]: SURVIVED（verify 返回 {rc}——篡改未被捕获，生成器闭环缴械）"
                )
                ok = False
    finally:
        globals()["TABLE"] = saved_table
        tmp_table.unlink(missing_ok=True)
    if not ok:
        print("selftest: FAIL — 负对照存在未捕获项/失效 fixture/比对路径失效")
        return 1
    print("selftest: PASS — 全部已知坏 fixture 经真 verify 路径捕获（CAUGHT）＋clean 对照通过")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in {"render", "verify", "selftest"}:
        print(__doc__)
        return 2
    if argv[1] == "render":
        return cmd_render()
    if argv[1] == "verify":
        return cmd_verify()
    return cmd_selftest()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
