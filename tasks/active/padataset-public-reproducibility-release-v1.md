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
- Remote checkpoint: 21ca629c3b484955ecf670eed3b9282ee3149b84
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

REAL USER/RIGHTSHOLDER DECISION GATE. Technical pre-publication staging is validated at exact PADataset 21ca629c3b484955ecf670eed3b9282ee3149b84. Obtain four decisions without publishing anything: (1) code license — staged recommendation MIT; (2) feature-cache dataset/content license — staged recommendation CC BY 4.0 / Kaggle token CC-BY-4.0; (3) final CITATION.cff authorship — staged candidate uses the five DQNGuard paper authors Adam Trott, Cameron Popillo, Nathaniel D. Bastian, Roulin Zhou, Gokhan Kul; (4) Kaggle owner/organization slug — proposed dataset slug padataset-dqnguard-feature-cache-16384. After those decisions, continue final payload staging/full-hash validation autonomously. Final GitHub release/tag and Kaggle upload still require a separate explicit publication authorization.

## Remaining work

- After user/rightsholder decisions, add the approved repository LICENSE, approved dataset/content license/NOTICE material as required, and final root CITATION.cff; resolve the representation-specific Kaggle owner/slug/license metadata.
- Stage the actual 360 feature-cache HDF5 files under wifi/, bluetooth/, and zigbee/ directories and generate final FILES.csv / FILES.summary.json from the staged bytes.
- Run full-hash payload validation against all staged bytes plus curated package, clean-clone/reproduction, link/path/secret, and publication-metadata validation on the exact final candidate.
- Obtain explicit user authorization for final GitHub release/tag and Kaggle upload; then publish only the approved artifacts and record immutable URLs/version/checksum evidence.
- Return final repository/release/data URLs and concise Data and Code Availability wording to the manuscript task.

## Blockers / gates

- USER_RIGHTSHOLDER_LICENSE_DECISION: approve the code license and dataset/content license, including any institutional/contributor NOTICE requirements. Staged proposed defaults are MIT for code and CC BY 4.0 (Kaggle token CC-BY-4.0) for the feature-cache dataset; these proposals are not authority.
- USER_CITATION_IDENTITY_DECISION: confirm final release authorship. The staged candidate mirrors the five DQNGuard archival-paper authors (Adam Trott, Cameron Popillo, Nathaniel D. Bastian, Roulin Zhou, Gokhan Kul) but is not yet a root CITATION.cff and is not asserted as final software/data authorship.
- USER_KAGGLE_IDENTITY_DECISION: provide or confirm the Kaggle owner/organization slug. Proposed dataset slug is padataset-dqnguard-feature-cache-16384.
- EXTERNAL_PUBLICATION_AUTHORITY: even after the above metadata is resolved, final GitHub release/tag and Kaggle upload remain separate explicit user-authorized actions.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/padataset-public-reproducibility-release-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
