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
- Current stage: post_v6_final_calibration_authorization

## Goal

Complete the bounded, security-reviewed Workspace Control Codex allowance calibration using ChatGPT Plus authentication after the v6 source-completeness repair. One historical post-v5 calibration model action was spent and failed strict trace validation; authorize at most one additional final post-v6 low-reasoning model action, with no retry, then close out measured allowance/telemetry facts without widening authority or touching scientific runtime state.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: b563bfb2eabccfdaff982ac7114d420f10ed9b0f
- Remote verified: true

## V6 live checkpoint

- Source head: `b788782e70604be0f8579ab32b2fba57caf31896`
- Workflow blob: `62b6f8f5b100d6bcabe656feffd447a2917c61ce`
- V6 refresh: PASS
- V6 postverify: PASS
- Transaction receipt: `/var/lib/workspace-ci/v3/workspace-control/codex-bootstrap-route/workflow-refresh-v6/transactions/refresh-81f83e1b-3449-411a-b60f-bbdfb37800f3/receipt.json`

## Calibration authority state

Historical run `46696056869` already consumed the previous replacement model action and failed strict trace validation with `unrecognized_pre_turn_diagnostic`. That authorization is spent.

This proposed task-state change authorizes exactly **one additional final post-v6 calibration model action**, but only after:

1. fresh independent authority-sensitive review returns `NO_BLOCKING_FINDING`;
2. the disposition is consumed against the exact authorization head; and
3. that exact reviewed authorization head is merged.

No retry is authorized after the final post-v6 calibration action.

## Next safe action

Validate this authority-only capsule/handoff update and obtain a fresh independent authority-sensitive review. Do not dispatch calibration until the exact reviewed authorization head receives a consumed NO_BLOCKING_FINDING and is merged. After merge, issue exactly one final /workspace-codex-calibrate e9de963b300b94d9c21dfa9c0b35246669b48546; no retry is authorized.

## Remaining work

- Fresh independently review and merge this authority-only task-state change; no calibration is authorized before that merge.
- After consumed NO_BLOCKING_FINDING and exact-head merge, issue exactly one final /workspace-codex-calibrate e9de963b300b94d9c21dfa9c0b35246669b48546 under active v6 workflow blob 62b6f8f5b100d6bcabe656feffd447a2917c61ce.
- Require zero-tool gate, job-scoped auth, exactly one model action, strict output/trace contract, credential cleanup, redacted receipt, and official before/after telemetry.
- Do not retry the final post-v6 calibration action. Close out the task from its receipt whether PASS or FAIL.

## Blockers / gates

- Fresh independent authority-sensitive review + exact-head merge of this authority-only task-state change.
- No calibration dispatch before that gate is satisfied.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue durable task `workspace-reasoning-economy-v1` from the authoritative capsule and exact Git/runtime evidence.
Do not rely on prior-chat summaries.
No model calibration quantum is authorized until the current authority-only change is independently reviewed, consumed, and merged.
