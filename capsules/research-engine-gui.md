<!-- DERIVED-FROM: research-engine-gui.json | SHA256: 1c9a41f0f4e11764 | MODE: full | TARGET: human -->
# Task Capsule: research-engine-gui
- **Status:** HORIZON | **Depends On:** ['research-engine-core'] | **Blocks:** None
- **Repo:** `/home/atrott/adamArchives/Adam/research-engine` (branch `local-llama-backend`, allow_dirty=False)
- **Required Capabilities:** `google-ai-mode`, `lambda-terminal`, `qwen4-8081`, `deepseek-8083`
- **Layer 0 Invariants:** `invariants/UNIVERSAL_INVARIANTS.md`, `invariants/EXECUTOR_ROLES.md`

## Restore Point (`restore-point:latest`)
- **Boundary:** HORIZON task; blocked until research-engine-core stabilizes paper access + RQ scoring (updated `2026-12-31T13:34:00-05:00`)
- `[git]` `local-llama-backend` -> `3bed941`
- `[file]` `~/.local/bin/rehud` -> `Terminal TUI baseline (rehud + hr_briefing.py)`

## Verified State & Blockers
- Current baseline: Terminal TUI (rehud + hr_briefing.py in ~/.local/bin/rehud).
- **Known Blockers:** Sequential dependency: DO NOT start until research-engine-core stabilizes paper access + RQ scoring.

## Next Safe Action
When unblocked, read Layer 0 invariants and latest research-engine-core capsule, then evaluate 2-3 lightweight open-source Python web UIs against the 4 core features before writing any UI code.

## Layer 2: Verbatim User Intent
**Primary Objective:** Build a thin, open-source-based web GUI for research-engine focused on long-running autonomous supervision and high-clarity Human Review (HR) decisions—without reinventing the wheel or scope-creeping (H01-H08).

### Design Requirements
- Open-Source Base First: Do NOT build a custom frontend from scratch if Streamlit, Gradio, NiceGUI, or similar fits cleanly.
- Educational HR Reports: Plain-English briefings teaching topic, papers, and proposed RQ/gap without raw semantic operators.
- LLM Decision Packs: One-click copyable markdown block or downloadable zip/file pack with paper excerpts, gap reasoning, and search evidence.
- Interactive Follow-Up Q&A: Ask follow-up questions inside HR view routed to gap-finding agent or local explainer (Qwen4 :8081 / DeepSeek :8083).
- UMass Dartmouth ILL Queue View: Surface flagged paywalled papers so user can request them without blocking autonomous runs.

### Out-of-Scope / Deferred
- Do NOT start until research-engine-core (Task #2) stabilizes paper access + RQ scoring.
- Do NOT build a custom frontend from scratch.

## Reinit Verification Check (Mandatory Before Acting)
Reply with these 5 bullets and wait for go-ahead:
- **(a) Primary Objective**
- **(b) Current Verified State**
- **(c) Active Blocker / Next Action**
- **(d) Out-of-Scope / Deferred Items**
- **(e) First Read-Only Verification Command**
