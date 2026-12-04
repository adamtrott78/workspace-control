# Workspace Shell generic trusted repository onboarding v1

- Task ID: `workspace-shell-trusted-repository-onboarding-v1`
- Status: IN_PROGRESS
- Current stage: `design_and_implementation`
- Workspace Control baseline: `be243f6b383ac573a6ae9448d3334b8b06489123`
- research-engine acceptance checkpoint: `1031861c03b2af8cff5cf72939bbbc83a95e65a4`

## Goal

Replace the hard-coded two-repository Workspace Shell admission/materialization model with a root-owned reviewed trusted-repository registry. Onboard `research-engine` as the first new production target without widening helper, credential, network, shell, or privileged authority.

## Security contract

- Task capsules name a target and exact SHA but cannot define Git URLs, transports, profiles, or repository identities.
- Only targets present in the installed root-owned trusted repository registry may be materialized.
- `research-engine` initially receives only `git-read`, `pytest-bounded`, `candidate-pytest`, `file-list`, `file-read`, and `file-hash`.
- Exact task checkpoint equality remains mandatory for normal execution.
- Candidate execution remains evidence-only and profile-bound.
- Worker network and credentials remain denied.

## Repositories

- `workspace-control`: mutate only within the task's declared infrastructure scope.
- `research-engine@1031861c03b2af8cff5cf72939bbbc83a95e65a4`: read-only acceptance target.

## Next safe action

Implement registry-driven frontend, launcher, and materializer policy; add regression coverage and the canonical onboarding procedure. Do not merge or deploy before exact-head validation and fresh independent authority-sensitive review.

## Remaining work

- Implement trusted repository registry consumption.
- Add research-engine least-privilege registration.
- Add tests and onboarding procedure.
- Validate exact PR head.
- Obtain independent authority-sensitive review.
- Merge/deploy exact reviewed implementation.
- Run fresh-chat research-engine acceptance.
