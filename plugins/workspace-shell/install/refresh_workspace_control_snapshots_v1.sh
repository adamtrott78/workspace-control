#!/usr/bin/env bash
set -Eeuo pipefail

fail() {
  printf 'WORKSPACE_SHELL_WORKSPACE_CONTROL_SNAPSHOT_REFRESH=FAIL reason=%s\n' "$*" >&2
  exit 70
}

EXPECTED_AUTHORITY_SHA="${1:-}"
EXPECTED_EXEC_SHA="${2:-}"
shift 2 || true
TASK_IDS=("$@")

[[ "$EXPECTED_AUTHORITY_SHA" =~ ^[0-9a-f]{40}$ ]] || fail "expected authority SHA must be a full lowercase Git SHA"
[[ "$EXPECTED_EXEC_SHA" =~ ^[0-9a-f]{40}$ ]] || fail "expected execution SHA must be a full lowercase Git SHA"
[ "${#TASK_IDS[@]}" -gt 0 ] || fail "usage: refresh_workspace_control_snapshots_v1.sh <authority-sha> <execution-sha> <task-id> [task-id ...]"
for task_id in "${TASK_IDS[@]}"; do
  [[ "$task_id" =~ ^[a-z0-9][a-z0-9._-]{2,100}$ ]] || fail "invalid task_id: $task_id"
done
[ "$(id -u)" -ne 0 ] || fail "run as the normal operator user, not root"

SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
SCRIPT_DIR="$(dirname "$SCRIPT_PATH")"
TXN_HELPER="$SCRIPT_DIR/workspace_shell_snapshot_refresh_txn.py"
ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd -P)"
LOCK_FILE="/var/lib/workspace-shell/workspace-control-snapshot-refresh.lock"

[ -f "$TXN_HELPER" ] || fail "transaction helper missing"

if [ "${WORKSPACE_SHELL_REFRESH_LOCK_HELD:-}" != "1" ]; then
  OP_UID="$(id -u)"
  OP_GID="$(id -g)"
  set +e
  sudo /usr/bin/python3 -I "$TXN_HELPER" run     --lock-file "$LOCK_FILE"     --operator-uid "$OP_UID"     --operator-gid "$OP_GID"     --cwd "$ROOT"     --script "$SCRIPT_PATH"     "$EXPECTED_AUTHORITY_SHA" "$EXPECTED_EXEC_SHA" "${TASK_IDS[@]}"
  rc=$?
  set -e
  if [ "$rc" -eq 75 ]; then
    fail "another workspace-control snapshot refresh already holds the host-wide lock"
  fi
  exit "$rc"
fi

[ "${WORKSPACE_SHELL_REFRESH_LOCK_FILE:-}" = "$LOCK_FILE" ] || fail "transaction lock-file binding mismatch"
[[ "${WORKSPACE_SHELL_REFRESH_LOCK_FD:-}" =~ ^[0-9]+$ ]] || fail "inherited transaction lock fd missing"
/usr/bin/python3 -I "$TXN_HELPER" check-held \
  --lock-file "$LOCK_FILE" \
  --inherited-fd "$WORKSPACE_SHELL_REFRESH_LOCK_FD" \
  || fail "host-wide transaction lock is not held by the root transaction runner/child"

[ -d "$ROOT/.git" ] || [ -f "$ROOT/.git" ] || fail "script must run from a workspace-control Git checkout"
[ "$(git -C "$ROOT" rev-parse HEAD)" = "$EXPECTED_AUTHORITY_SHA" ] || fail "operator checkout HEAD differs from expected authority SHA"
[ -z "$(git -C "$ROOT" status --porcelain=v1 --untracked-files=normal)" ] || fail "operator checkout must be clean"
git -C "$ROOT" cat-file -e "$EXPECTED_EXEC_SHA^{commit}" || fail "execution SHA is not available in the operator checkout"

AUTHORITY_ROOT="/etc/workspace-shell/authority"
EXECUTION_ROOT="/srv/workspace-shell/workspace-control"
FRONTEND_CONFIG="/etc/workspace-shell/frontend.json"
LAUNCHER_CONFIG="/etc/workspace-shell/job-launcher.json"
UPGRADE_ROOT="/var/lib/workspace-shell/upgrades"
RECEIPT_ROOT="/var/lib/workspace-shell/commissioning"
SERVICES=(
  workspace-shell-job-launcher.service
  workspace-shell-root-broker.service
  workspace-shell-mcp.service
  workspace-shell-tunnel.service
)

for cmd in git python3 sudo systemctl curl sha256sum mktemp cp mv rm chmod chown install readlink; do
  command -v "$cmd" >/dev/null 2>&1 || fail "required command missing: $cmd"
done

LIVE_ROOTS="$(
sudo python3 -I - "$FRONTEND_CONFIG" "$LAUNCHER_CONFIG" <<'PY'
import json
import pathlib
import sys
frontend=json.loads(pathlib.Path(sys.argv[1]).read_text())
launcher=json.loads(pathlib.Path(sys.argv[2]).read_text())
print(frontend.get("authority_root",""))
print((launcher.get("source_roots") or {}).get("workspace-control",""))
PY
)"
mapfile -t LIVE_ROOT_ARRAY <<<"$LIVE_ROOTS"
[ "${LIVE_ROOT_ARRAY[0]:-}" = "$AUTHORITY_ROOT" ] || fail "frontend authority_root is not the independent authority snapshot"
[ "${LIVE_ROOT_ARRAY[1]:-}" = "$EXECUTION_ROOT" ] || fail "job launcher workspace-control source_root is unexpected"

python3 -I - "$ROOT" "$EXPECTED_EXEC_SHA" "${TASK_IDS[@]}" <<'PY'
import json
import pathlib
import re
import sys

root=pathlib.Path(sys.argv[1])
expected=sys.argv[2]
task_ids=sys.argv[3:]
for task_id in task_ids:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,100}", task_id):
        raise SystemExit(f"{task_id}: invalid task id")
    path=root/"tasks"/"active"/f"{task_id}.json"
    if not path.is_file():
        raise SystemExit(f"{task_id}: active task capsule missing")
    data=json.loads(path.read_text())
    if data.get("task_id") != task_id:
        raise SystemExit(f"{task_id}: task_id mismatch")
    if data.get("status") != "IN_PROGRESS":
        raise SystemExit(f"{task_id}: status must be IN_PROGRESS")
    matches=[
        r for r in data.get("repositories", [])
        if isinstance(r, dict) and r.get("name") == "workspace-control"
    ]
    if len(matches) != 1:
        raise SystemExit(f"{task_id}: workspace-control repository binding must be unique")
    remote=matches[0].get("remote")
    if not isinstance(remote, dict):
        raise SystemExit(f"{task_id}: workspace-control remote binding missing")
    if remote.get("checkpoint_sha") != expected:
        raise SystemExit(
            f"{task_id}: checkpoint {remote.get('checkpoint_sha')} != requested execution SHA {expected}"
        )
print("REQUESTED_TASK_BINDINGS=PASS")
PY

for svc in "${SERVICES[@]}"; do
  sudo systemctl is-active --quiet "$svc" || fail "$svc is not active before refresh"
  enabled="$(sudo systemctl is-enabled "$svc" 2>/dev/null || true)"
  [ "$enabled" != "enabled" ] || fail "$svc is unexpectedly boot-enabled"
done

# The root transaction runner already holds the host-wide lock here. No live
# prestate or backup is read/created before that lock is proven held.
PRE_AUTHORITY_SHA="$(sudo git -c safe.directory="$AUTHORITY_ROOT" -C "$AUTHORITY_ROOT" rev-parse HEAD)"
PRE_EXEC_SHA="$(sudo git -c safe.directory="$EXECUTION_ROOT" -C "$EXECUTION_ROOT" rev-parse HEAD)"

sudo install -d -o root -g root -m 0700 "$UPGRADE_ROOT" "$RECEIPT_ROOT"
TX_ROOT="$(sudo /usr/bin/python3 -I "$TXN_HELPER" allocate --root "$UPGRADE_ROOT")"
TX_ID="$(basename "$TX_ROOT")"
BACKUP="$TX_ROOT/backup"
RECEIPT="$RECEIPT_ROOT/${TX_ID}.json"
sudo test ! -e "$RECEIPT" || fail "fresh transaction receipt path unexpectedly exists"
sudo install -d -o root -g root -m 0700 "$BACKUP"

TMP="$(mktemp -d /tmp/workspace-shell-wc-refresh.XXXXXX)"
AUTH_FETCH="$TMP/authority"
EXEC_FETCH="$TMP/execution"
AUTH_NEXT="$AUTHORITY_ROOT.next.$TX_ID"
EXEC_NEXT="$EXECUTION_ROOT.next.$TX_ID"
MUTATION_STARTED=0
COMMITTED=0

cleanup() {
  rm -rf "$TMP" >/dev/null 2>&1 || true
  sudo rm -rf "$AUTH_NEXT" "$EXEC_NEXT" >/dev/null 2>&1 || true
}

rollback() {
  echo "=== WORKSPACE SHELL WORKSPACE-CONTROL SNAPSHOT REFRESH ROLLBACK ===" >&2
  for svc in "${SERVICES[@]}"; do
    sudo systemctl stop "$svc" >/dev/null 2>&1 || true
  done
  sudo rm -rf "$AUTHORITY_ROOT" "$EXECUTION_ROOT"
  sudo cp -a "$BACKUP/authority" "$AUTHORITY_ROOT"
  sudo cp -a "$BACKUP/workspace-control" "$EXECUTION_ROOT"
  sudo systemctl start workspace-shell-job-launcher.service >/dev/null 2>&1 || true
  sudo systemctl start workspace-shell-root-broker.service >/dev/null 2>&1 || true
  sudo systemctl start workspace-shell-mcp.service >/dev/null 2>&1 || true
  sudo systemctl start workspace-shell-tunnel.service >/dev/null 2>&1 || true
}

recover_receipt_state() {
  sudo /usr/bin/python3 -I "$TXN_HELPER" recover-receipt \
    --destination "$RECEIPT" \
    --transaction-id "$TX_ID" \
    --authority-sha "$EXPECTED_AUTHORITY_SHA" \
    --execution-sha "$EXPECTED_EXEC_SHA"
}

on_exit() {
  rc=$?
  trap - EXIT
  if [ "$MUTATION_STARTED" = "1" ] && [ "$COMMITTED" != "1" ]; then
    set +e
    recover_receipt_state
    recovery_rc=$?
    set -e
    case "$recovery_rc" in
      0)
        COMMITTED=1
        echo "WORKSPACE_SHELL_RECEIPT_RECOVERY=COMMITTED"
        rc=0
        ;;
      75)
        rollback
        ;;
      76)
        echo "WORKSPACE_SHELL_RECEIPT_RECOVERY=UNRESOLVED" >&2
        echo "WORKSPACE_SHELL_WORKSPACE_CONTROL_SNAPSHOT_REFRESH=UNRESOLVED" >&2
        rc=76
        ;;
      *)
        echo "WORKSPACE_SHELL_RECEIPT_RECOVERY=UNRESOLVED unexpected_rc=$recovery_rc" >&2
        echo "WORKSPACE_SHELL_WORKSPACE_CONTROL_SNAPSHOT_REFRESH=UNRESOLVED" >&2
        rc=76
        ;;
    esac
  fi
  cleanup
  exit "$rc"
}
trap on_exit EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

git clone --quiet --no-hardlinks --no-checkout "$ROOT" "$AUTH_FETCH"
git -C "$AUTH_FETCH" -c advice.detachedHead=false checkout --quiet --detach "$EXPECTED_AUTHORITY_SHA"
git -C "$AUTH_FETCH" remote remove origin >/dev/null 2>&1 || true
git -C "$AUTH_FETCH" config core.hooksPath /dev/null

git clone --quiet --no-hardlinks --no-checkout "$ROOT" "$EXEC_FETCH"
git -C "$EXEC_FETCH" -c advice.detachedHead=false checkout --quiet --detach "$EXPECTED_EXEC_SHA"
git -C "$EXEC_FETCH" remote remove origin >/dev/null 2>&1 || true
git -C "$EXEC_FETCH" config core.hooksPath /dev/null

[ "$(git -C "$AUTH_FETCH" rev-parse HEAD)" = "$EXPECTED_AUTHORITY_SHA" ] || fail "staged authority SHA mismatch"
[ "$(git -C "$EXEC_FETCH" rev-parse HEAD)" = "$EXPECTED_EXEC_SHA" ] || fail "staged execution SHA mismatch"
[ -z "$(git -C "$AUTH_FETCH" status --porcelain=v1 --untracked-files=normal)" ] || fail "staged authority snapshot is dirty"
[ -z "$(git -C "$EXEC_FETCH" status --porcelain=v1 --untracked-files=normal)" ] || fail "staged execution snapshot is dirty"

sudo rm -rf "$AUTH_NEXT" "$EXEC_NEXT"
sudo mkdir -p "$AUTH_NEXT" "$EXEC_NEXT"
sudo cp -a --reflink=auto "$AUTH_FETCH/." "$AUTH_NEXT/"
sudo cp -a --reflink=auto "$EXEC_FETCH/." "$EXEC_NEXT/"
sudo chown -R root:root "$AUTH_NEXT" "$EXEC_NEXT"
sudo chmod -R a+rX,go-w "$AUTH_NEXT" "$EXEC_NEXT"

[ "$(sudo git -c safe.directory="$AUTH_NEXT" -C "$AUTH_NEXT" rev-parse HEAD)" = "$EXPECTED_AUTHORITY_SHA" ] || fail "root-owned staged authority SHA mismatch"
[ "$(sudo git -c safe.directory="$EXEC_NEXT" -C "$EXEC_NEXT" rev-parse HEAD)" = "$EXPECTED_EXEC_SHA" ] || fail "root-owned staged execution SHA mismatch"

sudo cp -a "$AUTHORITY_ROOT" "$BACKUP/authority"
sudo cp -a "$EXECUTION_ROOT" "$BACKUP/workspace-control"

MUTATION_STARTED=1
sudo systemctl stop workspace-shell-tunnel.service workspace-shell-mcp.service workspace-shell-root-broker.service workspace-shell-job-launcher.service
sudo rm -rf "$AUTHORITY_ROOT" "$EXECUTION_ROOT"
sudo mv "$AUTH_NEXT" "$AUTHORITY_ROOT"
sudo mv "$EXEC_NEXT" "$EXECUTION_ROOT"

sudo systemctl start workspace-shell-job-launcher.service
sudo systemctl start workspace-shell-root-broker.service
sudo systemctl start workspace-shell-mcp.service
sudo systemctl start workspace-shell-tunnel.service

for svc in "${SERVICES[@]}"; do
  sudo systemctl is-active --quiet "$svc" || fail "$svc did not return active after refresh"
  enabled="$(sudo systemctl is-enabled "$svc" 2>/dev/null || true)"
  [ "$enabled" != "enabled" ] || fail "$svc boot state changed"
done

LOCAL_READY=0
for _ in $(seq 1 50); do
  if sudo -u workspace-shell-tunnel /usr/bin/curl -fsS --max-time 1     --cacert /etc/workspace-shell/tunnel/ca.crt     --cert /etc/workspace-shell/tunnel/client.crt     --key /etc/workspace-shell/tunnel/client.key     https://127.0.0.1:8797/healthz >/dev/null 2>&1; then
    LOCAL_READY=1
    break
  fi
  sleep 0.1
done
[ "$LOCAL_READY" = "1" ] || fail "local Workspace Shell MCP endpoint did not become ready"

for task_id in "${TASK_IDS[@]}"; do
  OUT="$(mktemp "$TMP/task-acceptance.XXXXXX.json")"
  PAYLOAD="$(python3 -I - "$task_id" "$EXPECTED_EXEC_SHA" <<'PY'
import json, sys
task_id, sha = sys.argv[1:]
print(json.dumps({
    "jsonrpc":"2.0",
    "id":1,
    "method":"tools/call",
    "params":{
        "name":"workspace_shell_inspect",
        "arguments":{
            "task_id":task_id,
            "target":"workspace-control",
            "operation":"git_head",
            "expected_sha":sha,
        },
    },
}, separators=(",",":")))
PY
)"
  sudo -u workspace-shell-tunnel /usr/bin/curl -fsS --max-time 15     --cacert /etc/workspace-shell/tunnel/ca.crt     --cert /etc/workspace-shell/tunnel/client.crt     --key /etc/workspace-shell/tunnel/client.key     -H 'content-type: application/json'     -H 'accept: application/json, text/event-stream'     --data-binary "$PAYLOAD"     https://127.0.0.1:8797/mcp >"$OUT"

  python3 -I - "$OUT" "$task_id" "$EXPECTED_EXEC_SHA" <<'PY'
import json
import pathlib
import sys

path, task_id, expected = sys.argv[1:]
payload=json.loads(pathlib.Path(path).read_text())
if payload.get("error") is not None:
    raise SystemExit(f"{task_id}: MCP error: {payload['error']}")
result=payload.get("result")
if not isinstance(result, dict) or result.get("isError") is True:
    raise SystemExit(f"{task_id}: tools/call failed: {payload}")
structured=result.get("structuredContent")
if not isinstance(structured, dict) or structured.get("ok") is not True:
    raise SystemExit(f"{task_id}: missing structured ok=true")
job=structured.get("result")
if not isinstance(job, dict):
    raise SystemExit(f"{task_id}: missing Git inspection result")
stdout=job.get("stdout")
allowed={expected, expected + "\n", expected + "\r\n"}
if not isinstance(stdout, str) or stdout not in allowed:
    raise SystemExit(f"{task_id}: git_head returned {stdout!r}, expected {expected} with optional terminal newline")
print(f"LOCAL_TASK_ACCEPTANCE=PASS task_id={task_id}")
PY
done

POST_AUTHORITY_SHA="$(sudo git -c safe.directory="$AUTHORITY_ROOT" -C "$AUTHORITY_ROOT" rev-parse HEAD)"
POST_EXEC_SHA="$(sudo git -c safe.directory="$EXECUTION_ROOT" -C "$EXECUTION_ROOT" rev-parse HEAD)"
[ "$POST_AUTHORITY_SHA" = "$EXPECTED_AUTHORITY_SHA" ] || fail "post-refresh authority SHA mismatch"
[ "$POST_EXEC_SHA" = "$EXPECTED_EXEC_SHA" ] || fail "post-refresh execution SHA mismatch"

TMP_RECEIPT="$(mktemp "$TMP/receipt.XXXXXX.json")"
python3 -I - "$TMP_RECEIPT" "$TX_ID" "$PRE_AUTHORITY_SHA" "$PRE_EXEC_SHA" "$POST_AUTHORITY_SHA" "$POST_EXEC_SHA" "$BACKUP" "${TASK_IDS[@]}" <<'PY'
import datetime as dt
import json
import pathlib
import sys

out=pathlib.Path(sys.argv[1])
tx_id, pre_auth, pre_exec, post_auth, post_exec, backup = sys.argv[2:8]
tasks=sys.argv[8:]
payload={
    "schema":"workspace-shell-workspace-control-snapshot-refresh.v1",
    "transaction_id":tx_id,
    "timestamp_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
    "pre_authority_sha":pre_auth,
    "pre_execution_sha":pre_exec,
    "post_authority_sha":post_auth,
    "post_execution_sha":post_exec,
    "task_ids":tasks,
    "backup_path":backup,
    "runtime_plugin_mutated":False,
    "helper_registry_mutated":False,
    "operator_trust_store_mutated":False,
    "padataset_mutated":False,
    "services_active":True,
    "boot_enablement_changed":False,
    "host_wide_lock_held":True,
    "receipt_protocol":"staged-link-dirfsync-v1",
    "local_task_acceptance":"PASS",
}
out.write_text(json.dumps(payload, indent=2, sort_keys=True)+"\n")
PY

sudo /usr/bin/python3 -I "$TXN_HELPER" commit-receipt \
  --source "$TMP_RECEIPT" \
  --destination "$RECEIPT" \
  --transaction-id "$TX_ID" \
  --authority-sha "$EXPECTED_AUTHORITY_SHA" \
  --execution-sha "$EXPECTED_EXEC_SHA"

COMMITTED=1
echo "WORKSPACE_SHELL_WORKSPACE_CONTROL_SNAPSHOT_REFRESH=PASS"
echo "TRANSACTION_ID=$TX_ID"
echo "AUTHORITY_SHA=$POST_AUTHORITY_SHA"
echo "EXECUTION_SHA=$POST_EXEC_SHA"
printf 'TASK_ID=%s\n' "${TASK_IDS[@]}"
echo "BACKUP=$BACKUP"
echo "RECEIPT=$RECEIPT"
