# 43 号件——N2/N1 探针过程留痕：transformer 首轮无效帧与方法学勘误（VAL-M4-002 附）

date: 2026-11-26T01:47Z
本件归档 N1/N2 探针期间的无效果/错面帧（探针方法学自证，library/guard-and-probe-traps.md §9「变异先自证改了」的 M4 实例），防后续 worker 复踩。

== 帧 1：N1 新文件载体（判词错面）==
构造：新建 scripts/n1_priv_direct.py（未跟踪→无 index；changeset 声明 A 行）
结果：RED unregistered-new-file exit 1——拦截原因是文件未登记，不是私有符号直连。量到的牙不是目标牙。
勘误：守卫文件面＝git 索引＋登记路径（library §2/§5 已载）；私有直连探针必须落在**已登记**载体上。

== 帧 2：N1 模块级整面目标（放行是登记规则不是盲区）==
构造：`from infra_core.engine.inflight_cap import _label_names`（下划线私有名）追加进 scripts/check_pr_ref_consistency.py
结果：violations=0 exit 0。
机制：inflight_cap.py 在 M-CAP api 有模块级条目（"infra_core.engine.inflight_cap"），整面公开——`_label_names` 属整面语义内合法符号（check_module_wall.py:1345 模块级条目放行分支）。
勘误：负探针目标必须选**只有符号级条目**的面（extract_anchor.py＝M-HOOK 符号级专属面）。

== 帧 3：N4 追加行破坏 TOML（ENV-ERROR 面，非判词红）==
构造：`printf '    { "scripts/check_pr_ref_consistency.py" = ["anything"] },\n' >> module-capabilities.toml`（文件尾是 SYS-ROOT 段 categories 行，追加落点不在任何数组内）
结果：ENV-ERROR: rule source malformed ... (at line 1379) exit 2（两向都是 exit 2）
勘误：登记面变异必须用结构化编辑锚定目标数组（终版改用 M-GOV api 数组内 anchor 计数断言＋tomllib 回读自证，见 44 号件）。

== 帧 4：N4 仅登记面变更集（files=0 空转帧）==
构造：changeset 只含 `M docs/specs/module-capabilities.toml`（无功能面文件同行）
结果：files=0 refs_scanned=0 violations=0 两向 clean——混合变更判词只对「登记面＋功能面同批」变更集评估，纯登记面变更零产出（_mixed_change_violation 语义，check_module_wall.py:2091-2125）。
勘误：mixed-registry-change 探针的 changeset 必须混入功能面文件行。

四帧全部撤桩还原（帧 3 恢复用备份 cp；tracked 终态 git checkout -- 双文件；git status 干净）。终版探针帧见 41/44 号件。
