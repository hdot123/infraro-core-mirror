# evidence/p7 — P7 板面/文档面批 关键件仓内镜像（M9 纪律）

主证面 = missionDir `validation/P7/<编号>/`；本目录是关键件镜像。

## 2026-11-08 增量二（VAL-P7-BOARD 板面验收单）

- `board/` — 晨裁三·板面四约束施工镜像：VAL-P7-BOARD.md（四约束落板回执）+ config-32.json（#32 配置快照）+ items-32.json / items-32-after.json / items-32-final.json（行序/FD/Status 前中后三帧）+ labels-before/after.jsonl（退役标签摘除对照）。施工=纯数据面（ItemFieldValue ×16 + ItemPosition ×26 + labels DELETE ×10），零配置 mutation、母版零触碰。

## 2026-11-08 增量（p7-board-doc-batch · PR task/p7-board-doc-batch）

- `p7-val-pytest.txt` — 更新：M4 契约测试落地后全套（board-sync 116 + frontdoor 60 = 176 passed）
- `p7-val-actionlint.txt` — 更新：board-sync.yml M4 注释改后 actionlint clean（空输出=全绿）
- `m8-issue-direct.json` — VAL-P7-M8 取证①：#554 issue.projectItems 直查（在场，PVTI...GmXaY 活跃）
- `m8-enum.json` — VAL-P7-M8 取证②：project.items first:100 枚举（totalCount=33，无 #554 行 = 枚举 omission）
- `VAL-P7-M8.md` — VAL-P7-M8 定谳文档镜像（主证面 missionDir validation/P7/M8/README.md）
- `VAL-P7-L1.md` — VAL-P7-L1 删除回执镜像（主证面 missionDir validation/P7/L1/README.md）

## 既存（P7 代码面 PR #571 遗产）

- `l3-liveroll-auth.json` / `l3-liveroll-final.json` — VAL-P7-L3 活体实验两路
- `p7-val-*` 旧版 — 代码面门禁输出（本次覆盖更新为含 M4 的最新全套）
