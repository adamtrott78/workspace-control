import datetime as dt
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "workspace_control_frontdoor_consumer.py"
SPEC = importlib.util.spec_from_file_location("frontdoor_consumer", MODULE_PATH)
consumer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(consumer)

META_EVENT = "11111111-1111-4111-8111-111111111111"


def dump(path: Path, value: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "workspace"
        self.outbox = self.root / "outbox"
        self.receipts = self.root / "receipts"
        self.policy = ROOT / "policies" / "frontdoor_mcp_consumer.v1.json"
        self.task_id = "example-task"
        self.task = self.workspace / "tasks" / "active" / f"{self.task_id}.json"
        dump(self.task, {
            "schema_version": 2,
            "task_id": self.task_id,
            "title": "Example",
            "status": "IN_PROGRESS",
            "goal": "test",
            "execution_topology": "remote_only",
            "acceptance_criteria": ["test"],
            "constraints": [],
            "repositories": [{"name": "workspace-control", "intent": "read", "allowed_mutation_scope": [], "remote": {"branch": "main", "checkpoint_sha": "0"*40, "verified": True}, "local": None}],
            "stages": [],
            "checkpoints": [],
            "artifacts": [],
            "validation": [],
            "blockers": [],
            "remaining_work": [],
            "next_safe_action": "continue"
        })
        self.candidate = {
            "schema_version": 1,
            "kind": "FRONTDOOR_MCP_TASK_CONTROL_CANDIDATE",
            "submitted_at": "2026-11-30T18:00:00Z",
            "provenance": {
                "provider": "chatgpt",
                "session_id": "session-test",
                "subject_id": None,
                "event_id": META_EVENT,
            },
            "candidate": {
                "control_id": f"frontdoor-mcp-control:{META_EVENT}",
                "intent": "PROVIDE_DECISION",
                "target_task_id": self.task_id,
                "text": "continue bounded work",
                "source_ref": f"chatgpt-mcp://session/session-test/event/{META_EVENT}",
                "requested_by": "human",
                "authorization_state": "UNDECIDED",
            },
        }
        self.candidate_path = self.workspace / "tasks" / "intake" / f"frontdoor-mcp-control--{META_EVENT}.json"
        self.canonical = self.outbox / "control" / f"{META_EVENT}.json"
        dump(self.candidate_path, self.candidate)
        dump(self.canonical, self.candidate)

    def tearDown(self):
        self.tmp.cleanup()

    def authority(self, **overrides):
        policy_sha = hashlib.sha256(self.policy.read_bytes()).hexdigest()
        now = dt.datetime(2026, 11, 30, 18, 0, tzinfo=dt.timezone.utc)
        value = {
            "schema_version": 1,
            "kind": "FRONTDOOR_MCP_CONSUMER_AUTHORITY",
            "authority_id": "auth:test:0001",
            "authorization_state": "ALLOW",
            "issued_by": "operator",
            "issued_at": now.isoformat().replace("+00:00", "Z"),
            "expires_at": (now + dt.timedelta(minutes=10)).isoformat().replace("+00:00", "Z"),
            "policy_sha256": policy_sha,
            "candidate_sha256": sha(self.candidate_path),
            "candidate_event_id": META_EVENT,
            "target_task_id": self.task_id,
            "expected_task_sha256": sha(self.task),
            "effect": "APPEND_DECISION_CHECKPOINT",
            "nonce": "nonce-0001",
            "idempotency_key": "idem-0001",
            "max_uses": 1,
        }
        value.update(overrides)
        path = self.root / "authority.json"
        dump(path, value)
        return path

    def test_inspect_defaults_hold(self):
        result = consumer.inspect(self.candidate_path, self.workspace, self.outbox, self.policy)
        self.assertEqual(result["disposition"], "HOLD")
        self.assertIn("AUTHORITY_REQUIRED", result["reasons"])
        self.assertFalse(result["authoritative_effect_applied"])

    def test_authorized_decision_yields_plan_and_receipt(self):
        result = consumer.authorize(
            self.candidate_path, self.authority(), self.workspace,
            self.outbox, self.receipts, self.policy,
            now=dt.datetime(2026, 11, 30, 18, 5, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(result["disposition"], "ALLOW_PLAN")
        self.assertEqual(result["promotion_plan"]["effect"], "APPEND_DECISION_CHECKPOINT")
        self.assertFalse(result["authoritative_effect_applied"])
        self.assertTrue(Path(result["receipt"]).exists())

    def test_replay_fails_closed(self):
        authority = self.authority()
        now = dt.datetime(2026, 11, 30, 18, 5, tzinfo=dt.timezone.utc)
        consumer.authorize(self.candidate_path, authority, self.workspace, self.outbox, self.receipts, self.policy, now=now)
        with self.assertRaisesRegex(consumer.ConsumerError, "already been consumed"):
            consumer.authorize(self.candidate_path, authority, self.workspace, self.outbox, self.receipts, self.policy, now=now)

    def test_candidate_tampering_fails(self):
        self.candidate["candidate"]["authorization_state"] = "ALLOW"
        dump(self.candidate_path, self.candidate)
        dump(self.canonical, self.candidate)
        with self.assertRaises(consumer.ConsumerError) as ctx:
            consumer.inspect(self.candidate_path, self.workspace, self.outbox, self.policy)
        self.assertEqual(ctx.exception.code, "CANDIDATE_AUTHORITY_INVALID")

    def test_mirror_mismatch_fails(self):
        mirror = json.loads(self.candidate_path.read_text())
        mirror["candidate"]["text"] = "changed"
        dump(self.candidate_path, mirror)
        with self.assertRaises(consumer.ConsumerError) as ctx:
            consumer.inspect(self.candidate_path, self.workspace, self.outbox, self.policy)
        self.assertEqual(ctx.exception.code, "CANONICAL_MISMATCH")

    def test_missing_target_fails(self):
        self.task.unlink()
        with self.assertRaises(consumer.ConsumerError) as ctx:
            consumer.inspect(self.candidate_path, self.workspace, self.outbox, self.policy)
        self.assertEqual(ctx.exception.code, "READ_FAILED")

    def test_stale_task_digest_fails(self):
        authority = self.authority(expected_task_sha256="f"*64)
        with self.assertRaises(consumer.ConsumerError) as ctx:
            consumer.authorize(
                self.candidate_path, authority, self.workspace, self.outbox,
                self.receipts, self.policy,
                now=dt.datetime(2026, 11, 30, 18, 5, tzinfo=dt.timezone.utc),
            )
        self.assertEqual(ctx.exception.code, "STALE_TASK_CHECKPOINT")

    def test_unsupported_cancel_remains_hold(self):
        self.candidate["candidate"]["intent"] = "CANCEL_REQUEST"
        dump(self.candidate_path, self.candidate)
        dump(self.canonical, self.candidate)
        result = consumer.inspect(self.candidate_path, self.workspace, self.outbox, self.policy)
        self.assertEqual(result["disposition"], "HOLD")
        self.assertIn("INTENT_NOT_PROMOTABLE_IN_V1", result["reasons"])

    def test_authority_policy_digest_mismatch_fails(self):
        authority = self.authority(policy_sha256="0"*64)
        with self.assertRaises(consumer.ConsumerError) as ctx:
            consumer.authorize(
                self.candidate_path, authority, self.workspace, self.outbox,
                self.receipts, self.policy,
                now=dt.datetime(2026, 11, 30, 18, 5, tzinfo=dt.timezone.utc),
            )
        self.assertEqual(ctx.exception.code, "POLICY_DIGEST_MISMATCH")

    def test_deterministic_inspection(self):
        a = consumer.inspect(self.candidate_path, self.workspace, self.outbox, self.policy)
        b = consumer.inspect(self.candidate_path, self.workspace, self.outbox, self.policy)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
