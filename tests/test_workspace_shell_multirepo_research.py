import importlib
import json
import os
import shutil
import textwrap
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
SERVICE_STATE = PLUGIN / "install" / "service_state_v1.sh"
MATERIALIZER_SERVICE = PLUGIN / "install" / "workspace-shell-candidate-materializer.service.in"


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

        registry = json.loads((PLUGIN / "config" / "trusted-repositories.v1.json").read_text())
        research_profiles = registry["repositories"]["research-engine"]["profiles"]
        for profile in ("git-read", "pytest-bounded", "candidate-pytest", "file-list", "file-read", "file-hash"):
            job_launcher.assert_target_profile("research-engine", profile, research_profiles)
        with self.assertRaisesRegex(Exception, "TARGET_PROFILE_DENIED"):
            job_launcher.assert_target_profile("research-engine", "research-bounded", research_profiles)
        with self.assertRaisesRegex(Exception, "TARGET_PROFILE_DENIED"):
            job_launcher.assert_target_profile("research-engine", "validation-bounded", research_profiles)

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
            "workspace-shell-readonly-evidence-mount-v1",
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
        helper = subprocess.run(
            ["/usr/bin/bash", "-n", str(SERVICE_STATE)],
            cwd=ROOT,
            check=False,
            text=True,
            capture_output=True,
        )
        self.assertEqual(helper.returncode, 0, helper.stdout + helper.stderr)

    def test_materializer_installed_identity_can_chown_socket_fresh_and_legacy_cache(self):
        service = MATERIALIZER_SERVICE.read_text()
        self.assertIn("User=root", service)
        self.assertIn("Group=root", service)
        self.assertIn(
            "SupplementaryGroups=workspace-shell-mcp workspace-shell-exec",
            service,
        )
        self.assertIn(
            "After=network-online.target local-fs.target systemd-tmpfiles-setup.service",
            service,
        )
        self.assertIn("CapabilityBoundingSet=\n", service)
        self.assertIn("AmbientCapabilities=\n", service)

        self.assertEqual(sys.platform, "linux", "capability-empty regression is a required Linux CI contract")
        sudo = shutil.which("sudo")
        setpriv = shutil.which("setpriv")
        self.assertIsNotNone(sudo, "sudo is required; this regression must not skip")
        self.assertIsNotNone(setpriv, "setpriv is required; this regression must not skip")
        self.assertTrue(Path("/usr/bin/git").is_file(), "/usr/bin/git is required; this regression must not skip")
        probe = subprocess.run(
            [sudo, "-n", "true"],
            cwd=ROOT,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(
            probe.returncode,
            0,
            "passwordless sudo is required; this regression must fail rather than skip",
        )

        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            td.chmod(0o755)
            source_work = td / "source-work"
            source_bare = td / "fixture.git"
            subprocess.run(["/usr/bin/git", "init", "-q", str(source_work)], check=True)
            subprocess.run(
                ["/usr/bin/git", "-C", str(source_work), "config", "user.email", "fixture@example.invalid"],
                check=True,
            )
            subprocess.run(
                ["/usr/bin/git", "-C", str(source_work), "config", "user.name", "Workspace Shell Fixture"],
                check=True,
            )
            (source_work / "payload.txt").write_text("real git fixture\n")
            subprocess.run(["/usr/bin/git", "-C", str(source_work), "add", "payload.txt"], check=True)
            subprocess.run(
                ["/usr/bin/git", "-C", str(source_work), "commit", "-q", "-m", "fixture"],
                check=True,
            )
            fixture_sha = subprocess.check_output(
                ["/usr/bin/git", "-C", str(source_work), "rev-parse", "HEAD"],
                text=True,
            ).strip()
            fixture_tree = subprocess.check_output(
                ["/usr/bin/git", "-C", str(source_work), "rev-parse", "HEAD^{tree}"],
                text=True,
            ).strip()
            subprocess.run(
                ["/usr/bin/git", "clone", "-q", "--bare", str(source_work), str(source_bare)],
                check=True,
            )
            subprocess.run(["/usr/bin/chmod", "-R", "a+rX,go-w", str(source_bare)], check=True)

            control = td / "control"
            store = td / "candidates"
            subprocess.run(
                [
                    sudo, "-n", "install", "-d",
                    "-o", "0", "-g", "41010", "-m", "0750", str(control),
                ],
                check=True,
                cwd=ROOT,
            )
            subprocess.run(
                [
                    sudo, "-n", "install", "-d",
                    "-o", "0", "-g", "41011", "-m", "0710", str(store),
                ],
                check=True,
                cwd=ROOT,
            )
            module_copy = td / "candidate_materializer.py"
            policy_copy = td / "registry_policy.py"
            shutil.copy2(PLUGIN / "root" / "candidate_materializer.py", module_copy)
            shutil.copy2(PLUGIN / "root" / "registry_policy.py", policy_copy)
            module_copy.chmod(0o644)
            policy_copy.chmod(0o644)
            helper_script = td / "materializer_identity_probe.py"
            helper_script.write_text(textwrap.dedent(
                f"""
                import os
                from pathlib import Path
                import sys

                sys.path.insert(0, {str(td)!r})
                import candidate_materializer as cm

                def cap(name):
                    for line in Path("/proc/self/status").read_text().splitlines():
                        if line.startswith(name + ":"):
                            return int(line.split()[1], 16)
                    raise RuntimeError(name)

                assert os.geteuid() == 0
                assert os.getegid() == 0
                assert {{41010, 41011}}.issubset(set(os.getgroups()))
                assert cap("CapEff") == 0
                assert cap("CapBnd") == 0

                control = Path({str(control)!r})
                store = Path({str(store)!r})
                fixture = Path({str(source_bare)!r})
                fixture_sha = {fixture_sha!r}
                fixture_tree = {fixture_tree!r}
                cfg = {{
                    "socket_path": str(control / "candidate-materializer.sock"),
                    "candidate_store_root": str(store),
                    "frontend_gid": 41010,
                    "worker_gid": 41011,
                }}
                source = {{
                    "repository": "adamtrott78/PADataset",
                    "transport": "local_test_fixture",
                    "url": fixture.as_uri(),
                }}
                env = {{
                    "PATH": "/usr/bin:/bin",
                    "LANG": "C.UTF-8",
                    "LC_ALL": "C.UTF-8",
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": "/dev/null",
                    "GIT_OPTIONAL_LOCKS": "0",
                    "GIT_TERMINAL_PROMPT": "0",
                    "GIT_CONFIG_COUNT": "1",
                    "GIT_CONFIG_KEY_0": "protocol.file.allow",
                    "GIT_CONFIG_VALUE_0": "always",
                }}

                server = cm.prepare_server_socket(cfg)
                try:
                    sock = control / "candidate-materializer.sock"
                    assert sock.exists()
                    assert os.lstat(sock).st_gid == 41010
                    assert (os.lstat(sock).st_mode & 0o777) == 0o660
                finally:
                    server.close()

                fresh = cm._materialize_validated_source(
                    cfg, "PADataset", fixture_sha, source, env
                )
                assert fresh["cache_hit"] is False
                assert fresh["candidate_sha"] == fixture_sha
                assert fresh["candidate_tree"] == fixture_tree
                fresh_root = Path(fresh["path"])
                assert cm.run_git(
                    ["-C", str(fresh_root), "rev-parse", "HEAD"], env=env, timeout=5
                ) == fixture_sha
                assert cm.run_git(
                    ["-C", str(fresh_root), "rev-parse", "HEAD^{{tree}}"], env=env, timeout=5
                ) == fixture_tree
                assert cm.run_git(
                    ["-C", str(fresh_root), "status", "--porcelain=v1", "--untracked-files=normal"],
                    env=env,
                    timeout=5,
                ) == ""

                legacy_file = fresh_root / "payload.txt"
                os.chown(legacy_file, 0, 0)
                os.chmod(legacy_file, 0o600)
                assert os.lstat(legacy_file).st_gid == 0

                cached = cm._materialize_validated_source(
                    cfg, "PADataset", fixture_sha, source, env
                )
                assert cached["cache_hit"] is True
                assert cached["candidate_tree"] == fixture_tree
                assert os.lstat(legacy_file).st_gid == 41011
                assert (os.lstat(legacy_file).st_mode & 0o040) != 0
                print("MATERIALIZER_CAPABILITY_EMPTY_REAL_GIT=PASS")
                """
            ))
            helper_script.chmod(0o644)
            try:
                cp = subprocess.run(
                    [
                        sudo, "-n", setpriv,
                        "--reuid=0", "--regid=0",
                        "--groups=41010,41011",
                        "--bounding-set=-all",
                        "--inh-caps=-all",
                        "--ambient-caps=-all",
                        "--no-new-privs",
                        sys.executable, str(helper_script),
                    ],
                    cwd=ROOT,
                    check=False,
                    text=True,
                    capture_output=True,
                    timeout=45,
                )
                self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
                self.assertIn("MATERIALIZER_CAPABILITY_EMPTY_REAL_GIT=PASS", cp.stdout)
                print("MATERIALIZER_CAPABILITY_EMPTY_REAL_GIT=PASS")
            finally:
                subprocess.run([sudo, "-n", "rm", "-rf", str(td)], check=False)

    def test_upgrade_first_install_and_failure_restore_service_state(self):
        services = [
            "workspace-shell-candidate-materializer.service",
            "workspace-shell-job-launcher.service",
            "workspace-shell-root-broker.service",
            "workspace-shell-mcp.service",
            "workspace-shell-tunnel.service",
        ]
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            log = td / "systemctl.log"
            log.touch()
            script = td / "probe.sh"
            script.write_text(textwrap.dedent(
                f"""
                #!/usr/bin/env bash
                set -euo pipefail
                source {str(SERVICE_STATE)!r}

                declare -A LOAD=()
                declare -A ACTIVE=()
                declare -A ENABLED=()
                LOG={str(log)!r}

                candidate=workspace-shell-candidate-materializer.service
                launcher=workspace-shell-job-launcher.service
                broker=workspace-shell-root-broker.service
                mcp=workspace-shell-mcp.service
                tunnel=workspace-shell-tunnel.service

                LOAD["$candidate"]=not-found
                ACTIVE["$candidate"]=inactive
                ENABLED["$candidate"]=disabled
                for svc in "$launcher" "$broker" "$mcp" "$tunnel"; do
                  LOAD["$svc"]=loaded
                  ACTIVE["$svc"]=active
                  ENABLED["$svc"]=enabled
                done
                ACTIVE["$broker"]=inactive

                workspace_shell_systemctl() {{
                  local cmd="$1"
                  shift
                  local svc="${{@: -1}}"
                  case "$cmd" in
                    show)
                      local property="$2"
                      case "$property" in
                        LoadState) printf '%s\n' "${{LOAD[$svc]:-not-found}}" ;;
                        ActiveState) printf '%s\n' "${{ACTIVE[$svc]:-inactive}}" ;;
                        UnitFileState) printf '%s\n' "${{ENABLED[$svc]:-disabled}}" ;;
                        *) return 2 ;;
                      esac
                      ;;
                    stop)
                      printf 'stop %s\n' "$svc" >>"$LOG"
                      [[ "${{LOAD[$svc]:-not-found}}" != "not-found" ]] || return 5
                      ACTIVE["$svc"]=inactive
                      ;;
                    start)
                      printf 'start %s\n' "$svc" >>"$LOG"
                      [[ "${{LOAD[$svc]:-not-found}}" != "not-found" ]] || return 5
                      ACTIVE["$svc"]=active
                      ;;
                    enable)
                      printf 'enable %s\n' "$svc" >>"$LOG"
                      [[ "${{LOAD[$svc]:-not-found}}" != "not-found" ]] || return 5
                      ENABLED["$svc"]=enabled
                      ;;
                    disable)
                      printf 'disable %s\n' "$svc" >>"$LOG"
                      [[ "${{LOAD[$svc]:-not-found}}" != "not-found" ]] || return 5
                      ENABLED["$svc"]=disabled
                      ;;
                    *) return 2 ;;
                  esac
                }}

                SERVICES=({" ".join(services)})
                STOP_SERVICES=(
                  workspace-shell-tunnel.service
                  workspace-shell-mcp.service
                  workspace-shell-root-broker.service
                  workspace-shell-job-launcher.service
                  workspace-shell-candidate-materializer.service
                )

                workspace_shell_capture_service_state "${{SERVICES[@]}}"
                workspace_shell_stop_preexisting_services "${{STOP_SERVICES[@]}}"

                grep -qx 'stop workspace-shell-tunnel.service' "$LOG"
                if grep -qx 'stop workspace-shell-candidate-materializer.service' "$LOG"; then
                  echo "candidate stop was attempted during first install" >&2
                  exit 91
                fi

                LOAD["$candidate"]=not-found
                ACTIVE["$candidate"]=inactive
                ENABLED["$candidate"]=disabled
                for svc in "$launcher" "$broker" "$mcp" "$tunnel"; do
                  ACTIVE["$svc"]=inactive
                  ENABLED["$svc"]=disabled
                done

                workspace_shell_restore_service_state "${{SERVICES[@]}}"

                [[ "${{ACTIVE[$launcher]}}" == "active" ]]
                [[ "${{ENABLED[$launcher]}}" == "enabled" ]]
                [[ "${{ACTIVE[$broker]}}" == "inactive" ]]
                [[ "${{ENABLED[$broker]}}" == "enabled" ]]
                [[ "${{ACTIVE[$mcp]}}" == "active" ]]
                [[ "${{ACTIVE[$tunnel]}}" == "active" ]]
                [[ "${{ENABLED[$tunnel]}}" == "enabled" ]]
                grep -qx 'start workspace-shell-tunnel.service' "$LOG"
                if grep -qx 'start workspace-shell-candidate-materializer.service' "$LOG"; then
                  echo "candidate start was attempted during rollback of first install" >&2
                  exit 92
                fi
                echo "SERVICE_STATE_FIRST_INSTALL_ROLLBACK=PASS"
                """
            ))
            script.chmod(0o755)
            cp = subprocess.run(
                ["/usr/bin/bash", str(script)],
                cwd=ROOT,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("SERVICE_STATE_FIRST_INSTALL_ROLLBACK=PASS", cp.stdout)

    def test_upgrade_service_state_discovery_failure_is_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            log = td / "mutations.log"
            log.touch()
            script = td / "probe-failure.sh"
            script.write_text(textwrap.dedent(
                f"""
                #!/usr/bin/env bash
                set -euo pipefail
                source {str(SERVICE_STATE)!r}
                LOG={str(log)!r}
                failed=workspace-shell-mcp.service

                workspace_shell_systemctl() {{
                  local cmd="$1"
                  shift
                  local svc="${{@: -1}}"
                  if [[ "$cmd" == "show" ]]; then
                    local property="$2"
                    if [[ "$svc" == "$failed" && "$property" == "LoadState" ]]; then
                      echo "simulated D-Bus failure" >&2
                      return 1
                    fi
                    case "$property" in
                      LoadState) echo loaded ;;
                      ActiveState) echo active ;;
                      UnitFileState) echo enabled ;;
                      *) return 2 ;;
                    esac
                    return 0
                  fi
                  printf '%s %s\n' "$cmd" "$svc" >>"$LOG"
                  return 0
                }}

                if workspace_shell_capture_service_state                   workspace-shell-job-launcher.service                   workspace-shell-mcp.service                   workspace-shell-tunnel.service; then
                  echo "state discovery unexpectedly succeeded" >&2
                  exit 93
                fi
                [[ ! -s "$LOG" ]]
                echo "SERVICE_STATE_DISCOVERY_FAIL_CLOSED=PASS"
                """
            ))
            script.chmod(0o755)
            cp = subprocess.run(
                ["/usr/bin/bash", str(script)],
                cwd=ROOT,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("SERVICE_STATE_DISCOVERY_FAIL_CLOSED=PASS", cp.stdout)

    def test_upgrade_service_state_restore_failure_is_reportable(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            script = td / "probe-restore-failure.sh"
            script.write_text(textwrap.dedent(
                f"""
                #!/usr/bin/env bash
                set -euo pipefail
                source {str(SERVICE_STATE)!r}
                svc=workspace-shell-mcp.service
                WORKSPACE_SHELL_SERVICE_PREEXISTING["$svc"]=1
                WORKSPACE_SHELL_SERVICE_WAS_ACTIVE["$svc"]=1
                WORKSPACE_SHELL_SERVICE_WAS_ENABLED["$svc"]=1

                workspace_shell_systemctl() {{
                  local cmd="$1"
                  if [[ "$cmd" == "start" ]]; then
                    return 1
                  fi
                  return 0
                }}

                if workspace_shell_restore_service_state "$svc"; then
                  echo "restore failure was masked" >&2
                  exit 94
                fi
                echo "SERVICE_STATE_RESTORE_FAILURE_PROPAGATES=PASS"
                """
            ))
            script.chmod(0o755)
            cp = subprocess.run(
                ["/usr/bin/bash", str(script)],
                cwd=ROOT,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("SERVICE_STATE_RESTORE_FAILURE_PROPAGATES=PASS", cp.stdout)

    def test_upgrade_private_config_stage_resists_hostile_preexisting_path(self):
        upgrade = (PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh").read_text()
        start = upgrade.index("create_root_private_config_stage() {")
        end = upgrade.index("\n\ntrap cleanup_tmp EXIT", start)
        production_functions = upgrade[start:end]

        self.assertEqual(sys.platform, "linux", "privileged config regression requires Linux CI")
        sudo = shutil.which("sudo")
        self.assertIsNotNone(sudo, "sudo is required; this regression must not skip")
        probe = subprocess.run(
            [sudo, "-n", "true"],
            cwd=ROOT,
            check=False,
            text=True,
            capture_output=True,
        )
        self.assertEqual(
            probe.returncode,
            0,
            "passwordless sudo is required; this regression must fail rather than skip",
        )

        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            td.chmod(0o755)
            shared = td / "shared"
            shared.mkdir()
            shared.chmod(0o777)
            hostile = shared / "workspace-shell-candidate-materializer.json"
            hostile_bytes = b'{"attacker":"controlled"}\n'
            hostile.write_bytes(hostile_bytes)
            hostile.chmod(0o666)

            privileged = td / "privileged"
            staging_base = privileged / "upgrades"
            destination_parent = privileged / "etc"
            destination = destination_parent / "candidate-materializer.json"
            subprocess.run(
                [sudo, "-n", "install", "-d", "-o", "0", "-g", "0", "-m", "0755", str(privileged)],
                check=True,
            )
            subprocess.run(
                [sudo, "-n", "install", "-d", "-o", "0", "-g", "0", "-m", "0755", str(destination_parent)],
                check=True,
            )
            subprocess.run(
                [sudo, "-n", "install", "-d", "-o", "0", "-g", "0", "-m", "0700", str(staging_base)],
                check=True,
            )

            # An unprivileged actor cannot pre-populate or traverse the trusted
            # staging root even when it knows the naming prefix.
            hostile_attempt = subprocess.run(
                [
                    "/usr/bin/bash",
                    "-c",
                    f"mkdir {str(staging_base / '.candidate-config.attacker')!r}",
                ],
                cwd=ROOT,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertNotEqual(hostile_attempt.returncode, 0)

            frontend = td / "frontend.json"
            launcher = td / "launcher.json"
            frontend_payload = {"frontend_uid": 41010, "frontend_gid": 41010}
            launcher_payload = {"worker_gid": 41011}
            frontend.write_text(json.dumps(frontend_payload) + "\n")
            launcher.write_text(json.dumps(launcher_payload) + "\n")
            frontend.chmod(0o644)
            launcher.chmod(0o644)

            expected = {
                "socket_path": "/run/workspace-shell-control/candidate-materializer.sock",
                "candidate_store_root": "/var/lib/workspace-shell/candidates",
                "frontend_uid": 41010,
                "frontend_gid": 41010,
                "worker_gid": 41011,
                "authority_branch": "main",
                "trusted_repository_registry": "/etc/workspace-shell/trusted-repositories.v1.json",
            }
            expected_bytes = (json.dumps(expected, indent=2) + "\n").encode()

            script = td / "probe-production-config-install.sh"
            script.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                "CONFIG_STAGE=\"\"\n"
                "fail() { echo \"ERROR: $*\" >&2; exit 1; }\n"
                + production_functions
                + "\n"
                + f"install_candidate_materializer_config {str(frontend)!r} {str(launcher)!r} {str(destination)!r} {str(staging_base)!r}\n"
                + 'echo "PRIVILEGED_CONFIG_INSTALL=PASS"\n'
            )
            script.chmod(0o755)
            try:
                cp = subprocess.run(
                    ["/usr/bin/bash", str(script)],
                    cwd=ROOT,
                    check=False,
                    text=True,
                    capture_output=True,
                    timeout=30,
                )
                self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
                self.assertIn("PRIVILEGED_CONFIG_INSTALL=PASS", cp.stdout)

                installed = subprocess.run(
                    [sudo, "-n", "cat", str(destination)],
                    cwd=ROOT,
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                ).stdout
                self.assertEqual(installed, expected_bytes)
                self.assertNotEqual(installed, hostile_bytes)
                self.assertEqual(hostile.read_bytes(), hostile_bytes)

                meta = subprocess.check_output(
                    [sudo, "-n", "stat", "-Lc", "%u:%g:%a:%F", str(destination)],
                    text=True,
                ).strip()
                self.assertEqual(meta, "0:0:600:regular file")

                # Cleanup must be verified through the same privilege boundary
                # that owns the private 0700 staging root. Unprivileged globbing
                # cannot distinguish "empty" from "permission denied".
                def privileged_stage_entries():
                    cp = subprocess.run(
                        [
                            sudo, "-n", "find", str(staging_base),
                            "-mindepth", "1", "-maxdepth", "1",
                            "-name", ".candidate-config.*", "-print",
                        ],
                        cwd=ROOT,
                        check=False,
                        text=True,
                        capture_output=True,
                    )
                    self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
                    return [line for line in cp.stdout.splitlines() if line]

                self.assertEqual(privileged_stage_entries(), [])

                # Negative control: deliberately retain a root-private staging
                # directory and prove privileged enumeration detects it.
                retained = staging_base / ".candidate-config.negative-control"
                subprocess.run(
                    [sudo, "-n", "install", "-d", "-o", "0", "-g", "0", "-m", "0700", str(retained)],
                    cwd=ROOT,
                    check=True,
                )
                detected = privileged_stage_entries()
                self.assertEqual(detected, [str(retained)])
                subprocess.run(
                    [sudo, "-n", "rm", "-rf", "--", str(retained)],
                    cwd=ROOT,
                    check=True,
                )
                self.assertEqual(privileged_stage_entries(), [])

                print("PRIVILEGED_CONFIG_CLEANUP_ENUMERATION=PASS")
                print("PRIVILEGED_CONFIG_BYTE_INTEGRITY=PASS")
            finally:
                subprocess.run([sudo, "-n", "rm", "-rf", str(privileged)], check=False)

    def test_upgrade_rollback_quiescence_failure_blocks_destructive_restore(self):
        upgrade = (PLUGIN / "install" / "upgrade_multirepo_padataset_v1.sh").read_text()
        start = upgrade.index("rollback() {")
        end = upgrade.index("\ntrap 'rollback \"$?\"' EXIT", start)
        rollback_function = upgrade[start:end]

        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            log = td / "actions.log"
            err = td / "stderr.log"
            backup = td / "backup"
            backup.mkdir()
            sentinel = backup / "sentinel"
            sentinel.write_text("preserve-me\n")
            script = td / "probe-rollback.sh"
            prefix = textwrap.dedent(
                f"""
                #!/usr/bin/env bash
                set -euo pipefail
                LOG={str(log)!r}
                BACKUP={str(backup)!r}
                AUTHORITY_ROOT={str(td / "authority")!r}
                SERVICES=(workspace-shell-mcp.service)
                EVIDENCE_MOUNT_CREATED=0
                EVIDENCE_MOUNT={str(td / "evidence")!r}
                CANDIDATE_CONFIG_PREEXISTING=1
                CANDIDATE_UNIT_PREEXISTING=1
                CANDIDATE_STORE_PREEXISTING=1

                cleanup_tmp() {{ :; }}
                workspace_shell_stop_existing_services_now() {{
                  echo "quiesce-attempt" >>"$LOG"
                  return 1
                }}
                workspace_shell_restore_service_state() {{
                  echo "restore-state" >>"$LOG"
                  return 0
                }}
                sudo() {{
                  echo "sudo $*" >>"$LOG"
                  return 0
                }}
                """
            )
            suffix = textwrap.dedent(
                f"""
                set +e
                ( rollback 1 ) 2>{str(err)!r}
                rc=$?
                set -e
                [[ "$rc" == "70" ]]
                [[ "$(cat "$LOG")" == "quiesce-attempt" ]]
                [[ "$(cat {str(sentinel)!r})" == "preserve-me" ]]
                grep -qx 'ROLLBACK_SERVICE_STOP=FAIL' {str(err)!r}
                grep -qx 'ROLLBACK_QUIESCENCE=FAIL' {str(err)!r}
                grep -q '^ROLLBACK_BACKUP_PRESERVED=' {str(err)!r}
                if grep -Eq 'sudo |restore-state' "$LOG"; then
                  echo "destructive restore or restart occurred after failed quiescence" >&2
                  exit 95
                fi
                echo "ROLLBACK_QUIESCENCE_GUARD=PASS"
                """
            )
            script.write_text(prefix + rollback_function + "\n" + suffix)
            script.chmod(0o755)
            cp = subprocess.run(
                ["/usr/bin/bash", str(script)],
                cwd=ROOT,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("ROLLBACK_QUIESCENCE_GUARD=PASS", cp.stdout)

    def test_validation_workflow_checks_out_exact_pr_head(self):
        workflow = (ROOT / ".github" / "workflows" / "workspace-control-validation.yml").read_text()
        self.assertIn("Checkout exact reviewed source", workflow)
        self.assertIn("ref: ${{ github.event.pull_request.head.sha || github.sha }}", workflow)
        self.assertIn("Verify exact checkout binding", workflow)
        self.assertIn('EXPECTED_HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}', workflow)
        self.assertIn('[[ "$observed_head" == "$EXPECTED_HEAD_SHA" ]]', workflow)
        self.assertIn("EXACT_REVIEW_HEAD_CHECKOUT=PASS", workflow)
        self.assertIn("GITHUB_SYNTHETIC_MERGE_SHA_NOT_TESTED=", workflow)
        self.assertIn('TESTED_SHA: ${{ github.event.pull_request.head.sha || github.sha }}', workflow)
        self.assertNotIn('TESTED_SHA: ${{ github.sha }}', workflow)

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
        self.assertIn('EXPECTED_RUNTIME_SHA="${4:-}"', upgrade)
        binding_validator = (PLUGIN / "install" / "validate_multirepo_upgrade_bindings.py").read_text()
        self.assertIn('DURABLE_TASK_BINDINGS=PASS', binding_validator)
        self.assertIn('REVIEWED_RUNTIME_BINDING=PASS', binding_validator)
        self.assertIn('sudo cp -a --reflink=auto "$ROOT/." "$AUTH_NEXT/"', upgrade)
        self.assertIn('sudo cp -a --reflink=auto "$WC_FETCH/." "$WC_NEXT/"', upgrade)
        self.assertIn('restore_backup_path "$AUTHORITY_ROOT"', upgrade)
        self.assertIn('sudo cp -a "$RUNTIME_FETCH/plugins/workspace-shell" "$RUNTIME_PLUGIN"', upgrade)
        self.assertIn('git -C "$RUNTIME_FETCH" checkout --detach "$EXPECTED_RUNTIME_SHA"', upgrade)
        self.assertIn('"workspace-shell-trusted-repository-onboarding-v1"', (PLUGIN / "install" / "validate_multirepo_upgrade_bindings.py").read_text())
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
        self.assertIn('source "$SERVICE_STATE_LIB"', upgrade)
        self.assertIn('workspace_shell_capture_service_state "${SERVICES[@]}"', upgrade)
        self.assertIn('workspace_shell_stop_preexisting_services "${STOP_SERVICES[@]}"', upgrade)
        self.assertIn('workspace_shell_restore_service_state "${SERVICES[@]}"', upgrade)
        self.assertIn('workspace_shell_stop_existing_services_now "${SERVICES[@]}"', upgrade)
        self.assertIn("ROLLBACK_SERVICE_STATE_RESTORE=FAIL", upgrade)
        self.assertIn("ROLLBACK_INCOMPLETE=FAIL", upgrade)
        self.assertIn("ROLLBACK_QUIESCENCE=FAIL", upgrade)
        self.assertIn("ROLLBACK_BACKUP_PRESERVED=", upgrade)
        self.assertIn("create_root_private_config_stage()", upgrade)
        self.assertIn("install_candidate_materializer_config()", upgrade)
        self.assertIn('sudo mktemp -d "$base/.candidate-config.XXXXXXXX"', upgrade)
        self.assertIn("os.O_EXCL | os.O_NOFOLLOW", upgrade)
        self.assertIn('sudo cmp -s "$staged" "$destination"', upgrade)
        self.assertIn("candidate config installed bytes differ from trusted staged bytes", upgrade)
        self.assertNotIn("/tmp/workspace-shell-candidate-materializer.json", upgrade)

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
                "trusted_repository_registry": "/etc/workspace-shell/trusted-repositories.v1.json",
            }
            with patch.object(
                candidate_materializer,
                "trusted_repository",
                return_value={
                    "repository": "adamtrott78/workspace-control",
                    "transport": "public_https",
                    "url": "https://github.com/adamtrott78/workspace-control.git",
                    "profiles": ["git-read"],
                },
            ), patch.object(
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
        self.assertIn("def trusted_repository(cfg, target):", source)
        self.assertIn("from registry_policy import load_trusted_repository_policy", source)
        self.assertIn("load_trusted_repository_policy(", source)
        self.assertNotIn('"workspace-control": "adamtrott78/workspace-control"', source)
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
        self.assertIn('"trusted_repository_registry": trusted_repository_registry', render)
        self.assertIn('("trusted-repositories.v1.json", "trusted-repositories.v1.json")', render)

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
            "JOB_LAUNCHER_UNIT_PREEXISTING",
            "MCP_UNIT_PREEXISTING",
            "restore_reviewed_runtime_assets",
            "WORKSPACE_SHELL_TEST_FAIL_AFTER_RUNTIME_INSTALL",
        ):
            self.assertIn(marker, upgrade)

        activate = (PLUGIN / "install" / "activate_live.sh").read_text()
        self.assertIn("workspace-shell-candidate-materializer.service", activate)
        self.assertIn('/etc/workspace-shell/candidate-materializer.json', activate)
        self.assertIn('/etc/workspace-shell/trusted-repositories.v1.json', activate)
        self.assertIn('root/candidate_materializer.py', activate)

    def test_read_only_evidence_job_uses_disposable_mount_workspace(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "candidate"
            source.mkdir()
            (source / "tracked.txt").write_text("tracked\n")
            evidence_root = root / "evidence-root"
            evidence_root.mkdir()
            job_root = root / "job"

            resolved = {"write_scratch": False}
            workspace, disposable = job_launcher.prepare_job_workspace(
                source,
                job_root,
                resolved,
                evidence_root=evidence_root,
            )

            self.assertEqual(workspace, job_root / "workspace")
            self.assertEqual(disposable, job_root)
            self.assertTrue((workspace / "tracked.txt").is_file())
            self.assertTrue((workspace / "local_artifacts" / "evidence").is_dir())
            self.assertFalse((source / "local_artifacts").exists())

            bwrap = job_launcher.build_bwrap_command(
                {"bwrap_path": "/usr/bin/bwrap"},
                workspace,
                ".",
                {
                    "write_scratch": False,
                    "env": {},
                    "executable": "/usr/bin/find",
                    "argv": [
                        "local_artifacts/evidence",
                        "-maxdepth", "1",
                        "-type", "f",
                        "-print",
                    ],
                },
                evidence_root=evidence_root,
            )
            workspace_bind = bwrap.index(str(workspace))
            self.assertEqual(bwrap[workspace_bind - 1], "--ro-bind")
            evidence_bind = bwrap.index(str(evidence_root))
            self.assertEqual(bwrap[evidence_bind - 1], "--ro-bind")
            self.assertEqual(
                bwrap[evidence_bind + 1],
                "/workspace/local_artifacts/evidence",
            )

            systemd = job_launcher.build_systemd_run_command(
                {"systemd_run_path": "/usr/bin/systemd-run"},
                "workspace-shell-job-test",
                bwrap,
                41011,
                41011,
                write_scratch_path=None,
                read_only_workspace_path=disposable,
            )
            self.assertNotIn(f"--property=ReadWritePaths={disposable}", systemd)
            self.assertIn(f"--property=ReadOnlyPaths={disposable}", systemd)

    def test_writable_job_gets_write_authority_only_for_disposable_scratch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "candidate"
            source.mkdir()
            (source / "tracked.txt").write_text("tracked\n")
            job_root = root / "job"
            workspace, disposable = job_launcher.prepare_job_workspace(
                source,
                job_root,
                {"write_scratch": True},
            )
            bwrap = job_launcher.build_bwrap_command(
                {"bwrap_path": "/usr/bin/bwrap"},
                workspace,
                ".",
                {
                    "write_scratch": True,
                    "env": {},
                    "executable": "/usr/bin/python3",
                    "argv": ["-B", "tests/example.py"],
                },
            )
            self.assertEqual(bwrap[bwrap.index(str(workspace)) - 1], "--bind")
            systemd = job_launcher.build_systemd_run_command(
                {"systemd_run_path": "/usr/bin/systemd-run"},
                "workspace-shell-job-test",
                bwrap,
                41011,
                41011,
                write_scratch_path=disposable,
                read_only_workspace_path=None,
            )
            self.assertIn(f"--property=ReadWritePaths={disposable}", systemd)
            self.assertNotIn(f"--property=ReadOnlyPaths={disposable}", systemd)

    def test_preparation_failure_removes_partial_disposable_copy_and_preserves_error(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "candidate"
            source.mkdir()
            job_root = root / "job"

            def broken_copytree(src, dst, symlinks):
                Path(dst).mkdir()
                (Path(dst) / "partial.txt").write_text("partial\n")
                raise RuntimeError("copy exploded")

            with patch.object(job_launcher.shutil, "copytree", side_effect=broken_copytree):
                with self.assertRaisesRegex(RuntimeError, "copy exploded"):
                    job_launcher.prepare_job_workspace(
                        source,
                        job_root,
                        {"write_scratch": False},
                        evidence_root=root / "evidence",
                    )
            self.assertFalse(job_root.exists())

    def test_mountpoint_rejection_removes_disposable_copy(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "candidate"
            source.mkdir()
            (source / "local_artifacts").symlink_to(root / "outside")
            job_root = root / "job"
            with self.assertRaisesRegex(Exception, "EVIDENCE_MOUNTPOINT_INVALID"):
                job_launcher.prepare_job_workspace(
                    source,
                    job_root,
                    {"write_scratch": False},
                    evidence_root=root / "evidence",
                )
            self.assertFalse(job_root.exists())

    def test_cleanup_state_nonzero_systemctl_show_fails_closed(self):
        failed_show = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=1,
            stdout=b"",
            stderr=b"Failed to connect to bus: No medium found\n",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=failed_show):
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("Failed to connect to bus", str(raised.exception))

    def test_cleanup_state_malformed_show_fails_closed(self):
        malformed = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=b"ActiveState=inactive\nControlGroup=\n",
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=malformed):
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("noncanonical record count/framing", str(raised.exception))

    def test_cleanup_state_incomplete_not_found_fails_closed(self):
        incomplete = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=b"LoadState=not-found\n",
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=incomplete):
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("noncanonical record count/framing", str(raised.exception))

    def test_cleanup_state_contradictory_not_found_fails_closed(self):
        for stdout in (
            "LoadState=not-found\nActiveState=active\nControlGroup=/system.slice/test.scope\n",
            "LoadState=not-found\nActiveState=inactive\nControlGroup=/system.slice/test.scope\n",
        ):
            with self.subTest(stdout=stdout):
                contradictory = subprocess.CompletedProcess(
                    args=["/usr/bin/systemctl", "show"],
                    returncode=0,
                    stdout=stdout.encode("utf-8"),
                    stderr=b"",
                )
                with patch.object(job_launcher.subprocess, "run", return_value=contradictory):
                    with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                        job_launcher.cleanup_state(
                            {"systemctl_path": "/usr/bin/systemctl"},
                            "workspace-shell-job-test",
                        )
                self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
                self.assertIn("contradictory collected state", str(raised.exception))

    def test_cleanup_state_duplicate_property_fails_closed(self):
        duplicate = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=(
                b"LoadState=not-found\n"
                b"LoadState=not-found\n"
                b"ControlGroup=\n"
            ),
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=duplicate):
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("duplicate systemctl show property LoadState", str(raised.exception))

    def test_cleanup_state_invocation_exceptions_fail_closed(self):
        failures = (
            subprocess.TimeoutExpired(["/usr/bin/systemctl", "show"], timeout=2),
            OSError("systemctl unavailable"),
        )
        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                with patch.object(job_launcher.subprocess, "run", side_effect=failure):
                    with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                        job_launcher.cleanup_state(
                            {"systemctl_path": "/usr/bin/systemctl"},
                            "workspace-shell-job-test",
                        )
                self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
                self.assertIn("systemctl show invocation failed", str(raised.exception))

    def test_launch_failure_incomplete_not_found_retains_workspace_and_original_code(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            (job_root / "workspace").mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            incomplete = subprocess.CompletedProcess(
                args=["/usr/bin/systemctl", "show"],
                returncode=0,
                stdout=b"LoadState=not-found\n",
                stderr=b"",
            )
            with patch.object(job_launcher, "bounded_run", side_effect=original), \
                 patch.object(job_launcher.subprocess, "run", return_value=incomplete):
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.run_worker_command(
                        {"systemctl_path": "/usr/bin/systemctl"},
                        "workspace-shell-job-test",
                        ["/usr/bin/false"],
                        job_root,
                        1000,
                    )
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("cgroup_cleanup_failed=CGROUP_STATE_DISCOVERY_FAILED", str(raised.exception))
            self.assertIn("noncanonical record count/framing", str(raised.exception))
            self.assertTrue(job_root.exists())

    def test_cleanup_state_loaded_relative_control_group_fails_closed(self):
        malformed = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=(
                "LoadState=loaded\n"
                "ActiveState=inactive\n"
                "ControlGroup=invalid-relative-cgroup\n"
            ).encode("utf-8"),
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=malformed):
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("relative ControlGroup", str(raised.exception))

    def test_cleanup_state_loaded_malformed_control_group_fails_closed(self):
        malformed_values = (
            "/",
            "//system.slice/workspace-shell.scope",
            "/system.slice//workspace-shell.scope",
            "/system.slice/../workspace-shell.scope",
            "/system.slice/workspace-shell\x00.scope",
        )
        for control_group in malformed_values:
            with self.subTest(control_group=control_group):
                malformed = subprocess.CompletedProcess(
                    args=["/usr/bin/systemctl", "show"],
                    returncode=0,
                    stdout=(
                        "LoadState=loaded\n"
                        "ActiveState=inactive\n"
                        f"ControlGroup={control_group}\n"
                    ),
                    stderr=b"",
                )
                with patch.object(job_launcher.subprocess, "run", return_value=malformed):
                    with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                        job_launcher.cleanup_state(
                            {"systemctl_path": "/usr/bin/systemctl"},
                            "workspace-shell-job-test",
                        )
                self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")

    def test_cleanup_state_loaded_unsupported_active_state_fails_closed(self):
        malformed = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=(
                "LoadState=loaded\n"
                "ActiveState=teleporting\n"
                "ControlGroup=/system.slice/workspace-shell-job-test.scope\n"
            ).encode("utf-8"),
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=malformed):
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("unsupported ActiveState=teleporting", str(raised.exception))

    def test_launch_failure_loaded_relative_control_group_retains_workspace_and_original_code(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            (job_root / "workspace").mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            malformed = subprocess.CompletedProcess(
                args=["/usr/bin/systemctl", "show"],
                returncode=0,
                stdout=(
                    b"LoadState=loaded\n"
                    b"ActiveState=inactive\n"
                    b"ControlGroup=invalid-relative-cgroup\n"
                ),
                stderr=b"",
            )
            with patch.object(job_launcher, "bounded_run", side_effect=original), \
                 patch.object(job_launcher.subprocess, "run", return_value=malformed):
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.run_worker_command(
                        {"systemctl_path": "/usr/bin/systemctl"},
                        "workspace-shell-job-test",
                        ["/usr/bin/false"],
                        job_root,
                        1000,
                    )
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("cgroup_cleanup_failed=CGROUP_STATE_DISCOVERY_FAILED", str(raised.exception))
            self.assertIn("relative ControlGroup", str(raised.exception))
            self.assertTrue(job_root.exists())

    def test_cleanup_state_raw_cr_framing_fails_before_cgroup_path_processing(self):
        malformed = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=(
                b"LoadState=loaded\n"
                b"ActiveState=inactive\n"
                b"ControlGroup=/workspace-shell-review-nonexistent\r\n"
            ),
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=malformed), \
             patch.object(job_launcher, "_cgroup_path") as cgroup_path, \
             patch.object(job_launcher, "unit_killer") as killer:
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("noncanonical raw framing", str(raised.exception))
        cgroup_path.assert_not_called()
        killer.assert_not_called()

    def test_cleanup_state_extra_lf_framing_fails_before_cgroup_path_processing(self):
        malformed = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=(
                b"LoadState=loaded\n"
                b"ActiveState=inactive\n"
                b"ControlGroup=/workspace-shell-review-nonexistent\n"
                b"\n"
            ),
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=malformed), \
             patch.object(job_launcher, "_cgroup_path") as cgroup_path, \
             patch.object(job_launcher, "unit_killer") as killer:
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("noncanonical record count/framing", str(raised.exception))
        cgroup_path.assert_not_called()
        killer.assert_not_called()

    def test_cleanup_state_invalid_utf8_fails_closed(self):
        malformed = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=(
                b"LoadState=loaded\n"
                b"ActiveState=inactive\n"
                b"ControlGroup=/system.slice/workspace-shell-\xff.scope\n"
            ),
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=malformed):
            with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                )
        self.assertEqual(raised.exception.code, "CGROUP_STATE_DISCOVERY_FAILED")
        self.assertIn("output decode failed", str(raised.exception))

    def test_launch_failure_raw_cr_framing_retains_workspace_and_original_code(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            (job_root / "workspace").mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            malformed = subprocess.CompletedProcess(
                args=["/usr/bin/systemctl", "show"],
                returncode=0,
                stdout=(
                    b"LoadState=loaded\n"
                    b"ActiveState=inactive\n"
                    b"ControlGroup=/workspace-shell-review-nonexistent\r\n"
                ),
                stderr=b"",
            )
            with patch.object(job_launcher, "bounded_run", side_effect=original), \
                 patch.object(job_launcher.subprocess, "run", return_value=malformed):
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.run_worker_command(
                        {"systemctl_path": "/usr/bin/systemctl"},
                        "workspace-shell-job-test",
                        ["/usr/bin/false"],
                        job_root,
                        1000,
                    )
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("cgroup_cleanup_failed=CGROUP_STATE_DISCOVERY_FAILED", str(raised.exception))
            self.assertIn("noncanonical raw framing", str(raised.exception))
            self.assertTrue(job_root.exists())

    def test_launch_failure_extra_lf_framing_retains_workspace_and_original_code(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            (job_root / "workspace").mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            malformed = subprocess.CompletedProcess(
                args=["/usr/bin/systemctl", "show"],
                returncode=0,
                stdout=(
                    b"LoadState=loaded\n"
                    b"ActiveState=inactive\n"
                    b"ControlGroup=/workspace-shell-review-nonexistent\n"
                    b"\n"
                ),
                stderr=b"",
            )
            with patch.object(job_launcher, "bounded_run", side_effect=original), \
                 patch.object(job_launcher.subprocess, "run", return_value=malformed):
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.run_worker_command(
                        {"systemctl_path": "/usr/bin/systemctl"},
                        "workspace-shell-job-test",
                        ["/usr/bin/false"],
                        job_root,
                        1000,
                    )
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("cgroup_cleanup_failed=CGROUP_STATE_DISCOVERY_FAILED", str(raised.exception))
            self.assertIn("noncanonical record count/framing", str(raised.exception))
            self.assertTrue(job_root.exists())

    def test_cleanup_state_verified_collection_returns_collected(self):
        collected = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=b"LoadState=not-found\nActiveState=inactive\nControlGroup=\n",
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=collected):
            self.assertEqual(
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                ),
                "COLLECTED",
            )

    def test_cleanup_state_verified_inactive_empty_returns_empty(self):
        inactive = subprocess.CompletedProcess(
            args=["/usr/bin/systemctl", "show"],
            returncode=0,
            stdout=b"LoadState=loaded\nActiveState=inactive\nControlGroup=\n",
            stderr=b"",
        )
        with patch.object(job_launcher.subprocess, "run", return_value=inactive):
            self.assertEqual(
                job_launcher.cleanup_state(
                    {"systemctl_path": "/usr/bin/systemctl"},
                    "workspace-shell-job-test",
                ),
                "EMPTY",
            )

    def test_launch_failure_manager_unavailable_retains_workspace_and_original_code(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            (job_root / "workspace").mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            failed_show = subprocess.CompletedProcess(
                args=["/usr/bin/systemctl", "show"],
                returncode=1,
                stdout=b"",
                stderr=b"Failed to connect to bus: No medium found\n",
            )
            with patch.object(job_launcher, "bounded_run", side_effect=original), \
                 patch.object(job_launcher.subprocess, "run", return_value=failed_show):
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.run_worker_command(
                        {"systemctl_path": "/usr/bin/systemctl"},
                        "workspace-shell-job-test",
                        ["/usr/bin/false"],
                        job_root,
                        1000,
                    )
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("cgroup_cleanup_failed=CGROUP_STATE_DISCOVERY_FAILED", str(raised.exception))
            self.assertIn("Failed to connect to bus", str(raised.exception))
            self.assertTrue(job_root.exists())

    def test_launch_failure_cleans_disposable_only_after_cgroup_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            (job_root / "workspace").mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            with patch.object(job_launcher, "bounded_run", side_effect=original), \
                 patch.object(job_launcher, "cleanup_state", return_value="COLLECTED") as cleanup:
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.run_worker_command(
                        {"systemctl_path": "/usr/bin/systemctl"},
                        "workspace-shell-job-test",
                        ["/usr/bin/false"],
                        job_root,
                        1000,
                    )
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("boom", str(raised.exception))
            cleanup.assert_called_once()
            self.assertFalse(job_root.exists())

    def test_launch_cleanup_failure_retains_workspace_and_reports_both_failures(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            (job_root / "workspace").mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            cgroup = job_launcher.ShellRuntimeError("CGROUP_CLEANUP_FAILED", "still active")
            with patch.object(job_launcher, "bounded_run", side_effect=original), \
                 patch.object(job_launcher, "cleanup_state", side_effect=cgroup):
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.run_worker_command(
                        {"systemctl_path": "/usr/bin/systemctl"},
                        "workspace-shell-job-test",
                        ["/usr/bin/false"],
                        job_root,
                        1000,
                    )
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("cgroup_cleanup_failed", str(raised.exception))
            self.assertIn("CGROUP_CLEANUP_FAILED", str(raised.exception))
            self.assertTrue(job_root.exists())

    def test_cleanup_failure_preserves_original_code_and_reports_cleanup_error(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            job_root = root / "job"
            job_root.mkdir()
            original = job_launcher.ShellRuntimeError("LAUNCH_PROBE", "boom")
            with patch.object(job_launcher.shutil, "rmtree", side_effect=OSError("cleanup exploded")):
                with self.assertRaises(job_launcher.ShellRuntimeError) as raised:
                    job_launcher.cleanup_disposable_workspace(job_root, original_error=original)
            self.assertEqual(raised.exception.code, "LAUNCH_PROBE")
            self.assertIn("workspace_cleanup_failed", str(raised.exception))
            self.assertIn("cleanup exploded", str(raised.exception))
            self.assertTrue(job_root.exists())

    def test_read_only_job_without_evidence_keeps_exact_candidate_workspace(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "candidate"
            source.mkdir()
            job_root = root / "job"

            workspace, scratch = job_launcher.prepare_job_workspace(
                source,
                job_root,
                {"write_scratch": False},
                evidence_root=None,
            )

            self.assertEqual(workspace, source)
            self.assertIsNone(scratch)
            self.assertFalse(job_root.exists())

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
        self.assertIn('def prepare_job_workspace(source_root, job_root, resolved, evidence_root=None):', source)
        self.assertIn('needs_copy = bool(resolved["write_scratch"]) or evidence_root is not None', source)
        self.assertIn('def cleanup_disposable_workspace(job_root, original_error=None):', source)
        self.assertIn('def grant_readonly_workspace_access(root, worker_gid):', source)
        self.assertIn('def run_worker_command(', source)
        self.assertIn('"--property=LoadState"', source)
        self.assertIn('"CGROUP_STATE_DISCOVERY_FAILED"', source)
        self.assertIn('text=False', source)
        self.assertIn('if not isinstance(proc.stdout, bytes) or not isinstance(proc.stderr, bytes):', source)
        self.assertIn('if b"\\r" in raw_stdout or b"\\x00" in raw_stdout:', source)
        self.assertIn('raw_records = raw_stdout[:-1].split(b"\\n")', source)
        self.assertIn('len(raw_records) != 3', source)
        self.assertIn('expected = {"LoadState", "ActiveState", "ControlGroup"}', source)
        self.assertIn('if key in values:', source)
        self.assertIn('load_state == "not-found"', source)
        self.assertIn('active_state != "inactive" or control_group', source)
        self.assertIn('SUPPORTED_SYSTEMD_ACTIVE_STATES', source)
        self.assertIn('def _validate_loaded_control_group(unit, control_group):', source)
        self.assertIn('if not control_group.startswith("/"):', source)
        self.assertIn('_validate_loaded_control_group(unit, control_group)', source)
        self.assertIn('read_only_workspace_path=None', source)
        self.assertIn('ReadOnlyPaths=', source)
        self.assertIn('ReadWritePaths=', source)
        self.assertIn('def build_bwrap_command(cfg, workspace_path, cwd, resolved, evidence_root=None):', source)
        self.assertIn('"/workspace/local_artifacts/evidence"', source)
        self.assertIn('"EVIDENCE_NOT_READ_ONLY_MOUNT"', source)
        self.assertIn('cfg.get("evidence_roots", {}).get(target)', source)


if __name__ == "__main__":
    unittest.main()
