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
- Remote checkpoint: 29064e6c475564b9f673fb00d880d6a2adaaffc5
- Remote verified: true

### PADataset

- Intent: read
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: e19d7c535fd825d268f3a43c24ad4ca0d526689e
- Remote verified: true

## Next safe action

HUMAN_TERMINAL: on Lambda, materialize exact workspace-control@29064e6c475564b9f673fb00d880d6a2adaaffc5 and run scripts/instant_capability_pilot_live.sh 29064e6c475564b9f673fb00d880d6a2adaaffc5 in the foreground. After PILOT_HUMAN_TERMINAL_REMOTE_READY=PASS, on Windows materialize the same exact source with wop-live -VerifySourceOnly, then launch that exact run-live-wop.ps1 with OperatorBridgeUrl=https://gokhan-lambda-vector.tailca6171.ts.net/instant-pilot. Require WOP_LIVE_ONLINE=PASS before servicing Ctrl+Space -> Ctrl+V -> human Enter cycles. Do not start a second pilot attempt if this one crosses live startup and then fails; checkpoint evidence first.

## Remaining work

- Run the live pilot: AR-06 leaf, AR-07 generation-0 leaf with automatic forced replacement, AR-07 generation-1 replacement, then synthesis.
- Verify actual Workspace Shell receipt IDs emitted by the two leaf workers and immutable candidate/source bindings.
- Verify the accepted persistent backend and Jupyter route remain intact after pilot cleanup.
- Apply Scope Closure Gate and stop.

## Blockers / gates

- HUMAN_TERMINAL_LIVE_ROUTE_GATE: start the exact merged foreground wrapper from the Lambda operator terminal and the exact accepted Windows Operator frontend against the temporary /instant-pilot route. No model-side tool can substitute for these physical terminal/browser actions.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/instant-capability-acceptance-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
