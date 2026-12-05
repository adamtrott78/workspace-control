<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/instant-capability-acceptance-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: instant-capability-acceptance-v1
- Title: Instant capability, reliability, and receiver-contract acceptance v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Prove, with one bounded real-workload pilot, that ordinary ChatGPT Instant workers can collaborate through the existing durable semantic-execution system and important existing tool surfaces without transcript reconstruction or premature completion; preserve exact authority/provenance and stop after the pilot unless evidence justifies a separate expansion.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: cd399822ee7e510d13d654137d11677a71f68906
- Remote verified: true

### PADataset

- Intent: read
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: e19d7c535fd825d268f3a43c24ad4ca0d526689e
- Remote verified: true

## Next safe action

HUMAN_TERMINAL: first stop the still-running failed Lambda foreground pilot with Ctrl+C and require its cleanup to preserve Jupyter and /operator-bridge/v1. Then materialize exact workspace-control@cd399822ee7e510d13d654137d11677a71f68906 and run scripts/instant_capability_pilot_live.sh cd399822ee7e510d13d654137d11677a71f68906 in the foreground. Require PILOT_DURABLE_STATE_RESUME=PASS, PILOT_TAILSCALE_ORIGIN_READY=PASS, PILOT_HUMAN_TERMINAL_REMOTE_READY=PASS, and PILOT_BACKEND=https://gokhan-lambda-vector.tailca6171.ts.net:8443. On Windows materialize the same exact source with wop-live -VerifySourceOnly, then launch run-live-wop.ps1 with OperatorBridgeUrl=https://gokhan-lambda-vector.tailca6171.ts.net:8443. Require WOP_LIVE_ONLINE=PASS before servicing worker cycles.

## Remaining work

- Stop/clean the first failed foreground Lambda pilot if it is still running, then launch the corrected exact source cd399822ee7e510d13d654137d11677a71f68906; require safe durable-state resume and the dedicated HTTPS :8443 origin.
- Launch the unchanged accepted Windows frontend from exact source cd399822ee7e510d13d654137d11677a71f68906 with OperatorBridgeUrl=https://gokhan-lambda-vector.tailca6171.ts.net:8443 and require WOP_LIVE_ONLINE=PASS.
- Run the live pilot: AR-06 leaf, AR-07 generation-0 leaf with automatic forced replacement, AR-07 generation-1 replacement, then synthesis.
- Verify actual Workspace Shell receipt IDs emitted by the two leaf workers and immutable candidate/source bindings.
- Verify the accepted persistent backend and Jupyter route remain intact after pilot cleanup.
- Apply Scope Closure Gate and stop.
- DEFERRED_FOLLOWUP: normal wop-live startup currently clears the pinned web-ext 10.8.0 cache, causing an npm reinstall on each live launch. Optimize only after the pilot, preserving the provenance/integrity invariant.

## Blockers / gates

- HUMAN_TERMINAL_CORRECTED_LIVE_RETRY_GATE: stop the first foreground Lambda pilot so its temporary :443 /instant-pilot route and process clean up, then launch the corrected exact source cd399822ee7e510d13d654137d11677a71f68906. The corrected wrapper must report PILOT_DURABLE_STATE_RESUME=PASS and PILOT_HUMAN_TERMINAL_REMOTE_READY=PASS before Windows launch.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/instant-capability-acceptance-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
