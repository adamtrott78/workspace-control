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

## Goal

Complete the bounded, security-reviewed Workspace Control Codex allowance calibration using ChatGPT Plus authentication, exactly one real low-reasoning model action, official before/after Codex telemetry, and a redacted durable receipt; then close out what can and cannot be concluded about Codex allowance consumption without widening authority or touching scientific runtime state.

## Repair branch / PR

- PR: #725
- Branch: `workspace-reasoning-economy-probe-repair-v1`
- Current candidate head: `b1e13390eb137a205d6b265029717c35753fafb0`
- In-flight no-auth validation: Workspace Control Validation #659 / run `46295863940`
- Validation target: older diagnostic head `755b21c84a8ff8f572cafabca142c2f8c90e5f47`
- Device authorization during PR validation: none
- Model inference during PR validation: none

## Repository mutation scope

- `tasks/active/workspace-reasoning-economy-v1.json`
- `tasks/active/workspace-reasoning-economy-v1.md`
- `.github/workflows/lambda-ci-workspace-control-codex-bootstrap.yml`
- `.github/workflows/lambda-ci-workspace-control-validation.yml`
- `scripts/lambda_ci_v3_workspace_control_codex_zero_tool_probe_v1.py`
- `tests/test_lambda_ci_v3_workspace_control_codex_zero_tool_probe.py`

## Recovery checkpoint

- Identity: `workspace-control-pr725:b1e13390eb137a205d6b265029717c35753fafb0`
- Repair PR #725 is draft and current head b1e13390eb137a205d6b265029717c35753fafb0 contains only zero-tool diagnostic/integration-test changes.
- Workspace Control Validation #659 / run 46295863940 is queued against older diagnostic head 755b21c84a8ff8f572cafabca142c2f8c90e5f47.
- No ChatGPT/Codex device authorization or model inference is used by this PR validation path.
- First safe operation after run #659: inspect its result/logs for the exact pinned-runtime startup failure, then repair only the demonstrated defect and validate the current head.

## Next safe action

Create a bounded repair branch from verified main e31f9c6ab5e636d610289cb041acaed9332d9521 and implement the reviewed no-login repair: bounded/redacted zero-tool probe stderr diagnostics; true checksum-pinned Codex 0.155.1 integration execution in PR validation; and calibration workflow ordering that completes runtime setup + zero-tool probe before job-scoped ChatGPT authorization. Use unauthenticated PR validation to diagnose and iterate. Do not activate the trusted workflow, run calibration, or request device authorization until the integration probe passes and the repair receives fresh independent authority-sensitive review.

## Remaining work

- Create a bounded repair branch from verified workspace-control main e31f9c6ab5e636d610289cb041acaed9332d9521.
- Make the zero-tool probe report bounded/redacted app-server startup diagnostics instead of suppressing stderr.
- Add a true no-auth pinned-runtime integration gate to Workspace Control Validation that downloads Codex 0.155.1, verifies sha256:a0ef8b2debc3bf747e07b1a039354de31300ac0dcc2276498ba281470b5d9115, and executes the loopback probe.
- Refactor the calibration workflow so checksum-pinned runtime/config preparation and zero-tool probe complete before any job-scoped ChatGPT device authorization.
- Iterate only through unauthenticated PR validation until the pinned-runtime zero-tool probe passes; do not request a Codex/ChatGPT device login during repair validation.
- Request fresh independent authority-sensitive review of the exact repair head before merge/activation.
- After review/merge/trusted-workflow refresh, issue exactly one fresh calibration attempt; device authorization is allowed only after the unauthenticated probe has already passed.
- Collect the calibration receipt and close the task from durable evidence.

## Blockers / gates

- No blocker before inspecting the current no-auth validation result.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-reasoning-economy-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
