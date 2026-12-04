<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-shell-task-checkpoint-recovery-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-shell-task-checkpoint-recovery-v1
- Title: Workspace Shell task checkpoint mismatch recovery v1
- Status: COMPLETE
- Capsule schema: v2

## Goal

Make TASK_SHA_MISMATCH self-describing so fresh ChatGPT sessions can recover by retrying the exact durable task-authorized checkpoint instead of treating current workspace-control/main as execution authority or requiring manual SHA relay.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 2eeeeb97b1fb6c8fab2b962feef5d4c41a4c5003
- Remote verified: true

## Next safe action

Task complete. Return to the owning DQNGuard archival/PADataset workflow; do not modify scientific task state or durable repository checkpoints as part of this completed recovery task.

## Remaining work

- None.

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
