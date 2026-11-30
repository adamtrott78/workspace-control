<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-frontdoor-mcp-response-lifecycle-hotfix-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-frontdoor-mcp-response-lifecycle-hotfix-v1
- Title: Workspace Control front-door MCP v0.3 response lifecycle hotfix
- Status: COMPLETE
- Capsule schema: v2

## Goal

Fix the front-door MCP v0.3 authenticated Streamable HTTP response lifecycle so initialize/tool requests return complete protocol-valid JSON responses before per-request server/transport cleanup, then validate, obtain fresh independent authority-sensitive review, merge, and redeploy without changing provenance, persistence, sandbox, or UNDECIDED authority semantics.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: deff4ee22207e10e9f494649bf2637db65cade50
- Remote verified: true

## Next safe action

Task complete. Return control to workspace-frontdoor-consumer-v1 / workspace-chat-executor-compatibility-v1 using the verified production acceptance evidence.

## Remaining work

- None.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-frontdoor-mcp-response-lifecycle-hotfix-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
