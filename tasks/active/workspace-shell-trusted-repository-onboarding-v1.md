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

Run final exact-head Workspace Control Validation on the latest main-reconciled head, re-read current main once more, then request fresh independent authority-sensitive re-review resolving prior dispositions 7427824179 and 7428699870. Do not merge or deploy before NO_BLOCKING_FINDING.

## Remaining work

- Run Workspace Control Validation against the final reconciliation head; reviewed-runtime-source remains frozen at 918db7df5dbd2b718628cdab69a2d3cc39672abe.
- Re-read current main immediately before review request; if it moved again, report drift explicitly and reconcile only if required for mergeability or overlapping paths.
- Obtain fresh independent authority-sensitive re-review explicitly resolving prior dispositions 7427824179 and 7428699870.
- Merge only after NO_BLOCKING_FINDING using a history-preserving merge so reviewed-runtime-source remains reachable.
- Deploy with separate authority SHA, legacy task execution SHAs, and reviewed-runtime-source SHA; do not substitute final metadata/merge SHA as runtime source.
- Refresh the existing ChatGPT Workspace Shell app tools if required by the target MCP schema change, then run fresh-chat live acceptance.

## Blockers / gates

- Fresh independent authority-sensitive re-review of the final exact-validated PR head is required before merge or deployment.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-shell-trusted-repository-onboarding-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
