# Changelog

## [0.35.0](https://github.com/hdot123/infraro-core/compare/v0.34.0...v0.35.0) (2026-12-08)


### Features

* **a2:** 执行器验签密钥分离——DISPATCH_STAMP_KEY 上线，DISPATCH_TOKEN 退回纯传输 ([#651](https://github.com/hdot123/infraro-core/issues/651)) ([10b71b4](https://github.com/hdot123/infraro-core/commit/10b71b499454f996ffd2fbf1fcee01d4535c3722))
* **board-sync:** P8-M7 放行标准裁定落地——单源=ruleset+口径注记+旁路红留痕 ([#574](https://github.com/hdot123/infraro-core/issues/574)) ([ade6f07](https://github.com/hdot123/infraro-core/commit/ade6f07a9bf34caf58ddaedf7247d92625219470))
* **board-sync:** P9 自愈链——绿 PR 久不合检测+403 卡点单自动立/更（VAL-P9-HEAL/LIVE） ([#581](https://github.com/hdot123/infraro-core/issues/581)) ([ecdcff8](https://github.com/hdot123/infraro-core/commit/ecdcff8047adf87bb620475ff2c8aae91cc08c57))
* **board-sync:** P9 销账轮——MERGE_TOKEN 直合分面+BEHIND 补链+引导销账腿（VAL-P9-LIVE ⑥⑦） ([#583](https://github.com/hdot123/infraro-core/issues/583)) ([082e6de](https://github.com/hdot123/infraro-core/commit/082e6dea6301b3844c42d360c711f2404eb2b09c))
* **board:** R1+R2 board-sync workflow 施工——状态滚动+PR 承接三件（task_id=rm-r1r2-board-sync） ([#557](https://github.com/hdot123/infraro-core/issues/557)) ([cd2112d](https://github.com/hdot123/infraro-core/commit/cd2112d59d926c14e62747c3b7b58aa52f871735))
* **ci:** 17 目标 job 落地工作区/内存计量步（report-workdir-size） ([#588](https://github.com/hdot123/infraro-core/issues/588)) ([d39ae95](https://github.com/hdot123/infraro-core/commit/d39ae95a0e07187ff4f7cdfe76ac25052fa69324))
* **ci:** U-3 --changes 判词接 guards job——PR-only changeset 步＋声明通道（第六阶段 M2） ([#883](https://github.com/hdot123/infraro-core/issues/883)) ([460922c](https://github.com/hdot123/infraro-core/commit/460922c2b5ddbb1b354857040c3dca7f5b622031))
* **d5:** runner 镜像指纹比对件上线——钉版 vs registry :latest 每 6h 对账 ([#648](https://github.com/hdot123/infraro-core/issues/648)) ([d3c36e6](https://github.com/hdot123/infraro-core/commit/d3c36e6351c9d8a3d49f4ddbe063b410abe42e47))
* **dar:** 刀1 1a M-DAR——reviewSummary str 包裹+tier enum 锁、classify +contract_validation 档、findings 匹配键位规格 ([#665](https://github.com/hdot123/infraro-core/issues/665)) ([c69b2f6](https://github.com/hdot123/infraro-core/commit/c69b2f6234a67dfd82a2663a08f8720939086f0b))
* **doc-lane:** lane 判定模块＋fail-closed 三态判定 ([#785](https://github.com/hdot123/infraro-core/issues/785)) ([89dc573](https://github.com/hdot123/infraro-core/commit/89dc573e25bbed621b791233c1fcde182d378156))
* **doc-lane:** 合并腿跳过 lane PR（人工合入 only）＋登记文档（F4） ([#796](https://github.com/hdot123/infraro-core/issues/796)) ([5841f8c](https://github.com/hdot123/infraro-core/commit/5841f8cebd474eba85931d094915e92054b82617))
* **engine:** 刀4-M1 主修单——待补④ validator 护栏前移可达化＋待补⑤ SHARD_* 校准字段真实界值接线 ([#725](https://github.com/hdot123/infraro-core/issues/725)) ([#726](https://github.com/hdot123/infraro-core/issues/726)) ([7b655ac](https://github.com/hdot123/infraro-core/commit/7b655ac0bff28350a2191a27313d29a84e734c94))
* **frontdoor:** 刀0.6 前门基建施工——droid-frontdoor + role 工单 + 执行器最小改动（task_id=frontdoor-knife06） ([#532](https://github.com/hdot123/infraro-core/issues/532)) ([e92ac61](https://github.com/hdot123/infraro-core/commit/e92ac619111ff850237b1810972db97f1ecc8ea1))
* **gates:** R-29(b) 三门→两门口径修订——三载体两门化＋测试锚同步＋F8 对平线上实况 ([#870](https://github.com/hdot123/infraro-core/issues/870)) ([09a82fb](https://github.com/hdot123/infraro-core/commit/09a82fb8fd1acf8de116daff08be76c5646ebaf3))
* **gh-701-6905450535:** 刀2-MG M-GOV 四门——G1 并发契约＋G3 告警三锁＋G8 指纹检索改形＋G11 全量回归 ([#702](https://github.com/hdot123/infraro-core/issues/702)) ([87ab0ae](https://github.com/hdot123/infraro-core/commit/87ab0ae3435d0e7aa6136e7e6f01095a7182313f))
* **governance:** U-4 登记面纳入保护面——DEFAULT_PROTECTED_PATTERNS 三模式扩展（第六阶段 M2） ([#875](https://github.com/hdot123/infraro-core/issues/875)) ([476f3ed](https://github.com/hdot123/infraro-core/commit/476f3edf5d68ece363ebbe77b48d57e1d72c38b4))
* **hardening:** capability-registry 16 模块能力活登记＋契约锁＋系统区归属规则 ([#788](https://github.com/hdot123/infraro-core/issues/788)) ([48ec295](https://github.com/hdot123/infraro-core/commit/48ec2954403b8ec9a5958a0b11520b6fb9a31cc1))
* **hardening:** ci-integration 面墙守卫接 CI 守卫位恒跑（VAL-GATE-001/002） ([#804](https://github.com/hdot123/infraro-core/issues/804)) ([046049c](https://github.com/hdot123/infraro-core/commit/046049c40ba51dd9730996e991b3c37d2fa1cb71))
* **hardening:** gate-ledger-revoker 开门账＋钥匙一键作废工具＋牺牲品全链（VAL-GATE-003/004） ([#800](https://github.com/hdot123/infraro-core/issues/800)) ([a6fa14f](https://github.com/hdot123/infraro-core/commit/a6fa14f74f1c45c26653e45d4997cd760cacd3ef))
* **hardening:** key-registry 钥匙总管理台账（三轨）＋契约测试＋对账证据 ([#792](https://github.com/hdot123/infraro-core/issues/792)) ([7e41d95](https://github.com/hdot123/infraro-core/commit/7e41d9544c2462559335efbff7dd38d154aaa3ea))
* **hardening:** wall-guard 面墙守卫三模式＋四探针红绿验证 ([#795](https://github.com/hdot123/infraro-core/issues/795)) ([b03d464](https://github.com/hdot123/infraro-core/commit/b03d464366445e6654c09f6c61d4879247eda3dd))
* **hardening:** weld-batch-2 焊门批2 逐模块执法验证（M-MERGE/M-CAP/M-HEAL/M-FIX） ([#799](https://github.com/hdot123/infraro-core/issues/799)) ([a392626](https://github.com/hdot123/infraro-core/commit/a39262690fc91352f00680cb9f4911df72ab2ae8))
* **hardening:** weld-batch-4 焊门批4 逐模块执法验证（M-DAR/M-PUB/M-PREP/M-SPEC） ([#803](https://github.com/hdot123/infraro-core/issues/803)) ([ab6f694](https://github.com/hdot123/infraro-core/commit/ab6f6943305913ddbc50975f6bc3aa7946080eb0))
* **hardening:** zombie-revocations 作废批落账（GW 出列＋死腿退役态）＋回读证据 ([#794](https://github.com/hdot123/infraro-core/issues/794)) ([9fd853c](https://github.com/hdot123/infraro-core/commit/9fd853cb252965c456320c9b4d5ebae1b7f92f92))
* **hardening:** 焊门批1 逐模块执法验证（M-GOV/M-TIERS/M-QG 扫描绿×探针红绿留证） ([#797](https://github.com/hdot123/infraro-core/issues/797)) ([e2b22ad](https://github.com/hdot123/infraro-core/commit/e2b22ad85e8768441b2859b51c85df452ff1bb55))
* **livetruth:** U-1 engineConsumer 重登记——计数锁 0→1（第六阶段 M3） ([#887](https://github.com/hdot123/infraro-core/issues/887)) ([8c46574](https://github.com/hdot123/infraro-core/commit/8c46574dbbe1469faab892045788f9465aa5fbbb))
* **m2:** droid-task 失败承接并轨单一事实源＋标签合规（VAL-M2-009/010） ([#610](https://github.com/hdot123/infraro-core/issues/610)) ([2916af6](https://github.com/hdot123/infraro-core/commit/2916af6a5cc872e26ba5ea49921522c2a42c0b55))
* **m2:** exception_catcher 纯函数模块——指纹/卡内容/台账/恢复/升级/噪声过滤＋清单勘误 ([#609](https://github.com/hdot123/infraro-core/issues/609)) ([513094d](https://github.com/hdot123/infraro-core/commit/513094d7928a7f2918fcff59840ea91d8beb4876))
* **merge:** Projects 看板排序层（批 1b，无缝替换看板） ([#527](https://github.com/hdot123/infraro-core/issues/527)) ([4328395](https://github.com/hdot123/infraro-core/commit/43283958e3f4c0b23eb132905d1f22218af32c38))
* **merge:** 事件腿舰队化 + BEHIND 刹车 + stuck-green 巡查兜底（退役批 1） ([#526](https://github.com/hdot123/infraro-core/issues/526)) ([f035c87](https://github.com/hdot123/infraro-core/commit/f035c873823eb58a9baf9b9ba6ee6b7a0340e276))
* **pub:** 刀1 1b M-PUB——跨模块披露台账（披露不扣押）+ kick 壳调用段契约直测 + wrapper 双通道锁 ([#666](https://github.com/hdot123/infraro-core/issues/666)) ([24f3fd9](https://github.com/hdot123/infraro-core/commit/24f3fd9440ba029921386987ee8ef34747433e30))
* **review:** already_success 短退仅认带 provenance 的同名绿 ([#502](https://github.com/hdot123/infraro-core/issues/502)) ([c62d219](https://github.com/hdot123/infraro-core/commit/c62d2191bf1f6e9b1e48ce0a21332e8182bebd51))
* **review:** M2 — prepare_lead 预算感知装填 + marker v2 契约（T2 切口 1） ([#523](https://github.com/hdot123/infraro-core/issues/523)) ([d2335df](https://github.com/hdot123/infraro-core/commit/d2335df185be1f2bc88e52e7236e1d74969549fa))
* **review:** shard consumer dual-format entries + line-range diff ([#492](https://github.com/hdot123/infraro-core/issues/492)) ([871281a](https://github.com/hdot123/infraro-core/commit/871281a391eff1ae56c4221b4f3eadc816401eb7))
* **review:** T1 状态分离 - publish 三态退出 + resolve 凭证门控（M1） ([#520](https://github.com/hdot123/infraro-core/issues/520)) ([d7ac162](https://github.com/hdot123/infraro-core/commit/d7ac162945e8b21d8883e9e4ef31b88614f9a425))
* **review:** 班长制两段式切换 — lead engine / prompts / wiring / 退役存档 / 能力出口（lead cutover） ([#505](https://github.com/hdot123/infraro-core/issues/505)) ([861f5be](https://github.com/hdot123/infraro-core/commit/861f5be9015631ea5e2da90474d5eeda9a246b6e))
* **spec:** 新增 docs/specs/modules.toml 模块映射与契约测试（task_id=gh-554-6688455660） ([#555](https://github.com/hdot123/infraro-core/issues/555)) ([92f7c0d](https://github.com/hdot123/infraro-core/commit/92f7c0dc1b3ae7dac57ed27f7833a301b82000f1)), closes [#554](https://github.com/hdot123/infraro-core/issues/554)
* **wall:** b1 符号级 import 面墙（schema v3＋api 双形态＋--impact） ([#826](https://github.com/hdot123/infraro-core/issues/826)) ([61b75ad](https://github.com/hdot123/infraro-core/commit/61b75ada35c0a7a889999f65b15247347c80189b))
* **wall:** b2 事件/制品/状态/uses 契约面墙——协作五键＋四判词＋通配例外五要素（step4-b2） ([#827](https://github.com/hdot123/infraro-core/issues/827)) ([6d24912](https://github.com/hdot123/infraro-core/commit/6d24912ee3bc811641b699ba7d71c1d0cdc24567))
* **wall:** b3 兜底收窄与单源化——SYS-DOCS 逐件归属＋共享解析器＋混合变更守卫（step4-b3） ([#830](https://github.com/hdot123/infraro-core/issues/830)) ([d270548](https://github.com/hdot123/infraro-core/commit/d2705482abbde7fc2e13907b5911d5671eeb67e9))
* **wall:** droid-review 调用面统一登记——三链入 v5 调用者键＋engine 内部零 diff（step5-m2-droid-review-call-surface） ([#850](https://github.com/hdot123/infraro-core/issues/850)) ([d4a13ab](https://github.com/hdot123/infraro-core/commit/d4a13ab4a9e34c04aba1b2d75948fff53601533d))
* **wall:** droid-task 内联 import 正规化——内联 -c 载荷符号级登记判词＋M-CAP 探针同步（step5-m3-droidtask-inline-import） ([#853](https://github.com/hdot123/infraro-core/issues/853)) ([2f0dd8e](https://github.com/hdot123/infraro-core/commit/2f0dd8ec56e2c4c239ad061662257663e82ceb56))
* **wall:** python -c 引号体探针落地——载荷符号子句逐符号执法＋127 载荷零误伤（step5-m3-quoted-import-probe） ([#854](https://github.com/hdot123/infraro-core/issues/854)) ([add2120](https://github.com/hdot123/infraro-core/commit/add2120c8bcc60e6ec1584a0b847c3478b48d111))
* **wall:** schema v5 三键登记——16 模块逐能力 callers/authorization/verification 齐备＋branch_cleanup 孪生入 mirrors 登记轨道（step5-m1） ([#843](https://github.com/hdot123/infraro-core/issues/843)) ([8caa37b](https://github.com/hdot123/infraro-core/commit/8caa37befeb590e04958073a9284b93785d1ff48))
* **wall:** 六列对照表——权威实现锚表（AST 机械锚）＋调用者/授权/验证逐能力渲染＋selftest 五族负对照（step5-m1-sixcol） ([#844](https://github.com/hdot123/infraro-core/issues/844)) ([1f6b19f](https://github.com/hdot123/infraro-core/commit/1f6b19f54546adf21b1ddd2833eff5bdd6a33620))
* **wall:** 消费仓只读抽样入表——两仓 14 条引擎引用核验＋不一致台账＋契约负例族真牙恢复（step5-m1-consumer-sampling） ([#845](https://github.com/hdot123/infraro-core/issues/845)) ([9b8a5f0](https://github.com/hdot123/infraro-core/commit/9b8a5f02e39118382b5c6e846bb642306e64b865))
* **workflows:** P8 批3 系统面锁三件——T1 文件锁全覆盖/T3 残余清零/T5 fail-open 收敛 ([#575](https://github.com/hdot123/infraro-core/issues/575)) ([4b641a1](https://github.com/hdot123/infraro-core/commit/4b641a11b03001f0a6e6f70131f9f2b839b80401))
* **workflows:** P8 批4 定谳与刀位清单——M15/M17/M4 标注/KNIFE-QUEUE ([#577](https://github.com/hdot123/infraro-core/issues/577)) ([f049537](https://github.com/hdot123/infraro-core/commit/f049537d90cb9d460db11b2d21622787ad77bfa1))


### Bug Fixes

* BLK-1/2 main 在体修复——F-19 轴容器可变化＋poll-releases UUID per-tag ([#938](https://github.com/hdot123/infraro-core/issues/938)) ([c825d1c](https://github.com/hdot123/infraro-core/commit/c825d1cb0f156a304c5b1303532c29bdd97dbc56))
* **board-sync:** 0c 自动卡 run_id/pr_number 接受数字字符串（[#675](https://github.com/hdot123/infraro-core/issues/675)） ([#676](https://github.com/hdot123/infraro-core/issues/676)) ([b83d14e](https://github.com/hdot123/infraro-core/commit/b83d14e51272e29db0104a9617f04193b4e6d552))
* **board-sync:** P7 代码面主批——直合/重跑判定单源收敛+兜底 tick+护栏 ([#571](https://github.com/hdot123/infraro-core/issues/571)) ([335d277](https://github.com/hdot123/infraro-core/commit/335d277e136c71ae6ef3dfa62424a9432a637dcb))
* **board-sync:** P7 板面批 M4——FD 溯源闸永不自动翻已收口（parse 单源改） ([#580](https://github.com/hdot123/infraro-core/issues/580)) ([7e08af1](https://github.com/hdot123/infraro-core/commit/7e08af12263ba14259a626106db764fa50568c84))
* **board-sync:** P7-M3 rerun 计数读写面错配——读面改 native attempt 单源（上限语义恢复） ([#584](https://github.com/hdot123/infraro-core/issues/584)) ([7765222](https://github.com/hdot123/infraro-core/commit/776522223709d0b8eb7499ce99097cde78a062c8))
* **board-sync:** R2 读面凭证勘误还原 GITHUB_TOKEN——写面 MERGE_TOKEN 显式单源（探针 [#595](https://github.com/hdot123/infraro-core/issues/595) run 42662230926 实证 PAT 无 Checks/Issues 读位） ([#597](https://github.com/hdot123/infraro-core/issues/597)) ([a9f3a49](https://github.com/hdot123/infraro-core/commit/a9f3a491599885c776278fc3bfe9ffe33e2cb621))
* **board-sync:** R2① rerun 步取数面守卫——刹车取数垃圾不进 json 解析+成功 run 双层闸 ([#578](https://github.com/hdot123/infraro-core/issues/578)) ([7b543c2](https://github.com/hdot123/infraro-core/commit/7b543c2762601283c2ce0f1a7ad004efa164ad51))
* **board-sync:** 判定器修复 0 号单补齐 0a/0b/0d——大载荷 JSON 改 mktemp 临时路径传参＋autocard dispatch 改 -f ([#679](https://github.com/hdot123/infraro-core/issues/679)) ([07e5d3b](https://github.com/hdot123/infraro-core/commit/07e5d3bd929ccdb9041de66e16fa04cfebabb298))
* **board-sync:** 判定器修复 A1 单门清单单源化四件（task_id=gh-682-6872982777） ([#683](https://github.com/hdot123/infraro-core/issues/683)) ([7accd7f](https://github.com/hdot123/infraro-core/commit/7accd7facb40d6d70d9198fa2d29f5a490589cdc))
* **board-sync:** 判定器修复 A3 单接力链五件（task_id=gh-680-6872173789） ([#681](https://github.com/hdot123/infraro-core/issues/681)) ([5ba956e](https://github.com/hdot123/infraro-core/commit/5ba956e08c1643bb4f201d06e98460137cacb77b))
* **board-sync:** 直合腿 403 根治——根因修＋四件必做（重试/回退全程化 fail-closed/兜底必达/立卡计数） ([#594](https://github.com/hdot123/infraro-core/issues/594)) ([a6ee9c0](https://github.com/hdot123/infraro-core/commit/a6ee9c0bd775e3121de11355f88e46173582a534))
* **board:** R1 腿板 token 换 BOARD_TOKEN——DISPATCH_TOKEN 无 project scope ([#559](https://github.com/hdot123/infraro-core/issues/559)) ([88bc217](https://github.com/hdot123/infraro-core/commit/88bc2174e21795b612cac858ab12e843d3172cca))
* **board:** R2 gh pr 调用显式 --repo + R2③ 作者同名会签过滤 ([#561](https://github.com/hdot123/infraro-core/issues/561)) ([15286e6](https://github.com/hdot123/infraro-core/commit/15286e6e3837ab456387cdd6d36c8b28b7da4fd1))
* **board:** R2② 活腿收敛为三门绿直合——enable auto-merge 三 token 四轮 403 实证不可达（rm-r4-liveroll） ([#565](https://github.com/hdot123/infraro-core/issues/565)) ([ebb719f](https://github.com/hdot123/infraro-core/commit/ebb719fb2a2c225e1a3e1dfe4e71156570ce92a0))
* **catcher:** 对账红面活跃性守卫＋双闸静默收口——live 轮缺陷④（m3 实弹发现） ([#633](https://github.com/hdot123/infraro-core/issues/633)) ([2b1032d](https://github.com/hdot123/infraro-core/commit/2b1032d69d7ed3a9be8e03b554b35135edd49621))
* **catcher:** 开放卡清单 jq 多字节谓词缺陷修复——审计面 Python 面过滤（m3 实弹发现） ([#625](https://github.com/hdot123/infraro-core/issues/625)) ([6da8cc4](https://github.com/hdot123/infraro-core/commit/6da8cc4420029f3bbddc904fbea3782e4c2982d9))
* **catcher:** 恢复审计事件补 task 上下文＋绿判主线过滤——live 轮缺陷③（m3 实弹发现） ([#627](https://github.com/hdot123/infraro-core/issues/627)) ([ac5cea0](https://github.com/hdot123/infraro-core/commit/ac5cea0d0106a980b0f09b15211267ea0876f97b))
* **ci:** auto-merge pin 重锚 main tip——58081bb 分支独占 commit squash 后不可达致 stale-actions 红帧（run 45936608433 returncode 128）根治＋step6 收档骨架与 R-29(b) 附注落档 ([#871](https://github.com/hdot123/infraro-core/issues/871)) ([e988ba5](https://github.com/hdot123/infraro-core/commit/e988ba5822ae9b24ed15de14f85f0823abdd571f))
* **ci:** evolution-governance.yml governance-check 引用 SHA bump 3695445→87ab0ae（action S2 头注内容同步；契约测试 self_repo_action_refs_content_equivalent 红转绿） ([#703](https://github.com/hdot123/infraro-core/issues/703)) ([7276690](https://github.com/hdot123/infraro-core/commit/72766903a6ca3120e542320b7741da3edfe98d42))
* **ci:** executor Setup BYOM 补 worker-ci-key（x-ci-key 门禁通行证，401 根因——三席取证证实，对齐审查线 droid-review-lead.yml:361） ([#685](https://github.com/hdot123/infraro-core/issues/685)) ([5cb9b05](https://github.com/hdot123/infraro-core/commit/5cb9b0539818d9b6faee96b59acfb4cb2fc2c9fc))
* **ci:** kick 信封抑制收口为默认分支 tip 精确相等 ([#500](https://github.com/hdot123/infraro-core/issues/500)) ([64d3b53](https://github.com/hdot123/infraro-core/commit/64d3b536dc798c6196145137a5ce86dca4baf49b))
* **ci:** kick 脚本 mapfile 换 bash 3.2 等价 read 循环 ([#496](https://github.com/hdot123/infraro-core/issues/496)) ([78348f3](https://github.com/hdot123/infraro-core/commit/78348f3781366c63340b58eab80698566d0d4bbc))
* **ci:** PyPI 发布 twine 直传（方案 B，绕 ARC docker.sock 错位） ([#481](https://github.com/hdot123/infraro-core/issues/481)) ([365e08e](https://github.com/hdot123/infraro-core/commit/365e08e7d1a0b990b3e49f3f699b7572c7edc435))
* **ci:** QG 死锁根治——wr 腿独立 concurrency 组＋判别器逐行 json 解析（step4 ci-repair） ([#828](https://github.com/hdot123/infraro-core/issues/828)) ([441433b](https://github.com/hdot123/infraro-core/commit/441433bda19d6b956aa75418d4f7792f629d3334))
* **ci:** S10 自动解锁 — 质量门 wr 绿后自动 rerun NOT_READY 语义失败 ([#493](https://github.com/hdot123/infraro-core/issues/493)) ([f6491e5](https://github.com/hdot123/infraro-core/commit/f6491e568d5d6fed92c8ee02e07f6586a83c6f74))
* **ci:** 修复单③断言——factory_credits==0 机器校验挂执行 run 收尾（gh-695） ([#696](https://github.com/hdot123/infraro-core/issues/696)) ([01a3590](https://github.com/hdot123/infraro-core/commit/01a3590583ac0e4d30d7ad83f203d67011a7d031))
* **ci:** 刀2-S0 actionlint 钉版对齐 1.7.12→1.7.11（M-TIERS G8 前半） ([#669](https://github.com/hdot123/infraro-core/issues/669)) ([95f2bfb](https://github.com/hdot123/infraro-core/commit/95f2bfbcddde69747903dbb7f481accfe637968a))
* **ci:** 执行腿 droid exec 补 -m "$BYOM_MODEL" 模型接线（[#670](https://github.com/hdot123/infraro-core/issues/670)） ([#671](https://github.com/hdot123/infraro-core/issues/671)) ([0a4cc42](https://github.com/hdot123/infraro-core/commit/0a4cc42d993b5c37c404e341817bae2041f482ff))
* **ci:** 清理 caller 钉版前移至 [#482](https://github.com/hdot123/infraro-core/issues/482)，retired 名单进执行路径 ([#483](https://github.com/hdot123/infraro-core/issues/483)) ([7c11f0b](https://github.com/hdot123/infraro-core/commit/7c11f0b7c9480672f390065a80005c66d993e021))
* **ci:** 清理 caller 钉版前移至 [#484](https://github.com/hdot123/infraro-core/issues/484)，第二批 retired 名单进执行路径 ([#485](https://github.com/hdot123/infraro-core/issues/485)) ([5d4df14](https://github.com/hdot123/infraro-core/commit/5d4df14ed1654424890e8adbccdab1a38a3916ff))
* **ci:** 第一刀 — 摘 PR 触发 / concurrency 分桶 / cancelled 自愈 ([#489](https://github.com/hdot123/infraro-core/issues/489)) ([ad53c5c](https://github.com/hdot123/infraro-core/commit/ad53c5c375f59ac615faa79bc0896601f40d3b8a))
* **ci:** 第二刀 — kick 放宽事件 / jq 管道 / check-run 反查 ([#490](https://github.com/hdot123/infraro-core/issues/490)) ([eb9f91e](https://github.com/hdot123/infraro-core/commit/eb9f91ecad57c5c4833ab0ee9c57a8f05629d97f))
* **cleanup:** branch-cleanup pin 重锚 main tip（G-1 尾段） ([#939](https://github.com/hdot123/infraro-core/issues/939)) ([71b4f47](https://github.com/hdot123/infraro-core/commit/71b4f474c90c4e318c378d0d6e5a6a5c883c19e5))
* **dar:** B1 Install 步 fallback 探测回填＋双候选缓存格式锁＋锚重锚 ([#926](https://github.com/hdot123/infraro-core/issues/926)) ([b89d5d2](https://github.com/hdot123/infraro-core/commit/b89d5d23eeb6d18bf2b55a1de1a77c2682cb0a6a))
* **engine:** 刀3-M1 L0 噪音判定目录段成员匹配+stderr 剔除披露（[#719](https://github.com/hdot123/infraro-core/issues/719)） ([#720](https://github.com/hdot123/infraro-core/issues/720)) ([9bf80f7](https://github.com/hdot123/infraro-core/commit/9bf80f7f55ee4f84a653191f3927ef524601d69f))
* **evolution:** 满帽闸搬家到 Issue→PR + 空位放行 ([#487](https://github.com/hdot123/infraro-core/issues/487)) ([8583c9c](https://github.com/hdot123/infraro-core/commit/8583c9ce51c6200de894f94f7103e6ff96a44242))
* **executor:** P8-M2 铸造腿 env 死线修复——Release 步 DISPATCH_TOKEN 在位+铸造 fail-closed ([#579](https://github.com/hdot123/infraro-core/issues/579)) ([0a888ad](https://github.com/hdot123/infraro-core/commit/0a888add4903ecbc6dd6c5764dd897134b3a2565))
* **frontdoor:** PR 标记读取源修正——评论 REST API 无 pull_request 键，改事件上下文注入（task_id=frontdoor-knife06） ([#537](https://github.com/hdot123/infraro-core/issues/537)) ([e9c240a](https://github.com/hdot123/infraro-core/commit/e9c240a41a18d787e02c32c17a7eacccb98736a9))
* **frontdoor:** PR 评论拒收分支生产可达——G3 输入补传 PR 标记+契约测试接线级+role 一期 developer-only ([#535](https://github.com/hdot123/infraro-core/issues/535)) ([d44bfb5](https://github.com/hdot123/infraro-core/commit/d44bfb50eaf07aeaab3b4f6eb1aaa842bcc8ef56))
* **gov:** G-1 尾段重锚 governance-check pin 至 main tip ([#943](https://github.com/hdot123/infraro-core/issues/943) squash 后) ([#953](https://github.com/hdot123/infraro-core/issues/953)) ([d5780eb](https://github.com/hdot123/infraro-core/commit/d5780ebee941f2bd092dde5569c28f1b13198104))
* **gov:** G06_PROBE 桩运行台账行勘误（append-only dated 追加，scrutiny r1 阻断项） ([#955](https://github.com/hdot123/infraro-core/issues/955)) ([d7b293a](https://github.com/hdot123/infraro-core/commit/d7b293a1262789a1faaf72540ce0879962c123c9))
* **guards:** 等价普查批1低危修＋批2守卫硬化——注释对齐/URL版本对齐/download-artifact统一/双帧守卫三扩展 ([#705](https://github.com/hdot123/infraro-core/issues/705)) ([7fe49b0](https://github.com/hdot123/infraro-core/commit/7fe49b0db17b3017cd7a123852625462c1bfe3ed))
* **guards:** 等价普查批3批4——模板 pin bump 四处＋守卫模板面 warning→fail＋T1-01 探针 uses 型追入验证 ([#706](https://github.com/hdot123/infraro-core/issues/706)) ([2ba8cfa](https://github.com/hdot123/infraro-core/commit/2ba8cfa64eaddc59de85a6233df7f5cd811ddb29))
* **judge:** 判定器修复 A2 单——判官活性观测链三件（L3D3/L3D4/L3D6，gh-684-6876825956） ([#686](https://github.com/hdot123/infraro-core/issues/686)) ([165591f](https://github.com/hdot123/infraro-core/commit/165591fd802953d33bb2091004bc6fa0e91b8b4b))
* **judge:** 判定器修复 A2F 补充单——detect 关闭腿三缺陷点修复（gh-687-6878019784） ([#688](https://github.com/hdot123/infraro-core/issues/688)) ([a618507](https://github.com/hdot123/infraro-core/commit/a61850767c2e951d6078ec78354fd1b9a8f7a804))
* **m2:** 升级机制生产接线收口——四子缺陷＋三 ride-along（VAL-M3-004） ([#611](https://github.com/hdot123/infraro-core/issues/611)) ([98652c5](https://github.com/hdot123/infraro-core/commit/98652c5258eb67a86b3c6fda705bc74e107722e8))
* **m2:** 审计面 existing_issue 补 labels 供给——已升级卡审计轮不再重复 @ ([#613](https://github.com/hdot123/infraro-core/issues/613)) ([3870e9c](https://github.com/hdot123/infraro-core/commit/3870e9c4b754ac92b7e3058218467461c3faba21))
* **merge:** append_frame 重建保留台账块后内容（MERGE-1 后缀丢失回归修复） ([#906](https://github.com/hdot123/infraro-core/issues/906)) ([0e731dd](https://github.com/hdot123/infraro-core/commit/0e731dd66d15cdb0825b685b6213291258661f9f))
* **merge:** lead 审查修复批——舰队扫描 limit、stuck-green 谓词收紧与预算计数 ([#528](https://github.com/hdot123/infraro-core/issues/528)) ([4868daa](https://github.com/hdot123/infraro-core/commit/4868daa662df0a83247ac9e058af7e52d14dd848))
* **obs:** pyproject 值交接去求值面（OBS-1 注入负例）＋ci_health 负路径输出同构（OBS-2） ([#904](https://github.com/hdot123/infraro-core/issues/904)) ([d99b3f9](https://github.com/hdot123/infraro-core/commit/d99b3f92b1cf1c9c377e9c35cdfc03fb2edb4418))
* **pins:** governance-check 自仓 pin 重锚 main tip 476f3ed——15de005 分支独占 commit squash 后不可达致 stale-actions 红帧（run 45986396707 returncode 128）根治＋模板 pin 同锚（[#871](https://github.com/hdot123/infraro-core/issues/871) 两段式先例收尾） ([#876](https://github.com/hdot123/infraro-core/issues/876)) ([5c5cf82](https://github.com/hdot123/infraro-core/commit/5c5cf82997ffe9c79f6cf5ea6e2ea7afc59afa23))
* **qg:** judge lane 探测前缀匹配，容忍 --pr 行尾附加字段（f6b） ([#817](https://github.com/hdot123/infraro-core/issues/817)) ([de698c1](https://github.com/hdot123/infraro-core/commit/de698c1a1855a27c7fb36e3f0416c3640b3d489e))
* **qg:** RUL-P8-QG1 F0 判定腿超时窗 10→15——NOT_READY 判词落地余量（接头病 v4 F0-only） ([#960](https://github.com/hdot123/infraro-core/issues/960)) ([947906d](https://github.com/hdot123/infraro-core/commit/947906dabbdbd3c08d46d790e511f31f3c1c3b0d))
* **qg:** wr 腿 lane 供给网门放宽至 workflow_run 上游 pull_request 语境（f6c） ([#820](https://github.com/hdot123/infraro-core/issues/820)) ([f2b64ae](https://github.com/hdot123/infraro-core/commit/f2b64ae257a6f3a1d3ce159661d2bcf12799a2bc))
* **redfix-m3:** receiver 快照密钥真掩码＋登记册暴露口径如实改写（m3 scrutiny round1 blocking 修复） ([#637](https://github.com/hdot123/infraro-core/issues/637)) ([4d548f0](https://github.com/hdot123/infraro-core/commit/4d548f0cff3bcc0192faf7f53cecab22d52a8228))
* **review:** 班长管线 final blocking 修复批（12 条 override 清单处置 + 备料实弹双杀修复） ([#512](https://github.com/hdot123/infraro-core/issues/512)) ([211261f](https://github.com/hdot123/infraro-core/commit/211261fe454d1bf8ed1580c6ee2b4e0e3c8493ae))
* **spec:** 批量指纹头行判定守卫（SPEC-1 gitlink/带空格 missing 未捕获异常修复） ([#907](https://github.com/hdot123/infraro-core/issues/907)) ([21e6ffa](https://github.com/hdot123/infraro-core/commit/21e6ffa0580c19c8342658ece74d23c55c0147f7))
* **test:** SHA pin 等价测试双参照系——HEAD 帧拦 PR 自改不 bump（[#702](https://github.com/hdot123/infraro-core/issues/702) 假绿根因焊死） ([#704](https://github.com/hdot123/infraro-core/issues/704)) ([51c1e9c](https://github.com/hdot123/infraro-core/commit/51c1e9c4fd28bee25a19372044aac7890e051d32))
* **tests:** shell 契约测试内嵌 helper 去重，消 CODE_HYGIENE_DUPLICATE_BLOCK（INFRA-1533） ([#499](https://github.com/hdot123/infraro-core/issues/499)) ([29fbb33](https://github.com/hdot123/infraro-core/commit/29fbb33ee151d3a9791505c8368ae03336fc940c))
* **tests:** 真树变更互斥锁单源化——快照口径入族根除 verify roundtrip 竞态红（run 45087850044） ([#832](https://github.com/hdot123/infraro-core/issues/832)) ([041181f](https://github.com/hdot123/infraro-core/commit/041181f48396f9d20e775c6b9e64b6c47697840b))
* **wall:** adversarial 两轮异构复核收口——符号捕获/事件/uses/changeset 五族修正＋24 判例常驻（step4-f4） ([#833](https://github.com/hdot123/infraro-core/issues/833)) ([8147cea](https://github.com/hdot123/infraro-core/commit/8147cea7d0759f85a5c94833831315a1e99f2843))
* **wall:** M2 红链事故根治——死 pin 重锚＋缝计数锁动态化＋54 号件事故报告落档（step5-m2-red-incident-rca） ([#852](https://github.com/hdot123/infraro-core/issues/852)) ([5e5ae87](https://github.com/hdot123/infraro-core/commit/5e5ae8725d04678efd0ce234b50ecb385d512571))
* **wall:** scrutiny r1 四项收拢——多行 flow 名单执法＋impact 四面推导＋符号捕获假绿收口＋三合一闭环留证 ([#831](https://github.com/hdot123/infraro-core/issues/831)) ([0eb367d](https://github.com/hdot123/infraro-core/commit/0eb367d42327cf46512eb8a681354be35e6cb600))
* **wall:** ut r4 收口——--impact 事件载体消费方真监听解析＋对照表机械生成闭环 ([#840](https://github.com/hdot123/infraro-core/issues/840)) ([acc3dd2](https://github.com/hdot123/infraro-core/commit/acc3dd2e258c0461673faa64a6253745a0f945fe))
* **workflow:** P8 批1 执行链六件——H1/M1/M2/M3/M5/M24 执行链加固 ([#572](https://github.com/hdot123/infraro-core/issues/572)) ([3e9285a](https://github.com/hdot123/infraro-core/commit/3e9285ae213461d9bf9645f46781ad26aec1ca90))
* **刀9-②r1:** M-OBS 修复单——月档拉取窗口接通＋8/9 日八进制崩溃修复＋t4 25 仓采样面保真 (gh-773-7014451888) ([#774](https://github.com/hdot123/infraro-core/issues/774)) ([24511bf](https://github.com/hdot123/infraro-core/commit/24511bfe250b289c4a50f56976b59ec006c9877f))
* **刀9-③预案B:** S3 锁语义每消费者完成记录＋有界重试＋DROID_EXIT 逐轮重置＋T5 红先矩阵 ([#777](https://github.com/hdot123/infraro-core/issues/777)) ([28d3b56](https://github.com/hdot123/infraro-core/commit/28d3b567fd1783aefb61abe47e32758467664fd6))
* **管线解红:** autocard 滑窗锚可注入＋pip-audit XDG 缓存重定向 ([#786](https://github.com/hdot123/infraro-core/issues/786)) ([2b5de8f](https://github.com/hdot123/infraro-core/commit/2b5de8f35abbaf509716cdbd45faf2dd20e7abb8))


### Performance Improvements

* **cap:** M2 CAP-F-C02/C05 BEV-05 屋内谓词单次化（裁定 RUL-P7-B2） ([#950](https://github.com/hdot123/infraro-core/issues/950)) ([9b1f239](https://github.com/hdot123/infraro-core/commit/9b1f239865ff56e8b2bac5685c931c94bb37c635))
* **catch:** MERGE-F-19/F-20 恢复审计预聚合＋红 run 日志并发预取 ([#936](https://github.com/hdot123/infraro-core/issues/936)) ([9f8729c](https://github.com/hdot123/infraro-core/commit/9f8729cf861fc8f5b470bf652ec805d27527dea9))
* **ci:** M2 BL-UTR1-2 main push 封印 verify 门（裁定 RUL-P7-E1） ([#952](https://github.com/hdot123/infraro-core/issues/952)) ([7832102](https://github.com/hdot123/infraro-core/commit/783210277006402cf22bb53512fb7f4b46cba00f))
* **dar/prep:** DAR-F-08/15/16＋PREP-F-21 lead 引擎备料面收敛（F-09 施工前裁定回滚见账） ([#923](https://github.com/hdot123/infraro-core/issues/923)) ([5bafa96](https://github.com/hdot123/infraro-core/commit/5bafa961ed6a92e9aa82890df7c9d7db5475ffa9))
* **dar/rel:** M2 A包 DAR-F-01/02 + REL-F-01/02（裁定 RUL-P7-A1/A2） ([#944](https://github.com/hdot123/infraro-core/issues/944)) ([b72c09b](https://github.com/hdot123/infraro-core/commit/b72c09b97360553a63b8dc06ae4f02ffa06c8cba))
* **dar:** DAR-F-03/04 turns 增量复用＋awk 游程扫描程序体同文件函数化 ([#911](https://github.com/hdot123/infraro-core/issues/911)) ([ffd405f](https://github.com/hdot123/infraro-core/commit/ffd405f161b4f5f637c2b5f0428403d6fd951696))
* **dar:** DAR-F-05 recover 候选命中路径三次 jq 全量解析收敛到 2 次 ([#912](https://github.com/hdot123/infraro-core/issues/912)) ([f83a404](https://github.com/hdot123/infraro-core/commit/f83a404fa7a25efb3977dc034cd4a05dadba4861))
* **dar:** DAR-F-07 修复成功后解析结果随修直接返回（重复解析消除） ([#913](https://github.com/hdot123/infraro-core/issues/913)) ([094179d](https://github.com/hdot123/infraro-core/commit/094179dda3c08823a176824457cb7af45295e2a9))
* **dar:** DAR-F-10 REDACT_HELPER_PATH 死键清零 ([#914](https://github.com/hdot123/infraro-core/issues/914)) ([94f038c](https://github.com/hdot123/infraro-core/commit/94f038c87d84b5e0497ec3666c99fc75ad9fa330))
* **dar:** M2 BEV-07 字节等两族单源化（裁定 RUL-P7-B3） ([#951](https://github.com/hdot123/infraro-core/issues/951)) ([d97cd04](https://github.com/hdot123/infraro-core/commit/d97cd044f28ebb195f57aab5851771e20848acbe))
* **evo:** M-EVO 第一批 5 项施工（F-08/F-09/F-12/F-16/F-17） ([#902](https://github.com/hdot123/infraro-core/issues/902)) ([c06859a](https://github.com/hdot123/infraro-core/commit/c06859acc9089df78b0e6df53a840e08f0d59479))
* **evo:** M-EVO 第三批 live 消费面 gh/Linear 批量 API 收敛（F-01..07/14/19/20 十项） ([#928](https://github.com/hdot123/infraro-core/issues/928)) ([bafb11f](https://github.com/hdot123/infraro-core/commit/bafb11fb0771f9f6c35a25dad206fd142084352d))
* **evo:** M2 A包 EVO 形态族 F-10/11/13/15 收敛（单读/单次解析/直传 argv） ([#941](https://github.com/hdot123/infraro-core/issues/941)) ([a5057a3](https://github.com/hdot123/infraro-core/commit/a5057a317b469c8d603725048f28e2712641e99e))
* **evo:** M2 EVO-F-18 BEV-01 屋内 per-tick 验链备忘（裁定 RUL-P7-B1） ([#948](https://github.com/hdot123/infraro-core/issues/948)) ([c0420a1](https://github.com/hdot123/infraro-core/commit/c0420a18f318a13f1615aacd873693bf595a7bd3))
* **gov/qg/tiers:** M2 A包 G01/G03/G07/Q06/T09（裁定 RUL-P7-A1） ([#943](https://github.com/hdot123/infraro-core/issues/943)) ([f61346c](https://github.com/hdot123/infraro-core/commit/f61346c47dc7e0356d17437c221e1e05c135c07d))
* **gov:** M2 GOV-F-G02 BEV-04 屋内不可达分支收敛（裁定 RUL-P7-B2） ([#949](https://github.com/hdot123/infraro-core/issues/949)) ([634c905](https://github.com/hdot123/infraro-core/commit/634c9051d7d9dc3da321c9997f7b90f72f23ef7c))
* **heal:** HEAL-F-01/02/07/08 看护面子进程与 GET 收敛（护栏与降级语义逐段保留） ([#924](https://github.com/hdot123/infraro-core/issues/924)) ([b75aedb](https://github.com/hdot123/infraro-core/commit/b75aedb518737181ef2df9dbeb7a4d79ca3cc576))
* **hook:** M-HOOK 第一批 11 项——前门脚本进程内收敛批（F-10..F-24 屋内面） ([#903](https://github.com/hdot123/infraro-core/issues/903)) ([a824f2a](https://github.com/hdot123/infraro-core/commit/a824f2a28a16e3aaa83a553e027a7d42aac4302a))
* **hook:** M-HOOK 第三批 A 组——对账主循环单解释器预取收敛（F-01/03/04/06） ([#929](https://github.com/hdot123/infraro-core/issues/929)) ([fd4ecba](https://github.com/hdot123/infraro-core/commit/fd4ecbaab39223d1d1e01dce0cf84336a45c84ff))
* **hook:** M-HOOK 第三批 B 组——单卡生命周期单解释器收敛（F-07/09） ([#930](https://github.com/hdot123/infraro-core/issues/930)) ([83259a0](https://github.com/hdot123/infraro-core/commit/83259a07cff7bfa30b640e8e7a25e241749e5bcc))
* **hook:** M-HOOK 第三批 C 组——lib 面进程收敛（F-08/18/20） ([#931](https://github.com/hdot123/infraro-core/issues/931)) ([dcba42c](https://github.com/hdot123/infraro-core/commit/dcba42ca47c9d403d32739dcfe3572a1e92bf1ee))
* **hook:** M-HOOK 第三批 D 组——锚点提取进程内化（F-23） ([#932](https://github.com/hdot123/infraro-core/issues/932)) ([947dc61](https://github.com/hdot123/infraro-core/commit/947dc619fe0ac2d432c49c4b5901fc8f804251b2))
* **live:** M2 A包 CAP-C06/PUB-F-05/QG-Q02/GOV-G06（裁定 RUL-P7-A2） ([#946](https://github.com/hdot123/infraro-core/issues/946)) ([1bdd840](https://github.com/hdot123/infraro-core/commit/1bdd8403f6b3cf13ce8f3a09d72404ff39895d9a))
* **merge/cleanup:** MERGE-F-13/F-15 分支清扫取数并发预取＋Linear 镜像并单 ([#934](https://github.com/hdot123/infraro-core/issues/934)) ([b09c421](https://github.com/hdot123/infraro-core/commit/b09c421505e21b8c162ec61887a45da63a7a9a66))
* **merge/qg:** MERGE-F-01/F-10 同 job 供给单拉＋板读快照收敛＋QG-F-Q03 RESULT_JSON 单次解析 ([#921](https://github.com/hdot123/infraro-core/issues/921)) ([882895f](https://github.com/hdot123/infraro-core/commit/882895f4adedcbbaf6ea38ec7dae1e12fdf3858b))
* **merge:** auto-merge action check-runs 拉取 2→1（F-16 单次落盘双消费） ([#898](https://github.com/hdot123/infraro-core/issues/898)) ([da6dd9a](https://github.com/hdot123/infraro-core/commit/da6dd9a89c5682274c4b0fa55442ab1b6f0d4693))
* **merge:** exception-catcher 升级窗单层化＋台账追帧单遍解析（MERGE-F-22/F-23） ([#900](https://github.com/hdot123/infraro-core/issues/900)) ([5382fa2](https://github.com/hdot123/infraro-core/commit/5382fa27eb5967b06f71c34010b068738e7adeac))
* **merge:** MERGE-F-02/F-03/F-08 board-sync live 检测面 per-PR 串行 REST 循环并发化＋关单腿取数收敛 ([#935](https://github.com/hdot123/infraro-core/issues/935)) ([98192c7](https://github.com/hdot123/infraro-core/commit/98192c7a2770a9a1e498c57d794a59945b0f9dd5))
* **merge:** MERGE-F-05/F-09 双触发面判定管道单源抽体＋双归因环预聚合（裁定 RUL-P8-C） ([#958](https://github.com/hdot123/infraro-core/issues/958)) ([08c8e8a](https://github.com/hdot123/infraro-core/commit/08c8e8a79de59e0791208597d7777d3129044c3c))
* **merge:** MERGE-F-12 enrich_board 逐卡串行 view 扇出并发预取（同输入帧 T0/T1 对照在账） ([#933](https://github.com/hdot123/infraro-core/issues/933)) ([6b42c12](https://github.com/hdot123/infraro-core/commit/6b42c129fdd3daa7bccdc975ddd9218686d68e8f))
* **merge:** R2② 判门腿单遍化（F-04 latest 2→1＋F-06 GAP 死分支清零） ([#897](https://github.com/hdot123/infraro-core/issues/897)) ([b66cac1](https://github.com/hdot123/infraro-core/commit/b66cac1e47a983b46959519c5d125cb8666e0ccf))
* **merge:** triage 类别→动作映射单源化（F-18 action_for 单源＋三载体同批同步） ([#899](https://github.com/hdot123/infraro-core/issues/899)) ([3e5d9d9](https://github.com/hdot123/infraro-core/commit/3e5d9d90035a76d7ee841e163f88ff60ea4cb091))
* **obs:** OBS-F-01 /timing 抓取仓内 worker 池并发＋SEQ 重组保行序（裁定 RUL-P8-C） ([#959](https://github.com/hdot123/infraro-core/issues/959)) ([14b864a](https://github.com/hdot123/infraro-core/commit/14b864a084959e62c9d7867ac932f9eadfced168))
* **obs:** workdir 计量单次遍历双口径（F-04 du 两次全扫→一次） ([#896](https://github.com/hdot123/infraro-core/issues/896)) ([d88257f](https://github.com/hdot123/infraro-core/commit/d88257f24f3cf4684a3685ce1fb69f85ef7d6392))
* **obs:** 健康脚本进程内收敛批（F-02 单次解析 12→2 子进程＋F-03 单次解析双字段） ([#895](https://github.com/hdot123/infraro-core/issues/895)) ([0af15f3](https://github.com/hdot123/infraro-core/commit/0af15f3b96bb5b0c1b0bcc55bdc4c00114379ec3))
* **prep:** PREP-F-18/19 跨度扫描二分收敛＋加行号集单次推导传递 ([#915](https://github.com/hdot123/infraro-core/issues/915)) ([b01c40e](https://github.com/hdot123/infraro-core/commit/b01c40e63d94a17f03b213761da974a9c76fe519))
* **pub:** PUB-F-07 provenance 门逐候选反查 break 化 ([#909](https://github.com/hdot123/infraro-core/issues/909)) ([0f29e72](https://github.com/hdot123/infraro-core/commit/0f29e72e41fae8f5b356d6717ebbd267f2d1199e))
* **qg:** QG-F-Q01 cheap-gates 轮询每轮 gh api 2→1（payload 单份落盘双 gate 消费） ([#922](https://github.com/hdot123/infraro-core/issues/922)) ([26cd60b](https://github.com/hdot123/infraro-core/commit/26cd60b0667fe2080a3fc503410982f22d2cf254))
* **qg:** QG-F-Q04 gate3 排除集前置＋QG-F-Q05 登记表单次读取与解析器单源 ([#916](https://github.com/hdot123/infraro-core/issues/916)) ([47f9052](https://github.com/hdot123/infraro-core/commit/47f9052f2bb98ab05d6e1c2fb91b24d34359bc66))
* **rpack:** M2 A包 RPACK F-02/05/14/15（裁定 RUL-P7-A1） ([#942](https://github.com/hdot123/infraro-core/issues/942)) ([c47c4b5](https://github.com/hdot123/infraro-core/commit/c47c4b54d3b6168fccce1b78f55c1e65b0878aff))
* **rpack:** M2 A包 RPACK-F-12/13/18（裁定 RUL-P7-A2/A1） ([#945](https://github.com/hdot123/infraro-core/issues/945)) ([1f4b854](https://github.com/hdot123/infraro-core/commit/1f4b8548b4139ce7be937b2ea30d9c342e5361c1))
* **rpack:** memory 包进程内收敛批（F-01 单次读＋F-04 循环内 parse 清零＋F-06/F-09 模式预编译） ([#894](https://github.com/hdot123/infraro-core/issues/894)) ([e0cb89e](https://github.com/hdot123/infraro-core/commit/e0cb89ef4af553fac40ac2e70a50a616af7b541d))
* **rpack:** RPACK-F-07 跨签名层 ownership.toml 解析收敛（裁定 RUL-P8-C） ([#956](https://github.com/hdot123/infraro-core/issues/956)) ([7a4ad92](https://github.com/hdot123/infraro-core/commit/7a4ad92e783d7e35b821bad7f407ea4a4f8e322b))
* **rpack:** RPACK-F-17 共享 list 序敏感面签名重构（裁定 RUL-P8-C） ([#957](https://github.com/hdot123/infraro-core/issues/957)) ([745c72d](https://github.com/hdot123/infraro-core/commit/745c72d2a380700cd58f3a941d63450531444e0e))
* **spec:** M2 BEV-03 SPEC-F-09/11 --impact 单次运行 memo（裁定 RUL-P7-B1） ([#947](https://github.com/hdot123/infraro-core/issues/947)) ([2de6fb7](https://github.com/hdot123/infraro-core/commit/2de6fb718ad44d188cafbfee163ea0d36e2ba49c))
* **spec:** 指纹工具进程内收敛批（F-04 平铺表复用＋F-12 cat-file 批量化） ([#893](https://github.com/hdot123/infraro-core/issues/893)) ([cc0528f](https://github.com/hdot123/infraro-core/commit/cc0528fa655f8f0085326ba3343146a081a7bf2d))
* **spec:** 模块墙守卫进程内收敛批（F-01/02/03/05/06/07/08 七项） ([#892](https://github.com/hdot123/infraro-core/issues/892)) ([8137731](https://github.com/hdot123/infraro-core/commit/8137731a745b9061a02e1dc3e00086ae78ab3664))
* **tiers:** TIERS-F-T02/T05 同守卫双跑收敛＋nightly checkout 浅化 ([#920](https://github.com/hdot123/infraro-core/issues/920)) ([490c21c](https://github.com/hdot123/infraro-core/commit/490c21cfd54bdd922a7576f763500dcc8451f384))
* **tiers:** TIERS-F-T04 setup-venv pip 缓存 layer 化 ([#919](https://github.com/hdot123/infraro-core/issues/919)) ([0d781c4](https://github.com/hdot123/infraro-core/commit/0d781c41dfa303d6d94453a53af4d38015c44391))
* **tiers:** TIERS-F-T07 单次取样共享＋F-T08 _read memo＋F-T10 lru_cache ([#917](https://github.com/hdot123/infraro-core/issues/917)) ([5080ef7](https://github.com/hdot123/infraro-core/commit/5080ef7031e98a71438c847dd820b3d44e8dbec9))


### Documentation

* **a0:** 收档规矩 v1 真身落仓 library/（刀前修复·件5） ([#656](https://github.com/hdot123/infraro-core/issues/656)) ([26300a6](https://github.com/hdot123/infraro-core/commit/26300a66e87d31abc0eec6c4e93277de90988249))
* **a2:** 验签密钥分离验收实证汇编——三面密钥源切换＋正常链通＋旧钥直派被拒双 run 实证（件3 收口） ([#654](https://github.com/hdot123/infraro-core/issues/654)) ([7418bb9](https://github.com/hdot123/infraro-core/commit/7418bb97468a73dcc8c14d59f35c5c9191632d43))
* **board:** R1 腿 token 注释口径修正——BOARD_TOKEN（[#559](https://github.com/hdot123/infraro-core/issues/559) 换源注释未跟） ([#562](https://github.com/hdot123/infraro-core/issues/562)) ([bdaa805](https://github.com/hdot123/infraro-core/commit/bdaa80566113a5e80d8fab7daf5e5a30c3d3857a))
* **board:** R2② 权限注释 --auto 旧表述换 squash 直合定版口径——[#565](https://github.com/hdot123/infraro-core/issues/565) 定版后 yml:76 注释未跟（rm-r4-liveroll） ([#569](https://github.com/hdot123/infraro-core/issues/569)) ([fb4e505](https://github.com/hdot123/infraro-core/commit/fb4e505833f48d6b97a1f31fb8d9cab8a5d6e039))
* **board:** 头部定位注释补 R2② 凭证口径与 R2③ 作者过滤行为 ([#563](https://github.com/hdot123/infraro-core/issues/563)) ([5ef257a](https://github.com/hdot123/infraro-core/commit/5ef257a1a43ac95c38519a5ae92a279f234fb919))
* **board:** 权限面注释补 R2② MERGE_TOKEN=BOARD_TOKEN 三轮 403 实证锚（rm-r4-liveroll） ([#564](https://github.com/hdot123/infraro-core/issues/564)) ([55dfb67](https://github.com/hdot123/infraro-core/commit/55dfb6783afc6ccc39d9eee5c37a9132d84aba22))
* **board:** 板面归位全板分类清单——111 行逐行类别与处置建议（刀前修复·件6a） ([#657](https://github.com/hdot123/infraro-core/issues/657)) ([b74f769](https://github.com/hdot123/infraro-core/commit/b74f769e9ac0fc04d71f245747ad4b065c952689))
* **c2:** board-sync 事件腿直合失败定性报告——[#612](https://github.com/hdot123/infraro-core/issues/612)/[#639](https://github.com/hdot123/infraro-core/issues/639) 双帧定谳+T2 判定（件4） ([#655](https://github.com/hdot123/infraro-core/issues/655)) ([23e556c](https://github.com/hdot123/infraro-core/commit/23e556cd4882d1f332478ed7bb8c69c0303680fb))
* **closeout:** 件6b板面归位回执＋件7收档包三件套——112行基线·75 mutations·37行终态·回执逐件＋普查＋去向 ([#659](https://github.com/hdot123/infraro-core/issues/659)) ([0d42168](https://github.com/hdot123/infraro-core/commit/0d421685430f5bf6ddad264307e91135d7ef2695))
* **closeout:** 刀1 收档件——终态核验+三锚复核+四件握手对账+收档包三件 ([#667](https://github.com/hdot123/infraro-core/issues/667)) ([d7e6f85](https://github.com/hdot123/infraro-core/commit/d7e6f853cdc99daf64e70a5c8bd9666564e851bb))
* **closeout:** 收档包 v1 首次执行样例——清理单收口三件齐（回执＋普查＋逐项去向＋双向对平） ([#644](https://github.com/hdot123/infraro-core/issues/644)) ([1a4a548](https://github.com/hdot123/infraro-core/commit/1a4a548dd57a3c5becce200d88ab79f14ec22f8b))
* **closeout:** 收档清理单仓侧落档——登记册裁定销项＋口径勘误＋卫生卡收敛档 ([#640](https://github.com/hdot123/infraro-core/issues/640)) ([25caf47](https://github.com/hdot123/infraro-core/commit/25caf47ed5e30fcb507c8e4952916682a854c08e))
* **errata:** 扫描报告 workflow 计数勘误——29→28 tracked（初稿 28→27 误记） ([#643](https://github.com/hdot123/infraro-core/issues/643)) ([77dee12](https://github.com/hdot123/infraro-core/commit/77dee12f44528ca0e6ee1f6ad789401999887953))
* **evidence:** 05 号件日期笔误更正（closedAt 补月份 2026-11-27T17:21:09Z） ([#886](https://github.com/hdot123/infraro-core/issues/886)) ([9d468cb](https://github.com/hdot123/infraro-core/commit/9d468cb543d65b9a5eb16ee4587da30ba6138553))
* **evidence:** F5 收档包——七类探针全矩阵复跑＋合入链证据＋交付物①③⑤⑥（step4-f5） ([#835](https://github.com/hdot123/infraro-core/issues/835)) ([ab8ea5a](https://github.com/hdot123/infraro-core/commit/ab8ea5a7dd1494287a43bc87c83611628e45ffa8))
* **evidence:** H1 三单验活 1/3 留痕 probe-1（[#602](https://github.com/hdot123/infraro-core/issues/602)） ([#603](https://github.com/hdot123/infraro-core/issues/603)) ([dff6382](https://github.com/hdot123/infraro-core/commit/dff63825d488fb967736fc7f0d9d6e363405b7fd))
* **evidence:** H1 三单验活 3/3 留痕 probe-3.md（[#602](https://github.com/hdot123/infraro-core/issues/602)） ([#604](https://github.com/hdot123/infraro-core/issues/604)) ([3bdc79e](https://github.com/hdot123/infraro-core/commit/3bdc79e92dcd2ca4f9e5d2530a6b2c6d051b9b5a))
* **evidence:** H1 验活回执——对象在＋三单全链零丢失（VAL-H1-101） ([#606](https://github.com/hdot123/infraro-core/issues/606)) ([c4198fe](https://github.com/hdot123/infraro-core/commit/c4198fe6db222e22ff885471aa3218e4339f0c28))
* **evidence:** m2 scrutiny r1 收口——diff 归类对平机械真值＋pyproject 零 diff 虚假声明消除（step4-f5-r1fix） ([#837](https://github.com/hdot123/infraro-core/issues/837)) ([f59b048](https://github.com/hdot123/infraro-core/commit/f59b0482963b4796a6c3648650d3d01968b55a26))
* **evidence:** m2 ut r1 收口——对照表九计数格对平登记真源＋crosscheck 扩样 16 判据＋锚前移（step4-ut-crosswalk-fix） ([#838](https://github.com/hdot123/infraro-core/issues/838)) ([0be7965](https://github.com/hdot123/infraro-core/commit/0be7965139fe2dd6fe69a68578e75a5ff7b2c4a0))
* **evidence:** m2 链收口记录——[#846](https://github.com/hdot123/infraro-core/issues/846)-849 superseded 关闭＋分支处置＋合并后复核（step5-m2-droid-review-call-surface 收尾） ([#851](https://github.com/hdot123/infraro-core/issues/851)) ([cd9371d](https://github.com/hdot123/infraro-core/commit/cd9371d4589286b04f412ba7b87207e633aaa87c))
* **evidence:** M3 收尾验证证据补档——旧入口退役无绕墙逐项探针 70-80 号件＋index 入册（step5-m3-retired-entry-no-bypass a27362e 增量） ([#858](https://github.com/hdot123/infraro-core/issues/858)) ([e19767d](https://github.com/hdot123/infraro-core/commit/e19767d8d572e2e82811fe3f07dc81f2f53cb1e8))
* **evidence:** M3-R2-B1 无绕墙证据集成终态重导——81-86 号件（tree=e19767d）＋70-80 dated note ([#859](https://github.com/hdot123/infraro-core/issues/859)) ([d69469e](https://github.com/hdot123/infraro-core/commit/d69469e5b80e6223c03bf86257f6dcd130c856ad))
* **evidence:** M4 固定提交锚合并帧回填——[#865](https://github.com/hdot123/infraro-core/issues/865) squash id f30857a 写入 00-index 与 01 号件，VAL-M4-008/G 行三态归位已验证（step5-m4-anchor-backfill） ([#866](https://github.com/hdot123/infraro-core/issues/866)) ([c8995ce](https://github.com/hdot123/infraro-core/commit/c8995cea613e709fc0c961b629211cf66db14486))
* **evidence:** M4 收档包——A-G 三态对账＋风险清单＋台账闭环＋m-b3 归档（step5-m4-closeout-pack） ([#865](https://github.com/hdot123/infraro-core/issues/865)) ([f30857a](https://github.com/hdot123/infraro-core/commit/f30857af104c0e6d6bd70355d82aa4c72cdfcf2f))
* **evidence:** M4 收档包精度修正——CI 合并帧回填＋快照 72 复位＋八处事实精度＋台账 L-TIERS-1 基础勘误（step5-m4-closeout-precision） ([#868](https://github.com/hdot123/infraro-core/issues/868)) ([0c6f1da](https://github.com/hdot123/infraro-core/commit/0c6f1da4575b540a315ff1b3b7dbaf0ab2efbc43))
* **evidence:** M4 收档包终修——VAL-M4-007(b) 显式未闭合终态落位＋五处精度残留修正（step5-m4-final-pack-007b） ([#869](https://github.com/hdot123/infraro-core/issues/869)) ([5d1ae25](https://github.com/hdot123/infraro-core/commit/5d1ae25317b09038a11ebcdda4fc5c8a4affa068))
* **evidence:** M4S2-B1 残留终修——00:50 对照格受控升级通道措辞 dated erratum＋全量 sweep 收口（step5-m4s2-b1-residual-erratum） ([#867](https://github.com/hdot123/infraro-core/issues/867)) ([28b81c6](https://github.com/hdot123/infraro-core/commit/28b81c63cd73c48ff96fecd944e52c3bd88cc854))
* **evidence:** P9 销账轮终帧镜像——十一张全 MERGED 逐张 mergeCommit+EXEC-0 CONTENT-WRITE-OK+双销账关票（VAL-P9-LIVE §8） ([#587](https://github.com/hdot123/infraro-core/issues/587)) ([728a8a3](https://github.com/hdot123/infraro-core/commit/728a8a3ac649b376087eab6c92356b0dc18fc173))
* **evidence:** P9 面二 母版[#31](https://github.com/hdot123/infraro-core/issues/31) 照 [#32](https://github.com/hdot123/infraro-core/issues/32) 现版升级对照快照与字段映射镜像（VAL-P9-MASTER） ([#585](https://github.com/hdot123/infraro-core/issues/585)) ([7db4fba](https://github.com/hdot123/infraro-core/commit/7db4fba49f23a1fc33c131a7aa01c5648c601207))
* **evidence:** P9 面四 PAT/token 资产三层盘点与收敛方案呈裁材料镜像（VAL-P9-PATPLAN） ([#582](https://github.com/hdot123/infraro-core/issues/582)) ([d17e7e0](https://github.com/hdot123/infraro-core/commit/d17e7e01e342be33c7b26e6f0c696c79a79ac75e))
* **evidence:** QG 死锁修复证据包七件——活体帧锚/红绿 transcript/污染回放/合并记录/自助 rerun 留证（step4 ci-repair 收档） ([#829](https://github.com/hdot123/infraro-core/issues/829)) ([25d9956](https://github.com/hdot123/infraro-core/commit/25d9956b127d7230a8b18c94144e5dbe8b29fe58))
* **evidence:** step6 01 号件 R-29(b) 节附注回填——stale-actions 红与修复闭环帧（[#871](https://github.com/hdot123/infraro-core/issues/871) mergeCommit e988ba58＋main 复绿 45944376603＋取消空洞解锁路径补记） ([#872](https://github.com/hdot123/infraro-core/issues/872)) ([150b916](https://github.com/hdot123/infraro-core/commit/150b916b9844a2c5f708cbadf48a76c41c1fbfad))
* **evidence:** step6 02 号件——[#851](https://github.com/hdot123/infraro-core/issues/851) 附项处置全帧链＋U-8 变量在册实证（闸1「已缺席」前提证伪登记） ([#873](https://github.com/hdot123/infraro-core/issues/873)) ([9f9493b](https://github.com/hdot123/infraro-core/commit/9f9493b89c82753fa387c7010e4c2dd15e6a3467))
* **evidence:** step6 03 号件勘误——[#851](https://github.com/hdot123/infraro-core/issues/851) squash 归因更正（Auto Merge wr run 45949566759/job 140342245483 合并通道）＋U-8 终态行 ([#874](https://github.com/hdot123/infraro-core/issues/874)) ([4680571](https://github.com/hdot123/infraro-core/commit/468057171d8c30aae528673da17387c46559cde2))
* **evidence:** step6 04 号件 §9——U-2(b) 红帧闭环（classic PAT 通道解锁＋非 owner 双红帧＋[#881](https://github.com/hdot123/infraro-core/issues/881) 关闭清理） ([#882](https://github.com/hdot123/infraro-core/issues/882)) ([2ee663a](https://github.com/hdot123/infraro-core/commit/2ee663aeecde52768f4b88a1abf854551131b64a))
* **evidence:** step6 04 号件——U-2(b) 执法验证记录（双因子在役回读＋[#877](https://github.com/hdot123/infraro-core/issues/877) author 判定勘误＋PAT 通道五度 404 取证＋本地判定器双态红帧） ([#879](https://github.com/hdot123/infraro-core/issues/879)) ([9311bd4](https://github.com/hdot123/infraro-core/commit/9311bd49af7bcd5f94444602f950231badfdd939))
* **evidence:** step6 05 号件——U-3 --changes CI 判词验证记录（[#884](https://github.com/hdot123/infraro-core/issues/884) 红帧＋声明通道绿帧对照） ([#885](https://github.com/hdot123/infraro-core/issues/885)) ([83c9cea](https://github.com/hdot123/infraro-core/commit/83c9cea6a3abd286d41616cd9f76582132994021))
* **evidence:** step6 06 号件——VAL-M4-004/007 复验判定记录（断言集四命令全绿＋双面红帧引注→004 翻绿；13 支合并链 CI 追溯＋两门口径→007 翻绿） ([#888](https://github.com/hdot123/infraro-core/issues/888)) ([#888](https://github.com/hdot123/infraro-core/issues/888)) ([6741b57](https://github.com/hdot123/infraro-core/commit/6741b57ec3af6ee24b320575c2dd7ddd0c103cba))
* **evidence:** step6 收档包定稿——00-index＋01 号件全件对账＋U-1 件改落 07（含 [#887](https://github.com/hdot123/infraro-core/issues/887) 冲突解决，第六阶段 M3 收档） ([#889](https://github.com/hdot123/infraro-core/issues/889)) ([f1d11b5](https://github.com/hdot123/infraro-core/commit/f1d11b5796ace6f53171f9af9a66bc963944f39f))
* **evidence:** step6 收档固定锚回填——[#889](https://github.com/hdot123/infraro-core/issues/889) squash merge commit 写入 00-index 与 01 号件锚字段 ([#890](https://github.com/hdot123/infraro-core/issues/890)) ([20e35c5](https://github.com/hdot123/infraro-core/commit/20e35c55f4ee8f387b48b42184373629421820b2))
* **evidence:** ut r3 收口——五格＋方向段统一 from→to＋复验器补盲 33 判据＋28 变异全捕获＋修复记录诚实化（step4-ut-crosswalk-final） ([#839](https://github.com/hdot123/infraro-core/issues/839)) ([09c3950](https://github.com/hdot123/infraro-core/commit/09c395047e558ab486cd5ff7056765e7296f898b))
* **evidence:** 修复单④验活——probe.md 一行留痕（gh-697-6896559024） ([#698](https://github.com/hdot123/infraro-core/issues/698)) ([2af6807](https://github.com/hdot123/infraro-core/commit/2af680785325aad233a74ae4a6e1cf0451c22e48))
* **evidence:** 刀0.5 板面回执 §4 调用计数勘误——4 次改恰 5 次（3 只读 query＋2 mutation，与清单行数对齐） ([#601](https://github.com/hdot123/infraro-core/issues/601)) ([5a6228d](https://github.com/hdot123/infraro-core/commit/5a6228dde0b03715fc5236b49fc985aa03cd3867))
* **evidence:** 刀0.5 板面翻转证据与回执——[#543](https://github.com/hdot123/infraro-core/issues/543) 终态镜像（VAL-K05-101 收尾） ([#600](https://github.com/hdot123/infraro-core/issues/600)) ([0fc818f](https://github.com/hdot123/infraro-core/commit/0fc818f8b2e53308828e520d128262a19ddc82f9))
* **evidence:** 刀0.5 验收 VAL-K05-101——四断言逐条结论＋证据指针（[#543](https://github.com/hdot123/infraro-core/issues/543) 补验收） ([#589](https://github.com/hdot123/infraro-core/issues/589)) ([cefa35e](https://github.com/hdot123/infraro-core/commit/cefa35e49cc81dd8d6f165f9beff28ecc9e3db17))
* **evidence:** 刀2-CO 收档包正本落仓——closeout-pack.md 按锚逐字落盘（[#716](https://github.com/hdot123/infraro-core/issues/716)） ([#717](https://github.com/hdot123/infraro-core/issues/717)) ([46c5d1f](https://github.com/hdot123/infraro-core/commit/46c5d1fe3191cf55a141a2327551b4fcf4d8d961))
* **evidence:** 刀3-CO 收档包正本落仓——closeout-pack.md 按锚逐字落盘（[#723](https://github.com/hdot123/infraro-core/issues/723)） ([#724](https://github.com/hdot123/infraro-core/issues/724)) ([fcc04d9](https://github.com/hdot123/infraro-core/commit/fcc04d908917d707322bc820463cd766a46b0a5e))
* **evidence:** 刀4-CO 收档包正本落仓——closeout-pack.md 按锚逐字落盘（[#729](https://github.com/hdot123/infraro-core/issues/729)） ([#730](https://github.com/hdot123/infraro-core/issues/730)) ([e3b457c](https://github.com/hdot123/infraro-core/commit/e3b457cca038599718d5d9f99b39f555e4e8931b))
* **evidence:** 判定器修复前置·回放素材逐字入仓 evidence/merge-judge-2026-11-13/（[#673](https://github.com/hdot123/infraro-core/issues/673)） ([#674](https://github.com/hdot123/infraro-core/issues/674)) ([62648cc](https://github.com/hdot123/infraro-core/commit/62648cc8c8cf966fe84c0b3c83dc91316ca2429d))
* **evidence:** 收尾批——01 号件 VAL-CROSS-001 r5 终验转态1＋结论8收口＋29 号件 ut-r4mech 编号滑差修正（step4-closeout-r5） ([#841](https://github.com/hdot123/infraro-core/issues/841)) ([c2008c7](https://github.com/hdot123/infraro-core/commit/c2008c719a2fc5de619c5c218422dba6611e874e))
* **evidence:** 新增 A2 验签密钥分离正常链路验活留痕 probe.md ([#653](https://github.com/hdot123/infraro-core/issues/653)) ([17519d2](https://github.com/hdot123/infraro-core/commit/17519d27ed71114d95ac141b93b6d9bce40113a4))
* **evidence:** 新增 H1 三单验活 2/3 留痕 probe-2.md ([#605](https://github.com/hdot123/infraro-core/issues/605)) ([f4a6806](https://github.com/hdot123/infraro-core/commit/f4a6806d6028827125af3a8c935df62cbcc182a3))
* **evidence:** 直合腿 403 定性报告——三问落字＋定谳（BS403-CHAR） ([#593](https://github.com/hdot123/infraro-core/issues/593)) ([3a9182a](https://github.com/hdot123/infraro-core/commit/3a9182a54c44c584a4f300d56432325669536714))
* **evidence:** 直合腿 403 根治硬验收 VAL——四条验收＋三活证逐帧证据（VAL-BS403-101） ([#599](https://github.com/hdot123/infraro-core/issues/599)) ([55801a1](https://github.com/hdot123/infraro-core/commit/55801a1c74d142e279954a49d567527b3eaf05e6))
* **evidence:** 记录前门验收 VAL-FD-101 全流程留痕（task_id=gh-533-6681420174） ([#534](https://github.com/hdot123/infraro-core/issues/534)) ([5dd88a8](https://github.com/hdot123/infraro-core/commit/5dd88a852e15c07700b855db57c319b24d7f58ec))
* **hardening:** baseline-regression 终态对平＋终态锚快照＋全绿验证（VAL-SEAL-003/VAL-CLOSE-001） ([#815](https://github.com/hdot123/infraro-core/issues/815)) ([be0d737](https://github.com/hdot123/infraro-core/commit/be0d737d34a2d215e5813edc192a17ca85a3797b))
* **hardening:** closeout-pack 收档三件套＋scrutiny r2 承接义务收口（VAL-CLOSE-002/003） ([#816](https://github.com/hdot123/infraro-core/issues/816)) ([18713af](https://github.com/hdot123/infraro-core/commit/18713af712079560b8de198d63f4361e04892ed1))
* **hardening:** separation-matrix 收钥匙消费矩阵＋A3 runbook 草案（VAL-KEY-005） ([#793](https://github.com/hdot123/infraro-core/issues/793)) ([6126b80](https://github.com/hdot123/infraro-core/commit/6126b80d0730c3b85a627f6633d2d19d0a331ffd))
* **hardening:** skip 面审计定案——8 软出口逐项处置＋A4/A5 呈裁材料（VAL-GATE-005） ([#801](https://github.com/hdot123/infraro-core/issues/801)) ([b1eec0d](https://github.com/hdot123/infraro-core/commit/b1eec0dcf92d4868ad0ad69106f2c8bd73cf4397))
* **hardening:** weld-batch-3 焊门批3 逐模块执法验证（M-EVO/M-RPACK/M-REL/M-OBS/M-HOOK） ([#802](https://github.com/hdot123/infraro-core/issues/802)) ([22c10de](https://github.com/hdot123/infraro-core/commit/22c10de685af24a7eb4175fa5f4efc7ce5b10e8e))
* **hardening:** 攻击考卷活验证据——四探针 PR 全拦＋弃单收尾（VAL-ATTACK-001..004） ([#812](https://github.com/hdot123/infraro-core/issues/812)) ([01d07cb](https://github.com/hdot123/infraro-core/commit/01d07cbd808a1d7ab962688ea66aceeed883acdc))
* **hat:** 帽子例外条款落地——判定器修复计划施工例外（bootstrap landing，大哥 2026-11-14 甲案裁定，仅限本条款） ([#678](https://github.com/hdot123/infraro-core/issues/678)) ([48d1c3d](https://github.com/hdot123/infraro-core/commit/48d1c3d2000204208185df5c0ffc756cc52779b8))
* **inventory:** 普查补录一行——D5 指纹比对件归位异常点位清单（[#650](https://github.com/hdot123/infraro-core/issues/650) 收尾内即时补） ([#660](https://github.com/hdot123/infraro-core/issues/660)) ([c65ded4](https://github.com/hdot123/infraro-core/commit/c65ded44f2eb5b4754d70edf7da335d3f463f72a))
* **library:** count-locks 清单扩集——test-count-locks 纳 symbol 契约字面缝锁＋159/187/207 口径更正（step5-m3-registry-hygiene） ([#855](https://github.com/hdot123/infraro-core/issues/855)) ([bbdbef6](https://github.com/hdot123/infraro-core/commit/bbdbef67f91e3bb8d90a7b0799da33eeb8ffec92))
* **m1:** 异常点位清单落仓——28 活跃 workflow 失败点位普查＋必入①-⑤定级＋呈裁三项（VAL-M1-001/002/003） ([#608](https://github.com/hdot123/infraro-core/issues/608)) ([5c15514](https://github.com/hdot123/infraro-core/commit/5c15514abd629ff22f591073df3473583b2ab3db))
* **m3:** live 轮主档收口——四断言全 passed 对账＋缺陷④轮补记＋终态绿证 ([#634](https://github.com/hdot123/infraro-core/issues/634)) ([3343551](https://github.com/hdot123/infraro-core/commit/33435514bcd8e698cb9cc329c2e2ec02f633de4f))
* **m3:** 实弹收证落仓——INFRA-1619 标本链四环活体＋对账过滤面＋绿流管线（零造红轮） ([#618](https://github.com/hdot123/infraro-core/issues/618)) ([f393225](https://github.com/hdot123/infraro-core/commit/f393225f5ea038b8c0824011b2d1cb613a006e87))
* **m3:** 施工管线核证收口——14 PR 全量现行腿＋十 job 绿＋守卫复跑（VAL-PIPE-001/002） ([#635](https://github.com/hdot123/infraro-core/issues/635)) ([ea3cb83](https://github.com/hdot123/infraro-core/commit/ea3cb83c3d5dcfe82990b9b74647bb4166d3946c))
* **m3:** 跨区流收口——标本链五环复核＋自然承接双腿＋绿流抽样（VAL-X-001/002/003） ([#636](https://github.com/hdot123/infraro-core/issues/636)) ([6af3b2d](https://github.com/hdot123/infraro-core/commit/6af3b2d927beec1e7e0f3dc5e65cc532061a7bd1))
* max_inflight 目标（禁转 PR）vs 现网错闸 ([#478](https://github.com/hdot123/infraro-core/issues/478)) ([23c1458](https://github.com/hdot123/infraro-core/commit/23c1458423dbb1a4a4610fc70c9e96002e00003f))
* **merge-board:** PAT scope 注释 DISPATCH_TOKEN 旧口径换 BOARD_TOKEN——[#559](https://github.com/hdot123/infraro-core/issues/559) 换源后本文件未跟（rm-r4-liveroll） ([#566](https://github.com/hdot123/infraro-core/issues/566)) ([b1df308](https://github.com/hdot123/infraro-core/commit/b1df308f0eabb6650f19e7a801ca3018761a4b04))
* **readme:** 定位节补全仓模块化现状——16 模块＋6 共享区 charter 化（step3 收尾） ([#825](https://github.com/hdot123/infraro-core/issues/825)) ([4185816](https://github.com/hdot123/infraro-core/commit/4185816d0032fb3db92d37b95ac72fb789126291))
* **readme:** 现状节补第四步——API 面墙 2026-11-24 落地段（判词4→9、--impact 四面推导、对照表机械生成、QG死锁根治、12条uncovered不虚称） ([#842](https://github.com/hdot123/infraro-core/issues/842)) ([1b69c24](https://github.com/hdot123/infraro-core/commit/1b69c24cac40b3c97c4813ee79e4437cd59f169b))
* **redfix2:** 腾讯 SCF 补验落仓——双源归因＋dispatcher 停发＋T13 销格＋工序两修订 ([#615](https://github.com/hdot123/infraro-core/issues/615)) ([444ff97](https://github.com/hdot123/infraro-core/commit/444ff972df118c36b3e37e9273a5b3ce16e1985c))
* **redfix:** 任务 1-3 收口——订阅面点名全表＋登记册 23 项增补＋观察窗证据关窗口径 ([#616](https://github.com/hdot123/infraro-core/issues/616)) ([1fcb0f8](https://github.com/hdot123/infraro-core/commit/1fcb0f8dacd6823b3de5dd2d953b33660d34a1ee))
* **redfix:** 腾讯派发腿退役——dispatcher/topology 双删＋COS 触发器拆除＋三条悬浮 hook 删除＋棒子堆销账（余 Mac 发射段一件） ([#617](https://github.com/hdot123/infraro-core/issues/617)) ([aea59f4](https://github.com/hdot123/infraro-core/commit/aea59f438f9abd00b817bc99a4c398795685204e))
* **redfix:** 退役全表三家验尸＋根因报告＋B/C 机制补缺落仓（VAL-RED-001） ([#614](https://github.com/hdot123/infraro-core/issues/614)) ([c8807bc](https://github.com/hdot123/infraro-core/commit/c8807bc8b7b8002b1142e5e0858269f8921c6d9c))
* **specs,evidence:** step6 记录精度修复批——U1-002 漂移残留清零＋收档件勘误＋归因口径落字 ([#891](https://github.com/hdot123/infraro-core/issues/891)) ([33790c6](https://github.com/hdot123/infraro-core/commit/33790c65dfcc342b550de03e45a2579a79d95087))
* **t3:** CI run 43175441508 认领定性——A2 验活连带（零红聚合器如实上报同 commit 探针红 check，单帧自愈） ([#662](https://github.com/hdot123/infraro-core/issues/662)) ([7664bd3](https://github.com/hdot123/infraro-core/commit/7664bd340a468754aacafb803f95c6aa4f5d3658))
* **tail:** Board Sync run 43219959898 只读定性——TLS 单帧红+attempt2 转绿·非施工竞态·37 行双点一致（补发件四） ([#663](https://github.com/hdot123/infraro-core/issues/663)) ([f7f0d9a](https://github.com/hdot123/infraro-core/commit/f7f0d9ab2c828c9b6d7f6656c06237aeac03c38b))
* **tail:** 四小件收口回执——逐件落点+实证指针+范围冻结声明+轻量普查去向（补发件五） ([#664](https://github.com/hdot123/infraro-core/issues/664)) ([e2e5e1f](https://github.com/hdot123/infraro-core/commit/e2e5e1f35855fe04bb83cce1fec343b7d4f15a4e))
* **wall:** M3 pin 同步——README/onboarding/模板真源口径对平＋历史档标注退役＋旧 pin 回归锁（step5-m3-docs-pin-sync） ([#856](https://github.com/hdot123/infraro-core/issues/856)) ([9b60ccf](https://github.com/hdot123/infraro-core/commit/9b60ccf42d51e6a902f2edb8cb27cb0536d984f7))
* **wall:** VAL-M3-003 user-testing 轮1 修复——fullstack-test-plan 退役横幅＋shards 引用 dated 注＋README pin 锁＋T3-04 YAML 解析（step5-m3-val003-user-testing-fix） ([#860](https://github.com/hdot123/infraro-core/issues/860)) ([dca6d4f](https://github.com/hdot123/infraro-core/commit/dca6d4f107fa11f5a0758fb99228ad2c194c7ff1))
* **xc:** 首页补异常承接章节——五源监听/判定单源/行为链/权限滚出/红线与治理文档收口 ([#638](https://github.com/hdot123/infraro-core/issues/638)) ([04876d6](https://github.com/hdot123/infraro-core/commit/04876d6bc4175e21b47599452137d58342fc5c25))
* **刀10-CO:** 全线收档包正本逐字落盘 evidence/knife10-closeout-2026-11-20/closeout-pack.md＋docs 三处锁语义 S3 回写（:192/:214/:225） ([#784](https://github.com/hdot123/infraro-core/issues/784)) ([53ef269](https://github.com/hdot123/infraro-core/commit/53ef2698d060f19a3dd9ec96e0c9c8c88b5f47d9))
* **刀9-CO-r:** 收档包整文件重落盘为回填版正本（CO 行实值回填＋VAL-X-002 计数 346＋§6 勘正＋附录 B 收官裁决落账） ([#782](https://github.com/hdot123/infraro-core/issues/782)) ([11d20fa](https://github.com/hdot123/infraro-core/commit/11d20fa08b40429fcb27afd03150305c73a7e683))
* **刀9-CO:** 收档包正本逐字落盘 evidence/knife9-closeout-2026-11-20/closeout-pack.md（七节＋四单串行时戳链＋全刀零越界汇总＋[#552](https://github.com/hdot123/infraro-core/issues/552) 关单建议＋附A） ([#780](https://github.com/hdot123/infraro-core/issues/780)) ([7a424a2](https://github.com/hdot123/infraro-core/commit/7a424a24b847196c3b226f43108d930866f5865b))

## [0.34.0](https://github.com/hdot123/infraro-core/compare/v0.33.0...v0.34.0) (2026-10-26)


### Features

* **review:** Droid Review prompt 成文规范对齐包 ([#462](https://github.com/hdot123/infraro-core/issues/462)) ([dfe3180](https://github.com/hdot123/infraro-core/commit/dfe3180ead6fab2baac6bd48020db0aedfcb01b8))


### Bug Fixes

* **hygiene:** INFRA-1508 代码卫生扫描排除 archive-pre-cutover 回滚快照 ([#461](https://github.com/hdot123/infraro-core/issues/461)) ([42f1e1e](https://github.com/hdot123/infraro-core/commit/42f1e1e9febe25117cac56d6d0b734b3e6e829be))
* **hygiene:** 代码卫生扫描跳过 evidence/ 存档目录 (INFRA-1506) ([#455](https://github.com/hdot123/infraro-core/issues/455)) ([0246111](https://github.com/hdot123/infraro-core/commit/02461118e91271f80baf8cb8104d3eced74129cf))

## [0.33.0](https://github.com/hdot123/infraro-core/compare/v0.32.0...v0.33.0) (2026-10-25)


### Features

* **ci:** 廉价门全绿后再跑 Droid；拆 processing + 流程优化 ([#414](https://github.com/hdot123/infraro-core/issues/414)) ([6d20aba](https://github.com/hdot123/infraro-core/commit/6d20aba85f56b487fb6a13f9b1eccaf1815d055e))


### Bug Fixes

* **ci:** Droid 由 Quality Gate 触发；流水线文档 + auto-merge pin（[#414](https://github.com/hdot123/infraro-core/issues/414)/[#416](https://github.com/hdot123/infraro-core/issues/416)） ([#420](https://github.com/hdot123/infraro-core/issues/420)) ([7fa94f1](https://github.com/hdot123/infraro-core/commit/7fa94f104bb555fbbb8b27752fce64c942ee995c))

## [Unreleased]

### Changed

- **ci:** 拆除标签串行队列门——PR/push 同面真跑三门，REST check-runs(head_sha) 为绿判唯一入口（修复无标签 PR 零检查假绿合入），FIFO 截断 + 守卫腿通知化 + 防回归契约/哨兵
- **docs:** 架构文档补 webhook 通知链两跳送达语义与 Mac 通知腿退役注记；发版注释勘误（production environment 实测无审批规则）；schedule 兜底节奏标注实测投递频率；阶段 2 守卫腿职责矩阵入档

## [0.32.0](https://github.com/hdot123/infraro-core/compare/v0.31.0...v0.32.0) (2026-10-23)


### Features

* **review:** 已裁定 findings 基线过滤 + P0/P1 永不折叠 + zero-red id-latest 对齐（U2'） ([#393](https://github.com/hdot123/infraro-core/issues/393)) ([5446f47](https://github.com/hdot123/infraro-core/commit/5446f47733ddd2d1d6d3ac07f95b4234329d30f4))


### Documentation

* **governance:** 新增 2026-10-20 每周团队状态回顾（TES-32） ([#378](https://github.com/hdot123/infraro-core/issues/378)) ([91d4486](https://github.com/hdot123/infraro-core/commit/91d4486bba650ea914fa56c72257ab46de441b0e))

## [0.31.0](https://github.com/hdot123/infraro-core/compare/v0.30.0...v0.31.0) (2026-10-19)


### Features

* **ci:** PR 队列控制器 — 全仓单一 processing 占用 pve 池 ([#358](https://github.com/hdot123/infraro-core/issues/358)) ([19ba496](https://github.com/hdot123/infraro-core/commit/19ba496f72b3ce08e9fa3996212bf49d45dc6611))


### Bug Fixes

* **ci:** 切纯 CF 路由模式——CI 不再携带 opencode key，修复 key 重置后 auth_401 ([#371](https://github.com/hdot123/infraro-core/issues/371)) ([7618026](https://github.com/hdot123/infraro-core/commit/7618026a04743d2e114f0cb4a577621753ebcaae))
* **droid-review:** TASK-2 P0/P1 finding 令检查红腿 + 备用合并改用全量 check-runs ([#353](https://github.com/hdot123/infraro-core/issues/353)) ([3b4c0d4](https://github.com/hdot123/infraro-core/commit/3b4c0d4ce6fc5482e934b1df99331e1ac94d06bd))
* **evolution:** scanner 去重键归一化 + 测试沙盒账本隔离 + watchdog 密钥卫生（NF-1/2/4） ([#342](https://github.com/hdot123/infraro-core/issues/342)) ([92c6c53](https://github.com/hdot123/infraro-core/commit/92c6c53085571cae7c7a7b17118fe96975e07c0f))
* **pr-queue:** pending required checks must not fail reconcile job ([#360](https://github.com/hdot123/infraro-core/issues/360)) ([165381c](https://github.com/hdot123/infraro-core/commit/165381c361eb5f9c75d8157637610a5b4314a782))
* **pr-queue:** 全绿出队不回贴 processing + 自动 squash 合入 ([#359](https://github.com/hdot123/infraro-core/issues/359)) ([0b53148](https://github.com/hdot123/infraro-core/commit/0b5314851147f48f2dc537c2b86407cf91d7bc88))
* **pypi:** 关闭 attestations 消除 OIDC 证明件持续失败 ([#357](https://github.com/hdot123/infraro-core/issues/357)) ([00d135c](https://github.com/hdot123/infraro-core/commit/00d135c03a1d93a85eebcbf17f9416cea37ede78))


### Documentation

* **infra:** v2 通行签 runner 路由判据三点落运维文档 ([#367](https://github.com/hdot123/infraro-core/issues/367)) ([98ec029](https://github.com/hdot123/infraro-core/commit/98ec0290ad0f9dd5ba344794f01ef88003dddd3d))

## [0.30.0](https://github.com/hdot123/infraro-core/compare/v0.29.0...v0.30.0) (2026-10-16)


### Features

* **ci:** run_shard 有界退出+哨兵+心跳（F3，VAL-CI-104/105） ([#344](https://github.com/hdot123/infraro-core/issues/344)) ([d6e9bdc](https://github.com/hdot123/infraro-core/commit/d6e9bdcac015a9d4e43d831c00b2c8d334dcfe3b))


### Bug Fixes

* **ci:** ci-ok droid-review 轮询窗 30min→45min（MAX_ATTEMPTS 60→90） ([#343](https://github.com/hdot123/infraro-core/issues/343)) ([6dd0a2c](https://github.com/hdot123/infraro-core/commit/6dd0a2c7f4b9eafa8c092c1a5e5d77dc21208743))

## [0.29.0](https://github.com/hdot123/infraro-core/compare/v0.28.0...v0.29.0) (2026-10-13)


### Features

* 基础设施异常巡查工作流——runner 掉线 + 僵尸 run 告警（VAL-A-001） ([#334](https://github.com/hdot123/infraro-core/issues/334)) ([bba86e5](https://github.com/hdot123/infraro-core/commit/bba86e53154f01593b08c25c2ed3542435f3887a))


### Bug Fixes

* auto-merge composite 首个 gh 调用 fail-loud 化——stderr 落盘 + ::error::（VAL-L-001） ([#331](https://github.com/hdot123/infraro-core/issues/331)) ([731f247](https://github.com/hdot123/infraro-core/commit/731f247a9c4b7680c494c8690b59b47c0399731c))
* infra-watch 跨仓轮询凭证切专用 INFRA_WATCH_GH_PAT ([#335](https://github.com/hdot123/infraro-core/issues/335)) ([20d2c24](https://github.com/hdot123/infraro-core/commit/20d2c247c1ed00631e31ee5c7b794037e34d2b8f))
* 前进 auto-merge action pin 到 731f247（[#331](https://github.com/hdot123/infraro-core/issues/331) fail-loud 内容同步） ([#332](https://github.com/hdot123/infraro-core/issues/332)) ([62fdc48](https://github.com/hdot123/infraro-core/commit/62fdc48b1685d42d16148e1c1a08c5fc001cf10a))

## [0.28.0](https://github.com/hdot123/infraro-core/compare/v0.27.1...v0.28.0) (2026-10-12)


### Features

* auto-merge do-not-merge 逃生舱——triage 对带 label PR 全腿静默跳过 ([#323](https://github.com/hdot123/infraro-core/issues/323)) ([d894541](https://github.com/hdot123/infraro-core/commit/d894541daa2a10f831139afadd1dfd38dfb039da))


### Bug Fixes

* gate2 跨仓读退避重试——瞬时 API 失败不再误记 NEW FINDING（[#319](https://github.com/hdot123/infraro-core/issues/319) 实证修复） ([#327](https://github.com/hdot123/infraro-core/issues/327)) ([b57efdc](https://github.com/hdot123/infraro-core/commit/b57efdcce3cde97a3ea00d4bd6a722a51279e87d))
* 前进 auto-merge action pin 到 d894541（[#323](https://github.com/hdot123/infraro-core/issues/323) 逃生舱兜底层内容同步） ([#325](https://github.com/hdot123/infraro-core/issues/325)) ([aa0232e](https://github.com/hdot123/infraro-core/commit/aa0232ebaed6f6c72c7cf433b0f373ae7d0742c5))
* 守卫堵住注释尾反斜杠续行合并绕过（可匹配行视图改物理行真超集） ([#322](https://github.com/hdot123/infraro-core/issues/322)) ([e5d9677](https://github.com/hdot123/infraro-core/commit/e5d96775385d2a86e606d8068b119adb8e33c6d5))


### Documentation

* CI 完成通知链收口——仓库变量 URL + 双 token 两跳新形态 ([#319](https://github.com/hdot123/infraro-core/issues/319)) ([39ce537](https://github.com/hdot123/infraro-core/commit/39ce537d0477383d1eeab6ee9410013edb702997))
* do-not-merge 逃生舱使用说明（label 打上即跳过自动合并，移除即恢复候选） ([#324](https://github.com/hdot123/infraro-core/issues/324)) ([b889544](https://github.com/hdot123/infraro-core/commit/b889544b92a2a680692add284a465acb7570a23b))

## [0.27.1](https://github.com/hdot123/infraro-core/compare/v0.27.0...v0.27.1) (2026-10-11)


### Documentation

* 派发收口 phase-1 落地——账本预算计量与 observe-first 接线 ([#308](https://github.com/hdot123/infraro-core/issues/308)) ([840b990](https://github.com/hdot123/infraro-core/commit/840b99002e275224548581575d2670b78d539a45))

## [0.27.0](https://github.com/hdot123/infraro-core/compare/v0.26.2...v0.27.0) (2026-10-11)


### Features

* **budget:** dispatch-ledger 新增 ledger_budget_check 日预算计量（observe-first） ([#300](https://github.com/hdot123/infraro-core/issues/300)) ([761b7ac](https://github.com/hdot123/infraro-core/commit/761b7ac472cb24c84c4f80a287192671ac45b442))
* **webhook:** gateway-patrol 入仓纳管+预算计量（a′ 收门 VAL-BUD-003） ([#303](https://github.com/hdot123/infraro-core/issues/303)) ([195a1e8](https://github.com/hdot123/infraro-core/commit/195a1e813e30ce9928ccec8d0478c69343ae0b7c))
* **webhook:** Mac 五脚本接预算计量+记账（a′ 收门 VAL-BUD-002，叠加 [#300](https://github.com/hdot123/infraro-core/issues/300)） ([#302](https://github.com/hdot123/infraro-core/issues/302)) ([aa00410](https://github.com/hdot123/infraro-core/commit/aa00410c9305dcc97289229916b7599e903cd55f))


### Documentation

* 清册登记 runner-org-memory-10（org memory 仓止血临时桥） ([#311](https://github.com/hdot123/infraro-core/issues/311)) ([e4570f9](https://github.com/hdot123/infraro-core/commit/e4570f9c905cbd59b9b93377b032052006077cac))

## [0.26.2](https://github.com/hdot123/infraro-core/compare/v0.26.1...v0.26.2) (2026-10-10)


### Bug Fixes

* **evolution:** INFRA-1314 自愈派发节流——age-gate+6h 冷却+3h 反派派守卫 ([#298](https://github.com/hdot123/infraro-core/issues/298)) ([0427839](https://github.com/hdot123/infraro-core/commit/0427839ca8e6ef15470be39ac9287cf8ac23ffce))
* **security:** 圆17 脱敏补漏融合——xci 停止符收紧/SK- 大小写/Bearer 单引号 + 修复器三级判闭 ([#299](https://github.com/hdot123/infraro-core/issues/299)) ([e9b82d3](https://github.com/hdot123/infraro-core/commit/e9b82d36b14774e43c66dbe152ad8b82ad08de7c))

## [0.26.1](https://github.com/hdot123/infraro-core/compare/v0.26.0...v0.26.1) (2026-10-08)


### Bug Fixes

* **branch-cleanup:** immediate 模式不再误关 tracker，消除跟踪 issue 循环重建 (INFRA-1347) ([#292](https://github.com/hdot123/infraro-core/issues/292)) ([e99b30e](https://github.com/hdot123/infraro-core/commit/e99b30ef7482c030b89664e46780453fedf744d4))
* **evolution:** GAP-A 查重键改 GH issue 号锚点+终态全集分页+cancel 墓碑三处全覆盖（VAL-LEDGER-001） ([#281](https://github.com/hdot123/infraro-core/issues/281)) ([8f2f187](https://github.com/hdot123/infraro-core/commit/8f2f1876c915a3f68fa9ea72a0c72f73a8cfd34e))
* **evolution:** GAP-A 补偿批次上限 cap 默认 2 + 全候选枚举限量消费（VAL-LEDGER-004 缺口） ([#295](https://github.com/hdot123/infraro-core/issues/295)) ([a2fcb4f](https://github.com/hdot123/infraro-core/commit/a2fcb4f88f244ab537f3f131148217be9c7ac091))

## [0.26.0](https://github.com/hdot123/infraro-core/compare/v0.25.2...v0.26.0) (2026-10-07)


### Features

* **evolution:** M3 声明式镜像清单 mirrors.toml + suppress 原子清账 ([#279](https://github.com/hdot123/infraro-core/issues/279)) ([312ca92](https://github.com/hdot123/infraro-core/commit/312ca92bb52ce8370f711d349409230c7672dd33))
* **evolution:** M4 哨兵变强——heartbeat 扩窗+r1-dispatched SLA 黄红分级 ([#280](https://github.com/hdot123/infraro-core/issues/280)) ([72b4c8f](https://github.com/hdot123/infraro-core/commit/72b4c8f197fadda191ae6582bebe007ea8b7d285))


### Bug Fixes

* **security:** droid-task.yml 验证步 env 传参，消除 run 脚本注入面（VAL-PILOT-008） ([#277](https://github.com/hdot123/infraro-core/issues/277)) ([77dd4e3](https://github.com/hdot123/infraro-core/commit/77dd4e38c0426369c9b6937ff975b4b74c0c9722))

## [0.25.2](https://github.com/hdot123/infraro-core/compare/v0.25.1...v0.25.2) (2026-10-06)


### Bug Fixes

* **evolution:** 链式触发环演化守卫——pick 点接守卫+linear-queue 中和演化优选并入 MANIFEST ([#258](https://github.com/hdot123/infraro-core/issues/258)) ([3bd8871](https://github.com/hdot123/infraro-core/commit/3bd88716998b85a0452d2206300ec3b5e7e046d9))


### Documentation

* **governance:** 立最高规则第 1 条——自进化层与自愈层不可侵犯（宪法先行） ([#268](https://github.com/hdot123/infraro-core/issues/268)) ([2ea53ca](https://github.com/hdot123/infraro-core/commit/2ea53ca22661af7c685cb318ab2ad165e5023324))

## [0.25.1](https://github.com/hdot123/infraro-core/compare/v0.25.0...v0.25.1) (2026-10-05)


### Bug Fixes

* **ci:** break quality-gate/ci-ok circular deadlock on slow review tails ([#255](https://github.com/hdot123/infraro-core/issues/255)) ([f026306](https://github.com/hdot123/infraro-core/commit/f026306c6b513f65567dc5a0ac429a43fd2148c9))
* 零红扫描容忍 cancelled 墓碑，修复 ci-ok 慢审查尾巴死锁 [INFRA-1321] ([#266](https://github.com/hdot123/infraro-core/issues/266)) ([d5e3f8e](https://github.com/hdot123/infraro-core/commit/d5e3f8e1a25e068ba2c353b3d8457978b229ce54))

## [0.25.0](https://github.com/hdot123/infraro-core/compare/v0.24.1...v0.25.0) (2026-10-04)


### Features

* **channel:** Mac 通道分离——trigger-droid.sh 演化卡自动执行分支删除（INFRA-1290） ([#247](https://github.com/hdot123/infraro-core/issues/247)) ([72c66f0](https://github.com/hdot123/infraro-core/commit/72c66f05af8e339dbb83780e197253f58db62dea))


### Bug Fixes

* **ci:** 修复 Droid CLI 安装被宿主预装旧版遮蔽 (INFRA-1053) ([#245](https://github.com/hdot123/infraro-core/issues/245)) ([5fa9d98](https://github.com/hdot123/infraro-core/commit/5fa9d9877ef9ad53c2206b6ce0779c39f3ba620f))
* **droid-task:** Gate A 上浮工作流级硬闸 + 兜底第二闸防噪音 Issue（INFRA-1034） ([#246](https://github.com/hdot123/infraro-core/issues/246)) ([b98c175](https://github.com/hdot123/infraro-core/commit/b98c17551f1d6dddc591c5e507a5dc11ad503d46))
* **droid-task:** 执行腿模型供给迁移 BYOK→BYOM ([#237](https://github.com/hdot123/infraro-core/issues/237)) ([4dd1c90](https://github.com/hdot123/infraro-core/commit/4dd1c900722a567ea8c3fbec70c48ec09ba38c2f))
* **droid-task:** 补 git 身份配置——runner 无 user.name/email 致 commit 被拒（INFRA-1283 首执行实证） ([#241](https://github.com/hdot123/infraro-core/issues/241)) ([58e6b9a](https://github.com/hdot123/infraro-core/commit/58e6b9a8f6a8504b2eb8fa50604e48fc93ff59e0))
* **evolution:** 补登 resolve_stale_bot_threads 分发副本重复块抑制（INFRA-1287） ([#244](https://github.com/hdot123/infraro-core/issues/244)) ([05565ce](https://github.com/hdot123/infraro-core/commit/05565ceec545a7ff68be88ff657ad5e67893fc7d))
* **gateway:** 执行腿第四层修复——执行器补 CLI 身份认证 env 注入 ([#239](https://github.com/hdot123/infraro-core/issues/239)) ([9a2f8c1](https://github.com/hdot123/infraro-core/commit/9a2f8c110730254e79a41396a834c0ca7dc35d60))
* **security:** 脱敏补 Bearer :/= 分隔符形态（issue [#204](https://github.com/hdot123/infraro-core/issues/204) 回捞） ([#229](https://github.com/hdot123/infraro-core/issues/229)) ([e0ea224](https://github.com/hdot123/infraro-core/commit/e0ea224f2ef45d77d0e8d6fdc5187f2e72cfe488))


### Documentation

* **governance:** 归档 runner pilot BYOK 裁定与 credits 数据点 ([#249](https://github.com/hdot123/infraro-core/issues/249)) ([4e4c279](https://github.com/hdot123/infraro-core/commit/4e4c279c7c99479b0f3b018956c9c4f5a1265114))

## [0.24.1](https://github.com/hdot123/infraro-core/compare/v0.24.0...v0.24.1) (2026-10-02)


### Bug Fixes

* **review:** resolve 门禁吃全量快照，inline 422 降级不再击穿 P0/P1 ([#226](https://github.com/hdot123/infraro-core/issues/226)) ([910129e](https://github.com/hdot123/infraro-core/commit/910129e830ac2d3d9e98341a8d84af7cbadc043f))

## [0.24.0](https://github.com/hdot123/infraro-core/compare/v0.23.3...v0.24.0) (2026-10-02)


### Features

* **review:** 独立 auto-resolve job——专用 PAT 调 resolveReviewThread 真闭环 ([#215](https://github.com/hdot123/infraro-core/issues/215)) ([911a436](https://github.com/hdot123/infraro-core/commit/911a436cc67081a9ccde507bcca4f29d7690f69f))


### Bug Fixes

* **webhook:** CI 注入路由改发起者绑定 + per-SHA 幂等 ([#218](https://github.com/hdot123/infraro-core/issues/218)) ([b98f102](https://github.com/hdot123/infraro-core/commit/b98f1028bbabf11f57c2fe2c033f9d4e1e0c177d))


### Documentation

* **architecture:** 补记 CI 完成注入链的 M2 发起者绑定路由语义 ([#221](https://github.com/hdot123/infraro-core/issues/221)) ([f996f81](https://github.com/hdot123/infraro-core/commit/f996f81c580710cb4ba7616023c81f0e4261dc49))

## [0.23.3](https://github.com/hdot123/infraro-core/compare/v0.23.2...v0.23.3) (2026-10-01)


### Bug Fixes

* **review:** bot 资格过滤接受双拼写——修复 GraphQL author.login 不匹配（缺陷 [#001](https://github.com/hdot123/infraro-core/issues/001)b） ([#205](https://github.com/hdot123/infraro-core/issues/205)) ([3a6fa0d](https://github.com/hdot123/infraro-core/commit/3a6fa0d04e02c91677f65ff0c04a63e63753765e))
* **review:** 自动 resolve bot threads + 轮次上限 ([#201](https://github.com/hdot123/infraro-core/issues/201)) ([64c1981](https://github.com/hdot123/infraro-core/commit/64c198142506844d207ea15b1c8d7aeea1f2e8a7))
* **security:** 脱敏过滤器补引号 JSON 键与键名大写形态 ([#197](https://github.com/hdot123/infraro-core/issues/197)) ([3d01ba1](https://github.com/hdot123/infraro-core/commit/3d01ba10f49efead18eb127d113a45ac58d7bd43))

## [0.23.2](https://github.com/hdot123/infraro-core/compare/v0.23.1...v0.23.2) (2026-10-01)


### Bug Fixes

* **ci:** D1-c 选择支配执行——BEST_PATH 接入 GITHUB_PATH + runbook 契约表述修正 ([#185](https://github.com/hdot123/infraro-core/issues/185)) ([1092bfc](https://github.com/hdot123/infraro-core/commit/1092bfc9e521a78beb05960417478be16514ac55))

## [0.23.1](https://github.com/hdot123/infraro-core/compare/v0.23.0...v0.23.1) (2026-09-30)


### Bug Fixes

* **pypi:** 分发名回归 infraro-core——修复首发 403 名字不匹配 ([#187](https://github.com/hdot123/infraro-core/issues/187)) ([a3eb2c3](https://github.com/hdot123/infraro-core/commit/a3eb2c39463a1754a37669bf37b156d1a328eb77))

## [0.23.0](https://github.com/hdot123/infraro-core/compare/v0.22.0...v0.23.0) (2026-09-30)


### Features

* **ci:** run_shard 失败出口产 error_class 七类指纹 + 宿主日志脱敏采集 + artifact 暴露面收敛（H1 六件套①②） ([#173](https://github.com/hdot123/infraro-core/issues/173)) ([66e5ae7](https://github.com/hdot123/infraro-core/commit/66e5ae70da763b9374c4ad1f2ea574b55d4f2f5c))

## [0.22.0](https://github.com/hdot123/infraro-core/compare/v0.21.0...v0.22.0) (2026-09-30)


### Features

* **ci:** 新增 publish-pypi.yml——PyPI 可信发布（OIDC 零密钥）发布腿 ([#168](https://github.com/hdot123/infraro-core/issues/168)) ([ff5217e](https://github.com/hdot123/infraro-core/commit/ff5217e88681ba0dafdb684a27d27e92c849ec61))

## [0.21.0](https://github.com/hdot123/infraro-core/compare/v0.20.0...v0.21.0) (2026-09-29)


### Features

* add version gate to shellcheck Layer-1 step mirroring actionlint ([#7](https://github.com/hdot123/infraro-core/issues/7)) ([8a0476f](https://github.com/hdot123/infraro-core/commit/8a0476f4087b4cda9646a08199fa30bcfc76e8a5))
* **ci:** add BYOM infrastructure (setup-byom-go-github + droid-review) ([#137](https://github.com/hdot123/infraro-core/issues/137)) ([4093315](https://github.com/hdot123/infraro-core/commit/409331586268c96d1d18c2b20c3719a5378b9426))
* **ci:** BYOM 注入 Worker CI_KEY 门禁头 x-ci-key（三段式凭证链同构） ([#161](https://github.com/hdot123/infraro-core/issues/161)) ([c6b8e0e](https://github.com/hdot123/infraro-core/commit/c6b8e0ef081f1a22abcb311df266dba6fa5f7b3a))
* **ci:** 私有仓全面切自建 runner（52 job 落私有自建池，零豁免） ([#153](https://github.com/hdot123/infraro-core/issues/153)) ([76993b7](https://github.com/hdot123/infraro-core/commit/76993b7df3efafeedd60c9aa847bdb1fcecce779))
* **config:** add release-as 0.18.5 to fix version calculation ([#45](https://github.com/hdot123/infraro-core/issues/45)) ([9d12b66](https://github.com/hdot123/infraro-core/commit/9d12b66a6098290bfb57316d9d09da22f7a6634e))
* engine-substrate-boundary - desensitize IP whitelists and host paths ([#26](https://github.com/hdot123/infraro-core/issues/26)) ([0c92d34](https://github.com/hdot123/infraro-core/commit/0c92d34bbe44dc943a42362d1e340d833b9e31ab))
* **engine:** snake-only convergence for workflow_call inputs/secrets ([#32](https://github.com/hdot123/infraro-core/issues/32)) ([c61f798](https://github.com/hdot123/infraro-core/commit/c61f7985a131b0d2f0ad4b46a975e8ce010a0f77))
* **engine:** 审计防线加固四件套（接口门 fail-closed / liveness conclusion / 反向 import AST 锁 / 零红移序） ([#141](https://github.com/hdot123/infraro-core/issues/141)) ([bc810b7](https://github.com/hdot123/infraro-core/commit/bc810b71e339d67a2d3aec172919161747ba3f7f))
* **governance:** 引擎授权门（入口守卫 + 周审计 + 契约测试） ([#121](https://github.com/hdot123/infraro-core/issues/121)) ([a0ca500](https://github.com/hdot123/infraro-core/commit/a0ca50033d7ee9dff87474ceedb3e7e607ce3106))
* **heartbeat:** scanner_workflow input for consumer scanner filename override (r38) ([#53](https://github.com/hdot123/infraro-core/issues/53)) ([30b6e50](https://github.com/hdot123/infraro-core/commit/30b6e5032022e799f7208e94e0ac9db179783942))
* import engine at 0.18.4 baseline with personal-account rewiring ([#2](https://github.com/hdot123/infraro-core/issues/2)) ([3695445](https://github.com/hdot123/infraro-core/commit/3695445b1d8df8997de35d39256ffe596d229c8c))
* substrate gate suite (0-4) for engine repository ([#21](https://github.com/hdot123/infraro-core/issues/21)) ([7a82aef](https://github.com/hdot123/infraro-core/commit/7a82aefbaed732124ee6681902c50788d376c2cd))
* update governance contract tests to match v3 expectations ([#5](https://github.com/hdot123/infraro-core/issues/5)) ([1f4a458](https://github.com/hdot123/infraro-core/commit/1f4a458fa0b2282e88543f53faf4444039b2ce0f))
* **workflow:** add runner input and dispatch guard for consumer-slot-finalization ([#54](https://github.com/hdot123/infraro-core/issues/54)) ([df0ee1b](https://github.com/hdot123/infraro-core/commit/df0ee1b0bcad10fb68d6324e44e02bc631ff3d8c))


### Bug Fixes

* add release-as 0.18.4 and setup-uv step for release-please workflow ([#11](https://github.com/hdot123/infraro-core/issues/11)) ([640ed4c](https://github.com/hdot123/infraro-core/commit/640ed4c781b61d62ca262ba4fd824cf0e799d000))
* Apply F2 CI fixes round 3 ([#3](https://github.com/hdot123/infraro-core/issues/3)) ([9a7b1a7](https://github.com/hdot123/infraro-core/commit/9a7b1a79577eff38bc97b7b7f64f73e10c87c35d))
* **branch-cleanup:** revalidate protected branches against remote before tracker write ([#131](https://github.com/hdot123/infraro-core/issues/131)) ([04af200](https://github.com/hdot123/infraro-core/commit/04af200deaa62154d64b545e58788aa7c6e053c4))
* **budget-guard:** auto-close stale window alert on recovery ([#130](https://github.com/hdot123/infraro-core/issues/130)) ([747ca70](https://github.com/hdot123/infraro-core/commit/747ca70b61011df7b1aae7a2c796988c01ddf3de))
* **check_zero_red:** prevent circular self-reference and dedupe check-runs ([#78](https://github.com/hdot123/infraro-core/issues/78)) ([0ebe4bc](https://github.com/hdot123/infraro-core/commit/0ebe4bcddd9bc8a6355010257cb618446c0801fa))
* **ci:** auto-merge 读/写 token 分离 + REST 读步 fail-loud（H0 403 根因） ([#169](https://github.com/hdot123/infraro-core/issues/169)) ([d5f8196](https://github.com/hdot123/infraro-core/commit/d5f8196d61a57d53b3fa875d7592cf2af16633a2))
* **ci:** droid-review BYOM 切 provider-direct 网关端点，根治非流式 504 ([#158](https://github.com/hdot123/infraro-core/issues/158)) ([b59b966](https://github.com/hdot123/infraro-core/commit/b59b966d83c878b5dc98c08e76f2a3a403a046a3))
* **ci:** droid-review BYOM 模型切回 dynamic/droid-review（入口域由 droid-review-gateway Worker 接管） ([#160](https://github.com/hdot123/infraro-core/issues/160)) ([ca5fbf2](https://github.com/hdot123/infraro-core/commit/ca5fbf26cd17ebd9dcbd811e9e86cf4c47094b49))
* **ci:** droid-review-shards revert to self-hosted runner (depollution) ([#155](https://github.com/hdot123/infraro-core/issues/155)) ([064d610](https://github.com/hdot123/infraro-core/commit/064d6109ac0c020cf0566eb3700eb2440700620b))
* **ci:** QG checks:read + droid-review-shards hosted exemption ([#154](https://github.com/hdot123/infraro-core/issues/154)) ([814da72](https://github.com/hdot123/infraro-core/commit/814da724488b13e4d5d63381482d5142ef12eee9))
* **ci:** 分支清理 caller 与模板的 secret 引用大小写收敛 ([#116](https://github.com/hdot123/infraro-core/issues/116)) ([3e77833](https://github.com/hdot123/infraro-core/commit/3e77833f37a8bb417a68c5d30ebbdde67f244ada))
* complete substrate-r1-fix-boundary by registering .github/ runner mentions ([#29](https://github.com/hdot123/infraro-core/issues/29)) ([3c2b1b2](https://github.com/hdot123/infraro-core/commit/3c2b1b235957a3952a851440962a65eaf33100ea))
* **docs:** 防线区块自含重写，移除悬空章节引用——不写字面文件名 ([#145](https://github.com/hdot123/infraro-core/issues/145)) ([57a8487](https://github.com/hdot123/infraro-core/commit/57a8487397de182fe9d517b6503ed5bfca6c4815))
* Engine main redfix relock fixture drift ([#49](https://github.com/hdot123/infraro-core/issues/49)) ([48190b4](https://github.com/hdot123/infraro-core/commit/48190b49a15d6e203cb5f2172bb894e49f6c6a8f))
* **engine:** liveness conclusion streak 穿透 self-heal 抑制链 + conclusion 覆盖三值 + 防线区块自含重写 ([#144](https://github.com/hdot123/infraro-core/issues/144)) ([1a32344](https://github.com/hdot123/infraro-core/commit/1a32344756fc03e8523bdf3ca0648df6e38638f4))
* fetch-depth 0 for QA full-history contract tests ([#6](https://github.com/hdot123/infraro-core/issues/6)) ([cbd4af9](https://github.com/hdot123/infraro-core/commit/cbd4af9264f3130f689ebe1c10fb43eacb11d83c))
* **gh-proxy:** align IP placeholder literal to unblock contract tests ([#30](https://github.com/hdot123/infraro-core/issues/30)) ([a87c81c](https://github.com/hdot123/infraro-core/commit/a87c81ce86a81c6c8e0d21e0e064cf9e06cf06e2))
* **governance:** align F8 ruleset contract with r34b adjudicated terminal state ([#52](https://github.com/hdot123/infraro-core/issues/52)) ([d1bd3e3](https://github.com/hdot123/infraro-core/commit/d1bd3e38b6aaa568a07b9fe647b8f695a91c3fdb))
* **m5:** F10 readiness remediation - remove fabricated evidence, fix ruff, redesign emergency channel ([#150](https://github.com/hdot123/infraro-core/issues/150)) ([6ee7b48](https://github.com/hdot123/infraro-core/commit/6ee7b489fb0247efdf79738674ca97b88b40318c))
* Provide explicit cache-dir for uv lock command (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#65](https://github.com/hdot123/infraro-core/issues/65)) ([b316d05](https://github.com/hdot123/infraro-core/commit/b316d0589017a5f5172d91ef4a92883895e697a4))
* remove release-as line to unstick v0.18.5 release ([#40](https://github.com/hdot123/infraro-core/issues/40)) ([34f9d19](https://github.com/hdot123/infraro-core/commit/34f9d19c07ccb9a55288edfda5f3466f6a8bb45b))
* restore L117/L113 suppression and fix drift guard ast.walk coverage ([#127](https://github.com/hdot123/infraro-core/issues/127)) ([0882d5d](https://github.com/hdot123/infraro-core/commit/0882d5df2234632df9fe1c2bab134aa270c8c179))
* **substrate:** gh-proxy comma-separated ALLOWED_IPS + file-level gate3 exposure stock ([#31](https://github.com/hdot123/infraro-core/issues/31)) ([bc2eedf](https://github.com/hdot123/infraro-core/commit/bc2eedfa4138a96579c77b14da45f772d1ae16b4))
* **test:** VAL-FIX-006/VAL-FIX-003 测试锁加固 ([#146](https://github.com/hdot123/infraro-core/issues/146)) ([c6ab9a2](https://github.com/hdot123/infraro-core/commit/c6ab9a2b159556358ac0d9875f55957680369618))
* **trigger-error-droid:** update fallback path from ~/memory to ~/infraro-core ([#81](https://github.com/hdot123/infraro-core/issues/81)) ([ccfda3c](https://github.com/hdot123/infraro-core/commit/ccfda3c18439f8d880120135c5c3dfff47fbc5b6))
* **webhook:** update repository references from hdot123-org/memory to hdot123/infraro-core ([#80](https://github.com/hdot123/infraro-core/issues/80)) ([f94aa9d](https://github.com/hdot123/infraro-core/commit/f94aa9dc42f22e87fb9b2fde812ad6191d7f2563))
* **workflow:** add guard for PIP_CACHE_DIR to prevent empty string pollution ([#76](https://github.com/hdot123/infraro-core/issues/76)) ([fb6e88b](https://github.com/hdot123/infraro-core/commit/fb6e88b6d23825182a161e00eb20463a94ff579f))
* **workflow:** correct uv lock cache-dir parameter fallback (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#68](https://github.com/hdot123/infraro-core/issues/68)) ([4baaae0](https://github.com/hdot123/infraro-core/commit/4baaae0b9b9ec7ec1600954ed22adaa6a16fb1cd))
* **workflow:** correct uv lock cache-dir parameter fallback for real (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#69](https://github.com/hdot123/infraro-core/issues/69)) ([2e3e865](https://github.com/hdot123/infraro-core/commit/2e3e8655f026b50e6ba165f300adecfc07dce13e))
* **workflow:** fromJSON label passthrough for runner input ([#57](https://github.com/hdot123/infraro-core/issues/57)) ([f737c99](https://github.com/hdot123/infraro-core/commit/f737c99699bee85fc5a76a7f3626bc65cfc6bbe0))
* **workflow:** prevent empty UV_CACHE_DIR pollution in setup-venv action ([#75](https://github.com/hdot123/infraro-core/issues/75)) ([c6abd91](https://github.com/hdot123/infraro-core/commit/c6abd91a84936a97314eda0d7dbab715627f1891))
* **workflow:** remove --cache-dir parameter to fix uv lock error (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#71](https://github.com/hdot123/infraro-core/issues/71)) ([5cba44f](https://github.com/hdot123/infraro-core/commit/5cba44f53d5d34a382547979ad3902dc09182c85))
* **workflow:** schedule-safe runner default for scan/heartbeat runs-on ([#63](https://github.com/hdot123/infraro-core/issues/63)) ([758fe58](https://github.com/hdot123/infraro-core/commit/758fe5831984633e9f62bd22697ed8868cb6949d))
* **workflow:** use --no-cache flag to avoid cache-dir requirement (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#72](https://github.com/hdot123/infraro-core/issues/72)) ([5ea446d](https://github.com/hdot123/infraro-core/commit/5ea446d8e77912677016244eecae66b13b012a8f))
* **workflow:** use simplest possible cache-dir approach to fix --cache-dir error (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#70](https://github.com/hdot123/infraro-core/issues/70)) ([af6cde3](https://github.com/hdot123/infraro-core/commit/af6cde35b92c34270c105c8ba71aeacf4c62db29))
* 修复抑制契约测试三处硬编码值错误（scrutiny feature） ([#126](https://github.com/hdot123/infraro-core/issues/126)) ([596254c](https://github.com/hdot123/infraro-core/commit/596254cc5bf0767abf579f34a18aeb1c7b58d22c))


### Documentation

* **arch:** sync §1.2 physical tree to actual structure ([#140](https://github.com/hdot123/infraro-core/issues/140)) ([0196dcd](https://github.com/hdot123/infraro-core/commit/0196dcd631e10ea44b6f9a987ad30e07cbc99a32))
* **evidence:** add [REDACTED-HOST] runner layout inventory (7 instances) ([#147](https://github.com/hdot123/infraro-core/issues/147)) ([fe6f40a](https://github.com/hdot123/infraro-core/commit/fe6f40a5b950c90ecee6640586131f95d04e981a))
* **evidence:** channel-research-poc-redo corrected document - removed falsified PoC section, marked tests as not executed ([#149](https://github.com/hdot123/infraro-core/issues/149)) ([66a205d](https://github.com/hdot123/infraro-core/commit/66a205d9c6807f64371753f031ce1e8d5bc7617d))
* **evidence:** 归档 2026-09 审计防线加固验证产物（R6 终审链 15 份 + 各防线证据 + sha256 manifest） ([#143](https://github.com/hdot123/infraro-core/issues/143)) ([f6a7175](https://github.com/hdot123/infraro-core/commit/f6a717507e3f69beb10b4bedfd79403b2aa0a2e8))
* **flip:** 现状对齐——私有真源 + 公开镜像交付形态 ([#152](https://github.com/hdot123/infraro-core/issues/152)) ([91ab064](https://github.com/hdot123/infraro-core/commit/91ab064e5e96c8a3efbdf706803bcc852f72eff9))
* refresh engine entry doc to 2026-09 state ([#62](https://github.com/hdot123/infraro-core/issues/62)) ([8790bc7](https://github.com/hdot123/infraro-core/commit/8790bc770ab00afbdf6e18b218a85a641147df36))
* sync droid-review BYOM model section to new go-gateway chain ([#139](https://github.com/hdot123/infraro-core/issues/139)) ([3112a47](https://github.com/hdot123/infraro-core/commit/3112a47f6ab9e5ffaee92d40ce24299d5e19ea7f))
* 入口文档治理段落对齐终态 + 锁文件 relock ([#118](https://github.com/hdot123/infraro-core/issues/118)) ([01c8b6e](https://github.com/hdot123/infraro-core/commit/01c8b6ed9a4c71724eaeb40237d61db65afb6b4a))

## [0.20.0](https://github.com/hdot123/infraro-core/compare/v0.19.0...v0.20.0) (2026-09-28)


### Features

* **ci:** BYOM 注入 Worker CI_KEY 门禁头 x-ci-key（三段式凭证链同构） ([#161](https://github.com/hdot123/infraro-core/issues/161)) ([c6b8e0e](https://github.com/hdot123/infraro-core/commit/c6b8e0ef081f1a22abcb311df266dba6fa5f7b3a))
* **ci:** 私有仓全面切自建 runner（52 job 落私有自建池，零豁免） ([#153](https://github.com/hdot123/infraro-core/issues/153)) ([76993b7](https://github.com/hdot123/infraro-core/commit/76993b7df3efafeedd60c9aa847bdb1fcecce779))


### Bug Fixes

* **ci:** droid-review BYOM 切 provider-direct 网关端点，根治非流式 504 ([#158](https://github.com/hdot123/infraro-core/issues/158)) ([b59b966](https://github.com/hdot123/infraro-core/commit/b59b966d83c878b5dc98c08e76f2a3a403a046a3))
* **ci:** droid-review BYOM 模型切回 dynamic/droid-review（入口域由 droid-review-gateway Worker 接管） ([#160](https://github.com/hdot123/infraro-core/issues/160)) ([ca5fbf2](https://github.com/hdot123/infraro-core/commit/ca5fbf26cd17ebd9dcbd811e9e86cf4c47094b49))
* **ci:** droid-review-shards revert to self-hosted runner (depollution) ([#155](https://github.com/hdot123/infraro-core/issues/155)) ([064d610](https://github.com/hdot123/infraro-core/commit/064d6109ac0c020cf0566eb3700eb2440700620b))
* **ci:** QG checks:read + droid-review-shards hosted exemption ([#154](https://github.com/hdot123/infraro-core/issues/154)) ([814da72](https://github.com/hdot123/infraro-core/commit/814da724488b13e4d5d63381482d5142ef12eee9))


### Documentation

* **flip:** 现状对齐——私有真源 + 公开镜像交付形态 ([#152](https://github.com/hdot123/infraro-core/issues/152)) ([91ab064](https://github.com/hdot123/infraro-core/commit/91ab064e5e96c8a3efbdf706803bcc852f72eff9))

## [0.19.0](https://github.com/hdot123/infraro-core/compare/v0.18.9...v0.19.0) (2026-09-25)


### Features

* **ci:** add BYOM infrastructure (setup-byom-go-github + droid-review) ([#137](https://github.com/hdot123/infraro-core/issues/137)) ([4093315](https://github.com/hdot123/infraro-core/commit/409331586268c96d1d18c2b20c3719a5378b9426))
* **engine:** 审计防线加固四件套（接口门 fail-closed / liveness conclusion / 反向 import AST 锁 / 零红移序） ([#141](https://github.com/hdot123/infraro-core/issues/141)) ([bc810b7](https://github.com/hdot123/infraro-core/commit/bc810b71e339d67a2d3aec172919161747ba3f7f))


### Bug Fixes

* **branch-cleanup:** revalidate protected branches against remote before tracker write ([#131](https://github.com/hdot123/infraro-core/issues/131)) ([04af200](https://github.com/hdot123/infraro-core/commit/04af200deaa62154d64b545e58788aa7c6e053c4))
* **budget-guard:** auto-close stale window alert on recovery ([#130](https://github.com/hdot123/infraro-core/issues/130)) ([747ca70](https://github.com/hdot123/infraro-core/commit/747ca70b61011df7b1aae7a2c796988c01ddf3de))
* **docs:** 防线区块自含重写，移除悬空章节引用——不写字面文件名 ([#145](https://github.com/hdot123/infraro-core/issues/145)) ([57a8487](https://github.com/hdot123/infraro-core/commit/57a8487397de182fe9d517b6503ed5bfca6c4815))
* **engine:** liveness conclusion streak 穿透 self-heal 抑制链 + conclusion 覆盖三值 + 防线区块自含重写 ([#144](https://github.com/hdot123/infraro-core/issues/144)) ([1a32344](https://github.com/hdot123/infraro-core/commit/1a32344756fc03e8523bdf3ca0648df6e38638f4))
* **m5:** F10 readiness remediation - remove fabricated evidence, fix ruff, redesign emergency channel ([#150](https://github.com/hdot123/infraro-core/issues/150)) ([6ee7b48](https://github.com/hdot123/infraro-core/commit/6ee7b489fb0247efdf79738674ca97b88b40318c))
* **test:** VAL-FIX-006/VAL-FIX-003 测试锁加固 ([#146](https://github.com/hdot123/infraro-core/issues/146)) ([c6ab9a2](https://github.com/hdot123/infraro-core/commit/c6ab9a2b159556358ac0d9875f55957680369618))
* restore L117/L113 suppression and fix drift guard ast.walk coverage ([#127](https://github.com/hdot123/infraro-core/issues/127)) ([0882d5d](https://github.com/hdot123/infraro-core/commit/0882d5df2234632df9fe1c2bab134aa270c8c179))
* 修复抑制契约测试三处硬编码值错误（scrutiny feature） ([#126](https://github.com/hdot123/infraro-core/issues/126)) ([596254c](https://github.com/hdot123/infraro-core/commit/596254cc5bf0767abf579f34a18aeb1c7b58d22c))


### Code Refactoring

* **packs:** daily_audit 拆分为 5 个平铺私有模块 + 门面（含常驻契约测试与两份治理决策文档） ([#134](https://github.com/hdot123/infraro-core/issues/134)) ([a17ad26](https://github.com/hdot123/infraro-core/commit/a17ad260c51ced0e07dab515d74ff1c6ca06ed23))


### Documentation

* sync droid-review BYOM model section to new go-gateway chain ([#139](https://github.com/hdot123/infraro-core/issues/139)) ([3112a47](https://github.com/hdot123/infraro-core/commit/3112a47f6ab9e5ffaee92d40ce24299d5e19ea7f))
* **arch:** sync §1.2 physical tree to actual structure ([#140](https://github.com/hdot123/infraro-core/issues/140)) ([0196dcd](https://github.com/hdot123/infraro-core/commit/0196dcd631e10ea44b6f9a987ad30e07cbc99a32))
* **evidence:** add [REDACTED-HOST] runner layout inventory (7 instances) ([#147](https://github.com/hdot123/infraro-core/issues/147)) ([fe6f40a](https://github.com/hdot123/infraro-core/commit/fe6f40a5b950c90ecee6640586131f95d04e981a))
* **evidence:** channel-research-poc-redo corrected document - removed falsified PoC section, marked tests as not executed ([#149](https://github.com/hdot123/infraro-core/issues/149)) ([66a205d](https://github.com/hdot123/infraro-core/commit/66a205d9c6807f64371753f031ce1e8d5bc7617d))
* **evidence:** 归档 2026-09 审计防线加固验证产物（R6 终审链 15 份 + 各防线证据 + sha256 manifest） ([#143](https://github.com/hdot123/infraro-core/issues/143)) ([f6a7175](https://github.com/hdot123/infraro-core/commit/f6a717507e3f69beb10b4bedfd79403b2aa0a2e8))


### Miscellaneous

* **ci:** bump actions/upload-artifact from v5 to v7.0.1 ([#124](https://github.com/hdot123/infraro-core/issues/124)) ([3477790](https://github.com/hdot123/infraro-core/commit/34777902551ad8dbdbaa47c22cf72d2f489d7e9a))
* **deps:** update ruff requirement from >=0.16.7 to >=0.16.8 ([#133](https://github.com/hdot123/infraro-core/issues/133)) ([9d8ab24](https://github.com/hdot123/infraro-core/commit/9d8ab244a2ac75650018c4226b9c92077bde562c))
* **governance:** 架构分层 v3 步骤 1-3 治理基线（安全最小集 + 真源登记 + 归类声明） ([#132](https://github.com/hdot123/infraro-core/issues/132)) ([911effd](https://github.com/hdot123/infraro-core/commit/911effd873e541f9cc915036242a560cc0811a6d))
* **review:** bump droid exec auto level low → medium in shard runner ([#138](https://github.com/hdot123/infraro-core/issues/138)) ([b6b2d73](https://github.com/hdot123/infraro-core/commit/b6b2d730a888944dd2b3e01802e7ef1497bcb16b))

## [0.18.9](https://github.com/hdot123/infraro-core/compare/v0.18.8...v0.18.9) (2026-09-19)


### Bug Fixes

* **ci:** 分支清理 caller 与模板的 secret 引用大小写收敛 ([#116](https://github.com/hdot123/infraro-core/issues/116)) ([3e77833](https://github.com/hdot123/infraro-core/commit/3e77833f37a8bb417a68c5d30ebbdde67f244ada))
* **trigger-error-droid:** update fallback path from ~/memory to ~/infraro-core ([#81](https://github.com/hdot123/infraro-core/issues/81)) ([ccfda3c](https://github.com/hdot123/infraro-core/commit/ccfda3c18439f8d880120135c5c3dfff47fbc5b6))
* **webhook:** update repository references from hdot123-org/memory to hdot123/infraro-core ([#80](https://github.com/hdot123/infraro-core/issues/80)) ([f94aa9d](https://github.com/hdot123/infraro-core/commit/f94aa9dc42f22e87fb9b2fde812ad6191d7f2563))


### Documentation

* 入口文档治理段落对齐终态 + 锁文件 relock ([#118](https://github.com/hdot123/infraro-core/issues/118)) ([01c8b6e](https://github.com/hdot123/infraro-core/commit/01c8b6ed9a4c71724eaeb40237d61db65afb6b4a))

## [0.18.8](https://github.com/hdot123/infraro-core/compare/v0.18.7...v0.18.8) (2026-09-18)


### Bug Fixes

* Provide explicit cache-dir for uv lock command (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#65](https://github.com/hdot123/infraro-core/issues/65)) ([b316d05](https://github.com/hdot123/infraro-core/commit/b316d0589017a5f5172d91ef4a92883895e697a4))
* **workflow:** add guard for PIP_CACHE_DIR to prevent empty string pollution ([#76](https://github.com/hdot123/infraro-core/issues/76)) ([fb6e88b](https://github.com/hdot123/infraro-core/commit/fb6e88b6d23825182a161e00eb20463a94ff579f))
* **workflow:** correct uv lock cache-dir parameter fallback (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#68](https://github.com/hdot123/infraro-core/issues/68)) ([4baaae0](https://github.com/hdot123/infraro-core/commit/4baaae0b9b9ec7ec1600954ed22adaa6a16fb1cd))
* **workflow:** correct uv lock cache-dir parameter fallback for real (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#69](https://github.com/hdot123/infraro-core/issues/69)) ([2e3e865](https://github.com/hdot123/infraro-core/commit/2e3e8655f026b50e6ba165f300adecfc07dce13e))
* **workflow:** prevent empty UV_CACHE_DIR pollution in setup-venv action ([#75](https://github.com/hdot123/infraro-core/issues/75)) ([c6abd91](https://github.com/hdot123/infraro-core/commit/c6abd91a84936a97314eda0d7dbab715627f1891))
* **workflow:** remove --cache-dir parameter to fix uv lock error (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#71](https://github.com/hdot123/infraro-core/issues/71)) ([5cba44f](https://github.com/hdot123/infraro-core/commit/5cba44f53d5d34a382547979ad3902dc09182c85))
* **workflow:** schedule-safe runner default for scan/heartbeat runs-on ([#63](https://github.com/hdot123/infraro-core/issues/63)) ([758fe58](https://github.com/hdot123/infraro-core/commit/758fe5831984633e9f62bd22697ed8868cb6949d))
* **workflow:** use --no-cache flag to avoid cache-dir requirement (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#72](https://github.com/hdot123/infraro-core/issues/72)) ([5ea446d](https://github.com/hdot123/infraro-core/commit/5ea446d8e77912677016244eecae66b13b012a8f))
* **workflow:** use simplest possible cache-dir approach to fix --cache-dir error (PR [#64](https://github.com/hdot123/infraro-core/issues/64)) ([#70](https://github.com/hdot123/infraro-core/issues/70)) ([af6cde3](https://github.com/hdot123/infraro-core/commit/af6cde35b92c34270c105c8ba71aeacf4c62db29))


### Documentation

* refresh engine entry doc to 2026-09 state ([#62](https://github.com/hdot123/infraro-core/issues/62)) ([8790bc7](https://github.com/hdot123/infraro-core/commit/8790bc770ab00afbdf6e18b218a85a641147df36))

## [0.18.7](https://github.com/hdot123/infraro-core/compare/v0.18.6...v0.18.7) (2026-09-17)


### Bug Fixes

* **workflow:** fromJSON label passthrough for runner input ([#57](https://github.com/hdot123/infraro-core/issues/57)) ([f737c99](https://github.com/hdot123/infraro-core/commit/f737c99699bee85fc5a76a7f3626bc65cfc6bbe0))

## [0.18.6](https://github.com/hdot123/infraro-core/compare/v0.18.6...v0.18.6) (2026-09-17)


### Bug Fixes

* **workflow:** fromJSON label passthrough for runner input ([#57](https://github.com/hdot123/infraro-core/issues/57)) ([f737c99](https://github.com/hdot123/infraro-core/commit/f737c99699bee85fc5a76a7f3626bc65cfc6bbe0))

## [0.18.6](https://github.com/hdot123/infraro-core/compare/v0.18.5...v0.18.6) (2026-09-17)


### Features

* **heartbeat:** scanner_workflow input for consumer scanner filename override (r38) ([#53](https://github.com/hdot123/infraro-core/issues/53)) ([30b6e50](https://github.com/hdot123/infraro-core/commit/30b6e5032022e799f7208e94e0ac9db179783942))
* **workflow:** add runner input and dispatch guard for consumer-slot-finalization ([#54](https://github.com/hdot123/infraro-core/issues/54)) ([df0ee1b](https://github.com/hdot123/infraro-core/commit/df0ee1b0bcad10fb68d6324e44e02bc631ff3d8c))


### Bug Fixes

* Engine main redfix relock fixture drift ([#49](https://github.com/hdot123/infraro-core/issues/49)) ([48190b4](https://github.com/hdot123/infraro-core/commit/48190b49a15d6e203cb5f2172bb894e49f6c6a8f))
* **governance:** align F8 ruleset contract with r34b adjudicated terminal state ([#52](https://github.com/hdot123/infraro-core/issues/52)) ([d1bd3e3](https://github.com/hdot123/infraro-core/commit/d1bd3e38b6aaa568a07b9fe647b8f695a91c3fdb))

## [0.18.5](https://github.com/hdot123/infraro-core/compare/v0.18.4...v0.18.5) (2026-09-16)


### Features

* **config:** add release-as 0.18.5 to fix version calculation ([#45](https://github.com/hdot123/infraro-core/issues/45)) ([9d12b66](https://github.com/hdot123/infraro-core/commit/9d12b66a6098290bfb57316d9d09da22f7a6634e))
* engine-substrate-boundary - desensitize IP whitelists and host paths ([#26](https://github.com/hdot123/infraro-core/issues/26)) ([0c92d34](https://github.com/hdot123/infraro-core/commit/0c92d34bbe44dc943a42362d1e340d833b9e31ab))
* **engine:** snake-only convergence for workflow_call inputs/secrets ([#32](https://github.com/hdot123/infraro-core/issues/32)) ([c61f798](https://github.com/hdot123/infraro-core/commit/c61f7985a131b0d2f0ad4b46a975e8ce010a0f77))
* substrate gate suite (0-4) for engine repository ([#21](https://github.com/hdot123/infraro-core/issues/21)) ([7a82aef](https://github.com/hdot123/infraro-core/commit/7a82aefbaed732124ee6681902c50788d376c2cd))


### Bug Fixes

* complete substrate-r1-fix-boundary by registering .github/ runner mentions ([#29](https://github.com/hdot123/infraro-core/issues/29)) ([3c2b1b2](https://github.com/hdot123/infraro-core/commit/3c2b1b235957a3952a851440962a65eaf33100ea))
* **gh-proxy:** align IP placeholder literal to unblock contract tests ([#30](https://github.com/hdot123/infraro-core/issues/30)) ([a87c81c](https://github.com/hdot123/infraro-core/commit/a87c81ce86a81c6c8e0d21e0e064cf9e06cf06e2))
* remove release-as line to unstick v0.18.5 release ([#40](https://github.com/hdot123/infraro-core/issues/40)) ([34f9d19](https://github.com/hdot123/infraro-core/commit/34f9d19c07ccb9a55288edfda5f3466f6a8bb45b))
* **substrate:** gh-proxy comma-separated ALLOWED_IPS + file-level gate3 exposure stock ([#31](https://github.com/hdot123/infraro-core/issues/31)) ([bc2eedf](https://github.com/hdot123/infraro-core/commit/bc2eedfa4138a96579c77b14da45f772d1ae16b4))

## [0.18.4](https://github.com/hdot123/infraro-core/compare/v0.18.4...v0.18.4) (2026-09-16)


### Features

* engine-substrate-boundary - desensitize IP whitelists and host paths ([#26](https://github.com/hdot123/infraro-core/issues/26)) ([0c92d34](https://github.com/hdot123/infraro-core/commit/0c92d34bbe44dc943a42362d1e340d833b9e31ab))
* **engine:** snake-only convergence for workflow_call inputs/secrets ([#32](https://github.com/hdot123/infraro-core/issues/32)) ([c61f798](https://github.com/hdot123/infraro-core/commit/c61f7985a131b0d2f0ad4b46a975e8ce010a0f77))
* substrate gate suite (0-4) for engine repository ([#21](https://github.com/hdot123/infraro-core/issues/21)) ([7a82aef](https://github.com/hdot123/infraro-core/commit/7a82aefbaed732124ee6681902c50788d376c2cd))


### Bug Fixes

* complete substrate-r1-fix-boundary by registering .github/ runner mentions ([#29](https://github.com/hdot123/infraro-core/issues/29)) ([3c2b1b2](https://github.com/hdot123/infraro-core/commit/3c2b1b235957a3952a851440962a65eaf33100ea))
* **gh-proxy:** align IP placeholder literal to unblock contract tests ([#30](https://github.com/hdot123/infraro-core/issues/30)) ([a87c81c](https://github.com/hdot123/infraro-core/commit/a87c81ce86a81c6c8e0d21e0e064cf9e06cf06e2))
* **substrate:** gh-proxy comma-separated ALLOWED_IPS + file-level gate3 exposure stock ([#31](https://github.com/hdot123/infraro-core/issues/31)) ([bc2eedf](https://github.com/hdot123/infraro-core/commit/bc2eedfa4138a96579c77b14da45f772d1ae16b4))

## [0.18.4](https://github.com/hdot123/infraro-core/compare/v0.18.4...v0.18.4) (2026-09-15)


### Features

* engine-substrate-boundary - desensitize IP whitelists and host paths ([#26](https://github.com/hdot123/infraro-core/issues/26)) ([0c92d34](https://github.com/hdot123/infraro-core/commit/0c92d34bbe44dc943a42362d1e340d833b9e31ab))
* substrate gate suite (0-4) for engine repository ([#21](https://github.com/hdot123/infraro-core/issues/21)) ([7a82aef](https://github.com/hdot123/infraro-core/commit/7a82aefbaed732124ee6681902c50788d376c2cd))


### Bug Fixes

* complete substrate-r1-fix-boundary by registering .github/ runner mentions ([#29](https://github.com/hdot123/infraro-core/issues/29)) ([3c2b1b2](https://github.com/hdot123/infraro-core/commit/3c2b1b235957a3952a851440962a65eaf33100ea))
* **gh-proxy:** align IP placeholder literal to unblock contract tests ([#30](https://github.com/hdot123/infraro-core/issues/30)) ([a87c81c](https://github.com/hdot123/infraro-core/commit/a87c81ce86a81c6c8e0d21e0e064cf9e06cf06e2))
* **substrate:** gh-proxy comma-separated ALLOWED_IPS + file-level gate3 exposure stock ([#31](https://github.com/hdot123/infraro-core/issues/31)) ([bc2eedf](https://github.com/hdot123/infraro-core/commit/bc2eedfa4138a96579c77b14da45f772d1ae16b4))

## [0.18.4](https://github.com/hdot123/infraro-core/compare/v0.18.4...v0.18.4) (2026-09-14)


### Features

* engine-substrate-boundary - desensitize IP whitelists and host paths ([#26](https://github.com/hdot123/infraro-core/issues/26)) ([0c92d34](https://github.com/hdot123/infraro-core/commit/0c92d34bbe44dc943a42362d1e340d833b9e31ab))
* substrate gate suite (0-4) for engine repository ([#21](https://github.com/hdot123/infraro-core/issues/21)) ([7a82aef](https://github.com/hdot123/infraro-core/commit/7a82aefbaed732124ee6681902c50788d376c2cd))


### Bug Fixes

* complete substrate-r1-fix-boundary by registering .github/ runner mentions ([#29](https://github.com/hdot123/infraro-core/issues/29)) ([3c2b1b2](https://github.com/hdot123/infraro-core/commit/3c2b1b235957a3952a851440962a65eaf33100ea))
* **gh-proxy:** align IP placeholder literal to unblock contract tests ([#30](https://github.com/hdot123/infraro-core/issues/30)) ([a87c81c](https://github.com/hdot123/infraro-core/commit/a87c81ce86a81c6c8e0d21e0e064cf9e06cf06e2))
* **substrate:** gh-proxy comma-separated ALLOWED_IPS + file-level gate3 exposure stock ([#31](https://github.com/hdot123/infraro-core/issues/31)) ([bc2eedf](https://github.com/hdot123/infraro-core/commit/bc2eedfa4138a96579c77b14da45f772d1ae16b4))

## [0.18.4](https://github.com/hdot123/infraro-core/compare/v0.18.4...v0.18.4) (2026-09-13)


### Features

* engine-substrate-boundary - desensitize IP whitelists and host paths ([#26](https://github.com/hdot123/infraro-core/issues/26)) ([0c92d34](https://github.com/hdot123/infraro-core/commit/0c92d34bbe44dc943a42362d1e340d833b9e31ab))
* substrate gate suite (0-4) for engine repository ([#21](https://github.com/hdot123/infraro-core/issues/21)) ([7a82aef](https://github.com/hdot123/infraro-core/commit/7a82aefbaed732124ee6681902c50788d376c2cd))

## [0.18.4](https://github.com/hdot123/infraro-core/compare/v0.18.4...v0.18.4) (2026-09-13)


### Features

* add version gate to shellcheck Layer-1 step mirroring actionlint ([#7](https://github.com/hdot123/infraro-core/issues/7)) ([8a0476f](https://github.com/hdot123/infraro-core/commit/8a0476f4087b4cda9646a08199fa30bcfc76e8a5))
* import engine at 0.18.4 baseline with personal-account rewiring ([#2](https://github.com/hdot123/infraro-core/issues/2)) ([3695445](https://github.com/hdot123/infraro-core/commit/3695445b1d8df8997de35d39256ffe596d229c8c))
* update governance contract tests to match v3 expectations ([#5](https://github.com/hdot123/infraro-core/issues/5)) ([1f4a458](https://github.com/hdot123/infraro-core/commit/1f4a458fa0b2282e88543f53faf4444039b2ce0f))


### Bug Fixes

* add release-as 0.18.4 and setup-uv step for release-please workflow ([#11](https://github.com/hdot123/infraro-core/issues/11)) ([640ed4c](https://github.com/hdot123/infraro-core/commit/640ed4c781b61d62ca262ba4fd824cf0e799d000))
* Apply F2 CI fixes round 3 ([#3](https://github.com/hdot123/infraro-core/issues/3)) ([9a7b1a7](https://github.com/hdot123/infraro-core/commit/9a7b1a79577eff38bc97b7b7f64f73e10c87c35d))
* fetch-depth 0 for QA full-history contract tests ([#6](https://github.com/hdot123/infraro-core/issues/6)) ([cbd4af9](https://github.com/hdot123/infraro-core/commit/cbd4af9264f3130f689ebe1c10fb43eacb11d83c))

## [0.18.3](https://github.com/hdot123/infraro-core/compare/v0.18.2...v0.18.3) (2026-09-11)


### Bug Fixes

* **ci:** 漂移门禁跳过 CI runner，mission 沙箱 HOME 不作比对基准 ([#290](https://github.com/hdot123/infraro-core/issues/290)) ([f702b2b](https://github.com/hdot123/infraro-core/commit/f702b2b72a53173f12b9db0243e6d9e3c67a4032))
* droid-task 执行器兜底修复与 team 级并发护栏 ([#285](https://github.com/hdot123/infraro-core/issues/285)) ([01ff273](https://github.com/hdot123/infraro-core/commit/01ff2739f586335f1a174ac15b259d5885c767ad))

## [0.18.2](https://github.com/hdot123/infraro-core/compare/v0.18.1...v0.18.2) (2026-09-11)


### Bug Fixes

* 修复 webhook 脚本 1Password Linear 凭据死引用（404） ([#284](https://github.com/hdot123/infraro-core/issues/284)) ([d93a3f6](https://github.com/hdot123/infraro-core/commit/d93a3f69dcb99af14f523820d9a4a04594548ae9))

## [0.18.1](https://github.com/hdot123/infraro-core/compare/v0.18.0...v0.18.1) (2026-09-10)


### Documentation

* **readme:** add governance deliverables visibility ([#282](https://github.com/hdot123/infraro-core/issues/282)) ([1d7d491](https://github.com/hdot123/infraro-core/commit/1d7d49141f21a35f89710dce7550b1c0464dbed8))

## [0.18.0](https://github.com/hdot123/infraro-core/compare/v0.17.0...v0.18.0) (2026-09-09)


### Features

* add governance-playbook feature ([#277](https://github.com/hdot123/infraro-core/issues/277)) ([7e73a41](https://github.com/hdot123/infraro-core/commit/7e73a413d0f60dddb39639892116850417eeb598))
* **governance:** add residual as-code templates and 3-repo correction plan ([#278](https://github.com/hdot123/infraro-core/issues/278)) ([4ca5e66](https://github.com/hdot123/infraro-core/commit/4ca5e6635c9da93def180318b2acb478fbdb0d2e))


### Bug Fixes

* **governance:** M2 scrutiny round 1 blocking + mechanical fixes ([#279](https://github.com/hdot123/infraro-core/issues/279)) ([ca81bab](https://github.com/hdot123/infraro-core/commit/ca81babc9d42bd3330768cae5eaa23f939e3f91d))
* **governance:** VAL-SPEC-016 双侧修复 + 非阻断文档缺陷修复 ([#280](https://github.com/hdot123/infraro-core/issues/280)) ([a48f0f1](https://github.com/hdot123/infraro-core/commit/a48f0f15cd2515cb4ce7f305348094607c95319c))

## [0.17.0](https://github.com/hdot123/infraro-core/compare/v0.16.1...v0.17.0) (2026-09-09)


### Features

* **autofix:** add notify-only failure filter ([#270](https://github.com/hdot123/infraro-core/issues/270)) ([3f70da4](https://github.com/hdot123/infraro-core/commit/3f70da4ac27382b77212ac48207658fd989b11dc))
* **executor:** 执行器宿主仓自检出 + 目标仓子目录检出 ([#271](https://github.com/hdot123/infraro-core/issues/271)) ([bcdcb8f](https://github.com/hdot123/infraro-core/commit/bcdcb8fbe2f386078bdd12d052d3b4d063b051f6))
* **executor:** 统一执行器 — droid-task.yml + setup-droid-byok composite + 契约测试 ([#268](https://github.com/hdot123/infraro-core/issues/268)) ([e37cef4](https://github.com/hdot123/infraro-core/commit/e37cef4b7b2e1ff82548f137f83d9e42f3635f5a))
* P0-A watchdog source awareness ([#269](https://github.com/hdot123/infraro-core/issues/269)) ([996922b](https://github.com/hdot123/infraro-core/commit/996922b0cd6df8c18615ec437e5ba7e234e693d7))

## [0.16.1](https://github.com/hdot123/infraro-core/compare/v0.16.0...v0.16.1) (2026-09-08)


### Bug Fixes

* **branch-cleanup:** 退休 INFRA-893 追踪的四个 mencbo 保护分支 (INFRA-893) ([#266](https://github.com/hdot123/infraro-core/issues/266)) ([38dcd88](https://github.com/hdot123/infraro-core/commit/38dcd887dd7464ac1f521dfb1f8d5c4c5a757473))

## [0.16.0](https://github.com/hdot123/infraro-core/compare/v0.15.2...v0.16.0) (2026-09-08)


### Features

* **ci:** add BYOK smoke job (bailian coding endpoint) ([#253](https://github.com/hdot123/infraro-core/issues/253)) ([07f5747](https://github.com/hdot123/infraro-core/commit/07f57476bc39843c1bcfef8664b700798fd0b43b))
* **ci:** add droid runner pilot phase-1 smoke workflow ([#252](https://github.com/hdot123/infraro-core/issues/252)) ([5f6eb20](https://github.com/hdot123/infraro-core/commit/5f6eb207afd0d7ab075486146f731c60f864033d))
* **ci:** add droid-autofix workflow ([#256](https://github.com/hdot123/infraro-core/issues/256)) ([732ae2d](https://github.com/hdot123/infraro-core/commit/732ae2d236ea8f927b439a45dd358e6c31979c26))


### Documentation

* note fork-PR rejection policy in droid-review (v0.15.2) ([#255](https://github.com/hdot123/infraro-core/issues/255)) ([5c31db2](https://github.com/hdot123/infraro-core/commit/5c31db2043043ec754a0f95773cd53a4fe295d86))

## [0.15.2](https://github.com/hdot123/infraro-core/compare/v0.15.1...v0.15.2) (2026-09-08)


### Bug Fixes

* **security:** fail-closed fork guard for droid-review chains ([#250](https://github.com/hdot123/infraro-core/issues/250)) ([0d0bdca](https://github.com/hdot123/infraro-core/commit/0d0bdca4e9b0c4fde3d5edad76ef4c8b489f5e47))

## [0.15.1](https://github.com/hdot123/infraro-core/compare/v0.15.0...v0.15.1) (2026-09-07)


### Bug Fixes

* **engine:** shards 引擎 checkout 纳入 SHA 真源 + 审计仓默认链 + 删 CI 空转步 ([#246](https://github.com/hdot123/infraro-core/issues/246)) ([227e974](https://github.com/hdot123/infraro-core/commit/227e974301aeb8e80cce60f12298922305d40cf8))

## [0.15.0](https://github.com/hdot123/infraro-core/compare/v0.14.0...v0.15.0) (2026-09-06)


### Features

* **engine:** decouple engine delivery from consumer language ([#243](https://github.com/hdot123/infraro-core/issues/243)) ([24b3e4f](https://github.com/hdot123/infraro-core/commit/24b3e4ff759879b2221b422ab6d5007b839ad1af))

## [0.14.0](https://github.com/hdot123/infraro-core/compare/v0.13.0...v0.14.0) (2026-09-06)


### Features

* **webhook-scripts:** 漂移门禁三态实现与单测 ([#228](https://github.com/hdot123/infraro-core/issues/228)) ([af754ae](https://github.com/hdot123/infraro-core/commit/af754aec13c9155c035f268bbc8598dd70eaad84))


### Bug Fixes

* **cf:** 存档技术性去激活 routes 块 + 契约测试升级 (VAL-CF-001) ([#230](https://github.com/hdot123/infraro-core/issues/230)) ([d91e0ae](https://github.com/hdot123/infraro-core/commit/d91e0ae9c6d3661bc8f17cb98ffd785558883b68))
* **engine:** add cross-run dedup to publish_findings (VAL-DEDUP-001) ([#229](https://github.com/hdot123/infraro-core/issues/229)) ([abeb68c](https://github.com/hdot123/infraro-core/commit/abeb68c0899fe26cbb00a2e676d9e9a31e148600))
* **engine:** treat jsonl empty stdout at exit 0 as zero findings ([#241](https://github.com/hdot123/infraro-core/issues/241)) ([8b010aa](https://github.com/hdot123/infraro-core/commit/8b010aac7524364ee80bcb24dd0d8a56e5810650))
* **gate:** 修复分页守卫死代码 + 归因勘误落地 (M3 scrutiny 非阻塞项收口) ([#231](https://github.com/hdot123/infraro-core/issues/231)) ([6ffed5a](https://github.com/hdot123/infraro-core/commit/6ffed5aa14eeb8424996edd6546e8bb229a0c02e))
* **test:** 修复测试参数 bug + 扩充分页场景测试至 31+ 条 ([#235](https://github.com/hdot123/infraro-core/issues/235)) ([848ab5f](https://github.com/hdot123/infraro-core/commit/848ab5f0c5d2e797e8584f706a5011c918bc261f))
* **workflow:** 修正两处失实 pin 注释 v0.13.0 → post-v0.13.0 (INFRA-778) ([#236](https://github.com/hdot123/infraro-core/issues/236)) ([2b43b97](https://github.com/hdot123/infraro-core/commit/2b43b974c621170e2cceee06713243f2b79e7063))


### Documentation

* 完善 README 开发文档 + 修正裁决文档证据归属 + 标记废弃章节 ([#240](https://github.com/hdot123/infraro-core/issues/240)) ([6c8b14a](https://github.com/hdot123/infraro-core/commit/6c8b14a78822470e932007d9a3feb7a4a7a88ad1))

## [0.13.0](https://github.com/hdot123/infraro-core/compare/v0.12.0...v0.13.0) (2026-09-05)


### Features

* **webhook-scripts:** 收编 write_comment.py + 修正 trigger-ci-droid 误导注释 ([#226](https://github.com/hdot123/infraro-core/issues/226)) ([38f720a](https://github.com/hdot123/infraro-core/commit/38f720a55e57e0820a89d81562539d1f14b8038a))


### Bug Fixes

* **gate:** 修复引擎 gate 三缺陷——自排除+具名打印+落盘 jq (INFRA-767) ([#224](https://github.com/hdot123/infraro-core/issues/224)) ([0bcb45b](https://github.com/hdot123/infraro-core/commit/0bcb45b612c4d7eef102741ffcc4be2468565f79))

## [0.12.0](https://github.com/hdot123/infraro-core/compare/v0.11.1...v0.12.0) (2026-09-05)


### Features

* **release:** add error isolation and timeout handling ([#215](https://github.com/hdot123/infraro-core/issues/215)) ([6cfd4d3](https://github.com/hdot123/infraro-core/commit/6cfd4d34b55d15c31b6e82ba8a3ed8c25b569896))
* **webhook:** 新增 trigger-release.sh 发版公告触发脚本 (INFRA-753) ([#213](https://github.com/hdot123/infraro-core/issues/213)) ([35459d0](https://github.com/hdot123/infraro-core/commit/35459d00144fbf9f86e8465144fb3d2242ea8443))
* 实现轮询触发面 poll-releases.sh 与文档同步 ([#219](https://github.com/hdot123/infraro-core/issues/219)) ([fbf4630](https://github.com/hdot123/infraro-core/commit/fbf463058ccbe48e67d18aba4670453f4bba4a4c))
* 新增 release-announce 工作流与契约测试 (INFRA-754) ([#212](https://github.com/hdot123/infraro-core/issues/212)) ([5bb512a](https://github.com/hdot123/infraro-core/commit/5bb512ae01bd7e77a70ea17412d272493eb1e5b7))


### Bug Fixes

* **announce:** 支持 Cloudflare Access Service Token 可选头 + onboarding 三处纠偏 ([#218](https://github.com/hdot123/infraro-core/issues/218)) ([89df0e8](https://github.com/hdot123/infraro-core/commit/89df0e86acd040705e9219b381544164109d1393))
* **poll:** 加固 poll-releases.sh 自举失败语义与哨兵机制 (INFRA-762) ([#220](https://github.com/hdot123/infraro-core/issues/220)) ([f5668ca](https://github.com/hdot123/infraro-core/commit/f5668cafcb8014fb46e20a2944e85c8e48b8a438))
* **webhook:** select_consumers() 对 repoPath 做 os.path.expanduser 展开 (INFRA-758) ([#216](https://github.com/hdot123/infraro-core/issues/216)) ([2a10205](https://github.com/hdot123/infraro-core/commit/2a1020508983799633c5308239969489c52f2e2b))


### Documentation

* README 增加发版公告链路与轮询触发面说明 (INFRA-764) ([#222](https://github.com/hdot123/infraro-core/issues/222)) ([f075d3a](https://github.com/hdot123/infraro-core/commit/f075d3aab4b49d4fb8f380c5b646d5eae611ca70))
* 固化发版公告接入标准与文档契约测试 (INFRA-760) ([#217](https://github.com/hdot123/infraro-core/issues/217)) ([c92de37](https://github.com/hdot123/infraro-core/commit/c92de3747f392bc007de4e85329179c2acf9ea38))
* 固化权限同步守则 (INFRA-764) ([#221](https://github.com/hdot123/infraro-core/issues/221)) ([161b9d0](https://github.com/hdot123/infraro-core/commit/161b9d0e0ba103432d0437c570b6b23691045381))

## [0.11.1](https://github.com/hdot123/infraro-core/compare/v0.11.0...v0.11.1) (2026-09-04)


### Bug Fixes

* **workflow:** branch-cleanup 自仓 action pin 补 bump 至 PR [#198](https://github.com/hdot123/infraro-core/issues/198) squash SHA，修复 freshness 契约红 (INFRA-737) ([#199](https://github.com/hdot123/infraro-core/issues/199)) ([442abb5](https://github.com/hdot123/infraro-core/commit/442abb577a4690455be53875b1b52d5645657783))


### Documentation

* **cf-worker:** wangguan 网关接管后文档与守卫对齐（契约测试墓碑化） ([#196](https://github.com/hdot123/infraro-core/issues/196)) ([8068886](https://github.com/hdot123/infraro-core/commit/80688864bb5e50230d51bbef43ca821115e8b915))
* README 对齐引擎迁移终态 ([#201](https://github.com/hdot123/infraro-core/issues/201)) ([fc83128](https://github.com/hdot123/infraro-core/commit/fc831286f83598f1c9100c947dd776d440736e92))
* README 补齐引擎迁移终态遗漏面 (INFRA-739) ([#202](https://github.com/hdot123/infraro-core/issues/202)) ([d3a013d](https://github.com/hdot123/infraro-core/commit/d3a013d267115d955fb0ad8eba39d39787baf5d5))

## [0.11.0](https://github.com/hdot123/infraro-core/compare/v0.10.0...v0.11.0) (2026-09-02)


### Features

* **cf-worker:** 四通道入站认证 + /webhook/posthog-error fail-closed 收紧（无路由行为变更） ([#190](https://github.com/hdot123/infraro-core/issues/190)) ([df56b5b](https://github.com/hdot123/infraro-core/commit/df56b5bd3cafa33b0358d17204284a2805e14cde))


### Bug Fixes

* **cf-worker:** M4 scrutiny 轮 1 移交修复（无路由行为变更） ([#186](https://github.com/hdot123/infraro-core/issues/186)) ([8ab4f1f](https://github.com/hdot123/infraro-core/commit/8ab4f1fdd515e9b055e9ca4b3127ff3159fb5fe8))
* **cf-worker:** 通道3改读 Linear-Signature 头名并锁定生产路由形状 ([#191](https://github.com/hdot123/infraro-core/issues/191)) ([4f5c73e](https://github.com/hdot123/infraro-core/commit/4f5c73e157fcff799c20037ca469937f115c901a))

## [0.10.0](https://github.com/hdot123/infraro-core/compare/v0.9.0...v0.10.0) (2026-09-02)


### Features

* **cf-worker:** gh-proxy 私有仓 PAT 注入 + 三层门禁版本化 ([#180](https://github.com/hdot123/infraro-core/issues/180)) ([c0ea2c7](https://github.com/hdot123/infraro-core/commit/c0ea2c7e4c6af0d61a2b874f48ab5805764da5f8))
* **cf-worker:** unified parity round 3 ([#184](https://github.com/hdot123/infraro-core/issues/184)) ([712a267](https://github.com/hdot123/infraro-core/commit/712a267fd5b7af8802cfdebab3e2a774e46034b2))


### Bug Fixes

* **release:** relock 步骤分支探测改用 gh 查询修复永久空跳过 ([#177](https://github.com/hdot123/infraro-core/issues/177)) ([536ec26](https://github.com/hdot123/infraro-core/commit/536ec26ba0d8ba1fd1c0551350bccdffe44fda86))

## [0.9.0](https://github.com/hdot123/infraro-core/compare/v0.8.0...v0.9.0) (2026-09-01)


### Features

* **ci:** add set -euo pipefail to notify job run blocks ([#151](https://github.com/hdot123/infraro-core/issues/151)) ([3c0073b](https://github.com/hdot123/infraro-core/commit/3c0073b4282ca67b7d5424411e5e13d9bbe88a7e))
* **platform:** F7 repo 级 Actions 平台策略锁定 (VAL-M3-001~012) ([#164](https://github.com/hdot123/infraro-core/issues/164)) ([e59d127](https://github.com/hdot123/infraro-core/commit/e59d12750debc1f0e4951bc036ef5a144739d69a))
* **platform:** F8 Rulesets 迁移与合并设置闭环 (VAL-M3-013~023) ([#166](https://github.com/hdot123/infraro-core/issues/166)) ([b1fb69f](https://github.com/hdot123/infraro-core/commit/b1fb69fb7802159f43c7e276b862e74a4b165254))


### Bug Fixes

* **infra:** uv.lock 根包版本对齐至 0.8.0 ([#163](https://github.com/hdot123/infraro-core/issues/163)) ([1e28fc4](https://github.com/hdot123/infraro-core/commit/1e28fc403342765508e0578df5bbdb31700c8b6f))
* **release:** uv.lock 根包版本守护与 Release PR 自动 relock (INFRA-712) ([#165](https://github.com/hdot123/infraro-core/issues/165)) ([e997363](https://github.com/hdot123/infraro-core/commit/e997363033979f25ede50a170c32b52abba31dd0))
* **workflow:** 恢复引擎仓自扫 evolution 定时触发面 (INFRA-717) ([#173](https://github.com/hdot123/infraro-core/issues/173)) ([d2db025](https://github.com/hdot123/infraro-core/commit/d2db0254b8130975d018d12bfc93a88b611bb93b))

## [0.8.0](https://github.com/hdot123/infraro-core/compare/v0.7.2...v0.8.0) (2026-08-31)


### Features

* **ci:** notify-ci-complete payload 补 run_url 字段 (INFRA-690) ([#139](https://github.com/hdot123/infraro-core/issues/139)) ([cde4139](https://github.com/hdot123/infraro-core/commit/cde41395ee00c2eadfddf00bc7cbcd2df4e39ae6))
* **workflow:** F5 bash 容错统一 + PRT 安全面审计 (VAL-M2-201~210) ([#138](https://github.com/hdot123/infraro-core/issues/138)) ([4d9bb3a](https://github.com/hdot123/infraro-core/commit/4d9bb3a92e780cd72a4ea1c630d418b30cfd134b))
* **workflow:** SHA 锁定所有外部 action 引用 (F3) ([#125](https://github.com/hdot123/infraro-core/issues/125)) ([9569b19](https://github.com/hdot123/infraro-core/commit/9569b191e15b7be4a7d8cf1b3276049a69f181bd))


### Bug Fixes

* add notify-ci-complete job to notify n8n after CI completion ([#137](https://github.com/hdot123/infraro-core/issues/137)) ([4103a09](https://github.com/hdot123/infraro-core/commit/4103a09961d81666000b564830d16a456c2b7b9f))
* **evolution:** 抑制 actions 自包含分发副本的固有重复块误报 (INFRA-691) ([#142](https://github.com/hdot123/infraro-core/issues/142)) ([7741b4b](https://github.com/hdot123/infraro-core/commit/7741b4b90f0d92c42e95528530ed462d3dec9dfa))
* **tests:** 修复 test_sha_references_have_version_comment 静默吞异常（INFRA-686） ([#133](https://github.com/hdot123/infraro-core/issues/133)) ([821501d](https://github.com/hdot123/infraro-core/commit/821501d5f85ca394a2d732d182146738585e18a1))
* **workflow:** F4 显式最小权限声明 — ci/qa 顶层基线 + review 系 job 级 + id-token 移除 (VAL-M2-101/102/103/104/105/106/107) ([#134](https://github.com/hdot123/infraro-core/issues/134)) ([b52961d](https://github.com/hdot123/infraro-core/commit/b52961dc5655554ab6c7723812466163ea9f75bf))
* **workflow:** 补全 4 个 workflow 顶层最小权限基线（INFRA-688） ([#135](https://github.com/hdot123/infraro-core/issues/135)) ([ae622a1](https://github.com/hdot123/infraro-core/commit/ae622a12a2225fd7580287268ad3f26c2f69d98b))


### Documentation

* F6 文档收尾 — §7 演进路线补 M6、config.yml 注释修正、skip 理由补记 ([#145](https://github.com/hdot123/infraro-core/issues/145)) ([1f5dc02](https://github.com/hdot123/infraro-core/commit/1f5dc023910452555dce25e9b4555150fc12cbf0))

## [0.7.2](https://github.com/hdot123/infraro-core/compare/v0.7.1...v0.7.2) (2026-08-31)


### Bug Fixes

* **evolution:** self-audit 心跳阈值 2h→8h 消除结构性 tick 间隔误报 (INFRA-651) ([#114](https://github.com/hdot123/infraro-core/issues/114)) ([5636d68](https://github.com/hdot123/infraro-core/commit/5636d6826379a2550ae7c4ca65930a96471f966e))

## [0.7.1](https://github.com/hdot123/infraro-core/compare/v0.7.0...v0.7.1) (2026-08-30)


### Bug Fixes

* **evolution:** check_config_yml 计入 rule_packs 展开生效工具数 ([#104](https://github.com/hdot123/infraro-core/issues/104)) ([64a4b55](https://github.com/hdot123/infraro-core/commit/64a4b55369d0f9776b175973cfb0249a08980c25))
* **evolution:** 修复引擎仓自扫配置并抑制固有布局误报 (INFRA-659) ([#102](https://github.com/hdot123/infraro-core/issues/102)) ([87b43b2](https://github.com/hdot123/infraro-core/commit/87b43b242dc13b0a2541550856718a6789be2bca))

## [0.7.0](https://github.com/hdot123/infraro-core/compare/v0.6.1...v0.7.0) (2026-08-30)


### Features

* **actions:** auto-merge 动作收编入本仓，退役 shared-workflows pin（VAL-HARD-104） ([#98](https://github.com/hdot123/infraro-core/issues/98)) ([cda47d7](https://github.com/hdot123/infraro-core/commit/cda47d7012b2a5a04d01ecec0261516581b02625))
* **engine:** auto_close_resolved 与 rule_id 域恒定落日志——VAL-CROSS-006/007 证据面 ([#99](https://github.com/hdot123/infraro-core/issues/99)) ([3954109](https://github.com/hdot123/infraro-core/commit/395410992eca5bf117919095bca3ed4b79b82629))


### Bug Fixes

* **evolution:** 探针失败不再冒充 severe outage，未知 staleness 用 None 表示 (INFRA-639) ([#87](https://github.com/hdot123/infraro-core/issues/87)) ([c23eab9](https://github.com/hdot123/infraro-core/commit/c23eab98d4647887aab18aaac4931845a518c834))


### Documentation

* **onboarding:** config 示例补齐引擎必填键，新增指南契约测试防回归（VAL-CROSS-008） ([#100](https://github.com/hdot123/infraro-core/issues/100)) ([3bf890b](https://github.com/hdot123/infraro-core/commit/3bf890bc86d4100b8849603d6a0cff6b6d7be283))
* QA 家族上线后同步命名契约与门禁矩阵（INFRA-596） ([#41](https://github.com/hdot123/infraro-core/issues/41)) ([77d5f0e](https://github.com/hdot123/infraro-core/commit/77d5f0e6a0600797c8255ea8726c86bb6d4bd4b9))
* **roadmap:** 中央调度路线图（VAL-HARD-106） ([#97](https://github.com/hdot123/infraro-core/issues/97)) ([698dff8](https://github.com/hdot123/infraro-core/commit/698dff834db2dfeb802ca87ebcb657ebb6dd1af5))

## [0.6.1](https://github.com/hdot123/infraro-core/compare/v0.6.0...v0.6.1) (2026-08-30)


### Bug Fixes

* **engine:** 修复 audit_layout adapter schema 漂移——消费真实 findings 输出并补 rule_id 全工具契约测试 ([#91](https://github.com/hdot123/infraro-core/issues/91)) ([8bf173c](https://github.com/hdot123/infraro-core/commit/8bf173cae5f8ec6ee0030e3763d95b0b1573a380))

## [0.6.0](https://github.com/hdot123/infraro-core/compare/v0.5.1...v0.6.0) (2026-08-30)


### Features

* **M5:** webhook-scripts 生产同步真源迁入本仓 + 消费仓接入指南 ([#81](https://github.com/hdot123/infraro-core/issues/81)) ([e067af5](https://github.com/hdot123/infraro-core/commit/e067af54038d1840ea56a7b20b431cdce1b94271))


### Bug Fixes

* **ci:** type-bundle 去重 mypy src 域——删除 Run mypy 重复步骤 ([#75](https://github.com/hdot123/infraro-core/issues/75)) ([b0cdbc2](https://github.com/hdot123/infraro-core/commit/b0cdbc211a2f1886851d422e870f1b3327122d98))
* **linear:** create path 回填新建 tracker URL——同步不再恒走 no-tracker skip ([#79](https://github.com/hdot123/infraro-core/issues/79)) ([480fee5](https://github.com/hdot123/infraro-core/commit/480fee534209384a07a07a19a2f338faaef8dea8))
* **linear:** 项目同步改用现行 issueUpdate mutation——VAL-GATE-118 真红根因修复 ([#76](https://github.com/hdot123/infraro-core/issues/76)) ([5485b40](https://github.com/hdot123/infraro-core/commit/5485b40af51dc8e3c9d2c09c07d72fa54641aa38))
* **M5:** reusable workflow_call 双形态键声明恢复——解锁消费仓门禁死锁 ([#86](https://github.com/hdot123/infraro-core/issues/86)) ([4f22a15](https://github.com/hdot123/infraro-core/commit/4f22a15bea759f5659352951f462dfdb5f410591))
* **pack:** 修复 pack↔engine 接缝三缺陷——error_patterns jsonl 声明/工具名统一 engine 键/daily audit 零宿主写 ([#80](https://github.com/hdot123/infraro-core/issues/80)) ([3efcc82](https://github.com/hdot123/infraro-core/commit/3efcc82765723df5351c5c0a396362474442b505))
* **workflows:** droid-review-shards reusable 移除顶层 concurrency——INFRA-626 系统性收尾 ([#73](https://github.com/hdot123/infraro-core/issues/73)) ([7f02477](https://github.com/hdot123/infraro-core/commit/7f024771b3d478302b4127814fd6622ed91bdff7))
* **workflows:** reusable 移除顶层 concurrency——caller 同名组自死锁 ([#72](https://github.com/hdot123/infraro-core/issues/72)) ([4592006](https://github.com/hdot123/infraro-core/commit/4592006198e8c6bc5737c7c6ea2002867c6de445))

## [0.5.1](https://github.com/hdot123/infraro-core/compare/v0.5.0...v0.5.1) (2026-08-29)


### Bug Fixes

* **engine:** __init__ 改 PEP 562 lazy export——消除与消费仓同名裸名模块的 import 碰撞 ([#70](https://github.com/hdot123/infraro-core/issues/70)) ([becff80](https://github.com/hdot123/infraro-core/commit/becff809d9e63d7251c6f0e918584cc99ddc36f8))

## [0.5.0](https://github.com/hdot123/infraro-core/compare/v0.4.0...v0.5.0) (2026-08-29)


### Features

* **auto-merge:** 抽离 auto-merge-pipeline reusable workflow——resolve+triage+merge 执行体（M4 门禁切换基建） ([#65](https://github.com/hdot123/infraro-core/issues/65)) ([05ca61c](https://github.com/hdot123/infraro-core/commit/05ca61c6dd13724fada13214efd91379279c17b6))
* **engine:** 移植 INFRA-578/588/597 自愈套件到 evolution 引擎——双向 workflow_dispatch 拉起 + 告警抑制 ([#67](https://github.com/hdot123/infraro-core/issues/67)) ([2872f94](https://github.com/hdot123/infraro-core/commit/2872f940ccd20f8690cee25e81d4cc37cf2d63a9))
* **runner:** 重构 Layer 1+2 宿主工具链锁定与共享缓存（取代 PR [#37](https://github.com/hdot123/infraro-core/issues/37)，INFRA-590） ([#56](https://github.com/hdot123/infraro-core/issues/56)) ([b146a58](https://github.com/hdot123/infraro-core/commit/b146a5850aefe80da02f8e762ad180addf4116b7))
* **watchdog:** 抽离 droid-review-watchdog-handlers reusable workflow（M4 门禁切换基建） ([#64](https://github.com/hdot123/infraro-core/issues/64)) ([0270da1](https://github.com/hdot123/infraro-core/commit/0270da1434b3307582545798f2b6de204e43e4f0))


### Bug Fixes

* **ci:** droid CLI fallback 下载加 --max-time 300 兜底（Fixes INFRA-613） ([#63](https://github.com/hdot123/infraro-core/issues/63)) ([80a4461](https://github.com/hdot123/infraro-core/commit/80a44610a97f8ae97c22093ab718c1838af5057b))

## [0.4.0](https://github.com/hdot123/infraro-core/compare/v0.3.0...v0.4.0) (2026-08-29)


### Features

* ci-ok 轮询等待 droid-review 完成后再放行（INFRA-598） ([#44](https://github.com/hdot123/infraro-core/issues/44)) ([3e04580](https://github.com/hdot123/infraro-core/commit/3e04580bb7096d98487e301b2c2c851b0c635444))
* **droid-review:** Factory CLI 安装宿主优先化——PATH 探测 + 版本下限 gate，缺失才 fallback 下载 ([#62](https://github.com/hdot123/infraro-core/issues/62)) ([d9489f4](https://github.com/hdot123/infraro-core/commit/d9489f4c8b4dedd75778bc877e16ee1b658e067b))
* **droid-review:** 抽离 droid-review-shards reusable workflow + aggregate composite（M4 门禁切换基建） ([#59](https://github.com/hdot123/infraro-core/issues/59)) ([6dfb73a](https://github.com/hdot123/infraro-core/commit/6dfb73aa998182a4a05b3b244407f0178c1a0c1a))
* enforce zero-red merge policy (ci-ok blocks any red check) ([#38](https://github.com/hdot123/infraro-core/issues/38)) ([708b995](https://github.com/hdot123/infraro-core/commit/708b9954e848a8731fcefc6c12d72051ef87f125))
* **gate:** 新增 QA workflow 家族 (gate-infra-qa-workflow) ([#39](https://github.com/hdot123/infraro-core/issues/39)) ([1e6ae15](https://github.com/hdot123/infraro-core/commit/1e6ae15058a8ccf36a4d2d3dce9af850866dbf07))
* **runner:** setup-venv fast-fail 加固 + infra-cli venv create 便利入口 ([#45](https://github.com/hdot123/infraro-core/issues/45)) ([8396748](https://github.com/hdot123/infraro-core/commit/83967484adfa5535b80fd466f3d5bee102c73287))
* 启用 droid-review 门禁（PR-A：workflow 启用） ([#43](https://github.com/hdot123/infraro-core/issues/43)) ([0702c9e](https://github.com/hdot123/infraro-core/commit/0702c9ed981234837e8b58dcfb383a14aff64a13))
* 恢复自仓 auto-merge 触发器（memory-core 同构 + triage 路径修复） ([#48](https://github.com/hdot123/infraro-core/issues/48)) ([da4ff28](https://github.com/hdot123/infraro-core/commit/da4ff28970750ccb3bc4ad69cd8f1076f6db2441))


### Bug Fixes

* branch-cleanup 状态隔离重做，基于新 main 重构 PR [#35](https://github.com/hdot123/infraro-core/issues/35)（INFRA-589） ([#57](https://github.com/hdot123/infraro-core/issues/57)) ([6cedfe7](https://github.com/hdot123/infraro-core/commit/6cedfe736d9d7745a21a64d07c3b5f8b7bf5f9a4))
* **ci:** actionlint 步骤宿主优先，免疫 [REDACTED-HOST] raw 直连黑洞 ([#53](https://github.com/hdot123/infraro-core/issues/53)) ([aac6a5a](https://github.com/hdot123/infraro-core/commit/aac6a5ae8b305ba920cba21bf7586f3cc993882d))
* **ci:** auto-merge 去 checkout 内联 triage 至 RUNNER_TEMP，根除共享工作区 sparse-checkout 污染 ([#50](https://github.com/hdot123/infraro-core/issues/50)) ([6f615fa](https://github.com/hdot123/infraro-core/commit/6f615faa7db75a76eeb08447610c49233f760720))
* **ci:** branch-cleanup thin caller 转发仓级 LINEAR_PROJECT_INFRA_CORE_ID（INFRA-606） ([#54](https://github.com/hdot123/infraro-core/issues/54)) ([f65270b](https://github.com/hdot123/infraro-core/commit/f65270bab2bc4b122a35dc020deae486f1506e78))
* **ci:** check_droid_review.sh 双副本网络韧性加固 + 副本字节一致防护 ([#58](https://github.com/hdot123/infraro-core/issues/58)) ([60a3acc](https://github.com/hdot123/infraro-core/commit/60a3acc97facda17db5107b1363f3995d57be8c8))
* **ci:** gh 调用仓库上下文守卫全量覆盖 engine 与工作流（INFRA-601） ([#51](https://github.com/hdot123/infraro-core/issues/51)) ([2742171](https://github.com/hdot123/infraro-core/commit/2742171ba807557a63cacad207786a506b54fc73))
* **ci:** 守卫与 shell 脚本 gh 调用显式仓库上下文，免疫 runner insteadOf 镜像重写 ([#49](https://github.com/hdot123/infraro-core/issues/49)) ([4ef996a](https://github.com/hdot123/infraro-core/commit/4ef996a106374e245dd173c819b3578c9651d6de))
* **droid-review:** exit 137 完成期竞态韧性——单次重试 + session jsonl 兜底恢复 ([#55](https://github.com/hdot123/infraro-core/issues/55)) ([135a1b5](https://github.com/hdot123/infraro-core/commit/135a1b57d34448743c88cc33e59da55e62b2cb14))
* Linear project 同步按仓库归约 tracking issue（INFRA-586） ([#36](https://github.com/hdot123/infraro-core/issues/36)) ([ffcc1b1](https://github.com/hdot123/infraro-core/commit/ffcc1b16b1978839704972fc1c89f9c1e17c4712))
* 零红铁律落地——移除 advisory job 的 continue-on-error（INFRA-595） ([#40](https://github.com/hdot123/infraro-core/issues/40)) ([833e6b8](https://github.com/hdot123/infraro-core/commit/833e6b84d5dd579040ead0af3900f672e1bdc615))


### Performance Improvements

* **droid-review:** BYOM 改走 ts 内网直达 Kong，解开公网绕行 ([#47](https://github.com/hdot123/infraro-core/issues/47)) ([89ef28a](https://github.com/hdot123/infraro-core/commit/89ef28a85db5a96290a600d680d815701d06bc48))

## [0.3.0](https://github.com/hdot123/infraro-core/compare/v0.2.0...v0.3.0) (2026-08-27)


### Features

* **ci:** 基础层第二步 - 结构化门禁接线 ([#21](https://github.com/hdot123/infraro-core/issues/21)) ([38b6289](https://github.com/hdot123/infraro-core/commit/38b628910f842be31030e08b3add031b4ff7d6e4))
* **ci:** 补齐基础层五道门禁（shellcheck/health-check/repo-consistency/telemetry-audit/business-policy-tests） ([#25](https://github.com/hdot123/infraro-core/issues/25)) ([9d525d8](https://github.com/hdot123/infraro-core/commit/9d525d872eb56b93d005b2a5ee6f5ea51cb6daab))
* **guard:** 落地门禁守卫资产与 pytest markers 基础设施 ([#20](https://github.com/hdot123/infraro-core/issues/20)) ([ad8c756](https://github.com/hdot123/infraro-core/commit/ad8c756fa888c69d21d172a74e8efc3333d54de6))
* INFRA-583 M4 收尾——branch-cleanup 自仓切 thin caller 并加双副本漂移防护 ([#27](https://github.com/hdot123/infraro-core/issues/27)) ([e500f37](https://github.com/hdot123/infraro-core/commit/e500f376ceb38a12f014de6e211474f006815920))
* M4 branch-cleanup composite action（定时+即时双模式） ([#26](https://github.com/hdot123/infraro-core/issues/26)) ([6cf8bc9](https://github.com/hdot123/infraro-core/commit/6cf8bc95ddaabbb15b5fc18a23f1c37f63c4c0f3))
* **M4:** 添加 setup-labels reusable workflow 与契约测试 ([#30](https://github.com/hdot123/infraro-core/issues/30)) ([afe6570](https://github.com/hdot123/infraro-core/commit/afe65707cdf0695bb1c91b8fbb553d38d9e5e47c))


### Bug Fixes

* 修复 rule_packs 懒加载并更新契约测试 ([#23](https://github.com/hdot123/infraro-core/issues/23)) ([6164aa3](https://github.com/hdot123/infraro-core/commit/6164aa3e867e69fe5dd791b0f91652b61f335cb0))

## [0.2.0](https://github.com/hdot123/infraro-core/compare/v0.1.0...v0.2.0) (2026-08-26)


### Features

* **M3:** version_sync 迁移 ([#18](https://github.com/hdot123/infraro-core/issues/18)) ([ccf09c3](https://github.com/hdot123/infraro-core/commit/ccf09c3ade9cba75e48e293271fdb75c05a25c98))

## 0.1.0 (2026-08-26)


### Features

* M1 scaffold - infra-core 组织级演进引擎自举 ([25d438b](https://github.com/hdot123/infraro-core/commit/25d438b6d66d3a0a236ca1eb7f2ec746cbdd055f))
* M1 scaffold - infra-core 组织级演进引擎自举 ([25be345](https://github.com/hdot123/infraro-core/commit/25be34504db0db261b5a2e53862354a91c829878))
* memory 规则包迁入 infra-core packs/memory/ ([#12](https://github.com/hdot123/infraro-core/issues/12)) ([889099d](https://github.com/hdot123/infraro-core/commit/889099d21868d20b318727364502ad10a517eefe))
* 全量切换自建 runner + per-run venv 隔离（重提，绕开卡死 run） ([#10](https://github.com/hdot123/infraro-core/issues/10)) ([0764fb2](https://github.com/hdot123/infraro-core/commit/0764fb225f7e6850a4d1fd8608ef8d3c4085e064))
* 引擎移植（M2）- 自 memory-core 移植演进引擎至 infra-core ([#7](https://github.com/hdot123/infraro-core/issues/7)) ([ac9e3a1](https://github.com/hdot123/infraro-core/commit/ac9e3a14341bef2b0dc738833f74d289d08f00f9))
* 配置 release-please 自动发版基建 ([#14](https://github.com/hdot123/infraro-core/issues/14)) ([49673d3](https://github.com/hdot123/infraro-core/commit/49673d357060e934d4d8ac63589cd25f1790b02f))


### Bug Fixes

* .gitignore 补全 memory-hook 产物屏蔽（AGENTS.md、tools/） ([#6](https://github.com/hdot123/infraro-core/issues/6)) ([c98892e](https://github.com/hdot123/infraro-core/commit/c98892e3d4912c0cb3dd65e53829781222198f8d))
* governance action 脚本路径修复 + 契约测试加固 + .gitignore 防护 ([#5](https://github.com/hdot123/infraro-core/issues/5)) ([6e9b268](https://github.com/hdot123/infraro-core/commit/6e9b26809cbdb27d8857e346b8f05925f98d49ca))
* M2 热修——六 workflow 触发器禁用为 dispatch-only 桩 + .evolution 运行态出库 + rule_packs/report-only/pack_tool 单测 ([#8](https://github.com/hdot123/infraro-core/issues/8)) ([1c664cf](https://github.com/hdot123/infraro-core/commit/1c664cfd0a5b4f385d02a3e31530e3cda92d0563))
* release-please workflow 使用 DISPATCH_TOKEN 替代 GITHUB_TOKEN ([#15](https://github.com/hdot123/infraro-core/issues/15)) ([6a1a208](https://github.com/hdot123/infraro-core/commit/6a1a2086f256cd57d7efed4ca3507987b235556c))
* 修复 ruff 格式问题（空白行、未使用导入） ([29bf650](https://github.com/hdot123/infraro-core/commit/29bf65065cae5bd13ee21e083362cfc3f9d0ebcc))
* 补齐 cli.py 函数类型注解，满足 mypy --strict 门禁 ([#4](https://github.com/hdot123/infraro-core/issues/4)) ([dc0a1b8](https://github.com/hdot123/infraro-core/commit/dc0a1b8b623ff42a0e8d6de4babe756e3c699405))
