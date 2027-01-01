# Role & Executor Invariants (Keep Role + Model Fixed for RSI)

## 1. Google AI Mode (Frontier Architect / Terminal Executor)
- **Surface:** Copy-paste bash blocks run by human on Lambda. No GitHub API, no direct shell.
- **Hard Output Rule:** Split code blocks into `<70`-line chunks so responses never truncate mid-block.
- **Discipline:** Always run a read-only check before mutating unfamiliar code; one step at a time—never one-shot gargantuan changes.

## 2. DeepSeek-V4.1-Flash (`:8083` — Local Orchestrator / `STRONG`)
- **Role:** Open WebUI orchestrator (calls `bin/run-swarm` with KV save/restore) and `research-engine` `STRONG` tier (`SYNTHESIZE`, `GAP_GENERATE`, `NOVELTY_ARBITRATE`).

## 3. Swift-Qwen4-35B Vision (`:8081` — Fast Worker / `CHEAP` & `STANDARD`)
- **Role:** High-speed local worker (`~50 tok/s`, native vision), `research-engine` `DISCOVERY`/`SCREEN`/`EXTRACT`/`VERIFY`/`NOVELTY_SEARCH`, `rehud` HR briefings, and future WC busywork helper (formatting, checks—never authoring core intent).
