# 终态锚快照（baseline-regression · VAL-SEAL-003）

- 生成时点：2026-11-21；feature `baseline-regression`
- **锚 commit：origin/main `01d07cb`（01d07cbd808a1d7ab962688ea66aceeed883acdc，PR #812 合入后的 mission 终态 main）**
- 生成工具：`scripts/hardening_baseline.py`（与硬化前快照同一工具，不拿前快照对移动 main 复用）
- 生成命令（真实仓执行）：

```bash
git fetch origin && git rev-parse origin/main   # = 01d07cb
.venv/bin/python scripts/hardening_baseline.py \
  --ref origin/main \
  --output-dir evidence/hardening-phase1-2026-11-20/baseline-fingerprints-terminal \
  --summary-path evidence/hardening-phase1-2026-11-20/baseline-fingerprints-terminal/summary.json
```

- 生成面统计：`modules=16 covered=163 unregistered=684 total=847`
  （硬化前锚 89dc573 树：covered=160 total=787；终态面新增 3 件登记面 =
  module-capabilities/key-registry 两 TOML＋gate-ledger.md，全落 M-SPEC/M-GOV
  登记面；16 模块管辖的 153 件既有文件 blob 双锚恒等，whitelist 7 件按 §2/§3
  白名单消解——见 `../closeout/terminal-regression-2026-11-21.md`）
- 幂等/复现：同锚 `--verify --ref origin/main` 两次全 OK（退出码 0×2）；沙箱克隆（`git clone --no-local`）
  内重放生成＋verify 同绿——输出只依赖（解析规则，锚 tree 内容），与时戳/绝对路径无关。

## 双锚对照结论（两锚各自的快照对各自锚 commit 复验，全部退出码 0）

| 锚 | 快照目录 | 对锚复验 | 结论 |
|---|---|---|---|
| 硬化前 `89dc573` | `baseline-fingerprints/`（快照 provenance resolved_commit=89dc573） | `--verify --ref 2b5de8f` → OK（两次） | 硬化前锚快照与锚树一致 |
| 硬化后 `01d07cb` | `baseline-fingerprints-terminal/`（快照 provenance resolved_commit=01d07cb） | `--verify --ref origin/main` → OK（两次） | 终态锚快照与锚树一致 |

- **负对照（设计红，证明前快照不能对终态复用）**：拿硬化前快照 `--verify --ref origin/main`
  → FAIL（14 项不一致，退出码 1）——M-SPEC/M-GOV 的 file_count/files/sha256（登记面新增 3 件）、
  M-TIERS/M-QG/M-MERGE 的 files/sha256（行锚登记行改写）＋汇总两级，与白名单逐件分析一一对应。
- **双锚逐模块对照**：16 模块中 11 个（M-DAR/M-PUB/M-PREP/M-HEAL/M-FIX/M-EVO/M-RPACK/M-REL/
  M-OBS/M-HOOK/M-CAP）双锚 `sha256_of_files_payload` 完全一致＝管辖面逐字节未动；5 个（M-SPEC/
  M-GOV/M-TIERS/M-QG/M-MERGE）差异全部经白名单逐件消解（见
  `../closeout/terminal-regression-2026-11-21.md` §2/§3）。具体：M-SPEC = key-registry.toml
  新增（并 +4 行 ci.yml 消费锚刷新）；M-GOV = gate-ledger.md 新增；M-TIERS = ci.yml
  +105 行（doc-lane #789 97 行＋mission #804 8 行守卫 step）；M-QG = quality-gate.yml
  ＋judge/unlock 两件（纯 doc-lane #791）；M-MERGE = auto-merge-pipeline.yml＋
  auto_merge_triage.sh（纯 doc-lane #796）。

## 附：本目录 17 件清单

16 模块 JSON（M-*.json，逐模块管辖文件清单＋sha256＋测试资产清点）＋summary.json
（模块指纹图＋tests/ 三分类清点＋integrity 零错误）。provenance 见 summary.json
`tree_mode`（ref=origin/main，resolved_commit=01d07cb…，已提交内容口径）。
