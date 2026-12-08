# 52 号件——EQ-3 linkback 提取内外语义等价 transcript（VAL-M4-003）

date: 2026-11-26T01:52Z
探针树 main@dca6d4f。仓内侧＝引擎单源 evolution_utils.extract_linkback_anchor（:501，经登记 api 面 infra_core.engine.evolution_utils）＋仓内委托壳（scripts/check_pr_ref_consistency.py:96）；外侧＝extract_anchor.py CLI 面（M-HOOK entry，webhook 平铺部署/工作流消费形）。同版本（同一工作树）、同配置（同 marker 契约）、同授权（同 gh 身份 hdot123）、受控输入（真实仓 issue #779 评论＋离线控制集）。

== 离线控制集（无 gh 上下文帧）==
offline-1: provider='INFRA-357' cli_exit=1（fail-closed on gh 401 sandbox frame）
offline-2: provider=None   cli_exit=1
offline-3: provider='INFRA-777' cli_exit=1
判读：CLI 面在沙盒（GH_TOKEN=x 无效凭据）按设计 fail-closed（fetch_comments → exit 1 空 payload）——该帧证明的是错误处理语义，不构成等价性反证；等价性由 live 帧与 42 号件 N2b 负控（唯一活路径）承载。

== live 帧：真实 issue #779（两 faces 消费同一受控输入）==
输入：gh issue view 779 --repo hdot123/infraro-core --json comments --jq '.comments[].body'（只读，gh 已登录 hdot123）
live-779: provider='INFRA-1724' cli='INFRA-1724' cli_exit=0 SAME
delegation-chain-779: provider='INFRA-1724' delegate='INFRA-1724' SAME

判读：
- 同一真实输入下 CLI 面（外部消费形）与引擎单源（仓内权威实现）同输出 INFRA-1724＝内外语义等价成立。
- 委托链帧＝适配层调用链证据第三跳（42 号件 N2b 的正控补帧）：仓内委托壳与引擎单源同参同输出。
- 首轮探针（合成 case、无 marker 生产格式）全 DIFF 帧如实废弃：合成输入未按 evolution_utils.py:509-511 生产 marker 格式构造，且沙盒 gh 401——探针输入必须取生产契约格式（43 号件方法学勘误同族）。
