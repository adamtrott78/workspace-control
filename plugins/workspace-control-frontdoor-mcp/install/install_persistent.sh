#!/usr/bin/env bash
set -euo pipefail

if [[ ${EUID} -eq 0 ]]; then
  echo "Run this installer as your normal user; it invokes sudo only for installation." >&2
  exit 1
fi

RUN_GROUP="$(id -gn)"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(git -C "$PLUGIN_DIR" rev-parse --show-toplevel)"
WORKSPACE_ROOT="${WORKSPACE_CONTROL_ROOT:-$REPO_ROOT}"
TASK_STATE_SOURCE_ROOT="${WORKSPACE_CONTROL_TASK_STATE_SOURCE_ROOT:-$REPO_ROOT}"
TASK_STATE_BASE="${WORKSPACE_CONTROL_FRONTDOOR_TASK_STATE_BASE:-/var/lib/workspace-control-frontdoor/task-state}"
KEY_SRC="$HOME/.config/workspace-control-frontdoor/tunnel/runtime-key"
PROFILE_SRC="$HOME/.config/tunnel-client/workspace-control-frontdoor.yaml"
MCP_USER=wc-frontdoor-mcp
MCP_GROUP=wc-frontdoor-mcp
TUNNEL_USER=wc-frontdoor-tunnel
TUNNEL_GROUP=wc-frontdoor-tunnel
HOP_GROUP=wc-frontdoor-hop
HOP_TOKEN=/etc/workspace-control-frontdoor/mcp-hop-token

require_file() {
  [[ -f "$1" ]] || { echo "Missing required file: $1" >&2; exit 1; }
}

require_file "$PLUGIN_DIR/server.js"
require_file "$PLUGIN_DIR/src/core.js"
require_file "$PLUGIN_DIR/package.json"
require_file "$PLUGIN_DIR/package-lock.json"
require_file "$SCRIPT_DIR/refresh_task_state_snapshot_v1.sh"
require_file "$KEY_SRC"
require_file "$PROFILE_SRC"

/opt/workspace-shell/node/bin/node --version
/opt/workspace-shell/node/bin/npm --version
/opt/workspace-shell/bin/tunnel-client --version

for group in "$MCP_GROUP" "$TUNNEL_GROUP" "$HOP_GROUP"; do
  getent group "$group" >/dev/null || sudo groupadd --system "$group"
done
if ! id -u "$MCP_USER" >/dev/null 2>&1; then
  sudo useradd --system --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin --gid "$MCP_GROUP" "$MCP_USER"
fi
if ! id -u "$TUNNEL_USER" >/dev/null 2>&1; then
  sudo useradd --system --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin --gid "$TUNNEL_GROUP" "$TUNNEL_USER"
fi
sudo usermod -a -G "$HOP_GROUP" "$MCP_USER"
sudo usermod -a -G "$HOP_GROUP" "$TUNNEL_USER"

STAGE="$(mktemp -d)"
HOP_TMP="$(mktemp)"
MCP_UNIT="$(mktemp)"
TUNNEL_UNIT="$(mktemp)"
trap 'rm -rf "$STAGE"; rm -f "$HOP_TMP" "$MCP_UNIT" "$TUNNEL_UNIT"' EXIT

install -m 0644 "$PLUGIN_DIR/package.json" "$STAGE/package.json"
install -m 0644 "$PLUGIN_DIR/package-lock.json" "$STAGE/package-lock.json"
install -m 0644 "$PLUGIN_DIR/server.js" "$STAGE/server.js"
cp -a "$PLUGIN_DIR/src" "$STAGE/src"

/opt/workspace-shell/node/bin/npm ci   --prefix "$STAGE"   --ignore-scripts   --omit=dev   --no-audit   --no-fund

sudo install -d -m 0755 /opt/workspace-control-frontdoor/app
sudo install -d -m 0755 /opt/workspace-control-frontdoor/bin
sudo install -d -m 0750 -o root -g "$TUNNEL_GROUP" /etc/workspace-control-frontdoor/tunnel
sudo install -d -m 0750 -o root -g "$TUNNEL_GROUP" /etc/workspace-control-frontdoor/tunnel-client-profiles
sudo install -d -m 0750 -o "$MCP_USER" -g "$MCP_GROUP" /var/lib/workspace-control-frontdoor
sudo install -d -m 0750 -o "$MCP_USER" -g "$MCP_GROUP" /var/lib/workspace-control-frontdoor/outbox
sudo install -d -m 0750 -o "$MCP_USER" -g "$MCP_GROUP" /var/lib/workspace-control-frontdoor/outbox/intake
sudo install -d -m 0750 -o "$MCP_USER" -g "$MCP_GROUP" /var/lib/workspace-control-frontdoor/outbox/control
sudo install -d -m 0750 -o "$TUNNEL_USER" -g "$TUNNEL_GROUP" /var/lib/workspace-control-frontdoor/tunnel
sudo python3 - <<'PY'
import os

service_root = "/var/lib/workspace-control-frontdoor"
outbox = os.path.join(service_root, "outbox")
paths = (
    os.path.join(outbox, "intake"),
    os.path.join(outbox, "control"),
    outbox,
    os.path.join(service_root, "tunnel"),
    service_root,
    os.path.dirname(service_root),
)
for path in paths:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
PY

sudo rm -rf /opt/workspace-control-frontdoor/app/*
sudo cp -a "$STAGE/." /opt/workspace-control-frontdoor/app/
sudo chown -R root:root /opt/workspace-control-frontdoor
sudo chmod -R go-w /opt/workspace-control-frontdoor

sudo install -m 0640 -o root -g "$TUNNEL_GROUP" "$KEY_SRC" /etc/workspace-control-frontdoor/tunnel/runtime-key
sudo install -m 0640 -o root -g "$TUNNEL_GROUP" "$PROFILE_SRC" /etc/workspace-control-frontdoor/tunnel-client-profiles/workspace-control-frontdoor.yaml

if [[ ! -f "$HOP_TOKEN" ]]; then
  umask 077
  python3 - <<'PY' >"$HOP_TMP"
import secrets
print(secrets.token_hex(32))
PY
  sudo install -m 0640 -o root -g "$HOP_GROUP" "$HOP_TMP" "$HOP_TOKEN"
else
  sudo chown root:"$HOP_GROUP" "$HOP_TOKEN"
  sudo chmod 0640 "$HOP_TOKEN"
fi

sudo install -m 0755 -o root -g root "$SCRIPT_DIR/run-tunnel.sh" /opt/workspace-control-frontdoor/bin/run-tunnel
sudo install -m 0755 -o root -g root "$SCRIPT_DIR/refresh_task_state_snapshot_v1.sh" /opt/workspace-control-frontdoor/bin/refresh-task-state

TASK_STATE_SOURCE_SHA="$(git -C "$TASK_STATE_SOURCE_ROOT" rev-parse HEAD)"
WORKSPACE_CONTROL_FRONTDOOR_TASK_STATE_BASE="$TASK_STATE_BASE" \
  bash "$SCRIPT_DIR/refresh_task_state_snapshot_v1.sh" \
    "$TASK_STATE_SOURCE_ROOT" "$TASK_STATE_SOURCE_SHA" bootstrap

sudo install -d -m 0770 -o root -g "$MCP_GROUP" "$WORKSPACE_ROOT/tasks/intake"
while IFS= read -r -d '' candidate; do
  sudo chgrp "$MCP_GROUP" "$candidate"
  sudo chmod 0640 "$candidate"
done < <(sudo find "$WORKSPACE_ROOT/tasks/intake" -maxdepth 1 -type f -name 'frontdoor-mcp-*.json' -print0)

cat >"$MCP_UNIT" <<EOF
[Unit]
Description=Workspace Control front-door MCP
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$MCP_USER
Group=$MCP_GROUP
SupplementaryGroups=$RUN_GROUP $HOP_GROUP
WorkingDirectory=/opt/workspace-control-frontdoor/app
Environment=WORKSPACE_CONTROL_ROOT=$WORKSPACE_ROOT
Environment=WORKSPACE_CONTROL_TASK_STATE_ROOT=$TASK_STATE_BASE/current
Environment=WORKSPACE_CONTROL_FRONTDOOR_STATE=/var/lib/workspace-control-frontdoor/outbox
Environment=WORKSPACE_CONTROL_FRONTDOOR_HOP_TOKEN_FILE=$HOP_TOKEN
Environment=WORKSPACE_CONTROL_ENFORCE_SANDBOX=1
Environment=PORT=8798
ExecStart=/opt/workspace-shell/node/bin/node /opt/workspace-control-frontdoor/app/server.js
Restart=on-failure
RestartSec=2s
UMask=0077
NoNewPrivileges=yes
CapabilityBoundingSet=
AmbientCapabilities=
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=read-only
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
ProtectProc=invisible
ProcSubset=pid
RestrictNamespaces=yes
RestrictSUIDSGID=yes
RestrictRealtime=yes
LockPersonality=yes
SystemCallArchitectures=native
RestrictAddressFamilies=AF_UNIX AF_INET
IPAddressDeny=any
IPAddressAllow=localhost
ReadOnlyPaths=/opt/workspace-control-frontdoor /opt/workspace-shell /etc/workspace-control-frontdoor $WORKSPACE_ROOT $TASK_STATE_BASE
ReadWritePaths=$WORKSPACE_ROOT/tasks/intake /var/lib/workspace-control-frontdoor/outbox
InaccessiblePaths=-$WORKSPACE_ROOT/.git
TasksMax=64
MemoryMax=256M

[Install]
WantedBy=multi-user.target
EOF

cat >"$TUNNEL_UNIT" <<EOF
[Unit]
Description=Workspace Control front-door OpenAI Secure MCP Tunnel
After=network-online.target workspace-control-frontdoor-mcp.service
Wants=network-online.target
Requires=workspace-control-frontdoor-mcp.service

[Service]
Type=simple
User=$TUNNEL_USER
Group=$TUNNEL_GROUP
SupplementaryGroups=$HOP_GROUP
ExecStart=/opt/workspace-control-frontdoor/bin/run-tunnel
Restart=on-failure
RestartSec=2s
UMask=0077
NoNewPrivileges=yes
CapabilityBoundingSet=
AmbientCapabilities=
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
ProtectProc=invisible
ProcSubset=pid
RestrictNamespaces=yes
RestrictSUIDSGID=yes
RestrictRealtime=yes
LockPersonality=yes
SystemCallArchitectures=native
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
ReadOnlyPaths=/etc/workspace-control-frontdoor /opt/workspace-control-frontdoor /opt/workspace-shell
ReadWritePaths=/var/lib/workspace-control-frontdoor/tunnel
TasksMax=32
MemoryMax=128M

[Install]
WantedBy=multi-user.target
EOF

sudo install -m 0644 -o root -g root "$MCP_UNIT" /etc/systemd/system/workspace-control-frontdoor-mcp.service
sudo install -m 0644 -o root -g root "$TUNNEL_UNIT" /etc/systemd/system/workspace-control-frontdoor-tunnel.service
sudo systemctl daemon-reload
sudo systemctl enable workspace-control-frontdoor-mcp.service workspace-control-frontdoor-tunnel.service

echo
echo "Installed and enabled persistent services; not started."
echo "Stop the temporary tunnel-client and node server, then run:"
echo "  sudo systemctl start workspace-control-frontdoor-mcp.service"
echo "  sudo systemctl start workspace-control-frontdoor-tunnel.service"
