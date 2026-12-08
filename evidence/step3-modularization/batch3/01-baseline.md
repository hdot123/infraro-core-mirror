# 批3 基线（step3-b3-cli-facade-closeout）

- 基线 commit（origin/main）：`15239d2`（chore(specs): 批2 登记改判……(step3-b2) (#823)，批2 已合并 main 且 CI 全绿）
- 施工分支：`chore/step3-b3-registry`（自 origin/main 切，15239d2）
- 并发协议：开工时 `git fetch origin && gh pr list --state open` 返回空——无在飞 PR，零冲突放行
- 收口语义：批3 为第三步终批——cli.py→M-EVO 门面、SYS-SRC 收缩为包身份区（仅 __init__.py＋py.typed）、modules.toml 头注「未登记面」表述清零、活锚快照定稿为终态锚、收档包五件落 evidence/step3-modularization/closeout/。**第三步完成≠第四步完成**（API 面墙升级为第四步输入，见收档包⑤）
- 本批登记 commit：`50a1d97`（契约先行红证见 00-red-proof.txt：3 failed）
- 本批快照 commit：`5b07717`（活锚 17 件终态重算，锚 50a1d97；历史两锚 35 件 sha256 零触碰，07 号清单）
- 本批收档 commit：`0230334`（gate-ledger 终条＋batch3/ 取证八件＋closeout/ 收档包六件）
- PR：#824（https://github.com/hdot123/infraro-core/pull/824），base=main，files=23（GitHub files 清单与本批 05 号清单＋gate-ledger＋closeout 并集一致，零 workflow 本体）
- PR 建立时点状态：state=OPEN，mergeable=MERGEABLE，mergeStateStatus=BLOCKED（CI 未跑完的正常阻塞位；CI 全绿后 auto-merge 自动 squash，异步纪律不阻塞等待）
