<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/mth602-final-multisurrogate-dqnguard-v1.json

## Task

- ID: mth602-final-multisurrogate-dqnguard-v1
- Status: IN_PROGRESS
- Current stage: surrogate_all_bc_gate_and_final_project_closeout

## Frozen scientific decision

- **Rule-B-margin B/C gate v1 is frozen.**
- Gate: `TRUST_RULE_C` iff Rule-B top1-minus-top2 margin >= `39.37067277177854`; otherwise `TRUST_RULE_B`.
- Outer leave-one-target-out result: **U-F1 0.910396**, **KR 0.056167**, **OSR macro-F1 0.903917**.
- Expert-choice accuracy: **24/30 (80%)**.
- All 7 cases where Rule C loses to Rule B by >=0.10 U-F1 are demoted to B.
- PA2: B on 6/6 reps; catastrophic Rule-C tail suppressed.
- **MTH602 stop rule met. Do not run tree/logistic/direct-four-way/synthetic selectors.**

## Next safe action

Freeze Rule-B-margin gate v1 and proceed directly to MTH602 final-project closeout. Do not run the shallow tree, logistic gate, direct four-way surrogate-all classifier/ranker, or generated/synthetic-surrogate experiments. Persist canonical gate artifacts, then build final tables/figures and report text.

## Remaining work

- Persist the canonical machine-readable 120-candidate table, 30 cross-fitted gate decisions, and frozen gate summary into PADataset research artifacts.
- Produce robustness table/figures, Rule A/B/C comparison, frozen B/C gate comparison, picker regret/rank figure, and seed-responsiveness/choice figure.
- Produce the final DQNGuard vs DQN-IDS vs VarMax vs random vs Rule A/B/C vs frozen gate vs oracle comparison.
- Write final methods, results/discussion, limitations, exact provenance/reproducibility, and Future Work for the MTH602 package; generated/synthetic-surrogate experiments remain deferred.

## Infrastructure

- Workspace Control front door is healthy.
- Workspace Shell verified PADataset at `befe383fd67c8bca8d8ce370344b33c7e13cd52f`.
- Infrastructure is not a scientific blocker.

## Fresh-chat initialization

Continue from the authoritative JSON capsule. Do not reopen the resolved infrastructure incident or invent additional selector rules. Proceed directly with final-project closeout.
