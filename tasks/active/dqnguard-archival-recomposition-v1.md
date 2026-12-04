<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/dqnguard-archival-recomposition-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: dqnguard-archival-recomposition-v1
- Title: DQNGuard archival manuscript recomposition for TSP/TDSC
- Status: IN_PROGRESS
- Current stage: tdsc_first_heuristics_reconstruction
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

## Notes

Critical user intent from 2026-12-02: the current draft is scientifically strong but its middle sections expose internal experiment vocabulary because data preparation/figure generation preceded the successful paper-composition methodology. Sections I–II are considered "mint"; Section III is good with targeted TLC; Sections IV–V and figures need the most structural rebuild. The user strongly endorses a redesigned hero figure that combines inherited DQNGuard/data/CNN flow with the new confidence-geometry/feature-geometry adaptive surrogate-selection mechanism and visibly quarantines the true unknown. Advisor Gokhan Kul explicitly advised shooting for ~12 pages and ensuring the extension cannot be dismissed as reheated main-conference work. Candidate venues are IEEE Transactions on Signal Processing or IEEE Transactions on Dependable and Secure Computing. The user may be largely offline tonight: front-load reasoning/provenance/heuristic/figure-planning work that is objectively verifiable; do not force low-value user decisions. If this chat dies, continue from this capsule and the durable artifacts it names, not from remembered prose.

2026-12-02 progress refresh: the heuristics/dictionary/provenance/rearchitecture and full manuscript recomposition stages are complete. Stable green recomposed head 9f9902ccda38dda9d084d834ab7e5d0e47235745 (build 47005405473). A subsequent 200-DPI audit found one clear layout waste: an optional regret boxplot occupied almost an entire page. Current final-layout candidate 71138e9f8272607c20e76e5c27f7b30f6c5f4528 removes that redundant visual, declutters the geometry regime map, and simplifies the hero's target-quarantine annotation. The paper-facing text audit is clean of PA IDs, p/t IDs, A/B/C rule names, DQN-IDS-style, internal code variables, and journal/conference-as-method vocabulary.

2026-12-03 user visual review: manuscript vocabulary/composition improved and prior whitespace defect is fixed, but the visual system requires artifact-by-artifact refinement. Hero figure has crossing/awkward connectors and overlapping/out-of-frame visual structure; Table I concept/format is questioned; comparator heatmap colorbar overlaps matrix; selector table needs conventional columns/cells; gate regime map is cluttered; residual-risk matrix has repetitive low-contrast text. Visual-review details and version history are durable in PADataset recomposition docs.

2026-12-03 venue reset: advisor/user selected IEEE Transactions on Dependable and Secure Computing (TDSC) as the exclusive primary target. IoT-J is a fallback only after TDSC rejection. Current manuscript versions remain preserved. Visual-refinement work is suspended while the paper-construction methodology is rebuilt from TDSC-specific exemplars and heuristics, then synthesized with reusable prior journal-extension/writing heuristics.

2026-12-03 TDSC-first methodology handoff: target venue is now IEEE Transactions on Dependable and Secure Computing (TDSC) first; IEEE IoT-J is fallback only after a TDSC rejection. Existing 10-page reviewed and 11-page recomposed manuscripts are preserved baselines, not composition authority. The paper is being rebuilt from heuristics before any further manuscript rewrite. Technical exemplar cards 01 IS-WARS, 02 CARD, and 03 SMILE are complete under the PDF + Mathpix + per-page visual-audit standard. Exemplar 04 Perception-Aware (CCS 2022 -> TDSC 2025) is the sole current exemplar; its TDSC analysis is substantively complete at PADataset 0c3d6550edf81b8fe3bafa324d431f13c932719e, with final public conference-PDF verification/15-page visual audit and card promotion to COMPLETE still required. Do not ask the user to re-upload the conference paper; authoritative public source is "Perception-Aware Attack: Creating Adversarial Music via Reverse-Engineering Human Perception" (CCS 2022 / arXiv 2207.13192). The Lambda corpus at ~/publication-exemplars-incoming contains 21 PDF + 21 Mathpix pairs, and the user rendered all 21 PDFs to per-page PNG directories with every per-paper page-count check PASS. Composition/writing exemplar track is also established (vCNN, VeriFi, Invisible Finger, Alert Alchemy, Better Be Computer). Strict one-exemplar-at-a-time analysis remains mandatory. No scientific experiments are reopened.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable Workspace Control task:
Task capsule: tasks/active/dqnguard-archival-recomposition-v1.json

Recover the exact capsule and referenced PADataset state before substantive work.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
