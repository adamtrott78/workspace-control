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

Live deployment remains the only blocker. GitHub recovery and exact task checkpoint binding are verified, and live receipt reject-4e286798-e46b-4491-821d-f3852016fa72 reproduces EVIDENCE_MOUNTPOINT_MISSING through the already-authorized MTH602/PADataset task, proving the reviewed #776 launcher is not installed. Do not re-review or reimplement #776. Do not chase current main, repurpose upgrade_multirepo_padataset_v1.sh, or widen helper/trusted-issuer authority. The smallest safe next action is to obtain legitimate runtime mutation authority for the exact reviewed source 951f7ff4490c626916107cfa2f72dae9590d0550: either a fresh operator-issued signed approval for an existing reviewed deployment helper, or execution of the already-reviewed minimal operator-side launcher update path outside the model-facing shell. After deployment, rerun bounded publication_exemplars file-list/file-read/file-hash acceptance, record exact receipts, mark this task COMPLETE, and only then resume padataset-public-reproducibility-release-v1.

## Remaining work

- Obtain legitimate live runtime mutation authority for the exact reviewed #776 launcher behavior without widening helper/trusted-issuer authority: use a fresh operator-signed existing reviewed helper if issued, or the already-reviewed minimal operator-side launcher update path.
- Deploy only the reviewed launcher behavior from workspace-control@951f7ff4490c626916107cfa2f72dae9590d0550; do not substitute a later unreviewed job_launcher.py blob and do not repurpose the broader multirepo upgrader.
- Verify Workspace Shell services/health after deployment and confirm the installed launcher/runtime binding before functional acceptance.
- Prove live read-only file-list can enumerate PADataset/local_artifacts/publication_exemplars and at least one known page-render subtree without EVIDENCE_MOUNTPOINT_MISSING.
- Prove live read-only file-read and file-hash can inspect bounded exemplar evidence through the existing PADataset evidence root.
- Record exact successful live receipts/runtime evidence in this capsule; if all acceptance checks pass, mark this infrastructure task COMPLETE.
- Immediately hand control back to padataset-public-reproducibility-release-v1 and continue the reader-facing GitHub/dataset-release work.

## Blockers / gates

- LIVE_RUNTIME_DEPLOYMENT_AUTHORITY: live Workspace Shell still exhibits EVIDENCE_MOUNTPOINT_MISSING on bounded PADataset execution (receipt reject-4e286798-e46b-4491-821d-f3852016fa72), proving the reviewed #776 launcher behavior is not yet installed. This conversation has no authorized root deployment primitive: ordinary Workspace Shell exec profiles are non-root/frozen, and reviewed-helper execution requires an operator-issued signed approval that the frontend cannot mint and that is not present in this task handoff. The committed helper registry at reviewed source 951f7ff4490c626916107cfa2f72dae9590d0550 is empty; do not invent or widen helper/trusted-issuer authority. Smallest next action: use an existing reviewed operator/runtime deployment helper with a fresh valid operator signature if one is issued, or execute the already-reviewed minimal operator-side launcher update outside the model-facing shell. Do not repurpose the broader multirepo upgrader: its durable bindings target older Workspace Shell/MTH602 checkpoints and it would fail its own gates for this repair.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/workspace-shell-readonly-evidence-mount-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
