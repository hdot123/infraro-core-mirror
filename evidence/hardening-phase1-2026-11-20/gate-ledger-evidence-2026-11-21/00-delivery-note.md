# gate-ledger-revoker 交付说明（M4 · F11 · VAL-GATE-003/004）

交付批：开门账＋钥匙一键作废工具＋牺牲品全链演示。基线 origin/main `e2b22ad`（#797 合入后）。

## 交付物

| 件 | 落点 | 说明 |
|----|------|------|
| 开门账 | `docs/governance/gate-ledger.md`（新） | append-only 五元组（时戳｜动作｜who｜which｜what｜evidence）；§0.1 回填区 11 条＋§0.2 census 对账表（11 笔=11 条零漏账）＋§2 追加区（revoker 自动追加落点，含本批三笔 init/tool-land/boundary-add） |
| 作废工具 | `scripts/key_revoker.sh`（新，可执行） | `--secret`（gh secret delete→回读缺席）＋`--hook`（hooks.json 结构化卸载→配置缺席＋路由 404）两动作；作废成功自动追加双账（gate-ledger＋key-ledger）；dry-run；退出码 0/2/3/4/5/6 |
| 归属界登记 | `docs/specs/module-capabilities.toml` | SYS-SCRIPTS 8＋3→8＋4（key_revoker.sh 同 PR 登记铁律） |
| 钥匙台账闭环 | `docs/specs/key-registry.toml` | `[[dangling_name]]` 增 REVOCATION_TEST_KEY 防幽灵复活（牺牲品已作废态） |
| 契约锁 | `tests/test_key_revoker_contract.py`（新） | 21 用例：guard list 生产钥匙 11 名拒绝（parametrize）、不存在钥匙 fail-loud exit 4（secret/hook 两面）、dry-run 零改动、账指针与 append-only 形制、census ≥11 对账 |
| 证据 | 本目录 01–03 号 | fail-loud/guard 拒绝、牺牲品全链（三轮如实记录）、hooks 面活验证 |

## VAL-GATE-003（开门留账）判定

回填口径：`2b5de8f..e2b22ad` 落 main 的闸/钥匙/归属界 commit 九笔（89dc573/7bdf40e/
7e41d95/48ec295/9fd853c/b03d464/5841f8c/6126b80/e2b22ad）＋GW/XRT 两笔机外动作
＝11 笔变更动作，回填区 11 条一一对账，零漏账。排除与在飞项（#790 CLOSED 未合、
#791/#799/批3/批4 未落 main）在 §0.2 显式登记。本件落地三笔变更进 §2 追加区。

## VAL-GATE-004（一键作废验立失）判定

牺牲品全链（02 号证据第三轮，2026-11-21T06:04Z）：dry-run exit 4（不存在预演）→
假值 dummy 创建（值零打印）→ 在册确认 count=1 → `key_revoker.sh --secret
REVOCATION_TEST_KEY` exit 0 → 回读缺席 grep exit=1 count=0 → 生产 10 把名单逐名
在册（零触碰）→ 双账各追一条 `revoke-executed`/`key-revoke` → registry 悬空表闭环。
fail-loud 面（01 号证据）：不存在钥匙 exit 4；guard list 生产钥匙（MERGE_TOKEN 实射）
exit 3 拒绝。hooks 面（03 号证据）：真实 hook id dry-run 零改动（mtime/size 不变）、
不存在 hook exit 4、活路由 6 条 200／未知路由 404 探针语义核验。

## 演示过程如实记录（三轮）

- 第 1 轮（05:51Z）：创建成功，revoker 删除成功，但 `gh secret list` 传播迟滞致回读
  仍在册 → 工具按 fail-loud 设计拒绝写账（正确行为；无假账）。
- 第 2 轮（05:59Z 前的契约测试窗口）：契约测试误用牺牲品名作探针，在牺牲品在册窗口
  触发真删除——测试名与演示名解耦修复（探针名改 GLR_ABSENT_PROBE_KEY）。
- 第 3 轮（06:04Z）：工具两处加固（回读重试 3×2s；`${VAR}` 全角邻接定界——macOS bash
  unbound 实证）后全链绿：删除→缺席→双账→悬空登记完整闭环。

## 边界遵守

生产钥匙零触碰（guard list 11 名硬拒＋全程仅 REVOCATION_TEST_KEY 一个 set/delete 动作
对）；hooks.json 生产配置零改动（dry-run 面＋tmp fixture 负例）；1P 面零触碰；
governance/ 目录为 doc 分类守卫在册分类（新文件零守卫红）；载荷净化＋零密钥值。
