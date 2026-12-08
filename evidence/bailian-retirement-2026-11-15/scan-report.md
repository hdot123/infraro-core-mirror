# 百炼直连卫生清理甲-1 · droid-autofix 腿退役 · 全仓引用面扫描清零表（gh-689）

- 扫描时点：2026-11-15（feature 分支 factory/bailian-retire-autofix-gh-689-6887158066 施工后，工作树口径）
- 锚定基线：main @ a61850767c2e951d6078ec78354fd1b9a8f7a804（施工时 origin/main，BLR-1「锚定 main @ a618507」）
- 退役对象：`.github/workflows/droid-autofix.yml`（"Droid Autofix" workflow，CI 失败自动修复腿）——百炼直连漏网腿
- 死因（大哥甲-1 全退役裁定，2026-11-15；调查面 bailian-hygiene-01-confirm.md 四件）：
  1. 模型供给仍走 BAILIAN_API_KEY＋`https://coding.dashscope.aliyuncs.com/v1`（qwen3.7-plus），与 droid-task.yml:6 头注「2026-10-04 迁移：BAILIAN 已退役（fz-r5-drift-addendum §1）」矛盾——退役裁定执行不全，本腿＝漏网腿；
  2. 自动开火开关 `AUTOFIX_AUTO_ENABLED=false` 自 2026-09-12T20:26:52Z 起 69 天未翻值；
  3. 全史 2025 条 run 全 skipped（真跑史仅 2026-09-12 两帧 failure 试跑）；
  4. workflow_dispatch 手动路径全史零条。
- 完成判据（收档规矩补②退役连引用面条款）：五针零活引用（双域）＋本表落档＋契约退役锁定＋叙述面四同步＋平台面删除呈请登记。
- 锚面勘误记录（BLR-1 逐行复核）：锚表行号按 a618507 实测复核——`:104 selfheal`＝tests/test_exception_catcher.py:104 `selfheal_exhausted` 锚 ✓；`:824 bootstrap`＝tests/test_droid_task_executor.py:824 `Validate payload 白名单` 上下文锚 ✓（bootstrap 面契约载体实测＝test_p9_selfheal_chain.py:54 起自愈链契约组＋test_board_sync_workflow.py:3492 起 bootstrap 契约组）；`:1166 executor`＝超界勘正——executor 测试文件实测 1134 行，slot-release 凭证面载体＝tests/test_droid_task_executor.py:1104-1133（slot-release 契约组：stamp 分离面 :1125）。

## 一、拆除面（本体＋补偿面）

| # | 面 | 文件 | 动作 |
|---|----|------|------|
| 1 | autofix 腿本体 | `.github/workflows/droid-autofix.yml` | **整文件删除**（git rm，release-announce.yml 退役先例同构）——拆除含：头注 :8-10 BYOK/百炼/BAILIAN_API_KEY 宣称；settings 步 :274-307 Bailian 端点/secret/模型名（qwen3.7-plus）；:65-67 AUTOFIX_AUTO_ENABLED 开关门（job 级 if）；:367 附近 #671 中间态 `-m` 接线（exec 步 `-m "$BYOM_MODEL"`——随腿自然终止，不回改 #671）；:240 `curl app.factory.ai/cli` 纯下载式安装步（INFRA-1053 契约唯一纯下载式载体） |
| 2 | 清单登记 | `docs/specs/modules.toml` | M-FIX 模块 paths 移除 droid-autofix.yml 单行（autofix_demo.py 行保留、M-FIX 模块不清除） |
| 3 | workflow 数 | `.github/workflows/` | git 跟踪 28 → 27 件（droid-autofix.yml 移除） |

## 二、配置/凭证引用面（vars/secrets）

| 引用 | 拆除前所在（tracked 面） | 拆后 |
|------|------------------------|------|
| `secrets.BAILIAN_API_KEY` | droid-autofix.yml settings 步（env 注入） | **workflow 树零活引用**（非注释行口径）；org secret 对象删除＝大哥侧账号面，**呈请登记**（org-governance-spec :124 已改行＋registry 已退役表行） |
| `vars.AUTOFIX_AUTO_ENABLED` | droid-autofix.yml :65-67 job 开关门 | **workflow 树零命中**；repo variable 对象删除＝大哥侧账号面，**呈请登记**。残余引用＝Mac webhook 守卫缺省等价面（`webhook-scripts/lib/p0a-guard.sh:107` `${AUTOFIX_AUTO_ENABLED:-false}`、trigger-ci-droid.sh、ci-timeout-watchdog.sh 注释行）——缺省即 false 与变量删除语义等价（工单裁定守卫语义无损），该面属后续同型清理范围本单零触碰 |

仓库 GH 平台面（对象清理属大哥操作面，本单零平台写，只登记呈请）：
- org Actions secrets：`BAILIAN_API_KEY` 删除呈请（大哥 2026-11-15 甲-1 已裁随删；合入后铸造席按义务只读 API 复查回贴，未执行时如实登记「呈请已裁待执行」，不伪造清零）
- repo variables：`AUTOFIX_AUTO_ENABLED` 删除呈请（同上口径）
- 本单不 dispatch 生产 workflow、不动 rulesets、不真合任何 PR

## 三、测试锚定面（grep tests/ 先查后动——契约防爆面）

先查后动清单（改前用例数 @a618507 基线 48 passed 0 skipped；五件集中跑实测）：

| 测试文件 | 改前 | 原锚 | 处置（改后） |
|---------|------|------|------------|
| `tests/test_fifo_trust_gates.py` | 21 用例 | AUTOFIX_YML 常量＋`_autofix()`/`_autofix_step_by_id()` 读文件依赖；TestAutofixTrustGate 9 用例（读 yml 的信任门组件契约） | 文件级勘正：常量与读文件 helper 拆除；TestAutofixTrustGate 改写退役锁定锚 6 用例（workflow 缺位＋workflow 树零活引用＋信任门三面转锚现役载体：quality-gate.yml unlock-rerun :73/quality-gate :106 同仓 wr 门、selfheal-bootstrap 零下载式安装、droid-task slot-release dispatch-only＋GITHUB_TOKEN 只读）；notify_filter 终态锚改零死名形态（不依赖 yml）；pipeline/resolve 面用例零触碰。改后 20 用例 |
| `tests/test_droid_autofix_notify_filter.py` | 6 用例 | `_load()`/`_steps()` 读 yml；notify_filter 步形态锚＋ctx/cap 在位锚 | 整文件改写退役锁定（4 用例：载体缺位×2＋ci.yml 零 notify job＋workflow 树六针零字面量；ctx/cap 两形态锚并入「载体缺位⇒notify-only 形态不可产」逻辑等价锁） |
| `tests/test_droid_cli_install_shadowing.py` | 11 用例 | AUTOFIX 常量＋`_workflow_install_script(AUTOFIX, "autofix")` 参数化夹具；TestShadowingGuardScope.test_all_carriers_present 锚载体在位 | 文件级勘正：清点函数 `_pure_download_carriers()`（零载体=直通；新纯下载式载体出现即自动武装 INFRA-1053 全套义务）；TestShadowingGuardScope 改退役锁定 4 用例（载体缺位＋零下载式载体在役定性＋残余 curl 引用全属 D1-c HOST_CANDIDATES fallback 形态定性＋host-first 反向契约在位）；TestDroidCliInstallShadowingGuard 9 守卫断言改遍历现行清点（当前空集直通全绿）；test_droid_review_host_first_contract_untouched 零触碰。改后 13 用例 |
| `tests/test_droid_autofix_retired.py` | 0（新建） | — | 新建退役契约 8 用例：本体缺位＋域一 workflow 树五针零活引用（非注释行）＋域二 tracked 全仓五针零活引用（排除 evidence/**＋tests/＋CHANGELOG.md；白名单登记面四件＋缺省等价面三件）＋缺省等价面语义自守＋registry/inventory/org-spec/扫描表四叙述面在档断言 |
| `tests/test_autofix_demo.py` | 4 用例 | autofix_demo.py drill 正样本契约 | **零触碰**（在役非死链路，工单明列） |
| `tests/test_p0a_guard.py` | 6 用例 | Mac webhook 守卫三态（AUTOFIX_AUTO_ENABLED 缺省 false 语义） | **零触碰**（缺省等价面，变量呈删后守卫语义无损） |

改后（六件触及＋新建集中跑）：**55 passed 0 skipped**（fifo 21→20＋notify-filter 6→4＋shadowing 11→13＋retired 0→8＋demo 4＋p0a 6——fifo 净 -1 系信任门 9 组件用例转锚 6 用例后映射锁组 +2；notify-filter 净 -2 系 ctx/cap 两形态锚并入「载体缺位⇒形态不可产」单锁；shadowing 净 +2 系清点定性新锚；基线漂移为零红起跑）。

## 四、判定口径红线（零 diff 核验）

- `scripts/check_zero_red.sh`：**未触碰**（本单不涉排除名变更——droid-autofix 腿全史 skipped，不产零红毒化面）。
- `scripts/quality_gate_judge.py`：**未触碰**。
- 自检：`git diff HEAD -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` → 空（零 diff）。
- workflow 树 actionlint：删除件不涉；守卫测试跑 yaml.safe_load 全树零炸（六针扫描与缺位锚对全树 27 件逐件 safe_load 通过）。

## 五、全仓扫描结果表（退役后 tracked 面 git grep，五针）

域一（workflow 树 `.github/workflows/*.yml` 全域，非注释行口径）：**五针全域零命中** ✅（注释行历史注记两处定性见下）。

域二（tracked 全仓，排除 evidence/**＋tests/＋CHANGELOG.md；登记面/缺省等价面白名单）：

| 针 | 退役后命中（非排除面） | 定性 |
|----|----------------------|------|
| `BAILIAN_API_KEY` | docs/governance/droid-runner-pilot-byok-record.md（2026-09-08 BYOK 裁定历史档）；docs/governance/external-parts-registry.md（已退役表登记行）；docs/governance/org-governance-spec.md（:124 呈删改行）；docs/guides/exception-point-inventory.md（退役注） | 登记/历史档，**零活引用** ✅ |
| `coding.dashscope.aliyuncs.com` | registry（登记行死因面）；inventory（退役注） | 登记，**零活引用** ✅ |
| `AUTOFIX_AUTO_ENABLED` | registry（登记行）；inventory（退役注）；webhook-scripts 三件（缺省等价面：p0a-guard.sh `${AUTOFIX_AUTO_ENABLED:-false}` 缺省即 false＋trigger-ci-droid.sh 调用＋ci-timeout-watchdog.sh 注释行） | 登记＋缺省等价面（变量删除语义无损，后续同型清理范围零触碰） ✅ |
| `droid-autofix.yml` | .github/workflows/droid-task.yml（:529/:542/:740 注释行历史注记——push persist-credentials 先例引用，非活引用，文件属本单零触碰面）；registry（登记行）；inventory（退役注） | 注释史注＋登记，**零活引用** ✅ |
| `Bailian` | .github/workflows/droid-review-watchdog.yml（:26 注释行——quota-sweep BYOK 429 史注，非活引用，文件属本单零触碰面） | 注释史注 ✅（quota-sweep BYOK 遗物叙述清理属后续同型面，工单出口条件明列不在本单范围） |

**结论：退役连引用面清零达成。** 剩余命中全部落在合法面：①登记/退役注/历史档（registry、inventory、org-spec :124、byok-record）；②缺省等价面（webhook-scripts 三件，语义自守锚在退役契约件）；③注释行历史注记（droid-task.yml 三行、droid-review-watchdog.yml 一行——均在工单零触碰面，活引用判定按非注释行口径）；④守卫自体（tests/）。零活代码/活配置引用残留。

## 六、收工自检输出（快照）

- 触及契约件集中跑（六件含新建＋demo＋p0a）：55 passed（BLR-7 全绿）
- `.venv/bin/ruff check`（触及 4 件 Python）：零红；`ruff format --check`：零红（4 files reformatted 后复检通过）
- 红线零 diff：`git diff HEAD -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` → 空
- workflow 数：28 → 27 tracked（droid-autofix.yml 移除）
- `git grep` 五针排除面后活引用零命中（本表 §五双域结果）
- 平台面回读态：org secret `BAILIAN_API_KEY`＋repo variable `AUTOFIX_AUTO_ENABLED` 均**呈请已裁待执行**（大哥侧账号面；本单零平台写；合入后铸造席按义务只读 API 复查回贴，不伪造清零）

——表终。gh-689（百炼直连卫生清理甲-1）worker 2026-11-15。
