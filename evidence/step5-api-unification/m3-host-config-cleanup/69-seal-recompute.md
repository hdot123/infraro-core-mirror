69 号件——提交后活锚对平记录（M3 宿主清理批 2026-11-25）

锚帧：fabcbbc（step5-m3-host-config-cleanup 分支 tip，基 origin/main 5e5ae87）。

提交落地后按 services.yaml hardening-verify 纪律复跑：

$ hardening_baseline.py --verify --ref HEAD --output-dir evidence/step3-modularization/baseline-fingerprints
verify: FAIL（5 项不一致）
  - 模块 M-SPEC 不一致: files
  - 模块 M-SPEC 不一致: sha256_of_files_payload
  - 模块 M-TIERS 不一致: files
  - 模块 M-TIERS 不一致: sha256_of_files_payload
  - 汇总 modules 指纹图不一致
（预期红：工作树态对平的是上一提交快照；本批实改 M-TIERS 两文件＋M-SPEC 两 TOML）

$ hardening_baseline.py --ref HEAD --output-dir evidence/step3-modularization/baseline-fingerprints
（重算；显式 step3 目录，未触 phase1 历史档）
RECOMPUTE_EXIT=0

$ hardening_baseline.py --verify --ref HEAD …（复验）
verify: OK（16 模块管辖面指纹＋汇总与落盘快照全部一致）

密封件变更面（git status）：M-SPEC.json / M-TIERS.json / summary.json 三件
（13 insertions/13 deletions 指纹行）——恰为本批实改文件的管辖模块＋汇总图，
无意外面。

密封件与提交件说明（69 号件本体的纳入方式）：69 号件属证据目录新增文件，
evidence/** 归 M-GOV 管辖树；本批重算在 69 号件落盘前执行，M-GOV 密封件
在两帧均一致（69 号件落盘不改 M-GOV files 集——新增文件不改变模块 paths
下既有 tracked 集的指纹输入集？——不：hardening 指纹按 paths 前缀收 tracked
文件集，新增 tracked 文件会改 files 计数）。因此密封件在 69 号件 git add 后
仍会漂移——本批按「证据件与密封件同一提交」纪律：git add 69 号件后重算一次
（幂等），保证 HEAD 树与落盘快照自洽。

（结论行见 70 号件——最终 HEAD 帧复跑记录）
