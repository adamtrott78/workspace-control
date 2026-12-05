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
- Remote checkpoint: a1b88cde6b0962daba50d37f9a445724cd6147b7
- Remote verified: true

### PADataset

- Intent: read

## Next safe action

Create a narrow pilot-enabling branch from main. Add only (1) backward-compatible inline result_payload bytes bound by result_payload_sha256 and immutable candidate source, and (2) an isolated pilot-only service/initializer reusing existing semantic components. Validate deterministically before any live route or root mutation.

## Remaining work

- Implement and validate the smallest backward-compatible inline immutable worker-result payload needed for leaf-to-synthesis handoff.
- Implement a bounded isolated pilot service/initializer that reuses existing scheduler, Operator Bridge, PostgreSQL, Git candidate intake, and session-generation machinery without altering the accepted dec1-instant-v0 state.
- Run one real PADataset read-only multi-worker audit with one forced worker/session replacement and exact evidence/provenance.
- Apply Scope Closure Gate and stop.

## Blockers / gates

- BOUNDED_ENABLING_CHANGE: accepted persistent service is intentionally pinned to state key dec1-instant-v0 and the completed activation graph cannot be recovered into new work; the pilot needs an isolated state/service instance rather than mutating accepted state.
- BOUNDED_ENABLING_CHANGE: WORKER_RESULT_V1 candidate bytes currently carry completion metadata but no substantive immutable result payload that a synthesis worker can consume; add the smallest backward-compatible inline payload transport for the pilot.
- DO_NOT_GENERALIZE: do not redesign the persistent service, create a generic orchestration platform, or add production-scale session-aging/soak infrastructure before the pilot.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/instant-capability-acceptance-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
