<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: `tasks/active/mth602-final-multisurrogate-dqnguard-v1.json`

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: `mth602-final-multisurrogate-dqnguard-v1`
- Status: active
- Current durable stage ID: `tracka_surrogate_selector_retest`
- Workspace Control PR: #640

## Immediate state

The frozen t007 competent-backbone bank is complete: **10/10 unordered leave-two-out backbones**.

The standard-DQNGuard directional OSR matrix is complete: **20/20 directional cells**.

Do not retrain or alter either frozen result set.

The matched-control matrix is **closed and validated at 20/20 canonical directional cells** from PADataset PR #56 exact head `17c991dd41c16099a679cc4ad81230c7616a0db1`.

Canonical recovery identities:
- PA4 <- PA3: run `45565602436`, job `139039493921`
- PA4 <- PA2: run `45565606606`, job `139039506686`

Excluded as superseded/noncanonical:
- original/recovery attempts `45509159615`, `45509140807`
- V1 replacements `45565324045`, `45565327001`
- prior duplicates `45517031611`, `45517036169`

Artifact audit:
- **20/20** unique directional result records COMPLETE
- **20/20** scientific receipts PASS
- **10/10** unique frozen backbones represented
- exact PR #56 candidate SHA preserved
- target labels used for tuning: **false**
- both controls fitted/frozen before target-test materialization: **true**
- standard DQNGuard threshold source: **known-only**
- no frozen recipe/checkpoint/threshold/selector/control/retry policy changed

Matched U-F1 summary:
- DQNGuard mean: **0.665583**
- DQN-IDS-style mean: **0.292854**
- VarMax mean: **0.706131**
- DQNGuard - DQN-IDS-style: **+0.372730 mean**, 14/20 wins, 95% paired-cell t-CI **[+0.156234, +0.589226]**
- DQNGuard - VarMax: **-0.040548 mean**, 12/20 wins, 95% paired-cell t-CI **[-0.136794, +0.055698]**

Target-level DQNGuard U-F1 deltas vs DQN-IDS / VarMax:
- PA1: **+0.440059 / -0.017370**
- PA2: **+0.272857 / -0.115109**
- PA3: **+0.687328 / +0.127035**
- PA4: **+0.017795 / -0.163635**
- PA8: **+0.445609 / -0.033660**

Geometry result: DQNGuard-minus-VarMax U-F1 increases with the frozen Rule-B confidence-geometry score (Spearman rho **+0.541**, p **0.0137**); no comparable monotonic signal was observed for frozen Rule-C centroid margin or feature-distance score.

## Multi-seed transition gate

The control prerequisite is satisfied, but **no seed admission is authorized yet because the seed identities are not actually frozen in durable state**.

The durable plan fixes the budget at:
- 5 partition seeds
- 10 model/training seeds per partition
- 10 canonical pairs
- 2 directional OSR cells per pair

But it does **not** contain:
- the explicit 5 partition-seed values;
- the explicit 10 model/training-seed values;
- a frozen DQN-seed policy (E1 still says `TBD; proposed fixed main-seed + separate sensitivity`).

Stage `final_seeded_robustness` explicitly requires those seed semantics before spending the 5x10 budget. Do not invent seed identities or admit jobs until that reviewed durable freeze exists.

## Controller/runtime state

PADataset workflow authority PR #57 is merged to main `7cfe0ab61cc16785f4d267273b48a63361c595dd`.

Lane A v4 trusted workflow:
- blob `39190413abbd801bd6d25c2166ac36a7a69968fb`
- controller policy SHA256 `ad776c6a684b430924e9000fca11ecf7d96e850122eac4aa2f439960c19891b7`

Lane B v9 trusted workflow:
- blob `6753795041090a5331a80354f59945be006ac889`
- controller policy SHA256 `42a5e2c09d2765e74458902d9701c0a4a50ecdb26424d5a54cef0da8a3284e8e`

The final anti-spam/liveness controller repair is active:
- source head `41ab0f9a47f993f1903947effceb6cda5bded6b1`
- controller SHA256 `9ee25a498e9e49a502590f60a701d5d1e3f0e392626204bec47ba628801eb102`
- transaction receipt `/var/lib/workspace-ci/v3/padataset-scientific/controller-repair/transactions/refresh-60a04761-869b-4be3-8a67-009a0c5f801a/receipt.json`

It fixes:
- GitHub rate-limit backoff using `X-RateLimit-Reset` / `Retry-After`
- skipping unrelated workflows before spending `/jobs` REST calls
- newest-active-run-first scanning
- bounded REST discovery after `MaxRunners` trusted demand is found

Operational proof: after the exhausted GitHub core quota reset, both GPU lanes automatically transitioned one existing control job from queued to running without controller restart or re-admission.

## Canonical Rule B/C replication

PADataset PR #55:
- branch `mth602-rulebc-selector-geometry-v1`
- exact head `59afa36826709531e64211af3c175e0378048f19`

Ignore superseded head `f7204ae2649de3a5525c8bd8eca6ab4b88753305` completely.

Canonical geometry runs:
- PA1-PA2: `45495502469`
- PA1-PA3: `45484994589`
- PA1-PA4: `45482247014`
- PA1-PA8: `45482253152`
- PA2-PA3: `45482259788`
- PA2-PA4: `45482263820`
- PA2-PA8: `45482269250`
- PA3-PA4: `45482273141`
- PA3-PA8: `45482281469`
- PA4-PA8: `45482289533`

All 10 scientific receipts PASS. Frozen historical formulas only. `target_labels_used_for_tuning=false`; `target_test_consumed=false`.

## Selector results already established

Historical:
- Rule A paper-era Spearman rho ~ -0.075
- Rule B paper-era Spearman rho ~ -0.552
- Rule C best simple feature rho ~ +0.406; exact best-surrogate selection 1/5

Repaired Rule A:
- target-centered Spearman rho +0.600, p 0.00516
- exact top-1 0/5
- top-2 4/5
- mean oracle regret 0.06420

Repaired Rule B:
- raw rho +0.263, p 0.262
- target-centered rho +0.335, p 0.148
- within-target permutation p ~0.196
- exact top-1 1/5
- top-2 3/5
- mean oracle regret 0.04876
- Rule A vs Rule B rho ~0.870
- partial Pearson after residualizing both on Rule A: r ~ -0.007, p ~0.978
- same-backbone delta Rule-B vs delta U-F1: rho -0.636, p 0.0479
- higher Rule-B direction wins only 2/10

Interpretation: Rule B is strongly redundant with Rule A and shows a Simpson-style reversal between cross-backbone and within-backbone behavior.

Repaired Rule C:
- raw rho +0.150, p 0.527
- target-centered rho -0.119, p 0.618
- within-target permutation p ~0.694
- exact top-1 2/5
- top-2 2/5
- mean oracle regret 0.01664

Rule C selections:
- PA1 -> PA4: exact winner
- PA2 -> PA3: 0.90754 vs oracle PA8 0.98476; regret 0.07722
- PA3 -> PA1: 0.98656 vs oracle PA2 0.98718; regret 0.00062
- PA4 -> PA1: exact winner
- PA8 -> PA4: 0.97389 vs oracle PA2 0.97926; regret 0.00538

Thus Rule C is exact 2/5, but 4/5 choices are within 0.01 U-F1 of oracle.

Same-backbone Rule C:
- higher centroid-margin direction wins 9/10
- only mismatch PA1-PA2
- exact sign-test p 0.02148
- delta centroid margin vs delta U-F1 rho +0.612, p 0.05997

Exploratory `feature_distance_score` is NOT the frozen Rule C scalar:
- within-backbone delta feature-distance vs delta U-F1 rho ~ -0.903, p ~0.000344
- mechanism evidence only; do not promote to a new selector

Target-aware confusion-exclusion diagnostic:
- target-centered rho ~ +0.530
- exact winner 4/5
- mean oracle regret ~0.000748
- oracle/mechanism diagnostic only; NOT deployable

## Scientific interpretation already established

Surrogate transferability is not intrinsic to a surrogate PA.

It depends jointly on:
1. leave-two-out backbone/representation geometry,
2. target-versus-surrogate directional role,
3. how the surrogate occupies the known confidence/feature manifold.

Rule C has meaningful same-backbone directional signal but poor cross-backbone calibration. Rule B is largely redundant with Rule A. The paper-era ordering was heavily entangled with weak backbone geometry; repaired within-target rankings are effectively uncorrelated with the old ordering.

## Matched controls closed

PADataset PR #56 exact head `17c991dd41c16099a679cc4ad81230c7616a0db1` is closed at **20/20 canonical directional cells**.

Canonical overnight recoveries:
- PA4 <- PA3: run `45565602436`, job `139039493921`
- PA4 <- PA2: run `45565606606`, job `139039506686`

Excluded from analysis as superseded/noncanonical:
`45509159615`, `45509140807`, `45565324045`, `45565327001`, `45517031611`, `45517036169`.

Validation:
- 20/20 unique directional result records COMPLETE
- 20/20 scientific receipts PASS
- 10/10 frozen canonical backbones represented
- target-test firewall preserved
- no frozen recipe/checkpoint/threshold/selector/control/retry policy changed

Matched U-F1:
- DQNGuard mean **0.665583**
- DQN-IDS-style mean **0.292854**
- VarMax mean **0.706131**
- DQNGuard - DQN-IDS-style: **+0.372730** mean, 14/20 wins, 95% paired-cell t-CI **[+0.156234, +0.589226]**
- DQNGuard - VarMax: **-0.040548** mean, 12/20 wins, 95% paired-cell t-CI **[-0.136794, +0.055698]**

Target-level DQNGuard deltas vs DQN-IDS / VarMax:
- PA1: +0.440059 / -0.017370
- PA2: +0.272857 / -0.115109
- PA3: +0.687328 / +0.127035
- PA4: +0.017795 / -0.163635
- PA8: +0.445609 / -0.033660

Frozen Rule-B confidence-geometry score correlates with DQNGuard-minus-VarMax U-F1:
Spearman rho **+0.541**, p **0.0137**. Frozen Rule-C centroid margin and feature-distance do not show a comparable monotonic matched-control delta signal.

## Final multi-seed robustness candidate

PADataset draft PR #58:
- branch `mth602-final-robustness-seed-freeze-v1`
- exact candidate head `3fd1454bc20b89580f14c2e319d9b33766ea14b5`
- base: PR #56 exact head `17c991dd41c16099a679cc4ad81230c7616a0db1`
- status: **VALIDATED CANDIDATE / NOT AUTHORIZED FOR SCIENCE**

Why PR #58 is needed: the frozen 5 x 10 design requires independent partition variance and model/training variance, but the legacy trainer's single `seed` controls both the data partition and training RNG/DataLoader order.

Candidate seed freeze:
- partition seeds: `[0,1,2,3,4]`
- training/model seeds: `[0,1,2,3,4,5,6,7,8,9]`
- standard-DQNGuard DQN seed for the main factorial: **42** (preserves the existing frozen evaluator)
- separate DQN-seed sensitivity: deferred; not a third factorial axis
- existing exact seed-0 matrix may count only as `partition_seed=0, training_seed=0` when exact recipe/artifact-compatible

Candidate RNG roles:
- `partition_seed`: split construction and deterministic OSR calibration-subset selection
- `training_seed`: Python/NumPy/PyTorch/CUDA model RNG plus DataLoader ordering/worker RNG
- fixed DQN seed 42: DQN initialization/fitting during the main factorial

Candidate validation:
- `job-515220a4-077f-404a-981b-aaecd662e677`: **4 passed**
- `job-abb4bb10-b745-411c-bc6d-0261fbb46bfe`: **12 passed**
- broader Stage03 deterministic source-string test is a proven pre-existing base failure, reproduced on PR #56 as `job-57d339a6-0773-43d6-992b-8fea6224526c`; it is not caused by PR #58

### Exact current gate

**SEED FREEZE ACCEPTED — SCIENCE ADMISSION AUTHORIZED THROUGH EXISTING BOUNDED PATHS.**

Accepted exact candidate SHA: `3fd1454bc20b89580f14c2e319d9b33766ea14b5`.

Accepted design:
- partition seeds `[0,1,2,3,4]`
- training/model seeds `[0,1,2,3,4,5,6,7,8,9]`
- fixed standard-DQNGuard DQN seed `42` for the main factorial
- separate DQN-seed sensitivity deferred

No merge authority was granted.

Next: generate and validate the immutable execution-package manifests, bind that derived exact SHA, then admit bounded train_backbone jobs on the two existing scientific GPU lanes.

Historical pre-acceptance gate text follows for provenance only:

Do **not** admit multi-seed science yet.

The numeric seed values were intentionally deferred in the earlier design and therefore were not previously authorized. PR #58 is a candidate proposal, not authority.

Required next action: explicitly accept the PR #58 seed freeze (partition seeds 0..4, training/model seeds 0..9, fixed DQN seed 42 for the factorial). After that acceptance:
1. bind the accepted exact candidate SHA;
2. generate immutable per-cell manifests;
3. validate the generated manifests;
4. admit through the existing bounded train_backbone / directional-evaluator paths only.

No merge authority is implied.

## Final robustness execution package

Seed freeze accepted and package validated.

PADataset PR #58:
- accepted candidate SHA `3fd1454bc20b89580f14c2e319d9b33766ea14b5`
- validated execution-package SHA `af4e2835b4e066a501b42e4b1558bee42cab9f8f`
- 500 immutable backbone manifests = 10 canonical pairs x 5 partition seeds x 10 training/model seeds
- partition seeds `[0,1,2,3,4]`
- training/model seeds `[0,1,2,3,4,5,6,7,8,9]`
- main-factorial standard-DQNGuard seed `42`
- seed-0 frozen artifacts are compatibility candidates only; do not rerun or count them until exact compatibility is checked
- validation receipt `job-5df04c94-5332-46fa-b5c0-e9ba244543d2`: **14 passed**

Authorized first wave:
- lane A: PA1-PA2, partition 0, training 1, `manifests/configs/mth602_final_robustness_v1/PA1-PA2/p00_t01.json`
- lane B: PA1-PA3, partition 0, training 1, `manifests/configs/mth602_final_robustness_v1/PA1-PA3/p00_t01.json`

Authority: bounded scientific admission is authorized through the existing `/lambda-scientific` and `/lambda-scientific-2` train_backbone paths. No merge authority and no frozen-policy changes.

First wave admitted:
- lane A — PA1-PA2 p00/t01: comment `7173344721`, run `45692779142`, job `139482306314`, QUEUED
- lane B — PA1-PA3 p00/t01: comment `7173345345`, run `45692782898`, job `139482318252`, QUEUED

Backfill rule: only after terminal SUCCESS on a lane, record artifact identity/digest and admit the next not-yet-admitted non-p00/t00 manifest on that same lane. Never duplicate an admitted/running/successful identity. Seed-0 p00/t00 cells remain compatibility candidates until exact artifact compatibility is proven.

## Final stage

Synthesize:
1. paper-era geometry,
2. repaired competent-backbone seed-0 geometry,
3. matched DQN-IDS/VarMax controls,
4. multi-seed robustness.

Then close the scientific task.

## Fresh-chat initialization

Use connected GitHub / Workspace tools directly.

Re-read Workspace Control PR #640 and:
`tasks/active/mth602-final-multisurrogate-dqnguard-v1.json`

before acting. Treat the capsule plus exact Git/runtime evidence as authoritative. Do not reconstruct stale state from previous chat prose when durable state disagrees.


## Post-final-run handoff — 2026-11-29

### Immediate gate

The final reduced robustness design is **60 backbone cells / 120 directional OSR results per method**:
- 10 canonical `p0t0` competent backbones are reused.
- 50 train-required identities cover `p1t0,p2t0,p3t0,p4t0,p0t1` across 10 unordered pairs.
- Two `p0t1` cells (PA1-PA2 and PA1-PA3) were completed earlier and are valid reused final-science cells.

At handoff preparation time, the **only genuinely unfinished training cell** is:
- `PA3-PA8 p2t0`
- recovery workflow run `46286993873`
- exact bounded request: `/lambda-scientific-2 3df8fc990e3c8e23e818b71eb2f415e66d1570de train_backbone:manifests/configs/mth602_final_robustness_v1/PA3-PA8/p02_t00.json`

Do not begin final analysis until that training and its cached/frozen DQNGuard, DQN-IDS-style, and VarMax OSR result are terminal SUCCESS.

### Mandatory artifact-cleanliness gate

The local dashboard is **not authoritative for final aggregate means** until smoke artifacts are excluded.

A concrete collision was proven:
- the dashboard displayed `PA1-PA2 p1t0 SUCCESS 2/2`;
- the 2-epoch object is an infrastructure smoke config with `scientific_role=INFRASTRUCTURE_PIPELINE_SMOKE_ONLY` and `final_science_eligible=false`;
- the real final `PA1-PA2 p1t0` run is workflow `45941183333`, configured for 60 epochs, trained through epoch 13/60, early-stopped normally with best epoch 3, elapsed ~3160 s;
- `PA1-PA2 p2t0` run `45941184981` is likewise valid: 60-epoch config, epoch 13/60 terminal, best epoch 3, elapsed ~3206 s;
- reused pilots are also valid 60-epoch-regimen runs: `PA1-PA2 p0t1` run `45692779142` early-stopped at epoch 12 (best 2), and `PA1-PA3 p0t1` run `45692782898` at epoch 28 (best 18).

Before any paper number or selector result:
1. rebuild the canonical final-science-only result inventory;
2. exclude every `mth602_robust_smoke_*` artifact/result, every `final_science_eligible=false` result, and all superseded/duplicate attempts;
3. include exactly 60 backbone identities and exactly 120 directional results per method;
4. bind every row to exact artifact/checkpoint/config provenance.

Do **not** quote the dashboard's current aggregate U-F1 values as final results until this reconciliation is complete.

### Phase 1 — final robustness metrics

Build one canonical long table with:
- canonical pair
- target
- surrogate
- partition seed
- training seed
- replication ID
- artifact/checkpoint provenance
- method
- unknown F1 (U-F1)
- known reject rate (KR)
- OSR macro-F1

For DQNGuard, DQN-IDS-style, and VarMax report:
- mean, sample SD, median, and 95% CI for U-F1, KR, and OSR macro-F1;
- target-, surrogate-, unordered-pair/backbone-, partition-seed-, and training-seed summaries;
- paired DQNGuard-minus-DQN-IDS and DQNGuard-minus-VarMax differences;
- lower-tail/worst-case behavior;
- method winner frequency and ranking stability.

Use grouped/paired uncertainty because rows sharing a target/replication or unordered backbone are dependent.

### Phase 2 — surrogate picker Rules A/B/C across all seeds

There are **30 picker decision groups**:
- 5 true targets × 6 replication settings (`p0t0,p1t0,p2t0,p3t0,p4t0,p0t1`);
- each group contains 4 eligible real-surrogate candidates.

The picker must remain **target blind**: no true unknown target data may enter the picker score.

Frozen rules:
- **Rule A** — surrogate calibration-open recall at the known-only threshold; higher is better.
- **Rule B** — `confidence_geometry_score` from known-validation + surrogate-open validation only: standardized P1 drop + standardized top-two-gap drop + standardized entropy rise; historical direction is higher = better.
- **Rule C** — `sur_centroid_margin_median`; historical direction is higher = better. Canonical implementation is PADataset PR #55 exact head `59afa36826709531e64211af3c175e0378048f19`.

Rule C needs a small preparation pass:
- current final robustness calibration caches retain logits/probs/closed predictions but not backbone features;
- run a lightweight **frozen-backbone feature extraction** on known validation and surrogate-open validation only;
- no retraining;
- no target-open/test materialization;
- no target labels;
- preserve exact cell/checkpoint provenance.

The target-aware confusion-exclusion diagnostic may be recomputed only as an oracle/mechanism reference. It is **not deployable** and must not choose the production surrogate.

For every rule and every one of the 30 decision groups report:
- chosen surrogate;
- actual U-F1 rank among four candidates;
- top-1/top-2 rate;
- mean/median chosen rank;
- U-F1 regret = oracle-best U-F1 minus chosen U-F1;
- KR rank (lower is better);
- KR regret = chosen KR minus minimum candidate KR;
- OSR-macro rank/regret;
- selected-surrogate frequency/entropy;
- per-target/per-replication regret and worst-case regret.

### Seed responsiveness / adaptivity

The point is **not** merely whether a rule picks the same historically good surrogate.

Analyze whether each rule tracks seed-induced changes in backbone/surrogate quality:
- list each rule's surrogate choice for every target at all six replication settings;
- measure switching frequency and choice entropy;
- correlate within-target/within-candidate score/rank changes with U-F1, KR, and OSR-macro changes;
- perform a bad-seed demotion analysis: when a surrogate becomes materially worse relative to its own cross-seed behavior/rank, does the rule also demote it or stop selecting it?;
- distinguish desirable responsiveness from noisy instability.

A rule that stops choosing a surrogate precisely when that surrogate becomes poor on a replication is positive evidence that it senses useful allowed-data geometry.

Historical seed-0 context:
- Rule A: target-centered rho +0.600, top1 0/5, top2 4/5, mean U-F1 regret 0.06420.
- Rule B: raw rho +0.263, target-centered +0.335, top1 1/5, top2 3/5, mean regret 0.04876; strongly redundant with Rule A.
- Rule C: raw rho +0.150, target-centered -0.119, top1 2/5, top2 2/5, mean regret 0.01664; higher centroid margin won 9/10 same-backbone directional comparisons.
- Target-aware confusion-exclusion oracle: exact winner 4/5, mean U-F1 regret ~0.000748; diagnostic only.

### Phase 3 — freeze a deployable picker and compute final DQNGuard

Report all three frozen rules first.

Do not choose a rule using the same target outcomes that will then be presented as its unbiased final test. If one rule family is selected from the robustness results, use leakage-resistant cross-fitting such as leave-one-target-out (and replication blocking where practical). Clearly label any globally best observed rule as exploratory.

For each of the 30 target×replication groups:
1. compute the frozen target-blind rule score for the four surrogates;
2. choose one surrogate;
3. take DQNGuard U-F1/KR/OSR-macro from that selected cell.

Report picker-selected DQNGuard against:
- the unselected all-surrogate DQNGuard average;
- uniform-random surrogate expectation within each group;
- DQN-IDS-style and VarMax on a clearly defined matched comparison;
- oracle best-surrogate upper bound;
- worst-surrogate lower bound.

Final picker statistics:
- mean ± SD and 95% CI for U-F1, KR, OSR macro-F1;
- paired group-level improvement/CI/significance over unselected/random baseline;
- oracle-gap closure fraction;
- per-target gains/losses;
- worst-case regret.

The scientific expectation is that the picker should materially improve DQNGuard by avoiding bad surrogate choices, but improvement/significance must be measured, not assumed.

### Phase 4 — close the MTH602 final project

Prepare:
- clean final tables + machine-readable result files;
- method robustness figures;
- picker rank/regret figure;
- seed-responsiveness/surrogate-choice figure or table;
- final comparison: DQNGuard, DQN-IDS-style, VarMax, picker-selected DQNGuard, random-surrogate baseline, oracle upper bound;
- methods text covering target firewall, known-only threshold, seed semantics, early stopping, reuse policy, and selector formulas;
- results/discussion explaining backbone competence, surrogate dependence, picker quality, and failure cases;
- exact reproducibility/provenance bindings;
- a Future Work section that explicitly transitions to surrogate generation for the journal article.

Target narrative: competent backbones do not eliminate surrogate dependence, but allowed-data geometry can support a target-blind surrogate-selection rule that improves practical DQNGuard without consuming the true unknown target.

### Phase 5 — journal continuation

Do **not** execute this under the MTH602 final-project scope unless separately authorized. Record it as the next research program.

Primary question:
**Can a synthetic/learned pseudo-unknown surrogate generated from allowed known-side evidence replace a real external surrogate PA while preserving or improving DQNGuard OSR?**

Recommended experiment ladder:
1. S0 exact DQN-state replay parity.
2. S1 real-surrogate state density replay/compression (GMM/KDE/empirical jitter).
3. S2 target-aware oracle synthetic search as a mechanism-only ceiling.
4. S3 oracle synthetic vs best real surrogate.
5. S4 known-only synthetic generator in DQN state/logit space.
6. S5 pseudo-target meta-learning over training PAs.
7. S6 leave-one-PA-out held-out target-blind generator evaluation.
8. S7 robust surrogate-all / worst-case objective.
9. S8 move from leave-two-out 3-known backbones to leave-one-out 4-known backbones when an external real surrogate is no longer required.
10. S9 only then investigate physically realizable OTA IQ generation with an AE/VAE/cVAE or similar model.

DQNGuard softmax3 uses `[p1, top2_gap, entropy]`; with three known classes this lies on an effectively 2D probability-simplex manifold. Start by generating valid logits/states from known logits via interpolation/temperature/noise, with an anchor-tail + near-boundary mixture, and normalize generator parameters to known-backbone quantiles.

No true held-out unknown data may tune the generator. Use pseudo-target/leave-one-PA-out meta-training, known-reject constraints, and the final real-surrogate picker as the deterministic practical baseline.

### Completion definition

The scientific task is closed only when:
- final cell + OSR are terminal;
- clean 60-cell/120-direction final-science-only dataset is reconciled;
- final U-F1/KR/OSR-macro results are complete;
- Rules A/B/C are evaluated across all 30 picker groups;
- seed responsiveness / bad-seed demotion is analyzed;
- one deployable target-blind picker is frozen/evaluated with leakage-safe reporting;
- picker-selected DQNGuard final metrics are complete;
- MTH602 paper/figures/tables/provenance package is ready;
- journal surrogate-generation continuation is documented.


## Final-science clean reconciliation — 2026-11-29

Training is genuinely **50/50**. The recovered final cell `PA3-PA8 p2t0` completed SUCCESS in workflow `46286993873` / job `141421786249` with artifact `15324384386`.

The mandatory cleanliness pass proved that the dashboard's apparent OSR completion for `PA1-PA2 p1t0` and `PA1-PA2 p2t0` was not valid final-science evidence: those real 60-epoch-regimen backbones predate the post-train cache hook and contain no calibration cache/frozen OSR bundle. Smoke artifacts remain excluded.

Clean inventory currently contains **350 / 360** required method-direction rows:
- 276 rows reconstructed directly from 46 cached final backbones;
- 60 frozen p0t0 matched rows;
- 12 legitimate early p0t1 pilot rows;
- 2 newly completed real p1t0 DQNGuard rows.
There are zero duplicate science keys and no dashboard aggregate has been used as a final metric.

Replacement evaluation closure:
- p1t0: PADataset PR #59 exact head `7559dcccacb02870cab737199dacd19829093a71`. DQNGuard runs `46299062447` and `46299069514` are SUCCESS. Controls `46299065252` and `46299074717` remain queued.
- p2t0: PADataset draft PR #62 exact head `b39bd0e463b34806750a7c67c24eb2fe41403cba`; four evaluation-only runs `46301147228`, `46301150208`, `46301153023`, `46301155101` remain queued.

Target-blind Rule-B/Rule-C geometry preparation is fully admitted for all 50 non-p0t0 backbones through separate immutable draft heads:
- p1t0 PR #65 `e0d52e51d652ea8086326de978c2d62143f64be9`;
- p2t0 PR #66 `2cec3ffdc7537ee824fd05fc1883ccd293a85023`;
- p3t0 PR #63 `ac0e19277e9b43f82ac5f1d0421c44b7508896b5`;
- p4t0 PR #64 `51753889441188b23cb0bc86fd175cfd09699aa0`;
- p0t1 PR #67 `918039360f016c133683d24d83af5d24ba97eecf`.
Each pair request uses `selector_geometry_pair_v1` on known validation + surrogate-open validation only; no target-test materialization or retraining.

Seed-0 picker rank arithmetic was recomputed from raw durable rows. Correct top-2 counts are Rule A **2/5**, Rule B **2/5**, Rule C **5/5**; historical regret values reproduce exactly. The older capsule top-2 counts were internally inconsistent and must not be copied into the final paper.

### Current infrastructure gate

Existing scientific jobs and CPU geometry jobs are durably queued but are not acquiring runners. This is scheduling/controller state, not a scientific failure. The MTH602 task already records exact authorization for:
`sudo systemctl restart workspace-ci-v3-controller@padataset-scientific-single-gpu-v1.service`
and
`sudo systemctl restart workspace-ci-v3-controller@padataset-scientific-single-gpu-2-v1.service`
during a zero-active-science lifecycle stall. Connected Workspace Shell cannot execute these root operations because the required signed helper approval is external and cannot be minted by ChatGPT. Do not duplicate, cancel or re-admit the queued requests.

The CPU `padataset-cpu-public-v1` queue is a separate authority boundary; do not infer restart authority from the scientific-lane authorization.


## Surrogate-all B/C gate handoff — 2026-12-01

### Scientific state

Final robustness is complete: **60 backbone cells, 120 target←surrogate directions, 360 method-direction results**.

- DQNGuard: U-F1 **0.6975 ± 0.3056**, KR **0.0557 ± 0.0090**, OSR macro-F1 **0.8037 ± 0.1375**.
- DQN-IDS-style: U-F1 **0.3106 ± 0.3477**, KR **0.1782 ± 0.3042**, OSR macro-F1 **0.5579 ± 0.1449**.
- VarMax: U-F1 **0.7184 ± 0.2099**, KR **0.1459 ± 0.0289**, OSR macro-F1 **0.7599 ± 0.0867**.
- Full best-surrogate oracle: U-F1 **0.9418 ± 0.0905**, KR **0.0553 ± 0.0078**, OSR macro-F1 **0.9321 ± 0.0619**.

Frozen selector results across all **30 target×rep groups**:

| Selector | Selected U-F1 | KR | OSR macro-F1 | Mean regret | Median regret | Top-1 | Top-2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random/all-surrogate | 0.6975 | 0.0557 | 0.8037 | 0.2443 | — | — | — |
| Rule A | 0.8289 | 0.0580 | 0.8585 | 0.1129 | 0.0609 | 10/30 | 22/30 |
| Rule B — fresh 30/30 | **0.8534 ± 0.1510** | 0.0571 | **0.8707** | **0.0884** | 0.0529 | 10/30 | 22/30 |
| Rule C | 0.8285 ± 0.1789 | **0.0549** | 0.8532 | 0.1133 | **0.0134** | **12/30** | 19/30 |
| Oracle | 0.9418 ± 0.0905 | 0.0553 | 0.9321 | 0 | 0 | 30/30 | 30/30 |

Rule C is a high-upside/heavy-tail picker. It is oracle-optimal for PA1 in 6/6 reps and nearly so for much of the matrix, but fails systematically for PA2 and some PA8/PA4 cases. Rule B and Rule C are therefore complementary rather than redundant.

Retrospective B/C meta-oracle (diagnostic only): **0.9278 ± 0.0900 U-F1, 0.0562 ± 0.0072 KR, 0.9163 ± 0.0621 OSR macro-F1**. It is only **0.0140 U-F1** below the full four-surrogate oracle and closes **94.3%** of the available oracle gap, choosing B in 15/30 decisions and C in 15/30.

### Immediate experiment: surrogate-all B/C gate

Build a target-blind gate using the **entire four-surrogate candidate set** as evidence. Its output is only: **trust Rule B's surrogate** or **trust Rule C's surrogate**.

Allowed inference features include all four A/B/C scores/ranks; B and C top1-top2 margins; score spread/variance/normalized range; B/C agreement; mutual rank of the other rule's pick; normalized B/C strengths; overconfidence flags; P1/gap/entropy components; feature-distance/boundary/centroid quantities; and other known-validation/surrogate-open-validation geometry. The gate must never consume held-out target samples, target labels, target U-F1/KR/OSR-F1, or any target-derived test diagnostic.

Primary evaluation is **leave-one-target-out** across PA1, PA2, PA3, PA4, PA8. Each outer fold trains/tunes on 24 groups (4 targets × 6 reps), freezes the gate, and scores the held-out target's 6 reps. Concatenate exactly 30 held-out predictions. Threshold/model choices must be derived from training targets only; use inner target blocking when practical.

Test in this order:
1. deterministic one/two-threshold rule or tiny rule list;
2. shallow depth-constrained decision tree;
3. strongly regularized logistic gate only if simpler rules materially underperform.

Report B-vs-C expert-choice accuracy; selected U-F1/KR/OSR mean±SD/95% CI; paired gain vs Rule B, Rule C, and random/all-surrogate; full-oracle and B/C-meta-oracle gap closure; top1/top2/rank/regret; KR regret/tax; per-target/per-rep behavior; switching and bad-seed demotion; and catastrophic-tail suppression.

**MTH602 stop rule:** if a leakage-safe simple gate reaches about **≥0.90 U-F1 at ≤0.06 KR** and materially suppresses Rule-C tail failures, freeze it and stop selector invention for the final project. A direct four-way surrogate-all classifier/ranker is secondary exploration only and should not displace the simpler B/C gate without leakage-safe improvement.

After freezing the picker, finish the final-project tables/figures/methods/results/discussion/provenance and Future Work. Synthetic/generated surrogate experiments remain journal continuation, not MTH602 execution.


## Workspace Shell execution snapshot binding — 2026-12-01

The repaired scientific handoff is unchanged. Its Workspace Shell infrastructure binding is refreshed so this active task now points to the current reviewed workspace-control execution snapshot:

- workspace-control execution SHA: `70bb62215d698044d0304b13dec27f3835e2a963`
- task status: `IN_PROGRESS`
- snapshot-refresh contract: the unique `workspace-control` remote checkpoint equals the requested execution SHA

This is an infrastructure/provenance binding only. It does not change PADataset scientific authority, selector metrics, the target firewall, or the surrogate-all B/C gate protocol.
