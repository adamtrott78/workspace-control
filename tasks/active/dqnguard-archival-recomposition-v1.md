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

- Current stage: full_recomposed_render_review

## Goal

Recompose the reviewed DQNGuard extension into a substantially stronger archival article by rebuilding the reader-facing terminology, figure/table architecture, inherited-DQNGuard exposition, experiment description, and Results/Discussion around the frozen scientific evidence. Preserve the strong Introduction/Related Work and RQ architecture, eliminate experiment-system vocabulary from publication prose, and make the extension visibly substantial enough to stand apart from the original MILCOM DQNGuard paper.

## Repositories

### PADataset

- Intent: mutate
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: 9f9902ccda38dda9d084d834ab7e5d0e47235745
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

Continue from PADataset recomposition handoff papers/dqnguard_journal_extension/recomposition/HANDOFF.md. First validate the exact current paper-branch head; if the final-layout candidate builds, download its PDF artifact and perform a full 200-DPI page audit. Fix only concrete layout/readability defects. Do not reopen experiments, do not start presentation work, and do not create the final Overleaf ZIP until the recomposed render is stable.

## Remaining work

- Validate final-layout candidate 71138e9f8272607c20e76e5c27f7b30f6c5f4528 or its exact successor: the redundant regret figure is removed, the geometry regime map is decluttered, and the hero target-quarantine path is simplified.
- Download the exact successful PDF artifact, render every page at 200 DPI, and record final page count/PDF SHA plus any remaining float/readability fixes.
- Insert the public repository/data-availability surface produced by padataset-public-reproducibility-release-v1 when its final URLs are available.
- Evaluate TSP versus TDSC against the stable recomposed article and current official venue requirements; compress only if venue fit requires it.
- Create the advisor-ready self-contained Overleaf ZIP after manuscript/render validation and public-availability wording are stable; presentation work follows advisor feedback.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/dqnguard-archival-recomposition-v1.json

Then read: papers/dqnguard_journal_extension/recomposition/HANDOFF.md in adamtrott78/PADataset.
Query the current PADataset paper branch head before making changes.
Do not rely on previous conversation state.
Do not reopen scientific experiments.
Follow the capsule's next_safe_action.
