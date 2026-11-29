from __future__ import annotations

import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import urllib.request


ROOT = Path(__file__).resolve().parent.parent
PROBE_PATH = (
    ROOT / "scripts" / "lambda_ci_v3_workspace_control_codex_zero_tool_probe_v1.py"
)
HELPER_PATH = (
    ROOT / "scripts" / "lambda_ci_v3_workspace_control_codex_calibration_v1.py"
)
CODEX_VERSION = "0.155.1"
CODEX_ARCHIVE_SHA256 = "a0ef8b2debc3bf747e07b1a039354de31300ac0dcc2276498ba281470b5d9115"
CODEX_ARCHIVE_URL = (
    "https://github.com/openai/codex/releases/download/"
    "rust-v0.155.1/codex-x86_64-unknown-linux-musl.tar.gz"
)


def _load_probe():
    spec = importlib.util.spec_from_file_location(
        "workspace_control_zero_tool_probe",
        PROBE_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("probe import unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


probe = _load_probe()


class WorkspaceControlCodexZeroToolProbeTests(unittest.TestCase):
    def test_tool_free_model_catalog_has_instruction_source(self):
        helper = probe._load_trusted_helper(HELPER_PATH)
        catalog = helper._tool_free_model_catalog()
        self.assertEqual(len(catalog["models"]), 1)
        model = catalog["models"][0]
        self.assertIsInstance(model.get("base_instructions"), str)
        self.assertTrue(model["base_instructions"].strip())
        self.assertEqual(model["experimental_supported_tools"], [])
        self.assertEqual(model["shell_type"], "disabled")

    def test_probe_command_uses_exec_and_local_non_auth_provider(self):
        command = probe._build_exec_command(
            codex_bin="/trusted/codex",
            model="gpt-6-astra",
            model_catalog=Path("/trusted/models.json"),
            output_schema=Path("/trusted/schema.json"),
            port=43123,
        )

        self.assertEqual(command[0], "/trusted/codex")
        self.assertIn("exec", command)
        self.assertIn("--ephemeral", command)
        self.assertNotIn("--sandbox", command)
        self.assertIn("--output-schema", command)
        self.assertNotIn("app-server", command)
        self.assertNotIn("stdio://", command)
        rendered = "\n".join(command)
        self.assertIn('model_provider="zero_tool_probe"', rendered)
        self.assertIn('http://127.0.0.1:43123/v1', rendered)
        self.assertIn('requires_openai_auth = false', rendered)
        self.assertIn('request_max_retries = 0', rendered)
        self.assertIn('stream_max_retries = 0', rendered)
        self.assertIn('supports_websockets = false', rendered)

    def test_probe_child_environment_strips_api_keys_and_python_injection(self):
        env = probe._child_environment(
            {
                "OPENAI_API_KEY": "secret",
                "CODEX_ACCESS_TOKEN": "secret",
                "CODEX_API_KEY": "secret",
                "PYTHONPATH": "/candidate",
                "PYTHONHOME": "/candidate-python",
                "SAFE": "yes",
            },
            probe_home=Path("/trusted/probe-home"),
        )

        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertNotIn("CODEX_ACCESS_TOKEN", env)
        self.assertNotIn("CODEX_API_KEY", env)
        self.assertNotIn("PYTHONPATH", env)
        self.assertNotIn("PYTHONHOME", env)
        self.assertEqual(env["CODEX_HOME"], "/trusted/probe-home")
        self.assertEqual(env["SAFE"], "yes")
        self.assertEqual(env["RUST_LOG"], "warn,codex_=trace")
        self.assertEqual(env["NO_PROXY"], "127.0.0.1,localhost")
        self.assertEqual(env["no_proxy"], "127.0.0.1,localhost")

    def test_probe_request_validation_requires_exact_zero_tool_surface(self):
        good = {
            "path": "/v1/responses",
            "authorization_header_present": False,
            "body": {"model": "gpt-6-astra", "tools": []},
        }
        probe._validate_observed_request(good, model="gpt-6-astra")

        bad_cases = [
            {
                **good,
                "authorization_header_present": True,
            },
            {
                **good,
                "body": {
                    "model": "gpt-6-astra",
                    "tools": [{"type": "function", "name": "skills.list"}],
                },
            },
            {
                **good,
                "body": {"model": "gpt-6-astra"},
            },
            {
                **good,
                "path": "/unexpected",
            },
            {
                **good,
                "body": {"model": "other", "tools": []},
            },
        ]
        for case in bad_cases:
            with self.subTest(case=case):
                with self.assertRaises(probe.ProbeError):
                    probe._validate_observed_request(
                        case,
                        model="gpt-6-astra",
                    )

    def test_probe_home_copies_only_trusted_config_not_auth(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            trusted = root / "trusted"
            temp_root = root / "temp"
            trusted.mkdir()
            temp_root.mkdir()
            (trusted / "config.toml").write_text(
                'forced_login_method = "chatgpt"\n'
                'cli_auth_credentials_store = "file"\n'
                '[orchestrator.skills]\n'
                'enabled = false\n',
                encoding="utf-8",
            )
            (trusted / "auth.json").write_text("SECRET", encoding="utf-8")

            home = probe._prepare_probe_home(
                trusted_codex_home=trusted,
                temp_root=temp_root,
            )

            self.assertFalse((home / "auth.json").exists())
            config = (home / "config.toml").read_text(encoding="utf-8")
            self.assertNotIn("forced_login_method", config)
            self.assertNotIn("cli_auth_credentials_store", config)
            self.assertIn('default_permissions = "zero-tool-probe"', config)
            self.assertIn("[permissions.zero-tool-probe]", config)
            self.assertIn('extends = ":read-only"', config)
            self.assertIn("[permissions.zero-tool-probe.network]", config)
            self.assertIn("allow_local_binding = true", config)
            self.assertIn("[permissions.zero-tool-probe.network.domains]", config)
            self.assertIn('"localhost" = "allow"', config)
            self.assertIn('"127.0.0.1" = "allow"', config)
            self.assertIn("[orchestrator.skills]", config)
            self.assertIn("enabled = false", config)

    def test_startup_diagnostic_is_bounded_and_redacts_credentials(self):
        raw = (
            "Authorization: Bearer secret-token\n"
            "access_token=topsecret refresh_token=othersecret\n"
            "key sk-abcdefghijklmnopqrstuvwxyz\n"
        )
        cleaned = probe._sanitize_startup_diagnostic(raw, limit=4096)
        self.assertNotIn("secret-token", cleaned)
        self.assertNotIn("topsecret", cleaned)
        self.assertNotIn("othersecret", cleaned)
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", cleaned)
        self.assertIn("<REDACTED>", cleaned)
        self.assertNotIn("\n", cleaned)
        self.assertIn("\\n", cleaned)

    @unittest.skipUnless(
        os.environ.get("CI") == "true" and os.environ.get("RUNNER_TEMP"),
        "pinned Codex runtime integration executes only in CI",
    )
    def test_pinned_codex_runtime_zero_tool_probe_without_auth(self):
        runner_temp = Path(os.environ["RUNNER_TEMP"])
        root = runner_temp / "workspace-control-codex-zero-tool-integration"
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        archive = root / f"codex-{CODEX_VERSION}.tar.gz"
        if not archive.exists():
            with urllib.request.urlopen(CODEX_ARCHIVE_URL, timeout=120) as response:
                with archive.open("wb") as destination:
                    shutil.copyfileobj(response, destination)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        self.assertEqual(digest, CODEX_ARCHIVE_SHA256)

        extract = root / "extract"
        extract.mkdir(mode=0o700, exist_ok=True)
        codex_bin = extract / "codex-x86_64-unknown-linux-musl"
        if not codex_bin.exists():
            with tarfile.open(archive, "r:gz") as tar:
                member = tar.getmember("codex-x86_64-unknown-linux-musl")
                self.assertTrue(member.isfile())
                source = tar.extractfile(member)
                self.assertIsNotNone(source)
                with codex_bin.open("wb") as destination:
                    shutil.copyfileobj(source, destination)
            codex_bin.chmod(0o555)

        completed = subprocess.run(
            [str(codex_bin), "--version"],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn(CODEX_VERSION, completed.stdout)

        trusted_home = root / "trusted-home"
        trusted_home.mkdir(mode=0o700, exist_ok=True)
        (trusted_home / "config.toml").write_text(
            'forced_login_method = "chatgpt"\n'
            'cli_auth_credentials_store = "file"\n'
            'web_search = "disabled"\n'
            '\n'
            '[agents]\n'
            'enabled = false\n'
            '\n'
            '[orchestrator.mcp]\n'
            'enabled = false\n'
            '\n'
            '[orchestrator.skills]\n'
            'enabled = false\n'
            '\n'
            '[features]\n'
            'apps = false\n'
            'plugins = false\n'
            'tool_suggest = false\n'
            'shell_tool = false\n'
            'unified_exec = false\n'
            'unified_exec_tty = false\n'
            'view_image = false\n'
            'sleep_tool = false\n'
            'multi_agent = false\n'
            'multi_agent_v2 = false\n'
            'image_generation = false\n'
            'code_mode = false\n'
            'code_mode_host = false\n'
            'memories = false\n'
            'standalone_web_search = false\n'
            'web_search_request = false\n'
            'web_search_cached = false\n'
            'request_permissions_tool = false\n'
            'token_budget = false\n'
            'goals = false\n'
            'skill_search = false\n'
            'executor_capability_discovery = false\n'
            'skip_host_skill_discovery = true\n'
            'deferred_executor = false\n'
            'current_time_reminder = false\n'
            '\n'
            '[tools.update_plan]\n'
            'enabled = false\n'
            '\n'
            '[tools.experimental_request_user_input]\n'
            'enabled = false\n',
            encoding="utf-8",
        )
        os.chmod(trusted_home / "config.toml", 0o600)

        env = dict(os.environ)
        for key in ("OPENAI_API_KEY", "CODEX_ACCESS_TOKEN", "CODEX_API_KEY"):
            env.pop(key, None)
        probe.run_probe(
            helper_path=HELPER_PATH,
            codex_bin=str(codex_bin),
            trusted_codex_home=trusted_home,
            temp_root=root,
            environment=env,
        )

    def test_python_isolated_self_test_does_not_execute_candidate_sitecustomize(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            marker = root / "candidate-executed"
            (root / "sitecustomize.py").write_text(
                "from pathlib import Path\n"
                f"Path({str(marker)!r}).write_text('BAD', encoding='utf-8')\n",
                encoding="utf-8",
            )
            env = dict(os.environ)
            env["PYTHONPATH"] = str(root)
            completed = subprocess.run(
                [sys.executable, "-I", str(PROBE_PATH), "--self-test"],
                cwd=root,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn(
                "WORKSPACE_CONTROL_CODEX_ZERO_TOOL_PROBE_SELF_TEST=PASS",
                completed.stdout,
            )
            self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
