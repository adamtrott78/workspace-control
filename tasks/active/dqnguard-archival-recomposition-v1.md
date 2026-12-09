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
- Remote checkpoint: cbd1755d52c4b5f00a466d0783a2173abcf89202
- Remote verified: true

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 4ff562913b5fbfccf6a2c61db43a94440ce70367
- Remote verified: true

## Next safe action

User-review the corrected reproducible Figure 1 v4 render. Judge the immediate geometry/routing fixes first; banner visual treatment remains a separate advisor-gated question. Do not lock Figure 1 until user approves the corrected render.

## Remaining work

- FIGURE 1 COMPONENT DRAFTED, reproducible TikZ v4 spacing/routing regressions corrected and standalone compile PASS. Restored pre-deployment vertical clearance, visible confidence/feature gap, visible cross-target-switch arrow run, and clean three-segment deployment-config→live-path routing. Target-unknown banner treatment remains intentionally deferred in AQ-04.
- ARTICLE ARCHITECTURE REVIEW COMPLETE. AR-01/02/04/05/06/07/08/09/10/11/12/13/14/15/16/17 are locked/closed; AR-03 page policy is verified/applied; AR-18 experiment-freeze process remains frozen. Optional additions AQ-01 K-means baseline, AQ-02 edge compute/energy, and AQ-03 known-side error decomposition remain post-first-draft advisor-gated.
- AR-05 LOCKED/CLOSED. K-means/feature-distance OSR is treated as legitimate but representation-dependent; runtime clustering rejection is distinguished from pre-deployment feature-geometry surrogate selection; no energy/runtime superiority claim; no K-means experiment before the initial draft. Post-draft K-means baseline decision is recorded in 20_ADVISOR_QUESTION_QUEUE.md.
- AR-02 and AR-04 LOCKED/CLOSED. Frozen section order is now I Introduction → II Related Work → III Background and Surrogate-Selection Problem → IV Target-Blind Geometry-Adaptive Surrogate Selection → V Experimental Design → VI Results → VII Discussion → VIII Conclusion. MILCOM is comparison evidence, not prerequisite reading; TDSC remains self-contained and makes predecessor→unresolved problem→present response explicit in Introduction.
- AR-01 LOCKED/CLOSED. Promoted cross-paper heuristic: define system semantics affirmatively in prose first (what/when/information/role), then visualize them, keep captions concise/descriptive, and use corrective negation only when a genuine plausible ambiguity remains. This generalizes the anti-strawman rule and prevents caption-first methodological disclaimers.
- Publication vocabulary FROZEN with user approval. Central concepts: confidence-space geometry, feature-space geometry, target-blind geometry-adaptive surrogate selection. Supporting names: confidence-geometry shift score/selector, feature-geometry separation margin/selector, confidence-space nomination margin, surrogate-recall baseline, ideal geometry selector, ideal all-surrogate selector, RF-adapted DQN-IDS. Legacy A/B/C/oracle/project labels are internal only.
- User prose priority clarified: contrast constructions are allowed only when rejecting a real plausible competing interpretation. Never manufacture a strawman X or write 'not X' when X is factually true merely to dramatize Y. The article may truthfully say it both expands robustness evidence and introduces the geometry-adaptive method.
- User clarified the dominant manuscript priority: vocabulary repair plus the paradigm shift from project-era Rules B/C to confidence-space geometry and feature-space geometry are a major focus and the principal methodological innovation/contribution over original DQNGuard. Geometry-adaptive surrogate selection is the article-level extension. Section preservation is subordinate to this framing.
- User Dec. 2 critique weighting CORRECTED: directives are not equal. Tier 1 = publication vocabulary / reader-interface cleanup, geometry-adaptive framing, target-blind/no-target-leakage boundary, and removal of project-history labels. Tier 2 = scientific/argumentative structure. Tier 3 = preservation preferences such as keeping current Intro/Related Work/Methodology surfaces. See tdsc_methodology/12_USER_REVIEW_CROSSWALK.md.
- Composition/writing exemplar CW-05 Better Be Computer is COMPLETE: exact PDF SHA-256 2cf56688f8b7b9634d02f05ede48c22a68d6924561dbbaf8ac7ac0425aa4f9ff; exact Mathpix SHA-256 add3d3fae24829e8b2f520aca5783702958b176911c52861dd2ab33f0ccedfd5; 15/15 pages inspected; durable card composition_exemplars/CW05_BETTER_BE_COMPUTER.md.
- Composition/writing synthesis COMPLETE in 09_COMPOSITION_WRITING_HEURISTICS.md.
- Prior methodology classification COMPLETE in 10_PRIOR_HEURISTICS_CLASSIFICATION.md.
- Integrated pre-architecture policy COMPLETE in 11_TDSC_COMPOSITION_HEURISTICS.md.
- TDSC technical exemplar synthesis is COMPLETE and frozen in PADataset:papers/dqnguard_journal_extension/tdsc_methodology/08_TDSC_TECHNICAL_HEURISTICS.md at checkpoint 037bed4359c70a7c9df82e0f769bcc09c61fa487. Six technical roles A-F are covered; stop rule is active against collecting more technical exemplars without a named gap.
- Exemplar 04 Perception-Aware remains COMPLETE at PADataset 06c11eec4022262d414a3034b0549c7b455e863a.
- Continue the TDSC technical exemplar sequence one paper at a time only after Exemplar 04 is COMPLETE; do not synthesize final heuristics until the selected exemplar set is mature.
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
