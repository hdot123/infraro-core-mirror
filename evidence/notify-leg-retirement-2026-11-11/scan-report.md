# 死通知腿退役 · 全仓引用面扫描清零表（frontdoor-notify-leg）

- 扫描时点：2026-11-11T15:10Z（工作树，feature 分支 factory/notify-leg-retire 施工后）
- 退役对象：ci.yml `notify-ci-complete` job（显示名 "Notify CI complete to webhook gateway"）——死通知腿
- 死因（大哥三路核查实证）：上游 webhook 网关链（exa.edu.kg webhook 域，CF webhook Worker `webhook`）2026-11-10 23:41 由大哥删除（登记册 E1 已退役行死证）；本腿投递持续 HTTP 404；strict 模式（vars.WEBHOOK_NOTIFY_STRICT=true，gh variable list 实证在值）使投递失败落红 → 2026-11-11 全部已验 PR 最终汇总各带 1 红叉（其余实质检查全绿）。
- 无活消费者证据：CI 完成通知的活承接＝GitHub App（rdhi-gateway-2）投递至腾讯 receiver 喂 COS 账本（登记册 E11/E15，与 GitHub Actions 出站通知无关）；本腿的上游双跳网关/Worker 本体已删。
- 完成判据（收档规矩补②退役连引用面条款）：引用清零并附本表。

## 一、拆除面（本体＋补偿面）

| # | 面 | 文件 | 动作 |
|---|----|------|------|
| 1 | 通知腿 job 本体 | `.github/workflows/ci.yml` | 删除 `notify-ci-complete` job 全块（原 :705-830，含前置注释、workspace guard、verify fail-loud 步、Send CI status webhook 步）；文件 831→704 行 |
| 2 | 补偿过滤步 | `.github/workflows/droid-autofix.yml` | 删除 "Filter notify-only failures"（id=notify_filter）步整块；cap 步 if 收窄为 `steps.ctx.outputs.skip != 'true'`；原第 2 步编号随拆除（注释记档） |
| 3 | 死推送腿（同面③核查后处置） | `.github/workflows/release-announce.yml` | **整文件删除**（git rm）——活消费者核查：URL secret `RELEASE_BROADCAST_URL` 不在仓 GH secret 面（gh secret list 实证，C9.3 休眠装置生效＝零 POST）；上游转发域名 ci-webhook.exa.edu.kg DNS 无记录（登记册已退役表死证）＝即使误配 secret 也不可达；活触发面＝宿主 poll-releases launchd 轮询（com.factory.poll-releases loaded，在役），升级分发不受影响。旧「组件保留不删＝休眠态」口径作废：永不执行的死推送腿不保留 |
| 4 | 清单登记 | `docs/specs/modules.toml` | M-REL paths 移除 release-announce.yml 行 |
| 5 | 仓内 workflow 面语义 | ci.yml 语义面 | 十实质 job＋ci-ok＋gate-tests 不变；ci-ok needs（10 项）不变；notify 非必需（原 job 为后置旁路） |

## 二、配置/凭证引用面（vars/secrets）

| 引用 | 拆除前所在（tracked 工作流面） | 拆后 |
|------|------------------------------|------|
| `vars.CI_NOTIFY_WEBHOOK_URL` | ci.yml notify job（2 步 env） | **workflow 树零命中** |
| `vars.WEBHOOK_NOTIFY_STRICT` | ci.yml notify job；droid-autofix 注释 | **workflow 树零命中**（autofix 注释一并清除） |
| `secrets.GATEWAY_GW_TOKEN` | ci.yml notify job | **workflow 树零命中** |
| `secrets.N8N_CI_TOKEN` | ci.yml notify job | **workflow 树零命中** |
| `secrets.RELEASE_BROADCAST_URL/TOKEN`、`secrets.CF_ACCESS_CLIENT_ID/SECRET` | release-announce.yml | 随文件删除，**workflow 树零命中** |

仓库 GH 平台面（对象清理属大哥操作面，本单不触碰，登记挂账）：
- `gh variable list`：`CI_NOTIFY_WEBHOOK_URL`（值=https://webhook.exa.edu.kg/hooks/ci-complete，死地址）、`WEBHOOK_NOTIFY_STRICT=true` 在册 → 拆除后仓内零消费者；variables 对象删除建议随回执呈大哥（gh variable delete 属平台写，超出本单仓内侧范围）
- `gh secret list`：`GATEWAY_GW_TOKEN`、`N8N_CI_TOKEN` 在册 → 仓内零消费者；secrets 对象删除挂统一密钥批次（大哥已裁密钥动作归该批次，登记册待办区同口径）

## 三、测试锚定面（grep tests/ 先查后动——契约防爆面）

| 测试文件 | 原锚 | 处置 |
|---------|------|------|
| `tests/test_ci_structure_contract.py` | EXPECTED_JOBS 含 notify-ci-complete；SAME_SOURCE_NOTIFY_CI_IF；SAME_SOURCE_EXEMPT_JOBS 含之；TestNotifyCiComplete 5 用例；`EXPECTED_JOBS - {"notify-ci-complete"}` 遍历 | job 集移除该名（EXPECTED_JOBS→11）；豁免名单收缩 {ci-ok}；TestNotifyCiComplete 5 用例删，换 **TestNotifyCiCompleteRetired**（3 用例：job 缺席＋workflow 树零配置面引用＋零凭证引用）；遍历面复原全量 |
| `tests/test_droid_autofix_notify_filter.py` | 全文件锚 notify_filter 步（10 用例） | 整文件改写为 **TestNotifyFilterRetired**（5 用例：步缺席＋autofix 零死名＋ci.yml 零 job＋全树零字面量（六针）＋ctx/cap 步在位） |
| `tests/test_fifo_trust_gates.py` | NOTIFY_JOB_NAME 常量＋test_notify_filter_matches_exact_job_name＋TestNotifyJobNameMappingLock（2 用例） | 常量删；3 用例换退役锁定（步缺席＋全树零死名＋ci.yml 零 job） |
| `tests/test_check_zero_red.py` | test_zero_red_excludes_exact_notify_job_name（取 ci.yml job name 同步）；test_zero_red_exclusion_set_is_closed（取 ci.yml） | 改为字面常驻断言（解除对已拆 job 的取数依赖；语义不变：历史排除名仍在脚本） |
| `tests/test_merge_dependency_dag_contract.py` | test_webhook_payload_bound_to_head（ci.yml notify 载体） | 换 test_webhook_notification_carrier_retired（载体缺席锁） |
| `tests/test_livetruth_probes_contract.py` | 经 scripts/livetruth_probes.py T1-02 间接锚 | 探针脚本 `_CI_JOBS_EXPECTED` 移除该名；12→11 job 断言同步 |
| `tests/test_release_announce_contract.py` | 全文件 57 用例锚 release-announce.yml 组件形态 | 整文件改写为 **TestPushLegRetired**（4 用例：文件缺席＋workflow 树零凭证引用＋活腿契约在位＋退役注在档） |
| `tests/test_documentation_contract.py` | test_architecture_chain_elements_consistent 锁 ci-webhook.exa.edu.kg URL；VAL-ANN-031×2（休眠/可唤醒） | 改锁退役时点＋活腿（poll-releases）要素；休眠断言改锁退役注在档 |
| `tests/test_publish_pypi_token_hygiene.py` | TestP8M17AnnounceErratum 3 用例锚 announce 文件注释 | 保留真侧（release-please F-04）2 断言＋新增载体缺席锚；勘误原文随载体入 git 历史（append-only 不抹史） |
| `tests/test_infra_watch_contract.py` | PostHog 端点先例注释引 ci.yml/release-announce.yml | 注释改引在役先例（qa/droid-task），断言语义不变 |

## 四、判定口径红线（零 diff 核验）

- `scripts/check_zero_red.sh`：**未触碰**——`.name != "Notify CI complete to webhook gateway"` 排除行按红线裁定原样保留（历史 SHA 复扫时对老红/黄面仍豁免，纯防御；登记册退役行已注明）。VAL-M2-006 口径 `git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` 必须为空（收工自检输出见下）。
- `scripts/quality_gate_judge.py`：未触碰。

## 五、全仓扫描结果表（退役后 tracked 面 grep）

扫描命令：`git grep -ln "<needle>" -- ':!evidence'`（排除 evidence 历史档案＝不可变历史证据，按补②豁免面 1 条处理）；workflow 树另做工作树 `grep -rl`。

| 针 | 退役后 tracked 命中（非 evidence） | 定性 |
|----|-----------------------------------|------|
| `Notify CI complete` | scripts/check_zero_red.sh（红线保留行）；tests/test_check_zero_red.py（字面常驻断言）；tests/test_droid_autofix_notify_filter.py＋test_fifo_trust_gates.py（退役锁定用例的 needle 本身）；docs/governance/external-parts-registry.md（退役登记行）；docs/guides/exception-point-inventory.md（历史口径注记） | 全部为登记/守卫/历史注记，**零活引用** ✅ |
| `notify-ci-complete` | 同上 4 测试文件（退役锁定用例）＋docs/architecture.md（C9.5 退役注原文）＋docs/governance/external-parts-registry.md（登记行）＋docs/guides/exception-point-inventory.md（注记）＋CHANGELOG.md（历史发布记载，append-only） | 登记/守卫/历史，**零活引用** ✅ |
| `CI_NOTIFY_WEBHOOK_URL` | docs/architecture.md（C9.5 退役注原文）；docs/onboarding/consumer-onboarding.md（废弃标注）；registry（登记行）；tests/test_ci_structure_contract.py＋test_droid_autofix_notify_filter.py（zero-reference 守卫的 needle）；tests/test_workflow_fqdn_guard.py（#314 历史夹具字符串，纯 fixture 不读仓） | 登记/守卫/历史，**零活引用** ✅ |
| `WEBHOOK_NOTIFY_STRICT` | scripts/check_zero_red.sh（注释行，红线文件）；docs×4（退役注）；tests×3（守卫 needle＋历史常驻断言） | 同上 ✅ |
| `GATEWAY_GW_TOKEN` / `N8N_CI_TOKEN` | docs×2（退役注）；tests×3（守卫 needle＋fixture） | 同上 ✅ |
| `RELEASE_BROADCAST_URL/TOKEN` | docs/architecture.md（C9.3 复核注——装置史）；docs/onboarding/consumer-onboarding.md（语义⑥⑦历史段）；registry 待办区行 | 同上 ✅ |
| workflow 树 `.github/` 内 `exa\.edu\.kg` | 仅 `.github/actions/setup-byom-go-github/action.yml` 注释行（go-github Worker 退役史注——独立退役件史注，非本腿引用面，保持原样） | 非本腿残留 ✅ |
| workflow 树外部 POST 面 | ci.yml（零 POST 残留）；release-announce.yml（已删）；余下 POST＝posthog/linear/pypi/github 自有端点（合法在役） | **死地址投递面清零** ✅ |

**结论：退役连引用面清零达成。** 剩余命中全部落在三类合法面：①判定口径红线文件（check_zero_red.sh，零 diff 裁定）；②登记/退役注/历史档案（registry、architecture 退役注、CHANGELOG、evidence/）；③退役锁定守卫测试自身（needle 字面）。零活代码/活配置引用残留。

## 六、收工自检输出（快照）

- `git diff 5a6228d -- scripts/check_zero_red.sh scripts/quality_gate_judge.py` → 空输出（红线零 diff）
- 触及 workflow actionlint → 零发现（ci.yml / droid-autofix.yml）
- 触及测试聚焦跑 → 全绿（清单见 PR 描述）
- workflow 数：29 → 28 tracked（release-announce.yml 移除；本行初稿误记「28 → 27」，按收档规矩补①随下一份回执勘误——正确口径：#642 合并前 tracked 29 件、合并后 28 件）；ci.yml 12→11 job

——表终。frontdoor-notify-leg worker 2026-11-11。
