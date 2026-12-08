# archive-pre-sharding · MANIFEST

- 存档时刻：2026-10-30（Asia/Shanghai）· lead 班长制换装退役批次（retire-shards-and-archive）
- 基线分支：`feat/droid-review-lead-engine` @ ba1f580（班长制新链路四连已落：
  引擎件 e08afdc / stdout 修复 bcaa17c / 提示词+安全子代理 af7bac3 / 工作流换装 ba1f580）
- 权威方案：mission architecture.md §2.4（删除清单与保留清单）
- 规则：原样 **复制**（相对路径保持不变），删除前快照；回滚 = 从本目录复制回原路径
- 用途：班长制切换 PR 合并后发现回归时，把分片实现整集打回

## 原路径 → 存档路径

| 原路径 | 存档路径 |
|--------|----------|
| `.github/workflows/droid-review-shards.yml` | `archive-pre-sharding/.github/workflows/droid-review-shards.yml` |
| `.github/review/shard-review-prompt.md` | `archive-pre-sharding/.github/review/shard-review-prompt.md` |
| `src/infra_core/engine/droid_review/plan_shards.py` | `archive-pre-sharding/src/infra_core/engine/droid_review/plan_shards.py` |
| `src/infra_core/engine/droid_review/filter_shard_diff.py` | `archive-pre-sharding/src/infra_core/engine/droid_review/filter_shard_diff.py` |
| `src/infra_core/engine/droid_review/run_shard.sh` | `archive-pre-sharding/src/infra_core/engine/droid_review/run_shard.sh` |
| `src/infra_core/engine/droid_review/recover_shard_findings.sh` | `archive-pre-sharding/src/infra_core/engine/droid_review/recover_shard_findings.sh` |
| `scripts/droid_review/plan_shards.py` | `archive-pre-sharding/scripts/droid_review/plan_shards.py` |
| `scripts/droid_review/run_shard.sh` | `archive-pre-sharding/scripts/droid_review/run_shard.sh` |
| `tests/test_droid_review_shards_workflow.py` | `archive-pre-sharding/tests/test_droid_review_shards_workflow.py` |
| `tests/test_droid_review_sharding.py` | `archive-pre-sharding/tests/test_droid_review_sharding.py` |
| `tests/test_plan_shards_line_budget.py` | `archive-pre-sharding/tests/test_plan_shards_line_budget.py` |
| `tests/test_shard_bounded_exit.py` | `archive-pre-sharding/tests/test_shard_bounded_exit.py` |
| `tests/test_shard_consumer_range_diff.py` | `archive-pre-sharding/tests/test_shard_consumer_range_diff.py` |
| `tests/test_run_shard_error_classification.py` | `archive-pre-sharding/tests/test_run_shard_error_classification.py` |
| `tests/test_droid_review_prompt_contract.py` | `archive-pre-sharding/tests/test_droid_review_prompt_contract.py` |
| `tests/shard_sandbox_helpers.py` | `archive-pre-sharding/tests/shard_sandbox_helpers.py` |
| `tests/test_droid_review_exit137_resilience.py` | `archive-pre-sharding/tests/test_droid_review_exit137_resilience.py` |

## 存档纪律（2026-10-30 实测）

- 全部快照经 `git show HEAD:<path>` 与工作树删除前状态 `cmp` 字节校验一致
- 原语迁移说明：`tests/shard_sandbox_helpers.py` 的通用原语
  （`init_two_commit_repo` / `run_isolated_git`）改名
  `tests/engine_sandbox_helpers.py` 继续服务 lead 引擎测试（非删除面，
  快照仅存档分片时代的命名形态）
- 分片 137 韧性 e2e（exit137_resilience）的等价锁定已由 lead 侧承接：
  tests/test_lead_engine.py（137 重试/哨兵守卫/哨兵-恢复 e2e）+
  Part E 行为锚（时间窗/标记/跨 pass 契约/来源标注 7 例）

## 保留复用（不在本批次删除）

- `publish_findings.py`（src + scripts 镜像 + actions/droid-review-aggregate 字节副本）：
  门禁语义真源，P0/P1→exit 1（VAL-PIPE-007 由现有 publish 系测试继续锁定）
- `repair_shard_findings.py`：JSON 修复器，lead 两段产物（candidates/validated）
  复用（run_lead.sh / run_validator.sh 均消费）
- `classify_shard_failure.sh`：失败分类器，run_lead.sh / run_validator.sh
  失败出口三处消费（lead/validator 段位参数复用）
- `redact_secrets.sh` / `capture_host_log.sh`：脱敏与宿主日志，备料与失败诊断复用
- `recover_lead_findings.sh`：会话抢救（run_lead.sh 消费，exit 137 兜底）
- `run_shard.sh` 内 137 重试/sentinel/心跳纪律机制已由 run_lead.sh /
  run_validator.sh 继承改造（不再依赖被删源文件）

## 退役说明

- 分片入口（plan_shards / run_shard / droid-review-shards / shard-review-prompt /
  filter_shard_diff / recover_shard_findings）在活代码面退役；历史档案与
  evidence/ 下快照不属清理面
- 消费仓升级路径：镜像 pin 改一行指向 lead 管线新 tag（单 tag 姿态，
  见 docs/onboarding/consumer-onboarding.md 更新，capability-export 批次）

## 审查者注记（本节非快照原件，审查/门禁口径）

本目录为**已退役管线的逐字快照**（verbatim archival material，gate0 豁免登记在案）：

- 快照内代码**不是交付面**——不运行、不被任何活代码 import/调用、测试不被收集
  （tests/ 收集根在仓顶 tests/ 目录，不递归 evidence/）。
- 快照中的一切「缺陷」（含测试断言弱、守卫 fail-open、shell 死代码等）反映的是
  **退役当时的历史事实**；按其原样回滚是本存档的唯一用途，改写快照反而破坏
  回滚保真。对快照内容的 review findings 一律视为**不适用（N/A）**，不需要
  也不得在本目录内修复——修复只能发生在活代码面。
- 本文件（MANIFEST.md）与其后追加的说明章节是快照之外的活文档，可正常评审。
