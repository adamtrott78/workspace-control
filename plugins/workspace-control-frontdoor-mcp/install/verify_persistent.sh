#!/usr/bin/env bash
set -euo pipefail

systemctl is-active --quiet workspace-control-frontdoor-mcp.service
systemctl is-active --quiet workspace-control-frontdoor-tunnel.service

curl -fsS http://127.0.0.1:8798/healthz
echo

HEALTH_FILE=/var/lib/workspace-control-frontdoor/tunnel/health.url
[[ -s "$HEALTH_FILE" ]] || {
  echo "Tunnel health URL file is missing: $HEALTH_FILE" >&2
  exit 1
}
curl -fsS "$(cat "$HEALTH_FILE")/readyz"
echo

echo "workspace-control-frontdoor persistent services: PASS"
