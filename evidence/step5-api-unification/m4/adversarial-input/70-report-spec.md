# 70 号件——报告交付规范（落位格式＋互引键）

## 1. 报告落位（两份，写定文件名）

| 模型 | 文件 | 状态标记 |
|---|---|---|
| glm54-auditor | `evidence/step5-api-unification/m4/70-glm54-cross-refutation-report.md` | 交付后首行加落位注：`> 落位于 2026-11-26T…Z by m4-dual-model-adversarial（worker session 3d345dbd…）；输入材料＝adversarial-input/ 包；树锚 f74447d` |
| opus55-adjudicator | `evidence/step5-api-unification/m4/71-opus55-adjudication-report.md` | 同上注＋`输入含 70 号件 glm54 报告全文` |

## 2. 报告结构（双方同构；§1-§5 必填）

```
# <模型> 独立反证/终审报告（VAL-M4-005 · m4-dual-model-adversarial）
- date: <date -u 直取>｜树锚: <实跑 git rev-parse HEAD>｜材料包: adversarial-input/（00-70 七件）

## §1 环境与复算矩阵
（60 号件协议实守帧：R1-R13 逐条 exit code＋关键输出；无法实跑项写明原因）

## §2 攻击明细（glm54）/ 裁定明细（opus55）
逐条：ID（A-01 起／OP-01 起）｜攻击四类归属（两份登记/复制实现/内部绕授权/旧入口，或 audit-integrity）｜三步攻击法完整记录（假设/构造/判定）｜证据（命令帧或 file:line 推理链）｜结论（成立/不成立/部分成立/查无实据）

## §3 成立攻击汇总表
ID｜严重度｜建议处置（修复走受控链 / 登记剩余风险增 40 号件口径条目）｜建议责任面

## §4 裁定规则适用记录
（50 号件裁定规则逐条对账：每个结论引用了哪条规则）

## §5 与材料包引用对照
（引用过的 adversarial-input 件号清单＋页/节级定位）
```

## 3. 互引键（报告⇄处置可追溯，VAL-M4-005 收口面）

1. 报告→材料：正文引用 `adversarial-input/<件号>§<节>` 格式。
2. 处置→报告：`evidence/step5-api-unification/m4/72-attack-disposition.md`（本 worker 落位后创建）逐条引 attack ID，处置三态：`fixed`（受控链修复，附 PR/commit）/`registered-risk`（40 号件口径增行）/`dismissed`（不成立理由引 OP 裁定）。
3. 90 号件（M4 索引）由处置记录落位后补行：70/71/72 号件入索引。
4. 收档包（m4-closeout-pack 批）引用本包＋两报告＋处置记录作「独立反证」节素材。

## 4. 时序约束

- 材料包（本目录 00-70 共八件：七件材料＋本规范）就绪先于双模型 Task 派发——auditor/adjudicator 的输入指针＝本目录绝对路径。
- 两报告到达顺序不约束落位顺序；70/71 各自独立落位＋互引（71 必须引用 70）。
- 处置记录（72 号件）在两报告均落位后创建；成立攻击的修复项如超出本 worker 边界（需施工登记/守卫面），登记为 `registered-risk`＋移交编排器裁定，不顺手施工。
