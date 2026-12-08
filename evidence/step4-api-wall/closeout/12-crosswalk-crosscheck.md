# VAL-CROSS-001 对照表与 TOML 真源对平抽查（≥5 条逐字段）
# 2026-11-23 · 真源 = docs/specs/modules.toml + docs/specs/module-capabilities.toml（schema v4）
# 方法 = python3 -c tomllib 逐字段读取登记正本，与 11-crosswalk-table.md 散文面行比对
# 判等口径 = 引号/空白/顺序归一化（散文为列表序；集合等价即 MATCH）；首跑逐字比对暴露两处散文真实偏差已改 11 号件（M-RPACK api 4→5 条＋M-PUB producers 全名）；
#   【superseded 首试标注，scrutiny r1 补记】下方 Traceback 块为对平脚本首试遗留：norm_list 直接 re.findall
#   于 TOML 列表值（list≠str）抛 TypeError——方法帧缺陷，非数据/登记偏差；改传归一化字符串后复跑，
#   自「1. [MATCH]」起的 26 项全为终跑结果。Traceback 原样保留作取证。

Traceback (most recent call last):
  File "<string>", line 30, in <module>
  File "<string>", line 16, in check
  File "<string>", line 10, in norm_list
  File "/opt/homebrew/Cellar/python@3.12/3.12.13_4/Frameworks/Python.framework/Versions/3.12/lib/python3.12/re/__init__.py", line 217, in findall
    return _compile(pattern, flags).findall(string)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: expected string or bytes-like object, got 'list'
 1. [MATCH] M-HOOK :: api symbols
 2. [MATCH] M-HOOK :: events_produced
 3. [MATCH] M-CAP :: events_consumed.dispatch
 4. [MATCH] M-CAP :: state_reads
 5. [MATCH] M-CAP :: api symbols 6 条
 6. [MATCH] M-MERGE :: producers 名单 7
 7. [MATCH] M-MERGE :: wildcard 五要素齐
 8. [MATCH] M-MERGE :: wildcard owner_module
 9. [MATCH] M-DAR :: artifacts upload2+dl1=3
10. [MATCH] M-DAR :: upload consumers
11. [MATCH] M-DAR :: events_consumed
12. [MATCH] M-PUB :: artifacts download 载体2
13. [MATCH] M-PUB :: events_consumed
14. [MATCH] M-RPACK :: state_reads
15. [MATCH] M-RPACK :: api 条数 5
16. [MATCH] M-HEAL :: events_consumed
17. [MATCH] M-QG :: entry 10 件
18. [MATCH] M-QG :: events_consumed
19. [MATCH] modules.toml :: M-GOV paths 27
20. [MATCH] modules.toml :: M-MERGE paths 22
21. [MATCH] modules.toml :: M-EVO paths 16
22. [MATCH] modules.toml :: 模块总数 16
23. [MATCH] 缝表 :: 9 缝 id 集
24. [MATCH] 缝表 :: verdict maintain×9
25. [MATCH] 系统区表 :: 6 区 id 集
26. [MATCH] 制品面表 :: M-TIERS upload 3 names

TOTAL: 26/26 matched (契约下限 ≥5)
VERDICT: ALL-MATCH

---

## r2 增批（2026-11-24 · VAL-CROSS-001 修复批）：计数级格子抽样扩展

> 【r2-findings 修复批补充标注（2026-11-24）】本节当时的两项过强宣称已被 r2 user-testing 复核证伪并由 r3 升级闭合：①「抽样扩展到全部计数级格子」实况＝仅覆盖判据 1-17 点名的格子与「等 N」paths 族——变异测试（主 validator 14 变异 12 存活＋flow validator 32 变异 20 存活）证实对缝方向列/verdict/名单成员性/16 模块表行内计数/指纹帧数字仍盲；②复验器无 sys.exit(1)（MISMATCH 帧 exit 0，不可作 CI 门）。本节 transcript 与判据 1-17 描述作为历史帧原样保留（判据 1-17 在 r3 升级版中原样保留、判据 17 断言口径改为时点帧——见下方 r3 增批与 24 号件）。

**背景**：r1 抽查 26 项全为字段级；六个计数级格子（事件 headline/制品 headline/M-SPEC guard_test/M-MERGE local_uses/M-EVO api 计数/M-HOOK entry 计数）零抽样——user-testing r1 恰好全部抓获为计数漂移（synthesis 载荷：registry TOML 在 8147cea..f59b048 字节不变＝authoring 错误，非过期）。r2 修正 11 号件九格（六失败格各附登记行锚；全表 sweep 另扫获三同族计数格一并修正，见 19 号件）后，本批把抽样扩展到**全部计数级格子**：headline 计数＋逐模块行内计数＋per-module 行集合＋全表「等 N」paths 行四类都进机器对平，防再犯。

**方法**：tomllib 机械重数两 TOML 真源 vs 11 号件散文表格正则抽格（claim extraction）；判等口径同 r1（集合等价即 MATCH；headline 数字精确相等）。17 判据实跑全绿 transcript 原样落盘：

```
 1. [MATCH] M1 headline wr name-instances  (table=15 toml=15)
 2. [MATCH] M1 per-module producer lists  (M-MERGE:7==7:ok; M-QG:2==2:ok; M-HEAL:2==2:ok; M-PUB:3==3:ok; M-DAR:1==1:ok; M-CAP:dispatchok; M-HOOK:produced-mirrorok)
 3. [MATCH] M2 headline artifact entries  (table=9 toml=9)
 4. [MATCH] M2 per-module artifact totals  (M-DAR:table=3 toml=3; M-PUB:table=2 toml=2; M-TIERS:table=3 toml=3; M-REL:table=1 toml=1)
 5. [MATCH] M3 M-SPEC guard_test set  (toml=['test_module_capabilities_contract.py', 'test_modules_toml_contract.py'] wall_zero_hit=True)
 6. [MATCH] M4 M-MERGE local_uses  (table=2 toml=2)
 7. [MATCH] M5 M-EVO api composition  (table=七模块级 toml=7 (ml=6+pkg=1+sym=0))
 8. [MATCH] M6 M-HOOK entry composition  (toml=len10=dir1+sh7+engine2)
 9. [MATCH] state_reads total  (toml=2 ['.evolution/config.yml', '.evolution/mirrors.toml'])
10. [MATCH] probes counts M-TIERS/M-OBS  (toml=TIERS 2/OBS 2)
11. [MATCH] probe_classification.entries  (table=5 toml=5)
12. [MATCH] probe_classification.uncovered  (table=12 toml=12)
13. [MATCH] seam table count  (toml=9)
14. [MATCH] 「等 N」paths counts (all rows)  (M-GOV:table=27 toml=27:ok; M-CAP:table=7 toml=7:ok; M-EVO:table=16 toml=16:ok; M-DAR:table=4 toml=4:ok; M-PUB:table=6 toml=6:ok; M-QG:table=12 toml=12:ok; M-MERGE:table=22 toml=22:ok; M-REL:table=5 toml=5:ok)
15. [MATCH] M-DAR entry composition  (toml=engine 8 + entry 9)
16. [MATCH] M-EVO entry workflow count  (toml=2 ['.github/workflows/evolution-scan.yml', '.github/workflows/evolution-heartbeat.yml'])
17. [MATCH] coverage guard fingerprint live  (table=files 1017 module 216 syszone 801)

TOTAL: 17/17 matched (r2 增批)
VERDICT: ALL-MATCH
```

**r2 覆盖清单**（六失败格＋相邻计数格＋全表 sweep 三格收口）：

| 判据 | 覆盖面 | 真源重数口径 |
|---|---|---|
| 1 | 事件 headline「名实例 15」 | Σ producers name-instances＝M-DAR1＋M-PUB3＋M-QG2＋M-MERGE7＋M-HEAL2 |
| 2 | 事件表 per-module 行 | 5 个 producers 名单集合等价＋M-CAP dispatch 行＋M-HOOK events_produced 对照行 |
| 3 | 制品 headline「登记条目 9 条」 | Σ artifacts entries＝M-DAR3＋M-PUB2＋M-TIERS3＋M-REL1 |
| 4 | 制品表 per-module 行 | 四生产方 entries 计数（M-TIERS 三名 bundle 行拆分计数） |
| 5 | M-SPEC guard_test 集合 | 两契约件精确（module-capabilities.toml:91）；test_module_wall.py 全表 0/16 命中判据常驻 |
| 6 | M-MERGE local_uses＝2 | {auto-merge-pipeline.yml, .github/workflows/} 计数（:258） |
| 7 | M-EVO api＝7（模块级 6＋包级 1，无符号级） | api 三形态分解（:317-325） |
| 8 | M-HOOK entry＝10（目录锚 1＋显式 .sh 7＋engine 2） | entry 组成分解（:380-391） |
| 9 | state_reads 总数＝2 | config.yml＋mirrors.toml |
| 10 | probes M-TIERS/M-OBS 各 2 | probes 键计数 |
| 11/12 | probe_classification entries＝5／uncovered＝12 | 两表计数复验 |
| 13 | 缝表 9 条 | [[direct_connection]] 计数复验（r1 判据 23/24 之外补计数格） |
| 14 | 「等 N」paths 计数（16 模块表全部行 sweep） | modules.toml [module] paths 计数逐行对平（r2 sweep 抓获 M-QG 10→12 同族漂移已修） |
| 15 | M-DAR entry 组成短语 | entry 9 条＝engine/droid_review 8 脚本＋lead workflow（:94-104；「9 脚本」同族漂移已修） |
| 16 | M-EVO entry workflow 计数短语 | entry 内 workflow 恰 2（scan/heartbeat；「三 workflow」同族漂移已修——governance workflow 已在 B3 改判 M-GOV） |
| 17 | 覆盖口径守卫指纹帧（时点帧口径） | 指纹行 module=216 两帧一致＋unresolved=0 两帧一致断言（files/syszone 随取证件增减漂移不锁：files 总数随 evidence 取证件结构性漂移、commit 不含自身合并 commit，锁 files=HEAD 不可满足；f59b048 帧 1017/801 与 PR #838 分支头帧 1022/806 在 21 号件双帧留证，F5 时点帧 998/782 保留在 04 号件——r2 sweep 抓获 validator 点名的 stale 指纹格已修为时点帧如实标注）。【r5 措辞更正】「合入态帧 1022/806」系误标——1022/806 是 #838 分支头 3a77033 的工作树帧，从未是任何 origin/main 提交的值（#838 实际合入 0be7965＝1026/810）；此处按分支帧口径改口 |

**登记行锚口径**：11 号件计数格修正各附 `module-capabilities.toml:<line>` 锚；行号漂移时以锚文本＋tomllib 重数为准（11 号件「登记行锚」节同口径）。
**复验器**：本件同目录 `12-crosswalk-r2-crosscheck.py.txt`（r3 升级版固化件：原判据 1-17 全保留＋判据 18-27 十项新判据；repo-root 相对推导零绝对路径）；复跑命令 `python3 evidence/step4-api-wall/closeout/12-crosswalk-r2-crosscheck.py.txt`，期望 `TOTAL: 27/27 matched / VERDICT: ALL-MATCH`、任意 MISMATCH 时 `exit 1`（fail-closed；r2 版无 sys.exit 之盲区已修——MISMATCH 帧不再 exit 0）。
**r5 生成器闭环（fix-ut-m2-r4-generator-closure 批，取代复验器作对照表数据段主复验器）**：11 号件表格主体由本目录 `gen-crosswalk-table.py` 渲染（render＝两 TOML＋守卫 --impact 全 16 模块实跑＋缝登记三源推导重写生成段）；复验口径改为「生成器输出 vs 11 号件在树文本 diff」（verify，任一格篡改/真源漂移未重渲染 exit 1）；生成器自带负对照（selftest：内置三族已知坏 fixture——计数格漂移/事件载体伪锚/缝方向反转——必须被结构性捕获，任一 exit 0 即工具缴械）。r4 复验器（12-crosswalk-r2-crosscheck.py.txt）的 mutation retest「14/14 ALL-CAPTURED」宣称【r5 改口】系 23 号件自建变异集口径误写——r2 主 validator 独立实跑 14 applied 仅 2 caught 12 survived（r2-main-checks/02 号件），该盲区在 r4 升级版上以 28/28 闭合（27 号件），r5 起对照表对平主通道移至生成器 verify（transcript ut-r4mech/03 号件），复验器保留作 r1-r4 历史帧与旁证通道。

## r3 增批（2026-11-24 · VAL-CROSS-001 r2 复验器盲区修复批）：判据 18-27 十项

**背景**：r2 复验器（判据 1-17）被 r2 user-testing 变异测试（主 validator 14 变异 12 存活＋flow validator 32 变异 20 存活）证实对原 10 修格与「等 N」paths 族之外大面积盲：缝方向列/verdict/名字成员性/16 模块表行内计数/指纹帧 files/syszone/unresolved 全部漏检，且无 `sys.exit(1)`（MISMATCH 仍 exit 0，不可作 CI 门）。r3 升级十项新判据＋fail-closed 出口，修后以 r2 全套变异集自测 14/14 全捕获（transcript 见 23 号件）。【r5 改口标注】「14/14 全捕获」系 23 号件**自建变异集口径**的误写——r2 主 validator 独立实跑同 14 变异仅 2 caught 12 survived（r2-main-checks/02 号件）；该盲区在 r4 升级版上以 28/28 闭合（27 号件），r5 起对照表对平主通道移至生成器 verify（见上方「r5 生成器闭环」节）。

| 判据 | 覆盖面 | 真源重数口径 |
|---|---|---|
| 18 | 缝方向逐行（provider→consumer 约定编码） | [[direct_connection]] to_module→from_module 反转集等价（11 号件「缝方向口径」节约定；自环缝两口径同形；SYS-* 等非 module id 端点判 MISMATCH） |
| 19 | 缝 id 集合＋verdict 逐行 | 9 id 集合等价＋verdict（表行）↔ seam_review.entries verdict 逐 id 对平 |
| 20 | 事件表 producer 名单逐名成员性 | events_consumed.producers 精确序列等价（r2 判据 2 计数版升格为逐名） |
| 21 | M-HOOK entry 7 件 .sh 名单逐名 | entry 内 webhook-scripts/*.sh 精确集合等价（r2 判据 8 计数版升格为逐名） |
| 22 | 事件/制品 headline×2＋缝计数三格合并复锁 | 名实例 15/条目 9/9 条 direct_connection 数字断言（r2 判据 1/3/13 防漂移复锁） |
| 23 | 制品名单成员性（逐名 op/path/consumers） | artifacts 条目 name（去 ${{ }} 归一）＋op 精确集合等价（含 M-TIERS bundle 行拆名；r2 判据 4 计数版升格为成员性） |
| 24 | 16 模块表行内计数六格（M-CAP symbols/M-RPACK 5 条/M-TIERS actions/上传 3/M-DAR 上传2+下载1/M-PUB 载体） | api 符号 dict len/pyproject#anchor 计数/.github/actions entry 计数/artifacts 上传下载计数逐格对平 |
| 25 | 16 模块表 headline 对（16 模块＋6 系统区）＋SYS-DOCS 26 件 | 模块数=len(module)、系统区数=len(syszone.zones)、SYS-DOCS 描述「26 件」字面＋modules.toml docs/ paths 29 计数双锚 |
| 26 | M-MERGE entry 8 workflow＋通配范围 27＋M-RPACK anchor×4 | entry workflow 计数/workflows/*.yml 文件数与 scope 字面 27/pyproject 锚计数逐格对平 |
| 27 | 指纹帧双帧一致（module=216＋unresolved=0）＋复验器出口契约 | 指纹行 module=216 两帧一致＋unresolved=0 两帧一致（files/syszone 漂移不锁——21 号件双帧如实标注口径）；本判据自检 `sys.exit` 存在性＋exit code 语义（0 全对/1 有 MISMATCH）随批锁定 |


## r3 终跑 transcript（2026-11-24 · r2-findings 修复批，升级版复验器实跑原样落盘）

```
1. [MATCH] M1 headline wr name-instances  (table=15 toml=15)
 2. [MATCH] M1 per-module producer lists  (M-MERGE:7==7:ok; M-QG:2==2:ok; M-HEAL:2==2:ok; M-PUB:3==3:ok; M-DAR:1==1:ok; M-CAP:dispatchok; M-HOOK:produced-mirrorok)
 3. [MATCH] M2 headline artifact entries  (table=9 toml=9)
 4. [MATCH] M2 per-module artifact totals  (M-DAR:table=3 toml=3; M-PUB:table=2 toml=2; M-TIERS:table=3 toml=3; M-REL:table=1 toml=1)
 5. [MATCH] M3 M-SPEC guard_test set  (toml=['test_module_capabilities_contract.py', 'test_modules_toml_contract.py'] wall_zero_hit=True)
 6. [MATCH] M4 M-MERGE local_uses  (table=2 toml=2)
 7. [MATCH] M5 M-EVO api composition  (table=七模块级 toml=7 (ml=6+pkg=1+sym=0))
 8. [MATCH] M6 M-HOOK entry composition  (toml=len10=dir1+sh7+engine2)
 9. [MATCH] state_reads total  (toml=2 ['.evolution/config.yml', '.evolution/mirrors.toml'])
10. [MATCH] probes counts M-TIERS/M-OBS  (toml=TIERS 2/OBS 2)
11. [MATCH] probe_classification.entries  (table=5 toml=5)
12. [MATCH] probe_classification.uncovered  (table=12 toml=12)
13. [MATCH] seam table count  (toml=9)
14. [MATCH] 「等 N」paths counts (all rows)  (M-GOV:table=27 toml=27:ok; M-CAP:table=7 toml=7:ok; M-EVO:table=16 toml=16:ok; M-DAR:table=4 toml=4:ok; M-PUB:table=6 toml=6:ok; M-QG:table=12 toml=12:ok; M-MERGE:table=22 toml=22:ok; M-REL:table=5 toml=5:ok)
15. [MATCH] M-DAR entry composition  (toml=engine 8 + entry 9)
16. [MATCH] M-EVO entry workflow count  (toml=2 ['.github/workflows/evolution-scan.yml', '.github/workflows/evolution-heartbeat.yml'])
17. [MATCH] coverage fingerprint frame (module=216 both frames＋unresolved=0)  (pre-frame module 216/merged-frame module 216（files/syszone 漂移不锁，21 号件双帧留证）)
18. [MATCH] R3 seam direction per-row (documented encoding)  (evo-to-cap-bare-import:table[M-CAP→M-EVO]:ok; hook-to-evo-flat-deploy:table[M-HOOK→M-EVO]:ok; obs-to-evo-rpack-import:table[M-OBS→M-EVO]:ok; merge-triage-byte-twins:table[M-MERGE 内]:ok; pub-src-to-scripts-anchor:table[M-PUB 内]:ok; dar-lead-calls-engine-scripts:table[M-DAR→M-PREP]:ok; tests-import-private-submodules:table[M-RPACK→M-RPACK]:ok; board-sync-frontdoor-inline-parse:table[M-MERGE 内]:ok; governance-check-equivalence-pair:table[M-GOV 内]:ok; endpoints_all_module_ids=True)
19. [MATCH] R3 seam id set＋verdict per-row  (id_set_ok=True; evo-to-cap-bare-import:maintain==maintain:ok; hook-to-evo-flat-deploy:maintain==maintain:ok; obs-to-evo-rpack-import:maintain==maintain:ok; merge-triage-byte-twins:maintain==maintain:ok; pub-src-to-scripts-anchor:maintain==maintain:ok; dar-lead-calls-engine-scripts:maintain==maintain:ok; tests-import-private-submodules:maintain==maintain:ok; board-sync-frontdoor-inline-parse:maintain==maintain:ok; governance-check-equivalence-pair:maintain==maintain:ok)
20. [MATCH] R3 producer name-list membership (exact sequence)  (M-MERGE:seq-ok; M-QG:seq-ok; M-HEAL:seq-ok; M-PUB:seq-ok; M-DAR:seq-ok)
21. [MATCH] R3 M-HOOK .sh name membership  (table=['MANIFEST', 'drift-gate', 'poll-releases', 'sync-webhook-scripts', 'trigger-ci-droid', 'trigger-droid', 'write-pending-ci'] toml=['MANIFEST', 'drift-gate', 'poll-releases', 'sync-webhook-scripts', 'trigger-ci-droid', 'trigger-droid', 'write-pending-ci'])
22. [MATCH] R3 headline numeric re-lock (15/9/9)  (literals 15/9/9 present)
23. [MATCH] R3 artifact name+op membership per producer  (M-DAR:ok; M-PUB:ok; M-TIERS:ok; M-REL:ok)
24. [MATCH] R3 16-module row count cells (six cells)  (M-CAP symbols 6:ok; M-RPACK api 5 条:ok; M-TIERS actions 3 件:ok; M-TIERS 上传 3:ok; M-DAR 上传 2＋下载 1:ok; M-PUB ×2 载体:ok; M-MERGE 名单 7:ok)
25. [MATCH] R3 headline pair＋SYS-DOCS 26 件 double anchor  (mods=16 zones=6 sysdocs_desc_26件=True docs_paths=29)
26. [MATCH] R3 M-MERGE workflows＋wildcard 27＋RPACK anchors  (merge_wf=8 wf_files=27 scope_27=27 rpk_anchor=4)
27. [MATCH] R3 fingerprint two-frame faces＋exit contract self-check  (pre=('1017', '216', '801') merged=('1022', '216', '806'); sys.exit present=True)

TOTAL: 27/27 matched (r3 增批)
VERDICT: ALL-MATCH
```
