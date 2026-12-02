"""Persistent minimum-v0 semantic scheduler + Operator Bridge service."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import os
import time
from typing import Mapping

from .adapters.git_candidate_reader import (
    GitCliCandidateReader,
    GitCliCandidateReaderConfig,
)
from .adapters.github_candidate import (
    GitHubCandidateError,
    GitHubCandidateEventService,
)
from .adapters.operator_bridge_http import (
    OperatorBridgeHttpConfig,
    OperatorBridgeHttpServer,
    build_operator_bridge_http_server,
)
from .adapters.postgres import PostgresEventLedger, PostgresStateStore
from .adapters.system import NoopTelemetry, SystemClock
from .application import (
    DurableOperatorPacketMaterializer,
    ExecutorDispatchCoordinator,
    ExecutorRegistry,
    OperatorActionService,
    ProductionSchedulerService,
    RuntimeCoordinator,
    SemanticPacketCompiler,
    WorkerResultIntakeService,
    initial_executor_profiles,
)
from .domain import (
    OperatorActionState,
    ValidationResult,
    WorkerResultPublication,
)
from .operator_bridge_server import OperatorBridgeServerConfig


PERSISTENT_STATE_KEY = "dec1-instant-v0"


_PACKET_ECHO_VALIDATOR = "validator:instant-v0-packet-echo-v1"


class _NoDeterministicAuthorityEvaluator:
    """Fail closed if a deterministic route somehow becomes selectable."""

    def evaluate(self, _candidate):
        raise RuntimeError("deterministic_authority_not_configured")


class PacketEchoWorkerResultValidator:
    """Validate the acceptance worker against durable packet identity."""

    validator_id = _PACKET_ECHO_VALIDATOR

    def validate(self, publication, packet_source):
        expected_ref = (
            f"semantic-packet://{packet_source.process_id}/"
            f"{packet_source.process_generation}/"
            f"{packet_source.packet_sha256}"
        )
        passed = (
            publication.result_payload_ref == expected_ref
            and publication.result_payload_sha256
            == packet_source.packet_sha256
            and "instant-v0-smoke" in publication.evidence_refs
        )
        evidence = (
            "packet-echo:"
            f"{packet_source.process_id}:"
            f"{packet_source.process_generation}:"
            f"{packet_source.packet_sha256}:"
            f"{'PASS' if passed else 'FAIL'}"
        )
        return ValidationResult(
            validator_id=self.validator_id,
            passed=passed,
            evidence_ref=evidence,
            observed_at=datetime.now(timezone.utc).isoformat(),
        )


class PendingGitHubCandidatePoller:
    """Poll only immutable Git result refs for actions awaiting durable ack."""

    def __init__(
        self,
        *,
        runtime: RuntimeCoordinator,
        event_service: GitHubCandidateEventService,
        reader: GitCliCandidateReader,
    ) -> None:
        self._runtime = runtime
        self._event_service = event_service
        self._reader = reader

    def poll_once(self) -> int:
        graph = self._runtime.snapshot().graph
        ingested = 0
        for dispatch_id, spec in sorted(
            graph.scheduler_dispatches.items()
        ):
            operator = spec.operator
            if operator is None:
                continue
            action = graph.operator_actions.get(operator.action_id)
            if (
                action is None
                or action.status
                != OperatorActionState.AWAITING_DURABLE_ACK
            ):
                continue
            commit_sha = self._reader.resolve_ref_head(
                repository=operator.candidate_repository,
                ref=operator.candidate_ref,
            )
            if commit_sha is None:
                continue
            try:
                self._event_service.ingest(
                    dispatch_id=dispatch_id,
                    commit_sha=commit_sha,
                )
            except GitHubCandidateError as exc:
                if str(exc) == "candidate_path_not_found":
                    continue
                raise
            ingested += 1
        return ingested


@dataclass(frozen=True)
class PersistentSemanticServiceConfig:
    operator: OperatorBridgeServerConfig
    candidate_repositories: frozenset[str]
    scheduler_interval_seconds: float = 0.25
    candidate_poll_interval_seconds: float = 2.0
    git_path: str = "git"

    @classmethod
    def from_env(
        cls,
        environ: Mapping[str, str] | None = None,
    ) -> "PersistentSemanticServiceConfig":
        env = os.environ if environ is None else environ
        operator = OperatorBridgeServerConfig.from_env(env)
        raw_repositories = env.get(
            "SEMANTIC_EXECUTION_CANDIDATE_REPOSITORIES",
            "adamtrott78/workspace-control",
        )
        repositories = frozenset(
            item.strip()
            for item in raw_repositories.split(",")
            if item.strip()
        )
        try:
            scheduler_interval = float(
                env.get(
                    "SEMANTIC_EXECUTION_SCHEDULER_INTERVAL_SECONDS",
                    "0.25",
                )
            )
            candidate_interval = float(
                env.get(
                    "SEMANTIC_EXECUTION_CANDIDATE_POLL_INTERVAL_SECONDS",
                    "2.0",
                )
            )
        except ValueError as exc:
            raise ValueError(
                "persistent_service_numeric_configuration_invalid"
            ) from exc
        config = cls(
            operator=operator,
            candidate_repositories=repositories,
            scheduler_interval_seconds=scheduler_interval,
            candidate_poll_interval_seconds=candidate_interval,
            git_path=env.get(
                "SEMANTIC_EXECUTION_GIT_PATH",
                "/usr/bin/git",
            ),
        )
        config.validate()
        return config

    def validate(self) -> None:
        self.operator.validate()
        if self.operator.state_key != PERSISTENT_STATE_KEY:
            raise ValueError(
                "persistent_service_state_key_mismatch:"
                f"{self.operator.state_key}"
            )
        if not self.candidate_repositories:
            raise ValueError("candidate_repository_allowlist_required")
        if (
            self.scheduler_interval_seconds < 0.05
            or self.scheduler_interval_seconds > 10.0
        ):
            raise ValueError("scheduler_interval_out_of_range")
        if (
            self.candidate_poll_interval_seconds < 0.25
            or self.candidate_poll_interval_seconds > 60.0
        ):
            raise ValueError("candidate_poll_interval_out_of_range")
        GitCliCandidateReaderConfig(
            allowed_repositories=self.candidate_repositories,
            git_path=self.git_path,
        ).validate()


class PersistentSemanticService:
    """Single-process scheduler, result intake, and localhost HTTP bridge."""

    def __init__(
        self,
        *,
        runtime: RuntimeCoordinator,
        scheduler: ProductionSchedulerService,
        candidate_poller: PendingGitHubCandidatePoller,
        http_server: OperatorBridgeHttpServer,
        config: PersistentSemanticServiceConfig,
    ) -> None:
        self.runtime = runtime
        self.scheduler = scheduler
        self.candidate_poller = candidate_poller
        self.http_server = http_server
        self.config = config
        self._next_candidate_poll = 0.0

    def prepare(self) -> None:
        self.runtime.reconcile_published_events()
        self.http_server.timeout = (
            self.config.scheduler_interval_seconds
        )

    def run_cycle(self, *, now: float | None = None):
        self.http_server.handle_request()
        tick = self.scheduler.run_once()
        observed = time.monotonic() if now is None else now
        if observed >= self._next_candidate_poll:
            self.candidate_poller.poll_once()
            self._next_candidate_poll = (
                observed
                + self.config.candidate_poll_interval_seconds
            )
        return tick

    def serve_forever(self) -> None:
        self.prepare()
        print(
            "WORKSPACE_SEMANTIC_EXECUTION_PERSISTENT_SERVICE=READY",
            flush=True,
        )
        try:
            while True:
                self.run_cycle()
        except KeyboardInterrupt:
            pass
        finally:
            self.http_server.server_close()


def build_persistent_semantic_service(
    config: PersistentSemanticServiceConfig,
) -> PersistentSemanticService:
    config.validate()
    state_store = PostgresStateStore(
        config.operator.postgres_dsn,
        state_key=config.operator.state_key,
    )
    event_ledger = PostgresEventLedger(
        config.operator.postgres_dsn,
        state_key=config.operator.state_key,
    )
    runtime = RuntimeCoordinator(
        state_store=state_store,
        event_ledger=event_ledger,
        telemetry=NoopTelemetry(),
        clock=SystemClock(),
    )
    # Fail closed when the configured state key has not been initialized.
    runtime.snapshot()

    registry = ExecutorRegistry(initial_executor_profiles())
    packet_compiler = SemanticPacketCompiler()
    materializer = DurableOperatorPacketMaterializer(
        runtime=runtime,
        registry=registry,
        compiler=packet_compiler,
    )
    operator_service = OperatorActionService(
        runtime=runtime,
        packet_materializer=materializer,
    )
    http_server = build_operator_bridge_http_server(
        service=operator_service,
        config=OperatorBridgeHttpConfig(
            expected_identity_header="Tailscale-User-Login",
            expected_identity_value=(
                config.operator.expected_tailscale_login
            ),
            bind_host="127.0.0.1",
            port=config.operator.port,
            max_body_bytes=config.operator.max_body_bytes,
        ),
    )

    reader = GitCliCandidateReader(
        GitCliCandidateReaderConfig(
            allowed_repositories=config.candidate_repositories,
            git_path=config.git_path,
        )
    )
    validator = PacketEchoWorkerResultValidator()
    intake = WorkerResultIntakeService(
        runtime=runtime,
        validators={validator.validator_id: validator},
    )
    event_service = GitHubCandidateEventService(
        runtime=runtime,
        intake=intake,
        reader=reader,
    )
    candidate_poller = PendingGitHubCandidatePoller(
        runtime=runtime,
        event_service=event_service,
        reader=reader,
    )

    dispatcher = ExecutorDispatchCoordinator(
        runtime=runtime,
        registry=registry,
        packet_compiler=packet_compiler,
        authority_evaluator=_NoDeterministicAuthorityEvaluator(),
        executor_ports={},
        validators={},
        programmatic_ports={},
    )
    scheduler = ProductionSchedulerService(
        runtime=runtime,
        dispatcher=dispatcher,
    )
    return PersistentSemanticService(
        runtime=runtime,
        scheduler=scheduler,
        candidate_poller=candidate_poller,
        http_server=http_server,
        config=config,
    )


def main() -> int:
    config = PersistentSemanticServiceConfig.from_env()
    service = build_persistent_semantic_service(config)
    service.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
