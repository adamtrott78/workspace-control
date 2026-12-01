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

Complete the bounded, security-reviewed Workspace Control Codex allowance calibration using ChatGPT Plus authentication after the v6 source-completeness repair. One historical post-v5 calibration model action was spent and failed strict trace validation; authorize at most one additional final post-v6 low-reasoning model action, with no retry, then close out measured allowance/telemetry facts without widening authority or touching scientific runtime state.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: b563bfb2eabccfdaff982ac7114d420f10ed9b0f
- Remote verified: true

## Next safe action

Validate this authority-only capsule/handoff update and obtain a fresh independent authority-sensitive review. Do not dispatch calibration until the exact reviewed authorization head receives a consumed NO_BLOCKING_FINDING and is merged. After merge, issue exactly one final /workspace-codex-calibrate e9de963b300b94d9c21dfa9c0b35246669b48546; no retry is authorized.

## Remaining work

- Fresh independently review and merge this authority-only task-state change; no calibration is authorized before that merge.
- After consumed NO_BLOCKING_FINDING and exact-head merge, issue exactly one final /workspace-codex-calibrate e9de963b300b94d9c21dfa9c0b35246669b48546 under active v6 workflow blob 62b6f8f5b100d6bcabe656feffd447a2917c61ce.
- Require zero-tool gate, job-scoped auth, exactly one model action, strict output/trace contract, credential cleanup, redacted receipt, and official before/after telemetry.
- Do not retry the final post-v6 calibration action. Close out the task from its receipt whether PASS or FAIL.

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
