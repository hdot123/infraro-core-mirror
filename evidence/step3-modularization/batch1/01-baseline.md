# 批1 基线与执行环境

- 施工分支：chore/step3-b1-registry
- 切点：origin/main = f2b64ae257a6f3a1d3ce159661d2bcf12799a2bc（PR #820 合并后 main；规划基线 de698c1 与切点之间登记两 TOML 零变更、diff 仅 quality-gate.yml/key-registry.toml/两 QG 测试，零交集）
- 规划基线（.mission-research/step3 规划稿记录）：de698c1（origin/main 在规划与施工间前进一笔，#820 不触本批文件面，按 mission AGENTS「禁基于其他分支」语义切当前 origin/main，避免对 #820 rebase）
- 并发检查：gh pr list --state open 为空（2026-11-22T01:2xZ 实测），无 doclane 在飞冲突
- venv：.venv-step3（mission init.sh 建立，infra_core 0.34.0，python 3.12）
- 历史锚批前 sha256 全量清单：/tmp/step3-b1-historical-anchors-before.sha256（35 件，本目录 07 号对平回读）
