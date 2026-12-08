# 第十阶段 M1 基线卷宗 — 44 ID 对平＋47 入口冻结（baseline-snapshot-p10）

## 卷首口径

- **清点日期**：2026-12-06（工具链日期；git 对象时间为准入判据）
- **基线 HEAD**：`7d074aa2947170acd9aae82967e5d7235ad0b28c`（`git rev-parse HEAD` 实测；短 `7d074aa`，提交时刻 `2026-12-06T13:24:12+08:00`）
- **对照基线**：第九阶段 `947906dabbdbd3c08d46d790e511f31f3c1c3b0d`（＝旧 `dispatch-snapshot.json` 的 `baseline_commit`）。44 ID 表行号属 `27d5449` 语义基线（`census-task-dispatch.md` 文件头明示等价于 `947906d` 同树），当前 HEAD 与 947906d 相差六笔提交，其中**四笔**（`ab08e16` #962 / `1878a6c` #964 / `772a6db` #966 / `7d074aa` #967）落在 44 ID 宿主文件上，另两笔（`89a5720` #961 / `2332ab8` #965）只新增证据/探针文件（#965 零触碰任何 44 ID 宿主——`git show --stat 2332ab8` 仅 `tests/test_seal_registry_drift_contract.py` 一个文件，r4 重放帧见 §2.2）；原写「三笔（#965/#966/#967）」与实态不符（VAL-BASE-002 叙事更正，r4）。
- **旧 SHA**：`1c0c8789b84c22d400dcd531c3ca7dcd3729f410369a8cde82c7ae5b3f2583c2` 只作历史参照，**不是对平判据**。
- **数据源**：`evidence/route-baseline-phase9-2026-12/baseline-inventory.md`（44 ID 七字段表）＋同目录 `dispatch-snapshot.json`（47 入口／4 语义类）＋`before-run/`、`correction-table.md`、`exception-table.md`；`library/dispatch-map.md`、`library/census-gotchas.md`（预置证据图，不豁免核验）。
- **纪律**：全程只读；`~/.factory/webhook/hooks.json` 只取 `id`/`execute-command` 字段（禁读 `value`）；`~/Library/LaunchAgents/*.plist` 用 `plistlib` 按 `Label`/`ProgramArguments`/调度键过滤（禁 `cat` 整段）；禁执行 webhook-scripts 任何脚本；禁任何写面 API。
- **写入面**：仅本目录（`evidence/baton-recovery-phase10-2026-12/`）新建未跟踪证据文件；零 commit／branch／PR；已跟踪文件零修改。

---

## 一、新基线快照与幂等自证

### 1.1 产物

`evidence/baton-recovery-phase10-2026-12/dispatch-snapshot-p10.json`

| 字段 | 值 |
|---|---|
| `schema` | `route-dispatch-baseline/2-phase10` |
| `frozen_at` | `2026-12-06T13:24:12+08:00`（HEAD 提交时刻，从 git 对象导出，非墙钟） |
| `baseline_commit` | `7d074aa2947170acd9aae82967e5d7235ad0b28c` |
| `baseline_commit_short` | `7d074aa` |
| `generation_command` | 当时 `python3 $TMPDIR/m10-staging/gen_dispatch_snapshot.py --output <target>`（**临时生成器，§1.1 注：该 staging 脚本已随会话临时目录回收、当前不存在**；user-testing r1 复算用等价重建件 `evidence/m1-census/baseline/reconstruct_snapshot.py`，按 §1.1 规则重建后两进程字节一致） |
| `entry_count` | 47（与旧快照 47 条相等） |
| `file_count` | 29（仓内宿主文件集合，取自旧 47 条的 `dispatch_entry` 宿主 token 去重） |
| `sha256_of_files_payload` | `1c16ac45a07fb62e0c3edaba9e26b10548ec7d9a0402337f6c59bdfae49d3427` |
| `self_sha256` | `3f0a01f1c15fab9d58ad5ec236ab1fb0c57c57d85f34539774337b9935d72769`（不含 `self_sha256` 键的字节载荷 SHA256，机械可复算） |
| 落盘文件整体 SHA256 | `dccb119a361d831ad3d1856f7c105dac734f51e3403ed54e234c1b5faad56660` |
| 落盘字节数 | **20700**（BS-12 更正：原写 20615 是手误，`wc -c evidence/baton-recovery-phase10-2026-12/dispatch-snapshot-p10.json` 实测 20700） |

**快照口径**：与第九阶段同构——`entries` 数组逐条复制旧快照 47 条（ID/`dispatch_entry`/`route_name`/`model_selection_semantics`/`evidence`/`note` 六字段零改写），`semantics_classes` 四类零改写；新增 `files`＝逐仓内文件 SHA256 清单（29 件，`git cat-file --batch` 以固定 ref 取 blob 内容计算 SHA256，算法同 `scripts/hardening_baseline.py:144-171` 的 `ref_blob_sha256_batch`），`external_faces`＝5 个非仓内宿主面（`~/.factory/config/repositories.yml`、`~/.factory/webhook/hooks.json`、`~/Library/LaunchAgents/com.factory.poll-releases.plist` 三件有 live SHA256；`webhook-scripts/...`、`CF` 两件非单文件面，SHA 标 `null`）。

### 1.2 幂等性自证（VAL-BASE-001）

两次独立进程对同一树重算，逐字节一致：

```
[GEN-1] python3 $TMPDIR/m10-staging/gen_dispatch_snapshot.py $TMPDIR/m10-staging/dispatch-snapshot-p10.json      → exit 0
[GEN-2] python3 $TMPDIR/m10-staging/gen_dispatch_snapshot.py $TMPDIR/m10-staging/dispatch-snapshot-p10-verify.json → exit 0
[IDEM-1] cmp .../dispatch-snapshot-p10.json .../dispatch-snapshot-p10-verify.json → exit 0（逐字节一致）
[SHA] 两文件 SHA256 均 dccb119a361d831ad3d1856f7c105dac734f51e3403ed54e234c1b5faad56660
```

`self_sha256` 独立复算：从落盘 JSON 删除 `self_sha256` 键、按 `json.dumps(ensure_ascii=False, indent=2) + "\n"` 重序列化，SHA256 得 `3f0a01f1…`，与落盘值一致（复算帧 exit 0）。

**生成器注记（BS-12，user-testing r1）**：上帧的 `gen_dispatch_snapshot.py` 是当时 `$TMPDIR/m10-staging` 下的临时脚本，已随临时目录回收、当前仓内与 staging 均无实体；validator 依 §1.1「快照口径」规则重建等价生成器于 `evidence/m1-census/baseline/reconstruct_snapshot.py`（missionDir 取证面），两进程各生成一份与落盘快照 `cmp` exit 0、SHA 同为 `dccb119a…`。故本卷 `generation_command` 字段仅记历史命名，**可复现入口以 reconstruct_snapshot.py 为准**；重放判据取本卷 §3.2/§3.4 HEAD 锚或 phase-9 `baseline-inventory.md`，不取 `entries[].dispatch_entry`（I-07）。

### 1.3 逐文件 SHA256 清单（29 件，HEAD 提交树 blob 口径）

| # | 路径 | SHA256 |
|---|---|---|
| 1 | `.github/actions/setup-byom-go-github/action.yml` | `94cf2f375dd89b18f0dfd6fd7d203d8dd8e9c61f4e1336fcb54409d3bdc08740` |
| 2 | `.github/workflows/droid-frontdoor.yml` | `ac64d6c1588f1d925ad1db4de39b37977b5eff4d44d7f3acbe195659e46ac4dd` |
| 3 | `.github/workflows/droid-review-lead.yml` | `fa8e71cf54f6f3c02cc01692573d2de716ee533e70d291f2c11189ad11f63b38` |
| 4 | `.github/workflows/droid-task.yml` | `b9ce41239e548d9ff7c1442f3f466b045000cad386a7c4ad7802b76f675c4461` |
| 5 | `.github/workflows/evolution-scan.yml` | `fb91ace6474de1b189dd7e4a20332c4b77cdce0b56be5132362ab404459e70cb` |
| 6 | `.github/workflows/quality-gate.yml` | `e59631fed824abe6670f8cc8d6af50a0fdf819fd20adbfa972fa1a1975ec54da` |
| 7 | `actions/auto-merge/action.yml` | `b5643ab96f66bb5980af3824f8af0a67c3c6927e3df9f6d84fcea18212bd0061` |
| 8 | `docs/architecture.md` | `0bfff4825d2bb7dabe2b1c8c71964b21b415d984fad26d1721369935f1c90c81` |
| 9 | `docs/governance/external-parts-registry.md` | `4d5092b7fc88d46fc43e49c1e1f634773ab91fd62b7460f5d6a7608e5e0eef57` |
| 10 | `docs/governance/gate-ledger.md` | `cfddce88a227a9627815683d0ab0f1a6ba42b70b670e1c234bfbbca63cf624a6` |
| 11 | `docs/guides/escape-hatch-do-not-merge.md` | `bdefc065072313af6cb286375085406d354bbc451a46b80660f68415b4163a28` |
| 12 | `docs/specs/module-capabilities.toml` | `7c183a6324d1b60348a155ca089092300738acdf4c7509e22ddf229829b4b792` |
| 13 | `docs/specs/modules.toml` | `cc2311c404573ae78fe11fee0f6e7749828e779a28378e7acecb328e1764ace8` |
| 14 | `scripts/assert_factory_credits_zero.py` | `82fffb97269ac4474aa3dac2c02436061958f4394537460e4d1c4756bb94480b` |
| 15 | `scripts/board_sync_parse.py` | `339a5c303606442718b8271df5695081a2c9185a44db4dffb67f60c639875eff` |
| 16 | `scripts/frontdoor_parse.py` | `1e861a677ccde34e498f5b92a65ed2144e82f8fd22912a8ff99fd537bca41ede` |
| 17 | `src/infra_core/engine/droid_review/lib/lead_session.sh` | `53996e5be4fe2ed5e5ab328588fb0db3163fc742f422ab466d34cf2b9c3a6631` |
| 18 | `src/infra_core/engine/droid_review/run_lead.sh` | `8b8cb527606146fe675d29f5a0bee7c90266a7204f06fa163689d4c78de3512a` |
| 19 | `src/infra_core/engine/evolution_scanner.py` | `39fa3bed9babfd4d8e371876e338cf727c78fcfa63419062916e596eb4e5675b` |
| 20 | `src/infra_core/engine/inflight_cap.py` | `85f28f60c4731df7834034000971b0792df7b7aaa846c25c580237643d5367b4` |
| 21 | `webhook-scripts/gateway-patrol.sh` | `9c2bd36f6022289f031de9b16ad9a2df0d55b67ce42d755177860637d651e0e5` |
| 22 | `webhook-scripts/lib/dispatch-ledger.sh` | `504c399d50d9e1aef63249e35039e1b88e9e29c1bbce85760940a0996b8ee200` |
| 23 | `webhook-scripts/lib/evolution-channel.sh` | `ebb8321f8e72bc3e030f693b17112693076a820faec40d51ac87ac10fcbeeeba` |
| 24 | `webhook-scripts/poll-releases.sh` | `ca47452d2bc97741b209ef147754b63e9e3fa5d253547008065764a3b8b21365` |
| 25 | `webhook-scripts/reconcile-evolution.sh` | `f049a79648a7e252ff9b802b36fe4f4ef7af3e86699de6cfd2c02d9a2c31d4e2` |
| 26 | `webhook-scripts/trigger-ci-droid.sh` | `86d128c91040bfc17ae1f7890f3e30ac6f8760dc0f3b3b20721b5c8b629f73ae` |
| 27 | `webhook-scripts/trigger-droid.sh` | `1bf9418d44543d1a8e86be67ded6587a11a127a00343018c46463aecb576a83f` |
| 28 | `webhook-scripts/trigger-error-droid.sh` | `4be01e766858c3e11f36400d02b8ec4c5b306c5ea5288845ed582951b44f4ac2` |
| 29 | `webhook-scripts/trigger-release.sh` | `14da1468f781caf68c793d819f41bf54259403c67e95abe5dce24c9a71191b69` |

仓内 29 件全部经 `git ls-tree -r --name-only --full-tree HEAD <path>` 逐件核在（exit 0，零缺失）；SHA 以 `git cat-file --batch` 从固定 ref 的 blob 内容计算，与工作树无关。

---

## 二、44 ID 对平表（VAL-BASE-002）

**对平判据**：①ID 集合对平（TD-01..20=20、MR-01..09=9、ET-01..15=15，共 44，无断档）；②登记状态对平（在跑/休眠/已退役/已删除/在仓不可达/登记面/系统区）；③`dispatch_entry` 宿主文件与行号在 HEAD 实态可复现；④差异逐条登记。旧 SHA 仅历史参照。

### 2.1 ID 集合与状态对平（44 行）

| ID | 基线登记状态 | HEAD 实测状态 | 对平结论 | 宿主锚（HEAD 实测） |
|---|---|---|---|---|
| TD-01 | 在跑 | 在跑 | 一致 | `src/infra_core/engine/inflight_cap.py:979-990`（`dispatches` POST 在位） |
| TD-02 | 在跑 | 在跑 | 一致 | `src/infra_core/engine/inflight_cap.py:887-896`（`task_id` 在位） |
| TD-03 | 在跑 | 在跑 | 一致 | `.github/workflows/droid-frontdoor.yml:468-482`（dispatch 在位） |
| TD-04 | 在跑 | 在跑 | 一致 | `scripts/frontdoor_parse.py:219-263`（文件与段在位） |
| TD-05 | 在跑 | 在跑 | 一致 | `.github/workflows/droid-task.yml:649-653`（`droid exec` 在位） |
| TD-06 | 在跑 | 在跑 | 一致 | `.github/workflows/droid-task.yml:147-170`（`cast_stamp` 在位） |
| TD-07 | 在仓不可达（死代码，待裁 #5） | 在仓不可达 | 一致（不可达≠无帽，放行腿 `:1535,:1580,:703-704` 在跑） | `.github/workflows/droid-task.yml:333-337`（`linear-gateway` if 在位） |
| TD-08 | 在跑（linear-gateway 段休眠 B2-5） | 同 | 一致 | `webhook-scripts/trigger-droid.sh:933-955`（ledger 段在位）；E7 活副本 1448 行 vs 仓 1566 行（差 D-01） |
| TD-09 | 在跑 | 在跑 | 一致 | `webhook-scripts/trigger-droid.sh:392-413`（`route_repo` 在位） |
| TD-10 | 在跑（仓外） | 在跑 | 一致 | `~/.factory/config/repositories.yml` 实测在位（SHA `e3c4aec3…`）；#966 存在性登记补齐（差 D-02） |
| TD-11 | 在跑 | 在跑 | 一致 | `webhook-scripts/lib/dispatch-ledger.sh:148-200`（`ledger_claim` 在位） |
| TD-12 | 在跑 | 在跑 | 一致 | `src/infra_core/engine/evolution_scanner.py:53-58`（`from inflight_cap import` 在位） |
| TD-13 | 在跑（声明面；R1 待核） | 同 | 一致 | `.github/workflows/evolution-scan.yml:16-23`（段在位） |
| TD-14 | 休眠（B2-5 待删） | 休眠 | 一致 | `~/.factory/webhook/hooks.json:3` `id=linear-to-droid`（只取 id/execute-command）；#966 存在性登记补齐（差 D-02） |
| TD-15 | 在跑 | 在跑 | 一致 | `webhook-scripts/lib/evolution-channel.sh:117-156`（REJECTED+exit 在位） |
| TD-16 | 在跑（补发腿不取 claim） | 同 | 一致 | `webhook-scripts/reconcile-evolution.sh:1696-1698`（`trigger-droid` 在位） |
| TD-17 | 在跑（注入旁支） | 在跑 | 一致 | `webhook-scripts/trigger-ci-droid.sh:56,247-261,784`（r7 补 `:784` 动作原语行本身锚，与 §3.2 TD-17 行口径一致——BS-16c r6 已补 §3.2、r7 收尾锚定批补 §2.1） |
| TD-18 | 在跑（登记面） | 在跑 | 一致 | `docs/specs/module-capabilities.toml:911`（`events_produced` 在位，原锚 `:908-910` 因 #962 头行插入 +1 漂移，差 D-03） |
| TD-19 | 在跑（登记面） | 在跑 | 一致 | `docs/specs/modules.toml:206-217`（M-CAP paths 在位） |
| TD-20 | 已删除（历史件） | 已删除 | 一致 | `docs/governance/gate-ledger.md:85`（2026-11-22 批2 条目在位） |
| MR-01 | 在跑 | 在跑 | 一致 | `.github/actions/setup-byom-go-github/action.yml:12-15`（`byom-model` 在位） |
| MR-02 | 在跑（FALLBACK-LITERAL 残面） | 同 | 一致 | `src/infra_core/engine/droid_review/lib/lead_session.sh:23-27`（`BYOM_MODEL`/fallback 在位） |
| MR-03 | 在跑（ROUTE-ONLY，裁定 #7） | 同 | 一致 | `webhook-scripts/gateway-patrol.sh:22-23`（`PATROL_MODEL`/`FALLBACK_MODEL` 在位） |
| MR-04 | 在跑 | 在跑 | 一致 | `.github/workflows/droid-task.yml:651-653`（`BYOM_MODEL` 在位） |
| MR-05 | 在跑 | 在跑 | 一致 | `src/infra_core/engine/droid_review/run_lead.sh:300-306`（`BYOM_MODEL` 在位） |
| MR-06 | 在跑 | 在跑 | 一致 | `scripts/assert_factory_credits_zero.py:95-113`（`factory_credits` 在位） |
| MR-07 | 在跑（登记面；E4 账号1 受阻待核） | 在跑 | 一致（账号1 仍待核 #2=②） | `docs/governance/external-parts-registry.md:21`（E4 行在位；#967 补 `droid-test-gateway`，差 D-02——BS-6 更正：原写 D-04 指错差异号，#966 存在性登记补齐条目编号是 D-02） |
| MR-08 | 在跑（固定外部中继） | 在跑 | 一致 | `.github/actions/setup-byom-go-github/action.yml:82`（`dynamic/droid-review` 在位） |
| MR-09 | 在跑（系统区，与模型路由无关） | 在跑 | 一致 | `docs/specs/module-capabilities.toml:1344-1349`（SYS-CF charter 在位） |
| MR-01-C1 | 在跑（调用点 1/3） | 在跑 | 一致 | `.github/workflows/droid-task.yml:278`（`uses: setup-byom-go-github` 在位） |
| MR-01-C2 | 在跑（调用点 2/3） | 在跑 | 一致 | `.github/workflows/droid-review-lead.yml:353`（在位） |
| MR-01-C3 | 在跑（调用点 3/3） | 在跑 | 一致 | `.github/workflows/droid-review-lead.yml:746`（在位） |
| ET-01 | 在跑（linear-gateway 段休眠） | 同 | 一致 | `webhook-scripts/trigger-droid.sh:249-250`（`evolution-channel` 在位） |
| ET-02 | 在跑（Mac 注入腿；上游 exa 链退役） | 同 | 一致 | `webhook-scripts/trigger-ci-droid.sh:56,247-261,784`（r7 补 `:784` 动作原语行本身锚，与 §3.2 ET-02 行口径一致——BS-16c r6 已补 §3.2、r7 收尾锚定批补 §2.1） |
| ET-03 | 在跑（活触发＝poll-releases） | 在跑 | 一致 | `webhook-scripts/trigger-release.sh:378-388`（`release-gateway` 在位） |
| ET-04 | 在跑 | 在跑 | 一致 | `webhook-scripts/trigger-error-droid.sh:319,:323,:326`（HEAD 实测真锚（BS-12b r3 重锚）：`:319` ECHO echo 行、`:323` exec 实体行、`:326` `--tag error-gateway` 实参行；BS-7 更正史：原写 `:25` 是 `GITHUB_REPO=...` 赋值行，r1 先行重锚 `:319,:326`，r3 补 `:323` 并消除 §3.2/§2.1 口径差） |
| ET-05 | 在跑（活触发面） | 在跑 | 一致 | `webhook-scripts/poll-releases.sh:3-12`（在位） |
| ET-06 | 在跑（launchd 全集 10 件） | 在跑 | 一致 | `launchctl list` 实测 14 条 com.factory*/com.busiji*（本面取 L1-L10 十件，另 4 件新发现见 **I-03**；BS-8 更正：原写「D-05」指错差异号，外围新发现条目是 I-03）；#966 存在性登记补齐（差 D-02） |
| ET-07 | 部分休眠（6 条 hooks.json 路由） | 部分休眠 | 一致 | `~/.factory/webhook/hooks.json:3,116,216,296,339,429` 六 id 实测在位（只取 id/execute-command）；#966 存在性登记补齐（差 D-02） |
| ET-08 | 在跑（判定单源） | 在跑 | 一致 | `scripts/board_sync_parse.py:577-592`（`should_auto_merge` 在位） |
| ET-09 | 在跑（判定单源） | 在跑 | 一致 | `scripts/board_sync_parse.py:1490-1520`（`queue_guard_merge_verdict` 在位） |
| ET-10 | 在跑（判定支撑） | 在跑 | 一致 | `scripts/board_sync_parse.py:497-507`（`is_whitelisted` 在位，AST 同步锁 `tests/test_board_sync_workflow.py:5158`） |
| ET-11 | 已退役（历史件） | 已退役 | 一致 | `docs/architecture.md:232-254`（退役记载在位） |
| ET-12 | 在跑（老管线） | 在跑 | 一致 | `actions/auto-merge/action.yml:260`（`--squash --delete-branch` 在位） |
| ET-13 | 在跑（改判后口径） | 在跑 | 一致 | `.github/workflows/quality-gate.yml:228-293`（cancel/neutral 在位） |
| ET-14 | 在跑（急停在册） | 在跑 | 一致 | `docs/guides/escape-hatch-do-not-merge.md:1-19`（在位） |
| ET-15 | 在跑（登记面） | 在跑 | 一致 | `docs/specs/module-capabilities.toml:528-534`（wildcard 五要素在位，`:530` 实测；+1 漂移 D-03） |

**对平统计**：44/44 状态一致；36 件宿主 SHA 未变（26 仓内文件零 diff），**5 个 ID**（TD-18/MR-07/MR-09/TD-20/ET-15）引到 3 个漂移宿主文件（行号漂移逐条如下；r4 叙事更正：原写「8 件」是计数手误，§2.1 表内宿主列落在漂移文件的行实测恰 5 行，`awk` 对表行按宿主列 `grep -cE 'external-parts-registry|gate-ledger|module-capabilities'`＝5）。分类无冲突：`在跑` 面无一件变休眠/退役；`休眠`（TD-14）、`已删除`（TD-20）、`已退役`（ET-11）、`在仓不可达`（TD-07）四类例外保持第九阶段口径。

### 2.2 落在 44 ID 宿主文件上的四笔提交差的落面登记

`git log --oneline 947906d..HEAD` 实测六笔：`89a5720`(#961 证据冻结)、`ab08e16`(#962 登记映射留账)、`1878a6c`(#964 封印重锚)、`2332ab8`(#965 双端一致探针)、`772a6db`(#966 登记册更正)、`7d074aa`(#967 账号3 补册)。其中落在 44 ID 宿主文件上的正好**四笔**（#962/#964/#966/#967；逐笔 numstat r4 重放：#962 `gate-ledger.md` +1／`module-capabilities.toml` +1，#964 `gate-ledger.md` +1，#966 `external-parts-registry.md` +17/−1＋`gate-ledger.md` +2，#967 `external-parts-registry.md` +3/−3＋`gate-ledger.md` +4；#965 零触碰任何宿主文件——`git show --stat 2332ab8` 仅 `tests/test_seal_registry_drift_contract.py`；原写「三笔（#965/#966/#967）」是叙事计数错误，r4 更正）：

| 差 ID | 提交 | 改动宿主 | 行数变化 | 影响 44 ID | 对平处置 |
|---|---|---|---|---|---|
| D-01 | `772a6db` (#966) | `docs/governance/external-parts-registry.md` | 87→103（+16） | TD-08/ET-01 E7「零 diff」失实已更正为「已漂移／仓为真源」（`:24`）；TD-10/ET-06/ET-07 三件仓外件存在性登记补齐（`:87-103` 新增存在性登记节） | 状态不变（在跑/休眠均保持）；锚 `:24` 仍指 E7 行，存在性登记新增行 `:99` 在卷中引用；E7 活副本 1448 行 vs 仓 1566 行由 `census-gotchas.md:20` 与实测 SHA 双重证成，登记更正≠生产面重同步（另案） |
| D-02 | `772a6db` (#966)+`7d074aa` (#967) | `docs/governance/external-parts-registry.md` | 同上 | #967 在 `:12` 将 CF 账号3 workers 2→3、`:21` E4 行补 `droid-test-gateway`、`:56` 云面 9→10 | MR-07 登记面不变（在跑，账号1 仍待核 #2=②）；账号3 件数 2→3 属裁定 #3＝① 补全入册，与 44 ID 宿主文件行为零 diff；#965/#966/#967 三代差在此文件叠加，行号以 HEAD 实测为准 |
| D-03 | `ab08e16` (#962) | `docs/specs/module-capabilities.toml` | 1388→1389（+1，头部插 `wall-registry-change: true` 声明行） | TD-18 `events_produced` 由旧锚 `:908-910` 漂到 `:909-911`（实测 `events_produced = ["droid-task"]` 在 `:911`）；ET-15 wildcard 段由 `:527-533` 漂到 `:528-534`（实测 `events_consumed.wildcard.scope` 在 `:530`，947906d 时点在 `:529`） | 行号统一 +1 重锚，内容零改写；对平结论「一致（行号漂移）」；`modules.toml` M-CAP paths `:206-217` 未变 |
| D-04 | `2332ab8` (#965) | 新增 `tests/test_seal_registry_drift_contract.py` | +122 行（新文件） | 不落在任何 44 ID 宿主文件；F-TD-18-a 盲区补钉（封印指纹↔登记面双端一致探针） | 列为新发现件（对平面外、非派发入口），登记在差异节 D-04，不改动任何 ID 状态；不属 47 入口，不计入入口分母 |
| D-05 | `772a6db` (#966)+`7d074aa` (#967) | 随链封印再锚（`evidence/step3-modularization/baseline-fingerprints/M-GOV.json`、`summary.json`） | 指纹更新 | 不落在任何 44 ID 宿主文件；属封印面而非派发面 | 仅登记为「封印随链前进」，不参与 44 ID 行为对平；`resolved_commit` 语义按 `census-gotchas.md` 封印条（`:334`） |

**四笔差的关键判读**：#965 只加探针测试（不触碰派发面、零触碰 44 ID 宿主）；#962 加 gate-ledger 留账与 module-capabilities 头行（行号 +1 漂移源）；#964 封印重锚（gate-ledger 尾部 +1）；#966 更正登记册（E7 口径、三件仓外件存在性）＋封印再锚；#967 补全账号3 `droid-test-gateway` 入册＋封印再锚。四笔合计对 44 ID 的**行为语义零改动**，差异全部落在登记面行号/件数，不构成状态漂移。旧快照 SHA `1c0c8789…` 是 947906d 时点的快照文件指纹，新快照 SHA `dccb119a…` 是 7d074aa 时点的快照文件指纹，二者不同属预期，不作判据。

---

## 三、逐入口清单冻结（VAL-BASE-003）

起点＝旧快照 47 条派发入口（TD×20＋MR×12〔含 MR-01-C1/C2/C3〕＋ET×15）。§3.1/§3.2 冻结的是**旧 47 条在 HEAD 的逐锚回读**（4 语义类、六字段沿用旧快照，逐条见 `dispatch-snapshot-p10.json.entries`），不是 HEAD 派发面的独立全量枚举——BS-10 修复轮按 user-testing r1（VAL-BASE-003）补齐：用 `rg -n --hidden` 从 HEAD 独立重扫派发调用面（裸 `rg` 静默跳过 `.github/`，r1 已证实漏扫），新发现的 9 条调用点逐条列于 **§3.4**，作为 47 分母之外的**新增入口登记**，并入 §3.3 差异表 I-09；BS-15 r4（user-testing r3）再按扩容模式集增补 4 条（NEW-10..13，含 `trigger-droid.sh:1314` 崩溃重试腿）；BS-16（r4/五轮，user-testing r4/r5，VAL-BASE-003）按大哥 2026-12-06 裁定（rerun/cancel＝对已有 run 的发起动作，计入）以另一方法（`git grep` rerun/cancel 动作形）再增补 11 条（NEW-14..24）。**§3.4 合计二十四条（BS-10 九条＋BS-15 四条＋BS-16 十一条）；HEAD 派发面全量分母＝47＋24＝71（终态口径，全卷统一，见 I-08/I-10 与 §3.4 分母口径段）**。本节给出来源对账、每入口五要素摘要、新旧差异登记与独立枚举增补。

### 3.1 四源枚举与对账

| 来源面 | 实测方法 | 计数 | 对平 |
|---|---|---|---|
| 仓内 workflow 触发面 | `git ls-files .github/workflows/*.yml` ＋逐文件 `rg '^on:'`；**派发调用面另用 `rg -n --hidden`（裸 `rg` 静默跳过 `.github/`）独立重扫** | 26 件（26＝26＝26，图外 0）；47 入口中宿主为 workflow 的 **10 件**（TD-03/05/06/07、**TD-13**、MR-01-C1/C2/C3、**MR-04**、ET-13；BS-9 更正：原写 8 件漏计 TD-13 `evolution-scan.yml:16-23` 与 MR-04 `droid-task.yml:651-653`，该两行在本卷 §2.1 `:110`/`:121` 在册；BS-13 r3 重锚：本行写作时点 §2.1 TD-13/MR-04 实在 `:110`/`:121`，上轮 BS-9 记 `:108`/`:119` 与实态不符）——**HEAD 独立枚举另发现 24 条派发/触发调用点（见 §3.4），不在 47 分母内**（BS-10 九条＋BS-15 四条＋BS-16 十一条＝§3.4 NEW 廿四条，全量分母 47＋24＝71；r5 同口径更正：本行「9 条」原指 BS-10 九条，BS-15/BS-16 增补后 §3.4 合计廿四条，见 §3.4/I-08/I-09/I-10） | 与 phase9 `census-completeness.md:24-60` 全触发矩阵对平；HEAD 独立枚举帧见 §3.4 |
| hooks.json 宿主路由 | `python3` 只读解析 `~/.factory/webhook/hooks.json`，仅取 id/execute-command | 6 条（id 行 `:3,:116,:216,:296,:339,:429`）：linear-to-droid（休眠）、wiki-refresh、ci-failed、factory-errors、posthog-error、ci-complete | 与 phase9 6 条对平；47 入口中 TD-14、ET-07 两条直接引 hooks.json（其余四条以各脚本 ID 登记，不重复计数） |
| launchd 件 | `launchctl list` ＋ `~/Library/LaunchAgents/*.plist` 用 plistlib 过滤 Label/ProgramArguments/调度键 | `launchctl list` 命 14 条 com.factory*/com.busiji*；L1-L10 十件在册（ET-06 宿主面），另 4 件为新增面外件（见差异 I-03） | 与 phase9 L1-L10 口径 a（10 件）对平；failure-surface §九 口径 b（7 件）不混算（`census-gotchas.md:42`） |
| 平台侧订阅面 | 登记册只读取证（`docs/governance/external-parts-registry.md:32-33,58,61`）；无 API 读端点，按大哥 00:56 验证为准 | E15 GitHub App rdhi-gateway-2 订阅 23 项；E16 org hook 待核（admin:org_hook） | 与 phase9 册面口径对平，零平台写、零索权 |
| CLI hooks（分列不混算） | `~/.factory/hooks.json` 只读解析 | 9 事件键、14 条 | 本地会话生命周期钩子，无外发派发能力，不计入 47 入口 |
| crontab / LaunchDaemons 旁路 | `crontab -l` / `ls /Library/LaunchDaemons/` | 本特性仅冻结 47 入口分母，旁路面归 census-initiator-fresh 卷宗；本卷不据此增减入口 | 无口径冲突 |

**47 入口语义类分布（BS-3 更正）**：快照 `dispatch-snapshot-p10.json.entries[].model_selection_semantics` 实测计数＝ROUTE-ONLY **33**／DESCRIPTIVE **13**／FALLBACK-LITERAL **1**（仅 MR-02；TD-07 在快照为 ROUTE-ONLY，非 FALLBACK-LITERAL）。原「29/15/2」是手算错误。另 §3.2 表 TD-02 原写 DESCRIPTIVE，与快照字段 ROUTE-ONLY 不符，已按快照更正为 ROUTE-ONLY（铸 droid-task payload 属 route 语义）。四类 `semantics_classes` 零改写。

### 3.2 逐入口五要素摘要（47 行）

> 完整六字段（含 `model_selection_semantics`、`note`）以 `dispatch-snapshot-p10.json.entries` 为准。下表五要素＝ID／触发源／宿主 file:line（HEAD 实测）／现行语义／可达性。可达性判据：在跑＝现行可执行；休眠＝在位但 10-07 后零执行；已退役/已删除＝历史记载；不可达＝代码在但 `if` 挡死；登记面＝文档/契约登记非执行体；系统区＝按反代收录；仓外＝宿主在 Mac/云侧。

| ID | 触发源 | 宿主 file:line（HEAD） | 现行语义 | 可达性 |
|---|---|---|---|---|
| TD-01 | inflight_cap CLI release 主腿/N=0 回退腿 | `src/infra_core/engine/inflight_cap.py:979-990` | ROUTE-ONLY：HMAC cast_stamp→POST dispatches | 在跑 |
| TD-02 | slot-release 空位放行 | `src/infra_core/engine/inflight_cap.py:887-896` | ROUTE-ONLY：铸 droid-task payload（BS-3 更正，按快照字段） | 在跑 |
| TD-03 | issue_comment[created] | `.github/workflows/droid-frontdoor.yml:468-482` | ROUTE-ONLY：前门入口转 repository_dispatch | 在跑 |
| TD-04 | 前门 Gate 3 | `scripts/frontdoor_parse.py:219-263` | DESCRIPTIVE：纯函数解析 | 在跑 |
| TD-05 | repository_dispatch[droid-task]＋PR closed＋manual | `.github/workflows/droid-task.yml:649-653` | ROUTE-ONLY：`-m "$BYOM_MODEL"` 透传 | 在跑 |
| TD-06 | 所有 droid-task 入站 | `.github/workflows/droid-task.yml:147-170` | ROUTE-ONLY：cast-stamp HMAC verify | 在跑 |
| TD-07 | 名义 linear-gateway 执行前 | `.github/workflows/droid-task.yml:333-337` | ROUTE-ONLY：if 钉 linear-gateway，不可达 | 在仓不可达（放行腿在跑） |
| TD-08 | Linear webhook（hooks.json linear-to-droid） | `webhook-scripts/trigger-droid.sh:933-955` | ROUTE-ONLY：Mac 前门＋账本去重 | 在跑（linear 段休眠） |
| TD-09 | trigger-droid 4 调用点 | `webhook-scripts/trigger-droid.sh:392-413`（route_repo 定义；**exec 行本身锚（BS-14 r3 补）＝`:1247`（resume 分支 `with_timeout 3600 "${DROID_BIN:-…}" exec`）、`:1261`（新建分支同形）与 `:1314`（NEW-13 r4 补：崩溃重试分支第三 exec 行，同形）**） | ROUTE-ONLY：route_repo 三级 | 在跑 |
| TD-10 | route_repo 读取 | `~/.factory/config/repositories.yml`（SHA e3c4aec3…） | DESCRIPTIVE：仓外路由配置 | 在跑（仓外） |
| TD-11 | trigger-droid/reconcile-evolution | `webhook-scripts/lib/dispatch-ledger.sh:148,168,200` | ROUTE-ONLY：幂等账本 | 在跑 |
| TD-12 | evolution-scan 定时/外部 dispatch | `src/infra_core/engine/evolution_scanner.py:53-58` | ROUTE-ONLY：evo→cap 裸 import 缝 | 在跑 |
| TD-13 | 仓自扫 schedule／消费仓 thin caller | `.github/workflows/evolution-scan.yml:16-23` | DESCRIPTIVE：派发链声明 | 在跑（R1 待核） |
| TD-14 | POST /hooks/*（webhook-go :5555） | `~/.factory/webhook/hooks.json:3`（id=linear-to-droid） | DESCRIPTIVE：休眠路由条目 | 休眠（B2-5 待删） |
| TD-15 | trigger-droid 处理演化卡 | `webhook-scripts/lib/evolution-channel.sh:117-156` | ROUTE-ONLY：REJECTED 零 exec | 在跑 |
| TD-16 | 定时/人工对账 | `webhook-scripts/reconcile-evolution.sh:1696-1698` | ROUTE-ONLY：补发不取 claim | 在跑 |
| TD-17 | PR 创建注册＋CI 完成 webhook | `webhook-scripts/trigger-ci-droid.sh:56,247-261,784`（`:56` 变量赋值＋`:247-261` 注释块＋**`:784` curl POST Sessions API——动作原语行本身锚（BS-16c r6 补：按大哥裁定「动作原语行」口径，TD-17 的发射实体是 `:784` 的 `curl -X POST`；活副本同腿 `:805`，载体差双记）**） | ROUTE-ONLY：pending-ci 注入 | 在跑（旁支） |
| TD-18 | 契约测试消费 | `docs/specs/module-capabilities.toml:911`（+1 漂移） | DESCRIPTIVE：events_produced 登记 | 在跑（登记面） |
| TD-19 | 墙守卫/契约测试消费 | `docs/specs/modules.toml:206-217` | DESCRIPTIVE：M-CAP paths 登记 | 在跑（登记面） |
| TD-20 | 历史寄生区 | `docs/governance/gate-ledger.md:85` | DESCRIPTIVE：两区删除史 | 已删除 |
| MR-01 | droid-task Setup BYOM 步 | `.github/actions/setup-byom-go-github/action.yml:12-15,82,131` | ROUTE-ONLY：`custom:` 别名算路由名 | 在跑 |
| MR-02 | run_lead/validator source | `src/infra_core/engine/droid_review/lib/lead_session.sh:23-27` | FALLBACK-LITERAL：`:27` 残面只登记 | 在跑（残面） |
| MR-03 | launchd gateway-patrol 30min | `webhook-scripts/gateway-patrol.sh:22-23`（PATROL_MODEL/FALLBACK_MODEL 定义；**exec 行本身锚（BS-14 r3 补）＝`:239`（主模型 `"$DROID_BIN" exec`）与 `:247`（回退模型同形）**；Mac 活副本与仓副本逐字节一致，`cmp` exit 0） | ROUTE-ONLY：裁定 #7 归路由名 | 在跑 |
| MR-04 | droid-task 三触发 | `.github/workflows/droid-task.yml:651-653` | ROUTE-ONLY：`-m "$BYOM_MODEL"` | 在跑 |
| MR-05 | droid-review lead/validator 链 | `src/infra_core/engine/droid_review/run_lead.sh:80,306`（`:80` echo 元数据、`:306` exec 后 `-m "$BYOM_MODEL"` 实参；**exec 行本身锚（BS-14 r3 补）＝`:304`（`droid exec` 起行，单处定义两处调用）**） | ROUTE-ONLY：`-m "$BYOM_MODEL"` | 在跑 |
| MR-06 | droid-task 执行后 | `scripts/assert_factory_credits_zero.py:95-113` | ROUTE-ONLY：BYOM-only 断言 | 在跑 |
| MR-07 | gate-ledger/census 消费 | `docs/governance/external-parts-registry.md:21` | DESCRIPTIVE：E4 登记（账号1 待核） | 在跑（登记面） |
| MR-08 | MR-01 baseUrl→CF→/compat | `.github/actions/setup-byom-go-github/action.yml:82` | ROUTE-ONLY：固定外部中继 | 在跑（仓外） |
| MR-09 | CF 侧运维 | `docs/specs/module-capabilities.toml:1344-1349` | DESCRIPTIVE：gh-proxy 系统区 | 在跑（系统区） |
| MR-01-C1 | droid-task.yml 调用点 1/3 | `.github/workflows/droid-task.yml:278` | ROUTE-ONLY：带 byom-model | 在跑 |
| MR-01-C2 | droid-review-lead.yml pass-1 lead | `.github/workflows/droid-review-lead.yml:353` | ROUTE-ONLY：默认 byom-model | 在跑 |
| MR-01-C3 | droid-review-lead.yml pass-2 validator | `.github/workflows/droid-review-lead.yml:746` | ROUTE-ONLY：默认 byom-model | 在跑 |
| ET-01 | hooks.json linear-to-droid | `webhook-scripts/trigger-droid.sh:249-250` | ROUTE-ONLY：Mac 前门 | 在跑（linear 段休眠） |
| ET-02 | hooks.json ci-complete | `webhook-scripts/trigger-ci-droid.sh:56,247-261,784`（同 TD-17 载体；**`:784` curl POST Sessions API＝动作原语行本身锚（BS-16c r6 补）；活副本 `:805` 双记**） | ROUTE-ONLY：CI 注入（上游链退役） | 在跑 |
| ET-03 | launchd poll-releases 轮询 | `webhook-scripts/trigger-release.sh:378-388`（`--tag release-gateway` 段；**exec 行本身锚（BS-14 r3 补）＝`:378`（`DROID_OUTPUT=$(with_timeout 3600 droid exec` 起行，rg 逐字重放命中；ECHO dry-run 分支 `:374`）**；Mac 活副本同段发射行在 `:376`（活副本比仓少 2 行，逐字同形）——载体差如实双记） | ROUTE-ONLY：`--tag release-gateway` | 在跑 |
| ET-04 | hooks.json posthog-error | `webhook-scripts/trigger-error-droid.sh:319,:323,:326`（**HEAD 实测宿主锚（BS-12b r4 宿主列补齐）**：`:319` ECHO dry-run echo 行（`--tag error-gateway` 字面）、`:323` exec 实体行（`with_timeout 1800 "${DROID_BIN:-…}" exec`）、`:326` `--tag error-gateway` 实参行——宿主列三锚全列，与 §2.1 ET-04 行口径一致；原写 `:25` 是 `GITHUB_REPO=...` 赋值行（死锚，见 I-07）） | ROUTE-ONLY：`--tag error-gateway` | 在跑 |
| ET-05 | StartInterval=300 | `webhook-scripts/poll-releases.sh:3-12` | DESCRIPTIVE：拉式轮询 | 在跑 |
| ET-06 | launchd 周期（10 件 L1-L10） | `~/Library/LaunchAgents/com.factory.poll-releases.plist:5,12`（例） | DESCRIPTIVE：定时器面 | 在跑（10 件在册） |
| ET-07 | POST /hooks/*（6 条） | `~/.factory/webhook/hooks.json:3,116,216,296,339,429` | ROUTE-ONLY：宿主路由表 | 部分休眠（1/6 休眠） |
| ET-08 | board-sync R2②/selfheal 帧 | `scripts/board_sync_parse.py:577-592` | ROUTE-ONLY：should_auto_merge | 在跑 |
| ET-09 | board-sync tick/queue-guard 帧 | `scripts/board_sync_parse.py:1490-1520` | ROUTE-ONLY：五判词 | 在跑 |
| ET-10 | gh pr view --json files | `scripts/board_sync_parse.py:497-507` | ROUTE-ONLY：is_whitelisted | 在跑 |
| ET-11 | 历史 CI notify job | `docs/architecture.md:232-254` | DESCRIPTIVE：退役链 | 已退役 |
| ET-12 | caller 调用壳＋平台事件 | `actions/auto-merge/action.yml:260` | ROUTE-ONLY：squash 合并执行体 | 在跑 |
| ET-13 | workflow_run/PR QG 判词帧 | `.github/workflows/quality-gate.yml:228,275-293` | ROUTE-ONLY：cancel/neutral | 在跑 |
| ET-14 | PR do-not-merge label | `docs/guides/escape-hatch-do-not-merge.md:1-19` | ROUTE-ONLY：急停 | 在跑 |
| ET-15 | 26 workflow 任一 run completed | `docs/specs/module-capabilities.toml:528-534`（+1 漂移，wildcard.scope 在 `:530`） | DESCRIPTIVE：通配登记 | 在跑（登记面） |

### 3.3 新旧 47 入口差异逐条登记

| 差 ID | 类别 | 差异内容 | 证据 | 处置 |
|---|---|---|---|---|
| I-01 | 零差异（45/47） | 45 条 ID 的 `dispatch_entry`/`route_name`/`model_selection_semantics`/语义在 HEAD 逐字复现旧快照；ID 集合 47 无断档、无新增、无缺失 | `dispatch-snapshot-p10.json.entries` 与旧 `dispatch-snapshot.json.entries` 对照（逐条 6 字段相等） | 冻结 |
| I-02 | 行号漂移（2/47） | TD-18 `docs/specs/module-capabilities.toml:908-910` → `:909-911`（实测 `events_produced` 在 `:911`）；MR-07 同文件外另受影响于 `external-parts-registry.md` 行移（E4 仍在 `:21`，本条实际由 #967 内容改写而非行移） | `ab08e16` diff 头行插 +1；HEAD 实测 `rg -n events_produced` → `:911` | 重锚，内容零改写；三笔差已覆盖于 §2.2 |
| I-03 | 外围新发现（不入 47） | `launchctl list` 实测除 L1-L10 外另有 4 条 com.busiji* 在跑（`infra-drift-gate` 3600s／`memory-dr-backup` 02:30／`op-secrets-launchenv` RunAtLoad／`zcode-snapshot-guard` 300s），旧 47 入口清单未列 | `launchctl list` 实测帧＋plistlib 过滤 Label/ProgramArguments/调度键只读 | **新发现件，登记呈裁**：这四件属 Mac 侧旁路定时器，是否构成「图外能发起动作」需在 `census-initiator-fresh` 卷宗逐件判定；本卷只登记存在性，不自行改判、不纳入 47 分母 |
| I-04 | 外围新发现（不入 47） | `2332ab8`(#965) 新增 `tests/test_seal_registry_drift_contract.py`（122 行封印↔登记双端探针） | `git show --stat 2332ab8`；文件在 HEAD 实测在位 | 新发现件（测试探针，非派发入口），登记呈裁，不计入 47 |
| I-05 | 状态语义保持 | 旧 47 中的休眠（TD-14）、已退役（ET-11）、已删除（TD-20）、不可达（TD-07）四类在 HEAD 实测仍成立，无一类漂移为在跑；在跑件无一件变休眠 | §2.1 44 行对平表＋3.2 47 行清单 | 冻结，无差异 |
| I-06 | 旧 SHA 历史参照 | 旧 `dispatch-snapshot.json` 文件 SHA `1c0c8789…` 不复作为判据；新快照整体 SHA `dccb119a…` 属 7d074aa 时点 | `before-run/05-snapshot-sha256.txt`；新快照 `self_sha256` | 按点火令口径，旧 SHA 仅历史参照 |
| I-07 | 快照死锚更正（BS-1/BS-2） | `dispatch-snapshot-p10.json.entries[].dispatch_entry` 是第九阶段逐字复制，至少 4 条在 HEAD 指错位置，**不得作为重放锚**：ET-03 写 `trigger-release.sh:1696`（文件仅 432 行，真锚 `:378-388`）、ET-04 写 `trigger-error-droid.sh:25`（该行是 `GITHUB_REPO=...`，真锚 `:319`/`:326`）、ET-08 写 `board_sync_parse.py:1490-1520`（是 `queue_guard_merge_verdict` 函数体，`should_auto_merge` 在 `:577-592`）、ET-09 写 `:1507-1512`（仅 verdict 返回行，函数跨 `:1490-1520`）；另 MR-05 `:80` 只是 `echo`，exec 在 `:306` | `git show HEAD:<path>` 行回读实测；本卷 §3.2 HEAD 锚（ET-03/ET-08/ET-09 已校正，ET-04 见本行）＋`library/census-gotchas.md` m1-census 复核补录第 1 条 | 冻结快照字节不动（SHA `dccb119a…` 保持），差异如实登记；`plan-behavior-freeze` 重放矩阵须用 §3.2 HEAD 锚或 phase-9 `baseline-inventory.md` 七字段行，**不得用快照 `dispatch_entry`** |
| I-08 | 枚举口径限制（BS-2） | 47 条入口是旧快照逐字段复制后的 HEAD 逐锚回读，不是从 HEAD 独立 `rg` 枚举的全部派发面；本卷 §3.2 与快照 47 条相等仅证明「旧锚仍解析」，不证明「HEAD 恰有这 47 条」。新发现件（I-03 4 条 com.busiji*、I-04 #965 探针、及 census-initiator-fresh 面三 com.memory.* 两件待核）由普查卷宗承接分母，本卷不据以增减 47 | §3.2 表与快照 `entries` 对照；普查卷宗面三/面六 | 完整性自评按此口径收窄：44 ID/47 入口冻结无漏，**派发面全量以 census-initiator-fresh 为准**；BS-10 已按 VAL-BASE-003 补独立枚举增补（§3.4/I-09），本行口径升级为「47 为冻结子集，全量＝47＋§3.4 新增廿四条（BS-10 九条＋BS-15 四条〔r3 三条＋r4 NEW-13〕＋BS-16 十一条工作流 run 重跑/取消调用点 NEW-14..24，大哥 2026-12-06 裁定 rerun/cancel 计入）＝71」 |
| I-09 | HEAD 独立枚举新增派发调用点（BS-10 九条＋BS-15 四条〔r3 三条＋r4 NEW-13〕，VAL-BASE-003） | `rg -n --hidden` 从 HEAD 7d074aa 重扫派发调用面：BS-10 九条（run_validator.sh×1、board-sync.yml×6、selfheal-bootstrap.yml×1、merge_board.sh×1；其中 5 条 self-dispatch POST、2 条 squash merge、1 条 workflow run、1 条 validator exec）＋**BS-15 四条（wiki-refresh.sh:174 的 `${DROID_BIN} exec` 变量宿主形、`evolution_heartbeat.py:559/:597` 的 `["gh","workflow","run",…]` Python argv 形、`trigger-droid.sh:1314` 的崩溃重试发射行——r4 铅引点名，全 phase-10 卷宗此前零提及）**。BS-10 九条的裸 `rg` 漏扫因 `.github/`；BS-15 四条的漏扫另有二因：模式集不含 `DROID_BIN` 变量宿主形与 argv 列表形，且扫描根不含 `webhook-scripts/`；r3 落盘形 `DROID_BIN.{0,8}exec` 召回不足（真实发射形 `DROID_BIN..exec` 间距 53 字符，`{0,8}` 上限 8 全漏），r4 改 `DROID_BIN.{0,70}exec` 并先对已知 exec 行集测召回（7/7）再记数——命中台账从实际命中行集重导（见 §3.4 台账段，r4 形逐根 49/39/1/0 合计 89） | §3.4 五行要素表逐条 file:line（HEAD 实测 `sed -n` 回读）；BS-10 枚举帧 `rg -n --hidden 'droid exec|/dispatches|gh pr merge.*--squash|gh workflow run' src/ .github/ scripts/`；BS-15 r4 枚举帧 `rg -n --hidden 'droid exec|/dispatches|gh pr merge|gh workflow run|DROID_BIN.{0,70}exec|"gh", "workflow", "run"' webhook-scripts/ src/ cf/ actions/`（89 条） | **新入口，登记呈裁**：入 §3.4 全量清单（BS-10 九条＋BS-15 四条，与 BS-16 十一条合计廿四条），不改 47 快照字节（SHA `dccb119a…` 保持），`plan-behavior-freeze` 重放矩阵须把 §3.4 廿四条与 §3.2 四十七条合并为 HEAD 派发面全量分母（47＋24＝71） |

| I-10 | workflow run 重跑/取消调用点未入清单（BS-16，VAL-BASE-003 r4/第五轮） | 大哥 2026-12-06 裁定「凡能把事件变成动作即计入」——workflow run 的 rerun/cancel 调用属对已有 run 的发起动作，计入分母。r4 实证：droid-exec 形四根扫描（89 命中）覆盖不到 `.github/scripts` 宿主的 rerun/cancel 动作形，`git grep` 另一方法全树扫描发现 **11 处调用点**（board-sync.yml `:1095`、droid-review.yml `:232`、scripts/quality_gate_unlock_rerun.sh `:250`、droid-review-watchdog.yml `:268/:536/:569/:651/:851`、droid-review-watchdog-handlers.yml `:133/:198`、quality-gate.yml `:346`），全 phase-10 卷宗此前零提及（七卷宗 `rerun` 字面零命中）；ET-13 只覆盖 quality-gate.yml `:228/:275-293` 判词帧，不含 `:346` cancel 调用行 | §3.4 BS-16b 独立枚举帧（17 命中＝11 调用＋6 注释/echo，逐条 file:line `sed -n` 回读）；全树 URL 字面扫描帧（15＝8 调用＋6 tests 断言＋1 runbook 文档示例，r6 分解更正） | **新入口，登记呈裁**：入 §3.4 NEW-14..24（五要素齐，每条带触发源 job `if` 门/可达性；分类节注记「重跑/取消＝对已有 run 的发起动作（大哥 2026-12-06 裁定：rerun/cancel 计入）；约 43 处仓内写动作不计入（大哥同日另一连裁，非分母、已裁——清单见 r5 synthesis `validation/m1-census/user-testing/flows/dependency-blocked-r5.json` `assertions[0].unregisteredLiveCallSites` 段——r7 注记：原引写法把 VAL-BASE-003 当对象键取值，解析不了（该文件 `assertions` 是**数组**，44 条含 1 注释行，`assertions[0]` 即 VAL-BASE-003 元素，43 条 `isLive=true`；r6 synthesis 点名、r7 收尾锚定批更正全卷引注），本卷不逐条登记）」）；不改 47 快照字节；`plan-behavior-freeze` 重放矩阵分母升级为 **47＋24＝71**（终态口径，全卷统一） |

### 3.4 HEAD 独立枚举新增派发调用点（BS-10 九条＋BS-15 四条〔r3 增补三条＋r4 增补 NEW-13〕＋BS-16 十一条〔r4/五轮增补 NEW-14..24〕；VAL-BASE-003 修复）

**独立枚举方法（实测帧）**：`cd <repo> && rg -n --hidden 'droid exec|/dispatches|gh pr merge|gh workflow run' src/infra_core/engine/droid_review/ .github/workflows/ scripts/`（裸 `rg` 跳过 `.github/`，必须 `--hidden`；r1 用裸 `rg` 得 0 条 `.github` 命中，是假阴性）。逐条 `sed -n '<n>p'` 回读确认字面在位。**枚举模式集与扫描根的 r3 扩容（BS-15，user-testing r2）**：r1/r2 的模式集只匹配裸 `droid exec` 字面与 `gh workflow run` 字面，漏两类同义发射形——①`${DROID_BIN} exec`／`"$DROID_BIN" exec`（变量宿主形，r2 铅引实证 `webhook-scripts/` 下 42 条原始命中中 20 条属此形，且 r1/r2 扫描根根本不含 `webhook-scripts/`）；②Python argv 列表形 `["gh", "workflow", "run", …]`（subprocess.run 原语，字面不带 `gh workflow run` 连写）。r3 增补扫描命令原写 `rg -n --hidden 'DROID_BIN.{0,8}exec|"gh", "workflow", "run"' webhook-scripts/ src/ cf/ actions/`。**r4 更正（BS-15b，user-testing r3 铅引：模式召回不足）**：`DROID_BIN.{0,8}exec` 匹配不了仓内主导发射形——真实形 `DROID_BIN:-$(command -v droid || echo /usr/local/bin/droid)}" exec` 在 `DROID_BIN` 与 `exec` 之间实测 **53** 字符（`python3` 对 `webhook-scripts/trigger-droid.sh:1247/:1261/:1314` 与 `wiki-refresh.sh:174` 逐行取 `find('DROID_BIN')..find('exec')` 间距＝53；r3 铅引记「56 字符长」与本仓实态差 3，按本仓字节实测 53 记，铅引数不入卷）；`{0,8}` 上限远小于 53，故该形全部漏扫——r3 修复卷宗 stated 42 vs 逐字重放 44 的差额正是此因。可召回全部已知发射行的模式是 `DROID_BIN.{0,70}exec`（召回自证：对已知 exec 行集 `trigger-release.sh:378`／`trigger-error-droid.sh:323`／`gateway-patrol.sh:239/:247`／`trigger-droid.sh:1247/:1261/:1314`／`wiki-refresh.sh:174` 七行逐一回放命中 7/7，**枚举模式先测召回再记数**，r4 纪律）。r4 增补扫描命令：`rg -n --hidden 'droid exec|/dispatches|gh pr merge|gh workflow run|DROID_BIN.{0,70}exec|"gh", "workflow", "run"' webhook-scripts/ src/ cf/ actions/`（r3 形 `DROID_BIN.{0,8}exec` 版全根合计 75 条、r4 形 `{0,70}` 版全根合计 **89** 条；逐根分布：`webhook-scripts/` 49／`src/` 39／`actions/` 1／`cf/` 0；逐条人工归类见 NEW-10..13 与既有 §3.2 行）。四条新发现调用点按五要素登记如下（ID 采用 `NEW-xx` 仅作登记锚，非 44 ID 表正式 ID，呈裁后再定归属）：

| ID | 触发源 | 宿主 file:line（HEAD） | 现行语义 | 可达性 |
|---|---|---|---|---|
| NEW-10 | hooks.json H2 wiki-refresh（POST /hooks/wiki-refresh，push 事件） | `webhook-scripts/wiki-refresh.sh:174`（后台子 shell 内 `"${DROID_BIN:-$(command -v droid || echo /usr/local/bin/droid)}" exec --auto high "/wiki"`；`:172` log 引导行、`:175-176` `--auto high` 与 `"/wiki"` 实参；Mac 活副本与仓副本 `cmp` exit 0 逐字节一致，186 行） | ROUTE-ONLY：本机 droid CLI `/wiki` 任务发射（`DROID_BIN` 变量宿主形） | 在跑（r1 已移交、r2 铅引点名；10-07 后 119 次执行均在路由/分支门禁处退出，无一到达 `:174`——执行事实与发射能力分列，见 `census-dependency-verify.md` §三 H2） |
| NEW-11 | evolution-scan 工作流自愈补偿（heartbeat 检测 scanner 停摆后重触发） | `src/infra_core/engine/evolution_heartbeat.py:559`（`subprocess.run(["gh", "workflow", "run", *gh_repo_args(), SCANNER_WORKFLOW], …)`，argv 列表形；`SCANNER_WORKFLOW` 定义 `:45`；节流守卫 `_dispatch_throttled(SCANNER_WORKFLOW)` 调用行 `:546`——**r4/五轮锚更正：原写 `:553`，`sed -n '545,554p'` 回读实测 `:546` 是守卫调用行、`:553` 是守卫内 INFRA-1314 注释行**） | ROUTE-ONLY：`gh workflow run evolution-scan.yml` 原语（Python argv 形，非连写字面，故 r1/r2 模式集漏扫） | 在跑（heartbeat 每 2h 定时消费面；发射原语在位） |
| NEW-12 | heartbeat 工作流自愈（Reverse self-heal 重触发 heartbeat） | `src/infra_core/engine/evolution_heartbeat.py:597`（`subprocess.run(["gh", "workflow", "run", *gh_repo_args(), HEARTBEAT_WORKFLOW], …)`，argv 列表形；`HEARTBEAT_WORKFLOW = "evolution-heartbeat.yml"` 定义 `:54`） | ROUTE-ONLY：`gh workflow run evolution-heartbeat.yml` 原语 | 在跑（同上消费面；与 `:559` 同函数族不同工作流目标） |
| NEW-13 | trigger-droid 崩溃重试腿（首发射退出非零且无 session_id 时重签内存并重发射一次） | `webhook-scripts/trigger-droid.sh:1314`（`p_droid_output=$(with_timeout 3600 "${DROID_BIN:-…}" exec \` 起行；守卫注释 `:1301-1305`「Retry on crash」＋log `:1306`「First exec crashed — retrying」＋`p_droid_exit=0` `:1313`；`--tag` 元数据仍 linear-gateway 形 `:1317`；Mac 活副本同腿发射行 `:1169`（活 1448 行 vs 仓 1566 行，载体差双记，活副本 log 行 `:1161`）） | ROUTE-ONLY：`droid exec` 重试发射（`DROID_BIN` 变量宿主形，`DROID_BIN..exec` 间距 53 字符——r3 形 `{0,8}` 模式漏扫此行与 `:1247/:1261` 同因） | 在跑（主流程 crash-retry 消费面；此前全 phase-10 卷宗零提及——r4 铅引实证 `grep -rn '1314' evidence/baton-recovery-phase10-2026-12/` 修复前零命中） |

**BS-16 工作流 run 重跑/取消调用点（十一处，user-testing r4/VAL-BASE-003；BS-16b 独立方法帧在案）**——分类节注记（分母裁定，五轮落定）：**重跑（rerun）与取消（cancel）＝对已有 workflow run 的发起动作，计入分母（大哥 2026-12-06 两连裁之一：rerun/cancel 计入；另一连裁：约 43 处仓内 GitHub issue/PR/label/check-run 写、git push、Linear/PostHog/Sessions-API POST 等仓内写动作**不计入**本分母——该 43 处清单位于 r5 synthesis `validation/m1-census/user-testing/flows/dependency-blocked-r5.json` 的 `assertions[0].unregisteredLiveCallSites` 段（**r7 注记：原引写法把 VAL-BASE-003 当对象键取值，解析不了——`assertions` 是数组（44 条含 1 注释行），`assertions[0]` 即 VAL-BASE-003 元素；r6 synthesis 点名、r7 收尾锚定批全卷引注更正**），属**非分母、已裁**面，本卷不逐条登记，施工期处置面另行呈裁**）**，与派发（发起新 run）同族计入分母；本组此前全 phase-10 卷宗零提及（七卷宗 `rerun` 字面零命中——r4 铅引 `grep -rn 'rerun' evidence/baton-recovery-phase10-2026-12/*.md` 修复前零命中实证），十一处逐条五要素登记如下（ID `NEW-14..24` 仅作登记锚，非 44 ID 表正式 ID，呈裁后再定归属；宿主锚为 HEAD `sed -n`/`rg -n` 回读实测）：

| ID | 触发源 | 宿主 file:line（HEAD） | 现行语义（重跑/取消已有 run） | 可达性 |
|---|---|---|---|---|
| NEW-14 | workflow_run[上游 ∈ CI/QA/Droid Task Executor，failure/cancelled]（`rerun-infra` job，`if` 门 `:946-956`：`vars.BOARD_SYNC_ENABLED`＋`workflow_run.conclusion`∈{failure,cancelled}＋上游四名白名单；RERUN_MAX=2 单源 `board_sync_parse.py` P7-M3） | `.github/workflows/board-sync.yml:1095`（`gh run rerun "$WR_RUN_ID" --repo "$REPO_FULL" --failed`） | 重跑：对上游 failure/cancelled run 的 `--failed` 局部重跑（infra 签名命中且 `should_rerun` verdict=true 才到达） | 在跑（workflow 宿主；`actions: write` job 级声明 `:962`） |
| NEW-15 | workflow_run[Quality Gate success]（`kick-after-qg` job，`if` 门 `:103-110`：`vars.DROID_REVIEW_ENABLED`＋wr conclusion=success＋event∈{pull_request,workflow_run}＋同仓＋上游名=Quality Gate） | `.github/workflows/droid-review.yml:232`（`gh run rerun "$RUN_ID" --repo "$GITHUB_REPOSITORY"`） | 重跑：QG 绿后对 PR 的 pull_request_target run 全量重跑（kick 链；RUN_ID 经 `:192-231` jq 选靶，head 漂移退化按 PR 号取最新 completed；in-flight live run `:225` 主动让路不重跑） | 在跑（workflow 宿主；`actions: write` job 级 `:115`——r5 更正：原写 `:116` 是 `contents: read` 行，`permissions:` 块在 `:114`、`actions: write` 实在 `:115`） |
| NEW-16 | quality-gate unlock-rerun job（workflow_run[CI/QA completed] 触发；job `if` `:87-90`＝wr event=pull_request＋同仓；`needs:[quality-gate]` 判定腿成功编码） | `scripts/quality_gate_unlock_rerun.sh:250`（`RERUN_ERR="$(gh run rerun "$CANDIDATE" --repo "$REPOSITORY" 2>&1)"`） | 重跑：NOT_READY（等待耗尽）QG run 的解锁重跑（attempt 上限 3＝`MAX_QG_RERUN_ATTEMPTS`；只重跑 status=completed、真 FAILURE 永不自动 rerun、tip 漂移/在飞幂等 skip，判别器单源 `:110-250`） | 在跑（workflow→checkout→bash 宿主；由 `.github/workflows/quality-gate.yml:111` 调用） |
| NEW-17 | PR closed（`cancel-on-pr-closed` job，`if` 门 `:155-157`：`vars.WATCHDOG_KILL_SWITCH`＋pull_request_target；G6 observe 模式 `:264-267` 只记日志零 POST——r5 更正：原写 `:265-267` 漏 observe `if` 行 `:264`） | `.github/workflows/droid-review-watchdog.yml:268`（`gh api -X POST "repos/$REPO/actions/runs/$RUN_ID/cancel"`） | 取消：该 head_sha 上仍 queued/in_progress 的 PR 系白名单 run 逐个取消（止损 runner 空占；自排除本 run `:258-261`） | 在跑（workflow 宿主；schedule `11,41 * * * *`＋wr[CI,Droid Auto Review completed]＋PR closed 四触发面 `:117-130`） |
| NEW-18 | workflow_run[Droid Auto Review failure/cancelled]（`self-heal-rerun` job，`if` 门 `:287-292`：kill-switch＋上游名=Droid Auto Review＋conclusion∈{failure,cancelled}；cancelled-tip 全量重跑腿 G5 attempt 限界 WATCHDOG_MAX_ATTEMPT 默认 3） | `.github/workflows/droid-review-watchdog.yml:536`（`gh api -X POST "repos/$REPO/actions/runs/$RUN_ID/rerun"`） | 重跑：对 cancelled tip 的全量 rerun（`rerun-failed-jobs` 对 cancelled 无效，`:434` 注明须全量；newer-run 探测 `:484-527` 防烧旧 SHA） | 在跑（workflow 宿主） |
| NEW-19 | 同上 `self-heal-rerun`（failure 腿：infra 瞬时日志特征命中） | `.github/workflows/droid-review-watchdog.yml:569`（`gh api -X POST "repos/$REPO/actions/runs/$RUN_ID/rerun-failed-jobs"`） | 重跑：对 failure run 的失败 job 局部重跑（PATTERNS=503/网络瞬时；observe 模式 `:564-566` 零 POST） | 在跑（workflow 宿主） |
| NEW-20 | workflow_run[CI failure]（`cancel-on-ci-fail` job，`if` 门 `:589-593`：kill-switch＋上游名=CI＋conclusion=failure） | `.github/workflows/droid-review-watchdog.yml:651`（`gh api -X POST "repos/$REPO/actions/runs/$RUN_ID/cancel"`） | 取消：同 head_sha 上 in_progress/queued 的 Droid Auto Review run（CI 红止损烧钱 review，`:645-646` 探测面） | 在跑（workflow 宿主） |
| NEW-21 | schedule `11,41 * * * *`／workflow_dispatch（`quota-sweep` job，`if` 门 `:670-672`：kill-switch＋event∈{schedule,workflow_dispatch}；BYOK 429 配额耗尽自愈） | `.github/workflows/droid-review-watchdog.yml:851`（`gh api -X POST "repos/$REPO/actions/runs/$RUN_ID/rerun-failed-jobs"`） | 重跑：配额恢复窗口后对 quota-exhausted run 的失败 job 重跑（transcript 429 签名确认 `:843`；DRY_RUN observe `:845-849` 零 POST——r5 更正：原写 `:846-849` 漏 DRY_RUN `if` 行 `:847` 前的注记行，observe 判定块实跨 `:845-849`；恢复窗/attempt 限界 `:791-827`） | 在跑（workflow 宿主；D-1 恢复 schedule 触发器） |
| NEW-22 | workflow_call（`mode=self-heal-rerun`；被 watchdog thin caller（memory-core 等）调用；caller 侧 run_attempt 限界转发 `WATCHDOG_MAX_ATTEMPT`） | `.github/workflows/droid-review-watchdog-handlers.yml:133`（`gh api -X POST "repos/$REPO/actions/runs/$RUN_ID/rerun-failed-jobs"`） | 重跑：对上游 Droid Auto Review 失败 run 的失败 job 重跑（503 特征命中才 POST，`:127` 采集全败降级零 POST） | 在跑（reusable workflow 宿主；`actions: write` job 级 `:76`） |
| NEW-23 | workflow_call（`mode=cancel-on-ci-fail`；同上 thin caller） | `.github/workflows/droid-review-watchdog-handlers.yml:198`（`gh api -X POST "repos/$REPO/actions/runs/$RUN_ID/cancel"`） | 取消：同 head_sha 上 in_progress/queued 的 Droid Auto Review run（列举全败降级空列表零 POST，`:192-193`） | 在跑（reusable workflow 宿主） |
| NEW-24 | quality-gate PR 腿 judge 判 NOT_READY（PENDING_TIMEOUT；step `if: always() && env.CANCEL_ON_PENDING == 'true'` `:337`） | `.github/workflows/quality-gate.yml:346`（`gh api --method POST "repos/${REPOSITORY}/actions/runs/${RUN_ID}/cancel"`） | 取消：cancel 本 run 落 cancelled＝PR 腿 neutral 承载面（非红非绿；unlock-rerun/CI-QA wr 链补终判，`:330-335` 注） | 在跑（workflow 宿主；顶层 `actions: write` `:56`） |

**BS-16b 独立枚举方法（另一方法全树扫描，不依赖 droid-exec 形模式；命令形为 r5 as-printed 可重放版——反斜杠管道 `\|` 在 `git grep -E`/`rg` 模式内是字面竖线，逐字重放恒 0 行，五轮教训）**：`git grep -n -E -e 'gh run rerun' -e 'gh api -X POST .*/rerun' -e 'gh api -X POST .*/cancel' -e 'gh api --method POST .*/rerun' -e 'gh api --method POST .*/cancel' -- .github scripts` → 恰 17 行＝**11 行调用点**（上表 NEW-14..24 宿主行逐字对应）＋6 行注释/echo 字面（board-sync `:75/:962`、droid-review `:193`、unlock-rerun `:30/:247/:254`——逐条人工归类为注释或错误 echo，非调用）；更宽的 `/rerun`/`/cancel` URL 字面全树扫描（`git grep -n -E -e '/rerun-failed-jobs["]' -e '/rerun["]' -e '/cancel["]' -- ':!evidence' ':!.mission-research'`）恰 15 行＝**调用 8 行**（上表 8 宿主行逐字对应）＋**tests/ 断言 6 行**（test_droid_review_watchdog_contract `:420`、test_droid_review_watchdog_handlers_workflow `:187`、test_heal_probe_tls_hardening `:365`、test_merge_dependency_dag_contract `:707/:710`、test_quality_gate_contract `:235`，均为测试断言面非调用面）＋**runbook 文档示例 1 行**（`docs/guides/cancel-on-pr-closed.md:89` 围栏内示例命令，非执行体——r5 分解更正：15＝8＋6＋1，原「8＋6」漏计此行）；src/webhook-scripts/actions/cf 四根零命中。**分母口径（BS-16 升级，五轮终态）**：HEAD 派发/触发/路由面全量分母＝§3.2 四十七条＋§3.4 NEW 廿四条（BS-10 九条＋BS-15 四条＋BS-16 十一条）＝71；§3.4 台账段的 droid-exec 形四根扫描（89 命中）覆盖不到本组 `.github/scripts` 宿主的 rerun/cancel 形——枚举命令按动作形态分形（droid exec／workflow run／squash merge／rerun／cancel 各设模式），单一命令不作完备性依据（r4 教训：上轮仅按 droid-exec 形测召回即宣布分母完整，漏整族动作形）。

**BS-15 扫描命中归类台账（r4 从实际命中行集重导；stated vs actual 复算帧见 §七 R1..R15）**：r4 形 `rg -n --hidden 'droid exec|/dispatches|gh pr merge|gh workflow run|DROID_BIN.{0,70}exec|"gh", "workflow", "run"'` 实际命中集逐根为——`webhook-scripts/` **49** 条（r3 落盘形 `DROID_BIN.{0,8}exec` 版逐字重放 44 条；`{0,8}` 只能以 `DROID_BIN` 后 8 字符内接 `exec` 匹配，真实发射形间距 53 全部漏扫，故 r3 台账漏 `trigger-droid.sh:1247/:1261/:1314` 四形命中并错列其 `:1246/:1260` 注释行为命中），`src/` **39**、`actions/` **1**（`actions/auto-merge/action.yml:260`＝ET-12 已锚）、`cf/` **0**，合计 **89**（r3 形合计 75）。逐类归类（**发射实体行合计 12 行**＝`webhook-scripts/` 8 行＋`src/` 4 行，全部已锚）：**`webhook-scripts/` 8 行**＝`trigger-release.sh:378`（仓；活副本 `:376`——ET-03）、`trigger-error-droid.sh:323`（ET-04）、`gateway-patrol.sh:239/:247`（MR-03）、`trigger-droid.sh:1247/:1261/:1314`（TD-09 主流程 resume/新建分支两行＋NEW-13 崩溃重试行）、`wiki-refresh.sh:174`（NEW-10）；**`src/` 4 行**＝argv 形发射行 2 行（`evolution_heartbeat.py:559/:597`，NEW-11/12）＋仓内裸 droid exec 执行体行 2 行（`run_lead.sh:304`，MR-05 已锚；`run_validator.sh:316`，NEW-01 已锚）；**其余命中均为 STUB/ECHO dry-run/注释/日志/守卫字面行，零新增发射面**（`webhook-scripts/` 41 条：trigger-release.sh `:3,:10,:354,:355,:374,:388,:391` 7 条、trigger-error-droid.sh `:3,:9,:40,:175,:202,:217,:283,:310,:319,:348,:352,:359` 12 条、wiki-refresh.sh `:148,:172,:179` 3 条、gateway-patrol.sh `:3,:163` 2 条、trigger-droid.sh `:3,:239,:249,:900,:904,:930,:1111,:1183,:1205,:1235,:1243,:1246,:1257,:1260,:1299,:1302,:1481` 17 条，8＋41＝49）；`src/` 35 条（run_lead.sh 15 条 `:279,:299,:340,:356,:360,:363,:382,:395,:424,:430,:432,:436,:438,:443,:501`、run_validator.sh 12 条 `:295,:338,:351,:355,:358,:374,:385,:413,:419,:432,:502,:517`、recover_lead_findings.sh `:5,:16,:139` 3 条、capture_host_log.sh `:4` 1 条、repair_shard_findings.py `:21` 1 条、classify_shard_failure.sh `:31` 1 条、evolution_heartbeat.py `:569` 1 条（log f-string）、inflight_cap.py `:985` 1 条（`repos/{repo}/dispatches` URL 字面，属 TD-01 已锚 POST 的 f-string 组成行），4＋35＝39）。**发射实体行与登记表的关系（如实分列，不写「一一对应」）**：12 行发射行映射到 §3.2 已锚七行（ET-03/ET-04/MR-03×2/TD-09×2/MR-05）＋§3.4 NEW 五行（NEW-01/NEW-10/NEW-11/NEW-12/NEW-13）；NEW-02..09 八条的宿主（board-sync.yml×6、selfheal-bootstrap.yml、merge_board.sh）在本扫描四根之外（`.github/workflows/` 与 `scripts/`，其枚举帧见 BS-10 段），十三条登记的分母＝BS-10 九条＋BS-15 四条（§3.4 全表现含 BS-16 十一条合计廿四条，全量分母 47＋24＝71），与 12 行发射行是两个口径（前者含 self-dispatch POST/squash merge/workflow run 等触发面，后者只计本扫描的执行/发射原语行），不得互推。

**BS-10 九条（r1/r2 已登记，保留）**——旧九条按五要素登记如下，ID 采用 `NEW-xx` 仅作登记锚（非 44 ID 表正式 ID，呈裁后再定归属）：

| ID | 触发源 | 宿主 file:line（HEAD） | 现行语义 | 可达性 |
|---|---|---|---|---|
| NEW-01 | droid-review validator 序列启动 | `src/infra_core/engine/droid_review/run_validator.sh:316`（`validator_exec()` 内 `droid exec --auto medium -m "$BYOM_MODEL" --tag "lead-validated-…"`，`:312` 函数头、`:320` tag） | ROUTE-ONLY：`droid exec` 经 `setsid+execvp` 包壳启动，带 BYOM 路由名与 lead-validated tag | 在跑（MR 链 validator 消费面） |
| NEW-02 | board-sync R2② 直合后自派发 | `.github/workflows/board-sync.yml:842`（`repos/${REPO_FULL}/actions/workflows/board-sync.yml/dispatches`） | ROUTE-ONLY：POST repository_dispatch 重入 board-sync | 在跑（workflow 宿主；裸 rg 漏扫） |
| NEW-03 | board-sync squash 成功后自派发 | `.github/workflows/board-sync.yml:863`（同上 `/dispatches`；`:856` `gh_retry_wrap pr merge --squash`） | ROUTE-ONLY：POST repository_dispatch | 在跑（workflow 宿主） |
| NEW-04 | board-sync 分支保护回退自派发 | `.github/workflows/board-sync.yml:890`（同上 `/dispatches`） | ROUTE-ONLY：POST repository_dispatch | 在跑（workflow 宿主） |
| NEW-05 | board-sync squash 直合（queue-guard 前） | `.github/workflows/board-sync.yml:1510`（`GH_TOKEN="$MERGE_TOKEN" gh pr merge "$PR_NUMBER" --repo "$REPO_FULL" --squash`） | ROUTE-ONLY：squash merge 执行体（MERGE_TOKEN 直合） | 在跑（workflow 宿主） |
| NEW-06 | board-sync queue-guard tick 自派发 | `.github/workflows/board-sync.yml:1810`（`/dispatches`；`:1842` `gh_retry_wrap pr merge --squash`） | ROUTE-ONLY：POST repository_dispatch | 在跑（workflow 宿主） |
| NEW-07 | board-sync queue-guard 销账后自派发 | `.github/workflows/board-sync.yml:1853`（`/dispatches`） | ROUTE-ONLY：POST repository_dispatch | 在跑（workflow 宿主） |
| NEW-08 | selfheal-bootstrap 自愈成功后直合 | `.github/workflows/selfheal-bootstrap.yml:171`（`GH_TOKEN="$MERGE_TOKEN" gh pr merge "$PR_NUMBER" --repo "$REPO_FULL" --squash`） | ROUTE-ONLY：squash merge 执行体（MERGE_TOKEN 直合） | 在跑（workflow 宿主；裸 rg 漏扫） |
| NEW-09 | merge_board 每 tick 定向直合触发 | `scripts/merge_board.sh:344`（`gh workflow run "$WORKFLOW_TARGET" --repo "$REPO" -f pr_number="$target"`） | ROUTE-ONLY：workflow_dispatch 触发下游 auto-merge | 在跑（仓内脚本宿主） |

**与旧 47 分母的关系**：§3.1 workflow 宿主计数按本轮已更正为 10（TD-03/05/06/07/13、MR-01-C1/C2/C3/MR-04、ET-13），NEW-02..08 七条 workflow 宿主调用点是 §3.2 既有入口的**执行体下钻锚**（如 ET-08/ET-09 board-sync 判词的 POST/merge 落地行），并非新 ID；NEW-01/NEW-09 属 validator/merge_board 宿主，旧 47 未设对应 ID；**BS-15 四条（NEW-10..13）同口径只登记**——NEW-10 宿主 wiki-refresh.sh 为 hooks.json H2 目标脚本（宿主面已由 ET-07/面二承载，此为该件的发射实体行锚）、NEW-11/NEW-12 宿主 `evolution_heartbeat.py` 旧 47 未设对应 ID 且此前全部 phase-10 卷宗零提及（r2 铅引证实）、NEW-13 宿主 trigger-droid.sh 仓副本第三 exec 行（`:1247/:1261` 已由 TD-09 锚、`:1314` 崩溃重试腿此前全 phase-10 卷宗零提及）。**BS-16 十一条（NEW-14..24）同口径只登记**——NEW-17..21 五条的宿主 `droid-review-watchdog.yml` 与 NEW-24 宿主 `quality-gate.yml` 的 §3.2 覆盖面：quality-gate.yml 已有 ET-13 判词面行、droid-review-watchdog.yml 在 §3.2 无行（r5 修正：NEW-17..21 宿主未被 §3.2 任何入口承载，原句「已由 §3.2 部分入口或 NEW-02..05 承载」对该文件不成立——board-sync 载体仅覆盖 NEW-14 一条）；但 rerun/cancel 调用行本身是独立动作原语（重跑/取消已有 run，大哥 2026-12-06 裁定计入），NEW-14..16/NEW-22/NEW-23 五条的宿主（board-sync rerun-infra 腿、droid-review kick 腿、unlock-rerun 脚本、handlers 两 job）旧 47 与 NEW-01..13 均未登记。全部廿四条只登记、不并入快照字节（`dispatch-snapshot-p10.json` SHA `dccb119a…` 不动），呈 `plan-behavior-freeze` 重放矩阵消费；**HEAD 派发面全量分母＝§3.2 四十七条＋§3.4 NEW 廿四条（BS-10 九条＋BS-15 四条＋BS-16 十一条）＝71**（分类口径见 §3.4 BS-16 分类节注记：rerun/cancel 计入；约 43 处仓内写动作不计入、已裁，清单见 r5 synthesis unregisteredLiveCallSites 段（`assertions[0]` 数组取值形，r7 注记：`assertions` 是数组、原引写法把 VAL-BASE-003 当对象键取值解析不了，r7 收尾锚定批更正））。

---

## 四、差异与登记节汇总

- 44 ID 状态：44/44 一致（含 5 个 ID 的行号漂移已逐条重锚，见 D-01～D-05；r4 叙事更正：原「8 件行号漂移」按 §2.1 宿主列实为 5 个 ID 落 3 个漂移宿主文件）。
- 47 入口：45/47 逐字一致、2 条行号重锚；外围新发现 5 件（I-03 四件 Mac 旁路定时器＋I-04 一件测试探针）均**只登记不处置**，呈裁面交 `census-initiator-fresh`／计划书待裁清单。**BS-10 新增：HEAD 独立枚举 9 条派发调用点（I-09/§3.4）只登记不并入快照字节，呈 `plan-behavior-freeze` 重放矩阵消费。BS-15（r3）增 3 条（wiki-refresh.sh:174、evolution_heartbeat.py:559/:597）＋BS-15b（r4）再增 1 条（trigger-droid.sh:1314 崩溃重试腿，NEW-13）——BS-15 时点 §3.4 合计十三条；r6 终态：§3.4 含 BS-16 十一条合计**廿四条**，I-08/I-09/I-10 口径同步升级为「全量＝47＋§3.4 廿四条＝71」；枚举模式集 r4 更正为 `DROID_BIN.{0,70}exec`（r3 形 `{0,8}` 召回不足，真实发射形 `DROID_BIN..exec` 间距 53 全漏），命中台账从实际命中行集重导（逐根 49/39/1/0 合计 89）。BS-16（user-testing r4/第五轮/r6，VAL-BASE-003）：大哥 2026-12-06 裁定 rerun/cancel＝对已有 run 的发起动作计入分母，另一方法全树扫描（`git grep` rerun/cancel 动作形）发现 11 处调用点入 §3.4 NEW-14..24（I-10），分母口径再升级「全量＝47＋24＝71」；**约 43 处仓内写动作不计入（大哥同日另一连裁，r6 落定：非分母、已裁，清单引 r5 synthesis `unregisteredLiveCallSites` 段——`assertions[0]` 数组取值形，r7 注记：`assertions` 是数组、原引写法把 VAL-BASE-003 当对象键取值解析不了，r7 收尾锚定批更正）**；droid-exec 形扫描作单一命令完备性依据的口径作废，枚举按动作形态分形。**
- 已知线索与实测冲突：E7「零 diff」失实已由 #966 更正为「已漂移／仓为真源」（D-01），本卷按 `census-gotchas.md:20` 与实测 SHA（活副本 `435d1261…` 1448 行 vs 仓 `1bf9418d…` 1566 行）双重证成，不自作主张改判为「生产面已重同步」。
- 受阻面：CF 账号1（#2=② 以登记册为据标待核）、E15/E16（平台侧 admin:org_hook 属大哥侧操作，本卷零索权）、R1 Worker（按声明登记待核）——均不在本特性取证范围，交受阻面卷宗。

---

## 五、完整性自评

1. **本面还有没有漏的件？** 就 44 ID 对平与 47 入口冻结而言：无漏（BS-4 口径更正：§2.1/§3.2 对平表实为 **47 行＝44 ID＋MR-01-C1/C2/C3 三个调用点子行**，非「44 行」）。47 入口逐条 6 字段复制并逐锚回读，零断档；**BS-10 修复（VAL-BASE-003）：独立 HEAD 派发面枚举已补齐，`rg -n --hidden` 重扫发现旧 47 漏收的 9 条调用点，逐条五要素登记于 §3.4（I-09），§3.1 workflow 宿主计数 8→10**；**BS-15（r3，VAL-BASE-003 第二轮）：枚举模式集扩容＋扫描根扩至 webhook-scripts//actions//cf//src/ 全树，发现 3 条漏收调用点（wiki-refresh.sh:174、evolution_heartbeat.py:559/:597）；BS-15b（r4，VAL-BASE-003 第三轮）：铅引点名 `trigger-droid.sh:1314` 崩溃重试发射行（活 droid exec，仓载体；`:1247/:1261` 已锚、`:1314` 修复前全 phase-10 卷宗零提及——`grep -rn '1314'` 零命中实证）入表为 NEW-13（五要素齐）；枚举模式 `DROID_BIN.{0,8}exec` 召回不足更正为 `DROID_BIN.{0,70}exec`（真实发射形 `DROID_BIN..exec` 间距 53 字符，逐行 `python3 find` 实测；先对已知 exec 行集 7 行测召回 7/7 再记数），命中台账从实际命中行集重导（r4 形逐根 webhook-scripts/ 49／src/ 39／actions/ 1／cf/ 0 合计 89；r3 形 44/75 对比帧见 §3.4 台账段）**；此前 I-08「独立枚举不在本卷分母」的口径已升级为「47 为冻结子集、全量＝47＋§3.4 廿四条＝71」。**BS-16（user-testing r4/第五轮，VAL-BASE-003 第四轮）：droid-exec 形扫描是单形召回测试，不是分母完备性证明——r4 铅引实证 droid-exec 形 89 命中覆盖不到 workflow rerun/cancel 动作族，另一方法全树扫描（`git grep -E 'gh run rerun|gh api …(POST).*(/rerun|/cancel)'`）发现 11 处调用点（board-sync `:1095`、droid-review `:232`、unlock-rerun 脚本 `:250`、watchdog `:268/:536/:569/:651/:851`、handlers `:133/:198`、quality-gate `:346`）逐条五要素入 §3.4 NEW-14..24（BS-16b 枚举帧在案：17 命中＝11 调用＋6 注释/echo，双向对平）；分类节注记「重跑/取消＝对已有 run 的发起动作（大哥 2026-12-06 裁定：rerun/cancel 计入）；约 43 处仓内写动作不计入（大哥同日另一连裁，非分母、已裁——清单见 r5 synthesis `validation/m1-census/user-testing/flows/dependency-blocked-r5.json` `unregisteredLiveCallSites` 段（**`assertions[0]` 数组取值形**，r7 注记：`assertions` 是数组、原引写法把 VAL-BASE-003 当对象键取值解析不了，r7 收尾锚定批更正），本卷不逐条登记）」；分母口径终态＝**47＋24＝71**（I-08/I-09/I-10 同步；r6 同步：43 处仓内写动作不计入已裁、非分母）。**§3.2 ET-04 宿主列死锚 `:25` 已按 HEAD 实测重锚 `:319,:323,:326`（BS-12b；r4 宿主列三锚全列、与 §2.1 口径闭合）；TD-09/MR-03/MR-05/ET-03 行补 exec 行本身锚（BS-14），`VAL-PLAN-002` 重放矩阵的输入面齐备。外围新发现（I-03 4 条 com.busiji*、I-04 #965 探针、census-initiator-fresh 面三 2 条 com.memory.*）已如实登记，不藏匿、不处置。
2. **怎么核的？** ①SHA 层：29 仓内文件以 `git cat-file --batch` 从固定 ref 的 blob 内容算 SHA256；947906d..HEAD 有 **3 件** 44-ID 宿主漂移（BS-4→BS-11 再更正：`git diff --name-only 947906d..HEAD` 实测 44-ID 宿主只有 `docs/governance/external-parts-registry.md` 87→103、`docs/governance/gate-ledger.md` 89→97、`docs/specs/module-capabilities.toml` 1388→1389 三件；原写「4 件／gate-ledger 为第四件」与 §2.1「3 件」及 `git diff --stat` 自相矛盾，按实测回收为 3；`gate-ledger.md` 仍属三件之一、`:85` 本行未变，被 #962/#964/#966/#967 四笔尾部追加——r4 叙事更正：原句「被三笔提交追加」的提交集合写错，实为四笔，numstat 帧见 §2.2），其余 25 件零 diff（`git rev-list --count 947906d..HEAD`＝6）；②行号层：47 行锚逐条 `sed -n`/`rg -n` 回读，关键字命中即证在位；③幂等层：两进程重算 `cmp` 退出码 0，整体 SHA256 一致；④四源层：workflow 26 件、hooks.json 6 条只取 id/execute-command、launchd 过滤内 14 条（用户域 27 plist，口径见 census-initiator-fresh 面三）、平台侧册面口径零平台写。
3. **未覆盖范围（如实声明）**：①R1 Worker（仓外执行体，按声明登记待核，未直读）；②CF 账号1 live 对账（token 不可用，按 #2=② 册面待核）；③GitHub App/org hook 平台侧直读（无 API 读端点，按大哥 00:56 册面口径）；④这三项均属其他 M1 特性范围，本卷只作接口指针，不消费为事实。
4. **抽查可复现性**：卷内每个 `path:line` 均可 `sed -n`/`rg -n` 回源；每个 SHA256 均可 `git cat-file blob <ref>:<path> | shasum -a 256` 或 `shasum -a 256 <file>` 复算；快照 `self_sha256` 可删除该键后按固定 JSON 序列化规则复算。

5. **门禁脚本环境注记（实测，BS-5 后续更正）**：本特性当时 `bash 3.2.57(1)` 对旧脚本 `$(...case...;;...)` 报 syntax error（rc=2），zsh/等价重写均 PASS；**orchestrator 已于 2026-12-06 14:23:19 修复脚本**（把 `case-in-$()` 改为 heredoc 喂入 while 循环，`progress_log.jsonl` 有记录）。当前 `bash scripts/read-only-gate.sh` 实测 rc=0 PASS，旧 rc=2 陈述仅为当时时点，勿据此重跑预期失败。

---

## 六、证据锚索引

| 锚 | 用途 |
|---|---|
| `evidence/baton-recovery-phase10-2026-12/dispatch-snapshot-p10.json` | 本轮快照正本（47 入口＋29 文件 SHA＋生成命令＋时间戳＋self_sha256；20700 字节，SHA `dccb119a…`） |
| `evidence/m1-census/baseline/reconstruct_snapshot.py` | user-testing r1 按 §1.1 规则重建的等价快照生成器（临时 gen_dispatch_snapshot.py 已回收）；两进程字节一致帧见同目录 `run1.json`/`run2.json` |
| `evidence/route-baseline-phase9-2026-12/baseline-inventory.md` | 44 ID 七字段基线（卷首 `:1-6`、表 `:11-55`） |
| `evidence/route-baseline-phase9-2026-12/dispatch-snapshot.json` | 旧 47 入口快照（schema/entry_count/entries 口径源） |
| `evidence/route-baseline-phase9-2026-12/before-run/05-snapshot-sha256.txt` | 旧 SHA `1c0c8789…` 历史参照 |
| `evidence/route-baseline-phase9-2026-12/correction-table.md` | 6 条纠偏口径（不可达≠无帽、老管线执行体等） |
| `evidence/route-baseline-phase9-2026-12/exception-table.md` | 6 条例外（E-P0-01..06）＋JD-01 注记 |
| `library/dispatch-map.md` | 已知图外件清单（起点，不豁免核验） |
| `library/census-gotchas.md:8,10,20,42` | CF 端点形式/账号3 三件/E7 漂移/launchd 双口径 |
| `docs/governance/external-parts-registry.md:12,21,23,24,32,33,56,58,61,72,84` | 登记册 E4/E6/E7/E15/E16/云面/存在性登记 |
| `docs/governance/gate-ledger.md:85` | TD-20 两区删除史（锚在 HEAD 未漂） |
| `docs/specs/module-capabilities.toml:911,530,1344-1349` | TD-18/ET-15/MR-09 登记锚（`:911`/`:530` 均为 +1 重锚） |
| `docs/specs/modules.toml:206-217` | TD-19 M-CAP paths 登记 |
| `src/infra_core/engine/inflight_cap.py:887-896,979-990,1535,1580,703-704` | TD-01/TD-02 派发＋放行腿 |
| `.github/workflows/droid-task.yml:147-170,278,333-337,649-653` | TD-05/06/07/MR-01-C1/MR-04 执行器锚 |
| `webhook-scripts/trigger-droid.sh:249-250,392-413,933-955,1247,1261,1301-1317` | TD-08/09/ET-01/NEW-13 Mac 前门（`:1247`/`:1261` BS-14 r3 补 exec 行本身锚；`:1314` NEW-13 r4 补崩溃重试发射行，`:1301-1306` 守卫注释/log、`:1313` `p_droid_exit=0`、`:1317` `--tag` 元数据行） |
| `webhook-scripts/trigger-error-droid.sh:319,:323,:326` | ET-04 HEAD 实测宿主锚（BS-12b r4 宿主列三锚全列，替代死锚 `:25`） |
| `webhook-scripts/trigger-release.sh:376,:378-388` | ET-03 活触发执行体（`:378` BS-14 r3 补 exec 行本身锚——rg 重放命中；活副本发射行 `:376` 双载体并记） |
| `webhook-scripts/gateway-patrol.sh:22-23,:239,:247` | MR-03 模型路由定义＋双派发点（`:239`/`:247` BS-14 r3 补） |
| `src/infra_core/engine/droid_review/run_lead.sh:80,304,306` | MR-05 lead exec 链（`:304` BS-14 r3 补 exec 起行锚） |
| `webhook-scripts/wiki-refresh.sh:174` | NEW-10 H2 目标脚本发射实体（BS-15 r3 增补；活/仓 `cmp` 一致） |
| `webhook-scripts/trigger-ci-droid.sh:784`（活副本 `:805`） | TD-17/ET-02 动作原语行本身锚（BS-16c r6 补） |
| `src/infra_core/engine/evolution_heartbeat.py:45,:54,:546,:559,:597` | NEW-11/NEW-12 heartbeat argv 形 `gh workflow run` 双原语（BS-15 r3 增补；`:546`＝节流守卫 `_dispatch_throttled(SCANNER_WORKFLOW)` 调用行——r4 铅引曾记 `:553`，实测 `:553` 是守卫内 `INFRA-1314` 注释行，r4 更正锚） |
| `webhook-scripts/trigger-droid.sh:1314`（＋`:1301-1306` 守卫、`:1313` 重置、`:1317` tag） | **NEW-13 崩溃重试发射行（BS-15b r4 增补；活副本同腿 `:1169`，活 1448 vs 仓 1566 行，载体差双记）** |
| `webhook-scripts/reconcile-evolution.sh:1696-1698` | TD-16 补发腿 |
| `.github/workflows/board-sync.yml:1095,962` | NEW-14 rerun 调用行＋`actions: write` job 声明（BS-16 宿主锚） |
| `.github/workflows/droid-review.yml:232,115` | NEW-15 rerun 调用行＋`actions: write` job 声明（`:115`，BS-16 宿主锚） |
| `scripts/quality_gate_unlock_rerun.sh:250` | NEW-16 unlock 重跑调用行（BS-16 宿主锚） |
| `.github/workflows/droid-review-watchdog.yml:268,536,569,651,851` | NEW-17..21 五调用行（BS-16 宿主锚） |
| `.github/workflows/droid-review-watchdog-handlers.yml:133,198` | NEW-22/23 两调用行（BS-16 宿主锚） |
| `.github/workflows/quality-gate.yml:346` | NEW-24 cancel 调用行（BS-16 宿主锚） |
| `actions/auto-merge/action.yml:260` | ET-12 现行合并执行体 |
| `scripts/hardening_baseline.py:121-171,277-279` | SHA256 算法口径（ref_blob_sha256_batch/payload_sha256） |
| `~/.factory/webhook/hooks.json:3,116,216,296,339,429` | 6 条宿主路由 id（只取 id/execute-command） |
| `~/Library/LaunchAgents/com.factory.poll-releases.plist:5,12` | ET-06 定时器锚（plistlib 过滤读） |

---

## 七、写定数字重放帧（r4 机械复放纪律；每帧＝命令/stated/actual/判一致；**r6 全帧 as-printed 终版：本节全部命令经逐字贴入 shell 重放，退出码与输出如实入帧，`\|` 反斜杠管道形已全部清除或标注为对照形**）

> r3 核心教训：修复轮自己写的 stated-vs-actual 表 5/15 帧不成立。本节把**本卷 r4 全部写定数字**逐一附重放帧；命令可逐字复制重跑。

| # | 卷宗位置 | 写定的数 | 重放命令 | actual | 判定 |
|---|---|---|---|---|---|
| R1 | §2.1 ET-04 宿主列 `:319,:323,:326` | 三锚各 1 命中 | `sed -n '319p;323p;326p' webhook-scripts/trigger-error-droid.sh | grep -c -e error-gateway -e exec`（r6 命令形统一：`|` 形在 BRE grep 下虽可工作，为跨引擎一致性改 `-e` 形，两形实放同值） | 3（三行各含目标字面） | 一致 |
| R2 | §3.2 TD-09 exec 锚集 `:1247/:1261/:1314` | 三行各含 `DROID_BIN` 且距 `exec` 53 字符 | `rg -n 'DROID_BIN.{0,70}exec' webhook-scripts/trigger-droid.sh` | 恰 3 行：1247/1261/1314 | 一致 |
| R3 | NEW-13 行 `:1314` 守卫注释/log | `:1301-1306` 注释＋log 在位 | `sed -n '1301,1306p' webhook-scripts/trigger-droid.sh` | 「Retry on crash」注释 5 行＋`log "First exec crashed…"` 1 行 | 一致 |
| R4 | §3.4 台账：r4 形逐根命中 49/39/1/0 合计 89 | 89 | `rg -n --hidden -e 'droid exec' -e '/dispatches' -e 'gh pr merge' -e 'gh workflow run' -e 'DROID_BIN.{0,70}exec' -e '"gh", "workflow", "run"' webhook-scripts/ src/ cf/ actions/ | wc -l`（逐根加 `-c`；r5/六轮命令形更正：首稿单引号内转义竖线旧形（反斜杠＋管道，此为历史引述）逐字重放恒 0/0/0/0——rg 把转义竖线当字面竖线，非 alternation；改 `-e` 多模式形。单引号内裸竖线的 alternation 写法是 BRE/视觉惯例，rg `-e` 形是 as-printed 可重放的唯一安全形） | 49＋39＋1＋0＝89 | 一致（r6 逐字重放帧：-e 形 49/39/1/0；`|` 形 0/0/0/0——fix 卷宗 §帧） |
| R5 | §3.4 台账：r3 形（`{0,8}`）对比帧 44（webhook-scripts/）与 75（全根） | 44／75 | `rg -c --hidden -e 'droid exec' -e '/dispatches' -e 'gh pr merge' -e 'gh workflow run' -e 'DROID_BIN.{0,8}exec' -e '"gh", "workflow", "run"' webhook-scripts/ | awk -F: '{s+=$NF} END{print s}'（＝44）；全根版同命令把根列改为 `webhook-scripts/ src/ cf/ actions/`（合计＝75＝44＋30＋1＋0；r7 自含化：原 cell 是替换指令形「同 R4 命令把 `-e 'DROID_BIN.{0,70}exec'` 换 `-e 'DROID_BIN.{0,8}exec'`」，r7 收尾锚定批改为上述自含命令形，两形实放同值 44/75） | 44／75（44＋30＋1＋0＝75） | 一致（r6 逐字重放帧：r3 形逐根 44/30/1/0 合计 75——fix 卷宗 §帧；r7 自含命令形重放帧见 r7 卷宗 `fix-m1-closeout-anchors.md` §三帧） |
| R6 | §3.4 台账：发射实体行 12 行（webhook-scripts 8＋src 4） | 12 | two-part 分形重放：`rg -c 'DROID_BIN.{0,70}exec' webhook-scripts/`＝7（trigger-error-droid:323＋wiki-refresh:174＋gateway-patrol:239/:247＋trigger-droid:1247/:1261/:1314）；`rg -n 'with_timeout 3600 droid exec' webhook-scripts/trigger-release.sh | grep -vc STUB`＝1（真实形 `:378`；不带 STUB 过滤得 2——`:374` 是 STUB_DROID 字面行，两帧并记）；src：`rg -n '"gh", "workflow", "run"' src/`＝2＋`rg -n '^\s+droid exec \\' src/infra_core/engine/droid_review/run_lead.sh src/infra_core/engine/droid_review/run_validator.sh`＝2 | 12 | 7＋1＝8（webhook-scripts）；2＋2＝4（src）；合计 12——r4 首稿写「真实发射形 9 行（webhook-scripts/）」与「合计 9＋2＋2＝13」两处算术偏差由本帧复放拦下，当场改 12 行口径并如实分列（本帧即「写定即重放」纪律的直接兑现例；r6 复放第四段命令补全双文件全路径后 2，exit 0） | 一致 |
| R6b | §3.4 台账：非发射字面行 41 条（webhook-scripts）＋35 条（src） | 41／35 | 逐文件重放：`rg -n -e 'droid exec' -e '/dispatches' -e 'gh pr merge' -e 'gh workflow run' -e 'DROID_BIN.{0,70}exec' -e '"gh", "workflow", "run"' webhook-scripts/trigger-droid.sh | wc -l`＝20（3 发射＋17 字面）；sum＝49−8＝41；src 39−4＝35（r6 复放：… 形逐字贴入＝20，exit 0） | 41＝7+12+3+2+17；35＝15+12+3+1+1+1+1+1 | 一致 |
| R7 | §3.4 台账：仓内裸 exec 行 2 行（run_lead:304/run_validator:316） | 2 | `rg -n '^\s+droid exec \\' src/infra_core/engine/droid_review/run_lead.sh src/infra_core/engine/droid_review/run_validator.sh` | 2（`:304`/`:316`） | 一致 |
| R8 | §3.4 台账：argv 形 2 行（heartbeat `:559/:597`） | 2 | `rg -n '"gh", "workflow", "run"' src/ | wc -l` | 2 | 一致 |
| R9 | §3.4 台账：r4 形 src/ 39 条构成 | 16＋13＋3＋3＋1＋1＋1＋1＝39 | `rg -c -e 'droid exec' -e '/dispatches' -e 'gh pr merge' -e 'gh workflow run' -e 'DROID_BIN.{0,70}exec' -e '"gh", "workflow", "run"' src/ | awk -F: '{s+=$NF} END{print s}'`（r6 复放 exit 0 输出 39；逐文件构成由同命令去 awk 段后逐文件 rg -c 的八文件输出：run_lead 16、run_validator 13、recover_lead_findings 3、heartbeat 3、capture_host_log 1、repair_shard_findings 1、classify_shard_failure 1、inflight_cap 1——多文件 `-c` 输出形为 `path:count`，求和取 `$NF`，误取 `$1` 会把路径当数，fix-m1-ut-round3 §六帧 21 在案） | run_lead 16、run_validator 13、recover_lead_findings 3、heartbeat 3、capture_host_log 1、repair_shard_findings 1、classify_shard_failure 1、inflight_cap 1，合计 39 | 一致 |
| R10 | §2.2 `D-01` 行 registry 87→103 | 103 | `git show HEAD:docs/governance/external-parts-registry.md | wc -l` | 103（947906d 87） | 一致 |
| R11 | §2.2 `D-03` 行 capabilities 1388→1389 | 1389 | `git show HEAD:docs/specs/module-capabilities.toml | wc -l` | 1389（947906d 1388） | 一致 |
| R12 | §2.2 gate-ledger 89→97 | 97 | `git show HEAD:docs/governance/gate-ledger.md | wc -l` | 97（947906d 89；中间态 90/91） | 一致 |
| R13 | 卷首/§2.2「四笔提交落宿主（#962/#964/#966/#967）；#965 零触碰」 | 4 | `for c in ab08e16 1878a6c 772a6db 7d074aa; do git show --numstat --format='%h' $c | grep -c -e external-parts-registry -e gate-ledger -e module-capabilities; done` → 2/1/2/2；`git show --stat 2332ab8 | grep -c -e external-parts-registry -e gate-ledger -e module-capabilities` → 0（此段 exit 1＝零命中，正是 #965 零触碰的判据——grep -c 零计数时退出码非零为 grep 约定，本帧 stated 即 0 命中，判一致） | 四笔各有宿主文件 numstat；#965 为 0 | 一致（**五轮更正（fix-m1-ut-round4，VAL-BASE-002 minor）**：①命令形——本帧首稿正则用反斜杠管道形（grep -cE 'external-parts-registry\|gate-ledger\|module-capabilities'，此为含转义竖线的历史引述、非可执行命令），逐字重放返回 **0/0/0/0**（basic-regex 的转义竖线不被 BSD grep -E 消费为 alternation），改 `-e` 多模式形重放得 **2/1/2/2**；②计数——首稿 stated 1/1/2/2 错，实放 2/1/2/2（`ab08e16`=#962 触 `gate-ledger.md`＋`module-capabilities.toml` 两宿主，numstat 两行均命中）；r4 lead 亦以意图形 2/1/2/2 断其 stated 1/1/2/2 不成立，与本帧重放一致；正文论断（四笔落宿主、#965 零触碰）不受影响，正文 #962 拆分（gate-ledger＋capabilities）本就按 2 文件口径写） |
| R14 | §2.1 对平统计「5 个 ID 落漂移宿主」 | 5 | §2.1 小节范围形：`sed -n '/^### 2.1 ID 集合与状态对平/,/^### 2.2/p' evidence/baton-recovery-phase10-2026-12/baseline-inventory-p10.md | awk -F'|' '($2 ~ /^ TD-/ || $2 ~ /^ MR-/ || $2 ~ /^ ET-/) && $0 !~ /子行/ {print}' | grep -c -e external-parts-registry -e gate-ledger -e module-capabilities`＝**5**（TD-18/TD-20/MR-07/MR-09/ET-15）。r5/六轮命令形更正三处：①首稿对全文件 grep -cE 'a|b|c'（破形引述，无反引号）——反斜杠管道形对 BSD grep -E 是字面竖线恒 0，且不圈行集会把 §3.2 同名五行混入；②awk 旧正则形（转义竖线的字面引述）逐字贴入 shell 后把 awk 的模式/动作管道打碎（实放 30 行假阳性），改 `$2 ~ /^ TD-/` 字段锚形，全命令零反斜杠管道；③路径写全仓内相对路径，任意 cwd 可重放。全文件行集形（同一 awk 锚，不加小节范围）＝10＝§2.1 五行＋§3.2 同名五行（两表各 5，写定的「§2.1 恰 5」以小节范围形为准） | §2.1 范围形 5；全文件行集形 10（5＋5） | 一致（r6 逐字重放帧：§2.1 范围形 5、全文件行集形 10、`-cE` 形 0、awk 旧正则形 30——fix 卷宗 §帧） |
| R15 | §2.2 I-02 引（登记册 I-02 行 `events_produced` 行锚） | `:911` | `rg -n '^events_produced' docs/specs/module-capabilities.toml`（r6 收窄 `^` 行首锚：不锚行首时该词在注释行多命中、不可作行锚判据；`^` 锚形恰一行 exit 0。卷位置列里引用的裸词形 rg -n events_produced（无反引号，纯文字引述）是 I-02 行更正史，非判据命令） | `:911`＝`events_produced = ["droid-task"]` | 一致 |
| R16 | §3.4 BS-16b：rerun/cancel 调用点 11 处（17 命中＝11 调用＋6 注释/echo）；tests 断言 6 行 | 11／17／6 | `git grep -n -E -e 'gh run rerun' -e 'gh api -X POST .*/rerun' -e 'gh api -X POST .*/cancel' -e 'gh api --method POST .*/rerun' -e 'gh api --method POST .*/cancel' -- .github scripts`（17 行；r5/六轮命令形更正：首稿单引号内转义竖线的旧形逐字重放 0 行——反斜杠管道在 git grep -E 模式内是字面竖线——改 `-e` 多模式形）＋per-file `git grep -n -E -e 'gh run rerun' -e 'gh api -X POST .*/rerun' -e 'gh api -X POST .*/cancel' -e 'gh api --method POST .*/rerun' -e 'gh api --method POST .*/cancel' -- .github scripts | cut -d: -f1 | sort | uniq -c`（board-sync 3／handlers 2／watchdog 5／droid-review 2／quality-gate 1／unlock-rerun 脚本 4；r6 复放＝6 行计数恰同）＋全树 URL 形 `git grep -n -E -e '/rerun-failed-jobs["]' -e '/rerun["]' -e '/cancel["]' -- ':!evidence' ':!.mission-research' | cut -d: -f1 | sort | uniq -c`（恰 15 行全列＝调用 8 行〔handlers 2＋watchdog 5＋quality-gate 1〕＋tests 断言 6 行＋runbook 文档示例 1 行 `docs/guides/cancel-on-pr-closed.md:89`（围栏内示例命令非执行体）——r5 分解更正：15＝8＋6＋1，原「8＋6」漏计该行） | 17＝11+6；6；15＝8+6+1 | 17 行逐条人工归类＝11 调用（NEW-14..24 宿主行逐字对应）＋6 注释/echo（board-sync `:75/:962`、droid-review `:193`、unlock-rerun `:30/:247/:254`）；URL 全树形恰 8 调用行（rerun-failed-jobs 4＋rerun 1＋cancel 3）＋6 tests 断言行（watchdog_contract :420／handlers_workflow :187／heal_probe :365／merge_dag :707/:710／qg_contract :235）＋1 runbook 示例行（cancel-on-pr-closed.md:89） | 一致（r6 逐字重放帧：-e 形 17／15＝8+6+1；改前转义竖线旧形对照 0／0——fix 卷宗 §帧） |
| R17 | §3.4 BS-16：NEW-14..24 宿主行逐字回读 | 11 行 | `sed -n '1095p' .github/workflows/board-sync.yml`＋`sed -n '232p' .github/workflows/droid-review.yml`＋`sed -n '250p' scripts/quality_gate_unlock_rerun.sh`＋`sed -n '268p;536p;569p;651p;851p' .github/workflows/droid-review-watchdog.yml`＋`sed -n '133p;198p' .github/workflows/droid-review-watchdog-handlers.yml`＋`sed -n '346p' .github/workflows/quality-gate.yml` | 各行含 rerun/cancel 调用字面 | 11/11 逐字在位（gh run rerun ×3、rerun-failed-jobs ×4、全量 rerun ×1、cancel ×3） | 一致 |
| R18 | NEW-11 守卫锚 `:546`（五轮更正） | `:546` | `grep -n '_dispatch_throttled(SCANNER_WORKFLOW)' src/infra_core/engine/evolution_heartbeat.py`＋`sed -n '545,554p' src/infra_core/engine/evolution_heartbeat.py`（r7 补文件参数：原 cell 第二段无文件参数、从仓根执行会对该词在多文件场景报错；r7 收尾锚定批补全） | 守卫调用行 | `:546`＝`if _dispatch_throttled(SCANNER_WORKFLOW):`；`:551` 是 `# INFRA-1314: throttling…` 注释行起行（非调用；r7 旁注更正：原写 `:553`，实测 `sed -n '545,554p'` 回读 `:551` 才是 INFRA-1314 注释起行、`:553` 是其续行） | 一致 |

**本节自证**：上表 18 帧在写入本卷后全部逐条重跑一遍（r4/五轮复放纪律；r6 六轮再全帧 as-printed 重放——R4/R5/R14/R16/R1 命令形更正后逐字重放全部通过：R4＝89、R5＝44/75、R14 范围形＝5、R16＝17 与 15＝8+6+1、R1＝3；全部退出码 0，帧记录见 `fix-m1-ut-round5.md` §三），实际值与本表 actual 列一致方收工。**r6 铁律执行声明**：本表全部命令内的管道符已改为裸 `|`（码 span 内无转义反斜杠，渲染态与源码字节一致，逐字贴入 shell 即为意图命令）；叙述文字中的 `\|` 仅存于「更正史」引述（R13/R14 判定列的反斜杠管道形历史记录），非可执行命令。
