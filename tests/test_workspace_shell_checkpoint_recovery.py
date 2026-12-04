import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "workspace-shell"
TASK = ROOT / "tasks" / "active" / "workspace-shell-task-checkpoint-recovery-v1.json"
HANDOFF = TASK.with_suffix(".md")


def test_checkpoint_mismatch_recovery_contract_is_fail_closed_and_self_describing():
    core = (PLUGIN / "src" / "core.js").read_text(encoding="utf-8")
    node_tests = (PLUGIN / "test" / "core.test.js").read_text(encoding="utf-8")

    assert 'if (expectedSha !== boundSha)' in core
    assert (
        'authorized_checkpoint_sha=${boundSha}' in core
    )
    assert (
        'expected_sha differs from durable task checkpoint; '
        'authorized_checkpoint_sha=${boundSha}' in core
    )
    assert 'authorized_checkpoint_sha=${"a".repeat(40)}' in node_tests
    assert 'binding_mode' not in core
    assert 'authority_head' not in core


def test_checkpoint_recovery_task_is_valid_and_handoff_is_exactly_derived():
    data = json.loads(TASK.read_text(encoding="utf-8"))
    assert data["task_id"] == "workspace-shell-task-checkpoint-recovery-v1"
    assert data["status"] == "COMPLETE"
    assert data["current_stage"] == "merge_deploy_and_accept"
    assert data["repositories"][0]["name"] == "workspace-control"
    assert data["repositories"][0]["remote"]["checkpoint_sha"] == (
        "2eeeeb97b1fb6c8fab2b962feef5d4c41a4c5003"
    )
    assert data["remaining_work"] == []
    assert data["blockers"] == []
    assert any(
        item["check"] == "All task acceptance criteria"
        and item["result"] == "PASS"
        for item in data["validation"]
    )
    assert any(
        cp["id"] == "live-recovery-acceptance"
        and cp["identity"] == "job-0f0d48c3-3ea6-4520-8da5-0dbfd54ee066"
        for cp in data["checkpoints"]
    )

    validate = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "workspace_control.py"),
            "task-validate",
            "--file",
            str(TASK),
            "--json",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=20,
    )
    assert validate.returncode == 0, validate.stdout + validate.stderr

    with tempfile.TemporaryDirectory() as td:
        rendered = Path(td) / "handoff.md"
        render = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "workspace_control.py"),
                "task-render",
                "--file",
                str(TASK),
                "--output",
                str(rendered),
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
        )
        assert render.returncode == 0, render.stdout + render.stderr
        assert HANDOFF.read_bytes() == rendered.read_bytes()
