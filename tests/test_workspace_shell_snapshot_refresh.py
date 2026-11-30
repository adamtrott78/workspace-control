import fcntl
import importlib.util
import multiprocessing
import os
import pathlib
import subprocess
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins" / "workspace-shell" / "install" / "refresh_workspace_control_snapshots_v1.sh"
TXN = ROOT / "plugins" / "workspace-shell" / "install" / "workspace_shell_snapshot_refresh_txn.py"


def load_txn():
    spec = importlib.util.spec_from_file_location("workspace_shell_snapshot_refresh_txn", TXN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def holder(lock_path, state_path, ready_path, release_path):
    mod = load_txn()
    with mod.exclusive_lock(lock_path, create=True):
        pathlib.Path(state_path).write_text("A")
        pathlib.Path(ready_path).write_text("ready")
        while not pathlib.Path(release_path).exists():
            time.sleep(0.01)
        pathlib.Path(state_path).write_text("old")


class WorkspaceShellSnapshotRefreshTests(unittest.TestCase):
    def test_script_and_helper_syntax(self):
        proc = subprocess.run(
            ["bash", "-n", str(SCRIPT)],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        proc = subprocess.run(
            [os.environ.get("PYTHON", "python3"), "-m", "py_compile", str(TXN)],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_refresh_is_bounded_and_fail_closed(self):
        source = SCRIPT.read_text()
        self.assertIn('LOCK_FILE="/var/lib/workspace-shell/workspace-control-snapshot-refresh.lock"', source)
        self.assertIn('WORKSPACE_SHELL_REFRESH_LOCK_HELD', source)
        self.assertIn('WORKSPACE_SHELL_REFRESH_LOCK_FD', source)
        self.assertIn('--inherited-fd "$WORKSPACE_SHELL_REFRESH_LOCK_FD"', source)
        self.assertLess(source.index('check-held \\'), source.index('PRE_AUTHORITY_SHA='))
        self.assertLess(source.index('check-held \\'), source.index('TX_ROOT='))

        self.assertIn('AUTHORITY_ROOT="/etc/workspace-shell/authority"', source)
        self.assertIn('EXECUTION_ROOT="/srv/workspace-shell/workspace-control"', source)
        self.assertIn('run as the normal operator user, not root', source)
        self.assertIn('status must be IN_PROGRESS', source)
        self.assertIn('workspace-control repository binding must be unique', source)
        self.assertIn('checkpoint_sha', source)
        self.assertIn('REQUESTED_TASK_BINDINGS=PASS', source)

        self.assertIn('trap on_exit EXIT', source)
        self.assertIn('rollback()', source)
        self.assertIn('sudo cp -a "$AUTHORITY_ROOT" "$BACKUP/authority"', source)
        self.assertIn('sudo cp -a "$EXECUTION_ROOT" "$BACKUP/workspace-control"', source)

        self.assertIn('"name":"workspace_shell_inspect"', source)
        self.assertIn('"operation":"git_head"', source)
        self.assertIn('"expected_sha":sha', source)
        self.assertIn('LOCAL_TASK_ACCEPTANCE=PASS', source)
        self.assertIn('receipt_is_current_commit()', source)
        self.assertIn('if receipt_is_current_commit >/dev/null 2>&1; then', source)
        self.assertIn('fresh transaction receipt path unexpectedly exists', source)

        helper = TXN.read_text()
        self.assertIn('import signal', helper)
        self.assertIn('pass_fds=(lock_fd,)', helper)
        self.assertIn('WORKSPACE_SHELL_REFRESH_LOCK_FD', helper)
        self.assertIn('signal.SIG_IGN', helper)
        self.assertIn('signal.SIG_DFL', helper)

        self.assertIn('"helper_registry_mutated":False', source)
        self.assertIn('"operator_trust_store_mutated":False', source)
        self.assertIn('"padataset_mutated":False', source)
        self.assertNotIn('/etc/workspace-shell/helpers/registry.json', source)
        self.assertNotIn('/etc/workspace-shell/approval/trusted-issuers.json', source)
        self.assertNotIn('/srv/workspace-shell/PADataset', source)
        self.assertNotIn('/opt/workspace-shell/runtime/plugins/workspace-shell', source)

    def test_host_lock_excludes_second_mutation_and_prevents_stale_rollback(self):
        mod = load_txn()
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            lock = td / "refresh.lock"
            lock.touch()
            state = td / "state"
            state.write_text("old")
            ready = td / "ready"
            release = td / "release"

            proc = multiprocessing.Process(
                target=holder,
                args=(str(lock), str(state), str(ready), str(release)),
            )
            proc.start()
            deadline = time.time() + 5
            while not ready.exists() and time.time() < deadline:
                time.sleep(0.01)
            self.assertTrue(ready.exists(), "first transaction did not enter mutation window")
            self.assertEqual(state.read_text(), "A")

            with self.assertRaises(mod.Busy):
                with mod.exclusive_lock(lock):
                    state.write_text("B")

            self.assertEqual(state.read_text(), "A", "second transaction entered mutation window")
            release.write_text("go")
            proc.join(5)
            self.assertEqual(proc.exitcode, 0)
            self.assertEqual(state.read_text(), "old", "first rollback did not finish before lock release")

            with mod.exclusive_lock(lock):
                state.write_text("B")
            self.assertEqual(state.read_text(), "B")
            self.assertFalse(proc.is_alive())

    def test_transaction_ids_and_receipts_are_collision_proof(self):
        mod = load_txn()
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td) / "upgrades"
            receipts = pathlib.Path(td) / "receipts"
            first = mod.allocate_transaction(root)
            second = mod.allocate_transaction(root)
            self.assertNotEqual(first.name, second.name)

            source = pathlib.Path(td) / "receipt.json"
            source.write_text('{"ok":true}\n')
            dest1 = receipts / f"{first.name}.json"
            dest2 = receipts / f"{second.name}.json"
            mod.commit_receipt_exclusive(source, dest1)
            mod.commit_receipt_exclusive(source, dest2)
            self.assertTrue(dest1.exists())
            self.assertTrue(dest2.exists())
            with self.assertRaises(FileExistsError):
                mod.commit_receipt_exclusive(source, dest1)

    def test_refresh_preserves_live_frontend_and_launcher_root_contract(self):
        source = SCRIPT.read_text()
        self.assertIn('frontend.get("authority_root","")', source)
        self.assertIn('(launcher.get("source_roots") or {}).get("workspace-control","")', source)
        self.assertIn('frontend authority_root is not the independent authority snapshot', source)
        self.assertIn('job launcher workspace-control source_root is unexpected', source)


if __name__ == "__main__":
    unittest.main()
