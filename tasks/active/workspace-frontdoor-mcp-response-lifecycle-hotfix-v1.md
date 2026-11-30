<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-frontdoor-mcp-response-lifecycle-hotfix-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-frontdoor-mcp-response-lifecycle-hotfix-v1
- Title: Workspace Control front-door MCP v0.3 response lifecycle hotfix
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Fix the front-door MCP v0.3 authenticated Streamable HTTP response lifecycle so initialize/tool requests return complete protocol-valid JSON responses before per-request server/transport cleanup, then validate, obtain fresh independent authority-sensitive review, merge, and redeploy without changing provenance, persistence, sandbox, or UNDECIDED authority semantics.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 01b8c52524b81be52318ba4c3c12dcc7e071fe49
- Remote verified: true

## Next safe action

Implement only the authorized server.js response-lifecycle cleanup change and focused test assertions, validate the exact head, then request fresh independent authority-sensitive review. Do not merge or redeploy before a consumed NO_BLOCKING_FINDING.

## Remaining work

- Implement the minimal response-lifecycle cleanup fix and strengthen the authenticated initialize regression test.
- Run Workspace Control Validation on the exact implementation head.
- Request and consume a fresh independent authority-sensitive review bound to the exact validated head/tree.
- Merge only after NO_BLOCKING_FINDING is consumed, then redeploy exact reviewed bytes and run production acceptance.

## Blockers / gates

- Implementation must pass exact-head validation and fresh independent authority-sensitive review before merge/redeployment.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-frontdoor-mcp-response-lifecycle-hotfix-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
