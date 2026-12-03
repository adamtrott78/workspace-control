# Workspace Shell workspace-control snapshot refresh v1

## Problem

Workspace Shell separates the root-owned task-authority snapshot at
`/etc/workspace-shell/authority` from the root-owned executable
workspace-control snapshot at `/srv/workspace-shell/workspace-control`.
Both are immutable between operator refreshes. Without a bounded refresh,
new tasks can return `TASK_NOT_FOUND` and existing tasks can bind a source
SHA absent from the installed execution snapshot.

## Transaction model

Use:

```bash
bash plugins/workspace-shell/install/refresh_workspace_control_snapshots_v1.sh \
  <authority-sha> \
  <workspace-control-execution-sha> \
  <task-id> [task-id ...]
```

The command is launched by the normal operator user and relaunches through the
root transaction runner before reading live prestate or creating a backup. The
root runner creates/verifies the fixed root-owned lock at
`/var/lib/workspace-shell/workspace-control-snapshot-refresh.lock`, acquires
nonblocking exclusive `flock`, and passes that already-locked open file
description into the operator child.

The child does not trust the environment flag alone. It proves lock ownership
by reapplying `LOCK_EX|LOCK_NB` to the inherited descriptor itself. That is
idempotent only for the same locked open file description; an independently
opened same-inode descriptor fails when another transaction owns the lock.
The child then opens a second contender descriptor and requires that contender
to be blocked. Regression tests exercise both the legitimate inherited-FD case
and the attack case where a second transaction passes an independently opened
descriptor for the same inode.

The child inherits the locked descriptor, so parent death does not release the
host lock while the child can still mutate, commit, clean up, or roll back.

## Task/source binding

The operator checkout must be clean and exactly at `<authority-sha>`.
Every requested task must be `IN_PROGRESS`, have exactly one
`workspace-control` repository binding, and bind that repository to the
requested execution SHA. All tasks in one refresh therefore share one exact
workspace-control execution snapshot.

## Collision-proof transaction identity

After ownership of the host lock is established, the refresh creates a
root-owned randomized transaction directory with `tempfile.mkdtemp` under
`/var/lib/workspace-shell/upgrades/`. The backup is private to that
transaction. The final receipt name uses the same collision-resistant
transaction ID and is never overwritten.

## Recoverable receipt publication

Receipt publication is a recoverable commit protocol:

1. write the receipt to a hidden per-transaction staging name with
   `O_CREAT|O_EXCL|O_NOFOLLOW`;
2. fsync staged content;
3. fsync the receipt directory so the staging object is durable;
4. atomically publish the final name with an exclusive hard link;
5. fsync the receipt directory again; only this barrier establishes durable
   commit;
6. remove the hidden staging name as best-effort cleanup.

A readable final pathname is **not** by itself a commit. If the publisher
errors or the shell receives a signal after final-link creation, recovery
reopens and validates the exact transaction receipt, fsyncs the receipt inode,
and fsyncs the parent directory before returning `COMMITTED`.

Recovery has exactly three outcomes:

- `COMMITTED`: durability was established; rollback is suppressed.
- `NOT_COMMITTED`: no final receipt was published; rollback is safe.
- `UNRESOLVED`: a final receipt exists but durability/identity cannot be
  established. The transaction reports an explicit unresolved state and does
  **not** roll back, preventing a possibly committed publication from being
  paired with stale restored snapshots.

Fault-injection regression tests cover final-directory fsync failure,
interruption immediately after atomic publication, and interruption after
durable staging but before publication.

## Mutation scope

The refresh changes only:

- `/etc/workspace-shell/authority`
- `/srv/workspace-shell/workspace-control`

It does not modify runtime/plugin code, helper registry, operator trust stores,
PADataset/scientific state, or boot enablement. The four Workspace Shell
services are stopped only for the snapshot swap and restarted before local
acceptance.

## Acceptance and rollback

Every requested task must pass the local mTLS `workspace_shell_inspect` /
`git_head` call against the exact requested execution SHA. Rollback, when
allowed, finishes while the same host-wide lock remains owned.

The regression harness covers host-wide exclusion, stale-rollback prevention,
actual inherited-lock ownership verification, same-inode bypass rejection,
collision-proof transaction IDs, no-overwrite receipts, and receipt durability
recovery.

## Related temporary PADataset recovery

When the immediate failure is specifically that a healthy Workspace Shell rejects the current PADataset SHA because the durable task checkpoints and live multirepo snapshot lag the paper/research branch, use:

`procedures/workspace_shell_temporary_padataset_authority_sync.md`

That procedure first aligns durable task authority, then uses the existing multirepo upgrade transaction. It is intentionally temporary and should be retired once automatic durable task/SHA projection is live and verified.

## Security boundary

This remains an operator-side synchronization primitive. It does not create or
change task authority, enable privileged helpers, alter trusted issuers, or
give ChatGPT/MCP root-signing capability.
