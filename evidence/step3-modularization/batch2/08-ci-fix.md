# 批2 CI 修复（step3-b2-ci-fix-ruff-format）

> VAL-CROSS-004 b2 切片 · user-testing r1 判定的确定性根因修复。零登记面/断言/workflow 变更——纯 format 包装修正。

## 1. 复现（修复前）

- CI lint-bundle FAILURE（run 44982635082 / job 137087847215）：`ruff check .` 过、`ruff format --check .` 红——PR #823 对 tests/test_module_capabilities_contract.py 的批2 改动非 format-clean。
- 本地复现（HEAD `e8480c2`，两处 hunks，与 CI 一致）：

```
$ ruff format --check tests/test_module_capabilities_contract.py   # ruff 0.16.1 与 venv 0.17.6 双复现
unformatted: File would be reformatted
   --> tests/test_module_capabilities_contract.py:339:17
    |
338 |     data = _load_capabilities()
    -     conn = next(c for c in data["direct_connection"] if c["id"] == "board-sync-frontdoor-inline-parse")
339 +     conn = next(
340 +         c for c in data["direct_connection"] if c["id"] == "board-sync-frontdoor-inline-parse"
341 +     )
    -     assert (
    -         ".github/workflows/selfheal-bootstrap.yml:73" in conn["evidence"]
    -     ), f"缝 evidence 缺 selfheal 拉取锚: {conn['evidence']}"
345 +     assert ".github/workflows/selfheal-bootstrap.yml:73" in conn["evidence"], (
346 +         f"缝 evidence 缺 selfheal 拉取锚: {conn['evidence']}"
347 +     )
1 file would be reformatted  → EXIT=1
```

- 根因：批2 施工时本地门只跑 `ruff check src scripts tests`（缺 format 检查的口径差），CI lint-bundle 是 `ruff check .`＋`ruff format --check .` 全仓口径——漏网。

## 2. 修复

- `ruff format tests/test_module_capabilities_contract.py`（venv ruff 0.17.6；0.16.1 判定一致）。
- diff：6+/4−，全部集中在 `test_b2_inline_parse_seam_reason_updated` 单函数内的两处换行包装——**零断言语义/比较逻辑变化**（逐行核对 diff 确认）。
- 单 commit（`style(tests): ...` 前缀）推送至既有分支 `chore/step3-b2-registry`，本取证文件随同 commit 落档。

## 3. 验证（修复后本地，全绿）

```
$ .venv-step3/bin/python -m pytest <契约五件＋功能面六件> -q
842 passed, 1 skipped in 65.88s
（skip=tests/test_board_sync_workflow.py:2936 darwin 平台条件跳过 MAX_ARG_STRLEN，与 04 号基线记录一致，非回归）

$ .venv-step3/bin/ruff check src scripts tests
All checks passed!
$ .venv-step3/bin/ruff check .          # CI 同口径
All checks passed!
$ .venv-step3/bin/ruff format --check . # CI 同口径
326 files already formatted

$ .venv-step3/bin/python scripts/check_module_wall.py --full-repo
mode=full-repo files=902 refs_scanned=439 resolved(module=188 syszone=714 unresolved=0) violations=0 → clean
```

## 4. Schema & Migration 腿 flake 形态佐证（非本修复对象）

- CI 腿失败点：test_quality_gate_contract.py::TestWrLegLaneSupply（judge 步 exit 141/SIGPIPE，run 44982635135 / job 137086440836）。
- 同 HEAD 本地复跑：`pytest "tests/test_quality_gate_contract.py::TestWrLegLaneSupply" -q` → **7 passed in 3.35s**——flake 形态成立，与注册 diff 无关。
- 处置：不本地改逻辑（零 workflow/judge 代码触碰）；重推触发新一轮 CI 后观察——若复现则按 async 纪律留诊断报告回 orchestrator，不重试刷绿掩盖。

## 5. 重推后 CI 观察（异步纪律）

- 重推（新 commit push）自动触发 PR #823 新一轮 CI；预期 lint-bundle 转绿、其余腿不受影响。
- 重推实证（2026-11-22，push 后 +45s 快照）：PR head=`` `f30e24c` `` state=OPEN；新一轮 CI 已起跑——runs 44985849165＋44985849166（quality-gate 链 44985849166），首批腿全部 pending，无即时红。
- 不阻塞等待：CI 结果经注入消息/异步回读回报；mergeStateStatus=CLEAN、mergeCommit 证据与合并后三件事由 orchestrator 在 CI 全绿后补记（VAL-B2-005）；PR 合并走用户手动协议。
- 重推时点快照（修复前最后一轮）：quality-gate FAIL / lint-bundle FAIL / Schema & Migration FAIL / qa-ok FAIL / ci-ok FAIL / unlock-rerun FAIL；pass 面＝Boundary & Security / CLI E2E / Security & Policy / advisory-bundle / doc-checks / e2e / guards / integration / health-check / pytest / substrate-gate-suite / test-groups / type-bundle。
