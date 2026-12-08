"""P8 批4 契约：M15 argv 零 token / M17 发布门勘误 / M4 死代码退役标注。

- VAL-P8-M15: publish-pypi.yml OIDC 换票（Authorization header）与 mint
  （{"token": JWT} body）改 stdin/env 传值，全文件 argv 零 token 达成。
  病单 M15：共享池 runner 上并发 job 可经 ps 读到他人 argv；::add-mask::
  只护日志不护 argv；本文件自立纪律（argv 零 token）原只落实在 twine 腿，
  本契约锁定三腿全文件达成（token 只走 stdin 或进程环境）。
  〔scrutiny r1 修复 2026-11-08〕换票腿 jq 程序双错（闭引号吞 env.AUTH+
  缺 -n 零输出）被本文件 16 断言子串测试原样锁死（假绿）——修复 jq 程序
  为闭引号内插值形态（插值 env.AUTH）+ -n，测试重指向修正形态+新增**行为级
  输出断言**（假 token 实跑 jq、断言输出行含 token 值+无 env 时输出 null）。
  教训：子串存在性测试锁不住 shell 行为——凡 jq/curl 管道改动必配行为级
  执行断言。
- VAL-P8-M17: production environment protection rules 仓设置面一手核定谳
  （gh api environments/production：protection_rules 仅 branch_policy，无
  required reviewer / wait timer，created_at == updated_at）——release-please
  F-04 勘误（2026-10-19「实测无审批规则」）为真侧；release-announce 侧
  「required reviewer hdot123」注释按定谳 append-only 勘误（原文保留）。
- P8-M4 标注: droid-task.yml linear-gateway 死代码区文件头退役标注在位。
  删除缓行（大哥裁定）：只标注，删除清单呈报后再裁；本契约同时锁
  「标注不动刀」——死代码区行为面字节不变。
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PUBLISH_PYPI = REPO_ROOT / ".github" / "workflows" / "publish-pypi.yml"
RELEASE_ANNOUNCE = REPO_ROOT / ".github" / "workflows" / "release-announce.yml"
RELEASE_PLEASE = REPO_ROOT / ".github" / "workflows" / "release-please.yml"
DROID_TASK = REPO_ROOT / ".github" / "workflows" / "droid-task.yml"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ── VAL-P8-M15: publish-pypi argv 零 token 全文件达成 ─────────────────


class TestP8M15ArgvZeroToken:
    """换票/mint/twine 三腿 argv 零 token（rg 断言全文件）。"""

    def test_exchange_leg_header_via_stdin_config(self):
        """换票腿 header 经 jq 环境前缀构造 curl --config stdin 配置。

        scrutiny r1 重指向（2026-11-08）：原断言锁死的是**破损字面量**
        （闭引号错位使 `+ env.AUTH` 成惰性文本 + 缺 -n 空输入零输出）——
        子串存在性测试放行了零 Authorization 头的请求（假绿 TDD 重演）。
        现锁**行为级形态**：`jq -rn '"header = \"Authorization: Bearer
        \\(env.AUTH)\""'`——闭引号含插值、-n 断空 stdin、输出单引号值；
        行为级输出断言见本类 test_exchange_leg_jq_output_behavior。
        """
        text = _text(PUBLISH_PYPI)
        assert "--config -" in text, (
            "OIDC 换票 curl 必须用 --config - 从 stdin 读 header 配置（P8-M15 argv 零 token）"
        )
        assert 'AUTH="${ACTIONS_ID_TOKEN_REQUEST_TOKEN}" \\' in text, (
            "JWT 须经 AUTH= 前缀进 jq 进程环境（不进 argv），由 jq 构造 config 行"
        )
        # 修正形态：插值 \(env.AUTH) 在闭引号内求值；-n 断空 stdin 零输出缺陷。
        # （两个分离锚而非整行字节锁：防 whitespace 漂移假红，同时双锚不齐=坏）
        assert "jq -rn" in text, "换票腿 jq 必须 -n（管道空 stdin 不带 -n=零输出，scrutiny r1）"
        assert '\\"Authorization: Bearer \\(env.AUTH)\\"' in text, (
            "换票腿 jq 程序必须是闭引号内插值形态 \\(env.AUTH)（+ env.AUTH 在字面量外/内"
            "都不对：字面量拼接错位=env 惰性，scrutiny r1 实证）"
        )
        assert '\'"header = \\"Authorization: Bearer \\" + env.AUTH"\'' not in text, (
            "破损字面量形态（闭引号吞 + env.AUTH）禁回潮（scrutiny r1）"
        )

    def test_exchange_leg_jq_output_behavior(self):
        """行为级断言：以假 token 实跑换票腿 jq 程序，输出行含 token 值。

        子串存在性锁不住行为（M15 假绿根因）——本测试从 workflow 文本**提取**
        jq 程序原样执行：输出必须= curl config 单行、双引号包裹、含 env 注入
        的 token 值（=env.AUTH 被真求值 + -n 后空 stdin 仍产输出）。
        """
        import os
        import subprocess

        text = _text(PUBLISH_PYPI)
        marker = "jq -rn '"
        start = text.index(marker) + len(marker)
        end = text.index("'", start)
        program = text[start:end]

        fake = "UNITTEST-FAKE-TOKEN-42"
        env = dict(os.environ, AUTH=fake)
        proc = subprocess.run(["jq", "-rn", program], env=env, capture_output=True, text=True)
        assert proc.returncode == 0, f"jq 非零退出：{proc.stderr}"
        out = proc.stdout
        assert out.strip(), "jq 输出为空（-n 缺失/程序空转=换票腿饿死形态）"
        assert fake in out, f"jq 输出不含 token 值（env.AUTH 未被求值=惰性文本形态）：{out!r}"
        # curl config 形：`header = "Authorization: Bearer <TOKEN>"` 单引号值
        assert out.strip() == f'header = "Authorization: Bearer {fake}"', (
            f"输出须为单行 curl config 引号值（curl 实发该头），got {out!r}"
        )
        # 干净 env（无 AUTH）时插值应产 null——防止程序退化成静态字面量
        env_clean = {k: v for k, v in os.environ.items() if k != "AUTH"}
        proc2 = subprocess.run(
            ["jq", "-rn", program], env=env_clean, capture_output=True, text=True
        )
        assert proc2.returncode == 0 and "UNITTEST" not in proc2.stdout
        assert proc2.stdout.strip() == 'header = "Authorization: Bearer null"', (
            "程序必须真读 env.AUTH（无 AUTH 时输出 null，静态字面量不会）"
        )

    def test_exchange_leg_no_header_token_in_argv(self):
        """换票腿原 -H "Authorization: Bearer ${...}" argv 形态清零。"""
        text = _text(PUBLISH_PYPI)
        assert '-H "Authorization: Bearer ' not in text, (
            "publish-pypi.yml 存在 Authorization header 直插 argv 形态（P8-M15 未达成）"
        )

    def test_mint_leg_body_via_stdin(self):
        """mint 腿 body 经 --data @- stdin 传值，token 经 TOKEN= 环境前缀进 jq。"""
        text = _text(PUBLISH_PYPI)
        assert "--data @-" in text, (
            "mint-token body 必须经 --data @- stdin 传入（P8-M15 argv 零 token）"
        )
        assert 'TOKEN="$OIDC" jq -nc' in text, (
            "mint 腿 JWT 须经 TOKEN= 前缀进 jq 进程环境（不进 argv）"
        )

    def test_mint_leg_no_inline_json_body(self):
        """mint 腿原 -d "{...}" 内插 JSON argv 形态清零。"""
        text = _text(PUBLISH_PYPI)
        assert '-d "{\\"token\\"' not in text, (
            "publish-pypi.yml 存在 -d 内插 token JSON 的 argv 形态（P8-M15 未达成）"
        )

    def test_no_token_via_jq_argv(self):
        """jq --arg / --argjson 传 token 同样进 jq 进程 argv，禁用（P8-M15）。"""
        text = _text(PUBLISH_PYPI)
        for pat in ("--arg ", "--argjson"):
            assert pat not in text, f"publish-pypi.yml 存在 {pat}（jq 参数面 argv，P8-M15）"

    def test_jq_reads_token_from_env_not_arg(self):
        """两腿 jq 均经 env. 语法取值（jq 进程 argv 零 token）。"""
        text = _text(PUBLISH_PYPI)
        assert "env.AUTH" in text, "换票腿 jq 须从环境 AUTH 取 JWT"
        assert "env.TOKEN" in text, "mint 腿 jq 须以 {token: env.TOKEN} 从环境取值"

    def test_twine_leg_env_not_argv(self):
        """twine 腿保持 TWINE_PASSWORD env 传值；-p/--password argv 形态零命中。"""
        text = _text(PUBLISH_PYPI)
        assert 'export TWINE_PASSWORD="${API_TOKEN}"' in text, (
            "twine 上传凭证必须走 TWINE_PASSWORD env（官方环境默认值）"
        )
        assert '-p "' not in text, "publish-pypi.yml 存在 -p 直插 argv 形态（P8-M15）"
        assert "--password" not in text, "publish-pypi.yml 存在 --password argv 形态（P8-M15）"

    def test_full_file_zero_token_bearing_argv_patterns(self):
        """全文件 rg 断言：token 承载 argv 形态（Bearer 内插/-d 内插/-u）零命中。"""
        text = _text(PUBLISH_PYPI)
        assert "Bearer ${" not in text, "Bearer ${VAR} 形态即 argv 传 token（P8-M15）"
        assert '-d "{token' not in text, "-d 内插 token body 形态残留（P8-M15）"
        assert '-u "' not in text, "publish-pypi.yml 不得出现 -u user:pass argv 形态（P8-M15）"

    def test_self_imposed_discipline_updated_to_full_coverage(self):
        """自立纪律段在位且声明全文件达成（P8-M15 落款）。"""
        text = _text(PUBLISH_PYPI)
        assert "argv 零 token" in text, "argv 零 token 自立纪律段必须保留"
        assert "P8-M15" in text, "纪律段须带 P8-M15 全文件达成落款"

    def test_add_mask_retained(self):
        """:add-mask:: 防护不回退（日志面仍打码）。"""
        text = _text(PUBLISH_PYPI)
        assert "::add-mask::${API_TOKEN}" in text

    def test_stdin_payloads_reach_their_curls(self):
        """两处 stdin 传值接到正确的 curl：换票 config 与 mint body 同步到位。"""
        text = _text(PUBLISH_PYPI)
        # 换票：jq 构造 config 行 → curl --config - → OIDC 端点
        assert "${ACTIONS_ID_TOKEN_REQUEST_URL}&audience=pypi" in text
        # mint：jq 组装 → curl --data @- → mint-token 端点
        assert "https://pypi.org/_/oidc/mint-token" in text


# ── VAL-P8-M17: 发布门定谳勘误（append-only） ─────────────────────────


class TestP8M17AnnounceErratum:
    """release-announce 错误侧注释勘误（载体退役后的历史档口径）。

    2026-11-11（frontdoor-notify-leg）：release-announce.yml 推送腿已退役
    删除，勘误段随载体转入 git 历史（append-only 精神：历史不改写）。
    release-please 真侧 F-04 勘误段仍在仓、仍锁。本类保留真侧断言＋退役
    记载锚；errata 全文可考于退役前历史提交（CHANGELOG/历史 blob）。
    """

    def test_release_please_true_side_untouched(self):
        """真侧（release-please F-04 勘误段）保持原样，不被退役批改动。"""
        text = _text(RELEASE_PLEASE)
        assert "F-04 勘误" in text
        assert "实测无审批规则" in text

    def test_announce_workflow_retired(self):
        """推送腿载体已退役删除（勘误随载体入历史，不在在役树）。"""
        assert not RELEASE_ANNOUNCE.exists(), (
            "release-announce.yml 已随死推送腿退役（2026-11-11），禁止复活"
        )


# ── P8-M4: droid-task 死代码退役标注（删除缓行） ──────────────────────


class TestP8M4RetirementHeadnote:
    """droid-task.yml 文件头 M4 退役标注在位；死代码区字节不动。"""

    def test_retirement_headnote_present(self):
        text = _text(DROID_TASK)
        assert "P8-M4" in text, "文件头须带 P8-M4 退役标注落款"
        assert "删除缓行" in text, "标注须记载大哥删除缓行裁定"
        assert "linear-gateway 死代码" in text

    def test_dead_code_intact_annotation_only(self):
        """标注不动刀：两处 linear-gateway 行为锚与死代码 env 引用原样在位。

        m2 并轨勘误（2026-11-10）：第三锚 'if [ "$P_KIND" = "linear-gateway" ]'
        （旧兜底腿 linear 复查分支）已随 2026-11-10 m2 并轨退役——droid-task.yml
        文件头 P8-M4 标注同步记载该退役（见「Failure fallback 腿退役」注释块）。
        契约意图不变：死代码只注释不删除，行为锚与文件头标注同源对账。
        """
        text = _text(DROID_TASK)
        assert "if: github.event.client_payload.kind == 'linear-gateway'" in text
        assert "P_IDENTIFIER: ${{ github.event.client_payload.context.identifier }}" in text
