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
- Remote checkpoint: ac958a51f374f1056ec65835d1ea893d39c6c722
- Remote verified: true

## Next safe action

Start from https://github.com/adamtrott78/workspace-control and this capsule. Recover PR #590 durable state and first verify whether a successful `/workspace-codex-calibrate` run already exists after successful zero-inference preflight run 46292872940. If none exists, issue exactly one `/workspace-codex-calibrate e9de963b300b94d9c21dfa9c0b35246669b48546` comment on PR #590. Do not modify code, merge PR #590, rerun bootstrap/preflight, or touch scientific runtime. Expect job-scoped ChatGPT device authorization during calibration; have the user complete it within the 600-second runner envelope. After authorization, verify the zero-tool probe, exactly one real calibration inference, exact machine output contract, telemetry capture, credential cleanup, and redacted calibration receipt. Then update the task capsule and synchronized Markdown from durable evidence.

## Remaining work

- Before triggering anything, check PR #590 comments/Actions for any successful /workspace-codex-calibrate run created after preflight run 46292872940. If one exists, consume that durable evidence instead of rerunning.
- If no successful calibration exists, post exactly `/workspace-codex-calibrate e9de963b300b94d9c21dfa9c0b35246669b48546` to PR #590 once.
- When the calibration job reaches job-scoped ChatGPT login, have the user complete the Codex device-code flow promptly; the control-small runner has RuntimeMaxSec=600 seconds.
- Verify the checksum-pinned zero-tool behavioral probe passes before the real inference step.
- Verify exactly one real model action occurs and the trace/output contract is accepted fail-closed; do not retry or launch a second inference without new reviewed authority.
- Collect the calibration receipt artifact and record exact run ID, job ID, artifact ID/digest, before/after telemetry, and whether any official allowance/rate-limit meter changed.
- Interpret telemetry conservatively: preserve unknown/null, do not equate token totals with subscription allowance consumption, and do not call zero meter movement 'free'.
- Update this JSON capsule and regenerate the Markdown handoff. If calibration acceptance criteria are satisfied and no further implementation is required, archive/close this task or explicitly open a separate follow-on task for any broader Instant front-end/operator-chat work.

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
