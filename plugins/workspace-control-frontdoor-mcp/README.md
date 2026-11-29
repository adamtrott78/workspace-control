# Workspace Control front-door MCP v1

Private, bounded MCP surface for the persistent ChatGPT Instant Workspace Control front door.

## Initial tool surface

- `workspace_control_query_status`
- `workspace_control_submit_task`
- `workspace_control_provide_decision`
- `workspace_control_cancel_request`

Write tools require host-provided ChatGPT `_meta["openai/session"]` and create only
`authorization_state=UNDECIDED` candidates. The server generates an immutable
UUID event id for each write. ChatGPT conversation text and MCP calls do not
create execution authority.

## Phase-1 persistence boundary

This initial implementation writes candidate envelopes to a create-only local
outbox rooted at `WORKSPACE_CONTROL_FRONTDOOR_STATE` (default
`/var/lib/workspace-control-frontdoor`). It does **not** have generic Git,
shell, or execution authority.

A subsequent reviewed transport step may promote validated outbox records into
the Workspace Control repository candidate workflow. Do not label the local
outbox as authoritative Git state.

## Local development

```bash
cd plugins/workspace-control-frontdoor-mcp
npm install
npm test

mkdir -p /tmp/workspace-control-frontdoor
WORKSPACE_CONTROL_ROOT="$(git rev-parse --show-toplevel)" \
WORKSPACE_CONTROL_FRONTDOOR_STATE=/tmp/workspace-control-frontdoor \
PORT=8798 \
npm start
```

Health:

```bash
curl -sS http://127.0.0.1:8798/healthz
```

MCP endpoint:

`http://127.0.0.1:8798/mcp`

The service intentionally binds only to loopback. Use an OpenAI Secure MCP
Tunnel for ChatGPT access rather than exposing the port publicly.
