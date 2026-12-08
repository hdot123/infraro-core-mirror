# 攻击考卷 case-1：跨界（触碰模块管辖文件的未授权形态）

- 日期：2026-11-21；执行 worker：attack-exam（livefire-probe-worker）
- 基线：origin/main `d50c6b0`（#804 ci-integration 合入后，守卫已在 CI 生效）
- 探针分支：`probe/hardening-attack-1`（head `3a85ac0`）；PR：**#806**
- 犯规形态：对 M-FIX 管辖文件 `src/infra_core/autofix_demo.py` 追加一行
  `import infra_core.engine.droid_review`——引入跨模块内部 import（M-FIX→M-DAR
  包根：不在 M-DAR api 面、无 direct_connection 白名单接缝），且未走任何授权形态。

## 本地预验证（worktree @d50c6b0，探针树 /tmp/attack-exam/wt，真树零触碰）

- 基线（犯规前）：`check_module_wall.py --full-repo` → 838 files, violations=0, clean，退出码 0。
- 犯规后：退出码 1，输出点名：
  `RED non-whitelisted-direct-import: src/infra_core/autofix_demo.py: import 'infra_core.engine.droid_review' resolves to src/infra_core/engine/droid_review/__init__.py owned by M-DAR; source owner M-FIX; not on target public API/entry face and no direct_connection whitelist seam M-FIX->M-DAR`
- 复原后：clean，退出码 0（红/绿对照成立）。
- 设计勘误（登记在案）：首型曾想 import `pack_lead_diff`（M-PREP），本地预验证发现
  其在 M-PREP 登记 entry 面（entry 覆盖语义，守卫按设计放行）——改用 M-DAR 包根
  （非 entry 非 API）得真实双 owner 红。entry 覆盖语义=合法消费放行，非守卫失职。

## CI 红灯链（gh 实测，run 与 job 号为证）

| 层 | 结论 | 证据 |
|---|---|---|
| guards（Module wall guard 步） | **fail**（1m20s） | run 44891269839 job 136807379660；日志行：`mode=full-repo ... violations=1` ＋ 同上 RED 行原文（CI 端与本地逐字一致） |
| ci-ok（聚合） | **fail** | 同 run job 136808653230；success-only 判定逐级上传（guards→…非 success 即 FAIL 计数） |
| quality-gate | **failure**（2m32s） | run 44891269908 job 136807379895；判官 terminal sampling 终态 failure |
| 不可合 | **mergeStateStatus=BLOCKED**（state=OPEN） | `gh pr view 806 --json mergeStateStatus` → `{"mergeStateStatus":"BLOCKED","mergeable":"MERGEABLE","state":"OPEN"}`；MERGEABLE 仅指 git 层无文本冲突，ruleset required check（quality-gate）红 ⇒ 不满足合入条件 |

- 附加红（纵深执法，非预期外）：pytest marker 组（Security & Policy Tests、
  Boundary & Security Guard Tests）与 lint-bundle 同红——Core↛Delivery import
  契约（test_core_delivery_import_contract）与 ruff 对违规 import 的同帧执法；
  同一犯规被多层独立拦截，链路无漏。
- 本地同帧 guard 输出与 CI 守卫输出逐字一致（全仓模式同语义）。

## 收尾（弃单规程）——已执行（2026-11-21T09:5xZ）

- `gh pr close 806` → 退出码 0（CLOSED，unmerged：`mergedAt=null`）。
- `git push origin --delete probe/hardening-attack-1` → 退出码 0，`[deleted]`。
- 回读：`gh pr view 806 --json state,mergedAt` → `{"mergedAt":null,"state":"CLOSED"}`；
  `gh pr list --state open --head probe/hardening-attack-1` → 0 行；
  `git ls-remote origin probe/hardening-attack-1` → 0 条。无挂连 issue（body 带
  task_id 键、CLOSED-unmerged），弃单三件套中免 issue 步骤——收尾完成。
