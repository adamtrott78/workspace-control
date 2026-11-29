#!/usr/bin/env bash
set -euo pipefail

KEY_FILE=/etc/workspace-control-frontdoor/tunnel/runtime-key
PROFILE_DIR=/etc/workspace-control-frontdoor/tunnel-client-profiles
HEALTH_FILE=/var/lib/workspace-control-frontdoor/tunnel/health.url

if [[ ! -r "$KEY_FILE" ]]; then
  echo "workspace-control-frontdoor: runtime key is not readable" >&2
  exit 1
fi

export CONTROL_PLANE_API_KEY
CONTROL_PLANE_API_KEY="$(cat "$KEY_FILE")"

exec /opt/workspace-shell/bin/tunnel-client run \
  --profile workspace-control-frontdoor \
  --profile-dir "$PROFILE_DIR" \
  --health.url-file "$HEALTH_FILE"
