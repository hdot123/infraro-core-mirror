# 43 张同名卫生卡性质判定与收敛处置（收档后清理单 ⑤ · 2026-11-11）

> 大哥清理单第 ⑤ 项。对象：`[evolution] CODE_HYGIENE_DUPLICATE_BLOCK` 全 open 43 张
>（#336–#525，2026-10-13 至 2026-11-02 立）。先判性质，后处置；结论落本档。

## 一、性质判定：**同一批扫描发现的重复立卡与少数真重复对并存；非 43 处独立问题**

抽全 43 张卡体逐张比对 Location/Evidence（原始抓取见同目录 `hygiene-cards-locations.tsv`）：

1. **成对镜像重复（同对 A↔B / B↔A 各立一张）＝12 张**：
   #336↔#339（`_load_workflow`，release_announce↔infra_watch）、#337↔#340（`_get_triggers`），
   #355↔#356（`_upload_step`，run_shard_error↔shard_bounded_exit）——扫描器对「文件A↔文件B」
   与「文件B↔文件A」双向各立一张，同一发现重复立卡。
2. **同文件多行位聚簇（同一函数 capture_run 的 L601/L621/L635/L725/L826/L846/L860/L950/L1248/L1514
   两两组合）＝20 张**（#398-#408、#422、#425、#426、#429、#430、#435、#436、#441、#442、#447）：
   `tests/test_publish_findings_baseline.py` 内 `capture_run` 重复铺开形成的 **C(5,2)=10 对（第一簇）
   ＋ C(6,2)=15 对中现存 10 对（第二簇）**——同一根因（同文件测试工具函数复制粘贴）的一次发现
   被逐对立卡放大成几十张。
3. **evidence/ 存档目录内的历史档案互检＝8 张**（#458、#463、#464、#467、#468、#471、#472，
   另 #421 为活测试与存档快照互检）：Location 全部指向
   `evidence/pipeline-adversarial-2026-10-25/archive-pre-cutover/` 归档快照文件——
   **归档证据目录与活仓/互检产生的假阳性立卡**（归档件按定义不许改写），连同 #421 共 8 张。
4. **真重复发现（独立成对）＝其余 6 张**：#368（`_seed_completed_dispatch`）、#380（`_budget_events`）、
   #410（`test_shellcheck_clean`）、#412（`_run_cli` 同文件 L285/L388）、#475（`_pr`）、
   #508（`setup_method` 同文件 L351/L481）、#521（`fake_gh` 同文件 L217/L266）、
   #524（capture_run 跨文件 92%）、#525（`fake_run`）——各自指向不同文件对/函数，
   为扫描器的**独立有效发现**（但其中 #524/#525 与 capture_run/fake 家族同根源）。

**结论**：43 张 open 卡背后实质是 **约 15 个独立发现**；其中 12 张为双向镜像重复、
20 张为同根因逐对放大、8 张（含 #421）为归档目录假阳性。无一属「43 处独立问题」。

## 二、处置（已执行，全部附中文评论指向总卡）

**总卡选定＝#398**（信息最全簇的代表：capture_run 第一簇首张，同文件聚簇形态最典型；
且该簇修复路径最明确——抽共享 helper，先例＝#624 已对 `_load_workflow`/`_get_triggers` 同款施工）。

| 组 | 卡号 | 处置 |
|----|------|------|
| 镜像重复（3 组 6 张中关 3 张 B 面） | #339、#340、#356 | 关闭→指向 #336/#337/#355（各组的 A 面） |
| capture_run 聚簇 | #399-#408、#422、#425、#426、#429、#430、#435、#436、#441、#442、#447（19 张） | 关闭→指向 #398 |
| 归档目录假阳性 | #421、#458、#463、#464、#467、#468、#471、#472（8 张） | 关闭→注明「归档证据目录内文件互检假阳性，归档件不改写，不立修复卡」 |
| 独立发现保留 open | #336、#337、#355、#368、#380、#410、#412、#475、#508、#521、#524、#525（12 张） | 保留——按文件/函数分组留给后续修复轮（分组清单见下） |

**保留卡分组清单（后续修复轮的作业面）**：
- `tests/test_release_announce_contract.py ↔ tests/test_infra_watch_contract.py`：#336（_load_workflow 96%）、#337（_get_triggers 100%）——**已由 #624 施工收敛**（factory/slot-release-INFRA-1396 分支已抽 `tests/workflow_contract_helpers.py`；该 PR 收口后两卡即可关）。
- `tests/test_run_shard_error_classification.py ↔ tests/test_shard_bounded_exit.py`：#355（_upload_step 100%）。
- `tests/test_chain_trigger_evolution_guard.py ↔ tests/test_dispatch_ledger.py`：#368（_seed_completed_dispatch 89%）。
- `tests/test_budget_gate.py ↔ tests/test_record_dispatch.py`：#380（_budget_events 97%）。
- `tests/test_chain_trigger_evolution_guard.py ↔ tests/test_sync_webhook_scripts.py`：#410（test_shellcheck_clean 85%）。
- `tests/test_plan_shards_line_budget.py` 同文件：#412（_run_cli L285/L388 82%）。
- `tests/test_fifo_trust_gates.py ↔ tests/test_pr_queue_controller.py`：#475（_pr 81%）。
- `tests/test_droid_review_lead_workflow.py` 同文件：#508（setup_method L351/L481 92%）。
- `tests/test_livetruth_probes_contract.py` 同文件：#521（fake_gh L217/L266 86%）。
- `tests/test_publish_findings_baseline.py ↔ tests/test_publish_findings_blocking_exit.py`：#524（capture_run 92%，与总卡 #398 同根源修复）。
- `tests/test_publish_findings_crossrun_dedup.py` 同文件：#525（fake_run L1295↔ 96%）。
- 总卡本体：#398（capture_run 聚簇代表，含 #524 同根源修复路径）。

**Scanner 面改进建议（随档记录，不单开卡）**：①双向镜像去重（排序对 A<B 只立一张）；
②同文件聚簇按函数聚合成单卡；③Location 命中 `evidence/**/archive*` 直接跳过。
