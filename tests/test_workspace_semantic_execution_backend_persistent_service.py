"""Persistent minimum-v0 service and acceptance-smoke tests."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "semantic-execution" / "src"
sys.path.insert(0, str(SRC))

from workspace_semantic_execution.activation_smoke import (  # noqa: E402
    ACTION_ID,
    CANDIDATE_PATH,
    CANDIDATE_REF,
    CANDIDATE_REPOSITORY,
    DISPATCH_ID,
    PROCESS_ID,
    SLOT_ID,
    STATE_KEY,
    VALIDATOR_ID,
    smoke_spec,
)
from workspace_semantic_execution.adapters.postgres import (  # noqa: E402
    PostgresEventLedger,
)
from workspace_semantic_execution.domain import (  # noqa: E402
    OperatorActionState,
)
from workspace_semantic_execution.ports import RuntimeEvent  # noqa: E402
from workspace_semantic_execution.persistent_service import (  # noqa: E402
    PERSISTENT_STATE_KEY,
    PacketEchoWorkerResultValidator,
    PendingGitHubCandidatePoller,
    PersistentSemanticService,
    PersistentSemanticServiceConfig,
)


BASE_ENV = {
    "SEMANTIC_EXECUTION_POSTGRES_DSN": (
        "postgresql://user:secret@127.0.0.1/control"
    ),
    "WORKSPACE_OPERATOR_EXPECTED_TAILSCALE_LOGIN": (
        "operator@example.invalid"
    ),
    "SEMANTIC_EXECUTION_STATE_KEY": STATE_KEY,
}


class _FakePgDatabase:
    def __init__(self):
        self.rows = {}
        self.sequence = 0


class _FakePgCursor:
    def __init__(self, database):
        self.database = database
        self.row = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        sql = " ".join(str(query).split())
        params = tuple(params or ())
        self.row = None

        if sql.startswith("CREATE "):
            return

        if (
            "INSERT INTO workspace_semantic_execution.external_events_v2"
            in sql
        ):
            state_key, event_id, wait_key, observed_at, payload_ref = params
            key = (state_key, event_id)
            if key in self.database.rows:
                return
            self.database.sequence += 1
            self.database.rows[key] = {
                "seq": self.database.sequence,
                "wait_key": wait_key,
                "observed_at": observed_at,
                "payload_ref": payload_ref,
            }
            self.row = (event_id,)
            return

        if (
            "FROM workspace_semantic_execution.external_events_v2"
            in sql
            and "AND event_id = %s" in sql
        ):
            state_key, event_id = params
            item = self.database.rows.get((state_key, event_id))
            if item is not None:
                self.row = (
                    item["wait_key"],
                    item["observed_at"],
                    item["payload_ref"],
                )
            return

        if (
            "FROM workspace_semantic_execution.external_events_v2"
            in sql
            and "AND wait_key = %s" in sql
        ):
            state_key, wait_key = params
            matches = [
                (key[1], value)
                for key, value in self.database.rows.items()
                if key[0] == state_key
                and value["wait_key"] == wait_key
            ]
            matches.sort(key=lambda item: item[1]["seq"])
            if matches:
                event_id, item = matches[0]
                self.row = (
                    event_id,
                    item["wait_key"],
                    item["observed_at"],
                    item["payload_ref"],
                )
            return

        raise AssertionError(f"unexpected SQL: {sql}")

    def fetchone(self):
        return self.row


class _FakePgConnection:
    def __init__(self, database):
        self.database = database

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return _FakePgCursor(self.database)


class _FakePostgresEventLedger(PostgresEventLedger):
    def __init__(self, database, *, state_key):
        self._fake_database = database
        super().__init__("fake-dsn", state_key=state_key)

    def _connect(self):
        return _FakePgConnection(self._fake_database)


class _Runtime:
    def __init__(self, graph=None):
        self.graph = graph
        self.reconciled = 0

    def snapshot(self):
        return SimpleNamespace(graph=self.graph)

    def reconcile_published_events(self):
        self.reconciled += 1
        return SimpleNamespace(graph=self.graph)


class _Reader:
    def __init__(self, commit="a" * 40):
        self.commit = commit
        self.calls = []

    def resolve_ref_head(self, *, repository, ref):
        self.calls.append((repository, ref))
        return self.commit


class _EventService:
    def __init__(self):
        self.calls = []

    def ingest(self, *, dispatch_id, commit_sha):
        self.calls.append((dispatch_id, commit_sha))


class _HttpServer:
    def __init__(self):
        self.timeout = None
        self.handled = 0
        self.closed = 0

    def handle_request(self):
        self.handled += 1

    def server_close(self):
        self.closed += 1


class _Scheduler:
    def __init__(self):
        self.calls = 0

    def run_once(self):
        self.calls += 1
        return SimpleNamespace(outcome="NO_WORK")


class _Poller:
    def __init__(self):
        self.calls = 0

    def poll_once(self):
        self.calls += 1
        return 0


class PersistentServiceTests(unittest.TestCase):
    def test_config_is_bounded_and_redacts_operator_secrets(self):
        config = PersistentSemanticServiceConfig.from_env(BASE_ENV)
        self.assertEqual(config.operator.state_key, STATE_KEY)
        self.assertEqual(
            config.candidate_repositories,
            frozenset({"adamtrott78/workspace-control"}),
        )
        self.assertEqual(config.scheduler_interval_seconds, 0.25)
        self.assertEqual(
            config.candidate_poll_interval_seconds,
            2.0,
        )
        self.assertNotIn("secret", repr(config.operator))
        self.assertEqual(config.operator.state_key, PERSISTENT_STATE_KEY)
        self.assertEqual(config.git_path, "/usr/bin/git")

        missing_key = dict(BASE_ENV)
        missing_key.pop("SEMANTIC_EXECUTION_STATE_KEY")
        with self.assertRaisesRegex(
            ValueError,
            "persistent_service_state_key_mismatch:control",
        ):
            PersistentSemanticServiceConfig.from_env(missing_key)

        wrong_key = dict(
            BASE_ENV,
            SEMANTIC_EXECUTION_STATE_KEY="control",
        )
        with self.assertRaisesRegex(
            ValueError,
            "persistent_service_state_key_mismatch:control",
        ):
            PersistentSemanticServiceConfig.from_env(wrong_key)

        wrong_git = dict(
            BASE_ENV,
            SEMANTIC_EXECUTION_GIT_PATH="/tmp/fake-git",
        )
        with self.assertRaisesRegex(
            ValueError,
            "candidate_git_path_not_reviewed",
        ):
            PersistentSemanticServiceConfig.from_env(wrong_git)

        for override in (
            {"SEMANTIC_EXECUTION_SCHEDULER_INTERVAL_SECONDS": "0.001"},
            {"SEMANTIC_EXECUTION_CANDIDATE_POLL_INTERVAL_SECONDS": "100"},
            {"SEMANTIC_EXECUTION_CANDIDATE_REPOSITORIES": ""},
        ):
            env = dict(BASE_ENV)
            env.update(override)
            with self.assertRaises(ValueError):
                PersistentSemanticServiceConfig.from_env(env)

    def test_postgres_event_ledger_isolates_state_namespaces(self):
        database = _FakePgDatabase()
        alpha = _FakePostgresEventLedger(
            database,
            state_key="state-alpha",
        )
        beta = _FakePostgresEventLedger(
            database,
            state_key="state-beta",
        )
        alpha_event = RuntimeEvent(
            event_id="shared-event-id",
            wait_key="shared-wait-key",
            observed_at="T-alpha",
            payload_ref="payload:alpha",
        )
        beta_event = RuntimeEvent(
            event_id="shared-event-id",
            wait_key="shared-wait-key",
            observed_at="T-beta",
            payload_ref="payload:beta",
        )

        self.assertTrue(alpha.publish_event(alpha_event))
        self.assertIsNone(
            beta.find_event(wait_key="shared-wait-key")
        )

        self.assertTrue(beta.publish_event(beta_event))
        self.assertEqual(
            alpha.find_event(wait_key="shared-wait-key"),
            alpha_event,
        )
        self.assertEqual(
            beta.find_event(wait_key="shared-wait-key"),
            beta_event,
        )
        self.assertFalse(alpha.publish_event(alpha_event))

    def test_packet_echo_validator_is_independent_and_exact(self):
        validator = PacketEchoWorkerResultValidator()
        packet_source = SimpleNamespace(
            process_id=PROCESS_ID,
            process_generation=0,
            packet_sha256="b" * 64,
        )
        publication = SimpleNamespace(
            result_payload_ref=(
                f"semantic-packet://{PROCESS_ID}/0/"
                + "b" * 64
            ),
            result_payload_sha256="b" * 64,
            evidence_refs=("instant-v0-smoke",),
        )
        result = validator.validate(publication, packet_source)
        self.assertTrue(result.passed)
        self.assertEqual(result.validator_id, VALIDATOR_ID)

        publication.result_payload_sha256 = "c" * 64
        result = validator.validate(publication, packet_source)
        self.assertFalse(result.passed)

    def test_candidate_poller_only_ingests_awaiting_ack(self):
        operator = SimpleNamespace(
            action_id=ACTION_ID,
            candidate_repository=CANDIDATE_REPOSITORY,
            candidate_ref=CANDIDATE_REF,
        )
        spec = SimpleNamespace(operator=operator)
        action = SimpleNamespace(
            status=OperatorActionState.AWAITING_DURABLE_ACK
        )
        graph = SimpleNamespace(
            scheduler_dispatches={DISPATCH_ID: spec},
            operator_actions={ACTION_ID: action},
        )
        reader = _Reader()
        events = _EventService()
        poller = PendingGitHubCandidatePoller(
            runtime=_Runtime(graph),
            event_service=events,
            reader=reader,
        )
        self.assertEqual(poller.poll_once(), 1)
        self.assertEqual(
            events.calls,
            [(DISPATCH_ID, "a" * 40)],
        )

        action.status = OperatorActionState.QUEUED
        self.assertEqual(poller.poll_once(), 0)

    def test_service_cycle_runs_http_scheduler_and_bounded_poll(self):
        runtime = _Runtime(SimpleNamespace())
        http = _HttpServer()
        scheduler = _Scheduler()
        poller = _Poller()
        config = PersistentSemanticServiceConfig.from_env(BASE_ENV)
        service = PersistentSemanticService(
            runtime=runtime,
            scheduler=scheduler,
            candidate_poller=poller,
            http_server=http,
            config=config,
        )
        service.prepare()
        self.assertEqual(runtime.reconciled, 1)
        self.assertEqual(http.timeout, 0.25)

        service.run_cycle(now=0.0)
        service.run_cycle(now=1.0)
        service.run_cycle(now=2.0)
        self.assertEqual(http.handled, 3)
        self.assertEqual(scheduler.calls, 3)
        self.assertEqual(poller.calls, 2)

    def test_smoke_spec_is_exact_candidate_only(self):
        spec = smoke_spec()
        self.assertEqual(spec.dispatch_id, DISPATCH_ID)
        self.assertEqual(spec.process_id, PROCESS_ID)
        self.assertEqual(spec.operator.action_id, ACTION_ID)
        self.assertEqual(spec.operator.worker_slot_id, SLOT_ID)
        self.assertEqual(
            spec.operator.candidate_repository,
            CANDIDATE_REPOSITORY,
        )
        self.assertEqual(spec.operator.candidate_ref, CANDIDATE_REF)
        self.assertEqual(spec.operator.candidate_path, CANDIDATE_PATH)
        self.assertEqual(spec.packet.validator_contract, VALIDATOR_ID)
        self.assertIn(
            "Do not modify task state",
            spec.packet.objective,
        )


if __name__ == "__main__":
    unittest.main()
