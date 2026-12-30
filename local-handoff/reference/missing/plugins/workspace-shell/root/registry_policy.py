#!/usr/bin/env python3
"""Canonical trusted-repository registry policy for Workspace Shell root services."""

import re

TRUSTED_REPOSITORY_REGISTRY_PATH = "/etc/workspace-shell/trusted-repositories.v1.json"
REGISTRY_VERSION = "workspace-shell-trusted-repositories.v1"
KNOWN_PROFILES = frozenset({
    "git-read",
    "pytest-bounded",
    "candidate-pytest",
    "validation-bounded",
    "file-list",
    "file-read",
    "file-hash",
    "research-bounded",
})
TARGET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,99}$")
GITHUB_OWNER_RE = re.compile(r"^[A-Za-z0-9-]{1,39}$")
GITHUB_REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")


def valid_github_repository_identity(value):
    if not isinstance(value, str):
        return False
    parts = value.split("/")
    if len(parts) != 2:
        return False
    owner, repository = parts
    if (
        GITHUB_OWNER_RE.fullmatch(owner) is None
        or owner.startswith("-")
        or owner.endswith("-")
        or "--" in owner
    ):
        return False
    if (
        GITHUB_REPOSITORY_RE.fullmatch(repository) is None
        or repository in {".", ".."}
    ):
        return False
    return True


def validate_trusted_repository_registry(registry, fail, invalid_code):
    if not isinstance(registry, dict):
        fail(invalid_code, "trusted repository registry must be an object")
    schema_version = registry.get("schema_version")
    if (
        type(schema_version) not in (int, float)
        or schema_version != 1
        or registry.get("registry_version") != REGISTRY_VERSION
    ):
        fail(invalid_code, "trusted repository registry schema mismatch")
    repositories = registry.get("repositories")
    if not isinstance(repositories, dict):
        fail(invalid_code, "trusted repository registry is missing repositories")

    for target, entry in repositories.items():
        if not isinstance(target, str) or TARGET_RE.fullmatch(target) is None:
            fail(invalid_code, f"invalid trusted repository target {target!r}")
        if not isinstance(entry, dict):
            fail(invalid_code, f"invalid trusted repository entry {target}")
        repository = entry.get("repository")
        if not valid_github_repository_identity(repository):
            fail(invalid_code, f"invalid repository identity for {target}")
        if entry.get("transport") != "public_https":
            fail(invalid_code, f"unsupported repository transport for {target}")
        if entry.get("url") != f"https://github.com/{repository}.git":
            fail(invalid_code, f"repository URL mismatch for {target}")
        profiles = entry.get("profiles")
        if (
            not isinstance(profiles, list)
            or not profiles
            or any(not isinstance(profile, str) for profile in profiles)
            or len(set(profiles)) != len(profiles)
        ):
            fail(invalid_code, f"invalid profile set for {target}")
        unknown = [profile for profile in profiles if profile not in KNOWN_PROFILES]
        if unknown:
            fail(invalid_code, f"unknown profile {unknown[0]} for {target}")
    return registry


def load_trusted_repository_policy(
    *,
    registry_path,
    target,
    load_json,
    fail,
    invalid_code,
    missing_code,
    config_code="CONFIG_INVALID",
):
    if registry_path != TRUSTED_REPOSITORY_REGISTRY_PATH:
        fail(
            config_code,
            f"trusted_repository_registry must equal {TRUSTED_REPOSITORY_REGISTRY_PATH}",
        )
    registry = validate_trusted_repository_registry(
        load_json(registry_path),
        fail,
        invalid_code,
    )
    policy = registry["repositories"].get(target)
    if not isinstance(policy, dict):
        fail(missing_code, "target is absent from the trusted repository registry")
    return policy
