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

## Live Instant front-door result

- Canonical private Workspace Control plugin: `plugins_6b08cf5ea1548191b543faab9952bd26`
- Persistent Instant durable QUERY_STATUS: **PASS**
- SUBMIT_TASK write: **BLOCKED, fail-closed**
- PROVIDE_DECISION write: **BLOCKED, fail-closed**
- Work executed by blocked writes: **none**
- Authority created/widened by blocked writes: **none**
- Root defect: the current plugin is skills-only and exposes no direct front-door submission action; authentic conversation/message provenance is unavailable to the model.
- Repository packaging defect: `schemas/frontdoor_intake.v1.schema.json` and `schemas/frontdoor_control.v1.schema.json` are absent from `main` and currently exist only on PR #590 lineage.

## Platform-supported repair direction

OpenAI plugin MCP tool calls can receive `_meta["openai/session"]`, an anonymized conversation/session identifier. No documented host message ID is exposed to the tool. The reviewed repair should therefore use:
- authentic host-provided session provenance;
- a server-generated immutable submission/event ID;
- an explicit front-door MCP action;
- persistent `authorization_state=UNDECIDED`;
- no chat-created execution authority.

Do not weaken provenance by inventing conversation/message IDs.

## Current blockers

- INST-07 write path lacks an authenticated front-door submission action that can bind real ChatGPT conversation/message provenance. Current plugin correctly fails closed rather than fabricating IDs.
- Front-door intake/control schemas are not yet promoted to workspace-control main; they exist only on PR #590 lineage.
- Final ordinary-Chat transition certification still requires a representative Instant/Chat benchmark run; do not claim full certification from non-Instant authoring sessions.

## Remaining work

- Preserve the PASS read path and fail-closed write behavior.
- Promote the front-door intake/control schema contract to an appropriate reviewed mainline path without moving PR #590 while its exact calibration SHA remains bound.
- Add a direct front-door submission surface that obtains authentic platform provenance or another explicitly reviewed platform-authentic provenance token; do not weaken provenance to conversationally invented IDs.
- Rerun the two blocked Instant write smokes and require persisted UNDECIDED candidates with no authority widening.
- Capture the minimal frozen ordinary-Chat/Instant compatibility baseline and final PROMOTE_V0/HOLD disposition.

## Next safe action

Treat INST-07 as partially passing: QUERY_STATUS is PASS and both write operations fail closed correctly, but write functionality is BLOCKED by missing authentic ChatGPT provenance and missing direct submission action. Do not weaken message_id/conversation_id requirements yet. First determine the supported private-plugin mechanism for a direct front-door action or platform-authentic provenance token. Separately promote the intake/control schema contract to reviewed mainline without moving PR #590 while workspace-reasoning-economy-v1 remains bound to its exact head.
