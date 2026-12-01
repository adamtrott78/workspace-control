# Workspace Control front-door MCP v1

Private, bounded MCP surface for the persistent ChatGPT Instant Workspace Control front door.

## Tool surface

- `workspace_control_query_status`
- `workspace_control_submit_task`
- `workspace_control_provide_decision`
- `workspace_control_cancel_request`

Write tools accept host-provided ChatGPT `_meta["openai/session"]` only after the
local tunnel-to-MCP transport hop has authenticated with a service secret that
is unavailable to ordinary local processes. Candidates are always
`authorization_state=UNDECIDED`. ChatGPT conversation text and MCP calls do
not create execution authority.

## Local transport trust boundary

The MCP HTTP listener remains loopback-only, but loopback is not itself an
authentication boundary. Persistent installation therefore creates separate
`wc-frontdoor-mcp` and `wc-frontdoor-tunnel` service identities plus a
root-owned shared hop secret. `tunnel-client` injects that secret through its
supported MCP static-header mechanism using a `file:` reference. The MCP
server rejects every `/mcp` request that lacks the matching secret before it
examines request metadata.

The health endpoint is intentionally unauthenticated and contains no sensitive
state.

## Persistence boundary and recovery

The canonical commit point is the durable host outbox under
`WORKSPACE_CONTROL_FRONTDOOR_STATE` (persistent default
`/var/lib/workspace-control-frontdoor/outbox`). Before the first record in a
lane can commit, the service replays the directory durability chain even for
already-visible directories: each managed directory is fsynced and then its
parent is fsynced before a record may commit. This makes retry and EEXIST paths
safe after interruption between mkdir and parent fsync. Persistent installation
also fsyncs the service-state parent through `/var/lib` on first install.
Canonical records are then written with same-directory temp files, file fsync,
atomic rename, and lane-directory fsync.

The Workspace Control candidate under
`<WORKSPACE_CONTROL_ROOT>/tasks/intake/` is a deterministic mirror of the
canonical outbox record. Startup and subsequent writes reconcile any committed
outbox record whose mirror is missing. A failure between the two locations
therefore leaves a recoverable canonical record rather than an ambiguous split
commit.

The MCP process has no generic Git, shell, task-execution, or authority-minting
surface. The candidate remains `UNDECIDED`; a separate Workspace Control
promotion/policy step must decide whether and how it affects authoritative task
state.

## Dependency and runtime binding

Production installation is built from the committed `package-lock.json` with
`npm ci --ignore-scripts --omit=dev` in a clean staging directory. The
installer never copies ambient `node_modules` from the operator checkout.

Workspace Control CI installs from the same lockfile and runs `npm test` when
the front-door package changes.

## Service sandbox

Persistent installation runs the MCP and tunnel processes under separate
system users. The MCP service sees the Workspace Control checkout read-only
except `tasks/intake`, and only the outbox is writable under its state root.
The service performs a startup sandbox self-test that requires a write outside
the candidate path to fail while candidate/outbox writes succeed. Tunnel
runtime keys, profile bytes, and the local hop secret are root-owned with
minimum service-group read access.

## Task-state snapshot boundary

The front door intentionally separates **candidate-write state** from **authoritative task-read state**.

- `WORKSPACE_CONTROL_ROOT` remains the candidate-mirror root. The service may write only `tasks/intake` there.
- `WORKSPACE_CONTROL_TASK_STATE_ROOT` is the read-only active-task snapshot used by `workspace_control_query_status` and by task-bound control candidate validation.
- Persistent production uses `/var/lib/workspace-control-frontdoor/task-state/current`, an atomic symlink to an immutable exact-SHA snapshot under `task-state/snapshots/<sha>`.
- Every snapshot contains `SOURCE_SHA` plus a deterministic active-task manifest. The MCP health endpoint exposes the exact active `task_state_sha`.
- A healthy tunnel/runtime does **not** prove task freshness. Production acceptance must verify the expected task-state SHA explicitly.

Refresh the task-state snapshot only from a clean checkout at the exact intended commit:

```bash
bash plugins/workspace-control-frontdoor-mcp/install/refresh_task_state_snapshot_v1.sh \
  /path/to/exact/workspace-control-checkout \
  <expected-40-char-sha>
```

The operator validates every tracked active task capsule before activation, creates/reuses an immutable root-owned snapshot, atomically switches `current`, verifies the MCP service can read it, verifies live `/healthz` reports the expected SHA, and rolls the pointer back on failed live verification. It never replaces or weakens `tasks/intake` or the canonical outbox.

The repository currently contains a small reviewed set of legacy active capsules that predate the current validator. Those are not ignored generically. `install/known_invalid_active_task_capsules.v1.json` binds each grandfathered path to its exact blob SHA at baseline `f65cb5dd12270ce77591e4df6b49ea9db64e5cf5`. A repaired/removed legacy capsule is allowed; any new invalid capsule or any changed legacy-invalid blob fails the refresh.

This task-state root is a distinct provenance identity. Do not infer it from GitHub main, the installed MCP application bytes, Workspace Shell authority state, or any unrelated checkout.

## Development

```bash
export PATH=/opt/workspace-shell/node/bin:$PATH
npm ci --ignore-scripts
npm test
```

## Persistent host install

After local tests and tunnel commissioning are green:

```bash
./install/install_persistent.sh
```

This installs/enables but does not start the two systemd units. Stop the
temporary foreground Node/tunnel processes, start the units, then run:

```bash
./install/verify_persistent.sh
```
