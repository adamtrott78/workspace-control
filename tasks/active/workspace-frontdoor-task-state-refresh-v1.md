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
- Remote branch: workspace-frontdoor-task-state-temp-path-hotfix-v1
- Remote checkpoint: 1ec184afc758b336be089738890b3cfbfe182c9e
- Remote verified: true

## Next safe action

After this task/handoff synchronization, require full exact-head validation on PR #749. If SUCCESS, issue a fresh independent authority-sensitive review request for that exact head before merge or production deployment.

## Remaining work

- Validate the final bookkeeping-synchronized hotfix head and issue a fresh authority-sensitive review request bound to its exact tree/blobs.
- Merge only after the hotfix review disposition is NO_BLOCKING_FINDING and consumed.
- Verify the hotfix merge tree exactly matches the reviewed tree.
- Deploy the reviewed front-door runtime while preserving candidate-write state; bootstrap/refresh the exact task-state snapshot and verify persistent services against the expected SHA.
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
