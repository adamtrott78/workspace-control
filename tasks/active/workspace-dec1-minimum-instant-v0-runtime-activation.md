<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-dec1-minimum-instant-v0-runtime-activation.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-dec1-minimum-instant-v0-runtime-activation
- Title: Dec-1 Minimum Instant v0 Runtime Activation
- Status: IN_PROGRESS
- Capsule schema: v2
- Current stage: persistent_backend_activation

## Goal

Create and consume a separate exact activation authority for the merged Dec-1 minimum Instant v0, then activate the persistent private semantic backend, bind the accepted Windows Operator Bridge through the reviewed wop-live exact-SHA path, and prove one real ordinary-ChatGPT-Instant end-to-end durable work cycle without widening authority or relying on paid API fallback.

## Exact accepted activation source

- Source: `workspace-control@4ff562913b5fbfccf6a2c61db43a94440ce70367`
- Tree: `233530446761a81dfb072c541ae9d0607c3a9a86`
- Accepted successor harness: `ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a`
- Historical A7 is provenance only and MUST NOT become an operational dependency again.

## Current failure / evidence

The Dec-3 bounded attempt used corrected artifact SHA-256 `9f149840ec4d404a6b45bc092419751ce1d824769e6456972533f1499359d229`.

It passed exact source/tree/frontend/candidate/Tailscale/Psycopg checks and `DEC2_POSTGRES_INITDB_PREFLIGHT=PASS`, then printed `DEC2_ONE_BOUNDED_ATTEMPT_STARTED=2026-12-04T00:15:20Z`.

Pinned PostgreSQL startup then failed:

`pg_ctl: could not start server; Examine the log output.`

Rollback completed:

`DEC2_ACCEPTED_SUCCESSOR_ROLLBACK=PASS`

Preserved evidence root:

`/home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-4ff562913b5f`

Immediate diagnostic target:

`/home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-4ff562913b5f/evidence/postgres.log`

The Dec-3 authorization is consumed and MUST NOT be reused.

## Workspace Shell authority state

Current-main authority/source autosync is LIVE and independently proven.

- Reviewed runtime source: `workspace-control@12bcaab17d0a87f0c5832d1e56da5b5a04aaae8a`
- Static authority snapshot remains: `5a877b06db034fae6263fe88f5552e03b8a77850`
- Proof receipt: `job-673d3255-5eaa-4b26-bf68-ca8f421baa61`
- No helper/trusted-issuer authority was widened.
- Do **not** reintroduce manual `/etc/workspace-shell/authority` refresh as a normal admission requirement.
- This does not itself create privileged activation authority; HUMAN_TERMINAL remains the activation boundary unless separately reviewed authority exists.

## Repository binding

### workspace-control

- Intent: mutate
- Activation source checkpoint: `4ff562913b5fbfccf6a2c61db43a94440ce70367`
- Remote branch containing checkpoint: `main`
- Remote verified: true

## Next safe action

Inspect /home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-4ff562913b5f/evidence/postgres.log from the Dec-3 rolled-back attempt and diagnose the exact pg_ctl startup failure. Do NOT request or consume another activation authorization until a corrected artifact has passed a disposable exact PostgreSQL init/start/readiness/stop preflight before ATTEMPT_STARTED.

## Required correction before another authorization

1. Inspect `/home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-4ff562913b5f/evidence/postgres.log`.
2. Identify the exact PostgreSQL startup cause; do not infer it from the generic `pg_ctl` message.
3. Correct the activation artifact based on that evidence.
4. Add a disposable exact-binary PostgreSQL preflight before `ATTEMPT_STARTED` proving `initdb -> pg_ctl start -> pg_isready -> pg_ctl stop` with the exact production option/port/socket semantics.
5. Publish the corrected artifact separately and compute/verify its new SHA-256.
6. Only then obtain a fresh exact-source `ONE_BOUNDED_ATTEMPT` authorization.

## Remaining work

- Inspect /home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-4ff562913b5f/evidence/postgres.log and preserved evidence from the Dec-3 consumed attempt; identify the exact pg_ctl startup failure before editing the activation artifact.
- Correct the activation artifact based on the observed PostgreSQL log. Add a disposable exact-binary initdb + pg_ctl start + pg_isready + pg_ctl stop preflight before ATTEMPT_STARTED so deterministic server-start failures cannot consume another authorization.
- Keep activation source frozen at workspace-control@4ff562913b5fbfccf6a2c61db43a94440ce70367, tree 233530446761a81dfb072c541ae9d0607c3a9a86, and accepted successor harness ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a; do not reopen frontend design/review unless implementation bytes actually change.
- Publish the corrected artifact on the separate activation-artifact branch, compute/verify its exact SHA-256, and durably record the correction/evidence.
- Obtain a fresh explicit ONE_BOUNDED_ATTEMPT authorization bound to the unchanged source/tree/harness and the new artifact SHA-256.
- Run the HUMAN_TERMINAL activation. Require exact preflights, then DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS before starting Windows wop-live.
- Run wop-live 4ff562913b5fbfccf6a2c61db43a94440ce70367; perform Ctrl+Space -> Ctrl+V -> human Enter exactly once. Firefox must minimize immediately after Enter and pending durable ACK must not refocus it.
- Require independently validated immutable worker result, durable terminal state, process restart recovery, systemd transfer/restart recovery, preserved Jupyter route, Funnel disabled, and final DEC2_ACCEPTED_SUCCESSOR_ACTIVATION=PASS.
- Only after Instant-first acceptance, optionally bind the queued job-scoped subscription-Codex fallback.

## Blockers / gates

- POSTGRES_STARTUP_DIAGNOSIS_REQUIRED: the Dec-3 bounded attempt crossed ATTEMPT_STARTED and then failed because pg_ctl could not start the pinned PostgreSQL 14 server. Rollback passed. Inspect /home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-4ff562913b5f/evidence/postgres.log and the preserved evidence root before changing the artifact or requesting another authorization.
- DETERMINISTIC_SERVER_START_PREFLIGHT_REQUIRED: before any next bounded attempt, prove a disposable pinned PostgreSQL cluster can initdb, pg_ctl start, pg_isready, and pg_ctl stop with the exact production option set/port/socket semantics, all before ATTEMPT_STARTED.
- FRESH_EXACT_SOURCE_REAUTHORIZATION_REQUIRED: the Dec-3 authorization bound to 4ff562913b5fbfccf6a2c61db43a94440ce70367/233530446761a81dfb072c541ae9d0607c3a9a86/ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a/9f149840ec4d404a6b45bc092419751ce1d824769e6456972533f1499359d229 was consumed when ATTEMPT_STARTED=1 printed. It MUST NOT be reused. After diagnosis/correction, bind a new one-bounded authorization to the unchanged activation source/tree/harness plus the NEW artifact SHA-256.
- HUMAN_TERMINAL_BOUNDARY_REMAINS: Workspace Shell current-main authority autosync is now live and manual /etc/workspace-shell/authority refresh is no longer a normal admission requirement, but no reviewed privileged helper/trusted-issuer authority was widened for this activation. Continue through the exact HUMAN_TERMINAL path unless a separately reviewed helper is explicitly authorized.

## Finish line

After a fresh authorized attempt reaches `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`:

- run `wop-live 4ff562913b5fbfccf6a2c61db43a94440ce70367`;
- human `Ctrl+Space -> Ctrl+V -> Enter` exactly once;
- require immediate Firefox minimize and pending-ACK no-refocus;
- require independently validated immutable worker result;
- require durable terminal state;
- require process restart recovery;
- require systemd PostgreSQL/backend restart recovery;
- preserve Jupyter Tailscale root route and Funnel-disabled state;
- final required marker: `DEC2_ACCEPTED_SUCCESSOR_ACTIVATION=PASS`.

## Fresh-chat initialization

@GitHub @Workspace-Shell

https://github.com/adamtrott78/workspace-control

Continue the durable Workspace Control task:

`workspace-dec1-minimum-instant-v0-runtime-activation`

Authoritative capsule:
`tasks/active/workspace-dec1-minimum-instant-v0-runtime-activation.json`

Derived handoff:
`tasks/active/workspace-dec1-minimum-instant-v0-runtime-activation.md`

Start by reading the current capsule from `workspace-control/main` through the current-main authority path. Do not rely on prior chat summaries or stale front-door projections.

First action: inspect the preserved PostgreSQL log at:

`/home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-4ff562913b5f/evidence/postgres.log`

from the rolled-back Dec-3 attempt. Diagnose the exact `pg_ctl` startup failure before modifying the activation artifact or requesting any fresh authorization.

Do not reuse the consumed Dec-3 authorization. Do not reintroduce manual `/etc/workspace-shell/authority` refresh. Do not reopen the accepted Operator frontend unless its implementation bytes actually change.
