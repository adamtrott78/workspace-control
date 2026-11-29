<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-reasoning-economy-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-reasoning-economy-v1
- Title: Workspace Reasoning Economy / Codex Allowance Calibration v1
- Status: BLOCKED
- Capsule schema: v2
- Current stage: calibration_probe_repair_gate

## Goal

Complete the bounded, security-reviewed Workspace Control Codex allowance calibration using ChatGPT Plus authentication, exactly one real low-reasoning model action, official before/after Codex telemetry, and a redacted durable receipt; then close out what can and cannot be concluded about Codex allowance consumption without widening authority or touching scientific runtime state.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: ac958a51f374f1056ec65835d1ea893d39c6c722
- Remote verified: true

## Latest calibration evidence

- Actions run: `46294494079`
- Job: `141445273335`
- Job-scoped ChatGPT device authorization: PASS
- Zero-tool behavioral probe: FAIL at `app_server_closed:initialize`
- Real calibration inference: NOT RUN / skipped
- Calibration receipt: NOT CREATED
- Job-scoped credential cleanup: PASS
- Operator consequence: the login occurred before a credential-free runtime gate that could fail.

## Next safe action

STOP calibration retries. Run 46294494079 proved the current zero-tool probe fails pre-inference at app-server initialize after forcing an unnecessary human device login. Current authority allows mutation only of this task capsule and handoff, not calibration code/workflow. The next executable action requires separately reviewed implementation authority: repair the zero-tool probe for checksum-pinned Codex 0.155.1, add an actual pinned-runtime integration test, move the credential-free zero-tool probe before device authorization, and preserve bounded/redacted startup diagnostics. Do not request another ChatGPT device login until that unauthenticated probe passes on the trusted runtime. After review/merge/trusted-workflow refresh, resume with exactly one calibration attempt.

## Remaining work

- Do not rerun /workspace-codex-calibrate on the current trusted workflow.
- Under separately reviewed implementation authority, correct the zero-tool probe path and add a true integration test that launches checksum-pinned Codex 0.155.1 rather than only testing command construction/mocks.
- Move the no-auth zero-tool behavioral probe ahead of job-scoped ChatGPT device authorization so probe/runtime failures do not consume operator login effort.
- Capture bounded/redacted probe stderr or equivalent startup diagnostics so app-server startup failures are attributable without exposing credentials.
- Keep the probe credential-free and loopback-only; require exact tools=[] before any authenticated calibration path is entered.
- After the corrected implementation is independently reviewed, validated, merged, and trusted-workflow lineage refreshed, run the unauthenticated probe first. Only if it passes may a single fresh calibration command request device authorization and exactly one real model action.
- Then collect the calibration receipt artifact and record exact run ID, job ID, artifact ID/digest, before/after telemetry, and bounded interpretation.
- Update this JSON capsule and regenerate the Markdown handoff from durable evidence.

## Blockers / gates

- Zero-tool behavioral probe is not runtime-validated against checksum-pinned Codex 0.155.1: run 46294494079 failed with app_server_closed:initialize before inference.
- Current task mutation scope is limited to the task capsule and derived handoff; a code/workflow correction requires separately reviewed implementation authority. No retry is authorized until that correction exists.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-reasoning-economy-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
