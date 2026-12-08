# 61 号件——权限分离双向：受控升级链路 gh 只读核验（VAL-M4-004）

date: 2026-11-26T01:54Z（探针主窗口，`date -u` 口径）
探针树 main@dca6d4f。全部命令 gh 只读（view/list 级）；升级链路按 validation-contract Tool 口径以「文档链路＋镜像仓 release 只读验证」代实弹触发（不发版、不 dispatch）。

## 拦截面（普通调用者不能改能力边界——引用 44/40 号件实调帧）

- N4：登记格篡改＋无声明 → mixed-registry-change exit 1（44 号件）
- N3：非 owner 改保护路径 → governance 包面/action 面 exit 1 ×2（40 号件）
- 生产 CI 面第二道拦截（**形态在树、当前停用**——勘误 2026-11-26 NEW-1/A-0-2，双模型反证 70 号件 A-04＋71 号件终审）：evolution-governance.yml（gh workflow view --yaml 实读）：
  - 触发：pull_request_target（PR 号恒在位；PR 型取消旧 run 语义 :24-28）
  - job：Block non-owner governance modifications（:36）
  - 载荷：uses hdot123/infraro-core/actions/governance-check@d4a13ab（:48，main tip 等价锚）＋ owner-login: hdot123（:50）
  - 触发面 ⊆ 保护面契约由 tests/test_governance_paths_contract.py 锁定（:53 注释锚）
  - **停用态披露（NEW-1 勘误）**：job 级门 `if: (vars.EVOLUTION_GOVERNANCE_ENABLED || '') == 'enabled'`（:44）——repo variable 未设（gh variable list 零命中）＋页面 disabled_manually（2026-11-08 P8-T1 双因子批准，文件注释 :37-42），最近一次运行 2026-11-03；SKIPPED 在 required 判定中等价通过且本 workflow **非 required check**——本件落档时点该屏障在引擎仓 CI 不在役。停用属既往批准（非本 mission 削弱），但本件原表述「生产第二道拦截」未披露停用态，构成证据夸大，特此勘误。保护面覆盖缺口（DEFAULT_PROTECTED_PATTERNS 与 workflow 覆盖值均不含 `docs/specs/**` 与守卫本体）另见 NEW-3（72 号件 §4）。

## 受控升级链路五锚（gh 只读）

1. 授权审计面：engine-consumer-audit.yml——cron `0 2 * * 1`（周一 02:00 UTC 周审计）；授权状态＝GET /repos/{owner}/{repo}/actions/variables/ENGINE_CONSUMERS；未授权引用＝违规幂等开单（workflow YAML :5/:14/:32-33/:56 实读）
2. 发布轨道（镜像仓）：gh release list -R hdot123/infraro-core-mirror → v0.30.0（10-16）→ v0.31.0（10-19）→ v0.32.0（10-24）→ v0.33.0（10-26）→ v0.34.0 Latest（10-26）五枚顺序在册 UP2REL-EXIT=0
3. 权威仓 release 面：gh release list -R hdot123/infraro-core → v0.32.0/v0.33.0/v0.34.0 同窗口在册 UP3REL-EXIT=0（镜像重建提交谱系，SHA 逐对不同＝既有 13 号件判读口径）
4. 消费 pin 面：hdot123/memory 引 v0.28.0——gh release view v0.28.0 -R mirror → tag 在册 published 2026-10-12T15:44:36Z UP4-EXIT=0；thin-caller 模板 pin 7fe49b0＋「勿照抄此 SHA——接入后 pin 归消费仓主权，升级跟随 release tag」（模板 :25 注释锚实读 UP5）——升级权＝消费仓主权＋release 轨道，调用者只能跟随不可自改
5. 宿主残留复核：`~/.factory/config/repositories.yml` `engineConsumer: true` 计数＝0（UP6 grep exit 1＝零命中，M3 #857 清理终态维持——退役仓不在公告广播面）

## 判读（2026-11-26 勘误后口径）

- 拦截面实调（N3/N4）＝**CLI 探针层**「普通调用者路径不能修改能力边界」成立；生产 workflow 面第二道拦截当前停用（见上 NEW-1 勘误）——引擎仓 CI 合并链上 owner 门不在役（required 仅 quality-gate/substrate-gate-suite，approving review=0）。「权限分离」的 CI 执法面为**显式未闭合**（71 号件终审裁定，原「VAL-M4-004 达成」表述作废），处置与用户决策项见 72 号件（U-2/U-4）。
- 升级链路：capability 边界的合法修改通道＝声明行（44 号件对照帧 exit 0；勘误 2026-11-26 A-03：声明为**意图声明/审计留痕**——纯文本子串匹配、无 owner/评审绑定，非授权机制）＋PR→CI→required checks→squash 合并（mission 合并纪律）＋owner governance 面（判定逻辑 CLI/消费仓 action 面真源有效；引擎仓 CI 停用态见上）；消费侧升级＝release tag 发布轨道＋消费仓主权 pin。
- 时点与责任定界：本件探针窗口 dca6d4f；UP1-UP6 五锚复核仍成立（升级链路面与 CI owner 面相互独立）。停用态为既往批准状态，非本 mission 施工造成。终态处置归 72 号件＋用户决策清单（U-2/U-4），不虚称达成。
