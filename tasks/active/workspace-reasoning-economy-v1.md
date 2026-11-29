<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Derived human-readable view.

Authoritative capsule: tasks/active/workspace-reasoning-economy-v1.json

If this view disagrees with the JSON capsule or verified Git/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: workspace-reasoning-economy-v1
- Title: Workspace Reasoning Economy / Codex Allowance Calibration v1
- Status: IN_PROGRESS
- Current stage: independent_authority_sensitive_review

## Current Codex repair gate

- Draft PR: #725
- Exact frozen head: `ff462e0884756636aa3bbec77c771d49b91a4ffd`
- Exact-head Validation #672 / run `46304953120`: **SUCCESS**
- Pinned Codex 0.155.1 no-auth `tools=[]` integration: **PASS**
- Repair-validation device logins: **0**
- Repair-validation real model inferences: **0**
- Automated authority-sensitive review request comment: `7261896857`
- Review request digest: `1bbf76d8f99fe27136b74316f04efbbb94bf0a28aaa1a3b08b41c8036fca03d5`

## Next safe action

Fresh independent authority-sensitive review is now the only pre-merge gate. Use automated durable review request comment 7261896857 on PR #725, bound to head ff462e0884756636aa3bbec77c771d49b91a4ffd, base 63064f81a03e7b69fe6ce5ed24993964c7836d81, tree a650119f11f80a0a479ac76285ab7399b9db2177, request digest 1bbf76d8f99fe27136b74316f04efbbb94bf0a28aaa1a3b08b41c8036fca03d5. The fresh reviewer must perform the review itself and post WORKSPACE_CONTROL_REVIEW_DISPOSITION_V1 directly to PR #725. Do not merge, activate v4, request device authorization, or run calibration before an accepted consumed disposition exists.

## Remaining work

- Preserve the already-activated v3 refresh lineage unchanged.
- Create a v4 trusted-workflow refresh candidate whose codex-bootstrap predecessor is 59c93edc9fcc498e2ca2d89f6bce6bf0aac104fc and successor is 5946d3c9b9f703dde61b3dd08cb21ff2e6b1feaf; validation workflow remains unchanged.
- Update only the repository catalog/project/evidence bindings and reconciler lineage needed for that successor; preserve root policy, runner capacity, scientific state, and existing accepted receipts.
- Add fail-closed v4 refresh tests and run exact-head Workspace Control Validation until fully green.
- Obtain a fresh independent authority-sensitive review of the exact final repair head.
- After review, merge and use the designated one-shot reviewed v4 refresh/activation path; do not reuse prior v3 authority.
- Only after trusted workflow v4 postverify passes, issue exactly one final /workspace-codex-calibrate attempt. The no-auth probe must execute and pass before the job requests device authorization.
- Verify exactly one real model action, exact output contract, telemetry, credential cleanup, redacted receipt, and close the task.
