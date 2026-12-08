# infra-* CLI 参考（memory 规则包）

INFRA-571 迁入的 memory 规则包工具以独立 `infra-*` 命令分发，同时由
`src/infra_core/packs/memory/pack.py` 注册进 `rule_packs`，供
`infra-cli scan` 调度（entry point 组 `infra_core.packs`）。

入口点契约由 `tests/test_memory_pack_entrypoints.py` 锁定：console scripts
声明、pack 命令模板与脚本名一致性、entry point 发现 API。

`infra-daily-audit` 的实现为门面模块：`infra_core.packs.memory.daily_audit` 显式
re-export 全部既有导出名（含下划线别名），实体代码在 5 个平铺私有模块
（`_daily_base` 常量/路径/工具、`_daily_checks` 检查 1-5、`_daily_infra` 基础设施、
`_daily_report` 报告与通知、`_daily_cli` CLI 编排），依赖方向单向
cli → report → infra/checks → base。

## 命令一览

| 命令 | 模块 | 用途 | 默认超时 |
|------|------|------|----------|
| `infra-daily-audit` | `infra_core.packs.memory.daily_audit` | 每日 KB 审计（完整性/新鲜度） | 120s |
| `infra-layout-audit` | `infra_core.packs.memory.layout_audit` | 项目布局审计（结构/遗留残留） | 60s |
| `infra-hygiene-audit` | `infra_core.packs.memory.hygiene` | 代码卫生（静默吞异常/TODO/重复块） | 300s |
| `infra-error-patterns` | `infra_core.packs.memory.error_patterns` | 错误模式检测（`*-errors.jsonl`） | 120s |
| `infra-self-audit` | `infra_core.engine.evolution_self_audit` | 演进系统自审计（10 项检查） | 60s |

## 通用旗标（M2 兼容约定）

- `--repo-root <path>` / `--target <path>`：目标路径。迁移时已去除
  memory-core 时代的硬编码宿主路径；`infra-layout-audit` 两者互为别名
  （`--repo-root` 为 `--target` 别名）。
- `--json`：机器可读输出（`infra-error-patterns` 输出 JSONL，scanner 按
  `output_format: jsonl` 逐行消费；其余工具输出单 JSON 对象，按 `json` 消费）。
- `--report-only`：只读模式（`infra-daily-audit` 在该模式下不写默认
  审计目录，仅 `--output` 显式给定时落盘）。pack 的 `daily_kb_audit`
  ToolSpec 固定带 `--no-infra --report-only`，保证消费者扫描零宿主写。
- `--ownership <path>`：`infra-layout-audit` 显式指定待审计的
  ownership.toml 路径（可测试/多环境形态）；缺省派生
  `<target>/memory/system/ownership.toml`，行为不变。
- `--strict`：`infra-error-patterns` 严格模式（scanner/CI 形态启用）：
  内部异常时 exit 2＋stderr 一行摘要；非 strict 维持 exit 0
  （launchd resilience 契约）。pack 的 `error_patterns` ToolSpec 固定带
  `--strict` 封死 scanner 形态假绿。

## 用法示例

```bash
infra-daily-audit --repo-root /path/to/repo --json
infra-layout-audit --target /path/to/project --json --ownership /path/to/ownership.toml
infra-hygiene-audit --repo-root /path/to/repo --json
infra-error-patterns --repo-root /path/to/repo --json --strict
infra-self-audit --repo-root /path/to/repo --json
```

## 消费方式（scanner 配置）

消费仓通过 `.evolution/config.yml` 引用规则包：

```yaml
rule_packs:
  - pack: memory
```

pack 内工具自动并入 `audit_tools`；同名 inline 条目可覆盖 pack 定义，
`enabled: false` 可禁用单个工具（详见 engine `resolve_rule_packs`）。
