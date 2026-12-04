# Instant capability, reliability, and receiver-contract acceptance v1

**Status:** IN_PROGRESS

## Goal

Prove that ordinary ChatGPT Instant workers can repeatedly accomplish realistic multi-step Workspace work through durable semantic execution and the important tool surfaces before any Codex production integration.

This campaign is intentionally about **reliability under composition**, not another one-off smoke.

## First-class failure modes

### Premature worker return

A worker response is not completion.

The only durable worker-result kinds are `RESULT`, `TOO_LARGE`, `INTRINSICALLY_DIFFICULT`, and `WAIT_EXTERNAL`.

`INCOMPLETE` is not terminal. If a worker cannot finish in the current reasoning quantum, it must either continue or publish one of the typed non-result dispositions. A plain Chat response without an immutable candidate must not advance durable process state. A `RESULT` reaches `COMPLETED` only after its declared independent validator passes.

### Persistent-chat aging

Conversation history is cache, never correctness state.

The system already supports durable packets, session generations, fencing, and replacement. The campaign measures fresh sessions against aged sessions at increasing acknowledged-packet counts and forced replacements. If quality, latency, or premature-return rate degrades, an explicit rotation threshold becomes production policy.

## Acceptance ladder

1. Receiver-contract hardening.
2. Front-door persistence vs task-status projection freshness.
3. Real multi-worker Instant DAG with fan-in.
4. Worker/session replacement and stale-result fencing.
5. Workspace Shell capability on currently authorized targets only: `workspace-control` and `PADataset`.
6. Trusted Git/Lambda runner canaries with cleanup receipts.
7. Fault-injection matrix.
8. Session-aging experiment.
9. Soak: 20 consecutive cheap canaries and 5/5 realistic DAG runs with zero unexplained manual-diagnosis failures.
10. Research-engine realistic production-cycle stress test after its separate WS/WC compatibility work is accepted.

## Current known defect

Front-door intake persistence works, but the status projection is stale.

Event:

`92e1d514-2d66-44c4-a698-5e4d9cedf49f`

persisted as `UNDECIDED`, while status reads still report an old task snapshot and stale PR #749 work although PR #749 is merged. Persistence and projection freshness are separate acceptance gates.

## Current first-wave hardening

The review branch now makes two changes:

- unknown worker result kinds produce a stable `worker_result_kind_unknown:<kind>` diagnostic rather than a generic parse failure;
- compiled Instant packets explicitly state that `INCOMPLETE` is not terminal and enumerate the only durable outcomes.

## Codex gate

Do not begin Codex production integration until this campaign passes its reliability thresholds.

## Research-engine gate

Research-engine is the preferred realistic stress target because it is large, incomplete, and requires substantial reasoning/research. It enters this campaign only after the separate Workspace Shell repository-compatibility work accepts it.
