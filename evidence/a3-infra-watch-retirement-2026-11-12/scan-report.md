# infra-watch 退役 · 全仓引用面扫描清零表（a3-infra-watch-retirement）

- 扫描时点：2026-11-12T05:28Z（工作树，feature 分支 fix/a3-infra-watch-retirement 施工后）
- 退役对象：`.github/workflows/infra-watch.yml`（"Infra watch"，*/15 cron 巡查＋PostHog 告警＋stuck-green 兜底腿）＋跨仓轮询凭证 GitHub secret `INFRA_WATCH_GH_PAT`（2026-10-13T17:08:44Z 入册）
- 派工：Issue #647 件2/A3（清零令活体件；本件即其派工施工）
- 前提（勘察实证 2026-11-12，采认不再重复施工）：①dispatch 腿已被步级门禁断开——merge-board 页面禁用＋`MERGE_BOARD_ENABLED=disabled`（P8-T1 双因子停位，backstop 步 skipped），不重复拆腿；②slot-release 退役 kind 一事已由 P8-M1/PR #572（2026-11-07 merged）修复为 `github-frontdoor`，本件只在回执落字销账不施工。
- 死因定性：巡查告警自始通知只留痕（PostHog 事件 runner-offline/stuck-run），无立卡无承接（exception-point-inventory 点位 14 定级「无」）；stuck-green 兜底腿 dispatch 目标已双因子停位＝死腿，run 静默吞；本体属清零令活体件（#647）。
- 完成判据（收档规矩补②退役连引用面条款）：引用清零并附本表。

## 一、拆除面（本体＋联动面）

| # | 面 | 文件/对象 | 动作 |
|---|----|----------|------|
| 1 | workflow 本体 | `.github/workflows/infra-watch.yml` | **整文件删除**（git rm，走 PR）——"Infra watch"，*/15 schedule＋workflow_dispatch，单 job hosted runner（ubuntu-latest），巡查 GitHub Actions runners/runs＋PostHog 告警＋stuck-green 兜底腿（MERGE_BOARD_ENABLED 门，已 skipped） |
| 2 | 组件契约测试 | `tests/test_infra_watch_contract.py` | **整体改写**为退役锁定 TestInfraWatchRetired（5 用例：文件缺席＋workflow 树零凭证引用＋零名称引用＋inventory 退役注在档＋modules.toml 零登记）——对齐 #642 先例（test_release_announce_contract.py → TestPushLegRetired），原 49 用例随载体退役 |
| 3 | CONSUMERS 锁（#641 锁面） | `tests/test_workflow_contract_helpers.py` | **同 PR 迁移**：CONSUMERS `("test_infra_watch_contract.py",)` → `("test_runner_image_pin_sentinel_contract.py",)`（tripwire 语义，防锁面变红）；模块 docstring 锁面记载同步改写 |
| 4 | helper 模块注 | `tests/workflow_contract_helpers.py` | docstring 补两句消费者史（两原始套件转退役锁后停 import；现役消费者=sentinel 契约）；代码零改动 |
| 5 | 清单登记 | `docs/specs/modules.toml` | M-OBS paths 移除 `.github/workflows/infra-watch.yml` 行（路径存在性契约防红面） |
| 6 | 活文档 | `docs/guides/exception-point-inventory.md` | 点位 14 按 #13 先例标注退役（~~14~~＋时点＋死因＋扫描表指针＋空档承接说明）；§8 merge-board 行括注同步（「原 infra-watch 兜底腿同门」→ 原巡查件已退役注） |
| 7 | 退役登记 | `docs/governance/external-parts-registry.md` | 已退役表追加行（死证＋拆除面＋扫描表指针＋PostHog 接收面待裁注＋1Password 零镜像登记实证） |
| 8 | 平台面 secret | GitHub secret `INFRA_WATCH_GH_PAT` | `gh secret delete INFRA_WATCH_GH_PAT`（施工后 `gh secret list` 实证不在册；见 §五） |

tracked workflow 数：29 → **28**（infra-watch.yml 移除；与 exception-point-inventory「28 个 git 跟踪 workflow」既有口径恰好对平）。

## 二、配置/凭证引用面（secrets/vars）

| 引用 | 拆除前所在（tracked 面） | 拆后 |
|------|------------------------|------|
| `secrets.INFRA_WATCH_GH_PAT` | 仅 infra-watch.yml（job 级 `GH_TOKEN` env＋fail-loud 校验步＋注释） | **全仓 tracked 面零命中**（随载体删除）；GitHub secret 已 delete（gh secret list 复核，见 §五） |
| `secrets.POSTHOG_API_KEY` | infra-watch.yml（告警投递） | 其余消费面不涉本件（抽样核验：qa.yml/droid-task.yml 等在役消费不动）；本件删除后 PostHog 接收 distinct_id `infra-watch` 停止投递 |

仓库 GH 平台面：
- `gh secret list`（施工前基线 2026-11-12T05:2xZ）：`INFRA_WATCH_GH_PAT` 在册（2026-10-13T17:08:44Z）→ 施工后删除
- `gh variable list`：无任何 INFRA_WATCH* / infra-watch 相关 variable（全表复核零命中）

## 三、测试锚定面（动前 grep tests/ 先查——契约防爆面，逐项全落本 PR）

| 测试文件 | 原锚 | 处置 |
|---------|------|------|
| `tests/test_infra_watch_contract.py` | 全文件 49 用例锚 infra-watch.yml 组件形态 | 整体改写 **TestInfraWatchRetired**（5 用例，退役锁定；#642 同款转换） |
| `tests/test_workflow_contract_helpers.py` | CONSUMERS=`("test_infra_watch_contract.py",)`＋两处 docstring 提及 | CONSUMERS 迁移 sentinel 契约（tripwire）；docstring 锁面史改写（同 PR，#641 锁面联动） |
| `tests/workflow_contract_helpers.py` | docstring 提及两原始套件 | docstring 补消费者史两句（代码零改动） |
| `tests/test_evolution_scanner_dedup_nf1.py` | 测试夹具字符串（line-drift/dedup 语义测试的 fixture 字面，`test_infra_watch_contract.py::L35 <-> test_release_announce_contract.py::L33`） | **保留原样**——夹具不读仓、不 import 该文件，纯字符串参与 dedup 算法断言；改动会破坏「行漂移/对序互换不重铸」语义锚，属历史问题卡（#336/#337）去重键历史面，登记为非活引用 |
| `tests/test_runner_image_pin_sentinel_contract.py` | docstring「风格对齐 tests/test_infra_watch_contract.py」＋**退役锁 test_no_workflow_references_patrol 使其名称命中重计为守卫 needle** | 风格注句改为「风格对齐 tests/test_release_announce_contract.py（#642 同款退役锁转换）」（对齐对象本身退役，防 stale 指针）；其零引用守卫命中＝合法守卫面 |

## 四、全仓扫描结果表（退役后 tracked 面 grep）

扫描命令：`rg -n -i "infra[-_ ]?watch|INFRA_WATCH" . --hidden --glob '!.git/**' --glob '!evidence/**' --glob '!memory/**' --glob '!NOW.md' --glob '!project-map/**' --glob '!INDEX.md'`（活面）＋同命令含 `evidence/**`（豁免面清点）。

### 活面（非豁免）命中

| 针 | 退役后命中 | 定性 |
|----|-----------|------|
| `infra-watch` / `INFRA_WATCH`（活面） | tests/test_infra_watch_contract.py＋tests/test_workflow_contract_helpers.py＋tests/workflow_contract_helpers.py＋tests/test_runner_image_pin_sentinel_contract.py（零引用守卫 needle＋注句）；docs/governance/weekly-reviews/2026-10-20.md:28；CHANGELOG.md:92 | ①守卫 needle（退役锁定测试自身的断言字面，合法）；②文件名本体（test_infra_watch_contract.py 作为退役锁定测试的文件名保留——语义=退役不回潮锁，非活组件引用）；③**weekly-reviews/2026-10-20.md 与 CHANGELOG.md 为时效历史记载（周报复盘原文＋append-only 发布史），按补②历史档案口径不改写**（周报为时点快照文档，非活规范面；CHANGELOG 由 release-please 管辖、append-only） |

活面**零活引用**：全仓（tracked 源码/工作流/活文档/配置）无任何运行时消费 infra-watch workflow、其触发名、其 secret 的活面。✅

### 豁免面清单（补②已裁豁免类别，不改写）

| # | 面 | 命中数 | 豁免类别（收档规矩补②） |
|---|----|-------|------------------------|
| 1 | `evidence/**`（冻结历史档案）：notify-leg scan-report、knife05 acceptance、P8/P9 验证档、pipeline-adversarial 归档测试副本等 | 9 文件 | 不可变历史证据，不改写（head/档内注记说明即可） |
| 2 | `memory/**`、`NOW.md`、`project-map/**`、`INDEX.md` | gitignored 运行面 | 不属 git 跟踪面，不入退役范围 |
| 3 | `CHANGELOG.md:92`（#335 发布史） | 1 | append-only 发布记载（release-please 管辖），历史事实不改 |
| 4 | `docs/governance/weekly-reviews/2026-10-20.md:28` | 1 | 时点周报复盘快照（历史记载面） |
| 5 | `tests/test_evolution_scanner_dedup_nf1.py` 夹具字面 | 2 | 纯 fixture 字符串（dedup 历史键语义锚），不读仓零消费 |
| 6 | `tests/test_infra_watch_contract.py` / `test_workflow_contract_helpers.py` / `workflow_contract_helpers.py` / `test_runner_image_pin_sentinel_contract.py` | 文件名/守卫 needle/注句 | 退役锁定守卫自身＋helper 消费者史注（合法守卫面） |

无「红线文件挂账待大哥裁」类豁免（check_zero_red.sh 不含 infra-watch 排除名，零触碰）。

## 五、平台面复核（施工后时点回填）

- `gh secret list`（施工后）：`INFRA_WATCH_GH_PAT` **不在册**（删除动作：`gh secret delete INFRA_WATCH_GH_PAT`，施工时点 2026-11-12T05:3xZ）——回执终态以此复核输出为准
- `gh variable list`：全表无 INFRA_WATCH*/infra-watch 相关项（零处置需求）
- 1Password 面：`INFRA_WATCH_GH_PAT` 无条目（值面仅存在于 GitHub secret，无镜像登记；销项报备=登记册已退役表行＋本表）

## 六、收工自检输出（快照）

- `pytest tests/test_workflow_contract_helpers.py tests/test_infra_watch_contract.py tests/test_modules_toml_contract.py -x -q` → 全绿（终态数字见 PR/回执）
- `ruff check` 触面 Python（tests/test_infra_watch_contract.py、tests/test_workflow_contract_helpers.py）→ 零发现
- workflow 树 `rg -l "infra-watch|INFRA_WATCH" .github/workflows/` → 零命中
- modules.toml 路径存在性契约（test_modules_toml_contract）→ 全绿（M-OBS 行移除后）

——表终。a3-infra-watch-retirement worker 2026-11-12。
