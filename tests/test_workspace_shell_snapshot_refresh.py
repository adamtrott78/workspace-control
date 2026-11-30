import fcntl
import importlib.util
import multiprocessing
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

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


def wait_for(path, timeout=5):
    deadline = time.time() + timeout
    path = pathlib.Path(path)
    while not path.exists() and time.time() < deadline:
        time.sleep(0.01)
    return path.exists()


def valid_receipt(path, tx="tx-1", authority="a" * 40, execution="b" * 40):
    pathlib.Path(path).write_text(
        "{\n"
        '  "schema": "workspace-shell-workspace-control-snapshot-refresh.v1",\n'
        f'  "transaction_id": "{tx}",\n'
        f'  "post_authority_sha": "{authority}",\n'
        f'  "post_execution_sha": "{execution}"\n'
        "}\n"
    )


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
            [sys.executable, "-m", "py_compile", str(TXN)],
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
        self.assertNotIn('receipt_is_current_commit()', source)
        self.assertIn('recover_receipt_state()', source)
        self.assertIn('WORKSPACE_SHELL_RECEIPT_RECOVERY=UNRESOLVED', source)
        self.assertIn('receipt_protocol":"staged-link-dirfsync-v1"', source)

        helper = TXN.read_text()
        self.assertIn('verify_inherited_lock_owner', helper)
        self.assertIn('fcntl.flock(inherited_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)', helper)
        self.assertIn('publish_receipt_exclusive', helper)
        self.assertIn('recover_receipt', helper)
        self.assertIn('os.link(stage, destination, follow_symlinks=False)', helper)
        self.assertIn('pass_fds=(lock_fd,)', helper)

        self.assertIn('"helper_registry_mutated":False', source)
        self.assertIn('"operator_trust_store_mutated":False', source)
        self.assertIn('"padataset_mutated":False', source)
        self.assertNotIn('/etc/workspace-shell/helpers/registry.json', source)
        self.assertNotIn('/etc/workspace-shell/approval/trusted-issuers.json', source)
        self.assertNotIn('/srv/workspace-shell/PADataset', source)
        self.assertNotIn('/opt/workspace-shell/runtime/plugins/workspace-shell', source)

    def test_check_held_accepts_actual_inherited_lock_owner(self):
        with tempfile.TemporaryDirectory() as td:
            lock = pathlib.Path(td) / "refresh.lock"
            lock.touch()
            fd = os.open(lock, os.O_RDONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(TXN),
                        "check-held",
                        "--lock-file",
                        str(lock),
                        "--inherited-fd",
                        str(fd),
                    ],
                    pass_fds=(fd,),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertIn("WORKSPACE_SHELL_REFRESH_LOCK_OWNERSHIP=PASS", proc.stdout)
            finally:
                os.close(fd)

    def test_check_held_rejects_same_inode_fd_owned_by_other_transaction(self):
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            lock = td / "refresh.lock"
            lock.touch()
            ready = td / "ready"
            release = td / "release"
            state = td / "state"
            state.write_text("old")
            proc_holder = multiprocessing.Process(
                target=holder,
                args=(str(lock), str(state), str(ready), str(release)),
            )
            proc_holder.start()
            self.assertTrue(wait_for(ready), "holder did not acquire lock")

            attacker_fd = os.open(lock, os.O_RDONLY)
            try:
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(TXN),
                        "check-held",
                        "--lock-file",
                        str(lock),
                        "--inherited-fd",
                        str(attacker_fd),
                    ],
                    pass_fds=(attacker_fd,),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 75, proc.stdout + proc.stderr)
                self.assertIn("WORKSPACE_SHELL_REFRESH_LOCK_OWNERSHIP=FAIL", proc.stdout)
            finally:
                os.close(attacker_fd)
                release.write_text("go")
                proc_holder.join(5)
            self.assertEqual(proc_holder.exitcode, 0)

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
            self.assertTrue(wait_for(ready), "first transaction did not enter mutation window")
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
            valid_receipt(source)
            dest1 = receipts / f"{first.name}.json"
            dest2 = receipts / f"{second.name}.json"
            mod.publish_receipt_exclusive(source, dest1)
            mod.publish_receipt_exclusive(source, dest2)
            self.assertTrue(dest1.exists())
            self.assertTrue(dest2.exists())
            with self.assertRaises(FileExistsError):
                mod.publish_receipt_exclusive(source, dest1)

    def test_receipt_directory_fsync_failure_is_unresolved_not_committed(self):
        mod = load_txn()
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            source = td / "receipt-source.json"
            destination = td / "receipt.json"
            valid_receipt(source)

            original = mod.fsync_directory
            calls = {"count": 0}

            def fail_final_dirsync(path):
                calls["count"] += 1
                if calls["count"] == 2:
                    raise OSError("injected final directory fsync failure")
                return original(path)

            with mock.patch.object(mod, "fsync_directory", side_effect=fail_final_dirsync):
                with self.assertRaises(mod.PublicationUnresolved):
                    mod.publish_receipt_exclusive(source, destination)

            self.assertTrue(destination.exists(), "atomic publication should be visible")
            self.assertEqual(
                mod.recover_receipt(
                    destination,
                    "tx-1",
                    "a" * 40,
                    "b" * 40,
                    fault="before_directory_fsync",
                ),
                mod.UNRESOLVED,
            )
            self.assertEqual(
                mod.recover_receipt(
                    destination,
                    "tx-1",
                    "a" * 40,
                    "b" * 40,
                ),
                mod.COMMITTED,
            )

    def test_interrupted_publication_requires_recovery_barrier(self):
        mod = load_txn()
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            source = td / "receipt-source.json"
            destination = td / "receipt.json"
            valid_receipt(source)

            with self.assertRaises(mod.PublicationUnresolved):
                mod.publish_receipt_exclusive(
                    source,
                    destination,
                    fault="after_publish",
                )

            self.assertTrue(destination.exists())
            self.assertEqual(
                mod.recover_receipt(
                    destination,
                    "tx-1",
                    "a" * 40,
                    "b" * 40,
                ),
                mod.COMMITTED,
            )

    def test_unpublished_staged_receipt_is_not_committed(self):
        mod = load_txn()
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            source = td / "receipt-source.json"
            destination = td / "receipt.json"
            valid_receipt(source)

            with self.assertRaises(InterruptedError):
                mod.publish_receipt_exclusive(
                    source,
                    destination,
                    fault="after_stage_fsync",
                )

            self.assertFalse(destination.exists())
            self.assertEqual(
                mod.recover_receipt(
                    destination,
                    "tx-1",
                    "a" * 40,
                    "b" * 40,
                ),
                mod.NOT_COMMITTED,
            )

    def test_git_head_acceptance_allows_only_exact_sha_or_one_terminal_newline(self):
        source = SCRIPT.read_text()
        self.assertIn('allowed={expected, expected + "\\n", expected + "\\r\\n"}', source)
        self.assertIn('stdout not in allowed', source)
        self.assertIn('optional terminal newline', source)
        self.assertNotIn('stdout.strip()', source)
        self.assertNotIn('stdout.rstrip()', source)

    def test_refresh_preserves_live_frontend_and_launcher_root_contract(self):
        source = SCRIPT.read_text()
        self.assertIn('frontend.get("authority_root","")', source)
        self.assertIn('(launcher.get("source_roots") or {}).get("workspace-control","")', source)
        self.assertIn('frontend authority_root is not the independent authority snapshot', source)
        self.assertIn('job launcher workspace-control source_root is unexpected', source)


if __name__ == "__main__":
    unittest.main()
