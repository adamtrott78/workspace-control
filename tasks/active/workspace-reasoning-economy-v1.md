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
- Current stage: trusted_workflow_refresh_v4

## Current durable checkpoint

- PR #725 reviewed head: `ff462e0884756636aa3bbec77c771d49b91a4ffd`
- Review request: `7261896857`
- NO_BLOCKING_FINDING disposition: `7292998053`
- Automated consumption receipt: `7293001971`
- Merged main: `991e932842c22a0dfd06cf324399d22f742bd32a`
- Exact-head validation: Workspace Control Validation #672 / run `46304953120` PASS
- V4 root activation authority: **not yet created/consumed**

## Next safe action

Create and consume a fresh one-shot REFRESH_WORKSPACE_CONTROL_CODEX_WORKFLOW_V4 root authority for merged main 991e932842c22a0dfd06cf324399d22f742bd32a using the same operator-authority pattern previously used for v3, but recomputing every v4 binding from the live v3 predecessor and reviewed helper. Then run the reviewed v4 helper and exact postverify. Do not reuse v3 authority. Do not request Codex device authorization or run calibration until v4 postverify passes.

## Remaining work

- Create a fresh one-shot REFRESH_WORKSPACE_CONTROL_CODEX_WORKFLOW_V4 operator authority bound to merged main 991e932842c22a0dfd06cf324399d22f742bd32a and the exact live v3 predecessor state; do not reuse v3 authority.
- Run scripts/lambda_ci_v3_workspace_control_codex_workflow_refresh_v4.py and require WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4=PASS plus postverify PASS while preserving root policy, capacity, GPU, scientific state, and validation workflow.
- Only after trusted workflow v4 postverify passes, issue exactly one final /workspace-codex-calibrate attempt. The credential-free pinned-runtime zero-tool probe must pass before device authorization.
- Verify exactly one real model action, exact output contract, telemetry, credential cleanup, redacted receipt, and close the task.

## Hard gates

- Do not reuse the consumed v3 authority.
- Do not widen root policy, runner capacity, GPU/scientific authority, or validation-workflow trust.
- Do not request Codex device authorization or run calibration until v4 refresh and postverify both PASS.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue durable task `workspace-reasoning-economy-v1` from:
- `tasks/active/workspace-reasoning-economy-v1.json`
- `tasks/active/workspace-reasoning-economy-v1.md`

Recover exact Git/runtime state, follow `next_safe_action`, and fail closed on missing authority/provenance.
