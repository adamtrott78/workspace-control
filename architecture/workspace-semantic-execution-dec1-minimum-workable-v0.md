# Workspace Semantic Execution — Dec-1 Minimum Workable v0

## Purpose

This is the emergency operational profile for keeping Workspace Control usable through ordinary ChatGPT Instant if the Chat/Work product split changes before the full semantic-execution migration is formally closed.

It is **not** a declaration that every historical November production-readiness criterion is complete. It freezes the smallest already-proven architecture that avoids dependence on Work mode for normal reasoning.

## Already proven and reusable now

- Ordinary Chat compatibility: `workspace-chat-executor-compatibility-v1` is COMPLETE with `PROMOTE_V0`; frozen GPT-5.6 baseline and GPT-6 ordinary-Chat candidate both scored 20/20 with zero critical failures.
- Instant front door: production Workspace Control MCP read/write path is live. Task submissions and control decisions persist as `UNDECIDED` candidates and never manufacture execution authority.
- Durable semantic kernel/scheduler: recursive decomposition, fan-in, waits, generation fencing, deterministic packet compilation, mixed deterministic + persistent-Instant routing, PostgreSQL recovery, immutable candidate intake and independent validation are repository-validated.
- Human Instant transport: the authoritative accepted Operator successor is commit `33ef885354ada6522e7f2e482dd164c78e01c2ff` from merged PR #679. Its physically accepted UX is `Ctrl+Space -> Ctrl+V -> human Enter -> immediate Firefox minimize`; READY is notification-only/no focus steal, and Ctrl+Space while awaiting durable ACK must not refocus Firefox. It does not scrape ChatGPT DOM/content or synthesize typing/submission.
- Live mixed workflow: E3-A10 proved Instant + deterministic execution, persistent-session replacement, stale-result fencing and final validated completion.
- Subscription Codex: final calibration run `46736470361` passed with exactly one read-only low-reasoning model action, strict trace PASS, job-scoped ChatGPT Plus auth, no API key, redacted receipt and credential cleanup.

## Minimum workable v0 topology

1. **Supervisor / front door — ordinary ChatGPT Instant**
   - User stays in normal Chat mode.
   - Workspace Control private MCP resolves status from durable state.
   - New task/decision/cancel requests are non-authoritative candidates until existing policy/operator authority accepts an exact effect.

2. **Durable control plane — Workspace Control + PostgreSQL**
   - Task/process state, generations, waits, dependencies, executor requirements and validator contracts live outside chat history.
   - Git remains source/provenance/checkpoint authority; hot leases/waits/session state remain in runtime storage.

3. **Scheduler — semantic execution production scheduler**
   - Deterministic tools are preferred when they satisfy the requirement.
   - Human-assisted Instant is the primary reasoning executor.
   - Programmatic subscription Codex is a bounded fallback for typed programmatic requirements.
   - Intrinsically difficult work may require an explicitly stronger executor; importance alone is not escalation authority.

4. **Instant worker pool — Workspace Operator Bridge**
   - Persistent or disposable regular Instant chats act as workers.
   - Packet text is deterministically compiled from durable typed state.
   - Operator action is only `Ctrl+Space -> Ctrl+V -> Enter`.
   - Worker output returns through immutable candidate/result transport and independent validation.
   - Lost/overlong workers are replaced from durable state; transcript reconstruction is unnecessary.

5. **Codex fallback — queued job-scoped executor**
   - Do **not** keep persistent Codex credentials in the semantic service.
   - Scheduler submits one bounded external Codex job request to the existing trusted control-small workflow.
   - Job performs fresh/job-scoped ChatGPT auth as required, strips ambient API credentials, runs read-only/ephemeral Codex, writes a redacted result/receipt, destroys auth material, and emits a durable completion event.
   - Scheduler resumes the waiting process only from the validated durable result.
   - Official allowance percentage telemetry may be below resolution; unknown remains unknown.

## Last-mile implementation required

### A. Persistent general semantic backend

Current live proofs boot the production scheduler/operator server through benchmark-specific E3/D4 harnesses. Promote the same validated production composition into a persistent private-tailnet service. No kernel redesign is required.

Required service responsibilities:
- PostgreSQL-backed runtime/state adapters;
- production scheduler cycles/event wake;
- Operator Bridge `/operator-bridge/v1/status`, claim and local-prepared routes;
- immutable GitHub worker-result candidate ingestion with independent validator binding;
- exact reviewed Tailscale/private identity binding;
- content-free logs;
- clean restart from durable state.

The persistent minimum-v0 process is implemented by
`workspace_semantic_execution.persistent_service`. It composes the already
validated `ProductionSchedulerService`, PostgreSQL runtime, localhost-only
Operator Bridge HTTP server, and a fail-closed immutable Git candidate poller.
The initial production registry remains Instant-first: deterministic execution
has no ambient authority and programmatic execution remains unavailable unless
separately provisioned. The acceptance bootstrap uses the dedicated PostgreSQL
state key `dec1-instant-v0` and an exact candidate-only packet-echo validator;
it does not touch benchmark/control state.

### B. General Windows launcher

Use `wop-live <accepted-sha>` so the accepted PR #679 Operator successor can connect directly to the persistent production Operator Bridge URL. The exact reviewed SHA is mandatory; bare `wop-live` fails closed and must never resolve a moving branch head. The launcher must materialize the exact reviewed SHA into a unique standalone Git repository under the controlled LiveExecutions root and execute only there. The mutable DevCheckout may supply only the origin URL; its working tree, Git config, hooks, ignored files, and build outputs are never reused. The isolated repository must bind the expected SHA, disable repository hooks/autocrlf, reject tracked/untracked/ignored pre-existing inputs, preserve the reviewed successor frontend binding, reject pre-existing helper output, and clear mutable live tool cache state before the successor rebuilds/starts.

It must **not** launch D4/E1/E2/E3 benchmark orchestrators.

Expected operator lifecycle:
- `wop-self-test <accepted-sha>`
- `wop-live <accepted-sha>`
- `wop-status`
- normal work: `Ctrl+Space -> Ctrl+V -> Enter`; after the human Enter reaches ChatGPT, Firefox minimizes automatically. A later Ctrl+Space checks for new work; pending durable ACK must not refocus Firefox.
- `wop-down`

### C. Scheduler-facing Codex job adapter

The generic programmatic dispatch contract already exists, and the subscription executor is calibrated. The production binding should be asynchronous/job-scoped rather than a long-lived credential-bearing process.

State machine:
`READY -> CODEX_JOB_SUBMITTED -> WAITING_EXTERNAL -> CODEX_RESULT_VALIDATED -> READY_TO_RESUME/COMPLETED`

Failure is terminal evidence for that quantum; never silently retry a model action.

## What does NOT block minimum workable v0

- The old multi-hour UX-09 target benchmark was explicitly declared non-gating for the Dec-1 compatibility decision.
- Additional frontier-equivalence claims are not required to operate Instant-first; routing must remain conservative and validator-backed.
- Exact subscription allowance cost is not required when official meter movement is below resolution; the system must preserve UNKNOWN rather than invent cost.
- Remaining broad REL/PROD evidence still matters for formal full production-readiness, but it is not a reason to leave the already-accepted Instant path unusable.

## Emergency acceptance smoke

Minimum workable v0 is operational when one ordinary Instant supervisor interaction can drive a durable task that:
1. resolves/creates the authorized durable work item;
2. schedules at least one Instant worker packet through the general Operator Bridge service;
3. executes at least one deterministic effect/read where applicable;
4. survives worker replacement from durable state;
5. independently validates the result;
6. optionally routes one bounded programmatic leaf through the queued subscription-Codex adapter;
7. reaches durable terminal state with no paid API fallback and no authority widening.


## Dec-2 frontend lineage correction

The Dec-1 promotion incorrectly froze historical A7 even though merged PR #679 had already accepted successor `33ef885354ada6522e7f2e482dd164c78e01c2ff` after physical Windows acceptance. The corrective production lineage restores that successor's source/test semantics while retaining the newer persistent semantic backend and exact-SHA `wop-live` isolation. The only intentional launcher adaptation is replacing the nested generated `run-web-ext.cmd` boundary with direct pinned Node 24 -> pinned `web-ext` 10.8.0 JavaScript execution; the accepted human-input and browser-safety semantics remain unchanged.
