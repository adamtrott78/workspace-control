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

Prove ordinary ChatGPT Instant workers can reliably perform realistic multi-step Workspace work through durable semantic execution, Workspace Control, Workspace Shell, GitHub/Lambda runner lanes, and independent validation; convert recurrent integration failures into cheap deterministic regressions before Codex production integration.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: instant-capability-acceptance-v1
- Remote checkpoint: be243f6b383ac573a6ae9448d3334b8b06489123
- Remote verified: true

### PADataset

- Intent: read

## Next safe action

Run exact-head deterministic tests for the worker-result parser and packet compiler hardening, then expand the receiver regression catalog before any live capability canary.

## Remaining work

- Validate and review receiver-contract hardening.
- Detect and repair stale front-door status projection.
- Build and run realistic multi-worker DAG canaries including worker replacement.
- Build Workspace Shell and trusted-runner capability canaries.
- Run fault injection and session-aging experiments.
- Run soak acceptance; later run research-engine realistic stress work after separate WS compatibility acceptance.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/instant-capability-acceptance-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
