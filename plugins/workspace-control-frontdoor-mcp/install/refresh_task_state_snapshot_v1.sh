#!/usr/bin/env bash
set -Eeuo pipefail

if [[ ${EUID} -eq 0 ]]; then
  echo "Run this refresh operator as the normal operator user; it invokes sudo only for root-owned activation." >&2
  exit 1
fi

SOURCE_ROOT="${1:-}"
EXPECTED_SHA="${2:-}"
MODE="${3:-live}"
STATE_BASE="${WORKSPACE_CONTROL_FRONTDOOR_TASK_STATE_BASE:-/var/lib/workspace-control-frontdoor/task-state}"
LOCK_BASE="${WORKSPACE_CONTROL_FRONTDOOR_LOCK_BASE:-/run/lock/workspace-control-frontdoor}"

[[ -n "$SOURCE_ROOT" && -n "$EXPECTED_SHA" ]] || {
  echo "usage: $0 <workspace-control-source-root> <expected-sha> [live|bootstrap]" >&2
  exit 2
}
[[ "$EXPECTED_SHA" =~ ^[0-9a-f]{40}$ ]] || {
  echo "expected SHA must be exactly 40 lowercase hex characters" >&2
  exit 2
}
[[ "$MODE" == "live" || "$MODE" == "bootstrap" ]] || {
  echo "mode must be live or bootstrap" >&2
  exit 2
}

SOURCE_ROOT="$(git -C "$SOURCE_ROOT" rev-parse --show-toplevel)"
ACTUAL_SHA="$(git -C "$SOURCE_ROOT" rev-parse HEAD)"
[[ "$ACTUAL_SHA" == "$EXPECTED_SHA" ]] || {
  echo "SOURCE_SHA_MISMATCH expected=$EXPECTED_SHA actual=$ACTUAL_SHA" >&2
  exit 1
}
git -C "$SOURCE_ROOT" diff --quiet
git -C "$SOURCE_ROOT" diff --cached --quiet

TASK_DIR="$SOURCE_ROOT/tasks/active"
[[ -d "$TASK_DIR" ]] || {
  echo "active task directory missing: $TASK_DIR" >&2
  exit 1
}
mapfile -t TASK_FILES < <(find "$TASK_DIR" -maxdepth 1 -type f -name '*.json' -print | LC_ALL=C sort)
(( ${#TASK_FILES[@]} > 0 )) || {
  echo "no active task capsules found" >&2
  exit 1
}

for task_file in "${TASK_FILES[@]}"; do
  rel="${task_file#"$SOURCE_ROOT"/}"
  git -C "$SOURCE_ROOT" ls-files --error-unmatch "$rel" >/dev/null
  python3 "$SOURCE_ROOT/scripts/workspace_control.py" task-validate --file "$task_file" >/dev/null
done
echo "FRONTDOOR_TASK_CAPSULE_VALIDATION=PASS count=${#TASK_FILES[@]}"

STAGE="$(mktemp -d)"
cleanup() {
  rm -rf "$STAGE"
}
trap cleanup EXIT
install -d -m 0755 "$STAGE/tasks/active"
for task_file in "${TASK_FILES[@]}"; do
  [[ ! -L "$task_file" ]] || {
    echo "symlinked active task capsule rejected: $task_file" >&2
    exit 1
  }
  install -m 0644 "$task_file" "$STAGE/tasks/active/$(basename "$task_file")"
done
printf '%s\n' "$EXPECTED_SHA" >"$STAGE/SOURCE_SHA"
python3 - "$STAGE" <<'PY'
import hashlib
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
records = []
for path in sorted((root / "tasks" / "active").glob("*.json")):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    records.append(f"{path.relative_to(root).as_posix()} {digest}\n")
payload = "".join(records).encode()
(root / "MANIFEST_SHA256").write_text(hashlib.sha256(payload).hexdigest() + "\n")
PY

RUN_GROUP="$(id -gn)"
sudo install -d -m 0775 -o root -g "$RUN_GROUP" "$LOCK_BASE"
exec 9>"$LOCK_BASE/task-state-refresh.lock"
flock -x 9

sudo install -d -m 0755 -o root -g root "$STATE_BASE" "$STATE_BASE/snapshots"
SNAPSHOT="$STATE_BASE/snapshots/$EXPECTED_SHA"
if sudo test -e "$SNAPSHOT"; then
  existing_sha="$(sudo cat "$SNAPSHOT/SOURCE_SHA")"
  existing_manifest="$(sudo cat "$SNAPSHOT/MANIFEST_SHA256")"
  staged_manifest="$(cat "$STAGE/MANIFEST_SHA256")"
  [[ "$existing_sha" == "$EXPECTED_SHA" && "$existing_manifest" == "$staged_manifest" ]] || {
    echo "EXISTING_SNAPSHOT_MISMATCH path=$SNAPSHOT" >&2
    exit 1
  }
else
  NEXT="$STATE_BASE/snapshots/.$EXPECTED_SHA.tmp.$$"
  sudo test ! -e "$NEXT"
  sudo install -d -m 0755 -o root -g root "$NEXT"
  sudo cp -a "$STAGE/." "$NEXT/"
  sudo chown -R root:root "$NEXT"
  sudo find "$NEXT" -type d -exec chmod 0755 {} +
  sudo find "$NEXT" -type f -exec chmod 0644 {} +
  sudo mv "$NEXT" "$SNAPSHOT"
  sudo python3 - "$STATE_BASE/snapshots" <<'PY'
import os, sys
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
PY
fi

OLD_TARGET="$(sudo readlink "$STATE_BASE/current" 2>/dev/null || true)"
activate() {
  local target="$1"
  local tmp="$STATE_BASE/.current.$$"
  sudo rm -f "$tmp"
  sudo ln -s "$target" "$tmp"
  sudo mv -Tf "$tmp" "$STATE_BASE/current"
  sudo python3 - "$STATE_BASE" <<'PY'
import os, sys
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
PY
}

rollback() {
  if [[ -n "$OLD_TARGET" ]]; then
    activate "$OLD_TARGET"
  else
    sudo rm -f "$STATE_BASE/current"
    sudo python3 - "$STATE_BASE" <<'PY'
import os, sys
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
PY
  fi
}

activate "snapshots/$EXPECTED_SHA"
resolved="$(readlink -f "$STATE_BASE/current")"
[[ "$resolved" == "$SNAPSHOT" ]] || {
  rollback
  echo "TASK_STATE_POINTER_MISMATCH expected=$SNAPSHOT actual=$resolved" >&2
  exit 1
}

if id -u wc-frontdoor-mcp >/dev/null 2>&1; then
  visible="$(sudo -u wc-frontdoor-mcp cat "$STATE_BASE/current/SOURCE_SHA")"
  [[ "$visible" == "$EXPECTED_SHA" ]] || {
    rollback
    echo "TASK_STATE_SERVICE_VISIBILITY_FAILED" >&2
    exit 1
  }
fi

if [[ "$MODE" == "live" ]]; then
  ok=0
  for _ in {1..30}; do
    health="$(curl -fsS http://127.0.0.1:8798/healthz 2>/dev/null || true)"
    if python3 - "$health" "$EXPECTED_SHA" <<'PY'
import json, sys
try:
    data = json.loads(sys.argv[1])
except Exception:
    raise SystemExit(1)
raise SystemExit(0 if data.get("ok") is True and data.get("task_state_sha") == sys.argv[2] else 1)
PY
    then
      ok=1
      break
    fi
    sleep 0.2
  done
  if [[ "$ok" != 1 ]]; then
    rollback
    echo "TASK_STATE_LIVE_VERIFICATION_FAILED expected_sha=$EXPECTED_SHA" >&2
    exit 1
  fi
fi

echo "FRONTDOOR_TASK_STATE_SHA=$EXPECTED_SHA"
echo "FRONTDOOR_TASK_STATE_SNAPSHOT=$SNAPSHOT"
if [[ "$MODE" == "bootstrap" ]]; then
  echo "FRONTDOOR_TASK_STATE_BOOTSTRAP=PASS"
else
  echo "FRONTDOOR_TASK_STATE_REFRESH=PASS"
fi
