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
- Remote checkpoint: 92ecec83b0518ccbfa1f50399e4165f1e9b63901
- Remote verified: true

## Next safe action

Request a fresh independent authority-sensitive review of PR #747 after the post-validation task/handoff synchronization head itself passes exact-head validation. Do not merge or mutate production before the exact review disposition is consumed.

## Remaining work

- Obtain fresh independent authority-sensitive review of the exact validated PR head and consume the disposition.
- Merge only the exact reviewed head after NO_BLOCKING_FINDING is consumed.
- Deploy reviewed front-door runtime while preserving the existing candidate-write root, bootstrap/refresh the exact task-state snapshot, and verify persistent services against the expected SHA.
- Refresh the existing ChatGPT Workspace Control app tools because QUERY_STATUS adds task_state_sha; preserve app identity.
- Verify live QUERY_STATUS returns current MTH602 state plus the exact active task_state_sha.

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
