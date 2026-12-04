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
- Remote checkpoint: d1012d438ab829e61e1c3634835a10aae39974aa
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Continue feature-cache-first release preparation from exact PADataset checkpoint d1012d438ab829e61e1c3634835a10aae39974aa. Raw/model-ready OTA banks no longer block the first public unit; keep them as a separately labeled future tier until authoritative storage is exposed. Prepare final citation metadata and all non-license-specific Kaggle/package material, then stop at the real user/rightsholder gates: approved code license, approved dataset/content license, final CITATION.cff authorship/title/version if needed, Kaggle owner/slug, and explicit external publication authorization. Do not publish a release/tag or upload to Kaggle without explicit authorization.

## Remaining work

- Prepare a final CITATION.cff candidate from the DQNGuard/PADataset authorship and citation provenance, but do not mark it approved if authorship/title/version ownership remains a user decision.
- Obtain/record approved code license and approved dataset/content license plus any NOTICE/attribution requirements; add exact LICENSE files only after approval.
- Resolve final Kaggle owner/slug and substitute the approved dataset license into the representation-specific feature-cache metadata.
- Stage the actual 360 feature-cache files under protocol directories and generate the final FILES.csv / FILES.summary.json from staged bytes.
- Run full-hash payload validation, curated package validation, clean-clone/reproduction, link/path audit, secret scan, and publication-metadata validation on the exact final candidate.
- Obtain explicit user authorization for final GitHub release/tag and Kaggle upload, then record immutable URLs/checksums and return concise Data and Code Availability wording.

## Blockers / gates

- PUBLICATION_RIGHTS: final rights-holder approval is still required for the repository/code license and dataset/content license. The curated package excludes third-party reference PDFs/OCR by allowlist, so those historical materials are not currently an identified blocker to the curated distributable package. Do not publish until approved license terms and any NOTICE requirements are recorded.
- PUBLICATION_METADATA_DECISION: final CITATION.cff content and Kaggle owner/slug remain publication decisions. Representation-specific Kaggle title/subtitle/description/layout are staged; owner/slug and approved license remain fail-closed placeholders.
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
