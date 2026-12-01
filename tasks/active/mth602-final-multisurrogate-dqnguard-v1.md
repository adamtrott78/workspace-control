<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: `tasks/active/mth602-final-multisurrogate-dqnguard-v1.json`

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: `mth602-final-multisurrogate-dqnguard-v1`
- Title: MTH 602 final project / PADataset multi-surrogate DQNGuard
- Status: IN_PROGRESS
- Capsule schema: v2
- Current stage: `journal_manuscript_build_and_review`

## Goal

Produce the MTH602 final report as an IEEE-style journal manuscript draft using the frozen six-rep robustness/B-C gate evidence package, then derive the required ~10-minute final presentation from the same figures/tables and narrative. No new experiments unless a concrete evidence gap is discovered.

## Repositories

### PADataset

- Intent: mutate
- Remote branch: `mth602-final-multisurrogate-dqnguard-v1`
- Remote checkpoint: `b7d40dc7f5cc4e217a66ac17f7fbeb5c377a0f52`
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: `main`
- Capsule checkpoint remains the previously recorded task-state lineage until the authority/front-door refresh completes.

## Current paper state

- Six priority exemplars: complete.
- Journal composition heuristic synthesis: complete.
- Manuscript blueprint: complete.
- First complete IEEE-style journal manuscript draft: present.
- Scientific experimentation: frozen.
- DQNGuard prior conference citation: NSF PAR record `10720777`; no DOI.
- Current task is manuscript build/review, not selector invention.

## Next safe action

Reconcile Workspace Shell authority to PADataset b7d40dc7f5cc4e217a66ac17f7fbeb5c377a0f52 using the existing rollback-capable multirepo refresh. Require DURABLE_TASK_BINDINGS=PASS, LOCAL_TASK_AUTHORITY=PASS, WORKSPACE_SHELL_MULTIREPO_UPGRADE=PASS, clean Workspace Shell PADataset git_head=b7d40dc7f5cc4e217a66ac17f7fbeb5c377a0f52, current manuscript-stage QUERY_STATUS, and an exact front-door task_state_sha. Then resume the exact-head journal manuscript build/review. Do not reopen experiments.

## Remaining work

- Treat PADataset papers/dqnguard_journal_extension/HANDOFF_CURRENT.md and PAPER_PRODUCTION_CHECKLIST.md as the paper-production authority.
- Refresh Workspace Shell and the front-door task-state snapshot to the exact PADataset manuscript checkpoint b7d40dc7f5cc4e217a66ac17f7fbeb5c377a0f52 through the existing rollback-capable authority workflow; do not bypass the SHA gate.
- Resume the exact-head manuscript build and page-render review after the authority refresh passes.
- Complete the manuscript three-view/reviewer/hostile-low-effort-reader clarity passes; do not reopen scientific experiments unless manuscript construction exposes a genuine evidence gap.
- Obtain advisor/professor feedback, apply targeted revisions, then derive the ~10-minute final presentation from the frozen manuscript evidence/story.
- Finish mechanical/reproducibility verification and MTH602 closeout.

## Blockers / gates

- Workspace Shell authority and Workspace Control front-door projection are stale relative to PADataset manuscript checkpoint b7d40dc7f5cc4e217a66ac17f7fbeb5c377a0f52; exact authority refresh and acceptance are required before Workspace Shell is used again.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: `tasks/active/mth602-final-multisurrogate-dqnguard-v1.json`

Treat the capsule, exact Git/runtime evidence, and PADataset paper-production files as the authority.
Do not rely on stale experiment-era task projections.
