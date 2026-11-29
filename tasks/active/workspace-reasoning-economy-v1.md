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

## No-login repair milestone

- Pinned Codex 0.155.1 no-auth integration probe: PASS under Validation #669 / run `46299765173`.
- Exact serialized model request includes top-level `tools=[]`.
- Repair validation device logins: 0.
- Repair validation real model inferences: 0.
- Runtime debugging is complete; remaining work is trusted-workflow lineage/review/activation.

## Current v4 lineage state

- Draft repair PR: #725
- PR frozen head: `3afd585fbe042ca162b2d3e9810061908d947bfe`
- Exact-head Validation #671 / run `46300777866`: queued at checkpoint
- Historical v3 workflow blob: `59c93edc9fcc498e2ca2d89f6bce6bf0aac104fc`
- Current/v4 candidate workflow blob: `5946d3c9b9f703dde61b3dd08cb21ff2e6b1feaf`
- Validation workflow blob unchanged: `ec04237b005491945fc06fe5afb051e12bcd425e`
- Scratch successor branch: `workspace-reasoning-economy-v4-fix-v1`
- Scratch successor head: `b310b1e55215a8372868f5f764f638a3b7605b13`
- Scratch successor fixes the residual v4 receipt order to predecessor=v3 and active=v4 without moving the PR while #671 is pending.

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
- `scripts/lambda_ci_v3_workspace_control_codex_workflow_refresh_v3.py`
- `tests/test_lambda_ci_v3_workspace_control_codex_workflow_refresh_v3.py`

## Recovery checkpoint

- Identity: `workspace-control-pr725:3afd585fbe042ca162b2d3e9810061908d947bfe`
- PR #725 is intentionally frozen at 3afd585fbe042ca162b2d3e9810061908d947bfe while Workspace Control Validation #671 / run 46300777866 is queued under its exact-head gate.
- Static review found the v4 helper still had PRIOR_REFRESH_ACTIVE and REFRESH_ACTIVE reversed because an earlier string replacement re-matched its own edit.
- Scratch successor branch workspace-reasoning-economy-v4-fix-v1 was created from the exact PR head and advances to b310b1e55215a8372868f5f764f638a3b7605b13.
- Scratch successor changes exactly the v4 receipt binding block to PRIOR=v3 and ACTIVE=v4; all previously applied v3/current blob semantic decoupling remains intact.
- Do not move PR #725 until #671 reaches terminal state; then promote scratch successor under expected-SHA lease and validate the promoted exact head.

## Next safe action

Wait for Workspace Control Validation #671 / run 46300777866 to reach terminal state while keeping PR #725 fixed at 3afd585fbe042ca162b2d3e9810061908d947bfe. Then fast-forward PR branch workspace-reasoning-economy-probe-repair-v1 under expected-SHA lease to scratch successor b310b1e55215a8372868f5f764f638a3b7605b13, which corrects the residual v4 receipt swap without changing any other repair semantics. Run exact-head validation on the promoted head. No auth, inference, merge, or activation.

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
