# 收档包⑤ — 第四步输入清单（三态区分）

> **明文边界：第三步完成 ≠ 第四步完成。** 第三步交付的是「功能已划分（登记归属 100%）＋必要接口已定义（entry/api 面）＋面墙自动执法已落在归属与消费判词面」；第四步的「全面 API 面墙升级」（把面墙执法从归属判词为主升格为 API 面契约为主）**未在本步实施**。以下三态清单是第四步的接手输入。

## 三态区分

### 态1：功能已划分（第三步完成态，机器执法面）

全仓 tracked 文件 100% 可解析归属：16 模块 paths（189 件，批3 终态）＋6 系统区（715 件，五要素 charter）＋退役 2 件。执法载体＝`scripts/check_module_wall.py --full-repo`（CI guards 恒跑，ci.yml:426 起）：未归属新文件即红（unregistered-new-file）、越界 import 即红（non-whitelisted-direct-import）、path-anchor 违规即红、rename 改界即红。**该态已自动执法，第四步无需重做。**

### 态2：接口已定义（entry/api 面，第三步登记了「必要」而非「完备」）

- 已定义：16 模块 entry 门（每模块非空，含批3 增补 M-EVO＋cli.py）＋api 面（7 模块共 24 条 import 面）＋9 条 direct_connection 裁决缝（verdict＋file:line 证据锚）＋syszone 六区对外接口表述。
- 边界（第四步输入）：entry/api 是**治理可见性登记＋执法化解面**（references 扫描用），不是逐符号签名契约；无参数/返回类型级 API 规范；guard_test 指针是锁载体索引而非覆盖承诺。

### 态3：面墙已自动执法 vs 仍靠 path-anchor（第四步的核心升级面）

**已自动执法（本步落地）**：
- 归属判词：unregistered-new-file／rename 改界（全仓）；
- import 判词：跨模块 direct import 逐行执法（non-whitelisted-direct-import），9 缝白名单外即红；
- path-anchor 判词：path-anchor 违规（消费方引用了非 entry 化解的路径行）；
- 消费面 entry 化解：ci.yml 对 check_doc_lane/check_module_wall/check_zero_red 三处消费经 entry 登记后 references 扫描零违规。

**仍靠 path-anchor / 未自动执法（第四步待升级）**：
1. **api 面仅登记不签名**：api 列表是模块级 import 面白名单，无逐符号（函数/类）契约——import 一个登记模块即可触达其全部公开符号，符号级收窄未做。
2. **workflow uses: 行消费**靠 dir 前缀路径守卫显式跳过，不是 API 化执行契约（actions/ 复制对靠字节锁测试而非面墙）。
3. **/tmp 拉取行、gh api 续行、tests 豁免区**：references 扫描天然不覆盖（tests 靠 REFERENCE_SCAN_EXEMPT_ZONES 豁免惯例）；拉取自闭环（board-sync/selfheal/frontdoor）由 direct_connection 语义登记承载，非机器判词。
4. **SYS-DOCS 26 件逐件归属**（D7 留置）、**SYS-CF 域外面**（仓内零执法力）、**SYS-ROOT .md 语义通配**（categories=["docs"] 仅散文档，执行件 fail-closed）——三处仍是区级兜底而非逐件契约。
5. **三套归属解析实现**（守卫/hardening_baseline/publish_findings）未单源化，靠契约测试对平——第四步若改匹配规则须三处同批。
6. **第二步遗留待裁项**（A3/A4/A5/A7、钥1/3/5、check_zero_red neutral/cancelled 口径呈裁③）：全部未动，是第四步裁决输入。

## 第四步建议接手动作（输入，非承诺）

1. 面墙升级设计以态3 清单为需求源：api 逐符号化、uses:/拉取行执法化、SYS-DOCS/SYS-ROOT 兜底收窄。
2. 活锚 evidence/step3-modularization/baseline-fingerprints/（锚 50a1d97）为第四步基线快照；历史两锚永不覆盖。
3. 契约先行纪律、gate-ledger 五元组追账、M-GOV 会签、探针留证规程沿用本步 playbook（收档包④）。
