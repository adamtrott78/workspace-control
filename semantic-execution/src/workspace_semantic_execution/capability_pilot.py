"""Bounded real-workload Instant capability pilot.

This is intentionally pilot-specific. It reuses the production semantic kernel,
scheduler, Operator Bridge, immutable Git candidate intake, and session fencing
without generalizing the accepted persistent service.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import re
import time
from typing import Any

from .adapters.git_candidate_reader import (
    GitCliCandidateReader,
    GitCliCandidateReaderConfig,
)
from .adapters.github_candidate import (
    GitHubCandidateEventService,
)
from .adapters.operator_bridge_http import (
    OperatorBridgeHttpConfig,
    build_operator_bridge_http_server,
)
from .adapters.postgres import PostgresEventLedger, PostgresStateStore
from .adapters.system import NoopTelemetry, SystemClock
from .adapters.worker_result_json import (
    extract_inline_result_payload_json,
)
from .application import (
    DurableOperatorPacketMaterializer,
    ExecutorDispatchCoordinator,
    ExecutorRegistry,
    OperatorActionService,
    PersistentExecutorSessionBroker,
    ProductionSchedulerService,
    RuntimeCoordinator,
    SemanticPacketCompiler,
    WorkerResultIntakeService,
    initial_executor_profiles,
)
from .domain import (
    DomainKernel,
    ExecutionRequirement,
    InvocationMode,
    PrivacyClass,
    ProcessState,
    SchedulerDispatchSpec,
    SchedulerOperatorSpec,
    SchedulerPacketSpec,
    SemanticPacketFinding,
    SessionMode,
    ValidationResult,
)
from .operator_bridge_server import OperatorBridgeServerConfig
from .persistent_service import PendingGitHubCandidatePoller
from .ports import StateNotInitialized


STATE_KEY = "instant-capability-pilot-v1"
TASK_ID = "instant-capability-acceptance-v1"
PADATASET_SHA = "e19d7c535fd825d268f3a43c24ad4ca0d526689e"
CANDIDATE_REPOSITORY = "adamtrott78/workspace-control"
CANDIDATE_REF = "refs/heads/worker-result-candidates-v1"
VALIDATOR_ID = "validator:instant-capability-pilot-inline-v1"

AR06 = "instant-pilot-ar06"
AR07 = "instant-pilot-ar07"
SYNTH = "instant-pilot-synthesis"
SLOTS = {
    AR06: "instant-pilot-slot-ar06",
    AR07: "instant-pilot-slot-ar07",
    SYNTH: "instant-pilot-slot-synthesis",
}
TOPICS = {
    AR06: "AR-06",
    AR07: "AR-07",
}
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class PilotError(RuntimeError):
    pass


class _NoDeterministicAuthorityEvaluator:
    def evaluate(self, _candidate):
        raise RuntimeError("deterministic_authority_not_configured")


def candidate_path(process_id: str, generation: int) -> str:
    if process_id not in {AR06, AR07, SYNTH} or generation < 0:
        raise PilotError("pilot_candidate_identity_invalid")
    return (
        "worker-results/candidates/"
        f"instant-capability-pilot-{process_id.removeprefix('instant-pilot-')}"
        f"-g{generation}.json"
    )


def _requirement() -> ExecutionRequirement:
    return ExecutionRequirement(
        required_capabilities=frozenset(
            {"reasoning.bounded", "connected_tools"}
        ),
        allowed_invocation_modes=frozenset(
            {InvocationMode.HUMAN_ASSISTED}
        ),
        allowed_session_modes=frozenset(
            {SessionMode.PERSISTENT_CHAT}
        ),
        privacy_class=PrivacyClass.INTERNAL,
        require_human_launch=True,
    )


def _result_instructions(topic: str) -> str:
    return f"""
Return durable completion only by publishing the exact RESULT_PUBLICATION
candidate. INCOMPLETE is not terminal: continue working, or use a typed
non-result disposition if a genuine blocker/classification requires it.

For RESULT, copy the publication/action/process/executor/session identities and
packet_sha256 exactly from the packet contract, set kind=RESULT, set observed_at
to current UTC, and include evidence_refs=["instant-capability-pilot", "{topic}"].
Omit source_ref, source_sha256, result_payload_ref, and result_payload_sha256.

Include result_payload as one JSON object:
{{
  "schema": "INSTANT_CAPABILITY_PILOT_LEAF_V1",
  "topic": "{topic}",
  "source_checkpoint": "{PADATASET_SHA}",
  "completion": "COMPLETE",
  "summary": "<concise evidence-backed conclusion>",
  "findings": [
    {{"claim": "<claim>", "evidence_refs": ["<exact ref>", "..."]}}
  ],
  "github_refs": ["<exact GitHub SHA/path/blob evidence>", "..."],
  "workspace_shell_receipt_ids": ["<actual Workspace Shell receipt id>", "..."],
  "unresolved_questions": ["<question>", "..."]
}}

Do not approve AR-06/AR-07 or mutate PADataset/manuscript/task state. This is
decision-support evidence only.
""".strip()


def _leaf_objective(process_id: str) -> str:
    topic = TOPICS[process_id]
    if process_id == AR06:
        focus = (
            "Independently audit AR-06: distinguish known-rejection behavior "
            "from backbone known-label misclassification, and determine what "
            "existing evaluator summaries/code can support without inventing "
            "new experiments."
        )
    else:
        focus = (
            "Independently audit AR-07: reconstruct the target-blind information "
            "boundary across training, candidate-surrogate evidence, cross-target "
            "selection, configured DQNGuard inference, and evaluation; identify "
            "where current-target outcomes would constitute leakage."
        )
    return f"""@GitHub
@workspace-shell

{focus}

Use PADataset only at exact checkpoint {PADATASET_SHA}. Use GitHub and at least
one read-only Workspace Shell operation under task {TASK_ID}; do not mutate
PADataset. Prefer exact file/blob/line evidence and actual Workspace Shell
receipts over prose recollection.

{_result_instructions(topic)}
"""


def _operator_spec(
    process_id: str,
    generation: int,
    session_generation: int,
) -> SchedulerOperatorSpec:
    return SchedulerOperatorSpec(
        task_id=TASK_ID,
        action_id=f"action:{process_id}:g{generation}",
        action_generation=generation,
        worker_slot_id=SLOTS[process_id],
        session_generation=session_generation,
        priority_rank=0,
        queue_sequence=1 if process_id == AR06 else (
            2 if process_id == AR07 else 3
        ),
        created_at=(
            "2026-12-05T00:00:00Z"
            if generation == 0
            else f"2026-12-05T00:00:0{min(generation,9)}Z"
        ),
        candidate_repository=CANDIDATE_REPOSITORY,
        candidate_ref=CANDIDATE_REF,
        candidate_path=candidate_path(process_id, generation),
    )


def leaf_spec(
    process_id: str,
    *,
    generation: int = 0,
    session_generation: int = 0,
) -> SchedulerDispatchSpec:
    if process_id not in TOPICS:
        raise PilotError("pilot_leaf_unknown")
    return SchedulerDispatchSpec(
        dispatch_id=f"dispatch:{process_id}:g{generation}",
        process_id=process_id,
        process_generation=generation,
        requirement_id=f"requirement:{process_id}",
        requirement=_requirement(),
        packet=SchedulerPacketSpec(
            source_checkpoint=f"PADataset@{PADATASET_SHA}",
            objective=_leaf_objective(process_id),
            constraints=(
                "proposal-only decision support",
                "read-only PADataset evidence",
                "at least one actual Workspace Shell receipt",
                "immutable candidate-only publication",
                "no paid API fallback",
            ),
            evidence_refs=(
                f"PADataset@{PADATASET_SHA}",
                "task:dqnguard-archival-recomposition-v1",
            ),
            authority_refs=(
                "task:instant-capability-acceptance-v1:proposal-only",
            ),
            allowed_actions=(
                "github-read",
                "workspace-shell-readonly",
                "publish-exact-worker-result-candidate",
            ),
            validator_contract=VALIDATOR_ID,
            output_schema="INSTANT_CAPABILITY_PILOT_LEAF_V1",
            next_safe_boundary=(
                "publish evidence-backed leaf result and stop"
            ),
        ),
        operator=_operator_spec(
            process_id,
            generation,
            session_generation,
        ),
    )


def synth_spec(
    leaf_payloads: dict[str, dict[str, Any]],
    leaf_source_refs: dict[str, str],
) -> SchedulerDispatchSpec:
    if set(leaf_payloads) != {AR06, AR07}:
        raise PilotError("pilot_synthesis_leaf_payloads_required")
    findings = tuple(
        SemanticPacketFinding(
            finding_id=process_id,
            text=json.dumps(
                leaf_payloads[process_id],
                sort_keys=True,
                ensure_ascii=False,
            ),
            evidence_refs=(leaf_source_refs[process_id],),
        )
        for process_id in (AR06, AR07)
    )
    objective = f"""@GitHub

Synthesize the two durable leaf analyses in FINDINGS into one decision-support
result for the human author. Reconcile agreements/tensions; do not auto-approve
AR-06 or AR-07 and do not mutate manuscript/task state.

Publish the exact RESULT_PUBLICATION candidate. INCOMPLETE is not terminal.

Omit source_ref, source_sha256, result_payload_ref, and result_payload_sha256.
Include result_payload:
{{
  "schema": "INSTANT_CAPABILITY_PILOT_SYNTH_V1",
  "source_checkpoint": "{PADATASET_SHA}",
  "completion": "COMPLETE",
  "leaf_source_refs": [
    "{leaf_source_refs[AR06]}",
    "{leaf_source_refs[AR07]}"
  ],
  "recommendation": "<evidence-backed synthesis>",
  "agreements": ["..."],
  "tensions": ["..."],
  "questions_for_user": ["..."]
}}

Set evidence_refs=["instant-capability-pilot","SYNTHESIS"] in the candidate.
"""
    return SchedulerDispatchSpec(
        dispatch_id="dispatch:instant-pilot-synthesis:g0",
        process_id=SYNTH,
        process_generation=0,
        requirement_id="requirement:instant-pilot-synthesis",
        requirement=_requirement(),
        packet=SchedulerPacketSpec(
            source_checkpoint=f"PADataset@{PADATASET_SHA}",
            objective=objective,
            findings=findings,
            constraints=(
                "proposal-only synthesis",
                "consume durable leaf payloads only",
                "immutable candidate-only publication",
            ),
            evidence_refs=(
                leaf_source_refs[AR06],
                leaf_source_refs[AR07],
            ),
            authority_refs=(
                "task:instant-capability-acceptance-v1:proposal-only",
            ),
            allowed_actions=(
                "github-read",
                "publish-exact-worker-result-candidate",
            ),
            validator_contract=VALIDATOR_ID,
            output_schema="INSTANT_CAPABILITY_PILOT_SYNTH_V1",
            next_safe_boundary=(
                "publish synthesis result for human review and stop"
            ),
        ),
        operator=_operator_spec(SYNTH, 0, 0),
    )


def pilot_graph():
    return DomainKernel.create_graph(
        [
            DomainKernel.create_process(AR06),
            DomainKernel.create_process(AR07),
            DomainKernel.create_process(
                SYNTH,
                dependencies=(AR06, AR07),
            ),
        ]
    )


def _payload_shape_valid(
    process_id: str,
    payload: dict[str, Any],
    *,
    expected_leaf_refs: tuple[str, str] | None = None,
) -> bool:
    if (
        payload.get("source_checkpoint") != PADATASET_SHA
        or payload.get("completion") != "COMPLETE"
    ):
        return False
    if process_id in TOPICS:
        if (
            payload.get("schema")
            != "INSTANT_CAPABILITY_PILOT_LEAF_V1"
            or payload.get("topic") != TOPICS[process_id]
            or not isinstance(payload.get("summary"), str)
            or not payload["summary"].strip()
        ):
            return False
        findings = payload.get("findings")
        receipts = payload.get("workspace_shell_receipt_ids")
        github_refs = payload.get("github_refs")
        if (
            not isinstance(findings, list)
            or not findings
            or not isinstance(receipts, list)
            or not receipts
            or not all(
                isinstance(x, str) and len(x) >= 8 for x in receipts
            )
            or not isinstance(github_refs, list)
            or not github_refs
        ):
            return False
        for finding in findings:
            if (
                not isinstance(finding, dict)
                or not isinstance(finding.get("claim"), str)
                or not finding["claim"].strip()
                or not isinstance(finding.get("evidence_refs"), list)
                or not finding["evidence_refs"]
            ):
                return False
        return True
    if process_id == SYNTH:
        if (
            payload.get("schema")
            != "INSTANT_CAPABILITY_PILOT_SYNTH_V1"
            or not isinstance(payload.get("recommendation"), str)
            or not payload["recommendation"].strip()
            or expected_leaf_refs is None
        ):
            return False
        refs = payload.get("leaf_source_refs")
        return (
            isinstance(refs, list)
            and tuple(refs) == expected_leaf_refs
            and isinstance(payload.get("agreements"), list)
            and isinstance(payload.get("tensions"), list)
            and isinstance(payload.get("questions_for_user"), list)
        )
    return False


class InlinePilotValidator:
    validator_id = VALIDATOR_ID

    def __init__(
        self,
        *,
        runtime: RuntimeCoordinator,
        reader: GitCliCandidateReader,
    ) -> None:
        self._runtime = runtime
        self._reader = reader

    def _read_payload(self, publication):
        commit_sha = publication.source_ref.rsplit("@", 1)[-1]
        if not _SHA_RE.fullmatch(commit_sha):
            raise PilotError("pilot_candidate_source_commit_invalid")
        observation = self._reader.read_exact(
            repository=CANDIDATE_REPOSITORY,
            ref=CANDIDATE_REF,
            path=candidate_path(
                publication.process_id,
                publication.process_generation,
            ),
            commit_sha=commit_sha,
        )
        payload, digest = extract_inline_result_payload_json(
            observation.content
        )
        return payload, digest

    def validate(self, publication, _packet_source):
        passed = False
        try:
            payload, digest = self._read_payload(publication)
            if payload is None or digest != publication.result_payload_sha256:
                raise PilotError("pilot_inline_payload_binding_invalid")
            expected_refs = None
            if publication.process_id == SYNTH:
                graph = self._runtime.snapshot().graph
                refs = []
                for pid in (AR06, AR07):
                    matches = [
                        result.source_ref
                        for result in graph.worker_results.values()
                        if result.process_id == pid
                    ]
                    if len(matches) != 1:
                        raise PilotError(
                            "pilot_synthesis_leaf_source_ambiguous"
                        )
                    refs.append(matches[0])
                expected_refs = tuple(refs)
            passed = _payload_shape_valid(
                publication.process_id,
                payload,
                expected_leaf_refs=expected_refs,
            )
        except Exception:
            passed = False
        return ValidationResult(
            validator_id=self.validator_id,
            passed=passed,
            evidence_ref=(
                f"instant-capability-pilot:{publication.process_id}:"
                f"{publication.source_sha256}:"
                f"{'PASS' if passed else 'FAIL'}"
            ),
            observed_at=datetime.now(timezone.utc).isoformat(),
        )


def _runtime(dsn: str) -> RuntimeCoordinator:
    return RuntimeCoordinator(
        state_store=PostgresStateStore(dsn, state_key=STATE_KEY),
        event_ledger=PostgresEventLedger(dsn, state_key=STATE_KEY),
        telemetry=NoopTelemetry(),
        clock=SystemClock(),
    )


class CapabilityPilotController:
    def __init__(
        self,
        *,
        runtime: RuntimeCoordinator,
        reader: GitCliCandidateReader,
    ) -> None:
        self.runtime = runtime
        self.reader = reader

    def ensure_initialized(self) -> None:
        try:
            self.runtime.snapshot()
        except StateNotInitialized:
            self.runtime.initialize(pilot_graph())

        profile = initial_executor_profiles()[0]
        broker = PersistentExecutorSessionBroker(self.runtime)
        for process_id in (AR06, AR07, SYNTH):
            graph = self.runtime.snapshot().graph
            if SLOTS[process_id] not in graph.executor_sessions:
                broker.ensure_session(
                    profile=profile,
                    slot_id=SLOTS[process_id],
                    session_id=f"{SLOTS[process_id]}-g0",
                )
        graph = self.runtime.snapshot().graph
        first = leaf_spec(AR06)
        if first.dispatch_id not in graph.scheduler_dispatches:
            self.runtime.register_scheduler_dispatch(first)

    def _payload_for(self, process_id: str):
        graph = self.runtime.snapshot().graph
        matches = [
            result
            for result in graph.worker_results.values()
            if result.process_id == process_id
        ]
        if len(matches) != 1:
            raise PilotError("pilot_leaf_result_not_unique")
        publication = matches[0]
        commit_sha = publication.source_ref.rsplit("@", 1)[-1]
        observation = self.reader.read_exact(
            repository=CANDIDATE_REPOSITORY,
            ref=CANDIDATE_REF,
            path=candidate_path(
                process_id,
                publication.process_generation,
            ),
            commit_sha=commit_sha,
        )
        payload, digest = extract_inline_result_payload_json(
            observation.content
        )
        if (
            payload is None
            or digest != publication.result_payload_sha256
        ):
            raise PilotError("pilot_leaf_payload_binding_invalid")
        return payload, publication.source_ref

    def reconcile(self) -> None:
        self.ensure_initialized()
        graph = self.runtime.snapshot().graph
        ar06 = graph.processes[AR06]
        ar07 = graph.processes[AR07]
        synth = graph.processes[SYNTH]

        if ar06.state == ProcessState.COMPLETED:
            generation = ar07.generation
            dispatch_id = f"dispatch:{AR07}:g{generation}"
            if dispatch_id not in graph.scheduler_dispatches:
                session = graph.executor_sessions[SLOTS[AR07]]
                self.runtime.register_scheduler_dispatch(
                    leaf_spec(
                        AR07,
                        generation=generation,
                        session_generation=session.session_generation,
                    )
                )
                graph = self.runtime.snapshot().graph

        if (
            ar06.state == ProcessState.COMPLETED
            and ar07.state == ProcessState.COMPLETED
            and synth.state in {ProcessState.READY, ProcessState.READY_TO_RESUME}
            and "dispatch:instant-pilot-synthesis:g0"
            not in graph.scheduler_dispatches
        ):
            a_payload, a_ref = self._payload_for(AR06)
            b_payload, b_ref = self._payload_for(AR07)
            self.runtime.register_scheduler_dispatch(
                synth_spec(
                    {AR06: a_payload, AR07: b_payload},
                    {AR06: a_ref, AR07: b_ref},
                )
            )

    def force_replace_ar07(self) -> None:
        graph = self.runtime.snapshot().graph
        process = graph.processes[AR07]
        if (
            process.generation != 0
            or process.state != ProcessState.RUNNING
        ):
            raise PilotError(
                "pilot_ar07_replacement_requires_running_generation_zero"
            )
        action = graph.operator_actions.get(f"action:{AR07}:g0")
        if action is None or action.status.value != "AWAITING_DURABLE_ACK":
            raise PilotError(
                "pilot_ar07_replacement_requires_awaiting_durable_ack"
            )
        self.runtime.recover(
            AR07,
            expected_generation=0,
            reason="pilot_forced_worker_replacement",
        )
        broker = PersistentExecutorSessionBroker(self.runtime)
        broker.replace(
            slot_id=SLOTS[AR07],
            expected_session_generation=1,
            session_id=f"{SLOTS[AR07]}-g1",
        )
        self.runtime.register_scheduler_dispatch(
            leaf_spec(
                AR07,
                generation=1,
                session_generation=1,
            )
        )

    def status(self) -> dict[str, Any]:
        graph = self.runtime.snapshot().graph
        return {
            "state_key": STATE_KEY,
            "processes": {
                pid: {
                    "state": graph.processes[pid].state.value,
                    "generation": graph.processes[pid].generation,
                }
                for pid in (AR06, AR07, SYNTH)
            },
            "actions": {
                aid: action.status.value
                for aid, action in sorted(graph.operator_actions.items())
            },
            "worker_results": {
                rid: {
                    "process_id": result.process_id,
                    "generation": result.process_generation,
                    "source_ref": result.source_ref,
                    "source_sha256": result.source_sha256,
                }
                for rid, result in sorted(graph.worker_results.items())
            },
        }


class CapabilityPilotService:
    def __init__(self, *, runtime, controller, scheduler, poller, http_server):
        self.runtime = runtime
        self.controller = controller
        self.scheduler = scheduler
        self.poller = poller
        self.http_server = http_server
        self._next_poll = 0.0

    def serve_forever(self) -> None:
        self.controller.ensure_initialized()
        self.http_server.timeout = 0.25
        print("INSTANT_CAPABILITY_PILOT_SERVICE=READY", flush=True)
        try:
            while True:
                self.http_server.handle_request()
                self.controller.reconcile()
                self.scheduler.run_once()
                now = time.monotonic()
                if now >= self._next_poll:
                    self.poller.poll_once()
                    self.controller.reconcile()
                    self._next_poll = now + 2.0
        except KeyboardInterrupt:
            pass
        finally:
            self.http_server.server_close()


def build_service(dsn: str) -> CapabilityPilotService:
    runtime = _runtime(dsn)
    reader = GitCliCandidateReader(
        GitCliCandidateReaderConfig(
            allowed_repositories=frozenset({CANDIDATE_REPOSITORY}),
            git_path="/usr/bin/git",
        )
    )
    controller = CapabilityPilotController(
        runtime=runtime,
        reader=reader,
    )
    controller.ensure_initialized()

    registry = ExecutorRegistry(initial_executor_profiles())
    materializer = DurableOperatorPacketMaterializer(
        runtime=runtime,
        registry=registry,
    )
    operator_service = OperatorActionService(
        runtime=runtime,
        packet_materializer=materializer,
    )

    raw = os.environ.copy()
    raw["SEMANTIC_EXECUTION_POSTGRES_DSN"] = dsn
    raw["SEMANTIC_EXECUTION_STATE_KEY"] = STATE_KEY
    config = OperatorBridgeServerConfig.from_env(raw)
    if config.state_key != STATE_KEY:
        raise PilotError("pilot_state_key_mismatch")
    http_server = build_operator_bridge_http_server(
        service=operator_service,
        config=OperatorBridgeHttpConfig(
            expected_identity_header="Tailscale-User-Login",
            expected_identity_value=config.expected_tailscale_login,
            bind_host="127.0.0.1",
            port=config.port,
            max_body_bytes=config.max_body_bytes,
        ),
    )

    validator = InlinePilotValidator(
        runtime=runtime,
        reader=reader,
    )
    intake = WorkerResultIntakeService(
        runtime=runtime,
        validators={VALIDATOR_ID: validator},
    )
    event_service = GitHubCandidateEventService(
        runtime=runtime,
        intake=intake,
        reader=reader,
    )
    poller = PendingGitHubCandidatePoller(
        runtime=runtime,
        event_service=event_service,
        reader=reader,
    )
    dispatcher = ExecutorDispatchCoordinator(
        runtime=runtime,
        registry=registry,
        packet_compiler=SemanticPacketCompiler(),
        authority_evaluator=_NoDeterministicAuthorityEvaluator(),
        executor_ports={},
        validators={},
        programmatic_ports={},
    )
    scheduler = ProductionSchedulerService(
        runtime=runtime,
        dispatcher=dispatcher,
    )
    return CapabilityPilotService(
        runtime=runtime,
        controller=controller,
        scheduler=scheduler,
        poller=poller,
        http_server=http_server,
    )


def _dsn() -> str:
    value = os.environ.get("SEMANTIC_EXECUTION_POSTGRES_DSN", "")
    if not value:
        raise PilotError("semantic_execution_postgres_dsn_required")
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=("serve", "status", "force-replace-ar07"),
    )
    args = parser.parse_args()

    if args.command == "serve":
        build_service(_dsn()).serve_forever()
        return 0

    runtime = _runtime(_dsn())
    reader = GitCliCandidateReader(
        GitCliCandidateReaderConfig(
            allowed_repositories=frozenset({CANDIDATE_REPOSITORY}),
            git_path="/usr/bin/git",
        )
    )
    controller = CapabilityPilotController(
        runtime=runtime,
        reader=reader,
    )
    if args.command == "force-replace-ar07":
        controller.force_replace_ar07()
        print("INSTANT_CAPABILITY_PILOT_AR07_REPLACED=PASS")
    print(json.dumps(controller.status(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
