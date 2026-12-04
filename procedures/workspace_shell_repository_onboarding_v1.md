# Workspace Shell repository onboarding v1

This procedure is the canonical path for making a repository a first-class
Workspace Control + Workspace Shell execution target.

It applies only to repositories intentionally managed by durable Workspace
Control task capsules. A repository is **not** onboarded merely because the
GitHub account can access it.

## Security model

Workspace Control provides **task authority**:

- task ID;
- target repository name;
- exact repository checkpoint SHA;
- task state and mutation scope.

Workspace Shell provides **execution policy**:

- whether the target name is registered at all;
- the fixed GitHub repository identity and clone URL;
- transport;
- the bounded profiles permitted for that target.

The root-owned installed registry is:

`/etc/workspace-shell/trusted-repositories.v1.json`

and its reviewed source is:

`plugins/workspace-shell/config/trusted-repositories.v1.json`

A task capsule cannot introduce a Git URL, transport, profile, credential, or
new repository identity. Workspace Shell must fail closed when a task names a
repository absent from the installed registry.

## Current production repository classes

Fully supported:

- `workspace-control`
- `PADataset`
- `research-engine`

Legacy WC-managed course repositories are not automatically onboarded:

- `MTH602-AdamTrott`
- `EAS501-AdamTrott`
- `CIS560-AdamTrott`

Repositories with no durable Workspace Control task binding are outside this
procedure until explicitly adopted into Workspace Control.

## Onboarding a new repository

1. **Establish WC ownership intentionally.**
   Create or update a durable `IN_PROGRESS` Workspace Control task capsule
   containing the repository name and a full exact checkpoint SHA. Do not use a
   moving branch head as execution authority.

2. **Add one reviewed registry entry.**
   Add the target to
   `plugins/workspace-shell/config/trusted-repositories.v1.json` with:
   - fixed `owner/repository` identity;
   - fixed transport;
   - clone URL exactly derived from that identity;
   - the minimum required profile set.

3. **Choose profiles by capability, not importance.**
   Start with read-only `git-read` / `file-list` / `file-read` /
   `file-hash`. Add `pytest-bounded` or `candidate-pytest` only when the
   repository needs test execution. Do not grant `research-bounded`,
   `validation-bounded`, privileged helpers, network, credentials, shell, or
   PTY merely because the repository is important.

4. **Add regression coverage.**
   Prove:
   - the registered repository is accepted only under its allowed profiles;
   - an unregistered target fails closed;
   - a disallowed profile fails closed;
   - repository identity/URL mismatch fails closed in the root materializer;
   - existing registered repositories retain their previous behavior.

5. **Validate the exact implementation head.**
   Workspace Control Validation must run against the exact PR head, not a
   synthetic merge commit.

6. **Require fresh independent authority-sensitive review.**
   Do not merge or deploy the onboarding change before a fresh review returns
   `NO_BLOCKING_FINDING`.

7. **Deploy the exact reviewed runtime and registry together.**
   Registry-aware frontend, launcher, materializer, service units, and installed
   registry must come from the exact reviewed source. Preserve rollback copies.
   A GitHub merge alone is not a live deployment.

8. **Refresh the existing private ChatGPT app tools when the MCP schema changed.**
   Preserve app identity and use **Refresh tools** only after the live MCP
   frontend/tunnel are healthy.

## Required fresh-chat acceptance

Run these from new conversations that do not rely on prior chat state.

### A. current-main dynamic admission

Read the task capsule from current `workspace-control/main`, then call
Workspace Shell for the registered repository at the exact checkpoint recorded
in that capsule.

PASS requires exact SHA success and `source_dirty=false` without refreshing
the old static authority snapshot.

### B. wrong-SHA recovery

Call the same task with a different SHA.

PASS requires fail-closed `TASK_SHA_MISMATCH` exposing
`authorized_checkpoint_sha=<exact durable checkpoint>`, followed by a
successful retry with that exact SHA and `source_dirty=false`.

### C. profile isolation

Attempt a profile not listed in the repository registry entry.

PASS requires `TARGET_PROFILE_DENIED`.

### D. task-target isolation

Use a task capsule that does not contain the repository and request that target.

PASS requires `TASK_TARGET_DENIED`. Do not modify the task to make the call
succeed.

### E. unregistered repository isolation

Request a repository name that may exist on GitHub but is not in the installed
trusted registry.

PASS requires `TARGET_NOT_AUTHORIZED` or `SOURCE_UNCONFIGURED` before any
untrusted repository is materialized.

### F. exact source identity

For a successful call, record the receipt and verify:

- returned HEAD equals the durable task checkpoint;
- `source_dirty=false`;
- the receipt identifies the expected task;
- the materialized repository identity equals the registry entry.

## research-engine v1 contract

`research-engine` is the first repository onboarded through this generic
mechanism.

Initial allowed profiles are deliberately limited to:

- `git-read`
- `pytest-bounded`
- `candidate-pytest`
- `file-list`
- `file-read`
- `file-hash`

It does **not** receive `research-bounded` or `validation-bounded` in v1.
If later work genuinely requires another capability, extend the profile contract
as a separately reviewed authority-sensitive change.

## Invariant

Repository onboarding is a reviewed policy change, not an ad hoc runtime edit.
The durable task exact SHA and the root-owned repository registry must both
authorize the request. Neither one substitutes for the other.
