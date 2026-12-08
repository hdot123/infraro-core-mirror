68 号件——旧 pin/旧口径残留全仓扫描（M3 宿主清理批 2026-11-25 · git grep 只扫 tracked 面）

扫描口径：git grep（tracked 面，跳过 .mission-research/ 与 evidence/m-b3/ 两个
既有未跟踪目录）。

$ git grep -n "engineConsumer: true" -- ':!evidence' ':!CHANGELOG.md' | grep -v "tests/\|fullstack-test-plan\|consumer-onboarding\|architecture.md"
（空 → 除文档叙述面/测试面/历史档外零活体声明残留）

活跃文档逐面对：

1. README.md:101,109 —— 接入语义叙述（「声明 engineConsumer: true 即自动接收」），
   无具体仓清单/计数 → 不含退役仓诱导，保留。
2. docs/onboarding/consumer-onboarding.md §接入方式/七项语义 —— 声明即接入语义
   叙述，无退役仓点名 → 保留（接入通道本身在役）。
3. docs/guides/fullstack-test-plan.md —— §3.1/§7.2 两处旧「当前映射 memory/
   mencbo/infraro」散文本批已对平为「2026-11-25 宿主清理后空集＋历史口径注记」；
   §7.7 拆除清单为操作指引面，保留。
4. scripts/livetruth_probes.py —— T3-04 口径 3→0 对平（本批）；#17 矩阵注记对平。
5. docs/architecture.md:184 —— 路由键定义（engineConsumer: true＝派发路由键），
   语义定义无计数/无仓清单 → 保留。
6. tests/test_trigger_release_contract.py / test_mac_members_wiring.py —— 沙盒
   tmp config 测试面，不触宿主 → 保留。

历史/取证面（不篡改，本批零触碰）：
- CHANGELOG.md、evidence/**（历史口径保留）。

结论：退役仓 engineConsumer 声明在活体配置面（宿主 repositories.yml）零残留；
文档面终态口径对平（空集＋历史注记）；测试面沙盒自持不受影响。
