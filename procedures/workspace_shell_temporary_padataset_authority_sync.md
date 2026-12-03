# Temporary Workspace Shell PADataset authority sync

## Purpose

This procedure is an **emergency band-aid** for the case where Workspace Shell itself is healthy, but the active PADataset branch has advanced beyond the PADataset SHA currently authorized by the Workspace Shell / research task capsules and live multirepo snapshot.

Typical symptoms include:

- `workspace_shell_inspect(... target="PADataset", operation="git_head", expected_sha="<current-sha>")` fails closed because the requested SHA is not the task-authorized PADataset checkpoint;
- Workspace Shell runtime inventory is healthy;
- the current PADataset branch HEAD is known and clean;
- the durable Workspace Shell task and owning research task still bind an older PADataset checkpoint.

This is **not** the permanent architecture. The intended design is for durable task/SHA authority to project automatically. Use this procedure only while that automatic projection is unavailable, stale, or still being repaired.

Do not bypass or weaken the SHA gate.

---

## First distinguish this from other failures

Use this recovery only when the problem is PADataset authority lag.

Do **not** use it when:

- Workspace Shell runtime/services are unhealthy;
- a runtime/plugin implementation change needs deployment;
- only the Workspace Control front-door read snapshot is stale while Workspace Shell already accepts the correct PADataset SHA;
- the desired PADataset SHA is not a reviewed/known branch commit;
- the relevant durable task is not `IN_PROGRESS`.

For a stale Workspace Control front-door read snapshot, use the front-door task-state refresh path instead.

---

## Phase 1 — align durable task authority

Before touching the live Workspace Shell snapshots, update the durable task capsules in `adamtrott78/workspace-control`.

At minimum, the existing `upgrade_multirepo_padataset_v1.sh` transaction requires these two tasks to bind the same exact PADataset SHA:

- `tasks/active/workspace-shell-multirepo-research-v1.json`
- `tasks/active/mth602-final-multisurrogate-dqnguard-v1.json`

If an active child task owns the current paper/research work, advance its PADataset checkpoint too so durable task state remains internally consistent.

Make this a **state-only** change:

- change only the PADataset `remote.checkpoint_sha` values and their renderer-derived handoffs;
- do not modify Workspace Shell implementation;
- do not widen capabilities, helper trust, operator trust, or runtime authority;
- do not change scientific results.

Run Workspace Control validation. Merge only after validation succeeds.

Record the resulting merged Workspace Control commit as:

`AUTH=<merged-workspace-control-authority-sha>`

Also read the Workspace Shell task's exact `workspace-control` execution checkpoint and record it as:

`WC_EXEC=<workspace-control-execution-sha-bound-by-workspace-shell-task>`

Record the desired PADataset commit as:

`PAD=<exact-padataset-sha>`

---

## Phase 2 — run the temporary live sync

Run the following as the normal Lambda operator user, not as root:

```bash
set -euo pipefail

WC=/home/atrott/adamArchives/Adam/workspace-control

AUTH=<merged-workspace-control-authority-sha>
WC_EXEC=<workspace-control-execution-sha-bound-by-workspace-shell-task>
PAD=<exact-padataset-sha>

TMP="$(mktemp -d /tmp/padataset-shell-sync.XXXXXX)"
WT="$TMP/workspace-control"

cleanup() {
  git -C "$WC" worktree remove --force "$WT" >/dev/null 2>&1 || true
  rm -rf "$TMP"
}
trap cleanup EXIT

git -C "$WC" fetch origin main
git -C "$WC" cat-file -e "$AUTH^{commit}"

git -C "$WC" worktree add --detach "$WT" "$AUTH"

test "$(git -C "$WT" rev-parse HEAD)" = "$AUTH"
test -z "$(git -C "$WT" status --porcelain=v1 --untracked-files=normal)"

bash "$WT/plugins/workspace-shell/install/upgrade_multirepo_padataset_v1.sh" \
  "$AUTH" \
  "$WC_EXEC" \
  "$PAD"
```

The script performs the bounded root-owned transaction itself through `sudo`; do not run the entire wrapper as root.

---

## Required success evidence

The transaction must ultimately emit the relevant success markers, including:

- `DURABLE_TASK_BINDINGS=PASS`
- `RUNTIME_NODE_DEPENDENCIES=PASS`
- `LOCAL_MCP_READY=PASS`
- `LOCAL_MCP_DISCOVERY=PASS`
- `LOCAL_TASK_AUTHORITY=PASS`
- `WORKSPACE_CONTROL_AUTHORITY_SNAPSHOT=<AUTH>`
- `PADataset_EXECUTION_SNAPSHOT=<PAD>`
- `WORKSPACE_SHELL_MULTIREPO_UPGRADE=PASS`

During service restart, an early probe may briefly print a message such as:

`curl: (7) Failed to connect to 127.0.0.1 port 8797 ... Connection refused`

That transient startup refusal is not by itself a failed transaction. The script has a bounded readiness loop. Treat the recovery as successful only if the later PASS markers are emitted and the command exits successfully.

---

## Independent post-refresh verification

After the script completes, verify Workspace Shell through the MCP surface itself.

Required check:

`workspace_shell_inspect(task_id="workspace-shell-multirepo-research-v1", target="PADataset", operation="git_head", expected_sha="<PAD>")`

Acceptance requires:

- tool result `ok: true`;
- stdout contains the exact PADataset SHA;
- `source_dirty: false`;
- cleanup status `EMPTY`;
- exit code 0.

Do not claim the band-aid is live from script output alone if the MCP verification has not passed.

---

## Verified incident example — 2026-12-03

A temporary authority sync was validated for:

- Workspace Control merged authority:
  `2f4ae0ca16c1f7a097f5995e8813526a9c2acad6`
- Workspace Control execution snapshot:
  `70bb62215d698044d0304b13dec27f3835e2a963`
- PADataset execution snapshot:
  `f532994d4cd6d0192230dbf474a82594e8f9c8ba`

The operator transaction emitted:

- `LOCAL_MCP_READY=PASS`
- `LOCAL_MCP_DISCOVERY=PASS`
- `LOCAL_TASK_AUTHORITY=PASS`
- `WORKSPACE_SHELL_MULTIREPO_UPGRADE=PASS`

Independent MCP verification then returned exact PADataset HEAD:

`f532994d4cd6d0192230dbf474a82594e8f9c8ba`

with:

- `source_dirty=false`
- cleanup status `EMPTY`
- receipt `job-e87d60c3-2738-4271-bd97-ec4c175274e3`

---

## Assistant/operator behavior while the permanent fix is absent

When a user reports this exact failure mode and asks to begin work immediately:

1. verify Workspace Shell runtime health;
2. verify the desired current PADataset SHA;
3. inspect the Workspace Shell and owning research task checkpoints;
4. if the checkpoints lag, prepare the smallest state-only authority-sync change;
5. validate and merge it;
6. give the user a fully populated version of the operator script above;
7. after the user runs it, independently verify the exact PADataset SHA through Workspace Shell;
8. continue the user's actual work immediately.

Do not ask the user to manually construct SHAs or rewrite task JSON when connected GitHub tools can do that work directly.

Do not normalize this manual procedure as permanent architecture. Once automatic durable task/SHA projection is implemented and verified, prefer that mechanism and mark this procedure as legacy/emergency-only.
