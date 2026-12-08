"""16 模块指纹基线工具（第一阶段硬化 · M1 封印底本）。

对 16 个模块逐个产出「管辖文件清单＋每文件 sha256＋测试资产清点」，硬化前快照落
``evidence/hardening-phase1-2026-11-20/baseline-fingerprints/``（16 份模块文档＋1 份汇总）；
终态对平（``--verify``）用同一套规则重算并逐项比对落盘快照，模块管辖面未变即退出码 0。

* 归属解析口径与 modules.toml 头注一致：paths 条目以 ``/`` 结尾为目录前缀，否则精确文件；
  多条命中取最长前缀；同长平手取 id 字典序最小者（确定性平手规则，现行映射无平手）。
  第四步 B3 单源化：解析实现委托共享解析器 scripts/module_resolution.py（本模块的
  load_module_paths/resolve_owner 成为共享实现的瘦包装——语义零变更：结构校验 SystemExit
  面与「同长平手取字典序」结果在本仓无平手碰撞的前提下与共享口径全量等价，对平测试
  test_full_tree_matches_mpub_resolver 与 test_shared_resolver_parity_full_tree 双锁）。
* 与 M-PUB 的 finding 归属（publish_findings.resolve_owning_module）同源同语义，
  契约测试对真树全量文件对账。
* 确定性：输出内容只依赖（解析规则，目标 tree 内容）——无时戳、无绝对路径、排序固定，
  同 tree 重跑逐字节相同（VAL-SEAL-002 幂等证据）。
* ``--verify`` 只约束 16 模块管辖面（VAL-SEAL-003 口径）；mission 期在未归属区新增文件
  属预期，不在对平范围（未登记文件红归面墙守卫管辖）。

用法::

    python scripts/hardening_baseline.py                    # 生成/刷新快照（工作树口径）
    python scripts/hardening_baseline.py --ref origin/main  # 对指定 ref 的已提交内容取指纹
    python scripts/hardening_baseline.py --verify           # 对平：当前工作树 vs 落盘快照
    python scripts/hardening_baseline.py --verify --ref X   # 对平：ref X 已提交内容 vs 快照
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from collections import OrderedDict
from pathlib import Path
from typing import Any

# B3 单源化：解析实现委托共享解析器（stdlib-only；本模块保留 OrderedDict 包装
# 形态与 SystemExit 结构校验语义——两消费面的接口面零变更）。
sys.path.insert(0, str(Path(__file__).resolve().parent))
from module_resolution import resolve as _shared_resolve  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULES_TOML = REPO_ROOT / "docs" / "specs" / "modules.toml"
DEFAULT_OUTPUT_DIR = (
    REPO_ROOT / "evidence" / "hardening-phase1-2026-11-20" / "baseline-fingerprints"
)

MODULE_COUNT = 16
TESTS_DIR = "tests/"
_TEST_MODULE_RE = re.compile(r"^tests/test_[^/]+\.py$")
SUMMARY_NAME = "summary.json"


def load_module_paths(
    modules_toml: Path, expected_modules: int | None = MODULE_COUNT
) -> OrderedDict[str, list[str]]:
    """modules.toml → 模块 id → paths（文件内声明顺序）。

    缺 ``[[module]]`` 表、重复 id、条目缺 id/paths 即 SystemExit；``expected_modules``
    锁 16 模块全覆盖（合成 tree 测试可显式传 None 关闭该锁）。
    """
    data = tomllib.loads(modules_toml.read_text(encoding="utf-8"))
    modules = data.get("module")
    if not isinstance(modules, list):
        raise SystemExit(f"归属映射缺 [[module]] 表: {modules_toml}")
    ordered: OrderedDict[str, list[str]] = OrderedDict()
    for entry in modules:
        module_id = entry.get("id")
        paths = entry.get("paths")
        if not module_id or not isinstance(paths, list):
            raise SystemExit(f"模块条目缺 id 或 paths: {entry!r}")
        if module_id in ordered:
            raise SystemExit(f"重复模块 id: {module_id}")
        ordered[str(module_id)] = [str(pattern) for pattern in paths]
    if expected_modules is not None and len(ordered) != expected_modules:
        raise SystemExit(f"模块数 {len(ordered)} != 预期 {expected_modules}")
    return ordered


def resolve_owner(path: str, table: OrderedDict[str, list[str]]) -> str | None:
    """文件路径 → 归属模块 id；未命中任何 paths 条目 → None（未归属）。

    目录前缀（``/`` 结尾）按 startswith、其余按精确相等；多条命中取最长 pattern。
    第四步 B3 单源化：判定委托共享解析器 scripts/module_resolution.resolve。
    历史平手规则（同长取 id 字典序最小）在真树无平手碰撞的前提下与共享口径
    （先登记者胜）全量等价——等价性由三方对平测试锁（shared/guard/hb 全树逐件）。

    平铺表进程内复用：OrderedDict→平铺 list 的变换对同一 table 对象内容恒定，
    以对象身份 memo——build_fingerprints 对全量 tracked 文件逐个调用时免逐文件
    重建 137 条平铺表。memo 值持有 table 强引用（键 id 的定音保障：对象存活
    期间其 id 不可能被新对象复用——弱键态下被回收表的 id 复用即误命中旧表）；
    容量界 8（build_fingerprints 单次构建持一个表对象；多合成表面按序逐出）。
    """
    key = id(table)
    entry = _FLAT_TABLE_MEMO.get(key)
    if entry is None:
        flat_table = [
            (pattern, module_id) for module_id, patterns in table.items() for pattern in patterns
        ]
        _FLAT_TABLE_MEMO[key] = (table, flat_table)
        while len(_FLAT_TABLE_MEMO) > _FLAT_TABLE_MEMO_MAX:
            _FLAT_TABLE_MEMO.popitem(last=False)
    else:
        flat_table = entry[1]
    return _shared_resolve(path, flat_table)


# 平铺表 memo（resolve_owner 消费面）：键＝table 对象 id、值＝(table 强引用,
# 平铺表)。强引用防 id 复用误命中（被回收对象的 id 可被新表复用）；容量界
# 防多合成表场景无界增长。
_FLAT_TABLE_MEMO: OrderedDict[int, tuple[OrderedDict[str, list[str]], list[tuple[str, str]]]] = (
    OrderedDict()
)
_FLAT_TABLE_MEMO_MAX = 8


def tracked_files(repo_root: Path, ref: str | None) -> list[str]:
    """目标 tree 的 git 已跟踪文件清单（repo 相对正斜杠路径，排序由调用方固定）。

    ref=None → 工作树口径（索引清单）；ref 给定 → 该 ref 的已提交内容。
    """
    if ref is None:
        cmd = ["git", "-C", str(repo_root), "ls-files"]
    else:
        cmd = ["git", "-C", str(repo_root), "ls-tree", "-r", "--name-only", "--full-tree", ref]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise SystemExit(f"git 文件清单失败（退出码 {proc.returncode}）: {proc.stderr.strip()}")
    return [line for line in proc.stdout.splitlines() if line]


def file_sha256(repo_root: Path, path: str) -> str:
    digest = hashlib.sha256()
    with (repo_root / path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ref_blob_sha256_batch(
    repo_root: Path, ref: str, paths: list[str]
) -> tuple[dict[str, str], list[dict[str, str]]]:
    """逐文件 blob sha256（单次 ``git cat-file --batch`` 子进程承载全清单）。

    成功路径 → {path: sha256}；失败条目（对象缺失等）→ 错误清单（path＋error），
    与逐文件形态的错误记录语义逐字一致。协议：请求行 ``{ref}:{path}\\n``；
    响应按请求序出队，头行两形态——正常 ``<oid> blob <size>``、缺席
    ``{ref}:{path} missing``；载荷后随 1 字节换行。
    头行判定守卫（SPEC-1）：缺席条目按末 token 判定（带空格路径的缺席头是
    三字段，两字段守卫会漏判坠入 int('missing')）；gitlink（``<oid>
    submodule``——尾 token 非 blob size）等非 blob 类型转错误清单记录，
    不在 ``int()`` 上炸出未捕获 ValueError。
    """
    out: dict[str, str] = {}
    errors: list[dict[str, str]] = []
    if not paths:
        return out, errors
    requests = "".join(f"{ref}:{path}\n" for path in paths)
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "cat-file", "--batch"],
        input=requests.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise OSError(proc.stderr.decode("utf-8", "replace").strip())
    # 字节偏移游标（载荷可含换行——按物理行切片会把载荷行误当响应头；头行
    # 以 ``\n`` 界定，载荷按响应头声明的 size 原样取用，后随 1 字节换行）。
    buf = proc.stdout
    pos = 0
    queue = list(paths)
    while queue:
        nl = buf.find(b"\n", pos)
        if nl < 0:
            break
        fields = buf[pos:nl].decode("utf-8", "replace").split(" ")
        pos = nl + 1
        if fields[-1] == "missing":
            request = " ".join(fields[:-1])
            path = request[len(ref) + 1 :]
            queue.remove(path)
            errors.append({"path": path, "error": f"fatal: path '{request}' does not exist"})
            continue
        if len(fields) != 3 or fields[1] != "blob":
            # 非 blob 响应（gitlink=<oid> submodule、tree 等）：逐文件形态
            # 记 file_errors 不中断整体——批量路径同语义，不在 int() 上炸出。
            path = queue.pop(0)
            errors.append(
                {
                    "path": path,
                    "error": f"fatal: unsupported cat-file response: {' '.join(fields)}",
                }
            )
            continue
        size = int(fields[2])
        out[queue.pop(0)] = hashlib.sha256(buf[pos : pos + size]).hexdigest()
        pos += size + 1  # 载荷后随 1 字节换行
    return out, errors


def resolve_ref_sha(repo_root: Path, ref: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "--verify", f"{ref}^{{commit}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(f"无法解析 ref: {ref}: {proc.stderr.strip()}")
    return proc.stdout.strip()


def ref_resolvable(repo_root: Path, ref: str | None) -> bool:
    """锚 commit 在当前 clone 中是否可解析。

    CI 的浅检出（fetch-depth=1）只含最新 commit 的对象，历史锚 commit 的 tree/blob
    对象缺席；此时引用该锚的检查对本 clone 不可判定（missing object ≠ 内容漂移），
    调用方据此显式跳过而非误报红。
    """
    if not ref:
        return False
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "cat-file", "-e", f"{ref}^{{commit}}"],
        capture_output=True,
        check=False,
    )
    return proc.returncode == 0


def fingerprint_files(
    repo_root: Path,
    ref: str | None,
    paths: list[str],
    blob_shas: dict[str, str] | None = None,
    blob_errors: list[dict[str, str]] | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """逐文件 sha256（路径排序固定）；单个文件失败记入错误列表，不中断整体。

    ref 模式走调用方预取的批量 sha 映射＋批量错误清单（build_fingerprints 以
    单次 ``git cat-file --batch`` 承载全 16 模块清单——循环内逐文件子进程收敛
    为全程一个批量进程）；错误记录（path/error 字段）与逐文件形态逐字一致。
    blob_shas 缺席时回退逐文件形态（独立调用面兼容）。
    """
    entries: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    if ref is None:
        for path in sorted(paths):
            try:
                sha = file_sha256(repo_root, path)
            except OSError as exc:
                errors.append({"path": path, "error": str(exc)})
                continue
            entries.append({"path": path, "sha256": sha})
        return entries, errors
    shas: dict[str, str]
    prefetch_errors: list[dict[str, str]]
    if blob_shas is None:
        shas, prefetch_errors = ref_blob_sha256_batch(repo_root, ref, sorted(paths))
    else:
        shas = blob_shas
        prefetch_errors = blob_errors or []
    owned = set(paths)
    errors.extend(e for e in prefetch_errors if e["path"] in owned)
    for path in sorted(paths):
        ref_sha = shas.get(path)
        if ref_sha is None:
            # 批量错误清单已载的缺席条目不产成功记录（错误已按 path 记入）。
            continue
        entries.append({"path": path, "sha256": ref_sha})
    return entries, errors


def payload_sha256(entries: list[dict[str, str]]) -> str:
    payload = json.dumps(entries, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def test_asset_inventory(paths: list[str]) -> dict[str, Any]:
    """tests/ 资产清点：test 模块 / helper、fixture 伴生件三分类。"""
    test_files = sorted(p for p in paths if p.startswith(TESTS_DIR))
    stripped = [p[len(TESTS_DIR) :] for p in test_files]
    return {
        "dir": TESTS_DIR.rstrip("/"),
        "tracked": len(test_files),
        "test_modules": [p for p in stripped if _TEST_MODULE_RE.match(p)],
        "helpers": [p for p in stripped if p.endswith(".py") and not _TEST_MODULE_RE.match(p)],
        "fixtures": [p for p in stripped if not p.endswith(".py")],
    }


def build_fingerprints(
    repo_root: Path,
    modules_toml: Path,
    ref: str | None = None,
    expected_modules: int | None = MODULE_COUNT,
) -> dict[str, Any]:
    """全量指纹：16 模块逐模块文档 payload＋汇总 payload（纯函数，无落盘）。"""
    table = load_module_paths(modules_toml, expected_modules=expected_modules)
    files = tracked_files(repo_root, ref)
    by_module: dict[str, list[str]] = {module_id: [] for module_id in table}
    unregistered = 0
    for path in files:
        owner = resolve_owner(path, table)
        if owner is None:
            unregistered += 1
        else:
            by_module[owner].append(path)
    blob_shas: dict[str, str] | None = None
    blob_errors: list[dict[str, str]] = []
    if ref is not None:
        blob_shas, blob_errors = ref_blob_sha256_batch(repo_root, ref, sorted(files))
    modules: OrderedDict[str, dict[str, Any]] = OrderedDict()
    for module_id, owned in by_module.items():
        entries, errors = fingerprint_files(
            repo_root, ref, owned, blob_shas=blob_shas, blob_errors=blob_errors
        )
        modules[module_id] = {
            "module": module_id,
            "paths": table[module_id],
            "file_count": len(entries),
            "files": entries,
            "sha256_of_files_payload": payload_sha256(entries),
            "file_errors": errors,
            "test_assets": test_asset_inventory(owned),
        }
    summary = {
        "tool": "scripts/hardening_baseline.py",
        "tree_mode": {
            "ref": ref,
            "resolved_commit": resolve_ref_sha(repo_root, ref) if ref else None,
            "note": "工作树已跟踪文件" if ref is None else f"已提交内容（git {ref}）",
        },
        "modules_covered": len(modules),
        "modules": {
            module_id: {
                "file_count": doc["file_count"],
                "sha256_of_files_payload": doc["sha256_of_files_payload"],
            }
            for module_id, doc in modules.items()
        },
        "total_files_covered": sum(doc["file_count"] for doc in modules.values()),
        "unregistered_file_count": unregistered,
        "total_tracked_files": len(files),
        "test_assets": test_asset_inventory(files),
        "integrity": {
            "algorithm": "sha256",
            "modules_with_file_errors": [
                module_id for module_id, doc in modules.items() if doc["file_errors"]
            ],
            "file_error_count": sum(len(doc["file_errors"]) for doc in modules.values()),
        },
    }
    return {"modules": modules, "summary": summary}


def module_doc_path(output_dir: Path, module_id: str) -> Path:
    return output_dir / f"{module_id}.json"


def _dump_json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def write_snapshots(result: dict[str, Any], output_dir: Path, summary_path: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for module_id, doc in result["modules"].items():
        path = module_doc_path(output_dir, module_id)
        path.write_text(_dump_json(doc), encoding="utf-8")
        written.append(path)
    summary_path.write_text(_dump_json(result["summary"]), encoding="utf-8")
    written.append(summary_path)
    return written


def _read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    """落盘 JSON 文档读取；不可解析或载荷非对象时返回 (None, 错误信息)。"""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, str(exc)
    if not isinstance(payload, dict):
        return None, "JSON 载荷非对象"
    return payload, None


def _display(path: Path, base: Path) -> str:
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def verify_snapshots(
    repo_root: Path,
    modules_toml: Path,
    output_dir: Path,
    summary_path: Path,
    ref: str | None = None,
    expected_modules: int | None = MODULE_COUNT,
) -> list[str]:
    """对平：重算目标 tree 指纹并与落盘快照逐项比对，返回不一致清单（空=通过）。

    只对平 16 模块管辖面（模块文档全字段＋汇总的 modules 指纹图）；全树计数
    （total_tracked_files/unregistered 等）随 mission 新增件增长属预期，不比对。
    """
    failures: list[str] = []
    live = build_fingerprints(repo_root, modules_toml, ref=ref, expected_modules=expected_modules)
    disk_docs: dict[str, dict[str, Any]] = {}
    for module_id in live["modules"]:
        path = module_doc_path(output_dir, module_id)
        if not path.is_file():
            failures.append(f"缺少模块指纹文档: {_display(path, repo_root)}")
            continue
        doc, error = _read_json(path)
        if doc is None:
            failures.append(
                f"模块指纹文档不可解析: {_display(path, repo_root)}: {error or '未知错误'}"
            )
            continue
        disk_docs[module_id] = doc
    disk_summary: dict[str, Any] | None = None
    if not summary_path.is_file():
        failures.append(f"缺少汇总: {_display(summary_path, repo_root)}")
    else:
        loaded_summary, error = _read_json(summary_path)
        if error is not None:
            failures.append(f"汇总不可解析: {_display(summary_path, repo_root)}: {error}")
        else:
            disk_summary = loaded_summary
    compared_keys = (
        "paths",
        "file_count",
        "files",
        "sha256_of_files_payload",
        "file_errors",
        "test_assets",
    )
    for module_id, doc in live["modules"].items():
        disk = disk_docs.get(module_id)
        if disk is None:
            continue
        label = f"模块 {module_id}"
        for key in compared_keys:
            if disk.get(key) != doc[key]:
                failures.append(f"{label} 不一致: {key}")
        if len(disk.get("files", [])) != disk.get("file_count"):
            failures.append(f"{label} file_count 与 files 数目不一致")
    if disk_summary is not None:
        if disk_summary.get("modules") != live["summary"]["modules"]:
            failures.append("汇总 modules 指纹图不一致")
        for key in ("modules_covered", "total_files_covered", "integrity"):
            if disk_summary.get(key) != live["summary"][key]:
                failures.append(f"汇总不一致: {key}")
    return failures


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="16 模块指纹基线（生成/对平）")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="对平模式：目标 tree 与落盘快照比对，模块管辖面全部一致退出码 0",
    )
    parser.add_argument(
        "--ref",
        default=None,
        help="指纹对象为该 ref 的已提交内容（默认：工作树已跟踪文件）",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--summary-path", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    summary_path = args.summary_path or (args.output_dir / SUMMARY_NAME)
    if args.verify:
        failures = verify_snapshots(
            REPO_ROOT, MODULES_TOML, args.output_dir, summary_path, ref=args.ref
        )
        if failures:
            print(f"verify: FAIL（{len(failures)} 项不一致）")
            for line in failures:
                print(f"  - {line}")
            return 1
        print("verify: OK（16 模块管辖面指纹＋汇总与落盘快照全部一致）")
        return 0
    result = build_fingerprints(REPO_ROOT, MODULES_TOML, args.ref)
    written = write_snapshots(result, args.output_dir, summary_path)
    summary = result["summary"]
    print(
        "modules={modules_covered} covered={total_files_covered} "
        "unregistered={unregistered_file_count} total={total_tracked_files}".format(**summary)
    )
    for path in written:
        try:
            label = path.relative_to(REPO_ROOT)
        except ValueError:
            label = path
        print(f"written: {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
