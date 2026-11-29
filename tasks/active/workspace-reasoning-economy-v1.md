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
- Current stage: trusted_workflow_refresh_v4_candidate

## Repair status

- Draft repair PR: #725
- Current validated runtime candidate head before v4 lineage edits: `5befdf3e8814fd47bfd60a8b6994efe421323ac4`
- Workspace Control Validation #669 / run `46299765173`: no-auth pinned Codex integration PASS; overall run failed only on stale trusted-workflow blob binding
- Candidate codex-bootstrap workflow blob: `5946d3c9b9f703dde61b3dd08cb21ff2e6b1feaf`
- Accepted v3 predecessor blob: `59c93edc9fcc498e2ca2d89f6bce6bf0aac104fc`
- Validation workflow blob remains: `ec04237b005491945fc06fe5afb051e12bcd425e`
- Repair validation device logins: 0
- Repair validation real model inferences: 0

## Proven no-login gate

- Pinned Codex 0.155.1 now builds a non-lite Responses request with explicit top-level `tools=[]`.
- The integration probe parses that serialized request in-memory and terminates before transport/model response.
- `test_pinned_codex_runtime_zero_tool_probe_without_auth` passed under Validation #669.
- Live workflow ordering is `prepare runtime -> no-auth probe -> device auth -> one calibration inference`.

## V4 lineage rule

The already-activated v3 refresh is historical and must not be rewritten. The repair requires a new v4 successor from `59c93ed...` to `5946d3c...`, with new review/authority before live refresh.

## Repair mutation scope

- `tasks/active/workspace-reasoning-economy-v1.json`
- `tasks/active/workspace-reasoning-economy-v1.md`
- `.github/workflows/lambda-ci-workspace-control-codex-bootstrap.yml`
- `.github/workflows/lambda-ci-workspace-control-validation.yml`
- `scripts/lambda_ci_v3_workspace_control_codex_zero_tool_probe_v1.py`
- `tests/test_lambda_ci_v3_workspace_control_codex_zero_tool_probe.py`
- `scripts/lambda_ci_v3_workspace_control_codex_calibration_v1.py`
- `tests/test_workspace_reasoning_economy_codex_runtime.py`
- `tests/test_workspace_reasoning_economy_codex_route.py`
- `architecture/lambda-ci-project-workspace-control.v1.json`
- `architecture/lambda-ci-runner-class-catalog.v1.json`
- `architecture/lambda-ci-trusted-workflow-evidence.v1.json`
- `scripts/lambda_ci_v3_reconciler.py`
- `scripts/lambda_ci_v3_workspace_control_codex_workflow_refresh_v4.py`
- `tests/test_lambda_ci_v3_workspace_control_codex_workflow_refresh_v4.py`

## Next safe action

On draft PR #725, preserve v3 history and implement a new v4 trusted-workflow successor from codex-bootstrap blob 59c93edc9fcc498e2ca2d89f6bce6bf0aac104fc to candidate blob 5946d3c9b9f703dde61b3dd08cb21ff2e6b1feaf. Update the exact project/catalog/evidence route bindings, reconciler successor lineage, and new v4 refresh helper/tests only. The validation workflow blob remains ec04237b005491945fc06fe5afb051e12bcd425e. Do not merge, activate, request device authorization, or run calibration. Validate the exact candidate head first.

## Remaining work

- Preserve the already-activated v3 refresh lineage unchanged.
- Create a v4 trusted-workflow refresh candidate whose codex-bootstrap predecessor is 59c93edc9fcc498e2ca2d89f6bce6bf0aac104fc and successor is 5946d3c9b9f703dde61b3dd08cb21ff2e6b1feaf; validation workflow remains unchanged.
- Update only the repository catalog/project/evidence bindings and reconciler lineage needed for that successor; preserve root policy, runner capacity, scientific state, and existing accepted receipts.
- Add fail-closed v4 refresh tests and run exact-head Workspace Control Validation until fully green.
- Obtain a fresh independent authority-sensitive review of the exact final repair head.
- After review, merge and use the designated one-shot reviewed v4 refresh/activation path; do not reuse prior v3 authority.
- Only after trusted workflow v4 postverify passes, issue exactly one final /workspace-codex-calibrate attempt. The no-auth probe must execute and pass before the job requests device authorization.
- Verify exactly one real model action, exact output contract, telemetry, credential cleanup, redacted receipt, and close the task.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-reasoning-economy-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
