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
- Current stage: calibration_probe_repair

## Current repair state

- Draft repair PR: #725
- Repair branch: `workspace-reasoning-economy-probe-repair-v1`
- Current candidate head: `67fd640a6e76c8f0ed2e8bb06834b834ebead3df`
- No-auth validation #661 / run `46296284050`: executing
- Root cause already isolated without auth: model catalog lacked a valid instruction source
- Device authorization used by repair validation: none
- Model inference used by repair validation: none

## Repair mutation scope

- `tasks/active/workspace-reasoning-economy-v1.json`
- `tasks/active/workspace-reasoning-economy-v1.md`
- `.github/workflows/lambda-ci-workspace-control-codex-bootstrap.yml`
- `.github/workflows/lambda-ci-workspace-control-validation.yml`
- `scripts/lambda_ci_v3_workspace_control_codex_zero_tool_probe_v1.py`
- `tests/test_lambda_ci_v3_workspace_control_codex_zero_tool_probe.py`
- `scripts/lambda_ci_v3_workspace_control_codex_calibration_v1.py`
- `tests/test_workspace_reasoning_economy_codex_runtime.py`

## Next safe action

On repair PR #725, add the minimal Codex 0.155.1-compatible instruction source to _tool_free_model_catalog in scripts/lambda_ci_v3_workspace_control_codex_calibration_v1.py, assert it in the existing zero-tool probe tests, and rerun the credential-free checksum-pinned integration validation. Do not request device authorization, run calibration inference, activate trusted workflow, or modify unrelated runtime.

## Remaining work

- Create a bounded repair branch from verified workspace-control main e31f9c6ab5e636d610289cb041acaed9332d9521.
- Make the zero-tool probe report bounded/redacted app-server startup diagnostics instead of suppressing stderr.
- Add a true no-auth pinned-runtime integration gate to Workspace Control Validation that downloads Codex 0.155.1, verifies sha256:a0ef8b2debc3bf747e07b1a039354de31300ac0dcc2276498ba281470b5d9115, and executes the loopback probe.
- Refactor the calibration workflow so checksum-pinned runtime/config preparation and zero-tool probe complete before any job-scoped ChatGPT device authorization.
- Iterate only through unauthenticated PR validation until the pinned-runtime zero-tool probe passes; do not request a Codex/ChatGPT device login during repair validation.
- Request fresh independent authority-sensitive review of the exact repair head before merge/activation.
- After review/merge/trusted-workflow refresh, issue exactly one fresh calibration attempt; device authorization is allowed only after the unauthenticated probe has already passed.
- Collect the calibration receipt and close the task from durable evidence.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-reasoning-economy-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
