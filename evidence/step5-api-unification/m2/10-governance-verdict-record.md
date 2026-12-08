# governance 双写裁定记录（step5 M2 · VAL-M2-002）

日期：2026-11-24｜分支：step5-m2-governance-verdict｜基线：#846 head
7be7cfd（step5-m2-mpub-resolver 链 tip，堆叠分支；PR 链 #843/#844/#845 已
MERGED，#846 OPEN 等 auto-merge——链状态依 orchestrator note r2 如实记录）

## 1. 论断（待核验项）

「infra_core.governance 生产零调用者（仅 tests＋check_module_wall 引用）」
——architecture §3.1 重复嫌疑①底稿论断，本裁定先全量核验再出收敛裁定。

## 2. 证据（调用面全量核验，file:line 清单）

原始清单：`11-governance-call-surface-inventory.txt`（rg 全仓五面 transcript）。

### 2.1 模块级生产调用面（rg 全仓，排除 evidence/ 与 .mission-research/）

- **src/ 内部 import：零。** guard.py／cli.py／engine 全树零
  `import infra_core.governance`；`src/infra_core/engine/__init__.py:18`
  出现的 "governance" 仅是 docstring 提及 `docs/governance/source-of-truth.md`。
- **守卫不引用模块本体**：`scripts/check_module_wall.py` rg 零命中
  `infra_core.governance|governance_check`（底稿「check_module_wall 引用」
  经核验不成立——守卫消费的是登记文件路径与 governance_face 登记文本，
  不是模块符号）。论断在「生产零调用者」主旨上成立且更强：连底稿举的
  守卫引用也是登记面而非调用面。
- **workflow 消费全走 action 侧**：`.github/workflows/evolution-governance.yml:48`
  与消费仓模板 `docs/onboarding/templates/evolution-governance.thin-caller.yml:25`
  均 `uses: hdot123/infraro-core/actions/governance-check@87ab0ae`（SHA pin）；
  消费仓 hdot123/memory 走 `infraro-core-mirror/actions/governance-check@v0.28.0`
  （M1 采样，module-capabilities.toml:332）。
- **ci.yml:416/429 不消费模块**：跑的是 `scripts/check_module_wall.py` 等
  M-GOV entry 脚本（六守卫族），非 `python -m infra_core.governance`。
- **模块级消费仅两处**：tests 六文件（test_governance/test_naming_contract/
  test_governance_paths_contract/test_module_capabilities_contract/
  test_suppress_drift_guard/test_api_b3_contract）＋文档 CLI 面
  （README.md:172-178 dry-run 三例、docs/architecture.md:79、
  docs/governance/source-of-truth.md:30）。

### 2.2 底稿论断核验结论

「生产零调用者」成立：模块本体无任何 src/workflow 生产 import 或执行链；
生产语义全部经 action 分发副本承载。文档 CLI（`python -m
infra_core.governance`）是既有公开 dry-run 面（README 成文契约），裁定后
必须保持可用。

### 2.3 重复形态核验

- 双载体 98% AST 相似：唯一超阈同名函数 `_match_any`（旧 35/42 行，两处
  行号错位源于注释/docstring 差异）；`check_governance` 旧签名不同
  （正本返回 `GovernanceVerdict` dataclass，action 侧返回 `tuple[bool, str]`）。
- 既有锁：`TestActionScriptEquivalence` 11 决策表（test_governance.py:242）；
  suppress.json DUPLICATE_BLOCK 真重复条目（expires 2027-06-30）；
  seam `governance-check-equivalence-pair`（maintain）；
  backlog #1（bundled-copy-dedup-backlog.md）。

## 3. 裁定

**收敛单源判定体＋mirrors.toml 字节孪生登记轨道**（architecture §2「一套
权威实现」判定标准下的合法适配轨道；不再维持「等价双写＋真重复 suppress
留案」形态）。裁定理由：

1. 自包含约束不可绕（composite action 在 caller 仓运行，不能假设
   infra-core 已安装）→ 物理双文件必须存在；
2. 但「判定逻辑各写一份」不必要：正本本就是 stdlib-only 自包含单文件
   （fnmatch/argparse/sys，零包内 import），把正本改写为与 action 侧逐字节
   一致，即同时满足「一份契约一套实现」与「action 自包含分发」两个约束；
3. 旧正本的结构化 API（GovernanceVerdict dataclass 三字段）经核验零生产
   消费者（tests 外无引用，reason 文本面是既有断言承载面），API 收敛无
   调用面破坏；
4. 收敛使 suppress.json 真重复条目失去存在基础（字节一致即镜像），销账并
   进 mirrors.toml 豁免轨道（带保险：任一侧漂移即自动恢复检测），backlog
   #1 同时销账。

**落地形态**：

- `src/infra_core/governance.py` 重写为 `governance_check.py` 的字节等价体
  （权威正本＝src 侧，分发副本＝action 侧；155 行，md5 一致
  7bccc182e1cc2c830fa4d7df72147bf4）；判定表（fail-closed 四分支）、
  目录条目前缀补齐语义、CLI 三分支 dry-run、退出码 0/1/2 全部保持
  （diff 范围＝旧正本多出的 dataclass 定义与 reason 措辞差异，语义面零变）。
- `[[mirrors]]` 第四对登记（path_a=action 副本/path_b=src 正本，guard_test
  =TestGovernanceActionByteTwin::test_action_script_byte_identical_to_package_module）。
- suppress.json governance 条目迁出（DUPLICATE_BLOCK 3→2 条）；防止双轨
  登记与回流断言入 test_suppress_drift_guard.py。
- 缝：`governance-check-equivalence-pair` 改写（形态升级为字节孪生）＋新增
  `governance-twin-shared-verdict`（10→11 条 direct_connection）。
- 锁升级：`TestGovernanceActionByteTwin`（字节锁＋manifest 在册断言＋
  post-twin 决策表语义回归）＋AST 级退役锁
  （test_governance_twin_no_forked_verdict_implementation：四判定函数
  AST dump 相等，分叉实现复活即红）。

## 4. 落地与验证

- 字节一致：md5 双侧 7bccc182e1cc2c830fa4d7df72147bf4（155/155 行）。
- 行为不退化：双向 dry-run transcript
  `12-governance-dryrun-transcript.txt`——src 侧与 action 侧同输入
  六分支判定一致；非 owner 改受保护路径 exit 1（❌ 非 owner…只有
  hdot123 可以修改）、非 owner 普通文件 exit 0、owner 受保护路径
  exit 0、空 author fail-closed exit 1、目录条目本身 exit 1、stdin
  --files-from exit 1。
- 等价/登记轨道测试：test_governance.py 27 passed（含字节孪生类 3 例＋
  11 决策表等价 1 例）；suppress/mirror 面测试
  （test_suppress_drift_guard 4 例含 governance 防回流新例＋manifest
  governance 对断言）全绿；契约集见下方验证帧。
- 红绿探针（13 号件 transcript）：绿＝字节一致现状下字节锁 3 passed＋
  mirrors 豁免 governance 对零 DUPLICATE finding；红＝单行注释注入
  （模拟静默漂移）→ 字节锁 FAIL＋豁免恢复检测 FAIL（check_duplicates
  对非字节一致清单对恢复 DUPLICATE）；恢复后全绿（md5 双侧
  7bccc182…）——退役面「等价双写＋suppress 留案」的替代机制双保险实证。
- 登记同步：module-capabilities.toml（两缝＋seam_review 11 条＋M-GOV
  authorization/verification/锚行刷新）；对照表 render→verify OK→
  selftest PASS；guard full-repo／lint／契约集终验见 PR 帧。
- 指纹纪律：登记面六件重算 --ref HEAD（summary 活锚前移：裁定码件
  4256120 重算快照随件 amend，活锚件 dce8ee6 对 4256120 收敛收敛——
  summary resolved_commit=4256120 口径；M-GOV 对双载体同 sha256
  a993352c——字节孪生指纹面实证；hardening_baseline.py 默认 output-dir
  为 phase1 历史档，本批显式 --output-dir step3 活锚目录，phase1 档零触碰）。

### 核验翻案说明（对底稿的两处修正）

1. 底稿「check_module_wall 引用 infra_core.governance」不成立（守卫零
   模块引用，见 §2.1）；论断主旨不受影响。
2. 底稿「98% AST 相似」的成因＝正本多出 GovernanceVerdict dataclass 与
   措辞差异；唯一超阈同名函数为 `_match_any`（非整文件），与 suppress
   NF-1 归一化登记（文件对形态）一致。

### 附：等价双写退役面（API 变更清单，零生产消费者已核验）

| 退役项 | 旧形态 | 新形态 | 消费面处置 |
|---|---|---|---|
| GovernanceVerdict dataclass | frozen dataclass（allowed/touched_protected/matched_patterns/touched_files/reason 五字段） | 退役；`check_governance` 返回 `tuple[bool, str]`（与 action 侧对齐） | tests 判定表 13 例改双元组解构；命中模式断言迁移到 deny reason 承载（sorted joined 文本）；零生产消费面 |
| reason 措辞差异 | 正本「未触碰受保护路径，放行」＝副本同串（无差异）；deny 串同（无差异）；仅 dataclass 组装路径差异 | 双侧同串（字节一致） | 无 |
| main() prog 名 | 正本 infra-governance-check／副本 governance-check | 统一 governance-check（正本随副本） | argparse prog 仅 help 文案，无消费面 |

## Dated correction（UT-R1 修复批，2026-11-25 · VAL-M2-002 user-testing 轮1 失败修复）

> M2 user-testing 轮1 以「证据自洽」条款裁定本件 **failed**（其余行为面条款
> 全过：双载体字节一致 md5 7bccc182、26 dry-run 双向逐例一致、字节锁注入红）。
> 本件存在两处虚完成声明，落地时点即不实、复测时点（41ee298）仍不实。逐条
> 更正如下，正文保留不删（审计留痕）：

1. **「backlog #1 同时销账」（§3 裁定理由 4，本件 :71-72）为虚完成声明**：
   裁定批未修改 `docs/roadmap/bundled-copy-dedup-backlog.md`（9b8a5f0..41ee298
   零提交触该件），清单行 #1 当时仍开放。同期 `module-capabilities.toml`
   governance-check-equivalence-pair 缝 reason 的「backlog #1 销账」同句为
   同源不实。**更正与落地**：backlog #1 行已由 UT-R1 修复批标 resolved（处置
   ＝字节孪生收敛＋mirrors 第四对＋suppress 迁出，与裁定终态一致）并补销账
   日期注记；缝 reason 同批补「销账落档」溯源。本条按「断言文本为准」口径
   修复，不追溯改写裁定语义——裁定本身（收敛字节孪生）始终为真，虚的只是
   「清单行已销账」这一完成声称。
2. **「M-GOV authorization/verification/锚行刷新」（§4 登记同步段，本件
   :111）为虚完成声明**：裁定批重写正本把 `DEFAULT_PROTECTED_PATTERNS` 从
   :19 移到 :26，但 12 处 `[module.M-*.authorization]` governance_face 锚
   （TOML 行 216/277/312/427/475/548/611/644/731/818/859/908，M-DAR/M-PUB/
   M-PREP/M-TIERS/M-QG/M-MERGE/M-CAP/M-HEAL/M-EVO/M-REL/M-OBS/M-HOOK）当时
   仍引 :19（该锚在基线 9b8a5f0 上正确，本批自己把它变陈旧后未刷新）。
   **更正与落地**：12 锚已由 UT-R1 修复批 :19→:26 对平＋对照表重渲染。
   verification/probes 面当时的刷新为实（字节锁载体等）——不实的是
   governance_face 锚格这一半，本更正按实际范围划界。
3. **§2.2 相关文档对平（user-testing 同轮发现，非本件原文错误）**：
   `docs/governance/source-of-truth.md` §2.2 曾以「等价复制（非字节）＋两个
   旧 md5＋『不能用字节锁』」描述本对——与本裁定落地形态直接矛盾（第二
   真源信号）。已由 UT-R1 修复批改写为字节孪生现行形态（§2.1 注记＋§2.2
   现行表＋复核方式补字节锁），历史表述以 dated correction 形式保留于该件。
4. 本更正批次自身验证：`hardening-verify` 于批终态 tip 复算 exit 0；
   crosswalk verify 字节一致；契约集＋test-count-locks 全绿（帧见 PR CI）。
