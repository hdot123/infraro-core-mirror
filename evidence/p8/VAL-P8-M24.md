# VAL-P8-M24 · G4 双派窗口收窄（受理标记落失败可见化）

**病单**：M24 前门 G4 幂等在搜索索引延迟窗口内可双派——先派发后落 👍、落标记
失败仅 warning；判重靠 search/issues 检索（索引对新建 PR 有秒到分钟级延迟）。
窗口内同评论重投可二次派发，执行器单飞组只串行不拒绝，第二 run 会在第一单完工
后完整再跑一遍。

**修法（收窄措施：受理标记落失败从 warning 升级为可见告警）**：

droid-frontdoor.yml Dispatch 步 👍 落标记分支：
- 旧：`gh api ... -f content=+1 > /dev/null || echo "::warning::👍 受理标记写入失败
  （dispatch 已发出；重投走 Gate 4 交活检索兜底判 DUP）"`——失败被吞，run 绿。
- 新：`if ! gh api ...; then echo "::error::👍 受理标记写入失败——G4 判重主锚缺失，
  双派窗口敞开（P8-M24 收窄：红灯可见，人工判重）；dispatch 已发出不可撤"; exit 1; fi`
- 方向性保持（契约测试锁）：先派发后落标记不变——派发失败不留标记、重投可安全
  重试（原案取舍）；落标记失败不撤派发（无法撤），但 run 红 + ::error 留痕。

**收窄语义**：窗口行为从「静默敞开」变「红灯敞开」——
- 派发已发生、👍 未落、索引未建的三重盲窗里，本 run 红 = 运维可见信号；
- 同评论窗口内重投者：G4(a) 👍 主锚落空（标记没写成）、G4(b) 检索大概率落空
  （索引延迟）——但前门历史 run 可见红（且 comment 无 👍 本身就是重投前的
  判读依据），双派从「无任何留痕」变为「有红灯可判」。
- exit 1 的副作用面：job 红但 dispatch 已发出（执行器照常开工）——不产生新失败
  Issue（执行器 if:failure 只挂 execute 步失败，前门 job 红不回传执行器）。

**残余风险记录（病单要求「窗口行为（收窄措施+残余风险）记录在 VAL」）**：
1. 本措施**收窄不闭零**：👍 写失败 + 索引延迟 + 同评论窗口内重投的组合仍可双派
   （第二单会真的发出去）。闭零需「受理标记先行」（dispatch 前先落 👍，失败即不
   派发）——那是方向性反转（派发失败将留下无法撤销的 👍，重投永久 DUP，丢单
   风险方向反了），病单亦将其列为备选而非定论。当前取舍：可见化优先于闭零，
   双派第二单有执行器 task 单飞组串行 + droid 入仓自发现既有 PR 的天然二次防线
   （病单原文「是否重复施工取决于 droid 入仓后能否自发现已有 PR，未核」）。
2. 👍 写失败根因（GitHub API 瞬时故障）同时也会让 G4(a) 的主锚查询不可靠——
   收窄措施让这一耦合从静默变可见。
3. 频控（G5/RATE）不依赖 👍 单锚（RATE 种子把任何人留的 👍 计入），窗口双派不受
   频控放大。

**测试锚**（TDD 先红后绿，test_frontdoor_parse.py::TestFrontdoorM24AcceptMarkFailClosed）：
- `test_accept_mark_failure_is_error_not_warning`：Dispatch 步 `::warning::👍` 零命中
  + `::error::👍` 在位 + 失败路径 `exit 1`（三断言分别锁「降级路径已删」「红灯面
  在位」「失败可见化」）。
- `test_dispatch_order_dispatch_first_mark_after`：方向性锁——派发先于落标记
  （防后人把顺序反转成「标记先行」而丢掉重投安全重试面）。

**验证记录**（2026-11-07，本机）：
- `pytest tests/test_frontdoor_parse.py -q --no-cov` → 60 passed
- `actionlint .github/workflows/droid-frontdoor.yml` → clean
- 前门六道闸套件全绿（过关项不破）：test_frontdoor_parse.py 全文件（含
  TestFrontdoorWiring 生产接线原文重放、TestFrontdoorPayloadShape、六道闸结构
  契约）零红。
