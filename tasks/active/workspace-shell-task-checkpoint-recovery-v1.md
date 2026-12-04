# Workspace Shell task checkpoint mismatch recovery v1

## Goal

Make the existing safe TASK_SHA_MISMATCH workaround obvious and machine-readable to fresh ChatGPT sessions.

## Behavior

- Existing exact task checkpoint authority is unchanged.
- A mismatch returns the exact `authorized_checkpoint_sha`.
- The caller retries with that SHA.
- Current `workspace-control/main` is not substituted as execution authority.

## Evidence

Live proof before implementation:

- `dqnguard-archival-recomposition-v1`
- `workspace-control@4ff562913b5fbfccf6a2c61db43a94440ce70367` → PASS, clean
- newer Workspace Control SHA → `TASK_SHA_MISMATCH`
- task-authorized PADataset SHA reached a separate `EVIDENCE_MOUNTPOINT_MISSING`, proving the SHA workaround itself worked.

No authority widening is introduced.
