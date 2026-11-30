# Workspace Shell workspace-control snapshot refresh v1

## Problem

Workspace Shell separates the root-owned task-authority snapshot at
`/etc/workspace-shell/authority` from the root-owned executable
workspace-control snapshot at `/srv/workspace-shell/workspace-control`.
Both are immutable between operator refreshes. Without a bounded refresh,
new tasks can return `TASK_NOT_FOUND` and existing tasks can bind a source
SHA that is absent from the installed execution snapshot.

## Transaction model

Use:

```bash
bash plugins/workspace-shell/install/refresh_workspace_control_snapshots_v1.sh \
  <authority-sha> \
  <workspace-control-execution-sha> \
  <task-id> [task-id ...]
```

The command must be launched by the normal operator user. Before any live
prestate SHA is read or any backup is created, it relaunches through the
root transaction runner in
`workspace_shell_snapshot_refresh_txn.py`. The root parent:

1. creates/verifies the fixed root-owned host lock at
   `/var/lib/workspace-shell/workspace-control-snapshot-refresh.lock`;
2. acquires a nonblocking exclusive `flock`;
3. keeps that lock in the root parent for the full child lifetime; and
4. drops the child back to the original operator UID/GID.

The child verifies that a different process still holds the lock. A caller
cannot bypass serialization merely by setting the lock-held environment flag.

Only one refresh can therefore enter live prestate read, backup, service
stop/swap, local acceptance, receipt commit, cleanup, or rollback at a time.
Rollback finishes before the root lock is released, so a stale rollback cannot
clobber a later committed refresh.

## Task/source binding

The operator checkout must be clean and exactly at `<authority-sha>`.
Every requested task must be `IN_PROGRESS`, have exactly one
`workspace-control` repository binding, and bind that repository to the
requested execution SHA.

The launcher still has one workspace-control execution snapshot, so every task
in one refresh must agree on that exact execution SHA.

## Collision-proof transaction identity

After acquiring the host lock, the refresh creates a root-owned randomized
transaction directory with `tempfile.mkdtemp` under
`/var/lib/workspace-shell/upgrades/`. Its basename is the transaction ID.

The backup is stored inside that unique directory. The receipt is named from
the same transaction ID under `/var/lib/workspace-shell/commissioning/` and
is committed with `O_CREAT|O_EXCL|O_NOFOLLOW`, followed by file and directory
`fsync`. Existing receipts are never overwritten. The receipt itself is the durable commit point: if an EXIT trap runs after the exclusive fsynced receipt commit but before the shell sets its in-memory committed flag, the trap verifies that the receipt belongs to the current transaction and suppresses rollback.

## Mutation scope

The refresh changes only:

- `/etc/workspace-shell/authority`
- `/srv/workspace-shell/workspace-control`

It does not modify runtime/plugin code, helper registry, operator trust stores,
PADataset/scientific state, or boot enablement.

The four Workspace Shell services are stopped only for the atomic snapshot
swap and restarted before acceptance.

## Acceptance and rollback

After the swap, every requested task must pass the local mTLS
`workspace_shell_inspect` / `git_head` call against the exact requested
execution SHA. Any failure before receipt commit rolls back to the transaction's
private backup while the host-wide lock is still held.

The regression harness covers:

- a second concurrent refresh being denied entry to the mutation window;
- rollback completing before the lock is released, preventing stale rollback
  from overwriting a later transaction;
- unique transaction IDs even for immediate same-time allocations; and
- exclusive, non-overwriting receipt commit.

## Security boundary

This remains an operator-side synchronization primitive. It does not create or
change task authority, enable privileged helpers, alter trusted issuers, or
give ChatGPT/MCP a root-signing capability.
