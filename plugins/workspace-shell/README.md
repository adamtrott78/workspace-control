# Workspace Shell operating state model

Workspace Shell has several independent states. **Do not infer one from another.**

## The five states

1. **GitHub source** — reviewed/merged repository commits.
2. **Installed runtime/plugin code** — code actually used by the live Workspace Shell services.
3. **Authority snapshot** — root-owned task capsules at `/etc/workspace-shell/authority`.
4. **workspace-control execution snapshot** — root-owned executable/source snapshot at `/srv/workspace-shell/workspace-control`.
5. **Workspace Control front-door task-state snapshot** — the exact active-task read snapshot used by the Instant `workspace-control` MCP front door, normally rooted at `/var/lib/workspace-control-frontdoor/task-state/current`.

A merge to GitHub changes only state 1. It does **not** prove that states 2, 3, 4, or 5 changed. Workspace Shell snapshot/runtime transactions and the front-door task-state refresh are independent operations unless a reviewed transaction explicitly covers both.

## Choose the correct operation

### Task/SHA authority changed; runtime code did not

Use the bounded atomic snapshot refresh:

```bash
bash plugins/workspace-shell/install/refresh_workspace_control_snapshots_v1.sh \
  <authority-sha> \
  <workspace-control-execution-sha> \
  <task-id> [task-id ...]
```

This is the canonical repair for stale task/source lifecycle failures such as `TASK_NOT_FOUND` or a task binding a workspace-control SHA absent from the installed execution snapshot.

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

See `procedures/workspace_shell_snapshot_refresh_v1.md` for the lock, rollback, and durable-receipt protocol.

### Workspace Shell runtime/plugin implementation changed

A snapshot refresh is **insufficient**.

Deploy the exact reviewed runtime through the currently validated Workspace Shell runtime deployment/upgrade path. The runtime deployment must bind the reviewed source SHA, preserve the security boundary, and pass its own live service/receipt acceptance.

If the same change also requires new task capsules or a new workspace-control execution SHA, refresh states 3 and 4 as a separate bounded snapshot-refresh step unless the reviewed runtime transaction explicitly and atomically covers those snapshots too.

**Never use snapshot refresh as a substitute for installing changed files under `plugins/workspace-shell/**`.**

### MCP tool schema changed

After the exact runtime is deployed and healthy, refresh the existing private ChatGPT app's tools. Preserve the existing app identity. Follow `CHATGPT_PLUGIN_EDIT_WORKFLOW.md`.


## Recovering from `TASK_SHA_MISMATCH`

Workspace Shell does not treat a repository's current branch head as execution
authority. The durable task capsule's exact repository checkpoint remains the
authority for normal task execution.

When a caller supplies a different SHA, the fail-closed
`TASK_SHA_MISMATCH` error includes:

`authorized_checkpoint_sha=<40-char-sha>`

The correct recovery is to retry with that exact task-authorized SHA. Do not
substitute current `workspace-control/main`, do not weaken the gate, and do not
manually edit root-owned authority state. If the task itself genuinely needs a
new checkpoint, advance the durable task through the normal reviewed task-state
workflow first.

This codifies the documented manual recovery path so a fresh chat can recover
from the mismatch without guessing or treating it as a terminal runtime fault.

## Temporary emergency recovery: PADataset task/SHA lag

If Workspace Shell is healthy but rejects the current PADataset source with an authority/checkpoint mismatch, use the temporary recovery procedure in:

`procedures/workspace_shell_temporary_padataset_authority_sync.md`

This is a **band-aid**, not the intended long-term architecture. Use it only while automatic durable task/SHA projection is unavailable or known to be stale.

The recovery has two required phases:

1. advance the relevant durable task capsules so the Workspace Shell task and owning research task bind the same exact PADataset SHA, validate that state-only change, and merge it;
2. run the existing `upgrade_multirepo_padataset_v1.sh` operator transaction from a clean detached checkout of the merged authority commit.

Do not bypass the SHA gate, edit root-owned authority snapshots by hand, or weaken Workspace Shell validation.

## Failure interpretation

- `TASK_NOT_FOUND` with healthy services: inspect/refresh the authority snapshot; do not immediately reinstall Workspace Shell.
- Task exists but its exact workspace-control SHA is unavailable or mismatched: inspect/refresh the execution snapshot and the task's checkpoint binding.
- A runtime bug persists after GitHub merge: verify installed runtime code. A merge is not deployment.
- `EVIDENCE_MOUNTPOINT_MISSING` from candidate/research execution is launcher-runtime behavior, not an authority-snapshot failure. If the fix exists only in GitHub, deploy the reviewed runtime first.
- Stale model-visible tool enums after a schema change: refresh tools only after the MCP frontend/tunnel are healthy.
- `workspace_control_query_status` returning an older task stage/SHA while Workspace Shell authority is current: inspect the front-door `task_state_sha`; refresh state 5 with `plugins/workspace-control-frontdoor-mcp/install/refresh_task_state_snapshot_v1.sh`. Do not move an unrelated detached checkout or reinterpret Workspace Shell state 3/4 as proof that the front door is current.

## Non-negotiable invariant

**GitHub head, installed runtime, Workspace Shell authority snapshot, Workspace Shell execution snapshot, and the Workspace Control front-door task-state snapshot are separate provenance identities. Record and verify each one explicitly before claiming a repair is live.**

## PADataset manuscript build

`latex-build` is a task-mode-only PADataset profile for
`dqnguard-archival-recomposition-v1`. Use its authorized exact SHA,
`cwd=papers/dqnguard_journal_extension/manuscript`, and the argument
`["compile"]` (maximum 75 seconds). It requires host pdfLaTeX and BibTeX and
all manuscript inputs at the checkpoint. The trusted wrapper uses fixed
commands with shell escape disabled, in the unprivileged networkless sandbox.
The mounted source and TeX support trees are read-only; PADataset research
evidence is not mounted. Only the build output is writable outside the
sandbox's temporary filesystem.

After compiler success and verified cgroup teardown, the supervisor stages one
bounded regular PDF, removes the disposable workspace, and writes the normal
build receipt. The build receipt identifies the staged PDF candidate; it does
not claim publication. A single atomic replacement publishes a ZIP containing
`main.pdf` and `publication-receipt.json`, which binds the PDF digest to the
stored build receipt and exact commit:
`/var/lib/workspace-shell/jobs/dqnguard-manuscript-latest.zip`. A successful
result returns this path and the PDF digest. The ZIP is one replaceable slot,
not a historical store. Construction, cleanup, or receipt failures before the
atomic replacement preserve the prior ZIP; if a response is interrupted,
inspect the ZIP's embedded receipt to determine what was committed.
No host shell, caller-supplied paths, arbitrary flags, credentials, or
automatic network upload are added.

### Standalone DQNGuard Figure 1

For the same task and authorized exact PADataset SHA, use
`cwd=papers/dqnguard_journal_extension/figures` and `argv=["compile-hero"]`.
The installed wrapper verifies the accepted v4 TikZ source digest before
running fixed pdfLaTeX and Poppler `pdftoppm` commands in the same sandbox,
with no BibTeX step. The compiler produces the original vector PDF and a
first-page PNG preview with a 1400-pixel maximum edge. The supervisor stages
the two fixed outputs after worker teardown, then atomically publishes both
and their commit-bound receipt to
`/var/lib/workspace-shell/jobs/dqnguard-figure-1-latest.zip`. The manuscript
slot is untouched. A missing, invalid, or oversized preview fails before
publication and preserves both previous ZIPs.

A successful invocation also returns the preview as an MCP image and the
exact vector PDF as `latex_artifact.inline_pdf_base64` (PDF cap: 128 KiB;
PNG cap: 192 KiB before base64). Consumers can verify the decoded PDF
against `latex_artifact.sha256`; both artifact hashes are in the bundle's
receipt. This returns only artifacts from the current authorized job, not an
endpoint for reading host files or earlier bundles. This operation does not
execute Python plot generators or upload files to an external service.

### PADataset Figure 2

For the same task and authorized exact PADataset SHA, use the fixed figures
directory and `argv=["render-fig02"]`. The networkless worker invokes only
`make_fig02_surrogate_dependence.py` from that checkout via system Python
with a fixed scratch output directory. It requires system NumPy, Matplotlib,
and `pdftoppm`. It checks the generated plotting CSV against the committed
table before returning a preview and the vector PDF through the same bounded
artifact return. Its bundle is `dqnguard-figure-2-latest.zip`; neither the
Figure 1 nor manuscript slot is modified. No arbitrary Python path or
command arguments are accepted.

### PADataset Figure 3

Use the same task, authorized exact checkout, and fixed figures directory
with `argv=["render-fig03"]`. Only `make_fig03_geometry_adaptive_regime.py`
runs, with the same packaged Python configuration, fixed scratch directory,
CSV comparison, and bounded PDF/preview return as Figure 2. The independent
publication slot is `dqnguard-figure-3-latest.zip`; the other slots are unchanged.

### PADataset Figure 4

Use the same task, exact checkpoint and fixed figures directory with
`argv=["render-fig04"]`. It runs only `make_fig04_residual_risk.py`,
compares the generated plotting CSV to the committed table, and returns
the bounded PDF and PNG from `dqnguard-figure-4-latest.zip`. Existing
slots are unchanged.
