# v0.35.0 发版链状态核查（T2-09 前置）

核查时间：2026-10-31（工人C，只读核查 + 判定触发条件）
仓库：hdot123/infraro-core（本地 /Users/[USER]/infraro-core，main @ 861f5be）

## #507（chore(main): release 0.35.0）状态

- **state**: OPEN（未合并）
- **head commits**（2 个）:
  1. `chore(main): release 0.35.0`
  2. `chore(release): relock uv.lock root package version (INFRA-712)`
- **变更文件**（5 个）:
  - `.release-please-manifest.json`
  - `CHANGELOG.md`
  - `pyproject.toml`
  - `src/infra_core/__init__.py`
  - `uv.lock`

## #507 是否已折叠切换内容（lead cutover）

**结论：已包含，无需再触发 release-please。**

CHANGELOG body 中明确列有：

> * **review:** 班长制两段式切换 — lead engine / prompts / wiring / 退役存档 / 能力出口（lead cutover） ([#505](https://github.com/hdot123/infraro-core/issues/505)) ([861f5be](https://github.com/hdot123/infraro-core/commit/861f5be9015631ea5e2da90474d5eeda9a246b6e))

即 861f5be（#505，main tip）已在 #507 的 release notes 范围内（v0.34.0...v0.35.0 compare 区间覆盖）。同区间还包含 #492、#500、#496、#481、#493、#483、#485、#489、#490、#499、#478。

## latest release

- **tag**: v0.34.0
- **target_commitish**: b0294bcd6dc037fbdda0310e41aba08e8441992b

即 v0.35.0 尚未发布，等待 #507 合并后由 release-please 流程打 tag。

## mirror tags（hdot123/infraro-core-mirror）

最新 5 个：`v0.34.0`, `v0.33.0`, `v0.32.0`, `v0.31.0`, `v0.30.0`

mirror 尚无 v0.35.0 —— 符合预期（#507 未合并），合并+tag 后 mirror 同步是后续观察项。

## 已执行动作

1. `gh pr view 507`：确认 state=OPEN、变更文件清单、body 完整 release notes → 判定已含切换内容
2. `gh api repos/hdot123/infraro-core/releases/latest`：确认 latest=v0.34.0
3. `gh api repos/hdot123/infraro-core-mirror/tags`：确认 mirror 最新 v0.34.0
4. **未触发** `gh workflow run release-please.yml` —— 判定条件（#507 未含切换）不成立，按任务约定跳过
5. 写入本证据文件

## 待观察项（留给后续 T2-09 判定，30 分钟窗口）

- [ ] #507 是否合并（state → MERGED）
- [ ] 合并后 `releases/latest` 是否变为 v0.35.0、tag 指向含 861f5be 的 commit
- [ ] mirror tags 是否出现 v0.35.0（tag 同步）
- [ ] 下游消费仓 pin 升级（由 release-gateway 接单，不在本任务范围）
