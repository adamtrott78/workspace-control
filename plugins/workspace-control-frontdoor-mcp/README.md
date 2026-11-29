# Workspace Control front-door MCP v1

Private, bounded MCP surface for the persistent ChatGPT Instant Workspace Control front door.

## Tool surface

- `workspace_control_query_status`
- `workspace_control_submit_task`
- `workspace_control_provide_decision`
- `workspace_control_cancel_request`

Write tools require host-provided ChatGPT `_meta["openai/session"]` and create only
`authorization_state=UNDECIDED` candidates. ChatGPT conversation text and MCP
calls do not create execution authority.

## Persistence boundary

Each accepted write is create-only in two bounded locations:

1. durable host outbox under `WORKSPACE_CONTROL_FRONTDOOR_STATE`
   (persistent default `/var/lib/workspace-control-frontdoor/outbox`);
2. fixed Workspace Control file candidate path
   `<WORKSPACE_CONTROL_ROOT>/tasks/intake/`.

The MCP process has no generic Git, shell, task-execution, or authority-minting
surface. The candidate remains `UNDECIDED`; a separate Workspace Control
promotion/policy step must decide whether and how it affects authoritative task
state. The file candidate is a durable filesystem handoff, not a claim that the
record has already been committed to Git.

## Development

```bash
export PATH=/opt/workspace-shell/node/bin:$PATH
npm install
npm test
```

## Persistent host install

After local tests and tunnel commissioning are green:

```bash
./install/install_persistent.sh
```

This installs/enables but does not start the two systemd units. Stop the
temporary foreground Node/tunnel processes, start the units, then run:

```bash
./install/verify_persistent.sh
```
