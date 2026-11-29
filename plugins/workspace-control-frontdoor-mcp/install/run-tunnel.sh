#!/usr/bin/env bash
set -euo pipefail

KEY_FILE=/etc/workspace-control-frontdoor/tunnel/runtime-key
PROFILE_DIR=/etc/workspace-control-frontdoor/tunnel-client-profiles
HEALTH_FILE=/var/lib/workspace-control-frontdoor/tunnel/health.url
MCP_HEALTH_URL=http://127.0.0.1:8798/healthz

if [[ ! -r "$KEY_FILE" ]]; then
  echo "workspace-control-frontdoor: runtime key is not readable" >&2
  exit 1
fi

for attempt in $(seq 1 30); do
  if /usr/bin/curl -fsS "$MCP_HEALTH_URL" >/dev/null 2>&1; then
    break
  fi
  if [[ "$attempt" -eq 30 ]]; then
    echo "workspace-control-frontdoor: MCP health did not become ready before tunnel start" >&2
    exit 1
  fi
  sleep 1
done

export CONTROL_PLANE_API_KEY
CONTROL_PLANE_API_KEY="$(cat "$KEY_FILE")"

exec /opt/workspace-shell/bin/tunnel-client run \
  --profile workspace-control-frontdoor \
  --profile-dir "$PROFILE_DIR" \
  --health.url-file "$HEALTH_FILE"
