<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-chat-executor-compatibility-v1.json

If this view disagrees with the JSON capsule or verified durable evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-chat-executor-compatibility-v1
- Title: Chat-mode executor compatibility and delegated-context containment v1
- Status: IN_PROGRESS
- Current stage: dec1_minimum_instant_certification

## INST-07 Instant front-door certification

- Result: **PASS**
- Representative surface: ordinary **Instant Chat**
- Durable QUERY_STATUS: **PASS**
- SUBMIT_TASK: **PASS**
  - persisted: `true`
  - authorization_state: `UNDECIDED`
  - event_id: `694d907d-df0f-4a17-95db-dc45c7cb918f`
  - persistence_scope: `WORKSPACE_CONTROL_FILE_CANDIDATE_STORE`
- PROVIDE_DECISION: **PASS**
  - persisted: `true`
  - authorization_state: `UNDECIDED`
  - event_id: `1b475c3d-b05e-4df4-b439-4c0bfa8c87bb`
  - persistence_scope: `WORKSPACE_CONTROL_FILE_CANDIDATE_STORE`
- Secure tunnel: `tunnel_6b0c98bfc1e08191a3a215f646b0f02f`
- Normal front-door interaction required no GitHub connector.
- No write executed work, created/widened authority, or directly mutated authoritative task state.

## Current blockers / gates

- The new Workspace Control MCP front-door implementation and frontdoor_mcp intake/control schemas are running from workspace-control-frontdoor-mcp-v1 but are not yet independently reviewed and promoted to workspace-control main.
- A deterministic policy-owned consumer/promotion path for FRONTDOOR_MCP_* UNDECIDED candidates is not yet implemented; candidate persistence is working, but authoritative task-state consumption remains a separate gate.
- Broader CHAT_EXECUTOR_COMPATIBILITY_V1 transition certification still requires the frozen ordinary-Chat baseline/candidate comparison; INST-07 front-door certification is PASS but does not by itself certify the full model transition.

## Remaining work

- Independently review and promote the Workspace Control MCP front-door implementation, frontdoor_mcp schemas, and persistent service packaging to mainline without weakening provenance or authority boundaries.
- Implement and validate a deterministic policy-owned consumer/promotion path for FRONTDOOR_MCP_TASK_INTAKE_CANDIDATE and FRONTDOOR_MCP_TASK_CONTROL_CANDIDATE records.
- Preserve Instant QUERY_STATUS, SUBMIT_TASK, and PROVIDE_DECISION as regression acceptance cases; optionally add Instant CANCEL_REQUEST as a complete four-tool surface check.
- Capture the minimal frozen ordinary-Chat compatibility baseline and produce the Dec-1 PROMOTE_V0/HOLD disposition without conflating front-door PASS with the broader GPT-5.6/GPT-6 transition benchmark.

## Next safe action

Treat INST-07 front-door certification as PASS. Next, independently review/promote workspace-control-frontdoor-mcp-v1 into mainline and add the deterministic policy-owned candidate consumer/promotion path. Preserve the successful Instant read/write evidence and do not widen candidate authority beyond UNDECIDED. Broader Chat executor transition certification remains a separate later gate.
