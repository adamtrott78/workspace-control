#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

# Exact human-authorized activation binding.
SOURCE_SHA="4ff562913b5fbfccf6a2c61db43a94440ce70367"
SOURCE_TREE="233530446761a81dfb072c541ae9d0607c3a9a86"
FRONTEND_BLOB="ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a"
CANDIDATE_BASELINE="dfe79d8e2189a2936a3eb630a3e8dd554a0055f4"
REPO="adamtrott78/workspace-control"
REMOTE="https://github.com/${REPO}.git"
CANDIDATE_REF="refs/heads/worker-result-candidates-v1"
CANDIDATE_PATH="worker-results/candidates/instant-v0-smoke.json"
STATE_KEY="dec1-instant-v0"
BRIDGE_PORT="8765"
PG_PORT="55437"
TAILSCALE_HOST="gokhan-lambda-vector.tailca6171.ts.net"
TAILSCALE_PATH="/operator-bridge/v1"
PG_UNIT="workspace-semantic-dec2-postgres.service"
BACKEND_UNIT="workspace-semantic-dec2-instant-v0.service"
SHORT="${SOURCE_SHA:0:12}"

STATE_ROOT="${HOME}/.local/state/workspace-semantic-execution/dec2-accepted-successor-${SHORT}"
SOURCE_ROOT="${STATE_ROOT}/source"
EVIDENCE_ROOT="${STATE_ROOT}/evidence"
VENV="${STATE_ROOT}/venv"
PGDATA="${STATE_ROOT}/postgres-data"
PGSOCK="${HOME}/.local/state/wse-pg-${PG_PORT}"
PGLOG="${EVIDENCE_ROOT}/postgres.log"
BACKEND_LOG="${EVIDENCE_ROOT}/backend.log"
BACKEND_ENV="${STATE_ROOT}/backend.env"
LOG="${EVIDENCE_ROOT}/activation.log"

ATTEMPT_STARTED=0
ROUTE_ADDED=0
TEMP_PG_STARTED=0
TEMP_BACKEND_PID=""
SYSTEMD_INSTALLED=0
COMMITTED=0
PG_BINDIR=""
PY=""
DSN=""
EXPECTED_LOGIN=""

mkdir -p "$EVIDENCE_ROOT"
exec > >(tee -a "$LOG") 2>&1

stamp() { date -u +'%Y-%m-%dT%H:%M:%SZ'; }
fail() { echo "DEC2_ACCEPTED_SUCCESSOR_ERROR=$1"; exit 1; }

rollback() {
  local rc=$?
  if [[ "$COMMITTED" == "1" ]]; then
    exit "$rc"
  fi
  if [[ "$ATTEMPT_STARTED" == "1" ]]; then
    echo "DEC2_ACCEPTED_SUCCESSOR_ROLLBACK_BEGIN=$(stamp)"
    set +e
    if [[ "$ROUTE_ADDED" == "1" ]]; then
      tailscale serve --yes --https=443 --set-path="$TAILSCALE_PATH" off >/dev/null 2>&1
    fi
    if [[ "$SYSTEMD_INSTALLED" == "1" ]]; then
      sudo systemctl disable --now "$BACKEND_UNIT" "$PG_UNIT" >/dev/null 2>&1
      sudo rm -f "/etc/systemd/system/$BACKEND_UNIT" "/etc/systemd/system/$PG_UNIT"
      sudo systemctl daemon-reload >/dev/null 2>&1
    fi
    if [[ -n "$TEMP_BACKEND_PID" ]]; then
      kill "$TEMP_BACKEND_PID" >/dev/null 2>&1
      wait "$TEMP_BACKEND_PID" >/dev/null 2>&1
    fi
    if [[ "$TEMP_PG_STARTED" == "1" && -n "$PG_BINDIR" ]]; then
      "$PG_BINDIR/pg_ctl" -D "$PGDATA" -m fast stop >/dev/null 2>&1
    fi
    set -e
    echo "DEC2_ACCEPTED_SUCCESSOR_ROLLBACK=PASS"
    echo "DEC2_ACCEPTED_SUCCESSOR_EVIDENCE_ROOT=$STATE_ROOT"
  fi
  exit "$rc"
}
trap rollback EXIT
trap 'exit 130' INT TERM

# ---------- immutable preflight: no live mutation ----------
for cmd in git python3 curl tailscale sudo ss systemctl sha256sum; do
  command -v "$cmd" >/dev/null 2>&1 || fail "PREFLIGHT_COMMAND_MISSING:$cmd"
done
[[ -x /usr/bin/git ]] || fail "PREFLIGHT_REVIEWED_GIT_MISSING"

PG_PREFIX="/opt/workspace-ci/postgresql/postgresql-14.24-pgvector-0.8.6"
PG_BINDIR="$PG_PREFIX/bin"
[[ -d "$PG_PREFIX" ]] || fail "PREFLIGHT_PINNED_POSTGRES_PREFIX_MISSING:$PG_PREFIX"
[[ -n "$PG_BINDIR" && -x "$PG_BINDIR/postgres" && -x "$PG_BINDIR/initdb" && -x "$PG_BINDIR/pg_ctl" && -x "$PG_BINDIR/createdb" && -x "$PG_BINDIR/pg_isready" ]] || fail "PREFLIGHT_POSTGRES_BINARIES_MISSING:$PG_BINDIR"
echo "DEC2_PINNED_POSTGRES_BINDIR=$PG_BINDIR"

for unit in "$PG_UNIT" "$BACKEND_UNIT"; do
  if systemctl cat "$unit" >/dev/null 2>&1; then
    fail "PREFLIGHT_UNIT_ALREADY_EXISTS:$unit"
  fi
done
if ss -ltn | awk '{print $4}' | grep -Eq "(^|:)${PG_PORT}$"; then
  fail "PREFLIGHT_PG_PORT_IN_USE:$PG_PORT"
fi
if ss -ltn | awk '{print $4}' | grep -Eq "(^|:)${BRIDGE_PORT}$"; then
  fail "PREFLIGHT_BRIDGE_PORT_IN_USE:$BRIDGE_PORT"
fi

rm -rf "$SOURCE_ROOT"
mkdir -p "$SOURCE_ROOT"
git init -q "$SOURCE_ROOT"
git -C "$SOURCE_ROOT" config --local core.hooksPath /dev/null
git -C "$SOURCE_ROOT" config --local core.autocrlf false
git -C "$SOURCE_ROOT" config --local core.longpaths true
git -C "$SOURCE_ROOT" remote add origin "$REMOTE"
git -C "$SOURCE_ROOT" fetch --force --depth=1 origin "$SOURCE_SHA"
git -C "$SOURCE_ROOT" checkout --detach -q FETCH_HEAD
ACTUAL_SHA="$(git -C "$SOURCE_ROOT" rev-parse HEAD)"
ACTUAL_TREE="$(git -C "$SOURCE_ROOT" rev-parse 'HEAD^{tree}')"
ACTUAL_FRONTEND="$(git -C "$SOURCE_ROOT" rev-parse "HEAD:operator-bridge/tools/workspace-operator-dev.ps1")"
[[ "$ACTUAL_SHA" == "$SOURCE_SHA" ]] || fail "PREFLIGHT_SOURCE_SHA_MISMATCH:$ACTUAL_SHA"
[[ "$ACTUAL_TREE" == "$SOURCE_TREE" ]] || fail "PREFLIGHT_SOURCE_TREE_MISMATCH:$ACTUAL_TREE"
[[ "$ACTUAL_FRONTEND" == "$FRONTEND_BLOB" ]] || fail "PREFLIGHT_FRONTEND_BLOB_MISMATCH:$ACTUAL_FRONTEND"
[[ -z "$(git -C "$SOURCE_ROOT" status --porcelain=v1 --untracked-files=all)" ]] || fail "PREFLIGHT_SOURCE_DIRTY"
echo "DEC2_SOURCE_SHA=$ACTUAL_SHA"
echo "DEC2_SOURCE_TREE=$ACTUAL_TREE"
echo "DEC2_FRONTEND_BLOB=$ACTUAL_FRONTEND"
echo "DEC2_EXACT_SOURCE_PREFLIGHT=PASS"

# Candidate baseline: use a clean, credential-free Git environment.
GIT_ENV_ROOT="${STATE_ROOT}/git-env"
rm -rf "$GIT_ENV_ROOT"
mkdir -p "$GIT_ENV_ROOT/home" "$GIT_ENV_ROOT/xdg" "$GIT_ENV_ROOT/work"
git_clean() {
  env -i \
    HOME="$GIT_ENV_ROOT/home" \
    XDG_CONFIG_HOME="$GIT_ENV_ROOT/xdg" \
    GIT_CONFIG_NOSYSTEM=1 \
    GIT_CONFIG_GLOBAL=/dev/null \
    GIT_TERMINAL_PROMPT=0 \
    GCM_INTERACTIVE=Never \
    LC_ALL=C LANG=C \
    /usr/bin/git -c credential.helper= -c core.askPass= -c protocol.file.allow=never "$@"
}
CANDIDATE_HEAD="$(git_clean ls-remote --exit-code "$REMOTE" "$CANDIDATE_REF" | awk -F '\t' -v r="$CANDIDATE_REF" '$2==r{print $1}')"
[[ "$CANDIDATE_HEAD" == "$CANDIDATE_BASELINE" ]] || fail "PREFLIGHT_CANDIDATE_BASELINE_MISMATCH:$CANDIDATE_HEAD"
CANDIDATE_TMP="${STATE_ROOT}/candidate-preflight.git"
rm -rf "$CANDIDATE_TMP"
git_clean init --bare -q "$CANDIDATE_TMP"
git_clean -C "$CANDIDATE_TMP" fetch --quiet --no-tags --depth=1 "$REMOTE" "$CANDIDATE_BASELINE"
[[ "$(git_clean -C "$CANDIDATE_TMP" rev-parse FETCH_HEAD)" == "$CANDIDATE_BASELINE" ]] || fail "PREFLIGHT_CANDIDATE_FETCH_MISMATCH"
if git_clean -C "$CANDIDATE_TMP" show "$CANDIDATE_BASELINE:$CANDIDATE_PATH" >/dev/null 2>&1; then
  fail "PREFLIGHT_CANDIDATE_PATH_ALREADY_EXISTS"
fi
echo "DEC2_CANDIDATE_BASELINE=$CANDIDATE_HEAD"
echo "DEC2_CANDIDATE_PATH_ABSENT=PASS"

# Tailscale host + route baseline + operator identity.
tailscale status --json > "$EVIDENCE_ROOT/tailscale-status-before.json"
SELF_DNS="$(python3 - "$EVIDENCE_ROOT/tailscale-status-before.json" <<'PY'
import json,sys
j=json.load(open(sys.argv[1],encoding='utf-8'))
print((j.get('Self',{}).get('DNSName') or '').rstrip('.'))
PY
)"
[[ "$SELF_DNS" == "$TAILSCALE_HOST" ]] || fail "PREFLIGHT_TAILSCALE_HOST_MISMATCH:$SELF_DNS"

tailscale serve status > "$EVIDENCE_ROOT/tailscale-serve-before.txt" 2>&1 || true
tailscale funnel status > "$EVIDENCE_ROOT/tailscale-funnel-before.txt" 2>&1 || true
if grep -Fq "$TAILSCALE_PATH" "$EVIDENCE_ROOT/tailscale-serve-before.txt"; then
  fail "PREFLIGHT_OPERATOR_ROUTE_ALREADY_PRESENT"
fi
grep -Fq '127.0.0.1:8888' "$EVIDENCE_ROOT/tailscale-serve-before.txt" || fail "PREFLIGHT_JUPYTER_ROOT_ROUTE_MISSING"
if grep -qi 'Available on the internet' "$EVIDENCE_ROOT/tailscale-funnel-before.txt"; then
  fail "PREFLIGHT_FUNNEL_ACTIVE"
fi

EXPECTED_LOGIN="${WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN:-}"
if [[ -z "$EXPECTED_LOGIN" ]]; then
  mapfile -t OPERATOR_LOGINS < <(python3 - "$EVIDENCE_ROOT/tailscale-status-before.json" <<'PY'
import json,sys
j=json.load(open(sys.argv[1],encoding='utf-8'))
users=j.get('User') or {}
logins=set()
for peer in (j.get('Peer') or {}).values():
    if not peer.get('Online') or str(peer.get('OS','')).lower()!='windows':
        continue
    uid=str(peer.get('UserID',''))
    u=users.get(uid) or users.get(peer.get('UserID')) or {}
    login=u.get('LoginName') or u.get('Login') or ''
    if login:
        logins.add(login)
for login in sorted(logins):
    print(login)
PY
  )
  if [[ "${#OPERATOR_LOGINS[@]}" -ne 1 ]]; then
    printf 'DEC2_WINDOWS_TAILSCALE_LOGIN_CANDIDATES=%s\n' "${OPERATOR_LOGINS[*]:-NONE}"
    fail "PREFLIGHT_OPERATOR_LOGIN_AMBIGUOUS"
  fi
  EXPECTED_LOGIN="${OPERATOR_LOGINS[0]}"
fi
[[ -n "$EXPECTED_LOGIN" ]] || fail "PREFLIGHT_OPERATOR_LOGIN_EMPTY"
echo "DEC2_TAILSCALE_HOST=$SELF_DNS"
echo "DEC2_TAILSCALE_OPERATOR_IDENTITY_BOUND=PASS"
echo "DEC2_TAILSCALE_JUPYTER_BASELINE=PASS"
echo "DEC2_TAILSCALE_FUNNEL_DISABLED=PASS"

# Prepare an isolated Python environment before consuming the mutation attempt.
rm -rf "$VENV"
python3 -m venv "$VENV"
PY="$VENV/bin/python"
"$PY" -m pip install -q --disable-pip-version-check 'psycopg[binary]==3.3.9'
[[ "$(PYTHONPATH="$SOURCE_ROOT/semantic-execution/src" "$PY" - <<'PY'
import psycopg
print(psycopg.__version__)
PY
)" == "3.3.9" ]] || fail "PREFLIGHT_PSYCOPG_VERSION_MISMATCH"
echo "DEC2_PSYCO_PG_VERSION=3.3.9"

# Prove the pinned PostgreSQL 14 server can complete the exact production
# init/start/readiness/stop lifecycle before consuming the bounded attempt.
# Use the same binary, bind address, port, and Unix-socket directory as production.
PG_PREFLIGHT="${STATE_ROOT}/postgres-preflight"
PG_PREFLIGHT_LOG="${EVIDENCE_ROOT}/postgres-preflight.log"
(
  set -Eeuo pipefail
  PREFLIGHT_PG_STARTED=0
  preflight_cleanup() {
    set +e
    if [[ "$PREFLIGHT_PG_STARTED" == "1" ]]; then
      "$PG_BINDIR/pg_ctl" -D "$PG_PREFLIGHT" -m fast stop >/dev/null 2>&1 || true
    fi
    rm -rf "$PG_PREFLIGHT" "$PGSOCK"
  }
  trap preflight_cleanup EXIT

  rm -rf "$PG_PREFLIGHT" "$PGSOCK"
  : > "$PG_PREFLIGHT_LOG"
  mkdir -p "$PG_PREFLIGHT" "$PGSOCK"
  "$PG_BINDIR/initdb" -D "$PG_PREFLIGHT" --no-locale --encoding=UTF8 --auth-local=trust --auth-host=trust --no-instructions >/dev/null
  "$PG_BINDIR/pg_ctl" -D "$PG_PREFLIGHT" -l "$PG_PREFLIGHT_LOG" -o "-h 127.0.0.1 -p $PG_PORT -k $PGSOCK" start >/dev/null
  PREFLIGHT_PG_STARTED=1
  for _ in $(seq 1 60); do
    if "$PG_BINDIR/pg_isready" -h 127.0.0.1 -p "$PG_PORT" >/dev/null 2>&1; then break; fi
    sleep 0.25
  done
  "$PG_BINDIR/pg_isready" -h 127.0.0.1 -p "$PG_PORT" >/dev/null 2>&1
  "$PG_BINDIR/pg_ctl" -D "$PG_PREFLIGHT" -m fast stop >/dev/null
  PREFLIGHT_PG_STARTED=0
)
echo "DEC2_POSTGRES_SERVER_PREFLIGHT=PASS"

if [[ "${WORKSPACE_ACTIVATION_PREFLIGHT_ONLY:-0}" == "1" ]]; then
  echo "DEC2_PREFLIGHT_ONLY=PASS"
  exit 0
fi

# Acquire sudo before starting the one bounded mutation attempt.
sudo -v
ATTEMPT_STARTED=1
echo "DEC2_ONE_BOUNDED_ATTEMPT_STARTED=$(stamp)"

# ---------- dedicated PostgreSQL runtime ----------
rm -rf "$PGDATA" "$PGSOCK"
mkdir -p "$PGDATA" "$PGSOCK"
"$PG_BINDIR/initdb" -D "$PGDATA" --no-locale --encoding=UTF8 --auth-local=trust --auth-host=trust --no-instructions >/dev/null
"$PG_BINDIR/pg_ctl" -D "$PGDATA" -l "$PGLOG" -o "-h 127.0.0.1 -p $PG_PORT -k $PGSOCK" start >/dev/null
TEMP_PG_STARTED=1
for _ in $(seq 1 60); do
  if "$PG_BINDIR/pg_isready" -h 127.0.0.1 -p "$PG_PORT" >/dev/null 2>&1; then break; fi
  sleep 0.25
done
"$PG_BINDIR/pg_isready" -h 127.0.0.1 -p "$PG_PORT" >/dev/null 2>&1 || fail "POSTGRES_NOT_READY"
DBNAME="workspace_semantic_dec1_instant_v0"
"$PG_BINDIR/createdb" -h 127.0.0.1 -p "$PG_PORT" "$DBNAME"
DSN="postgresql://127.0.0.1:${PG_PORT}/${DBNAME}"
echo "DEC2_POSTGRES_READY=PASS"

# Initialize exactly one smoke dispatch in the dedicated state namespace.
env \
  PYTHONPATH="$SOURCE_ROOT/semantic-execution/src" \
  SEMANTIC_EXECUTION_POSTGRES_DSN="$DSN" \
  SEMANTIC_EXECUTION_STATE_KEY="$STATE_KEY" \
  "$PY" -m workspace_semantic_execution.activation_smoke | tee "$EVIDENCE_ROOT/activation-smoke.txt"
grep -Fq 'INSTANT_V0_SMOKE_INITIALIZED=PASS' "$EVIDENCE_ROOT/activation-smoke.txt" || fail "SMOKE_INITIALIZATION_FAILED"

start_backend() {
  env \
    PYTHONPATH="$SOURCE_ROOT/semantic-execution/src" \
    SEMANTIC_EXECUTION_POSTGRES_DSN="$DSN" \
    SEMANTIC_EXECUTION_STATE_KEY="$STATE_KEY" \
    SEMANTIC_EXECUTION_GIT_PATH=/usr/bin/git \
    SEMANTIC_EXECUTION_CANDIDATE_REPOSITORIES="$REPO" \
    WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN="$EXPECTED_LOGIN" \
    WORKSPACE_OPERATOR_BRIDGE_PORT="$BRIDGE_PORT" \
    "$PY" -m workspace_semantic_execution.persistent_service >> "$BACKEND_LOG" 2>&1 &
  TEMP_BACKEND_PID=$!
}

local_status() {
  curl -fsS --max-time 2 -H "Tailscale-User-Login: $EXPECTED_LOGIN" \
    "http://127.0.0.1:${BRIDGE_PORT}/operator-bridge/v1/status"
}

state_summary() {
  env PYTHONPATH="$SOURCE_ROOT/semantic-execution/src" SEMANTIC_EXECUTION_POSTGRES_DSN="$DSN" "$PY" - <<'PY'
import json, os, sys
from workspace_semantic_execution.activation_smoke import _runtime, ACTION_ID, PROCESS_ID
rt=_runtime(os.environ['SEMANTIC_EXECUTION_POSTGRES_DSN'])
g=rt.snapshot().graph
a=g.operator_actions.get(ACTION_ID)
p=g.processes.get(PROCESS_ID)
vals=[] if p is None else [
    {'validator_id':v.validator_id,'passed':bool(v.passed),'evidence_ref':v.evidence_ref}
    for v in p.validations
]
rows=[]
for x in g.worker_results.values():
    rows.append({
        'publication_id':x.publication_id,
        'source_ref':x.source_ref,
        'source_sha256':x.source_sha256,
        'kind':x.kind.value,
    })
out={
    'action_status': None if a is None else a.status.value,
    'process_state': None if p is None else p.state.value,
    'validations': vals,
    'worker_results': rows,
}
print(json.dumps(out,sort_keys=True))
ok=(a is not None and a.status.value=='COMPLETED' and p is not None and p.state.value=='COMPLETED' and bool(vals) and vals[-1]['passed'])
sys.exit(0 if ok else 1)
PY
}

start_backend
for _ in $(seq 1 80); do
  if local_status > "$EVIDENCE_ROOT/local-status-ready.json" 2>/dev/null; then
    if python3 - "$EVIDENCE_ROOT/local-status-ready.json" <<'PY'
import json,sys
j=json.load(open(sys.argv[1],encoding='utf-8'))
raise SystemExit(0 if j.get('readyManualCycles',0)>=1 and j.get('sentUnconfirmed',0)==0 else 1)
PY
    then break; fi
  fi
  sleep 0.25
done
local_status > "$EVIDENCE_ROOT/local-status-ready.json" || fail "BACKEND_LOCAL_STATUS_UNAVAILABLE"
python3 - "$EVIDENCE_ROOT/local-status-ready.json" <<'PY' || fail "BACKEND_SMOKE_NOT_READY"
import json,sys
j=json.load(open(sys.argv[1],encoding='utf-8'))
raise SystemExit(0 if j.get('readyManualCycles',0)>=1 and j.get('sentUnconfirmed',0)==0 else 1)
PY
grep -Fq 'WORKSPACE_SEMANTIC_EXECUTION_PERSISTENT_SERVICE=READY' "$BACKEND_LOG" || fail "BACKEND_READY_MARKER_MISSING"
echo "DEC2_PERSISTENT_BACKEND_LOCAL_READY=PASS"

# Preserve the existing root Jupyter Serve route and add only the reviewed Operator path.
# Tailscale Serve strips --set-path before proxying. Repeat the application
# base path in the proxy target so the backend still receives /operator-bridge/v1/*.
tailscale serve --yes --bg --https=443 --set-path="$TAILSCALE_PATH" "http://127.0.0.1:${BRIDGE_PORT}${TAILSCALE_PATH}" >/dev/null
ROUTE_ADDED=1
tailscale serve status > "$EVIDENCE_ROOT/tailscale-serve-active.txt" 2>&1 || true
grep -Fq "$TAILSCALE_PATH" "$EVIDENCE_ROOT/tailscale-serve-active.txt" || fail "TAILSCALE_OPERATOR_ROUTE_NOT_VISIBLE"
grep -Fq '127.0.0.1:8888' "$EVIDENCE_ROOT/tailscale-serve-active.txt" || fail "TAILSCALE_JUPYTER_ROUTE_LOST"

# Prove the exact HTTPS URL that wop-live will use before announcing remote ready.
REMOTE_STATUS_URL="https://${TAILSCALE_HOST}${TAILSCALE_PATH}/status"
for _ in $(seq 1 40); do
  if curl -fsS --max-time 3 "$REMOTE_STATUS_URL" > "$EVIDENCE_ROOT/remote-status-ready.json" 2>/dev/null; then
    break
  fi
  sleep 0.25
done
curl -fsS --max-time 3 "$REMOTE_STATUS_URL" > "$EVIDENCE_ROOT/remote-status-ready.json" || fail "TAILSCALE_OPERATOR_HTTPS_STATUS_UNAVAILABLE"
python3 - "$EVIDENCE_ROOT/remote-status-ready.json" <<'PY' || fail "TAILSCALE_OPERATOR_HTTPS_STATUS_INVALID"
import json,sys
j=json.load(open(sys.argv[1],encoding='utf-8'))
raise SystemExit(0 if j.get('readyManualCycles',0)>=1 and j.get('sentUnconfirmed',0)==0 else 1)
PY
echo "DEC2_TAILSCALE_PRIVATE_ROUTE_READY=PASS"
echo "DEC2_TAILSCALE_HTTPS_STATUS_PREFLIGHT=PASS"

echo
cat <<READY
============================================================
DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS
SOURCE=$SOURCE_SHA
TREE=$SOURCE_TREE
FRONTEND=$FRONTEND_BLOB
BACKEND=https://${TAILSCALE_HOST}${TAILSCALE_PATH}

WINDOWS NEXT ACTION (exactly once):
  1. Reinstall the repaired command driver from exact source if not already done.
  2. Run: wop-live $SOURCE_SHA
  3. When WOP_LIVE_ONLINE=PASS appears, press Ctrl+Space once.
  4. Human Ctrl+V, then human Enter.
  5. Firefox should minimize immediately after Enter.

This terminal will wait for independently validated durable completion.
============================================================
READY

# Wait up to 20 minutes for candidate ingestion + independent packet validation.
COMPLETED=0
for _ in $(seq 1 600); do
  if state_summary > "$EVIDENCE_ROOT/state-latest.json" 2>/dev/null; then
    COMPLETED=1
    break
  fi
  sleep 2
done
if [[ "$COMPLETED" != "1" ]]; then
  state_summary > "$EVIDENCE_ROOT/state-timeout.json" 2>&1 || true
  fail "DURABLE_COMPLETION_TIMEOUT"
fi
echo "DEC2_DURABLE_COMPLETION=PASS"
cat "$EVIDENCE_ROOT/state-latest.json"

# Capture exact immutable candidate head/bytes after validated completion.
FINAL_CANDIDATE_HEAD="$(git_clean ls-remote --exit-code "$REMOTE" "$CANDIDATE_REF" | awk -F '\t' -v r="$CANDIDATE_REF" '$2==r{print $1}')"
[[ "$FINAL_CANDIDATE_HEAD" =~ ^[0-9a-f]{40}$ ]] || fail "FINAL_CANDIDATE_HEAD_INVALID"
[[ "$FINAL_CANDIDATE_HEAD" != "$CANDIDATE_BASELINE" ]] || fail "FINAL_CANDIDATE_HEAD_DID_NOT_ADVANCE"
FINAL_TMP="${STATE_ROOT}/candidate-final.git"
rm -rf "$FINAL_TMP"
git_clean init --bare -q "$FINAL_TMP"
git_clean -C "$FINAL_TMP" fetch --quiet --no-tags --depth=1 "$REMOTE" "$FINAL_CANDIDATE_HEAD"
git_clean -C "$FINAL_TMP" show "$FINAL_CANDIDATE_HEAD:$CANDIDATE_PATH" > "$EVIDENCE_ROOT/instant-v0-smoke.json"
sha256sum "$EVIDENCE_ROOT/instant-v0-smoke.json" > "$EVIDENCE_ROOT/instant-v0-smoke.sha256"
echo "DEC2_IMMUTABLE_CANDIDATE_HEAD=$FINAL_CANDIDATE_HEAD"
echo "DEC2_IMMUTABLE_CANDIDATE_CAPTURE=PASS"

# Explicit process restart / durable recovery proof before systemd installation.
kill "$TEMP_BACKEND_PID"
wait "$TEMP_BACKEND_PID" || true
TEMP_BACKEND_PID=""
start_backend
for _ in $(seq 1 80); do
  if local_status >/dev/null 2>&1 && state_summary > "$EVIDENCE_ROOT/state-after-process-restart.json" 2>/dev/null; then
    break
  fi
  sleep 0.25
done
local_status > "$EVIDENCE_ROOT/local-status-after-process-restart.json" || fail "BACKEND_RESTART_STATUS_FAILED"
state_summary > "$EVIDENCE_ROOT/state-after-process-restart.json" || fail "BACKEND_RESTART_DURABLE_STATE_FAILED"
echo "DEC2_PROCESS_RESTART_RECOVERY=PASS"

# Install persistent services only after the acceptance result is durably validated.
cat > "$BACKEND_ENV" <<ENV
PYTHONPATH=$SOURCE_ROOT/semantic-execution/src
SEMANTIC_EXECUTION_POSTGRES_DSN=$DSN
SEMANTIC_EXECUTION_STATE_KEY=$STATE_KEY
SEMANTIC_EXECUTION_GIT_PATH=/usr/bin/git
SEMANTIC_EXECUTION_CANDIDATE_REPOSITORIES=$REPO
WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN=$EXPECTED_LOGIN
WORKSPACE_OPERATOR_BRIDGE_PORT=$BRIDGE_PORT
ENV
chmod 600 "$BACKEND_ENV"

PG_UNIT_FILE="$EVIDENCE_ROOT/$PG_UNIT"
BACKEND_UNIT_FILE="$EVIDENCE_ROOT/$BACKEND_UNIT"
cat > "$PG_UNIT_FILE" <<UNIT
[Unit]
Description=Workspace Semantic Dec2 dedicated PostgreSQL
After=network.target

[Service]
Type=simple
User=$USER
ExecStart=$PG_BINDIR/postgres -D $PGDATA -h 127.0.0.1 -p $PG_PORT -k $PGSOCK
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
UNIT

cat > "$BACKEND_UNIT_FILE" <<UNIT
[Unit]
Description=Workspace Semantic Dec2 Instant v0 persistent backend
After=network-online.target $PG_UNIT
Requires=$PG_UNIT

[Service]
Type=simple
User=$USER
WorkingDirectory=$SOURCE_ROOT/semantic-execution
EnvironmentFile=$BACKEND_ENV
ExecStart=$PY -m workspace_semantic_execution.persistent_service
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
UNIT

# Stop temporary processes before transferring ownership to systemd.
kill "$TEMP_BACKEND_PID"
wait "$TEMP_BACKEND_PID" || true
TEMP_BACKEND_PID=""
"$PG_BINDIR/pg_ctl" -D "$PGDATA" -m fast stop >/dev/null
TEMP_PG_STARTED=0

sudo install -m 0644 "$PG_UNIT_FILE" "/etc/systemd/system/$PG_UNIT"
sudo install -m 0644 "$BACKEND_UNIT_FILE" "/etc/systemd/system/$BACKEND_UNIT"
sudo systemctl daemon-reload
SYSTEMD_INSTALLED=1
sudo systemctl enable --now "$PG_UNIT"
for _ in $(seq 1 80); do
  if "$PG_BINDIR/pg_isready" -h 127.0.0.1 -p "$PG_PORT" >/dev/null 2>&1; then break; fi
  sleep 0.25
done
"$PG_BINDIR/pg_isready" -h 127.0.0.1 -p "$PG_PORT" >/dev/null 2>&1 || fail "SYSTEMD_POSTGRES_NOT_READY"
sudo systemctl enable --now "$BACKEND_UNIT"
for _ in $(seq 1 80); do
  if local_status >/dev/null 2>&1 && state_summary > "$EVIDENCE_ROOT/state-after-systemd-restart.json" 2>/dev/null; then break; fi
  sleep 0.25
done
sudo systemctl is-active --quiet "$PG_UNIT" || fail "SYSTEMD_POSTGRES_NOT_ACTIVE"
sudo systemctl is-active --quiet "$BACKEND_UNIT" || fail "SYSTEMD_BACKEND_NOT_ACTIVE"
local_status > "$EVIDENCE_ROOT/local-status-after-systemd-restart.json" || fail "SYSTEMD_BACKEND_STATUS_FAILED"
state_summary > "$EVIDENCE_ROOT/state-after-systemd-restart.json" || fail "SYSTEMD_DURABLE_RECOVERY_FAILED"

tailscale serve status > "$EVIDENCE_ROOT/tailscale-serve-final.txt" 2>&1 || true
grep -Fq "$TAILSCALE_PATH" "$EVIDENCE_ROOT/tailscale-serve-final.txt" || fail "FINAL_OPERATOR_ROUTE_MISSING"
grep -Fq '127.0.0.1:8888' "$EVIDENCE_ROOT/tailscale-serve-final.txt" || fail "FINAL_JUPYTER_ROUTE_MISSING"

COMMITTED=1
cat > "$EVIDENCE_ROOT/final-receipt.txt" <<RECEIPT
DEC2_ACCEPTED_SUCCESSOR_ACTIVATION=PASS
SOURCE_SHA=$SOURCE_SHA
SOURCE_TREE=$SOURCE_TREE
FRONTEND_BLOB=$FRONTEND_BLOB
CANDIDATE_BASELINE=$CANDIDATE_BASELINE
CANDIDATE_FINAL_HEAD=$FINAL_CANDIDATE_HEAD
STATE_KEY=$STATE_KEY
PG_UNIT=$PG_UNIT
BACKEND_UNIT=$BACKEND_UNIT
TAILSCALE_PATH=$TAILSCALE_PATH
COMPLETED_AT=$(stamp)
RECEIPT
cat "$EVIDENCE_ROOT/final-receipt.txt"
echo "DEC2_DURABLE_RESTART_RECOVERY=PASS"
echo "DEC2_PERSISTENT_SERVICES=PASS"
echo "DEC2_ACCEPTED_SUCCESSOR_ACTIVATION=PASS"
echo "DEC2_ACCEPTED_SUCCESSOR_EVIDENCE_ROOT=$STATE_ROOT"
