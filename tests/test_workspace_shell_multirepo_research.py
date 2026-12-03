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

        sudo = shutil.which("sudo")
        setpriv = shutil.which("setpriv")
        if sys.platform != "linux" or not sudo or not setpriv:
            self.skipTest("Linux sudo+setpriv required for capability-empty materializer regression")
        probe = subprocess.run(
            [sudo, "-n", "true"],
            cwd=ROOT,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if probe.returncode != 0:
            self.skipTest("passwordless sudo required for capability-empty materializer regression")

        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            td.chmod(0o755)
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
            shutil.copy2(PLUGIN / "root" / "candidate_materializer.py", module_copy)
            module_copy.chmod(0o644)
            helper = td / "materializer_identity_probe.py"
            helper.write_text(textwrap.dedent(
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
                sha_fresh = "1" * 40
                sha_legacy = "2" * 40
                cfg = {{
                    "socket_path": str(control / "candidate-materializer.sock"),
                    "candidate_store_root": str(store),
                    "frontend_gid": 41010,
                    "worker_gid": 41011,
                    "sources": {{
                        "PADataset": {{
                            "repository": "adamtrott78/PADataset",
                            "transport": "public_https",
                            "url": "https://github.com/adamtrott78/PADataset.git",
                        }}
                    }},
                }}

                def fake_run_git(args, **_kwargs):
                    if len(args) >= 3 and args[0] == "-C":
                        if args[2:] == ["status", "--porcelain=v1", "--untracked-files=normal"]:
                            return ""
                        if args[2:] == ["rev-parse", "HEAD^{{tree}}"]:
                            return "b" * 40
                        if args[2:] == ["rev-parse", "HEAD"]:
                            value = args[1]
                            if sha_fresh in value:
                                return sha_fresh
                            if sha_legacy in value:
                                return sha_legacy
                    return ""

                cm.run_git = fake_run_git

                server = cm.prepare_server_socket(cfg)
                try:
                    sock = control / "candidate-materializer.sock"
                    assert sock.exists()
                    assert os.lstat(sock).st_gid == 41010
                    assert (os.lstat(sock).st_mode & 0o777) == 0o660
                finally:
                    server.close()

                fresh = cm.materialize(cfg, "PADataset", sha_fresh)
                assert fresh["cache_hit"] is False
                fresh_root = store / "PADataset" / sha_fresh
                assert fresh_root.is_dir()
                assert os.lstat(fresh_root).st_gid == 41011

                legacy_root = store / "PADataset" / sha_legacy
                legacy_root.mkdir(mode=0o700)
                legacy_file = legacy_root / "legacy.txt"
                legacy_file.write_text("legacy")
                assert os.lstat(legacy_file).st_gid == 0
                legacy = cm.materialize(cfg, "PADataset", sha_legacy)
                assert legacy["cache_hit"] is True
                assert os.lstat(legacy_root).st_gid == 41011
                assert os.lstat(legacy_file).st_gid == 41011
                """
            ))
            helper.chmod(0o644)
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
                        sys.executable, str(helper),
                    ],
                    cwd=ROOT,
                    check=False,
                    text=True,
                    capture_output=True,
                    timeout=30,
                )
                self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            finally:
                subprocess.run([sudo, "-n", "rm", "-rf", str(td)], check=False)

    def test_upgrade_first_install_and_failure_restore_service_state(self):
        sudo = shutil.which("sudo")
        if not sudo:
            self.skipTest("sudo command required for service-state regression")

        services = [
            "workspace-shell-candidate-materializer.service",
            "workspace-shell-job-launcher.service",
            "workspace-shell-root-broker.service",
            "workspace-shell-mcp.service",
            "workspace-shell-tunnel.service",
        ]
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            fakebin = td / "bin"
            fakebin.mkdir()
            state = td / "state.json"
            log = td / "systemctl.log"
            log.touch()
            state.write_text(json.dumps({
                services[0]: {"load": "not-found", "active": False, "enabled": False},
                services[1]: {"load": "loaded", "active": True, "enabled": True},
                services[2]: {"load": "loaded", "active": False, "enabled": True},
                services[3]: {"load": "loaded", "active": True, "enabled": True},
                services[4]: {"load": "loaded", "active": True, "enabled": True},
            }))

            fake_systemctl = fakebin / "systemctl"
            fake_systemctl.write_text(textwrap.dedent(
                """
                #!/usr/bin/env python3
                import json
                import os
                from pathlib import Path
                import sys

                state_path = Path(os.environ["FAKE_SYSTEMCTL_STATE"])
                log_path = Path(os.environ["FAKE_SYSTEMCTL_LOG"])
                state = json.loads(state_path.read_text())
                args = sys.argv[1:]
                cmd = args[0]
                svc = args[-1]
                item = state.get(svc, {"load": "not-found", "active": False, "enabled": False})

                def save():
                    state[svc] = item
                    state_path.write_text(json.dumps(state))

                if cmd == "show":
                    print(item["load"])
                    raise SystemExit(0)
                if cmd == "is-active":
                    raise SystemExit(0 if item["load"] != "not-found" and item["active"] else 3)
                if cmd == "is-enabled":
                    raise SystemExit(0 if item["load"] != "not-found" and item["enabled"] else 1)
                if cmd in {"stop", "start", "enable", "disable"}:
                    with log_path.open("a") as f:
                        f.write(f"{cmd} {svc}\n")
                    if item["load"] == "not-found":
                        raise SystemExit(5)
                    if cmd == "stop":
                        item["active"] = False
                    elif cmd == "start":
                        item["active"] = True
                    elif cmd == "enable":
                        item["enabled"] = True
                    elif cmd == "disable":
                        item["enabled"] = False
                    save()
                    raise SystemExit(0)
                raise SystemExit(2)
                """
            ).lstrip())
            fake_systemctl.chmod(0o755)

            script = td / "probe.sh"
            script.write_text(textwrap.dedent(
                f"""
                #!/usr/bin/env bash
                set -euo pipefail
                export PATH={str(fakebin)!r}:$PATH
                export FAKE_SYSTEMCTL_STATE={str(state)!r}
                export FAKE_SYSTEMCTL_LOG={str(log)!r}
                export FAKE_SYSTEMCTL={str(fake_systemctl)!r}
                source {str(SERVICE_STATE)!r}
                workspace_shell_systemctl() {{
                  "$FAKE_SYSTEMCTL" "$@"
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

                # Simulate install followed by an injected later failure: the new
                # candidate unit now exists and is active/enabled, while all old
                # units are down. Rollback must not treat the new unit as prior state.
                python3 - <<'PY'
                import json, os
                from pathlib import Path
                p=Path(os.environ["FAKE_SYSTEMCTL_STATE"])
                d=json.loads(p.read_text())
                c="workspace-shell-candidate-materializer.service"
                d[c]={{"load":"not-found","active":False,"enabled":False}}
                for k,v in d.items():
                    if k != c:
                        v["active"]=False
                        v["enabled"]=False
                p.write_text(json.dumps(d))
                PY
                workspace_shell_restore_service_state "${{SERVICES[@]}}"
                """
            ))
            script.chmod(0o755)

            env = os.environ.copy()
            cp = subprocess.run(
                ["/usr/bin/bash", str(script)],
                cwd=ROOT,
                env=env,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            calls = log.read_text().splitlines()
            self.assertIn(
                "stop workspace-shell-tunnel.service",
                calls,
                "regression must exercise the real stop path for preexisting units",
            )
            self.assertIn(
                "start workspace-shell-tunnel.service",
                calls,
                "regression must exercise prior-state restoration",
            )
            self.assertNotIn(
                "stop workspace-shell-candidate-materializer.service",
                calls,
                "first-install stop/rollback must not touch a candidate unit that did not preexist",
            )
            self.assertNotIn(
                "start workspace-shell-candidate-materializer.service",
                calls,
                "rollback must not start a unit that did not preexist",
            )
            restored = json.loads(state.read_text())
            self.assertTrue(restored[services[1]]["active"])
            self.assertTrue(restored[services[1]]["enabled"])
            self.assertFalse(restored[services[2]]["active"])
            self.assertTrue(restored[services[2]]["enabled"])
            self.assertTrue(restored[services[3]]["active"])
            self.assertTrue(restored[services[4]]["active"])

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
        self.assertIn('source "$SERVICE_STATE_LIB"', upgrade)
        self.assertIn('workspace_shell_capture_service_state "${SERVICES[@]}"', upgrade)
        self.assertIn('workspace_shell_stop_preexisting_services "${STOP_SERVICES[@]}"', upgrade)
        self.assertIn('workspace_shell_restore_service_state "${SERVICES[@]}"', upgrade)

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
