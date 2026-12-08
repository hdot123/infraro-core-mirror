# 指纹修复方案核对单（m1-six-column worker · 给编排器/上游 worker）

## 根因
PR #843 改 .evolution/mirrors.toml（+19 行 branch_cleanup 三对登记），
冻结快照 evidence/step3-modularization/baseline-fingerprints/ 未同批重算。

## 受影响面
- CI 红：tests/test_hardening_baseline_contract.py::TestBaselineSnapshots::test_baseline_files_present_on_disk
  （business_policy+security marker → test-groups job → pytest → quality-gate 全链红）
- 本地：hardening_baseline.py --verify 9 项不一致（M-SPEC/M-GOV/M-TIERS/M-EVO/summary）

## 快照漂移文件（相对快照，main 上既已漂 4 件 + #843 新漂 2 件）
1. docs/specs/key-registry.toml —— main@8147cea (#833) 已漂（快照后未重算）
2. docs/governance/gate-ledger.md —— main@d270548 (#830) 已漂
3. .github/workflows/ci.yml —— main 已漂
4. docs/specs/module-capabilities.toml —— main 已漂（#842 等）＋ #843 再漂
5. scripts/check_module_wall.py —— main 已漂＋#843 再漂
6. .evolution/mirrors.toml —— #843 新漂（CI 抽查样本唯一直接触发件）

## 抽样触发面（测试只抽查 6 个条目）
- M-CAP[:2] OK；M-HOOK[:2] OK；M-EVO[:2] 第二件=mirrors.toml → DRIFT 触发

## 修复方案（推荐 A）
A. 在 #843 分支（或其后续修复 PR）上跑
   .venv/bin/python scripts/hardening_baseline.py \
     --output-dir evidence/step3-modularization/baseline-fingerprints
   重算全部 16+1 件（幂等工具自带确定性），连带把 main 上已漂的
   key-registry/gate-ledger/ci.yml/module-capabilities/check_module_wall 一并刷新
   ——快照定义=「HEAD 内容指纹」，任何登记面/守卫面变更后重算就是契约的正确执行，
   不属于篡改历史取证（历史锚 evidence/hardening-phase1-2026-11-20/ 不动）。
B.（不推荐）收窄 test_baseline_files_present_on_disk 抽样集——削弱断言，违反不降门槛红线。

## 影响范围声明
- 重算后 M-EVO.json files[:2] 命中新 mirrors.toml 哈希 → CI 抽查绿
- --verify 全绿（16 模块管辖面指纹＋汇总一致）
- 无其他测试消费快照 sha256（test_hardening 其余 12 例全部通过——幂等/对平/守恒类不依赖具体值）
