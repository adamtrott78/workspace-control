"""Static safety regression for the bounded live Instant capability pilot."""
from __future__ import annotations

from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "instant_capability_pilot_live.sh"
LIVE_WOP = ROOT / "operator-bridge" / "tools" / "run-live-wop.ps1"


class CapabilityPilotLiveScriptTests(unittest.TestCase):
    def test_shell_syntax_is_valid(self):
        subprocess.run(
            ["bash", "-n", str(SCRIPT)],
            check=True,
            cwd=ROOT,
        )

    def test_pilot_is_isolated_and_cleanup_preserves_accepted_runtime(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn('STATE_KEY="instant-capability-pilot-v1"', text)
        self.assertIn('BRIDGE_PORT="8766"', text)
        self.assertIn(
            'PILOT_PATH="/instant-pilot/operator-bridge/v1"',
            text,
        )
        self.assertIn(
            'workspace-semantic-dec2-postgres.service',
            text,
        )
        self.assertIn(
            'workspace-semantic-dec2-instant-v0.service',
            text,
        )
        self.assertNotIn("systemctl enable", text)
        self.assertNotIn("systemctl disable", text)
        self.assertNotIn("systemctl stop", text)
        self.assertIn(
            'tailscale serve --yes --https=443 --set-path="$PILOT_PATH" off',
            text,
        )
        self.assertIn(
            'INSTANT_CAPABILITY_PILOT_ACCEPTED_RUNTIME_PRESERVED=PASS',
            text,
        )
        self.assertIn(
            'curl -fsS --max-time 3 "$ACCEPTED_STATUS"',
            text,
        )

    def test_pilot_fails_closed_on_stale_state_and_candidate_paths(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("PILOT_STATE_ALREADY_INITIALIZED", text)
        self.assertIn("PILOT_CANDIDATE_PATH_ALREADY_EXISTS", text)
        self.assertIn(
            "INSTANT_CAPABILITY_PILOT_CANDIDATE_PATHS_ABSENT=PASS",
            text,
        )
        self.assertIn("PILOT_ROUTE_ALREADY_PRESENT", text)
        self.assertIn("PILOT_FUNNEL_ACTIVE", text)

    def test_forced_replacement_is_exactly_ar07_generation_zero(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn(
            'if [[ "$REPLACED" == "0" && "$g070" == "AWAITING_DURABLE_ACK" ]]',
            text,
        )
        self.assertIn("force-replace-ar07", text)
        self.assertIn(
            "INSTANT_CAPABILITY_PILOT_AR07_FORCED_REPLACEMENT=PASS",
            text,
        )
        self.assertIn(
            '[[ "$ar07_state" == "COMPLETED" && "$ar07_gen" == "1" ]]',
            text,
        )

    def test_wop_live_default_is_unchanged_and_override_is_explicit(self):
        text = LIVE_WOP.read_text(encoding="utf-8")
        self.assertIn(
            '[string]$OperatorBridgeUrl = '
            '"https://gokhan-lambda-vector.tailca6171.ts.net/"',
            text,
        )
        self.assertIn(
            '$env:WORKSPACE_OPERATOR_BRIDGE_URL',
            text,
        )
        self.assertIn(
            '$PSBoundParameters.ContainsKey("OperatorBridgeUrl")',
            text,
        )
        self.assertIn(
            'if ($uri.Scheme -ne "https")',
            text,
        )


if __name__ == "__main__":
    unittest.main()
