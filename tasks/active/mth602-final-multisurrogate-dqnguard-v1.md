<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/mth602-final-multisurrogate-dqnguard-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: mth602-final-multisurrogate-dqnguard-v1
- Title: MTH 602 final project / PADataset multi-surrogate DQNGuard
- Status: IN_PROGRESS
- Current stage: paper_figure_package_and_final_writeup

## Goal

Use the frozen six-rep robustness study and leakage-safe B/C gate to build one evidence-grounded figure/table package reused by the MTH602 final presentation/report and the DQNGuard IEEE journal extension, then adapt the MILCOM manuscript methodology without collecting new data.

## Frozen scientific result

- B/C gate: TRUST Rule C iff Rule-B top1-minus-top2 margin exceeds the cross-fitted threshold; otherwise trust Rule B.
- Cross-fitted U-F1: 0.910396 ± 0.109285.
- Cross-fitted KR: 0.056167 ± 0.006046.
- Cross-fitted OSR macro-F1: 0.903917 ± 0.071835.
- Rule-C losses >=0.10 U-F1 demoted: 7/7.
- No new experiments or synthetic/generated surrogate runs are required for current MTH602/journal scope.

## Paper/evidence workspace

- `papers/dqnguard_journal_extension/DATA_REGISTRY.md`
- `papers/dqnguard_journal_extension/PAPER_GROUND_TRUTH.md`
- `papers/dqnguard_journal_extension/PAPER_EVIDENCE_MAP.md`
- `papers/dqnguard_journal_extension/FIGURE_PLAN.md`
- `papers/dqnguard_journal_extension/PAPER_PLAN.md`

## Next safe action

Create Figure 1 only: the DQNGuard six-rep averaged 20-cell Target--Surrogate U-F1 heatmap. Read docs/experiments/multisurrogate_dqnguard/results/all_seed_l2o_cell_summary_v1.csv; use papers/milcom2026/figures/target_surrogate_matrix/make_target_surrogate_matrix.py as the historical style/reproducibility starting point; write the new generator and outputs under papers/dqnguard_journal_extension/figures/. Do not modify historical MILCOM assets and do not run new experiments.

## Frozen figure order

1. DQNGuard six-rep averaged 20-cell Target--Surrogate U-F1 heatmap.
2. DQNGuard / DQN-IDS-style / VarMax three-panel heatmap.
3. Overall 120-direction method comparison.
4. Random → A → B → C → B/C Gate → meta-oracle → full oracle progression.
5. Rule-B margin vs U-F1(C) − U-F1(B) gate-explanation scatter.
6. Per-target B/C/gate comparison emphasizing PA2 tail suppression.
7. Selector regret/rank distribution.
8. Seed-responsiveness / surrogate-choice grid.

## Writing workflow

After figures/tables are reviewed, use `papers/CONTEXT.md` and the historical MILCOM source as the composition methodology. Reuse unchanged technical material selectively; expand experiments/results/discussion around the new six-rep robustness and gate evidence. The same assets feed the MTH602 presentation/report and the journal manuscript.
