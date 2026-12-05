"""Bounded Instant capability pilot contract tests."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "semantic-execution" / "src"
sys.path.insert(0, str(SRC))

from workspace_semantic_execution.adapters import (  # noqa: E402
    FakeClock,
    InMemoryEventLedger,
    InMemoryStateStore,
    RecordingTelemetry,
)
from workspace_semantic_execution.application import RuntimeCoordinator  # noqa: E402
from workspace_semantic_execution.capability_pilot import (  # noqa: E402
    AR06,
    AR07,
    PADATASET_SHA,
    SLOTS,
    SYNTH,
    CapabilityPilotController,
    _payload_shape_valid,
    candidate_path,
    leaf_spec,
    pilot_graph,
    synth_spec,
)


class CapabilityPilotTests(unittest.TestCase):
    def runtime(self):
        return RuntimeCoordinator(
            state_store=InMemoryStateStore(),
            event_ledger=InMemoryEventLedger(),
            telemetry=RecordingTelemetry(),
            clock=FakeClock(),
        )

    def test_initialization_predeclares_small_dag_and_only_first_dispatch(self):
        runtime = self.runtime()
        controller = CapabilityPilotController(
            runtime=runtime,
            reader=object(),
        )
        controller.ensure_initialized()

        graph = runtime.snapshot().graph
        self.assertEqual(set(graph.processes), {AR06, AR07, SYNTH})
        self.assertEqual(graph.processes[SYNTH].dependencies, (AR06, AR07))
        self.assertEqual(
            set(graph.scheduler_dispatches),
            {f"dispatch:{AR06}:g0"},
        )
        self.assertEqual(
            set(graph.executor_sessions),
            {SLOTS[AR06], SLOTS[AR07], SLOTS[SYNTH]},
        )

    def test_leaf_packet_is_real_read_only_tool_work(self):
        spec = leaf_spec(AR06)
        objective = spec.packet.objective
        self.assertIn("@GitHub", objective)
        self.assertIn("@workspace-shell", objective)
        self.assertIn(PADATASET_SHA, objective)
        self.assertIn("result_payload", objective)
        self.assertIn("INCOMPLETE is not terminal", objective)
        self.assertIn("Workspace Shell receipt", objective)
        self.assertEqual(
            spec.operator.candidate_path,
            candidate_path(AR06, 0),
        )

    def test_candidate_path_is_generation_specific(self):
        self.assertNotEqual(
            candidate_path(AR07, 0),
            candidate_path(AR07, 1),
        )

    def test_leaf_payload_shape_requires_real_receipt_and_evidence(self):
        valid = {
            "schema": "INSTANT_CAPABILITY_PILOT_LEAF_V1",
            "topic": "AR-06",
            "source_checkpoint": PADATASET_SHA,
            "completion": "COMPLETE",
            "summary": "evidence-backed result",
            "findings": [
                {
                    "claim": "bounded claim",
                    "evidence_refs": ["github:blob"],
                }
            ],
            "github_refs": ["github:blob"],
            "workspace_shell_receipt_ids": ["receipt-12345678"],
            "unresolved_questions": [],
        }
        self.assertTrue(_payload_shape_valid(AR06, valid))
        invalid = dict(valid)
        invalid["workspace_shell_receipt_ids"] = []
        self.assertFalse(_payload_shape_valid(AR06, invalid))

    def test_synthesis_payload_binds_exact_leaf_sources(self):
        refs = {
            AR06: "github-candidate://a@1111111111111111111111111111111111111111",
            AR07: "github-candidate://b@2222222222222222222222222222222222222222",
        }
        payloads = {
            AR06: {"summary": "A"},
            AR07: {"summary": "B"},
        }
        spec = synth_spec(payloads, refs)
        self.assertEqual(spec.process_id, SYNTH)
        self.assertEqual(
            tuple(item.evidence_refs[0] for item in spec.packet.findings),
            (refs[AR06], refs[AR07]),
        )

        result = {
            "schema": "INSTANT_CAPABILITY_PILOT_SYNTH_V1",
            "source_checkpoint": PADATASET_SHA,
            "completion": "COMPLETE",
            "leaf_source_refs": [refs[AR06], refs[AR07]],
            "recommendation": "bounded synthesis",
            "agreements": [],
            "tensions": [],
            "questions_for_user": [],
        }
        self.assertTrue(
            _payload_shape_valid(
                SYNTH,
                result,
                expected_leaf_refs=(refs[AR06], refs[AR07]),
            )
        )


if __name__ == "__main__":
    unittest.main()
