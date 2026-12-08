#!/bin/bash
# gateway-patrol-probe.sh — node1 Kong 网关只读健康探测
# 输出：单行 JSON（stdout）；SSH 失败 → {"probe_error":"ssh_failed"}，退出码 2
# 由 gateway-patrol.sh（launchd 每 30 分钟）调用；可手动执行
set -uo pipefail

NODE="${GATEWAY_PATROL_NODE:-node1}"

OUT=$(ssh -o BatchMode=yes -o ConnectTimeout=8 "$NODE" "python3 -" <<'REMOTE_PY'
import json, subprocess, time, re, datetime, email.utils, urllib.request

def sh(cmd, t=40):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "").strip()
    except Exception:
        return ""

out = {}

ps = sh("docker ps --format '{{.Names}}|{{.Status}}'")
containers = {}
for line in ps.splitlines():
    if "|" in line:
        n, s = line.split("|", 1)
        containers[n] = s
out["containers"] = containers

out["http_5xx_30m"] = int(sh("docker logs kong --since 30m 2>&1 | grep -acE '\" 5[0-9][0-9] '", 90) or 0)
out["http_429_30m"] = int(sh("docker logs kong --since 30m 2>&1 | grep -acE '\" 429 '", 90) or 0)
errs = sh("docker logs kong --since 30m 2>&1 | grep -aE '\\[(error|crit|alert|emerg)\\]' | grep -av healthcheck | tail -5", 90)
out["error_lines_30m"] = len([l for l in errs.splitlines() if l.strip()])
out["error_sample"] = [l[:220] for l in errs.splitlines()[-3:]]

out["disk_root_pct"] = int(re.sub(r"\D", "", sh("df -P / | tail -1 | awk '{print $5}'") or "0") or 0)
out["handler_backups"] = int(sh("ls /opt/kong/plugins/ai-router/handler.lua.bak* 2>/dev/null | wc -l") or 0)

cert = sh("for f in /root/.acme.sh/*/fullchain.cer; do [ -f \"$f\" ] && openssl x509 -enddate -noout -in \"$f\"; done 2>/dev/null | head -3")
days = None
m = re.search(r"notAfter=(.+)", cert)
if m:
    try:
        dt = email.utils.parsedate_to_datetime(m.group(1).strip())
        days = (dt - datetime.datetime.now(datetime.timezone.utc)).days
    except Exception:
        pass
out["cert_days_left"] = days

admin_ip = (sh("docker port kong 8001 | head -1 | cut -d: -f1") or "127.0.0.1").strip()
admin = "http://%s:8001" % admin_ip

try:
    with urllib.request.urlopen(admin + "/upstreams", timeout=8) as r:
        ups = json.load(r)["data"]
    health = {}
    for u in ups:
        try:
            with urllib.request.urlopen(admin + "/upstreams/" + u["id"] + "/health", timeout=8) as r2:
                h = json.load(r2)
            health[u["name"]] = {"healthy": len(h.get("healthy") or []), "unhealthy": len(h.get("unhealthy") or [])}
        except Exception as e:
            health[u["name"]] = {"error": str(e)[:60]}
    out["upstreams"] = health
except Exception as e:
    out["upstreams"] = {"error": str(e)[:100]}

try:
    with urllib.request.urlopen(admin + "/key-auths", timeout=8) as r:
        ka = json.load(r)["data"][0]["key"]
    body = json.dumps({"model": "hy3", "max_tokens": 8,
                       "messages": [{"role": "user", "content": "ping"}]}).encode()
    req = urllib.request.Request("http://127.0.0.1:8000/v1/chat/completions", data=body,
                                 headers={"apikey": ka, "Authorization": "Bearer " + ka,
                                          "Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=75) as r:
        d = json.load(r)
    out["smoke"] = {"ok": True, "s": round(time.time() - t0, 2), "model": d.get("model")}
except Exception as e:
    out["smoke"] = {"ok": False, "error": str(e)[:160]}

out["ts"] = int(time.time())
print(json.dumps(out, ensure_ascii=False))
REMOTE_PY
)
rc=$?

if [ $rc -ne 0 ] || [ -z "$OUT" ]; then
  echo '{"probe_error":"ssh_failed"}'
  exit 2
fi
echo "$OUT"
