# Instant Capability Acceptance v1

## Intent

Prove one thing first: ordinary ChatGPT Instant workers can collaborate on a bounded real workload through the existing durable Workspace system without relying on one long conversation, silently abandoning work, or widening authority.

The Engineering heuristics — agent chalkboard in `README.md` applies. In particular:

- **H01/H02/H06:** reuse existing machinery before adding new test infrastructure or abstractions;
- **H03/H08:** protect the pilot as the primary objective and stop when it is durably satisfied;
- **H04:** repeated failure triggers reassessment and a smaller discriminating test, not wider authority;
- **H05:** human intervention, context growth, recovery effort, and maintenance are design costs;
- **H07:** demonstrate value on a real workload before committing to a large acceptance platform.

This document is an advisory acceptance contract, not a new authority or enforcement subsystem.

## Completion semantics

Worker chat text is not authoritative completion.

A worker quantum has four durable publication outcomes:

1. `RESULT`: the assigned objective and next safe boundary are satisfied; independent validation is still mandatory.
2. `TOO_LARGE`: the task should be decomposed while inherited constraints, provenance, authority, validators, and output obligations remain intact.
3. `INTRINSICALLY_DIFFICULT`: stronger reasoning may be required under existing authority.
4. `WAIT_EXTERNAL`: progress depends on a named external wait key.

There is deliberately no `INCOMPLETE` terminal outcome.

A worker that stops or returns prose without the required immutable candidate has not completed anything. `RESULT` is not durable success until the declared validator accepts it.

## Current bounded pilot

Use the existing production system. Do not build a separate harness unless the current system cannot support the pilot.

The pilot should require enough real work to demonstrate collaboration rather than another packet echo:

- multiple reasoning leaves with at least one dependency/fan-in boundary;
- one final synthesis/result boundary with independently checkable completion;
- GitHub usage;
- at least one currently authorized Workspace Shell operation;
- one existing trusted Git/Lambda runner action only if the workload naturally requires it or a harmless bounded canary can exercise it without creating new infrastructure;
- exactly one intentionally forced worker/session replacement;
- durable recovery from packet state, not transcript reconstruction.

Initial targets are `workspace-control` or `PADataset`. `research-engine` is a later preferred stress target after its separate Workspace Shell compatibility work is accepted.

## Success metric

The pilot succeeds when:

- the work graph reaches independently validated durable completion;
- the forced replacement resumes from durable state;
- stale process/session generations fail closed;
- tool actions produce exact receipts/evidence rather than being assumed successful;
- no worker is credited with completion merely for returning a chat response;
- authority and exact provenance remain intact;
- no transcript reconstruction is required.

## Budget and abandonment rule

This is a bounded pilot, not an open-ended hardening program.

If a second attempt reproduces the same failure class, apply H04: inspect actual state, revise the causal model, and run the smallest discriminating test.

If completing the pilot would require a new generalized framework, service, protocol, or compatibility layer, apply H01/H02/H06 before implementing it. Prefer a narrow enabling correction or stop and record the larger design as follow-up.

## Conversation/session aging

Long-conversation degradation is a valid concern, but H07 applies.

For this pilot:

- record the session generation and whether a worker is fresh or reused;
- force one replacement and verify recovery;
- record any premature-return or obvious quality degradation;
- do not build a packet-5/10/20 aging laboratory yet.

A systematic aging experiment or deterministic rotation ceiling becomes a separate follow-up only if real-work evidence warrants it.

## Known deferred findings

### Front-door status projection freshness

Front-door intake persistence has worked, but `workspace_control_query_status` has served an older root-owned task-state snapshot.

This is currently **DEFERRED_FOLLOWUP** under scope closure because it does not block task intake or the planned pilot. If the selected pilot requires fresh status projection and this defect blocks it, reclassify it as a `BOUNDED_ENABLING_CHANGE` and fix only the failing refresh lifecycle.

### Broad acceptance platform

The following were in the original plan and are intentionally deferred until the pilot earns them:

- twenty-run soak campaign;
- exhaustive fault-injection framework;
- generic machine-readable capability matrix;
- full persistent-session aging experiment;
- research-engine stress cycle;
- broader front-door freshness hardening.

Do not implement these merely because they are useful.

## Scope Closure Gate

After the pilot reaches durable validated completion, or reaches a bounded evidence-backed stop condition:

1. checkpoint exact evidence;
2. classify new findings under `procedures/scope_closure.md`;
3. record non-blocking follow-ups;
4. stop.

A later task can promote a follow-up if evidence justifies the lifecycle cost.

## Codex boundary

Codex production integration remains separate. The point of this pilot is to establish whether the Instant-first substrate delivers real value before layering another executor onto it.
