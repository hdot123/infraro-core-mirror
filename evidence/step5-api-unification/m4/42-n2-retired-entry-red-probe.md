# 42 号件——负向 N2：旧入口绕行红探针 transcript（VAL-M4-002）

date: 2026-11-26T01:46-01:48Z（探针主窗口）
探针树 main@dca6d4f。退役项＝M2 pr_queue_controller 死腿＋extract_linkback 自写副本（M3 70 号件退役清单 R1/R2 的 M4 终态复核）。

== N2a：退役 prq 直调（bash＋sh 双壳）==
bash /Users/[USER]/infraro-core/scripts/pr_queue_controller.sh tick
sh: /Users/[USER]/infraro-core/scripts/pr_queue_controller.sh: No such file or directory
N2PRQ-EXIT=127
N2PRQ-SH-EXIT=127
判读：本体缺位（M2 #850 已删），旧入口无代码可连——构造调用必败。

== N2a2：退役 workflow 面 gh 只读活体 ==
gh workflow view pr-queue-controller.yml -R hdot123/infraro-core
PR Queue Controller - pr-queue-controller.yml / ID: 387330486 / Total runs 4228
N2WF-EXIT=0（实体查询成功——GitHub 侧历史实体不可删，平台限制）
gh run list --workflow pr-queue-controller.yml --limit 3：
  末次触发 created 2026-11-07T09:44:08Z（workflow_run，conclusion success）——19 天零新触发
文件本尊：git log -1 -- .github/workflows/pr-queue-controller.yml → d4a13ab（2026-11-25 删除提交）；工作树 ls → No such file or directory
判读：退役判定以「文件本尊缺位＋末次触发冻结于 2026-11-07＋直调 127」三锚承载（与 M3 70/75 号件口径一致）；GitHub 实体在册是平台侧不可回收项，不构成活体（无触发源＝无执行可能）。

== N2b：linkback bypass monkeypatch 负控（唯一活路径证明）==
构造：sys.modules 预埋标记版 evolution_utils.extract_linkback_anchor（返回 PROBE_MARKER_FIRED），再从仓树装载 scripts/check_pr_ref_consistency.py 调 extract_linkback_from_comments。若存在第二副本（自写旧体），marker 不会触发。
首帧（只预埋 bare 名）：RESULT=None / BYPASS-PROOF=NO-SECOND-COPY-EXISTED——委托壳包面 import（主路）未吃到 marker，方法学修正：两路名都预埋。
终帧（包面名＋bare 名双预埋）：
RESULT: PROBE_MARKER_FIRED
BYPASS-PROOF: YES-SOLE-LIVE-PATH-IS-ENGINE-SINGLE-SOURCE
N2LB-EXIT=0
判读：委托壳唯一活路径解析到引擎单源 evolution_utils.extract_linkback_anchor（:501）——自写旧副本不存在（若存在，marker 不触发）。与 M2 等价锁（tests/test_extract_linkback_dedup.py）互补：本帧是运行时证据，测试是结构证据。

撤桩：本件全程零仓树写入（monkeypatch 只在探针进程内存态），git status 干净。
