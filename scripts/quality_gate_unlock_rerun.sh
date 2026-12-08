#!/usr/bin/env bash
# Quality Gate unlock-rerun — S10 自动解锁（选靶判别与护栏单源）
#
# 触发语境：quality-gate.yml 的 unlock-rerun job（仅 workflow_run：上游 QG
# wr 腿 completed success 且 upstream event=pull_request，同仓 head）。
#
# 选靶判别（冻结）：
#   候选 = 同 PR tip SHA 上 event=pull_request、status=completed、
#          conclusion=failure 或 cancelled 的原生 QG run（Actions suite 实例；
#          F3 起 PR 腿 NOT_READY 承载面为 cancelled——判别器守门）。
#   判别器 = 该 run 的 attempt job log 中 QG_RESULT= 结构化标记行，
#   只认 outcome=NOT_READY（PENDING_TIMEOUT 同族；真 FAILURE 与 cancelled
#   非 NOT_READY 残局均不 rerun）。
#
#   通道实证（run 40617312911，PR #487 head 43d1a74d）：pull_request 腿
#   不写 Checks API，原生 check-run 的 output.title 为空、annotations 只有
#   通用 "Process completed with exit code 1"；TITLE="quality-gate NOT_READY"
#   只出现在 wr 腿的 API 贴写与 job log。唯一稳定可读通道 = attempt log 标记。
#
#   标记不可读（log 拉取失败/缺失/损坏/outcome 不可解析）→ 不 rerun，
#   emit notice 后以 0 退出（fail-closed 且不翻红 wr-QG——job 红会以
#   conclusion=failure 压制 droid-review.yml 的 kick-after-qg 链）；
#   outcome=FAILURE（peer 齐后 judge 判红）→ 永不自动 rerun，那是真问题。
#   唯一例外：PR 解析失败（信封缺号且反查无果）按结构性错误 exit 1 —— 有意
#   选择可见红：这是运行环境异常而非不确定的选靶态，静默绿退会掩盖断链。
#
# attempt 键 = Actions 原生 run_attempt（对 label/信封漂移免疫）：
#   仅 run_attempt < MAX_QG_RERUN_ATTEMPTS（repo var，默认 3）才 rerun。
#
# 护栏：只 rerun status=completed（gh run rerun 亦拒 in-progress，双保险，
# 与 QG concurrency cancel-in-progress 互斥安全）；rerun 前复查同 SHA 无
# 未完成 QG run；失败 run head_sha == PR 当前 head（tip 漂移不踢旧 run）；
# 同 SHA 已有更高 attempt 的 success → 幂等 skip。
#
# gh api 一律落盘 + 本地 jq --arg/--argjson（禁内联 --jq/--argjson，S2 政策）；
# 禁 --paginate --jq 组合（多页预处理坑）；PR 解析禁回落 head_branch。
#
# gh 调用失败三态分类（T-QG6，死因码⑤ gh_unhandled_rc_kills_wr_red）：
#   结构性（gh rc=4 / HTTP 401·403 认证权限）→ ::error:: + exit 1，
#     不静默绿退（静默绿退会掩盖断链）；
#   瞬时（HTTP 5xx / 网络超时 / 其余 rc）→ ::notice:: log + 绿退 exit 0
#     （等下次上游 completed 事件自驱重试，设计内自愈）；
#   rerun 派发失败维持显式 ::error:: + exit 1（:180 既有语义）。
# log 拉取段为既有显式 rc 捕获先例（拉取失败 = 标记不可读子情形，notice 绿退），
# 本分类不改变该段冻结语义。

# ── gh 调用失败分类器（T-QG6）──────────────────────────────────────────
# 用法：classify_gh_failure <call-label> <rc> <stderr-text>
# 结构性 → ::error:: + exit 1；瞬时 → ::notice:: + exit 0（绿退）。
classify_gh_failure() {
  local label="$1" rc="$2" errtext="$3"
  if [ "$rc" -eq 4 ] || printf '%s' "$errtext" | grep -Eq 'HTTP (401|403)\b'; then
    echo "::error::unlock-rerun: ${label} failed structurally (rc=${rc})" \
      "${errtext:+: ${errtext}}" \
      "— auth/permission class, not silently green (T-QG6)"
    exit 1
  fi
  echo "::notice::unlock-rerun: ${label} failed transiently (rc=${rc})" \
    "${errtext:+: ${errtext}}" \
    "— next upstream completed event will retry (T-QG6)"
  exit 0
}

set -euo pipefail

REPOSITORY="${GITHUB_REPOSITORY:?GITHUB_REPOSITORY required}"
HEAD_SHA="${UNLOCK_HEAD_SHA:?UNLOCK_HEAD_SHA required}"
PR_HINT="${UNLOCK_PR_NUMBER:-}"
# 信封漂移防御：只留纯数字（"null"/空串/带尾巴一律回落反查）
PR_HINT="${PR_HINT%%*[!0-9]*}"
MAX_ATTEMPTS="${MAX_QG_RERUN_ATTEMPTS:-3}"
case "$MAX_ATTEMPTS" in '' | *[!0-9]*) MAX_ATTEMPTS=3 ;; esac

WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT

# ── PR 解析：wr 信封优先，缺失按 head_sha 反查（kick-after-qg 同款）──
if [ -z "$PR_HINT" ]; then
  set +e
  gh api "repos/${REPOSITORY}/commits/${HEAD_SHA}/pulls" > "$WORKDIR/prs.json" 2> "$WORKDIR/prs.err"
  PRS_RC=$?
  set -e
  if [ "$PRS_RC" -ne 0 ]; then
    classify_gh_failure "PR 反查 (commits/pulls)" "$PRS_RC" "$(cat "$WORKDIR/prs.err")"
  fi
  PR_HINT="$(jq -r '.[0].number // empty' "$WORKDIR/prs.json")"
fi
if [ -z "$PR_HINT" ]; then
  echo "::error::unlock-rerun: cannot resolve PR for head ${HEAD_SHA} (no head_branch fallback)"
  exit 1
fi
echo "unlock-rerun: PR #${PR_HINT} @ ${HEAD_SHA}"

# ── 护栏 1：失败 run head_sha 必须 == PR 当前 head（tip 漂移不踢旧 run）──
set +e
gh api "repos/${REPOSITORY}/pulls/${PR_HINT}" > "$WORKDIR/pr.json" 2> "$WORKDIR/pr.err"
PR_RC=$?
set -e
if [ "$PR_RC" -ne 0 ]; then
  classify_gh_failure "PR head 复查 (pulls/${PR_HINT})" "$PR_RC" "$(cat "$WORKDIR/pr.err")"
fi
PR_HEAD="$(jq -r '.head.sha // empty' "$WORKDIR/pr.json")"
if [ -z "$PR_HEAD" ] || [ "$PR_HEAD" != "$HEAD_SHA" ]; then
  echo "unlock-rerun: PR #${PR_HINT} head ${PR_HEAD:-<empty>} != wr head ${HEAD_SHA} — tip drifted, skip"
  exit 0
fi

# ── 全量 run 面：候选 / 在飞 / 幂等 / attempt 键共用同一快照 ──
# 取舍备注：per_page=30 单快照沿用 kick-after-qg 先例（droid-review.yml 同窗）。
# 极端下 >30 条更新的 PR push 会把候选挤出窗口 → 安静 skip（fail-closed，
# 无风暴），该 PR 下次 wr 事件自愈；不为此加 head_sha 重查，保持单源快照
# 与 kick 腿同构。
#
# F3（doc-lane 2026-11-20）：PR 腿 NOT_READY 承载面从 failure 改为 neutral
# 落地（PR 腿=cancel 本 run 落 cancelled 原生 check；wr 腿=Checks API 真值
# neutral）——时序型假红病根（#784/#490）移除。候选面同步扩为
# failure ∪ cancelled：cancelled 候选必须过 attempt log 判别器
# （outcome=NOT_READY，PENDING_TIMEOUT 同族）才 rerun——真 FAILURE 永不
# rerun 的冻结语义不变（真红从不在 cancelled/failure 之外的面），标记不可
# 读 → fail-closed 不 rerun（下方判别器既有语义零改）。
set +e
gh api "repos/${REPOSITORY}/actions/workflows/quality-gate.yml/runs?event=pull_request&per_page=30" \
  > "$WORKDIR/runs.json" 2> "$WORKDIR/runs.err"
RUNS_RC=$?
set -e
if [ "$RUNS_RC" -ne 0 ]; then
  classify_gh_failure "runs 快照 (quality-gate.yml runs)" "$RUNS_RC" "$(cat "$WORKDIR/runs.err")"
fi

# Q06: 单解析双投影（CANDIDATE / INFLIGHT 互不依赖），jq 调用 4→2。
# 后两个投影依赖 CANDIDATE，留在第二趟；早退分支判词/退出码逐字不动。
SNAP1="$(jq -r --arg sha "$HEAD_SHA" --argjson pr "$PR_HINT" '
  [.workflow_runs[] | select(.name == "Quality Gate") | select(.head_sha == $sha)] as $qg
  | [
      ([$qg[]
        | select(.status == "completed")
        | select(.conclusion == "failure" or .conclusion == "cancelled")
        | select((.pull_requests | map(.number) | index($pr)) != null)]
       | sort_by(.id) | reverse | .[0].id // "none"),
      ([$qg[] | select(.status != "completed")] | length)
    ] | @tsv
' "$WORKDIR/runs.json")"
IFS=$'\t' read -r CANDIDATE INFLIGHT <<< "$SNAP1"
# bash read 吞行首 tab——空候选须走非空哨兵，读回后归一。
if [ "$CANDIDATE" = "none" ]; then
  CANDIDATE=""
fi
if [ -z "$CANDIDATE" ]; then
  echo "unlock-rerun: no rerunnable failure run for PR #${PR_HINT} @ ${HEAD_SHA} — nothing to do"
  exit 0
fi

# ── 护栏 2：同 SHA 无未完成 QG run（在飞永不碰，与 cancel-in-progress 互斥）──
if [ "${INFLIGHT:-0}" -gt 0 ]; then
  echo "unlock-rerun: ${INFLIGHT} in-flight QG run(s) on ${HEAD_SHA} — leave them; skip"
  exit 0
fi

# Q06: 第二趟单解析双投影（CAND_ATTEMPT / NEWER_SUCCESS）。
SNAP2="$(jq -r --arg sha "$HEAD_SHA" --argjson id "$CANDIDATE" '
  ([.workflow_runs[] | select(.id == $id) | (.run_attempt // 0)][0] // 0) as $attempt
  | [$attempt,
     ([.workflow_runs[]
        | select(.name == "Quality Gate")
        | select(.head_sha == $sha)
        | select(.conclusion == "success")
        | select((.run_attempt // 0) > $attempt)] | length)]
    | @tsv
' "$WORKDIR/runs.json")"
IFS=$'\t' read -r CAND_ATTEMPT NEWER_SUCCESS <<< "$SNAP2"

# ── 护栏 3：幂等——同 SHA 已有更高 attempt 的 success → skip ──
if [ "${NEWER_SUCCESS:-0}" -gt 0 ]; then
  echo "unlock-rerun: newer success attempt already exists for ${HEAD_SHA} — idempotent skip"
  exit 0
fi

# ── attempt 上限（原生 run_attempt 键，防风暴）──
if [ "${CAND_ATTEMPT:-0}" -ge "$MAX_ATTEMPTS" ]; then
  echo "unlock-rerun: candidate run ${CANDIDATE} at attempt ${CAND_ATTEMPT} >= cap ${MAX_ATTEMPTS} — no rerun"
  exit 0
fi

# ── 判别器：attempt job log 的 QG_RESULT 结构化标记（fail-closed）──
# log 拉取 rc 显式捕获（与下方 zip 解析同款）：set -e 下瞬时 gh 故障若裸奔
# 会以 gh 码杀红本 job → wr-QG conclusion 翻红 → 压制 kick-after-qg 链。
# 冻结语义：拉取失败 = 标记不可读子情形 → notice 后绿退（fail-closed 不 rerun）。
set +e
gh api "repos/${REPOSITORY}/actions/runs/${CANDIDATE}/attempts/${CAND_ATTEMPT}/logs" \
  > "$WORKDIR/logs.zip"
FETCH_RC=$?
set -e
if [ "$FETCH_RC" -ne 0 ]; then
  echo "::notice::unlock-rerun: attempt log fetch failed for run ${CANDIDATE} (rc=${FETCH_RC}) — fail-closed, no rerun"
  exit 0
fi
set +e
MARKER="$(python3 - "$WORKDIR/logs.zip" <<'PY'
import json
import sys
import zipfile

path = sys.argv[1]
# 死锁活体修正（#826 run 45030323652 复现，2026-11-22 诊断）：bash -x 对
# yml 脚本文本的回显行含 QG_RESULT= 字样（带 ANSI 色码、RESULT_ 变量名等
# 噪声前缀），其中一行「值」恰是合法 JSON 假帧——旧「最后一条候选行」取法
# 命中回显假帧 → jq 解析爆错/误读 outcome → 自愈链拒绝 rerun（死锁固化）。
# 修正语义（判词不变，只改标记提取）：逐候选行 json.loads＋outcome 键校验，
# 取最后一条可解析行——纯噪声行天然解析失败被跳过，真值标记不再被遮蔽。
line = ""
with zipfile.ZipFile(path) as zf:
    for name in zf.namelist():
        if name.endswith(".txt"):
            data = zf.read(name).decode("utf-8", "replace")
            for row in data.splitlines():
                idx = row.find("QG_RESULT=")
                if idx == -1:
                    continue
                candidate = row[idx + len("QG_RESULT="):].strip()
                try:
                    parsed = json.loads(candidate)
                except ValueError:
                    continue
                if isinstance(parsed, dict) and isinstance(parsed.get("outcome"), str):
                    line = candidate
if not line:
    sys.exit(3)
sys.stdout.write(line)
PY
)"
MARK_RC=$?
set -e
if [ "$MARK_RC" -ne 0 ] || [ -z "$MARKER" ]; then
  echo "::notice::unlock-rerun: NOT_READY marker unreadable for run ${CANDIDATE} attempt ${CAND_ATTEMPT} (rc=${MARK_RC}) — fail-closed, no rerun"
  exit 0
fi
OUTCOME="$(printf '%s' "$MARKER" | jq -r '.outcome // empty' 2>/dev/null || true)"
if [ "$OUTCOME" != "NOT_READY" ]; then
  if [ -z "$OUTCOME" ]; then
    echo "::notice::unlock-rerun: marker present but outcome unreadable for run ${CANDIDATE} — fail-closed, no rerun"
  else
    echo "::notice::unlock-rerun: run ${CANDIDATE} outcome=${OUTCOME} (real FAILURE) — never auto-rerun"
  fi
  exit 0
fi

# ── rerun（actions:write；只 rerun completed，gh run rerun 拒 in-progress 双保险）──
echo "unlock-rerun: rerunning QG run ${CANDIDATE} (attempt ${CAND_ATTEMPT} -> $((CAND_ATTEMPT + 1))) for PR #${PR_HINT} NOT_READY unlock"
set +e
RERUN_ERR="$(gh run rerun "$CANDIDATE" --repo "$REPOSITORY" 2>&1)"
RERUN_RC=$?
set -e
if [ "$RERUN_RC" -ne 0 ]; then
  echo "::error::unlock-rerun: gh run rerun ${CANDIDATE} failed (rc=${RERUN_RC})${RERUN_ERR:+: ${RERUN_ERR}}"
  exit 1
fi
echo "unlock-rerun: rerun dispatched"
