import importlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import time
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

    def test_root_services_accept_equivalent_numeric_schema_versions(self):
        cfg = {
            "trusted_repository_registry": "/etc/workspace-shell/trusted-repositories.v1.json",
        }
        base = self._valid_registry()
        encoded = json.dumps(base)
        for literal in ("1.0", "1e0"):
            registry = json.loads(encoded.replace('"schema_version": 1', f'"schema_version": {literal}', 1))
            self.assertIs(type(registry["schema_version"]), float)
            self.assertEqual(registry["schema_version"], 1.0)

            with patch.object(job_launcher, "read_json_protected", return_value=registry):
                policy = job_launcher.trusted_repository_policy(cfg, "research-engine")
                self.assertEqual(policy["repository"], "adamtrott78/research-engine")

            with patch.object(candidate_materializer, "load_json", return_value=registry):
                policy = candidate_materializer.trusted_repository(cfg, "research-engine")
                self.assertEqual(policy["repository"], "adamtrott78/research-engine")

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

    def test_production_post_install_injection_runs_exit_trap_and_restores_assets(self):
        if os.environ.get("GITHUB_ACTIONS") != "true":
            self.skipTest("isolated production rollback fixture runs only on GitHub-hosted CI")
        if subprocess.run(
            ["/usr/bin/sudo", "-n", "true"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode != 0:
            self.skipTest("passwordless sudo is required for isolated system-path fixture")

        upgrade = PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh"
        shell_task = json.loads(
            (ROOT / "tasks" / "active" / "workspace-shell-multirepo-research-v1.json").read_text()
        )
        onboarding_task = json.loads(
            (ROOT / "tasks" / "active" / "workspace-shell-trusted-repository-onboarding-v1.json").read_text()
        )

        def checkpoint(task, repository):
            for entry in task["repositories"]:
                if entry["name"] == repository:
                    return entry["remote"]["checkpoint_sha"]
            raise AssertionError(f"missing repository checkpoint: {repository}")

        expected_exec = checkpoint(shell_task, "workspace-control")
        expected_pad = checkpoint(shell_task, "PADataset")
        runtime = [
            item["identity"]
            for item in onboarding_task["checkpoints"]
            if item.get("id") == "reviewed-runtime-source"
        ]
        self.assertEqual(len(runtime), 1)
        expected_runtime = runtime[0]
        authority_sha = subprocess.check_output(
            ["/usr/bin/git", "-C", str(ROOT), "rev-parse", "HEAD"],
            text=True,
        ).strip()

        for sha in (expected_exec, expected_runtime):
            if subprocess.run(
                ["/usr/bin/git", "-C", str(ROOT), "cat-file", "-e", f"{sha}^{{commit}}"],
                check=False,
            ).returncode != 0:
                subprocess.run(
                    ["/usr/bin/git", "-C", str(ROOT), "fetch", "--no-tags", "origin", sha],
                    check=True,
                    timeout=60,
                )

        protected = [
            Path("/etc/workspace-shell"),
            Path("/srv/workspace-shell"),
            Path("/opt/workspace-shell"),
            Path("/var/lib/workspace-shell"),
            Path("/etc/systemd/system/workspace-shell-candidate-materializer.service"),
            Path("/etc/systemd/system/workspace-shell-job-launcher.service"),
            Path("/etc/systemd/system/workspace-shell-mcp.service"),
        ]
        for protected_path in protected:
            exists = subprocess.run(
                ["/usr/bin/sudo", "-n", "test", "-e", str(protected_path)],
                check=False,
            ).returncode == 0
            self.assertFalse(
                exists,
                f"refusing isolated rollback fixture because {protected_path} already exists",
            )

        with tempfile.TemporaryDirectory() as td_raw:
            td = Path(td_raw)
            evidence = td / "evidence"
            subprocess.run(
                ["/usr/bin/git", "clone", "--filter=blob:none", "--no-checkout",
                 "https://github.com/adamtrott78/PADataset.git", str(evidence)],
                check=True,
                timeout=90,
                stdout=subprocess.DEVNULL,
            )
            subprocess.run(
                ["/usr/bin/git", "-C", str(evidence), "checkout", "--detach", expected_pad],
                check=True,
                timeout=90,
                stdout=subprocess.DEVNULL,
            )

            authority_repo = td / "authority"
            subprocess.run(
                ["/usr/bin/git", "clone", "--no-local", "--no-checkout",
                 str(ROOT), str(authority_repo)],
                check=True,
                timeout=60,
                stdout=subprocess.DEVNULL,
            )
            subprocess.run(
                ["/usr/bin/git", "-C", str(authority_repo), "fetch",
                 "--no-tags", str(ROOT), authority_sha],
                check=True,
                timeout=60,
                stdout=subprocess.DEVNULL,
            )
            subprocess.run(
                ["/usr/bin/git", "-C", str(authority_repo), "checkout",
                 "--detach", authority_sha],
                check=True,
                timeout=60,
                stdout=subprocess.DEVNULL,
            )
            self.assertEqual(
                subprocess.check_output(
                    ["/usr/bin/git", "-C", str(authority_repo),
                     "status", "--porcelain=v1", "--untracked-files=normal"],
                    text=True,
                ),
                "",
            )
            upgrade_fixture = (
                authority_repo / "plugins" / "workspace-shell" / "install"
                / "upgrade_multirepo_padataset_v1.sh"
            )

            backup_paths = []
            try:
                for case_index, expected_assets in enumerate(("present", "absent")):
                    if case_index:
                        time.sleep(1.1)

                    subprocess.run(
                        ["/usr/bin/sudo", "-n", "rm", "-rf",
                         "/etc/workspace-shell", "/srv/workspace-shell",
                         "/opt/workspace-shell", "/var/lib/workspace-shell"],
                        check=True,
                    )
                    subprocess.run(
                        ["/usr/bin/sudo", "-n", "rm", "-f",
                         "/etc/systemd/system/workspace-shell-candidate-materializer.service",
                         "/etc/systemd/system/workspace-shell-job-launcher.service",
                         "/etc/systemd/system/workspace-shell-mcp.service"],
                        check=True,
                    )
                    for directory in (
                        "/etc/workspace-shell/authority",
                        "/srv/workspace-shell/workspace-control",
                        "/srv/workspace-shell/PADataset",
                        "/opt/workspace-shell/runtime/plugins/workspace-shell/node_modules/@modelcontextprotocol/sdk",
                        "/opt/workspace-shell/runtime/plugins/workspace-shell/node_modules/@modelcontextprotocol/ext-apps",
                        "/opt/workspace-shell/runtime/plugins/workspace-shell/node_modules/zod",
                        "/opt/workspace-shell/node/bin",
                        "/opt/workspace-shell/node/ssl",
                    ):
                        subprocess.run(
                            ["/usr/bin/sudo", "-n", "install", "-d", "-m", "0755", directory],
                            check=True,
                        )

                    fixture_files = {
                        "/etc/workspace-shell/frontend.json": json.dumps({
                            "authority_root": "/etc/workspace-shell/authority",
                            "frontend_uid": os.getuid(),
                            "frontend_gid": os.getgid(),
                        }) + "\n",
                        "/etc/workspace-shell/job-launcher.json": json.dumps({
                            "worker_gid": os.getgid(),
                        }) + "\n",
                        "/etc/workspace-shell/candidate-materializer.json": "old-candidate-config\n",
                        "/etc/workspace-shell/broker-verifier.json": "{}\n",
                        "/etc/workspace-shell/profiles.v1.json": "old-profiles\n",
                        "/opt/workspace-shell/runtime/plugins/workspace-shell/original-runtime-marker": "old-runtime\n",
                        "/opt/workspace-shell/node/ssl/openssl.cnf": "# isolated rollback fixture\n",
                        "/opt/workspace-shell/node/bin/node": "#!/usr/bin/env bash\nexit 0\n",
                    }
                    if expected_assets == "present":
                        fixture_files.update({
                            "/etc/workspace-shell/trusted-repositories.v1.json": "old-registry\n",
                            "/etc/systemd/system/workspace-shell-candidate-materializer.service": "old-candidate-unit\n",
                            "/etc/systemd/system/workspace-shell-job-launcher.service": "old-launcher-unit\n",
                            "/etc/systemd/system/workspace-shell-mcp.service": "old-mcp-unit\n",
                        })

                    for target, content in fixture_files.items():
                        source = td / ("fixture-" + target.strip("/").replace("/", "__"))
                        source.write_text(content, encoding="utf-8")
                        mode = "0755" if target.endswith("/node") else "0644"
                        subprocess.run(
                            ["/usr/bin/sudo", "-n", "install", "-o", "root", "-g", "root",
                             "-m", mode, str(source), target],
                            check=True,
                        )

                    subprocess.run(
                        ["/usr/bin/sudo", "-n", "ln", "-s", str(evidence),
                         "/srv/workspace-shell/PADataset-evidence"],
                        check=True,
                    )

                    systemctl_log = td / f"systemctl-{expected_assets}.log"
                    reload_marker = td / f"reload-{expected_assets}.marker"
                    bash_env = td / f"bash-env-{expected_assets}.sh"
                    bash_env.write_text(textwrap.dedent("""
                        systemctl() {
                          local cmd="$1"
                          shift || true
                          printf '%s %s\\n' "$cmd" "$*" >>"$WORKSPACE_SHELL_TEST_SYSTEMCTL_LOG"
                          case "$cmd" in
                            show)
                              case " $* " in
                                *" LoadState "*) printf 'loaded\\n' ;;
                                *" ActiveState "*) printf 'active\\n' ;;
                                *" UnitFileState "*) printf 'enabled\\n' ;;
                                *) return 81 ;;
                              esac
                              ;;
                            daemon-reload)
                              grep -qx 'old-runtime' /opt/workspace-shell/runtime/plugins/workspace-shell/original-runtime-marker || return 82
                              grep -qx 'old-profiles' /etc/workspace-shell/profiles.v1.json || return 83
                              if [[ "$WORKSPACE_SHELL_TEST_EXPECT_ASSETS" == "present" ]]; then
                                grep -qx 'old-registry' /etc/workspace-shell/trusted-repositories.v1.json || return 84
                                grep -qx 'old-candidate-unit' /etc/systemd/system/workspace-shell-candidate-materializer.service || return 85
                                grep -qx 'old-launcher-unit' /etc/systemd/system/workspace-shell-job-launcher.service || return 86
                                grep -qx 'old-mcp-unit' /etc/systemd/system/workspace-shell-mcp.service || return 87
                              else
                                test ! -e /etc/workspace-shell/trusted-repositories.v1.json || return 88
                                test ! -e /etc/systemd/system/workspace-shell-candidate-materializer.service || return 89
                                test ! -e /etc/systemd/system/workspace-shell-job-launcher.service || return 90
                                test ! -e /etc/systemd/system/workspace-shell-mcp.service || return 91
                              fi
                              : >"$WORKSPACE_SHELL_TEST_RELOAD_MARKER"
                              ;;
                            enable|start)
                              test -e "$WORKSPACE_SHELL_TEST_RELOAD_MARKER" || return 92
                              ;;
                            disable|stop|is-active)
                              ;;
                            *)
                              return 93
                              ;;
                          esac
                        }

                        mountpoint() {
                          if [[ "$1" == "-q" && "$2" == "/srv/workspace-shell/PADataset-evidence" ]]; then
                            return 0
                          fi
                          command mountpoint "$@"
                        }

                        findmnt() {
                          if [[ " $* " == *" OPTIONS "* && " $* " == *" /srv/workspace-shell/PADataset-evidence "* ]]; then
                            printf 'ro,nosuid,nodev,noexec\\n'
                            return 0
                          fi
                          command findmnt "$@"
                        }

                        sudo() {
                          if [[ "$1" == "-u" ]]; then
                            shift 2
                            "$@"
                            return
                          fi
                          case "$1" in
                            systemctl|mountpoint|findmnt)
                              local cmd="$1"
                              shift
                              "$cmd" "$@"
                              return
                              ;;
                            install)
                              local args=("$@")
                              local i
                              for ((i=0; i<${#args[@]}-1; i++)); do
                                if [[ "${args[$i]}" == "-g" && "${args[$((i+1))]}" == "workspace-shell-exec" ]]; then
                                  args[$((i+1))]="$(id -g)"
                                fi
                              done
                              command /usr/bin/sudo -n "${args[@]}"
                              return
                              ;;
                          esac
                          command /usr/bin/sudo -n "$@"
                        }
                    """), encoding="utf-8")

                    env = os.environ.copy()
                    env.update({
                        "BASH_ENV": str(bash_env),
                        "PADATASET_CHECKOUT": str(evidence),
                        "WORKSPACE_SHELL_TEST_FAIL_AFTER_RUNTIME_INSTALL": "1",
                        "WORKSPACE_SHELL_TEST_SYSTEMCTL_LOG": str(systemctl_log),
                        "WORKSPACE_SHELL_TEST_RELOAD_MARKER": str(reload_marker),
                        "WORKSPACE_SHELL_TEST_EXPECT_ASSETS": expected_assets,
                    })
                    cp = subprocess.run(
                        [
                            "/usr/bin/bash", str(upgrade_fixture),
                            authority_sha, expected_exec, expected_pad, expected_runtime,
                        ],
                        cwd=authority_repo,
                        env=env,
                        check=False,
                        text=True,
                        capture_output=True,
                        timeout=120,
                    )
                    self.assertNotEqual(cp.returncode, 0, cp.stdout + cp.stderr)
                    self.assertIn("injected post-runtime-install failure", cp.stderr)
                    self.assertIn("Upgrade failed; attempting rollback from ", cp.stderr)
                    backup_line = next(
                        line for line in cp.stderr.splitlines()
                        if line.startswith("Upgrade failed; attempting rollback from ")
                    )
                    backup_paths.append(backup_line.rsplit(" ", 1)[1])
                    self.assertTrue(reload_marker.exists(), cp.stdout + cp.stderr)

                    log_lines = systemctl_log.read_text(encoding="utf-8").splitlines()
                    reload_index = log_lines.index("daemon-reload ")
                    restart_indices = [
                        index for index, line in enumerate(log_lines)
                        if line.startswith("start ") or line.startswith("enable ")
                    ]
                    self.assertTrue(restart_indices, log_lines)
                    self.assertTrue(all(index > reload_index for index in restart_indices), log_lines)

                    self.assertEqual(
                        subprocess.check_output(
                            ["/usr/bin/sudo", "-n", "cat",
                             "/opt/workspace-shell/runtime/plugins/workspace-shell/original-runtime-marker"],
                            text=True,
                        ),
                        "old-runtime\n",
                    )
                    if expected_assets == "present":
                        for target, expected in (
                            ("/etc/workspace-shell/trusted-repositories.v1.json", "old-registry\n"),
                            ("/etc/systemd/system/workspace-shell-candidate-materializer.service", "old-candidate-unit\n"),
                            ("/etc/systemd/system/workspace-shell-job-launcher.service", "old-launcher-unit\n"),
                            ("/etc/systemd/system/workspace-shell-mcp.service", "old-mcp-unit\n"),
                        ):
                            self.assertEqual(
                                subprocess.check_output(
                                    ["/usr/bin/sudo", "-n", "cat", target],
                                    text=True,
                                ),
                                expected,
                            )
                    else:
                        for target in (
                            "/etc/workspace-shell/trusted-repositories.v1.json",
                            "/etc/systemd/system/workspace-shell-candidate-materializer.service",
                            "/etc/systemd/system/workspace-shell-job-launcher.service",
                            "/etc/systemd/system/workspace-shell-mcp.service",
                        ):
                            self.assertNotEqual(
                                subprocess.run(
                                    ["/usr/bin/sudo", "-n", "test", "-e", target],
                                    check=False,
                                ).returncode,
                                0,
                                target,
                            )

                self.assertEqual(len(set(backup_paths)), 2, backup_paths)
            finally:
                subprocess.run(
                    ["/usr/bin/sudo", "-n", "rm", "-rf",
                     "/etc/workspace-shell", "/srv/workspace-shell",
                     "/opt/workspace-shell", "/var/lib/workspace-shell"],
                    check=False,
                )
                subprocess.run(
                    ["/usr/bin/sudo", "-n", "rm", "-f",
                     "/etc/systemd/system/workspace-shell-candidate-materializer.service",
                     "/etc/systemd/system/workspace-shell-job-launcher.service",
                     "/etc/systemd/system/workspace-shell-mcp.service"],
                    check=False,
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
