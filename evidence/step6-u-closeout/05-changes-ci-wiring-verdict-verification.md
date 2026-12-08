# 05 号件：U-3 `--changes` CI 接线判词验证记录（红帧＋声明通道对照）

第六阶段 U-3 验证测试 PR 证据件（2026-11-27，worker 会话 ac6bfe31）。
上游：U-3 `--changes` 接线已合入（#883 `460922c2b5ddbb1b354857040c3dca7f5b622031`，
2026-11-27T16:33:24Z MERGED，＝本件时点 main tip）。本件对应断言：
**VAL-S6-CHG-002**（判词触发红帧）＋**VAL-S6-CHG-003**（声明通道绿帧对照）。

## 总判读（三态按实）

| 断言 | 判态 | 依据 |
|---|---|---|
| VAL-S6-CHG-002 判词触发红帧 | **passed** | §1 CI 红帧：无声明混合变更集 → guards 步 `RED mixed-registry-change` 判词＋exit 1（run 46037806080）；§4 本地两态对照帧同判词 |
| VAL-S6-CHG-003 声明通道绿帧对照 | **passed** | §2 CI 绿帧：#883 接线 PR 自身带声明混合变更集 → guards 步声明放行（run 46030123454）；§4 本地 CLI 声明行对照腿双态同判 |

## §1 测试 PR ＝ CI 红帧（VAL-S6-CHG-002 主证）

**PR #884**（draft，`u3-verdict-probe-red`，head `d1857d947ad4463d923d68d6e5e87335e312b635`，
base main@`460922c`；author hdot123）：

- 变更集（仅注释行，两 TOML 键条目零动——16 模块登记数据零变更）：
  - `docs/specs/modules.toml`：＋注释行（`# wall-verdict-probe: …`）
  - `src/infra_core/cli.py`：＋注释行（功能面）
- PR body **不带** `wall-registry-change: true` 声明（判词预期触发面）。

**红帧**：CI run `46037806080`（event=pull_request，2026-11-27T16:56:40Z 起跑）
→ guards job（id `140643609123`）step「Module wall changeset guard (PR only)」
failure。`gh run view 46037806080 --log` 回读帧（2026-11-27T17:10:37/38Z）：

```
mode=changes root=/home/runner/_work/infraro-core/infraro-core files=1 refs_scanned=1 resolved(module=0 syszone=0 unresolved=0) violations=1
RED mixed-registry-change: docs/specs/modules.toml: changeset mixes registry/guard faces (docs/specs/modules.toml) with functional faces (src/infra_core/cli.py); changing the wall itself requires an explicit declaration marker '# wall-registry-change: true' on a line of the changeset file — ordinary functional changes must not silently self-authorize registry edits
RED
##[error]Process completed with exit code 1.
```

- run conclusion=failure；job 级 `guards=failure` → `ci-ok=failure`（success-only
  上传链判红）；`gh pr checks 884` 红帧同见（guards fail 52s）。
- 预期红纪律注记：本 PR 触发判词红＝验证目的本身；红帧留证后 PR 不合入即合规
  （流水线事故纪律的例外面）。

## §2 声明通道 CI 绿帧（VAL-S6-CHG-003 主证）

**PR #883**（接线 PR，head `9b40184a5c0ef01ad0c86b19179ffd428cac3ea1`；已 MERGED）：
变更集 `ci.yml`＋`tests/test_module_wall_ci_wiring.py`（登记面＋功能面混合），
PR body 带 `wall-registry-change: true` 声明行（body 第 21 行）——接线落地即自吃狗粮。

**绿帧**：CI run `46030123454`（event=pull_request，2026-11-27T16:02:14Z 起跑，
conclusion=success）→ guards job（id `140614124393`）step
「Module wall changeset guard (PR only)」success。日志回读帧（16:09:54Z）：

```
mode=changes root=/home/runner/_work/infraro-core/infraro-core files=2 refs_scanned=2 resolved(module=0 syszone=0 unresolved=0) violations=0
NOTE wall-registry-change declaration present (wall-registry-change: true)
clean
```

同一 CI run 内判词本体自证在役：`test_mixed_change_without_declaration_red`＋
`test_mixed_change_with_declaration_green_and_recorded`（pytest/test-groups
三腿 PASSED）。步内脚本帧另见：`origin/main` ref 可解析（主路径生效，未走
base-sha 回退）＋body 先取值再匹配（`GH_TOKEN: ***` 注入在案）。

## §3 测试 PR 处置

- PR #884：**关闭不合入**（state=CLOSED，closedAt 2026-11-27T17:21:09Z，draft 直至关闭）；
  head 分支 `u3-verdict-probe-red` 已删除（`gh pr close --delete-branch`），
  本地切回 main。
- 结构性零误合并：PR 开为 **draft**——merge-pipeline triage 对 draft 分类
  `pending`（action=wait，auto-merge-pipeline.yml triage 分类注释），
  从流水线侧排除「红 PR 被自动合并」；Auto Merge workflow 全绿通过
  （run 46037806632）但 draft 永不进 mergeable 分类。
- 先例一致性：#877/#880/#881（U-2 测试 PR 族）同口径 CLOSED 未合入。

## §4 本地对照腿（CLI 声明行双态，M4 N4 先例形态）

本地同一混合变更集（`M docs/specs/modules.toml`＋`M src/infra_core/cli.py`）
两态实调（venv 判定器，scripts/check_module_wall.py --changes）：

| 腿 | changeset 形态 | 判定输出 | exit |
|---|---|---|---|
| 红腿（无声明） | 纯两行 name-status | `RED mixed-registry-change: docs/specs/modules.toml: changeset mixes registry/guard faces (docs/specs/modules.toml) with functional faces (src/infra_core/cli.py); …` ＋ `RED` | 1 |
| 绿腿（带声明） | 首行 `# wall-registry-change: true` ＋同两行 | `NOTE wall-registry-change declaration present (wall-registry-change: true)` ＋ `violations=0` ＋ `clean` | 0 |

与 CI 帧判词字节级同源（同一判定器同一词表）；红腿先经「push 前本地模拟
CI 步」（`git diff --name-status origin/main...HEAD` 落盘 → --changes）
确认判词可复现才推分支开 PR——CI 红帧与本地预演一致，零意外帧。

## §5 前置回读

- 接线 PR #883：`gh pr view` → `state=MERGED`，mergeCommit `460922c2b5ddbb1b354857040c3dca7f5b622031`（2026-11-27T16:33:24Z）。
- 接线契约测试在役：`tests/test_module_wall_ci_wiring.py` 含
  `test_changes_guard_step_wired_pr_only`（恰 1 处 PR-only changes 步＋`--changes`）；
  run 46030123454 的 pytest 腿与本地 focus-ci-wiring 均绿。
- 编号注记：本验证记录原计划落 04 号件；04 号件已被 U-2(b) 执法验证记录占用
  （PR #882 先落档），故按目录编排序位落 **05 号件**，00-index 同步补行。
