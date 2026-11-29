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
- Current PR head: `5794b15945bf432ffd5333c007f5b80106d22eb7`
- Exact-head no-auth validation: #667 / run `46298707675` / job `141458445733`
- Device authorization used by repair validation: none
- Real model inference used by repair validation: none

## Proven findings

- The original app-server startup crash was caused by the custom model catalog missing a valid instruction source; adding `base_instructions` fixed startup.
- The app-server zero-tool path remained coupled to unrelated ChatGPT remote-control auth polling, so the probe was moved to pinned `codex exec`.
- Validation #666 showed `codex exec` constructs the Responses request but did not reach the local fake endpoint under the default network policy.
- Codex 0.155.1 documents `allow_local_binding=false` as the non-MXC default. The current probe selects a dedicated profile extending `:read-only`, enables only `localhost` / `127.0.0.1`, and sets `allow_local_binding=true`.
- The fake endpoint never returns a model response, so successful request capture remains a zero-inference behavioral proof.
- Live workflow ordering remains `prepare pinned runtime -> no-auth zero-tool probe -> job-scoped ChatGPT auth -> one calibration inference`.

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

- Identity: `workspace-control-pr725:5794b15945bf432ffd5333c007f5b80106d22eb7`
- Draft repair PR #725 current head is 5794b15945bf432ffd5333c007f5b80106d22eb7.
- No-auth Workspace Control Validation #667 / run 46298707675 / job 141458445733 is queued for the exact PR head.
- The pinned zero-tool probe now uses `codex exec` against a fake loopback Responses endpoint that never supplies a model answer; no real model inference or credentials are involved.
- Probe-only config selects a custom permissions profile extending :read-only, enables network only for localhost/127.0.0.1, and sets allow_local_binding=true so Codex 0.155.1 can reach the local capture server.
- The real authenticated calibration configuration remains unchanged; device authorization is still physically ordered after the zero-tool probe.
- Validation #666 proved request construction reached the Responses body but no loopback POST occurred before the probe-only local-binding permission was added.

## Next safe action

Keep PR #725 fixed at 5794b15945bf432ffd5333c007f5b80106d22eb7 until no-auth Workspace Control Validation #667 / run 46298707675 reaches a terminal result. If the pinned Codex 0.155.1 integration probe passes and only trusted-workflow lineage assertions remain, update the capsule scope before changing those exact lineage/evidence files, then validate the exact head. If the probe still fails, inspect only the demonstrated localhost/transport failure and continue the credential-free test loop. Do not request device authorization, run calibration inference, merge, or activate the trusted workflow yet.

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
