import importlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "workspace-shell"
REGISTRY = PLUGIN / "config" / "trusted-repositories.v1.json"
ROOT_CODE = PLUGIN / "root"
sys.path.insert(0, str(ROOT_CODE))
job_launcher = importlib.import_module("job_launcher")
candidate_materializer = importlib.import_module("candidate_materializer")

BINDING_VALIDATOR_PATH = PLUGIN / "install" / "validate_multirepo_upgrade_bindings.py"
_binding_spec = importlib.util.spec_from_file_location("validate_multirepo_upgrade_bindings", BINDING_VALIDATOR_PATH)
upgrade_bindings = importlib.util.module_from_spec(_binding_spec)
_binding_spec.loader.exec_module(upgrade_bindings)


class WorkspaceShellTrustedRepositoryOnboardingTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))

    @staticmethod
    def _valid_registry():
        return {
            "schema_version": 1,
            "registry_version": "workspace-shell-trusted-repositories.v1",
            "repositories": {
                "research-engine": {
                    "repository": "adamtrott78/research-engine",
                    "transport": "public_https",
                    "url": "https://github.com/adamtrott78/research-engine.git",
                    "profiles": ["git-read", "file-read"],
                }
            },
        }

    @classmethod
    def _malformed_registries(cls):
        fixtures = []
        base = cls._valid_registry()

        def changed(mutator):
            value = json.loads(json.dumps(base))
            mutator(value)
            fixtures.append(value)

        changed(lambda v: v.__setitem__("schema_version", True))
        changed(lambda v: (
            v["repositories"].__setitem__("bad/target", v["repositories"]["research-engine"]),
            v["repositories"].__delitem__("research-engine"),
        ))
        changed(lambda v: v["repositories"]["research-engine"].__setitem__("repository", "owner/repo/extra"))

        def repository_identity(value, identity):
            value["repositories"]["research-engine"]["repository"] = identity
            value["repositories"]["research-engine"]["url"] = f"https://github.com/{identity}.git"

        changed(lambda v: repository_identity(v, "../repo"))
        changed(lambda v: repository_identity(v, "_owner/repo"))
        changed(lambda v: repository_identity(v, "owner/.."))
        changed(lambda v: repository_identity(v, "owner/."))
        changed(lambda v: v["repositories"]["research-engine"].__setitem__("transport", "ssh_deploy_key"))
        changed(lambda v: v["repositories"]["research-engine"].__setitem__("url", "https://github.com/other/repo.git"))
        changed(lambda v: v["repositories"]["research-engine"].__setitem__("profiles", []))
        changed(lambda v: v["repositories"]["research-engine"].__setitem__("profiles", ["git-read", "git-read"]))
        changed(lambda v: v["repositories"]["research-engine"].__setitem__("profiles", ["git-read", "unknown-profile"]))
        return fixtures

    def test_root_services_reject_the_same_malformed_registry_before_materialization(self):
        cfg = {
            "trusted_repository_registry": "/etc/workspace-shell/trusted-repositories.v1.json",
        }
        for registry in self._malformed_registries():
            with self.subTest(registry=registry):
                with patch.object(job_launcher, "read_json_protected", return_value=registry):
                    with self.assertRaisesRegex(Exception, "TARGET_POLICY_INVALID"):
                        job_launcher.trusted_repository_policy(cfg, "research-engine")

                with patch.object(candidate_materializer, "load_json", return_value=registry), \
                     patch.object(candidate_materializer, "git_env") as git_env, \
                     patch.object(candidate_materializer, "_materialize_validated_source") as materialize:
                    with self.assertRaisesRegex(Exception, "SOURCE_CONFIG_INVALID"):
                        candidate_materializer.materialize(cfg, "research-engine", "a" * 40)
                    git_env.assert_not_called()
                    materialize.assert_not_called()

    def test_root_services_reject_unregistered_or_noncanonical_registry_before_dispatch(self):
        cfg = {
            "trusted_repository_registry": "/etc/workspace-shell/trusted-repositories.v1.json",
        }
        registry = self._valid_registry()

        with patch.object(job_launcher, "read_json_protected", return_value=registry):
            with self.assertRaisesRegex(Exception, "TARGET_NOT_AUTHORIZED"):
                job_launcher.trusted_repository_policy(cfg, "workspace-control")

        with patch.object(candidate_materializer, "load_json", return_value=registry), \
             patch.object(candidate_materializer, "git_env") as git_env, \
             patch.object(candidate_materializer, "_materialize_validated_source") as materialize:
            with self.assertRaisesRegex(Exception, "SOURCE_UNCONFIGURED"):
                candidate_materializer.materialize(cfg, "workspace-control", "a" * 40)
            git_env.assert_not_called()
            materialize.assert_not_called()

        bad_cfg = {
            "trusted_repository_registry": "/etc/workspace-shell/alternate.json",
        }
        with self.assertRaisesRegex(Exception, "CONFIG_INVALID"):
            job_launcher.trusted_repository_policy(bad_cfg, "research-engine")
        with self.assertRaisesRegex(Exception, "CONFIG_INVALID"):
            candidate_materializer.trusted_repository(bad_cfg, "research-engine")

    def test_launcher_profile_denial_occurs_before_materializer_rpc(self):
        cfg = {
            "trusted_repository_registry": "/etc/workspace-shell/trusted-repositories.v1.json",
        }
        request = {
            "schema": "workspace-shell-job-request.v1",
            "operation": "exec",
            "task_id": "task-registry",
            "target": "research-engine",
            "expected_sha": "a" * 40,
            "authority_sha": "b" * 40,
            "profile": "file-read",
            "argv": ["-c", "1", "--", "README.md"],
            "cwd": ".",
            "timeout_ms": 1000,
        }
        registry = self._valid_registry()
        registry["repositories"]["research-engine"]["profiles"] = ["git-read"]
        with patch.object(job_launcher, "read_json_protected", return_value=registry), \
             patch.object(job_launcher, "candidate_materializer_rpc") as materialize:
            with self.assertRaisesRegex(Exception, "TARGET_PROFILE_DENIED"):
                job_launcher.run_request(cfg, {"profiles": {}}, request)
            materialize.assert_not_called()

    def test_upgrade_binding_validator_separates_old_execution_from_new_reviewed_runtime(self):
        old_exec = "7" * 40
        pad_exec = "8" * 40
        reviewed_runtime = "9" * 40
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            active = root / "tasks" / "active"
            active.mkdir(parents=True)

            (active / "workspace-shell-multirepo-research-v1.json").write_text(
                json.dumps({
                    "task_id": "workspace-shell-multirepo-research-v1",
                    "status": "IN_PROGRESS",
                    "repositories": [
                        {"name": "workspace-control", "remote": {"checkpoint_sha": old_exec}},
                        {"name": "PADataset", "remote": {"checkpoint_sha": pad_exec}},
                    ],
                }),
                encoding="utf-8",
            )
            (active / "mth602-final-multisurrogate-dqnguard-v1.json").write_text(
                json.dumps({
                    "task_id": "mth602-final-multisurrogate-dqnguard-v1",
                    "status": "IN_PROGRESS",
                    "repositories": [
                        {"name": "PADataset", "remote": {"checkpoint_sha": pad_exec}},
                    ],
                }),
                encoding="utf-8",
            )
            (active / "workspace-shell-trusted-repository-onboarding-v1.json").write_text(
                json.dumps({
                    "task_id": "workspace-shell-trusted-repository-onboarding-v1",
                    "status": "IN_PROGRESS",
                    "checkpoints": [{
                        "id": "reviewed-runtime-source",
                        "kind": "git_commit",
                        "identity": reviewed_runtime,
                    }],
                }),
                encoding="utf-8",
            )

            result = upgrade_bindings.validate_bindings(
                root,
                old_exec,
                pad_exec,
                reviewed_runtime,
            )
            self.assertEqual(result["workspace_control_execution_sha"], old_exec)
            self.assertEqual(result["reviewed_runtime_sha"], reviewed_runtime)
            with self.assertRaisesRegex(SystemExit, "does not bind exact reviewed runtime"):
                upgrade_bindings.validate_bindings(
                    root,
                    old_exec,
                    pad_exec,
                    "a" * 40,
                )

    def test_reviewed_runtime_asset_restore_is_behavioral_and_symmetric(self):
        upgrade = (PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh").read_text()
        start = upgrade.index("backup_path() {")
        end = upgrade.index("\n\nfor p in \\", start)
        functions = upgrade[start:end]

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            backup = root / "backup"
            backup.mkdir()
            registry = root / "trusted-repositories.v1.json"
            candidate = root / "workspace-shell-candidate-materializer.service"
            launcher = root / "workspace-shell-job-launcher.service"
            mcp = root / "workspace-shell-mcp.service"
            paths = [registry, candidate, launcher, mcp]
            for index, path in enumerate(paths):
                path.write_text(f"old-{index}\n", encoding="utf-8")

            script = root / "restore-probe.sh"
            script.write_text(textwrap.dedent(f"""
                #!/usr/bin/env bash
                set -euo pipefail
                BACKUP={str(backup)!r}
                sudo() {{ "$@"; }}
                {functions}

                registry={str(registry)!r}
                candidate={str(candidate)!r}
                launcher={str(launcher)!r}
                mcp={str(mcp)!r}

                for path in "$registry" "$candidate" "$launcher" "$mcp"; do
                  backup_path "$path"
                done
                printf 'new-registry\n' >"$registry"
                printf 'new-candidate\n' >"$candidate"
                printf 'new-launcher\n' >"$launcher"
                printf 'new-mcp\n' >"$mcp"

                # This models WORKSPACE_SHELL_TEST_FAIL_AFTER_RUNTIME_INSTALL=1:
                # the reviewed assets have been installed and rollback begins.
                restore_reviewed_runtime_assets \
                  "$registry" "$candidate" "$launcher" "$mcp" 1 1 1 1

                grep -qx 'old-0' "$registry"
                grep -qx 'old-1' "$candidate"
                grep -qx 'old-2' "$launcher"
                grep -qx 'old-3' "$mcp"

                rm -f "$registry" "$candidate" "$launcher" "$mcp"
                printf 'new-registry\n' >"$registry"
                printf 'new-candidate\n' >"$candidate"
                printf 'new-launcher\n' >"$launcher"
                printf 'new-mcp\n' >"$mcp"
                restore_reviewed_runtime_assets \
                  "$registry" "$candidate" "$launcher" "$mcp" 0 0 0 0
                test ! -e "$registry"
                test ! -e "$candidate"
                test ! -e "$launcher"
                test ! -e "$mcp"
                echo REVIEWED_RUNTIME_ROLLBACK=PASS
            """), encoding="utf-8")
            script.chmod(0o755)
            cp = subprocess.run(
                ["/usr/bin/bash", str(script)],
                cwd=ROOT,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("REVIEWED_RUNTIME_ROLLBACK=PASS", cp.stdout)
            self.assertIn(
                'WORKSPACE_SHELL_TEST_FAIL_AFTER_RUNTIME_INSTALL',
                upgrade,
            )

    def test_registry_is_explicit_and_research_engine_is_least_privilege(self):
        self.assertEqual(self.registry["schema_version"], 1)
        self.assertEqual(
            self.registry["registry_version"],
            "workspace-shell-trusted-repositories.v1",
        )
        repos = self.registry["repositories"]
        self.assertEqual(
            set(repos),
            {"workspace-control", "PADataset", "research-engine"},
        )
        self.assertEqual(
            repos["research-engine"]["repository"],
            "adamtrott78/research-engine",
        )
        self.assertEqual(
            repos["research-engine"]["url"],
            "https://github.com/adamtrott78/research-engine.git",
        )
        self.assertEqual(repos["research-engine"]["transport"], "public_https")
        self.assertEqual(
            set(repos["research-engine"]["profiles"]),
            {
                "git-read",
                "pytest-bounded",
                "candidate-pytest",
                "file-list",
                "file-read",
                "file-hash",
            },
        )
        self.assertNotIn("research-bounded", repos["research-engine"]["profiles"])
        self.assertNotIn("validation-bounded", repos["research-engine"]["profiles"])

    def test_frontend_schema_is_registry_driven_not_target_enum_driven(self):
        source = (PLUGIN / "server.js").read_text(encoding="utf-8")
        self.assertIn("loadTrustedRepositoryRegistry()", source)
        self.assertIn("const trustedTargets = Object.keys", source)
        self.assertIn("repositoryPolicy(args.target)", source)
        self.assertIn("trustedTargets,", source)
        self.assertIn("assertTargetProfile(args.target, args.profile, policy.profiles)", source)
        self.assertNotIn('target: z.enum(["workspace-control", "PADataset"])', source)
        self.assertNotIn('target: z.enum(["workspace-control", "PADataset", "workspace-shell"])', source)

    def test_root_launcher_and_materializer_share_the_root_owned_registry(self):
        launcher = (PLUGIN / "root" / "job_launcher.py").read_text(encoding="utf-8")
        materializer = (PLUGIN / "root" / "candidate_materializer.py").read_text(encoding="utf-8")
        self.assertIn("trusted_repository_registry", launcher)
        self.assertIn("read_json_protected", launcher)
        self.assertIn("from registry_policy import load_trusted_repository_policy", launcher)
        self.assertIn("trusted_repository_registry", materializer)
        self.assertIn("from registry_policy import load_trusted_repository_policy", materializer)
        self.assertIn("load_trusted_repository_policy(", materializer)
        policy = (PLUGIN / "root" / "registry_policy.py").read_text(encoding="utf-8")
        self.assertIn("workspace-shell-trusted-repositories.v1", policy)
        self.assertIn('TRUSTED_REPOSITORY_REGISTRY_PATH = "/etc/workspace-shell/trusted-repositories.v1.json"', policy)
        self.assertIn('if entry.get("transport") != "public_https":', policy)
        self.assertIn('REPOSITORY_RE.fullmatch(repository)', policy)
        self.assertIn("SOURCE_REPOSITORY_MISMATCH", launcher)
        self.assertIn("def trusted_repository(cfg, target):", materializer)
        self.assertNotIn(
            '"workspace-control": "adamtrott78/workspace-control"',
            materializer,
        )
        self.assertNotIn(
            '"PADataset": "adamtrott78/PADataset"',
            materializer,
        )

    def test_install_and_upgrade_paths_preserve_registry_atomically(self):
        render = (PLUGIN / "install" / "render_install.py").read_text(encoding="utf-8")
        activate = (PLUGIN / "install" / "activate_live.sh").read_text(encoding="utf-8")
        upgrade = (PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh").read_text(encoding="utf-8")
        self.assertIn(
            'trusted_repository_registry = "/etc/workspace-shell/trusted-repositories.v1.json"',
            render,
        )
        self.assertIn(
            '("trusted-repositories.v1.json", "trusted-repositories.v1.json")',
            render,
        )
        self.assertIn(
            '/etc/workspace-shell/trusted-repositories.v1.json',
            activate,
        )
        self.assertIn(
            'TRUSTED_REPOSITORY_REGISTRY_PREEXISTING=0',
            upgrade,
        )
        self.assertIn(
            'restore_reviewed_runtime_assets',
            upgrade,
        )
        self.assertIn(
            'sudo install -o root -g root -m 0644 "$RUNTIME_FETCH/plugins/workspace-shell/config/trusted-repositories.v1.json" /etc/workspace-shell/trusted-repositories.v1.json',
            upgrade,
        )
        for unit in (
            "workspace-shell-candidate-materializer.service",
            "workspace-shell-job-launcher.service",
            "workspace-shell-mcp.service",
        ):
            self.assertIn(f"/etc/systemd/system/{unit}", upgrade)
        self.assertIn(
            'fdata["trusted_repository_registry"] = "/etc/workspace-shell/trusted-repositories.v1.json"',
            upgrade,
        )
        self.assertIn(
            'data["trusted_repository_registry"] = "/etc/workspace-shell/trusted-repositories.v1.json"',
            upgrade,
        )

    def test_service_sandboxes_expose_registry_read_only(self):
        for name in (
            "workspace-shell-candidate-materializer.service.in",
            "workspace-shell-job-launcher.service.in",
            "workspace-shell-mcp.service.in",
        ):
            text = (PLUGIN / "install" / name).read_text(encoding="utf-8")
            self.assertIn(
                "/etc/workspace-shell/trusted-repositories.v1.json",
                text,
            )
            self.assertIn("ProtectSystem=strict", text)

    def test_canonical_onboarding_procedure_contains_cold_start_acceptance(self):
        procedure = (
            ROOT / "procedures" / "workspace_shell_repository_onboarding_v1.md"
        ).read_text(encoding="utf-8")
        for marker in (
            "TASK_SHA_MISMATCH",
            "source_dirty=false",
            "TASK_TARGET_DENIED",
            "current-main dynamic admission",
            "trusted-repositories.v1.json",
            "research-engine",
            "Refresh tools",
        ):
            self.assertIn(marker, procedure)


if __name__ == "__main__":
    unittest.main()
