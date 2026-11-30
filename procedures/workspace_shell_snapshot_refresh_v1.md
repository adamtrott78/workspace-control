# Workspace Shell workspace-control snapshot refresh v1

## Problem

Workspace Shell intentionally separates:

- the root-owned task-authority snapshot at `/etc/workspace-shell/authority`; and
- the root-owned executable workspace-control snapshot at `/srv/workspace-shell/workspace-control`.

Both are immutable between operator refreshes. That preserves provenance, but it also means a newly-created durable task can return `TASK_NOT_FOUND`, and a task whose exact repository checkpoint differs from the installed execution snapshot can return `SOURCE_SHA_MISMATCH`.

The old multirepo upgrade path could refresh these snapshots, but it was coupled to PADataset/runtime migration and was too broad for routine workspace-control task turnover.

## Supported refresh

Use:

```bash
bash plugins/workspace-shell/install/refresh_workspace_control_snapshots_v1.sh \
  <authority-sha> \
  <workspace-control-execution-sha> \
  <task-id> [task-id ...]
```

The operator checkout must be clean and exactly at `<authority-sha>`. The requested execution commit must already exist in that checkout.

Every requested task must:

- exist at `tasks/active/<task-id>.json`;
- be `IN_PROGRESS`;
- contain exactly one `workspace-control` repository binding; and
- bind that repository to the requested execution SHA.

All requested tasks therefore share one exact workspace-control execution snapshot. The current Workspace Shell launcher still has one execution snapshot per target repository; this command does not pretend otherwise.

## Mutation scope

The refresh changes only:

- `/etc/workspace-shell/authority`
- `/srv/workspace-shell/workspace-control`

It does **not** modify:

- Workspace Shell runtime/plugin code;
- helper registry;
- operator trusted issuers or revocations;
- PADataset or scientific state;
- boot enablement.

The four Workspace Shell services are stopped only for the atomic snapshot swap, then restarted. A pre-refresh backup is retained under `/var/lib/workspace-shell/upgrades/`.

## Acceptance

After the swap, the script calls the local mTLS Workspace Shell endpoint for every requested task using:

- tool: `workspace_shell_inspect`
- target: `workspace-control`
- operation: `git_head`
- expected SHA: the exact requested execution SHA

The refresh is accepted only if each task passes both the authority gate and the execution-source SHA gate. Any failure before commit triggers rollback to the previous snapshots.

A root-owned 0600 receipt is written under `/var/lib/workspace-shell/commissioning/`.

## Security boundary

This is an operator-side synchronization primitive, not an execution-authority minting primitive. It does not create tasks, alter task contents, enable privileged helpers, or make ChatGPT/MCP capable of signing root approvals.

Future work may expose this exact operation through a separately reviewed operator-signed helper, but that requires an explicit authority design and must not be smuggled into this refresh.
