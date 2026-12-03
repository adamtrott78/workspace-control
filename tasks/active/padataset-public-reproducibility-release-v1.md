<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Authoritative capsule: `tasks/active/padataset-public-reproducibility-release-v1.json`.

If this view disagrees with the JSON capsule or exact verified GitHub/runtime evidence, trust the capsule plus verified evidence.

## Current state

- Task: `padataset-public-reproducibility-release-v1`
- Status: `IN_PROGRESS`
- Stage: `dataset_release_and_kaggle_staging`
- PADataset release branch: `padataset-public-reproducibility-release-v1`
- Current release checkpoint: `3c0f3b857acc7fe74c96e73705c0335d67158e07`
- Frozen scientific baseline / live shared Shell PADataset source: `ff8446b43bfa8a550845a9e3be24f9d2287a1a82`

## Workspace Shell repair decision

Do **not** move the shared Workspace Shell PADataset execution snapshot to the public-release branch merely to make this child task directly visible. The live Shell has one PADataset execution source and the active MTH602 parent task is still correctly bound to `ff8446b43bfa8a550845a9e3be24f9d2287a1a82`; moving that global source would regress the active task.

Instead, use the declared parent task `mth602-final-multisurrogate-dqnguard-v1` as the already-authorized **read-only evidence bridge** for preserved local research bytes. This bridge has been validated live.

## Frozen feature-cache identity

The normal `L=16384` DQNGuard cache has exactly **360 HDF5 files**:

- Wi-Fi: 120
- Bluetooth: 120
- Zigbee: 120

Per protocol: 40 PA1 part files plus 20 each for PA2, PA3, PA4, and PA8.

All 360 files have been SHA-256 hashed through bounded Workspace Shell `file-hash` under parent-task authority.

Committed manifests:

- `dataset_release/checksums/feature_cache_16384_wifi.sha256` — 120 entries
- `dataset_release/checksums/feature_cache_16384_bluetooth.sha256` — 120 entries
- `dataset_release/checksums/feature_cache_16384_zigbee.sha256` — 120 entries

No machine-local absolute paths are present in those manifests.

## Remaining blockers

1. **Raw OTA bank access:** the raw/model-ready OTA bank backing store is not yet exposed as ordinary files through the current evidence mount. The feature-cache derivative is fully identified.
2. **Exact byte sizes:** the 360 feature-cache SHA-256/file-set identity is complete, but a bounded size-reporting path is still needed for exact publication-unit size accounting.
3. **Publication rights:** final code/data licenses and `CITATION.cff` remain unresolved.
4. **External publication:** GitHub release/tag and Kaggle upload require explicit user authorization.

## Next safe action

Continue via the parent-task evidence bridge. Determine raw-bank backing availability and/or prepare the fully SHA-256-bound 360-file feature-cache derivative as the first Kaggle-ready publication unit. Never relabel the feature-cache derivative as raw RF.
