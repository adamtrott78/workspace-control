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
- Remote checkpoint: ff8446b43bfa8a550845a9e3be24f9d2287a1a82
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Continue on PADataset branch padataset-public-reproducibility-release-v1. Perform the public-surface inventory and release-architecture design only. Do not delete files, publish a repository, change visibility, upload to Kaggle, edit manuscript prose, or run experiments. Front-load all analysis that can be completed without user input.

## Remaining work

- Inventory the current repository tree for public-value, internal-only, generated/cache, local-path, secret-risk, and archival material.
- Recommend whether the publication should link the existing PADataset repository, a cleaned release branch/package, or a new dedicated DQNGuard public repository.
- Prepare reader-facing README, setup, citation, licensing, reproducibility and data-availability documentation.
- Prepare a clean paper reproduction surface for the final figures/tables/results without exposing Workspace Control or local operator infrastructure.
- Prepare a Kaggle-ready dataset release package/data card/checksums; do not perform the external upload without authorization.
- Perform secret/local-path/dead-link/clean-clone audits before any public publication action.
- Return the final public repository and dataset URLs to the paper recomposition task for insertion.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/padataset-public-reproducibility-release-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
