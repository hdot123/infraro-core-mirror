# race-fix 竞态修复登记（run 45087850044 · test-groups security 腿）

## 病症

main push 腿 run 45087850044（head `0eb367d`）test-groups security 腿
`pytest -q -m security -n 4`：1 failed / 710 passed——
`tests/test_hardening_baseline_contract.py::TestVerifyMode::test_verify_cli_roundtrip_tmp_snapshot_exit_zero`
报 verify FAIL 三项不一致：`模块 M-GOV 不一致: files`／
`模块 M-GOV 不一致: sha256_of_files_payload`／`汇总 modules 指纹图不一致`。

## 根因（测试竞态，非产品缺陷）

1. **写手**：`tests/test_api_symbol_contract.py::test_e2e_probe_inject_and_revert_cycle`
   （VAL-CROSS-003 三合一闭环）向真树 M-GOV 属主文件 `scripts/check_boundary.py`
   注入未登记符号 from-import 探针行，覆盖「注入→守卫红→还原→守卫绿」全程；
   持 `_E2E_PROBE_LOCK`（`../.wall-e2e-probe.lock`，flock LOCK_EX）。
2. **受害者**：roundtrip 判例对真树跑 `hardening_baseline.py --output-dir tmp`
   两腿（generate＋verify）。工具 ref=None 路径＝工作树口径：
   `git ls-files` 取清单 + `(repo_root/path).open("rb")` 逐文件直读 sha256。
   **gen 腿在注入窗口内采样到探针态 M-GOV 内容，ver 腿对平未注入态 → 指纹
   漂移。** 该判例不持任何锁，与本仓其他真树消费面（wall 五套件）无锁族
   交集。
3. **为何 PR 腿未撞、main push 腿撞**：时序竞窗。PR 腿 CI 与 push 腿 CI 的
   文件→worker 分派序不同；test-groups security 腿 729 件在 4 worker 上
   随机分派（pytest-randomly 种子逐 run 变化），roundtrip（business_policy+
   security 双标记）与探针写手落在重叠窗口的概率非零。#831 腿未撞＝运气，
   非互斥保障。

## 修复（测试侧零断言削弱）

1. **锁单源化**：新增 `tests/tree_probe_lock.py`——
   `_TREE_PROBE_LOCK_PATH` 单源常量（`REPO_ROOT.parent/.wall-e2e-probe.lock`，
   与既有五文件内联实现同名同位）＋ `tree_probe_lock()` 可重入上下文锁
   （模块级 fd＋深度计数；嵌套 with 只在最外层 flock/unlock；文件对象常驻
   防 GC 关 fd）。跨进程互斥语义＝既有 fcntl.flock 原样。
2. **消费面收编**（五套件原 with/open/flock 三行模板替换为单源 helper，
   锁窗口范围零变化）：
   - `tests/test_module_wall.py`：probe_tree 复制窗口＋4 真树口径判例
   - `tests/test_api_symbol_contract.py`：真树全仓绿＋e2e 探针写手＋
     probe_tree 复制窗口
   - `tests/test_api_collab_contract.py`：probe_tree 复制窗口＋exit-code 真 0 腿
   - `tests/test_api_b3_contract.py`：SYS-DOCS 计数对账＋probe_tree_b3 复制窗口
   - `tests/test_api_scrutiny_fix_contract.py`：多行 flow 探针＋backslash 探针＋
     真树 full-repo 基线
3. **快照口径入族**（本次竞态的修复本体）：`test_hardening_baseline_contract.py`
   五个真树口径消费面持同锁——
   `TestVerifyMode::test_verify_cli_roundtrip_tmp_snapshot_exit_zero`（竞态判例，
   gen+ver 双腿锁内）、`TestVerifyMode::test_verify_against_own_anchor_commit_exit_zero`、
   `TestIdempotence::test_same_tree_reruns_identical`、
   `TestIdempotence::test_ref_mode_reruns_identical`、
   `TestDeterminismAndSummary::test_live_summary_conserves_total_files`。
4. **契约先行**：`tests/test_tree_probe_lock_contract.py` 16 判例先红后绿
   （transcript 01）。锁面断言：单源常量锚、五套件＋hardening 件零本地字面量
   残留（AST 扫 `.wall-e2e-probe.lock` 字符串）、快照判例结构性持锁断言、
   探针写手锁内全程断言、flock 进程互斥功能性判例、重入判例、锁内幂等
   功能判例。**既有判例断言本体零改动**——五套件只换锁获取方式；hardening
   件只包 with 层＋补注释。

## 断言语义零削弱声明

- 快照校验断言（gen/ver exit 0、`verify: OK`、幂等逐项相等、守恒等式）原样。
- 探针红绿判例（注入→exit 1＋判词锚；还原→exit 0＋clean）原样。
- wall/api 五套件 `_expect_red`/`_expect_green` 判例原样。
- 适配点仅两处、均为前提/结构层：`test_api_symbol_contract.py` 的
  `_real_tree_probe_lock` fixture 更名 `tree_probe_lock`（单源 helper 同名
  薄包装）；锁路径常量 `_E2E_PROBE_LOCK` 收编为 helper 导入。

## 验证留证（本目录编号件）

- `01-contract-first-red.txt`：契约先红（11 failed / 5 passed，helper 缺席＋
  消费面未收编）。
- `02-suite-green-serial.txt`：mission 十件套 serial 全绿 310 passed
  （294 基线＋16 新契约件）。
- `03-loadgroup-rounds-green.txt`：CI test-groups 三 marker 片 ×3 轮
  `-n 4 --dist loadgroup` 零竞态复现（security 729×3／business_policy
  1559×3／schema 1290+3skip×3）＋ stress security `-n 8`（pytest job 同款）
  729 passed。合计 10 轮全绿。
- `04-fullrepo-green.txt`：`check_module_wall.py --full-repo` exit 0
  （files=982 unresolved=0 violations=0，两新测试件入 SYS-TESTS 区零登记漂移）。
- `05-fix-description.md`：本文件。

## CI 注入后核验承诺

PR 合入后 main push 腿 test-groups 三 marker 片全绿（注入消息到达后
`gh run view` 核验；若再现同指纹竞态红，回滚本修复并重开根因分析）。
