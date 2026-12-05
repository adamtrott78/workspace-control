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
- Remote branch: instant-capability-acceptance-v1
- Remote checkpoint: be243f6b383ac573a6ae9448d3334b8b06489123
- Remote verified: true

### PADataset

- Intent: read

## Next safe action

Finish review/merge of the narrow receiver-contract hardening, then select one bounded real-workload pilot that uses existing machinery and has independently checkable completion. Do not build broader acceptance infrastructure before that pilot.

## Remaining work

- Accept/merge the narrow premature-return completion-contract hardening.
- Select and run one bounded real-workload multi-worker Instant pilot on an already-authorized repository/tool surface.
- Force exactly one worker/session replacement during that pilot and verify durable recovery/fencing.
- Apply the Scope Closure Gate, record any deferred follow-ups, and stop.

## Blockers / gates

- None.

## Fresh-chat initialization

@GitHub

https://github.com/adamtrott78/workspace-control

Continue the durable workspace-control task defined by:
Task capsule: tasks/active/instant-capability-acceptance-v1.json

Start from the normal workspace-control root route.
Treat the task capsule, exact durable Git/runtime state, and referenced owning context/evidence as the handoff.
Do not rely on previous conversation state.
Follow the capsule's next_safe_action.
