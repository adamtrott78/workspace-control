#!/usr/bin/env bash
set -euo pipefail

systemctl is-active --quiet workspace-control-frontdoor-mcp.service
systemctl is-active --quiet workspace-control-frontdoor-tunnel.service

health="$(curl -fsS http://127.0.0.1:8798/healthz)"
printf '%s\n' "$health"
python3 - "$health" <<'PY'
import json, sys
data = json.loads(sys.argv[1])
assert data["ok"] is True
assert data["version"] == "0.3.0"
assert data["transport_auth"] == "REQUIRED"
assert data["sandbox_verified"] is True
assert data["canonical_commit_point"] == "OUTBOX"
PY

probe='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"direct-local-probe","version":"1"},"_meta":{"openai/session":"forged-local"}}}'
status="$(curl -sS -o /dev/null -w '%{http_code}'   -H 'content-type: application/json'   -H 'accept: application/json, text/event-stream'   --data "$probe"   http://127.0.0.1:8798/mcp)"
[[ "$status" == "401" ]] || {
  echo "Unauthenticated direct loopback MCP probe was not rejected: HTTP $status" >&2
  exit 1
}

HEALTH_FILE=/var/lib/workspace-control-frontdoor/tunnel/health.url
[[ -s "$HEALTH_FILE" ]] || {
  echo "Tunnel health URL file is missing: $HEALTH_FILE" >&2
  exit 1
}
curl -fsS "$(cat "$HEALTH_FILE")/readyz"
echo

mcp_pid="$(systemctl show -p MainPID --value workspace-control-frontdoor-mcp.service)"
[[ "$mcp_pid" =~ ^[1-9][0-9]*$ ]] || {
  echo "Invalid MCP MainPID: $mcp_pid" >&2
  exit 1
}

echo "workspace-control-frontdoor persistent services: PASS"
