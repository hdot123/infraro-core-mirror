"""RPACK-F-17 特征化锁面：共享 list 序敏感面的签名重构（Phase-8 RUL-P8-C 重开施工）.

锁三件（m1-batch3 §A2④ 锁面方案，随施工批先落地）：

① 字节帧金样：固定 inventory（多 server × 多 port × 多 http_endpoint × 多
   database，含故意失败面）＋全 stub 面（``_tcp_connect_ok`` / ``_run_ssh`` /
   ``subprocess.run``），``check_infrastructure`` 全输出树经 ``json.dumps``
   序列化后与金样 ``tests/_fixtures/infra_golden_frame.json`` 逐字节比对——
   violations 数组序是第一敏感面。金样在基线（重构前）生成后随本测试件
   提交，测试只读不写（缺失即失败，禁止事后重铸漂移金样）。
② 受控随机 stub 延迟零漂移压测：同一 fixture 注入 N=20 轮受控延迟抖动
   （stub 内自序数打点，不 sleep 压测试墙钟），每轮输出树与金样逐字节
   相等——锁「按 inventory 原序重组」的真确定性，而非串行 call 序的偶然
   稳定性（串行实现天然过；并发实现重组序错即红）。
③ 新签名旧形态契约：``check_server`` / ``check_database`` 新签名（省略
   ``global_violations`` 即本地收集、显式传 list 则就地双写）下，旧调用
   形态（位置参数两枚 / keyword 形态）行为不变——防半迁移树态；门面
   ``daily_audit`` re-export 的旧形态同样成立（消费面 import 路径冻结）。
④ 组装独立性：新默认路径下各 worker 违规 list 互不别名、全局 violations
   是重组产物（与各 record 同序拼接等价）——共享 list 双写语义只在显式
   传入 list 的旧路径保留。

本文件禁 skip/xfail。全部 stub 面，零真网络/SSH/curl。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = pytest.mark.schema

from infra_core.packs.memory import _daily_infra
from infra_core.packs.memory._daily_infra import (
    check_database,
    check_infrastructure,
    check_server,
)
from infra_core.packs.memory.daily_audit import check_database as facade_check_database
from infra_core.packs.memory.daily_audit import check_server as facade_check_server

N_STRESS_ROUNDS = 20

FIXTURES_DIR = Path(__file__).parent / "_fixtures"
GOLDEN_FRAME_PATH = FIXTURES_DIR / "infra_golden_frame.json"

# 期望 violations 类型序（inventory 原序串行 call 序的固定段序——第一敏感面
# 的可读投影；逐字节真源是金样文件本体）：
# srv-a: docker(postgres DOWN→critical, redis restarting→warning) →
#        systemd(mysql not-found→warning) → disk(/ 95%→critical) →
#        ports(443→critical) → http(es 500→warning)；
# srv-b: http(redis 000→critical)；srv-c: server_unreachable→critical +
#        ports(8080→critical)；db-replica→critical。
EXPECTED_VIOLATION_TYPES = [
    "container_down",
    "container_down",
    "service_down",
    "disk_full",
    "port_closed",
    "http_error",
    "http_error",
    "server_unreachable",
    "port_closed",
    "db_unreachable",
]

# 固定 inventory：3 servers（SSH 面×2＋声明 ssh 缺 alias 面×1）× 端口/HTTP
# 端点/容器/systemd/disk 混合面（含故意失败）＋ 2 databases（一通一断）。
FIXTURE_INVENTORY: dict[str, Any] = {
    "servers": [
        {
            "name": "srv-a",
            "host": "[REDACTED-IP]",
            "ssh_alias": "srv-a",
            "checks": {
                "ssh": True,
                "docker_containers": ["nginx", "redis", "postgres"],
                "systemd_services": ["nginx", "mysql"],
                "disk_space": [{"mount": "/", "warn_pct": 80, "crit_pct": 90}],
                "ports": [22, 80, 443, 9100],
                "http_endpoints": [
                    {
                        "url": "http://[REDACTED-IP]:80/health",
                        "name": "web",
                        "expected_status": 200,
                    },
                    {"url": "http://[REDACTED-IP]:9200", "name": "es", "expected_status": 200},
                    {
                        "url": "http://[REDACTED-IP]:5601/app",
                        "name": "kibana",
                        "expected_status": 302,
                    },
                ],
            },
        },
        {
            "name": "srv-b",
            "host": "[REDACTED-IP]",
            "ssh_alias": "srv-b",
            "checks": {
                "ssh": True,
                "ports": [22, 6379],
                "http_endpoints": [
                    {"url": "http://[REDACTED-IP]:6379", "name": "redis"},
                ],
            },
        },
        {
            "name": "srv-c",
            "host": "[REDACTED-IP]",
            "checks": {
                "ssh": True,  # 声明 ssh 但缺 ssh_alias → server_unreachable 分支
                "ports": [8080],
            },
        },
    ],
    "databases": [
        {"name": "db-main", "host": "[REDACTED-IP]", "port": 3306},
        {"name": "db-replica", "host": "[REDACTED-IP]", "port": 5432},
    ],
}

# --- 确定性 stub 返回表 ------------------------------------------------------

_TCP_OK: dict[tuple[str, int], bool] = {
    ("[REDACTED-IP]", 22): True,
    ("[REDACTED-IP]", 80): True,
    ("[REDACTED-IP]", 443): False,  # closed → port_closed
    ("[REDACTED-IP]", 9100): True,
    ("[REDACTED-IP]", 22): True,
    ("[REDACTED-IP]", 6379): True,
    ("[REDACTED-IP]", 8080): False,
    ("[REDACTED-IP]", 3306): True,
    ("[REDACTED-IP]", 5432): False,  # db_unreachable
}

_HTTP_CODE: dict[str, str] = {
    "http://[REDACTED-IP]:80/health": "200",
    "http://[REDACTED-IP]:9200": "500",  # != 200 → warning
    "http://[REDACTED-IP]:5601/app": "302",  # == 302 → ok（无违规）
    "http://[REDACTED-IP]:6379": "000",  # 连接失败 → critical
}

_DOCKER_PS = (
    0,
    "nginx: Up 2 days\nredis: Restarting (1) 40s ago\n",  # postgres 缺失 → DOWN
    "",
)

_SYSTEMCTL_SHOW = (
    0,
    "=== nginx ===\n"
    "LoadState=loaded\nActiveState=active\nSubState=running\n"
    "=== mysql ===\n"
    "LoadState=not-found\n",  # 未安装 → warning
    "",
)

_DF_OUTPUT = (
    0,
    "Filesystem      Size  Used Avail Use% Mounted on\n"
    "/dev/sda1        50G   47G    3G  95% /\n",  # 95% ≥ crit 90 → critical
    "",
)

# 压测延迟表：第 r 轮对第 idx 个 (host, port) 探测注入 (r*7+port*3+idx)%5 拍
# 的 stub 内打点（模拟该探测晚于他人完成），轮间表不同、轮内探测间不同；
# 不 sleep 墙钟，零测试墙钟成本。
_DELAY_TABLE: list[dict[tuple[str, int], int]] = [
    {(host, port): (r * 7 + port * 3 + idx) % 5 for idx, (host, port) in enumerate(_TCP_OK)}
    for r in range(N_STRESS_ROUNDS)
]


class _Stubbed:
    """确定性 stub 安装器：按返回表路由 tcp/ssh/curl 三探测面。

    delay_table 提供每 (host, port) 的延迟拍数；打点序写入 ``call_order``
    供压测有效性自检（证明轮间调度序真实抖动，防恒过桩）。
    """

    def __init__(
        self,
        monkeypatch: pytest.MonkeyPatch,
        delay_table: dict[tuple[str, int], int] | None = None,
    ) -> None:
        self.delay_table = delay_table or {}
        self.call_order: list[str] = []

        monkeypatch.setattr(_daily_infra, "_tcp_connect_ok", self._tcp)
        monkeypatch.setattr(_daily_infra, "_run_ssh", self._ssh)
        monkeypatch.setattr(_daily_infra.subprocess, "run", self._subprocess_run)

    def _busy(self, key: str, ticks: int) -> None:
        for i in range(max(ticks, 0)):
            self.call_order.append(f"{key}:{i}")

    def _tcp(self, host: str, port: int, timeout: int = 3) -> bool:
        self._busy(f"tcp({host}:{port})", self.delay_table.get((host, int(port)), 0))
        return _TCP_OK[(host, int(port))]

    def _ssh(
        self, ssh_alias: str, remote_cmd: list[str], timeout: int = 10
    ) -> tuple[int, str, str]:
        argv = " ".join(remote_cmd)
        if argv.startswith("echo ok"):
            return 0, "ok\n", ""
        if "docker ps" in argv:
            return _DOCKER_PS
        if "systemctl show" in argv:
            return _SYSTEMCTL_SHOW
        if argv.startswith("df -h -P"):
            return _DF_OUTPUT
        raise AssertionError(f"stub 未覆盖的 SSH 命令：{argv!r}")

    def _subprocess_run(self, cmd: list[str], **kwargs: Any) -> Any:  # noqa: ANN401
        assert cmd[0] == "curl", f"stub 未覆盖的 subprocess 命令：{cmd[0]}"
        url = cmd[-1]
        code = _HTTP_CODE.get(url)
        if code is None:
            raise AssertionError(f"stub 未覆盖的 curl URL：{url}")

        class _Result:
            returncode = 0
            stdout = code
            stderr = ""

        return _Result()


def _write_inventory(base: Path) -> Path:
    base.mkdir(parents=True, exist_ok=True)
    inv = base / "inventory.yaml"
    inv.write_text(yaml.safe_dump(FIXTURE_INVENTORY, allow_unicode=True), encoding="utf-8")
    return inv


def _run_check(tmp_path: Path) -> dict[str, Any]:
    return check_infrastructure(_write_inventory(tmp_path))


def _serialize(result: dict[str, Any]) -> bytes:
    return json.dumps(result, ensure_ascii=False, sort_keys=False, indent=2).encode("utf-8")


# ---------------------------------------------------------------------------
# ① 字节帧金样（基线确定性序：无延迟 stub）
# ---------------------------------------------------------------------------


class TestGoldenByteFrame:
    def test_check_infrastructure_golden_frame(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _Stubbed(monkeypatch)
        result = _run_check(tmp_path)

        assert GOLDEN_FRAME_PATH.exists(), "金样缺失：金样在基线生成后随测试件提交，禁止运行时重铸"
        frame = _serialize(result)
        assert frame == GOLDEN_FRAME_PATH.read_bytes(), (
            "输出树字节漂移（violations 数组序为第一敏感面）"
        )

        globals_: list[dict[str, Any]] = result["violations"]
        assert [v["type"] for v in globals_] == EXPECTED_VIOLATION_TYPES
        assert len(globals_) == 10

    def test_record_violations_are_global_subset_same_order(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """record 子树 violations 与全局 list 的同序子集关系（共享双写语义）。"""
        _Stubbed(monkeypatch)
        result = _run_check(tmp_path)
        globals_: list[dict[str, Any]] = result["violations"]

        stitched: list[dict[str, Any]] = []
        for entry in result["servers"].values():
            stitched.extend(entry["violations"])
        for entry in result["databases"].values():
            stitched.extend(entry["violations"])
        assert stitched == globals_

    def test_golden_frame_top_level_shape(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _Stubbed(monkeypatch)
        result = _run_check(tmp_path)
        assert set(result.keys()) == {"servers", "databases", "violations"}
        assert set(result["servers"].keys()) == {"srv-a", "srv-b", "srv-c"}
        assert set(result["databases"].keys()) == {"db-main", "db-replica"}


# ---------------------------------------------------------------------------
# ② 受控随机 stub 延迟 N=20 轮零漂移压测
# ---------------------------------------------------------------------------


class TestControlledDelayStress:
    def test_zero_drift_over_20_delay_rounds(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        assert GOLDEN_FRAME_PATH.exists(), "金样缺失：压测以提交金样为基准"
        golden = GOLDEN_FRAME_PATH.read_bytes()

        drift_rounds: list[int] = []
        for r in range(N_STRESS_ROUNDS):
            _Stubbed(monkeypatch, _DELAY_TABLE[r])
            frame = _serialize(check_infrastructure(_write_inventory(tmp_path / f"r{r}")))
            if frame != golden:
                drift_rounds.append(r)
        assert drift_rounds == [], f"延迟抖动轮字节漂移：{drift_rounds}"

    def test_delay_table_actually_jitters(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """压测有效性自检：不同延迟表的 stub 打点序确实不同（防恒过桩）。"""
        orders: list[list[str]] = []
        for r in (0, 1, 2):
            stub = _Stubbed(monkeypatch, _DELAY_TABLE[r])
            check_infrastructure(_write_inventory(tmp_path / f"j{r}"))
            orders.append(stub.call_order)
        assert orders[0] != orders[1]
        assert orders[1] != orders[2]


# ---------------------------------------------------------------------------
# ③ 新签名旧形态契约
# ---------------------------------------------------------------------------


class TestSignatureContract:
    SERVER = FIXTURE_INVENTORY["servers"][1]
    DATABASE = FIXTURE_INVENTORY["databases"][0]

    def test_check_server_new_signature_local_collection(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """新签名：省略 global_violations → 违规只落 record 子树。"""
        _Stubbed(monkeypatch)
        record = check_server(self.SERVER)
        assert record["violations"], "fixture srv-b 应含 redis http 失败违规"
        assert record["violations"][0]["type"] == "http_error"

    def test_check_database_new_signature_local_collection(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _Stubbed(monkeypatch)
        record = check_database(self.DATABASE)
        assert record["connect_ok"] is True
        assert record["violations"] == []

    def test_check_server_old_shape_unchanged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """旧形态（位置两参）仍就地双写 global list——防半迁移树态。"""
        _Stubbed(monkeypatch)
        global_v: list[dict[str, Any]] = []
        record = check_server(self.SERVER, global_v)
        assert global_v == record["violations"]
        assert len(global_v) >= 1

    def test_check_database_old_shape_unchanged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        _Stubbed(monkeypatch)
        unreachable = FIXTURE_INVENTORY["databases"][1]
        global_v: list[dict[str, Any]] = []
        record = check_database(unreachable, global_v)
        assert record["connect_ok"] is False
        assert len(global_v) == 1 and global_v[0]["type"] == "db_unreachable"

    def test_facade_reexports_accept_old_shape(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """门面 daily_audit re-export 的旧形态契约（消费面 import 路径冻结）。"""
        _Stubbed(monkeypatch)
        global_v: list[dict[str, Any]] = []
        record = facade_check_server(self.SERVER, global_v)
        assert global_v == record["violations"]
        global_v2: list[dict[str, Any]] = []
        record_db = facade_check_database(self.DATABASE, global_v2)
        assert record_db["connect_ok"] is True
        assert global_v2 == []

    def test_keyword_call_still_accepted(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """keyword 形态（global_violations=...）在新签名下保持旧语义。"""
        _Stubbed(monkeypatch)
        global_v: list[dict[str, Any]] = []
        check_server(self.SERVER, global_violations=global_v)
        assert global_v, "keyword 旧形态也须双写"
        check_database(self.DATABASE, global_violations=[])  # 纯合法性：不炸即过


# ---------------------------------------------------------------------------
# ④ 组装独立性（新默认路径的重组语义载体）
# ---------------------------------------------------------------------------


class TestAssemblyIndependence:
    SERVER = FIXTURE_INVENTORY["servers"][0]

    def test_new_default_path_no_list_aliased_to_global(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """新默认路径：各 record violations 互不别名，也非调用方传入对象。"""
        _Stubbed(monkeypatch)
        caller_list: list[dict[str, Any]] = []
        record_a = check_server(dict(self.SERVER, name="x-a"), caller_list)
        record_b = check_server(dict(self.SERVER, name="x-b"))
        assert record_a["violations"] is not record_b["violations"]
        assert caller_list == record_a["violations"]  # 显式传入 → 双写语义保留

    def test_explicit_global_list_aliasing_preserved(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """显式传入的 list 与 record 双写同一对象（旧路径别名语义冻结）。"""
        _Stubbed(monkeypatch)
        global_v: list[dict[str, Any]] = []
        record = check_server(self.SERVER, global_v)
        assert all(v is record["violations"][i] for i, v in enumerate(global_v))
