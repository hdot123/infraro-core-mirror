# droid CLI 双路径升级 Runbook

维护者手册：pve runner 宿主与本地工作机上的 Factory CLI（`droid`）升级操作
规范。先例事故：2026-09 型号服务端目录变更后，宿主 `/usr/local/bin/droid`
（0.221.0，mtime 落后）被 first-on-PATH 探测按 PATH 顺序锁用，三次路径 0 字节
stderr 静默死亡（见 `memory/log/2026-09-28.md` 换代链路与 runner 韧性审计）。

## 两条安装路径

宿主与本地机上可能同时存在两份 `droid` 二进制：

- `/usr/local/bin/droid` — 宿主 provisioning 手动安装
  （Layer 1 离线化，CI 候选择优扫描的第一候选）。
- `~/.local/bin/droid` — CLI 安装器默认落点，或 CI fallback 下载所得。

CI 候选择优契约（Install Droid CLI 步；载体为 `droid-review-lead.yml` 与
`droid-task.yml`——〔退役标注，dated 2026-11-26〕本段初稿曾点名
`.github/workflows/droid-review.yml` 与 `droid-review-shards.yml` 两文件，
后者（分片 reusable）已随 2026-10-30 班长制切换退役删除，前者现仅承担
聚合/手动入口而安装步契约承载面已收敛到 lead 与 droid-task（见
`tests/test_droid_cli_host_first.py` WORKFLOW_PATHS 单载体口径）：扫描上述两条路径，
MAJOR.MINOR 语义比较**选最新**（同版本并列取先，宿主 provisioning 为准）；
版本 ≥0.200 只作下限告警（warn-only）。**选择支配执行**：选中的目录写入
`GITHUB_PATH`（选中路径已居 PATH 首位时零写入），后续步骤的裸
`droid`（`command -v droid` / `droid exec`）解析到的就是被选二进制——
**两份不同步时，CI 用的也永远是较新的那份**（执行面与选择面一致，
0.221-锁死-0.228-被绕过类静默死亡不再可能）。

**防降级守卫**（scrutiny r2 追加）：候选清单只覆盖两条硬编码安装路径，
若 PATH 解析到第三路径的更新 `droid`（候选清单外的安装面，如 `/opt`
预装），前插会被静默降级——守卫在前插前语义比较「PATH 解析份 vs 被选份」，
解析份更新时**跳过写入**并打 `::warning`（漂移可见、不静默降级，warn-only
与 D1-e 哲学一致）。解析份版本不可解析按 0 处理，由被选二进制遮蔽。

## 升级操作（owner 手动）

1. 查看两份现役版本与落点：

   ```bash
   ls -l /usr/local/bin/droid ~/.local/bin/droid 2>/dev/null
   /usr/local/bin/droid --version 2>/dev/null
   ~/.local/bin/droid --version 2>/dev/null
   ```

2. 同步升级两份到同一版本（先用户级，再拷贝到系统路径；不依赖安装器的
   自定义目录参数——其语义未经核实，拷贝形态确定）：

   ```bash
   curl -fsSL https://app.factory.ai/cli | sh
   sudo install -m 0755 ~/.local/bin/droid /usr/local/bin/droid
   ```

3. 复核一致：

   ```bash
   /usr/local/bin/droid --version
   ~/.local/bin/droid --version
   ```

   两输出必须同版本号。不一致 → 回到第 2 步，禁止带病合流。

4. 同步登记：版本面单一事实源是 CI 内联下限（0.200）加
   `tests/test_droid_cli_host_first.py` 的 `VERSION_FLOOR_MINOR`，**不写进**
   `runner-tools.toml`（T1-11 探针钉死「toml 无 droid 键」）。升级无需改仓内
   文件；仅当下限本身需要抬升时，按 D1-b 清单（双 workflow 内联 + 测试钉 +
   探针字面量）同源改写。

## 禁止用户级 auto-update

`~/.local/bin/droid` 一旦跟随 CLI 自动更新，两份路径版本必然漂移，CI 虽会
择优选新，但两份失配本身即故障源（升级同步纪律失效、无谓的 GITHUB_PATH
改写与版本告警）——非确定性要消灭在源头（PR #52/#61 下载中断的教训；
D1-d 裁决：跟随自更新=重新引入网络与非确定源）。

当前环境已设 `DISABLE_AUTO_UPDATE=1`。维护约定：

- 保持该环境变量在 runner 宿主与本地 shell 配置中常驻（shell profile /
  launchd 环境按宿主形态落位），安装器与 CLI 均读它。
- 升级一律走本 runbook 的手动路径，时间点自选、两份同拍。
- 新增 runner 宿主 provisioning 时，把 `DISABLE_AUTO_UPDATE=1` 纳入初始化
  清单。

## 相关契约

- CI 安装步候选择优（选最新+选择支配执行）+ 版本门限：`tests/test_droid_cli_host_first.py`
- 契约位置钉（toml 非成员）：`scripts/livetruth_probes.py` T1-11
- 生效路径与版本打印（run_shard.sh 执行时）：H1 分类采集套件
  （`src/infra_core/engine/droid_review/run_shard.sh` 版本段 +
  `tests/test_run_shard_error_classification.py`）
