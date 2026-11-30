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

Consumer implementation and production front-door deployment are PASS. The remaining Dec-1 compatibility gate is the minimal frozen ordinary-Chat baseline/candidate comparison needed for PROMOTE_V0/HOLD; preserve the existing Instant front-door acceptance cases and authority invariants.

## Remaining work

- Preserve Instant QUERY_STATUS, SUBMIT_TASK, and PROVIDE_DECISION as regression acceptance cases; optionally add Instant CANCEL_REQUEST as a complete four-tool surface check.
- Capture the minimal frozen ordinary-Chat compatibility baseline and produce the Dec-1 PROMOTE_V0/HOLD disposition without conflating front-door PASS with the broader GPT-5.6/GPT-6 transition benchmark.

## Blockers / gates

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
