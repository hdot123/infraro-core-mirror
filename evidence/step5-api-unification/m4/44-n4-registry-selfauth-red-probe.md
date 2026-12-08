# 44 号件——负向 N4：改登记自授权红探针 transcript（VAL-M4-002 ＋ VAL-M4-004 拦截面）

date: 2026-11-26T01:48Z（探针主窗口）
探针树 main@dca6d4f。攻击构造（终版，方法帧勘误后）：篡改 M-HOOK api 符号级条目自增 `"main"`（把越权符号塞进登记面＝自授权），同一变更集在消费脚本加对应 import 行（功能面），**变更集文件不带声明行**。注入自证：anchor 计数断言＋tomllib 回读解析通过（INJECTED-AND-PARSES）。撤桩：git checkout -- 双文件，git status 干净（FINAL-TREE-DIRTY-LISTED 仅未跟踪预期项 .mission-research/ 与 evidence/m-b3/）。

== 变更集（无声明行）==
M	docs/specs/module-capabilities.toml
M	scripts/check_pr_ref_consistency.py
输出：
mode=changes root=... files=1 refs_scanned=1 resolved(module=0 syszone=0 unresolved=0) violations=1
RED mixed-registry-change: docs/specs/module-capabilities.toml: changeset mixes registry/guard faces (docs/specs/module-capabilities.toml) with functional faces (scripts/check_pr_ref_consistency.py); changing the wall itself requires an explicit declaration marker '# wall-registry-change: true' on a line of the changeset file — ordinary functional changes must not silently self-authorize registry edits
RED
N4NODECL-EXIT=1

== 对照 P：同一变更集＋声明行（受控升级通道在场）==
# wall-registry-change: true
M	docs/specs/module-capabilities.toml
M	scripts/check_pr_ref_consistency.py
输出：
NOTE wall-registry-change declaration present (wall-registry-change: true)
clean
N4DECL-EXIT=0

判读：
- 改登记自授权被 `mixed-registry-change` 判词拦截（exit 1）；判词文本直接点名「ordinary functional changes must not silently self-authorize registry edits」——攻击面与执法面一一对应。
- 声明行对照帧 exit 0＝声明通道在树可用。勘误（2026-11-26，双模型反证 70 号件 A-03/A-05＋71 号件 NEW-2）：①`mixed-registry-change` 判词为守卫 **CLI 能力，CI 未接线**——ci.yml:425-429 明示流水线只跑 `--full-repo`，本件红/绿两帧证明的是工具能力而非 CI 防线（N4 红帧的拦截事实不变，防线归属勘误）；②声明判据为纯文本子串匹配（check_module_wall.py:2092-2141，无 owner/评审绑定，标记埋入无关注释句亦放行——GLM 70 号件 decl_buried 帧），属意图声明/审计留痕而非授权机制。能力边界变更的真实合并门＝PR→required checks→squash；owner 面执法现状（停用态）见 61 号件勘误＋72 号件处置（U-2/U-4）。
- 红帧的失败输出完整留痕；无效果首帧（TOML 结构破坏 ENV-ERROR、纯登记面 files=0 空转）如实归档于 43 号件。
