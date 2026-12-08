# 第十阶段·删除前置与逐件依赖取证卷宗

**卷首口径**
- 清点日期：2026-12-06（实测帧 14:38–14:52 +08:00）
- 基线：`7d074aa2947170acd9aae82967e5d7235ad0b28c`（HEAD 实测；read-only-gate 验收见文末）
- 仓：`/Users/[USER]/infraro-core`（基线工作树只读）
- 分母卷宗：`evidence/baton-recovery-phase10-2026-12/census-initiator-fresh.md`（全量清单，本卷不重造分母，只做依赖证明设计与逐件细核）
- 数据源：仓内 `path:line`（当前 HEAD 7d074aa 实测行号）／`rg` 只读全仓扫描／Mac 本地配置只读实测（`hooks.json` 只取 id/execute-command/参数键名，禁读 value；plist 用 `plutil -p` 过滤）／`~/.factory/webhook/logs/webhook-stderr.log` 只读 grep／`launchctl list`／登记册 `docs/governance/external-parts-registry.md`
- 硬纪律：**禁执行任何被检脚本**（H1–H6、E8、4 条 com.busiji* 目标脚本均只读源码，未执行）；零写面 API、零 POST/dispatch、零生产面改动。
- 已知线索（dispatch-map／census-gotchas／普查卷宗）只作起点，关键论断均以本轮实测帧复核；冲突如实登记，不自作改判。
- 施工期机械步骤一律写成「命令／判据／通过条件」三元组；本卷只设计、不施工。

---

## 一、B2-5 删除前置零依赖证明设计（三路）

B2-5＝B3＝「Mac 发射段」：`hooks.json` H1 `linear-to-droid` 路由＋`trigger-droid.sh` 的 linear-gateway 段（活副本 1448 行 vs 仓 1566 行，E7 漂移口径见路 2）。册面 `docs/governance/external-parts-registry.md:72` 标「待删——hooks.json 入站 10-07 后零执行，无触发源」；裁定 #17＝冻结现状后逐件呈裁，删前须证零依赖。三路各自独立可证伪；三路全绿才是删除前置满足。

### 路 1 · 入站证据面：H1 10-07 后零执行（Webhook 入站日志／执行证据窗口）

**方法**：webhook-go（`com.factory.webhook`，PID 1233）的 stdout 是 0 字节文件，全部入站帧落 `~/.factory/webhook/logs/webhook-stderr.log`（`com.factory.webhook.plist` StandardErrorPath 锚，实测 63,410,173 B，mtime 2026-11-21 14:06:07）。按 webhook-go 自身日志语义区分三态：`POST /hooks/linear-to-droid`（入站投递）→ `linear-to-droid got matched`（规则命中）→ `linear-to-droid hook triggered successfully`（**脚本实际执行**）→ `finished handling linear-to-droid`（处理结束）。只有第三态证明「执行过」。

**本轮实测帧**（只读 grep，2026-12-06 14:40 +08:00）：

```
$ plutil -p ~/Library/LaunchAgents/com.factory.webhook.plist | grep -E 'Standard(Out|Error)Path'
  "StandardErrorPath" => "/Users/[USER]/.factory/webhook/logs/webhook-stderr.log"
  "StandardOutPath"  => "/Users/[USER]/.factory/webhook/logs/webhook-stdout.log"
$ stat -f '%N mtime=%Sm size=%z' ...webhook-stdout.log ...webhook-stderr.log
  webhook-stdout.log mtime=2026-06-01 16:27:51 size=0
  webhook-stderr.log mtime=2026-11-21 14:06:07 size=63410173
$ rg -n 'linear-to-droid hook triggered successfully' webhook-stderr.log | tail -4
  424671:[webhook] 2026/10/07 03:25:12 [c98c2b] linear-to-droid hook triggered successfully
  424687:[webhook] 2026/10/07 03:25:13 [2217bd] linear-to-droid hook triggered successfully
  424733:[webhook] 2026/10/07 03:25:28 [411c6e] linear-to-droid hook triggered successfully
  424756:[webhook] 2026/10/07 03:26:31 [4ebc85] linear-to-droid hook triggered successfully
$ rg -n 'finished handling linear-to-droid' webhook-stderr.log | tail -1
  424786:[webhook] 2026/10/07 03:26:33 [4ebc85] finished handling linear-to-droid
$ # 10-08 及以后成功执行态计数（cutoff 口径，无年份上界）
  python3 -c 'timestamp >= 2026-10-08 且含 hook triggered successfully 的行计数' → 0
  （旧帧 `rg '2026/10/(0[89]|[12][0-9])|2026/11/|2026/12/' … | rg -c … → 0` 仅对 2026 年内成立，2026-12-31 后失效；本卷保留旧帧供对平，判据以 cutoff 口径为准）
$ # 10-08 及以后 H1 全部日志行数（9 行）
  3×"loaded: linear-to-droid"（hook 热加载，非执行）
  2×"got matched"／2×"got matched, but didn't get triggered because the trigger rules were not satisfied"
  2×"200 | 30 B | … | 127.0.0.1:5555 | POST /hooks/linear-to-droid"（本地手工探针）
  样本 443046–443049：[webhook] 2026/11/21 05:33:15 [598443] linear-to-droid got matched, but didn't get triggered because the trigger rules were not satisfied → 200 | 30 B
$ # 独立执行证据窗口：派发账本 status/ledger/events.jsonl（1443 行）
  detail 中 source=trigger-droid 或 kind=linear-gateway 的事件 → 0（窗口 ≥2026-10-11；CDV-3 补录：`status/ledger/events.jsonl` 首条 ts=2026-10-11T00:29:22Z、末条 2026-12-06T06:20:17Z、共 1443 条，不能为 10-11 之前的时段作证；10-08..10-10 窗口以 webhook-stderr.log 为准）
  dispatch_attempted 按 source 分布：ci-fallback 526／gateway-patrol 234／poll-releases 9，无 trigger-droid
$ # 10-08 后新落日志文件中含 linear-to-droid 的文件数
  find logs -maxdepth 1 -type f -newermt '2026-10-07 00:00:00' → 3265 件；其中 rg -l 'linear-to-droid' → 1 件（webhook-stderr.log，且其中 10-08 后仅上述 9 行）
$ journalctl → not found（macOS 无 systemd journal）
  log show --last 24h --predicate 'process == "webhook"' → 仅表头，无帧（统一日志非该进程承载面）
```

**差异如实登记**：册面「10-07 后零执行」应精确化为「10-07 03:26:33 之后零**脚本执行**；10-08 后有 2 次本地 127.0.0.1 入站探针，均 `trigger-rule` 不满足（缺 X-Webhook-Token），未触发脚本」。这不构成依赖复活，但施工期判据必须写「执行态计数＝0」而非「POST 计数＝0」，否则本地探针会让机械判据假红。

**施工期机械步骤**：
1. 冻结证据窗口：`CUTOFF=2026-10-08`（最后一次成功执行 10-07 03:26:31，finished 03:26:33）。命令：`rg -n 'linear-to-droid hook triggered successfully' "$HOME/.factory/webhook/logs/webhook-stderr.log" | tail -1`，记录行号与时间戳入施工日志。**正向成因（CDV-3 补录）**：H1 真实上游是 CF worker E1（`webhook`）把 Linear 事件转发到 `/hooks/linear-to-droid`——冻结快照 `evidence/redfix-2026-11-10/frozen-cloud/webhook-worker-deployed-20261011.js:893-895`（`:1352` 消费）；登记册 `docs/governance/external-parts-registry.md:18-19` 记 E1/E2 于 2026-11-10 删除、`:23` 记该链已随 E2 断裂。H1 自 10-08 静默的正向原因＝上游退役，比「日志零帧」的反向证据更强；路 2 排除 `evidence/**` 只为去自引用污染，引用上游件时须显式点名该快照。
2. 判据一（执行态零）——**可运行的多行脚本（CDV-7 修复 VAL-CENSUS-003；原单行 `python3 -c` 内含字面 `\n` 直接 SyntaxError，且正则带前导 `\[` 假绿）**：把下面 heredoc 落为临时文件后 `python3 <script> "$LOG"`，输出必须为 `0`：

   ```bash
   LOG="$HOME/.factory/webhook/logs/webhook-stderr.log"
   cat > /tmp/h1-exec-count.py <<'PY'
   import re, sys
   cut = "2026-10-08"                       # 与步骤 1 CUTOFF 同源；时间无上界
   log = sys.argv[1]
   needle = "linear-to-droid hook triggered successfully"
   pat = re.compile(r"(\d{4})/(\d{2})/(\d{2}) ")   # 关键：不锚前导 '['，日志实形 '[webhook] 2026/10/07 ...'
   n = 0
   for ln in open(log, errors="replace"):
       if needle not in ln:
           continue
       m = pat.search(ln)
       if m and "-".join(m.groups()) >= cut:
           n += 1
   print(n)
   PY
   python3 /tmp/h1-exec-count.py "$LOG"        # → 必须为 0
   ```

   **更正（CDV-2/CDV-7）**：原判据写死月份正则 `2026/10/(0[89]|[12][0-9])|2026/11/|2026/12/`，2026-12-31 后失效；且步骤 1 的 `CUTOFF` 从未消费。**两处独立假绿已修**：①单行 `-c` 内嵌字面 `\n` → 实测 SyntaxError exit 1，卷宗自报的 0 不可能由该命令产出，改为 heredoc 多行脚本；②正则 `r'\[(\d{4})/...'` 要求年份紧接左方括号，而实形是 `[webhook] 2026/...`，末条真实成功帧 `:424756` 旧正则 `False`／去锚后 `True`——旧判据对任何行都输出 0（永久绿），改为 `r'(\d{4})/(\d{2})/(\d{2}) '` 直接扫行内日期。本轮实测：上脚本对全量 `webhook-stderr.log` 输出 `0`（cutoff 口径成立）。

   **反事实验证（CDV-7，杜绝永久绿，施工期每次重放必做）**：造一条 cutoff 之后的违规行喂同一脚本，判据必须**非零**；若仍为 0 则判据失效、停点重评：

   ```bash
   CF=$(mktemp)
   printf '[webhook] 2026/12/06 12:00:00 [cafeba] linear-to-droid hook triggered successfully\n' > "$CF"
   python3 /tmp/h1-exec-count.py "$CF"        # → 必须为 1（非零）；本轮实测 1
   rm -f "$CF"
   ```

   对照帧（本轮实测）：旧带括号正则对该植入行 `False`（0）、去锚后 `True`（1）；对末条真实成功帧 `:424756` 旧 `False`／新 `True`。两步合证「判据对违规敏感、对现状为零」，非永久绿。
3. 判据二（账本零）——**可运行形（CDV-10 r3 改写：原 `python3 -c "..."` 占位不可运行）**：`LEDGER=~/.factory/webhook/status/ledger/events.jsonl; python3 -c 'import json,sys; n=sum(1 for ln in open(sys.argv[1]) if (lambda e: e.get("event")=="dispatch_attempted" and ("source=trigger-droid" in str(e.get("detail","")) or "linear-gateway" in str(e.get("detail",""))))(json.loads(ln))); print(n)' "$LEDGER"` → 输出必须为 `0`（**窗口 ≥2026-10-11**——活账本首条 ts=2026-10-11T00:29:22Z、1443 条；非「全历史」，见 CDV-3；**补账面：`~/.factory/webhook/status/.ledger-cleanup-backup-20261015-164751/events.jsonl` 是 2026-10-15 16:47 清理备份的旧账本，315 行、窗口 2026-10-10T17:57:29Z..2026-10-15T08:43:04Z，`rg 'trigger-droid'` 零命中（rg exit 1，r3 实测），同判据对该备份文件重跑亦须为 0——活账本不能为 10-11 前窗口作证，该备份恰好覆盖 10-10..10-15 段，两件合用则零依赖窗口前移到 ≥2026-10-10**）；同时保留 9 条入站探针作为「有投递无执行」对照，不得把它们计为执行。r3 实测帧：活账本上式 → `0`；备份账本上式 → `0`。
4. 判据三（新窗口观察）：删除前 7 天观察窗内重复步 2/3 两次（间隔 ≥72h），两次均零；期间若出现任意成功执行帧 → 立即停点、重新呈裁（沉淀为施工期 gate 断言）。
5. 通过条件：三步全绿且观察窗无成功执行 → H1 入站面零依赖成立。定位方法以 plist StandardErrorPath 为准；`journalctl` 在本机不可用，禁止把该命令写进判据（macOS 统一日志 `log show --predicate 'process == "webhook"'` 实测空帧，同样不作判据）。

### 路 2 · 仓内引用面：`rg` 全仓扫 `linear-to-droid` 引用清单

**方法**：在 HEAD 7d074aa 工作树对精确字面 `linear-to-droid` 全仓 `rg`（排除前轮取证目录与本轮 evidence，避免自引用污染分母）＋对 `linear-gateway`／`Linear webhook` 作宽扫分列（它们是语义相关但非同一字面，必须分开判定，不能混计为 H1 引用）。

**本轮实测帧**（`cd ~/infraro-core && rg -n 'linear-to-droid' . --glob '!evidence/**' --glob '!.mission-research/**'`，**8 命中**（r4 计数更正：r1/r2/r3 卷宗写「7 命中」是行数误记，逐字重放该命令得 **8 行**——R-7 跨 `key-registry.toml:480` 与 `:481` 两行；7 是**表行数**，按表行 7、按输出行 8，判据须带双口径，否则逐字执行判失配；r4 重放帧见 fix 卷宗 §三），逐条如下）：

| # | 位置（current HEAD 实测行号） | 类别 | 内容摘要 | 与删除的关系 |
|---|---|---|---|---|
| R-1 | `docs/architecture/hotfix-equivalence-verdict.md:62` | 文档面 | 样例 JSON `route: "linear-to-droid"` | 历史等价判例文本，约束「文档面同步」；删 H1 后须同步更正（施工面文案，非运行时依赖） |
| R-2 | `docs/architecture/hotfix-equivalence-verdict.md:64` | 文档面 | 样例 `path: "/hooks/linear-to-droid"` | 同上 |
| R-3 | `docs/architecture/hotfix-equivalence-verdict.md:88` | 文档面 | `~/.factory/webhook/hooks.json` L3-26（linear-to-droid hook）引用 | 历史行号指针（基于旧基线）；删 H1 后失效，须同步更正 |
| R-4 | `docs/governance/external-parts-registry.md:23` | 文档面（登记册 E6 行） | `linear-to-droid` 路由指向 trigger-droid.sh（休眠，B2-5 待删） | 登记面，施工期随 #17 裁定更新（登记册更新另案/施工面，规划期零触碰） |
| R-5 | `docs/governance/external-parts-registry.md:72` | 文档面（待办区 B2-5 行） | Mac 发射段待删描述 | 同上，本条即处置依据本身 |
| R-6 | `docs/governance/external-parts-registry.md:99` | 文档面（ET-07 存在性登记） | 六条 id 在位含 `linear-to-droid` | 同上；删 H1 后 ET-07 计数 6→5 须同步 |
| R-7 | `docs/specs/key-registry.toml:480,:481` | **test-consumed（CDV-9 重归类：原写「文档面」低估耦合）**：TOML 在 `docs/specs/` 但被契约测试消费 | `X-Webhook-Token` consumer = `linear-to-droid → trigger-droid.sh`；`X-Linear-Signature` consumer = `linear-to-droid LINEAR_SIGNATURE`；**测试锚 `tests/test_key_registry_contract.py:452-462` 断言 `{"X-Webhook-Token",…,"X-Linear-Signature"} <= hook_names`——删 H1 时须把两键 `state` 标 `retired`（先例 `X-Release-Token` 同测试 `:463-467`），不能删成员，否则契约测试假红** | 密钥消费面登记＋test-consumed；删 H1 后密钥 consumer 面向量须同步（施工期密钥治理面，本 mission 零触碰）；**不再是「纯文档同步、零测试耦合」** |

宽扫 `linear-gateway|Linear webhook` 的命中（**不属 H1 字面引用，分列判定**）：
- `webhook-scripts/trigger-droid.sh:3`（头注「Linear webhook → droid exec 异步触发器」）、`:950,:952`（账本 kind=linear-gateway）、`:1156`（prompt 内 linear-gateway skill）、`:1251,:1264,:1317`（droid exec `--tag` 的 linear-gateway 元数据）、`:1544`（chain 段账本）——均为活副本的同源仓正本段，属「B2-5 待删段的代码实体」，不是外部调用方。
- `webhook-scripts/ci-failed.sh:27,:51,:80`（H3 的 Linear comment 链注释，见 §三）、`webhook-scripts/record-dispatch.sh:7,:30`（kind 默认值）、`webhook-scripts/reconcile-evolution.sh:590`（演化卡说明）、`webhook-scripts/lib/dispatch-ledger.sh:202,:237`（kind 默认值）、`tests/test_oldchain_cutover.py:*`／`tests/test_budget_gate.py:*`／`tests/test_inflight_cap_gate.py:*`／`tests/test_record_dispatch.py:*`／`tests/test_chain_trigger_evolution_guard.py:*`／`tests/test_exception_catcher.py:*`（测试面断言 linear-gateway kind 已停收／仍作历史形态）＋ `src/infra_core/engine/inflight_cap.py` 多处注释、`docs/guides/evolution-inflight-pr-cap.md:42,:76`、`docs/specs/key-registry.toml:195`。

**关键判定**：仓内**零可执行调用边**指向 H1 或 trigger-droid.sh 的 linear-gateway 段。唯一在跑的直接调用者是 `reconcile-evolution.sh:1702`（活副本；仓副本 `:1696-1698`）的 `bash "${SCRIPT_DIR}/trigger-droid.sh" create Issue "$LINEAR_REF" …`，它传 `ACTION=create` 进同一脚本的「主流程→droid exec」段（活副本 `:676` 起），**并不经过 H1 入站路由**，但其发射的 `--tag` 为 `linear-gateway`（活副本 `:1121/:1134`）且账本 kind=linear-gateway（`:790/:1426`）。因此「删 H1 路由」与「删 linear-gateway 段」不是同一动作：前者零仓内依赖；后者会切断 L5 补发腿的发射能力，须在逐件呈裁中单列（本卷登记，不自决）。施工期 P0 基线快照对平须覆盖该调用边（基线卷宗 A 段 L5 锚）。

**CDV-9 补录：读取型活依赖 `src/infra_core/engine/evolution_self_audit.py`（入路 2 调用面，原卷漏项）**：该模块 `:43` `TRIGGER_DROID = FACTORY_HOME / "webhook" / "scripts" / "trigger-droid.sh"`、`:222` `def check_trigger_droid()` 读取活副本 trigger-droid.sh，`:243` `required_functions = ["resolve_issue_ref", "resolve_pr_ref"]`，缺失则 `:267` 报 `rule_id = "EVOLUTION_TRIGGER_REGRESSION"`（critical）；测试锁在 `tests/test_evolution_scanner.py:4511-4578`（4 条）。`pyproject.toml:44` 暴露 console script `infra-self-audit`，`src/infra_core/packs/memory/pack.py:105` 作 scanner 工具消费；活脚本中 `resolve_issue_ref` 定义于 `:203`、`resolve_pr_ref` `:233`，`resolve_issue_ref` 在主流程 `:692` 被调用。**判定**：它不是 linear-gateway 段的调用方（不触发 H1 发射），但**是 trigger-droid.sh 的活读取依赖**；施工删 linear-gateway 段必须保留 `resolve_issue_ref`/`resolve_pr_ref`（否则该函数在存在活副本的环境里每次自审计报 critical、4 条测试假红），须同批更新模块与其 4 测试。原卷路 3 跨段调用点清单（原三族）未含此读取方，**CDV-15 r4 已把该读取方补入路 3 步 2（四族）**，呈裁面交逐件处置计划，不自决。

**E7 活副本漂移口径**：`wc -l` 实测活副本 `~/.factory/webhook/scripts/trigger-droid.sh` **1448 行**、仓 `webhook-scripts/trigger-droid.sh` **1566 行**；活副本缺 HOOK-F-07 `_ROUTE_REPO_MEMO_FILE`（仓 `:392`）与 HOOK-F-09 `_json_tool`（仓 `:62`）。同步真源＝仓（`webhook-scripts/sync-webhook-scripts.sh:2`）；登记册 `docs/governance/external-parts-registry.md:24` 2026-12-06 已更正（#6＝①，生产活副本重同步列另案，本 mission 零触碰）。行号对照（同语义）：主流程活 `:676` ↔ 仓 `:838`；演化守卫活 `:722` ↔ 仓 `:884`；账本 kind 活 `:788-790` ↔ 仓 `:950-952`；droid exec `--tag linear-gateway` 活 `:1121/:1134/:1172` ↔ 仓 `:1251/:1264/:1317`；chain 段账本活 `:1426` ↔ 仓 `:1544`。**施工期一切行号指针须按载体分别标注（活/仓），禁止跨载体套用**；施工删段以仓为真源生成 diff，再按另案同步流程落活副本。

**施工期机械步骤（CDV-8 修复 VAL-CENSUS-003 路 2）**：
1. 扫字面（**`rg --hidden`＋`.git` 排除（CDV-8 修正＋CDV-11 r3 再修正，VAL-CENSUS-003）**）：`cd ~/infraro-core && rg -n --hidden 'linear-to-droid' . --glob '!evidence/**' --glob '!.mission-research/**' --glob '!.git/**'` → 预期 **8 行／7 行表行**（R-1..R-7 共 7 行表，其中 R-7 跨 `key-registry.toml:480` 与 `:481` 两行，实测 8 命中；CDV-8 更正：原「预期 7 命中」是行数误记，按行数应为 8、按表行数才是 7，判据须写「行数 8、表行 7」，否则逐字执行得假失配）。**CDV-11（r3）：必须同时带 `--glob '!.git/**'`**——r2 落盘版只写 `--hidden` 未排 `.git/`，逐字执行实测 **11 行**：`--hidden` 会让 rg 进入 `.git/lost-found/other/` 下 3 条含 `linear-to-droid` 字面的悬挂 blob（stated 8 vs actual 11，差额 3 行全部来自 `.git/lost-found/`，r2 卷宗未披露）；补 `--glob '!.git/**'` 后重放恰 8 行（r3 实测帧：无排除 11／加排除 8，差额＝`.git/` 3）。**8 行逐条白名单枚举（判据「命中集合 ⊆ 文档面白名单」的可判红形态，CDV-12 r3 补——原「步 4 判据」只写集合 ⊆ 白名单但从未枚举白名单，不可判红）**：R-1 `docs/architecture/hotfix-equivalence-verdict.md:62`、R-2 同文件 `:64`、R-3 同文件 `:88`、R-4 `docs/governance/external-parts-registry.md:23`、R-5 `:72`、R-6 `:99`、R-7 `docs/specs/key-registry.toml:480`＋`:481`（两行合一件，test-consumed——TOML 被 `tests/test_key_registry_contract.py:452-462` 契约测试消费，删 H1 须把两键标 `retired` 而非删成员，先例 `X-Release-Token` 同测试 `:463-467`）。任何命中不在上述 8 行之内（尤其 `src/**`、`.github/workflows/**`、`webhook-scripts/**`、`tests/**` 新增可执行命中）→ 判红停点重评。裸 `rg`（无 `--hidden`）会跳过 `.github/`，不可用于本步（r1 教训：`.github/` 命中为 0 是假阴）；本步 `--hidden`＋`.git` 排除实测 `.github/` 下 `linear-to-droid` 仍 0，判据真值成立且命令形态可证伪。
2. 扫可执行调用边：`rg -n 'trigger-droid\.sh|/hooks/linear-to-droid' webhook-scripts/ .github/ src/ tests/` → **实测 117 行／25 文件**（CDV-8 更正：原「预期仅命中 reconcile-evolution.sh:1696-1698」是对输出的误述；117 行中 **tests/ 92 行／17 个测试文件**（r4 计数更正：r3 写「18 个测试文件约 78 行」与实测不符——`rg -c 'trigger-droid\.sh|/hooks/linear-to-droid' tests/ | awk -F: '{s+=$NF} END {print s}'`＝92（**取 `$NF` 末字段：rg -c 多文件输出形为 `path:count`，误取 `$1` 会把路径当数累加，r4 重放帧两种写法对照在 fix 卷宗 §三**）、`rg -l … tests/ | wc -l`＝17，r4 重放帧见 fix 卷宗 §三）＋webhook-scripts/ 17 行（MANIFEST.sh 10＋trigger-droid.sh 自引用 3＋reconcile 2＋ci-failed 1＋trigger-release 1）＋src/ 8 行（`evolution_self_audit.py` 6 行＋extract_anchor.py docstring 1 行＋anchor_gate.py docstring 1 行；`.github/` 0 行）＝117＝92＋17＋8，r4 分桶复算帧见 fix 卷宗 §三）。判据改写为：唯一 `bash .../trigger-droid.sh create Issue …` 调用边仍是 `reconcile-evolution.sh:1696`（仓）／`:1702`（活副本），其余命中均为「测试/注释/自引用/自审计读取」，**无新增跨脚本派发调用方**；`evolution_self_audit.py` 为「读取型活依赖」单列（见下）。
3. 宽扫分列（**`rg --hidden`＋计数口径按文件路径（CDV-11 r3，VAL-CENSUS-003）**）：`rg -n --hidden 'linear-gateway' . --glob '!evidence/**' --glob '!.git/**'` → **`.github/` 下命中＝19 处（17＋2）**（按文件路径计数 `rg -l --hidden 'linear-gateway' . --glob '!evidence/**' --glob '!.git/**' | grep '\.github/'` → 2 个文件：`droid-task.yml` 17 处＋`evolution-scan.yml` 2 处，17＋2＝**19**；awk 分桶重放帧：17＋2＋1，其中第三桶是 `docs/guides/evolution-inflight-pr-cap.md:42`）。**CDV-11 更正（r3）：原记「20 行」是 substring 混计口径**——逐行 `rg -n` 经 `grep '\.github/'` 实测 20 行，但其中 1 行 path 是 `docs/guides/…`（`:42` 表格单元格内引用 `.github/workflows/droid-task.yml` 字样被 `grep '\.github/'` 二次匹配），真正的 `.github/` 真命中是 17＋2＝19 处。判据按可复现口径改写：`.github/` 下 **19 处命中、2 个文件**（两口径都记：grep 管道逐行 20＝19 真＋1 docs substring；awk 按真实 path 分桶 17＋2＋1；文件路径 2 个）。其中 `droid-task.yml` 两处活 `if:` `:296`/`:336`＋echo `:143`；裸 `rg` 仅见 1 行。CDV-8 更正（保留）：原「全部落在三类、无跨脚本派发引用」的预期漏掉 workflow 面——按 `census-gotchas` 该两处 `if:` 属不可达死代码（Validate 步 `:142-145` 只放行 `github-frontdoor`），**结论「删 H1 零依赖」不变**，但判据必须把 `.github/` 19 处纳入「workflow 死代码」第四类，不得隐藏；新增 `src/infra_core/engine/evolution_self_audit.py` 读取依赖单列（见下）。若出现新脚本调用 `trigger-droid.sh` 且携带 linear-gateway 语义 → 停点重评。
4. 判据（**CDV-12 r3 判红化改写，VAL-CENSUS-003**）：步 1 命中集合＝**上步 1 白名单 8 行逐项枚举**（R-1..R-6 文档面＋R-7 两行 test-consumed），凡新命中不在白名单 → 判红；步 2 集合恰为已知 L5 调用边（无新增）；步 3 集合＝`.github/` 19 处（文件路径 2 个）＋docs substring 1 处，有新增可执行调用方 → 判红。通过条件：三判据全绿＋本轮行号表重锚后入施工日志；文档面同步项（R-1..R-6）＋test-consumed 项（R-7）列为施工期随链更正清单，**不构成删除阻塞**（登记面更新属施工面，规划期零触碰；R-7 的密钥治理面在删 H1 时同批处理，见上表）。**stated vs actual 记录（CDV-11，r3 全量复算帧，2026-12-06）**：步 1 命令 r2 落盘形逐字重放＝11（stated 8，差额 `.git/lost-found/` 3 条悬挂 blob，卷宗原未披露；加 `--glob '!.git/**'` 后＝8＝stated）；步 2 `117 行／25 文件` 逐字重放＝117／25（一致，`--hidden`＋`.git` 排除变体亦 117——该扫描根不含仓根，无 `.git` 泄漏面）；步 3 逐行 20（19 真 `.github/`＋1 docs substring）、按文件路径 19／2 个文件（stated 20 混计口径已拆分）。**忽略树盲区披露（CDV-16 r4 补，VAL-CENSUS-003/r3 铅引 newFindings——本卷扫描含 `rg` 默认 ignore 树，`.worktrees/`（gitignored worktree 副本）与 `memory/`（gitignored 运行时记忆）不入分母；施工期复核若以 `--no-ignore` 全扫，增量如下（r4 实测帧见 fix 卷宗 §三）**：步 1（`linear-to-droid`）`--hidden --no-ignore` 57 行 vs `--hidden` 8 行，**增量 49**（`.worktrees/` 21＋`memory/` 28；逐目录 `awk` 分桶帧在 fix 卷宗）；步 3（`linear-gateway`）`--hidden --no-ignore` 743 行 vs `--hidden` 119 行（落盘命令形，不排 `.mission-research/`），**增量 624**（`.worktrees/` 568＋`memory/` 56；`.github/` 19 处两形同得，增量全部来自 worktree 副本与记忆文档）。**增量的性质（r4 逐类抽验）**：全部为 doc/comment/字符串字面（`.worktrees/` 命中是同一仓文档/代码在旧 worktree 的冻结副本，`memory/` 命中是历史会话纪要与知识库散文），**零新增真实调用边，三个判据的通过条件不因盲区翻红**；但「全仓扫描」表述须按本披露收窄为「在册跟踪树扫描（ignore 树生效）」，施工期若需穷尽 worktree/记忆面，须显式加 `--no-ignore` 并按本帧增量对平。（步 3 计数口径注：步 3 落盘命令 `--glob '!evidence/**' --glob '!.git/**'` 不排 `.mission-research/`，`--hidden` 口径逐字重放＝**119**、`--hidden --no-ignore`＝**743**（增量 624）；若按 mission 纪律加 `--glob '!.mission-research/**'`（.mission-research 不读不写），两形为 115/739（增量 624 不变）——`.mission-research` 的 4 行差在两形相减时抵消，增量数字 624 在两种命令形态下一致。）

### 路 3 · 路由面：hooks.json 其余 5 条与 H1 的依赖、trigger-droid.sh 其余职能段与 linear-gateway 段的边界

**3a 其余 5 条路由逐条依赖判定**（hooks.json 6 条，实测 id/execute-command/参数键名；未读 trigger-rule value）：

| 路由 | id → 目标脚本 | 入站参数键名（实测，不取值） | 与 H1 的依赖关系 | 判定 |
|---|---|---|---|---|
| H2 | `wiki-refresh` → `wiki-refresh.sh` | `project.git_http_url`, `repository.full_name`, `ref`, `after`；env `X-Gitlab-Token`, `X-GitHub-Event`, `X-Wiki-Token` | 无：独立 push webhook 入站，自身 `droid exec /wiki`（§三 H2） | 独立发射件，不依赖 H1；删 H1 不影响 |
| H3 | `ci-failed` → `ci-failed.sh` | `pipeline_id`, `project`, `branch`, `sha`, `commit_message`；env `X-CI-Secret` | **语义链环（CDV-4 更正）**：`ci-failed.sh:84` 写 Linear comment → Linear webhook → H1 trigger-droid（头注 `:51`）→ GAP-D `:736-744` 对 Comment.create 确定 exit 0（在 droid exec 前；r6 范围更正，见差异 #15③）。链头在 H3，**链尾经 H1 已结构性断（与 H1 是否删除无关）** | 删 H1 **不改变** H3 行为（comment 写出照旧、下游本就被 GAP-D 截断）；「链尾断供」不是独立呈裁项，L5 直接调用边才是删 H1 须单列的影响面 |
| H4 | `factory-errors` → `factory-errors.sh` | 无 args；env `count`, `errors`, `X-Error-Token` | 无：`:21` 显式 No auto-repair (droid exec removed) | 独立、无发起能力；删 H1 无影响 |
| H5 | `posthog-error` → `trigger-error-droid.sh` | `error_type`, `method`, `failed_event`, `count`, `last_seen`；env `X-Posthog-Token`, `X-ECHO-DROID` | 无：独立 PostHog 入站→`droid exec`＋`gh issue create`（`:215`）；E9 destination 终点已删，宿主侧仍接件 | 独立发射件；删 H1 无影响 |
| H6 | `ci-complete` → `trigger-ci-droid.sh` | `pr_number`, `branch`, `sha`, `status`, `repo`；env `CI_PR_NUMBER`, `CI_BRANCH`, `CI_SHA`, `CI_STATUS`, `CI_REPO`, `ECHO_DROID`（r7 键名注记（r6 minor）：3a 表 env 列原只列守卫头 `X-CI-Token`，把守卫头当 env 键——`pass-environment-to-command` 六条目的 `envname` 逐条实测为上列六枚（五 payload＋一 header ECHO_DROID），守卫头 `X-CI-Token` 是 trigger-rule match 头，不在 env 注入列表；r7 收尾锚定批更正） | 无：独立 CI 完成入站→Sessions API 注入（`:3-6,:805`）；上游 exa 链已退役，Mac 腿在跑 | 独立注入件；删 H1 无影响 |

路由面结论（CDV-4 更正）：**5 条中 5 条与 H1 无运行时依赖**；H3 的 Linear comment 链尾经 H1 后被 GAP-D 确定截断（结构性断，非「取决于 payload」），删 H1 不改变 H3。B2-5 删除前置的真实依赖面＝「零代码调用依赖＋一条仍被 L5 直接调用的 linear-gateway 发射段」；须呈裁的是「H1 路由删除」与「linear-gateway 段/L5 直接边处置」两项，**不再呈裁「H3 链尾去向」**。

**3b `trigger-droid.sh` 段边界判定**（活副本 1448 行实测段锚）：

| 段 | 活副本行锚 | 职能 | 与 linear-gateway 段边界 | 删 H1 后是否保留 |
|---|---|---|---|---|
| 头部/参数/配置/日志 | `:1-29` | 入参 `ACTION TYPE ISSUE_REF ISSUE_UUID TEAM_KEY ISSUE_TITLE`；`WEBHOOK_BASE` 等 | 共享基础设施，非发射段本身 | 保留（若 linear-gateway 段删，入参面按施工 diff 收敛） |
| 状态同步/心跳 | `:30-105` | status 文件、per-issue heartbeat | 观测面，无发起能力 | 保留（观测类） |
| ECHO_DROID/PostHog | `:106-116` | dry-run 警告、遥测 | 通用守卫面 | 保留 |
| 演化卡通道守卫 | `:117-120` | `evolution_reject_or_pass` 识别库 | 在 `:722` 被主流程调用；链段 `:1409` 也调用 | 保留（守卫面，除链段调用点） |
| with_timeout／取钥／UUID/REF/PR 解析／仓库路由 | `:121-321` | 工具函数层 | 被主流程与链段共用 | 保留（工具层） |
| Linear comment 回写／Gate A | `:321-621` | 回写与状态门禁 | 通用写回面 | 保留 |
| H4 GitHub Issue fallback | `:621-675` | `gh issue create`（`:662`）失败回写 | 与主流程同链路，但属失败兜底观测/回写 | 保留（待裁项，本卷只标边界） |
| **主流程（linear-gateway 发射段）** | `:676-892` | `ACTION` 解析→守卫→team 白名单→事件过滤→防风暴→账本 `:788-790`→锁 `:800+`→In Progress | **即 B2-5 待删段的核心入口** | 删 H1 后仍需 L5 直接调用（`:1702` 走 `ACTION=create`）；**不可整段删** |
| **异步 droid exec 段** | `:893-1362` | `process_one_issue`→`droid exec --auto high`（实际调用行 `:1117/:1131/:1169`；原 `:1116` 是注释、`:1129` 是 `else`）＋`--tag linear-gateway`（`:1121/:1134/:1172`） | 发射实体；`--tag` 元数据标 linear-gateway | 与 H1 删除无直接关联；tag 口径随 #17 呈裁 |
| **CHAIN-TRIGGER 链段** | `:1363-1442` | 查询同队 queued 卡→演化守卫 `:1409`→账本 `:1426`→`process_one_issue` 循环 | **链头在 trigger-droid 自身，链尾经 Linear 回环**；H3 的 comment 链最终汇入本段 | 删 H1 后 H3 comment 链尾断，但本段仍可由 L5 直接调用触发；须逐件呈裁 |
| 尾部锁写/PID | `:1443-1448` | subshell PID 写锁文件、exit 0 | 通用并发面 | 保留 |

边界判据一句话：**「linear-to-droid 路由（H1）」是可删的入站面；「trigger-droid.sh linear-gateway 段」是仍被 L5 直接调用的发射面，两者并非同义**。册面 `:24` 写「含 linear-gateway 本地发射段」是职能描述，不意味着删除 H1 即可整段清零；施工期须把「H1 路由条目删除」与「linear-gateway 段处置」拆成两项断言，否则行为冻结对平（A-P2-02 式）无法成立。

**施工期机械步骤**：
1. 路由解耦（**r4 按真实结构改写（CDV-14，VAL-CENSUS-003）：r3 落盘形读的 `trigger-rule.match.rules`/`match.environment` 两键在本仓 hooks.json 六条目中全部不存在（`python3` 逐条核 `match` 键集＝{parameter,type,value}，rules/environment 零命中），逐字执行只能对全部 6 条路由打印空表（`args: [] | env: []`，r4 重放帧见 fix 卷宗 §三）——该形下「参数键名对照」根本做不了，且空输出静默通过＝永久绿**）。本仓 hooks.json 真实结构＝`trigger-rule.and[]`／`trigger-rule.or[]`（条件数组，每元素含 `match.parameter.{source,name}`＋`type`＋`value`；**r4/五轮注记（CDV-17）：and/or 组可嵌套——wiki-refresh 的 `or[]` 第二元素本身是嵌套 `and[]` 组，嵌套组内元素同样带 `match`，解析器须递归下钻，只读顶层会丢嵌套组守卫头**）＋参数经 `pass-arguments-to-command`（argv，元素 `{source,name}`）与 `pass-environment-to-command`（env，元素 `{source,name,envname}`）传递。白名单只读解析命令（id/execute-command/参数键名/守卫头 source:name 形，零 value 泄漏；`value` 键与 `pass-environment-to-command` 的 envname→值一律不读）：

   ```bash
   HOOKS="$HOME/.factory/webhook/hooks.json" python3 -c '
   import json, os
   d = json.load(open(os.environ["HOOKS"]))
   def walk(node, guard):
       if not isinstance(node, dict):
           return
       m = node.get("match")
       if isinstance(m, dict):
           p = m.get("parameter", {})
           if p.get("name"):
               guard.append(p.get("source", "") + ":" + p.get("name", ""))
       for key in ("and", "or"):
           for child in node.get(key) or []:
               walk(child, guard)
   for h in d:
       guard = []
       walk(h.get("trigger-rule", {}), guard)
       args = [(a.get("source",""), a.get("name","")) for a in (h.get("pass-arguments-to-command") or [])]
       envs = [(e.get("source",""), e.get("name","")) for e in (h.get("pass-environment-to-command") or [])]
       print("id:", h["id"], "| exec:", h.get("execute-command",""),
             "| guard:", guard, "| args:", args, "| env:", envs)
   '
   ```

   **解析器两处修复注记（r4/五轮，fix-m1-ut-round4，VAL-CENSUS-003）**：①**递归遍历 and/or 嵌套组**——r4 落盘形只读 trigger-rule 顶层 `and[]`/`or[]` 元素，wiki-refresh 的 trigger-rule 是 `or:[{match X-Gitlab-Token},{and:[{match X-GitHub-Event},{match X-Wiki-Token}]}]`（嵌套 and 组），顶层遍历跳过嵌套组致守卫头只出 `X-Gitlab-Token`（丢 `X-GitHub-Event`/`X-Wiki-Token` 两枚）；r4/五轮改 `walk()` 递归（命中 match 即收，遇 and/or 组下钻），六路由守卫头完整非空输出。②**删尾部 `sed -E 's/(X-[A-Za-z-]+ Token|Secret)[^,]*/<token-field>/g'`**——python 段从不打印任何 value（只打 source:name 键名），sed 无的放矢；且该 sed 模式会把**守卫头字段名本身**（如 `header:X-CI-Secret` 的名字部分）当脱敏目标吞到下一个逗号，实测 r4 落盘形逐字重放 H3 行被蚀成 `guard: ['header:X-CI-<token-field>, 'pipeline_id'), …`（args 列表被吞穿到下一逗号）、env 行同样被蚀——整行对照 3a 表判失配。五轮重放帧：r4 落盘形（顶层遍历＋sed）vs 本形（递归、无 sed）逐字执行对照在 fix 卷宗 §三。

   输出为 6 条路由的 id/execute-command/守卫头/argv 键名/env 键名（source:name 形）；逐条对照上表 3a 判据：H2/H4/H5/H6 目标脚本内 `rg -n 'trigger-droid|linear-to-droid|linear-gateway'` 零命中 → 解耦成立；H3 命中 `:51,:64,:80` 三行注释链（r6/五轮锚更正：原记 `:51,:80` 两处漏 `:64`——逐行回读实测三处均为 trigger-droid 链注释，`:64` 是去重键空间注释行）→ 标语义依赖。r4/五轮实测帧（本形逐字重放，fix 卷宗 §三）：输出 6 条（H1..H6；守卫头 H1 `header:X-Webhook-Token`、H2 `header:X-Gitlab-Token`＋`header:X-GitHub-Event`＋`header:X-Wiki-Token`（递归取到嵌套 and 组两枚）、H3 `header:X-CI-Secret`、H4 `header:X-Error-Token`、H5 `header:X-Posthog-Token`、H6 `header:X-CI-Token`；argv/env 键名与 3a 表逐条一致，全部取自 `pass-arguments-to-command`/`pass-environment-to-command` 白名单字段，零 value 泄漏）。
2. 段边界：`awk '{printf "%4d %s\n", NR, $0}' "$HOME/.factory/webhook/scripts/trigger-droid.sh"` 只读打印，按上表行锚逐段核对；判据：待删段集合与保留段集合无函数级交叉引用（跨段调用点清单＝`evolution_reject_or_pass` `:722/:1409`、`process_one_issue` 定义 `:972`/chain 调用 `:1434`（r6/五轮锚更正：原记「`:968+`」实为注释区起点——`:966-971` 是函数头注释块、`:972` 是 `process_one_issue() {` 定义行；原记 chain `:1436` 是 CHAIN-TRIGGER 完成日志行，调用行实测 `:1434`；`awk NR` 逐行回读帧见 fix 卷宗）、`ledger_*` `:788-790/:1426` 三族，**＋第四族读取方（CDV-15 r4 补，VAL-CENSUS-003）：`src/infra_core/engine/evolution_self_audit.py` 经 `:43` `TRIGGER_DROID = FACTORY_HOME / "webhook" / "scripts" / "trigger-droid.sh"` 活读取该脚本，`:222` `def check_trigger_droid()` 校验 `:243` `required_functions = ["resolve_issue_ref", "resolve_pr_ref"]` 在位、缺失则 `:267` 报 `EVOLUTION_TRIGGER_REGRESSION`（critical）——r2/r3 只把它入路 2、未入路 3 跨段调用点清单，同一失败点连续两轮残留，r4 补入；测试锁 `tests/test_evolution_scanner.py:4511-4578` 4 条（`test_check_trigger_droid_detects_missing_function`/`_all_functions_present`/`_stabilization_retry_recovers`/`_missing_function_persists`，r4 逐条回读）**），施工 diff 须逐点处理（四族）；删 linear-gateway 段时必须保留 `resolve_issue_ref`/`resolve_pr_ref`（活副本锚 `:203`/`:233`；仓锚 `:334`/`:364`——双载体行号分别标注，禁止跨载体套用），否则该函数在存在活副本的环境里每次自审计报 critical、4 条测试假红。
3. 调用边复核：`rg -n 'bash .*trigger-droid\.sh|trigger-droid\.sh.*create' webhook-scripts/` → 预期恰 1 条（L5 `:1696-1698`）；判据：删 H1 后该调用仍走 `ACTION=create` 主流程，行为冻结重放须含此入口。
4. 通过条件：三判据全绿且「H3 语义链尾依赖」与「L5 直接调用边」两条影响项写入施工期行为冻结例外表 → 路由面证明设计成立；本卷不替大哥裁定 H3/H1 的最终处置。

---

## 二、E8 八件 Mac-only 运行件逐件细核

**八件身份**（本轮 `comm -23` 实测：`~/.factory/webhook/scripts/` 下 `*.py`/`*.sh` 23 件 vs 仓 `webhook-scripts/` 18 件，去 bak/pycache 后 Mac-only 7 件＋册面 E8 第 8 件 `README.md`＝8；与普查卷宗面六一致）：

| # | 件 | 职能（源码锚） | 触发面（实测） | 发起能力判定＋证据锚 | 本阶段验证方法（施工期可机械复现，本轮未执行脚本） |
|---|---|---|---|---|---|
| E8-1 | `anchor_gate.py`（164 行） | 头注 `:1-8`：从 gh issue list JSON 提取 linear-linkback anchor，输出首个匹配 target 的 issue number；委托 `extract_anchor.py` | 由 compensate-layer 脚本以 stdin 管道调用（仓正本同名件）；非 webhook 路由目标 | **否**：全文零 `droid exec`／`gh issue create`／`workflow`／`curl POST`；仅 `stdin→stdout` 纯函数 | `rg -n 'droid exec|gh issue create|workflow|curl.*POST|subprocess' anchor_gate.py` → 零命中；与仓正本 `git diff` 对平（施工期） |
| E8-2 | `extract_anchor.py`（111 行） | 头注 `:1-8`：`evolution_utils.extract_linkback_anchor()` 的 CLI wrapper，`extract_anchor.py issue <number> <repo>` | `reconcile-evolution.sh`／`trigger-droid.sh` 引用（仓 `:69` MANIFEST 同链部署注）；命令行工具 | **否**：只读 issue/PR comments 提取锚，零 exec/派发调用 | 同上 rg 零命中；`Usage:` 块 `:7-9` 只读语义帧 |
| E8-3 | `evolution_adapters.py`（432 行） | 头注 `:1`：把 audit tool 输出转成 Finding-compatible dicts | 工具模块，供 reconcile/heartbeat 调用（无 CLI 入口） | **否**：全文零 exec/派发入口（rg 命中 0） | `rg -n 'droid exec|gh issue create|workflow|curl.*POST|if __name__' evolution_adapters.py` → 零命中；调用方清单以 `rg 'evolution_adapters' webhook-scripts/` 反查（纯 import 消费） |
| E8-4 | `evolution_utils.py`（2145 行，Mac 活副本） | 头注 `:1` scanner 工具函数库（含 `subprocess` import） | 工具模块，被 scanner/reconcile import | **否（派发/触发 Initiation）**：CDV-6 判据重导（CIF-22 调用点清单 rg 实扫复核＋**CIF-22b r4 真实形重导**）——漂移的 Mac 活副本 `~/.factory/webhook/scripts/evolution_utils.py` **实有** `gh issue close`／`gh issue comment` 写调用（**`rg -n '"gh", "issue"'` 单行模式实扫 argv 起行四处：`:1034`（close，`_close_issue` 内）、`:1685`（`gh issue view` 只读，非写）、`:2115`（comment）、`:2122`（close）；`"gh",` 在 `:1822` 单独起行（裸 `"gh",`、`"issue"` 在 `:1823` 才出现——**r4/五轮 R-8 复核帧：`awk NR` 逐行回读实测 `:1821` `[`、`:1822` `"gh",`、`:1823` `"issue",`、`:1824` `"comment",`；r4 卷宗正文写 `:1824` 是错位锚，正确锚＝`:1823`，五轮按帧更正**）故 rg 单行模式匹配不到，该处为第五处 comment 写调用的**跨行展开**段 `:1822-1831`；跨行展开共两处：`:1428-1434`（comment+body）、`:1761-1767`（close+comment）——r2/r3 写「argv 起行五处含 :1822」不可复现（rg 单行实扫恰四处），r4 按实扫口径重导，以 `subprocess.run` 上下文逐处核对为准**，均为 `subprocess.run([...])` 的 GitHub issue 写操作）；**但这些是 issue 关闭/评论写（＋一处 view 只读），不是「发起新动作/派发/触发/补发/路由决策」**——全文零 `droid exec`／`gh workflow run`／`repository_dispatch`／`gh issue create`（rg exit 1，r4 复核），故「无派发发起能力」结论不变，旧判据（只查 `droid exec|gh issue create|workflow run` 得零命中就断言「全文件零 subprocess 派发」）是**假阴性**，不成立 | `rg -n 'droid exec|gh workflow run|repository_dispatch|gh issue create' ~/.factory/webhook/scripts/evolution_utils.py` → 零命中（成立）；**另须 `rg -n '"gh", "issue"|subprocess.run' …` 核 argv 起行四处 :1034/:1685/:2115/:2122（＋:1685 view 只读）与跨行展开两段 :1428-1434/:1761-1767、第五处跨行段 :1822-1831 逐处，确认是 close/comment/view 而非 create/dispatch（CDV-6 修正判据＋CIF-22/CIF-22b rg 实扫清单，杜绝假阴性）；判据口径以「能否发起新动作」为准，issue 写回≠派发触发** |
| E8-5 | `factory-errors.sh`（23 行） | `:2`「接收错误列表并记录日志（不自动修复）」；`:3` 人工确认后交互处理；`:21` `No auto-repair (droid exec removed)` | hooks.json H4 `factory-errors` 路由（本地入站）；HTTP 返回 accepted | **否**：全文 23 行只 `log()`＋`echo`；零 exec/派发 | `awk '{printf...}' factory-errors.sh` 全读帧（本轮已读）；rg 零命中；H4 路由存在但只记录 |
| E8-6 | `gateway-patrol-probe.sh`（92 行） | `:2`「node1 Kong 网关只读健康探测」；`:3` 单行 JSON 输出，SSH 失败 `{"probe_error":"ssh_failed"}`；`:4` 由 gateway-patrol.sh（L4，30min）调用 | L4 下游；可手动执行 | **否（只读探测）**：SSH 远端执行只读 Python，零本地 exec/dispatch；**新发现属性**：远端可读但本轮未执行、不判在跑行为（普查卷宗差异 #8） | `rg -n 'droid exec|gh issue create|curl.*POST|workflow' gateway-patrol-probe.sh` → 零命中；ssh 命令体逐行只读检查（施工期，本轮不执行脚本） |
| E8-7 | `test-m5-rebinding.sh`（527 行） | `:4-8` 头注：Stubbed behavior tests，4 条路径保留为手动集成场景文档；`:105-107`／`:371-373` 的 `droid exec` 为 STUB 字符串与测试断言，非真实调用 | 仅手动/单测；自动化不调用（头注明述） | **否（测试桩）**：所有 `droid exec` 字面在引号/注释/`[STUB]` 回显内，无真实二进制调用；执行不发起外部动作 | `rg -n 'droid exec' test-m5-rebinding.sh` 逐命中核上下文（本卷已核 `:105-107,:371-373` 三处均 stub）；`rg -n '^\s*"\$DROID_BIN"|\bexec\b'` 零真实调用 |
| E8-8 | `README.md`（263 行） | `:1`「Webhook Pipeline Scripts」；`:12` 架构图描述触发链；`:47-78` trigger-droid 说明含历史 fallback/chain 描述；`:86-99` trigger-ci-droid 说明含历史 fallback 描述 | 文档，无触发面 | **否**：Markdown 文本，零可执行代码 | 文件类型判定＋`rg -n '^```|^#'` 结构检查；文档面同步项：`:86-99` 关于 trigger-ci-droid fallback `droid exec --mission` 的描述已与现行 `:104-107`「执行体已删」失准，施工期随链更正（差异登记，不自改） |

**第九阶段按组覆盖→本阶段逐件点名**：以上 8 件均沿普查卷宗面六身份逐件给出职能/触发面/发起能力判定＋验证方法；零新发现件（八件身份与册面 `:25,:57` 口径一致）。注意 E8-8 README 的历史描述漂移与 E8-7 的 stub 假阳性：验证方法必须按上下文判读，不能只看 `droid exec` 字面计数。

---

## 三、H2–H6 目标脚本逐件发起能力判定表（H2/H3 动作链完整细核）

分母＝hooks.json 6 条（H1 见 §一）。本轮逐件读活副本源码，未执行任何脚本。

### H2 `wiki-refresh.sh` — 在跑图外发射件（动作链完整细核）

**入站面**：hooks.json H2，参数 `project.git_http_url`／`repository.full_name`／`ref`／`after`，env `X-Gitlab-Token`／`X-GitHub-Event`／`X-Wiki-Token`（只取键名，未读 value）。头注 `:2`「GitLab/GitHub push webhook → 本机 droid 执行 /wiki」；`:3` 立即返回 accepted、后台执行。

**动作链（源码锚，活副本 186 行全读）**：
1. `:16-31` 参数解析＋payload 源检测（github/gitlab/unknown）；`:48-51` 非 main 分支直接 SKIP。
2. `:58-106` `route_repo()`：按 `repositories.yml` 的 `githubRepo`／`gitlabProject` 映射解析本地 `repoPath`；`:110-114` 路由失败 exit 1。
3. `:124-132` `flock` 互斥（每 repo 一锁）；`:135-142` `git pull origin main`，拉取失败明确「Will not start droid /wiki to avoid working with stale code」。
4. `:148-169` 派发账本接线：`ledger_budget_check "wiki-refresh" "wiki-refresh"`（`:160`）、`ledger_claim … kind=wiki-refresh`（`:163`）、`ledger_append … dispatch_attempted`（`:165`）；rc=2 fail-open 继续。
5. **发射实体** `:171-176`：后台子 shell 内 `DROID_OUTPUT=$("${DROID_BIN:-$(command -v droid || echo /usr/local/bin/droid)}" exec --auto high "/wiki" 2>&1)`。**调用形态**：非 `--mission`，`--auto high`，prompt 字面 `"/wiki"`；目标＝本机 droid CLI 进程（路径动态解析），作用于路由出的本地 repo CWD（`:135 cd "$REPO_PATH"`）；无 `--tag`、无 `repository_dispatch`／`gh workflow run`。`:183-185` 后台化＋返回 PID，主进程 exit 0。
6. 执行证据窗口（CDV-6 更正）：`~/.../logs/wiki-refresh-${TIMESTAMP}.log*`；本轮 `find logs -maxdepth 1 -name 'wiki-refresh-*.log*' -newermt 2026-10-07` → **119 件**（10-08..10-19 的 `.log.gz` 轮转日志，webhook-hygiene 会 gzip 轮转文件）。内容核对：25 条 `ERROR: Cannot route payload to valid local path`、其余 `SKIP: branch=… is not main`，**无一条到达 `:174` 的 droid exec**（唯一 `droid` 子串是分支名）。旧帧 `find -name 'wiki-refresh-*.log'` → 0 件是 glob 假象，不是「无执行日志」，也不是 TTL 清理猜测。纠正：H2 在 10-07 后**确实执行了 119 次**，但均在路由/分支门禁处退出，能力判定「在跑（能发起）」不变；执行事实与能力判定分列。H3 的 `ci-failed-*` 在任何 glob 下均为 0 件。

**发起能力判定**：**能（在跑图外发射件）**——`:174-176` 直接 `droid exec` 是本发射实体，账本 `:165` 标 dispatch_attempted；与普查卷宗判定一致。

**处置前置证据（FX-7a 更正）**（供 plan 章四要素）：入口 hooks.json H2 路由＋`:2` 头注＋`:174-176` 发射码＋`:165` 账本码＋**119 件 10-07 后 `.log.gz` 执行帧（本卷 §二-6／§八-6；旧 `logs/` 空帧是 `-name '*.log'` glob 假象，不成立）**；处置须保证行为冻结对平（A-P2-02 式）：删除/迁入时该 `droid exec --auto high "/wiki"` 调用形态与 repo 路由语义须有等价机械证据，不能只删路由留脚本或反之。旧句「`logs/` 空帧（观察值）」作废，以本句＋`:168`、`:241` 为准。

### H3 `ci-failed.sh` — 在跑图外链头发射件（Linear commentCreate 出站面与回环链完整细核）

**入站面**：hooks.json H3，参数 `pipeline_id`/`project`/`branch`/`sha`/`commit_message`，env `X-CI-Secret`；头注 `:3` CI failed webhook handler；`:4` 由 hooks.json（历史行 216）路由，当 ISSUE_ID 未设时。

**动作链（源码锚，活副本 91 行全读）**：
1. `:19-23` PostHog 事件上报（观测面）；`:25` 记录 pipeline/project/branch/sha。
2. `:28-37` `op_get_field "$OP_VAULT_SEVER" "uxsq45aoumghdysj3r5fe2fvqm" "凭据"` 取 Linear API key（本轮未取钥、未执行）；空则 exit 1。
3. `:41-46` `ISSUE_ID` 由入参 env 提供，缺省回落 legacy 硬编码 UUID（注释标 INFRA-5 legacy fallback）。
4. `:50-78` 派发账本：`:51` 头注明确「本脚本派发形态 = Linear comment → Linear webhook → trigger-droid（链式头）」；`:67` 独立 uuid4；`:69` `ledger_budget_check "ci-failed"`；`:72` `ledger_claim … kind=ci-failed`；`:74` `ledger_append … dispatch_attempted`；rc=2 fail-open 继续。注释 `:63-66` **明确不借 card UUID 作 claim 键**（避免废掉 trigger-droid 去重保护）。
5. **出站面（发射实体）** `:82-87`：构造 `COMMENT_BODY`（默认中文「CI 流水线失败，请修复…」），`curl -s -X POST https://api.linear.app/graphql -H "Authorization: $LINEAR_API_KEY" -H "Content-Type: application/json" -d '{"query":"mutation { commentCreate(input: { issueId: …, body: … }) { success } }"}' >> "$LOG_FILE" 2>&1`。**调用形态**：GraphQL mutation `commentCreate`，目标 `api.linear.app/graphql`，写 Linear issue comment（**不是**本地 droid exec，也非 `gh workflow run`）；`:89` 记「Comment posted to Linear issue via webhook」。
6. **回环链**：Linear comment 写入 → Linear platform 发 `Comment.create` webhook → H1 `linear-to-droid` 入站 → `trigger-droid.sh` `:676` 主流程 → `_json_tool`/UUID→REF 反查 → `evolution_reject_or_pass`（`:722`）→ 账本（`:788-790`）→ 锁 → `droid exec --tag linear-gateway`（`:1121/:1134`）。**GAP-D 确定死（CDV-4 更正）**：trigger-droid 活副本 `:736-744`（仓 `:898-906`；r6/五轮范围更正：原记 `:736-742` 漏收尾 `fi` 行——活副本逐行回读 `:736` 注释起、`:741` `if`、`:742` log、`:743` `exit 0`、`:744` `fi`，块实跨 `:736-744`）是 `if [ "$TYPE" = "Comment" ] && [ "$ACTION" = "create" ]; then …; exit 0; fi`，无条件、先于账本（`:788`）、锁（`:800`）与 `droid exec`（`:1117`）；H1 的 hooks.json 把 `payload:action` 传 argv[1]、`payload:type` 传 argv[2]（活副本与 2026-11-10 冻结副本顺序一致），脚本 `:12-13` 读 `ACTION=$1 TYPE=$2`。Linear commentCreate 必然 type=Comment／action=create，故经 H1 送达的 Comment.create **确定被 GAP-D 在 droid exec 前 exit 0**，与 payload 细节无关。结论：H3 是独立的 commentCreate 发射头，其经 H1→droid exec 的链尾按构造已死；删 H1 不改变 H3 的 comment 写出行为。旧表述「取决于 payload 形态（需施工期以实测 payload 判定）」撤回。册面 `:72` 判「入站 10-07 后零执行」与链头写 comment 不矛盾。
7. 执行证据窗口：`~/.../logs/ci-failed-${TIMESTAMP}.log`；本轮 `find logs -name 'ci-failed-*.log' -newermt 2026-10-07` → **0 件**；webhook-stderr.log 中 H3 入站帧存在（`ci-failed got matched` 于 2026-11-21 05:33:15 本地探针，trigger-rule 不满足未触发），**无真实 commentCreate 成功帧可引用**（本卷不造取证面）。

**发起能力判定**：**能（在跑图外链头发射件）**——`:84-87` curl POST 是真实出站写操作，触发 Linear 平台事件；下游经 H1 的 droid exec 腿由 GAP-D 确定截断（CDV-4），不改变「本脚本发起 comment」的判定。与普查卷宗判定一致。

**处置前置证据**：H3 路由＋`:51` 链头注释＋`:84-87` GraphQL commentCreate 出站码＋`:72-74` 账本码＋H1 路 1 零执行帧＋trigger-droid `:736-744` GAP-D 确定死（CDV-4；r6 范围更正 `:736-742`→`:736-744`，含 `fi` 收尾行）。**传导更正（CDV-4）**：「链尾 H1 删除后 comment 写了但无人消费」不是独立呈裁项——GAP-D 已使 H1 对 Comment.create 在 droid exec 前 exit 0，删 H1 不改变 H3 行为；`plan-per-item-disposition` 的 B2-5 拆分须把「H1 路由条目删除」与「linear-gateway 段（L5 直接调用边）处置」列为两项独立呈裁，**不得**再列「H3 链尾去向」第三项。

### H4 / H5 / H6 逐件细核（沿普查卷宗判定，本轮读码复核）

| 目标 | 脚本（活副本锚） | 触发面 | 发起能力判定＋证据锚 | 处置前置证据 |
|---|---|---|---|---|
| H4 `factory-errors` | `factory-errors.sh`（**Mac-only，仓内零受跟踪副本——r6/五轮载体注记：`git cat-file -e HEAD:webhook-scripts/factory-errors.sh` exit 128，该脚本只存在于 `~/.factory/webhook/scripts/`（23 行），本卷所有锚均活副本**） 23 行全读：`:2` 头注不自动修复；`:21` `No auto-repair (droid exec removed)`；`:23` `auto_repair:false` | hooks.json H4 本地入站 | **否**：全文零 exec/dispatch；只 log＋HTTP accepted | H4 路由存在但无发射实体；施工期默认留置（证无能力路径），行为冻结无回归风险 |
| H5 `posthog-error` | `trigger-error-droid.sh`：`:3` 头注 PostHog webhook → droid exec；`:215` `gh issue create`（droid exec crash 时失败回写）；`--tag error-gateway` 在 `:319`、droid exec 实体在 `:323`（`:272` 只是异步段标题注释，原锚 imprecise） | hooks.json H5；E9 destination 终点已删，宿主侧仍接件（悬空投递） | **能**：发射实体在 `:323`；失败回写 `:215` 亦为出站位 | E9 已删但 H5 仍接件；处置须区分「宿主路由保留/删除」与「上游 destination 死供」两层，呈裁不预决 |
| H6 `ci-complete` | `trigger-ci-droid.sh`：`:3-6` 头注 Sessions API 注入；`:805` `curl … -X POST "$API_URL"`（**活副本锚——r6/五轮载体注记：仓副本同腿 POST 行在 `:784`（仓 926 行 vs 活 981 行载体差——r7 行数更正：原写「仓 786+ 行 vs 活 1448 行」，`wc -l` 实测仓副本 926 行、活副本 981 行，"1448 行"是 trigger-droid.sh 的载体数误窜；r7 收尾锚定批更正），跨载体引用须各自标注**）；`:104-107` 头注明「执行体已删（fallback droid 派发随 VAL-M1-008 移除）」 | hooks.json H6；上游 exa 链已退役，Mac 腿在跑注入 | **能（注入腿）**：`:805` POST 到 Sessions API，属动作发起（注入消息→会话行为）；非 droid exec 派发但仍是图外发射面 | README `:86-99` 的 fallback `droid exec --mission` 描述已失实（差异登记 E8-8）；处置前置须按现行 `:104-107` 口径，不照抄 README |

**H2–H6 判定表汇总**：H2 能（直接 droid exec，在跑）／H3 能（Linear commentCreate 链头，在跑）／H4 否（仅记录，在跑）／H5 能（droid exec＋gh issue create，在跑／上游悬空）／H6 能（Sessions API 注入，在跑；fallback 已删）。全部带源码行锚，零只引登记册文字。

---

## 四、E4 CF 中继发起能力核（无派发代码的验证方法设计，不新造取证面）

**口径来源（既有只读实测帧与登记册，本轮不新开 CF 取证）**：普查卷宗面五账号3 live `GET /accounts/0a14f655…/workers/scripts` → HTTP 200 success=true count=3（`droid-review-gateway`／`cf-pages-site`／`droid-test-gateway`）；`GET .../workers/scripts/droid-review-gateway/domains` → 1 条 `gh.lumivane.dpdns.org`；登记册 `docs/governance/external-parts-registry.md:12,:21` 载 E4＝`droid-review-gateway`×2＋`droid-test-gateway`×1、判「无派发代码（本轮 grep 死证），保留」。

**证据锚（既有，非本轮新造）**：仓内同形代理 `cf/gh-proxy/src/worker.js:89` 唯一入口 `async fetch(request, env, ctx)`，`:95-126` 三层门禁（IP 白名单／PROXY_KEY／host 白名单），`:134` `await fetch(targetUrl.toString(), …)` 仅转发；`redact_secrets.sh:18-19` 仅把 `x-ci-key` 列为脱敏头（门禁头语义）；`tests/test_droid_review_byom_tailnet.py:33` 注「入口网关门禁职责」。全仓 `rg 'droid exec|workflow run|repository_dispatch|gh issue create' cf/ src/infra_core/engine/droid_review/redact_secrets.sh` → 零命中（本轮复核；`src/infra_core/engine/droid_review/run_lead.sh:304`／`run_validator.sh:316` 的 droid exec 属仓内 CI 执行体，非 CF worker 代码，分列不混算）。

**发起能力判定**：**否（推断，非直证；CDV-5 限定）**——`cf/gh-proxy/src/worker.js` 是 E3（`github` worker）的代码，**不是 E4 的 `droid-review-gateway`／`droid-test-gateway` 源码**；`rg -n 'droid-review-gateway|droid-test-gateway' cf/` → 0 命中，E4 部署源码不在本仓。故「E4 无派发代码」是**来自异 worker 同形码证＋仓内零 E4 派发字面＋live 存在性帧的推断**，不是对 E4 源码的直证。账号1 两份实例按 #2=② 以登记册为据标待核，不因账号1 token 受阻把「未能复验」读成「有派发能力」。

**施工期复核路径（验证方法设计，不新造取证面）**：
1. 静态核：命令 `rg -n 'droid exec|gh (issue|workflow|pr)|repository_dispatch|new DurableObject|fetch\(.*(discord|slack|linear)' cf/ src/infra_core/engine/droid_review/redact_secrets.sh` → 预期零命中；判据：CF 侧代码只有 `fetch` 转发与门禁，无动作发起原语。
2. 同形码证：命令 `sed -n '89,140p' cf/gh-proxy/src/worker.js` → 判据：入口仅 `async fetch`，三层门禁在前、`:134` 转发在后，无旁路发射。
3. 动态/配置核（既有帧复用，不新 API）：字段 `docs/governance/external-parts-registry.md:12,:21` 与 census-initiator-fresh 面五 live GET 帧；判据：live 3 件与册面 4 实例（账号1 两份待核＋账号3 两份）无冲突；域名绑定只指向 HTTP 反代，不构成派发面。**源码直证缺口（CDV-5）**：E4 部署源码不在仓内，步 1/2 的「零命中」只覆盖同形件（E3），不覆盖 E4 本体；施工期必须新增一步——以只读 `GET /accounts/{id}/workers/scripts/{name}`（CF 仅 HTTPS GET 边界内）取回 `droid-review-gateway`／`droid-test-gateway` 部署源码内容，再对其跑同形 rg；取不到则 E4 保持推断＋待核，不得升级为「已证无派发代码」。
4. 通过条件（更正）：步 1/2 零命中＋步 3 册面对平＋上述源码 GET 直证零派发字面 → E4「无派发代码」方可成立并走「证无发起能力留置」路径；源码未取回时维持「推断、待核」，不以同形码证代替。账号1 两份实例保持待核标注，不以本判定代替其 live 复验（待核解除属另案/权限面，本 mission 不索权）。

---

## 五、4 条 `com.busiji*` launchd 件「证无发起能力留置」验证方法细化

普查卷宗已逐件判四件无发起能力（N1–N4）。本卷为计划书「留置路径」提供逐件可机械复核的验证方法；本轮只读 plist／源码，未执行脚本。

| 件 | plist 实测（plutil 过滤，未读敏感值） | 目标脚本与职能 | 发起能力判定（既有＋本轮复核） | 逐件验证方法（施工期） |
|---|---|---|---|---|
| N1 `com.busiji.infra-drift-gate` | `StartInterval 3600`，`RunAtLoad true`；ProgramArguments `/bin/bash …/drift-gate.sh --repo-root ~/infra-core` | 179 行：头注 three-state drift gate；`:125-128` `git status --porcelain`；`:150-178` `sync --check`＋逐文件 `diff -q` | **否**：只读检查＋exit 0/1/2 告警，无修复、无 exec/派发；launchctl exit 2 是漂移告警观测值 | `rg -n 'droid exec|gh issue create|curl.*POST|workflow|trigger-droid|launchctl (kickstart|bootout)' drift-gate.sh` → 零命中；`sed -n '125,178p'` 帧核对三态只读；复核 `plutil -extract ProgramArguments` 仅含 `--repo-root` 只读参数 |
| N2 `com.busiji.memory-dr-backup` | `StartCalendarInterval Hour=2 Minute=30`；ProgramArguments `/bin/bash ~/.factory/backup/memory-dr-backup.sh` | 214 行：头注 `:1-5` restic 端到端加密备份到 CF R2，凭证经 mktemp 0600 中转；`:142` 备份 webhook-scripts 目录；`:149` `ENUM_CMD=evolve_cli.py backup-paths` | **否**：数据流本机→R2 为存储写，非动作派发；全文零 exec/dispatch/触发调用 | `rg -n 'droid exec|gh issue create|curl.*POST|workflow|trigger-|repository_dispatch' memory-dr-backup.sh` → 零命中；`sed -n '1,8p;140,152p'` 核数据流与枚举命令均为备份面；launchctl exit 3 观测值不作能力判据 |
| N3 `com.busiji.op-secrets-launchenv` | `RunAtLoad true`；ProgramArguments `/bin/bash ~/.config/op/launch-secrets.sh` | 14 行全读：`:3-4` `fetch-secrets-mcp.sh interactive`＋`eval "$OUT"`＋`launchctl setenv`；头注密钥仅驻留 launchd 内存 | **否**：仅环境注入，无外部动作发起；**敏感面**：禁止在验证中回显注入值，只核调用形态 | `awk '{printf "%4d %s\n",NR,$0}' launch-secrets.sh` 全读 14 行帧（本轮已读）；`rg -n 'droid exec|curl.*POST|gh |launchctl (bootout|kickstart)|osascript' launch-secrets.sh` → 1 命中 **`:4` 注释含 `launchctl kickstart`（注释非调用），故原「零命中」判据不可达；判据改为「零真实调用、命中须为注释」**；施工期只核 `fetch`+`setenv` 两原语，**禁读/打印注入值**（MCP 取钥零回显纪律） |
| N4 `com.busiji.zcode-snapshot-guard` | `StartInterval 300`，`RunAtLoad true`；ProgramArguments `/bin/bash ~/.zcode-snapshot-guard/guard.sh` | 18 行全读：`find … -exec rm -rf`＋`chflags uchg`＋写日志；本地快照目录变更时清空并锁定 | **否**：纯本地 FS 操作；`-exec rm -rf` 是 find 的本地删除原语，非 droid/gh/workflow 派发 | `awk` 全读 18 行帧（本轮已读）；`rg -n 'droid|gh |curl|workflow|trigger|ssh' guard.sh` → 零命中；核对 `-exec rm -rf` 的命令行对象为本地目录（FS 面），不误判为发射面 |

**留置路径通过条件**（四件统一）：逐件 rg 零命中＋逐件源码段帧核对＋plist ProgramArguments 只读参数（无 `--dispatch`/`--trigger` 类开关）→ 四件走「证无发起能力留置」；退出码（N1 exit 2／N2 exit 3／N3 exit 1）均为告警观测值，不参与能力判定（沿普查卷宗差异节口径）。新件若出现真实发射调用边 → 一律重判并 handoff 呈报，不静默留置。

---

## 差异与登记节

1. **H1「10-07 后零执行」需精确化**：本轮实测最后一次成功执行 10-07 03:26:31（finished 03:26:33）；10-08 后有 2 次本地 127.0.0.1 入站探针（11-21 05:33:15/05:33:53），trigger-rule 不满足未触发脚本。册面 `:72` 和普查卷宗的「零执行」应读作「零脚本执行」，路 1 判据据此写。
2. **B2-5 非字面「零依赖」（CDV-4 更正）**：H3 经 H1 的链尾由 GAP-D 确定截断，不构成对 H1 的运行时依赖；trigger-droid linear-gateway 段仍被 L5（reconcile-evolution.sh:1702）直接调用，这是唯一的真实影响面。删除前置满足的是「H1 路由零代码调用依赖＋L5 发射段处置单列呈裁」，不是无条件零影响。呈裁面拆两项，不自决。
3. **GAP-D 与 H3 回环链边界（CDV-4 更正为确定死）**：trigger-droid.sh `:736-744`（活副本；仓 `:898-906`）对 `TYPE=Comment ACTION=create` 无条件 `exit 0`（r6/五轮范围更正：原记 `:736-742`，逐行回读实测块含 `:743` `exit 0`＋`:744` `fi`，见 #2 上文同注），位于账本/锁/droid exec 之前；H1 的 action→argv[1]、type→argv[2] 传参顺序在活/冻结 hooks.json 中一致，故 H3 的 commentCreate 经 H1 送达必然被截断，与 payload 形态无关。H3→H1→droid exec 回环按构造已死；删 H1 不改变 H3 行为。「H3 链尾去向」不构成独立呈裁项，须传导 `plan-per-item-disposition` 的 B2-5 拆分更正。
4. **E7 双载体行号漂移**：活副本 1448 行／仓 1566 行；本卷所有 trigger-droid 行号均标「活副本」或「仓」，禁止跨载体套用。登记册 `:24` 已更正，生产重同步列另案（裁定 #6）。
5. **README 历史描述失实**：Mac-only `README.md:86-99` 仍写 trigger-ci-droid fallback `droid exec --mission`，与现行脚本 `:104-107`「执行体已删」冲突；登记为文档面差异，施工期随链更正，本 mission 零改。
6. **H2/H3 执行日志口径（CDV-6 更正）**：`logs/` 中 10-07 后 `wiki-refresh-*.log*` 实测 **119 件 `.log.gz`**（glob 必须写 `*.log*`；旧帧 `-name 'wiki-refresh-*.log'` → 0 是 glob 假象，非 TTL 清理），内容均为 SKIP/route ERROR，无一条到达 droid exec；`ci-failed-*.log*` 任何形态都 0 件。in-bound stderr 有 11-21 本地探针帧（trigger-rule 不满足）。不把「无到达 droid exec 的日志」读成「无能力」，也不把探针读成「执行过」；H2 有 119 次真实执行（门禁处退出）与能力判定分列。
7. **E8 身份口径**：册面 `:57` 记 Mac 活跃 28 件含 8 Mac-only＋20 同名；本轮 `comm -23` 的 Mac-only 7 件（*.py/*.sh）＋README.md＝8，与普查卷宗一致。册面 `:25` 只点名 anchor_gate 等，本卷逐件点名补齐。
8. **E4 账号1 两份实例**：按 #2=② 以册面标待核，不因本卷静态判定解除其 live 复验义务；不索权、不猜测。
9. **E4 推断来源限定（CDV-5）**：§四「无派发代码」来自 E3 同形件 `cf/gh-proxy/src/worker.js` 与仓内零 E4 字面，**不是 E4 部署源码直证**；E4 源码不在仓内，施工期须以只读 CF GET 取回后复核，未取回前不得把推断写成已证。
10. **Route 1 判据两处口径更正（CDV-2/CDV-3）**：判据一由写死月份正则改为以 `CUTOFF=2026-10-08` 逐行比较（无年份上界，2027 年仍成立）；账本零事件窗口限定 ≥2026-10-11（ledger 起点，非「全历史」），并补引 H1 历史上游 E1 删除的正向成因（冻结快照 `:893-895,:1352`＋登记册 `:18-19,:23`）。
11. **UT-r1 收敛修复（fix-m1-ut-round1，VAL-CENSUS-002/003）**：①路 1 判据一重写为**可运行 heredoc 多行脚本**（原单行 `-c` 内嵌字面 `\n` → 实测 SyntaxError exit 1，卷宗自报的 0 不可能由其产出），正则**去前导方括号锚**（`r'(\d{4})/(\d{2})/(\d{2}) '`，原 `r'\[...'` 对实形 `[webhook] 2026/...` 恒不匹配 → 永久绿），加**反事实验证**（植入一条 cutoff 后违规行，判据必须非零；本轮实测真日志 0／植入行 1）；②路 2 步 1/步 3 改 `rg --hidden`（裸 `rg` 跳过 `.github/`），计数更正（`.github/` 20 行含 droid-task.yml 17 行两处活 `if:` `:296/:336`；步 1 行数 8／表行 7；步 2 实测 117 行／25 文件）；③`evolution_self_audit.py:43/:222/:243/:267` 读取活 trigger-droid.sh、缺 `resolve_issue_ref`/`resolve_pr_ref` 报 `EVOLUTION_TRIGGER_REGRESSION`（测试锁 `tests/test_evolution_scanner.py:4511-4578`）作读取型活依赖入路 2 调用面；④R-7 从「文档面」重归类 **test-consumed**（`tests/test_key_registry_contract.py:452-462` 锁两键须 retained，删 H1 须标 retired 而非删成员）；⑤E8-4 判据重导（Mac 活副本 `evolution_utils.py:1034/:1428/:1761/:2115/:2122` 实有 `gh issue close/comment` 写调用，旧「零 subprocess 派发」判据是假阴性；结论「无派发发起能力」不变，判据改为「issue 写回≠派发触发」）。本卷再改任一行须重核兄弟卷宗引用（本卷被 `census-blocked-faces.md` 等引用）。
12. **UT-r2 收敛修复（fix-m1-ut-round2，VAL-CENSUS-003 r3）**：①**路 2 步 1 命令加 `--glob '!.git/**'`**（CDV-11）——r2 落盘版 `--hidden` 逐字重放 11 行（stated 8）：`--hidden` 进 `.git/lost-found/other/` 命中 3 条含 `linear-to-droid` 字面的悬挂 blob，r2 卷宗未披露；加 `.git` 排除后重放恰 8 行，与 stated 对平（r3 实测帧：11／8／差额 3 全在 `.git/`）；②**步 3 计数口径改按文件路径**（CDV-11）——`.github/` 下 19 处（droid-task.yml 17＋evolution-scan.yml 2）；原「20 行」是 substring 口径，第 20 处是 `docs/guides/evolution-inflight-pr-cap.md:42`（表格单元格内含 `.github/workflows/droid-task.yml` 字样被 `grep '\.github/'` 匹配的 docs 指南 substring），非 `.github/` 真命中；两口径并记（逐行 20＝19 真＋1 docs substring；按文件路径 19 处／2 文件）；③**步 4 白名单逐项枚举＋R-7 归位**（CDV-12）——原判据「命中集合 ⊆ 文档面白名单」从未枚举白名单、不可判红，现 8 行逐项列出（R-1..R-6 文档面＋R-7 `key-registry.toml:480,:481` test-consumed，归位说明：R-7 在白名单中单列标注「test-consumed，不构成删除阻塞但删 H1 须同批把两键标 retired」，与 §一 R-7 行及差异 #11④ 同口径）；④**判据二/路由解耦命令可运行化**（CDV-10）——判据二 `python3 -c "..."` 与路由解耦 `python3 -c 'import json; ...'` 两处占位命令改为可逐字执行的单行形，并补实测帧（活账本 0／备份账本 0；hooks.json 解析 6 条）；⑤**备份账本登记**（CDV-13，newFindings 顺带）——`~/.factory/webhook/status/.ledger-cleanup-backup-20261015-164751/events.jsonl` 315 行、窗口 2026-10-10..10-15、零 `trigger-droid` 源（rg exit 1 实测），入判据二作 10-11 前窗口的补账面；⑥**E8-4 第六处调用点**（CIF-22）——`evolution_utils.py:1822-1824` comment 写调用补入（`rg '"gh", "issue"'` 实扫 argv 起行 :1034/:1685/:1822/:2115/:2122，其中 :1685 是 view 只读；跨行展开 :1428-1434/:1761-1767），E8-4 行判据与普查卷宗面六行同步（**r4 更正：argv 起行实为四处** :1034/:1685/:2115/:2122，`:1822` 是跨行展开段起点非单行命中——见 #13③）。
13. **UT-r3 收敛修复（fix-m1-ut-round3，VAL-CENSUS-003 r4）**：①**路 3 步 1 解析器按真实结构改写（CDV-14）**——r3 落盘形读 `trigger-rule.match.rules`/`match.environment` 两键，本仓 hooks.json 六条目零该键（`match` 键集＝{parameter,type,value}；逐字执行六路由全部打印 `args: [] | env: []` 空表，参数键名对照做不了且空输出静默过＝永久绿）；r4 改读真实结构 `trigger-rule.and[]`/`.or[]`＋`match.parameter.{source,name}`＋`pass-arguments-to-command`/`pass-environment-to-command`，六路由守卫头/argv/env 键名**非空**输出（守卫头 H1 `header:X-Webhook-Token`、H2 `header:X-Gitlab-Token`+`header:X-Wiki-Token`、H3 `header:X-CI-Secret`、H4 `header:X-Error-Token`、H5 `header:X-Posthog-Token`、H6 `header:X-CI-Token`）；顺带 3a 表 H6 行 env 误记 `X-ECHO-DROID`→守卫头 `X-CI-Token`（X-ECHO-DROID 只是 env 注入项，r4 逐键回读）；②**路 3 步 2 补第四族读取方（CDV-15）**——`evolution_self_audit.py`（`:43`/`:222`/`:243`/`:267`，测试锁 `tests/test_evolution_scanner.py:4511-4578` 4 条）r2 只入路 2、未入路 3 跨段清单，同一失败点连续两轮残留，r4 入路 3 步 2（三族→四族）＋保留函数双载体锚（活 `:203/:233`／仓 `:334/:364`）；③**rg 帧真实形更正（CIF-22 r4 重导）**——E8-4 行「argv 起行五处 ：1034/:1685/:1822/:2115/:2122」中 `:1822` 实为跨行展开段 `:1822-1831` 起点（行面只有裸 `"gh",`，`"issue"` 在 `:1823`——**r4/五轮 R-8 复核帧：`:1821` `[`／`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`，r4 正文 `:1824` 错位，五轮按帧更正为 `:1823`**），rg 单行模式实扫 argv 起行**四处**；④**：102 命中数 7→8**（r1 起的行数误记，逐字重放 8 行＝R-7 两行；判据双口径「表行 7／输出行 8」）；⑤**：126 计数 18 文件/~78 行 → 17 文件/92 行**（`rg -c`/`rg -l` 实测 tests/ 92 行/17 文件；117 分桶复算＝92+17+8）；⑥**忽略树盲区披露（CDV-16）**——`.worktrees/`+`memory/` 的 `--no-ignore` 增量步 1 +49（21+28）、步 3 +624（568+56），全 doc/comment/字面，零新增调用边，「全仓扫描」口径收窄为「在册跟踪树」。本卷 r4 修复后行数与 stated vs actual 全帧记录见 fix 卷宗 §三。
14. **UT-r4 收敛修复（fix-m1-ut-round4，VAL-CENSUS-003 r5）**：①**路 3 步 1 解析器两处缺陷修复（r4 synthesis newFindings——r3 修复轮自己写坏的 parser）**：(a) **删尾部 sed**——r4 落盘形带 `| sed -E 's/(X-[A-Za-z-]+ Token|Secret)[^,]*/<token-field>/g'` 尾管，python 段从不打印 value，sed 无的放矢；且其模式会命中守卫头**字段名本身**（`X-CI-Secret`），把 H3 行从守卫头吞到下一逗号（逐字重放 H3 行蚀形 `guard: ['header:X-CI-<token-field>, 'pipeline_id'), …`、env 行同样被蚀），对照 3a 表判失配；修复＝整条管道删 sed 尾管。(b) **解析器递归遍历 and/or 嵌套组**——r4 落盘形只读顶层 `and[]`/`or[]` 元素，wiki-refresh 的 `or:[{X-Gitlab-Token},{and:[{X-GitHub-Event},{X-Wiki-Token}]}]` 嵌套 and 组被跳过（守卫头只出 1 枚）；修复＝`walk()` 递归下钻，六路由守卫头完整（H2 三枚齐）。②**:163「every element carries a match」句随递归修复作废重写（嵌套组内元素同样带 match，r4/五轮递归形在案）**；**守卫头六枚清单不变（H1..H6 同 r4 落盘形记载，但 H2 由两枚更正为三枚）**。③**E8-4 行 `:1824`→`:1823` 锚更正**（同普查卷宗锚批——**R-8 复核帧终判：`awk NR` 逐行回读 `:1821` `[`／`:1822` `"gh",`／`:1823` `"issue",`／`:1824` `"comment",`，`"issue"` 在 `:1823`、r4 正文 `:1824` 错位，本更正成立；普查卷宗三处同步，见该卷差异 #13**）；④**本卷两处 `:1824` 叙事锚（原 ：201 E8-4 行/：305 UT-r3 条目③）同步更正为 `:1823`**。本卷五轮修复后行数与 stated vs actual 全帧记录见 fix 卷宗 §三。

15. **UT-r5 收敛修复（fix-m1-ut-round5，r6 六轮，VAL-CENSUS-003 minor 锚批）**：五处锚修正（r5 synthesis 点名，逐行回读帧见 fix 卷宗 §三）——①**H3 命中面 `:51,:80`→`:51,:64,:80` 三行**（`:64` 去重键空间注释行补入，rg 逐行回读）；②**`process_one_issue` 定义锚 `:968+`→`:972`、chain 调用锚 `:1436`→`:1434`**（`:966-971` 是函数头注释块、`:972` 定义行；`:1436` 是 CHAIN-TRIGGER 完成日志行、`:1434` 调用行）；③**GAP-D 块范围 `:736-742`→`:736-744`**（含 `:743` `exit 0`＋`:744` `fi` 收尾行；仓载体 `:898-905`→`:898-906` 同步；本卷四处 `:736-742` 全部更正）；④**`factory-errors.sh` 载体注记**（Mac-only，`git cat-file -e HEAD:…` exit 128，仓内零受跟踪副本，全部锚均活副本）；⑤**H6 `:805` 载体标注**（活副本锚；仓副本 POST 行 `:784`）。
16. **收尾锚定批（fix-m1-closeout-anchors，r7，r6 suggestion 清单消费）**：①**H6 行载体行数更正**（`:261`）——「仓 786+ 行 vs 活 1448 行」实数更正为「仓 926 行 vs 活 981 行」（`wc -l` 实测帧：仓 `webhook-scripts/trigger-ci-droid.sh`＝926、活副本＝981；"1448 行"是 trigger-droid.sh 的载体行数误窜本行）；②**3a 表 H6 行 env 键名注记**（`:140`）——env 列原只列守卫头 `X-CI-Token`（守卫头被当 env 键），改列 `pass-environment-to-command` 六条目 `envname` 实测值 `CI_PR_NUMBER`/`CI_BRANCH`/`CI_SHA`/`CI_STATUS`/`CI_REPO`/`ECHO_DROID`（hooks.json 白名单字段逐条回读帧，零 value 泄漏；守卫头与 env 注入列表分列不混算）；③**43 处清单指针路径更正（VAL-PLAN-002 输入面）**——本卷 §三/§四/§五全卷 rg 扫描旧取值形（把断言名当对象键取值的写法）零命中，本卷本批只落①②两处直改＋本条登记，43 处清单引注更正落点在基线卷宗五处与 r5 synthesis/fix-r5 卷宗（r7 全局扫描帧见 r7 卷宗 `fix-m1-closeout-anchors.md` §三）；本卷收工后行数与锚点终态回读帧见 r7 卷宗（fix-m1-closeout-anchors）。

## 完整性自评

- §一路 1：webhook-stderr.log 全程成功执行帧 4 条（末帧 10-07 03:26:31）＋10-08 后 9 行分型＋账本 1443 事件零 trigger-droid 源＋3265 新日志文件仅 1 件含 H1 字面，四证交叉；`journalctl` 不可用如实登记并排除为判据。**CDV-7 判据可运行性：heredoc 脚本实测真日志 0／植入违规行 1（非零），正则去前导方括号锚，杜绝永久绿。**
- §一路 2：`rg --hidden linear-to-droid`（＋`.git` 排除，CDV-11 r3）8 行／7 表行逐条归类（全文档面＋R-7 test-consumed，白名单逐项枚举 CDV-12）＋宽扫 `linear-gateway`（`--hidden` `.github/` 19 处／2 文件，droid-task.yml 17 行含两处活 `if:` `:296/:336`；docs substring 1 处另记）分列＋L5 唯一直接调用边（步 2 实测 117 行／25 文件＝tests 92/17＋webhook-scripts 17＋src 8，r4 分桶帧见 fix 卷宗）＋`evolution_self_audit.py` 读取型活依赖＋E7 双载体行号对照表＋**忽略树盲区披露（CDV-16 r4：`.worktrees/`+`memory/` 增量 49/624 全 doc/comment 字面，扫描口径收窄为「在册跟踪树」）**，无漏项；判据二/路由解耦占位命令已可运行化（CDV-10），备份账本 315 行零 trigger-droid 源入判据二补账面（CDV-13）。
- §一路 3：hooks.json 6 条（H1 外 5 条）逐条依赖判定＋trigger-droid.sh 11 段边界表（活副本行锚）＋**四族**跨段调用点清单（三族执行/账本族＋CDV-15 r4 补 self-audit 读取族）；H3 语义依赖如实登记；路由解耦命令 r4/五轮按 hooks.json 真实结构递归改写（CDV-14/CDV-17，六路由守卫头/argv/env 键名非空输出，H2 嵌套 and 组两枚齐）。
- §二：E8 八件逐件职能/触发面/发起能力/验证方法，含 stub 假阳性（E8-7）与文档失实（E8-8）两处差异。
- §三：H2 186 行全读＋H3 91 行全读（动作链逐步细核），H4 23 行全读，H5/H6 关键锚复核；零脚本执行。
- §四：E4 判定只引既有帧（live GET／同形码证／登记册），未提供新 CF 取证面；账号1 待核不消费。
- §五：4 条 com.busiji* 逐件 plist 过滤读＋源码 rg/全读帧＋留置通过条件；敏感面（N3）只核形态不取值。
- 已知件覆盖：B2-5/H1 ✓、H2–H6 ✓、E4 ✓、E8 八件 ✓、4 条 com.busiji* ✓；新发现件：零（本卷只做依赖设计，不产生新分母）。

## 证据锚索引

- H1 入站：`~/.factory/webhook/logs/webhook-stderr.log`（行 424671/424687/424733/424756 成功执行；424786 finished；443046-443049 本地探针）；`com.factory.webhook.plist` StandardErrorPath；`status/ledger/events.jsonl`（1443 行，零 trigger-droid 源）。
- 仓内引用：`docs/architecture/hotfix-equivalence-verdict.md:62,:64,:88`；`docs/governance/external-parts-registry.md:12,:21,:23,:24,:25,:57,:72,:99`；`docs/specs/key-registry.toml:195,:480-484`；`webhook-scripts/trigger-droid.sh:3,:950-952,:1156,:1251,:1264,:1317,:1544`；活副本对应 `:3,:788-790,:1026,:1121,:1134,:1172,:1426`；`webhook-scripts/ci-failed.sh:27,:51,:64,:80`（r6 补 `:64` 去重键注释行，同差异 #15①）；`reconcile-evolution.sh:1696-1698`（仓）/`:1702`（活）。
- 路由面：`~/.factory/webhook/hooks.json`（6 条 id/execute-command/参数键名，未读 value）；活副本 `wiki-refresh.sh:2,:48-51,:58-106,:124-142,:148-176,:183-185`；`ci-failed.sh:51,:64,:67-74,:82-89`（r6 补 `:64`）；`factory-errors.sh:2,:21,:23`（**Mac-only，仓内零受跟踪副本，全部锚活副本——差异 #15④**）；`trigger-error-droid.sh:3,:215,:272`；`trigger-ci-droid.sh:3-6,:104-107,:805`（`:805` 活副本锚，仓 POST 行 `:784`——差异 #15⑤）。
- E4：`cf/gh-proxy/src/worker.js:89,:95-126,:134`；`src/infra_core/engine/droid_review/redact_secrets.sh:18-19`；census-initiator-fresh 面五 live GET 帧；登记册 `:12,:21`。
- E8／busiji：Mac-only `comm -23` 帧（7 件＋README）；`anchor_gate.py:1-8`、`extract_anchor.py:1-8`、`evolution_adapters.py:1`（**另 `cmp ~/.factory/webhook/scripts/evolution_adapters.py src/infra_core/engine/evolution_adapters.py` exit 0 字节级相同正本帧（CIF-25 r4）**）、`evolution_utils.py:1`（**另 `~/.factory/webhook/scripts/evolution_utils.py` 的 `gh issue close/comment` 写调用：argv 起行四处 `:1034,:2115,:2122`（＋`:1685` view 只读），跨行展开两段 `:1428-1434,:1761-1767` 与第五处跨行段 `:1822-1831`（裸 `"gh",` 起行 `:1822`），CIF-22/CIF-22b r4 真实形清单**）、`gateway-patrol-probe.sh:2-4`、`test-m5-rebinding.sh:4-8,:105-107,:371-373`、`README.md:86-99`；`drift-gate.sh:125-128,:150-178`、`memory-dr-backup.sh:1-8,:142,:149`、`launch-secrets.sh:1-14`、`guard.sh:1-18`；5 份 com.busiji* plist 的 plutil 过滤帧。
- CDV-7/8/9 新增锚：`src/infra_core/engine/evolution_self_audit.py:43,:222,:243,:267`＋`tests/test_evolution_scanner.py:4511-4578`＋`tests/test_key_registry_contract.py:452-467`（R-7 test-consumed）；`.github/workflows/droid-task.yml:296,:336`（linear-gateway 活 `if:`，死代码）；路 1 可运行判据帧（真日志 0／植入违规行 1）见 `evidence/m1-census/dependency-blocked/` 验证 evidence。
- UT-r2 新增锚（CDV-10~13／CIF-22）：`~/.factory/webhook/status/.ledger-cleanup-backup-20261015-164751/events.jsonl`（315 行，窗口 2026-10-10T17:57:29Z..2026-10-15T08:43:04Z，`rg 'trigger-droid'` 零命中 exit 1，判据二补账面）；`~/.factory/webhook/scripts/evolution_utils.py:1822-1824`（第五处 comment 写调用的跨行展开段，r4 真实形更正）＋`:1685`（view 只读）＋`:1428-1434/:1761-1767`（跨行展开两处）；路 2 步 1 三态重放帧（无 `.git` 排除 11／加排除 8／差额 3 全在 `.git/lost-found/`）＋步 3 两口径帧（逐行 20＝19 `.github/`＋1 docs substring；按文件路径 19／2 文件）——r3 全量复算记录见路 2 步 4「stated vs actual」。
- UT-r3 新增锚（CDV-14~16／CIF-22b）：路 3 步 1 白名单解析器（真实形 `trigger-rule.and[]`/`.or[]`＋`match.parameter`＋`pass-arguments-to-command`/`pass-environment-to-command`，六路由守卫头 H1 `X-Webhook-Token`/H2 `X-Gitlab-Token`+`X-GitHub-Event`+`X-Wiki-Token`/H3 `X-CI-Secret`/H4 `X-Error-Token`/H5 `X-Posthog-Token`/H6 `X-CI-Token`——**r4/五轮 CDV-17：H2 由两枚更正为三枚（递归取到嵌套 and 组），五轮落盘解析器递归形在案**）；路 3 步 2 第四族 `evolution_self_audit.py` 读取方＋保留函数双载体锚（活 `:203/:233`／仓 `:334/:364`）；步 2 分桶帧（tests 92/17＋webhook-scripts 17＋src 8＝117）；CDV-16 盲区帧（`--hidden --no-ignore` 步 1 57 vs 8、步 3 743 vs 119，增量 49/624 逐目录 `.worktrees/`+`memory/`）——r4 全量 stated vs actual 复算见 `evidence/baton-recovery-phase10-2026-12/fix-m1-ut-round3.md` §三。
- UT-r4 新增锚（CDV-17／fix-m1-ut-round4）：路 3 步 1 五轮递归解析器（`walk()` 递归 and/or 嵌套组＋零 sed 尾管，六守卫头逐字重放帧见 fix 卷宗 §三）；E8-4 跨行展开段 `:1822-1831`（**R-8 复核帧：`"issue"` 在 `:1823`，逐行回读 `awk NR` 帧在 fix 卷宗 §三 R-8**）。
- UT-r5 新增锚（fix-m1-ut-round5，r6 六轮）：H3 三行注释锚 `webhook-scripts/ci-failed.sh:51,:64,:80`（`sed -n '51p;64p;80p'` 回读帧）；`process_one_issue` 双载体锚（活副本定义 `:972`/chain 调用 `:1434`，`awk NR` 回读帧）；GAP-D 块 `:736-744`（活副本逐行 `:741` `if`／`:743` `exit 0`／`:744` `fi`）；`factory-errors.sh` 载体判别帧（`git cat-file -e HEAD:webhook-scripts/factory-errors.sh` exit 128）；`trigger-ci-droid.sh` 双载体 POST 锚（仓 `:784`／活 `:805`）。

**收工自验**：`bash ~/.factory/missions/f6e1c1c3-e086-4656-a0c7-ccbcc59852ed/scripts/read-only-gate.sh`（退出码帧见 handoff commandsRun）。**r6（UT-r5）五锚批后本卷 341 行**（前 338；差异 #15＋锚索引 UT-r5 行新增两行，其余编辑行内加长）；本卷被兄弟卷宗行号引用面零（blocked-faces/baseline/initiator 均不引本卷行号，仅文件级指针），再改行数仍须文件级指针复核。
