<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-dec1-minimum-instant-v0-runtime-activation.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-dec1-minimum-instant-v0-runtime-activation
- Title: Dec-1 Minimum Instant v0 Runtime Activation
- Status: IN_PROGRESS
- Capsule schema: v2
- Current stage: persistent_backend_activation

## Exact accepted activation source

- Source: `workspace-control@4ff562913b5fbfccf6a2c61db43a94440ce70367`
- Tree: `233530446761a81dfb072c541ae9d0607c3a9a86`
- Accepted successor harness: `ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a`
- Historical A7 remains provenance only; do not restore it as an operational dependency.

## PostgreSQL diagnosis — CLOSED

The consumed Dec-3 attempt failed because its Unix-domain socket pathname exceeded PostgreSQL/Linux's 107-byte limit.

Preserved log evidence showed:

- PostgreSQL 14.24 reached startup.
- TCP bind on `127.0.0.1:55437` succeeded.
- The Unix-domain socket path under the long activation state root was too long.
- PostgreSQL emitted `FATAL: could not create any Unix-domain sockets` and shut down.

Rollback from that consumed attempt remains:

`DEC2_ACCEPTED_SUCCESSOR_ROLLBACK=PASS`

The Dec-3 authorization remains consumed and MUST NOT be reused.

## Corrected activation artifact

- Artifact branch: `activation-artifact-dec2-accepted-successor`
- Commit: `dc4aab3a9757464dd4b004f72ef057ba131504fa`
- Blob: `e2c42d31c3bb0cb7f3c6cce7b5d778fad2c66010`
- SHA-256: `9e3f6eb58d7c7cf631817431da3ead68237d3fe14eddb14e7308b049dc3d61bc`
- Production socket directory: `${HOME}/.local/state/wse-pg-${PG_PORT}`

The activation source, tree, and accepted Operator frontend bytes did not change.

## Deterministic PostgreSQL server preflight — PASS

Operator verified the artifact SHA-256, then executed:

`WORKSPACE_ACTIVATION_PREFLIGHT_ONLY=1 bash ~/dec3_accepted_successor_activation.sh`

Observed immutable preflights included:

- `DEC2_SOURCE_SHA=4ff562913b5fbfccf6a2c61db43a94440ce70367`
- `DEC2_SOURCE_TREE=233530446761a81dfb072c541ae9d0607c3a9a86`
- `DEC2_FRONTEND_BLOB=ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a`
- `DEC2_EXACT_SOURCE_PREFLIGHT=PASS`
- `DEC2_CANDIDATE_PATH_ABSENT=PASS`
- Tailscale host/operator/Jupyter/Funnel checks PASS
- Psycopg 3.3.9 PASS
- `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS`
- `DEC2_PREFLIGHT_ONLY=PASS`

The PostgreSQL proof uses the exact pinned PostgreSQL 14.24 binaries and production bind/port/socket semantics for:

`initdb -> pg_ctl start -> pg_isready -> pg_ctl stop`

The preflight-only path exits before `ATTEMPT_STARTED`; it consumed no activation authorization.

## Workspace Shell authority state

Current-main authority/source autosync remains LIVE and independently proven.

- Do not reintroduce manual `/etc/workspace-shell/authority` refresh as a normal admission requirement.
- No helper/trusted-issuer authority was widened.
- HUMAN_TERMINAL remains the activation boundary unless separately reviewed authority exists.

## Fresh corrected-artifact authorization — PRESENT

A fresh explicit single-use authorization is now present:

`AUTHORIZE_DEC3_ACCEPTED_SUCCESSOR_INSTANT_V0_LIVE_ACTIVATION`

Bound exactly to:

- source: `workspace-control@4ff562913b5fbfccf6a2c61db43a94440ce70367`
- tree: `233530446761a81dfb072c541ae9d0607c3a9a86`
- harness: `ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a`
- artifact SHA-256: `9e3f6eb58d7c7cf631817431da3ead68237d3fe14eddb14e7308b049dc3d61bc`
- scope: `ONE_BOUNDED_ATTEMPT`

This authorization becomes consumed as soon as `DEC2_ONE_BOUNDED_ATTEMPT_STARTED` prints, regardless of later success or rollback.

## Active corrected attempt — REMOTE READY

The corrected authorized attempt is currently live.

Observed:

- `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS`
- `DEC2_ONE_BOUNDED_ATTEMPT_STARTED=2026-12-04T01:06:36Z`
- `DEC2_POSTGRES_READY=PASS`
- `INSTANT_V0_SMOKE_INITIALIZED=PASS`
- `DEC2_PERSISTENT_BACKEND_LOCAL_READY=PASS`
- `DEC2_TAILSCALE_PRIVATE_ROUTE_READY=PASS`
- `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`

The fresh `ONE_BOUNDED_ATTEMPT` authorization is consumed and MUST NOT be reused.

## Next safe action

Keep the Lambda activation terminal running.

On Windows:

`wop-live 4ff562913b5fbfccf6a2c61db43a94440ce70367`

Require `WOP_LIVE_ONLINE=PASS`, then perform exactly once:

`Ctrl+Space -> Ctrl+V -> human Enter`

Firefox must minimize immediately after Enter. Do not perform a second submission.

## Remaining work

1. Obtain the fresh exact-source one-bounded authorization above.
2. Run the corrected HUMAN_TERMINAL activation and require `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS` before `ATTEMPT_STARTED`.
3. Require `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`.
4. Run `wop-live 4ff562913b5fbfccf6a2c61db43a94440ce70367`.
5. Human `Ctrl+Space -> Ctrl+V -> Enter` exactly once; require immediate Firefox minimize and pending-ACK no-refocus.
6. Require independently validated immutable worker result and durable terminal state.
7. Prove process restart recovery and systemd PostgreSQL/backend restart recovery.
8. Preserve the Jupyter Tailscale root route and Funnel-disabled state.
9. Final required marker: `DEC2_ACCEPTED_SUCCESSOR_ACTIVATION=PASS`.

## Fresh-chat initialization

@GitHub @Workspace-Shell @Heartbeat

Continue durable task `workspace-dec1-minimum-instant-v0-runtime-activation` from the current `workspace-control/main` capsule.

The PostgreSQL diagnosis and deterministic server lifecycle preflight are complete. Do not redo them unless artifact bytes change.

Corrected artifact SHA-256: `9e3f6eb58d7c7cf631817431da3ead68237d3fe14eddb14e7308b049dc3d61bc`.

The Dec-3 authorization is consumed. The next action is to obtain a fresh exact-source `ONE_BOUNDED_ATTEMPT` authorization bound to the unchanged source/tree/harness plus that corrected artifact hash. Do not reintroduce manual Workspace Shell authority refresh and do not reopen the accepted Operator frontend unless its implementation bytes change.


## 2026-12-04 Windows backend-route diagnosis

The active attempt reached remote-ready, but Windows `wop-live` failed **before frontend startup or worker submission** with:

`WOP_LIVE_BACKEND_UNAVAILABLE:WebException`

Exact cause: Tailscale Serve strips a `--set-path` mount prefix before proxying. The backend requires `/operator-bridge/v1/*`, but the active artifact proxied the mount to bare `http://127.0.0.1:8765`, so the Windows status request arrived at the backend as `/status` and returned 404.

Corrected candidate artifact:

- commit: `906b2cf98b7b3547b17f244506a42c884b5eef9f`
- blob: `c512e37c3ab13d9a732b8edecc416e66ca4b5bdf`
- SHA-256: `e15c4f931ba0c4bcefc11b4a76fc3d79b9736e1feef300aff1a4fc04412848e5`

The proxy target now repeats `${TAILSCALE_PATH}` and the artifact verifies the exact HTTPS status URL before printing `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`.

### Immediate next action

The current authorization is already consumed. Do not mutate the live route manually and do not retry `wop-live`.

Terminate the current Lambda activation with `Ctrl+C` and require:

`DEC2_ACCEPTED_SUCCESSOR_ROLLBACK=PASS`

Only after rollback should the corrected artifact be preflighted and freshly authorized.


## 2026-12-04 rollback verification — FAILED

After Ctrl+C, runtime verification showed the consumed attempt was still live:

- Tailscale Serve: `/operator-bridge/v1 -> http://127.0.0.1:8765`
- backend PID: `68960`
- PostgreSQL PID: `68876`
- ports `8765` and `55437` still listening
- `pg_ctl status` reports the activation PostgreSQL cluster running

### Immediate next action

Reverse only those attempt-owned effects and preserve the existing Jupyter root route. Then verify all activation route/process/port state is clear before preflighting the corrected route artifact.


## 2026-12-04 manual rollback — VERIFIED

Runtime is clean again:

- Jupyter root route preserved: `/ -> http://127.0.0.1:8888`
- `/operator-bridge/v1` absent
- activation ports `8765` and `55437` clear
- activation backend/PostgreSQL processes absent
- activation PostgreSQL cluster stopped

Corrected route artifact remains:

- commit: `906b2cf98b7b3547b17f244506a42c884b5eef9f`
- blob: `c512e37c3ab13d9a732b8edecc416e66ca4b5bdf`
- SHA-256: `e15c4f931ba0c4bcefc11b4a76fc3d79b9736e1feef300aff1a4fc04412848e5`

### Next safe action

Verify/download that exact artifact, run `bash -n`, then run it with `WORKSPACE_ACTIVATION_PREFLIGHT_ONLY=1`. Do not obtain a fresh live authorization until preflight-only PASS is observed.


## 2026-12-04 corrected route artifact preflight — PASS

Verified artifact:

- commit: `906b2cf98b7b3547b17f244506a42c884b5eef9f`
- blob: `c512e37c3ab13d9a732b8edecc416e66ca4b5bdf`
- SHA-256: `e15c4f931ba0c4bcefc11b4a76fc3d79b9736e1feef300aff1a4fc04412848e5`

Observed:

- exact source/tree/frontend preflight PASS
- candidate baseline/path PASS
- Tailscale host/operator/Jupyter/Funnel PASS
- Psycopg 3.3.9 PASS
- `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS`
- `DEC2_PREFLIGHT_ONLY=PASS`

No `ATTEMPT_STARTED` occurred and no authorization was consumed.

### Next safe action

Obtain a fresh explicit `ONE_BOUNDED_ATTEMPT` authorization bound exactly to source `4ff562913b5fbfccf6a2c61db43a94440ce70367`, tree `233530446761a81dfb072c541ae9d0607c3a9a86`, harness `ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a`, and artifact SHA-256 `e15c4f931ba0c4bcefc11b4a76fc3d79b9736e1feef300aff1a4fc04412848e5`.


## 2026-12-04 corrected-route live authorization — PRESENT

Fresh single-use authorization:

`AUTHORIZE_DEC4_ACCEPTED_SUCCESSOR_INSTANT_V0_LIVE_ACTIVATION`

Bound exactly to:

- source: `workspace-control@4ff562913b5fbfccf6a2c61db43a94440ce70367`
- tree: `233530446761a81dfb072c541ae9d0607c3a9a86`
- harness: `ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a`
- artifact SHA-256: `e15c4f931ba0c4bcefc11b4a76fc3d79b9736e1feef300aff1a4fc04412848e5`
- scope: `ONE_BOUNDED_ATTEMPT`

### Next safe action

Run exactly one HUMAN_TERMINAL live attempt with the already preflighted corrected artifact. Require:

1. `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS`
2. `DEC2_ONE_BOUNDED_ATTEMPT_STARTED=...`
3. `DEC2_TAILSCALE_HTTPS_STATUS_PREFLIGHT=PASS`
4. `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`

Only then run `wop-live 4ff562913b5fbfccf6a2c61db43a94440ce70367` on Windows.


## 2026-12-04 corrected-route active attempt — REMOTE READY

Observed in order:

- `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS`
- `DEC2_ONE_BOUNDED_ATTEMPT_STARTED=2026-12-04T01:15:23Z`
- `DEC2_POSTGRES_READY=PASS`
- `INSTANT_V0_SMOKE_INITIALIZED=PASS`
- `DEC2_PERSISTENT_BACKEND_LOCAL_READY=PASS`
- `DEC2_TAILSCALE_PRIVATE_ROUTE_READY=PASS`
- `DEC2_TAILSCALE_HTTPS_STATUS_PREFLIGHT=PASS`
- `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`

The Dec-4 one-bounded authorization is consumed.

### Next safe action

Keep the Lambda terminal running. On Windows run:

`wop-live 4ff562913b5fbfccf6a2c61db43a94440ce70367`

Require `WOP_LIVE_ONLINE=PASS`, then perform exactly one `Ctrl+Space -> Ctrl+V -> human Enter` submission. Firefox must minimize immediately after Enter. Do not submit twice.


## 2026-12-04 Windows wop-live — NOT ONLINE YET

Exact source `4ff562...` materialized and the accepted-successor frontend remains bound to blob `ebaeec...`; historical A7 is not active.

Observed Windows markers stop at:

- `WOP_LIVE_MUTABLE_TOOL_CACHE_CLEARED=PASS`
- `WORKSPACE_OPERATOR_DEV_OFFLINE=PASS`
- `WORKSPACE_OPERATOR_BUILD_CACHE=HIT`

Not yet observed:

- `WORKSPACE_OPERATOR_BROWSER_ADAPTER_CONNECTED=PASS`
- `WORKSPACE_OPERATOR_HOTKEY_REGISTERED=PASS`
- `WOP_LIVE_ONLINE=PASS`

A Ctrl+Space press before online had no effect and produced no worker submission. Diagnose the current Windows process/runtime state read-only; do not press the hotkey again or start a second wop-live instance yet.


## 2026-12-04 Windows frontend start failure — exact root cause

This was **not A7**. The live checkout remained the accepted-successor source `4ff562913b5fbfccf6a2c61db43a94440ce70367` with frontend blob `ebaeec...`.

The frontend failed before hotkey registration because `Ensure-WebExt` let native `npm install` stdout escape into the PowerShell function output stream. Therefore `$webExt = Ensure-WebExt ...` captured npm output plus the intended path, and nested `Split-Path` failed at line 462.

No `WOP_LIVE_ONLINE=PASS`, hotkey registration, clipboard delivery, Enter, or worker submission occurred.

### Repair PR

- PR: **#775**
- head: `deca8b9e4e28555338b669c0f9c09bf5d07264f5`
- new frontend blob: `64edc1e446d185a969c3dc055cadbd77acc79613`
- changed paths: 2
- UX behavior unchanged; historical A7 not reintroduced
- executable regression added for noisy npm output

Because frontend bytes changed, PR #775 requires validation + fresh authority-sensitive review and a new exact source/harness binding before another live activation.


## 2026-12-04 post-web-ext-failure rollback — VERIFIED

The consumed Dec-4 attempt is fully clean:

- activation PostgreSQL already stopped
- `/operator-bridge/v1` absent
- Jupyter `/ -> http://127.0.0.1:8888` preserved
- ports `55437` and `8765` clear (`ACTIVATION_CLEAN`)

No live activation state remains. PR #775 validation/review is now the only path forward before any new source/harness binding.


## 2026-12-04 PR #775 regression-harness diagnosis

The two local regression failures were test-fixture failures, not repaired-frontend failures:

1. normal PowerShell has no `RUNNER_TEMP`; harness now falls back to `TEMP` / system temp;
2. the fixture's `DevCheckout` inherited a local temp-repository origin, so isolated `wop-live` could not exact-fetch the PR head. The fixture now rebinds to the actual source repository origin.

The candidate is now internally coherent:

- head: `677e2cc90b7acc0d42bd9aad3f41636da620b40d`
- base: `83a1f1de79d02f4b6af57c3dfb4c05d13df1c37e`
- tree: `b219f7a1132416e2708d0e0fbb676934ebb2402c`
- frontend: `64edc1e446d185a969c3dc055cadbd77acc79613`
- wrapper: `37d5a1ad0b5f89c6d3db68ead278514b8f7a164e`
- installer: `3534aa06512350bdeb935ce9630490b10bfb58f3`
- regression: `baf306d2f6ab4c4ff7d64da7d1ad4b07aadc3501`
- changed paths: 4

The wrapper and installed driver now bind the repaired frontend blob, so candidate exact-source verification can succeed without reintroducing A7.

Lambda exact-head validation run: `47244086115` (queued at checkpoint time).


## 2026-12-04 PR #775 accepted, merged, and rebound

- independent review: `NO_BLOCKING_FINDING` comment `7422918626`
- consumption receipt: `7422922683`
- merged source: `43b52a791dd0cf1c6d64cf0ae55306d070ad374b`
- source tree: `573396479e017dc142d3d4bb22f8debfe88df0b8`
- repaired frontend blob: `c3b8213a83e36da760ec8bec839081af4246f384`
- new activation artifact commit: `4f96113b6b5a5ba0ffc44efc6b7408192f3a44e2`
- artifact blob: `ed5e962a06c9539e06b324cad12e2469f63baa81`
- artifact SHA-256: `6b5326554cbf9ac6eaf8a9eb8bca71f8613e7a07ba097b7101e414e781ed802f`

No live activation authority is carried forward. All prior bounded authorizations are consumed.

### Next safe action

Download the exact new artifact, verify its SHA-256, run `bash -n`, then execute with `WORKSPACE_ACTIVATION_PREFLIGHT_ONLY=1`. Require `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS` and `DEC2_PREFLIGHT_ONLY=PASS` before requesting any fresh live authorization.


## 2026-12-04 repaired-source artifact preflight — PASS

Verified:

- artifact SHA-256: `6b5326554cbf9ac6eaf8a9eb8bca71f8613e7a07ba097b7101e414e781ed802f`
- source: `43b52a791dd0cf1c6d64cf0ae55306d070ad374b`
- tree: `573396479e017dc142d3d4bb22f8debfe88df0b8`
- frontend: `c3b8213a83e36da760ec8bec839081af4246f384`
- `DEC2_EXACT_SOURCE_PREFLIGHT=PASS`
- `DEC2_CANDIDATE_PATH_ABSENT=PASS`
- `DEC2_TAILSCALE_JUPYTER_BASELINE=PASS`
- `DEC2_TAILSCALE_FUNNEL_DISABLED=PASS`
- `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS`
- `DEC2_PREFLIGHT_ONLY=PASS`

No `DEC2_ONE_BOUNDED_ATTEMPT_STARTED` marker appeared. No live authorization was consumed.

### Next safe action

Obtain a fresh exact one-bounded authorization bound to the source/tree/frontend/artifact identities above. Do not begin live activation before it is present.


## 2026-12-04 fresh repaired-successor live authorization

Fresh explicit authorization received:

`AUTHORIZE_DEC4_REPAIRED_SUCCESSOR_INSTANT_V0_LIVE_ACTIVATION source=workspace-control@43b52a791dd0cf1c6d64cf0ae55306d070ad374b tree=573396479e017dc142d3d4bb22f8debfe88df0b8 harness=c3b8213a83e36da760ec8bec839081af4246f384 artifact_sha256=6b5326554cbf9ac6eaf8a9eb8bca71f8613e7a07ba097b7101e414e781ed802f ONE_BOUNDED_ATTEMPT`

This authorization is single-use and becomes consumed exactly when `DEC2_ONE_BOUNDED_ATTEMPT_STARTED` appears.

### Next safe action

Run exactly once from the Lambda HUMAN_TERMINAL:

`bash ~/dec4_accepted_successor_activation.sh`

Require `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS` before `DEC2_ONE_BOUNDED_ATTEMPT_STARTED`. If `DEC2_TAILSCALE_HTTPS_STATUS_PREFLIGHT=PASS` and `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS` appear, leave the terminal running and continue with the reviewed Windows `wop-live 43b52a791dd0cf1c6d64cf0ae55306d070ad374b` path.


## 2026-12-04 repaired-successor live attempt — REMOTE READY

Authorization consumed at `2026-12-04T21:46:27Z`.

Verified before remote-ready:

- source `43b52a791dd0cf1c6d64cf0ae55306d070ad374b`
- tree `573396479e017dc142d3d4bb22f8debfe88df0b8`
- frontend `c3b8213a83e36da760ec8bec839081af4246f384`
- `DEC2_POSTGRES_SERVER_PREFLIGHT=PASS`
- `DEC2_POSTGRES_READY=PASS`
- `INSTANT_V0_SMOKE_INITIALIZED=PASS`
- `DEC2_PERSISTENT_BACKEND_LOCAL_READY=PASS`
- `DEC2_TAILSCALE_PRIVATE_ROUTE_READY=PASS`
- `DEC2_TAILSCALE_HTTPS_STATUS_PREFLIGHT=PASS`
- `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`

Keep the Lambda terminal running. On Windows run `wop-live 43b52a791dd0cf1c6d64cf0ae55306d070ad374b`; require `WOP_LIVE_ONLINE=PASS` before exactly one Ctrl+Space -> Ctrl+V -> human Enter submission.


## 2026-12-04 Windows installed-driver version skew

The exact source checkout succeeded, but the pre-existing installed current-user `wop-driver.ps1` rejected repaired frontend `c3b8213a...` before frontend startup. The reviewed installer at source `43b52a79...` already embeds that repaired gate.

No hotkey, clipboard, Enter, or worker submission occurred. The Lambda attempt remains at REMOTE_READY and must stay running.

Next: reinstall only the owned Windows command driver from the exact materialized checkout, verify it, and do not invoke a second `wop-live` until client-retry admissibility is confirmed.


## 2026-12-04 client-retry authority gate

The current Lambda `ONE_BOUNDED_ATTEMPT` remains active at REMOTE_READY and must not be restarted. The first Windows `wop-live` invocation failed before frontend startup because the installed command driver was stale.

Because the artifact's Windows handoff labeled the `wop-live` action "exactly once," a second client launch is treated fail-closed: reinstall/verify the exact reviewed driver first, then obtain explicit authorization for one Windows client retry within the existing server attempt. This does not authorize or require another Lambda activation attempt.


## 2026-12-04 reviewed Windows driver reinstall — PASS

Verified exact checkout `43b52a79...`, installer blob `b4ae2668...`, and `WORKSPACE_OPERATOR_COMMANDS_INSTALLED=PASS`. The subsequent `Select-String` failure was only command syntax: the file path was interpreted as the regex pattern. Re-run with explicit `-Path` and `-Pattern`; do not invoke `wop-live` yet.


## 2026-12-04 Windows client retry authorized

Installed reviewed driver verification passed: `c3b8213a83e36da760ec8bec839081af4246f384` is present in the installed acceptance gate.

Fresh explicit authorization:

`AUTHORIZE_DEC4_WINDOWS_CLIENT_RETRY_WITHIN_ACTIVE_ATTEMPT source=workspace-control@43b52a791dd0cf1c6d64cf0ae55306d070ad374b frontend=c3b8213a83e36da760ec8bec839081af4246f384 ONE_WOP_LIVE_RETRY NO_NEW_SERVER_ATTEMPT ONE_HUMAN_SUBMISSION`

Run `wop-live 43b52a791dd0cf1c6d64cf0ae55306d070ad374b` exactly once while the existing Lambda attempt remains at REMOTE_READY. Do not press Ctrl+Space until `WOP_LIVE_ONLINE=PASS`.


## 2026-12-04 repaired attempt timeout / rollback — PASS

The active server attempt expired before Windows came online:

- `DEC2_ACCEPTED_SUCCESSOR_ERROR=DURABLE_COMPLETION_TIMEOUT`
- rollback began `2026-12-04T22:08:20Z`
- `DEC2_ACCEPTED_SUCCESSOR_ROLLBACK=PASS`
- candidate branch remained `dfe79d8e2189a2936a3eb630a3e8dd554a0055f4`; no worker result was submitted

The prior Windows client-retry authorization is moot because it was scoped to this now-ended server attempt.

### Next safe action

Run only the reviewed source-only Windows path:

`wop-live 43b52a791dd0cf1c6d64cf0ae55306d070ad374b -VerifySourceOnly`

Require exact source and frontend blob plus `WOP_LIVE_ISOLATED_SOURCE_VERIFICATION=PASS`. This exits before backend contact/frontend startup. Do not run ordinary `wop-live` and do not start a new Lambda attempt yet.


## 2026-12-04 second repaired live attempt authorized

`AUTHORIZE_DEC4_REPAIRED_SUCCESSOR_SECOND_LIVE_ATTEMPT source=workspace-control@43b52a791dd0cf1c6d64cf0ae55306d070ad374b tree=573396479e017dc142d3d4bb22f8debfe88df0b8 harness=c3b8213a83e36da760ec8bec839081af4246f384 artifact_sha256=6b5326554cbf9ac6eaf8a9eb8bca71f8613e7a07ba097b7101e414e781ed802f ONE_BOUNDED_ATTEMPT WINDOWS_PREVERIFIED`

Windows source-only verification already passed exact source, wrapper, repaired frontend, and isolated-source checks. Start the Lambda artifact exactly once; when REMOTE_READY appears, immediately run ordinary `wop-live 43b52a791dd0cf1c6d64cf0ae55306d070ad374b` and wait for `WOP_LIVE_ONLINE=PASS` before one human submission.
