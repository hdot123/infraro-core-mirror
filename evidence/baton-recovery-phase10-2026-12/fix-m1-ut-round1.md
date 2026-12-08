# 第十阶段 M1 · user-testing r1 收敛修复卷宗（fix-m1-ut-round1）

## 卷首口径
- 日期：2026-12-06；基线 HEAD `7d074aa2947170acd9aae82967e5d7235ad0b28c`（恒定）
- 触发：`validation/m1-census/user-testing/synthesis.json` round 1（3 failed：VAL-BASE-003／VAL-CENSUS-002／VAL-CENSUS-003）
- 写入面：仅 `evidence/baton-recovery-phase10-2026-12/` 四卷宗（baseline-inventory-p10.md、census-initiator-fresh.md、census-dependency-verify.md、census-blocked-faces.md 交叉引用重锚）；零 commit/branch/PR；已跟踪文件零修改
- 方法：Read/Grep/Execute 只读取证；编辑走 `$TMPDIR/m10-staging/fix-m1-ut-round1` 正规通道，改后 `mv` 落位并逐行回读

## 一、VAL-BASE-003 修复（baseline-inventory-p10.md）
- 入口清单由「复制 phase-9 47 条」升级为 HEAD 独立枚举：`rg -n --hidden` 重扫派发调用面（裸 rg 跳过 .github/ 是 r1 教训）。
- §3.4 新增 9 条调用点五要素表（NEW-01..09）：run_validator.sh:316、board-sync.yml:842/863/890/1510/1810/1853、selfheal-bootstrap.yml:171、merge_board.sh:344；逐条 `sed -n` 回读。
- §3.1 workflow 宿主计数 8→10（TD-13 `evolution-scan.yml:16-23`、MR-04 `droid-task.yml:651-653` 计入，§2.1 :108/:119 在册）。
- I-09 差异登记（新入口＋重锚）：47 快照字节不动（SHA dccb119a…），§3.4 九条只登记、呈 plan-behavior-freeze 消费；I-08 口径升级为「47＋§3.4 九条＝HEAD 全量」。
- 顺带锚修正：:122 D-04→D-02、:131 ET-04 :25→:319/:326、:133 D-05→I-03；§5 漂移计数 4→3（`git diff --name-only 947906d..HEAD` 实测 44-ID 宿主三件）；字节数 20615→20700（`wc -c`）；快照生成器注记（临时脚本已回收，等价重建件 `evidence/m1-census/baseline/reconstruct_snapshot.py`）。

## 二、VAL-CENSUS-002 修复（census-initiator-fresh.md）
- 表 D E9/E11/E12 补非登记册锚：E11 引仓内冻结面 `evidence/redfix-supplement-2026-11-10/frozen-scf/settings-receiver.json`（Handler/Triggers/COS 键）＋`triggers-receiver.json`；E9 引 frozen-cloud 已删 E1 部署源码；E12 引 frozen-scf＋frozen-cos；无仓内实体处（SCF 源码本体／PostHog destination 配置／COS live）如实标 stated limit。
- E8-4 判据重导（在 dependency 卷宗 E8-4 行＋本卷面六）：Mac 活副本 evolution_utils.py 实有 issue-close/issue-comment 写调用 :1034/:1428/:1761/:2115/:2122；旧判据（仅查 droid exec|gh issue create|workflow）是假阴性；结论「无派发发起能力」不变，判据改为「issue 写回≠派发触发」。
- E13/E14 补死证锚：`evidence/redfix-tencent-retirement-2026-11-11/retirement-receipt.md` §1 步 6-7/8-10＋登记册 :30/:44、:31/:45。
- H2（:174 exec）、H5（:215-218）、L4（:239 主＋:247 回退双派发点）锚按实测重锚。
- **com.memory.daily-evolve 休眠 git-push 支路入 C 表**：`sediment.py:845`（`_git_run(["push"], global_kb_root)`）＋默认 `push=True` `:776`＋`:841` 无远端则不推；逐件验证方法（源码 rg／目标仓只读 gh api／施工期日志对账）＋呈裁指向（#17 三选一，只登记不处置）。
- 顺带：Workers-12 `b95f549e…` 标为第四个未登记 id（非登记册账号2 `3f160f86…`）；面二 CLI hooks 子计数 17→14（memory-hook 7＋其他 7）；R1「94/34」按可复现规则重述（非 workflow 34 文件显式 glob；workflows 73/25 互斥）。

## 三、VAL-CENSUS-003 修复（census-dependency-verify.md）
- 路 1 判据一重写为可运行 heredoc 多行脚本（原单行 -c 内嵌字面 `\n` → SyntaxError exit 1）；正则去前导方括号锚（`r'(\d{4})/(\d{2})/(\d{2}) '`，原带 `\[` 对 `[webhook] 2026/...` 恒不匹配）；反事实验证步骤（植入 cutoff 后违规行判据必须非零）。本轮实测：真日志 0／植入行 1；旧正则对植入行 False／去锚 True。
- 路 2 rg --hidden 修正＋计数更正：步 1 行数 8／表行 7；步 2 实测 117 行／25 文件；步 3 `.github/` 20 命中（droid-task.yml 17 行含 :296/:336 活 if、evolution-scan.yml 2 行）纳入「workflow 死代码」第四类。
- evolution_self_audit.py:43/:222/:243/:267 读取型活依赖入路 2 调用面（EVOLUTION_TRIGGER_REGRESSION 守卫，测试锁 tests/test_evolution_scanner.py:4511-4578）。
- R-7 重归类 test-consumed（tests/test_key_registry_contract.py:452-462 锁两键须 retained，删 H1 须标 retired 非删成员）。

## 四、交叉引用重锚（census-blocked-faces.md）
- 因 census-initiator-fresh.md 由 411→415 行，逐行回读后更新本卷引用：C 表体 :334-340→:334-341、D 表 :342→:343（E4 :359→:360、CLI :361→:362）、E 表 :367→:368、完整性自评 :398→:401/:400→:403、锚索引 :402→:405/:404→:407、行数 411→415；差异节 #7 记更正、§六锚表同步。未漂移锚逐行确认仍对。

## 五、完整性自评
- 3 failed 断言对应缺陷逐条修复并实测；顺带批全部落地；交叉引用重锚零失配（详见各卷差异节）。
- 未覆盖范围（如实）：CF live 对账（取钥通道受阻，按 #2 册面待核）；平台侧 App/org hook（按 #8 册面口径）；SCF/PostHog/COS 源码 live 复核（不在仓内，标 stated limit）——均属既知受阻面，本修复轮不伪造。
- 收工自验：read-only-gate.sh（帧入 handoff commandsRun）。
