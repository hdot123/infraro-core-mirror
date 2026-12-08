# M3 宿主配置清理记录（m3-host-config-cleanup · 2026-11-25）

VAL-M3-004 批次记录：宿主 `~/.factory/config/repositories.yml` 三条 OLD WORLD
RETIRED 条目的 `engineConsumer: true` 清除＋仓库侧真源口径同步。
（按 api-closeout-worker skill 裁定记录四段格式：论断/证据/裁定/落地。）

## 论断（待清理面）

- 宿主 `~/.factory/config/repositories.yml` 恰有三条 `engineConsumer: true`，
  全部为 OLD WORLD RETIRED 条目：
  - `memory-core`（hdot123-org/memory，2026-09-14 default 已迁 infraro）
  - `mencbo`（hdot123-org/mencbo）
  - `infraro`（hdot123/infraro，NEW WORLD ACTIVE 声明仓——但作为引擎消费面已退役）
  其余 10 条仓条目（infra-core/ci-templates/gitlab-ci-standards/linear-dashboard/
  gateway-admin/workbot/tiku/jiaoxue/youzy/infraro-core）本就无 engineConsumer 键。
- 广播链选仓真源＝宿主配置：`webhook-scripts/trigger-release.sh::select_consumers`
  （:78 `repo.get('engineConsumer', False)`）逐仓派发 release-gateway 会话；
  三条在册 ⇒ 发版公告广播面持续含退役仓（mission 就绪底稿"旧入口/漂移"项）。

## 证据（file:line／实测输出，66 号件全 transcript）

- 清理前：`grep -c "engineConsumer: true"`＝3（行 25/37/85）。
- 备份：`{missionDir}/artifacts/repositories.yml.bak-2026-11-25`，166 行，
  sha256 `b0ed56cbbe4818814e33204e168e2bd132985c5adb622dee9bc778881ccf729e`
  与清理前原文件逐字节一致（shasum 对平）。
- 清理后 grep＝0；`diff 备份 现文件`＝恰 3 行删除（25d24/37d35/85d82），
  其余行零变更；YAML 解析 7 teams/13 repos 结构完整。
- 广播面探针：挂载 trigger-release.sh --dry-run（REPO_CONFIG 指宿主文件，
  LOCKS/LOG 隔离到一次性 tmp 目录，零副作用）⇒ `Selected consumers: (none)`。
- T3-04 探针同步前后对：同步前 FAIL「= 0 处（文档口径 3：memory/mencbo/infraro）」
  （真实漂移信号）；同步后 PASS「= 0 处」。

## 裁定

1. **条目本体保留**（mission 已裁定"条目本体按裁定保留或删除"取保留）：三条
   OLD WORLD 条目的 repoPath/githubRepo/paths 键是宿主 Droid 会话项目路由配置，
   与引擎消费面（engineConsumer 键）正交；只摘消费键，不动路由面——最小 diff 纪律。
2. **计数口径真源回写**（计数锁纪律，library/count-locks 口径）：宿主清理移动了
   `scripts/livetruth_probes.py` T3-04 锁定的 `engineConsumer: true` 计数（3→0），
   同批对平口径常量/探针标题/矩阵 #17 注记＋`fullstack-test-plan.md` §3.1/§7.2
   两处派发映射散文（旧映射字面保留为历史口径注记）＋计数锁回归测试落地。
   本批 M-TIERS probe_notes 增量入登记（wall-registry-change 声明通道，67 号件
   双向探针）。crosswalk 表（11 号件）M-TIERS 验证格重渲染 verify OK。

## 落地（变更清单）

宿主（不入 git）：
- `~/.factory/config/repositories.yml`：仅删除三行 `engineConsumer: true`
  （行 25/37/85），备份见上。

仓库侧（本 PR，基 origin/main 5e5ae87）：
- `scripts/livetruth_probes.py`：ENGINE_CONSUMER_EXPECTED 3→0（带日期注记）、
  T3-04 标题/docstring/FAIL 文案对平、矩阵 #17 设计段注记对平。
- `tests/test_livetruth_probes_contract.py`：新增
  `TestT304EngineConsumerCountLock` 5 例（口径常量锁＋注册表标题锁＋
  PASS/FAIL/缺失三态行为锁）。
- `docs/guides/fullstack-test-plan.md`：§3.1 P-1 派发映射、§7.2 步骤 5 机制注意
  两处散文对平（终态＝空集；旧三仓映射保留为历史口径）。
- `docs/specs/module-capabilities.toml`＋`docs/specs/modules.toml`：声明行追加
  M3 宿主清理批段；M-TIERS probe_notes 增量登记。
- `evidence/step4-api-wall/closeout/11-crosswalk-table.md`：M-TIERS 验证格
  机械重渲染（生成器 render）。

门禁帧：见 66 号件 transcript（契约测试/guard/ruff/verify/hardening-verify）。

## 遗留

- Open PR 链：#855（registry-hygiene）也改两 TOML 声明行——若它后合需 rebase
  对平声明行文本（纯声明行文本，无语义冲突面）。
- 发版公告广播面终态＝空集：下一次引擎发版时 trigger-release.sh 走
  「无消费者 → 安静退出，不写锁」路径（:218），零派发——消费仓接入按
  consumer-onboarding.md 声明即接入语义另行登记，属运营面非本批。
