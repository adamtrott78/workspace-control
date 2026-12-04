<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-shell-trusted-repository-onboarding-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-shell-trusted-repository-onboarding-v1
- Title: Workspace Shell generic trusted repository onboarding v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Replace hard-coded Workspace Shell repository admission/materialization with a root-owned reviewed trusted-repository registry, onboarding research-engine as the first new production repository while preserving exact task-SHA authority and least-privilege profile isolation.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: be243f6b383ac573a6ae9448d3334b8b06489123
- Remote verified: true

### research-engine

- Intent: read
- Remote branch: main
- Remote checkpoint: 1031861c03b2af8cff5cf72939bbbc83a95e65a4
- Remote verified: true

## Next safe action

Validate the final task-state-updated PR #784 head exactly, then obtain a fresh independent authority-sensitive review. Do not merge or deploy until the exact final head has Workspace Control Validation SUCCESS and NO_BLOCKING_FINDING.

## Remaining work

- Run final exact-head validation after this task-state-only evidence update.
- Obtain fresh independent authority-sensitive review of PR #784 and exact final head.
- Merge only after NO_BLOCKING_FINDING on that exact head.
- Deploy the exact reviewed registry-aware runtime and registry transactionally.
- Refresh the existing ChatGPT Workspace Shell app tools because the target MCP schema changed from a fixed enum to a bounded string.
- Run fresh-chat research-engine exact-SHA, wrong-SHA recovery, profile isolation, task-target isolation, unregistered-target isolation, and source-identity acceptance.

## Blockers / gates

- Fresh independent authority-sensitive review of the final exact PR head is required before merge or live deployment.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-shell-trusted-repository-onboarding-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
