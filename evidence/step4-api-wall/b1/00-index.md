# B1 施工留证索引（evidence/step4-api-wall/b1/）

基线锚：origin/main = 4185816（第三步收档后）。分支 step4-b1-symbol-import-wall。

| 件 | 内容 |
|---|---|
| 01-contract-first-red.txt | 契约先行红相 transcript：36 例 FAILED（守卫无符号捕获/无双形态/无 --impact） |
| 02-fullrepo-baseline.txt | 施工前真树 full-repo 基线（918 files unresolved=0 violations=0 clean） |
| 03-fullrepo-after-v3.txt | 守卫升格＋登记 v3 后真树 full-repo（同计数 violations=0，符号门激活零误伤） |
| 04-impact-M-CAP.json / -M-EVO.json / -M-HOOK.json | --impact 输出（登记推导消费方清单） |
| 05-impact-crosscheck.md | --impact 与登记第二口径对平（ALL-MATCH）＋未知目标 exit 2 transcript |
| 06-mission-suite-green.txt | 六件测试套 194 passed（137 基线＋48 新增＋9 负例族/前提适配） |
| 07-probe-matrix-record.md | VAL-SYM-001..005 / VAL-CROSS-003 判例矩阵与登记升格激活清单 |

红绿双口径总账：
- 红相：01（36 例红，契约先行）；判例内红腿＝未登记符号 import 全数 exit 1。
- 绿相：03（真树全绿）＋06（194 passed）＋判例内移除后 exit 0。
