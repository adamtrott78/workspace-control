"""Fail-closed Git CLI reader for immutable worker-result candidates."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
import os
import re
import subprocess
import tempfile

from .github_candidate import (
    GitHubCandidateError,
    GitHubCandidateObservation,
)


_REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_REF_RE = re.compile(r"^refs/heads/[A-Za-z0-9._/-]+$")
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_REVIEWED_GIT_PATH = "/usr/bin/git"


@dataclass(frozen=True)
class GitCliCandidateReaderConfig:
    allowed_repositories: frozenset[str]
    git_path: str = _REVIEWED_GIT_PATH
    timeout_seconds: int = 30

    def validate(self) -> None:
        if not self.allowed_repositories:
            raise ValueError("candidate_repository_allowlist_required")
        for repository in self.allowed_repositories:
            if not _REPOSITORY_RE.fullmatch(repository):
                raise ValueError("candidate_repository_allowlist_invalid")
        if self.git_path != _REVIEWED_GIT_PATH:
            raise ValueError("candidate_git_path_not_reviewed")
        if not os.path.isabs(self.git_path):
            raise ValueError("candidate_git_path_must_be_absolute")
        if self.timeout_seconds < 1 or self.timeout_seconds > 120:
            raise ValueError("candidate_git_timeout_out_of_range")


class GitCliCandidateReader:
    """Read public GitHub candidate bytes at exact immutable commits.

    Git execution is hermetic with respect to ambient Git configuration:
    - the executable is pinned to the reviewed absolute path;
    - HOME/XDG/global/system configuration are isolated;
    - no ambient PATH or Git configuration variables are inherited;
    - credential helpers are explicitly disabled;
    - fetches use the exact validated HTTPS URL directly, not a configured
      remote/origin that could be rewritten.
    """

    def __init__(self, config: GitCliCandidateReaderConfig) -> None:
        config.validate()
        self._config = config

    @staticmethod
    def _validate_ref(ref: str) -> None:
        if (
            not _REF_RE.fullmatch(ref)
            or ".." in ref
            or "@{" in ref
            or "\\" in ref
        ):
            raise GitHubCandidateError("candidate_ref_invalid")

    @staticmethod
    def _validate_path(path: str) -> None:
        parsed = PurePosixPath(path)
        if (
            not path
            or path.startswith("/")
            or any(part in {"", ".", ".."} for part in parsed.parts)
            or "\\" in path
        ):
            raise GitHubCandidateError("candidate_path_invalid")

    def _validate_repository(self, repository: str) -> None:
        if (
            not _REPOSITORY_RE.fullmatch(repository)
            or repository not in self._config.allowed_repositories
        ):
            raise GitHubCandidateError("candidate_repository_not_allowed")

    def _git_argv(self, *args: str) -> list[str]:
        return [
            self._config.git_path,
            "-c",
            "credential.helper=",
            "-c",
            "core.askPass=",
            "-c",
            "protocol.file.allow=never",
            *args,
        ]

    def _run(
        self,
        argv: list[str],
        *,
        cwd: str | None = None,
        check: bool = True,
    ) -> subprocess.CompletedProcess[bytes]:
        if not argv or argv[0] != self._config.git_path:
            raise GitHubCandidateError("candidate_git_executable_mismatch")
        with tempfile.TemporaryDirectory(
            prefix="workspace-semantic-git-env-"
        ) as isolated:
            home = os.path.join(isolated, "home")
            xdg = os.path.join(isolated, "xdg")
            work = os.path.join(isolated, "work")
            os.mkdir(home)
            os.mkdir(xdg)
            os.mkdir(work)
            env = {
                "HOME": home,
                "XDG_CONFIG_HOME": xdg,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_TERMINAL_PROMPT": "0",
                "GCM_INTERACTIVE": "Never",
                "LC_ALL": "C",
                "LANG": "C",
            }
            completed = subprocess.run(
                argv,
                cwd=(cwd if cwd is not None else work),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                timeout=self._config.timeout_seconds,
            )
        if check and completed.returncode != 0:
            raise GitHubCandidateError("candidate_git_command_failed")
        return completed

    def resolve_ref_head(
        self,
        *,
        repository: str,
        ref: str,
    ) -> str | None:
        self._validate_repository(repository)
        self._validate_ref(ref)
        remote = f"https://github.com/{repository}.git"
        completed = self._run(
            self._git_argv(
                "ls-remote",
                "--exit-code",
                remote,
                ref,
            ),
            check=False,
        )
        if completed.returncode == 2:
            return None
        if completed.returncode != 0:
            raise GitHubCandidateError("candidate_ref_lookup_failed")
        line = completed.stdout.decode("utf-8", "strict").strip()
        if not line:
            return None
        sha, separator, observed_ref = line.partition("	")
        if (
            separator != "	"
            or observed_ref != ref
            or not _SHA_RE.fullmatch(sha)
        ):
            raise GitHubCandidateError("candidate_ref_lookup_malformed")
        return sha

    def read_exact(
        self,
        *,
        repository: str,
        ref: str,
        path: str,
        commit_sha: str,
    ) -> GitHubCandidateObservation:
        self._validate_repository(repository)
        self._validate_ref(ref)
        self._validate_path(path)
        if not _SHA_RE.fullmatch(commit_sha):
            raise GitHubCandidateError("candidate_commit_sha_invalid")

        remote = f"https://github.com/{repository}.git"
        with tempfile.TemporaryDirectory(
            prefix="workspace-semantic-candidate-"
        ) as directory:
            self._run(
                self._git_argv(
                    "init",
                    "--bare",
                    "-q",
                    directory,
                )
            )
            self._run(
                self._git_argv(
                    "-C",
                    directory,
                    "fetch",
                    "--quiet",
                    "--no-tags",
                    "--depth=1",
                    remote,
                    commit_sha,
                )
            )
            actual = self._run(
                self._git_argv(
                    "-C",
                    directory,
                    "rev-parse",
                    "FETCH_HEAD",
                )
            ).stdout.decode("ascii", "strict").strip()
            if actual != commit_sha:
                raise GitHubCandidateError(
                    "candidate_commit_fetch_mismatch"
                )
            shown = self._run(
                self._git_argv(
                    "-C",
                    directory,
                    "show",
                    f"{commit_sha}:{path}",
                ),
                check=False,
            )
            if shown.returncode != 0:
                raise GitHubCandidateError("candidate_path_not_found")

        return GitHubCandidateObservation(
            repository=repository,
            ref=ref,
            path=path,
            commit_sha=commit_sha,
            content=shown.stdout,
        )
