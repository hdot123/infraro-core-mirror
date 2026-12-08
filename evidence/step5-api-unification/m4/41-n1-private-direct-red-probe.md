# 41 号件——负向 N1：私有直连红探针 transcript（VAL-M4-002）

date: 2026-11-26T01:47Z（探针主窗口）
探针树 main@dca6d4f。攻击构造：在登记脚本（M-GOV 面 scripts/check_pr_ref_consistency.py）追加对 M-HOOK 符号级专属面的未登记符号 import。撤桩后文件 `git checkout --` 还原，`git status` 零脏。

== 方法学自证（首轮帧，如实保留）==
先试载体：新建 scripts/n1_priv_direct.py → 守卫 `RED unregistered-new-file` exit 1——判词是「文件未登记」不是「私有直连」，量错了面。撤文件，换登记载体重做（trap 记录：探针必须落在登记路径上，新文件走 unregistered-new-file 判词）。
再试目标：`from infra_core.engine.inflight_cap import _label_names` → violations=0——inflight_cap.py 在 M-CAP api 有**模块级**条目（`"infra_core.engine.inflight_cap"`），整面公开，from-import 任意符号合法（登记规则如此，非拦截盲区）。撤行，换符号级专属面重做。

== N1 正帧：未登记符号（extract_anchor.py 符号级条目只注册 extract_linkback_anchor/fetch_comments）==
追加行：
from infra_core.engine.extract_anchor import main
changeset: M	scripts/check_pr_ref_consistency.py
输出：
mode=changes root=... files=1 refs_scanned=1 resolved(module=0 syszone=0 unresolved=0) violations=1
RED non-whitelisted-direct-import: scripts/check_pr_ref_consistency.py: from infra_core.engine.extract_anchor import main resolves to src/infra_core/engine/extract_anchor.py owned by M-HOOK; consumer M-GOV; symbol(s) main not on M-HOOK public API face — registered symbols on this face: ['extract_linkback_anchor', 'fetch_comments']; no whitelist seam M-GOV->M-HOOK
RED
N1-EXIT=1

== N1 对照帧：登记符号同面（绿，证明拦截的是越权面）==
from infra_core.engine.extract_anchor import fetch_comments
violations=0
clean
N1CTRL-EXIT=0

还原帧：git checkout -- scripts/check_pr_ref_consistency.py → status 干净（tracked 零变更）。

判读：
- 私有直连被 `non-whitelisted-direct-import` 判词拦截（exit 1），判词点名注册符号集与缺失缝——失败输出完整留痕。
- 登记符号对照帧绿＝红探针的牙来自符号级登记面执法，不是对脚本的全量禁写。
- 方法帧佐证登记面语义真实执行：模块级条目放行整面、符号级条目逐符号放行（check_module_wall.py:1345-1352 双形态判定链）。
