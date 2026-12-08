# 批2 基线（step3-b2-merge-cluster-cutover）

- 基线 commit（origin/main）：`2708cd0`（chore(specs): 批1 登记改判……(step3-b1) (#822)，批1 已合并 main）
- 施工分支：`chore/step3-b2-registry`（自 origin/main 切，2708cd0）
- 并发协议：开工时 `gh pr list --state open` 返回空——无在飞 doclane PR，零冲突放行；开 PR 前复核 `git fetch origin && git log origin/main -1`＝2708cd0 未漂移＋`gh pr list` 仍空，双确认放行
- PR：#823（https://github.com/hdot123/infraro-core/pull/823），base=main，files=16（GitHub files 清单与本批 05 号清单一致，零 workflow 本体）
- PR 建立时点状态：state=OPEN，mergeable=MERGEABLE，mergeStateStatus=BLOCKED（CI 未跑完的正常阻塞位；CI 全绿后 auto-merge 自动 squash，异步纪律不阻塞等待，mergeStateStatus=CLEAN 由合并后回读补记）
- doclane 共享面状态：board-sync 面本批零 workflow 内容 diff（登记面仅 TOML 文本引用），ci.yml 行零触碰

