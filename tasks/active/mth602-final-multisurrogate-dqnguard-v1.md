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

Build and evaluate a leakage-safe target-blind surrogate-all B/C expert gate over the completed 30 target×rep decision groups, freeze the simplest defensible picker under the MTH602 stop rule, and finish the final-project tables, figures, methods, results, discussion, limitations, and reproducibility package.

## Repositories

### PADataset

- Intent: mutate
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: befe383fd67c8bca8d8ce370344b33c7e13cd52f
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 70bb62215d698044d0304b13dec27f3835e2a963
- Remote verified: true

## Next safe action

First finish the reviewed Workspace Shell runtime activation and verify the MTH602 task can execute past the prior EVIDENCE_MOUNTPOINT_MISSING boundary. Then build the canonical 30-group surrogate-all B/C gate dataset and run leakage-safe leave-one-target-out deterministic gate experiments; do not use target outcomes in inference or tuning.

## Remaining work

- Complete the reviewed Workspace Shell runtime activation and rerun the failed MTH602 shell call.
- Assemble the canonical 30-row B/C gate dataset from allowed-side Rule A/B/C and geometry features plus retrospective B-won/C-won training labels.
- Run outer leave-one-target-out deterministic one/two-threshold and tiny rule-list gates with training-target-only tuning; use inner target blocking where practical.
- Only if needed, test a shallow decision tree and then a strongly regularized logistic gate under the same outer folds.
- Freeze the simplest defensible gate under the stop rule and compute final metrics, paired uncertainty, regret/rank/tail suppression, figures, methods/results/discussion/limitations/provenance, and Future Work.

## Blockers / gates

- Direct Workspace Shell use is waiting on live deployment of reviewed runtime 70bb62215d698044d0304b13dec27f3835e2a963; the prior call reached the launcher and failed with EVIDENCE_MOUNTPOINT_MISSING. GitHub-based scientific recovery remains available.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/mth602-final-multisurrogate-dqnguard-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
