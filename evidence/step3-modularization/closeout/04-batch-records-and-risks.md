# 收档包④ — 分批记录／测试与 CI 证据／例外与剩余风险

> 第三步三批全部收口记录。基线 origin/main＝`de698c1`；每批一个 PR（conventional commit＋squash＋CI 全绿 auto-merge，禁 --admin）；回退＝revert 单 commit PR。

## 分批记录

| 批 | PR | 合并态 | 变更面 | 验证回读 |
|---|---|---|---|---|
| 批1（step3-b1-registry-cutover） | #822 | MERGED（commit 2708cd0） | 15 件改判入模块＋pr-420 两件退役＋termination-record 改档 SYS-EVIDENCE＋删 2 区缩 2 区（10→8）＋六区 charter＋快照活锚建立＋SNAPSHOT_DIR 重锚＋执法 entry 2 处（ci.yml:768 check_doc_lane→M-QG、ci.yml:427 check_module_wall→M-SPEC）＋头注中间态 | 契约五件 131 passed（后期 130→131 计数演进）；守卫 869 件 unresolved=0；探针红绿留证；施工期事故：无参数调用 hardening_baseline 误覆盖历史锚 8 件，即刻 git checkout 逐字节复原（35/35 对平） |
| 批2（step3-b2-merge-cluster-cutover） | #823 | MERGED（commit 15239d2） | 同族耦合团 9 件改判（M-MERGE×5/M-CAP×3/M-QG×1）＋删 SYS-GITHUB-OPS/SYS-SCRIPTS（8→6）＋既有缝 board-sync-frontdoor-inline-parse reason 归属后改写＋evidence 补 selfheal-bootstrap.yml:73 锚＋EXPECTED_DIRECT_IDS 恒 9 | 契约五件＋功能面六件 842 passed, 1 skipped；守卫 895 件 unresolved=0（module=188/syszone=707）；五 workflow references 扫描零违规；CI 修复两轮：①ruff format 红→重排版②judge shim SIGPIPE exit 141（诊断录 09-sigpipe-diagnosis.md） |
| 批3（step3-b3-cli-facade-closeout，本批） | #824 | CI 异步中（收工时点 state=OPEN, mergeStateStatus=BLOCKED 常规位；CI 结果经注入消息/orchestrator 回读，合并后三件事按 ci-gateway 幂等口径补记 06 号件） | cli.py→M-EVO 门面＋SYS-SRC 收缩包身份区（6 区终态）＋头注未登记面清零＋快照终态对平（锚 50a1d97）＋收档包五件＋gate-ledger 终条＋累计 diff 核查 | 契约五件＋cli/venv/gh_proxy 三件 155 passed；里程碑门 14 文件 863 passed, 1 skipped（平台性）；守卫 918 件 unresolved=0（module=189/syszone=729）；CI 同口径 lint 全仓两命令（ruff check .＋ruff format --check .）全过；references ci.yml/pyproject 零违规；探针红（exit 1, unresolved=1）→绿留证；历史两锚 35 件 sha256 零触碰 |

## 测试与 CI 证据

- 本地聚焦门（每批）：契约五件（modules_toml/module_capabilities/module_wall/module_wall_ci_wiring/hardening_baseline）＋批2 起功能面六件＋批3 加 cli/venv_create/gh_proxy_contract；守卫三模式（--full-repo 恒跑＋--changes 抽查＋--references 消费面扫描）；负向探针 git add→红→移除→绿全程 transcript。
- 里程碑门（14 文件清单）：mission AGENTS.md Testing 节；批3 实测子集 155 passed/33.94s（04-test-output.txt）。
- CI 门禁链（每 PR）：quality-gate 链（含 substrate-gate-suite）＋guards（Module wall guard，ci.yml:426 起）＋droid-review＋lint/type bundles＋ci-ok success-only 判定；全绿后 auto-merge 自动 squash；PR checks 快照见各批 evidence 目录。
- 快照 seal：活锚 evidence/step3-modularization/baseline-fingerprints/ 每批 --ref HEAD 重算（显式 --output-dir）；seal 防篡改测试（test_verify_against_own_anchor_commit_exit_zero）对锚 commit 重算对平；历史两锚 evidence/hardening-phase1-2026-11-20/{baseline-fingerprints,baseline-fingerprints-terminal}/ 永不覆盖（批前批后 sha256 清单对平，批3 件 07 号）。

## 例外登记

1. **SYS-LIBRARY 死条目留置**：REFERENCE_SCAN_EXEMPT_ZONES 中区已删但豁免条目留置——守卫本体零改动承诺优先，无害（mission AGENTS.md Known Issues 明文，非疏漏）。
2. **批1 历史锚误覆盖事故**：已逐字节复原并在 gate-ledger 批1 行留痕；规程固化为「快照必须显式 --output-dir＋--ref 模式」。
3. **批2 CI 修复连带**：judge shim SIGPIPE 排干＋供给路径并发锁两处测试侧修复（非守卫/非 workflow 本体；诊断与重推 run id 录 batch2/08、09 号件）。
4. **批1/批2 头注中间态**：分批阶段表述（「前门/cli 待批」）批3 清零——登记实态与文档逐批一致的过渡设计。

## 剩余风险（不阻塞收档，全部留第四步输入）

1. **面墙执法仍以 path-anchor 为主**：21 件改判件执法升格为双面，但跨模块 import 消费面整体仍是 path-anchor 判词——API 面墙升级（第四步）前，新增 import 型消费可能需要补 entry 登记（守卫 references 模式可检）。
2. **SYS-DOCS 26 件未逐件归属**（D7）：亲缘已标注 M-GOV 管辖；散文引用不执法，逐件归属收益低。
3. **check_zero_red neutral/cancelled 口径**：呈裁③未裁，本步零触碰（登记面只动归属）。
4. **release-announce 死腿**：待裁面未动。
5. **A3/A4/A5/A7、钥1/3/5**：第二步遗留待裁项全部规避，未动。
6. **三套解析实现并存**：靠契约测试对平而非单源化——任一实现改规则须三处同批（既有负对照锁牙）。
