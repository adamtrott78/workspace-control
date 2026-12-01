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

LEGACY_INVALID_POLICY="${WORKSPACE_CONTROL_FRONTDOOR_LEGACY_INVALID_POLICY:-$SOURCE_ROOT/plugins/workspace-control-frontdoor-mcp/install/known_invalid_active_task_capsules.v1.json}"
[[ -f "$LEGACY_INVALID_POLICY" && ! -L "$LEGACY_INVALID_POLICY" ]] || {
  echo "legacy-invalid policy missing or unsafe: $LEGACY_INVALID_POLICY" >&2
  exit 1
}
policy_rel="${LEGACY_INVALID_POLICY#"$SOURCE_ROOT"/}"
git -C "$SOURCE_ROOT" ls-files --error-unmatch "$policy_rel" >/dev/null
BASELINE_SHA="$(python3 - "$LEGACY_INVALID_POLICY" <<'PY'
import json, re, sys
p = sys.argv[1]
data = json.load(open(p))
assert data.get("schema_version") == 1
assert data.get("policy_id") == "FRONTDOOR_TASK_STATE_LEGACY_INVALID_ACTIVE_V1"
baseline = data.get("baseline_sha")
assert isinstance(baseline, str) and re.fullmatch(r"[0-9a-f]{40}", baseline)
capsules = data.get("capsules")
assert isinstance(capsules, list)
seen = set()
for item in capsules:
    assert set(item) == {"path", "blob_sha"}
    path = item["path"]
    blob = item["blob_sha"]
    assert isinstance(path, str) and path.startswith("tasks/active/") and path.endswith(".json")
    assert path not in seen
    seen.add(path)
    assert isinstance(blob, str) and re.fullmatch(r"[0-9a-f]{40}", blob)
print(baseline)
PY
)"
git -C "$SOURCE_ROOT" cat-file -e "$BASELINE_SHA^{commit}"
git -C "$SOURCE_ROOT" merge-base --is-ancestor "$BASELINE_SHA" "$EXPECTED_SHA" || {
  echo "LEGACY_POLICY_BASELINE_NOT_ANCESTOR baseline=$BASELINE_SHA expected=$EXPECTED_SHA" >&2
  exit 1
}

TASK_DIR="$SOURCE_ROOT/tasks/active"
[[ -d "$TASK_DIR" ]] || {
  echo "active task directory missing: $TASK_DIR" >&2
  exit 1
}
if find "$TASK_DIR" -maxdepth 1 -type l -name '*.json' -print -quit | grep -q .; then
  echo "symlinked active task capsule rejected under $TASK_DIR" >&2
  exit 1
fi
mapfile -t TASK_FILES < <(find "$TASK_DIR" -maxdepth 1 -type f -name '*.json' -print | LC_ALL=C sort)
(( ${#TASK_FILES[@]} > 0 )) || {
  echo "no active task capsules found" >&2
  exit 1
}

valid_count=0
legacy_invalid_count=0
for task_file in "${TASK_FILES[@]}"; do
  rel="${task_file#"$SOURCE_ROOT"/}"
  git -C "$SOURCE_ROOT" ls-files --error-unmatch "$rel" >/dev/null
  if python3 "$SOURCE_ROOT/scripts/workspace_control.py" task-validate --file "$task_file" >/dev/null; then
    ((valid_count += 1))
    continue
  fi

  blob="$(git -C "$SOURCE_ROOT" hash-object "$task_file")"
  if python3 - "$LEGACY_INVALID_POLICY" "$rel" "$blob" <<'PY'
import json, sys
policy, rel, blob = sys.argv[1:4]
data = json.load(open(policy))
allowed = {
    item["path"]: item["blob_sha"]
    for item in data["capsules"]
}
raise SystemExit(0 if allowed.get(rel) == blob else 1)
PY
  then
    ((legacy_invalid_count += 1))
    echo "FRONTDOOR_TASK_CAPSULE_LEGACY_INVALID_ALLOWED path=$rel blob=$blob"
    continue
  fi

  echo "FRONTDOOR_TASK_CAPSULE_INVALID_UNAPPROVED path=$rel blob=$blob" >&2
  python3 "$SOURCE_ROOT/scripts/workspace_control.py" task-validate --file "$task_file" >&2 || true
  exit 1
done
echo "FRONTDOOR_TASK_CAPSULE_VALIDATION=PASS total=${#TASK_FILES[@]} valid=$valid_count legacy_invalid=$legacy_invalid_count"

STAGE="$(mktemp -d)"
NEXT=""
cleanup() {
  rm -rf "$STAGE"
  if [[ -n "$NEXT" ]]; then
    sudo -n rm -rf "$NEXT" 2>/dev/null || true
  fi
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
if sudo test -L "$SNAPSHOT"; then
  echo "SNAPSHOT_SYMLINK_REJECTED path=$SNAPSHOT" >&2
  exit 1
fi
if sudo test -e "$SNAPSHOT"; then
  sudo test -d "$SNAPSHOT" || {
    echo "EXISTING_SNAPSHOT_NOT_DIRECTORY path=$SNAPSHOT" >&2
    exit 1
  }
  sudo test -f "$SNAPSHOT/SOURCE_SHA" && sudo test ! -L "$SNAPSHOT/SOURCE_SHA" || {
    echo "EXISTING_SNAPSHOT_SOURCE_ID_INVALID path=$SNAPSHOT/SOURCE_SHA" >&2
    exit 1
  }
  sudo test -f "$SNAPSHOT/MANIFEST_SHA256" && sudo test ! -L "$SNAPSHOT/MANIFEST_SHA256" || {
    echo "EXISTING_SNAPSHOT_MANIFEST_INVALID path=$SNAPSHOT/MANIFEST_SHA256" >&2
    exit 1
  }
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
  NEXT=""
  sudo python3 - "$STATE_BASE/snapshots" <<'PY'
import os, sys
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
PY
fi

CURRENT="$STATE_BASE/current"
OLD_TARGET=""
if sudo test -e "$CURRENT" || sudo test -L "$CURRENT"; then
  sudo test -L "$CURRENT" || {
    echo "CURRENT_POINTER_NOT_SYMLINK path=$CURRENT" >&2
    exit 1
  }
  OLD_TARGET="$(sudo readlink "$CURRENT")"
  [[ "$OLD_TARGET" =~ ^snapshots/[0-9a-f]{40}$ ]] || {
    echo "CURRENT_POINTER_TARGET_INVALID target=$OLD_TARGET" >&2
    exit 1
  }
  old_resolved="$(sudo readlink -f "$CURRENT")"
  [[ "$old_resolved" == "$STATE_BASE"/snapshots/* ]] || {
    echo "CURRENT_POINTER_ESCAPES_STATE_ROOT resolved=$old_resolved" >&2
    exit 1
  }
fi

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
