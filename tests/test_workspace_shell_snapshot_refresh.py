import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins" / "workspace-shell" / "install" / "refresh_workspace_control_snapshots_v1.sh"


class WorkspaceShellSnapshotRefreshTests(unittest.TestCase):
    def test_script_shell_syntax(self):
        proc = subprocess.run(
            ["bash", "-n", str(SCRIPT)],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_refresh_is_bounded_and_fail_closed(self):
        source = SCRIPT.read_text()

        self.assertIn('AUTHORITY_ROOT="/etc/workspace-shell/authority"', source)
        self.assertIn('EXECUTION_ROOT="/srv/workspace-shell/workspace-control"', source)
        self.assertIn('run as the normal operator user, not root', source)
        self.assertIn('status must be IN_PROGRESS', source)
        self.assertIn('workspace-control repository binding must be unique', source)
        self.assertIn('checkpoint_sha', source)
        self.assertIn('REQUESTED_TASK_BINDINGS=PASS', source)

        self.assertIn('git clone --quiet --no-hardlinks --no-checkout "$ROOT" "$AUTH_FETCH"', source)
        self.assertIn('git clone --quiet --no-hardlinks --no-checkout "$ROOT" "$EXEC_FETCH"', source)
        self.assertIn('remote remove origin', source)
        self.assertIn('chmod -R a+rX,go-w "$AUTH_NEXT" "$EXEC_NEXT"', source)
        self.assertIn('chown -R root:root "$AUTH_NEXT" "$EXEC_NEXT"', source)

        self.assertIn('trap on_exit EXIT', source)
        self.assertIn('rollback()', source)
        self.assertIn('sudo cp -a "$AUTHORITY_ROOT" "$BACKUP/authority"', source)
        self.assertIn('sudo cp -a "$EXECUTION_ROOT" "$BACKUP/workspace-control"', source)

        self.assertIn('"name":"workspace_shell_inspect"', source)
        self.assertIn('"operation":"git_head"', source)
        self.assertIn('"expected_sha":sha', source)
        self.assertIn('LOCAL_TASK_ACCEPTANCE=PASS', source)

        self.assertIn('"helper_registry_mutated":False', source)
        self.assertIn('"operator_trust_store_mutated":False', source)
        self.assertIn('"padataset_mutated":False', source)
        self.assertNotIn('/etc/workspace-shell/helpers/registry.json', source)
        self.assertNotIn('/etc/workspace-shell/approval/trusted-issuers.json', source)
        self.assertNotIn('/srv/workspace-shell/PADataset', source)
        self.assertNotIn('/opt/workspace-shell/runtime/plugins/workspace-shell', source)

    def test_refresh_preserves_live_frontend_and_launcher_root_contract(self):
        source = SCRIPT.read_text()
        self.assertIn('frontend.get("authority_root","")', source)
        self.assertIn('(launcher.get("source_roots") or {}).get("workspace-control","")', source)
        self.assertIn('frontend authority_root is not the independent authority snapshot', source)
        self.assertIn('job launcher workspace-control source_root is unexpected', source)


if __name__ == "__main__":
    unittest.main()
