# 10 号件——六列对照表快照（统一主张的机械真源）

- 快照树：main@f74447d
- 在树正本：`evidence/step4-api-wall/closeout/11-crosswalk-table.md`（本件不复制全文，防双源；逐字节核对用 verify 命令，见 60 号件 R1/R2）
- 生成器：`evidence/step4-api-wall/closeout/gen-crosswalk-table.py`（render/verify/selftest 三模式）
- 本树验证终态（2026-11-26T02:11:09Z 实跑）：`verify: OK — 11 号件生成段与渲染输出逐字节一致` exit 0；`selftest: PASS — 全部已知坏 fixture 经真 verify 路径捕获（CAUGHT）＋clean 对照通过` exit 0

## 1. 六列结构（M1 落地终态）

能力／权威契约／权威实现（file:line，AST 机械推导零手抄）／内外调用者（internal/external/workflow 三面，消费仓实抽行带采样日期标注）／授权（governance_face/audit_face/token_scope 三要素）／验证（contract_tests/probes/probe_notes，verification 键投影——生成器从 TOML verification 键渲染，非硬编码散文）。

## 2. 表⇄真源强一致机制（防「两份登记冒充统一」的结构性证据）

- 表由生成器从**两 TOML＋守卫 --impact 实跑**推导，非独立真源：任何一格人工篡改或真源漂移未重渲染 → verify exit 1（MISMATCH 诊断打印首个相异单元格）。
- 篡改负向已证（M1 六族 selftest fixture）：impl-anchor 漂移／authorization 格／verification 键／TOML 真源／消费抽样行丢采样日期——全部 CAUGHT。
- 契约锁：`test_crosswalk_verification_column_from_toml_key`（验证列回退硬编码即红）＋`test_crosswalk_selftest_exercises_real_verify_path`（selftest 完全回退重言判定即红）。

## 3. 已知边界（scrutiny 实测，防夸大——引用本表时必须一并声明）

1. verify 只对 BEGIN/END 标记间生成段逐字节比较；标记外手写散文（版本锚等）不在执法范围。
2. 锚表 34 锚中 17 个是 `:1` 文件头兜底（模块级 api 条目锚不到 def 行的口径），非全部 def 行级。
3. 防回退契约锁不挡部分回归：把 selftest fixture 循环的 `cmd_verify(body)` 换回重言判定、clean 对照不动时，锁不响而假绿通道重开——改生成器判定逻辑必须手跑桩攻击（library/registry-verdicts.md 实测帧）。
4. 「锚定 N」＝TOML api 条目数，不是锚个数（符号级条目每符号一锚，行内可重复出现）。

## 4. 版本锚口径

登记面无独立版本字段（git 单一真源＋契约测试锁）；对外轨道＝镜像仓 release tag（现值 v0.34.0，`.release-please-manifest.json` 与 pyproject 同步）；版本锚仅在 11 号件标记外散文第 6 行，生成器不含版本引用。
