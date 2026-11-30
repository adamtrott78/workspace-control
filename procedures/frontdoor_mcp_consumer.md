# Front-door MCP candidate consumer v1

## Purpose

Consume persisted `FRONTDOOR_MCP_*` candidate records deterministically without
converting candidate existence into authority.

The v1 consumer is deliberately **plan-only**. It can emit a bounded promotion
plan after validating a one-shot operator authority artifact, but it never edits
an authoritative task capsule, executes work, commits Git state, changes runtime
state, or widens authority.

## Inputs

- exact candidate JSON bytes;
- canonical outbox root;
- Workspace Control root containing the candidate mirror and active tasks;
- reviewed `policies/frontdoor_mcp_consumer.v1.json`;
- optional one-shot authority artifact matching
  `schemas/frontdoor_mcp_consumer_authority.v1.schema.json`;
- durable receipt directory for replay protection.

## Default behavior

Without a valid authority artifact the result is `HOLD`.

`SUBMIT_TASK` and `CANCEL_REQUEST` are also `HOLD` in v1 even if valid.
Only a `PROVIDE_DECISION` control candidate can produce the v1
`APPEND_DECISION_CHECKPOINT` plan.

## Authority binding

The authority artifact must bind all of:

- exact policy SHA-256;
- exact candidate SHA-256 and event ID;
- exact target task ID;
- exact target task file SHA-256;
- exact effect;
- operator issuer;
- issue/expiry timestamps within the policy lifetime;
- nonce;
- idempotency key;
- `max_uses=1`.

The consumer writes a create-only authority-use receipt before returning
`ALLOW_PLAN`. Reuse fails closed.

## Candidate integrity

For the event ID, the canonical outbox record and
`tasks/intake/frontdoor-mcp-*.json` mirror must both exist and have bytes
identical to the supplied candidate. Mismatch or absence fails closed.

## Commands

Inspect without authority:

```bash
python3 scripts/workspace_control_frontdoor_consumer.py inspect \
  --candidate /path/to/candidate.json \
  --workspace-root /path/to/workspace-control \
  --outbox-root /var/lib/workspace-control-frontdoor/outbox
```

Evaluate one-shot authority and persist a replay receipt:

```bash
python3 scripts/workspace_control_frontdoor_consumer.py authorize \
  --candidate /path/to/candidate.json \
  --authority /path/to/authority.json \
  --workspace-root /path/to/workspace-control \
  --outbox-root /var/lib/workspace-control-frontdoor/outbox \
  --receipt-root /var/lib/workspace-control-frontdoor/consumer-receipts
```

The returned promotion plan is evidence/input to the normal Workspace Control
task mutation workflow. It is not execution authority by itself.
