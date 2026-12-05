#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

EXPECTED_SHA="${1:-}"
[[ "$EXPECTED_SHA" =~ ^[0-9a-f]{40}$ ]] || {
  echo "usage: $0 <exact-workspace-control-sha>" >&2
  exit 64
}

ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")/.." rev-parse --show-toplevel)"
ACTUAL_SHA="$(git -C "$ROOT" rev-parse HEAD)"
[[ "$ACTUAL_SHA" == "$EXPECTED_SHA" ]] || {
  echo "PILOT_SOURCE_SHA_MISMATCH expected=$EXPECTED_SHA actual=$ACTUAL_SHA" >&2
  exit 1
}
git -C "$ROOT" diff --quiet
git -C "$ROOT" diff --cached --quiet
echo "PILOT_EXACT_SOURCE=PASS sha=$EXPECTED_SHA"

ACCEPTED_STATE="${HOME}/.local/state/workspace-semantic-execution/dec2-accepted-successor-43b52a791dd0"
BACKEND_ENV="$ACCEPTED_STATE/backend.env"
PY="$ACCEPTED_STATE/venv/bin/python"
PILOT_PORT=8766
PILOT_HTTPS_PORT=8443
TAILSCALE_HOST="gokhan-lambda-vector.tailca6171.ts.net"
PILOT_URL="https://${TAILSCALE_HOST}:${PILOT_HTTPS_PORT}"
EVIDENCE_ROOT="${HOME}/.local/state/workspace-semantic-execution/instant-capability-pilot-live"
LOG="${EVIDENCE_ROOT}/backend.log"
BEFORE="${EVIDENCE_ROOT}/tailscale-before.txt"
AFTER="${EVIDENCE_ROOT}/tailscale-after.txt"
TMP="$(mktemp -d)"
PILOT_PID=""
ROUTE_ADDED=0
REPLACED=0
FINISHED=0

mkdir -p "$EVIDENCE_ROOT"

fail() {
  echo "INSTANT_CAPABILITY_PILOT_LIVE_ERROR=$1" >&2
  exit 1
}

cleanup() {
  rc=$?
  set +e
  if [[ -n "$PILOT_PID" ]] && kill -0 "$PILOT_PID" 2>/dev/null; then
    kill "$PILOT_PID" >/dev/null 2>&1
    wait "$PILOT_PID" >/dev/null 2>&1
  fi
  if [[ "$ROUTE_ADDED" == 1 ]]; then
    tailscale serve --yes --https="$PILOT_HTTPS_PORT" off >/dev/null 2>&1
  fi
  tailscale serve status >"$AFTER" 2>&1 || true
  if [[ -s "$AFTER" ]]; then
    grep -Fq '127.0.0.1:8888' "$AFTER" || {
      echo "PILOT_CLEANUP_JUPYTER_ROUTE_MISSING" >&2
      rc=1
    }
    grep -Fq '/operator-bridge/v1' "$AFTER" || {
      echo "PILOT_CLEANUP_ACCEPTED_OPERATOR_ROUTE_MISSING" >&2
      rc=1
    }
    if grep -Fq ":${PILOT_HTTPS_PORT}" "$AFTER"; then
      echo "PILOT_CLEANUP_HTTPS_PORT_STILL_PRESENT" >&2
      rc=1
    fi
  fi
  rm -rf "$TMP"
  if [[ "$rc" == 0 && "$FINISHED" == 1 ]]; then
    echo "INSTANT_CAPABILITY_PILOT_CLEANUP=PASS"
  fi
  exit "$rc"
}
trap cleanup EXIT INT TERM

[[ -f "$BACKEND_ENV" && ! -L "$BACKEND_ENV" ]] || fail "ACCEPTED_BACKEND_ENV_MISSING"
[[ -x "$PY" ]] || fail "ACCEPTED_PYTHON_MISSING"

set -a
# shellcheck disable=SC1090
. "$BACKEND_ENV"
set +a
export PYTHONPATH="$ROOT/semantic-execution/src"
export WORKSPACE_OPERATOR_BRIDGE_PORT="$PILOT_PORT"

[[ "${SEMANTIC_EXECUTION_POSTGRES_DSN:-}" ==    "postgresql://127.0.0.1:55437/workspace_semantic_dec1_instant_v0" ]] ||   fail "ACCEPTED_POSTGRES_DSN_MISMATCH"
[[ -n "${WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN:-}" ]] ||   fail "TAILSCALE_LOGIN_BINDING_MISSING"

"$PY" -c 'import workspace_semantic_execution.capability_pilot' ||   fail "PILOT_MODULE_IMPORT_FAILED"

if "$PY" -m workspace_semantic_execution.capability_pilot status     >"$TMP/preexisting-status.json" 2>/dev/null; then
  PILOT_STATUS_PATH="$TMP/preexisting-status.json" "$PY" - <<'PY' || fail "PILOT_EXISTING_STATE_NOT_RESUMABLE"
import json
import os

with open(os.environ["PILOT_STATUS_PATH"], "r", encoding="utf-8") as handle:
    data = json.load(handle)

processes = data.get("processes", {})
actions = data.get("actions", {})
worker_results = data.get("worker_results", {})

expected_processes = {
    "instant-pilot-ar06": ({"READY", "RUNNING"}, 0),
    "instant-pilot-ar07": ({"READY"}, 0),
    "instant-pilot-synthesis": ({"READY"}, 0),
}
for process_id, (allowed_states, generation) in expected_processes.items():
    observed = processes.get(process_id, {})
    if (
        observed.get("state") not in allowed_states
        or observed.get("generation") != generation
    ):
        raise SystemExit(1)

if worker_results:
    raise SystemExit(1)

allowed_actions = {
    "action:instant-pilot-ar06:g0": {"QUEUED"},
}
for action_id, status in actions.items():
    if action_id not in allowed_actions or status not in allowed_actions[action_id]:
        raise SystemExit(1)
PY
  echo "PILOT_DURABLE_STATE_RESUME=PASS"
else
  echo "PILOT_DURABLE_STATE_FRESH=PASS"
fi

curl -fsS   -H "Tailscale-User-Login: ${WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN}"   "http://127.0.0.1:8765/operator-bridge/v1/status"   >"$TMP/accepted-backend-status.json" ||   fail "ACCEPTED_BACKEND_NOT_READY"
echo "PILOT_ACCEPTED_BACKEND_BASELINE=PASS"

if ss -ltn | awk '{print $4}' | grep -Eq "(^|:)${PILOT_PORT}$"; then
  fail "PILOT_PORT_IN_USE"
fi

tailscale serve status >"$BEFORE" 2>&1 || fail "TAILSCALE_STATUS_UNAVAILABLE"
grep -Fq '127.0.0.1:8888' "$BEFORE" || fail "JUPYTER_ROOT_ROUTE_MISSING"
grep -Fq '/operator-bridge/v1' "$BEFORE" || fail "ACCEPTED_OPERATOR_ROUTE_MISSING"
if grep -Fq ":${PILOT_HTTPS_PORT}" "$BEFORE"; then
  fail "PILOT_HTTPS_PORT_ALREADY_PRESENT"
fi

CANDIDATE_REPO="https://github.com/adamtrott78/workspace-control.git"
CANDIDATE_REF="refs/heads/worker-result-candidates-v1"
git init --bare -q "$TMP/candidates.git"
git -C "$TMP/candidates.git" fetch --quiet --depth=1 "$CANDIDATE_REPO" "$CANDIDATE_REF"
CANDIDATE_HEAD="$(git -C "$TMP/candidates.git" rev-parse FETCH_HEAD)"
for path in   worker-results/candidates/instant-capability-pilot-ar06-g0.json   worker-results/candidates/instant-capability-pilot-ar07-g0.json   worker-results/candidates/instant-capability-pilot-ar07-g1.json   worker-results/candidates/instant-capability-pilot-synthesis-g0.json
do
  if git -C "$TMP/candidates.git" cat-file -e "${CANDIDATE_HEAD}:${path}" 2>/dev/null; then
    fail "PILOT_CANDIDATE_PATH_ALREADY_EXISTS:$path"
  fi
done
echo "PILOT_CANDIDATE_BASELINE=PASS head=$CANDIDATE_HEAD"

: >"$LOG"
"$PY" -m workspace_semantic_execution.capability_pilot serve   >>"$LOG" 2>&1 &
PILOT_PID=$!

for _ in $(seq 1 80); do
  kill -0 "$PILOT_PID" 2>/dev/null || {
    tail -n 80 "$LOG" >&2 || true
    fail "PILOT_BACKEND_EXITED_BEFORE_READY"
  }
  if curl -fsS       -H "Tailscale-User-Login: ${WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN}"       "http://127.0.0.1:${PILOT_PORT}/operator-bridge/v1/status"       >"$TMP/pilot-local-status.json" 2>/dev/null; then
    break
  fi
  sleep 0.25
done
curl -fsS   -H "Tailscale-User-Login: ${WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN}"   "http://127.0.0.1:${PILOT_PORT}/operator-bridge/v1/status"   >"$TMP/pilot-local-status.json" || fail "PILOT_LOCAL_STATUS_FAILED"
echo "PILOT_LOCAL_READY=PASS"

tailscale serve --yes --bg --https="$PILOT_HTTPS_PORT"   "http://127.0.0.1:${PILOT_PORT}" >/dev/null
ROUTE_ADDED=1

tailscale serve status >"$TMP/tailscale-active.txt" 2>&1 || fail "TAILSCALE_ACTIVE_STATUS_FAILED"
grep -Fq ":${PILOT_HTTPS_PORT}" "$TMP/tailscale-active.txt" || fail "PILOT_HTTPS_PORT_NOT_VISIBLE"
grep -Fq '/operator-bridge/v1' "$TMP/tailscale-active.txt" || fail "ACCEPTED_OPERATOR_ROUTE_LOST"
grep -Fq '127.0.0.1:8888' "$TMP/tailscale-active.txt" || fail "JUPYTER_ROUTE_LOST"

for _ in $(seq 1 40); do
  if curl -fsS "${PILOT_URL}/operator-bridge/v1/status"       >"$TMP/pilot-remote-status.json" 2>/dev/null; then
    break
  fi
  sleep 0.25
done
curl -fsS "${PILOT_URL}/operator-bridge/v1/status"   >"$TMP/pilot-remote-status.json" || fail "PILOT_REMOTE_STATUS_FAILED"

echo "PILOT_TAILSCALE_ORIGIN_READY=PASS"
echo "PILOT_HUMAN_TERMINAL_REMOTE_READY=PASS"
echo "PILOT_BACKEND=$PILOT_URL"
echo "PILOT_SERVICE_ORDER=AR06 -> AR07 generation0 -> automatic replacement -> AR07 generation1 -> synthesis"
echo "PILOT_OPERATOR_LOOP=Ctrl+Space -> Ctrl+V -> human Enter"

deadline=$((SECONDS + 3600))
while (( SECONDS < deadline )); do
  kill -0 "$PILOT_PID" 2>/dev/null || {
    tail -n 120 "$LOG" >&2 || true
    fail "PILOT_BACKEND_EXITED"
  }

  STATUS="$("$PY" -m workspace_semantic_execution.capability_pilot status)"

  if [[ "$REPLACED" == 0 ]]; then
    AR07_ACK="$(PILOT_STATUS_JSON="$STATUS" "$PY" - <<'PY'
import json, os
d = json.loads(os.environ["PILOT_STATUS_JSON"])
print("1" if d.get("actions", {}).get(
    "action:instant-pilot-ar07:g0"
) == "AWAITING_DURABLE_ACK" else "0")
PY
)"
    if [[ "$AR07_ACK" == 1 ]]; then
      "$PY" -m workspace_semantic_execution.capability_pilot force-replace-ar07         >"$EVIDENCE_ROOT/ar07-replacement.txt"
      grep -Fq 'INSTANT_CAPABILITY_PILOT_AR07_REPLACED=PASS'         "$EVIDENCE_ROOT/ar07-replacement.txt" || fail "PILOT_AR07_REPLACEMENT_FAILED"
      REPLACED=1
      echo "PILOT_AR07_FORCED_REPLACEMENT=PASS"
    fi
  fi

  COMPLETE="$(PILOT_STATUS_JSON="$STATUS" "$PY" - <<'PY'
import json, os
d = json.loads(os.environ["PILOT_STATUS_JSON"])
p = d.get("processes", {})
ok = (
    p.get("instant-pilot-ar06", {}).get("state") == "COMPLETED"
    and p.get("instant-pilot-ar07", {}).get("state") == "COMPLETED"
    and p.get("instant-pilot-ar07", {}).get("generation") == 1
    and p.get("instant-pilot-synthesis", {}).get("state") == "COMPLETED"
)
print("1" if ok else "0")
PY
)"
  if [[ "$COMPLETE" == 1 ]]; then
    FINAL_STATUS="$("$PY" -m workspace_semantic_execution.capability_pilot status)"
    STALE_ACCEPTED="$(PILOT_STATUS_JSON="$FINAL_STATUS" "$PY" - <<'PY'
import json, os
d = json.loads(os.environ["PILOT_STATUS_JSON"])
bad = any(
    v.get("process_id") == "instant-pilot-ar07"
    and v.get("generation") == 0
    for v in d.get("worker_results", {}).values()
)
print("1" if bad else "0")
PY
)"
    [[ "$STALE_ACCEPTED" == 0 ]] || fail "PILOT_STALE_AR07_RESULT_ACCEPTED"
    printf '%s\n' "$FINAL_STATUS" >"$EVIDENCE_ROOT/final-status.json"
    echo "PILOT_STALE_RESULT_FENCED=PASS"
    echo "INSTANT_CAPABILITY_PILOT_LIVE=PASS"
    FINISHED=1
    exit 0
  fi

  sleep 0.5
done

fail "PILOT_TIMEOUT"
