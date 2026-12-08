# M1 · schema v5 三键登记证据索引（m1-schema-v5-three-keys）

基线锚：main@`1b69c24`。执行日期：2026-11-24。全部命令用 `/Users/[USER]/infraro-core/.venv/bin/python`。

## 本批变更集（4 面，wall-registry-change 声明见头注留痕）

1. `docs/specs/module-capabilities.toml` — schema v4→v5＋16 模块逐能力三键（callers/authorization/verification）。diff **只增不改**：471 增行 vs 2 减行（减行＝头注标题行更新＋`schema_version = 4→5`，零既有键条目删改）。逐行 diff 见 `01-toml-v5-diff-addonly.txt`。
2. `.evolution/mirrors.toml` — branch_cleanup 字节孪生三件补入登记轨道（publish_findings 对不动）。diff 见 `02-mirrors-toml-branch-cleanup-diff.txt`。suppress.json 无 branch_cleanup 条目（对账纪律原子清账：无需删 suppress 侧）。
3. `scripts/check_module_wall.py` — 守卫读校验扩 v5（版本门 4→5 两处＋`_validate_three_keys` 存在性/形状 fail-loud）；九判词语义零变更。
4. 契约测试三件同批更新（`03-tests-guard-samebatch-diff.txt`）：`test_module_capabilities_contract.py`（SCHEMA_VERSION=5＋MODULE_KEYS 三新键＋`_assert_three_keys`＋v5 正负例族 11 例）、`test_api_symbol_contract.py`／`test_api_collab_contract.py`（守卫侧版本门同步 4 例）。

## 探针与验证 transcript

| 件 | 内容 | 结果 |
|---|---|---|
| `04-declaration-green-probe-input.txt` / `04-declaration-green-transcript.txt` | --changes 探针：本批变更集形态（登记面＋功能面）＋声明行 | exit 0，`NOTE wall-registry-change declaration present` 留痕 |
| `05-declaration-removed-probe-input.txt` / `05-declaration-removed-red-transcript.txt` | 同变更集**去声明行**（负向） | exit 1，`RED mixed-registry-change` 点名双面 |
| `06-impact-mspec.json` | --impact M-SPEC 实跑 | consumers=[]（零登记消费方，与三键登记一致） |
| `07-impact-mcap.txt` | --impact M-CAP 实跑 | exit 0 |
| `08-fullrepo-green.txt` | 守卫 --full-repo（改后） | files=1038 violations=0（=基线） |

## 门禁结果（改后实跑，2026-11-24）

- 契约集：`services.yaml test` 全 9 文件 **282 passed**（基线 270＋新增 12；`--collect-only` 对平）；分批实跑见 09/10/11 号件。
- 守卫：--full-repo exit 0 violations=0（`08`）。
- lint：ruff check . 全绿；ruff format --check . 334 files formatted。
- crosswalk-verify：OK 逐字节一致（生成器消费面不受三键影响——新增键非其读取词表）；crosswalk-selftest 3/3 CAUGHT PASS。
- mirrors 面：test_hygiene_mirrors 15 passed＋test_suppress_drift_guard 4 passed＋test_branch_cleanup_action_copies 7 passed；4 镜像对逐对字节一致＋guard_test 全部可解析（parametrized ID 实跑 3 passed）。

## 三键登记口径（值域纪律）

- callers.internal/external/workflow：file:line 锚经锚核验脚本逐条实跑（69 锚全在树、行号不越界，核验脚本一次性用后即删）；「无」形登记用于零调用面（显式答案非缺席）。
- authorization：governance_face（governance.py:61/19 owner＋受保护路径面）/audit_face（engine-consumer-audit.yml:36 周审计面＋专项门）/token_scope（各 workflow permissions 行锚）三要素全填。
- verification：contract_tests 引用真实测试文件（guard_test 同源＋专项补充）；probes/probe_notes 记录探针面与未覆盖边界（不虚称覆盖）。
- 依赖既有测试锁的形态（wr 名单 13 对对平、wr dispatch 对平、external/seam/pending 键集）全部保持 v4 语义零删改。

## 已知边界（诚实记录）

- `tests/test_branch_cleanup.py::test_script_accepts_scheduled_mode` 在本机环境依赖慢/超时（对真实仓全分支扫＋gh 调用，60s 内无法完成；基线树同 timeout 实跑 exit 124 同现象）——环境性能面非本批引入；该测试不在 mission 门禁集内。套内其余 65 例全绿。
- external 调用者数据源本批用仓内模板/文档锚承载（消费仓 gh 只读抽样归 m1-consumer-repo-sampling feature，届时入表）。
