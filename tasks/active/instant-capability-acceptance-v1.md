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
- Remote checkpoint: 5985ca6277638d04a94aaf9eb097f276f32b6789
- Remote verified: true

### PADataset

- Intent: read
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: e19d7c535fd825d268f3a43c24ad4ca0d526689e
- Remote verified: true

## Next safe action

Add a pilot-only foreground live wrapper that reuses the already-active PostgreSQL service/database under state key instant-capability-pilot-v1, binds a distinct Tailscale path to port 8766, starts workspace_semantic_execution.capability_pilot serve, proves remote status, and removes only that pilot path/backend on exit. Validate it before requesting human-terminal execution.

## Remaining work

- Add/validate the bounded live pilot wrapper with exact source, candidate-path, PostgreSQL, route-preservation, and cleanup preflight.
- Run the live pilot: AR-06 leaf, AR-07 leaf with one forced replacement, then synthesis.
- Verify actual Workspace Shell receipt IDs emitted by the two leaf workers.
- Apply Scope Closure Gate and stop.

## Blockers / gates

- LIVE_PILOT_WRAPPER_REQUIRED: add and validate one bounded foreground wrapper for isolated port/path startup and cleanup; do not install persistent services.
- HUMAN_TERMINAL_LIVE_ROUTE_GATE: after wrapper validation, the actual Tailscale Serve path and foreground pilot process must be started from the Lambda operator terminal; this is not authority granted by the model.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/instant-capability-acceptance-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
