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
- PR frozen head: `c48184e894fe1375e368e267662937543c4bb7d4`
- No-auth validation: #662 / run `46296536357` (queued at checkpoint)
- Scratch successor branch: `workspace-reasoning-economy-probe-repair-next-v1`
- Scratch successor head: `57800f048e234e223375cb265bb998080bf08f2f`
- Device authorization used by repair validation: none
- Model inference used by repair validation: none

## Proven findings so far

- The original pinned-runtime app-server crash was caused by a hand-built `gpt-6-astra` model catalog missing both `base_instructions` and `model_messages.instructions_template`.
- Adding a valid `base_instructions` source fixes that startup failure.
- The subsequent no-auth run reached `initialize`, `thread/start`, and `turn/start`, but emitted no loopback model HTTP request within the probe timeout.
- PR #725 head now captures bounded/redacted app-server turn lifecycle notifications to diagnose that remaining turn gate.
- The scratch successor additionally binds and verifies `thread/start.modelProvider=zero_tool_probe`, mirrors Codex 0.155.1 upstream loopback thread setup with empty base/developer instructions, and trust-binds the repaired helper/probe blobs.
- The scratch successor refactors live ordering to `prepare pinned runtime -> no-auth zero-tool probe -> device auth -> calibration`, with deterministic tests enforcing no device login before the probe.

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

- Identity: `workspace-control-pr725:c48184e894fe1375e368e267662937543c4bb7d4`
- Draft repair PR #725 is intentionally frozen at c48184e894fe1375e368e267662937543c4bb7d4 while no-auth Workspace Control Validation #662 / run 46296536357 is queued.
- That PR head includes the fixed Codex 0.155.1 model instruction source plus bounded/redacted stderr and JSON-RPC turn-event diagnostics.
- Scratch successor branch workspace-reasoning-economy-probe-repair-next-v1 currently advances through 34065d31e8d7d73ecf7144c099489408b73b375b without changing PR #725.
- The scratch successor explicitly binds thread/start modelProvider=zero_tool_probe and verifies the returned effective provider/model.
- The scratch successor refactors the calibration workflow to prepare pinned runtime -> credential-free zero-tool probe -> job-scoped ChatGPT device auth -> calibration, with tests enforcing that ordering.
- No repair validation has used ChatGPT device authorization or model inference.

## Next safe action

Keep PR #725 frozen at c48184e894fe1375e368e267662937543c4bb7d4 until no-auth Validation #662 / run 46296536357 reaches a terminal result. Inspect its bounded/redacted rpc_events diagnostic. Reconcile that evidence with scratch successor branch workspace-reasoning-economy-probe-repair-next-v1 head 57800f048e234e223375cb265bb998080bf08f2f, promoting only evidence-supported changes back to the PR branch. Continue validation with no credentials/no inference until the exact pinned-runtime zero-tool probe passes. Then validate the workflow ordering prepare -> probe -> auth -> calibration. Do not request device authorization, merge, activate trusted workflow, or run calibration yet.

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
