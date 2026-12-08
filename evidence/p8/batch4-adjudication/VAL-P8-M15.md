# VAL-P8-M15 · publish-pypi argv 零 token 全文件达成

**病单锚（真源 `tmp/workflow-audit-20261107/sicklist-fulltext.md` §中 M15）**：换票 `-H "Authorization: Bearer …"`（原 :116）与 mint `-d "{token: JWT}"`（原 :122-124）均在 argv；同文件自立纪律明言 argv 零 token（add-mask 只护日志不护 argv、共享池可 ps 读他人 argv），却只落实在 twine 腿。JWT 短时有效，定为中。

## 修法（三腿 stdin/env 收口）

| 腿 | 修前（argv 带 token） | 修后（token 只走 stdin/进程环境） |
|---|---|---|
| 换票（OIDC JWT 获取） | `curl -H "Authorization: Bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN}" URL` | `AUTH="${…TOKEN}" jq -r '"header = \"Authorization: Bearer \" + env.AUTH"' \| curl --config - URL`——JWT 经环境前缀进 jq 进程环境，jq 产出 curl config 行从 stdin 进 curl（header 值不进任何 argv） |
| mint（PyPI API token 换取） | `curl -X POST …/mint-token -d "{\"token\": \"${OIDC}\"}"` | `TOKEN="$OIDC" jq -nc '{token: env.TOKEN}' \| curl -X POST …/mint-token --data @-`——body 从 stdin 进 curl，JWT 不进 argv |
| twine 上传 | 已合规（`export TWINE_PASSWORD`） | 保持不变（TWINE_USERNAME/TWINE_PASSWORD 官方环境默认值） |

- jq 侧同步收口：不用 `--arg`/`--argjson`（token 同样会进 jq 进程 argv），一律 `env.AUTH` / `env.TOKEN` 环境语法取值。
- `::add-mask::${API_TOKEN}` 日志打码面保持不回退。
- 注释同步：Publish 步前补 P8-M15 落款段；twine 腿自立纪律段改写为「全文件达成」口径（换票/mint/twine 三腿同面收口）。
- 附带 hygiene：修后注释不再内嵌任何可运行的 argv 字面形态（rg 断言覆盖全文件含注释）。

## rg 断言（全文件，含注释）

```
rg -n 'Bearer \$\{|-d "\{token|-p "|--password|^\s*-u "|--arg |--argjson' .github/workflows/publish-pypi.yml
→ 零命中（exit 1，2026-11-08 实测）
```

契约测试 `tests/test_publish_pypi_token_hygiene.py::TestP8M15ArgvZeroToken`（11 断言）锁同一形态族：`--config -` 在位、Bearer 内插零命中、`--data @-` 在位、内插 body 零命中、`--arg`/`--argjson` 零命中、`env.AUTH`/`env.TOKEN` 在位、TWINE env 在位 + `-p`/`--password` 零命中、`Bearer ${`/`-d "{token`/`-u "` 全文件零命中、纪律段全文件达成落款、add-mask 保留、stdin 链路接端点两处。

## 验证输出（2026-11-08 本地）

- `pytest tests/test_publish_pypi_token_hygiene.py -q --no-cov` → **16 passed**（M15 11 + M17 3 + M4 2）。
- 红先实证：实现前同套件 **11 failed / 4 passed**（4 passed 为锚现状的守恒断言）。
- `actionlint .github/workflows/publish-pypi.yml`（连带 release-announce/droid-task）→ clean。
- 邻域回归：`tests/test_workflow_permissions_contract.py`（id-token 白名单钉面）+ `test_release_announce_contract.py` + `test_pypi_dist_name_contract.py` + `test_trigger_release_contract.py` → **139 passed**；`tests/test_droid_task_executor.py` 77 tests 全绿。
- `ruff check` + `ruff format --check`（新测试文件）→ clean。

## 真活体缺口与等价面

- publish-pypi 是 tag 触发的发布件，本批**不推 tag 不真跑发布**（红线：已停件不启用、发布面不折腾）。等价面=①curl `--config`/-`--data @-`/jq `env.` 语义为 curl 7.66+/jq 1.6 标准行为（runner-tools.toml 钉版层既有）；②行为面 diff 逐行核：两处 $(…) 捕获的管道两端语义不变、失败分支文案不变、add-mask 与 TWINE export 原样。
- 首个 tag 触发的发布 run 为真活体验点位：发布成功 + Publish 步日志无 token 明文（add-mask 生效面）。

Evidence 镜像：仓内 `evidence/p8/batch4-adjudication/VAL-P8-M15.md`。

---

## 修复记录（scrutiny r1 阻断③，2026-11-08）

**缺陷（validator 行为级复现）**：上表「换票」腿修后形态本身双错——①jq 程序
闭引号错位（`+ env.AUTH` 落在字面量内=惰性文本，env 永不求值）；②缺 `-n`
（管道中 jq 的 stdin=步骤 stdin=/dev/null，空输入零输出 exit 0）。合成效果：
curl `--config -` 读空配置→换票 GET 零 Authorization 头→401→首个 tag 发布
必红。本文件 16 断言子串测试把破损字面量原样锁死——TDD 全程假绿。

**修复两面（本 PR 追加 commit）**：
1. jq 程序改闭引号内插值形态：
   `AUTH="${…TOKEN}" jq -rn '"header = \"Authorization: Bearer \(env.AUTH)\""'
   | curl --config - …`——插值在字面量内求值、`-n` 断空 stdin 零输出缺陷。
2. 测试重指向+行为级断言：`test_exchange_leg_header_via_stdin_config` 锁修正
   形态+破损形态禁回潮；**新增 `test_exchange_leg_jq_output_behavior`**——
   从 workflow 文本提取 jq 程序原样执行：假 token 断言输出含 token 值、干净
   env 断言输出 `...Bearer null`（程序真读 env 非静态字面量）。

**活体双验证（2026-11-08 本机，dummy token）**：
- `AUTH=TESTTOK123 jq -rn '…\(env.AUTH)…'` →
  `header = "Authorization: Bearer TESTTOK123"`（env 真求值）
- 管道整链 `jq -rn | curl --config -` 对本地一次性回环服务器：server saw
  `['Authorization: Bearer TESTTOK123']`——curl 实发真头（对照：破损形态实发
  `['Authorization: Bearer ']` 空 token；无 -n 形态零输出零头）。

**教训**：子串存在性契约测试锁不住 shell 行为——凡 jq/curl/awk 管道改动必配
行为级执行断言（假值实跑+断言实际输出）；字面量拼接必须在闭引号语义内（插值
`\(...)`）或闭引号之外（`+ env.X`），错位即惰性文本。

**验证输出（修复后）**：
- `pytest tests/test_publish_pypi_token_hygiene.py -q --no-cov` → **17 passed**
- `actionlint .github/workflows/publish-pypi.yml` → clean
- `ruff check` + `ruff format --check` → clean
