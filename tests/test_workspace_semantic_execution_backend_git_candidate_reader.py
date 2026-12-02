"""Deterministic tests for the immutable Git candidate reader."""
from __future__ import annotations

from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "semantic-execution" / "src"
sys.path.insert(0, str(SRC))

from workspace_semantic_execution.adapters.git_candidate_reader import (  # noqa: E402
    GitCliCandidateReader,
    GitCliCandidateReaderConfig,
)
from workspace_semantic_execution.adapters.github_candidate import (  # noqa: E402
    GitHubCandidateError,
)


REPO = "adamtrott78/workspace-control"
REF = "refs/heads/worker-result-candidates-v1"
COMMIT = "a" * 40


class FakeGitReader(GitCliCandidateReader):
    def __init__(self):
        super().__init__(
            GitCliCandidateReaderConfig(
                allowed_repositories=frozenset({REPO})
            )
        )
        self.calls = []

    def _run(self, argv, *, cwd=None, check=True):
        self.calls.append((tuple(argv), cwd, check))
        if "ls-remote" in argv:
            return subprocess.CompletedProcess(
                argv,
                0,
                f"{COMMIT}\t{REF}\n".encode(),
                b"",
            )
        if "rev-parse" in argv:
            return subprocess.CompletedProcess(
                argv,
                0,
                (COMMIT + "\n").encode(),
                b"",
            )
        if "show" in argv:
            return subprocess.CompletedProcess(
                argv,
                0,
                b'{"kind":"RESULT"}',
                b"",
            )
        return subprocess.CompletedProcess(argv, 0, b"", b"")


class GitCliCandidateReaderTests(unittest.TestCase):
    def test_git_path_is_exact_reviewed_absolute_binary(self):
        with self.assertRaisesRegex(
            ValueError,
            "candidate_git_path_not_reviewed",
        ):
            GitCliCandidateReaderConfig(
                allowed_repositories=frozenset({REPO}),
                git_path="git",
            ).validate()
        with self.assertRaisesRegex(
            ValueError,
            "candidate_git_path_not_reviewed",
        ):
            GitCliCandidateReaderConfig(
                allowed_repositories=frozenset({REPO}),
                git_path="/tmp/fake-git",
            ).validate()

    def test_real_subprocess_ignores_hostile_ambient_git_config(self):
        git_path = Path("/usr/bin/git")
        if not git_path.is_file():
            self.skipTest("reviewed /usr/bin/git unavailable")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            hostile_home = root / "hostile-home"
            hostile_xdg = root / "hostile-xdg"
            template = root / "hostile-template"
            hostile_home.mkdir()
            (hostile_xdg / "git").mkdir(parents=True)
            (template / "hooks").mkdir(parents=True)
            (template / "HOSTILE_TEMPLATE_MARKER").write_text(
                "must-not-copy",
                encoding="utf-8",
            )
            global_config = (
                "[credential]\n"
                "    helper = !echo HOSTILE_HELPER\n"
                "[url \"file:///tmp/hostile-origin/\"]\n"
                "    insteadOf = https://github.com/\n"
                "[init]\n"
                f"    templateDir = {template}\n"
            )
            (hostile_home / ".gitconfig").write_text(
                global_config,
                encoding="utf-8",
            )
            (hostile_xdg / "git" / "config").write_text(
                global_config,
                encoding="utf-8",
            )

            reader = GitCliCandidateReader(
                GitCliCandidateReaderConfig(
                    allowed_repositories=frozenset({REPO})
                )
            )
            target = root / "isolated.git"
            with patch.dict(
                os.environ,
                {
                    "HOME": str(hostile_home),
                    "XDG_CONFIG_HOME": str(hostile_xdg),
                    "PATH": str(root),
                    "GIT_CONFIG_COUNT": "1",
                    "GIT_CONFIG_KEY_0": "credential.helper",
                    "GIT_CONFIG_VALUE_0": "!echo HOSTILE_ENV_HELPER",
                },
                clear=False,
            ):
                global_read = reader._run(
                    reader._git_argv(
                        "config",
                        "--global",
                        "--list",
                    ),
                    check=False,
                )
                self.assertEqual(global_read.returncode, 0)
                self.assertEqual(global_read.stdout, b"")
                reader._run(
                    reader._git_argv(
                        "init",
                        "--bare",
                        "-q",
                        str(target),
                    )
                )

            self.assertFalse(
                (target / "HOSTILE_TEMPLATE_MARKER").exists()
            )
            local_config = subprocess.run(
                [
                    str(git_path),
                    "-C",
                    str(target),
                    "config",
                    "--local",
                    "--get-regexp",
                    r"^(credential\.|url\.|init\.)",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(local_config.returncode, 0)
            self.assertEqual(local_config.stdout, b"")

    def test_configuration_requires_explicit_repository_allowlist(self):
        with self.assertRaisesRegex(
            ValueError,
            "candidate_repository_allowlist_required",
        ):
            GitCliCandidateReaderConfig(
                allowed_repositories=frozenset()
            ).validate()

    def test_ref_head_is_exact_and_allowlisted(self):
        reader = FakeGitReader()
        self.assertEqual(
            reader.resolve_ref_head(
                repository=REPO,
                ref=REF,
            ),
            COMMIT,
        )
        with self.assertRaisesRegex(
            GitHubCandidateError,
            "candidate_repository_not_allowed",
        ):
            reader.resolve_ref_head(
                repository="other/repo",
                ref=REF,
            )

    def test_unsafe_ref_or_path_fails_before_git(self):
        reader = FakeGitReader()
        with self.assertRaisesRegex(
            GitHubCandidateError,
            "candidate_ref_invalid",
        ):
            reader.resolve_ref_head(
                repository=REPO,
                ref="refs/heads/../escape",
            )
        with self.assertRaisesRegex(
            GitHubCandidateError,
            "candidate_path_invalid",
        ):
            reader.read_exact(
                repository=REPO,
                ref=REF,
                path="../escape",
                commit_sha=COMMIT,
            )

    def test_read_exact_binds_commit_and_bytes(self):
        reader = FakeGitReader()
        observation = reader.read_exact(
            repository=REPO,
            ref=REF,
            path="worker-results/candidates/smoke.json",
            commit_sha=COMMIT,
        )
        self.assertEqual(observation.repository, REPO)
        self.assertEqual(observation.ref, REF)
        self.assertEqual(observation.commit_sha, COMMIT)
        self.assertEqual(
            observation.content,
            b'{"kind":"RESULT"}',
        )
        self.assertTrue(
            any(
                "fetch" in argv and COMMIT in argv
                for argv, _cwd, _check in reader.calls
            )
        )


if __name__ == "__main__":
    unittest.main()
