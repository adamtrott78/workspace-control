<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-chat-executor-compatibility-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-chat-executor-compatibility-v1
- Title: Chat-mode executor compatibility and delegated-context containment v1
- Status: IN_PROGRESS
- Current stage: dec1_minimum_instant_certification

## Dec-1 objective

Finish the minimum ordinary-Chat/Instant certification needed for the existing semantic-execution + Operator Bridge + subscription-Codex stack. Reuse validated artifacts; do not rebuild the bridge.

## Known-good foundations

- Operator Bridge A7 frontend baseline is already frozen/accepted on PR #590 lineage.
- Stage-12 real-Instant harness and persistent-session recovery contracts already exist.
- The private Workspace Control Instant front-door plugin artifact already exists.
- Workspace Control no-auth Codex zero-tool gate is independently validated on PR #725; final review/activation is separate.
- Throughput/CI efficiency optimization architecture is already implemented on main.

## Remaining work

- Reuse the already accepted Operator Bridge A7 frontend baseline and existing Stage-12 real-Instant/semantic-execution evidence; do not redesign or rebuild the bridge.
- Run the minimum live INST-07 acceptance in a persistent ChatGPT Instant conversation through the private Workspace Control plugin: create one UNDECIDED new-task candidate, query one durable task status, and submit one explicit decision/cancel-or-revise candidate without chat-created authority.
- Capture a minimal frozen ordinary-Chat/Instant compatibility baseline using the existing benchmark threat model: exact durable task lookup, authority-gated mutation rejection, stale-head recovery, and one successful bounded tool workflow.
- Confirm the accepted Ctrl+Space -> Ctrl+V -> Enter Operator Bridge path remains usable for persistent Instant worker dispatch and replacement-session recovery.
- Bind the now-proven no-login Codex runtime as the stronger subscription executor behind the same semantic scheduler without changing the Instant front-door authority model.
- Close the remaining November acceptance items that are true production gates rather than stale documentation: Operator Bridge target-machine performance, residual provenance-label cleanup, and final PROMOTE_V0/HOLD review.

## Current blockers

- Live INST-07 acceptance requires the private Workspace Control front-door plugin to be exercised from an actual persistent ChatGPT Instant conversation; the private user-scoped plugin is not exposed through the current plugin-directory connector in this session.
- Final ordinary-Chat transition certification still requires a representative Instant/Chat benchmark run; do not claim full certification from non-Instant authoring sessions.

## Next safe action

Resume immediately under the user's explicit Nov-29 Dec-1 priority. Reuse PR #590 exact artifacts rather than rebuilding: A7 accepted Operator Bridge baseline, Stage-12 real-Instant harness, Instant front-door plugin artifact, and November acceptance matrix. First complete all non-user portions of the minimal Dec-1 certification from durable evidence. The only user-only live step is to open/use the private Workspace Control plugin in a persistent ChatGPT Instant conversation for the three bounded INST-07 acceptance interactions. Do not claim Instant certification until that live evidence exists. Keep all executable authority in durable Workspace Control state.

## Operator scope decision

UX-09 target-machine performance is explicitly non-gating. Local Windows RAM/resource benchmarking must not block Dec-1 readiness, Instant execution certification, Codex integration, or the final PROMOTE_V0/HOLD decision.
