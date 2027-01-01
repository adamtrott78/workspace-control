<!-- DERIVED-FROM: research-engine-core.json | SHA256: c6ab22b3257a7eae | MODE: full | TARGET: human -->
# Task Capsule: research-engine-core
- **Status:** PRESENT | **Depends On:** None | **Blocks:** ['research-engine-gui']
- **Repo:** `/home/atrott/adamArchives/Adam/research-engine` (branch `local-llama-backend`, allow_dirty=False)
- **Required Capabilities:** `google-ai-mode`, `qwen4-8081`, `deepseek-8083`, `searxng-8088`
- **Layer 0 Invariants:** `invariants/UNIVERSAL_INVARIANTS.md`, `invariants/EXECUTOR_ROLES.md`

## Restore Point (`restore-point:latest`)
- **Boundary:** Phase A committed; agent-sabotage-audit-v2 stalled at EXTRACT (9/10 verified, 1 CANCELLED) (updated `2026-12-31T12:31:00-05:00`)
- `[git]` `local-llama-backend` -> `3bed941`
- `[db]` `postgres:5432/research-engine-db-1` -> `agent-sabotage-audit-v2 RUNNING/EXTRACT (9/10 verified, 1 CANCELLED)`
- `[service]` `research-engine-daemon.service` -> `2x CHEAP, 2x STANDARD, 1x STRONG`

## Verified State & Blockers
- Phase A committed (rehud, hr_briefing.py, 5-engine search, pypdfium2 + Qwen4 vision, 4/4 visual benchmarks passed).
- Run agent-sabotage-audit-v2 is RUNNING/EXTRACT but idle after 1 timed-out EXTRACT was set to CANCELLED in SQL.
- **Known Blockers:** ResearchPlanner.reconcile() did not advance agent-sabotage-audit-v2 to CHECKPOINT when 1 paper job is CANCELLED.

## Next Safe Action
Inspect ResearchPlanner.reconcile() in src/research_engine/orchestration.py to see why CANCELLED blocks CHECKPOINT.

## Layer 2: Verbatim User Intent
**Primary Objective:** Make research-engine a reliable, autonomous SFS CyberCorps dissertation research machine (LLM security: covert sabotage, AI control, goal drift) that eliminates false-positive gaps and paper-access blindspots.

### Design Requirements
- Unblock agent-sabotage-audit-v2 so CANCELLED jobs don't stall CHECKPOINT -> SYNTHESIZE -> GAP_GENERATE.
- Solve paper access locally: Unpaywall API + Semantic Scholar abstract-level gap refutation + non-blocking UMass Dartmouth ILL queue.
- Anti-reward-hacking: synthesize recurring gaps into explicit Research Questions (RQs) scored on Novelty, Significance, Contribution.
- Execute Dissertation Tracks A, B (AI Control), and C (Goal Drift) per docs/research-direction-framework.md.

### Out-of-Scope / Deferred
- Phase-based model swapping (park DeepSeek :8083 for 5-6 Qwen4 workers during EXTRACT/VERIFY) is deferred to Horizon.

## Reinit Verification Check (Mandatory Before Acting)
Reply with these 5 bullets and wait for go-ahead:
- **(a) Primary Objective**
- **(b) Current Verified State**
- **(c) Active Blocker / Next Action**
- **(d) Out-of-Scope / Deferred Items**
- **(e) First Read-Only Verification Command**
