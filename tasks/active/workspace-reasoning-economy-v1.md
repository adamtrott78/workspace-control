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
- Current stage: live_calibration_pending

## Goal

Complete the bounded, security-reviewed Workspace Control Codex allowance calibration using ChatGPT Plus authentication, exactly one real low-reasoning model action, official before/after Codex telemetry, and a redacted durable receipt; then close out what can and cannot be concluded about Codex allowance consumption without widening authority or touching scientific runtime state.

## Durable state already completed

- PR #723 implementation hardening/review is complete.
- Final reviewed head: `486aa958341fdc4f8ab76f60a1f85166c6aed6fe`.
- Durable final disposition: PR #723 comment `7245984249` = `NO_BLOCKING_FINDING`.
- Workspace Control Validation #3421 / run `46189870500`: SUCCESS, 1004 tests OK (2 skipped).
- PR #723 merged to main as `ac958a51f374f1056ec65835d1ea893d39c6c722`.
- Trusted workflow refresh v3: PASS and POSTVERIFY PASS.
- Refresh transaction receipt: `/var/lib/workspace-ci/v3/workspace-control/codex-bootstrap-route/workflow-refresh-v3/transactions/refresh-052456ba-9675-4572-bc41-eaecd91a286d/receipt.json`.
- Calibration target remains PR #590 exact head `e9de963b300b94d9c21dfa9c0b35246669b48546`.
- Fresh job-scoped bootstrap run `46292399374` / run #30: SUCCESS.
- Bootstrap receipt artifact: `15322248029`, digest `sha256:e8edc73b3d70fe5052e7b29c248ebc4fb2e4e7c998ac370e7d20f0657620f35b`.
- Fresh zero-inference preflight run `46292872940` / run #31, job `141440199707`: SUCCESS.
- Preflight receipt artifact: `15322718144`, digest `sha256:6cabe51ea7204471d6cc6614e30515b45d682e2e4e61ab7f4749cdfec3e5fcca`.
- Preflight performed no model inference. Exact-head verification, runner isolation, job-scoped auth binding, account/usage telemetry, receipt upload, and credential destruction all passed.
- Historical run `46192803384` failed only because device authorization was not completed before the 600-second runner limit; cleanup was verified and capacity was released.

## Current position

The implementation/review/merge/activation/bootstrap/preflight chain is complete.

The remaining live stage is **one bounded calibration model action** plus durable receipt interpretation and task closeout.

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

## Hard constraints

- Do not touch PADataset, Research Engine, the frozen 54-run experiment, GPU/scientific lanes, or scored-run state.
- Do not mutate root policy, runner classes, concurrency, capacity, or network authority for this task.
- Do not reintroduce persistent Codex auth under /srv/workspace-ci/workspace-control/home; credentials are job-scoped and destroyed after each job.
- Do not permit ambient OPENAI_API_KEY, CODEX_ACCESS_TOKEN, or CODEX_API_KEY to influence calibration.
- Do not perform more than the single reviewed calibration model action; no retry, evaluator, formatting, repair, or secondary inference is authorized unless a new reviewed change explicitly permits it.
- Do not spam GitHub REST/Actions polling. Prefer one state read at meaningful transitions and host-local evidence when appropriate.
- Do not rerun bootstrap, preflight, or calibration merely to collect duplicate telemetry. Verify whether an acceptable durable receipt already exists before triggering.
- Human device authorization may be required during a fresh job because job-scoped auth is intentionally destroyed at job completion.

## Fresh-chat initialization

@github

https://github.com/adamtrott78/workspace-control

Continue the durable Workspace Control task defined by:

- Task ID: `workspace-reasoning-economy-v1`
- Authoritative capsule: `tasks/active/workspace-reasoning-economy-v1.json`
- Derived handoff: `tasks/active/workspace-reasoning-economy-v1.md`

Recover the exact durable GitHub/runtime state yourself. Do not rely on prior conversation state and do not rerun completed stages. Follow the capsule's `next_safe_action` exactly and fail closed if durable state has moved.
