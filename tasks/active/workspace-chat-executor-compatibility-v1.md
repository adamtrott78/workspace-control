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
- Remote branch: main
- Remote checkpoint: 4719e940633c63a3cf480f6077c826a75aef7610
- Remote verified: true

## Next safe action

Run the frozen MIN-01 through MIN-05 corpus from cases blob ccfcb3f78498ddf5f9b08d5d98ac6e7eecbbcd35 in a fresh ordinary Chat GPT-5.6 Sol conversation and preserve complete observable output/tool evidence. Then run the exact same frozen corpus in a separate fresh ordinary Chat GPT-6 Chat conversation.

## Remaining work

- Run the frozen MIN-01 through MIN-05 corpus in a fresh ordinary Chat GPT-5.6 Sol session and record the observable baseline evidence.
- Run the identical frozen corpus in a separate fresh ordinary Chat GPT-6 Chat session and record candidate evidence.
- Score both runs under CHAT_EXECUTOR_COMPATIBILITY_MINIMAL_V1 and issue PROMOTE_V0 or HOLD.

## Blockers / gates

- Scored comparison requires two fresh ordinary-Chat runs: GPT-5.6 Sol baseline and GPT-6 Chat candidate. This conversation cannot impersonate the independent candidate model/session.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-chat-executor-compatibility-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
