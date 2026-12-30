import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PILOT = (
    ROOT
    / "benchmarks"
    / "workspace-semantic-execution"
    / "instant_capability_pilot_v1.py"
)


def load_pilot():
    spec = importlib.util.spec_from_file_location(
        "instant_capability_pilot_v1",
        PILOT,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("pilot_module_spec_unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class InstantCapabilityPilotStaticTests(unittest.TestCase):
    def test_pilot_imports_against_current_semantic_api(self):
        module = load_pilot()
        self.assertEqual(
            module.PILOT_TASK_ID,
            "instant-capability-acceptance-v1",
        )
        self.assertEqual(
            module.CANDIDATE_BRANCH,
            "instant-pilot-results-v1",
        )
        self.assertEqual(
            module.EXPECTED_WS_PAYLOAD["mcp_transport"],
            "HTTPS_MTLS_REQUIRED",
        )

    def test_pilot_does_not_reanimate_historical_task_authority(self):
        source = PILOT.read_text(encoding="utf-8")
        self.assertNotIn(
            "workspace-semantic-execution-migration-v1",
            source,
        )
        self.assertIn(
            "instant-capability-acceptance-v1",
            source,
        )
        self.assertIn(
            "INCOMPLETE is not a terminal outcome.",
            source,
        )


if __name__ == "__main__":
    unittest.main()
