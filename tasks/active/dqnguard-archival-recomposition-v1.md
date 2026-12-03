<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/dqnguard-archival-recomposition-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: dqnguard-archival-recomposition-v1
- Title: DQNGuard archival manuscript recomposition for TSP/TDSC
- Status: IN_PROGRESS
- Capsule schema: v2

- Current stage: tdsc_first_heuristics_reconstruction

## Goal

Recompose the reviewed DQNGuard extension into a substantially stronger archival article by rebuilding the reader-facing terminology, figure/table architecture, inherited-DQNGuard exposition, experiment description, and Results/Discussion around the frozen scientific evidence. Preserve the strong Introduction/Related Work and RQ architecture, eliminate experiment-system vocabulary from publication prose, and make the extension visibly substantial enough to stand apart from the original MILCOM DQNGuard paper.

## Repositories

### PADataset

- Intent: mutate
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: 09331e163937079e7adfc128195ef58afcc5ea6a
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Read PADataset papers/dqnguard_journal_extension/tdsc_methodology/README.md, 00_TDSC_TARGET_PROFILE.md, 01_EXEMPLAR_SELECTION_PROTOCOL.md, 02_EXEMPLAR_CANDIDATES.md, and 03_PRIOR_HEURISTICS_REUSE_MAP.md. Verify full-text access and non-redundancy for the proposed TDSC exemplars, freeze the core set, then analyze the first exemplar only. Do not rewrite manuscript sections or continue visual refinement until TDSC heuristic synthesis is complete.

## Remaining work

- Freeze the six-paper TDSC exemplar set after full-text/access verification and role non-redundancy checks.
- Create one complete exemplar card at a time using the TDSC exemplar-card schema; do not synthesize early.
- Derive TDSC-only composition/section/figure/table heuristics from the completed cards without consulting the current manuscript architecture.
- Classify prior heuristics as KEEP/ADAPT/QUARANTINE/REJECT and then synthesize them with the TDSC-only system.
- Freeze a new TDSC article architecture and component-generation order.
- Only then resume section-by-section, figure-by-figure, table-by-table manuscript work with user review between major components.
- Preserve all earlier manuscript/PDF checkpoints and do not reopen scientific experiments.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/dqnguard-archival-recomposition-v1.json

Then read the PADataset TDSC methodology directory referenced by the capsule.
Query the current PADataset paper branch head.
Do not rely on previous conversation state.
Do not reopen experiments.
Follow the capsule's next_safe_action.
