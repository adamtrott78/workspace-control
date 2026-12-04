# Instant Capability Acceptance v1

## Intent

Turn the accepted Instant-first runtime from a demonstrated end-to-end path into a repeatable, diagnosable daily-work substrate.

The campaign prefers deterministic detection over model diagnosis. A model should not be asked to rediscover a receiver-contract failure that a schema, state-machine guard, exact-SHA check, or bounded canary can identify cheaply.

## Completion semantics

Worker chat text is not authoritative completion.

A worker quantum has four durable publication outcomes:

1. `RESULT`: the assigned objective and next safe boundary are satisfied; independent validation is still mandatory.
2. `TOO_LARGE`: the task should be decomposed; child contracts must preserve inherited constraints, provenance, authority, validators, and output obligations.
3. `INTRINSICALLY_DIFFICULT`: stronger reasoning may be required under existing authority; importance alone is not escalation.
4. `WAIT_EXTERNAL`: progress depends on a named external wait key.

There is deliberately no `INCOMPLETE` terminal outcome.

A worker that merely stops or returns prose without publishing the required immutable candidate has not completed anything. The scheduler must retain/recover durable work and may replace the session under existing generation-fencing semantics.

A `RESULT` is not durable success until the declared validator accepts it.

## Session-aging hypothesis

Persistent Chat sessions may become lower quality as conversational state grows. Workspace Semantic Execution should not depend on whether this does or does not happen.

Measure:

- fresh generation: first acknowledged packet;
- warm: packet 5;
- aged: packet 10;
- extended: packet 20 when practical;
- forced-replacement controls at the same durable checkpoints.

Track:

- validator PASS/FAIL;
- premature-return or no-candidate incidence;
- typed `TOO_LARGE` / `INTRINSICALLY_DIFFICULT` / `WAIT_EXTERNAL` rate;
- latency to immutable publication;
- retries and replacements;
- tool-call success rate;
- evidence completeness;
- manual-diagnosis requirement.

If aged sessions materially underperform fresh/replaced controls, introduce a deterministic session-rotation ceiling. Do not choose the ceiling before data exists.

## Live canary tiers

### L0 — deterministic receiver contracts

No model required. Schema, state, provenance, lifecycle, and stable error-code tests.

### L1 — cheap single-worker production canary

Front door -> durable graph -> Instant packet -> immutable candidate -> independent validator -> terminal state.

### L2 — multi-worker DAG

At least four leaves with real dependency/fan-in structure and one synthesis step. Include tool use and independently checkable outputs.

### L3 — recovery and fault injection

Exercise:

- worker/session replacement;
- stale process generation;
- stale session generation;
- duplicate/replay/conflicting result;
- validator rejection;
- wrong exact SHA;
- stale front-door task snapshot;
- unavailable executor/tool;
- timeout;
- unexpected-but-well-formed receiver input.

### L4 — realistic repository work

Use a bounded engineering task in `workspace-control` or `PADataset` first. After separate Workspace Shell compatibility acceptance, use `research-engine` as the preferred stress target because it has genuine incomplete production work requiring intensive reasoning and research.

## Receiver contract rule

Every producer->consumer boundary used in production should have:

- one golden accepted fixture;
- malformed input;
- missing required field;
- unknown field/version/enum;
- stale generation/checkpoint;
- replay/duplicate;
- semantically unexpected but syntactically valid input;
- stable machine-readable rejection class;
- proof that rejection did not widen authority or mutate unrelated state.

## Tool capability matrix

Record observed, not assumed, capability for:

- Workspace Control query/front-door/control candidate surfaces;
- semantic DAG decomposition, waits, fan-in, recovery, generation fencing;
- Operator Bridge;
- GitHub exact provenance and branch-only writes;
- Workspace Shell inspect and bounded exec profiles;
- trusted Git/Lambda runner lanes;
- independent result validators.

Use `PASS`, `FAIL`, or `UNSUPPORTED`. Do not infer capability from plugin presence.

## Initial operational acceptance thresholds

- deterministic receiver suite: 100% expected classifications;
- realistic multi-worker DAG: 5/5 complete;
- cheap live production canary: 20 consecutive passes;
- fault injection: zero unexplained failures;
- no hidden authority widening;
- no paid API fallback;
- no transcript reconstruction required for recovery;
- every failure attributable to a stable receiver/error class or explicitly recorded as a new defect.

These thresholds are initial gates and may be tightened from evidence.

## Known first defect

Front-door intake persistence passed for event `92e1d514-2d66-44c4-a698-5e4d9cedf49f`, but the status projection exposed stale task state. This is a canonical example of the class this campaign is intended to catch automatically.

## Codex boundary

Codex production integration is deliberately deferred. Once this campaign establishes a known-good Instant/control-plane baseline, Codex can be integrated against that baseline and failures can be isolated to the adapter rather than conflated with the substrate.
