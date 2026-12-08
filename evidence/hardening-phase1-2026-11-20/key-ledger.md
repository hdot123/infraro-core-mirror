# key-ledger · 钥匙作废动作流水账（第一阶段硬化 M2）

**形制铁律：append-only。** 只追加，不改写、不删除既有条目；每笔作废/退役/
登记动作一条，格式固定：时戳（UTC）｜动作｜钥匙名｜执行面｜回读验证（缺席
证明）｜经办 feature。回读验证未附「打不开」证明的条目不得记为完成。

登记 ≠ 作废：本台账记动作；钥匙的静态属性（持有人/消费面/定性/状态）真源在
`docs/specs/key-registry.toml`（契约锁 `tests/test_key_registry_contract.py`，
VAL-KEY-001）。作废动作执行前先在该台账改 status 的规则：执行后随回读验证
同批改，避免「账动钥未动」窗口。

---

- 2026-11-21T00:00Z｜ledger-init｜（无）｜本文件建立（key-registry feature；baseline 7bdf40e）｜回读：不适用（初始化条目）｜key-registry
- 2026-11-21T00:00Z｜inventory-registered｜repo secrets 11 把＋GITHUB_TOKEN 参考＋悬空名 8＋vars 24＋Mac 面 9＋1P 族 13｜docs/specs/key-registry.toml 首版落树（零密钥值：契约测试 value_leak_scan 前缀族全文件零命中）｜回读：`gh secret list` 实测 11 名与台账一一对应；全仓 secrets.* 词边界 grep 与台账消费面行零缺漏（孤儿=0 幽灵=0）｜key-registry
- （待办）2026-11-21 起｜revoke-planned｜GATEWAY_GW_TOKEN｜M2 zombie-revocations：作废前消费面零引用复核（已预验：grep 空）→ 删 repo secret → 回读 `gh secret list` 缺席｜回读：待执行｜zombie-revocations
- （待办）2026-11-21 起｜retire-planned｜X-Release-Token（hooks.json release-broadcast 验签值死腿）｜M2 zombie-revocations：hooks.json 条目退役 → webhook 重载 → 其余 6 路由存活验证；repo 侧 RELEASE_BROADCAST_TOKEN 按既有裁定保留不动（仅登记状态）｜回读：待执行｜zombie-revocations
- （呈裁，不在本 mission 授权面）｜revoke-candidate｜1P 五条僵尸 PAT（hdot123-PAT 74dnxrf4f2／OAuth App yu422nbnwa／drive-backup 7kcu7rgmrl／h0-diag-throwaway lu7zau56t7／automerge 同值性案）｜P9 未竟事项；呈裁清单已在 key-registry.toml 轨 3 登记（state=zombie-candidate-p9）｜回读：不适用（未执行）｜（待大哥裁定）
- 2026-11-20T19:17:00Z｜inventory-revoke-candidates｜1P 五条僵尸 PAT（hdot123-PAT 74dnxrf4f2／OAuth App yu422nbnwa／drive-backup 7kcu7rgmrl／h0-diag-throwaway lu7zau56t7／automerge vpwoong4ah 同值性案）｜1password-connect MCP 只读盘点在位确认（零值面，evidence/hardening-phase1-2026-11-20/key-revocation-evidence-2026-11-21/05 号证据）——呈裁材料备齐（A7），本 mission 零执行 revoke｜回读：不适用（呈裁面，未执行）｜zombie-revocations
- 2026-11-20T19:11:55Z｜revoke-executed｜GATEWAY_GW_TOKEN｜gh secret delete -R hdot123/infraro-core（点火令第2步授权面；执行上方 revoke-planned 待办行）。作废前消费面零引用复核：.github/workflows/＋scripts/＋src/＋actions/ 固定串 grep 空＋大小写不敏感复核空（01 号证据）｜回读：gh secret list 即刻缺席（11→10，grep exit=1；02 号证据）；交付批终局回读缺席保持（2026-11-20T20:37:33Z，06 号证据）；守卫 needle 面 test_ci_structure_contract／test_droid_autofix_notify_filter／test_fifo_trust_gates 基线树 78 passed（01 号证据尾段）｜zombie-revocations
- 2026-11-20T19:12:43Z｜retire-executed｜X-Release-Token（hooks.json release-broadcast 死腿验签值，64 字符）｜~/.factory/webhook/hooks.json release-broadcast 条目退役（备份 hooks.json.pre-release-retention-20261121.bak，mode 600；点火令第2步授权面；执行上方 retire-planned 待办行）。webhook 服务 file-watcher 同刻自动 reload：found 6 hook(s)＋6 路由逐一 loaded（PID 不变；03/04 号证据）。repo 侧 RELEASE_BROADCAST_TOKEN 按既有裁定保留不动只登记（key-registry.toml dangling_name 行补退役注记，本 ledger 不记作废）｜回读：X-Release-Token 全文件零命中（grep exit=1，03 号证据）＋release-broadcast 路由 HTTP 404＋其余 6 路由存活（无认证探针 rules-not-satisfied 零脚本执行，04 号证据）；交付批终局回读保持（2026-11-20T20:37:34Z：200/404 探针＋配置零命中＋hooks ids 6，06 号证据）｜zombie-revocations
- 2026-11-20T20:37:33Z｜final-readback｜GATEWAY_GW_TOKEN＋X-Release-Token｜PR 交付批（本 ledger 追账与 registry status 同批）落账前终局回读：gh secret list 10 名零 GW／release-broadcast 404／其余路由 200 未认证被拒／hooks.json 零 X-Release-Token／origin/main 7e41d95 消费面零引用 grep——两笔作废终态全部保持（06 号证据）｜回读：缺席证明逐项在案（06 号证据）｜zombie-revocations
- 2026-11-21T06:04:51Z｜revoke-executed｜REVOCATION_TEST_KEY（repo secret，牺牲品/授权作废面）｜scripts/key_revoker.sh --secret REVOCATION_TEST_KEY（gh secret delete -R hdot123/infraro-core）｜回读：gh secret list 即刻缺席（在册 10 把）｜gate-ledger-revoker
- 2026-12-03T06:36:03Z｜revoke-executed｜G06_PROBE（repo secret，牺牲品/授权作废面）｜scripts/key_revoker.sh --secret G06_PROBE（gh secret delete -R hdot123/infraro-core）｜回读：gh secret list 即刻缺席（在册 1 把）｜gate-ledger-revoker
- 2026-12-03T14:22:00Z｜revoke-erratum｜G06_PROBE（对上一行 2026-12-03T06:36:03Z revoke-executed 的勘误；勘误只追加，原行保留不删）｜该行为沙盒桩运行产物勘误：M2 live 面沙盒验证以 PATH 桩假 gh 运行 key_revoker.sh --secret G06_PROBE（零真调用，calls.log 实证 mock 链 secret list→secret delete G06_PROBE→secret list→secret list），脚本默认双账路径（GATE_LEDGER_FILE/KEY_LEDGER_FILE 未覆写）致桩运行输出写入真仓两账，随 PR #946（squash 3f31cac）误入 main。勘误声明三件事：①无真实作废发生——gh 全程为 PATH 桩，零真 GitHub secret 动作；②G06_PROBE 从未作为 repo secret 存在——从未在 docs/specs/key-registry.toml 在册、从未入 scripts/key_revoker.sh GUARD_LIST、从未在真 gh secret list 出现；上一行「在册 1 把」回读数是桩假 gh 返回值，非真仓库状态；③真实钥匙台账状态以 docs/specs/key-registry.toml 为真源。防复发教训在案：沙盒运行带台账自写面的脚本须 HOME/PATH 隔离且台账输出环境变量（GATE_LEDGER_FILE/KEY_LEDGER_FILE）重定向至沙盒路径——桩只拦截 gh，不拦脚本自身的文件写入。本勘误经 scrutiny r1 阻断项裁定（fix-g06-probe-ledger-erratum）落账｜回读：不适用（勘误条目，无动作）｜fix-g06-probe-ledger-erratum
