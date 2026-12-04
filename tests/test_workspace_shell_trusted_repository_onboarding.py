import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "workspace-shell"
REGISTRY = PLUGIN / "config" / "trusted-repositories.v1.json"


class WorkspaceShellTrustedRepositoryOnboardingTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))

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
        self.assertIn("workspace-shell-trusted-repositories.v1", launcher)
        self.assertIn("trusted_repository_registry", materializer)
        self.assertIn("registry = load_json(registry_path)", materializer)
        self.assertIn("workspace-shell-trusted-repositories.v1", materializer)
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
            'restore /etc/workspace-shell/trusted-repositories.v1.json',
            upgrade,
        )
        self.assertIn(
            'sudo install -o root -g root -m 0644 "$WC_FETCH/plugins/workspace-shell/config/trusted-repositories.v1.json" /etc/workspace-shell/trusted-repositories.v1.json',
            upgrade,
        )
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
