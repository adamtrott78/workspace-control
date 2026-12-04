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
- Remote checkpoint: 951f7ff4490c626916107cfa2f72dae9590d0550
- Remote verified: true

## Next safe action

Fresh-chat recovery and post-merge live acceptance: first read this capsule from current workspace-control/main via GitHub. PR #776 is already independently reviewed and merged; do NOT re-review or reimplement it. Treat workspace-control@951f7ff4490c626916107cfa2f72dae9590d0550 as the exact merged repair source for this task. Deploy only the reviewed launcher behavior to the live Workspace Shell host using the legitimate operator/runtime update path, then prove bounded publication_exemplars list/read/hash access. If Workspace Shell returns TASK_SHA_MISMATCH, do not manually chase current main: use the authorized_checkpoint_sha recovery value (this capsule currently authorizes 951f7ff4490c626916107cfa2f72dae9590d0550) and retry the exact authorized checkpoint. If Workspace Control/front-door returns TASK_NOT_FOUND, do not conclude the durable task is absent; read the GitHub capsule directly and continue through GitHub plus Workspace Shell using the exact task ID/checkpoint. Fail closed on any other authority/provenance mismatch. After live acceptance passes, mark this task complete and resume padataset-public-reproducibility-release-v1.

## Remaining work

- Deploy the reviewed Workspace Shell launcher behavior from merged source 951f7ff4490c626916107cfa2f72dae9590d0550 to the live Lambda using the legitimate operator-side runtime update path; do not substitute a later unreviewed launcher blob.
- Verify Workspace Shell services/health after deployment and confirm the installed launcher/runtime binding before functional acceptance.
- Prove live read-only file-list can enumerate PADataset/local_artifacts/publication_exemplars and at least one known page-render subtree without EVIDENCE_MOUNTPOINT_MISSING.
- Prove live read-only file-read and file-hash can inspect bounded exemplar evidence through the existing PADataset evidence root.
- Record exact live receipts/runtime evidence in this capsule; if all acceptance checks pass, mark this infrastructure task COMPLETE.
- Immediately hand control back to padataset-public-reproducibility-release-v1 and continue the reader-facing GitHub/dataset-release work.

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
