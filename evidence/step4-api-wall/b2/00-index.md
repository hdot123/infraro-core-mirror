# B2 evidence index — 事件/制品/状态/uses 契约面

| 件 | 内容 |
|---|---|
| 01-contract-first-red.txt | 契约先行 RED：tests/test_api_collab_contract.py 首跑 50 failed / 9 passed |
| 02-fullrepo-green.txt | 真树 `--full-repo` exit 0 violations=0（files=929 refs_scanned=440 resolved 189/740 unresolved=0；~0.65s） |
| 03-probe-evt001-red/green.txt | VAL-EVT-001：workflow_run 未登记 producer 红（exit 1）/移除绿（exit 0） |
| 03-probe-evt003-red/green.txt | VAL-EVT-003：repository_dispatch 未登记事件红 / 登记后绿 |
| 03-probe-art001-red.txt | VAL-ART-001：upload 未登记 artifact 名红（移除绿见 pytest 常驻判例） |
| 03-probe-stat001-red/green.txt | VAL-STAT-001：跨模块状态读未登记红（判词含 M-GOV→M-EVO 双归属）/移除绿 |
| 03-probe-uses001-red/green.txt | VAL-USES-001：本地 uses 未登记目录红（远端豁免判例在 pytest）/移除绿 |
| 04-impact-M-EVO.json / 04-impact-M-MERGE.json | --impact 模式回归快照（B1 面在协作面升级后行为不变） |
| 06-mission-suite-green.txt | 里程碑门测试套 253 passed（契约五件＋B1 symbol＋B2 collab） |
| 07-probe-matrix-record.md | 探针矩阵、判词语义、登记变更清单、测试适配说明 |
