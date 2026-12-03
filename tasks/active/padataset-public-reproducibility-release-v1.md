<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: `tasks/active/padataset-public-reproducibility-release-v1.json`

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: `padataset-public-reproducibility-release-v1`
- Title: PADataset public reproducibility release / DQNGuard research package
- Status: `IN_PROGRESS`
- Capsule schema: v2
- Current stage: `repository_hygiene_and_public_docs`

## Verified authority / checkpoints

- Workspace Control handoff authority observed before this update: `5352e9972e4d14adedb4580baf9d148a58eb711d`
- PADataset frozen scientific baseline: `ff8446b43bfa8a550845a9e3be24f9d2287a1a82`
- Baseline tree: `33e3a229c21a13c8ff8f7a133d5bed25646e7883`
- Current PADataset public-release checkpoint: `ac3983ed82d83de5689826120d968fd8548947d0`
- Branch: `padataset-public-reproducibility-release-v1`

Do not reset, rewrite, or merge the manuscript branch into this lane.

## Stage-1 result

Stage `public_surface_inventory_and_release_design` is complete.

Committed artifacts:

- `docs/public_release/INVENTORY.md`
- `docs/public_release/RELEASE_ARCHITECTURE.md`
- `docs/public_release/SECURITY_AND_PORTABILITY_AUDIT.md`

Architecture decision: **use a curated release-oriented surface inside PADataset with an explicit allowlist-based release package.** Do not create a new repository by default. Revisit a dedicated repository only if licensing, packaging, or independent-maintenance evidence makes the in-repository surface inadequate.

Key findings:

- repository is already public and large/history-heavy;
- no full dataset/model payload is tracked in Git;
- no root license, citation file, or portable dependency manifest exists;
- local `/home/atrott/...` / `~/adamArchives/...` assumptions are pervasive;
- internal Lambda/Workspace CI workflows are present and should not be part of the curated public package;
- no obvious literal credential/key was found in the stage-1 prefix scan;
- third-party reference PDFs/OCR derivatives require redistribution review and should be excluded from the distributable package by default.

## Workspace Shell status

Workspace Shell failed closed with `TASK_NOT_FOUND`: this task is not currently projected into its trusted authority root. No bypass was attempted. Do not use Workspace Shell for this task until its authority projection recognizes the durable task.

## Next safe action

Continue from PADataset `ac3983ed82d83de5689826120d968fd8548947d0`.

Implement non-destructive reader-facing hygiene/documentation:

- public-first root README/navigation;
- `reproducibility/` entry surface and frozen result/figure/table contract;
- `dataset_release/` data-card/schema/manifest/Kaggle staging docs;
- publication-facing PA terminology mapping;
- portable setup/dependency documentation;
- curated package allowlist/exclusion design.

Do **not** delete scientific history, publish/tag/release, change repository visibility, upload to Kaggle, edit manuscript prose, run experiments, or choose a final code/data license without rights/owner resolution.

## Remaining gates

Publication actions remain explicitly user-gated:

- creating a new public repository;
- changing visibility;
- final public GitHub release/tag;
- Kaggle publication;
- final license choice where rights are not already established.

## Fresh-chat initialization

Use the GitHub connector to read the authoritative JSON capsule first, then verify the current Workspace Control `main` HEAD and PADataset release-branch HEAD. Treat exact durable GitHub/task state as authoritative over this handoff. Continue from the capsule's `next_safe_action`.
