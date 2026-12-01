<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/mth602-final-multisurrogate-dqnguard-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: mth602-final-multisurrogate-dqnguard-v1
- Title: MTH 602 final project / PADataset multi-surrogate DQNGuard
- Status: IN_PROGRESS
- Current stage: surrogate_all_bc_gate_and_final_project_closeout
- Capsule schema: v2

## Goal

Build and evaluate a leakage-safe target-blind surrogate-all B/C expert gate over the completed 30 target×rep decision groups, freeze the simplest defensible picker under the MTH602 stop rule, and finish the final-project tables, figures, methods, results, discussion, limitations, and reproducibility package.

## Next safe action

Build the canonical 30-group surrogate-all B/C gate dataset from target-blind allowed-side evidence and immediately run leakage-safe outer leave-one-target-out deterministic gate experiments. Do not use target outcomes in inference or tuning; target U-F1/KR/OSR are evaluation labels only after each held-out fold is frozen.

## Blockers / gates

- None.

## Remaining work

- Assemble the canonical 30-row B/C gate dataset from allowed-side Rule A/B/C scores/ranks, B/C confidence margins, cross-ranks, normalized strengths, P1-drop, top-two-gap-drop, entropy-rise, centroid-margin, feature-distance, feature-boundary, surrogate/known-distance ratio, and allowed known/surrogate validation quantities.
- Run outer leave-one-target-out deterministic one-threshold, two-threshold, and tiny rule-list gates with all tuning/model choice restricted to the four training targets; use inner target blocking where practical.
- Only if deterministic rules materially underperform, test a tightly depth-constrained decision tree, then a strongly regularized logistic gate under the same outer folds.
- Freeze the simplest leakage-safe gate that satisfies or best approaches the MTH602 stop rule and compute final U-F1/KR/OSR uncertainty, paired gains, oracle-gap closure, rank/regret, per-target/per-rep behavior, switching, seed responsiveness, and catastrophic-tail suppression.
- Produce the final MTH602 tables, figures, methods, results/discussion, limitations, exact provenance/reproducibility, and Future Work; do not run generated/synthetic-surrogate experiments.

## Current verified execution state

- Workspace Control front door: current surrogate-all stage; stale workspace_shell_bootstrap projection resolved.
- PADataset execution SHA: `befe383fd67c8bca8d8ce370344b33c7e13cd52f` verified by Workspace Shell.
- Scientific action: assemble the 30-group B/C gate dataset and run leakage-safe leave-one-target-out deterministic gates now.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by: tasks/active/mth602-final-multisurrogate-dqnguard-v1.json

Trust the authoritative capsule plus exact Git/runtime evidence. Do not re-open the resolved infrastructure incident. Proceed directly with the surrogate-all B/C gate experiment.
