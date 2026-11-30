<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-frontdoor-consumer-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-frontdoor-consumer-v1
- Title: Workspace Control front-door candidate consumer and production deployment v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Implement and validate a deterministic fail-closed consumer for FRONTDOOR_MCP_* UNDECIDED candidates, then deploy the independently reviewed Workspace Control front-door MCP v0.3.0 to the production host without allowing candidate persistence or conversational text to create execution authority.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 7fedeaef61516b18150e53ad735ca179e44d85b4
- Remote verified: true

## Next safe action

Run exact-head Workspace Control validation for the consumer implementation. If green, merge the bounded implementation and proceed to production host attestation; do not perform root deployment until the existing privileged boundary is satisfied.

## Remaining work

- Run exact-head validation for the consumer implementation and inspect the targeted diff.
- Merge the validated consumer implementation.
- Attest the production host and determine whether an admitted privileged deployment helper exists.
- Deploy reviewed v0.3.0 through an authorized host surface and run post-deployment acceptance.
- Update the parent compatibility task from verified evidence.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-frontdoor-consumer-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
