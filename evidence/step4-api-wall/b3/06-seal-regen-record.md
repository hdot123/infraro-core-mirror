# 06 — 活锚快照重算记录（B3 登记 commit 后）

## 重算命令与口径（快照规程：显式 --output-dir ＋ --ref）

```
$ python3 scripts/hardening_baseline.py --ref HEAD --output-dir evidence/step3-modularization/baseline-fingerprints
modules=16 covered=216 unregistered=738 total=954
written: evidence/step3-modularization/baseline-fingerprints/M-SPEC.json …（17 件全量重写）

$ python3 scripts/hardening_baseline.py --verify --ref HEAD --output-dir evidence/step3-modularization/baseline-fingerprints
verify: OK（16 模块管辖面指纹＋汇总与落盘快照全部一致）
```

- 锚 commit：本批登记 commit `28c7f08`（modules.toml/capabilities.toml/守卫/共享解析器/seal/测试同批；见 05-diff-filelist.txt）。
- 活锚更新件（git diff 计 10 件）：M-SPEC/M-DAR/M-GOV/M-HEAL/M-MERGE/M-QG/M-RPACK/M-TIERS/M-EVO 随 26 件改判与 module_resolution.py 登记更新＋summary.json（covered 189→216，unregistered 715→738，锚 commit 前移）。
- 历史两锚零触碰：`evidence/hardening-phase1-2026-11-20/{baseline-fingerprints,baseline-fingerprints-terminal}/` 35 件 sha256 与批3 收档清单（step3 batch3/07 号件）逐件一致（07-historical-anchors-post.sha256 本批重采集，diff 为空）。

## 计数对账

| 面 | 批3 终态（锚 50a1d97） | B3 后（本锚） |
|---|---|---|
| module | 189 | 216（＋26 SYS-DOCS 改判＋1 module_resolution.py→M-SPEC） |
| syszone | 729 | 738（SYS-DOCS 26 件移出＋evidence 增量落 SYS-EVIDENCE） |
| SYS-DOCS 在册件 | 26 | 0 |
| unresolved | 0 | 0 |
| total tracked | 904 | 954（evidence 增量＋b3 取证） |
