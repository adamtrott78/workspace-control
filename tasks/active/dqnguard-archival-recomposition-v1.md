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

## Goal

Recompose the reviewed DQNGuard extension into a substantially stronger archival article by rebuilding the reader-facing terminology, figure/table architecture, inherited-DQNGuard exposition, experiment description, and Results/Discussion around the frozen scientific evidence. Preserve the strong Introduction/Related Work and RQ architecture, eliminate experiment-system vocabulary from publication prose, and make the extension visibly substantial enough to stand apart from the original MILCOM DQNGuard paper.

## Repositories

### PADataset

- Intent: mutate
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: 821d46946758771c7363ad0da1960997e1eef673
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Continue from PADataset papers/dqnguard_journal_extension/recomposition/USER_VISUAL_REVIEW_2026-12-03.md and VERSION_HISTORY.md. Work on Hero v2 only. Compile and inspect the standalone hero plus manuscript-scale placement. Do not modify Table I or any other major visual until the user reviews Hero v2. Preserve V1/V2 checkpoints and do not reopen experiments.

## Remaining work

- Complete Hero v2 only, compile it at manuscript scale, and obtain user review before changing the next major visual artifact.
- Reconsider the study-evolution Table I concept and formatting; do not preserve the current three-way wide comparison by default.
- Repair the comparator heatmap colorbar so it sits fully outside the VarMax matrix.
- Redesign the selector table with conventional cells and separate mean/median/worst regret columns.
- Declutter the geometry-adaptive regime plot without covering data.
- Redesign the residual-risk matrix so regret is primary and geometry choice uses compact high-contrast encoding.
- After all artifact revisions, produce a new exact manuscript build/PDF SHA and page-by-page visual audit.
- Then resume public-URL insertion, venue fit, and advisor-ready Overleaf packaging.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/dqnguard-archival-recomposition-v1.json

Then read PADataset papers/dqnguard_journal_extension/recomposition/HANDOFF.md, USER_VISUAL_REVIEW_2026-12-03.md, and VERSION_HISTORY.md.
Query the current PADataset paper branch head.
Do not rely on previous conversation state.
Do not reopen experiments.
Follow the capsule's next_safe_action.
