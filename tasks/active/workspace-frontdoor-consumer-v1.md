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
- Remote checkpoint: 0d3914380e987ecb24c589c61d1603ae372c1f43
- Remote verified: true

## Next safe action

Use the explicit operator-authorized HUMAN_TERMINAL root path to deploy exact main SHA 0d3914380e987ecb24c589c61d1603ae372c1f43 into a dedicated clean runtime worktree, start the reviewed front-door services, and run verify_persistent.sh. Do not reuse an older Workspace Shell task or widen its helper/trust registry.

## Remaining work

- Perform a bounded human-terminal deployment from exact main SHA 0d3914380e987ecb24c589c61d1603ae372c1f43 into a dedicated clean runtime worktree.
- Run install_persistent.sh and verify_persistent.sh with the reviewed v0.3.0 service/tunnel packaging.
- Re-run Workspace Control QUERY_STATUS and bounded UNDECIDED write smoke through ChatGPT after deployment.
- Update the parent compatibility task from verified deployment/consumer evidence.

## Blockers / gates

- Workspace Shell's trusted authority root does not yet contain workspace-frontdoor-consumer-v1, so its privileged/runtime surfaces fail closed with TASK_NOT_FOUND.
- Production v0.3.0 deployment therefore requires the existing HUMAN_TERMINAL root path unless Workspace Shell is independently refreshed by another already-authorized mechanism.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-frontdoor-consumer-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
