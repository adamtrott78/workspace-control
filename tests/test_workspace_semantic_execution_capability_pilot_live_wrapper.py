"""Static contract for the bounded Instant capability pilot live wrapper."""
from __future__ import annotations

from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / "scripts" / "instant_capability_pilot_live.sh"


class CapabilityPilotLiveWrapperTests(unittest.TestCase):
    def test_bash_syntax(self):
        completed = subprocess.run(
            ["bash", "-n", str(WRAPPER)],
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_wrapper_is_bounded_to_ephemeral_pilot_surface(self):
        source = WRAPPER.read_text()
        self.assertIn('PILOT_PORT=8766', source)
        self.assertIn('PILOT_HTTPS_PORT=8443', source)
        self.assertIn(
            'PILOT_URL="https://${TAILSCALE_HOST}:${PILOT_HTTPS_PORT}"',
            source,
        )
        self.assertIn(
            'tailscale serve --yes --https="$PILOT_HTTPS_PORT" off',
            source,
        )
        self.assertNotIn('PILOT_PATH="/instant-pilot"', source)
        self.assertNotIn('--set-path="$PILOT_PATH"', source)
        self.assertIn("127.0.0.1:8888", source)
        self.assertIn("/operator-bridge/v1", source)
        self.assertIn(
            "workspace_semantic_execution.capability_pilot serve",
            source,
        )
        self.assertIn(
            "workspace_semantic_execution.capability_pilot force-replace-ar07",
            source,
        )
        self.assertIn("PILOT_TAILSCALE_ORIGIN_READY=PASS", source)
        self.assertIn("PILOT_DURABLE_STATE_RESUME=PASS", source)
        self.assertIn("PILOT_EXISTING_STATE_NOT_RESUMABLE", source)
        self.assertNotIn('fail "PILOT_STATE_ALREADY_EXISTS"', source)
        self.assertIn("PILOT_STALE_RESULT_FENCED=PASS", source)
        self.assertIn("INSTANT_CAPABILITY_PILOT_LIVE=PASS", source)
        self.assertNotIn("systemctl", source)
        self.assertNotIn("/etc/systemd", source)
        self.assertNotIn("workspace_shell_run_reviewed_helper", source)


if __name__ == "__main__":
    unittest.main()
