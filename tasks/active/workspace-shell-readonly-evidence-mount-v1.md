<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-shell-readonly-evidence-mount-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-shell-readonly-evidence-mount-v1
- Title: Workspace Shell read-only evidence mount workspace repair v1
- Status: COMPLETE
- Capsule schema: v2

## Goal

Allow read-only Workspace Shell profiles to access already-authorized evidence roots without mutating exact candidate materializations or widening filesystem authority.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 951f7ff4490c626916107cfa2f72dae9590d0550
- Remote verified: true

## Next safe action

TASK COMPLETE. The exact reviewed #776 launcher from workspace-control@951f7ff4490c626916107cfa2f72dae9590d0550 is live and accepted. Bounded PADataset publication_exemplars list/read/hash access works, the VeriFi rendered subtree exposes exactly 17 PNG pages, candidate source remains clean, and PATH_ESCAPE/TASK_TARGET_DENIED isolation remains fail-closed. Resume padataset-public-reproducibility-release-v1 immediately at dataset_release_and_kaggle_staging; do not re-open this infrastructure task unless a new live regression appears.

## Remaining work

- None.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-shell-readonly-evidence-mount-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
