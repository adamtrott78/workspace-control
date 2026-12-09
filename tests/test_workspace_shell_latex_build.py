from contextlib import ExitStack
import base64
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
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

    def test_hero_operation_binds_task_and_directory(self):
        resolved = launcher.resolve_profile(self.manifest, "latex-build", ["compile-hero"])
        self.assertTrue(resolved["latex_build"])
        self.assertTrue(resolved["latex_hero"])
        self.assertEqual(resolved["argv"], ["-I", "-B", "/workspace-shell-latex-build.py", "compile-hero"])
        launcher.assert_latex_build_scope(launcher.LATEX_TASK, launcher.LATEX_HERO_CWD, hero=True)
        for task, cwd, hero in (
            ("other-task", launcher.LATEX_HERO_CWD, True),
            (launcher.LATEX_TASK, launcher.LATEX_CWD, True),
            (launcher.LATEX_TASK, launcher.LATEX_HERO_CWD, False),
        ):
            with self.assertRaisesRegex(Exception, "LATEX_BUILD_SCOPE_DENIED"):
                launcher.assert_latex_build_scope(task, cwd, hero=hero)
        for argv in (["compile-hero", "another.tex"], ["compile-hero", "-shell-escape"], ["plot"]):
            with self.assertRaisesRegex(Exception, "PROFILE_ARGV_DENIED"):
                launcher.resolve_profile(self.manifest, "latex-build", argv)

    def test_hero_compiler_checks_source_before_invocation(self):
        with tempfile.TemporaryDirectory() as td:
            directory = Path(td)
            source = directory / wrapper.HERO_NAME
            accepted = b"accepted figure fixture"
            source.write_bytes(accepted)
            with patch.object(wrapper, "HERO_DIR", directory), \
                    patch.object(wrapper, "HERO_SHA256", hashlib.sha256(accepted).hexdigest()), \
                    patch.object(wrapper.Path, "cwd", return_value=directory), \
                    patch.object(wrapper.os, "access", return_value=True), \
                    patch.object(wrapper.resource, "setrlimit"), \
                    patch.object(wrapper.subprocess, "run") as run:
                wrapper.compile_hero()
                self.assertEqual(run.call_count, 2)
                command, conversion = [c.args[0] for c in run.call_args_list]
                self.assertEqual(conversion, [
                    "/usr/bin/pdftoppm", "-f", "1", "-l", "1", "-scale-to", "1400",
                    "-png", "-singlefile", "/latex-output/main.pdf", "/latex-output/preview",
                ])
                self.assertEqual(command[0], "/usr/bin/pdflatex")
                self.assertIn("-no-shell-escape", command)
                self.assertIn("-jobname=main", command)
                self.assertEqual(command[-1], wrapper.HERO_NAME)
                run.reset_mock()
                source.write_bytes(b"changed figure")
                with self.assertRaisesRegex(RuntimeError, "locked v4 digest"):
                    wrapper.compile_hero()
                run.assert_not_called()

    def test_figure_two_admits_only_the_fixed_renderer(self):
        resolved = launcher.resolve_profile(self.manifest, "latex-build", ["render-fig02"])
        self.assertTrue(resolved["latex_fig02"])
        self.assertFalse(resolved["latex_hero"])
        self.assertEqual(resolved["argv"], ["-I", "-B", "/workspace-shell-latex-build.py", "render-fig02"])
        with self.assertRaisesRegex(Exception, "PROFILE_ARGV_DENIED"):
            launcher.resolve_profile(self.manifest, "latex-build", ["render-fig02", "other.py"])
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            figures = d / "figures"
            out = d / "output"
            (figures / "data").mkdir(parents=True)
            (out / "data").mkdir(parents=True)
            name = f"{wrapper.FIG02_STEM}.csv"
            (figures / wrapper.FIG02_SCRIPT).write_text("# fixture")
            (figures / "data" / name).write_text("verified\n")
            built = out / "data" / name
            built.write_text("different\n")
            with patch.dict(os.environ, {}, clear=True), \
                    patch.object(wrapper, "HERO_DIR", figures), \
                    patch.object(wrapper, "OUTPUT", out), \
                    patch.object(wrapper.Path, "cwd", return_value=figures), \
                    patch.object(wrapper.os, "access", return_value=True), \
                    patch.object(wrapper.resource, "setrlimit"), \
                    patch.object(wrapper.subprocess, "run") as run:
                with self.assertRaisesRegex(RuntimeError, "plotting CSV differs"):
                    wrapper.render_figure_two()
                run.assert_called_once()
                run.reset_mock()
                built.write_text("verified\n")
                wrapper.render_figure_two()
                calls = [call.args[0] for call in run.call_args_list]
                self.assertEqual(calls[0], [
                    "/usr/bin/python3", "-I", "-B", str(figures / wrapper.FIG02_SCRIPT),
                    "--output-dir", str(out),
                ])
                self.assertEqual(run.call_args_list[0].kwargs["env"]["LD_LIBRARY_PATH"],
                                 "/usr/lib/x86_64-linux-gnu/blas:/usr/lib/x86_64-linux-gnu/lapack:/usr/lib/x86_64-linux-gnu:/lib/x86_64-linux-gnu")
                self.assertEqual(run.call_args_list[0].kwargs["env"]["MATPLOTLIBRC"],
                                 "/usr/share/matplotlib/matplotlib.conf/matplotlibrc")
                self.assertNotIn("MATPLOTLIBRC", run.call_args_list[1].kwargs["env"])
                self.assertNotIn("LD_LIBRARY_PATH", run.call_args_list[1].kwargs["env"])
                self.assertEqual(calls[1][-2:], [
                    str(out / launcher.LATEX_FIG02_ENTRY), str(out / "preview"),
                ])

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

    def test_staging_rejects_nonregular_and_linked_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            scratch = Path(td)
            job = scratch / "job"
            output = job / "latex-output"
            output.mkdir(parents=True)
            pdf = output / "main.pdf"
            original = b"%PDF-1.4\nfixture\n"
            pdf.write_bytes(original)
            staged, info = launcher.stage_latex_pdf(job, scratch, os.getuid())
            self.assertEqual(staged.read_bytes(), original)
            self.assertEqual(info["sha256"], hashlib.sha256(original).hexdigest())
            self.assertEqual(staged.stat().st_mode & 0o777, 0o600)

            pdf.unlink()
            pdf.symlink_to(staged)
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_IO"):
                launcher.stage_latex_pdf(job, scratch, os.getuid())
            pdf.unlink()
            os.link(staged, pdf)
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                launcher.stage_latex_pdf(job, scratch, os.getuid())
            pdf.unlink()
            os.mkfifo(pdf)
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                launcher.stage_latex_pdf(job, scratch, os.getuid())
            pdf.unlink()
            pdf.write_bytes(b"not a PDF")
            with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                launcher.stage_latex_pdf(job, scratch, os.getuid())
            pdf.write_bytes(original)
            with patch.object(launcher, "LATEX_ARTIFACT_LIMIT", 8):
                with self.assertRaisesRegex(Exception, "LATEX_ARTIFACT_INVALID"):
                    launcher.stage_latex_pdf(job, scratch, os.getuid())
            staged.unlink()
            self.assertEqual(list(scratch.glob(".latex-output-*")), [])

    def run_publication_request(self, scratch, failure=None, *, hero=False, fig02=False, fig03=False, fig04=False):
        source = scratch / "source"
        source.mkdir()
        manuscript = scratch / launcher.LATEX_ARTIFACT_NAME
        hero_bundle = scratch / launcher.LATEX_HERO_BUNDLE
        fig02_bundle = scratch / launcher.LATEX_FIG02_BUNDLE
        fig03_bundle = scratch / launcher.LATEX_FIG03_BUNDLE
        latest = scratch / (
            launcher.LATEX_FIG04_BUNDLE if fig04 else launcher.LATEX_FIG03_BUNDLE if fig03 else launcher.LATEX_FIG02_BUNDLE if fig02 else
            launcher.LATEX_HERO_BUNDLE if hero else launcher.LATEX_ARTIFACT_NAME
        )
        entry = (launcher.LATEX_FIG04_ENTRY if fig04 else launcher.LATEX_FIG03_ENTRY if fig03 else launcher.LATEX_FIG02_ENTRY if fig02 else
                 launcher.LATEX_HERO_ENTRY if hero else "main.pdf")
        visual = hero or fig02 or fig03 or fig04
        if visual:
            manuscript.write_bytes(b"unchanged manuscript slot")
        if fig02 or fig03 or fig04:
            hero_bundle.write_bytes(b"unchanged Figure 1 slot")
        if fig03 or fig04:
            fig02_bundle.write_bytes(b"unchanged Figure 2 slot")
        if fig04:
            fig03_bundle.write_bytes(b"unchanged Figure 3 slot")
        with zipfile.ZipFile(latest, "w") as bundle:
            bundle.writestr(entry, b"%PDF-1.4\nprevious\n")
        previous = latest.read_bytes()
        cfg = {
            "scratch_root": str(scratch), "receipt_root": str(scratch / "receipts"),
            "worker_uid": os.getuid(), "worker_gid": os.getgid(), "frontend_gid": os.getgid(),
        }
        request = {
            "schema": "workspace-shell-job-request.v1", "operation": "exec",
            "target": "PADataset", "expected_sha": "a" * 40,
            "authority_sha": "b" * 40, "profile": "latex-build",
            "argv": ["render-fig04" if fig04 else "render-fig03" if fig03 else "render-fig02" if fig02 else "compile-hero" if hero else "compile"],
            "cwd": launcher.LATEX_HERO_CWD if visual else launcher.LATEX_CWD,
            "task_id": launcher.LATEX_TASK, "timeout_ms": 5000,
        }
        pdf = b"%PDF-1.4\nnew\n"
        png = launcher.HERO_PREVIEW_HEADER + b"test preview"
        real_cleanup = launcher.cleanup_disposable_workspace

        def cleanup(path, **kwargs):
            self.assertEqual(latest.read_bytes(), previous)
            if failure == "workspace cleanup":
                raise RuntimeError("injected workspace cleanup")
            real_cleanup(path, **kwargs)

        def worker(_cfg, _unit, _command, job, _timeout, **kwargs):
            filename = launcher.LATEX_FIG04_ENTRY if fig04 else launcher.LATEX_FIG03_ENTRY if fig03 else launcher.LATEX_FIG02_ENTRY if fig02 else "main.pdf"
            (job / "latex-output" / filename).write_bytes(pdf)
            if visual:
                preview_file = job / "latex-output" / launcher.HERO_PREVIEW_NAME
                if failure == "preview symlink":
                    preview_file.symlink_to(job / "latex-output" / "main.pdf")
                elif failure == "invalid preview":
                    preview_file.write_bytes(b"not a PNG")
                elif failure == "oversized preview":
                    preview_file.write_bytes(png + bytes(launcher.HERO_PREVIEW_LIMIT))
                elif failure != "missing preview":
                    preview_file.write_bytes(png)
            result = dict.fromkeys((
                "duration_ms", "exit_code", "stdout_bytes_seen", "stderr_bytes_seen",
                "timed_out", "cancelled", "stdout_truncated", "stderr_truncated",
            ), 0)
            stream_hash = hashlib.sha256(b"").hexdigest()
            result.update(signal=None, stdout=b"", stderr=b"",
                          stdout_sha256=stream_hash, stderr_sha256=stream_hash)
            return 1, result, "COLLECTED"

        def receipt(_root, data, **kwargs):
            self.assertEqual(latest.read_bytes(), previous)
            self.assertEqual(list(scratch.glob("job-*")), [])
            self.assertNotIn("latex_artifact", data)
            self.assertEqual(data["latex_candidate_pdf"]["sha256"], hashlib.sha256(pdf).hexdigest())
            if visual:
                self.assertEqual(data["latex_candidate_preview"]["sha256"], hashlib.sha256(png).hexdigest())
            else:
                self.assertNotIn("latex_candidate_preview", data)
            if failure == "receipt write":
                raise RuntimeError("injected receipt write")
            return dict(data, receipt_sha256="d" * 64)

        with ExitStack() as stack:
            mocks = {
                "require_secure_directory": {"return_value": scratch},
                "candidate_materializer_rpc": {"return_value": (source, {})},
                "verify_source_tree": {"return_value": source},
                "hardened_git": {"side_effect": ["a" * 40, "c" * 40, ""]},
                "grant_readonly_workspace_access": {},
                "build_bwrap_command": {"return_value": []},
                "build_systemd_run_command": {"return_value": []},
                "run_worker_command": {"side_effect": worker},
                "write_receipt": {"side_effect": receipt},
                "cleanup_disposable_workspace": {"side_effect": cleanup},
            }
            for name, options in mocks.items():
                stack.enter_context(patch.object(launcher, name, **options))
            stack.enter_context(patch.object(launcher.os, "chown"))
            if failure == "atomic replace":
                stack.enter_context(patch.object(launcher.os, "replace", side_effect=OSError("injected atomic replace")))
            if failure:
                expected = {
                    "missing preview": "LATEX_ARTIFACT_IO",
                    "preview symlink": "LATEX_ARTIFACT_IO",
                    "invalid preview": "LATEX_ARTIFACT_INVALID",
                    "oversized preview": "LATEX_ARTIFACT_INVALID",
                }.get(failure, "injected " + failure)
                with self.assertRaisesRegex(Exception, expected):
                    launcher.run_request(cfg, self.manifest, request)
                self.assertEqual(latest.read_bytes(), previous)
            else:
                result = launcher.run_request(cfg, self.manifest, request)
                self.assertEqual(result["latex_artifact"]["path"], str(latest))
                with zipfile.ZipFile(latest) as bundle:
                    manifest = json.loads(bundle.read("publication-receipt.json"))
                    self.assertEqual(bundle.read(entry), pdf)
                    if visual:
                        self.assertEqual(bundle.read(launcher.HERO_PREVIEW_NAME), png)
                    else:
                        self.assertEqual(set(bundle.namelist()), {"main.pdf", "publication-receipt.json"})
                self.assertEqual(manifest["pdf"]["name"], entry)
                artifact = result["latex_artifact"]
                if visual:
                    self.assertEqual(base64.b64decode(artifact["inline_pdf_base64"], validate=True), pdf)
                    self.assertEqual(base64.b64decode(artifact["inline_preview_base64"], validate=True), png)
                    self.assertEqual(artifact["preview"], manifest["preview"])
                else:
                    self.assertNotIn("inline_pdf_base64", artifact)
                    self.assertNotIn("inline_preview_base64", artifact)
                    self.assertNotIn("preview", manifest)
                self.assertEqual(manifest["build_receipt_id"], result["receipt_id"])
                self.assertEqual(manifest["build_receipt_sha256"], "d" * 64)
                self.assertEqual(manifest["git_sha"], request["expected_sha"])
                self.assertEqual(manifest["pdf"]["sha256"], result["latex_artifact"]["sha256"])
        self.assertEqual(list(scratch.glob(".latex-*")), [])
        if visual:
            self.assertEqual(manuscript.read_bytes(), b"unchanged manuscript slot")
        if fig02 or fig03 or fig04:
            self.assertEqual(hero_bundle.read_bytes(), b"unchanged Figure 1 slot")
        if fig03:
            self.assertEqual(fig02_bundle.read_bytes(), b"unchanged Figure 2 slot")
        if fig04:
            self.assertEqual(fig03_bundle.read_bytes(), b"unchanged Figure 3 slot")

    def test_request_preserves_previous_pdf_on_cleanup_or_receipt_failure(self):
        for failure in ("workspace cleanup", "receipt write", "atomic replace"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                self.run_publication_request(Path(td), failure)

    def test_success_publishes_pdf_and_commit_receipt_together(self):
        with tempfile.TemporaryDirectory() as td:
            self.run_publication_request(Path(td))

    def test_hero_publishes_separately_and_preserves_prior_artifacts_on_failure(self):
        for failure in (
            None, "workspace cleanup", "receipt write", "atomic replace",
            "missing preview", "preview symlink", "invalid preview", "oversized preview",
        ):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                self.run_publication_request(Path(td), failure, hero=True)

    def test_figure_two_has_a_separate_publication_slot(self):
        for failure in (None, "workspace cleanup", "receipt write", "atomic replace", "missing preview"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                self.run_publication_request(Path(td), failure, fig02=True)

    def test_figure_three_uses_fixed_renderer_and_its_own_slot(self):
        resolved = launcher.resolve_profile(self.manifest, "latex-build", ["render-fig03"])
        self.assertTrue(resolved["latex_fig03"])
        self.assertFalse(resolved["latex_fig02"])
        self.assertEqual(resolved["argv"][-1], "render-fig03")
        with self.assertRaisesRegex(Exception, "PROFILE_ARGV_DENIED"):
            launcher.resolve_profile(self.manifest, "latex-build", ["render-fig03", "other.py"])
        with patch.object(wrapper, "render_publication_plot") as plot:
            wrapper.render_figure_three()
            plot.assert_called_once_with("make_fig03_geometry_adaptive_regime.py",
                                         "fig03_geometry_adaptive_regime")
        for failure in (None, "workspace cleanup", "receipt write", "atomic replace", "missing preview"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                self.run_publication_request(Path(td), failure, fig03=True)

    def test_figure_four_uses_fixed_renderer_and_its_own_slot(self):
        resolved = launcher.resolve_profile(self.manifest, "latex-build", ["render-fig04"])
        self.assertTrue(resolved["latex_fig04"])
        self.assertFalse(resolved["latex_fig03"])
        self.assertEqual(resolved["argv"][-1], "render-fig04")
        with patch.object(wrapper, "render_publication_plot") as plot:
            wrapper.render_figure_four()
            plot.assert_called_once_with("make_fig04_residual_risk.py", "fig04_residual_risk")
        for failure in (None, "workspace cleanup", "receipt write", "atomic replace", "missing preview"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                self.run_publication_request(Path(td), failure, fig04=True)


if __name__ == "__main__":
    unittest.main()
