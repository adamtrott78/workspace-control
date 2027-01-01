<!-- DERIVED-FROM: workspace-control-v2.json | SHA256: 6b5be27bb0c21a24 | MODE: full | TARGET: human -->
# Task Capsule: workspace-control-v2
- **Status:** PRESENT | **Depends On:** None | **Blocks:** None
- **Repo:** `/home/atrott/adamArchives/Adam/workspace-control` (branch `origin/local-wc-handoff-2026-12-30`, allow_dirty=True)
- **Required Capabilities:** `google-ai-mode`, `lambda-terminal`
- **Layer 0 Invariants:** `invariants/UNIVERSAL_INVARIANTS.md`, `invariants/EXECUTOR_ROLES.md`

## Restore Point (`restore-point:latest`)
- **Boundary:** Slice 1 (validate/render/handoff-check) passed Tasks #1-#4 with zero drift on Task #2 cold-start reinit; Slice 2 (state/events.jsonl + lwc record with generation fencing & idempotency) passed; Option D (lwc-prep via Qwen4 :8081) built (updated `2026-12-31T13:05:00-05:00`)
- `[git]` `origin/local-wc-handoff-2026-12-30` -> `5bdaf22d`
- `[file]` `/home/atrott/adamArchives/Adam/workspace-control-tmp/local-wc-v0/bin/local_wc.py` -> `slice1-v0`

## Verified State & Blockers
- Tiers 1 & 2 (13 docs) reviewed and synthesized; Oracle approved 3-slice plan.
- local_wc.py (validate, render, handoff-check) compiled cleanly.
- Slice 1 CLI passed on Tasks #1-#4; zero drift on Task #2 cold-start reinit.
- Slice 2 passed: state/events.jsonl + lwc record with generation fencing and idempotency.
- Option D built: lwc-prep delegates busywork (formatting, validation checks) to local Qwen4 (:8081), never authoring core intent.
- **Known Blockers:** None

## Next Safe Action
Scope Closure (H08): Slice 1, Slice 2, and Option D are complete and verified. Next optional step is Slice 3 (multi-worker dispatch/leases) or initializing local-wc-v0 as its own Git repo.

## Layer 2: Verbatim User Intent
**Primary Objective:** Design and build a local-first Workspace Control (WC) successor (Git as version control/backup only, not runtime scheduler) that reinitializes fresh chats across heterogeneous executors (Google AI Mode, DeepSeek :8083, Qwen4 :8081) with negligible context drift.

### Design Requirements
- 2-Pole + Role/Executor Invariants (fixed role + fixed model for RSI) separated from Task-Specific Context.
- Layered Context: compact structured state + verbatim user intent fallback.
- Unified render (--mode full|delta|ref --target human|llm) with embedded 5-bullet Reinit Verification Check.

### Out-of-Scope / Deferred
- Do not touch main in workspace-control.
- Strip GitHub-as-scheduler, browser hotkeys, and bloated compatibility layers.
- Defer Slice 2 (events.jsonl) and Slice 3 (Qwen4/DeepSeek workers) until Slice 1 passes on Tasks #1-#3.

## Reinit Verification Check (Mandatory Before Acting)
Reply with these 5 bullets and wait for go-ahead:
- **(a) Primary Objective**
- **(b) Current Verified State**
- **(c) Active Blocker / Next Action**
- **(d) Out-of-Scope / Deferred Items**
- **(e) First Read-Only Verification Command**
