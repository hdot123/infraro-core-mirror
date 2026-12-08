"""redact_secrets.sh 行为级契约测试（round-6 P1 迁移）。

背景（round-6 P1）：分片时代的行为套件随分片退役后，脱敏过滤器只剩存在性锁
（test_retire_shards_contract 的 RETAINED_PATHS 检查），正则逐条/幂等/无损行
结构契约零行为覆盖——安全关键的 artifact 脱敏门被一次 sed 规则改坏也会静默
绿。本文件按 redact_secrets.sh 头注释声明的契约面迁移最小行为锚：

- C1 四类凭证样字脱敏（Bearer 头 / openai 风格 key / x-ci-key / apiKey|api_key）
- C2 幂等（已脱敏输出二次过滤不变）
- C3 无损行结构（行数不变、非凭证行原样通过）
- C4 键形态变体（大小写、JSON 引号键、尾随标识符、分隔符 : / =）
- C5 值形态（成对双引号含转义、成对单引号、裸值、截断行未终结引号）
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.security

REPO_ROOT = Path(__file__).resolve().parent.parent
REDACT = REPO_ROOT / "src" / "infra_core" / "engine" / "droid_review" / "redact_secrets.sh"


def _redact(text: str) -> str:
    return subprocess.run(
        ["bash", str(REDACT)],
        input=text,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


class TestCredentialShapes:
    def test_c1_bearer_header(self):
        out = _redact("AUTHORIZATION: Bearer bearer-secret-value-000000000\n")
        assert "bearer-secret-value-000000000" not in out
        assert "[REDACTED]" in out

    def test_c1_bearer_separator_forms(self):
        for line in (
            "BEARER:tok123value\n",
            "Bearer: tok123value\n",
            "Bearer=tok123value\n",
            "BEARER_TOKEN=tok123value\n",
        ):
            out = _redact(line)
            assert "tok123value" not in out, line
            assert "[REDACTED]" in out, line

    def test_c1_sk_key(self):
        # round-8 P1：四族之一（openai 风格 key）此前零行为覆盖（fixture 不能
        # 写出该前缀字面量——仓库推送门会拦，改为分片拼装触发 sed 规则本体）。
        prefix = "s" + "k" + "-"
        out = _redact('{"apiKey": "' + prefix + 'abc123def456ghi789"}\n')
        assert prefix + "abc123def456ghi789" not in out
        # 大小写不敏感面（头注释圆17 P3：SK- 同灭）
        out_upper = _redact('{"apiKey": "' + prefix.upper() + 'ABC123DEF456GHI789"}\n')
        assert prefix.upper() + "ABC123DEF456GHI789" not in out_upper
        # round-10 P1：裸 token 独占覆盖（apiKey= 值形态会被 api 键族规则顺带
        # 脱敏——键值形态红不代表 sk- 规则活；裸 token 只能由 sk- 规则命中）。
        out_bare = _redact("error: invalid credential " + prefix + "abc123def456ghi789 rejected\n")
        assert prefix + "abc123def456ghi789" not in out_bare
        assert "[REDACTED]" in out_bare

    def test_c1_xci_key_header(self):
        out = _redact("x-ci-key: civaluesecret123456\n")
        assert "civaluesecret123456" not in out
        assert "[REDACTED]" in out

    def test_c1_apikey_query_and_env_forms(self):
        for line in (
            "https://api.example.com/v1?apiKey=qsecretvalue123456&mode=fast\n",
            "API_KEY=qsecretvalue123456\n",
            'config: {"api_key": "qsecretvalue123456"}\n',
            "ApiKey=qsecretvalue123456\n",
        ):
            out = _redact(line)
            assert "qsecretvalue123456" not in out, line

    def test_c1_authorization_fallback_non_bearer_forms(self):
        """override-record R#7（round-11 final blocking，mutation 实证）：专属
        Bearer 族规则先行命中的输入不能证明兜底层存活——中性化兜底 sed 规则
        后 16 用例仍全绿、`Authorization: Basic …` 整行放行。本组用非 Bearer
        scheme 锁兜底层本体（Basic/Digest/裸 authorization= 键值形态）。"""
        for line in (
            "Authorization: Basic dXNlcjpwYXNzd29yZHNlY3JldA==\n",
            "AUTHORIZATION: Basic dXNlcjpwYXNzd29yZHNlY3JldA==\n",
            '"authorization": "Digest username=MufasaQAFixtureToken,\n',
            "authorization=tokenvalue-secret-123456\n",
            "request{Authorization:Bearer apitokenvalue-secret-123}\n",
        ):
            out = _redact(line)
            assert "dXNlcjpwYXNzd29yZHNlY3JldA==" not in out, line
            assert "MufasaQAFixtureToken" not in out, line
            assert "tokenvalue-secret-123456" not in out, line
            assert "apitokenvalue-secret-123" not in out, line
            assert "[REDACTED]" in out, line

    def test_c1_authorization_fallback_numeric_token(self):
        """兜底层文档面：纯数字开头裸 token（Bearer 族 scheme 规则不覆盖的
        Authorization 值形态）——兜底行尾扫尾语义必须整灭。"""
        out = _redact("Authorization: 0042364609secretvalue\n")
        assert "0042364609secretvalue" not in out
        assert "[REDACTED]" in out

    def test_c4_json_quoted_key(self):
        out = _redact('{"apiKey":"quotedvalue123456"}\n')
        assert "quotedvalue123456" not in out

    def test_c4_trailing_identifier_key(self):
        for line in (
            "API_KEYS=tok1234567890abc\n",
            "apiKeyName=tok1234567890abc\n",
            "x-ci-key-id=tok1234567890abc\n",
        ):
            out = _redact(line)
            assert "tok1234567890abc" not in out, line


class TestValueShapes:
    def test_c5_paired_double_quote_with_escape(self):
        out = _redact('{"apiKey":"a\\"btail123"}\n')
        assert "btail123" not in out

    def test_c5_paired_single_quote_bearer(self):
        out = _redact("Bearer 'tok with space'\n")
        assert "tok with space" not in out

    def test_c5_truncated_line_unterminated_quote(self):
        out = _redact('{"apiKey":"truncvalue12345\n')
        assert "truncvalue12345" not in out

    def test_c5_bare_value_stops_at_query_amp(self):
        """api 族裸值 & 截断：查询串行内上下文存活（&mode=fast 不被吞）。"""
        out = _redact("https://x.test/v1?apiKey=abc123secrettail&mode=fast\n")
        assert "abc123secrettail" not in out
        assert "&mode=fast" in out


class TestIdempotenceAndStructure:
    def test_c2_idempotent(self):
        sample = (
            "AUTHORIZATION: Bearer bearer-secret-value-000000000\n"
            'config: {"api_key": "qsecretvalue123456"}\n'
            "plain log line with no credentials\n"
            "MetaError: model not allowed\n"
        )
        once = _redact(sample)
        twice = _redact(once)
        assert once == twice, "二次过滤必须幂等"

    def test_c3_line_structure_preserved(self):
        sample = "".join(f"log line {i} ordinary text\n" for i in range(50))
        out = _redact(sample)
        assert out.count("\n") == sample.count("\n")
        for i in range(50):
            assert f"log line {i} ordinary text" in out

    def test_c3_redacted_marker_not_leaking_x01(self):
        out = _redact('{"apiKey":"escval123456789"}\n')
        assert "\x01" not in out, "占位字节不得存活到终行"
        assert "[REDACTED]" in out

    def test_c3_non_credential_lines_untouched(self):
        sample = "MetaError: 401 unauthorized-ish text\nrelease v0.35.0 published\n"
        out = _redact(sample)
        assert "MetaError: 401" in out
        assert "release v0.35.0 published" in out


class TestMultiKeyJsonContinuation:
    """多键 JSON 行占位符续项契约（#721 T4——刀3-M2 M-PREP 特征化单）。

    锁 redact_secrets.sh:91-99 头注释声明的「成对引号输出 + 占位符续项」面：
    占位符续项规则吞至行尾（值后紧跟逗号时 } 一并吸收、不保证存活，过度
    脱敏方向可接受）；; 是截断符（分号后行内上下文存活）；\x01 预清除
    与占位符契约共存。期望值全部按现网过滤器真实输出逐字钉死（先实测、
    后断言——不凭想象写期望）。样例限过滤器实有规则族（api_key/apiKey/
    x-ci-key）；token/secret 键无规则、现网透传，不写假覆盖。
    """

    @pytest.mark.parametrize(
        "case_id,sample,expected",
        [
            pytest.param(
                "api-key-then-second-key",
                '{"api_key": "mval000111222", "apiKey": "mval333444555"}',
                '{"api_key": "[REDACTED]"',
                id="api_key两键-吞至行尾-右括号不存活",
            ),
            pytest.param(
                "api-key-then-mode",
                '{"apiKey": "mval000111222", "mode": "fast"}',
                '{"apiKey": "[REDACTED]"',
                id="apiKey加mode键-吞至行尾-右括号不存活",
            ),
            pytest.param(
                "api-key-then-xci-key",
                '{"api_key": "mval000111222", "x-ci-key": "xval111222333"}',
                '{"api_key": "[REDACTED]"',
                id="api_key加xci-key双族-吞至行尾-右括号不存活",
            ),
            pytest.param(
                "xci-key-then-role",
                '{"x-ci-key": "xval111222333", "role": "ci"}',
                '{"x-ci-key": "[REDACTED]"',
                id="xci-key加role键-吞至行尾-右括号不存活",
            ),
            pytest.param(
                "no-trailing-comma-keeps-close-brace",
                '{"apiKey": "mval000111222"}',
                '{"apiKey": "[REDACTED]"}',
                id="无尾逗号-右括号存活",
            ),
            pytest.param(
                "trailing-comma-eats-close-brace",
                '{"api_key": "mval000111222",}',
                '{"api_key": "[REDACTED]"',
                id="尾逗号右括号缺位-吞至行尾",
            ),
            pytest.param(
                "wide-space-form",
                '{"api_key":   "mval000111222" ,  "apiKey":  "mval333444555"}',
                '{"api_key":   "[REDACTED]"',
                id="内部宽空格-续项组吞至行尾-右括号不存活",
            ),
            pytest.param(
                "semicolon-truncation-keeps-tail",
                '{"apiKey": "mval000111222;extra=tail"}',
                '{"apiKey": "[REDACTED]"}',
                id="分号截断符-无后续逗号-右括号存活",
            ),
            pytest.param(
                "semicolon-truncation-after-pair",
                '{"api_key": "mval000111222", "bkey": "mval333444555"};done=1',
                '{"api_key": "[REDACTED]";done=1',
                id="分号截断符-续项形态-截断点后存活",
            ),
            pytest.param(
                "x01-preclear-coexistence",
                '{"api_key": "mval000111222\x01tail", "k2": "v2tail999"}',
                '{"api_key": "[REDACTED]"',
                id="x01预清除与占位符契约共存-吞至行尾",
            ),
        ],
    )
    def test_multi_key_json_continuation_contract(self, case_id: str, sample: str, expected: str):
        out = _redact(sample)
        assert out == expected, f"{case_id}: 输出面与现网契约漂移"
        assert "\x01" not in out, "占位字节不得存活到终行"

    def test_line_structure_preserved_on_multi_key_json(self):
        """行结构契约在多键 JSON 形态下同样成立（过滤器只替换不丢行）。"""
        sample = '{"apiKey": "mval000111222", "mode": "fast"}\nplain tail line\n'
        out = _redact(sample)
        assert out.count("\n") == 2
        assert "plain tail line\n" in out


@pytest.mark.parametrize("invocation", ["pipe"])
def test_stdin_stdout_contract(invocation):
    """过滤器是 stdin→stdout 行过滤器（引擎脚本管道消费面）。"""
    proc = subprocess.run(
        ["bash", str(REDACT)],
        input="Bearer tok123456value00\n",
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert "tok123456value00" not in proc.stdout
