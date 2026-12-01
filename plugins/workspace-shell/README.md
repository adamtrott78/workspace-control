# Workspace Shell operating state model

Workspace Shell has several independent states. **Do not infer one from another.**

## The four states

1. **GitHub source** — reviewed/merged repository commits.
2. **Installed runtime/plugin code** — the code actually used by the live Workspace Shell services.
3. **Authority snapshot** — root-owned task capsules at `/etc/workspace-shell/authority`.
4. **workspace-control execution snapshot** — root-owned executable/source snapshot at `/srv/workspace-shell/workspace-control`.

A merge to GitHub changes only state 1. It does **not** prove that states 2, 3, or 4 changed.

## Choose the correct operation

### A. Task/SHA authority changed; Workspace Shell runtime code did not

Use the bounded atomic snapshot refresh:

```bash
bash plugins/workspace-shell/install/refresh_workspace_control_snapshots_v1.sh \
  <authority-sha> \
  <workspace-control-execution-sha> \
  <task-id> [task-id ...]
```

This is the canonical fix for stale authority/source lifecycle failures such as `TASK_NOT_FOUND` or a task binding a workspace-control SHA absent from the installed execution snapshot.

The refresh changes only:

- `/etc/workspace-shell/authority`
- `/srv/workspace-shell/workspace-control`

It does **not** deploy runtime/plugin code, modify helper trust, modify operator trust, mutate PADataset, or change boot enablement.

Every requested task must already be `IN_PROGRESS` in the authority commit and must contain exactly one `workspace-control` repository binding whose `remote.checkpoint_sha` equals the requested execution SHA.

Required success evidence includes:

- `REQUESTED_TASK_BINDINGS=PASS`
- `LOCAL_TASK_ACCEPTANCE=PASS task_id=<...>` for every requested task
- `WORKSPACE_SHELL_WORKSPACE_CONTROL_SNAPSHOT_REFRESH=PASS`
- exact post-refresh authority and execution SHAs

The local `git_head` acceptance permits only the exact expected SHA, the SHA plus LF, or the SHA plus CRLF. Do not replace this with generic whitespace trimming.

See `procedures/workspace_shell_snapshot_refresh_v1.md` for the transaction, lock, rollback, and durable-receipt protocol.

### B. Workspace Shell runtime/plugin implementation changed

A snapshot refresh is **insufficient**.

Deploy the exact reviewed runtime through the currently validated Workspace Shell runtime deployment/upgrade path. The runtime deployment must bind the reviewed source SHA, preserve the security boundary, and pass its own live service/receipt acceptance.

If the same change also requires new task capsules or a new workspace-control execution SHA, refresh states 3 and 4 as a separate bounded snapshot-refresh step unless the reviewed runtime transaction explicitly and atomically covers those snapshots too.

**Never use the snapshot refresh as a substitute for installing changed files under `plugins/workspace-shell/**`.**

### C. MCP tool schema changed

After the exact runtime is deployed and healthy, refresh the existing private ChatGPT app's tools. Preserve the existing app identity. Follow `CHATGPT_PLUGIN_EDIT_WORKFLOW.md`.

## Failure interpretation

- `TASK_NOT_FOUND` with otherwise healthy services: inspect/refresh the authority snapshot; do not immediately reinstall Workspace Shell.
- Task exists but `workspace-control` exact SHA is unavailable/mismatched: inspect/refresh the execution snapshot and the task's exact checkpoint binding.
- A runtime bug persists after GitHub merge: verify installed runtime code. A merge is not deployment.
- `EVIDENCE_MOUNTPOINT_MISSING` from candidate/research execution is a runtime-launcher behavior, not an authority-snapshot failure. If the launcher fix exists only in GitHub, deploy the reviewed runtime first.
- Stale model-visible tool enums after a schema change: refresh tools only after the MCP frontend/tunnel are healthy.

## Non-negotiable invariant

**GitHub head, installed runtime, authority snapshot, and execution snapshot are separate provenance identities. Record and verify each one explicitly before claiming a repair is live.**
