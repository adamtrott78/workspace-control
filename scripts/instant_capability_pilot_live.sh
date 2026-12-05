#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

EXPECTED_SHA="${1:-}"
[[ "$EXPECTED_SHA" =~ ^[0-9a-f]{40}$ ]] || {
  echo "usage: $0 <exact-workspace-control-sha>" >&2
  exit 2
}

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_ROOT="$(git -C "$SCRIPT_DIR/.." rev-parse --show-toplevel)"
ACTUAL_SHA="$(git -C "$SOURCE_ROOT" rev-parse HEAD)"
[[ "$ACTUAL_SHA" == "$EXPECTED_SHA" ]] || {
  echo "PILOT_SOURCE_SHA_MISMATCH expected=$EXPECTED_SHA actual=$ACTUAL_SHA" >&2
  exit 1
}
git -C "$SOURCE_ROOT" diff --quiet
git -C "$SOURCE_ROOT" diff --cached --quiet
[[ -z "$(git -C "$SOURCE_ROOT" status --porcelain=v1 --untracked-files=all)" ]] || {
  echo "PILOT_SOURCE_DIRTY" >&2
  exit 1
}

SOURCE_TREE="$(git -C "$SOURCE_ROOT" rev-parse 'HEAD^{tree}')"
FRONTEND_BLOB="$(git -C "$SOURCE_ROOT" rev-parse "$EXPECTED_SHA:operator-bridge/tools/workspace-operator-dev.ps1")"
[[ "$FRONTEND_BLOB" == "c3b8213a83e36da760ec8bec839081af4246f384" ]] || {
  echo "PILOT_FRONTEND_NOT_ACCEPTED_SUCCESSOR:$FRONTEND_BLOB" >&2
  exit 1
}

STATE_KEY="instant-capability-pilot-v1"
PG_PORT="55437"
DBNAME="workspace_semantic_dec1_instant_v0"
DSN="postgresql://127.0.0.1:${PG_PORT}/${DBNAME}"
PG_BINDIR="/opt/workspace-ci/postgresql/postgresql-14.24-pgvector-0.8.6/bin"
PY="${HOME}/.local/state/workspace-semantic-execution/dec2-accepted-successor-43b52a791dd0/venv/bin/python"
BRIDGE_PORT="8766"
TAILSCALE_HOST="gokhan-lambda-vector.tailca6171.ts.net"
PILOT_PATH="/instant-pilot/operator-bridge/v1"
PILOT_BASE="https://${TAILSCALE_HOST}/instant-pilot"
ACCEPTED_STATUS="https://${TAILSCALE_HOST}/operator-bridge/v1/status"
PILOT_STATUS="https://${TAILSCALE_HOST}${PILOT_PATH}/status"
CANDIDATE_REPOSITORY="adamtrott78/workspace-control"
CANDIDATE_REF="refs/heads/worker-result-candidates-v1"
PADATASET_SHA="e19d7c535fd825d268f3a43c24ad4ca0d526689e"
SHORT="${EXPECTED_SHA:0:12}"
EVIDENCE_ROOT="${HOME}/.local/state/workspace-semantic-execution/instant-capability-pilot-${SHORT}"
BACKEND_LOG="${EVIDENCE_ROOT}/backend.log"
STATUS_LOG="${EVIDENCE_ROOT}/status-final.json"
ROUTE_ADDED=0
BACKEND_PID=""
EXPECTED_LOGIN=""
REPLACED=0

mkdir -p "$EVIDENCE_ROOT"

cleanup() {
  local rc=$?
  set +e
  if [[ "$ROUTE_ADDED" == "1" ]]; then
    tailscale serve --yes --https=443 --set-path="$PILOT_PATH" off >/dev/null 2>&1
  fi
  if [[ -n "$BACKEND_PID" ]]; then
    kill "$BACKEND_PID" >/dev/null 2>&1
    wait "$BACKEND_PID" >/dev/null 2>&1
  fi
  tailscale serve status > "$EVIDENCE_ROOT/tailscale-serve-after.txt" 2>&1 || true
  if grep -Fq '127.0.0.1:8888' "$EVIDENCE_ROOT/tailscale-serve-after.txt" &&
     curl -fsS --max-time 3 "$ACCEPTED_STATUS" >/dev/null 2>&1; then
    echo "INSTANT_CAPABILITY_PILOT_ACCEPTED_RUNTIME_PRESERVED=PASS"
  else
    echo "INSTANT_CAPABILITY_PILOT_ACCEPTED_RUNTIME_PRESERVED=FAIL" >&2
    [[ "$rc" -ne 0 ]] || rc=1
  fi
  exit "$rc"
}
trap cleanup EXIT INT TERM

[[ -x "$PG_BINDIR/pg_isready" ]] || {
  echo "PILOT_PINNED_POSTGRES_MISSING" >&2
  exit 1
}
systemctl is-active --quiet workspace-semantic-dec2-postgres.service || {
  echo "PILOT_ACCEPTED_POSTGRES_NOT_ACTIVE" >&2
  exit 1
}
systemctl is-active --quiet workspace-semantic-dec2-instant-v0.service || {
  echo "PILOT_ACCEPTED_BACKEND_NOT_ACTIVE" >&2
  exit 1
}
"$PG_BINDIR/pg_isready" -h 127.0.0.1 -p "$PG_PORT" -d "$DBNAME" >/dev/null || {
  echo "PILOT_POSTGRES_NOT_READY" >&2
  exit 1
}
[[ -x "$PY" ]] || {
  echo "PILOT_ACCEPTED_VENV_MISSING:$PY" >&2
  exit 1
}
[[ "$(
  "$PY" - <<'PY'
import psycopg
print(psycopg.__version__)
PY
)" == "3.3.9" ]] || {
  echo "PILOT_PSYCO_PG_VERSION_MISMATCH" >&2
  exit 1
}

tailscale status --json > "$EVIDENCE_ROOT/tailscale-status-before.json"
SELF_DNS="$(
  python3 - "$EVIDENCE_ROOT/tailscale-status-before.json" <<'PY'
import json,sys
data=json.load(open(sys.argv[1],encoding="utf-8"))
print((data.get("Self",{}).get("DNSName") or "").rstrip("."))
PY
)"
[[ "$SELF_DNS" == "$TAILSCALE_HOST" ]] || {
  echo "PILOT_TAILSCALE_HOST_MISMATCH:$SELF_DNS" >&2
  exit 1
}

tailscale serve status > "$EVIDENCE_ROOT/tailscale-serve-before.txt" 2>&1 || true
tailscale funnel status > "$EVIDENCE_ROOT/tailscale-funnel-before.txt" 2>&1 || true
grep -Fq '127.0.0.1:8888' "$EVIDENCE_ROOT/tailscale-serve-before.txt" || {
  echo "PILOT_JUPYTER_ROUTE_MISSING" >&2
  exit 1
}
if grep -Fq "$PILOT_PATH" "$EVIDENCE_ROOT/tailscale-serve-before.txt"; then
  echo "PILOT_ROUTE_ALREADY_PRESENT" >&2
  exit 1
fi
if grep -qi 'Available on the internet' "$EVIDENCE_ROOT/tailscale-funnel-before.txt"; then
  echo "PILOT_FUNNEL_ACTIVE" >&2
  exit 1
fi

EXPECTED_LOGIN="${WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN:-}"
if [[ -z "$EXPECTED_LOGIN" ]]; then
  mapfile -t OPERATOR_LOGINS < <(
    python3 - "$EVIDENCE_ROOT/tailscale-status-before.json" <<'PY'
import json,sys
data=json.load(open(sys.argv[1],encoding="utf-8"))
users=data.get("User") or {}
logins=set()
for peer in (data.get("Peer") or {}).values():
    if not peer.get("Online") or str(peer.get("OS","")).lower() != "windows":
        continue
    uid=str(peer.get("UserID",""))
    user=users.get(uid) or users.get(peer.get("UserID")) or {}
    login=user.get("LoginName") or user.get("Login") or ""
    if login:
        logins.add(login)
for login in sorted(logins):
    print(login)
PY
  )
  [[ "${#OPERATOR_LOGINS[@]}" -eq 1 ]] || {
    printf 'PILOT_WINDOWS_TAILSCALE_LOGIN_CANDIDATES=%s\n' "${OPERATOR_LOGINS[*]:-NONE}" >&2
    exit 1
  }
  EXPECTED_LOGIN="${OPERATOR_LOGINS[0]}"
fi
[[ -n "$EXPECTED_LOGIN" ]] || {
  echo "PILOT_OPERATOR_LOGIN_EMPTY" >&2
  exit 1
}

curl -fsS --max-time 3 "$ACCEPTED_STATUS" > "$EVIDENCE_ROOT/accepted-status-before.json" || {
  echo "PILOT_ACCEPTED_REMOTE_STATUS_UNAVAILABLE" >&2
  exit 1
}

if curl -fsS --max-time 1 -H "Tailscale-User-Login: $EXPECTED_LOGIN"   "http://127.0.0.1:${BRIDGE_PORT}/operator-bridge/v1/status" >/dev/null 2>&1; then
  echo "PILOT_PORT_ALREADY_IN_USE:$BRIDGE_PORT" >&2
  exit 1
fi

env   PYTHONPATH="$SOURCE_ROOT/semantic-execution/src"   SEMANTIC_EXECUTION_POSTGRES_DSN="$DSN"   "$PY" - <<'PY'
import os,sys
from workspace_semantic_execution.capability_pilot import _runtime
from workspace_semantic_execution.ports import StateNotInitialized
runtime=_runtime(os.environ["SEMANTIC_EXECUTION_POSTGRES_DSN"])
try:
    runtime.snapshot()
except StateNotInitialized:
    print("INSTANT_CAPABILITY_PILOT_STATE_FRESH=PASS")
    raise SystemExit(0)
print("PILOT_STATE_ALREADY_INITIALIZED", file=sys.stderr)
raise SystemExit(1)
PY

env   PYTHONPATH="$SOURCE_ROOT/semantic-execution/src"   PILOT_CANDIDATE_REPOSITORY="$CANDIDATE_REPOSITORY"   PILOT_CANDIDATE_REF="$CANDIDATE_REF"   "$PY" - <<'PY'
import os,sys
from workspace_semantic_execution.adapters.git_candidate_reader import (
    GitCliCandidateReader, GitCliCandidateReaderConfig,
)
from workspace_semantic_execution.adapters.github_candidate import GitHubCandidateError
repo=os.environ["PILOT_CANDIDATE_REPOSITORY"]
ref=os.environ["PILOT_CANDIDATE_REF"]
reader=GitCliCandidateReader(GitCliCandidateReaderConfig(
    allowed_repositories=frozenset({repo}),
    git_path="/usr/bin/git",
))
head=reader.resolve_ref_head(repository=repo,ref=ref)
if head is None:
    print("PILOT_CANDIDATE_REF_MISSING",file=sys.stderr)
    raise SystemExit(1)
paths=(
    "worker-results/candidates/instant-capability-pilot-ar06-g0.json",
    "worker-results/candidates/instant-capability-pilot-ar07-g0.json",
    "worker-results/candidates/instant-capability-pilot-ar07-g1.json",
    "worker-results/candidates/instant-capability-pilot-synthesis-g0.json",
)
for path in paths:
    try:
        reader.read_exact(repository=repo,ref=ref,path=path,commit_sha=head)
    except GitHubCandidateError as exc:
        if str(exc) == "candidate_path_not_found":
            continue
        raise
    print(f"PILOT_CANDIDATE_PATH_ALREADY_EXISTS:{path}",file=sys.stderr)
    raise SystemExit(1)
print(f"INSTANT_CAPABILITY_PILOT_CANDIDATE_BASELINE={head}")
print("INSTANT_CAPABILITY_PILOT_CANDIDATE_PATHS_ABSENT=PASS")
PY

echo "INSTANT_CAPABILITY_PILOT_SOURCE_SHA=$EXPECTED_SHA"
echo "INSTANT_CAPABILITY_PILOT_SOURCE_TREE=$SOURCE_TREE"
echo "INSTANT_CAPABILITY_PILOT_FRONTEND_BLOB=$FRONTEND_BLOB"
echo "INSTANT_CAPABILITY_PILOT_PADATASET_SHA=$PADATASET_SHA"
echo "INSTANT_CAPABILITY_PILOT_PREFLIGHT=PASS"

env   PYTHONPATH="$SOURCE_ROOT/semantic-execution/src"   SEMANTIC_EXECUTION_POSTGRES_DSN="$DSN"   SEMANTIC_EXECUTION_STATE_KEY="$STATE_KEY"   WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN="$EXPECTED_LOGIN"   WORKSPACE_OPERATOR_BRIDGE_PORT="$BRIDGE_PORT"   "$PY" -m workspace_semantic_execution.capability_pilot serve   >> "$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!

local_status() {
  curl -fsS --max-time 2     -H "Tailscale-User-Login: $EXPECTED_LOGIN"     "http://127.0.0.1:${BRIDGE_PORT}/operator-bridge/v1/status"
}

for _ in $(seq 1 100); do
  if local_status > "$EVIDENCE_ROOT/local-status-ready.json" 2>/dev/null; then
    if python3 - "$EVIDENCE_ROOT/local-status-ready.json" <<'PY'
import json,sys
data=json.load(open(sys.argv[1],encoding="utf-8"))
raise SystemExit(0 if data.get("readyManualCycles",0) >= 1 else 1)
PY
    then
      break
    fi
  fi
  sleep 0.1
done
local_status > "$EVIDENCE_ROOT/local-status-ready.json" || {
  echo "PILOT_BACKEND_LOCAL_STATUS_UNAVAILABLE" >&2
  exit 1
}
grep -Fq 'INSTANT_CAPABILITY_PILOT_SERVICE=READY' "$BACKEND_LOG" || {
  echo "PILOT_BACKEND_READY_MARKER_MISSING" >&2
  exit 1
}

tailscale serve --yes --bg --https=443 --set-path="$PILOT_PATH"   "http://127.0.0.1:${BRIDGE_PORT}/operator-bridge/v1" >/dev/null
ROUTE_ADDED=1
tailscale serve status > "$EVIDENCE_ROOT/tailscale-serve-active.txt" 2>&1 || true
grep -Fq "$PILOT_PATH" "$EVIDENCE_ROOT/tailscale-serve-active.txt" || {
  echo "PILOT_ROUTE_NOT_VISIBLE" >&2
  exit 1
}
grep -Fq '127.0.0.1:8888' "$EVIDENCE_ROOT/tailscale-serve-active.txt" || {
  echo "PILOT_JUPYTER_ROUTE_LOST" >&2
  exit 1
}
curl -fsS --max-time 3 "$ACCEPTED_STATUS" >/dev/null || {
  echo "PILOT_ACCEPTED_ROUTE_LOST" >&2
  exit 1
}

for _ in $(seq 1 50); do
  if curl -fsS --max-time 3 "$PILOT_STATUS" > "$EVIDENCE_ROOT/remote-status-ready.json" 2>/dev/null; then
    break
  fi
  sleep 0.1
done
curl -fsS --max-time 3 "$PILOT_STATUS" > "$EVIDENCE_ROOT/remote-status-ready.json" || {
  echo "PILOT_REMOTE_STATUS_UNAVAILABLE" >&2
  exit 1
}

cat <<READY
============================================================
INSTANT_CAPABILITY_PILOT_REMOTE_READY=PASS
SOURCE=$EXPECTED_SHA
TREE=$SOURCE_TREE
PADATASET=$PADATASET_SHA
BACKEND_BASE=$PILOT_BASE

WINDOWS:
  $env:WORKSPACE_OPERATOR_BRIDGE_URL="$PILOT_BASE"
  wop-live $EXPECTED_SHA

After WOP_LIVE_ONLINE=PASS:
  Ctrl+Space -> Ctrl+V -> human Enter

Keep this Lambda terminal open. It will print each next pilot boundary.
============================================================
READY

pilot_status() {
  env     PYTHONPATH="$SOURCE_ROOT/semantic-execution/src"     SEMANTIC_EXECUTION_POSTGRES_DSN="$DSN"     "$PY" -m workspace_semantic_execution.capability_pilot status
}

AR06_READY_PRINTED=0
AR07_G0_READY_PRINTED=0
AR07_G1_READY_PRINTED=0
SYNTH_READY_PRINTED=0

for _ in $(seq 1 13500); do
  raw="$(pilot_status 2>/dev/null || true)"
  if [[ -z "$raw" ]]; then
    sleep 0.2
    continue
  fi
  IFS='|' read -r ar06_state ar06_gen ar07_state ar07_gen synth_state synth_gen g06 g070 g071 gsynth < <(
    python3 - "$raw" <<'PY'
import json,sys
data=json.loads(sys.argv[1])
p=data["processes"]
a=data["actions"]
print("|".join([
    p["instant-pilot-ar06"]["state"],
    str(p["instant-pilot-ar06"]["generation"]),
    p["instant-pilot-ar07"]["state"],
    str(p["instant-pilot-ar07"]["generation"]),
    p["instant-pilot-synthesis"]["state"],
    str(p["instant-pilot-synthesis"]["generation"]),
    a.get("action:instant-pilot-ar06:g0",""),
    a.get("action:instant-pilot-ar07:g0",""),
    a.get("action:instant-pilot-ar07:g1",""),
    a.get("action:instant-pilot-synthesis:g0",""),
]))
PY
  )

  if [[ "$AR06_READY_PRINTED" == "0" && -n "$g06" && "$g06" != "COMPLETED" ]]; then
    echo "INSTANT_CAPABILITY_PILOT_AR06_READY=PASS"
    echo "WINDOWS_NEXT=Ctrl+Space -> Ctrl+V -> human Enter"
    AR06_READY_PRINTED=1
  fi

  if [[ "$AR07_G0_READY_PRINTED" == "0" && -n "$g070" && "$g070" != "COMPLETED" && "$REPLACED" == "0" ]]; then
    echo "INSTANT_CAPABILITY_PILOT_AR07_G0_READY=PASS"
    echo "WINDOWS_NEXT=Ctrl+Space -> Ctrl+V -> human Enter"
    echo "NOTE=This first AR-07 worker will be deliberately fenced after local submission."
    AR07_G0_READY_PRINTED=1
  fi

  if [[ "$REPLACED" == "0" && "$g070" == "AWAITING_DURABLE_ACK" ]]; then
    env       PYTHONPATH="$SOURCE_ROOT/semantic-execution/src"       SEMANTIC_EXECUTION_POSTGRES_DSN="$DSN"       "$PY" -m workspace_semantic_execution.capability_pilot force-replace-ar07       > "$EVIDENCE_ROOT/forced-replacement.json"
    REPLACED=1
    echo "INSTANT_CAPABILITY_PILOT_AR07_FORCED_REPLACEMENT=PASS"
  fi

  if [[ "$AR07_G1_READY_PRINTED" == "0" && -n "$g071" && "$g071" != "COMPLETED" ]]; then
    echo "INSTANT_CAPABILITY_PILOT_AR07_G1_READY=PASS"
    echo "WINDOWS_NEXT=Ctrl+Space -> Ctrl+V -> human Enter"
    AR07_G1_READY_PRINTED=1
  fi

  if [[ "$SYNTH_READY_PRINTED" == "0" && -n "$gsynth" && "$gsynth" != "COMPLETED" ]]; then
    echo "INSTANT_CAPABILITY_PILOT_SYNTHESIS_READY=PASS"
    echo "WINDOWS_NEXT=Ctrl+Space -> Ctrl+V -> human Enter"
    SYNTH_READY_PRINTED=1
  fi

  if [[ "$synth_state" == "COMPLETED" ]]; then
    [[ "$ar06_state" == "COMPLETED" && "$ar06_gen" == "0" ]] || {
      echo "PILOT_AR06_FINAL_STATE_INVALID:$ar06_state:$ar06_gen" >&2
      exit 1
    }
    [[ "$ar07_state" == "COMPLETED" && "$ar07_gen" == "1" ]] || {
      echo "PILOT_AR07_FINAL_STATE_INVALID:$ar07_state:$ar07_gen" >&2
      exit 1
    }
    [[ "$synth_gen" == "0" && "$REPLACED" == "1" ]] || {
      echo "PILOT_REPLACEMENT_OR_SYNTH_GENERATION_INVALID" >&2
      exit 1
    }
    printf '%s\n' "$raw" > "$STATUS_LOG"
    echo "INSTANT_CAPABILITY_PILOT_DURABLE_COMPLETION=PASS"
    echo "INSTANT_CAPABILITY_PILOT_FORCED_REPLACEMENT=PASS"
    echo "INSTANT_CAPABILITY_PILOT_COMPLETE=PASS"
    cat "$STATUS_LOG"
    exit 0
  fi
  sleep 0.2
done

pilot_status > "$EVIDENCE_ROOT/status-timeout.json" 2>&1 || true
echo "PILOT_DURABLE_COMPLETION_TIMEOUT" >&2
exit 1
