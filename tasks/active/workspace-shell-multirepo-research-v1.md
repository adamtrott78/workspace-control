<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-shell-multirepo-research-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-shell-multirepo-research-v1
- Title: Workspace Shell multi-repo PADataset research access v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Activate the independently reviewed current-main Workspace Shell evidence-mountpoint repair without widening authority, while preserving the existing PADataset target/evidence isolation and exact task/source provenance.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 70bb62215d698044d0304b13dec27f3835e2a963
- Remote verified: true

### PADataset

- Intent: read
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: b7d40dc7f5cc4e217a66ac17f7fbeb5c377a0f52
- Remote verified: true

## Next safe action

Run the existing rollback-capable plugins/workspace-shell/install/upgrade_multirepo_padataset_v1.sh from the exact current authority-state checkout, with workspace-control execution SHA 70bb62215d698044d0304b13dec27f3835e2a963 and PADataset execution SHA 8cdb75f9ca2bf281c05ea56d014949f3e66832a9. Require DURABLE_TASK_BINDINGS=PASS, LOCAL_TASK_AUTHORITY=PASS, and WORKSPACE_SHELL_MULTIREPO_UPGRADE=PASS; then verify exact PADataset git_head.

## Remaining work

- Refresh the clean PADataset execution snapshot to exact paper branch SHA 8cdb75f9ca2bf281c05ea56d014949f3e66832a9 using the existing rollback-capable multirepo upgrader; preserve the historical evidence checkout read-only.
- Require DURABLE_TASK_BINDINGS=PASS, LOCAL_TASK_AUTHORITY=PASS, and WORKSPACE_SHELL_MULTIREPO_UPGRADE=PASS.
- Verify Workspace Shell PADataset git_head equals the exact new SHA and source_dirty=false.
- Regenerate the tracked journal/MTH602 figures from the exact synced data/renderers; no new experiments.

## Blockers / gates

- PR #743 is merged and reviewed, but the installed Workspace Shell runtime has not yet been proven to contain the evidence-mountpoint repair. A GitHub merge is not deployment.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-shell-multirepo-research-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
