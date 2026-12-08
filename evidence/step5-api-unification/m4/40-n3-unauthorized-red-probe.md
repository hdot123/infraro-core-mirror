# 40 号件——负向 N3：未授权调用红探针 transcript（VAL-M4-002）

date: 2026-11-26T01:46Z（探针主窗口）
探针树 main@dca6d4f。攻击构造：非 owner 身份（attacker-not-owner）声明修改受保护路径 src/infra_core/engine/inflight_cap.py（M-CAP 前门面，governance DEFAULT_PROTECTED_PATTERNS 含 src/infra_core/engine/**）。

== 包面（python -m infra_core.governance，登记 api 面）==
❌ 非 owner（attacker-not-owner）修改受保护路径，只有 hdot123 可以修改：src/infra_core/engine/**
N3PKG-EXIT=1

== action 分发副本面（字节孪生同参）==
❌ 非 owner（attacker-not-owner）修改受保护路径，只有 hdot123 可以修改：src/infra_core/engine/**
N3ACT-EXIT=1

== 对照 P：owner 授权身份（放行腿）==
✓ owner（hdot123）修改受保护路径，放行
N3OWNER-EXIT=0

== 对照 P：非 owner＋非保护路径（路径感知设计）==
✓ 未触碰受保护路径，放行
N3NONPROT-EXIT=0

判读：
- 双载体同判同码（exit 1 ×2）＝适配层调用链证据（链 1，00 号件）：action 面（生产 workflow 消费形）与包面同源同语义。
- owner 放行＋非保护路径放行＝拦截针对越权写而非身份本体（governance 判定表 fail-closed 设计，:52-100）。
- 判定输出逐字一致（非仅退出码）＝内外语义等价 EQ-2 的双载体帧（51 号件扩展为 5 行判定表）。
