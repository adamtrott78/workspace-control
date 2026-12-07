import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "workspace-shell"
sys.path.insert(0, str(PLUGIN / "root"))
launcher = importlib.import_module("job_launcher")
wrapper = importlib.import_module("latex_build")


class WorkspaceShellLatexTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((PLUGIN / "config" / "profiles.v1.json").read_text())

    def test_fixed_task_directory_and_argv(self):
        launcher.assert_target_profile("PADataset", "latex-build")
        with self.assertRaisesRegex(Exception, "TARGET_PROFILE_DENIED"):
            launcher.assert_target_profile("workspace-control", "latex-build")
        launcher.assert_latex_build_scope(launcher.LATEX_TASK, launcher.LATEX_CWD)
        with self.assertRaisesRegex(Exception, "LATEX_BUILD_SCOPE_DENIED"):
            launcher.assert_latex_build_scope("another-task", launcher.LATEX_CWD)
        with self.assertRaisesRegex(Exception, "LATEX_BUILD_SCOPE_DENIED"):
            launcher.assert_latex_build_scope(launcher.LATEX_TASK, ".")
        r = launcher.resolve_profile(self.manifest, "latex-build", ["compile"])
        self.assertEqual(r["argv"], ["-I", "-B", "/workspace-shell-latex-build.py"])
        self.assertEqual(r["max_timeout_ms"], 75000)
        self.assertTrue(r["latex_build"])
        with self.assertRaisesRegex(Exception, "PROFILE_ARGV_DENIED"):
            launcher.resolve_profile(self.manifest, "latex-build", ["compile", "-shell-escape"])

    def test_launcher_mounts_source_read_only_and_output_separately(self):
        r = launcher.resolve_profile(self.manifest, "latex-build", ["compile"])
        command = launcher.build_bwrap_command(
            {"bwrap_path": sys.executable},
            Path("/test/job/workspace"),
            launcher.LATEX_CWD,
            r,
        )
        parts = list(zip(command, command[1:], command[2:]))
        self.assertIn(("--ro-bind", "/test/job/workspace", "/workspace"), parts)
        self.assertIn(("--bind", "/test/job/latex-output", "/latex-output"), parts)
        self.assertNotIn(("--bind", "/test/job/workspace", "/workspace"), parts)
        self.assertIn("--unshare-all", command)
        self.assertIn("--clearenv", command)

    def test_fixed_compiler_order_and_no_shell_escape(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)
            (output / "main.log").write_text("valid final pass\n")
            with patch.object(wrapper, "OUTPUT", output), \
                    patch.object(wrapper, "MANUSCRIPT", Path.cwd()), \
                    patch.object(wrapper.os, "access", return_value=True), \
                    patch.object(wrapper.resource, "setrlimit"), \
                    patch.object(wrapper.subprocess, "run") as run:
                wrapper.main()
                calls = [c.args[0] for c in run.call_args_list]
                self.assertEqual([c[0] for c in calls], [
                    "/usr/bin/pdflatex", "/usr/bin/bibtex", "/usr/bin/pdflatex", "/usr/bin/pdflatex"
                ])
                self.assertTrue(all("-no-shell-escape" in c for c in calls if c[0].endswith("pdflatex")))
                (output / "main.log").write_text("LaTeX Warning: There were undefined references.\n")
                with self.assertRaisesRegex(RuntimeError, "unresolved"):
                    wrapper.main()

    def test_pdf_slot_is_bounded_and_rejects_nonregular_and_linked_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            scratch = Path(td)
            job = scratch / "job"
            output = job / "latex-output"
            output.mkdir(parents=True)
            pdf = output / "main.pdf"
            original = b"%PDF-1.4\nfixture\n"
            pdf.write_bytes(original)
            first = launcher.publish_latex_pdf(job, scratch, os.getuid())
            destination = Path(first["path"])
            self.assertEqual(destination.read_bytes(), original)
            self.assertEqual(first["sha256"], hashlib.sha256(original).hexdigest())
            self.assertEqual(destination.stat().st_mode & 0o777, 0o600)

            pdf.unlink()
            pdf.symlink_to(destination)
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_IO"):
                launcher.publish_latex_pdf(job, scratch, os.getuid())
            pdf.unlink()
            os.link(destination, pdf)
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                launcher.publish_latex_pdf(job, scratch, os.getuid())
            pdf.unlink()
            os.mkfifo(pdf)
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                launcher.publish_latex_pdf(job, scratch, os.getuid())
            pdf.unlink()
            pdf.write_bytes(b"not a PDF")
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                launcher.publish_latex_pdf(job, scratch, os.getuid())
            pdf.write_bytes(original)
            with patch.object(launcher, "LATEX_ARTIFACT_LIMIT", 8):
                with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                    launcher.publish_latex_pdf(job, scratch, os.getuid())
            self.assertEqual(destination.read_bytes(), original)
            self.assertEqual(list(scratch.glob(".latex-pdf-*")), [])


if __name__ == "__main__":
    unittest.main()
