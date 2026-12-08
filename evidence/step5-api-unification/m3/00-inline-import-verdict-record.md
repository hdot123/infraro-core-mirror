# 裁定记录：droid-task 内联 import 正规化（VAL-M3-001，step5-M3）

- 论断 / 证据 / 裁定 / 落地四段（api-closeout-worker skill 步骤 2 口径）。
- 批次：m3-droidtask-inline-import；施工基线 main@`5e5ae87`。

## 论断

M3 任务书将四个调用点描述为「未登记形态需迁移」。核验结论：**四符号
（is_evolution_card_title / unreserve_release_pending /
authorize_slot_release_trigger / extract_infra_ids）自第四阶段起已符号级登记**
于 M-CAP api 键双形态（`docs/specs/module-capabilities.toml`：str 点分名四条＋
`{src/infra_core/engine/inflight_cap.py = [四符号, …]}` 符号级条目），
基线锚 `1b69c24` 同形（git show 实证）。真正的缺口在**执法面**：
`python3 -c` 引号体内 import 对守卫不可见（check_module_wall.py 退行扫描腿
注释明示引号体不捕获，归 probe_classification.uncovered），且即使被捕获，
既有三条放行腿也会把载荷符号放走——

1. **same-owner 跳过**：droid-task.yml 与 inflight_cap.py 同属 M-CAP
   （modules.toml paths），`_import_violations` 对 `target_owner.id ==
   owner.id` 直接 continue（零判定）。
2. **模块级整面掩护**：api 键 str 条目 `infra_core.engine.inflight_cap`
   使 `_import_allowed` 对任意符号子句放行（import 即合法的整面授权语义）。
3. **entry/seam 腿**：droid-task.yml 在 M-CAP entry 面在册；M-EVO→M-CAP
   缝（evo-to-cap 系）对同方向整面放行。

即：**一个新 workflow 今天往内联载荷里塞任意私有符号（如
`_gh_json`、`_parse_paginated_json`），守卫零捕获** ——这是 VAL-M3-001
「未登记符号的新内联 import 写法必须被拦」的实锤缺口，与四调用点本身
是否登记无关。

## 证据（file:line 级）

- 调用点×4：`.github/workflows/droid-task.yml:358`（is_evolution_card_title，
  execute job Pre-flight 帽闸）、`:400`（unreserve_release_pending，defer 腿
  幻影预留回收）、`:779`（authorize_slot_release_trigger，slot-release
  close-leg 授权）、`:812`（extract_infra_ids，close-leg trigger 提取）。
- 登记在册：module-capabilities.toml [module.M-CAP] api 六条目（含符号级
  [path] 条目 6 符号）；基线 1b69c24:276-280 同形（只增不改纪律未触碰）。
- 守卫捕获实证：py_import_names 对现树 droid-task.yml 输出四符号捕获
  （物理行起头 import 走行扫描腿）；引号体不捕获的语义注释在
  check_module_wall.py 退行扫描段。
- 同 owner 跳过实证：`_import_violations` 主循环 `target_owner.id ==
  owner.id: continue`；api 模块级放行实证：`_import_allowed` 第一腿
  `API_KIND_MODULE` 整面即真。
- 全仓内联 -c 载荷扫描（127 个载荷体）：唯有 droid-task 四载荷 import
  仓内符号，其余全标准库 → 新判词现树零误伤（01/03 号件绿腿实证）。
- CLI 化否决证据（调用面核验）：
  - `python3 -m infra_core.engine.inflight_cap` 现有子命令面仅 check/release
    （main() argparse 两 subparser），标题谓词无 CLI 形态。
  - droid-task.yml:344-366 退出码契约：1=非演化卡（放行）、2=import/runtime
    失败（fail-closed 红）。Python `from X import Y` 对缺失符号抛
    ImportError → 进程 exit 1 ——CLI 化后「未登记符号/坏 import」退出值恰
    等于「正常放行」信号，fail-open 回归（r7 P1 事故原样复现）。
  - 同理 authorize/extract 载荷：符号失败被 except 吞或以非零退出静默降级
    的形态均存在；现载荷用 try/except 显式区分 2 面，CLI 需新增第四退出码
    面＋调用侧重写=行为面变更（非登记面收口）。

## 裁定

**走符号级登记执法面收口，否决 CLI 化**：

- 四调用点保持 `python3 -c` 载荷形态（调用符号∈符号级登记面＝合法消费，
  架构 §2 统一入口的 workflow 面：`python -m`/entry/uses 登记面已由
  check/release 两调用点走齐，四函数谓词/授权/提取面无 CLI 子命令且
  CLI 化破坏 r7 P1 退出码契约）。
- 新增判词 `unregistered-inline-payload-symbol`（只增，第十判词）：workflow
  内联 python -c 载荷的 import 符号子句逐符号对目标模块符号级登记面执法；
  模块级 api 条目 / entry 面 / direct_connection 缝 / same-owner 四腿均
  **不放行**载荷符号——载荷是 workflow 面消费，唯一合法形态=符号级显式
  登记（收紧方向：合法调用者路径不变，未登记形态从「三腿皆可漏」变
  「处处必红」）。
- 登记面同步：M-CAP probes/probe_notes 键随批更新（注册缺口→已执法），
  只改值不动键集（契约测试 62 例同跑绿）。
- 捕获面声明：`python -c` 单/双引号体捕获（含引号后换行/缩进起 import、
  惰性 import 形态）；heredoc 等非引号体仍归 probe_classification.uncovered
  （M3-quoted-import-probe 批次处理，不越界虚称全覆盖）。

## 落地

- scripts/check_module_wall.py：`RULE_INLINE_PAYLOAD_SYMBOL` 常量＋
  `inline_payload_imports()` 提取器＋`_import_violations` 追加判词腿
  （既有九判词与 import 判定循环零 diff 语义）。
- tests/test_module_wall.py：提取器单元（引号形态/惰性/stdlib 零误伤）＋
  真树绿腿＋红腿＋「四腿不放行」收紧语义判例（47 passed）。
- tests/test_api_scrutiny_fix_contract.py：探针树红/绿/恢复三段判例＋真树
  四符号逐个登记面对平锁（21 passed）。
- tests/test_inflight_cap_gate.py：TestDroidTaskInflightWorkflowContract 增
  内联载荷符号级登记锁（15 passed）——四调用点现状契约对平。
- docs/specs/module-capabilities.toml：M-CAP probes/probe_notes 同批更新。
- 探针证据：01 基线绿 / 02 负向红（真树 ci.yml 注入未登记符号载荷 exit 1，
  点名模块与登记面）/ 03 正向对照绿（同载荷改 extract_infra_ids exit 0，
  树还原）。
- 守卫 full-repo：violations=0（files=1108）恒跑绿。
