#!/bin/bash
# op-mcp.sh — 1Password MCP client for webhook scripts
# Uses Streamable HTTP MCP protocol to talk to 1password-connect-mcp server
# Eliminates Touch ID dependency in launchd environment

# 默认=1Password Connect MCP 活端点（Tailscale 面，2026-10 迁移）；可注入覆盖
# （沙盒测试/端点再迁移），消费面（ci-failed.sh 等）source 后即继承。
OP_MCP_URL="${OP_MCP_URL:-http://[REDACTED-IP]:9081/mcp/1password}"
# OP_VAULT_SEVER is consumed by sourcing scripts (reconcile-evolution.sh,
# ci-failed.sh, trigger-ci-droid.sh, trigger-droid.sh) after `source lib/op-mcp.sh`.
# shellcheck disable=SC2034
OP_VAULT_SEVER="ozqqpvh5yvvxvyu64npq62a3ti"

# F-22: 单次脚本运行内的会话面缓存。
# 2026-11-29 端点实测（只读 probe，零凭证出进程）：Streamable HTTP 端点对未
# initialize 的会话直接 tools/call 回 HTTP 400「Server not initialized」——
# 三步握手是服务端强制形态，无法收缩为单次调用。收敛面因此落在重复调用：
# 同 (vault,item,field) 的重复 op_get_field 直接复用首取值（0 次额外握手、
# 0 次额外 HTTP 往返）；消费面当前每脚本仅单次取值（rg 核验在案），本缓存
# 收敛「未来重复调用」与 mcp.json 逐调用重读；当前运行形态零行为差异。
# 生命周期＝本脚本进程（source 进来的 caller），无跨进程缓存面。
_OP_MCP_KEY_CACHE=""
_OP_MCP_VALUE_CACHE=""

_op_mcp_read_key() {
    if [ -n "$_OP_MCP_KEY_CACHE" ]; then
        printf '%s' "$_OP_MCP_KEY_CACHE"
        return 0
    fi
    local key
    key=$(/opt/homebrew/bin/python3 -c "
import json, sys
try:
    with open('$HOME/.factory/mcp.json') as f:
        cfg = json.load(f)
    key = cfg['mcpServers']['1password-connect']['headers']['apikey']
    if not key:
        print('MCP_CONFIG_MISSING', file=sys.stderr)
        sys.exit(1)
    print(key)
except (KeyError, FileNotFoundError, json.JSONDecodeError) as e:
    print('MCP_CONFIG_MISSING', file=sys.stderr)
    sys.exit(1)
except Exception as e:
    print(f'MCP_CONFIG_MISSING', file=sys.stderr)
    sys.exit(1)
")
    if [ -z "$key" ]; then
        return 1
    fi
    _OP_MCP_KEY_CACHE="$key"
    printf '%s' "$key"
}

# Get a field value from a 1Password item via MCP
# Usage: op_get_field <vault_id> <item_id> <field_label>
op_get_field() {
    local vault_id="$1"
    local item_id="$2"
    local field_label="$3"

    # F-22: 同 (vault,item,field) 重复取值 → 直接复用会话内首取值
    if [ -n "$_OP_MCP_VALUE_CACHE" ] && [ "${_OP_MCP_VALUE_CACHE_KEY:-}" = "${vault_id}|${item_id}|${field_label}" ]; then
        printf '%s' "$_OP_MCP_VALUE_CACHE"
        return 0
    fi

    local api_key
    if ! api_key=$(_op_mcp_read_key); then
        return 1
    fi

    local value
    value=$(/opt/homebrew/bin/python3 -c "
import json, urllib.request, urllib.error, sys, socket

socket.setdefaulttimeout(15)

api_key = '''$api_key'''
url = '$OP_MCP_URL'

def mcp_post(payload, sid=None):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    req.add_header('Accept', 'application/json, text/event-stream')
    req.add_header('apikey', api_key)
    if sid:
        req.add_header('Mcp-Session-Id', sid)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            new_sid = resp.headers.get('Mcp-Session-Id', '')
            body = resp.read().decode()
            for line in body.split('\\n'):
                if line.startswith('data: '):
                    return json.loads(line[6:]), new_sid
            return json.loads(body) if body.strip() else {}, new_sid
    except urllib.error.HTTPError as e:
        if e.code == 202:
            return {}, sid
        raise

try:
    # Step 1: Initialize (get session ID)
    _, session_id = mcp_post({
        'jsonrpc': '2.0',
        'method': 'initialize',
        'params': {
            'protocolVersion': '2025-03-26',
            'capabilities': {},
            'clientInfo': {'name': 'op-mcp-sh', 'version': '1.0'}
        },
        'id': 1
    })

    # Step 2: Send initialized notification
    mcp_post({
        'jsonrpc': '2.0',
        'method': 'notifications/initialized'
    }, session_id)

    # Step 3: Call read_secret tool
    result, _ = mcp_post({
        'jsonrpc': '2.0',
        'method': 'tools/call',
        'params': {
            'name': 'read_secret',
            'arguments': {
                'vault_id': '$vault_id',
                'item_id': '$item_id',
                'field_label': '$field_label'
            }
        },
        'id': 2
    }, session_id)

    if result.get('result', {}).get('isError'):
        print('MCP_TOOL_ERROR: ' + str(result['result'].get('content', [{}])[0].get('text', 'unknown')), file=sys.stderr)
        sys.exit(1)

    for c in result.get('result', {}).get('content', []):
        if c.get('type') == 'text':
            val = c['text'].strip()
            if val:
                print(val)
                sys.exit(0)
    print('MCP_FIELD_NOT_FOUND', file=sys.stderr)
    sys.exit(1)
except urllib.error.HTTPError as e:
    print(f'MCP_HTTP_{e.code}', file=sys.stderr)
    sys.exit(1)
except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as e:
    print('MCP_TIMEOUT', file=sys.stderr)
    sys.exit(1)
except SystemExit:
    raise
except Exception as e:
    print('MCP_ERROR: {}: {}'.format(type(e).__name__, e), file=sys.stderr)
    sys.exit(1)
")
    local op_rc=$?
    if [ "$op_rc" -ne 0 ]; then
        return "$op_rc"
    fi
    # F-22: 首取成功值入会话缓存（凭证零落盘：只驻进程内变量）
    _OP_MCP_VALUE_CACHE="$value"
    _OP_MCP_VALUE_CACHE_KEY="${vault_id}|${item_id}|${field_label}"
    printf '%s' "$value"
}
