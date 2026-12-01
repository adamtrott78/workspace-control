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
- Remote checkpoint: 77dd11423d3b0900eff4c705b1b38f5cd13574f8
- Remote verified: true

## Next safe action

After this JSON/Markdown synchronization, require full exact-head Workspace Control Validation on the corrected PR #747 head. If SUCCESS, issue a new automated authority-sensitive review request for that exact head and obtain a fresh independent corrected-head disposition before merge or production mutation.

## Remaining work

- Run one full Workspace Control Validation on the final corrected task/handoff synchronization head.
- Create a new automated authority-sensitive review request bound to that exact corrected head/tree/blobs and obtain a fresh independent review.
- Merge only the exact corrected head after NO_BLOCKING_FINDING is consumed.
- Deploy the reviewed front-door runtime while preserving the existing candidate-write root; bootstrap/refresh the exact task-state snapshot and verify persistent services against the expected SHA.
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
