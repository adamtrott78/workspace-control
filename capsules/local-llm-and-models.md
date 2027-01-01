<!-- DERIVED-FROM: local-llm-and-models.json | SHA256: ac3c5e6f69805674 | MODE: full | TARGET: human -->
# Task Capsule: local-llm-and-models
- **Status:** PRESENT | **Depends On:** None | **Blocks:** None
- **Required Capabilities:** `google-ai-mode`, `lambda-terminal`, `dual-gpu`
- **Layer 0 Invariants:** `invariants/UNIVERSAL_INVARIANTS.md`, `invariants/EXECUTOR_ROLES.md`

## Restore Point (`restore-point:latest`)
- **Boundary:** Live dual-model stack running (:8083 DeepSeek NVMe, :8081 Qwen4 SATA, :8090 Open WebUI); ready for abliterated DeepSeek prep (updated `2026-12-31T12:32:00-05:00`)
- `[service]` `http://localhost:8083` -> `DeepSeek-V4.1-Flash-1214 (NVMe, 128k ctx)`
- `[service]` `http://localhost:8081` -> `Swift-Qwen4-35B-A3B Vision (SATA, 2 slots, 128k ctx, ~50 tok/s)`
- `[service]` `http://localhost:8090` -> `Open WebUI + isolated mcpo (:8092) + bin/run-swarm`
- `[kv_cache]` `/home/atrott/adamArchives/Adam/workspace-control-tmp/Qwen4/local-swarm-task/contexts/` -> `active KV save/restore dir`

## Verified State & Blockers
- Working dir: /home/atrott/adamArchives/Adam/workspace-control-tmp/Qwen4/local-swarm-task/
- NVMe / has ~77 GB free: keep DeepSeek on NVMe and Qwen4 on SATA (251 GiB RAM page-caches Qwen4).
- **Known Blockers:** None

## Next Safe Action
Check disk space (df -h / /data), GPU VRAM (nvidia-smi), and Open WebUI model connections before downloading or adding a switchable abliterated DeepSeek checkpoint.

## Layer 2: Verbatim User Intent
**Primary Objective:** Maintain, document, and optimize the local Lambda LLM inference stack and Open WebUI setup for SFS CyberCorps LLM security research.

### Design Requirements
- Source and configure an abliterated DeepSeek model as a switchable option in Open WebUI (NOT default daily driver) for legitimate security/LLM-attack research.
- Ensure clean VRAM/port swapping so it does not OOM alongside :8081 and :8083.

### Out-of-Scope / Deferred
- Horizon: Machine-specific llama.cpp / open-source engine tuning for dual-GPU + 251 GiB RAM.
- Far Horizon: Local fine-tuning / RL once the core stack is mastered.

## Reinit Verification Check (Mandatory Before Acting)
Reply with these 5 bullets and wait for go-ahead:
- **(a) Primary Objective**
- **(b) Current Verified State**
- **(c) Active Blocker / Next Action**
- **(d) Out-of-Scope / Deferred Items**
- **(e) First Read-Only Verification Command**
