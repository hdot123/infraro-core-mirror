# merge-judge-2026-11-13 · 判定器修复回放素材

2026-11-13 判定器事故窗索引：#671 / #672 / #545（修复计划 v3 §4-13 回放批与 4-2 锚行 `log/bs-1266.log:443` 的素材前置）。

素材全部在施工环境经 `gh run view` / `gh api` 逐字重取，未做任何改写。基线 `main@95f2bfbcddde69747903dbb7f481accfe637968a`。

## 素材清单

| 文件 | 来源 run（databaseId） | 说明 | 来源命令 |
| --- | --- | --- | --- |
| `log/bs-1252.log` | Board Sync #1252 = run 43385743293 | wr[QG failure] R2① 判定帧 | `gh run view 43385743293 --repo hdot123/infraro-core --log > log/bs-1252.log` |
| `log/bs-1255.log` | Board Sync #1255 = run 43391377888 | PR 面重触发帧 | `gh run view 43391377888 --repo hdot123/infraro-core --log > log/bs-1255.log` |
| `log/bs-1263.log` | Board Sync #1263 = run 43397531031 | PR 面 #670 帧 | `gh run view 43397531031 --repo hdot123/infraro-core --log > log/bs-1263.log` |
| `log/bs-1266.log` | Board Sync #1266 = run 43398201852 | 崩溃帧本体（09:03:57 醒来，09:04:19 崩） | `gh run view 43398201852 --repo hdot123/infraro-core --log > log/bs-1266.log` |
| `log/bs-1267.log` | Board Sync #1267 = run 43398269591 | main-tip 帧 | `gh run view 43398269591 --repo hdot123/infraro-core --log > log/bs-1267.log` |
| `log/bs-1268.log` | Board Sync #1268 = run 43398512040 | main-tip 帧 | `gh run view 43398512040 --repo hdot123/infraro-core --log > log/bs-1268.log` |
| `log/bs-1269.log` | Board Sync #1269 = run 43401662955（skipped） | job 级 skip 无日志，空文件（0 字节）即真实形态 | `gh run view 43401662955 --repo hdot123/infraro-core --json conclusion --jq .conclusion`（输出 `skipped`）后 `: > log/bs-1269.log` |
| `log/ci-1840-failed.log` | CI #1840 = run 43385696906 | CI 红帧：guards PR reference consistency | `gh run view 43385696906 --repo hdot123/infraro-core --log-failed > log/ci-1840-failed.log` |
| `snapshot/board-sync-main.yml` | main@95f2bfb `.github/workflows/board-sync.yml` | 快照 | `gh api "repos/hdot123/infraro-core/contents/.github/workflows/board-sync.yml?ref=95f2bfbcddde69747903dbb7f481accfe637968a" --jq .content \| base64 -d > snapshot/board-sync-main.yml` |
| `snapshot/board_sync_parse_main.py` | main@95f2bfb `scripts/board_sync_parse.py` | 快照 | `gh api "repos/hdot123/infraro-core/contents/scripts/board_sync_parse.py?ref=95f2bfbcddde69747903dbb7f481accfe637968a" --jq .content \| base64 -d > snapshot/board_sync_parse_main.py` |
| `snapshot/quality-gate-main.yml` | main@95f2bfb `.github/workflows/quality-gate.yml` | 快照 | `gh api "repos/hdot123/infraro-core/contents/.github/workflows/quality-gate.yml?ref=95f2bfbcddde69747903dbb7f481accfe637968a" --jq .content \| base64 -d > snapshot/quality-gate-main.yml` |

## blob SHA 对账（`git hash-object`）

| 文件 | 期望（main@95f2bfb blob） | 实测 |
| --- | --- | --- |
| `snapshot/board-sync-main.yml` | `5ba551a54d63bdda9a81d580f84c5c820631f7ed` | `5ba551a54d63bdda9a81d580f84c5c820631f7ed` |
| `snapshot/board_sync_parse_main.py` | `b0719f3f460f6eb8aa26c9c4467122d969a43904` | `b0719f3f460f6eb8aa26c9c4467122d969a43904` |
| `snapshot/quality-gate-main.yml` | `269bcde3fec2162d9ba2163baa3265a83d1ef982` | `269bcde3fec2162d9ba2163baa3265a83d1ef982` |

## 锚行抽核

- `rg -F 'Argument list too long' log/bs-1266.log` 命中（E2BIG 崩溃帧）。
- `awk 'NR==443' log/bs-1266.log` 含 `gh: Invalid value for input 'pr_number' (HTTP 422)`（4-2 回放锚行）。
- `rg -F '43385696906' log/ci-1840-failed.log` 命中。
