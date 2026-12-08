# B3 evidence index — 兜底收窄与单源化（VAL-SYS/SEAM/SRC/GUARD）

基线锚：origin/main = `25d9956`（b2＋ci-repair 合入后）。分支 `step4-b3-syszone-narrowing-single-source`。本批施工 commit = `9694ffa`（squash 单提交）。

| 件 | 内容 |
|---|---|
| 01-assignment-record.md | SYS-DOCS 26 件逐件归属记录（VAL-SYS-001）：逐件消费锚＋计数对账（189→216）＋区语义终态 |
| 01-contract-first-red.txt | 契约先行 RED：tests/test_api_b3_contract.py 首跑 18 failed / 4 passed |
| 02-fullrepo-green.txt | 真树 `--full-repo` exit 0（files=954 resolved module=216 syszone=738 unresolved=0 violations=0） |
| 03-probe-transcript.txt | 真树负向探针红→绿双口径（unregistered-new-file；SYS-DOCS 收窄零软化执法） |
| 04-approval-pack-mpub-resolver.md | VAL-SRC-002 报批包：最小 diff＋聚合 action 约束＋行为等价论证＋回退（未批前暂留例外登记，本批零触碰 publish_findings） |
| 04-impact-M-SPEC.json | --impact 模式回归快照（M-SPEC 消费方清单，B1 面零行为变化） |
| 05-diff-filelist.txt | 本批 squash diff 33 件清单（基线 25d9956 → 施工 commit 9694ffa） |
| 05-guard-mixed-change-transcript.txt | VAL-GUARD-001 混合变更守卫三态 CLI transcript（无声明红／带声明过且 NOTE 留痕／纯面零判词） |
| 06-seal-regen-record.md | 活锚 seal 重算记录（锚 9694ffa 口径；历史两锚 35 件 sha256 与批3 清单逐件一致零触碰） |
| 07-historical-anchors-post.sha256 | 历史两锚施工后 sha256 清单（与 step3 batch3/07 号件 diff 为空） |
| 08-seam-review-record.md | VAL-SEAM-001：9 缝逐条复审记录＋死条目清理＋反向校验＋暂留例外登记簿摘录 |
| 09-mission-suite-green.txt | 里程碑门测试套 275 passed（契约五件＋B1 symbol＋B2 collab＋B3 b3 新件） |
| 10-deptry-dep001-fix-record.md | deptry DEP001 修复记录（CI run 45061715024 真红）：known_first_party scoped 单条目登记，零全局放宽 |
| 11-deptry-dep001-red-green.txt | deptry 红绿双口径 transcript（DEP001×3 红→零报绿；契约测试红→绿） |

红绿双口径总账：
- 红相：01-contract-first-red（18 例红，契约先行）；判例内红腿＝无声明混合变更 exit 1／真树未登记件 exit 1／豁免死条目 EnvironmentError。
- 绿相：02（真树全绿）＋09（275 passed）＋判例内移除/声明后 exit 0。
