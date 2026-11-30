<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-reasoning-economy-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-reasoning-economy-v1
- Title: Workspace Reasoning Economy / Codex Allowance Calibration v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Complete the bounded, security-reviewed Workspace Control Codex allowance calibration using ChatGPT Plus authentication, exactly one real low-reasoning model action, official before/after Codex telemetry, and a redacted durable receipt; then close out what can and cannot be concluded about Codex allowance consumption without widening authority or touching scientific runtime state.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 991e932842c22a0dfd06cf324399d22f742bd32a
- Remote verified: true

## Next safe action

Create and consume a fresh one-shot REFRESH_WORKSPACE_CONTROL_CODEX_WORKFLOW_V4 root authority for merged main 991e932842c22a0dfd06cf324399d22f742bd32a using the same operator-authority pattern previously used for v3, but recomputing every v4 binding from the live v3 predecessor and reviewed helper. Then run the reviewed v4 helper and exact postverify. Do not reuse v3 authority. Do not request Codex device authorization or run calibration until v4 postverify passes.

## Remaining work

- Create a fresh one-shot REFRESH_WORKSPACE_CONTROL_CODEX_WORKFLOW_V4 operator authority bound to merged main 991e932842c22a0dfd06cf324399d22f742bd32a and the exact live v3 predecessor state; do not reuse v3 authority.
- Run scripts/lambda_ci_v3_workspace_control_codex_workflow_refresh_v4.py and require WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4=PASS plus postverify PASS while preserving root policy, capacity, GPU, scientific state, and validation workflow.
- Only after trusted workflow v4 postverify passes, issue exactly one final /workspace-codex-calibrate attempt. The credential-free pinned-runtime zero-tool probe must pass before device authorization.
- Verify exactly one real model action, exact output contract, telemetry, credential cleanup, redacted receipt, and close the task.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-reasoning-economy-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
