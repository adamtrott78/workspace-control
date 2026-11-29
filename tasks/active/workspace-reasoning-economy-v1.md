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

## No-login repair state

- Draft repair PR: #725
- PR branch: `workspace-reasoning-economy-probe-repair-v1`
- Current PR head: `362536d0af6420f6835819f6a6b387b1370b1356`
- Exact-head validation request comment: `7260799775`
- Device authorization used by repair validation: none
- Real model inference used by repair validation: none

## Proven findings

- The original app-server startup crash was caused by the custom `gpt-6-astra` catalog missing a valid instruction source; adding `base_instructions` fixed startup.
- Validation #662 / run `46296536357` proved the effective thread already used `modelProvider=zero_tool_probe` and `model=gpt-6-astra`.
- The no-auth turn reached `turn/started` and completed the user-message item but emitted no loopback model HTTP request within the bounded probe window.
- Validation #662 exposed a regex-only diagnostic redaction defect for structured JSON `access_token`; the promoted head uses structural recursive redaction.
- The promoted workflow order is `prepare pinned runtime -> credential-free zero-tool probe -> job-scoped ChatGPT device auth -> calibration`, with deterministic tests enforcing that no login occurs before the probe.
- The repaired workflow trust-binds the exact helper/probe blobs.

## Repair mutation scope

- `tasks/active/workspace-reasoning-economy-v1.json`
- `tasks/active/workspace-reasoning-economy-v1.md`
- `.github/workflows/lambda-ci-workspace-control-codex-bootstrap.yml`
- `.github/workflows/lambda-ci-workspace-control-validation.yml`
- `scripts/lambda_ci_v3_workspace_control_codex_zero_tool_probe_v1.py`
- `tests/test_lambda_ci_v3_workspace_control_codex_zero_tool_probe.py`
- `scripts/lambda_ci_v3_workspace_control_codex_calibration_v1.py`
- `tests/test_workspace_reasoning_economy_codex_runtime.py`

## Recovery checkpoint

- Identity: `workspace-control-pr725:362536d0af6420f6835819f6a6b387b1370b1356`
- No-auth Workspace Control Validation #662 / run 46296536357 completed FAILURE on frozen head c48184e894fe1375e368e267662937543c4bb7d4.
- Its pinned Codex 0.155.1 event trace proved the effective thread already used modelProvider=zero_tool_probe and model=gpt-6-astra, reached turn/started, and completed the user-message item without emitting a model HTTP request within the bounded probe window.
- Validation #662 also exposed a diagnostic redaction defect: structured JSON access_token values were not redacted by the regex-only sanitizer.
- The successor repaired structured event redaction, aligned thread/start with Codex 0.155.1 upstream loopback usage, and moved device authorization behind the credential-free zero-tool probe.
- PR #725 was fast-forwarded under expected-SHA lease from c48184e894fe1375e368e267662937543c4bb7d4 to 362536d0af6420f6835819f6a6b387b1370b1356.
- Exact-head no-auth validation was requested for 362536d0af6420f6835819f6a6b387b1370b1356 via PR #725 comment 7260799775.
- No repair validation has used ChatGPT device authorization or real model inference.

## Next safe action

Observe the exact-head no-auth Workspace Control Validation requested by PR #725 comment 7260799775 for head 362536d0af6420f6835819f6a6b387b1370b1356. Do not advance the PR while its exact-head guard is pending. If repository validation fails, inspect only the demonstrated failure and continue the credential-free pinned Codex 0.155.1 loopback test cycle. If it passes, record the exact validation run and request a fresh independent authority-sensitive review of the exact head before any merge or trusted-workflow activation. Do not request device authorization or run calibration yet.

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
