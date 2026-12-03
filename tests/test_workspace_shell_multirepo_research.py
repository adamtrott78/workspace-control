import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "workspace-shell"
sys.path.insert(0, str(PLUGIN / "root"))
job_launcher = importlib.import_module("job_launcher")
candidate_materializer = importlib.import_module("candidate_materializer")


class WorkspaceShellMultirepoResearchTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((PLUGIN / "config" / "profiles.v1.json").read_text())

    def test_padataset_profile_matrix_is_fail_closed(self):
        for profile in ("git-read", "candidate-pytest", "file-list", "file-read", "file-hash", "research-bounded"):
            job_launcher.assert_target_profile("PADataset", profile)
        with self.assertRaisesRegex(Exception, "TARGET_PROFILE_DENIED"):
            job_launcher.assert_target_profile("PADataset", "validation-bounded")
        with self.assertRaisesRegex(Exception, "TARGET_PROFILE_DENIED"):
            job_launcher.assert_target_profile("workspace-control", "research-bounded")
        with self.assertRaisesRegex(Exception, "TARGET_PROFILE_DENIED"):
            job_launcher.assert_target_profile("unknown", "git-read")

    def test_evidence_profiles_are_read_only_and_bounded(self):
        listing = job_launcher.resolve_profile(
            self.manifest,
            "file-list",
            ["results", "-maxdepth", "4", "-type", "f", "-name", "*.csv", "-print"],
        )
        self.assertEqual(listing["executable"], "/usr/bin/find")
        self.assertFalse(listing["write_scratch"])

        reader = job_launcher.resolve_profile(
            self.manifest,
            "file-read",
            ["-c", "65536", "--", "results/example.csv"],
        )
        self.assertEqual(reader["executable"], "/usr/bin/head")
        self.assertFalse(reader["write_scratch"])

        hasher = job_launcher.resolve_profile(
            self.manifest,
            "file-hash",
            ["results/example.csv"],
        )
        self.assertEqual(hasher["executable"], "/usr/bin/sha256sum")
        self.assertFalse(hasher["write_scratch"])

        with self.assertRaisesRegex(Exception, "PROFILE_ARGV_DENIED"):
            job_launcher.resolve_profile(
                self.manifest,
                "file-read",
                ["-c", "65537", "--", "results/example.csv"],
            )

    def test_research_profile_is_sandbox_copy_only(self):
        resolved = job_launcher.resolve_profile(
            self.manifest,
            "research-bounded",
            ["experiments/pa_eval_osr_one.py", "--help"],
        )
        self.assertEqual(resolved["executable"], "/usr/bin/python3")
        self.assertTrue(resolved["write_scratch"])
        self.assertEqual(resolved["argv"][:2], ["-B", "experiments/pa_eval_osr_one.py"])
        self.assertEqual(self.manifest["profiles"]["research-bounded"]["network"], "deny")

        contract_test = job_launcher.resolve_profile(
            self.manifest,
            "research-bounded",
            ["tests/test_multisurrogate_dqnguard.py"],
        )
        self.assertEqual(
            contract_test["argv"],
            ["-B", "tests/test_multisurrogate_dqnguard.py"],
        )
        self.assertEqual(contract_test["env"]["PYTHONPATH"], "/workspace")
        self.assertEqual(
            contract_test["env"]["LD_LIBRARY_PATH"],
            "/usr/lib/x86_64-linux-gnu/blas:"
            "/usr/lib/x86_64-linux-gnu/lapack:"
            "/usr/lib/x86_64-linux-gnu:"
            "/lib/x86_64-linux-gnu",
        )
        with self.assertRaisesRegex(Exception, "PROFILE_ARGV_DENIED"):
            job_launcher.resolve_profile(
                self.manifest,
                "research-bounded",
                ["tests/test_other_research.py"],
            )
        with self.assertRaisesRegex(Exception, "PROFILE_ARGV_DENIED"):
            job_launcher.resolve_profile(
                self.manifest,
                "research-bounded",
                ["papers/not-authorized.py"],
            )

    def test_task_capsules_validate_and_handoffs_match_renderer(self):
        for stem in (
            "workspace-shell-multirepo-research-v1",
            "mth602-final-multisurrogate-dqnguard-v1",
        ):
            task = ROOT / "tasks" / "active" / f"{stem}.json"
            handoff = task.with_suffix(".md")
            validated = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "workspace_control.py"),
                    "task-validate",
                    "--file",
                    str(task),
                    "--json",
                ],
                cwd=ROOT,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)
            with tempfile.TemporaryDirectory() as td:
                rendered = Path(td) / "handoff.md"
                cp = subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "scripts" / "workspace_control.py"),
                        "task-render",
                        "--file",
                        str(task),
                        "--output",
                        str(rendered),
                    ],
                    cwd=ROOT,
                    check=False,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
                self.assertEqual(handoff.read_text(), rendered.read_text())

    def test_upgrade_operator_shell_syntax(self):
        upgrade = PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh"
        cp = subprocess.run(
            ["/usr/bin/bash", "-n", str(upgrade)],
            cwd=ROOT,
            check=False,
            text=True,
            capture_output=True,
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    def test_install_and_upgrade_separate_clean_execution_from_historical_evidence(self):
        render = (PLUGIN / "install" / "render_install.py").read_text()
        self.assertIn('padataset_root = "/srv/workspace-shell/PADataset"', render)
        self.assertIn('padataset_evidence_root = "/srv/workspace-shell/PADataset-evidence"', render)
        self.assertIn('"PADataset": padataset_root', render)
        self.assertIn('"evidence_roots": {"PADataset": padataset_evidence_root}', render)

        upgrade = (PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh").read_text()
        self.assertIn('AUTHORITY_ROOT="/etc/workspace-shell/authority"', upgrade)
        self.assertIn('EXPECTED_AUTHORITY_SHA="${1:-}"', upgrade)
        self.assertIn('EXPECTED_EXEC_SHA="${2:-}"', upgrade)
        self.assertIn('DURABLE_TASK_BINDINGS=PASS', upgrade)
        self.assertIn('sudo cp -a --reflink=auto "$ROOT/." "$AUTH_NEXT/"', upgrade)
        self.assertIn('sudo cp -a --reflink=auto "$WC_FETCH/." "$WC_NEXT/"', upgrade)
        self.assertIn('restore "$AUTHORITY_ROOT"', upgrade)
        self.assertIn('sudo cp -a "$WC_FETCH/plugins/workspace-shell" "$RUNTIME_PLUGIN"', upgrade)
        self.assertIn("workspace-shell-multirepo-research-v1", upgrade)
        self.assertIn("mth602-final-multisurrogate-dqnguard-v1", upgrade)
        self.assertIn("LOCAL_TASK_AUTHORITY=PASS", upgrade)
        self.assertIn("17e1147614f27702e43565089d618182ff71c5af", upgrade)
        self.assertIn('PAD_EVIDENCE_ROOT="${PADATASET_CHECKOUT:-$HOME/adamArchives/Adam/varMax/PADataset}"', upgrade)
        self.assertIn('git clone --filter=blob:none --no-checkout "$PAD_EXEC_REPO_URL" "$PAD_FETCH"', upgrade)
        self.assertIn('mount --bind "$PAD_EVIDENCE_ROOT" "$EVIDENCE_MOUNT"', upgrade)
        self.assertIn('remount,bind,ro,nosuid,nodev,noexec', upgrade)
        self.assertIn('EVIDENCE_MOUNT_PREEXISTING=0', upgrade)
        self.assertIn("verify_existing_evidence_mount()", upgrade)
        self.assertIn("stat -Lc '%d:%i'", upgrade)
        self.assertIn('existing bind is not read-only', upgrade)
        self.assertIn('existing bind is missing $required', upgrade)
        self.assertIn('already present and verified safe; reusing it', upgrade)
        self.assertIn('chmod -R a+rX,go-w "$AUTH_NEXT" "$WC_NEXT" "$PAD_NEXT"', upgrade)
        self.assertIn('trap \'rollback "$?"\' EXIT', upgrade)
        self.assertIn("rollback() {", upgrade)
        self.assertIn('rc="$1"', upgrade)
        self.assertIn("MCP_READY=0", upgrade)
        self.assertIn("for attempt in $(seq 1 20)", upgrade)
        self.assertIn("LOCAL_MCP_READY=PASS", upgrade)
        self.assertIn('rollback "$rc"', upgrade)
        self.assertIn('BACKUP_NODE_MODULES="$BACKUP_RUNTIME_PLUGIN/node_modules"', upgrade)
        self.assertIn('sudo cp -a "$BACKUP_NODE_MODULES" "$RUNTIME_PLUGIN/node_modules"', upgrade)
        self.assertIn('"@modelcontextprotocol/ext-apps"', upgrade)
        self.assertIn('RUNTIME_NODE_DEPENDENCIES=PASS', upgrade)
        self.assertIn('LOCAL_MCP_DISCOVERY=PASS', upgrade)
        self.assertIn('"method":"tools/list"', upgrade)
        self.assertIn('"PADataset"', upgrade)
        self.assertIn('"research-bounded"', upgrade)
        self.assertIn('"historical_checkout_mutated": False', upgrade)
        self.assertIn('data.setdefault("evidence_roots", {})', upgrade)
        self.assertIn("/srv/workspace-shell/PADataset-evidence", upgrade)
        self.assertIn("attempting rollback", upgrade)

    def test_authority_resolver_pins_current_main_and_returns_exact_task_capsule(self):
        authority_sha = "a" * 40
        authority_tree = "b" * 40
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            task_dir = root / "tasks" / "active"
            task_dir.mkdir(parents=True)
            task = {
                "schema_version": 2,
                "task_id": "task-abc",
                "status": "IN_PROGRESS",
                "repositories": [],
            }
            task_path = task_dir / "task-abc.json"
            task_path.write_text(json.dumps(task))
            task_path.chmod(0o644)
            cfg = {
                "authority_branch": "main",
                "sources": {
                    "workspace-control": {
                        "repository": "adamtrott78/workspace-control",
                        "transport": "public_https",
                        "url": "https://github.com/adamtrott78/workspace-control.git",
                    }
                },
            }
            with patch.object(
                candidate_materializer,
                "run_git",
                return_value=f"{authority_sha}\trefs/heads/main",
            ), patch.object(
                candidate_materializer,
                "materialize",
                return_value={
                    "path": str(root),
                    "candidate_sha": authority_sha,
                    "candidate_tree": authority_tree,
                    "repository": "adamtrott78/workspace-control",
                    "transport": "public_https",
                    "cache_hit": False,
                },
            ):
                resolved = candidate_materializer.resolve_authority_task(cfg, "task-abc")
            self.assertEqual(resolved["authority_sha"], authority_sha)
            self.assertEqual(resolved["authority_tree"], authority_tree)
            self.assertEqual(resolved["authority_branch"], "main")
            self.assertEqual(resolved["task_path"], "tasks/active/task-abc.json")
            self.assertEqual(resolved["capsule"], task)

    def test_exact_sha_materializer_replaces_global_task_source_checkout(self):
        launcher = (PLUGIN / "root" / "job_launcher.py").read_text()
        run_request = launcher[launcher.index("def run_request("):]
        self.assertIn('source_root, materialized = candidate_materializer_rpc(', run_request)
        self.assertIn('task_checkpoint_sha != expected_sha', run_request)
        self.assertIn('"TASK_CHECKPOINT_SHA_MISMATCH"', run_request)
        self.assertNotIn('source_root = cfg.get("source_roots", {}).get(request["target"])', run_request)
        self.assertIn('"authority_sha": authority_sha', run_request)

        server = (PLUGIN / "server.js").read_text()
        self.assertIn('async function resolveTaskAuthority(', server)
        self.assertIn('"workspace-shell-authority-resolve.v1"', server)
        self.assertIn('authorizeTaskCapsule({', server)
        self.assertIn('authorizeCandidateCapsule({', server)
        self.assertNotIn('loadTaskCapsule(config.authority_root', server)
        self.assertNotIn('authorizeTaskExecution({\n          authorityRoot: config.authority_root', server)

    def test_materializer_authority_resolution_is_fixed_repo_fixed_branch_and_peer_bounded(self):
        source = (PLUGIN / "root" / "candidate_materializer.py").read_text()
        self.assertIn('def resolve_authority_task(cfg, task_id):', source)
        self.assertIn('run_git(["ls-remote", "--heads", source["url"], ref]', source)
        self.assertIn('"workspace-control": "adamtrott78/workspace-control"', source)
        self.assertIn('schema == "workspace-shell-authority-resolve.v1"', source)
        self.assertIn('uid != int(cfg.get("frontend_uid", -1))', source)
        self.assertIn('schema == "workspace-shell-candidate-materialize.v1"', source)
        self.assertIn('if uid != 0:', source)
        self.assertIn('os.chmod(sock_path, 0o660)', source)

        render = (PLUGIN / "install" / "render_install.py").read_text()
        self.assertIn('"authority_resolver_socket": control_root + "/candidate-materializer.sock"', render)
        self.assertIn('"authority_branch": "main"', render)
        self.assertIn('"frontend_uid": frontend_uid', render)
        self.assertIn('"frontend_gid": frontend_gid', render)

    def test_live_upgrade_installs_and_rolls_back_materializer_authority_path(self):
        upgrade = (PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh").read_text()
        for marker in (
            "workspace-shell-candidate-materializer.service",
            "/etc/workspace-shell/candidate-materializer.json",
            "/var/lib/workspace-shell/candidates",
            'fdata["authority_resolver_socket"] = "/run/workspace-shell-control/candidate-materializer.sock"',
            '"authority_branch": "main"',
            "CANDIDATE_CONFIG_PREEXISTING",
            "CANDIDATE_UNIT_PREEXISTING",
        ):
            self.assertIn(marker, upgrade)

        activate = (PLUGIN / "install" / "activate_live.sh").read_text()
        self.assertIn("workspace-shell-candidate-materializer.service", activate)
        self.assertIn('/etc/workspace-shell/candidate-materializer.json', activate)
        self.assertIn('root/candidate_materializer.py', activate)

    def test_candidate_job_scratch_creates_safe_evidence_mountpoint(self):
        with tempfile.TemporaryDirectory() as td:
            workspace = Path(td) / "workspace"
            workspace.mkdir()
            mountpoint = job_launcher.ensure_evidence_mountpoint(workspace)
            self.assertEqual(
                mountpoint,
                workspace / "local_artifacts" / "evidence",
            )
            self.assertTrue(mountpoint.is_dir())
            self.assertFalse(mountpoint.is_symlink())

    def test_candidate_job_scratch_rejects_evidence_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            workspace = Path(td) / "workspace"
            workspace.mkdir()
            target = Path(td) / "outside"
            target.mkdir()
            (workspace / "local_artifacts").symlink_to(target, target_is_directory=True)
            with self.assertRaisesRegex(Exception, "EVIDENCE_MOUNTPOINT_INVALID"):
                job_launcher.ensure_evidence_mountpoint(workspace)

    def test_candidate_job_scratch_rejects_non_directory_evidence_path(self):
        with tempfile.TemporaryDirectory() as td:
            workspace = Path(td) / "workspace"
            evidence_parent = workspace / "local_artifacts"
            evidence_parent.mkdir(parents=True)
            (evidence_parent / "evidence").write_text("not a mountpoint")
            with self.assertRaisesRegex(Exception, "EVIDENCE_MOUNTPOINT_INVALID"):
                job_launcher.ensure_evidence_mountpoint(workspace)

    def test_launcher_binds_evidence_inside_workspace_without_schema_change(self):
        source = (PLUGIN / "root" / "job_launcher.py").read_text()
        self.assertIn('def build_bwrap_command(cfg, workspace_path, cwd, resolved, evidence_root=None):', source)
        self.assertIn('"/workspace/local_artifacts/evidence"', source)
        self.assertIn('"EVIDENCE_NOT_READ_ONLY_MOUNT"', source)
        self.assertIn('cfg.get("evidence_roots", {}).get(request["target"])', source)


if __name__ == "__main__":
    unittest.main()
