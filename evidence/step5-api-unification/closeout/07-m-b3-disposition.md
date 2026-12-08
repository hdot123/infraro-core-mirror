# 07 号件——evidence/m-b3/ 冗余处置记录（U-7 执行件）

- date: 2026-11-26T11:4xZ（处置执行窗口，收档批）
- 处置裁定：**归档**（采 71 号件 U-7 建议「零代码引用，建议归档」＋00 号件附录
  预核「零代码引用、零探针依赖」）。
- 对象：`evidence/m-b3/`＝第四阶段过程草稿（未跟踪 104K：b3-snapshot-summary.txt
  ＋b3-registration/b3-cross-invariants/b3-snapshot-closeout 三子目录共 25 文件）。
  已被正式 b3/b3-fix 批次（`evidence/step4-api-wall/b3*/`，历史取证档在树）取代。

## 处置链（先备份、再移除、后复核——可逆优先）

1. **备份**：全树复制到 mission artifacts——
   mission 目录（id `5d9660c1-66f1-45b4-93dd-8d75f23e98ce`）下
   `artifacts/evidence-m-b3-archive/m-b3/`；
   附逐文件 sha256 清单 `m-b3-archive-manifest.sha256`（25 行）。
2. **备份核验**：备份侧文件计数 25＝原树 25＝manifest 25；抽查
   `b3-snapshot-summary.txt` sha256 双侧同值
   `3a82af18f12f657810d5e2ec37172f0a1238f9c8f030355a80ae7e21192d7a9f`。
3. **移除**：`rm -rf evidence/m-b3`（未跟踪面，不涉 git 历史；tracked 面零触碰）。
4. **复核**：`ls evidence/m-b3` → No such file or directory；`git status --short`
   → 仅余 `?? .mission-research/`（off-limits 旧 mission 暂存，预期保留）。

## 影响面核验（处置前置依据，逐项在案）

- **零代码引用**：`rg -l "m-b3" src/ scripts/ actions/ .github/ docs/ library/`
  → 零命中（exit 1）。
- **tracked 面引用仅三处且非依赖**：step4 b3-fix 两份探针 transcript 的
  `?? evidence/m-b3/` 历史状态帧（取证快照，不改写）＋68 号件扫描口径注
  （跳过声明）。零加载/零 import/零路径依赖。
- **零探针依赖**：M4 全批（m4/ 14 transcript）未引用 m-b3 任何文件
  （00 号件附录预核）。
- **正式对照物在树**：第四步正式 b3/b3-fix 证据＝`evidence/step4-api-wall/b3*/`
  ＋closeout（本包 03 号件 canonical 链），处置不影响任何断言证据链。

## 处置态

- 三态：**已执行（归档）**。恢复路径＝mission artifacts 备份目录整树复制回
  `evidence/m-b3/`（manifest 逐文件 sha256 可校验）。
- U-7 决策项就此闭环（01 号件 §5 表同步）；`.mission-research/` 不属本批处置面
  （mission AGENTS off-limits 条目，维持未跟踪不动）。
