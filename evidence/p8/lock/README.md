# evidence/p8/lock — 批0 止血锁面关键件镜像（VAL-P8-LOCK）

证据生成于 2026-11-07 批0（p8-lock-bleed feature），随 2026-11-08 P7 板面批 PR 入库
（validation/P8/LOCK/evidence-mirror-plan.md 既定移交路径：批0 零仓改动故镜像延后，
首个可写 PR 窗口顺带落库）。

主证面 = missionDir `validation/P8/LOCK/`（验收以主证面为准，本镜像不参与判定）。

## 镜像清单（延后计划指定关键 4 件）

- `VAL-P8-LOCK.md` — 断言回执（三翻值前后回读+watchdog skip 实证+门控求值+回滚路径）
- `vars-after-flip.json` — 三 vars 翻值后回读（MERGE_BOARD_ENABLED=disabled /
  PR_QUEUE_KILL_SWITCH=enabled / WATCHDOG_KILL_SWITCH=enabled）
- `watchdog-run-post.md` — 翻值后 watchdog run 五门控 job 全 skip 实证
- `rollback.md` — 回滚路径（三翻回原值操作面）

## 其余主证面文件（未镜像，按需查主证面）

vars-before-flip.json / watchdog-run-pre-flip.md / workflow-states-post.md /
git-clean-receipt.txt / evidence-mirror-plan.md
