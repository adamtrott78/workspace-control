#!/usr/bin/env bash
set -euo pipefail

if [[ ${EUID} -eq 0 ]]; then
  echo "Run this installer as your normal user; it invokes sudo only for installation." >&2
  exit 1
fi

RUN_USER="$(id -un)"
RUN_GROUP="$(id -gn)"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(git -C "$PLUGIN_DIR" rev-parse --show-toplevel)"
WORKSPACE_ROOT="${WORKSPACE_CONTROL_ROOT:-$REPO_ROOT}"
KEY_SRC="$HOME/.config/workspace-control-frontdoor/tunnel/runtime-key"
PROFILE_SRC="$HOME/.config/tunnel-client/workspace-control-frontdoor.yaml"

require_file() {
  [[ -f "$1" ]] || { echo "Missing required file: $1" >&2; exit 1; }
}

require_file "$PLUGIN_DIR/server.js"
require_file "$PLUGIN_DIR/src/core.js"
require_file "$KEY_SRC"
require_file "$PROFILE_SRC"
[[ -d "$PLUGIN_DIR/node_modules/@modelcontextprotocol/sdk" ]] || {
  echo "node_modules is missing; install it with the staged Node 20 runtime first." >&2
  exit 1
}

/opt/workspace-shell/node/bin/node --version
/opt/workspace-shell/bin/tunnel-client --version

sudo install -d -m 0755 /opt/workspace-control-frontdoor/app
sudo install -d -m 0755 /opt/workspace-control-frontdoor/bin
sudo install -d -m 0755 /etc/workspace-control-frontdoor/tunnel
sudo install -d -m 0755 /etc/workspace-control-frontdoor/tunnel-client-profiles
sudo install -d -m 0750 -o "$RUN_USER" -g "$RUN_GROUP" /var/lib/workspace-control-frontdoor/outbox
sudo install -d -m 0750 -o "$RUN_USER" -g "$RUN_GROUP" /var/lib/workspace-control-frontdoor/tunnel

sudo rm -rf /opt/workspace-control-frontdoor/app/*
sudo cp -a   "$PLUGIN_DIR/package.json"   "$PLUGIN_DIR/server.js"   "$PLUGIN_DIR/src"   "$PLUGIN_DIR/node_modules"   /opt/workspace-control-frontdoor/app/
sudo chown -R root:root /opt/workspace-control-frontdoor
sudo chmod -R go-w /opt/workspace-control-frontdoor

sudo install -m 0600 -o "$RUN_USER" -g "$RUN_GROUP"   "$KEY_SRC" /etc/workspace-control-frontdoor/tunnel/runtime-key
sudo install -m 0600 -o "$RUN_USER" -g "$RUN_GROUP"   "$PROFILE_SRC"   /etc/workspace-control-frontdoor/tunnel-client-profiles/workspace-control-frontdoor.yaml
sudo install -m 0755 -o root -g root   "$SCRIPT_DIR/run-tunnel.sh"   /opt/workspace-control-frontdoor/bin/run-tunnel

MCP_UNIT="$(mktemp)"
TUNNEL_UNIT="$(mktemp)"
trap 'rm -f "$MCP_UNIT" "$TUNNEL_UNIT"' EXIT

cat >"$MCP_UNIT" <<EOF
[Unit]
Description=Workspace Control front-door MCP
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$RUN_USER
Group=$RUN_GROUP
WorkingDirectory=/opt/workspace-control-frontdoor/app
Environment=WORKSPACE_CONTROL_ROOT=$WORKSPACE_ROOT
Environment=WORKSPACE_CONTROL_FRONTDOOR_STATE=/var/lib/workspace-control-frontdoor/outbox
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
ProtectSystem=full
ProtectHome=no
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
RestrictRealtime=yes
LockPersonality=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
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
User=$RUN_USER
Group=$RUN_GROUP
ExecStart=/opt/workspace-control-frontdoor/bin/run-tunnel
Restart=on-failure
RestartSec=2s
UMask=0077
NoNewPrivileges=yes
CapabilityBoundingSet=
AmbientCapabilities=
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=full
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
RestrictRealtime=yes
LockPersonality=yes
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
