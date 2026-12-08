# 07 号件：U-1 engineConsumer 重登记记录（宿主新行＋计数锁 0→1＋散文对平）

日期：2026-11-28（feature s6-m3-u1-engineconsumer-re-registration · M3）
范围裁定引用：闸1（2026-11-26 用户确认）——U-1 兼做：(b) infraro 重登记 engineConsumer＋(a) fullstack-test-plan.md :492 文案更正。
对应契约断言：VAL-S6-U1-001（重登记＋计数锁）、VAL-S6-U1-002（全仓对平）。
编号勘误（2026-11-28 收档批）：本件初稿编号 06；#888（06 号件＝VAL-M4-004/007 复验判定记录）先落 main 后，本 PR #887 再插入即与之 add/add 冲突——已合并件不可改写，本件按序改落 **07**（`git mv` 重命名，内容零变更，标题与本文编号注同步）。

## 总判读（三态按实）

- **VAL-S6-U1-001 passed**：宿主 repositories.yml infraro 条目新行 `engineConsumer: true`（备份先行，SHA-256 同帧）；计数锁 0→1（`ENGINE_CONSUMER_EXPECTED = 1`＋两处标题「口径 1」）；契约测试翻转全绿（39 passed）；散文 :161/:492 两处对平 1 消费者口径；T3-04 探针真机实测 PASS（真值声明 = 1 处）。
- **VAL-S6-U1-002 passed**：`rg` 全仓计数锁点扫描零漂移残留（§4 全帧）；test-count-locks 补差集 245 passed；guard full-repo 串行 violations=0。

## §1 宿主配置面（仓外，不入 git PR）

- **备份**：`~/.factory/config/repositories.yml` → mission artifacts `artifacts/repositories.yml.bak-20261128-032622`。
  - 备份与原文件 SHA-256 逐字节一致：`f17fc8a173f621acb375f5f1c90db4759651e4586130be801215c3954c0c44c3`（两帧同值）。
  - 备份帧 = 闸1 复核帧语义（零 engineConsumer 键），与 precondition 一致。
- **新行**（infraro 条目 githubRepo/defaultBranch 行后、default 行前，8 空格缩进）：

  ```yaml
        engineConsumer: true  # 2026-11-26 U-1 重登记（闸1 裁定兼做）：第 1 个消费者
  ```

  grep 帧：`75: engineConsumer: true  # …`；`grep -c 'engineConsumer: true'` = **1**。
- 本行属宿主面，不进任何 PR；回滚路径 = 从备份文件恢复该行删除（幂等）。

## §2 计数锁 0→1（仓内，前门 PR）

`scripts/livetruth_probes.py` 三处＋叙事注记：

| 位置 | 旧 | 新 |
|---|---|---|
| `ENGINE_CONSUMER_EXPECTED`（原 :1134 一带） | `= 0`＋单日期注记 | `= 1`＋双日期注记（2026-11-25 清理叙述保留＋2026-11-26 重登记补记，防旧日期注记自相矛盾） |
| T3-04 探针标题（原 :1215） | 「计数对平（口径 0）」＋docstring「（0）」 | 「计数对平（口径 1）」＋docstring「（1）」＋重登记注记 |
| T3_PROBES 注册项（原 :1455） | 「口径 0」 | 「口径 1」 |

`tests/test_livetruth_probes_contract.py::TestT304EngineConsumerCountLock` 翻转（8 断言语义逐个核对，pass/fail 双向）：

1. `test_caliber_declares_zero_with_dated_rationale` → `test_caliber_declares_one_with_dated_rationale`：常量 `==1`；新增「2026-11-26 注记在场」断言（防旧注记自相矛盾）；原「2026-11-25 在场」「退役三仓旧散文清除」「计数==3 残留清除」三断言保留。
2. `test_registry_title_synced`：标题断言「口径 0」→「口径 1」。
3. `test_probe_passes_when_count_matches_caliber` → `test_probe_fails_when_count_below_caliber`：0 声明 vs 口径 1 → **FAIL**（欠登记红；原 0→0 PASS 用例翻转，非恒 PASS 防掏空语义保持）。
4. 新 `test_probe_passes_when_count_matches_caliber`：1 声明 vs 口径 1 → **PASS**（原 1 声明 vs 0 FAIL 用例的正向翻转）。
5. 新 `test_probe_fails_when_over_declared`：2 声明 vs 口径 1 → **FAIL**（超登记红——口径是等值锁不是下限；0→1 翻转后新增的对称面，防「只查下限」弱化）。
6. `test_probe_counts_yaml_key_not_raw_substring`（NBI-7）：夹具不变（散文注释＋`: false`＋quoted prose＝零真声明），期望态 PASS→**FAIL**（欠登记语义下零真值必须红；防字面子串计入的意图保持——若吃子串会计出 2 处仍 FAIL，本用例另由 8 号用例封住假 PASS 面）。
7. `test_probe_fails_when_config_missing` / `test_probe_fails_when_yaml_unparseable`：语义与口径无关，未动（缺失/坏 YAML 恒 FAIL）。
8. `test_probe_ignores_unrelated_boolean_trues`（NBI-7 负向补刀）：夹具含恰 1 处真声明（repoKey:y），期望态 FAIL→**PASS**＋「1 处」detail 断言保持（其它布尔真键不计入＋真值恰 1 双语义一次锁定）。

TDD 帧：实现前 4 failed / 5 passed（红确认）；实现后全绿。

## §3 散文对平（docs/guides/fullstack-test-plan.md）

- **:161（§3.1 P-1 用例 3）**：「宿主清理后为空集……预期 0 消费者」→「2026-11-25 宿主清理**曾为**空集……2026-11-26 U-1 重登记（闸1 裁定兼做）：infraro（hdot123/infraro）重声明 engineConsumer: true，本用例预期 **1 消费者**＝infraro」。
- **:492（§8.2 步骤 3）**：「**下游三仓**按 …githubRepo 映射核对（hdot123-org/memory、hdot123-org/mencbo、hdot123/infraro）」→「engineConsumer 仓按 …映射核对（2026-11-26 U-1 重登记后为 infraro＝hdot123/infraro，**1 消费者**；2026-11-25 清理批前的历史口径曾为三块…）」——「下游三仓」旧口径更正。
- **:405（§7.2 步骤 5 顺带对平）**：同段「宿主清理后当前为空集」陈旧句同步为「曾为空集…重登记后 1 消费者」，并补登记纪律句（测试仓登记 engineConsumer 须同批对平计数锁/测试/散文）——闸1 裁定「(a) 修 :492」的机制面延伸，防下一次计数移动重演漂移。

## §4 计数锁全仓对平帧（VAL-S6-U1-002）

`rg -n "engineConsumer" --glob '!evidence/**'` 全仓扫描（本批后）：

- 计数锁点（**全部对平**）：`scripts/livetruth_probes.py`（常量＋docstring＋标题×2＋detail 文案）＋`tests/test_livetruth_probes_contract.py`（翻转后断言/夹具）＋宿主 `repositories.yml:75`（仓外，非 rg 面但 grep 帧在 §1）。
- 其余命中面（语义判别＝非计数锁，零漂移）：README.md:101/:109、docs/onboarding/consumer-onboarding.md（接入指南通用口径，无计数值）；docs/architecture.md:184（路由键定义）；webhook-scripts/trigger-release.sh（选仓逻辑，无计数）；tests/test_trigger_release_contract.py / test_mac_members_wiring.py（沙盒 fixtures）；test_documentation_contract.py（文档锚 `engineConsumer:\s*true` 在场断言——:161/:405/:492 更新后仍在场，本批实测全绿）；docs/specs/*.toml（audit_face 工作流名引用，非计数）；consumer-a/b 类命中＝2026-09-25 已退役测试仓的历史档语义（rollback/readiness/4a-channel/emergency 等），不属 engineConsumer 计数口径（T2-05 注销态探针独立在役）。
- 结论：计数移动面全部同批对平，零漂移残留。

## §5 验证命令帧（按实）

| 命令 | 结果 |
|---|---|
| `pytest tests/test_livetruth_probes_contract.py -q` | 38 passed（基线）→ 翻转中红 → **39 passed**（终态；+1＝新增超登记对称用例） |
| `pytest test_module_wall/test_api_b3/test_module_capabilities/test_modules_toml/test_api_symbol/test_documentation -q`（count-locks 补差集＋文档契约） | **245 passed** |
| `python scripts/check_module_wall.py --full-repo`（pytest 退出后串行） | files=1194 violations=0 clean（基线 1188＋mission evidence 面增量 6，非本 feature 面） |
| `ruff check`＋`ruff format --check`（触面两文件） | clean／2 files already formatted（livetruth_probes.py:111 noqa 警告为存量） |
| 真机 T3-04 探针（真实宿主 config 加载实测） | `PASS \| engineConsumer 真值声明 = 1 处` |
| `grep -c 'engineConsumer: true' ~/.factory/config/repositories.yml` | `1` |

## §6 边界与登记

- 宿主 repositories.yml 改动**不入 git PR**（mission AGENTS.md：仅本 feature 可动、动前备份）；本件以备份 SHA 帧＋新行帧留证。
- 仓内改动（livetruth_probes.py＋契约测试＋fullstack-test-plan.md）走前门 PR；混合变更评估已实跑：本批 5 行 name-status 变更集（3 M 仓内＋2 evidence 面）实喂 `check_module_wall.py --changes` → 判词帧 `mode=changes … violations=0 / clean / exit 0`；parse_changes 复核 registry_faces=[]（REGISTRY_FACE_FILES 词表不含本批任何文件）、function_faces=5——mixed-registry-change 判据结构上无从触发，PR 无需声明行。
- 编号轨迹（按实留痕）：construction-anchors 原记「05 号件＝U-1」；U-3 判词验证先落 05 号件（05-changes-ci-wiring-verdict-verification.md，#885）→ 本件按序落 06（PR #887 初稿）；#888（VAL-M4-004/007 复验判定记录）随后落 06 号件入 main，本 PR 与 main 冲突解决时改落 **07**（初稿 06 从未合入，无已合并件改写）。
- 叙事日期纪律：全部旧「2026-11-25 宿主清理」叙述保留原语义（曾为空集），新日期「2026-11-26 重登记」以补记形式并列——无自相矛盾句式残留（「已注销/当前为空集/0 消费者」零残留，§4 帧载）。
