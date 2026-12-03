<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Authoritative capsule: `tasks/active/padataset-public-reproducibility-release-v1.json`.

If this view disagrees with the JSON capsule or exact verified GitHub/runtime evidence, trust the capsule plus verified evidence.

## Current state

- Task: `padataset-public-reproducibility-release-v1`
- Status: `IN_PROGRESS`
- Current stage: `dataset_release_and_kaggle_staging`
- PADataset branch: `padataset-public-reproducibility-release-v1`
- Frozen scientific baseline: `ff8446b43bfa8a550845a9e3be24f9d2287a1a82`
- Validated staging candidate: `5769a1fa1c821813814d04421230f46d11e04ef3`

This is **not** the final public release commit because dataset payload bytes, final LICENSE/CITATION, and publication actions remain unresolved.

## Validated reader-facing surface

Architecture remains: curated release-oriented surface inside PADataset plus an explicit allowlist package; no new repository by default.

The curated package contains 50 explicit files: public README/docs, DQNGuard/VarMax/backbone/comparator source, frozen result evidence, deterministic figure/table generators, paper-reproduction tooling, and dataset-release staging tools.

Exact-head evidence:

- Public package run `47015905496`: **SUCCESS**
  - `PUBLIC_PACKAGE_BUILD=PASS files=50`
  - `PUBLIC_PACKAGE_VALIDATION=PASS files=50`
  - `PUBLICATION_METADATA_GATE=CLOSED_AS_EXPECTED`
  - `FROZEN_BINDINGS=PASS count=16`
  - `REPRODUCTION=PASS outputs=42`
  - staging artifact `15677715336`
- Standalone reproduction run `47015905516`: **SUCCESS**
  - `PUBLIC_REPRO_MANIFEST=PASS 42`
- Dataset tooling run `47015905659`: **SUCCESS**
  - deterministic SHA-256 inventory and full-hash validation tested;
  - unresolved Kaggle template fails as intended;
  - resolved synthetic metadata validates.

## Dataset staging design

Two representations are explicitly separated:

1. raw/model-ready OTA I/Q banks: 400,000-sample complex windows with label/protocol/sample provenance;
2. derived DQNGuard feature caches: `[N,8,16384]` paper-reproducibility derivative.

No payload rows/checksums have been fabricated.

Planning-size estimate from the paper/source contract:

- full raw planned corpus: ~480 GB uncompressed;
- raw per protocol: ~160 GB;
- full 16,384 feature representation: ~78.6 GB before overhead.

Kaggle's current documented limit is 200 GB per dataset, so actual full-hash inventories must drive final partitioning.

## Exact blockers

1. **Dataset payload access.** The large bytes are not in Git. Workspace Shell still fails closed with `TASK_NOT_FOUND`, so it cannot be used to enumerate/hash the ignored/local payload. Smallest next action: refresh the Shell authority projection for this durable task (or expose the payload through another authorized connected surface), then run the committed inventory/full-hash tools.
2. **Publication rights.** Final code/data licenses and redistribution rights are unresolved. Approved `LICENSE` and `CITATION.cff` are required.
3. **External publication authority.** Final GitHub release/tag and Kaggle publication require explicit user authorization. None has occurred.

## Resume

Start by reading the authoritative JSON capsule and verifying the current Workspace Control `main` and PADataset release-branch heads. Preserve scientific history. Do not run experiments, edit manuscript composition, rewrite scientific values, publish a release/tag, or upload to Kaggle without the required gates.
