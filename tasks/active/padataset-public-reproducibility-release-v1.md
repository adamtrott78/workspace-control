<!-- workspace-control:derived-task-handoff -->
# Workspace Control Task Handoff

Authoritative capsule: `tasks/active/padataset-public-reproducibility-release-v1.json`

If this view disagrees with the JSON capsule or exact verified GitHub/runtime evidence, trust the capsule plus verified evidence.

## Task

- ID: `padataset-public-reproducibility-release-v1`
- Status: `IN_PROGRESS`
- Current stage: `dataset_release_and_kaggle_staging`
- Schema: v2

## Exact current PADataset checkpoint

- Branch: `padataset-public-reproducibility-release-v1`
- Scientific baseline: `ff8446b43bfa8a550845a9e3be24f9d2287a1a82`
- Release checkpoint: `5835e7e01c10b3bbe60aadfae842d068f497e9a3`

Do not reset/rewrite this branch and do not work on the manuscript branch.

## Completed

### Public inventory / architecture

- `docs/public_release/INVENTORY.md`
- `docs/public_release/RELEASE_ARCHITECTURE.md`
- `docs/public_release/SECURITY_AND_PORTABILITY_AUDIT.md`

Decision: curated release-oriented surface inside PADataset plus explicit allowlist packaging; no new repository by default.

### Public docs / hygiene

Public-first root README and release documentation committed at `cbe1b3d0475e594486efe63b28499d01243c3633`. The old operations README is preserved under `docs/archive/`. Reviewed public entry documents had no broken local links and no reviewed internal/local-path strings.

### Paper reproducibility

Checkpoint: `5835e7e01c10b3bbe60aadfae842d068f497e9a3`.

GitHub Actions run `47014712174`: **SUCCESS**.

Evidence:

- `FROZEN_BINDINGS=PASS count=16`
- `REPRODUCTION=PASS outputs=42`
- `PUBLIC_REPRO_MANIFEST=PASS 42`
- artifact `15675939552` (`dqnguard-public-repro-smoke`)

The wrapper reproduces frozen paper assets in a temporary minimal tree and writes a SHA-256 manifest; it does not train models.

## Active stage

Complete dataset/Kaggle staging without publishing:

- formal public manifest/schema contract;
- payload inventory/checksum tooling;
- Kaggle metadata/package validation;
- explicit unresolved licensing/rights state;
- portable public loader/setup contract.

The Git repository does not contain the full RF payload. Do not fabricate payload identities. If the selected large-data surface is not accessible through authorized tools, finish deterministic tooling and record payload enumeration/checksum execution as an access gate.

## Publication gates

Explicit user authorization is still required for:

- final public GitHub release/tag;
- creating a new public repository or changing visibility/name;
- Kaggle upload/publication;
- final license selection where rights have not already been established.

## Workspace Shell

Workspace Shell previously failed closed with `TASK_NOT_FOUND` for this task. Do not bypass that authority gate. Current durable work uses GitHub/GitHub Actions.

## Next safe action

Follow the authoritative capsule. No training, no scientific-result changes, no manuscript composition, no destructive history cleanup, and no external publication.
