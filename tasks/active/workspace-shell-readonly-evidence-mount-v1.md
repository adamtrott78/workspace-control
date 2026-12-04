<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-shell-readonly-evidence-mount-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-shell-readonly-evidence-mount-v1
- Title: Workspace Shell read-only evidence mount workspace repair v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Allow read-only Workspace Shell profiles to access already-authorized evidence roots without mutating exact candidate materializations or widening filesystem authority.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: e39e7b3239fa0d35596ebdcb0117e504d798b863
- Remote verified: true

## Next safe action

Validate the implementation and request fresh independent authority-sensitive review. Do not deploy before NO_BLOCKING_FINDING.

## Remaining work

- Validate exact implementation head.
- Obtain fresh independent authority-sensitive review.
- Deploy only the reviewed job_launcher.py runtime blob.
- Prove live file-list can enumerate publication_exemplars and VeriFi page PNGs.
- Prove file-read/file-hash can inspect bounded exemplar evidence.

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
