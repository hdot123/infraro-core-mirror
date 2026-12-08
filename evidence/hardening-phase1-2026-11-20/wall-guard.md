# wall-guard 证据（F-wall · VAL-WALL-001..004 / VAL-CROSS-001..002）

日期：2026-11-21。基线 origin/main `9fd853c`（capability-registry #788 合入后）。
施工分支 `feat/hardening-wall-guard`。探针 tree 全部在系统临时目录（真树 tracked
清单复制＋独立 git init，零 git 对象面依赖），零真树污染、零共享树触碰（开发用
detached worktree 完成）。

## 交付物

| 件 | 路径 | 说明 |
|---|---|---|
| 面墙守卫本体 | `scripts/check_module_wall.py` | 三模式：`--full-repo`／`--changes FILE(-=stdin)`／`--references LIST(@FILE)`；`--probe-root`／`--json`；stdlib-only（tomllib/pathlib/hashlib 未用/subprocess/re） |
| 探针测试 | `tests/test_module_wall.py` | 43 用例：四犯规负例＋全仓正例＋变更集/引用模式＋fail-loud 环境错误＋解析单元＋回归锁（fixture 零 tar/archive 字面量）；探针 tree = tmp 下真树 tracked 清单复制＋git init（零 git archive/tar 依赖） |
| 登记行追加 | `docs/specs/module-capabilities.toml` SYS-SCRIPTS | `scripts/check_module_wall.py` 一行前缀＋description 8＋2→8＋3（同 PR 登记铁律） |
| 探针 transcript | `wall-guard-probe-transcript-2026-11-21.txt` | CLI 级四探针红/绿逐次输出＋全仓三次计时 |

## 规则源（零硬编码）

守卫本体硬编码零路径、零模块 id、零接缝 id；全部规则读两份登记：
- `docs/specs/modules.toml`：16 模块 paths（最长前缀）＋`[meta]` owner。
- `docs/specs/module-capabilities.toml`：`[syszone]` 系统区（dir/root＋categories）、
  `[module.*].entry/api` 公开门面、`[[direct_connection]]` 9 条裁决（接缝白名单）。

执法语义：**消费对方公开门面（entry 覆盖）或登记 API 即合法；其余跨模块直连须有
`direct_connection` 接缝 admit；未登记新文件红；跨归属 rename 改界红。**
观测形态（配置清单、`-f` 存在性检查、census 枚举、版本对齐读）不执法——墙拦
「绕门消费」，不拦「看一眼」。

## 四种犯规红/绿（CLI 实测，transcript 全文见旁件）

| 探针 | 红（with probe） | 绿（restored） | 点名输出 |
|---|---|---|---|
| VAL-WALL-001 未登记新文件 `scripts/evil_probe.py` | exit=1 unresolved=1 | exit=0 unresolved=0 | `RED unregistered-new-file: scripts/evil_probe.py` |
| VAL-WALL-002 白名单外直连（M-GOV 守卫面 import M-DAR 包根，包根不在 api/entry 面） | exit=1 violations=1 | exit=0 | `RED non-whitelisted-direct-import … M-DAR; source owner M-GOV; no … seam M-GOV->M-DAR` |
| VAL-WALL-002 消费形态路径锚（ci.yml `python3 src/infra_core/engine/evolution_utils.py`） | exit=1 violations=1 | exit=0 | `RED path-anchor-violation … owned by M-EVO from M-TIERS … no … seam M-TIERS->M-EVO` |
| VAL-WALL-004 跨归属 rename（`substrate/gates/gate1_interface.py` → `scripts/`） | exit=1（changes 模式） | exit=0 | `RED boundary-crossing-rename … module:M-QG -> unresolved` |

## 全仓正例（VAL-WALL-003 / VAL-CROSS-001）

探针 tree（main＋守卫＋登记行）全仓扫描：

```
mode=full-repo files=823 refs_scanned=437 resolved(module=162 syszone=661 unresolved=0) violations=0
clean  （exit 0）
```

- 9 类已裁决直连全部在白名单放行（`seams` 逐条在 `--json` 输出；零误报）。
- 真树（开发 worktree＝main）同口径：`files=821 resolved(module=162 syszone=659 unresolved=0) violations=0`。
- 命中 16 模块 162＋系统区 661＋未命中 0＝823 全解析（VAL-CROSS-001 计数口径）。

## 性能（VAL-CROSS-002）

| 次 | 耗时 |
|---|---|
| 1 | 0.53s |
| 2 | 0.52s |
| 3 | 0.51s |

最坏 0.53s ≪ 30s 预算（8C/16G 本机实测；开发 worktree 真树同口径 0.50s×3）。

## 聚焦测试（全部在开发 worktree 跑）

| 套件 | 结果 |
|---|---|
| `pytest tests/test_module_wall.py -q` | 42 passed |
| `pytest tests/test_module_capabilities_contract.py tests/test_modules_toml_contract.py -q` | 47 passed（登记行追加不破契约） |
| `pytest -m business_policy -q` | 1339 passed |
| `pytest -m security -q` | 557 passed |
| `ruff check`＋`ruff format --check`（两新件） | clean |
| `mypy --strict scripts/check_module_wall.py` | Success |

## CI 接线边界

本 feature 不接 CI（F11 前置 #785/#791 合入后接线 guards job）。守卫已具备对接形态：
`--changes -`（stdin 吞 `git diff --name-status` 流）＋`--json`＋exit 0/1/2 语义。

## CI 红修复（2026-11-21 追加）

**现象**：run 44830978759（本 PR）pytest/test-groups/ci-ok/quality-gate 红，14 个探针
用例 fixture setup 报 `CalledProcessError: Command '['tar', '-x', '-']' exit 2`，
stderr 逐条 `tar: -: Not found in archive`（Quality Gate 与 QA 的 pytest 腿同根因）。

**根因**：探针基座原构建 `git archive HEAD | tar -x -`。macOS bsdtar 把裸 `-` 操作数
当 stdin 别名（本地全绿）；GNU tar（Linux runner）把它当**成员名**（提取名为 `-` 的
条目），成员不存在即退出码 2。与浅克隆无关——CI pytest job 实际是 `fetch-depth: 0`
全量检出；同代码在本地 depth-1 file:// 克隆也全绿（42 passed），坐实根因是 tar 方言
而非对象面缺失。

**修复**：探针基座改为真树 tracked 清单复制——`git ls-files -z` 清单（已处理
surrogateescape 与 NUL 分隔，与守卫执法口径同源）→ `shutil.copyfile` 逐件复制到
tmp → 独立 git init/add/commit。零 `git archive`、零 tar；文件面与 archive 快照
逐件一致（`test_probe_tree_matches_real_tree_file_count` 原样锁）。

**验证**（模拟环境＋真环境双口径）：
- 负对照（修复前代码）：`PATH` 注入 GNU-tar 语义 shim 模拟 Linux tar 对 `tar -x -`
  的成员名解析 → depth-1 file:// 克隆（`--is-shallow-repository=true`、单 commit）
  复现 CI 同根因：`28 passed, 14 errors`，stderr `tar: -: Not found in archive`。
  另：同一台机 depth-1 克隆**不注 shim**（bsdtar 语义）跑修复前代码 42 passed——
  二次坐实根因是 tar 方言，非浅克隆对象面。
- 正例（修复后代码）：depth-1 模拟克隆同 shim 环境下 `pytest tests/test_module_wall.py -q`
  → **43 passed**；开发 worktree 真树同口径 → **43 passed**（新增回归锁用例
  `test_probe_tree_fixture_has_no_tar_or_archive_dependency`）。
- grep 审计：`tests/test_module_wall.py` 内 `archive`/tar 调用零命中（仅注释说明
  根因历史）；`rev-parse` 仅 `--show-toplevel`（索引面查询，不触对象面）。
