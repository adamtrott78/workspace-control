<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-reasoning-economy-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-reasoning-economy-v1
- Title: Workspace Reasoning Economy / Codex Allowance Calibration v1
- Status: NEEDS_USER_DECISION
- Capsule schema: v2

## Goal

Complete the bounded, security-reviewed Workspace Control Codex allowance calibration using ChatGPT Plus authentication, exactly one real low-reasoning model action, official before/after Codex telemetry, and a redacted durable receipt; then close out what can and cannot be concluded about Codex allowance consumption without widening authority or touching scientific runtime state.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 7740e2faddd459312233414eb473cf5cfc0f60bf
- Remote verified: true

## Next safe action

User-only gate: explicitly choose AUTHORIZE_ONE_NEW_CALIBRATION_QUANTUM or HOLD_NO_FURTHER_INFERENCE. Until that decision exists, do not run Codex device authorization or any calibration/model action. If authorized, verify PR #590 exact head e9de963b300b94d9c21dfa9c0b35246669b48546 and the active v6 receipt before issuing exactly one calibration command.

## Remaining work

- Obtain an explicit user decision: AUTHORIZE_ONE_NEW_CALIBRATION_QUANTUM or HOLD_NO_FURTHER_INFERENCE.
- If and only if explicitly authorized, first re-verify PR #590 remains at exact head e9de963b300b94d9c21dfa9c0b35246669b48546 and v6 remains the active trusted workflow; then issue exactly one /workspace-codex-calibrate command. Do not automatically retry.
- Inspect the resulting single redacted receipt and exact output/telemetry. If it succeeds, close the task; if it fails, stop and diagnose from durable evidence without another model action.

## Blockers / gates

- No new post-v6 calibration model quantum is authorized. The replacement quantum was already consumed by run 46696056869; another model action requires an explicit new user decision.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-reasoning-economy-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
