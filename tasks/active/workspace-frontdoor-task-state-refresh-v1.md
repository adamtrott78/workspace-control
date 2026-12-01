<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-frontdoor-task-state-refresh-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-frontdoor-task-state-refresh-v1
- Title: Workspace Control front-door task-state snapshot refresh v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Eliminate silent stale task projections in the Instant Workspace Control front door by separating candidate-write storage from an exact-SHA, immutable, atomically refreshable task-read snapshot, while preserving existing provenance, UNDECIDED semantics, service sandboxing, and rollback safety.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: workspace-frontdoor-task-state-refresh-v1
- Remote checkpoint: f65cb5dd12270ce77591e4df6b49ea9db64e5cf5
- Remote verified: true

## Next safe action

Implement the bounded front-door task-state read/write split and refresh operator on branch workspace-frontdoor-task-state-refresh-v1, then run exact-head validation before requesting fresh independent authority-sensitive review.

## Remaining work

- Implement separate task-state read root and exact active SHA reporting.
- Implement atomic rollback-capable task-state snapshot refresh and persistent-install bootstrap.
- Add regression tests and fifth-provenance documentation.
- Run exact-head validation and obtain fresh independent authority-sensitive review.
- Merge, deploy reviewed runtime, refresh production task state, and verify live QUERY_STATUS.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-frontdoor-task-state-refresh-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
