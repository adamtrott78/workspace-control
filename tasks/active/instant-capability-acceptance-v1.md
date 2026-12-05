<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/instant-capability-acceptance-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: instant-capability-acceptance-v1
- Title: Instant capability, reliability, and receiver-contract acceptance v1
- Status: IN_PROGRESS
- Capsule schema: v2

## Goal

Prove, with one bounded real-workload pilot, that ordinary ChatGPT Instant workers can collaborate through the existing durable semantic-execution system and important existing tool surfaces without transcript reconstruction or premature completion; preserve exact authority/provenance and stop after the pilot unless evidence justifies a separate expansion.

## Repositories

### workspace-control

- Intent: mutate
- Remote branch: main
- Remote checkpoint: 29064e6c475564b9f673fb00d880d6a2adaaffc5
- Remote verified: true

### PADataset

- Intent: read
- Remote branch: mth602-final-multisurrogate-dqnguard-v1
- Remote checkpoint: e19d7c535fd825d268f3a43c24ad4ca0d526689e
- Remote verified: true

## Next safe action

Validate the isolated pilot-origin correction on branch instant-capability-pilot-origin-fix-v1. The correction must change only the pilot transport from path-prefixed HTTPS 443 to a dedicated root HTTPS origin on port 8443 plus its regression/task bookkeeping. Do not modify accepted frontend semantics, persistent production backend, Workspace Shell authority, or web-ext provenance behavior in this repair. Merge only after exact-head validation passes.

## Remaining work

- Validate and merge the bounded pilot-origin/recovery correction: serve the isolated pilot backend at HTTPS port 8443 root origin while preserving all existing port-443 Jupyter and /operator-bridge/v1 mappings, and resume only the exact safe pre-worker durable state from the failed attempt.
- After the correction is merged, stop/clean the failed foreground pilot if it is still running, then launch exactly one corrected bounded pilot from the new exact merged source.
- Run the live pilot: AR-06 leaf, AR-07 generation-0 leaf with automatic forced replacement, AR-07 generation-1 replacement, then synthesis.
- Verify actual Workspace Shell receipt IDs emitted by the two leaf workers and immutable candidate/source bindings.
- Verify the accepted persistent backend and Jupyter route remain intact after pilot cleanup.
- Apply Scope Closure Gate and stop.
- DEFERRED_FOLLOWUP: normal wop-live startup currently clears the pinned web-ext 10.8.0 cache, causing an npm reinstall on each live launch. Optimize only after the pilot, preserving the provenance/integrity invariant.

## Blockers / gates

- PILOT_ORIGIN_TRANSPORT_CORRECTION_REVIEW_REQUIRED: the first live pilot reached the temporary backend but exposed a deterministic Windows transport-contract mismatch. The accepted frontend requires an HTTPS origin with no path. Validate and merge the bounded correction that serves the pilot at a dedicated HTTPS port/root origin before any second live attempt.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/instant-capability-acceptance-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
