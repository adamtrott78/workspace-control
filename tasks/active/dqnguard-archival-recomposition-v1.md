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
- Remote checkpoint: ff8446b43bfa8a550845a9e3be24f9d2287a1a82
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Do not edit manuscript prose yet. Create the durable user-review digest plus terminology/label, figure/table, conference-extension, and prose-style heuristic modules. In parallel, recover exact p/t replication semantics and the original-vs-current experiment identities only where this can be established without guessing. Commit these reader-interface artifacts before touching Section III.

## Remaining work

- Durably capture the 2026-12-02 manual-review critique and build the four new heuristic modules before editing prose.
- Recover exact replication/seed semantics and construct the paper-facing terminology dictionary.
- Reconstruct original DQNGuard versus current-study experiment/training/evidence differences before explaining performance changes.
- Redesign the article/hero figure/figure-table architecture around the RQs and anti-reheated-paper priority.
- Revise Methodology, Experimental Design, Results and Discussion section by section; preserve the strong parts of Introduction/Related Work.
- Integrate the final public repository/data-availability surface from padataset-public-reproducibility-release-v1.
- Evaluate TSP versus TDSC against the complete natural-length article and current official requirements.
- Build/review/package the advisor-ready Overleaf project; presentation work follows the stabilized manuscript/advisor-feedback stage.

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
