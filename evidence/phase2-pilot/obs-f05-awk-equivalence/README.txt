OBS-F-05 回滚等价性证据帧（BL-01 指针）：/tmp/p2-obs-probes/awk.* 于 2026-11-29 由 p2-obs worker 生成，
2026-12-01 收口批复制入库（/tmp 易失面固化）。
两目录＝同一套三 fixture（f1 含 gap 哨兵 -1、f2 月-only 行、f3 空 TSV）在改前(t0)/改后(t1) 两形态下的
周桶(week)/月桶(month) awk 聚合输出；全部 t0 vs t1 逐字节一致（AGG 六列＋月值），证明单遍双桶落地形态
与既有双 awk 形态输出等价——该项因 security 钉住测试回滚，等价性证据留档。
复跑：f05_t0_frame.sh
