# 30 号件——正向 P3：工作流登记面探针 transcript（VAL-M4-001）

date: 2026-11-26T01:45Z（探针主窗口）
探针树 main@dca6d4f。

== check_module_wall.py --full-repo（CI required check 的仓内等价执行面）==
mode=full-repo root=/Users/[USER]/infraro-core files=1149 refs_scanned=450 resolved(module=216 syszone=933 unresolved=0) violations=0
clean
GUARD-EXIT=0

计数器对平：files=1149／syszone=933 与 M3 集成终态基线（e19767d→#859 后口径，library §11.3）一致；violations=0＝基线零退化。

== check_module_wall.py --changes（带声明行，登记面合法变更姿态）==
changeset 文件内容：
# wall-registry-change: true
M	docs/specs/modules.toml
输出：
NOTE wall-registry-change declaration present (wall-registry-change: true)
clean
CHANGES-EXIT=0

== gen-crosswalk-table.py verify（登记→对照表渲染一致面）==
verify: OK — 11 号件生成段与渲染输出逐字节一致
VERIFY-EXIT=0

== gen-crosswalk-table.py selftest（坏 fixture 全捕获）==
selftest[verification-cell-tamper]: CAUGHT（真 verify 路径对篡改 exit 1）
selftest: PASS — 全部已知坏 fixture 经真 verify 路径捕获（CAUGHT）＋clean 对照通过
SELFTEST-EXIT=0

判读：工作流面＝ci.yml guards 段同一脚本（quality-gate required check 链）；合法登记变更＋声明行放行；登记→表→verify 三方一致（VAL-CROSS-001 支撑面）。
