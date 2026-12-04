<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Authoritative capsule: `tasks/active/padataset-public-reproducibility-release-v1.json`.

If this view disagrees with the JSON capsule or exact verified Git/runtime evidence, trust the capsule plus verified evidence.

## Current state

- Task: `padataset-public-reproducibility-release-v1`
- Status: `IN_PROGRESS`
- Stage: `dataset_release_and_kaggle_staging`
- PADataset release branch: `padataset-public-reproducibility-release-v1`
- Current PADataset release checkpoint: `3c0f3b857acc7fe74c96e73705c0335d67158e07`
- Frozen scientific baseline: `ff8446b43bfa8a550845a9e3be24f9d2287a1a82`

This is the actual journal-publication repository/reproducibility task. Infrastructure repair is only a temporary prerequisite.

## Infrastructure state to check first

Workspace Shell read-only evidence repair PR #776 has already passed independent authority-sensitive review and was merged.

- reviewed head: `c5876707c6dbc396b8a8df5b5f0f3d488f7de406`
- disposition: `NO_BLOCKING_FINDING`, comment `7425267456`
- merged source: `951f7ff4490c626916107cfa2f72dae9590d0550`
- infrastructure task: `workspace-shell-readonly-evidence-mount-v1`

Do **not** re-review or recreate #776.

Read the infrastructure task first. If live deployment/acceptance is still incomplete, finish that exact post-merge step and then return here immediately.

## Fresh-chat recovery contract

Do not assume Workspace Shell or the Workspace Control front door will behave correctly merely because you changed chats.

Always start from GitHub:

1. read the current `workspace-control/main`;
2. read this JSON capsule;
3. read `workspace-shell-readonly-evidence-mount-v1.json`;
4. verify the current PADataset release branch/checkpoint before mutation.

If Workspace Shell returns `TASK_SHA_MISMATCH`, use the returned `authorized_checkpoint_sha` and retry that exact checkpoint. Do not update a checkpoint just to follow current `main`.

If Workspace Control/front-door returns `TASK_NOT_FOUND`, do not assume the durable task vanished. Recover from the GitHub capsule and continue through the available GitHub/Workspace Shell surfaces with exact task/checkpoint bindings.

Do not widen authority or attempt arbitrary reads from `$HOME`.

## Work to resume after live evidence acceptance

Continue preparing the clean public-facing DQNGuard/PADataset surface that will be linked from the journal article.

Already complete:

- public-surface inventory/release architecture;
- public-first README/navigation;
- reproducibility wrapper and frozen paper-asset reproduction;
- curated release package staging;
- 360-file normal `L=16384` feature-cache identity with SHA-256 manifests.

Next work:

1. obtain exact byte sizes for the 360 frozen feature-cache files;
2. determine whether first publication should contain the feature-cache derivative, raw/model-ready OTA banks, or both;
3. if raw publication is required, locate/expose the authoritative raw-bank backing read-only and generate exact inventory/hash/size metadata;
4. resolve code/data licensing, redistribution rights, and `CITATION.cff`;
5. finish representation-specific Kaggle metadata/package staging;
6. rerun curated-package, clean-clone/reproduction, full-hash payload, link/path/secret, and publication-metadata validation on the exact final candidate;
7. stop before final GitHub release/tag or Kaggle upload unless the user explicitly authorizes publication;
8. after publication, return immutable repo/release/data URLs and concise Data and Code Availability wording to the manuscript task.

Never describe the feature-cache derivative as raw RF data.
