# 53 号件——EQ-3b inflight 提取内外语义等价 transcript（VAL-M4-003）

date: 2026-11-26T01:53Z
探针树 main@dca6d4f。仓内侧＝`infra_core.engine.inflight_cap.extract_infra_ids`（M-CAP 符号级注册符号，仓内直接调用）；外侧＝droid-task.yml:810 `python3 -c` 载荷面（workflow 消费形，M3 正规化后的登记载荷）。同版本（同一 venv/同一工作树）、同配置（env 注入同参）、同授权（同进程）、受控输入（4 组 env 控制集）。

== 载荷对平 ==
droid-task.yml 载荷体逐字提取（YAML block 标量→dedent＝runner 实际执行帧；首行换行缩进形态保留会 IndentationError，dedent 后与仓内调用同一函数对象）

== 受控输入与结果 ==
case-1: PR_BODY='Fixes INFRA-100'                      provider=['INFRA-100'] payload_face=SAME（payload 输出 INFRA-100）
case-2: PR_BODY='Resolves INFRA-335, closes INFRA-337' provider=['INFRA-335', 'INFRA-337'] payload_face=SAME（payload 输出 INFRA-335）
case-3: PR_BODY='no ids here'                          provider=[] payload_face=SAME（payload 输出空）
case-4: PR_HEAD='fix/INFRA-42-bug'                     provider=['INFRA-42'] payload_face=SAME（payload 输出 INFRA-42）
== 4/4 SAME ==

判读：workflow 载荷面（外部消费形）与仓内注册符号调用（权威实现）对同一受控输入同输出（含大小写归一上表面 ids[0].upper()）——M3 内联 import 正规化后调用面语义零漂移（VAL-M3-001 的 M4 行为面复测）。head-ref 裸 id（case-4）覆盖 r7 P3 提取面。
