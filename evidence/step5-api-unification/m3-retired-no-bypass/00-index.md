# m3-retired-no-bypass 证据包索引（feature m3-retired-entry-no-bypass · 2026-11-25）

探针树：union 终态＝main@5e5ae87 ＋ #853 ＋ #855 ＋ #856 ＋ #857（merge 序列 5ed7d97→8ea208f→e16b3ec→a938fce；TOML 声明行合流＋seal/crosswalk 重算）。为何用 union：M2 退役项已在 main，M3 退役项分布在四个 OPEN PR，无绕墙断言必须落在联合终态。

> **集成终态补档（2026-11-26，scrutiny 轮2 blocking 处置）**：70-80 号件属
> pre-integration union record（探针树 a27362e@a938fce）；集成终态
> **tree=e19767d**（main HEAD 本尊）重导证据见 81-86 号件。历史帧不作废，
> 各件已加 dated note 标注属性。

| 件 | 内容 | 关键帧 |
|---|---|---|
| 70 | 总记录：退役清单 7 项×逐项探针＋三方一致＋结论 | VAL-M3-005／VAL-CROSS-001 达成；裸名缺口如实留 N 级 |
| 71 | 退役路径缺位＋字节孪生哈希对 | prq 三本体 ABSENT；governance a993352c…／mpub dfc70165… 双载体一致 |
| 72 | prq 旧路径构造探针（直调＋复活注入） | bash/sh exit 127；守卫 RED unregistered-new-file exit 1；哨 3 failed→撤桩 10 passed（SENTINEL-EXIT=1 直取帧＋dated correction） |
| 73 | extract_linkback 唯一活路径负控探针 | PROBE_MARKER fired（LB1-EXIT=0） |
| 74 | 宿主广播面无旁路 | engineConsumer: true=0；dry-run Selected consumers (none) |
| 75 | prq 工作流面 gh 只读活体 | workflow 实体零在册；末次触发 2026-11-07T09:44Z |
| 76 | extract_linkback 旁路复活探针（LB-2） | 体复活→6 failed exit 1；裸名 GREEN＝吸收态定性＋机制实证＋两处勘误；NBI-6 dated note：终态口径修正为 raw AST 切片 4 failed/3 passed（82 号件） |
| 77 | droid-task 内联载荷 face（union 复跑） | 未登记符号 RED exit 1；已登记符号吸收 violations=0 |
| 78 | governance 双向 dry-run（union） | 非 owner 包面/action 面 exit 1×2；owner exit 0×2 |
| 79 | 聚焦哨/计数锁/文档锁 union 实跑 | prq 哨 10 绿＋linkback 锁 7 绿＋T3-04 5 绿＋pin 锁 3 绿＋scrutiny_fix 21 绿（退出码全直取） |
| 80 | union 终态一致性（VAL-CROSS-001） | crosswalk verify 0／selftest 0／计数锁五文件 211 绿 75.97s／seal verify 0；九契约 300 绿 106.99s（/tmp/o9 帧） |
| 81 | prq 复活四形（tree=e19767d） | a(yml)/b(sh)/d(第三方 tick 引用) 守卫 RED＋哨红双牙；c(test 本体) 双绿如实留痕（SYS-TESTS 豁免＋哨排除面）；撤桩终态 violations=0/10 passed/树零残留 |
| 82 | linkback 整函数复活（tree=e19767d） | raw 切片帧 4 failed/3 passed exit 1（3 passed＝行为等价按设计）；unparse 帧 3/4 并录（排版漂移逃字面针实证）；守卫 violations=0 如实记录；撤桩 7 passed |
| 83 | governance/mpub 字节孪生＋双向 dry-run（tree=e19767d） | sha256 a993352c…／dfc70165… 双侧一致（与 71 号件同值）；非 owner exit 1×2／owner exit 0×3 |
| 84 | 宿主广播面（tree=e19767d＋宿主现场） | engineConsumer: true=0；dry-run Selected consumers (none)（锁目录隔离 /tmp） |
| 85 | 内联/引号体未登记符号（tree=e19767d） | ci.yml 双判词 violations=2（inline＋quoted）；droid-task.yml same-owner 边缘 violations=1；已登记符号吸收 0；判词点名六符号面 |
| 86 | 集成终态一致性（tree=e19767d） | 三门禁（guard/seal verify/crosswalk verify+selftest）全 0；计数锁 218 绿 88.76s；九契约 303 绿 136.02s；main 本尊＋worktree 双跑一致 |

探针脚手架：/tmp worktree（零入库）；全部注入探针撤桩后工作树干净
（81-82/85 号件各帧含 restored-status=0／FINAL-TREE-DIRTY=0）。
