# 50 号件——EQ-1 归属解析内外语义等价 transcript（VAL-M4-003）

date: 2026-11-26T01:49Z
探针树 main@dca6d4f。同版本（同一 venv editable 0.34.0＋同一工作树 TOML）、同配置（同 modules.toml 输入）、同授权（同进程身份）、受控输入（5 控制路径覆盖 5 个归属面）。

== 能力：模块归属解析（B3 共享单源）==
仓内侧＝provider：scripts/module_resolution.py（build_table→resolve 权威链；resolve_delegating 降级面）
外侧＝consumer：消费者侧同契约语义的六行重实现（exact match / dir prefix / longest prefix wins / declaration-order tie-break——契约语义按 module_resolution.py docstring 逐条复刻）

== 受控输入与结果 ==
src/infra_core/engine/inflight_cap.py
  provider=M-CAP
  consumer=M-CAP
  SAME
.evolution/mirrors.toml
  provider=M-EVO
  consumer=M-EVO
  SAME
docs/architecture.md
  provider=M-SPEC
  consumer=M-SPEC
  SAME
scripts/check_pr_ref_consistency.py
  provider=M-GOV
  consumer=M-GOV
  SAME
webhook-scripts/trigger-droid.sh
  provider=M-HOOK
  consumer=M-HOOK
  SAME
== 5/5 SAME ==

== 降级面实调（M-PUB 发布器的 None-degradation 语义）==
resolve_delegating("src/infra_core/engine/inflight_cap.py", <modules.toml path>) → M-CAP
EQ1B-EXIT=0

判读：消费侧重实现与共享单源在全部控制输入上同输出——调用契约语义一致（这正是共享解析器单源化的前提：消费者切换后行为不变，VAL-M2-001 的行为等价面在 M4 受控复测）。产出为结构化判定值（模块 id），无生成文本逐字一致要求。
