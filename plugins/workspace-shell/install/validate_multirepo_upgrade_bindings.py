#!/usr/bin/env python3
"""Validate durable task bindings for the Workspace Shell multirepo runtime upgrade."""

import argparse
import json
import re
from pathlib import Path

SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def fail(message):
    raise SystemExit(message)


def load_active_task(root, task_id):
    path = Path(root) / "tasks" / "active" / f"{task_id}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("task_id") != task_id:
        fail(f"{task_id}: task_id mismatch")
    if data.get("status") != "IN_PROGRESS":
        fail(f"{task_id}: status must be IN_PROGRESS")
    return data


def repository_checkpoint(task, repository):
    for entry in task.get("repositories", []):
        if entry.get("name") == repository:
            value = (entry.get("remote") or {}).get("checkpoint_sha")
            if isinstance(value, str):
                return value
    return None


def reviewed_runtime_checkpoint(task):
    values = [
        entry.get("identity")
        for entry in task.get("checkpoints", [])
        if entry.get("id") == "reviewed-runtime-source"
        and entry.get("kind") == "git_commit"
    ]
    if len(values) != 1 or not isinstance(values[0], str) or SHA_RE.fullmatch(values[0]) is None:
        fail("onboarding task must contain exactly one reviewed-runtime-source git_commit checkpoint")
    return values[0]


def validate_bindings(root, expected_exec, expected_pad, expected_runtime):
    for label, value in (
        ("workspace-control execution", expected_exec),
        ("PADataset execution", expected_pad),
        ("reviewed runtime", expected_runtime),
    ):
        if SHA_RE.fullmatch(value or "") is None:
            fail(f"{label} SHA must be full lowercase SHA")

    shell = load_active_task(root, "workspace-shell-multirepo-research-v1")
    research = load_active_task(root, "mth602-final-multisurrogate-dqnguard-v1")
    onboarding = load_active_task(root, "workspace-shell-trusted-repository-onboarding-v1")

    if repository_checkpoint(shell, "workspace-control") != expected_exec:
        fail("workspace-shell task does not bind expected workspace-control execution SHA")
    if repository_checkpoint(shell, "PADataset") != expected_pad:
        fail("workspace-shell task does not bind expected PADataset execution SHA")
    if repository_checkpoint(research, "PADataset") != expected_pad:
        fail("MTH602 task does not bind expected PADataset execution SHA")
    if reviewed_runtime_checkpoint(onboarding) != expected_runtime:
        fail("onboarding task does not bind exact reviewed runtime source SHA")

    return {
        "workspace_control_execution_sha": expected_exec,
        "padataset_execution_sha": expected_pad,
        "reviewed_runtime_sha": expected_runtime,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("expected_exec_sha")
    parser.add_argument("expected_pad_sha")
    parser.add_argument("expected_runtime_sha")
    args = parser.parse_args()
    result = validate_bindings(
        args.root,
        args.expected_exec_sha,
        args.expected_pad_sha,
        args.expected_runtime_sha,
    )
    print("DURABLE_TASK_BINDINGS=PASS")
    print("REVIEWED_RUNTIME_BINDING=PASS")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
