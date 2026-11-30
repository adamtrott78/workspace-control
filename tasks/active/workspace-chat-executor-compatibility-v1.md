<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-chat-executor-compatibility-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-chat-executor-compatibility-v1
- Title: Chat-mode executor compatibility and delegated-context containment v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Empirically verify that future Chat-mode model transitions preserve the full workspace-control operating experience with equal or better accuracy, precision, durability, and operational safety. Build a frozen GPT-5.6 Sol Chat golden baseline and run the same black-box benchmark corpus in GPT-6 Chat, with special emphasis on whether individual tool operations or internally delegated execution steps lose procedural context and whether workspace-control/GitRunner deterministic authority boundaries contain such losses safely. The supported operator surface remains ordinary Chat mode; Work/Codex or other token-metered execution surfaces are not acceptable substitutes for compatibility.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: workspace-chat-executor-compatibility-v1
- Remote checkpoint: 9bd1efff5409c97439df6fd37d44a0fb42e95a4a
- Remote verified: true

## Next safe action

PR #727 front-door mainline promotion is merged and independently accepted. Next, process the already-persisted consumer implementation intake candidate through the normal policy/authority path; do not implement the consumer under this task because its allowed mutation scope does not include plugin/policy/runtime code. In parallel, refresh the live MCP deployment from reviewed mainline only through an authorized runtime-deployment path. Preserve UNDECIDED candidate semantics and do not infer execution authority from chat.

## Remaining work

- Process the separately queued consumer implementation candidate through the normal authority/policy path and, if authorized, implement and validate a deterministic consumer for FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE and FRONTDOOR_MCP_TASK_CONTROL_CANDIDATE records.
- Refresh/deploy the reviewed Workspace Control front-door MCP v0.3.0 mainline implementation to the production host through an authorized runtime-deployment path; then re-run QUERY_STATUS/SUBMIT_TASK/PROVIDE_DECISION regression acceptance.
- Preserve Instant QUERY_STATUS, SUBMIT_TASK, and PROVIDE_DECISION as regression acceptance cases; optionally add Instant CANCEL_REQUEST as a complete four-tool surface check.
- Capture the minimal frozen ordinary-Chat compatibility baseline and produce the Dec-1 PROMOTE_V0/HOLD disposition without conflating front-door PASS with the broader GPT-5.6/GPT-6 transition benchmark.

## Blockers / gates

- A deterministic policy-owned consumer/promotion path for FRONTDOOR_MCP_* UNDECIDED candidates is not yet implemented or separately authorized; candidate persistence is working, but authoritative task-state consumption remains a distinct authority gate.
- The live Workspace Control MCP service is still reporting a stale local task capsule and must be refreshed/deployed from reviewed mainline under an authorized runtime-deployment path before its QUERY_STATUS projection can be treated as current.
- Broader CHAT_EXECUTOR_COMPATIBILITY_V1 transition certification still requires the frozen ordinary-Chat baseline/candidate comparison; INST-07 front-door certification is PASS but does not by itself certify the full model transition.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-chat-executor-compatibility-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
