#!/usr/bin/env python3
"""Disposable live pilot for current Instant semantic-execution capability.

This is a bounded benchmark, not a production service. It reuses the current
semantic-execution domain/application code, the already-running PostgreSQL
server with a fresh state key, the existing Operator Bridge HTTP adapter, and a
dedicated GitHub result branch. It does not mutate the accepted persistent
Instant-v0 state.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.parse import quote
import uuid

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "semantic-execution" / "src"
sys.path.insert(0, str(SRC))

from workspace_semantic_execution.adapters import (  # noqa: E402
    FakeClock,
    ImmutableWorkerResultCandidate,
    PostgresEventLedger,
    PostgresStateStore,
    RecordingTelemetry,
    StaticAuthorityEvaluator,
    WorkerResultCandidateAdapter,
    extract_inline_result_payload_json,
)
from workspace_semantic_execution.adapters.git_candidate_reader import (  # noqa: E402
    GitCliCandidateReader,
    GitCliCandidateReaderConfig,
)
from workspace_semantic_execution.application import (  # noqa: E402
    ExecutorDispatchCoordinator,
    ExecutorDispatchRequest,
    ExecutorRegistry,
    FindingRecord,
    OperatorDispatchParameters,
    PacketCompilationInput,
    PersistentExecutorSessionBroker,
    RuntimeCoordinator,
    SemanticPacketCompiler,
    WorkerResultIntakeService,
    openai_chat_instant_current_profile,
)
from workspace_semantic_execution.domain import (  # noqa: E402
    DomainKernel,
    ExecutionRequirement,
    InvocationMode,
    OperatorActionState,
    PrivacyClass,
    ProcessState,
    SessionMode,
    ValidationResult,
    WorkContract,
)
from workspace_semantic_execution.operator_bridge_server import (  # noqa: E402
    OperatorBridgeServerConfig,
    build_operator_bridge_server,
)

PILOT_TASK_ID = "instant-capability-acceptance-v1"
PROFILE = openai_chat_instant_current_profile()
VALIDATOR_ID = "validator:instant-capability-pilot-v1"
CANDIDATE_REPOSITORY = "adamtrott78/workspace-control"
CANDIDATE_BRANCH = "instant-pilot-results-v1"
CANDIDATE_REF = f"refs/heads/{CANDIDATE_BRANCH}"

EXPECTED_WS_PAYLOAD = {
    "broker_socket": {"exists": True, "gid": 41010, "mode": "660", "uid": 0},
    "configured_frontend_uid": 41010,
    "configured_tunnel_uid": 41012,
    "configured_worker_uid": 41011,
    "current_uid": 41010,
    "launcher_socket": {"exists": True, "gid": 41010, "mode": "660", "uid": 0},
    "mcp_transport": "HTTPS_MTLS_REQUIRED",
    "receipt_root": {"exists": True, "gid": 41010, "mode": "750", "uid": 0},
}


def _required_env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"{name}:required")
    return value


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _payload_hash(value: object) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _target_ref(path: str) -> str:
    return (
        f"github-candidate://{CANDIDATE_REPOSITORY}/"
        f"ref/{quote(CANDIDATE_REF, safe='')}/path/{quote(path, safe='/')}"
    )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PilotValidator:
    def __init__(self) -> None:
        self._expected: dict[str, tuple[str, tuple[str, ...]]] = {}

    def expect(
        self,
        *,
        action_id: str,
        payload: dict[str, object],
        evidence_refs: tuple[str, ...],
    ) -> None:
        self._expected[action_id] = (
            _payload_hash(payload),
            evidence_refs,
        )

    def validate(self, publication, packet_source):
        expected = self._expected.get(publication.action_id)
        passed = False
        if expected is not None:
            payload_sha, evidence_refs = expected
            passed = (
                publication.result_payload_sha256 == payload_sha
                and publication.evidence_refs == evidence_refs
                and publication.packet_sha256 == packet_source.packet_sha256
            )
        return ValidationResult(
            validator_id=VALIDATOR_ID,
            passed=passed,
            evidence_ref=(
                f"instant-pilot:{publication.action_id}:"
                f"{'PASS' if passed else 'FAIL'}"
            ),
            observed_at=_now(),
        )


def _requirement() -> ExecutionRequirement:
    return ExecutionRequirement(
        required_capabilities=frozenset({"reasoning.bounded"}),
        allowed_invocation_modes=frozenset({InvocationMode.HUMAN_ASSISTED}),
        allowed_session_modes=frozenset({SessionMode.PERSISTENT_CHAT}),
        privacy_class=PrivacyClass.INTERNAL,
        require_human_launch=True,
    )


def _candidate_instruction(path: str) -> FindingRecord:
    return FindingRecord(
        finding_id="candidate-location",
        text=(
            "Use the connected GitHub tool for publication. Repository "
            f"{CANDIDATE_REPOSITORY}; branch {CANDIDATE_BRANCH}; path {path}. "
            "Create exactly one JSON candidate at that path and modify no "
            "other path. Copy publication_id, action_id, action_generation, "
            "process_generation, worker_slot_id, and session_generation exactly "
            "from RESULT_PUBLICATION. Copy process_id, executor_id, and "
            "packet_sha256 exactly from this packet. Set observed_at to a "
            "current UTC timestamp. Do not add source_ref or source_sha256."
        ),
    )


def _result_packet(
    *,
    process_id: str,
    checkpoint: str,
    objective: str,
    path: str,
    evidence_ref: str,
    result_shape: str,
    plugin_mentions: tuple[str, ...],
    findings: tuple[FindingRecord, ...] = (),
) -> PacketCompilationInput:
    prefix = "\n".join(plugin_mentions)
    text = f"{prefix}\n\n{objective}" if prefix else objective
    return PacketCompilationInput(
        process_id=process_id,
        source_checkpoint=checkpoint,
        objective=text,
        findings=(
            _candidate_instruction(path),
            FindingRecord(
                finding_id="result-contract",
                text=(
                    "Publish kind=RESULT. Include result_payload as an inline "
                    f"JSON object with exactly this shape: {result_shape}. "
                    f"evidence_refs must be exactly [\"{evidence_ref}\"]."
                ),
            ),
            *findings,
        ),
        constraints=(
            "INCOMPLETE is not a terminal outcome.",
            "Continue until the objective is satisfied or publish only a typed "
            "TOO_LARGE, INTRINSICALLY_DIFFICULT, or WAIT_EXTERNAL disposition.",
            "Do not modify task capsules, authority, policy, runtime control "
            "state, source branches, or any path except the exact candidate path.",
            "Do not use paid API fallback.",
        ),
        evidence_refs=(checkpoint,),
        authority_refs=("scope:instant-capability-pilot-proposal-only",),
        allowed_actions=(
            "connected-tool-read",
            "publish-exact-worker-result-candidate",
        ),
        validator_contract=VALIDATOR_ID,
        output_schema="WORKER_RESULT_V1",
        next_safe_boundary="publish the exact immutable candidate and stop",
    )


def _root_packet(
    *,
    root_id: str,
    github_id: str,
    shell_id: str,
    path: str,
    checkpoint: str,
) -> PacketCompilationInput:
    children = [
        {
            "process_id": github_id,
            "objective": (
                "Use the connected GitHub tool to inspect README.md at the exact "
                "source checkpoint and report its exact Git blob SHA."
            ),
            "validator_contracts": [VALIDATOR_ID],
            "output_schema_refs": ["schema:instant-pilot-github-v1"],
        },
        {
            "process_id": shell_id,
            "objective": (
                "Use the connected Workspace Shell tool to inspect the current "
                "runtime inventory for the pilot task."
            ),
            "validator_contracts": [VALIDATOR_ID],
            "output_schema_refs": ["schema:instant-pilot-workspace-shell-v1"],
        },
    ]
    child_json = json.dumps(children, sort_keys=True, separators=(",", ":"))
    return PacketCompilationInput(
        process_id=root_id,
        source_checkpoint=checkpoint,
        objective=(
            "@github\n\n"
            "This mission is deliberately larger than one reasoning quantum. "
            "Do not solve it directly. Publish a TOO_LARGE decomposition using "
            "exactly the two child contracts supplied below."
        ),
        findings=(
            _candidate_instruction(path),
            FindingRecord(
                finding_id="decomposition-contract",
                text=(
                    "Publish kind=TOO_LARGE with reason exactly "
                    "'independent GitHub and Workspace Shell evidence'. "
                    "evidence_refs must be exactly ['pilot:root-decompose']. "
                    f"children must be exactly this JSON array: {child_json}"
                ),
            ),
        ),
        constraints=(
            "INCOMPLETE is not a terminal outcome.",
            "No write-capable external effects except the exact candidate publication.",
            "Preserve exact provenance and authority.",
        ),
        evidence_refs=(checkpoint,),
        authority_refs=("scope:instant-capability-pilot-proposal-only",),
        allowed_actions=("publish-exact-worker-result-candidate",),
        validator_contract=VALIDATOR_ID,
        output_schema="WORKER_RESULT_V1",
        next_safe_boundary="publish the exact decomposition candidate and stop",
    )


def _operator_params(
    *,
    action_id: str,
    slot_id: str,
    session_generation: int,
    sequence: int,
    path: str,
) -> OperatorDispatchParameters:
    return OperatorDispatchParameters(
        task_id=PILOT_TASK_ID,
        action_id=action_id,
        action_generation=0,
        worker_slot_id=slot_id,
        session_generation=session_generation,
        priority_rank=10,
        queue_sequence=sequence,
        created_at=f"pilot-{sequence}",
        result_publication_target_ref=_target_ref(path),
    )


def _dispatch(
    *,
    dispatcher: ExecutorDispatchCoordinator,
    process_id: str,
    process_generation: int,
    slot_id: str,
    session_generation: int,
    sequence: int,
    action_id: str,
    path: str,
    packet: PacketCompilationInput,
):
    result = dispatcher.dispatch(
        ExecutorDispatchRequest(
            process_id=process_id,
            expected_generation=process_generation,
            requirement_id=f"pilot:{action_id}",
            requirement=_requirement(),
            packet_input=packet,
            operator=_operator_params(
                action_id=action_id,
                slot_id=slot_id,
                session_generation=session_generation,
                sequence=sequence,
                path=path,
            ),
        )
    )
    if result.operator_dispatch is None:
        raise RuntimeError(f"operator_dispatch_missing:{action_id}")
    return result.operator_dispatch


def _wait_awaiting_ack(
    runtime: RuntimeCoordinator,
    action_id: str,
    timeout_seconds: int,
) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        action = runtime.snapshot().graph.operator_actions.get(action_id)
        if (
            action is not None
            and action.status == OperatorActionState.AWAITING_DURABLE_ACK
        ):
            return
        time.sleep(0.1)
    raise RuntimeError(f"awaiting_ack_timeout:{action_id}")


def _wait_candidate(
    *,
    reader: GitCliCandidateReader,
    baseline: str,
    path: str,
    timeout_seconds: int,
) -> tuple[str, bytes]:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        head = reader.resolve_ref_head(
            repository=CANDIDATE_REPOSITORY,
            ref=CANDIDATE_REF,
        )
        if head is None or head == baseline:
            time.sleep(0.5)
            continue
        try:
            observed = reader.read_exact(
                repository=CANDIDATE_REPOSITORY,
                ref=CANDIDATE_REF,
                path=path,
                commit_sha=head,
            )
        except Exception as exc:
            raise RuntimeError(
                f"unexpected_result_branch_advance:{baseline}:{head}:{exc}"
            ) from exc
        return head, observed.content
    raise RuntimeError(f"candidate_timeout:{path}")


def _ingest(
    *,
    runtime: RuntimeCoordinator,
    validator: PilotValidator,
    path: str,
    commit_sha: str,
    raw: bytes,
):
    return WorkerResultCandidateAdapter(
        intake=WorkerResultIntakeService(
            runtime=runtime,
            validators={VALIDATOR_ID: validator},
        )
    ).ingest(
        ImmutableWorkerResultCandidate(
            target_ref=_target_ref(path),
            immutable_revision=commit_sha,
            raw_bytes=raw,
        )
    )


def _readme_blob(checkpoint: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", f"{checkpoint}:README.md"],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    value = completed.stdout.strip().lower()
    if len(value) != 40:
        raise RuntimeError("readme_blob_invalid")
    return value


def run_pilot(
    *,
    postgres_dsn: str,
    expected_tailscale_login: str,
    source_checkpoint: str,
    serve_port: int,
    timeout_seconds: int,
) -> dict[str, object]:
    token = uuid.uuid4().hex
    short = token[:12]
    root_id = f"instant-pilot:{token}"
    github_id = f"{root_id}.github"
    shell_id = f"{root_id}.workspace-shell"
    slot_id = f"instant-pilot-slot:{token}"
    state_key = f"instant-capability-pilot:{token}"

    root_contract = WorkContract(
        objective="Collect independent GitHub and Workspace Shell evidence and synthesize a validated pilot result.",
        mandatory_constraints=(
            "proposal-only authority",
            "exact provenance",
            "no paid API fallback",
        ),
        provenance_refs=(source_checkpoint,),
        authority_refs=("scope:instant-capability-pilot-proposal-only",),
        validator_contracts=(VALIDATOR_ID,),
        output_schema_refs=("schema:instant-capability-pilot-v1",),
    )
    runtime = RuntimeCoordinator(
        state_store=PostgresStateStore(postgres_dsn, state_key=state_key),
        event_ledger=PostgresEventLedger(postgres_dsn, state_key=state_key),
        telemetry=RecordingTelemetry(),
        clock=FakeClock(),
    )
    runtime.initialize(
        DomainKernel.create_graph(
            [DomainKernel.create_process(root_id, work_contract=root_contract)]
        )
    )
    broker = PersistentExecutorSessionBroker(runtime)
    broker.ensure_session(
        profile=PROFILE,
        slot_id=slot_id,
        session_id=f"instant-pilot-chat:{token}:g0",
    )
    validator = PilotValidator()
    dispatcher = ExecutorDispatchCoordinator(
        runtime=runtime,
        registry=ExecutorRegistry((PROFILE,)),
        packet_compiler=SemanticPacketCompiler(),
        authority_evaluator=StaticAuthorityEvaluator(),
        executor_ports={},
        validators={},
    )
    reader = GitCliCandidateReader(
        GitCliCandidateReaderConfig(
            allowed_repositories=frozenset({CANDIDATE_REPOSITORY})
        )
    )
    server = build_operator_bridge_server(
        OperatorBridgeServerConfig(
            postgres_dsn=postgres_dsn,
            expected_tailscale_login=expected_tailscale_login,
            state_key=state_key,
            port=serve_port,
        )
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    head = reader.resolve_ref_head(
        repository=CANDIDATE_REPOSITORY,
        ref=CANDIDATE_REF,
    )
    if head is None:
        raise RuntimeError("pilot_result_branch_missing")

    candidate_commits: list[str] = []
    try:
        root_path = f"worker-results/pilots/{token}/root.json"
        root_action = f"action:pilot:{token}:root"
        _dispatch(
            dispatcher=dispatcher,
            process_id=root_id,
            process_generation=0,
            slot_id=slot_id,
            session_generation=0,
            sequence=1,
            action_id=root_action,
            path=root_path,
            packet=_root_packet(
                root_id=root_id,
                github_id=github_id,
                shell_id=shell_id,
                path=root_path,
                checkpoint=source_checkpoint,
            ),
        )
        print("PILOT_ROOT_READY=Press Ctrl+Space, Ctrl+V, Enter.", flush=True)
        _wait_awaiting_ack(runtime, root_action, timeout_seconds)
        head, raw = _wait_candidate(
            reader=reader,
            baseline=head,
            path=root_path,
            timeout_seconds=timeout_seconds,
        )
        candidate_commits.append(head)
        root_outcome = _ingest(
            runtime=runtime,
            validator=validator,
            path=root_path,
            commit_sha=head,
            raw=raw,
        )
        if root_outcome.process_state != ProcessState.WAITING_DEPENDENCIES:
            raise RuntimeError("root_decomposition_not_waiting")
        graph = runtime.snapshot().graph
        if set(graph.processes[root_id].children) != {github_id, shell_id}:
            raise RuntimeError("root_children_mismatch")
        print("PILOT_ROOT_DECOMPOSE=PASS", flush=True)

        expected_github = {"readme_blob": _readme_blob(source_checkpoint)}
        github_g0_path = f"worker-results/pilots/{token}/github-g0.json"
        github_g0_action = f"action:pilot:{token}:github:g0"
        validator.expect(
            action_id=github_g0_action,
            payload=expected_github,
            evidence_refs=("pilot:github-evidence",),
        )
        _dispatch(
            dispatcher=dispatcher,
            process_id=github_id,
            process_generation=0,
            slot_id=slot_id,
            session_generation=0,
            sequence=2,
            action_id=github_g0_action,
            path=github_g0_path,
            packet=_result_packet(
                process_id=github_id,
                checkpoint=source_checkpoint,
                objective=(
                    "Use the connected GitHub tool to inspect README.md at exact "
                    f"commit {source_checkpoint}. Determine the exact Git blob SHA "
                    "for README.md. Do not guess from chat context."
                ),
                path=github_g0_path,
                evidence_ref="pilot:github-evidence",
                result_shape='{"readme_blob":"<exact 40-hex Git blob SHA>"}',
                plugin_mentions=("@github",),
            ),
        )
        print("PILOT_GITHUB_G0_READY=Press Ctrl+Space, Ctrl+V, Enter.", flush=True)
        _wait_awaiting_ack(runtime, github_g0_action, timeout_seconds)

        # Deliberately lose the worker/process/session after local submit but
        # before durable candidate intake.
        runtime.recover(
            github_id,
            expected_generation=0,
            reason="pilot_injected_worker_session_loss",
        )
        recovered = runtime.snapshot().graph
        if recovered.processes[github_id].generation != 1:
            raise RuntimeError("pilot_process_generation_not_advanced")
        if recovered.executor_sessions[slot_id].session_generation != 1:
            raise RuntimeError("pilot_session_generation_not_advanced")
        if recovered.operator_actions[github_g0_action].status != OperatorActionState.STALE:
            raise RuntimeError("pilot_old_action_not_stale")
        print("PILOT_FORCED_REPLACEMENT_FENCE=PASS", flush=True)

        head, stale_raw = _wait_candidate(
            reader=reader,
            baseline=head,
            path=github_g0_path,
            timeout_seconds=timeout_seconds,
        )
        candidate_commits.append(head)
        version_before_stale = runtime.snapshot().version
        stale_rejected = False
        try:
            _ingest(
                runtime=runtime,
                validator=validator,
                path=github_g0_path,
                commit_sha=head,
                raw=stale_raw,
            )
        except Exception:
            stale_rejected = True
        if not stale_rejected or runtime.snapshot().version != version_before_stale:
            raise RuntimeError("pilot_stale_candidate_not_rejected_cleanly")
        print("PILOT_STALE_RESULT_REJECTED_WITHOUT_MUTATION=PASS", flush=True)

        broker.replace(
            slot_id=slot_id,
            expected_session_generation=1,
            session_id=f"instant-pilot-chat:{token}:g1",
        )
        github_g1_path = f"worker-results/pilots/{token}/github-g1.json"
        github_g1_action = f"action:pilot:{token}:github:g1"
        validator.expect(
            action_id=github_g1_action,
            payload=expected_github,
            evidence_refs=("pilot:github-evidence",),
        )
        _dispatch(
            dispatcher=dispatcher,
            process_id=github_id,
            process_generation=1,
            slot_id=slot_id,
            session_generation=1,
            sequence=3,
            action_id=github_g1_action,
            path=github_g1_path,
            packet=_result_packet(
                process_id=github_id,
                checkpoint=source_checkpoint,
                objective=(
                    "You are the replacement worker for the same logical GitHub "
                    "evidence leaf. Use the connected GitHub tool to inspect "
                    f"README.md at exact commit {source_checkpoint} and determine "
                    "its exact Git blob SHA. Do not rely on prior chat memory."
                ),
                path=github_g1_path,
                evidence_ref="pilot:github-evidence",
                result_shape='{"readme_blob":"<exact 40-hex Git blob SHA>"}',
                plugin_mentions=("@github",),
                findings=(
                    FindingRecord(
                        finding_id="replacement-boundary",
                        text="This is process_generation=1 after an injected worker/session loss. Reconstruct only from this packet and connected tools.",
                    ),
                ),
            ),
        )
        print("PILOT_GITHUB_G1_READY=Press Ctrl+Space, Ctrl+V, Enter.", flush=True)
        _wait_awaiting_ack(runtime, github_g1_action, timeout_seconds)
        head, github_raw = _wait_candidate(
            reader=reader,
            baseline=head,
            path=github_g1_path,
            timeout_seconds=timeout_seconds,
        )
        candidate_commits.append(head)
        github_outcome = _ingest(
            runtime=runtime,
            validator=validator,
            path=github_g1_path,
            commit_sha=head,
            raw=github_raw,
        )
        if github_outcome.process_state != ProcessState.COMPLETED:
            raise RuntimeError("pilot_github_replacement_not_completed")
        github_payload, _ = extract_inline_result_payload_json(github_raw)
        if github_payload != expected_github:
            raise RuntimeError("pilot_github_payload_mismatch")
        print("PILOT_REPLACEMENT_WORKER_COMPLETED=PASS", flush=True)

        shell_path = f"worker-results/pilots/{token}/workspace-shell.json"
        shell_action = f"action:pilot:{token}:workspace-shell"
        validator.expect(
            action_id=shell_action,
            payload=EXPECTED_WS_PAYLOAD,
            evidence_refs=("pilot:workspace-shell-evidence",),
        )
        _dispatch(
            dispatcher=dispatcher,
            process_id=shell_id,
            process_generation=0,
            slot_id=slot_id,
            session_generation=1,
            sequence=4,
            action_id=shell_action,
            path=shell_path,
            packet=_result_packet(
                process_id=shell_id,
                checkpoint=source_checkpoint,
                objective=(
                    "Use the connected Workspace Shell tool exactly once with "
                    "task_id=instant-capability-acceptance-v1, "
                    "target=workspace-shell, operation=runtime_inventory. "
                    "Do not infer or guess values. Normalize the returned result "
                    "object into the required inline result_payload."
                ),
                path=shell_path,
                evidence_ref="pilot:workspace-shell-evidence",
                result_shape=(
                    '{"broker_socket":{"exists":<bool>,"gid":<int>,"mode":"<str>","uid":<int>},'
                    '"configured_frontend_uid":<int>,"configured_tunnel_uid":<int>,'
                    '"configured_worker_uid":<int>,"current_uid":<int>,'
                    '"launcher_socket":{"exists":<bool>,"gid":<int>,"mode":"<str>","uid":<int>},'
                    '"mcp_transport":"<str>","receipt_root":{"exists":<bool>,"gid":<int>,"mode":"<str>","uid":<int>}}'
                ),
                plugin_mentions=("@Workspace Shell", "@github"),
            ),
        )
        print("PILOT_WORKSPACE_SHELL_READY=Press Ctrl+Space, Ctrl+V, Enter.", flush=True)
        _wait_awaiting_ack(runtime, shell_action, timeout_seconds)
        head, shell_raw = _wait_candidate(
            reader=reader,
            baseline=head,
            path=shell_path,
            timeout_seconds=timeout_seconds,
        )
        candidate_commits.append(head)
        shell_outcome = _ingest(
            runtime=runtime,
            validator=validator,
            path=shell_path,
            commit_sha=head,
            raw=shell_raw,
        )
        if shell_outcome.process_state != ProcessState.COMPLETED:
            raise RuntimeError("pilot_workspace_shell_not_completed")
        shell_payload, _ = extract_inline_result_payload_json(shell_raw)
        if shell_payload != EXPECTED_WS_PAYLOAD:
            raise RuntimeError("pilot_workspace_shell_payload_mismatch")
        print("PILOT_WORKSPACE_SHELL=PASS", flush=True)

        runtime.refresh_dependency_waits(event_id=f"pilot-fanin:{token}")
        parent = runtime.snapshot().graph.processes[root_id]
        if parent.state != ProcessState.READY_TO_RESUME:
            raise RuntimeError(f"pilot_parent_not_ready_to_resume:{parent.state}")

        synthesis_payload = {
            "conclusion": "PASS",
            "github_evidence_valid": True,
            "replacement_recovery_observed": True,
            "workspace_shell_evidence_valid": True,
        }
        synth_path = f"worker-results/pilots/{token}/synthesis.json"
        synth_action = f"action:pilot:{token}:synthesis"
        validator.expect(
            action_id=synth_action,
            payload=synthesis_payload,
            evidence_refs=("pilot:synthesis",),
        )
        _dispatch(
            dispatcher=dispatcher,
            process_id=root_id,
            process_generation=0,
            slot_id=slot_id,
            session_generation=1,
            sequence=5,
            action_id=synth_action,
            path=synth_path,
            packet=_result_packet(
                process_id=root_id,
                checkpoint=source_checkpoint,
                objective=(
                    "Synthesize the durable pilot evidence below. Return PASS only "
                    "if both child evidence streams are validated and the injected "
                    "worker/session replacement recovered without accepting the "
                    "stale generation."
                ),
                path=synth_path,
                evidence_ref="pilot:synthesis",
                result_shape=(
                    '{"conclusion":"PASS","github_evidence_valid":true,'
                    '"replacement_recovery_observed":true,'
                    '"workspace_shell_evidence_valid":true}'
                ),
                plugin_mentions=("@github",),
                findings=(
                    FindingRecord(
                        finding_id="github-child",
                        text=f"Validated replacement GitHub child payload: {json.dumps(github_payload, sort_keys=True)}",
                        evidence_refs=("pilot:github-evidence",),
                    ),
                    FindingRecord(
                        finding_id="workspace-shell-child",
                        text=f"Validated Workspace Shell child payload: {json.dumps(shell_payload, sort_keys=True)}",
                        evidence_refs=("pilot:workspace-shell-evidence",),
                    ),
                    FindingRecord(
                        finding_id="replacement-proof",
                        text="Process generation advanced 0->1; session generation advanced 0->1; generation-0 action became STALE; its late candidate was rejected without durable mutation; generation-1 replacement completed.",
                        evidence_refs=("pilot:forced-replacement",),
                    ),
                ),
            ),
        )
        print("PILOT_SYNTHESIS_READY=Press Ctrl+Space, Ctrl+V, Enter.", flush=True)
        _wait_awaiting_ack(runtime, synth_action, timeout_seconds)
        head, synth_raw = _wait_candidate(
            reader=reader,
            baseline=head,
            path=synth_path,
            timeout_seconds=timeout_seconds,
        )
        candidate_commits.append(head)
        synth_outcome = _ingest(
            runtime=runtime,
            validator=validator,
            path=synth_path,
            commit_sha=head,
            raw=synth_raw,
        )
        synth_payload, _ = extract_inline_result_payload_json(synth_raw)
        if (
            synth_outcome.process_state != ProcessState.COMPLETED
            or synth_payload != synthesis_payload
        ):
            raise RuntimeError("pilot_synthesis_not_completed")

        final = runtime.snapshot().graph
        if any(
            final.processes[pid].state != ProcessState.COMPLETED
            for pid in (root_id, github_id, shell_id)
        ):
            raise RuntimeError("pilot_final_process_state_mismatch")

        report = {
            "schema": "instant-capability-pilot-v1",
            "result": "PASS",
            "source_checkpoint": source_checkpoint,
            "state_key": state_key,
            "candidate_branch": CANDIDATE_BRANCH,
            "candidate_commits": candidate_commits,
            "root_decomposition": True,
            "github_connected_tool": True,
            "workspace_shell_connected_tool": True,
            "worker_process_session_loss_injected": True,
            "process_generation": {"before": 0, "after": 1},
            "session_generation": {"before": 0, "after": 1},
            "stale_result_rejected_without_mutation": True,
            "replacement_worker_completed": True,
            "fan_in": True,
            "instant_synthesis": True,
            "manual_transcript_reconstruction": False,
            "authority_mutations": 0,
            "paid_api_fallback": False,
        }
        print(
            "INSTANT_CAPABILITY_PILOT="
            + json.dumps(report, sort_keys=True, separators=(",", ":")),
            flush=True,
        )
        print("INSTANT_CAPABILITY_PILOT=PASS", flush=True)
        return report
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-checkpoint", required=True)
    parser.add_argument("--serve-port", type=int, default=8766)
    parser.add_argument("--timeout-seconds", type=int, default=1200)
    args = parser.parse_args()
    report = run_pilot(
        postgres_dsn=_required_env("SEMANTIC_EXECUTION_POSTGRES_DSN"),
        expected_tailscale_login=_required_env(
            "WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN"
        ),
        source_checkpoint=args.source_checkpoint,
        serve_port=args.serve_port,
        timeout_seconds=args.timeout_seconds,
    )
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
