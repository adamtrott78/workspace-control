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
git -C "$SOURCE_ROOT" cat-file -e "$EXPECTED_SHA^{commit}"

TEST_SYNC_DIR="${WORKSPACE_CONTROL_FRONTDOOR_TEST_SYNC_DIR:-}"
if [[ -n "$TEST_SYNC_DIR" ]]; then
  [[ "${CI:-}" == "true" ]] || {
    echo "test synchronization hook is CI-only" >&2
    exit 1
  }
  install -d -m 0700 "$TEST_SYNC_DIR"
  : >"$TEST_SYNC_DIR/source-check-complete"
  for _ in {1..1000}; do
    [[ -e "$TEST_SYNC_DIR/continue" ]] && break
    sleep 0.01
  done
  [[ -e "$TEST_SYNC_DIR/continue" ]] || {
    echo "test synchronization hook timed out" >&2
    exit 1
  }
fi

SOURCE_STAGE="$(mktemp -d)"
STAGE="$(mktemp -d)"
NEXT=""
cleanup() {
  rm -rf "$SOURCE_STAGE" "$STAGE"
  if [[ -n "$NEXT" ]]; then
    sudo -n rm -rf "$NEXT" 2>/dev/null || true
  fi
}
trap cleanup EXIT

# Materialize authoritative source bytes from the immutable Git object tree,
# never from the mutable worktree checked above.
git -C "$SOURCE_ROOT" archive --format=tar "$EXPECTED_SHA" | tar -xf - -C "$SOURCE_STAGE"
echo "FRONTDOOR_TASK_SOURCE_MATERIALIZATION=PASS sha=$EXPECTED_SHA"

LEGACY_INVALID_POLICY="$SOURCE_STAGE/plugins/workspace-control-frontdoor-mcp/install/known_invalid_active_task_capsules.v1.json"
[[ -f "$LEGACY_INVALID_POLICY" && ! -L "$LEGACY_INVALID_POLICY" ]] || {
  echo "legacy-invalid policy missing or unsafe in exact commit: $LEGACY_INVALID_POLICY" >&2
  exit 1
}
BASELINE_SHA="$(python3 - "$LEGACY_INVALID_POLICY" <<'PY'
import json, re, sys
data = json.load(open(sys.argv[1]))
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

TASK_DIR="$SOURCE_STAGE/tasks/active"
[[ -d "$TASK_DIR" && ! -L "$TASK_DIR" ]] || {
  echo "active task directory missing or unsafe in exact commit: $TASK_DIR" >&2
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
  rel="${task_file#"$SOURCE_STAGE"/}"
  commit_blob="$(git -C "$SOURCE_ROOT" rev-parse "$EXPECTED_SHA:$rel")"
  staged_blob="$(git -C "$SOURCE_ROOT" hash-object "$task_file")"
  [[ "$commit_blob" == "$staged_blob" ]] || {
    echo "MATERIALIZED_BLOB_MISMATCH path=$rel commit=$commit_blob staged=$staged_blob" >&2
    exit 1
  }

  if python3 "$SOURCE_STAGE/scripts/workspace_control.py" task-validate --file "$task_file" >/dev/null; then
    ((valid_count += 1))
    continue
  fi

  if python3 - "$LEGACY_INVALID_POLICY" "$rel" "$commit_blob" <<'PY'
import json, sys
policy, rel, blob = sys.argv[1:4]
data = json.load(open(policy))
allowed = {item["path"]: item["blob_sha"] for item in data["capsules"]}
raise SystemExit(0 if allowed.get(rel) == blob else 1)
PY
  then
    ((legacy_invalid_count += 1))
    echo "FRONTDOOR_TASK_CAPSULE_LEGACY_INVALID_ALLOWED path=$rel blob=$commit_blob"
    continue
  fi

  echo "FRONTDOOR_TASK_CAPSULE_INVALID_UNAPPROVED path=$rel blob=$commit_blob" >&2
  python3 "$SOURCE_STAGE/scripts/workspace_control.py" task-validate --file "$task_file" >&2 || true
  exit 1
done
echo "FRONTDOOR_TASK_CAPSULE_VALIDATION=PASS total=${#TASK_FILES[@]} valid=$valid_count legacy_invalid=$legacy_invalid_count"

install -d -m 0755 "$STAGE/tasks/active"
for task_file in "${TASK_FILES[@]}"; do
  install -m 0644 "$task_file" "$STAGE/tasks/active/$(basename "$task_file")"
done
printf '%s\n' "$EXPECTED_SHA" >"$STAGE/SOURCE_SHA"

compute_snapshot_manifest() {
  local root="$1"
  local expected_sha="$2"
  python3 - "$root" "$expected_sha" <<'PY'
import hashlib
import os
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
expected_sha = sys.argv[2]
if root.is_symlink() or not root.is_dir():
    raise SystemExit("snapshot root is not a real directory")
source = root / "SOURCE_SHA"
tasks = root / "tasks"
active = tasks / "active"
for p in (source, tasks, active):
    if p.is_symlink():
        raise SystemExit(f"symlink rejected: {p}")
if not source.is_file() or source.read_text().strip() != expected_sha:
    raise SystemExit("SOURCE_SHA mismatch")
if not tasks.is_dir() or not active.is_dir():
    raise SystemExit("task directory structure missing")

allowed_dirs = {root, tasks, active}
allowed_files = {source, root / "MANIFEST_SHA256"}
task_files = []
for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
    dp = pathlib.Path(dirpath)
    if dp not in allowed_dirs:
        raise SystemExit(f"unexpected directory: {dp.relative_to(root)}")
    for name in dirnames:
        p = dp / name
        if p.is_symlink():
            raise SystemExit(f"symlink directory rejected: {p.relative_to(root)}")
        if p not in allowed_dirs:
            raise SystemExit(f"unexpected directory: {p.relative_to(root)}")
    for name in filenames:
        p = dp / name
        if p.is_symlink():
            raise SystemExit(f"symlink file rejected: {p.relative_to(root)}")
        if dp == active and re.fullmatch(r"[^/]+\.json", name):
            task_files.append(p)
            continue
        if p not in allowed_files:
            raise SystemExit(f"unexpected file: {p.relative_to(root)}")
if not task_files:
    raise SystemExit("no active task capsules in snapshot")
records = []
for path in sorted(task_files):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    records.append(f"{path.relative_to(root).as_posix()} {digest}\n")
print(hashlib.sha256("".join(records).encode()).hexdigest())
PY
}

# MANIFEST_SHA256 is derived from actual staged task bytes and is not itself
# part of the manifest payload.
STAGED_MANIFEST="$(compute_snapshot_manifest "$STAGE" "$EXPECTED_SHA")"
printf '%s\n' "$STAGED_MANIFEST" >"$STAGE/MANIFEST_SHA256"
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
  existing_sha="$(sudo cat "$SNAPSHOT/SOURCE_SHA" 2>/dev/null || true)"
  stored_manifest="$(sudo cat "$SNAPSHOT/MANIFEST_SHA256" 2>/dev/null || true)"
  actual_manifest="$(sudo python3 - "$SNAPSHOT" "$EXPECTED_SHA" <<'PY'
import hashlib
import os
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
expected_sha = sys.argv[2]
if root.is_symlink() or not root.is_dir():
    raise SystemExit(2)
source = root / "SOURCE_SHA"
manifest = root / "MANIFEST_SHA256"
tasks = root / "tasks"
active = tasks / "active"
for p in (source, manifest, tasks, active):
    if p.is_symlink():
        raise SystemExit(3)
if not source.is_file() or source.read_text().strip() != expected_sha:
    raise SystemExit(4)
if not manifest.is_file() or not tasks.is_dir() or not active.is_dir():
    raise SystemExit(5)
allowed_dirs = {root, tasks, active}
allowed_files = {source, manifest}
task_files = []
for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
    dp = pathlib.Path(dirpath)
    if dp not in allowed_dirs:
        raise SystemExit(6)
    for name in dirnames:
        p = dp / name
        if p.is_symlink() or p not in allowed_dirs:
            raise SystemExit(7)
    for name in filenames:
        p = dp / name
        if p.is_symlink():
            raise SystemExit(8)
        if dp == active and re.fullmatch(r"[^/]+\.json", name):
            task_files.append(p)
            continue
        if p not in allowed_files:
            raise SystemExit(9)
if not task_files:
    raise SystemExit(10)
records = []
for path in sorted(task_files):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    records.append(f"{path.relative_to(root).as_posix()} {digest}\n")
print(hashlib.sha256("".join(records).encode()).hexdigest())
PY
)" || {
    echo "EXISTING_SNAPSHOT_CONTENT_INVALID path=$SNAPSHOT" >&2
    exit 1
  }
  [[ "$existing_sha" == "$EXPECTED_SHA" &&
      "$stored_manifest" == "$STAGED_MANIFEST" &&
      "$actual_manifest" == "$STAGED_MANIFEST" ]] || {
    echo "EXISTING_SNAPSHOT_MISMATCH path=$SNAPSHOT stored=$stored_manifest actual=$actual_manifest expected=$STAGED_MANIFEST" >&2
    exit 1
  }
  echo "FRONTDOOR_EXISTING_SNAPSHOT_VERIFICATION=PASS sha=$EXPECTED_SHA"
else
  NEXT="$STATE_BASE/snapshots/.$EXPECTED_SHA.tmp.$$"
  sudo test ! -e "$NEXT"
  sudo install -d -m 0755 -o root -g root "$NEXT"
  sudo cp -a "$STAGE/." "$NEXT/"
  sudo chown -R root:root "$NEXT"
  sudo find "$NEXT" -type d -exec chmod 0755 {} +
  sudo find "$NEXT" -type f -exec chmod 0644 {} +

  # Make the unpublished snapshot crash-durable before rename: fsync every
  # file, then directories bottom-up. Only then publish and fsync the parent.
  sudo python3 - "$NEXT" <<'PY'
import os
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
files = sorted(p for p in root.rglob("*") if p.is_file() and not p.is_symlink())
dirs = sorted(
    (p for p in root.rglob("*") if p.is_dir() and not p.is_symlink()),
    key=lambda p: len(p.parts),
    reverse=True,
)
for path in files:
    fd = os.open(path, os.O_RDWR)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
for path in dirs + [root]:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
PY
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
resolved="$(sudo readlink -f "$STATE_BASE/current")"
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
