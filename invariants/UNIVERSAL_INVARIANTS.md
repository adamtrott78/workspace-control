# Universal Invariants (Lambda Local Workspace Control v0)

## 1. Machine & Live Stack Map (`gokhan-Lambda-Vector`)
- Workspace root: `/home/atrott/adamArchives/Adam/`
- Visible scratch/handoff root: `/home/atrott/adamArchives/Adam/workspace-control-tmp/`
- **DeepSeek-V4.1-Flash-1214 (NVMe):** `http://localhost:8083` (128k ctx, KV save/restore to `.../local-swarm-task/contexts/`)
- **Swift-Qwen4-35B-A3B Vision (SATA):** `http://localhost:8081` (`mmproj-BF16.gguf`, 2 slots, 128k ctx total / 64k per slot)
- **Open WebUI + mcpo + SearXNG:** `:8090` (Tailscale), `:8092` (isolated mcpo), `:8088` (SearXNG)
- **Research Engine:** `/home/atrott/adamArchives/Adam/research-engine` (branch `local-llama-backend`), Postgres `:5432` (`research-engine-db-1`), systemd `--user` unit `research-engine-daemon.service`, CLI shortcuts `rehud` & `re-launch` in `~/.local/bin`.

## 2. Preserved WC Invariants (from `local-handoff/START-HERE.md`)
- **Ownership:** WC coordinates tasks/policy; project repos retain domain truth.
- **Durable State Outside Chat:** Task state, dependencies, and receipts live on disk/Git, never only in chat history.
- **Proposals != Authority:** Observe live state before mutating; require explicit approval for destructive or high-consequence actions.
- **Deterministic First:** Use deterministic scripts/validators before burning LLM reasoning.
- **Compact Packets > Full Transcripts:** Pass layered state + deltas, not raw chat dumps.
- **Anti-Scope-Creep (H01–H08):** Complexity must earn its existence (H01); solve current problem before generalizing (H02); protect primary objective (H03); stop when objective is satisfied (H08).
