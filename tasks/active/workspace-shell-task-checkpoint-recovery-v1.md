<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-shell-task-checkpoint-recovery-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-shell-task-checkpoint-recovery-v1
- Title: Workspace Shell task checkpoint mismatch recovery v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Make TASK_SHA_MISMATCH self-describing so fresh ChatGPT sessions can recover by retrying the exact durable task-authorized checkpoint instead of treating current workspace-control/main as execution authority or requiring manual SHA relay.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: dd49595d5b5afc24e952dbe435bfd8a38b39083a
- Remote verified: true

## Next safe action

Validate the corrected minimal implementation PR head. If successful, request fresh independent authority-sensitive review. Do not merge or deploy yet.

## Remaining work

- Run exact-head Workspace Control validation.
- Request fresh independent authority-sensitive review.
- Merge only after NO_BLOCKING_FINDING is consumed.
- Deploy the exact reviewed Workspace Shell runtime and prove mismatch-retry behavior live.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-shell-task-checkpoint-recovery-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
