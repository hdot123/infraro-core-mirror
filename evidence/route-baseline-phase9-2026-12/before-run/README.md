# Before-run 四命令帧索引（A-P0-02）

| # | 命令 | 输出文件 | 退出码文件 | 退出码 |
|---|---|---|---|---|
| 1 | `python scripts/check_module_wall.py --full-repo` | `01-check-module-wall.out` | `01-check-module-wall.exit` | 0 |
| 2 | `pytest tests/test_modules_toml_contract.py tests/test_module_capabilities_contract.py tests/test_module_wall.py tests/test_module_wall_ci_wiring.py -q` | `02-focused-pytest.out` | `02-focused-pytest.exit` | 0 |
| 3 | `python scripts/hardening_baseline.py --verify --ref HEAD --output-dir <临时目录>` | `03-hardening-verify.out` | `03-hardening-verify.exit` | 0 |
| 4 | 分发快照 SHA256 落案 | `05-snapshot-sha256.txt`＋`04-id-gate.txt` | — | — |

命令 3 说明：`--verify` 只读比对落盘快照，必须指向既有指纹文档才能通过；先在临时目录复制 `evidence/step3-modularization/baseline-fingerprints/*.json`（仓内封印文件零改动），再以该临时目录作 `--output-dir` 跑 verify。首次对空临时目录跑 verify 得 rc=1（17 项「缺少模块指纹文档」），属参数配置问题非基线漂移；更正后 rc=0，两次原始输出均在命令日志中留痕。
