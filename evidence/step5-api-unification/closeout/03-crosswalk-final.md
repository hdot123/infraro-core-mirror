# 03 号件——六列对照表终版（canonical 快照＋收档复核）

## 1. canonical 定位与固定

- **canonical＝`evidence/step4-api-wall/closeout/11-crosswalk-table.md`**——第五步
  六列化（M1 #844）沿 step4 表路径在树演进（生成器 `TABLE = CLOSEOUT /
  "11-crosswalk-table.md"` 唯一渲染目标）；本收档不另建第二表路径。
- **本件为终版快照引用件**：canonical 文件收档时点 sha256 ＝
  `02a906247b0eec8c14437d5668c94a12a3220ee1e16619d8c28c0b815674bc79`
  （shasum -a 256，2026-11-26T03:50Z 收档树 tip 实算）。快照全文复制件随本收档
  归档于本目录 `11-crosswalk-table.snapshot.md`（字节同源、非执法对象——执法面
  仍是 canonical 的 verify 字节 diff；快照仅供收档帧冻结与离线审计）。
- 终版口径申明：canonical 生成段随登记面/实现面漂移由 verify 红强制重渲染——
  M4 链期间登记面零变更（m4 全批零 TOML 触碰），收档快照即合并帧终版。

## 2. 收档树 tip 实跑复核（2026-11-26T03:5xZ，e30b734＋本包证据文件树）

```
$ .venv/bin/python evidence/step4-api-wall/closeout/gen-crosswalk-table.py verify
verify: OK — 11 号件生成段与渲染输出逐字节一致
VERIFY-EXIT=0

$ .venv/bin/python evidence/step4-api-wall/closeout/gen-crosswalk-table.py selftest
selftest[verification-cell-tamper]: CAUGHT（真 verify 路径对篡改 exit 1）
selftest: PASS — 全部已知坏 fixture 经真 verify 路径捕获（CAUGHT）＋clean 对照通过
SELFTEST-EXIT=0

$ .venv/bin/python scripts/check_module_wall.py --full-repo
mode=full-repo root=... files=1176 refs_scanned=450 resolved(module=216 syszone=960 unresolved=0) violations=0
clean
GUARD-EXIT=0
〔dated 注 2026-11-26T12:3xZ（终修批）：本 transcript 帧为收档时点
  2026-11-26T03:5xZ 采集（files=1176 syszone=960）；**当前帧已为 files=1188
  syszone=972**（full-repo 复跑 2026-11-26T12:3xZ 实测：`files=1188
  refs_scanned=450 resolved(module=216 syszone=972) violations=0`）——delta
  +12＝收档包自身 12 件随 #865 入树（#866/#867 零新增文件，归因勘误见 01/02
  号件 2026-11-26T12:3xZ 注）；violations=0 恒定，零退化判定不受帧漂移影响。
  历史帧只加注不改写。〕

$ .venv/bin/python -m pytest <九契约聚焦集> -x -q
305 passed in 126.18s
PYTEST-EXIT=0

$ .venv/bin/ruff check .
All checks passed!
RUFF-EXIT=0

$ tomllib 复算：schema_version=5 / module=16 / direct_connection=11 /
  mirrors=6 对 / pending_exceptions 在册 0 条
```

（pytest 首帧曾与契约负探针写删帧竞态，导致守卫瞬时 violations=1——探针符号
`_probe_unregistered_wall_symbol` 在 `tests/test_api_symbol_contract.py:427` 负例
注入面，非树内活体；pytest 退出后复跑守卫 violations=0 恒定。如实登记防复踩。）

## 3. 三方一致性抽查（表⇄登记⇄代码，VAL-CROSS-001/002 收档复核）

| # | 抽查点 | 结果 |
|---|---|---|
| T1 | linkback：表行委托锚 ⇄ `scripts/check_pr_ref_consistency.py:96-128` 委托壳 ⇄ 引擎单源 `evolution_utils.py:501` | 一致（委托 import :116 帧在树） |
| T2 | external callers 行带采样日期（v0.28.0/v0.31.0 行含「采样 2026-11-24」＋台账项 L-DAR-1 引注） | 一致（TOML :212/:213/:272/:364/:541 帧在树） |
| T3 | inflight 载荷面：登记符号 `extract_infra_ids`（M-CAP :592/:593）⇄ droid-task.yml:812 载荷 import | 一致 |
| T4 | prq 退役：workflow 文件本尊缺位（ls 零命中）＋删除 commit `d4a13ab` | 一致 |
| T5 | governance 字节孪生：sha256 双面同值 `a993352c…`（包面 ⇄ action 副本） | 一致（复算同值） |
| T6 | droid-review lead 面登记（M-DAR :158/:178/:179）在树且 EQ-3b 载荷符号已符号级登记 | 一致 |
| T7 | 宿主残留：`~/.factory/config/repositories.yml` `engineConsumer: true` grep 零命中 | 一致（M3 终态维持） |
| T8 | VAL-CROSS-002 全链路（thin-caller→镜像 release→仓内实现）：模块 :25 pin `7fe49b0`＋勿照抄注；镜像 release 轨道 v0.30.0→v0.34.0 五枚在册（61 号件 UP2）；仓内实现锚＝锚表 AST 机械推导（m1-sixcol/05 号件 8/8）＋governance 孪生 hash 对平（本表 T5） | 一致（链路逐跳可溯，同能力仓内调用链同锚） |

## 4. 表达力边界（已知登记，不冒充全覆盖）

- R-TBL-1：锚表 34 锚中 17 个 `:1` 文件头兜底（模块级 api 条目锚不到 def 行）
  ＝表达力口径非锚失效。
- R-TBL-2：版本锚仅在标记外散文（登记面无版本字段，git 单一真源）。
- R-TBL-3：「锚定 N」＝api 条目数非锚个数（读表口径）。
- R-TBL-4（M4 增）：verify 保证「表=TOML 投影」，不校验 TOML 投影散文的事实性
  （TOML 内过期序数文案即现成实例）——工程批改文案走受控链。
