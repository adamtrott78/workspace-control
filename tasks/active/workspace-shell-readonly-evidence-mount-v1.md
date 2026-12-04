<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Authoritative capsule: `tasks/active/workspace-shell-readonly-evidence-mount-v1.json`.

If this view disagrees with the JSON capsule or exact verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: `workspace-shell-readonly-evidence-mount-v1`
- Status: `IN_PROGRESS`
- Current stage: `independent_review_and_live_acceptance`
- PR #776 reviewed head: `c5876707c6dbc396b8a8df5b5f0f3d488f7de406`
- Independent disposition: `NO_BLOCKING_FINDING`, comment `7425267456`
- Merged repair source: `951f7ff4490c626916107cfa2f72dae9590d0550`
- Hosted validation: run `47432206523`, job `145388114771` — SUCCESS

## What is already finished

The implementation and independent-review gate are complete. Do **not** re-review, redesign, or recreate PR #776.

The merged repair preserves the reviewed head as the merge commit's second parent and retains the reviewed authority boundaries.

## Immediate next safe action

Deploy the reviewed Workspace Shell launcher behavior from merged source `951f7ff4490c626916107cfa2f72dae9590d0550` to the live Lambda through the legitimate operator/runtime update path.

Then prove all of the following live:

1. read-only `file-list` can enumerate `PADataset/local_artifacts/publication_exemplars`;
2. a known rendered-page subtree can be enumerated without `EVIDENCE_MOUNTPOINT_MISSING`;
3. read-only `file-read` works on bounded exemplar evidence;
4. read-only `file-hash` works on bounded exemplar evidence;
5. exact candidate/source and read-only isolation remain intact.

After those pass, record the live receipts/evidence, mark this task COMPLETE, and immediately resume `padataset-public-reproducibility-release-v1`.

## Fresh-chat recovery contract

A new chat must **not** assume that Workspace Shell or the Workspace Control front door is healthy just because the code is merged.

Start by reading the current GitHub capsule.

If Workspace Shell returns `TASK_SHA_MISMATCH`, do not weaken the gate and do not manually chase current `main`. Retry using the returned `authorized_checkpoint_sha`. For this handoff, the task's exact merged repair checkpoint is:

`951f7ff4490c626916107cfa2f72dae9590d0550`

If Workspace Control/front-door returns `TASK_NOT_FOUND`, do not infer that the durable task disappeared. GitHub is the recovery source of truth: read the capsule directly and continue with the exact task ID/checkpoint through the available connector surfaces.

A chat transition never creates authority to update a SHA, widen a path, or expose arbitrary host files.

## Publication-task continuation

This infrastructure work exists only to unblock the actual research-release task. Once live evidence access is accepted, switch immediately to:

`tasks/active/padataset-public-reproducibility-release-v1.json`

That task owns the cleaned public-facing DQNGuard/PADataset GitHub/reproducibility/dataset-release surface for the journal article.
