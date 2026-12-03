<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/mth602-final-multisurrogate-dqnguard-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: mth602-final-multisurrogate-dqnguard-v1
- Title: MTH 602 final project / PADataset multi-surrogate DQNGuard
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Produce the MTH602 final report as an IEEE-style journal manuscript draft using the frozen six-rep robustness/B-C gate evidence package, then derive the required ~10-minute final presentation from the same figures/tables and narrative. No new experiments unless a concrete evidence gap is discovered.

## Repositories

### PADataset

- Intent: mutate
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: f532994d4cd6d0192230dbf474a82594e8f9c8ba
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: b788782e70604be0f8579ab32b2fba57caf31896
- Remote verified: true

## Next safe action

Execute the two child tasks independently and in parallel: dqnguard-archival-recomposition-v1 begins with heuristics/dictionary/provenance work before any prose edits; padataset-public-reproducibility-release-v1 begins with non-destructive public-surface inventory/release design. Do not reopen scientific experiments. Do not begin the presentation until the recomposed manuscript/Overleaf package is stable.

## Remaining work

- Run child task dqnguard-archival-recomposition-v1 for the heuristics-first manuscript rebuild; scientific experiments remain frozen.
- Run child task padataset-public-reproducibility-release-v1 for public repository/reproducibility/data-release infrastructure without manuscript composition edits.
- After the recomposed manuscript is stable, produce and validate the Overleaf-ready source package and obtain advisor feedback.
- Apply targeted advisor revisions.
- Build the ~10-minute MTH602 presentation from the final manuscript using the existing MILCOM presentation infrastructure.
- Complete final course/reproducibility closeout.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/mth602-final-multisurrogate-dqnguard-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
