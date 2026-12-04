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
- Remote checkpoint: 0c3d6550edf81b8fe3bafa324d431f13c932719e
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Exemplar 04 only: finish the CCS 2022 -> TDSC 2025 Perception-Aware extension audit using the authoritative public conference PDF (no user re-upload required), then durably promote papers/dqnguard_journal_extension/tdsc_methodology/exemplars/04_PERCEPTION_AWARE.md to COMPLETE before opening the next exemplar. Do not rewrite manuscript sections or touch new experiments.

## Remaining work

- Finish Exemplar 04 Perception-Aware by independently verifying the public CCS 2022 predecessor PDF, recording its SHA-256, rendering/inspecting all 15 pages, completing the conference-to-TDSC visual/structural delta, and promoting the card to COMPLETE.
- Continue the TDSC technical exemplar sequence one paper at a time; do not synthesize final heuristics until the selected exemplar set is mature.
- Analyze the separate composition/writing exemplar stream (vCNN, VeriFi, Invisible Finger, Alert Alchemy, Better Be Computer) for prose, section architecture, visual rhetoric, reviewer navigability, and conclusion/limitations craft.
- Derive TDSC-only heuristics, then classify and synthesize reusable non-IoT-J-specific heuristics from the prior journal-extension process.
- Only after heuristic synthesis, freeze the new TDSC article architecture and begin section-by-section / figure-by-figure / table-by-table manuscript reconstruction with user review.
- Keep the scientific experiment state frozen unless manuscript construction exposes a genuine evidence gap and separate authority is granted.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/dqnguard-archival-recomposition-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
