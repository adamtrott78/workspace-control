#!/usr/bin/env python3
"""Install and attest the Lambda CI v3 substrate without activation authority.

The APPLY_INACTIVE transaction is deliberately narrower than migration/cutover:
it may create v3 Unix identities, directories, immutable binaries, compiled
policy projections, and systemd definitions. It never starts/enables/restarts a
v3 class controller, never edits a workflow, never touches a v2 unit/scale set,
and never clears containment.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile
from typing import Any

import lambda_ci_policy_compiler as compiler
import lambda_ci_v3_control_planes as planes


ROOT = pathlib.Path(__file__).resolve().parents[1]
MIGRATION_PATH = pathlib.Path("architecture/lambda-ci-v3-migration-plan.v1.json")
OVERLAY_PATH = pathlib.Path("architecture/lambda-ci-deployment-overlay.v1.json")
V3_CONFIG_ROOT = pathlib.Path("/etc/workspace-ci/v3")
V3_CONTROLLER_BINARY = pathlib.Path(
    "/opt/workspace-ci/v3/controller/lambda-ci-controller-v3"
)
V3_PROVISIONER_ROOT = pathlib.Path("/opt/workspace-ci/v3/provisioner")
V3_RECONCILER_ROOT = pathlib.Path("/opt/workspace-ci/v3/reconciler")
V3_CACHE_ROOT = pathlib.Path("/opt/workspace-ci/v3/cache-manager")
V3_CANARY_ROOT = pathlib.Path("/opt/workspace-ci/v3/canary")
V3_PAYLOAD_ROOT = pathlib.Path("/opt/workspace-ci/v3/payload")
V3_STATE_ROOT = pathlib.Path("/var/lib/workspace-ci/v3/controller/state")
V3_CREDENTIAL_ROOT = pathlib.Path("/var/lib/workspace-ci/v3/credentials")
V3_SOCKET_GROUP = "workspace-ci-v3-provisioner"
V3_RUNTIME_STATE_ROOT = pathlib.Path("/var/lib/workspace-ci/v3")
CONTROLLER_REFRESH_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT / "controller-refresh" / "active.json"
)
ROOT_ACTIVATION_HELPER = V3_RECONCILER_ROOT / "lambda_ci_v3_root_activation.py"
ROOT_ACTIVATION_HELPER_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT / "root-reactivation-helper" / "active.json"
)
RECONCILER_SCRIPT = V3_RECONCILER_ROOT / "lambda_ci_v3_reconciler.py"
RECONCILER_OVERRIDE_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT / "reconciler-refresh" / "active.json"
)
V3_RUNTIME_SCRIPT = V3_PROVISIONER_ROOT / "lambda_ci_runtime.py"
RUNTIME_OVERRIDE_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT / "runtime-refresh" / "active.json"
)
PRODUCTION_CUTOVER_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT / "production-cutover" / "active.json"
)
PRODUCTION_ACCEPTED_CLASS_IDS = (
    "workspace-control-control-small-v1",
    "padataset-cpu-public-v1",
    "padataset-gpu-single-public-v1",
)
PRODUCTION_OVERRIDE_DESTINATIONS = {
    str(V3_CONFIG_ROOT / "deployment-overlay.json"),
    *{
        str(V3_CONFIG_ROOT / "controllers" / f"{class_id}.json")
        for class_id in PRODUCTION_ACCEPTED_CLASS_IDS
    },
}
PRODUCTION_ROUTE_KEYS = {
    "workspace-control:control-validation",
    "padataset:cpu-ci",
    "padataset:gpu-ci",
}

WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "workspace-control"
    / "codex-bootstrap-route"
    / "active.json"
)
WORKSPACE_CONTROL_CODEX_TARGET_CLASS = "workspace-control-control-small-v1"
WORKSPACE_CONTROL_CODEX_TARGET_ROUTE = "workspace-control:codex-bootstrap"
WORKSPACE_CONTROL_CODEX_TARGET_SCALE_SET = "lambda-workspace-control-control-small"
WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH = (
    ".github/workflows/lambda-ci-workspace-control-codex-bootstrap.yml"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_INITIAL_BLOB = (
    "520da69cfb9b28c81fb1121a16c12d3715892cc7"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_BLOB = (
    "b17526353acb531010fce019337f7b3080ba235b"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2_BLOB = (
    "683d2aa85ec455f853ef2a99dd07d8fe5242cc65"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3_BLOB = (
    "59c93edc9fcc498e2ca2d89f6bce6bf0aac104fc"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4_BLOB = (
    "5946d3c9b9f703dde61b3dd08cb21ff2e6b1feaf"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_BLOB = (
    "62b6f8f5b100d6bcabe656feffd447a2917c61ce"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_BLOB = (
    "561ac3909329a2d2e501ac7f629413d75605ba17"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_BLOB = (
    "62b6f8f5b100d6bcabe656feffd447a2917c61ce"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "workspace-control"
    / "codex-bootstrap-route"
    / "workflow-refresh"
    / "active.json"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "workspace-control"
    / "codex-bootstrap-route"
    / "workflow-refresh-v2"
    / "active.json"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "workspace-control"
    / "codex-bootstrap-route"
    / "workflow-refresh-v3"
    / "active.json"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "workspace-control"
    / "codex-bootstrap-route"
    / "workflow-refresh-v4"
    / "active.json"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "workspace-control"
    / "codex-bootstrap-route"
    / "workflow-refresh-v5"
    / "active.json"
)
WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "workspace-control"
    / "codex-bootstrap-route"
    / "workflow-refresh-v6"
    / "active.json"
)
WORKSPACE_CONTROL_VALIDATION_WORKFLOW_PATH = (
    ".github/workflows/lambda-ci-workspace-control-validation.yml"
)
WORKSPACE_CONTROL_VALIDATION_WORKFLOW_INITIAL_BLOB = (
    "7e361db3a8ead667c047e9dc3fe12908c10eb96a"
)
WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB = (
    "ec04237b005491945fc06fe5afb051e12bcd425e"
)
WORKSPACE_CONTROL_CODEX_CONTROLLER_DESTINATION = str(
    V3_CONFIG_ROOT
    / "controllers"
    / f"{WORKSPACE_CONTROL_CODEX_TARGET_CLASS}.json"
)
WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION = str(
    V3_CONFIG_ROOT / "deployment-overlay.json"
)

PADATASET_SCIENTIFIC_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT / "padataset-scientific" / "active.json"
)
PADATASET_SCIENTIFIC_TARGET_CLASS = "padataset-scientific-single-gpu-v1"
PADATASET_SCIENTIFIC_TARGET_ROUTE = "padataset:scientific-single-gpu"
PADATASET_SCIENTIFIC_TARGET_SCALE_SET = "lambda-padataset-scientific-single-gpu"
PADATASET_SCIENTIFIC_WORKFLOW_PATH = ".github/workflows/lambda-ci-scientific.yml"
PADATASET_SCIENTIFIC_WORKFLOW_BLOB = "e70412f3ccdc70826f56f7ba0255518f1f95224f"
PADATASET_SCIENTIFIC_RUNTIME_MANIFEST = (
    "57b0cd8d0f3d2c5f353891237ad52d118458a4cff1f9b403321754ae4fcbe579"
)
PADATASET_SCIENTIFIC_RUNTIME_TREE = (
    "6922847a7ea87c318a36e1fd2cd3af5283e768ff06de90c4cb2558ea0d48cdaa"
)
PADATASET_SCIENTIFIC_BASE_PYTHON_SHA = (
    "1217953cf9b9b0bb25fb75f60fe2c59d91a578ab194f7f3f5956e1aec6814e74"
)
PADATASET_SCIENTIFIC_DATA_PROFILE = "ota_core_high_run01_len16384_v1"
PADATASET_SCIENTIFIC_DATA_DIGEST = (
    "a76730a886909f9896e7cb7e9d1aede3d2301240f9ce08a4080e24d637406bf5"
)

PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_BLOB = (
    "4cf390ec334b0569dbfc2399ff86c2d892f97586"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_PAD_MAIN = (
    "a7e3eb3718820f6fa3183ebc6b8990da2b49f61f"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "workflow-refresh"
    / "active.json"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_BLOB = (
    "bca2eabe3afe70ec3115391e5a6c24daefd1498b"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_PAD_MAIN = (
    "34e150ae4fe349889a054aa2c12d33393cf64f66"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "workflow-refresh-v2"
    / "active.json"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_BLOB = (
    "ea5d844c494013eb2322686d7345b5a1b15443c4"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_PAD_MAIN = (
    "51073327c688d243961a0caabbb5358cc065ced1"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "workflow-refresh-v3"
    / "active.json"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4_BLOB = (
    "39190413abbd801bd6d25c2166ac36a7a69968fb"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4_PAD_MAIN = (
    "7cfe0ab61cc16785f4d267273b48a63361c595dd"
)
PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "workflow-refresh-v4"
    / "active.json"
)
PADATASET_SCIENTIFIC_OVERRIDE_DESTINATIONS = {
    str(V3_CONFIG_ROOT / "root-policy.json"),
    str(V3_CONFIG_ROOT / "executor-actions.json"),
    str(V3_CONFIG_ROOT / "compatibility-matrix.json"),
    str(V3_CONFIG_ROOT / "deployment-overlay.json"),
    "/etc/sysusers.d/workspace-ci-v3.conf",
    "/etc/tmpfiles.d/workspace-ci-v3.conf",
}
PADATASET_SCIENTIFIC_ADDITION_DESTINATIONS = {
    str(
        V3_CONFIG_ROOT
        / "controllers"
        / f"{PADATASET_SCIENTIFIC_TARGET_CLASS}.json"
    ),
    str(
        pathlib.Path("/etc/systemd/system")
        / f"workspace-ci-v3-controller@{PADATASET_SCIENTIFIC_TARGET_CLASS}.service.d"
        / "identity.conf"
    ),
}

PADATASET_SCIENTIFIC_DUAL_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT / "padataset-scientific" / "dual-lane" / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS = "padataset-scientific-single-gpu-2-v1"
PADATASET_SCIENTIFIC_DUAL_TARGET_ROUTE = "padataset:scientific-single-gpu-2"
PADATASET_SCIENTIFIC_DUAL_TARGET_SCALE_SET = "lambda-padataset-scientific-single-gpu-2"
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH = ".github/workflows/lambda-ci-scientific-2.yml"
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_BLOB = "6280a6e7b2ad8cc379277fa320e8839a94f360ec"
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_BLOB = (
    "5f29137d9636ed170d3735d0f273220e7cf6f377"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_PAD_MAIN = (
    "4674d1b07d7d7bb7ee3cbe4ab8a709d536486c13"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_BLOB = (
    "8da00f39284745cf6c9032620d63574052cd6d61"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_PAD_MAIN = (
    "9889a981e34de81e58f3263630f0cba54a8e9e06"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v2"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_BLOB = (
    "85e8deef5240e2d6d7db34318e6b2c35947a83f3"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_PAD_MAIN = (
    "dbf167b23e6a1777a31ad5c4bccde44d26d0aad6"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v3"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_BLOB = (
    "650a529aeee51b53234a84b3afea8743cc527688"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_PAD_MAIN = (
    "6a3c17c27a401f059f9ded1287d274d766f61283"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v4"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_BLOB = (
    "ba549b4d1560b18a9e40ef531387bc1accc90d43"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_PAD_MAIN = (
    "b0cbf6c1436e18cb5b793596dd790560bd2cec08"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v5"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_BLOB = (
    "5e8abef47f7a59eab3d715836658c0e9067de187"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_PAD_MAIN = (
    "39a798fbe6201fc81b1d7feaa9d8244e8296d61d"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v6"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_BLOB = (
    "85dc8f289a972dddbb1a838d5596def6d872118b"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_PAD_MAIN = (
    "af4b221f6e6014ce2047e41d9c4e91f511d9fe84"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v7"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_BLOB = (
    "8375dd0a0733b01de38f677dee58a373d3adcb48"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_PAD_MAIN = (
    "51073327c688d243961a0caabbb5358cc065ced1"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v8"
    / "active.json"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9_BLOB = (
    "6753795041090a5331a80354f59945be006ac889"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9_PAD_MAIN = (
    "7cfe0ab61cc16785f4d267273b48a63361c595dd"
)
PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "dual-lane"
    / "workflow-refresh-v9"
    / "active.json"
)
PADATASET_SCIENTIFIC_RUNTIME_CEILING_REFRESH_ACTIVE_RECEIPT = (
    V3_RUNTIME_STATE_ROOT
    / "padataset-scientific"
    / "runtime-ceiling-refresh-v1"
    / "active.json"
)
PADATASET_SCIENTIFIC_RUNTIME_CEILING_OVERRIDE_DESTINATIONS = {
    str(V3_CONFIG_ROOT / "root-policy.json"),
    str(V3_CONFIG_ROOT / "executor-actions.json"),
    str(V3_CONFIG_ROOT / "compatibility-matrix.json"),
    str(V3_CONFIG_ROOT / "deployment-overlay.json"),
}
PADATASET_SCIENTIFIC_PREVIOUS_RUNTIME_SECONDS = 4 * 60 * 60
PADATASET_SCIENTIFIC_RUNTIME_SECONDS = 390 * 60
PADATASET_SCIENTIFIC_PREVIOUS_SYSTEMD_RUNTIME = "4h"
PADATASET_SCIENTIFIC_SYSTEMD_RUNTIME = "390min"

PADATASET_SCIENTIFIC_DUAL_GPU0 = "GPU-a333e68b-d1dc-6d25-1678-97b527bf55ea"
PADATASET_SCIENTIFIC_DUAL_GPU1 = "GPU-cfed3394-a935-63aa-9325-c4cae7b568b6"
PADATASET_SCIENTIFIC_DUAL_OVERRIDE_DESTINATIONS = set(
    PADATASET_SCIENTIFIC_OVERRIDE_DESTINATIONS
)
PADATASET_SCIENTIFIC_DUAL_ADDITION_DESTINATIONS = {
    str(
        V3_CONFIG_ROOT
        / "controllers"
        / f"{PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS}.json"
    ),
    str(
        pathlib.Path("/etc/systemd/system")
        / f"workspace-ci-v3-controller@{PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS}.service.d"
        / "identity.conf"
    ),
}

MANAGED_SYSTEMD = {
    "workspace-ci-v3-provisioner.service":
        "systemd/workspace-ci-v3-provisioner.service",
    "workspace-ci-v3-controller@.service":
        "systemd/workspace-ci-v3-controller@.service",
    "workspace-ci-v3-reconciler.service":
        "systemd/workspace-ci-v3-reconciler.service",
}


class ReconcileError(RuntimeError):
    pass


def _json(path: pathlib.Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ReconcileError(f"{path}: expected JSON object")
    return value


def _canonical(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _optional_root_receipt_is_file(path: pathlib.Path) -> bool:
    try:
        return path.is_file()
    except PermissionError:
        # Repository validation may run as an intentionally unprivileged
        # controller user on the live host. Optional root-private override
        # state must not leak into unrelated temp-manifest tests. Production
        # root verification still fails closed on the same permission fault.
        if os.geteuid() == 0:
            raise
        return False


def _load_override_receipt(path: pathlib.Path, label: str) -> dict[str, Any]:
    try:
        st = path.stat()
    except FileNotFoundError as exc:
        raise ReconcileError(f"{label} receipt missing") from exc
    if st.st_uid != os.geteuid() or st.st_gid != os.getegid():
        raise ReconcileError(f"{label} receipt ownership invalid")
    if stat.S_IMODE(st.st_mode) != 0o600:
        raise ReconcileError(f"{label} receipt metadata invalid")
    value = _json(path)
    return value


def _require_source_head(value: Any, label: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{40}", value) is None:
        raise ReconcileError(f"{label} source head invalid")
    return value


def _production_cutover_overrides(
    manifest_raw: bytes,
    manifest: dict[str, Any],
) -> dict[str, str]:
    if not PRODUCTION_CUTOVER_ACTIVE_RECEIPT.is_file():
        return {}
    active = _load_override_receipt(
        PRODUCTION_CUTOVER_ACTIVE_RECEIPT,
        "active production cutover override",
    )
    required = {
        "schema_version": 1,
        "mode": "V3_PRODUCTION_CUTOVER_OVERRIDE",
        "phase": "ACTIVE",
        "base_source_head": manifest.get("source_head"),
        "base_install_manifest_sha256": _sha256(manifest_raw),
        "root_policy_sha256": manifest.get("root_policy_sha256"),
        "accepted_runner_class_ids": list(PRODUCTION_ACCEPTED_CLASS_IDS),
        "research_gpu_containment_preserved": True,
        "non_selected_classes_inactive": True,
    }
    for key, expected in required.items():
        if active.get(key) != expected:
            raise ReconcileError(
                f"active production cutover override binding mismatch: {key}"
            )
    generation = active.get("production_generation_sha256")
    if not isinstance(generation, str) or re.fullmatch(r"[0-9a-f]{64}", generation) is None:
        raise ReconcileError("active production cutover generation invalid")
    bindings = active.get("workflow_bindings")
    if not isinstance(bindings, dict) or set(bindings) != PRODUCTION_ROUTE_KEYS:
        raise ReconcileError("active production cutover workflow bindings invalid")
    for route_key, binding in bindings.items():
        if not isinstance(binding, dict):
            raise ReconcileError(
                f"active production cutover workflow binding invalid: {route_key}"
            )
        required_binding = {
            "repository",
            "path",
            "old_blob_sha",
            "new_blob_sha",
            "target_scale_set_name",
        }
        if set(binding) != required_binding:
            raise ReconcileError(
                f"active production cutover workflow binding keys drift: {route_key}"
            )
        for field in ("old_blob_sha", "new_blob_sha"):
            value = binding.get(field)
            if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{40}", value) is None:
                raise ReconcileError(
                    f"active production cutover workflow binding {field} invalid: {route_key}"
                )
        if binding["old_blob_sha"] == binding["new_blob_sha"]:
            raise ReconcileError(
                f"active production cutover workflow binding did not change: {route_key}"
            )
        for field in ("repository", "path", "target_scale_set_name"):
            if not isinstance(binding.get(field), str) or not binding[field]:
                raise ReconcileError(
                    f"active production cutover workflow binding {field} invalid: {route_key}"
                )
    overrides = active.get("managed_artifact_overrides")
    if not isinstance(overrides, dict) or set(overrides) != PRODUCTION_OVERRIDE_DESTINATIONS:
        raise ReconcileError("active production cutover managed override set invalid")
    for destination, digest in overrides.items():
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ReconcileError(
                f"active production cutover digest invalid: {destination}"
            )
    return dict(overrides)


def _workspace_control_codex_route_override(
    manifest_raw: bytes,
    manifest: dict[str, Any],
    production_overrides: dict[str, str],
    *,
    predecessor_overlay_sha256: str,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT
    ):
        return None

    active = _load_override_receipt(
        WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT,
        "active Workspace Control Codex bootstrap route override",
    )
    previous_controller_file = production_overrides.get(
        WORKSPACE_CONTROL_CODEX_CONTROLLER_DESTINATION
    )
    if previous_controller_file is None:
        raise ReconcileError(
            "Workspace Control Codex route requires production controller predecessor"
        )
    required = {
        "schema_version": 1,
        "mode": "V3_WORKSPACE_CONTROL_CODEX_BOOTSTRAP_ROUTE_OVERRIDE",
        "phase": "ACTIVE",
        "base_source_head": manifest.get("source_head"),
        "base_install_manifest_sha256": _sha256(manifest_raw),
        "base_root_policy_sha256": manifest.get("root_policy_sha256"),
        "target_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "target_route_key": WORKSPACE_CONTROL_CODEX_TARGET_ROUTE,
        "target_scale_set_name": WORKSPACE_CONTROL_CODEX_TARGET_SCALE_SET,
        "workflow_path": WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH,
        "control_validation_workflow_path":
            WORKSPACE_CONTROL_VALIDATION_WORKFLOW_PATH,
        "control_validation_workflow_blob_sha":
            WORKSPACE_CONTROL_VALIDATION_WORKFLOW_INITIAL_BLOB,
        "previous_controller_policy_file_sha256": previous_controller_file,
        "previous_overlay_file_sha256": predecessor_overlay_sha256,
    }
    for key, expected in required.items():
        if active.get(key) != expected:
            raise ReconcileError(
                f"active Workspace Control Codex route binding mismatch: {key}"
            )
    active_workflow_blob = active.get("workflow_blob_sha")
    if active_workflow_blob not in {
        WORKSPACE_CONTROL_CODEX_WORKFLOW_INITIAL_BLOB,
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_BLOB,
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2_BLOB,
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3_BLOB,
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4_BLOB,
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_BLOB,
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_BLOB,
        WORKSPACE_CONTROL_CODEX_WORKFLOW_BLOB,
    }:
        raise ReconcileError(
            "active Workspace Control Codex route workflow blob is not an accepted lineage"
        )
    _require_source_head(
        active.get("source_head"),
        "Workspace Control Codex route override",
    )
    authorization_id = active.get("authorization_id")
    if (
        not isinstance(authorization_id, str)
        or re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            authorization_id,
        )
        is None
    ):
        raise ReconcileError(
            "Workspace Control Codex route authorization id invalid"
        )
    for key in (
        "root_policy_sha256",
        "controller_policy_sha256",
        "controller_policy_file_sha256",
        "overlay_file_sha256",
    ):
        value = active.get(key)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ReconcileError(
                f"active Workspace Control Codex route {key} invalid"
            )
    return active


def _workspace_control_codex_workflow_refresh(
    active: dict[str, Any],
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_ACTIVE_RECEIPT
    ):
        return None

    refresh = _load_override_receipt(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_ACTIVE_RECEIPT,
        "active Workspace Control Codex workflow refresh",
    )
    active_raw = WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH",
        "phase": "ACTIVE",
        "active_route_receipt_sha256": _sha256(active_raw),
        "target_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "workflow_path": WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH,
        "previous_workflow_blob_sha": active.get("workflow_blob_sha"),
        "workflow_blob_sha": WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_BLOB,
        "previous_controller_policy_sha256": active.get(
            "controller_policy_sha256"
        ),
        "previous_controller_policy_file_sha256": active.get(
            "controller_policy_file_sha256"
        ),
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh binding mismatch: {key}"
            )
    if refresh["previous_workflow_blob_sha"] == refresh["workflow_blob_sha"]:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh did not change blob"
        )
    _require_source_head(
        refresh.get("source_head"),
        "Workspace Control Codex workflow refresh",
    )
    authorization_id = refresh.get("authorization_id")
    if (
        not isinstance(authorization_id, str)
        or re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            authorization_id,
        )
        is None
    ):
        raise ReconcileError(
            "Workspace Control Codex workflow refresh authorization id invalid"
        )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh {key} invalid"
            )
    return refresh


def _workspace_control_codex_workflow_refresh_v2(
    active: dict[str, Any],
    prior: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT
    ):
        return None
    if prior is None:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v2 requires v1 predecessor"
        )

    refresh = _load_override_receipt(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT,
        "active Workspace Control Codex workflow refresh v2",
    )
    active_raw = WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT.read_bytes()
    prior_raw = WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2",
        "phase": "ACTIVE",
        "active_route_receipt_sha256": _sha256(active_raw),
        "previous_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "workflow_path": WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH,
        "previous_workflow_blob_sha": prior.get("workflow_blob_sha"),
        "workflow_blob_sha": WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2_BLOB,
        "previous_controller_policy_sha256": prior.get(
            "controller_policy_sha256"
        ),
        "previous_controller_policy_file_sha256": prior.get(
            "controller_policy_file_sha256"
        ),
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v2 binding mismatch: {key}"
            )
    if refresh["previous_workflow_blob_sha"] == refresh["workflow_blob_sha"]:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v2 did not change blob"
        )
    _require_source_head(
        refresh.get("source_head"),
        "Workspace Control Codex workflow refresh v2",
    )
    authorization_id = refresh.get("authorization_id")
    if (
        not isinstance(authorization_id, str)
        or re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            authorization_id,
        )
        is None
    ):
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v2 authorization id invalid"
        )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v2 {key} invalid"
            )
    return refresh


def _workspace_control_codex_workflow_refresh_v3(
    active: dict[str, Any],
    prior_v1: dict[str, Any] | None,
    prior_v2: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT
    ):
        return None
    if prior_v1 is None or prior_v2 is None:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v3 requires v1+v2 predecessors"
        )

    refresh = _load_override_receipt(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT,
        "active Workspace Control Codex workflow refresh v3",
    )
    active_raw = WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT.read_bytes()
    prior_raw = WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3",
        "phase": "ACTIVE",
        "active_route_receipt_sha256": _sha256(active_raw),
        "previous_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "workflow_path": WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH,
        "previous_workflow_blob_sha": prior_v2.get("workflow_blob_sha"),
        "workflow_blob_sha": WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3_BLOB,
        "previous_validation_workflow_blob_sha":
            WORKSPACE_CONTROL_VALIDATION_WORKFLOW_INITIAL_BLOB,
        "validation_workflow_blob_sha":
            WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB,
        "previous_controller_policy_sha256": prior_v2.get(
            "controller_policy_sha256"
        ),
        "previous_controller_policy_file_sha256": prior_v2.get(
            "controller_policy_file_sha256"
        ),
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v3 binding mismatch: {key}"
            )
    if refresh["previous_workflow_blob_sha"] == refresh["workflow_blob_sha"]:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v3 did not change blob"
        )
    if (
        refresh["previous_validation_workflow_blob_sha"]
        == refresh["validation_workflow_blob_sha"]
    ):
        raise ReconcileError(
            "Workspace Control validation workflow refresh v3 did not change blob"
        )
    _require_source_head(
        refresh.get("source_head"),
        "Workspace Control Codex workflow refresh v3",
    )
    authorization_id = refresh.get("authorization_id")
    if (
        not isinstance(authorization_id, str)
        or re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            authorization_id,
        )
        is None
    ):
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v3 authorization id invalid"
        )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v3 {key} invalid"
            )
    return refresh


def _workspace_control_codex_workflow_refresh_v4(
    active: dict[str, Any],
    prior_v1: dict[str, Any] | None,
    prior_v2: dict[str, Any] | None,
    prior_v3: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT
    ):
        return None
    if prior_v1 is None or prior_v2 is None or prior_v3 is None:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v4 requires v1+v2+v3 predecessors"
        )

    refresh = _load_override_receipt(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT,
        "active Workspace Control Codex workflow refresh v4",
    )
    active_raw = WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT.read_bytes()
    prior_raw = WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4",
        "phase": "ACTIVE",
        "active_route_receipt_sha256": _sha256(active_raw),
        "previous_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "workflow_path": WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH,
        "previous_workflow_blob_sha": prior_v3.get("workflow_blob_sha"),
        "workflow_blob_sha": WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4_BLOB,
        "previous_validation_workflow_blob_sha":
            prior_v3.get("validation_workflow_blob_sha"),
        "validation_workflow_blob_sha":
            WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB,
        "previous_controller_policy_sha256": prior_v3.get(
            "controller_policy_sha256"
        ),
        "previous_controller_policy_file_sha256": prior_v3.get(
            "controller_policy_file_sha256"
        ),
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v4 binding mismatch: {key}"
            )
    if refresh["previous_workflow_blob_sha"] == refresh["workflow_blob_sha"]:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v4 did not change blob"
        )
    if (
        refresh["previous_validation_workflow_blob_sha"]
        != refresh["validation_workflow_blob_sha"]
    ):
        raise ReconcileError(
            "Workspace Control validation workflow unexpectedly changed in refresh v4"
        )
    _require_source_head(
        refresh.get("source_head"),
        "Workspace Control Codex workflow refresh v4",
    )
    authorization_id = refresh.get("authorization_id")
    if (
        not isinstance(authorization_id, str)
        or re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            authorization_id,
        )
        is None
    ):
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v4 authorization id invalid"
        )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v4 {key} invalid"
            )
    return refresh


def _workspace_control_codex_workflow_refresh_v5(
    active: dict[str, Any],
    prior_v1: dict[str, Any] | None,
    prior_v2: dict[str, Any] | None,
    prior_v3: dict[str, Any] | None,
    prior_v4: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT
    ):
        return None
    if prior_v1 is None or prior_v2 is None or prior_v3 is None or prior_v4 is None:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v5 requires v1+v2+v3+v4 predecessors"
        )

    refresh = _load_override_receipt(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT,
        "active Workspace Control Codex workflow refresh v5",
    )
    active_raw = WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT.read_bytes()
    prior_raw = WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5",
        "phase": "ACTIVE",
        "active_route_receipt_sha256": _sha256(active_raw),
        "previous_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "workflow_path": WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH,
        "previous_workflow_blob_sha": prior_v4.get("workflow_blob_sha"),
        "workflow_blob_sha": WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_BLOB,
        "previous_validation_workflow_blob_sha":
            prior_v4.get("validation_workflow_blob_sha"),
        "validation_workflow_blob_sha":
            WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB,
        "previous_controller_policy_sha256": prior_v4.get(
            "controller_policy_sha256"
        ),
        "previous_controller_policy_file_sha256": prior_v4.get(
            "controller_policy_file_sha256"
        ),
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v5 binding mismatch: {key}"
            )
    if refresh["previous_workflow_blob_sha"] == refresh["workflow_blob_sha"]:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v5 did not change blob"
        )
    if (
        refresh["previous_validation_workflow_blob_sha"]
        != refresh["validation_workflow_blob_sha"]
    ):
        raise ReconcileError(
            "Workspace Control validation workflow unexpectedly changed in refresh v5"
        )
    _require_source_head(
        refresh.get("source_head"),
        "Workspace Control Codex workflow refresh v5",
    )
    authorization_id = refresh.get("authorization_id")
    if (
        not isinstance(authorization_id, str)
        or re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            authorization_id,
        )
        is None
    ):
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v5 authorization id invalid"
        )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v5 {key} invalid"
            )
    return refresh


def _workspace_control_codex_workflow_refresh_v6(
    active: dict[str, Any],
    prior_v1: dict[str, Any] | None,
    prior_v2: dict[str, Any] | None,
    prior_v3: dict[str, Any] | None,
    prior_v4: dict[str, Any] | None,
    prior_v5: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT
    ):
        return None
    if (
        prior_v1 is None
        or prior_v2 is None
        or prior_v3 is None
        or prior_v4 is None
        or prior_v5 is None
    ):
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v6 requires "
            "v1+v2+v3+v4+v5 predecessors"
        )

    refresh = _load_override_receipt(
        WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT,
        "active Workspace Control Codex workflow refresh v6",
    )
    active_raw = WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT.read_bytes()
    prior_raw = WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6",
        "phase": "ACTIVE",
        "active_route_receipt_sha256": _sha256(active_raw),
        "previous_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "workflow_path": WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH,
        "previous_workflow_blob_sha": prior_v5.get("workflow_blob_sha"),
        "workflow_blob_sha": WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6_BLOB,
        "previous_validation_workflow_blob_sha":
            prior_v5.get("validation_workflow_blob_sha"),
        "validation_workflow_blob_sha":
            WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB,
        "previous_controller_policy_sha256": prior_v5.get(
            "controller_policy_sha256"
        ),
        "previous_controller_policy_file_sha256": prior_v5.get(
            "controller_policy_file_sha256"
        ),
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v6 binding mismatch: {key}"
            )
    if refresh["previous_workflow_blob_sha"] == refresh["workflow_blob_sha"]:
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v6 did not change blob"
        )
    if (
        refresh["previous_validation_workflow_blob_sha"]
        != refresh["validation_workflow_blob_sha"]
    ):
        raise ReconcileError(
            "Workspace Control validation workflow unexpectedly changed in refresh v6"
        )
    _require_source_head(
        refresh.get("source_head"),
        "Workspace Control Codex workflow refresh v6",
    )
    authorization_id = refresh.get("authorization_id")
    if (
        not isinstance(authorization_id, str)
        or re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            authorization_id,
        )
        is None
    ):
        raise ReconcileError(
            "Workspace Control Codex workflow refresh v6 authorization id invalid"
        )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ReconcileError(
                f"Workspace Control Codex workflow refresh v6 {key} invalid"
            )
    return refresh


def _workspace_control_codex_expected_validation_blob(
    effective: dict[str, Any],
) -> str:
    mode = effective.get("mode")
    if mode in {
        "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V3",
        "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V4",
        "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V5",
        "V3_WORKSPACE_CONTROL_CODEX_WORKFLOW_REFRESH_V6",
    }:
        return WORKSPACE_CONTROL_VALIDATION_WORKFLOW_BLOB
    return WORKSPACE_CONTROL_VALIDATION_WORKFLOW_INITIAL_BLOB


def _verify_workspace_control_codex_route_effective_state(
    active: dict[str, Any],
    refresh: dict[str, Any] | None = None,
) -> None:
    effective = refresh if refresh is not None else active
    root_policy = _json(V3_CONFIG_ROOT / "root-policy.json")
    if root_policy.get("root_policy_sha256") != active["root_policy_sha256"]:
        raise ReconcileError(
            "Workspace Control Codex route root-policy digest mismatch"
        )
    host = root_policy.get("host_resource_policy")
    if not isinstance(host, dict):
        raise ReconcileError(
            "Workspace Control Codex route host resource policy missing"
        )
    if host.get("migration_mode", {}).get("host_max_active_runners") != 3:
        raise ReconcileError(
            "Workspace Control Codex route host concurrency ceiling mismatch"
        )
    limits = host.get("project_limits")
    if not isinstance(limits, dict):
        raise ReconcileError(
            "Workspace Control Codex route project limits missing"
        )
    if limits.get("workspace-control", {}).get("max_active_runners") != 1:
        raise ReconcileError(
            "Workspace Control Codex route project concurrency widened"
        )
    if limits.get("padataset", {}).get("max_active_runners") != 2:
        raise ReconcileError(
            "Workspace Control Codex route PADataset capacity drift"
        )
    reserved = host.get("reservation_policy", {}).get(
        "reserved_project_slots"
    )
    if reserved != {"workspace-control": 1}:
        raise ReconcileError(
            "Workspace Control Codex route reservation drift"
        )

    classes = root_policy.get("runner_classes")
    if not isinstance(classes, dict):
        raise ReconcileError(
            "Workspace Control Codex route runner classes missing"
        )
    target = classes.get(WORKSPACE_CONTROL_CODEX_TARGET_CLASS)
    if not isinstance(target, dict):
        raise ReconcileError(
            "Workspace Control Codex route target class missing"
        )
    exact = {
        "runner_class_id": WORKSPACE_CONTROL_CODEX_TARGET_CLASS,
        "project_id": "workspace-control",
        "repository": "adamtrott78/workspace-control",
        "scale_set_name": WORKSPACE_CONTROL_CODEX_TARGET_SCALE_SET,
        "execution_contract_id": "control-small-ci-v1",
        "max_runners": 1,
        "project_max_active_runners": 1,
    }
    for key, expected in exact.items():
        if target.get(key) != expected:
            raise ReconcileError(
                f"Workspace Control Codex route target binding drift: {key}"
            )
    if target.get("exclusive_resource_claims") != []:
        raise ReconcileError(
            "Workspace Control Codex route unexpectedly gained resources"
        )

    controller_path = pathlib.Path(
        WORKSPACE_CONTROL_CODEX_CONTROLLER_DESTINATION
    )
    controller_raw = controller_path.read_bytes()
    if (
        _sha256(controller_raw)
        != effective["controller_policy_file_sha256"]
    ):
        raise ReconcileError(
            "Workspace Control Codex route controller file digest mismatch"
        )
    controller = json.loads(controller_raw)
    if (
        controller.get("controller_policy_sha256")
        != effective["controller_policy_sha256"]
    ):
        raise ReconcileError(
            "Workspace Control Codex route controller policy digest mismatch"
        )
    if controller.get("runner_class_id") != WORKSPACE_CONTROL_CODEX_TARGET_CLASS:
        raise ReconcileError(
            "Workspace Control Codex route controller class mismatch"
        )
    workflows = controller.get("trusted_workflows")
    if not isinstance(workflows, list) or len(workflows) != 2:
        raise ReconcileError(
            "Workspace Control Codex route workflow set invalid"
        )
    by_route = {
        row.get("route_id"): row
        for row in workflows
        if isinstance(row, dict)
    }
    if set(by_route) != {"control-validation", "codex-bootstrap"}:
        raise ReconcileError(
            "Workspace Control Codex route workflow identities drift"
        )
    validation = by_route["control-validation"]
    codex = by_route["codex-bootstrap"]
    expected_validation_blob = _workspace_control_codex_expected_validation_blob(
        effective
    )
    if (
        validation.get("path") != WORKSPACE_CONTROL_VALIDATION_WORKFLOW_PATH
        or validation.get("blob_sha") != expected_validation_blob
    ):
        raise ReconcileError(
            "Workspace Control validation workflow predecessor drift"
        )
    if (
        codex.get("path") != WORKSPACE_CONTROL_CODEX_WORKFLOW_PATH
        or codex.get("blob_sha") != effective["workflow_blob_sha"]
    ):
        raise ReconcileError(
            "Workspace Control Codex bootstrap workflow binding drift"
        )

    overlay_path = pathlib.Path(WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION)
    overlay_raw = overlay_path.read_bytes()
    if _sha256(overlay_raw) != active["overlay_file_sha256"]:
        raise ReconcileError(
            "Workspace Control Codex route overlay digest mismatch"
        )
    overlay = json.loads(overlay_raw)
    target_state = overlay.get("classes", {}).get(
        WORKSPACE_CONTROL_CODEX_TARGET_CLASS
    )
    if not isinstance(target_state, dict):
        raise ReconcileError(
            "Workspace Control Codex route overlay class missing"
        )
    if target_state.get("controller_state") != "ACTIVE":
        raise ReconcileError(
            "Workspace Control Codex route target controller not active"
        )
    routes = overlay.get("routes")
    if not isinstance(routes, dict):
        raise ReconcileError(
            "Workspace Control Codex route overlay routes missing"
        )
    if (
        routes.get("workspace-control:control-validation", {}).get(
            "admission_state"
        )
        != "ENABLED"
    ):
        raise ReconcileError(
            "Workspace Control validation route regressed"
        )
    if (
        routes.get(WORKSPACE_CONTROL_CODEX_TARGET_ROUTE, {}).get(
            "admission_state"
        )
        != "ENABLED"
    ):
        raise ReconcileError(
            "Workspace Control Codex bootstrap route not enabled"
        )


def _padataset_scientific_additive_override(
    manifest_raw: bytes,
    manifest: dict[str, Any],
    production_overrides: dict[str, str],
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(PADATASET_SCIENTIFIC_ACTIVE_RECEIPT):
        return None

    active = _load_override_receipt(
        PADATASET_SCIENTIFIC_ACTIVE_RECEIPT,
        "active PADataset scientific additive override",
    )
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_ADDITIVE_OVERRIDE",
        "base_source_head": manifest.get("source_head"),
        "base_install_manifest_sha256": _sha256(manifest_raw),
        "base_root_policy_sha256": manifest.get("root_policy_sha256"),
        "target_class_id": PADATASET_SCIENTIFIC_TARGET_CLASS,
        "target_route_key": PADATASET_SCIENTIFIC_TARGET_ROUTE,
        "target_scale_set_name": PADATASET_SCIENTIFIC_TARGET_SCALE_SET,
        "trusted_workflow_blob_sha": PADATASET_SCIENTIFIC_WORKFLOW_BLOB,
        "runtime_manifest_identity_sha256": PADATASET_SCIENTIFIC_RUNTIME_MANIFEST,
        "runtime_tree_digest_sha256": PADATASET_SCIENTIFIC_RUNTIME_TREE,
        "base_python_sha256": PADATASET_SCIENTIFIC_BASE_PYTHON_SHA,
        "scientific_data_profile_id": PADATASET_SCIENTIFIC_DATA_PROFILE,
        "scientific_data_tree_digest_sha256": PADATASET_SCIENTIFIC_DATA_DIGEST,
        "prior_production_overrides": production_overrides,
    }
    for key, expected in required.items():
        if active.get(key) != expected:
            raise ReconcileError(
                f"active PADataset scientific additive override binding mismatch: {key}"
            )

    if active.get("phase") not in {"INSTALLED_INACTIVE", "ACTIVE"}:
        raise ReconcileError("active PADataset scientific additive phase invalid")
    source_head = active.get("source_head")
    if not isinstance(source_head, str) or re.fullmatch(r"[0-9a-f]{40}", source_head) is None:
        raise ReconcileError("active PADataset scientific additive source head invalid")
    for key in (
        "catalog_generation_sha256",
        "root_policy_sha256",
        "target_controller_policy_sha256",
        "installed_inactive_overlay_sha256",
    ):
        value = active.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"active PADataset scientific additive {key} invalid"
            )

    preserved = active.get("preserved_root_envelope_sha256")
    if not isinstance(preserved, dict) or not preserved:
        raise ReconcileError(
            "active PADataset scientific additive preserved root envelopes missing"
        )
    if PADATASET_SCIENTIFIC_TARGET_CLASS in preserved:
        raise ReconcileError(
            "active PADataset scientific additive target appears in preserved classes"
        )
    for class_id, digest in preserved.items():
        if (
            not isinstance(class_id, str)
            or not class_id
            or not isinstance(digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", digest) is None
        ):
            raise ReconcileError(
                "active PADataset scientific additive preserved root envelope invalid"
            )

    entries = manifest.get("entries")
    if not isinstance(entries, list):
        raise ReconcileError("installed manifest entries missing")
    base_entries = {
        str(entry.get("destination")): entry
        for entry in entries
        if isinstance(entry, dict) and isinstance(entry.get("destination"), str)
    }

    overrides = active.get("managed_artifact_overrides")
    if not isinstance(overrides, dict) or set(overrides) != PADATASET_SCIENTIFIC_OVERRIDE_DESTINATIONS:
        raise ReconcileError(
            "active PADataset scientific additive override destination set invalid"
        )
    for destination, binding in overrides.items():
        if not isinstance(binding, dict) or set(binding) != {
            "prior_sha256",
            "sha256",
            "mode",
        }:
            raise ReconcileError(
                f"active PADataset scientific additive override binding invalid: {destination}"
            )
        base_entry = base_entries.get(destination)
        if base_entry is None:
            raise ReconcileError(
                f"active PADataset scientific additive override is not base-managed: {destination}"
            )
        prior_expected = production_overrides.get(
            destination,
            str(base_entry.get("sha256", "")),
        )
        if binding.get("prior_sha256") != prior_expected:
            raise ReconcileError(
                f"active PADataset scientific additive prior digest mismatch: {destination}"
            )
        if binding.get("mode") != str(base_entry.get("mode")):
            raise ReconcileError(
                f"active PADataset scientific additive mode mismatch: {destination}"
            )
        digest = binding.get("sha256")
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ReconcileError(
                f"active PADataset scientific additive digest invalid: {destination}"
            )

    additions = active.get("managed_artifact_additions")
    if not isinstance(additions, dict) or set(additions) != PADATASET_SCIENTIFIC_ADDITION_DESTINATIONS:
        raise ReconcileError(
            "active PADataset scientific additive addition destination set invalid"
        )
    for destination, binding in additions.items():
        if not isinstance(binding, dict) or set(binding) != {"sha256", "mode"}:
            raise ReconcileError(
                f"active PADataset scientific additive addition binding invalid: {destination}"
            )
        if destination in base_entries:
            raise ReconcileError(
                f"active PADataset scientific additive addition is already base-managed: {destination}"
            )
        digest = binding.get("sha256")
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ReconcileError(
                f"active PADataset scientific additive addition digest invalid: {destination}"
            )
        if binding.get("mode") != "0644":
            raise ReconcileError(
                f"active PADataset scientific additive addition mode invalid: {destination}"
            )
    return active


def _padataset_scientific_workflow_refresh(
    scientific_active: dict[str, Any],
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_ACTIVE_RECEIPT
    ):
        return None

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_ACTIVE_RECEIPT,
        "active PADataset scientific workflow refresh",
    )
    scientific_raw = PADATASET_SCIENTIFIC_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_WORKFLOW_REFRESH",
        "phase": "ACTIVE",
        "scientific_active_receipt_sha256": _sha256(scientific_raw),
        "target_class_id": PADATASET_SCIENTIFIC_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_WORKFLOW_PATH,
        "previous_workflow_blob_sha": PADATASET_SCIENTIFIC_WORKFLOW_BLOB,
        "workflow_blob_sha": PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_BLOB,
        "padataset_main_sha": PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_PAD_MAIN,
        "previous_controller_policy_sha256":
            scientific_active["target_controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset scientific workflow refresh binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset scientific workflow refresh",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset scientific workflow refresh {key} invalid"
            )
    return refresh


def _padataset_scientific_workflow_refresh_v2(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset scientific workflow refresh v2 requires v1 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT,
        "active PADataset scientific workflow refresh v2",
    )
    prior_raw = PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset scientific workflow refresh v2 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset scientific workflow refresh v2",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset scientific workflow refresh v2 {key} invalid"
            )
    return refresh



def _padataset_scientific_workflow_refresh_v3(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset scientific workflow refresh v3 requires v2 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT,
        "active PADataset scientific workflow refresh v3",
    )
    prior_raw = PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V2_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset scientific workflow refresh v3 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset scientific workflow refresh v3",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset scientific workflow refresh v3 {key} invalid"
            )
    return refresh

def _padataset_scientific_workflow_refresh_v4(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset scientific workflow refresh v4 requires v3 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT,
        "active PADataset scientific workflow refresh v4",
    )
    prior_raw = PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V4_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset scientific workflow refresh v4 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset scientific workflow refresh v4",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset scientific workflow refresh v4 {key} invalid"
            )
    return refresh


def _padataset_scientific_dual_lane_override(
    scientific_active: dict[str, Any],
    workflow_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(PADATASET_SCIENTIFIC_DUAL_ACTIVE_RECEIPT):
        return None

    active = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_ACTIVE_RECEIPT,
        "active PADataset scientific dual-lane override",
    )
    predecessor_workflow_sha = (
        _sha256(PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_ACTIVE_RECEIPT.read_bytes())
        if workflow_refresh is not None
        else None
    )
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_LANE_OVERRIDE",
        "scientific_active_receipt_sha256":
            _sha256(PADATASET_SCIENTIFIC_ACTIVE_RECEIPT.read_bytes()),
        "scientific_workflow_refresh_receipt_sha256": predecessor_workflow_sha,
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "target_route_key": PADATASET_SCIENTIFIC_DUAL_TARGET_ROUTE,
        "target_scale_set_name": PADATASET_SCIENTIFIC_DUAL_TARGET_SCALE_SET,
        "trusted_workflow_blob_sha": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_BLOB,
        "previous_root_policy_sha256": scientific_active["root_policy_sha256"],
        "gpu0_uuid": PADATASET_SCIENTIFIC_DUAL_GPU0,
        "gpu1_uuid": PADATASET_SCIENTIFIC_DUAL_GPU1,
        "runtime_manifest_identity_sha256": PADATASET_SCIENTIFIC_RUNTIME_MANIFEST,
        "runtime_tree_digest_sha256": PADATASET_SCIENTIFIC_RUNTIME_TREE,
        "scientific_data_profile_id": PADATASET_SCIENTIFIC_DATA_PROFILE,
        "scientific_data_tree_digest_sha256": PADATASET_SCIENTIFIC_DATA_DIGEST,
    }
    for key, expected in required.items():
        if active.get(key) != expected:
            raise ReconcileError(
                f"active PADataset scientific dual-lane binding mismatch: {key}"
            )
    if active.get("phase") not in {"INSTALLED_INACTIVE", "ACTIVE"}:
        raise ReconcileError("active PADataset scientific dual-lane phase invalid")
    _require_source_head(
        active.get("source_head"),
        "PADataset scientific dual-lane override",
    )
    for key in (
        "catalog_generation_sha256",
        "previous_root_policy_sha256",
        "root_policy_sha256",
        "target_controller_policy_sha256",
        "installed_inactive_overlay_sha256",
    ):
        value = active.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"active PADataset scientific dual-lane {key} invalid"
            )

    previous = active.get("previous_root_envelope_sha256")
    current = active.get("root_envelope_sha256")
    if not isinstance(previous, dict) or not isinstance(current, dict):
        raise ReconcileError("dual-lane root envelope maps missing")
    if PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS in previous:
        raise ReconcileError("dual-lane target appears in previous class map")
    if set(current) != set(previous) | {PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS}:
        raise ReconcileError("dual-lane class envelope set is not exact +1")
    for mapping in (previous, current):
        for class_id, digest in mapping.items():
            if (
                not isinstance(class_id, str)
                or not isinstance(digest, str)
                or re.fullmatch(r"[0-9a-f]{64}", digest) is None
            ):
                raise ReconcileError("dual-lane root envelope binding invalid")

    overrides = active.get("managed_artifact_overrides")
    if (
        not isinstance(overrides, dict)
        or set(overrides) != PADATASET_SCIENTIFIC_DUAL_OVERRIDE_DESTINATIONS
    ):
        raise ReconcileError("dual-lane override destination set invalid")
    predecessor = scientific_active["managed_artifact_overrides"]
    for destination, binding in overrides.items():
        if not isinstance(binding, dict) or set(binding) != {
            "prior_sha256", "sha256", "mode"
        }:
            raise ReconcileError(
                f"dual-lane override binding invalid: {destination}"
            )
        if binding.get("prior_sha256") != predecessor[destination]["sha256"]:
            raise ReconcileError(
                f"dual-lane prior digest mismatch: {destination}"
            )
        if binding.get("mode") != predecessor[destination]["mode"]:
            raise ReconcileError(
                f"dual-lane override mode mismatch: {destination}"
            )
        if re.fullmatch(r"[0-9a-f]{64}", str(binding.get("sha256", ""))) is None:
            raise ReconcileError(
                f"dual-lane override digest invalid: {destination}"
            )

    additions = active.get("managed_artifact_additions")
    if (
        not isinstance(additions, dict)
        or set(additions) != PADATASET_SCIENTIFIC_DUAL_ADDITION_DESTINATIONS
    ):
        raise ReconcileError("dual-lane addition destination set invalid")
    for destination, binding in additions.items():
        if not isinstance(binding, dict) or set(binding) != {"sha256", "mode"}:
            raise ReconcileError(
                f"dual-lane addition binding invalid: {destination}"
            )
        if binding.get("mode") != "0644":
            raise ReconcileError(
                f"dual-lane addition mode invalid: {destination}"
            )
        if re.fullmatch(r"[0-9a-f]{64}", str(binding.get("sha256", ""))) is None:
            raise ReconcileError(
                f"dual-lane addition digest invalid: {destination}"
            )
    return active


def _padataset_scientific_dual_lane_workflow_refresh(
    dual_active: dict[str, Any],
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_ACTIVE_RECEIPT
    ):
        return None

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh",
    )
    dual_raw = PADATASET_SCIENTIFIC_DUAL_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH",
        "phase": "ACTIVE",
        "dual_active_receipt_sha256": _sha256(dual_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_BLOB,
        "workflow_blob_sha": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_BLOB,
        "padataset_main_sha": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_PAD_MAIN,
        "previous_controller_policy_sha256":
            dual_active["target_controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh {key} invalid"
            )
    return refresh


def _padataset_scientific_dual_lane_workflow_refresh_v2(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v2 requires v1 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v2",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v2 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v2",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v2 {key} invalid"
            )
    return refresh


def _padataset_scientific_dual_lane_workflow_refresh_v3(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v3 requires v2 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v3",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V2_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v3 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v3",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v3 {key} invalid"
            )
    return refresh


def _padataset_scientific_dual_lane_workflow_refresh_v4(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v4 requires v3 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v4",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V3_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v4 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v4",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v4 {key} invalid"
            )
    return refresh


def _padataset_scientific_dual_lane_workflow_refresh_v5(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v5 requires v4 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v5",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V4_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v5 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v5",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v5 {key} invalid"
            )
    return refresh


def _padataset_scientific_dual_lane_workflow_refresh_v6(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v6 requires v5 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v6",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V5_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v6 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v6",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v6 {key} invalid"
            )
    return refresh


def _padataset_scientific_dual_lane_workflow_refresh_v7(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v7 requires v6 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v7",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V6_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v7 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v7",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v7 {key} invalid"
            )
    return refresh

def _padataset_scientific_dual_lane_workflow_refresh_v8(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v8 requires v7 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v8",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V7_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v8 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v8",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v8 {key} invalid"
            )
    return refresh



def _padataset_scientific_dual_lane_workflow_refresh_v9(
    prior_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9_ACTIVE_RECEIPT
    ):
        return None
    if prior_refresh is None:
        raise ReconcileError(
            "PADataset lane-B workflow refresh v9 requires v8 predecessor"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9_ACTIVE_RECEIPT,
        "active PADataset lane-B workflow refresh v9",
    )
    prior_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9",
        "phase": "ACTIVE",
        "prior_refresh_receipt_sha256": _sha256(prior_raw),
        "target_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "workflow_path": PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH,
        "previous_workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_BLOB,
        "workflow_blob_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9_BLOB,
        "padataset_main_sha":
            PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V9_PAD_MAIN,
        "previous_controller_policy_sha256":
            prior_refresh["controller_policy_sha256"],
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v9 binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset lane-B workflow refresh v9",
    )
    for key in (
        "controller_policy_sha256",
        "controller_policy_file_sha256",
    ):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset lane-B workflow refresh v9 {key} invalid"
            )
    return refresh




def _padataset_scientific_runtime_ceiling_refresh(
    dual_active: dict[str, Any],
    lane_a_refresh: dict[str, Any] | None,
    lane_b_refresh: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not _optional_root_receipt_is_file(
        PADATASET_SCIENTIFIC_RUNTIME_CEILING_REFRESH_ACTIVE_RECEIPT
    ):
        return None
    if lane_a_refresh is None or lane_b_refresh is None:
        raise ReconcileError(
            "PADataset scientific runtime ceiling refresh requires both timeout360 workflow refresh predecessors"
        )

    refresh = _load_override_receipt(
        PADATASET_SCIENTIFIC_RUNTIME_CEILING_REFRESH_ACTIVE_RECEIPT,
        "active PADataset scientific runtime ceiling refresh",
    )
    dual_raw = PADATASET_SCIENTIFIC_DUAL_ACTIVE_RECEIPT.read_bytes()
    lane_a_raw = PADATASET_SCIENTIFIC_WORKFLOW_REFRESH_V3_ACTIVE_RECEIPT.read_bytes()
    lane_b_raw = PADATASET_SCIENTIFIC_DUAL_WORKFLOW_REFRESH_V8_ACTIVE_RECEIPT.read_bytes()
    required = {
        "schema_version": 1,
        "mode": "V3_PADATASET_SCIENTIFIC_RUNTIME_CEILING_REFRESH",
        "phase": "ACTIVE",
        "dual_active_receipt_sha256": _sha256(dual_raw),
        "lane_a_workflow_refresh_receipt_sha256": _sha256(lane_a_raw),
        "lane_b_workflow_refresh_receipt_sha256": _sha256(lane_b_raw),
        "lane_a_class_id": PADATASET_SCIENTIFIC_TARGET_CLASS,
        "lane_b_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "previous_root_policy_sha256": dual_active["root_policy_sha256"],
        "previous_runtime_max_seconds": PADATASET_SCIENTIFIC_PREVIOUS_RUNTIME_SECONDS,
        "runtime_max_seconds": PADATASET_SCIENTIFIC_RUNTIME_SECONDS,
        "previous_systemd_runtime": PADATASET_SCIENTIFIC_PREVIOUS_SYSTEMD_RUNTIME,
        "systemd_runtime": PADATASET_SCIENTIFIC_SYSTEMD_RUNTIME,
    }
    for key, expected in required.items():
        if refresh.get(key) != expected:
            raise ReconcileError(
                f"PADataset scientific runtime ceiling refresh binding mismatch: {key}"
            )
    _require_source_head(
        refresh.get("source_head"),
        "PADataset scientific runtime ceiling refresh",
    )
    for key in ("catalog_generation_sha256", "root_policy_sha256"):
        value = refresh.get(key)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ReconcileError(
                f"PADataset scientific runtime ceiling refresh {key} invalid"
            )

    previous = refresh.get("previous_root_envelope_sha256")
    current = refresh.get("root_envelope_sha256")
    if not isinstance(previous, dict) or not isinstance(current, dict):
        raise ReconcileError("scientific runtime ceiling root envelope maps missing")
    if set(previous) != set(current):
        raise ReconcileError("scientific runtime ceiling class set drift")
    changed = {
        class_id
        for class_id in previous
        if previous[class_id] != current[class_id]
    }
    expected_changed = {
        PADATASET_SCIENTIFIC_TARGET_CLASS,
        PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
    }
    if changed != expected_changed:
        raise ReconcileError(
            "scientific runtime ceiling refresh changed unexpected root envelopes"
        )
    for mapping in (previous, current):
        for class_id, digest in mapping.items():
            if (
                not isinstance(class_id, str)
                or not isinstance(digest, str)
                or re.fullmatch(r"[0-9a-f]{64}", digest) is None
            ):
                raise ReconcileError(
                    "scientific runtime ceiling root envelope binding invalid"
                )

    overrides = refresh.get("managed_artifact_overrides")
    if (
        not isinstance(overrides, dict)
        or set(overrides)
        != PADATASET_SCIENTIFIC_RUNTIME_CEILING_OVERRIDE_DESTINATIONS
    ):
        raise ReconcileError(
            "scientific runtime ceiling override destination set invalid"
        )
    predecessor = dual_active["managed_artifact_overrides"]
    for destination, binding in overrides.items():
        if not isinstance(binding, dict) or set(binding) != {
            "prior_sha256",
            "sha256",
            "mode",
        }:
            raise ReconcileError(
                f"scientific runtime ceiling override binding invalid: {destination}"
            )
        if binding.get("prior_sha256") != predecessor[destination]["sha256"]:
            raise ReconcileError(
                f"scientific runtime ceiling prior digest mismatch: {destination}"
            )
        if binding.get("mode") != predecessor[destination]["mode"]:
            raise ReconcileError(
                f"scientific runtime ceiling override mode mismatch: {destination}"
            )
        if re.fullmatch(r"[0-9a-f]{64}", str(binding.get("sha256", ""))) is None:
            raise ReconcileError(
                f"scientific runtime ceiling override digest invalid: {destination}"
            )
    return refresh


def _verify_padataset_scientific_effective_state(
    active: dict[str, Any],
    workflow_refresh: dict[str, Any] | None = None,
) -> None:
    root_policy = _json(V3_CONFIG_ROOT / "root-policy.json")
    if root_policy.get("root_policy_sha256") != active["root_policy_sha256"]:
        raise ReconcileError("PADataset scientific expanded root-policy digest mismatch")
    if (
        root_policy.get("control_plane_generation_sha256")
        != active["catalog_generation_sha256"]
    ):
        raise ReconcileError(
            "PADataset scientific expanded catalog generation mismatch"
        )
    classes = root_policy.get("runner_classes")
    if not isinstance(classes, dict):
        raise ReconcileError("PADataset scientific expanded runner classes missing")
    preserved = active["preserved_root_envelope_sha256"]
    if set(classes) != set(preserved) | {PADATASET_SCIENTIFIC_TARGET_CLASS}:
        raise ReconcileError("PADataset scientific expanded class set drift")
    for class_id, digest in preserved.items():
        if classes[class_id].get("root_envelope_sha256") != digest:
            raise ReconcileError(
                f"PADataset scientific preserved class envelope drift: {class_id}"
            )

    target = classes[PADATASET_SCIENTIFIC_TARGET_CLASS]
    exact_target = {
        "runner_class_id": PADATASET_SCIENTIFIC_TARGET_CLASS,
        "project_id": "padataset",
        "repository": "adamtrott78/PADataset",
        "scale_set_name": PADATASET_SCIENTIFIC_TARGET_SCALE_SET,
        "runner_prefix": "lambda-padataset-scientific-single-gpu-",
        "execution_contract_id": "scientific-single-gpu-v1",
    }
    for key, expected in exact_target.items():
        if target.get(key) != expected:
            raise ReconcileError(
                f"PADataset scientific target root binding mismatch: {key}"
            )
    if target.get("controller_peer") != {"unix_user": "ci-ctl-pad-science"}:
        raise ReconcileError("PADataset scientific controller identity mismatch")

    runtime = target.get("bindings", {}).get("runtime")
    if not isinstance(runtime, dict):
        raise ReconcileError("PADataset scientific runtime binding missing")
    runtime_expected = {
        "runtime_id": "padataset-dnns-v1",
        "manifest_identity_sha256": PADATASET_SCIENTIFIC_RUNTIME_MANIFEST,
        "tree_digest_sha256": PADATASET_SCIENTIFIC_RUNTIME_TREE,
        "base_python_path": "/usr/bin/python3.12",
        "base_python_sha256": PADATASET_SCIENTIFIC_BASE_PYTHON_SHA,
    }
    for key, expected in runtime_expected.items():
        if runtime.get(key) != expected:
            raise ReconcileError(
                f"PADataset scientific runtime binding mismatch: {key}"
            )
    data = runtime.get("scientific_data")
    if not isinstance(data, dict):
        raise ReconcileError("PADataset scientific data binding missing")
    if data.get("profile_id") != PADATASET_SCIENTIFIC_DATA_PROFILE:
        raise ReconcileError("PADataset scientific data profile mismatch")
    if data.get("tree_digest_sha256") != PADATASET_SCIENTIFIC_DATA_DIGEST:
        raise ReconcileError("PADataset scientific data digest mismatch")

    controller = _json(
        V3_CONFIG_ROOT
        / "controllers"
        / f"{PADATASET_SCIENTIFIC_TARGET_CLASS}.json"
    )
    expected_controller_policy_sha256 = (
        workflow_refresh["controller_policy_sha256"]
        if workflow_refresh is not None
        else active["target_controller_policy_sha256"]
    )
    if (
        controller.get("controller_policy_sha256")
        != expected_controller_policy_sha256
    ):
        raise ReconcileError(
            "PADataset scientific target controller policy digest mismatch"
        )
    if controller.get("runner_class_id") != PADATASET_SCIENTIFIC_TARGET_CLASS:
        raise ReconcileError("PADataset scientific controller class mismatch")
    workflows = controller.get("trusted_workflows")
    if not isinstance(workflows, list) or len(workflows) != 1:
        raise ReconcileError("PADataset scientific controller workflow set invalid")
    workflow = workflows[0]
    expected_workflow_blob = (
        workflow_refresh["workflow_blob_sha"]
        if workflow_refresh is not None
        else PADATASET_SCIENTIFIC_WORKFLOW_BLOB
    )
    if (
        workflow.get("route_id") != "scientific-single-gpu"
        or workflow.get("path") != PADATASET_SCIENTIFIC_WORKFLOW_PATH
        or workflow.get("blob_sha") != expected_workflow_blob
    ):
        raise ReconcileError("PADataset scientific controller workflow binding drift")

    overlay = _json(V3_CONFIG_ROOT / "deployment-overlay.json")
    if overlay.get("catalog_generation_sha256") != active["catalog_generation_sha256"]:
        raise ReconcileError("PADataset scientific overlay generation mismatch")
    target_state = overlay.get("classes", {}).get(PADATASET_SCIENTIFIC_TARGET_CLASS)
    route_state = overlay.get("routes", {}).get(PADATASET_SCIENTIFIC_TARGET_ROUTE)
    if not isinstance(target_state, dict) or not isinstance(route_state, dict):
        raise ReconcileError("PADataset scientific overlay target missing")
    expected_controller = "ACTIVE" if active["phase"] == "ACTIVE" else "INACTIVE"
    expected_route = "ENABLED" if active["phase"] == "ACTIVE" else "DISABLED"
    if target_state.get("install_state") != "INSTALLED":
        raise ReconcileError("PADataset scientific class is not installed")
    if target_state.get("controller_state") != expected_controller:
        raise ReconcileError("PADataset scientific controller overlay state mismatch")
    if target_state.get("containment") != {"state": "CLEAR", "source": None}:
        raise ReconcileError("PADataset scientific containment state mismatch")
    if route_state.get("admission_state") != expected_route:
        raise ReconcileError("PADataset scientific route overlay state mismatch")


def _verify_padataset_scientific_dual_lane_effective_state(
    scientific_active: dict[str, Any],
    workflow_refresh: dict[str, Any] | None,
    dual_active: dict[str, Any],
    dual_workflow_refresh: dict[str, Any] | None,
) -> None:
    root_policy = _json(V3_CONFIG_ROOT / "root-policy.json")
    if root_policy.get("root_policy_sha256") != dual_active["root_policy_sha256"]:
        raise ReconcileError("PADataset dual-lane root-policy digest mismatch")
    if (
        root_policy.get("control_plane_generation_sha256")
        != dual_active["catalog_generation_sha256"]
    ):
        raise ReconcileError("PADataset dual-lane catalog generation mismatch")

    host = root_policy.get("host_resource_policy")
    if not isinstance(host, dict):
        raise ReconcileError("PADataset dual-lane host resource policy missing")
    if host.get("migration_mode", {}).get("host_max_active_runners") != 3:
        raise ReconcileError("PADataset dual-lane host concurrency ceiling mismatch")
    reserved = host.get("reservation_policy", {}).get("reserved_project_slots")
    if reserved != {"workspace-control": 1}:
        raise ReconcileError(
            "PADataset dual-lane workspace-control reservation mismatch"
        )
    limits = host.get("project_limits")
    if not isinstance(limits, dict):
        raise ReconcileError("PADataset dual-lane project limits missing")
    if limits.get("padataset", {}).get("max_active_runners") != 2:
        raise ReconcileError("PADataset dual-lane project concurrency mismatch")
    for project in ("workspace-control", "research-engine"):
        if limits.get(project, {}).get("max_active_runners") != 1:
            raise ReconcileError(
                f"PADataset dual-lane unexpectedly widened {project} concurrency"
            )

    classes = root_policy.get("runner_classes")
    if not isinstance(classes, dict):
        raise ReconcileError("PADataset dual-lane runner classes missing")
    previous = dual_active["previous_root_envelope_sha256"]
    current = dual_active["root_envelope_sha256"]
    if set(classes) != set(current):
        raise ReconcileError("PADataset dual-lane class set drift")
    for class_id, digest in current.items():
        if classes[class_id].get("root_envelope_sha256") != digest:
            raise ReconcileError(
                f"PADataset dual-lane class envelope drift: {class_id}"
            )
    for class_id in previous:
        before = previous[class_id]
        after = current[class_id]
        project = classes[class_id].get("project_id")
        if project != "padataset" and before != after:
            raise ReconcileError(
                f"PADataset dual-lane changed non-PADataset envelope: {class_id}"
            )
        if project == "padataset":
            if classes[class_id].get("project_max_active_runners") != 2:
                raise ReconcileError(
                    f"PADataset dual-lane class project cap mismatch: {class_id}"
                )

    lane_a = classes.get(PADATASET_SCIENTIFIC_TARGET_CLASS)
    lane_b = classes.get(PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS)
    if not isinstance(lane_a, dict) or not isinstance(lane_b, dict):
        raise ReconcileError("PADataset dual-lane scientific classes missing")

    exact_b = {
        "runner_class_id": PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS,
        "project_id": "padataset",
        "repository": "adamtrott78/PADataset",
        "scale_set_name": PADATASET_SCIENTIFIC_DUAL_TARGET_SCALE_SET,
        "runner_prefix": "lambda-padataset-scientific-single-gpu-2-",
        "execution_contract_id": "scientific-single-gpu-2-v1",
        "max_runners": 1,
        "project_max_active_runners": 2,
    }
    for key, expected in exact_b.items():
        if lane_b.get(key) != expected:
            raise ReconcileError(
                f"PADataset dual-lane target root binding mismatch: {key}"
            )
    if lane_b.get("controller_peer") != {"unix_user": "ci-ctl-pad-science-2"}:
        raise ReconcileError("PADataset dual-lane controller identity mismatch")

    expected_claim_a = [f"gpu:{PADATASET_SCIENTIFIC_DUAL_GPU0}"]
    expected_claim_b = [f"gpu:{PADATASET_SCIENTIFIC_DUAL_GPU1}"]
    if lane_a.get("exclusive_resource_claims") != expected_claim_a:
        raise ReconcileError("PADataset lane A GPU claim drift")
    if lane_b.get("exclusive_resource_claims") != expected_claim_b:
        raise ReconcileError("PADataset lane B GPU claim drift")
    if set(expected_claim_a) & set(expected_claim_b):
        raise ReconcileError("PADataset scientific GPU claims overlap")

    for lane, gpu, profile in (
        (lane_a, PADATASET_SCIENTIFIC_DUAL_GPU0, "gpu-scientific-single"),
        (lane_b, PADATASET_SCIENTIFIC_DUAL_GPU1, "gpu-scientific-single-2"),
    ):
        resource = lane.get("resource_class")
        contract = lane.get("execution_contract")
        if not isinstance(resource, dict) or not isinstance(contract, dict):
            raise ReconcileError("PADataset dual-lane resource contract missing")
        if resource.get("gpu_uuids") != [gpu] or resource.get("gpu_count") != 1:
            raise ReconcileError("PADataset dual-lane resource GPU binding drift")
        if resource.get("execution_profile") != profile:
            raise ReconcileError("PADataset dual-lane execution profile drift")
        if contract.get("gpu_count") != 1:
            raise ReconcileError("PADataset dual-lane contract GPU count drift")

    runtime = lane_b.get("bindings", {}).get("runtime")
    if not isinstance(runtime, dict):
        raise ReconcileError("PADataset lane B runtime binding missing")
    runtime_expected = {
        "runtime_id": "padataset-dnns-v1",
        "manifest_identity_sha256": PADATASET_SCIENTIFIC_RUNTIME_MANIFEST,
        "tree_digest_sha256": PADATASET_SCIENTIFIC_RUNTIME_TREE,
        "base_python_path": "/usr/bin/python3.12",
        "base_python_sha256": PADATASET_SCIENTIFIC_BASE_PYTHON_SHA,
    }
    for key, expected in runtime_expected.items():
        if runtime.get(key) != expected:
            raise ReconcileError(f"PADataset lane B runtime binding mismatch: {key}")
    data = runtime.get("scientific_data")
    if (
        not isinstance(data, dict)
        or data.get("profile_id") != PADATASET_SCIENTIFIC_DATA_PROFILE
        or data.get("tree_digest_sha256") != PADATASET_SCIENTIFIC_DATA_DIGEST
    ):
        raise ReconcileError("PADataset lane B scientific-data binding mismatch")

    controller_a = _json(
        V3_CONFIG_ROOT / "controllers" / f"{PADATASET_SCIENTIFIC_TARGET_CLASS}.json"
    )
    workflows_a = controller_a.get("trusted_workflows")
    expected_a_blob = (
        workflow_refresh["workflow_blob_sha"]
        if workflow_refresh is not None
        else PADATASET_SCIENTIFIC_WORKFLOW_BLOB
    )
    if (
        not isinstance(workflows_a, list)
        or len(workflows_a) != 1
        or workflows_a[0].get("blob_sha") != expected_a_blob
    ):
        raise ReconcileError("PADataset lane A workflow binding drift")

    controller_b = _json(
        V3_CONFIG_ROOT
        / "controllers"
        / f"{PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS}.json"
    )
    expected_b_policy_sha = (
        dual_workflow_refresh["controller_policy_sha256"]
        if dual_workflow_refresh is not None
        else dual_active["target_controller_policy_sha256"]
    )
    if controller_b.get("controller_policy_sha256") != expected_b_policy_sha:
        raise ReconcileError("PADataset lane B controller policy digest mismatch")
    workflows_b = controller_b.get("trusted_workflows")
    expected_b_blob = (
        dual_workflow_refresh["workflow_blob_sha"]
        if dual_workflow_refresh is not None
        else PADATASET_SCIENTIFIC_DUAL_WORKFLOW_BLOB
    )
    if (
        not isinstance(workflows_b, list)
        or len(workflows_b) != 1
        or workflows_b[0].get("route_id") != "scientific-single-gpu-2"
        or workflows_b[0].get("path") != PADATASET_SCIENTIFIC_DUAL_WORKFLOW_PATH
        or workflows_b[0].get("blob_sha") != expected_b_blob
    ):
        raise ReconcileError("PADataset lane B workflow binding drift")

    overlay = _json(V3_CONFIG_ROOT / "deployment-overlay.json")
    if overlay.get("catalog_generation_sha256") != dual_active["catalog_generation_sha256"]:
        raise ReconcileError("PADataset dual-lane overlay generation mismatch")

    lane_a_state = overlay.get("classes", {}).get(PADATASET_SCIENTIFIC_TARGET_CLASS)
    lane_a_route = overlay.get("routes", {}).get(PADATASET_SCIENTIFIC_TARGET_ROUTE)
    if (
        not isinstance(lane_a_state, dict)
        or lane_a_state.get("install_state") != "INSTALLED"
        or lane_a_state.get("controller_state") != "ACTIVE"
        or not isinstance(lane_a_route, dict)
        or lane_a_route.get("admission_state") != "ENABLED"
    ):
        raise ReconcileError("PADataset lane A active state drift")

    lane_b_state = overlay.get("classes", {}).get(PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS)
    lane_b_route = overlay.get("routes", {}).get(PADATASET_SCIENTIFIC_DUAL_TARGET_ROUTE)
    expected_controller = "ACTIVE" if dual_active["phase"] == "ACTIVE" else "INACTIVE"
    expected_route = "ENABLED" if dual_active["phase"] == "ACTIVE" else "DISABLED"
    if (
        not isinstance(lane_b_state, dict)
        or lane_b_state.get("install_state") != "INSTALLED"
        or lane_b_state.get("controller_state") != expected_controller
        or lane_b_state.get("containment") != {"state": "CLEAR", "source": None}
        or not isinstance(lane_b_route, dict)
        or lane_b_route.get("admission_state") != expected_route
    ):
        raise ReconcileError("PADataset lane B overlay state mismatch")


SYSUSER_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]{0,30}$")


def _validate_sysuser_name(name: str, *, label: str) -> str:
    if not isinstance(name, str) or not SYSUSER_NAME_RE.fullmatch(name):
        raise ReconcileError(
            f"{label} is not a portable systemd sysuser/group name: {name!r}"
        )
    return name


def _project_groups(migration: dict[str, Any]) -> dict[str, str]:
    groups = migration["controller_identity"]["project_credential_groups"]
    if set(groups) != {"workspace-control", "padataset", "research-engine"}:
        raise ReconcileError("project credential group set drifted")
    if len(set(groups.values())) != len(groups):
        raise ReconcileError("project credential groups must be unique")
    for project, group in sorted(groups.items()):
        _validate_sysuser_name(group, label=f"{project} credential group")
    return dict(groups)


def render_sysusers(
    compiled: dict[str, Any],
    migration: dict[str, Any],
) -> str:
    groups = _project_groups(migration)
    classes = compiled["root_projection"]["runner_classes"]
    users: dict[str, str] = {}
    broker_users: dict[str, tuple[str, str]] = {}
    _validate_sysuser_name(V3_SOCKET_GROUP, label="v3 provisioner socket group")
    lines = [
        "# Generated from compiled Lambda CI v3 root policy.\n",
        f"g {V3_SOCKET_GROUP} -\n",
    ]
    for group in sorted(groups.values()):
        lines.append(f"g {group} -\n")
    for class_id, policy in sorted(classes.items()):
        user = policy["controller_peer"]["unix_user"]
        project = policy["project_id"]
        _validate_sysuser_name(user, label=f"{class_id} controller user")
        if user in users:
            raise ReconcileError(
                f"controller Unix user {user} reused by {users[user]} and {class_id}"
            )
        users[user] = class_id
        home = V3_STATE_ROOT / class_id
        lines.append(
            f'u {user} - "Workspace CI v3 {class_id}" {home} /usr/sbin/nologin\n'
        )
        lines.append(f"m {user} {V3_SOCKET_GROUP}\n")
        lines.append(f"m {user} {groups[project]}\n")

        broker = policy.get("payload_broker_identity")
        if broker is not None:
            if not isinstance(broker, dict) or set(broker) != {"user", "group"}:
                raise ReconcileError(f"{class_id}: payload broker identity invalid")
            broker_user = str(broker["user"])
            broker_group = str(broker["group"])
            _validate_sysuser_name(
                broker_user,
                label=f"{class_id} payload broker user",
            )
            _validate_sysuser_name(
                broker_group,
                label=f"{class_id} payload broker group",
            )
            if broker_user == policy["project_runner_identity"]["user"]:
                raise ReconcileError(
                    f"{class_id}: payload broker user equals runner user"
                )
            if broker_group != policy["project_runner_identity"]["group"]:
                raise ReconcileError(
                    f"{class_id}: payload broker group differs from runner group"
                )
            if broker_user in users:
                raise ReconcileError(
                    f"{class_id}: payload broker user collides with controller user"
                )
            prior = broker_users.get(broker_user)
            current = (project, broker_group)
            if prior is not None and prior != current:
                raise ReconcileError(
                    f"payload broker Unix user {broker_user} reused across identities"
                )
            broker_users[broker_user] = current

    if len(users) != 11:
        raise ReconcileError(f"expected eleven unique class users, got {len(users)}")

    for broker_user, (project, broker_group) in sorted(broker_users.items()):
        lines.append(
            f'u {broker_user} - "Workspace CI v3 offline payload {project}" '
            "- /usr/sbin/nologin\n"
        )
        lines.append(f"m {broker_user} {broker_group}\n")
    return "".join(lines)

def render_tmpfiles(
    compiled: dict[str, Any],
    migration: dict[str, Any],
) -> str:
    groups = _project_groups(migration)
    classes = compiled["root_projection"]["runner_classes"]
    lines = [
        "# Generated Lambda CI v3 disjoint runtime/state layout.\n",
        "d /run/workspace-ci/v3 0711 root root -\n",
        "d /run/workspace-ci/v3/provisioner 0700 root root -\n",
        "d /run/workspace-ci/v3/provisioner/jit 0700 root root -\n",
        "d /run/workspace-ci-v3-payload 0711 root root -\n",
        "d /var/lib/workspace-ci/v3 0711 root root -\n",
        "d /var/lib/workspace-ci/v3/provisioner 0700 root root -\n",
        "d /var/lib/workspace-ci/v3/migration 0700 root root -\n",
        "d /var/lib/workspace-ci/v3/migration-authority 0700 root root -\n",
        "d /var/lib/workspace-ci/v3/controller 0711 root root -\n",
        "d /var/lib/workspace-ci/v3/controller/state 0711 root root -\n",
        "d /var/lib/workspace-ci/v3/credentials 0711 root root -\n",
    ]
    for project, group in sorted(groups.items()):
        lines.append(
            f"d /var/lib/workspace-ci/v3/credentials/{project} 0750 root {group} -\n"
        )
    for class_id, policy in sorted(classes.items()):
        user = policy["controller_peer"]["unix_user"]
        lines.append(
            f"d /var/lib/workspace-ci/v3/controller/state/{class_id} "
            f"0700 {user} {user} -\n"
        )
    return "".join(lines)


def render_controller_dropin(
    class_id: str,
    policy: dict[str, Any],
    migration: dict[str, Any],
) -> str:
    groups = _project_groups(migration)
    project = policy["project_id"]
    user = policy["controller_peer"]["unix_user"]
    credential_env = V3_CREDENTIAL_ROOT / project / "controller.env"
    return (
        "[Service]\n"
        f"User={user}\n"
        f"Group={groups[project]}\n"
        f"SupplementaryGroups={V3_SOCKET_GROUP}\n"
        f"EnvironmentFile=-{credential_env}\n"
    )


def _write(
    stage: pathlib.Path,
    destination: pathlib.Path,
    raw: bytes,
    mode: int,
    entries: list[dict[str, Any]],
) -> None:
    if not destination.is_absolute():
        raise ReconcileError(f"managed destination is not absolute: {destination}")
    target = stage / destination.relative_to("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    target.chmod(mode)
    entries.append({
        "destination": str(destination),
        "sha256": _sha256(raw),
        "mode": f"{mode:04o}",
    })


def _installed_overlay(
    compiled: dict[str, Any],
    base: dict[str, Any],
) -> dict[str, Any]:
    model = planes.ReconciliationPlaneModel(compiled=compiled, overlay=base)
    after = model.install_generation()
    model.assert_no_activation_delta(base, after)
    for class_id, state in after["classes"].items():
        if state["install_state"] != "INSTALLED":
            raise ReconcileError(f"{class_id}: install state not INSTALLED")
        if state["controller_state"] != base["classes"][class_id]["controller_state"]:
            raise ReconcileError(f"{class_id}: controller activation delta")
    return after


def _source_files(repo_root: pathlib.Path) -> list[tuple[pathlib.Path, pathlib.Path, int]]:
    return [
        (
            repo_root / "scripts/lambda_ci_v3_provisioner.py",
            V3_PROVISIONER_ROOT / "lambda_ci_v3_provisioner.py",
            0o755,
        ),
        (
            repo_root / "scripts/lambda_ci_v3_spec.py",
            V3_PROVISIONER_ROOT / "lambda_ci_v3_spec.py",
            0o644,
        ),
        (
            repo_root / "scripts/lambda_ci_runtime.py",
            V3_PROVISIONER_ROOT / "lambda_ci_runtime.py",
            0o644,
        ),
        (
            repo_root / "scripts/lambda_ci_multirepo.py",
            V3_PROVISIONER_ROOT / "lambda_ci_multirepo.py",
            0o644,
        ),
        (
            repo_root / "scripts/lambda_ci_cuda_oom_probe.py",
            V3_PROVISIONER_ROOT / "trusted-probes/lambda_ci_cuda_oom_probe.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_dual_timeout_probe.py",
            V3_PROVISIONER_ROOT / "trusted-probes/lambda_ci_dual_timeout_probe.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_dual_cuda_oom_probe.py",
            V3_PROVISIONER_ROOT / "trusted-probes/lambda_ci_dual_cuda_oom_probe.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_trusted_cache.py",
            V3_CACHE_ROOT / "lambda_ci_trusted_cache.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_v3_canary_probe.py",
            V3_CANARY_ROOT / "lambda_ci_v3_canary_probe.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_v3_payload_broker.py",
            V3_PAYLOAD_ROOT / "lambda_ci_v3_payload_broker.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_v3_payload_exec.py",
            V3_PAYLOAD_ROOT / "lambda_ci_v3_payload_exec.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_v3_reconciler.py",
            V3_RECONCILER_ROOT / "lambda_ci_v3_reconciler.py",
            0o755,
        ),
        (
            repo_root / "scripts/lambda_ci_v3_root_activation.py",
            V3_RECONCILER_ROOT / "lambda_ci_v3_root_activation.py",
            0o555,
        ),
        (
            repo_root / "scripts/lambda_ci_policy_compiler.py",
            V3_RECONCILER_ROOT / "lambda_ci_policy_compiler.py",
            0o644,
        ),
        (
            repo_root / "scripts/lambda_ci_v3_control_planes.py",
            V3_RECONCILER_ROOT / "lambda_ci_v3_control_planes.py",
            0o644,
        ),
    ]


def build_stage(
    repo_root: pathlib.Path,
    stage: pathlib.Path,
    *,
    controller_binary: bytes,
    base_overlay: dict[str, Any] | None = None,
    source_head: str | None = None,
) -> dict[str, Any]:
    repo_root = repo_root.resolve()
    stage.mkdir(parents=True, exist_ok=True)
    compiled = compiler.compile_policy(repo_root)
    migration = _json(repo_root / MIGRATION_PATH)
    if migration["side_by_side_paths"]["root_socket"] != "/run/workspace-ci/v3/provisioner.sock":
        raise ReconcileError("migration root socket drifted")
    if migration["side_by_side_paths"]["controller_binary"] != str(V3_CONTROLLER_BINARY):
        raise ReconcileError("migration controller binary drifted")
    if len(compiled["root_projection"]["runner_classes"]) != 11:
        raise ReconcileError("compiled runner class count is not ten")

    if base_overlay is None:
        base_overlay = _json(repo_root / OVERLAY_PATH)
    overlay = _installed_overlay(compiled, base_overlay)

    entries: list[dict[str, Any]] = []
    _write(
        stage,
        V3_CONFIG_ROOT / "root-policy.json",
        _canonical(compiled["root_projection"]),
        0o644,
        entries,
    )
    _write(
        stage,
        V3_CONFIG_ROOT / "executor-actions.json",
        _canonical(compiled["executor_projection"]),
        0o644,
        entries,
    )
    _write(
        stage,
        V3_CONFIG_ROOT / "compatibility-matrix.json",
        _canonical(compiled["compatibility_matrix"]),
        0o644,
        entries,
    )
    _write(
        stage,
        V3_CONFIG_ROOT / "deployment-overlay.json",
        _canonical(overlay),
        0o644,
        entries,
    )
    _write(
        stage,
        V3_CONFIG_ROOT / "migration-plan.json",
        _canonical(migration),
        0o644,
        entries,
    )

    for class_id, policy in sorted(compiled["controller_projections"].items()):
        _write(
            stage,
            V3_CONFIG_ROOT / "controllers" / f"{class_id}.json",
            _canonical(policy),
            0o644,
            entries,
        )
        root_policy = compiled["root_projection"]["runner_classes"][class_id]
        _write(
            stage,
            pathlib.Path(
                f"/etc/systemd/system/workspace-ci-v3-controller@{class_id}.service.d/identity.conf"
            ),
            render_controller_dropin(class_id, root_policy, migration).encode(),
            0o644,
            entries,
        )

    _write(
        stage,
        pathlib.Path("/etc/sysusers.d/workspace-ci-v3.conf"),
        render_sysusers(compiled, migration).encode(),
        0o644,
        entries,
    )
    _write(
        stage,
        pathlib.Path("/etc/tmpfiles.d/workspace-ci-v3.conf"),
        render_tmpfiles(compiled, migration).encode(),
        0o644,
        entries,
    )

    for unit, source in sorted(MANAGED_SYSTEMD.items()):
        _write(
            stage,
            pathlib.Path("/etc/systemd/system") / unit,
            (repo_root / source).read_bytes(),
            0o644,
            entries,
        )

    for source, destination, mode in _source_files(repo_root):
        _write(stage, destination, source.read_bytes(), mode, entries)

    if not controller_binary:
        raise ReconcileError("controller binary is empty")
    _write(stage, V3_CONTROLLER_BINARY, controller_binary, 0o755, entries)

    manifest = {
        "schema_version": 1,
        "mode": "V3_SUBSTRATE_INSTALL_INACTIVE",
        "source_head": source_head,
        "catalog_generation_sha256": compiled["catalog_generation_sha256"],
        "root_policy_sha256": compiled["root_projection"]["root_policy_sha256"],
        "runner_class_count": 11,
        "controller_state": "INACTIVE",
        "route_state": "DISABLED",
        "entries": sorted(entries, key=lambda item: item["destination"]),
    }
    _write(
        stage,
        V3_CONFIG_ROOT / "install-manifest.json",
        _canonical(manifest),
        0o644,
        [],
    )
    return {
        "compiled": compiled,
        "migration": migration,
        "overlay": overlay,
        "manifest": manifest,
    }


def verify_installed(manifest_path: pathlib.Path) -> None:
    """Verify immutable base generation plus exact, root-attested live overrides."""
    manifest_raw = manifest_path.read_bytes()
    manifest = _json(manifest_path)
    if manifest.get("mode") != "V3_SUBSTRATE_INSTALL_INACTIVE":
        raise ReconcileError("installed manifest mode invalid")
    if manifest.get("runner_class_count") not in {9, 10, 11}:
        raise ReconcileError("installed manifest runner class count invalid")

    controller_destination = str(V3_CONTROLLER_BINARY)
    helper_destination = str(ROOT_ACTIVATION_HELPER)
    reconciler_destination = str(RECONCILER_SCRIPT)
    runtime_destination = str(V3_RUNTIME_SCRIPT)
    special: dict[str, dict[str, Any]] = {}
    production_overrides = _production_cutover_overrides(manifest_raw, manifest)
    scientific_override = _padataset_scientific_additive_override(
        manifest_raw,
        manifest,
        production_overrides,
    )
    scientific_workflow_refresh = (
        _padataset_scientific_workflow_refresh(scientific_override)
        if scientific_override is not None
        else None
    )
    scientific_workflow_refresh_v2 = (
        _padataset_scientific_workflow_refresh_v2(
            scientific_workflow_refresh
        )
        if scientific_override is not None
        else None
    )
    scientific_workflow_refresh_v3 = (
        _padataset_scientific_workflow_refresh_v3(
            scientific_workflow_refresh_v2
        )
        if scientific_override is not None
        else None
    )
    scientific_workflow_refresh_v4 = (
        _padataset_scientific_workflow_refresh_v4(
            scientific_workflow_refresh_v3
        )
        if scientific_override is not None
        else None
    )
    scientific_workflow_effective_refresh = (
        scientific_workflow_refresh_v3
        if scientific_workflow_refresh_v3 is not None
        else (
            scientific_workflow_refresh_v2
            if scientific_workflow_refresh_v2 is not None
            else scientific_workflow_refresh
        )
    )
    if scientific_workflow_refresh_v4 is not None:
        scientific_workflow_effective_refresh = scientific_workflow_refresh_v4
    scientific_dual_lane = (
        _padataset_scientific_dual_lane_override(
            scientific_override,
            scientific_workflow_refresh,
        )
        if scientific_override is not None
        else None
    )
    scientific_dual_workflow_refresh = (
        _padataset_scientific_dual_lane_workflow_refresh(scientific_dual_lane)
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v2 = (
        _padataset_scientific_dual_lane_workflow_refresh_v2(
            scientific_dual_workflow_refresh
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v3 = (
        _padataset_scientific_dual_lane_workflow_refresh_v3(
            scientific_dual_workflow_refresh_v2
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v4 = (
        _padataset_scientific_dual_lane_workflow_refresh_v4(
            scientific_dual_workflow_refresh_v3
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v5 = (
        _padataset_scientific_dual_lane_workflow_refresh_v5(
            scientific_dual_workflow_refresh_v4
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v6 = (
        _padataset_scientific_dual_lane_workflow_refresh_v6(
            scientific_dual_workflow_refresh_v5
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v7 = (
        _padataset_scientific_dual_lane_workflow_refresh_v7(
            scientific_dual_workflow_refresh_v6
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v8 = (
        _padataset_scientific_dual_lane_workflow_refresh_v8(
            scientific_dual_workflow_refresh_v7
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_workflow_refresh_v9 = (
        _padataset_scientific_dual_lane_workflow_refresh_v9(
            scientific_dual_workflow_refresh_v8
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_effective_refresh = (
        scientific_dual_workflow_refresh_v8
        if scientific_dual_workflow_refresh_v8 is not None
        else (
            scientific_dual_workflow_refresh_v7
            if scientific_dual_workflow_refresh_v7 is not None
            else (
                scientific_dual_workflow_refresh_v6
                if scientific_dual_workflow_refresh_v6 is not None
                else (
                    scientific_dual_workflow_refresh_v5
                    if scientific_dual_workflow_refresh_v5 is not None
                    else (
                        scientific_dual_workflow_refresh_v4
                        if scientific_dual_workflow_refresh_v4 is not None
                        else (
                            scientific_dual_workflow_refresh_v3
                            if scientific_dual_workflow_refresh_v3 is not None
                            else (
                                scientific_dual_workflow_refresh_v2
                                if scientific_dual_workflow_refresh_v2 is not None
                                else scientific_dual_workflow_refresh
                            )
                        )
                    )
                )
            )
        )
    )
    if scientific_dual_workflow_refresh_v9 is not None:
        scientific_dual_effective_refresh = scientific_dual_workflow_refresh_v9
    scientific_runtime_ceiling_refresh = (
        _padataset_scientific_runtime_ceiling_refresh(
            scientific_dual_lane,
            scientific_workflow_refresh_v3,
            scientific_dual_workflow_refresh_v8,
        )
        if scientific_dual_lane is not None
        else None
    )
    scientific_dual_effective_state = scientific_dual_lane
    if scientific_runtime_ceiling_refresh is not None:
        scientific_dual_effective_state = dict(scientific_dual_lane)
        scientific_dual_effective_state["catalog_generation_sha256"] = (
            scientific_runtime_ceiling_refresh["catalog_generation_sha256"]
        )
        scientific_dual_effective_state["root_policy_sha256"] = (
            scientific_runtime_ceiling_refresh["root_policy_sha256"]
        )
        scientific_dual_effective_state["root_envelope_sha256"] = (
            scientific_runtime_ceiling_refresh["root_envelope_sha256"]
        )
    runtime_ceiling_overrides = (
        scientific_runtime_ceiling_refresh["managed_artifact_overrides"]
        if scientific_runtime_ceiling_refresh is not None
        else {}
    )

    scientific_overrides = (
        scientific_override["managed_artifact_overrides"]
        if scientific_override is not None
        else {}
    )
    scientific_additions = (
        scientific_override["managed_artifact_additions"]
        if scientific_override is not None
        else {}
    )
    dual_overrides = (
        scientific_dual_lane["managed_artifact_overrides"]
        if scientific_dual_lane is not None
        else {}
    )
    dual_additions = (
        scientific_dual_lane["managed_artifact_additions"]
        if scientific_dual_lane is not None
        else {}
    )

    workspace_codex_route = None
    if _optional_root_receipt_is_file(
        WORKSPACE_CONTROL_CODEX_ROUTE_ACTIVE_RECEIPT
    ):
        manifest_entries = {
            str(entry.get("destination", "")): entry
            for entry in manifest.get("entries", [])
            if isinstance(entry, dict)
        }
        overlay_entry = manifest_entries.get(
            WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION
        )
        if overlay_entry is None:
            raise ReconcileError(
                "deployment overlay absent from installed manifest"
            )
        predecessor_overlay_sha256 = str(overlay_entry.get("sha256", ""))
        production_overlay = production_overrides.get(
            WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION
        )
        if production_overlay is not None:
            predecessor_overlay_sha256 = production_overlay
        scientific_overlay = scientific_overrides.get(
            WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION
        )
        if scientific_overlay is not None:
            predecessor_overlay_sha256 = scientific_overlay["sha256"]
        dual_overlay = dual_overrides.get(
            WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION
        )
        if dual_overlay is not None:
            predecessor_overlay_sha256 = dual_overlay["sha256"]
        runtime_overlay = runtime_ceiling_overrides.get(
            WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION
        )
        if runtime_overlay is not None:
            predecessor_overlay_sha256 = runtime_overlay["sha256"]

        workspace_codex_route = _workspace_control_codex_route_override(
            manifest_raw,
            manifest,
            production_overrides,
            predecessor_overlay_sha256=predecessor_overlay_sha256,
        )
    workspace_codex_refresh = (
        _workspace_control_codex_workflow_refresh(workspace_codex_route)
        if workspace_codex_route is not None
        else None
    )
    workspace_codex_refresh_v2 = (
        _workspace_control_codex_workflow_refresh_v2(
            workspace_codex_route,
            workspace_codex_refresh,
        )
        if workspace_codex_route is not None
        else None
    )
    workspace_codex_refresh_v3 = (
        _workspace_control_codex_workflow_refresh_v3(
            workspace_codex_route,
            workspace_codex_refresh,
            workspace_codex_refresh_v2,
        )
        if workspace_codex_route is not None
        else None
    )
    workspace_codex_refresh_v4 = (
        _workspace_control_codex_workflow_refresh_v4(
            workspace_codex_route,
            workspace_codex_refresh,
            workspace_codex_refresh_v2,
            workspace_codex_refresh_v3,
        )
        if workspace_codex_route is not None
        else None
    )
    workspace_codex_refresh_v5 = (
        _workspace_control_codex_workflow_refresh_v5(
            workspace_codex_route,
            workspace_codex_refresh,
            workspace_codex_refresh_v2,
            workspace_codex_refresh_v3,
            workspace_codex_refresh_v4,
        )
        if workspace_codex_route is not None
        else None
    )
    workspace_codex_refresh_v6 = (
        _workspace_control_codex_workflow_refresh_v6(
            workspace_codex_route,
            workspace_codex_refresh,
            workspace_codex_refresh_v2,
            workspace_codex_refresh_v3,
            workspace_codex_refresh_v4,
            workspace_codex_refresh_v5,
        )
        if workspace_codex_route is not None
        else None
    )
    workspace_codex_effective = (
        workspace_codex_refresh_v6
        if workspace_codex_refresh_v6 is not None
        else (
            workspace_codex_refresh_v5
            if workspace_codex_refresh_v5 is not None
            else (
                workspace_codex_refresh_v4
            if workspace_codex_refresh_v4 is not None
            else (
                workspace_codex_refresh_v3
                if workspace_codex_refresh_v3 is not None
                else (
                    workspace_codex_refresh_v2
                    if workspace_codex_refresh_v2 is not None
                    else (
                        workspace_codex_refresh
                        if workspace_codex_refresh is not None
                        else workspace_codex_route
                    )
                )
            )
        )
        )
    )
    workspace_codex_overrides = (
        {
            WORKSPACE_CONTROL_CODEX_CONTROLLER_DESTINATION:
                workspace_codex_effective["controller_policy_file_sha256"],
            WORKSPACE_CONTROL_CODEX_OVERLAY_DESTINATION:
                workspace_codex_route["overlay_file_sha256"],
        }
        if workspace_codex_route is not None
        else {}
    )

    production_overrides_seen: set[str] = set()
    scientific_overrides_seen: set[str] = set()
    dual_overrides_seen: set[str] = set()
    runtime_ceiling_overrides_seen: set[str] = set()
    workspace_codex_overrides_seen: set[str] = set()

    for entry in manifest.get("entries", []):
        if not isinstance(entry, dict):
            raise ReconcileError("installed manifest entry invalid")
        destination = str(entry.get("destination", ""))
        path = pathlib.Path(destination)
        if not path.is_file():
            raise ReconcileError(f"managed artifact missing: {path}")
        if stat.S_IMODE(path.stat().st_mode) != int(str(entry.get("mode")), 8):
            raise ReconcileError(f"managed artifact mode drift: {path}")
        if destination in {
            controller_destination,
            helper_destination,
            reconciler_destination,
            runtime_destination,
        }:
            special[destination] = entry
            continue
        actual_sha = _sha256(path.read_bytes())
        scientific_binding = scientific_overrides.get(destination)
        dual_binding = dual_overrides.get(destination)
        runtime_ceiling_binding = runtime_ceiling_overrides.get(destination)
        production_digest = production_overrides.get(destination)
        workspace_codex_digest = workspace_codex_overrides.get(destination)
        if workspace_codex_digest is not None:
            if actual_sha != workspace_codex_digest:
                raise ReconcileError(
                    f"Workspace Control Codex route managed artifact digest drift: {path}"
                )
            workspace_codex_overrides_seen.add(destination)
            if runtime_ceiling_binding is not None:
                runtime_ceiling_overrides_seen.add(destination)
            if dual_binding is not None:
                dual_overrides_seen.add(destination)
            if scientific_binding is not None:
                scientific_overrides_seen.add(destination)
            if production_digest is not None:
                production_overrides_seen.add(destination)
        elif runtime_ceiling_binding is not None:
            if actual_sha != runtime_ceiling_binding["sha256"]:
                raise ReconcileError(
                    f"PADataset scientific runtime ceiling managed artifact digest drift: {path}"
                )
            runtime_ceiling_overrides_seen.add(destination)
            if dual_binding is not None:
                dual_overrides_seen.add(destination)
            if scientific_binding is not None:
                scientific_overrides_seen.add(destination)
            if production_digest is not None:
                production_overrides_seen.add(destination)
        elif dual_binding is not None:
            if actual_sha != dual_binding["sha256"]:
                raise ReconcileError(
                    f"PADataset scientific dual-lane managed artifact digest drift: {path}"
                )
            dual_overrides_seen.add(destination)
            if scientific_binding is not None:
                scientific_overrides_seen.add(destination)
            if production_digest is not None:
                production_overrides_seen.add(destination)
        elif scientific_binding is not None:
            if actual_sha != scientific_binding["sha256"]:
                raise ReconcileError(
                    f"PADataset scientific managed artifact digest drift: {path}"
                )
            scientific_overrides_seen.add(destination)
            if production_digest is not None:
                production_overrides_seen.add(destination)
        elif production_digest is not None:
            if actual_sha != production_digest:
                raise ReconcileError(f"managed artifact digest drift: {path}")
            production_overrides_seen.add(destination)
        elif actual_sha != entry.get("sha256"):
            raise ReconcileError(f"managed artifact digest drift: {path}")

    if production_overrides_seen != set(production_overrides):
        missing = sorted(set(production_overrides) - production_overrides_seen)
        raise ReconcileError(
            f"active production cutover override artifacts were not observed: {missing}"
        )
    if scientific_overrides_seen != set(scientific_overrides):
        missing = sorted(set(scientific_overrides) - scientific_overrides_seen)
        raise ReconcileError(
            f"PADataset scientific override artifacts were not observed: {missing}"
        )
    if dual_overrides_seen != set(dual_overrides):
        missing = sorted(set(dual_overrides) - dual_overrides_seen)
        raise ReconcileError(
            f"PADataset scientific dual-lane override artifacts were not observed: {missing}"
        )
    if runtime_ceiling_overrides_seen != set(runtime_ceiling_overrides):
        missing = sorted(
            set(runtime_ceiling_overrides) - runtime_ceiling_overrides_seen
        )
        raise ReconcileError(
            "PADataset scientific runtime ceiling override artifacts were not observed: "
            f"{missing}"
        )
    if workspace_codex_overrides_seen != set(workspace_codex_overrides):
        missing = sorted(
            set(workspace_codex_overrides) - workspace_codex_overrides_seen
        )
        raise ReconcileError(
            "Workspace Control Codex route override artifacts were not observed: "
            f"{missing}"
        )
    for destination, binding in scientific_additions.items():
        path = pathlib.Path(destination)
        if not path.is_file():
            raise ReconcileError(
                f"PADataset scientific managed addition missing: {path}"
            )
        if stat.S_IMODE(path.stat().st_mode) != int(str(binding["mode"]), 8):
            raise ReconcileError(
                f"PADataset scientific managed addition mode drift: {path}"
            )
        expected_addition_sha = binding["sha256"]
        if (
            scientific_workflow_effective_refresh is not None
            and destination
            == str(
                V3_CONFIG_ROOT
                / "controllers"
                / f"{PADATASET_SCIENTIFIC_TARGET_CLASS}.json"
            )
        ):
            expected_addition_sha = scientific_workflow_effective_refresh[
                "controller_policy_file_sha256"
            ]
        if _sha256(path.read_bytes()) != expected_addition_sha:
            raise ReconcileError(
                f"PADataset scientific managed addition digest drift: {path}"
            )

    for destination, binding in dual_additions.items():
        path = pathlib.Path(destination)
        if not path.is_file():
            raise ReconcileError(
                f"PADataset scientific dual-lane managed addition missing: {path}"
            )
        if stat.S_IMODE(path.stat().st_mode) != int(str(binding["mode"]), 8):
            raise ReconcileError(
                f"PADataset scientific dual-lane managed addition mode drift: {path}"
            )
        expected_addition_sha = binding["sha256"]
        if (
            scientific_dual_effective_refresh is not None
            and destination
            == str(
                V3_CONFIG_ROOT
                / "controllers"
                / f"{PADATASET_SCIENTIFIC_DUAL_TARGET_CLASS}.json"
            )
        ):
            expected_addition_sha = scientific_dual_effective_refresh[
                "controller_policy_file_sha256"
            ]
        if _sha256(path.read_bytes()) != expected_addition_sha:
            raise ReconcileError(
                f"PADataset scientific dual-lane managed addition digest drift: {path}"
            )

    base_manifest_sha = _sha256(manifest_raw)
    root_policy_sha = manifest.get("root_policy_sha256")
    base_source_head = manifest.get("source_head")

    controller_entry = special.get(controller_destination)
    if controller_entry is None:
        raise ReconcileError("controller binary absent from install manifest")
    actual_controller_sha = _sha256(V3_CONTROLLER_BINARY.read_bytes())
    if actual_controller_sha != controller_entry.get("sha256"):
        active = _load_override_receipt(
            CONTROLLER_REFRESH_ACTIVE_RECEIPT,
            "active controller override",
        )
        required = {
            "mode": "V3_INACTIVE_CONTROLLER_BINARY_OVERRIDE",
            "phase": "ACTIVE",
            "base_source_head": base_source_head,
            "base_install_manifest_sha256": base_manifest_sha,
            "controller_binary_sha256": actual_controller_sha,
            "root_policy_sha256": root_policy_sha,
            "non_controller_generation_equivalent": True,
        }
        for key, expected in required.items():
            if active.get(key) != expected:
                raise ReconcileError(
                    f"active controller override binding mismatch: {key}"
                )
        _require_source_head(active.get("controller_source_head"), "active controller override")

    helper_entry = special.get(helper_destination)
    if helper_entry is not None:
        actual_helper_sha = _sha256(ROOT_ACTIVATION_HELPER.read_bytes())
        if actual_helper_sha != helper_entry.get("sha256"):
            active_helper = _load_override_receipt(
                ROOT_ACTIVATION_HELPER_ACTIVE_RECEIPT,
                "active root-reactivation helper override",
            )
            required_helper = {
                "mode": "V3_ROOT_REACTIVATION_HELPER_OVERRIDE",
                "phase": "ACTIVE",
                "base_source_head": base_source_head,
                "base_install_manifest_sha256": base_manifest_sha,
                "base_helper_sha256": helper_entry.get("sha256"),
                "helper_sha256": actual_helper_sha,
                "helper_mode": str(helper_entry.get("mode")),
                "root_policy_sha256": root_policy_sha,
                "non_helper_generation_equivalent": True,
            }
            for key, expected in required_helper.items():
                if active_helper.get(key) != expected:
                    raise ReconcileError(
                        f"active root-reactivation helper override binding mismatch: {key}"
                    )
            _require_source_head(
                active_helper.get("helper_source_head"),
                "active root-reactivation helper override",
            )

    reconciler_entry = special.get(reconciler_destination)
    if reconciler_entry is None:
        raise ReconcileError("reconciler script absent from install manifest")
    actual_reconciler_sha = _sha256(RECONCILER_SCRIPT.read_bytes())
    if actual_reconciler_sha != reconciler_entry.get("sha256"):
        active_reconciler = _load_override_receipt(
            RECONCILER_OVERRIDE_ACTIVE_RECEIPT,
            "active reconciler override",
        )
        required_reconciler = {
            "mode": "V3_RECONCILER_OVERRIDE",
            "phase": "ACTIVE",
            "base_source_head": base_source_head,
            "base_install_manifest_sha256": base_manifest_sha,
            "base_reconciler_sha256": reconciler_entry.get("sha256"),
            "reconciler_sha256": actual_reconciler_sha,
            "reconciler_mode": str(reconciler_entry.get("mode")),
            "root_policy_sha256": root_policy_sha,
            "non_reconciler_generation_equivalent": True,
        }
        for key, expected in required_reconciler.items():
            if active_reconciler.get(key) != expected:
                raise ReconcileError(
                    f"active reconciler override binding mismatch: {key}"
                )
        _require_source_head(
            active_reconciler.get("reconciler_source_head"),
            "active reconciler override",
        )

    runtime_entry = special.get(runtime_destination)
    if runtime_entry is None:
        raise ReconcileError("shared runtime script absent from install manifest")
    actual_runtime_sha = _sha256(V3_RUNTIME_SCRIPT.read_bytes())
    if actual_runtime_sha != runtime_entry.get("sha256"):
        active_runtime = _load_override_receipt(
            RUNTIME_OVERRIDE_ACTIVE_RECEIPT,
            "active runtime override",
        )
        required_runtime = {
            "mode": "V3_RUNTIME_OVERRIDE",
            "phase": "ACTIVE",
            "base_source_head": base_source_head,
            "base_install_manifest_sha256": base_manifest_sha,
            "base_runtime_sha256": runtime_entry.get("sha256"),
            "runtime_sha256": actual_runtime_sha,
            "runtime_mode": str(runtime_entry.get("mode")),
            "root_policy_sha256": root_policy_sha,
            "non_runtime_generation_equivalent": True,
        }
        for key, expected in required_runtime.items():
            if active_runtime.get(key) != expected:
                raise ReconcileError(
                    f"active runtime override binding mismatch: {key}"
                )
        _require_source_head(
            active_runtime.get("runtime_source_head"),
            "active runtime override",
        )

    if scientific_override is not None:
        if scientific_dual_lane is not None:
            _verify_padataset_scientific_dual_lane_effective_state(
                scientific_override,
                scientific_workflow_effective_refresh,
                scientific_dual_effective_state,
                scientific_dual_effective_refresh,
            )
        else:
            _verify_padataset_scientific_effective_state(
                scientific_override,
                scientific_workflow_effective_refresh,
            )



    if workspace_codex_route is not None:
        _verify_workspace_control_codex_route_effective_state(
            workspace_codex_route,
            workspace_codex_effective,
        )


def _git_exact_head(repo_root: pathlib.Path, expected: str) -> None:
    head = subprocess.check_output(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        text=True,
    ).strip()
    if head != expected:
        raise ReconcileError(f"source head mismatch: {head} != {expected}")
    dirty = subprocess.check_output(
        ["git", "-C", str(repo_root), "status", "--porcelain", "--untracked-files=no"],
        text=True,
    )
    if dirty.strip():
        raise ReconcileError("source tree has tracked modifications")


def _assert_v3_inactive(class_ids: list[str]) -> None:
    units = [
        "workspace-ci-v3-provisioner.service",
        "workspace-ci-v3-reconciler.service",
        *[f"workspace-ci-v3-controller@{class_id}.service" for class_id in class_ids],
    ]
    for unit in units:
        proc = subprocess.run(
            ["systemctl", "is-active", "--quiet", unit],
            check=False,
        )
        if proc.returncode == 0:
            raise ReconcileError(f"refusing inactive install while {unit} is active")


def _build_controller(repo_root: pathlib.Path, output: pathlib.Path, go_bin: str) -> bytes:
    subprocess.run(
        [
            go_bin,
            "-C",
            str(repo_root / "controller/lambda-ci-controller"),
            "build",
            "-mod=readonly",
            "-trimpath",
            "-o",
            str(output),
            "./v3",
        ],
        check=True,
    )
    return output.read_bytes()


def _atomic_copy(stage: pathlib.Path, destination: pathlib.Path) -> None:
    for source in sorted(path for path in stage.rglob("*") if path.is_file()):
        relative = source.relative_to(stage)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + f".tmp.{os.getpid()}")
        shutil.copyfile(source, tmp)
        os.chmod(tmp, stat.S_IMODE(source.stat().st_mode))
        os.replace(tmp, target)


def apply_inactive(
    repo_root: pathlib.Path,
    *,
    expected_head: str,
    go_bin: str,
) -> dict[str, Any]:
    if os.geteuid() != 0:
        raise ReconcileError("APPLY_INACTIVE requires root")
    _git_exact_head(repo_root, expected_head)
    compiled = compiler.compile_policy(repo_root)
    class_ids = sorted(compiled["root_projection"]["runner_classes"])
    _assert_v3_inactive(class_ids)

    installed_overlay_path = V3_CONFIG_ROOT / "deployment-overlay.json"
    base_overlay = (
        _json(installed_overlay_path)
        if installed_overlay_path.is_file()
        else _json(repo_root / OVERLAY_PATH)
    )

    with tempfile.TemporaryDirectory(prefix="workspace-ci-v3-install-") as raw:
        temp = pathlib.Path(raw)
        binary = _build_controller(repo_root, temp / "lambda-ci-controller-v3", go_bin)
        stage = temp / "stage"
        result = build_stage(
            repo_root,
            stage,
            controller_binary=binary,
            base_overlay=base_overlay,
            source_head=expected_head,
        )
        _atomic_copy(stage, pathlib.Path("/"))

    subprocess.run(
        ["systemd-sysusers", "/etc/sysusers.d/workspace-ci-v3.conf"],
        check=True,
    )
    subprocess.run(
        ["systemd-tmpfiles", "--create", "/etc/tmpfiles.d/workspace-ci-v3.conf"],
        check=True,
    )
    subprocess.run(["systemctl", "daemon-reload"], check=True)
    verify_installed(V3_CONFIG_ROOT / "install-manifest.json")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=pathlib.Path, default=ROOT)
    parser.add_argument("--stage-dir", type=pathlib.Path)
    parser.add_argument("--controller-binary", type=pathlib.Path)
    parser.add_argument("--apply-inactive", action="store_true")
    parser.add_argument("--expected-source-head")
    parser.add_argument("--go-bin", default="go")
    parser.add_argument("--verify-installed", action="store_true")
    parser.add_argument("--manifest", type=pathlib.Path)
    args = parser.parse_args()

    if args.verify_installed:
        manifest = args.manifest or (V3_CONFIG_ROOT / "install-manifest.json")
        verify_installed(manifest)
        print("V3_INSTALLED_GENERATION_VERIFY=PASS")
        return 0

    if args.apply_inactive:
        if not args.expected_source_head:
            raise ReconcileError("--apply-inactive requires --expected-source-head")
        result = apply_inactive(
            args.repo_root.resolve(),
            expected_head=args.expected_source_head,
            go_bin=args.go_bin,
        )
        print("V3_SUBSTRATE_INSTALL_INACTIVE=PASS")
        print(f"CATALOG_GENERATION_SHA256={result['compiled']['catalog_generation_sha256']}")
        return 0

    if args.stage_dir:
        if args.controller_binary is None:
            raise ReconcileError("--stage-dir requires --controller-binary")
        result = build_stage(
            args.repo_root.resolve(),
            args.stage_dir.resolve(),
            controller_binary=args.controller_binary.read_bytes(),
        )
        print("V3_SUBSTRATE_STAGE=PASS")
        print(f"MANAGED_FILES={len(result['manifest']['entries'])}")
        return 0

    compiled = compiler.compile_policy(args.repo_root.resolve())
    migration = _json(args.repo_root.resolve() / MIGRATION_PATH)
    print(json.dumps({
        "mode": "V3_SUBSTRATE_INSTALL_INACTIVE",
        "catalog_generation_sha256": compiled["catalog_generation_sha256"],
        "runner_classes": sorted(compiled["root_projection"]["runner_classes"]),
        "sysusers": render_sysusers(compiled, migration).splitlines(),
        "tmpfiles": render_tmpfiles(compiled, migration).splitlines(),
        "activation_authority": "NONE",
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
