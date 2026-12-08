# 裁定记录：python -c 引号体探针覆盖（VAL-M3-002，step5-M3 · m3-quoted-import-probe）

- 论断 / 证据 / 裁定 / 落地四段（api-closeout-worker skill 步骤 2 口径）。
- 批次：m3-quoted-import-probe；施工基线 main@`5e5ae87`（origin/main 同步）。

## 论断

uncovered #9（`python3 -c '...'` 引号体内 import，单行与多行 -c）在第四阶段
对抗复核（r2-§2）中登记为「退行扫描原语不解析 shell 引号体」——载荷内 import
对守卫不可见，换私有包符号即零捕获。核验结论：

1. **真树载荷面全景**（127 载荷 / 31 文件全量清点，census 实证）：现树唯有
   droid-task.yml 四载荷 import 仓内符号（infra_core.engine.inflight_cap 六符号
   面，均在 api 键双形态登记），其余全部仅 import 标准库（json/sys/os/yaml/
   ast/urllib 等）——引号体捕获落地后真树零误伤前提成立。
2. **捕获面缺口可工程化收窄**：`python3 -c` 引号体（单/双引号，body 到最近
   同类引号闭合）是可判定形态；载荷体喂既有 `py_import_names`（单语义复用）
   即得 Import 捕获，整文件 AST 路径对纯载荷体零漏捕（缩进/复合语句/惰性
   import 全收）。
3. **放行链需收紧**：既有 `_import_allowed` 五腿（entry/api 模块级/缝/
   符号级/same-owner）对载荷符号子句过宽——M-CAP api 键 str 条目
   `infra_core.engine.inflight_cap`（整面授权）使任意未登记符号的载荷
   from-import 放行（红探针实证：主循环链下违规=0）。载荷是引号体内嵌消费
   面，模块级整面授权/entry 门面/接缝不应掩护载荷符号（与架构 §3.3
   droid-task 内联形态判定同口径：唯一登记形态=目标文件符号级登记面）。
4. **不可行子集如实留档**：同引号嵌套（载荷内含同类引号字面量）使惰性捕获
   提前闭合——残余落行扫描兜捕面，不缩覆盖但非零漏捕语义；heredoc
   （python3 - <<EOF）非引号体不在捕获面（其 import 物理行起头本就被行扫描
   腿捕获，两路不重复执法）。两者均留 probe_classification.uncovered 登记，
   不虚称全覆盖。

## 证据（file:line 级）

- uncovered #9 原条目：`docs/specs/module-capabilities.toml` probe_classification
  （r2-§2 登记，本批前 form=「单行与多行 -c」全形态未覆盖）。
- 载荷全景 census：127 载荷/31 文件（.github/workflows 6 文件 15 载荷＋
  webhook-scripts 8 文件 60 载荷＋scripts 3 文件 9 载荷＋src/engine/droid_review
  3 文件 9 载荷＋docs/evidence 取证面余量），仓库模块 import 唯 droid-task 四
  载荷（is_evolution_card_title/unreserve_release_pending/
  authorize_slot_release_trigger/extract_infra_ids）。
- 守卫原捕获面边界注释：scripts/check_module_wall.py 退行扫描段
  「`python3 -c '…'` 引号体不在此捕获」（本批更新为两路共现说明）。
- 红探针（ci.yml 注入未登记符号载荷）：exit 1，RED
  unregistered-quoted-payload-import 点名 M-CAP 与符号级登记面（01 号件）。
- 混合子句探针（登记符号＋未登记符号同子句）：exit 1（逐符号判定红，02 号件）。
- 绿对照探针：登记符号 extract_infra_ids 载荷 exit 0；裸 import 登记模块面
  （整面形态）exit 0（01 号件——整面判定零削弱）。
- 真树零误伤：守卫 --full-repo violations=0（files=1108，127 载荷现状全绿，
  03 号件）。
- mixed-registry-change 双向（04 号件）：带声明 exit 0＋NOTE 留痕／去声明
  exit 1 RED。

## 裁定

**引号体主形态入执法面，残余如实留档**（工程化收窄，不虚称全覆盖）：

- 新增判词 `unregistered-quoted-payload-import`（只增，第十一判词）：任意面
  文件（SCAN_EXTENSIONS 四扩展）内 `python3 -c` 引号体载荷的 import 走收紧
  放行链——载荷符号子句逐符号对目标模块符号级登记面执法；模块级 api 条目/
  entry 门面/接缝/same-owner 四腿不放行载荷符号；裸 import/import as/
  from X import * 整面形态维持既有整面判定（现语义零削弱）。
- 既有九判词语义零变更：主循环捕获清单合并去重（全文捕获∪载荷捕获按序合并），
  既有 import 判定循环逐行 diff 零语义漂移；same-owner/未解析目标照旧提前
  continue。
- uncovered #9 同批收窄：条目改判为「嵌套引号残余形态」（主形态迁入执法面，
  reason 记录工程化收窄依据与零误伤实证路径）；条目计数不变（12 条），键集
  form/reason 不动（契约测试零改动面）。
- M-CAP/M-SPEC probes/probe_notes 同批更新（只改值不动键集）。

## 落地

- scripts/check_module_wall.py：`RULE_QUOTED_PAYLOAD` 常量＋
  `quoted_payload_imports()` 提取器＋`_import_violations` 捕获合并＋判词腿
  （收紧放行链，只增）。
- tests/test_module_wall.py：提取器单元（引号形态/缩进/复合语句/stdlib 零误
  捕）＋真树红/绿/整面对照/收紧语义/零误伤/判词字面 7 判例。
- tests/test_api_scrutiny_fix_contract.py：真树注入红/绿/恢复三段判例＋真树
  对平锁 4 判例。
- docs/specs/module-capabilities.toml：uncovered #9 改判＋M-CAP/M-SPEC
  probes 同批更新＋wall-registry-change 声明行。
- evidence/step4-api-wall/closeout/11-crosswalk-table.md：对照表重渲染
  （登记行改批 render+verify 铁律），verify/selftest 双绿。
- 探针证据：01 基线绿＋红/绿双向／02 声明通道双向／03 full-repo 恒绿。
