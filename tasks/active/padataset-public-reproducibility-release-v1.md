<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/padataset-public-reproducibility-release-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: padataset-public-reproducibility-release-v1
- Title: PADataset public reproducibility release / DQNGuard research package
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Prepare a clean public-facing DQNGuard/PADataset reproducibility package and dataset-release surface without damaging the authoritative research history. Separate publication/reproducibility material from internal orchestration, local-machine paths, stale experimental scratch work, and task-control artifacts; stage a reader-facing code/data release suitable for linking from the archival paper and for later Kaggle publication.

## Repositories

### PADataset

- Intent: mutate
- Remote branch: padataset-public-reproducibility-release-v1
- Remote checkpoint: 3c0f3b857acc7fe74c96e73705c0335d67158e07
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Fresh-chat recovery: read this capsule and workspace-shell-readonly-evidence-mount-v1 directly from current workspace-control/main via GitHub before relying on Workspace Shell or the Workspace Control front door. PR #776 has already been independently reviewed (NO_BLOCKING_FINDING 7425267456) and merged as 951f7ff4490c626916107cfa2f72dae9590d0550; if the evidence-mount task is not yet live-accepted, finish its exact reviewed deployment/acceptance first. If Workspace Shell returns TASK_SHA_MISMATCH, use the returned authorized_checkpoint_sha and retry the task-authorized exact checkpoint rather than chasing current main. If Workspace Control/front-door returns TASK_NOT_FOUND, do not conclude this task is gone: GitHub task state is the recovery source of truth. Once live bounded evidence list/read/hash is accepted, resume this task at dataset_release_and_kaggle_staging on PADataset branch padataset-public-reproducibility-release-v1 checkpoint 3c0f3b857acc7fe74c96e73705c0335d67158e07. Continue preparing the reader-facing journal GitHub/reproducibility/data release: obtain exact byte sizes, resolve raw-bank backing versus feature-cache-first publication, complete licensing/CITATION/Kaggle metadata, rerun clean-clone/link/path/secret/full-hash validation, and stop before final GitHub release/tag or Kaggle publication unless explicitly authorized.

## Remaining work

- First, check workspace-shell-readonly-evidence-mount-v1. If its live acceptance is not COMPLETE, finish only that post-merge deployment/acceptance work from merged source 951f7ff4490c626916107cfa2f72dae9590d0550; do not re-review PR #776.
- Add exact byte sizes for the 360 frozen L=16384 feature-cache files once an authorized size-reporting path is available; SHA-256 identities and exact file geometry are already complete.
- Resolve whether the first public dataset unit is the fully identified L=16384 feature-cache derivative, the raw/model-ready OTA banks, or both; do not label the derivative as raw RF.
- Locate/expose the authoritative raw OTA bank storage if raw publication is required, then generate exact file inventories/SHA-256/byte sizes.
- Resolve code/data licensing, software attribution/citation metadata, and third-party redistribution rights; add approved LICENSE and CITATION.cff.
- Populate representation-specific Kaggle dataset-metadata.json with the final owner/slug, approved license, description, and resource metadata; validate it against actual staged files.
- Re-run curated package, current-head paper reproduction, payload full-hash validation, link/path/secret scan, and publication-metadata validation on the exact final candidate.
- Obtain explicit user authorization for final GitHub release/tag and Kaggle upload, then record immutable release/tag/data URLs and checksums.
- Return the final repository/release/data URLs plus concise Data and Code Availability wording to the manuscript task.

## Blockers / gates

- RAW_OTA_BANK_ACCESS: the raw/model-ready OTA bank payload is not presently enumerable as ordinary files through the mounted historical evidence path; the feature-cache derivative is fully enumerated and SHA-256 bound. Smallest next action: identify the authoritative raw-bank storage target/symlink backing and expose it read-only through an existing authorized evidence surface, or decide to publish the validated feature-cache derivative first.
- PUBLICATION_RIGHTS: final code/data license selection and third-party redistribution rights are unresolved. The curated package deliberately fails --require-publication-metadata until approved LICENSE and CITATION.cff exist.
- EXTERNAL_PUBLICATION_AUTHORITY: final GitHub release/tag and Kaggle upload remain explicitly user-authorized actions; no external publication has occurred.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/padataset-public-reproducibility-release-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
