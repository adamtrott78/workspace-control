"""Initialize the one-action Dec-1 Instant v0 acceptance state."""
from __future__ import annotations

import os

from .adapters.postgres import PostgresEventLedger, PostgresStateStore
from .adapters.system import NoopTelemetry, SystemClock
from .application import (
    PersistentExecutorSessionBroker,
    RuntimeCoordinator,
    openai_chat_instant_current_profile,
)
from .domain import (
    DomainKernel,
    ExecutionRequirement,
    InvocationMode,
    PrivacyClass,
    SchedulerDispatchSpec,
    SchedulerOperatorSpec,
    SchedulerPacketSpec,
    SessionMode,
)
from .ports import StateNotInitialized


STATE_KEY = "dec1-instant-v0"
PROCESS_ID = "instant-v0-smoke"
DISPATCH_ID = "instant-v0-smoke-dispatch"
ACTION_ID = "action:instant-v0-smoke"
SLOT_ID = "instant-v0-worker-slot"
CANDIDATE_REPOSITORY = "adamtrott78/workspace-control"
CANDIDATE_REF = "refs/heads/worker-result-candidates-v1"
CANDIDATE_PATH = "worker-results/candidates/instant-v0-smoke.json"
VALIDATOR_ID = "validator:instant-v0-packet-echo-v1"


def _runtime(dsn: str) -> RuntimeCoordinator:
    return RuntimeCoordinator(
        state_store=PostgresStateStore(
            dsn,
            state_key=STATE_KEY,
        ),
        event_ledger=PostgresEventLedger(
            dsn,
            state_key=STATE_KEY,
        ),
        telemetry=NoopTelemetry(),
        clock=SystemClock(),
    )


def _requirement() -> ExecutionRequirement:
    return ExecutionRequirement(
        required_capabilities=frozenset({"reasoning.bounded"}),
        allowed_invocation_modes=frozenset(
            {InvocationMode.HUMAN_ASSISTED}
        ),
        allowed_session_modes=frozenset(
            {SessionMode.PERSISTENT_CHAT}
        ),
        privacy_class=PrivacyClass.INTERNAL,
        require_human_launch=True,
    )


def smoke_spec() -> SchedulerDispatchSpec:
    objective = """@GitHub
Execute exactly one Dec-1 Instant v0 acceptance result.

Use the durable RESULT_PUBLICATION contract in this packet. Publish exactly one JSON candidate to its exact GitHub target and no other repository path.

Candidate fields:
- copy publication_id, action_id, action_generation, process_generation, worker_slot_id, and session_generation exactly from RESULT_PUBLICATION;
- process_id must be instant-v0-smoke;
- executor_id must equal the packet executor_id header;
- packet_sha256 must equal the packet_sha256 header;
- kind must be RESULT;
- observed_at must be a current UTC timestamp;
- result_payload_ref must be semantic-packet://instant-v0-smoke/0/<packet_sha256>;
- result_payload_sha256 must equal <packet_sha256>;
- evidence_refs must be ["instant-v0-smoke"].

Do not add source_ref or source_sha256; immutable intake binds those. Do not modify task state, authority, policies, runtime state, or any path other than the exact candidate target. After the GitHub write succeeds, stop."""
    return SchedulerDispatchSpec(
        dispatch_id=DISPATCH_ID,
        process_id=PROCESS_ID,
        process_generation=0,
        requirement_id="requirement:instant-v0-smoke",
        requirement=_requirement(),
        packet=SchedulerPacketSpec(
            source_checkpoint=(
                "workspace-dec1-minimum-instant-v0-runtime-activation"
            ),
            objective=objective,
            constraints=(
                "candidate-only publication",
                "no authority mutation",
                "no paid API fallback",
                "no automatic retry",
            ),
            evidence_refs=(
                "activation:AUTHORIZE_DEC1_INSTANT_V0_LIVE_ACTIVATION",
            ),
            authority_refs=(
                "operator-authorization:dec1-instant-v0-live",
            ),
            allowed_actions=(
                "publish-exact-worker-result-candidate",
            ),
            validator_contract=VALIDATOR_ID,
            output_schema="WORKER_RESULT_V1",
            next_safe_boundary=(
                "publish the exact candidate and stop"
            ),
        ),
        operator=SchedulerOperatorSpec(
            task_id=(
                "workspace-dec1-minimum-instant-v0-runtime-activation"
            ),
            action_id=ACTION_ID,
            action_generation=0,
            worker_slot_id=SLOT_ID,
            session_generation=0,
            priority_rank=0,
            queue_sequence=1,
            created_at="2026-12-01T00:00:00Z",
            candidate_repository=CANDIDATE_REPOSITORY,
            candidate_ref=CANDIDATE_REF,
            candidate_path=CANDIDATE_PATH,
        ),
    )


def initialize_smoke(dsn: str) -> RuntimeCoordinator:
    if not dsn:
        raise ValueError("semantic_execution_postgres_dsn_required")
    runtime = _runtime(dsn)
    try:
        snapshot = runtime.snapshot()
    except StateNotInitialized:
        runtime.initialize(
            DomainKernel.create_graph(
                [DomainKernel.create_process(PROCESS_ID)]
            )
        )
        snapshot = runtime.snapshot()

    process = snapshot.graph.processes.get(PROCESS_ID)
    if process is None:
        raise RuntimeError("instant_v0_state_key_not_dedicated")
    if process.generation != 0:
        raise RuntimeError(
            "instant_v0_smoke_generation_not_zero"
        )

    profile = openai_chat_instant_current_profile()
    PersistentExecutorSessionBroker(runtime).ensure_session(
        profile=profile,
        slot_id=SLOT_ID,
        session_id="instant-v0-chat-0",
    )

    spec = smoke_spec()
    graph = runtime.snapshot().graph
    existing = graph.scheduler_dispatches.get(DISPATCH_ID)
    if existing is None:
        runtime.register_scheduler_dispatch(spec)
    elif existing != spec:
        raise RuntimeError("instant_v0_smoke_dispatch_conflict")

    print(f"INSTANT_V0_STATE_KEY={STATE_KEY}")
    print(f"INSTANT_V0_PROCESS_ID={PROCESS_ID}")
    print(f"INSTANT_V0_DISPATCH_ID={DISPATCH_ID}")
    print("INSTANT_V0_SMOKE_INITIALIZED=PASS")
    return runtime


def main() -> int:
    state_key = os.environ.get(
        "SEMANTIC_EXECUTION_STATE_KEY",
        STATE_KEY,
    )
    if state_key != STATE_KEY:
        raise RuntimeError(
            "instant_v0_smoke_state_key_mismatch:"
            f"{state_key}"
        )
    dsn = os.environ.get("SEMANTIC_EXECUTION_POSTGRES_DSN", "")
    initialize_smoke(dsn)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
